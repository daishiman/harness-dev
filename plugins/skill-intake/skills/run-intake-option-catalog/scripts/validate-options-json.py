#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: validate-options-json
# purpose: 選択肢をカタログ・出力スキーマ・項目間の規則に照らす
# inputs: options.json、同梱のカタログと出力スキーマ
# outputs: 検査結果と終了コード
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""options.json を検査する (SKILL.md の IN1・IN2)。

検査:
  1. schemas/output.schema.json (2 つの配列、tier の値、rejected の reason が空白だけでない)
  2. selected_integrations と rejected の id が、plugin 共有 references/integration-catalog.md の
     「サービス一覧」の id 列にある
  3. 同じ id が 2 回以上出てこない (selected と rejected の両方に入れない)

usage: validate-options-json.py <options.json>
exit: 0=PASS / 1=違反 (stderr に FAIL: を全項目) / 2=引数・ファイル・JSON の誤り、カタログまたは同梱スキーマの不備
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
PLUGIN_DIR = SKILL_DIR.parents[1]
SCHEMA_PATH = SKILL_DIR / "schemas" / "output.schema.json"
CATALOG_PATH = PLUGIN_DIR / "references" / "integration-catalog.md"
sys.path.insert(0, str(PLUGIN_DIR / "scripts"))
import _jsonschema_compat as jsonschema  # noqa: E402

USAGE = "usage: validate-options-json.py <options.json>"
# | `notion` | Notion | ノート / DB | ... |
ID_ROW_RE = re.compile(r"^\|\s*`([a-z0-9]+(?:-[a-z0-9]+)*)`\s*\|")


def catalog_ids(path: Path = CATALOG_PATH) -> set:
    """カタログの「## サービス一覧」節の表から id 列を読む。"""
    ids, in_section = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            in_section = line.strip() == "## サービス一覧"
            continue
        if in_section:
            m = ID_ROW_RE.match(line)
            if m:
                ids.add(m.group(1))
    return ids


def violations(data, known_ids: set) -> list:
    schema = jsonschema.read_schema(SCHEMA_PATH)
    validator = jsonschema.validators.validator_for(schema)(schema)
    errors = [
        f"{'.'.join(str(p) for p in err.absolute_path) or '<root>'}: {err}"
        for err in validator.iter_errors(data, schema_path=SCHEMA_PATH)
    ]
    if errors:  # 形が崩れているときは、後の照合をしない
        return errors
    used = []
    for key in ("selected_integrations", "rejected"):
        for i, item in enumerate(data[key]):
            used.append(item["id"])
            if item["id"] not in known_ids:
                errors.append(f"{key}.{i}.id: {item['id']!r} はカタログの id 列に無い")
    for dup, n in sorted(Counter(used).items()):
        if n > 1:
            errors.append(f"id {dup!r} が {n} 回出てくる (selected か rejected のどちらか 1 か所にする)")
    return errors


@jsonschema.schema_error_exit("validate-options-json")
def main(argv) -> int:
    if len(argv) != 2:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {argv[1]}: {exc}", file=sys.stderr)
        return 2
    try:
        known_ids = catalog_ids()
    except OSError as exc:
        print(f"ERROR: catalog: {exc}", file=sys.stderr)
        return 2
    if not known_ids:
        print(f"ERROR: {CATALOG_PATH}: 「サービス一覧」に id 列が無い", file=sys.stderr)
        return 2
    errors = violations(data, known_ids)
    for err in errors:
        print(f"FAIL: {err}", file=sys.stderr)
    if errors:
        return 1
    print(f"PASS: {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
