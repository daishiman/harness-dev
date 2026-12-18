# /// script
# name: test-extract-system-blueprint-python-isolation
# purpose: 配布する Python 呼び出しが隔離モードを使うことを検査する
# inputs:
#   - プラグイン配下の Markdown、JSON、Python
# outputs:
#   - pytest の検査結果
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: [pytest]
# requires-python: ">=3.10"
# ///
"""配布する Python 呼び出しに隔離モードが設定されていることを検査する。"""
from __future__ import annotations

import ast
import json
import re
import shlex
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
# 共有の同梱スキルは全プラグインで同じ内容を配布する。隔離モードへの統一も正本から行う。
VENDORED_FEEDBACK = PLUGIN / "skills" / "run-skill-feedback"
# 外部変更ガードの配線の区画は生成器 (repo の scripts/build-artifact-delivery.py) の持ち物で、
# lint-artifact-delivery が正規の形 (裸の python3) との完全一致を検査する。区画の中で -I を求めると
# 二つの契約が同じ行を取り合うので、区画ごと検査から外し、正本の検査に任せる。
GENERATED_GUARD_BLOCKS = (
    ("<!-- external-mutation-guard-cli:v1 -->", "<!-- /external-mutation-guard-cli:v1 -->"),
    ("<!-- external-mutation-guard-cli-ja:v1 -->", "<!-- /external-mutation-guard-cli-ja:v1 -->"),
)
GUARD_RUNNER = "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py"
COMMAND = re.compile(r"\bpython3[ \t]+")
COMMAND_TAIL = re.compile(r"(?:\\\n|[^\n])*")
OPTIONS_WITH_VALUE = {"-W", "-X", "--check-hash-based-pycs"}


def _isolation_and_entrypoint(arguments):
    isolated = False
    args = iter(arguments)
    for arg in args:
        if arg in {"-", "-c", "-m"} or arg is None or not arg.startswith("-"):
            return isolated, arg
        if arg == "--":
            return isolated, next(args, None)
        if arg == "-I":
            isolated = True
        if arg in OPTIONS_WITH_VALUE:
            next(args, None)
    return isolated, None


def _is_unisolated_command(arguments):
    isolated, entrypoint = _isolation_and_entrypoint(arguments)
    return (not isolated and entrypoint is not None
            and (entrypoint in {"-", "-c", "-m"} or entrypoint.endswith(".py")))


def _mask_generated_guard_blocks(source):
    """生成器の区画を、行番号を保ったまま空白に置き換える。閉じていない区画は検査を外さずに落とす。"""
    for begin, end in GENERATED_GUARD_BLOCKS:
        start = 0
        while (head := source.find(begin, start)) != -1:
            tail = source.find(end, head + len(begin))
            if tail == -1:
                raise AssertionError(f"生成器の区画が閉じていない: {begin}")
            tail += len(end)
            source = source[:head] + re.sub(r"[^\n]", " ", source[head:tail]) + source[tail:]
            start = tail
    return source


def _shell_violations(source):
    for match in COMMAND.finditer(source):
        tail = COMMAND_TAIL.match(source, match.end()).group().replace("\\\n", "")
        args = shlex.shlex(tail, posix=True, punctuation_chars="();|&`")
        args.whitespace_split = True
        try:
            if _is_unisolated_command(args):
                yield source.count("\n", 0, match.start()) + 1
        except ValueError:
            continue  # コマンドの形に見える散文や、閉じていない引用を除く。


def _json_violations(value, loc="$"):
    if isinstance(value, str):
        yield from (loc for _ in _shell_violations(value))
    elif isinstance(value, list):
        if value and value[0] == "python3" and all(isinstance(arg, str) for arg in value):
            if _is_unisolated_command(value[1:]):
                yield loc
        else:
            for index, item in enumerate(value):
                yield from _json_violations(item, f"{loc}[{index}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _json_violations(item, f"{loc}.{key}")


def _argv_nodes(node):
    if isinstance(node, (ast.List, ast.Tuple)):
        return node.elts
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _argv_nodes(node.left)
        if left is not None:
            right = _argv_nodes(node.right)
            return left + (right if right is not None else [node.right])
    return None


def _python_violations(source):
    nodes = list(ast.walk(ast.parse(source)))
    operands = {part for node in nodes if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add)
                for part in (node.left, node.right)}
    for node in nodes:
        if node in operands:
            continue  # + で連結された引数列は全体を検査する。
        argv = _argv_nodes(node)
        if argv is None or len(argv) < 2:
            continue
        command = argv[0]
        if ast.unparse(command) != "sys.executable" and not (isinstance(command, ast.Constant) and command.value == "python3"):
            continue
        isolated, _ = _isolation_and_entrypoint(
            arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None for arg in argv[1:]
        )
        if not isolated:
            yield node.lineno


def test_python_entrypoints_use_isolated_mode():
    violations = []
    for path in sorted(PLUGIN.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".json", ".py"}:
            continue
        if path.name == "CHANGELOG.md" or path == Path(__file__) or path.is_relative_to(VENDORED_FEEDBACK):
            continue
        source = path.read_text(encoding="utf-8")
        if path.suffix == ".md":
            source = _mask_generated_guard_blocks(source)
        locations = list(_json_violations(json.loads(source))) if path.suffix == ".json" else list(_shell_violations(source))
        if path.suffix == ".py":
            locations.extend(_python_violations(source))
        violations.extend(f"{path.relative_to(PLUGIN)}:{loc}: Python の隔離モードが無効" for loc in locations)
    assert not violations, "\n".join(violations)


@pytest.mark.parametrize(("arguments", "violation"), [
    ("-u x.py", True),
    ("-X utf8 x.py", True),
    ("-X -I x.py", True),
    ("-B -I x.py", False),
    ("-X utf8 -I x.py", False),
    ("-W ignore -I 'with space/x.py'", False),
    ("-- x.py -I", True),
    ("-m module -I", True),
    ("-c 'print(1)' -I", True),
    ("x.py -I", True),
    # 区画の外に手で書いたガードの呼び出しは、ほかの呼び出しと同じに扱う。
    (f'"{GUARD_RUNNER}" preview', True),
])
def test_shell_and_json_argument_order(arguments, violation):
    command = f"python3 {arguments}"
    assert bool(list(_shell_violations(f"`{command}`"))) is violation
    assert bool(list(_json_violations({"command": command}))) is violation
    assert bool(list(_json_violations(shlex.split(command)))) is violation


def test_generated_guard_block_is_left_to_its_own_contract():
    begin, end = GENERATED_GUARD_BLOCKS[0]
    source = (f"python3 a.py\n{begin}\n```bash\npython3 \"${{PLUGIN_ROOT}}/scripts/extract-plugin-root.py\" x\n"
              f"python3 \"{GUARD_RUNNER}\" preview\n```\n{end}\npython3 b.py\n")
    masked = _mask_generated_guard_blocks(source)
    assert masked.count("\n") == source.count("\n")
    # 区画の前後の呼び出しは元の行番号のまま見つかり、区画の中は見ない。
    assert list(_shell_violations(masked)) == [1, 8]


def test_unclosed_generated_guard_block_fails_closed():
    with pytest.raises(AssertionError, match="閉じていない"):
        _mask_generated_guard_blocks(f"{GENERATED_GUARD_BLOCKS[0][0]}\npython3 x.py\n")


def test_shell_continuation_checks_flags_before_entrypoint():
    assert list(_shell_violations("前置き\npython3 -X utf8 \\\n    x.py -I")) == [2]
    assert list(_shell_violations("python3 -B \\\n    -I x.py")) == []


@pytest.mark.parametrize(("expression", "violation"), [
    ('[sys.executable] + ["-u", "x.py"]', True),
    ('[sys.executable, "-B"] + ["-I"] + [str(script)]', False),
    ('[sys.executable, "-X", "utf8", "x.py", "-I"]', True),
    ('[sys.executable, "-X", "utf8", "-I", str(script)]', False),
    ('[sys.executable, "-I", str(script)] + args', False),
])
def test_child_python_argument_order(expression, violation):
    assert bool(list(_python_violations(f"subprocess.run({expression})"))) is violation
