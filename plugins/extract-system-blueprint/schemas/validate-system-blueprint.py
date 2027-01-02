#!/usr/bin/env python3
# /// script
# name: validate-system-blueprint
# purpose: doc-emit の blueprint.json を system-blueprint.schema.json 正本へ検証する。
# inputs:
#   - argv: --blueprint <json> [--schema <json>] | --self-test
# outputs:
#   - stdout: validation summary JSON
#   - stderr: schema violations
#   - exit: 0=valid, 1=invalid, 2=usage/IO/dependency error
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: [jsonschema]
# requires-python: ">=3.10"
# ///
"""Validate emitted blueprints against the canonical JSON Schema."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path


SCHEMA = Path(__file__).with_name("system-blueprint.schema.json")
CONFIDENCE_SCHEMA = Path(__file__).with_name("fact-inference-confidence.schema.json")


def _load_unique(path: Path) -> dict:
    def no_duplicates(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicate JSON key: {key}")
            out[key] = value
        return out

    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)
    if not isinstance(data, dict):
        raise ValueError("JSON root must be an object")
    return data


def validate(blueprint: dict, schema: dict) -> list[str]:
    import jsonschema

    validator = jsonschema.validators.validator_for(schema)
    validator.check_schema(schema)
    confidence = _load_unique(CONFIDENCE_SCHEMA)
    base_id = str(schema.get("$id") or "")
    confidence_id = str(confidence.get("$id") or "")
    resolved_relative = base_id.rsplit("/", 1)[0] + "/fact-inference-confidence.schema.json"
    store = {confidence_id: confidence, resolved_relative: confidence}
    try:
        from referencing import Registry, Resource
    except ImportError:
        # jsonschema 4.18 より前は referencing を同梱しない。参照の解決先は同じ store なので、検査の深さは変わらない。
        checker = validator(schema, resolver=jsonschema.RefResolver.from_schema(schema, store=store))
    else:
        registry = Registry().with_resources(
            (uri, Resource.from_contents(contents)) for uri, contents in store.items()
        )
        checker = validator(schema, registry=registry)
    return [
        f"{'.'.join(str(x) for x in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(checker.iter_errors(blueprint), key=lambda e: list(e.absolute_path))
    ]


def self_test() -> int:
    schema = _load_unique(SCHEMA)
    errors = validate({}, schema)
    if not any("metadata" in error for error in errors):
        print("self-test failed: required property was not rejected", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as td:
        duplicate = Path(td) / "duplicate.json"
        duplicate.write_text('{"x":1,"x":2}\n', encoding="utf-8")
        try:
            _load_unique(duplicate)
        except ValueError:
            pass
        else:
            print("self-test failed: duplicate JSON key was accepted", file=sys.stderr)
            return 1
    digest = hashlib.sha256(SCHEMA.read_bytes()).hexdigest()
    print(json.dumps({"valid": True, "self_test": "PASS", "schema_sha256": digest}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--blueprint")
    parser.add_argument("--schema", default=str(SCHEMA))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if not args.self_test and not args.blueprint:
        parser.error("--blueprint is required unless --self-test is used")
    try:
        if args.self_test:
            return self_test()
        schema = _load_unique(Path(args.schema))
        blueprint = _load_unique(Path(args.blueprint))
        errors = validate(blueprint, schema)
    except ImportError as exc:
        print(f"隔離モードの Python で jsonschema を読み込めません ({exc})。"
              "jsonschema を導入した仮想環境の Python で再実行してください。", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"validation input error: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(json.dumps({"valid": False, "errors": len(errors)}))
        return 1
    print(json.dumps({"valid": True, "errors": 0}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
