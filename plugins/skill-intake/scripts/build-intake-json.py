#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: build-intake-json
# purpose: context と各 phase の成果物を検査して v2 の intake.json を組み立てる
# inputs: 成果物ディレクトリと任意の --context、--revision、--check
# outputs: intake.json または差し戻し理由
# contexts: [C, E]
# network: false
# write-scope: 成果物ディレクトリの intake.json と置き換え用の一時ファイル
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""Build the v2 intake.json (references/intake.schema.json) from context.json.

Usage:
    python3 build-intake-json.py <output_dir> [--revision] [--context <context.json>] [--check]

Phase 9 が render-intake-final.py で intake-final.md を書き、intake.md へ写した後に 1 回だけ呼ぶ。
run-intake-revise は昇格の再生成で --revision を付けて呼ぶ。
入力 (--context を除き <output_dir> から読む):
  - context.json   … Phase 9 が組み立てた context (intake-final-schema.json の形。render と同じ正本)。
                     --context で別の path を読む (改訂候補を公開前に確かめるとき)
  - interview.json … Phase 4。§6.procedure の写し元と、SKIP 印の照合 (cross-field rule) に使う
  - purpose.json   … Phase 5。§3 の techniques_used の写し元と、true_purpose の照合に使う
  - summary.json   … Phase 8。approval_status=approved のときだけ §0.state を gate_a_approved にする
  - intake-request.json … あれば Phase 1 の起動時の Notion 出力先の指定。context の notion_target が
                     source-map の規則 (page の指定→update でその page / 指定なし→create-explicit) に合うかを見る
  - intake.json    … あれば前回の build の結果 (改訂のとき)。notion_target が変わっていないかを見る

context の各値を v2 の 12 章へ決まった規則で写す (LLM を使わない)。写せない値・phase 成果物と
食い違う値があれば、推測で埋めずに何も書かず exit 1 で止め、stderr に retry_phase 付きの理由を出す。
source-map で derived の項目 (executive_summary.true_purpose・meta.status・notion_db_properties の
決まった規則で写す列) も、組み立て済みの context から決まる値と照らす。
書く前に、組み立てた結果を intake.schema.json と x-cross-field-rules で検査する。
validation は PENDING で置き、検査の結果は record-finalize-gates.py が書き戻す。

--revision: Gate R で承認した改訂の context を正本として写す。目的文 (true_purpose・
  underlying_motivation) は改訂で言い直せるので Phase 5 の purpose.json と照らさず、今の
  question-bank.md に対する skipped_duplicates の数え直しもしない (元の run が --apply した後は
  数が変わる)。§3 の techniques_used は P5 で実際に使った技法の履歴なので改訂でも書き換えず、
  techniques_used_str が purpose.json の techniques_used と順序まで同じでなければ retry_phase=P5 で
  止める (技法を変えるなら P5 をやり直して purpose.json を更新する)。ほかの検査はすべて同じ。
--check: 検査だけ行い、intake.json を書かない。

exit: 0 = 成功 / 1 = 入力の欠けか写せない値 (何も書かない) / 2 = 使い方の誤り、同梱スキーマの不備
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from _vendor import activate as _activate_vendor  # noqa: E402

_activate_vendor()
import _jsonschema_compat as jsonschema  # noqa: E402
from enforce_visualization_rules import enforce  # noqa: E402
from notion_config import canonical_notion_id  # noqa: E402
from validate_intake_schema import _check_cross_field_rules  # noqa: E402
import update_question_bank as _qb  # noqa: E402

PLUGIN_ROOT = SCRIPT_DIR.parent
SCHEMA_PATH = PLUGIN_ROOT / "references" / "intake.schema.json"
SOURCE_OF_TRUTH = "plugins/skill-intake/references/section_canonical_map.json"
SKIP_MARKER = "skip:needs_excavation=false"

AXIS_IDS = {
    "出力先": "output_to",
    "情報源": "input_from",
    "共有相手": "share_target",
    "真の課題": "real_problem",
    "ナレッジ資産": "knowledge_asset",
}
# context の handoff.recommended_mode → v2 の mode。v2 に human-review は無く standard に寄せる
# (convert_v1_to_v2_context.py の逆向き。あちらは v2 standard → context の human-review)。
MODE_TO_V2 = {"fast-track": "fast-track", "standard": "standard",
              "human-review": "standard", "draft-only": "draft-only"}
# context の executive_summary.handoff_mode は recommended_mode から決まる (source-map)。
MODE_TO_ES = {"fast-track": "fast-track", "standard": "human-review",
              "human-review": "human-review", "draft-only": "draft-only"}
DEPTH_TO_V2 = {"light": "shallow", "standard": "standard", "detailed": "detailed"}
CONFIDENCE_TO_V2 = {"low": "low", "medium": "mid", "high": "high"}
UPDATE_TO_V2 = {"daily": "daily", "weekly": "weekly", "monthly": "monthly", "on-demand": "event"}
KIND_BY_HEADER = (
    ("flowchart", "flowchart"),
    ("graph", "flowchart"),
    ("sequenceDiagram", "sequence"),
    ("mindmap", "mindmap"),
    ("quadrantChart", "quadrant"),
    ("journey", "journey"),
)
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")
# source-map \u306E derived \u306E\u898F\u5247\u3067\u6C7A\u307E\u308B\u5024 (_check_derived \u304C\u7167\u3089\u3059)\u3002
GATE_A_STATUS = "Gate A\u627F\u8A8D\u6E08\u307F"
DEFAULT_WORKFLOW = "A\u5358\u4F53"  # section_canonical_map.json \u306E workflow_pattern \u306E\u65E2\u5B9A\u5024
TIER_TO_JA = {"novice": "\u521D\u7D1A", "intermediate": "\u4E2D\u7D1A", "expert": "\u4E0A\u7D1A"}
# Notion DB \u306E\u56FA\u5B9A\u5217\u3002\u540C\u3058 title \u306E options.groups \u3067\u63A1\u7528\u3057\u305F\u9078\u629E\u80A2\u306E "<id> <label>" \u3092\u5165\u308C\u308B
OPTION_PROPERTIES = ("\u30C6\u30FC\u30DE\u62BD\u51FA", "\u8CAC\u52D9\u5883\u754C", "\u914D\u4FE1\u30BF\u30A4\u30DF\u30F3\u30B0")
DEEP_CANDIDATE_IDS = ("D1", "D2", "D3")  # intake.schema.json の $defs/assumption_challenger

# §11 の各ファイルを作る部品。run-skill-intake の各 phase の出力と、
# references/intake-final-source-map.yaml の owner_skill / subagent を同じ値にする
# (tests/test_build_intake_json.py が source-map との食い違いを検査する)。
PRODUCERS: dict[str, tuple[str, str]] = {
    "intake-request.json": ("generator_component", "skill:run-skill-intake"),
    "kickoff.json": ("generator_component", "skill:run-intake-kickoff"),
    "assumption.json": ("generator_subagent", "skill-intake-assumption-challenger"),
    "profile.json": ("generator_subagent", "skill-intake-user-profiler"),
    "sheet.md": ("generator_component", "skill:run-intake-interview"),
    "interview.json": ("generator_component", "skill:run-intake-interview"),
    "purpose.json": ("generator_subagent", "skill-intake-purpose-excavator"),
    "options.json": ("generator_component", "skill:run-intake-option-catalog"),
    "visuals.json": ("generator_component", "skill:run-intake-visualize"),
    "summary.md": ("generator_subagent", "skill-intake-summarizer"),
    "summary.json": ("generator_subagent", "skill-intake-summarizer"),
    "context.json": ("generator_component", "skill:run-intake-finalize"),
    "intake-final.md": ("generator_component", "skill:run-intake-finalize"),
    "intake.md": ("generator_component", "skill:run-intake-finalize"),
    "intake.json": ("generator_component", "skill:run-intake-finalize"),
    "self-update.json": ("generator_component", "script:scripts/measure_value_realized.py"),
    "qb-candidates.json": ("generator_component", "script:scripts/update_question_bank.py"),
    "notion-url.txt": ("generator_component", "skill:run-notion-intake-publish"),
    "next-action.json": ("generator_component", "skill:run-intake-next-action"),
}
VISUALS_PREFIX = "visuals/"
SKIPPED_PURPOSE_PRODUCER = "script:skills/run-skill-intake/scripts/build-skipped-purpose.py"


class BuildError(Exception):
    """写せない値の一覧。failures は {where, reason, retry_phase} の list。"""

    def __init__(self, failures: list[dict[str, str]]):
        super().__init__("; ".join(f["reason"] for f in failures))
        self.failures = failures


class _Collector:
    def __init__(self) -> None:
        self.failures: list[dict[str, str]] = []

    def fail(self, reason: str, retry_phase: str) -> None:
        self.failures.append({"where": "build", "reason": reason, "retry_phase": retry_phase})


def _read_json(path: Path, retry_phase: str, c: _Collector) -> Any:
    if not path.is_file():
        c.fail(f"{path.name} が無い", retry_phase)
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        c.fail(f"{path.name} を読めない: {exc}", retry_phase)
        return None


def _as_list(value: str) -> list[str]:
    """context の 1 文字列を v2 の配列へ。区切り文字では割らない (元の文を変えない)。"""
    text = (value or "").strip()
    return [text] if text else []


def _figure_kind(mermaid: str) -> str | None:
    head = mermaid.lstrip().split(None, 1)[0] if mermaid.strip() else ""
    for prefix, kind in KIND_BY_HEADER:
        if head == prefix:
            return kind
    return None


def _executive_summary(ctx: dict, summary: dict, c: _Collector) -> dict:
    meta, es, handoff = ctx["meta"], ctx["executive_summary"], ctx["handoff"]
    mode = handoff["recommended_mode"]
    if summary.get("approval_status") != "approved":
        c.fail(f"summary.json の approval_status が approved でない ({summary.get('approval_status')!r})", "P8")
    out = {
        "generated_at": meta["generated_at"],
        "pattern": meta["pattern_code"],
        "depth": DEPTH_TO_V2[meta["depth"]],
        "vocabulary_tier": meta["vocabulary_tier"],
        "state": "gate_a_approved",
        "true_purpose_oneliner": es["true_purpose"],
        "handoff_mode": MODE_TO_V2[mode],
        "design_decision_summary": es["design_choices"],
        "value_realized_score": meta["value_realized_score"],
    }
    if meta.get("workflow_pattern_code"):
        out["workflow_pattern"] = meta["workflow_pattern_code"]
    return out


def _assumption_challenger(ctx: dict, c: _Collector) -> dict:
    a = ctx["assumption"]
    ids = [d.get("id") for d in a["candidates"]]
    if ids != list(DEEP_CANDIDATE_IDS):
        # context は 2-5 件を許すが、v2 の §1 は D1・D2・D3 の 3 件ちょうど。足りない候補は作らない
        c.fail(f"assumption.candidates の id が {', '.join(DEEP_CANDIDATE_IDS)} の 3 件でない ({ids})", "P2")
    adopted = [d.get("id") for d in a["candidates"] if d.get("adopted")]
    if len(adopted) != 1:
        # 採用は user_picked と一致する 1 件だけ。3 件をすべて退けた (一致なし) なら P2 で選び直す
        c.fail(f"assumption.candidates の adopted:true が {len(adopted)} 件 (user_picked と一致する 1 件にする)", "P2")
    return {
        "surface_request": a["surface_request"],
        "deep_candidates": [dict(d) for d in a["candidates"]],
        "adopted_deep_problem": a["deep_problem"],
        "time_freed_intent": a.get("time_freed_intent", ""),
        "blindspots": a.get("blind_spots", []),
    }


def _purpose_excavator(ctx: dict, purpose_json: dict, c: _Collector, revision: bool, known: list[str]) -> dict:
    p = ctx["purpose"]
    techniques = purpose_json.get("techniques_used")
    if not isinstance(techniques, list) or not all(isinstance(t, str) for t in techniques):
        c.fail("purpose.json の techniques_used が文字列の配列でない", "P5")
        techniques = []
    elif " → ".join(techniques) != p["techniques_used_str"]:
        if revision:
            # techniques_used は P5 で実際に使った技法の履歴。目的文と違い Gate R の改訂では書き換えない。
            # 改訂で値を受け入れると、§3 が purpose.json と食い違い、項目間の検査
            # (excavation_techniques_match_purpose) も通らない。戻り先は技法をやり直せる P5
            c.fail("改訂の context の purpose.techniques_used_str が purpose.json の techniques_used と違う"
                   " (技法は P5 で使った履歴なので改訂では変えない。変えるなら P5 をやり直して purpose.json を"
                   "更新する)", "P5")
        else:
            c.fail("context の purpose.techniques_used_str が purpose.json の techniques_used を ' → ' でつないだ値と違う", "P9")
    unknown = [t for t in techniques if t not in known]
    if unknown:
        c.fail(f"techniques_used に intake.schema.json §3 の技法名に無いものがある: {', '.join(unknown)}"
               f" (使える名前: {', '.join(known)})", "P5")
    tp = purpose_json.get("true_purpose") if isinstance(purpose_json.get("true_purpose"), dict) else {}
    if not revision and tp.get("verb_object") != p["true_purpose"]:
        c.fail("context の purpose.true_purpose が purpose.json の true_purpose.verb_object と違う", "P9")
    if not revision and tp.get("underlying_motivation") != p.get("underlying_motivation"):
        c.fail("context の purpose.underlying_motivation が purpose.json の true_purpose.underlying_motivation と違う", "P9")
    tacit_where, tacit_strategy = p.get("tacit_where", ""), p.get("tacit_strategy", "")
    return {
        "techniques_used": techniques,
        "rounds": p["rounds"],
        "agreement_loop_detected": p.get("agreement_loop_detected", False),
        "true_purpose": p["true_purpose"],
        "underlying_motivation": p.get("underlying_motivation", ""),
        "differentiation": p.get("differentiation_text", ""),
        "output_priority": [
            {"rank": i + 1, "output": item["text"], "mandatory": item["is_top"]}
            for i, item in enumerate(p.get("output_priority", []))
        ],
        "tacit_locus": (
            {"where": tacit_where, "extraction_strategy_hint": tacit_strategy}
            if tacit_where or tacit_strategy else None
        ),
    }


def _option_presenter(ctx: dict, c: _Collector) -> dict:
    tables = []
    for group in ctx["options"]["groups"]:
        adopted = [o["id"] for o in group["options"] if o["adopted"]]
        if len(adopted) != 1:
            c.fail(f"options.groups[title={group['title']}] の adopted:true が {len(adopted)} 件 (1 件にする)", "P6")
            continue
        tables.append({
            "axis": group["title"],
            "options": [dict(o) for o in group["options"]],
            "adopted_id": adopted[0],
        })
    conn = ctx["options"]["connectors"]
    return {
        "decision_tables": tables,
        "connectors": {
            "input_sources": _as_list(conn["input_sources"]),
            "knowledge_assets": _as_list(conn["knowledge_assets"]),
            "outputs": _as_list(conn["outputs"]),
            "scheduler": conn["scheduler"],
        },
    }


def _visualizer(ctx: dict, c: _Collector) -> dict:
    figures, per_rule = [], {"node": True, "label": True}
    for i, entry in enumerate(ctx["figures"]["entries"]):
        kind = _figure_kind(entry["mermaid"])
        if kind is None:
            c.fail(f"figures.entries[{i}] の Mermaid の種類が v2 の kind に無い (flowchart/sequence/mindmap/quadrant/journey)", "P9")
            kind = "flowchart"
        result = {r["name"]: r["ok"] for r in enforce(entry["mermaid"])["results"]}
        per_rule["node"] &= result["node_count_7_plus_minus_2"]
        per_rule["label"] &= result["label_length_le_10"]
        figures.append({
            "index": i + 1,
            "title": entry["title"],
            "kind": kind,
            "mermaid_source": entry["mermaid"],
            "legend": entry["legend"],
            "one_liner": entry["one_liner"],
        })
    texts = [f[k] for f in figures for k in ("title", "mermaid_source", "legend", "one_liner")]
    rules_check = {
        "nodes_7_plus_minus_2": per_rule["node"],
        "label_len_le_10": per_rule["label"],
        "color_legend": all(f["legend"].strip() for f in figures),
        "no_emoji": not any(_EMOJI_RE.search(t) for t in texts),
        "one_liner_present": all(f["one_liner"].strip() for f in figures),
    }
    broken = [name for name, ok in rules_check.items() if not ok]
    if broken:
        c.fail(f"図が必須規則に合わない: {', '.join(broken)} (enforce_visualization_rules.py の判定)", "P9")
    return {"figures": figures, "rules_check": rules_check}


def _five_axes(ctx: dict, interview: dict, c: _Collector) -> dict:
    fa = ctx["five_axes"]
    axes, seen = [], set()
    for row in fa["rows"]:
        axis_id = AXIS_IDS[row["name"]]
        if axis_id in seen:
            c.fail(f"five_axes.rows に {row['name']} が 2 回ある", "P4")
        seen.add(axis_id)
        axis = {"axis_id": axis_id, "answer": row["content"], "depth": row["depth"]}
        if row.get("evidence"):
            axis["evidence"] = row["evidence"]
        axes.append(axis)
    pipeline = fa["pipeline"]
    out = {
        "axes": axes,
        "intent_contract": fa["intent_contract"],
        "knowledge_pipeline": {
            "ingest": _as_list(pipeline["ingest"]),
            "analysis": _as_list(pipeline["analysis"]),
            "storage": _as_list(pipeline["storage"]),
            "retrieval": _as_list(pipeline["retrieval"]),
            "update": UPDATE_TO_V2[pipeline["update"]],
        },
    }
    if isinstance(interview.get("procedure"), dict):
        out["procedure"] = interview["procedure"]
    return out


def _design_decisions(ctx: dict) -> dict:
    dd = ctx["design_decisions"]
    top = {item["text"] for item in ctx["purpose"].get("output_priority", []) if item["is_top"]}
    return {
        "adoptions": [
            {"axis": r["axis"], "adopted_id": r["adopted"], "reason_one_liner": r["reason"]}
            for r in dd["rows"]
        ],
        "output_priority_finalized": [
            {"rank": i + 1, "output": text, "mandatory": text in top}
            for i, text in enumerate(dd["output_priority"])
        ],
    }


def _open_questions(ctx: dict, c: _Collector) -> dict:
    questions = [
        {"q": q["question"], "blocking": q["blocking"], "defer_to": q["defer_to"]}
        for q in ctx["open_questions"]
    ]
    blocking = sum(1 for q in questions if q["blocking"])
    if blocking:
        c.fail(f"open_questions に blocking:true が {blocking} 件残る (引き渡し前に解消する)", "P4")
    return {
        "questions": questions,
        "blocking_count": blocking,
        "deferred_count": len(questions) - blocking,
    }


def _self_updater(ctx: dict, c: _Collector, revision: bool) -> dict:
    su = ctx["self_update"]
    additions = su.get("question_bank_additions", [])
    # 3 つの件数は intake-final-source-map.yaml の self_update の規則で決まる。値を作り直さずに照らす
    # (作り直すと intake-final.md の件数と intake.json の件数が食い違う)。
    expected = {"candidates_detected": len(additions), "candidates_applied": 0}
    if revision:
        # 改訂の時点の bank には元の run が apply した質問が入っているので、数え直さず範囲だけ見る
        if not 0 <= su["skipped_duplicates"] <= len(additions):
            c.fail(f"self_update.skipped_duplicates={su['skipped_duplicates']} が 0 から "
                   f"question_bank_additions の件数 {len(additions)} の範囲に無い", "P9")
    else:
        questions = [a.get("question", "") for a in additions]
        expected["skipped_duplicates"] = len(questions) - len(_qb.dedup(_qb.load_bank(_qb.DEFAULT_BANK), questions))
    for key, value in expected.items():
        if su[key] != value:
            c.fail(f"self_update.{key}={su[key]} が source-map の規則で決まる値 {value} と違う", "P9")
    return {
        "metrics": {
            "candidates_detected": su["candidates_detected"],
            "candidates_applied": su["candidates_applied"],
            "skipped_duplicates": su["skipped_duplicates"],
            "value_realized_score_estimate": su["value_realized_score"],
        },
        "score_rationale": su.get("score_rationale", ""),
        "deductions": su.get("deductions", []),
        "question_bank_additions": [
            {"category": a["category"], "technique": a["technique"], "question_text": a["question"]}
            for a in additions
        ],
        "session_observations": su.get("session_observations", []),
        "skipped_next_phases": [s["name"] for s in su.get("skipped_phases", [])],
    }


def _artifact_index(ctx: dict, output_dir: Path, hint: str, skipped_purpose: bool, c: _Collector) -> dict:
    base_path = ctx["artifacts"]["base_path"]
    if not base_path.endswith(f"/output/{hint}/"):
        c.fail(f"artifacts.base_path が /output/{hint}/ で終わらない ({base_path})", "P9")
    artifacts = []
    for item in ctx["artifacts"]["files"]:
        path = item["path"]
        producer = PRODUCERS.get(path) or (
            PRODUCERS["visuals.json"] if path.startswith(VISUALS_PREFIX) else None)
        if producer is None:
            c.fail(f"artifacts.files の {path} を作る phase が決まっていない (1 ファイル 1 項目で書く)", "P9")
            continue
        if path != "intake.json" and not (output_dir / path).is_file():
            c.fail(f"artifacts.files の {path} が {output_dir} に無い", "P9")
        field, value = producer
        if path == "purpose.json" and skipped_purpose:
            field, value = "generator_component", SKIPPED_PURPOSE_PRODUCER
        artifacts.append({"path": path, "role_one_liner": item["description"], field: value})
    return {"base_path": base_path, "artifacts": artifacts}


def _check_notion_target(target: dict, requested: Any, c: _Collector) -> None:
    """context.notion_target を intake-request.json (Phase 1 より前に置く依頼の控え) の notion_target と照らす。

    intake-request.json の誤りは P1 で返す。P1-kickoff ではなく利用者への確かめ直しを指す (validation-flow.md)。

    規則は intake-final-source-map.yaml の notion_target の entry と同じ:
    page_id か page_url の指定があれば mode=update でその page (正規化した UUID が同じ)、
    指定が無ければ (null・database_id だけ) mode=create-explicit かつ allow_create=true。
    database_id の指定があれば同じ DB。
    """
    if requested is not None and not isinstance(requested, dict):
        c.fail("intake-request.json の notion_target が object でも null でもない", "P1")
        return
    requested = requested or {}
    pages = {key: canonical_notion_id(requested[key]) for key in ("page_id", "page_url") if requested.get(key)}
    if any(value is None for value in pages.values()):
        c.fail("intake-request.json の page_id / page_url から Notion の page_id を取り出せない", "P1")
        return
    if len(set(pages.values())) > 1:
        c.fail("intake-request.json の page_id と page_url が別のページを指す", "P1")
        return
    if pages:
        page_id = next(iter(pages.values()))
        if target.get("mode") != "update":
            c.fail("intake-request.json で page を指定したのに context の notion_target.mode が update でない", "P9")
        elif canonical_notion_id(target.get("page_id")) != page_id:
            c.fail("context の notion_target.page_id が intake-request.json で指定した page と違う", "P9")
    elif target.get("mode") != "create-explicit" or target.get("allow_create") is not True:
        c.fail("intake-request.json に page の指定が無いのに、context の notion_target が "
               "mode=create-explicit・allow_create=true でない", "P9")
    if requested.get("database_id"):
        want = canonical_notion_id(requested["database_id"]) or requested["database_id"]
        got = canonical_notion_id(target.get("database_id")) or target.get("database_id")
        if got != want:
            c.fail("context の notion_target.database_id が intake-request.json で指定した DB と違う", "P9")


def _check_derived(ctx: dict, c: _Collector) -> None:
    """source-map で derived の項目を、組み立て済みの context から決まる値と照らす (作り直さない)。

    名前・出力先・共有相手・ナレッジ資産タグ・実行環境は整形や判定木を通るので照らさない。
    executive_summary.design_choices は書き方が自由なので照らさない (source-map の短縮表記に従わない
    context がある)。派生の規則はここに集める (旧形式の公開写しの改訂も、この関数で候補を照らす)。
    """
    meta, props, es = ctx["meta"], ctx["notion_db_properties"], ctx["executive_summary"]
    if es["true_purpose"] != ctx["purpose"]["true_purpose"]:
        c.fail("executive_summary.true_purpose が purpose.true_purpose と違う", "P9")
    mode = ctx["handoff"]["recommended_mode"]
    if es["handoff_mode"] != MODE_TO_ES.get(mode):
        c.fail(f"executive_summary.handoff_mode={es['handoff_mode']} が handoff.recommended_mode={mode} "
               f"から決まる値 {MODE_TO_ES.get(mode)} と違う", "P9")
    if ctx["self_update"]["value_realized_score"] != meta["value_realized_score"]:
        c.fail("self_update.value_realized_score が meta.value_realized_score と違う", "P9")
    if meta["vocabulary_tier"] != ctx["profile"]["vocabulary_tier"]:
        c.fail("meta.vocabulary_tier が profile.vocabulary_tier と違う", "P9")
    if meta["status"] != GATE_A_STATUS:
        c.fail(f"meta.status={meta['status']!r} が summary.json の approved から決まる値 {GATE_A_STATUS!r} と違う", "P9")
    rows = {row["name"]: row["content"] for row in ctx["five_axes"]["rows"]}
    expected = {
        "ステータス": GATE_A_STATUS,
        "パターン": meta["pattern_code"],
        "ワークフロー": meta.get("workflow_pattern_label") or DEFAULT_WORKFLOW,
        "深度": meta["depth"],
        "熟練度": TIER_TO_JA.get(meta["vocabulary_tier"]),
        "引き渡しモード": ctx["handoff"]["recommended_mode"],
        "真の課題": rows.get("真の課題"),
        "作成日": meta["generated_at"],
    }
    groups = {group["title"]: group["options"] for group in ctx["options"]["groups"]}
    for title in OPTION_PROPERTIES:
        if title not in groups:
            c.fail(f"options.groups に title={title} のグループが無い (Notion DB の固定列)", "P9")
            continue
        adopted = [f"{o['id']} {o['label']}" for o in groups[title] if o["adopted"]]
        if len(adopted) == 1:  # 1 件でないときは _option_presenter が落とす
            expected[title] = adopted[0]
    for key, value in expected.items():
        if props.get(key) != value:
            c.fail(f"notion_db_properties.{key}={props.get(key)!r} が source-map の規則で決まる値 {value!r} と違う", "P9")


def build(output_dir: Path, *, context_path: Path | None = None, revision: bool = False) -> dict:
    """<output_dir> の入力から v2 intake.json の dict を返す。写せなければ BuildError。"""
    c = _Collector()
    ctx = _read_json(context_path or output_dir / "context.json", "P9", c)
    interview = _read_json(output_dir / "interview.json", "P4", c)
    purpose_json = _read_json(output_dir / "purpose.json", "P5", c)
    summary = _read_json(output_dir / "summary.json", "P8", c)
    request = previous = None
    if (output_dir / "intake-request.json").is_file():
        request = _read_json(output_dir / "intake-request.json", "P1", c)
    if (output_dir / "intake.json").is_file():
        # 改訂のときにある前回の intake.json。notion_target を変えていないことを見る
        previous = _read_json(output_dir / "intake.json", "P9", c)
    for name, value in (("context.json", ctx), ("interview.json", interview),
                        ("purpose.json", purpose_json), ("summary.json", summary),
                        ("intake-request.json", request)):
        if value is not None and not isinstance(value, dict):
            c.fail(f"{name} が JSON object でない", {"context.json": "P9", "interview.json": "P4",
                                                    "purpose.json": "P5", "summary.json": "P8",
                                                    "intake-request.json": "P1"}[name])
    if c.failures:
        raise BuildError(c.failures)

    # intake-request.json が無いときも照らす (指定は null と同じ。単独で起動したときに page を勝手に置かせない)
    _check_notion_target(ctx["notion_target"], request.get("notion_target") if request is not None else None, c)
    if isinstance(previous, dict) and "notion_target" in previous and previous["notion_target"] != ctx["notion_target"]:
        c.fail("context の notion_target が前回の intake.json と一致しない (改訂で出力先を変えない)", "P9")
    _check_derived(ctx, c)

    schema = jsonschema.read_schema(SCHEMA_PATH)
    known_techniques = schema["$defs"]["purpose_excavator"]["properties"]["techniques_used"]["items"]["enum"]
    hint = ctx["meta"]["skill_name_hint"]
    skipped_purpose = purpose_json.get("techniques_used") == [SKIP_MARKER]
    base_path = ctx["artifacts"]["base_path"]
    intake = {
        "schema_version": "2.0.0",
        "source_of_truth": SOURCE_OF_TRUTH,
        "skill_name_hint": hint,
        "sections": {
            "0_executive_summary": _executive_summary(ctx, summary, c),
            "1_assumption_challenger": _assumption_challenger(ctx, c),
            "2_user_profile": {
                "dimensions": [
                    {"dim": d["name"], "value": d["value"],
                     "confidence": CONFIDENCE_TO_V2[d["confidence"]], "evidence": d["evidence"]}
                    for d in ctx["profile"]["dimensions"]
                ],
                "vocabulary_tier": ctx["profile"]["vocabulary_tier"],
                "implications_for_next_phase": ctx["profile"].get("implications", []),
            },
            "3_purpose_excavator": _purpose_excavator(ctx, purpose_json, c, revision, known_techniques),
            "4_option_presenter": _option_presenter(ctx, c),
            "5_visualizer": _visualizer(ctx, c),
            "6_five_axes_summary": _five_axes(ctx, interview, c),
            "7_design_decisions": _design_decisions(ctx),
            "8_open_questions": _open_questions(ctx, c),
            "9_handoff_contract": {
                "recommended_next": {
                    "mode": MODE_TO_V2[ctx["handoff"]["recommended_mode"]],
                    "skip_to_phase": ctx["handoff"]["skip_to_phase"],
                    "reason": ctx["handoff"]["reason"],
                },
                "intake_json_path": f"{base_path}intake.json",
                "starting_command": f"/harness-creator:capability-build create skill {hint}",
            },
            "10_self_updater": _self_updater(ctx, c, revision),
            "11_artifact_index": _artifact_index(ctx, output_dir, hint, skipped_purpose, c),
        },
        "notion_target": ctx["notion_target"],
        "notion_db_properties": ctx["notion_db_properties"],
        "validation": {"render": "PENDING", "quality_gate": "PENDING", "cross_check": "PENDING"},
    }
    if c.failures:
        raise BuildError(c.failures)

    validator = jsonschema.validators.validator_for(schema)(schema)
    for err in sorted(validator.iter_errors(intake, schema_path=SCHEMA_PATH), key=lambda e: list(e.absolute_path)):
        loc = "/".join(str(p) for p in err.absolute_path) or "<root>"
        c.fail(f"intake.schema.json に合わない [{loc}] {err.message}", "P9")
    for message in _check_cross_field_rules(schema, intake, output_dir / "intake.json"):
        c.fail(f"intake.schema.json の cross-field rule に合わない: {message}", "P9")
    if c.failures:
        raise BuildError(c.failures)
    return intake


def write_json_atomic(path: Path, data: dict) -> None:
    fd, tmp = tempfile.mkstemp(prefix=".intake-", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


@jsonschema.schema_error_exit("build-intake-json")
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="build-intake-json.py", description=__doc__.splitlines()[0])
    parser.add_argument("output_dir")
    parser.add_argument("--revision", action="store_true",
                        help="改訂の context を正本として写す (目的文と bank の件数は照らさない。"
                             "技法の履歴は purpose.json と照らし、違えば P5 へ戻す)")
    parser.add_argument("--context", help="既定は <output_dir>/context.json")
    parser.add_argument("--check", action="store_true", help="検査だけ行い intake.json を書かない")
    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    output_dir = Path(args.output_dir)
    if not output_dir.is_dir():
        print(f"usage: {output_dir} はディレクトリでない", file=sys.stderr)
        return 2
    context_path = Path(args.context) if args.context else None
    try:
        intake = build(output_dir, context_path=context_path, revision=args.revision)
    except BuildError as exc:
        print(f"FAIL: intake.json を書かない ({len(exc.failures)} 件)", file=sys.stderr)
        for f in exc.failures:
            print(f"  - [{f['retry_phase']}] {f['reason']}", file=sys.stderr)
        return 1
    except (KeyError, TypeError, AttributeError) as exc:
        print(f"FAIL: context.json が intake-final-schema.json の形でない ({exc!r})。"
              "render-intake-final.py の検査を先に通す", file=sys.stderr)
        print("  - [P9] context.json の形", file=sys.stderr)
        return 1
    if args.check:
        print("OK: 写せる (--check なので intake.json は書かない)", file=sys.stderr)
        return 0
    write_json_atomic(output_dir / "intake.json", intake)
    print(f"OK: {output_dir / 'intake.json'}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
