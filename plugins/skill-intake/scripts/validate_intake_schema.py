#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: validate_intake_schema
# purpose: 公開前に intake の形式と出所の整合を検査
# inputs: intake.json のパス、またはパスを持つ標準入力 JSON
# outputs: 標準エラーに判定と違反、終了コードに結果
# contexts: [C, E]
# network: false
# write-scope: なし
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""公開する intake.json を、その作り方に合う契約 (Draft 2020-12) で検証する pre-publish hook.

intake.json は 2 種類あり、中身で分ける (run-intake-finalize の 2 つの経路の出力)。
  - v2 (schema_version がある): build-intake-json.py が context.json から書いたもの。
    intake.schema.json と x-cross-field-rules で検証する。
  - 公開写し (schema_version が無く、publication か legacy_publication を持つ):
    convert_md_to_json.py が書いたもの。run-intake-finalize の schemas/output.schema.json で検証し、
    notion_target を必須として intake.schema.json の notion_target の形でも検証する
    (公開先が無いと初回公開が target 不明で止まるため、公開前に落とす)。

Usage:
  python3 validate_intake_schema.py <intake.json path>
  echo '{"intake_json": "..."}' | python3 validate_intake_schema.py  # hook stdin mode

Exit codes:
  0  PASS
  1  schema validation error
  2  invalid input path or stdin payload / unreadable intake.json
  3  missing, unreadable, or invalid schema file
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import _jsonschema_compat as jsonschema

# 単独 install でも解決できるよう plugin-root 起点で算出する ($CLAUDE_PLUGIN_ROOT 優先、
# 無ければ本ファイルの parents[1] = plugins/skill-intake/)。hook pre-publish-schema-validate.py
# と同一の root 解決規約に統一し、repo-root レイアウト (parents[3]) への依存を撤去。
PLUGIN_ROOT = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parents[1])
SCHEMA_PATH = PLUGIN_ROOT / "references" / "intake.schema.json"
OUTPUT_SCHEMA_PATH = PLUGIN_ROOT / "skills" / "run-intake-finalize" / "schemas" / "output.schema.json"
PUBLICATION_KEYS = ("publication", "legacy_publication")
PURPOSE_SECTION = "sections.3_purpose_excavator"
TECHNIQUES_PATH = f"{PURPOSE_SECTION}.techniques_used"


def is_publication_copy(instance) -> bool:
    """convert_md_to_json.py が書いた公開写しか (schema_version を持つ v2 は含めない)。"""
    return (isinstance(instance, dict) and "schema_version" not in instance
            and any(key in instance for key in PUBLICATION_KEYS))


def _schema_errors(validator_cls, schema: dict, instance, prefix: str = "") -> list[str]:
    errors = sorted(validator_cls(schema).iter_errors(instance), key=lambda e: list(map(str, e.absolute_path)))
    return [f"[{'/'.join(map(str, (prefix, *e.absolute_path))).strip('/') or '<root>'}] {e.message}" for e in errors]


def _read_schema(path: Path) -> dict:
    schema = json.loads(path.read_text(encoding="utf-8"))
    jsonschema.validators.validator_for(schema).check_schema(schema)
    return schema


def publication_copy_errors(instance: dict, intake_schema: dict) -> list[str]:
    """公開写しを出力スキーマで検証し、公開先と技法の形には v2 の共通契約を使う。"""
    output_schema = _read_schema(OUTPUT_SCHEMA_PATH)
    validator_cls = jsonschema.validators.validator_for(output_schema)
    errors = _schema_errors(validator_cls, output_schema, instance)
    intake_validator = jsonschema.validators.validator_for(intake_schema)
    if "notion_target" not in instance:
        errors.append("[notion_target] 公開写しに notion_target が無い "
                      "(convert_md_to_json.py が intake-request.json から書く。Phase 9 からやり直す)")
    else:
        target_schema = intake_schema["properties"]["notion_target"]
        errors += _schema_errors(intake_validator, target_schema, instance["notion_target"], "notion_target")
    if _publication_has_technique_contract(instance):
        purpose_schema = intake_schema["$defs"]["purpose_excavator"]
        technique_schema = purpose_schema["properties"]["techniques_used"]
        errors += _schema_errors(intake_validator, technique_schema, _resolve_dotted(instance, TECHNIQUES_PATH),
                                 TECHNIQUES_PATH.replace(".", "/"))
    return errors


def _resolve_dotted(obj, dotted: str):
    """sections.0_executive_summary.handoff_mode のようなドット式で nested 値を取得。"""
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
        if cur is None:
            return None
    return cur


def _publication_has_technique_contract(instance: dict) -> bool:
    """現在の公開写しは P9 が §3 を写す。旧形式は構造化した記録がある場合に照合する。"""
    section = _resolve_dotted(instance, PURPOSE_SECTION)
    return "publication" in instance or (isinstance(section, dict) and "techniques_used" in section)


_MISSING = object()


def _read_sibling_value(target: Path, rule: dict):
    """intake.json と同じディレクトリの sibling_file から sibling_path の値を読む。読めなければ _MISSING。"""
    sibling = target.parent / rule["sibling_file"]
    try:
        data = json.loads(sibling.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _MISSING
    cur = data
    for part in rule["sibling_path"].split("."):
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def _cross_field_rule_error(rule, index: int) -> str | None:
    location = f"x-cross-field-rules[{index}]"
    if not isinstance(rule, dict):
        return f"[{location}] 規則はオブジェクトである必要がある (fail-closed)"
    rule_id = rule.get("id")
    if not isinstance(rule_id, str) or not rule_id.strip():
        return f"[{location}] id は空でない文字列である必要がある (fail-closed)"
    operator = rule.get("operator")
    if operator not in ("equals", "sibling_equals", "sibling_matches"):
        return f"[{rule_id}] 未対応の cross-field operator: {operator!r} (fail-closed)"

    paths = ("left", "right") if operator == "equals" else ("left", "sibling_file", "sibling_path")
    for key in paths:
        value = rule.get(key)
        if not isinstance(value, str) or not value.strip():
            return f"[{rule_id}] {key} は空でないパス文字列である必要がある (fail-closed)"
    if operator == "sibling_equals" and not {"when_equals", "right"} <= rule.keys():
        return f"[{rule_id}] sibling_equals には when_equals と right が必要 (fail-closed)"
    return None


def _check_cross_field_rules(schema: dict, instance: dict, target: Path | None = None) -> list[str]:
    """T6: x-cross-field-rules で宣言したルールを強制する。

    公開写しでは、構造化した技法の記録を持つ場合にその出所を照合する。
    """
    rules = schema.get("x-cross-field-rules", [])
    if not isinstance(rules, list):
        return ["[x-cross-field-rules] 規則の一覧は配列である必要がある (fail-closed)"]
    errors: list[str] = []
    publication = is_publication_copy(instance)
    for index, rule in enumerate(rules):
        rule_error = _cross_field_rule_error(rule, index)
        if rule_error:
            errors.append(rule_error)
            continue
        operator = rule["operator"]
        if publication and (
            rule["left"] != TECHNIQUES_PATH or not _publication_has_technique_contract(instance)
        ):
            continue
        left = _resolve_dotted(instance, rule["left"])
        if operator == "equals":
            right = _resolve_dotted(instance, rule["right"])
            if left is None and right is None:
                continue  # 両方欠落は cross-field エラーではない (schema 側 required で別途検出)
            if left != right:
                errors.append(
                    f"[{rule['id']}] {rule['left']}={left!r} != {rule['right']}={right!r}"
                )
        else:
            # sibling_equals は left が指定値のときだけ定数と照合し、sibling_matches は常に left と照合する。
            if operator == "sibling_equals" and left != rule["when_equals"]:
                continue
            actual = _MISSING if target is None else _read_sibling_value(target, rule)
            where = f"{rule['sibling_file']}:{rule['sibling_path']}"
            expected = rule["right"] if operator == "sibling_equals" else left
            if actual is _MISSING:
                errors.append(f"[{rule['id']}] {rule['left']}={left!r} だが {where} を読めない (fail-closed)")
            elif type(actual) is not type(expected) or actual != expected:
                errors.append(f"[{rule['id']}] {rule['left']}={left!r} だが {where}={actual!r} (期待値 {expected!r})")
    return errors


def _read_target_path(argv: list[str]) -> Path:
    if len(argv) >= 2:
        return Path(argv[1]).resolve()
    # hook stdin: {"tool_input": {"file_path": "..."}} or {"intake_json": "..."}
    payload = json.load(sys.stdin)
    if not isinstance(payload, dict):
        raise ValueError("stdin の JSON はオブジェクトである必要がある")
    # 旧来の優先順。未設定 (null または空文字) なら次へ進み、採用する候補だけを検査する。
    name, value = "intake_json", payload.get("intake_json")
    if value in (None, ""):
        tool_input = payload.get("tool_input")
        if tool_input is None:
            tool_input = {}
        if not isinstance(tool_input, dict):
            raise ValueError("tool_input はオブジェクトである必要がある")
        name, value = "tool_input.file_path", tool_input.get("file_path")
    if value in (None, ""):
        name, value = "path", payload.get("path")
    if value in (None, ""):
        raise ValueError("target path not provided (argv or stdin)")
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} は空でないパス文字列である必要がある")
    return Path(value).resolve()


def main(argv: list[str]) -> int:
    try:
        schema = _read_schema(SCHEMA_PATH)
    except FileNotFoundError:
        print(f"ERROR: schema not found at {SCHEMA_PATH}", file=sys.stderr)
        return 3
    except (OSError, ValueError, jsonschema.SchemaError) as exc:
        print(f"ERROR: スキーマを読めない ({SCHEMA_PATH}): {exc}", file=sys.stderr)
        return 3

    try:
        target = _read_target_path(argv)
    except (OSError, ValueError, RuntimeError) as exc:
        source = "argv" if len(argv) >= 2 else "stdin payload"
        print(f"ERROR: invalid {source}: {exc}", file=sys.stderr)
        return 2
    try:
        instance = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERROR: intake.json not found: {target}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"ERROR: intake.json を読めない ({target}): {exc}", file=sys.stderr)
        return 2

    publication = is_publication_copy(instance)
    if publication:
        try:
            errors = publication_copy_errors(instance, schema)
        except FileNotFoundError:
            print(f"ERROR: schema not found at {OUTPUT_SCHEMA_PATH}", file=sys.stderr)
            return 3
        except (OSError, ValueError, jsonschema.SchemaError) as exc:
            print(f"ERROR: スキーマを読めない ({OUTPUT_SCHEMA_PATH}): {exc}", file=sys.stderr)
            return 3
        success = f"{target} は公開写しとして {OUTPUT_SCHEMA_PATH.name} と notion_target の契約に適合する"
    else:
        validator_cls = jsonschema.validators.validator_for(schema)
        try:
            errors = _schema_errors(validator_cls, schema, instance)
        except jsonschema.SchemaError as exc:
            print(f"ERROR: 同梱スキーマの不備 ({SCHEMA_PATH}): {exc}", file=sys.stderr)
            return 3
        success = f"{target} conforms to intake.schema.json (incl. cross-field rules)"

    cross_errors = _check_cross_field_rules(schema, instance, target)
    if not errors and not cross_errors:
        print(f"PASS: {success}", file=sys.stderr)
        return 0

    schema_kind = "公開写しの契約違反" if publication else "schema violations"
    for kind, violations in ((schema_kind, errors), ("cross-field violations", cross_errors)):
        if violations:
            print(f"FAIL: {target} has {len(violations)} {kind}", file=sys.stderr)
            for message in violations[:20]:
                print(f"  - {message}", file=sys.stderr)
            if len(violations) > 20:
                print(f"  ... and {len(violations) - 20} more", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
