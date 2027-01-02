from __future__ import annotations

import importlib.util
import json
import hashlib
import os
import runpy
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "install-local-plugins.py"
SPEC = importlib.util.spec_from_file_location("install_local_plugins", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


@pytest.fixture(autouse=True)
def _isolate_git_provenance(monkeypatch, tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    # These are CLI/artifact unit tests; temporary copies need no Git provenance.
    monkeypatch.setattr(mod, "_git_snapshot", lambda root: {
        "repository": None, "commit": None, "dirty": None,
    })


def _write_catalogs(
    repo: Path,
    names: tuple[str, ...] = ("alpha", "beta"),
    dependencies: dict[str, list[str]] | None = None,
) -> None:
    claude_root = repo / "marketplaces" / "local"
    (claude_root / ".claude-plugin").mkdir(parents=True)
    (repo / ".agents" / "plugins").mkdir(parents=True)
    plugins = repo / "plugins"
    plugins.mkdir()
    (claude_root / "plugins").symlink_to(plugins, target_is_directory=True)
    for name in names:
        plugin = plugins / name
        (plugin / ".claude-plugin").mkdir(parents=True)
        (plugin / ".codex-plugin").mkdir()
        (plugin / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": name, "version": "1.0.0", "description": "試験用"}), encoding="utf-8"
        )
        (plugin / ".codex-plugin" / "plugin.json").write_text(
            json.dumps({"name": name, "version": "1.0.0"}), encoding="utf-8"
        )
        (plugin / "references").mkdir()
        (plugin / "references" / "package-contract.json").write_text(
            json.dumps({
                "plugin_name": name,
                "depends_on": (dependencies or {}).get(name, []),
            }),
            encoding="utf-8",
        )
    (claude_root / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps(
            {
                "name": "harness-local",
                "plugins": [
                    {"name": name, "source": f"./plugins/{name}"} for name in names
                ],
            }
        ),
        encoding="utf-8",
    )
    (repo / ".agents" / "plugins" / "marketplace.json").write_text(
        json.dumps(
            {
                "name": "harness",
                "plugins": [
                    {
                        "name": name,
                        "source": {"source": "local", "path": f"./plugins/{name}"},
                    }
                    for name in names
                ],
            }
        ),
        encoding="utf-8",
    )


def _write_runtime_manifest(root: Path, platform: str, name: str, version="1.0.0") -> None:
    # Grok は Claude Code の manifest をそのまま読む。
    manifest_dir = root / (".codex-plugin" if platform == "codex" else ".claude-plugin")
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / "plugin.json").write_text(
        json.dumps({"name": name, "version": version}), encoding="utf-8"
    )


def _write_runtime_copy(repo: Path, root: Path, name: str) -> None:
    """Mirror the source plugin the way a CLI copy install delivers it."""
    shutil.copytree(repo / "plugins" / name, root, dirs_exist_ok=True)


def _write_hook(root: Path, command: str = "true") -> str:
    path = root / "hooks" / "hooks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({
        "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": command}]}]}
    }).encode()
    path.write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def _fake_cli_identities(monkeypatch) -> None:
    monkeypatch.setattr(
        mod,
        "_cli_identity",
        lambda name, env: {
            "cli_path": f"/opt/{name}/bin/{name}",
            "cli_version": f"{name} test-version",
        },
        raising=False,
    )


def _bare_command(command: list[str]) -> list[str]:
    return [Path(command[0]).name, *command[1:]]


def test_catalog_uses_distinct_absolute_roots_and_equal_plugin_sets(tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo)

    catalog = mod.load_catalog(repo)

    assert catalog.repo_root == repo.resolve()
    assert catalog.claude_root == (repo / "marketplaces" / "local").resolve()
    assert catalog.codex_root == repo.resolve()
    assert catalog.plugin_names == ("alpha", "beta")


def test_catalog_rejects_platform_plugin_set_drift(tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo)
    codex_path = repo / ".agents" / "plugins" / "marketplace.json"
    payload = json.loads(codex_path.read_text(encoding="utf-8"))
    payload["plugins"].pop()
    codex_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(mod.InstallError, match="catalogs disagree"):
        mod.load_catalog(repo)


def test_catalog_rejects_legacy_bundles_in_plugin_manifest(tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    manifest = repo / "plugins" / "alpha" / ".claude-plugin" / "plugin.json"
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["bundles"] = ["all"]
    manifest.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(mod.InstallError, match="bundles belongs in marketplace metadata"):
        mod.load_catalog(repo)


def test_install_both_registers_absolute_roots_and_user_scope(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo)
    claude_cache = tmp_path / "claude-cache"
    codex_cache = tmp_path / "codex-cache"
    for root in (claude_cache, codex_cache):
        for name in ("alpha", "beta"):
            _write_runtime_copy(repo, root / name, name)
    _fake_cli_identities(monkeypatch)
    calls: list[list[str]] = []
    state = {"claude_installed": False, "codex_installed": False}

    def fake_execute(command, *, env, expect_json):
        calls.append(command)
        bare = _bare_command(command)
        if bare[:4] == ["claude", "plugin", "validate", "--strict"]:
            return "valid"
        if bare == ["claude", "plugin", "marketplace", "list", "--json"]:
            return []
        if bare[:4] == ["claude", "plugin", "marketplace", "add"]:
            assert bare[4] == str((repo / "marketplaces" / "local").resolve())
            assert bare[5:] == ["--scope", "user"]
            return "added"
        if bare[:3] == ["claude", "plugin", "install"]:
            assert bare[3:5] == ["--scope", "user"]
            assert bare[5].endswith("@harness-local")
            state["claude_installed"] = True
            return "installed"
        if bare == ["claude", "plugin", "list", "--json"]:
            if not state["claude_installed"]:
                return []
            return [
                {
                    "id": f"{name}@harness-local",
                    "scope": "user",
                    "enabled": True,
                    "installPath": str((claude_cache / name).resolve()),
                    "version": "1.0.0",
                }
                for name in ("alpha", "beta")
            ]
        if bare == ["codex", "plugin", "marketplace", "list", "--json"]:
            return {"marketplaces": []}
        if bare[:4] == ["codex", "plugin", "marketplace", "add"]:
            assert bare[4] == str(repo.resolve())
            assert bare[5:] == ["--json"]
            return {"marketplaceName": "harness", "alreadyAdded": False}
        if bare[:3] == ["codex", "plugin", "add"]:
            state["codex_installed"] = True
            name = bare[3].split("@", 1)[0]
            return {
                "pluginId": bare[3],
                "installedPath": str((codex_cache / name).resolve()),
                "version": "1.0.0",
            }
        if bare == ["codex", "plugin", "list", "--json"]:
            if not state["codex_installed"]:
                return {"installed": []}
            return {
                "installed": [
                    {
                        "pluginId": f"{name}@harness",
                        "installed": True,
                        "enabled": True,
                        "version": "1.0.0",
                        "source": {
                            "source": "local",
                            "path": str((codex_cache / name).resolve()),
                        },
                    }
                    for name in ("alpha", "beta")
                ]
            }
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    report = mod.install_local_plugins(
        repo_root=repo,
        platforms=("claude", "codex"),
        requested=("alpha", "beta"),
        check=False,
        claude_config_dir=tmp_path / "claude-home",
        codex_home=tmp_path / "codex-home",
    )

    assert report["status"] == "installed"
    assert report["cwd_independent"] is True
    assert report["plugin_count"] == 2
    assert report["platforms"]["claude"]["scope"] == "user"
    assert report["platforms"]["codex"]["scope"] == "user-global"
    assert all(Path(item["installed_path"]).is_absolute() for item in report["plugins"])
    assert report["platforms"]["claude"]["cli_path"] == "/opt/claude/bin/claude"
    assert report["platforms"]["codex"]["cli_path"] == "/opt/codex/bin/codex"
    assert {item["artifact_mode"] for item in report["plugins"]} == {"copy"}
    assert all(item["source_path"] and item["runtime_path"] for item in report["plugins"])
    assert all(item["manifest_version"] == "1.0.0" for item in report["plugins"])
    assert all(len(item["source_digest"]) == 64 for item in report["plugins"])
    assert all(len(item["runtime_digest"]) == 64 for item in report["plugins"])
    assert all(item["activation"] == {
        "installed": "verified",
        "enabled": "verified",
        "trust": "pending_user_gate",
        "new_session": "pending_user_gate",
        "runtime": "verified",
    } for item in report["plugins"])
    assert report["dependency_closure"] == []
    assert report["cycle_groups"] == []
    assert all(item["scc_members"] == [item["plugin"]] for item in report["plugins"])


def test_check_mode_is_read_only_and_accepts_single_platform(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    cache = tmp_path / "cache" / "alpha"
    _write_runtime_copy(repo, cache, "alpha")
    _fake_cli_identities(monkeypatch)
    calls: list[list[str]] = []

    def fake_execute(command, *, env, expect_json):
        calls.append(command)
        bare = _bare_command(command)
        if bare[:4] == ["claude", "plugin", "validate", "--strict"]:
            return "valid"
        if bare == ["claude", "plugin", "marketplace", "list", "--json"]:
            return [
                {
                    "name": "harness-local",
                    "source": "directory",
                    "path": str((repo / "marketplaces" / "local").resolve()),
                }
            ]
        if bare == ["claude", "plugin", "list", "--json"]:
            return [
                {
                    "id": "alpha@harness-local",
                    "scope": "user",
                    "enabled": True,
                    "installPath": str(cache.resolve()),
                    "version": "1.0.0",
                }
            ]
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    report = mod.install_local_plugins(
        repo_root=repo,
        platforms=("claude",),
        requested=("alpha",),
        check=True,
        claude_config_dir=None,
        codex_home=None,
    )

    assert report["status"] == "verified"
    assert not any("add" in command or "install" in command for command in calls)


def test_same_version_runtime_with_older_content_is_stale(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    cache = tmp_path / "cache" / "alpha"
    _write_runtime_copy(repo, cache, "alpha")
    (repo / "plugins" / "alpha" / "references" / "rules.md").write_text("new", encoding="utf-8")
    (cache / "references" / "rules.md").write_text("old", encoding="utf-8")
    _fake_cli_identities(monkeypatch)

    def fake_execute(command, *, env, expect_json):
        bare = _bare_command(command)
        if bare[:4] == ["claude", "plugin", "validate", "--strict"]:
            return "valid"
        if bare == ["claude", "plugin", "marketplace", "list", "--json"]:
            return [{
                "name": "harness-local",
                "source": "directory",
                "path": str((repo / "marketplaces" / "local").resolve()),
            }]
        if bare == ["claude", "plugin", "list", "--json"]:
            return [{
                "id": "alpha@harness-local",
                "scope": "user",
                "enabled": True,
                "installPath": str(cache.resolve()),
                "version": "1.0.0",
            }]
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    report = mod.install_local_plugins(
        repo_root=repo,
        platforms=("claude",),
        requested=("alpha",),
        check=True,
        claude_config_dir=None,
        codex_home=None,
    )

    plugin = report["plugins"][0]
    assert report["verified"] is False
    assert report["status"] == "stale_runtime"
    assert "alpha@harness-local" in report["next_action"]
    assert "build-plugin-release.py" in report["next_action"]
    assert plugin["verification_status"] == "stale_runtime"
    assert plugin["activation"]["runtime"] == "stale"
    assert plugin["source_digest"] != plugin["runtime_digest"]


def test_tree_digest_ignores_cli_markers_and_symlink_spelling(tmp_path):
    source = tmp_path / "source"
    (source / "fw" / "Versions" / "7").mkdir(parents=True)
    (source / "fw" / "Versions" / "7" / "lib").write_text("bin", encoding="utf-8")
    (source / "fw" / "Versions" / "Current").symlink_to("7")
    (source / "fw" / "lib").symlink_to("Versions/Current/lib")
    (source / "outside").symlink_to("/usr/bin/env")
    runtime = tmp_path / "runtime"
    shutil.copytree(source, runtime, symlinks=True)
    (runtime / "fw" / "lib").unlink()
    (runtime / "fw" / "lib").symlink_to("Versions/7/lib")
    (runtime / ".in_use").mkdir()
    (runtime / ".orphaned_at").write_text("1759000000", encoding="utf-8")

    assert mod._tree_digest(source) == mod._tree_digest(runtime)

    (runtime / "outside").unlink()
    (runtime / "outside").symlink_to("/bin/sh")
    assert mod._tree_digest(source) != mod._tree_digest(runtime)


def test_handoff_and_desktop_metadata_do_not_make_runtime_stale(tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    runtime = tmp_path / "runtime"
    _write_runtime_copy(repo, runtime, "alpha")
    source = repo / "plugins" / "alpha"
    handoff = source / ".claude" / "handoff" / "session.md"
    handoff.parent.mkdir(parents=True)
    handoff.write_text("local session notes")
    (source / ".DS_Store").write_bytes(b"desktop metadata")
    (runtime / "references" / ".DS_Store").write_bytes(b"different desktop metadata")
    catalog = mod.load_catalog(repo)

    def receipt():
        return mod._artifact_receipt(
            catalog=catalog, platform="claude", name="alpha",
            plugin_id="alpha@harness-local", runtime_value=str(runtime),
            reported_version="1.0.0",
        )

    assert receipt()["verified"] is True
    handoff.write_text("updated session notes")
    assert receipt()["verified"] is True
    # The similarly named delivery asset is not a session-note exclusion.
    asset = source / "references" / "handoff" / "guide.md"
    asset.parent.mkdir()
    asset.write_text("real delivered content")
    assert receipt()["verification_status"] == "stale_runtime"


@pytest.mark.parametrize("check", [False, True])
def test_codex_wrong_marketplace_source_fails_before_mutation(monkeypatch, tmp_path, check):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    catalog = mod.load_catalog(repo)
    _fake_cli_identities(monkeypatch)
    calls = []

    def fake_execute(command, **kwargs):
        calls.append(_bare_command(command))
        return {"marketplaces": [{"name": "harness", "path": str(tmp_path / "other")}]}

    monkeypatch.setattr(mod, "_execute", fake_execute)
    with pytest.raises(mod.InstallError, match="different source"):
        mod._install_codex(catalog=catalog, requested=("alpha",), env={}, check=check)
    assert calls == [["codex", "plugin", "marketplace", "list", "--json"]]


def test_codex_same_source_reinstall_keeps_registration_and_verifies(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    catalog = mod.load_catalog(repo)
    _fake_cli_identities(monkeypatch)
    calls = []

    def fake_execute(command, **kwargs):
        bare = _bare_command(command)
        calls.append(bare)
        if bare == ["codex", "plugin", "marketplace", "list", "--json"]:
            return {"marketplaces": [{"name": "harness", "path": str(repo)}]}
        if bare[:4] == ["codex", "plugin", "marketplace", "add"]:
            return {"marketplaceName": "harness", "alreadyAdded": True}
        if bare[:3] == ["codex", "plugin", "add"]:
            return {"pluginId": "alpha@harness", "alreadyInstalled": True}
        if bare == ["codex", "plugin", "list", "--json"]:
            return {"installed": [{
                "pluginId": "alpha@harness", "installed": True, "enabled": True,
                "version": "1.0.0", "source": {"path": str(repo / "plugins" / "alpha")},
            }]}
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    for _ in range(2):
        _, plugins = mod._install_codex(catalog=catalog, requested=("alpha",), env={}, check=False)
        assert plugins[0]["verified"] is True
    assert calls[0] == calls[4] == ["codex", "plugin", "marketplace", "list", "--json"]


def test_claude_nonempty_list_errors_are_pending_activation_not_verified(
    monkeypatch, tmp_path
):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    cache = tmp_path / "cache" / "alpha"
    _write_runtime_manifest(cache, "claude", "alpha")
    _fake_cli_identities(monkeypatch)

    def fake_execute(command, *, env, expect_json):
        bare = _bare_command(command)
        if bare[:4] == ["claude", "plugin", "validate", "--strict"]:
            return "valid"
        if bare == ["claude", "plugin", "marketplace", "list", "--json"]:
            return [{"name": "harness-local", "path": str((repo / "marketplaces/local").resolve())}]
        if bare == ["claude", "plugin", "list", "--json"]:
            return [{
                "id": "alpha@harness-local",
                "scope": "user",
                "enabled": True,
                "installPath": str(cache),
                "version": "1.0.0",
                "errors": ["hook trust is required"],
            }]
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    report = mod.install_local_plugins(
        repo_root=repo,
        platforms=("claude",),
        requested=("alpha",),
        check=True,
        claude_config_dir=None,
        codex_home=None,
    )

    assert report["status"] == "pending_user_gate"
    assert report["verified"] is False
    plugin = report["plugins"][0]
    assert plugin["verification_status"] == "not_verified"
    assert plugin["activation"]["runtime"] == "failed"
    assert plugin["activation_errors"] == ["hook trust is required"]


def test_same_hook_multi_activation_is_enumerated_and_never_auto_disabled(
    monkeypatch, tmp_path
):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    current = tmp_path / "cache" / "current"
    stale = tmp_path / "cache" / "stale"
    for runtime in (current, stale):
        _write_runtime_manifest(runtime, "claude", "alpha")
    digest = _write_hook(current)
    assert _write_hook(stale) == digest
    _fake_cli_identities(monkeypatch)
    calls = []

    def fake_execute(command, *, env, expect_json):
        calls.append(_bare_command(command))
        bare = calls[-1]
        if bare[:4] == ["claude", "plugin", "validate", "--strict"]:
            return "valid"
        if bare == ["claude", "plugin", "marketplace", "list", "--json"]:
            return [{"name": "harness-local", "path": str((repo / "marketplaces/local").resolve())}]
        if bare == ["claude", "plugin", "list", "--json"]:
            return [
                {
                    "id": "alpha@harness-local", "scope": "user", "enabled": True,
                    "installPath": str(current), "version": "1.0.0", "errors": [],
                },
                {
                    "id": "alpha@old-market", "scope": "project", "enabled": True,
                    "installPath": str(stale), "version": "1.0.0", "errors": [],
                },
            ]
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    report = mod.install_local_plugins(
        repo_root=repo,
        platforms=("claude",),
        requested=("alpha",),
        check=True,
        claude_config_dir=None,
        codex_home=None,
    )

    plugin = report["plugins"][0]
    assert report["status"] == "pending_user_gate"
    assert report["verified"] is False
    assert plugin["same_hook_multiple_activation"] is True
    assert {item["scope"] for item in plugin["activation_collisions"]} == {"user", "project"}
    assert {item["marketplace"] for item in plugin["activation_collisions"]} == {
        "harness-local", "old-market",
    }
    assert {item["runtime_path"] for item in plugin["activation_collisions"]} == {
        str(current.resolve()), str(stale.resolve()),
    }
    assert {item["hook_digest"] for item in plugin["activation_collisions"]} == {digest}
    assert not any("disable" in command for command in calls)


def test_wrong_existing_marketplace_source_fails_closed(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))

    _fake_cli_identities(monkeypatch)

    def fake_execute(command, *, env, expect_json):
        bare = _bare_command(command)
        if bare == ["claude", "plugin", "list", "--json"]:
            return []
        if bare[:4] == ["claude", "plugin", "validate", "--strict"]:
            return "valid"
        if bare == ["claude", "plugin", "marketplace", "list", "--json"]:
            return [
                {
                    "name": "harness-local",
                    "source": "directory",
                    "path": str((tmp_path / "different").resolve()),
                }
            ]
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    with pytest.raises(mod.InstallError, match="different source"):
        mod.install_local_plugins(
            repo_root=repo,
            platforms=("claude",),
            requested=("alpha",),
            check=False,
            claude_config_dir=None,
            codex_home=None,
        )


def test_cli_path_preference_is_independent_from_shell_cwd(tmp_path):
    local_bin = tmp_path / ".local" / "bin"
    volta_bin = tmp_path / ".volta" / "bin"
    local_bin.mkdir(parents=True)
    volta_bin.mkdir(parents=True)

    value = mod._preferred_cli_path(tmp_path, "/opt/homebrew/bin:/usr/bin")

    assert value.split(":")[:2] == [str(local_bin), str(volta_bin)]
    assert value.endswith("/opt/homebrew/bin:/usr/bin")


def test_cli_identity_preserves_executable_shim_path(monkeypatch, tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    target = bin_dir / "volta-shim"
    target.touch()
    executable = bin_dir / "codex"
    executable.symlink_to(target)
    commands = []
    monkeypatch.setattr(mod.shutil, "which", lambda name, path=None: str(executable))
    monkeypatch.setattr(
        mod,
        "_execute",
        lambda command, *, env, expect_json: commands.append(command) or "codex 1.0",
    )

    identity = mod._cli_identity("codex", {"PATH": str(bin_dir)})

    assert identity["cli_path"] == str(executable.absolute())
    assert commands == [[str(executable.absolute()), "--version"]]


def test_execute_parses_json_and_reports_cli_failures(monkeypatch):
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout='{"ok": true}\n', stderr=""
        ),
    )
    assert mod._execute(["tool", "x"], env={}, expect_json=True) == {"ok": True}
    assert mod._execute(["tool", "x"], env={}, expect_json=False) == '{"ok": true}'

    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=2, stdout="", stderr="bad input"
        ),
    )
    with pytest.raises(mod.InstallError, match=r"command failed \(2\)"):
        mod._execute(["tool", "x"], env={}, expect_json=True)


def test_execute_rejects_invalid_json_and_missing_cli(monkeypatch):
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="nope", stderr=""),
    )
    with pytest.raises(mod.InstallError, match="did not return JSON"):
        mod._execute(["tool"], env={}, expect_json=True)

    def missing(*args, **kwargs):
        raise OSError("missing")

    monkeypatch.setattr(mod.subprocess, "run", missing)
    with pytest.raises(mod.InstallError, match="cannot execute tool CLI"):
        mod._execute(["tool"], env={}, expect_json=False)


def test_claude_existing_user_install_is_updated(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    catalog = mod.load_catalog(repo)
    cache = tmp_path / "cache" / "alpha"
    _write_runtime_manifest(cache, "claude", "alpha")
    _fake_cli_identities(monkeypatch)
    calls = []
    list_calls = 0

    def fake_execute(command, *, env, expect_json):
        nonlocal list_calls
        calls.append(command)
        bare = _bare_command(command)
        if bare[:4] == ["claude", "plugin", "validate", "--strict"]:
            return "valid"
        if bare == ["claude", "plugin", "marketplace", "list", "--json"]:
            return [{"name": "harness-local", "path": str(catalog.claude_root)}]
        if bare == ["claude", "plugin", "marketplace", "update", "harness-local"]:
            return "updated"
        if bare == ["claude", "plugin", "list", "--json"]:
            list_calls += 1
            return [{
                "id": "alpha@harness-local",
                "scope": "user",
                "enabled": True,
                "installPath": str(cache),
                "version": "1.0.0",
            }]
        if bare == [
            "claude", "plugin", "update", "--scope", "user", "alpha@harness-local"
        ]:
            return "updated"
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    report, plugins = mod._install_claude(
        catalog=catalog, requested=("alpha",), env={}, check=False
    )

    assert report["plugin_count"] == 1
    assert plugins[0]["plugin_id"] == "alpha@harness-local"
    assert list_calls == 3


def test_codex_check_verifies_marketplace_and_plugin(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    catalog = mod.load_catalog(repo)
    cache = tmp_path / "codex" / "alpha"
    _write_runtime_manifest(cache, "codex", "alpha")
    _fake_cli_identities(monkeypatch)

    def fake_execute(command, *, env, expect_json):
        bare = _bare_command(command)
        if bare == ["codex", "plugin", "marketplace", "list", "--json"]:
            return {
                "marketplaces": [{
                    "name": "harness",
                    "marketplaceSource": {
                        "sourceType": "local",
                        "source": str(repo.resolve()),
                    },
                }]
            }
        if bare == ["codex", "plugin", "list", "--json"]:
            return {
                "installed": [{
                    "pluginId": "alpha@harness",
                    "installed": True,
                    "enabled": True,
                    "version": "1.0.0",
                    "source": {"source": "local", "path": str(cache)},
                }]
            }
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    report, plugins = mod._install_codex(
        catalog=catalog, requested=("alpha",), env={}, check=True
    )
    assert report["scope"] == "user-global"
    assert plugins[0]["installed_path"] == str(cache.resolve())
    assert plugins[0]["source_path"] == str((repo / "plugins" / "alpha").resolve())
    assert plugins[0]["runtime_path"] == str(cache.resolve())
    assert plugins[0]["artifact_mode"] == "copy"
    assert plugins[0]["manifest_version"] == "1.0.0"


@pytest.mark.parametrize(
    ("patch", "message"),
    [
        ({"enabled": False}, "verification failed"),
        ({"version": "9.9.9"}, "version mismatch"),
        ({"source": {"source": "local", "path": "/missing/runtime"}}, "install path"),
    ],
)
def test_codex_check_rejects_disabled_mismatched_or_missing_runtime(
    monkeypatch, tmp_path, patch, message
):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    catalog = mod.load_catalog(repo)
    runtime = tmp_path / "runtime" / "alpha"
    _write_runtime_manifest(runtime, "codex", "alpha")
    _fake_cli_identities(monkeypatch)
    installed = {
        "pluginId": "alpha@harness",
        "installed": True,
        "enabled": True,
        "version": "1.0.0",
        "source": {"source": "local", "path": str(runtime)},
    }
    installed.update(patch)

    def fake_execute(command, *, env, expect_json):
        bare = _bare_command(command)
        if bare == ["codex", "plugin", "marketplace", "list", "--json"]:
            return {"marketplaces": [{
                "name": "harness",
                "marketplaceSource": {"sourceType": "local", "source": str(repo.resolve())},
            }]}
        if bare == ["codex", "plugin", "list", "--json"]:
            return {"installed": [installed]}
        raise AssertionError(command)

    monkeypatch.setattr(mod, "_execute", fake_execute)
    with pytest.raises(mod.InstallError, match=message):
        mod._install_codex(catalog=catalog, requested=("alpha",), env={}, check=True)


def test_dependency_closure_expands_and_orders_selected_plugins(tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(
        repo,
        ("app", "base", "middle"),
        {"app": ["middle"], "middle": ["base"]},
    )
    catalog = mod.load_catalog(repo)

    order, closure, cycle_groups = mod.resolve_dependency_order(catalog, ("app",))

    assert order == ("base", "middle", "app")
    assert closure == ("base", "middle")
    assert cycle_groups == ()


def test_dependency_cycle_is_a_deterministic_joint_install_scc(tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha", "beta"), {"alpha": ["beta"], "beta": ["alpha"]})
    catalog = mod.load_catalog(repo)

    order, closure, cycle_groups = mod.resolve_dependency_order(catalog, ("beta",))

    assert order == ("alpha", "beta")
    assert closure == ("alpha",)
    assert cycle_groups == (("alpha", "beta"),)


def test_dependency_cycle_receipt_records_scc_members(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha", "beta"), {"alpha": ["beta"], "beta": ["alpha"]})

    def fake_install(*, catalog, requested, env, check, progress):
        assert requested == ("alpha", "beta")
        return {"plugin_count": 2}, [
            {"plugin": name, "plugin_id": f"{name}@harness"} for name in requested
        ]

    monkeypatch.setattr(mod, "_install_codex", fake_install)
    report = mod.install_local_plugins(
        repo_root=repo,
        platforms=("codex",),
        requested=("beta",),
        check=True,
        claude_config_dir=None,
        codex_home=None,
    )

    assert report["cycle_groups"] == [["alpha", "beta"]]
    assert report["install_order"] == ["alpha", "beta"]
    assert [item["scc_members"] for item in report["plugins"]] == [
        ["alpha", "beta"],
        ["alpha", "beta"],
    ]


def test_dangling_dependency_remains_fail_closed(tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",), {"alpha": ["outside"]})
    catalog = mod.load_catalog(repo)

    with pytest.raises(mod.InstallError, match="same marketplace/source"):
        mod.resolve_dependency_order(catalog, ("alpha",))


@pytest.mark.parametrize(
    ("platforms", "requested", "message"),
    [
        ((), ("alpha",), "platforms"),
        (("other",), ("alpha",), "platforms"),
        (("claude",), ("missing",), "unknown local plugins"),
        (("claude",), (), "at least one plugin"),
        (("claude",), ("alpha", "alpha"), "duplicates"),
    ],
)
def test_install_request_validation(platforms, requested, message, tmp_path):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    with pytest.raises(mod.InstallError, match=message):
        mod.install_local_plugins(
            repo_root=repo,
            platforms=platforms,
            requested=requested,
            check=True,
            claude_config_dir=None,
            codex_home=None,
        )


def test_main_defaults_to_all_and_prints_receipt(monkeypatch, tmp_path, capsys):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    captured = {}

    def fake_install(**kwargs):
        captured.update(kwargs)
        return {"status": "verified"}

    monkeypatch.setattr(mod, "install_local_plugins", fake_install)
    code = mod.main([
        "--repo-root", str(repo), "--platform", "codex", "--all", "--check"
    ])

    assert code == 0
    assert captured["requested"] == ("alpha",)
    assert captured["platforms"] == ("codex",)
    assert json.loads(capsys.readouterr().out)["status"] == "verified"


def test_main_requires_explicit_all_or_plugin(tmp_path, capsys):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))

    code = mod.main(["--repo-root", str(repo), "--platform", "codex", "--check"])

    assert code == 3
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "invalid"
    assert all(option in payload["error"] for option in ("--all", "--plugin", "--bundle"))


def _fake_cli_dir(tmp_path: Path, names: tuple[str, ...]) -> str:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in names:
        cli = bin_dir / name
        cli.write_text("#!/bin/sh\n", encoding="utf-8")
        cli.chmod(0o755)
    return str(bin_dir)


@pytest.mark.parametrize(
    ("present", "chosen", "skipped"),
    [
        (("claude", "codex", "grok", "agy"), ("claude", "codex", "grok", "antigravity"), []),
        (("claude", "codex"), ("claude", "codex"), ["grok", "antigravity"]),
        (("claude",), ("claude",), ["codex", "grok", "antigravity"]),
        (("codex",), ("codex",), ["claude", "grok", "antigravity"]),
        (("grok",), ("grok",), ["claude", "codex", "antigravity"]),
        (("agy",), ("antigravity",), ["claude", "codex", "grok"]),
    ],
)
def test_installed_platform_uses_only_clis_on_path(tmp_path, present, chosen, skipped):
    platforms, skipped_rows = mod.select_platforms("installed", _fake_cli_dir(tmp_path, present))

    assert platforms == chosen
    assert [row["platform"] for row in skipped_rows] == skipped
    assert all("not on PATH" in row["reason"] for row in skipped_rows)


def test_installed_platform_without_any_cli_names_all_four_products(tmp_path):
    with pytest.raises(mod.InstallError, match="Claude Code・Codex・Grok・Antigravity"):
        mod.select_platforms("installed", _fake_cli_dir(tmp_path, ()))


def test_explicit_platform_keeps_its_requirement(tmp_path):
    path = _fake_cli_dir(tmp_path, ())

    assert mod.select_platforms("claude,codex", path) == (("claude", "codex"), [])
    assert mod.select_platforms("codex", path) == (("codex",), [])
    # 並べた順によらず、Antigravity は最後に導入する。
    assert mod.select_platforms("antigravity, grok, claude", path) == (("claude", "grok", "antigravity"), [])


@pytest.mark.parametrize("choice", ["both", "", "claude,", "claude,claude", "agy"])
def test_platform_list_rejects_unknown_empty_or_duplicate_names(tmp_path, choice):
    with pytest.raises(mod.InstallError, match="comma-separated subset of claude,codex,grok"):
        mod.select_platforms(choice, _fake_cli_dir(tmp_path, ("claude", "codex", "grok")))


def test_main_default_installs_only_the_cli_on_path(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    bin_path = _fake_cli_dir(tmp_path, ("codex",))
    captured = {}

    def fake_install(**kwargs):
        captured.update(kwargs)
        return {"status": "verified"}

    monkeypatch.setattr(mod, "install_local_plugins", fake_install)
    monkeypatch.setattr(mod, "_preferred_cli_path", lambda home, path: bin_path)
    code = mod.main(["--repo-root", str(repo), "--all", "--check"])

    assert code == 0
    assert captured["platforms"] == ("codex",)
    assert json.loads(capsys.readouterr().out)["skipped_platforms"] == [
        {"platform": "claude", "reason": "claude CLI is not on PATH"},
        {"platform": "grok", "reason": "grok CLI is not on PATH"},
        {"platform": "antigravity", "reason": "agy CLI is not on PATH"},
    ]


def test_non_utf8_manifest_has_an_invalid_receipt(tmp_path, capsys):
    repo = tmp_path / "repo"
    _write_catalogs(repo)
    (repo / "plugins/alpha/.claude-plugin/plugin.json").write_bytes(b"\xff")
    assert mod.main(["--repo-root", str(repo), "--all", "--check"]) == 3
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "invalid"
    assert "cannot read marketplace JSON" in payload["error"]


def test_cli_output_decoding_failure_is_an_install_error():
    with pytest.raises(mod.InstallError, match="CLI output is not UTF-8"):
        mod._execute(
            [sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes([255]))"],
            env={}, expect_json=True,
        )


@pytest.mark.parametrize(("platform", "marketplace", "operation"), [
    ("claude", "harness-local", "install"),
    ("codex", "harness", "add"),
])
def test_partial_install_receipt_identifies_completed_cli_calls(
    monkeypatch, tmp_path, capsys, platform, marketplace, operation,
):
    repo = tmp_path / "repo"
    _write_catalogs(repo)
    _fake_cli_identities(monkeypatch)

    def fake_execute(command, **kwargs):
        args = command[1:]
        if args[:3] == ["plugin", "marketplace", "list"]:
            return [] if platform == "claude" else {"marketplaces": []}
        if f"beta@{marketplace}" in args:
            raise mod.InstallError("second plugin failed")
        if args[:2] == ["plugin", "list"]:
            return []
        return {"marketplaceName": marketplace}

    monkeypatch.setattr(mod, "_execute", fake_execute)
    assert mod.main(["--repo-root", str(repo), "--platform", platform, "--all"]) == 3
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "invalid"
    assert payload["progress"] == {
        "platform": platform,
        "completed_platforms": [],
        "phase": f"plugin-{operation}",
        "plugin_id": f"beta@{marketplace}",
        "completed_plugin_commands": [f"alpha@{marketplace}"],
    }


def test_main_rejects_all_plus_plugin(tmp_path, capsys):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    code = mod.main([
        "--repo-root", str(repo), "--all", "--plugin", "alpha"
    ])
    assert code == 3
    assert json.loads(capsys.readouterr().out)["status"] == "invalid"


class _FakeGrok:
    """grok plugin の validate・list・install・uninstall を、導入済みの一覧だけで真似る。

    実物と同じく install は source のコピーを作り、同名がすでに入っていれば失敗する。
    """

    def __init__(self, runtime_root: Path):
        self.runtime_root = runtime_root
        self.entries: dict[str, Path] = {}
        self.sources: dict[str, Path] = {}
        self.calls: list[list[str]] = []

    def __call__(self, command, *, env, expect_json):
        bare = _bare_command(command)
        self.calls.append(bare)
        if bare[:3] == ["grok", "plugin", "validate"]:
            return "valid"
        if bare == ["grok", "plugin", "list", "--json"]:
            return [
                {
                    "status": "installed",
                    "name": name,
                    "repo_key": f"{name}-key",
                    "version": "1.0.0",
                    "path": str(path),
                    "source": str(self.sources[name]),
                    "marketplace": None,
                }
                for name, path in self.entries.items()
            ]
        if bare[:3] == ["grok", "plugin", "install"] and bare[4:] == ["--trust"]:
            source = Path(bare[3])
            if source.name in self.entries:
                raise mod.InstallError(f"repo '{source.name}' already installed")
            runtime = self.runtime_root / f"{source.name}-{len(self.calls)}"
            shutil.copytree(source, runtime)
            self.entries[source.name] = runtime
            self.sources[source.name] = source
            return ""
        if bare[:3] == ["grok", "plugin", "uninstall"] and bare[4:] == ["--keep-data"]:
            self.entries.pop(bare[3])
            return ""
        raise AssertionError(command)

    def verbs(self) -> list[str]:
        return [call[2] for call in self.calls]


def _grok_setup(monkeypatch, tmp_path) -> tuple[Path, Path, _FakeGrok]:
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    _fake_cli_identities(monkeypatch)
    grok = _FakeGrok(tmp_path / "grok-home" / "installed-plugins")
    monkeypatch.setattr(mod, "_execute", grok)
    return repo, (repo / "plugins" / "alpha").resolve(), grok


def _grok_install(repo: Path, *, check: bool = False, trust: bool = True) -> dict:
    return mod.install_local_plugins(
        repo_root=repo,
        platforms=("grok",),
        requested=("alpha",),
        check=check,
        claude_config_dir=None,
        codex_home=None,
        trust_grok=trust,
    )


def test_grok_without_trust_only_validates_and_returns_the_user_gate(monkeypatch, tmp_path):
    repo, source, grok = _grok_setup(monkeypatch, tmp_path)

    report = _grok_install(repo, trust=False)

    assert grok.verbs() == ["validate"]
    assert not grok.entries
    assert report["status"] == "pending_user_gate"
    assert report["verified"] is False
    assert report["platforms"]["grok"]["trust"] == "pending_user_gate"
    assert report["platforms"]["grok"]["pending_commands"] == [
        f"/opt/grok/bin/grok plugin install {source} --trust"
    ]
    assert report["plugins"][0]["verification_status"] == "pending_user_gate"
    assert "--trust-grok" in report["next_action"]


def test_grok_trusted_install_copies_once_then_reruns_without_mutation(monkeypatch, tmp_path):
    repo, source, grok = _grok_setup(monkeypatch, tmp_path)

    first = _grok_install(repo)

    assert grok.verbs() == ["validate", "list", "install", "list"]
    assert ["grok", "plugin", "install", str(source), "--trust"] in grok.calls
    assert first["status"] == "installed"
    assert first["verified"] is True
    assert first["platforms"]["grok"]["trust"] == "verified"
    (plugin,) = first["plugins"]
    assert plugin["artifact_mode"] == "copy"
    assert plugin["source_digest"] == plugin["runtime_digest"]
    assert plugin["activation"]["trust"] == "verified"
    assert plugin["repo_key"] == "alpha-key"

    grok.calls.clear()
    again = _grok_install(repo)

    assert grok.verbs() == ["validate", "list", "list"]
    assert again["verified"] is True


def test_grok_changed_plugin_is_stale_until_reinstalled_with_its_data_kept(
    monkeypatch, tmp_path
):
    repo, source, grok = _grok_setup(monkeypatch, tmp_path)
    _grok_install(repo)
    (source / "references" / "new.md").write_text("changed\n", encoding="utf-8")

    grok.calls.clear()
    checked = _grok_install(repo, check=True)

    assert grok.verbs() == ["validate", "list"]
    assert checked["status"] == "stale_runtime"
    assert "Reinstall alpha for Grok" in checked["next_action"]
    # Grok は導入のたびにコピーするので、版上げを求めない。
    assert "Bump the version" not in checked["next_action"]

    grok.calls.clear()
    repaired = _grok_install(repo)

    assert grok.verbs() == ["validate", "list", "uninstall", "install", "list"]
    assert ["grok", "plugin", "uninstall", "alpha", "--keep-data"] in grok.calls
    assert repaired["verified"] is True


@pytest.mark.parametrize("check", [True, False])
def test_grok_plugin_from_another_source_fails_before_mutation(monkeypatch, tmp_path, check):
    repo, source, grok = _grok_setup(monkeypatch, tmp_path)
    elsewhere = tmp_path / "elsewhere" / "alpha"
    shutil.copytree(source, elsewhere)
    grok.entries["alpha"] = elsewhere
    grok.sources["alpha"] = elsewhere

    with pytest.raises(mod.InstallError, match="different source"):
        _grok_install(repo, check=check)

    assert not {"install", "uninstall"} & set(grok.verbs())



class _FakeAntigravity:
    def __init__(self, runtime: Path, agy: Path):
        self.runtime = runtime
        self.agy = agy
        self.entries = []
        self.findings = [{"severity": "note"}]
        self.calls = []
        self.object_list = False
        self.corrupt = False
        self.report_path = False
        self.omit_from_list = False

    def validate(self, command, **kwargs):
        if command[0] == "git":
            return SimpleNamespace(returncode=128)
        assert command[:5] == [str(self.agy), "plugin", "validate", "--strict", "--json"]
        assert (Path(command[5]) / ".antigravity-plugin/plugin.json").is_file()
        self.calls.append("validate")
        return SimpleNamespace(returncode=0, stdout=json.dumps({"findings": self.findings}))

    def execute(self, command, *, env, expect_json):
        assert command[0] == str(self.agy)
        if command[1:] == ["--version"]:
            raise mod.InstallError("agy does not implement --version")
        verb = command[2]
        self.calls.append(verb)
        if command[1:] == ["plugin", "list", "--json"]:
            assert expect_json
            return {"plugins": self.entries} if self.object_list else self.entries
        if command[1:3] == ["plugin", "install"]:
            assert not expect_json
            package = Path(command[3])
            manifest = json.loads((package / ".antigravity-plugin/plugin.json").read_text())
            name = manifest["name"]
            install_path = self.runtime / name
            shutil.copytree(package, install_path, dirs_exist_ok=True)
            if self.corrupt:
                (install_path / "unexpected.txt").write_text("stale", encoding="utf-8")
            if self.omit_from_list:
                return "installed"
            item = {"name": name, "version": manifest["version"]}
            if self.report_path:
                item["path"] = str(install_path)
            self.entries = [entry for entry in self.entries if entry["name"] != name] + [item]
            return "installed"
        raise AssertionError(command)


@pytest.fixture
def fake_antigravity(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha", "beta"), dependencies={"alpha": ["beta"]})
    path = _fake_cli_dir(tmp_path, ("agy",))
    fake = _FakeAntigravity(Path.home() / ".gemini/config/plugins", Path(path) / "agy")
    # --agy が PATH の外でも installed の対象に加わることを確かめる。
    monkeypatch.setenv("PATH", str(tmp_path / "empty-path"))
    monkeypatch.setattr(mod.subprocess, "run", fake.validate)
    monkeypatch.setattr(mod, "_execute", fake.execute)
    return repo, fake, ["--repo-root", str(repo), "--agy", str(fake.agy)]


def test_antigravity_new_install_and_exact_copy_noop(fake_antigravity, capsys):
    repo, fake, args = fake_antigravity
    fake.object_list = True
    fake.report_path = True
    fake.runtime = repo.parent / "custom-runtime"
    assert mod.main([*args, "--plugin", "beta"]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert fake.calls == ["validate", "list", "install", "list"]
    assert receipt["verified"] is True
    assert list(receipt["platforms"]) == ["antigravity"]
    assert receipt["platforms"]["antigravity"]["cli_version"] is None
    artifact, = receipt["plugins"]
    assert artifact["plugin_id"] == "beta"
    assert artifact["marketplace"] is None
    assert artifact["native_validation"] == {"status": "pass", "findings": {"note": 1}}
    assert artifact["activation"]["trust"] == "pending_user_gate"
    package = artifact["package"]
    assert Path(package["path"]) == repo / ".build/antigravity/beta" / package["sha256"]
    assert artifact["runtime_digest"] == artifact["source_digest"] == package["sha256"]
    assert Path(artifact["runtime_path"]) == fake.runtime / "beta"

    fake.calls.clear()
    assert mod.main([*args, "--plugin", "beta"]) == 0
    assert fake.calls == ["validate", "list"]
    assert json.loads(capsys.readouterr().out)["verified"] is True


def test_antigravity_version_difference_reinstalls_using_default_path(fake_antigravity, capsys):
    _, fake, args = fake_antigravity
    fake.entries = [{"name": "beta", "version": "0.1.0"}]
    assert mod.main([*args, "--plugin", "beta", "--platform", "antigravity"]) == 0
    artifact, = json.loads(capsys.readouterr().out)["plugins"]
    assert fake.calls == ["validate", "list", "install", "list"]
    assert artifact["reported_version"] == "1.0.0"
    assert Path(artifact["runtime_path"]) == fake.runtime / "beta"


def test_antigravity_home_only_changes_agy_child_environment(fake_antigravity, monkeypatch, capsys):
    repo, fake, _ = fake_antigravity
    original_home = Path.home().resolve()
    cli_dir = original_home / ".local/bin"
    cli_dir.mkdir(parents=True)
    for cli in ("claude", "codex", "grok", "agy"):
        (cli_dir / cli).touch(mode=0o755)
    fake.agy = cli_dir / "agy"
    isolated_home = original_home / "agy-test"
    fake.runtime = isolated_home / ".gemini/config/plugins"
    home_flags = {
        "CLAUDE_CONFIG_DIR": original_home / "claude-test",
        "CODEX_HOME": original_home / "codex-test",
        "GROK_HOME": original_home / "grok-test",
    }
    grok = _FakeGrok(home_flags["GROK_HOME"])
    source = repo / "plugins/beta"
    calls = []

    def run(command, *, env=None, **kwargs):
        if command[0] == "git":
            return SimpleNamespace(returncode=128)
        cli, *args = _bare_command(command)
        calls.append((cli, args))
        assert Path(command[0]) == cli_dir / cli
        assert env["HOME"] == str(isolated_home if cli == "agy" else original_home)
        assert {key: env[key] for key in home_flags} == {
            key: str(path) for key, path in home_flags.items()
        }
        assert env["PATH"].split(os.pathsep)[0] == str(cli_dir)
        if args == ["--version"]:
            stdout = "test-version"
        elif cli == "agy" and args[1] == "validate":
            return fake.validate(command, env=env, **kwargs)
        elif cli == "agy":
            expect_json = args[-1] == "--json"
            result = fake.execute(command, env=env, expect_json=expect_json)
            stdout = json.dumps(result) if expect_json else result
        elif cli == "grok":
            expect_json = args[-1] == "--json"
            result = grok(command, env=env, expect_json=expect_json)
            stdout = json.dumps(result) if expect_json else result
        else:
            outputs = {
                ("claude", "list"): [{"id": "beta@harness-local", "scope": "user",
                                      "enabled": True, "installPath": str(source), "version": "1.0.0"}],
                ("codex", "list"): {"installed": [{"pluginId": "beta@harness", "installed": True,
                                                  "enabled": True, "source": {"path": str(source)},
                                                  "version": "1.0.0"}]},
                ("claude", "marketplace"): [],
                ("codex", "add"): {},
                ("codex", "marketplace"): (
                    {"marketplaces": []} if args[2] == "list" else {"marketplaceName": "harness"}
                ),
            }
            stdout = json.dumps(outputs[cli, args[1]]) if args[-1] == "--json" else ""
        return SimpleNamespace(returncode=0, stdout=stdout)

    # _execute を元に戻して、全製品の subprocess 境界で環境を検査する。
    monkeypatch.setattr(mod, "_execute", runpy.run_path(str(SCRIPT))["_execute"])
    monkeypatch.setattr(mod.subprocess, "run", run)
    rc = mod.main([
        "--repo-root", str(repo), "--plugin", "beta",
        "--antigravity-home", "~/agy-test/../agy-test",
        "--claude-config-dir", str(home_flags["CLAUDE_CONFIG_DIR"]),
        "--codex-home", str(home_flags["CODEX_HOME"]), "--grok-home", str(home_flags["GROK_HOME"]),
        "--trust-grok",
    ])
    receipt = json.loads(capsys.readouterr().out)
    assert rc == 0, receipt
    assert list(receipt["platforms"]) == ["claude", "codex", "grok", "antigravity"]
    assert {cli for cli, args in calls if args == ["--version"]} == {"claude", "codex", "grok", "agy"}
    assert fake.calls == ["validate", "list", "install", "list"]
    artifact = next(item for item in receipt["plugins"] if item["platform"] == "antigravity")
    assert artifact["runtime_path"] == str(fake.runtime / "beta")
    assert not (original_home / ".gemini").exists()


@pytest.mark.parametrize(("check", "listed_name"), [(False, "beta"), (True, "beta"), (True, "alpha")])
def test_antigravity_home_rejects_list_paths_outside_it(fake_antigravity, capsys, check, listed_name):
    repo, fake, args = fake_antigravity
    home = repo.parent / "isolated"
    fake.report_path = True
    if check:
        fake.entries = [{
            "name": listed_name, "version": "1.0.0", "path": str(fake.runtime / listed_name),
        }]
        args += ["--check"]
    assert mod.main([*args, "--plugin", "beta", "--antigravity-home", str(home)]) == 3
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["status"] == "invalid" and receipt["verified"] is False
    assert "--antigravity-home の外" in receipt["error"]
    assert receipt["progress"]["phase"] == "verify"
    assert receipt["progress"]["completed_plugin_commands"] == ([] if check else ["beta"])
    assert fake.calls == (["validate", "list"] if check else ["validate", "list", "install", "list"])


@pytest.mark.parametrize("entries", [
    {"installed": []},
    [1],
    [{"path": "/tmp"}],
    [{"name": "beta", "version": 1}],
    [{"name": "beta"}, {"name": "beta"}],
])
def test_antigravity_unknown_list_shape_or_duplicate_names_fails_closed(fake_antigravity, entries, capsys):
    _, fake, args = fake_antigravity
    fake.entries = entries
    assert mod.main([*args, "--plugin", "beta"]) == 3
    receipt = json.loads(capsys.readouterr().out)
    assert fake.calls == ["validate", "list"]
    assert receipt["status"] == "invalid" and receipt["verified"] is False


def test_antigravity_warning_blocks_before_install(fake_antigravity, capsys):
    repo, fake, args = fake_antigravity
    fake.findings = [{"severity": "warning", "file": "plugin.json"}]
    assert mod.main([*args, "--plugin", "beta"]) == 3
    receipt = json.loads(capsys.readouterr().out)
    assert "warning" in receipt["error"]
    assert fake.calls == ["validate"]
    assert not (repo / ".build/antigravity/beta").exists()


def test_antigravity_digest_mismatch_after_install_is_stale(fake_antigravity, capsys):
    _, fake, args = fake_antigravity
    fake.corrupt = True
    assert mod.main([*args, "--plugin", "beta"]) == 1
    receipt = json.loads(capsys.readouterr().out)
    assert fake.calls == ["validate", "list", "install", "list"]
    assert receipt["status"] == "stale_runtime" and receipt["verified"] is False
    assert receipt["plugins"][0]["verification_status"] == "stale_runtime"
    assert "版を上げ" in receipt["next_action"] and "--platform antigravity" in receipt["next_action"]


def test_antigravity_version_mismatch_with_matching_digest_is_stale(fake_antigravity, capsys):
    _, fake, args = fake_antigravity
    assert mod.main([*args, "--plugin", "beta"]) == 0
    capsys.readouterr()
    fake.entries[0]["version"] = "0.1.0"
    fake.calls.clear()

    assert mod.main([*args, "--plugin", "beta", "--check"]) == 1
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["status"] == "stale_runtime" and receipt["verified"] is False
    artifact, = receipt["plugins"]
    assert artifact["verification_status"] == "stale_runtime"
    assert artifact["reported_version"] == "0.1.0"
    assert artifact["runtime_digest"] == artifact["source_digest"] == artifact["package"]["sha256"]
    assert fake.calls == ["validate", "list"]


def test_antigravity_missing_after_install_preserves_progress(fake_antigravity, capsys):
    _, fake, args = fake_antigravity
    fake.omit_from_list = True

    assert mod.main([*args, "--plugin", "beta"]) == 3
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["status"] == "invalid" and receipt["verified"] is False
    assert receipt["error"] == "Antigravity user verification failed: beta"
    assert receipt["progress"]["phase"] == "verify"
    assert receipt["progress"]["completed_plugin_commands"] == ["beta"]
    assert fake.calls == ["validate", "list", "install", "list"]


def test_installed_platform_ignores_broken_agy_symlink(tmp_path):
    path = _fake_cli_dir(tmp_path, ("codex",))
    (Path(path) / "agy").symlink_to(tmp_path / "missing")
    assert shutil.which("agy", path=path) is None
    platforms, skipped = mod.select_platforms("installed", path)
    assert platforms == ("codex",)
    assert {"platform": "antigravity", "reason": "agy CLI is not on PATH"} in skipped


def _write_bundle(repo, name, members):
    (repo / ".claude-plugin").mkdir()
    (repo / ".claude-plugin/bundles.json").write_text(
        json.dumps({"bundles": [{"name": name, "plugins": members}]}), encoding="utf-8",
    )


def test_bundle_expands_dependency_closure(fake_antigravity, capsys):
    repo, fake, args = fake_antigravity
    _write_bundle(repo, "demo", ["alpha"])
    assert mod.main([*args, "--bundle", "demo"]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["selected_bundle"] == "demo"
    assert receipt["selected_plugins"] == ["alpha"]
    assert receipt["install_order"] == ["beta", "alpha"]
    assert receipt["dependency_closure"] == ["beta"]
    assert [item["name"] for item in fake.entries] == ["beta", "alpha"]


@pytest.mark.parametrize(("selected", "members"), [
    ("unknown", ["alpha"]), ("demo", ["unknown-plugin"]),
])
def test_invalid_bundle_stops_before_cli(fake_antigravity, capsys, selected, members):
    repo, fake, args = fake_antigravity
    _write_bundle(repo, "demo", members)
    assert mod.main([*args, "--bundle", selected]) == 3
    assert json.loads(capsys.readouterr().out)["verified"] is False
    assert fake.calls == []


@pytest.mark.parametrize("other", [["--all"], ["--plugin", "alpha"]])
def test_bundle_and_other_selections_are_exclusive(fake_antigravity, capsys, other):
    _, fake, args = fake_antigravity
    assert mod.main([*args, "--bundle", "demo", *other]) == 3
    assert json.loads(capsys.readouterr().out)["status"] == "invalid"
    assert fake.calls == []


def test_claude_other_marketplace_blocks_all_products_before_mutation(monkeypatch, tmp_path, capsys):
    repo = tmp_path / "repo"
    _write_catalogs(repo, dependencies={"alpha": ["beta"]})
    _fake_cli_identities(monkeypatch)
    calls = []

    def fake_execute(command, *, env, expect_json):
        calls.append(_bare_command(command))
        assert calls[-1] == ["claude", "plugin", "list", "--json"]
        return [{"id": "beta@skills", "enabled": False}, {"id": "alpha@another"}]

    monkeypatch.setattr(mod, "_execute", fake_execute)
    rc = mod.main([
        "--repo-root", str(repo), "--plugin", "alpha",
        "--platform", "antigravity,grok,codex,claude", "--trust-grok",
    ])
    assert rc == 1
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["status"] == "pending_user_gate" and receipt["verified"] is False
    assert receipt["conflicting_plugin_ids"] == ["alpha@another", "beta@skills"]
    assert "claude plugin uninstall beta@skills" in receipt["next_action"]
    assert len(calls) == 1 and not (repo / ".build").exists()


@pytest.mark.parametrize("isolated", [False, True])
def test_antigravity_check_reads_without_publishing_or_mutating(fake_antigravity, capsys, monkeypatch, isolated):
    repo, fake, args = fake_antigravity
    scratch = repo.parent / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    if isolated:
        home = repo.parent / "isolated"
        fake.runtime = home / ".gemini/config/plugins"
        args += ["--antigravity-home", str(home)]
    source = repo / "plugins/beta"
    runtime = fake.runtime / "beta"
    runtime.mkdir(parents=True)
    manifest = json.loads((source / ".claude-plugin/plugin.json").read_text())
    builder = runpy.run_path(str(SCRIPT.with_name("build-antigravity-plugin.py")))
    builder["build_plugin"](source, runtime, manifest)
    fake.entries = [{"name": "beta", "version": "1.0.0"}]
    def snapshot():
        return {
            p: p.read_bytes() if p.is_file() else None
            for p in repo.parent.rglob("*") if not p.is_relative_to(scratch)
        }

    before = snapshot()
    assert mod.main([*args, "--plugin", "beta", "--check"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "verified"
    assert fake.calls == ["validate", "list"]
    assert not (repo / ".build/antigravity").exists()
    assert snapshot() == before


@pytest.mark.parametrize("isolated", [False, True])
def test_antigravity_check_missing_plugin_is_invalid(fake_antigravity, capsys, isolated):
    repo, fake, args = fake_antigravity
    if isolated:
        args += ["--antigravity-home", str(repo.parent / "isolated")]

    assert mod.main([*args, "--plugin", "beta", "--check"]) == 3
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["status"] == "invalid" and receipt["verified"] is False
    assert receipt["error"] == "Antigravity user verification failed: beta"
    assert receipt["progress"]["phase"] == "verify"
    assert receipt["progress"]["completed_plugin_commands"] == []
    assert fake.calls == ["validate", "list"]
    assert not (repo / ".build/antigravity").exists()


@pytest.mark.parametrize("target", ["directory", "missing", "file"])
def test_explicit_agy_must_be_executable(tmp_path, capsys, target):
    repo = tmp_path / "repo"
    _write_catalogs(repo, ("alpha",))
    path = tmp_path / target
    if target == "directory":
        path.mkdir()
    if target == "file":
        path.write_text("", encoding="utf-8")
    assert mod.main(["--repo-root", str(repo), "--plugin", "alpha", "--agy", str(path)]) == 3
    assert "実行可能" in json.loads(capsys.readouterr().out)["error"]
    assert not (repo / ".build").exists()
