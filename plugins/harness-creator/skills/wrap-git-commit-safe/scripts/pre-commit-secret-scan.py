#!/usr/bin/env python3
# /// script
# name: pre-commit-secret-scan
# purpose: git commit の直前に、ステージ済みの名前と index の内容に機密が無いことと、commit に渡す引数に hook bypass と scan していない内容を入れる引数が無いことを決定論で確かめる
# inputs:
#   - argv: --repo-root <repo> -- <git commit に渡す引数>
#   - git: repo の index（diff --cached と cat-file blob で読むだけ）
# outputs:
#   - stdout: pass 時の JSON（status=ok, scanned_files）
#   - stderr: BLOCK / error 時の JSON（status=block|error）
#   - exit: 0=pass / 1=引数か git の失敗 / 2=BLOCK
# requires-python: ">=3.9"
# dependencies: []
# contexts: [A, E]
# network: false
# write-scope: none
# ///
"""wrap-git-commit-safe の決定論的事前スキャン。

doc/22 no-deps 原則 + 設計書04 二段防御の「動的検査」側を担う。
PyYAML / requests 不使用。stdlib のみ。

検査:
  1. ステージング済みファイル名に機密パターン（削除の staging は対象外）
  2. ステージング済みの内容（index の blob）に API トークン疑似パターン
  3. これから git commit に渡す引数への hook bypass の混入
     （--no-verify / -n / --no-gpg-sign。git が受け付ける long option の省略形を含む）
  4. これから git commit に渡す引数のうち、scan していない作業ツリーの内容を commit に
     入れるもの（-a / -i / -o / -p と、その long option・--interactive・
     --pathspec-from-file・pathspec）

使い方:
  pre-commit-secret-scan.py --repo-root <repo> -- <git commit に渡す引数>
  `--` より後ろは git commit の引数としてそのまま読む（`-m` などを本 script の
  option と取り違えないため）。scan に渡した引数と同じ引数で git commit を実行する。

exit code:
  0 = pass
  1 = 引数の誤り / git の失敗（検査できていないので commit しない）
  2 = BLOCK (機密検出 / hook bypass / scan していない内容を入れる引数)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

EXIT_PASS = 0
EXIT_ERROR = 1
EXIT_BLOCK = 2

SECRET_NAME_PATTERNS = [
    r"\.env(\..*)?$",
    r"credentials\.json$",
    r".*\.pem$",
    r".*\.key$",
    r"id_rsa$",
    r".*_secret.*\.(json|yaml|yml|txt)$",
]

# 内容スキャン: github token / aws key / openai key 形式の最小例
SECRET_CONTENT_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----"),
]

# git commit で hook や署名を飛ばす long option。git は一意な前方一致の省略
# （例: --no-veri）も受け付けるので、前方一致で判定する。
BYPASS_LONG = ("--no-verify", "--no-gpg-sign")
# scan は index しか読まない。次の option と pathspec を渡すと、git は commit の直前に
# 作業ツリーの内容を index へ入れるので、scan していない内容が commit に入る。
# commit は事前の git add と message 系の option だけで行う。
UNSCANNED_SHORT = {"a": "--all", "i": "--include", "o": "--only", "p": "--patch"}
UNSCANNED_LONG = (
    "--all", "--include", "--only", "--interactive", "--patch", "--pathspec-from-file",
)
# git commit の短い option のうち、値を取るもの（値は同じ引数の残りか次の引数）。
SHORT_WITH_VALUE = set("mFcCt")
# 値を同じ引数の残りにだけ取る短い option（-uno / -S<keyid>）。次の引数は値にしない。
SHORT_WITH_ATTACHED_VALUE = set("uS")
# 値を次の引数に取る long option。完全一致のときだけ値を読み飛ばす（省略形の値は
# pathspec とみなして止める。止めすぎは安全側）。
LONG_WITH_VALUE = {
    "--message", "--file", "--author", "--date", "--template", "--cleanup",
    "--reuse-message", "--reedit-message", "--fixup", "--squash", "--trailer",
    "--pathspec-from-file",
}


class GitError(RuntimeError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # argparse の既定 exit 2 を BLOCK と区別する
        self.print_usage(sys.stderr)
        print(f"{self.prog}: error: {message}", file=sys.stderr)
        raise SystemExit(EXIT_ERROR)


def _git(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(repo_root), *args], capture_output=True, timeout=10
    )


def staged_files(repo_root: Path) -> list[str]:
    r = _git(repo_root, "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR")
    if r.returncode != 0:
        raise GitError(r.stderr.decode("utf-8", errors="replace").strip())
    return [p for p in r.stdout.decode("utf-8", errors="surrogateescape").split("\0") if p]


def scan_filenames(files: list[str]) -> list[str]:
    hits = []
    for f in files:
        for pat in SECRET_NAME_PATTERNS:
            if re.search(pat, f):
                hits.append(f"filename: {f} (pattern: {pat})")
                break
    return hits


def scan_content(files: list[str], repo_root: Path) -> list[str]:
    """commit されるのは作業ツリーではなく index の内容なので、index の blob を読む。"""
    hits = []
    for f in files:
        r = _git(repo_root, "cat-file", "blob", f":{f}")
        if r.returncode != 0:  # submodule（gitlink）など blob でない entry
            continue
        text = r.stdout.decode("utf-8", errors="ignore")
        for pat in SECRET_CONTENT_PATTERNS:
            if pat.search(text):
                hits.append(f"content: {f} matches {pat.pattern[:40]}")
                break
    return hits


def check_bypass_flags(argv: list[str]) -> list[str]:
    """hook bypass と、scan していない作業ツリーの内容を commit に入れる引数を探す。

    1 つの引数に複数の問題があれば、すべて記録する（`-an` は 2 件）。
    """
    hits = []
    expect_value = False
    for idx, a in enumerate(argv):
        if expect_value:
            expect_value = False
            continue
        if a == "--":  # 以降は pathspec
            hits += [f"unscanned arg: {p} (pathspec)" for p in argv[idx + 1:]]
            break
        if a.startswith("--"):
            name = a.split("=", 1)[0]
            for flag in BYPASS_LONG:
                if len(name) > len("--no-") and flag.startswith(name):
                    hits.append(f"forbidden flag: {a} ({flag})")
            for flag in UNSCANNED_LONG:
                if flag.startswith(name):
                    hits.append(f"unscanned arg: {a} ({flag})")
                    break
            if name in LONG_WITH_VALUE and "=" not in a:
                expect_value = True
            continue
        if a.startswith("-") and len(a) > 1:
            body = a[1:]
            for i, ch in enumerate(body):
                if ch == "n":
                    hits.append(f"forbidden flag: {a} (-n は --no-verify)")
                elif ch in UNSCANNED_SHORT:
                    hits.append(f"unscanned arg: {a} (-{ch} は {UNSCANNED_SHORT[ch]})")
                elif ch in SHORT_WITH_VALUE:
                    expect_value = i == len(body) - 1  # 値が次の引数にあるときだけ読み飛ばす
                    break
                elif ch in SHORT_WITH_ATTACHED_VALUE:  # 残りの文字はこの option の値
                    break
            continue
        hits.append(f"unscanned arg: {a} (pathspec)")
    return hits


def main() -> int:
    ap = _Parser(description="git commit 前の機密・hook bypass スキャン")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("commit_args", nargs="*",
                    help="`--` の後ろに、git commit に渡す引数をそのまま並べる")
    args = ap.parse_args()

    repo_root = Path(args.repo_root).resolve()
    try:
        files = staged_files(repo_root)
        findings = scan_filenames(files) + scan_content(files, repo_root)
    except (GitError, OSError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status": "error", "reason": f"git を読めない: {exc}"},
                         ensure_ascii=False), file=sys.stderr)
        return EXIT_ERROR
    findings += check_bypass_flags(args.commit_args)

    if findings:
        print(json.dumps({
            "status": "block",
            "reason": "secret, hook-bypass or unscanned commit args detected",
            "findings": findings,
        }, ensure_ascii=False, indent=2), file=sys.stderr)
        return EXIT_BLOCK

    print(json.dumps({"status": "ok", "scanned_files": len(files)}, ensure_ascii=False))
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())
