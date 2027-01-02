# /// script
# name: knowledge-input
# purpose: 知識資産の UTF-8 読込と Markdown の見出し・節の規則、記録と参照に書く project からの相対パスの正規形、knowledge_ref の実在ゲートが判定に読む資産の集合を 1 か所に置き、参照の検査・カードの深度検査・章の生成と生成証跡の照合が同じ判定をする。
# inputs:
#   - Python API: knowledge_text / read_knowledge_text / markdown_headings / markdown_sections / markdown_title / project_relative_problem / KNOWLEDGE_REF_GATE_ASSETS
# outputs:
#   - 見出しの match、節の本文、文書の題名、相対パスが正規形から外れる理由、ゲートの判定資産の一覧 (import 先へ返すだけ)
# requires-python: ">=3.10"
# dependencies: []
# contexts: [C, E]
# network: false
# write-scope: none
# ///
"""知識資産の UTF-8 読込と Markdown 見出しの共通規則。

参照の検査 (validate-design-knowledge-refs.py と、それを読み込む apply-spec-transition.py)、
カードの深度検査 (validate-knowledge-cards.py)、章の生成 (compile-spec-doc.py) は、見出しと節を
ここの規則だけで決める。規則を写すと、検査が通した参照の節を章が描かない、あるいは検査が
拒んだ節を章が描く、という食い違いが起きる。

生成証跡に記録するパスと knowledge_ref に書くパスの形も、ここの project_relative_problem だけで決める
(compile の記録の照合、validator の参照の照合、hook と receipt が compile を通して使う照合)。

knowledge_ref の実在ゲートが判定に読む資産の集合も、ここの KNOWLEDGE_REF_GATE_ASSETS だけで決める
(ゲートが digest を返す範囲と、compile がそれを照らす範囲を同じデータから取る)。
"""
from __future__ import annotations

import re
from pathlib import Path, PurePosixPath


# 見出し記号の後は、改行を除く空白 (半角空白、タブ、全角空白、NBSP など) で区切る。
# 区切りは改行をまたがないので、`##` だけの行は見出しにならず、次の行を見出しの本文にもしない。
# 本文が空白だけの行も見出しにしない。本文の前後の空白は group(2) に含めない。
MARKDOWN_HEADING = re.compile(r"^(#{1,6})[^\S\r\n]+(\S[^\r\n]*?)[^\S\n]*$", re.MULTILINE)


def knowledge_text(data: bytes) -> str:
    """知識資産の bytes を、UTF-8 BOM と改行 (CRLF / CR → LF) を正規化した文字列にする。

    bytes から作るのは、読んだ bytes の digest と判定に使う文字列を同じ 1 回の読込から得るため
    (validate-design-knowledge-refs.py は判定した bytes の digest を compile へ返す)。
    """
    return data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")


def resolve_knowledge_path(raw_path: str, repo_root: Path, plugin_root: Path) -> Path | None:
    """project の参照名を優先し、配布時の正規の prefix に限り install 先を引く。"""
    target = repo_root / raw_path
    if target.is_file():
        return target.resolve()
    parts = PurePosixPath(raw_path).parts
    if parts[:2] == ("plugins", "system-spec-harness"):
        fallback = plugin_root.joinpath(*parts[2:])
        if fallback.is_file():
            return fallback.resolve()
    return None


def read_knowledge_text(path: Path) -> str:
    """UTF-8 BOM と改行を正規化して知識資産を読む (knowledge_text と同じ規則)。"""
    return knowledge_text(path.read_bytes())


def markdown_headings(text: str):
    """見出しのレベル、本文、位置を持つ match を行順に返す。"""
    return MARKDOWN_HEADING.finditer(text)


def markdown_sections(text: str, marks: str = "##") -> dict[str, str]:
    """marks のレベルの見出しごとに、次の同じレベルの見出しまでの本文を返す。"""
    matches = [match for match in markdown_headings(text) if match.group(1) == marks]
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        sections[match.group(2)] = text[match.end() : end].strip()
    return sections


# drive 名 (`C:`・`c:`)。Windows では、続く区切りの有無に依らず root からのパスになる。
_DRIVE = re.compile(r"[A-Za-z]:")


def project_relative_problem(value: object) -> str | None:
    """project からの相対パスの正規形から外れる理由を返す。正規形なら None。

    正規形は、空でない POSIX の相対パスで、`/` で区切った各部分が空でも `.` でも `..` でもないもの
    (先頭・末尾の `/` と `//` を含まない)。先頭に `~` と drive 名を置かず、`\\` と NUL を含まない
    (`\\` は Windows の区切りなので、`\\\\server\\share` などの UNC も外れる)。

    `./x` や `x/` は正規化せずに拒む。記録したパスと参照に書いたパスは字面のまま比べ、照らし、
    resolve し直すので、同じ file に複数の書き方を許すと、比べる空間が書き方の数だけ分かれる。
    """
    if not isinstance(value, str) or not value:
        return "空でない文字列にする"
    if "\0" in value:
        return "NUL を含む"
    if "\\" in value:
        return "`\\` を含む (Windows では区切りになり、OS によって行き先が変わる)"
    if value.startswith("~"):
        return "`~` で始まる (home を指す書き方)"
    if _DRIVE.match(value):
        return "drive 名で始まる"
    parts = value.split("/")
    if parts[0] == "":
        return "`/` で始まる (絶対パス)"
    if any(part in {"", ".", ".."} for part in parts):
        return "空の区切り・`.`・`..` を含む (`./x`・`x/`・`x//y` も外れる。正規形で書く)"
    return None


# knowledge_ref の実在ゲート (validate-design-knowledge-refs.py) が判定のために読む plugin の資産の全部
# (plugin root からの相対パス)。ゲートはここに無い plugin のファイルを判定に読まず、ここにある全部の
# SHA-256 を判定結果と一緒に返す。compile は自分も読んだ資産について、描画と版に使った中身と照らす。
# 参照先として読む文書 (C04 card や project の文書) は、参照ごとの digest で別に返すので、ここに置かない。
KNOWLEDGE_REF_GATE_ASSETS = (
    "scripts/validate-design-knowledge-refs.py",
    "scripts/_knowledge_input.py",
    "scripts/validate-knowledge-graph.py",
    "skills/ref-system-design-knowledge/references/knowledge-catalog.json",
)


def markdown_title(text: str) -> str | None:
    """最初の `#` 見出しの本文。無ければ None。"""
    return next((match.group(2) for match in markdown_headings(text) if match.group(1) == "#"), None)
