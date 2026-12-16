#!/usr/bin/env python3
"""migrate-schema: 確定セルを持つ schema 1.0 の state を、問答を変えずに 1.1 へ移す経路の契約。

init の 1.0→1.1 移行は確定セルがあると拒否する。set-qa-design-applications は
legacy_exempt=true の qa だけを受ける。この2つの間を埋めるのが migrate-schema で、
legacy_exempt を付ける唯一の writer 経路になる。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

ELICIT = Path(__file__).resolve().parents[1]
PLUGIN = ELICIT.parents[1]
WRITER = ELICIT / "scripts" / "apply-spec-transition.py"
COVERAGE = PLUGIN / "scripts" / "validate-coverage-matrix.py"
SCHEMA = PLUGIN / "schemas" / "spec-state.schema.json"
# writer が決定論的に生成した canonical 最終 state (1.0・確定 foundation・effective_source_refs あり)。
BASE_STATE = ELICIT / "fixtures" / "expected-final-spec-state.json"
REASON = "schema 1.0 で確定した主根拠に、設計原則の採否を後から記録するため"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


writer = _load("apply_spec_transition_migrate", WRITER)
coverage = _load("validate_coverage_migrate", COVERAGE)


def _base() -> dict:
    return json.loads(BASE_STATE.read_text(encoding="utf-8"))


def _primary_refs(state: dict) -> list[str]:
    refs: list[str] = []
    for row in state["matrix"].values():
        for cell in row.values():
            if cell.get("state") == "確定" and cell["qa_ref"] not in refs:
                refs.append(cell["qa_ref"])
    return refs


def _application(qa_id: str) -> list[dict]:
    return [{
        "knowledge_ref": "ddd.md#Bounded Context",
        "principle": "Bounded Context",
        "applicability": "applied",
        "rationale": f"{qa_id} の回答が決めた境界を1つの文脈として扱う",
        "tradeoffs": ["境界を分けたくなったら再評価する"],
    }]


def test_migrate_marks_only_primary_refs_and_keeps_dialogue_text() -> None:
    state = _base()
    before = copy.deepcopy(state)

    marked = writer.migrate_schema(state, "1.1", REASON)

    assert marked == _primary_refs(before)
    assert list(state)[:2] == ["schema_version", "design_application_contract_version"]
    assert state["schema_version"] == "1.1"
    assert state["design_application_contract_version"] == "1.0"
    # matrix・承認・foundation は変えない。
    for key in ("matrix", "approval_log", "requirements_foundation", "reopen_log"):
        assert state.get(key) == before.get(key), key
    before_qa = {entry["id"]: entry for entry in before["qa_log"]}
    for entry in state["qa_log"]:
        original = before_qa[entry["id"]]
        assert entry["question"] == original["question"]
        assert entry["answer"] == original["answer"]
        if entry["id"] in marked:
            assert entry["legacy_exempt"] is True
            assert entry["legacy_exempt_reason"] == REASON
        else:
            assert "legacy_exempt" not in entry
    jsonschema.Draft202012Validator(
        json.loads(SCHEMA.read_text(encoding="utf-8"))
    ).validate(json.loads(writer.dump_state(state)))


def test_backfill_after_migration_satisfies_complete_gate() -> None:
    state = _base()
    marked = writer.migrate_schema(state, "1.1", REASON)
    # 移行直後は、主根拠に設計適用が無いので 1.1 の完了ゲートを通らない。
    assert any("design_applications" in f for f in coverage.validate(state, require_complete=True))

    for qa_id in marked:
        writer.set_qa_design_applications(state, qa_id, _application(qa_id))

    assert coverage.validate(state, require_complete=True) == []
    for entry in state["qa_log"]:
        assert "legacy_exempt" not in entry
        if entry["id"] in marked:
            assert entry["design_application_provenance"] == {
                "mode": "legacy_backfill",
                "writer": "set-qa-design-applications",
            }


def test_primary_ref_with_existing_applications_is_left_untouched() -> None:
    state = _base()
    first = _primary_refs(state)[0]
    qa = next(entry for entry in state["qa_log"] if entry["id"] == first)
    qa["design_applications"] = _application(first)

    marked = writer.migrate_schema(state, "1.1", REASON)

    assert first not in marked
    assert "legacy_exempt" not in qa
    assert "design_application_provenance" not in qa


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda s: s.update(schema_version="1.1", design_application_contract_version="1.0"),
         "schema 1.0 の state だけ"),
        (lambda s: s["requirements_foundation"].pop("effective_source_refs"),
         "effective_source_refs"),
        (lambda s: next(e for e in s["qa_log"] if e["id"] == _primary_refs(s)[0])
         .update(design_applications=[{"principle": "形が崩れている"}]),
         "design_applications"),
        (lambda s: next(iter(next(iter(s["matrix"].values())).values()))
         .update(qa_ref="qa-not-in-log"),
         "qa_log に無い"),
    ],
)
def test_migration_is_fail_closed_and_writes_nothing(mutate, message: str) -> None:
    state = _base()
    mutate(state)
    before = copy.deepcopy(state)

    with pytest.raises(writer.TransitionError, match=message):
        writer.migrate_schema(state, "1.1", REASON)

    assert state == before


@pytest.mark.parametrize("to_version, reason", [("1.0", REASON), ("1.2", REASON), ("1.1", "  ")])
def test_migration_rejects_wrong_target_or_empty_reason(to_version: str, reason: str) -> None:
    state = _base()
    before = copy.deepcopy(state)
    with pytest.raises(writer.TransitionError):
        writer.migrate_schema(state, to_version, reason)
    assert state == before


def test_cli_writes_out_and_rejects_second_migration(tmp_path: Path) -> None:
    source = tmp_path / "spec-state.json"
    source.write_text(BASE_STATE.read_text(encoding="utf-8"), encoding="utf-8")
    out = tmp_path / "migrated.json"
    cmd = [sys.executable, "-B", str(WRITER), "migrate-schema", "--state", str(source),
           "--to", "1.1", "--legacy-reason", REASON]

    first = subprocess.run(cmd + ["--out", str(out)], capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    summary = json.loads(first.stderr.strip().splitlines()[-1])
    assert summary == {"migrated_to": "1.1", "legacy_exempt": _primary_refs(_base())}
    assert json.loads(out.read_text(encoding="utf-8"))["schema_version"] == "1.1"
    # --out を付けたので入力は変わらない。
    assert source.read_text(encoding="utf-8") == BASE_STATE.read_text(encoding="utf-8")

    second = subprocess.run(
        [sys.executable, "-B", str(WRITER), "migrate-schema", "--state", str(out),
         "--to", "1.1", "--legacy-reason", REASON],
        capture_output=True, text=True,
    )
    assert second.returncode == 1
    assert "schema 1.0 の state だけ" in second.stderr
