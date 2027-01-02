"""Phase 9 の build-intake-json.py が context.json から v2 intake.json を決まった規則で写し、
写せない値・phase 成果物との食い違いでは何も書かずに止まる契約 (run-intake-finalize の IN2・OUT1)。"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest
import yaml

from conftest import INTERVIEW, SCRIPTS, build, finalize_context, purpose_for, run_script  # noqa: E402  (tests/ は pytest が sys.path に置く)


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SOURCE_MAP = PLUGIN_ROOT / "references" / "intake-final-source-map.yaml"
SKIP_MARK = "skip:needs_excavation=false"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(out: Path, name: str = "intake.json") -> dict:
    return json.loads((out / name).read_text(encoding="utf-8"))


def test_built_intake_passes_the_v2_validator_and_is_deterministic(finalize_output) -> None:
    out = finalize_output()
    first = (out / "intake.json").read_bytes()
    assert build(out).returncode == 0
    assert (out / "intake.json").read_bytes() == first

    checked = run_script(SCRIPTS / "validate_intake_schema.py", out / "intake.json")
    assert checked.returncode == 0, checked.stdout + checked.stderr

    intake = read(out)
    context = read(out, "context.json")
    sections = intake["sections"]
    assert list(sections) == [
        "0_executive_summary", "1_assumption_challenger", "2_user_profile", "3_purpose_excavator",
        "4_option_presenter", "5_visualizer", "6_five_axes_summary", "7_design_decisions",
        "8_open_questions", "9_handoff_contract", "10_self_updater", "11_artifact_index",
    ]
    assert sections["3_purpose_excavator"]["true_purpose"] == context["purpose"]["true_purpose"]
    assert sections["6_five_axes_summary"]["procedure"] == read(out, "interview.json")["procedure"]
    assert sections["0_executive_summary"]["handoff_mode"] == sections["9_handoff_contract"]["recommended_next"]["mode"]
    assert {intake["validation"][k] for k in ("render", "quality_gate", "cross_check")} == {"PENDING"}


def test_publish_and_question_bank_read_what_they_need(finalize_output) -> None:
    """P10 は notion_db_properties を、exitHook は §10 の question_bank_additions を intake.json から読む。"""
    out = finalize_output()
    intake = read(out)
    context = read(out, "context.json")
    assert intake["notion_db_properties"] == context["notion_db_properties"]
    assert intake["notion_target"] == context["notion_target"]

    qb = _load("update_question_bank", "update_question_bank.py")
    derived = qb.derive_candidates(intake, "info-collector-agent")
    assert [q["text"] for q in derived["questions"]] == [
        a["question"] for a in context["self_update"]["question_bank_additions"]]


def test_skip_path_records_the_marker_and_the_skipped_purpose_producer(finalize_output) -> None:
    def skip(context: dict) -> None:
        context["purpose"]["techniques_used_str"] = SKIP_MARK

    interview = {**INTERVIEW, "needs_excavation": False, "abstract_answers": []}
    out = finalize_output(mutate=skip, interview=interview, build_intake=False)
    purpose = read(out, "purpose.json")
    purpose["techniques_used"] = [SKIP_MARK]
    (out / "purpose.json").write_text(json.dumps(purpose, ensure_ascii=False), encoding="utf-8")

    assert build(out).returncode == 0
    intake = read(out)
    assert intake["sections"]["3_purpose_excavator"]["techniques_used"] == [SKIP_MARK]
    purpose_row, = [a for a in intake["sections"]["11_artifact_index"]["artifacts"] if a["path"] == "purpose.json"]
    assert purpose_row["generator_component"] == "script:skills/run-skill-intake/scripts/build-skipped-purpose.py"

    # 深掘りが要ると判定された interview で SKIP 印を使うと、cross-field rule で止まる。
    (out / "interview.json").write_text(json.dumps({**interview, "needs_excavation": True}), encoding="utf-8")
    (out / "intake.json").unlink()
    failed = build(out)
    assert failed.returncode == 1
    assert "cross-field rule" in failed.stderr
    assert not (out / "intake.json").exists()


def _drop_figure_lines(context: dict) -> None:
    entry = context["figures"]["entries"][0]
    entry["mermaid"] = "\n".join(entry["mermaid"].splitlines()[:3])


def _block_question(context: dict) -> None:
    context["open_questions"][0]["blocking"] = True


def _two_adopted(context: dict) -> None:
    for option in context["options"]["groups"][0]["options"]:
        option["adopted"] = True


def _drift_purpose(context: dict) -> None:
    context["purpose"]["techniques_used_str"] = "5whys"


def _claim_applied(context: dict) -> None:
    context["self_update"]["candidates_applied"] = 3


def _list_missing_file(context: dict) -> None:
    context["artifacts"]["files"].append({"path": "next-action.json", "description": "P11 の推奨"})


def _list_unknown_file(context: dict) -> None:
    context["artifacts"]["files"].append({"path": "figures.md", "description": "旧名"})


def _mismatched_mode(context: dict) -> None:
    context["handoff"]["recommended_mode"] = "standard"


def _drift_problem_property(context: dict) -> None:
    context["notion_db_properties"]["真の課題"] = "5軸の真の課題とは別の言い方"


def _drift_option_property(context: dict) -> None:
    context["notion_db_properties"]["テーマ抽出"] = "T1 静的シード"


def _two_candidates(context: dict) -> None:
    candidates = context["assumption"]["candidates"]
    candidates.remove(next(d for d in reversed(candidates) if not d["adopted"]))


def _no_adopted_candidate(context: dict) -> None:
    # 3 候補をすべて退けて先送りにした assumption.json を写した場合
    for d in context["assumption"]["candidates"]:
        d["adopted"] = False


def _unknown_technique(context: dict) -> None:
    # purpose.json も同じ値になる (finalize_output は mutate のあとの context から purpose.json を作る)
    context["purpose"]["techniques_used_str"] = "5whys → brainstorm"


def _drift_summary_purpose(context: dict) -> None:
    context["executive_summary"]["true_purpose"] = "目的を別の言い方で書いた一文で、purpose の値と食い違う"


@pytest.mark.parametrize(
    ("kwargs", "retry_phase", "needle"),
    [
        ({"interview": None}, "P4", "interview.json が無い"),
        ({"purpose": None}, "P5", "purpose.json が無い"),
        ({"summary": None}, "P8", "summary.json が無い"),
        ({"summary": {"approval_status": "revision_requested"}}, "P8", "approval_status"),
        # 図は Phase 9 が context から作るので、規則に合わなければ作り直し (P9)
        ({"mutate": _drop_figure_lines}, "P9", "nodes_7_plus_minus_2"),
        # v2 の §1 は D1-D3 の 3 件ちょうど。足りない候補は作らずに P2 へ戻す
        ({"mutate": _two_candidates}, "P2", "assumption.candidates"),
        ({"mutate": _no_adopted_candidate}, "P2", "adopted:true が 0 件"),
        ({"mutate": _unknown_technique}, "P5", "brainstorm"),
        ({"mutate": _block_question}, "P4", "blocking:true"),
        # 採用の一意性は render も確かめるので、render のあとで context.json を書き換えた場合を作る。
        ({"after_render": _two_adopted}, "P6", "adopted:true"),
        # purpose.json は変えずに context だけを書き換え、二つが食い違う状態を作る。
        ({"mutate": _drift_purpose, "purpose": purpose_for(finalize_context())}, "P9", "techniques_used_str"),
        ({"mutate": _claim_applied}, "P9", "candidates_applied"),
        ({"mutate": _list_missing_file}, "P9", "next-action.json"),
        ({"mutate": _list_unknown_file}, "P9", "figures.md"),
        ({"mutate": _mismatched_mode}, "P9", "executive_summary.handoff_mode"),
        # derived の項目は組み立て済みの context から決まる値と照らす
        ({"mutate": _drift_problem_property}, "P9", "notion_db_properties.真の課題"),
        ({"mutate": _drift_option_property}, "P9", "notion_db_properties.テーマ抽出"),
        ({"mutate": _drift_summary_purpose}, "P9", "executive_summary.true_purpose"),
    ],
)
def test_unmappable_input_fails_with_retry_phase_and_writes_nothing(
    finalize_output, kwargs: dict, retry_phase: str, needle: str
) -> None:
    kwargs = dict(kwargs)  # parametrize の dict を書き換えない
    after_render = kwargs.pop("after_render", None)
    out = finalize_output(build_intake=False, **kwargs)
    if after_render is not None:
        context = read(out, "context.json")
        after_render(context)
        (out / "context.json").write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
    result = build(out)
    assert result.returncode == 1
    lines = [line for line in result.stderr.splitlines() if line.startswith("  - [")]
    assert any(line.startswith(f"  - [{retry_phase}]") and needle in line for line in lines), result.stderr
    assert not (out / "intake.json").exists()


def test_notion_target_that_disagrees_with_the_previous_build_is_refused(finalize_output) -> None:
    """改訂では前回の intake.json の notion_target を変えない。"""
    out = finalize_output(build_intake=False)
    target = {"mode": "update", "page_id": "12345678-1234-1234-1234-123456789abc"}
    (out / "intake.json").write_text(json.dumps({"notion_target": target}), encoding="utf-8")
    result = build(out)
    assert result.returncode == 1
    assert "notion_target" in result.stderr
    assert read(out) == {"notion_target": target}


PAGE_HEX = "35195d6503b781788e31f59b4e05e705"
PAGE_UUID = "35195d65-03b7-8178-8e31-f59b4e05e705"
CREATE = {"mode": "create-explicit", "source": "explicit_create", "require_update": False, "allow_create": True}
UPDATE = {"mode": "update", "page_id": PAGE_HEX, "source": "url", "require_update": True, "allow_create": False}


def test_missing_request_means_no_notion_target(finalize_output) -> None:
    """intake-request.json が無いときは指定なし (null) と同じ規則で照らす。"""
    out = finalize_output(build_intake=False, mutate=lambda c: c.update(notion_target=dict(UPDATE)))
    (out / "intake-request.json").unlink(missing_ok=True)
    result = build(out)
    assert result.returncode == 1
    assert any(line.startswith("  - [P9]") and "create-explicit" in line
               for line in result.stderr.splitlines()), result.stderr
    assert not (out / "intake.json").exists()


@pytest.mark.parametrize(
    ("requested", "target", "retry_phase", "needle"),
    [
        (None, CREATE, None, None),
        ({"database_id": "db-1"}, {**CREATE, "database_id": "db-1"}, None, None),
        ({"page_url": f"https://www.notion.so/ws/Title-{PAGE_HEX}?pvs=4"}, UPDATE, None, None),
        ({"page_id": PAGE_UUID}, UPDATE, None, None),
        # 指定した page を作り直す側へ倒さない
        ({"page_url": f"https://www.notion.so/ws/Title-{PAGE_HEX}"}, CREATE, "P9", "mode が update でない"),
        ({"page_id": "12345678-1234-1234-1234-123456789abc"}, UPDATE, "P9", "指定した page と違う"),
        (None, UPDATE, "P9", "create-explicit"),
        ({"database_id": "db-1"}, {**CREATE, "database_id": "db-2"}, "P9", "指定した DB と違う"),
        ({"page_url": "https://example.com/no-page-here"}, UPDATE, "P1", "取り出せない"),
    ],
)
def test_notion_target_follows_the_phase1_request(
    finalize_output, requested, target, retry_phase, needle
) -> None:
    """context.notion_target は Phase 1 より前に置く intake-request.json の指定から決まる (source-map の規則)。"""
    out = finalize_output(build_intake=False, mutate=lambda c: c.update(notion_target=dict(target)))
    request = {"schema_version": "1.0.0", "status": "request-snapshot", "initial_utterance": "依頼",
               "notion_target": requested, "workflow_manifest_sha256": "0" * 64}
    (out / "intake-request.json").write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    result = build(out)
    if retry_phase is None:
        assert result.returncode == 0, result.stderr
        assert read(out)["notion_target"] == target
        return
    assert result.returncode == 1
    assert any(line.startswith(f"  - [{retry_phase}]") and needle in line
               for line in result.stderr.splitlines()), result.stderr
    assert not (out / "intake.json").exists()


def test_usage_errors_exit_2(tmp_path: Path) -> None:
    assert run_script(SCRIPTS / "build-intake-json.py").returncode == 2
    assert run_script(SCRIPTS / "build-intake-json.py", tmp_path, "--no-such-flag").returncode == 2
    assert run_script(SCRIPTS / "build-intake-json.py", tmp_path / "missing").returncode == 2


def _revise_purpose(context: dict) -> None:
    context["purpose"]["true_purpose"] = "改訂で言い直した目的を、公開の前に確かめるための一文"
    # derived の項目は source-map の規則で作り直す (revise の P4)
    context["executive_summary"]["true_purpose"] = context["purpose"]["true_purpose"]


def test_revision_takes_the_approved_purpose_over_the_phase5_record(finalize_output) -> None:
    """改訂で目的文を言い直しても、--revision なら Phase 5 の purpose.json と照らさずに写す。技法は元のまま。"""
    original = purpose_for(finalize_context())
    out = finalize_output(build_intake=False, mutate=_revise_purpose, purpose=original)
    refused = build(out)
    assert refused.returncode == 1
    assert "[P9]" in refused.stderr and "true_purpose" in refused.stderr
    assert not (out / "intake.json").exists()

    revised = run_script(SCRIPTS / "build-intake-json.py", out, "--revision")
    assert revised.returncode == 0, revised.stderr
    section = read(out)["sections"]["3_purpose_excavator"]
    assert section["true_purpose"] == "改訂で言い直した目的を、公開の前に確かめるための一文"
    assert section["techniques_used"] == original["techniques_used"]


@pytest.mark.parametrize(
    "techniques",
    [
        "5whys",  # 脱落
        "reverse_brief → 5whys → tacit_extraction → magic_wand → jtbd",  # 追加
        "5whys → reverse_brief → tacit_extraction → magic_wand",  # 入れ替え
    ],
)
def test_revision_that_rewrites_the_technique_record_returns_to_p5(finalize_output, techniques: str) -> None:
    """techniques_used は P5 で使った技法の履歴。改訂で書き換える候補は --revision でも P5 へ戻して何も書かない。"""
    original = purpose_for(finalize_context())
    assert " → ".join(original["techniques_used"]) != techniques

    def mutate(context: dict) -> None:
        _revise_purpose(context)
        context["purpose"]["techniques_used_str"] = techniques

    out = finalize_output(build_intake=False, mutate=mutate, purpose=original)
    revised = run_script(SCRIPTS / "build-intake-json.py", out, "--revision")
    assert revised.returncode == 1
    assert any(line.startswith("  - [P5]") and "techniques_used" in line and "P5 をやり直して" in line
               for line in revised.stderr.splitlines()), revised.stderr
    assert not (out / "intake.json").exists()


def test_revision_does_not_recount_against_the_bank_already_applied(
    finalize_output, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """元の run が --apply した後の bank で数え直すと件数が変わるので、改訂では範囲だけ見る。"""
    out = finalize_output(build_intake=False)
    builder = _load("build_intake_json_bank", "build-intake-json.py")
    first = read(out, "context.json")["self_update"]["question_bank_additions"][0]["question"]
    bank = tmp_path / "question-bank.md"
    bank.write_text(f"# bank\n\n- {first}\n", encoding="utf-8")
    monkeypatch.setattr(builder._qb, "DEFAULT_BANK", bank)

    with pytest.raises(builder.BuildError) as refused:
        builder.build(out)
    assert any("skipped_duplicates" in f["reason"] for f in refused.value.failures)
    assert builder.build(out, revision=True)["sections"]["10_self_updater"]["metrics"]["skipped_duplicates"] == 0

    context = read(out, "context.json")
    context["self_update"]["skipped_duplicates"] = len(context["self_update"]["question_bank_additions"]) + 1
    (out / "context.json").write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(builder.BuildError):
        builder.build(out, revision=True)


def test_check_reads_the_candidate_context_and_writes_nothing(finalize_output) -> None:
    """revise の P4 は公開の前に、候補の context が昇格で写せるかを --context と --check で確かめる。"""
    out = finalize_output(build_intake=False)
    context = read(out, "context.json")
    _revise_purpose(context)
    candidate = out / "context-revision-1.json"
    candidate.write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")

    checked = run_script(SCRIPTS / "build-intake-json.py", out, "--revision", "--context", candidate, "--check")
    assert checked.returncode == 0, checked.stderr
    assert not (out / "intake.json").exists()

    # 今の context.json は写せるので、落ちるなら候補を読んでいる
    _claim_applied(context)
    candidate.write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
    refused = run_script(SCRIPTS / "build-intake-json.py", out, "--revision", "--context", candidate, "--check")
    assert refused.returncode == 1
    assert "candidates_applied" in refused.stderr


def test_producers_agree_with_the_source_map() -> None:
    """§11 の作り手の表は、source-map の owner_skill / subagent と同じ値を持つ。"""
    builder = _load("build_intake_json", "build-intake-json.py")
    entries = yaml.safe_load(SOURCE_MAP.read_text(encoding="utf-8"))
    pairs = set()

    def walk(node) -> None:
        if isinstance(node, dict):
            if "output_file" in node and ("owner_skill" in node or "subagent" in node):
                pairs.add((node["output_file"], node.get("owner_skill"), node.get("subagent")))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(entries)
    assert pairs, "source-map から owner の組を読めない"
    for output_file, owner_skill, subagent in pairs:
        field, value = builder.PRODUCERS[output_file]
        if subagent:
            assert (field, value) == ("generator_subagent", subagent), output_file
        else:
            assert (field, value) == ("generator_component", f"skill:{owner_skill}"), output_file
    assert re.fullmatch(r"script:skills/run-skill-intake/scripts/[a-z-]+\.py", builder.SKIPPED_PURPOSE_PRODUCER)
    assert (PLUGIN_ROOT / builder.SKIPPED_PURPOSE_PRODUCER.removeprefix("script:")).is_file()
