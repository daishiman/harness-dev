"""render-skill-brief.py の機能テスト (島B (iv): inventory→skill-brief の決定論射影器)。

golden 実データに対する round-trip (射影出力の実 schema 突合) は
test_minimal_omission_and_roundtrip.py が担う。本テストは射影ロジック単体
(planner キー除去 / skill_kind→kind 写像 / 非 skill 拒否 / schema 突合検査器) と
CLI 契約 (exit code・--self-test) を縛る。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import component_entry, write_inventory

_SKILL_DIR = Path(__file__).resolve().parents[1]
_SCRIPT = _SKILL_DIR / "scripts" / "render-skill-brief.py"
_GOLDEN_INVENTORY = _SKILL_DIR / "examples" / "sample-plan" / "component-inventory.json"


def _run(*args: str) -> subprocess.CompletedProcess:
    """CI と同じ skill dir cwd から subprocess 実行する。"""
    return subprocess.run(
        [sys.executable, str(_SCRIPT), *args],
        cwd=str(_SKILL_DIR),
        capture_output=True,
        text=True,
    )


def test_self_test_green():
    """--self-test (射影・kind 解決・非 skill 拒否・schema 突合の内部 fixture) が exit0。"""
    result = _run("--self-test")
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout


def test_main_projects_golden_c01_clean_json():
    """golden inventory の C01 射影が exit0 で、stdout が planner キーを含まない brief JSON。"""
    result = _run("--inventory", str(_GOLDEN_INVENTORY), "--component", "C01")
    assert result.returncode == 0, result.stderr
    brief = json.loads(result.stdout)
    assert brief["kind"] == "run" and brief["skill_name"]
    assert not set(brief) & set(json.loads('["id","component_kind","builder","quality_gates","skill_kind"]')), (
        "planner 固有キーが brief へ漏れている"
    )


def test_main_out_writes_brief_path(tmp_path):
    """--out が brief_path (handoff build_args の宣言先) へ書き出し、stdout/再実行が決定論。"""
    out = tmp_path / "briefs" / "skill-brief-C01.json"
    assert _run("--inventory", str(_GOLDEN_INVENTORY), "--component", "C01", "--out", str(out)).returncode == 0
    first = out.read_text(encoding="utf-8")
    assert _run("--inventory", str(_GOLDEN_INVENTORY), "--component", "C01", "--out", str(out)).returncode == 0
    assert out.read_text(encoding="utf-8") == first, "同一 inventory の射影が byte 同一でない (再現性違反)"


def _plan_with_goal_spec(tmp_path, goal_spec):
    """golden inventory を tmp の plan dir へ写し、隣に goal-spec.json を置く。"""
    plan = tmp_path / "plan"
    plan.mkdir()
    inventory = plan / "component-inventory.json"
    inventory.write_text(_GOLDEN_INVENTORY.read_text(encoding="utf-8"), encoding="utf-8")
    (plan / "goal-spec.json").write_text(json.dumps(goal_spec, ensure_ascii=False), encoding="utf-8")
    return inventory


def test_main_copies_user_request_from_adjacent_goal_spec(tmp_path):
    """inventory 隣の goal-spec.json の user_request_verbatim が brief へ写る (初稿診断の正本を build まで運ぶ)。"""
    inventory = _plan_with_goal_spec(tmp_path, {"user_request_verbatim": "依頼の原文"})
    result = _run("--inventory", str(inventory), "--component", "C01")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["user_request_verbatim"] == "依頼の原文"


def test_main_without_user_request_keeps_brief_unchanged(tmp_path):
    """goal-spec に原文が無ければ golden と byte 同一 (既存 plan の射影を変えない)。"""
    inventory = _plan_with_goal_spec(tmp_path, {"purpose": "p"})
    result = _run("--inventory", str(inventory), "--component", "C01")
    golden = _run("--inventory", str(_GOLDEN_INVENTORY), "--component", "C01")
    assert result.returncode == 0, result.stderr
    assert result.stdout == golden.stdout


def test_main_explicit_missing_goal_spec_exit2(tmp_path):
    result = _run("--inventory", str(_GOLDEN_INVENTORY), "--component", "C01", "--goal-spec", str(tmp_path / "ghost.json"))
    assert result.returncode == 2
    assert "goal-spec.json が見つからない" in result.stderr


def test_project_brief_keeps_component_user_request(skill_brief, specfm_mod):
    """component 自身が原文を持つときは goal-spec 側で上書きしない。"""
    comp = specfm_mod.minimal_frontmatter("skill", spec_id="C01", skill_kind="run")
    comp["user_request_verbatim"] = "component の原文"
    assert skill_brief.project_brief(comp, "goal-spec の原文")["user_request_verbatim"] == "component の原文"


def test_main_usage_and_missing_component_exit2(tmp_path):
    """引数不足・inventory 不在・component 不在は usage error (exit 2)。"""
    assert _run().returncode == 2
    assert _run("--inventory", str(tmp_path / "ghost.json"), "--component", "C01").returncode == 2
    result = _run("--inventory", str(_GOLDEN_INVENTORY), "--component", "C99")
    assert result.returncode == 2
    assert "C99" in result.stderr


def test_main_non_skill_component_exit1(tmp_path):
    """非 skill component の射影指定は violation (exit 1) で明示拒否する。"""
    inventory = write_inventory(tmp_path, [component_entry("C04", "hook")])
    result = _run("--inventory", str(inventory), "--component", "C04")
    assert result.returncode == 1
    assert "skill のみ" in result.stderr


def test_project_brief_removes_planner_keys_and_renames_kind(skill_brief, specfm_mod):
    """射影が planner 固有キーを除去し skill_kind→kind へ写像、base required を保持する。"""
    comp = component_entry("C01", "skill", skill_kind="run")
    comp["couples_with"] = ["C02"]
    comp["goal_seek"] = {"engine": "inline", "fork": "inline", "max_loops": 5}
    brief = skill_brief.project_brief(comp)
    assert brief["kind"] == "run"
    assert brief["goal_seek"] == comp["goal_seek"]
    assert "couples_with" not in brief
    assert not set(brief) & (skill_brief.PLANNER_ONLY_KEYS | {"skill_kind"})
    assert [f for f in specfm_mod.SKILL_BRIEF_FIELDS if f not in brief] == []
    # 通常の計画で必要な 14 項目が先頭 (byte 再現性の安定順)
    assert list(brief)[: len(specfm_mod.PLANNED_SKILL_BRIEF_FIELDS)] == list(specfm_mod.PLANNED_SKILL_BRIEF_FIELDS)


def test_validate_against_schema_distinguishes_plan_and_migration(skill_brief):
    schema_path = skill_brief.find_schema_path()
    assert schema_path is not None
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    brief = {
        "skill_name": "assign-sample",
        "kind": "assign",
        "trigger_conditions": ["依頼を受けたとき"],
        "output_contract": "判定を返す",
    }

    normal_errors = skill_brief.validate_against_schema(brief, schema)
    assert any(error.endswith(": prefix") for error in normal_errors)
    assert any(error.endswith(": responsibilities") for error in normal_errors)

    migration = {**brief, "origin_heading": "移行する節"}
    migration_errors = skill_brief.validate_against_schema(migration, schema)
    assert any(error.endswith(": source_tier") for error in migration_errors)
    assert not any(error.endswith((": prefix", ": responsibilities", ": pair")) for error in migration_errors)
    evaluator = {**migration, "skill_name": "assign-sample-evaluator"}
    assert any(error.endswith(": pair") for error in skill_brief.validate_against_schema(evaluator, schema))


def test_validate_against_schema_detects_missing_and_extras(skill_brief):
    """schema 突合検査器が base/allOf required 欠落と余剰キーを検出する (負例)。"""
    schema = {
        "required": ["skill_name", "kind"],
        "properties": {"skill_name": {}, "kind": {}, "goal": {}},
        "allOf": [{
            "if": {"properties": {"kind": {"enum": ["run"]}}},
            "then": {"required": ["goal"]},
        }],
    }
    errs = skill_brief.validate_against_schema({"kind": "run", "planner_leak": 1}, schema)
    assert any("base required 欠落: skill_name" in e for e in errs)
    assert any("余剰キー" in e and "planner_leak" in e for e in errs)
    assert any("条件付き required 欠落: goal" in e for e in errs)
    # 正例: 充足 brief は違反 0
    assert skill_brief.validate_against_schema({"skill_name": "run-x", "kind": "run", "goal": "g"}, schema) == []


def test_project_brief_drops_features_predicate(skill_brief):
    """features は G1 knowledge_loop の opt-in を表す plan 側の述語なので brief へ写さない。"""
    comp = component_entry("C01", "skill", skill_kind="run", features=["knowledge_loop"])
    brief = skill_brief.project_brief(comp)
    assert "features" not in brief
    schema = json.loads(skill_brief.find_schema_path().read_text(encoding="utf-8"))
    assert not any("features" in e for e in skill_brief.validate_against_schema(brief, schema))


def test_validate_against_schema_forbids_pair_outside_assign(skill_brief):
    """上流 allOf の $ref (`$defs.pair_for_assign`) を解き、assign 以外の pair を拒む。"""
    schema = json.loads(skill_brief.find_schema_path().read_text(encoding="utf-8"))
    run_brief = {"skill_name": "run-sample", "kind": "run", "pair": "assign-sample-evaluator"}
    assert "実 schema allOf が禁じるキーがある: pair" in skill_brief.validate_against_schema(run_brief, schema)
    assign_brief = {**run_brief, "skill_name": "assign-sample-evaluator", "kind": "assign"}
    assert not any("禁じるキー" in e for e in skill_brief.validate_against_schema(assign_brief, schema))


def test_validate_against_schema_reports_unresolved_ref(skill_brief):
    """解けない $ref は読み飛ばさず違反にする (規則が黙って消えるのを防ぐ)。"""
    schema = {"properties": {"skill_name": {}}, "allOf": [{"$ref": "#/$defs/missing"}]}
    assert skill_brief.validate_against_schema({"skill_name": "run-x"}, schema) == [
        "実 schema allOf の $ref を解けない: #/$defs/missing"
    ]


def _golden_brief_and_schema(skill_brief):
    """手本 inventory の最初の skill component を射影した、実 schema に適合する brief を返す。"""
    inventory = json.loads(_GOLDEN_INVENTORY.read_text(encoding="utf-8"))
    comp = next(c for c in inventory["components"] if c["component_kind"] == "skill")
    schema = json.loads(skill_brief.find_schema_path().read_text(encoding="utf-8"))
    brief = skill_brief.project_brief(comp)
    assert skill_brief.validate_against_schema(brief, schema) == []
    return brief, schema


def test_validate_against_schema_checks_values_not_only_keys(skill_brief):
    """キーの有無だけでなく、件数・長さ・pattern の条件も plan の時点で拒む (後段の変換で初めて落ちない)。"""
    brief, schema = _golden_brief_and_schema(skill_brief)
    one_trigger = {**brief, "trigger_conditions": brief["trigger_conditions"][:1]}
    assert "実 schema の型・値の条件に合わない: $.trigger_conditions (minItems: 2)" in (
        skill_brief.validate_against_schema(one_trigger, schema)
    )
    long_boundary = {**brief, "boundary": "x" * 201}
    assert "実 schema の型・値の条件に合わない: $.boundary (maxLength: 200)" in (
        skill_brief.validate_against_schema(long_boundary, schema)
    )
    bad_name = {**brief, "skill_name": "run-Notion"}
    assert "実 schema の型・値の条件に合わない: $.skill_name (pattern)" in (
        skill_brief.validate_against_schema(bad_name, schema)
    )


def test_validate_against_schema_applies_branch_const_for_prefix(skill_brief):
    """allOf の then が課す prefix→kind の const を評価する (required と禁止キーだけを見ない)。"""
    brief, schema = _golden_brief_and_schema(skill_brief)
    mismatch = {**brief, "prefix": "assign"}
    assert skill_brief.validate_against_schema(mismatch, schema) == [
        '実 schema allOf の条件に合わない: $.kind (const: "assign")'
    ]


def test_validate_against_schema_rejects_name_prefix_kind_mismatch(skill_brief):
    """run-build-skill の brief 変換が拒む、skill_name の接頭辞と kind の不一致を先に拒む。"""
    brief, schema = _golden_brief_and_schema(skill_brief)
    mismatch = {**brief, "kind": "assign", "prefix": "assign"}
    assert skill_brief.validate_against_schema(mismatch, schema) == [
        f"skill_name の接頭辞と kind が一致しない (run-build-skill の brief 変換が拒む): {brief['skill_name']} / assign"
    ]


def test_validate_against_schema_reports_unknown_keyword(skill_brief):
    """評価しない語彙が schema に現れたら違反にする (上流が語彙を足したとき黙って通さない)。"""
    schema = {"properties": {"skill_name": {"type": "string", "oneOf": [{"maxLength": 10}]}}}
    errs = skill_brief.validate_against_schema({"skill_name": "run-x"}, schema)
    assert errs == ["実 schema に本 script が評価しない語彙がある (評価器の追従が要る): ['oneOf']"]


def _golden_skill_component():
    inventory = json.loads(_GOLDEN_INVENTORY.read_text(encoding="utf-8"))
    return next(c for c in inventory["components"] if c["component_kind"] == "skill")


def test_project_brief_carries_criteria_into_checklist(skill_brief):
    """schema に無い feedback_contract の代わりに、各 criterion の text を checklist の末尾へ足す。"""
    comp = _golden_skill_component()
    brief = skill_brief.project_brief(comp)
    texts = [c["text"] for c in comp["feedback_contract"]["criteria"]]
    assert "feedback_contract" not in brief
    assert brief["checklist"] == comp["checklist"] + texts
    assert skill_brief.criteria_carry_errors(comp, brief) == []


def test_project_brief_does_not_repeat_criterion_already_in_checklist(skill_brief):
    """checklist が既に持つ criterion は二重に足さない (宣言順は保つ)。"""
    comp = _golden_skill_component()
    first = comp["feedback_contract"]["criteria"][0]["text"]
    comp = {**comp, "checklist": [first, *comp["checklist"]]}
    brief = skill_brief.project_brief(comp)
    assert brief["checklist"].count(first) == 1
    assert brief["checklist"][0] == first


def test_criteria_carry_errors_reports_criterion_missing_from_checklist(skill_brief):
    """checklist に載らない criterion は L4 の完了条件へ届かないので違反として返す。"""
    comp = _golden_skill_component()
    brief = {**skill_brief.project_brief(comp), "checklist": list(comp["checklist"])}
    missing = comp["feedback_contract"]["criteria"][1]["text"]
    errs = skill_brief.criteria_carry_errors(comp, brief)
    assert f"feedback_contract の criterion が brief の checklist に無い (L4 の完了条件へ届かない): {missing}" in errs
    assert len(errs) == len(comp["feedback_contract"]["criteria"])


def test_converted_spec_completion_contains_every_criterion(tmp_path):
    """射影した brief を run-build-skill の --convert-brief に通すと、全 criterion が completion に入る。"""
    converter = _SKILL_DIR.parents[2] / "harness-creator" / "skills" / "run-build-skill" / "scripts" / "render-frontmatter.py"
    if not converter.is_file():
        pytest.skip("単独 install では run-build-skill の変換器が無い")
    brief_path = tmp_path / "skill-brief-C01.json"
    assert _run("--inventory", str(_GOLDEN_INVENTORY), "--component", "C01", "--out", str(brief_path)).returncode == 0
    result = subprocess.run(
        [sys.executable, "-I", str(converter), "--convert-brief", str(brief_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    completion = json.loads(result.stdout)["completion"]
    for criterion in _golden_skill_component()["feedback_contract"]["criteria"]:
        assert criterion["text"] in completion
