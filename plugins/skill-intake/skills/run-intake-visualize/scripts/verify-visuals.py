#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: verify-visuals
# purpose: 各セクションの図解数と出力先の PNG を検査する
# inputs: visuals.json と図解の出力ディレクトリ
# outputs: 検査結果と終了コード
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""visuals.json (output.schema.json 準拠) の網羅性/整合性を検証。

schema 形状: {"catalog_version": str, "sections": {"§N": [{figure_id,type,png_path,caption?}]}}
- 全 §0-§11 に 1-3 図が配置されているか (網羅性)
- すべてのエントリの png_path が out_dir に実在するか (整合性)
usage: verify-visuals.py <visuals.json> <out_dir>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
from prepare_notion_assets import read_visual_png

REQUIRED_SECTIONS = [f"§{i}" for i in range(12)]  # §0-§11

if len(sys.argv) != 3:
    print(__doc__.strip(), file=sys.stderr)
    sys.exit(2)

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
out_dir = Path(sys.argv[2])
sections = data.get("sections", {})

if not isinstance(sections, dict) or not sections:
    print("FAIL no sections", file=sys.stderr)
    sys.exit(1)

errors = []

# 網羅性: 全 12 セクションに 1-3 図
for sec in REQUIRED_SECTIONS:
    figs = sections.get(sec)
    if not figs:
        errors.append(f"missing section {sec}")
    elif not (1 <= len(figs) <= 3):
        errors.append(f"section {sec} has {len(figs)} figures (must be 1-3)")

# 整合性: Notion に渡す対応 PNG が実在する必要がある
for sec, figs in sections.items():
    for fig in figs or []:
        try:
            read_visual_png(out_dir, fig.get("png_path", ""))
        except (OSError, ValueError) as exc:
            errors.append(f"{sec}/{fig.get('figure_id')}: {exc}")

if errors:
    print("FAIL " + "; ".join(errors), file=sys.stderr)
    sys.exit(1)
print("PASS")
