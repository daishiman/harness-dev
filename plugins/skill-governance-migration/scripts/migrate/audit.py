#!/usr/bin/env python3
# /// script
# name: migrate-audit
# purpose: Classify Markdown sections into migration categories for run-migrate-audit.
# inputs:
#   - argv: --input PATH [--input PATH ...] --output PATH [--origin ORIGIN]
# outputs:
#   - file: --output の監査 JSON
#   - stdout: 状態と集計の JSON
#   - stderr: validation errors
# contexts: [A, B]
# network: false
# write-scope: --output で指定されたファイルとその親ディレクトリ
# dependencies: []
# requires-python: ">=3.9"
# ///
"""run-migrate-audit の機械分類エントリ。

doc/20-migration-path.md Step 1 の 8 区分にMarkdown見出しを分類し
JSON で出力する。LLM を呼ばず stdlib のみで動く決定論的 first-pass。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# 区分判定キーワード（classification-rules.md 準拠）
RULES = [
    ("hook",     [r"禁則", r"禁止", r"block", r"pre-?commit", r"決定論"]),
    ("wrap",     [r"ラッパ", r"wrapper", r"実行前検査", r"git\s+commit"]),
    ("assign",   [r"評価", r"採点", r"rubric", r"fork.*起動"]),
    ("delegate", [r"委譲", r"Codex", r"Gemini", r"外部\s*LLM"]),
    ("run",      [r"ワークフロー", r"Step\s*\d", r"フェーズ", r"手順"]),
    ("ref",      [r"リファレンス", r"仕様", r"用語", r"規約", r"glossary"]),
    ("docs",     [r"議事録", r"経緯", r"記録", r"changelog"]),
    ("always-on",[r"常に", r"必ず", r"全タスク", r"short rules"]),
]


ORIGINS = ("article", "internal-doc", "external-spec", "unknown")


def detect_origin(input_path: Path, declared_origin: str | None = None) -> str:
    """確認済みの由来を優先し、パスからは外部公式仕様と推定しない。"""
    if declared_origin is not None:
        return declared_origin
    s = str(input_path)
    if "Agent Skill" in s or "skill大全" in s.lower():
        return "article"
    if "ClaudeCodeスキルの設計書" in s or "/doc/" in s.replace("\\", "/"):
        return "internal-doc"
    return "unknown"


def classify_section(heading: str, body: str) -> tuple[str, str]:
    text = f"{heading}\n{body}"
    for kind, patterns in RULES:
        for pat in patterns:
            if re.search(pat, text, re.IGNORECASE):
                return kind, f"matched: {pat}"
    return "always-on", "default fallback (no pattern matched)"


def split_sections(md_text: str) -> list[tuple[str, str]]:
    """## or # 見出し単位で分割する。返却: [(heading, body), ...]"""
    lines = md_text.splitlines()
    sections: list[tuple[str, str]] = []
    cur_h: str | None = None
    cur_body: list[str] = []
    for line in lines:
        m = re.match(r"^#{1,3}\s+(.+?)\s*$", line)
        if m:
            if cur_h is not None:
                sections.append((cur_h, "\n".join(cur_body)))
            cur_h = m.group(1)
            cur_body = []
        else:
            if cur_h is not None:
                cur_body.append(line)
    if cur_h is not None:
        sections.append((cur_h, "\n".join(cur_body)))
    return sections


def suggest_skill_name(kind: str, heading: str, position: int, used_names: set[str]) -> str | None:
    if kind in {"always-on", "docs", "hook"}:
        return None
    heading_without_variables = re.sub(r"\{\{[^}]*\}\}", " ", heading)
    slug = re.sub(r"[^a-z0-9]+", "-", heading_without_variables.lower()).strip("-")[:30].rstrip("-")
    name = f"{kind}-{slug}"
    # 仮名の接頭辞を予約し、通常名と節番号から作る仮名が衝突しないようにする。
    if not slug or name in used_names or "-migration-draft-" in name:
        name = f"{kind}-migration-draft-{position}"
    used_names.add(name)
    return name


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, action="append", help="入力ファイルのパス（繰り返し指定可）")
    ap.add_argument("--output", required=True, help="path to write audit JSON")
    ap.add_argument("--origin", choices=ORIGINS, help="出典を確認済みの場合に由来を明示する")
    args = ap.parse_args()

    sources = [Path(path) for path in args.input]
    errors = [f"not found: {src}" for src in sources if not src.is_file()]
    seen = set()
    for src in sources:
        if not src.is_file():
            continue
        resolved = src.resolve()
        if resolved in seen:
            errors.append(f"入力ファイルが重複している: {src} ({resolved})")
        seen.add(resolved)
    if errors:
        print(json.dumps({"status": "failure", "errors": errors}))
        return 1

    multiple = len(sources) > 1
    classified = []
    used_names: set[str] = set()
    summary = {"ref_candidates": 0, "run_candidates": 0, "hook_candidates": 0,
               "kept_in_claude_md": 0, "total_sections": 0}
    counts = {"ref": "ref_candidates", "run": "run_candidates", "hook": "hook_candidates",
              "always-on": "kept_in_claude_md"}
    for src in sources:
        provenance = {"input_file": str(src), "origin": detect_origin(src, args.origin)}
        for heading, body in split_sections(src.read_text(encoding="utf-8")):
            summary["total_sections"] += 1
            kind, rationale = classify_section(heading, body)
            skill_name = suggest_skill_name(kind, heading, summary["total_sections"], used_names)
            if kind == "hook":
                rationale = f"決定論の禁則。昇格先はレビューで決める。{rationale}"
            section = {
                "heading": heading,
                "classification": kind,
                "rationale": rationale,
                "suggested_skill_name": skill_name,
            }
            if multiple:
                section.update(provenance)
            classified.append(section)
            if kind in counts:
                summary[counts[kind]] += 1

    if multiple:
        provenance = {"input_files": [str(src) for src in sources]}

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        **provenance,
        "sections": classified,
        "summary": summary,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "ok", "output": str(out), "summary": summary}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
