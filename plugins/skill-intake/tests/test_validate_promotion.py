"""run-intake-revise の P4 が Gate R の前に走らせる validate-promotion.py の振る舞い。

昇格 (render → intake.md → build-intake-json.py --revision → record-finalize-gates.py) は
Notion を更新した後に走る。候補の中身が原因で昇格が落ちるなら、公開の前にここで止まる。
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from conftest import INTERVIEW, PLUGIN_ROOT, SCRIPTS, run_script
from test_build_intake_json import _claim_applied, _revise_purpose

REHEARSE = PLUGIN_ROOT / "skills" / "run-intake-revise" / "scripts" / "validate-promotion.py"
CANONICAL = ("context.json", "intake-final.md", "intake.md", "intake.json")


def _digests(out: Path) -> dict[str, str]:
    return {name: hashlib.sha256((out / name).read_bytes()).hexdigest() for name in CANONICAL}


def _candidate(out: Path, mutate=_revise_purpose) -> tuple[Path, Path]:
    """正本の写しに変更を入れた候補 JSON と、それを render した候補 Markdown を P4 と同じ形で置く。"""
    context = json.loads((out / "context.json").read_text(encoding="utf-8"))
    mutate(context)
    candidate, markdown = out / "context-revision-1.json", out / "intake-revision-1.md"
    candidate.write_text(json.dumps(context, ensure_ascii=False), encoding="utf-8")
    rendered = run_script(SCRIPTS / "render-intake-final.py", out, "--context", candidate, "--out", markdown)
    assert rendered.returncode == 0, rendered.stderr
    return candidate, markdown


def _rehearse(out: Path, candidate: Path, markdown: Path):
    return run_script(REHEARSE, out, "--context", candidate, "--markdown", markdown)


def test_candidate_that_promotes_cleanly_passes_and_leaves_the_canonical_files(finalize_output) -> None:
    out = finalize_output()
    candidate, markdown = _candidate(out)
    before = _digests(out)
    result = _rehearse(out, candidate, markdown)
    assert result.returncode == 0, result.stderr
    for stage in ("[render]", "[copy]", "[build]", "[gates]", "[sha256]"):
        assert f"PASS {stage}" in result.stdout
    assert _digests(out) == before


def _link_canonical_outside(out: Path) -> dict[Path, bytes]:
    """正本 4 ファイルを出力先の外の実体への絶対パスのリンクに置き換え、実体の bytes を返す。"""
    outside = out.parents[1] / "linked-canonical"
    outside.mkdir()
    targets = {}
    for name in CANONICAL:
        target = outside / name
        target.write_bytes((out / name).read_bytes())
        (out / name).unlink()
        (out / name).symlink_to(target)
        targets[target] = target.read_bytes()
    return targets


def test_rehearsal_does_not_write_through_links_in_the_output_dir(finalize_output) -> None:
    """正本がリンクでも、予行の書き込みは一時の写しに留まり、リンク先を書き換えない。"""
    out = finalize_output()
    candidate, markdown = _candidate(out)
    targets = _link_canonical_outside(out)
    result = _rehearse(out, candidate, markdown)
    assert result.returncode == 0, result.stderr
    assert {path: path.read_bytes() for path in targets} == targets
    assert all((out / name).is_symlink() for name in CANONICAL)


def test_candidate_the_builder_refuses_stops_before_publishing(finalize_output) -> None:
    out = finalize_output()
    candidate, markdown = _candidate(out, mutate=lambda c: (_revise_purpose(c), _claim_applied(c)))
    before = _digests(out)
    result = _rehearse(out, candidate, markdown)
    assert result.returncode == 1
    assert "FAIL [build]" in result.stdout
    assert "candidates_applied" in result.stderr
    assert _digests(out) == before


def test_gate_failure_in_the_promotion_is_found_before_publishing(finalize_output) -> None:
    """build は通るが record-finalize-gates.py が落ちる出力先でも、昇格を通す前に分かる。"""
    interview = copy.deepcopy(INTERVIEW)
    interview["procedure"]["steps"][0]["action"] = "理想的には自動化して効率化する"
    out = finalize_output(interview=interview)
    candidate, markdown = _candidate(out)
    result = _rehearse(out, candidate, markdown)
    assert result.returncode == 1
    assert "PASS [build]" in result.stdout and "FAIL [gates]" in result.stdout


def test_markdown_that_is_not_what_promotion_renders_is_refused(finalize_output) -> None:
    out = finalize_output()
    candidate, markdown = _candidate(out)
    markdown.write_text(markdown.read_text(encoding="utf-8") + "\n利用者に見せた後で足した一行\n", encoding="utf-8")
    result = _rehearse(out, candidate, markdown)
    assert result.returncode == 1
    assert "FAIL [sha256]" in result.stdout


def test_missing_input_is_a_usage_error(finalize_output) -> None:
    out = finalize_output()
    candidate, _ = _candidate(out)
    result = _rehearse(out, candidate, out / "intake-revision-9.md")
    assert result.returncode == 2
    assert "intake-revision-9.md" in result.stderr
