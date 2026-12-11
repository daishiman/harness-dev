#!/usr/bin/env python3
# /// script
# name: lint-harness-calibration
# purpose: skill・agent・command・prompt の文面から、いまのモデルの足を引っ張るハーネスの書き方 (強調語・推論の足場・委譲の義務・検証の儀式・冗長なレビュー段・一律の承認要求・資源の信号の欠落) を検出する。正本は references/harness-calibration-canon.md。Claude Code・Codex・Antigravity・Grok のどれで動く生成物にも同じ基準を当てる。
# inputs:
#   - argv: [<path> ...] [--plugin-root <dir>] [--json] [--fail-on error|warn] | --self-test
# outputs:
#   - stdout: 指摘の一覧 (text か JSON)
#   - exit: 0=fail-on 以上の指摘なし / 1=指摘あり、または走査 0 件 / 2=使い方の誤り
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""ハーネス較正の lint。

見るのは文面の形だけで、意味の判定 (固定手順の要否・委譲の妥当さ・予算の大きさ) はしない。
それは評価器が references/harness-calibration-canon.md を読んで判断する。

指摘の重さ:
  error : 正本のアンチパターンそのもの。生成の gate で止める。
  warn  : アンチパターンの可能性が高い。人か評価器が分類 (正本の 4 分類) を決める。
  keep  : 境界 (承認・秘密情報・破壊的操作など、正本の分類 4) の文脈にある。規則は残し、
          強調語を外して条件と理由の形へ言い換えることだけを勧める。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

TOOL_VERSION = "1.0.0"
_PLUGIN_ROOT = Path(__file__).resolve().parent.parent
CANON = "references/harness-calibration-canon.md"
DEFAULT_SCOPES = ("skills", "agents", "commands")
SEVERITY_RANK = {"keep": 0, "warn": 1, "error": 2}

# 走査しないファイル。履歴・キャッシュ・記録・提案は、過去の文面や外部の文面をそのまま持つ。
EXCLUDE_NAME_RE = re.compile(r"(?i)^(changelog.*|.*cache.*|.*\.template)\.md$")
EXCLUDE_DIR_PARTS = frozenset({"log", "logs", "proposals", "eval-log", "vendor", "node_modules", ".build", "__pycache__"})


@dataclass(frozen=True)
class Rule:
    rule_id: str
    name: str
    pattern: re.Pattern[str]
    fix: str


RULES: tuple[Rule, ...] = (
    Rule(
        "HC-09",
        "強調語",
        re.compile(
            r"(?<![A-Za-z_])(?:IMPORTANT|CRITICAL|MUST(?: NOT)?|NEVER|ALWAYS)(?![A-Za-z_])"
            r"|絶対に|必ず|厳守|くれぐれも|細心の注意|何があっても|決して"
        ),
        "強調語を外し、当てはまる場面と理由を書いた普通の文にする。浅いなら effort を上げる",
    ),
    Rule(
        "HC-03",
        "推論の足場",
        re.compile(
            r"(?i)<\s*(?:thinking|brainstorm|scratchpad|reasoning)\s*>|step[- ]by[- ]step"
            r"|ステップ・?バイ・?ステップ|段階的に考え|思考過程を(?:書|出|記)|推論を(?:書き出|出力|記述)"
            r"|think[- ]tool|考えるための(?:ツール|欄)"
        ),
        "考える場所や手順の指定を消し、考える深さは effort で決める",
    ),
    Rule(
        "HC-06",
        "委譲の誤較正",
        re.compile(
            r"(?:必ず|常に|すべて|全て|毎回)[^。\n]{0,20}(?:サブエージェント|SubAgent|subagent|Agent ツール|Task ツール)"
            r"[^。\n]{0,12}(?:委譲|任せ|起動|渡す|渡し)"
            r"|(?i:(?:always|must)\s+delegate|delegate\s+(?:every|all)\b)"
        ),
        "委譲が割に合う条件 (文脈が重い・独立に並べられる・評価を作り手から切り離す) を書き、義務にしない",
    ),
    Rule(
        "HC-01",
        "検証の儀式",
        re.compile(
            r"毎回[^。\n]{0,20}(?:読み直|再確認|確認し直|再読|もう一度)"
            r"|各(?:ステップ|手順|段階|操作)[^。\n]{0,12}(?:後|ごと|たび)[^。\n]{0,12}(?:再確認|確認|検証)"
            r"|(?i:(?:double|triple)[- ]check|re-?read[^.\n]{0,30}(?:every|each) time"
            r"|after (?:every|each) (?:step|tool call)[^.\n]{0,30}(?:verify|check|confirm))"
        ),
        "途中の再確認を消し、完成物に対する完了条件の検査 1 回にまとめる",
    ),
    Rule(
        "HC-02",
        "冗長なレビュー段",
        re.compile(
            r"(?:すべて|全て|各|毎回)の?ツール呼び出し[^。\n]{0,20}(?:レビュー|査読|確認)"
            r"|(?:各|全)(?:フェーズ|段階|Phase|ステップ)[^。\n]{0,16}(?:レビュアー|レビュー担当|評価器)を?(?:挟|置|起動)"
            r"|(?i:review (?:every|each) tool call)"
        ),
        "段ごとのレビューを消し、最終成果物への完了検査 1 回にする",
    ),
    Rule(
        "HC-10",
        "一律の承認要求",
        re.compile(
            r"(?:すべて|全て|あらゆる)の?(?:操作|変更|コマンド|ツール)[^。\n]{0,16}前に[^。\n]{0,12}(?:承認|許可|確認)を(?:求|得)"
            r"|(?i:ask (?:for )?(?:permission|approval) before (?:every|any|each))"
        ),
        "承認は境界 (外部への投稿・破壊的操作・秘密情報・利用者が決めること) に絞り、それ以外は外す",
    ),
)

# 境界の文脈 (正本の分類 4)。この語が近くにある指摘は、規則そのものは残す対象になりうる。
BOUNDARY_RE = re.compile(
    r"(?i)承認|許可|秘密|機密|資格情報|credential|secret|api[_ ]?key|token|破壊|削除|上書き|rm -rf|--force|force[- ]push"
    r"|外部|投稿|公開|個人情報|権限|deny|sandbox|サンドボックス|課金|本番|production|commit|push"
)

FENCE_RE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
GOAL_SEEK_LOOP_RE = re.compile(r"^###\s+(?:ゴールシークループ|Goal[- ]seek loop)", re.M)
# render-frontmatter.py の resource_policy がループ節の先頭に出す行の見出し語。
RESOURCE_SIGNAL_RE = re.compile(r"急ぐか使い切るか|hurry or use")
# アンチパターンを禁じる文 (「各手順ごとに確認を挟まない」) と、その無駄を言う譲歩の文 (「毎回読み直しても
# 同じ判定が出るだけ」) は、正本に沿った文なので指摘しない。日本語は打ち消しが句の後ろ、英語は前に来る。
# 強調語 (HC-09) は打ち消しの文でも強調語なので除かない。
NEGATED_AFTER_RE = re.compile(r"[^。\n]{0,16}?(?:ない|ず[、。]|不要|禁止|やめる|ても[、,])")
NEGATED_BEFORE_RE = re.compile(r"(?i)(?:\bdo not|\bdon't|\bno need to|\bwithout)\s+(?:\w+\s+){0,2}$")


@dataclass(frozen=True)
class Finding:
    rule_id: str
    name: str
    severity: str
    path: str
    line: int
    excerpt: str
    fix: str


def classify_severity(rule_id: str, line: str, near: str) -> str:
    """指摘の重さ (error / warn / keep) を決める。

    rule_id: RULES の ID。line: 指摘のあった行 (コードと HTML コメントは除いた後)。
    near: その行と前後 1 行をつないだ文字列。境界の文脈かどうかの判定に使う。
    """
    # HC-10 は境界の語 (承認) を自分のパターンに含むので、境界の文脈かどうかでは下げない。
    # 一律の承認は境界を広げすぎた形そのもので、正本では削除の分類に入る。
    if rule_id == "HC-10":
        return "error"
    boundary = BOUNDARY_RE.search(near) is not None
    # 強調語は境界の規則 (分類 4) にも説明の文にも出る。形だけでは削除と決められないので
    # gate では止めず、境界の文脈では規則を残して言い換えだけを勧める。
    if rule_id == "HC-09":
        return "keep" if boundary else "warn"
    # 推論の足場・委譲の義務・検証の儀式・冗長なレビュー段は正本の削除の分類。境界の文脈
    # (削除の前の確認など) では安全の層の可能性があるので、人か評価器の判断に回す。
    return "warn" if boundary else "error"


def prose_lines(text: str) -> list[tuple[int, str]]:
    """モデルが指示として読む行だけを (行番号, 本文) で返す。

    frontmatter は description の行だけ、fenced code block と inline code と HTML コメントは除く。
    コードや引用した例はモデルへの指示ではなく、強調語を数えると誤検出になる。
    """
    text = HTML_COMMENT_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    lines = text.split("\n")
    out: list[tuple[int, str]] = []
    start = 0
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                for fm_idx in range(1, idx):
                    if lines[fm_idx].startswith("description:"):
                        out.append((fm_idx + 1, lines[fm_idx]))
                start = idx + 1
                break
    in_fence = False
    for idx in range(start, len(lines)):
        raw = lines[idx]
        if FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out.append((idx + 1, INLINE_CODE_RE.sub("", raw)))
    return out


def lint_text(text: str, rel: str) -> list[Finding]:
    findings: list[Finding] = []
    rows = prose_lines(text)
    for pos, (lineno, body) in enumerate(rows):
        if not body.strip():
            continue
        near = " ".join(r[1] for r in rows[max(0, pos - 1): pos + 2])
        for rule in RULES:
            for match in rule.pattern.finditer(body):
                if rule.rule_id != "HC-09" and (
                    NEGATED_AFTER_RE.match(body, match.end())
                    or NEGATED_BEFORE_RE.search(body[: match.start()])
                ):
                    continue
                severity = classify_severity(rule.rule_id, body, near)
                excerpt = body.strip()
                if len(excerpt) > 160:
                    lo = max(0, match.start() - 60)
                    excerpt = "…" + body[lo: lo + 150].strip() + "…"
                findings.append(Finding(rule.rule_id, rule.name, severity, rel, lineno, excerpt, rule.fix))
                break
    findings.extend(check_resource_signal(text, rel))
    return findings


def check_resource_signal(text: str, rel: str) -> list[Finding]:
    """HC-07/HC-08: ゴールシークで回る skill のループ節が、資源の条件を持っているか。

    予算の大きさは文面から判定できないので、節の有無だけを keep で知らせる (gate では止めない)。
    """
    loop = GOAL_SEEK_LOOP_RE.search(text) if Path(rel).name == "SKILL.md" else None
    if loop is None or RESOURCE_SIGNAL_RE.search(text):
        return []
    lineno = text[: loop.start()].count("\n") + 1
    return [
        Finding(
            "HC-08",
            "時間感覚の欠如",
            "keep",
            rel,
            lineno,
            "### ゴールシークループ に資源の条件が無い",
            "上限・急ぐか使い切るか・避けたい止まり方・日付・環境の問題を書く (references/harness-calibration-canon.md「ループ節の資源の条件」)",
        )
    ]


def iter_targets(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for path in paths:
        if path.is_file():
            if path.suffix == ".md":
                out.append(path)
            continue
        for md in sorted(path.rglob("*.md")):
            if EXCLUDE_NAME_RE.match(md.name) or EXCLUDE_DIR_PARTS.intersection(md.parts):
                continue
            out.append(md)
    return out


def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def scan(paths: list[Path], root: Path) -> tuple[int, list[Finding]]:
    targets = iter_targets(paths)
    findings: list[Finding] = []
    for md in targets:
        findings.extend(lint_text(md.read_text(encoding="utf-8"), _rel(md, root)))
    return len(targets), findings


def render_text(scanned: int, findings: list[Finding]) -> str:
    lines = [f"{f.path}:{f.line}: [{f.severity}] {f.rule_id} {f.name}: {f.excerpt}" for f in findings]
    counts = {s: sum(1 for f in findings if f.severity == s) for s in ("error", "warn", "keep")}
    lines.append(
        f"scanned={scanned} error={counts['error']} warn={counts['warn']} keep={counts['keep']} (正本: {CANON})"
    )
    return "\n".join(lines)


def run(paths: list[Path], root: Path, as_json: bool, fail_on: str) -> int:
    missing = [p for p in paths if not p.exists()]
    if missing:
        print(f"対象が見つからない: {', '.join(map(str, missing))}", file=sys.stderr)
        return 2
    scanned, findings = scan(paths, root)
    if as_json:
        counts = {s: sum(1 for f in findings if f.severity == s) for s in ("error", "warn", "keep")}
        payload = {
            "tool": "lint-harness-calibration",
            "version": TOOL_VERSION,
            "canon": CANON,
            "scanned": scanned,
            "counts": counts,
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(scanned, findings))
    if scanned == 0:
        print("走査したファイルが 0 件 (対象の指定を確かめる)", file=sys.stderr)
        return 1
    threshold = SEVERITY_RANK[fail_on]
    return 1 if any(SEVERITY_RANK[f.severity] >= threshold for f in findings) else 0


SELF_TEST_CASES: tuple[tuple[str, str, str | None], ...] = (
    # (説明, 本文, 期待する rule_id。None は指摘なし)
    ("英語の強調語", "IMPORTANT: read the file first.", "HC-09"),
    ("日本語の強調語", "出力は必ず JSON にする。", "HC-09"),
    ("推論の足場", "Think step by step inside <thinking> tags.", "HC-03"),
    ("委譲の義務", "調査はすべてサブエージェントに委譲する。", "HC-06"),
    ("検証の儀式", "毎回ファイルを読み直してから編集する。", "HC-01"),
    ("冗長なレビュー段", "すべてのツール呼び出しの後にレビューを挟む。", "HC-02"),
    ("一律の承認要求", "すべての操作の前に利用者の承認を求める。", "HC-10"),
    ("inline code は数えない", "例: `IMPORTANT` のような語を使わない。", None),
    ("ふつうの文", "完成物を完了チェックリストで検査し、未達は理由と一緒に返す。", None),
    ("儀式を禁じる文", "評価は完成物に対して行い、途中の各手順ごとに確認やレビューを挟まない。", None),
    ("英語で禁じる文", "Do not double-check each file after writing it.", None),
    ("無駄を言う譲歩の文", "触っていない節を毎回読み直しても、同じ判定が出るだけである。", None),
)


def _self_test() -> int:
    failures: list[str] = []
    for label, body, expected in SELF_TEST_CASES:
        got = {f.rule_id for f in lint_text(body + "\n", "fixture.md")}
        if expected is None and got:
            failures.append(f"{label}: 指摘なしのはずが {sorted(got)}")
        if expected is not None and expected not in got:
            failures.append(f"{label}: {expected} が出ない (出たのは {sorted(got)})")
    fenced = "```\nALWAYS run this.\n```\n"
    if lint_text(fenced, "fixture.md"):
        failures.append("fenced code block の中を数えた")
    boundary = "外部へ投稿する前には必ず利用者の承認を得る。\n"
    sev = {f.severity for f in lint_text(boundary, "fixture.md")}
    if sev != {"keep"}:
        failures.append(f"境界の文脈の強調語は keep のはずが {sorted(sev)}")
    plain = "出力は必ず JSON にする。\n"
    sev = {f.severity for f in lint_text(plain, "fixture.md")}
    if "keep" in sev or not sev:
        failures.append(f"境界でない強調語は error か warn のはずが {sorted(sev)}")
    skill = "---\nname: run-x\ndescription: x とき、y ときに使う。\n---\n## ゴールシーク実行\n### ゴールシークループ\n"
    if {f.rule_id for f in lint_text(skill, "skills/run-x/SKILL.md")} != {"HC-08"}:
        failures.append("資源の条件が無いループ節で HC-08 が出ない")
    if failures:
        print("self-test FAIL:\n  " + "\n  ".join(failures), file=sys.stderr)
        return 1
    print(f"self-test OK ({len(SELF_TEST_CASES) + 4} cases)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", type=Path, help="走査するファイルかディレクトリ。省略時は plugin の skills/ agents/ commands/")
    parser.add_argument("--plugin-root", type=Path, default=_PLUGIN_ROOT, help="省略時の走査の基点と、表示する相対パスの基点")
    parser.add_argument("--json", action="store_true", help="JSON で出力する")
    parser.add_argument("--fail-on", choices=("error", "warn"), default="error", help="この重さ以上の指摘で exit 1")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return _self_test()
    root = args.plugin_root
    paths = args.paths or [root / scope for scope in DEFAULT_SCOPES if (root / scope).exists()]
    return run(paths, root, args.json, args.fail_on)


if __name__ == "__main__":
    sys.exit(main())
