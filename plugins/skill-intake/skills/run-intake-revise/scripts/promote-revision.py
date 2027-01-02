#!/usr/bin/env python3
# /// script
# name: promote-revision
# purpose: 改訂の公開に成功した後、承認した候補を正本へ昇格する。作り直しは一時ディレクトリで行い、すべて通ったときだけ正本をまとめて置き換える (置き換えの途中で落ちたら、置き換えた分を元に戻す)。
# inputs:
#   - argv: <output_dir> (output/<hint>/。正本と公開の証跡を置く場所)
#   - argv: --rev <rev> (revision_no。revision-request-<rev>.json・intake-revision-<rev>.md・backup-<rev>/ の <rev>)
#   - file: revision-request-<rev>.json の approved_sha256・approved_markdown_sha256、intake-published-<approved_sha256>.json、notion-log.json、notion-publish-result.json、revision-log.jsonl (あれば)。公開写しの経路では intake-revision-<rev>.md も読む
# outputs:
#   - file: 正本 (context の経路は context.json・intake-final.md・intake.md・intake.json、公開写しの経路は intake-final.md・intake.md・intake.json) と、notion-log.json の intake_sha256 (新しい intake.json の SHA-256 に結び直す)
#   - file: backup-<rev>/ (昇格前の正本。無いときだけ作り、あれば上書きしない)
#   - stdout: 経路・段ごとの結果・昇格した intake.json の SHA-256
#   - exit: 0=昇格した (やり直しても同じ結果になる) / 1=正本をこの実行の前のまま残して止まった (照合か作り直しが通らない、または置き換えの途中で落ちて戻した) / 2=usage・入力が無い・経路が決まらない / 3=置き換えの途中で落ち、戻し切れなかった (stderr のファイル。原因を直して同じコマンドをやり直す)
# contexts: [C, E]
# network: false
# write-scope: <output_dir> の正本・notion-log.json・backup-<rev>/ (同じディレクトリの一時ファイルから os.replace で置き換える)。作り直しは一時ディレクトリ (終わったら消す)
# dependencies: []
# requires-python: ">=3.10"
# ///
"""改訂の公開に成功した候補を、全部が通ったときだけ正本にする。

run-intake-revise の昇格 (SKILL.md「公開成功後の昇格」) を 1 回の起動で行う。以前は手順ごとに
python3 -c を並べていたため、作り直しの途中で落ちると正本の一部だけが新しくなり、やり直しで
backup-<rev>/ を作りかけの正本で上書きしうる。ここでは正本に触れる前に全部を作り終え、最後に
まとめて置き換える。

手順:
  1. 経路を決める。context.json があれば context の経路、無く intake.json が公開写し
     (publication か legacy_publication を持つ) なら公開写しの経路。どちらでもなければ exit 2。
  2. 公開の証跡を照らす (正本には触れない。合わなければ exit 1)。
     - revision-request-<rev>.json の approved_sha256 と approved_markdown_sha256 がある
     - intake-published-<approved_sha256>.json の SHA-256 が approved_sha256 と同じ
     - revision-log.jsonl に revision_no=<rev> の行が無い (記録まで済んだ改訂を昇格し直さない)
     - notion-log.json が status=published で、notion-log.json と notion-publish-result.json の
       published_input_sha256 が approved_sha256 と同じ (最後の公開がこの候補である)
  3. 置き換える bytes を作る (正本には触れない。通らなければ exit 1)。
     - context の経路: <output_dir> を一時ディレクトリへ写し、公開した写しを context.json にして、
       validate-promotion.py と同じ再生成 (render → intake.md へ写す → build-intake-json.py --revision
       → record-finalize-gates.py → intake-final.md の SHA-256 が approved_markdown_sha256) を通す。
     - 公開写しの経路: 候補 Markdown (intake-revision-<rev>.md) の SHA-256 が
       approved_markdown_sha256 と同じか確かめ、intake.json を公開した写し、intake-final.md と
       intake.md を候補 Markdown にする。record-finalize-gates.py は通さない (公開写しの §3 と §6 の
       手順が Phase 4・5 の成果物で上書きされ、公開した内容とずれる)。
     - notion-log.json は intake_sha256 だけを新しい intake.json の SHA-256 にする。
       published_input_sha256 (Notion へ送った bytes) は変えない。
  4. backup-<rev>/ が無ければ、今の正本を写して作る。あれば上書きしない (その <rev> で最初に
     昇格を試みたときの正本を残す)。
  5. 置き換える bytes をすべて <output_dir> の一時ファイルに書いてから、os.replace で順に置き換える。
     intake.json と notion-log.json を最後にするので、途中で止まっても後続の照合 (notion-log.json の
     intake_sha256 と今の intake.json) は公開済みとみなさない。置き換えの途中で落ちたら、読んでおいた
     元の bytes で戻す (exit 1)。戻し切れなければ exit 3。

やり直しは同じコマンドでよい。作り直しは公開した写しから行い、正本の今の状態に左右されないので、
途中で止まった後でも、昇格が済んだ後でも、同じ結果に収束する。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REHEARSAL = SCRIPT_DIR / "validate-promotion.py"
CONTEXT_FILES = ("context.json", "intake-final.md", "intake.md", "intake.json")
PUBLICATION_FILES = ("intake-final.md", "intake.md", "intake.json")
LOG_NAME = "notion-log.json"
RESULT_NAME = "notion-publish-result.json"
REVISION_LOG = "revision-log.jsonl"
SHA256_RE = re.compile(r"[0-9a-f]{64}")


class UsageError(Exception):
    """入力が無い・読めない・経路が決まらない (exit 2)。"""


class PromotionError(Exception):
    """正本をこの実行の前のまま残して止まる (exit 1)。"""


class IncompleteError(Exception):
    """置き換えの途中で落ち、戻し切れなかった (exit 3)。"""

    def __init__(self, cause: OSError, left: list[str]):
        super().__init__(str(cause))
        self.cause = cause
        self.left = left


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_rehearsal():
    """validate-promotion.py の再生成 (copy_output_dir と regenerate) を読み込む。予行と同じコードを通すため。"""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("validate_promotion", REHEARSAL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_json(path: Path, what: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise UsageError(f"{what} が無い: {path}") from exc
    except (OSError, ValueError) as exc:
        raise UsageError(f"{what} を JSON として読めない: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise UsageError(f"{what} は JSON object が必要: {path}")
    return value


def detect_route(output_dir: Path) -> str:
    if (output_dir / "context.json").is_file():
        return "context"
    intake = output_dir / "intake.json"
    if intake.is_file():
        data = read_json(intake, "正本の intake.json")
        if "publication" in data or "legacy_publication" in data:
            return "publication"
    raise UsageError(f"{output_dir} に context.json が無く、intake.json も公開写しでない (昇格する経路が決まらない)")


def recorded_revisions(output_dir: Path) -> set:
    path = output_dir / REVISION_LOG
    if not path.is_file():
        return set()
    numbers = set()
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError as exc:
            raise UsageError(f"{path} の {lineno} 行目を JSON として読めない: {exc}") from exc
        if isinstance(row, dict):
            numbers.add(row.get("revision_no"))
    return numbers


def check_evidence(output_dir: Path, rev: int, report: list[str]) -> tuple[bytes, str, dict]:
    """公開の証跡を照らす。(公開した写しの bytes, approved_markdown_sha256, notion-log.json) を返す。"""
    request = read_json(output_dir / f"revision-request-{rev}.json", "revision-request")
    approved = request.get("approved_sha256")
    approved_markdown = request.get("approved_markdown_sha256")
    for key, value in (("approved_sha256", approved), ("approved_markdown_sha256", approved_markdown)):
        if not (isinstance(value, str) and SHA256_RE.fullmatch(value)):
            raise PromotionError(f"revision-request-{rev}.json に Gate R の承認値 {key} が無い")
    published_path = output_dir / f"intake-published-{approved}.json"
    if not published_path.is_file():
        raise PromotionError(f"{published_path.name} が無い (承認した候補の公開に成功していない)")
    published = published_path.read_bytes()
    if sha256_bytes(published) != approved:
        raise PromotionError(f"{published_path.name} の SHA-256 が approved_sha256 と違う (公開した後に書き換わった)")
    report.append(f"PASS [published] {published_path.name}")
    if rev in recorded_revisions(output_dir):
        raise PromotionError(
            f"{REVISION_LOG} に revision_no={rev} の行がある (昇格と記録が済んだ改訂。昇格し直すと後の内容を古い候補で上書きしうる)")
    log = read_json(output_dir / LOG_NAME, LOG_NAME)
    result = read_json(output_dir / RESULT_NAME, RESULT_NAME)
    recorded = (log.get("published_input_sha256"), result.get("published_input_sha256"))
    if log.get("status") != "published" or recorded != (approved, approved):
        if None in recorded:
            why = "published_input_sha256 を記録する前の版の公開処理が書いた証跡で、どの候補を公開したか分からない"
        elif log.get("status") != "published":
            why = f"{LOG_NAME} の status が published ではない (最後の公開が成功していない)"
        else:
            why = "最後の公開はこの候補ではない (別の公開で上書きされた)"
        # 証跡は公開処理だけが書くので、このコマンドをやり直しても通らない。SKILL.md「公開成功後の昇格」。
        raise PromotionError(
            f"{LOG_NAME} と {RESULT_NAME} が承認した候補の公開を記録していない: {why}。このコマンドをやり直しても"
            "通らないので、同じ候補で P4 から再開し、receipt flow をもう一度通して公開してから昇格する")
    report.append(f"PASS [evidence] {LOG_NAME} と {RESULT_NAME} の published_input_sha256 が承認値")
    return published, approved_markdown, log


def build_targets(output_dir: Path, route: str, rev: int, published: bytes, approved_markdown: str,
                  report: list[str]) -> dict[str, bytes]:
    """置き換える正本の bytes を、正本に触れずに作る。並びは置き換える順 (intake.json を最後に)。"""
    if route == "context":
        rehearsal = load_rehearsal()
        with tempfile.TemporaryDirectory(prefix="promote-revision-") as tmp:
            work = Path(tmp) / output_dir.name
            rehearsal.copy_output_dir(output_dir, work)
            (work / "context.json").write_bytes(published)
            if not rehearsal.regenerate(work, approved_markdown, report):
                raise PromotionError("公開した候補から正本を作り直せない (上の FAIL の段)")
            return {name: (work / name).read_bytes() for name in CONTEXT_FILES}
    markdown_path = output_dir / f"intake-revision-{rev}.md"
    if not markdown_path.is_file():
        raise UsageError(f"候補 Markdown が無い: {markdown_path}")
    markdown = markdown_path.read_bytes()
    if sha256_bytes(markdown) != approved_markdown:
        raise PromotionError(f"{markdown_path.name} の SHA-256 が approved_markdown_sha256 と違う (Gate R の後に書き換わった)")
    report.append(f"PASS [sha256] {markdown_path.name} {approved_markdown}")
    return {"intake-final.md": markdown, "intake.md": markdown, "intake.json": published}


def rebound_log(log: dict, intake: bytes) -> bytes:
    """notion-log.json の intake_sha256 だけを新しい intake.json に結び直す。書き方は公開処理と同じ。"""
    payload = dict(log)
    payload["intake_sha256"] = sha256_bytes(intake)
    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def ensure_backup(output_dir: Path, rev: int, names: tuple[str, ...], report: list[str]) -> None:
    backup = output_dir / f"backup-{rev}"
    if backup.exists():
        report.append(f"KEEP [backup] {backup.name}/ (この <rev> で最初に昇格を試みたときの正本。上書きしない)")
        return
    partial = Path(tempfile.mkdtemp(prefix=f"backup-{rev}.partial-", dir=output_dir))
    try:
        for name in names:
            if (output_dir / name).is_file():
                shutil.copy2(output_dir / name, partial / name)
        os.rename(partial, backup)
    except OSError as exc:
        shutil.rmtree(partial, ignore_errors=True)
        raise PromotionError(f"{backup.name}/ を作れない: {exc}") from exc
    report.append(f"PASS [backup] {backup.name}/")


def discard(path: Path) -> None:
    """置き換えに使わなかった一時ファイルを消す。消せなくても、復元と結果の報告 (exit 1 か 3) は止めない。

    残った一時ファイル (.<name>.*.promote) は正本ではなく、次の実行も読まない。
    """
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def write_staged(output_dir: Path, name: str, data: bytes) -> Path:
    fd, tmp = tempfile.mkstemp(prefix=f".{name}.", suffix=".promote", dir=output_dir)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
    except OSError:
        discard(Path(tmp))
        raise
    return Path(tmp)


def restore(output_dir: Path, names: list[str], originals: dict[str, bytes | None]) -> list[str]:
    """置き換えたファイルを元の bytes に戻す (元に無かったファイルは消す)。戻せなかった名前を返す。"""
    left = []
    for name in reversed(names):
        target = output_dir / name
        staged = None
        try:
            if originals[name] is None:
                target.unlink(missing_ok=True)
            else:
                staged = write_staged(output_dir, name, originals[name])
                os.replace(staged, target)
        except OSError:
            if staged is not None:
                discard(staged)
            left.append(name)
    return left


def commit(output_dir: Path, targets: dict[str, bytes]) -> None:
    originals = {name: (output_dir / name).read_bytes() if (output_dir / name).is_file() else None
                 for name in targets}
    staged: dict[str, Path] = {}
    try:
        for name, data in targets.items():
            staged[name] = write_staged(output_dir, name, data)
    except OSError as exc:
        for path in staged.values():
            discard(path)
        raise PromotionError(f"置き換える前の書き込みに失敗した: {exc}") from exc
    replaced: list[str] = []
    try:
        for name in targets:
            os.replace(staged[name], output_dir / name)
            replaced.append(name)
    except OSError as exc:
        for name, path in staged.items():
            if name not in replaced:
                discard(path)
        left = restore(output_dir, replaced, originals)
        if left:
            raise IncompleteError(exc, left) from exc
        raise PromotionError(f"置き換えの途中で落ちたので、置き換えた {', '.join(replaced) or '(なし)'} を元に戻した: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="改訂の公開に成功した候補を正本へ昇格する")
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--rev", type=int, required=True, help="revision_no (revision-request-<rev>.json の <rev>)")
    args = parser.parse_args(argv)
    output_dir = args.output_dir.resolve()
    report: list[str] = []
    try:
        if args.rev < 1:
            raise UsageError(f"--rev は 1 以上: {args.rev}")
        if not output_dir.is_dir():
            raise UsageError(f"出力先が無い: {output_dir}")
        route = detect_route(output_dir)
        names = CONTEXT_FILES if route == "context" else PUBLICATION_FILES
        missing = [name for name in names if not (output_dir / name).is_file()]
        if missing:
            raise UsageError(f"正本が無い: {', '.join(missing)}")
        report.append(f"route: {route}")
        published, approved_markdown, log = check_evidence(output_dir, args.rev, report)
        targets = build_targets(output_dir, route, args.rev, published, approved_markdown, report)
        targets[LOG_NAME] = rebound_log(log, targets["intake.json"])
        ensure_backup(output_dir, args.rev, names, report)
        commit(output_dir, targets)
    except UsageError as exc:
        print("\n".join(report))
        print(f"usage error: {exc}", file=sys.stderr)
        return 2
    except PromotionError as exc:
        print("\n".join(report))
        print(f"FAIL: {exc} (正本はこの実行の前のまま)", file=sys.stderr)
        return 1
    except IncompleteError as exc:
        print("\n".join(report))
        print(f"FAIL: 置き換えの途中で落ち、次のファイルを戻せなかった: {', '.join(exc.left)} ({exc.cause})。"
              "原因 (書き込み権限・空き容量など) を直して同じコマンドをやり直す。作り直しは公開した写しから行うので"
              f"同じ結果に収束する。昇格前の正本は backup-{args.rev}/ にある", file=sys.stderr)
        return 3
    report.append(f"PASS [commit] {', '.join(targets)}")
    report.append(f"intake_sha256: {sha256_bytes(targets['intake.json'])}")
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
