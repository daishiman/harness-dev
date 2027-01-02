#!/usr/bin/env python3
"""抽出済みの決定事項・宿題 JSON を Markdown の表に整形する。

使い方: render-minutes-table.py --input items.json [--out summary.md]
exit: 0=成功 / 1=入力不正・書き込み失敗 / 2=出力先が既に存在 (上書きしない)
"""
import argparse
import json
import re
import sys
from pathlib import Path

UNSET = "未定"
# 根拠は L12 / L20-21。離れた行は L3, L5 のようにカンマで並べる。
LINES_RX = re.compile(r"L\d+(-\d+)?(\s*,\s*L\d+(-\d+)?)*", re.ASCII)


def cell(value) -> str:
    text = str(value).strip() if value is not None else ""
    return text.replace("|", "\\|").replace("\n", " ")


def required(item: dict, key: str, where: str) -> str:
    value = cell(item.get(key))
    if not value:
        raise ValueError(f"{where}.{key} が空")
    return value


def evidence(item: dict, where: str) -> str:
    value = required(item, "lines", where)
    if not LINES_RX.fullmatch(value):
        raise ValueError(f"{where}.lines が行番号の形 (L12 / L20-21 / L3, L5) でない: {value}")
    return value


def render(data: dict) -> str:
    decisions = data.get("decisions", [])
    actions = data.get("actions", [])
    if not isinstance(decisions, list) or not isinstance(actions, list):
        raise ValueError("decisions と actions は配列であること")

    out = [f"# 会議メモまとめ: {cell(data.get('source', ''))}", "", "## 決定事項", ""]
    if decisions:
        out += ["| # | 決定事項 | 根拠 |", "|---|---|---|"]
        for i, d in enumerate(decisions, 1):
            where = f"decisions[{i - 1}]"
            out.append(f"| {i} | {required(d, 'text', where)} | {evidence(d, where)} |")
    else:
        out.append("(なし)")

    out += ["", "## 宿題", ""]
    pending = []
    if actions:
        out += ["| # | 内容 | 担当者 | 期限 | 根拠 |", "|---|---|---|---|---|"]
        for i, a in enumerate(actions, 1):
            where = f"actions[{i - 1}]"
            text, lines = required(a, "text", where), evidence(a, where)
            owner = cell(a.get("owner")) or UNSET
            due = cell(a.get("due")) or UNSET
            missing = [n for n, v in (("担当者", owner), ("期限", due)) if v == UNSET]
            if missing:
                pending.append(f"- 宿題 #{i}「{text}」: {'・'.join(missing)}が未定")
            out.append(f"| {i} | {text} | {owner} | {due} | {lines} |")
    else:
        out.append("(なし)")

    out += ["", "## 要確認", ""] + (pending or ["(なし)"])
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out")
    args = ap.parse_args()
    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        md = render(data)
    except (OSError, ValueError, AttributeError, KeyError) as e:
        print(f"入力エラー: {e}", file=sys.stderr)
        return 1
    if args.out:
        try:
            with open(args.out, "x", encoding="utf-8") as stream:
                stream.write(md)
        except FileExistsError:
            print(f"出力先が既に存在するため上書きしません: {args.out}", file=sys.stderr)
            return 2
        except OSError as e:
            print(f"書き込みエラー: {e}", file=sys.stderr)
            return 1
    sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
