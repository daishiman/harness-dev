#!/usr/bin/env python3
# /// script
# name: install-local-plugins
# purpose: harness の plugin を Claude Code・Codex・Grok・Antigravity の user 領域へ cwd 非依存で導入・検証する。
# inputs:
#   - argv: (--plugin NAME ...|--all|--bundle NAME) [--platform installed|<claude,codex,grok,antigravity のカンマ区切り>] [--agy PATH] [--check] [--trust-grok]
#           [--claude-config-dir DIR] [--codex-home DIR] [--grok-home DIR] [--antigravity-home DIR]
# outputs:
#   - stdout: 4 製品の選択・対象 bundle・導入と照合の receipt JSON。失敗時は判明した中断点と成功済みの CLI 操作を含む
#   - exit: 0=verified / 1=verification 未完了（例: user gate、stale runtime） / 3=catalog・CLI・artifact契約違反
# contexts: [A, E]
# network: false
# write-scope: ${CLAUDE_CONFIG_DIR:-~/.claude}, ${CODEX_HOME:-~/.codex}, ${GROK_HOME:-~/.grok},
#              <--antigravity-home または ~>/.gemini/config/plugins (agy が書く), <repo>/.build/antigravity/
#              (明示実行時のみ。Grok は --trust-grok のときだけ)。Antigravity の準備は --check でも一時領域に書く。
# dependencies: [claude・codex・grok・agy のどれか (--platform に並べた製品は全部), Antigravity の生成に同梱の sync-plugin-platforms.py]
# requires-python: ">=3.10"
# ///
"""Claude Code・Codex・Grok・Antigravity へ、指定 plugin・全件・bundle を導入して照合する。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import runpy
import shlex
import shutil
import subprocess
from contextlib import ExitStack
from pathlib import Path
from typing import NamedTuple


class InstallError(Exception):
    progress: dict | None = None


class Catalog(NamedTuple):
    repo_root: Path
    claude_root: Path
    codex_root: Path
    claude_marketplace: str
    codex_marketplace: str
    plugin_names: tuple[str, ...]


DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[3]
_TREE_IGNORES = {".git", ".build", ".pytest_cache", "__pycache__", "node_modules"}
# Match release's non-content exclusions while keeping this installed plugin
# self-contained (the repository's release script is not shipped with it).
_TREE_IGNORED_FILES = {".DS_Store"}
_TREE_IGNORED_PREFIXES = (".claude/handoff",)
# Claude CLI drops these bookkeeping markers at the top of a cached version dir
# (.in_use while a session holds it, .orphaned_at once superseded). They are
# not plugin content, so they must not make a faithful copy look stale.
_RUNTIME_MARKERS = {".in_use", ".orphaned_at"}


def _read_json(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InstallError(f"cannot read marketplace JSON {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise InstallError(f"marketplace JSON root must be an object: {path}")
    return payload


def _plugin_names(payload: dict, *, source: str) -> tuple[str, ...]:
    entries = payload.get("plugins")
    if not isinstance(entries, list):
        raise InstallError(f"{source} marketplace plugins must be an array")
    names = tuple(
        item.get("name") for item in entries if isinstance(item, dict)
    )
    if len(names) != len(entries) or not all(isinstance(name, str) and name for name in names):
        raise InstallError(f"{source} marketplace requires a name for every plugin")
    if len(set(names)) != len(names):
        raise InstallError(f"{source} marketplace contains duplicate plugin names")
    return names


def _manifest_dir(platform: str) -> str:
    # Grok は Claude Code と同じ .claude-plugin/ を読む。
    return ".codex-plugin" if platform == "codex" else ".claude-plugin"


def _manifest_identity(root: Path, *, platform: str, expected_name: str) -> tuple[Path, str]:
    directory = _manifest_dir(platform)
    path = root / directory / "plugin.json"
    payload = _read_json(path)
    if payload.get("name") != expected_name:
        raise InstallError(f"{platform} manifest name mismatch: {path}")
    version = payload.get("version")
    if not isinstance(version, str) or not version:
        raise InstallError(f"{platform} manifest version is missing: {path}")
    return path, version


def _confined_plugin(repo_root: Path, value: str, *, base: Path, source: str) -> Path:
    if not value.startswith("./"):
        raise InstallError(f"{source} plugin source must start with ./: {value}")
    resolved = (base / value).resolve()
    try:
        resolved.relative_to((repo_root / "plugins").resolve())
    except ValueError as exc:
        raise InstallError(f"{source} plugin source escapes repo plugins/: {value}") from exc
    if not resolved.is_dir():
        raise InstallError(f"{source} plugin source does not exist: {value}")
    return resolved


def load_catalog(repo_root: Path) -> Catalog:
    repo_root = repo_root.expanduser().resolve()
    claude_root = (repo_root / "marketplaces" / "local").resolve()
    codex_root = repo_root
    claude = _read_json(claude_root / ".claude-plugin" / "marketplace.json")
    codex = _read_json(codex_root / ".agents" / "plugins" / "marketplace.json")
    claude_name, codex_name = claude.get("name"), codex.get("name")
    if not isinstance(claude_name, str) or not claude_name:
        raise InstallError("Claude marketplace name is missing")
    if not isinstance(codex_name, str) or not codex_name:
        raise InstallError("Codex marketplace name is missing")
    claude_names = _plugin_names(claude, source="Claude")
    codex_names = _plugin_names(codex, source="Codex")
    if set(claude_names) != set(codex_names):
        raise InstallError(
            "Claude and Codex catalogs disagree: "
            f"claude_only={sorted(set(claude_names) - set(codex_names))}, "
            f"codex_only={sorted(set(codex_names) - set(claude_names))}"
        )
    for entry in claude["plugins"]:
        source = entry.get("source")
        if not isinstance(source, str):
            raise InstallError(f"Claude plugin source must be a path: {entry.get('name')}")
        root = _confined_plugin(repo_root, source, base=claude_root, source="Claude")
        manifest_path = root / ".claude-plugin" / "plugin.json"
        if not manifest_path.is_file():
            raise InstallError(f"Claude manifest is missing: {root}")
        manifest = _read_json(manifest_path)
        _manifest_identity(root, platform="claude", expected_name=entry["name"])
        if "bundles" in manifest:
            raise InstallError(
                f"Claude manifest bundles belongs in marketplace metadata: {root}"
            )
    for entry in codex["plugins"]:
        source = entry.get("source")
        value = source.get("path") if isinstance(source, dict) and source.get("source") == "local" else None
        if not isinstance(value, str):
            raise InstallError(f"Codex plugin source must be local: {entry.get('name')}")
        root = _confined_plugin(repo_root, value, base=codex_root, source="Codex")
        manifest_path = root / ".codex-plugin" / "plugin.json"
        if not manifest_path.is_file():
            raise InstallError(f"Codex manifest is missing: {root}")
        _manifest_identity(root, platform="codex", expected_name=entry["name"])
    return Catalog(
        repo_root=repo_root,
        claude_root=claude_root,
        codex_root=codex_root,
        claude_marketplace=claude_name,
        codex_marketplace=codex_name,
        plugin_names=claude_names,
    )


def _source_root(catalog: Catalog, name: str) -> Path:
    root = (catalog.repo_root / "plugins" / name).resolve()
    try:
        root.relative_to((catalog.repo_root / "plugins").resolve())
    except ValueError as exc:
        raise InstallError(f"plugin source escapes repo plugins/: {name}") from exc
    if not root.is_dir():
        raise InstallError(f"plugin source does not exist: {name}")
    return root


def _bundle_plugins(catalog: Catalog, name: str) -> tuple[str, ...]:
    path = catalog.repo_root / ".claude-plugin" / "bundles.json"
    bundles = _read_json(path).get("bundles")
    if not isinstance(bundles, list) or not all(isinstance(item, dict) for item in bundles):
        raise InstallError(f"bundles はオブジェクトの配列で指定してください: {path}")
    matches = [item for item in bundles if item.get("name") == name]
    if len(matches) != 1:
        raise InstallError(f"bundle 名を一意に解決できません: {name}")
    plugins = matches[0].get("plugins")
    if not isinstance(plugins, list) or not plugins or not all(
        isinstance(plugin, str) and plugin for plugin in plugins
    ):
        raise InstallError(f"bundle の plugins には plugin 名の配列が必要です: {name}")
    return tuple(plugins)


def _plugin_dependencies(catalog: Catalog, name: str) -> tuple[str, ...]:
    contract = _source_root(catalog, name) / "references" / "package-contract.json"
    if not contract.is_file():
        return ()
    payload = _read_json(contract)
    if payload.get("plugin_name") not in {None, name}:
        raise InstallError(f"package contract plugin_name mismatch: {contract}")
    dependencies = payload.get("depends_on", [])
    if not isinstance(dependencies, list) or not all(
        isinstance(item, str) and item for item in dependencies
    ):
        raise InstallError(f"package contract depends_on must be an array of plugin names: {contract}")
    if len(set(dependencies)) != len(dependencies):
        raise InstallError(f"package contract contains duplicate dependencies: {contract}")
    unknown = sorted(set(dependencies) - set(catalog.plugin_names))
    if unknown:
        raise InstallError(
            f"dependencies are not exposed by the same marketplace/source for {name}: "
            + ", ".join(unknown)
        )
    return tuple(dependencies)


def resolve_dependency_order(
    catalog: Catalog, requested: tuple[str, ...]
) -> tuple[tuple[str, ...], tuple[str, ...], tuple[tuple[str, ...], ...]]:
    """Return dependency-first order, implicit closure, and cyclic SCCs."""
    graph: dict[str, tuple[str, ...]] = {}

    def collect(name: str) -> None:
        if name in graph:
            return
        dependencies = _plugin_dependencies(catalog, name)
        graph[name] = dependencies
        for dependency in dependencies:
            collect(dependency)

    for name in requested:
        collect(name)

    index = 0
    indices: dict[str, int] = {}
    lowlinks: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    components: list[tuple[str, ...]] = []

    def strong_connect(name: str) -> None:
        nonlocal index
        indices[name] = index
        lowlinks[name] = index
        index += 1
        stack.append(name)
        on_stack.add(name)
        for dependency in sorted(graph[name]):
            if dependency not in indices:
                strong_connect(dependency)
                lowlinks[name] = min(lowlinks[name], lowlinks[dependency])
            elif dependency in on_stack:
                lowlinks[name] = min(lowlinks[name], indices[dependency])
        if lowlinks[name] != indices[name]:
            return
        members = []
        while True:
            member = stack.pop()
            on_stack.remove(member)
            members.append(member)
            if member == name:
                break
        components.append(tuple(sorted(members)))

    for name in sorted(graph):
        if name not in indices:
            strong_connect(name)

    component_for = {
        name: component_index
        for component_index, component in enumerate(components)
        for name in component
    }
    ordered_component_indexes: list[int] = []
    visited_components: set[int] = set()

    def visit_component(component_index: int) -> None:
        if component_index in visited_components:
            return
        visited_components.add(component_index)
        dependency_components = {
            component_for[dependency]
            for name in components[component_index]
            for dependency in graph[name]
            if component_for[dependency] != component_index
        }
        for dependency_index in sorted(
            dependency_components, key=lambda item: components[item]
        ):
            visit_component(dependency_index)
        ordered_component_indexes.append(component_index)

    for name in requested:
        visit_component(component_for[name])
    ordered_components = tuple(components[item] for item in ordered_component_indexes)
    order = tuple(name for component in ordered_components for name in component)
    requested_set = set(requested)
    closure = tuple(name for name in order if name not in requested_set)
    cycle_groups = tuple(
        component
        for component in ordered_components
        if len(component) > 1 or component[0] in graph[component[0]]
    )
    return order, closure, cycle_groups


def _execute(command: list[str], *, env: dict[str, str], expect_json: bool):
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            encoding="utf-8",
            env=env,
            # 確認を求める CLI は待たせずに失敗させる (この helper は対話しない)。
            stdin=subprocess.DEVNULL,
        )
    except UnicodeError as exc:
        raise InstallError(f"{command[0]} CLI output is not UTF-8: {exc}") from exc
    except OSError as exc:
        raise InstallError(f"cannot execute {command[0]} CLI: {exc}") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise InstallError(
            f"command failed ({result.returncode}): {' '.join(command)}: {detail}"
        )
    if not expect_json:
        return result.stdout.strip()
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise InstallError(f"CLI did not return JSON: {' '.join(command)}") from exc


def _cli_identity(
    name: str, env: dict[str, str], *, version_required: bool = True,
) -> dict[str, str | None]:
    executable = shutil.which(name, path=env.get("PATH"))
    if not executable:
        raise InstallError(f"{name} CLI is not available on PATH")
    # Keep the executable shim path: resolving Volta's `codex` symlink to the
    # internal `volta-shim` binary makes an otherwise valid CLI unexecutable.
    cli_path = os.path.abspath(os.path.expanduser(executable))
    try:
        version = _execute([cli_path, "--version"], env=env, expect_json=False).strip()
        if not version:
            raise InstallError(f"{name} CLI returned an empty version")
    except InstallError:
        if version_required:
            raise
        return {"cli_path": cli_path, "cli_version": None}
    return {"cli_path": cli_path, "cli_version": version.splitlines()[0]}


PLATFORM_CLIS = {"claude": "claude", "codex": "codex", "grok": "grok", "antigravity": "agy"}
PRODUCTS = "Claude Code・Codex・Grok・Antigravity"
ANTIGRAVITY_PLUGINS = Path(".gemini/config/plugins")


def select_platforms(
    choice: str, path: str, *, agy: Path | None = None,
) -> tuple[tuple[str, ...], list[dict[str, str]]]:
    """--platform の値から導入先と、飛ばした製品とその理由を返す。

    installed (既定) は PATH にある CLI の製品だけを選ぶ。利用者が入れている製品は人によって違い、
    1 製品の CLI が無いだけで全体を止めると、ほかの製品の利用者も導入できなくなるため。
    製品を並べた場合 (例: claude,codex) は、並べた製品をすべて必須にする。
    """
    if choice != "installed":
        names = tuple(part.strip() for part in choice.split(","))
        unknown = [name for name in names if name not in PLATFORM_CLIS]
        if unknown or not names or len(set(names)) != len(names):
            raise InstallError(
                f"--platform must be installed or a comma-separated subset of "
                f"{','.join(PLATFORM_CLIS)}: {choice}"
            )
        return tuple(name for name in PLATFORM_CLIS if name in names), []
    found = tuple(
        name for name, cli in PLATFORM_CLIS.items()
        if (name == "antigravity" and agy is not None) or shutil.which(cli, path=path)
    )
    if not found:
        raise InstallError(
            f"{PRODUCTS} の CLI (claude・codex・grok・agy) が PATH にありません。"
        )
    skipped = [
        {"platform": name, "reason": f"{cli} CLI is not on PATH"}
        for name, cli in PLATFORM_CLIS.items() if name not in found
    ]
    return found, skipped


def _environment(
    *, claude_config_dir: Path | None, codex_home: Path | None, grok_home: Path | None = None,
) -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = _preferred_cli_path(Path.home(), env.get("PATH", ""))
    if claude_config_dir is not None:
        env["CLAUDE_CONFIG_DIR"] = str(claude_config_dir.expanduser().resolve())
    if codex_home is not None:
        env["CODEX_HOME"] = str(codex_home.expanduser().resolve())
    if grok_home is not None:
        env["GROK_HOME"] = str(grok_home.expanduser().resolve())
    return env


def _preferred_cli_path(home: Path, current: str) -> str:
    """Prefer user-managed current CLIs over cwd-dependent system shims."""
    candidates = [home / ".local" / "bin", home / ".volta" / "bin"]
    parts = [str(path.resolve()) for path in candidates if path.is_dir()]
    parts.extend(part for part in current.split(os.pathsep) if part and part not in parts)
    return os.pathsep.join(parts)


def _absolute_existing_path(value, *, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise InstallError(f"{label} did not report an install path")
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise InstallError(f"{label} install path is not absolute: {value}")
    if not path.is_dir():
        raise InstallError(f"{label} install path does not exist: {value}")
    return str(path.resolve())


def _tree_digest(root: Path) -> str:
    """Digest the delivered tree without following or hiding symlinks.

    An in-tree symlink is recorded by where it lands inside the tree, not by
    its literal target: Claude CLI rewrites chains such as Versions/Current/X
    to Versions/<n>/X when it copies, and both spellings deliver the same file.
    """
    digest = hashlib.sha256()
    resolved_root = root.resolve()
    for path in sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix()):
        relative = path.relative_to(root)
        if any(part in _TREE_IGNORES for part in relative.parts):
            continue
        if path.name in _TREE_IGNORED_FILES or any(
            relative.as_posix() == prefix
            or relative.as_posix().startswith(prefix + "/")
            for prefix in _TREE_IGNORED_PREFIXES
        ):
            continue
        if relative.parts[0] in _RUNTIME_MARKERS:
            continue
        encoded = relative.as_posix().encode("utf-8")
        if path.is_symlink():
            landing = Path(os.path.realpath(path))
            if landing.is_relative_to(resolved_root):
                target = "@" + landing.relative_to(resolved_root).as_posix()
            else:
                target = os.readlink(path)
            digest.update(b"L\0" + encoded + b"\0" + target.encode("utf-8"))
        elif path.is_file():
            digest.update(b"F\0" + encoded + b"\0" + path.read_bytes())
        # Ordinary directories carry no release content. In particular a
        # parent created solely for ignored handoff files must not cause drift.
    return digest.hexdigest()


def _git_snapshot(root: Path) -> dict:
    """Return commit provenance when the source lives in a Git snapshot."""
    def git(*args: str) -> str | None:
        try:
            result = subprocess.run(
                ["git", "--no-optional-locks", "-C", str(root), *args],
                check=False,
                capture_output=True,
                text=True,
            )
        except OSError:
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    repository = git("rev-parse", "--show-toplevel")
    commit = git("rev-parse", "HEAD") if repository else None
    dirty_output = git("status", "--porcelain", "--", str(root)) if repository else None
    return {
        "repository": repository,
        "commit": commit,
        "dirty": bool(dirty_output) if dirty_output is not None else None,
    }


def _hook_digest(runtime_path: Path, *, platform: str) -> str | None:
    manifest = _read_json(runtime_path / _manifest_dir(platform) / "plugin.json")
    value = manifest.get("hooks")
    candidates = [value] if isinstance(value, str) else []
    if "./hooks/hooks.json" not in candidates:
        candidates.append("./hooks/hooks.json")
    for candidate in candidates:
        if not candidate.startswith("./"):
            continue
        path = (runtime_path / candidate).resolve()
        try:
            path.relative_to(runtime_path.resolve())
        except ValueError:
            continue
        if path.is_file():
            return hashlib.sha256(path.read_bytes()).hexdigest()
    return None


def _plugin_id_parts(plugin_id: object) -> tuple[str | None, str | None]:
    if not isinstance(plugin_id, str) or not plugin_id:
        return None, None
    name, separator, marketplace = plugin_id.partition("@")
    return name or None, marketplace if separator and marketplace else None


def _activation_observation(
    *,
    entries: list,
    platform: str,
    name: str,
    selected_id: str,
    id_key: str,
    path_getter,
) -> dict:
    candidates = []
    activation_errors = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        entry_name, marketplace = _plugin_id_parts(entry.get(id_key))
        if entry_name != name:
            continue
        raw_path = path_getter(entry)
        runtime_path = None
        hook_digest = None
        if isinstance(raw_path, str) and raw_path:
            candidate_path = Path(raw_path).expanduser()
            if candidate_path.is_absolute() and candidate_path.is_dir():
                runtime_path = str(candidate_path.resolve())
                try:
                    hook_digest = _hook_digest(candidate_path.resolve(), platform=platform)
                except InstallError:
                    hook_digest = None
        errors = _activation_errors(entry) if platform == "claude" else []
        activation_errors.extend(errors)
        candidates.append({
            "plugin_id": entry.get(id_key),
            "scope": entry.get("scope") or ("user" if platform == "claude" else "user-global"),
            "marketplace": marketplace,
            "runtime_path": runtime_path,
            "hook_digest": hook_digest,
            "enabled": entry.get("enabled") is True,
            "selected": (
                entry.get(id_key) == selected_id
                and (platform != "claude" or entry.get("scope") == "user")
            ),
            "errors": errors,
        })
    enabled_digests = [
        item["hook_digest"] for item in candidates
        if item["enabled"] and item["hook_digest"] is not None
    ]
    same_hook = any(enabled_digests.count(value) > 1 for value in set(enabled_digests))
    return {
        "activation_collisions": candidates if len(candidates) > 1 else [],
        "same_hook_multiple_activation": same_hook,
        "activation_errors": activation_errors,
    }


def _activation_errors(entry: dict) -> list[str]:
    errors = entry.get("errors", [])
    if errors is None:
        return []
    if not isinstance(errors, list) or not all(isinstance(item, str) for item in errors):
        raise InstallError("Claude plugin list errors must be an array of strings")
    return [item for item in errors if item]


def _artifact_receipt(
    *,
    catalog: Catalog,
    platform: str,
    name: str,
    plugin_id: str,
    runtime_value,
    reported_version,
) -> dict:
    source_root = _source_root(catalog, name)
    _, source_version = _manifest_identity(
        source_root, platform=platform, expected_name=name
    )
    runtime_path = Path(
        _absolute_existing_path(runtime_value, label=plugin_id)
    ).resolve()
    _, runtime_version = _manifest_identity(
        runtime_path, platform=platform, expected_name=name
    )
    if not isinstance(reported_version, str) or not reported_version:
        raise InstallError(f"{plugin_id} did not report a version")
    versions = {source_version, runtime_version, reported_version}
    if len(versions) != 1:
        raise InstallError(
            f"{plugin_id} version mismatch: source={source_version}, "
            f"runtime={runtime_version}, reported={reported_version}"
        )
    artifact_mode = "live-source" if runtime_path == source_root else "copy"
    source_digest = _tree_digest(source_root)
    runtime_digest = _tree_digest(runtime_path)
    # Same version but different content means the CLI kept an older copy that
    # was published under this version number; it will not re-copy until the
    # version moves, so only a release bump repairs it.
    stale = artifact_mode == "copy" and source_digest != runtime_digest
    return {
        "platform": platform,
        "plugin": name,
        "plugin_id": plugin_id,
        "version": source_version,
        "manifest_version": source_version,
        "source_path": str(source_root),
        "runtime_path": str(runtime_path),
        # Backward-compatible alias; callers should prefer runtime_path.
        "installed_path": str(runtime_path),
        "artifact_mode": artifact_mode,
        "source_digest": source_digest,
        "runtime_digest": runtime_digest,
        "git_snapshot": _git_snapshot(source_root),
        "enabled": True,
        "verified": not stale,
        "verification_status": "stale_runtime" if stale else "verified",
        "activation": {
            "installed": "verified",
            "enabled": "verified",
            "trust": "pending_user_gate",
            "new_session": "pending_user_gate",
            "runtime": "stale" if stale else "verified",
        },
    }


def _marketplace_source(item: dict) -> Path | None:
    value = item.get("path")
    if not isinstance(value, str):
        source = item.get("marketplaceSource")
        value = source.get("source") if isinstance(source, dict) else None
    if not isinstance(value, str):
        return None
    return Path(value).expanduser().resolve()


def _assert_marketplace_source(
    entries: list,
    *,
    name: str,
    expected: Path,
) -> bool:
    matches = [item for item in entries if isinstance(item, dict) and item.get("name") == name]
    if not matches:
        return False
    actual = _marketplace_source(matches[0])
    if actual != expected.resolve():
        raise InstallError(
            f"marketplace {name} is already registered with a different source: "
            f"expected={expected.resolve()}, actual={actual}"
        )
    return True


def _verify_claude(
    *, catalog: Catalog, requested: tuple[str, ...], env: dict[str, str], cli_path: str
) -> list[dict]:
    payload = _execute(
        [cli_path, "plugin", "list", "--json"], env=env, expect_json=True
    )
    if not isinstance(payload, list):
        raise InstallError("Claude plugin list JSON must be an array")
    results = []
    for name in requested:
        plugin_id = f"{name}@{catalog.claude_marketplace}"
        installed = next(
            (
                item
                for item in payload
                if isinstance(item, dict)
                and item.get("id") == plugin_id
                and item.get("scope") == "user"
            ),
            None,
        )
        if not installed or installed.get("enabled") is not True:
            raise InstallError(f"Claude user-scope verification failed: {plugin_id}")
        results.append(
            _artifact_receipt(
                catalog=catalog,
                platform="claude",
                name=name,
                plugin_id=plugin_id,
                runtime_value=installed.get("installPath"),
                reported_version=installed.get("version"),
            )
        )
        artifact = results[-1]
        observation = _activation_observation(
            entries=payload,
            platform="claude",
            name=name,
            selected_id=plugin_id,
            id_key="id",
            path_getter=lambda item: item.get("installPath"),
        )
        artifact.update(observation)
        errors = observation["activation_errors"]
        if errors:
            artifact["verified"] = False
            artifact["verification_status"] = "not_verified"
            artifact["activation"]["runtime"] = "failed"
        if artifact["same_hook_multiple_activation"]:
            artifact["verified"] = False
            artifact["verification_status"] = "not_verified"
    return results


def _verify_codex(
    *, catalog: Catalog, requested: tuple[str, ...], env: dict[str, str], cli_path: str
) -> list[dict]:
    payload = _execute(
        [cli_path, "plugin", "list", "--json"], env=env, expect_json=True
    )
    installed_entries = payload.get("installed") if isinstance(payload, dict) else None
    if not isinstance(installed_entries, list):
        raise InstallError("Codex plugin list JSON requires installed[]")
    results = []
    for name in requested:
        plugin_id = f"{name}@{catalog.codex_marketplace}"
        installed = next(
            (
                item
                for item in installed_entries
                if isinstance(item, dict) and item.get("pluginId") == plugin_id
            ),
            None,
        )
        if (
            not installed
            or installed.get("installed") is not True
            or installed.get("enabled") is not True
        ):
            raise InstallError(f"Codex user-global verification failed: {plugin_id}")
        source = installed.get("source")
        source_path = source.get("path") if isinstance(source, dict) else None
        results.append(
            _artifact_receipt(
                catalog=catalog,
                platform="codex",
                name=name,
                plugin_id=plugin_id,
                runtime_value=source_path,
                reported_version=installed.get("version"),
            )
        )
        artifact = results[-1]
        artifact.update(_activation_observation(
            entries=installed_entries,
            platform="codex",
            name=name,
            selected_id=plugin_id,
            id_key="pluginId",
            path_getter=lambda item: (
                item.get("source", {}).get("path")
                if isinstance(item.get("source"), dict) else None
            ),
        ))
        if artifact["same_hook_multiple_activation"]:
            artifact["verified"] = False
            artifact["verification_status"] = "not_verified"
    return results


def _install_claude(
    *, catalog: Catalog, requested: tuple[str, ...], env: dict[str, str], check: bool,
    progress: dict | None = None,
) -> tuple[dict, list[dict]]:
    progress = {} if progress is None else progress
    progress.update(phase="cli", completed_plugin_commands=[])
    cli_identity = _cli_identity("claude", env)
    cli_path = cli_identity["cli_path"]
    if not check:
        progress["phase"] = "marketplace-collision-check"
        entries = _execute([cli_path, "plugin", "list", "--json"], env=env, expect_json=True)
        if not isinstance(entries, list):
            raise InstallError("Claude plugin list JSON must be an array")
        conflicts = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            plugin_id = entry.get("id")
            name, marketplace = _plugin_id_parts(plugin_id)
            if name in requested and marketplace and marketplace != catalog.claude_marketplace:
                conflicts.add(plugin_id)
        if conflicts:
            return {
                "scope": "user",
                "marketplace": catalog.claude_marketplace,
                "marketplace_source": str(catalog.claude_root),
                "plugin_count": 0,
                "conflicting_plugin_ids": sorted(conflicts),
                **cli_identity,
            }, []
    progress["phase"] = "validate"
    for name in requested:
        _execute(
            [
                cli_path, "plugin", "validate", "--strict",
                str(catalog.repo_root / "plugins" / name),
            ],
            env=env,
            expect_json=False,
        )
    progress["phase"] = "marketplace-list"
    marketplaces = _execute(
        [cli_path, "plugin", "marketplace", "list", "--json"],
        env=env,
        expect_json=True,
    )
    if not isinstance(marketplaces, list):
        raise InstallError("Claude marketplace list JSON must be an array")
    exists = _assert_marketplace_source(
        marketplaces,
        name=catalog.claude_marketplace,
        expected=catalog.claude_root,
    )
    if check and not exists:
        raise InstallError(f"Claude marketplace is not registered: {catalog.claude_marketplace}")
    if not check:
        progress["phase"] = "marketplace-update" if exists else "marketplace-add"
        if exists:
            _execute(
                [cli_path, "plugin", "marketplace", "update", catalog.claude_marketplace],
                env=env,
                expect_json=False,
            )
        else:
            _execute(
                [
                    cli_path, "plugin", "marketplace", "add",
                    str(catalog.claude_root), "--scope", "user",
                ],
                env=env,
                expect_json=False,
            )
        progress["phase"] = "plugin-list"
        before = _execute(
            [cli_path, "plugin", "list", "--json"], env=env, expect_json=True
        )
        if not isinstance(before, list):
            raise InstallError("Claude plugin list JSON must be an array")
        for name in requested:
            plugin_id = f"{name}@{catalog.claude_marketplace}"
            already_user = any(
                isinstance(item, dict)
                and item.get("id") == plugin_id
                and item.get("scope") == "user"
                for item in before
            )
            verb = "update" if already_user else "install"
            progress.update(phase=f"plugin-{verb}", plugin_id=plugin_id)
            _execute(
                [cli_path, "plugin", verb, "--scope", "user", plugin_id],
                env=env,
                expect_json=False,
            )
            progress["completed_plugin_commands"].append(plugin_id)
    progress["phase"] = "verify"
    progress.pop("plugin_id", None)
    plugins = _verify_claude(
        catalog=catalog, requested=requested, env=env, cli_path=cli_path
    )
    return {
        "scope": "user",
        "marketplace": catalog.claude_marketplace,
        "marketplace_source": str(catalog.claude_root),
        "plugin_count": len(plugins),
        **cli_identity,
    }, plugins


def _install_codex(
    *, catalog: Catalog, requested: tuple[str, ...], env: dict[str, str], check: bool,
    progress: dict | None = None,
) -> tuple[dict, list[dict]]:
    progress = {} if progress is None else progress
    progress.update(phase="cli", completed_plugin_commands=[])
    cli_identity = _cli_identity("codex", env)
    cli_path = cli_identity["cli_path"]
    progress["phase"] = "marketplace-list"
    payload = _execute(
        [cli_path, "plugin", "marketplace", "list", "--json"],
        env=env,
        expect_json=True,
    )
    entries = payload.get("marketplaces") if isinstance(payload, dict) else None
    if not isinstance(entries, list):
        raise InstallError("Codex marketplace list JSON requires marketplaces[]")
    exists = _assert_marketplace_source(
        entries, name=catalog.codex_marketplace, expected=catalog.codex_root
    )
    if check and not exists:
        raise InstallError(f"Codex marketplace is not registered: {catalog.codex_marketplace}")
    if not check:
        progress["phase"] = "marketplace-add"
        added = _execute(
            [
                cli_path, "plugin", "marketplace", "add",
                str(catalog.codex_root), "--json",
            ],
            env=env,
            expect_json=True,
        )
        name = added.get("marketplaceName") if isinstance(added, dict) else None
        if name != catalog.codex_marketplace:
            raise InstallError(
                "Codex registered an unexpected marketplace: "
                f"expected={catalog.codex_marketplace}, actual={name}"
            )
        for plugin in requested:
            plugin_id = f"{plugin}@{catalog.codex_marketplace}"
            progress.update(phase="plugin-add", plugin_id=plugin_id)
            _execute(
                [cli_path, "plugin", "add", plugin_id, "--json"],
                env=env,
                expect_json=True,
            )
            progress["completed_plugin_commands"].append(plugin_id)
    progress["phase"] = "verify"
    progress.pop("plugin_id", None)
    plugins = _verify_codex(
        catalog=catalog, requested=requested, env=env, cli_path=cli_path
    )
    return {
        "scope": "user-global",
        "marketplace": catalog.codex_marketplace,
        "marketplace_source": str(catalog.codex_root),
        "plugin_count": len(plugins),
        **cli_identity,
    }, plugins


def _grok_entries(payload) -> list[dict]:
    if not isinstance(payload, list) or not all(isinstance(item, dict) for item in payload):
        raise InstallError("Grok plugin list JSON must be an array of objects")
    return payload


def _grok_entry(entries: list[dict], *, name: str, source: Path) -> dict | None:
    """同名の導入済み plugin を 1 件返す。別の source から入ったものは止める。"""
    matches = [item for item in entries if item.get("name") == name]
    for item in matches:
        actual = item.get("source")
        if not isinstance(actual, str) or Path(actual).expanduser().resolve() != source:
            raise InstallError(
                f"Grok plugin {name} is already installed from a different source: "
                f"expected={source}, actual={actual}"
            )
    if len(matches) > 1:
        raise InstallError(f"Grok lists plugin {name} more than once")
    return matches[0] if matches else None


def _verify_grok(
    *, catalog: Catalog, requested: tuple[str, ...], env: dict[str, str], cli_path: str
) -> list[dict]:
    entries = _grok_entries(
        _execute([cli_path, "plugin", "list", "--json"], env=env, expect_json=True)
    )
    results = []
    for name in requested:
        installed = _grok_entry(entries, name=name, source=_source_root(catalog, name))
        if installed is None or installed.get("status") != "installed":
            raise InstallError(f"Grok user verification failed: {name}")
        artifact = _artifact_receipt(
            catalog=catalog,
            platform="grok",
            name=name,
            plugin_id=name,
            runtime_value=installed.get("path"),
            reported_version=installed.get("version"),
        )
        # Grok は --trust を受けた導入しか受け付けないので、導入済みなら信頼は与えられている。
        artifact["activation"]["trust"] = "verified"
        artifact.update(
            repo_key=installed.get("repo_key"),
            activation_collisions=[],
            same_hook_multiple_activation=False,
            activation_errors=[],
        )
        results.append(artifact)
    return results


def _install_grok(
    *, catalog: Catalog, requested: tuple[str, ...], env: dict[str, str], check: bool,
    trust: bool = False, progress: dict | None = None,
) -> tuple[dict, list[dict]]:
    """Grok へ repository の plugin dir をそのまま入れる。

    Grok のローカル導入は導入時点のコピーで、`grok plugin update` はローカル導入を更新しない。
    中身が変わった plugin は `uninstall --keep-data` してから入れ直す。導入には利用者の信頼が
    要るので、--trust-grok が無ければ何も書かずに pending_user_gate を返す。
    """
    progress = {} if progress is None else progress
    progress.update(phase="cli", completed_plugin_commands=[])
    cli_identity = _cli_identity("grok", env)
    cli_path = cli_identity["cli_path"]
    progress["phase"] = "validate"
    for name in requested:
        _execute(
            [cli_path, "plugin", "validate", str(_source_root(catalog, name))],
            env=env,
            expect_json=False,
        )
    report = {
        "scope": "user",
        "marketplace": None,
        "marketplace_source": None,
        **cli_identity,
    }
    if not check and not trust:
        commands = [
            f"{cli_path} plugin install {_source_root(catalog, name)} --trust"
            for name in requested
        ]
        progress["phase"] = "trust-gate"
        return {**report, "plugin_count": 0, "trust": "pending_user_gate",
                "pending_commands": commands}, [
            {
                "platform": "grok",
                "plugin": name,
                "plugin_id": name,
                "verified": False,
                "verification_status": "pending_user_gate",
                "activation": {"installed": "pending_user_gate", "trust": "pending_user_gate"},
            }
            for name in requested
        ]
    if not check:
        progress["phase"] = "plugin-list"
        before = _grok_entries(
            _execute([cli_path, "plugin", "list", "--json"], env=env, expect_json=True)
        )
        # 別の source から入った同名 plugin は、何かを書き換える前に止める。
        current = {
            name: _grok_entry(before, name=name, source=_source_root(catalog, name))
            for name in requested
        }
        for name in requested:
            source = _source_root(catalog, name)
            installed = current[name]
            runtime = installed.get("path") if installed else None
            if (
                isinstance(runtime, str)
                and Path(runtime).is_dir()
                and _tree_digest(Path(runtime)) == _tree_digest(source)
            ):
                continue
            if installed is not None:
                progress.update(phase="plugin-uninstall", plugin_id=name)
                _execute(
                    [cli_path, "plugin", "uninstall", name, "--keep-data"],
                    env=env,
                    expect_json=False,
                )
            progress.update(phase="plugin-install", plugin_id=name)
            _execute(
                [cli_path, "plugin", "install", str(source), "--trust"],
                env=env,
                expect_json=False,
            )
            progress["completed_plugin_commands"].append(name)
    progress["phase"] = "verify"
    progress.pop("plugin_id", None)
    plugins = _verify_grok(
        catalog=catalog, requested=requested, env=env, cli_path=cli_path
    )
    return {**report, "plugin_count": len(plugins), "trust": "verified"}, plugins


def _antigravity_entries(
    *, cli_path: str, env: dict[str, str], antigravity_home: Path | None,
) -> dict[str, dict]:
    payload = _execute([cli_path, "plugin", "list", "--json"], env=env, expect_json=True)
    entries = payload.get("plugins") if isinstance(payload, dict) else payload
    if not isinstance(entries, list):
        raise InstallError("Antigravity の list JSON は配列か plugins 配列を持つオブジェクトが必要です。")
    by_name = {}
    for item in entries:
        name = item.get("name") if isinstance(item, dict) else None
        if not isinstance(name, str) or not name or any(
            field in item and not isinstance(item[field], str) for field in ("version", "path")
        ):
            raise InstallError("Antigravity の list JSON では name と任意の version・path に文字列が必要です。")
        if name in by_name:
            raise InstallError(f"Antigravity の list JSON に同じ名前が複数あります: {name}")
        if antigravity_home is not None:
            default_path = antigravity_home / ANTIGRAVITY_PLUGINS / name
            path = Path(item.get("path", str(default_path)))
            try:
                path = path.expanduser()
                contained = path.is_absolute() and path.resolve().is_relative_to(antigravity_home)
            except (OSError, RuntimeError, ValueError) as exc:
                raise InstallError(f"Antigravity の導入先を解決できません: {name}: {path}") from exc
            if not contained:
                raise InstallError(f"Antigravity の導入先が --antigravity-home の外です: {name}: {path}")
        by_name[name] = item
    return by_name


def _verify_antigravity(
    *, name: str, version: str, source: Path, package: dict, entry: dict | None,
    sync: dict, antigravity_home: Path | None,
) -> dict:
    if entry is None:
        raise InstallError(f"Antigravity user verification failed: {name}")
    runtime_path = None
    runtime_digest = None
    default_path = (antigravity_home or Path.home()) / ANTIGRAVITY_PLUGINS / name
    path = Path(entry.get("path", str(default_path))).expanduser()
    if path.is_absolute() and path.is_dir() and not path.is_symlink():
        runtime_path = str(path)
        try:
            # パッケージと導入先の両方で、実行ビットも含む同じ配布用指紋を使う。
            runtime_digest = sync["_package_fingerprint"](path)
        except (OSError, sync["PlatformSyncError"]):
            pass  # 読めない配布物も一致を証明できない。
    reported_version = entry.get("version")
    verified = reported_version == version and runtime_digest == package["sha256"]
    return {
        "platform": "antigravity",
        "marketplace": None,
        "plugin": name,
        "plugin_id": name,
        "version": version,
        "manifest_version": version,
        "reported_version": reported_version,
        "source_path": str(source),
        "runtime_path": runtime_path,
        "installed_path": runtime_path,
        "artifact_mode": "copy",
        "source_digest": package["sha256"],
        "runtime_digest": runtime_digest,
        "package": {key: package[key] for key in ("path", "sha256")},
        "native_validation": package["native_validation"],
        "git_snapshot": _git_snapshot(source),
        "verified": verified,
        "verification_status": "verified" if verified else "stale_runtime",
        "activation": {
            "installed": "verified",
            "enabled": "pending_user_gate",
            "trust": "pending_user_gate",
            "new_session": "pending_user_gate",
            "runtime": "verified" if verified else "stale",
        },
    }


def _install_antigravity(
    *, catalog: Catalog, requested: tuple[str, ...], env: dict[str, str], check: bool,
    agy: Path | None, progress: dict, antigravity_home: Path | None,
) -> tuple[dict, list[dict]]:
    progress.update(phase="cli", completed_plugin_commands=[])
    agy_env = env.copy()
    if antigravity_home is not None:
        antigravity_home = antigravity_home.expanduser().resolve()
        agy_env["HOME"] = str(antigravity_home)
    target = str(agy) if agy is not None else PLATFORM_CLIS["antigravity"]
    if not shutil.which(target, path=agy_env.get("PATH")):
        raise InstallError(f"{PRODUCTS} のうち、Antigravity の agy が PATH にありません。--agy で指定できます。")
    # agy --version は配布手順の契約に含まれないため、版は取得できたときにだけ記録する。
    identity = _cli_identity(target, agy_env, version_required=False)
    cli_path = identity["cli_path"]
    sync = runpy.run_path(str(Path(__file__).with_name("sync-plugin-platforms.py")))
    results = []
    for name in requested:
        progress.update(phase="prepare-package", plugin_id=name)
        source = _source_root(catalog, name)
        claude = _read_json(source / ".claude-plugin" / "plugin.json")
        try:
            with sync["_repo_lock"](catalog.repo_root), ExitStack() as stack:
                package, publish = sync["_prepare_antigravity"](
                    repo=catalog.repo_root, plugin=source, claude=claude,
                    mode="check" if check else "apply", agy=Path(cli_path), stack=stack, env=agy_env,
                )
                if package["native_validation"]["status"] != "pass":
                    raise InstallError(f"Antigravity の厳格検証を完了できません: {name}")
                if publish is not None:
                    publish()
        except sync["PlatformSyncError"] as exc:
            raise InstallError(str(exc)) from exc
        progress["phase"] = "verify" if check else "plugin-list"
        entries = _antigravity_entries(cli_path=cli_path, env=agy_env, antigravity_home=antigravity_home)
        expected = dict(
            name=name, version=claude["version"], source=source, package=package,
            sync=sync, antigravity_home=antigravity_home,
        )
        if not check:
            entry = entries.get(name)
            if entry is not None:
                artifact = _verify_antigravity(entry=entry, **expected)
                if artifact["verified"]:
                    results.append(artifact)
                    continue
            progress["phase"] = "plugin-install"
            _execute([cli_path, "plugin", "install", package["path"]], env=agy_env, expect_json=False)
            progress["completed_plugin_commands"].append(name)
            # 既存の有効・無効の選択とフックの信頼判断を利用者に任せるため自動 enable は行わない。
            progress["phase"] = "verify"
            entries = _antigravity_entries(cli_path=cli_path, env=agy_env, antigravity_home=antigravity_home)
        results.append(_verify_antigravity(entry=entries.get(name), **expected))
    return {"scope": "user", "marketplace": None, "plugin_count": len(results), **identity}, results


def install_local_plugins(
    *,
    repo_root: Path,
    platforms: tuple[str, ...],
    requested: tuple[str, ...],
    check: bool,
    claude_config_dir: Path | None,
    codex_home: Path | None,
    grok_home: Path | None = None,
    trust_grok: bool = False,
    bundle: str | None = None,
    agy: Path | None = None,
    antigravity_home: Path | None = None,
) -> dict:
    catalog = load_catalog(repo_root)
    if not platforms or any(platform not in PLATFORM_CLIS for platform in platforms):
        raise InstallError(f"platforms には {PRODUCTS} から指定してください。")
    if agy is not None:
        agy = agy.expanduser().absolute()
        if not agy.is_file() or not os.access(agy, os.X_OK):
            raise InstallError(f"--agy に実行可能なファイルを指定してください: {agy}")
    if bundle is not None:
        requested = _bundle_plugins(catalog, bundle)
    unknown = sorted(set(requested) - set(catalog.plugin_names))
    if unknown:
        raise InstallError(f"unknown local plugins: {', '.join(unknown)}")
    if not requested:
        raise InstallError("at least one plugin must be selected")
    if len(set(requested)) != len(requested):
        raise InstallError("plugin selection contains duplicates")
    install_order, dependency_closure, cycle_groups = resolve_dependency_order(
        catalog, requested
    )
    env = _environment(
        claude_config_dir=claude_config_dir,
        codex_home=codex_home,
        grok_home=grok_home,
    )
    platform_reports = {}
    plugin_reports = []
    conflicts = []
    for platform in (name for name in PLATFORM_CLIS if name in platforms):
        progress = {"platform": platform, "completed_platforms": list(platform_reports)}
        try:
            if platform == "grok":
                report, plugins = _install_grok(
                    catalog=catalog, requested=install_order, env=env, check=check,
                    trust=trust_grok, progress=progress,
                )
            elif platform == "antigravity":
                report, plugins = _install_antigravity(
                    catalog=catalog, requested=install_order, env=env, check=check,
                    agy=agy, progress=progress, antigravity_home=antigravity_home,
                )
            else:
                install = _install_claude if platform == "claude" else _install_codex
                report, plugins = install(
                    catalog=catalog, requested=install_order, env=env, check=check,
                    progress=progress,
                )
        except (InstallError, OSError) as exc:
            error = InstallError(str(exc))
            error.progress = progress
            raise error from exc
        platform_reports[platform] = report
        if report.get("conflicting_plugin_ids"):
            conflicts = report["conflicting_plugin_ids"]
            break
        for item in plugins:
            item.setdefault("platform", platform)
        plugin_reports.extend(plugins)
    cycle_members = {
        name: list(group) for group in cycle_groups for name in group
    }
    for plugin_report in plugin_reports:
        name = plugin_report["plugin"]
        plugin_report["scc_members"] = cycle_members.get(name, [name])
    verified = not conflicts and all(item.get("verified") is True for item in plugin_reports)
    stale = sorted(
        item["plugin_id"] for item in plugin_reports
        if item.get("verification_status") == "stale_runtime" and item["platform"] in {"claude", "codex"}
    )
    stale_grok = sorted(
        item["plugin_id"] for item in plugin_reports
        if item.get("verification_status") == "stale_runtime" and item["platform"] == "grok"
    )
    stale_antigravity = sorted(
        item["plugin_id"] for item in plugin_reports
        if item.get("verification_status") == "stale_runtime" and item["platform"] == "antigravity"
    )
    grok_gate = any(
        item["platform"] == "grok" and item.get("verification_status") == "pending_user_gate"
        for item in plugin_reports
    )
    actions = []
    if conflicts:
        commands = [f"`claude plugin uninstall {shlex.quote(plugin_id)}`" for plugin_id in conflicts]
        actions.append("Claude Code の別 marketplace から入ったプラグインを確認し、"
                       + "、".join(commands) + " を自分で実行してから、導入をやり直してください。")
    if stale:
        actions.append(
            "Bump the version of " + ", ".join(stale)
            + " with scripts/build-plugin-release.py, then reinstall."
        )
    if stale_grok:
        # Grok はローカル導入のたびにコピーするので、版上げなしの入れ直しで直る。
        actions.append(
            "Reinstall " + ", ".join(stale_grok) + " for Grok by rerunning without --check "
            "and with --trust-grok."
        )
    if grok_gate:
        actions.append(
            "Grok installs only trusted plugins: review the hooks, MCP servers and skills of "
            "the selected plugins, then rerun with --trust-grok."
        )
    if stale_antigravity:
        actions.append(
            "Antigravity の導入先を確認してください。更新する場合は " + "、".join(stale_antigravity)
            + " の版を上げてください。今回の plugin 選択と --platform antigravity を指定し、--check を外して導入してください。"
        )
    if "antigravity" in platform_reports:
        actions.append("Antigravity でフックを確認し、信頼と有効化を判断してから新しいセッションを開始してください。")
    if stale or stale_grok or stale_antigravity:
        status = "stale_runtime"
    else:
        status = ("verified" if check else "installed") if verified else "pending_user_gate"
    next_action = " ".join(actions) or "Review plugin hooks, then start a new session in each product."
    report = {
        "status": status,
        "verified": verified,
        "repo_root": str(catalog.repo_root),
        "cwd_independent": True,
        "plugin_count": len(install_order),
        "requested_plugin_count": len(requested),
        "selected_plugins": list(requested),
        "dependency_closure": list(dependency_closure),
        "install_order": list(install_order),
        "cycle_groups": [list(group) for group in cycle_groups],
        "platforms": platform_reports,
        "plugins": plugin_reports,
        "hook_trust": "user-review-required",
        "next_action": next_action,
    }
    if bundle is not None:
        report["selected_bundle"] = bundle
    if conflicts:
        report["conflicting_plugin_ids"] = conflicts
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=DEFAULT_REPO_ROOT,
        help="Harness のリポジトリルート。既定はこのスクリプトから解決します。",
    )
    parser.add_argument(
        "--platform", default="installed",
        help=(
            "installed (既定) は PATH に CLI がある製品と --agy 指定時の Antigravity。"
            f"明示指定は {','.join(PLATFORM_CLIS)} からカンマ区切りで選び、すべて必須にします。"
        ),
    )
    parser.add_argument(
        "--plugin", action="append", default=[], help="名前で指定した plugin を導入。繰り返し指定できます。"
    )
    parser.add_argument(
        "--all", action="store_true", help="全 plugin を導入。--all、--plugin、--bundle のうち 1 種類を指定します。"
    )
    parser.add_argument("--bundle", help="bundles.json の名前から導入対象を選びます。")
    parser.add_argument("--agy", type=Path, help="Antigravity CLI の実行ファイルを指定します。")
    parser.add_argument("--check", action="store_true", help="導入状態の照合のみ。プラグインやリポジトリを書き換えません。")
    parser.add_argument("--claude-config-dir", type=Path, help="分離した Claude Code 設定ディレクトリ。")
    parser.add_argument("--codex-home", type=Path, help="分離した Codex ホーム。")
    parser.add_argument("--grok-home", type=Path, help="分離した Grok ホーム。")
    parser.add_argument(
        "--antigravity-home", type=Path, metavar="DIR",
        help="分離した Antigravity ホーム。agy に専用の環境変数がないため、agy を呼ぶときだけ HOME を DIR に変えます。",
    )
    parser.add_argument(
        "--trust-grok", action="store_true",
        help="選んだ Grok plugin に信頼を与え、grok plugin install に --trust を渡します。",
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if sum((args.all, bool(args.plugin), args.bundle is not None)) != 1:
            raise InstallError("--all、--plugin、--bundle のうち 1 種類を指定してください。")
        requested = load_catalog(args.repo_root).plugin_names if args.all else tuple(args.plugin)
        platforms, skipped_platforms = select_platforms(
            args.platform, _preferred_cli_path(Path.home(), os.environ.get("PATH", "")), agy=args.agy,
        )
        report = install_local_plugins(
            repo_root=args.repo_root,
            platforms=platforms,
            requested=requested,
            check=args.check,
            claude_config_dir=args.claude_config_dir,
            codex_home=args.codex_home,
            grok_home=args.grok_home,
            trust_grok=args.trust_grok,
            bundle=args.bundle,
            agy=args.agy,
            antigravity_home=args.antigravity_home,
        )
        report["skipped_platforms"] = skipped_platforms
        code = 0 if report.get("verified", True) is not False else 1
    except InstallError as exc:
        report, code = {"status": "invalid", "verified": False, "error": str(exc)}, 3
        if args.bundle is not None:
            report["selected_bundle"] = args.bundle
        if exc.progress is not None:
            report["progress"] = exc.progress
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
