#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: validate-interview-json
# purpose: ヒアリング結果を出力スキーマと項目間の規則に照らす
# inputs: interview.json、任意で標準入力から既存の名前一覧
# outputs: 検査結果と終了コード
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""Validate run-intake-interview interview.json against its schema and stop gate."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = SCRIPT_DIR.parent / "schemas" / "output.schema.json"
PLUGIN_SCRIPTS = SCRIPT_DIR.parents[2] / "scripts"
sys.path.insert(0, str(PLUGIN_SCRIPTS))

try:
    import _jsonschema_compat as jsonschema
except Exception as exc:  # pragma: no cover - import failure is environmental
    print(f"FAIL jsonschema validator unavailable: {exc}", file=sys.stderr)
    sys.exit(2)

AXES = ["出力先", "情報源", "共有相手", "真の課題", "ナレッジ資産"]
INTENT_SLOTS = [
    "input_spec.sources",
    "input_spec.trigger",
    "input_spec.frequency",
    "input_spec.raw_materials",
    "output_spec.sink",
    "output_spec.format",
    "output_spec.granularity",
    "output_spec.audience",
    "output_spec.cadence",
]
COMPANY_NAME_HINTS = ("株式会社", "有限会社", "合同会社", " Inc", " LLC")
MASKED_NAME = re.compile(r"\{\{var_\w+\}\}")


def _walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _walk_strings(item)


def _contains_unmasked_pii(value: str, known_names: list[str]) -> bool:
    remaining = MASKED_NAME.sub("", value)
    folded = remaining.casefold()
    return any(hint in remaining for hint in COMPANY_NAME_HINTS) or any(
        name in folded for name in known_names
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("interview", type=Path)
    parser.add_argument("--known-names-stdin", action="store_true")
    args = parser.parse_args(argv)
    path = args.interview
    known_names = []
    if args.known_names_stdin:
        try:
            names = json.load(sys.stdin)
        except (OSError, ValueError):
            print("FAIL known names: JSON 配列が必要", file=sys.stderr)
            return 2
        if not isinstance(names, list) or not all(isinstance(name, str) and name.strip() for name in names):
            print("FAIL known names: 非空文字列の配列が必要", file=sys.stderr)
            return 2
        known_names = [name.strip().casefold() for name in names]
    if not path.is_file():
        print(f"FAIL file not found: {path}", file=sys.stderr)
        return 2

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if any(_contains_unmasked_pii(s, known_names) for s in _walk_strings(data)):
            print("FAIL possible unmasked company/person text; replace with {{var_*}}", file=sys.stderr)
            return 1
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        validator_cls = jsonschema.validators.validator_for(schema)
        validator_cls.check_schema(schema)
        validator = validator_cls(schema)
        errors = sorted(validator.iter_errors(data), key=lambda e: tuple(map(str, e.absolute_path)))
    except Exception as exc:
        print(f"FAIL invalid json/schema: {exc}", file=sys.stderr)
        return 2

    if errors:
        for err in errors:
            loc = ".".join(str(p) for p in err.absolute_path) or "<root>"
            print(f"FAIL schema {loc}: {err.message}", file=sys.stderr)
        return 1

    if data.get("five_axes_complete") is not True:
        print("FAIL five_axes_complete must be true", file=sys.stderr)
        return 1
    if data.get("unresolved"):
        print(f"FAIL unresolved must be empty: {data['unresolved']}", file=sys.stderr)
        return 1
    if data.get("filled_ratio") != 1:
        print("FAIL filled_ratio must be 1 when interview is complete", file=sys.stderr)
        return 1
    if bool(data.get("abstract_answers")) != bool(data.get("needs_excavation")):
        print("FAIL needs_excavation must match abstract_answers presence", file=sys.stderr)
        return 1

    row_names = [row.get("name") for row in data.get("five_axes", {}).get("rows", [])]
    if row_names != AXES:
        print(f"FAIL five_axes.rows order must be {AXES}: {row_names}", file=sys.stderr)
        return 1

    intent = data.get("intent_contract", {})
    status = intent.get("slot_status", {}) if isinstance(intent, dict) else {}
    missing = [slot for slot in INTENT_SLOTS if slot not in status]
    unfilled = [
        slot
        for slot in INTENT_SLOTS
        if not isinstance(status.get(slot), dict) or status.get(slot, {}).get("filled") is not True
    ]
    if missing:
        print(f"FAIL intent_contract.slot_status missing slots: {missing}", file=sys.stderr)
        return 1
    if unfilled:
        print(f"FAIL intent_contract has unfilled slots: {unfilled}", file=sys.stderr)
        return 1
    if data.get("pending_probes"):
        print(f"FAIL pending_probes must be empty: {data['pending_probes']}", file=sys.stderr)
        return 1

    rows_by_name = {row.get("name"): row.get("content", "") for row in data.get("five_axes", {}).get("rows", [])}
    content_fields = list(rows_by_name.items())
    for section in ("input_spec", "output_spec"):
        for key, value in intent[section].items():
            if f"{section}.{key}" in INTENT_SLOTS:
                content_fields.append((f"{section}.{key}", value))
    incomplete = [
        field for field, value in content_fields
        if any(not part.strip() or "[?]" in part for part in _walk_strings(value))
    ]
    if incomplete:
        print(f"FAIL blank or unresolved content: {incomplete}", file=sys.stderr)
        return 1
    output_sink = intent.get("output_spec", {}).get("sink", "")
    input_sources = intent.get("input_spec", {}).get("sources", [])
    if output_sink and rows_by_name.get("出力先") != output_sink:
        print("FAIL five_axes 出力先 must derive from intent_contract.output_spec.sink", file=sys.stderr)
        return 1
    if input_sources and rows_by_name.get("情報源") != " / ".join(input_sources):
        print("FAIL five_axes 情報源 must derive from intent_contract.input_spec.sources joined by ' / '", file=sys.stderr)
        return 1

    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
