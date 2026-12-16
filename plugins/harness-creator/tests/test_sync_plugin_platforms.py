from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sync-plugin-platforms.py"
SPEC = importlib.util.spec_from_file_location("sync_plugin_platforms", SCRIPT)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)
OVERRIDE_NAME = mod.OVERRIDE_FILE



def test_create_includes_antigravity_projection_after_the_scope_is_approved():
    root = SCRIPT.parents[1]
    skill = (root / "skills/run-build-skill/SKILL.md").read_text(encoding="utf-8")
    create = skill.split("## 生成", 1)[1].split("## 実行後の聞き取り", 1)[0]
    projection = next(line for line in create.splitlines() if "/scripts/sync-plugin-platforms.py" in line)
    assert "--antigravity" in projection
    assert projection.index("--check") < projection.index("--apply") < projection.rindex("--check")
    assert "書込範囲" in projection
    packaging = (root / "references/antigravity-packaging.md").read_text(encoding="utf-8")
    assert "Antigravity の定義不足" in packaging or "blocked" in packaging


def make_plugin(repo: Path, name: str, *, existing_codex: bool) -> Path:
    plugin = repo / "plugins" / name
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / "skills" / "run-example").mkdir(parents=True)
    (plugin / "skills" / "run-example" / "SKILL.md").write_text(
        "---\nname: run-example\ndescription: Example.\n---\n",
        encoding="utf-8",
    )
    (plugin / "hooks").mkdir()
    (plugin / "hooks" / "hooks.json").write_text('{"hooks":{}}\n', encoding="utf-8")
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({
            "name": name,
            "version": "1.2.3",
            "description": "Cross-product harness plugin",
            "author": {"name": "Harness team"},
            "repository": "https://github.com/example/harness",
            "skills": "./skills/",
            "hooks": "./hooks/hooks.json",
        }),
        encoding="utf-8",
    )
    if existing_codex:
        (plugin / ".codex-plugin").mkdir()
        (plugin / ".codex-plugin" / "plugin.json").write_text(
            json.dumps({
                "name": name,
                "version": "0.9.0",
                "description": "stale",
                "interface": {"displayName": "Keep My Name", "brandColor": "#123456"},
            }),
            encoding="utf-8",
        )
    return plugin


@pytest.mark.parametrize("intent,existing_codex", [("create", False), ("update", True)])
def test_create_and_update_share_one_idempotent_dual_platform_projection(
    tmp_path, intent, existing_codex
):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=existing_codex)

    report, code = mod.run(
        repo=repo,
        plugin=plugin,
        intent=intent,
        mode="apply",
        marketplace_name="fixture-marketplace",
    )

    assert code == 0
    codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text())
    assert codex["name"] == "sample-plugin"
    assert codex["version"] == "1.2.3"
    assert codex["skills"] == "./skills/"
    assert codex["hooks"] == "./hooks/hooks.json"
    claude = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text())
    assert "hooks" not in claude
    if existing_codex:
        assert codex["interface"]["displayName"] == "Sample Plugin"
        assert "brandColor" not in codex["interface"]

    marketplace = json.loads((repo / ".agents" / "plugins" / "marketplace.json").read_text())
    assert marketplace["name"] == "fixture-marketplace"
    assert marketplace["plugins"] == [{
        "name": "sample-plugin",
        "source": {"source": "local", "path": "./plugins/sample-plugin"},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": "Development Tools",
    }]
    assert mod.run(
        repo=repo,
        plugin=plugin,
        intent=intent,
        mode="check",
        marketplace_name="fixture-marketplace",
    )[1] == 0
    assert report["status"] == "synced"


def test_check_mode_reports_drift_without_writing(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)

    report, code = mod.run(
        repo=repo,
        plugin=plugin,
        intent="create",
        mode="check",
        marketplace_name="fixture-marketplace",
    )

    assert code == 1
    assert report["status"] == "drift"
    assert not (plugin / ".codex-plugin" / "plugin.json").exists()
    assert not (repo / ".agents" / "plugins" / "marketplace.json").exists()


def make_harness(repo):
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    create_harness_fixture(plugin)
    return plugin


def create_harness_fixture(plugin):
    files = {
        "skills/run-example/SKILL.md": "---\nname: run-example\ndescription: 議事録を作る。\n---\n議事録を作る。\n",
        "skills/ref-example/SKILL.md": "---\nname: ref-example\ndescription: 書式を見る。\n---\n書式を参照する。\n",
        "commands/check-record.md": "---\ndescription: 決定事項の点検\n---\n決定事項を点検する。\n",
        ".antigravity-plugin/skills/check-record/SKILL.md": (
            "---\nname: check-record\ndescription: 決定事項を点検する。\n---\n決定事項を点検する。\n"
        ),
        "agents/record-reviewer.md": "---\nname: record-reviewer\ntools: Read, Grep\n---\n議事録を読む。\n",
        ".antigravity-plugin/agents/record-reviewer.md": (
            "---\nname: record-reviewer\ndescription: 議事録を読む。\ntools: [read_file]\n"
            "commandExecutionPolicy: off\n---\n読み取りだけで点検する。\n"
        ),
        "hooks/hooks.json": json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "python3 \"$CLAUDE_PLUGIN_ROOT/scripts/audit.py\""}
        ]}]}}),
        "scripts/audit.py": '#!/usr/bin/env python3\nprint("{}")\n',
        ".antigravity-plugin/hooks.json": json.dumps({"sample": {"SessionStart": [
            {"type": "command", "command": "python3 ./scripts/audit.py", "timeout": 10}
        ]}}),
        ".antigravity-plugin/mcp_config.json": json.dumps({"mcpServers": {
            "sample": {"serverUrl": "https://example.com/mcp"}
        }}),
        ".antigravity-plugin/rules/AGENTS.md": "会話だけで応答する。\n",
        "prompts/organize.md": "決定事項を整理する。\n",
        "workflows/meeting.md": "作成後に点検する。\n",
    }
    for relative, contents in files.items():
        path = plugin / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents, encoding="utf-8")
    (plugin / "scripts/audit.py").chmod(0o755)


def test_antigravity_uses_shared_assets_and_native_definitions_in_one_projection(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    plugin = make_harness(repo)
    monkeypatch.setattr(mod.shutil, "which", lambda name: None)
    args = {"repo": repo, "plugin": plugin, "intent": None, "marketplace_name": None, "antigravity": True}

    check, code = mod.run(**args, mode="check")
    assert code == 1 and not (repo / ".build").exists()
    report, code = mod.run(**args, mode="apply")
    assert code == 0 and report["antigravity"]["path"] == check["antigravity"]["path"]
    assert report["antigravity"]["native_validation"]["status"] == "not-run"
    package = Path(report["antigravity"]["path"])
    manifests = [
        plugin / ".claude-plugin/plugin.json",
        plugin / ".codex-plugin/plugin.json",
        package / ".antigravity-plugin/plugin.json",
    ]
    assert {json.loads(path.read_text())["version"] for path in manifests} == {"1.2.3"}
    assert (repo / ".agents/plugins/marketplace.json").is_file()
    assert {p.parent.name for p in package.glob("skills/*/SKILL.md")} == {
        "run-example", "ref-example", "check-record",
    }
    assert (package / "agents/record-reviewer.md").read_bytes() == (
        plugin / ".antigravity-plugin/agents/record-reviewer.md"
    ).read_bytes()
    assert (package / "scripts/audit.py").stat().st_mode & 0o111
    for rel in (
        "hooks.json", "mcp_config.json", "rules/AGENTS.md",
        "prompts/organize.md", "references/workflows/meeting.md",
    ):
        assert (package / rel).is_file()
    assert not (package / "workflows").exists()
    assert not (package / "hooks/hooks.json").exists()
    verify, code = mod.run(**args, mode="check")
    assert code == 0 and verify["antigravity"]["status"] == "noop"

    (plugin / "workflows/meeting.md").write_text("次に共有する。\n")
    changed, code = mod.run(**args, mode="apply")
    assert code == 0 and changed["antigravity"]["sha256"] != report["antigravity"]["sha256"]
    assert (package / "references/workflows/meeting.md").read_text() == "作成後に点検する。\n"


@pytest.mark.parametrize("missing", ["hooks.json"])
def test_missing_native_component_stops_all_three_outputs(tmp_path, missing):
    repo = tmp_path / "repo"
    plugin = make_harness(repo)
    (plugin / ".antigravity-plugin" / missing).unlink()
    before = (plugin / ".claude-plugin/plugin.json").read_bytes()
    with pytest.raises(mod.PlatformSyncError, match="Antigravity 定義が必要"):
        mod.run(repo=repo, plugin=plugin, intent=None, mode="apply", marketplace_name=None, antigravity=True)
    assert (plugin / ".claude-plugin/plugin.json").read_bytes() == before
    assert not (plugin / ".codex-plugin/plugin.json").exists()
    assert not (repo / ".agents").exists()
    assert not list((repo / ".build/antigravity").iterdir())


@pytest.mark.parametrize("missing", ["skills/check-record/SKILL.md", "agents/record-reviewer.md"])
def test_missing_native_agent_or_skill_is_projected_from_claude_definition(tmp_path, monkeypatch, missing):
    """agent と command は Claude の定義から写せるので、手書きの Antigravity 定義が無くても止めない。"""
    repo = tmp_path / "repo"
    plugin = make_harness(repo)
    (plugin / "agents/record-reviewer.md").write_text(
        "---\nname: record-reviewer\ndescription: 議事録を読む。\ntools: Read, Grep\n---\n議事録を読む。\n",
        encoding="utf-8",
    )
    native = plugin / ".antigravity-plugin" / missing
    native.unlink()
    if native.parent.name == "check-record":
        native.parent.rmdir()  # 空のディレクトリが残ると、写す先が埋まっているとして止まる
    monkeypatch.setattr(mod.shutil, "which", lambda name: None)
    report, code = mod.run(repo=repo, plugin=plugin, intent=None, mode="apply", marketplace_name=None, antigravity=True)
    assert code == 0
    assert (Path(report["antigravity"]["path"]) / missing).is_file()


def test_native_publish_failure_rolls_back_other_products(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    plugin = make_harness(repo)
    before = (plugin / ".claude-plugin/plugin.json").read_bytes()
    monkeypatch.setattr(mod.shutil, "which", lambda name: None)

    def unable_to_publish(self, target):
        raise OSError("書き込みエラー")

    monkeypatch.setattr(Path, "rename", unable_to_publish)
    with pytest.raises(OSError, match="書き込みエラー"):
        mod.run(repo=repo, plugin=plugin, intent=None, mode="apply", marketplace_name=None, antigravity=True)
    assert (plugin / ".claude-plugin/plugin.json").read_bytes() == before
    assert not (plugin / ".codex-plugin/plugin.json").exists()
    assert not (repo / ".agents/plugins/marketplace.json").exists()


def _write(plugin, relative, contents):
    path = plugin / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents if isinstance(contents, str) else json.dumps(contents), encoding="utf-8")


def _stop_hook(handler):
    return {"sample": {"Stop": [handler]}}


def _mcp(server, **root):
    return {**root, "mcpServers": {"sample": server}}


AGENT = ".antigravity-plugin/agents/record-reviewer.md"
HOOKS = ".antigravity-plugin/hooks.json"
MCP = ".antigravity-plugin/mcp_config.json"
RULE = ".antigravity-plugin/rules/style.md"


@pytest.mark.parametrize(("relative", "contents", "message"), [
    (HOOKS, {"sample": {"UserPromptSubmit": [{"command": "./check.sh"}]}}, "Antigravity に無いイベント"),
    (HOOKS, {"sample": {"SessionStart": [{"matcher": "*", "hooks": [{"command": "./check.sh"}]}]}}, "直接並べて"),
    (HOOKS, {"sample": {"PreToolUse": [{"command": "./check.sh"}]}}, "matcher と hooks の組"),
    (HOOKS, _stop_hook({"type": "prompt", "command": "点検する"}), "type は command だけ"),
    (HOOKS, _stop_hook({"command": "python3 \"$CLAUDE_PLUGIN_ROOT/scripts/audit.py\""}), "相対パス"),
    (HOOKS, _stop_hook({"command": "python3 ${PLUGIN_ROOT}/scripts/audit.py"}), "相対パス"),
    (HOOKS, _stop_hook({"command": "./check.sh", "timeout": "10"}), "timeout は正の整数"),
    (HOOKS, {"sample": {"enabled": True}}, "フックの定義がありません"),
    (MCP, _mcp({"args": ["server.js"]}), "どちらか 1 つだけ"),
    (MCP, _mcp({"command": "node", "serverUrl": "https://example.com/mcp"}), "どちらか 1 つだけ"),
    (MCP, _mcp({"sseUrl": "https://example.com/sse"}), "SSE"),
    (MCP, _mcp({"command": "node", "env": {"PLUGIN_ROOT": "."}}), "PLUGIN_ROOT と PLUGIN_DATA"),
    (MCP, _mcp({"serverUrl": "https://example.com/mcp", "oauth": {"clientSecret": "plain-text"}}), "clientSecret"),
    (MCP, _mcp({"command": "node", "args": ["${CLAUDE_PLUGIN_ROOT}/server.js"]}), "CLAUDE_PLUGIN_ROOT"),
    (MCP, _mcp({"serverUrl": "https://example.com/mcp"}, variables=[{"name": "TOKEN"}]), "各サーバーの定義の中"),
    (AGENT, "---\nname: record-reviewer\n---\n読む。\n", "description が必要"),
    (AGENT, "---\nname: record-reviewer\ndescription: 読む。\nmodel: opus\n---\n読む。\n", "model は"),
    (AGENT, "---\nname: record-reviewer\ndescription: 読む。\ncommandExecutionPolicy: always\n---\n読む。\n",
     "commandExecutionPolicy は"),
    (RULE, "---\ndescription: 書式\n---\n書式を守る。\n", "trigger の無い rule"),
    (RULE, "---\ntrigger: glob\nglobs: [\"*.py\"]\n---\n書式を守る。\n", "カンマ区切り"),
    (RULE, "---\ntrigger: model_decision\n---\n書式を守る。\n", "description が必要"),
    ("rules/notes.md", "共有の資料。\n", "trigger の無い rule"),
])
def test_antigravity_rejects_definitions_the_runtime_would_drop_or_misread(tmp_path, relative, contents, message):
    repo = tmp_path / "repo"
    plugin = make_harness(repo)
    _write(plugin, relative, contents)
    before = (plugin / ".claude-plugin/plugin.json").read_bytes()
    with pytest.raises(mod.PlatformSyncError, match=re.escape(message)):
        mod.run(repo=repo, plugin=plugin, intent=None, mode="apply", marketplace_name=None, antigravity=True)
    assert (plugin / ".claude-plugin/plugin.json").read_bytes() == before
    assert not (plugin / ".codex-plugin/plugin.json").exists()


def test_antigravity_accepts_documented_forms_and_carries_manifest_metadata(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    plugin = make_harness(repo)
    monkeypatch.setattr(mod.shutil, "which", lambda name: None)
    _write(plugin, HOOKS, {"sample": {
        "enabled": True,
        "SessionStart": [{"command": "./scripts/audit.py --cache \"$PLUGIN_DATA\""}],
        "PreToolUse": [{"matcher": "run_command", "hooks": [{"type": "command", "command": "./scripts/audit.py"}]}],
    }})
    _write(plugin, MCP, _mcp({"command": "node", "args": ["${PLUGIN_ROOT}/server.js"], "variables": [
        {"name": "TOKEN", "title": "API トークン"},
    ], "oauth": {"clientSecret": "${SAMPLE_SECRET}"}}))
    _write(plugin, ".antigravity-plugin/agents/planner/agent.md",
           "---\nname: planner\ndescription: 計画を立てる。\nmodel: flash\nsubagent: true\n---\n計画する。\n")
    _write(plugin, RULE, "---\ntrigger: glob\nglobs: \"*.py,*.md\"\n---\n書式を守る。\n")
    report, code = mod.run(repo=repo, plugin=plugin, intent=None, mode="apply", marketplace_name=None,
                           antigravity=True)
    assert code == 0
    package = Path(report["antigravity"]["path"])
    manifest = json.loads((package / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8"))
    assert manifest["$schema"] == "https://antigravity.google/schemas/v1/plugin.json"
    assert manifest["author"] == {"name": "Harness team"}
    assert manifest["repository"] == "https://github.com/example/harness"
    assert (package / "agents/planner/agent.md").is_file() and (package / "rules/style.md").is_file()


@pytest.mark.parametrize(("payload", "passes"), [
    ({"manifest": {"name": "sample-plugin"}, "findings": []}, True),
    ({"findings": [{"severity": "note", "file": "plugin.json"}]}, True),
    ({"findings": [{"severity": "warning", "file": "hooks.json"}]}, False),
    ({"findings": [{"severity": "error", "file": "plugin.json"}]}, False),
    ({"components": {"skills": 3}}, False),
])
def test_native_validation_follows_documented_findings(tmp_path, payload, passes):
    repo = tmp_path / "repo"
    plugin = make_harness(repo)
    agy = tmp_path / "bin" / "agy"
    agy.parent.mkdir()
    agy.write_text(
        f"#!{sys.executable}\nimport sys\nfrom pathlib import Path\n"
        "assert sys.argv[1:5] == ['plugin', 'validate', '--strict', '--json'], sys.argv\n"
        "assert (Path(sys.argv[5]) / '.antigravity-plugin/plugin.json').is_file()\n"
        f"print({json.dumps(json.dumps(payload))})\n",
        encoding="utf-8",
    )
    agy.chmod(0o755)
    args = {"repo": repo, "plugin": plugin, "intent": None, "marketplace_name": None,
            "antigravity": True, "agy": agy}
    if passes:
        report, code = mod.run(**args, mode="apply")
        assert code == 0 and report["antigravity"]["native_validation"]["status"] == "pass"
        return
    with pytest.raises(mod.PlatformSyncError, match="Antigravity の"):
        mod.run(**args, mode="apply")
    assert not (plugin / ".codex-plugin/plugin.json").exists()


@pytest.mark.parametrize("isolated", [False, True])
def test_validate_antigravity_uses_explicit_environment_or_inherits_it(tmp_path, monkeypatch, isolated):
    original_home = tmp_path / "original"
    isolated_home = tmp_path / "isolated"
    monkeypatch.setenv("HOME", str(original_home))
    agy = tmp_path / "agy"
    agy.write_text(
        f"#!{sys.executable}\nimport os\n"
        f"assert os.environ['HOME'] == {str(isolated_home if isolated else original_home)!r}\n"
        "print('{\"findings\": []}')\n",
        encoding="utf-8",
    )
    agy.chmod(0o755)
    env = {"HOME": str(isolated_home)} if isolated else None

    assert mod._validate_antigravity(tmp_path, agy, env=env) == {"status": "pass", "findings": {}}
    assert Path.home() == original_home


def test_plugin_must_be_inside_repo_plugins_directory(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(tmp_path / "outside", "sample-plugin", existing_codex=False)

    with pytest.raises(mod.PlatformSyncError, match="plugins directory"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="create",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )


def test_cli_preserves_or_derives_marketplace_name_by_default():
    parser = mod.build_parser()
    args = parser.parse_args([
        "--repo-root", "/tmp/repo",
        "--plugin", "/tmp/repo/plugins/example",
        "--intent", "update",
    ])
    assert args.marketplace_name is None


def test_intent_is_optional_because_create_and_update_are_one_upsert():
    parser = mod.build_parser()
    args = parser.parse_args([
        "--repo-root", "/tmp/repo",
        "--plugin", "/tmp/repo/plugins/example",
    ])
    assert args.intent is None


def test_missing_marketplace_name_is_derived_from_repo_directory(tmp_path):
    repo = tmp_path / "My_Plugins"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    mod.run(
        repo=repo,
        plugin=plugin,
        intent="create",
        mode="apply",
        marketplace_name=None,
    )
    marketplace = json.loads((repo / ".agents" / "plugins" / "marketplace.json").read_text())
    assert marketplace["name"] == "my-plugins"


def test_inline_claude_hooks_are_projected_to_codex_hook_file(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    manifest_path = plugin / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["hooks"] = {
        "SessionStart": [{
            "hooks": [{
                "type": "command",
                "command": "python3 $CLAUDE_PLUGIN_ROOT/scripts/start.py",
            }]
        }]
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    (plugin / "hooks" / "hooks.json").unlink()

    mod.run(
        repo=repo,
        plugin=plugin,
        intent="update",
        mode="apply",
        marketplace_name="fixture-marketplace",
    )

    codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text())
    hooks = json.loads((plugin / "hooks" / "hooks.json").read_text())
    assert codex["hooks"] == "./hooks/hooks.json"
    assert "hooks" not in json.loads(manifest_path.read_text())
    assert hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"] == (
        "python3 ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/start.py"
    )


def test_existing_inline_hook_projection_is_updated_not_false_green(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    manifest_path = plugin / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["hooks"] = {"SessionStart": [{"hooks": [{"type": "command", "command": "new"}]}]}
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    report, code = mod.run(
        repo=repo,
        plugin=plugin,
        intent="update",
        mode="check",
        marketplace_name="fixture-marketplace",
    )

    assert code == 1
    assert "plugins/sample-plugin/hooks/hooks.json" in report["paths"]
    mod.run(
        repo=repo,
        plugin=plugin,
        intent="update",
        mode="apply",
        marketplace_name="fixture-marketplace",
    )
    hooks = json.loads((plugin / "hooks" / "hooks.json").read_text())
    assert hooks == {"hooks": manifest["hooks"]}
    assert "hooks" not in json.loads(manifest_path.read_text())


def test_path_hook_commands_are_normalized_for_both_products(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    hooks_path = plugin / "hooks" / "hooks.json"
    hooks_path.write_text(
        json.dumps({
            "hooks": {
                "SessionStart": [{
                    "hooks": [{
                        "type": "command",
                        "command": "python3 ${CLAUDE_PLUGIN_ROOT}/scripts/start.py",
                    }]
                }]
            }
        }),
        encoding="utf-8",
    )

    mod.run(
        repo=repo,
        plugin=plugin,
        intent="update",
        mode="apply",
        marketplace_name="fixture-marketplace",
    )

    hooks = json.loads(hooks_path.read_text())
    command = hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    assert command == "python3 ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/start.py"


def test_inline_claude_session_end_timeout_must_fit_codex_seconds_limit(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    manifest_path = plugin / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["hooks"] = {
        "SessionEnd": [{
            "hooks": [{
                "type": "command",
                "command": "true",
                "timeout": 10_000,
            }]
        }]
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(mod.PlatformSyncError, match="SessionEnd timeout.*3 seconds"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="update",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )


def test_claude_only_event_survives_projection_but_typos_still_fail(tmp_path):
    # 共有 hooks/hooks.json は Claude と Codex の union。Claude 専用イベントを未知扱いで
    # reject すると Claude 固有の配線を 1 本も持てなくなるため通す。一方で綴り間違いは
    # 素通りさせると hook が黙って死ぬので、allowlist 外は従来どおり落とす。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    hooks_path = plugin / "hooks" / "hooks.json"

    def write(event: str) -> None:
        hooks_path.write_text(
            json.dumps({
                "hooks": {
                    event: [{
                        "matcher": "Bash",
                        "hooks": [{"type": "command", "command": "true"}],
                    }]
                }
            }),
            encoding="utf-8",
        )

    def sync() -> None:
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="update",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )

    write("PostToolUseFailure")
    sync()

    write("PostToolUseFailrue")
    with pytest.raises(mod.PlatformSyncError, match="unsupported Codex hook event"):
        sync()


@pytest.mark.parametrize("handler", [
    {"type": "prompt", "prompt": "Do work"},
    {"type": "agent", "prompt": "Do work"},
    {"type": "http", "url": "https://example.invalid/hook"},
])
def test_codex_hook_path_rejects_handlers_codex_parses_but_does_not_run(tmp_path, handler):
    # codex_hooks.md「Notes」: command と mcp_tool だけが動き、prompt と agent は読まれて
    # 飛ばされる。宣言すると「動くはずの hook が黙って動かない」ので生成で止める。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "hooks" / "hooks.json").write_text(
        json.dumps({
            "hooks": {
                "SessionStart": [{
                    "hooks": [handler]
                }]
            }
        }),
        encoding="utf-8",
    )

    with pytest.raises(mod.PlatformSyncError, match="only command and mcp_tool hook handlers run"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="update",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )


def _write_hooks(plugin: Path, document: dict) -> None:
    (plugin / "hooks" / "hooks.json").write_text(json.dumps(document), encoding="utf-8")


def _sync(repo: Path, plugin: Path, mode: str = "apply"):
    return mod.run(
        repo=repo, plugin=plugin, intent="update", mode=mode,
        marketplace_name="fixture-marketplace",
    )


def test_codex_hook_path_accepts_mcp_tool_handlers(tmp_path):
    # codex_hooks.md「MCP tool hooks」: server と tool が必須、input は任意の object。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    _write_hooks(plugin, {"hooks": {"PostToolUse": [{
        "matcher": "apply_patch",
        "hooks": [{
            "type": "mcp_tool", "server": "scanner", "tool": "scan_patch",
            "input": {"patch": "${tool_input.command}"}, "timeout": 30,
        }],
    }]}})

    report, code = _sync(repo, plugin)

    assert code == 0 and report["status"] == "synced"


@pytest.mark.parametrize("handler,message", [
    ({"type": "mcp_tool", "tool": "scan_patch"}, "non-empty server"),
    ({"type": "mcp_tool", "server": "scanner", "tool": " "}, "non-empty tool"),
    ({"type": "mcp_tool", "server": "scanner", "tool": "t", "input": "x"}, "input must be an object"),
    ({"type": "command", "command": ""}, "non-empty command"),
])
def test_codex_handler_required_fields_are_checked_per_type(tmp_path, handler, message):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    _write_hooks(plugin, {"hooks": {"PostToolUse": [{"hooks": [handler]}]}})

    with pytest.raises(mod.PlatformSyncError, match=message):
        _sync(repo, plugin)


@pytest.mark.parametrize("event", ["PreModelRequest", "PostModelRequest", "Interrupt"])
def test_newer_codex_events_are_accepted(tmp_path, event):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    _write_hooks(plugin, {"hooks": {event: [{"hooks": [{"type": "command", "command": "true"}]}]}})

    assert _sync(repo, plugin)[1] == 0


@pytest.mark.parametrize("event", ["SessionEnd", "Interrupt"])
def test_short_lived_events_cap_timeout_at_three_seconds(tmp_path, event):
    # codex_hooks.md「Notes」: SessionEnd と Interrupt は既定 1 秒・上限 3 秒。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    handler = {"type": "command", "command": "true", "timeout": 3}
    _write_hooks(plugin, {"hooks": {event: [{"hooks": [handler]}]}})
    assert _sync(repo, plugin)[1] == 0

    handler["timeout"] = 4
    _write_hooks(plugin, {"hooks": {event: [{"hooks": [handler]}]}})
    with pytest.raises(mod.PlatformSyncError, match=f"{event} timeout.*3 seconds"):
        _sync(repo, plugin)


def test_event_tables_match_the_shared_codex_hook_map():
    # 同じ表を 2 か所に持つので、references/codex-hook-map.json とずれたら落とす。
    hook_map = json.loads(
        (SCRIPT.parents[1] / "references" / "codex-hook-map.json").read_text(encoding="utf-8")
    )
    assert mod.CODEX_HOOK_EVENTS == set(hook_map["codexEvents"])
    assert mod.CODEX_EVENT_TIMEOUT_MAX_SECONDS == hook_map["eventTimeoutMaxSeconds"]
    assert not mod.CODEX_HOOK_EVENTS & mod.CLAUDE_ONLY_HOOK_EVENTS


def _png(width: int, height: int) -> bytes:
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    raw = b"".join(b"\x00" + b"\x00\x00\x00" * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def test_listing_warnings_report_submission_limits_without_failing(tmp_path):
    # plugins_submission.md「Listing metadata」「Icons」: 30 字の上限と composerIcon / logo。
    # 生成と配布の条件ではないので exit code は 0 のまま、warnings にだけ出す。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / OVERRIDE_NAME).write_text(json.dumps({
        "interface": {"shortDescription": "x" * 31, "displayName": "y" * 31}
    }), encoding="utf-8")

    report, code = _sync(repo, plugin)

    assert code == 0
    assert {(w["code"], w["field"]) for w in report["warnings"]} == {
        ("listing_text_too_long", "interface.shortDescription"),
        ("listing_text_too_long", "interface.displayName"),
        ("listing_icon_missing", "interface.composerIcon"),
        ("listing_icon_missing", "interface.logo"),
    }


def test_listing_warnings_clear_with_short_text_and_valid_icons(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "assets").mkdir()
    (plugin / "assets" / "icon.png").write_bytes(_png(64, 64))
    (plugin / "assets" / "wide.png").write_bytes(_png(96, 48))
    (plugin / OVERRIDE_NAME).write_text(json.dumps({"interface": {
        "shortDescription": "x" * 30, "displayName": "Sample",
        "composerIcon": "./assets/icon.png", "logo": "./assets/icon.png",
    }}), encoding="utf-8")

    report, code = _sync(repo, plugin)
    assert code == 0 and report["warnings"] == []

    overrides = json.loads((plugin / OVERRIDE_NAME).read_text())
    overrides["interface"]["logo"] = "./assets/wide.png"
    (plugin / OVERRIDE_NAME).write_text(json.dumps(overrides), encoding="utf-8")
    report, _ = _sync(repo, plugin)
    assert [(w["code"], w["field"]) for w in report["warnings"]] == [
        ("listing_icon_invalid", "interface.logo")
    ]
    assert "not square" in report["warnings"][0]["message"]


def test_fleet_report_carries_warnings_per_plugin(tmp_path):
    repo = tmp_path / "repo"
    make_plugin(repo, "sample-plugin", existing_codex=False)

    report, code = mod.run_all(repo=repo, mode="apply", marketplace_name="fixture-marketplace")

    assert code == 0
    [entry] = report["plugins"]
    assert {w["field"] for w in entry["warnings"]} >= {"interface.composerIcon", "interface.logo"}


def test_default_short_description_is_unchanged_so_other_plugins_do_not_drift(tmp_path):
    # 既定を 30 字に縮めると override の無い plugin の manifest が一斉に変わるので、
    # 既定は下書きの長さ (120 字) のままにし、30 字を超える分は警告で知らせる。
    manifest = mod.desired_codex_manifest(
        {"name": "sample-plugin", "version": "1.0.0", "description": "d" * 200}, {}
    )
    assert manifest["interface"]["shortDescription"] == "d" * 120


def test_explicit_codex_override_is_the_only_codex_specific_input(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=True)
    (plugin / ".codex-plugin-overrides.json").write_text(
        json.dumps({"interface": {"displayName": "Explicit Name", "brandColor": "#123456"}}),
        encoding="utf-8",
    )

    mod.run(
        repo=repo,
        plugin=plugin,
        intent="update",
        mode="apply",
        marketplace_name="fixture-marketplace",
    )

    codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text())
    assert codex["interface"]["displayName"] == "Explicit Name"
    assert codex["interface"]["brandColor"] == "#123456"


def test_author_must_be_an_object_with_a_non_empty_name_when_present(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    manifest_path = plugin / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["author"] = "Harness team"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(mod.PlatformSyncError, match="author must be an object"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="create",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )


def test_shared_marketplace_reaches_one_fixed_point_for_multiple_plugins(tmp_path):
    repo = tmp_path / "repo"
    first = make_plugin(repo, "first-plugin", existing_codex=False)
    second = make_plugin(repo, "second-plugin", existing_codex=False)
    for plugin in (first, second):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="create",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )

    assert mod.run(
        repo=repo,
        plugin=first,
        intent="update",
        mode="check",
        marketplace_name="fixture-marketplace",
    )[1] == 0
    assert mod.run(
        repo=repo,
        plugin=second,
        intent="update",
        mode="check",
        marketplace_name="fixture-marketplace",
    )[1] == 0


def test_codex_distribution_false_is_not_added_to_marketplace(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "references").mkdir()
    (plugin / "references" / "package-contract.json").write_text(
        json.dumps({
            "codex_distribution": {
                "distributable": False,
                "marketplace": ".agents/plugins/marketplace.json",
                "source": "./plugins/sample-plugin",
            }
        }),
        encoding="utf-8",
    )

    with pytest.raises(mod.PlatformSyncError, match="distributable=true"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="create",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )


@pytest.mark.parametrize("points_inside", [True, False])
def test_plugin_tree_cannot_contain_any_symlink(tmp_path, points_inside):
    # Grok の install は symlink を落とし、Antigravity の変換は拒む。plugin の中を指す
    # symlink も、どの製品でも同じ部品が届くとは限らないので外を指すものと同じく止める。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    if points_inside:
        target = plugin / "hooks" / "hooks.json"
        (plugin / "skills" / "linked.json").symlink_to(target)
    else:
        outside = tmp_path / "outside"
        outside.mkdir()
        (plugin / "skills" / "escape").symlink_to(outside, target_is_directory=True)

    with pytest.raises(mod.PlatformSyncError, match="plugin に symlink を置けません"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="create",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )
    assert not (plugin / ".codex-plugin").exists()


def test_gitignored_symlink_is_not_part_of_the_distribution(tmp_path):
    # 配布物の範囲は build-plugin-release.py の fingerprint と同じ git ls-files の和で決める。
    # npm install や playwright が作る gitignore 済みの symlink は配られないので止めない。
    # 同じ symlink でも ignore を外せば配布物に入るので、止まることも併せて確かめる。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    link = plugin / "vendor" / "cache" / "tool"
    link.parent.mkdir(parents=True)
    link.symlink_to(plugin / "hooks" / "hooks.json")
    (plugin / ".gitignore").write_text("vendor/cache/\n", encoding="utf-8")

    mod._assert_plugin_has_no_symlinks(plugin)

    (plugin / ".gitignore").write_text("", encoding="utf-8")
    with pytest.raises(mod.PlatformSyncError, match="vendor/cache/tool"):
        mod._assert_plugin_has_no_symlinks(plugin)


@pytest.mark.parametrize("key", ["hooks", "mcpServers", "permissionMode"])
def test_plugin_agent_frontmatter_rejects_keys_no_product_honors(tmp_path, key):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "agents").mkdir()
    (plugin / "agents" / "reviewer.md").write_text(
        f"---\nname: reviewer\ndescription: Review.\n{key}: x\n---\nBody mentions {key}: in prose.\n",
        encoding="utf-8",
    )

    with pytest.raises(mod.PlatformSyncError, match=f"agents/reviewer.md: .*{key}"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="create",
            mode="check",
            marketplace_name="fixture-marketplace",
        )


def test_plugin_agent_body_may_name_the_keys_outside_frontmatter(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "agents").mkdir()
    (plugin / "agents" / "reviewer.md").write_text(
        "---\nname: reviewer\ndescription: Review.\n---\nhooks: are configured by the plugin.\n",
        encoding="utf-8",
    )

    report, code = mod.run(
        repo=repo,
        plugin=plugin,
        intent="create",
        mode="apply",
        marketplace_name="fixture-marketplace",
    )
    assert code == 0 and report["status"] == "synced"


def test_apply_rolls_back_earlier_outputs_when_later_write_fails(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    original = mod._atomic_write
    calls = 0

    def fail_second(path, content):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("injected write failure")
        return original(path, content)

    monkeypatch.setattr(mod, "_atomic_write", fail_second)
    with pytest.raises(OSError, match="injected"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="create",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )
    assert not (plugin / ".codex-plugin" / "plugin.json").exists()
    assert not (repo / ".agents" / "plugins" / "marketplace.json").exists()


def test_all_inventory_contains_every_claude_plugin(tmp_path):
    repo = tmp_path / "repo"
    included = make_plugin(repo, "included-plugin", existing_codex=False)
    excluded = make_plugin(repo, "excluded-plugin", existing_codex=False)
    for plugin, distributable in ((included, True), (excluded, False)):
        (plugin / "references").mkdir()
        (plugin / "references" / "package-contract.json").write_text(
            json.dumps({
                "codex_distribution": {
                    "distributable": distributable,
                    "marketplace": ".agents/plugins/marketplace.json",
                    "source": f"./plugins/{plugin.name}",
                }
            }),
            encoding="utf-8",
        )

    assert mod.discover_codex_plugins(repo) == [excluded.resolve(), included.resolve()]


def test_all_antigravity_builds_and_checks_every_package(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    for name in ("first-plugin", "second-plugin"):
        plugin = make_plugin(repo, name, existing_codex=False)
        _write(plugin, "skills/run-example/SKILL.md", "---\nname: run-example\ndescription: Example.\n---\n使い方。\n")
    monkeypatch.setattr(mod.shutil, "which", lambda name: None)
    argv = ["--repo-root", str(repo), "--all", "--antigravity"]

    assert mod.main([*argv, "--check"]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "drift"
    assert not (repo / ".build").exists()

    assert mod.main([*argv, "--apply"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "synced"
    assert [row["plugin"] for row in report["plugins"]] == ["first-plugin", "second-plugin"]
    for row in report["plugins"]:
        native = row["antigravity"]
        assert native["status"] == "synced"
        assert native["native_validation"]["status"] == "not-run"
        package = Path(native["path"])
        assert package == repo / ".build/antigravity" / row["plugin"] / native["sha256"]
        assert (package / ".antigravity-plugin/plugin.json").is_file()

    assert mod.main([*argv, "--check"]) == 0
    checked = json.loads(capsys.readouterr().out)
    assert checked["paths"] == []
    for previous, current in zip(report["plugins"], checked["plugins"]):
        assert current["status"] == current["antigravity"]["status"] == "noop"
        assert current["antigravity"]["sha256"] == previous["antigravity"]["sha256"]


@pytest.mark.parametrize("mode", ["--check", "--apply"])
def test_all_antigravity_fails_if_one_package_cannot_be_built(tmp_path, monkeypatch, capsys, mode):
    repo = tmp_path / "repo"
    first = make_plugin(repo, "first-plugin", existing_codex=False)
    make_plugin(repo, "second-plugin", existing_codex=False)  # 本文が空で Antigravity の生成時に失敗する。
    _write(first, "skills/run-example/SKILL.md", "---\nname: run-example\ndescription: Example.\n---\n使い方。\n")
    monkeypatch.setattr(mod.shutil, "which", lambda name: None)

    assert mod.main(["--repo-root", str(repo), "--all", "--antigravity", mode]) == 3
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "invalid"
    assert "second-plugin" in report["error"] and "本文" in report["error"]
    assert not (first / ".codex-plugin").exists()
    assert not (repo / ".agents").exists()
    assert list((repo / ".build/antigravity").glob("*")) == []


def test_all_fails_closed_when_any_plugin_explicitly_disables_codex(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "references").mkdir()
    (plugin / "references" / "package-contract.json").write_text(
        json.dumps({
            "codex_distribution": {
                "distributable": False,
                "marketplace": ".agents/plugins/marketplace.json",
                "source": "./plugins/sample-plugin",
            }
        }),
        encoding="utf-8",
    )

    with pytest.raises(mod.PlatformSyncError, match="distributable=true"):
        mod.run_all(repo=repo, mode="apply", marketplace_name="fixture-marketplace")
    assert not (plugin / ".codex-plugin" / "plugin.json").exists()
    assert not (repo / ".agents" / "plugins" / "marketplace.json").exists()


def test_all_is_one_fixed_point_and_prunes_only_stale_repo_plugin_entries(tmp_path):
    repo = tmp_path / "repo"
    first = make_plugin(repo, "first-plugin", existing_codex=False)
    second = make_plugin(repo, "second-plugin", existing_codex=False)
    marketplace = repo / ".agents" / "plugins" / "marketplace.json"
    marketplace.parent.mkdir(parents=True)
    marketplace.write_text(
        json.dumps({
            "name": "fixture-marketplace",
            "plugins": [
                {
                    "name": "removed-plugin",
                    "source": {"source": "local", "path": "./plugins/removed-plugin"},
                },
                {
                    "name": "foreign-plugin",
                    "source": {"source": "git", "url": "https://example.com/plugin.git"},
                },
            ],
        }),
        encoding="utf-8",
    )

    report, code = mod.run_all(
        repo=repo,
        mode="apply",
        marketplace_name="fixture-marketplace",
    )

    assert code == 0
    assert report["status"] == "synced"
    assert [item["plugin"] for item in report["plugins"]] == [
        "first-plugin",
        "second-plugin",
    ]
    assert (first / ".codex-plugin" / "plugin.json").is_file()
    assert (second / ".codex-plugin" / "plugin.json").is_file()
    generated = json.loads(marketplace.read_text())
    assert [item["name"] for item in generated["plugins"]] == [
        "foreign-plugin",
        "first-plugin",
        "second-plugin",
    ]
    assert mod.run_all(
        repo=repo,
        mode="check",
        marketplace_name="fixture-marketplace",
    )[1] == 0


def test_component_path_cannot_escape_or_point_to_missing_asset(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    manifest_path = plugin / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["mcpServers"] = "../outside.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(mod.PlatformSyncError, match="mcpServers"):
        mod.run(
            repo=repo,
            plugin=plugin,
            intent="update",
            mode="apply",
            marketplace_name="fixture-marketplace",
        )


def test_repository_fleet_is_complete_self_contained_and_excludes_retired_plugins():
    repo = Path(__file__).resolve().parents[3]
    retired = {
        "company-master",
        "mf-kessai-invoice-check",
        "notion-gmail-send",
    }
    discovered = mod.discover_codex_plugins(repo)
    discovered_names = {plugin.name for plugin in discovered}
    codex_names = {
        path.parents[1].name
        for path in (repo / "plugins").glob("*/.codex-plugin/plugin.json")
    }
    marketplace = json.loads(
        (repo / ".agents" / "plugins" / "marketplace.json").read_text()
    )
    marketplace_names = {item["name"] for item in marketplace["plugins"]}

    expected_names = {
        path.parents[1].name
        for path in (repo / "plugins").glob("*/.claude-plugin/plugin.json")
    }
    assert discovered_names == expected_names
    assert discovered_names
    assert discovered_names == codex_names == marketplace_names
    assert retired.isdisjoint(discovered_names)
    for plugin in discovered:
        mod._assert_plugin_has_no_symlinks(plugin)
        mod._assert_plugin_agents_portable(plugin)


HOOKED_PLUGINS = {
    "contract-generator",
    "dev-graph",
    "extract-system-blueprint",
    "harness-creator",
    "plugin-dev-planner",
    "skill-governance-adapters",
    "skill-intake",
    "slide-report-generator",
    "spec-drift-guardian",
    "system-dev-planner",
    "system-spec-harness",
    "ubm-goal-setting",
}


def test_standard_hooks_autoload_is_claude_implicit_and_codex_explicit_for_all_hooked():
    repo = Path(__file__).resolve().parents[3]
    hooked = sorted(
        plugin
        for plugin in mod.discover_codex_plugins(repo)
        if (plugin / "hooks" / "hooks.json").is_file()
    )

    # 数だけでなく名前で固定する。数値だけだと 1 つ失って 1 つ増えた場合に緑のまま
    # 配線が消え、hook が黙って無効化されたことに気付けない。
    assert {plugin.name for plugin in hooked} == HOOKED_PLUGINS
    for plugin in hooked:
        claude = json.loads(
            (plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        codex = json.loads(
            (plugin / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        assert "hooks" not in claude, plugin.name
        assert codex["hooks"] in {
            "./hooks/hooks.json",
            "./codex/hooks.json",  # dev-graph filters unsupported TaskCompleted.
            # harness-creator: build-hook-registry.py が codex_matcher で作る Codex 用の写し。
            "./hooks/codex-hooks.json",
        }, plugin.name
        assert (plugin / codex["hooks"]).is_file(), plugin.name


def test_codex_locale_defaults_are_opt_in_and_keep_structural_values():
    claude = {'name': 'example-plugin', 'version': '1.0.0', 'description': 'Example plugin'}
    english = mod.desired_codex_manifest(claude, {})
    japanese = mod.desired_codex_manifest(claude, {'output_language': 'ja'})
    assert english['interface']['defaultPrompt'] == ['Help me use Example Plugin.']
    assert japanese['interface']['defaultPrompt'] == ['Example Pluginの使い方を手伝って']
    assert japanese['interface']['developerName'] == 'ローカル開発者'
    assert japanese['interface']['category'] == english['interface']['category']
    assert japanese['interface']['capabilities'] == english['interface']['capabilities']
    assert 'output_language' not in japanese
    explicit = mod.desired_codex_manifest(claude, {'output_language': 'ja', 'interface': {'defaultPrompt': ['既存の明示文']}})
    assert explicit['interface']['defaultPrompt'] == ['既存の明示文']
    with pytest.raises(mod.PlatformSyncError, match='output_language'):
        mod.desired_codex_manifest(claude, {'output_language': 'fr'})


@pytest.mark.parametrize("language", [["ja"], {"ja": True}, 1])
def test_non_string_output_language_is_a_contract_error_not_a_traceback(tmp_path, capsys, language):
    claude = {"name": "example-plugin", "version": "1.0.0", "description": "Example plugin"}
    with pytest.raises(mod.PlatformSyncError, match="output_language"):
        mod.desired_codex_manifest(claude, {"output_language": language})

    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / mod.OVERRIDE_FILE).write_text(
        json.dumps({"output_language": language}), encoding="utf-8"
    )
    code = mod.main(["--repo-root", str(repo), "--all", "--check"])
    report = json.loads(capsys.readouterr().out)
    assert code == 3
    assert report["status"] == "invalid"
    assert "output_language" in report["error"]


@pytest.mark.parametrize("mode", ["--check", "--apply"])
@pytest.mark.parametrize("layout", ["missing", "without-plugins"])
def test_repo_root_without_plugins_stops_before_writing(tmp_path, capsys, mode, layout):
    # 打ち間違えた repo-root へ --apply しても .agents/ と空の marketplace を作らない。
    repo = tmp_path / "repo"
    if layout == "without-plugins":
        repo.mkdir()
    for argv in (["--all"], ["--plugin", str(repo / "plugins" / "sample-plugin")]):
        code = mod.main(["--repo-root", str(repo), *argv, mode])
        report = json.loads(capsys.readouterr().out)
        assert code == 3, argv
        assert report["status"] == "invalid"
        assert "plugins directory" in report["error"]
    assert not (repo / ".agents").exists()
    assert repo.exists() == (layout == "without-plugins")


def _header_lines() -> list[str]:
    text = SCRIPT.read_text(encoding="utf-8")
    return text.split("# ///", 2)[1].splitlines()


def _header_block(key: str) -> str:
    lines, block = _header_lines(), []
    for index, line in enumerate(lines):
        if line.startswith(f"# {key}:"):
            block.append(line)
            for following in lines[index + 1:]:
                if not following.startswith("#   ") and not following.startswith("#              "):
                    break
                block.append(following)
    return "\n".join(block)


def test_header_inputs_list_every_cli_option():
    inputs = _header_block("inputs")
    options = {
        option
        for action in mod.build_parser()._actions
        for option in action.option_strings
        if option.startswith("--") and option != "--help"
    }
    assert options
    for option in sorted(options):
        assert option in inputs, option


def test_header_write_scope_names_every_file_the_script_writes(tmp_path):
    write_scope = _header_block("write-scope")
    for target in (
        "<plugin>/.claude-plugin/plugin.json",
        "<plugin>/.codex-plugin/plugin.json",
        "<plugin>/plugin.json",
        "hooks が指す hook file",
        "<plugin>/hooks/hooks.json",
        "<repo>/.agents/plugins/marketplace.json",
        "$TMPDIR/harness-plugin-sync-",
    ):
        assert target in write_scope, target
    assert "harness-plugin-sync-" in SCRIPT.read_text(encoding="utf-8").split("# ///", 2)[2]

    # --apply で実際に書かれる file が宣言の範囲に収まることを、hook 参照と inline hooks の
    # 両方を正規化させる fixture で確かめる。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    manifest_path = plugin / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["hooks"] = {
        "SessionStart": [{
            "hooks": [{"type": "command", "command": "python3 $CLAUDE_PLUGIN_ROOT/scripts/start.py"}]
        }]
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    before = {path: path.read_bytes() for path in repo.rglob("*") if path.is_file()}
    report, code = mod.run(
        repo=repo, plugin=plugin, intent=None, mode="apply", marketplace_name="fixture-marketplace"
    )
    assert code == 0
    written = {
        str(path.relative_to(repo))
        for path in repo.rglob("*")
        if path.is_file() and before.get(path) != path.read_bytes()
    }
    assert written == {
        "plugins/sample-plugin/.claude-plugin/plugin.json",
        "plugins/sample-plugin/.codex-plugin/plugin.json",
        "plugins/sample-plugin/hooks/hooks.json",
        ".agents/plugins/marketplace.json",
    }
    assert sorted(written) == sorted(report["paths"])


def _opt_in_portable(plugin: Path, extra: dict | None = None) -> None:
    override = {"portable_manifest": True, "interface": {"displayName": "Sample"}}
    override.update(extra or {})
    (plugin / OVERRIDE_NAME).write_text(json.dumps(override), encoding="utf-8")


def test_portable_manifest_opt_in_writes_root_plugin_json_with_openai_extension(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    _opt_in_portable(plugin)

    report, code = mod.run(
        repo=repo, plugin=plugin, intent="create", mode="apply",
        marketplace_name="fixture-marketplace",
    )
    assert code == 0
    root = json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))
    codex = json.loads((plugin / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert root["$schema"] == mod.PORTABLE_SCHEMA_URL
    for key in ("name", "version", "description", "author", "repository"):
        assert root[key] == codex[key], key
    # portable 形式は root の skills/ を見つけるので skills を持たない。Codex 固有の設定は
    # extensions.com.openai に置き、.codex-plugin/plugin.json と同じ値にする。
    assert "skills" not in root and "interface" not in root and "hooks" not in root
    openai = root["extensions"]["com.openai"]
    assert openai["hooks"] == codex["hooks"]
    assert openai["interface"] == codex["interface"]
    assert openai["interface"]["displayName"] == "Sample"
    assert "plugins/sample-plugin/plugin.json" in report["paths"]

    # 2 回目は drift 無し (check が ok)。
    report, code = mod.run(
        repo=repo, plugin=plugin, intent=None, mode="check",
        marketplace_name="fixture-marketplace",
    )
    assert code == 0, report


def test_portable_manifest_is_not_written_without_opt_in(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    mod.run(
        repo=repo, plugin=plugin, intent="create", mode="apply",
        marketplace_name="fixture-marketplace",
    )
    assert not (plugin / "plugin.json").exists()


def test_hand_written_root_manifest_is_rejected_without_opt_in(tmp_path):
    # 手書きの root manifest が extensions.com.openai を持つと、生成した
    # .codex-plugin/plugin.json は Codex に読まれなくなるので止める。
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "plugin.json").write_text('{"name": "sample-plugin"}', encoding="utf-8")
    with pytest.raises(mod.PlatformSyncError, match="portable_manifest=true"):
        mod.run(
            repo=repo, plugin=plugin, intent="create", mode="check",
            marketplace_name="fixture-marketplace",
        )


@pytest.mark.parametrize("value", ["yes", 1, None])
def test_portable_manifest_option_must_be_boolean(tmp_path, value):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / OVERRIDE_NAME).write_text(
        json.dumps({"portable_manifest": value}), encoding="utf-8"
    )
    with pytest.raises(mod.PlatformSyncError, match="true or false"):
        mod.run(
            repo=repo, plugin=plugin, intent="create", mode="check",
            marketplace_name="fixture-marketplace",
        )


def test_portable_manifest_rejects_custom_skills_path(tmp_path):
    repo = tmp_path / "repo"
    plugin = make_plugin(repo, "sample-plugin", existing_codex=False)
    (plugin / "custom-skills").mkdir()
    _opt_in_portable(plugin, {"skills": "./custom-skills/"})
    with pytest.raises(mod.PlatformSyncError, match="root skills/"):
        mod.run(
            repo=repo, plugin=plugin, intent="create", mode="check",
            marketplace_name="fixture-marketplace",
        )


def test_portable_manifest_does_not_guess_mcp_transport():
    with pytest.raises(mod.PlatformSyncError, match="mcpServers"):
        mod.desired_portable_manifest(
            {"name": "sample-plugin", "mcpServers": "./.mcp.json"}
        )
