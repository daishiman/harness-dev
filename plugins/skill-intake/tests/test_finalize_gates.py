"""Phase 9 の record-finalize-gates.py が検査の結果を intake.json の validation へ書き戻し、
procedure か true_purpose が欠けた入力では PASS にしない契約 (run-intake-finalize の IN1・IN3・OUT2)。"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft7Validator


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN_ROOT / "scripts"
GATES = PLUGIN_ROOT / "skills" / "run-intake-finalize" / "scripts" / "record-finalize-gates.py"
OUTPUT_SCHEMA = PLUGIN_ROOT / "skills" / "run-intake-finalize" / "schemas" / "output.schema.json"
SMOKE_MD = PLUGIN_ROOT / "fixtures" / "intake-final-smoke" / "intake-final.md"

INTERVIEW = {
    "procedure": {
        "mode": "detailed",
        "steps": [{"action": "Slackログを集める", "input": "Slackチャンネル", "output": "生ログtxt",
                   "tool": "Slack API", "frequency": "毎朝"}],
    },
    "five_axes": {"rows": [{"name": "真の課題", "content": "報告作成に時間がかかる現状"}]},
}
PURPOSE = {
    "techniques_used": ["5whys"],
    "rounds": [{"question": "q", "answer": "a", "finding": "f"}],
    "agreement_loop_detected": False,
    "true_purpose": {"verb_object": "朝の報告をまとめる", "underlying_motivation": "報告に時間がかかる"},
}


def prepare(tmp_path: Path, *, interview=INTERVIEW, purpose=PURPOSE) -> Path:
    out = tmp_path / "output" / "smoke"
    out.mkdir(parents=True)
    shutil.copyfile(SMOKE_MD, out / "intake.md")
    subprocess.run([sys.executable, str(SCRIPTS / "convert_md_to_json.py"),
                    str(out / "intake.md"), str(out / "intake.json")], check=True)
    if interview is not None:
        (out / "interview.json").write_text(json.dumps(interview, ensure_ascii=False), encoding="utf-8")
    if purpose is not None:
        (out / "purpose.json").write_text(json.dumps(purpose, ensure_ascii=False), encoding="utf-8")
    return out


def apply_gates(out: Path) -> tuple[int, dict]:
    proc = subprocess.run([sys.executable, str(GATES), str(out)],
                          capture_output=True, text=True, check=False)
    return proc.returncode, json.loads((out / "intake.json").read_text(encoding="utf-8"))


def test_convert_leaves_validation_pending(tmp_path: Path) -> None:
    intake = json.loads((prepare(tmp_path) / "intake.json").read_text(encoding="utf-8"))
    assert {intake["validation"][k] for k in ("render", "quality_gate", "cross_check")} == {"PENDING"}


def test_complete_inputs_pass_and_match_schema(tmp_path: Path) -> None:
    rc, intake = apply_gates(prepare(tmp_path))
    assert rc == 0
    v = intake["validation"]
    assert (v["render"], v["quality_gate"], v["cross_check"], v["failures"]) == ("PASS", "PASS", "PASS", [])
    assert v["procedure_completeness"]["complete"] is True
    assert intake["sections"]["6_five_axes_summary"]["procedure"] == INTERVIEW["procedure"]
    assert intake["sections"]["3_purpose_excavator"]["true_purpose"] == "朝の報告をまとめる"
    Draft7Validator(json.loads(OUTPUT_SCHEMA.read_text(encoding="utf-8"))).validate(intake)


def test_phase_artifacts_render_and_handoff_to_notion_without_later_phases(tmp_path: Path) -> None:
    legacy = json.loads(SMOKE_MD.with_name("context.json").read_text(encoding="utf-8"))
    axes = {
        key: row["content"]
        for key, row in zip(("output_target", "info_source", "share_target", "true_problem", "knowledge_assets"),
                            legacy["five_axes"]["rows"])
    }
    axes["knowledge_assets"] = [axes["knowledge_assets"]]
    interview = {
        "filled_ratio": 1, "five_axes_complete": True, "unresolved": [], "needs_excavation": False,
        "abstract_answers": [],
        "five_axes": {key: legacy["five_axes"][key] for key in ("rows", "pipeline")},
        "intent_contract": legacy["five_axes"]["intent_contract"], "pending_probes": [],
        "qa_log": [{"qid": "Q01", "axis": "output", "question_text": "出力先は", "selected_option": "",
                    "raw_answer": axes["output_target"], "normalized_answer": axes["output_target"]}],
        "procedure": INTERVIEW["procedure"],
    }
    phase_inputs = {
        "kickoff": {"pattern": "A", "depth": "standard", "skill_name_hint": "test-intake",
                    "pain_ranking": [{"task": "集計", "frequency_per_week": 5, "minutes_per_run": 30}],
                    "initial_utterance": "集計手順を整理したい", "timestamp": "2026-12-15T09:45:00+09:00",
                    "qa_log": [{"question": "対象は", "answer": "報告の集計"}]},
        "assumption": {"surface_request": "集計をまとめたい",
                       "deep_candidates": [{"id": "D1", "label": "集計の確認", "reason": "転記に時間がかかる"}],
                       "user_picked": "D1", "confirmed_deep_problem": "報告準備に時間がかかる"},
        "profile": {"dimensions": [{"dim": row["name"], "value": row["value"], "confidence": row["confidence"]}
                                   for row in legacy["profile"]["dimensions"]], "vocabulary_tier": "expert"},
        "interview": interview, "purpose": PURPOSE,
        "options": {"selected_integrations": [{"id": "slack", "name": "Slack", "tier": "required"}], "rejected": []},
        "visuals": {"catalog_version": "1", "sections": {f"§{i}": [
            {"figure_id": f"figure-{i}", "type": "mermaid", "png_path": f"visuals/{i}.png"}
        ] for i in range(12)}},
        "summary": {"five_axes": axes, "approval_status": "approved"},
    }
    for name, value in phase_inputs.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "visuals").mkdir()
    pixel = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/8ioAAAAASUVORK5CYII=")
    for index in range(12):
        (tmp_path / "visuals" / f"{index}.png").write_bytes(pixel)
    (tmp_path / "summary.md").write_text("確認済み。朝の報告をまとめるために既存の入出力と手順を用いる。", encoding="utf-8")
    subprocess.run([sys.executable, str(SCRIPTS / "render-intake-final.py"), str(tmp_path)], check=True)
    shutil.copyfile(tmp_path / "intake-final.md", tmp_path / "intake.md")
    subprocess.run([sys.executable, str(SCRIPTS / "convert_md_to_json.py"),
                    str(tmp_path / "intake.md"), str(tmp_path / "intake.json")], check=True)
    rc, intake = apply_gates(tmp_path)
    assert rc == 0, intake["validation"]
    assert "publication" in intake
    assert not (tmp_path / "next-action.json").exists()
    assert not (tmp_path / "self-update.json").exists()
    rendered = tmp_path / "notion-blocks.json"
    subprocess.run([sys.executable, str(SCRIPTS / "render_notion_page.py"),
                    "--ctx", str(tmp_path / "intake.json"), "--out", str(rendered)], check=True)
    children = json.loads(rendered.read_text())["children"]
    assert sum(block["type"] == "heading_2" for block in children) == 12
    assert any(block["type"] == "code" for block in children)
    assert sum(block["type"] == "image" for block in children) == 12
    fidelity = PLUGIN_ROOT / "skills/assign-notion-fidelity-evaluator/scripts/validate-notion-fidelity.py"
    subprocess.run([sys.executable, str(fidelity), str(tmp_path / "intake.json"),
                    "--blocks", str(rendered)], check=True)
    intake_path = tmp_path / "intake.json"
    intact = intake_path.read_bytes()
    db = "12345678-1234-1234-1234-123456789abc"
    subprocess.run([sys.executable, str(SCRIPTS / "intake_publish_pipeline.py"),
                    "--intake", str(intake_path), "--database-id", db,
                    "--allow-create", "--dry-run"], check=True, cwd=tmp_path,
                   env={**os.environ, "INTAKE_NOTION_DATABASE_ID": db})
    assert not (tmp_path / "notion-publish-result.json").exists()
    intake["publication"]["sections"]["0. エグゼクティブサマリ"] = "変更後の本文"
    intake_path.write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, str(SCRIPTS / "render_notion_page.py"),
                    "--ctx", str(intake_path), "--out", str(rendered)], check=True)
    rejected = subprocess.run([sys.executable, str(fidelity), str(intake_path), "--blocks", str(rendered)], check=False)
    assert rejected.returncode != 0
    intake_path.write_bytes(intact)

    # 既に検査済みの出力があっても、入力が欠けた試行は FAIL に戻る。
    (tmp_path / "purpose.json").unlink()
    rc, intake = apply_gates(tmp_path)
    assert rc == 1 and intake["validation"]["quality_gate"] == "FAIL"
    assert any(failure["retry_phase"] == "P5" for failure in intake["validation"]["failures"])
    (tmp_path / "kickoff.json").unlink()
    missing = subprocess.run([sys.executable, str(SCRIPTS / "render-intake-final.py"), str(tmp_path)],
                             capture_output=True, text=True)
    assert missing.returncode == 1 and "retry_phase=P1" in missing.stderr


def test_output_schema_allows_existing_notion_target(tmp_path: Path) -> None:
    out = prepare(tmp_path)
    intake_path = out / "intake.json"
    intake = json.loads(intake_path.read_text(encoding="utf-8"))
    target = {"mode": "update", "page_id": "12345678-1234-1234-1234-123456789abc"}
    intake["notion_target"] = target
    intake_path.write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")

    rc, result = apply_gates(out)

    assert rc == 0
    assert result["notion_target"] == target
    assert result["validation"]["render"] == "PASS"
    assert result["validation"]["failures"] == []
    Draft7Validator(json.loads(OUTPUT_SCHEMA.read_text(encoding="utf-8"))).validate(result)


def test_output_schema_failure_is_recorded_after_other_gates_pass(tmp_path: Path) -> None:
    out = prepare(tmp_path)
    intake_path = out / "intake.json"
    intake = json.loads(intake_path.read_text(encoding="utf-8"))
    intake["integrations"] = "配列ではない値"
    intake_path.write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")

    rc, result = apply_gates(out)

    assert rc == 1
    validation = result["validation"]
    assert (validation["render"], validation["quality_gate"], validation["cross_check"]) == ("FAIL", "PASS", "PASS")
    failed, = validation["failures"]
    assert failed["where"] == "output_schema"
    assert failed["retry_phase"] == "P9"
    assert "integrations" in failed["reason"]


@pytest.mark.parametrize(
    ("interview", "purpose", "reason", "retry_phase"),
    [
        ({k: v for k, v in INTERVIEW.items() if k != "procedure"}, PURPOSE, "missing_procedure", "P4"),
        (INTERVIEW, None, "missing_purpose", "P5"),
        (
            {**INTERVIEW, "procedure": {"mode": "detailed", "steps": [
                {**INTERVIEW["procedure"]["steps"][0], "action": "理想的には自動化して効率化する"}]}},
            PURPOSE, "to_be_contamination_detected", "P4",
        ),
    ],
)
def test_missing_or_contaminated_input_fails_with_retry_phase(
    tmp_path: Path, interview, purpose, reason: str, retry_phase: str
) -> None:
    rc, intake = apply_gates(prepare(tmp_path, interview=interview, purpose=purpose))
    assert rc == 1
    v = intake["validation"]
    assert v["quality_gate"] == "FAIL"
    assert {"where": "quality_gate.procedure_gate", "reason": reason, "retry_phase": retry_phase} in v["failures"]
    assert all(f["retry_phase"] for f in v["failures"])


def test_missing_intake_md_is_usage_error(tmp_path: Path) -> None:
    proc = subprocess.run([sys.executable, str(GATES), str(tmp_path)],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 2


def test_render_accepts_complete_phase_artifacts_and_preserves_destination(tmp_path):
    context_path = SMOKE_MD.with_name("context.json")
    context = json.loads(context_path.read_text(encoding="utf-8"))
    consolidated = tmp_path / "consolidated"
    consolidated.mkdir()
    shutil.copyfile(context_path, consolidated / "context.json")
    phases = tmp_path / "phases"
    phases.mkdir()
    for name, value in context.items():
        filename = "intake.json" if name == "notion_target" else f"{name}.json"
        (phases / filename).write_text(json.dumps({name: value}, ensure_ascii=False), encoding="utf-8")
    for directory in (consolidated, phases):
        result = subprocess.run([sys.executable, str(SCRIPTS / "render-intake-final.py"), str(directory)],
                                check=False, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
    phase_output = (phases / "intake-final.md").read_bytes()
    assert phase_output == (consolidated / "intake-final.md").read_bytes()
    assert b"- **update**: weekly" in phase_output


def test_render_refuses_disagreement_with_kickoff_page_before_writing(tmp_path):
    source = SMOKE_MD.with_name("context.json").read_text(encoding="utf-8")
    (tmp_path / "context.json").write_text(source, encoding="utf-8")
    target = {"mode": "update", "page_id": "12345678-1234-1234-1234-123456789abc"}
    (tmp_path / "intake.json").write_text(json.dumps({"notion_target": target}), encoding="utf-8")
    result = subprocess.run([sys.executable, str(SCRIPTS / "render-intake-final.py"), str(tmp_path)],
                            check=False, capture_output=True, text=True)
    assert result.returncode != 0
    assert "context の notion_target が Phase 1 の intake.json と一致しない" in result.stderr
    assert not (tmp_path / "intake-final.md").exists()
