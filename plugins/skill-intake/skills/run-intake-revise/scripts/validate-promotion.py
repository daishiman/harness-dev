#!/usr/bin/env python3
# /// script
# name: validate-promotion
# purpose: Gate R の前に、改訂候補で「公開成功後の昇格」(render → intake.md へ写す → build-intake-json.py --revision → record-finalize-gates.py) を出力先の写しの上で通し、公開してから昇格が落ちる (exit 63) 候補を先に止める。
# inputs:
#   - argv: <output_dir> (output/<hint>/。正本 4 ファイルと、昇格の検査が読む成果物を置く場所)
#   - argv: --context <候補 JSON> (context-revision-<rev>.json)
#   - argv: --markdown <候補 Markdown> (intake-revision-<rev>.md。Gate R で SHA-256 を示すもの)
# outputs:
#   - stdout: 段ごとの結果と、再生成した intake-final.md の SHA-256
#   - stderr: 落ちた段の出力
#   - exit: 0=昇格がすべて通り、intake-final.md が候補 Markdown と同じ bytes / 1=どこかの段が落ちたか bytes が違う / 2=usage・入力が無い
# contexts: [C, E]
# network: false
# write-scope: 一時ディレクトリのみ (終わったら消す。<output_dir> は書き換えない)
# dependencies: []
# requires-python: ">=3.10"
# ///
"""改訂候補で昇格を先に通してみる (リハーサル)。

run-intake-revise の昇格 (SKILL.md「公開成功後の昇格」) は Notion を更新した後に走るため、
そこで落ちると Notion だけが新しく、正本は backup-<rev>/ から戻した古いままになる (exit 63)。
候補の中身が原因の落ち方は、公開の前に同じ手順を写しの上で通せば分かる。

手順 (昇格と同じ順。入れ替えない):
  1. <output_dir> を一時ディレクトリへ写し (backup-* は写さない)、候補 JSON を context.json にする
  2. render-intake-final.py (前回の intake.json との notion_target の照合を含む)
  3. intake-final.md を intake.md へ写す
  4. build-intake-json.py --revision
  5. record-finalize-gates.py
  6. 再生成した intake-final.md の SHA-256 が候補 Markdown と同じか

<output_dir> の正本は書き換えない。一時ディレクトリは成否によらず消す。
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
PLUGIN_ROOT = SCRIPT_PATH.parents[3]
STAGES = (
    ("render", PLUGIN_ROOT / "scripts" / "render-intake-final.py", ()),
    ("build", PLUGIN_ROOT / "scripts" / "build-intake-json.py", ("--revision",)),
    ("gates", PLUGIN_ROOT / "skills" / "run-intake-finalize" / "scripts" / "record-finalize-gates.py", ()),
)
CANONICAL = ("context.json", "intake-final.md", "intake.md", "intake.json")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rehearse(output_dir: Path, candidate: Path, markdown: Path) -> tuple[bool, list[str]]:
    """昇格を写しの上で通す。(通ったか, 段ごとの報告) を返す。"""
    report: list[str] = []
    with tempfile.TemporaryDirectory(prefix="validate-promotion-") as tmp:
        work = Path(tmp) / output_dir.name
        shutil.copytree(output_dir, work, symlinks=True, ignore=shutil.ignore_patterns("backup-*"))
        shutil.copyfile(candidate, work / "context.json")
        for name, script, extra in STAGES:
            proc = subprocess.run(
                [sys.executable, str(script), str(work), *extra],
                capture_output=True, text=True, check=False,
            )
            if proc.returncode != 0:
                report.append(f"FAIL [{name}] {script.name} が exit {proc.returncode}")
                detail = (proc.stderr or proc.stdout).strip()
                if detail:
                    print(detail, file=sys.stderr)
                return False, report
            report.append(f"PASS [{name}] {script.name}")
            if name == "render":
                shutil.copyfile(work / "intake-final.md", work / "intake.md")
                report.append("PASS [copy] intake-final.md → intake.md")
        rendered, expected = sha256(work / "intake-final.md"), sha256(markdown)
        if rendered != expected:
            report.append(f"FAIL [sha256] 昇格で作り直す intake-final.md ({rendered}) が候補 Markdown ({expected}) と違う")
            return False, report
        report.append(f"PASS [sha256] intake-final.md {rendered}")
    return True, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="改訂候補で公開成功後の昇格を写しの上で通す")
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--context", type=Path, required=True, help="候補 JSON (context-revision-<rev>.json)")
    parser.add_argument("--markdown", type=Path, required=True, help="候補 Markdown (intake-revision-<rev>.md)")
    args = parser.parse_args(argv)

    missing = [str(p) for p in (args.context, args.markdown) if not p.is_file()]
    missing += [str(args.output_dir / n) for n in CANONICAL if not (args.output_dir / n).is_file()]
    if missing:
        print(f"usage error: 入力が無い: {', '.join(missing)}", file=sys.stderr)
        return 2

    ok, report = rehearse(args.output_dir.resolve(), args.context.resolve(), args.markdown.resolve())
    print("\n".join(report))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
