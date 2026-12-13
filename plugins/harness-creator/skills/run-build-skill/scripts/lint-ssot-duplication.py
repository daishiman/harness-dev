#!/usr/bin/env python3
# /// script
# name: lint-ssot-duplication
# purpose: プラグイン内の SSOT (単一情報源) 違反・重複・冗長を事前解析する。改善前の「全プラグイン重複解析→変更対象特定」を再現性高く機械実行するための lint。
# inputs:
#   - argv: --plugin-dir <dir> | <file>...
#   - flags: --strict (smell も exit 1 にする)
#   - files: repo の scripts/lint-vendored-ssot.py 台帳と登録正本（存在時のみ）
#   - git: --plugin-dir で gitignore 済みを外すための check-ignore（git と repo がある時のみ）
# outputs:
#   - stdout: OK status / 重複候補レポート
#   - stderr: ERROR (契約矛盾) / WARN (smell) の findings
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""harness-creator が「上書き更新で一本化」する前段の重複解析を機械化する lint。

検出ルール (重複する規約と参照先の照合):
  ERROR (常に exit 1):
    - DUP-SCHEMA-ID: 同一 `$id` を持つ JSON schema が 2 ファイル以上 (どちらが正本か曖昧)。
  WARN (--strict 時のみ exit 1):
    - REDIRECT-FAT-BODY: `x-canonical-redirect` を宣言しながら自前 `properties` を再掲 (正本の本文コピー)。
    - DUP-REQUIRED-SET: redirect でない schema が同一の `required` 集合を持つ (同一成果物の二重定義疑い)。
    - DUP-PASSAGE: 同一の連続本文パッセージ (既定 6 行窓) が 2 ファイル以上に点在 (正本へ参照化すべき再掲)。
      templates/ proposals/ 配下と `<!-- name:vN -->` 囲みの機械生成ブロックは伝搬例外。
      --plugin-dir では gitignore 済みのファイル (session handoff などのローカル生成物) を数えない。

「両方残す」を防ぎ「正本 1 つ + 参照」へ寄せる判断材料を出すのが目的。Exit 0 = ok, 1 = violation, 2 = usage error。
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

WINDOW = 6  # DUP-PASSAGE の連続行窓
MIN_LINE_LEN = 20  # 窓に含める「実質的」行の最小文字数 (定型・短文ノイズ除外)
# 参照宣言行や定型句は重複判定から除外する。
PASSAGE_IGNORE_RE = re.compile(r"(正本|canonical|詳細は|参照|references/|schemas/|SSOT)")
# DUP-PASSAGE の伝搬例外ディレクトリ (パス要素の完全一致)。
# いずれも「参照化すべき正本が存在しない」ため、指摘に従う操作自体が定義できない。
PASSAGE_EXCLUDE_DIRS = frozenset({"templates", "proposals"})
# `<!-- name:vN -->` ... `<!-- /name:vN -->` で囲まれた機械生成ブロック。
# 正本は生成スクリプト側にあり、各 SKILL.md のコピーはその射影にすぎない
# (external-mutation-guard-cli:v1 は build-artifact-delivery.py がバイト単位の
# 同一性を強制しており、差異はそれ自体が契約違反として弾かれる)。よって
# 「正本 1 箇所に置き他は参照化」という指摘に従う操作が定義できず、
# PASSAGE_EXCLUDE_DIRS と同じ理由で伝搬例外にする。
# 除去であって barrier 挿入ではない: 生成ブロックを挟んで前後の地の文が一致するなら
# それは人が書いた本物の重複なので、窓が seam をまたいで検出するのが正しい。
GENERATED_BLOCK_RE = re.compile(
    r"<!--\s*([A-Za-z0-9][A-Za-z0-9._-]*:v\d+)\s*-->.*?<!--\s*/\1\s*-->",
    re.DOTALL,
)


def parse_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def body_after_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4 :]
    return text


# ---- schema 系チェック -------------------------------------------------

def check_schemas(schemas: list[Path]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []
    by_id: dict[str, list[Path]] = defaultdict(list)
    by_required: dict[str, list[Path]] = defaultdict(list)

    for path in schemas:
        obj = parse_json(path)
        if not isinstance(obj, dict):
            continue
        is_redirect = "x-canonical-redirect" in obj
        sid = obj.get("$id")
        if sid and not is_redirect:
            by_id[sid].append(path)
        # REDIRECT-FAT-BODY: redirect 宣言なのに properties を再掲
        if is_redirect:
            props = obj.get("properties")
            if isinstance(props, dict) and len(props) > 0:
                warns.append(
                    f"REDIRECT-FAT-BODY {path}: x-canonical-redirect 宣言だが properties を "
                    f"{len(props)} 件再掲。$ref のみの薄いリダイレクトに縮約し正本へ一本化すること"
                )
        # DUP-REQUIRED-SET: 同一 required 集合 (redirect 除く)。
        # 汎用的な小集合 ([input,output] 等) は偶然一致が多いので 4 キー以上のみ対象。
        req = obj.get("required")
        if isinstance(req, list) and len(req) >= 4 and not is_redirect:
            key = ",".join(sorted(map(str, req)))
            by_required[key].append(path)

    for sid, paths in by_id.items():
        if len(paths) > 1:
            errors.append(
                f"DUP-SCHEMA-ID '{sid}': 同一 $id が {len(paths)} ファイルに存在 "
                f"({', '.join(str(p) for p in paths)})。正本 1 つに統合し他は redirect 化すること"
            )
    for key, paths in by_required.items():
        if len(paths) > 1:
            warns.append(
                f"DUP-REQUIRED-SET [{key}]: 同一 required 集合の schema が "
                f"{len(paths)} 件 ({', '.join(str(p) for p in paths)})。同一成果物の二重定義の疑い"
            )
    return errors, warns


# ---- markdown 本文の重複パッセージ -------------------------------------

def strip_generated_blocks(text: str) -> str:
    """marker で囲まれた機械生成ブロックを落とす (正本は生成スクリプト側)。"""
    return GENERATED_BLOCK_RE.sub("", text)


def substantial_lines(md_text: str) -> list[str]:
    out: list[str] = []
    for raw in strip_generated_blocks(body_after_frontmatter(md_text)).splitlines():
        s = raw.strip()
        if len(s) < MIN_LINE_LEN:
            continue
        if PASSAGE_IGNORE_RE.search(s):
            continue
        out.append(re.sub(r"\s+", " ", s))
    return out


def registered_vendored_passage_copies(md_files: list[Path]) -> set[Path]:
    """repo 台帳に登録され、非 symlink・正本 byte 一致の copy だけを返す。"""
    for root in Path(__file__).resolve().parents:
        registry = root / "scripts/lint-vendored-ssot.py"
        if registry.is_file():
            break
    else:
        return set()  # standalone install では従来どおり検査する。
    try:
        namespace = {"__file__": str(registry), "__name__": "ssot_duplication_vendor_registry"}
        exec(compile(registry.read_bytes(), str(registry), "exec"), namespace)
        pairs = namespace["VENDORED_PAIRS"]
    except Exception:
        return set()  # 台帳を読めなければ除外しない。
    if not isinstance(pairs, (list, tuple)):
        return set()

    def regular_unlinked(path: Path) -> bool:
        current = root
        for part in path.relative_to(root).parts:
            current = current / part
            if current.is_symlink():
                return False
        return path.is_file()

    candidates = {path.absolute() for path in md_files}
    verified: set[Path] = set()
    for pair in pairs:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            continue
        try:
            canonical, copy = (Path(path).absolute() for path in pair)
            if copy not in candidates or canonical not in candidates:
                continue
            if regular_unlinked(canonical) and regular_unlinked(copy) and canonical.read_bytes() == copy.read_bytes():
                verified.add(copy)
        except (OSError, ValueError, TypeError, RuntimeError):
            continue
    return verified


def check_passages(md_files: list[Path]) -> list[str]:
    # templates/ 配下は「生成物に焼き込む唯一の実体コピー」= 伝搬例外
    # (テンプレートは生成のたびに同じ本文を焼き込むので、写しが並ぶのは正本の欠如ではない)。
    # テンプレ間の意図的重複は対象外にする。
    # proposals/ 配下は aggregate-evals.py (SessionEnd hook) が EVALS.json の集計から日付ごとに
    # 吐く自動生成ドラフト。同じ集計からは同じ本文が再出力されるため、パッセージ一致は正本の
    # 欠如ではなく再出力の必然であり、参照先にできる正本がそもそも無い。除外しないと 2 件目の
    # ドラフトが入った時点で --strict が失敗し、日付別ドラフトを残す提案運用と両立しない。
    md_files = [p for p in md_files if not (PASSAGE_EXCLUDE_DIRS & set(p.parts))]
    verified_copies = registered_vendored_passage_copies(md_files)
    md_files = [path for path in md_files if path.absolute() not in verified_copies]
    # 窓ハッシュ -> {file: 代表行}
    window_owners: dict[str, dict[Path, str]] = defaultdict(dict)
    for path in md_files:
        try:
            lines = substantial_lines(path.read_text(encoding="utf-8"))
        except OSError:
            continue
        for i in range(len(lines) - WINDOW + 1):
            window = lines[i : i + WINDOW]
            h = hashlib.sha1("\n".join(window).encode("utf-8")).hexdigest()
            window_owners[h].setdefault(path, window[0])

    warns: list[str] = []
    seen: set[frozenset[Path]] = set()
    for h, owners in window_owners.items():
        if len(owners) > 1:
            fileset = frozenset(owners)
            if fileset in seen:
                continue
            seen.add(fileset)
            sample = next(iter(owners.values()))
            warns.append(
                f"DUP-PASSAGE: 同一の {WINDOW} 行パッセージが {len(owners)} ファイルに点在 "
                f"({', '.join(str(p) for p in owners)})。例: \"{sample[:50]}...\"。"
                "正本 1 箇所に置き他は参照化すること"
            )
    return warns


# ---- 収集 / main -------------------------------------------------------

def drop_git_ignored(files: list[Path], root: Path) -> list[Path]:
    """gitignore 済みのローカル生成物 (hook が書く session handoff など) を外す。

    clean checkout の CI には無いファイルなので、数えるとローカルでだけ落ちる。
    git が無い、または repo の外なら何も外さない (従来どおり全件)。
    """
    if not files:
        return files
    names = [str(p.absolute()) for p in files]
    try:
        done = subprocess.run(
            ["git", "-C", str(root), "check-ignore", "--stdin", "-z"],
            input="\0".join(names) + "\0",
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return files
    # 0 = 1 件以上 ignored / 1 = 該当なし / 128 = repo の外など
    if done.returncode != 0:
        return files
    ignored = set(filter(None, done.stdout.split("\0")))
    return [p for p, name in zip(files, names) if name not in ignored]


def collect(argv: list[str]) -> tuple[list[Path], bool]:
    strict = "--strict" in argv
    argv = [a for a in argv if a != "--strict"]
    if argv and argv[0] == "--plugin-dir":
        if len(argv) < 2:
            return [], strict
        d = Path(argv[1])
        if not d.is_dir():
            return [], strict
        files = sorted(p for p in d.glob("**/*") if p.suffix in (".md", ".json"))
        return drop_git_ignored(files, d), strict
    return [Path(p) for p in argv], strict


def main(argv: list[str]) -> int:
    files, strict = collect(argv)
    if not files:
        sys.stderr.write(
            "usage: lint-ssot-duplication.py --plugin-dir <dir> [--strict] | <file>... [--strict]\n"
        )
        return 2

    schemas = [p for p in files if p.suffix == ".json"]
    md_files = [p for p in files if p.suffix == ".md"]

    errors, warns = check_schemas(schemas)
    warns += check_passages(md_files)

    for e in errors:
        sys.stderr.write("ERROR " + e + "\n")
    for w in warns:
        sys.stderr.write("WARN  " + w + "\n")

    if errors or (strict and warns):
        return 1

    summary = f"OK: SSOT 重複チェック通過 (schemas={len(schemas)}, md={len(md_files)}"
    if warns:
        summary += f", warnings={len(warns)} 件は smell。--strict で fail 化"
    summary += ")\n"
    sys.stdout.write(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
