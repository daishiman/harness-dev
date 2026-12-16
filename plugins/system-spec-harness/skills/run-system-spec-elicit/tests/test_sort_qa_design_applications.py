#!/usr/bin/env python3
"""sort-qa-design-applications (解釈を変えない C14 位相順への並べ替え) の acceptance tests。

``set-qa-design-applications`` は design_applications を丸ごと保護するため、対話で記録した
解釈の並びが C14 (knowledge-catalog の depends_on・上位概念→下位概念) に反していても直せなかった。
この op は「要素の集合と各要素の内容を変えない」範囲だけを開ける。

固定する不変則:
- 通すもの: 全参照が実在する qa の並べ替え。同順位は元の並びを保つ (安定ソート)。
- 何もしないもの: 既に整列済みの qa (no-op で記録も増やさない)。
- 拒むもの: 壊れた参照を含む qa、未来の sorted_at、design_applications を持たない qa、
  object でない要素、C14 の位相順を得られない状態。
あわせて各要素の内容が不変であることと、before/after が append-only で残ることを検査する。
"""
from __future__ import annotations

import copy
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "apply-spec-transition.py"
_SPEC = importlib.util.spec_from_file_location("apply_spec_transition_sort", SCRIPT)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
TransitionError = _MOD.TransitionError
sort_qa = _MOD.sort_qa_design_applications

CARD_DIR = "plugins/system-spec-harness/skills/ref-system-design-knowledge/references"
SORTED_AT = "2026-01-01T00:00:00Z"


def _card(file_name: str) -> str:
    return f"{CARD_DIR}/{file_name}#中核概念"


def _order() -> list[str]:
    order = _MOD._KNOWLEDGE_REFS.knowledge_topo_files()
    assert len(order) >= 3
    return order


def _app(ref: str, principle: str) -> dict:
    return {
        "knowledge_ref": ref,
        "principle": principle,
        "applicability": "applied",
        "rationale": f"{principle} を章固有の理由で採る",
        "tradeoffs": [f"{principle} の代償"],
    }


def _state(*apps: dict) -> dict:
    return {"qa_log": [{"id": "qa-r5", "question": "問", "answer": "答", "design_applications": list(apps)}]}


def _apps(state: dict) -> list[dict]:
    return state["qa_log"][0]["design_applications"]


@pytest.fixture()
def project_doc(tmp_path: Path) -> str:
    doc = tmp_path / "docs" / "doctrine.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("# doctrine\n\n## 方針\n\n本文\n", encoding="utf-8")
    return "docs/doctrine.md#方針"


def test_reorders_into_topo_order_without_touching_items(tmp_path):
    first, middle, last = _order()[0], _order()[1], _order()[-1]
    apps = [_app(_card(last), "c"), _app(_card(first), "a"), _app(_card(middle), "b")]
    state = _state(*copy.deepcopy(apps))
    assert sort_qa(state, "qa-r5", SORTED_AT, tmp_path) is True
    assert [a["principle"] for a in _apps(state)] == ["a", "b", "c"]
    # 要素は 1 つも書き換わらない (集合と内容が同じ)。
    key = lambda a: json.dumps(a, ensure_ascii=False, sort_keys=True)
    assert sorted(map(key, _apps(state))) == sorted(map(key, apps))


def test_reorder_is_recorded_append_only(tmp_path):
    first, last = _order()[0], _order()[-1]
    state = _state(_app(_card(last), "z"), _app(_card(first), "a"))
    sort_qa(state, "qa-r5", SORTED_AT, tmp_path)
    record = state["qa_log"][0]["design_application_reorders"][0]
    assert record["sorted_at"] == SORTED_AT
    assert record["before"] == [_card(last), _card(first)]
    assert record["after"] == [_card(first), _card(last)]
    assert record["writer"] == "sort-qa-design-applications"


def test_already_sorted_is_a_no_op(tmp_path):
    first, last = _order()[0], _order()[-1]
    state = _state(_app(_card(first), "a"), _app(_card(last), "z"))
    snapshot = copy.deepcopy(state)
    assert sort_qa(state, "qa-r5", SORTED_AT, tmp_path) is False
    assert state == snapshot


def test_second_run_is_a_no_op(tmp_path):
    first, last = _order()[0], _order()[-1]
    state = _state(_app(_card(last), "z"), _app(_card(first), "a"))
    assert sort_qa(state, "qa-r5", SORTED_AT, tmp_path) is True
    snapshot = copy.deepcopy(state)
    assert sort_qa(state, "qa-r5", SORTED_AT, tmp_path) is False
    assert state == snapshot
    assert len(state["qa_log"][0]["design_application_reorders"]) == 1


def test_equal_rank_keeps_original_order(tmp_path, project_doc):
    # 同じ card が 2 件・project 文書が card の前にある場合。同順位どうしの相対順は保つ。
    first = _order()[0]
    state = _state(
        _app(project_doc, "doc"), _app(_card(first), "a1"), _app(_card(first), "a2")
    )
    assert sort_qa(state, "qa-r5", SORTED_AT, tmp_path) is True
    assert [a["principle"] for a in _apps(state)] == ["a1", "a2", "doc"]


def test_broken_ref_is_rejected_before_sorting(tmp_path):
    first = _order()[0]
    state = _state(_app(f"{CARD_DIR}/no-such-card.md#中核概念", "x"), _app(_card(first), "a"))
    snapshot = copy.deepcopy(state)
    with pytest.raises(TransitionError, match="fix-qa-knowledge-ref"):
        sort_qa(state, "qa-r5", SORTED_AT, tmp_path)
    assert state == snapshot


def test_future_sorted_at_is_rejected(tmp_path):
    first, last = _order()[0], _order()[-1]
    state = _state(_app(_card(last), "z"), _app(_card(first), "a"))
    future = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    with pytest.raises(TransitionError, match="未来"):
        sort_qa(state, "qa-r5", future, tmp_path)


@pytest.mark.parametrize("bad", ["2026-01-01", "not-a-date", None])
def test_non_rfc3339_sorted_at_is_rejected(tmp_path, bad):
    state = _state(_app(_card(_order()[0]), "a"))
    with pytest.raises(TransitionError, match="RFC3339"):
        sort_qa(state, "qa-r5", bad, tmp_path)


def test_qa_without_design_applications_is_rejected(tmp_path):
    with pytest.raises(TransitionError, match="design_applications を持たない"):
        sort_qa({"qa_log": [{"id": "qa-r5"}]}, "qa-r5", SORTED_AT, tmp_path)


def test_non_object_item_is_rejected(tmp_path):
    state = _state(_app(_card(_order()[0]), "a"))
    _apps(state).append("not-an-object")
    with pytest.raises(TransitionError, match="object 必須"):
        sort_qa(state, "qa-r5", SORTED_AT, tmp_path)


def test_unknown_qa_is_rejected(tmp_path):
    with pytest.raises(TransitionError):
        sort_qa(_state(_app(_card(_order()[0]), "a")), "qa-absent", SORTED_AT, tmp_path)


def test_unavailable_topo_order_is_rejected(tmp_path, monkeypatch):
    refs_mod = _MOD._KNOWLEDGE_REFS
    first, last = _order()[0], _order()[-1]
    monkeypatch.setattr(refs_mod, "_TOPO_FILES", None)
    monkeypatch.setattr(refs_mod, "_KNOWLEDGE_CATALOG", tmp_path / "absent-catalog.json")
    state = _state(_app(_card(last), "z"), _app(_card(first), "a"))
    with pytest.raises(TransitionError, match="C14 の位相順を得られない"):
        sort_qa(state, "qa-r5", SORTED_AT, tmp_path)


def _write(tmp_path: Path, state: dict) -> Path:
    # CLI は読込時に envelope を検査するので、bootstrap の正規 envelope に qa_log を載せる。
    envelope = _MOD.bootstrap_state()
    envelope["qa_log"] = state["qa_log"]
    path = tmp_path / "spec-state.json"
    path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
    return path


def _cli(path: Path, repo_root: Path, out: Path | None = None, sorted_at: str = SORTED_AT) -> int:
    argv = [
        "sort-qa-design-applications", "--state", str(path), "--qa-id", "qa-r5",
        "--sorted-at", sorted_at, "--repo-root", str(repo_root),
    ]
    if out is not None:
        argv += ["--out", str(out)]
    return _MOD.main(argv)


def test_cli_reorders_and_reports(tmp_path, capsys):
    first, last = _order()[0], _order()[-1]
    path = _write(tmp_path, _state(_app(_card(last), "z"), _app(_card(first), "a")))
    assert _cli(path, tmp_path) == 0
    assert json.loads(capsys.readouterr().err.strip().splitlines()[-1]) == {"qa_id": "qa-r5", "reordered": True}
    stored = json.loads(path.read_text(encoding="utf-8"))
    assert [a["principle"] for a in stored["qa_log"][0]["design_applications"]] == ["a", "z"]


def test_cli_no_op_still_writes_out(tmp_path, capsys):
    first, last = _order()[0], _order()[-1]
    path = _write(tmp_path, _state(_app(_card(first), "a"), _app(_card(last), "z")))
    out = tmp_path / "out.json"
    assert _cli(path, tmp_path, out) == 0
    assert json.loads(capsys.readouterr().err.strip().splitlines()[-1])["reordered"] is False
    assert json.loads(out.read_text(encoding="utf-8")) == json.loads(path.read_text(encoding="utf-8"))


def test_cli_returns_1_and_keeps_state_on_rejection(tmp_path, capsys):
    path = _write(tmp_path, _state(_app(f"{CARD_DIR}/no-such-card.md#中核概念", "x")))
    before = path.read_bytes()
    assert _cli(path, tmp_path) == 1
    err = capsys.readouterr().err
    # envelope 不正など別の理由で落ちたのではなく、壊れた参照の拒否で落ちたことまで確かめる。
    assert "TransitionError" in err and "fix-qa-knowledge-ref" in err
    assert path.read_bytes() == before
