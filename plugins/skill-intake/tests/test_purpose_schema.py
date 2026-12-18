"""P5 のスキーマを標準・簡易両方の検査器で検証する。"""

import inspect
import json
import runpy

import pytest

from conftest import PHASE_PURPOSE, PLUGIN_ROOT, SCRIPTS


PURPOSE_SCHEMA = PLUGIN_ROOT / "skills/run-skill-intake/schemas/phase5-purpose.schema.json"
INTAKE_SCHEMA = PLUGIN_ROOT / "references/intake.schema.json"
SKIP = "skip:needs_excavation=false"


@pytest.fixture(scope="module")
def compat():
    return runpy.run_path(str(SCRIPTS / "_jsonschema_compat.py"))


@pytest.mark.parametrize(("techniques", "valid"), [
    (["5whys"], True),
    (["reverse_brief", "tacit_extraction"], True),
    (["5whys", "5whys"], True),
    ([SKIP], True),
    ([], False),
    ("5whys", False),
    ([False], False),
    (["unknown"], False),
    (["skip:other"], False),
    ([SKIP, "5whys"], False),
    (["5whys", SKIP], False),
    ([SKIP, SKIP], False),
])
def test_p5_draft7_and_fallback_agree(compat, techniques, valid):
    jsonschema = pytest.importorskip("jsonschema", reason="標準の Draft7Validator と照合するため")
    schema = json.loads(PURPOSE_SCHEMA.read_text(encoding="utf-8"))
    canonical = json.loads(INTAKE_SCHEMA.read_text(encoding="utf-8"))
    validator_class = jsonschema.Draft7Validator
    validator_class.check_schema(schema)

    if "registry" in inspect.signature(validator_class).parameters:
        from referencing import Registry, Resource

        registry = Registry().with_resources(
            (document["$id"], Resource.from_contents(document)) for document in (schema, canonical)
        )
        validator = validator_class(schema, registry=registry)
    else:
        # requirements-dev.txt が許す jsonschema 4.17 の参照 API。
        class LocalResolver(jsonschema.RefResolver):
            def resolve_remote(self, uri):
                raise AssertionError(f"同梱されていないスキーマ参照: {uri}")

        resolver = LocalResolver.from_schema(schema, store={document["$id"]: document for document in (schema, canonical)})
        validator = validator_class(schema, resolver=resolver)

    purpose = {**PHASE_PURPOSE, "techniques_used": techniques}
    assert validator.is_valid(purpose) is valid
    if valid:
        compat["validate_file"](purpose, PURPOSE_SCHEMA)
    else:
        with pytest.raises(compat["ValidationError"]):
            compat["validate_file"](purpose, PURPOSE_SCHEMA)


def test_p5_only_uses_schema_keywords_the_fallback_checks(compat):
    """正本全体ではなく、P5 からたどれる規則に簡易検査器の対応範囲を適用する。"""
    schema = json.loads(PURPOSE_SCHEMA.read_text(encoding="utf-8"))
    supported = {
        "$ref", "title", "description", "$comment", "$defs", "definitions",
        "type", "required", "enum", "pattern", "minLength", "maxLength", "minItems",
        "maxItems", "minProperties", "maxProperties", "properties", "patternProperties",
        "additionalProperties", "items", "allOf", "if", "then", "else",
    }
    visited = set()

    def check(node, document, path):
        assert isinstance(node, dict), f"{path}: オブジェクト形式のスキーマが必要"
        allowed = supported | {"$schema", "$id"} if node is schema else supported
        assert node.keys() <= allowed, f"{path}: 未対応のキーワード {sorted(node.keys() - allowed)}"

        if "$ref" in node:
            ref = node["$ref"]
            target, target_doc, target_path = compat["resolve_schema_ref"](document, ref, path)
            key = (target_path, ref.partition("#")[2])
            if key not in visited:
                visited.add(key)
                check(target, target_doc, target_path)
        for keyword in ("properties", "patternProperties"):
            for child in node.get(keyword, {}).values():
                check(child, document, path)
        for keyword in ("items", "if", "then", "else", "additionalProperties"):
            if keyword in node:
                if keyword == "additionalProperties" and isinstance(node[keyword], bool):
                    continue
                check(node[keyword], document, path)
        for child in node.get("allOf", []):
            check(child, document, path)

    check(schema, schema, PURPOSE_SCHEMA)
