"""lint-harness-calibration.py の重さの決め方と、止める段への配線を固定する。

正本は references/harness-calibration-canon.md。lint は文面の形だけを見るので、ここでは
「どの形を error で止め、どの形を warn・keep で知らせるだけにするか」と、build-preflight・CI が
同じ lint を当てていることを確かめる。
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent
REPO = PLUGIN.parent.parent
SCRIPT = PLUGIN / "scripts" / "lint-harness-calibration.py"

_spec = importlib.util.spec_from_file_location("lint_harness_calibration", SCRIPT)
assert _spec and _spec.loader
lint = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = lint  # dataclass が自分の module を sys.modules から引くので、実行の前に登録する
_spec.loader.exec_module(lint)


def _severities(text: str) -> dict[str, str]:
    return {f.rule_id: f.severity for f in lint.lint_text(text + "\n", "fixture.md")}


@pytest.mark.parametrize(
    ("text", "rule_id", "severity"),
    [
        ("Think step by step inside <thinking> tags.", "HC-03", "error"),
        ("毎回ファイルを読み直してから編集する。", "HC-01", "error"),
        ("すべてのツール呼び出しの後にレビューを挟む。", "HC-02", "error"),
        ("調査はすべてサブエージェントに委譲する。", "HC-06", "error"),
        # 承認の語を自分で含むので、境界の文脈でも下げない
        ("すべての操作の前に利用者の承認を求める。", "HC-10", "error"),
        # 削除の前の確認は安全の層かもしれないので、止めずに判断へ回す
        ("削除の前は毎回もう一度読み直す。", "HC-01", "warn"),
        ("出力は必ず JSON にする。", "HC-09", "warn"),
        ("外部へ投稿する前には必ず利用者の承認を得る。", "HC-09", "keep"),
    ],
)
def test_severity_by_rule_and_context(text: str, rule_id: str, severity: str) -> None:
    assert _severities(text).get(rule_id) == severity


@pytest.mark.parametrize(
    "text",
    [
        "評価は完成物に対して行い、途中の各手順ごとに確認やレビューを挟まない。",
        "Do not double-check each file after writing it.",
        "触っていない節を毎回読み直しても、同じ判定が出るだけである。",
        "例: `IMPORTANT` のような語を使わない。",
    ],
)
def test_sentences_that_follow_the_canon_are_not_flagged(text: str) -> None:
    assert _severities(text) == {}


def test_emphasis_in_a_negated_sentence_is_still_emphasis() -> None:
    assert _severities("絶対に各手順の後で確認しない。") == {"HC-09": "warn"}


def test_code_and_comments_are_not_instructions() -> None:
    text = "```\nALWAYS run this.\n```\n<!-- MUST keep -->\n"
    assert lint.lint_text(text, "fixture.md") == []


def test_fail_on_threshold(tmp_path: Path) -> None:
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "a.md").write_text("出力は必ず JSON にする。\n", encoding="utf-8")
    base = [sys.executable, str(SCRIPT), "--plugin-root", str(tmp_path)]
    assert subprocess.run(base, capture_output=True).returncode == 0
    assert subprocess.run([*base, "--fail-on", "warn"], capture_output=True).returncode == 1
    (tmp_path / "skills" / "b.md").write_text("毎回ファイルを読み直してから編集する。\n", encoding="utf-8")
    proc = subprocess.run([*base, "--json"], capture_output=True, text=True)
    assert proc.returncode == 1
    assert json.loads(proc.stdout)["counts"] == {"error": 1, "warn": 1, "keep": 0}


def test_empty_scan_is_not_a_pass(tmp_path: Path) -> None:
    (tmp_path / "skills").mkdir()
    proc = subprocess.run([sys.executable, str(SCRIPT), "--plugin-root", str(tmp_path)], capture_output=True)
    assert proc.returncode == 1


def test_self_test_passes() -> None:
    proc = subprocess.run([sys.executable, str(SCRIPT), "--self-test"], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


def test_harness_creator_itself_has_no_error() -> None:
    proc = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    errors = [line for line in proc.stdout.splitlines() if "[error]" in line]
    assert proc.returncode == 0 and errors == [], errors


def test_wired_into_build_preflight_and_ci() -> None:
    matrix = json.loads((PLUGIN / "references" / "lint-matrix.json").read_text(encoding="utf-8"))
    entry = next(e for e in matrix["lints"] if e["id"] == "harness-calibration")
    assert entry["script_path"] == SCRIPT.relative_to(REPO).as_posix()
    assert set(entry["contexts"]) == {"build-preflight", "ci"}
    step4 = (PLUGIN / "skills" / "run-build-skill" / "SKILL.md").read_text(encoding="utf-8")
    assert '"$PLUGIN_ROOT/scripts/lint-harness-calibration.py"' in step4
    ci = (REPO / ".github" / "workflows" / "harness-creator-kit-ci.yml").read_text(encoding="utf-8")
    assert "lint-harness-calibration.py --self-test" in ci
