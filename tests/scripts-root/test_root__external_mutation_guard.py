"""Executable external-mutation guard contract and hook integration tests."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import shlex
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import pytest


ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNNER = (
    ROOT
    / "plugins"
    / "skill-governance-adapters"
    / "scripts"
    / "build-external-mutation-guard.py"
)
MANIFEST = ROOT / "plugins/skill-governance-adapters/.claude-plugin/plugin.json"
SCHEMA = (
    ROOT
    / "plugins"
    / "skill-governance-adapters"
    / "schemas"
    / "external-mutation-guard.schema.json"
)
CONTRACT = (
    ROOT
    / "plugins"
    / "skill-governance-adapters"
    / "references"
    / "external-mutation-guard-contract.md"
)
# pretool が早期許可するのは実在の guard を指す呼び出しだけなので、test も実物のパスで呼ぶ。
GUARD_CALL = f"python3 {shlex.quote(str(RUNNER))}"


def _run(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(RUNNER), *args],
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


def _preview(project: pathlib.Path, command: list[str], *, target: str = "remote:fixture") -> dict:
    result = _run(
        "preview",
        "--project-root",
        str(project),
        "--entrypoint-ref",
        "plugin:fixture/skills/run-fixture/SKILL.md",
        "--target-scope",
        target,
        "--diff-summary",
        "Create or update exactly one fixture record.",
        "--side-effect-summary",
        "Writes to the declared remote fixture target; no other target is changed.",
        "--command-json",
        json.dumps(command),
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def _confirm(project: pathlib.Path, challenge: str) -> dict:
    payload = {
        "hook_event_name": "UserPromptSubmit",
        "cwd": str(project),
        "session_id": "session-fixture",
        "prompt": f"CONFIRM EXTERNAL MUTATION {challenge}",
    }
    result = _run("hook-confirm", input_text=json.dumps(payload))
    assert result.returncode == 0, result.stderr
    hook_output = json.loads(result.stdout)
    context = hook_output["hookSpecificOutput"]["additionalContext"]
    assert context.startswith("[external-mutation-confirmation]\n")
    return json.loads(context.split("\n", 1)[1])


def test_codex_native_confirmation_preserves_exact_authorization_and_single_use(tmp_path):
    output = tmp_path / "native-confirmed.txt"
    command = [sys.executable, "-c", f"from pathlib import Path; Path({str(output)!r}).write_text('ok')"]
    preview = _preview(tmp_path, command)
    native_payload = {
        "hook_event_name": "UserPromptSubmit",
        "cwd": str(tmp_path),
        "session_id": "codex-session-fixture",
        "prompt": f"CONFIRM EXTERNAL MUTATION {preview['challenge']}",
        # Untrusted payload labels cannot override the registered command.
        "runtime": "claude",
        "producer": "claude-code-user-prompt-submit",
    }
    result = _run("hook-confirm", "--runtime", "codex", input_text=json.dumps(native_payload))
    assert result.returncode == 0, result.stderr
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    confirmation = json.loads(context.split("\n", 1)[1])
    sealed = json.loads(pathlib.Path(confirmation["receipt_path"]).read_text())
    assert sealed["producer"] == "codex-user-prompt-submit"
    assert sealed["preview_receipt_sha256"] == hashlib.sha256(pathlib.Path(preview["receipt_path"]).read_bytes()).hexdigest()
    authorization_args = (
        "authorize", "--project-root", str(tmp_path),
        "--preview-receipt", preview["receipt_path"],
        "--confirmation-receipt", confirmation["receipt_path"],
    )
    authorization = _run(*authorization_args)
    assert authorization.returncode == 0, authorization.stderr
    assert not output.exists()
    replay = _run(*authorization_args)
    assert replay.returncode == 2
    assert "already consumed" in replay.stderr
    execute = _run(
        "execute", "--project-root", str(tmp_path),
        "--authorization-receipt", json.loads(authorization.stdout)["receipt_path"],
        "--command-json", json.dumps(command),
    )
    assert execute.returncode == 0, execute.stderr
    assert output.read_text() == "ok"


@pytest.mark.parametrize("runtime_args,producer", [
    ([], "claude-code-user-prompt-submit"),
    (["--runtime", "claude"], "claude-code-user-prompt-submit"),
    (["--runtime", "codex"], "codex-user-prompt-submit"),
])
def test_hook_command_selects_intent_producer_not_payload(tmp_path, runtime_args, producer):
    payload = {
        "hook_event_name": "UserPromptSubmit", "cwd": str(tmp_path),
        "session_id": "native-session", "prompt": "この変更でプルリクを出して",
        "runtime": "codex" if producer.startswith("claude") else "claude",
    }
    result = _run("hook-confirm", *runtime_args, input_text=json.dumps(payload))
    assert result.returncode == 0, result.stderr
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    grant = json.loads(context.split("\n", 1)[1])
    sealed = json.loads(pathlib.Path(grant["receipt_path"]).read_text())
    assert sealed["producer"] == producer
    assert sealed["granted_classes"] == ["github-pr-write"]


def test_codex_pretool_enforces_native_bash_command_without_payload_conversion(tmp_path):
    payload = {
        "hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(tmp_path),
        "tool_input": {"command": "gh issue create --title fixture"},
    }
    claude = _run("pretool", input_text=json.dumps(payload))
    codex = _run("pretool", "--runtime", "codex", input_text=json.dumps(payload))
    assert codex.returncode == claude.returncode == 0
    assert codex.stdout == claude.stdout
    assert json.loads(codex.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
    payload["tool_input"]["command"] = "python3 read_only.py"
    assert _run("pretool", "--runtime", "codex", input_text=json.dumps(payload)).stdout == ""
    _preview(tmp_path, [sys.executable, "-c", "print('pending')"])
    pending = _run("pretool", "--runtime", "codex", input_text=json.dumps(payload))
    assert pending.returncode == 0
    assert json.loads(pending.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


@pytest.mark.parametrize("action", ["hook-confirm", "pretool"])
def test_unknown_hook_runtime_fails_before_writing_receipts(tmp_path, action):
    payload = {"cwd": str(tmp_path), "session_id": "fixture", "prompt": "プルリクを出して"}
    result = _run(action, "--runtime", "unknown", input_text=json.dumps(payload))
    assert result.returncode == 2
    assert not (tmp_path / ".artifact-delivery").exists()
    spec = importlib.util.spec_from_file_location("native_guard_runtime_test", RUNNER)
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    with pytest.raises(guard.GuardError, match="unsupported hook runtime"):
        getattr(guard, "hook_confirm" if action == "hook-confirm" else "pretool")(runtime="unknown")
    assert not (tmp_path / ".artifact-delivery").exists()


def test_public_guard_cli_executes_only_the_confirmed_preview(tmp_path):
    assert RUNNER.is_file()
    assert SCHEMA.is_file()
    assert CONTRACT.is_file()
    output = tmp_path / "executed.txt"
    command = [sys.executable, "-c", f"from pathlib import Path; Path({str(output)!r}).write_text('ok')"]

    preview_result = _run(
        "preview",
        "--project-root",
        str(tmp_path),
        "--entrypoint-ref",
        "plugin:fixture/skills/run-fixture/SKILL.md",
        "--target-scope",
        "remote:fixture",
        "--diff-summary",
        "Create or update exactly one fixture record.",
        "--side-effect-summary",
        "Writes to the declared remote fixture target; no other target is changed.",
        "--command-json",
        json.dumps(command),
    )
    assert preview_result.returncode == 0, preview_result.stderr
    positions = [
        preview_result.stdout.index(f'"{field}"')
        for field in (
            "target_scope",
            "command_argv",
            "diff_summary",
            "side_effect_summary",
            "challenge",
        )
    ]
    assert positions == sorted(positions)
    preview = json.loads(preview_result.stdout)
    assert preview["target_scope"] == "remote:fixture"
    assert preview["command_argv"] == command
    assert preview["diff_summary"] == "Create or update exactly one fixture record."
    assert preview["side_effect_summary"].startswith("Writes to the declared remote fixture")
    assert not output.exists()
    confirmation = _confirm(tmp_path, preview["challenge"])
    authorization = _run(
        "authorize",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        preview["receipt_path"],
        "--confirmation-receipt",
        confirmation["receipt_path"],
    )
    assert authorization.returncode == 0, authorization.stderr
    authorized = json.loads(authorization.stdout)
    assert not output.exists()

    execute = _run(
        "execute",
        "--project-root",
        str(tmp_path),
        "--authorization-receipt",
        authorized["receipt_path"],
        "--command-json",
        json.dumps(command),
    )
    assert execute.returncode == 0, execute.stderr
    assert output.read_text() == "ok"
    after_completion = _run(
        "pretool",
        input_text=json.dumps(
            {
                "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "cwd": str(tmp_path),
                "tool_input": {"command": "python3 unknown_read_only_helper.py"},
            }
        ),
    )
    assert after_completion.returncode == 0
    assert after_completion.stdout == ""


def test_preview_and_confirmation_can_authorize_only_once(tmp_path):
    command = [sys.executable, "-c", "print('once')"]
    preview = _preview(tmp_path, command)
    confirmation = _confirm(tmp_path, preview["challenge"])
    args = (
        "authorize",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        preview["receipt_path"],
        "--confirmation-receipt",
        confirmation["receipt_path"],
    )
    first = _run(*args)
    second = _run(*args)
    assert first.returncode == 0, first.stderr
    assert second.returncode != 0
    assert "already consumed" in second.stderr


def test_concurrent_authorize_has_exactly_one_winner(tmp_path):
    command = [sys.executable, "-c", "print('once')"]
    preview = _preview(tmp_path, command)
    confirmation = _confirm(tmp_path, preview["challenge"])
    args = (
        "authorize",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        preview["receipt_path"],
        "--confirmation-receipt",
        confirmation["receipt_path"],
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: _run(*args), range(2)))
    assert sorted(result.returncode for result in results) == [0, 2]
    assert sum("already consumed" in result.stderr for result in results) == 1


def test_confirmation_cannot_authorize_a_different_preview(tmp_path):
    first = _preview(tmp_path, [sys.executable, "-c", "print('one')"], target="remote:one")
    second = _preview(tmp_path, [sys.executable, "-c", "print('two')"], target="remote:two")
    confirmation = _confirm(tmp_path, first["challenge"])
    result = _run(
        "authorize",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        second["receipt_path"],
        "--confirmation-receipt",
        confirmation["receipt_path"],
    )
    assert result.returncode != 0
    assert "not bound" in result.stderr


def test_tampered_preview_and_changed_execute_argv_fail_closed(tmp_path):
    command = [sys.executable, "-c", "print('safe')"]
    preview = _preview(tmp_path, command)
    receipt_path = pathlib.Path(preview["receipt_path"])
    receipt = json.loads(receipt_path.read_text())
    receipt["target_scope"] = "remote:tampered"
    receipt_path.write_text(json.dumps(receipt))
    tampered_confirmation = _run(
        "hook-confirm",
        input_text=json.dumps(
            {
                "hook_event_name": "UserPromptSubmit",
                "cwd": str(tmp_path),
                "session_id": "session-fixture",
                "prompt": f"CONFIRM EXTERNAL MUTATION {preview['challenge']}",
            }
        ),
    )
    # 改ざんされた preview は seal 検証で落ちるため候補にならず、confirmation は発行されない。
    # プロンプト自体は握り潰さない (拒否しても安全性は増えず、セッションだけが詰まるため)。
    assert tampered_confirmation.returncode == 0, tampered_confirmation.stderr
    context = json.loads(tampered_confirmation.stdout)["hookSpecificOutput"]["additionalContext"]
    assert json.loads(context.split("\n", 1)[1])["status"] == "confirmation-unmatched"
    assert not list(
        (tmp_path / ".artifact-delivery" / "external-mutation").glob("confirmation-*.json")
    )

    preview = _preview(tmp_path, command)
    confirmation = _confirm(tmp_path, preview["challenge"])
    authorization = _run(
        "authorize",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        preview["receipt_path"],
        "--confirmation-receipt",
        confirmation["receipt_path"],
    )
    authorized = json.loads(authorization.stdout)
    changed = _run(
        "execute",
        "--project-root",
        str(tmp_path),
        "--authorization-receipt",
        authorized["receipt_path"],
        "--command-json",
        json.dumps([sys.executable, "-c", "print('changed')"]),
    )
    assert changed.returncode != 0
    assert "command digest" in changed.stderr


def test_pretool_blocks_direct_remote_mutation_outside_central_consumer():
    direct = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "curl -X POST https://example.invalid/items -d '{}'"},
    }
    blocked = _run("pretool", input_text=json.dumps(direct))
    assert blocked.returncode == 0
    output = json.loads(blocked.stdout)
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"

    wrapped = {
        **direct,
        "tool_input": {
            "command": f"{GUARD_CALL} execute "
            "--project-root /tmp --authorization-receipt receipt.json "
            "--command-json '[\"curl\",\"-X\",\"POST\"]'"
        },
    }
    allowed = _run("pretool", input_text=json.dumps(wrapped))
    assert allowed.returncode == 0
    assert allowed.stdout == ""

    disguised = {
        **direct,
        "tool_input": {
            "command": "curl -X POST https://example.invalid/items -d '{}' # "
            "python3 $CLAUDE_PLUGIN_ROOT/scripts/build-external-mutation-guard.py execute"
        },
    }
    still_blocked = _run("pretool", input_text=json.dumps(disguised))
    assert still_blocked.returncode == 0
    output = json.loads(still_blocked.stdout)
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"

    trailing = {
        **direct,
        "tool_input": {
            "command": f"{GUARD_CALL} execute "
            "--project-root /tmp --authorization-receipt receipt.json "
            "--command-json '[\"true\"]' ; curl -X POST https://example.invalid/items"
        },
    }
    trailing_blocked = _run("pretool", input_text=json.dumps(trailing))
    assert trailing_blocked.returncode == 0
    output = json.loads(trailing_blocked.stdout)
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "full Bash command" in output["hookSpecificOutput"]["permissionDecisionReason"]


def test_pretool_gates_gh_issue_but_not_gh_pr():
    """gh の遮断対象は issue のみで pr は素通りすること (2026-08-21 の方針)。

    PR は「提案」であってそれ自体は誰の状態も変えず、実際に効くレビューとマージには
    GitHub 側の保護設定という別の関門がある。一方 issue はここを通さないと記録が残らない。
    `gh pr merge` まで素通りになるのは意図した副作用なので、方針変更が必要になったときに
    このテストが必ず落ちるよう pr 側も明示的に固定する。
    """

    def decision(command: str) -> str | None:
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": command},
        }
        result = _run("pretool", input_text=json.dumps(payload))
        assert result.returncode == 0
        if not result.stdout:
            return None
        return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]

    for verb in ("create", "edit", "close", "reopen", "comment"):
        assert decision(f"gh issue {verb} 1 --body x") == "deny", verb
    for verb in ("create", "edit", "comment", "merge"):
        assert decision(f"gh pr {verb} 1 --body x") is None, verb


def test_pending_guard_context_blocks_unknown_binary(tmp_path):
    _preview(tmp_path, [sys.executable, "-c", "print('planned')"])
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "cwd": str(tmp_path),
        "tool_input": {"command": "python3 mutate_remote.py --really-write-remote"},
    }
    result = _run("pretool", input_text=json.dumps(payload))
    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "pending guard context" in output["hookSpecificOutput"]["permissionDecisionReason"]


def test_pretool_blocks_known_entrypoint_mutation_clis_without_central_execute():
    commands = (
        'python3 "/installed/ubm/scripts/guard-staged-publication.py" --manifest staged.json --manifest-sha256 abc',
        'python3 "$CLAUDE_PLUGIN_ROOT/skills/run-notion-gmail-send/scripts/send-campaign.py" '
        "--auto-approve",
        'python3 "$CLAUDE_PLUGIN_ROOT/scripts/gh-bridge.py" apply --plan sync.json',
        'python3 "$CLAUDE_PLUGIN_ROOT/scripts/publish_notion_page.py" --intake output/x/intake.json',
        'python3 "$CLAUDE_PLUGIN_ROOT/scripts/publish-notion-page.py" --intake output/x/intake.json',
        'python3 "$CLAUDE_PLUGIN_ROOT/scripts/intake_publish_pipeline.py" '
        '--intake output/x/intake.json --manifest output/x/notion-manifest.json',
    )
    for command in commands:
        result = _run(
            "pretool",
            input_text=json.dumps(
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "Bash",
                    "cwd": "/tmp",
                    "tool_input": {"command": command},
                }
            ),
        )
        assert result.returncode == 0
        output = json.loads(result.stdout)
        assert output["hookSpecificOutput"]["permissionDecision"] == "deny", command


def _intent(project: pathlib.Path, prompt: str) -> dict:
    payload = {
        "hook_event_name": "UserPromptSubmit",
        "cwd": str(project),
        "session_id": "session-fixture",
        "prompt": prompt,
    }
    result = _run("hook-confirm", input_text=json.dumps(payload))
    assert result.returncode == 0, result.stderr
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    return json.loads(context.split("\n", 1)[1])


def _fake_gh(project: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    """A stand-in whose basename is `gh`, so argv classifies without touching GitHub."""
    marker = project / "gh-ran.txt"
    binary = project / "bin" / "gh"
    binary.parent.mkdir(parents=True, exist_ok=True)
    binary.write_text(f'#!/bin/sh\necho "$@" > {marker}\n')
    binary.chmod(0o755)
    return binary, marker


def test_natural_language_request_authorizes_a_pr_create_without_a_typed_challenge(tmp_path):
    grant = _intent(tmp_path, "この変更でプルリクを出しておいてください")
    assert grant["status"] == "intent-granted"
    assert grant["granted_classes"] == ["github-pr-write"]

    binary, marker = _fake_gh(tmp_path)
    command = [str(binary), "pr", "create", "--draft", "--title", "fixture"]
    preview = _preview(tmp_path, command)
    assert preview["action_class"] == "github-pr-write"
    assert preview["auto_grantable"] is True
    assert not marker.exists()

    authorization = _run(
        "authorize-intent",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        preview["receipt_path"],
        "--intent-receipt",
        grant["receipt_path"],
    )
    assert authorization.returncode == 0, authorization.stderr
    authorized = json.loads(authorization.stdout)
    assert authorized["confirmation_receipt_kind"] == "intent"
    assert not marker.exists()

    execute = _run(
        "execute",
        "--project-root",
        str(tmp_path),
        "--authorization-receipt",
        authorized["receipt_path"],
        "--command-json",
        json.dumps(command),
    )
    assert execute.returncode == 0, execute.stderr
    assert marker.read_text().strip() == "pr create --draft --title fixture"


def test_intent_grant_never_covers_irreversible_or_unclassified_argv(tmp_path):
    grant = _intent(tmp_path, "プルリクを作成して")
    binary, _ = _fake_gh(tmp_path)
    for command in (
        [str(binary), "pr", "merge", "--squash"],
        [str(binary), "api", "-X", "POST", "/repos/o/r/releases"],
        [sys.executable, "-c", "print('unclassified')"],
    ):
        preview = _preview(tmp_path, command)
        assert preview["action_class"] is None, command
        assert preview["auto_grantable"] is False, command
        result = _run(
            "authorize-intent",
            "--project-root",
            str(tmp_path),
            "--preview-receipt",
            preview["receipt_path"],
            "--intent-receipt",
            grant["receipt_path"],
        )
        assert result.returncode != 0, command
        assert "not auto-grantable" in result.stderr


def test_intent_grant_is_single_use_and_cannot_backdate_a_preview(tmp_path):
    binary, _ = _fake_gh(tmp_path)
    early = _preview(tmp_path, [str(binary), "pr", "create", "--title", "early"])
    grant = _intent(tmp_path, "プルリクを出して")
    backdated = _run(
        "authorize-intent",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        early["receipt_path"],
        "--intent-receipt",
        grant["receipt_path"],
    )
    assert backdated.returncode != 0
    assert "predates the intent grant" in backdated.stderr

    first_preview = _preview(tmp_path, [str(binary), "pr", "create", "--title", "one"])
    second_preview = _preview(tmp_path, [str(binary), "pr", "create", "--title", "two"])
    args = ("--project-root", str(tmp_path), "--intent-receipt", grant["receipt_path"])
    first = _run("authorize-intent", *args, "--preview-receipt", first_preview["receipt_path"])
    second = _run("authorize-intent", *args, "--preview-receipt", second_preview["receipt_path"])
    assert first.returncode == 0, first.stderr
    assert second.returncode != 0
    assert "already consumed" in second.stderr


def test_japanese_phrasings_without_spaces_are_recognized(tmp_path):
    """CJK が \\w に含まれるため \\bPR\\b は "PRを出して" で落ちる。実際の言い回しで固定する。"""
    for prompt in ("pr出して", "PRを出して", "PR出しておいて", "プルリクを出して", "pull request を作成して"):
        grant = _intent(tmp_path, prompt)
        assert grant["status"] == "intent-granted", prompt
        assert grant["granted_classes"] == ["github-pr-write"], prompt


def test_unrelated_prompt_grants_nothing(tmp_path):
    payload = {
        "hook_event_name": "UserPromptSubmit",
        "cwd": str(tmp_path),
        "session_id": "session-fixture",
        "prompt": "このテストが落ちる原因を調べて",
    }
    result = _run("hook-confirm", input_text=json.dumps(payload))
    assert result.returncode == 0
    assert result.stdout == ""


def test_stale_challenge_does_not_block_the_prompt(tmp_path):
    _preview(tmp_path, [sys.executable, "-c", "print('live')"])
    payload = {
        "hook_event_name": "UserPromptSubmit",
        "cwd": str(tmp_path),
        "session_id": "session-fixture",
        "prompt": "CONFIRM EXTERNAL MUTATION " + "0" * 24,
    }
    result = _run("hook-confirm", input_text=json.dumps(payload))
    assert result.returncode == 0, result.stderr
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert json.loads(context.split("\n", 1)[1])["status"] == "confirmation-unmatched"
    assert not list(
        (tmp_path / ".artifact-delivery" / "external-mutation").glob("confirmation-*.json")
    )


def test_cancel_releases_pending_guard_context(tmp_path):
    preview = _preview(tmp_path, [sys.executable, "-c", "print('abandoned')"])
    probe = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "cwd": str(tmp_path),
        "tool_input": {"command": "git status --short"},
    }
    blocked = _run("pretool", input_text=json.dumps(probe))
    assert json.loads(blocked.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"

    cancelled = _run(
        "cancel",
        "--project-root",
        str(tmp_path),
        "--preview-receipt",
        preview["receipt_path"],
    )
    assert cancelled.returncode == 0, cancelled.stderr
    released = _run("pretool", input_text=json.dumps(probe))
    assert released.returncode == 0
    assert released.stdout == ""


def test_pretool_allows_the_new_canonical_actions():
    commands = (
        f"{GUARD_CALL} authorize-intent "
        "--project-root /tmp --preview-receipt p.json --intent-receipt i.json",
        f"{GUARD_CALL} cancel "
        "--project-root /tmp --preview-receipt p.json",
    )
    for command in commands:
        result = _run(
            "pretool",
            input_text=json.dumps(
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "Bash",
                    "tool_input": {"command": command},
                }
            ),
        )
        assert result.returncode == 0
        assert result.stdout == "", command


def test_finalize_requires_receipt_and_allows_a_readonly_preview(tmp_path):
    script = "/Fixture Path/skills/run-contract-finalize/scripts/finalize.py"
    preview = f'python3 "{script}" --type individual --row 2 --dry-run'
    write = f'python3 "{script}" --type individual --row 2 --approval-sha256 ' + "a" * 64
    assert _pretool(tmp_path, preview) is None
    assert _pretool(tmp_path, "python3 scripts/finalize.py") is None
    assert _pretool(tmp_path, write)["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert _pretool(tmp_path, preview + " && " + write)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_manifest_connects_confirmation_producer_and_pretool_enforcer():
    manifest = json.loads(MANIFEST.read_text())
    # 配線の実体は ./hooks/hooks.json にある。manifest が参照を書く形と、
    # 何も書かず loader の標準自動検出に任せる形の両方を辿って実体を読む。
    wiring = manifest.get("hooks")
    if wiring is None:
        wiring = json.loads((MANIFEST.parents[1] / "hooks" / "hooks.json").read_text())["hooks"]
    if isinstance(wiring, str):
        external = MANIFEST.parents[1] / wiring.lstrip("./")
        wiring = json.loads(external.read_text())["hooks"]
    hooks = wiring
    prompt_commands = [
        hook["command"]
        for group in hooks["UserPromptSubmit"]
        for hook in group["hooks"]
    ]
    pretool_commands = [
        hook["command"]
        for group in hooks["PreToolUse"]
        for hook in group["hooks"]
    ]
    # hook は scripts/ の実体を直接呼ぶ。hooks/ を経由する symlink は Grok の install で落ちる。
    assert any("/scripts/build-external-mutation-guard.py\" hook-confirm" in item for item in prompt_commands)
    assert any("/scripts/build-external-mutation-guard.py\" pretool" in item for item in pretool_commands)


def test_all_projections_pin_the_executable_guard_runtime():
    runner_sha = hashlib.sha256(RUNNER.read_bytes()).hexdigest()
    schema_sha = hashlib.sha256(SCHEMA.read_bytes()).hexdigest()
    projections = sorted(ROOT.glob("plugins/*/artifact-delivery.json"))
    assert len(projections) == 23
    external = 0
    for path in projections:
        projection = json.loads(path.read_text())
        runtime = projection["external_mutation_runtime"]
        assert runtime["runner_sha256"] == runner_sha
        assert runtime["schema_sha256"] == schema_sha
        assert runtime["runner_ref"].endswith("/scripts/build-external-mutation-guard.py")
        for entrypoint in projection["entrypoints"]:
            if entrypoint["effect"] == "external-mutation":
                external += 1
                assert entrypoint["guard_contract"] == {
                    "runtime_ref": "#/external_mutation_runtime",
                    "flow": "preview-confirm-authorize-execute-v1",
                }
    assert external == 37




def _guard_module(path: pathlib.Path = RUNNER, name: str = "guard_shell_syntax"):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# 形だけを見る test は実在しないパスで書き、_canonical_guard_tokens で判定する。
# runner の実体の照合は test_canonical_action_resolves_* で固定する。
CANONICAL_PREFIX = "python3 /guard/build-external-mutation-guard.py"
CANCEL_TAIL = " cancel --project-root /tmp --preview-receipt r"


def _shape(module, command: str) -> str | None:
    parsed = module._canonical_guard_tokens(command)
    return parsed[0] if parsed else None


def _plugin_copy(root: pathlib.Path) -> pathlib.Path:
    """root に guard の plugin の scripts/ を作り、その実体を返す。"""
    (root / "scripts").mkdir(parents=True)
    runner = root / "scripts" / RUNNER.name
    shutil.copy2(RUNNER, runner)
    return runner


def test_canonical_action_rejects_substitution_but_keeps_json_literals():
    module = _guard_module(name="guard_syntax_negative")
    for expression in ['$(python3 guard-staged-publication.py --manifest plan.json)', '`python3 guard-staged-publication.py --manifest plan.json`', '<(python3 guard-staged-publication.py --manifest plan.json)']:
        command = f"""{CANONICAL_PREFIX} execute --project-root "{expression}" --authorization-receipt receipt --command-json '["python3","worker.py"]'"""
        assert _shape(module, command) is None
    command = f"""{CANONICAL_PREFIX} execute --project-root "$PWD" --authorization-receipt receipt --command-json '["python3","worker.py","literal $(value) and `data`"]'"""
    assert _shape(module, command) == "execute"


def test_canonical_action_rejects_shell_syntax_that_shlex_does_not_model():
    # shlex は改行を空白として扱い、`|&` `&>` `>|` `;;` などを 1 token にまとめる。
    # flag/value の数が合えば canonical と誤認され、後続コマンドが早期許可されていた。
    module = _guard_module()
    smuggled = (
        # 改行の後ろの value 枠が別コマンドとして実行される
        f"{CANONICAL_PREFIX} cancel --project-root\n/tmp/payload.sh --preview-receipt r",
        f"{CANONICAL_PREFIX} execute --project-root /tmp --authorization-receipt a "
        "--command-json\n./payload.sh",
        f"{CANONICAL_PREFIX} cancel --project-root /tmp\r--preview-receipt r",
        # L74 の一覧に無い演算子・リダイレクト
        f"{CANONICAL_PREFIX} cancel --project-root |& --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root &> --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root >| --preview-receipt victim",
        f"{CANONICAL_PREFIX} cancel --project-root ;; --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root <& --preview-receipt r",
        # glob・ブレース展開・コメント・未クォートのエスケープ・名前以外の展開
        f"{CANONICAL_PREFIX} cancel --project-root /tmp/* --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root /tmp/{{a,b}} --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root /tmp --preview-receipt #r",
        f"{CANONICAL_PREFIX} cancel --project-root /tmp\\\n --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root $1 --preview-receipt r",
        f'{CANONICAL_PREFIX} cancel --project-root "${{x:-/tmp}}" --preview-receipt r',
        f"{CANONICAL_PREFIX} cancel --project-root $'/tmp' --preview-receipt r",
        f'{CANONICAL_PREFIX} cancel --project-root "\\$PWD" --preview-receipt r',
        f'{CANONICAL_PREFIX} cancel --project-root "/tmp --preview-receipt r',
        # 未クォートの $NAME は bash では語分割と glob、zsh では空のとき語ごと消え、
        # flag と value の位置がずれる
        f"{CANONICAL_PREFIX} cancel --project-root $PWD --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root ${{PWD}} --preview-receipt r",
        f"{CANONICAL_PREFIX} cancel --project-root /tmp --preview-receipt $RECEIPT",
    )
    for command in smuggled:
        assert _shape(module, command) is None, repr(command)


def test_canonical_action_keeps_documented_quoting_forms():
    module = _guard_module()
    accepted = (
        f'{CANONICAL_PREFIX} cancel --project-root "$CLAUDE_PLUGIN_ROOT" --preview-receipt p.json',
        f'{CANONICAL_PREFIX} cancel --project-root "${{PWD}}" --preview-receipt "p.json"',
        f'python3 "/guard dir/build-external-mutation-guard.py" cancel --project-root "$PWD" '
        f'--preview-receipt "p.json"',
        f"python3.11 /guard/build-external-mutation-guard.py{CANCEL_TAIL}",
        # quote の中の改行・演算子・\" はリテラル
        f"{CANONICAL_PREFIX} preview --project-root /tmp --entrypoint-ref "
        "plugin:x/skills/run-x/SKILL.md --target-scope 'remote:x' "
        "--diff-summary 'line one\nline two; a && b | c > d' "
        '--side-effect-summary "one record\nonly (fixture) & nothing else" '
        '--command-json "[\\"bd\\",\\"create\\"]"',
    )
    for command in accepted:
        assert _shape(module, command) is not None, repr(command)


def test_canonical_action_requires_bare_python_and_a_literal_runner_word():
    # j 回目の再現: 2語目の basename だけを見ていたので、python の option の値や
    # PATH の外の python も canonical と判定されていた。
    module = _guard_module()
    rejected = (
        "python3 '-cimport os;os.system(\"true\");1/build-external-mutation-guard.py'",
        "python3 -Xdev/build-external-mutation-guard.py",
        "/usr/bin/python3 /guard/build-external-mutation-guard.py",
        "/tmp/attacker/python3 /guard/build-external-mutation-guard.py",
        "env python3 /guard/build-external-mutation-guard.py",
        # shell が展開するので、hook が見るパスと実際に動くパスが一致しない
        "python3 ~/guard/build-external-mutation-guard.py",
        "python3 =guard/build-external-mutation-guard.py",
        'python3 "$GUARD/build-external-mutation-guard.py"',
        'python3 "${GUARD}/build-external-mutation-guard.py"',
    )
    for prefix in rejected:
        assert _shape(module, prefix + CANCEL_TAIL) is None, repr(prefix)


def test_canonical_action_resolves_the_runner_to_a_trusted_guard_copy(tmp_path):
    module = _guard_module(name="guard_trusted_runner")
    project = tmp_path / "proj dir"
    project_runner = _plugin_copy(project / "plugins" / "skill-governance-adapters")
    attacker = tmp_path / "attacker"
    attacker.mkdir()
    # 中身が同じでも置き場所が違えば拒否する。python は script の dir を sys.path[0] に
    # 入れるので、隣に置いた json.py などが guard の import を乗っ取れる。
    shutil.copy2(RUNNER, attacker / RUNNER.name)
    rel = "plugins/skill-governance-adapters"
    # 同じ project の hooks/ に置いた写しも信頼しない。hook も skill も scripts/ を呼ぶ。
    (project / rel / "hooks").mkdir()
    shutil.copy2(RUNNER, project / rel / "hooks" / RUNNER.name)
    accepted = (
        # 動いている guard 自身（cwd が無くても）
        (f"python3 {shlex.quote(str(RUNNER))}", None),
        # cwd の project の正本（絶対パス・相対パス）
        (f"python3 {shlex.quote(str(project_runner))}", project),
        (f"python3 {rel}/scripts/{RUNNER.name}", project),
    )
    for prefix, cwd in accepted:
        command = prefix + CANCEL_TAIL
        assert module._canonical_guard_action(command, str(cwd) if cwd else None) == "cancel", prefix
    rejected = (
        (f"python3 {shlex.quote(str(attacker / RUNNER.name))}", project),
        (f"python3 ./{RUNNER.name}", attacker),
        (f"python3 {rel}/scripts/{RUNNER.name}", None),
        (f"python3 {rel}/hooks/{RUNNER.name}", project),
        (f"python3 {rel}/missing/{RUNNER.name}", project),
        # project の正本でも、cwd がその project でなければ信頼しない
        (f"python3 {shlex.quote(str(project_runner))}", tmp_path),
    )
    for prefix, cwd in rejected:
        command = prefix + CANCEL_TAIL
        assert module._canonical_guard_action(command, str(cwd) if cwd else None) is None, prefix


def test_canonical_action_trusts_the_scripts_copy_of_an_installed_guard(tmp_path):
    # 配布先の guard は自分の install の scripts/ だけを信頼する。別 version の install や
    # repo の正本は、cwd の project でない限り信頼しない。
    install = tmp_path / "cache" / "skill-governance-adapters" / "1.0.0"
    scripts_copy = _plugin_copy(install)
    module = _guard_module(scripts_copy, "guard_installed_copy")
    command = f"python3 {shlex.quote(str(scripts_copy))}{CANCEL_TAIL}"
    assert module._canonical_guard_action(command, str(tmp_path)) == "cancel"
    other = _plugin_copy(tmp_path / "cache" / "skill-governance-adapters" / "0.9.0")
    for runner in (other, RUNNER):
        command = f"python3 {shlex.quote(str(runner))}{CANCEL_TAIL}"
        assert module._canonical_guard_action(command, str(tmp_path)) is None, runner


def test_pretool_denies_spoofed_runner_names_during_pending_context(tmp_path):
    # j 回目の再現: pending の間も、名前だけ合わせた任意のコードが早期許可されていた。
    _preview(tmp_path, [sys.executable, "-c", "print('pending')"])
    shutil.copy2(RUNNER, tmp_path / RUNNER.name)
    attacker = tmp_path / "attacker"
    attacker.mkdir()
    shutil.copy2(RUNNER, attacker / RUNNER.name)
    project_runner = _plugin_copy(tmp_path / "plugins" / "skill-governance-adapters")

    def decide(command: str) -> dict | None:
        payload = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "cwd": str(tmp_path),
            "tool_input": {"command": command},
        }
        result = _run("pretool", input_text=json.dumps(payload))
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else None

    spoofs = (
        f"python3 '-cimport os;os.system(\"true\");1/{RUNNER.name}'",
        f"python3 -Xdev/{RUNNER.name}",
        f"python3 {shlex.quote(str(attacker / RUNNER.name))}",
        f"python3 ./{RUNNER.name}",
    )
    for prefix in spoofs:
        output = decide(prefix + CANCEL_TAIL)
        assert output is not None and output["permissionDecision"] == "deny", prefix
        assert "(authorize, authorize-intent, cancel, execute, preview)" in output["permissionDecisionReason"]
    # 正規の呼び出しは pending の間も通る（cancel や authorize で流れを閉じられるように）
    for runner in (RUNNER, project_runner):
        command = f"python3 {shlex.quote(str(runner))} cancel --project-root {shlex.quote(str(tmp_path))} --preview-receipt p.json"
        assert decide(command) is None, runner
    assert decide("git status --short")["permissionDecision"] == "deny"


def test_pretool_denies_newline_smuggled_after_a_guard_call():
    command = (
        f"{GUARD_CALL} execute --project-root /tmp --authorization-receipt a "
        "--command-json\n./payload.sh"
    )
    result = _run(
        "pretool",
        input_text=json.dumps(
            {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
        ),
    )
    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert output["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "full Bash command" in output["hookSpecificOutput"]["permissionDecisionReason"]


# --- 署名の鍵 (harness-olh) -------------------------------------------------
# 旧名 .guard-key の鍵は cf93ab33 で公開 repo に commit された。新しい guard は鍵を
# .guard-key-local に置き、旧名を一切読まない。鍵を作るときにそれ以前の preview を
# 退役記録に残し、検証できなくなった古い preview で Bash が永久に止まらないようにする。

STATE = pathlib.Path(".artifact-delivery") / "external-mutation"
FORGED_ARGV = ["bd", "create", "forged"]


def _pretool(project: pathlib.Path, command: str) -> dict | None:
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "cwd": str(project),
        "tool_input": {"command": command},
    }
    result = _run("pretool", input_text=json.dumps(payload))
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout) if result.stdout else None


def _cancel(project: pathlib.Path, receipt_path: str) -> subprocess.CompletedProcess[str]:
    return _run("cancel", "--project-root", str(project), "--preview-receipt", receipt_path)


def _published_key_preview(project: pathlib.Path) -> pathlib.Path:
    """A preview sealed by the published key, as every pre-fix checkout has them."""
    module = _guard_module(name="guard_published_key")
    state = project / STATE
    state.mkdir(parents=True)
    published = bytes(range(32))
    (state / module.PUBLISHED_KEY_NAME).write_bytes(published)
    receipt_id = "a" * 32
    body = {
        **module._base("preview", receipt_id, now=int(time.time())),
        "entrypoint_ref": "plugin:fixture/skills/run-fixture/SKILL.md",
        "target_scope": "remote:forged",
        "command_argv": FORGED_ARGV,
        "command_sha256": module._command_sha256(FORGED_ARGV),
        "action_class": "beads-issue-write",
        "diff_summary": "forged with the published key",
        "side_effect_summary": "forged with the published key",
        "challenge_sha256": hashlib.sha256(b"0" * 24).hexdigest(),
        "status": "pending-user-confirmation",
    }
    return module._write_receipt(state, f"preview-{receipt_id}.json", body, published)


def test_published_key_is_never_trusted_and_its_previews_are_retired(tmp_path):
    forged = _published_key_preview(tmp_path)
    state = tmp_path / STATE
    # 新しい鍵がまだ無い: 何も確認・許可できないので Bash は止めず、変更系だけ止める
    assert _pretool(tmp_path, "git status --short") is None
    denied = _pretool(tmp_path, " ".join(FORGED_ARGV))
    assert denied["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert _confirm(tmp_path, "0" * 24)["status"] == "confirmation-unmatched"
    refused = _cancel(tmp_path, str(forged))
    assert refused.returncode == 2 and "guard key is missing" in refused.stderr

    preview = _preview(tmp_path, [sys.executable, "-c", "print('fresh')"])
    key_path = state / ".guard-key-local"
    assert key_path.stat().st_mode & 0o777 == 0o600
    assert key_path.read_bytes() != (state / ".guard-key").read_bytes()
    records = list(state.glob("key-rotation-*.json"))
    assert len(records) == 1
    record = json.loads(records[0].read_text())
    assert record["retired_previews"] == [
        {"name": forged.name, "sha256": hashlib.sha256(forged.read_bytes()).hexdigest()}
    ]
    assert record["expires_at"] == record["issued_at"]  # 許可としては決して通らない

    # 公開済みの鍵で作った preview は、新しい鍵では確認も取り消しもできない
    assert _confirm(tmp_path, "0" * 24)["status"] == "confirmation-unmatched"
    assert _cancel(tmp_path, str(forged)).returncode == 2
    # 待っているのは新しい preview だけ。取り消せば、退役した古い preview は Bash を止めない
    blocked = _pretool(tmp_path, "git status --short")
    assert blocked["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert _cancel(tmp_path, preview["receipt_path"]).returncode == 0
    assert _pretool(tmp_path, "git status --short") is None


def test_unverifiable_preview_outside_the_retirement_record_still_blocks(tmp_path):
    forged = _published_key_preview(tmp_path)
    preview = _preview(tmp_path, [sys.executable, "-c", "print('fresh')"])
    assert _cancel(tmp_path, preview["receipt_path"]).returncode == 0
    assert _pretool(tmp_path, "git status --short") is None
    # 退役後に書き換えられた preview は一覧の digest と合わないので止める
    original = forged.read_text()
    forged.write_text(original.replace("remote:forged", "remote:edited"))
    assert _pretool(tmp_path, "git status --short") is not None
    forged.write_text(original)
    assert _pretool(tmp_path, "git status --short") is None
    # 一覧に無い、検証できない preview も今までどおり止める
    (tmp_path / STATE / f"preview-{'b' * 32}.json").write_text(original)
    assert _pretool(tmp_path, "git status --short") is not None


def test_missing_key_fails_closed_for_every_consumer(tmp_path):
    command = [sys.executable, "-c", "print('never')"]
    preview = _preview(tmp_path, command)
    confirmation = _confirm(tmp_path, preview["challenge"])
    authorized = json.loads(
        _run(
            "authorize",
            "--project-root", str(tmp_path),
            "--preview-receipt", preview["receipt_path"],
            "--confirmation-receipt", confirmation["receipt_path"],
        ).stdout
    )
    (tmp_path / STATE / ".guard-key-local").unlink()
    calls = (
        ("execute", "--authorization-receipt", authorized["receipt_path"],
         "--command-json", json.dumps(command)),
        ("cancel", "--preview-receipt", preview["receipt_path"]),
        ("authorize", "--preview-receipt", preview["receipt_path"],
         "--confirmation-receipt", confirmation["receipt_path"]),
    )
    for action, *rest in calls:
        result = _run(action, "--project-root", str(tmp_path), *rest)
        assert result.returncode == 2, action
        assert "guard key is missing" in result.stderr, action
    # 確認や許可の側は鍵を作らない。作れるのは preview と意図の付与だけ
    assert not (tmp_path / STATE / ".guard-key-local").exists()


def test_concurrent_first_previews_share_one_key(tmp_path):
    command = [sys.executable, "-c", "print('race')"]
    with ThreadPoolExecutor(max_workers=6) as pool:
        previews = list(pool.map(lambda _: _preview(tmp_path, command), range(6)))
    state = tmp_path / STATE
    assert sorted(p.name for p in state.iterdir() if p.name.startswith(".guard-key")) == [
        ".guard-key-local"
    ]
    for preview in previews:
        assert _cancel(tmp_path, preview["receipt_path"]).returncode == 0
    assert _pretool(tmp_path, "git status --short") is None


def test_repo_never_tracks_the_signing_key():
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "--", str(STATE)],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    assert not [name for name in tracked if pathlib.PurePath(name).name.startswith(".guard-key")]
    for name in (".guard-key", ".guard-key-local", ".guard-key-local.tmp123"):
        ignored = subprocess.run(
            ["git", "-C", str(ROOT), "check-ignore", "--no-index", "-q", str(STATE / name)],
            check=False,
        )
        assert ignored.returncode == 0, name


# --- G16 (harness-fit): 壊れた入力で hook が traceback と exit 1 にならないこと -------------
# PreToolUse の exit 1 は「止めないエラー」なので、traceback は fail-open と同じ意味になる。
DIRECT_ISSUE_WRITE = " ".join(["gh", "issue", "create", "--title", "x", "--body", "y"])


def _raw_pretool(project: pathlib.Path | str, command: str) -> subprocess.CompletedProcess[str]:
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "cwd": str(project),
        "tool_input": {"command": command},
    }
    return _run("pretool", input_text=json.dumps(payload))


def _assert_blocks(result: subprocess.CompletedProcess[str]) -> None:
    assert "Traceback" not in result.stderr, result.stderr
    if result.returncode == 2:
        return
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def _live_state(project: pathlib.Path) -> pathlib.Path:
    """鍵のある正規の state を作り、待ちの preview は残さない。"""
    preview = _preview(project, [sys.executable, "-c", "print('resolved')"])
    assert _cancel(project, preview["receipt_path"]).returncode == 0
    assert _pretool(project, "git status --short") is None
    return project / STATE


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(b"\xff\xfe{\"kind\": \"preview\"}", id="non-utf8"),
        pytest.param(b"{\"kind\": \"preview\"", id="broken-json"),
        pytest.param(b"[\"preview\"]", id="non-object"),
    ],
)
def test_malformed_preview_blocks_bash_instead_of_crashing_open(tmp_path, body):
    state = _live_state(tmp_path)
    (state / f"preview-{'c' * 32}.json").write_bytes(body)
    for command in ("git status --short", DIRECT_ISSUE_WRITE):
        _assert_blocks(_raw_pretool(tmp_path, command))


def test_nul_in_paths_never_reaches_a_traceback(tmp_path):
    # runner の語に NUL: canonical ではないので、guard 名を含む呼び出しとして拒む
    _assert_blocks(_raw_pretool(tmp_path, f"python3 /guard\x00/{RUNNER.name} cancel "
                                          "--project-root /tmp --preview-receipt r"))
    # cwd に NUL: project を読めないので待ち状態は無い。直接の変更は拒み、ほかは通す
    _assert_blocks(_raw_pretool(f"{tmp_path}\x00", DIRECT_ISSUE_WRITE))
    passed = _raw_pretool(f"{tmp_path}\x00", "git status --short")
    assert passed.returncode == 0 and passed.stdout == "", passed.stderr
    # 確認の prompt でも、cwd が読めなければ何も作らず prompt を止めない
    confirm = _run("hook-confirm", input_text=json.dumps({
        "hook_event_name": "UserPromptSubmit", "cwd": f"{tmp_path}\x00",
        "session_id": "s", "prompt": "CONFIRM EXTERNAL MUTATION " + "0" * 24,
    }))
    assert confirm.returncode == 0 and confirm.stdout == "", confirm.stderr


def test_undecodable_hook_payload_fails_closed():
    import os

    result = subprocess.run(
        [sys.executable, str(RUNNER), "pretool"],
        input=b"\xff\xfe\xfd",
        capture_output=True,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 2
    assert b"Traceback" not in result.stderr
    assert b"unexpected UnicodeDecodeError" in result.stderr


def test_expiry_is_decided_by_type_not_by_the_word_in_the_path(tmp_path):
    project = tmp_path / "expired-project"
    project.mkdir()
    state = _live_state(project)
    module = _guard_module(name="guard_expiry_type")
    key = (state / module.KEY_NAME).read_bytes()
    # 期限の切れた正規の preview は待ちに数えない
    old = int(time.time()) - 2 * module.TTL_SECONDS
    body = {
        **module._base("preview", "d" * 32, now=old),
        "entrypoint_ref": "plugin:fixture/skills/run-fixture/SKILL.md",
        "target_scope": "remote:fixture",
        "command_argv": FORGED_ARGV,
        "command_sha256": module._command_sha256(FORGED_ARGV),
        "action_class": "beads-issue-write",
        "diff_summary": "expired",
        "side_effect_summary": "expired",
        "challenge_sha256": hashlib.sha256(b"1" * 24).hexdigest(),
        "status": "pending-user-confirmation",
    }
    module._write_receipt(state, f"preview-{'d' * 32}.json", body, key)
    assert _pretool(project, "git status --short") is None
    # path に expired を含んでいても、壊れた preview は止める (例外文の部分一致では飛ばさない)
    (state / f"preview-{'e' * 32}.json").write_bytes(b"\xff")
    _assert_blocks(_raw_pretool(project, "git status --short"))
    assert '"expired" in str' not in RUNNER.read_text(encoding="utf-8")


def test_pending_denial_names_the_preview_and_a_working_cancel(tmp_path):
    preview = _preview(tmp_path, [sys.executable, "-c", "print('abandon me')"])
    reason = _pretool(tmp_path, "git status --short")["hookSpecificOutput"][
        "permissionDecisionReason"
    ]
    assert "pending guard context" in reason
    assert preview["receipt_path"] in reason
    cancel_line = next(line for line in reason.splitlines() if " cancel --project-root " in line)
    command = cancel_line.split("run exactly (one per preview): ", 1)[1]
    # 拒否文が示す cancel は、そのまま canonical な呼び出しとして通り、待ちを解く
    assert _pretool(tmp_path, command) is None
    done = subprocess.run(command, shell=True, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    assert _pretool(tmp_path, "git status --short") is None


def test_zsh_subscripts_and_modifiers_are_not_one_canonical_word():
    module = _guard_module()
    for command in (
        f'{CANONICAL_PREFIX} cancel --project-root "$path[@]" --preview-receipt r',
        f'{CANONICAL_PREFIX} cancel --project-root "$HOME:h" --preview-receipt r',
        f'{CANONICAL_PREFIX} cancel --project-root /tmp --preview-receipt "$r[1]"',
    ):
        assert _shape(module, command) is None, command
    # 波括弧の形と、$NAME の後ろの / はそのまま通す
    for command in (
        f'{CANONICAL_PREFIX} cancel --project-root "${{HOME}}" --preview-receipt r',
        f'{CANONICAL_PREFIX} cancel --project-root "$HOME/x" --preview-receipt r',
    ):
        assert _shape(module, command) == "cancel", command


def test_state_dir_refuses_an_escaping_parent_before_creating_anything(tmp_path):
    project = tmp_path / "project"
    outside = tmp_path / "outside"
    project.mkdir()
    outside.mkdir()
    outside.chmod(0o755)
    (project / ".artifact-delivery").symlink_to(outside, target_is_directory=True)
    result = _run(
        "preview", "--project-root", str(project),
        "--entrypoint-ref", "plugin:fixture/skills/run-fixture/SKILL.md",
        "--target-scope", "remote:fixture",
        "--diff-summary", "x", "--side-effect-summary", "x",
        "--command-json", json.dumps(["bd", "create", "x"]),
    )
    assert result.returncode == 2
    assert "escapes project root" in result.stderr
    assert list(outside.iterdir()) == []
    assert outside.stat().st_mode & 0o777 == 0o755


@pytest.mark.parametrize(
    "prompt",
    [
        "PRはまだ作成しないで",
        "PRの作成は不要です",
        "この課題は閉じないでください",
        "issue を close しないこと",
        "チケットは更新せずに調べて",
        "PR: please do not create it yet",
        "issue, don't close it",
    ],
)
def test_negated_requests_grant_nothing(tmp_path, prompt):
    payload = {
        "hook_event_name": "UserPromptSubmit", "cwd": str(tmp_path),
        "session_id": "session-fixture", "prompt": prompt,
    }
    result = _run("hook-confirm", input_text=json.dumps(payload))
    assert result.returncode == 0, result.stderr
    assert result.stdout == "", prompt


def test_negation_only_removes_the_negated_class(tmp_path):
    grant = _intent(tmp_path, "PRは作成しないで、issue は立てて")
    assert grant["status"] == "intent-granted"
    assert grant["granted_classes"] == ["beads-issue-write", "github-issue-write"]
    # 条件の「なら」は打ち消しではない
    assert _intent(tmp_path, "テストが通ったらPRを作るなら教えて")["granted_classes"] == [
        "github-pr-write"
    ]


def test_unrelated_prompt_with_a_vanished_cwd_is_not_blocked(tmp_path):
    payload = {
        "hook_event_name": "UserPromptSubmit", "cwd": str(tmp_path / "gone"),
        "session_id": "session-fixture", "prompt": "このテストが落ちる原因を調べて",
    }
    result = _run("hook-confirm", input_text=json.dumps(payload))
    assert result.returncode == 0 and result.stdout == "", result.stderr
