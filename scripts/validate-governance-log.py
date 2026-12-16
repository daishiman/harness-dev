#!/usr/bin/env python3
# /// script
# name: validate-governance-log
# version: 0.1.0
# purpose: governance-log.jsonl の各行が governance-policy.json の change_log.required_fields を持つかを確かめる（古い行は WARN だけ、境目から先の行は欠けたら止める）。--base を渡すと、merge-base からの追記だけかも確かめる
# inputs:
#   - --log: governance-log.jsonl の path（既定は policy の change_log.store_path。cwd からの相対）
#   - --policy: governance-policy.json の path（既定 plugins/skill-governance-config/config/governance-policy.json）
#   - --strict-from: この行番号から先を厳しく見る（既定 LEGACY_ROWS + 1）
#   - --base: 比べる git ref。渡すと、merge-base の時点の log の bytes が、今の log の先頭にそのまま入っているかを確かめる
#   - --json: 結果を JSON で stdout に出す
# outputs:
#   - stdout: summary の 1 行、または --json の結果（log・strict_from・rows・errors・warnings・append_only）
#   - stderr: ERROR の行と WARN の行
#   - exit: 0=厳しく見る行に欠けが無く、追記だけ（古い行の WARN は 0 のまま） / 1=厳しく見る行に欠けがある、または --base で追記以外の変更がある / 2=usage の誤り・policy や log を読めない・JSON の object として読めない行がある・git の失敗
# requires-python: ">=3.9"
# dependencies: []
# contexts: [E, C]
# network: false
# write-scope: none
# ///
"""governance-log の 1 行ずつを、policy の必須の欄で確かめる (33章 change_log)。

何を確かめるか:
  - 必須の欄は governance-policy.json の change_log.required_fields から読む。この file に欄の名前を写さない
    (policy だけを直せば、ここも追従する)。
  - 欄があるかを見る。値の null は「該当なし」をはっきり書いたものとして認める。空の文字列（空白だけを含む）は、
    欄が無いのと同じに数える。
  - category は policy の change_categories のどれかであること。timestamp は ISO 8601 の日時で、時差が読めること
    (guard-change-category.py の _entry_time と同じ読み方。Z は +00:00 と読む)。
  - policy の workflow に post_review を含む分類 (P2_content など) の行で post_review の欄が無ければ、WARN にする。
    policy は post_review の持ち主・期限・結果の欄の形を決めていないので、形が決まるまでは止めない。

古い行と新しい行の境目 (LEGACY_ROWS):
  governance-log は追記だけで、前の行は書き換えない (guard-change-category.py の check_changelog_append_only)。
  この validator を足した時点の 59 行は、必須の欄を機械で確かめる前に手で書かれ、多くの行で欄が欠けている。
  前の行を直せないので、1〜59 行目の欠けは WARN で知らせるだけにし、60 行目から先を厳しく見る。
  境目は --strict-from で動かせる。既定を変えるときは、変える理由を LEGACY_ROWS の横に書く。

追記だけか (--base):
  guard-change-category.py と同じ規則で、merge-base の時点の log の bytes が、今の log の先頭にそのまま入って
  いることを確かめる。違えば、最初に食い違った行の番号を出して exit 1 にする。guard-change-category.py は同じ
  食い違いを「承認の記録を信じられない」として exit 2 にする。ここでは log の検査に落ちたものとして 1 にする。
  merge-base に log が無ければ確かめない。

log の読み方:
  行は \\n で区切る (splitlines は U+2028 などでも区切り、JSON の文字列の中で行が割れるため)。file の末尾の
  改行の後の空の 1 つは行に数えない。途中の空の行と、JSON の object として読めない行は exit 2 にする
  (黙って飛ばすと、壊れた行が検査を素通りするため)。

usage:
  python3 scripts/validate-governance-log.py [--log PATH] [--policy PATH] [--strict-from N] [--base REF] [--json]
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import subprocess
import sys

POLICY_REL_PATH = "plugins/skill-governance-config/config/governance-policy.json"

# 2026-11-27 にこの validator を足した時点の governance-log の行数。前の行は追記だけの規則で直せないので、
# ここまでは WARN だけにし、LEGACY_ROWS + 1 行目から先を厳しく見る (docstring の「古い行と新しい行の境目」)。
LEGACY_ROWS = 59

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_CONFIG = 2

# guard-change-category.py の _UNSAFE_REF と同じ (git の option や範囲として読まれる ref を断る)
_UNSAFE_REF = re.compile(r"^-|\.\.|[\s\x00-\x1f\x7f]")


class ConfigError(RuntimeError):
    """policy・log を読めない、log に壊れた行がある、git が失敗した。検査に通ったとは畳まず exit 2 にする。"""


def load_policy(path: pathlib.Path) -> dict:
    """policy を読み、必須の欄の一覧と分類の表があることを確かめる。"""
    try:
        policy = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise ConfigError(f"policy を読めない: {path}: {exc}") from exc
    if not isinstance(policy, dict):
        raise ConfigError(f"policy が object でない: {path}")
    change_log = policy.get("change_log")
    fields = change_log.get("required_fields") if isinstance(change_log, dict) else None
    if not isinstance(fields, list) or not fields or not all(isinstance(f, str) and f for f in fields):
        raise ConfigError(f"policy の change_log.required_fields が空でない文字列の配列でない: {path}")
    categories = policy.get("change_categories")
    if not isinstance(categories, dict) or not categories:
        raise ConfigError(f"policy の change_categories が空でない object でない: {path}")
    return policy


def required_fields(policy: dict) -> list[str]:
    return list(policy["change_log"]["required_fields"])


def post_review_categories(policy: dict) -> set[str]:
    """workflow に post_review を含む分類。"""
    found = set()
    for name, rule in policy["change_categories"].items():
        workflow = rule.get("workflow") if isinstance(rule, dict) else None
        if isinstance(workflow, str) and "post_review" in workflow:
            found.add(name)
    return found


def read_rows(path: pathlib.Path) -> list[dict]:
    """log の行を順に返す。読めない・壊れた行は ConfigError。"""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"log を読めない: {path}: {exc}") from exc
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()  # 末尾の改行の後の空の 1 つは行ではない
    rows = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            raise ConfigError(f"{path} の {number} 行目が空")
        try:
            row = json.loads(line)
        except (ValueError, RecursionError) as exc:
            raise ConfigError(f"{path} の {number} 行目が JSON として読めない: {exc}") from exc
        if not isinstance(row, dict):
            raise ConfigError(f"{path} の {number} 行目が object でない")
        rows.append(row)
    return rows


def _blank(value) -> bool:
    return isinstance(value, str) and not value.strip()


def _timestamp_problem(value) -> str | None:
    if value is None:
        return None  # 欄の有無と null は required_fields の側で数える
    if not isinstance(value, str):
        return "timestamp が文字列でない"
    try:
        ts = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return f"timestamp を ISO 8601 の日時として読めない: {value!r}"
    if ts.tzinfo is None:
        return f"timestamp に時差が無い: {value!r}"
    return None


def row_problems(row: dict, policy: dict) -> tuple[list[str], list[str]]:
    """1 行の (problems, notes)。problems は境目から先なら止める欠け、notes はどの行でも WARN だけのもの。"""
    problems = []
    missing = [f for f in required_fields(policy) if f not in row or _blank(row[f])]
    if missing:
        problems.append("必須の欄が無い: " + ", ".join(missing))
    category = row.get("category")
    if category is not None and not _blank(category) and category not in policy["change_categories"]:
        problems.append(f"category が policy の change_categories に無い: {category!r}")
    problem = _timestamp_problem(row.get("timestamp"))
    if problem:
        problems.append(problem)
    notes = []
    if category in post_review_categories(policy) and "post_review" not in row:
        notes.append(f"{category} は post_review を求めるが、post_review の欄が無い"
                     "（欄の形と持ち主は policy が決めていないので、止めない）")
    return problems, notes


def _git(args: list[str], *, cwd: pathlib.Path | None = None) -> bytes:
    try:
        return subprocess.check_output(["git", *args], cwd=cwd, stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, OSError) as exc:
        detail = getattr(exc, "stderr", b"") or b""
        raise ConfigError(f"git {' '.join(args)} が失敗した: {detail.decode('utf-8', 'replace').strip() or exc}") from exc


def base_log_bytes(log: pathlib.Path, base: str) -> bytes | None:
    """merge-base の時点の log の bytes。その時点に log が無ければ None。"""
    top = pathlib.Path(_git(["rev-parse", "--show-toplevel"], cwd=log.resolve().parent).decode().strip())
    try:
        rel = log.resolve().relative_to(top.resolve()).as_posix()
    except ValueError as exc:
        raise ConfigError(f"log が git の作業ツリーの中に無い: {log}") from exc
    merge_base = _git(["merge-base", base, "HEAD"], cwd=top).decode().strip()
    listed = _git(["ls-tree", "-z", "--name-only", merge_base, "--", rel], cwd=top).decode("utf-8", "surrogateescape")
    if rel not in listed.split("\0"):
        return None
    return _git(["cat-file", "blob", f"{merge_base}:{rel}"], cwd=top)


def first_changed_line(base: bytes, current: bytes) -> int | None:
    """current が base を先頭にそのまま含むなら None。違えば、最初に食い違った行の番号 (1 から)。"""
    if current.startswith(base):
        return None
    base_lines = base.split(b"\n")
    current_lines = current.split(b"\n")
    for number, (old, new) in enumerate(zip(base_lines, current_lines), start=1):
        if old != new:
            return number
    return min(len(base_lines), len(current_lines)) + 1  # 末尾の行が消えた・短くなった


def validate(log: pathlib.Path, policy: dict, strict_from: int, base: str | None) -> dict:
    rows = read_rows(log)
    errors, warnings = [], []
    for number, row in enumerate(rows, start=1):
        problems, notes = row_problems(row, policy)
        target = errors if number >= strict_from else warnings
        target.extend({"line": number, "message": p} for p in problems)
        warnings.extend({"line": number, "message": n} for n in notes)
    append_only = None
    if base is not None:
        before = base_log_bytes(log, base)
        if before is None:
            append_only = {"checked": False, "reason": "merge-base に log が無い"}
        else:
            changed = first_changed_line(before, log.read_bytes())
            append_only = {"checked": True, "ok": changed is None, "first_changed_line": changed}
            if changed is not None:
                errors.append({"line": changed, "message": "merge-base から追記以外の形で変わった"
                               "（前の行の削除・書き換え・並べ替えは認めない）"})
    return {"log": str(log), "strict_from": strict_from, "rows": len(rows), "errors": errors,
            "warnings": warnings, "append_only": append_only}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="validate-governance-log.py", allow_abbrev=False,
        description="governance-log の各行が policy の必須の欄を持つかを確かめる（33章 change_log）。")
    parser.add_argument("--log", type=pathlib.Path, help="governance-log.jsonl の path（既定は policy の store_path）")
    parser.add_argument("--policy", type=pathlib.Path, default=pathlib.Path(POLICY_REL_PATH),
                        help="governance-policy.json の path")
    parser.add_argument("--strict-from", type=int, default=LEGACY_ROWS + 1,
                        help=f"この行番号から先を厳しく見る（既定 {LEGACY_ROWS + 1}）")
    parser.add_argument("--base", help="比べる git ref。merge-base からの追記だけかを確かめる")
    parser.add_argument("--json", action="store_true", help="結果を JSON で出す")
    return parser


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            pass
    try:
        args = _parser().parse_args(argv[1:])
    except SystemExit as exc:  # --help は 0、usage の誤りは argparse が 2
        return exc.code if isinstance(exc.code, int) else EXIT_CONFIG
    if args.strict_from < 1:
        print(f"ERROR: --strict-from は 1 以上: {args.strict_from}", file=sys.stderr)
        return EXIT_CONFIG
    if args.base is not None and (not args.base or _UNSAFE_REF.search(args.base)):
        print(f"ERROR: --base に使えない ref: {args.base!r}（空・- で始まる・.. や空白を含む値）", file=sys.stderr)
        return EXIT_CONFIG
    try:
        policy = load_policy(args.policy)
        log = args.log
        if log is None:
            store = policy["change_log"].get("store_path")
            if not isinstance(store, str) or not store:
                raise ConfigError("--log が無く、policy の change_log.store_path も無い")
            log = pathlib.Path(store)
        result = validate(log, policy, args.strict_from, args.base)
    except ConfigError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_CONFIG
    for item in result["warnings"]:
        print(f"WARN: {result['log']}:{item['line']}: {item['message']}", file=sys.stderr)
    for item in result["errors"]:
        print(f"ERROR: {result['log']}:{item['line']}: {item['message']}", file=sys.stderr)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['log']}: {result['rows']} 行、{result['strict_from']} 行目から厳しく見る。"
              f"ERROR {len(result['errors'])} 件、WARN {len(result['warnings'])} 件")
    return EXIT_INVALID if result["errors"] else EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv))
