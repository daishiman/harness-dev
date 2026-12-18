"""P5 を SKIP した経路の intake.json が schema と P10 の公開前 hook を通り、深掘りした経路では通らない契約。"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = PLUGIN_ROOT / "scripts" / "validate_intake_schema.py"
P10_HOOK = PLUGIN_ROOT / "hooks" / "pre-publish-schema-validate.py"
BASE_INTAKE = PLUGIN_ROOT / "fixtures" / "example-team-onboarding" / "intake.json"
SCHEMA = PLUGIN_ROOT / "references" / "intake.schema.json"
SKIP_MARK = "skip:needs_excavation=false"


def _env() -> dict:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    return env


def write_output(tmp_path: Path, *, techniques, needs_excavation=False, interview=True,
                 source_techniques=None) -> Path:
    """output/<hint>/ に intake.json とその出所を置く。"""
    out = tmp_path / "output" / "team-onboarding"
    out.mkdir(parents=True)
    intake = json.loads(BASE_INTAKE.read_text(encoding="utf-8"))
    section = intake["sections"]["3_purpose_excavator"]
    if techniques is not None:
        section["techniques_used"] = copy.deepcopy(techniques)
    if techniques == [SKIP_MARK]:
        section["rounds"] = 3  # SKIP 経路の rounds は interview.json の rounds[] の件数
    (out / "intake.json").write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
    if interview:
        payload = {"needs_excavation": needs_excavation, "abstract_answers": []}
        (out / "interview.json").write_text(json.dumps(payload), encoding="utf-8")
    source = section["techniques_used"] if source_techniques is None else source_techniques
    (out / "purpose.json").write_text(json.dumps({"techniques_used": source}), encoding="utf-8")
    return out / "intake.json"


def validate(intake_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", "-B", str(VALIDATOR), str(intake_path)],
        capture_output=True, text=True, env=_env(), check=False,
    )


def run_p10_hook(intake_path: Path) -> subprocess.CompletedProcess:
    command = f"python3 {PLUGIN_ROOT}/scripts/intake_publish_pipeline.py --intake {intake_path} --dry-run"
    payload = {"tool_input": {"command": command}, "cwd": str(intake_path.parent)}
    return subprocess.run(
        [sys.executable, str(P10_HOOK)],
        input=json.dumps(payload), capture_output=True, text=True, env=_env(), check=False,
    )


def test_skip_path_intake_passes_schema_and_p10_hook(tmp_path):
    intake_path = write_output(tmp_path, techniques=[SKIP_MARK], needs_excavation=False)

    result = validate(intake_path)
    assert result.returncode == 0, result.stderr

    hook = run_p10_hook(intake_path)
    assert hook.returncode == 0, hook.stderr
    assert "PASS" in hook.stderr


def canonical_techniques():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return schema["$defs"]["purpose_excavator"]["properties"]["techniques_used"]["items"]["enum"]


@pytest.mark.parametrize("technique", canonical_techniques())
def test_each_canonical_technique_or_marker_passes_in_its_phase5_path(tmp_path, technique):
    intake_path = write_output(tmp_path, techniques=[technique], needs_excavation=technique != SKIP_MARK)

    assert validate(intake_path).returncode == 0
    assert run_p10_hook(intake_path).returncode == 0


def test_fallback_excavation_accepts_pain_story_when_skip_generation_exits_1(tmp_path):
    intake_path = write_output(tmp_path, techniques=["pain_story"], needs_excavation=False)
    builder = PLUGIN_ROOT / "skills/run-skill-intake/scripts/build-skipped-purpose.py"
    attempt = subprocess.run(
        [sys.executable, "-I", "-B", str(builder), str(intake_path.with_name("interview.json")),
         "--out", str(tmp_path / "skip-purpose.json")],
        capture_output=True, text=True, check=False,
    )
    assert attempt.returncode == 1
    assert validate(intake_path).returncode == 0
    assert run_p10_hook(intake_path).returncode == 0


@pytest.mark.parametrize(("source", "written", "needs_excavation"), [
    ([SKIP_MARK], ["reverse_brief", "5whys", "tacit_extraction"], False),
    (["5whys"], [SKIP_MARK], False),
    (["5whys"], ["5whys", "jtbd"], True),
    (["5whys", "jtbd"], ["5whys"], True),
    (["5whys", "jtbd"], ["jtbd", "5whys"], True),
])
def test_techniques_must_match_purpose_in_both_directions(tmp_path, source, written, needs_excavation):
    intake_path = write_output(tmp_path, techniques=written, needs_excavation=needs_excavation,
                               source_techniques=source)
    result = validate(intake_path)
    assert result.returncode == 1, result.stderr
    assert "excavation_techniques_match_purpose" in result.stderr
    assert run_p10_hook(intake_path).returncode == 2


@pytest.mark.parametrize("source", [None, b"invalid json", b"{}"])
def test_purpose_source_missing_or_unreadable_fails_closed(tmp_path, source):
    intake_path = write_output(tmp_path, techniques=["pain_story"], needs_excavation=True)
    source_path = intake_path.with_name("purpose.json")
    if source is None:
        source_path.unlink()
    else:
        source_path.write_bytes(source)
    result = validate(intake_path)
    assert result.returncode == 1
    assert "excavation_techniques_match_purpose" in result.stderr
    assert "fail-closed" in result.stderr


@pytest.mark.parametrize(
    ("case", "techniques", "needs_excavation", "interview", "message"),
    [
        ("deep-interview", [SKIP_MARK], True, True, "excavation_skip_matches_interview"),
        ("needs-excavation-as-int", [SKIP_MARK], 0, True, "excavation_skip_matches_interview"),
        ("no-interview", [SKIP_MARK], False, False, "fail-closed"),
        ("mixed-with-technique", [SKIP_MARK, "5whys"], False, True, "techniques_used"),
        ("mixed-with-technique-reversed", ["5whys", SKIP_MARK], False, True, "techniques_used"),
        ("multiple-skip-marks", [SKIP_MARK, SKIP_MARK], False, True, "techniques_used"),
        ("empty", [], False, True, "techniques_used"),
        ("unknown-mark", ["skip:other"], False, True, "techniques_used"),
        ("display-name", ["Pain Story"], True, True, "techniques_used"),
    ],
)
def test_skip_mark_outside_skip_path_is_rejected(tmp_path, case, techniques, needs_excavation, interview, message):
    intake_path = write_output(
        tmp_path, techniques=techniques, needs_excavation=needs_excavation, interview=interview
    )

    result = validate(intake_path)
    assert result.returncode == 1, (case, result.stderr)
    assert message in result.stderr, (case, result.stderr)

    hook = run_p10_hook(intake_path)
    assert hook.returncode == 2, (case, hook.stderr)
    assert "BLOCK" in hook.stderr
