#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: _jsonschema_compat
# purpose: 配布先でも使える JSON Schema の検査を提供
# inputs: Python の値とスキーマ
# outputs: 検査結果または検証例外
# contexts: [C, E]
# network: false
# write-scope: なし
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""Small JSON Schema fallback used when bundled jsonschema is unavailable.

It intentionally implements only the schema keywords used by skill-intake's
bundled schemas. This keeps Claude Code plugin installs usable on machines
where a vendored binary dependency is incompatible.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse
from dataclasses import dataclass
from typing import Any


@dataclass
class ValidationError(Exception):
    message: str
    absolute_path: tuple[Any, ...] = ()

    def __str__(self) -> str:
        return self.message


class SchemaError(Exception):
    """同梱スキーマの読み込みや参照の不備。"""


def schema_error_exit(command: str):
    """CLI の検査・描画中に見つかった同梱スキーマの不備は終了コード 2 にする。"""
    def decorate(main):
        @wraps(main)
        def run(*args, **kwargs):
            try:
                return main(*args, **kwargs)
            except SchemaError as exc:
                print(f"{command}: 同梱スキーマの不備: {exc}", file=sys.stderr)
                return 2

        return run

    return decorate


def _type_ok(instance: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(instance, dict)
    if expected == "array":
        return isinstance(instance, list)
    if expected == "string":
        return isinstance(instance, str)
    if expected == "boolean":
        return isinstance(instance, bool)
    if expected == "integer":
        return isinstance(instance, int) and not isinstance(instance, bool)
    if expected == "number":
        return (isinstance(instance, int) or isinstance(instance, float)) and not isinstance(instance, bool)
    if expected == "null":
        return instance is None
    return True


def _resolve_ref(root: dict, ref: str) -> dict:
    if ref == "#":
        return root
    if not ref.startswith("#/"):
        raise SchemaError(f"unsupported $ref: {ref}")
    cur: Any = root
    for part in ref[2:].split("/"):
        if re.search(r"~(?![01])", part):
            raise SchemaError(f"invalid JSON pointer in $ref: {ref}")
        part = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(cur, dict) or part not in cur:
            raise SchemaError(f"unresolved $ref: {ref}")
        cur = cur[part]
    if not isinstance(cur, dict):
        raise SchemaError(f"$ref does not point to schema object: {ref}")
    return cur


def _external_ref(source: Path, ref: str) -> tuple[Path, str]:
    location, fragment, pointer = ref.partition("#")
    try:
        uri = urlparse(location)
    except ValueError as exc:
        raise SchemaError(f"不正な $ref: {ref}") from exc
    if (not uri.path or not fragment or (pointer and not pointer.startswith("/")) or uri.scheme or uri.netloc
            or uri.params or "?" in location or uri.path.startswith("/")):
        raise SchemaError(f"プラグイン内の JSON への相対参照が必要: {ref}")
    try:
        target = (source.parent / uri.path).resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        raise SchemaError(f"$ref のパスを解決できない: {ref}: {exc}") from exc
    if target.suffix != ".json" or not target.is_relative_to(Path(__file__).resolve().parents[1]):
        raise SchemaError(f"プラグイン内の JSON に参照先がない: {ref}")
    return target, f"#{pointer}"


def _resolve_reference(
    root: dict, ref: str, schema_path: Path | None,
) -> tuple[dict, dict, Path | None, str]:
    if not isinstance(ref, str):
        raise SchemaError("$ref は文字列が必要")
    if schema_path is not None and not ref.startswith("#"):
        schema_path, ref = _external_ref(schema_path, ref)
        root = read_schema(schema_path)
    return _resolve_ref(root, ref), root, schema_path, ref


def resolve_schema_ref(root: dict, ref: str, schema_path: Path | None) -> tuple[dict, dict, Path | None]:
    """参照先と、その中の参照を解決するための文書とパスを返す。"""
    target, root, schema_path, _ = _resolve_reference(root, ref, schema_path)
    return target, root, schema_path


def read_schema(path: Path) -> dict:
    """同梱スキーマの読み込みエラーを SchemaError として報告する。"""
    try:
        schema = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise SchemaError(f"スキーマの JSON を読めない: {path}: {exc}") from exc
    _Validator.check_schema(schema)
    return schema


def _matches(
    instance: Any, schema: dict, root: dict, schema_path: Path | None = None,
    active_refs: frozenset[tuple[Path | None, str]] = frozenset(),
) -> bool:
    return not list(_iter_errors(instance, schema, root, (), schema_path, active_refs))


def _iter_errors(
    instance: Any, schema: Any, root: dict, path: tuple[Any, ...], schema_path: Path | None = None,
    active_refs: frozenset[tuple[Path | None, str]] = frozenset(),
):
    if not isinstance(schema, dict):
        return

    if "$ref" in schema:
        referenced, root, schema_path, pointer = _resolve_reference(root, schema["$ref"], schema_path)
        target = (schema_path, pointer)
        if target in active_refs:
            raise SchemaError(f"循環する $ref: {schema['$ref']}")
        yield from _iter_errors(instance, referenced, root, path, schema_path, active_refs | {target})
        return

    for subschema in schema.get("allOf", []) or []:
        yield from _iter_errors(instance, subschema, root, path, schema_path, active_refs)

    for keyword in ("anyOf", "oneOf"):
        if keyword not in schema:
            continue
        matches = 0
        failures = []
        for child in schema[keyword]:
            errors = list(_iter_errors(instance, child, root, (), schema_path, active_refs))
            if errors:
                failures.append(errors[0])
            else:
                matches += 1
        if matches == 0 or (keyword == "oneOf" and matches != 1):
            message = f"{keyword} に適合する分岐の数が不正: {matches}"
            if matches == 0:
                for index, first in enumerate(failures, start=1):
                    location = "/".join(map(str, first.absolute_path)) or "<root>"
                    message += f" / 分岐 {index} ({location}): {first.message}"
            yield ValidationError(message, path)

    if "if" in schema:
        branch = "then" if _matches(instance, schema["if"], root, schema_path, active_refs) else "else"
        yield from _iter_errors(instance, schema.get(branch, {}), root, path, schema_path, active_refs)

    if "const" in schema and instance != schema["const"]:
        yield ValidationError(f"{instance!r} is not equal to const {schema['const']!r}", path)
    if "enum" in schema and instance not in schema["enum"]:
        yield ValidationError(f"{instance!r} is not one of {schema['enum']!r}", path)

    expected_type = schema.get("type")
    if expected_type:
        types = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(_type_ok(instance, t) for t in types):
            yield ValidationError(f"{instance!r} is not of type {expected_type!r}", path)
            return

    if isinstance(instance, str) and schema.get("pattern"):
        if re.search(schema["pattern"], instance) is None:
            yield ValidationError(f"{instance!r} does not match pattern {schema['pattern']!r}", path)
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            yield ValidationError(f"{instance!r} is shorter than minLength {schema['minLength']!r}", path)
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            yield ValidationError(f"{instance!r} is longer than maxLength {schema['maxLength']!r}", path)
        fmt = schema.get("format")
        if fmt == "date-time":
            try:
                datetime.fromisoformat(instance.replace("Z", "+00:00"))
            except ValueError:
                yield ValidationError(f"{instance!r} is not a valid date-time", path)
        elif fmt == "uri":
            parsed = urlparse(instance)
            if not parsed.scheme or not parsed.netloc:
                yield ValidationError(f"{instance!r} is not a valid uri", path)

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            yield ValidationError(f"{instance!r} is less than minimum {schema['minimum']!r}", path)
        if "maximum" in schema and instance > schema["maximum"]:
            yield ValidationError(f"{instance!r} is greater than maximum {schema['maximum']!r}", path)

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            yield ValidationError(f"{instance!r} is too short", path)
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            yield ValidationError(f"{instance!r} is too long", path)
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for i, item in enumerate(instance):
                yield from _iter_errors(item, item_schema, root, (*path, i), schema_path)

    if isinstance(instance, dict):
        props = schema.get("properties") or {}
        patterns = schema.get("patternProperties") or {}
        if "minProperties" in schema and len(instance) < schema["minProperties"]:
            yield ValidationError("object has fewer properties than minProperties", path)
        if "maxProperties" in schema and len(instance) > schema["maxProperties"]:
            yield ValidationError("object has more properties than maxProperties", path)
        for name in schema.get("required", []) or []:
            if name not in instance:
                yield ValidationError(f"{name!r} is a required property", (*path, name))
        for name, subschema in props.items():
            if name in instance:
                yield from _iter_errors(instance[name], subschema, root, (*path, name), schema_path)
        additional = schema.get("additionalProperties")
        for name, value in instance.items():
            matched = name in props
            for pattern, subschema in patterns.items():
                if re.search(pattern, name):
                    matched = True
                    yield from _iter_errors(value, subschema, root, (*path, name), schema_path)
            if not matched:
                if additional is False:
                    yield ValidationError(f"additional property {name!r} is not allowed", (*path, name))
                elif isinstance(additional, dict):
                    yield from _iter_errors(value, additional, root, (*path, name), schema_path)


def _validation_errors(instance: Any, schema: dict, schema_path: Path | None = None):
    try:
        yield from _iter_errors(instance, schema, schema, (), schema_path)
    except RecursionError:
        yield ValidationError("入力が検査できる入れ子の深さを超えています")


class _Validator:
    def __init__(self, schema: dict):
        self.schema = schema

    @classmethod
    def check_schema(cls, schema: dict) -> None:
        if not isinstance(schema, dict):
            raise SchemaError("schema must be an object")

    def iter_errors(self, instance: Any, *, schema_path: Path | None = None):
        yield from _validation_errors(instance, self.schema, schema_path)


class _Validators:
    @staticmethod
    def validator_for(schema: dict):
        return _Validator


validators = _Validators()


def validate(instance: Any, schema: dict, *, schema_path: Path | None = None) -> None:
    first = next(_validation_errors(instance, schema, schema_path), None)
    if first:
        raise first


def validate_file(instance: Any, path: Path) -> None:
    """相対参照は同梱の JSON スキーマに限って読み込む。"""
    path = path.resolve()
    validate(instance, read_schema(path), schema_path=path)
