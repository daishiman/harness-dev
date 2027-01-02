"""発信と活動の連動フレームが、目標設定と相談の手順から実際に読まれることを守る。"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GOAL = ROOT / "skills/run-ubm-goal-setting"
CONSULT = ROOT / "skills/run-ubm-consult"
FRAME = GOAL / "references/activity-link-goal-frame.md"
ID_RE = re.compile(r"\b(PR|AG|CP|MS|PA|CS)-(\d{3})(?:〜(?:PR|AG|CP|MS|PA|CS)-(\d{3}))?")


def entry_ids() -> set[str]:
    ids: set[str] = set()
    for path in (ROOT / "knowledge").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            ids |= {e["id"] for e in data["entries"]}
    return ids


def referenced_ids(text: str) -> set[str]:
    """`AG-247〜AG-253` のような範囲は、間の ID もすべて展開する。"""
    found: set[str] = set()
    for prefix, start, end in ID_RE.findall(text):
        found |= {f"{prefix}-{n:03d}" for n in range(int(start), int(end or start) + 1)}
    return found


def material_ids() -> set[str]:
    ids: set[str] = set()
    for path in (ROOT / "knowledge").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
            continue
        for entry in data["entries"]:
            if "sources/教材/" in json.dumps(entry, ensure_ascii=False):
                ids.add(entry["id"])
    return ids


def test_range_is_expanded():
    assert referenced_ids("AG-247〜AG-249 / PR-001") == {"AG-247", "AG-248", "AG-249", "PR-001"}


def test_frame_ids_exist():
    assert referenced_ids(FRAME.read_text(encoding="utf-8")) <= entry_ids()


def test_every_material_entry_is_reachable_from_frame():
    materials = material_ids()
    assert len(materials) >= 51
    assert materials - referenced_ids(FRAME.read_text(encoding="utf-8")) == set()


@pytest.mark.parametrize(
    "path",
    [
        GOAL / "SKILL.md",
        GOAL / "references/resource-map.yaml",
        GOAL / "prompts/R2-step2-gap-analysis.md",
        GOAL / "prompts/R3-step3-goal-setting.md",
        GOAL / "prompts/R4-step4-action-plan.md",
        CONSULT / "references/consult-frames.md",
    ],
    ids=lambda p: p.name,
)
def test_frame_is_read_from_each_step(path: Path):
    assert FRAME.name in path.read_text(encoding="utf-8")


def test_consult_frames_have_existing_sources():
    lines = (CONSULT / "references/consult-frames.md").read_text(encoding="utf-8").splitlines()
    for frame_id in ("GF-11", "GF-12", "GF-13"):
        rows = [line for line in lines if line.startswith(f"| {frame_id} |")]
        assert len(rows) == 1, frame_id
        ids = referenced_ids(rows[0])
        assert ids and ids <= entry_ids(), frame_id


@pytest.mark.parametrize(
    ("issue", "expected"),
    [
        ("発信しているのに紹介や新規が増えない", "CP-106"),
        ("イベントや交流会が次の仕事につながらない", "CP-107"),
        ("起業初期で実績がなく何から始めればいいかわからない", "CP-108"),
        ("売上目標を人数や行動の回数に割れない", "PR-459"),
    ],
)
def test_router_issue_leads_to_material(issue: str, expected: str):
    router = json.loads((ROOT / "knowledge/router.json").read_text(encoding="utf-8"))
    tags = router["quick_lookup"]["by_issue"][issue]["tags"]
    command = [sys.executable, str(ROOT / "scripts/extract-knowledge-matches.py")]
    command += ["--knowledge-dir", str(ROOT / "knowledge"), "--limit", "20"]
    for tag in tags:
        command += ["--term", tag]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    assert expected in json.loads(result.stdout)["matched_ids"]
