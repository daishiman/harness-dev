#!/usr/bin/env python3
# /// script
# name: validate-design-knowledge-refs
# version: 0.4.0
# purpose: spec-state の design_applications[].knowledge_ref と decisions[].knowledge_refs が実在の知識カードを指すこと (decisions は重複なし・C14 位相順も) を検証する決定論ゲート。validate-coverage-matrix.py は形状しか見ないため、存在しない card や見出しを引用したまま緑になる穴を塞ぐ。
# inputs:
#   - argv: --matrix SPEC_STATE_JSON|- [--repo-root PATH] [--json] (`-` は stdin の bytes を spec-state として読む)
# outputs:
#   - stdout: VIOLATION 行と OK/FAIL summary (--json 時は {checked, findings, matrix_sha256, digests, resolved, reference_targets, asset_digests}。matrix_sha256 は判定した spec-state の bytes の SHA-256、digests は実在を確かめた参照先の絶対パス → 判定に使った bytes の SHA-256、resolved はその鍵の一覧、reference_targets は参照名から実体への対応、asset_digests は判定に読む plugin の資産 (_knowledge_input.KNOWLEDGE_REF_GATE_ASSETS の全部) の SHA-256 (読めなければ null)。compile は読み直さずに照合して証跡を作る)
#   - exit: 0=OK / 1=violation / 2=input error
#   - Python API: resolve_knowledge_path / read_headings / decision_knowledge_ref_findings / knowledge_rank (writer の fix-qa-knowledge-ref・set-decision・sort-qa-design-applications が同じ規則で判定する)
# contexts: [E, C]
# network: false
# write-scope: none
# dependencies: [scripts/_knowledge_input.py]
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
  2. path が project からの相対パスの正規形であること (``_knowledge_input.project_relative_problem``。
     絶対 path・``..``・``./x``・``x/``・``~``・drive 名・``\\`` を拒否。compile が生成証跡の記録を照らす
     規則と同じ関数なので、ゲートが通した参照名を compile の照合が拒むことはない)
  3. anchor 部 (``#`` の後ろ) がある場合、その見出しが参照先 Markdown に実在すること
  4. ``decisions[].knowledge_refs`` (任意 field) がある場合、非空の文字列配列で 1-3 を満たし、
     重複が無く、``knowledge-catalog.json`` の depends_on が定める C14 位相順 (上位概念→下位概念)
     に並ぶこと。C04 deep card 以外の参照 (project の doctrine 文書など) は全 card の後ろに置く

読込: spec-state も参照先も 1 度だけ bytes で読み、判定とその bytes の SHA-256 を同じ読込から作る。
``--matrix -`` は stdin から spec-state を読む。compile は自分が読んで描画に使う bytes をそのまま
渡し、返った ``matrix_sha256`` と ``digests`` を照らして記録するので、ゲートが確かめた中身と
章に描いた中身・証跡に記録した中身が、ファイルを開き直す間の書き換えで食い違わない。

判定の資産: 判定のために読む plugin のファイル (この script、判定規則の ``_knowledge_input.py``、
位相順の ``validate-knowledge-graph.py`` と ``knowledge-catalog.json``) は
``_knowledge_input.KNOWLEDGE_REF_GATE_ASSETS`` の 1 か所で決め、それ以外の plugin のファイルは
判定に読まない (参照先として読む card は ``digests`` で返す)。``_knowledge_input.py`` も import せず
bytes で 1 度だけ読んで実行する。``--json`` はその全部の SHA-256 を ``asset_digests`` で返し、
compile は自分も読んだ資産について描画と版に使った中身と照らす。

解決規則: path はまず repo root 起点で解決する。C04 deep card は harness repo の配置
``plugins/<本 plugin 名>/...`` で書き、repo root に無い場合 (plugin を別の場所へ install した
利用側 repo) に限り、本 script が属する plugin root 起点で解決し直す。他 plugin の prefix は
読み替えない。spec-state の writer (``apply-spec-transition.py fix-qa-knowledge-ref``) も
``resolve_knowledge_path`` / ``read_headings`` で実在を判定し、validator と writer の判定をずらさない。

使い方:
  python3 validate-design-knowledge-refs.py --matrix <spec-state.json> [--repo-root PATH] [--json]

exit code: 0 = 違反なし / 1 = 違反あり / 2 = 入力エラー
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path, PurePosixPath
from types import ModuleType

# 配布した plugin の中に bytecode cache (__pycache__) を書かない。compile も /spec-compile も
# この validator を -I で起動するので、PYTHONDONTWRITEBYTECODE は効かない。
sys.dont_write_bytecode = True

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
# 判定に読んだ plugin の資産 (KNOWLEDGE_REF_GATE_ASSETS の key → bytes。読めなければ None)。
# 判定と、判定結果と一緒に返す SHA-256 (asset_digests) を同じ読込の bytes から作る。
_ASSET_BYTES: dict[str, bytes | None] = {}
_RULES_KEY = "scripts/_knowledge_input.py"
_CATALOG_KEY = "skills/ref-system-design-knowledge/references/knowledge-catalog.json"
_GRAPH_KEY = "scripts/validate-knowledge-graph.py"


def _load_rules() -> ModuleType:
    """_knowledge_input.py を bytes で 1 度だけ読み、その bytes を module にする。

    import で読むと、digest に使う bytes と実行した中身が別の読込になる。sys.modules にも載せない
    (writer と試験は別の木の validator も読み込む)。判定資産の集合はこの module が持つので、
    この module 自身がその集合に入っていることも確かめる。
    """
    path = PLUGIN_ROOT / _RULES_KEY
    data = path.read_bytes()
    module = ModuleType("_knowledge_input")
    module.__file__ = str(path)
    exec(compile(data, str(path), "exec", dont_inherit=True), vars(module))
    assets = getattr(module, "KNOWLEDGE_REF_GATE_ASSETS", ())
    if _RULES_KEY not in assets:
        raise ImportError(f"{_RULES_KEY} の KNOWLEDGE_REF_GATE_ASSETS に、判定規則の {_RULES_KEY} 自身が無い")
    _ASSET_BYTES[_RULES_KEY] = data
    return module


_RULES = _load_rules()
# 判定に読む plugin の資産の全部。ここに無い plugin のファイルは判定に読まない (_gate_asset が拒む)。
GATE_ASSETS: tuple[str, ...] = tuple(_RULES.KNOWLEDGE_REF_GATE_ASSETS)
knowledge_text = _RULES.knowledge_text
markdown_headings = _RULES.markdown_headings
project_relative_problem = _RULES.project_relative_problem
read_knowledge_text = _RULES.read_knowledge_text
_resolve_knowledge_path = _RULES.resolve_knowledge_path


def _gate_asset(key: str, path: Path | None = None, *, reread: bool = False) -> bytes | None:
    """判定の資産を読む。GATE_ASSETS に無い資産は読まない。読んだ bytes は控え、digest もそこから作る。"""
    if key not in GATE_ASSETS:
        raise KeyError(f"判定の資産 (KNOWLEDGE_REF_GATE_ASSETS) に無い: {key}")
    if reread or key not in _ASSET_BYTES:
        try:
            _ASSET_BYTES[key] = (path or PLUGIN_ROOT / key).read_bytes()
        except OSError:
            _ASSET_BYTES[key] = None
    return _ASSET_BYTES[key]


def gate_asset_digests() -> dict[str, str | None]:
    """判定の資産の全部の SHA-256 (読めない資産は None)。判定に使った読込の bytes から作る。

    まだ読んでいない資産 (判定で使わなかった資産と、この script 自身) はここで 1 度読む。
    """
    return {
        key: None if (data := _gate_asset(key)) is None else hashlib.sha256(data).hexdigest()
        for key in GATE_ASSETS
    }


def _headings(text: str) -> set[str]:
    return {match.group(2).strip() for match in markdown_headings(text)}


def read_headings(path: Path) -> set[str]:
    return _headings(read_knowledge_text(path))


class _ReadTarget:
    """解決した参照先を 1 度だけ読んだ結果。digest と見出しは同じ bytes から作る。

    dataclass にしない。writer と試験は本 module を sys.modules に登録せずに読み込み、
    dataclass はその読み込み方で型注釈を解けない。
    """

    __slots__ = ("digest", "read_error", "headings", "decode_error")

    def __init__(self) -> None:
        self.digest: str | None = None
        self.read_error: str | None = None
        self.headings: set[str] | None = None
        self.decode_error: str | None = None


def _read_target(target: Path, cache: dict) -> _ReadTarget:
    """参照先を読む。控えは開いた file の (st_dev, st_ino) で共有し、同じ実体は 1 度しか開かない。

    実パスで控えると、hardlink や大文字小文字だけ違う名前 (大文字小文字を区別しない FS) は別の鍵になり、
    同じ実体を別々に開いて別々の中身を見うる。鍵は stat で引き、開いた file の fstat と照らす。
    違えば開く間に名前の行き先が入れ替わったので、その名前の読込を違反にし、控えにも残さない。
    """
    entry = _ReadTarget()
    try:
        info = os.stat(target)
    except OSError as exc:
        entry.read_error = str(exc)
        return entry
    key = (info.st_dev, info.st_ino)
    cached = cache.get(key)
    if cached is not None:
        return cached
    try:
        with open(target, "rb") as handle:
            opened = os.fstat(handle.fileno())
            if (opened.st_dev, opened.st_ino) != key:
                entry.read_error = "開く間に参照先が別の file に入れ替わった"
                return entry
            data = handle.read()
    except OSError as exc:
        entry.read_error = str(exc)
        cache[key] = entry
        return entry
    cache[key] = entry
    entry.digest = hashlib.sha256(data).hexdigest()
    try:
        entry.headings = _headings(knowledge_text(data))
    except UnicodeDecodeError as exc:
        entry.decode_error = str(exc)
    return entry


def resolve_knowledge_path(raw_path: str, repo_root: Path) -> Path | None:
    return _resolve_knowledge_path(raw_path, repo_root, PLUGIN_ROOT)


KNOWLEDGE_CARD_DIR = PurePosixPath("ref-system-design-knowledge", "references")
_KNOWLEDGE_CATALOG = PLUGIN_ROOT / _CATALOG_KEY
_KNOWLEDGE_GRAPH_GATE = PLUGIN_ROOT / _GRAPH_KEY
_TOPO_FILES: list[str] | None = None


class KnowledgeOrderUnavailable(RuntimeError):
    """knowledge-catalog から C14 の位相順を得られない (読めない・違反がある)。"""


def knowledge_topo_files() -> list[str]:
    """knowledge-catalog.json の topo_order (C14、上位概念→下位概念) を card の file 名の列で返す。

    順序の計算は validate-knowledge-graph.py の validate_knowledge に委ね、ここに位相ソートを
    複製しない (compile の章内 card 順と同じ正本を使う)。catalog が読めない・違反があるときは
    順序を推測で埋めず KnowledgeOrderUnavailable を送出し、呼び出し側で fail-closed にする。
    catalog と validate-knowledge-graph.py は判定の資産として読み (_gate_asset)、その bytes の digest を
    asset_digests で返す。
    """
    global _TOPO_FILES
    if _TOPO_FILES is None:
        try:
            catalog_bytes = _gate_asset(_CATALOG_KEY, _KNOWLEDGE_CATALOG, reread=True)
            graph_bytes = _gate_asset(_GRAPH_KEY, _KNOWLEDGE_GRAPH_GATE, reread=True)
            if catalog_bytes is None or graph_bytes is None:
                raise OSError(f"読めない資産: {[k for k, v in ((_CATALOG_KEY, catalog_bytes), (_GRAPH_KEY, graph_bytes)) if v is None]}")
            module = ModuleType("_validate_knowledge_graph")
            module.__file__ = str(_KNOWLEDGE_GRAPH_GATE)
            exec(compile(knowledge_text(graph_bytes), module.__file__, "exec", dont_inherit=True), vars(module))
            catalog = json.loads(knowledge_text(catalog_bytes))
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


def check_knowledge_ref(
    ref,
    where: str,
    repo_root: Path,
    heading_cache: dict,
    resolved: dict[str, tuple[Path, str]] | None = None,
) -> str | None:
    """1 件の knowledge_ref の path と (指定時は) 見出しの実在を確かめ、違反なら finding を返す。

    参照先は anchor の有無に依らず 1 度だけ bytes で読む (heading_cache は呼び出し側が持つ不透明な
    読込の控え)。resolved を渡すと、確かめた参照先と、判定に使った bytes の SHA-256 を足す。
    読めない参照先は、確かめた中身の digest を返せないので、anchor が無くても違反にする。
    """
    if not isinstance(ref, str) or not ref.strip():
        return f"{where}: 非空文字列必須"

    raw_path, _, anchor = ref.partition("#")
    raw_path = raw_path.strip()
    problem = project_relative_problem(raw_path)
    if problem:
        return f"{where}: repo root 配下の安全な相対パス必須: {raw_path!r} ({problem})"

    target = resolve_knowledge_path(raw_path, repo_root)
    if target is None:
        return f"{where}: 参照先が実在しない: {raw_path}"
    entry = _read_target(target, heading_cache)
    if entry.digest is None:
        return f"{where}: 参照先を読めない: {raw_path}: {entry.read_error}"
    if resolved is not None:
        observed = (target, entry.digest)
        if resolved.setdefault(raw_path, observed) != observed:
            return f"{where}: 検査の途中で参照先が変わった: {raw_path}"

    anchor = anchor.strip()
    if not anchor:
        return None
    if entry.headings is None:
        return f"{where}: 参照先を読めない: {raw_path}: {entry.decode_error}"
    if anchor not in entry.headings:
        return f"{where}: 見出しが参照先に存在しない: {raw_path}#{anchor}"
    return None


def decision_knowledge_ref_findings(
    refs,
    where: str,
    repo_root: Path,
    heading_cache: dict | None = None,
    resolved: dict[str, tuple[Path, str]] | None = None,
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
        if (finding := check_knowledge_ref(ref, f"{where}[{i}]", repo_root, cache, resolved))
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


def collect_findings(state: dict, repo_root: Path, resolved: dict[str, tuple[Path, str]] | None = None) -> list[str]:
    findings: list[str] = []
    heading_cache: dict = {}

    for entry in state.get("qa_log", []) or []:
        qa_id = entry.get("id", "<no-id>")
        for i, application in enumerate(entry.get("design_applications") or []):
            if not isinstance(application, dict):
                continue
            where = f"qa_log[{qa_id}].design_applications[{i}].knowledge_ref"
            finding = check_knowledge_ref(
                application.get("knowledge_ref"), where, repo_root, heading_cache, resolved
            )
            if finding:
                findings.append(finding)

    for index, decision in enumerate(state.get("decisions", []) or []):
        if not isinstance(decision, dict) or "knowledge_refs" not in decision:
            continue
        where = f"decisions[{decision.get('id', index)}].knowledge_refs"
        findings.extend(
            decision_knowledge_ref_findings(decision["knowledge_refs"], where, repo_root, heading_cache, resolved)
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
    parser.add_argument("--matrix", required=True, help="spec-state.json。`-` なら stdin の bytes を読む (compile は描画に使う bytes を渡す)")
    parser.add_argument("--repo-root", default=".", help="knowledge_ref を解決する基準 (既定: cwd)。plugins/<本 plugin 名>/ で始まる path は、ここに無ければ本 plugin root で解決する")
    parser.add_argument("--json", action="store_true", help="findings、判定した spec-state の digest、実在を確かめた参照先とその digest を JSON で出力")
    args = parser.parse_args(argv)

    source = "stdin" if args.matrix == "-" else args.matrix
    repo_root = Path(args.repo_root).resolve()
    try:
        # 1 度だけ bytes で読み、判定と digest を同じ bytes から作る。
        data = sys.stdin.buffer.read() if args.matrix == "-" else Path(args.matrix).read_bytes()
        state = json.loads(data.decode("utf-8"))
    except (OSError, ValueError) as exc:
        print(f"ERROR: spec-state を読めない: {source}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(state, dict):
        print(f"ERROR: spec-state は JSON object にする: {source}", file=sys.stderr)
        return 2

    resolved: dict[str, tuple[Path, str]] = {}
    findings = collect_findings(state, repo_root, resolved)
    checked = count_checked(state)

    if args.json:
        digests = {str(path): digest for path, digest in sorted(set(resolved.values()))}
        payload = {
            "checked": checked,
            "findings": findings,
            "matrix_sha256": hashlib.sha256(data).hexdigest(),
            "digests": digests,
            "reference_targets": {name: str(path) for name, (path, _) in sorted(resolved.items())},
            "asset_digests": gate_asset_digests(),
            "resolved": sorted(digests),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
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
