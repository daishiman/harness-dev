"""assign-notion-fidelity-evaluator の snapshot が、正本 section_canonical_map.json の今の派生物であることを確かめる。

snapshot (references/canonical-page-snapshot.json) は fidelity の判定に使う派生物で、正本を変えたら
extract-canonical-snapshot.py で作り直す決まり (assign-notion-fidelity-evaluator/SKILL.md「保守作業」)。
作り直しを忘れても判定は古い snapshot のまま黙って動くので、ここで正本の SHA-256 と中身の両方を照らす。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SOURCE = PLUGIN_ROOT / "references" / "section_canonical_map.json"
SKILL_DIR = PLUGIN_ROOT / "skills" / "assign-notion-fidelity-evaluator"
SNAPSHOT = SKILL_DIR / "references" / "canonical-page-snapshot.json"
EXTRACT = SKILL_DIR / "scripts" / "extract-canonical-snapshot.py"


def _load_extract():
    spec = importlib.util.spec_from_file_location("extract_canonical_snapshot", EXTRACT)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def test_snapshot_is_derived_from_the_current_canonical_map() -> None:
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    # 正本を変えた後に作り直していなければ、ここで落ちる (直し方: extract-canonical-snapshot.py を引数なしで走らせる)。
    assert snapshot["derived_from"] == {
        "path": "references/section_canonical_map.json",
        "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    }
    expected = _load_extract().extract(SOURCE, snapshot["canonical_page_id"])
    # generated_at は作り直した時刻なので比べない。それ以外は script の出力と同じであること (手で直していない)。
    assert {k: v for k, v in snapshot.items() if k != "generated_at"} == {
        k: v for k, v in expected.items() if k != "generated_at"
    }
