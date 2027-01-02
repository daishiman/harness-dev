#!/usr/bin/env python3
# /// script
# name: migrate-to-brief
# purpose: 移行の分類 JSON から run-build-skill 用 brief を作る。
# inputs:
#   - argv: --audit-json PATH [--output PATH] [--owner OWNER]
# outputs:
#   - file / stdout: brief と候補名が未設定の section を含む JSON
#   - stderr: 検査エラー
# contexts: [A, B]
# network: false
# write-scope: --output で指定したファイル（省略または - は標準出力）
# dependencies: []
# requires-python: ">=3.9"
# ///
"""audit.py の出力 JSON から run-build-skill 起動用 brief を生成する。

doc/21 source-tier の語彙を audit.origin から自動派生し、
生成器が読む出典キーと、区分に対応した暫定の出力契約を渡す。接続先や完了条件の具体化はレビューで行う。
空の trigger_conditions はレビューで 2 件埋める。候補名が未設定のスキル区分は skipped に記録する。
TODO_SET_PURPOSE_BACKGROUND は元の節の本文を読み、レビューで目的と背景に置き換える。
run の disable_model_invocation は、元の節の操作を確認してレビューで true または false を選ぶ。
--owner 未指定時は TODO_SET_OWNER を埋める。未設定値は run-migrate-audit の完了チェックリストで確かめる。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

OUTPUT_BY_KIND = {
    "ref": "必要な参照情報と該当箇所を返す。",
    "run": "依頼された作業の結果と確認した条件を返す。",
    "assign": "評価の判定と根拠を返す。",
    "wrap": "接続先の処理結果と追加した確認の結果を返す。",
    "delegate": "委譲した作業の結果と引き渡しの根拠を返す。",
}

# doc/21 source-tier 語彙の唯一の真実の場所（origin → tier マッピング）
ORIGIN_TO_TIER = {
    "article": "article-text",       # 元記事 Markdown 由来
    "internal-doc": "internal",      # 内製設計書 (installers/doc/) 由来
    "external-spec": "external-spec",  # 外部公式仕様 (claude.com docs 等)
    "unknown": "internal",           # 判定不能時は保守的に internal
}


def to_brief(audit: dict, owner: str) -> dict:
    briefs, skipped = [], []
    names = set()
    for sec in audit["sections"]:
        kind = sec["classification"]
        if kind not in OUTPUT_BY_KIND:
            continue
        name = sec["suggested_skill_name"]
        if name is None:
            entry = {"heading": sec["heading"], "classification": kind,
                     "reason": "suggested_skill_name が未設定"}
            if "input_file" in sec:
                entry["input_file"] = sec["input_file"]
            skipped.append(entry)
            continue
        if name in names:
            raise ValueError(f"skill_name が重複している: {name}")
        names.add(name)
        origin = sec.get("origin", audit.get("origin", "unknown"))
        brief = {
            "skill_name": name,
            "kind": kind,
            "origin_heading": sec["heading"],
            "purpose_background": "TODO_SET_PURPOSE_BACKGROUND",
            "output_contract": OUTPUT_BY_KIND[kind],
            "trigger_conditions": [],
            "source_url_or_path": sec["input_file"] if "input_file" in sec else audit["input_file"],
            "source_tier": ORIGIN_TO_TIER.get(origin, "internal"),
            "origin": origin,
            "rationale": sec["rationale"],
            "owner": owner,
        }
        if kind == "ref":
            brief["disable_model_invocation"] = False
        briefs.append(brief)
    return {"briefs": briefs, "count": len(briefs), "skipped": skipped}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit-json", required=True)
    ap.add_argument("--output", default="-")
    ap.add_argument(
        "--owner",
        default="TODO_SET_OWNER",
        help="Skill の owner フィールド値。未指定時は TODO_SET_OWNER が入る。"
             "run-migrate-audit の完了チェックリストで未設定値を確かめる。",
    )
    args = ap.parse_args()

    audit = json.loads(Path(args.audit_json).read_text(encoding="utf-8"))
    try:
        result = to_brief(audit, owner=args.owner)
    except ValueError as exc:
        ap.exit(2, f"処理できない: {exc}\n")
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output == "-":
        print(payload)
    else:
        Path(args.output).write_text(payload, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
