"""PostToolUse hook の入力解釈を Claude Code と Codex で揃えたことの回帰テスト。

Codex はファイル編集を apply_patch で行い、対象のパスを tool_input.file_path ではなく
patch 本文（tool_input.command）に入れる。file_path だけを見る hook は Codex で何もしない
まま緑に見えるので、両方の形で発火することを確かめる。結果はモデルに届く stdout の
additionalContext で返す（exit 0 の stderr はモデルに届かない）。
"""
from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
HELPER = PLUGIN / "scripts" / "hook_payload.py"
SPEC = importlib.util.spec_from_file_location("hook_payload", HELPER)
hook_payload = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook_payload)

RUBRIC_HOOK = PLUGIN / "skills/run-skill-rubric-governance/scripts/diff-rubric-impact.py"
MANIFEST_HOOK = PLUGIN / "skills/run-build-skill/scripts/lint-capability-manifest.py"


def patch_payload(body: str) -> dict:
    return {"tool_name": "apply_patch", "tool_input": {"command": body}}


def run_hook(script: Path, payload: dict | str, cwd: Path) -> subprocess.CompletedProcess:
    data = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(script)], input=data, capture_output=True, text=True, cwd=cwd, timeout=30
    )


def context_of(proc: subprocess.CompletedProcess) -> str:
    out = json.loads(proc.stdout)
    assert out["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
    return out["hookSpecificOutput"]["additionalContext"]


def test_patch_paths_keeps_existing_targets_only():
    body = "\n".join([
        "*** Begin Patch",
        "*** Add File: a/new.md",
        "+x",
        "*** Update File: b/old.md",
        "*** Move to: b/renamed.md",
        "@@",
        "*** Delete File: c/gone.md",
        "*** Update File: a/new.md",
        "*** End Patch",
    ])
    assert hook_payload.patch_paths(body) == ["a/new.md", "b/old.md", "b/renamed.md"]


def test_edited_paths_reads_both_hosts():
    assert hook_payload.edited_paths({"tool_input": {"file_path": "x/SKILL.md"}}) == ["x/SKILL.md"]
    assert hook_payload.edited_paths(patch_payload("*** Update File: y/SKILL.md\n")) == ["y/SKILL.md"]
    # Bash の command は patch ではないので、パスとして読まない
    assert hook_payload.edited_paths({"tool_name": "Bash", "tool_input": {"command": "*** Update File: z"}}) == []
    assert hook_payload.edited_paths({"tool_input": "not-a-dict"}) == []


def test_read_payload_tolerates_broken_input():
    assert hook_payload.read_payload(io.StringIO("")) == {}
    assert hook_payload.read_payload(io.StringIO("{broken")) == {}
    assert hook_payload.read_payload(io.StringIO("[1, 2]")) == {}


def test_rubric_hook_reminds_on_claude_and_codex(tmp_path):
    claude = run_hook(RUBRIC_HOOK, {"tool_input": {"file_path": "skills/x/references/rubric.json"}}, tmp_path)
    assert claude.returncode == 0
    assert "--proposal" in context_of(claude)
    codex = run_hook(RUBRIC_HOOK, patch_payload("*** Update File: skills/x/references/rubric.json\n"), tmp_path)
    assert codex.returncode == 0
    assert "rubric.json" in context_of(codex)


def test_rubric_hook_is_silent_for_other_files_and_bad_input(tmp_path):
    for payload in ({"tool_input": {"file_path": "README.md"}}, "{broken", ""):
        proc = run_hook(RUBRIC_HOOK, payload, tmp_path)
        assert proc.returncode == 0
        assert proc.stdout == ""


def test_manifest_hook_reports_violation_through_apply_patch(tmp_path):
    skill = tmp_path / "skills" / "demo" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: demo\n---\n# demo\n", encoding="utf-8")
    proc = run_hook(MANIFEST_HOOK, patch_payload("*** Update File: skills/demo/SKILL.md\n"), tmp_path)
    assert proc.returncode == 0
    text = context_of(proc)
    assert "skills/demo/SKILL.md" in text
    assert "description" in text


def test_manifest_hook_stays_silent_for_non_targets(tmp_path):
    (tmp_path / "notes.md").write_text("plain\n", encoding="utf-8")
    proc = run_hook(MANIFEST_HOOK, {"tool_input": {"file_path": str(tmp_path / "notes.md")}}, tmp_path)
    assert proc.returncode == 0
    assert proc.stdout == ""
