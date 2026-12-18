#!/usr/bin/env python3
# /// script
# name: test-docset-location-wording
# version: 0.1.0
# purpose: plugin の文書の中で既定の場所 (system-spec) を指す path の出現を 1 つ残らず候補にし、既知の文脈 (正本の入力の場所・既定の値の案内・変数や引数で書き先を示す文・その dir の外・文字列としての言及) のどれかとして読めるか、行の全文で照らす理由付きの許可の一覧にあるときだけ通す。どれでも読めない出現は「判定できない書き方」(出力の名前を指すときは「決め打ち」) として場所を出して落とす。/spec-compile --out-dir で出力先は変えられるので、出力の側を固定の system-spec/ として書かせない。あわせて、compile の prompt が index と章を Write で書く道具を挙げないことを見る。
# inputs:
#   - argv: pytest 収集 (引数なし)
# outputs:
#   - pytest 結果
#   - exit: 0=PASS / 非0=FAIL
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.9"
# ///
"""文書が compile の出力の場所を固定の ``system-spec/`` として書かないようにする試験。

``/spec-compile --out-dir DIR`` は章・``index.md``・``compile-provenance.json`` を ``DIR`` に書く。
評価 (C05) も hook (C11) も、その場所を ``compile-spec-doc.py paths`` と証跡から解く。
文書が「``system-spec/*.md``」や「章は ``system-spec/`` に書き出す」と書くと、読み手は
``--out-dir`` の docset でも ``system-spec/`` を読んだり守ったりしてしまう。

検出の向き: 「決め打ちの書き方」を表で拾うのではなく、既定の場所を指す path の出現を
すべて候補にし、``CONTEXTS`` のどれかとして読めたものと ``ALLOWED`` の行だけを通す。
言い換えが増えても、どの文脈でも読めない出現は「判定できない書き方」として落ちる。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple, Optional

import pytest

PLUGIN_ROOT = Path(__file__).resolve().parents[1]

SUFFIXES = {".md", ".json", ".yaml", ".yml"}
# 試験の入力・評価の記録・版の履歴は、その時点の書き方を写したものなので見ない。
SKIP_PARTS = {"tests", "fixtures", "eval-log", "__pycache__", ".build"}
SKIP_NAMES = {"CHANGELOG.md"}

# 既定の場所を指す path の出現。`system-spec`・`system-spec/`・`<project>/system-spec`・`./system-spec`・
# `$ROOT/system-spec` などのすべての形を拾う。token の境界は ASCII の語の文字と `-`・
# `.<語>` で判断する。助詞に接した日本語でも候補にする (`system-spec-harness` 等は拾わない)。
# rest は dir の下を指す部分 (`system-spec/` の後ろ)。
OCCURRENCE = re.compile(r"(?<![A-Za-z0-9_-])system-spec(?![A-Za-z0-9_-]|\.[A-Za-z0-9_])(?:/(?P<rest>[^\s`'\"(),\[\]|。、，]*))?")

# 文と節の区切り。表のセルの区切り (`|`) は文の区切りとしても扱う。
SENTENCE_END = re.compile(r"[。|]|[.!?](?=\s)")
CLAUSE_END = re.compile(r"[。、，,;；|]|[.!?](?=\s)")

# 出力の名前 (この名前を dir の下に名指す出現は、読めなければ「決め打ち」)。
OUTPUT_NAMES = {"index.md", "compile-provenance.json"}

# compile の出力先とは別に、いつも <project>/system-spec に置くもの (入力の側と既定の場所の記録)。
INPUT_SIDE = {
    "spec-state.json": "C01 の正本 (spec-state-contract.md の正本位置)",
    "fetched-references.json": "C02 の正本",
    "records.json": "C02 の取得素材",
    "retrieval-evidence": "C02 の取得証跡",
    "completeness-report.json": "receipt を求めたときの canonical report (既定の場所だけ)",
    "resume-receipt.json": "再利用 receipt (既定の場所だけ)",
}
# 出力を指す語。入力の節にこれがあると、入力の置き場所としては読まない。
OUTPUT_WORDS = (r"章|index|docset|ドキュメントセット|文書セット|生成|出力|書き出|仕様書|Markdown|\.md\b"
                r"|chapter|\boutputs?\b|generat|render|\bwrit(?:e|es|ten|ing)\b")


class Context(NamedTuple):
    """出現を「出力先の決め打ちではない」と読める既知の文脈 (1 行が 1 つの文脈)。"""
    name: str
    scope: str                     # 見る範囲: rest / clause / head / sentence / next (SCOPES)
    reads: re.Pattern
    unless: Optional[tuple[str, re.Pattern]]  # (範囲, 型) のどちらかにこれがあれば読まない
    dir_only: bool                 # dir そのもの (下のファイルを名指さない出現) に限る
    reason: str
    requires: Optional[tuple[str, re.Pattern]] = None


# 文脈の表。ここ (と ALLOWED) にない読み方は無い。足すときは理由と、その文脈だけが読む例 (CONTEXT_EXAMPLES) を書く。
CONTEXTS = [
    Context("input-path", "rest",
            re.compile(rf"^(?:{'|'.join(map(re.escape, INPUT_SIDE))})(?![A-Za-z0-9_.-])"), None, False,
            "正本の入力の場所: dir の下の、いつも既定の場所に置く入力と記録 (INPUT_SIDE) を名指す"),
    Context("input-clause", "clause",
            re.compile(r"spec-state\.json|fetched-references\.json|records\.json|retrieval-evidence|入力|正本|\binputs?\b",
                       re.I),
            ("clause", re.compile(OUTPUT_WORDS, re.I)), True,
            "正本の入力の場所: dir を、正本の入力 (spec-state.json など) を置く・読む場所として言う節。出力を指す語を含む節は除く"),
    Context("default", "head",
            re.compile(r"既定(?:は|では|値|出力先|の(?:場所|出力先|値|\s*[`<'\"]))|デフォルト"
                       r"|(?:--out-dir|out_dir|出力先|書き先)[`'\"]?\s*(?:を|が)?\s*"
                       r"(?:指定し(?:ない|なけれ)|渡さ(?:ない|なけれ)|省(?:く|略|いた)|無(?:い|けれ)|な(?:い|けれ))"
                       r"|\bby default\b|\bdefaults?\b|\bomitted\b", re.I),
            None, False,
            "既定の値の案内: 文の頭から出現までに「既定は」「既定の場所」「省くと」「--out-dir を指定しないと」「default」などがある"),
    Context("placeholder", "next",
            re.compile(r"^[`'\"*]*\s*(?:は|を)\s*(?:読むだけ|読み取り専用)"),
            ("before", re.compile(r"(?:--out-dir|--spec-dir|\bout_dir|\bspec_dir|\bOUT_DIR|\bSPEC_DOCSET_DIR)[`'\"]?\s*[:=]?\s*"
                                  r"[`'\"]?(?:<[^<>\s]+>/|\$\{?\w+\}?/|\./)?$")),
            True,
            "変数や引数で書き先を示し、この出現の用途を読み取り専用と明示する文。書き先の値そのものは除く",
            ("sentence", re.compile(r"\$\{?(?:OUT_DIR|SPEC_OUT_DIR|SPEC_DOCSET_DIR)\b\}?|\bSPEC_DOCSET_DIR\b|<out_dir>"
                                    r"|--out-dir(?:\s+|=)(?:<[^<>\s]+>|DIR\b|[\"']?\$)"))),
    Context("outside", "next", re.compile(r"^[`'\"*]*\s*(?:の)?外"), None, False,
            "その dir の外を言う (「`system-spec/` の外に置く」。中に書くとは言っていない)"),
    Context("the-string", "next", re.compile(r"^[`'\"]*\s*(?:の文字列|という文字列|が(?:本文に)?(?:出て|現れ))"), None, False,
            "場所ではなく文字列として言う (「本文に `system-spec` が出てきても」)"),
]
SCOPES = {"rest", "clause", "head", "sentence", "next", "before"}
CONTEXT_EXAMPLES = {
    "input-path": "`system-spec/spec-state.json` を読む",
    "input-clause": "`spec-state.json` は `system-spec/` に置く",
    "default": "`--out-dir` を省くと `system-spec/` に章を生成する",
    "placeholder": "章は `$OUT_DIR` に書き、`system-spec/` は読むだけにする",
    "outside": "レポートは `system-spec/` の外に書く",
    "the-string": "本文に `system-spec` が出てきても通す",
}

# 落ちる種類。どちらも、書き直すか、文脈の表か許可の一覧に足すことを求める。
FAILING_KINDS = {"output": "決め打ち", "unreadable": "判定できない書き方"}

# compile の prompt の道具の欄 (最初の句点まで)。
TOOLS = re.compile(r"\*\*ツール\*\*:\s*(?P<tools>[^。\n]*)")


class Occurrence(NamedTuple):
    line: str
    start: int
    end: int
    rest: Optional[str]


class Finding(NamedTuple):
    path: str
    line: int
    kind: str
    text: str
    column: int = 0
    mention: str = ""


def candidates(line: str) -> list[Occurrence]:
    return [Occurrence(line, m.start(), m.end(), m["rest"]) for m in OCCURRENCE.finditer(line)]


def _cut(line: str, start: int, end: int, boundary: re.Pattern) -> tuple[int, int]:
    """出現を含む文か節の範囲 (区切りは含めない)。"""
    begin = max((m.end() for m in boundary.finditer(line, 0, start)), default=0)
    after = boundary.search(line, end)
    return begin, after.start() if after else len(line)


def spans(occurrence: Occurrence) -> dict[str, str]:
    line, start, end = occurrence.line, occurrence.start, occurrence.end
    sentence = _cut(line, start, end, SENTENCE_END)
    clause = _cut(line, start, end, CLAUSE_END)
    return {
        "rest": occurrence.rest or "",
        "clause": line[clause[0]:clause[1]],
        "head": line[sentence[0]:start],
        "sentence": line[sentence[0]:sentence[1]],
        "next": line[end:],
        "before": line[:start],
    }


def reading(occurrence: Occurrence, contexts: list[Context] = CONTEXTS) -> Optional[Context]:
    """出現を読める文脈 (無ければ None)。"""
    text = spans(occurrence)
    for context in contexts:
        if context.dir_only and occurrence.rest:
            continue
        if context.unless and context.unless[1].search(text[context.unless[0]]):
            continue
        if context.requires and not context.requires[1].search(text[context.requires[0]]):
            continue
        if context.reads.search(text[context.scope]):
            return context
    return None


def names_output(rest: Optional[str]) -> bool:
    if not rest:
        return False
    name = rest.rstrip(":;.").rsplit("/", 1)[-1]
    return rest.startswith("*") or name.endswith(".md") or name in OUTPUT_NAMES


def classify(occurrence: Occurrence, contexts: list[Context] = CONTEXTS) -> Optional[str]:
    """文脈で読めたら None。読めなければ、出力の名前を指すとき「決め打ち」、ほかは「判定できない書き方」。"""
    if reading(occurrence, contexts):
        return None
    return "output" if names_output(occurrence.rest) else "unreadable"


def findings_in(path: str, text: str, contexts: list[Context] = CONTEXTS) -> list[Finding]:
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        for occurrence in candidates(line):
            kind = classify(occurrence, contexts)
            if kind:
                found.append(Finding(path, number, kind, line.strip(), occurrence.start + 1,
                                     line[occurrence.start:occurrence.end]))
    return found


def documents(root: Path = PLUGIN_ROOT) -> list[Path]:
    return sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix in SUFFIXES and p.name not in SKIP_NAMES
        and not SKIP_PARTS.intersection(p.relative_to(root).parts)
    )


def normalize(line: str) -> str:
    """行の全文を、前後と途中の空白の違いを除いて比べる形にする。"""
    return " ".join(line.split())


class Allowance(NamedTuple):
    path: str
    line: str  # 許可する行の全文 (normalize で比べる。行の一部では許可しない)
    reason: str


RECEIPT = "receipt を作れるのは既定の場所 (<project>/system-spec) へ compile した docset だけ (SKILL.md Step 4)"
HOOK = "hook が既定の場所を path segment で見分ける規則の例 (--out-dir の docset は §1.1 が別に扱う)"
NAME = "path ではなく、この plugin が扱う仕様書の名前として使う (場所を言っていない。schema の title・hook の説明)"
EVAL = "skills/assign-system-spec-completeness-evaluator"
RECEIPT_SCHEMA = f"{EVAL}/schemas/resume-receipt.schema.json"
GUARD_SCOPE = "hooks/references/hook-guard-protection-scope.md"

# 文脈の表で読めない、既定の場所に限る記述 (文脈の 4 つ目)。理由を書き、ここに無いものは直す。
# 行の全文で照らすので、同じファイルの別の行は通らない。
ALLOWED = [
    Allowance(f"{EVAL}/SKILL.md",
              '"artifact_snapshot": {"schema_version": "system-spec-artifact-snapshot/v1", '
              '"artifacts": {"system-spec/index.md": "<sha256>", "...": "..."}},',
              "既定の場所で compile したときの snapshot の鍵の例 (鍵は project 相対)"),
    Allowance(f"{EVAL}/SKILL.md",
              "- `scripts/build-resume-receipt.py` / `schemas/resume-receipt.schema.json` — canonical PASS report、"
              "gate 結果、fork ledger session、固定ゲート入力と `system-spec/` 全 Markdown の artifact digest に"
              "束縛した再利用 receipt の production writer / schema",
              RECEIPT),
    Allowance(f"{EVAL}/SKILL.md",
              "最初に、評価する docset と入力の場所を compile と同じ解決で求める。場所を自分で組み立てない "
              "(`system-spec/` を足したり、`spec_dir` の親を project root とみなしたりしない)。",
              "場所を自分で組み立てない、という禁止の例 (足してはいけないものとして既定の場所を挙げる)"),
    Allowance(RECEIPT_SCHEMA,
              '"required": ["system-spec/index.md", "system-spec/00-requirements-definition.md", '
              '"system-spec/completeness-report.json", "system-spec/spec-state.json", '
              '"system-spec/fetched-references.json"],',
              RECEIPT),
    Allowance(RECEIPT_SCHEMA, '"system-spec/index.md": {"type": "string", "pattern": "^[0-9a-f]{64}$"},', RECEIPT),
    Allowance(RECEIPT_SCHEMA,
              '"system-spec/00-requirements-definition.md": {"type": "string", "pattern": "^[0-9a-f]{64}$"},',
              RECEIPT),
    Allowance(RECEIPT_SCHEMA, '"title": "digest-bound system-spec resume receipt",', NAME),
    Allowance(f"{EVAL}/schemas/completeness-findings.schema.json",
              '"title": "system-spec completeness evaluation report (C05)",', NAME),
    Allowance("schemas/fetched-references.schema.json", '"title": "system-spec official reference records",', NAME),
    Allowance("schemas/spec-state.schema.json", '"title": "system-spec canonical elicitation state",', NAME),
    Allowance("hooks/hooks.json",
              '"description": "Protect confirmed system-spec chapters and the canonical spec state from unsafe '
              'mutation, and record audit sub-agent forks as tamper-independent evidence.",',
              NAME),
    Allowance(GUARD_SCOPE,
              "- `wc -l system-spec/*.md > /tmp/x` / `grep -l x system-spec/*.md > /tmp/x` (read + 安全な redirect)",
              HOOK),
    Allowance(GUARD_SCOPE,
              "(`cp /tmp/a system-spec/*.md` 等)。basename が記録・生成物 (`EXEMPT_NAMES`) なら"
              "保護対象になりえないので曖昧扱いしない。",
              HOOK),
]


def _allowed_by(finding: Finding, allowances: list[Allowance]) -> Optional[Allowance]:
    text = normalize(finding.text)
    return next((a for a in allowances if a.path == finding.path and normalize(a.line) == text), None)


def current_findings() -> list[Finding]:
    found = []
    for path in documents():
        relative = path.relative_to(PLUGIN_ROOT).as_posix()
        found += findings_in(relative, path.read_text(encoding="utf-8"))
    return found


def test_every_mention_of_the_default_location_is_read_in_a_known_context() -> None:
    bad = [f for f in current_findings() if not _allowed_by(f, ALLOWED)]
    assert not bad, (
        "既定の場所 (system-spec) の出現を、どの文脈でも読めない。compile の出力なら SPEC_DOCSET_DIR か"
        "「compile の出力先 (既定は `system-spec/`)」と書き直す。出力先の決め打ちでないなら、文脈の表 (CONTEXTS) か"
        "許可の一覧 (ALLOWED) に理由を書いて足す:\n" + "\n".join(
            f"{f.path}:{f.line}:{f.column} [{FAILING_KINDS[f.kind]}] {f.mention} — {f.text[:160]}" for f in bad))


def test_every_allowance_still_matches_a_line() -> None:
    found = current_findings()
    stale = [a for a in ALLOWED if not any(_allowed_by(f, [a]) for f in found)]
    assert not stale, f"直った行か、文脈で読めるようになった行の許可が残っている (一覧から消す): {stale}"


def test_every_allowance_and_context_has_a_reason() -> None:
    assert all(a.reason.strip() for a in ALLOWED)
    assert all(c.reason.strip() and c.scope in SCOPES for c in CONTEXTS)
    assert all(c.unless[0] in SCOPES for c in CONTEXTS if c.unless)
    assert all(c.requires[0] in SCOPES for c in CONTEXTS if c.requires)


@pytest.mark.parametrize("allowance", ALLOWED, ids=[f"{a.path}:{a.line[:24]}" for a in ALLOWED])
def test_an_allowance_passes_only_its_own_line(allowance: Allowance) -> None:
    """許可は 1 行だけを通す。同じファイルに、許可した行を含む別の行を書いても通らない。"""
    lines = {f.line for f in current_findings() if _allowed_by(f, [allowance])}
    assert len(lines) == 1, (allowance.path, sorted(lines))
    for variant in (allowance.line + " 追記", "追記 " + allowance.line, allowance.line[: len(allowance.line) // 2 + 8]):
        found = findings_in(allowance.path, variant)
        if found:
            assert not any(_allowed_by(f, ALLOWED) for f in found), variant
    assert findings_in(allowance.path, allowance.line + " 追記")


@pytest.mark.parametrize("context", CONTEXTS, ids=[c.name for c in CONTEXTS])
def test_every_context_is_needed_for_its_example(context: Context) -> None:
    """文脈の表の各行は、その行だけが読む例を持つ。行を除くと、その例は落ちる。"""
    assert set(CONTEXT_EXAMPLES) == {c.name for c in CONTEXTS}
    example = CONTEXT_EXAMPLES[context.name]
    assert findings_in("fixture.md", example) == []
    without = [c for c in CONTEXTS if c is not context]
    assert [f.kind for f in findings_in("fixture.md", example, without)] in (["unreadable"], ["output"]), example


@pytest.mark.parametrize("line", [
    "plugins/system-spec-harness/skills/run-system-spec-compile/SKILL.md",
    "`system-spec-artifact-snapshot/v1`",
    "content_roots.system_spec",
    "system-spec.json",
    "x-system-spec",
])
def test_a_name_that_contains_the_word_is_not_a_candidate(line: str) -> None:
    assert candidates(line) == []


@pytest.mark.parametrize("line", [
    "system-spec", "`system-spec/`", "<project>/system-spec", "./system-spec", "$ROOT/system-spec",
    "${CLAUDE_PROJECT_DIR:-$PWD}/system-spec", '"system-spec"', "--out-dir=system-spec", "system-spec/notes.json",
])
def test_every_form_of_the_default_location_is_a_candidate(line: str) -> None:
    assert len(candidates(line)) == 1


# レビュー (xr-L5j-claude.md の wording.py) の 21 文。13 文は落ち、8 文は通る。
REVIEW_WORDING_FLAGGED = [
    "章は `system-spec/` 以下に書き出す",
    "Chapters are written to `system-spec/`.",
    "compile writes chapters to `system-spec/`.",
    "出力先: `system-spec/`",
    "Output directory: `system-spec/`",
    "out_dir: system-spec",
    "章の置き場所は `system-spec/` 固定",
    "`system-spec/` へ章を出力する",
    "Save the docset under system-spec",
    "全章を `./system-spec` に生成する",
    "`python3 scripts/compile-spec-doc.py compile --out-dir system-spec`",
    "| 章の出力先 | `system-spec/` |",
    "生成物は system-spec ディレクトリに置く",
]
REVIEW_WORDING_PASSED = [
    "既定では `system-spec/` に章を生成する",
    "`--out-dir` を指定しないと `system-spec/` に章を書く",
    "`--out-dir` が無いときは `system-spec/` に章を生成する",
    "If `--out-dir` is omitted, compile writes chapters to `system-spec/`.",
    "By default, chapters are generated in `system-spec/`.",
    "Default output: `system-spec/`",
    "`system-spec/` に `spec-state.json` を置き、章は `--out-dir` に生成する",
    "hearing は `system-spec/` に spec-state.json を保存し、章は compile が出力先に生成する",
]


@pytest.mark.parametrize("line", REVIEW_WORDING_FLAGGED)
def test_the_review_wording_that_fixes_the_destination_is_flagged(line: str) -> None:
    found = findings_in("fixture.md", line)
    assert found and {f.kind for f in found} <= set(FAILING_KINDS), line


@pytest.mark.parametrize("line", REVIEW_WORDING_PASSED)
def test_the_review_wording_for_inputs_and_defaults_passes(line: str) -> None:
    assert findings_in("fixture.md", line) == []


# 文脈を広く取りすぎていないこと。既定の語が別の語の一部だったり、文が変わったり、出現が書き先の値そのものなら読まない。
@pytest.mark.parametrize("line", [
    "既定の評価を終えたら、章を `system-spec/` に書く",
    "既定の出力先は変えられる。章は `system-spec/` に書く",
    "証跡が無いとき、章は `system-spec/` に書く",
    "`spec-state.json` と章を `system-spec/` に書く",
    "章を `$OUT_DIR` に書く例: `compile --out-dir system-spec`",
    "SPEC_DOCSET_DIR=system-spec",
])
def test_a_context_does_not_reach_past_its_scope(line: str) -> None:
    found = findings_in("fixture.md", line)
    assert found and {f.kind for f in found} <= set(FAILING_KINDS), line


@pytest.mark.parametrize("line", [
    "全章をsystem-spec/に出力する",
    "全章をsystem-specへ書く",
    "章は `system-spec/` に書き、`$OUT_DIR` を照合する",
    "`$OUT_DIR` を照合してから章を `system-spec/` に書く",
])
def test_location_candidates_are_independent_of_japanese_spacing_and_other_placeholders(line):
    assert findings_in("fixture.md", line)


def test_compact_japanese_wording_can_still_explain_the_input_path():
    assert findings_in("fixture.md", "入力はsystem-spec/spec-state.jsonを読む") == []


# 起点 (27e3f132) の文書にあった、レビューが挙げた行。直したら検出が消えることを試験が確かめられるように、
# 検出器がこれを拾うことを固定する。
REVIEW_FINDINGS = [
    (f"{EVAL}/references/aspect-criteria.md",
     "| `design_knowledge_reflection` | 設計知識反映 | C05 R1-score が自前評価 (**独立 auditor なし**) | `system-spec/` 配下の全 Markdown (`Path.rglob(\"*.md\")`) / `resource-map.yaml` | (機械層=ポインタ存在 / 意味層=原則の具体適用) |"),
    (f"{EVAL}/references/aspect-criteria.md",
     "- 本観点は独立 auditor を立てず C05 R1-score が `system-spec/` 配下の全 Markdown と `resource-map.yaml` を直接読んで評価する"),
    (f"{EVAL}/references/scoring-rubric.json",
     "      \"primary_input\": \"system-spec/ 配下の全 Markdown (Path.rglob('*.md')) / ref-system-design-knowledge/references/resource-map.yaml\","),
    ("skills/run-system-spec-compile/references/chapter-template.md",
     "`scripts/compile-spec-doc.py` が各カテゴリ章 (`system-spec/<category>.md`) を生成する際の決定論構造。"),
    (f"{EVAL}/references/resource-map.yaml", "    path: system-spec/"),
    ("README.md",
     "`fetched-references.json` (C02 出力) → C03/C08 が消費。`system-spec/*.md`+`index.md` (C03 出力・章 frontmatter が C11 判定ソース) → C05/C11 が参照。"),
    ("RUNBOOK.md",
     "- 中間成果物: `spec-state.json` (収集マトリクス+質疑ログ) / `fetched-references.json` (出典記録) / `system-spec/*.md` + `index.md` (仕様書ドキュメントセット)。"),
    ("plugin-composition.yaml",
     "    outputs: [spec-state.json, fetched-references.json, system-spec/*.md, index.md, 評価レポート]"),
    # L5h が他レーンへ回した 3 件 (起点 e5becad7 の文)。L5i で直した。
    ("docs/requirements-foundation-framework.md",
     "4. **要件定義書**: C03 compile が `system-spec/00-requirements-definition.md` を**最初の章**として生成し、"
     "上位概念 (U1-U9) を明示する。"),
    ("skills/run-system-spec-elicit/SKILL.md",
     "- C03 (`run-system-spec-compile`) は `requirements_foundation` を `system-spec/00-requirements-definition.md`"
     " (要件定義書=憲法) として先頭章に生成し、各技術章 frontmatter に `serves_goals` を持たせて全章を貫通させる。"),
    ("skills/run-system-spec-elicit/references/spec-state-contract.md",
     "取得資料の記録ファイル `fetched-references.json` も同ディレクトリ配下 **`${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/fetched-references.json`** に置く。"
     "生成物 (章 Markdown・index) も同じ `system-spec/` に集約するため、`plugin.json` の "
     "`permissions.filesystem: ${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/**` が正本・生成物・記録の全てを被覆する (F4: 追加 permission 不要)。"),
    ("skills/assign-system-spec-completeness-evaluator/SKILL.md",
     "writer はレポートのスナップショットと現在値の完全一致を要求し、固定ゲート入力と `system-spec/` 配下の全 Markdown を個別 digest へ束縛する。"),
]


@pytest.mark.parametrize(("path", "line"), REVIEW_FINDINGS, ids=[p for p, _ in REVIEW_FINDINGS])
def test_the_detector_catches_the_lines_the_review_named(path: str, line: str) -> None:
    found = findings_in(path, line)
    assert found and {f.kind for f in found} <= set(FAILING_KINDS)
    assert not any(_allowed_by(f, ALLOWED) for f in found)


# dir を書き先として書く形。L5h の検出器はどれも拾わなかった。
DESTINATION_FORMS = [
    "固定の `system-spec/` に各章を生成する",
    "`system-spec/` に章を書く",
    "各章を `system-spec/` に生成する",
    "compile は `system-spec/` へ index.md と章を出力する",
    "| 出力 | `system-spec/` の下に docset を置く |",
    "生成物 (章 Markdown・index) も同じ `system-spec/` に集約する",
    "`system-spec/` に、確定した仕様書を書き出す",
]


@pytest.mark.parametrize("line", DESTINATION_FORMS)
def test_the_detector_catches_a_dir_named_as_the_destination_of_the_output(line: str) -> None:
    found = findings_in("x.md", line)
    assert found and {f.kind for f in found} <= set(FAILING_KINDS)
    for path in {a.path for a in ALLOWED}:
        assert not any(_allowed_by(f, ALLOWED) for f in findings_in(path, line)), path


@pytest.mark.parametrize("line", [
    "入力の `spec-state.json` と `fetched-references.json` は `system-spec/` から読み",
    "`${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/spec-state.json` を作る",
    "`system-spec/retrieval-evidence/<target_id>.json` の取得証跡",
    "compile の出力先 (既定は `system-spec/`。`/spec-compile --out-dir` で変えられる) の `*.md`",
    "`SPEC_DOCSET_DIR` (compile の出力先。既定は `system-spec/`) 配下の全 Markdown",
    "そのパスは `system-spec/` の外に置き",
    "既定の場所 (`<project>/system-spec`) と",
    "plugins/system-spec-harness/skills/run-system-spec-compile/SKILL.md",
    "`spec-state.json` は `system-spec/` に置く",
    "渡さないときは既定の `<project>/system-spec` になる",
    "出力先を渡さなければ `system-spec/` になる",
    "compile の出力先 (既定は `system-spec/`) に各章を生成する",
    "入力は `system-spec/` から読み、章は compile の出力先に書く",
])
def test_the_detector_leaves_inputs_and_defaults_alone(line: str) -> None:
    assert findings_in("x.md", line) == []


def test_an_unknown_path_under_system_spec_cannot_be_read() -> None:
    assert [f.kind for f in findings_in("x.md", "`system-spec/notes.json` に書く")] == ["unreadable"]


def _tools(text: str) -> list[list[str]]:
    return [[t.split("(")[0].strip() for t in m["tools"].split("/")] for m in TOOLS.finditer(text)]


def test_compile_prompts_do_not_list_write_for_the_index_and_chapters() -> None:
    """compile の SKILL.md は章と index を Write / Edit で直接書くことを禁じる (Gotchas 1)。"""
    prompts = sorted((PLUGIN_ROOT / "skills/run-system-spec-compile/prompts").glob("*.md"))
    granted = {
        p.name: tools for p in prompts for tools in _tools(p.read_text(encoding="utf-8"))
        if {"Write", "Edit"} & set(tools)
    }
    assert not granted, f"compile の prompt が Write / Edit を道具に挙げている: {granted}"


def test_the_tool_check_catches_the_line_the_review_named() -> None:
    review = "- **ツール**: Read / Write (SKILL.md 手順 0 で `paths` が解いた `out_dir`) / Bash。"
    assert _tools(review) == [["Read", "Write", "Bash"]]


@pytest.mark.parametrize("line", [
    "固定の `<project>/system-spec` に各章を生成する",
    "Write all chapters to system-spec/",
    "| 出力 | system-spec/ |",
    "`compile --out-dir system-spec/`",
    "```sh\nspec-compile --out-dir=./system-spec\n```",
    "Generate chapters into `$ROOT/system-spec`",
    "各章を system-spec に書く",
])
def test_the_detector_finds_fixed_destinations_in_prose_tables_and_code(line):
    found = findings_in("fixture.md", line)
    assert found and {f.kind for f in found} <= set(FAILING_KINDS)


@pytest.mark.parametrize("line", [
    "`spec-state.json` は `system-spec/` に置き、章は compile の出力先に書く",
    "章の出力先の既定は `system-spec/`",
    "`--out-dir` を省くと `system-spec/` に章を生成する",
    "The default is `system-spec`.",
    "Store spec-state.json in `system-spec/`.",
])
def test_the_detector_allows_documenting_inputs_and_defaults(line):
    assert findings_in("fixture.md", line) == []
