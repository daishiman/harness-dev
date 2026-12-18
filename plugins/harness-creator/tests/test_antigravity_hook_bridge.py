"""antigravity-hook-bridge.py: Antigravity の payload を Claude Code の hook 入力へ写し、結果を返す。"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

BRIDGE = Path(__file__).resolve().parents[1] / "scripts/antigravity-hook-bridge.py"
# 受け取った入力と環境を記録し、指示どおりの exit と出力を返す hook。
RECORDER = '''import json, os, sys
from pathlib import Path
data = json.load(sys.stdin)
Path(os.environ["CLAUDE_PROJECT_DIR"], "seen.jsonl").open("a").write(json.dumps({
    "data": data, "argv": sys.argv[1:], "cwd": os.getcwd(),
    "root": os.environ["CLAUDE_PLUGIN_ROOT"], "project": os.environ["CLAUDE_PROJECT_DIR"],
    "isolated": sys.flags.isolated}) + "\\n")
text = json.dumps(data)
if "exit2" in text:
    print("止めた理由", file=sys.stderr); sys.exit(2)
if "exit1" in text:
    print("壊れた", file=sys.stderr); sys.exit(1)
if "ask-me" in text:
    print(json.dumps({"hookSpecificOutput": {"permissionDecision": "ask", "permissionDecisionReason": "確認して"}}))
if "deny-json" in text:
    print(json.dumps({"hookSpecificOutput": {"permissionDecision": "deny", "permissionDecisionReason": "JSON で拒否"}}))
if "context" in text:
    print(json.dumps({"hookSpecificOutput": {"additionalContext": "追加の文脈"}}))
'''


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    root = tmp_path / "plugin"
    (root / "scripts").mkdir(parents=True)
    (root / "hooks").mkdir()
    shutil.copy2(BRIDGE, root / "scripts" / BRIDGE.name)
    (root / "hooks/recorder.py").write_text(RECORDER, encoding="utf-8")
    monkeypatch.setenv("PLUGIN_DATA", str(tmp_path / "data"))
    return root


@pytest.fixture
def project(tmp_path):
    path = tmp_path / "project"
    (path / "sub").mkdir(parents=True)
    return path


def bridge(plugin: Path, *args: str, payload: object) -> dict:
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(plugin / "scripts" / BRIDGE.name), *args],
        input=payload if isinstance(payload, str) else json.dumps(payload),
        encoding="utf-8", capture_output=True, check=True,
    )
    return json.loads(result.stdout)


def event(project: Path, name: str, args: dict, **extra) -> dict:
    return {"cwd": str(project / "sub"), "workspacePaths": [str(project)], "conversationId": "c-1",
            "toolCall": {"name": name, "id": "t-1", "args": args}, **extra}


def seen(project: Path) -> list[dict]:
    return [json.loads(line) for line in (project / "seen.jsonl").read_text().splitlines()]


@pytest.mark.parametrize(("command", "expected"), [
    ("ls", {"decision": "allow"}),
    ("exit2", {"decision": "deny", "reason": "止めた理由"}),
    ("deny-json", {"decision": "deny", "reason": "JSON で拒否"}),
    ("ask-me", {"decision": "ask", "reason": "確認して"}),
])
def test_pre_tool_use_maps_claude_decisions(plugin, project, command, expected):
    payload = event(project, "run_command", {"CommandLine": command})
    assert bridge(plugin, "PreToolUse", "hooks/recorder.py", payload=payload) == expected


def test_hook_receives_claude_shape_root_and_project(plugin, project):
    payload = event(project, "edit_file", {"Path": "a.md", "Target": "old", "Replacement": "new"})
    bridge(plugin, "PreToolUse", "hooks/recorder.py", "--repo-root", "{project}", payload=payload)
    [record] = seen(project)
    assert record["data"]["tool_name"] == "Edit"
    assert record["data"]["tool_input"] == {
        "file_path": str(project / "sub/a.md"), "old_string": "old", "new_string": "new"}
    assert record["data"]["session_id"] == "c-1"
    assert record["argv"] == ["--repo-root", str(project.resolve())]
    assert record["isolated"] == 1
    assert Path(record["cwd"]).resolve() == project.resolve()
    assert Path(record["root"]) == plugin.resolve()


def test_one_denied_subagent_denies_the_whole_invocation(plugin, project):
    payload = event(project, "invoke_subagent", {"Subagents": [
        {"TypeName": "reviewer", "Prompt": "読む"}, {"TypeName": "writer", "Prompt": "exit2"}]})
    assert bridge(plugin, "PreToolUse", "hooks/recorder.py", payload=payload)["decision"] == "deny"
    assert [item["data"]["tool_input"]["subagent_type"] for item in seen(project)] == ["reviewer", "writer"]


def test_unmapped_tool_is_not_sent_to_the_hook(plugin, project):
    payload = event(project, "search_web", {"Query": "exit2"})
    assert bridge(plugin, "PreToolUse", "hooks/recorder.py", payload=payload) == {"decision": "allow"}
    assert not (project / "seen.jsonl").exists()


@pytest.mark.parametrize("payload", ["not json", {"cwd": "relative"}])
def test_bridge_failure_denies_tool_use(plugin, payload):
    assert bridge(plugin, "PreToolUse", "hooks/recorder.py", payload=payload)["decision"] == "deny"


def test_missing_hook_denies_tool_use(plugin, project):
    payload = event(project, "run_command", {"CommandLine": "ls"})
    assert bridge(plugin, "PreToolUse", "hooks/missing.py", payload=payload)["decision"] == "deny"
    assert bridge(plugin, "PreToolUse", "../outside.py", payload=payload)["decision"] == "deny"


def test_post_tool_use_notices_reach_only_the_same_conversation(plugin, project):
    payload = event(project, "write_file", {"Path": "a.md", "Content": "context"})
    assert bridge(plugin, "PostToolUse", "hooks/recorder.py", payload=payload) == {}
    assert bridge(plugin, "notices", payload={"conversationId": "other"}) == {"injectSteps": []}
    delivered = bridge(plugin, "notices", payload={"conversationId": "c-1"})
    assert "追加の文脈" in json.dumps(delivered, ensure_ascii=False)
    assert bridge(plugin, "notices", payload={"conversationId": "c-1"}) == {"injectSteps": []}


def test_non_blocking_failure_allows_and_tells(plugin, project):
    payload = event(project, "run_command", {"CommandLine": "exit1"})
    assert bridge(plugin, "PreToolUse", "hooks/recorder.py", payload=payload) == {"decision": "allow"}
    assert "壊れた" in json.dumps(bridge(plugin, "notices", payload={"conversationId": "c-1"}), ensure_ascii=False)


def test_user_prompt_is_sent_once_per_user_turn(plugin, project):
    base = {"cwd": str(project), "workspacePaths": [str(project)], "conversationId": "c-1"}
    first = bridge(plugin, "UserPromptSubmit", "hooks/recorder.py",
                   payload={**base, "invocationNum": 0, "lastUserInput": "context をください"})
    assert "追加の文脈" in json.dumps(first, ensure_ascii=False)
    later = bridge(plugin, "UserPromptSubmit", "hooks/recorder.py",
                   payload={**base, "invocationNum": 1, "lastUserInput": "context をください"})
    assert later == {}
    assert [item["data"]["prompt"] for item in seen(project)] == ["context をください"]


@pytest.mark.parametrize(("active", "expected"), [(False, "continue"), (True, "stop")])
def test_stop_continues_only_once(plugin, project, active, expected):
    payload = {"cwd": str(project), "workspacePaths": [str(project)], "conversationId": "exit2",
               "continuationActive": active}
    assert bridge(plugin, "Stop", "hooks/recorder.py", payload=payload)["decision"] == expected


def test_stop_always_returns_a_decision(plugin):
    assert bridge(plugin, "Stop", "hooks/recorder.py", payload="not json") == {"decision": "stop"}
