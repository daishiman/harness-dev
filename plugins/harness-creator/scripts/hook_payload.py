# /// script
# name: hook_payload
# purpose: PostToolUse hook が受け取る JSON から編集されたファイルのパスを取り出し、モデルへ返す additionalContext の JSON を組み立てる（Claude Code と Codex で共通）
# inputs:
#   - read_payload(): stdin の hook JSON（空・壊れた JSON は {} として扱う）
#   - edited_paths(payload): Claude Code の tool_input.file_path と、Codex の apply_patch の tool_input.command（patch 本文）
# outputs:
#   - edited_paths: 編集後に存在するはずのパスの list（Add File・Update File・Move to。Delete File は含めない）
#   - additional_context_json(event, text): {"hookSpecificOutput": {"hookEventName", "additionalContext"}} の JSON 文字列
# requires-python: ">=3.9"
# dependencies: []
# contexts: [C]
# network: false
# write-scope: none
# ///
"""PostToolUse hook の入出力を Claude Code と Codex で揃える小さな共通部品。

Claude Code の Edit / Write は ``tool_input.file_path`` に対象のパスを入れる。
Codex はファイル編集を ``apply_patch`` で行い、hook には ``tool_name: "apply_patch"`` と
``tool_input.command``（patch 本文）を渡す。対象のパスは patch 本文の
``*** Add File: <path>`` / ``*** Update File: <path>`` / ``*** Move to: <path>`` の行にある。
``file_path`` だけを見る hook は、Codex では何もしないまま緑に見える。

モデルに読ませたい結果は、どちらの host でも stdout の
``hookSpecificOutput.additionalContext`` で返す（stderr は exit 0 のときモデルに届かない）。
"""
from __future__ import annotations

import json
import sys
from typing import Any

# 編集後に存在するパスを示す行。Delete File は消えたパスなので含めない。
_PATCH_PATH_PREFIXES = ("*** Add File: ", "*** Update File: ", "*** Move to: ")


def read_payload(stream: Any = None) -> dict:
    """stdin の hook JSON を dict で返す。読めないときは {}（hook を止めないため）。"""
    stream = sys.stdin if stream is None else stream
    try:
        raw = stream.read()
    except (OSError, ValueError):
        return {}
    if not raw or not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def patch_paths(patch_text: str) -> list[str]:
    """apply_patch の本文から、編集後に存在するパスを出現順・重複なしで返す。"""
    found: list[str] = []
    for line in patch_text.splitlines():
        for prefix in _PATCH_PATH_PREFIXES:
            if line.startswith(prefix):
                path = line[len(prefix):].strip()
                if path and path not in found:
                    found.append(path)
                break
    return found


def edited_paths(payload: dict) -> list[str]:
    """hook JSON から、編集されたファイルのパスを返す（無ければ空 list）。"""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    file_path = tool_input.get("file_path")
    if isinstance(file_path, str) and file_path:
        return [file_path]
    command = tool_input.get("command")
    if payload.get("tool_name") == "apply_patch" and isinstance(command, str):
        return patch_paths(command)
    return []


def additional_context_json(event: str, text: str) -> str:
    """モデルの context に足す文を、Claude Code と Codex が共通に読む形で返す。"""
    return json.dumps(
        {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}},
        ensure_ascii=False,
    )
