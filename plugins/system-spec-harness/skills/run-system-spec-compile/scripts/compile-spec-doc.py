#!/usr/bin/env python3
# /// script
# name: compile-spec-doc
# version: 0.1.0
# purpose: run-system-spec-compile の決定論コンパイラ。収集済み spec-state.json と取得済み fetched-references.json・設計知識参照から、章別 Markdown 複数ファイル + index.md を組み立てる。各章 frontmatter に確定マーカー (status: confirmed/draft + spec_cells + category) を付与し (C11 hook の判定ソース)、カテゴリ別収集状態 (未着手/収集中/確定/対象外+理由) と最新ドキュメント出典を反映する。ヒアリング継続やドキュメント再取得はしない (入力を組み立てるのみ)。
# inputs:
#   - argv: compile [--spec spec-state.json] [--references fetched-references.json] [--out-dir DIR] [--repo-root .]
#   - argv: paths [--repo-root .] [--out-dir DIR | --docset DIR] [--field NAME | --snapshot]
#   - argv: source-version
# outputs:
#   - <out-dir>/<category>.md 章別 Markdown + <out-dir>/index.md (既定の out-dir は <repo-root>/system-spec)
#   - <out-dir>/compile-provenance.json / paths と source-version の stdout (paths --snapshot は照合済み digest を含む)
#   - exit: 0=OK / 1=入力/IO エラー / 2=usage error
# contexts: [C, E]
# network: false
# write-scope: --out-dir 配下 (章別 Markdown、index.md、compile-provenance.json)
# dependencies: [scripts/_knowledge_input.py, scripts/validate-knowledge-graph.py, scripts/validate-design-knowledge-refs.py]
# requires-python: ">=3.9"
# ///
"""spec-state.json + fetched-references.json → 章立て仕様書ドキュメントセット (決定論)。

本モジュールは run-system-spec-compile の**単一 writer / 確定状態保全**の中核である。
確定章 (aggregate=確定/対象外 の終端カテゴリ) の frontmatter に `status: confirmed` を付与し、
C11 hook (guard-confirmed-chapter-overwrite) はこのマーカー + spec-state.json のセル状態を
判定ソースとして誤上書きを fail-closed で遮断する。本 writer は spec-state.json を書換えず
(ヒアリング継続やドキュメント再取得はしない)、入力を章へ組み立てる純関数群として実装する。

入力形状 (plugin 共有契約・apply-spec-transition.py / validate-coverage-matrix.py と一致):
  spec-state.json: categories / platforms / matrix / qa_log / approval_log /
                   category_aggregate / targets(target_id[, category[, also_categories]])
  fetched-references.json: references[{target_id, source_url, official_host,
                   official_publisher, version|last_updated, retrieved_at, latest_checked_at, summary}]

出力形状 (C11 hook の判定ソース):
  各章 <category>.md の frontmatter に status(confirmed|draft) / category / aggregate /
  spec_cells([<cat>.<pf>, ...]) / serves_goals([G1, ...]) を付与し、本文にカテゴリ別収集状態表
  (未収集/対象外+理由/確定+qa_ref)・設計知識参照ポインタ・最新ドキュメント出典表を含める。
  index.md が全章と集約状態を相互参照する。

入口ゲート: compile は書き込みの前に validate-design-knowledge-refs.py を呼び、
qa_log[].design_applications[].knowledge_ref が実在の card / 見出しを指すことを確かめる。

要件 C9 (上位概念 anchor): spec-state.json の requirements_foundation (U1-U9) を
`00-requirements-definition.md` (要件定義書=憲法) として**最初の章**に生成し、各技術章 frontmatter
の serves_goals (セル serves_goals の集約) で全章を上位概念へトレース (anchor) する。index.md は
要件定義書を先頭に相互参照する。requirements_foundation 不在の spec-state でも空落ちせず draft 章を出す。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from functools import cached_property
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import NamedTuple
from urllib.parse import urlparse

# --- plugin 共有定数 (apply-spec-transition.py / validate-coverage-matrix.py と SSOT 整合) ---
CANONICAL_PLATFORMS = (
    "web",
    "mobile",
    "tablet",
    "desktop-windows",
    "desktop-linux",
    "desktop-macos",
)
PLATFORM_LABELS = {
    "web": "Web",
    "mobile": "モバイル",
    "tablet": "タブレット",
    "desktop-windows": "デスクトップ (Windows)",
    "desktop-linux": "デスクトップ (Linux)",
    "desktop-macos": "デスクトップ (macOS)",
}
CELL_STATES = {"未収集", "対象外", "確定"}
# 集約状態 (真理値表 4 値)。confirmed 章 = 終端 (確定/対象外)、draft 章 = 進行中 (未着手/収集中)。
TERMINAL_AGGREGATES = {"確定", "対象外"}

# カテゴリ → 設計知識参照ポインタ。SSOT は ref-system-design-knowledge/references/resource-map.yaml
# の read_when 記述。ハードコード写像は resource-map とドリフトし「カテゴリは一例・マトリクスが本質」
# 原則 (8 例に閉じる) を破るため、該当カテゴリ id を read_when 文字列にマッチさせて設計知識 .md を
# 実行時導出する (category_design_refs)。非正準カテゴリでも空落ちさせず汎用ポインタを添える。
DESIGN_REF_BASE = "ref-system-design-knowledge/references"
_COMPILER_PATH = Path(__file__).resolve()
_PLUGIN_ROOT = _COMPILER_PATH.parents[3]
# knowledge_ref の実在ゲート。判定規則は validator が SSOT で、compile はここへ複製しない。
KNOWLEDGE_REF_VALIDATOR = _PLUGIN_ROOT / "scripts" / "validate-design-knowledge-refs.py"
_KNOWLEDGE_RULES = _PLUGIN_ROOT / "scripts" / "_knowledge_input.py"


def _exec_knowledge_rules(rules_bytes: bytes, rules_path: Path) -> ModuleType:
    """_knowledge_input.py の bytes を module にする。sys.modules には載せない (hook と試験は別の木の compile も読む)。"""
    module = ModuleType("_knowledge_input")
    module.__file__ = str(rules_path)
    # Python ソースの最初の読込は組込みの compile(bytes) が BOM と改行を扱う。
    exec(compile(rules_bytes, str(rules_path), "exec", dont_inherit=True), vars(module))
    return module


# 生成証跡に記録するパスの形の規則。validator が参照名を照らす規則と同じ関数 (project_relative_problem)。
# 形の照合は章を描かないので、描画の資産として毎回読む _ChapterSources とは別に、読み込み時に 1 度読む。
_PATH_RULES = _exec_knowledge_rules(_KNOWLEDGE_RULES.read_bytes(), _KNOWLEDGE_RULES)


class CompileError(Exception):
    """入力契約違反 (必須キー欠落等) を検出したときに送出する。"""


def _resource_map_read_when(text: str) -> list[tuple[str, str]]:
    """resource-map の list 構造から (file, read_when) 対を抽出する。"""
    pairs: list[tuple[str, str]] = []
    cur_file: str | None = None
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("- "):
            s = s[2:].strip()
        if s.startswith("file:"):
            cur_file = s[len("file:") :].strip()
        elif s.startswith("read_when:") and cur_file:
            pairs.append((cur_file, s[len("read_when:") :].strip()))
            cur_file = None
    return pairs


class _ChapterSources:
    """1 回のコンパイルで描画と生成契約 ID が共有する配布資産。"""

    def __init__(self) -> None:
        self._frozen = False
        self._texts: dict[str, str | None] = {}
        # 読んだ bytes の SHA-256 (読めなかった資産は None)。knowledge_ref の実在ゲートが同じ資産を
        # 確かめた中身と、ここで描画と版に使う中身が同じことを照らす (compile_inputs)。
        self._digests: dict[str, str | None] = {}
        rules_path = (_PLUGIN_ROOT / "scripts" / "_knowledge_input.py").resolve()
        if not rules_path.is_relative_to(_PLUGIN_ROOT):
            raise CompileError(f"章の生成資産がプラグイン外を参照している: {rules_path}")
        rules_bytes = rules_path.read_bytes()
        self.knowledge_rules = _exec_knowledge_rules(rules_bytes, rules_path)
        rules_key = rules_path.relative_to(_PLUGIN_ROOT).as_posix()
        self._digests[rules_key] = _sha256(rules_bytes)
        self._texts[rules_key] = self.knowledge_rules.knowledge_text(rules_bytes)
        self._read(_COMPILER_PATH)
        knowledge = _PLUGIN_ROOT / "skills" / DESIGN_REF_BASE
        resource_map = self._read(knowledge / "resource-map.yaml")
        catalog_path = (knowledge / "knowledge-catalog.json").resolve()
        catalog = self._read(catalog_path)
        try:
            data = json.loads(catalog or "")
        except json.JSONDecodeError:
            data = {}
        self.catalog = data if isinstance(data, dict) else {}
        self._order_path = (_PLUGIN_ROOT / "scripts" / "validate-knowledge-graph.py").resolve()
        self._order_source = self._read(self._order_path)
        self._doctrine_source = self._read(knowledge / "doctrine-anchor-registry.json")

        # 索引には card とあわせて運用手順書も載る。catalog 不正時も既定の手順書を除く。
        lifecycle = self.catalog.get("lifecycle_ref") or "open-world-knowledge-lifecycle.md"
        self.card_matches = [
            (filename, when)
            for filename, when in _resource_map_read_when(resource_map or "")
            if filename.endswith(".md") and when and filename != lifecycle
        ]
        self.cards = {filename: self._read(knowledge / filename) for filename, _ in self.card_matches}
        # knowledge_ref の実在ゲートが判定に読む資産の集合。手で選んだ key を並べず、ゲートと同じ
        # データ (この描画が読んだ _knowledge_input.py の KNOWLEDGE_REF_GATE_ASSETS) から取る。
        # gate_digests は compile も描画と版に読んだ資産の SHA-256 (読めなければ None)。読まない資産
        # (ゲートの script 自身) は照らす中身を持たないので、鍵の集合 (gate_assets) にだけ入る。
        self.gate_assets = tuple(self.knowledge_rules.KNOWLEDGE_REF_GATE_ASSETS)
        self.gate_digests: dict[str, str | None] = {}
        for key in self.gate_assets:
            try:
                own = (_PLUGIN_ROOT / key).resolve().relative_to(_PLUGIN_ROOT).as_posix()
            except ValueError as exc:
                raise CompileError(f"実在ゲートの判定資産がプラグイン外を参照している: {key}") from exc
            if own in self._digests:
                self.gate_digests[key] = self._digests[own]
        self._frozen = True

    def _read(self, path: Path) -> str | None:
        path = path.resolve()
        try:
            key = path.relative_to(_PLUGIN_ROOT).as_posix()
        except ValueError as exc:
            raise CompileError(f"章の生成資産がプラグイン外を参照している: {path}") from exc
        if key not in self._texts:
            if self._frozen:
                raise CompileError(f"章の生成資産が初期化時に登録されていない: {key}")
            self._texts[key] = self._digests[key] = None
            try:
                data = path.read_bytes()
            except OSError:
                return None
            self._digests[key] = _sha256(data)
            try:
                self._texts[key] = self.knowledge_rules.knowledge_text(data)
            except UnicodeDecodeError:
                pass
        return self._texts[key]

    def asset_key(self, path: Path) -> str | None:
        """path が版に入る資産ならその key、そうでなければ None。

        資産かどうかは symlink を解いた実パスで決める。project の `plugins/<name>` を install 先への
        symlink にした利用側でも、字面の path と同じ資産を指せば版が受け持つ。plugin root の下でも、
        初期化時に読んでいないファイル (README.md など) は版に入らないので None を返す。
        """
        try:
            key = path.relative_to(_PLUGIN_ROOT).as_posix()
        except (OSError, RuntimeError, ValueError):
            return None
        return key if key in self._texts else None

    def asset_digest(self, key: str) -> str | None:
        return self._digests.get(key)

    @cached_property
    def knowledge_file_order(self) -> list[str]:
        """C14 の位相順を使う。catalog を利用できなければ resource-map の記載順へ倒す。"""
        if self._order_source is None:
            return []
        try:
            module = ModuleType("_validate_knowledge_graph")
            module.__file__ = str(self._order_path)
            # ハッシュに使った正規化済みソースを実行する (別読込や .pyc を経由しない)。
            exec(compile(self._order_source, module.__file__, "exec", dont_inherit=True), vars(module))
            findings, result = module.validate_knowledge(self.catalog)
        except (AttributeError, ImportError, TypeError, ValueError):
            return []
        if findings:
            return []
        by_id = {
            entry.get("knowledge_id"): entry.get("file")
            for entry in self.catalog.get("entries") or []
            if isinstance(entry, dict)
        }
        return [by_id[key] for key in result.get("topo_order") or [] if by_id.get(key)]

    @cached_property
    def doctrine_registry(self) -> dict:
        try:
            return json.loads(self._doctrine_source or "")
        except json.JSONDecodeError as exc:
            raise CompileError(f"doctrine-anchor-registry.json を読めない: {exc}") from exc

    def version(self) -> str:
        # JSON の null と空文字で、読めなかった資産と空ファイルを区別する。
        payload = json.dumps(sorted(self._texts.items()), ensure_ascii=False, separators=(",", ":"))
        return f"compile-v1:{hashlib.sha256(payload.encode('utf-8')).hexdigest()}"


def category_design_refs(cat_id: str, *, sources: _ChapterSources) -> list[str]:
    """read_when にカテゴリ id が現れる card を C14 の順に返す。"""
    refs = dict.fromkeys(fname for fname, when in sources.card_matches if cat_id in when)
    # catalog に無い file は resource-map の記載順のまま後ろに置く (sorted は安定)。
    rank = {fname: i for i, fname in enumerate(sources.knowledge_file_order)}
    return sorted(refs, key=lambda f: rank.get(f, len(rank)))


# --------------------------------------------------------------------------- #
# 集約状態 (真理値表・validate-coverage-matrix.py._derive_aggregate と同一定義)  #
# --------------------------------------------------------------------------- #
def derive_aggregate(cells: list[str]) -> str:
    """セル状態集合からカテゴリ集約状態を真理値表で導出する。

    全セル未収集 -> 未着手 / 全セル対象外 -> 対象外 /
    未収集混在 -> 収集中 / それ以外で未収集0 -> 確定。
    """
    if not cells:
        return "未着手"
    if all(c == "未収集" for c in cells):
        return "未着手"
    if all(c == "対象外" for c in cells):
        return "対象外"
    if any(c == "未収集" for c in cells):
        return "収集中"
    return "確定"


# --------------------------------------------------------------------------- #
# spec-state 読み取りヘルパ                                                     #
# --------------------------------------------------------------------------- #
def _category_ids(spec: dict) -> list[str]:
    cats = spec.get("categories")
    if not isinstance(cats, list) or not cats:
        raise CompileError("spec-state: categories が非空配列でない")
    ids: list[str] = []
    for c in cats:
        if not isinstance(c, dict) or not c.get("id"):
            raise CompileError(f"spec-state: categories に id 欠落エントリ ({c!r})")
        ids.append(c["id"])
    return ids


def category_label(spec: dict, cat_id: str) -> str:
    for c in spec.get("categories", []):
        if isinstance(c, dict) and c.get("id") == cat_id:
            return c.get("label") or cat_id
    return cat_id


def _row(spec: dict, cat_id: str) -> dict:
    matrix = spec.get("matrix")
    if not isinstance(matrix, dict):
        raise CompileError("spec-state: matrix がオブジェクトでない")
    row = matrix.get(cat_id)
    if not isinstance(row, dict):
        raise CompileError(f"spec-state: matrix[{cat_id}] 行が存在しない")
    return row


def present_platforms(spec: dict, cat_id: str) -> list[str]:
    """カテゴリ行に存在する platform を canonical 順で返す。"""
    row = _row(spec, cat_id)
    return [pf for pf in CANONICAL_PLATFORMS if pf in row]


def cell_states(spec: dict, cat_id: str) -> list[str]:
    row = _row(spec, cat_id)
    return [row[pf].get("state") for pf in CANONICAL_PLATFORMS if pf in row]


def category_aggregate(spec: dict, cat_id: str) -> str:
    """集約状態を真理値表から導出する (宣言値ではなくセルから再計算し確定性を担保)。"""
    return derive_aggregate([s for s in cell_states(spec, cat_id) if s])


def chapter_status(aggregate: str) -> str:
    """章 frontmatter の確定マーカー。終端 (確定/対象外) は confirmed、進行中は draft。"""
    return "confirmed" if aggregate in TERMINAL_AGGREGATES else "draft"


def spec_cell_ids(spec: dict, cat_id: str) -> list[str]:
    """章に対応する spec-state マトリクスセル id (<category>.<platform>) を canonical 順で返す。"""
    return [f"{cat_id}.{pf}" for pf in present_platforms(spec, cat_id)]


# --------------------------------------------------------------------------- #
# 上位概念 (requirements_foundation) / serves_goals トレース — 要件 C9          #
# --------------------------------------------------------------------------- #
REQUIREMENTS_CHAPTER = "00-requirements-definition.md"


def requirements_foundation(spec: dict) -> dict:
    """spec-state.json の requirements_foundation を返す (不在時は空 dict)。"""
    rf = spec.get("requirements_foundation")
    return rf if isinstance(rf, dict) else {}


def foundation_status(spec: dict) -> str:
    """要件定義章の確定マーカー。requirements_foundation.confirmed が真なら confirmed。"""
    return "confirmed" if requirements_foundation(spec).get("confirmed") else "draft"


def chapter_serves_goals(spec: dict, cat_id: str) -> list[str]:
    """章 (カテゴリ) の serves_goals を、各セルの serves_goals の和集合として順序保持で返す。

    確定セルに付与された上位概念トレース (serves_goals) をカテゴリ粒度へ集約する。
    canonical platform 順に走査し、初出順で重複除去する。
    """
    row = _row(spec, cat_id)
    out: list[str] = []
    for pf in CANONICAL_PLATFORMS:
        cell = row.get(pf)
        if not isinstance(cell, dict):
            continue
        for gid in cell.get("serves_goals") or []:
            if isinstance(gid, str) and gid and gid not in out:
                out.append(gid)
    return out


# --------------------------------------------------------------------------- #
# 出典記録 (fetched-references) の章割り当て                                    #
# --------------------------------------------------------------------------- #
def _target_category_map(spec: dict) -> dict[str, list[str]]:
    """targets から target_id -> 出典を載せる章の列を作る (先頭が主たる category)。

    category を持たない target は含めない (その参照は未割当として index へ回る)。
    also_categories は category を持つ target にだけ意味を持ち、主章の後ろに宣言順で並ぶ。
    """
    out: dict[str, list[str]] = {}
    for t in spec.get("targets", []) or []:
        if not (isinstance(t, dict) and t.get("target_id") and t.get("category")):
            continue
        cats = [t["category"]]
        for c in t.get("also_categories") or []:
            if isinstance(c, str) and c and c not in cats:
                cats.append(c)
        out[t["target_id"]] = cats
    return out


def references_by_category(spec: dict, refs_data: dict) -> tuple[dict[str, list[dict]], list[dict]]:
    """fetched-references を章 (カテゴリ) 別に振り分ける。

    target の category が解決できる参照は該当章へ、also_categories で宣言した章にも
    同じ参照を載せる。解決できない参照は未割当 (index の全体出典一覧へ) として返す。
    戻り値は (章別 dict, 未割当 list)。
    """
    cat_map = _target_category_map(spec)
    by_cat: dict[str, list[dict]] = {}
    unassigned: list[dict] = []
    refs = refs_data.get("references")
    if not isinstance(refs, list):
        raise CompileError("fetched-references: references が配列でない")
    for ref in refs:
        if not isinstance(ref, dict) or not ref.get("target_id"):
            continue
        cats = cat_map.get(ref["target_id"])
        if cats:
            for cat in cats:
                by_cat.setdefault(cat, []).append(ref)
        else:
            unassigned.append(ref)
    return by_cat, unassigned


def _ref_version(ref: dict) -> str:
    return str(ref.get("version") or ref.get("last_updated") or "-")


def _ref_host(ref: dict) -> str:
    host = ref.get("official_host") or ""
    if not host and ref.get("source_url"):
        host = urlparse(ref["source_url"]).netloc
    return host or "-"


# --------------------------------------------------------------------------- #
# レンダリング (章 / index) — 純関数                                            #
# --------------------------------------------------------------------------- #
def render_frontmatter(spec: dict, cat_id: str) -> str:
    """章 frontmatter (確定マーカー) を組み立てる (C11 hook 判定ソース)。"""
    agg = category_aggregate(spec, cat_id)
    status = chapter_status(agg)
    cells = spec_cell_ids(spec, cat_id)
    serves = chapter_serves_goals(spec, cat_id)
    lines = [
        "---",
        f"status: {status}",
        f"category: {cat_id}",
        f"aggregate: {agg}",
        f"spec_cells: [{', '.join(cells)}]",
        f"serves_goals: [{', '.join(serves)}]",
        "---",
    ]
    return "\n".join(lines)


def render_state_table(spec: dict, cat_id: str) -> str:
    """カテゴリ別収集状態表 (未収集/対象外+理由/確定+qa_ref) を組み立てる。"""
    row = _row(spec, cat_id)
    lines = [
        "## カテゴリ別収集状態",
        "",
        "| プラットフォーム | 状態 | 根拠 |",
        "|---|---|---|",
    ]
    for pf in CANONICAL_PLATFORMS:
        cell = row.get(pf)
        plabel = PLATFORM_LABELS.get(pf, pf)
        if not isinstance(cell, dict):
            lines.append(f"| {plabel} ({pf}) | 未収集 | — |")
            continue
        state = cell.get("state", "未収集")
        if state == "確定":
            basis = f"確定質疑: {cell.get('qa_ref', '-')}"
            # qa_refs (追加の裏付け質疑) も併記する。セルは qa_ref を 1 件しか持てないため、
            # 話題が積み重なると先行する根拠が章から見えなくなる。serves_goals が「どの目的に
            # 資するか」を示すのに対し、qa_refs は「その主張がどの質疑に遡れるか」を示す。
            extra = [r for r in cell.get("qa_refs") or [] if r != cell.get("qa_ref")]
            if extra:
                joined = ", ".join(f"`{r}`" for r in extra)
                basis += (
                    f"。裏付け質疑 (`qa_refs`): {joined}"
                    " — 本章の「確定内容 (質疑録)」へ接地根拠として併記"
                )
            # 資するゴールを本文へも出す。frontmatter の serves_goals だけだと、章を読む
            # 人にも同期ゲートにも「この確定がどの上位概念に紐づくか」が本文から辿れず、
            # 要件 C9 の anchor が frontmatter の宣言だけで終わる。
            serves = [g for g in cell.get("serves_goals") or [] if isinstance(g, str)]
            if serves:
                basis += "。資するゴール: " + ", ".join(serves)
        elif state == "対象外":
            reason = cell.get("reason") or f"承認: {cell.get('approval_ref', '-')}"
            basis = f"理由: {_table_cell(reason)}"
        else:
            basis = "収集中 (未確定)"
        lines.append(f"| {plabel} ({pf}) | {state} | {basis} |")
    return "\n".join(lines)


_DEEP_CARD_SECTIONS = (
    ("目的", "目的"),
    ("解決する問題", "解決する問題"),
    ("適用条件", "適用条件"),
    ("非適用条件", "非適用条件"),
    ("トレードオフ・失敗モード", "トレードオフ・失敗モード"),
    ("目的達成への寄与", "goalへの寄与"),
)


def _render_markdown_card(filename: str, sources: _ChapterSources) -> list[str]:
    """C04 deep cardの目的適合情報を参照先から章本文へ実体化する。"""
    text = sources.cards[filename]
    if text is None:
        raise CompileError(f"設計知識cardを読めない: {filename}")
    # 節の切り方は knowledge_ref の検査とカードの深度検査と同じ規則に従う。
    rules = sources.knowledge_rules
    sections = rules.markdown_sections(text, "##")
    missing = [heading for heading, _ in _DEEP_CARD_SECTIONS if not sections.get(heading)]
    if missing:
        raise CompileError(f"設計知識card {filename} の深度項目欠落: {missing}")
    title = rules.markdown_title(text) or filename
    lines = [f"### {title}", "", f"- 出典カード: `{DESIGN_REF_BASE}/{filename}`"]
    for heading, label in _DEEP_CARD_SECTIONS:
        lines.extend(["", f"#### {label}", "", sections[heading]])
    return lines


def _candidate_applies_to_chapter(spec: dict, candidate: dict, cat_id: str) -> bool:
    categories = candidate.get("categories")
    if isinstance(categories, list) and categories:
        return cat_id in categories
    candidate_goals = set(candidate.get("serves_goals") or [])
    return bool(candidate_goals.intersection(chapter_serves_goals(spec, cat_id)))


def _render_candidate_card(candidate: dict) -> list[str]:
    card = candidate.get("card") or {}
    title = candidate.get("topic") or candidate.get("id") or "knowledge candidate"
    lines = [
        f"### {title}",
        "",
        f"- project candidate: `{candidate.get('id', '-')}` (`{candidate.get('status', '-')}`)",
        f"- 解決対象: {candidate.get('problem', '-')}",
    ]
    fields = (
        ("purpose", "目的"),
        ("problems", "解決する問題"),
        ("applies_when", "適用条件"),
        ("does_not_apply_when", "非適用条件"),
        ("tradeoffs", "トレードオフ"),
        ("failure_modes", "失敗モード"),
        ("goal_contribution", "goalへの寄与"),
    )
    for key, label in fields:
        value = card.get(key)
        lines.extend(["", f"#### {label}", ""])
        if isinstance(value, list):
            lines.extend(f"- {item}" for item in value)
        else:
            lines.append(str(value or "(未記入)"))
    return lines


def _render_design_application(spec: dict | None, cat_id: str) -> list[str]:
    """「この章でどう適用したか」を出す。無ければ空洞であることを隠さず書く。

    以下に続く card 本文は共有資産の逐語であり、同じ card を引く章どうしは byte 単位で
    一致する。それは異常ではなく当然で、だからこそ card だけを並べた節は「適用した」
    証拠になり得ない (機械注入したものを自分で適用の証拠として数える自己循環)。
    章固有性を担えるのは spec-state 側に書かれたこの記述だけなので、未記入なら
    節が空洞であることを本文に出す。
    """
    record = ((spec or {}).get("design_applications") or {}).get(cat_id)
    heading = ["### 本章での適用", ""]
    if not isinstance(record, dict) or not str(record.get("text") or "").strip():
        return heading + [
            "> **未記入** — 本章固有の適用記述が spec-state に無い。"
            "以下の card 本文は共有資産の逐語であり、同じ card を引く他章と一致する。"
            "この節は現時点で「参照した」ことしか示しておらず、「適用した」証拠ではない。",
            "",
        ]
    meta = []
    if record.get("basis"):
        meta.append(f"根拠の性質: {BASIS_LABELS.get(record['basis'], record['basis'])}")
    if record.get("recorded_at"):
        meta.append(f"記録時刻: {record['recorded_at']}")
    body = heading + [*_verbatim(str(record["text"]).strip()), ""]
    if meta:
        body.extend([f"- ({' / '.join(meta)})", ""])
    return body


#: 抜粋の上限。超える回答は正本 (`## 確定内容 (質疑録)`) を読ませる。
#: 「どの確定の話か」を見失わない程度の手掛かりだけを残す長さにする。
_ANSWER_EXCERPT_LIMIT = 80


def _qa_answer_pointer(qa: dict, ref: str) -> str:
    """確定要件の「所在」を示す。本文の再掲はしない。

    同じ章の `## 確定内容 (質疑録)` が回答を逐語で描いているので、ここで丸ごと再掲すると
    1 章に同一文が 2 回出る。正本を 1 箇所に保ち、ここからは参照と手掛かりだけを出す。
    qa 本文が無い場合は定型文で緑化せず、欠落をそのまま見せる (fail-visible)。
    """
    answer = qa.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        return "(qa_log 本文欠落)"
    # 抜粋は先頭 1 行だけ。複数行の回答を潰して 1 行に詰めると原文と紛らわしくなる。
    head = answer.strip().splitlines()[0].strip()
    truncated = len(head) > _ANSWER_EXCERPT_LIMIT or head != answer.strip()
    if len(head) > _ANSWER_EXCERPT_LIMIT:
        head = head[:_ANSWER_EXCERPT_LIMIT]
    if truncated:
        # 切り詰めた事実を隠さない。読み手が「これで全部」と誤読すると解釈がずれる。
        return f"「{head}…」 (全文は本章「確定内容 (質疑録)」の `{ref}` を正本とする)"
    return f"「{head}」 (正本: 本章「確定内容 (質疑録)」の `{ref}`)"


def _confirmed_cells_by_qa_ref(spec: dict, cat_id: str) -> list[tuple[str, list[str]]]:
    """確定セルの (主たる接地根拠 qa_ref, 対応セル) を canonical platform 順・初出順で返す。"""
    row = _row(spec, cat_id)
    cells_by_ref: dict[str, list[str]] = {}
    for pf in CANONICAL_PLATFORMS:
        cell = row.get(pf)
        if not isinstance(cell, dict) or cell.get("state") != "確定":
            continue
        ref = cell.get("qa_ref")
        if isinstance(ref, str) and ref:
            cells_by_ref.setdefault(ref, []).append(pf)
    return list(cells_by_ref.items())


def _indent(lines: list[str], depth: int) -> list[str]:
    pad = "  " * depth
    return [f"{pad}{line}" if line else "" for line in lines]


def _render_qa_design_applications(spec: dict, cat_id: str) -> list[str]:
    """確定判断 (qa_ref) ごとに、記録された設計原則の採否を描く。

    `### 本章での適用` は章単位の記述で、どの確定判断にどの原則を採ったかまでは示せない。
    ここは spec-state の `qa_log[].design_applications` (原則・採否・章固有の根拠・
    トレードオフ) を、その qa_ref と対応セルへ束縛して写す。記録の無い確定判断に
    compile が定型の「適用済み」文を補うと、card を並べただけの章が適用の証拠に化ける。
    だから未記録は `unrecorded` と書き、C05 が finding として拾えるようにする。
    """
    confirmed = _confirmed_cells_by_qa_ref(spec, cat_id)
    qa = _qa_index(spec)
    lines = ["### 確定判断ごとの原則採否", ""]
    if not confirmed:
        return lines + ["- (確定セルなし。本章は対象外または収集中のため、上記原則の適用先は未確定)"]
    for ref, cells in confirmed:
        entry = qa.get(ref) or {}
        lines.extend(
            [
                f"- 確定内容 `{ref}` (対応セル: {', '.join(cells)})",
                f"  - 確定要件: {_qa_answer_pointer(entry, ref)}",
            ]
        )
        applications = [
            a for a in entry.get("design_applications") or [] if isinstance(a, dict)
        ]
        if not applications:
            lines.extend(
                [
                    "  - 設計解釈の記録経路: `unrecorded`",
                    "  - 設計原則の採否根拠: (未記録 — qa_log[].design_applications を"
                    " writer 経由で補完すること)",
                ]
            )
            continue
        # 対話で記録したものと、旧 state へ後から補った記録 (legacy_backfill) を区別して見せる。
        # C05 は後者を回答との適合で再照合するので、ここで潰すと再照合の対象が見えなくなる。
        provenance = entry.get("design_application_provenance")
        if isinstance(provenance, dict):
            lines.append(
                f"  - 設計解釈の記録経路: `{provenance.get('mode', '-')}` "
                f"(`{provenance.get('writer', '-')}`)"
            )
        else:
            lines.append("  - 設計解釈の記録経路: `dialogue`")
        for application in applications:
            label = f"- 原則 (`{application.get('knowledge_ref') or '-'}`):"
            lines.extend(_indent(_bullet_verbatim(label, application.get("principle") or "(未記入)"), 1))
            lines.append(f"    - 採否: `{application.get('applicability') or '-'}`")
            lines.extend(
                _indent(_bullet_verbatim("- 章固有の根拠:", application.get("rationale") or "(未記入)"), 2)
            )
            lines.append("    - トレードオフ:")
            tradeoffs = [t for t in application.get("tradeoffs") or [] if str(t).strip()]
            for tradeoff in tradeoffs or ["(未記入)"]:
                lines.extend(_indent(_bullet_verbatim("-", tradeoff), 3))
    goals = chapter_serves_goals(spec, cat_id)
    if goals:
        lines.append(f"- 資するゴール: {', '.join(goals)}")
    return lines


def render_design_refs(
    cat_id: str, spec: dict | None = None, *, sources: _ChapterSources
) -> str:
    """設計知識をpathだけでなく、目的達成に使える意味項目まで章へ描画する。"""
    refs = category_design_refs(cat_id, sources=sources)
    lines = [
        "## 適用された設計知識",
        "",
        # card を実装証拠と読み違えると、設計採用のつもりで書いた `採否: applied` が
        # 「検証済み」の意味に育ってしまう。規範の所在を節の先頭で明示しておく。
        "> 以下の deep knowledge card は設計判断を支援する**非規範の参考資料**であり、"
        "実装済み・検証済みの証拠ではない。カード内の `採否: applied` は設計採用を意味し、"
        "実装状態は意味しない。規範となる差分は本章の To-Be / Delta 節と参照先仕様で管理する。",
        "",
    ]
    lines.extend(_render_design_application(spec, cat_id))
    if not refs:
        # card 0 件には意味の異なる2状態がある — まだ選んでいない (未着手) か、
        # 引ける card が無いと調べた上で確定した (不在の確定) か。両者を同じ文言に畳むと、
        # 章固有の適用記述が「0件は収集漏れではない」と述べている直下に
        # 「選定・深化してから確定する」という未着手の断り書きが並び、章が自分と矛盾する。
        # 適用記述の有無でどちらかを判別できるので、分岐して書き分ける。
        explained = str(
            (((spec or {}).get("design_applications") or {}).get(cat_id) or {}).get("text")
            or ""
        ).strip()
        if explained:
            lines.append(
                f"- `{DESIGN_REF_BASE}/resource-map.yaml` "
                "(本章へ引く card は 0 件。未着手ではなく、上の適用記述で"
                "0 件である理由を述べた上での確定である)"
            )
        else:
            lines.append(
                f"- `{DESIGN_REF_BASE}/resource-map.yaml` "
                "(resource-map 未定義。関連cardを選定・深化してから確定する)"
            )
    else:
        for index, filename in enumerate(refs):
            if index:
                lines.extend(["", "---", ""])
            lines.extend(_render_markdown_card(filename, sources))

    if spec is not None:
        candidates = [
            candidate
            for candidate in spec.get("knowledge_candidates", []) or []
            if isinstance(candidate, dict)
            and candidate.get("status") in {"deepened", "promoted"}
            and _candidate_applies_to_chapter(spec, candidate, cat_id)
        ]
        for candidate in candidates:
            lines.extend(["", "---", ""])
            lines.extend(_render_candidate_card(candidate))
        lines.extend(["", "---", ""])
        lines.extend(_render_qa_design_applications(spec, cat_id))
    return "\n".join(lines)


def render_citations(refs: list[dict], *, empty_note: str) -> str:
    """最新ドキュメント出典表を組み立てる (R2-render の最新ドキュメント出典反映)。"""
    lines = ["## 最新ドキュメント出典", ""]
    if not refs:
        lines.append(empty_note)
        return "\n".join(lines)
    lines.append("| 対象 | バージョン | 公式発行元 | 出典URL | 取得 | 最新確認 |")
    lines.append("|---|---|---|---|---|---|")
    for ref in refs:
        lines.append(
            "| {tid} | {ver} | {pub} ({host}) | {url} | {ret} | {chk} |".format(
                tid=ref.get("target_id", "-"),
                ver=_ref_version(ref),
                pub=ref.get("official_publisher", "-"),
                host=_ref_host(ref),
                url=ref.get("source_url", "-"),
                ret=ref.get("retrieved_at", "-"),
                chk=ref.get("latest_checked_at", "-"),
            )
        )
    return "\n".join(lines)


def render_doctrine_anchors(
    cat_id: str, spec: dict | None = None, *, sources: _ChapterSources
) -> str:
    """章の上流指針 (category → concern → authority) を doctrine registry から描画する。

    registry 自身が "C03 が各章生成時に category→concern→authority を上流判断として反映する"
    と宣言しているのに、従来 compile は resource-map の `.md` card しか引かず registry を
    一度も読まなかった。その結果 Apple HIG / Clean Architecture / OWASP ASVS / Google SRE の
    4 authority が章本文に現れず、上流指針が宣言だけで終わっていた。ここが唯一の描画経路。

    registry の mapping_rule に従い、未帰属 category は pending 例外が無い限り
    CompileError で保留する (勝手に空節を出して被覆漏れを隠さない)。

    ただし registry の転記だけでは、authority が章に「現れた」ことしか示せない。
    card レベルで先に判明したのと同じ空洞 — 機械注入したものを自分で適用の証拠として
    数える自己循環 — が doctrine レベルにも残る。それを塞ぐのが最終列で、
    spec-state の doctrine_applications にある章固有の記述だけがそこを埋められる。
    未記入なら空欄で濁さず「未記入」と本文に出す。
    """
    reg = sources.doctrine_registry
    concern_map = reg.get("category_concern_map") or {}
    by_id = {c.get("concern_id"): c for c in reg.get("concerns") or [] if isinstance(c, dict)}
    concern_ids = concern_map.get(cat_id)
    lines = ["## 上流指針 (doctrine anchors)", ""]
    if not concern_ids:
        pending = [
            e
            for e in reg.get("pending_exceptions") or []
            if isinstance(e, dict) and e.get("category") == cat_id
        ]
        if not pending:
            raise CompileError(
                f"doctrine anchor 未帰属カテゴリ: {cat_id} "
                "(category_concern_map に無く pending_exceptions にも無い。"
                "registry を更新してから compile する)"
            )
        # approved な pending 例外が concerns を解決していれば、その authority を上流指針として
        # 描く。プロジェクト固有カテゴリの確定を、全プロジェクト共通の category_concern_map へ
        # 昇格させずに章へ通す経路。未承認・concerns 無しは従来どおり暫定扱いに留める。
        resolved = next(
            (
                e
                for e in pending
                if e.get("approval_state") == "approved"
                and isinstance(e.get("concerns"), list)
                and e["concerns"]
            ),
            None,
        )
        if resolved is None:
            lines.append(DOCTRINE_PENDING_NOTE)
            for entry in pending:
                lines.append(
                    f"- owner: {entry.get('owner', '-')} / reason: {entry.get('reason', '-')} "
                    f"/ approval_state: {entry.get('approval_state', '-')}"
                )
            return "\n".join(lines)
        concern_ids = resolved["concerns"]
        lines.extend(
            [
                DOCTRINE_APPROVED_EXCEPTION_NOTE,
                f"- owner: {resolved.get('owner', '-')} / reason: {resolved.get('reason', '-')} "
                "/ approval_state: approved",
                "",
            ]
        )
    lines.extend(
        [
            "> 本章の設計判断が従う上流の正本 (1 concern 1 authority)。具体技術ではなく"
            "上流工程を導く規範であり、下位の技術選定は本節と矛盾してはならない。"
            f"正本: `{DESIGN_REF_BASE}/doctrine-anchor-registry.json`",
            "",
            "| 設計 concern | 上流の正本 (authority) | 導く範囲 | 出典 | 最終確認 "
            "| 本章の確定セルへの反映 |",
            "|---|---|---|---|---|---|",
        ]
    )
    applied = ((spec or {}).get("doctrine_applications") or {}).get(cat_id) or {}
    for cid in concern_ids:
        concern = by_id.get(cid)
        if not concern:
            raise CompileError(
                f"doctrine registry の整合性違反: category {cat_id} が参照する concern "
                f"{cid} が concerns に存在しない"
            )
        record = applied.get(cid) if isinstance(applied, dict) else None
        text = str((record or {}).get("text") or "").strip()
        # 表セルなので改行とパイプを潰す。原文は spec-state 側に残る。
        cell = text.replace("|", "\\|").replace("\n", " ") if text else "**未記入**"
        # 推定の記述が確定内容のように読めないよう、根拠の性質を本文と同じ表記で併記する。
        basis = (record or {}).get("basis") if text else None
        if basis:
            cell += f" (根拠の性質: {BASIS_LABELS.get(basis, basis)})"
        lines.append(
            "| {cid} | {auth} | {guides} | {src} | {chk} | {cell} |".format(
                cid=cid,
                auth=concern.get("authority", "-"),
                guides=concern.get("guides", "-"),
                src=concern.get("source_ref", "-"),
                chk=concern.get("last_checked_at", "-"),
                cell=cell,
            )
        )
    if any(
        not str((applied.get(cid) or {}).get("text") or "").strip() for cid in concern_ids
    ):
        lines.extend(["", DOCTRINE_BLANK_LEGEND])
    return "\n".join(lines)


# compile 自身が条件付きで出す凡例。条件が外れて消える側に回っても手書き注記ではないので、
# _carry_prose はこれを引き継がない (引き継ぐと、空欄を埋めた後も「未記入」の凡例が残る)。
DOCTRINE_BLANK_LEGEND = (
    "> **未記入** の行は、上流の正本を掲げただけで本章の確定内容へ反映した箇所を"
    "示せていない。表への出現は反映の証拠ではない。"
)
# pending 例外の注記 2 種も条件付きの生成文。承認や registry 更新で状態が進んだ後に
# 旧状態の注記が引き継がれると、章が「暫定」と「確定」を同時に名乗ってしまう。
DOCTRINE_PENDING_NOTE = (
    "> 本カテゴリは doctrine anchor 未帰属の pending 例外である "
    "(owner/reason/approval_state は registry を参照)。上流指針の確定まで"
    "本章の設計判断は暫定として扱う。"
)
DOCTRINE_APPROVED_EXCEPTION_NOTE = (
    "> 本カテゴリは共通シード (category_concern_map) 外のプロジェクト固有カテゴリで、"
    "approved な pending 例外として上流指針を確定している。"
)
GENERATED_PROSE_LINES = frozenset(
    {DOCTRINE_BLANK_LEGEND, DOCTRINE_PENDING_NOTE, DOCTRINE_APPROVED_EXCEPTION_NOTE}
)


def _qa_index(spec: dict) -> dict[str, dict]:
    """qa_log を id 索引にする (不正 entry は落とす)。"""
    return {
        e["id"]: e
        for e in spec.get("qa_log", []) or []
        if isinstance(e, dict) and isinstance(e.get("id"), str)
    }


BASIS_LABELS = {
    "user-decision": "利用者が代替案を見たうえで明示選択した決定",
    "observed-fact": "コード・設定・公式文書で検証できる観測事実",
    "agent-inference": "アシスタントの推定 (利用者確認も検証可能な出典も経ていない)",
}


# --------------------------------------------------------------------------- #
# 逐語の差し込み — spec-state の文字列を章の構造にしない                        #
# --------------------------------------------------------------------------- #
# qa の問・答や承認 note は利用者に見せた文面の逐語で、markdown の見出し (`### U1 …`)
# やフェンスを含むことがある。そのまま章へ流し込むと、逐語の一部が章の見出しになり、
# 保存則 (_split_blocks → _preserved_blocks) がそれを「章に蓄積された節」と取り違えて
# 永久に引き継ぐ。逐語を章の構造から切り離すのが本節の役割。
_STRUCTURAL_LINE = re.compile(
    r"^ {0,3}(?:#{1,6}(?:[ \t]|$)|`{3,}|~{3,}|=+[ \t]*$|-+[ \t]*$)"
)
_HEADING_LINE = re.compile(r"^ {0,3}(#{1,6})[ \t]+\S")
_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def _has_structure(value: str) -> bool:
    """章の構造として解釈される行 (ATX 見出し・フェンス・setext の下線) を含むか。"""
    return any(_STRUCTURAL_LINE.match(line) for line in value.splitlines())


def _fence(value: str) -> list[str]:
    """value を 1 つのフェンスに逐語で閉じ込める。

    フェンス長は本文中のバッククォート連の最長 + 1 (最低 3)。本文にフェンス行があっても
    外側のフェンスが先に閉じない。
    """
    runs = [len(m) for m in re.findall(r"`+", value)]
    fence = "`" * max(3, (max(runs) + 1) if runs else 3)
    return [f"{fence}text", *value.splitlines(), fence]


def _verbatim(value: str, *, force_fence: bool = False) -> list[str]:
    """spec-state の逐語を章本文へ置く。構造を持つ (または強制された) ときだけフェンスで囲む。

    構造を持たない逐語は従来どおりそのまま置く (太字・箇条書きの表示を保ち、既存章の差分を
    最小にする)。行頭の `#` をエスケープする案は採らない: 逐語が変わり、利用者に見せた文面と
    章の文面が一致しなくなる。
    """
    if force_fence or _has_structure(value):
        return _fence(value)
    return [value]


def _bullet_verbatim(label: str, value) -> list[str]:
    """箇条 `<label> <逐語>` を描く。逐語が構造を持つときは、箇条の中のフェンスへ置く。

    To-Be / Delta の箇条に入るゴール・やりたいこと・意思決定の問も spec-state の逐語で、
    行頭 `###` の行を含めば章の見出しになる。フェンスは箇条の続きとして 2 字下げる
    (CommonMark はフェンスの字下げ分を中身から除くので、表示される逐語は変わらない)。
    """
    text = str(value)
    body = _verbatim(text)
    if len(body) == 1:
        return [f"{label} {text}"]
    return [f"{label} 下のフェンス内の逐語", *(f"  {line}" if line else "" for line in body)]


def _table_cell(value) -> str:
    """表のセルへ逐語を置く。改行は `<br>` に、`|` は `\\|` にして 1 行に収める。

    表の行は 1 行で閉じる。改行がそのまま入ると表が切れ、続く行の行頭 `###` は章の
    見出しになる (逐語の見出しの漏れと同じ経路)。
    """
    lines = str(value).strip().splitlines() or [""]
    return "<br>".join(line.strip() for line in lines).replace("|", "\\|")


def _fence_mask(lines: list[str]) -> list[bool]:
    """各行がフェンス (開閉行を含む) の内側かを返す。

    閉じていないフェンスはフェンスとみなさない。CommonMark では文書末まで続くが、
    旧 compile が逐語を生で流し込んだ既存章には閉じないフェンスが残りうる。それを
    文書末までの 1 ブロックと読むと後続の節がすべて見えなくなり、保存則の判定が崩れる。
    本 compile が出すフェンスは常に閉じている。
    """
    mask = [False] * len(lines)
    i = 0
    while i < len(lines):
        m = _FENCE_OPEN.match(lines[i])
        if not m:
            i += 1
            continue
        mark = m.group(1)
        close = re.compile(r"^ {0,3}" + re.escape(mark[0]) + "{" + str(len(mark)) + r",}[ \t]*$")
        j = next((k for k in range(i + 1, len(lines)) if close.match(lines[k])), None)
        if j is None:
            i += 1
            continue
        for k in range(i, j + 1):
            mask[k] = True
        i = j + 1
    return mask


def _heading_spans(
    text: str, level: str, skip: frozenset[str] = frozenset()
) -> list[tuple[int, int, str]]:
    """フェンスの外にある見出し行を (行頭 offset, 行末 offset, strip 済み見出し) で返す。

    level は `##` / `###` / `####` のいずれか (その階層ちょうどに一致する)。
    skip に含まれる見出し (qa の逐語から漏れた見出し) は境界として数えない。
    """
    pattern = re.compile(rf"^{level}\s+\S")
    out: list[tuple[int, int, str]] = []
    offset = 0
    lines = text.split("\n")
    for line, fenced in zip(lines, _fence_mask(lines)):
        if not fenced and pattern.match(line) and line.strip() not in skip:
            out.append((offset, offset + len(line), line.strip()))
        offset += len(line) + 1
    return out


def _all_heading_lines(text: str, *, outside_fence_only: bool) -> list[str]:
    """## 〜 ##### の見出し行 (strip 済み) を出現順に返す。"""
    lines = text.split("\n")
    mask = _fence_mask(lines) if outside_fence_only else [False] * len(lines)
    pattern = re.compile(r"^#{2,5}\s+.+?\s*$")
    return [line.strip() for line, fenced in zip(lines, mask) if not fenced and pattern.match(line)]


def verbatim_headings(spec: dict | None) -> frozenset[str]:
    """spec-state の逐語 (_verbatim_texts) に行として現れる見出し。

    旧 compile は逐語を生で流し込んでいたため、これらの行が既存章の見出しとして残って
    いる。章に人が書き足した節と区別する根拠は「spec-state の逐語の中にその行がある」
    という機械的に確かめられる事実だけで、見出しの字面や位置からは推測しない。
    """
    found = set()
    for text in _verbatim_texts(spec):
        for line in text.splitlines():
            if _HEADING_LINE.match(line):
                found.add(line.strip())
    return frozenset(found)


def _foundation_verbatim_items(spec: dict) -> list[tuple[str, str]]:
    """To-Be / Delta が箇条に描く逐語 (ゴール・具体的にやりたいこと・意思決定の問) を (id, 文面) で返す。"""
    foundation = requirements_foundation(spec)
    items: list[tuple[str, str]] = []
    for key in ("goals", "concrete_intents"):
        for item in foundation.get(key) or []:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                items.append((str(item.get("id", "-")), item["text"]))
    for dec in spec.get("decisions", []) or []:
        if isinstance(dec, dict) and isinstance(dec.get("question"), str):
            items.append((str(dec.get("id", "-")), dec["question"]))
    return items


def _verbatim_texts(spec: dict | None) -> list[str]:
    """spec-state の逐語 (qa の問・答・出所と訂正 note、承認 note、章の適用記述、
    To-Be / Delta のゴール・具体的にやりたいこと・意思決定の問)。"""
    if not isinstance(spec, dict):
        return []
    texts: list[str] = []
    for entry in spec.get("qa_log", []) or []:
        if isinstance(entry, dict):
            texts += [entry[k] for k in ("question", "answer", "provenance") if isinstance(entry.get(k), str)]
            for c in entry.get("corrections") or []:
                if isinstance(c, dict) and isinstance(c.get("note"), str):
                    texts.append(c["note"])
    for entry in spec.get("approval_log", []) or []:
        if isinstance(entry, dict) and isinstance(entry.get("note"), str):
            texts.append(entry["note"])
    for record in (spec.get("design_applications") or {}).values():
        if isinstance(record, dict) and isinstance(record.get("text"), str):
            texts.append(record["text"])
    texts += [text for _, text in _foundation_verbatim_items(spec)]
    return texts


def spec_derived_lines(spec: dict | None) -> frozenset[str]:
    """spec-state だけから導ける行 (strip 済み): 逐語の各行と、compile が各 qa を描く行。

    旧 compile が漏らした見出しの直下に並ぶのは、流し込まれた逐語の続きと、compile 自身が
    qa ごとに描く行 (訂正・根拠の性質・回答時刻)、qa・承認の参照を描く定型の行
    (_REFERENCE_LINE。id を問わず照合する) だけである。見出しの字面が逐語と同じでも、
    直下にここに無い行があればそれは人が書いた節で、漏れとして片付けてはならない
    (_lost_headings)。

    描いた要素は複数行を含みうる (複数行の出所を埋め込んだ付帯行など) ので、行に割ってから
    比べる。付帯行は旧書式 (構造を持つ出所も括弧書きへ埋め込む) も含める。旧 compile は
    出所を 1 行へ埋め込んで描いたため、漏れた見出しの直下にはその書式の行が並ぶ。
    To-Be / Delta の箇条も旧書式 (`- **<id>**: <逐語>` の 1 行目) を含める。
    """
    if not isinstance(spec, dict):
        return frozenset()
    lines = {line.strip() for text in _verbatim_texts(spec) for line in text.splitlines()}
    for entry in spec.get("qa_log", []) or []:
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            rendered = _render_qa_entry(entry, entry["id"], role="質疑")
            rendered.append(_qa_meta_line(entry, fence_structured=False) or "")
            lines.update(line.strip() for item in rendered for line in item.splitlines())
    for item_id, text in _foundation_verbatim_items(spec):
        lines.update(line.strip() for line in f"- **{item_id}**: {text}".splitlines())
    lines.discard("")
    return frozenset(lines)


def verbatim_heading_shapes(spec: dict | None) -> dict[str, frozenset[tuple[tuple[str, ...], bool]]]:
    """逐語に行として現れる見出しごとに、その直下に続く逐語の行 (漏れの形) を返す。

    値は (続きの行, 逐語の末尾まで続くか) の集合。続きの行は、同じ逐語の中で次の見出しの
    手前までの行 (strip 済み。空行とフェンスの開閉行は除く)。旧 compile が漏らした見出しの
    直下には、この続きがそのまま並ぶ。逐語の末尾まで続いたときだけ、その後ろに compile が
    描く行が並びうる (_headings_with_underived_body)。

    付帯行の旧書式 (構造を持つ出所を括弧書きへ埋め込んだ行) も対象にする。旧 compile は
    出所をその書式で流し込んだので、出所の見出しの続きは付帯行の残りになる。
    """
    if not isinstance(spec, dict):
        return {}
    texts = list(_verbatim_texts(spec))
    for entry in spec.get("qa_log", []) or []:
        if isinstance(entry, dict):
            meta = _qa_meta_line(entry, fence_structured=False)
            if meta:
                texts.append(meta)
    shapes: dict[str, set[tuple[tuple[str, ...], bool]]] = {}
    for text in texts:
        lines = text.splitlines()
        mask = _fence_mask(lines)
        for k, line in enumerate(lines):
            if not _HEADING_LINE.match(line):
                continue
            cont: list[str] = []
            open_end = True
            for j in range(k + 1, len(lines)):
                if _HEADING_LINE.match(lines[j]) and (mask[k] or not mask[j]):
                    open_end = False
                    break
                body = lines[j].strip()
                if body and not _FENCE_OPEN.match(body):
                    cont.append(body)
            shapes.setdefault(line.strip(), set()).add((tuple(cont), open_end))
    return {h: frozenset(s) for h, s in shapes.items()}


def _render_corrections(entry: dict) -> list[str]:
    """凍結された答の本文に対する訂正を、本文の直後へ出す。

    question / answer は改竄防止で凍結されている。そのため本文の散文へ誤った値を書くと、
    凍結がそのまま「訂正できない誤り」になる。章だけを読む利用者は、反証済みの値を
    唯一の事実として受け取ってしまう。訂正を本文から離れた場所に置くと同じことが起きる
    ので、必ず答の直後に、本文より訂正が優先することを明示して出す。
    """
    corrections = entry.get("corrections") or []
    if not isinstance(corrections, list) or not corrections:
        return []
    lines = [
        "> **訂正あり** — 直上の答は凍結された記録であり、後から次の訂正が入っている。",
        "> 本文中の記述と食い違う場合は、訂正側が正である。",
        ">",
    ]
    for c in corrections:
        if not isinstance(c, dict):
            continue
        when = str(c.get("corrected_at") or "(時刻不明)")
        note = str(c.get("note") or "").strip() or "(内容未記入)"
        # 複数行の note は 2 行目以降も引用の中に置く。引用の外へ出た行は、行頭が `#` なら
        # 章の見出しになる (逐語の見出しの漏れと同じ経路)。
        first, *rest = note.splitlines()
        lines.append(f"> - `{when}` — {first}")
        lines.extend(f">   {line}".rstrip() for line in rest)
        # 計測値時刻の訂正はフィールド自体を書き換える (誤値を機械可読な位置に残さない)。
        # 何をどう変えたかを散文任せにせず、旧値と新値をそのまま出す。
        field = c.get("corrected_field")
        if field:
            before = c.get("previous_value")
            after = c.get("corrected_value")
            lines.append(
                f">   - 変更: `{field}` `{before!r}` → `{after!r}` "
                "(フィールドは訂正後の値。旧値はこの行にのみ残る)"
            )
    lines.append("")
    return lines


QA_ROLES = ("主たる接地根拠", "裏付け質疑", "この承認を名指ししている質疑")
# compile が qa を描くときの見出し。旧版の印 (` — 旧版（…）`) が付いても同じ (役割, id) と読む。
_QA_ROLE_HEADING = re.compile(
    r"^####\s+(" + "|".join(QA_ROLES) + r"):\s+`([^`]+)`(?:\s+—\s+旧版.*)?\s*$"
)


def _render_qa_entry(entry: dict | None, ref_id: str, *, role: str) -> list[str]:
    """1 質疑を章本文へ実体化する。不在参照は隠さず欠落として明示する。

    問・答は逐語で、見出しやフェンスを含むときはフェンスに閉じ込める (_verbatim)。
    置き換え済み (superseded_by を持つ) entry は、見出しに「旧版（置き換え先: <qa_id>）」の
    印を付け、問・答を常にフェンスに入れる。旧版の文面を現行の根拠と同じ見た目で出すと、
    章だけを読む人には、欠陥が見つかって問い直された問と現役の問の区別が付かない。
    """
    if entry is None:
        return [
            f"- **{role}** `{ref_id}` — **参照先が qa_log に存在しない** "
            "(接地根拠を辿れない。elicit 側で質疑を復元すること)",
            "",
        ]
    superseded_by = entry.get("superseded_by")
    heading = f"#### {role}: `{ref_id}`"
    if isinstance(superseded_by, str) and superseded_by:
        heading += f" — 旧版（置き換え先: `{superseded_by}`）"
    lines = [heading, ""]
    if isinstance(superseded_by, str) and superseded_by:
        when = entry.get("superseded_at") or "(時刻不明)"
        why = str(entry.get("superseded_note") or "").strip() or "(理由未記入)"
        first, *rest = why.splitlines()
        lines += [
            f"> **旧版** — この問答は `{superseded_by}` で置き換えられた (`{when}`)。",
            "> 下の問・答は凍結された記録の逐語で、現行の接地根拠ではない。現行の問答は置き換え先を参照すること。",
            f"> - 置き換えの理由: {first}",
            *(f">   {line}".rstrip() for line in rest),
            "",
        ]
    for label, key in (("問", "question"), ("答", "answer")):
        value = str(entry.get(key) or "").strip() or "(未記入)"
        lines.extend([f"**{label}**", "", *_verbatim(value, force_fence=bool(superseded_by)), ""])
        if key == "answer":
            lines.extend(_render_corrections(entry))
    meta = _qa_meta_line(entry)
    if meta is not None:
        lines.extend([meta, ""])
        prov = entry.get("provenance")
        if isinstance(prov, str) and _has_structure(prov):
            lines.extend([*_fence(prov.strip()), ""])
    return lines


def _qa_meta_line(entry: dict, *, fence_structured: bool = True) -> str | None:
    """qa の付帯行 (根拠の性質・出所・回答時刻)。どれも無ければ None。

    provenance は writer が任意項目として保持する (出所不明の回答を確定根拠にしないため)。
    basis は「その回答が誰の判断か」(利用者決定 / 観測事実 / アシスタントの推定) を
    機械可読に宣言する。章に出さないと、利用者が選んだ結論とアシスタントの推定が
    読者にとって同じ見た目になる。

    出所が構造を持つ (複数行で見出し等を含む) ときは、1 行の括弧書きへ埋め込まずフェンスへ
    出す (_render_qa_entry)。fence_structured=False は埋め込んでいた旧 compile の書式で、
    旧 compile の漏れを見分ける spec_derived_lines だけが使う。
    """
    prov = entry.get("provenance")
    answered_at = entry.get("answered_at")
    basis = entry.get("basis")
    if not (prov or answered_at or basis):
        return None
    prov_fenced = fence_structured and isinstance(prov, str) and _has_structure(prov)
    meta = []
    if basis:
        meta.append(f"根拠の性質: {BASIS_LABELS.get(basis, basis)}")
    if prov:
        meta.append("出所: 下のフェンス内の逐語" if prov_fenced else f"出所: {prov}")
    if answered_at:
        meta.append(f"回答時刻: {answered_at}")
    return f"- ({' / '.join(meta)})"


def _chapter_approval_refs(spec: dict, cat_id: str) -> list[str]:
    """その章の対象外セルが引用している承認 id を、重複なく出現順で返す。"""
    row = _row(spec, cat_id)
    refs: list[str] = []
    for pf in CANONICAL_PLATFORMS:
        cell = row.get(pf)
        if not isinstance(cell, dict) or cell.get("state") != "対象外":
            continue
        ref = cell.get("approval_ref")
        if isinstance(ref, str) and ref and ref not in refs:
            refs.append(ref)
    return refs


def _approval_index(spec: dict) -> dict[str, dict]:
    """approval_log を id 索引にする (不正 entry は落とす)。"""
    return {
        e["id"]: e
        for e in spec.get("approval_log", []) or []
        if isinstance(e, dict) and isinstance(e.get("id"), str)
    }


def _referenced_qa_ids(spec: dict) -> set[str]:
    """決着済み (確定 / 対象外) セルが接地根拠として指している qa id の集合。

    qa_log は追記専用で、R4-reopen で主根拠から外れた qa や、supersede-qa で置き換えられた
    qa もそのまま残る。残ること自体は監査可能性のための設計だが、「今どの qa がセルを
    接地しているか」はセル側の qa_ref / qa_refs だけが正本であり、qa_log に在ることは
    現役であることを意味しない。
    """
    live: set[str] = set()
    for row in (spec.get("matrix") or {}).values():
        if not isinstance(row, dict):
            continue
        for cell in row.values():
            if not isinstance(cell, dict) or cell.get("state") not in ("確定", "対象外"):
                continue
            for ref in [cell.get("qa_ref"), *(cell.get("qa_refs") or [])]:
                if isinstance(ref, str) and ref:
                    live.add(ref)
    return live


def _qa_entries_naming(spec: dict, approval_id: str) -> list[tuple[str, dict]]:
    """その承認 id を逐語で名指ししている質疑を、qa_log の順に拾う。

    approval_log の entry は {id, note} だけで、どの質疑がその承認の実体かを指すキーを
    持たない。writer が承認と質疑を同じ turn で作る運用上、note か質疑側の本文の
    どちらかが相手の id を名指ししているのが常態なので、その名指しを関係として使う。
    推測で結び付けているのではなく「名指ししている」という検証可能な事実だけを根拠に
    する (節見出しでもそう呼ぶ)。

    セルから参照されているか・置き換え済みかで選別しない。選別すると、承認の実体である
    問答の本文が章から消える。どちらの状態かは描画側 (_render_named_qa) が事実として書く。
    """
    named: list[tuple[str, dict]] = []
    for entry in spec.get("qa_log", []) or []:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            continue
        blob = "\n".join(str(v) for v in entry.values() if isinstance(v, str))
        if approval_id in blob:
            named.append((entry["id"], entry))
    return named


def _render_named_qa(entry: dict, qa_id: str, live: set[str]) -> list[str]:
    """承認を名指ししている質疑 1 件を描く。

    どの決着済みセルからも参照されていない qa について、以前の実装は一律に
    「R4-reopen で差し替えられた旧版」と書いていた。しかし reopen_log は外した qa の id を
    持たず (from は状態名)、reopen で外れたのか、初めから裏付けに入っていなかったのかを
    記録から区別できない。証明できない来歴は書かず、確かめられる事実 (置き換えの記録の
    有無と、参照されていないこと) だけを書く。
    """
    lines = _render_qa_entry(entry, qa_id, role="この承認を名指ししている質疑")
    if qa_id not in live and not entry.get("superseded_by"):
        lines += [_UNREFERENCED_NOTE, ""]
    return lines


_UNREFERENCED_NOTE = (
    "- (参照状況: この質疑は現在どの決着済みセルの `qa_ref` / `qa_refs` からも参照されていない。"
    "置き換えの記録 (`superseded_by`) も無い。この承認を名指ししているという事実だけで本節に載せている)"
)


def _missing_approval_line(ref: str) -> str:
    """参照先が approval_log に無い承認を、隠さず欠落として示す行。"""
    return (
        f"- **承認** `{ref}` — **参照先が approval_log に存在しない** "
        "(承認範囲を辿れない。elicit 側で承認記録を復元すること)"
    )


def _seen_ref_line(ref: str) -> str:
    """同じ章の上掲に描いた裏付け質疑を、本文を繰り返さずに指す行。"""
    return f"- 裏付け質疑 `{ref}` — 本章の上掲に既出"


def _reference_line_pattern() -> re.Pattern:
    """compile が qa・承認の参照を描く定型の行 (上掲に既出・参照先が存在しない・参照状況の注記)。

    これらの行は参照の有無で描かれたり消えたりする。旧 compile が漏らした見出しの直下に
    並んでいても、参照を外した後の spec-state にはその id が残らないことがあるので、
    id を問わず定型の字面で照合する (_headings_with_underived_body)。
    """
    placeholder = "<id>"
    templates = [
        _seen_ref_line(placeholder),
        _missing_approval_line(placeholder),
        _UNREFERENCED_NOTE,
        *(_render_qa_entry(None, placeholder, role=role)[0] for role in QA_ROLES),
    ]
    return re.compile("|".join(re.escape(t).replace(re.escape(placeholder), "[^`]+") for t in templates))


_REFERENCE_LINE = _reference_line_pattern()


def _render_approval_head(ref: str, entry: dict) -> list[str]:
    """承認ブロックの見出しと note (逐語) を描く。"""
    note = str(entry.get("note") or "").strip() or "(承認範囲が未記入)"
    return [f"### 承認: `{ref}`", "", *_verbatim(note), ""]


def render_approvals(
    spec: dict,
    ref_ids: list[str],
    *,
    heading: str,
    intro: str,
    bound: dict[str, list[tuple[str, list[str]]]] | None = None,
) -> str:
    """章が引用している承認の本文を実体化する。

    従来 compile は承認を `appr-xxx-007` という **id 文字列だけ**で出しており (対象外セルの
    「承認: <id>」、要件定義章の「確定マーカー: status: confirmed」)、その承認が何をどこまで
    認めたものかは spec-state.json を開かないと分からなかった。章だけを読む人にとって、
    利用者が範囲を見た上で認めた確定と、アシスタントが埋めた確定が同じ見た目になる。
    本節はその承認範囲の実体であり、確定質疑に対する「確定内容 (質疑録)」と同じ役割を
    承認に対して果たす。

    `bound` は承認 id ごとの「その承認で確定した項目の根拠質疑」(要件定義書では
    effective_source_refs の U ごとの束縛) で、名指しの照合より先に描く。名指しは本文の
    文字列照合なので、前の承認の値を据え置いたと書いた質疑は前の承認の下に並び、承認の
    実体である質疑が自分の承認の下に現れないことがある。束縛は writer が検証した構造なので、
    承認とその実体の対応をそのまま示せる。束縛で描いた質疑は、同じ承認の下で名指しとして
    重ねて描かない。
    """
    lines = [f"## {heading}", "", f"> {intro}", ""]
    if not ref_ids:
        lines.append("- (本章が引用している承認記録なし)")
        return "\n".join(lines)
    index = _approval_index(spec)
    qa = _qa_index(spec)
    live = _referenced_qa_ids(spec)
    for ref in ref_ids:
        entry = index.get(ref)
        if entry is None:
            lines += [_missing_approval_line(ref), ""]
            continue
        lines += _render_approval_head(ref, entry)
        shown: set[str] = set()
        for qa_id, items in (bound or {}).get(ref, []):
            role = f"この承認で確定した {'・'.join(items)} の根拠質疑"
            lines.extend(_render_qa_entry(qa.get(qa_id), qa_id, role=role))
            shown.add(qa_id)
        for qa_id, qa_entry in _qa_entries_naming(spec, ref):
            if qa_id not in shown:
                lines.extend(_render_named_qa(qa_entry, qa_id, live))
    return "\n".join(lines)


def render_confirmed_content(spec: dict, cat_id: str) -> str:
    """確定セルの接地根拠 (質疑録) を章本文へ実体化する。

    従来 compile は「確定質疑: qa-xxx-001」という **id 文字列だけ**を状態表へ出し、その id が
    指す実際の問答を章のどこにも展開しなかった。状態表の但し書きが「本章の『確定内容
    (質疑録)』へ併記」と宣言している節がそもそも生成されておらず、章を読んでも何が確定した
    のか分からない (= 章本文の空洞化)。本節がその宣言先の実体である。
    """
    row = _row(spec, cat_id)
    qa = _qa_index(spec)
    lines = [
        "## 確定内容 (質疑録)",
        "",
        "> 本章の各確定セルが何を根拠に確定したかの実体。`qa_ref` が主たる接地根拠、"
        "`qa_refs` がそれを支える裏付け質疑であり、いずれも qa_log (spec-state.json) の"
        "逐語である。ここに現れない主張は本章の確定内容ではない。",
        "",
    ]
    confirmed = [
        pf
        for pf in CANONICAL_PLATFORMS
        if isinstance(row.get(pf), dict) and row[pf].get("state") == "確定"
    ]
    if not confirmed:
        lines.append("- (確定セルなし。全セルが対象外または未収集であり、確定内容を持たない)")
        return "\n".join(lines)
    seen: set[str] = set()
    for pf in confirmed:
        cell = row[pf]
        lines.extend([f"### {PLATFORM_LABELS.get(pf, pf)} ({pf})", ""])
        serves = [g for g in cell.get("serves_goals") or [] if isinstance(g, str)]
        if serves:
            lines.extend([f"- 資するゴール: {', '.join(serves)}", ""])
        primary = cell.get("qa_ref")
        if isinstance(primary, str) and primary:
            lines.extend(_render_qa_entry(qa.get(primary), primary, role="主たる接地根拠"))
            seen.add(primary)
        for ref in cell.get("qa_refs") or []:
            if not isinstance(ref, str) or ref == primary:
                continue
            if ref in seen:
                lines.extend([_seen_ref_line(ref), ""])
                continue
            lines.extend(_render_qa_entry(qa.get(ref), ref, role="裏付け質疑"))
            seen.add(ref)
    return "\n".join(lines).rstrip("\n")


def _chapter_decisions(spec: dict, cat_id: str, goals: list[str]) -> list[dict]:
    """章に効く確定意思決定 (category 一致、または serves_goals が章ゴールと交差) を返す。"""
    goalset = set(goals)
    out = []
    for dec in spec.get("decisions", []) or []:
        if not isinstance(dec, dict) or dec.get("status") != "confirmed":
            continue
        if dec.get("category") == cat_id or (set(dec.get("serves_goals") or []) & goalset):
            out.append(dec)
    return out


def render_to_be_delta(spec: dict, cat_id: str) -> str:
    """章が到達すべき状態 (To-Be) と、その達成を判定する受入条件 (Delta) を描画する。

    `render_design_refs` は「規範となる差分は本章の To-Be / Delta 節と参照先仕様で管理する」
    と本文で宣言しながら、その節を生成していなかった。参考資料 (非規範の card) しか本文が
    無ければ、何が規範なのか章から判別できない。本節は上位概念 U3/U4/U9 と確定 decisions を
    章ゴールで絞り込んだ射影であり、章の規範側の正本である。

    As-Is (現行実装の姿) は spec-state.json が保持しないため、ここでは創作しない。Delta は
    objectives の `measure` — 達成したことを機械的に判定できる観測点 — として描画する。
    """
    lines = ["## To-Be / Delta", ""]
    goals = chapter_serves_goals(spec, cat_id)
    if not goals:
        lines.append(
            "- (本章の確定セルに serves_goals が無く、上位概念への anchor を持たない。"
            "要件 C9 上これは drift 候補であり、確定前に serves_goals を付与すること)"
        )
        return "\n".join(lines)
    foundation = requirements_foundation(spec)
    goal_text = {
        g.get("id"): g.get("text", "")
        for g in foundation.get("goals") or []
        if isinstance(g, dict)
    }
    lines.extend(
        [
            "> 本章の**規範**。上位概念 (要件定義書 U3 ゴール / U4 目標 / U9 具体的やりたいこと) を"
            "本章の serves_goals で絞り込んだ射影であり、設計知識 card (非規範の参考資料) とは"
            "役割が異なる。As-Is (現行実装の姿) は spec-state.json の管轄外のため本節では断定せず、"
            "到達点と、その到達を判定する観測点だけを規範として置く。",
            "",
            "### 到達すべき状態 (To-Be)",
            "",
        ]
    )
    for gid in goals:
        lines.extend(_bullet_verbatim(f"- **{gid}**:", goal_text.get(gid, "(要件定義書に該当ゴールなし)")))

    objectives = [
        o
        for o in foundation.get("objectives") or []
        if isinstance(o, dict) and set(o.get("serves") or []) & set(goals)
    ]
    lines.extend(["", "### 受入条件 (Delta の判定点)", ""])
    if not objectives:
        lines.append("- (本章ゴールに紐づく目標 U4 が無い。受入条件が未定義である)")
    else:
        lines.extend(["| 目標 | 到達点 | 達成の観測点 (measure) |", "|---|---|---|"])
        for obj in objectives:
            lines.append(
                "| {oid} | {text} | {measure} |".format(
                    oid=obj.get("id", "-"),
                    text=_table_cell(obj.get("text", "-")),
                    measure=_table_cell(obj.get("measure", "-")),
                )
            )

    intents = [
        i
        for i in foundation.get("concrete_intents") or []
        if isinstance(i, dict) and set(i.get("serves") or []) & set(goals)
    ]
    if intents:
        lines.extend(["", "### 本章がかなえる具体的やりたいこと (U9)", ""])
        for intent in intents:
            lines.extend(_bullet_verbatim(f"- **{intent.get('id', '-')}**:", intent.get("text", "-")))

    decisions = _chapter_decisions(spec, cat_id, goals)
    lines.extend(["", "### 本章に効く確定意思決定", ""])
    if not decisions:
        lines.append("- (本章ゴールに効く確定 decision なし)")
    else:
        for dec in decisions:
            chosen_id = (dec.get("user_decision") or {}).get("option_id")
            chosen = next(
                (o for o in dec.get("options") or [] if o.get("id") == chosen_id), None
            )
            lines.extend(_bullet_verbatim(f"- **{dec.get('id', '-')}**:", dec.get("question", "-")))
            lines.append(
                f"  - 採択: {chosen.get('label') if chosen else chosen_id or '-'} "
                f"(`{chosen_id or '-'}`)"
            )
            if chosen and chosen.get("goal_fit"):
                lines.append(f"  - 目的適合: {chosen['goal_fit']}")
            if dec.get("qa_ref"):
                lines.append(f"  - 採択の接地根拠: `{dec['qa_ref']}`")
    return "\n".join(lines)


def render_chapter(
    spec: dict, cat_id: str, refs_by_cat: dict[str, list[dict]], *, sources: _ChapterSources
) -> str:
    """1 カテゴリ章の完全な Markdown を組み立てる。

    節順は「状態 → 上流指針 → 確定内容 → 規範 (To-Be/Delta) → 参考 (設計知識) → 出典」。
    規範を参考資料より前に置くのは、章を上から読んだときに非規範の card を先に読ませて
    「採否: applied」を実装証拠と読み違えさせないため。

    sources は版の算出と同じ 1 つを受け取る。ここで作り直すと、版に数えた資産と章に描いた
    資産が別の読込になり、その間に資産が変わると版と章が食い違う。
    """
    label = category_label(spec, cat_id)
    agg = category_aggregate(spec, cat_id)
    refs = refs_by_cat.get(cat_id, [])
    # 承認節は、対象外セルが承認 id を引いているときだけ置く。理由文で対象外にしたセルは
    # 状態表に理由の逐語が出ており空洞ではないので、そこへ空節を足しても情報が増えない。
    # 空洞になるのは状態表が「承認: <id>」としか言えないとき — すなわち approval_ref が
    # ある場合に限られる。
    appr_refs = _chapter_approval_refs(spec, cat_id)
    approvals = (
        [
            render_approvals(
                spec,
                appr_refs,
                heading="対象外の承認範囲",
                intro="本章の対象外セルが引用している承認の実体。状態表の「承認: <id>」だけでは、"
                "その承認が何をどこまで認めたものかを章から辿れない。",
            ),
            "",
        ]
        if appr_refs
        else []
    )
    parts = [
        render_frontmatter(spec, cat_id),
        "",
        f"# {label} ({cat_id})",
        "",
        f"- カテゴリ集約状態: **{agg}**",
        f"- 章確定マーカー: `status: {chapter_status(agg)}`",
        "",
        render_state_table(spec, cat_id),
        "",
        *approvals,
        render_doctrine_anchors(cat_id, spec, sources=sources),
        "",
        render_confirmed_content(spec, cat_id),
        "",
        render_to_be_delta(spec, cat_id),
        "",
        render_design_refs(cat_id, spec, sources=sources),
        "",
        render_citations(
            refs,
            empty_note="- (このカテゴリに割り当てた取得済みドキュメントなし。全体出典は index.md 参照)",
        ),
        "",
    ]
    return "\n".join(parts)


def _text_or_placeholder(s) -> str:
    if isinstance(s, dict) and s.get("status") == "not_applicable":
        return f"N/A — {s.get('reason') or '(理由未記入)'}"
    s = str(s or "").strip()
    return s if s else "(未記入)"


def _plain_value(value) -> str:
    """箇条・セルに置く値を 1 行の字面にする。配列は読点で繋ぎ、dict の repr を出さない。"""
    if isinstance(value, list):
        return "、".join(_plain_value(v) for v in value)
    if isinstance(value, dict):
        return "; ".join(f"{k}={_plain_value(v)}" for k, v in value.items())
    return str(value)


def _format_item(item) -> str:
    """foundation の箇条要素を描く。

    ``{id, role?, text}`` の object (U5 成功基準・U6 関係者・U8 制約) は
    ``**SH1** (運用者): 本文`` の形で描く。Python の dict の repr をそのまま出すと、読者に
    ``{'id': ...}`` という内部表現が見え、id での参照もしにくい。契約に無いキーも落とさずに
    ``[key=value]`` で添える (逐語を黙って捨てない)。文字列の要素は従来どおりそのまま描く。
    """
    if not isinstance(item, dict):
        return str(item)
    head = f"**{item['id']}**" if item.get("id") else ""
    if item.get("role"):
        head = f"{head} ({item['role']})".strip()
    text = str(item.get("text") or "").strip()
    body = f"{head}: {text}" if head and text else (head or text or "(未記入)")
    extra = [f"{k}={_plain_value(v)}" for k, v in item.items() if k not in {"id", "role", "text"}]
    return f"{body} [{'; '.join(extra)}]" if extra else body


def _bullet_list(items) -> list[str]:
    if isinstance(items, dict) and items.get("status") == "not_applicable":
        return [f"- N/A — {items.get('reason') or '(理由未記入)'}"]
    items = items or []
    if not items:
        return ["- (未記入)"]
    return [f"- {_format_item(x)}" for x in items]


def _format_amount(amount) -> str:
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        return "金額未確認"
    return str(int(amount)) if float(amount).is_integer() else str(amount)


def _format_cost_model(cost) -> str:
    """decision option の cost_model を読める 1 行にする。

    writer (``set-decision``) は cost_model を ``{category, amount, currency, billing_period, tco}``
    の object として検証する。そのまま埋め込むと dict の repr になるので、
    ``free 0 USD/monthly (TCO: …)`` の形に整える。object でない旧形 (文字列) はそのまま描く。
    """
    if not isinstance(cost, dict):
        return "-" if cost in (None, "") else str(cost)
    category = cost.get("category") or "-"
    price = f"{_format_amount(cost.get('amount'))} {cost.get('currency') or ''}".strip()
    period = cost.get("billing_period")
    text = f"{category} {price}" + (f"/{period}" if period else "")
    tco = str(cost.get("tco") or "").strip()
    return f"{text} (TCO: {tco})" if tco else text


def _join_or_dash(items) -> str:
    items = items or []
    return ", ".join(str(x) for x in items) if items else "-"


def _list_value(value) -> list:
    """foundation の配列値を返す。明示N/A markerは空配列として扱う。"""
    return value if isinstance(value, list) else []


def render_decisions(spec: dict) -> str:
    """AI推奨とユーザー確認を分離した意思決定支援表を描画する。"""
    decisions = spec.get("decisions")
    lines = ["## 意思決定支援 (decisions)", ""]
    if not isinstance(decisions, list) or not decisions:
        lines.append("- (意思決定支援の記録なし)")
        return "\n".join(lines)
    lines += [
        "| ID | 論点 | 状態 | 選択肢 (費用・適合・注意点) | AI推奨 | ユーザー決定 | 資するゴール "
        "| 判断に使った設計知識 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for decision in decisions:
        options: list[str] = []
        for option in decision.get("options") or []:
            evidence = ", ".join(option.get("evidence_refs") or [])
            options.append(
                "{id}:{label} / cost={cost} / free={free} / fit={fit} / pros={pros} / "
                "cons={cons} / risks={risks} / lock-in={lock} / ops={ops} / evidence={evidence}".format(
                    id=option.get("id", "-"), label=option.get("label", "-"),
                    cost=_table_cell(_format_cost_model(option.get("cost_model"))),
                    free=option.get("free_tier_limits", "-"),
                    fit=option.get("goal_fit", "-"), pros=", ".join(option.get("pros") or []),
                    cons=", ".join(option.get("cons") or []), risks=", ".join(option.get("risks") or []),
                    lock=option.get("lock_in", "-"), ops=option.get("ops_burden", "-"), evidence=evidence,
                )
            )
        rec = decision.get("recommendation") or {}
        rec_text = "-"
        if rec:
            rec_text = (
                f"{rec.get('option_id', '-')} — {rec.get('rationale', '-')} "
                f"(注意: {', '.join(rec.get('caveats') or [])}; confidence={rec.get('confidence', '-')}; "
                f"checked={rec.get('latest_checked_at', '-')})"
            )
        user = decision.get("user_decision") or {}
        user_text = (
            f"{user.get('option_id')} @ {user.get('confirmed_at')}"
            if isinstance(user, dict) and user.get("option_id") else "確認待ち"
        )
        refs = decision.get("knowledge_refs")
        refs_text = (
            "<br>".join(f"`{_table_cell(ref)}`" for ref in refs)
            if isinstance(refs, list) and refs else "-"
        )
        lines.append(
            f"| {decision.get('id', '-')} | {decision.get('question', '-')} | "
            f"{decision.get('status', '-')} | {'<br>'.join(options)} | {rec_text} | {user_text} | "
            f"{', '.join(decision.get('serves_goals') or []) or '-'} | {refs_text} |"
        )
    return "\n".join(lines)


def foundation_approval_refs(rf: dict) -> list[str]:
    """要件定義書の確定を支える承認 id を、現行の承認 → U1〜U9 の承認の順に重複なく返す。

    トップレベルの approval_ref は最新の改訂を認めた承認にすぎない。改訂で変えなかった U は、
    effective_source_refs.U<N>.approval_ref が指す前の承認で接地し続ける。トップレベルだけを
    描くと、その U を誰がどの範囲で認めたかが章から辿れず、前の compile が描いた承認の節が
    人の節として引き継がれて残る (spec-state と章の食い違い)。
    """
    refs: list[str] = []

    def add(ref: object) -> None:
        if isinstance(ref, str) and ref and ref not in refs:
            refs.append(ref)

    add(rf.get("approval_ref"))
    bindings = rf.get("effective_source_refs")
    if isinstance(bindings, dict):
        for n in range(1, 10):
            binding = bindings.get(f"U{n}")
            if isinstance(binding, dict):
                add(binding.get("approval_ref"))
    return refs


def foundation_bound_qa(rf: dict) -> dict[str, list[tuple[str, list[str]]]]:
    """effective_source_refs を、承認 id → [(根拠 qa id, [その qa で確定した U ...])] へ並べ替える。

    U1〜U9 の順に走査し、同じ承認の下で同じ qa を共有する U (共有 foundation QA) は 1 件に束ねる。
    qa_ref か approval_ref が文字列でない束縛は落とす (形状の検証は writer と coverage validator の責務)。
    """
    bound: dict[str, list[tuple[str, list[str]]]] = {}
    bindings = rf.get("effective_source_refs")
    if not isinstance(bindings, dict):
        return bound
    for n in range(1, 10):
        u = f"U{n}"
        binding = bindings.get(u)
        if not isinstance(binding, dict):
            continue
        qa_id, appr = binding.get("qa_ref"), binding.get("approval_ref")
        if not (isinstance(qa_id, str) and qa_id and isinstance(appr, str) and appr):
            continue
        rows = bound.setdefault(appr, [])
        for row_qa, items in rows:
            if row_qa == qa_id:
                items.append(u)
                break
        else:
            rows.append((qa_id, [u]))
    return bound


def render_requirements_definition(spec: dict) -> str:
    """要件定義書 (上位概念 U1-U9) を先頭章として組み立てる (要件 C9・憲法)。

    requirements_foundation を正本とし、不在/空でも空落ちさせず (未記入) を明示した draft を出す。
    以降の各技術章はこの章の goals へ frontmatter serves_goals でトレース (anchor) する。
    """
    rf = requirements_foundation(spec)
    status = foundation_status(spec)
    parts = [
        "---",
        f"status: {status}",
        "category: requirements-definition",
        "---",
        "",
        "# 要件定義書 (上位概念)",
        "",
        "> 本章は spec-state.json の requirements_foundation を正本とする、システム構築の憲法。",
        "> 以降の各技術章は frontmatter の serves_goals でここ (ゴール) へトレース (anchor) する。",
        "> 上位概念がブレなければ、仕様が整った後もブレない。",
        "",
        f"- 確定マーカー: `status: {status}`",
        "",
        "## U1 本質的目的 (essential_purpose)",
        "",
        _text_or_placeholder(rf.get("essential_purpose")),
        "",
        "## U2 背景 (background)",
        "",
        _text_or_placeholder(rf.get("background")),
        "",
        "## U3 ゴール (goals)",
        "",
    ]
    goals = _list_value(rf.get("goals"))
    if goals:
        parts += ["| ID | ゴール |", "|---|---|"]
        for g in goals:
            parts.append(f"| {g.get('id', '-')} | {g.get('text', '')} |")
    else:
        parts.append("- (未記入)")
    parts += ["", "## U4 目標 (objectives)", ""]
    objectives = _list_value(rf.get("objectives"))
    if objectives:
        parts += ["| ID | 目標 | 測定基準 | 資するゴール |", "|---|---|---|---|"]
        for o in objectives:
            parts.append(
                f"| {o.get('id', '-')} | {o.get('text', '')} | {o.get('measure') or '-'} | "
                f"{', '.join(o.get('serves') or []) or '-'} |"
            )
    else:
        parts.append("- (未記入)")
    parts += ["", "## U5 成功基準 (success_criteria)", ""]
    parts += _bullet_list(rf.get("success_criteria"))
    parts += ["", "## U6 ステークホルダー (stakeholders)", ""]
    parts += _bullet_list(rf.get("stakeholders"))
    scope = rf.get("scope") or {}
    parts += ["", "## U7 スコープ (scope)", ""]
    if isinstance(scope, dict) and scope.get("status") == "not_applicable":
        parts.append(f"- N/A — {scope.get('reason') or '(理由未記入)'}")
    else:
        parts += [
            f"- **対象 (in)**: {_join_or_dash(scope.get('in'))}",
            f"- **対象外 (out)**: {_join_or_dash(scope.get('out'))}",
        ]
    parts += ["", "## U8 制約 (constraints)", ""]
    parts += _bullet_list(rf.get("constraints"))
    parts += ["", "## U9 具体的にやりたいこと (concrete_intents)", ""]
    intents = _list_value(rf.get("concrete_intents"))
    if intents:
        parts += ["| ID | やりたいこと | 資するゴール |", "|---|---|---|"]
        for it in intents:
            serves = ", ".join(it.get("serves") or []) or "-"
            parts.append(f"| {it.get('id', '-')} | {it.get('text', '')} | {serves} |")
    else:
        parts.append("- (未記入)")
    # 憲法の確定根拠。status: confirmed という 1 語だけでは、誰がどの範囲を見た上で
    # 確定させたのかを章から辿れず、確定マーカーが自己申告になる。
    parts += [
        "",
        render_approvals(
            spec,
            foundation_approval_refs(rf),
            heading="確定の接地根拠 (承認)",
            intro="上の `status` を確定たらしめている利用者承認の実体。"
            "承認範囲がここに現れない項目は、本章の確定内容ではない。",
            bound=foundation_bound_qa(rf),
        ),
        "",
        render_decisions(spec),
        "",
    ]
    return "\n".join(parts)


def render_index(spec: dict, refs_by_cat: dict[str, list[dict]], unassigned: list[dict]) -> str:
    """全章 + カテゴリ集約状態を相互参照する index.md を組み立てる (R3-crosslink)。"""
    cat_ids = _category_ids(spec)
    rf = requirements_foundation(spec)
    lines = [
        "---",
        "kind: index",
        "---",
        "",
        "# システム構築仕様書 index",
        "",
        "収集マトリクス (カテゴリ×プラットフォーム) の各章と集約状態の相互参照。",
        "集約状態は 未着手 / 収集中 / 確定 / 対象外 の 4 値 (真理値表導出)。",
        "",
        "## 要件定義書 (上位概念・憲法)",
        "",
        f"- [要件定義書](./{REQUIREMENTS_CHAPTER}) — 上位概念 U1-U9 の正本 "
        f"(確定マーカー: `{foundation_status(spec)}`)。各技術章は serves_goals でここのゴールへ"
        "トレース (anchor) する。",
    ]
    ep = str(rf.get("essential_purpose") or "").strip()
    if ep:
        lines.append(f"- **本質的目的 (U1)**: {ep}")
    goals = rf.get("goals") or []
    if goals:
        gl = ", ".join(
            f"{g.get('id')}={g.get('text')}" for g in goals if isinstance(g, dict)
        )
        lines.append(f"- **ゴール (U3)**: {gl}")
    lines += [
        "",
        "## 章一覧と集約状態",
        "",
        "| カテゴリ | 章 | 集約状態 | 確定マーカー | 資するゴール | 対応セル |",
        "|---|---|---|---|---|---|",
    ]
    for cat_id in cat_ids:
        agg = category_aggregate(spec, cat_id)
        status = chapter_status(agg)
        label = category_label(spec, cat_id)
        cells = " ".join(spec_cell_ids(spec, cat_id))
        serves = " ".join(chapter_serves_goals(spec, cat_id)) or "—"
        lines.append(
            f"| {label} ({cat_id}) | [{cat_id}.md](./{cat_id}.md) | {agg} | `{status}` | {serves} | {cells} |"
        )
    lines.extend(["", "## 集約状態サマリ", ""])
    summary: dict[str, list[str]] = {"未着手": [], "収集中": [], "確定": [], "対象外": []}
    for cat_id in cat_ids:
        summary.setdefault(category_aggregate(spec, cat_id), []).append(cat_id)
    for label in ("未着手", "収集中", "確定", "対象外"):
        members = ", ".join(summary.get(label, [])) or "—"
        lines.append(f"- **{label}**: {members}")

    lines.extend(["", "## 全体ドキュメント出典 (未割当参照)", ""])
    if unassigned:
        lines.append(render_citations(unassigned, empty_note="").split("\n", 2)[2])
    else:
        lines.append("- (全ての取得済みドキュメントは各章へ割り当て済み)")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# コンパイル (組み立て) 本体                                                    #
# --------------------------------------------------------------------------- #
class Docset(dict):
    """{ファイル名: Markdown 本文} と、それを描いた配布資産の版。

    版は描画に使った _ChapterSources から取る。生成証跡へ書く版を別のインスタンスで
    計算し直すと、描いた資産と記録した版が食い違いうるため、CLI はこの値だけを書く。
    """

    def __init__(self, chapters: dict[str, str], *, source_version: str) -> None:
        super().__init__(chapters)
        self.source_version = source_version


def compile_docset(
    spec: dict, refs_data: dict, *, sources: _ChapterSources
) -> Docset:
    """spec-state + fetched-references と配布資産から {ファイル名: Markdown 本文} を組み立てる。"""
    cat_ids = _category_ids(spec)
    refs_by_cat, unassigned = references_by_category(spec, refs_data)
    docset: dict[str, str] = {}
    # 要件定義書 (上位概念・憲法) を最初の章として生成 (要件 C9)
    docset[REQUIREMENTS_CHAPTER] = render_requirements_definition(spec)
    for cat_id in cat_ids:
        docset[f"{cat_id}.md"] = render_chapter(spec, cat_id, refs_by_cat, sources=sources)
    docset["index.md"] = render_index(spec, refs_by_cat, unassigned)
    return Docset(docset, source_version=source_version(sources=sources))


def _split_preamble(
    text: str, skip: frozenset[str] = frozenset()
) -> tuple[str, list[tuple[str, str]]]:
    """本文を (前置き, [(## 見出し, 節本文), ...]) へ分ける。

    前置きは frontmatter + H1 + 集約サマリ (最初の ## より前) を指す。節は出現順を保つ。
    知識カードの節 (共通規則の markdown_sections) が dict を返すのに対し、本関数は**順序**を保つため list を返す。
    章の構成 (節の並び) は既存章が権威、節の内容は compile が権威、という分離のため。

    フェンスの内側の行と skip (qa の逐語から漏れた見出し) は節の境界にしない。
    """
    spans = _heading_spans(text, "##", skip)
    if not spans:
        return text, []
    preamble = text[: spans[0][0]]
    sections: list[tuple[str, str]] = []
    for index, (_, line_end, heading) in enumerate(spans):
        end = spans[index + 1][0] if index + 1 < len(spans) else len(text)
        sections.append((re.sub(r"^##\s+", "", heading).strip(), text[line_end:end].strip("\n")))
    return preamble, sections


def _split_blocks(body: str, skip: frozenset[str] = frozenset()) -> list[tuple[str, str]]:
    """節本文を [(### 見出し行, ブロック本文)] へ分ける。### が無ければ空リスト。

    フェンスの内側の行と skip (qa の逐語から漏れた見出し) はブロックの境界にしない。
    旧 compile が逐語を生で流し込んだ章では、漏れた `### U1 …` がブロックを途中で切り、
    元の質疑の続きと後続の質疑が「見出しの違う別ブロック」として _preserved_blocks に
    引き継がれていた。境界にしないことで、漏れた行は元の質疑を含むブロックへ戻る。
    """
    spans = _heading_spans(body, "###", skip)
    blocks: list[tuple[str, str]] = []
    for index, (start, _, heading) in enumerate(spans):
        end = spans[index + 1][0] if index + 1 < len(spans) else len(body)
        blocks.append((heading, body[start:end].strip("\n")))
    return blocks


def _split_subblocks(block: str, skip: frozenset[str] = frozenset()) -> tuple[str, list[tuple[str, str]]]:
    """### ブロックを (前置き, [(#### 見出し行, 小節本文)]) へ分ける (フェンス・skip は境界にしない)。"""
    spans = _heading_spans(block, "####", skip)
    if not spans:
        return block, []
    subs: list[tuple[str, str]] = []
    for index, (start, _, heading) in enumerate(spans):
        end = spans[index + 1][0] if index + 1 < len(spans) else len(block)
        subs.append((heading, block[start:end].strip("\n")))
    return block[: spans[0][0]], subs


def _card_source_file(block: str) -> str | None:
    """### ブロックが名指す出典カードのファイル名を返す (無ければ None)。

    見出しは版によって変わる (例: 「Information Design (画面情報設計)」→「(表現物の情報設計)」)
    が、出典カードのファイル名は変わらない。見出しではなくファイル名を同一性の鍵にすると、
    改題は更新として通し、参照先ごと消えたカードは消失として検出できる。
    """
    match = re.search(r"出典カード: `[^`]*?/([\w.-]+\.md)`", block)
    return match.group(1) if match else None


def _preserved_blocks(
    new_blocks: list[tuple[str, str]], old_blocks: list[tuple[str, str]]
) -> list[tuple[str, str]]:
    """既存ブロックのうち、再生成後も章へ残すべきものを選ぶ。

    new_blocks / old_blocks はいずれも [(### 見出し行, ブロック本文)]。
    返した順に、再生成ブロックの後ろへ連結される。

    判定は 2 段:
      1. 出典カードのファイル名を持つブロックは、そのファイル名が再生成側にあれば
         「改題を伴う更新」とみなして捨てる (二重掲載を避ける)。無ければ参照先ごと
         消えたカードなので残す。
      2. ファイル名を持たないブロック (手で足された記述) は、見出しが再生成側に
         無ければ残す。章が膨らむ方の損害は読めば済むが、失う方は復元できない。
    """
    new_files = {f for f in (_card_source_file(b) for _, b in new_blocks) if f}
    new_headings = {h for h, _ in new_blocks}
    keep: list[tuple[str, str]] = []
    for heading, block in old_blocks:
        source = _card_source_file(block)
        if source is not None:
            if source not in new_files:
                keep.append((heading, block))
        elif heading not in new_headings:
            keep.append((heading, block))
    return keep


def _carry_subblocks(new_block: str, old_block: str, skip: frozenset[str] = frozenset()) -> str:
    """同一カードの新旧ブロック間で、章固有の追記 (#### 小節) を引き継ぐ。

    ### カードブロックには、再生成される内容 (カード本文) と章に蓄積される内容
    (「本章での適用」= 確定要件・原則の採否・トレードオフ・資するゴール) が同居する。
    カード更新で前者を差し替えるとき、後者まで巻き添えで消さないための引き継ぎ。
    """
    heads = _heading_spans(old_block, "####", skip)
    if not heads:
        return new_block
    new_heads = {h for _, _, h in _heading_spans(new_block, "####")}
    carried: list[str] = []
    for index, (head_start, _, heading) in enumerate(heads):
        if heading in new_heads:
            continue
        end = heads[index + 1][0] if index + 1 < len(heads) else len(old_block)
        # 小節の直前にある水平線 (`---`) は章の視覚的な区切りなので引き継ぎ範囲へ含める。
        start = head_start
        before = re.search(r"(?:^|\n)(---\s*\n\s*)\Z", old_block[:start])
        if before:
            start = before.start(1)
        carried.append(old_block[start:end].strip("\n"))
    if not carried:
        return new_block
    return "\n\n".join([new_block.strip("\n")] + carried)


def _split_frontmatter(text: str) -> tuple[str, str]:
    """先頭 frontmatter を (frontmatter ブロック, 残り) へ分ける。無ければ ("", text)。"""
    match = re.match(r"\A---\n.*?\n---\n", text, re.S)
    if not match:
        return "", text
    return match.group(0), text[match.end() :]


def _carry_prose(new_body: str, old_body: str) -> str:
    """### を持たない管理節で、既存の手書き注記を再生成本文へ引き継ぐ。

    U4 目標・U5 成功基準・index の凡例のような節は表が compile の正本だが、その周りに
    運用上の但し書き (「目標値は根拠のない数値を確定しない」「確定の意味は文書承認を
    表さない」など) が手で足される。表の行 (`|`) と見出し (`#`) は再生成側を採り、
    それ以外の行のうち**再生成本文のどこにも現れない**ものだけを末尾へ残す。

    判定を段落でなく行にし、包含 (`in`) で見るのは次の 2 つを同時に満たすため:
      - 内容が拡張された行 (旧文 + 追記) は新本文に部分一致するので二重掲載しない
      - 箇条書き・引用の形をした手書き注記も、消える側なら拾える
    """
    # compile が箇条書きを自分で組み立てている節では、旧本文の箇条書きも compile の
    # 過去の出力である。それを「消える側だから拾う」と、SSOT から取り下げられた項目
    # (改訂前の制約・割当が付いて不要になった空表示など) が章に残り続け、現行 SSOT と
    # **矛盾する記述**になる。実際、要件定義書には改訂前の制約が、章には割当済み後も
    # 「割り当てた取得済みドキュメントなし」が残っていた。
    # そこで、再生成側が箇条書き/表を持つ節では箇条書き行を引き継がない。段落・引用と
    # いった散文の注記 (compile が生成しない形) だけを引き継ぎ対象にする。
    new_has_list = any(
        line.lstrip().startswith(("-", "*", "|")) for line in new_body.splitlines()
    )
    carried = []
    for line in old_body.splitlines():
        stripped = line.strip()
        if not stripped or stripped in new_body or stripped in GENERATED_PROSE_LINES:
            continue
        if line.lstrip().startswith(("|", "#")):
            continue
        if new_has_list and line.lstrip().startswith(("-", "*")):
            continue
        carried.append(line.rstrip())
    if not carried:
        return new_body
    return "\n\n".join([new_body.strip("\n")] + carried)


class _MergeContext:
    """既存章の片付けに使う spec-state の索引 (merge_preserving に spec が渡されたときだけ作る)。

    skip は「qa の逐語から漏れた見出し」のうち、再生成本文がフェンスの外に同じ見出しを
    持たないもの。再生成本文の構造見出し (例: `### Web (web)`) と同じ字面の逐語行まで
    境界から外すと、本物の見出しで章を分けられなくなるため除く。
    """

    def __init__(self, spec: dict, new_text: str):
        self.qa = _qa_index(spec)
        self.approvals = _approval_index(spec)
        self.live = _referenced_qa_ids(spec)
        structural = set(_all_heading_lines(new_text, outside_fence_only=True))
        self.skip = frozenset(h for h in verbatim_headings(spec) if h not in structural)


def _qa_role_keys(text: str) -> set[tuple[str, str]]:
    """フェンスの外にある compile 生成の質疑見出しを (役割, qa id) の集合で返す。"""
    keys: set[tuple[str, str]] = set()
    for _, _, heading in _heading_spans(text, "####"):
        m = _QA_ROLE_HEADING.match(heading)
        if m:
            keys.add((m.group(1), m.group(2)))
    return keys


def _refresh_preserved_block(
    block: str, managed_keys: set[tuple[str, str]], ctx: "_MergeContext | None"
) -> str:
    """引き継ぐ既存ブロックの中の compile 生成部分を、重複除去と再描画で片付ける。

    1. 重複の除去 (spec 不要): 管轄節の再生成本文が同じ (役割, qa id) の質疑見出しを
       持つ #### 小節は引き継がない。同じ質疑が節内に 2 度出るのは、旧 compile が漏れ
       見出しの後ろにあった質疑ごとブロックを引き継いだ結果で、章の蓄積ではない。
       対象は compile が出す質疑見出しの形 (QA_ROLES) だけで、人が書いた #### 小節は
       見出しが管轄節と同じでも消さない (カードの `#### 目的` などと衝突しうるため)。
    2. 再描画 (spec がある時): 残る質疑小節と承認ブロックの見出し・note は、現在の
       spec-state から描き直す。過去の compile が生で流し込んだ逐語 (漏れ見出し) や、
       後から入った訂正・置き換えの印が、引き継いだブロックにも反映される。再描画に
       現れない散文行は _carry_prose の規則で残す。
    """
    skip = ctx.skip if ctx else frozenset()
    preamble, subs = _split_subblocks(block, skip)
    head_line = preamble.split("\n", 1)[0].strip()
    appr = re.match(r"^###\s+承認:\s+`([^`]+)`\s*$", head_line)
    if ctx is not None and appr and appr.group(1) in ctx.approvals:
        fresh = "\n".join(_render_approval_head(appr.group(1), ctx.approvals[appr.group(1)]))
        preamble = _carry_prose(fresh.strip("\n"), preamble)
    parts = [preamble.strip("\n")]
    for heading, sub in subs:
        role = _QA_ROLE_HEADING.match(heading)
        if role:
            key = (role.group(1), role.group(2))
            if key in managed_keys:
                continue
            entry = ctx.qa.get(key[1]) if ctx is not None else None
            if entry is not None:
                if key[0] == "この承認を名指ししている質疑":
                    fresh_lines = _render_named_qa(entry, key[1], ctx.live)
                else:
                    fresh_lines = _render_qa_entry(entry, key[1], role=key[0])
                sub = _carry_prose("\n".join(fresh_lines).strip("\n"), sub)
        parts.append(sub.strip("\n"))
    return "\n\n".join(p for p in parts if p)


def _merge_managed_section(
    new_body: str, old_body: str, ctx: "_MergeContext | None" = None
) -> str:
    """compile 管轄節の内部を ### ブロック単位で統合する。

    ### を持たない節 (収集状態表・出典表など) は再生成内容をそのまま採る。
    ### を持つ節 (適用された設計知識) は、再生成ブロックを本体としつつ、
    _preserved_blocks が選んだ既存ブロックを後ろへ残す。
    """
    skip = ctx.skip if ctx else frozenset()
    new_blocks = _split_blocks(new_body)
    old_blocks = _split_blocks(old_body, skip)
    if not old_blocks:
        return _carry_prose(new_body, old_body)
    # 再生成側にブロックが 1 つも無い場合 (カード割当が外れた等) は、既存ブロックを
    # 全て残す。割当漏れは resource-map 側で直すべき事象であり、章の内容を削って
    # 表面上の整合を取ってはならない。

    # 同一カードの新旧ブロック間で、章に蓄積された #### 小節 (本章での適用など) を
    # 新ブロックへ引き継ぐ。カード本文は compile が権威だが、その中に書き足された
    # 章固有の適用記録は章が権威であり、カード更新の巻き添えで消してはならない。
    old_by_file: dict[str, str] = {}
    for _, block in old_blocks:
        source = _card_source_file(block)
        if source and source not in old_by_file:
            old_by_file[source] = block
    body = new_body
    for _, block in new_blocks:
        source = _card_source_file(block)
        if not source or source not in old_by_file:
            continue
        carried = _carry_subblocks(block, old_by_file[source], skip)
        if carried != block:
            body = body.replace(block, carried, 1)

    keep = _preserved_blocks(new_blocks, old_blocks)
    managed_keys = _qa_role_keys(new_body)
    kept = [_refresh_preserved_block(b, managed_keys, ctx) for _, b in keep]
    kept = [b for b in kept if b.strip()]
    if not kept:
        return body
    return "\n\n".join([body.strip("\n")] + kept)


def merge_preserving(new_text: str, old_text: str, *, spec: dict | None = None) -> str:
    """再生成本文 new_text へ、既存章 old_text の構成と契約外の節を保存して統合する。

    compile が担当する節 (spec-state / fetched-references から導出できる節) は new_text の
    内容で更新し、compile の出力範囲外の節 (章に蓄積された質疑録・意思決定・履歴など) は
    old_text から引き継ぐ。前置き (frontmatter + H1 + 集約サマリ) は new_text を採る。

    **並び順**: compile 管轄節どうしの相対順序は new_text (compile) が権威、章に蓄積された
    管轄外節は「直前に来る管轄節の後ろ」という old_text 上の位置関係を保つ。当初は old_text
    の並びを全面的に基準にしていたが、そうすると compile が節を1つ増やしただけで規範節
    (To-Be / Delta・確定内容) が非規範の参考資料節の後ろへ落ち、読み順が壊れる。保護したい
    のは「章に溜まった管轄外の記述が消えないこと」であって、管轄節の並びまで既存章に
    決めさせることではない。

    これは「compile は節の内容の権威だが、章に蓄積された記述の権威ではない」という切り分けの
    実装で、SKILL.md が謳う「確定済み章の確定状態は保全され、勝手な巻き戻しをしない」を満たす。

    **spec (任意)**: 渡されたときは、旧 compile が qa の逐語を生で流し込んだために章へ
    漏れた見出し (verbatim_headings) を節・ブロックの境界にせず、引き継ぐブロックの中の
    質疑と承認を現在の spec-state から描き直す (_refresh_preserved_block)。漏れた見出しは
    元の質疑を含むブロックへ戻り、そのブロックが再生成されれば一緒に置き換わる。
    省略時は境界の判定と引き継ぎを spec に依らず行う (重複した質疑小節の除去だけは行う)。
    """
    ctx = _MergeContext(spec, new_text) if isinstance(spec, dict) else None
    skip = ctx.skip if ctx else frozenset()
    new_pre, new_secs = _split_preamble(new_text)
    old_pre, old_secs = _split_preamble(old_text, skip)
    if not old_secs:
        return new_text
    old_by_heading = dict(old_secs)
    managed = {h for h, _ in new_secs}
    # 管轄外節を「old_text 上で直前に来た管轄節」へぶら下げる。先頭側の管轄外節は None キー。
    trailing: dict[str | None, list[tuple[str, str]]] = {}
    anchor: str | None = None
    for heading, body in old_secs:
        if heading in managed:
            anchor = heading
            continue
        trailing.setdefault(anchor, []).append((heading, body))

    merged: list[tuple[str, str]] = list(trailing.get(None, []))
    for heading, body in new_secs:
        old_body = old_by_heading.get(heading)
        merged.append(
            (heading, _merge_managed_section(body, old_body, ctx) if old_body is not None else body)
        )
        merged.extend(trailing.get(heading, []))
    # 前置き (frontmatter + H1 + 集約サマリ) にも手書きの注記が足される (index の
    # 「確定の意味は文書承認を表さない」など)。frontmatter は再生成側が正本なので
    # 分離し、その後ろだけを引き継ぎ対象にする。
    new_front, new_lead = _split_frontmatter(new_pre)
    _, old_lead = _split_frontmatter(old_pre)
    parts = [(new_front + _carry_prose(new_lead, old_lead)).rstrip("\n"), ""]
    for heading, body in merged:
        parts.extend([f"## {heading}", "", body.strip("\n"), ""])
    return "\n".join(parts).rstrip("\n") + "\n"


def _headings_with_underived_body(
    text: str,
    verbatim: frozenset[str],
    derived: frozenset[str],
    shapes: dict[str, frozenset[tuple[tuple[str, ...], bool]]] | None = None,
) -> set[str]:
    """verbatim の見出しのうち、直下が漏れの形をしていない出現があるもの。

    直下 = 次の見出し行まで (見出しがフェンスの外なら、フェンスの中の見出し風の行では
    止めない)。空行とフェンスの開閉行は内容ではないので数えない。

    フェンスの外の出現は、直下が漏れの形 (shapes: 同じ逐語の続きの行がそのまま並び、
    逐語が末尾まで続いたときだけ、その後ろに derived の行が並ぶ) のときだけ漏れとみなす。
    行ごとに derived と照らすだけだと、人が逐語の 1 行を引用しただけの節まで漏れと
    判定され、見出しごと黙って消える。shapes を渡さないときは、どの出現も漏れとみなさない
    (fail-closed)。フェンスの内側の出現は、直下の行がすべて derived であれば漏れとみなす。
    compile が参照を描く定型の行 (_REFERENCE_LINE) は derived と同じに扱う。
    """
    shapes = shapes or {}

    def derivable(line: str) -> bool:
        return line in derived or bool(_REFERENCE_LINE.fullmatch(line))

    lines = text.split("\n")
    mask = _fence_mask(lines)
    found: set[str] = set()
    for i, line in enumerate(lines):
        heading = line.strip()
        if heading not in verbatim or not _HEADING_LINE.match(line):
            continue
        body: list[str] = []
        for j in range(i + 1, len(lines)):
            if _HEADING_LINE.match(lines[j]) and (mask[i] or not mask[j]):
                break
            stripped = lines[j].strip()
            if stripped and not _FENCE_OPEN.match(stripped):
                body.append(stripped)
        if mask[i]:
            leaked = all(derivable(b) for b in body)
        else:
            leaked = any(
                tuple(body[: len(cont)]) == cont
                and (len(body) == len(cont) or (open_end and all(derivable(b) for b in body[len(cont):])))
                for cont, open_end in shapes.get(heading, ())
            )
        if not leaked:
            found.add(heading)
    return found


def _lost_headings(
    merged_text: str,
    old_text: str,
    verbatim: frozenset[str] = frozenset(),
    derived: frozenset[str] = frozenset(),
    shapes: dict[str, frozenset[tuple[tuple[str, ...], bool]]] | None = None,
) -> list[str]:
    """マージ結果から消えた既存見出し (## 〜 #####) を列挙する (保存則の検査)。

    ### の改題 (見出しは変わるが同じ出典カードを指す) は消失に数えない。見出し文字列で
    判定すると版更新のたびに保存則が誤検出し、compile が永久に走らなくなるため、
    ### については出典カードのファイル名が結果に残っているかを同一性の基準にする。

    走査範囲を compile が出力する階層 (## / ###) ではなく人が書き足しうる階層
    (##### まで) に取るのは、カード内へ蓄積された「本章での適用」(#### / #####) の
    消失を実際に見逃したため。守る範囲は書き手側の粒度で決める。

    既存章の見出しはフェンスの内外を問わず全て走査する (閉じないフェンスなどで節が
    見えなくなっても、消失の検査からは漏らさない)。結果側では、フェンスの外の見出しを
    「残っている」とみなす。例外は 2 つだけ:
      - 既存章でもフェンスの内側にあった行が、結果でもどこかに (フェンス内でも) 残る
      - verbatim (spec-state の逐語に行として現れる見出し) に含まれ、かつ既存章でその
        見出しの直下 (次の見出しまで) が漏れの形をしている (_headings_with_underived_body:
        同じ逐語の続きの行がそのまま並び、逐語が末尾まで続いたときだけ、その後ろに
        derived (spec-state から導ける行) が並ぶ)。旧 compile の漏れであって章の節ではなく、
        逐語の正本は spec-state に残っている。これを除かないと、逐語をフェンスに入れた
        再生成は漏れ見出しの「消失」で必ず止まり、その章は二度と再生成できない。直下が
        漏れの形でなければ人が書いた節なので、字面が逐語と同じでも消失として止める。
    """
    present = set(_all_heading_lines(merged_text, outside_fence_only=True))
    present_anywhere = set(_all_heading_lines(merged_text, outside_fence_only=False))
    old_outside = set(_all_heading_lines(old_text, outside_fence_only=True))
    present_labels = {lab for lab in map(_heading_label, present) if lab}
    old_block_by_heading = dict(_split_blocks(old_text, verbatim))
    human_bodied = _headings_with_underived_body(old_text, verbatim, derived, shapes)
    lost: list[str] = []
    for heading in _all_heading_lines(old_text, outside_fence_only=False):
        if heading in present:
            continue
        if heading not in old_outside and heading in present_anywhere:
            continue
        if heading in verbatim and heading not in human_bodied:
            continue
        if heading.startswith("###"):
            source = _card_source_file(old_block_by_heading.get(heading, ""))
            if source and source in merged_text:
                continue
        label = _heading_label(heading)
        if label and label in present_labels:
            # 同じラベルの見出しが別の値で存在する = 節の削除ではなく差し替え。
            # 例: `#### 主たる接地根拠: qa-A` → `#### 主たる接地根拠: qa-B`。
            # 根拠付き R4-reopen で確定セルの第一根拠を差し替えた場合に必ず起きる。
            # これを消失として拒むと、正規経路で reopen した章を二度と再生成できない。
            continue
        lost.append(heading)
    return lost


def _heading_label(heading: str) -> str:
    """見出しの『ラベル:』部分を返す (コロンが無ければ空)。

    見出しが担う**役割**を表す部分。値だけが変わった見出しを、節そのものの
    消失と取り違えないために使う。
    """
    m = re.match(r"^(#{2,5}\s+[^:：]+[:：])", heading)
    return m.group(1).strip() if m else ""


def write_docset(docset: dict[str, str], out_dir: Path, *, spec: dict | None = None) -> list[Path]:
    """組み立てた docset を out_dir へ書き出す。書き出したパス一覧を返す。

    既存章がある場合は上書きせず merge_preserving で統合し、統合後に既存見出しが
    1 つでも消えていれば書き込まず CompileError で異常終了する (保存則 / fail-closed)。
    再生成が章の蓄積を黙って削る事故を、書き込みの手前で止めるのが目的。

    spec (docset の生成元の spec-state) を渡すと、旧 compile が章へ漏らした逐語の見出しを
    片付ける (merge_preserving / _lost_headings の verbatim)。CLI は常に渡す。
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    verbatim = verbatim_headings(spec)
    derived = spec_derived_lines(spec)
    shapes = verbatim_heading_shapes(spec)
    written: list[Path] = []
    for name, content in docset.items():
        p = out_dir / name
        text = content if content.endswith("\n") else content + "\n"
        if p.exists():
            old_text = p.read_text(encoding="utf-8")
            text = merge_preserving(text, old_text, spec=spec)
            # 今回の再生成が描いた行も spec-state から導ける行である。
            fresh = frozenset(line.strip() for line in content.split("\n") if line.strip())
            lost = _lost_headings(text, old_text, verbatim, derived | fresh, shapes)
            if lost:
                # 逐語と同じ字面の人の見出しは、引き継ぎの境界 (_MergeContext.skip) が逐語の
                # 漏れとして扱うので、本文があっても引き継げない。原因と抜け道を示す。
                # 漏れの残骸を改名すると人の節として固定されるので、片付け方も併せて示す。
                collided = sorted({h.strip() for h in lost} & verbatim)
                hint = (
                    f" 見出し {collided} は spec-state の逐語にも行として現れるため、人の節としては"
                    "引き継げない。人の節なら逐語に無い見出しへ改めること。旧 compile が漏らした"
                    "見出しなら、その見出しと直下の行を既存章から消せば通る (逐語の正本は spec-state に残る)。"
                    if collided else ""
                )
                raise CompileError(
                    f"再生成で既存章の見出しが失われる: {p.name}: {lost}. "
                    "compile は節の内容のみを更新する。消失を伴う再生成は書き込まない。" + hint
                )
        p.write_text(text, encoding="utf-8")
        written.append(p)
    return written


# --------------------------------------------------------------------------- #
# 入力と出力の場所 (正本はここだけ)                                             #
# --------------------------------------------------------------------------- #
# spec-state.json と fetched-references.json は C01・C02 が書く入力で、正本の位置は
# <project>/system-spec に固定する (guard hook と spec-state 契約が守る場所)。章・index.md・
# compile-provenance.json は compile の出力で、--out-dir で場所を変えられる。既定の出力先も
# 入力と同じ <project>/system-spec。どちらの場所も、ほかの部品は自分で組み立てずに `paths` から受け取る。
DEFAULT_SPEC_DIRNAME = "system-spec"
SPEC_STATE_NAME = "spec-state.json"
REFERENCES_NAME = "fetched-references.json"
PROVENANCE_NAME = "compile-provenance.json"
PATH_FIELDS = ("project_root", "spec_state", "references", "out_dir", "provenance")
_RECORDED_FIELDS = ("out_dir", "spec_state", "references")


class SpecPaths(NamedTuple):
    """解決済みの絶対パス。入力は spec_state と references、出力は out_dir と provenance。"""

    project_root: Path
    spec_state: Path
    references: Path
    out_dir: Path

    @property
    def provenance(self) -> Path:
        return self.out_dir / PROVENANCE_NAME

    def as_json(self) -> dict[str, str]:
        return {name: str(getattr(self, name)) for name in PATH_FIELDS}

    def recorded(self) -> dict[str, str] | None:
        """生成証跡に残す場所 (project からの相対)。project の外を含むときは None。"""
        try:
            return {
                name: getattr(self, name).relative_to(self.project_root).as_posix()
                for name in _RECORDED_FIELDS
            }
        except ValueError:
            return None


def resolve_spec_paths(
    project_root: str | Path,
    out_dir: str | Path | None = None,
    *,
    spec_state: str | Path | None = None,
    references: str | Path | None = None,
) -> SpecPaths:
    """入力と出力の場所を解く。相対パスは project root から解く (cwd に依らない)。

    既定値も指定値と同じく symlink を解いた実パスにする。既定値だけを字面のまま返すと、
    `system-spec` が別の dir を指す symlink のとき、compile が記録する書き先と評価側が
    docset の実パスから解き直す場所が食い違う。
    """
    root = Path(project_root).resolve()
    inputs = root / DEFAULT_SPEC_DIRNAME

    def at(value: str | Path | None, default: Path) -> Path:
        return (root / (default if value is None else value)).resolve()

    return SpecPaths(
        project_root=root,
        spec_state=at(spec_state, inputs / SPEC_STATE_NAME),
        references=at(references, inputs / REFERENCES_NAME),
        out_dir=at(out_dir, inputs),
    )


def same_entity(a: Path, b: Path) -> bool:
    """実パスが同じか、どちらも在って (st_dev, st_ino) が同じなら同じ実体 (hardlink・大文字小文字違いも含む)。"""
    if a == b:
        return True
    try:
        left, right = os.stat(a), os.stat(b)
    except (FileNotFoundError, NotADirectoryError):
        return False
    return (left.st_dev, left.st_ino) == (right.st_dev, right.st_ino)


def _default_out_dir(root: Path) -> Path:
    return (root / DEFAULT_SPEC_DIRNAME).resolve()


def _default_spec_state(root: Path) -> Path:
    return (root / DEFAULT_SPEC_DIRNAME / SPEC_STATE_NAME).resolve()


def require_default_inputs(paths: SpecPaths) -> None:
    """既定の出力先 (system-spec/) へは、既定の正本 (system-spec/spec-state.json) からだけ compile する。

    既定の場所の章は C11 hook が既定の正本で守る。別の spec-state から既定の場所へ書くと、
    章の確定と再オープンをどちらの spec-state で判定するか決まらない。
    """
    root = paths.project_root
    if same_entity(paths.out_dir, _default_out_dir(root)) and not same_entity(
        paths.spec_state, _default_spec_state(root)
    ):
        raise CompileError(
            f"既定の出力先 {DEFAULT_SPEC_DIRNAME}/ へは既定の正本 {DEFAULT_SPEC_DIRNAME}/{SPEC_STATE_NAME} からだけ"
            f" compile する (--spec {paths.spec_state})。別の spec-state から compile するときは --out-dir で"
            " 別の dir を指定する"
        )


# 記録した spec-state が既定の正本でないとき、compile はその隣に束ね記録を書く。C11 hook は書込み先の隣に
# 束ね記録があれば、その spec-state を docset の判定の入力として守る (project を走査しない)。
# 章の判定では、記録した spec-state の束ね記録にその docset の書き先が載っていることも照らす。
BINDING_SUFFIX = ".compiled-docsets.json"


def binding_path(spec_state: Path) -> Path:
    return spec_state.with_name(spec_state.name + BINDING_SUFFIX)


def _binding_docsets(spec_state: Path) -> list[str]:
    data = json.loads(binding_path(spec_state).read_bytes().decode("utf-8"))
    docsets = data.get("docsets") if isinstance(data, dict) else None
    if not isinstance(docsets, list) or not all(isinstance(item, str) for item in docsets):
        raise CompileError(f"{binding_path(spec_state)}: docsets は書き先の相対パスの列にする")
    return docsets


def binding_problem(spec_state: Path, out_dir: str) -> str | None:
    """記録した spec-state の束ね記録に書き先 out_dir が無ければ、その理由を返す。"""
    try:
        docsets = _binding_docsets(spec_state)
    except (OSError, ValueError, CompileError) as exc:
        return f"記録した spec-state の束ね記録 {binding_path(spec_state).name} を確かめられない: {exc}。compile を再実行する"
    if out_dir not in docsets:
        return f"記録した spec-state の束ね記録に書き先 {out_dir!r} が無い。compile を再実行する"
    return None


def record_spec_state_binding(paths: SpecPaths) -> None:
    """既定の正本でない spec-state から compile したとき、その隣の束ね記録へ書き先を足す。"""
    recorded = paths.recorded()
    if recorded is None or same_entity(paths.spec_state, _default_spec_state(paths.project_root)):
        return
    try:
        docsets = _binding_docsets(paths.spec_state)
    except (OSError, ValueError, CompileError):
        docsets = []  # 読めない束ね記録は書き直す。載っていた docset は compile をやり直すまで照らせない。
    payload = {
        "spec_state": recorded["spec_state"],
        "docsets": sorted({*docsets, recorded["out_dir"]}),
    }
    target = binding_path(paths.spec_state)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as stream:
        path = Path(stream.name)
        try:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.close()
            os.replace(path, target)
        finally:
            path.unlink(missing_ok=True)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_project_relative(value: object) -> bool:
    """記録と参照に書くパスが正規形か (規則は _knowledge_input.project_relative_problem)。"""
    return _PATH_RULES.project_relative_problem(value) is None


def require_recordable_paths(paths: SpecPaths) -> None:
    """生成証跡に記録する場所を、記録を照らすのと同じ規則で書けることを、書き込みより前に確かめる。

    project root そのもの (`.`) や、`~`・drive 名で始まる名前、`\\` を含む名前の dir は、記録しても
    照合が拒むので、書いた docset を評価も保護の照合もできない。project の外は recorded() が None。
    """
    for name, value in (paths.recorded() or {}).items():
        problem = _PATH_RULES.project_relative_problem(value)
        if problem:
            raise CompileError(
                f"{name}={getattr(paths, name)} を project からの相対パス {value!r} として記録できない ({problem})。"
                "project の下の別の場所を指定する"
            )


def compile_inputs(
    paths: SpecPaths, read: dict[Path, bytes], checked: dict[str, tuple[Path, str]], sources: _ChapterSources
) -> tuple[dict[str, str] | None, dict[str, dict[str, str]] | None]:
    """ゲートが実際に読んだ実体と中身を、開き直さず参照名に結び付ける。"""
    inputs = None
    references = None
    if paths.recorded() is not None:
        inputs = {path.relative_to(paths.project_root).as_posix(): _sha256(data) for path, data in read.items()}
        references = {}
    for name, (real, digest) in sorted(checked.items()):
        key = sources.asset_key(real)
        if key is not None:
            if sources.asset_digest(key) != digest:
                raise CompileError(
                    f"knowledge_ref の参照先 {real} の中身が、実在ゲートが確かめたものと章の生成資産として"
                    "読んだもので違う (compile の途中で書き換わった)。compile を再実行する"
                )
            if references is not None:
                references[name] = {"asset": key}
            continue
        if inputs is None:
            continue
        if not real.is_relative_to(paths.project_root):
            raise CompileError(
                f"knowledge_ref の参照先 {real} (project の外) は章の生成資産 (版) にも無いため、compile が読んだ入力として"
                "記録できない。project の中の文書か C04 card を引く"
            )
        relative = real.relative_to(paths.project_root).as_posix()
        if inputs.setdefault(relative, digest) != digest:
            raise CompileError(f"{relative}: 描画と実在ゲートが読んだ中身が違う。compile を再実行する")
        references[name] = {"project": relative}
    recorded = [*(inputs or {}), *(key for target in (references or {}).values() for key in target.values())]
    for value in recorded:
        problem = _PATH_RULES.project_relative_problem(value)
        if problem:
            raise CompileError(f"{value!r} を生成証跡に記録できない ({problem})。その名前の file を入力・参照にしない")
    return inputs, references


_OLD_PROVENANCE = "読んだ入力の中身または知識参照の対応を記録していない古い形の生成証跡。compile を再実行する"


def _provenance_record(provenance: Path) -> tuple[dict, dict[str, str], str] | None:
    """証跡の場所を検証し、同じ読込から中身と digest を返す。"""
    repair = "生成証跡のパスを直すか、そこにあるファイル・ディレクトリを退けてから compile を再実行する"
    try:
        info = provenance.stat()
    except (FileNotFoundError, NotADirectoryError):
        if not os.path.lexists(provenance):
            return None
        raise CompileError(f"{provenance} の symlink の行き先が無い。{repair}") from None
    except OSError as exc:
        raise CompileError(f"{provenance} を確かめられない: {exc}。{repair}") from exc
    if not stat.S_ISREG(info.st_mode):
        raise CompileError(f"{provenance} は通常のファイルでない。{repair}")
    try:
        content = provenance.read_bytes()
        text = content.decode("utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise CompileError(f"{provenance} を読めない: {exc}。{repair}") from exc
    if not isinstance(data, dict):
        raise CompileError(f"{provenance}: 生成証跡は JSON object にする。{repair}")
    if "paths" in data and data["paths"] is None:
        raise CompileError(
            f"{provenance}: project の外の入力または出力から compile した docset は評価できない"
        )
    if "paths" not in data:
        raise CompileError(f"{provenance}: {_OLD_PROVENANCE}")
    recorded = data["paths"]
    if not isinstance(recorded, dict) or set(recorded) != set(_RECORDED_FIELDS):
        raise CompileError(f"{provenance}: paths は {list(_RECORDED_FIELDS)} だけを持つ")
    for name, value in recorded.items():
        if recorded_input_problem(None, value):
            raise CompileError(f"{provenance}: paths.{name} は project からの相対パスにする: {value!r}")
    return data, recorded, _sha256(content)


def _recorded_input(project_root: str | Path, relative: str, expected: str | None) -> tuple[Path, str | None]:
    """記録を解き、照合したその読込の SHA-256 を返す。"""
    problem = recorded_input_problem(None, relative)
    if problem:
        raise CompileError(problem)
    try:
        root = Path(project_root).resolve()
        real = (root / relative).resolve()
    except (OSError, RuntimeError) as exc:
        raise CompileError(f"{relative} (実パスに解けない: {exc})") from exc
    if not real.is_relative_to(root):
        raise CompileError(f"{relative} (実パスが project の外: {real})")
    if expected is None:
        return real, None
    try:
        actual = _sha256(real.read_bytes())
    except OSError as exc:
        raise CompileError(f"{relative} (読めない)") from exc
    if actual != expected:
        raise CompileError(f"{relative} (中身が違う)")
    return real, actual


def recorded_input_problem(
    project_root: str | Path | None, relative: str, expected: str | None = None
) -> str | None:
    """生成証跡に記録した 1 件を照らす。root が無いときは記載名の形式を照らす。"""
    if project_root is None:
        problem = _PATH_RULES.project_relative_problem(relative)
        return None if problem is None else f"{relative!r} (project からの相対パスではない: {problem})"
    try:
        _recorded_input(project_root, relative, expected)
    except CompileError as exc:
        return str(exc)
    return None


def _recorded_inputs(data: dict, paths: dict[str, str], provenance: Path) -> tuple[dict, dict]:
    if "inputs" not in data:
        raise CompileError(f"{provenance}: {_OLD_PROVENANCE}")
    inputs = data["inputs"]
    if not isinstance(inputs, dict):
        raise CompileError(f"{provenance}: inputs は {{project からの相対パス: SHA-256}} にする")
    missing = [paths[name] for name in ("spec_state", "references") if paths[name] not in inputs]
    if missing:
        raise CompileError(f"{provenance}: inputs に入力の正本 {missing} が無い")
    for relative, expected in inputs.items():
        if recorded_input_problem(None, relative) or not isinstance(expected, str) or not _SHA256_RE.fullmatch(expected):
            raise CompileError(f"{provenance}: inputs の項目が project からの相対パスと SHA-256 ではない: {relative!r}")
    if "knowledge_refs" not in data:
        raise CompileError(f"{provenance}: {_OLD_PROVENANCE}")
    references = data["knowledge_refs"]
    if not isinstance(references, dict):
        raise CompileError(f"{provenance}: knowledge_refs は参照名と参照先の対応にする。compile を再実行する")
    return inputs, references


def _verified_inputs(
    paths: SpecPaths, data: dict, recorded: dict[str, str], inputs: dict, references: dict, *, snapshot: bool
) -> dict[str, str]:
    provenance = paths.provenance
    verified = {}
    for relative, expected in sorted(inputs.items()):
        try:
            real, digest = _recorded_input(paths.project_root, relative, expected)
        except CompileError as exc:
            raise CompileError(
                f"{paths.out_dir}: compile が読んだ入力と今の入力が一致しない: {exc}。compile を再実行する"
            ) from exc
        for name in ("spec_state", "references"):
            if relative == recorded[name] and real != getattr(paths, name):
                raise CompileError(f"{relative}: 入力の行き先が照合の途中で変わった。compile を再実行する")
        verified[real.relative_to(paths.project_root).as_posix()] = digest

    sources = _ChapterSources() if references or snapshot else None
    for name, target in references.items():
        if not _is_project_relative(name) or not isinstance(target, dict) or len(target) != 1:
            raise CompileError(f"{provenance}: knowledge_refs の項目が不正: {name!r}。compile を再実行する")
        kind, key = next(iter(target.items()))
        if not _is_project_relative(key) or not (
            kind == "project" and key in inputs or kind == "asset" and sources.asset_digest(key) is not None
        ):
            raise CompileError(f"{provenance}: knowledge_refs の参照先が不正: {name!r}。compile を再実行する")
        expected = (_PLUGIN_ROOT if kind == "asset" else paths.project_root) / key
        try:
            actual = sources.knowledge_rules.resolve_knowledge_path(name, paths.project_root, _PLUGIN_ROOT)
        except (OSError, RuntimeError) as exc:
            raise CompileError(f"{name}: 知識参照を解けない: {exc}。compile を再実行する") from exc
        if actual != expected:
            raise CompileError(f"{name}: 知識参照の行き先が記録と一致しない。compile を再実行する")
    if snapshot and data.get("source_version") != source_version(sources=sources):
        raise CompileError("compile-provenance.json が現在の生成契約と一致しません。compile を再実行してください")
    return verified


# C11 hook が --out-dir の docset を見分ける状態。
DOCSET_ABSENT = "absent"
DOCSET_ELSEWHERE = "elsewhere"
DOCSET_MATCH = "match"
DOCSET_UNVERIFIABLE = "unverifiable"


def compiled_docset_origin(directory: str | Path, project_root: str | Path) -> tuple[str, str, str | None]:
    """証跡の場所だけを照らし、match なら記録された正本の相対名も返す。

    入力を書き換えても章の保護は続くので、入力の中身と記録形式の新旧はここでは照らさない。
    """
    try:
        out = Path(directory).resolve()
        provenance = out / PROVENANCE_NAME
        record = _provenance_record(provenance)
        if record is None:
            return DOCSET_ABSENT, "", None
        recorded = record[1]
        real, _ = _recorded_input(project_root, recorded["out_dir"], None)
        if same_entity(real, out):
            root = Path(project_root).resolve()
            spec_state, _ = _recorded_input(root, recorded["spec_state"], None)
            if same_entity(spec_state, _default_spec_state(root)):
                return DOCSET_MATCH, "", recorded["spec_state"]
            if same_entity(out, _default_out_dir(root)):
                return DOCSET_UNVERIFIABLE, (
                    f"{provenance}: 既定の場所の docset なのに、記録した spec-state {recorded['spec_state']!r} が"
                    f" 既定の正本 {DEFAULT_SPEC_DIRNAME}/{SPEC_STATE_NAME} でない。既定の正本から compile を再実行する"
                ), None
            problem = binding_problem(spec_state, recorded["out_dir"])
            if problem:
                # 照らせないが、記録した spec-state は返す (hook はその束ね記録を判定の入力として守る)。
                return DOCSET_UNVERIFIABLE, f"{provenance}: {problem}", recorded["spec_state"]
            return DOCSET_MATCH, "", recorded["spec_state"]
        return DOCSET_ELSEWHERE, f"{provenance}: 記録した書き先 {recorded['out_dir']!r} はこの dir でない", None
    except Exception as exc:
        return DOCSET_UNVERIFIABLE, f"{directory}: 生成証跡を確かめられない: {exc}", None


def compiled_docset_state(directory: str | Path, project_root: str | Path) -> tuple[str, str]:
    """docset を 4 状態に分ける。判定途中の例外は unverifiable。"""
    state, detail, _ = compiled_docset_origin(directory, project_root)
    return state, detail


def _verified_docset(
    docset: str | Path, project_root: str | Path | None, *, snapshot: bool
) -> tuple[SpecPaths, dict[str, str]]:
    out = (Path(project_root or ".") / docset).resolve()
    if not out.is_dir():
        raise CompileError(f"docset のディレクトリが無い: {out}")
    provenance = (out / PROVENANCE_NAME).resolve()
    record = _provenance_record(provenance)
    if record is None:
        raise CompileError(
            f"{out}: compile の生成証跡 ({PROVENANCE_NAME}) が無い。この docset は compile の出力と"
            " 確かめられないので評価しない。compile を実行する"
        )
    data, recorded, provenance_digest = record
    inputs, references = _recorded_inputs(data, recorded, provenance)
    depth = len(PurePosixPath(recorded["out_dir"]).parts)
    if depth >= len(out.parts):
        raise CompileError(f"{out}: compile が記録した書き先 {recorded['out_dir']!r} と一致しない")
    root = out.parents[depth - 1] if depth else out
    paths = resolve_spec_paths(
        root, recorded["out_dir"], spec_state=recorded["spec_state"], references=recorded["references"]
    )
    if paths.out_dir != out:
        raise CompileError(f"{out}: compile が記録した書き先 {recorded['out_dir']!r} と一致しない")
    if project_root is not None and Path(project_root).resolve() != paths.project_root:
        raise CompileError(
            f"{out}: compile が書いたときの project root {paths.project_root} が {project_root} と一致しない"
        )
    if not provenance.is_relative_to(root):
        raise CompileError(f"{provenance}: 生成証跡が project の外にある。compile を再実行する")
    verified = _verified_inputs(paths, data, recorded, inputs, references, snapshot=snapshot)
    if snapshot:
        verified[provenance.relative_to(root).as_posix()] = provenance_digest
    return paths, verified


def docset_paths(docset: str | Path, project_root: str | Path | None = None) -> SpecPaths:
    """生成証跡がある docset の場所と入力を照合する (評価側の入口)。"""
    return _verified_docset(docset, project_root, snapshot=False)[0]


# --------------------------------------------------------------------------- #
# CLI                                                                          #
# --------------------------------------------------------------------------- #
def load_json(path_str: str | Path) -> dict:
    return json.loads(Path(path_str).read_text(encoding="utf-8"))


def source_version(*, sources: _ChapterSources) -> str:
    """章を生成する配布資産の版。プラグインの配布版やプロジェクト入力とは独立。"""
    return sources.version()


def write_compile_provenance(
    paths: SpecPaths, version: str, written: list[Path], inputs: dict[str, str] | None,
    references: dict[str, dict[str, str]] | None,
) -> None:
    # 最後に発行する。途中失敗した出力は、旧記録が残っていても章のハッシュ照合で止まる。
    # paths は読んだ入力と書いた場所、inputs は読んだ入力の中身 (どちらも project からの相対)。
    # 評価側は paths と docset の位置を、inputs と入力の今の中身を照合する。
    payload = {
        "source_version": version,
        "artifacts": {p.name: _sha256(p.read_bytes()) for p in written},
        "paths": paths.recorded(),
        "inputs": inputs,
        "knowledge_refs": references,
    }
    target = paths.provenance
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=paths.out_dir, delete=False) as stream:
        path = Path(stream.name)
        try:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.close()
            os.replace(path, target)
        finally:
            path.unlink(missing_ok=True)


_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def require_valid_knowledge_refs(
    matrix: bytes, repo_root: str, sources: _ChapterSources
) -> dict[str, tuple[Path, str]]:
    """design_applications の knowledge_ref が実在の card / 見出しを指すことを確かめる。

    validate-coverage-matrix.py は design_applications の形状しか見ないため、存在しない
    card を引用した記録でも IN1 を通ってしまう。compile はその記録を章の「原則採否」へ
    描くので、根拠の無い引用を章へ固定する前にここで止める。規則は validator が正本で、
    compile 側には複製しない (二重実装はいずれ食い違う)。

    matrix は compile が読んで描画に使う spec-state の bytes で、stdin で渡す (ゲートは spec-state を
    開き直さない)。ゲートは判定した bytes の SHA-256 を返すので、渡した bytes と照らす。参照先の
    解き方も validator が正本で、確かめた参照先と判定に使った bytes の SHA-256 を返す。compile は
    それを読み直さずに照らして記録する (compile_inputs)。

    ゲートは判定に読む plugin の資産 (_knowledge_input.KNOWLEDGE_REF_GATE_ASSETS) の全部の SHA-256 を
    asset_digests で返す。compile は鍵の集合が自分の読んだ同じデータと一致すること、compile も描画と
    版に読んだ資産の中身がゲートの判定した中身と同じことを照らし、違えば書く前に止める。
    """
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-I", "-B",
                str(KNOWLEDGE_REF_VALIDATOR),
                "--matrix",
                "-",
                "--repo-root",
                repo_root,
                "--json",
            ],
            input=matrix,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise CompileError(f"design knowledge_ref validator を実行できない: {exc}") from exc
    stdout = result.stdout.decode("utf-8", errors="replace")
    if result.returncode not in (0, 1):
        details = result.stderr.decode("utf-8", errors="replace").strip() or stdout.strip()
        raise CompileError(f"design knowledge_ref 実在ゲート失敗:\n{details or f'exit {result.returncode}'}")
    try:
        payload = json.loads(stdout)
        findings = [str(item) for item in payload["findings"]]
        checked_matrix = payload["matrix_sha256"]
        digests = payload["digests"]
        targets = {name: (Path(real), digests[real]) for name, real in payload["reference_targets"].items()}
        asset_digests = payload["asset_digests"]
        gate_keys = set(asset_digests)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise CompileError(f"design knowledge_ref validator の出力を読めない: {exc}") from exc
    if result.returncode != 0 or findings:
        details = "\n".join(f"VIOLATION: {item}" for item in findings) or f"exit {result.returncode}"
        raise CompileError(f"design knowledge_ref 実在ゲート失敗:\n{details}")
    if checked_matrix != _sha256(matrix):
        raise CompileError("design knowledge_ref 実在ゲートが確かめた spec-state が、compile の読んだ bytes と違う")
    bad = [str(path) for path, digest in digests.items() if not (isinstance(digest, str) and _SHA256_RE.fullmatch(digest))]
    if bad:
        raise CompileError(f"design knowledge_ref validator の出力を読めない: digest が SHA-256 ではない: {bad}")
    if gate_keys != set(sources.gate_assets) or any(
        not (value is None or isinstance(value, str) and _SHA256_RE.fullmatch(value)) for value in asset_digests.values()
    ):
        raise CompileError("design knowledge_ref validator の出力を読めない: 判定資産の一覧が compile の資産の集合と違う")
    differs = sorted(key for key, own in sources.gate_digests.items() if own != asset_digests[key])
    if differs:
        raise CompileError(
            f"design knowledge_ref 実在ゲートと compile で判定に使う資産の中身が違う: {differs}。compile を再実行する"
        )
    if set(digests) != {str(path) for path, _ in targets.values()} or any(
        not _is_project_relative(name) or not real.is_absolute() for name, (real, _) in targets.items()
    ):
        raise CompileError("design knowledge_ref validator の出力を読めない: 参照名と実体の対応が不正")
    return targets


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        description="spec-state.json + fetched-references.json → 章立て仕様書ドキュメントセット"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("source-version", help="章の生成契約の識別子を出力する")
    p_paths = sub.add_parser("paths", help="入力と出力の場所を解いて JSON で出力する")
    p_paths.add_argument("--repo-root", help="project root (既定: cwd。--docset では照合だけに使う)")
    where = p_paths.add_mutually_exclusive_group()
    where.add_argument("--out-dir", help="これから compile する出力先 (相対パスは --repo-root から解く)")
    where.add_argument("--docset", help="compile が書いた docset (生成証跡の書き先と照合する)")
    p_paths.add_argument("--snapshot", action="store_true", help="照合した入力と証跡の SHA-256 も返す (--docset 専用)")
    p_paths.add_argument("--field", choices=PATH_FIELDS, help="1 つの値だけを出力する")
    p_paths.add_argument(
        "--require-evaluable",
        action="store_true",
        help="入力か出力が project の外にあるときは止める (評価へ渡す compile の前に使う)",
    )
    p_compile = sub.add_parser("compile", help="章別 Markdown + index.md を組み立てる")
    p_compile.add_argument("--spec", help="spec-state.json のパス (既定: paths の spec_state)")
    p_compile.add_argument("--references", help="fetched-references.json のパス (既定: paths の references)")
    p_compile.add_argument(
        "--out-dir",
        help=f"出力ディレクトリ (既定: <repo-root>/{DEFAULT_SPEC_DIRNAME}。相対パスは --repo-root から解く)",
    )
    p_compile.add_argument(
        "--repo-root",
        default=".",
        help="project root。knowledge_ref と相対パスを解く起点 (既定: cwd)",
    )
    args = ap.parse_args(argv)

    try:
        if args.cmd == "source-version":
            print(source_version(sources=_ChapterSources()))
            return 0
        if args.cmd == "paths":
            if args.snapshot:
                if args.docset is None or args.field:
                    raise CompileError("--snapshot には --docset が必要。--field とは併用できない")
                paths, verified = _verified_docset(args.docset, args.repo_root, snapshot=True)
                print(json.dumps({"paths": paths.as_json(), "artifacts": verified}, ensure_ascii=False, indent=2))
                return 0
            if args.docset is not None:
                resolved = docset_paths(args.docset, args.repo_root)
            else:
                resolved = resolve_spec_paths(args.repo_root or ".", args.out_dir)
            if args.require_evaluable and resolved.recorded() is None:
                raise CompileError(
                    "入力と出力が project の中に無い。project の外へ書いた docset は評価できない: "
                    + ", ".join(f"{name}={getattr(resolved, name)}" for name in _RECORDED_FIELDS)
                )
            if args.require_evaluable:
                require_recordable_paths(resolved)
            values = resolved.as_json()
            print(values[args.field] if args.field else json.dumps(values, ensure_ascii=False, indent=2))
            return 0
        paths = resolve_spec_paths(
            args.repo_root, args.out_dir, spec_state=args.spec, references=args.references
        )
        require_default_inputs(paths)
        require_recordable_paths(paths)
        # 入力は 1 度だけ読み、その bytes を解いて描画し、同じ bytes の SHA-256 を証跡に記録する。
        # 読み直すと、描いた中身と記録した中身の間に入力が書き換わりうる。
        read = {path: path.read_bytes() for path in (paths.spec_state, paths.references)}
        spec = json.loads(read[paths.spec_state].decode("utf-8"))
        refs_data = json.loads(read[paths.references].decode("utf-8"))
        # 描画、版、ゲートの照合は 1 つの資産の読込を共有する。
        sources = _ChapterSources()
        # 書き込みより前に止める。章を書いた後で落とすと、根拠の無い引用が残った章が出る。
        # ゲートへは描画に使う bytes を渡し、ゲートが確かめた digest をそのまま記録する。
        checked = require_valid_knowledge_refs(read[paths.spec_state], str(paths.project_root), sources)
        inputs, references = compile_inputs(paths, read, checked, sources)
        # 版は描画に使った資産から取る (Docset.source_version)。別に読み直した資産の版は書かない。
        docset = compile_docset(spec, refs_data, sources=sources)
        written = write_docset(docset, paths.out_dir, spec=spec)
        # 束ね記録を証跡より先に書く。証跡を書く前に落ちても、束ね記録に書き先が増えるだけで保護は緩まない。
        record_spec_state_binding(paths)
        write_compile_provenance(paths, docset.source_version, written, inputs, references)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"IO/JSON error: {exc}", file=sys.stderr)
        return 1
    except CompileError as exc:
        print(f"CompileError: {exc}", file=sys.stderr)
        return 1
    print(f"OK: {len(written)} ファイルを {paths.out_dir}/ へ生成 " f"({', '.join(p.name for p in written)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
