"""root README の plugin 一覧が目録の名前と一致することを確かめる。

一覧は人が書くので、plugin の追加・削除・公開の切り替えで目録から遅れる。
ここで見るのは名前の集合だけで、説明文や並び順は見ない。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTION = "# Part 3: plugin 一覧と役割"
ROW_RE = re.compile(r"^\|\s*\[([a-z0-9-]+)\]\(plugins/\1/\)\s*\|\s*(○|—)\s*\|", re.MULTILINE)


def _catalog(relpath: str) -> set[str]:
    data = json.loads((ROOT / relpath).read_text(encoding="utf-8"))
    return {entry["name"] for entry in data["plugins"]}


def _rows() -> list[tuple[str, str]]:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert SECTION in text, f"README から見出し {SECTION!r} が消えた"
    section = text.split(SECTION, 1)[1].split("\n# ", 1)[0]
    return ROW_RE.findall(section)


def test_every_plugin_is_listed_once():
    listed = [name for name, _ in _rows()]
    assert len(listed) == len(set(listed)), f"同じ plugin が 2 回載っている: {sorted(listed)}"
    assert set(listed) == _catalog("marketplaces/local/.claude-plugin/marketplace.json")


def test_public_mark_matches_public_catalog():
    marked = {name for name, mark in _rows() if mark == "○"}
    assert marked == _catalog(".claude-plugin/marketplace.json")
