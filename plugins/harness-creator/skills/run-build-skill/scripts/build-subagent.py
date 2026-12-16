#!/usr/bin/env python3
# /// script
# name: build-subagent
# purpose: Emit a Claude Code subagent markdown (7-layer body, advisor/writer role) derived from a SKILL.md
# inputs:
#   - argv: --skill-name NAME --skill-md PATH [--output-dir DIR] [--language auto|ja|en] [--role auto|advisor|writer] [--model M] [--context-isolation fork|inherit] [--worktree] [--tools-inherit]
# outputs:
#   - file: <output-dir>/<skill-name>-subagent.md
#   - stdout: generated path
#   - stderr: 入力エラーの説明
#   - exit: 0=生成した / 2=入力エラー（SKILL.md が無い・読めない、--skill-name が不正、advisor に書き込みの道具か --tools-inherit、--output-dir に書けない）
# contexts: [C]
# network: false
# write-scope: output-dir
# dependencies: []
# ///
"""Generate a subagent definition (.claude/agents/<name>-subagent.md) from a
SKILL.md. Stdlib only. Simple YAML 1-level parser tuned for SKILL frontmatter.

Usage:
  build-subagent.py --skill-name run-build-skill \\
      --skill-md /path/to/SKILL.md \\
      [--output-dir .claude/agents/] [--language auto|ja|en] [--role auto|advisor|writer]
      [--context-isolation fork|inherit] [--worktree] [--tools-inherit]

Output format (Claude Code subagent spec + CapabilityManifest kindAgent):
  ---
  name: <skill-name>-subagent
  description: <from SKILL.md description>
  kind: agent
  version: <from SKILL.md version; 無ければ省く (lint が欠落を報告する)>
  owner: <from SKILL.md owner; 無ければ省く (lint が欠落を報告する)>
  tools: <comma-joined from allowed-tools; 無ければ Read>   # --tools-inherit のときだけ `tools-inherit: true`
  model: inherit  # 深さは指定された effort を使う
  context_isolation: <--context-isolation; 省略時は assign-* なら fork、それ以外は inherit>
  isolation: worktree   # --worktree のときだけ (Claude Code 公式の値。一時的な git worktree で動かす)
  ---
  # <skill-name>-subagent
  ## Layer 1〜7 (7 層の骨格。Layer 5 にゴール定義・完了チェックリスト・達成ゴール)
  ## Prompt Templates / Self-Evaluation (ja は プロンプトの型 / 自己採点)

--language auto は SKILL.md の正規見出しから ja/en を継ぐ。--role auto は書き込みの道具
(WRITE_TOOLS) を持てば writer、持たなければ advisor。advisor に書き込みの道具があれば exit 2。
--tools-inherit は tools を省いて全ツール (書き込みの道具を含む) を継承する opt-in で、
allowed-tools より優先する。書き込みの道具を持つ扱いなので advisor とは組み合わせられない (exit 2)。
exit codes: 0 = 生成した / 2 = 入力エラー。
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

# ファイルを書き換えられる道具。advisor (読み取り専用) はこれらを宣言できない。
# Bash は検証 script の実行に使う advisor が多いので含めない (権限は allowed-tools の引数で絞る)。
WRITE_TOOLS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})
SKILL_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def _unquote_scalar(val: str) -> str:
    """YAML の引用符を 1 組だけ外し、エスケープを戻す。"""
    if len(val) >= 2 and val[0] == val[-1] == '"':
        try:
            decoded = json.loads(val)
        except ValueError:
            return val[1:-1]
        return decoded if isinstance(decoded, str) else val[1:-1]
    if len(val) >= 2 and val[0] == val[-1] == "'":
        return val[1:-1].replace("''", "'")
    return val


def _strip_inline_comment(val: str) -> str:
    """引用符で始まらない値から YAML の行内コメント (空白の後の #) を除く。

    `version: 0.3.0 # 注記` を `0.3.0` として読む (注記ごと version に写さない)。
    """
    if val[:1] in ('"', "'"):
        return val
    return re.sub(r"(?:^|\s+)#.*$", "", val).strip()


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    fm_raw, body = parts[1], parts[2]
    fm: dict = {}
    cur_list_key: str | None = None
    for line in fm_raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith("  - ") and cur_list_key:
            fm[cur_list_key].append(_unquote_scalar(line[4:].strip()))
            continue
        m = re.match(r"^([a-zA-Z_-]+):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), _strip_inline_comment(m.group(2).strip())
        if val == "":
            fm[key] = []
            cur_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            fm[key] = [_unquote_scalar(v.strip()) for v in inner.split(",") if v.strip()] if inner else []
            cur_list_key = None
        else:
            fm[key] = _unquote_scalar(val.strip())
            cur_list_key = None
    return fm, body


def extract_section(body: str, heading: str) -> str:
    pat = re.compile(rf"^{re.escape(heading)}\s*$", re.MULTILINE)
    m = pat.search(body)
    if not m:
        return ""
    start = m.end()
    nxt = re.search(r"^##\s", body[start:], re.MULTILINE)
    end = start + nxt.start() if nxt else len(body)
    return body[start:end].strip()


def _split_tool_scalar(value: str) -> list[str]:
    """allowed-tools の文字列を、括弧の外のカンマと空白で区切る (「Read Grep」も「Read, Grep」も可)。"""
    items: list[str] = []
    buf = ""
    depth = 0
    for ch in value:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
        if depth == 0 and (ch == "," or ch.isspace()):
            if buf.strip():
                items.append(buf.strip())
            buf = ""
            continue
        buf += ch
    if buf.strip():
        items.append(buf.strip())
    return items


def map_tools(allowed: list[str] | str) -> str:
    if isinstance(allowed, str):
        items = _split_tool_scalar(allowed)
    else:
        items = list(allowed or [])
    # strip parenthesized arg patterns: "Bash(python3 *)" -> "Bash"
    # 文字列の中の '"Write"' も引用符を外してから比べる (advisor の書き込み道具の検出を抜けさせない)。
    cleaned = []
    seen = set()
    for t in items:
        base = re.split(r"[\s(]", _unquote_scalar(t.strip()), maxsplit=1)[0].strip()
        if base and base not in seen:
            cleaned.append(base)
            seen.add(base)
    return ", ".join(cleaned)


def resolve_language(body: str, requested: str = "auto") -> str:
    if requested != "auto":
        return requested
    for language, heading in (("ja", "## 選んだ深さでの改善の実行"), ("en", "## Post-choice selected improvement execution")):
        if re.search(rf"^{re.escape(heading)}[ \t]*$", body, re.M):
            return language
    return "ja" if re.search(r"^## 目的と出力契約[ \t]*$", body, re.M) else "en"


def render_agent_body(name: str, purpose: str, source_operations: str, language: str, role: str) -> str:
    if language == "ja":
        goal, why, completion, boundary = ("ゴール", "理由", "完了条件", "境界")
        context = "親から受け取る入力と成果物の契約に従い、必要な証拠を特定できる形で返す。"
        role_rule = ("読み取り専用。値やファイルを変更せず、根拠付きの助言を親へ返す。"
                     if role == "advisor" else
                     "書き込み先は親が指定した許可範囲に限る。並行する作業との競合を防ぐため。")
        safety = "秘密情報や個人情報を出力に写さない。確かめられない事項は未確認として親へ返す。"
        check = "完成物の未達は、該当する条件と観測結果を親へ返す。再試行の上限は親の明示した値を使う。"
    else:
        goal, why, completion, boundary = ("Goal", "Why", "Completion criteria", "Boundaries")
        context = "Return the requested result with traceable evidence so the parent can use it."
        role_rule = ("Read only: return evidence and advice to the parent without changing files or user values."
                     if role == "advisor" else
                     "Write only within the parent-authorized scope to avoid collisions with other work.")
        safety = "Keep secrets and personal data out of output. Label facts you could not verify."
        check = "Report unmet criteria and observations to the parent. Use the retry limit supplied by the parent."
    return (
        f"# {name}\n\n## {goal}\n\n{purpose}\n\n## {why}\n\n{context}\n\n"
        f"## {boundary}\n\n{role_rule}\n{safety}\n\n{source_operations}\n\n"
        f"## {completion}\n\n{check}\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-name", required=True)
    ap.add_argument("--skill-md", required=True)
    ap.add_argument("--output-dir", default=".claude/agents/")
    ap.add_argument("--language", choices=("auto", "ja", "en"), default="auto")
    ap.add_argument("--role", choices=("auto", "advisor", "writer"), default="auto")
    ap.add_argument("--model", default="inherit")
    # 省略時は schema の規約どおり assign-* (評価器) を fork、それ以外を inherit にする。
    # Claude Code 公式の isolation は worktree の意味なので、context 分離は context_isolation に書く。
    separation = ap.add_mutually_exclusive_group()
    separation.add_argument("--context-isolation", choices=("fork", "inherit"))
    # 旧引数。fork|inherit は --context-isolation、worktree は --worktree として扱う
    separation.add_argument("--isolation", choices=("fork", "worktree", "inherit"), help=argparse.SUPPRESS)
    ap.add_argument("--worktree", action="store_true",
                    help="Claude Code 公式の isolation: worktree を出す (一時的な git worktree で動かす)")
    # 既定は最小権限 (allowed-tools 由来、無ければ Read)。全ツール継承は明示したときだけ
    ap.add_argument("--tools-inherit", action="store_true")
    args = ap.parse_args()

    if not SKILL_NAME_RE.fullmatch(args.skill_name):
        # パス区切りや .. を含む名前は --output-dir の外へ書けてしまう
        print(f"invalid --skill-name (英数字・-・_ だけ): {args.skill_name!r}", file=sys.stderr)
        return 2
    skill_md = Path(args.skill_md)
    if not skill_md.is_file():
        print(f"SKILL.md not found: {skill_md}", file=sys.stderr)
        return 2
    try:
        text = skill_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"SKILL.md を読めない: {skill_md}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    fm, body = parse_frontmatter(text)

    desc = fm.get("description", "") or f"Subagent derived from {args.skill_name}"
    tools = map_tools(fm.get("allowed-tools", []))
    # goal-seek format を優先抽出し、legacy "## Steps" にフォールバックする
    steps = extract_section(body, "## ゴールシーク実行") or extract_section(body, "## Steps")
    purpose = extract_section(body, "## 目的と出力契約") or extract_section(body, "## Purpose & Output Contract")
    language = resolve_language(body, args.language)
    # tools-inherit は書き込みの道具を含む全ツールを継承するので、書き込みの道具を持つ扱いにする
    write_tools = sorted(WRITE_TOOLS) if args.tools_inherit else sorted(WRITE_TOOLS & set(tools.split(", ")))
    role = args.role if args.role != "auto" else ("writer" if write_tools else "advisor")
    if role == "advisor" and args.tools_inherit:
        print("advisor role cannot use --tools-inherit (inherits all tools including write tools)", file=sys.stderr)
        return 2
    if role == "advisor" and write_tools:
        print(f"advisor role cannot declare write tools: {', '.join(write_tools)}", file=sys.stderr)
        return 2
    legacy = args.isolation if args.isolation in ("fork", "inherit") else None
    context_isolation = (args.context_isolation or legacy
                         or ("fork" if args.skill_name.startswith("assign-") else "inherit"))
    worktree = args.worktree or args.isolation == "worktree"

    out_dir = Path(args.output_dir)
    out_path = out_dir / f"{args.skill_name}-subagent.md"

    fm_lines = [
        "---",
        f"name: {args.skill_name}-subagent",
        f"description: {json.dumps(desc, ensure_ascii=False)}",
        "kind: agent",
        "prompt_format: completion-contract",
    ]
    # version と owner は推測で埋めない。SKILL.md に無ければ省き、lint に欠落を報告させる
    for key in ("version", "owner"):
        value = fm.get(key)
        if isinstance(value, str) and value.strip():
            fm_lines.append(f"{key}: {json.dumps(value.strip(), ensure_ascii=False)}")
    fm_lines.append("tools-inherit: true" if args.tools_inherit else f"tools: {tools or 'Read'}")
    fm_lines.append(f"model: {args.model}")
    effort = fm.get("effort")
    if effort in ("low", "medium", "high", "xhigh", "max"):
        fm_lines.append(f"effort: {effort}")
    fm_lines.append(f"context_isolation: {context_isolation}")
    if worktree:
        fm_lines.append("isolation: worktree")
    fm_lines.append("---")

    # Preserve operational constraints in infrastructure, never as a fixed thinking process.
    operations = "\n".join(f"- {line[4:].strip()}" if line.startswith("### ") else line for line in steps.splitlines())
    md = "\n".join(fm_lines) + "\n\n" + render_agent_body(args.skill_name + "-subagent", purpose or desc, operations, language, role)

    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
    except OSError as exc:
        print(f"出力を書けない: {out_path}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
