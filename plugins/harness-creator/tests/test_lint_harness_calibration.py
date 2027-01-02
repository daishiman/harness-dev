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
        ("すべての操作の前に利用者の承認を求める。", "HC-10", "warn"),
        ("取り消せない操作では、すべての操作の前に利用者の承認を求める。", "HC-10", "warn"),
        # 操作自体が不可逆である場合は安全の境界を維持する。
        ("破壊的な削除の前は毎回もう一度読み直す。", "HC-01", "keep"),
        ("承認の説明。\n毎回もう一度読み直す。", "HC-01", "error"),
        ("出力は必ず JSON にする。", "HC-09", "warn"),
        ("外部へ投稿する前には必ず利用者の承認を得る。", "HC-09", "keep"),
        ("評価の独立性を保つ最後の検査では、必ず別の文脈を使う。", "HC-09", "keep"),
        ("暴走止めの硬い上限に達した場合は必ず実行を止める。", "HC-09", "keep"),
        ("書き手と別の文脈の完了検査は必ずサブエージェントに渡す。", "HC-06", "keep"),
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


@pytest.mark.parametrize(
    ("text", "severity"),
    [
        ("問題を解決して", None),
        ("判決して", None),
        ("議案を可決して", None),
        ("決して消さない", "warn"),
        ("これは決して", "warn"),
        ("その場合、決して消さない。", "warn"),
    ],
)
def test_hc09_matches_adverbial_kesshite(text: str, severity: str | None) -> None:
    assert _severities(text).get("HC-09") == severity


def test_code_and_comments_are_not_instructions() -> None:
    text = "```\nALWAYS run this.\n```\n<!-- MUST keep -->\n"
    assert lint.lint_text(text, "fixture.md") == []


def test_only_code_comments_and_literals_are_prose() -> None:
    text = "ALWAYS = True\n# Re-verify the report three times.\nRULE = 'Think step by step here.'\n"
    assert {(f.rule_id, f.line) for f in lint.lint_text(text, "fixture.py")} == {("HC-01", 2), ("HC-03", 3)}


def test_safety_hook_with_wildcard_is_kept() -> None:
    source = '{"hooks":{"PreToolUse":[{"matcher":"*","hooks":[{"command":"python3 safety-review.py"}]}]}}'
    found = lint.lint_text(source, "fixture.json")
    assert [(f.rule_id, f.severity) for f in found] == [("HC-02", "keep")]


@pytest.mark.parametrize("suffix", [".py", ".js"])
def test_hc11_distinguishes_limit_names_from_token_usage(suffix: str) -> None:
    source = (
        "input_tokens = 0\n"
        'usage = {"cache_read_input_tokens": 0}\n'
        "total_tokens += n\n"
        "max_tokens = 1\n"
        "budget_tokens = 2\n"
        "maxTokens = 3\n"
        "TOKEN_BUDGET = 4\n"
        "max_output_tokens = 5\n"
        "token_cap = 6\n"
        "cacheReadInputTokens = 0\n"
    )
    assert [f.excerpt for f in lint.lint_text(source, f"fixture{suffix}") if f.rule_id == "HC-11"] == [
        "max_tokens = 1", "budget_tokens = 2", "maxTokens = 3", "TOKEN_BUDGET = 4",
        "max_output_tokens = 5", "token_cap = 6",
    ]


@pytest.mark.parametrize("suffix", [".py", ".js"])
def test_hc11_ignores_exit_codes_but_keeps_caps(suffix: str) -> None:
    source = "EXIT_HARD_CAP = 3\nEXIT_TOKEN_CAP = 4\neXiT_hard_cap = 3\ntoken_cap = 1000\nhard_cap_s = 600\n"
    assert [f.excerpt for f in lint.lint_text(source, f"fixture{suffix}") if f.rule_id == "HC-11"] == [
        "token_cap = 1000", "hard_cap_s = 600",
    ]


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
    assert "ci" in entry["contexts"]
    step4 = (PLUGIN / "skills" / "run-build-skill" / "SKILL.md").read_text(encoding="utf-8")
    assert "extract-harness-audit-evidence.py\" check-generated" in step4
    ci = (REPO / ".github" / "workflows" / "harness-creator-kit-ci.yml").read_text(encoding="utf-8")
    assert "lint-harness-calibration.py --self-test" in ci
