"""Phase 11 の next-action.json の最終形の検査 (run-intake-next-action の IN1・IN2)。

- validate-next-action.py: schema・mode-catalog.md の phase・mode=D の分割案を見て、違反は exit 1、
  壊れた入力は exit 2。
- decide-mode.py: kickoff.pattern が未知なら exit 3 で書き出さない。phase 表は mode-catalog.md と一致。
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN_ROOT / "skills" / "run-intake-next-action" / "scripts"
VALIDATOR = SCRIPTS / "validate-next-action.py"
DECIDE = SCRIPTS / "decide-mode.py"

VALID = {
    "mode": "A",
    "reason": "kickoff.pattern=A を採用",
    "multi_skill_suspicion": False,
    "split_candidates": [],
    "confirmed_with_user": False,
    "handoff_target": "harness-creator",
    "harness_creator_handoff_phase": "Step 1 (elicit)",
}


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run(tmp_path: Path, payload: object | str) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "next-action.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return subprocess.run([sys.executable, str(VALIDATOR), str(path)], capture_output=True, text=True)


def test_valid_passes(tmp_path: Path) -> None:
    proc = _run(tmp_path, VALID)
    assert proc.returncode == 0, proc.stderr


def test_mode_d_with_split_candidates_passes(tmp_path: Path) -> None:
    data = {
        **VALID,
        "mode": "D",
        "multi_skill_suspicion": True,
        "split_candidates": [{"name": "collect", "responsibility": "集める"}],
        "harness_creator_handoff_phase": "Step 1 (elicit, split first)",
    }
    assert _run(tmp_path, data).returncode == 0


@pytest.mark.parametrize(
    ("patch", "needle"),
    [
        ({"mode": "D", "harness_creator_handoff_phase": "Step 1 (elicit, split first)"}, "split_candidates"),
        ({"mode": "E"}, "harness_creator_handoff_phase"),
        ({"mode": "P", "harness_creator_handoff_phase": "R1 (elicit-goal)"}, "handoff_target"),
        ({"handoff_target": "plugin-dev-planner"}, "handoff_target"),
        ({"extra": 1}, "extra"),
        ({"mode": "Z"}, "mode"),
    ],
)
def test_violation_exits_1_and_names_the_field(tmp_path: Path, patch: dict, needle: str) -> None:
    proc = _run(tmp_path, {**VALID, **patch})
    assert proc.returncode == 1
    assert needle in proc.stderr


def test_broken_json_exits_2(tmp_path: Path) -> None:
    assert _run(tmp_path, "{broken").returncode == 2


def test_emit_phase_can_retry_fixable_validator_failures(tmp_path: Path) -> None:
    manifest_path = SCRIPTS.parent / "workflow-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    emit = next(phase for phase in manifest["phases"] if phase["id"] == "P4-emit")
    assert emit["exitHook"] == VALIDATOR.stem

    draft = {**VALID, "harness_creator_handoff_phase": "R1 (elicit-goal)"}
    violation = _run(tmp_path, draft)
    assert violation.returncode == 1
    assert violation.returncode not in emit["fatal_exit_codes"]

    assert _run(tmp_path, VALID).returncode == 0
    invalid_input = _run(tmp_path, "{broken")
    assert invalid_input.returncode == 2
    assert invalid_input.returncode in emit["fatal_exit_codes"]


def test_decide_mode_phase_table_matches_catalog() -> None:
    decide = _load(DECIDE, "decide_mode_for_catalog")
    validator = _load(VALIDATOR, "validate_next_action_for_catalog")
    assert decide.HANDOFF_PHASE == validator.catalog_phases()


def test_decide_mode_unknown_pattern_exits_3_without_writing(tmp_path: Path) -> None:
    inputs = {
        "kickoff": {"pattern": "Z"},
        "purpose": {"true_purpose": {"verb_object": "議事録を要約する"}},
        "options": {},
        "summary": {},
    }
    argv = [sys.executable, str(DECIDE), "--allow-skip"]
    for name, payload in inputs.items():
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        argv += [f"--{name}", str(path)]
    out = tmp_path / "next-action.json"
    argv += ["--out", str(out)]
    env = {**os.environ, "INTAKE_ALLOW_SKIP_PUBLISH_GATE": "1"}
    proc = subprocess.run(argv, capture_output=True, text=True, env=env)
    assert proc.returncode == 3
    assert "kickoff.pattern" in proc.stderr
    assert not out.exists()
