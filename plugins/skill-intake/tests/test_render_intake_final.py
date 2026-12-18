"""render-intake-final.py の入力検査。

- schema で必須の項目だけの context でも render が通る (template が optional 項目を guard している)
- template が context に無い項目を読んだら exit 1 で、書きかけの intake-final.md を残さない
- notion_target は intake.json から補わない。context に無ければ schema の required で落ちる
"""

from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from conftest import PLUGIN_ROOT, SCRIPTS, SMOKE_CONTEXT, publication_copy, run_script, write_phase_artifacts

RENDER = SCRIPTS / "render-intake-final.py"
SCHEMA = json.loads((PLUGIN_ROOT / "references" / "intake-final-schema.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("techniques", [
    ["premortem_x"],
    ["skip:other"],
    ["skip:needs_excavation=false", "5whys"],
    ["skip:needs_excavation=false", "skip:needs_excavation=false"],
])
def test_invalid_p5_techniques_stop_phase_report(tmp_path: Path, techniques: list[str]) -> None:
    out = write_phase_artifacts(tmp_path / "out")
    purpose_path = out / "purpose.json"
    purpose = json.loads(purpose_path.read_text(encoding="utf-8"))
    purpose["techniques_used"] = techniques
    purpose_path.write_text(json.dumps(purpose), encoding="utf-8")

    validator = PLUGIN_ROOT / "skills/run-skill-intake/scripts/validate-purpose.py"
    command = [sys.executable, "-I", "-B", str(validator), str(purpose_path), "--excavated"]
    checked = subprocess.run(command, capture_output=True, text=True, check=False)
    assert checked.returncode == 1, checked.stderr
    assert repr(techniques[0]) in checked.stderr

    result = run_script(RENDER, out)

    assert result.returncode == 1, result.stderr
    assert "retry_phase=P5 purpose.json" in result.stderr
    assert repr(techniques[0]) in result.stderr
    assert not (out / "intake-final.md").exists()


def test_p5_accepts_documented_techniques(tmp_path: Path) -> None:
    out = write_phase_artifacts(tmp_path / "out")
    purpose_path = out / "purpose.json"
    purpose = json.loads(purpose_path.read_text(encoding="utf-8"))
    purpose["techniques_used"] = ["5whys", "premortem"]
    purpose_path.write_text(json.dumps(purpose), encoding="utf-8")

    validator = PLUGIN_ROOT / "skills/run-skill-intake/scripts/validate-purpose.py"
    command = [sys.executable, "-I", "-B", str(validator), str(purpose_path), "--excavated"]
    checked = subprocess.run(command, capture_output=True, text=True, check=False)
    assert checked.returncode == 0, checked.stderr
    result = run_script(RENDER, out)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize(("ref", "diagnostic"), [
    ("#/properties/techniques_used", "循環する $ref"),
    ("../../../references/missing.json#/definitions/rule", "スキーマの JSON を読めない"),
    ("#/properties/techniques~9used", "invalid JSON pointer"),
    ("#/properties/missing", "unresolved $ref"),
])
def test_defective_p5_schema_stops_without_retrying_input(tmp_path: Path, ref, diagnostic) -> None:
    plugin = tmp_path / "plugin"
    shutil.copytree(PLUGIN_ROOT, plugin)
    schema_path = plugin / "skills/run-skill-intake/schemas/phase5-purpose.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    schema["properties"]["techniques_used"]["$ref"] = ref
    schema_path.write_text(json.dumps(schema), encoding="utf-8")
    out = write_phase_artifacts(tmp_path / "out")

    validator = plugin / "skills/run-skill-intake/scripts/validate-purpose.py"
    checked = subprocess.run(
        [sys.executable, "-I", "-B", str(validator), str(out / "purpose.json"), "--excavated"],
        capture_output=True, text=True, check=False,
    )
    result = run_script(plugin / "scripts" / RENDER.name, out)
    for command_result in (checked, result):
        assert command_result.returncode == 2, command_result.stderr
        assert "同梱スキーマの不備" in command_result.stderr
        assert diagnostic in command_result.stderr
        assert "retry_phase" not in command_result.stderr and "Traceback" not in command_result.stderr
    assert not (out / "intake-final.md").exists()


def test_finalize_reassembly_stops_when_the_p5_schema_is_defective(tmp_path: Path) -> None:
    out = write_phase_artifacts(tmp_path / "out")
    converted = publication_copy(out)
    assert converted.returncode == 0, converted.stderr
    intake = out / "intake.json"
    original = intake.read_bytes()
    plugin = tmp_path / "plugin"
    shutil.copytree(PLUGIN_ROOT, plugin)
    schema = plugin / "skills/run-skill-intake/schemas/phase5-purpose.schema.json"
    schema.write_text('{"$ref": "#/missing"}', encoding="utf-8")
    result = run_script(plugin / "skills/run-intake-finalize/scripts/record-finalize-gates.py", out)
    assert result.returncode == 2, result.stderr
    assert "同梱スキーマの不備" in result.stderr
    assert "retry_phase" not in result.stderr and "Traceback" not in result.stderr
    assert intake.read_bytes() == original


def _smoke() -> dict[str, Any]:
    return json.loads(SMOKE_CONTEXT.read_text(encoding="utf-8"))


def _required_only(node: Any, schema: dict[str, Any]) -> Any:
    """schema で required に載っていない property を再帰的に落とした写しを返す。"""
    if isinstance(node, dict) and "properties" in schema:
        required = set(schema.get("required", []))
        props = schema["properties"]
        return {
            k: _required_only(v, props[k]) if k in props else v
            for k, v in node.items()
            if k not in props or k in required
        }
    if isinstance(node, list) and isinstance(schema.get("items"), dict):
        return [_required_only(item, schema["items"]) for item in node]
    return node


def _place(tmp_path: Path, context: dict[str, Any], intake: dict[str, Any] | None = None) -> Path:
    out = tmp_path / "out"
    out.mkdir()
    (out / "context.json").write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
    if intake is not None:
        (out / "intake.json").write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
    return out


def test_required_only_context_renders(tmp_path: Path) -> None:
    minimal = _required_only(_smoke(), SCHEMA)
    assert "time_freed_intent" not in minimal["assumption"]
    assert "pattern_label" not in minimal["meta"]
    out = _place(tmp_path, minimal)

    result = run_script(RENDER, out)

    assert result.returncode == 0, result.stderr
    assert "## 1." in (out / "intake-final.md").read_text(encoding="utf-8")


def test_missing_notion_target_is_not_filled_from_intake_json(tmp_path: Path) -> None:
    context = _smoke()
    target = context.pop("notion_target")
    out = _place(tmp_path, context, intake={"notion_target": target})

    result = run_script(RENDER, out)

    assert result.returncode == 1
    assert "notion_target" in result.stderr
    assert not (out / "intake-final.md").exists()


def test_notion_target_mismatch_fails(tmp_path: Path) -> None:
    context = _smoke()
    other = copy.deepcopy(context["notion_target"])
    other["database_id"] = "0" * 32
    out = _place(tmp_path, context, intake={"notion_target": other})

    result = run_script(RENDER, out)

    assert result.returncode == 1
    assert "notion_target" in result.stderr
    assert not (out / "intake-final.md").exists()


def test_unguarded_template_read_is_an_input_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = importlib.util.spec_from_file_location("render_intake_final", RENDER)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.syspath_prepend(str(SCRIPTS))
    spec.loader.exec_module(module)

    refs = tmp_path / "refs"
    refs.mkdir()
    shutil.copyfile(PLUGIN_ROOT / "references" / module.SCHEMA_NAME, refs / module.SCHEMA_NAME)
    (refs / module.TEMPLATE_NAME).write_text("{{ meta.no_such_field }}\n", encoding="utf-8")
    monkeypatch.setattr(module, "REFERENCES", refs)
    out = _place(tmp_path, _smoke())

    assert module.main([str(out)]) == 1
    assert not (out / "intake-final.md").exists()


def test_candidate_render_without_context_points_to_phase_artifact_route(tmp_path: Path) -> None:
    """--out (候補の書き先) を指定したのに context.json が無いときは、何も書かずに exit 1 で、
    組み立て直しではなく引数なしの phase 成果物の経路を案内する。"""
    out = tmp_path / "out"
    out.mkdir()
    candidate = tmp_path / "candidate.md"

    result = run_script(RENDER, out, "--out", candidate)

    assert result.returncode == 1
    assert "--context または --out を指定したときは既存の context.json が必要" in result.stderr
    assert "phase 成果物の経路" in result.stderr
    assert "intake-final-source-map.yaml" not in result.stderr
    assert not candidate.exists()
    assert not (out / "intake-final.md").exists()
