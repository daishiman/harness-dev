#!/usr/bin/env python3
# /// script
# name: record-finalize-gates
# purpose: Phase 9 の検査を決まった順に走らせ、結果を intake.json の validation へ書き戻す。render-intake-final.py と convert_md_to_json.py の後に 1 回だけ呼ぶ。
# inputs:
#   - argv: <output_dir> (output/<hint>/。intake.md・intake.json・interview.json・purpose.json を置く場所)
# outputs:
#   - file: <output_dir>/intake.json (sections へ procedure と true_purpose を写し、validation を書き戻す。tmp に書いてから置き換える)
#   - stdout: 書き戻した validation の JSON
#   - exit: 0=すべて PASS / 1=FAIL (validation.failures[] に retry_phase) / 2=usage・intake.md か intake.json が無い
# contexts: [C, E]
# network: false
# write-scope: <output_dir>/intake.json のみ
# dependencies: []
# requires-python: ">=3.10"
# ///
"""Phase 9 の検査を決まった順に走らせ、結果を intake.json の validation へ書き戻す。

順序 (入れ替えない):
  1. interview.json の procedure を sections.6_five_axes_summary.procedure へ、
     purpose.json の true_purpose を sections.3_purpose_excavator へ写す。無いものは補わない。
  2. validate-procedure-completeness.py --interview interview.json の結果 (exit 0 でも 1 でも)
     を validation.procedure_completeness へ入れる。合否は次の quality_gate が判定する。
  3. quality_gate.py --require-procedure intake.json
  4. cross_check.py intake.md intake.json
  5. schemas/output.schema.json で確定後の intake.json を検証し、validation を書き戻す。

差し戻し先 (retry_phase) の正本は references/validation-flow.md の表。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_PATH = Path(__file__).resolve()
PLUGIN_SCRIPTS = SCRIPT_PATH.parents[3] / "scripts"
OUTPUT_SCHEMA = SCRIPT_PATH.parents[1] / "schemas" / "output.schema.json"

sys.path.insert(0, str(PLUGIN_SCRIPTS))
import _jsonschema_compat as jsonschema

# references/validation-flow.md の表と同じ値にする。
AXIS_PHASE = {
    "output_target": "P4",
    "info_source": "P4",
    "share_target": "P4",
    "knowledge_assets": "P4",
    "true_problem": "P5",
}
PROCEDURE_PHASE = {
    "missing_purpose": "P5",
    "missing_procedure": "P4",
    "missing_procedure_validation": "P4",
    "to_be_contamination_detected": "P4",
}
RENDER_PHASE = "P9"


def failure(where: str, reason: str, retry_phase: str) -> dict[str, str]:
    return {"where": where, "reason": reason, "retry_phase": retry_phase}


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def output_schema_failures(intake: dict[str, Any]) -> list[dict[str, str]]:
    try:
        schema = read_json(OUTPUT_SCHEMA)
        validator = jsonschema.validators.validator_for(schema)
        validator.check_schema(schema)
        errors = list(validator(schema).iter_errors(intake))
    except (OSError, ValueError, jsonschema.ValidationError) as exc:
        return [failure("output_schema", f"出力スキーマで検証できない: {exc}", RENDER_PHASE)]
    return [
        failure(
            "output_schema",
            f"出力スキーマ不適合 ({'.'.join(map(str, error.absolute_path)) or '最上位'}): {error.message}",
            RENDER_PHASE,
        )
        for error in errors
    ]


def write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".intake.", suffix=".json.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def run_script(name: str, *args: Path | str) -> tuple[int, dict[str, Any], str]:
    proc = subprocess.run(
        [sys.executable, str(PLUGIN_SCRIPTS / name), *map(str, args)],
        capture_output=True, text=True, check=False,
    )
    try:
        out = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except json.JSONDecodeError:
        out = {}
    return proc.returncode, out if isinstance(out, dict) else {}, proc.stderr.strip()


def read_optional(path: Path, phase: str, failures: list[dict[str, str]]) -> Any:
    if not path.is_file():
        failures.append(failure("input", f"{path.name} が無い", phase))
        return None
    try:
        return read_json(path)
    except (OSError, json.JSONDecodeError) as e:
        failures.append(failure("input", f"{path.name} を読めない: {e}", phase))
        return None


def copy_sources(intake: dict[str, Any], interview: Any, purpose: Any) -> None:
    sections = intake.get("sections")
    if not isinstance(sections, dict):
        sections = intake["sections"] = {}
    procedure = interview.get("procedure") if isinstance(interview, dict) else None
    if isinstance(procedure, dict):
        six = sections.get("6_five_axes_summary")
        if not isinstance(six, dict):
            six = sections["6_five_axes_summary"] = {}
        six["procedure"] = procedure
    tp = purpose.get("true_purpose") if isinstance(purpose, dict) else None
    if isinstance(tp, dict) and str(tp.get("verb_object", "")).strip():
        sections["3_purpose_excavator"] = {
            "true_purpose": tp["verb_object"],
            "underlying_motivation": tp.get("underlying_motivation", ""),
            "techniques_used": purpose.get("techniques_used", []),
            "rounds": len(purpose.get("rounds", [])),
            "agreement_loop_detected": purpose.get("agreement_loop_detected", False),
        }


def gate_failures(checks: dict[str, Any]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for name, res in checks.items():
        if not isinstance(res, dict) or res.get("ok", True):
            continue
        where = f"quality_gate.{name}"
        if name == "procedure_gate":
            for v in res.get("violations", []):
                out.append(failure(where, v, PROCEDURE_PHASE.get(v, "P4")))
        elif name == "check_completeness":
            for axis in res.get("placeholders", []):
                out.append(failure(where, f"{axis} が未記入", AXIS_PHASE.get(axis, "P4")))
        elif name == "validate_intake":
            for err in res.get("errors", []):
                axis = next((k for k in AXIS_PHASE if k in str(err)), None)
                phase = AXIS_PHASE[axis] if axis else ("P3" if "profile" in str(err) else RENDER_PHASE)
                out.append(failure(where, str(err), phase))
        elif name in ("intent_contract", "detect_contradictions"):
            out.append(failure(where, json.dumps(res, ensure_ascii=False), "P4"))
        else:
            out.append(failure(where, json.dumps(res, ensure_ascii=False), RENDER_PHASE))
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        sys.stderr.write("usage: record-finalize-gates.py <output_dir>\n")
        return 2
    out_dir = Path(argv[0]).resolve()
    intake_md = out_dir / "intake.md"
    intake_json = out_dir / "intake.json"
    if not intake_md.is_file() or not intake_json.is_file():
        sys.stderr.write("intake.md と intake.json が無い。render-intake-final.py と convert_md_to_json.py を先に走らせる\n")
        return 2
    try:
        intake = read_json(intake_json)
    except (OSError, json.JSONDecodeError) as e:
        sys.stderr.write(f"intake.json を読めない: {e}\n")
        return 2
    if not isinstance(intake, dict):
        sys.stderr.write("intake.json が object でない\n")
        return 2

    failures: list[dict[str, str]] = []
    interview_path = out_dir / "interview.json"
    interview = read_optional(interview_path, "P4", failures)
    purpose = read_optional(out_dir / "purpose.json", "P5", failures)
    copy_sources(intake, interview, purpose)

    validation: dict[str, Any] = {
        "render": "PASS", "quality_gate": "PENDING", "cross_check": "PENDING", "failures": [],
    }
    if interview is not None:
        rc, pc, err = run_script("validate-procedure-completeness.py", "--interview", interview_path)
        if rc in (0, 1) and pc:
            validation["procedure_completeness"] = pc
        else:
            failures.append(failure("validate-procedure-completeness", err or f"exit {rc}", "P4"))
    intake["validation"] = validation
    write_json_atomic(intake_json, intake)

    rc, qg, err = run_script("quality_gate.py", "--require-procedure", intake_json)
    validation["quality_gate"] = "PASS" if rc == 0 and not failures else "FAIL"
    if rc != 0:
        found = gate_failures(qg.get("checks", {}))
        failures.extend(found or [failure("quality_gate", err or f"exit {rc}", RENDER_PHASE)])

    rc, cc, err = run_script("cross_check.py", intake_md, intake_json)
    validation["cross_check"] = "PASS" if rc == 0 else "FAIL"
    if rc != 0:
        reason = json.dumps(cc.get("mismatches"), ensure_ascii=False) if cc else (err or f"exit {rc}")
        failures.append(failure("cross_check", reason, RENDER_PHASE))

    validation["failures"] = failures
    schema_failures = output_schema_failures(intake)
    if schema_failures:
        validation["render"] = "FAIL"
        failures.extend(schema_failures)
    write_json_atomic(intake_json, intake)
    sys.stdout.write(json.dumps(validation, ensure_ascii=False, indent=2) + "\n")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
