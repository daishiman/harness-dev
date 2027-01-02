#!/usr/bin/env python3
# /// script
# name: test-command-shell-snippets
# version: 0.1.0
# purpose: command と SKILL.md の bash のコード片が bash と zsh のどちらでも同じ引数を渡すことを確かめる。/spec-compile の入力健全性ゲートのコード片を一時の project で実際に走らせ、paths を 1 回だけ呼ぶこと、--out-dir の有無で正しい場所を受け取ること、project の外の出力先で C03 の前に止まることを見る。あわせて、引用符の外の ${X:+...} と、空白を含む変数の語分割に頼る書き方を静的に禁じる。
# inputs:
#   - argv: pytest 収集 (引数なし)
# outputs:
#   - pytest 結果
#   - exit: 0=PASS / 非0=FAIL
# contexts: [C, E]
# network: false
# write-scope: none (tmp_path のみ)
# dependencies: []
# requires-python: ">=3.9"
# ///
"""command の bash のコード片を、bash と zsh で同じに動く形に保つ試験。

zsh は引用符の外のパラメータ展開を語分割しない。``${OUT_DIR:+--out-dir "$OUT_DIR"}`` は bash では
2 語に分かれるが、zsh では ``--out-dir build/spec`` の 1 語になり、``paths`` が引数を拒んで出力先が空になる。
Claude Code の Bash は利用者の login shell (macOS の既定は zsh) で動くので、両方で走らせて確かめる。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SPEC_COMPILE = PLUGIN / "commands" / "spec-compile.md"
COMPILER = PLUGIN / "skills" / "run-system-spec-compile" / "scripts" / "compile-spec-doc.py"
FIXTURES = PLUGIN / "skills" / "run-system-spec-compile" / "fixtures"
FENCE = re.compile(r"^```(?:bash|sh|zsh|shell)[ \t]*\n(.*?)^```", re.M | re.S)
GATE_HEADING = "## 入力健全性ゲートの実行コード"


# --------------------------------------------------------------------------- #
# 静的な検査                                                                    #
# --------------------------------------------------------------------------- #
def _assigned_with_spaces(code: str) -> set[str]:
    """引用符付きで空白を含む値を代入された変数 (``ARGS="--a b"`` の ARGS)。

    代入は行頭のほか ``&&``・``||``・``;``・``(`` の後や ``then``・``do``・``else`` の後にも書ける。
    """
    pattern = re.compile(r"""(?m)(?:^|[;&|(]|\b(?:then|do|else|export|local))[ \t]*([A-Za-z_]\w*)=(["'])(.*?)\2""")
    return {m.group(1) for m in pattern.finditer(code) if re.search(r"\s", m.group(3))}


def shell_findings(code: str) -> list[tuple[int, str]]:
    """引用符の外で、bash と zsh が別の語に分ける展開を探す (行番号はコード片の中の 1 起点)。

    文脈は引用符の外 (U)・二重引用符 (D)・単引用符 (S)・コマンド置換 (C、中は引用符の外と同じ) の
    stack で追う。二重引用符の中の ``$(...)`` は新しい引用符の外の文脈になる。
    """
    multi = _assigned_with_spaces(code)
    findings: list[tuple[int, str]] = []
    stack = ["U"]
    line, i, word_start = 1, 0, True
    while i < len(code):
        char, top = code[i], stack[-1]
        if char == "\n":
            line += 1
        if top == "S":
            if char == "'":
                stack.pop()
            i += 1
            continue
        if char == "\\":
            i += 2
            continue
        if top in ("U", "C") and char == "#" and word_start:
            while i < len(code) and code[i] != "\n":
                i += 1
            continue
        if top in ("U", "C") and char == "'":
            stack.append("S")
        elif char == '"':
            stack.pop() if top == "D" else stack.append("D")
        elif code.startswith("$(", i) and not code.startswith("$((", i):
            stack.append("C")
            i += 2
            word_start = True
            continue
        elif char == ")" and top == "C":
            stack.pop()
        elif char == "$" and top in ("U", "C"):
            alternate = re.match(r"\$\{([A-Za-z_]\w*)(:?\+)", code[i:])
            if alternate:
                findings.append((line, f"引用符の外の ${{{alternate.group(1)}{alternate.group(2)}...}}"))
            name = re.match(r"\$\{?([A-Za-z_]\w*)", code[i:])
            if name and name.group(1) in multi:
                findings.append((line, f"空白を含む ${name.group(1)} を引用符なしで展開 (語分割に頼る)"))
        word_start = char in " \t\n;|&("
        i += 1
    return findings


def _snippet_files() -> list[Path]:
    return sorted([*PLUGIN.glob("commands/*.md"), *PLUGIN.glob("skills/*/SKILL.md")])


def test_command_and_skill_snippets_do_not_rely_on_word_splitting():
    files = _snippet_files()
    assert SPEC_COMPILE in files and len(files) > 5
    found = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        for fence in FENCE.finditer(text):
            offset = text[: fence.start(1)].count("\n")
            found += [f"{path.relative_to(PLUGIN)}:{offset + line}: {message}" for line, message in shell_findings(fence.group(1))]
    assert found == []


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        # 起点の spec-compile.md:52 の書き方 (二重引用符の中のコマンド置換は引用符の外)
        ('SPEC_OUT_DIR="$(python3 -I "$COMPILER" paths ${OUT_DIR:+--out-dir "$OUT_DIR"} --field out_dir)"\n', 1),
        ('python3 x ${OUT_DIR+--out-dir "$OUT_DIR"}\n', 1),
        ('ARGS="--out-dir build/spec"\npython3 x $ARGS\n', 1),
        ('ARGS="--out-dir build/spec"\npython3 x ${ARGS}\n', 1),
        ('[ -n "$OUT_DIR" ] && OUT_ARGS="--out-dir $OUT_DIR"\npython3 x $OUT_ARGS\n', 1),
        ('if true; then export ARGS="a b"; fi\npython3 x $ARGS\n', 1),
        ('OUT_ARGS=()\n[ -n "$OUT_DIR" ] && OUT_ARGS=(--out-dir "$OUT_DIR")\npython3 x "${OUT_ARGS[@]}"\n', 0),
        ('X="${OUT_DIR:+set}"\necho "$X"\n', 0),
        ("echo '${OUT_DIR:+--out-dir}'\n", 0),
        ('# ${OUT_DIR:+...} は使わない\nARGS="a b"\necho "$ARGS"\n', 0),
    ],
)
def test_the_static_check_finds_the_shapes_bash_and_zsh_split_differently(code, expected):
    assert len(shell_findings(code)) == expected


# --------------------------------------------------------------------------- #
# /spec-compile のコード片を bash と zsh で走らせる                              #
# --------------------------------------------------------------------------- #
def _gate_snippet() -> str:
    text = SPEC_COMPILE.read_text(encoding="utf-8")
    section = text[text.index(GATE_HEADING):]
    fence = FENCE.search(section)
    assert fence, "入力健全性ゲートの bash のコード片が無い"
    return fence.group(1)


def _shell(name: str) -> list[str]:
    path = shutil.which(name)
    if path is None:
        pytest.skip(f"{name} がこの環境に無いため、{name} での実行を確かめられない")
    # 利用者の rc ファイルを読まない (試験の結果を手元の設定に依らせない)。
    return [path, "--norc", "--noprofile"] if name == "bash" else [path, "-f"]


def _project(tmp_path: Path) -> Path:
    root = (tmp_path / "project").resolve()
    (root / "system-spec").mkdir(parents=True)
    for name in ("spec-state.json", "fetched-references.json"):
        shutil.copy(FIXTURES / name, root / "system-spec" / name)
    return root


def _run_snippet(shell: list[str], tmp_path: Path, out_dir: str | None) -> tuple[subprocess.CompletedProcess, list[str]]:
    """コード片の後に受け取った値を出す行を足して走らせ、python3 の呼び出しを記録する。"""
    root = _project(tmp_path)
    shim = tmp_path / "bin"
    shim.mkdir()
    log = tmp_path / "python3-calls.log"
    wrapper = shim / "python3"
    # -B: コード片の python3 は -I で起動するので PYTHONDONTWRITEBYTECODE が効かない。validator が import する
    # scripts/_knowledge_input.py の bytecode を plugin の中に書かないよう、本物の python に -B を渡す
    wrapper.write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{log}"\nexec "{sys.executable}" -B "$@"\n', encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    script = tmp_path / "gate.sh"
    script.write_text(
        _gate_snippet() + 'printf "RESOLVED:%s\\n" "$SPEC_STATE" "$SPEC_REFERENCES" "$SPEC_OUT_DIR"\n',
        encoding="utf-8",
    )
    env = {k: v for k, v in os.environ.items() if k not in {"BASH_ENV", "ENV", "ZDOTDIR", "OUT_DIR"}}
    env.update(PATH=f"{shim}{os.pathsep}{env.get('PATH', '')}", CLAUDE_PLUGIN_ROOT=str(PLUGIN), CLAUDE_PROJECT_DIR=str(root))
    if out_dir is not None:
        env["OUT_DIR"] = out_dir
    process = subprocess.run([*shell, str(script)], cwd=tmp_path, env=env, capture_output=True, text=True, check=False)
    calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return process, calls


def _expected(root: Path, *args: str) -> list[str]:
    output = subprocess.check_output(
        [sys.executable, "-I", "-B", str(COMPILER), "paths", "--repo-root", str(root), *args], text=True
    )
    values = json.loads(output)
    return [values["spec_state"], values["references"], values["out_dir"]]


@pytest.mark.parametrize("shell_name", ["bash", "zsh"])
@pytest.mark.parametrize("out_dir", [None, "build/spec"], ids=["default", "build-spec"])
def test_the_gate_snippet_resolves_the_same_paths_in_bash_and_zsh(tmp_path, shell_name, out_dir):
    shell = _shell(shell_name)
    process, calls = _run_snippet(shell, tmp_path, out_dir)
    root = (tmp_path / "project").resolve()
    resolved = [line.removeprefix("RESOLVED:") for line in process.stdout.splitlines() if line.startswith("RESOLVED:")]
    assert resolved == _expected(root, *(("--out-dir", out_dir) if out_dir else ())), process.stderr
    assert resolved[2] == str(root / (out_dir or "system-spec"))
    # 文の「1 回の呼び出しで解き」と揃える。値の取り出し (python3 -I -c) は paths を呼ばない。
    assert [call for call in calls if " paths " in f" {call} "] == [
        f"-I {COMPILER} paths --repo-root {root} --require-evaluable" + (f" --out-dir {out_dir}" if out_dir else "")
    ]
    assert any("validate-coverage-matrix.py" in call for call in calls)
    assert any("validate-source-citation.py" in call for call in calls)


@pytest.mark.parametrize("shell_name", ["bash", "zsh"])
@pytest.mark.parametrize("out_dir", ["../outside", "/"], ids=["dotdot", "absolute"])
def test_the_gate_snippet_stops_before_the_gates_when_paths_fails(tmp_path, shell_name, out_dir):
    """出力先が project の外なら paths が非 0 を返し、ゲートも C03 も走らせずに止まる。"""
    shell = _shell(shell_name)
    process, calls = _run_snippet(shell, tmp_path, out_dir)
    assert process.returncode == 1
    assert "RESOLVED:" not in process.stdout
    assert "評価できない" in process.stderr
    assert not any("validate-" in call for call in calls)
