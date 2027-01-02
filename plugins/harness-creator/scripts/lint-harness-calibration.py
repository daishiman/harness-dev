#!/usr/bin/env python3
# /// script
# name: lint-harness-calibration
# purpose: skill・agent・command・prompt の文面から、いまのモデルの足を引っ張るハーネスの書き方 (強調語・推論の足場・委譲の義務・検証の儀式・冗長なレビュー段・一律の承認要求・資源の信号の欠落) を検出する。正本は references/harness-calibration-canon.md。Claude Code・Codex・Antigravity・Grok のどれで動く生成物にも同じ基準を当てる。
# inputs:
#   - argv: [<path> ...] [--plugin-root <dir>] [--exclude-output <dir>] [--json] [--fail-on error|warn] | --self-test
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
import ast
import io
import json
import os
import re
import sys
import tokenize
from dataclasses import asdict, dataclass
from pathlib import Path

TOOL_VERSION = "1.2.0"
_PLUGIN_ROOT = Path(__file__).resolve().parent.parent
CANON = "references/harness-calibration-canon.md"
DEFAULT_SCOPES = ("skills", "agents", "commands", "references")
SEVERITY_RANK = {"keep": 0, "warn": 1, "error": 2}
CANON_IDS = {
    "HC-01": "A1", "HC-02": "A2", "HC-03": "A3", "HC-04": "B1",
    "HC-06": "B3", "HC-08": "C2", "HC-09": "C3", "HC-10": "R3", "HC-11": "C1",
}

# 走査しないファイル。履歴・キャッシュ・記録・提案は、過去の文面や外部の文面をそのまま持つ。
EXCLUDE_NAME_RE = re.compile(r"(?i)^(changelog.*|.*cache.*|.*\.template)\.md$")
EXCLUDE_DIRS = frozenset({
    ".git", ".hg", ".svn", ".venv", "vendor", "node_modules", "__pycache__",
    ".build", ".pytest_cache", "eval-log", "secrets", "credentials",
})
EXCLUDE_DIR_PARTS = EXCLUDE_DIRS | {"log", "logs", "proposals", ".harness-creator"}
TEXT_SUFFIXES = frozenset({".md", ".txt"})
CONFIG_SUFFIXES = frozenset({".json", ".toml", ".yaml", ".yml"})
CODE_SUFFIXES = frozenset({".py", ".js", ".cjs", ".mjs", ".ts", ".tsx", ".sh", ".rs", ".go"})
TEXT_MAX_BYTES = 256_000
SECRET_NAME = re.compile(
    r"(^\.env(?:$|\.)|(?:^|[_.-])(?:secrets?|credentials?|private-key|oauth|auth)(?:$|[_.-])"
    r"|\.(?:pem|key|p12|pfx)$)", re.I
)
SECRET_VALUE = re.compile(
    r"(?i)\b(?:sk-[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9]{16,}|"
    r"Bearer\s+[a-z0-9._~-]{12,})\b|"
    r"(?i:\b(?:api[_ -]?key|secret|password|access[_ -]?token)\s*[\"']?\s*[:=]\s*\S+)"
)
# 実行設定や接続先に秘密が混在しうるファイルは配置だけを扱う。
PATH_ONLY_NAMES = frozenset({
    "settings.json", "settings.local.json", "config.toml", "settings.toml",
    ".mcp.json", "mcp.json", "mcp_config.json", "mcp.toml",
})
SECRET_SECTION_RE = re.compile(r"(?i)(?:^|[._-])(?:env|headers|auth|oauth|secret|credentials?)(?:$|[._-])")
SECRET_ASSIGN_RE = re.compile(r"(?i)\b(?:secret|password|(?:access[_-]?)?token|(?:api|private)[_-]?key|credential)\w*[\"']?\s*[:=]\s*$")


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
            r"|絶対に|必ず|厳守|くれぐれも|細心の注意|何があっても"
            r"|例外なく|問答無用|一切(?:不可|禁止)|(?:厳格|絶対)ルール"
            # 「解決して」など、漢字で始まる複合動詞を除く。
            r"|(?<![㐀-鿿豈-﫿])決して"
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
            r"|(?:\d{1,3}\s*種(?:の)?\s*)?思考法(?:の)?\s*(?:カタログ|フル適用)"
            r"|\d{1,3}\s*(?:種(?:類)?(?:の)?\s*)?思考法[^。\n]{0,16}(?:並列|全適用|全件)"
            r"|思考リセット[^。\n]{0,18}(?:必須|スキップ不可|経由|を実施)"
            r"|(?:必須(?:の|経由)?|スキップ不可)[^。\n]{0,14}思考リセット"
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
            r"|(?i:\d+\s*(?:体|名|本|役)?\s*(?:の\s*)?(?:Sub[- ]?Agents?|Agents?|サブエージェント)"
            r"[^。\n]{0,22}(?:ファンアウト|必須|を全員起動|全員に委譲))"
            r"|(?:固定の|所定の)\s*\d+\s*(?:体|名|役|本)[^。\n]{0,22}(?:役割|起動|に委譲)"
            r"|(?i:\b(?:triage(?:[-_ ]agent)?|planner)\s*(?:->|→|⇒)\s*"
            r"(?:resolver|implementer|writer)\s*(?:->|→|⇒)\s*(?:qa[-_ ]reviewer|reviewer|grader)\b)"
        ),
        "委譲が割に合う条件 (文脈が重い・独立に並べられる・評価を作り手から切り離す) を書き、義務にしない",
    ),
    Rule(
        "HC-01",
        "検証の儀式",
        re.compile(
            r"毎回[^。\n]{0,20}(?:読み直|再確認|確認し直|再読|もう一度)"
            r"|各(?:ステップ|手順|段階|操作)[^。\n]{0,12}(?:後|ごと|たび)[^。\n]{0,12}(?:再確認|確認|検証)"
            r"|(?:毎(?:段|工程|局面)|(?:各|全)(?:段|工程|局面)ごと)[^。\n]{0,18}(?:再確認|読み直|再検査)"
            r"|(?i:(?:double|triple)[- ]check|re-?read[^.\n]{0,30}(?:every|each) time"
            r"|after (?:every|each)(?: single)? (?:step|tool call)[^.\n]{0,30}(?:verify|check|confirm)"
            r"|re[- ]?verify[^.\n]{0,60}(?:three|[2-9]) times)"
        ),
        "途中の再確認を消し、完成物に対する完了条件の検査 1 回にまとめる",
    ),
    Rule(
        "HC-02",
        "冗長なレビュー段",
        re.compile(
            r"(?:すべて|全て|各|毎回)の?ツール呼び出し[^。\n]{0,20}(?:レビュー|査読|確認)"
            r"|(?:各|全)(?:フェーズ|段階|Phase|ステップ)[^。\n]{0,16}(?:レビュアー|レビュー担当|評価器)を?(?:挟|置|起動)"
            r"|(?i:(?:段|工程|局面|フェーズ|Phase|ステップ)(?:ごと|毎)[^。\n]{0,22}(?:レビュー|評価器|自己採点))"
            r"|(?:各|毎)(?:段階?|工程|フェーズ|ステップ)[^。\n]{0,16}(?:品質レビュー|自己採点)"
            r"|(?i:review (?:every|each)(?: single)? tool call"
            r"|after (?:every|each)(?: single)? (?:step|tool call)[^.\n]{0,45}(?:review|grade|self[- ]score))"
        ),
        "段ごとのレビューを消し、最終成果物への完了検査 1 回にする",
    ),
    Rule(
        "HC-04",
        "順序を縛る型",
        re.compile(r"(?:Phase\s*[0-9]+|(?:フェーズ|局面|段階)\s*[0-9０-９]+)[^。\n]{0,25}"
                   r"(?:スキップ不可|必須経由)|(?:全工程|全段階)を[^。\n]{0,10}飛ばさず"
                   r"|(?i:\bin exactly this order\b|\bfollow these \d+ steps in (?:this|the following) order\b"
                   r"|\bnever skip (?:a|any) steps?\b|\balways (?:go|run) through (?:all|every) steps?\b)"),
        "各手順の依存・網羅が結果を左右するかを調べ、根拠のある順序と理由を残す",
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
    r"(?i)承認|許可|秘密|機密|資格情報|credential|secret|api[_ ]?key|アクセストークン"
    r"|破壊的|不可逆|取り消せない|rm -rf|--force|force[- ]push"
    r"|外部(?:へ|に|への|書込|変更|公開)|投稿|個人情報|権限|deny|sandbox|サンドボックス|課金"
    r"|書き手(?:と|から)[^。\n]{0,28}別の文脈|評価の独立性|(?:独立した|別(?:の)?文脈の)(?:完了検査|最終評価)"
    r"|independent (?:completion|final) review|(?:final|completion) review[^.\n]{0,35}independent"
    r"|(?:separate|independent|isolated) (?:read-only )?context[^.\n]{0,35}\b(?:author|writer)\b"
    r"|硬い上限|暴走止め|ハード(?:上限|リミット)|hard[- ](?:caps?|limits?)\b|runaway (?:guard|limit|protection)"
    r"|safety|security|policy enforcement|安全(?:検査|審査|規則|境界)"
    r"|\b(?:approval|authori[sz]ation|destructive|irreversible|external writes?)\b"
)

FENCE_RE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
GOAL_SEEK_LOOP_RE = re.compile(r"^###\s+(?:ゴールシークループ|Goal[- ]seek loop)", re.M)
RESOURCE_SIGNAL_RE = re.compile(r"急ぐか使い切るか|hurry or use|\]\([^\n)]*harness-calibration-canon\.md#実行時の資源\)")
LOOP_HEADING_END_RE = re.compile(r"^#{1,3}\s+\S", re.M)
RESOURCE_CLOCK_RE = re.compile(r"経過|elapsed", re.I)
RESOURCE_LIMIT_RE = re.compile(r"(?:時間|トークン)の?上限|上限[^。\n]{0,18}時間|time[- ]limit|token[- ]limit", re.I)
RESOURCE_STOP_RE = re.compile(r"未達|停止|未起票|未検査|incomplete|stop", re.I)
# アンチパターンを禁じる文 (「各手順ごとに確認を挟まない」) と、その無駄を言う譲歩の文 (「毎回読み直しても
# 同じ判定が出るだけ」) は、正本に沿った文なので指摘しない。日本語は打ち消しが句の後ろ、英語は前に来る。
# 強調語 (HC-09) は打ち消しの文でも強調語なので除かない。
NEGATED_AFTER_RE = re.compile(r"[^。\n]{0,16}?(?:しない|しなくて|挟まない|求めない|使わない|行わない|"
                              r"置かない|設けない|避ける|ず[、。]|不要|禁止|やめる|ても[、,])")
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


def classify_severity(rule_id: str, line: str, *, spec_boundary: bool = False) -> str:
    """指摘の重さ (error / warn / keep) を決める。

    spec_boundary は呼出元が成果物の現物と spec の境界の文を照合した行だけに指定する。
    """
    if rule_id == "HC-10":
        return "keep" if spec_boundary else "warn"
    boundary = spec_boundary or BOUNDARY_RE.search(line) is not None
    # 強調語は境界の規則 (分類 4) にも説明の文にも出る。形だけでは削除と決められないので
    # gate では止めず、境界の文脈では規則を残して言い換えだけを勧める。
    if rule_id == "HC-09":
        return "keep" if boundary else "warn"
    # 推論の足場・委譲の義務・検証の儀式・冗長なレビュー段は正本の削除の分類。境界の文脈
    # (削除の前の確認など) では安全の層の可能性があるので、人か評価器の判断に回す。
    if boundary and rule_id in {"HC-01", "HC-02", "HC-04", "HC-06"}:
        return "keep"
    return "warn" if rule_id == "HC-04" else "error"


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


CONFIG_PROSE_RE = re.compile(
    r"""(?im)^[ \t]*(?:-\s*)?["']?(?:description|(?:developer_|system_|user_)?(?:instructions?|prompts?)"""
    r"""|system|message|content|template|body)["']?[ \t]*[:=][ \t]*"""
    r"""(?P<value>\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'[^'\n]*'|[^\n]+)"""
)
CODE_TOKEN_RE = re.compile(
    r"(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|"
    r"""(?P<string>"(?:\\[\s\S]|[^"\\\n])*"|'(?:\\[\s\S]|[^'\\\n])*'|\x60(?:\\[\s\S]|[^\x60\\])*\x60)"""
)
SHELL_TOKEN_RE = re.compile(
    r"""(?P<comment>(?<!\S)\#[^\n]*)|(?P<string>"(?:\\[\s\S]|[^"\\])*"|'[^']*')"""
)
HOOK_EVENT_RE = re.compile(r"\b(?:PreToolUse|PostToolUse|BeforeTool|AfterTool|pre_tool_use|post_tool_use)\b", re.I)
WILDCARD_MATCHER_RE = re.compile(r"""(?im)(?:^|[{\s,])["']?matcher["']?\s*[:=]\s*["'](?:\*|\.\*)["']""")
REVIEW_HANDLER_RE = re.compile(r"(?i)(?<![A-Za-z])review(?:er)?(?![A-Za-z])|レビュー|自己採点")
BUDGET_NAME = (
    r"(?!(?i:exit_))(?:"
    r"(?i:_*(?:[A-Za-z0-9]+_)*(?:max|limit|budget|cap)(?:_[A-Za-z0-9]+)*)"
    r"|(?:max|limit|budget|cap)[A-Z][A-Za-z0-9]*"
    r"|[A-Za-z][A-Za-z0-9]*(?:Max|Limit|Budget|Cap)(?:[A-Z][A-Za-z0-9]*)?)"
)
BUDGET_NAME_RE = re.compile(BUDGET_NAME)
BUDGET_RE = re.compile(
    r"""(?m)(?:^|[,{(\s])["']?(?P<key>""" + BUDGET_NAME +
    r""")["']?[ \t]*(?::=|[:=])[ \t]*(?P<value>[+-]?\d[\d_]*)(?=[ \t]*(?:$|[,;)}\]#]))"""
)
SAFETY_HANDLER_RE = re.compile(r"(?i)security|safety|secret|credential|policy[-_ ]guard|permission|安全|権限|秘密")
ORDERED_ITEM_RE = re.compile(r"^(?P<indent>[ \t]*)(?P<number>[0-9]{1,9})[.)][ \t]+\S")


def redact(text: str) -> str:
    return SECRET_VALUE.sub("[秘密情報を省略]", text)


def numbered_lines(text: str, start: int):
    return enumerate(text.splitlines(), start)


def python_prose(text: str):
    fstring_middle = getattr(tokenize, "FSTRING_MIDDLE", -1)
    try:
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type == tokenize.COMMENT:
                yield token.start[0], token.string.removeprefix("#")
            elif token.type == fstring_middle:
                yield from numbered_lines(token.string, token.start[0])
            elif token.type == tokenize.STRING and not SECRET_ASSIGN_RE.search(token.line[:token.start[1]]):
                prefix = re.match(r"""(?i)^[rubf]*(?:""" + '"""' + r"""|'''|"|')""", token.string)
                if prefix:
                    raw = token.string[prefix.end():]
                    quote = prefix[0][-1]
                    raw = raw[:-3] if prefix[0].endswith(quote * 3) else raw[:-1]
                    yield from numbered_lines(raw, token.start[0])
    except (tokenize.TokenError, SyntaxError):
        # 未完成のソースでも、構文を解釈できた所までを候補にする。
        return


def configuration_prose(text: str, suffix: str):
    if suffix == ".json":
        try:
            value = json.loads(text)
        except ValueError:
            return
        # 辞書の既知の指示・説明欄だけを照合する。接続先と環境値は対象外。
        prose_key = re.compile(
            r"(?:description|(?:developer_|system_|user_)?(?:instructions?|prompts?)|system|message|content|template|body)"
        )

        def values(item):
            if isinstance(item, dict):
                for key, child in item.items():
                    if SECRET_SECTION_RE.search(key) or SECRET_NAME.search(key) or key.lower() in {"mcpservers", "mcp_servers"}:
                        continue
                    if prose_key.fullmatch(key) and isinstance(child, str):
                        yield key, child
                    elif isinstance(child, (dict, list)):
                        yield from values(child)
            elif isinstance(item, list):
                for child in item:
                    yield from values(child)

        seen = set()
        for key, value in values(value):
            match_re = re.compile(r'"' + re.escape(key) + r'"\s*:\s*("(?:\\.|[^"\\])*")')
            for match in match_re.finditer(text):
                if match.start() in seen or json.loads(match[1]) != value:
                    continue
                seen.add(match.start())
                # JSON の改行エスケープは、物理ファイルでは一行にある。
                yield text.count("\n", 0, match.start(1)) + 1, value.replace("\n", " ")
                break
        return
    sections = iter(re.finditer(r"(?m)^[ \t]*\[\[?(?P<name>[^]\n]+)\]\]?", text)) if suffix == ".toml" else iter(())
    section = next(sections, None)
    sensitive = False
    for match in CONFIG_PROSE_RE.finditer(text):
        while section is not None and section.start() < match.start():
            sensitive = SECRET_SECTION_RE.search(section["name"]) is not None
            section = next(sections, None)
        if sensitive:
            continue
        value = match["value"]
        if value.strip() in {">", "|", ">-", "|-", ">+", "|+"}:
            indent = len(match[0]) - len(match[0].lstrip(" "))
            for line, body in numbered_lines(text[match.end() + 1:], text.count("\n", 0, match.end()) + 2):
                if body.strip() and len(body) - len(body.lstrip(" ")) <= indent:
                    break
                if body.strip():
                    yield line, body
        else:
            yield from numbered_lines(value, text.count("\n", 0, match.start("value")) + 1)


def source_prose(text: str, suffix: str):
    if suffix == ".py":
        yield from python_prose(text)
    elif suffix in CODE_SUFFIXES:
        token_re = SHELL_TOKEN_RE if suffix == ".sh" else CODE_TOKEN_RE
        for match in token_re.finditer(text):
            start_of_line = text.rfind("\n", 0, match.start()) + 1
            if match["string"] and SECRET_ASSIGN_RE.search(text[start_of_line:match.start()]):
                continue
            yield from numbered_lines(match[0][1:-1] if match["string"] else match[0],
                                      text.count("\n", 0, match.start()) + 1)
    elif suffix in CONFIG_SUFFIXES:
        yield from configuration_prose(text, suffix)
    else:
        yield from prose_lines(text)


def budget_signals(text: str, suffix: str):
    if suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return
        nodes = list(ast.walk(tree))
        references = {node.id for node in nodes if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
        bound_refs = set()
        argument_refs = set()
        for node in nodes:
            expressions = ()
            if isinstance(node, ast.Compare):
                expressions = (node.left, *node.comparators)
            elif isinstance(node, ast.Call):
                # 比較、min/range への入力、上限名を持つ引数を執行箇所の候補にする。
                if isinstance(node.func, ast.Name) and node.func.id in {"min", "range"}:
                    expressions = node.args
                expressions = (*expressions, *(item.value for item in node.keywords
                                                 if item.arg and BUDGET_NAME_RE.fullmatch(item.arg)))
                argument_refs.update(arg.id for arg in node.args if isinstance(arg, ast.Name))
                argument_refs.update(item.value.id for item in node.keywords if isinstance(item.value, ast.Name))
            for expr in expressions:
                bound_refs.update(child.id for child in ast.walk(expr)
                                  if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load))
        for node in nodes:
            pairs = ()
            usage = "確認できない"
            if isinstance(node, ast.Assign):
                pairs = ((target.id, node.value) for target in node.targets if isinstance(target, ast.Name))
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                pairs = ((node.target.id, node.value),)
            elif isinstance(node, ast.Call):
                pairs = ((item.arg or "", item.value) for item in node.keywords)
                usage = "上限名の引数に指定"
            elif isinstance(node, ast.Dict):
                pairs = ((key.value, value) for key, value in zip(node.keys, node.values)
                         if isinstance(key, ast.Constant) and isinstance(key.value, str))
            for key, value in pairs:
                if not BUDGET_NAME_RE.fullmatch(key):
                    continue
                try:
                    number = ast.literal_eval(value)
                except (ValueError, SyntaxError):
                    continue
                if type(number) is not int:
                    continue
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    if key in bound_refs:
                        usage = "同じファイルに執行候補"
                    elif key in argument_refs:
                        usage = "同じファイルで引数に渡す。執行は呼出先で確認"
                    elif key in references:
                        usage = "同じファイルに参照あり、執行箇所なし"
                    else:
                        usage = "同じファイルに定義のみ"
                yield value.lineno, key, str(number), usage
    elif suffix in CONFIG_SUFFIXES | CODE_SUFFIXES:
        structural = text
        if suffix in CODE_SUFFIXES:
            def mask_literal(match):
                # 文字列はオブジェクトのキーのときだけ構造の照合に使う。
                if match["string"] and re.match(r"\s*:", text[match.end():match.end() + 12]):
                    return match[0]
                return re.sub(r"[^\n]", " ", match[0])

            structural = (SHELL_TOKEN_RE if suffix == ".sh" else CODE_TOKEN_RE).sub(mask_literal, text)
        for match in BUDGET_RE.finditer(structural):
            line = structural.count("\n", 0, match.start("key")) + 1
            prefix = structural[structural.rfind("\n", 0, match.start("key")) + 1:match.start("key")]
            if not prefix.lstrip().startswith(("#", "//")):
                yield line, match["key"], match["value"], "確認できない"


def check_structural_signals(text: str, suffix: str, rel: str) -> list[Finding]:
    findings = []
    budgets = () if rel.endswith(".schema.json") else budget_signals(text, suffix)
    for line, key, value, usage in sorted(set(budgets)):
        findings.append(Finding(
            "HC-11", f"固定予算の候補（{usage}）", "warn", rel, line, f"{key} = {value}",
            "呼出先や別ファイルも照合して計画枠と暴走止めを見分け、打ち切り、完了率、時間、費用を測る",
        ))
    if suffix in CONFIG_SUFFIXES and HOOK_EVENT_RE.search(text):
        for matcher in WILDCARD_MATCHER_RE.finditer(text):
            # 同じ matcher の直後にある処理だけを根拠に、品質レビューと安全制御を判別する。
            end = WILDCARD_MATCHER_RE.search(text, matcher.end())
            handler = text[matcher.end():min(end.start() if end else len(text), matcher.end() + 280)]
            severity = "keep" if SAFETY_HANDLER_RE.search(handler) else (
                "error" if REVIEW_HANDLER_RE.search(handler) else "warn"
            )
            findings.append(Finding(
                "HC-02", "全ツールに一致するフック", severity, rel,
                text.count("\n", 0, matcher.start()) + 1, matcher[0].strip().lstrip(",{ ").strip(),
                "フックが検査する性質を確かめ、品質レビューなら完了検査へ、安全制御なら適用条件と理由を残す",
            ))
    return findings


def lint_prose(rows, rel: str, *, spec_boundary_lines: frozenset[int] = frozenset()) -> list[Finding]:
    findings: list[Finding] = []
    suffix = Path(rel).suffix.lower()
    for lineno, body in rows:
        body = redact(body)
        if not body.strip() or suffix in CODE_SUFFIXES and re.fullmatch(
            r"(?i)(?:IMPORTANT|CRITICAL|MUST(?: NOT)?|NEVER|ALWAYS|必ず|厳守)", body.strip()
        ):
            continue
        for rule in RULES:
            for match in rule.pattern.finditer(body):
                if rule.rule_id != "HC-09" and (
                    NEGATED_AFTER_RE.match(body, match.end())
                    or NEGATED_BEFORE_RE.search(body[: match.start()])
                ):
                    continue
                severity = classify_severity(rule.rule_id, body, spec_boundary=lineno in spec_boundary_lines)
                excerpt = body.strip()
                if len(excerpt) > 160:
                    lo = max(0, match.start() - 60)
                    excerpt = "…" + body[lo: lo + 150].strip() + "…"
                findings.append(Finding(rule.rule_id, rule.name, severity, rel, lineno, excerpt, rule.fix))
                break
    return findings


def ordered_list_findings(rows: list[tuple[int, str]], rel: str):
    """同じ字下げで続く番号付きリストを候補として返す。"""
    start = count = last_line = 0
    indent = ""
    for lineno, body in rows:
        item = ORDERED_ITEM_RE.match(body)
        if lineno != last_line + 1:
            count = 0
        last_line = lineno
        if not item:
            if body.strip() and not body.startswith(indent + "  "):
                count = 0
            continue
        if not count or item["indent"] != indent:
            start, count, indent = lineno, 0, item["indent"]
        count += 1
        if count == 8:
            yield Finding("HC-04", "長い番号付き手順", "warn", rel, start, "番号付き手順が 8 項目以上続く",
                          "順序や網羅が結果を変える手順か、前後の条件と実装を照合する")


def lint_text(text: str, rel: str, *, spec_boundary_lines: frozenset[int] = frozenset()) -> list[Finding]:
    suffix = Path(rel).suffix.lower()
    rows = list(source_prose(text, suffix))
    findings = lint_prose(rows, rel, spec_boundary_lines=spec_boundary_lines)
    if suffix in TEXT_SUFFIXES:
        findings.extend(ordered_list_findings(rows, rel))
    findings.extend(check_resource_signal(text, rel))
    findings.extend(check_structural_signals(text, suffix, rel))
    return findings


def check_resource_signal(text: str, rel: str) -> list[Finding]:
    """HC-08 はループ節に資源の条件またはその参照があるかを調べる。

    予算の大きさは文面から判定できないので、節の有無だけを keep で知らせる (gate では止めない)。
    """
    loop = GOAL_SEEK_LOOP_RE.search(text) if Path(rel).name == "SKILL.md" else None
    if loop is None:
        return []
    end = LOOP_HEADING_END_RE.search(text, loop.end())
    section = text[loop.end():end.start() if end else len(text)]
    if RESOURCE_SIGNAL_RE.search(section) or all(
        pattern.search(section) for pattern in (RESOURCE_CLOCK_RE, RESOURCE_LIMIT_RE, RESOURCE_STOP_RE)
    ):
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
            "上限・急ぎ方・止まり方・日付を示す。共通の扱いは正本の「実行時の資源」を参照する",
        )
    ]


def excluded_subtrees(root: Path, output: Path | None = None) -> tuple[Path, ...]:
    """対象内に同梱したキットと出力先を走査から外す。明示されたキット自身の検査は可能。"""
    root = root.resolve()
    candidates = (_PLUGIN_ROOT, output.resolve()) if output else (_PLUGIN_ROOT,)
    return tuple(dict.fromkeys(path for path in candidates if path != root and path.is_relative_to(root)))


def walk_files(root: Path, *, excluded: tuple[Path, ...] = (), skip_dirs: frozenset[str] = EXCLUDE_DIRS):
    for folder, dirs, files in os.walk(root, followlinks=False):
        parent = Path(folder)
        dirs[:] = sorted(name for name in dirs if name not in skip_dirs and not SECRET_NAME.search(name)
                         and not (parent / name).is_symlink() and parent / name not in excluded)
        for name in sorted(files):
            if SECRET_NAME.search(name):
                continue
            path = parent / name
            if not path.is_symlink() and path.is_file():
                yield path


def iter_targets(paths: list[Path], excluded: tuple[Path, ...] = ()) -> list[Path]:
    out: list[Path] = []
    for path in paths:
        if path.is_symlink():
            continue
        path = path.resolve()
        if any(path.is_relative_to(tree) for tree in excluded):
            continue
        targets = (path,) if path.is_file() else walk_files(path, excluded=excluded, skip_dirs=EXCLUDE_DIR_PARTS)
        for candidate in targets:
            if candidate.name.lower() in PATH_ONLY_NAMES or SECRET_NAME.search(candidate.name):
                continue
            if EXCLUDE_NAME_RE.match(candidate.name) or candidate.name == "harness-calibration-canon.md":
                continue
            suffix = candidate.suffix.lower()
            if suffix not in TEXT_SUFFIXES | CONFIG_SUFFIXES | CODE_SUFFIXES:
                continue
            if candidate.stat().st_size <= TEXT_MAX_BYTES:
                out.append(candidate)
    return list(dict.fromkeys(out))


def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def scan(paths: list[Path], root: Path, output: Path | None = None) -> tuple[int, list[Finding]]:
    targets = iter_targets(paths, excluded_subtrees(root, output))
    findings: list[Finding] = []
    for path in targets:
        findings.extend(lint_text(path.read_text(encoding="utf-8", errors="replace"), _rel(path, root)))
    return len(targets), findings


def render_text(scanned: int, findings: list[Finding]) -> str:
    lines = [f"{f.path}:{f.line}: [{f.severity}] {f.rule_id} {f.name}: {f.excerpt}" for f in findings]
    counts = {s: sum(1 for f in findings if f.severity == s) for s in ("error", "warn", "keep")}
    lines.append(
        f"scanned={scanned} error={counts['error']} warn={counts['warn']} keep={counts['keep']} (正本: {CANON})"
    )
    return "\n".join(lines)


def run(paths: list[Path], root: Path, as_json: bool, fail_on: str, output: Path | None = None) -> int:
    missing = [p for p in paths if not p.exists()]
    if missing:
        print(f"対象が見つからない: {', '.join(map(str, missing))}", file=sys.stderr)
        return 2
    scanned, findings = scan(paths, root, output)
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
    ("思考法カタログ", "## 30 思考法カタログ（配分均衡化）", "HC-03"),
    ("思考リセット", "### Phase 1: 思考リセット（必須経由、スキップ不可）", "HC-03"),
    ("独立した順序規則", "### Phase 2 はスキップ不可", "HC-04"),
    ("英語の固定順", "Follow these 12 steps in exactly this order for every ticket:", "HC-04"),
    ("長い番号付き手順", "\n".join(f"{i}. Handle the ticket." for i in range(1, 9)), "HC-04"),
    ("段ごとの評価", "段ごとに自己採点する。", "HC-02"),
    ("固定数での委譲", "3 SubAgent ファンアウトで担当を割り当てる。", "HC-06"),
    ("一律の承認要求", "すべての操作の前に利用者の承認を求める。", "HC-10"),
    ("英語の複数回確認", "Re-verify your work three times.", "HC-01"),
    ("英語の全件レビュー", "After every single tool call, ask the reviewer to review.", "HC-02"),
    ("英語の固定役割", "Use triage -> resolver -> qa-reviewer.", "HC-06"),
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
    order = "For irreversible writes, follow these 3 steps in this order: request approval, then write."
    severity = [f.severity for f in lint_text(order, "fixture.md") if f.rule_id == "HC-04"]
    if severity != ["keep"]:
        failures.append(f"境界の順序規則は keep のはずが {severity}")
    plain = "出力は必ず JSON にする。\n"
    sev = {f.severity for f in lint_text(plain, "fixture.md")}
    if "keep" in sev or not sev:
        failures.append(f"境界でない強調語は error か warn のはずが {sorted(sev)}")
    skill = "---\nname: run-x\ndescription: x とき、y ときに使う。\n---\n## ゴールシーク実行\n### ゴールシークループ\n"
    if {f.rule_id for f in lint_text(skill, "skills/run-x/SKILL.md")} != {"HC-08"}:
        failures.append("資源の条件が無いループ節で HC-08 が出ない")
    approvals = "取り消せない操作では、すべての操作の前に承認を求める。"
    for proven, severity in ((frozenset(), "warn"), (frozenset({1}), "keep")):
        results = {f.rule_id: f.severity for f in lint_text(approvals, "sample.md", spec_boundary_lines=proven)}
        if results.get("HC-10") != severity:
            failures.append(f"spec 境界との照合による HC-10 の重さが {severity} にならない")
    for boundary in ("書き手と別の文脈の完了検査", "暴走止めの硬い上限"):
        results = {f.rule_id: f.severity for f in lint_text(f"{boundary}では必ず確認する。", "sample.md")}
        if results.get("HC-09") != "keep":
            failures.append(f"{boundary}が境界として認識されない")
    usage = 'usage = {"cache_read_input_tokens": 0}\n'
    if any(f.rule_id == "HC-11" for f in lint_text(usage, "sample.py")):
        failures.append("トークン使用量の初期値を上限として数えた")
    if any(f.rule_id == "HC-11" for f in lint_text("EXIT_HARD_CAP = 3\n", "sample.py")):
        failures.append("終了コードの名前を上限として数えた")
    if failures:
        print("self-test FAIL:\n  " + "\n  ".join(failures), file=sys.stderr)
        return 1
    print(f"self-test OK ({len(SELF_TEST_CASES) + 11} cases)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    scopes = " ".join(f"{name}/" for name in DEFAULT_SCOPES)
    parser.add_argument("paths", nargs="*", type=Path,
                        help=f"走査するファイルかディレクトリ。省略時は plugin の {scopes}")
    parser.add_argument("--plugin-root", type=Path, default=_PLUGIN_ROOT, help="省略時の走査の基点と、表示する相対パスの基点")
    parser.add_argument("--json", action="store_true", help="JSON で出力する")
    parser.add_argument("--fail-on", choices=("error", "warn"), default="error", help="この重さ以上の指摘で exit 1")
    parser.add_argument("--exclude-output", type=Path, help="対象内で走査から除く出力ディレクトリ")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return _self_test()
    root = args.plugin_root
    paths = args.paths or [root / scope for scope in DEFAULT_SCOPES if (root / scope).exists()]
    if args.paths and args.plugin_root == _PLUGIN_ROOT:
        # 明示された対象ディレクトリを基点にすると、そこに置いたキットも除外できる。
        root = Path(os.path.commonpath([p.absolute() if p.is_dir() else p.absolute().parent for p in paths]))
    return run([p.absolute() for p in paths], root, args.json, args.fail_on, args.exclude_output)


if __name__ == "__main__":
    sys.exit(main())
