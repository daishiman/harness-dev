"""北原さんの教材（PDF の書き起こし）の全項目がナレッジに入っていることを照合する。

knowledge/sources/教材/*.md の各行は `- [pNN-M] 本文` で、エントリは source_ref でこの番号を指す。
番号を1つでも足した・消した・写し間違えたときに落ちる。
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = PLUGIN_ROOT / "knowledge"
SOURCES = sorted((KNOWLEDGE / "sources" / "教材").glob("*.md"))
ITEM = re.compile(r"^- \[(p\d{2}-\d+)\] (.+)$", re.MULTILINE)
REF = re.compile(r"\[(p\d{2}-\d+)\]")
FIGURE = "〔図〕"  # 図の関係を文にした行。北原さんの言葉ではないので引用しない


def _entries(source: Path) -> list[dict]:
    rel = source.relative_to(PLUGIN_ROOT).as_posix()
    router = json.loads((KNOWLEDGE / "router.json").read_text(encoding="utf-8"))
    found = []
    for category in router["categories"].values():
        for name in category["files"]:
            data = json.loads((KNOWLEDGE / name).read_text(encoding="utf-8"))
            found += [e for e in data["entries"] if e["source"].get("file") == rel]
    return found


def _coverage_problems(items: dict[str, str], entries: list[dict]) -> list[str]:
    problems: list[str] = []
    owners: dict[str, list[str]] = defaultdict(list)
    for entry in entries:
        refs = REF.findall(entry.get("source_ref", ""))
        if not refs:
            problems.append(f"{entry['id']}: source_ref に項目番号が無い")
        allowed = []
        for ref in refs:
            if ref not in items:
                problems.append(f"{entry['id']}: {ref} は資料に無い番号")
                continue
            owners[ref].append(entry["id"])
            if not items[ref].startswith(FIGURE):
                allowed.append(items[ref])
        quoted = entry["quote"].split("\n")
        problems += [f"{entry['id']}: 引用が原文と違う: {q}" for q in quoted if q not in allowed]
        problems += [f"{entry['id']}: 原文が引用に無い: {a}" for a in allowed if a not in quoted]
        phrasing = entry.get("expression", {}).get("phrasing")
        if phrasing and not any(phrasing[1:-1] in a for a in allowed):
            problems.append(f"{entry['id']}: 言い回しが原文に無い: {phrasing}")
    problems += [f"{ref}: どのエントリにも入っていない: {items[ref]}" for ref in items if ref not in owners]
    return problems


def test_sources_exist():
    assert len(SOURCES) >= 2


@pytest.mark.parametrize("source", SOURCES, ids=lambda p: p.stem[:10])
def test_every_item_is_in_knowledge(source: Path):
    text = source.read_text(encoding="utf-8")
    if re.search(r'^source_kind:\s*user_provided_text\s*$', text, re.MULTILINE):
        # 文章で共有された助言はPDFの項目番号を持たない。節ごとに引用を照合する。
        sections = re.split(r'(?m)^(?=\d+．)', text)[1:]
        entries = []
        router = json.loads((KNOWLEDGE / 'router.json').read_text())
        for category in router['categories'].values():
            for name in category['files']:
                entries += [e for e in json.loads((KNOWLEDGE / name).read_text())['entries']
                            if Path(e.get('source', {}).get('file', '')).name == source.name]
        assert len(sections) == 7
        assert len(entries) == 7
        for block in sections:
            heading = block.splitlines()[0].strip()
            matched = [e for e in entries if e['source'].get('section') == heading]
            assert matched, heading + ' のナレッジがない'
            assert all(e.get('quote', '').strip() and e['quote'] in block for e in matched), heading + ' の引用が不一致'
        return
    pairs = ITEM.findall(text)
    items = dict(pairs)
    assert len(items) == len(pairs), "項目番号が重複している"
    assert len(items) == len(re.findall(r"^- ", text.split("\n# ", 1)[1], re.MULTILINE)), "番号の無い行がある"
    assert _coverage_problems(items, _entries(source)) == []


def test_checker_detects_missing_and_altered_items():
    items = {"p01-1": "川下を束ねる", "p01-2": "川上を目指す", "p01-3": FIGURE + "矢印"}
    entry = {"id": "PR-999", "source_ref": "[p01-1]; [p01-3]", "quote": "川下をまとめる"}
    problems = "\n".join(_coverage_problems(items, [entry]))
    assert "引用が原文と違う" in problems
    assert "p01-2: どのエントリにも入っていない" in problems
    assert "p01-3: どのエントリにも" not in problems
