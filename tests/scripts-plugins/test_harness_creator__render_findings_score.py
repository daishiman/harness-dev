"""render-findings-score.py の genuine な機能テスト。

対象:
  plugins/harness-creator/skills/run-build-skill/scripts/render-findings-score.py

方針:
- 純関数 (load_rubric / split_frontmatter / check_rule) を実ファイルから importlib で
  ロードし、実入力で全ルール ID の合格/違反/エッジ分岐を assert。
- compose_rubrics は外部 plugin (skill-governance-automation) への subprocess 依存なので
  monkeypatch.setattr で subprocess.run を stub し、コマンド構築/成功 parse/失敗→SystemExit(2)
  の各経路を genuine に検証する(実 plugin を実行しない)。
- main は (a) compose_rubrics を stub して in-process で正常系/各 exit path を直接呼び、
  (b) argparse の usage error は subprocess(sys.executable) で exit code を assert する。
すべて tmp_path に閉じ、repo を汚さない。
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    ROOT
    / "plugins/harness-creator/skills/run-build-skill/scripts/render-findings-score.py"
)

_SPEC = importlib.util.spec_from_file_location("render_findings_score", SCRIPT)
RFS = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(RFS)


# ---------- helpers ----------------------------------------------------------

def _rule(rid, severity="medium", area="frontmatter", check=""):
    return {"id": rid, "severity": severity, "area": area, "check": check}


def _rubric(rules, threshold=80, **extra):
    d = {
        "rubric_id": "skill-design",
        "rubric_version": "1.0.0",
        "threshold": threshold,
        "rules": rules,
    }
    d.update(extra)
    return d


GOOD_FM = {
    "name": "run-do-thing",
    "description": "Score things. Use when X, or Y.",
}

GOOD_BODY = (
    "\n## Purpose & Output Contract\nx\n## Gotchas\ny\n"
)


# ============================================================================
# load_rubric
# ============================================================================

def test_load_rubric_reads_json(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"rubric_id": "z", "rules": []}), encoding="utf-8")
    assert RFS.load_rubric(p) == {"rubric_id": "z", "rules": []}


def test_load_rubric_raises_on_bad_json(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        RFS.load_rubric(p)


# ============================================================================
# split_frontmatter
# ============================================================================

def test_split_frontmatter_no_leading_dashes_returns_empty():
    fm, body = RFS.split_frontmatter("no frontmatter here")
    assert fm == {}
    assert body == "no frontmatter here"


def test_split_frontmatter_incomplete_delimiters():
    # only one --- -> parts < 3 -> empty fm
    fm, body = RFS.split_frontmatter("---\nname: x\nno closing")
    assert fm == {}
    assert body == "---\nname: x\nno closing"


def test_split_frontmatter_parses_keys():
    text = "---\nname: run-x\ndescription: hello world\ninvalid line without colon\n---\n## Body\n"
    fm, body = RFS.split_frontmatter(text)
    assert fm["name"] == "run-x"
    assert fm["description"] == "hello world"
    assert "## Body" in body
    # 不正行は無視される
    assert "invalid line without colon" not in fm


# ============================================================================
# check_rule — FM-001 (name prefix/kebab/len)
# ============================================================================

def test_fm001_pass_valid_name():
    assert RFS.check_rule(_rule("FM-001", "high"), {"name": "run-foo-bar"}, "", Path(".")) is None


def test_fm001_fail_bad_prefix():
    f = RFS.check_rule(_rule("FM-001", "high"), {"name": "do-foo"}, "", Path("."))
    assert f["id"] == "FM-001"
    assert f["severity"] == "high"
    assert "prefix/kebab" in f["message"]


def test_fm001_fail_too_long():
    long_name = "run-" + ("a" * 60)
    f = RFS.check_rule(_rule("FM-001", "high"), {"name": long_name}, "", Path("."))
    assert f is not None
    assert f["loc"] == "frontmatter.name"


def test_fm001_fail_uppercase():
    f = RFS.check_rule(_rule("FM-001", "high"), {"name": "run-Foo"}, "", Path("."))
    assert f is not None


# ============================================================================
# check_rule — FM-002 (trigger phrase presence)
# ============================================================================

def test_fm002_pass_english():
    assert RFS.check_rule(_rule("FM-002"), {"description": "Use when foo."}, "", Path(".")) is None


def test_fm002_pass_japanese():
    assert RFS.check_rule(_rule("FM-002"), {"description": "これをするとき動く"}, "", Path(".")) is None


def test_fm002_fail_no_trigger():
    f = RFS.check_rule(_rule("FM-002"), {"description": "Does a thing always"}, "", Path("."))
    assert f is not None
    assert "trigger phrase" in f["message"]


# ============================================================================
# check_rule — FM-003 (trigger count 2..3)
# ============================================================================

def test_fm003_pass_english_two_clauses():
    # "Use when A, or B." -> 2 clauses
    assert RFS.check_rule(_rule("FM-003"), {"description": "Use when A, or B."}, "", Path(".")) is None


def test_fm003_fail_english_one_clause():
    f = RFS.check_rule(_rule("FM-003"), {"description": "Use when A."}, "", Path("."))
    assert f is not None
    assert "trigger count = 1" in f["message"]


def test_fm003_fail_english_too_many():
    f = RFS.check_rule(
        _rule("FM-003"), {"description": "Use when A, B, C, or D."}, "", Path(".")
    )
    assert f is not None
    assert "expected 2..3" in f["message"]


def test_fm003_pass_japanese_two_clauses():
    # 読点で 2 clause + とき
    f = RFS.check_rule(_rule("FM-003"), {"description": "Aする、Bするとき"}, "", Path("."))
    assert f is None


def test_fm003_fail_japanese_one_clause():
    f = RFS.check_rule(_rule("FM-003"), {"description": "Aするとき"}, "", Path("."))
    assert f is not None


# ============================================================================
# check_rule — FM-004 (no action detail)
# ============================================================================

def test_fm004_pass_clean():
    assert RFS.check_rule(_rule("FM-004"), {"description": "Use when foo."}, "", Path(".")) is None


def test_fm004_fail_contains_action():
    f = RFS.check_rule(
        _rule("FM-004"), {"description": "採点する。JSONで返す。"}, "", Path(".")
    )
    assert f is not None
    assert "action detail" in f["message"]
    assert "採点する" in f["message"]


# ============================================================================
# check_rule — FM-005 (first phrase must be verb)
# ============================================================================

def test_fm005_pass_english_verb():
    assert RFS.check_rule(_rule("FM-005"), {"description": "Score the skill."}, "", Path(".")) is None


def test_fm005_pass_japanese_verb_in_head():
    assert RFS.check_rule(_rule("FM-005"), {"description": "スキルを採点する。"}, "", Path(".")) is None


def test_fm005_fail_non_verb():
    f = RFS.check_rule(_rule("FM-005"), {"description": "Thing happens here."}, "", Path("."))
    assert f is not None
    assert "not a verb" in f["message"]


def test_fm005_filename_dot_does_not_cut_the_first_sentence():
    # ファイル名の '.' は文の区切りではない。区切ると head が「既存 CLAUDE」で終わり、
    # 後ろの「移行する」を見ないまま not a verb になる
    desc = "既存 CLAUDE.md を Skill 群へ移行するとき、棚卸しを機械化したいときに使う。"
    assert RFS.check_rule(_rule("FM-005"), {"description": desc}, "", Path(".")) is None


def test_fm005_sentence_period_still_ends_the_first_sentence():
    # 文末の '.' (後ろが空白) は従来どおり区切る。2 文目の動詞では救わない
    desc = "Thing happens here. Score the skill."
    f = RFS.check_rule(_rule("FM-005"), {"description": desc}, "", Path("."))
    assert f is not None and "not a verb" in f["message"]


def test_fm005_empty_desc_no_finding():
    # desc 空なら finding 無し
    assert RFS.check_rule(_rule("FM-005"), {"description": ""}, "", Path(".")) is None


# ============================================================================
# check_rule — BD-001 / BD-002 / BD-003
# ============================================================================

def test_bd001_pass_has_purpose():
    assert RFS.check_rule(_rule("BD-001"), {}, "## Purpose & Output Contract\n", Path(".")) is None


def test_bd001_fail_missing_purpose():
    f = RFS.check_rule(_rule("BD-001"), {}, "## Other\n", Path("."))
    assert f is not None
    assert "Purpose & Output Contract" in f["message"]


def test_bd002_fail_missing_gotchas():
    f = RFS.check_rule(_rule("BD-002"), {}, "## Purpose & Output Contract\n", Path("."))
    assert f is not None
    assert "Gotchas" in f["message"]


def test_bd001_bd002_pass_with_japanese_headings():
    body = "\n## 目的と出力契約\nx\n\n## つまずきやすい点\ny\n"
    assert RFS.check_rule(_rule("BD-001", "high", "body"), {}, body, Path(".")) is None
    assert RFS.check_rule(_rule("BD-002", "medium", "body"), {}, body, Path(".")) is None


@pytest.mark.parametrize(
    "body",
    [
        "### 目的と出力契約\nx\n### つまずきやすい点\ny\n",
        "## 目的と出力契約（補足）\nx\n## つまずきやすい点の例\ny\n",
        "本文の途中で ## 目的と出力契約 と ## つまずきやすい点 に触れるだけ。\n",
    ],
)
def test_bd001_bd002_japanese_heading_requires_whole_line(body):
    # 日本語の見出しは行全体の一致だけを受け入れる。失敗の文言は英語の見出しで始め
    # (既存の grep を壊さない)、日本語の正規形でも直せることを併記する。
    f1 = RFS.check_rule(_rule("BD-001", "high", "body"), {}, body, Path("."))
    f2 = RFS.check_rule(_rule("BD-002", "medium", "body"), {}, body, Path("."))
    assert f1 is not None and f1["message"] == (
        "missing '## Purpose & Output Contract' (or '## 目的と出力契約')")
    assert f2 is not None and f2["message"] == "missing '## Gotchas' (or '## つまずきやすい点')"


def test_rubric_bd_checks_name_both_heading_forms():
    rubric = RFS.load_rubric(
        ROOT / "plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json"
    )
    checks = {rule["id"]: rule["check"] for rule in rubric["rules"]}
    assert RFS.PURPOSE_HEADING in checks["BD-001"]
    assert RFS.PURPOSE_HEADING_JA in checks["BD-001"]
    assert RFS.GOTCHAS_HEADING in checks["BD-002"]
    assert RFS.GOTCHAS_HEADING_JA in checks["BD-002"]
    assert RFS.PURPOSE_HEADING_JA in checks["PD-002"]


def test_bd003_pass_under_300():
    body = "\n".join(["line"] * 10)
    assert RFS.check_rule(_rule("BD-003"), {}, body, Path(".")) is None


def test_bd003_fail_over_300():
    body = "\n".join(["line"] * 301)
    f = RFS.check_rule(_rule("BD-003"), {}, body, Path("."))
    assert f is not None
    assert "> 300" in f["message"]


def test_bd003_counts_exactly_300_body_lines_after_frontmatter():
    # 閉じ `---` 直後の改行を本文の 1 行目に数えない (lint-skill-tree と同じ数え方)
    text = "---\nname: x\n---\n" + "\n".join(["line"] * 300) + "\n"
    _, body = RFS.split_frontmatter(text)
    assert len(body.splitlines()) == 300
    assert RFS.check_rule(_rule("BD-003"), {}, body, Path(".")) is None


def test_bd004_always_none():
    assert RFS.check_rule(_rule("BD-004"), {}, "", Path(".")) is None


# ============================================================================
# check_rule — NM-001 / NM-002 / NM-003
# ============================================================================

def test_nm001_pass_dirname_matches(tmp_path):
    d = tmp_path / "run-x"
    d.mkdir()
    assert RFS.check_rule(_rule("NM-001"), {"name": "run-x"}, "", d) is None


def test_nm001_fail_dirname_mismatch(tmp_path):
    d = tmp_path / "run-y"
    d.mkdir()
    f = RFS.check_rule(_rule("NM-001"), {"name": "run-x"}, "", d)
    assert f is not None
    assert "!=" in f["message"]


def test_nm002_pass_has_prefix():
    assert RFS.check_rule(_rule("NM-002"), {"name": "assign-x"}, "", Path(".")) is None


def test_nm002_fail_no_prefix():
    f = RFS.check_rule(_rule("NM-002"), {"name": "foobar"}, "", Path("."))
    assert f is not None
    assert "prefix" in f["message"]


def test_nm003_pass_all_py(tmp_path):
    d = tmp_path / "run-x"
    (d / "scripts").mkdir(parents=True)
    (d / "scripts" / "a.py").write_text("x", encoding="utf-8")
    assert RFS.check_rule(_rule("NM-003"), {"name": "run-x"}, "", d) is None


def test_nm003_pass_lifecycle_sh(tmp_path):
    # 第10条と lint-skill-tree.py は L1 lifecycle の .sh を scripts/ に置くことを認める
    d = tmp_path / "run-x"
    (d / "scripts").mkdir(parents=True)
    (d / "scripts" / "a.sh").write_text("x", encoding="utf-8")
    assert RFS.check_rule(_rule("NM-003"), {"name": "run-x"}, "", d) is None


def test_nm003_fail_other_ext(tmp_path):
    d = tmp_path / "run-x"
    (d / "scripts").mkdir(parents=True)
    (d / "scripts" / "a.ps1").write_text("x", encoding="utf-8")
    f = RFS.check_rule(_rule("NM-003"), {"name": "run-x"}, "", d)
    assert f is not None
    assert "other than .py/.sh" in f["message"]


# ============================================================================
# check_rule — PD-001 (progressive disclosure)
# ============================================================================

def test_pd001_pass_short_body(tmp_path):
    body = "\n".join(["l"] * 50)
    assert RFS.check_rule(_rule("PD-001"), {}, body, tmp_path) is None


def test_pd001_fail_long_body_empty_refs(tmp_path):
    body = "\n".join(["l"] * 150)
    f = RFS.check_rule(_rule("PD-001"), {}, body, tmp_path)
    assert f is not None
    assert "references/ empty" in f["message"]


def test_pd001_pass_long_body_with_refs(tmp_path):
    body = "\n".join(["l"] * 150)
    refs = tmp_path / "references"
    refs.mkdir()
    (refs / "doc.md").write_text("x", encoding="utf-8")
    assert RFS.check_rule(_rule("PD-001"), {}, body, tmp_path) is None


# ============================================================================
# check_rule — RG-001 and unknown rule
# ============================================================================

def test_rg001_always_none():
    assert RFS.check_rule(_rule("RG-001"), {}, "", Path(".")) is None


def test_unknown_rule_returns_none():
    assert RFS.check_rule(_rule("ZZ-999"), {}, "", Path(".")) is None


def test_check_rule_severity_default_low():
    # severity 未指定 -> low が使われる
    rule = {"id": "FM-001"}
    f = RFS.check_rule(rule, {"name": "bad name"}, "", Path("."))
    assert f["severity"] == "low"


# ============================================================================
# compose_rubrics — subprocess stub
# ============================================================================

def test_compose_rubrics_success(monkeypatch, tmp_path):
    captured = {}

    class FakeResult:
        returncode = 0
        stdout = json.dumps({"rules": [], "_composition_hash": "abc"})
        stderr = ""

    def fake_run(cmd, capture_output, text):
        captured["cmd"] = cmd
        return FakeResult()

    monkeypatch.setattr(RFS.subprocess, "run", fake_run)
    refs = [tmp_path / "r1.json", tmp_path / "r2.json"]
    out = RFS.compose_rubrics(refs, "deep-merge", "most-specific-wins")
    assert out["_composition_hash"] == "abc"
    # コマンドに sys.executable / strategy / policy / refs が含まれる
    assert RFS.sys.executable in captured["cmd"]
    assert "deep-merge" in captured["cmd"]
    assert "most-specific-wins" in captured["cmd"]
    assert str(refs[0]) in captured["cmd"]
    assert str(refs[1]) in captured["cmd"]


def test_compose_rubrics_failure_raises_systemexit(monkeypatch, tmp_path, capsys):
    class FakeResult:
        returncode = 2
        stdout = ""
        stderr = "boom error"

    monkeypatch.setattr(RFS.subprocess, "run", lambda cmd, capture_output, text: FakeResult())
    with pytest.raises(SystemExit) as ei:
        RFS.compose_rubrics([tmp_path / "r.json"], "deep-merge", "error")
    assert ei.value.code == 2
    assert "boom error" in capsys.readouterr().err


def test_compose_rubrics_failure_fallback_to_stdout(monkeypatch, tmp_path, capsys):
    # stderr 空なら stdout を出す分岐
    class FakeResult:
        returncode = 1
        stdout = "stdout message"
        stderr = "   "

    monkeypatch.setattr(RFS.subprocess, "run", lambda cmd, capture_output, text: FakeResult())
    with pytest.raises(SystemExit):
        RFS.compose_rubrics([tmp_path / "r.json"], "strict", "warn-and-merge")
    assert "stdout message" in capsys.readouterr().err


# ============================================================================
# main — in-process with compose_rubrics stubbed
# ============================================================================

def _write_skill_dir(tmp_path, name="run-do-thing", body=None, desc=None):
    d = tmp_path / name
    d.mkdir(parents=True, exist_ok=True)
    desc = desc or "Score things. Use when A, or B."
    body = body if body is not None else "\n## Purpose & Output Contract\nx\n## Gotchas\ny\n"
    md = d / "SKILL.md"
    md.write_text(f"---\nname: {name}\ndescription: {desc}\n---{body}", encoding="utf-8")
    return d, md


def _stub_compose(monkeypatch, rubric):
    monkeypatch.setattr(RFS, "compose_rubrics", lambda refs, strat, pol: rubric)


def _run_main(monkeypatch, argv):
    monkeypatch.setattr(sys, "argv", ["render-findings-score.py", *argv])
    return RFS.main()


@pytest.mark.parametrize("prohibition,old_score,final_score", [
    ("必ず根拠を記録する。", 100, 90),
    ("根拠を記録する。", 90, 90),
    ("## 守ること", 100, 100),
])
def test_pd002_grace_keeps_current_score_until_finalized(tmp_path, prohibition, old_score, final_score):
    skill, _ = _write_skill_dir(tmp_path, body=f"\n## 目的と出力契約\n{prohibition}\n")
    rubric_file = tmp_path / "rubric.json"
    rule = _rule("PD-002", severity="medium")
    old = _rubric([rule], threshold=95)
    enacted = _rubric([{**rule, "grace_check_profile": "explicit-prohibition"}],
                      threshold=95, rubric_version="2.0.0")
    closed = _rubric([{**rule, "check_profile": "explicit-prohibition"}],
                     threshold=95, rubric_version="2.0.0")

    results = []
    for rubric in (old, enacted, closed):
        rubric_file.write_text(json.dumps(rubric), encoding="utf-8")
        run = subprocess.run([sys.executable, "-I", str(SCRIPT), "--rubric", str(rubric_file),
                              "--target", str(skill)], text=True, capture_output=True, check=True)
        results.append(json.loads(run.stdout))
    baseline, grace, final = results

    assert grace["score"] == baseline["score"] == old_score
    for field in ("findings", "passed", "coverage"):
        assert grace[field] == baseline[field]
    assert all(finding["severity"] == "medium" for finding in grace["findings"])
    assert final["score"] == final_score
    assert grace["rubric_version"] == final["rubric_version"] == "2.0.0"
    assert "grace_warnings" not in final
    if final_score < 100:
        (warning,) = grace["grace_warnings"]
        (finding,) = final["findings"]
        assert warning == {**finding, "severity": "low"}
        assert final["passed"] is False
    else:
        assert "grace_warnings" not in grace


@pytest.mark.parametrize("severity", ["medium", "high"])
def test_added_rule_warns_without_entering_coverage_until_finalized(tmp_path, severity, monkeypatch, capsys):
    skill, _ = _write_skill_dir(tmp_path, body="\n## 目的と出力契約\n## 守ること\n")
    upstream = SCRIPT.parents[2] / "ref-skill-design-rubric/references/rubric.json"
    override = SCRIPT.parents[1] / "references/rubric.json"
    rubric = json.loads(upstream.read_text(encoding="utf-8"))
    added = {"id": "GX-001", "area": "body", "severity": severity, "applies_to_kinds": ["skill"],
             "check": "body contains '## 例'", "rationale": "猶予のある追加"}
    modified = tmp_path / "rubric.json"

    def score(path):
        run = subprocess.run([sys.executable, "-I", str(SCRIPT), "--rubric-refs", str(path),
                              str(override), "--target", str(skill)], text=True, capture_output=True, check=True)
        return json.loads(run.stdout)

    baseline = score(upstream)
    rubric["rules"].append({**added, "grace_warning_only": True})
    modified.write_text(json.dumps(rubric), encoding="utf-8")
    grace = score(modified)
    for field in ("score", "passed", "coverage", "unscored", "findings"):
        assert grace[field] == baseline[field]
    assert grace["coverage"]["applicable_rules"] == 24
    assert "blocking_reason" not in grace
    (warning,) = grace["grace_warnings"]
    assert (warning["id"], warning["severity"]) == ("GX-001", "low")
    assert added["check"] in warning["message"]

    rubric["rules"][-1] = added
    modified.write_text(json.dumps(rubric), encoding="utf-8")
    final = score(modified)
    assert "grace_warnings" not in final
    assert final["coverage"]["applicable_rules"] == 25
    assert final["unscored"][-1]["id"] == "GX-001"
    assert ("blocking_reason" in final) == (severity == "high")

    reason = "例が判定条件を満たすかは意味判断が要る"
    monkeypatch.setitem(RFS.LLM_JUDGE_RULES, "GX-001", reason)
    rc = _run_main(monkeypatch, ["--rubric-refs", str(modified), str(override), "--target", str(skill)])
    assert rc == 0
    final_human = json.loads(capsys.readouterr().out)
    assert "grace_warnings" not in final_human
    assert final_human["coverage"]["applicable_rules"] == 25
    assert final_human["coverage"]["pending_human"] == baseline["coverage"]["pending_human"] + 1
    assert {"id": "GX-001", "reason": reason} in final_human["pending_human"]
    assert final_human["unscored"] == baseline["unscored"]
    assert "blocking_reason" not in final_human


def test_main_perfect_score_passes(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([], threshold=80))
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["score"] == 100
    assert out["passed"] is True
    assert out["findings"] == []
    assert out["rubric_hash"].startswith("sha256:")


def test_main_high_severity_blocks_pass(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    # NM-001 high -> dirname mismatch
    d = tmp_path / "wrong-dir"
    d.mkdir()
    md = d / "SKILL.md"
    md.write_text(
        "---\nname: run-do-thing\ndescription: Score things. Use when A, or B.\n---"
        "\n## Purpose & Output Contract\nx\n## Gotchas\ny\n",
        encoding="utf-8",
    )
    _stub_compose(monkeypatch, _rubric([_rule("NM-001", "high", "naming")]))
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["passed"] is False
    assert any(f["id"] == "NM-001" for f in out["required_fixes"])
    assert out["score"] == 80  # 100 - 20


def test_main_score_floors_at_zero(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    # dirname=wrong-dir != name=bad-name; desc/body も多数違反させる
    d = tmp_path / "wrong-dir"
    d.mkdir()
    md = d / "SKILL.md"
    md.write_text(
        "---\nname: bad-name\ndescription: thing happens always\n---\n## Other\n",
        encoding="utf-8",
    )
    # 全 high で違反: FM-001(bad prefix) FM-002(no trigger) FM-005(non-verb)
    # BD-001(no purpose) BD-002(no gotchas) NM-001(dirname) NM-002(no prefix)
    rules = [
        _rule("FM-001", "high"),
        _rule("FM-002", "high"),
        _rule("FM-005", "high"),
        _rule("BD-001", "high", "body"),
        _rule("BD-002", "high", "body"),
        _rule("NM-001", "high", "naming"),
        _rule("NM-002", "high", "naming"),
    ]
    _stub_compose(monkeypatch, _rubric(rules))
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    # 7 件 * -20 = -140 -> 0 にクランプ
    assert out["score"] == 0
    assert out["passed"] is False


def test_main_target_is_file(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    d, md = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([]))
    # target を SKILL.md 直接指定
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(md)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["target"] == str(md)


def test_main_emit_hash_flag(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([]))
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d), "--emit-hash"])
    assert rc == 0
    assert json.loads(capsys.readouterr().out)["rubric_hash"]


def test_main_todo_human_rule_goes_to_pending(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    rule = _rule("FM-001", "high", check="something TODO(human) here")
    _stub_compose(monkeypatch, _rubric([rule]))
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["pending_human"][0]["id"] == "FM-001"
    assert out["findings"] == []  # TODO ルールは findings に入らない


def test_main_rubric_refs_path(monkeypatch, tmp_path, capsys):
    r1 = tmp_path / "r1.json"
    r2 = tmp_path / "r2.json"
    # refs[0] は L0 正本でなければ main() が fail-fast (return 1) する契約。
    # 合成順序 L0→L1→L2 を満たすため先頭レイヤに layer="L0" を付与する。
    r1.write_text(json.dumps(_rubric([], layer="L0")), encoding="utf-8")
    r2.write_text(json.dumps(_rubric([])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([], _composition_hash="hh"))
    rc = _run_main(monkeypatch, ["--rubric-refs", str(r1), str(r2), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["composition_hash"] == "hh"
    assert len(out["rubric_refs"]) == 2


def test_main_no_rubric_arg_returns_2(monkeypatch, tmp_path, capsys):
    d, _ = _write_skill_dir(tmp_path)
    rc = _run_main(monkeypatch, ["--target", str(d)])
    assert rc == 2
    assert "either --rubric or --rubric-refs required" in capsys.readouterr().err


def test_main_rubric_not_found_returns_2(monkeypatch, tmp_path, capsys):
    d, _ = _write_skill_dir(tmp_path)
    missing = tmp_path / "nope.json"
    rc = _run_main(monkeypatch, ["--rubric", str(missing), "--target", str(d)])
    assert rc == 2
    assert "rubric not found" in capsys.readouterr().err


def test_main_skill_md_not_found_returns_2(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    empty_dir = tmp_path / "empty-skill"
    empty_dir.mkdir()
    _stub_compose(monkeypatch, _rubric([]))
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(empty_dir)])
    assert rc == 2
    assert "SKILL.md not found" in capsys.readouterr().err


# ============================================================================
# main — argparse usage error via subprocess
# ============================================================================

def test_main_missing_target_argparse_error():
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--rubric", "x.json"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    assert r.returncode == 2
    assert "--target" in r.stderr or "required" in r.stderr


# ============================================================================
# 被覆率の申告と fail-closed
#
# 「検査していない」が「合格」へ吸い込まれる経路が塞がっているかを見る。
# ここが緩むと threshold 80 が「未実装なら満たされる」へ静かに反転する。
# ============================================================================

def test_rule_applies_wildcard_and_explicit():
    assert RFS.rule_applies({"id": "X"}, "skill") is True          # 既定は '*'
    assert RFS.rule_applies({"applies_to_kinds": ["*"]}, "hook") is True
    assert RFS.rule_applies({"applies_to_kinds": ["agent"]}, "skill") is False
    assert RFS.rule_applies({"applies_to_kinds": ["agent"]}, "agent") is True


def test_main_not_applicable_rule_excluded_from_coverage(monkeypatch, tmp_path, capsys):
    """対象種別が違う rule は減点もせず、被覆率の分母にも入らない。"""
    rp = tmp_path / "rubric.json"
    rule = {"id": "AG-002", "severity": "high", "area": "agent", "check": "",
            "applies_to_kinds": ["agent"]}
    rp.write_text(json.dumps(_rubric([rule])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([rule]))
    _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert out["passed"] is True
    assert out["coverage"]["applicable_rules"] == 0
    assert out["coverage"]["not_applicable"] == 1
    assert out["not_applicable"][0]["id"] == "AG-002"


def test_main_unscored_high_rule_blocks_pass(monkeypatch, tmp_path, capsys):
    """適用対象なのに判定実装が無い high rule は、満点でも合格にしない。"""
    rp = tmp_path / "rubric.json"
    rule = {"id": "ZZ-999", "severity": "high", "area": "future", "check": "",
            "applies_to_kinds": ["skill"]}
    rp.write_text(json.dumps(_rubric([rule])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([rule]))
    _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert out["score"] == 100          # 減点は発生しない (違反を捏造しない)
    assert out["passed"] is False       # が、合格とも言わない
    assert out["unscored"][0]["id"] == "ZZ-999"
    assert "ZZ-999" in out["blocking_reason"]


def test_main_unscored_low_rule_does_not_block_but_is_declared(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rule = {"id": "ZZ-001", "severity": "low", "area": "future", "check": ""}
    rp.write_text(json.dumps(_rubric([rule])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([rule]))
    _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert out["passed"] is True
    assert out["coverage"]["unscored"] == 1
    assert "blocking_reason" not in out


def test_main_llm_judge_rule_goes_to_pending_not_scored(monkeypatch, tmp_path, capsys):
    rp = tmp_path / "rubric.json"
    rule = {"id": "BD-004", "severity": "high", "area": "body", "check": ""}
    rp.write_text(json.dumps(_rubric([rule])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([rule]))
    _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert [p["id"] for p in out["pending_human"]] == ["BD-004"]
    assert out["coverage"]["scored"] == 0
    assert out["passed"] is True


def test_main_pg001_is_scored_after_rubric_ssot_sync(monkeypatch, tmp_path, capsys):
    """PG-001 は rubric-text pending ではなく実 checker で採点する。"""
    rp = tmp_path / "rubric.json"
    rule = {"id": "PG-001", "severity": "high", "area": "prompt", "check": ""}
    rp.write_text(json.dumps(_rubric([rule])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([rule]))
    _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert out["pending_human"] == []
    assert out["coverage"]["scored"] == 1
    assert out["passed"] is True


def test_main_emits_plugin_and_skill_for_eval_log_routing(monkeypatch, tmp_path, capsys):
    """eval-log/<plugin>/ の振り分けキーを出す (出さないと全件 core/ に落ちる)。"""
    plugin = tmp_path / "plugins" / "demo-plugin"
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "demo-plugin"}), encoding="utf-8")
    (plugin / "skills").mkdir()
    d, _ = _write_skill_dir(plugin / "skills")
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    _stub_compose(monkeypatch, _rubric([]))
    _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert out["plugin"] == "demo-plugin"
    assert out["skill"] == "run-do-thing"
    assert out["target_kind"] == "skill"


# ============================================================================
# 新規実装 rule
# ============================================================================

def test_pd002_pass_with_key_rules_heading():
    body = "\n# t\n\n## Purpose & Output Contract\nx\n\n## Key Rules\n1. a\n"
    assert RFS.check_rule(_rule("PD-002"), {}, body, Path(".")) is None


def test_pd002_fail_missing_heading():
    body = "\n# t\n\n## 概要\nMUST do x\n"
    f = RFS.check_rule(_rule("PD-002"), {}, body, Path("."))
    assert f is not None and "## Purpose" in f["message"]


def test_pd002_fail_missing_prohibition():
    body = "\n# t\n\n## Purpose & Output Contract\nただの説明。\n"
    f = RFS.check_rule(_rule("PD-002"), {}, body, Path("."))
    assert f is not None and "Key Rule" in f["message"]


def test_pd002_ignores_content_past_line_30():
    body = "\n## Purpose\n" + "\n".join(f"line {i}" for i in range(40)) + "\nMUST x\n"
    f = RFS.check_rule(_rule("PD-002"), {}, body, Path("."))
    assert f is not None  # 30 行より後の禁則では救済しない


def test_pd002_pass_with_japanese_heading():
    # BD-001 が認める日本語の見出しは PD-002 も認める (BD-001 ⊂ PD-002)。
    body = "\n# t\n\n## 目的と出力契約\nx\n\n## Key Rules\n1. 必ず a\n"
    assert RFS.check_rule(_rule("PD-002"), {}, body, Path(".")) is None
    assert RFS.check_rule(_rule("BD-001", "high", "body"), {}, body, Path(".")) is None


@pytest.mark.parametrize(
    "body",
    [
        "\n# t\n\n### 目的と出力契約\n必ず x\n",
        "\n# t\n\n## 目的と出力契約（補足）\n必ず x\n",
        "\n## 概要\n" + "\n".join(f"line {i}" for i in range(40)) + "\n## 目的と出力契約\n必ず x\n",
    ],
)
def test_pd002_japanese_heading_requires_whole_line_in_head(body):
    f = RFS.check_rule(_rule("PD-002"), {}, body, Path("."))
    assert f is not None and "## Purpose" in f["message"]


def _knowledge_skill(tmp_path, entries, *, plugin_scope=False, declare=True):
    """knowledge loop を持つ skill を組み立てる。"""
    plugin = tmp_path / "plugins" / "kb-plugin"
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "kb-plugin"}), encoding="utf-8")
    (plugin / "skills").mkdir()
    d, _ = _write_skill_dir(plugin / "skills", name="run-kb")
    kdir = (plugin if plugin_scope else d) / "knowledge"
    kdir.mkdir()
    (kdir / "router.json").write_text(json.dumps({"categories": {}}), encoding="utf-8")
    (kdir / "cat.json").write_text(json.dumps(entries), encoding="utf-8")
    return d, kdir


FULL_ENTRY = {"id": "K-1", "title": "t", "intent": "x すること",
              "background": "b", "keywords": ["a"], "source": "s.md"}


def test_kl001_skips_when_no_knowledge_loop(tmp_path):
    d, _ = _write_skill_dir(tmp_path)
    assert RFS.check_rule(_rule("KL-001", "high"), {}, "", d) is None


def test_kl001_pass_with_router_and_three_entries(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    assert RFS.check_rule(_rule("KL-001", "high"), {}, "", d) is None


def test_kl001_fail_too_few_entries(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 2)
    f = RFS.check_rule(_rule("KL-001", "high"), {}, "", d)
    assert f is not None and "< 3" in f["message"]


def test_kl001_declared_but_missing_dir_fails(tmp_path):
    d, _ = _write_skill_dir(tmp_path)
    f = RFS.check_rule(_rule("KL-001", "high"), {"knowledge_loop": "true"}, "", d)
    assert f is not None and "knowledge/ が無い" in f["message"]


def test_kl_others_silent_when_dir_missing(tmp_path):
    """同じ 1 つの欠落で KL-002..005 まで重ねて減点しない。"""
    d, _ = _write_skill_dir(tmp_path)
    for rid in ("KL-002", "KL-003", "KL-004", "KL-005"):
        assert RFS.check_rule(_rule(rid), {"knowledge_loop": "true"}, "", d) is None


def test_kl002_reports_scale_not_just_first_violation(tmp_path):
    bad = {"id": "K-9", "intent": "x すること", "background": "b",
           "keywords": ["a"], "source": "s.md"}   # title/content 欠落
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY, bad, dict(bad, id="K-10")])
    f = RFS.check_rule(_rule("KL-002"), {}, "", d)
    assert f is not None
    assert "2/3 entry" in f["message"] and "title|content" in f["message"]


def test_kl003_fail_without_deterministic_search(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    f = RFS.check_rule(_rule("KL-003"), {}, "", d)
    assert f is not None and "AI 意味検索のみは FAIL" in f["message"]


def test_kl003_pass_with_weighted_search_script(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    (d / "scripts").mkdir()
    (d / "scripts" / "search_knowledge.py").write_text(
        "FIELD_WEIGHTS = {'title': 3}\n", encoding="utf-8")
    assert RFS.check_rule(_rule("KL-003"), {}, "", d) is None


def _declare_script_refs(d, refs):
    md = d / "SKILL.md"
    text = md.read_text(encoding="utf-8")
    block = "script_refs:\n" + "".join(f"  - {r}\n" for r in refs)
    md.write_text(text.replace("---\n", "---\n" + block, 1), encoding="utf-8")


def test_kl003_pass_with_declared_script_defining_weight_table(tmp_path):
    """名前に search を含まなくても、script_refs で宣言し重みの表を持てば通す。"""
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    (d / "scripts").mkdir()
    (d / "scripts" / "extract-knowledge-matches.py").write_text(
        "FIELD_WEIGHTS = {'title': 3}\n", encoding="utf-8")
    _declare_script_refs(d, ["scripts/extract-knowledge-matches.py"])
    assert RFS.check_rule(_rule("KL-003"), {}, "", d) is None


def test_kl003_declared_script_needs_weight_table_not_just_word(tmp_path):
    """検索結果を記録するだけの script は field_weights の語を持つが、重みの表は無い。"""
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    (d / "scripts").mkdir()
    (d / "scripts" / "build-usage-log.py").write_text(
        'KEYS = ("terms", "field_weights")\n', encoding="utf-8")
    _declare_script_refs(d, ["scripts/build-usage-log.py"])
    f = RFS.check_rule(_rule("KL-003"), {}, "", d)
    assert f is not None and "build-usage-log.py" in f["message"]


def test_kl003_undeclared_script_is_not_searched(tmp_path):
    """宣言も search の名前も無い script は探さない (従来どおり stage 不在で FAIL)。"""
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    (d / "scripts").mkdir()
    (d / "scripts" / "extract-knowledge-matches.py").write_text(
        "FIELD_WEIGHTS = {'title': 3}\n", encoding="utf-8")
    f = RFS.check_rule(_rule("KL-003"), {}, "", d)
    assert f is not None and "AI 意味検索のみは FAIL" in f["message"]


def test_kl003_fail_when_search_script_has_no_weighting(tmp_path):
    """ファイル名を合わせただけでは通さない (全文一致のみは FAIL)。"""
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    (d / "scripts").mkdir()
    (d / "scripts" / "search_knowledge.py").write_text(
        "def search(q, items):\n    return [i for i in items if q in i]\n", encoding="utf-8")
    f = RFS.check_rule(_rule("KL-003"), {}, "", d)
    assert f is not None and "weight" in f["message"]


def test_kl004_fail_without_usage_recording(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    f = RFS.check_rule(_rule("KL-004"), {}, "", d)
    assert f is not None and "feedback loop 未配線" in f["message"]


def test_kl004_fail_when_recorder_omits_fields(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    (d / "scripts").mkdir()
    (d / "scripts" / "record_usage.py").write_text(
        "LOG = 'usage-log.jsonl'\nmatched_ids = []\n", encoding="utf-8")
    f = RFS.check_rule(_rule("KL-004"), {}, "", d)
    assert f is not None and "used_ids" in f["message"]


def test_kl004_pass_with_full_recorder(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    (d / "scripts").mkdir()
    (d / "scripts" / "record_usage.py").write_text(
        "LOG='usage-log.jsonl'\nmatched_ids=[]\nused_ids=[]\nsatisfaction=0\n",
        encoding="utf-8")
    assert RFS.check_rule(_rule("KL-004"), {}, "", d) is None


def test_kl_plugin_scope_requires_declaration(tmp_path):
    """plugin 直下の knowledge/ を、宣言していない sibling skill へ波及させない。"""
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3, plugin_scope=True)
    assert RFS.check_rule(_rule("KL-001", "high"), {}, "", d) is None   # 宣言なし → skip
    assert RFS.check_rule(_rule("KL-001", "high"), {"knowledge_loop": "y"}, "", d) is None


def test_kl005_fail_without_documented_thresholds(tmp_path):
    d, _ = _knowledge_skill(tmp_path, [FULL_ENTRY] * 3)
    f = RFS.check_rule(_rule("KL-005", "low"), {}, "", d)
    assert f is not None and "分割閾値" in f["message"]


def _bundle_repo(tmp_path, *, distributable=None, sidecar=None, bundled=False):
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    (root / ".claude-plugin").mkdir()
    (root / ".claude-plugin" / "bundles.json").write_text(
        json.dumps({"bundles": [{"name": "b", "plugins": ["p1"] if bundled else []}]}),
        encoding="utf-8")
    plugin = root / "plugins" / "p1"
    (plugin / ".claude-plugin").mkdir(parents=True)
    manifest = {"name": "p1"}
    if distributable is not None:
        manifest["distributable"] = distributable
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps(manifest), encoding="utf-8")
    if sidecar is not None:
        (plugin / "references").mkdir()
        (plugin / "references" / "package-contract.json").write_text(
            json.dumps({"distribution": {"distributable": sidecar}}), encoding="utf-8")
    (plugin / "skills").mkdir()
    d, _ = _write_skill_dir(plugin / "skills")
    return d


def test_bnd001_fail_when_distributable_plugin_unbundled(tmp_path):
    d = _bundle_repo(tmp_path, bundled=False)
    f = RFS.check_rule(_rule("BND-001", "high"), {}, "", d)
    assert f is not None and "bundles.json" in f["message"]


def test_bnd001_pass_when_bundled(tmp_path):
    d = _bundle_repo(tmp_path, bundled=True)
    assert RFS.check_rule(_rule("BND-001", "high"), {}, "", d) is None


def test_bnd001_skips_non_distributable_manifest(tmp_path):
    d = _bundle_repo(tmp_path, distributable=False, bundled=False)
    assert RFS.check_rule(_rule("BND-001", "high"), {}, "", d) is None


def test_bnd001_sidecar_overrides_manifest(tmp_path):
    """配布可否の SSOT は sidecar package-contract.json が優先 (dev-graph の形)。"""
    d = _bundle_repo(tmp_path, distributable=None, sidecar=False, bundled=False)
    assert RFS.check_rule(_rule("BND-001", "high"), {}, "", d) is None


def _prompt_repo(tmp_path, anchor):
    plugin = tmp_path / "plugins" / "p1"
    (plugin / "agents").mkdir(parents=True)
    (plugin / "agents" / "worker.md").write_text(
        f"---\nname: worker\n---\n{anchor}\nbody\n", encoding="utf-8")
    (plugin / "skills").mkdir()
    d, _ = _write_skill_dir(plugin / "skills")
    (d / "prompts").mkdir()
    (d / "prompts" / "R1-agent-worker.md").write_text("x", encoding="utf-8")
    return d


def test_pg002_pass_with_bare_r_id_anchor(tmp_path):
    d = _prompt_repo(tmp_path, "<!-- responsibility: R1 -->")
    assert RFS.check_rule(_rule("PG-002"), {}, "", d) is None


def test_pg002_pass_with_full_stem_anchor(tmp_path):
    d = _prompt_repo(tmp_path, "<!-- responsibility: R1-agent-worker -->")
    assert RFS.check_rule(_rule("PG-002"), {}, "", d) is None


def test_pg002_fail_on_cross_wired_stem(tmp_path):
    """R 番号が合っていても別 agent の stem なら交差配線として落とす。"""
    d = _prompt_repo(tmp_path, "<!-- responsibility: R1-agent-other -->")
    f = RFS.check_rule(_rule("PG-002"), {}, "", d)
    assert f is not None and "一致しない" in f["message"]


def test_pg002_fail_when_anchor_absent(tmp_path):
    d = _prompt_repo(tmp_path, "no anchor here")
    f = RFS.check_rule(_rule("PG-002"), {}, "", d)
    assert f is not None and "アンカーが無い" in f["message"]


def test_pg002_skips_skill_without_prompts(tmp_path):
    d, _ = _write_skill_dir(tmp_path)
    assert RFS.check_rule(_rule("PG-002"), {}, "", d) is None


# ============================================================================
# PG-001: prompt_required -> canonical Markdown prompt
# ============================================================================

def _write_responsibility_skill(
    tmp_path, rows, prompt_names=(), kind="run", responsibility_refs=(), prompt_bodies=None,
):
    d = tmp_path / "plugins" / "demo" / "skills" / "run-demo"
    d.mkdir(parents=True)
    lines = ["---", "name: run-demo", f"kind: {kind}", "responsibilities:"]
    for rid, name, required in rows:
        lines.extend([
            f"  - id: {rid}",
            f"    name: {name}",
            f"    prompt_required: {'true' if required else 'false'}",
        ])
    if responsibility_refs:
        lines.append("responsibility_refs:")
        lines.extend(f"  - prompts/{name}" for name in responsibility_refs)
    lines.extend(["---", "", "## Purpose & Output Contract", "x", "", "## Gotchas", "x"])
    (d / "SKILL.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (d / "prompts").mkdir()
    for name in prompt_names:
        body = (prompt_bodies or {}).get(name, "# Prompt\n")
        (d / "prompts" / name).write_text(body, encoding="utf-8")
    return d


def test_pg001_passes_exact_composite_id_markdown(tmp_path):
    d = _write_responsibility_skill(
        tmp_path, [("R1-elicit", "elicit", True)], ["R1-elicit.md"],
    )
    assert RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d) is None


def test_pg001_passes_bare_id_name_projection(tmp_path):
    d = _write_responsibility_skill(
        tmp_path, [("R1", "gate-review", True)], ["R1-gate-review.md"],
    )
    assert RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d) is None


def test_pg001_ignores_prompt_required_false(tmp_path):
    d = _write_responsibility_skill(tmp_path, [("R9", "retry", False)], [])
    assert RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d) is None


def test_pg001_fails_missing_or_yaml_only_required_prompt(tmp_path):
    d = _write_responsibility_skill(
        tmp_path, [("R1", "elicit", True)], ["R1-elicit.yaml"],
    )
    finding = RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d)
    assert finding is not None
    assert finding["severity"] == "high"
    assert "Markdown prompt" in finding["message"]


def test_pg001_passes_explicit_ref_bound_to_same_responsibility(tmp_path):
    d = _write_responsibility_skill(
        tmp_path,
        [("R1-assign", "assign", True)],
        ["R1-review-readability.md"],
        responsibility_refs=["R1-review-readability.md"],
        prompt_bodies={
            "R1-review-readability.md":
                "# Prompt\n\n| responsibility | R1-assign (review) |\n",
        },
    )
    assert RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d) is None


def test_pg001_rejects_explicit_ref_without_matching_body_binding(tmp_path):
    d = _write_responsibility_skill(
        tmp_path,
        [("R1-assign", "assign", True)],
        ["R1-review-readability.md"],
        responsibility_refs=["R1-review-readability.md"],
        prompt_bodies={"R1-review-readability.md": "# Prompt\n\n| responsibility | R2 |\n"},
    )
    finding = RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d)
    assert finding is not None and "Markdown prompt" in finding["message"]


def test_pg001_rejects_unlisted_alias_even_if_body_declares_id(tmp_path):
    d = _write_responsibility_skill(
        tmp_path,
        [("R1-assign", "assign", True)],
        ["R1-review-readability.md"],
        prompt_bodies={
            "R1-review-readability.md": "# Prompt\n\n| responsibility | R1-assign |\n",
        },
    )
    finding = RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d)
    assert finding is not None and "Markdown prompt" in finding["message"]


def test_pg001_rejects_responsibility_ref_outside_local_prompts(tmp_path):
    d = _write_responsibility_skill(
        tmp_path,
        [("R1", "elicit", True)],
        ["R1-elicit.md"],
        responsibility_refs=["../outside.md"],
    )
    finding = RFS.check_rule(_rule("PG-001", "high"), {"kind": "run"}, "", d)
    assert finding is not None and "skill-local prompts/*.md 外" in finding["message"]


# ============================================================================
# REG-001: completeness + canonical per-skill trace validator
# ============================================================================

def _registration_fixture(tmp_path, with_trace):
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    skill = root / "plugins" / "demo" / "skills" / "run-demo"
    skill.mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "scripts" / "validate-plugin-completeness.py").write_text("", encoding="utf-8")
    validator = (
        root / "plugins" / "harness-creator" / "skills" / "run-build-skill"
        / "scripts" / "validate-build-trace.py"
    )
    validator.parent.mkdir(parents=True)
    validator.write_text("", encoding="utf-8")
    if with_trace:
        trace = root / "eval-log" / "demo" / "run-demo" / "skill-build-trace.json"
        trace.parent.mkdir(parents=True)
        trace.write_text("{}\n", encoding="utf-8")
    return root, skill, validator


def test_reg001_legacy_without_per_skill_trace_checks_completeness_only(
    monkeypatch, tmp_path,
):
    root, skill, _ = _registration_fixture(tmp_path, with_trace=False)
    calls = []

    class Result:
        returncode = 0
        stdout = "ok"
        stderr = ""

    monkeypatch.setattr(
        RFS.subprocess, "run",
        lambda command, **kwargs: calls.append((command, kwargs)) or Result(),
    )
    assert RFS.check_rule(_rule("REG-001", "high"), {}, "", skill) is None
    assert len(calls) == 1
    assert calls[0][0][1] == str(root / "scripts" / "validate-plugin-completeness.py")


def test_reg001_existing_trace_uses_canonical_validator(monkeypatch, tmp_path):
    root, skill, validator = _registration_fixture(tmp_path, with_trace=True)
    calls = []

    class Result:
        returncode = 0
        stdout = "ok"
        stderr = ""

    monkeypatch.setattr(
        RFS.subprocess, "run",
        lambda command, **kwargs: calls.append((command, kwargs)) or Result(),
    )
    assert RFS.check_rule(_rule("REG-001", "high"), {}, "", skill) is None
    assert len(calls) == 2
    assert calls[1][0][1] == str(validator)
    assert calls[1][0][2] == str(
        root / "eval-log" / "demo" / "run-demo" / "skill-build-trace.json"
    )


def test_reg001_existing_invalid_trace_is_high_finding(monkeypatch, tmp_path):
    _, skill, _ = _registration_fixture(tmp_path, with_trace=True)
    calls = 0

    class Result:
        stdout = ""

        def __init__(self, code):
            self.returncode = code
            self.stderr = "bad trace" if code else ""

    def run(command, **kwargs):
        nonlocal calls
        calls += 1
        return Result(0 if calls == 1 else 1)

    monkeypatch.setattr(RFS.subprocess, "run", run)
    finding = RFS.check_rule(_rule("REG-001", "high"), {}, "", skill)
    assert finding is not None
    assert finding["severity"] == "high"
    assert "canonical validate-build-trace.py exit=1" in finding["message"]

@pytest.mark.parametrize('rule_text,expected', [('## 守ること', True), ('守ることを確認する。', False), ('## 守ること（補足）', False)])
def test_pd002_japanese_key_rule_alias_is_an_exact_heading(rule_text, expected):
    body = '## 目的と出力契約\n\n成果物を返す。\n\n' + rule_text + '\n制約に従う。\n'
    assert (RFS.check_rule(_rule('PD-002'), {}, body, Path('.')) is None) is expected


def test_bd001_does_not_imply_pd002_after_first30_lines():
    body = '\n'.join('説明' for _ in range(31)) + '\n## 目的と出力契約\n\n出力を作る。\n必ず条件を守る。\n'
    assert RFS.check_rule(_rule('BD-001'), {}, body, Path('.')) is None
    assert RFS.check_rule(_rule('PD-002'), {}, body, Path('.')) is not None


def test_knowledge_denominator_excludes_graph_and_relation_indexes(tmp_path):
    card = {"id": "C1", "title": "Actual knowledge", "intent": "Use it", "background": "Context", "tags": ["topic"], "source": {"file": "source.md"}}
    (tmp_path / "category.json").write_text(json.dumps({"entries": [card], "sources": [{"id": "SOURCE"}]}))
    (tmp_path / "knowledge-graph.json").write_text(json.dumps({"nodes": [{"id": "NODE"}], "edges": [{"from": "NODE", "to": "NODE"}], "associations": [{"source": "NODE", "target": "NODE"}]}))
    (tmp_path / "knowledge-relations.json").write_text(json.dumps({"relations": [{"id": "RELATION"}]}))
    assert RFS._knowledge_entries(tmp_path) == [card]
    assert RFS._check_knowledge_loop("KL-002", tmp_path, tmp_path, lambda msg, loc: msg) is None
    card.pop("source")
    (tmp_path / "category.json").write_text(json.dumps({"entries": [card]}))
    assert "source" in RFS._check_knowledge_loop("KL-002", tmp_path, tmp_path, lambda msg, loc: msg)


# --- review B の [低] の回帰 ----------------------------------------------------

@pytest.mark.parametrize("fence", ["```", "~~~", "````markdown"])
def test_japanese_heading_inside_code_fence_is_not_a_heading(fence):
    """フェンスの中の「## 目的と出力契約」は見出しではないので BD-001・BD-002・PD-002 を通さない。"""
    close = fence.rstrip("markdown")
    body = f"{fence}\n## 目的と出力契約\n## つまずきやすい点\n## 守ること\n{close}\n本文\n"
    assert RFS.check_rule(_rule("BD-001", "high", "body"), {}, body, Path(".")) is not None
    assert RFS.check_rule(_rule("BD-002", "medium", "body"), {}, body, Path(".")) is not None
    assert RFS.check_rule(_rule("PD-002", "medium", "body"), {}, body, Path(".")) is not None


def test_japanese_heading_after_closed_fence_is_accepted():
    body = "```\n# example\n```\n## 目的と出力契約\nx\n## 守ること\ny\n## つまずきやすい点\nz\n"
    assert RFS.check_rule(_rule("BD-001", "high", "body"), {}, body, Path(".")) is None
    assert RFS.check_rule(_rule("BD-002", "medium", "body"), {}, body, Path(".")) is None
    assert RFS.check_rule(_rule("PD-002", "medium", "body"), {}, body, Path(".")) is None


def test_pd002_fail_message_names_japanese_forms():
    f = RFS.check_rule(_rule("PD-002", "medium", "body"), {}, "## 目的と出力契約\nx\n", Path("."))
    assert f is not None and "## 守ること" in f["message"]


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, timeout=60)


def test_cli_broken_rubric_json_is_input_error(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    proc = _cli("--rubric-refs", str(bad), "--target", str(d))
    assert proc.returncode == 2
    assert "Traceback" not in proc.stderr


def test_cli_array_rubric_is_input_error(tmp_path):
    bad = tmp_path / "arr.json"
    bad.write_text("[1, 2]", encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    proc = _cli("--rubric-refs", str(bad), "--target", str(d))
    assert proc.returncode == 2
    assert "Traceback" not in proc.stderr


def test_cli_non_utf8_skill_md_is_input_error(tmp_path):
    l0 = ROOT / "plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json"
    d, md = _write_skill_dir(tmp_path)
    md.write_bytes(b"\xff\xfe" + md.read_bytes())
    proc = _cli("--rubric-refs", str(l0), "--target", str(d))
    assert proc.returncode == 2
    assert "Traceback" not in proc.stderr


def test_header_has_frontmatter_keys_and_exit_codes():
    text = SCRIPT.read_text(encoding="utf-8")
    head = text.split('"""', 1)[0]
    for key in ("name", "purpose", "inputs", "outputs", "contexts", "network",
                "write-scope", "dependencies"):
        assert f"# {key}:" in head, key
    assert "complex checks are TODO" not in text
    assert "exit codes:" in text


# ---------- 壊れた rubric は理由付きの exit 2 (traceback で落とさない) ----------

L0_PATH = ROOT / "plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json"


def _broken_l0(tmp_path, mutate):
    data = json.loads(L0_PATH.read_text(encoding="utf-8"))
    mutate(data)
    p = tmp_path / "broken.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def _set_rule0(key, value):
    return lambda d: d["rules"][0].__setitem__(key, value)


@pytest.mark.parametrize("mutate,reason", [
    # 必要なキーが無い
    (lambda d: d.pop("rules"), "rules"),
    (lambda d: d["rules"][0].pop("id"), "rules[0].id"),
    # 型が違う
    (lambda d: d.__setitem__("rules", {}), "rules"),
    (lambda d: d["rules"].append("FM-999"), "が object でない"),
    (_set_rule0("id", ["FM-001"]), "rules[0].id"),
    (_set_rule0("id", 5), "rules[0].id"),
    (_set_rule0("check", 5), "rules[0].check"),
    (_set_rule0("check", None), "rules[0].check"),
    (_set_rule0("severity", ["high"]), "rules[0].severity"),
    (_set_rule0("area", 1), "rules[0].area"),
    (_set_rule0("applies_to_kinds", 5), "rules[0].applies_to_kinds"),
    (_set_rule0("applies_to_kinds", "skill"), "rules[0].applies_to_kinds"),
    (lambda d: d.__setitem__("threshold", None), "threshold"),
    (lambda d: d.__setitem__("threshold", [80]), "threshold"),
    (lambda d: d.__setitem__("threshold", True), "threshold"),
    (lambda d: d.__setitem__("threshold", 80.5), "threshold"),
    (lambda d: d.__setitem__("threshold", "eighty"), "threshold"),
    (lambda d: d.__setitem__("layer", 0), "layer"),
])
@pytest.mark.parametrize("mode", ["--rubric-refs", "--rubric"])
def test_cli_malformed_rubric_is_input_error_with_reason(tmp_path, mutate, reason, mode):
    bad = _broken_l0(tmp_path, mutate)
    d, _ = _write_skill_dir(tmp_path)
    proc = _cli(mode, str(bad), "--target", str(d))
    assert proc.returncode == 2, proc.stderr
    assert "Traceback" not in proc.stderr
    assert reason in proc.stderr
    assert proc.stdout == ""


def test_main_malformed_composed_rubric_is_input_error(monkeypatch, tmp_path, capsys):
    """各ファイルが正しくても、合成した結果の型が違えば exit 2 で止める。"""
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    d, _ = _write_skill_dir(tmp_path)
    _stub_compose(monkeypatch, _rubric([_rule("FM-001", check=None)]))
    rc = _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    captured = capsys.readouterr()
    assert rc == 2
    assert "合成した rubric: rules[0].check" in captured.err
    assert captured.out == ""


def test_validate_rubric_accepts_partial_overlay_and_repo_rubrics():
    """L1/L2 は一部の rule だけを上書きする差分。id と rules 以外は無くてよい。"""
    overlay = {"layer": "L1", "rules": [{"id": "KL-002", "check": "x"}]}
    assert RFS.validate_rubric(overlay, "overlay") is overlay
    assert RFS.validate_rubric({"rules": [], "threshold": "80"}, "s")["threshold"] == "80"
    for path in sorted(ROOT.glob("plugins/*/skills/*/references/rubric.json")):
        RFS.load_rubric(path)  # 例外を出さない


# ============================================================================
# --write-rubric-verdict: 機械採点 + LLM 判定から rubric-verdict.json を書く (harness-g67 step 2)
# ============================================================================

from jsonschema import Draft7Validator  # noqa: E402

VERDICT_SCHEMA = ROOT / "plugins/harness-creator/skills/run-build-skill/schemas/content-review-verdict.schema.json"
CRITERIA_FRONT = (
    "feedback_contract:\n  max_iterations: 2\n  criteria:\n"
    "    - id: IN1\n      text: 入力を確かめる\n      verify_by: script\n"
)
JUDGED_RULES = [_rule("FM-001", "low"), _rule("BD-004", "high", "body"), _rule("XX-999", "high", "body")]


def _verdict_repo(tmp_path, name="run-do-thing", front=CRITERIA_FRONT):
    """lint-content-review.py --print-target が使える最小の repo (tmp に閉じる)。"""
    (tmp_path / ".git").mkdir()
    (tmp_path / "scripts").mkdir()
    for script in ("lint-content-review.py", "feedback_contract_ssot.py"):
        (tmp_path / "scripts" / script).write_bytes((ROOT / "scripts" / script).read_bytes())
    d = tmp_path / "plugins" / "p1" / "skills" / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Score things. Use when A, or B.\n{front}---"
        "\n## Purpose & Output Contract\nx\n## Gotchas\ny\n",
        encoding="utf-8",
    )
    out = tmp_path / "eval-log" / "p1" / name / "content-review" / "rubric-verdict.json"
    return d, out


def _judgments(tmp_path, **override):
    doc = {
        "reviewer": "assign-skill-design-evaluator",
        "judgments": {
            "BD-004": {"verdict": "PASS", "reason": "trigger 2 つが手順 1・2 に対応する"},
            "XX-999": {"verdict": "PASS", "reason": "本文を読んで満たすと判断した"},
        },
        "positive_feedback": ["契約の節が先頭にある"],
    }
    doc.update(override)
    path = tmp_path / "judgments.json"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return path


def _write_verdict(monkeypatch, tmp_path, rules=JUDGED_RULES, judgments=None, skill=None):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric([])), encoding="utf-8")
    d, out = skill or _verdict_repo(tmp_path)
    _stub_compose(monkeypatch, _rubric(rules))
    rc = _run_main(monkeypatch, [
        "--rubric", str(rp), "--target", str(d),
        "--write-rubric-verdict", str(out), "--judgments", str(judgments or _judgments(tmp_path)),
    ])
    return rc, out


def _lint_of(tmp_path):
    spec = importlib.util.spec_from_file_location("lint_content_review_rfs", tmp_path / "scripts" / "lint-content-review.py")
    lint = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lint)
    return lint


def test_rubric_verdict_is_written_from_the_score_and_the_judgments(monkeypatch, tmp_path, capsys):
    rc, path = _write_verdict(monkeypatch, tmp_path)
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    stdout = json.loads(captured.out)
    assert stdout["rubric_verdict"] == {"path": str(path), "verdict": "PASS"}
    assert _schema_errors(stdout) == []  # rubric_verdict を足した出力も schema を満たす
    verdict = json.loads(path.read_text(encoding="utf-8"))
    assert verdict["review_kind"] == "rubric" and verdict["verdict"] == "PASS"
    assert verdict["reviewer"] == "assign-skill-design-evaluator"
    assert verdict["feedback_loop"]["criteria_evaluated"] == ["IN1"]  # frontmatter の criteria から
    assert verdict["feedback_loop"]["negative_feedback"] == []
    assert verdict["feedback_loop"]["next_action"] == "none"
    assert "BD-004, XX-999" in verdict["notes"] and stdout["rubric_hash"] in verdict["notes"]
    Draft7Validator(json.loads(VERDICT_SCHEMA.read_text(encoding="utf-8"))).validate(verdict)
    # target は lint の --print-target と同じで、lint の検査をそのまま通る
    lint = _lint_of(tmp_path)
    assert verdict["target"]["skill_md_sha256"] == lint._skill_sha256("p1", "run-do-thing")
    assert verdict["target"]["skill_dir_digest"] == lint._skill_dir_digest("p1", "run-do-thing")
    assert lint._check_verdict(path, "p1", "run-do-thing", "rubric-verdict.json") is None


def test_every_gap_is_reported_at_once_and_nothing_is_written(monkeypatch, tmp_path, capsys):
    judgments = _judgments(tmp_path, judgments={"BD-004": {"verdict": "PASS", "reason": "ok"}}, positive_feedback=[])
    rc, path = _write_verdict(monkeypatch, tmp_path, judgments=judgments)
    err = capsys.readouterr().err
    assert rc == 3
    assert "XX-999: 判定が無い" in err and "positive_feedback が空" in err  # 1 回で全部並ぶ
    assert not path.exists()


@pytest.mark.parametrize("override, message", [
    ({"judgments": {"BD-004": {"verdict": "PASS", "reason": "ok"}, "XX-999": {"verdict": "PASS", "reason": "ok"},
                    "FM-001": {"verdict": "PASS", "reason": "上書き"}}}, "FM-001: 機械で採点した rule"),
    ({"judgments": {"BD-004": {"verdict": "OK", "reason": "ok"}, "XX-999": {"verdict": "PASS", "reason": "ok"}}}, "BD-004: verdict は"),
    ({"judgments": {"BD-004": {"verdict": "PASS", "reason": " "}, "XX-999": {"verdict": "PASS", "reason": "ok"}}}, "BD-004: reason"),
    ({"reviewer": "elegant-improvement-executor"}, "独立した評価者"),
    ({"reviewer": ""}, "reviewer が無い"),
    ({"criteria_evaluated": ["OUT1"]}, "['IN1'] が無い"),
    ({"criteria_evaluated": ["IN1", "IN1"]}, "重複の無い"),
    ({"notes": 3}, "notes は文字列"),
])
def test_judgments_that_do_not_close_the_gaps_are_rejected(monkeypatch, tmp_path, capsys, override, message):
    rc, path = _write_verdict(monkeypatch, tmp_path, judgments=_judgments(tmp_path, **override))
    assert rc == 3
    assert message in capsys.readouterr().err
    assert not path.exists()


def test_a_skill_without_criteria_needs_criteria_evaluated(monkeypatch, tmp_path, capsys):
    skill = _verdict_repo(tmp_path, front="")
    rc, path = _write_verdict(monkeypatch, tmp_path, skill=skill)
    assert rc == 3 and "評価した criteria が無い" in capsys.readouterr().err and not path.exists()
    rc, path = _write_verdict(monkeypatch, tmp_path, skill=skill, judgments=_judgments(tmp_path, criteria_evaluated=["C1"]))
    assert rc == 0 and json.loads(path.read_text(encoding="utf-8"))["feedback_loop"]["criteria_evaluated"] == ["C1"]


def test_a_failed_judgment_makes_the_verdict_fail(monkeypatch, tmp_path, capsys):
    judgments = _judgments(tmp_path, judgments={
        "BD-004": {"verdict": "FAIL", "reason": "trigger の 2 つ目に対応する手順が無い"},
        "XX-999": {"verdict": "PASS", "reason": "ok"},
    })
    rc, path = _write_verdict(monkeypatch, tmp_path, judgments=judgments)
    assert rc == 0
    verdict = json.loads(path.read_text(encoding="utf-8"))
    assert verdict["verdict"] == "FAIL"
    assert verdict["feedback_loop"]["negative_feedback"] == ["[judgment] BD-004: trigger の 2 つ目に対応する手順が無い"]
    assert verdict["feedback_loop"]["next_action"] == "improve"
    assert json.loads(capsys.readouterr().out)["rubric_verdict"]["verdict"] == "FAIL"


def test_a_machine_high_finding_fails_the_verdict_whatever_the_judgments_say(monkeypatch, tmp_path):
    skill = _verdict_repo(tmp_path, name="run-do-thing")
    rules = [_rule("NM-002", "high", "naming"), *JUDGED_RULES[1:]]
    md = skill[0] / "SKILL.md"
    md.write_text(md.read_text(encoding="utf-8").replace("name: run-do-thing", "name: do-thing"), encoding="utf-8")
    rc, path = _write_verdict(monkeypatch, tmp_path, rules=rules, skill=skill)
    assert rc == 0
    verdict = json.loads(path.read_text(encoding="utf-8"))
    assert verdict["verdict"] == "FAIL"
    assert verdict["feedback_loop"]["negative_feedback"][0].startswith("[high] NM-002: ")


def test_a_low_finding_is_listed_but_does_not_fail_the_verdict(monkeypatch, tmp_path):
    skill = _verdict_repo(tmp_path)
    md = skill[0] / "SKILL.md"
    md.write_text(md.read_text(encoding="utf-8").replace("name: run-do-thing", "name: Run-Do-Thing"), encoding="utf-8")
    rc, path = _write_verdict(monkeypatch, tmp_path, skill=skill)
    assert rc == 0
    verdict = json.loads(path.read_text(encoding="utf-8"))
    assert verdict["verdict"] == "PASS"
    (finding,) = verdict["feedback_loop"]["negative_feedback"]
    assert finding.startswith("[low] FM-001: ") and finding.endswith("(frontmatter.name)")
    assert verdict["findings_summary"]["smell"] == 1


def test_a_repo_without_the_lint_is_an_input_error(monkeypatch, tmp_path, capsys):
    d, path = _verdict_repo(tmp_path)
    (tmp_path / "scripts" / "lint-content-review.py").unlink()
    rc, path = _write_verdict(monkeypatch, tmp_path, skill=(d, path))
    assert rc == 2 and "lint-content-review.py" in capsys.readouterr().err
    assert not path.exists()


def test_unreadable_judgments_are_an_input_error(monkeypatch, tmp_path, capsys):
    broken = tmp_path / "judgments.json"
    broken.write_text("{not json", encoding="utf-8")
    rc, path = _write_verdict(monkeypatch, tmp_path, judgments=broken)
    assert rc == 2 and "--judgments" in capsys.readouterr().err
    assert not path.exists()


@pytest.mark.parametrize("extra", [
    ["--write-rubric-verdict", "x/rubric-verdict.json"],
    ["--judgments", "j.json"],
    ["--write-rubric-verdict", "x/elegance-verdict.json", "--judgments", "j.json"],
])
def test_write_rubric_verdict_argument_errors_exit_2(tmp_path, extra):
    d, _ = _write_skill_dir(tmp_path)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--rubric", str(tmp_path / "r.json"), "--target", str(d), *extra],
        capture_output=True, text=True,
    )
    assert proc.returncode == 2
    assert not (tmp_path / "x").exists()


# ---------- 出力 schema との一致 ------------------------------------------------
# 機械採点の実出力とスキーマを照合する。

OUTPUT_SCHEMA = SCRIPT.parent.parent / "schemas" / "evaluator-output.schema.json"


def _schema_errors(out):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(OUTPUT_SCHEMA.read_text(encoding="utf-8"))
    validator = jsonschema.Draft7Validator(schema)
    return [f"{list(e.path)}: {e.message}" for e in validator.iter_errors(out)]


@pytest.mark.parametrize("rules,blocked", [
    # 減点・high finding (required_fixes) ・pending_human (LLM judge)
    ([_rule("NM-001", "high", "naming"), {"id": "BD-004", "severity": "high", "area": "body", "check": ""}], {}),
    # 対象種別が違う rule (not_applicable) と判定実装の無い high rule (unscored + blocking_reason)
    ([{"id": "AG-002", "severity": "high", "area": "agent", "check": "", "applies_to_kinds": ["agent"]},
      {"id": "ZZ-999", "severity": "high", "area": "future", "check": ""}], {}),
    # rubric の文面待ち (blocked_on を持つ pending_human)
    ([{"id": "ZZ-100", "severity": "low", "area": "future", "check": ""}], {"ZZ-100": "rubric 文面待ち"}),
])
def test_main_output_matches_the_output_schema(monkeypatch, tmp_path, capsys, rules, blocked):
    rp = tmp_path / "rubric.json"
    rp.write_text(json.dumps(_rubric(rules)), encoding="utf-8")
    d = tmp_path / "wrong-dir"
    d.mkdir()
    (d / "SKILL.md").write_text(
        "---\nname: run-do-thing\ndescription: Score things. Use when A, or B.\n---"
        "\n## Purpose & Output Contract\nx\n## Gotchas\ny\n",
        encoding="utf-8",
    )
    _stub_compose(monkeypatch, _rubric(rules))
    monkeypatch.setattr(RFS, "BLOCKED_ON_RUBRIC", blocked)
    _run_main(monkeypatch, ["--rubric", str(rp), "--target", str(d)])
    out = json.loads(capsys.readouterr().out)
    assert _schema_errors(out) == []


def test_real_skill_output_matches_the_output_schema():
    """実 rubric と実 skill で回した出力も schema を満たす (stub を挟まない経路)。"""
    skills = ROOT / "plugins/harness-creator/skills"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--rubric-refs",
         str(skills / "ref-skill-design-rubric/references/rubric.json"),
         str(skills / "run-build-skill/references/rubric.json"),
         "--target", str(skills / "run-build-skill")],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert _schema_errors(out) == []
