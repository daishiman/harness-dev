#!/usr/bin/env python3
# /// script
# name: antigravity-hooks
# purpose: Antigravity のフック入出力を共通の Git、編集検査、失敗観測、評価集計へ接続する。
# inputs:
#   - argv: git|observe|notices|aggregate
#   - stdin: Antigravity のフック payload
# outputs:
#   - stdout: Antigravity 形式の JSON
# contexts: [C, E]
# network: false
# write-scope: 現在のワークスペースの eval-log/harness-creator 配下
# dependencies: []
# requires-python: ">=3.10"
# ///
"""Antigravity が送るイベントを既存の検査へ渡す。"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

from hook_payload import read_payload

ROOT = Path(__file__).resolve().parents[1]
STATE = Path("eval-log/harness-creator/antigravity")
CONVERSATION_ID = re.compile(r"[a-zA-Z0-9_-]{1,100}\Z")
NOTICES = {
    "lint-capability-manifest": "lint-capability-manifest が編集後の構成に違反を検出しました。変更したファイルを検査し、違反を解消してください。",
    "diff-rubric-impact": "ルーブリックが編集されました。改正案と変更前の評価記録から影響を算出し、版の変更前に確認してください。",
}
# Stop の出力は decision が必須。"continue" 以外の値は停止を許すので、集計の成否に関わらずこれを返す。
ALLOW_STOP = {"decision": "stop"}


def workspace(payload: dict) -> Path | None:
    cwd = payload.get("cwd")
    roots = payload.get("workspacePaths")
    if not isinstance(cwd, str) or not Path(cwd).is_absolute() or not isinstance(roots, list):
        return None
    directory = Path(cwd).resolve()
    candidates = [Path(root).resolve() for root in roots if isinstance(root, str) and Path(root).is_absolute()]
    return max(
        (root for root in candidates if root.is_dir() and directory.is_relative_to(root)),
        key=lambda root: len(root.parts),
        default=None,
    )


def within(root: Path, relative: Path) -> Path:
    target = (root / relative).resolve()
    if not target.is_relative_to(root) or target == root:
        raise ValueError("作業対象がワークスペースの外を指しています。")
    return target


def route(tool: str, payload: dict, event: str, **arguments: str) -> dict:
    call = payload["toolCall"]
    return {
        "hook_event_name": event,
        "tool_name": tool,
        "tool_input": arguments,
        "session_id": payload.get("conversationId"),
        "turn_id": payload.get("stepIdx"),
        "tool_use_id": call.get("id"),
        "error": payload.get("error"),
    }


def dispatch(
    hook: str, data: dict, root: Path | None = None, env: dict[str, str] | None = None,
    *, timeout: int = 4,
) -> subprocess.CompletedProcess:
    environment = {**os.environ, **(env or {}), "HC_ROOT": str(ROOT),
                   "PYTHONDONTWRITEBYTECODE": "1"}
    if root is not None:
        data["cwd"] = str(root)
    return subprocess.run(
        [sys.executable, str(ROOT / "hooks" / f"{hook}.py")],
        input=json.dumps(data), encoding="utf-8", capture_output=True,
        cwd=root or ROOT, env=environment, timeout=timeout, check=False,
    )


def git_guard(payload: dict) -> dict:
    call = payload.get("toolCall")
    args = call.get("args") if isinstance(call, dict) else None
    command = args.get("CommandLine") if isinstance(args, dict) else None
    if not isinstance(command, str):
        return {"decision": "deny", "reason": "コミット前検査にコマンドを渡せませんでした。"}
    result = dispatch(
        "wrap-git-commit-safe", route("Bash", payload, "PreToolUse", command=command),
        workspace(payload),
    )
    if result.returncode == 0:
        if result.stdout.strip():
            warning = json.loads(result.stdout)
            notices = warning.get("warnings") if isinstance(warning, dict) else None
            if not isinstance(notices, list) or not notices or warning.get("decision") != "warn" or any(
                not isinstance(item, dict) or not isinstance(item.get("message"), str) for item in notices
            ):
                raise ValueError("コミット前検査の警告を解釈できません。")
            return {"decision": "ask", "reason": " / ".join(item["message"] for item in notices)}
        return {"decision": "allow"}
    if result.returncode == 2:
        try:
            detail = json.loads(result.stderr)
        except ValueError:
            detail = {}
        reason = detail.get("reason") if isinstance(detail, dict) else None
        return {"decision": "deny", "reason": reason or "コミット前検査がコマンドを拒否しました。"}
    return {"decision": "deny", "reason": "コミット前検査を完了できませんでした。"}


def notice_dir(payload: dict, root: Path) -> Path | None:
    identity = payload.get("conversationId")
    if not isinstance(identity, str) or not CONVERSATION_ID.fullmatch(identity):
        return None
    return within(root, STATE / "notices" / identity)


def observe(payload: dict, root: Path) -> dict:
    call = payload.get("toolCall")
    if not isinstance(call, dict) or not isinstance(call.get("args"), dict):
        return {}
    name, args = call.get("name"), call["args"]
    path = args.get("Path")
    if payload.get("error"):
        data = route(str(name), payload, "PostToolUseFailure", file_path=path if isinstance(path, str) else "")
        state = within(root, STATE / "intelligence")
        result = dispatch("external-intelligence-observe", data, root,
                          {"HARNESS_AGENT": "other", "HARNESS_INTELLIGENCE_HOME": str(state)}, timeout=9)
        if result.stderr:
            print(result.stderr.rstrip(), file=sys.stderr)
        return {}
    if name not in {"edit_file", "write_file"} or not isinstance(path, str) or not path:
        return {}
    edited = within(root, Path(payload["cwd"]) / path)
    if not edited.is_file():
        return {}
    if edited.name == "rubric.json" or edited.name.endswith("rubric-template.json"):
        hook = "diff-rubric-impact"
    elif edited.suffix.lower() == ".md" or edited.name == "plugin-composition.yaml":
        hook = "lint-capability-manifest"
    else:
        return {}
    tool = "Edit" if name == "edit_file" else "Write"
    data = route(tool, payload, "PostToolUse", file_path=str(edited))
    result = dispatch(hook, data, root)
    if result.stderr:
        print(result.stderr.rstrip(), file=sys.stderr)
    destination = notice_dir(payload, root)
    if result.returncode == 0 and result.stdout.strip() and destination is not None:
        destination.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=destination, mode="w", encoding="utf-8", delete=False) as notice:
            notice.write(hook)
            temporary = Path(notice.name)
        temporary.rename(temporary.with_suffix(".txt"))
    return {}


def pending_notices(payload: dict, root: Path) -> dict:
    directory = notice_dir(payload, root)
    if directory is None:
        return {}
    messages = []
    for path in sorted(directory.glob("*.txt"))[:12]:
        if path.is_symlink():
            continue
        try:
            with path.open(encoding="utf-8") as source:
                marker = source.read(100)
            path.unlink()
        except FileNotFoundError:
            continue
        if marker in NOTICES:
            messages.append({"systemMessage": {"systemMessage": NOTICES[marker]}})
    return {"injectSteps": messages}


def aggregate(payload: dict, root: Path) -> dict:
    logs = within(root, Path("eval-log"))
    if payload.get("fullyIdle") is not True or not logs.is_dir():
        return dict(ALLOW_STOP)
    result = dispatch("aggregate-evals", {}, root, {
        "HARNESS_CREATOR_EVAL_LOG_DIR": str(logs),
        "HARNESS_CREATOR_PROPOSALS_DIR": str(within(root, STATE / "proposals")),
    })
    if result.stderr:
        print(result.stderr.rstrip(), file=sys.stderr)
    return dict(ALLOW_STOP)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hook", choices=("git", "observe", "notices", "aggregate"))
    selected = parser.parse_args().hook
    payload = read_payload()
    # workspace が決まらない場合や例外の場合も、Stop には必須の decision を返す。
    result: dict = dict(ALLOW_STOP) if selected == "aggregate" else {}
    try:
        if selected == "git":
            result = git_guard(payload)
        else:
            root = workspace(payload)
            if root is not None:
                handler = {"observe": observe, "notices": pending_notices, "aggregate": aggregate}[selected]
                result = handler(payload, root)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"antigravity-hooks {selected}: {exc}", file=sys.stderr)
        if selected == "git":
            result = {"decision": "deny", "reason": "コミット前検査を完了できませんでした。"}
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
