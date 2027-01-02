#!/usr/bin/env python3
# /// script
# name: antigravity-hook-bridge
# purpose: Antigravity の hook payload を Claude Code の hook 入力へ写し、plugin の hook script をそのまま走らせて、結果を Antigravity の形で返す。
# inputs:
#   - argv: <PreToolUse|PostToolUse|SessionStart|Stop|UserPromptSubmit> <plugin root からの hook の相対パス> [引数...] / notices
#   - stdin: Antigravity の hook payload
# outputs:
#   - stdout: Antigravity 形式の JSON を 1 つ
# contexts: [C, E]
# network: false
# write-scope: PLUGIN_DATA (無ければ一時ディレクトリ) の notices/ 配下
# dependencies: []
# requires-python: ">=3.10"
# ///
"""Claude Code 向けに書いた plugin の hook を、Antigravity からそのまま呼ぶ橋渡し。

build-antigravity-plugin.py が、hooks.json からこの script を呼ぶ plugin の配布物の
scripts/ に同梱する。hook の判定は各 plugin の hook script が持ち、ここは入出力の形を変えるだけ。

- 引数の {project} は作業中のワークスペースの根に置き換える。
- hook には CLAUDE_PLUGIN_ROOT・PLUGIN_ROOT (配布物の根)・CLAUDE_PROJECT_DIR を渡し、cwd はワークスペースにする。
- PreToolUse: exit 2 か permissionDecision=deny / decision=block なら deny、ask なら ask。
  ほかの exit は Claude Code と同じく止めずに知らせる。橋渡し自体が失敗したときは deny にする
  (守りの hook を黙って外さない)。
- PostToolUse: hook が返した注意 (exit 2 の stderr・additionalContext・systemMessage) を会話ごとに預け、
  次の PreInvocation で notices が injectSteps として渡す。
- UserPromptSubmit: Antigravity に同じ event は無いので、PreInvocation の invocationNum が 0 のとき
  (利用者の入力を受けた最初の呼び出し) だけ、lastUserInput を prompt として渡す。
- Stop: hook が exit 2 か decision=block を返し、まだ続行中でなければ continue を返す。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CONVERSATION_ID = re.compile(r"[A-Za-z0-9_-]{1,100}\Z")
EVENTS = {"PreToolUse", "PostToolUse", "SessionStart", "Stop", "UserPromptSubmit"}
TIMEOUT = 60
# Antigravity の道具を Claude Code の道具へ写す。Claude の WebFetch・Skill・NotebookEdit には対応が無い。
TOOLS = {"run_command": "Bash", "write_file": "Write", "edit_file": "Edit", "read_file": "Read",
         "invoke_subagent": "Task"}


def workspace(payload: dict) -> Path | None:
    """cwd を含むワークスペースのうち、いちばん深いものを作業の根にする。"""
    cwd = payload.get("cwd")
    roots = payload.get("workspacePaths")
    if not isinstance(cwd, str) or not Path(cwd).is_absolute():
        return None
    directory = Path(cwd).resolve()
    candidates = [Path(root).resolve() for root in roots if isinstance(root, str) and Path(root).is_absolute()] \
        if isinstance(roots, list) else []
    found = max((root for root in candidates if root.is_dir() and directory.is_relative_to(root)),
                key=lambda root: len(root.parts), default=None)
    return found or directory


def tool_inputs(payload: dict, project: Path) -> tuple[str, list[dict]] | None:
    """Antigravity の toolCall を Claude の (tool_name, tool_input の並び) へ写す。写せなければ None。"""
    call = payload.get("toolCall")
    if not isinstance(call, dict) or not isinstance(call.get("args"), dict):
        return None
    name, args = call.get("name"), call["args"]
    tool = TOOLS.get(name)
    if tool is None:
        return None
    if tool == "Bash":
        command = args.get("CommandLine")
        return (tool, [{"command": command}]) if isinstance(command, str) else None
    if tool == "Task":
        items = args.get("Subagents")
        if not isinstance(items, list) or not items:
            return None
        return tool, [{"subagent_type": str(item.get("TypeName") or item.get("Role") or ""),
                       "prompt": str(item.get("Prompt") or ""), "description": str(item.get("Role") or "")}
                      for item in items if isinstance(item, dict)]
    path = args.get("Path")
    if not isinstance(path, str) or not path:
        return None
    file_path = str(path if Path(path).is_absolute() else Path(payload.get("cwd") or project) / path)
    if tool == "Write":
        return tool, [{"file_path": file_path, "content": str(args.get("Content") or "")}]
    if tool == "Edit":
        return tool, [{"file_path": file_path, "old_string": str(args.get("Target") or ""),
                       "new_string": str(args.get("Replacement") or "")}]
    return tool, [{"file_path": file_path}]


def run_hook(hook: list[str], data: dict, project: Path) -> subprocess.CompletedProcess:
    script = (ROOT / hook[0]).resolve()
    if not script.is_relative_to(ROOT) or not script.is_file():
        raise ValueError(f"hook が配布物の中にありません: {hook[0]}")
    arguments = [part.replace("{project}", str(project)) for part in hook[1:]]
    launcher = [sys.executable, "-I", "-B"] if script.suffix == ".py" else ["bash"]
    environment = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(ROOT), "PLUGIN_ROOT": str(ROOT),
                   "CLAUDE_PROJECT_DIR": str(project), "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([*launcher, str(script), *arguments], input=json.dumps(data, ensure_ascii=False),
                          encoding="utf-8", capture_output=True, cwd=project, env=environment,
                          timeout=TIMEOUT, check=False)


def parsed(stdout: str) -> dict:
    try:
        value = json.loads(stdout) if stdout.strip() else {}
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def message(result: subprocess.CompletedProcess) -> str:
    output = parsed(result.stdout)
    specific = output.get("hookSpecificOutput") if isinstance(output.get("hookSpecificOutput"), dict) else {}
    parts = [result.stderr.strip() if result.returncode == 2 else "",
             str(specific.get("additionalContext") or ""), str(output.get("systemMessage") or ""),
             str(output.get("reason") or "") if output.get("decision") == "block" else ""]
    if not output and result.returncode == 0 and result.stdout.strip():
        parts.append(result.stdout.strip())
    return "\n".join(part for part in parts if part)


def notice_dir(payload: dict) -> Path | None:
    identity = payload.get("conversationId")
    if not isinstance(identity, str) or not CONVERSATION_ID.fullmatch(identity):
        return None
    base = Path(os.environ.get("PLUGIN_DATA") or Path(tempfile.gettempdir()) / "antigravity-hook-notices" / ROOT.name)
    return base / "notices" / identity


def keep_notice(payload: dict, text: str) -> None:
    directory = notice_dir(payload)
    if directory is None or not text:
        return
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=directory, mode="w", encoding="utf-8", delete=False, suffix=".tmp") as note:
        note.write(text[:4000])
    Path(note.name).rename(Path(note.name).with_suffix(".txt"))


def notices(payload: dict) -> dict:
    directory = notice_dir(payload)
    steps = []
    if directory is not None and directory.is_dir():
        for path in sorted(directory.glob("*.txt"))[:12]:
            if path.is_symlink():
                continue
            try:
                text = path.read_text(encoding="utf-8")
                path.unlink()
            except FileNotFoundError:
                continue
            steps.append({"systemMessage": {"systemMessage": f"[{ROOT.name}] {text}"}})
    return {"injectSteps": steps}


def pre_tool(payload: dict, hook: list[str], project: Path) -> dict:
    mapped = tool_inputs(payload, project)
    if mapped is None:
        return {"decision": "allow"}
    tool, inputs = mapped
    asked = []
    for tool_input in inputs:
        result = run_hook(hook, base(payload, "PreToolUse", project, tool, tool_input), project)
        output = parsed(result.stdout)
        specific = output.get("hookSpecificOutput") if isinstance(output.get("hookSpecificOutput"), dict) else {}
        decision = specific.get("permissionDecision")
        reason = str(specific.get("permissionDecisionReason") or output.get("reason") or result.stderr.strip())
        if result.returncode == 2 or decision == "deny" or output.get("decision") == "block":
            return {"decision": "deny", "reason": reason or f"{hook[0]} が止めました。"}
        if result.returncode != 0:
            # Claude Code と同じく、exit 2 以外の失敗は止めずに知らせる (止めたい hook は exit 2 を返す)。
            keep_notice(payload, f"{hook[0]} が exit {result.returncode} で終わりました: {result.stderr.strip()[:500]}")
        if decision == "ask":
            asked.append(reason or f"{hook[0]} が確認を求めています。")
    return {"decision": "ask", "reason": " / ".join(asked)} if asked else {"decision": "allow"}


def base(payload: dict, event: str, project: Path, tool: str | None = None, tool_input: dict | None = None) -> dict:
    data = {"hook_event_name": event, "session_id": payload.get("conversationId"), "cwd": str(project)}
    if tool is not None:
        call = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else {}
        data.update(tool_name=tool, tool_input=tool_input or {}, tool_use_id=call.get("id"))
        if event == "PostToolUse":
            data["tool_response"] = {"error": payload["error"]} if payload.get("error") else {}
    return data


def post_tool(payload: dict, hook: list[str], project: Path) -> dict:
    mapped = tool_inputs(payload, project)
    if mapped is None:
        return {}
    tool, inputs = mapped
    for tool_input in inputs:
        result = run_hook(hook, base(payload, "PostToolUse", project, tool, tool_input), project)
        keep_notice(payload, message(result))
    return {}


def context(payload: dict, hook: list[str], project: Path, event: str) -> dict:
    data = base(payload, event, project)
    if event == "UserPromptSubmit":
        prompt = payload.get("lastUserInput")
        if payload.get("invocationNum") != 0 or not isinstance(prompt, str) or not prompt.strip():
            return {}
        data["prompt"] = prompt
    else:
        data["source"] = "startup"
    text = message(run_hook(hook, data, project))
    return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]} if text else {}


def stop(payload: dict, hook: list[str], project: Path) -> dict:
    data = {**base(payload, "Stop", project), "stop_hook_active": bool(payload.get("continuationActive"))}
    result = run_hook(hook, data, project)
    output = parsed(result.stdout)
    if (result.returncode == 2 or output.get("decision") == "block") and not payload.get("continuationActive"):
        return {"decision": "continue", "reason": message(result) or f"{hook[0]} が続行を求めています。"}
    return {"decision": "stop"}


def main(argv: list[str]) -> int:
    event = argv[0] if argv else ""
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        payload = {}
    payload = payload if isinstance(payload, dict) else {}
    # 失敗したときの既定: PreToolUse は止め、Stop は止まるのを許し、ほかは何も足さない。
    fallback = {"PreToolUse": {"decision": "deny", "reason": "hook の橋渡しを完了できませんでした。"},
                "Stop": {"decision": "stop"}}.get(event, {})
    result = fallback
    try:
        if event == "notices":
            result = notices(payload)
        elif event in EVENTS and len(argv) >= 2:
            project = workspace(payload)
            if project is None:
                raise ValueError("ワークスペースを決められません。")
            handler = {"PreToolUse": pre_tool, "PostToolUse": post_tool, "Stop": stop}.get(event)
            result = handler(payload, argv[1:], project) if handler else context(payload, argv[1:], project, event)
        else:
            raise ValueError(f"使い方: {Path(__file__).name} <{'|'.join(sorted(EVENTS))}> <hook> [引数...] | notices")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"{Path(__file__).name} {event}: {exc}", file=sys.stderr)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
