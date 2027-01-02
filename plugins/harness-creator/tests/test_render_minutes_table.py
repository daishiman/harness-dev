"""会議メモの表整形: 欠落の表示・根拠の必須・上書き拒否を守る。"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1] / "skills/run-meeting-notes-summarize"
SCRIPT = SKILL / "scripts/render-minutes-table.py"


def run(tmp_path: Path, data: object, *args: str) -> subprocess.CompletedProcess[str]:
    source = tmp_path / "items.json"
    source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPT), "--input", str(source), *args], capture_output=True, text=True)


def sample() -> dict:
    return {
        "source": "examples/sample-notes.md",
        "decisions": [
            {"text": "12/1 にリリースする", "lines": "L6"},
            {"text": "ステージング環境を 1 台追加する", "lines": "L10"},
            {"text": "次回の定例は 2026-11-20 (11/20) に開く", "lines": "L13"},
        ],
        "actions": [
            {"text": "告知文を作る", "owner": "佐藤", "due": "2026-11-25 (11/25)", "lines": "L7"},
            {"text": "ステージング追加の見積もりを取る", "owner": "鈴木", "lines": "L11"},
            {"text": "次回の定例の会議室を予約する", "owner": "田中", "due": "2026-11-18 (11/18)", "lines": "L13"},
        ],
    }


def test_sample_matches_bundled_example(tmp_path):
    result = run(tmp_path, sample())
    assert result.returncode == 0, result.stderr
    assert result.stdout == (SKILL / "examples/sample-summary.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("group,key", [("decisions", "text"), ("decisions", "lines"), ("actions", "text"), ("actions", "lines")])
def test_missing_text_or_evidence_is_rejected(tmp_path, group, key):
    data = sample()
    data[group][0][key] = " "
    result = run(tmp_path, data)
    assert result.returncode == 1
    assert f"{group}[0].{key}" in result.stderr and result.stdout == ""


@pytest.mark.parametrize("group", ["decisions", "actions"])
@pytest.mark.parametrize("lines", ["議題2", "不明", "12", "L", "L3 L5", "L3,", "L20-"])
def test_evidence_must_be_line_numbers(tmp_path, group, lines):
    data = sample()
    data[group][0]["lines"] = lines
    result = run(tmp_path, data)
    assert result.returncode == 1
    assert f"{group}[0].lines" in result.stderr and result.stdout == ""


@pytest.mark.parametrize("lines", ["L20-21", "L3, L5", "L3,L5-6"])
def test_evidence_accepts_ranges_and_lists(tmp_path, lines):
    data = sample()
    data["decisions"][0]["lines"] = lines
    result = run(tmp_path, data)
    assert result.returncode == 0 and f"| {lines} |" in result.stdout


def test_pending_section_is_always_present(tmp_path):
    data = sample()
    data["actions"][1]["due"] = "2026-11-30"
    assert run(tmp_path, data).stdout.endswith("## 要確認\n\n(なし)\n")


@pytest.mark.parametrize("data", [[], {"decisions": {}}, {"actions": ["文字列"]}])
def test_malformed_input_stops_without_traceback(tmp_path, data):
    result = run(tmp_path, data)
    assert result.returncode == 1 and "Traceback" not in result.stderr


def test_existing_output_is_kept(tmp_path):
    out = tmp_path / "summary.md"
    assert run(tmp_path, sample(), "--out", str(out)).returncode == 0
    out.write_text("利用者の編集", encoding="utf-8")
    assert run(tmp_path, sample(), "--out", str(out)).returncode == 2
    assert out.read_text(encoding="utf-8") == "利用者の編集"


def test_missing_output_directory_is_an_error_not_a_crash(tmp_path):
    result = run(tmp_path, sample(), "--out", str(tmp_path / "none/summary.md"))
    assert result.returncode == 1 and "Traceback" not in result.stderr
