"""目標設定の段階の約束が、プロンプト・データ定義・段階定義のあいだで食い違わないことを確かめる。

どれも実行時にしか気づけない食い違い（ファイルができる前の検査・誰も埋めない項目・
ファイルごとに違う起動条件・更新日時での並べ直し）が実際に混ざっていたため、文書どうしを照合する。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = PLUGIN_ROOT / "skills/run-ubm-goal-setting"
REVIEW_HEADING = "見直し（Phase2b-review）の起動条件"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _section(text: str, heading_rx: str) -> str:
    """見出しの次の行から、同じか上の階層の見出しの直前まで。"""
    m = re.search(rf"^(#+) {heading_rx}.*\n", text, re.M)
    assert m, f"見出しが無い: {heading_rx}"
    rest = text[m.end():]
    end = re.search(rf"^#{{1,{len(m[1])}}} ", rest, re.M)
    return rest[: end.start()] if end else rest


def _row(text: str, prefix: str) -> str:
    rows = [line for line in text.splitlines() if line.startswith(prefix)]
    assert len(rows) == 1, f"{prefix!r} で始まる行が {len(rows)} 件"
    return rows[0]


def _phases() -> dict[str, dict]:
    manifest = json.loads(_read(SKILL_DIR / "workflow-manifest.json"))
    return {phase["id"]: phase for phase in manifest["phases"]}


def test_dialogue_steps_do_not_require_file_validators() -> None:
    """下書きのファイルは Phase4 でできる。対話の Step は、ファイルの検査を完了の条件にしない。"""
    prompts = sorted((SKILL_DIR / "prompts").glob("R*.md"))
    assert len(prompts) == 5
    for prompt in prompts:
        checklist = _section(_read(prompt), r"5\.3 ")
        assert "- [ ]" in checklist, prompt.name
        assert not re.search(r"validate-[a-z-]+\.py", checklist), prompt.name


def test_recovery_item_name_is_filled_by_step4() -> None:
    """Step 2 が空けて渡す今回の項目名を、Step 4 が受け取り・埋め・確かめる。"""
    r2 = _read(SKILL_DIR / "prompts/R2-step2-gap-analysis.md")
    r4 = _read(SKILL_DIR / "prompts/R4-step4-action-plan.md")
    assert "Step 4" in _row(_section(r2, r"2\.4 "), "| prev_action_change |")
    for heading in (r"2\.3 ", r"2\.4 "):
        _row(_section(r4, heading), "| prev_action_change |")
    for heading in (r"5\.3 ", r"6\.1 ", r"7\.1 "):
        assert "`prev_action_change`" in _section(r4, heading), heading

    contract = _read(SKILL_DIR / "references/data-contract.md")
    field = _row(contract, "| 35 | prev_action_change |")
    assert "Step 2" in field and "Step 4" in field
    steps = _section(contract, r"3\.3 ")
    assert "#35" in _row(steps, "| Step 4 |")
    assert "`prev_action_change`" in _row(_section(contract, r"3\.4 "), "| Step 4 → Step 5 |")


def test_review_conditions_live_only_in_skill() -> None:
    """見直しの起動条件は SKILL.md だけが持ち、ほかは参照する。"""
    conditions = _section(_read(SKILL_DIR / "SKILL.md"), re.escape(REVIEW_HEADING))
    for trigger in ("オプション5", "利用者が既存目標の見直しを頼んだ", "保存した後"):
        assert trigger in conditions, trigger
    assert "既存の目標があるだけでは起動しない" in conditions

    agent = _section(_read(PLUGIN_ROOT / "agents/goal-reviewer.md"), "起動条件")
    flow = _section(_read(SKILL_DIR / "assets/execution-prompts.md"), "目標レビューフロー")
    for text in (agent, flow, _phases()["phase2b-review"]["condition"]):
        assert f"「{REVIEW_HEADING}」" in text
    assert "場合" not in agent
    assert "起動タイミング" not in flow


def test_review_mode_can_start_and_finish_without_new_goal() -> None:
    """見直しモードは種別なしで始められ、収集と対話を通らずに見直しで終わる。"""
    phases = _phases()
    assert "見直しモード" in phases["phase0-init"]["output"]
    assert "見直しモード" in phases["phase0-init"]["gate"]
    for phase_id in ("phase1-2-collect", "phase3-dialogue"):
        assert phases[phase_id]["condition"] == "見直しモードではないとき", phase_id
    assert "条件に当たらない" in phases["phase1-2-collect"]["gate"]
    assert "phase3-dialogue 以降へ進まない" in phases["phase2b-review"]["gate"]


def test_unreadable_dates_are_not_sorted_by_mtime() -> None:
    """日付を読めないファイルの扱いを、担当役の定義とデータ定義でそろえる。"""
    for path in (PLUGIN_ROOT / "agents/info-collector.md", SKILL_DIR / "references/data-contract.md"):
        row = _row(_read(path), "| 日付パターン不正 |")
        assert "更新日時で並べ直さ" in row, path.name
        assert "名前順" in row and "[要ヒアリング]" in row and "候補のパスを親へ返す" in row, path.name
    flow = _section(_read(SKILL_DIR / "assets/execution-prompts.md"), "目標レビューフロー")
    assert "更新日時では選ばない" in flow and "利用者に聞く" in flow


def test_abandoned_recovery_has_one_form_everywhere() -> None:
    """挽回しないと決めた未達の行き先を、書式の正本・対話・見直し・検査でそろえる。"""
    form = "- {前回の項目名}：今回は挽回しない（理由：{理由}）"
    assert form in _read(SKILL_DIR / "references/output-formats.md")
    assert form in _read(SKILL_DIR / "scripts/validate-goal-output.py")
    for path in (SKILL_DIR / "prompts/R2-step2-gap-analysis.md", SKILL_DIR / "prompts/R4-step4-action-plan.md",
                 SKILL_DIR / "references/data-contract.md", PLUGIN_ROOT / "agents/goal-reviewer.md"):
        assert "「今回は挽回しない」の行" in _read(path), path.name


def test_target_period_is_confirmed_even_with_type_argument() -> None:
    """引数で渡せるのは種別だけなので、期間の確認まで飛ばさない。"""
    phase0 = _row(_read(SKILL_DIR / "SKILL.md"), "| Phase0-init |")
    prompts = _section(_read(SKILL_DIR / "assets/execution-prompts.md"), "Phase 0")
    for text in (phase0, prompts):
        assert "種別の質問だけを飛" in text and "必ず確かめる" in text
    manifest = _phases()["phase0-init"]
    assert "target_period" in manifest["output"] and "target_period" in manifest["gate"]


def test_quarterly_period_starts_on_last_monday_everywhere() -> None:
    """期報の期間は月報3件の連結。暦月と書く箇所を作らない。"""
    clash = _section(_read(SKILL_DIR / "references/output-formats.md"), "期間の区切りが層で違う")
    assert "期報・月報・週報は**最終月曜起点**" in clash
    assert "期報は**暦月**" not in clash


def test_review_reads_both_goal_frames() -> None:
    """見直しで使うと書いた参照フレームを、担当役と段階定義が実際に読む。"""
    agent = _read(PLUGIN_ROOT / "agents/goal-reviewer.md")
    for name in ("selection-focus-goal-frame.md", "activity-link-goal-frame.md"):
        assert "Phase2b" in _read(SKILL_DIR / "references" / name), name
        assert f"references/{name}" in _phases()["phase2b-review"]["resourceIds"], name
        assert agent.count(f"references/{name}") == 2, name


def test_consultation_count_is_not_an_action_example() -> None:
    """相手が応じて初めて数が決まる「相談N回」を、行動目標の良い例に置かない。"""
    formats = _read(SKILL_DIR / "references/output-formats.md")
    assert "| 無料相談を延べ30回実施する | 成果（相手が応じた回数） |" in formats
    for text in (formats, _read(SKILL_DIR / "references/data-contract.md")):
        assert "無料相談：30件打診する" in text
        assert not re.search(r"無料相談(：|を)?30回(行う|」)", text)


def test_meeting_counts_are_not_offered_as_action_goals():
    """面談・相談・診断の件数は相手が応じて決まるので、「N件実施する」を行動目標の手本にしない。"""
    formats = _read(SKILL_DIR / "references/output-formats.md")
    assert "**日程が決まっている相手との1回の実施**は行動目標" in formats
    counted = re.compile(r"(面談|相談|診断)[^|\n]{0,8}：[^|\n]{0,8}[0-9]+[件回名](実施|行|設定)")
    for path in [*(SKILL_DIR / "assets").rglob("*.md"), *(SKILL_DIR / "references").rglob("*.md")]:
        assert not counted.search(_read(path)), path


def test_activity_link_frame_places_consultations_as_outcomes():
    """活動連動の枠は、相談の回数を成果として読み、行動には日程の打診を書かせる。"""
    frame = _read(SKILL_DIR / "references/activity-link-goal-frame.md")
    step4 = _read(SKILL_DIR / "prompts/R4-step4-action-plan.md")
    assert "相談の実施" not in frame
    assert "| 相談をした回数 | 前週の成果目標の実績" in frame
    for text in (frame, step4):
        assert "声かけ・相談の日程の打診・" in text
        assert not re.search(r"声かけ・相談・", text)
