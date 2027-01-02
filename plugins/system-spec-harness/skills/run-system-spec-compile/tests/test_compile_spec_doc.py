#!/usr/bin/env python3
# /// script
# name: test-compile-spec-doc
# version: 0.1.0
# purpose: run-system-spec-compile の受入テスト。IN1(validate-coverage-matrix.py + validate-source-citation.py が fixture spec-state/fetched-references に exit0)/OUT1(生成章がカテゴリ×プラットフォームの確定/対象外理由と最新ドキュメント出典を含む)/章 frontmatter の確定マーカー(status:confirmed + spec_cells)を検証する。
# inputs:
#   - argv: pytest 収集 (引数なし)
# outputs:
#   - pytest 結果
#   - exit: 0=PASS / 非0=FAIL
# contexts: [C, E]
# network: false
# write-scope: none (tmp_path のみ)
# dependencies: []
# requires-python: ">=3.9"
# ///
"""run-system-spec-compile acceptance tests (IN1 / OUT1 / 確定マーカー / index 相互参照)。"""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = SKILL_DIR.parents[1]
FIXTURES = SKILL_DIR / "fixtures"
SPEC = FIXTURES / "spec-state.json"
REFS = FIXTURES / "fetched-references.json"
COV_VALIDATOR = PLUGIN_ROOT / "scripts" / "validate-coverage-matrix.py"
CITE_VALIDATOR = PLUGIN_ROOT / "scripts" / "validate-source-citation.py"
KNOWLEDGE_REF_VALIDATOR = PLUGIN_ROOT / "scripts" / "validate-design-knowledge-refs.py"


def _load_mod():
    path = SKILL_DIR / "scripts" / "compile-spec-doc.py"
    spec = importlib.util.spec_from_file_location("compile_spec_doc", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load_mod()


def _spec() -> dict:
    return json.loads(SPEC.read_text(encoding="utf-8"))


def _refs() -> dict:
    return json.loads(REFS.read_text(encoding="utf-8"))


def _run(script: Path, args: list[str]) -> int:
    return subprocess.run(
        [sys.executable, str(script), *args], capture_output=True, text=True
    ).returncode


# --------------------------------------------------------------------------- #
# IN1 (inner, script): 生成直前の spec-state / fetched-references に            #
# validate-coverage-matrix.py と validate-source-citation.py が exit0          #
# --------------------------------------------------------------------------- #
def test_IN1_coverage_matrix_exit0_loop():
    assert SPEC.is_file()
    assert _run(COV_VALIDATOR, ["--matrix", str(SPEC)]) == 0


def test_IN1_coverage_matrix_exit0_require_complete():
    # 生成直前 (最終) は未収集0 が必須。fixture は最終状態を表す。
    assert _run(COV_VALIDATOR, ["--matrix", str(SPEC), "--require-complete"]) == 0


def test_IN1_source_citation_exit0():
    assert REFS.is_file()
    # fixture の evidence_ref は skill 直下からの相対 path なので repo root を skill に置く。
    assert _run(
        CITE_VALIDATOR,
        ["--targets", str(SPEC), "--references", str(REFS), "--repo-root", str(SKILL_DIR)],
    ) == 0


def test_IN1_compile_rejects_dangling_knowledge_ref_after_other_gates_pass(tmp_path):
    """coverage/source-citation のみ緑でも、根拠の無い設計参照は compile しない。"""
    spec = _spec()
    spec["qa_log"][0]["design_applications"] = [
        {
            "knowledge_ref": "definitely-missing-knowledge-card.md#Missing principle",
            "principle": "実在しない原則",
            "applicability": "applied",
            "rationale": "参照先実在ゲートの回帰テスト",
            "tradeoffs": ["実在しない根拠は利用できない"],
        }
    ]
    spec_path = tmp_path / "spec-state.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

    assert _run(COV_VALIDATOR, ["--matrix", str(spec_path), "--require-complete"]) == 0
    assert _run(
        CITE_VALIDATOR,
        ["--targets", str(spec_path), "--references", str(REFS), "--repo-root", str(SKILL_DIR)],
    ) == 0
    assert _run(
        KNOWLEDGE_REF_VALIDATOR,
        ["--matrix", str(spec_path), "--repo-root", str(SKILL_DIR)],
    ) == 1

    out_dir = tmp_path / "system-spec"
    assert mod.main(
        ["compile", "--spec", str(spec_path), "--references", str(REFS), "--out-dir", str(out_dir)]
    ) == 1
    # 書き込みより前に止まり、既存章を半端な状態にしない。
    assert not out_dir.exists()


# --------------------------------------------------------------------------- #
# OUT1 (outer, test): 生成ドキュメントセットがカテゴリ×プラットフォームの        #
# 確定/対象外理由と最新ドキュメント出典を含む                                    #
# --------------------------------------------------------------------------- #
def test_OUT1_docset_has_confirmed_excluded_and_citation():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    # 確定セルの状態が確定章に現れる
    assert "確定" in docset["database.md"]
    # 対象外セルの理由が対象外章に現れる
    assert "対象外" in docset["maintenance-ops.md"]
    assert "保守運用は外部委託のため本仕様の対象外" in docset["maintenance-ops.md"]
    # 最新ドキュメント出典 (source_url + version + 公式発行元) が該当章に現れる
    assert "https://www.postgresql.org/docs/16/" in docset["database.md"]
    assert "16.1" in docset["database.md"]
    assert "PostgreSQL Global Development Group" in docset["database.md"]
    assert "https://react.dev/reference/react" in docset["frontend.md"]
    assert "https://nodejs.org/docs/latest/api/" in docset["backend.md"]


def test_OUT1_mixed_chapter_shows_both_states_and_reason():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    sec = docset["security.md"]
    assert "確定" in sec  # web/mobile/tablet
    assert "対象外" in sec  # desktop-*
    assert "デスクトップ配信対象外" in sec  # 対象外理由


def test_OUT1_every_chapter_has_all_platforms():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    for cat in ("database", "auth", "security", "maintenance-ops"):
        chap = docset[f"{cat}.md"]
        for pf in mod.CANONICAL_PLATFORMS:
            assert f"({pf})" in chap


def test_OUT1_matches_golden_fixtures():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    golden = {
        "00-requirements-definition.md": "expected-00-requirements-definition.md",
        "database.md": "expected-database.md",
        "maintenance-ops.md": "expected-maintenance-ops.md",
        "security.md": "expected-security.md",
        "index.md": "expected-index.md",
    }
    for src, gold in golden.items():
        expected = (FIXTURES / gold).read_text(encoding="utf-8")
        got = docset[src]
        got = got if got.endswith("\n") else got + "\n"
        assert got == expected, f"{src} が golden {gold} と不一致"


def test_confirmed_qa_answers_rendered_into_chapter():
    # 確定セルが参照する qa_log の質問・回答本文が章へ実体描画される (意味層の正本導出)。
    # ポインタ (qa_ref) だけでは C05 意味層評価が成立しないため、本文描画を受入条件にする。
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    qa = {q["id"]: q for q in _spec()["qa_log"]}
    chapter = docset["database.md"]
    assert "## 確定内容 (質疑録)" in chapter
    assert qa["qa-database"]["question"] in chapter
    assert qa["qa-database"]["answer"] in chapter
    # 全対象外カテゴリは確定質疑を持たず、空落ちせず明示する。
    assert "確定セルなし" in docset["maintenance-ops.md"]


def test_doctrine_anchor_section_rendered_per_category():
    # 各カテゴリ章に doctrine anchor (concern authority) が上流指針として反映される (C15)。
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    expectations = {
        "ui-ux.md": "Apple Human Interface Guidelines",
        "database.md": "Google SRE",
        "backend.md": "Clean Architecture",
        "security.md": "OWASP ASVS",
        "infrastructure.md": "Google SRE",
        "maintenance-ops.md": "Google SRE",
    }
    for name, authority in expectations.items():
        assert "## 上流指針 (doctrine anchors)" in docset[name], name
        assert authority in docset[name], f"{name} に {authority} が未反映"


# --------------------------------------------------------------------------- #
# 要件定義書 (上位概念 U1-U9) を最初の章に + serves_goals トレース (要件 C9)     #
# --------------------------------------------------------------------------- #
def test_requirements_definition_is_first_chapter():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    keys = list(docset.keys())
    assert keys[0] == "00-requirements-definition.md"  # 最初の章
    chap = docset["00-requirements-definition.md"]
    fm = _parse_frontmatter(chap)
    assert fm["category"] == "requirements-definition"
    assert fm["status"] == "confirmed"  # foundation.confirmed=true
    # U1-U9 の見出しと上位概念が現れる
    for heading in ("## U1 本質的目的", "## U3 ゴール", "## U9 具体的にやりたいこと"):
        assert heading in chap
    assert "社内の請求・監査業務を単一の Web システムへ統合" in chap
    assert "| G1 |" in chap and "| G2 |" in chap
    assert "## 意思決定支援 (decisions)" in chap
    assert "recommended_pending_confirmation" in chap
    assert "managed-free" in chap
    assert "確認待ち" in chap  # AI推奨はユーザー確認済みとして描画しない


def test_render_decisions_confirmed_shows_user_choice():
    spec = _spec()
    spec["decisions"][0]["status"] = "confirmed"
    spec["decisions"][0]["user_decision"] = {
        "option_id": "managed-free", "confirmed_at": "2026-07-11T01:00:00Z"
    }
    rendered = mod.render_decisions(spec)
    assert "managed-free @ 2026-07-11T01:00:00Z" in rendered


# writer が検証する形 ({id, role?, text} の箇条・object の cost_model・objectives の serves・
# decisions の knowledge_refs) を、dict の repr や欠落なしに読める字面へ描くことを固定する。
def test_bullet_list_renders_foundation_objects_without_repr():
    lines = mod._bullet_list([
        {"id": "SH1", "role": "運用者", "text": "plugin を配る"},
        {"id": "C1", "text": "無料枠で運用する"},
        "旧形の文字列",
    ])
    assert lines == ["- **SH1** (運用者): plugin を配る", "- **C1**: 無料枠で運用する", "- 旧形の文字列"]
    assert not any("{" in line for line in lines)


def test_bullet_list_keeps_extra_keys_instead_of_dropping_them():
    (line,) = mod._bullet_list([{"id": "S1", "text": "導入できる", "measure": ["7日", "3名"]}])
    assert line == "- **S1**: 導入できる [measure=7日、3名]"


def test_format_cost_model_object_and_legacy_string():
    cost = {"category": "free", "amount": 0, "currency": "USD", "billing_period": "monthly", "tco": "運用工数のみ"}
    assert mod._format_cost_model(cost) == "free 0 USD/monthly (TCO: 運用工数のみ)"
    assert mod._format_cost_model({"category": "unknown", "amount": None}) == "unknown 金額未確認"
    assert mod._format_cost_model("従量課金") == "従量課金"
    assert mod._format_cost_model(None) == "-"


def test_render_decisions_shows_cost_object_and_knowledge_refs():
    spec = _spec()
    decision = spec["decisions"][0]
    decision["options"][0]["cost_model"] = {
        "category": "free", "amount": 0, "currency": "USD", "billing_period": "monthly", "tco": "0"
    }
    decision["knowledge_refs"] = ["a/ddd.md#中核概念", "b/secure-by-design.md#中核概念"]
    rendered = mod.render_decisions(spec)
    assert "cost=free 0 USD/monthly (TCO: 0)" in rendered
    assert "`a/ddd.md#中核概念`<br>`b/secure-by-design.md#中核概念` |" in rendered
    assert "{'category'" not in rendered
    # 見出し・区切り・各行の列数が揃う (表が崩れない)。
    table = [line for line in rendered.splitlines() if line.startswith("|")]
    assert len({line.count(" | ") + 1 for line in table if not line.startswith("|---")}) == 1


def test_requirements_definition_objectives_show_serves():
    spec = _spec()
    spec["requirements_foundation"]["objectives"][0]["serves"] = ["G1", "G2"]
    chap = mod.compile_docset(spec, _refs(), sources=mod._ChapterSources())["00-requirements-definition.md"]
    assert "| ID | 目標 | 測定基準 | 資するゴール |" in chap
    assert "| G1, G2 |" in chap


def test_requirements_definition_draft_when_no_foundation():
    spec = _spec()
    del spec["requirements_foundation"]  # 上位概念が無い spec-state でも空落ちさせない
    docset = mod.compile_docset(spec, _refs(), sources=mod._ChapterSources())
    chap = docset["00-requirements-definition.md"]
    fm = _parse_frontmatter(chap)
    assert fm["status"] == "draft"  # 未確定
    assert "(未記入)" in chap  # 空要素は placeholder


def _grounding_section(chap: str) -> str:
    start = chap.index("## 確定の接地根拠 (承認)")
    return chap[start:chap.index("## 意思決定支援 (decisions)", start)]


def test_requirements_definition_grounds_every_u_level_approval():
    """改訂で変えなかった U を接地する前の承認も、現行の承認の後ろに U の順で描く。"""
    spec = _spec()
    spec["approval_log"] = [
        {"id": "appr-001", "note": "初回の U1-U9 を承認した"},
        {"id": "appr-002", "note": "U1 と U3 の改訂を承認した"},
        {"id": "appr-003", "note": "U4 の改訂を承認した"},
    ]
    rf = spec["requirements_foundation"]
    rf["approval_ref"] = "appr-003"
    by_u = {1: "appr-002", 2: "appr-001", 3: "appr-002", 4: "appr-003", 9: "appr-001"}
    rf["effective_source_refs"] = {
        f"U{n}": {"qa_ref": f"qa-foundation-u{n}", "approval_ref": ref} for n, ref in by_u.items()
    }
    assert mod.foundation_approval_refs(rf) == ["appr-003", "appr-002", "appr-001"]
    section = _grounding_section(mod.compile_docset(spec, _refs(), sources=mod._ChapterSources())["00-requirements-definition.md"])
    heads = [line for line in section.splitlines() if line.startswith("### 承認: ")]
    assert heads == ["### 承認: `appr-003`", "### 承認: `appr-002`", "### 承認: `appr-001`"]
    assert "初回の U1-U9 を承認した" in section


def _blocks_under(section: str, approval_id: str) -> list[str]:
    """承認節 1 つの下にある `####` 見出しを順に返す。"""
    body = section.split(f"### 承認: `{approval_id}`", 1)[1].split("\n### ", 1)[0]
    return [line for line in body.splitlines() if line.startswith("#### ")]


def test_requirements_definition_groups_u_evidence_under_its_own_approval():
    """各承認の下に、その承認で確定した U の根拠質疑を並べる。

    名指し (本文の文字列照合) だけだと、前の承認の値を据え置いたと書いた質疑が前の承認の下に並び、
    承認の実体である質疑が自分の承認の下に現れない。束縛で描いた質疑は同じ承認の下で重ねない。
    """
    spec = _spec()
    spec["approval_log"] = [
        {"id": "appr-001", "note": "初回の承認"},
        {"id": "appr-002", "note": "改訂の承認"},
    ]
    spec["qa_log"] += [
        {"id": "qa-u1-new", "question": "U1 の改訂を承認するか", "answer": "承認する",
         "provenance": "U1 以外は appr-001 の値のまま"},
        {"id": "qa-u2-old", "question": "U2 と U3 を確定するか", "answer": "ok"},
    ]
    rf = spec["requirements_foundation"]
    rf["approval_ref"] = "appr-002"
    rf["effective_source_refs"] = {
        "U1": {"qa_ref": "qa-u1-new", "approval_ref": "appr-002"},
        "U2": {"qa_ref": "qa-u2-old", "approval_ref": "appr-001"},
        "U3": {"qa_ref": "qa-u2-old", "approval_ref": "appr-001"},
    }
    assert mod.foundation_bound_qa(rf) == {
        "appr-002": [("qa-u1-new", ["U1"])],
        "appr-001": [("qa-u2-old", ["U2", "U3"])],
    }
    section = _grounding_section(mod.compile_docset(spec, _refs(), sources=mod._ChapterSources())["00-requirements-definition.md"])
    assert _blocks_under(section, "appr-002") == ["#### この承認で確定した U1 の根拠質疑: `qa-u1-new`"]
    # qa-u1-new は本文で appr-001 を名指ししているので、appr-001 の下には名指しとして残る
    assert _blocks_under(section, "appr-001") == [
        "#### この承認で確定した U2・U3 の根拠質疑: `qa-u2-old`",
        "#### この承認を名指ししている質疑: `qa-u1-new`",
    ]


def test_requirements_definition_marks_missing_bound_qa():
    spec = _spec()
    spec["approval_log"] = [{"id": "appr-001", "note": "初回の承認"}]
    rf = spec["requirements_foundation"]
    rf["approval_ref"] = "appr-001"
    rf["effective_source_refs"] = {"U1": {"qa_ref": "qa-gone", "approval_ref": "appr-001"}}
    section = _grounding_section(mod.compile_docset(spec, _refs(), sources=mod._ChapterSources())["00-requirements-definition.md"])
    assert "`qa-gone` — **参照先が qa_log に存在しない**" in section


def test_foundation_approval_refs_ignores_malformed_bindings():
    assert mod.foundation_approval_refs({}) == []
    rf = {
        "approval_ref": "",
        "effective_source_refs": {"U1": "appr-x", "U2": {"approval_ref": None}, "U3": {"approval_ref": "appr-1"}},
    }
    assert mod.foundation_approval_refs(rf) == ["appr-1"]
    assert mod.foundation_approval_refs({"approval_ref": "appr-2", "effective_source_refs": []}) == ["appr-2"]


def test_chapter_frontmatter_has_serves_goals():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    # 確定セルの serves_goals がカテゴリ章 frontmatter へ集約される
    assert _parse_frontmatter(docset["database.md"])["serves_goals"] == "[G1]"
    assert _parse_frontmatter(docset["ui-ux.md"])["serves_goals"] == "[G2]"
    assert _parse_frontmatter(docset["backend.md"])["serves_goals"] == "[G1, G2]"
    # 全セル対象外の章は serves_goals 空
    assert _parse_frontmatter(docset["maintenance-ops.md"])["serves_goals"] == "[]"


def test_chapter_serves_goals_aggregates_union_dedup():
    spec = _spec()
    # 同一カテゴリの複数セルに重複含む serves_goals を付与 → 和集合・順序保持・重複除去
    spec["matrix"]["database"]["mobile"]["serves_goals"] = ["G2", "G1"]
    assert mod.chapter_serves_goals(spec, "database") == ["G1", "G2"]
    assert mod.chapter_serves_goals(spec, "maintenance-ops") == []


def test_index_references_requirements_definition_first():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    index = docset["index.md"]
    assert "[要件定義書](./00-requirements-definition.md)" in index
    # 章一覧テーブルより前 (先頭) に要件定義書節が来る
    assert index.index("要件定義書 (上位概念・憲法)") < index.index("## 章一覧と集約状態")
    # index の章一覧に serves_goals 列 (資するゴール) が現れる
    assert "資するゴール" in index


def test_foundation_status_helper():
    assert mod.foundation_status({"requirements_foundation": {"confirmed": True}}) == "confirmed"
    assert mod.foundation_status({"requirements_foundation": {"confirmed": False}}) == "draft"
    assert mod.foundation_status({}) == "draft"  # 不在も draft
    assert mod.requirements_foundation({"requirements_foundation": [1]}) == {}  # 非 dict は空


# --------------------------------------------------------------------------- #
# 章 frontmatter の確定マーカー (status:confirmed + spec_cells + category)      #
# --------------------------------------------------------------------------- #
def _parse_frontmatter(text: str) -> dict:
    assert text.startswith("---")
    fm_block = text.split("---", 2)[1]
    fm: dict = {}
    for line in fm_block.splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip()
    return fm


def test_confirmed_chapter_has_status_and_spec_cells():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    fm = _parse_frontmatter(docset["database.md"])
    assert fm["status"] == "confirmed"
    assert fm["category"] == "database"
    assert fm["spec_cells"].startswith("[database.web")
    # spec_cells は 6 platform の対応セル id を持つ
    for pf in mod.CANONICAL_PLATFORMS:
        assert f"database.{pf}" in fm["spec_cells"]


def test_excluded_chapter_is_confirmed_terminal():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    fm = _parse_frontmatter(docset["maintenance-ops.md"])
    # 全セル対象外 = 終端カテゴリ → confirmed (章凍結)
    assert fm["status"] == "confirmed"
    assert fm["aggregate"] == "対象外"


def test_spec_cell_ids_and_status_helpers():
    spec = _spec()
    assert mod.spec_cell_ids(spec, "database") == [
        f"database.{pf}" for pf in mod.CANONICAL_PLATFORMS
    ]
    assert mod.chapter_status("確定") == "confirmed"
    assert mod.chapter_status("対象外") == "confirmed"
    assert mod.chapter_status("収集中") == "draft"
    assert mod.chapter_status("未着手") == "draft"


# --------------------------------------------------------------------------- #
# draft 章 (進行中カテゴリ) の描画: 未収集/収集中 は confirmed マーカーを持たない  #
# --------------------------------------------------------------------------- #
def _draft_spec() -> dict:
    """web=確定 / mobile=未収集 の混在で aggregate=収集中 になる合成 spec。"""
    spec = _spec()
    row = spec["matrix"]["database"]
    row["mobile"] = {"state": "未収集"}
    # category_aggregate は render では再導出されるため宣言値に依存しない
    return spec


def test_draft_chapter_status_is_draft():
    spec = _draft_spec()
    assert mod.category_aggregate(spec, "database") == "収集中"
    chap = mod.render_chapter(spec, "database", {}, sources=mod._ChapterSources())
    fm = _parse_frontmatter(chap)
    assert fm["status"] == "draft"
    assert fm["aggregate"] == "収集中"
    # 収集中セルは状態表に「未収集」と「収集中 (未確定)」根拠を持つ
    assert "未収集" in chap
    assert "収集中 (未確定)" in chap


def test_render_state_table_missing_cell():
    spec = _spec()
    del spec["matrix"]["database"]["mobile"]  # platform 行欠落
    table = mod.render_state_table(spec, "database")
    assert "モバイル (mobile) | 未収集 | —" in table


# --------------------------------------------------------------------------- #
# derive_aggregate 真理値表 (validator と SSOT 整合)                            #
# --------------------------------------------------------------------------- #
def test_derive_aggregate_truth_table():
    assert mod.derive_aggregate([]) == "未着手"
    assert mod.derive_aggregate(["未収集", "未収集"]) == "未着手"
    assert mod.derive_aggregate(["対象外", "対象外"]) == "対象外"
    assert mod.derive_aggregate(["確定", "未収集"]) == "収集中"
    assert mod.derive_aggregate(["確定", "対象外"]) == "確定"


# --------------------------------------------------------------------------- #
# 出典記録の章割り当て (assigned / unassigned)                                  #
# --------------------------------------------------------------------------- #
def test_references_by_category_assigned():
    by_cat, unassigned = mod.references_by_category(_spec(), _refs())
    assert [r["target_id"] for r in by_cat["database"]] == ["postgres"]
    assert [r["target_id"] for r in by_cat["frontend"]] == ["react"]
    assert unassigned == []


def test_references_unassigned_go_to_index():
    spec = _spec()
    # category を持たない target を追加し、その参照を未割当にする
    spec["targets"].append({"target_id": "orphan-lib"})
    refs = _refs()
    refs["references"].append(
        {
            "target_id": "orphan-lib",
            "source_url": "https://example.com/docs",
            "official_host": "example.com",
            "official_publisher": "Example",
            "version": "1.0",
            "retrieved_at": "2026-07-11T00:00:00Z",
            "latest_checked_at": "2026-07-11T00:00:00Z",
        }
    )
    by_cat, unassigned = mod.references_by_category(spec, refs)
    assert [r["target_id"] for r in unassigned] == ["orphan-lib"]
    index = mod.render_index(spec, by_cat, unassigned)
    assert "https://example.com/docs" in index  # 未割当参照が index 全体出典へ


def test_references_also_categories_appear_in_each_declared_chapter():
    """also_categories で宣言した章にも、主たる章と同じ出典の行が載る。

    category を 1 つしか持てないと、同じ公式文書を根拠にした別の章の判断を章から
    出典へ辿れなかった。宣言の無い章 (ここでは auth) へは載せない。
    """
    spec = _spec()
    for t in spec["targets"]:
        if t["target_id"] == "postgres":
            t["also_categories"] = ["backend", "infrastructure"]
    refs = _refs()
    pg_url = next(r["source_url"] for r in refs["references"] if r["target_id"] == "postgres")
    assert mod._target_category_map(spec)["postgres"] == ["database", "backend", "infrastructure"]
    by_cat, unassigned = mod.references_by_category(spec, refs)
    assert [r["target_id"] for r in by_cat["database"]] == ["postgres"]
    # 章内の並びは fetched-references の記録順 (決定論)。主章か宣言章かで並べ替えない。
    assert [r["target_id"] for r in by_cat["backend"]] == ["postgres", "nodejs"]
    assert [r["target_id"] for r in by_cat["infrastructure"]] == ["postgres"]
    assert "auth" not in by_cat
    assert unassigned == []
    docset = mod.compile_docset(spec, refs, sources=mod._ChapterSources())
    for chapter in ("database.md", "backend.md", "infrastructure.md"):
        citations = docset[chapter].split("## 最新ドキュメント出典", 1)[1]
        assert pg_url in citations, chapter
    assert pg_url not in docset["auth.md"].split("## 最新ドキュメント出典", 1)[1]


def test_ref_host_fallback_from_url():
    ref = {"source_url": "https://fallback.example/x", "version": "1"}
    assert mod._ref_host(ref) == "fallback.example"
    assert mod._ref_version({"last_updated": "2026-01-01"}) == "2026-01-01"
    assert mod._ref_version({}) == "-"


# --------------------------------------------------------------------------- #
# index 相互参照 (R3-crosslink)                                                 #
# --------------------------------------------------------------------------- #
def test_index_crosslinks_all_chapters_and_aggregates():
    docset = mod.compile_docset(_spec(), _refs(), sources=mod._ChapterSources())
    index = docset["index.md"]
    for cat in mod._category_ids(_spec()):
        assert f"[{cat}.md](./{cat}.md)" in index  # 各章へのリンク
    # 集約状態 4 値の語彙が index に現れる
    for label in ("未着手", "収集中", "確定", "対象外"):
        assert label in index
    # サマリに対象外カテゴリが列挙される
    assert "maintenance-ops" in index


# --------------------------------------------------------------------------- #
# 入力契約違反 (CompileError)                                                   #
# --------------------------------------------------------------------------- #
def test_compile_error_on_missing_categories():
    bad = {"platforms": [], "matrix": {}}
    with pytest.raises(mod.CompileError):
        mod.compile_docset(bad, {"references": []}, sources=mod._ChapterSources())


def test_compile_error_on_missing_row():
    spec = _spec()
    del spec["matrix"]["database"]
    with pytest.raises(mod.CompileError):
        mod.compile_docset(spec, _refs(), sources=mod._ChapterSources())


def test_references_not_a_list():
    with pytest.raises(mod.CompileError):
        mod.references_by_category(_spec(), {"references": "nope"})


def test_category_label_fallback():
    assert mod.category_label({"categories": []}, "unknown") == "unknown"


def test_render_design_refs_non_canonical_not_empty():
    # 非正準カテゴリでも空落ちせず、SSOT (resource-map) への汎用ポインタを必ず添える (A-1)。
    out = mod.render_design_refs("no-such-category", sources=mod._ChapterSources())
    assert "割り当てた設計知識参照なし" not in out
    assert "resource-map.yaml" in out
    assert "resource-map 未定義" in out


def test_render_design_knowledge_contains_deep_meaning_not_only_pointer():
    rendered = mod.render_design_refs("database", _spec(), sources=mod._ChapterSources())
    for heading in (
        "#### 目的",
        "#### 解決する問題",
        "#### 適用条件",
        "#### 非適用条件",
        "#### トレードオフ・失敗モード",
        "#### goalへの寄与",
    ):
        assert heading in rendered
    assert "businessの重要なruleと用語" in rendered
    assert rendered.count("ref-system-design-knowledge/references/ddd.md") == 1


def test_render_deepened_project_candidate_into_goal_related_chapter():
    spec = _spec()
    spec["knowledge_candidates"] = [
        {
            "id": "offline-first-conflict-resolution",
            "topic": "offline-first conflict resolution",
            "status": "deepened",
            "problem": "オフライン更新競合",
            "serves_goals": ["G1"],
            "source_refs": [],
            "card": {
                "purpose": "更新損失を防ぐ",
                "problems": ["最終書込優先で更新が消える"],
                "applies_when": ["複数端末が切断中に更新する"],
                "does_not_apply_when": ["単一writerで常時接続する"],
                "tradeoffs": ["同期メタデータが増える"],
                "failure_modes": ["競合を黙って上書きする"],
                "goal_contribution": ["G1の継続利用に寄与する"],
            },
        }
    ]
    rendered = mod.render_design_refs("database", spec, sources=mod._ChapterSources())
    assert "project candidate: `offline-first-conflict-resolution` (`deepened`)" in rendered
    assert "単一writerで常時接続する" in rendered
    assert "G1の継続利用に寄与する" in rendered


def test_category_design_refs_derived_from_resource_map():
    # SSOT = resource-map.yaml の read_when。ハードコード写像のドリフトが無いことを検証 (A-1)。
    # database の read_when は ddd と cloud-architecture-patterns (データ配置=blob offloading と
    # 跨ぎ書込みの整合性境界)。clean-architecture は backend/frontend 対応 → 混入しない。
    assert mod.category_design_refs("database", sources=mod._ChapterSources()) == ["ddd.md", "cloud-architecture-patterns.md"]
    assert "clean-architecture.md" not in mod.category_design_refs("database", sources=mod._ChapterSources())
    # backend は read_when に "backend" を含む 3 ファイルを、知識グラフの topo_order
    # (C14: ddd → clean-architecture → api-design-patterns) で並べて導出する。
    # resource-map の出現順 (clean-architecture, api-design-patterns, ddd) ではない。
    assert mod.category_design_refs("backend", sources=mod._ChapterSources()) == [
        "ddd.md",
        "clean-architecture.md",
        "api-design-patterns.md",
    ]
    assert mod.category_design_refs("security", sources=mod._ChapterSources()) == ["secure-by-design.md"]
    assert mod.category_design_refs("maintenance-ops", sources=mod._ChapterSources()) == ["clean-code.md"]
    # ui-ux / frontend は information-design.md を引く。C01 SKILL.md feedback-contract
    # 「情報優先度の責務境界」が『C03 は原理カードの注入まで自動で効く』と主張する根拠が
    # ここなので、read_when 側が緩んで写像が落ちたら doc の主張が黙って嘘になる。
    # ui-ux は適合水準/回復導線 (usability-accessibility) を前提に置き、information-design が
    # それに depends_on するので topo_order で後ろに来る。
    assert mod.category_design_refs("ui-ux", sources=mod._ChapterSources()) == [
        "usability-accessibility.md",
        "information-design.md",
    ]
    assert mod.category_design_refs("frontend", sources=mod._ChapterSources()) == [
        "clean-architecture.md",
        "information-design.md",
    ]
    # 非正準カテゴリは無マッチ (空) → render 側が汎用ポインタへ倒す。
    assert mod.category_design_refs("no-such-category", sources=mod._ChapterSources()) == []


# --------------------------------------------------------------------------- #
# CLI (compile) の網羅                                                          #
# --------------------------------------------------------------------------- #
def test_cli_compile_writes_docset(tmp_path):
    out_dir = tmp_path / "system-spec"
    rc = mod.main(
        ["compile", "--spec", str(SPEC), "--references", str(REFS), "--out-dir", str(out_dir)]
    )
    assert rc == 0
    assert (out_dir / "index.md").is_file()
    assert (out_dir / "database.md").is_file()
    receipt = json.loads((out_dir / "compile-provenance.json").read_text(encoding="utf-8"))
    import hashlib
    assert receipt["source_version"] == mod.source_version(sources=mod._ChapterSources())
    assert receipt["artifacts"]["database.md"] == hashlib.sha256((out_dir / "database.md").read_bytes()).hexdigest()
    # 生成章 frontmatter に確定マーカー
    fm = _parse_frontmatter((out_dir / "database.md").read_text(encoding="utf-8"))
    assert fm["status"] == "confirmed"


def test_cli_compile_matches_golden(tmp_path):
    out_dir = tmp_path / "system-spec"
    assert mod.main(["compile", "--spec", str(SPEC), "--references", str(REFS), "--out-dir", str(out_dir)]) == 0
    got = (out_dir / "index.md").read_text(encoding="utf-8")
    assert got == (FIXTURES / "expected-index.md").read_text(encoding="utf-8")


def test_cli_bad_spec_returns_1(tmp_path):
    missing = tmp_path / "nope.json"
    rc = mod.main(["compile", "--spec", str(missing), "--references", str(REFS), "--out-dir", str(tmp_path / "o")])
    assert rc == 1


def test_cli_compile_error_returns_1(tmp_path):
    bad_spec = tmp_path / "bad.json"
    bad_spec.write_text(json.dumps({"platforms": [], "matrix": {}}), encoding="utf-8")
    rc = mod.main(["compile", "--spec", str(bad_spec), "--references", str(REFS), "--out-dir", str(tmp_path / "o")])
    assert rc == 1


def test_write_docset_creates_files(tmp_path):
    docset = {"a.md": "hello", "index.md": "idx\n"}
    written = mod.write_docset(docset, tmp_path / "out")
    assert len(written) == 2
    assert (tmp_path / "out" / "a.md").read_text(encoding="utf-8") == "hello\n"


def test_load_json_roundtrip(tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"k": 1}), encoding="utf-8")
    assert mod.load_json(str(p)) == {"k": 1}


# --------------------------------------------------------------------------- #
# 逐語を章の構造にしない範囲と、旧 compile が漏らした見出しの片付け               #
# --------------------------------------------------------------------------- #
LEAKY_ANSWER = "主たる答の本文\n### U9 具体的にやりたいこと\n漏れる答の続き"
LEAKED = "### U9 具体的にやりたいこと"
FOUNDATION_LEAKS = {"### ゴールの補足", "### やりたいことの補足", "### 問の補足"}


def _outside_headings(text: str) -> set[str]:
    """フェンスの外にある見出し行 (strip 済み)。"""
    lines = text.split("\n")
    return {
        line.strip()
        for line, fenced in zip(lines, mod._fence_mask(lines))
        if not fenced and mod._HEADING_LINE.match(line)
    }


def _compile_to(tmp_path: Path, spec: dict) -> tuple[int, Path]:
    spec_path = tmp_path / "spec-state.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    out_dir = tmp_path / "docs"
    rc = mod.main(["compile", "--spec", str(spec_path), "--references", str(REFS), "--out-dir", str(out_dir)])
    return rc, out_dir


def _structured_foundation_spec() -> dict:
    """To-Be / Delta の箇条に入る逐語 (ゴール・やりたいこと・意思決定の問) が見出しを含む spec。"""
    spec = _spec()
    rf = spec["requirements_foundation"]
    rf["goals"][0]["text"] = "請求データを統合する\n### ゴールの補足\nゴールの補足の本文"
    rf["concrete_intents"][0]["text"] = "請求データを日次でバックアップする\n### やりたいことの補足\nやりたいことの補足の本文"
    spec["decisions"][0].update(
        status="confirmed",
        serves_goals=["G1"],
        user_decision={"option_id": "managed-free"},
        question="認証基盤をどちらにするか\n### 問の補足\n問の補足の本文",
    )
    return spec


@pytest.mark.parametrize(
    ("ref", "rendered_line"),
    [
        ("qa-after", "- 裏付け質疑 `qa-after` — 本章の上掲に既出"),
        ("qa-gone", "- **裏付け質疑** `qa-gone` — **参照先が qa_log に存在しない**"),
    ],
)
def test_cli_cleans_a_leak_followed_by_a_reference_line_that_is_no_longer_drawn(
    tmp_path, monkeypatch, ref, rendered_line
):
    # 旧 compile は漏れる答を生で流し込んだ。その答が 2 番目の platform の主根拠で、直後に
    # compile が参照の行 (上掲に既出 / 参照先が存在しない) を描くと、漏れた見出しの直下に
    # その行が並ぶ。参照を外した再 compile では、その行はどこにも描かれない。参照の行も
    # spec-state から導ける行なので、漏れとして片付き、rc=0 で通る。
    spec = _spec()
    spec["qa_log"] += [
        {"id": "qa-leaky", "question": "漏れる答を持つ問", "answer": LEAKY_ANSWER},
        {"id": "qa-after", "question": "後続の問", "answer": "後続の答の本文"},
    ]
    row = spec["matrix"]["security"]
    row["web"]["qa_refs"] = ["qa-security", "qa-after"]
    row["mobile"] = {"state": "確定", "qa_ref": "qa-leaky", "qa_refs": ["qa-leaky", ref]}
    with monkeypatch.context() as m:
        m.setattr(mod, "_has_structure", lambda value: False)
        rc, out_dir = _compile_to(tmp_path, spec)
    assert rc == 0
    old = (out_dir / "security.md").read_text(encoding="utf-8")
    assert LEAKED in _outside_headings(old)
    assert rendered_line in old.split(LEAKED, 1)[1].split("\n#", 1)[0]

    row["mobile"]["qa_refs"] = ["qa-leaky"]
    rc, out_dir = _compile_to(tmp_path, spec)
    assert rc == 0
    new = (out_dir / "security.md").read_text(encoding="utf-8")
    assert LEAKED not in _outside_headings(new)
    assert rendered_line not in new
    assert "漏れる答の続き" in new


def test_human_section_quoting_another_verbatim_line_fails_closed(tmp_path, capsys):
    # 人が逐語と同じ字面の見出しで節を書き、本文を別の qa の答の 1 行の引用だけにした。
    # 行ごとに spec-state と照らすだけだと漏れと判定され、見出しごと黙って消えていた。
    # 直下が漏れの形 (同じ逐語の続き) ではないので、消失として止まり、章は変わらない。
    spec = _spec()
    spec["qa_log"] += [
        {"id": "qa-leaky", "question": "漏れる答を持つ問", "answer": "主の答の本文\n### 補足\n逐語の補足"},
        {"id": "qa-after", "question": "後続の問", "answer": "後続の答の本文"},
    ]
    spec["matrix"]["security"]["mobile"] = {
        "state": "確定",
        "qa_ref": "qa-leaky",
        "qa_refs": ["qa-leaky", "qa-after"],
    }
    rc, out_dir = _compile_to(tmp_path, spec)
    assert rc == 0
    chapter = out_dir / "security.md"
    edited = chapter.read_text(encoding="utf-8") + "\n### 補足\n\n後続の答の本文\n"
    chapter.write_text(edited, encoding="utf-8")
    capsys.readouterr()

    rc, _ = _compile_to(tmp_path, spec)
    assert rc == 1
    assert chapter.read_text(encoding="utf-8") == edited
    err = capsys.readouterr().err
    assert "### 補足" in err
    assert "旧 compile が漏らした見出しなら" in err


def test_to_be_delta_and_state_table_keep_verbatim_out_of_the_chapter_structure():
    spec = _structured_foundation_spec()
    spec["requirements_foundation"]["objectives"][0].update(
        serves=["G1"], text="請求漏れ検知を自動化する\n### 目標の補足 | x"
    )
    spec["matrix"]["security"]["desktop-windows"]["reason"] = "理由の 1 行目\n### 理由の補足 | x"
    to_be = mod.render_to_be_delta(spec, "security")
    table = mod.render_state_table(spec, "security")

    assert _outside_headings(to_be) == {
        "## To-Be / Delta",
        "### 到達すべき状態 (To-Be)",
        "### 受入条件 (Delta の判定点)",
        "### 本章がかなえる具体的やりたいこと (U9)",
        "### 本章に効く確定意思決定",
    }
    assert _outside_headings(table) == {"## カテゴリ別収集状態"}
    assert "- **G1**: 下のフェンス内の逐語" in to_be
    assert "  - 採択: 無料枠のあるmanaged認証 (`managed-free`)" in to_be
    # 表のセルは改行を <br> に、| を \| にして 1 行に収める。
    assert "| O1 | 請求漏れ検知を自動化する<br>### 目標の補足 \\| x | 請求漏れ 月次0件 |" in to_be.split("\n")
    rows = [line for line in table.split("\n") if "(desktop-windows)" in line]
    assert len(rows) == 1
    assert rows[0].endswith("| 対象外 | 理由: 理由の 1 行目<br>### 理由の補足 \\| x |")
    # 構造を持たない逐語は従来どおりの 1 行で描く。
    assert mod._bullet_verbatim("- **G2**:", "単行の文面") == ["- **G2**: 単行の文面"]


def test_cli_cleans_headings_leaked_from_to_be_delta_verbatim(tmp_path, monkeypatch):
    # 旧 compile は To-Be / Delta の箇条へ逐語を生で入れたので、逐語の行頭 ### が章の
    # 見出しとして残っている。再 compile はそれを逐語の漏れとして片付ける。
    spec = _structured_foundation_spec()
    with monkeypatch.context() as m:
        m.setattr(mod, "_bullet_verbatim", lambda label, value: [f"{label} {value}"])
        rc, out_dir = _compile_to(tmp_path, spec)
    assert rc == 0
    assert FOUNDATION_LEAKS <= _outside_headings((out_dir / "security.md").read_text(encoding="utf-8"))

    rc, out_dir = _compile_to(tmp_path, spec)
    assert rc == 0
    new = (out_dir / "security.md").read_text(encoding="utf-8")
    assert not FOUNDATION_LEAKS & _outside_headings(new)
    assert "問の補足の本文" in new


def test_doctrine_application_cell_shows_basis():
    # 上流指針表の反映列は、記述の根拠の性質を併記する。推定 (agent-inference) の記述が
    # 確定内容のように読めると、利用者が確認していない主張が章の確定内容に紛れる。
    spec = {
        "doctrine_applications": {
            "security": {
                "security": {
                    "text": "鍵は wrangler secret に置く",
                    "recorded_at": "2026-10-05T00:00:00Z",
                    "basis": "agent-inference",
                }
            }
        }
    }
    rendered = mod.render_doctrine_anchors("security", spec, sources=mod._ChapterSources())
    row = next(line for line in rendered.splitlines() if line.startswith("| security |"))
    assert "鍵は wrangler secret に置く (根拠の性質: アシスタントの推定" in row
    assert mod.DOCTRINE_BLANK_LEGEND not in rendered


def test_carry_prose_drops_stale_generated_doctrine_legend():
    # 空欄だった版の章を、全行を埋めた後に再 compile しても「未記入」の凡例が残らない。
    # 凡例は compile 自身の条件付き出力で、手書き注記ではないので引き継がない。
    old_body = "| a | b |\n|---|---|\n| x | **未記入** |\n\n" + mod.DOCTRINE_BLANK_LEGEND
    new_body = "| a | b |\n|---|---|\n| x | 記述 |"
    assert mod._carry_prose(new_body, old_body) == new_body
    # 手書きの引用注記は従来どおり引き継ぐ。
    hand = "> 手で足した但し書き"
    assert hand in mod._carry_prose(new_body, old_body + "\n" + hand)
