"""eval-log/coverage/ の coverage レコードの整合性テスト (偽装防止 / Goodhart 回避)。

LLM性能評価軸の verdict レコードが「実在 artifact を指し」「必須フィールドを持つ」ことを強制する。
存在しない artifact への記録や、verdict/score が不正な記録があれば fail させ、空宣言・水増しを封じる。
lint-vendored-ssot.py が正本と byte 一致を強制する写しには記録を置かない (正本の記録が代わりに持つ)。
"""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COV_DIR = ROOT / "eval-log" / "coverage"


def _records():
    return sorted(COV_DIR.rglob("*.json")) if COV_DIR.is_dir() else []


_RECS = _records()


@pytest.mark.parametrize("rec_path", _RECS, ids=[str(p.relative_to(ROOT)) for p in _RECS])
def test_record_points_to_real_artifact_with_valid_fields(rec_path):
    data = json.loads(rec_path.read_text(encoding="utf-8"))
    art = data.get("artifact")
    assert isinstance(art, str) and art, f"{rec_path}: artifact 未指定"
    assert (ROOT / art).exists(), f"{rec_path}: 実在しない artifact を指す (repo 相対で書く): {art}"
    if "mechanical" in data:
        assert isinstance(data["mechanical"], bool), f"{rec_path}: mechanical は bool"
    le = data.get("llm_eval")
    if le is not None:
        assert isinstance(le, dict), f"{rec_path}: llm_eval は object"
        assert str(le.get("verdict", "")).upper() in {"PASS", "FAIL"}, f"{rec_path}: verdict 不正"
        score = le.get("score")
        assert isinstance(score, (int, float)) and 0 <= score <= 100, f"{rec_path}: score 0-100 必須"


def test_no_record_on_byte_identical_vendored_copy():
    """写しへの記録は validate-harness-coverage が読まない死んだ記録になる。正本の記録 1 件に寄せる。"""
    spec = importlib.util.spec_from_file_location(
        "_validate_harness_coverage", ROOT / "scripts" / "validate-harness-coverage.py"
    )
    vhc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vhc)  # type: ignore[union-attr]
    copies = vhc._byte_identical_copies(vhc._vendored_pairs())
    on_copies = [
        str(p.relative_to(ROOT)) for p in _RECS
        if ROOT / json.loads(p.read_text(encoding="utf-8")).get("artifact", "") in copies
    ]
    assert not on_copies, f"byte 一致の写しへの記録 (正本の記録に寄せて消す): {on_copies}"
