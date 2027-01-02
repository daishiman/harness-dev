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

run-intake-revise の昇格 (SKILL.md「公開成功後の昇格」、record-promotion.py) は Notion を更新した後に
走るため、そこで落ちると Notion だけが新しく、正本は昇格前のままになる (exit 63)。候補の中身が原因の
落ち方は、公開の前に同じ手順を写しの上で通せば分かる。再生成の手順 (copy_output_dir と regenerate) は
record-promotion.py も読み込んで使うので、予行と昇格は同じコードを通る。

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


def copy_output_dir(output_dir: Path, work: Path) -> None:
    """<output_dir> を work へ写す。backup-* (昇格前の正本の退避と、作りかけの退避) は写さない。

    リンクはリンク先の中身で写す (先の無いリンクは写さない)。リンクのまま写すと、写しへの書き込み
    (候補の context.json、作り直した intake-final.md など) がリンク先、つまり正本や出力先の外を書き換える。
    """
    shutil.copytree(output_dir, work, symlinks=False, ignore_dangling_symlinks=True,
                    ignore=shutil.ignore_patterns("backup-*"))


def regenerate(work: Path, expected_markdown_sha256: str, report: list[str]) -> bool:
    """work/context.json から昇格の再生成 (render → intake.md へ写す → build --revision → gates) を通す。

    すべての段が 0 で終わり、作り直した intake-final.md の SHA-256 が expected_markdown_sha256 と
    同じなら True。段ごとの結果を report に足し、落ちた段の出力は stderr へ出す。
    """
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
            return False
        report.append(f"PASS [{name}] {script.name}")
        if name == "render":
            shutil.copyfile(work / "intake-final.md", work / "intake.md")
            report.append("PASS [copy] intake-final.md → intake.md")
    rendered = sha256(work / "intake-final.md")
    if rendered != expected_markdown_sha256:
        report.append(
            f"FAIL [sha256] 昇格で作り直す intake-final.md ({rendered}) が候補 Markdown ({expected_markdown_sha256}) と違う")
        return False
    report.append(f"PASS [sha256] intake-final.md {rendered}")
    return True


def rehearse(output_dir: Path, candidate: Path, markdown: Path) -> tuple[bool, list[str]]:
    """昇格を写しの上で通す。(通ったか, 段ごとの報告) を返す。"""
    report: list[str] = []
    with tempfile.TemporaryDirectory(prefix="validate-promotion-") as tmp:
        work = Path(tmp) / output_dir.name
        copy_output_dir(output_dir, work)
        shutil.copyfile(candidate, work / "context.json")
        ok = regenerate(work, sha256(markdown), report)
    return ok, report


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
