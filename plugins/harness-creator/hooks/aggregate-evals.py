#!/usr/bin/env python3
# /// script
# name: aggregate-evals
# purpose: hook capability "aggregate-evals" の公開 entry point。実処理は skill 所有 script へ委譲する。
# inputs:
#   - stdin: SessionEnd の hook event JSON
#   - argv: hook runner が渡す引数
# outputs:
#   - 委譲先 script の stdout/stderr/exit code をそのまま返す
# contexts: [D]
# network: false
# write-scope: 委譲先が解決する評価提案の保存先と OS 一時ディレクトリのロック
# dependencies: [../skills/run-skill-rubric-governance/scripts/aggregate-evals.py]
# ///
"""ホストのプロジェクトを解決し、集計を所管するスキルへ委譲する。"""
import json
import os
import pathlib
import sys

TARGET = pathlib.Path(__file__).resolve().parent.parent / "skills/run-skill-rubric-governance/scripts/aggregate-evals.py"

if not TARGET.is_file():
    # 委譲先が無い状態で黙って成功すると、hook が働いていないのに緑に見える。
    print(f"aggregate-evals: delegate target missing: {TARGET}", file=sys.stderr)
    raise SystemExit(1)

# Codex の plugin hook は CLAUDE_PROJECT_DIR を渡さないので、イベントの cwd を使う。
# 指定済みのプロジェクトと手動の一覧表示はそのまま渡す。
if len(sys.argv) == 1 and not os.environ.get("CLAUDE_PROJECT_DIR"):
    try:
        event = json.load(sys.stdin)
    except (OSError, ValueError):
        event = None
    if isinstance(event, dict) and event.get("hook_event_name") == "SessionEnd":
        cwd = event.get("cwd")
        if isinstance(cwd, str) and pathlib.Path(cwd).is_absolute():
            os.environ["CLAUDE_PROJECT_DIR"] = cwd

os.execv(sys.executable, [sys.executable, str(TARGET), *sys.argv[1:]])
