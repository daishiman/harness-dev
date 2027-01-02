#!/usr/bin/env python3
# /// script
# name: build-publication-revision
# purpose: 正本が公開写し (publication か legacy_publication を持つ intake.json) のとき、直した候補 Markdown から改訂候補 JSON を作り直し、公開前 hook と公開処理の fidelity guard と同じ照合を Gate R の前に予行する。
# inputs:
#   - argv: <output_dir> (output/<hint>/。正本の intake.json・visuals.json・visuals/ を読む)
#   - argv: --markdown <候補 Markdown> (intake-revision-<rev>.md。合意した変更を入れたもの。旧形式では legacy_context の描画)
#   - argv: --out <候補 JSON> (intake-revision-<rev>.json。Gate R で SHA-256 を示すもの)
#   - argv: --legacy-context <直した legacy_context> (旧形式の正本のときだけ必須。publication の正本では渡さない)
# outputs:
#   - file: --out の候補 JSON (予行が通ったときだけ、原子的に書く)
#   - stdout: 派生して変わった項目・本文が変わっても正本のまま残した項目・候補 JSON と候補 Markdown の SHA-256
#   - stderr: 落ちた理由
#   - exit: 0=候補 JSON を書いた / 1=候補が契約か予行に落ちた (書かない。run-intake-revise は exit 62) / 2=usage・入力が無い・この経路の正本でない
# contexts: [C, E]
# network: false
# write-scope: --out の 1 ファイルと、終わったら消す一時ディレクトリ
# dependencies: []
# requires-python: ">=3.10"
# ///
"""公開写しの正本の改訂候補を、候補 Markdown から作り直して予行する。

公開写しの intake.json には 2 つの形がある。publication では、Notion のブロックは
publication.sections から、DB のプロパティは publication.notion_db_properties から作られる。
legacy_publication (旧形式) では、本文は legacy_publication.legacy_context から描かれる。
どちらの形でも、公開処理は上位の 5_axes から本文の先頭の「メタ情報」ブロックを作る。
Markdown だけを直して SHA を書き換えると、Gate R と外部変更の 2 回の承認を得た後に
stage=fidelity_guard で止まるか、メタ情報だけが古い値のまま載る。ここでは run-intake-finalize と
同じ関数で候補を組み直し、公開と同じ照合を公開の前に通す。

作り直すもの (references/publication-copy-revision.md の P4):
  1. 両方の形: 上位の項目 (5_axes・sections など) を convert_md_to_json.convert(候補 Markdown) から取る。
     sections のうち record-finalize-gates.py が Phase 4・5 の成果物から写した
     3_purpose_excavator と 6_five_axes_summary は正本の値を残す (昇格でも gates を通さないため)。
  2. publication: publication.markdown_sha256 と publication.sections を候補 Markdown から作り、
     publication.notion_db_properties の「真の課題」を §6 の 5 軸表から
     render-intake-final.py の assemble_phase_report と同じ規則で作る。§3 か §6 の本文が変わったときは、
     残した値を stdout の kept: 行で示す (Notion の §3 と §6 の図はその値から描かれる)。
  3. legacy_publication: legacy_context を --legacy-context の内容にし、markdown_sha256 を候補 Markdown から作る。
     候補 Markdown は legacy_context の描画 (render_legacy_context) と同じ bytes でなければならない。
     派生項目は手で作り直すので、build-intake-json.py の _check_derived (source-map の派生の規則。
     executive_summary.design_choices は書き方が自由なので照らさない) を正本と候補の legacy_context に当て、正本では合っていた規則を候補が破っていれば落とす。正本の時点で
     合っていない規則は改訂の前からのずれなので止めない。派生項目の値の変化は derived: 行に出す。
validation・notion_target・publication.visuals・publication.meta は正本の値のままにする。
skill_name_hint と pattern が正本と違う候補は改訂の範囲外として落とす。

予行: validate_intake_schema.publication_copy_errors (公開前 hook と同じ契約) →
publication は render_notion_page.render_phase_publication → validate-notion-fidelity.py の
verify_phase9_projection、legacy_publication は render_notion_page.render → 同じ script の
evaluate (既定の snapshot と閾値) と描画の照合 (どちらも公開処理の fidelity guard と同じ照合)。
context の経路はここでは扱わない。
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import re
import runpy
import sys
import tempfile
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
PLUGIN_ROOT = SCRIPT_PATH.parents[3]
SCRIPTS = PLUGIN_ROOT / "scripts"
FIDELITY = PLUGIN_ROOT / "skills" / "assign-notion-fidelity-evaluator" / "scripts" / "validate-notion-fidelity.py"
GATE_SECTIONS = ("3_purpose_excavator", "6_five_axes_summary")
# 本文の節番号 → 本文が変わっても正本のまま残す構造化した値 (Phase 4・5 の記録で、候補 Markdown からは作れない)
KEPT_BY_SECTION = {
    "3": "sections.3_purpose_excavator (true_purpose・underlying_motivation など。Phase 5 の記録)",
    "6": "sections.6_five_axes_summary (Notion の §6 の mermaid の元の procedure を含む全体。Phase 4 の記録)",
}
IDENTITY = ("skill_name_hint", "pattern")
# Key Rule 9 の派生項目の、legacy_context の中の path。値が変わったら derived: 行に出す
LEGACY_DERIVED = ("executive_summary", "meta.vocabulary_tier", "meta.status", "meta.value_realized_score",
                  "notion_db_properties")
# 公開処理の fidelity guard が CLI の既定で使う閾値 (pipeline は閾値を渡さず、exit 0 以外で止まる)
PASS_THRESHOLD, WARN_THRESHOLD = 0.85, 0.70

sys.path.insert(0, str(SCRIPTS))
from convert_md_to_json import convert, phase_publication_sections, write_atomic  # noqa: E402
from render_notion_page import render, render_phase_publication  # noqa: E402
from validate_intake_schema import SCHEMA_PATH, publication_copy_errors  # noqa: E402


class CandidateError(ValueError):
    """候補が契約か予行に落ちた (exit 1)。"""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def single(value: str) -> str:
    return " ".join(str(value).split())


def short(value) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)
    text = single(text)
    return repr(text if len(text) <= 60 else text[:60] + "…")


def by_number(sections: dict) -> dict:
    return {str(label).split(".", 1)[0]: text for label, text in sections.items()}


def rebuild_top(canonical: dict, markdown: str) -> tuple[dict, list[str]]:
    """上位の項目を候補 Markdown から作り直す (両方の形で同じ規則)。

    (候補, 派生して変わった上位の 5_axes の行) を返す。
    """
    converted = convert(markdown)
    for key in IDENTITY:
        if converted.get(key) != canonical.get(key):
            raise CandidateError(f"{key} が正本 ({canonical.get(key)!r}) と違う ({converted.get(key)!r})。"
                                 "改訂では変えない。変えるなら新しい /intake で作る")
    candidate = copy.deepcopy(canonical)
    for key, value in converted.items():
        if key != "validation":
            candidate[key] = value
    kept = {key: canonical["sections"][key] for key in GATE_SECTIONS if key in (canonical.get("sections") or {})}
    candidate["sections"] = {**converted["sections"], **kept}
    before, after = canonical.get("5_axes") or {}, converted["5_axes"]
    changes = [f"5_axes.{key} (メタ情報ブロックの元): {short(before.get(key))} → {short(after.get(key))}"
               for key in sorted(set(before) | set(after)) if before.get(key) != after.get(key)]
    return candidate, changes


def rebuild(canonical: dict, markdown: str) -> tuple[dict, list[str], list[str]]:
    """publication の正本と候補 Markdown から候補 JSON を作る。

    (候補, 派生して変わった項目, 本文が変わっても正本のまま残した項目) を返す。
    """
    candidate, changes = rebuild_top(canonical, markdown)
    converted_axes = candidate["5_axes"]
    publication = candidate["publication"]
    publication["markdown_sha256"] = sha256_bytes(markdown.encode("utf-8"))
    publication["sections"] = dict(phase_publication_sections(markdown))
    before, after = by_number(canonical["publication"].get("sections") or {}), by_number(publication["sections"])
    kept_lines = [f"{KEPT_BY_SECTION[n]} は正本のまま (§{n} の本文は変わった)"
                  for n in KEPT_BY_SECTION if before.get(n) != after.get(n)]
    true_problem = converted_axes.get("true_problem")
    if not isinstance(true_problem, str) or not true_problem.strip():
        raise CandidateError("§6 の 5 軸表に「真の課題」の行が無い (notion_db_properties の 真の課題 を作れない)")
    properties = publication.setdefault("notion_db_properties", {})
    derived = single(true_problem.replace("&#124;", "|"))[:200]
    if properties.get("真の課題") != derived:
        changes.append(f"notion_db_properties.真の課題: {properties.get('真の課題')!r} → {derived!r}")
    properties["真の課題"] = derived
    return candidate, changes, kept_lines


def derived_violations(context: dict, check_derived, collector_type) -> dict[str, str]:
    """source-map の派生の規則に合わない項目を {項目の path: 理由} で返す (理由の先頭が項目の path)。"""
    collector = collector_type()
    try:
        check_derived(context, collector)
    except (KeyError, TypeError, AttributeError) as exc:
        raise CandidateError(f"legacy_context に派生の規則を当てられない (欠けた項目: {exc})") from exc
    return {re.match(r"[^\s=]+", f["reason"]).group(0): f["reason"] for f in collector.failures}


def leaf_changes(path: str, before, after) -> list[str]:
    if isinstance(before, dict) and isinstance(after, dict):
        return [line for key in sorted(set(before) | set(after))
                for line in leaf_changes(f"{path}.{key}", before.get(key), after.get(key))]
    return [] if before == after else [f"{path}: {short(before)} → {short(after)}"]


def dig(data, path: str):
    for part in path.split("."):
        data = data.get(part) if isinstance(data, dict) else None
    return data


def rebuild_legacy(canonical: dict, markdown: str, legacy_context: dict) -> tuple[dict, list[str]]:
    """legacy_publication の正本と、直した legacy_context の描画である候補 Markdown から候補 JSON を作る。"""
    try:
        rendered = runpy.run_path(str(SCRIPTS / "render-intake-final.py"))["render_legacy_context"](legacy_context)
    except Exception as exc:  # schema 不適合・採用の重複・template の未定義はどれも候補の誤り
        raise CandidateError(f"legacy_context を描画できない: {exc}") from exc
    if rendered != markdown:
        raise CandidateError("候補 Markdown が legacy_context の描画と違う "
                             "(render-intake-final.py --context <直した legacy_context> --out で描き直す)")
    before = canonical["legacy_publication"]["legacy_context"]
    build = runpy.run_path(str(SCRIPTS / "build-intake-json.py"))
    rules = (build["_check_derived"], build["_Collector"])
    known = derived_violations(before, *rules)
    broken = {path: reason for path, reason in derived_violations(legacy_context, *rules).items() if path not in known}
    if broken:
        raise CandidateError("派生項目が source-map の規則に合わない (元の項目を直したのに派生項目を作り直していない。"
                             "Key Rule 9):\n  - " + "\n  - ".join(broken.values()))
    candidate, changes = rebuild_top(canonical, markdown)
    for path in LEGACY_DERIVED:
        changes += leaf_changes(f"legacy_context.{path}", dig(before, path), dig(legacy_context, path))
    candidate["legacy_publication"] = {"markdown_sha256": sha256_bytes(markdown.encode("utf-8")),
                                       "legacy_context": legacy_context}
    return candidate, changes


def load_fidelity():
    spec = importlib.util.spec_from_file_location("validate_notion_fidelity", FIDELITY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rehearse(candidate: dict, output_dir: Path, markdown_path: Path) -> None:
    """公開前 hook の契約と、公開処理の render・fidelity guard を候補に通す。落ちたら CandidateError。"""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = publication_copy_errors(candidate, schema)
    if errors:
        raise CandidateError("公開写しの契約に合わない:\n  - " + "\n  - ".join(errors))
    legacy = "legacy_publication" in candidate
    try:
        blocks = render(candidate) if legacy else render_phase_publication(candidate)
    except Exception as exc:  # render の入力検査 (schema・validation・節の番号) は型が揃わない
        raise CandidateError(f"Notion ブロックを作れない: {exc}") from exc
    fidelity = load_fidelity()
    if legacy:
        snapshot = json.loads(fidelity.DEFAULT_SNAPSHOT.read_text(encoding="utf-8"))
        report = fidelity.evaluate(candidate["legacy_publication"]["legacy_context"], snapshot)
        verdict, code = fidelity._decide_verdict(report["overall_score_ratio"], report["forced_fail"],
                                                 PASS_THRESHOLD, WARN_THRESHOLD)
        if code != 0:
            raise CandidateError(f"fidelity guard の予行に落ちた: verdict={verdict} "
                                 f"overall={report['overall_score_ratio']:.3f} (粒度が既定の snapshot に届かない)")
        return
    with tempfile.TemporaryDirectory(prefix="publication-revision-") as tmp:
        blocks_file = Path(tmp) / "notion-blocks.json"
        blocks_file.write_text(json.dumps(blocks, ensure_ascii=False), encoding="utf-8")
        report = fidelity.verify_phase9_projection(candidate, blocks_file, output_dir, markdown_path)
    if report["forced_fail"]:
        warnings = report["sections"][0]["warnings"]
        raise CandidateError("fidelity guard の予行に落ちた: " + "; ".join(warnings))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="公開写しの改訂候補 JSON を候補 Markdown から作り直して予行する")
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--markdown", type=Path, required=True, help="候補 Markdown (intake-revision-<rev>.md)")
    parser.add_argument("--out", type=Path, required=True, help="候補 JSON (intake-revision-<rev>.json)")
    parser.add_argument("--legacy-context", type=Path, help="直した legacy_context (旧形式の正本のときだけ)")
    args = parser.parse_args(argv)

    output_dir = args.output_dir.resolve()
    intake_path = output_dir / "intake.json"
    inputs = [args.markdown, intake_path] + ([args.legacy_context] if args.legacy_context else [])
    missing = [str(p) for p in inputs if not p.is_file()]
    if missing:
        print(f"usage error: 入力が無い: {', '.join(missing)}", file=sys.stderr)
        return 2
    if (output_dir / "context.json").exists():
        print("usage error: 正本に context.json がある。context の経路なので validate-promotion.py を使う", file=sys.stderr)
        return 2
    try:
        canonical = json.loads(intake_path.read_text(encoding="utf-8"))
        markdown_bytes = args.markdown.read_bytes()
        markdown = markdown_bytes.decode("utf-8")
        legacy_context = json.loads(args.legacy_context.read_text(encoding="utf-8")) if args.legacy_context else None
    except (OSError, ValueError) as exc:
        print(f"usage error: 入力を読めない: {exc}", file=sys.stderr)
        return 2
    form = next((key for key in ("publication", "legacy_publication") if isinstance(canonical, dict) and key in canonical), None)
    if form is None:
        print("usage error: 正本の intake.json が publication か legacy_publication を持つ公開写しでない", file=sys.stderr)
        return 2
    if (form == "legacy_publication") != (legacy_context is not None):
        print("usage error: --legacy-context は正本が legacy_publication のときだけ、必ず渡す "
              f"(正本は {form})", file=sys.stderr)
        return 2
    if legacy_context is not None and not isinstance(legacy_context, dict):
        print("usage error: --legacy-context は JSON object が必要", file=sys.stderr)
        return 2
    if form == "legacy_publication" and not isinstance(dig(canonical, "legacy_publication.legacy_context"), dict):
        print("usage error: 正本の legacy_publication.legacy_context が JSON object でない", file=sys.stderr)
        return 2

    try:
        if form == "publication":
            candidate, changes, kept_lines = rebuild(canonical, markdown)
        else:
            (candidate, changes), kept_lines = rebuild_legacy(canonical, markdown, legacy_context), []
        rehearse(candidate, output_dir, args.markdown.resolve())
    except CandidateError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    text = json.dumps(candidate, ensure_ascii=False, indent=2) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(args.out.resolve(), text)
    print("PASS: 候補 JSON を作り直し、公開前の契約と fidelity guard の予行を通した")
    for line in changes:
        print(f"derived: {line}")
    for line in kept_lines:
        print(f"kept: {line}")
    print(f"candidate_json_sha256: {sha256_bytes(text.encode('utf-8'))}  {args.out}")
    print(f"candidate_markdown_sha256: {sha256_bytes(markdown_bytes)}  {args.markdown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
