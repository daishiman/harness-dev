#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: pre-publish-schema-validate
# purpose: 公開ツールの呼び出し前に intake.json と改訂候補の形式を検査する
# inputs: 標準入力のフック payload、公開候補、同じ出力先の関連成果物
# outputs: 終了コードと検査の診断
# contexts: [C]
# network: false
# write-scope: none
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""pre-publish-schema-validate.py

PreToolUse Bash hook: intake_publish_pipeline.py / publish_notion_page.py / render_notion_page.py
の起動コマンドから intake.json を抽出し、scripts/validate_intake_schema.py で検証する
(v2 は intake.schema.json、公開写しは run-intake-finalize の出力スキーマと notion_target の契約)。

コマンド文字列に対象 script の名前があれば発火するので、外部変更 guard の preview・execute
(`--command-json '<JSON argv>'`) にも発火する。

設計方針 (LS-01/LS-10/MD-01/SS-03 対応):
  - Python stdlib のみ。schema 検証は scripts/validate_intake_schema.py に任せ、bash 委譲しない (.sh 廃止)。
  - intake のパスは 2 つの形から取り出す。
    1. JSON の argv (`["python3", ".../intake_publish_pipeline.py", "--intake", "<path>", ...]`):
       shlex で分けた token のうち `[` で始まり、対象 script を要素に持つ文字列の list を読む。
       要素の区切りが `", "` でも `","` でもよい。
    2. 空白で区切った従来の形: --intake / --intake-file / absolute path / output/<hint>/ の regex。
    1 で --intake が見つからなければ 2 に落ちる。
  - 相対パスは hook の cwd を基準に解決する。
  - fail-closed: --intake を宣言したのにパスを取り出せない・ファイルが無い・JSON の値が展開前の
    変数 (`$` やバッククォート) のときは block する。
  - JSON argv の --intake が intake.json 以外を指してよいのは、`--intake-sha256 <64 桁の 16 進>` が
    付いた run-intake-revise の改訂候補だけ。context の改訂候補 `context-revision-<rev>.json` は
    intake.json の形ではないので検証せず通し、stderr に注記を出す (bytes の照合は公開処理が行う)。
    公開写しの改訂候補 `intake-revision-<rev>.json` は intake.json と同じ形なので、intake.json と同じく
    検証する。それ以外のファイル名は block する。

Hook input (stdin): {"tool_input": {"command": "..."}, "cwd": "..."}
Exit codes:
  0  pass-through (検証対象外 or PASS)
  2  block publish (schema FAIL・パスを取り出せない・ファイル不在)
  3  environment error (validator / schema 不在)
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path

PLUGIN_ROOT = Path(os.environ.get("CLAUDE_PLUGIN_ROOT", Path(__file__).resolve().parent.parent))
VALIDATOR = PLUGIN_ROOT / "scripts" / "validate_intake_schema.py"

TARGET_COMMANDS = (
    "intake_publish_pipeline.py",
    "publish_notion_page.py",
    "render_notion_page.py",
)

INTAKE_PATH_PATTERNS = (
    re.compile(r"--intake(?:-file)?[= ]([^\s]+intake\.json)"),
    re.compile(r"(/[^\s]+intake\.json)"),
    re.compile(r"(output/[^\s]+/intake\.json)"),
    re.compile(r"(fixtures/[^\s]+/intake\.json)"),
)


INTAKE_FLAGS = ("--intake", "--intake-file")
REVISION_CANDIDATE = re.compile(r"context-revision-\d+\.json")  # run-intake-revise の context の改訂候補
PUBLICATION_REVISION_CANDIDATE = re.compile(r"intake-revision-\d+\.json")  # 公開写しの改訂候補
SHA256_HEX = re.compile(r"[0-9a-f]{64}")
_NOT_FOUND = object()


def _extract_intake_path(command: str) -> str | None:
    for pat in INTAKE_PATH_PATTERNS:
        m = pat.search(command)
        if m:
            return m.group(1)
    return None


def _json_argv(command: str) -> list | None:
    """コマンドの中の、対象 script を要素に持つ JSON argv を返す。無ければ None。"""
    try:
        tokens = shlex.split(command)
    except ValueError:
        return None  # quote が閉じていないコマンドは regex の経路へ落とす
    for token in tokens:
        if token.startswith("--") and "=[" in token:
            token = token.split("=", 1)[1]  # --command-json='[...]' の形
        if not token.startswith("["):
            continue
        try:
            argv = json.loads(token)
        except json.JSONDecodeError:
            continue
        if isinstance(argv, list) and any(
            isinstance(a, str) and any(t in a for t in TARGET_COMMANDS) for a in argv
        ):
            return argv
    return None


def _flag_value(argv: list, flags: tuple[str, ...]) -> object:
    """argv の flag の値を返す。flag が無ければ _NOT_FOUND。

    値が無い (末尾の flag) ときと文字列でないときは None を返し、呼び出し側で block させる。
    """
    for i, item in enumerate(argv):
        if not isinstance(item, str):
            continue
        if item in flags:
            value = argv[i + 1] if i + 1 < len(argv) else None
            return value if isinstance(value, str) and value else None
        for flag in flags:
            if item.startswith(flag + "="):
                return item[len(flag) + 1:] or None
    return _NOT_FOUND


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return 0  # 不明 payload は pass-through (hook 自体の故障防止)

    command = payload.get("tool_input", {}).get("command", "")
    cwd = Path(payload.get("cwd") or os.getcwd()).resolve()
    if not any(t in command for t in TARGET_COMMANDS):
        return 0

    argv = _json_argv(command)
    json_value = _flag_value(argv, INTAKE_FLAGS) if argv is not None else _NOT_FOUND
    if json_value is not _NOT_FOUND:
        if not isinstance(json_value, str) or "$" in json_value or "`" in json_value:
            print(
                "BLOCK: --intake in the JSON argv has no literal path "
                f"({json_value!r}); write the resolved path, the JSON argv is not expanded by a shell.",
                file=sys.stderr,
            )
            return 2
        name = Path(json_value).name
        if name != "intake.json":
            # intake.json 以外を受けるのは、Gate R で承認した改訂候補 (--intake-sha256 付き) だけ。
            # 公開処理は --intake-sha256 と bytes が合わない入力を拒むので、承認の照合はそちらに任せる。
            sha256 = _flag_value(argv, ("--intake-sha256",))
            approved = isinstance(sha256, str) and SHA256_HEX.fullmatch(sha256) is not None
            if REVISION_CANDIDATE.fullmatch(name) and approved:
                print(
                    f"NOTE: --intake points to the revision candidate {json_value}, not an intake.json; "
                    "intake.schema.json validation does not apply (the pipeline checks --intake-sha256).",
                    file=sys.stderr,
                )
                return 0
            if not (PUBLICATION_REVISION_CANDIDATE.fullmatch(name) and approved):
                print(
                    f"BLOCK: --intake in the JSON argv points to {json_value}. Only intake.json is accepted, "
                    "besides context-revision-<rev>.json or intake-revision-<rev>.json with --intake-sha256 <64 hex>.",
                    file=sys.stderr,
                )
                return 2
            # intake-revision-<rev>.json は公開写しと同じ形なので、下で intake.json と同じく検証する。
        intake_path_str: str | None = json_value
        declares_intake = True
    else:
        # publish 経路の本体 (publish_notion_page.py / pipeline) は intake.json を --intake で必須に取る。
        # render_notion_page.py は --ctx で context を取り intake.json 検証対象でないため、
        # --intake フラグの有無で「検証対象か」を判別する (無関係な Bash を巻き込まない配慮)。
        declares_intake = re.search(r"--intake(?:-file)?[= ]", command) is not None
        intake_path_str = _extract_intake_path(command)

    if not intake_path_str:
        if declares_intake:
            # 検証対象 (--intake 宣言あり) なのにパスを抽出できない = fail-open 化を防ぐため block。
            print(
                "BLOCK: --intake declared but intake.json path not extractable; "
                "schema validation cannot be skipped silently.",
                file=sys.stderr,
            )
            return 2
        return 0  # --intake を取らない経路 (render --ctx 等) は検証対象外で pass-through

    intake_path = Path(intake_path_str)
    if not intake_path.is_absolute():
        intake_path = (cwd / intake_path).resolve()

    if not intake_path.exists():
        # 検証対象として明示されたファイルが存在しない = 素通りさせず block (fail-closed)。
        print(f"BLOCK: intake.json declared for publish but not found at {intake_path}",
              file=sys.stderr)
        return 2

    if not VALIDATOR.exists():
        print(f"ERROR: validator missing at {VALIDATOR}", file=sys.stderr)
        return 3

    import subprocess

    rc = subprocess.call(
        [sys.executable, str(VALIDATOR), str(intake_path)],
        stdout=sys.stderr,  # PASS/FAIL ログは stderr へ寄せて Claude Code の表示と整合
        stderr=sys.stderr,
    )

    if rc == 0:
        return 0
    if rc == 3:
        print(f"ENV: schema validator environment error rc={rc}", file=sys.stderr)
        return 3
    print(f"BLOCK: intake contract validation failed for {intake_path}", file=sys.stderr)
    return 2  # PreToolUse の block 用 exit code


if __name__ == "__main__":
    sys.exit(main())
