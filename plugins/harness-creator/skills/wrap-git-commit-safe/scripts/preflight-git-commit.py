#!/usr/bin/env python3
# /// script
# name: preflight-git-commit
# purpose: PreToolUse:Bash で git の add/commit/push の文字列を事前判定し、秘密ファイルの add/commit と main/master への force push を止め、他の危険なフラグに警告する
# inputs:
#   - stdin: hook event JSON（tool_input.command）
# outputs:
#   - stdout: warn 時の JSON（decision=warn）
#   - stderr: deny 時の JSON（decision=deny）
#   - exit: 0=通す（warn を含む） / 2=拒否
# requires-python: ">=3.9"
# dependencies: []
# contexts: [C, E]
# network: false
# write-scope: none
# ///
# 発火: PreToolUse:Bash hook (Claude Code / Codex)
# 副作用境界: stdout に警告 / stderr に拒否理由を出すのみ。git 実行はしない。
# 想定 input: {"tool_input": {"command": "git commit -m ..."}} 形式 JSON。
# exit code: 0=非ブロック(warn), 2=明示拒否(.env・credentials の add/commit と、main/master を名指しした force push)。
"""git commit 前の preflight。--no-verify / --amend / .env 混入 / force push 等を検出する."""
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

# 警告対象 (exit 0 + stdout): 慣習的に避けるべきフラグ
WARN_PATTERNS = [
    (re.compile(r"--no-verify\b"), "--no-verify はフック skip。ユーザ明示指示時のみ許容"),
    (re.compile(r"--amend\b"), "--amend は履歴改変。新規コミット推奨"),
    (re.compile(r"--no-gpg-sign\b"), "--no-gpg-sign は署名 bypass"),
    (re.compile(GIT_SUB + r"(?:add|stage)\s+(?:-A|--all|\.)(?=\s|$)"), "git add -A/. は秘密混入リスク"),
    # `--force` / `--force-with-lease` / `-f` と、refspec の先頭の `+`（その ref だけの force push）。
    (re.compile(GIT_SUB + r"push\b[^&;|\n]*\s['\"]?(?:--force|-[a-zA-Z]*f\b|\+\S)"),
     "force push は履歴破壊。push 先 branch を書かないと main/master かを判定できない"),
]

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

        warnings = []
        for pat, msg in WARN_PATTERNS:
            if pat.search(command):
                warnings.append({"pattern": pat.pattern, "message": msg})
        if warnings:
            sys.stdout.write(
                json.dumps(
                    {
                        "hook": "preflight-git-commit",
                        "decision": "warn",
                        "warnings": warnings,
                    },
                    ensure_ascii=False,
                )
            )
    except Exception:
        # silent: Claude を止めない
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
