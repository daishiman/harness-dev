"""Phase 1 の validate-kickoff-json.py が schema の制約 (qa_log・pain_ranking の要素・kebab-case) を
落とさず見て、違反は exit 1、壊れた入力は exit 2 を返す契約 (run-intake-kickoff の IN1・IN2)。"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft7Validator


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SKILL = PLUGIN_ROOT / "skills" / "run-intake-kickoff"
VALIDATOR = SKILL / "scripts" / "validate-kickoff-json.py"
SCHEMA = SKILL / "schemas" / "output.schema.json"

VALID = {
    "pattern": "A",
    "depth": "standard",
    "skill_name_hint": "summarize-survey",
    "pain_ranking": [{"task": "アンケート集計", "frequency_per_week": 3, "minutes_per_run": 45}],
    "initial_utterance": "集計を楽にしたい",
    "timestamp": "2026-12-12T01:00:00Z",
    "qa_log": [{"question": "どの型に近いですか", "answer": "A"}],
}


def _run(tmp_path: Path, payload: object | str) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "kickoff.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return subprocess.run([sys.executable, str(VALIDATOR), str(path)], capture_output=True, text=True)


def test_valid_kickoff_passes_validator_and_schema(tmp_path: Path) -> None:
    assert list(Draft7Validator(json.loads(SCHEMA.read_text(encoding="utf-8"))).iter_errors(VALID)) == []
    proc = _run(tmp_path, VALID)
    assert proc.returncode == 0, proc.stderr


@pytest.mark.parametrize(
    ("mutate", "needle"),
    [
        (lambda d: d.pop("qa_log"), "qa_log"),
        (lambda d: d.update(qa_log=[]), "qa_log"),
        (lambda d: d["pain_ranking"][0].pop("minutes_per_run"), "minutes_per_run"),
        (lambda d: d.update(skill_name_hint="Summarize_Survey"), "skill_name_hint"),
        (lambda d: d.update(timestamp="yesterday"), "timestamp"),
        (lambda d: d.update(extra=1), "extra"),
    ],
)
def test_violation_exits_1_and_names_the_field(tmp_path: Path, mutate, needle: str) -> None:
    data = json.loads(json.dumps(VALID))
    mutate(data)
    proc = _run(tmp_path, data)
    assert proc.returncode == 1
    assert needle in proc.stderr


def test_broken_json_exits_2(tmp_path: Path) -> None:
    assert _run(tmp_path, "{broken").returncode == 2
