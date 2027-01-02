#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: validate-kickoff-json
# purpose: 開始時の分類と入力項目を検査する
# inputs: kickoff.json と同梱の出力スキーマ
# outputs: 検査結果と終了コード
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""kickoff.json を schemas/output.schema.json の制約で検証する。stdlib のみ使用。

制約の正本は schema で、この script は schema が使う draft-07 の keyword
(type・enum・required・additionalProperties・properties・items・minItems・maxItems・
minLength・minimum・pattern) を解釈する。schema で表せない timestamp の ISO 8601 形式だけを足して見る。

usage: validate-kickoff-json.py <kickoff.json>
exit: 0=PASS / 1=違反 (stderr に全項目) / 2=引数・ファイル・JSON・schema の誤り
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "output.schema.json"

TYPE_CHECKS = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
}


def check(value, spec: dict, where: str, errors: list[str]) -> None:
    expected = spec.get("type")
    if expected and not TYPE_CHECKS[expected](value):
        errors.append(f"{where}: type が {expected} ではない")
        return
    if "enum" in spec and value not in spec["enum"]:
        errors.append(f"{where}: {value!r} は {spec['enum']} のどれでもない")
    if isinstance(value, str):
        if len(value) < spec.get("minLength", 0):
            errors.append(f"{where}: 空文字列")
        if "pattern" in spec and not re.search(spec["pattern"], value):
            errors.append(f"{where}: {value!r} が {spec['pattern']} に合わない")
    if TYPE_CHECKS["number"](value) and "minimum" in spec and value < spec["minimum"]:
        errors.append(f"{where}: {value} は {spec['minimum']} 未満")
    if isinstance(value, list):
        if len(value) < spec.get("minItems", 0):
            errors.append(f"{where}: 要素が {spec['minItems']} 件未満")
        if "maxItems" in spec and len(value) > spec["maxItems"]:
            errors.append(f"{where}: 要素が {spec['maxItems']} 件を超える")
        for i, item in enumerate(value):
            check(item, spec.get("items", {}), f"{where}[{i}]", errors)
    if isinstance(value, dict):
        props = spec.get("properties", {})
        for key in spec.get("required", []):
            if key not in value:
                errors.append(f"{where}.{key}: 必須なのに無い")
        if spec.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    errors.append(f"{where}.{key}: schema に無い key")
        for key, sub in props.items():
            if key in value:
                check(value[key], sub, f"{where}.{key}", errors)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: validate-kickoff-json.py <kickoff.json>", file=sys.stderr)
        return 2
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        data = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors: list[str] = []
    check(data, schema, "kickoff", errors)
    timestamp = data.get("timestamp") if isinstance(data, dict) else None
    if isinstance(timestamp, str) and timestamp:
        try:
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"kickoff.timestamp: {timestamp!r} が ISO 8601 ではない")

    if errors:
        for line in errors:
            print(f"FAIL: {line}", file=sys.stderr)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
