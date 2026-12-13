"""dogfooding: plugin-dev-planner 自身の CI/governance 配線が存在することを固定する。

本 plugin は『生成 plan に harness-creator 規律を課す』(layer a) だけでなく、自分自身も
その規律で CI 検証される (layer b = 自己適用) ことを保証する。CI 配線が静かに外れたら
本テストが落ちて気づける。標準 install (repo 外) では .github/workflows/ が無いため
skip する (単独 install 移植性を壊さない)。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
REPO_ROOT = Path(__file__).resolve().parents[5]
WORKFLOWS = REPO_ROOT / ".github" / "workflows"


def _read_or_skip(name: str) -> str:
    path = WORKFLOWS / name
    if not path.is_file():
        pytest.skip(f"{path} 不在 (repo 外の標準 install) — CI 配線テストは repo 文脈のみ")
    return path.read_text(encoding="utf-8")


def test_creator_kit_ci_discovers_all_plugin_test_files():
    """workflow が探索 SSOT を使う runner で plugin test 全件を実行する。

    workflow 内に fnmatch/heredoc を再実装させず、runner が
    discover_repo_tests.group_plugin_tests を唯一の探索契約として使う。
    test_*.py / *_test.py の両 glob、test_root 固有 cwd、空集合の
    fail-closed を固定し、scripts/tests・hooks/tests・colocated test も取りこぼさない。
    """
    ci = _read_or_skip("harness-creator-kit-ci.yml")
    assert "python3 scripts/validate-plugin-test-roots.py --workers 4" in ci, (
        "harness-creator-kit-ci.yml が上限4並列の plugin test runner を起動していない"
    )

    runner = (REPO_ROOT / "scripts" / "validate-plugin-test-roots.py").read_text(
        encoding="utf-8"
    )
    discovery = (REPO_ROOT / "scripts" / "discover_repo_tests.py").read_text(
        encoding="utf-8"
    )
    runner_contract = [
        "import discover_repo_tests as discovery",
        "groups = discovery.group_plugin_tests(repo_root)",
        '[sys.executable, "-m", "pytest", *item.args, "-q"]',
        "cwd=repo_root / item.test_root",
        "if not groups:",
        "no plugin test files discovered under",
    ]
    missing = [text for text in runner_contract if text not in runner]
    assert missing == [], f"plugin test runner の SSOT/cwd/fail-closed 契約が欠落: {missing}"
    assert 'TEST_GLOBS: tuple[str, ...] = ("test_*.py", "*_test.py")' in discovery, (
        "discover_repo_tests SSOT が pytest の両方の test file glob を定義していない"
    )


def test_governance_check_has_plugin_dev_planner_conformance():
    """governance-check.yml の skill lint が plugins/*/skills を巡回し、本 plugin を外していない (A4-10)。

    plugin ごとの手書き配線はやめ、全 plugin を 1 つの巡回で当てる。本 plugin が
    completeness の除外 (COMPLETENESS_SKIP) に入ったら、規律が外れたとして落とす。
    """
    gov = _read_or_skip("governance-check.yml")
    required = [
        'for d in plugins/*/skills; do',
        'validate-frontmatter.py --skills-dir "$d"',
        'lint-skill-name.py --skills-dir "$d"',
        'lint-skill-description.py --skills-dir "$d"',
        'lint-skill-completeness.py --skills-dir "$d"',
    ]
    missing = [r for r in required if r not in gov]
    assert missing == [], f"governance-check.yml の skill lint の巡回が欠落: {missing}"
    skip_block = gov.split("COMPLETENESS_SKIP:", 1)[1].split("run:", 1)[0] if "COMPLETENESS_SKIP:" in gov else ""
    assert "plugin-dev-planner" not in skip_block.split(), "plugin-dev-planner が completeness の除外に入っている"


def test_governance_check_has_harness_coverage_selfcheck():
    """governance-check.yml に harness-coverage 12軸自己適用 (C3・dogfooding) の配線がある。

    『生成 plan に課すハーネス規律を自分自身へも適用する』layer b の CI 配線が静かに外れたら
    本テストが落ちて気づける (self-application の断線検出)。
    """
    gov = _read_or_skip("governance-check.yml")
    assert "check-harness-coverage-selfcheck.py" in gov, (
        "governance-check.yml に plugin-dev-planner の harness-coverage 自己適用 step が欠落"
    )


def test_evals_surfaces_each_have_enforced_by():
    """EVALS.surfaces の各面に enforced_by 宣言がある (宣言 surface の被覆漏れ防止・A2-4)。"""
    evals = json.loads((PLUGIN_ROOT / "EVALS.json").read_text(encoding="utf-8"))
    enforced = evals.get("surfaces_enforced_by", {})
    missing = [s for s in evals["surfaces"] if not str(enforced.get(s, "")).strip()]
    assert missing == [], f"enforced_by 宣言が欠落した surface: {missing}"


def test_handoff_gate_green_from_skill_dir_cwd():
    """CI が cd する skill dir cwd から handoff gate (旧 cwd 依存) が exit0 になることを
    subprocess で実証する。配線『文字列の存在』だけでなく『配線したゲートが CI cwd で緑』を
    検査し、wiring と実挙動の乖離を防ぐ (harness-creator-kit-ci は各 plugin/skill dir へ cd して pytest)。
    """
    import subprocess
    import sys

    skill_dir = PLUGIN_ROOT / "skills" / "run-plugin-dev-plan"
    handoff_rel = "examples/sample-plan/handoff-run-plugin-dev-plan.json"
    if not (skill_dir / handoff_rel).is_file():
        pytest.skip("sample handoff 不在")
    result = subprocess.run(
        [sys.executable, "scripts/check-build-handoff.py", handoff_rel],
        cwd=str(skill_dir),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"skill dir cwd から handoff gate が FAIL (cwd 依存の回帰): {result.stderr}"
    )
