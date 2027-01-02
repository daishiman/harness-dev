#!/usr/bin/env python3
# /// script
# name: wrap-git-commit-safe
# purpose: hook capability "wrap-git-commit-safe" の公開 entry point。実処理は skill 所有 script へ委譲する。
# inputs:
#   - stdin: Claude Code hook event JSON
#   - argv: hook runner が渡す引数
# outputs:
#   - 委譲先 script の stdout/stderr/exit code をそのまま返す
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: [../skills/wrap-git-commit-safe/scripts/preflight-git-commit.py]
# ///
"""Public hook entry point that delegates to its owning skill script.

The implementation stays with the skill that owns the rule, while the plugin
exposes exactly one file per declared hook capability.  Delegation uses execv so
the hook event JSON on stdin and the process exit code pass through untouched.
"""
import os
import pathlib
import sys

TARGET = pathlib.Path(__file__).resolve().parent.parent / "skills/wrap-git-commit-safe/scripts/preflight-git-commit.py"

if not TARGET.is_file():
    # Claude Code の PreToolUse では exit 2 がコマンドを止める。
    print(f"wrap-git-commit-safe: delegate target missing: {TARGET}", file=sys.stderr)
    raise SystemExit(2)

try:
    os.execv(sys.executable, [sys.executable, str(TARGET), *sys.argv[1:]])
except OSError as exc:
    print(f"wrap-git-commit-safe: cannot start delegate: {exc}", file=sys.stderr)
    raise SystemExit(2)
