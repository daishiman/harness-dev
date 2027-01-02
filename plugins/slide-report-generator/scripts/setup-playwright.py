#!/usr/bin/env python3
# /// script
# name: setup-playwright
# purpose: lockfileとOS/CPUで分離したプラグイン外のキャッシュへPlaywright依存を復元・検査する。
# inputs:
#   - CLI: --install または --check
# outputs:
#   - stdout: setup/probe結果JSON
#   - exit: 0=ready / 1=checkで未準備 / 2=install失敗
# contexts: [glue]
# network: true
# write-scope: SRG_RUNTIME_CACHE_DIR または ~/.cache/slide-report-generator 配下
# dependencies: []
# requires-python: ">=3.10"
# ///
"""Restore the lockfile-pinned browser runtime outside the plugin bundle.

A plugin cache may be content-verified by its host. Generated Node modules,
Chromium symlinks and coverage files must live in a separate runtime cache.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def plugin_root() -> Path:
    env_root = os.environ.get("SRG_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


def _node_platform() -> str:
    node = shutil.which("node")
    if node:
        try:
            probe = subprocess.run(
                [node, "-p", "process.platform + '-' + process.arch"],
                capture_output=True, text=True, timeout=10, check=True,
            ).stdout.strip()
            if re.fullmatch(r"[a-z0-9]+-[a-z0-9]+", probe):
                return probe
        except (OSError, subprocess.SubprocessError):
            pass
    arch = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64"}.get(
        platform.machine().lower(), platform.machine().lower()
    )
    return f"{sys.platform}-{arch}"


def runtime_paths(root: Path) -> dict[str, Path]:
    root = root.resolve()
    vendor = root / "vendor"
    package_lock = vendor / "package-lock.json"
    digest = hashlib.sha256(package_lock.read_bytes()).hexdigest() if package_lock.is_file() else "missing-lock"
    cache = Path(os.environ.get("SRG_RUNTIME_CACHE_DIR") or Path.home() / ".cache" / "slide-report-generator")
    if not cache.is_absolute():
        raise ValueError("SRG_RUNTIME_CACHE_DIR must be an absolute path")
    runtime = (cache / digest / _node_platform()).resolve()
    if runtime.is_relative_to(root):
        raise ValueError("Playwright runtime cache must be outside the plugin bundle")
    modules = runtime / "node_modules"
    return {
        "root": root,
        "vendor": vendor,
        "runtime": runtime,
        "node_modules": modules,
        "browser_dir": runtime / "playwright-browsers",
        "playwright_cli": modules / "playwright" / "cli.js",
        "playwright_package": modules / "playwright" / "package.json",
        "mermaid_bundle": modules / "mermaid" / "dist" / "mermaid.min.js",
        "c8_cli": modules / "c8" / "bin" / "c8.js",
        "install_marker": runtime / ".npm-ready",
        "installer": vendor / "scripts" / "install-playwright-browser.js",
        "package_lock": package_lock,
    }


@contextmanager
def _runtime_lock(runtime: Path):
    runtime.mkdir(parents=True, exist_ok=True)
    with (runtime / ".install.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            if not lock.read(1):
                lock.write(b"0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        yield


def _dependencies_ready(paths: dict[str, Path]) -> bool:
    return bool(
        paths["install_marker"].is_file()
        and dependency_versions(paths)["current"]
        and all(paths[key].is_file() for key in ("playwright_cli", "mermaid_bundle", "c8_cli"))
    )


def _prepare_npm_manifest(paths: dict[str, Path]) -> None:
    manifest = json.loads((paths["vendor"] / "package.json").read_text(encoding="utf-8"))
    # The source package's scripts execute the plugin's own code. Only the
    # dependency manifest and lockfile belong in the external npm directory.
    manifest.pop("scripts", None)
    (paths["runtime"] / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    shutil.copyfile(paths["package_lock"], paths["runtime"] / "package-lock.json")


def playwright_env(paths: dict[str, Path]) -> dict[str, str]:
    env = os.environ.copy()
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(paths["browser_dir"])
    return env


def _json_version(path: Path, *keys: str) -> str | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        for key in keys:
            value = value[key]
        return value if isinstance(value, str) else None
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return None


def dependency_versions(paths: dict[str, Path]) -> dict:
    expected = _json_version(
        paths["package_lock"], "packages", "node_modules/playwright", "version"
    )
    installed = _json_version(paths["playwright_package"], "version")
    return {
        "expected": expected,
        "installed": installed,
        "current": bool(expected and installed and expected == installed),
    }


def _probe_chromium(paths: dict[str, Path], node: str | None) -> dict:
    if not node or not paths["playwright_cli"].is_file():
        return {"ready": False, "executable": None, "plugin_local": False}
    probe = (
        "import { chromium } from 'playwright';"
        "import { existsSync } from 'fs';"
        "const executable = chromium.executablePath();"
        "const exists = existsSync(executable);"
        "let headless = false;"
        "if (exists) { try { const browser = await chromium.launch({headless: true, timeout: 10000});"
        "await browser.close(); headless = true; } catch {} }"
        "console.log(JSON.stringify({executable, exists, headless}));"
    )
    returncode = 1
    try:
        proc = subprocess.run(
            [node, "--input-type=module", "-e", probe],
            cwd=paths["runtime"],
            env=playwright_env(paths),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        returncode = proc.returncode
        payload = json.loads(proc.stdout.strip().splitlines()[-1]) if proc.stdout.strip() else {}
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        payload = {}
    executable = payload.get("executable")
    local = False
    if executable:
        try:
            Path(executable).resolve().relative_to(paths["browser_dir"].resolve())
            local = True
        except ValueError:
            local = False
    ready = returncode == 0 and bool(payload.get("exists")) and bool(payload.get("headless")) and local
    return {"ready": ready, "executable": executable, "plugin_local": local}


def inspect_runtime(root: Path | None = None) -> dict:
    paths = runtime_paths(root or plugin_root())
    node = shutil.which("node")
    npm = shutil.which("npm")
    versions = dependency_versions(paths)
    chromium = _probe_chromium(paths, node)
    return {
        "ready": bool(
            node
            and npm
            and paths["vendor"].is_dir()
            and _dependencies_ready(paths)
            and chromium["ready"]
        ),
        "detected": {
            "node": node,
            "npm": npm,
            "vendor": str(paths["vendor"]) if paths["vendor"].is_dir() else None,
            "runtime": str(paths["runtime"]),
            "node_modules": (
                str(paths["node_modules"]) if paths["node_modules"].is_dir() else None
            ),
            "playwright_expected_version": versions["expected"],
            "playwright_installed_version": versions["installed"],
            "playwright_dependencies_current": versions["current"],
            "browser_dir": str(paths["browser_dir"]),
            "chromium_executable": chromium["executable"],
            "plugin_local": chromium["plugin_local"],
        },
        "warnings": [],
    }


def install_runtime(root: Path | None = None) -> tuple[dict, list[str]]:
    paths = runtime_paths(root or plugin_root())
    node = shutil.which("node")
    npm = shutil.which("npm")
    steps: list[str] = []
    if not node or not npm:
        result = inspect_runtime(paths["root"])
        result["warnings"].append("node/npm が PATH に必要")
        return result, steps
    if not paths["package_lock"].is_file():
        result = inspect_runtime(paths["root"])
        result["warnings"].append(f"package-lock.json missing: {paths['package_lock']}")
        return result, steps

    try:
        with _runtime_lock(paths["runtime"]):
            return _install_locked(paths, node, npm, steps)
    except (OSError, ValueError) as exc:
        result = inspect_runtime(paths["root"])
        result["warnings"].append(f"runtime setup failed: {exc}")
        return result, steps


def _install_locked(paths: dict[str, Path], node: str, npm: str, steps: list[str]) -> tuple[dict, list[str]]:
    paths["browser_dir"].mkdir(parents=True, exist_ok=True)
    env = playwright_env(paths)
    if not _dependencies_ready(paths):
        paths["install_marker"].unlink(missing_ok=True)
        _prepare_npm_manifest(paths)
        proc = subprocess.run(
            [npm, "ci", "--no-audit", "--no-fund"],
            cwd=paths["runtime"], env=env, capture_output=True, text=True, check=False,
        )
        steps.append("npm ci")
        if proc.returncode != 0:
            result = inspect_runtime(paths["root"])
            result["warnings"].append(f"npm ci failed: {(proc.stderr or proc.stdout)[-2000:]}")
            return result, steps
        paths["install_marker"].write_text("ready\n", encoding="utf-8")

    result = inspect_runtime(paths["root"])
    if result["ready"]:
        return result, steps

    proc = subprocess.run(
        [node, str(paths["installer"])],
        cwd=paths["vendor"], env=env, capture_output=True, text=True, check=False,
    )
    steps.append("playwright install chromium")
    result = inspect_runtime(paths["root"])
    if proc.returncode != 0:
        result["warnings"].append(f"Chromium install failed: {(proc.stderr or proc.stdout)[-2000:]}")
    return result, steps


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Restore/check the external Playwright runtime"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true", help="依存とChromiumを復元")
    mode.add_argument("--check", action="store_true", help="ネット接続やプラグインの書換えを伴わず実起動を検査")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.install:
        result, steps = install_runtime()
        result["steps"] = steps
        exit_code = 0 if result["ready"] else 2
    else:
        result = inspect_runtime()
        result["steps"] = []
        exit_code = 0 if result["ready"] else 1
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
