#!/usr/bin/env python3
# /// script
# name: finalize
# purpose: run-contract-finalize のエントリ。共有lib(engine)を --phase finalize に固定して呼び、draft/approved 行の PDF生成+Slack再共有+台帳completed化を行う。
# inputs:
#   - argv: --type --row --config --dry-run (engineへ委譲)
# outputs:
#   - PDF生成 + Slack再共有 + 台帳completed化(poll の承認検知は行わない)
# contexts: [C, E]
# network: true
# write-scope: google-drive,google-sheets,slack
# dependencies: []
# requires-python: ">=3.11"
# ///
"""run-contract-finalize(承認+確定責務)のエントリ。

finalize(PDF生成・共有)だけを実行する。poll(承認検知)は回さない。共有ライブラリ lib を呼ぶ。
利用者が会話で確定を明示的に指示したときに 1 回実行する(pull型)。
cron などの自動実行では回さない(draft 行も確定するため、利用者が見ていない下書きまで確定する)。
"""

import os
import sys

LIB = os.path.join(os.path.dirname(__file__), "..", "..", "..", "lib")
sys.path.insert(0, os.path.abspath(LIB))

import engine  # noqa: E402


def _strip_phase(argv):
    out, skip = [], False
    for x in argv:
        if skip:
            skip = False
            continue
        if x == "--phase":
            skip = True
            continue
        if x.startswith("--phase="):
            continue
        out.append(x)
    return out


def main():
    # 既定(pull型): 明示指示が発火条件。finalize で draft 行を直接 PDF 化→completed。
    # Slack承認は必須ゲートではないため poll は回さない。
    # 任意で二者承認したい場合のみ `python3 lib/engine.py --phase poll` を別途実行する。
    base_argv = _strip_phase(sys.argv[1:])
    sys.argv = ["finalize", "--phase", "finalize"] + base_argv
    return engine.main()


if __name__ == "__main__":
    sys.exit(main())
