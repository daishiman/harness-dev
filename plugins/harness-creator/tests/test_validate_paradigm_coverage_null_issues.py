"""findings.json の issues が配列でないとき、schema 違反として exit 1 で止まることを固定する。

findings.schema.json は paradigm_finding.issues を必須の array にしている。null は schema 違反なので、
validator は「issues must be a list」を出して exit 1 で止まらなければならない。condition_matrix の照合で
型を確かめずに issues を回すと、null で TypeError の traceback になり、その error に届かない。
対照として、効く所見の無い思考法を issues: [] で出す形（所見なし）は通ることも確かめる。
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/run-elegant-review/scripts/validate-paradigm-coverage.py"
)


def _load_script():
    spec = importlib.util.spec_from_file_location("validate_paradigm_coverage", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _no_finding_document(mod) -> dict:
    conditions = ("C1", "C2", "C3", "C4")
    findings = []
    for pid in mod.PARADIGMS:
        name, category, agent = mod.EXPECTED_META[pid]
        findings.append({
            "paradigm_id": pid,
            "paradigm_name": name,
            "category": category,
            "agent": agent,
            "observations": [f"所見なし: {name} を当てたが、効く矛盾や漏れは無かった"],
            "condition_matrix": {c: {"verdict": "PASS", "evidence": ["確認した節"]} for c in conditions},
            "issues": [],
        })
    return {
        "paradigm_findings": findings,
        "variable_abstraction": [],
        "thought_method_coverage": {
            "used": [mod.EXPECTED_META[pid][0] for pid in mod.PARADIGMS],
            "skipped_with_reason": [],
            "total": 30,
        },
    }


def _run(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--strict-signal", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_null_issues_is_schema_violation_not_traceback(tmp_path: Path) -> None:
    mod = _load_script()
    document = _no_finding_document(mod)

    baseline = tmp_path / "no-finding.json"
    baseline.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    ok = _run(baseline)
    assert ok.returncode == 0, ok.stderr

    first = document["paradigm_findings"][0]
    first["issues"] = None
    broken = tmp_path / "null-issues.json"
    broken.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    result = _run(broken)
    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    assert f"paradigm {first['paradigm_id']}: issues must be a list" in result.stderr


SCRIPTS = SCRIPT.parent


def _run_cli(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_null_issues_stops_verdict_and_report(tmp_path: Path) -> None:
    """verdict と report の導出も、issues が null の findings を 0 件と数えずに exit 2 で止まる。

    0 件と数えると fail_counts が全て 0 になり、壊れた findings から 4 条件 PASS の verdict が出る。
    """
    mod = _load_script()
    document = _no_finding_document(mod)
    first = document["paradigm_findings"][0]
    first["issues"] = None
    findings = tmp_path / "findings.json"
    findings.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")

    verdict = tmp_path / "verdict.json"
    v = _run_cli(
        "build-verdict.py", "--findings", str(findings), "--verdict", str(verdict),
        "--plugin", "p", "--skill", "s", "--scope-mode", "skill",
    )
    assert v.returncode == 2
    assert "Traceback" not in v.stderr
    assert f"paradigm {first['paradigm_id']}: issues must be a list" in v.stderr
    assert not verdict.exists()

    report = tmp_path / "review-skill.md"
    report.write_text("# review\n", encoding="utf-8")
    r = _run_cli("build-review-report.py", "--findings", str(findings), "--report", str(report), "--init")
    assert r.returncode == 2
    assert "Traceback" not in r.stderr
    assert report.read_text(encoding="utf-8") == "# review\n"
