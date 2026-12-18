#!/usr/bin/env python3
# /// script
# name: test-system-spec-location-contract
# version: 0.1.0
# purpose: run-dev-graph-system-spec の SKILL.md が述べる取込元の場所と止まるときの文が、build-evaluation-context.py の照合 (`<repo-root>/system-spec`) とその文に一致することを確かめる。場所を動かした project で実際に止まる文も照らし、隣に system-spec-harness があれば compile の既定の出力先が同じ名前であることも見る。既定の場所が実の dir のときは取り込み、既定の名前の symlink のときは C24 が止めることと、その文を SKILL.md と /spec-compile が引くことも見る。
# inputs:
#   - argv: pytest 収集 (引数なし)
# outputs:
#   - pytest 結果
#   - exit: 0=PASS / 非0=FAIL
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.9"
# ///
"""run-dev-graph-system-spec が述べる取込元の場所を、build-evaluation-context.py の照合に揃える。

取込元は C24 receipt の `content_roots.system_spec` で、照合はそれが `<repo-root>/system-spec`
であることを求める。SKILL.md はこの照合の言葉で場所を述べ、止まるときの文をそのまま引く。
system-spec-harness の compile が既定で書く場所も同じ名前であることを、隣の plugin があれば照らす。
C24 (resolve-repo-context.py) は content root の途中の symlink を拒むので、``<repo-root>/system-spec`` が
symlink だと compile と C05 は通っても dev-graph は止まる。この制限と止まるときの文も、文書がコードから引く。
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills/run-dev-graph-system-spec/SKILL.md"
PREPARE = PLUGIN / "skills/run-dev-graph-system-spec/scripts/build-evaluation-context.py"
RESOLVE = PLUGIN / "scripts/resolve-repo-context.py"
HARNESS = PLUGIN.parent / "system-spec-harness"
COMPILER = HARNESS / "skills/run-system-spec-compile/scripts/compile-spec-doc.py"
SPEC_COMPILE = HARNESS / "commands/spec-compile.md"
CODE_SPAN = re.compile(r"`([^`\n]+)`")


def location_rule(source: str) -> tuple[str, str]:
    """`spec != root / "<dir>"` を条件に持つ if と、その本体が投げる ValueError の文を返す。"""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.If):
            continue
        for compare in ast.walk(node.test):
            if not (isinstance(compare, ast.Compare) and isinstance(compare.ops[0], ast.NotEq)):
                continue
            right = compare.comparators[0]
            if (isinstance(right, ast.BinOp) and isinstance(right.op, ast.Div)
                    and isinstance(right.left, ast.Name) and right.left.id == "root"
                    and isinstance(right.right, ast.Constant) and isinstance(right.right.value, str)):
                raised = node.body[0]
                assert isinstance(raised, ast.Raise) and isinstance(raised.exc, ast.Call)
                found.append((right.right.value, raised.exc.args[0].value))
    assert len(found) == 1, f"照合の if が一つに定まらない: {found}"
    return found[0]


@pytest.fixture(scope="module")
def rule() -> tuple[str, str]:
    return location_rule(PREPARE.read_text(encoding="utf-8"))


def skill_text() -> str:
    return SKILL.read_text(encoding="utf-8")


def symlink_message() -> str:
    """C24 が content root の symlink を拒むときの文の、固定の頭 (``if reject_leaf_symlink:`` の raise)。"""
    found = []
    for node in ast.walk(ast.parse(RESOLVE.read_text(encoding="utf-8"))):
        if isinstance(node, ast.If) and isinstance(node.test, ast.Name) and node.test.id == "reject_leaf_symlink":
            raised = node.body[0]
            assert isinstance(raised, ast.Raise) and isinstance(raised.exc, ast.Call)
            text = raised.exc.args[0]
            assert isinstance(text, ast.JoinedStr) and isinstance(text.values[0], ast.Constant)
            found.append(text.values[0].value)
    assert len(found) == 1, f"symlink を拒む if が一つに定まらない: {found}"
    return found[0]


def test_the_skill_states_that_c24_rejects_a_symlinked_default_place(rule):
    dirname, _ = rule
    quoted = f"`{symlink_message()}content_roots.system_spec=<repo-root>/{dirname}`"
    lines = [line for line in skill_text().splitlines() if quoted in line]
    assert len(lines) == 1, f"SKILL.md が C24 の symlink の文を引いていない: {quoted}"
    assert "symlink" in lines[0] and "compile" in lines[0] and "C05" in lines[0]


@pytest.mark.skipif(not SPEC_COMPILE.is_file(), reason="system-spec-harness が隣にない")
def test_spec_compile_states_that_dev_graph_rejects_a_symlinked_default_place(rule):
    dirname, _ = rule
    rows = [line for line in SPEC_COMPILE.read_text(encoding="utf-8").splitlines()
            if line.startswith("| `--out-dir")]
    assert len(rows) == 1
    assert f"`{symlink_message()}content_roots.system_spec=<project>/{dirname}`" in rows[0]


def test_the_check_and_its_message_name_the_same_place(rule):
    dirname, message = rule
    assert f"<repo-root>/{dirname}" in message


def test_the_preflight_step_quotes_the_check(rule):
    dirname, message = rule
    steps = [line for line in skill_text().splitlines() if "--preflight" in line]
    assert len(steps) == 1, steps
    step = steps[0]
    assert f"`{message}`" in step
    assert "`content_roots.system_spec`" in step
    assert f"`<repo-root>/{dirname}`" in step
    assert "--out-dir" in step, "--out-dir で書いた docset を取り込まないことを述べる"


def test_skill_names_the_spec_dir_only_as_the_checked_place(rule):
    dirname, _ = rule
    path_like = re.compile(rf"(?<![\w-]){re.escape(dirname)}(/|$)")
    loose = []
    for number, line in enumerate(skill_text().splitlines(), 1):
        for span in CODE_SPAN.findall(line):
            if path_like.search(span) and f"<repo-root>/{dirname}" not in span:
                loose.append(f"{number}: `{span}`")
    assert loose == [], "取込元は照合と同じ `<repo-root>/system-spec` の形で書く"


@pytest.mark.skipif(not COMPILER.is_file(), reason="system-spec-harness が隣にない")
def test_compile_writes_by_default_where_dev_graph_reads(rule):
    dirname, _ = rule
    defaults = [node.value.value for node in ast.walk(ast.parse(COMPILER.read_text(encoding="utf-8")))
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
                and any(isinstance(t, ast.Name) and t.id == "DEFAULT_SPEC_DIRNAME" for t in node.targets)]
    assert defaults == [dirname]
    rows = [line for line in SPEC_COMPILE.read_text(encoding="utf-8").splitlines()
            if line.startswith("| `--out-dir")]
    assert len(rows) == 1
    assert "run-dev-graph-system-spec" in rows[0] and f"`<project>/{dirname}`" in rows[0]


@pytest.fixture
def caller_repo(tmp_path):
    root = tmp_path / "caller repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "-q", "--allow-empty",
                    "-m", "fixture"], check=True)
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    return root, tmp_path / "context.json", env


def write_receipt(repo) -> None:
    root, receipt, env = repo
    proc = subprocess.run([sys.executable, "-B", str(RESOLVE), "--repo-root", str(root), "--mode", "write"],
                          env=env, check=True, capture_output=True, text=True)
    receipt.write_text(proc.stdout)


def prepare(repo, *action):
    root, receipt, env = repo
    return subprocess.run([sys.executable, "-B", str(PREPARE), "--context-receipt", str(receipt), *action],
                          cwd=root, env=env, capture_output=True, text=True, check=False)


def write_docset(directory: Path) -> None:
    directory.mkdir(parents=True)
    (directory / "index.md").write_text("# specification\n")
    (directory / "compile-provenance.json").write_text("{}\n")


def test_preflight_stops_with_the_quoted_message_when_the_root_moves(caller_repo, rule):
    root, _, _ = caller_repo
    _, message = rule
    config = root / ".dev-graph/config.json"
    config.parent.mkdir()
    config.write_text(json.dumps({"content_roots": {"system_spec": "build/spec"}}))
    write_receipt(caller_repo)
    proc = prepare(caller_repo, "--preflight")
    assert proc.returncode == 1 and proc.stdout == ""
    assert message in proc.stderr
    assert f"`{message}`" in skill_text()


def resolve(repo) -> subprocess.CompletedProcess:
    root, _, env = repo
    return subprocess.run([sys.executable, "-B", str(RESOLVE), "--repo-root", str(root), "--mode", "write"],
                          env=env, capture_output=True, text=True, check=False)


@pytest.mark.parametrize("form", ["real-dir", "symlink"])
def test_the_default_place_is_imported_only_as_a_real_dir(caller_repo, rule, form):
    """既定の場所が実の dir なら取り込み、既定の名前の symlink なら C24 が文書の引く文で止める。"""
    root, receipt, _ = caller_repo
    dirname, _ = rule
    if form == "real-dir":
        write_docset(root / dirname)
    else:
        write_docset(root / "build/spec")
        (root / dirname).symlink_to(root / "build/spec", target_is_directory=True)
    proc = resolve(caller_repo)
    if form == "real-dir":
        assert proc.returncode == 0, proc.stderr
        receipt.write_text(proc.stdout)
        assert prepare(caller_repo, "--preflight").returncode == 0
        accepted = prepare(caller_repo, "--new-report")
        assert accepted.returncode == 0, accepted.stderr
        assert json.loads(accepted.stdout)["spec_dir"] == str(root / dirname)
        return
    assert proc.returncode == 1 and proc.stdout == ""
    stated = f"{symlink_message()}content_roots.system_spec="
    assert stated in proc.stderr and proc.stderr.strip().endswith(f"/{dirname}"), proc.stderr
    if COMPILER.is_file():  # compile は同じ symlink を実パスへ解いて通る (文書が「compile は通る」と書く根拠)
        paths = subprocess.run([sys.executable, "-B", str(COMPILER), "paths", "--repo-root", str(root)],
                               capture_output=True, text=True, check=False)
        assert paths.returncode == 0, paths.stderr
        assert Path(json.loads(paths.stdout)["out_dir"]) == (root / "build/spec").resolve()


def test_a_docset_written_elsewhere_is_not_evaluated(caller_repo):
    root, _, _ = caller_repo
    write_docset(root / "build/spec")
    write_receipt(caller_repo)
    assert prepare(caller_repo, "--preflight").returncode == 0
    proc = prepare(caller_repo, "--new-report")
    assert proc.returncode == 1 and proc.stdout == ""
    assert "run compile before evaluation" in proc.stderr

    write_docset(root / "system-spec")
    accepted = prepare(caller_repo, "--new-report")
    assert accepted.returncode == 0, accepted.stderr
    assert json.loads(accepted.stdout)["spec_dir"] == str(root / "system-spec")
