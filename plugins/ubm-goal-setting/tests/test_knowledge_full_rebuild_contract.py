"""`--all`（mode: full）の手順が、検知に出ないソースのナレッジを消さないことを守る。

検知は vault だけを見る。一括で空にする手順へ戻ると、同梱ソースや直接貼り付けの
エントリは作り直されずに消えるので、実行順を書く3ファイルをまとめて検査する。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "references/agent-knowledge-extractor-rules.md"
STEPS = ROOT / "references/agent-knowledge-extractor-steps.md"
AGENT = ROOT / "agents/knowledge-extractor.md"
VAULT_PREFIX = "05_Project/UBM/"


def full_section(path: Path, start: str, end: str) -> str:
    text = path.read_text(encoding="utf-8")
    begin = text.index(start)
    return text[begin : text.index(end, begin)]


def test_full_never_resets_everything():
    rules = full_section(RULES, '### `mode: "full"`', "使用条件:")
    steps = full_section(STEPS, 'mode: "full"', "```")
    for text in (rules, steps):
        assert "リセット" not in text
        assert "target_files に無い登録行" in text
    assert "一括で空にしない" in rules and "一括で空にしない" in steps


def test_full_step_numbers_agree():
    rules = full_section(RULES, '### `mode: "full"`', "使用条件:")
    steps = full_section(STEPS, 'mode: "full"', "```")
    defined = re.findall(r"^Step (F-\d)", rules, flags=re.M)
    assert defined == ["F-1", "F-2", "F-3", "F-4"]
    assert re.findall(r"F-\d", steps) == defined
    assert "F-1〜F-4" in AGENT.read_text(encoding="utf-8")


def test_registry_really_has_rows_that_vault_detection_cannot_see():
    """守る対象が実在することの確認。0件なら上の検査は空振りになる。"""
    registry = json.loads((ROOT / "knowledge/registry.json").read_text(encoding="utf-8"))
    hidden = [row for row in registry["files"] if not row["file_path"].startswith(VAULT_PREFIX)]
    assert sum(len(row.get("extracted_entry_ids") or []) for row in hidden) >= 51
