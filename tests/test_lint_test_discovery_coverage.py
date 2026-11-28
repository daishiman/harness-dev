"""discover_repo_tests.py / lint-test-discovery-coverage.py の回帰テスト。

elegant-review finding (2026-06-30, 3 analyst 収束 LS-F1 / SS-02 / SS-05):
  「repo 全域の全 test が CI で 1 回以上実行される」機械保証が不在で、tests/・plugins/
  以外 (scripts/・doc/・repo-root 直下) に置いた test が無言で未実行になりうる。
  その再発防止器 (orphan を fail-closed 検出する lint) 自体が腐らないよう、探索 /
  到達判定 / orphan 検出 / CI 実行証跡 / allowlist の分岐を pytest で機械保証する。
  CI の `python3 -m pytest tests/ -q` (harness-creator-kit-ci.yml 機構A) が本ファイルを自動収集する。

検証する不変条件:
  - discover_test_files: test_*.py / *_test.py を収集し除外 dir (.git/vendor 等) を剪定
  - is_ci_reachable / orphan_test_files: path の成分の並びが到達 root のどれでも始まらない = orphan
    (1 成分の root は先頭成分の一致と同じ結論。services/plugin-mcp/test/runtime は成分の境界で切る)
  - group_plugin_tests: 機構B の per-plugin グルーピング (tests/ 配下/colocate 双方)
  - lint check_orphans: orphan で fail / clean で ok / allowlist 空理由・stale で fail
  - lint check_ci_runs_roots: 実行証跡欠落で fail / 揃えば ok / CI yml 不在で skip
  - 実 repo 統合: ALLOWLIST 以外の orphan=0 で lint exit 0
"""
import importlib.util
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts" / "discover_repo_tests.py"
LINT = ROOT / "scripts" / "lint-test-discovery-coverage.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DRT = _load("discover_repo_tests", MODULE)
LINTMOD = _load("lint_test_discovery_coverage", LINT)


def make_repo(tmp_path: Path, files: list[str], ci_yml: str | None = None) -> Path:
    """files (repo-relative posix) を空 test として配置した最小 repo を作る。"""
    root = tmp_path / "repo"
    for rel in files:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("def test_x():\n    assert True\n", encoding="utf-8")
    if ci_yml is not None:
        wf = root / ".github" / "workflows" / "harness-creator-kit-ci.yml"
        wf.parent.mkdir(parents=True, exist_ok=True)
        wf.write_text(ci_yml, encoding="utf-8")
    return root


# harness-creator-kit-ci.yml の到達 root 実行証跡 (機構A + 機構B + 機構C) を満たす最小 yml。
GOOD_CI = """jobs:
  verify:
    steps:
      - run: python3 -m pytest tests/ plugins/skill-governance-lint/tests/ -q
      - run: python3 scripts/validate-plugin-test-roots.py --workers 4
  mcp-route-catalog:
    steps:
      - run: python3 -I -m pytest services/plugin-mcp/test/runtime -p no:cacheprovider -q
"""

RUNTIME_ROOT = "services/plugin-mcp/test/runtime"


class TestDiscovery:
    def test_finds_test_files_both_patterns(self, tmp_path):
        root = make_repo(
            tmp_path,
            ["tests/test_a.py", "plugins/foo/tests/b_test.py", "tests/helpers.py"],
        )
        found = {str(p) for p in DRT.discover_test_files(root)}
        assert "tests/test_a.py" in found  # test_*.py
        assert "plugins/foo/tests/b_test.py" in found  # *_test.py
        assert "tests/helpers.py" not in found  # どちらのパターンにも非一致

    def test_prunes_excluded_dirs(self, tmp_path):
        root = make_repo(
            tmp_path,
            [
                "tests/test_keep.py",
                "plugins/foo/vendor/test_skip.py",
                "node_modules/pkg/test_skip2.py",
                "plugins/foo/__pycache__/test_skip3.py",
            ],
        )
        found = {str(p) for p in DRT.discover_test_files(root)}
        assert found == {"tests/test_keep.py"}

    def test_is_ci_reachable(self):
        assert DRT.is_ci_reachable(PurePosixPath("tests/test_a.py"))
        assert DRT.is_ci_reachable(PurePosixPath("plugins/foo/tests/test_b.py"))
        assert not DRT.is_ci_reachable(PurePosixPath("scripts/test_c.py"))
        assert not DRT.is_ci_reachable(PurePosixPath("test_root_level.py"))
        assert not DRT.is_ci_reachable(PurePosixPath("testsX/test_d.py"))
        assert not DRT.is_ci_reachable(PurePosixPath("a/tests/test_e.py"))

    # 1 成分の root の結論と、機構C の root の境界を確かめる path。
    SAMPLE_PATHS = [
        "tests/test_a.py",
        "tests/sub/test_b.py",
        "plugins/foo/tests/test_c.py",
        "testsX/test_d.py",
        "tests-old/test_e.py",
        "plugin/test_f.py",
        "scripts/test_g.py",
        "test_root_level.py",
        "doc/tests/test_h.py",
        "a/plugins/test_i.py",
        "",
        f"{RUNTIME_ROOT}/test_runtime.py",
        f"{RUNTIME_ROOT}/sub/test_j.py",
        f"{RUNTIME_ROOT}X/test_k.py",
        f"{RUNTIME_ROOT}-old/test_l.py",
        "services/plugin-mcp/test/test_m.py",
        "services/plugin-mcp/test/other/test_n.py",
        "services/plugin-mcp/test_runtime.py",
        "services/test_o.py",
        f"x/{RUNTIME_ROOT}/test_p.py",
    ]

    @staticmethod
    def _first_component_rule(rel: PurePosixPath, roots=("tests", "plugins")) -> bool:
        # 広げる前の is_ci_reachable (先頭成分が集合に属する)。
        return bool(rel.parts) and rel.parts[0] in roots

    def _samples(self) -> list[PurePosixPath]:
        # 手で選んだ境界の path と、実 repo の全 test file。
        return [PurePosixPath(p) for p in self.SAMPLE_PATHS] + DRT.discover_test_files(ROOT)

    def test_single_component_roots_keep_their_verdict(self, monkeypatch):
        # 1 成分の値だけなら、広げた判定は広げる前の判定 (先頭成分の一致) と全く同じ結論になる。
        samples = self._samples()
        with monkeypatch.context() as m:
            m.setattr(DRT, "CI_REACHABLE_TOP_LEVEL", ("tests", "plugins"))
            differ = [str(p) for p in samples if DRT.is_ci_reachable(p) != self._first_component_rule(p)]
        assert differ == []
        # 実の値でも、結論が変わるのは機構C の root の下の path だけ。
        runtime = PurePosixPath(RUNTIME_ROOT).parts
        changed = {p for p in samples if DRT.is_ci_reachable(p) != self._first_component_rule(p)}
        assert changed == {p for p in samples if p.parts[: len(runtime)] == runtime}
        assert PurePosixPath(f"{RUNTIME_ROOT}/test_runtime.py") in changed

    def test_runtime_root_matches_at_component_boundary(self):
        reachable = [f"{RUNTIME_ROOT}/test_runtime.py", f"{RUNTIME_ROOT}/sub/test_j.py"]
        # 文字列の前方一致なら通ってしまう dir (runtimeX・runtime-old) と、services/ の下のほかの場所。
        not_reachable = [
            f"{RUNTIME_ROOT}X/test_k.py",
            f"{RUNTIME_ROOT}-old/test_l.py",
            "services/plugin-mcp/test/test_m.py",
            "services/plugin-mcp/test/other/test_n.py",
            "services/plugin-mcp/test_runtime.py",
            "services/test_o.py",
            f"x/{RUNTIME_ROOT}/test_p.py",
        ]
        assert [p for p in reachable if not DRT.is_ci_reachable(PurePosixPath(p))] == []
        assert [p for p in not_reachable if DRT.is_ci_reachable(PurePosixPath(p))] == []

    def test_orphan_detection_under_services(self, tmp_path):
        root = make_repo(
            tmp_path,
            [
                f"{RUNTIME_ROOT}/test_runtime.py",
                f"{RUNTIME_ROOT}X/test_a.py",
                f"{RUNTIME_ROOT}-old/test_b.py",
                "services/other/test_c.py",
            ],
        )
        orphans = {str(p) for p in DRT.orphan_test_files(root)}
        assert orphans == {
            f"{RUNTIME_ROOT}X/test_a.py",
            f"{RUNTIME_ROOT}-old/test_b.py",
            "services/other/test_c.py",
        }

    def test_reachable_roots_are_plain_relative_dirs(self):
        # 値は成分の並びで比べるので、"./x"・"x/"・"/x"・"x/../y"・"" のような書き方を置かない。
        bad = [
            r
            for r in DRT.CI_REACHABLE_TOP_LEVEL
            if not PurePosixPath(r).parts
            or PurePosixPath(r).as_posix() != r
            or PurePosixPath(r).is_absolute()
            or ".." in PurePosixPath(r).parts
        ]
        assert bad == []
        assert RUNTIME_ROOT in DRT.CI_REACHABLE_TOP_LEVEL

    def test_empty_root_matches_nothing(self, monkeypatch):
        # 成分の無い値は、すべての path の前方に一致してしまう。判定は数えない側に倒す。
        monkeypatch.setattr(DRT, "CI_REACHABLE_TOP_LEVEL", ("", "."))
        assert not DRT.is_ci_reachable(PurePosixPath("scripts/test_a.py"))
        assert not DRT.is_ci_reachable(PurePosixPath(""))

    def test_orphan_detection(self, tmp_path):
        root = make_repo(
            tmp_path,
            [
                "tests/test_ok.py",
                "plugins/foo/tests/test_ok2.py",
                "scripts/test_orphan.py",
                "doc/some_test.py",
            ],
        )
        orphans = {str(p) for p in DRT.orphan_test_files(root)}
        assert orphans == {"scripts/test_orphan.py", "doc/some_test.py"}

    def test_group_plugin_tests_tests_dir_and_colocated(self, tmp_path):
        root = make_repo(
            tmp_path,
            [
                "plugins/foo/skills/run-x/tests/test_a.py",
                "plugins/foo/scripts/test_colocated.py",
                "tests/test_ignored_by_grouping.py",
            ],
        )
        groups = DRT.group_plugin_tests(root)
        # tests/ 配下は tests/ の親が test_root
        assert groups["plugins/foo/skills/run-x"] == ["tests/test_a.py"]
        # colocate (tests/ 無し) は自身の親が test_root
        assert groups["plugins/foo/scripts"] == ["test_colocated.py"]
        # tests/ (repo-root) は機構B (plugins walk) の対象外
        assert all(not k.startswith("tests") for k in groups)

    def test_cli_modes(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py", "scripts/test_orphan.py"])
        assert DRT.main(["--repo-root", str(root), "--list"]) == 0
        assert DRT.main(["--repo-root", str(root), "--orphans"]) == 0
        assert DRT.main(["--repo-root", str(root), "--ci-plan"]) == 0
        assert DRT.main(["--repo-root", str(root), "--json"]) == 0
        assert DRT.main(["--repo-root", str(root), "--bogus"]) == 2
        assert DRT.main(["--repo-root"]) == 2  # 引数欠落


class TestLintOrphans:
    def test_clean_repo_passes(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py", "plugins/foo/tests/test_b.py"])
        errors, report = LINTMOD.check_orphans(root, allowlist={})
        assert errors == []
        assert any("orphan 0" in line for line in report)

    def test_orphan_fails_with_fix_hint(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py", "scripts/test_orphan.py"])
        errors, _ = LINTMOD.check_orphans(root, allowlist={})
        assert len(errors) == 1
        assert "scripts/test_orphan.py" in errors[0]
        assert "tests/ または plugins/" in errors[0]

    def test_allowlist_suppresses_orphan(self, tmp_path):
        root = make_repo(tmp_path, ["scripts/test_orphan.py"])
        allow = {"scripts/test_orphan.py": "手動専用 fixture のため CI 非実行 (fixture)"}
        errors, _ = LINTMOD.check_orphans(root, allowlist=allow)
        assert errors == []

    def test_allowlist_requires_reason(self, tmp_path):
        root = make_repo(tmp_path, ["scripts/test_orphan.py"])
        errors, _ = LINTMOD.check_orphans(root, allowlist={"scripts/test_orphan.py": "  "})
        assert any("理由が無い" in e for e in errors)

    def test_stale_allowlist_entry_fails(self, tmp_path):
        # 到達集合内 (= orphan でない) パスを allowlist に残すと stale エラー
        root = make_repo(tmp_path, ["tests/test_a.py"])
        errors, _ = LINTMOD.check_orphans(root, allowlist={"tests/test_a.py": "不要な理由"})
        assert any("stale" in e for e in errors)


class TestHistoricalSnapshotEvidence:
    def test_repo_without_snapshot_uses_normal_discovery(self, tmp_path, monkeypatch):
        root = make_repo(tmp_path, ["tests/test_current.py", "plugins/foo/tests/test_current.py"], ci_yml=GOOD_CI)
        monkeypatch.setattr(LINTMOD, "ALLOWLIST", {})
        assert LINTMOD.historical_test_allowlist(root) == ({}, [])
        assert LINTMOD.main(["--repo-root", str(root)]) == 0

    def test_snapshot_without_manifest_is_rejected(self, tmp_path, monkeypatch):
        review = Path("eval-log/guide-doc-generator/run-handout-build/elegant-review/20261031-html-route-review")
        root = make_repo(tmp_path, [str(review / "before/tests/test_historical.py")], ci_yml=GOOD_CI)
        monkeypatch.setattr(LINTMOD, "ALLOWLIST", {})
        allowed, errors = LINTMOD.historical_test_allowlist(root)
        assert allowed == {}
        assert any("before-manifest.json" in error and "読めない" in error for error in errors)
        assert LINTMOD.main(["--repo-root", str(root)]) == 1

    @pytest.fixture
    def snapshot_repo(self, tmp_path, monkeypatch):
        review = Path("eval-log/guide-doc-generator/run-handout-build/elegant-review/20261031-html-route-review")
        manifest_ref = review / "before-manifest.json"
        root = make_repo(tmp_path, ["tests/test_current.py"])
        manifest = json.loads((ROOT / manifest_ref).read_text(encoding="utf-8"))
        (root / review).mkdir(parents=True)
        shutil.copyfile(ROOT / manifest_ref, root / manifest_ref)
        refs = []
        prefix = "plugins/guide-doc-generator/"
        for item in manifest:
            source = PurePosixPath(item["path"])
            if not str(source).startswith(prefix + "tests/") or not DRT._is_test_filename(source.name):
                continue
            ref = review / "before" / str(source).removeprefix(prefix)
            (root / ref).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / ref, root / ref)
            refs.append(ref)
        assert len(refs) == 188
        monkeypatch.setattr(LINTMOD, "ALLOWLIST", {})
        return root, review, refs

    def test_exact_188_snapshot_tests_are_non_executable_evidence(self, snapshot_repo):
        root, _review, refs = snapshot_repo
        errors, report = LINTMOD.check_orphans(root)
        assert errors == []
        assert any("allowlist 188" in line for line in report)
        assert len(DRT.discover_test_files(root)) == len(refs) + 1

    def test_unknown_test_under_same_snapshot_is_still_an_orphan(self, snapshot_repo):
        root, review, _refs = snapshot_repo
        unknown = review / "before/tests/test_not_in_manifest.py"
        (root / unknown).write_text("def test_unlisted(): pass\n", encoding="utf-8")
        errors, _report = LINTMOD.check_orphans(root)
        assert len(errors) == 1 and str(unknown) in errors[0]

    def test_modified_snapshot_test_is_not_allowlisted(self, snapshot_repo):
        root, _review, refs = snapshot_repo
        target = root / refs[0]
        target.write_bytes(target.read_bytes() + b"\n# changed historical bytes\n")
        errors, _report = LINTMOD.check_orphans(root)
        assert any(str(refs[0]) in error and "SHA" in error for error in errors)

    def test_extending_manifest_cannot_allow_an_unknown_test(self, snapshot_repo):
        root, review, _refs = snapshot_repo
        unknown = review / "before/tests/test_not_in_manifest.py"
        (root / unknown).write_text("def test_unlisted(): pass\n", encoding="utf-8")
        manifest_path = root / review / "before-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.append({"path": "plugins/guide-doc-generator/tests/test_not_in_manifest.py",
                         "sha256": hashlib.sha256((root / unknown).read_bytes()).hexdigest()})
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        errors, _report = LINTMOD.check_orphans(root)
        assert any("before-manifest.json" in error and "SHA" in error for error in errors)
        assert any(str(unknown) in error for error in errors)


class TestLintCiRunsRoots:
    def test_good_ci_passes(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml=GOOD_CI)
        errors, report = LINTMOD.check_ci_runs_roots(root)
        assert errors == []
        assert any("CI runs 'tests/'" in line for line in report)
        assert any("CI runs 'plugins/'" in line for line in report)
        assert any(f"CI runs '{RUNTIME_ROOT}/'" in line for line in report)

    def test_missing_mechanism_fails(self, tmp_path):
        # 機構B (plugins walk) を欠いた CI yml
        bad_ci = "jobs:\n  verify:\n    steps:\n      - run: python3 -m pytest tests/ -q\n"
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml=bad_ci)
        errors, _ = LINTMOD.check_ci_runs_roots(root)
        assert any("plugins/" in e for e in errors)

    def test_absent_ci_yml_skips(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py"])  # ci_yml 無し
        errors, report = LINTMOD.check_ci_runs_roots(root)
        assert errors == []
        assert any("skip" in line for line in report)

    # 証跡の文字列が YAML のコメント・step 名・shell のコメント・行末コメントにしか無い workflow。
    # どれも実行されないので、tests/ を実行する証跡にはならない。
    COMMENT_ONLY_CI = """jobs:
  verify:
    steps:
      # 機構A `pytest tests/` を回す step (いまは無い)
      - name: python3 -m pytest tests/ (disabled)
        run: |
          # python3 -m pytest tests/ -q
          echo skipped  # pytest tests/
      - run: python3 scripts/validate-plugin-test-roots.py --workers 4
      - run: python3 -I -m pytest services/plugin-mcp/test/runtime -q
"""

    def test_comment_only_evidence_is_not_counted(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml=self.COMMENT_ONLY_CI)
        errors, report = LINTMOD.check_ci_runs_roots(root)
        assert len(errors) == 1 and "'tests/'" in errors[0]
        assert any("CI runs 'plugins/'" in line for line in report)

    def test_comment_only_evidence_is_not_counted_without_yaml(self, tmp_path, monkeypatch):
        # PyYAML が無い環境の fallback でも、コメントを除いた本文で照合する。
        monkeypatch.setitem(sys.modules, "yaml", None)
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml=self.COMMENT_ONLY_CI)
        errors, report = LINTMOD.check_ci_runs_roots(root)
        assert len(errors) == 1 and "'tests/'" in errors[0]
        assert any("fallback" in line for line in report)
        good = make_repo(tmp_path / "good", ["tests/test_a.py"], ci_yml=GOOD_CI)
        assert LINTMOD.check_ci_runs_roots(good)[0] == []

    @pytest.mark.parametrize("removal", ["command-line", "whole-step"])
    def test_real_workflow_without_pytest_tests_step_fails(self, tmp_path, removal):
        # 実 workflow から tests/ を実行する step を消すと NG (後ろの YAML コメントの
        # `pytest tests/` で満たされてはいけない)。消さなければ OK のまま。
        lines = (ROOT / LINTMOD.CI_WORKFLOW_REL).read_text(encoding="utf-8").splitlines(keepends=True)
        command = next(i for i, line in enumerate(lines) if line.strip().startswith("python3 -m pytest tests/"))
        start = command
        if removal == "whole-step":
            start = max(i for i in range(command) if line_is_step_start(lines[i]))
        workflow = "".join(lines[:start] + lines[command + 1:])
        assert "pytest tests/" in workflow  # コメントには残っている
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml=workflow)
        errors, _ = LINTMOD.check_ci_runs_roots(root)
        assert len(errors) == 1 and "'tests/'" in errors[0]
        intact = make_repo(tmp_path / "intact", ["tests/test_a.py"], ci_yml="".join(lines))
        assert LINTMOD.check_ci_runs_roots(intact)[0] == []

    def test_real_workflow_runtime_evidence_is_the_mcp_route_catalog_step(self, tmp_path):
        # 機構C の証跡の文字列は、実 workflow の中で mcp-route-catalog job の step の run: にだけある。
        # その行を消すと機構C だけが NG になり (コメントなどほかの場所では満たされない)、消さなければ OK。
        import yaml

        (evidence,) = LINTMOD.CI_RUN_EVIDENCE[RUNTIME_ROOT]
        text = (ROOT / LINTMOD.CI_WORKFLOW_REL).read_text(encoding="utf-8")
        steps = yaml.safe_load(text)["jobs"]["mcp-route-catalog"]["steps"]
        assert [s["name"] for s in steps if evidence in s.get("run", "")] == ["Run plugin-mcp runtime tests (pytest)"]
        lines = text.splitlines(keepends=True)
        hits = [i for i, line in enumerate(lines) if evidence in line]
        assert len(hits) == 1
        assert lines[hits[0]].strip() == f"python3 -I -m pytest {RUNTIME_ROOT} -p no:cacheprovider -q"
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml="".join(lines[: hits[0]] + lines[hits[0] + 1 :]))
        errors, report = LINTMOD.check_ci_runs_roots(root)
        assert len(errors) == 1 and f"'{RUNTIME_ROOT}/'" in errors[0]
        assert any("CI runs 'tests/'" in line for line in report)
        intact = make_repo(tmp_path / "intact", ["tests/test_a.py"], ci_yml=text)
        assert LINTMOD.check_ci_runs_roots(intact)[0] == []

    def test_unparsable_workflow_fails_closed(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml=GOOD_CI + "  bad: [unclosed\n")
        errors, _ = LINTMOD.check_ci_runs_roots(root)
        assert any("YAML" in e for e in errors)


def line_is_step_start(line: str) -> bool:
    return line.lstrip().startswith("- name:") or line.lstrip().startswith("- uses:")


class TestEvidenceParity:
    def test_real_config_parity_holds(self):
        # 実 config: CI_RUN_EVIDENCE のキー == CI_REACHABLE_TOP_LEVEL
        errors, report = LINTMOD.check_evidence_parity()
        assert errors == []
        assert any("evidence parity: OK" in line for line in report)

    def test_drift_detected(self, monkeypatch):
        # CI_REACHABLE_TOP_LEVEL に root を足したが CI_RUN_EVIDENCE 追加を忘れた drift。
        # lint が実際に参照する drt インスタンス (LINTMOD.drt) を patch する
        # (importlib で別ロードした DRT とは別オブジェクトのため)。
        monkeypatch.setattr(LINTMOD.drt, "CI_REACHABLE_TOP_LEVEL", ("tests", "plugins", "extra"))
        errors, _ = LINTMOD.check_evidence_parity()
        assert any("不一致" in e and "extra" in e for e in errors)


class TestLintMain:
    @pytest.fixture(autouse=True)
    def _synthetic_repo_has_no_allowlist(self, monkeypatch):
        # 実 repo の ALLOWLIST は架空の repo に存在しないので、stale と判定させない。
        monkeypatch.setattr(LINTMOD, "ALLOWLIST", {})

    def test_main_exit0_on_clean(self, tmp_path):
        root = make_repo(tmp_path, ["tests/test_a.py", "plugins/foo/tests/test_b.py"], ci_yml=GOOD_CI)
        assert LINTMOD.main(["--repo-root", str(root)]) == 0

    def test_main_exit1_on_orphan(self, tmp_path):
        root = make_repo(tmp_path, ["scripts/test_orphan.py"], ci_yml=GOOD_CI)
        assert LINTMOD.main(["--repo-root", str(root)]) == 1

    def test_main_usage_error(self):
        assert LINTMOD.main(["--repo-root"]) == 2

    def test_main_unknown_argument_is_usage_error(self, tmp_path, capsys):
        root = make_repo(tmp_path, ["tests/test_a.py"], ci_yml=GOOD_CI)
        assert LINTMOD.main(["--repo-root", str(root), "--bogus"]) == 2
        assert "unrecognized arguments" in capsys.readouterr().err

    def test_main_missing_or_file_repo_root_is_usage_error(self, tmp_path, capsys):
        assert LINTMOD.main(["--repo-root", str(tmp_path / "no-such-dir")]) == 2
        not_dir = tmp_path / "file.txt"
        not_dir.write_text("x", encoding="utf-8")
        assert LINTMOD.main(["--repo-root", str(not_dir)]) == 2
        assert "usage:" in capsys.readouterr().err

    def test_cli_unknown_argument_exits_2(self):
        proc = subprocess.run([sys.executable, str(LINT), "--bogus"], capture_output=True, text=True)
        assert proc.returncode == 2
        assert "usage:" in proc.stderr


class TestRealAllowlistHygiene:
    def test_real_allowlist_reasons_nonempty(self):
        for rel, reason in LINTMOD.ALLOWLIST.items():
            assert str(reason).strip(), f"{rel} の理由が空"


class TestRealRepoIntegration:
    def test_real_repo_lint_passes(self):
        """実 repo で全 test が CI 到達 (orphan=0) であることの回帰検知。"""
        proc = subprocess.run(
            [sys.executable, str(LINT), "--repo-root", str(ROOT)],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}"

    def test_real_repo_module_orphans_empty(self):
        """ALLOWLIST に理由付きで宣言した証跡以外に orphan が無いこと。"""
        orphans = {str(rel) for rel in DRT.orphan_test_files(ROOT)}
        historical, errors = LINTMOD.historical_test_allowlist(ROOT)
        assert errors == []
        assert len(historical) == 188
        assert all(historical.values())
        assert orphans - set(LINTMOD.ALLOWLIST) - set(historical) == set()

    def test_real_workflow_uses_extracted_bounded_runner(self):
        workflow = (
            ROOT / ".github" / "workflows" / "harness-creator-kit-ci.yml"
        ).read_text(encoding="utf-8")
        assert "python3 scripts/validate-plugin-test-roots.py --workers 4" in workflow
        assert "python3 - <<'PY'" not in workflow
