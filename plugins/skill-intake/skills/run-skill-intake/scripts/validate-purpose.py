#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: validate-purpose
# purpose: P5 から引き渡す purpose.json と技法の記録を検査する
# inputs: purpose.json のパスと任意の --excavated または --skipped
# outputs: 検査の終了コードと不合格時の診断
# contexts: [C, E]
# network: false
# write-scope: なし
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""P5 の引き渡し前に purpose.json を検査する。"""

import argparse
import json
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT.parents[1] / "scripts"))
import _jsonschema_compat as jsonschema


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("purpose", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--excavated", action="store_true", help="深掘りを実行した経路では SKIP の印を拒む")
    mode.add_argument("--skipped", action="store_true", help="深掘りを省いた経路では SKIP の印を求める")
    args = parser.parse_args()

    try:
        purpose = json.loads(args.purpose.read_text(encoding="utf-8"))
        jsonschema.validate_file(purpose, SKILL_ROOT / "schemas/phase5-purpose.schema.json")
        techniques = purpose["techniques_used"]
        if args.excavated and techniques[0].startswith("skip:"):
            raise ValueError("深掘りを実行した場合は techniques_used に使った技法を記録してください")
        if args.skipped and techniques != ["skip:needs_excavation=false"]:
            raise ValueError("深掘りを省いた場合は techniques_used に SKIP の印を記録してください")
    except jsonschema.SchemaError as exc:
        print(f"P5: 同梱スキーマの不備: {exc}", file=sys.stderr)
        return 2
    except RecursionError:
        print(f"P5 {args.purpose}: 入力が検査できる入れ子の深さを超えています", file=sys.stderr)
        return 1
    except (OSError, ValueError, jsonschema.ValidationError) as exc:
        print(f"P5 {args.purpose}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
