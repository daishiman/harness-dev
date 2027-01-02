#!/usr/bin/env python3
# /// script
# name: record-finalize-gates
# purpose: Phase 9 の検査を決まった順に走らせ、結果を intake.json の validation へ書き戻す。intake.json を作る手順 (build-intake-json.py か convert_md_to_json.py) の後に 1 回だけ呼ぶ。
# inputs:
#   - argv: <output_dir> (output/<hint>/。intake.md と intake.json を置く場所。公開写しの intake.json なら interview.json・purpose.json も読む)
# outputs:
#   - file: <output_dir>/intake.json (v2 は validation だけを書き戻す。公開写しは sections へ procedure と true_purpose を写してから validation を書き戻す。tmp に書いてから置き換える)
#   - stdout: 書き戻した validation の JSON
#   - exit: 0=すべて PASS / 1=FAIL (validation.failures[] に retry_phase) / 2=usage・intake.md か intake.json が無い・どちらの手順の intake.json でもない・公開写しなのに隣に context.json がある
# contexts: [C, E]
# network: false
# write-scope: <output_dir>/intake.json のみ
# dependencies: []
# requires-python: ">=3.10"
# ///
"""Phase 9 の検査を決まった順に走らせ、結果を intake.json の validation へ書き戻す。

受け付ける intake.json は次の 2 種類だけ。どちらでもなければ検査せず、書き換えもしない (exit 2)。
  - v2: build-intake-json.py が context.json から書いたもの (schema_version 2.0.0)。
        validation だけを書き換え、ほかの内容は写しも補いもしない。
  - 公開写し: render-intake-final.py が phase 成果物から書いた intake-publication.json を、
        convert_md_to_json.py が publication として埋め込んだもの (phase 成果物の経路)。
        interview.json の procedure と purpose.json の true_purpose をこの script が写す。
        隣に context.json があるとき (context.json の経路) と、旧形式の legacy_publication だけを持つときは
        受け付けない。publication.markdown_sha256 が今の intake.md と違うとき、または publication が今の
        phase 成果物から組み直した公開候補と違うときは render を FAIL にする (P9)。

順序 (入れ替えない):
  0. 公開写しのときだけ、publication.markdown_sha256 を今の intake.md と照らす。合えば、今の phase 成果物から
     render と同じ関数 (assemble_phase_report。読むだけで書かない) で公開候補を組み直し、publication と照らす。
     1 で写す true_purpose は今の成果物から取るので、render の後に成果物が変わっていると、
     Notion の本文 (publication) と引き渡しの §3 が食い違ったまま PASS になるため。
     procedure は本文に載らないので、procedure だけの変更はこの照合では違いにならない。
     どちらも違えば render の failure として 5 の schema 検証の結果と一緒に積む (品質ゲートの前提 1・2 には数えない)。
  1. 公開写しのときだけ、interview.json の procedure を sections.6_five_axes_summary.procedure へ、
     purpose.json の true_purpose を sections.3_purpose_excavator へ写す。無いものは補わず failure に積む。
  2. validate-procedure-completeness.py --interview の結果 (exit 0 でも 1 でも) を
     validation.procedure_completeness へ入れる。読む先は v2 なら intake.json、公開写しなら interview.json。
     合否は次の quality_gate が判定する。この script 自体が走らない (exit 0/1 以外・出力なし) ときは failure に積む。
  3. quality_gate.py --require-procedure intake.json。1・2 で failure が出ていれば、
     quality_gate.py の結果によらず validation.quality_gate を FAIL にする
     (入力の欠けや手順検査の不能は、品質ゲートの前提が崩れた状態として扱う)。
  4. cross_check.py intake.md intake.json
  5. 確定した validation を含む intake.json を schemas/output.schema.json で検証し、書き戻す。
     v2 はプラグインの references/intake.schema.json (cross-field rule を含む) でも検証する。

不変条件: exit 0 ⇔ validation.failures が空 ⇔ render・quality_gate・cross_check がすべて PASS。
差し戻し先 (retry_phase) の正本は references/validation-flow.md の表。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_PATH = Path(__file__).resolve()
PLUGIN_ROOT = SCRIPT_PATH.parents[3]
PLUGIN_SCRIPTS = PLUGIN_ROOT / "scripts"
INTAKE_SCHEMA = PLUGIN_ROOT / "references" / "intake.schema.json"
RENDER_SCRIPT = PLUGIN_SCRIPTS / "render-intake-final.py"
OUTPUT_SCHEMA = SCRIPT_PATH.parents[1] / "schemas" / "output.schema.json"
SCHEMA_VERSION = "2.0.0"

sys.path.insert(0, str(PLUGIN_SCRIPTS))
import _jsonschema_compat as jsonschema  # noqa: E402
from validate_intake_schema import _check_cross_field_rules  # noqa: E402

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


def schema_failures(where: str, schema_path: Path, intake: dict[str, Any], target: Path) -> list[dict[str, str]]:
    """schema_path で intake を検証する。intake.schema.json なら cross-field rule も当てる。"""
    try:
        schema = read_json(schema_path)
        validator = jsonschema.validators.validator_for(schema)
        validator.check_schema(schema)
        errors = sorted(validator(schema).iter_errors(intake), key=lambda e: list(map(str, e.absolute_path)))
    except (OSError, ValueError, jsonschema.SchemaError) as exc:
        return [failure(where, f"{schema_path.name} で検証できない: {exc}", RENDER_PHASE)]
    out = [
        failure(
            where,
            f"{schema_path.name} 不適合 ({'.'.join(map(str, error.absolute_path)) or '最上位'}): {error.message}",
            RENDER_PHASE,
        )
        for error in errors
    ]
    if schema_path == INTAKE_SCHEMA:
        out.extend(
            failure(where, f"{schema_path.name} の cross-field rule 不適合: {message}", RENDER_PHASE)
            for message in _check_cross_field_rules(schema, intake, target)
        )
    return out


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


def load_intake(intake_json: Path) -> tuple[bool, dict[str, Any]] | str:
    """(v2 か, intake) を返す。どちらの手順の intake.json でもないときは理由の文字列を返す。"""
    try:
        intake = read_json(intake_json)
    except (OSError, json.JSONDecodeError) as e:
        return f"intake.json を読めない: {e}"
    if not isinstance(intake, dict):
        return "intake.json が object でない"
    if intake.get("schema_version") == SCHEMA_VERSION:
        return True, intake
    if "publication" in intake:
        if (intake_json.parent / "context.json").exists():
            return ("公開写しの intake.json の隣に context.json がある。context.json の経路では build-intake-json.py "
                    "で v2 の intake.json を作り直す (公開写しと混ぜない)")
        return False, intake
    if "legacy_publication" in intake:
        return ("intake.json が旧形式の公開写し (legacy_publication) で、今の Phase 9 は作らない。context.json が"
                "あれば build-intake-json.py で、無ければ render-intake-final.py から convert_md_to_json.py までをやり直す")
    return (f"intake.json が v2 (schema_version {SCHEMA_VERSION}) でも公開写し (publication) "
            f"でもない (schema_version={intake.get('schema_version')!r})。build-intake-json.py で作り直すか、"
            "render-intake-final.py から convert_md_to_json.py までをやり直す")


def publication_failures(intake: dict[str, Any], intake_md: Path) -> list[dict[str, str]]:
    """公開写しの publication が今の intake.md から作られたかを markdown_sha256 で確かめる。"""
    publication = intake.get("publication")
    want = publication.get("markdown_sha256") if isinstance(publication, dict) else None
    got = hashlib.sha256(intake_md.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
    if want == got:
        return []
    return [failure("render", "intake.json の publication.markdown_sha256 が今の intake.md と違う。"
                    "render-intake-final.py から convert_md_to_json.py までをやり直す", RENDER_PHASE)]


def reassembly_failures(intake: dict[str, Any], out_dir: Path) -> list[dict[str, str]]:
    """今の phase 成果物から公開候補を組み直し、intake.json の publication と同じかを確かめる。"""
    spec = importlib.util.spec_from_file_location("render_intake_final_for_gates", RENDER_SCRIPT)
    renderer = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(renderer)
        _, projection = renderer.assemble_phase_report(out_dir)
    except (OSError, ValueError, jsonschema.ValidationError) as exc:
        # 成果物の欠け・不適合は render と同じく、その作り手の phase へ戻す。
        found = re.search(r"retry_phase=(P[1-9])", str(exc))
        return [failure("render", f"今の phase 成果物から公開候補を組み直せない: {exc}",
                        found.group(1) if found else RENDER_PHASE)]
    if json.loads(json.dumps(projection, ensure_ascii=False)) == intake.get("publication"):
        return []
    return [failure("render", "render の後に phase 成果物が変わり、intake.json の publication (Notion の本文) が"
                    "今の成果物から組み直した公開候補と違う。render-intake-final.py から convert_md_to_json.py "
                    "までをやり直す", RENDER_PHASE)]


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        sys.stderr.write("usage: record-finalize-gates.py <output_dir>\n")
        return 2
    out_dir = Path(argv[0]).resolve()
    intake_md = out_dir / "intake.md"
    intake_json = out_dir / "intake.json"
    if not intake_md.is_file() or not intake_json.is_file():
        sys.stderr.write("intake.md と intake.json が無い。render-intake-final.py の後に build-intake-json.py "
                         "か convert_md_to_json.py を先に走らせる\n")
        return 2
    loaded = load_intake(intake_json)
    if isinstance(loaded, str):
        sys.stderr.write(loaded + "\n")
        return 2
    is_v2, intake = loaded

    failures: list[dict[str, str]] = []
    # render の失敗は品質ゲートの前提 (1・2) とは別に数え、最後の schema 検証と一緒に積む。
    render_found = [] if is_v2 else publication_failures(intake, intake_md)
    if not is_v2 and not render_found:
        try:
            render_found = reassembly_failures(intake, out_dir)
        except jsonschema.SchemaError as exc:
            sys.stderr.write(f"record-finalize-gates: 同梱スキーマの不備: {exc}\n")
            return 2
    if is_v2:
        procedure_source: Path | None = intake_json
    else:
        interview_path = out_dir / "interview.json"
        interview = read_optional(interview_path, "P4", failures)
        purpose = read_optional(out_dir / "purpose.json", "P5", failures)
        copy_sources(intake, interview, purpose)
        procedure_source = interview_path if interview is not None else None

    validation: dict[str, Any] = {
        "render": "FAIL" if render_found else "PASS", "quality_gate": "PENDING", "cross_check": "PENDING",
        "failures": [],
    }
    if procedure_source is not None:
        rc, pc, err = run_script("validate-procedure-completeness.py", "--interview", procedure_source)
        if rc in (0, 1) and pc:
            validation["procedure_completeness"] = pc
        else:
            failures.append(failure("validate-procedure-completeness", err or f"exit {rc}", "P4"))
    intake["validation"] = validation
    write_json_atomic(intake_json, intake)

    pre_gate_failed = bool(failures)
    rc, qg, err = run_script("quality_gate.py", "--require-procedure", intake_json)
    validation["quality_gate"] = "PASS" if rc == 0 and not pre_gate_failed else "FAIL"
    if rc != 0:
        found = gate_failures(qg.get("checks", {}))
        failures.extend(found or [failure("quality_gate", err or f"exit {rc}", RENDER_PHASE)])

    rc, cc, err = run_script("cross_check.py", intake_md, intake_json)
    validation["cross_check"] = "PASS" if rc == 0 else "FAIL"
    if rc != 0:
        reason = json.dumps(cc.get("mismatches"), ensure_ascii=False) if cc else (err or f"exit {rc}")
        failures.append(failure("cross_check", reason, RENDER_PHASE))

    validation["failures"] = failures
    found = render_found + (schema_failures("intake_schema", INTAKE_SCHEMA, intake, intake_json) if is_v2 else [])
    found += schema_failures("output_schema", OUTPUT_SCHEMA, intake, intake_json)
    if found:
        validation["render"] = "FAIL"
        failures.extend(found)
    write_json_atomic(intake_json, intake)
    sys.stdout.write(json.dumps(validation, ensure_ascii=False, indent=2) + "\n")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
