#!/usr/bin/env python3
# /// script
# name: extract-script-launch-references
# purpose: プラグインの起動設定から実在する Python とシェルの起動先を求める
# inputs: プラグインツリーの manifest、フック、MCP、LSP、monitor、statusLine、workflow、成果物配布設定、実行欄のある Markdown、bin と参照先のスクリプト
# outputs: 起動先のパスと、静的に解決できない起動の診断を呼び出し元に返す
# requires-python: ">=3.10"
# dependencies: []
# contexts: [C]
# network: false
# write-scope: none
# ///
"""起動先だけを静的に解決する。設定中のコマンドは実行しない。"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import posixpath
import re
import stat
import string
import subprocess
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path


ROOT_EXPANSION = re.compile(
    r"^(?P<fallback>(?:\$\{(?:SRG_ROOT|SSH_ROOT|HC_ROOT|HB_ROOT|PLUGIN_ROOT):-)*)"
    r"\$(?P<brace>\{)?(?:CLAUDE_)?PLUGIN_ROOT(?P<required>:[?][^{}]*)?(?P<end>\}*)(?=/|$)"
)
PYTHON = re.compile(r"python(?:[23](?:\.\d+)?)?$")
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
SHELL_SUFFIXES = frozenset(f".{name}" for name in SHELLS)
SCRIPT_SUFFIXES = tuple(sorted(SHELL_SUFFIXES | {".py"}))
# シェルの代入・引用・置換を保ったまま、コマンド境界を求める。
OPERATORS = re.compile(r";;&|;;|;&|&&|\|\||<<<|<<-?|>>|<&|>&|[;&|()<>\n]")
SEPARATORS = {";", "&&", "||", "|", "&", "\n", ";;", ";&", ";;&"}
REDIRECTS = {"<", ">", ">>", "<<", "<<-", "<<<", "<&", ">&"}
LITERAL_DOLLAR = "\x01"
# 起動の指示として読む文書。拡張子は大文字小文字を区別しない。prompts の下は拡張子によらず読む。
DOCUMENT_SUFFIXES = frozenset({".md", ".markdown"})
DOCUMENT_DIRECTORIES = {"prompts": "プロンプトの本文。拡張子によらず指示として読む"}
# 人が読む文書は、拡張子を除いた名前で除く。大文字小文字は区別しない。
DOCUMENT_EXCLUSIONS = {
    "readme": "人が読む概要",
    "changelog": "人が読む変更履歴",
    "license": "ライセンス本文",
}
# 試験の dir は、プラグインのルートの直下か component の dir の直下にあるときだけ除く。
# skills/tests/ のように component の名前に当たる位置の tests は、試験の dir ではない。
TEST_DIRECTORIES = (("tests",), ("skills", "*", "tests"), ("scripts", "tests"), ("hooks", "tests"))
TEST_DIRECTORY_REASON = "試験データ"
# 起動の指示として読まれないと言える文書。プラグインの dir からのパスと理由を 1 か所に置く。
INERT_DOCUMENTS = {
    "harness-creator/skills/ref-yaml-spec-fetcher/references/yaml-spec-cache.md":
        "公式文書の写し。リポジトリの scripts/build-yaml-spec-cache.py が取得して書く本文で、起動の指示として読まれない",
    "harness-creator/skills/ref-yaml-spec-fetcher/references/spec-diff-history.md":
        "公式文書の写しの週ごとの差分。.github/workflows/update-yaml-spec.yml が書く本文で、起動の指示として読まれない",
}
# spec-diff-history.md の 1 件の記録。update-yaml-spec.yml が書く形 (見出し、定型の文、diff の囲み) だけを生成物と認める。
# 差分の行は +、-、空白、@ などで始まるので、行頭の ``` は囲みの閉じだけに現れる。
HISTORY_ENTRY = re.compile(r"## \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\n\n"
                           r"(?:実仕様ページに変更を検知。\n\n```diff\n(?:(?!```)[^\n]*\n)*```\n\n|変更なし確認。\n\n)")
MARKDOWN_PREFIX = re.compile(r"^(?:\s*(?:>\s*|[-*+]\s+|\d+[.)]\s+|\$\s+))+")
BACKTICK_RUN = re.compile(r"`+")
# Markdown の強調の印。_ は語の中 (snake_case) では強調にならないので、前後が英数字でないものだけを剥がす。
# * は語の中でも強調になるが、閉じの印の前が空白なら閉じない (*.py and *.sh は強調でない)。
EMPHASIS = re.compile(r"(?<![\w\\])(?P<u>_{1,3})(?![\s_]).*?(?<![\s_\\])(?P=u)(?!\w)"
                      r"|(?<![\\*])(?P<s>\*{1,3})(?![\s*]).*?(?<![\s*\\])(?P=s)(?!\*)")
SHELL_FENCES = {"sh", "bash", "zsh", "shell", "shellscript", "console", "terminal", ""}
DIFF_FENCES = {"diff", "patch"}
# 囲みの中で剥がすのは、囲みを開いた行と同じ深さの blockquote の印と、シェルの囲みの行頭の $ だけ。
# 囲みの中の > はリダイレクト、- や 1. はコマンドの語なので、Markdown の印として剥がさない。
BLOCKQUOTE = re.compile(r"[ \t]*>[ \t]?")
SHELL_PROMPT = re.compile(r"\$[ \t]+")
# 地の文のラベル (検証: …)。後ろをシェルの囲みと同じ規則で読む。ラベルは空白・コロン・引用・括弧を含まない 1 語。
# {"command": …} のような JSON のキーはラベルでなく、値の中の起動は地の文の規則で拾う。
LABEL = re.compile(r"(?P<label>[^\s:：`'\"{}\[\]()<>|]+)(?::[ \t]+|：[ \t]*)(?=\S)")
SCRIPT_DIR = re.compile(r"""\$\(dirname\s+(?:--\s+)?["']?(?:\$0|\$\{BASH_SOURCE\[0\]\})["']?\)""")
SUFFIX_PATTERN = "|".join(re.escape(suffix) for suffix in SCRIPT_SUFFIXES)
REF_HINT = re.compile(rf"(?:{SUFFIX_PATTERN})\b|(?:^|\s)-[A-Za-z]*m(?:\s+|[\w.])|PLUGIN_ROOT", re.ASCII)
# 説明用の置き換え記号。<skill-dir> も <SKILL.md のディレクトリ> も同じ扱いにする。
# プラグインのスクリプトのパスに < と > は現れず、引用の外の < はリダイレクトなので、
# 1 行の中で閉じた <…> は空白を含んでも置き換え記号と読む。
PLACEHOLDER = re.compile(r"<[^<>\n]+>")
# 先頭の語がコマンド名の形でない区画。${…} と $(…) を除いたあとにこの文字があれば、区画の中の起動を探す。
# コマンド名の形でない語。記号のほか、ASCII の外の文字 (図の │ ├── → や日本語) を含む語はコマンド名でない。
NOT_COMMAND_NAME = re.compile(r"[:{\[!=]|[^\x00-\x7f]")
EXPANSIONS = re.compile(r"\$\{[^{}]*\}|\$\([^()]*\)")
# 文書の中で、解釈系の語もルート変数も付かないファイル名を言及として読む文脈。
#   line: 囲みの外の地の文。後ろの語は文の続きなので、引数や ./・../・plugins/ があっても言及。
#   inline: 行内コード。後ろの語はそのコマンドの引数なので、パスの形 (/ を含むか . で始まる) に引数が続けば
#           起動として読む。名前だけのものと / の無い名前は言及。地の文の中で、別の所に書いた起動を名前で呼んでいる。
#   "": シェルの囲み。引数が無く / も ./ も無い名前だけを言及とする。それ以外は起動として読む。
MENTION_CONTEXTS = {"line": "地の文", "inline": "行内コード", "": "シェルの囲み"}
# 文書の面ごとの読み方。(言及の文脈、説明の文書か)。網は言及の文脈が空でない面を地の文の語の規則で読む。
#   fence: シェルの囲み。diff・patch の囲みも、行頭の差分の印を剥がしたあと元の言語の面として読む。
#   label: ラベル付きの地の文の、ラベルより後ろ。囲みと同じに読む。
#   inline: 行内コード。line: 囲みの外の地の文。injection: !` … ` と行頭の ! の注入。実行されるので説明ではない。
SURFACES = {
    "fence": ("", True),
    "label": ("", True),
    "inline": ("inline", True),
    "line": ("line", True),
    "injection": ("", False),
}

# 起動の形をした参照の網。解析器の分類とは独立に、語の並びだけで数える。
# (i) 解釈系の語のあと、選択肢をはさんで続く起動先。(ii) ルート変数付きのスクリプトがコマンドの位置にあるもの。
SOURCE_COMMANDS = {".", "source"}
# 文書の語に入る文字は、POSIX の portable filename character set (ASCII の英字・数字、
# ピリオド、ハイフン、下線) と、パスの /、展開の $、代入や選択肢の = だけ。
# それ以外の文字は、Unicode の区分によらず境界にする。日本語の文字 (区分 L) も境界なので、
# 「ここでpython3 x.py」の「ここで」は語に入らず、python3 がコマンドの位置に立つ。
# 展開の内部と引用された文字はシェル規則に従う。
PROSE_WORD_CLASSES = {"alpha": frozenset(string.ascii_letters), "digit": frozenset(string.digits)}
PROSE_WORD_CHARACTERS = frozenset("._-/$=")
WORD_QUOTES = frozenset({"'", '"'})
# POSIX の引用とエスケープ。None は任意の次の文字。単一引用中にはエスケープがない。
WORD_ESCAPES = {"\\": {"": None, '"': frozenset('\n"\\$`')}}
SWEEP_FORMS = {
    "python": "解釈系のファイル引数または -m",
    "shell": "シェルのファイル引数",
    "uv": "uv run のローカルファイル",
    "pipx": "pipx run のローカルファイル",
    "uvx": "uvx のローカルファイル",
    "direct": "コマンド位置のルート変数付きファイル",
    "eval": "eval が展開する静的コマンド",
}
SHELL_VALUE_OPTIONS = {"-o", "-O", "--rcfile", "--init-file"}
# 起動先の語がある行の目印。網はこの行と、行継続でそこへつながる行だけを読む。
TARGET_HINT = re.compile(rf"{SUFFIX_PATTERN}|-[A-Za-z]*m")
ROOT_FALLBACK = re.compile(r"\$\{(?:CLAUDE_)?PLUGIN_ROOT:-[^{}$]*\}(?=/|$)")
# 網はスクリプトを指すパスの語をコマンドの位置によらずすべて拾う。解析器は区画ごとに、その中の語が
# 起動でない理由を次の規則名で返す。規則名の無い区画の語で、起動としても記録されていないものは未解決。
# 規則はこの表だけに置き、試験は各要素を外した変異がどれも case で落ちることを確かめる。
NOT_LAUNCH_RULES = {
    "comment": "シェルの注釈の中の語",
    "heredoc": "ヒアドキュメントの本文の語",
    "control": "代入またはシェルの制御構文の中の語",
    "cd": "作業ディレクトリの移動先",
    "builtin": "起動先のないシェル組み込みの引数",
    "mention": "説明文中のファイル名または相対参照",
    "not-command-name": "コマンド名の形でない語で始まる区画の語",
    "argument": "起動先またはその解釈系・前置きに渡す引数",
    "unresolved": "解析器が未解決として記録した区画の中の語",
    "line": "囲みの外の地の文の語",
    "command": "引数をデータとして読むコマンド (NOT_LAUNCH_COMMANDS) の引数",
}
# 引数のファイルを実行せず、データとして読むコマンド。規則名は command:<名前>。
NOT_LAUNCH_COMMANDS = {"node", "nodejs", "npx", "cat", "rg", "grep", "git", "sed", "awk"}
PATH_UNEXPLAINED = "網が拾ったパスの語を、解析器が起動とも起動でないとも説明できません"
RECOVERY_REASONS = {
    "excluded": "解析器が対象外にした区画の中の起動",
    "unresolved": "解析器が起動先を決められなかった区画の中の起動",
    "resolved": "解析器が別の起動先として読んだ区画の中の起動",
    "": "解析器が読まなかった行の起動",
}

BUILTINS = {"set", "export", "echo", "printf", "true", "false", "exit", ":", "return",
            "local", "declare", "unset", "shift", "read", "test", "[", "[[", "pwd", "break", "continue"}
@dataclass(frozen=True)
class Wrapper:
    values: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()
    arguments: tuple[str, ...] = ()
    cwd_options: tuple[str, ...] = ()
    queries: tuple[str, ...] = ()


# コマンド位置を進める前置き構文。網の字句列と解析器の構文の両方から参照する。
COMMAND_POSITION = {
    "assignments": {"name=value": re.compile(r"[A-Za-z_][A-Za-z_0-9]*=")},
    "controls": dict.fromkeys(("if", "then", "elif", "else", "while", "until", "do", "{", "!"), "skip")
    | dict.fromkeys(("fi", "done", "esac", "}", "for", "select", "case", "function"), "stop"),
    "wrappers": {
        "env": Wrapper(("-u", "--unset", "-C", "--chdir"), ("-i", "--ignore-environment", "-0", "--null"),
                       cwd_options=("-C", "--chdir")),
        "exec": Wrapper(("-a",), ("-c", "-l")),
        "command": Wrapper(flags=("-p",), queries=("-v", "-V")),
        "time": Wrapper(("-f", "--format", "-o", "--output"), ("-p", "-v", "--verbose", "-a", "--append")),
        "nice": Wrapper(("-n", "--adjustment")),
        "nohup": Wrapper(),
        "timeout": Wrapper(("-k", "--kill-after", "-s", "--signal"),
                           ("--foreground", "--preserve-status", "-v", "--verbose"), ("時間",)),
    },
}
PIPX_VALUES = {"--python", "--spec", "--pip-args", "--index-url"}
UV_VALUES = {"--with", "--with-editable", "--with-requirements", "--project", "--directory", "--python",
             "-p", "--index", "--default-index", "--index-url", "--extra-index-url", "--env-file",
             "--isolated-with", "--extra", "--group", "--no-group", "--package", "--config-file", "--cache-dir"}
UV_FLAGS = {"--script", "-s", "--isolated", "--no-project", "--no-sync", "--frozen", "--locked",
            "--offline", "--quiet", "-q", "-v", "--verbose", "--no-cache", "--all-extras", "--all-groups",
            "--no-default-groups", "--no-dev", "--dev"}
PYTHON_VALUES = {"c", "m", "W", "X"}
PYTHON_FLAGS = set("bBdEhiIOPqRsSuvVx?")
PYTHON_LONG_FLAGS = {"--help", "--help-env", "--help-xoptions", "--help-all", "--version"}


@dataclass(frozen=True)
class Word:
    text: str
    start: int
    end: int
    operator: bool = False
    substitutions: tuple[tuple[int, int], ...] = ()
    quoted: bool = False
    error: str = ""
    offsets: tuple[int, ...] = ()

    def view(self, source):
        return source.project(self.text, self.offsets or range(self.start, self.end))


def escaped_character(source, index, quote=""):
    modes = WORD_ESCAPES.get(source[index])
    if modes is None or quote not in modes or index + 1 == len(source):
        return None
    after = source[index + 1]
    allowed = modes[quote]
    return after if allowed is None or after in allowed else None


def substitution_end(source: str, start: int, closer: str) -> int:
    """置換の中は外側の二重引用符とは独立した引用状態を持つ。"""
    quote = ""
    depth = 0
    cases = []
    command_start = True
    index = start
    while index < len(source):
        char = source[index]
        if escaped_character(source, index, quote) is not None:
            index += 2
            continue
        if not quote and closer == ")" and cases and cases[-1] == "pattern":
            if char == ")":
                cases[-1] = "body"
                command_start = True
                index += 1
                continue
            if char == "(":
                index += 1
                continue
        if char == closer and (not quote or closer == "`" and quote != "'") and not depth and not cases:
            return index
        if char == quote:
            quote = ""
        elif not quote and char in WORD_QUOTES:
            quote = char
        elif quote != "'" and source.startswith("$(", index):
            index = substitution_end(source, index + 2, ")") + 1
            continue
        elif quote != "'" and char == "`":
            index = substitution_end(source, index + 1, "`") + 1
            continue
        elif not quote and closer == ")":
            operator = OPERATORS.match(source, index)
            if operator:
                control = operator[0]
                if control in {";;", ";&", ";;&"} and cases:
                    cases[-1] = "pattern"
                if char in "()":
                    depth += 1 if char == "(" else -1
                command_start = control in SEPARATORS or control == "("
                index = operator.end()
                continue
            keyword = re.match(r"[A-Za-z_][A-Za-z_0-9]*", source[index:]) if char.isascii() else None
            if keyword and (index == start or source[index - 1].isspace() or source[index - 1] in "();&|"):
                word = keyword[0]
                if word == "case" and command_start:
                    cases.append("header")
                elif word == "in" and cases and cases[-1] == "header":
                    cases[-1] = "pattern"
                elif word == "esac" and cases and (command_start or cases[-1] == "pattern"):
                    cases.pop()
                command_start = COMMAND_POSITION["controls"].get(word) == "skip"
                index += len(word)
                continue
            if not char.isspace():
                command_start = False
        index += 1
    raise ValueError("コマンド置換を閉じる記号がありません")


def prose_word_character(char):
    return (char in PROSE_WORD_CHARACTERS or char == LITERAL_DOLLAR
            or any(char in members for members in PROSE_WORD_CLASSES.values()))


def prose_boundary(char):
    return not (prose_word_character(char) or char in WORD_QUOTES or char in WORD_ESCAPES or char == "`")


def read_word(source: str, start: int, *, prose=False) -> Word:
    quote = ""
    quoted = False
    pieces = []
    offsets = []

    def append(text, position):
        pieces.append(text)
        offsets.extend(range(position, position + len(text)))

    substitutions = []
    index = start
    while index < len(source):
        char = source[index]
        if not quote and (char.isspace() or (prose and prose_boundary(char)) or OPERATORS.match(source, index)):
            break
        after = escaped_character(source, index, quote)
        if after is not None:
            if after != "\n":
                append(LITERAL_DOLLAR if after == "$" else after, index + 1)
            index += 2
            quoted = True
            continue
        if char == quote:
            quote = ""
        elif not quote and char in WORD_QUOTES:
            quote = char
            quoted = True
        elif quote != "'" and (source.startswith("$(", index) or char == "`"):
            opening = index + (1 if char == "`" else 2)
            end = substitution_end(source, opening, "`" if char == "`" else ")")
            if source.startswith("$((", index):
                # 算術式そのものはコマンドではない。式の中の置換は別にたどる。
                substitutions.extend(embedded_substitutions(source, opening + 1, end - 1))
            else:
                substitutions.append((opening, end))
            append(source[index:end + 1], index)
            index = end + 1
            continue
        elif char == "$" and quote != "'" and source.startswith("${", index):
            # パラメーター展開中の空白と演算子は語を分割しない。
            end = parameter_end(source, index + 2)
            substitutions.extend(embedded_substitutions(source, index + 2, end))
            append(source[index:end + 1], index)
            index = end + 1
            continue
        else:
            append(LITERAL_DOLLAR if char == "$" and quote == "'" else char, index)
        index += 1
    if quote:
        raise ValueError("引用符を閉じる記号がありません")
    return Word("".join(pieces), start, index, substitutions=tuple(substitutions), quoted=quoted, offsets=tuple(offsets))


def parameter_end(source: str, start: int) -> int:
    depth = 1
    for match in re.finditer(r"\$\{|}", source[start:]):
        depth += 1 if match[0] == "${" else -1
        if not depth:
            return start + match.start()
    raise ValueError("パラメーター展開を閉じる記号がありません")


def embedded_substitutions(source: str, start: int, stop: int):
    # ヒアドキュメントでは単一引用符も本文の文字として扱う。
    index = start
    while index < stop:
        char = source[index]
        if escaped_character(source, index) is not None:
            index += 2
            continue
        if source.startswith("$(", index) or char == "`":
            opening = index + (1 if char == "`" else 2)
            end = substitution_end(source[:stop], opening, "`" if char == "`" else ")")
            yield opening, end
            index = end
        index += 1


def shell_words(source: str):
    index = 0
    heredocs = []
    pending = None
    while index < len(source):
        char = source[index]
        if escaped_character(source, index) == "\n":
            index += 2
        elif char.isspace() and char != "\n":
            index += 1
        elif char == "#":
            end = source.find("\n", index)
            stop = len(source) if end < 0 else end
            yield Word("#", index, stop, operator=True)
            index = stop
        elif match := OPERATORS.match(source, index):
            index = match.end()
            operator = match[0]
            yield Word(operator, match.start(), index, operator=True)
            if operator in {"<<", "<<-"}:
                pending = operator
            if operator == "\n":
                for trim, delimiter in heredocs:
                    start = index
                    for line in source[index:].splitlines(keepends=True):
                        end = index
                        index += len(line)
                        candidate = line.rstrip("\r\n")
                        if (candidate.lstrip("\t") if trim else candidate) == delimiter.text:
                            try:
                                substitutions = () if delimiter.quoted else tuple(embedded_substitutions(source, start, end))
                                yield Word("", start, index, operator=True, substitutions=substitutions)
                            except ValueError as exc:
                                yield Word(source[start:end], start, index, error=str(exc))
                            break
                    else:
                        yield Word(source[start:], start, len(source), error="ヒアドキュメントの終端がありません")
                heredocs.clear()
        else:
            try:
                word = read_word(source, index)
            except (ValueError, RecursionError) as exc:
                end = source.find("\n", index)
                end = len(source) if end < 0 else end
                yield Word(source[index:end], index, end, error=str(exc))
                index = end
                continue
            if pending:
                heredocs.append((pending == "<<-", word))
                pending = None
            yield word
            index = word.end


def command_groups(words):
    group = []
    for word in words:
        if word.operator and word.text not in REDIRECTS:
            if group:
                yield group
                group = []
            if word.text not in SEPARATORS or word.text in {"|", "&", "||"}:
                yield [word]
        else:
            group.append(word)
    if group:
        yield group


def options(args, values, flags):
    """共通の前置きコマンドと uv の選択肢を読み、残りの引数を返す。"""
    index = 0
    consumed = {}
    while index < len(args) and args[index].startswith("-"):
        option, equals, value = args[index].partition("=")
        index += 1
        if option == "--" and not equals:
            break
        if option in values:
            if not equals:
                if index == len(args):
                    raise ValueError(f"{option} の値がありません")
                value = args[index]
                index += 1
            consumed[option] = value
        elif option in flags and not equals:
            consumed[option] = ""
        elif option[1:2] != "-" and option[:2] in values and len(option) > 2:
            # 1 文字の選択肢に値を詰めた形 (-n5、-Cdir)。getopt と同じく、選択肢の後ろの文字をすべて値とする。
            consumed[option[:2]] = option[2:] + equals + value
        else:
            raise ValueError(f"対応していない選択肢 {option}")
    return args[index:], consumed


def command_prefixes(words, shell):
    """各前置きと、続くコマンドの語の位置を返す。"""
    args = [word.text for word in words]
    index = 0
    while index < len(words):
        head = args[index]
        control = COMMAND_POSITION["controls"].get(head) if shell and not words[index].quoted else None
        if control == "stop":
            yield len(words), None, ()
            return
        if control == "skip":
            index += 1
            yield index, None, ()
            continue
        assignment = next((match for rule in COMMAND_POSITION["assignments"].values() if (match := rule.match(head))), None)
        if assignment:
            index += 1
            yield index, (head[:assignment.end() - 1], head[assignment.end():]), ()
            continue
        name = Path(head).name
        wrapper = COMMAND_POSITION["wrappers"].get(name)
        if wrapper is None:
            return
        tail, consumed = options(args[index + 1:], wrapper.values, wrapper.flags + wrapper.queries)
        if any(query in consumed for query in wrapper.queries):
            yield len(words), None, ()
            return
        if len(tail) < len(wrapper.arguments):
            raise ValueError(f"{name} の{'、'.join(wrapper.arguments)}とコマンドがありません")
        index = len(words) - len(tail) + len(wrapper.arguments)
        yield index, None, tuple(consumed[option] for option in wrapper.cwd_options if option in consumed)


def python_args(args):
    index = 0
    while index < len(args):
        arg = args[index]
        index += 1
        if arg in PYTHON_LONG_FLAGS:
            return "info", arg, []
        if arg == "--check-hash-based-pycs":
            if index == len(args):
                raise ValueError(f"{arg} の値がありません")
            index += 1
            continue
        if arg == "--":
            return ("file", args[index], args[index + 1:]) if index < len(args) else ("stdin", "", [])
        if arg == "-" or not arg.startswith("-"):
            return ("stdin" if arg == "-" else "file"), arg, args[index:]
        for offset, flag in enumerate(arg[1:], start=2):
            if flag in PYTHON_VALUES:
                if offset == len(arg) and index == len(args):
                    raise ValueError(f"-{flag} の値がありません")
                value = arg[offset:] or args[index]
                if flag in {"c", "m"}:
                    return flag, value, args[index + (offset == len(arg)):]
                index += offset == len(arg)
                break
            if flag in "hV?":
                return "info", arg, []
            if flag not in PYTHON_FLAGS:
                raise ValueError(f"対応していない Python の選択肢 -{flag}")
    return "stdin", "", []


def decode_json(path: Path):
    try:
        view = View.original(path.read_text(encoding="utf-8"))
        decoder = json.JSONDecoder()
        return position_json_strings(view, decoder)
    except UnicodeError as exc:
        raise ValueError(f"{path}: 設定を UTF-8 として読み取れません") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: 設定の JSON を解析できません ({exc.lineno} 行 {exc.colno} 列。{exc.msg})") from exc


JSON_STRING = re.compile(r'"(?:[^"\\]|\\.)*"', re.DOTALL)
JSON_ESCAPE = re.compile(r'\\(?:u[dD][89aAbB][\da-fA-F]{2}\\u[dD][c-fC-F][\da-fA-F]{2}|u[\da-fA-F]{4}|.)')


class JsonString(str):
    def __new__(cls, view):
        value = super().__new__(cls, view.text)
        value.view = view
        return value


def position_json_strings(view, decoder):
    # json.loads が検証した文法を使い、同じ文字列が繰り返されても別々の原文位置を付ける。
    strings = iter(JSON_STRING.finditer(view.text))

    def take():
        match = next(strings)
        start, end = match.span()
        decoded, _ = decoder.raw_decode(view.text, start)
        positions, ends = [], []
        index = start + 1
        while index < end - 1:
            escape = JSON_ESCAPE.match(view.text, index)
            stop = escape.end() if escape else index + 1
            positions.append(index)
            ends.append(stop)
            index = stop
        return JsonString(View(decoded, view.index, positions, ends))

    # 重複キーを含む設定では、Python の JSON と同じく末尾の値を採用する。
    class Pairs(list):
        pass

    paired = json.loads(view.text, object_pairs_hook=Pairs)
    def attach_pairs(node):
        if isinstance(node, Pairs):
            mapped = {}
            for _key, child in node:
                key = take()
                mapped[key] = attach_pairs(child)
            return mapped
        if isinstance(node, list):
            return [attach_pairs(child) for child in node]
        return take() if isinstance(node, str) else node

    return attach_pairs(paired)


def object_value(value, path: Path) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{path}: 設定が JSON object ではありません")
    return value


def walk_objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_objects(child)


@dataclass(frozen=True)
class DocumentBase:
    """文書の中の相対パスの基準。候補の順と理由は references/script-frontmatter.md に書く。"""
    document: Path
    plugin: Path

    @property
    def directories(self) -> list[Path]:
        # 文書の dir → skill の dir → プラグインのルートの順に試す。
        parts = self.document.parent.relative_to(self.plugin).parts
        skill = [self.plugin.joinpath(*parts[:2])] if parts[:1] == ("skills",) and len(parts) > 1 else []
        return list(dict.fromkeys([self.document.parent, *skill, self.plugin]))

    @property
    def repository(self) -> Path:
        return self.plugin.parent.parent


# 右欄は判断に用いたリポジトリ内の原文、または検査器の方針。
SPEC_CACHE = "plugins/harness-creator/skills/ref-yaml-spec-fetcher/references/yaml-spec-cache.md"
ANTIGRAVITY_BUILDER = "plugins/harness-creator/scripts/build-antigravity-plugin.py"
EXECUTION_CONTRACT = "plugins/skill-intake/references/execution-contract.md"
DECLARED_CWD = re.compile(r"^\s*(?:cwd\s*:\s*(.+?)|\|\s*`?cwd`?\s*\|\s*(.+?)\s*\|)\s*$", re.MULTILINE)
EXECUTION_BASES = {
    "injection": ("runtime", SPEC_CACHE + ":2137-2141"),
    "command-fence": ("runtime", SPEC_CACHE + ":2137-2141"),
    "hook": ("runtime", SPEC_CACHE + ":8796,9113-9114"),
    "server": ("runtime", "起動設定の公式文書に cwd の記述なし。保守的に、実在する候補を全部検査する"),
    "skill-fence": ("runtime", SPEC_CACHE + ":2137-2141,4405"),
    "inline-command": ("runtime", SPEC_CACHE + ":4405,4415-4417"),
    "reference": ("document", "地の文の相対参照の基準は公式文書に記述なし。文書・skill・plugin の基準を調べる"),
    "antigravity-config": ("plugin", ANTIGRAVITY_BUILDER + ":460-468"),
    "manual-cli": ("repository", EXECUTION_CONTRACT + ":17,24-28"),
}


@dataclass(frozen=True)
class RuntimeBase:
    document: Path
    plugin: Path

    @property
    def directories(self):
        return list(dict.fromkeys((self.plugin, self.document.parent)))


def execution_base(surface, source, plugin):
    policy, _evidence = EXECUTION_BASES[surface]
    if policy == "runtime":
        return RuntimeBase(source, plugin)
    if policy == "document":
        return DocumentBase(source, plugin)
    return plugin if policy == "plugin" else plugin.parent.parent


def declared_cwd(text, plugin):
    """文書が cwd として明記した、リポジトリ内の静的な位置を返す。"""
    declarations = set()
    for match in DECLARED_CWD.finditer(text):
        value = (match[1] or match[2]).strip().removeprefix("`").removesuffix("`")
        if value in {"repo root", "repository root", "リポジトリルート", "リポジトリのルート"}:
            declarations.add(plugin.parent.parent)
        elif ROOT_EXPANSION.match(value) or Path(value).is_absolute():
            paths = local_paths(value, plugin, None) or []
            declarations.update(path for path in paths if path.resolve().is_relative_to(plugin.parent.parent.resolve()))
    if len(declarations) == 1:
        return declarations.pop()
    return None


def local_paths(word: str, plugin: Path, base) -> list[Path] | None:
    """静的に決まる候補のパスを、試す順に返す。実行時に決まる語は None。"""
    for fallback in (".", f"plugins/{plugin.name}"):
        word = word.replace(f"${{CLAUDE_PLUGIN_ROOT:-{fallback}}}", "${CLAUDE_PLUGIN_ROOT}")
    match = ROOT_EXPANSION.match(word)
    if match:
        closing = match["fallback"].count(":-") + bool(match["brace"])
        if len(match["end"]) == closing and (not match["required"] or match["brace"]):
            base, word = plugin, word[match.end():].removeprefix("/")
            if not word:
                return [base]
    if not word or any(char in word for char in "$`*?[]{}~"):
        return None
    word = word.replace(LITERAL_DOLLAR, "$")
    path = Path(word)
    if path.is_absolute():
        return [path]
    if isinstance(base, DocumentBase):
        if word.startswith("plugins/"):
            return [base.repository / path]
        if word.startswith(("./", "../")):
            return [base.document.parent / path]
        return [directory / path for directory in base.directories]
    if isinstance(base, RuntimeBase):
        return [directory / path for directory in base.directories]
    return [base / path] if base is not None else None


def local_path(word: str, plugin: Path, base) -> Path | None:
    paths = local_paths(word, plugin, base)
    return None if paths is None else paths[0]


def unknown_relative_base(word, base):
    return (isinstance(base, RuntimeBase) and not Path(word).is_absolute()
            and not (ROOT_EXPANSION.match(word) or ROOT_FALLBACK.match(word)))


def relative_name(path, root):
    return Path(os.path.abspath(path)).relative_to(Path(os.path.abspath(root))).as_posix()


def exists(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def module_file(directory: Path, parts: list[str]) -> Path | None:
    """python -m が directory から読むファイル。通常のパッケージ、モジュール、名前空間パッケージの順。"""
    stem = directory.joinpath(*parts)
    package, file, init = stem / "__main__.py", stem.with_suffix(".py"), stem / "__init__.py"
    if init.is_file():
        return package if package.is_file() else init
    if file.is_file():
        return file
    return package if package.is_file() else None


def reference_key(word: str) -> str:
    return word.replace(LITERAL_DOLLAR, "$")


@lru_cache(maxsize=None)
def interpreter_kind(word: str, after: str = "") -> str:
    """解釈系の語の表。解析器と網の両方が、この 1 か所で python・shell・uv を見分ける。"""
    name = Path(word).name or word
    if PYTHON.fullmatch(name):
        return "python"
    if name in SHELLS or word in SOURCE_COMMANDS:
        return "shell"
    if name in {"uv", "pipx"} and after == "run":
        return name
    if name == "uvx":
        return name
    return ""


def document_launch_hint(text):
    if REF_HINT.search(text):
        return True
    dynamic = re.match(r"""\s*(\S+)\s+['"]?\$""", text)
    return dynamic is not None and interpreter_kind(dynamic[1]) in {"python", "shell"}


@dataclass(frozen=True)
class Shape:
    kind: str
    position: int
    end: int
    key: str


def lexical_words(text, *, prose=True):
    """構文解析とは別に字句を読む。文書の語境界は引用や展開の外に適用する。"""
    index = 0
    comment = False
    while index < len(text):
        if escaped_character(text, index) == "\n":
            index += 2
            continue
        char = text[index]
        operator = OPERATORS.match(text, index)
        if operator or char == "#":
            if char in "#\n":
                comment = char == "#"
            end = operator.end() if operator else index + 1
            yield Word(text[index:end], index, end, operator=True)
            index = end
        elif char.isspace():
            index += 1
        elif (prose or comment) and prose_boundary(char):
            yield Word(char, index, index + 1, operator=True)
            index += 1
        else:
            try:
                word = read_word(text, index, prose=prose or comment)
            except (ValueError, RecursionError):
                # 壊れた引用を有効なコマンド位置にはせず、後続の語は調べる。
                end = re.search(r"\s", text[index:])
                stop = index + end.start() if end else len(text)
                word = Word(text[index:stop], index, stop)
            yield word
            index = word.end


def script_word(word):
    return word.endswith(SCRIPT_SUFFIXES)


def argument_spans(words):
    # 配列や引用された argv 例ではカンマは引数を分ける。
    return [word for word in words if word.text != "," or not word.operator]


def redirected_words(group):
    words = []
    redirect = False
    for word in group:
        if redirect:
            redirect = False
        elif word.operator and word.text in REDIRECTS:
            if words and words[-1].text.isdigit() and words[-1].end == word.start:
                words.pop()
            redirect = True
        else:
            words.append(word)
    return words


def lexical_groups(text, *, prose):
    group = []
    for word in lexical_words(text, prose=prose):
        if word.operator and word.text not in REDIRECTS | {","}:
            if group:
                yield argument_spans(group)
                group = []
        else:
            group.append(word)
    if group:
        yield argument_spans(group)


def launch_target(kind, words):
    """解釈系・ランナーの引数を進め、参照の語と正規化前の値を返す。"""
    args = [reference_key(word.text) for word in words]
    if kind == "python":
        try:
            mode, script, rest = python_args(args)
        except ValueError:
            # 未対応の選択肢も網から落とさない。実行可否の判定は解析器が行う。
            args = [arg for arg in args if not arg.startswith("-")]
            return next(((word, args[0]) for word in words if args and word.text == args[0]), None)
        if mode in {"file", "m"}:
            return words[len(words) - len(rest) - 1], "-m:" + script if mode == "m" else script
        return None
    index = 0
    values = SHELL_VALUE_OPTIONS if kind == "shell" else UV_VALUES if kind in {"uv", "uvx"} else PIPX_VALUES
    while index < len(args) and args[index].startswith("-"):
        option, equals, _ = args[index].partition("=")
        index += 1
        if option == "--":
            break
        if kind == "shell" and not option.startswith("--") and "c" in option:
            return None
        if option in values and not equals:
            index += 1
    return (words[index], args[index]) if index < len(args) else None


def static_eval(words):
    return bool(words) and all(
        not word.substitutions and not re.search(r"\$(?!\{(?:CLAUDE_)?PLUGIN_ROOT[}:]|(?:CLAUDE_)?PLUGIN_ROOT\b)|[`*?]", word.text)
        for word in words
    )


def launch_shapes(text, *, argv=None, prose=True, paths=False):
    """区画の判定とは独立に、引用・代入・リダイレクトを保った語から起動先を数える。

    paths が真なら、起動の形でない位置のスクリプトの拡張子で終わる語も、種類 path として返す。
    """
    view = View.original(text) if isinstance(text, str) else text
    if not TARGET_HINT.search(view.text):
        return []
    shapes = {}

    def add(kind, word, key):
        start, end = view.bounds(word.start, word.end)
        shapes[start, end] = Shape(kind, start, end, key)

    def merge(nested):
        for shape in nested:
            shapes.setdefault((shape.position, shape.end), shape)

    for group in [argv] if argv is not None else lexical_groups(view.text, prose=prose):
        words = redirected_words(group)
        consumed = set()
        command_index = 0
        try:
            for command_index, _, _ in command_prefixes(words, argv is None):
                pass
        except ValueError:
            command_index = len(words)
        for index, word in enumerate(words):
            command = index == command_index
            raw = reference_key(word.text)
            after = reference_key(words[index + 1].text) if index + 1 < len(words) else ""
            kind = interpreter_kind(raw, after)
            if kind in SWEEP_FORMS and (command or raw not in SOURCE_COMMANDS):
                found = launch_target(kind, words[index + (2 if kind in {"uv", "pipx"} else 1):])
                if found:
                    target, key = found
                    if script_word(key) or key.startswith("-m:"):
                        add(kind, target, key)
                        consumed.add(target.start)
            if command and raw == "eval" and static_eval(words[index + 1:]):
                if "eval" in SWEEP_FORMS:
                    nested = view.join([arg.view(view) for arg in words[index + 1:]])
                    merge(launch_shapes(nested.with_text(reference_key(nested.text)), prose=False, paths=paths))
                break
            if (command and "direct" in SWEEP_FORMS and word.start not in consumed
                    and script_word(raw) and (ROOT_EXPANSION.match(raw) or ROOT_FALLBACK.match(raw))):
                add("direct", word, raw)
            for start, end in word.substitutions:
                merge(launch_shapes(view.part(start, end), prose=False, paths=paths))
            # 引用された引数や JSON の値にも、コマンドの例が入る。
            if word.start not in consumed and TARGET_HINT.search(word.text) and any(c.isspace() for c in word.text):
                nested = word.view(view).with_text(raw)
                if prefix := re.match(r"[-\w.]+=", nested.text):
                    nested = nested.part(prefix.end(), len(nested.text))
                if nested.text != view.text:
                    merge(launch_shapes(nested, paths=paths))
        if paths:
            # コマンドの位置によらず、リダイレクト先も含めて、スクリプトを指しうる語をすべて拾う。
            for word in group:
                if word.operator:
                    continue
                prefix = re.match(r"[-\w.]*=", word.text)
                key = reference_key(word.text[prefix.end():] if prefix else word.text)
                if not script_word(key):
                    continue
                if prefix:
                    start, end = word.view(view).bounds(prefix.end(), len(word.text))
                else:
                    start, end = view.bounds(word.start, word.end)
                shapes.setdefault((start, end), Shape("path", start, end, key))
    return sorted(shapes.values(), key=lambda shape: shape.position)


def sweep_shapes(text, *, prose, paths=False):
    """起動先の語のある行を、行継続でつながる前後も含めて読む。"""
    view = View.original(text) if isinstance(text, str) else text
    shapes = []
    for match in re.finditer(r"(?:[^\n]*\\\n)*[^\n]+", view.text):
        if TARGET_HINT.search(match[0]):
            shapes.extend(launch_shapes(view.part(*match.span()), prose=prose, paths=paths))
    return shapes


class LineIndex:
    def __init__(self, text: str, line: int = 1):
        self.breaks = [match.start() for match in re.finditer("\n", text)]
        self.first = line

    def __call__(self, position: int) -> int:
        return self.first + bisect_left(self.breaks, position)

    def point(self, position):
        row = bisect_left(self.breaks, position)
        return self.first + row, position - (self.breaks[row - 1] if row else -1)


@dataclass(frozen=True)
class Segment:
    """面が解析器と網に渡す形。シェルのコマンドの文字列と原文の位置 (view)、基準の候補 (base)、面の種類。"""
    view: "View"
    base: object
    surface: str


@dataclass(frozen=True)
class View:
    """解析用に切り出した文字列と、原文上の各文字の範囲。"""
    text: str
    index: LineIndex
    starts: range | tuple | list
    ends: range | tuple | list

    @classmethod
    def original(cls, text, line=1):
        return cls(text, LineIndex(text, line), range(len(text)), range(1, len(text) + 1))

    def part(self, start, end):
        return View(self.text[start:end], self.index, self.starts[start:end], self.ends[start:end])

    def with_text(self, text):
        assert len(text) == len(self.text)
        return View(text, self.index, self.starts, self.ends)

    def project(self, text, offsets):
        return View(text, self.index, tuple(self.starts[i] for i in offsets), tuple(self.ends[i] for i in offsets))

    def bounds(self, start, end):
        if not self.text:
            return 0, 0
        if start == end:
            offset = self.starts[start] if start < len(self.text) else self.ends[-1]
            return offset, offset
        return self.starts[start], self.ends[end - 1]

    def location(self, start, end):
        row, column = self.index.point(start)
        last, end_column = self.index.point(end)
        return row, column, last, end_column

    def join(self, views, separator=" "):
        parts, starts, ends = [], [], []
        for view in views:
            if parts and separator:
                parts.append(separator)
                starts.append(ends[-1] if ends else 0)
                ends.append(starts[-1])
            parts.append(view.text)
            starts.extend(view.starts)
            ends.extend(view.ends)
        return View("".join(parts), self.index, starts, ends)


def code_spans(view):
    """CommonMark の code span を、正規化した本文と元の範囲で返す。"""
    runs = list(BACKTICK_RUN.finditer(view.text))
    by_size = defaultdict(list)
    for run in runs:
        by_size[len(run[0])].append(run.start())
    end = 0
    for run in runs:
        start = run.start()
        if start < end:
            continue
        before = start - 1
        while before >= 0 and view.text[before] == "\\":
            before -= 1
        start += (start - before - 1) % 2
        size = run.end() - start
        if size == 0:
            continue
        candidates = by_size[size]
        index = bisect_left(candidates, run.end())
        if index == len(candidates):
            continue
        close = candidates[index]
        bang = start > 0 and view.text[start - 1] == "!"
        command = view.part(run.end(), close)
        command = command.with_text(command.text.replace("\n", " "))
        if command.text.startswith(" ") and command.text.endswith(" ") and command.text.strip(" "):
            command = command.part(1, len(command.text) - 1)
        end = close + size
        yield start - bang, end, bang, command


def markdown_prose(view, spans):
    """空白に置換して原文の座標を保ち、行内コードと強調記号を地の文から除く。"""
    text = list(view.text)
    for start, end, _, _ in spans:
        text[start:end] = ("\n" if char == "\n" else " " for char in view.text[start:end])
    for match in EMPHASIS.finditer("".join(text)):
        size = len(match["u"] or match["s"])
        text[match.start():match.start() + size] = " " * size
        text[match.end() - size:match.end()] = " " * size
    return view.with_text("".join(text))


def plugin_file(path: Path, plugin: Path, *, config: bool = False) -> Path:
    """字句上とリンク解決後の両方でプラグイン内にあり、通常ファイルであることを確かめる。"""
    absolute = Path(os.path.abspath(path))
    root = plugin.resolve()
    try:
        resolved = absolute.resolve()
    except RuntimeError as exc:
        raise ValueError(f"{path}: シンボリックリンクを解決できません") from exc
    if plugin.is_symlink() or not absolute.is_relative_to(plugin.absolute()) or not resolved.is_relative_to(root):
        raise ValueError(f"{path}: プラグイン内のファイルを指定してください")
    if (config and path.is_symlink()) or not resolved.is_file():
        raise ValueError(f"{path}: 通常ファイルがありません")
    return plugin / resolved.relative_to(root)


def interpreter(path: Path) -> str:
    with path.open("rb") as binary:
        header = binary.readline(256).decode("ascii", errors="replace").strip()
    if not header.startswith("#!"):
        return ""
    return next((Path(word).name for word in header[2:].split() if (
        PYTHON.fullmatch(Path(word).name) or Path(word).name in SHELLS
    )), "")


@dataclass(frozen=True)
class Result:
    status: str
    reason: str
    known: bool = True
    error: bool = False
    # ref は台帳と診断の表示用。網の照合には原文位置だけを用いる。
    ref: str = ""
    word: Word | None = None
    # 区画の中の語が起動でない理由。NOT_LAUNCH_RULES の名前 (command は command:<名前>)。
    rule: str = ""


@dataclass
class Candidate:
    source: Path
    line: int
    origin: str
    result: Result | None = None
    last: int | None = None
    location: tuple[int, int, int, int] | None = None
    reference: str = ""


DEFAULT_BASE = object()
DYNAMIC_COMMANDS = {"xargs", "sudo", "coproc"}
STATUSES = ("resolved", "unresolved", "excluded", "inert")


def repository_files(plugins: Path) -> set[Path]:
    checkout = plugins.parent.resolve()
    command = ["git", "-c", "core.quotepath=false", "-C", str(checkout)]
    env = {**os.environ, "LC_ALL": "C"}
    try:
        top = subprocess.run([*command, "rev-parse", "--show-toplevel"], capture_output=True, check=False, env=env)
    except FileNotFoundError:
        top = None
    if top is not None and top.returncode == 0 and Path(os.fsdecode(top.stdout.rstrip(b"\n"))).resolve() == checkout:
        files = subprocess.run([*command, "ls-files", "-z", "-co", "--exclude-standard", "--", plugins.name],
                               capture_output=True, check=True, env=env)
        paths = (plugins.parent / os.fsdecode(raw) for raw in files.stdout.split(b"\0") if raw)
        return {path for path in paths if path.is_file() or path.is_symlink()}
    if top is not None and top.returncode and not (
        b"not a git repository" in top.stderr or b"not a git directory" in top.stderr
    ):
        raise ValueError(os.fsdecode(top.stderr).strip())
    print("Git の checkout 外のため、ファイルシステムから検査対象を列挙します", file=sys.stderr)
    return {path for path in plugins.rglob("*") if path.is_file() or path.is_symlink()}


def test_directory(relative: Path) -> bool:
    parts = relative.parts[:-1]
    return any(
        len(parts) >= len(pattern) and all(want in {"*", part} for want, part in zip(pattern, parts))
        for pattern in TEST_DIRECTORIES
    )


def reason_kind(reason: str) -> str:
    """理由から、先頭のパス、括弧の中、末尾のパスを除いた種類を返す。件数の要約に使う。"""
    kind = " ".join(reason.replace(LITERAL_DOLLAR, "$").split())
    while (stripped := re.sub(r"\s*\([^()]*\)", "", kind)) != kind:
        kind = stripped
    kind = re.sub(r"^.+?: ", "", kind)
    return re.sub(r" \S*[/.]\S*$", "", kind).strip()


class LaunchScan:
    local_file = staticmethod(plugin_file)
    reason_kind = staticmethod(reason_kind)
    test_directory = staticmethod(test_directory)

    def __init__(self, plugins: Path, validator: dict, retired_target, inventory=None, *, outside):
        self.plugins = plugins
        # 検査の母集団から外す位置か。定義は linter の _outside_population に 1 つだけ置き、ここでは受け取る。
        self.outside = outside
        self.validator = validator
        self.inventory = repository_files(plugins) if inventory is None else inventory
        self.files_by_name = defaultdict(list)
        for path in sorted(self.inventory):
            self.files_by_name[path.name].append(path)
        self.generated = set()
        self.contexts = defaultdict(list)
        self.retired_target = retired_target
        self.targets: set[Path] = set()
        self.direct: set[Path] = set()
        # 起動先に指された、実在するのに Git が無視するファイル。linter が違反にする。
        self.ignored: set[Path] = set()
        self.shells: set[Path] = set()
        self.configs: set[tuple[Path, str]] = set()
        self.documents: set[Path] = set()
        self.candidates: list[Candidate] = []
        self.discovered: Counter[Path] = Counter()
        # 網の結果。shapes は文書ごとの、起動の形をした参照がある行。
        self.shapes: defaultdict[Path, set[int]] = defaultdict(set)
        self.swept = set()
        self.sweep_total = 0
        self.sweep_matched = 0
        self.recovered: Counter[str] = Counter()
        # パスの語の網。explained は文書ごとの (始め, 終わり, 規則名) で、解析器が区画ごとに記録する。
        self.explained: defaultdict[Path, list] = defaultdict(list)
        self.path_total = 0
        self.path_launch = 0
        self.path_explained: Counter[str] = Counter()
        self.path_unexplained = 0

    def counts(self):
        """状態ごとの件数を返す。

        候補は記録と同時に数えるので、候補の数と状態ごとの件数の和の一致は作りからいつも成り立つ。
        意味のある検査は、分類されないまま残った候補 (result=None) を拒むことだけ。
        """
        counts = {status: 0 for status in STATUSES}
        if Counter(candidate.source for candidate in self.candidates) != self.discovered:
            raise ValueError("起動候補の件数と分類の件数が一致しません")
        for candidate in self.candidates:
            if candidate.result is None:
                raise ValueError(f"{candidate.source}:{candidate.line}: 起動候補が未分類です")
            counts[candidate.result.status] += 1
        return counts

    def record(self, source, result, *, line=1, origin="syntax", last=None, location=None, reference=""):
        self.discovered[source] += 1
        self.candidates.append(Candidate(source, line, origin, result, line if last is None else last,
                                         location, reference))
        return result

    def dynamic(self, source, value, line=1, *, reference=None):
        reference = value if reference is None else reference
        view = getattr(reference, "view", None)
        location = view.location(*view.bounds(0, len(view.text))) if view and view.text else None
        return self.record(source, Result("unresolved", value, known=False), line=location[0] if location else line,
                           location=location, reference=reference)

    def target(self, source: Path, plugin: Path, path: Path, **kwargs) -> Result:
        return self.record(source, self.resolve(plugin, path, **kwargs))

    def resolve(self, plugin: Path, path: Path, *, documented=False, shell=False, python=False) -> Result:
        if documented and not Path(os.path.abspath(path)).is_relative_to(plugin.absolute()):
            return Result("excluded", f"プラグイン外の説明例 {path}")
        if python and path.is_dir():
            path = path / "__main__.py"
        try:
            path = plugin_file(path, plugin)
        except ValueError as exc:
            return Result("unresolved", str(exc), error=not documented)
        if path not in self.inventory:
            # 実在するのに Git が無視するファイル。新しい checkout には無いので、起動の指示として壊れている。
            self.ignored.add(path)
            return Result("resolved", str(path))
        if python or path.suffix == ".py":
            self.targets.add(path)
            self.direct.add(path)
            return Result("resolved", str(path))
        if shell or path.suffix in SHELL_SUFFIXES:
            self.shell(path, plugin)
            return Result("resolved", str(path))
        if not path.suffix:
            kind = interpreter(path)
            if kind in SHELLS:
                self.shell(path, plugin)
                return Result("resolved", str(path))
            if PYTHON.fullmatch(kind):
                self.targets.add(path)
                self.direct.add(path)
                return Result("resolved", str(path))
        return Result("excluded", f"Python やシェルの実行ファイルではありません ({path})")

    @staticmethod
    def directories(base) -> list[Path]:
        return base.directories if isinstance(base, (DocumentBase, RuntimeBase)) else [base]

    def module(self, plugin: Path, base, module: str) -> Result:
        ref = "-m:" + module
        if base is None:
            return Result("unresolved", f"作業ディレクトリが不明 (python -m {module})", ref=ref)
        parts = module.split(".")
        found = []
        if all(part.isidentifier() for part in parts):
            found = [(directory, target) for directory in self.directories(base)
                     if (target := module_file(directory, parts)) is not None and target in self.inventory]
        if len({target.resolve() for _, target in found}) > 1:
            for _, target in found:
                if target.name != "__init__.py":
                    self.resolve(plugin, target)
            listing = ", ".join(str(target) for _, target in found)
            return Result("unresolved", f"文書の基準の二か所以上にモジュールがあり、どれを起動するか決まりません "
                                        f"(python -m {module}: {listing})", ref=ref)
        if not found and parts[0] in sys.stdlib_module_names:
            return Result("excluded", f"標準ライブラリのモジュール (python -m {module})", ref=ref)
        if not found:
            reason = ("実行時の dir に依存するモジュール" if isinstance(base, RuntimeBase)
                      else "ローカルのモジュールを特定できません")
            return Result("unresolved", f"{reason} (python -m {module})", ref=ref)
        directory, target = found[0]
        if target.name == "__init__.py":
            self.targets.add(plugin_file(target, plugin))
            return Result("unresolved", f"パッケージに __main__.py がありません (python -m {module})", ref=ref)
        result = self.resolve(plugin, target)
        parent = target.parent
        while parent != directory and parent.is_relative_to(directory):
            init = parent / "__init__.py"
            if init in self.inventory:
                self.targets.add(plugin_file(init, plugin))
            parent = parent.parent
        return replace(result, ref=ref)

    @staticmethod
    def static_directories(raw, plugin, base):
        """語が静的に指す、実在する dir の集合 (リンクを解決した位置)。"""
        return {path.resolve() for path in local_paths(raw, plugin, base) or [] if path.is_dir()}

    def directory(self, raw, plugin, base):
        found = self.static_directories(raw, plugin, base)
        if len(found) == 1:
            path = found.pop()
            if path.is_relative_to(plugin.resolve()):
                return plugin / path.relative_to(plugin.resolve())
        return None

    def near_candidate(self, source, plugin, word, *, python=False):
        """cwd が不明な相対パスを、文書に近い基準 (文書の skill の dir、プラグインのルート) の順に探す。

        Git が無視するファイルも実在として数える。見つけたら、それだけを起動先とする。
        """
        root = Path(os.path.abspath(plugin))
        parts = Path(os.path.abspath(source)).relative_to(root).parts if Path(os.path.abspath(source)).is_relative_to(root) else ()
        skill = [plugin.joinpath(*parts[:2])] if parts[:1] == ("skills",) and len(parts) > 2 else []
        for directory in (*skill, plugin):
            path = Path(posixpath.normpath(directory / word.replace(LITERAL_DOLLAR, "$")))
            if python and path.is_dir():
                path = path / "__main__.py"
            if Path(os.path.abspath(path)).is_relative_to(root) and exists(path) and not path.is_dir():
                return path
        return None

    def relative_candidates(self, source, plugin, word, *, python=False):
        """cwd が不明な相対パスの起動先の候補。近い基準で見つからないときだけ、末尾の一致で母集団を探す。"""
        near = self.near_candidate(source, plugin, word, python=python)
        if near is not None:
            return [near]
        return [path for path in self.runtime_candidates(plugin, word, python=python) if not self.outside(path)]

    def runtime_candidates(self, plugin, word, *, python=False):
        """cwd が不明な相対パスを、同じプラグイン内のパスの末尾で照合する。"""
        # 先頭に残る .. は cwd の深さを指定する。ファイル名の末尾としては照合しない。
        parts = tuple(part for part in Path(posixpath.normpath(word.replace(LITERAL_DOLLAR, "$"))).parts if part != "..")
        if not parts:
            return []

        def matches(path):
            return path.is_relative_to(plugin) and path.relative_to(plugin).parts[-len(parts):] == parts

        paths = [path for path in self.files_by_name[parts[-1]] if matches(path)]
        if python:
            paths.extend(path for path in self.files_by_name["__main__.py"] if matches(path.parent))
        return [path for path in paths if path.is_file()]

    def owner(self, plugin: Path, base, word: str) -> Path:
        """文書の plugins/<名前>/ の語は、その名前のプラグインの中で確かめる。"""
        parts = Path(word).parts
        if (isinstance(base, DocumentBase) or base == plugin.parent.parent) and len(parts) > 2 and parts[0] == "plugins" and parts[1] not in {".", ".."}:
            return self.plugins / parts[1]
        return plugin

    def reaches(self, source, plugin, base, key):
        if key.startswith("-m:"):
            return True
        if PLACEHOLDER.search(key):
            return False
        paths = local_paths(key, plugin, base)
        if paths is None:
            return True  # 動的な参照も「起動の形」として記録する。
        root = Path(os.path.abspath(self.plugins))
        return (any(Path(os.path.abspath(path)).is_relative_to(root) for path in paths)
                or (unknown_relative_base(key, base) and bool(self.relative_candidates(source, plugin, key))))

    def sweep(self, source, plugin, view, base, first, argv=None, *, prose=False, views=None) -> None:
        """起動先の原文位置を一対一で照合し、解析器の記録がない位置を解決する。"""
        claims = set()
        sections = []
        for candidate in self.candidates[first:]:
            if candidate.source == source:
                if candidate.location and candidate.result.ref:
                    claims.add(candidate.location)
                if candidate.origin == "syntax":
                    sections.append((candidate.line, candidate.last, candidate.result.status))
        if argv is not None:
            shapes = ((base, shape) for shape in launch_shapes(view, argv=argv, paths=True))
        else:
            chunks = [(view, base, prose)] if views is None else views
            shapes = ((chunk_base, shape) for chunk, chunk_base, is_prose in chunks
                      for shape in sweep_shapes(chunk, prose=is_prose, paths=True))
        for shape_base, shape in shapes:
            site = view.location(shape.position, shape.end)
            row = site[0]
            if (source, site) in self.swept:
                continue
            local_base = next((context_base for start, end, context_base in reversed(self.contexts[source])
                               if start <= shape.position < end), shape_base)
            if shape.kind == "path":
                self.path_word(source, plugin, local_base, shape, site, claims)
                continue
            self.shapes[source].update(range(row, site[2] + 1))
            if not self.reaches(source, plugin, local_base, shape.key):
                continue
            self.swept.add((source, site))
            self.sweep_total += 1
            if site in claims:
                self.sweep_matched += 1
                continue
            covering = {status for start, end, status in sections if start <= row <= end}
            state = next((status for status in ("excluded", "unresolved", "resolved") if status in covering), "")
            reason = RECOVERY_REASONS[state]
            self.recovered[reason] += 1
            result = self.shape_result(source, plugin, local_base, shape, documented=True)
            # 拾い直しも元の未解決理由を保つ。網と解析器で台帳の理由がずれないようにする。
            self.record(source, result, line=row, origin="sweep", location=site, reference=shape.key)

    def plugin_script(self, source, plugin, base, key):
        """語が、明示ルートか実在する相対パスでプラグインのスクリプトを指すか。"""
        if ROOT_EXPANSION.match(key) or ROOT_FALLBACK.match(key):
            return True
        paths = local_paths(key, plugin, base)
        if paths is None:
            return False
        if unknown_relative_base(key, base):
            paths = [*paths, *self.relative_candidates(source, self.owner(plugin, base, key), key)]
        root = Path(os.path.abspath(self.plugins))
        return any(Path(os.path.abspath(path)).is_relative_to(root) and exists(path) and not path.is_dir()
                   for path in paths)

    def explanation(self, source, position, end):
        """語を覆う区画のうち最も狭いものの規則名。表に無い規則は説明にならない。"""
        covering = [(stop - start, rule) for start, stop, rule in self.explained[source]
                    if start <= position and end <= stop]
        if not covering:
            return ""
        rule = min(covering, key=lambda item: item[0])[1]
        return rule if rule.partition(":")[0] in NOT_LAUNCH_RULES else ""

    def path_word(self, source, plugin, base, shape, site, claims):
        if PLACEHOLDER.search(shape.key) or not self.plugin_script(source, plugin, base, shape.key):
            return
        self.swept.add((source, site))
        self.path_total += 1
        if site in claims:
            self.path_launch += 1
            return
        if rule := self.explanation(source, shape.position, shape.end):
            self.path_explained[rule] += 1
            return
        self.path_unexplained += 1
        self.record(source, Result("unresolved", PATH_UNEXPLAINED, known=False, ref=reference_key(shape.key)),
                    line=site[0], last=site[2], origin="path", location=site, reference=shape.key)

    def shape_result(self, source, plugin, base, shape, *, documented, variables=None):
        try:
            if shape.key.startswith("-m:"):
                return self.module(plugin, base, shape.key[3:])
            return self.launch(source, plugin, base, shape.kind, shape.key, [], documented, False,
                               shape.kind == "shell", shape.kind == "python", variables or {})
        except ValueError as exc:
            return Result("unresolved", str(exc), known=False, ref=shape.key)

    def embedded(self, source, plugin, view, *, documented, base, variables=None, argv=None, lexical_prose=True) -> int:
        """区画の中の起動を、原文位置を保ったまま記録する。"""
        found = 0
        for shape in launch_shapes(view, argv=argv, prose=lexical_prose):
            site = view.location(shape.position, shape.end)
            result = self.shape_result(source, plugin, base, shape, documented=documented, variables=variables)
            self.record(source, result, line=site[0], last=site[2], origin="embedded", location=site,
                        reference=shape.key)
            found += 1
        return found

    def inside(self, source, plugin, view, reason, *, documented, base, variables=None, argv=None,
               lexical_prose=True, otherwise=None, rule=""):
        if self.embedded(source, plugin, view, documented=documented, base=base, variables=variables,
                         argv=argv, lexical_prose=lexical_prose):
            return Result("excluded", f"{reason}。埋め込まれた起動は別に記録", rule=rule)
        result = otherwise or Result("excluded", reason)
        return replace(result, rule=rule) if rule else result

    def command(self, source: Path, plugin: Path, command, args=None, *, documented=False,
                base=DEFAULT_BASE, bridge=False, line=1, variables=None, prose="", sweep=True):
        if not isinstance(command, (str, View)) or not (command.text if isinstance(command, View) else command).strip():
            view = getattr(command, "view", None)
            site = view.location(*view.bounds(0, len(view.text))) if view else None
            self.record(source, Result("unresolved", "command は空でない文字列で指定してください", error=True),
                        line=site[0] if site else line, location=site)
            return
        base = plugin if base is DEFAULT_BASE else base
        initial_base = base
        first = len(self.candidates)
        variables = {} if variables is None else variables.copy()
        view = command if isinstance(command, View) else command.view if isinstance(command, JsonString) else View.original(command, line)
        shell = args is None
        if shell:
            groups = list(command_groups(shell_words(view.text)))
        else:
            if not isinstance(args, list) or not all(isinstance(word, str) for word in args):
                self.record(source, Result("unresolved", "args は文字列の配列で指定してください", error=True), line=line)
                return
            parts = [command, *args]
            if all(isinstance(part, JsonString) for part in parts):
                view = view.join([part.view for part in parts])
            else:
                view = View.original(" ".join(parts), line)
            offset, words = 0, []
            for part in parts:
                words.append(Word(str(part), offset, offset + len(part)))
                offset += len(part) + 1
            groups = [words]
        subshells = []
        for group in groups:
            start, end = group[0].start, group[-1].end
            chunk = view.part(start, end)
            row, _, last, _ = view.location(*view.bounds(start, end))
            candidate = Candidate(source, row, "syntax", last=last, reference=chunk.text)
            self.discovered[source] += 1
            self.candidates.append(candidate)
            self.contexts[source].append((*view.bounds(start, end), base))
            # 展開の中の起動を、外側のコマンドの判定より先に評価する。
            for word in group:
                for opening, closing in word.substitutions:
                    nested = view.part(opening, closing)
                    if nested.text.strip():
                        self.command(source, plugin, nested, documented=documented, base=base,
                                     bridge=bridge, variables=variables, sweep=False)
                    else:
                        self.record(source, Result("excluded", "空のコマンド置換"), line=row)
            span = {"documented": documented, "base": base, "variables": variables, "lexical_prose": bool(prose)}
            if group[0].operator and group[0].text not in REDIRECTS:
                symbol = group[0].text
                if symbol == "(":
                    subshells.append((base, variables.copy()))
                elif symbol == ")" and subshells:
                    base, variables = subshells.pop()
                if symbol in {"#", ""}:
                    reason = "シェルの注釈" if symbol else "ヒアドキュメントの本文"
                    candidate.result = self.inside(source, plugin, chunk, reason, **{**span, "documented": True},
                                                   rule="comment" if symbol else "heredoc")
                else:
                    candidate.result = Result("excluded", "シェルの区切りまたはグループ")
            elif error := next((word.error for word in group if word.error), ""):
                candidate.result = self.inside(source, plugin, chunk, error, **span,
                                               otherwise=Result("unresolved", error, known=False))
            else:
                words = redirected_words(group)
                try:
                    candidate.result, base = self.argv(source, plugin, base, words, documented, bridge,
                                                       variables, shell, prose, view, chunk, start)
                except ValueError as exc:
                    candidate.result = self.inside(source, plugin, chunk, str(exc), **span,
                                                   otherwise=Result("unresolved", str(exc), known=False))
            # 区画の語が起動でない理由を、区画の原文の範囲とともに網へ渡す。未解決の区画は一覧に出るので説明済み。
            rule = "unresolved" if candidate.result.status == "unresolved" else candidate.result.rule
            self.explained[source].append((*view.bounds(start, end), rule))
            target = candidate.result.word
            if target is not None:
                candidate.location = view.location(*view.bounds(target.start, target.end))
                candidate.line, _, candidate.last, _ = candidate.location
            elif candidate.result.status == "unresolved":
                candidate.location = view.location(*view.bounds(start, end))
        if sweep:
            self.sweep(source, plugin, view, initial_base, first, None if shell else groups[0], prose=bool(prose))

    @staticmethod
    def expand(word, variables):
        return re.sub(r"\$\{([A-Za-z_]\w*)\}|\$([A-Za-z_]\w*)",
                      lambda match: variables.get(match[1] or match[2], match[0]), word)

    def prefix(self, words, plugin, base, variables, shell):
        """前置きの構文だけを進め、実行系とその引数を返す。"""
        index = 0
        for index, assignment, directories in command_prefixes(words, shell):
            if assignment:
                variable, raw = assignment
                if variable not in {"CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT"}:
                    value = self.expand(raw, variables)
                    cwd = re.fullmatch(r'\$\(cd\s+["\']?([^"\'\s]+)["\']?\s*&&\s*pwd\s*\)', value)
                    if cwd:
                        directory = self.directory(cwd[1], plugin, base)
                        if directory is not None:
                            value = "${PLUGIN_ROOT}/" + directory.relative_to(plugin).as_posix()
                    variables[variable] = value
            if directories:
                base = self.directory(directories[0], plugin, base)
        return words[index:], base

    def argv(self, source, plugin, base, tokens, documented, bridge, variables, shell, prose, view, chunk, start):
        # argv は OS に渡す語であり、空白やリダイレクトも各要素の文字として保持する。
        literal = None if shell else [replace(word, start=word.start - start, end=word.end - start) for word in tokens]
        span = {"documented": documented, "base": base, "variables": variables, "argv": literal,
                "lexical_prose": bool(prose)}
        if not tokens:
            return self.inside(source, plugin, chunk, "代入またはシェルの制御構文", **span, rule="control"), base
        tokens, command_base = self.prefix(tokens, plugin, base, variables, shell)
        span["base"] = command_base
        if not tokens:
            return self.inside(source, plugin, chunk, "代入またはシェルの制御構文", **span, rule="control"), base
        words = [word.text for word in tokens]
        executable, *args = words
        if shell and executable == "cd":
            cwd = args[1:] if args[:1] == ["--"] else args
            raw = self.expand(cwd[0], variables) if len(cwd) == 1 else None
            directory = None if raw is None else self.directory(raw, plugin, command_base)
            found = set() if raw is None else self.static_directories(raw, plugin, command_base)
            if directory is None and len(found) == 1:
                # 行き先は静的に 1 つに決まるが、プラグインの外。以後の相対パスの基準をプラグインの中に置けない。
                target = found.pop()
                repository = plugin.parent.parent.resolve()
                place = ("リポジトリのルート" if target == repository else
                         target.relative_to(repository).as_posix() if target.is_relative_to(repository) else raw)
                return Result("unresolved", "作業ディレクトリがプラグインの外へ移り、以後の相対パスをプラグインの中で"
                                            f"解決できません (移動先: {place}; {' '.join(words)})"), RuntimeBase(source, plugin)
            if directory is None:
                return Result("unresolved", f"作業ディレクトリを特定できません ({' '.join(words)})"), RuntimeBase(source, plugin)
            return Result("excluded", f"作業ディレクトリの移動 ({directory})", rule="cd"), directory
        if shell and executable == "eval":
            if static_eval(tokens[1:]):
                expanded = view.join([token.view(view) for token in tokens[1:]])
                self.command(source, plugin, expanded.with_text(reference_key(expanded.text)), documented=documented,
                             base=command_base, bridge=bridge, variables=variables, sweep=False)
                return Result("excluded", "eval の静的なコマンド文字列を別に解析"), base
            return Result("unresolved", "eval の引数が実行時に決まります", ref=" ".join(map(reference_key, args)),
                          known=False), base
        if executable in BUILTINS:
            return self.inside(source, plugin, chunk, f"起動先のないシェル組み込み ({executable})", **span,
                               rule="builtin"), base
        if executable in DYNAMIC_COMMANDS or (
            executable.startswith(("$", "`"))
            and local_path(self.expand(executable, variables), plugin, command_base) is None
            and not script_word(executable)
        ):
            dynamic = Result("unresolved", f"実行時に起動先が決まります ({executable})", known=False)
            return self.inside(source, plugin, chunk, f"実行時に起動先が決まる前置き ({executable})", **span,
                               otherwise=dynamic), base
        expanded = self.expand(executable, variables)
        # 言及の判定は語の形によらない。行内コードの {a,b}.py も、地の文が名前で呼んでいるだけ。
        # file.py#NAME は定義の場所への言及。# より前をファイル名として読む。
        named = expanded.split("#", 1)[0]
        bare = "/" not in named and not named.startswith(".")
        if documented and named.endswith(SCRIPT_SUFFIXES) and not named.startswith("$") and (
            prose == "line" or ((bare or not args) if prose else (bare and not args))
        ):
            return Result("excluded", "説明文中のファイル名または相対参照", rule="mention"), base
        if NOT_COMMAND_NAME.search(EXPANSIONS.sub("", expanded)):
            # foo:bar.py のようにスクリプトの拡張子で終わる語は、記号を含む名前の起動か、
            # ラベルや対応表の一部かを語の形だけでは決められない。対象外にせず未解決にする。
            symbolic = None
            if script_word(expanded):
                symbolic = Result("unresolved", f"コマンドの位置の語に記号があり、起動先か説明か決められません "
                                                f"({expanded})", known=False, ref=reference_key(expanded))
            return self.inside(source, plugin, chunk, "コマンド名の形でない語で始まる区画", **span,
                               otherwise=symbolic, rule="not-command-name"), base
        result = self.executable(source, plugin, command_base, expanded, args, documented, bridge, variables,
                                 view, chunk, tokens, literal, lexical_prose=bool(prose))
        return result, base

    def executable(self, source, plugin, base, executable, args, documented, bridge, variables,
                   view, chunk, tokens, literal, *, lexical_prose):
        kind = interpreter_kind(executable, args[0] if args else "")
        span = {"documented": documented, "base": base, "variables": variables, "argv": literal,
                "lexical_prose": lexical_prose}
        if kind in {"uv", "uvx", "pipx"}:
            incoming = args if kind == "uvx" else args[1:]
            if kind == "pipx" and not any(script_word(arg) for arg in incoming):
                return self.foreign(source, plugin, executable, args, chunk, **span)
            values = PIPX_VALUES if kind == "pipx" else UV_VALUES
            flags = {"--no-cache", "--verbose", "--quiet"} if kind == "pipx" else UV_FLAGS
            args, consumed = options(incoming, values, flags)
            if "--directory" in consumed:
                base = self.directory(consumed["--directory"], plugin, base)
            if not args:
                return Result("unresolved", f"{kind} のコマンドがありません")
            return self.executable(source, plugin, base, args[0], args[1:], documented, bridge, variables,
                                   view, chunk, tokens[-len(args):], literal, lexical_prose=lexical_prose)
        python = kind == "python"
        shell = kind == "shell"
        rest = args
        if python:
            mode, script, rest = python_args(args)
            target = tokens[len(tokens) - len(rest) - 1]
            if mode == "m":
                return replace(self.module(plugin, base, reference_key(script)), word=target, rule="argument")
            if mode == "info":
                return Result("excluded", f"Python の情報表示 ({script})", rule="argument")
            if mode == "c":
                # Python コードは実行・評価しない。静的な参照を診断に残す。
                match = re.search(r"""runpy\.run_path\(\s*(['"])(.*?)\1""", script)
                if match:
                    return Result("unresolved", "Python -c の runpy.run_path の実行時パス",
                                  ref=reference_key(match[2]), word=target)
                return Result("unresolved", "Python -c の実行コードに静的な起動ファイル指定がありません",
                              ref=reference_key(script), word=target)
            if mode == "stdin":
                return Result("unresolved", "Python の起動ファイルを特定できません (標準入力または対話入力)")
        elif shell:
            while args and args[0].startswith("-") and args[0] != "-":
                option, *args = args
                if option == "--":
                    break
                if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", option) and args:
                    nested = tokens[-len(args)].view(view)
                    self.command(source, plugin, nested.with_text(reference_key(nested.text)), documented=documented,
                                 base=base, bridge=bridge, variables=variables, sweep=False)
                    return Result("excluded", "シェルへのコマンド文字列。実行欄を別に解析")
                if option in SHELL_VALUE_OPTIONS:
                    args = args[1:]
                elif not re.fullmatch(r"-[a-zA-Z]+|--(?:login|noprofile|norc|posix)", option):
                    return Result("unresolved", f"対応していないシェルの選択肢 {option}", known=False)
            if not args or args[0] == "-":
                return Result("unresolved", "シェルの入力ファイルを特定できません")
            target = tokens[-len(args)]
            script, *rest = args
        else:
            script, target = executable, tokens[0]
            if not script.endswith(SCRIPT_SUFFIXES) and ("/" not in script or Path(script).name in NOT_LAUNCH_COMMANDS):
                return self.foreign(source, plugin, executable, args, chunk, **span)
        word = self.expand(script, variables)
        if documented and not script.endswith(SCRIPT_SUFFIXES) and not PLACEHOLDER.search(word):
            paths = local_paths(word, plugin, base)
            if paths is not None and unknown_relative_base(word, base):
                paths = self.relative_candidates(source, plugin, word, python=python)
            if paths is not None and not any(exists(path) and not path.is_dir() for path in paths):
                return Result("excluded", f"プラグイン内の実行ファイルではありません ({script})")
        result = self.launch(source, plugin, base, executable, script, rest, documented, bridge, shell, python,
                             variables)
        return replace(result, word=target, ref=result.ref or reference_key(script), rule="argument")

    def launch(self, source, plugin, base, executable, script, rest, documented, bridge, shell, python,
               variables) -> Result:
        word = self.expand(script, variables)
        ref = reference_key(script)
        if documented and PLACEHOLDER.search(word):
            return Result("excluded", f"説明用の置き換え記号を含むパス ({word})")
        if (relative_name(source, self.plugins.parent) == "plugins/harness-creator/references/antigravity-packaging.md"
                and word == "./" + self.validator["ANTIGRAVITY_BRIDGE"]):
            base = execution_base("antigravity-config", source, plugin)
        paths = local_paths(word, plugin, base)
        if paths is None:
            if SCRIPT_DIR.search(word):
                reason = "スクリプト自身の位置に依存するパス"
            elif any(char in word for char in "$`"):
                reason = "実行時の変数または展開に依存するパス"
            else:
                reason = "実行時の dir に依存するパス"
            return Result("unresolved", f"{reason} ({script})", ref=ref)
        owner = self.owner(plugin, base, word)
        if bridge and paths[0] == plugin / self.validator["ANTIGRAVITY_BRIDGE"]:
            harness = self.plugins / "harness-creator"
            bridge_result = self.resolve(harness, harness / paths[0].relative_to(plugin))
            if len(rest) > 1 and rest[0] != "notices":
                self.record(source, bridge_result)
                target = local_path(rest[1], plugin, plugin)
                if target is None:
                    return Result("unresolved", f"転送先を特定できません ({rest[1]})", ref=ref)
                return replace(self.resolve(plugin, target), ref=ref)
            return replace(bridge_result, ref=ref)
        if unknown_relative_base(word, base):
            paths = self.relative_candidates(source, owner, word, python=python)
            if not paths:
                return Result("unresolved", f"実行時の dir に依存するパス ({word})", ref=ref)
            results = [self.resolve(owner, path, documented=documented, shell=shell, python=python) for path in paths]
            if error := next((result for result in results if result.error), None):
                return replace(error, ref=ref)
            for status in ("resolved", "unresolved", "excluded"):
                if selected := next((result for result in results if result.status == status), None):
                    return replace(selected, ref=ref)
        if len(paths) > 1:
            found = {Path(os.path.abspath(path)).resolve(): path for path in paths if exists(path)}
            if len(found) > 1:
                for path in found.values():
                    self.resolve(owner, path, documented=documented, shell=shell, python=python)
                listing = ", ".join(str(path) for path in found.values())
                return Result("unresolved", f"{word}: 文書の基準の二か所以上にファイルがあり、どれを起動するか決まりません "
                                            f"({listing})", ref=ref)
            if not found:
                if any(Path(os.path.abspath(path)).is_relative_to(owner.absolute()) for path in paths):
                    tried = ", ".join(str(path.parent) for path in paths)
                    return Result("unresolved", f"{word}: 文書の dir、skill の dir、プラグインのルートのどれにも"
                                                f"ファイルがありません (試した dir: {tried})",
                                  error=not documented, ref=ref)
            paths = list(found.values()) or paths
        return replace(self.resolve(owner, paths[0], documented=documented, shell=shell, python=python), ref=ref)

    def foreign(self, source, plugin, executable, args, text, **span) -> Result:
        """外部の実行系。引数の中の起動は入れ子として読み、読めない解釈系の語は未解決にする。"""
        words = [token.text for token in lexical_words(" ".join(args))]
        interpreters = [word for word in words if PYTHON.fullmatch(Path(word).name) or Path(word).name in SHELLS]
        otherwise = Result("excluded", f"Python やシェルの実行指定ではありません ({executable})")
        if interpreters and not span["documented"]:
            otherwise = Result("unresolved", f"前置きコマンドを特定できません ({executable})", known=False)
        name = Path(executable).name
        rule = f"command:{name}" if name in NOT_LAUNCH_COMMANDS else ""
        return self.inside(source, plugin, text, f"外部の実行系の引数 ({executable})", **span, otherwise=otherwise,
                           rule=rule)

    def shell(self, path: Path, plugin: Path) -> None:
        if path in self.shells:
            return
        self.shells.add(path)
        if self.retired_target(path) is not None:
            return
        source = path.read_text(encoding="utf-8")
        directory = (Path("${PLUGIN_ROOT}") / path.parent.relative_to(plugin)).as_posix()
        view = View.original(source)
        pieces, cursor = [], 0
        for match in SCRIPT_DIR.finditer(source):
            pieces.append(view.part(cursor, match.start()))
            pieces.append(View(directory, view.index, (match.start(),) * len(directory), (match.end(),) * len(directory)))
            cursor = match.end()
        self.command(path, plugin, view.join([*pieces, view.part(cursor, len(source))], ""))

    def json_config(self, path: Path, plugin: Path, reader) -> None:
        key = (Path(os.path.abspath(path)), reader.__name__)
        if key in self.configs:
            return
        self.configs.add(key)
        try:
            path = plugin_file(path, plugin, config=True)
            if path in self.inventory:
                reader(path, plugin, decode_json(path))
        except (OSError, ValueError) as exc:
            self.record(path, Result("unresolved", str(exc), error=True))

    def component(self, source: Path, plugin: Path, value, reader) -> None:
        if isinstance(value, str):
            path = local_path(value, plugin, plugin)
            if path is None:
                self.dynamic(source, value)
            else:
                self.json_config(path, plugin, reader)
        else:
            reader(source, plugin, value)

    def commands_in(self, path: Path, plugin: Path, value, *, bridge: bool = False) -> None:
        for node in walk_objects(value):
            if "command" in node:
                surface = "antigravity-config" if bridge else "hook"
                self.command(path, plugin, node["command"], node.get("args"), bridge=bridge,
                             base=execution_base(surface, path, plugin))

    def hook_file(self, path: Path, plugin: Path, value) -> None:
        bridge = path.relative_to(plugin).as_posix() == self.validator["ANTIGRAVITY_CONFIG"]
        self.commands_in(path, plugin, object_value(value, path), bridge=bridge)

    def server(self, path: Path, plugin: Path, value, wrapper: str) -> None:
        servers = object_value(value, path)
        servers = object_value(servers.get(wrapper, servers), path)
        for server in servers.values():
            if isinstance(server, dict) and "command" in server:
                cwd = server.get("cwd")
                runtime = execution_base("server", path, plugin)
                if "cwd" not in server:
                    base = runtime
                elif isinstance(cwd, str):
                    base = self.directory(cwd, plugin, runtime)
                    if base is None:
                        self.dynamic(path, f"作業ディレクトリを特定できません (cwd={cwd})", reference=cwd)
                        base = runtime
                else:
                    base = None
                    self.record(path, Result("unresolved", "cwd は文字列で指定してください", error=True))
                self.command(path, plugin, server["command"], server.get("args", []), base=base)
            elif isinstance(server, dict) and isinstance(server.get("url"), str):
                self.record(path, Result("excluded", "外部サーバーの接続先"))
            else:
                self.dynamic(path, f"{wrapper} の起動指定または接続先がありません")

    def mcp(self, path: Path, plugin: Path, value) -> None:
        self.server(path, plugin, value, "mcpServers")

    def lsp(self, path: Path, plugin: Path, value) -> None:
        self.server(path, plugin, value, "lspServers")

    def monitors(self, path: Path, plugin: Path, value) -> None:
        self.commands_in(path, plugin, value)

    def settings(self, path: Path, plugin: Path, value) -> None:
        config = object_value(value, path)
        status = config.get("statusLine")
        if isinstance(status, str):
            self.command(path, plugin, status)
        elif status is not None:
            self.commands_in(path, plugin, status)

    def manifest(self, path: Path, plugin: Path, value) -> None:
        config = object_value(value, path)
        extensions = object_value(config.get("extensions", {}), path)
        variants = [config]
        if "com.openai" in extensions:
            variants.append(object_value(extensions["com.openai"], path))
        for variant in variants:
            if "hooks" in variant:
                hooks = variant["hooks"]
                for item in hooks if isinstance(hooks, list) else [hooks]:
                    self.component(path, plugin, item, self.hook_file)
            for field, reader in (("mcpServers", self.mcp), ("lspServers", self.lsp), ("settings", self.settings)):
                if field in variant:
                    self.component(path, plugin, variant[field], reader)
            if "commands" in variant:
                refs = variant["commands"]
                for ref in refs if isinstance(refs, list) else [refs]:
                    if not isinstance(ref, str):
                        raise ValueError(f"{path}: commands はパスで指定してください")
                    custom = local_path(ref, plugin, plugin)
                    if custom is None:
                        self.dynamic(path, ref)
                    else:
                        self.command_files(custom, plugin)
            experimental = object_value(variant.get("experimental", {}), path)
            if "monitors" in experimental:
                monitors = experimental["monitors"]
                self.component(path, plugin, monitors, self.monitors)

    def workflow(self, path: Path, plugin: Path, value) -> None:
        for node in walk_objects(object_value(value, path)):
            if node.get("kind") == "script":
                ref = node.get("path")
                if not isinstance(ref, str) or not ref:
                    raise ValueError(f"{path}: kind: script に path が必要です")
                target = local_path(ref, plugin, path.parent)
                if target is None:
                    self.dynamic(path, ref)
                else:
                    self.target(path, plugin, target)
            if isinstance(node.get("run"), str):
                self.command(path, plugin, node["run"])

    def artifact_delivery(self, path: Path, plugin: Path, value) -> None:
        document = object_value(value, path)
        runtime = object_value(document.get("external_mutation_runtime", {}), path)
        if "runner_ref" not in runtime:
            return
        ref = runtime["runner_ref"]
        if not isinstance(ref, str):
            raise ValueError(f"{path}: runner_ref は文字列で指定してください")
        if ref.startswith("plugin:"):
            name, sep, local = ref.removeprefix("plugin:").partition("/")
            if not sep or name in {"", ".", ".."}:
                raise ValueError(f"{path}: runner_ref が不正です ({ref})")
            owner = self.plugins / name
        else:
            owner, local = plugin, ref
        target = local_path(local, owner, owner)
        if target is None:
            self.dynamic(path, ref)
        else:
            self.target(path, owner, target)

    def segment(self, source, plugin, segment, sweep_views, *, parse=True):
        """面の区画を、解析器と網に同じ形で渡す。"""
        prose, documented = SURFACES[segment.surface]
        if parse and segment.view.text.strip():
            self.command(source, plugin, segment.view, documented=documented, base=segment.base, prose=prose,
                         sweep=False)
        if segment.surface == "line":
            self.explained[source].extend((*segment.view.bounds(*run.span()), "line")
                                          for run in re.finditer(r"\S+", segment.view.text))
        sweep_views.append((segment.view, segment.base, bool(prose)))

    def markdown(self, path: Path, plugin: Path) -> None:
        if path in self.documents:
            return
        self.documents.add(path)
        try:
            raw = path.read_bytes()
            view = View.original(raw.decode("utf-8"))
        except UnicodeDecodeError:
            self.record(path, Result("unresolved", f"{path}: 指示の文書を UTF-8 で読めません", known=False))
            return
        relative = path.relative_to(plugin)
        if path.relative_to(self.plugins).as_posix() in INERT_DOCUMENTS and self.generated_cache(path, raw):
            self.generated.add(path)
        reference = execution_base("reference", path, plugin)
        surface = "command-fence" if relative.parts[0] == "commands" else "skill-fence"
        explicit_cwd = declared_cwd(view.text, plugin)
        fenced_base = execution_base(surface, path, plugin) if explicit_cwd is None else explicit_cwd
        first = len(self.candidates)
        fence = language = ""
        depth = indent = 0
        block = []
        prose = []
        sweep_views = []

        def parse_block():
            if any(part.text.strip() for part in block):
                self.segment(path, plugin, Segment(view.join(block, ""), fenced_base, "fence"), sweep_views)
            block.clear()

        def parse_prose():
            if prose:
                self.markdown_lines(path, plugin, view.join(prose, ""), reference, sweep_views,
                                    inline=not fence, explicit_cwd=explicit_cwd)
                prose.clear()

        for match in re.finditer(r"[^\n]+(?:\n|$)|\n", view.text):
            line = match[0]
            if fence:
                # 囲みの中は、開いた行の blockquote の深さだけ > を剥がし、囲みの字下げの分だけ空白を除く。
                skip = 0
                for _ in range(depth):
                    quote = BLOCKQUOTE.match(line, skip)
                    if quote is None:
                        break
                    skip = quote.end()
                skip += min(indent, len(line[skip:]) - len(line[skip:].lstrip(" ")))
                prefix = None
            else:
                content = line.lstrip(" \t")
                prefix = MARKDOWN_PREFIX.match(content)
                skip = len(line) - len(content) + (prefix.end() if prefix else 0)
            plain = view.part(match.start() + skip, match.end())
            stripped = plain.text.lstrip(" \t")
            marker = re.fullmatch(r"(`{3,})([^`\n]*?)\s*|(~{3,})([^\n]*?)\s*", stripped)
            if marker:
                backticks, backtick_info, tildes, tilde_info = marker.groups()
                delimiter, info = (backticks, backtick_info) if backticks else (tildes, tilde_info)
            if marker and (not fence or delimiter.startswith(fence) and not info.strip()):
                parse_prose()
                if fence:
                    parse_block()
                    fence = language = ""
                else:
                    fence = delimiter
                    depth = prefix[0].count(">") if prefix else 0
                    indent = len(plain.text) - len(stripped)
                    words = info.split()
                    language = words[0].lower() if words else ""
                    if language in DIFF_FENCES:
                        # diff・patch の 2 語目は元の言語。無ければシェルとして読む。
                        language = (language, words[1].lower() if len(words) > 1 else "")
                continue
            diff = isinstance(language, tuple)
            if fence and diff:
                # 差分の行頭の印 (+、-、空白) を一文字だけ剥がし、残りを元の言語の行として読む。
                plain = plain.part(1 if plain.text[:1] in {"+", "-", " "} else 0, len(plain.text))
            code = language[1] if diff else language
            if fence and code in SHELL_FENCES:
                spans = list(code_spans(plain)) if not code and not diff else []
                listed = MARKDOWN_PREFIX.match(plain.text) if spans else None
                if listed and any(char not in "$ \t" for char in listed[0]):
                    # 印のない囲みの中の箇条書きの行は、行内コードを地の文と同じに読む。
                    self.markdown_lines(path, plugin, plain, reference, sweep_views, explicit_cwd=explicit_cwd)
                    block.append(plain.part(len(plain.text.rstrip("\n")), len(plain.text)))
                    continue
                content = plain.text.lstrip(" \t")
                plain = plain.part(len(plain.text) - len(content), len(plain.text))
                if prompt := SHELL_PROMPT.match(plain.text):
                    plain = plain.part(prompt.end(), len(plain.text))
                if (len(spans) == 1 and not spans[0][2]
                        and spans[0][:2] == (0, len(plain.text.rstrip()))):
                    block.extend([spans[0][3], plain.part(len(plain.text.rstrip("\n")), len(plain.text))])
                else:
                    block.append(plain)
                continue
            prose.append(plain)
            if not plain.text.strip():
                parse_prose()
        parse_block()
        parse_prose()
        self.sweep(path, plugin, view, reference, first, views=sweep_views)
        self.contexts.pop(path, None)
        self.explained.pop(path, None)

    def markdown_lines(self, path, plugin, view, reference, sweep_views, *, inline=True, explicit_cwd=None):
        base = execution_base("inline-command", path, plugin) if explicit_cwd is None else explicit_cwd
        spans = list(code_spans(view)) if inline else []
        for start, _, bang, command in spans:
            command_base = execution_base("injection", path, plugin) if bang else base
            row_start = view.text.rfind("\n", 0, start) + 1
            if (not bang and relative_name(path, self.plugins.parent) == EXECUTION_CONTRACT
                    and view.text[row_start:].lstrip().startswith("| 手動 CLI |")):
                command_base = execution_base("manual-cli", path, plugin)
            self.segment(path, plugin, Segment(command, command_base, "injection" if bang else "inline"),
                         sweep_views, parse=bang or document_launch_hint(command.text))
        view = markdown_prose(view, spans) if inline else view
        for match in re.finditer(r"(?:[^\n]*\\\n)*[^\n]+", view.text):
            text = match[0].lstrip()
            start = match.end() - len(text)
            bang = text.startswith("!") and not text.startswith(("![", "!!"))
            if bang:
                segment = Segment(view.part(start + 1, match.end()), execution_base("injection", path, plugin),
                                  "injection")
            elif (label := LABEL.match(text)) and text[label.end():].isascii():
                segment = Segment(view.part(start + label.end(), match.end()), base, "label")
            else:
                segment = Segment(view.part(start, match.end()), reference, "line")
            hint = bang or document_launch_hint(segment.view.text)
            if hint or TARGET_HINT.search(text):
                self.segment(path, plugin, segment, sweep_views, parse=hint)

    @staticmethod
    def generated_cache(path, raw):
        """生成器が書いたままの文書か。写しは索引の SHA-256、差分の履歴は生成器の書く形で確かめる。"""
        if path.name == "spec-diff-history.md":
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                return False
            start = text.find("\n## ") + 1
            if not start or "```" in text[:start]:
                return False
            position = start
            while position < len(text) and (entry := HISTORY_ENTRY.match(text, position)):
                position = entry.end()
            return position == len(text)
        try:
            index = json.loads(path.with_name("yaml-spec-index.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return (isinstance(index, dict) and index.get("cache") == path.name
                and index.get("cache_sha256") == hashlib.sha256(raw).hexdigest())

    @staticmethod
    def instruction_document(path: Path, plugin: Path, explicit: bool = False) -> bool:
        """起動の指示として読む文書か。規則は DOCUMENT_* と TEST_DIRECTORIES の定数に置く。"""
        relative = path.relative_to(plugin)
        if path.stem.lower() in DOCUMENT_EXCLUSIONS or test_directory(relative):
            return False
        if explicit or path.suffix.lower() in DOCUMENT_SUFFIXES:
            return True
        return any(part in DOCUMENT_DIRECTORIES for part in relative.parts[:-1])

    def command_files(self, path: Path, plugin: Path) -> None:
        if path.is_dir():
            files = (file for file in sorted(self.inventory) if file.is_relative_to(path)
                     and file.is_file() and self.instruction_document(file, plugin))
        else:
            files = (path,) if self.instruction_document(path, plugin, explicit=True) else ()
        for file in files:
            # 宣言された欠落は設定エラー。存在する ignore 済みファイルは検査対象外。
            if file in self.inventory or not exists(file):
                self.markdown(plugin_file(file, plugin, config=True), plugin)

    def settle_candidates(self) -> None:
        """同じ原文位置の記録をまとめ、索引と一致する生成文書の未解決を分類する。"""
        claims = {}
        kept = []
        for candidate in self.candidates:
            if candidate.location and candidate.result.ref:
                key = candidate.source, candidate.location
                previous = claims.get(key)
                if previous is not None:
                    if candidate.origin == "syntax" and kept[previous].origin != "syntax":
                        kept[previous] = candidate
                    self.discovered[candidate.source] -= 1
                    continue
                claims[key] = len(kept)
            kept.append(candidate)
        self.candidates = kept
        for candidate in kept:
            result = candidate.result
            if (candidate.source not in self.generated or candidate.origin == "sweep" or result.error
                    or result.status != "unresolved"):
                continue
            last = candidate.line if candidate.last is None else candidate.last
            if any(candidate.line <= row <= last for row in self.shapes[candidate.source]):
                continue
            reason = INERT_DOCUMENTS[candidate.source.relative_to(self.plugins).as_posix()]
            candidate.result = replace(result, status="inert", reason=reason)

    def collect(self) -> None:
        # 起動フィールドの契約を持つ設定だけを読む。各パスはプラグイン基準。
        json_surfaces = (
            (("plugin.json", ".*-plugin/plugin.json", ".*-plugin-overrides.json"), self.manifest),
            (tuple(self.validator["HOOK_CONFIGS"]), self.hook_file),
            ((".mcp.json",), self.mcp),
            ((".lsp.json",), self.lsp),
            (("settings.json",), self.settings),
            (("monitors/monitors.json",), self.monitors),
            (("skills/**/workflow-manifest.json", "workflow-manifest.json"), self.workflow),
            (("artifact-delivery.json",), self.artifact_delivery),
        )
        for plugin in sorted(self.plugins.iterdir()):
            if plugin.is_symlink() or not plugin.is_dir():
                continue
            files = sorted(path for path in self.inventory if path.is_relative_to(plugin))
            for patterns, reader in json_surfaces:
                for path in files:
                    relative = path.relative_to(plugin).as_posix()
                    if any(fnmatch.fnmatchcase(relative, pattern) and (
                        "**" in pattern or relative.count("/") == pattern.count("/")
                    ) for pattern in patterns):
                        self.json_config(path, plugin, reader)
            self.command_files(plugin, plugin)
            for path in files:
                if path.relative_to(plugin).parts[0] != "bin" or not path.is_file():
                    continue
                path = plugin_file(path, plugin)
                if path.suffix in SCRIPT_SUFFIXES or interpreter(path) or path.stat().st_mode & stat.S_IXUSR:
                    self.target(path, plugin, path)
        self.settle_candidates()
