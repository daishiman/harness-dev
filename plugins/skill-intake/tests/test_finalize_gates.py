"""Phase 9 の record-finalize-gates.py が intake.json を検査し、結果を validation へ書き戻す契約
(run-intake-finalize の IN1・IN3・OUT2)。

intake.json は 2 経路から来る。context.json から build-intake-json.py が書く v2 の入力一式は
conftest.py の finalize_output が並べる (render → intake.md → build まで)。phase 成果物から
render-intake-final.py と convert_md_to_json.py が書く公開写しは
test_phase_artifacts_render_and_handoff_to_notion_without_later_phases が並べる。
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft7Validator, Draft202012Validator

from conftest import INTERVIEW, SCRIPTS, publication_copy, run_script, write_phase_artifacts, write_request


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
GATES = PLUGIN_ROOT / "skills" / "run-intake-finalize" / "scripts" / "record-finalize-gates.py"
OUTPUT_SCHEMA = PLUGIN_ROOT / "skills" / "run-intake-finalize" / "schemas" / "output.schema.json"
SMOKE_MD = PLUGIN_ROOT / "fixtures" / "intake-final-smoke" / "intake-final.md"
def read_intake(out: Path) -> dict:
    return json.loads((out / "intake.json").read_text(encoding="utf-8"))


def edit_intake(out: Path, change) -> None:
    """build の後で intake.json を書き換える (build を経ずに手で直された intake.json を模す)。"""
    intake = read_intake(out)
    change(intake)
    (out / "intake.json").write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")


def apply_gates(out: Path) -> tuple[int, dict]:
    proc = subprocess.run([sys.executable, str(GATES), str(out)],
                          capture_output=True, text=True, check=False)
    return proc.returncode, read_intake(out)


@pytest.mark.parametrize("change", ["replace", "remove"])
def test_publication_copy_checks_the_structured_techniques_against_purpose(tmp_path: Path, change: str) -> None:
    converted = publication_copy(write_phase_artifacts(tmp_path))
    assert converted.returncode == 0, converted.stderr
    assert apply_gates(tmp_path)[0] == 0
    def edit_techniques(intake: dict) -> None:
        section = intake["sections"]["3_purpose_excavator"]
        if change == "remove":
            del section["techniques_used"]
        else:
            section["techniques_used"] = ["pain_story"]

    edit_intake(tmp_path, edit_techniques)
    result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPTS / "validate_intake_schema.py"),
                             str(tmp_path / "intake.json")], capture_output=True, text=True, check=False)
    assert result.returncode == 1, result.stderr
    assert "excavation_techniques_match_purpose" in result.stderr


def test_built_intake_passes_every_gate_and_only_validation_changes(finalize_output) -> None:
    out = finalize_output()
    before = read_intake(out)
    rc, intake = apply_gates(out)
    assert rc == 0
    v = intake["validation"]
    assert (v["render"], v["quality_gate"], v["cross_check"], v["failures"]) == ("PASS", "PASS", "PASS", [])
    assert v["procedure_completeness"]["complete"] is True
    assert {k: x for k, x in intake.items() if k != "validation"} == {k: x for k, x in before.items() if k != "validation"}
    Draft202012Validator(json.loads(OUTPUT_SCHEMA.read_text(encoding="utf-8"))).validate(intake)
    published = subprocess.run([sys.executable, str(SCRIPTS / "validate_intake_schema.py"), str(out / "intake.json")],
                               capture_output=True, text=True, check=False)
    assert published.returncode == 0, published.stderr


def test_phase_artifacts_render_and_handoff_to_notion_without_later_phases(tmp_path: Path) -> None:
    converted = publication_copy(write_phase_artifacts(tmp_path))
    assert converted.returncode == 0, converted.stderr
    rc, intake = apply_gates(tmp_path)
    assert rc == 0, intake["validation"]
    assert "publication" in intake
    # intake-request.json が無い (Notion の指定なし) ので、組み立て表の規則どおり新規作成になる。
    assert intake["notion_target"] == {"mode": "create-explicit", "source": "explicit_create",
                                       "require_update": False, "allow_create": True}
    # 公開前の hook と同じ検査 (公開写しは output.schema.json と v2 の notion_target の形) を通る。
    published = subprocess.run([sys.executable, str(SCRIPTS / "validate_intake_schema.py"), str(tmp_path / "intake.json")],
                               capture_output=True, text=True, check=False)
    assert published.returncode == 0, published.stderr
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
    report_schema = json.loads((fidelity.parents[1] / "schemas/output.schema.json").read_text(encoding="utf-8"))
    report = json.loads((tmp_path / "fidelity-report.json").read_text(encoding="utf-8"))
    Draft7Validator(report_schema).validate(report)
    assert (report["verdict"], len(report["sections"])) == ("pass", 1)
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
    assert rejected.returncode == 2
    report = json.loads((tmp_path / "fidelity-report.json").read_text(encoding="utf-8"))
    Draft7Validator(report_schema).validate(report)
    assert (report["verdict"], report["forced_fail"], len(report["sections"][0]["warnings"])) == ("fail", True, 1)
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


# P9 より後の phase が書く成果物。P10 (公開) の notion-*、P11 の next-action.json、P12 の self-update.json。
LATER_PHASE_ARTIFACTS = ("notion-log.json", "notion-publish-result.json", "next-action.json", "self-update.json")


def _phase9_outputs(out: Path) -> dict[str, bytes]:
    return {name: (out / name).read_bytes() for name in ("intake-final.md", "intake.md", "intake.json")}


@pytest.mark.parametrize("route", ["phase-artifacts", "context"])
def test_phase9_does_not_read_later_phase_artifacts(tmp_path: Path, finalize_output, route: str) -> None:
    """P9 の成果物は P1〜P8 の成果物 (と context.json) だけで決まり、後の phase の成果物を読まない。

    依存は前から後ろへの一方向で、P9 が渡すのは公開前の検査を通る intake.json だけ。後の phase の
    成果物が読めない JSON で残っていても、P9 をやり直した結果は 1 byte も変わらない。
    """
    if route == "phase-artifacts":
        out = write_phase_artifacts(tmp_path)

        def phase9() -> None:
            assert publication_copy(out).returncode == 0
            assert apply_gates(out)[0] == 0
    else:
        out = finalize_output()

        def phase9() -> None:
            assert run_script(SCRIPTS / "render-intake-final.py", out).returncode == 0
            shutil.copyfile(out / "intake-final.md", out / "intake.md")
            assert run_script(SCRIPTS / "build-intake-json.py", out).returncode == 0
            assert apply_gates(out)[0] == 0
    phase9()
    before = _phase9_outputs(out)
    for name in LATER_PHASE_ARTIFACTS:
        (out / name).write_text("{", encoding="utf-8")
    phase9()
    assert _phase9_outputs(out) == before


PAGE = "12345678-1234-1234-1234-123456789abc"


def _convert(out: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / "convert_md_to_json.py"),
                           str(out / "intake.md"), str(out / "intake.json")], capture_output=True, text=True, check=False)


@pytest.mark.parametrize("requested, expected", [
    ({"page_url": f"https://www.notion.so/team/Intake-{PAGE.replace('-', '')}"},
     {"mode": "update", "page_id": PAGE, "source": "url", "require_update": True, "allow_create": False}),
    ({"page_id": PAGE.replace("-", ""), "database_id": "db-1"},
     {"mode": "update", "page_id": PAGE, "source": "arg", "require_update": True, "allow_create": False,
      "database_id": "db-1"}),
    ({"database_id": "db-1"},
     {"mode": "create-explicit", "source": "explicit_create", "require_update": False, "allow_create": True,
      "database_id": "db-1"}),
], ids=["page-url", "page-id-and-db", "db-only"])
def test_phase_copy_derives_notion_target_from_the_request(tmp_path: Path, requested, expected) -> None:
    """公開写しの notion_target は intake-request.json から組み立て表 (source-map) の規則で決まる。"""
    out = write_phase_artifacts(tmp_path)
    write_request(out, requested)
    converted = publication_copy(out)
    assert converted.returncode == 0, converted.stderr
    assert read_intake(out)["notion_target"] == expected
    rc, intake = apply_gates(out)
    assert rc == 0, intake["validation"]


@pytest.mark.parametrize("requested, existing", [
    ({"page_id": "not-a-page"}, None),
    ({"page_id": PAGE, "page_url": "https://www.notion.so/ffffffffffffffffffffffffffffffff"}, None),
    (None, {"mode": "update", "page_id": PAGE, "source": "arg", "require_update": True, "allow_create": False}),
], ids=["unreadable-page", "two-pages", "existing-target-differs"])
def test_phase_copy_with_an_unclear_notion_target_goes_back_to_p1(tmp_path: Path, requested, existing) -> None:
    """公開先の指定が読めない・食い違うときは intake.json を書かずに P1 へ戻す (利用者に確かめ直す)。"""
    out = write_phase_artifacts(tmp_path)
    if requested is not None:
        write_request(out, requested)
    before = json.dumps({"notion_target": existing}) if existing else None
    if before:
        (out / "intake.json").write_text(before, encoding="utf-8")
    converted = publication_copy(out)
    assert converted.returncode == 2
    assert "retry_phase=P1" in converted.stderr
    assert (out / "intake.json").read_text(encoding="utf-8") == before if before else not (out / "intake.json").exists()


def test_context_route_writes_no_publication_copy_and_convert_refuses_it(finalize_output) -> None:
    """context.json の経路では render が公開候補を書かず、convert も context.json の隣では変換しない。"""
    out = finalize_output(build_intake=False)
    assert not (out / "intake-publication.json").exists()
    converted = _convert(out)
    assert converted.returncode == 2
    assert "build-intake-json.py" in converted.stderr
    assert not (out / "intake.json").exists()


def test_gates_refuse_a_publication_copy_beside_context_json(tmp_path: Path) -> None:
    out = write_phase_artifacts(tmp_path)
    assert publication_copy(out).returncode == 0
    shutil.copyfile(SMOKE_MD.with_name("context.json"), out / "context.json")
    before = (out / "intake.json").read_bytes()
    proc = subprocess.run([sys.executable, str(GATES), str(out)], capture_output=True, text=True, check=False)
    assert proc.returncode == 2
    assert "build-intake-json.py" in proc.stderr
    assert (out / "intake.json").read_bytes() == before


def test_gates_fail_render_when_intake_md_changed_after_convert(tmp_path: Path) -> None:
    """publication.markdown_sha256 が今の intake.md と違えば render を FAIL にして P9 へ戻す。"""
    out = write_phase_artifacts(tmp_path)
    assert publication_copy(out).returncode == 0
    with (out / "intake.md").open("a", encoding="utf-8") as handle:
        handle.write("\n追記\n")
    rc, intake = apply_gates(out)
    assert rc == 1
    assert intake["validation"]["render"] == "FAIL"
    assert any(f["where"] == "render" and f["retry_phase"] == "P9" for f in intake["validation"]["failures"])


@pytest.mark.parametrize("artifact", ["purpose.json", "interview.json"])
def test_gates_fail_render_when_a_phase_artifact_changed_after_render(tmp_path: Path, artifact: str) -> None:
    """render の後に本文に載る成果物 (purpose.json の目的、interview.json の未解決事項) を直してから gates を
    走らせても PASS にしない。Notion の本文 (publication) は render のときの成果物から作られているので、
    そのまま写すと本文は古い目的のまま引き渡しの §3 だけが新しくなる。"""
    out = write_phase_artifacts(tmp_path)
    assert publication_copy(out).returncode == 0
    payload = json.loads((out / artifact).read_text(encoding="utf-8"))
    if artifact == "purpose.json":
        payload["true_purpose"]["verb_object"] = "render の後に言い直した目的"
    else:
        payload["unresolved"] = ["render の後に見つかった未解決事項"]
    (out / artifact).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    rc, intake = apply_gates(out)
    assert rc == 1
    assert intake["validation"]["render"] == "FAIL"
    assert any(f["where"] == "render" and f["retry_phase"] == "P9" and "組み直した公開候補と違う" in f["reason"]
               for f in intake["validation"]["failures"])

    # render からやり直せば、同じ成果物で本文と引き渡しがそろい、PASS に戻る。
    assert publication_copy(out).returncode == 0
    rc, intake = apply_gates(out)
    assert rc == 0, intake["validation"]
    if artifact == "purpose.json":
        assert intake["sections"]["3_purpose_excavator"]["true_purpose"] == "render の後に言い直した目的"
        assert "render の後に言い直した目的" in intake["publication"]["sections"]["3. 本質的な目的"]
    else:
        assert "render の後に見つかった未解決事項" in intake["publication"]["sections"]["8. 未解決事項"]


def test_gates_copy_a_procedure_changed_after_render_because_the_body_does_not_show_it(tmp_path: Path) -> None:
    """procedure は Notion の本文に載らない (引き渡しの sections.6 にだけ写す) ので、render の後に procedure だけを
    直しても本文と食い違う箇所はない。組み直しの照合はこれを止めず、今の procedure を写す。"""
    out = write_phase_artifacts(tmp_path)
    assert publication_copy(out).returncode == 0
    payload = json.loads((out / "interview.json").read_text(encoding="utf-8"))
    action = payload["procedure"]["steps"][0]["action"] + " (render の後に直した)"
    payload["procedure"]["steps"][0]["action"] = action
    (out / "interview.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    rc, intake = apply_gates(out)
    assert rc == 0, intake["validation"]
    assert intake["sections"]["6_five_axes_summary"]["procedure"]["steps"][0]["action"] == action


def test_legacy_publication_forms_are_refused(tmp_path: Path) -> None:
    """legacy_context の公開候補は convert が、legacy_publication だけの写しは gates が断る (今の Phase 9 は作らない)。"""
    out = write_phase_artifacts(tmp_path)
    assert publication_copy(out).returncode == 0
    payload = json.loads((out / "intake-publication.json").read_text(encoding="utf-8"))
    (out / "intake-publication.json").write_text(json.dumps(
        {"markdown_sha256": payload["markdown_sha256"], "legacy_context": {}}), encoding="utf-8")
    converted = _convert(out)
    assert converted.returncode == 2 and "legacy_context" in converted.stderr
    intake = read_intake(out)
    intake["legacy_publication"] = {"markdown_sha256": intake.pop("publication")["markdown_sha256"], "legacy_context": {}}
    (out / "intake.json").write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run([sys.executable, str(GATES), str(out)], capture_output=True, text=True, check=False)
    assert proc.returncode == 2 and "legacy_publication" in proc.stderr


def test_existing_notion_target_passes(finalize_output) -> None:
    target = {"mode": "update", "page_id": "12345678-1234-1234-1234-123456789abc"}
    out = finalize_output(mutate=lambda c: c.update(notion_target=target), request={"page_id": target["page_id"]})
    rc, result = apply_gates(out)
    assert rc == 0, result["validation"]["failures"]
    assert result["notion_target"] == target


def test_v2_schema_violation_is_recorded_after_other_gates_pass(finalize_output) -> None:
    out = finalize_output()
    edit_intake(out, lambda i: i["sections"]["8_open_questions"].update(blocking_count=1))
    rc, result = apply_gates(out)
    assert rc == 1
    validation = result["validation"]
    assert (validation["render"], validation["quality_gate"], validation["cross_check"]) == ("FAIL", "PASS", "PASS")
    failed, = validation["failures"]
    assert (failed["where"], failed["retry_phase"]) == ("intake_schema", "P9")
    assert "8_open_questions.blocking_count" in failed["reason"]


def _drop_procedure(intake: dict) -> None:
    del intake["sections"]["6_five_axes_summary"]["procedure"]


def _drop_true_purpose(intake: dict) -> None:
    # quality_gate.py は §3 が無いと §6 の real_problem へ落ちて探すので、両方を空にする。
    del intake["sections"]["3_purpose_excavator"]["true_purpose"]
    for axis in intake["sections"]["6_five_axes_summary"]["axes"]:
        if axis["axis_id"] == "real_problem":
            axis["answer"] = ""


@pytest.mark.parametrize(
    ("change", "reason", "retry_phase"),
    [(_drop_procedure, "missing_procedure", "P4"), (_drop_true_purpose, "missing_purpose", "P5")],
)
def test_intake_missing_procedure_or_purpose_fails_with_retry_phase(
    finalize_output, change, reason: str, retry_phase: str
) -> None:
    out = finalize_output()
    edit_intake(out, change)
    rc, intake = apply_gates(out)
    assert rc == 1
    v = intake["validation"]
    assert v["quality_gate"] == "FAIL"
    assert {"where": "quality_gate.procedure_gate", "reason": reason, "retry_phase": retry_phase} in v["failures"]
    assert all(f["retry_phase"] for f in v["failures"])


def test_contaminated_procedure_from_the_interview_fails_quality_gate(finalize_output) -> None:
    interview = copy.deepcopy(INTERVIEW)
    interview["procedure"]["steps"][0]["action"] = "理想的には自動化して効率化する"
    rc, intake = apply_gates(finalize_output(interview=interview))
    assert rc == 1
    v = intake["validation"]
    assert v["quality_gate"] == "FAIL"
    assert {"where": "quality_gate.procedure_gate", "reason": "to_be_contamination_detected",
            "retry_phase": "P4"} in v["failures"]


def _load_gates_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("record_finalize_gates", GATES)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_procedure_check_that_cannot_run_fails_quality_gate(finalize_output, monkeypatch) -> None:
    """手順検査の script が走らないとき、quality_gate.py が通っても validation.quality_gate は FAIL。"""
    gates = _load_gates_module()
    real_run_script = gates.run_script

    def broken_procedure_check(name, *args):
        if name == "validate-procedure-completeness.py":
            return 3, {}, "crashed"
        return real_run_script(name, *args)

    monkeypatch.setattr(gates, "run_script", broken_procedure_check)
    out = finalize_output()
    rc = gates.main([str(out)])
    v = read_intake(out)["validation"]
    assert rc == 1
    assert v["quality_gate"] == "FAIL"
    assert {"where": "validate-procedure-completeness", "reason": "crashed", "retry_phase": "P4"} in v["failures"]


def test_missing_intake_md_is_usage_error(tmp_path: Path) -> None:
    proc = subprocess.run([sys.executable, str(GATES), str(tmp_path)],
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 2


def test_intake_not_built_by_the_builder_is_refused_unchanged(finalize_output) -> None:
    """v2 でも公開写しでもない intake.json (render を経ない convert_md_to_json.py の出力など) は
    検査せず、書き換えもしない。"""
    out = finalize_output(build_intake=False)
    legacy = json.dumps({"skill_name_hint": "x", "sections": {}, "validation": {"render": "PENDING"}})
    (out / "intake.json").write_text(legacy, encoding="utf-8")
    proc = subprocess.run([sys.executable, str(GATES), str(out)], capture_output=True, text=True, check=False)
    assert proc.returncode == 2
    assert "build-intake-json.py" in proc.stderr
    assert (out / "intake.json").read_text(encoding="utf-8") == legacy


def _render(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / "render-intake-final.py"), *args],
                          check=False, capture_output=True, text=True)


def test_render_is_bit_identical_for_the_same_context(tmp_path):
    """IN2: 同じ context.json からは何度 render しても同じ bytes になる。"""
    context_path = SMOKE_MD.with_name("context.json")
    outputs = []
    for name in ("first", "second"):
        directory = tmp_path / name
        directory.mkdir()
        shutil.copyfile(context_path, directory / "context.json")
        result = _render(str(directory))
        assert result.returncode == 0, result.stderr
        outputs.append((directory / "intake-final.md").read_bytes())
    assert outputs[0] == outputs[1]
    assert b"- **update**: weekly" in outputs[0]


def test_phase_artifact_route_is_bit_identical_for_the_same_inputs(tmp_path):
    """IN2 (phase 成果物の経路): 同じ phase 成果物からは、render → cp → convert → gates を何度通しても、
    別のディレクトリで通しても、intake.md・公開候補・素材台帳・intake.json が同じ bytes になる。"""
    names = ("intake.md", "intake-publication.json", "notion-manifest.json", "intake.json")

    def run(out: Path) -> dict[str, bytes]:
        converted = publication_copy(out)
        assert converted.returncode == 0, converted.stderr
        rc, intake = apply_gates(out)
        assert rc == 0, intake["validation"]
        return {name: (out / name).read_bytes() for name in names}

    first_dir = write_phase_artifacts(tmp_path / "first")
    first = run(first_dir)
    rerun = run(first_dir)
    other = run(write_phase_artifacts(tmp_path / "second"))
    assert rerun == first
    assert other == first


def test_render_refuses_per_phase_files_without_context(tmp_path):
    """context.json が無いとき、context の項目ごとに分けた JSON を寄せ集めて埋めることはしない。
    phase 成果物の経路として読み、Phase 1 の kickoff.json が無いので P1 へ差し戻す。"""
    context = json.loads(SMOKE_MD.with_name("context.json").read_text(encoding="utf-8"))
    for name, value in context.items():
        filename = "intake.json" if name == "notion_target" else f"{name}.json"
        (tmp_path / filename).write_text(json.dumps({name: value}, ensure_ascii=False), encoding="utf-8")
    result = _render(str(tmp_path))
    assert result.returncode == 1
    assert "retry_phase=P1" in result.stderr
    assert not (tmp_path / "intake-final.md").exists()


def test_render_writes_a_candidate_from_an_explicit_context(tmp_path):
    """改訂候補は --context と --out で正本とは別のファイルへ書き、正本の intake-final.md は作らない。"""
    candidate = tmp_path / "context-revision-1.json"
    shutil.copyfile(SMOKE_MD.with_name("context.json"), candidate)
    result = _render(str(tmp_path), "--context", str(candidate), "--out", str(tmp_path / "intake-revision-1.md"))
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "intake-revision-1.md").is_file()
    assert not (tmp_path / "intake-final.md").exists()


def test_render_reports_schema_mismatch_without_writing(tmp_path):
    context = json.loads(SMOKE_MD.with_name("context.json").read_text(encoding="utf-8"))
    del context["purpose"]
    (tmp_path / "context.json").write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
    result = _render(str(tmp_path))
    assert result.returncode == 1
    assert "intake-final-schema.json に合わない" in result.stderr
    assert not (tmp_path / "intake-final.md").exists()


def test_render_refuses_disagreement_with_previous_intake_before_writing(tmp_path):
    source = SMOKE_MD.with_name("context.json").read_text(encoding="utf-8")
    (tmp_path / "context.json").write_text(source, encoding="utf-8")
    target = {"mode": "update", "page_id": "12345678-1234-1234-1234-123456789abc"}
    (tmp_path / "intake.json").write_text(json.dumps({"notion_target": target}), encoding="utf-8")
    result = _render(str(tmp_path))
    assert result.returncode == 1
    assert "context の notion_target が前回の intake.json と一致しない" in result.stderr
    assert not (tmp_path / "intake-final.md").exists()
