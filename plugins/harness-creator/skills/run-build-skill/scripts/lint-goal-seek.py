#!/usr/bin/env python3
# /// script
# name: lint-goal-seek
# purpose: 実行系 Skill が固定手順ではなくゴールシーク (Goal+Checklist+Loop) で構成されているか検査する。
# inputs:
#   - argv: SKILL.md path(s) | --skills-dir <dir> [--baseline <json>] | --self-test | -h/--help
#   - file: --baseline の JSON (既知の違反を (path, 規則) で固定した台帳。任意)
# outputs:
#   - stdout: OK status (--help は usage)
#   - stderr: violation findings / WARN 助言 / 入力エラー
# exit: 0 = 合格 (warning のみを含む) / 1 = violation / 2 = usage・読めない入力 (不在・非 UTF-8)
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""harness-creator が生成する実行系 Skill のゴールシーク準拠を機械検証する lint。

ルール (run-skill-feedback/references/goal-seek-paradigm.md):
  - 実行系 kind (run / wrap / delegate / assign / orchestrator / agent / hook) は
    `## ゴールシーク実行` 見出しを持つこと。
  - 固定手順の連番羅列 (`## 手順` セクション直下の番号付き / `### Step N:` の 2 連以上が
    局面カタログ「見出しセクション」外で出現) は violation。本文引用のラベルは効力なし。
  - ref-* (read-only) は対象外 (skip)。
  - loop 実行系 (run / wrap / delegate) の `### ゴールシーク配線` は、中間成果物アンカーと
    機械検証 bash のトークンを持つこと (欠落は warning)。
  - 共通アンカー参照: 配線がバッククォートでパス (`/` を含む) として
    `…/goal-seek-anchor-contract.md` を書いたときだけ宣言とみなす。宣言は
    SKILL.md から解決して plugin root の references/goal-seek-anchor-contract.md と一致し、
    root の中にあって必須契約トークンを全部持つこと。root の
    scripts/validate-inline-goal-seek-anchor.py も root の中に実在し、REQUIRED_KEYS の代入・
    "original_goal_hash" の文字列・sha256 の呼び出しをコードとして持つこと (コメントだけでは不可)。
    さらに bash フェンスの中に progress と intermediate の 2 引数で validator を呼ぶ 1 行が要る。
    どれかが欠けると violation。ファイル名だけの言及は SKILL.md から正本へ届かないので宣言ではない。
    コマンドの検査は静的で、`if false; then` の中に置いた行も実行行とみなす。

配線系の 3 warning は既存スキルの grace だが、grace は新規スキルにも効くので
`GRANDFATHERED_WARNINGS` に登録された (path, kind) 以外は violation にする
(未登録の新規不足と、返済済みのまま残った登録の両方向)。
配線を持たない loop 実行系は `### ゴールシーク配線を持たない理由` 見出しの下に理由を書いて宣言する。
宣言があれば 3 warning を出さない。理由が空の宣言と、配線と並んだ宣言は violation。

`--baseline <json>` は CI scope 外 (harness-creator 以外の plugin) に残る既知の違反を
(repo 相対 path, 規則) で固定する。載った違反は猶予し、載っていない違反と、返済済み・
消滅済みのまま残った登録を violation にする (GRANDFATHERED_WARNINGS と同じ両方向)。
載せられる規則は BASELINE_RULES だけで、それ以外の違反は新規として常に落ちる。

Exit 0 = ok (登録済み grace warning のみ), 1 = violation,
2 = usage error・読めない入力 (不在・ディレクトリ・非 UTF-8)。
-h / --help は usage を stdout に出して 0。
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

GOAL_SEEK_HEADING = "## ゴールシーク実行"
# 行頭の実見出しのみを一致 (本文中に `## ゴールシーク実行` を引用しただけでは不可)。
GOAL_SEEK_HEADING_RE = re.compile(r"^##\s*ゴールシーク実行\s*$", re.MULTILINE)
# 実行系とみなす prefix/kind。ref は除外。
EXECUTION_PREFIXES = ("run", "wrap", "delegate", "assign")
# loop 実行系 (達成までループを回す)。assign は一発採点でループしないため除外。
LOOP_PREFIXES = ("run", "wrap", "delegate")
# 局面カタログ配下の `### Step` は許容 (順序非固定の例示)。
# ラベルは「見出し (##/###) として宣言されたカタログセクション」内でのみ効力を持つ。
# 本文引用・コメント中のラベル出現では Step 連番を免除しない (catalog label escape 封鎖:
# LS-01b/PF-META。従来の body 全域 substring 判定は引用 1 箇所で全 Step を素通しした)。
CATALOG_MARKERS = ("局面カタログ", "順序は都度判断", "順序非固定")
# WIRING_SECTION_RE と同型の見出しスコープ: カタログ見出し行から次の ## 見出し (または EOF) まで。
CATALOG_SECTION_RE = re.compile(
    r"^#{2,3}(?!#)[^\n]*(?:" + "|".join(re.escape(m) for m in CATALOG_MARKERS) + r")[^\n]*\n"
    r".*?(?=^##\s|\Z)",
    re.MULTILINE | re.DOTALL,
)
STEP_RE = re.compile(r"^### Step\s*\d+\s*[:：]", re.MULTILINE)
FIXED_PROCEDURE_HEADING_RE = re.compile(r"^## 手順\s*$", re.MULTILINE)
# 完了チェックリスト領域と二値項目。
CHECKLIST_HEADING_RE = re.compile(r"^###\s*完了チェックリスト", re.MULTILINE)
NEXT_HEADING_RE = re.compile(r"^#{2,3}\s", re.MULTILINE)
CHECKLIST_ITEM_RE = re.compile(r"^- \[[ xX]\]\s*(.+)$", re.MULTILINE)
# YES/NO 判定不能な曖昧語 (goal-seek-paradigm.md「チェックリストの良し悪し」)。
VAGUE_TERMS = ("丁寧", "品質を高める", "適切に", "きちんと", "しっかり", "なるべく", "可能な限り")
# with-goal-seek combinator が注入する実行配線サブセクション。
# 行頭の実見出しのみ一致 (本文に見出し名を引用しただけでは満たさない)。
WIRING_HEADING = "### ゴールシーク配線"
# 配線を持たない loop 実行系の宣言。見出しの次の行から次の見出しまでが理由で、空なら宣言ではない。
# 見出しは配線の見出しと前方一致するので、配線側の正規表現はこの見出しを否定先読みで除く。
NO_WIRING_HEADING = "### ゴールシーク配線を持たない理由"
_NO_WIRING_SUFFIX = "を持たない理由"
NO_WIRING_SECTION_RE = re.compile(
    r"^###\s*ゴールシーク配線" + _NO_WIRING_SUFFIX + r"\s*$(.*?)(?=^#{1,3}\s|\Z)",
    re.MULTILINE | re.DOTALL,
)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
WIRING_HEADING_RE = re.compile(r"^###\s*ゴールシーク配線(?!" + _NO_WIRING_SUFFIX + ")", re.MULTILINE)
# 中間成果物アンカー (ドリフト圧縮機構) の配線存在検査。
# AND マッチで「配線実体」を保証する。1 トークン欠落でも warning (F-LS-002 / F-MD-010 / F-SS-004)。
# (1) jsonl パス, (2) 不変アンカー original_goal, (3) 次周回必須入力 merged_directive_for_next の 3 トークン全部が
# `### ゴールシーク配線` セクション内に出現することを要件化する。
INTERMEDIATE_REQUIRED_TOKENS = ("intermediate.jsonl", "original_goal", "merged_directive_for_next")
# 量産スキルが中間成果物の機械検証 bash を埋め込んでいるかの token 検査 (共通のアンカー検査と同型)。
VERIFICATION_REQUIRED_TOKENS = ("required_keys", "original_goal_hash", "hashlib.sha256")
# `### ゴールシーク配線` + 直後に並置される `### ゴールシーク検証` 両方を scope 内に取り込む。
# 停止条件を ## level に緩めることで、中間成果物トークンと検証 bash トークンを同一 wiring_text で AND 検査可能になる
# (F-MD-003 / F-SS-006 / F-LS-002 解消: body 全体 scope の偽陰性/偽陽性両方を回避)。
WIRING_SECTION_RE = re.compile(
    r"^###\s*ゴールシーク配線(?!" + _NO_WIRING_SUFFIX + r").*?(?=^##\s|\Z)", re.MULTILINE | re.DOTALL
)


def parse_frontmatter(text: str) -> dict[str, str]:
    """軽量 frontmatter パーサ (key: value のフラットなもののみ)。yaml import しない。"""
    fm: dict[str, str] = {}
    if not text.startswith("---"):
        return fm
    end = text.find("\n---", 3)
    if end == -1:
        return fm
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm


def is_execution_skill(fm: dict[str, str]) -> bool:
    prefix = (fm.get("prefix") or fm.get("kind") or "").strip().strip('"')
    return prefix in EXECUTION_PREFIXES


def body_after_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4 :]
    return text


def skill_prefix(fm: dict[str, str]) -> str:
    return (fm.get("prefix") or fm.get("kind") or "").strip().strip('"')


def checklist_region(body: str) -> str | None:
    """`### 完了チェックリスト` 見出しから次見出しまでの本文を返す (無ければ None)。"""
    m = CHECKLIST_HEADING_RE.search(body)
    if not m:
        return None
    start = m.end()
    nxt = NEXT_HEADING_RE.search(body[start:])
    end = start + nxt.start() if nxt else len(body)
    return body[start:end]


ANCHOR_CONTRACT_REQUIRED_TOKENS = (INTERMEDIATE_REQUIRED_TOKENS + VERIFICATION_REQUIRED_TOKENS
                                   + ("iteration", "current_goal_snapshot", "delta_from_original",
                                      "drift_signal", "UTF-8", "validate-inline-goal-seek-anchor.py"))

# パスとして書いた参照 (`/` を含む) だけを宣言とみなす。散文でファイル名に触れただけの
# `goal-seek-anchor-contract.md` は SKILL.md から正本へ届かないので宣言にしない。
ANCHOR_REFERENCE_RE = re.compile(r"`([^`\s]*/goal-seek-anchor-contract\.md)`")
ANCHOR_COMMAND_RE = re.compile(
    r'^\s*(?:python3|/usr/bin/python3)\s+["\']?\$'
    r'(?:PLUGIN_ROOT|\{PLUGIN_ROOT(?::[?][^}]+)?\}|\{PLUGIN_ROOT:-\$\{CLAUDE_PLUGIN_ROOT\}\})'
    r'/scripts/validate-inline-goal-seek-anchor\.py["\']?'
    r'\s+(?:"[^"\n]+"|[^\s\n]+)\s+(?:"[^"\n]+"|[^\s\n]+)\s*$',
    re.MULTILINE,
)


def _validator_contract_missing(source: str) -> list[str]:
    """validator の検査契約がコードとして在るかを AST で見る。コメントや docstring の語は数えない。"""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return ["Python として構文解析できない"]
    targets = [t for node in tree.body if isinstance(node, (ast.Assign, ast.AnnAssign))
               for t in (node.targets if isinstance(node, ast.Assign) else [node.target])]
    nodes = list(ast.walk(tree))
    missing = []
    if not any(isinstance(t, ast.Name) and t.id == "REQUIRED_KEYS" for t in targets):
        missing.append("REQUIRED_KEYS の代入")
    if not any(isinstance(n, ast.Constant) and n.value == "original_goal_hash" for n in nodes):
        missing.append("original_goal_hash の参照")
    if not any(isinstance(n, ast.Call) and isinstance(n.func, (ast.Attribute, ast.Name))
               and getattr(n.func, "attr", getattr(n.func, "id", "")) == "sha256" for n in nodes):
        missing.append("sha256 の呼び出し")
    return missing


def canonical_anchor_reference(path: Path, wiring_text: str) -> tuple[str, list[str]]:
    """Resolve a declared local SSOT inside the owning plugin; reject an invalid escape.

    A reference supplies shared contract tokens only. The caller still needs its own
    executable validator command with both progress and intermediate arguments.
    """
    references = ANCHOR_REFERENCE_RE.findall(wiring_text)
    if not references:
        return "", []
    errors: list[str] = []
    root = next((parent for parent in path.resolve().parents
                 if (parent / ".claude-plugin/plugin.json").is_file()
                 or (parent / ".codex-plugin/plugin.json").is_file()), None)
    if root is None:
        return "", [f"{path}: 共通アンカー参照の plugin root を特定できない"]
    canonical = (root / "references/goal-seek-anchor-contract.md").resolve()
    content = ""
    for declared in sorted(set(references)):
        target = (path.parent / declared).resolve()
        if target != canonical or not target.is_relative_to(root) or not target.is_file():
            errors.append(f"{path}: 共通アンカー参照が正規パスでない・root 外・不在: {declared}")
            continue
        try:
            candidate = target.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"{path}: 共通アンカー正本を読めない: {exc}")
            continue
        missing = [token for token in ANCHOR_CONTRACT_REQUIRED_TOKENS
                   if token not in candidate]
        if missing:
            errors.append(f"{path}: 共通アンカー正本の必須契約が不足: {missing}")
        else:
            content = candidate
    # 正本 contract と同じく resolve 後に root の中かを見る (root 外への symlink を拒否する)。
    validator = (root / "scripts/validate-inline-goal-seek-anchor.py").resolve()
    if not validator.is_relative_to(root) or not validator.is_file():
        errors.append(f"{path}: 共通アンカー validator が不在・root 外")
    else:
        try:
            missing_code = _validator_contract_missing(validator.read_text(encoding="utf-8"))
            if missing_code:
                errors.append(f"{path}: 共通アンカー validator の検査契約が不足: {missing_code}")
        except (OSError, UnicodeError):
            errors.append(f"{path}: 共通アンカー validator が不在または読めない")
    joined = re.sub(r"\\\n\s*", " ", wiring_text)
    # Require the command inside a Bash fence, not a quoted sentence or comment.
    commands = "\n".join(re.findall(r"```(?:bash|sh)\s*\n(.*?)```", joined, re.DOTALL))
    if not ANCHOR_COMMAND_RE.search(commands):
        errors.append(f"{path}: 共通アンカー validator の実行コマンドに progress/intermediate 両引数が無い")
    return (content if not errors else ""), errors


def no_wiring_declaration(path: Path, body: str, has_wiring: bool, findings: list[str]) -> bool:
    """`### ゴールシーク配線を持たない理由` の宣言を読み、有効なら True を返す。

    有効な宣言があると、配線系の 3 warning (wiring-section / intermediate-tokens /
    verification-tokens) を出さない。理由が空 (空白と HTML コメントだけ、または未展開の
    `{{...}}`) の宣言と、配線の見出しと並んだ宣言は violation にして False を返すので、
    そのときの warning は今までどおり出る。
    """
    sections = list(NO_WIRING_SECTION_RE.finditer(body))
    if not sections:
        return False
    valid = True
    for match in sections:
        reason = _HTML_COMMENT_RE.sub("", match.group(1)).strip()
        if not reason or "{{" in reason:
            findings.append(
                f"{path}: '{NO_WIRING_HEADING}' の理由が空 "
                "(見出しの下に、配線を持たない理由を 1 行以上書くこと)"
            )
            valid = False
    if has_wiring:
        findings.append(
            f"{path}: '{NO_WIRING_HEADING}' と '{WIRING_HEADING}' が両方ある "
            "(配線を持つなら宣言を消し、持たないなら配線を消すこと。"
            "実際の宣言に合わせて必要な配線を記す)"
        )
        valid = False
    return valid


def lint_file(path: Path) -> tuple[list[str], list[str]]:
    """(findings=exit1 違反, warnings=exit0 助言) を返す。"""
    findings: list[str] = []
    warnings: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return [f"{path}: read error: {e}"], warnings

    fm = parse_frontmatter(text)
    prefix = skill_prefix(fm)
    if prefix not in EXECUTION_PREFIXES:
        return findings, warnings  # ref など実行系以外は対象外

    body = body_after_frontmatter(text)

    # 1. ゴールシーク見出しの存在 (行頭の実見出しのみ; 本文引用では満たさない)
    if not GOAL_SEEK_HEADING_RE.search(body):
        findings.append(
            f"{path}: 実行系 Skill に '{GOAL_SEEK_HEADING}' 見出しがない "
            "(固定手順ではなく Goal+Checklist+Loop で構成すること)"
        )

    # 2. 固定 `## 手順` セクションの残存
    if FIXED_PROCEDURE_HEADING_RE.search(body):
        findings.append(
            f"{path}: 実行系 Skill に固定 '## 手順' セクションが残存 "
            "(ゴールシークへ移行すること)"
        )

    # 3. 局面カタログ見出しセクション外での `### Step N:` 連番羅列 (2 連以上)。
    # 許容はカタログ見出しセクション配下のみ (本文引用のラベルでは免除しない)。
    catalog_spans = [m.span() for m in CATALOG_SECTION_RE.finditer(body)]
    outside_steps = [
        m
        for m in STEP_RE.finditer(body)
        if not any(s <= m.start() < e for s, e in catalog_spans)
    ]
    if len(outside_steps) >= 2:
        findings.append(
            f"{path}: 局面カタログ見出しセクション外で固定手順の連番 (### Step N:) が "
            f"{len(outside_steps)} 件検出された。順序固定の手順は書かず、"
            "'## 局面カタログ (順序は都度判断)' 見出しセクション配下として記述すること"
        )

    # 4. loop 実行系 (run/wrap/delegate): チェックリスト二値性 + 曖昧語 + 配線
    if prefix in LOOP_PREFIXES:
        region = checklist_region(body)
        # template placeholder ({{...}}) 未展開の中間物は二値検査をスキップ。
        if region is not None and "{{" not in region:
            items = CHECKLIST_ITEM_RE.findall(region)
            if not items:
                findings.append(
                    f"{path}: loop実行系に二値チェックリスト項目 (- [ ] / - [x]) が無い "
                    "(ゴール達成の受入基準を YES/NO 判定可能な項目で列挙すること)"
                )
            for item in items:
                hit = [t for t in VAGUE_TERMS if t in item]
                if hit:
                    findings.append(
                        f"{path}: チェックリスト項目に曖昧語 {hit} があり YES/NO 判定不能: "
                        f"'{item.strip()}' (観測可能な条件へ書き換えること)"
                    )
        # 実行配線サブセクション + 中間成果物アンカーの 2 検査を独立 if で分離する (F-LS-007 / F-SS-014)。
        # 配線サブセクション不在は warning (既存スキル grace)。中間成果物トークン欠落は scope 限定 AND 検査。
        wiring_match = WIRING_SECTION_RE.search(body)
        declared = no_wiring_declaration(path, body, wiring_match is not None, findings)
        if not wiring_match and not declared:
            warnings.append(
                f"{path}: '{WIRING_HEADING}' が無い "
                "(実行形態に必要な入力、進捗、委譲の配線を確認する)"
            )
        # 中間成果物トークンは「配線サブセクション内に AND で全 3 トークン揃う」ことを要件化する。
        # 配線サブが無くても (上記 warning とは別系統で) 中間成果物欠落を独立に警告する。
        wiring_text = wiring_match.group(0) if wiring_match else body
        canonical_text, reference_errors = canonical_anchor_reference(path, wiring_text)
        findings.extend(reference_errors)
        contract_text = wiring_text + "\n" + canonical_text
        missing_tokens = [t for t in INTERMEDIATE_REQUIRED_TOKENS if t not in contract_text]
        if missing_tokens and not declared:
            warnings.append(
                f"{path}: ゴールシーク配線に中間成果物アンカー必須トークン {missing_tokens} "
                "が不在 (3 トークン AND 必須: intermediate.jsonl + original_goal + "
                "merged_directive_for_next。中間成果物の契約を照合する)"
            )
        # 量産スキルにも機械検証 bash が注入されているか検査 (共通のアンカー検査と同型 SSOT)。
        # WIRING_SECTION_RE が ## level まで拡張されたため `### ゴールシーク検証` も同 scope に含まれる。
        # wiring_text 限定 AND 検査により body 全体 scope の偽陰性/偽陽性を排除する。
        missing_verify = [t for t in VERIFICATION_REQUIRED_TOKENS if t not in contract_text]
        if missing_verify and not declared:
            warnings.append(
                f"{path}: ゴールシーク配線に機械検証 bash 必須トークン {missing_verify} "
                "が不在 (3 トークン AND 必須: required_keys + original_goal_hash + hashlib.sha256。"
                "中間成果物の契約を照合する。共通のアンカー検査と同型機械検査)"
            )

        # engine:task-graph を concrete 宣言する生成 SKILL.md のみ、consumption verifier /
        # dependency graph knowledge consult トークンの存在を検査する (route C04・非 task-graph は非対象)。
        # engine 宣言は frontmatter (goal_seek.engine) にあるため full text で検出するが、
        # トークン検査は base 検査 (INTERMEDIATE/VERIFICATION) と同じく wiring_text へ scope 限定する
        # (本文引用/散文中のトークンで満たされる全文 substring の偽陰性経路を塞ぐ。LS-01b と同型)。
        # template placeholder ({{...}}) の engine 宣言は具体値でないため対象外。
        if _CONCRETE_TASK_GRAPH_ENGINE_RE.search(text):
            missing_tg = [
                t for t in (_TASK_GRAPH_WIRING_TOKENS + _TASK_GRAPH_KNOWLEDGE_TOKENS)
                if t not in wiring_text
            ]
            if missing_tg:
                findings.append(
                    f"{path}: engine:task-graph 宣言スキルに consumption verifier / dependency graph "
                    f"knowledge consult トークン {missing_tg} が不在 "
                    "(task-graph の実行資産と消費証跡を確認する)"
                )

    return findings, warnings


# 選択された実行形態の schema と、同梱する検査器・参照資料を照合する。
_BUILD = Path(__file__).resolve().parents[1]
_BUILD_FLAGS = _BUILD / "schemas/build-flags.schema.json"
_BRIEF_SCHEMA = _BUILD / "schemas/skill-brief.schema.json"
_LOOP_SCHEMA = _BUILD / "schemas/goal-seek-loop.schema.json"
_REFERENCE = _BUILD.parent / "run-skill-feedback/references/goal-seek-paradigm.md"
_ANCHOR = _BUILD / "templates/goal-seek-runtime/scripts/validate-inline-goal-seek-anchor.py"
_TASK_GRAPH_ENGINE_VALUE = "task-graph"
# (c-1) consumption verifier トークン: 依存順消費 (ready 集合の最小 id を拘束選択) と
#        self-reflect 追記 item の完了 gate を intermediate.jsonl トレースで機械検査する証跡。
_TASK_GRAPH_WIRING_TOKENS = (
    "extract-ready-set-from-checklist.py",  # ENG-C01 同梱・ready 算出
    "build-self-reflection-entry.py",        # ENG-C02 同梱・自己反映
    "ready_set",                     # intermediate.jsonl additive (算出時点の ready 集合)
    "selected_item",                 # intermediate.jsonl additive (実際に選択した id)
    "依存順消費",                     # consumption verifier: selected_item==ready 最小 id 検査
    "self-reflect 完了 gate",         # consumption verifier: 追記 item が done まで gate
)
# (c-2) dependency graph knowledge consult トークン: ENG-C06/ENG-C07 同梱と各 surface consult 手順。
_TASK_GRAPH_KNOWLEDGE_TOKENS = (
    "extract-capability-dependency-graph.py",  # ENG-C06 同梱
    "build-capability-graph-knowledge-entry.py",    # ENG-C07 同梱
    "dependency graph knowledge",              # 各 surface 実行前 consult 手順
)
# 生成 SKILL.md が concrete に engine: task-graph を宣言しているかの判定。
# frontmatter の YAML 宣言行 (行頭・任意インデント・末尾 YAML コメント許容) のみに一致させ、
# 機能を説明する散文/コメント中の 'engine:task-graph' 言及 (行頭でない or 末尾に散文が続く) は
# 除外する (自己言及ドキュメントへの誤発火を防ぐ)。template placeholder ({{...}}) も非一致。
_CONCRETE_TASK_GRAPH_ENGINE_RE = re.compile(
    r"^\s*engine:\s*task-graph\s*(?:#.*)?$", re.MULTILINE
)


def check_default_drift() -> list[str]:
    """既存資産の既定値と実行記録の契約を照合する。"""
    try:
        build = json.loads(_BUILD_FLAGS.read_text(encoding="utf-8"))
        brief = json.loads(_BRIEF_SCHEMA.read_text(encoding="utf-8"))
        loop = json.loads(_LOOP_SCHEMA.read_text(encoding="utf-8"))
        reference = _REFERENCE.read_text(encoding="utf-8")
        anchor = _ANCHOR.read_text(encoding="utf-8")
        flags = build["properties"]["with_goal_seek"]["properties"]
        profile = brief["properties"]["goal_seek"]["properties"]
        loop_props = loop["properties"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f"self-test: 既定値の資料を読めない: {exc}"]
    defaults = (
        ("engine", flags.get("engine", {}), profile.get("engine", {})),
        ("fork", profile.get("fork", {}), loop_props.get("fork_context", {})),
        ("max_loops", flags.get("max_loops", {}), loop_props.get("max_loops", {})),
    )
    findings = [
        f"self-test: {key} の既定値が欠けているか一致しない"
        for key, first, second in defaults
        if "default" not in first or first["default"] != second.get("default")
    ]
    items = loop_props.get("intermediate_artifacts", {}).get("items", {})
    if "eval-log/<skill>-intermediate.jsonl" not in reference or not items:
        findings.append("self-test: 中間成果物の保存先または schema が欠けている")
    for key in items.get("required", ()):
        if key not in reference:
            findings.append(f"self-test: 中間成果物の資料に {key} がない")
    for value in items.get("properties", {}).get("drift_signal", {}).get("enum", ()):
        if value not in reference:
            findings.append(f"self-test: 中間成果物の資料に drift_signal の {value} がない")
    for token in VERIFICATION_REQUIRED_TOKENS:
        if token not in anchor:
            findings.append(f"self-test: 中間成果物の検査器に {token} がない")
    findings.extend(check_task_graph_variant(flags, loop_props, reference))
    return findings


def check_task_graph_variant(flags, loop_props, reference) -> list[str]:
    """明示的な依存順実行で必要な schema と参照資料の識別子を照合する。"""
    findings: list[str] = []
    if _TASK_GRAPH_ENGINE_VALUE not in flags.get("engine", {}).get("enum", ()):
        findings.append("self-test(task-graph): engine の選択肢に task-graph がない")
    dependency = loop_props.get("checklist", {}).get("items", {}).get("properties", {}).get("depends_on", {})
    if dependency.get("type") != "array" or dependency.get("default") != []:
        findings.append("self-test(task-graph): depends_on に配列と空の既定値が必要")
    tokens = (*_TASK_GRAPH_WIRING_TOKENS[:5], "status==done", *_TASK_GRAPH_KNOWLEDGE_TOKENS)
    for token in tokens:
        if token not in reference:
            findings.append(f"self-test(task-graph): 資料に {token} がない")
    return findings


# --- 配線 warning の ratchet -------------------------------------------------
# 配線系 3 warning は「既存スキルの grace」として warning に置かれた。grace は新規
# スキルにも同じだけ効くので、検出されているのに rc に出ない項目が増え続ける。
# 残っているものを (repo 相対 path, kind) で固定し、固定外が出たら violation にする。
#
# 数ではなく「何が残っているか」で固定する (lint-skill-runtime-profiles.py の
# LEGACY_LOOP_BASELINE_PATHS と同型)。件数 baseline は「別の新規不足が枠内なら
# 素通りする」ため、総量しか守れない。
#
# この台帳は検査対象に入らない: 走査対象は collect_targets の `**/SKILL.md` だけで、
# 本ファイルは SKILL.md ではない。登録を足して検査が緑に寄る経路は無い。
WARNING_KIND_WIRING_SECTION = "wiring-section"
WARNING_KIND_INTERMEDIATE = "intermediate-tokens"
WARNING_KIND_VERIFICATION = "verification-tokens"
WARNING_KINDS = (
    WARNING_KIND_WIRING_SECTION,
    WARNING_KIND_INTERMEDIATE,
    WARNING_KIND_VERIFICATION,
)
# grace 未登録で violation に上げた warning の印。baseline_rule() はこの印で配線 kind へ戻す。
GRACE_UNREGISTERED_MARK = "grace 未登録"
# 実測 2026-10-10 21:46:10 時点で `--skills-dir plugins/harness-creator/skills`
# (CI が回す scope・SKILL.md 32 本) が出していた warning 37 件。返済したら削る。
# 作成経路統合前の 6 件は `### ゴールシーク配線を持たない理由` の宣言で返した
# (harness-bqr)。残りの扱いは harness-gn7e。
GRANDFATHERED_WARNINGS: frozenset[tuple[str, str]] = frozenset(
    {
        ("plugins/harness-creator/skills/run-migrate-audit/SKILL.md", "intermediate-tokens"),
        ("plugins/harness-creator/skills/run-migrate-audit/SKILL.md", "verification-tokens"),
        ("plugins/harness-creator/skills/run-migrate-audit/SKILL.md", "wiring-section"),
        ("plugins/harness-creator/skills/run-plugin-package-check/SKILL.md", "intermediate-tokens"),
        ("plugins/harness-creator/skills/run-plugin-package-check/SKILL.md", "verification-tokens"),
        ("plugins/harness-creator/skills/run-plugin-package-check/SKILL.md", "wiring-section"),
        ("plugins/harness-creator/skills/run-skill-rename/SKILL.md", "intermediate-tokens"),
        ("plugins/harness-creator/skills/run-skill-rename/SKILL.md", "verification-tokens"),
        ("plugins/harness-creator/skills/run-skill-rename/SKILL.md", "wiring-section"),
        ("plugins/harness-creator/skills/run-skill-rubric-governance/SKILL.md", "intermediate-tokens"),
        ("plugins/harness-creator/skills/run-skill-rubric-governance/SKILL.md", "verification-tokens"),
        ("plugins/harness-creator/skills/run-skill-rubric-governance/SKILL.md", "wiring-section"),
        ("plugins/harness-creator/skills/wrap-git-commit-safe/SKILL.md", "intermediate-tokens"),
        ("plugins/harness-creator/skills/wrap-git-commit-safe/SKILL.md", "verification-tokens"),
        ("plugins/harness-creator/skills/wrap-git-commit-safe/SKILL.md", "wiring-section"),
    }
)
_REPO_ROOT = Path(__file__).resolve().parents[5]


def warning_kind(message: str) -> str | None:
    """配線 warning を ratchet の kind へ分類する。未知なら None。

    None は呼び出し側で violation にする (fail-closed)。文面を変えた warning が
    黙って grace 側へ落ちると、ratchet の分母 (登録件数) が嘘になる。
    """
    if f"'{WIRING_HEADING}' が無い" in message:
        return WARNING_KIND_WIRING_SECTION
    if "中間成果物アンカー必須トークン" in message:
        return WARNING_KIND_INTERMEDIATE
    if "機械検証 bash 必須トークン" in message:
        return WARNING_KIND_VERIFICATION
    return None


def repo_relative(path: Path) -> str | None:
    """repo 相対 path を "/" 区切りで返す。repo 外なら None。

    repo 外 (run-build-skill が $OUT_BASE へ生成した中間物・テストの tmp fixture) は
    台帳へ登録できる同一性を持たないので ratchet の対象外にする。repo 内へ入った
    時点で登録の有無が問われる。
    """
    try:
        return path.resolve().relative_to(_REPO_ROOT).as_posix()
    except ValueError:
        return None


def stale_registrations(
    registered: frozenset[tuple[str, str]],
    seen: set[tuple[str, str]],
    scanned: set[str],
    scope_prefix: str | None,
) -> list[str]:
    """走査したのに出なかった登録と、走査範囲内に path が実在しない登録を返す。

    `scanned` は今回走査した repo 相対 path。`scope_prefix` は `--skills-dir` 実行時の
    走査ディレクトリ (repo 相対)。単一ファイル実行や repo 外ディレクトリでは None で、
    その場合は「登録 path が走査されなかった」を返済の証拠にしない (絞り込み実行では
    範囲外の登録が常に未走査になり、従うと ratchet を壊す方向へ誘導するため。
    lint-skill-runtime-profiles.py の `_stale_legacy_paths(full_scope=...)` と同型)。
    """
    stale = sorted(
        f"{rel} [{kind}]"
        for rel, kind in registered
        if rel in scanned and (rel, kind) not in seen
    )
    if scope_prefix is not None:
        # path 単位の判定なので kind の数だけ重複しないよう set で畳む。
        stale += sorted(
            {
                f"{rel} [登録 path が走査範囲内に実在しない]"
                for rel, _kind in registered
                if rel.startswith(scope_prefix + "/") and rel not in scanned
            }
        )
    return stale


def check_warning_ratchet(
    warned: list[tuple[Path, str]],
    scanned: set[str],
    scope_prefix: str | None,
) -> list[tuple[Path | None, str]]:
    """grace 未登録の配線 warning と、返済済みなのに残った登録を violation にする。

    violation は (由来の SKILL.md, 文面) で返す。path は baseline 照合の鍵になり、
    特定の SKILL.md に帰さない違反 (返済済み登録の一覧) は None。
    """
    findings: list[tuple[Path | None, str]] = []
    seen: set[tuple[str, str]] = set()
    for path, message in warned:
        rel = repo_relative(path)
        if rel is None:
            continue
        kind = warning_kind(message)
        if kind is None:
            findings.append((path,
                f"{path}: internal: 配線 warning を ratchet の kind へ分類できない "
                f"(既知 kind={list(WARNING_KINDS)})。warning の文面を変えたなら "
                "warning_kind() も更新すること: " + message
            ))
            continue
        seen.add((rel, kind))
        if (rel, kind) not in GRANDFATHERED_WARNINGS:
            findings.append((path,
                f"{message} [{GRACE_UNREGISTERED_MARK} (kind={kind})。新規スキルは with-goal-seek "
                "配線を省略できない。既存負債なら GRANDFATHERED_WARNINGS へ根拠付きで登録]"
            ))
    stale = stale_registrations(GRANDFATHERED_WARNINGS, seen, scanned, scope_prefix)
    if stale:
        findings.append((None,
            "grace 登録が返済済み/消滅済みのまま残っている "
            f"({len(stale)} 件)。GRANDFATHERED_WARNINGS から削って ratchet を締めること "
            "(片方向 ratchet になると同じ path が将来黙って再免除される): "
            + ", ".join(stale)
        ))
    return findings


# --- 全 plugin の既知違反 baseline -------------------------------------------
# CI scope (harness-creator) の外には、GRANDFATHERED_WARNINGS で猶予できない違反
# (kind の無い構造違反と、grace 未登録の配線 warning) が残っている。SKILL.md を直して
# 返すと各スキルの content-review verdict (SKILL.md の sha256 を持つ) が一斉に無効に
# なるので、返済までは (repo 相対 path, 規則) で固定し、固定外だけを落とす。
#
# 載せられる規則は、固定した時点で負債が実在した 6 種だけにする。anchor 参照の root 外
# 解決や task-graph のトークン欠落などは、今ある負債ではないので載せられず常に落ちる。
FINDING_RULE_GOAL_SEEK_HEADING = "goal-seek-heading"
FINDING_RULE_FIXED_PROCEDURE = "fixed-procedure"
FINDING_RULE_STEP_OUTSIDE_CATALOG = "step-outside-catalog"
BASELINE_RULES = (
    FINDING_RULE_GOAL_SEEK_HEADING,
    FINDING_RULE_FIXED_PROCEDURE,
    FINDING_RULE_STEP_OUTSIDE_CATALOG,
) + WARNING_KINDS


def baseline_rule(message: str) -> str | None:
    """violation を baseline の規則へ分類する。載せられない違反なら None。

    warning_kind() と同じく文面で見分ける。None の違反は baseline に載っていても
    猶予しない (fail-closed): 文面を変えた違反が黙って猶予側へ落ちないようにする。
    """
    if GRACE_UNREGISTERED_MARK in message:
        return warning_kind(message)
    if f"'{GOAL_SEEK_HEADING}' 見出しがない" in message:
        return FINDING_RULE_GOAL_SEEK_HEADING
    if "固定 '## 手順' セクションが残存" in message:
        return FINDING_RULE_FIXED_PROCEDURE
    if "局面カタログ見出しセクション外で固定手順の連番" in message:
        return FINDING_RULE_STEP_OUTSIDE_CATALOG
    return None


def load_baseline(path: Path) -> frozenset[tuple[str, str]]:
    """baseline JSON を (repo 相対 path, 規則) の集合として読む。形が崩れていれば ValueError。

    形は {"debt": {"<repo 相対 SKILL.md>": ["<規則>", ...]}}。行番号は持たない
    (本文の編集で行がずれても台帳が動かないように)。
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"baseline を読めない: {path}: {exc}") from exc
    debt = data.get("debt") if isinstance(data, dict) else None
    if not isinstance(debt, dict):
        raise ValueError(f"baseline に debt オブジェクトが無い: {path}")
    entries: set[tuple[str, str]] = set()
    for rel, rules in debt.items():
        if rel.startswith("/") or ".." in rel.split("/") or not rel.endswith("/SKILL.md"):
            raise ValueError(f"baseline の path は repo 相対の SKILL.md にすること: {rel}")
        if not isinstance(rules, list) or not rules:
            raise ValueError(f"baseline の規則は空でない配列にすること: {rel}")
        for rule in rules:
            if rule not in BASELINE_RULES:
                raise ValueError(
                    f"baseline に載せられない規則: {rel} [{rule}] (載せられる規則={list(BASELINE_RULES)})")
            if (rel, rule) in entries:
                raise ValueError(f"baseline の登録が重複している: {rel} [{rule}]")
            entries.add((rel, rule))
    return frozenset(entries)


def apply_baseline(
    violations: list[tuple[Path | None, str]],
    baseline: frozenset[tuple[str, str]],
    scanned: set[str],
    scope_prefix: str | None,
) -> tuple[list[str], int]:
    """baseline に載った違反を猶予し、(残る violation, 猶予した件数) を返す。

    返済済み・消滅済みのまま残った登録も violation にする。登録を消し忘れると、
    同じ path の同じ規則が将来黙って再免除されるため (ratchet を一方向に保つ)。
    """
    remaining: list[str] = []
    seen: set[tuple[str, str]] = set()
    suppressed = 0
    for path, message in violations:
        rel = repo_relative(path) if path is not None else None
        rule = baseline_rule(message)
        if rel is not None and rule is not None and (rel, rule) in baseline:
            seen.add((rel, rule))
            suppressed += 1
        else:
            remaining.append(message)
    stale = stale_registrations(baseline, seen, scanned, scope_prefix)
    if stale:
        remaining.append(
            f"baseline の登録が返済済み/消滅済みのまま残っている ({len(stale)} 件)。"
            "baseline から削って ratchet を締めること: " + ", ".join(stale)
        )
    return remaining, suppressed


def collect_targets(argv: list[str]) -> list[Path]:
    if not argv:
        return []
    if argv[0] == "--skills-dir":
        if len(argv) < 2:
            return []
        d = Path(argv[1])
        if not d.is_dir():
            return []
        # fixtures/ の SKILL.md は plugin のテストが読む受入・却下の見本で、配布するスキル
        # ではない (例: guide-doc-generator/tests/*/fixtures/accept/skills/*/SKILL.md)。
        # 拾うと見本の違反を負債として数えるので外す。走査起点からの相対 path で見るので、
        # fixtures ディレクトリ自体を --skills-dir に渡せば検査できる。
        return sorted(p for p in d.glob("**/SKILL.md")
                      if "fixtures" not in p.relative_to(d).parts)
    return [Path(p) for p in argv]


def split_baseline_arg(argv: list[str]) -> tuple[list[str], str | None]:
    """argv から `--baseline <json>` を抜き出す。値が無ければ ValueError。"""
    if "--baseline" not in argv:
        return argv, None
    i = argv.index("--baseline")
    if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
        raise ValueError("--baseline には JSON の path が要る")
    return argv[:i] + argv[i + 2:], argv[i + 1]


USAGE = ("usage: lint-goal-seek.py <SKILL.md> | --skills-dir <dir> [--baseline <json>]"
         " | --self-test\n")


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("-h", "--help"):
        sys.stdout.write(USAGE)
        return 0
    if argv and argv[0] == "--self-test":
        drift = check_default_drift()
        if drift:
            for d in drift:
                sys.stderr.write(d + "\n")
            return 1
        sys.stdout.write("OK: goal-seek 既定値 SSOT 整合 (engine/fork/max_loops drift なし)\n")
        return 0

    try:
        argv, baseline_arg = split_baseline_arg(argv)
        baseline = load_baseline(Path(baseline_arg)) if baseline_arg else None
    except ValueError as exc:
        sys.stderr.write(f"error: {exc}\n{USAGE}")
        return 2
    targets = collect_targets(argv)
    if not targets:
        sys.stderr.write(USAGE)
        return 2
    # 読めない入力 (不在・ディレクトリ・非 UTF-8) は violation (1) ではなく入力エラー (2)。
    for path in targets:
        try:
            path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            sys.stderr.write(f"error: 入力を読めない: {path}: {exc}\n")
            return 2

    violations: list[tuple[Path | None, str]] = []
    all_warnings: list[str] = []
    warned: list[tuple[Path, str]] = []
    for path in targets:
        findings, warnings = lint_file(path)
        violations.extend((path, f) for f in findings)
        all_warnings.extend(warnings)
        warned.extend((path, w) for w in warnings)

    for w in all_warnings:
        sys.stderr.write(f"WARN: {w}\n")

    scanned = {rel for rel in (repo_relative(p) for p in targets) if rel is not None}
    scope_prefix = (
        repo_relative(Path(argv[1]))
        if argv[0] == "--skills-dir" and len(argv) >= 2
        else None
    )
    violations.extend(check_warning_ratchet(warned, scanned, scope_prefix))
    if baseline is None:
        all_findings, suppressed = [message for _path, message in violations], 0
    else:
        all_findings, suppressed = apply_baseline(violations, baseline, scanned, scope_prefix)

    if all_findings:
        for f in all_findings:
            sys.stderr.write(f + "\n")
        return 1

    notes = [f"{len(all_warnings)} warning(s)"] if all_warnings else []
    if baseline is not None:
        notes.append(f"baseline で猶予した既知違反 {suppressed} 件")
    suffix = f" ({', '.join(notes)})" if notes else ""
    sys.stdout.write(
        f"OK: {len(targets)} skill file(s) passed goal-seek lint{suffix}\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
