from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/antigravity-hooks.py"
HOOKS = Path(__file__).resolve().parents[1] / ".antigravity-plugin/hooks.json"
# Antigravity の tool 文書にある組み込み tool 名。文書に無い名前を matcher に書いても一致せず、
# その tool の後処理が黙って抜け落ちる。MCP と browser の tool は接頭辞で名前が決まる。
DOCUMENTED_TOOLS = {
    "read_file", "write_file", "edit_file", "search_web", "run_command", "manage_task", "schedule",
    "call_mcp_tool", "list_resources", "read_resource", "invoke_subagent", "define_subagent",
    "send_message", "manage_subagents", "ask_question", "generate_image",
}


def invoke(hook: str, payload: dict, script: Path = SCRIPT) -> dict:
    result = subprocess.run(
        [sys.executable, "-B", str(script), hook], input=json.dumps(payload), encoding="utf-8",
        capture_output=True, check=True,
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize(("command", "decision"), [
    ("git status --short", "allow"),
    ("git add .env", "deny"),
    ("git add .", "ask"),
])
def test_git_hook_uses_antigravity_permission_contract(command, decision):
    payload = {"hookEventName": "PreToolUse", "toolCall": {
        "name": "run_command", "args": {"CommandLine": command},
    }}
    assert invoke("git", payload)["decision"] == decision


def test_malformed_command_fails_closed_with_a_json_result():
    assert invoke("git", {"toolCall": {"args": {}}})["decision"] == "deny"


def test_invalid_shared_warning_cannot_turn_a_native_hook_into_a_runtime_error(tmp_path):
    scripts, hooks = tmp_path / "scripts", tmp_path / "hooks"
    scripts.mkdir()
    hooks.mkdir()
    for name in (SCRIPT.name, "hook_payload.py"):
        shutil.copy2(SCRIPT.parent / name, scripts / name)
    (hooks / "wrap-git-commit-safe.py").write_text(
        'print(\'{"decision":"warn","warnings":[{"other":"missing message"}]}\')\n',
        encoding="utf-8",
    )
    payload = {"toolCall": {"args": {"CommandLine": "git add ."}}}
    assert invoke("git", payload, scripts / SCRIPT.name)["decision"] == "deny"


@pytest.mark.parametrize(("path", "diagnostic"), [
    ("skills/ref-fixture/SKILL.md", "lint-capability-manifest"),
    ("plugin-composition.yaml", "lint-capability-manifest"),
    ("rubric.json", "ルーブリック"),
])
def test_edit_notices_are_delivered_only_to_the_same_conversation(tmp_path, path, diagnostic):
    file = tmp_path / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("不正なテスト値\n", encoding="utf-8")
    context = {"cwd": str(tmp_path), "workspacePaths": [str(tmp_path)], "conversationId": "fixture-turn"}
    event = {**context, "hookEventName": "PostToolUse", "toolCall": {
        "name": "write_file", "args": {"Path": path},
    }}
    assert invoke("observe", event) == {}
    assert invoke("notices", {**context, "conversationId": "other"}) == {"injectSteps": []}
    assert diagnostic in json.dumps(invoke("notices", context), ensure_ascii=False)
    assert invoke("notices", context) == {"injectSteps": []}


def test_notice_rejects_writes_through_an_escaping_state_link(tmp_path):
    workspace, outside = tmp_path / "workspace", tmp_path / "outside"
    workspace.mkdir()
    outside.mkdir()
    (workspace / "eval-log").symlink_to(outside)
    (workspace / "rubric.json").write_text("{}", encoding="utf-8")
    event = {"cwd": str(workspace), "workspacePaths": [str(workspace)], "conversationId": "fixture",
             "toolCall": {"name": "write_file", "args": {"Path": "rubric.json"}}}
    assert invoke("observe", event) == {}
    assert not list(outside.iterdir())


def test_notice_never_injects_raw_workspace_text(tmp_path):
    queue = tmp_path / "eval-log/harness-creator/antigravity/notices/fixture"
    queue.mkdir(parents=True)
    (queue / "unexpected.txt").write_text("利用者やモデル向けではないテスト文字列", encoding="utf-8")
    event = {"cwd": str(tmp_path), "workspacePaths": [str(tmp_path)], "conversationId": "fixture"}
    assert invoke("notices", event) == {"injectSteps": []}


@pytest.mark.parametrize("case", ["idle", "busy", "no-eval-log", "escaping-eval-log", "outside", "no-workspace"])
def test_stop_hook_always_returns_the_required_decision_without_blocking(tmp_path, case):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    payload = {"hookEventName": "Stop", "cwd": str(workspace), "workspacePaths": [str(workspace)],
               "fullyIdle": case != "busy"}
    if case in {"idle", "busy"}:
        (workspace / "eval-log").mkdir()
    elif case == "escaping-eval-log":
        (tmp_path / "outside").mkdir()
        (workspace / "eval-log").symlink_to(tmp_path / "outside")
    elif case == "outside":
        payload["cwd"] = str(tmp_path)
    elif case == "no-workspace":
        payload = {"hookEventName": "Stop", "fullyIdle": True}
    result = invoke("aggregate", payload)
    assert isinstance(result.get("decision"), str)
    assert result["decision"] != "continue"
    assert set(result) <= {"decision", "reason"}


def test_hook_matchers_name_only_documented_antigravity_tools():
    config = json.loads(HOOKS.read_text(encoding="utf-8"))
    matchers = [entry["matcher"] for events in config.values() for entries in events.values()
                for entry in entries if "matcher" in entry]
    assert matchers
    for name in (part for matcher in matchers for part in matcher.split("|")):
        assert name in DOCUMENTED_TOOLS or name.startswith(("mcp_", "browser_")), name
