#!/usr/bin/env python3
# /// script
# name: recount-palette-orphans
# purpose: C02 (assign-blueprint-fidelity-evaluator) の common-mode 破り検査。C11 (doc-emit.py
#          --check-screens) が構造化キーアクセスで判定する「観測色の palette 孤児 0」不変量を、
#          C11 実装を import せず blueprint.json の描画属性を独立した color-key
#          走査で数え直す独立経路で再計数する。両者が同一バグを持つ common-mode 誤りを排除するため、
#          走査アルゴリズムを意図的に C11 と別実装にする (同一ロジックの共有を禁止)。
# inputs:
#   - argv: --blueprint BLUEPRINT_JSON
# outputs:
#   - stdout: {observed_count, palette_count, orphan_count, orphans[]} (JSON)
#   - stderr: orphan 詳細 (orphan_count != 0 のとき)
#   - exit: 0=孤児0 / 1=孤児検出 / 2=usage
# contexts: [E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""観測色 palette 孤児の非共有再計数 (common-mode 破り・stdlib 完結・network なし)。

C11 (doc-emit._observed_colors) は paint/typography の固定キー集合を構造的に読む。本 script は
同じ不変量 (screens 上で観測された色 ⊆ design_tokens.palette) を、レイアウト階層を独立に走査し、
paint/typography の色プロパティから集める別アルゴリズムで
再計数する。同一の色正規化仕様 (hex3/4/6/8・rgb/rgba → hex8) を独立実装し、両経路の結果を C02 が
照合する。C11 が exit0 でも本 script が孤児を検出したら C11 の走査漏れ=common-mode 誤りとして FAIL。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# 色として扱わないキーワード (キー名に color を含んでも値がこれらは観測色でない)。
_SKIP_COLOR_VALUES = {
    "", "transparent", "none", "currentcolor", "inherit", "initial", "unset", "auto",
}
_COLOR_KEY_RE = re.compile(r"(?:^|_)color$")
_SKIP_STATUS = {"not_observed", "blocked"}


def _norm_hex(token: str) -> str | None:
    """#rgb / #rgba / #rrggbb / #rrggbbaa を hex8 へ (C11 と別実装・同一仕様)。"""
    m = re.fullmatch(r"#([0-9a-fA-F]{3,8})", token.strip())
    if not m:
        return None
    h = m.group(1).lower()
    if len(h) == 3:
        h = "".join(c * 2 for c in h) + "ff"
    elif len(h) == 4:
        h = "".join(c * 2 for c in h)
    elif len(h) == 6:
        h = h + "ff"
    elif len(h) == 8:
        pass
    else:
        return None
    return "#" + h


def _norm_rgb(token: str) -> str | None:
    """rgb()/rgba() を hex8 へ (C11 と別実装・同一仕様)。"""
    m = re.fullmatch(r"rgba?\(([^)]+)\)", token.strip(), re.IGNORECASE)
    if not m:
        return None
    parts = [p.strip() for p in m.group(1).replace("/", ",").split(",") if p.strip()]
    if len(parts) < 3:
        return None
    try:
        r, g, b = (int(round(float(p.rstrip("%")))) for p in parts[:3])
        if len(parts) > 3:
            a = parts[3]
            av = float(a.rstrip("%"))
            av = av / 100 if "%" in a else av
        else:
            av = 1.0
        alpha = max(0, min(255, int(round(av * 255))))
    except (TypeError, ValueError, OverflowError):
        return None
    return "#{:02x}{:02x}{:02x}{:02x}".format(r & 255, g & 255, b & 255, alpha)


def _canon(value) -> str | None:
    """1 個の色候補を canonical token へ (未観測/非色は None)。"""
    if isinstance(value, dict):
        if value.get("observation_status") in _SKIP_STATUS:
            return None
        for key in ("canonical_hex8", "exact", "value", "color", "hex"):
            tok = _canon(value.get(key))
            if tok:
                return tok
        return None
    if not isinstance(value, str):
        return None
    s = value.strip().lower()
    if s in _SKIP_COLOR_VALUES:
        return None
    return _norm_hex(s) or _norm_rgb(s) or (s if s else None)


def collect_observed(screens) -> set[str]:
    """描画属性の色値だけを C11 と独立に集める。"""
    observed: set[str] = set()

    for screen in screens or []:
        if not isinstance(screen, dict) or screen.get("observation_status") in _SKIP_STATUS:
            continue
        tree = screen.get("visual_formation_tree")
        nodes = [screen.get("layout") if tree is None else tree]
        while nodes:
            node = nodes.pop()
            if isinstance(node, list):
                nodes.extend(node)
            if not isinstance(node, dict) or node.get("observation_status") in _SKIP_STATUS:
                continue
            nodes.extend(node.get("children") or [])
            properties = [node.get("paint"), node.get("typography")]
            pseudo = node.get("pseudo_elements")
            if isinstance(pseudo, dict):
                properties.extend(pseudo.values())
            while properties:
                group = properties.pop()
                if isinstance(group, list):
                    properties.extend(group)
                if not isinstance(group, dict) or group.get("observation_status") in _SKIP_STATUS:
                    continue
                for key, value in group.items():
                    if key in {"paint", "typography", "border_width_style_color", "box_shadow", "text_shadow"}:
                        properties.append(value)
                    elif _COLOR_KEY_RE.search(key):
                        color = _canon(value)
                        if color is not None:
                            observed.add(color)
    return observed


def collect_palette(design_tokens) -> set[str]:
    """design_tokens.palette と theme_variants から palette token を集める。"""
    tokens: set[str] = set()
    dt = design_tokens or {}

    def add_entries(entries):
        for entry in entries or []:
            if isinstance(entry, dict):
                tok = _canon(entry.get("canonical_hex8")) or _canon(entry.get("value"))
            else:
                tok = _canon(entry)
            if tok:
                tokens.add(tok)

    add_entries(dt.get("palette"))
    for tv in dt.get("theme_variants") or []:
        if isinstance(tv, dict):
            add_entries(tv.get("palette") or tv.get("colors"))
    return tokens


def recount(blueprint: dict) -> dict:
    screens = blueprint.get("screens") if isinstance(blueprint, dict) else None
    design_tokens = blueprint.get("design_tokens") if isinstance(blueprint, dict) else None
    observed = collect_observed(screens)
    palette = collect_palette(design_tokens)
    orphans = sorted(observed - palette)
    return {
        "observed_count": len(observed),
        "palette_count": len(palette),
        "orphan_count": len(orphans),
        "orphans": orphans,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="観測色 palette 孤児を C11 と独立経路で再計数する common-mode 破り検査",
        add_help=True,
    )
    ap.add_argument("--blueprint", required=True, help="C01 draft の blueprint.json")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return 2

    path = Path(args.blueprint)
    try:
        blueprint = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.stderr.write(f"blueprint が存在しない: {path}\n")
        return 2
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"blueprint を読めない: {path}: {exc}\n")
        return 2
    if not isinstance(blueprint, dict):
        sys.stderr.write("blueprint のルートが object でない\n")
        return 2

    result = recount(blueprint)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
    if result["orphan_count"]:
        sys.stderr.write(
            "観測色が palette に不在 (非共有再計数で孤児検出): "
            + ", ".join(result["orphans"][:20])
            + (" ..." if result["orphan_count"] > 20 else "")
            + "\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
