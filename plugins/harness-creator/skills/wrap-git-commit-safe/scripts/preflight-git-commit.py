#!/usr/bin/env python3
# /// script
# name: preflight-git-commit
# purpose: PreToolUse:Bash で git の add/commit/push の文字列を事前判定し、秘密ファイルの add/commit と main/master への force push を止め、押し先の分からない force push は利用者に確かめる
# inputs:
#   - stdin: hook event JSON（tool_input.command）
# outputs:
#   - stderr: deny 時の JSON（decision=deny）
#   - stdout: 確認を求めるときの JSON（hookSpecificOutput.permissionDecision=ask）
#   - exit: 0=通す（ask を含む） / 2=拒否
# requires-python: ">=3.9"
# dependencies: []
# contexts: [C, E]
# network: false
# write-scope: none
# ///
# 発火: PreToolUse:Bash hook (Claude Code / Codex)
# 副作用境界: stderr に拒否理由、stdout に確認の要求を出すのみ。git 実行はしない。
# 想定 input: {"tool_input": {"command": "git commit -m ..."}} 形式 JSON。
# exit code: 0=通す, 2=明示拒否(.env・credentials の add/commit と、main/master を名指しした force push)。
# 押し先の branch を書かない force push（`git push -f`、`git push --force origin HEAD` など）は、
# main/master かどうかをこの文字列から決められず、取り消せないので、permissionDecision=ask で利用者に確かめる。
# --no-verify・--amend・add -A などには何も出さない。手元で取り消せる操作で、モデルはこれらのフラグの
# 意味を知っている（harness-calibration-canon の HC-10）。
"""git commit 前の preflight。.env・credentials の混入と main/master への force push を止める."""
from __future__ import annotations

import json
import re
import sys

# グローバル引数は値を取るオプションとフラグを分けて読む。
_ARGUMENT = r"""(?:"(?:\\.|[^"\\])*"|'[^']*'|[^\s;&|'"<>])+"""
_GLOBAL_OPTIONS = (
    rf"(?:-[Cc][ \t]+{_ARGUMENT}"
    rf"|--(?:git-dir|work-tree|namespace|config-env)(?:=|[ \t]+){_ARGUMENT}"
    r"|-P|-p|--(?:bare|no-pager|paginate|no-replace-objects|no-optional-locks"
    r"|literal-pathspecs|glob-pathspecs|noglob-pathspecs|icase-pathspecs))"
)
GIT_SUB = rf"\bgit(?:[ \t]+{_GLOBAL_OPTIONS})*[ \t]+"
GIT_ANY = re.compile(GIT_SUB + r"(?:commit|add|stage|push)\b")
SEGMENT_SPLIT = re.compile(r"&&|\|\||[;|\n]")
PUSH = re.compile(GIT_SUB + r"push\b(?P<rest>.*)")
# main / master を指す refspec（`main` / `+main` / `HEAD:main` / `x:refs/heads/master`）。
PROTECTED_REF = re.compile(r"^\+?(?:[^:\s]*:)?(?:refs/heads/)?(?:main|master)$")

# 明示拒否対象 (exit 2): 秘密ファイルの直接 add/commit。
# 1 つの git 呼び出しの中だけを見る（改行も区切りに含める）。区切らないと heredoc や
# 文書の本文で離れた行にある `git commit` と `.env` を 1 つのコマンドと読み違える。
DENY_PATTERNS = [
    re.compile(GIT_SUB + r"(?:add|stage|commit)\b[^&;|\n]*\.env(\b|$)"),
    re.compile(GIT_SUB + r"(?:add|stage|commit)\b[^&;|\n]*credentials\.json"),
]


def _read_stdin_json() -> dict:
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return {}
        return json.loads(raw)
    except Exception:
        return {}


def force_push_to_protected(command: str) -> bool:
    """main / master を名指しした force push（--force / -f / --force-with-lease / +refspec）か。"""
    for segment in SEGMENT_SPLIT.split(command):
        m = PUSH.search(segment)
        if not m:
            continue
        force = protected = False
        for raw in m.group("rest").split():
            token = raw.strip("'\"")
            if token.startswith("--force"):
                force = True
            elif token.startswith("-") and not token.startswith("--") and "f" in token[1:]:
                force = True
            elif PROTECTED_REF.match(token):
                protected = True
                force = force or token.startswith("+")
        if force and protected:
            return True
    return False


# 値を次の語に取る push のオプション。値を refspec と読み違えないように飛ばす。
_PUSH_VALUE_OPTIONS = frozenset({"-o", "--push-option", "--repo", "--receive-pack", "--exec"})


def force_push_target_unknown(command: str) -> bool:
    """押し先の branch を書かない force push か（`--all`・`--mirror` と、refspec が HEAD だけのものを含む）。"""
    for segment in SEGMENT_SPLIT.split(command):
        m = PUSH.search(segment)
        if not m:
            continue
        tokens = [raw.strip("'\"") for raw in m.group("rest").split()]
        force = whole = False
        positionals: list[str] = []
        skip = False
        for token in tokens:
            if skip:
                skip = False
            elif token in _PUSH_VALUE_OPTIONS:
                skip = True
            elif token.startswith("--force") or token == "--mirror":
                force = True
                whole = whole or token == "--mirror"
            elif token == "--all":
                whole = True
            elif token.startswith("-") and not token.startswith("--") and "f" in token[1:]:
                force = True
            elif not token.startswith("-"):
                positionals.append(token)
        refspecs = positionals[1:]
        force = force or any(ref.startswith("+") for ref in refspecs)
        named = [ref for ref in refspecs if ref.lstrip("+").split(":")[-1] not in ("", "HEAD", "@")]
        if force and (whole or not named):
            return True
    return False


def _ask(reason: str) -> int:
    sys.stdout.write(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": reason,
                }
            },
            ensure_ascii=False,
        )
    )
    return 0


def _deny(reason: str, pattern: str) -> int:
    sys.stderr.write(
        json.dumps(
            {
                "hook": "preflight-git-commit",
                "decision": "deny",
                "reason": reason,
                "pattern": pattern,
            },
            ensure_ascii=False,
        )
    )
    return 2


def main() -> int:
    try:
        payload = _read_stdin_json()
        tool_input = payload.get("tool_input") or {}
        # 行末の `\` で続けた 1 つのコマンドは 1 行として読む。
        command = (tool_input.get("command") or "").replace("\\\n", " ")
        if not GIT_ANY.search(command):
            return 0

        # 明示拒否
        for pat in DENY_PATTERNS:
            if pat.search(command):
                return _deny(".env / credentials を直接 commit/add しようとしています", pat.pattern)
        if force_push_to_protected(command):
            return _deny("main / master への force push は履歴を壊します", "force push to main/master")
        if force_push_target_unknown(command):
            return _ask("押し先の branch を書いていない force push です。main / master を上書きしないか確かめてください")

    except Exception:
        # silent: Claude を止めない
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
