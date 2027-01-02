"""統合された改善の入口と、既存契約の参照を検査する。"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import feedback_contract_ssot as FC  # noqa: E402

BUILD = ROOT / "plugins/harness-creator/skills/run-build-skill"
SKILL_MD = BUILD / "SKILL.md"
GOAL_SPEC_SCHEMA = BUILD / "schemas/goal-spec.schema.json"
VALIDATE_FRONTMATTER = ROOT / "plugins/skill-governance-lint/scripts/validate-frontmatter.py"


def _frontmatter() -> dict:
    text = SKILL_MD.read_text(encoding="utf-8")
    return yaml.safe_load(text.split("---", 2)[1])


def test_validate_frontmatter_passes():
    proc = subprocess.run(
        [sys.executable, str(VALIDATE_FRONTMATTER), str(SKILL_MD)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_feedback_contract_criteria_pass_ssot():
    fm = _frontmatter()
    criteria = fm["feedback_contract"]["criteria"]
    assert FC.validate_criteria(criteria) == []
    # criteria は genuine 導出 (fallback 同語反復の焼き込みでない)
    assert not any(FC.is_fallback_text(c["text"]) for c in criteria)


def test_common_core_keys_present():
    fm = _frontmatter()
    for key in ("name", "description", "kind", "version", "owner"):
        assert fm.get(key), f"commonCore 必須キー欠落: {key}"
    assert fm["kind"] == "run"
    assert fm["name"] == "run-build-skill"
    assert (ROOT / fm["source"]).exists()


# --- SSOT parity (dangling 参照防止) -----------------------------------------



def test_unified_improvement_compares_one_change_and_keeps_evidence():
    section = SKILL_MD.read_text(encoding="utf-8").split("## 改善", 1)[1].split("## 生成", 1)[0]
    assert "一件ずつ" in section
    assert 'compare "<before.json>" "<after.json>"' in section
    assert "references/measurement-evidence.md" in section


def test_unified_improvement_keeps_authorization_bounds():
    body = SKILL_MD.read_text(encoding="utf-8")
    assert "承認済みの差分" in body
    assert "依頼された範囲内で差分を戻す" in body
    assert "書込みの許可が無ければ" in body
    assert "独立した読み取り専用の文脈" in body


def test_engine_closure_includes_self():
    assert FC.requires_subject_copy("harness-creator", "run-build-skill")
    assert not FC.requires_subject_copy("harness-creator", "run-skill-rename")


def test_existing_goal_spec_keeps_optional_forbidden_loosening_field():
    schema = json.loads(GOAL_SPEC_SCHEMA.read_text(encoding="utf-8"))
    assert "forbidden_loosening" in schema["properties"]
    assert "forbidden_loosening" not in schema.get("required", [])


def test_completion_retry_has_a_limit():
    body = SKILL_MD.read_text(encoding="utf-8").split("## 完了検査", 1)[1].split("\n## ", 1)[0]
    assert "書き手と別の読み取り専用の文脈" in body
    assert "最後に 1 回" in body
    assert "harness-calibration-canon.md#完了検査の回数と書き戻し" in body
    canon = (BUILD.parents[1] / "references/harness-calibration-canon.md").read_text(encoding="utf-8")
    retry = canon.split("### 完了検査の回数と書き戻し", 1)[1].split("\n## ", 1)[0]
    assert "判定が返らないときは一回だけ起動し直し" in retry
    assert "直した条件だけを一回検査し直す" in retry
