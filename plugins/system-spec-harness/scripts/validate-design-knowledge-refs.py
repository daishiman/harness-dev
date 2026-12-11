#!/usr/bin/env python3
# /// script
# name: validate-design-knowledge-refs
# version: 0.4.0
# purpose: spec-state の design_applications[].knowledge_ref と decisions[].knowledge_refs が実在の知識カードを指すこと (decisions は重複なし・C14 位相順も) を検証する決定論ゲート。validate-coverage-matrix.py は形状しか見ないため、存在しない card や見出しを引用したまま緑になる穴を塞ぐ。
# inputs:
#   - argv: --matrix SPEC_STATE_JSON [--repo-root PATH] [--json]
# outputs:
#   - stdout: VIOLATION 行と OK/FAIL summary (--json 時は {checked, findings})
#   - exit: 0=OK / 1=violation / 2=input error
#   - Python API: resolve_knowledge_path / headings / decision_knowledge_ref_findings / knowledge_rank (writer の fix-qa-knowledge-ref・set-decision・sort-qa-design-applications が同じ規則で判定する)
# contexts: [E, C]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.9"
# ///
"""``design_applications[].knowledge_ref`` の参照先実在を検証する決定論ゲート。

``validate-coverage-matrix.py`` は design_applications の**形状** (具体原則・採否・章固有理由・
非空 trade-off) を検査するが、``knowledge_ref`` が実在の知識カードを指すかは見ていない。
そのため存在しないファイルや綴り違いのファイル名を参照したまま緑になる。参照先が無い設計解釈は
「C04 の deep card / doctrine anchor に基づいて判断した」という主張の根拠を持たないため、
形状だけ揃った空の引用として通してしまう。

検査対象:
  1. ``knowledge_ref`` の path 部 (``#`` の手前) が repo root 配下に実在すること
  2. path が repo root の外を指さないこと (絶対 path / ``..`` を拒否)
  3. anchor 部 (``#`` の後ろ) がある場合、その見出しが参照先 Markdown に実在すること
  4. ``decisions[].knowledge_refs`` (任意 field) がある場合、非空の文字列配列で 1-3 を満たし、
     重複が無く、``knowledge-catalog.json`` の depends_on が定める C14 位相順 (上位概念→下位概念)
     に並ぶこと。C04 deep card 以外の参照 (project の doctrine 文書など) は全 card の後ろに置く

解決規則: path はまず repo root 起点で解決する。C04 deep card は harness repo の配置
``plugins/<本 plugin 名>/...`` で書き、repo root に無い場合 (plugin を別の場所へ install した
利用側 repo) に限り、本 script が属する plugin root 起点で解決し直す。他 plugin の prefix は
読み替えない。spec-state の writer (``apply-spec-transition.py fix-qa-knowledge-ref``) も
``resolve_knowledge_path`` / ``headings`` で実在を判定し、validator と writer の判定をずらさない。

使い方:
  python3 validate-design-knowledge-refs.py --matrix <spec-state.json> [--repo-root PATH] [--json]

exit code: 0 = 違反なし / 1 = 違反あり / 2 = 入力エラー
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*$", re.MULTILINE)
PLUGIN_ROOT = Path(__file__).resolve().parents[1]


def _plugin_prefix() -> PurePosixPath | None:
    try:
        name = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return PurePosixPath("plugins", name) if isinstance(name, str) and name else None


PLUGIN_PREFIX = _plugin_prefix()


def _is_safe_relative(value: str) -> bool:
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts and str(path) not in {"", "."}


def headings(text: str) -> set[str]:
    return {m.group(1).strip() for m in HEADING_RE.finditer(text)}


def resolve_knowledge_path(raw_path: str, repo_root: Path) -> Path | None:
    target = repo_root / raw_path
    if target.is_file():
        return target
    path = PurePosixPath(raw_path)
    if PLUGIN_PREFIX is not None and path.parts[: len(PLUGIN_PREFIX.parts)] == PLUGIN_PREFIX.parts:
        fallback = PLUGIN_ROOT.joinpath(*path.parts[len(PLUGIN_PREFIX.parts):])
        if fallback.is_file():
            return fallback
    return None


KNOWLEDGE_CARD_DIR = PurePosixPath("ref-system-design-knowledge", "references")
_KNOWLEDGE_CATALOG = PLUGIN_ROOT / "skills" / "ref-system-design-knowledge" / "references" / "knowledge-catalog.json"
_KNOWLEDGE_GRAPH_GATE = PLUGIN_ROOT / "scripts" / "validate-knowledge-graph.py"
_TOPO_FILES: list[str] | None = None


class KnowledgeOrderUnavailable(RuntimeError):
    """knowledge-catalog から C14 の位相順を得られない (読めない・違反がある)。"""


def knowledge_topo_files() -> list[str]:
    """knowledge-catalog.json の topo_order (C14、上位概念→下位概念) を card の file 名の列で返す。

    順序の計算は validate-knowledge-graph.py の validate_knowledge に委ね、ここに位相ソートを
    複製しない (compile の章内 card 順と同じ正本を使う)。catalog が読めない・違反があるときは
    順序を推測で埋めず KnowledgeOrderUnavailable を送出し、呼び出し側で fail-closed にする。
    """
    global _TOPO_FILES
    if _TOPO_FILES is None:
        import importlib.util

        try:
            spec = importlib.util.spec_from_file_location("_validate_knowledge_graph", _KNOWLEDGE_GRAPH_GATE)
            if spec is None or spec.loader is None:
                raise ImportError(str(_KNOWLEDGE_GRAPH_GATE))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            catalog = json.loads(_KNOWLEDGE_CATALOG.read_text(encoding="utf-8"))
            violations, result = module.validate_knowledge(catalog)
        except (OSError, ValueError, ImportError, AttributeError) as exc:
            raise KnowledgeOrderUnavailable(f"knowledge-catalog を読めない: {exc}") from exc
        if violations:
            raise KnowledgeOrderUnavailable(f"knowledge-catalog に違反がある: {violations}")
        by_id = {
            e.get("knowledge_id"): e.get("file")
            for e in catalog.get("entries") or []
            if isinstance(e, dict)
        }
        _TOPO_FILES = [by_id[k] for k in result.get("topo_order") or [] if by_id.get(k)]
    return _TOPO_FILES


def knowledge_rank(ref: str) -> int:
    """knowledge_ref の C14 位相順位。C04 deep card 以外 (project の doctrine 文書など) は全 card の後ろ。

    card の判定は path が ``ref-system-design-knowledge/references/<file>`` で終わることで行い、
    file 名だけでは照合しない (project 内に同名の文書があっても card と取り違えない)。
    """
    order = knowledge_topo_files()
    path = PurePosixPath(str(ref).partition("#")[0].strip())
    if len(path.parts) >= 3 and PurePosixPath(*path.parts[-3:-1]) == KNOWLEDGE_CARD_DIR and path.name in order:
        return order.index(path.name)
    return len(order)


def topo_order_violation(refs: list[str]) -> str | None:
    """refs が C14 の位相順 (非減少) に並んでいなければ、最初に逆転した隣接対を返す。"""
    ranks = [knowledge_rank(ref) for ref in refs]
    for i in range(1, len(ranks)):
        if ranks[i] < ranks[i - 1]:
            return f"{refs[i - 1]} → {refs[i]}"
    return None


def check_knowledge_ref(ref, where: str, repo_root: Path, heading_cache: dict[Path, set[str]]) -> str | None:
    """1 件の knowledge_ref の path と (指定時は) 見出しの実在を確かめ、違反なら finding を返す。"""
    if not isinstance(ref, str) or not ref.strip():
        return f"{where}: 非空文字列必須"

    raw_path, _, anchor = ref.partition("#")
    raw_path = raw_path.strip()
    if not _is_safe_relative(raw_path):
        return f"{where}: repo root 配下の安全な相対パス必須: {raw_path!r}"

    target = resolve_knowledge_path(raw_path, repo_root)
    if target is None:
        return f"{where}: 参照先が実在しない: {raw_path}"

    anchor = anchor.strip()
    if not anchor:
        return None
    if target not in heading_cache:
        try:
            heading_cache[target] = headings(target.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            heading_cache[target] = set()
            return f"{where}: 参照先を読めない: {raw_path}: {exc}"
    if anchor not in heading_cache[target]:
        return f"{where}: 見出しが参照先に存在しない: {raw_path}#{anchor}"
    return None


def decision_knowledge_ref_findings(
    refs, where: str, repo_root: Path, heading_cache: dict[Path, set[str]] | None = None
) -> list[str]:
    """``decisions[].knowledge_refs`` (任意 field) の形状・実在・重複・C14 位相順を検査する。

    writer (set-decision) と本 validator が同じ関数で判定する (規則を二重に書かない)。
    """
    cache = heading_cache if heading_cache is not None else {}
    if not isinstance(refs, list) or not refs:
        return [f"{where}: 非空の文字列配列必須 (判断に使った知識が無いなら field ごと省く)"]
    findings = [
        finding
        for i, ref in enumerate(refs)
        if (finding := check_knowledge_ref(ref, f"{where}[{i}]", repo_root, cache))
    ]
    if findings:
        return findings
    if len(set(refs)) != len(refs):
        return [f"{where}: 同じ参照が重複している"]
    try:
        violation = topo_order_violation(refs)
    except KnowledgeOrderUnavailable as exc:
        return [f"{where}: C14 の位相順を確かめられない: {exc}"]
    if violation:
        return [f"{where}: C14 の位相順 (上位概念→下位概念) に反する並び: {violation}"]
    return []


def collect_findings(state: dict, repo_root: Path) -> list[str]:
    findings: list[str] = []
    heading_cache: dict[Path, set[str]] = {}

    for entry in state.get("qa_log", []) or []:
        qa_id = entry.get("id", "<no-id>")
        for i, application in enumerate(entry.get("design_applications") or []):
            if not isinstance(application, dict):
                continue
            where = f"qa_log[{qa_id}].design_applications[{i}].knowledge_ref"
            finding = check_knowledge_ref(application.get("knowledge_ref"), where, repo_root, heading_cache)
            if finding:
                findings.append(finding)

    for index, decision in enumerate(state.get("decisions", []) or []):
        if not isinstance(decision, dict) or "knowledge_refs" not in decision:
            continue
        where = f"decisions[{decision.get('id', index)}].knowledge_refs"
        findings.extend(
            decision_knowledge_ref_findings(decision["knowledge_refs"], where, repo_root, heading_cache)
        )

    return findings


def count_checked(state: dict) -> int:
    qa_refs = sum(len(e.get("design_applications") or []) for e in state.get("qa_log", []) or [])
    decision_refs = sum(
        len(d["knowledge_refs"]) if isinstance(d.get("knowledge_refs"), list) else 1
        for d in state.get("decisions", []) or []
        if isinstance(d, dict) and "knowledge_refs" in d
    )
    return qa_refs + decision_refs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--matrix", required=True, help="spec-state.json")
    parser.add_argument("--repo-root", default=".", help="knowledge_ref を解決する基準 (既定: cwd)。plugins/<本 plugin 名>/ で始まる path は、ここに無ければ本 plugin root で解決する")
    parser.add_argument("--json", action="store_true", help="findings を JSON で出力")
    args = parser.parse_args(argv)

    matrix_path = Path(args.matrix)
    repo_root = Path(args.repo_root).resolve()
    try:
        state = json.loads(matrix_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: spec-state を読めない: {matrix_path}: {exc}", file=sys.stderr)
        return 2

    findings = collect_findings(state, repo_root)
    checked = count_checked(state)

    if args.json:
        print(json.dumps({"checked": checked, "findings": findings}, ensure_ascii=False, indent=2))
    else:
        for finding in findings:
            print(f"VIOLATION: {finding}")
        if findings:
            print(f"FAIL: design knowledge_ref 違反 {len(findings)} 件 (検査 {checked} 件)")
        else:
            print(f"OK: design knowledge_ref は全て実在する (検査 {checked} 件)")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
