"""_jsonschema_compat.py の最小 JSON Schema フォールバック検証器を網羅検証する。

対象 script:
  plugins/skill-intake/scripts/_jsonschema_compat.py

方針:
  - 純関数 / クラス (ValidationError / _type_ok / _resolve_ref / _matches /
    _iter_errors / _Validator / _Validators / validators / validate) を実ファイルから
    importlib でロードして直接呼ぶ。これは main を持たない純ライブラリなので subprocess 不要。
  - 各 schema キーワード (type/const/enum/pattern/min|maxLength/format/min|maximum/
    min|maxItems/items/properties/required/additionalProperties/allOf/if-then/$ref) の
    正常系 (エラー無し) と違反系 (期待 message + absolute_path) を実インスタンスで assert。
  - 外部参照の境界は一時ディレクトリに置いたスキーマで検証する。
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins" / "skill-intake" / "scripts" / "_jsonschema_compat.py"

_MOD_NAME = "jsonschema_compat_uut"


def _load():
    spec = importlib.util.spec_from_file_location(_MOD_NAME, SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    # `@dataclass` + `from __future__ import annotations` の文字列注釈解決は
    # sys.modules[cls.__module__] を参照するため、exec_module 前に登録が必須。
    sys.modules[_MOD_NAME] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def MOD():
    return _load()


def _errs(MOD, instance, schema, root=None):
    return list(MOD._iter_errors(instance, schema, root if root is not None else schema, ()))


# ---------------------------------------------------------------------------
# ValidationError
# ---------------------------------------------------------------------------
def test_validation_error_str_and_path(MOD):
    e = MOD.ValidationError("boom", ("a", 0))
    assert str(e) == "boom"
    assert e.message == "boom"
    assert e.absolute_path == ("a", 0)


def test_validation_error_default_path_empty(MOD):
    e = MOD.ValidationError("x")
    assert e.absolute_path == ()


def test_validation_error_is_exception(MOD):
    with pytest.raises(MOD.ValidationError):
        raise MOD.ValidationError("raised")


# ---------------------------------------------------------------------------
# _type_ok — 全分岐
# ---------------------------------------------------------------------------
def test_type_ok_each_type(MOD):
    assert MOD._type_ok({}, "object") is True
    assert MOD._type_ok([], "array") is True
    assert MOD._type_ok("s", "string") is True
    assert MOD._type_ok(True, "boolean") is True
    assert MOD._type_ok(3, "integer") is True
    assert MOD._type_ok(3.5, "number") is True
    assert MOD._type_ok(3, "number") is True
    assert MOD._type_ok(None, "null") is True
    # 未知の type は常に True (寛容)
    assert MOD._type_ok("anything", "custom-type") is True


def test_type_ok_negatives(MOD):
    assert MOD._type_ok([], "object") is False
    assert MOD._type_ok({}, "array") is False
    assert MOD._type_ok(1, "string") is False
    assert MOD._type_ok(1, "boolean") is False
    # bool は integer / number として扱わない
    assert MOD._type_ok(True, "integer") is False
    assert MOD._type_ok(True, "number") is False
    # float は integer ではない
    assert MOD._type_ok(3.5, "integer") is False
    assert MOD._type_ok("x", "null") is False


# ---------------------------------------------------------------------------
# _resolve_ref
# ---------------------------------------------------------------------------
def test_resolve_ref_ok(MOD):
    root = {"$defs": {"foo": {"type": "string"}}}
    assert MOD._resolve_ref(root, "#/$defs/foo") == {"type": "string"}


def test_resolve_ref_escapes_tilde_and_slash(MOD):
    root = {"a/b": {"~x": {"type": "integer"}}}
    # ~1 -> "/", ~0 -> "~"
    assert MOD._resolve_ref(root, "#/a~1b/~0x") == {"type": "integer"}


def test_resolve_ref_unsupported_external(MOD):
    with pytest.raises(MOD.SchemaError) as ei:
        MOD._resolve_ref({}, "http://x/schema.json")
    assert "unsupported $ref" in str(ei.value)


def test_resolve_ref_unresolved_missing_key(MOD):
    with pytest.raises(MOD.SchemaError) as ei:
        MOD._resolve_ref({"$defs": {}}, "#/$defs/missing")
    assert "unresolved $ref" in str(ei.value)


def test_resolve_ref_unresolved_non_dict_mid(MOD):
    # 途中が dict でない
    with pytest.raises(MOD.SchemaError) as ei:
        MOD._resolve_ref({"a": [1, 2]}, "#/a/0")
    assert "unresolved $ref" in str(ei.value)


def test_resolve_ref_points_to_non_schema(MOD):
    with pytest.raises(MOD.SchemaError) as ei:
        MOD._resolve_ref({"a": "scalar"}, "#/a")
    assert "does not point to schema object" in str(ei.value)


# ---------------------------------------------------------------------------
# _matches
# ---------------------------------------------------------------------------
def test_matches_true_false(MOD):
    assert MOD._matches("hi", {"type": "string"}, {}) is True
    assert MOD._matches(5, {"type": "string"}, {}) is False


# ---------------------------------------------------------------------------
# _iter_errors — non-dict schema は何も出さない
# ---------------------------------------------------------------------------
def test_iter_errors_non_dict_schema_yields_nothing(MOD):
    assert _errs(MOD, "x", True) == []
    assert _errs(MOD, "x", None) == []


# ---------------------------------------------------------------------------
# $ref
# ---------------------------------------------------------------------------
def test_iter_errors_ref_resolves_and_validates(MOD):
    root = {"$defs": {"s": {"type": "string"}}, "$ref": "#/$defs/s"}
    assert _errs(MOD, "ok", {"$ref": "#/$defs/s"}, root) == []
    errs = _errs(MOD, 1, {"$ref": "#/$defs/s"}, root)
    assert len(errs) == 1
    assert "is not of type" in errs[0].message


# ---------------------------------------------------------------------------
# allOf
# ---------------------------------------------------------------------------
def test_iter_errors_allof_aggregates(MOD):
    schema = {"allOf": [{"type": "string"}, {"minLength": 3}]}
    assert _errs(MOD, "abcd", schema) == []
    errs = _errs(MOD, "ab", schema)
    assert any("shorter than minLength" in e.message for e in errs)


def test_iter_errors_allof_none_is_safe(MOD):
    # allOf が None でも `or []` で守られる
    assert _errs(MOD, "x", {"allOf": None}) == []


# ---------------------------------------------------------------------------
# if / then
# ---------------------------------------------------------------------------
def test_iter_errors_if_then_applies_then(MOD):
    schema = {
        "if": {"properties": {"kind": {"const": "a"}}},
        "then": {"required": ["extra"]},
    }
    # kind==a で if 一致 -> then 適用 -> extra 必須違反
    errs = _errs(MOD, {"kind": "a"}, schema)
    assert any("'extra' is a required property" in e.message for e in errs)
    # kind!=a なら if 不一致 -> then 不適用 -> エラー無し
    assert _errs(MOD, {"kind": "b"}, schema) == []


def test_iter_errors_if_then_missing_then_default(MOD):
    # then 不在 (.get("then", {})) でも例外にならない
    schema = {"if": {"const": "a"}}
    assert _errs(MOD, "a", schema) == []


# ---------------------------------------------------------------------------
# const / enum
# ---------------------------------------------------------------------------
def test_iter_errors_const(MOD):
    assert _errs(MOD, "v", {"const": "v"}) == []
    errs = _errs(MOD, "w", {"const": "v"})
    assert len(errs) == 1
    assert "is not equal to const" in errs[0].message


def test_iter_errors_enum(MOD):
    assert _errs(MOD, "b", {"enum": ["a", "b"]}) == []
    errs = _errs(MOD, "z", {"enum": ["a", "b"]})
    assert len(errs) == 1
    assert "is not one of" in errs[0].message


# ---------------------------------------------------------------------------
# type — single / list / mismatch stops further checks
# ---------------------------------------------------------------------------
def test_iter_errors_type_single_ok_and_fail(MOD):
    assert _errs(MOD, "x", {"type": "string"}) == []
    errs = _errs(MOD, 1, {"type": "string"})
    assert len(errs) == 1
    assert "is not of type 'string'" in errs[0].message


def test_iter_errors_type_list_union(MOD):
    schema = {"type": ["string", "null"]}
    assert _errs(MOD, "x", schema) == []
    assert _errs(MOD, None, schema) == []
    errs = _errs(MOD, 5, schema)
    assert len(errs) == 1


def test_iter_errors_type_mismatch_short_circuits(MOD):
    # type が合わなければ後続の文字列制約等は評価されない (return)
    schema = {"type": "string", "minLength": 100}
    errs = _errs(MOD, 5, schema)
    assert len(errs) == 1  # type エラー 1 件のみ (minLength は評価されない)


# ---------------------------------------------------------------------------
# string: pattern / minLength / maxLength / format(date-time, uri)
# ---------------------------------------------------------------------------
def test_iter_errors_pattern(MOD):
    assert _errs(MOD, "abc123", {"pattern": r"\d+"}) == []
    errs = _errs(MOD, "abc", {"pattern": r"\d+"})
    assert "does not match pattern" in errs[0].message


def test_iter_errors_minmax_length(MOD):
    assert _errs(MOD, "abc", {"minLength": 2, "maxLength": 5}) == []
    assert "shorter than minLength" in _errs(MOD, "a", {"minLength": 2})[0].message
    assert "longer than maxLength" in _errs(MOD, "abcdef", {"maxLength": 3})[0].message


def test_iter_errors_format_date_time(MOD):
    assert _errs(MOD, "2026-06-24T03:00:00Z", {"format": "date-time"}) == []
    assert _errs(MOD, "2026-06-24T03:00:00+00:00", {"format": "date-time"}) == []
    errs = _errs(MOD, "not-a-date", {"format": "date-time"})
    assert "is not a valid date-time" in errs[0].message


def test_iter_errors_format_uri(MOD):
    assert _errs(MOD, "https://example.com/x", {"format": "uri"}) == []
    # scheme も netloc も無い
    assert "is not a valid uri" in _errs(MOD, "just-text", {"format": "uri"})[0].message
    # scheme はあるが netloc が無い
    assert "is not a valid uri" in _errs(MOD, "mailto:", {"format": "uri"})[0].message


def test_iter_errors_unknown_format_ignored(MOD):
    assert _errs(MOD, "anything", {"format": "email"}) == []


# ---------------------------------------------------------------------------
# number: minimum / maximum (bool 除外)
# ---------------------------------------------------------------------------
def test_iter_errors_minimum_maximum(MOD):
    assert _errs(MOD, 5, {"minimum": 1, "maximum": 10}) == []
    assert "less than minimum" in _errs(MOD, 0, {"minimum": 1})[0].message
    assert "greater than maximum" in _errs(MOD, 11, {"maximum": 10})[0].message
    assert _errs(MOD, 2.5, {"minimum": 2.0, "maximum": 3.0}) == []


def test_iter_errors_bool_not_treated_as_number(MOD):
    # bool は数値制約の対象外 (isinstance ... and not bool)
    assert _errs(MOD, True, {"minimum": 5}) == []


# ---------------------------------------------------------------------------
# array: minItems / maxItems / items
# ---------------------------------------------------------------------------
def test_iter_errors_min_max_items(MOD):
    assert _errs(MOD, [1, 2], {"minItems": 1, "maxItems": 3}) == []
    assert "is too short" in _errs(MOD, [], {"minItems": 1})[0].message
    assert "is too long" in _errs(MOD, [1, 2, 3], {"maxItems": 2})[0].message


def test_iter_errors_items_per_element_with_path(MOD):
    schema = {"items": {"type": "integer"}}
    assert _errs(MOD, [1, 2, 3], schema) == []
    errs = _errs(MOD, [1, "bad", 3], schema)
    assert len(errs) == 1
    assert errs[0].absolute_path == (1,)
    assert "is not of type 'integer'" in errs[0].message


def test_iter_errors_items_non_dict_ignored(MOD):
    # items がスキーマ dict でない (例: list 形式) 場合はスキップ
    assert _errs(MOD, [1, 2], {"items": [{"type": "integer"}]}) == []


# ---------------------------------------------------------------------------
# object: required / properties recursion / additionalProperties
# ---------------------------------------------------------------------------
def test_iter_errors_required_with_path(MOD):
    schema = {"required": ["a", "b"]}
    assert _errs(MOD, {"a": 1, "b": 2}, schema) == []
    errs = _errs(MOD, {"a": 1}, schema)
    assert len(errs) == 1
    assert errs[0].absolute_path == ("b",)
    assert "'b' is a required property" in errs[0].message


def test_iter_errors_required_none_safe(MOD):
    assert _errs(MOD, {}, {"required": None}) == []


def test_iter_errors_properties_recursion_path(MOD):
    schema = {"properties": {"inner": {"type": "string"}}}
    assert _errs(MOD, {"inner": "ok"}, schema) == []
    errs = _errs(MOD, {"inner": 5}, schema)
    assert errs[0].absolute_path == ("inner",)


def test_iter_errors_properties_absent_key_skipped(MOD):
    # properties に定義はあるが instance に無いキーは (required でない限り) スキップ
    schema = {"properties": {"opt": {"type": "string"}}}
    assert _errs(MOD, {}, schema) == []


def test_iter_errors_additional_properties_false(MOD):
    schema = {"properties": {"a": {}}, "additionalProperties": False}
    assert _errs(MOD, {"a": 1}, schema) == []
    errs = _errs(MOD, {"a": 1, "b": 2}, schema)
    assert len(errs) == 1
    assert errs[0].absolute_path == ("b",)
    assert "additional property 'b' is not allowed" in errs[0].message


def test_iter_errors_additional_properties_true_allowed(MOD):
    # additionalProperties が False 以外 (既定) は追加プロパティ許容
    schema = {"properties": {"a": {}}, "additionalProperties": True}
    assert _errs(MOD, {"a": 1, "b": 2}, schema) == []


def test_iter_errors_nested_combo(MOD):
    # 複合スキーマで複数違反が同時に出る
    schema = {
        "type": "object",
        "required": ["name", "tags"],
        "properties": {
            "name": {"type": "string", "minLength": 2},
            "tags": {"type": "array", "items": {"type": "string"}, "minItems": 1},
        },
        "additionalProperties": False,
    }
    instance = {"name": "x", "tags": [], "junk": 1}
    errs = _errs(MOD, instance, schema)
    msgs = [e.message for e in errs]
    assert any("shorter than minLength" in m for m in msgs)
    assert any("is too short" in m for m in msgs)
    assert any("additional property 'junk'" in m for m in msgs)


# ---------------------------------------------------------------------------
# _Validator / _Validators / validators
# ---------------------------------------------------------------------------
def test_validator_iter_errors(MOD):
    v = MOD._Validator({"type": "string"})
    assert list(v.iter_errors("ok")) == []
    errs = list(v.iter_errors(5))
    assert len(errs) == 1


def test_validator_check_schema_ok(MOD):
    # dict なら例外なし (None を返す)
    assert MOD._Validator.check_schema({"type": "string"}) is None


def test_validator_check_schema_rejects_non_dict(MOD):
    with pytest.raises(MOD.SchemaError) as ei:
        MOD._Validator.check_schema(["not", "a", "dict"])
    assert "schema must be an object" in str(ei.value)


def test_validators_validator_for_returns_class(MOD):
    cls = MOD.validators.validator_for({"type": "string"})
    assert cls is MOD._Validator
    # 取得したクラスでインスタンス化し検証できる
    v = cls({"type": "integer"})
    assert list(v.iter_errors(3)) == []


def test_module_level_validators_singleton(MOD):
    assert isinstance(MOD.validators, MOD._Validators)


# ---------------------------------------------------------------------------
# validate — top-level entry
# ---------------------------------------------------------------------------
def test_validate_passes_silently(MOD):
    # 違反が無ければ None を返し例外を投げない
    assert MOD.validate({"a": "x"}, {"properties": {"a": {"type": "string"}}}) is None


def test_validate_raises_first_error(MOD):
    with pytest.raises(MOD.ValidationError) as ei:
        MOD.validate({"a": 1}, {"required": ["a", "b"]})
    # 最初の違反 (b 必須) が送出される
    assert "'b' is a required property" in str(ei.value)


def test_validate_raises_for_type_mismatch(MOD):
    with pytest.raises(MOD.ValidationError) as ei:
        MOD.validate(5, {"type": "string"})
    assert "is not of type 'string'" in str(ei.value)


@pytest.fixture
def schema_files(MOD, tmp_path, monkeypatch):
    plugin = tmp_path / "plugin"
    plugin.mkdir()
    monkeypatch.setattr(MOD, "__file__", str(plugin / "scripts" / SCRIPT.name))
    return plugin


@pytest.mark.parametrize(("kind", "diagnostic"), [
    ("parent", "プラグイン内の JSON に参照先がない"),
    ("symlink", "プラグイン内の JSON に参照先がない"),
    ("absolute", "相対参照が必要"),
    ("file-uri", "相対参照が必要"),
    ("https", "相対参照が必要"),
    ("query", "相対参照が必要"),
    ("missing", "JSON を読めない"),
    ("wrong-suffix", "プラグイン内の JSON に参照先がない"),
    ("invalid-pointer", "invalid JSON pointer"),
    ("missing-pointer", "unresolved"),
])
def test_external_schema_reference_rejections(MOD, schema_files, kind, diagnostic):
    plugin = schema_files
    target = plugin / "shared.json"
    outside = plugin.parent / "outside.json"
    doc = json.dumps({"rule": {"type": "string"}, "rule~9": {}})
    target.write_text(doc, encoding="utf-8")
    outside.write_text(doc, encoding="utf-8")
    (plugin / "shared.txt").write_text(doc, encoding="utf-8")
    (plugin / "outside-link.json").symlink_to(outside)
    refs = {
        "parent": "../outside.json#/rule",
        "symlink": "outside-link.json#/rule",
        "absolute": f"{target}#/rule",
        "file-uri": f"{target.as_uri()}#/rule",
        "https": "https://example.test/shared.json#/rule",
        "query": "shared.json?query#/rule",
        "missing": "absent.json#/rule",
        "wrong-suffix": "shared.txt#/rule",
        "invalid-pointer": "shared.json#/rule~9",
        "missing-pointer": "shared.json#/absent",
    }
    source = plugin / "source.json"
    source.write_text(json.dumps({"$ref": refs[kind]}), encoding="utf-8")
    with pytest.raises(MOD.SchemaError, match=diagnostic):
        MOD.validate_file("test", source)


@pytest.mark.parametrize("cross_file", [False, True])
def test_ref_cycle_is_a_schema_error(MOD, schema_files, cross_file):
    source = schema_files / "source.json"
    ref = "other.json#/rule" if cross_file else "#/rule"
    source.write_text(json.dumps({"$ref": "#/rule", "rule": {"if": {"$ref": ref}}}), encoding="utf-8")
    if cross_file:
        other = schema_files / "other.json"
        other.write_text(json.dumps({"rule": {"$ref": "source.json#/rule"}}), encoding="utf-8")
    with pytest.raises(MOD.SchemaError, match="循環する"):
        MOD.validate_file("test", source)


def test_same_ref_can_be_used_in_multiple_branches(MOD):
    ref = {"$ref": "#/rule"}
    schema = {"rule": {"type": "string"}, "if": ref, "then": ref, "allOf": [ref, ref]}
    assert MOD.validate("test", schema) is None


def test_same_pointer_in_different_schema_files_is_not_a_cycle(MOD, schema_files):
    source = schema_files / "source.json"
    source.write_text(json.dumps({
        "$ref": "#/definitions/x",
        "definitions": {"x": {"$ref": "shared.json#/definitions/x"}},
    }), encoding="utf-8")
    (schema_files / "shared.json").write_text(json.dumps({
        "definitions": {"x": {"type": "string"}},
    }), encoding="utf-8")

    assert MOD.validate_file("value", source) is None
    with pytest.raises(MOD.ValidationError, match="is not of type 'string'"):
        MOD.validate_file(1, source)


def test_any_of_reports_why_no_branch_matches_an_array_item(MOD):
    schema = {"properties": {"q": {"items": {"anyOf": [{"required": ["a"]}, {"required": ["b"]}]}}}}
    validator = MOD.validators.validator_for(schema)(schema)
    assert list(validator.iter_errors({"q": [{"a": 1}, {"b": 1}, {"a": 1, "b": 1}]})) == []

    error, = validator.iter_errors({"q": [{"c": 1}]})
    assert error.absolute_path == ("q", 0)
    assert "anyOf に適合する分岐の数が不正: 0" in error.message
    assert "分岐 1 (a): 'a' is a required property" in error.message
    assert "分岐 2 (b): 'b' is a required property" in error.message


def test_one_of_requires_exactly_one_match(MOD):
    schema = {"oneOf": [{"type": "integer"}, {"type": "number"}]}
    validator = MOD.validators.validator_for(schema)(schema)
    assert list(validator.iter_errors(1.5)) == []

    overlapping, = validator.iter_errors(1)
    assert overlapping.absolute_path == ()
    assert "oneOf に適合する分岐の数が不正: 2" in overlapping.message

    unmatched, = validator.iter_errors("1")
    assert "oneOf に適合する分岐の数が不正: 0" in unmatched.message
    assert "分岐 1 (<root>): '1' is not of type 'integer'" in unmatched.message
    assert "分岐 2 (<root>): '1' is not of type 'number'" in unmatched.message


@pytest.mark.parametrize("keyword", ["properties", "patternProperties", "additionalProperties", "items"])
def test_recursive_schema_can_follow_nested_instances(MOD, keyword):
    ref = {"$ref": "#/definitions/node"}
    if keyword == "items":
        node = {"type": "array", "items": ref}
        instance, invalid = [], "invalid"
        for _ in range(80):
            instance, invalid = [instance], [invalid]
        expected_path = (0,) * 80
    else:
        rules = {"properties": {"child": ref}, "patternProperties": {"^child$": ref},
                 "additionalProperties": ref}
        node = {"type": "object", keyword: rules[keyword]}
        instance, invalid = {}, "invalid"
        for _ in range(80):
            instance, invalid = {"child": instance}, {"child": invalid}
        expected_path = ("child",) * 80
    schema = {**ref, "definitions": {"node": node}}
    assert MOD.validate(instance, schema) is None
    with pytest.raises(MOD.ValidationError) as exc:
        MOD.validate(invalid, schema)
    assert exc.value.absolute_path == expected_path


@pytest.mark.parametrize("branch", ["$ref", "allOf", "anyOf", "oneOf", "if", "then", "else"])
def test_ref_cycle_at_same_instance_is_rejected(MOD, branch):
    ref = {"$ref": "#/definitions/node"}
    branches = {
        "$ref": ref,
        "allOf": {"allOf": [ref]},
        "anyOf": {"anyOf": [{}, ref]},
        "oneOf": {"oneOf": [{}, ref]},
        "if": {"if": ref},
        "then": {"if": {}, "then": ref},
        "else": {"if": {"type": "number"}, "else": ref},
    }
    schema = {**ref, "definitions": {"node": branches[branch]}}
    with pytest.raises(MOD.SchemaError, match="循環する"):
        MOD.validate("value", schema)


def test_instance_exceeding_the_python_recursion_limit_returns_a_validation_error(MOD):
    schema = {"type": "object", "properties": {"child": {"$ref": "#"}}}
    instance = {}
    for _ in range(sys.getrecursionlimit() + 1):
        instance = {"child": instance}
    with pytest.raises(MOD.ValidationError, match="入れ子の深さ"):
        MOD.validate(instance, schema)
    errors = list(MOD.validators.validator_for(schema)(schema).iter_errors(instance))
    assert len(errors) == 1 and "入れ子の深さ" in str(errors[0])
