"""x-longpost-creator の scripts/ にある selftest 7本を回し、通った数が全体の数と同じかを確かめる。

背景:
  7本の selftest はどれも終了コードと「通った数/全体の数」を出すが、pytest から回す口が
  無かった。終了コードだけを見ると、検査が1件も登録されないまま 0/0 で終わる形や、
  落ちた検査を数えたまま終了コード 0 を返す形を通してしまう。そこで終了コードに加えて
  要約の数を読み、「通った数 == 全体の数 > 0」まで確かめる。件数そのものは
  スクリプトを直すたびに動くので固定しない。

対象:
  plugins/x-longpost-creator/scripts/ の prep / place / assemble / apply-review /
  role-pack / reach-learnings / check-debate / check-crosslinks。要約の形はスクリプトごとに違うので、読み方を
  LINE_PATTERNS (1行の要約) と JSON_SUMMARY (JSON 1行の要約) に置く。
  次の selftest が増えたときに読み方の登録漏れで空振りしないよう、scripts/ の中で
  「<自分の名前>.js selftest」と書いているファイルの集合が登録と同じであることも確かめる。

回し方:
  - env から XLP_ で始まる変数を外す (本人の出力先・ボルトを読まないため)
  - cwd と TMPDIR を tmp_path の下にする (role-pack が毎回残す結果 JSON や、落ちたときに
    残る作業フォルダを系の一時フォルダに溜めないため)
  - 1本ごとに TIMEOUT_SEC 秒で打ち切る
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "x-longpost-creator"
SCRIPTS = PLUGIN / "scripts"
NODE = shutil.which("node")

# 2026-11-29 の実測で一番遅い prep が約 6.4 秒。遅い CI でも詰まらない幅を取る
TIMEOUT_SEC = 120

pytestmark = pytest.mark.skipif(NODE is None, reason="node が PATH に無い")

# 1行の要約の読み方。prep・assemble・check-debate は PASS/FAIL の語も出すので verdict として読む
LINE_PATTERNS: dict[str, re.Pattern[str]] = {
    "prep": re.compile(r"^prep selftest (?P<verdict>PASS|FAIL) (?P<passed>\d+)/(?P<total>\d+) \|", re.M),
    "place": re.compile(r"^place selftest: (?P<passed>\d+)/(?P<total>\d+) 通過", re.M),
    "assemble": re.compile(r"^assemble selftest (?P<verdict>PASS|FAIL) (?P<passed>\d+)/(?P<total>\d+) \|", re.M),
    "apply-review": re.compile(r"^selftest: (?P<passed>\d+)/(?P<total>\d+) 通過", re.M),
    "role-pack": re.compile(r"^role-pack selftest: (?P<passed>\d+)/(?P<total>\d+) 通った", re.M),
    "check-debate": re.compile(r"^check-debate selftest (?P<verdict>PASS|FAIL) (?P<passed>\d+)/(?P<total>\d+) \|", re.M),
}
# JSON 1行 ({"passed": …, "total": …, "failed": […]}) を要約として出すもの
JSON_SUMMARY = ("reach-learnings", "check-crosslinks")
SELFTEST_SCRIPTS = tuple(sorted([*LINE_PATTERNS, *JSON_SUMMARY]))


def _tail(text: str, lines: int = 20) -> str:
    return "\n".join(text.splitlines()[-lines:])


def _clean_env(tmp_dir: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("XLP_")}
    env["TMPDIR"] = str(tmp_dir)
    return env


def _run_selftest(name: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    cwd = tmp_path / "cwd"
    tmp_dir = tmp_path / "tmp"
    cwd.mkdir()
    tmp_dir.mkdir()
    try:
        return subprocess.run(
            [NODE, str(SCRIPTS / f"{name}.js"), "selftest"],
            cwd=cwd,
            env=_clean_env(tmp_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SEC,
        )
    except subprocess.TimeoutExpired:
        pytest.fail(f"{name}.js selftest が {TIMEOUT_SEC} 秒で終わらない", pytrace=False)


def _read_counts(name: str, stdout: str) -> tuple[int, int]:
    """要約から (通った数, 全体の数) を読む。要約がちょうど1つでなければ落とす。"""
    if name in JSON_SUMMARY:
        found = []
        for line in stdout.splitlines():
            if not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and {"passed", "total", "failed"} <= obj.keys():
                found.append(obj)
        assert len(found) == 1, f"{name}: 要約の JSON 行がちょうど1つでない ({len(found)} 個)\n{_tail(stdout)}"
        summary = found[0]
        assert isinstance(summary["passed"], int) and isinstance(summary["total"], int), (
            f"{name}: passed・total が整数でない: {summary}"
        )
        assert summary["failed"] == [], f"{name}: 落ちた検査がある: {summary['failed']}"
        return summary["passed"], summary["total"]
    pattern = LINE_PATTERNS[name]
    hits = list(pattern.finditer(stdout))
    assert len(hits) == 1, f"{name}: 要約の行がちょうど1つでない ({len(hits)} 個)\n{_tail(stdout)}"
    match = hits[0]
    if "verdict" in pattern.groupindex:
        assert match["verdict"] == "PASS", f"{name}: 要約が PASS でない: {match.group(0)}"
    return int(match["passed"]), int(match["total"])


@pytest.mark.parametrize("name", [pytest.param(n, id=n) for n in SELFTEST_SCRIPTS])
def test_selftest_passes_every_check(name: str, tmp_path: Path) -> None:
    """selftest が終了コード 0 で終わり、通った数 == 全体の数 > 0 であることを確かめる。"""
    proc = _run_selftest(name, tmp_path)
    assert proc.returncode == 0, (
        f"{name}.js selftest の終了コードが {proc.returncode}\n"
        f"--- stdout\n{_tail(proc.stdout)}\n--- stderr\n{_tail(proc.stderr)}"
    )
    passed, total = _read_counts(name, proc.stdout)
    assert total > 0, f"{name}.js selftest の検査が0件 ({passed}/{total})。中身が空のまま通っている"
    assert passed == total, f"{name}.js selftest が {passed}/{total} で、全部は通っていない\n{_tail(proc.stdout)}"


def test_selftest_registry_matches_scripts() -> None:
    """scripts/ で「<名前>.js selftest」と書いているファイルの集合が、要約の読み方の登録と同じかを確かめる。"""
    found = {
        p.stem
        for p in SCRIPTS.glob("*.js")
        if f"{p.name} selftest" in p.read_text(encoding="utf-8")
    }
    assert found == set(SELFTEST_SCRIPTS), (
        f"selftest を持つスクリプトと登録がずれている。"
        f"登録が無い: {sorted(found - set(SELFTEST_SCRIPTS))} / 実物が無い: {sorted(set(SELFTEST_SCRIPTS) - found)}"
    )
