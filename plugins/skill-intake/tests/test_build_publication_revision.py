"""run-intake-revise の P4 (公開写しの経路) が Gate R の前に走らせる build-publication-revision.py の振る舞い。

公開写しの intake.json では、Notion のブロックは publication.sections から作られ、公開処理の
fidelity guard はそれが候補 Markdown と一致することを求める。候補 Markdown だけを直して
markdown_sha256 を書き換えた候補は、2 回の承認を得た後で fidelity guard に止まる。
ここでは候補を作り直し、同じ照合を公開の前に通すことを確かめる。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import PLUGIN_ROOT, SCRIPTS, SMOKE_CONTEXT, publication_copy, run_script, write_phase_artifacts

BUILD = PLUGIN_ROOT / "skills" / "run-intake-revise" / "scripts" / "build-publication-revision.py"
GATES = PLUGIN_ROOT / "skills" / "run-intake-finalize" / "scripts" / "record-finalize-gates.py"
FIDELITY = PLUGIN_ROOT / "skills" / "assign-notion-fidelity-evaluator" / "scripts" / "validate-notion-fidelity.py"
CANONICAL = ("intake-final.md", "intake.md", "intake.json")


def _canonical(tmp_path: Path) -> Path:
    """phase 成果物の経路で Phase 9 まで進めた正本 (validation が PASS の公開写し) を置く。"""
    out = write_phase_artifacts(tmp_path / "out")
    assert publication_copy(out).returncode == 0
    gated = subprocess.run([sys.executable, str(GATES), str(out)], capture_output=True, text=True, check=False)
    assert gated.returncode == 0, gated.stdout + gated.stderr
    return out


def _digests(out: Path) -> dict[str, str]:
    return {name: hashlib.sha256((out / name).read_bytes()).hexdigest() for name in CANONICAL}


def _edit(out: Path, change) -> Path:
    """正本の Markdown に合意した変更を入れた候補 Markdown を置く。"""
    markdown = out / "intake-revision-1.md"
    markdown.write_text(change((out / "intake.md").read_text(encoding="utf-8")), encoding="utf-8")
    return markdown


def _revise_true_problem_and_open_issues(text: str) -> str:
    head, rest = text.split("| 真の課題 | ", 1)
    _, tail = rest.split(" |", 1)
    text = head + "| 真の課題 | 朝の報告の集計を手で写すのに毎回 30 分かかる |" + tail
    head, rest = text.split("## 8. 未解決事項\n\n", 1)
    _, tail = rest.split("\n## 9.", 1)
    return head + "## 8. 未解決事項\n\n- 集計元の締め時刻を確かめる\n\n## 9." + tail


def _build(out: Path, markdown: Path) -> subprocess.CompletedProcess:
    return run_script(BUILD, out, "--markdown", markdown, "--out", out / "intake-revision-1.json")


def test_rebuilt_candidate_passes_the_publish_fidelity_guard(tmp_path: Path) -> None:
    out = _canonical(tmp_path)
    before, canonical = _digests(out), json.loads((out / "intake.json").read_text(encoding="utf-8"))
    markdown = _edit(out, _revise_true_problem_and_open_issues)

    proc = _build(out, markdown)
    assert proc.returncode == 0, proc.stderr
    assert _digests(out) == before
    candidate = json.loads((out / "intake-revision-1.json").read_text(encoding="utf-8"))
    publication = candidate["publication"]
    assert publication["markdown_sha256"] == hashlib.sha256(markdown.read_bytes()).hexdigest()
    assert publication["sections"]["8. 未解決事項"] == "- 集計元の締め時刻を確かめる"
    assert publication["notion_db_properties"]["真の課題"] == "朝の報告の集計を手で写すのに毎回 30 分かかる"
    assert "derived: notion_db_properties.真の課題" in proc.stdout
    # §6 の本文 (真の課題) は変わったが、構造化した §6 (procedure を含む全体) は正本のまま。§3 は変えていないので示さない。
    assert "kept: sections.6_five_axes_summary (" in proc.stdout
    assert "kept: sections.3_purpose_excavator" not in proc.stdout
    for key in ("validation", "notion_target"):
        assert candidate[key] == canonical[key]
    for key in ("visuals", "meta"):
        assert publication[key] == canonical["publication"][key]
    for key in ("3_purpose_excavator", "6_five_axes_summary"):
        assert candidate["sections"][key] == canonical["sections"][key]

    # 公開前 hook と、公開処理の render → fidelity guard を CLI で通す (pipeline の Step 1・1.5 と同じ argv)。
    hook = run_script(SCRIPTS / "validate_intake_schema.py", out / "intake-revision-1.json")
    assert hook.returncode == 0, hook.stderr
    blocks = tmp_path / "notion-blocks.json"
    rendered = run_script(SCRIPTS / "render_notion_page.py", "--ctx", out / "intake-revision-1.json", "--out", blocks)
    assert rendered.returncode == 0, rendered.stderr
    guard = run_script(FIDELITY, out / "intake-revision-1.json", "--out-dir", out,
                       "--blocks", blocks, "--markdown", markdown)
    assert guard.returncode == 0, guard.stderr


def test_rewriting_only_the_digest_is_what_the_guard_stops(tmp_path: Path) -> None:
    """作り直さずに digest だけを書いた候補は、公開処理の fidelity guard で止まる (この script が要る理由)。"""
    out = _canonical(tmp_path)
    markdown = _edit(out, _revise_true_problem_and_open_issues)
    stale = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    stale["publication"]["markdown_sha256"] = hashlib.sha256(markdown.read_bytes()).hexdigest()
    (tmp_path / "stale.json").write_text(json.dumps(stale, ensure_ascii=False), encoding="utf-8")
    blocks = tmp_path / "notion-blocks.json"
    assert run_script(SCRIPTS / "render_notion_page.py", "--ctx", tmp_path / "stale.json", "--out", blocks).returncode == 0
    guard = run_script(FIDELITY, tmp_path / "stale.json", "--out-dir", out,
                       "--blocks", blocks, "--markdown", markdown)
    assert guard.returncode == 2
    report = json.loads((out / "fidelity-report.json").read_text(encoding="utf-8"))
    assert "本文が Phase 9 の内容と一致しない" in report["sections"][0]["warnings"][0]


def test_candidate_with_a_broken_section_number_is_refused_and_not_written(tmp_path: Path) -> None:
    out = _canonical(tmp_path)
    markdown = _edit(out, lambda text: text.replace("## 8. 未解決事項", "## 未解決事項"))
    proc = _build(out, markdown)
    assert proc.returncode == 1
    assert "FAIL" in proc.stderr
    assert not (out / "intake-revision-1.json").exists()


def test_changed_figure_bytes_fail_the_rehearsal(tmp_path: Path) -> None:
    out = _canonical(tmp_path)
    (out / "visuals" / "3.png").write_bytes(b"not the approved figure")
    proc = _build(out, _edit(out, _revise_true_problem_and_open_issues))
    assert proc.returncode == 1
    assert "fidelity guard" in proc.stderr
    assert not (out / "intake-revision-1.json").exists()


def test_pattern_change_is_outside_a_revision(tmp_path: Path) -> None:
    out = _canonical(tmp_path)
    proc = _build(out, _edit(out, lambda text: text.replace("pattern: A", "pattern: B", 1)))
    assert proc.returncode == 1
    assert "pattern" in proc.stderr


def test_context_route_and_non_publication_canonicals_are_usage_errors(tmp_path: Path) -> None:
    out = _canonical(tmp_path)
    markdown = _edit(out, _revise_true_problem_and_open_issues)
    (out / "context.json").write_text("{}", encoding="utf-8")
    beside = _build(out, markdown)
    assert beside.returncode == 2
    assert "validate-promotion.py" in beside.stderr
    (out / "context.json").unlink()
    intake = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    intake.pop("publication")
    (out / "intake.json").write_text(json.dumps(intake, ensure_ascii=False), encoding="utf-8")
    assert _build(out, markdown).returncode == 2
    assert not (out / "intake-revision-1.json").exists()


def _load_build():
    spec = importlib.util.spec_from_file_location("build_publication_revision", BUILD)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _legacy_canonical(tmp_path: Path, module) -> tuple[Path, dict]:
    """旧形式 (legacy_publication) の正本を置く。今の Phase 9 は作らないので、旧 pipeline の出力の形を組む。"""
    out = tmp_path / "legacy"
    out.mkdir()
    context = json.loads(SMOKE_CONTEXT.read_text(encoding="utf-8"))
    markdown = runpy.run_path(str(SCRIPTS / "render-intake-final.py"))["render_legacy_context"](context)
    top = module.convert(markdown)
    top["validation"].update(render="PASS", quality_gate="PASS", cross_check="PASS", failures=[])
    canonical = {**top, "notion_target": context["notion_target"],
                 "legacy_publication": {"markdown_sha256": hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
                                        "legacy_context": context}}
    for name in ("intake-final.md", "intake.md"):
        (out / name).write_text(markdown, encoding="utf-8")
    (out / "intake.json").write_text(json.dumps(canonical, ensure_ascii=False, indent=2), encoding="utf-8")
    return out, context


def _share_with_team(edited: dict) -> None:
    for row in edited["five_axes"]["rows"]:
        if row["name"] == "共有相手":
            row["content"] = "自分とチームだけ"


def _legacy_edit(out: Path, context: dict, change=_share_with_team) -> tuple[Path, Path]:
    """合意した変更 (既定は共有相手) を legacy_context に入れ、P4 の手順どおり render-intake-final.py で描き直す。"""
    edited = json.loads(json.dumps(context))
    change(edited)
    legacy_context = out / "legacy-context-1.json"
    legacy_context.write_text(json.dumps(edited, ensure_ascii=False), encoding="utf-8")
    markdown = out / "intake-revision-1.md"
    rendered = run_script(SCRIPTS / "render-intake-final.py", out, "--context", legacy_context, "--out", markdown)
    assert rendered.returncode == 0, rendered.stderr
    return legacy_context, markdown


def test_legacy_candidate_rebuilds_the_top_level_axes_from_the_rendered_markdown(tmp_path: Path) -> None:
    """旧形式でも上位の 5_axes を作り直す。公開処理はそこから本文の先頭の「メタ情報」ブロックを作るため。"""
    module = _load_build()
    out, context = _legacy_canonical(tmp_path, module)
    canonical = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    legacy_context, markdown = _legacy_edit(out, context)
    text = markdown.read_text(encoding="utf-8")
    edited = json.loads(legacy_context.read_text(encoding="utf-8"))

    candidate, changes = module.rebuild_legacy(canonical, text, edited)
    assert candidate["5_axes"] == module.convert(text)["5_axes"]
    assert candidate["5_axes"]["share_target"] != canonical["5_axes"]["share_target"]
    assert any(line.startswith("5_axes.share_target") for line in changes)
    assert candidate["legacy_publication"] == {
        "markdown_sha256": hashlib.sha256(markdown.read_bytes()).hexdigest(), "legacy_context": edited}
    for key in ("validation", "notion_target"):
        assert candidate[key] == canonical[key]

    # 公開前 hook と公開処理の render が受け取る (pipeline の Step 1・1.5 と同じ argv)。
    written = out / "intake-revision-1.json"
    written.write_text(json.dumps(candidate, ensure_ascii=False), encoding="utf-8")
    hook = run_script(SCRIPTS / "validate_intake_schema.py", written)
    assert hook.returncode == 0, hook.stderr
    rendered = run_script(SCRIPTS / "render_notion_page.py", "--ctx", written, "--out", tmp_path / "blocks.json")
    assert rendered.returncode == 0, rendered.stderr


def test_legacy_rehearsal_stops_where_the_publish_guard_stops(tmp_path: Path) -> None:
    """smoke の context は既定の snapshot に対する粒度が閾値に届かない。公開処理の guard と同じく予行で止める。"""
    module = _load_build()
    out, context = _legacy_canonical(tmp_path, module)
    legacy_context, markdown = _legacy_edit(out, context)
    args = (out, "--legacy-context", legacy_context, "--markdown", markdown, "--out", out / "intake-revision-1.json")
    proc = run_script(BUILD, *args)
    assert proc.returncode == 1
    assert "fidelity guard の予行" in proc.stderr and "粒度" in proc.stderr
    assert not (out / "intake-revision-1.json").exists()


def test_legacy_markdown_that_is_not_the_render_of_the_context_is_refused(tmp_path: Path) -> None:
    module = _load_build()
    out, context = _legacy_canonical(tmp_path, module)
    legacy_context, markdown = _legacy_edit(out, context)
    markdown.write_text(markdown.read_text(encoding="utf-8") + "\n手で足した行\n", encoding="utf-8")
    proc = run_script(BUILD, out, "--legacy-context", legacy_context, "--markdown", markdown,
                      "--out", out / "intake-revision-1.json")
    assert proc.returncode == 1
    assert "描画と違う" in proc.stderr
    assert not (out / "intake-revision-1.json").exists()


def test_legacy_context_flag_must_match_the_canonical_form(tmp_path: Path) -> None:
    module = _load_build()
    out, context = _legacy_canonical(tmp_path, module)
    legacy_context, markdown = _legacy_edit(out, context)
    assert run_script(BUILD, out, "--markdown", markdown, "--out", out / "c.json").returncode == 2
    publication = _canonical(tmp_path)
    proc = run_script(BUILD, publication, "--legacy-context", legacy_context,
                      "--markdown", _edit(publication, _revise_true_problem_and_open_issues),
                      "--out", publication / "c.json")
    assert proc.returncode == 2 and "--legacy-context" in proc.stderr


NEW_PURPOSE = "週次の情報収集を任せ、考える時間を取り戻す"


def _purpose_only(edited: dict) -> None:
    edited["purpose"]["true_purpose"] = NEW_PURPOSE


def _purpose_and_summary(edited: dict) -> None:
    _purpose_only(edited)
    edited["executive_summary"]["true_purpose"] = NEW_PURPOSE  # source-map: purpose.true_purpose と同じ値


def test_legacy_candidate_that_skips_a_derived_field_is_refused(tmp_path: Path) -> None:
    """元の項目だけを直し、派生項目 (§0 の true_purpose) を作り直さない候補は予行の前に落とす。"""
    module = _load_build()
    out, context = _legacy_canonical(tmp_path, module)
    legacy_context, markdown = _legacy_edit(out, context, _purpose_only)
    proc = run_script(BUILD, out, "--legacy-context", legacy_context, "--markdown", markdown,
                      "--out", out / "intake-revision-1.json")
    assert proc.returncode == 1
    assert "派生項目が source-map の規則に合わない" in proc.stderr
    assert "executive_summary.true_purpose" in proc.stderr
    assert "fidelity guard の予行" not in proc.stderr
    assert not (out / "intake-revision-1.json").exists()


def _handoff_only(edited: dict) -> None:
    edited["handoff"]["recommended_mode"] = "draft-only"  # smoke は fast-track。§0 の handoff_mode は作り直さない


def _score_only(edited: dict) -> None:
    edited["self_update"]["value_realized_score"] = 70  # smoke は 88。meta.value_realized_score は作り直さない


@pytest.mark.parametrize(("change", "rule"), [
    (_handoff_only, "executive_summary.handoff_mode"),
    (_score_only, "self_update.value_realized_score"),
])
def test_legacy_candidate_refusal_covers_every_checked_derived_rule(tmp_path: Path, change, rule) -> None:
    """context の経路の予行 (build-intake-json.py) が照らす派生の規則は、旧形式の経路でも照らす。"""
    module = _load_build()
    out, context = _legacy_canonical(tmp_path, module)
    legacy_context, markdown = _legacy_edit(out, context, change)
    proc = run_script(BUILD, out, "--legacy-context", legacy_context, "--markdown", markdown,
                      "--out", out / "intake-revision-1.json")
    assert proc.returncode == 1
    assert "派生項目が source-map の規則に合わない" in proc.stderr
    assert rule in proc.stderr
    assert not (out / "intake-revision-1.json").exists()


def test_legacy_derived_changes_are_listed_and_older_drift_does_not_block(tmp_path: Path) -> None:
    """派生項目を作り直した候補は通り、その変化を derived: 行の材料として返す。
    smoke の正本は meta.status と notion_db_properties.真の課題 が既に規則と合わない (旧形式のずれ)。
    改訂で新しく破ったのではないので止めない。"""
    module = _load_build()
    out, context = _legacy_canonical(tmp_path, module)
    canonical = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    legacy_context, markdown = _legacy_edit(out, context, _purpose_and_summary)
    edited = json.loads(legacy_context.read_text(encoding="utf-8"))

    _, changes = module.rebuild_legacy(canonical, markdown.read_text(encoding="utf-8"), edited)
    assert any(line.startswith("legacy_context.executive_summary.true_purpose:") and NEW_PURPOSE in line
               for line in changes)
    assert not any(line.startswith("legacy_context.meta.status") for line in changes)
