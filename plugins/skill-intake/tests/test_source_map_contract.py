"""Phase 9 の組み立て表 (references/intake-final-source-map.yaml) が、指す先と食い違わないことを確かめる。

組み立て表は LLM が context.json を作るときの正本なので、指す先が消えたり名前が変わったりすると、
Phase 9 は無い値を推測で埋めるか、読めない入力の前で止まる。ここでは次を照らす:

  - output_field と inputs の「<file>.json /<pointer>」が、その JSON を書く phase の schema に在る
  - inputs の references/ のファイルが在り、context の項目はその entry より上で組み立てたものだけ
  - context の必須項目 (intake-final-schema.json) に、どれかの entry が値を入れる
  - source_route・phase・prompt_id・subagent・owner_skill が実在の名前を指す
"""
from __future__ import annotations

import json
import re
import runpy
from pathlib import Path

import pytest
import yaml

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
REFS = PLUGIN_ROOT / "references"
SOURCE_MAP = yaml.safe_load((REFS / "intake-final-source-map.yaml").read_text(encoding="utf-8"))
MAPPINGS = SOURCE_MAP["mappings"]
CONTEXT_SCHEMA = json.loads((REFS / "intake-final-schema.json").read_text(encoding="utf-8"))
PROMPTS = yaml.safe_load((REFS / "intake-final-prompts.yaml").read_text(encoding="utf-8"))["prompts"]

ROUTES = {"subagent", "inline", "prompt", "derived", "manual"}
# 各ファイルを書く phase の schema。組み立て表が読むファイルはこの中にある。
PRODUCER_SCHEMAS = {
    "kickoff.json": "skills/run-intake-kickoff/schemas/output.schema.json",
    "intake-request.json": "skills/run-skill-intake/schemas/intake-request.schema.json",
    "assumption.json": "skills/run-skill-intake/schemas/phase2-assumption.schema.json",
    "profile.json": "skills/run-skill-intake/schemas/phase3-profile.schema.json",
    "interview.json": "skills/run-intake-interview/schemas/output.schema.json",
    "purpose.json": "skills/run-skill-intake/schemas/phase5-purpose.schema.json",
    "options.json": "skills/run-intake-option-catalog/schemas/output.schema.json",
    "visuals.json": "skills/run-intake-visualize/schemas/output.schema.json",
    "summary.json": "skills/run-skill-intake/schemas/phase8-summary.schema.json",
}
WHOLE_CONTEXT = "組み立て済みの context 全体"
FILE_INPUT = re.compile(r"^(?P<file>[\w.-]+\.json) (?P<pointer>/\S*)$")
CONTEXT_INPUT = re.compile(r"^(?P<path>[a-z_]+(?:\.[a-z_]+)*)")
RESOLVE_SCHEMA_REF = runpy.run_path(str(PLUGIN_ROOT / "scripts/_jsonschema_compat.py"))["resolve_schema_ref"]


def _expand_refs(node, root: dict, path: Path):
    if isinstance(node, dict):
        if "$ref" in node:
            target, root, path = RESOLVE_SCHEMA_REF(root, node["$ref"], path)
            return _expand_refs(target, root, path)
        return {key: _expand_refs(value, root, path) for key, value in node.items()}
    if isinstance(node, list):
        return [_expand_refs(value, root, path) for value in node]
    return node


def _schema(file: str) -> dict:
    path = PLUGIN_ROOT / PRODUCER_SCHEMAS[file]
    schema = json.loads(path.read_text(encoding="utf-8"))
    return _expand_refs(schema, schema, path)


def _deref(node: dict, root: dict) -> dict:
    while isinstance(node, dict) and "$ref" in node:
        ref = node["$ref"]
        assert ref.startswith("#/"), f"外部 $ref は辿らない: {ref}"
        node = root
        for part in ref[2:].split("/"):
            node = node[part]
    return node


def _child(node: dict, key: str, root: dict) -> dict | None:
    """node の下の key を返す。allOf/anyOf/oneOf の枝と配列の items も見る。"""
    node = _deref(node, root)
    if key in node.get("properties", {}):
        return node["properties"][key]
    if node.get("type") == "array" and isinstance(node.get("items"), dict):
        return _child(node["items"], key, root)
    for branch_key in ("allOf", "anyOf", "oneOf"):
        for branch in node.get(branch_key, []):
            found = _child(branch, key, root)
            if found is not None:
                return found
    return None


def _resolves(file: str, pointer: str) -> bool:
    root = _schema(file)
    node: dict | None = root
    for key in [p for p in pointer.split("/") if p]:
        node = _child(node, key, root)
        if node is None:
            return False
    return True


def _mapping_id(entry: dict) -> str:
    return entry["path"]


@pytest.mark.parametrize("entry", MAPPINGS, ids=_mapping_id)
def test_entry_names_exist(entry: dict) -> None:
    assert entry["source_route"] in ROUTES
    assert re.fullmatch(r"P[1-9]", entry["phase"]), entry["phase"]
    route = entry["source_route"]
    if route == "subagent":
        assert (PLUGIN_ROOT / "agents" / f"{entry['subagent']}.md").is_file(), entry["subagent"]
    if route == "inline":
        assert (PLUGIN_ROOT / "skills" / entry["owner_skill"] / "SKILL.md").is_file(), entry["owner_skill"]
    if route == "prompt":
        assert "prompt_id" in entry, "prompt の entry は prompt_id を持つ"
    if "prompt_id" in entry:
        prefix, _, name = entry["prompt_id"].partition(".")
        assert prefix == "prompts" and name in PROMPTS, entry["prompt_id"]
        assert PROMPTS[name]["id"] == entry["prompt_id"]
    if "output_file" in entry:
        assert route in {"subagent", "inline"}, "output_file を読むのは subagent と inline の entry"
        assert entry["output_file"] in PRODUCER_SCHEMAS, entry["output_file"]


@pytest.mark.parametrize("entry", [e for e in MAPPINGS if "output_file" in e], ids=_mapping_id)
def test_output_field_is_in_the_producer_schema(entry: dict) -> None:
    assert _resolves(entry["output_file"], entry.get("output_field", "")), (
        f"{entry['output_file']} の schema に {entry.get('output_field')!r} が無い"
    )


@pytest.mark.parametrize("index", range(len(MAPPINGS)), ids=lambda i: MAPPINGS[i]["path"])
def test_inputs_point_at_something_that_exists_before_the_entry(index: int) -> None:
    entry = MAPPINGS[index]
    earlier = [e["path"] for e in MAPPINGS[:index]]
    for item in entry.get("inputs", []):
        if item == WHOLE_CONTEXT:
            continue
        if item.startswith("references/"):
            assert (PLUGIN_ROOT / item).is_file(), item
            continue
        match = FILE_INPUT.match(item)
        if match:
            assert match["file"] in PRODUCER_SCHEMAS, item
            assert _resolves(match["file"], match["pointer"]), f"{item} が producer の schema に無い"
            continue
        match = CONTEXT_INPUT.match(item)
        assert match, f"inputs の形が読めない: {item!r}"
        path = match["path"]
        # 規則 3: 読める context の項目は、それより上で組み立てたものに限る
        assert any(path == p or path.startswith(p + ".") or p.startswith(path + ".") for p in earlier), (
            f"{entry['path']} が読む {path} は、それより上で組み立てていない"
        )


def _required_paths(schema: dict, prefix: str = "") -> list[str]:
    """context の必須項目を dot-path で返す (object の中の必須項目も)。"""
    paths = []
    for key in schema.get("required", []):
        path = f"{prefix}{key}"
        paths.append(path)
        child = schema.get("properties", {}).get(key, {})
        if child.get("type") == "object":
            paths.extend(_required_paths(child, path + "."))
    return paths


@pytest.mark.parametrize("path", _required_paths(CONTEXT_SCHEMA))
def test_every_required_context_field_has_an_entry(path: str) -> None:
    mapped = [e["path"] for e in MAPPINGS]
    assert any(path == p or path.startswith(p + ".") for p in mapped) or any(
        p.startswith(path + ".") for p in mapped
    ), f"context の必須項目 {path} に値を入れる entry が無い"


def test_optional_fields_without_producer_are_not_required() -> None:
    required = set(_required_paths(CONTEXT_SCHEMA))
    mapped = {e["path"] for e in MAPPINGS}
    for path in SOURCE_MAP["optional_without_producer"]:
        assert path not in required, f"{path} は必須なので producer が要る"
        assert path not in mapped, f"{path} は組み立て表にもある"


# ---- producer と context の形の照合 ----
# pointer が在るだけでは、写した値が context の schema に通るかは分からない。
# 形が違うところ (名前・enum・必須・長さ・pattern) は、その entry の notes に写し方が書かれていることを照らす。


def _context_node(path: str) -> dict:
    node: dict | None = CONTEXT_SCHEMA
    for key in path.split("."):
        node = _child(node, key, CONTEXT_SCHEMA)
        assert node is not None, f"context の schema に {path} が無い"
    return _deref(node, CONTEXT_SCHEMA)


def _producer_node(file: str, pointer: str) -> tuple[dict, dict]:
    root = _schema(file)
    node: dict | None = root
    for key in [p for p in pointer.split("/") if p]:
        node = _child(node, key, root)
        assert node is not None, f"{file} の schema に {pointer} が無い"
    return _deref(node, root), root


def _required_leaves(node: dict, root: dict, prefix: str = "") -> dict[str, dict]:
    """必須の項目を「親の path.名前」→ schema で返す (配列の要素は [] で辿る)。"""
    node = _deref(node, root)
    if node.get("type") == "array" and isinstance(node.get("items"), dict):
        return _required_leaves(node["items"], root, prefix + "[]")
    leaves: dict[str, dict] = {}
    for key in node.get("required", []):
        child = _child(node, key, root)
        path = f"{prefix}.{key}" if prefix else key
        leaves[path] = _deref(child, root) if child is not None else {}
        if child is not None:
            leaves.update(_required_leaves(child, root, path))
    return leaves


def _parent(path: str) -> str:
    head = path.rsplit(".", 1)[0] if "." in path else ""
    return head[:-2] if head.endswith("[]") else head


def _shape_gaps(entry: dict) -> list[str]:
    """context の形のうち、producer の値を写しただけでは満たせないところを挙げる。"""
    ctx = _context_node(entry["path"])
    prod, root = _producer_node(entry["output_file"], entry.get("output_field", ""))
    gaps: list[str] = []
    pairs = [("", ctx, prod)]
    ctx_leaves = _required_leaves(ctx, CONTEXT_SCHEMA)
    prod_leaves = _required_leaves(prod, root)
    prod_paths = {p.replace("[]", "") for p in prod_leaves} | {""}
    for path, node in ctx_leaves.items():
        if path in prod_leaves:
            pairs.append((path, node, prod_leaves[path]))
        elif _parent(path).replace("[]", "") in prod_paths:
            # 同じ親の下で、context が要る項目を producer が必須にしていない (名前が違うか任意)
            gaps.append(path.rsplit(".", 1)[-1].replace("[]", ""))
    for path, c, p in pairs:
        extra = sorted(set(p.get("enum", [])) - set(c.get("enum", []))) if c.get("enum") else []
        gaps.extend(str(v) for v in extra)
        if c.get("minLength", 0) > p.get("minLength", 0):
            gaps.append(str(c["minLength"]))
        if c.get("pattern") and c.get("pattern") != p.get("pattern"):
            gaps.append("pattern")
    return gaps


@pytest.mark.parametrize("entry", [e for e in MAPPINGS if "output_file" in e], ids=_mapping_id)
def test_shape_differences_are_spelled_out_in_notes(entry: dict) -> None:
    notes = entry.get("notes", "")
    unspelled = [gap for gap in _shape_gaps(entry) if gap not in notes]
    assert not unspelled, (
        f"{entry['path']}: {entry['output_file']} の値を写しただけでは context の schema に通らない "
        f"({unspelled})。写し方か戻し先を notes に書く"
    )


def test_profile_renames_match_build_and_both_schemas() -> None:
    """profile の dim→name・mid→medium は、build-intake-json.py の逆向きの写しと対になる。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_intake_json", PLUGIN_ROOT / "scripts" / "build-intake-json.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    ctx_item = _deref(_context_node("profile.dimensions")["items"], CONTEXT_SCHEMA)
    prod, root = _producer_node("profile.json", "/dimensions")
    prod_item = _deref(prod["items"], root)
    assert ctx_item["properties"]["name"]["enum"] == prod_item["properties"]["dim"]["enum"]
    assert set(build.CONFIDENCE_TO_V2) == set(ctx_item["properties"]["confidence"]["enum"])
    assert set(build.CONFIDENCE_TO_V2.values()) == set(prod_item["properties"]["confidence"]["enum"])
    assert "tone_guidelines" in _deref(root, root)["properties"], "implications の写し元が producer に無い"
