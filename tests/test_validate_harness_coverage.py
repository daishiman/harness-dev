"""validate-harness-coverage.py の unit テスト (このスクリプト自体を >=80% 行カバレッジで dogfood)。"""
import importlib.util
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "validate_harness_coverage", ROOT / "scripts" / "validate-harness-coverage.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def _setup(tmp_path, *, code_pct=None, llm_avg=None, skill_pass=True):
    m = _load()
    m.PLUGINS_DIR = tmp_path / "plugins"
    m.DOC_DIR = tmp_path / "doc"
    m.EVAL_LOG = tmp_path / "eval-log"
    m.EVAL_LOG.mkdir(parents=True, exist_ok=True)
    # 1 skill 構築
    sd = m.PLUGINS_DIR / "p" / "skills" / "run-x"
    sd.mkdir(parents=True, exist_ok=True)
    (sd / "SKILL.md").write_text("---\nname: run-x\nkind: run\n---\n", encoding="utf-8")
    (m.PLUGINS_DIR / "p" / "agents").mkdir(parents=True, exist_ok=True)
    (m.PLUGINS_DIR / "p" / "agents" / "a.md").write_text("agent", encoding="utf-8")
    (m.DOC_DIR).mkdir(parents=True, exist_ok=True)
    (m.DOC_DIR / "x.md").write_text("doc", encoding="utf-8")
    if code_pct is not None:
        (m.EVAL_LOG / "code-coverage.json").write_text(
            json.dumps({"totals": {"percent_covered": code_pct}}), encoding="utf-8"
        )
    if llm_avg is not None:
        (m.EVAL_LOG / "llm-coverage.json").write_text(
            json.dumps({"average_coverage_pct": llm_avg}), encoding="utf-8"
        )
    cr = m.EVAL_LOG / "p" / "run-x" / "content-review"
    cr.mkdir(parents=True, exist_ok=True)
    v = "PASS" if skill_pass else "FAIL"
    for kind in ("elegance", "rubric"):
        md_sha = hashlib.sha256((sd / "SKILL.md").read_bytes()).hexdigest()
        lint = _content_lint(m)
        (cr / f"{kind}-verdict.json").write_text(json.dumps({
            "target": {"plugin": "p", "skill": "run-x", "skill_md_sha256": md_sha,
                       "skill_dir_digest": lint._skill_dir_digest("p", "run-x")},
            "review_kind": kind, "verdict": v, "reviewer": "fixture-reviewer",
            "reviewed_at": "2026-12-01T00:00:00Z", "iterations": 1,
            "feedback_loop": {"criteria_evaluated": ["C1"], "iteration_limit": 3,
                              "iteration": 1, "loop_scope": "both", "positive_feedback": [],
                              "negative_feedback": [], "next_action": "none", "hook_trigger": "fixture"},
        }), encoding="utf-8")
    return m


def _content_lint(m):
    spec = importlib.util.spec_from_file_location("content_review_fixture", ROOT / "scripts/lint-content-review.py")
    lint = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lint)
    lint.PLUGINS_DIR = m.PLUGINS_DIR
    return lint


def test_stale_or_unbound_content_review_does_not_cover_current_skill(tmp_path):
    m = _setup(tmp_path)
    base = m.EVAL_LOG / "p/run-x/content-review"
    rubric = base / "rubric-verdict.json"
    md = m.PLUGINS_DIR / "p/skills/run-x/SKILL.md"
    old = rubric.read_text()
    rubric.write_text(json.dumps({"verdict": "PASS"}))
    assert m.measure_skills(80.0)["llm_eval"]["coverage_pct"] == 0
    rubric.write_text(old)
    assert m.measure_skills(80.0)["llm_eval"]["coverage_pct"] == 100
    (md.parent / "prompts").mkdir()
    (md.parent / "prompts" / "R1.md").write_text("新しい実行手順")
    assert m.measure_skills(80.0)["llm_eval"]["coverage_pct"] == 0


def test_ref_review_requires_its_own_target_and_passing_score(tmp_path):
    m = _setup(tmp_path)
    m.COV_DIR = m.EVAL_LOG / "coverage"
    md = m.PLUGINS_DIR / "p/skills/run-x/SKILL.md"
    md.write_text("---\nkind: ref\n---\n")
    ref = m.COV_DIR / "skills/p__run-x.json"
    ref.parent.mkdir(parents=True)
    record = {"artifact": "plugins/p/skills/other/SKILL.md", "type": "skills", "kind": "ref",
              "reviewed_by": "fixture", "checked": ["source-traceability"],
              "llm_eval": {"verdict": "PASS", "score": 95}}
    ref.write_text(json.dumps(record))
    assert m.measure_skills(80.0)["llm_eval"]["coverage_pct"] == 0
    record["artifact"] = "plugins/p/skills/run-x/SKILL.md"
    for score, scale, covered in ((1, None, 0), (1, 1, 100), (1, 100, 0), (95, None, 100),
                                  (95, "0-100", 100), (0.90, "ratio", 100)):
        record["llm_eval"] = {"verdict": "PASS", "score": score}
        if scale is not None:
            record["llm_eval"]["score_scale"] = scale
        ref.write_text(json.dumps(record))
        assert m.measure_skills(80.0)["llm_eval"]["coverage_pct"] == covered


def test_skill_review_score_uses_the_declared_scale_or_defaults_to_points(tmp_path):
    m = _setup(tmp_path)
    path = m.EVAL_LOG / "p/run-x/content-review/rubric-verdict.json"
    verdict = json.loads(path.read_text())
    for score, scale, covered in ((0.95, 1, 100), (0.50, 1, 0), (85, None, 100),
                                  (1, None, 0), (1, 100, 0), (1, 1, 100), (95, True, 0),
                                  (95, 1, 0), (0.95, None, 0), (95, "percent", 100),
                                  (0.95, "ratio", 100), (0.50, "ratio", 0)):
        record = {**verdict, "score": score}
        if scale is not None:
            record["score_scale"] = scale
        path.write_text(json.dumps(record))
        assert m.measure_skills(80.0)["llm_eval"]["coverage_pct"] == covered


def test_artifact_review_scores_use_the_same_scale_as_skill_reviews():
    rule = _load()._llm_eval_ok
    for score, scale, accepted in (
        (95, "0-100", True), (95, "percent", True), (0.95, "ratio", True),
        (0.50, "ratio", False), (0.95, 100, False), (105, "percent", False),
        (95, None, False), (95, 100.0, False), (True, 1, False),
    ):
        assert rule({"llm_eval": {"verdict": "PASS", "score": score, "score_scale": scale}}, 80) is accepted
    assert not rule({"llm_eval": {"verdict": "PASS"}}, 80)
    assert not rule({"llm_eval": {"verdict": "PASS", "score": 0.95}}, 80)


def test_script_files_skips_test_fixtures(tmp_path):
    """受入 fixture の中の scripts は harness の実体でなくテストの入力データ。

    fixture が実体の写しを持つ設計だと、1 本のスクリプトが fixture の数だけ
    分母へ重複計上され、レビュー済み率を実態より低く見せる。
    """
    m = _load()
    m.ROOT = tmp_path
    m.PLUGINS_DIR = tmp_path / "plugins"
    real = m.PLUGINS_DIR / "p" / "scripts"
    real.mkdir(parents=True)
    (real / "render.py").write_text("x", encoding="utf-8")
    fixture = m.PLUGINS_DIR / "p" / "tests" / "run-x" / "fixtures" / "accept" / "scripts"
    fixture.mkdir(parents=True)
    (fixture / "render.py").write_text("x", encoding="utf-8")
    found = [str(f.relative_to(tmp_path)) for f in m._script_files()]
    assert found == ["plugins/p/scripts/render.py"]


def _vendored_script_fixture(tmp_path, monkeypatch, copy_bytes):
    """正本 scripts/c.py と、lint-vendored-ssot の表に載る写し plugins/p/scripts/c.py を置く。

    記録は正本にだけ付ける (写しの評価は正本の記録が代わりに持つ)。
    """
    m = _load()
    m.ROOT = tmp_path
    m.PLUGINS_DIR = tmp_path / "plugins"
    m.EVAL_LOG = tmp_path / "eval-log"
    m.COV_DIR = m.EVAL_LOG / "coverage"
    canonical = tmp_path / "scripts" / "c.py"
    copy = m.PLUGINS_DIR / "p" / "scripts" / "c.py"
    for path, data in ((canonical, b"x = 1\n"), (copy, copy_bytes)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    record = m.COV_DIR / "scripts" / f"{m._slug('scripts/c.py')}.json"
    record.parent.mkdir(parents=True)
    record.write_text(json.dumps({
        "artifact": "scripts/c.py", "llm_eval": {"verdict": "PASS", "score": 90},
    }), encoding="utf-8")
    monkeypatch.setattr(m, "_vendored_pairs", lambda: [(canonical, copy)])
    return m


def test_byte_identical_vendored_copy_is_counted_once_at_its_canonical(tmp_path, monkeypatch):
    m = _vendored_script_fixture(tmp_path, monkeypatch, b"x = 1\n")
    scripts = m.measure_scripts(80.0)
    assert (scripts["count"], scripts["physical_count"], scripts["vendored_copies"]) == (1, 2, 1)
    assert scripts["llm_eval"]["coverage_pct"] == 100.0


def test_drifted_vendored_copy_stays_in_denominator(tmp_path, monkeypatch):
    """表に載っていても、正本と一致していない写しは黙って外さず別の実装として数える。"""
    m = _vendored_script_fixture(tmp_path, monkeypatch, b"x = 2\n")
    scripts = m.measure_scripts(80.0)
    assert (scripts["count"], scripts["physical_count"], scripts["vendored_copies"]) == (2, 2, 0)
    assert scripts["llm_eval"]["coverage_pct"] == 50.0


def test_pct_helper():
    m = _load()
    assert m._pct(2, 4) == 50.0
    assert m._pct(0, 0) == 0.0


def test_report_fail_when_uninstrumented(tmp_path):
    m = _setup(tmp_path, code_pct=95.0, llm_avg=95.0, skill_pass=True)
    rep = m.build_report(80.0)
    # agents/commands/hooks/docs が未計測 → spec_met False
    assert rep["spec_met"] is False
    assert rep["axes_total"] == 12
    assert rep["axes_instrumented"] >= 3
    scripts = next(s for s in rep["sections"] if s["type"] == "scripts")
    assert scripts["mechanical"]["coverage_pct"] == 95.0
    assert scripts["mechanical"]["met"] is True
    skills = next(s for s in rep["sections"] if s["type"] == "skills")
    assert skills["llm_eval"]["coverage_pct"] == 100.0  # 1/1 PASS
    assert skills["llm_eval"]["met"] is True


def test_skill_failing_verdict_not_counted(tmp_path):
    m = _setup(tmp_path, code_pct=50.0, llm_avg=50.0, skill_pass=False)
    rep = m.build_report(80.0)
    skills = next(s for s in rep["sections"] if s["type"] == "skills")
    assert skills["llm_eval"]["coverage_pct"] == 0.0


def test_owned_vendored_skill_is_counted_once_at_its_owner(tmp_path):
    """Byte-identical 配布コピーは別の論理 skill として重複評価しない。"""
    m = _setup(tmp_path, code_pct=95.0, llm_avg=95.0, skill_pass=True)
    owner = m.PLUGINS_DIR / "p" / "skills" / "run-x"
    consumer = m.PLUGINS_DIR / "consumer"
    vendored = consumer / "skills" / "run-x"
    vendored.mkdir(parents=True)
    (vendored / "SKILL.md").write_bytes((owner / "SKILL.md").read_bytes())
    refs = consumer / "references"
    refs.mkdir()
    (refs / "package-contract.json").write_text(json.dumps({
        "runtime_dependencies": [{
            "capability": "run-x",
            "owner": "p",
            "classification": "owned-vendored",
            "local_path": "skills/run-x",
            "owner_route": "skills/run-x",
        }]
    }), encoding="utf-8")

    skills = m.measure_skills(80.0)

    assert skills["count"] == 1
    assert skills["physical_count"] == 2
    assert skills["owned_vendored_copies"] == 1
    assert skills["llm_eval"]["coverage_pct"] == 100.0


def test_owned_vendored_skill_with_divergent_bytes_remains_in_denominator(tmp_path):
    """Contract だけでなく owner との byte 一致がなければ fail-closed で別物として数える。"""
    m = _setup(tmp_path, code_pct=95.0, llm_avg=95.0, skill_pass=True)
    consumer = m.PLUGINS_DIR / "consumer"
    vendored = consumer / "skills" / "run-x"
    vendored.mkdir(parents=True)
    (vendored / "SKILL.md").write_text(
        "---\nname: run-x\nkind: run\n---\n# divergent\n", encoding="utf-8"
    )
    refs = consumer / "references"
    refs.mkdir()
    (refs / "package-contract.json").write_text(json.dumps({
        "runtime_dependencies": [{
            "capability": "run-x",
            "owner": "p",
            "classification": "owned-vendored",
            "local_path": "skills/run-x",
            "owner_route": "skills/run-x",
        }]
    }), encoding="utf-8")

    skills = m.measure_skills(80.0)

    assert skills["count"] == 2
    assert skills["physical_count"] == 2
    assert skills["owned_vendored_copies"] == 0
    assert skills["llm_eval"]["coverage_pct"] == 50.0


def test_missing_coverage_json_marks_uninstrumented(tmp_path):
    m = _setup(tmp_path, code_pct=None, llm_avg=None, skill_pass=True)
    rep = m.build_report(80.0)
    scripts = next(s for s in rep["sections"] if s["type"] == "scripts")
    assert scripts["mechanical"]["instrumented"] is False
    assert scripts["mechanical"]["coverage_pct"] is None


def test_main_writes_json_and_returns_zero(tmp_path, monkeypatch, capsys):
    m = _setup(tmp_path, code_pct=10.0, llm_avg=10.0, skill_pass=True)
    out = tmp_path / "harness.json"
    monkeypatch.setattr("sys.argv", ["x", "--json", str(out)])
    assert m.main() == 0
    printed = capsys.readouterr().out
    assert "FAIL (ハーネス仕様 未達)" in printed
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["spec_met"] is False


def test_main_gate_returns_one_when_unmet(tmp_path, monkeypatch):
    m = _setup(tmp_path, code_pct=10.0, llm_avg=10.0, skill_pass=True)
    monkeypatch.setattr("sys.argv", ["x", "--gate", "--json", str(tmp_path / "h.json")])
    assert m.main() == 1


# --- ratchet-floor (回帰ガード) ---------------------------------------------
# 純関数 (build_floor_from_report / compare_to_floor / merge_floor_up) を
# fixture 無しの軽量 report dict で叩く。main() の 3 経路は _setup の実 fixture で。

def _rep(scripts_llm=62.7, scripts_mech=85.6):
    return {"threshold": 80.0, "sections": [
        {"type": "scripts", "mechanical": {"coverage_pct": scripts_mech},
         "llm_eval": {"coverage_pct": scripts_llm}},
        {"type": "agents", "mechanical": {"coverage_pct": 68.0},
         "llm_eval": {"coverage_pct": 56.0}},
    ]}


def test_build_floor_extracts_each_axis():
    m = _load()
    floor = m.build_floor_from_report(_rep())
    assert floor["floors"]["scripts"]["llm_eval"] == 62.7
    assert floor["floors"]["agents"]["mechanical"] == 68.0
    assert floor["threshold"] == 80.0


def test_compare_to_floor_same_value_no_violation():
    m = _load()
    rep = _rep()
    assert m.compare_to_floor(rep, m.build_floor_from_report(rep)) == []


def test_compare_to_floor_detects_regression_beyond_tolerance():
    m = _load()
    floor = m.build_floor_from_report(_rep(scripts_llm=62.7))
    v = m.compare_to_floor(_rep(scripts_llm=62.0), floor)  # 0.7pt 低下
    assert any("scripts/llm_eval" in x for x in v)


def test_compare_to_floor_tolerates_rounding_noise():
    m = _load()
    floor = m.build_floor_from_report(_rep(scripts_llm=62.7))
    assert m.compare_to_floor(_rep(scripts_llm=62.65), floor) == []  # 0.05pt は許容


def test_compare_to_floor_ignores_improvement():
    m = _load()
    floor = m.build_floor_from_report(_rep(scripts_llm=62.7))
    assert m.compare_to_floor(_rep(scripts_llm=90.0), floor) == []


def test_compare_to_floor_skips_missing_axis():
    m = _load()
    # floor に無い type / None coverage は skip (KeyError で落ちない)
    rep = {"sections": [{"type": "new", "mechanical": {"coverage_pct": 10.0},
                         "llm_eval": {"coverage_pct": None}}]}
    assert m.compare_to_floor(rep, {"floors": {}}) == []


def test_merge_floor_up_ratchets_up():
    m = _load()
    floor = m.build_floor_from_report(_rep(scripts_llm=62.7))
    up, warns = m.merge_floor_up(floor, _rep(scripts_llm=90.0))
    assert up["floors"]["scripts"]["llm_eval"] == 90.0
    assert warns == []


def test_merge_floor_up_holds_on_regression():
    m = _load()
    floor = m.build_floor_from_report(_rep(scripts_llm=62.7))
    held, warns = m.merge_floor_up(floor, _rep(scripts_llm=50.0))
    assert held["floors"]["scripts"]["llm_eval"] == 62.7  # 回帰は焼かない
    assert any("scripts/llm_eval" in w for w in warns)


def test_main_self_test_returns_zero(monkeypatch):
    m = _load()
    monkeypatch.setattr("sys.argv", ["x", "--self-test"])
    assert m.main() == 0


def test_main_update_floor_then_ratchet_ok(tmp_path, monkeypatch):
    m = _setup(tmp_path, code_pct=95.0, llm_avg=95.0, skill_pass=True)
    floor = tmp_path / "floor.json"
    hj = str(tmp_path / "h.json")
    monkeypatch.setattr("sys.argv", ["x", "--update-floor", "--json", hj, "--floor", str(floor)])
    assert m.main() == 0
    assert floor.is_file()
    # 同じ現値で ratchet → 回帰なし exit0
    monkeypatch.setattr("sys.argv", ["x", "--ratchet", "--json", hj, "--floor", str(floor)])
    assert m.main() == 0


def test_main_ratchet_without_floor_returns_two(tmp_path, monkeypatch):
    m = _setup(tmp_path, code_pct=95.0, llm_avg=95.0, skill_pass=True)
    monkeypatch.setattr("sys.argv", ["x", "--ratchet", "--json", str(tmp_path / "h.json"),
                                     "--floor", str(tmp_path / "absent.json")])
    assert m.main() == 2  # floor 不在は初期化を促す usage error


def test_main_ratchet_detects_regression(tmp_path, monkeypatch):
    m = _setup(tmp_path, code_pct=95.0, llm_avg=95.0, skill_pass=True)
    floor = tmp_path / "floor.json"
    # 高い floor を人工的に置く (scripts mechanical を 99% に固定) → 現値 95% が回帰
    floor.write_text(json.dumps({"threshold": 80.0, "floors": {
        "scripts": {"mechanical": 99.0, "llm_eval": 0.0}}}), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["x", "--ratchet", "--json", str(tmp_path / "h.json"),
                                     "--floor", str(floor)])
    assert m.main() == 1


def test_local_ci_aggregator_runs_same_blocking_ratchet_as_github() -> None:
    """push 後に初めて remote blocking gate 失敗を知る経路を再発させない。

    run-ci-checks.sh は段を手で写さず、workflow から書き出した段を実行する
    (scripts/extract-ci-workflow-steps.py)。ratchet と、全プラグインの skills を
    巡回する DOC20 Step 7 が書き出しに blocking で含まれることを確かめる。
    """
    import importlib.util
    import sys

    local_ci = (ROOT / "scripts" / "run-ci-checks.sh").read_text(encoding="utf-8")
    assert "python3 scripts/extract-ci-workflow-steps.py --out-dir" in local_ci

    spec = importlib.util.spec_from_file_location(
        "_extract_ci_workflow_steps", ROOT / "scripts" / "extract-ci-workflow-steps.py"
    )
    extractor = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = extractor  # dataclass が自 module を sys.modules から引くため
    spec.loader.exec_module(extractor)
    steps, _ = extractor.build_steps(ROOT / ".github" / "workflows")
    hard_bodies = [s.body for s in steps if s.mode == "hard"]

    assert any("make harness-ratchet" in body for body in hard_bodies)
    assert any(
        "for skills_dir in plugins/*/skills; do" in body
        and 'lint-skill-dep-step7.py --skills-dir "$skills_dir"' in body
        for body in hard_bodies
    )
