"""Plugin-local Playwright bootstrap contract tests (network-free)."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path


_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "setup-playwright.py"
_REPO_ROOT = _SCRIPT.parents[3]
_BROWSER_CI = _REPO_ROOT / ".github" / "workflows" / "slide-report-generator-ci.yml"


def _load_module():
    spec = importlib.util.spec_from_file_location("setup_playwright_mod", _SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load_module()


def test_runtime_paths_stay_outside_plugin(tmp_path, monkeypatch):
    plugin = tmp_path / "plugin"
    monkeypatch.setenv("SRG_RUNTIME_CACHE_DIR", str(tmp_path / "runtime-cache"))
    paths = mod.runtime_paths(plugin)
    assert paths["runtime"].is_relative_to(tmp_path / "runtime-cache")
    assert not paths["runtime"].is_relative_to(plugin)
    assert paths["browser_dir"] == paths["runtime"] / "playwright-browsers"
    assert paths["playwright_cli"] == paths["node_modules"] / "playwright" / "cli.js"
    assert paths["playwright_package"] == paths["node_modules"] / "playwright" / "package.json"


def test_playwright_env_forces_plugin_specific_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", "/global/cache")
    monkeypatch.setenv("SRG_RUNTIME_CACHE_DIR", str(tmp_path / "runtime-cache"))
    paths = mod.runtime_paths(tmp_path / "plugin")
    assert mod.playwright_env(paths)["PLAYWRIGHT_BROWSERS_PATH"] == str(paths["browser_dir"])


def test_inspect_missing_runtime_is_not_ready(tmp_path, monkeypatch):
    plugin = tmp_path / "plugin"
    (plugin / "vendor").mkdir(parents=True)
    monkeypatch.setenv("SRG_RUNTIME_CACHE_DIR", str(tmp_path / "runtime-cache"))
    result = mod.inspect_runtime(plugin)
    assert result["ready"] is False
    assert Path(result["detected"]["browser_dir"]).is_relative_to(tmp_path / "runtime-cache")
    assert result["detected"]["plugin_local"] is False
    assert result["detected"]["playwright_dependencies_current"] is False


def test_cache_key_changes_with_lockfile_and_rejects_inside_plugin(tmp_path, monkeypatch):
    import pytest

    plugin = tmp_path / "plugin"
    vendor = plugin / "vendor"
    vendor.mkdir(parents=True)
    monkeypatch.setenv("SRG_RUNTIME_CACHE_DIR", str(tmp_path / "runtime-cache"))
    lock = vendor / "package-lock.json"
    lock.write_text("{}")
    first = mod.runtime_paths(plugin)["runtime"]
    lock.write_text('{"changed":true}')
    assert mod.runtime_paths(plugin)["runtime"] != first
    monkeypatch.setenv("SRG_RUNTIME_CACHE_DIR", str(plugin / "runtime"))
    with pytest.raises(ValueError, match="outside the plugin"):
        mod.runtime_paths(plugin)


def test_dependency_versions_detects_drift(tmp_path, monkeypatch):
    plugin = tmp_path / "plugin"
    vendor = plugin / "vendor"
    vendor.mkdir(parents=True)
    monkeypatch.setenv("SRG_RUNTIME_CACHE_DIR", str(tmp_path / "runtime-cache"))
    (vendor / "package-lock.json").write_text(
        json.dumps(
            {
                "packages": {
                    "node_modules/playwright": {"version": "1.60.0"},
                }
            }
        )
    )
    paths = mod.runtime_paths(plugin)
    paths["playwright_package"].parent.mkdir(parents=True)
    paths["playwright_package"].write_text(json.dumps({"version": "1.59.0"}))
    versions = mod.dependency_versions(paths)
    assert versions == {
        "expected": "1.60.0",
        "installed": "1.59.0",
        "current": False,
    }


def test_probe_rejects_partial_browser_install(tmp_path, monkeypatch):
    paths = mod.runtime_paths(tmp_path / "plugin")
    paths["playwright_cli"] = tmp_path / "cli.js"
    paths["playwright_cli"].touch()
    paths["browser_dir"] = tmp_path / "browsers"
    executable = paths["browser_dir"] / "chrome"
    payload = {"executable": str(executable), "exists": True, "headless": False}
    fake = subprocess.CompletedProcess([], 0, stdout=json.dumps(payload))
    monkeypatch.setattr(mod.subprocess, "run", lambda *args, **kwargs: fake)
    assert mod._probe_chromium(paths, "node")["ready"] is False


def test_cli_check_respects_relocated_srg_root(tmp_path):
    plugin = tmp_path / "plugin"
    (plugin / "vendor").mkdir(parents=True)
    env = os.environ.copy()
    env["SRG_ROOT"] = str(plugin)
    env["SRG_RUNTIME_CACHE_DIR"] = str(tmp_path / "runtime-cache")
    proc = subprocess.run(
        [sys.executable, str(_SCRIPT), "--check"], env=env,
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["ready"] is False
    assert Path(payload["detected"]["browser_dir"]).is_relative_to(tmp_path / "runtime-cache")


def test_browser_acceptance_suite_is_wired_to_github_actions():
    workflow = _BROWSER_CI.read_text(encoding="utf-8")
    assert "permissions:\n  contents: read" in workflow
    assert "timeout-minutes: 30" in workflow
    assert "plugins/slide-report-generator/**" in workflow
    assert ".github/workflows/slide-report-generator-ci.yml" in workflow
    assert "working-directory: plugins/slide-report-generator/vendor" in workflow
    install = workflow.index("python3 ../scripts/setup-playwright.py --install")
    test = workflow.index("npm test")
    check = workflow.index("python3 ../scripts/setup-playwright.py --check")
    assert install < test < check
