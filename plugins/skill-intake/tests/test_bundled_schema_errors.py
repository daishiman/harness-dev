#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pytest"]
# [tool.harness]
# metadata = '''
# name: test_bundled_schema_errors
# purpose: 同梱スキーマの分岐と各 CLI の診断を検証
# inputs: skill-intake の同梱スキーマとテスト用成果物
# outputs: pytest の検査結果
# contexts: [E]
# network: false
# write-scope: pytest の一時ディレクトリ
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""成果物の形式違反と、配布されたスキーマ自体の不備を検証する。"""

import json

import pytest

from conftest import PLUGIN_ROOT, SCRIPTS, SMOKE_CONTEXT, publication_copy, run_script, write_phase_artifacts
from test_next_action_validator import VALID as NEXT_ACTION
from test_runtime_scripts import load_module


@pytest.fixture
def compat(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import _jsonschema_compat

    return _jsonschema_compat


@pytest.mark.parametrize("identifiers", [
    {"qid": "Q01", "axis": "output"},
    {"probe_id": "PB-INPUT-FORMAT", "target_slot": "input_spec.format"},
])
def test_interview_qa_log_requires_a_question_or_probe_identity(tmp_path, compat, identifiers):
    out = write_phase_artifacts(tmp_path / "out")
    schema = PLUGIN_ROOT / "skills/run-intake-interview/schemas/output.schema.json"
    interview = json.loads((out / "interview.json").read_text(encoding="utf-8"))
    item = interview["qa_log"][0]
    del item["qid"], item["axis"]
    item.update(identifiers)
    compat.validate_file(interview, schema)

    for key in identifiers:
        del item[key]
    with pytest.raises(compat.ValidationError) as error:
        compat.validate_file(interview, schema)
    assert error.value.absolute_path == ("qa_log", 0)
    assert "anyOf に適合する分岐の数が不正: 0" in error.value.message


@pytest.mark.parametrize("producer", [
    {"generator_component": "skill:run-intake-kickoff"},
    {"generator_subagent": "legacy-producer"},
])
def test_artifact_index_requires_a_producer(finalize_output, compat, producer):
    out = finalize_output()
    schema = PLUGIN_ROOT / "references/intake.schema.json"
    intake = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    item = intake["sections"]["11_artifact_index"]["artifacts"][0]
    item.pop("generator_component", None)
    item.pop("generator_subagent", None)
    item.update(producer)
    compat.validate_file(intake, schema)

    for key in producer:
        del item[key]
    with pytest.raises(compat.ValidationError) as error:
        compat.validate_file(intake, schema)
    assert error.value.absolute_path == ("sections", "11_artifact_index", "artifacts", 0)
    assert "anyOf に適合する分岐の数が不正: 0" in error.value.message


@pytest.mark.parametrize("entry", ["render", "fidelity", "next-action", "options", "build"])
@pytest.mark.parametrize("defect", ["unresolved-ref", "malformed-json"])
def test_cli_reports_defective_bundled_schema(tmp_path, finalize_output, compat, monkeypatch, capsys, entry, defect):
    output = None
    if entry == "render":
        module = load_module(SCRIPTS / "render_notion_page.py", "schema_error_render")
        output = tmp_path / "blocks.json"
        args = [str(SMOKE_CONTEXT), str(output)]
    elif entry == "fidelity":
        import render_notion_page

        out = write_phase_artifacts(tmp_path / "out")
        converted = publication_copy(out)
        assert converted.returncode == 0, converted.stderr
        # 差し替え先からは壊れた同梱スキーマだけが読まれる。
        schema = tmp_path / "skills/run-intake-finalize/schemas/output.schema.json"
        schema.parent.mkdir(parents=True)
        actual_schema = PLUGIN_ROOT / schema.relative_to(tmp_path)
        monkeypatch.setattr(render_notion_page, "SCRIPT_DIR", tmp_path / "scripts")
        module = load_module(
            PLUGIN_ROOT / "skills/assign-notion-fidelity-evaluator/scripts/validate-notion-fidelity.py",
            "schema_error_fidelity",
        )
        output = out / "fidelity-report.json"
        args = [str(out / "intake.json")]
    elif entry == "build":
        module = load_module(SCRIPTS / "build-intake-json.py", "schema_error_build")
        out = finalize_output(build_intake=False)
        output = out / "intake.json"
        args = [str(out)]
    else:
        skill, validator, payload = (
            ("run-intake-next-action", "validate-next-action", NEXT_ACTION)
            if entry == "next-action"
            else ("run-intake-option-catalog", "validate-options-json", {"selected_integrations": [], "rejected": []})
        )
        module = load_module(PLUGIN_ROOT / "skills" / skill / "scripts" / f"{validator}.py", validator)
        input_path = tmp_path / f"{entry}.json"
        input_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        args = [str(input_path)]

    if entry != "fidelity":
        schema = tmp_path / "broken-schema.json"
        actual_schema = module.SCHEMA_PATH
        monkeypatch.setattr(module, "SCHEMA_PATH", schema)
    if defect == "unresolved-ref":
        document = json.loads(actual_schema.read_text(encoding="utf-8"))
        document["$ref"] = "#/definitions/not-bundled"
        schema.write_text(json.dumps(document), encoding="utf-8")
        diagnostic = "unresolved $ref: #/definitions/not-bundled"
    else:
        schema.write_text("{", encoding="utf-8")
        diagnostic = "スキーマの JSON を読めない"

    if entry not in ("fidelity", "build"):
        args.insert(0, entry)
    result = module.main(args)
    captured = capsys.readouterr()
    assert result == 2, captured.err
    assert "同梱スキーマの不備" in captured.err and diagnostic in captured.err
    assert "Traceback" not in captured.err and "retry_phase" not in captured.err
    assert not captured.out
    if output is not None:
        assert not output.exists()
