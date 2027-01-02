"""Post-finalize measurement, question-bank, and task-graph runtime contracts."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft7Validator, ValidationError

from conftest import PHASE_PURPOSE


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
MEASURE = PLUGIN_ROOT / "scripts" / "measure_value_realized.py"
UPDATE_BANK = PLUGIN_ROOT / "scripts" / "update_question_bank.py"
VERIFY_GRAPH = PLUGIN_ROOT / "skills" / "run-skill-intake" / "scripts" / "validate-task-graph-progress.py"
INTAKE_DIR = PLUGIN_ROOT / "skills" / "run-skill-intake"
INTAKE_MANIFEST = INTAKE_DIR / "workflow-manifest.json"
TRACE_SCHEMA = INTAKE_DIR / "schemas" / "output.schema.json"
REQUEST_SCHEMA = INTAKE_DIR / "schemas" / "intake-request.schema.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "fixture_name",
    ["example-data-quality-survey", "example-team-onboarding", "info-collector-agent"],
)
def test_measure_reads_current_v2_axes_and_open_questions(fixture_name: str) -> None:
    intake = json.loads(
        (PLUGIN_ROOT / "fixtures" / fixture_name / "intake.json").read_text(encoding="utf-8")
    )
    module = load_module(MEASURE, f"measure_{fixture_name.replace('-', '_')}")
    result = module.score(intake, None)
    open_count = len(intake["sections"]["8_open_questions"]["questions"])
    expected_penalty = max(0.0, 1 - open_count * 0.05)
    expected_score = round(0.55 + 0.10 * expected_penalty, 3)
    assert result["axes_filled"] == 5
    assert result["components"]["axisScore"] == 1.0
    assert result["components"]["openPenalty"] == expected_penalty
    assert result["score"] == expected_score
    assert result["value_realized_score"] == expected_score


def test_question_candidates_are_derived_by_existing_updater(tmp_path: Path) -> None:
    intake = {
        "sections": {
            "10_self_updater": {
                "question_bank_additions": [
                    {"category": "goal", "technique": "why", "question_text": "最後に誰が使いますか？"},
                    {"category": "empty", "question_text": ""},
                ]
            }
        }
    }
    intake_path = tmp_path / "intake.json"
    output_path = tmp_path / "qb-candidates.json"
    intake_path.write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(UPDATE_BANK), "--derive-from-intake", str(intake_path), "--out", str(output_path), "--hint", "demo"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload == {
        "session_id": "intake-demo",
        "hint": "demo",
        "questions": [{"text": "最後に誰が使いますか？", "tags": ["goal", "why"]}],
    }


def test_question_bank_dry_run_uses_plugin_default_and_writes_nothing(tmp_path: Path) -> None:
    session = tmp_path / "session.json"
    session.write_text(json.dumps({"session_id": "dry", "hint": "dry", "questions": ["new?"]}), encoding="utf-8")
    bank = PLUGIN_ROOT / "references" / "question-bank.md"
    before = hashlib.sha256(bank.read_bytes()).hexdigest()
    result = subprocess.run(
        [sys.executable, str(UPDATE_BANK), "--diff", str(session), "--hint", "dry"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["dry_run"] is True
    assert hashlib.sha256(bank.read_bytes()).hexdigest() == before
    assert not (tmp_path / "output" / "dry" / "question-bank.snapshot.md").exists()


def graph_payload() -> tuple[dict, list[dict]]:
    goal = "Create a complete intake handoff"
    phases = json.loads(INTAKE_MANIFEST.read_text(encoding="utf-8"))["phases"]
    phase_to_item = {phase["id"]: f"C{index}" for index, phase in enumerate(phases, 1)}
    progress = {
        "skill": "run-skill-intake",
        "goal": goal,
        "engine": "task-graph",
        "iteration": len(phases) - 1,
        "original_goal_hash": hashlib.sha256(goal.encode()).hexdigest(),
        "status": "in_progress",
        "max_loops": 17,
        "checklist": [
            {
                "id": f"C{index}",
                "text": f"[{phase['id']}] {phase['title']}",
                "status": "done",
                "depends_on": [phase_to_item[dep] for dep in phase.get("dependsOn", [])],
            }
            for index, phase in enumerate(phases, 1)
        ],
    }
    base = {
        "original_goal": goal,
        "current_goal_snapshot": goal,
        "delta_from_original": "none",
        "merged_directive_for_next": "continue",
        "drift_signal": "aligned",
    }
    rows = [
        {**base, "iteration": index - 1, "ready_set": [f"C{index}"], "selected_item": f"C{index}"}
        for index in range(1, len(phases) + 1)
    ]
    return progress, rows


def _write_artifact(path: Path, text: str) -> dict[str, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


TOPIC_HINT = "test-topic"


def _phase_record(eval_log: Path, phase: dict, attempt: int = 1, status: str = "PASS") -> dict:
    stamp = f"2026-08-24T00:{phase['step']:02d}:00Z"
    record = {
        "id": phase["id"],
        "attempt": attempt,
        "status": status,
        "delegateType": phase["delegateType"],
        "delegateName": phase["delegateName"],
        "delegateSkill": phase.get("delegateSkill"),
        "started_at": stamp,
        "finished_at": stamp,
        "handoff_path": None,
        "handoff_sha256": None,
        "exit_code": 0,
    }
    if status == "PASS":
        handoff = _write_artifact(eval_log / f"{phase['id']}-attempt-{attempt}.json", "{}\n")
        record["handoff_path"] = handoff["path"]
        record["handoff_sha256"] = handoff["sha256"]
    if phase["id"] == "P5-excavation" and status in {"PASS", "SKIP"}:
        purpose = PHASE_PURPOSE.copy()
        if status == "SKIP":
            purpose["techniques_used"] = ["skip:needs_excavation=false"]
        else:
            purpose["techniques_used"] = ["5whys" if attempt == 1 else "premortem"]
        snapshot = f"p5-attempt-{attempt}/purpose.json"
        original = f"../output/{TOPIC_HINT}/purpose.json"
        contents = json.dumps(purpose)
        evidence = _write_artifact(eval_log / snapshot, contents)
        source = _write_artifact(eval_log / original, contents)
        evidence.update(path=snapshot, source_path=original, source_sha256=source["sha256"])
        record["exit_hook"] = {"name": "validate-purpose", "status": "PASS", "evidence": [evidence]}
        if status == "PASS":
            record.update(handoff_path=evidence["path"], handoff_sha256=evidence["sha256"])
    return record


def build_trace(
    tmp_path: Path,
    progress_path: Path,
    intermediate_path: Path,
    *,
    skip_p5: bool = False,
    retry_p8: bool = False,
) -> dict:
    phases = json.loads(INTAKE_MANIFEST.read_text(encoding="utf-8"))["phases"]
    records: list[dict] = []
    for phase in phases:
        if skip_p5 and phase["id"] == "P5-excavation":
            record = _phase_record(tmp_path, phase, status="SKIP")
            record["skip_reason"] = phase["skipReason"]
            records.append(record)
            continue
        if retry_p8 and phase["id"] == "P8-summary":
            record = _phase_record(tmp_path, phase, status="RETRY")
            record["retry_reason"] = phase["retryOn"]
            records.append(record)
            retry_start = next(index for index, item in enumerate(phases) if item["id"] == phase["retryTo"])
            for retried in phases[retry_start : phase["step"]]:
                records.append(_phase_record(tmp_path, retried, attempt=2))
            continue
        records.append(_phase_record(tmp_path, phase))

    p9 = next(record for record in records if record["id"] == "P9-finalize" and record["status"] == "PASS")
    p9["exit_hook"] = {
        "name": "measure-and-preview-self-update-inline",
        "status": "PASS",
        "evidence": [
            _write_artifact(tmp_path / "self-update.json", "{}\n"),
            _write_artifact(tmp_path / "qb-candidates.json", "{}\n"),
        ],
    }
    p11 = next(record for record in records if record["id"] == "P11-next-action")
    p11["exit_hook"] = {
        "name": "validate-task-graph-progress",
        "status": "RUNNING",
        "evidence": [
            {"path": progress_path.name, "sha256": hashlib.sha256(progress_path.read_bytes()).hexdigest()},
            {"path": intermediate_path.name, "sha256": hashlib.sha256(intermediate_path.read_bytes()).hexdigest()},
        ],
    }
    intake_md = _write_artifact(tmp_path / "intake.md", "# intake\n")
    intake_json = _write_artifact(tmp_path / "intake.json", "{}\n")
    return {
        "session_id": "test-session",
        "workflow_status": "in_progress",
        "topic_hint": TOPIC_HINT,
        "phases": records,
        "artifacts": {"intake_md": intake_md["path"], "intake_json": intake_json["path"]},
    }


def run_graph_verifier(
    tmp_path: Path,
    progress: dict,
    rows: list[dict] | None,
    *,
    skip_p5: bool = False,
    retry_p8: bool = False,
    trace_mutator=None,
    write_trace: bool = True,
) -> subprocess.CompletedProcess[str]:
    tmp_path = tmp_path / "eval-log"
    tmp_path.mkdir(exist_ok=True)
    progress_path = tmp_path / "progress.json"
    intermediate_path = tmp_path / "intermediate.jsonl"
    trace_path = tmp_path / "intake-trace.json"
    progress_path.write_text(json.dumps(progress), encoding="utf-8")
    if rows is not None:
        intermediate_path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    if write_trace and rows is not None:
        trace = build_trace(tmp_path, progress_path, intermediate_path, skip_p5=skip_p5, retry_p8=retry_p8)
        if trace_mutator:
            trace_mutator(trace)
        trace_path.write_text(json.dumps(trace), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(VERIFY_GRAPH), str(progress_path), str(intermediate_path), str(trace_path)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_task_graph_verifier_accepts_complete_consumption(tmp_path: Path) -> None:
    progress, rows = graph_payload()
    result = run_graph_verifier(tmp_path, progress, rows)
    assert result.returncode == 0, result.stderr


def test_task_graph_verifier_accepts_idempotent_post_hook_rerun(tmp_path: Path) -> None:
    progress, rows = graph_payload()
    progress["status"] = "completed"

    def mark_pass(trace: dict) -> None:
        next(record for record in trace["phases"] if record["id"] == "P11-next-action")["exit_hook"]["status"] = "PASS"
        trace["workflow_status"] = "completed"

    result = run_graph_verifier(tmp_path, progress, rows, trace_mutator=mark_pass)
    assert result.returncode == 0, result.stderr


def independent_graph_payload() -> tuple[dict, list[dict]]:
    progress, rows = graph_payload()
    for item_id in ("C12", "C13"):
        progress["checklist"].append(
            {
                "id": item_id,
                "text": f"dynamic {item_id}",
                "status": "done",
                "depends_on": ["C11"],
                "created_iteration": 10,
                "available_from_iteration": 11,
            }
        )
    rows.append({**rows[-1], "iteration": 11, "ready_set": ["C12", "C13"], "selected_item": "C12"})
    rows.append({**rows[-1], "iteration": 12, "ready_set": ["C13"], "selected_item": "C13"})
    progress["iteration"] = 12
    return progress, rows


def dynamic_append_graph_payload() -> tuple[dict, list[dict]]:
    progress, rows = graph_payload()
    progress["checklist"].append(
        {
            "id": "C12",
            "text": "dynamic C12",
            "status": "done",
            "depends_on": ["C11"],
            "created_iteration": 10,
            "available_from_iteration": 11,
        }
    )
    rows.append({**rows[-1], "iteration": 11, "ready_set": ["C12"], "selected_item": "C12"})
    progress["iteration"] = 11
    return progress, rows


def test_task_graph_verifier_accepts_legal_dynamic_append(tmp_path: Path) -> None:
    progress, rows = dynamic_append_graph_payload()
    result = run_graph_verifier(tmp_path, progress, rows)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("violation", ["omitted-when-available", "selected-before-available"])
def test_task_graph_verifier_rejects_dynamic_append_availability_violations(
    tmp_path: Path, violation: str
) -> None:
    progress, rows = dynamic_append_graph_payload()
    if violation == "omitted-when-available":
        rows[-1]["ready_set"] = []
        rows[-1]["selected_item"] = None
    else:
        progress["checklist"][-1]["available_from_iteration"] = 12
        rows[-1]["ready_set"] = ["C12"]
        rows[-1]["selected_item"] = "C12"
    result = run_graph_verifier(tmp_path, progress, rows)
    assert result.returncode == 1
    assert "ready_set 不整合" in result.stderr


def test_task_graph_verifier_rejects_omitted_lower_ready_counterexample(tmp_path: Path) -> None:
    progress, rows = independent_graph_payload()
    rows[-2]["ready_set"] = ["C13"]
    rows[-2]["selected_item"] = "C13"
    rows[-1]["ready_set"] = ["C12"]
    rows[-1]["selected_item"] = "C12"
    result = run_graph_verifier(tmp_path, progress, rows)
    assert result.returncode == 1
    assert "computed=['C12', 'C13']" in result.stderr


@pytest.mark.parametrize("violation", ["missing", "extra", "order"])
def test_task_graph_verifier_requires_exact_stably_ordered_ready_set(
    tmp_path: Path, violation: str
) -> None:
    progress, rows = independent_graph_payload()
    if violation == "missing":
        rows[-2]["ready_set"] = ["C12"]
    elif violation == "extra":
        rows[-2]["ready_set"] = ["C12", "C13", "C14"]
    else:
        rows[-2]["ready_set"] = ["C13", "C12"]
    result = run_graph_verifier(tmp_path, progress, rows)
    assert result.returncode == 1
    assert "ready_set 不整合" in result.stderr


@pytest.mark.parametrize(
    "violation",
    ["missing-trace", "missing-trace-keys", "missing-hash", "wrong-selection", "done-without-trace", "anchor-drift"],
)
def test_task_graph_verifier_rejects_absence_and_contract_violations(tmp_path: Path, violation: str) -> None:
    progress, rows = graph_payload()
    if violation == "missing-trace":
        rows = None
    elif violation == "missing-trace-keys":
        rows[0].pop("ready_set")
    elif violation == "missing-hash":
        progress.pop("original_goal_hash")
    elif violation == "wrong-selection":
        rows[0]["selected_item"] = "C2"
    elif violation == "done-without-trace":
        rows[-1]["ready_set"] = []
        rows[-1]["selected_item"] = None
    else:
        rows[1]["original_goal"] = "drifted"
    result = run_graph_verifier(tmp_path, progress, rows, write_trace=violation != "missing-trace")
    assert result.returncode == 1
    assert "contract violation" in result.stderr


@pytest.mark.parametrize("violation", ["phase-id", "depends-on", "title"])
def test_task_graph_verifier_binds_initial_checklist_to_manifest(tmp_path: Path, violation: str) -> None:
    progress, rows = graph_payload()
    if violation == "phase-id":
        progress["checklist"][0]["id"] = "C99"
    elif violation == "depends-on":
        progress["checklist"][5]["depends_on"] = []
    else:
        progress["checklist"][0]["text"] = "generic first"
    result = run_graph_verifier(tmp_path, progress, rows)
    assert result.returncode == 1
    assert "contract violation" in result.stderr


def test_task_graph_verifier_accepts_manifest_declared_skip_and_retry(tmp_path: Path) -> None:
    for name, kwargs in (("skip", {"skip_p5": True}), ("retry", {"retry_p8": True})):
        case = tmp_path / name
        case.mkdir()
        progress, rows = graph_payload()
        result = run_graph_verifier(case, progress, rows, **kwargs)
        assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("skip_p5", [False, True], ids=["excavated", "skipped"])
@pytest.mark.parametrize(("violation", "diagnostic"), [
    ("missing-hook", "exit_hook 証跡不足"),
    ("digest", "evidence sha256 mismatch"),
    ("mode", "purpose の exit_hook evidence が無効"),
])
def test_p5_requires_matching_exit_hook_evidence(tmp_path: Path, skip_p5, violation, diagnostic):
    progress, rows = graph_payload()

    def mutate(trace):
        p5 = next(record for record in trace["phases"] if record["id"] == "P5-excavation")
        if violation == "missing-hook":
            del p5["exit_hook"]
            return
        evidence = p5["exit_hook"]["evidence"][0]
        if violation == "digest":
            evidence["sha256"] = "0" * 64
        else:
            path = tmp_path / "eval-log" / evidence["path"]
            purpose = json.loads(path.read_text(encoding="utf-8"))
            purpose["techniques_used"] = ["5whys"] if skip_p5 else ["skip:needs_excavation=false"]
            contents = json.dumps(purpose)
            evidence["sha256"] = _write_artifact(path, contents)["sha256"]
            evidence["source_sha256"] = evidence["sha256"]
            _write_artifact(tmp_path / "eval-log" / evidence["source_path"], contents)
            if not skip_p5:
                p5["handoff_sha256"] = evidence["sha256"]

    result = run_graph_verifier(tmp_path, progress, rows, skip_p5=skip_p5, trace_mutator=mutate)
    assert result.returncode == 1, result.stderr
    assert "P5-excavation" in result.stderr and diagnostic in result.stderr


def test_p5_exit_hook_must_cover_the_handoff_itself(tmp_path: Path):
    progress, rows = graph_payload()

    def mutate(trace):
        p5 = next(record for record in trace["phases"] if record["id"] == "P5-excavation")
        eval_log = tmp_path / "eval-log"
        purpose = (eval_log / p5["handoff_path"]).read_text(encoding="utf-8")
        p5["handoff_path"] = _write_artifact(eval_log / "another-purpose.json", purpose)["path"]

    result = run_graph_verifier(tmp_path, progress, rows, trace_mutator=mutate)
    assert result.returncode == 1, result.stderr
    assert "purpose の exit_hook evidence が handoff と不一致" in result.stderr


@pytest.mark.parametrize("violation", ["skip-reason", "retry-limit", "missing-hook", "hook-digest", "hook-state"])
def test_task_graph_verifier_rejects_phase_and_exit_hook_drift(tmp_path: Path, violation: str) -> None:
    progress, rows = graph_payload()
    kwargs = {}

    def mutate(trace: dict) -> None:
        if violation == "skip-reason":
            p5 = next(record for record in trace["phases"] if record["id"] == "P5-excavation")
            p5["skip_reason"] = "because"
        elif violation == "retry-limit":
            p8 = next(record for record in trace["phases"] if record["id"] == "P8-summary")
            p8["attempt"] = 4
        elif violation == "missing-hook":
            next(record for record in trace["phases"] if record["id"] == "P9-finalize").pop("exit_hook")
        elif violation == "hook-digest":
            next(record for record in trace["phases"] if record["id"] == "P9-finalize")["exit_hook"]["evidence"][0]["sha256"] = "0" * 64
        else:
            next(record for record in trace["phases"] if record["id"] == "P11-next-action")["exit_hook"]["status"] = "PASS"

    if violation == "skip-reason":
        kwargs["skip_p5"] = True
    elif violation == "retry-limit":
        kwargs["retry_p8"] = True
    result = run_graph_verifier(tmp_path, progress, rows, trace_mutator=mutate, **kwargs)
    assert result.returncode == 1
    assert "contract violation" in result.stderr


def _insert_failed_attempt(trace: dict, phase_id: str, **overrides) -> dict:
    """phase_id の attempt 1 を FAIL として残し、同じ phase を attempt 2 で再開した trace にする。"""
    records = trace["phases"]
    index = next(i for i, record in enumerate(records) if record["id"] == phase_id)
    failed = {key: value for key, value in records[index].items() if key != "exit_hook"}
    failed.update(status="FAIL", exit_code=2, handoff_path=None, handoff_sha256=None, error="delegate exit 2")
    failed.update(overrides)
    records[index]["attempt"] = 2
    records.insert(index, failed)
    return failed


def _check_attempt_exit_code(record: dict, trace_path: Path | None = None) -> subprocess.CompletedProcess:
    argv = [sys.executable, "-I", "-B", str(VERIFY_GRAPH), "--check-attempt-exit-code"]
    if trace_path is not None:
        argv.append(str(trace_path))
    return subprocess.run(
        argv,
        input=json.dumps(record), capture_output=True, text=True, check=False,
    )


def _check_p5_before_phase(trace_path: Path, phase_id: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", "-B", str(VERIFY_GRAPH), "--check-p5-before-phase", str(trace_path), phase_id],
        capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize("status", ["PASS", "SKIP"])
def test_p5_append_check_requires_valid_hook_evidence(tmp_path: Path, status: str):
    phases = json.loads(INTAKE_MANIFEST.read_text(encoding="utf-8"))["phases"]
    phase = next(phase for phase in phases if phase["id"] == "P5-excavation")
    eval_log = tmp_path / "eval-log"
    record = _phase_record(eval_log, phase, status=status)
    trace_path = eval_log / "intake-trace.json"
    trace_path.write_text(json.dumps({"topic_hint": TOPIC_HINT, "phases": []}), encoding="utf-8")
    complete = _check_attempt_exit_code(record, trace_path)
    assert complete.returncode == 0, complete.stderr
    missing_trace = _check_attempt_exit_code(record)
    assert missing_trace.returncode == 1
    assert "intake-trace.json のパスが必要" in missing_trace.stderr

    del record["exit_hook"]
    missing_hook = _check_attempt_exit_code(record, trace_path)
    assert missing_hook.returncode == 1
    assert "exit_hook 証跡不足" in missing_hook.stderr


@pytest.mark.parametrize(("status", "expected"), [("SKIP", 1), ("PASS", 0)])
def test_p5_append_check_rejects_skip_right_after_fail(tmp_path: Path, status: str, expected: int):
    """FAIL した P5 を SKIP で飛ばす追記は、trace に書く前に止める。やり直しの PASS は通す。"""
    phases = json.loads(INTAKE_MANIFEST.read_text(encoding="utf-8"))["phases"]
    phase = next(phase for phase in phases if phase["id"] == "P5-excavation")
    eval_log = tmp_path / "eval-log"
    record = _phase_record(eval_log, phase, attempt=2, status=status)
    failed = {key: value for key, value in record.items() if key != "exit_hook"}
    failed.update(attempt=1, status="FAIL", exit_code=2, handoff_path=None, handoff_sha256=None,
                  error="delegate exit 2")
    trace_path = eval_log / "intake-trace.json"
    trace_path.write_text(json.dumps({"topic_hint": TOPIC_HINT, "phases": [failed]}), encoding="utf-8")
    result = _check_attempt_exit_code(record, trace_path)
    assert result.returncode == expected, result.stderr
    assert ("FAIL の直後に同じ phase を SKIP" in result.stderr) == (status == "SKIP")


@pytest.mark.parametrize("status", ["PASS", "SKIP"])
def test_p5_append_check_binds_snapshot_to_downstream_input(tmp_path: Path, status: str):
    phases = json.loads(INTAKE_MANIFEST.read_text(encoding="utf-8"))["phases"]
    phase = next(phase for phase in phases if phase["id"] == "P5-excavation")
    eval_log = tmp_path / "eval-log"
    record = _phase_record(eval_log, phase, status=status)
    trace_path = eval_log / "intake-trace.json"
    trace_path.write_text(json.dumps({"topic_hint": TOPIC_HINT, "phases": []}), encoding="utf-8")
    evidence = record["exit_hook"]["evidence"][0]
    if status == "SKIP":
        alternate = tmp_path / "unrelated" / "purpose.json"
        _write_artifact(alternate, (eval_log / evidence["path"]).read_text(encoding="utf-8"))
        evidence["path"] = str(alternate)
        diagnostic = "evidence の保存場所が不正"
    else:
        (eval_log / evidence["source_path"]).write_text("{}", encoding="utf-8")
        diagnostic = "元ファイル: evidence sha256 mismatch"
    result = _check_attempt_exit_code(record, trace_path)
    assert result.returncode == 1, result.stderr
    assert diagnostic in result.stderr


@pytest.mark.parametrize(("violation", "diagnostic"), [
    ("source-points-to-snapshot", f"元ファイルのパスは output/{TOPIC_HINT}/purpose.json が必要"),
    ("source-digest-differs", "元ファイルと写しの SHA-256 が不一致"),
    ("duplicate-evidence", "purpose の exit_hook evidence は1件が必要"),
])
def test_p5_append_checks_source_identity_and_evidence_count(tmp_path: Path, violation, diagnostic):
    phases = json.loads(INTAKE_MANIFEST.read_text(encoding="utf-8"))["phases"]
    phase = next(phase for phase in phases if phase["id"] == "P5-excavation")
    eval_log = tmp_path / "eval-log"
    record = _phase_record(eval_log, phase)
    trace_path = eval_log / "intake-trace.json"
    trace_path.write_text(json.dumps({"topic_hint": TOPIC_HINT, "phases": []}), encoding="utf-8")
    evidence = record["exit_hook"]["evidence"]
    source = eval_log / evidence[0]["source_path"]
    if violation == "duplicate-evidence":
        evidence.append(evidence[0].copy())
    else:
        source.write_text("{}", encoding="utf-8")
        if violation == "source-points-to-snapshot":
            evidence[0]["source_path"] = evidence[0]["path"]
        else:
            evidence[0]["source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()

    result = _check_attempt_exit_code(record, trace_path)
    assert result.returncode == 1, result.stderr
    assert diagnostic in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("stage", ["P6-options", "P10-notion"])
@pytest.mark.parametrize("legacy", ["missing-hook", "snapshot-only"])
def test_legacy_p5_history_stops_partial_trace_before_publication(tmp_path: Path, stage, legacy):
    eval_log = tmp_path / "eval-log"
    trace_path = eval_log / "intake-trace.json"

    def make_legacy(trace):
        p5 = next(record for record in trace["phases"] if record["id"] == "P5-excavation")
        if legacy == "missing-hook":
            p5.pop("exit_hook")
        else:
            evidence = p5["exit_hook"]["evidence"][0]
            del evidence["source_path"], evidence["source_sha256"]

    progress, rows = graph_payload()
    final = run_graph_verifier(tmp_path, progress, rows, trace_mutator=make_legacy)
    if legacy == "missing-hook":
        assert final.returncode == 1 and "P5-excavation: exit_hook 証跡不足" in final.stderr
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    next_index = next(i for i, record in enumerate(trace["phases"]) if record["id"] == stage)
    pending = trace["phases"][next_index]
    trace["phases"] = trace["phases"][:next_index]
    trace_path.write_text(json.dumps(trace), encoding="utf-8")

    appended = _check_attempt_exit_code(pending, trace_path)
    before_delegate = _check_p5_before_phase(trace_path, stage)
    for result in (appended, before_delegate):
        assert result.returncode == 1, result.stderr
        assert "P5-excavation" in result.stderr and "退避して P1 から" in result.stderr


def test_p5_append_rechecks_current_input_after_gate_a_retry(tmp_path: Path):
    progress, rows = graph_payload()
    final = run_graph_verifier(tmp_path, progress, rows, retry_p8=True)
    assert final.returncode == 0, final.stderr
    trace_path = tmp_path / "eval-log" / "intake-trace.json"
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    p5 = [record for record in trace["phases"] if record["id"] == "P5-excavation"]
    first, latest = [record["exit_hook"]["evidence"][0] for record in p5]
    assert first["sha256"] != latest["sha256"]
    next_index = next(i for i, record in enumerate(trace["phases"]) if record["id"] == "P10-notion")
    pending = trace["phases"][next_index]
    trace["phases"] = trace["phases"][:next_index]
    trace_path.write_text(json.dumps(trace), encoding="utf-8")
    checked = _check_attempt_exit_code(pending, trace_path)
    assert checked.returncode == 0, checked.stderr
    before_delegate = _check_p5_before_phase(trace_path, pending["id"])
    assert before_delegate.returncode == 0, before_delegate.stderr

    old_bytes = (trace_path.parent / first["path"]).read_bytes()
    (trace_path.parent / latest["source_path"]).write_bytes(old_bytes)
    checked = _check_attempt_exit_code(pending, trace_path)
    assert checked.returncode == 1, checked.stderr
    assert "元ファイル: evidence sha256 mismatch" in checked.stderr


def test_gate_a_retry_requires_p5_evidence_from_the_new_attempt(tmp_path: Path):
    progress, rows = graph_payload()
    final = run_graph_verifier(tmp_path, progress, rows, retry_p8=True)
    assert final.returncode == 0, final.stderr
    trace_path = tmp_path / "eval-log" / "intake-trace.json"
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    records = trace["phases"]
    retry = next(i for i, record in enumerate(records) if record["status"] == "RETRY")
    new_p5 = next(i for i in range(retry + 1, len(records)) if records[i]["id"] == "P5-excavation")
    first_p5 = next(record for record in records[:retry] if record["id"] == "P5-excavation")
    evidence = first_p5["exit_hook"]["evidence"][0]
    (trace_path.parent / evidence["source_path"]).write_bytes((trace_path.parent / evidence["path"]).read_bytes())
    pending_p6 = records[new_p5 + 1]
    assert pending_p6["id"] == "P6-options"
    trace["phases"] = records[:new_p5]
    trace_path.write_text(json.dumps(trace), encoding="utf-8")

    for result in (_check_p5_before_phase(trace_path, pending_p6["id"]),
                   _check_attempt_exit_code(pending_p6, trace_path)):
        assert result.returncode == 1, result.stderr
        assert "現在の試行に成功した P5 の証跡がない" in result.stderr


def test_p5_preflight_reports_a_defective_schema_without_restart(tmp_path: Path, monkeypatch, capsys):
    progress, rows = graph_payload()
    assert run_graph_verifier(tmp_path, progress, rows).returncode == 0
    verifier = load_module(VERIFY_GRAPH, "p5_preflight")
    monkeypatch.setattr(verifier.subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(
        args, 2, stderr="P5: 同梱スキーマの不備: unresolved $ref",
    ))
    trace_path = tmp_path / "eval-log" / "intake-trace.json"
    assert verifier.main(["--check-p5-before-phase", str(trace_path), "P10-notion"]) == 1
    stderr = capsys.readouterr().err
    assert "同梱スキーマの不備" in stderr and "退避して P1 から" not in stderr


@pytest.mark.parametrize(("status", "exit_code"), [("PASS", 1), ("FAIL", 0), ("SKIP", 1), ("RETRY", 1)])
def test_task_graph_verifier_rejects_exit_code_that_disagrees_with_status(tmp_path, status, exit_code):
    progress, rows = graph_payload()

    def mutate(trace: dict) -> None:
        if status == "FAIL":
            record = _insert_failed_attempt(trace, "P6-options", exit_code=exit_code)
        else:
            record = next(record for record in trace["phases"] if record["status"] == status)
            record["exit_code"] = exit_code
        check = _check_attempt_exit_code(record)
        assert check.returncode == 1
        assert f"{status} の exit_code" in check.stderr
        errors = list(_trace_schema_validator().iter_errors(trace))
        assert any(list(error.absolute_path) == ["phases", trace["phases"].index(record), "status"] for error in errors)

    result = run_graph_verifier(tmp_path, progress, rows, skip_p5=status == "SKIP",
                                retry_p8=status == "RETRY", trace_mutator=mutate)
    assert result.returncode == 1
    assert f"{status} の exit_code" in result.stderr


@pytest.mark.parametrize("failure", ["delegate-fail", "exit-hook-fail", "handoff-invalid", "agent-fail"])
def test_task_graph_verifier_accepts_resume_after_failed_attempt(tmp_path: Path, failure: str) -> None:
    schema = json.loads(TRACE_SCHEMA.read_text(encoding="utf-8"))
    progress, rows = graph_payload()
    captured: dict = {}

    def mutate(trace: dict) -> None:
        if failure == "delegate-fail":
            record = _insert_failed_attempt(trace, "P6-options")
        elif failure == "exit-hook-fail":
            evidence = [_write_artifact(tmp_path / "eval-log" / "measure-stderr.txt", "measure failed\n")]
            record = _insert_failed_attempt(
                trace,
                "P9-finalize",
                exit_code=1,
                error="measure_value_realized.py exit 1",
                exit_hook={"name": "measure-and-preview-self-update-inline", "status": "FAIL", "evidence": evidence},
            )
        elif failure == "handoff-invalid":
            record = _insert_failed_attempt(trace, "P3-profile", exit_code=1, error="handoff JSON 検証失敗")
        else:
            record = _insert_failed_attempt(trace, "P3-profile", exit_code=1, error="agent が成果物を返さなかった")
        trace_path = tmp_path / "eval-log" / "intake-trace.json"
        prefix = {**trace, "phases": trace["phases"][:trace["phases"].index(record)]}
        trace_path.write_text(json.dumps(prefix), encoding="utf-8")
        check = _check_attempt_exit_code(record, trace_path)
        assert check.returncode == 0, check.stderr
        captured["trace"] = trace

    result = run_graph_verifier(tmp_path, progress, rows, trace_mutator=mutate)
    assert result.returncode == 0, result.stderr
    Draft7Validator(schema, format_checker=Draft7Validator.FORMAT_CHECKER).validate(captured["trace"])


@pytest.mark.parametrize(
    "violation",
    ["no-error", "handoff-recorded", "skip-ahead", "ends-in-fail", "hook-not-failed", "hook-undeclared"],
)
def test_task_graph_verifier_rejects_invalid_failed_attempt(tmp_path: Path, violation: str) -> None:
    progress, rows = graph_payload()

    def mutate(trace: dict) -> None:
        if violation == "no-error":
            _insert_failed_attempt(trace, "P6-options").pop("error")
        elif violation == "handoff-recorded":
            handoff = _write_artifact(tmp_path / "eval-log" / "failed-handoff.json", "{}\n")
            _insert_failed_attempt(trace, "P6-options", handoff_path=handoff["path"], handoff_sha256=handoff["sha256"])
        elif violation == "skip-ahead":
            # FAIL の後に別 phase へ進む (失敗 phase を飛ばす) 再開は拒否する。
            _insert_failed_attempt(trace, "P6-options")
            trace["phases"] = [record for record in trace["phases"] if not (record["id"] == "P6-options" and record["attempt"] == 2)]
        elif violation == "ends-in-fail":
            records = trace["phases"]
            records[-1] = {key: value for key, value in records[-1].items() if key != "exit_hook"}
            records[-1].update(status="FAIL", exit_code=1, handoff_path=None, handoff_sha256=None, error="decide-mode exit 1")
        elif violation == "hook-not-failed":
            _insert_failed_attempt(
                trace,
                "P9-finalize",
                exit_hook={"name": "measure-and-preview-self-update-inline", "status": "PASS", "evidence": []},
            )
        else:
            _insert_failed_attempt(trace, "P6-options", exit_hook={"name": "invented-hook", "status": "FAIL", "evidence": []})

    result = run_graph_verifier(tmp_path, progress, rows, trace_mutator=mutate)
    assert result.returncode == 1
    assert "contract violation" in result.stderr


def test_task_graph_verifier_rejects_skip_after_failed_attempt(tmp_path: Path) -> None:
    # P5 を FAIL にした後、同じ P5 を SKIP に切り替えて深掘りを逃れる再開は認めない。
    progress, rows = graph_payload()

    def mutate(trace: dict) -> None:
        _insert_failed_attempt(trace, "P5-excavation").pop("skip_reason")
        phase = next(phase for phase in json.loads(INTAKE_MANIFEST.read_text())["phases"] if phase["id"] == "P5-excavation")
        retried = next(record for record in trace["phases"] if record["id"] == phase["id"] and record["status"] == "SKIP")
        retried["exit_hook"] = _phase_record(tmp_path / "eval-log", phase, attempt=2, status="SKIP")["exit_hook"]

    result = run_graph_verifier(tmp_path, progress, rows, skip_p5=True, trace_mutator=mutate)
    assert result.returncode == 1
    assert "FAIL の直後に同じ phase を SKIP" in result.stderr


@pytest.mark.parametrize("field", ["attempt", "exit_code", "row-iteration"])
def test_task_graph_verifier_rejects_bool_as_int(tmp_path: Path, field: str) -> None:
    # True == 1 / False == 0 なので、bool を int として数えると値の比較を素通りする。
    progress, rows = graph_payload()
    if field == "row-iteration":
        rows[0]["iteration"] = False

    def mutate(trace: dict) -> None:
        if field == "attempt":
            trace["phases"][0]["attempt"] = True
        elif field == "exit_code":
            trace["phases"][0]["exit_code"] = False

    result = run_graph_verifier(tmp_path, progress, rows, trace_mutator=mutate)
    assert result.returncode == 1
    assert "contract violation" in result.stderr


@pytest.mark.parametrize("shape", ["status-list", "record-not-object", "final-hook-not-object", "non-utf8-trace"])
def test_task_graph_verifier_rejects_malformed_trace_without_traceback(tmp_path: Path, shape: str) -> None:
    progress, rows = graph_payload()

    def mutate(trace: dict) -> None:
        if shape == "status-list":
            trace["phases"][0]["status"] = ["PASS"]
        elif shape == "record-not-object":
            trace["phases"][0] = "P1-profile"
        else:
            trace["phases"][-1]["exit_hook"] = "RUNNING"

    if shape == "non-utf8-trace":
        eval_log = tmp_path / "eval-log"
        eval_log.mkdir()
        (eval_log / "intake-trace.json").write_bytes(b'{"phases": "\xff\xfe"}')
        result = run_graph_verifier(tmp_path, progress, rows, write_trace=False)
    else:
        result = run_graph_verifier(tmp_path, progress, rows, trace_mutator=mutate)
    assert result.returncode == 1
    assert "contract violation" in result.stderr
    assert "Traceback" not in result.stderr


def _trace_schema_validator() -> Draft7Validator:
    schema = json.loads(TRACE_SCHEMA.read_text(encoding="utf-8"))
    Draft7Validator.check_schema(schema)
    return Draft7Validator(schema, format_checker=Draft7Validator.FORMAT_CHECKER)


def _built_trace(tmp_path: Path, *, retry_p8: bool = False) -> dict:
    progress, rows = graph_payload()
    tmp_path = tmp_path / "eval-log"
    tmp_path.mkdir()
    progress_path = tmp_path / "progress.json"
    intermediate_path = tmp_path / "intermediate.jsonl"
    progress_path.write_text(json.dumps(progress), encoding="utf-8")
    intermediate_path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return build_trace(tmp_path, progress_path, intermediate_path, retry_p8=retry_p8)


def test_failed_trace_stopping_at_fail_row_is_schema_valid(tmp_path: Path) -> None:
    # SKILL.md「失敗からの再開」: FAIL 行で止めた trace は workflow_status=failed で、11 件も artifacts も持たない。
    trace = _built_trace(tmp_path)
    failed = _insert_failed_attempt(trace, "P6-options")
    trace["phases"] = trace["phases"][: trace["phases"].index(failed) + 1]
    trace["workflow_status"] = "failed"
    del trace["artifacts"]
    validator = _trace_schema_validator()
    validator.validate(trace)

    # in_progress / completed は今までどおり 11 件と artifacts を要求する。
    for status in ("in_progress", "completed"):
        assert list(validator.iter_errors({**trace, "workflow_status": status}))


def test_exit_hook_evidence_is_required_only_while_running_or_passed(tmp_path: Path) -> None:
    trace = _built_trace(tmp_path)
    validator = _trace_schema_validator()
    p9 = next(record for record in trace["phases"] if record["id"] == "P9-finalize")

    p9["exit_hook"] = {"name": "measure-and-preview-self-update-inline", "status": "FAIL", "evidence": []}
    validator.validate(trace)
    del p9["exit_hook"]["evidence"]
    validator.validate(trace)

    for status in ("RUNNING", "PASS"):
        p9["exit_hook"] = {"name": "measure-and-preview-self-update-inline", "status": status, "evidence": []}
        assert list(validator.iter_errors(trace)), status


@pytest.mark.parametrize(("violation", "keyword"), [
    ("missing-topic-hint", "required"),
    ("invalid-topic-hint", "pattern"),
    ("duplicate-evidence", "maxItems"),
    ("missing-source_path", "required"),
    ("missing-source_sha256", "required"),
    ("missing-exit-hook", "required"),
])
def test_p5_trace_schema_rejects_invalid_evidence(tmp_path: Path, violation, keyword) -> None:
    trace = _built_trace(tmp_path)
    validator = _trace_schema_validator()
    validator.validate(trace)
    p5_index = next(i for i, record in enumerate(trace["phases"]) if record["id"] == "P5-excavation")
    record = trace["phases"][p5_index]
    record_path = ("phases", p5_index)
    evidence_path = (*record_path, "exit_hook", "evidence")
    if violation == "missing-topic-hint":
        del trace["topic_hint"]
        error_path = ()
    elif violation == "invalid-topic-hint":
        trace["topic_hint"] = "../other"
        error_path = ("topic_hint",)
    elif violation == "missing-exit-hook":
        del record["exit_hook"]
        error_path = record_path
    else:
        evidence = record["exit_hook"]["evidence"]
        if violation == "duplicate-evidence":
            evidence.append(evidence[0].copy())
            error_path = evidence_path
        else:
            del evidence[0][violation.removeprefix("missing-")]
            error_path = (*evidence_path, 0)

    errors = list(validator.iter_errors(trace))
    assert [(error.validator, tuple(error.absolute_path)) for error in errors] == [(keyword, error_path)]


def test_generated_trace_is_schema_valid_after_exit_hook_pass(tmp_path: Path) -> None:
    trace = _built_trace(tmp_path, retry_p8=True)
    next(record for record in trace["phases"] if record["id"] == "P11-next-action")["exit_hook"]["status"] = "PASS"
    trace["workflow_status"] = "completed"
    schema = json.loads(TRACE_SCHEMA.read_text(encoding="utf-8"))
    Draft7Validator.check_schema(schema)
    Draft7Validator(schema, format_checker=Draft7Validator.FORMAT_CHECKER).validate(trace)


def test_pre_choice_request_snapshot_is_distinct_from_final_intake() -> None:
    schema = json.loads(REQUEST_SCHEMA.read_text(encoding="utf-8"))
    Draft7Validator.check_schema(schema)
    sample = {
        "schema_version": "1.0.0",
        "status": "request-snapshot",
        "initial_utterance": "問い合わせ受付を簡単にしたい",
        "notion_target": None,
        "workflow_manifest_sha256": hashlib.sha256(INTAKE_MANIFEST.read_bytes()).hexdigest(),
    }
    Draft7Validator(schema).validate(sample)
    with pytest.raises(ValidationError):
        Draft7Validator(schema).validate({**sample, "status": "final-intake"})
