#!/usr/bin/env python3
# /// script
# name: test-guard-compiled-out-dir
# version: 0.1.0
# purpose: /spec-compile --out-dir で書いた docset の確定章も、既定の場所の確定章と同じに C11 hook が守ることを確かめる。実際の compile の出力を使い、Write/Edit/MultiEdit/Bash の上書きが止まること、compile の出力でない dir と写した docset の .md は止めないこと、入力を書き換えた後も守ること、system-spec が symlink でも守ること、証跡を照らせない dir (壊れた JSON・読めない・形が違う・読めない dir) では確定章にあたりうる .md を止めることを見る。
# inputs:
#   - argv: pytest 経由 (直接 argv は取らない)
# outputs:
#   - stdout: pytest 結果
#   - exit: 0=PASS / 非0=FAIL
# contexts: [C, E]
# network: false
# write-scope: none (tmp_path のみ)
# dependencies: []
# requires-python: ">=3.9"
# ///
"""--out-dir の docset と C11 hook の結合試験。

hook は既定の場所 (system-spec/) の章を `system-spec` というパスの区切りで見分ける。--out-dir で
build/spec に書いた章は区切りに現れないので、compile-provenance.json が記録した書き先で見分ける。
記録の照合は compile-spec-doc.py の compiled_docset_state が受け持つ (hook は同じ検証を持たない)。
状態は 4 つで、証跡が無い (absent) と、記録の書き先が別と確かめた (elsewhere) ときだけ docset でない。
証跡はあるのに照らせない (unverifiable) ときは、確定章にあたりうる .md への書込みを止める。
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[2]
HOOK = PLUGIN / "hooks" / "guard-confirmed-chapter-overwrite.py"
COMPILER = PLUGIN / "skills" / "run-system-spec-compile" / "scripts" / "compile-spec-doc.py"
FIXTURES = PLUGIN / "skills" / "run-system-spec-compile" / "fixtures"

_spec = importlib.util.spec_from_file_location("guard_hook_out_dir", HOOK)
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)


def _project(tmp_path: Path, *, out_dir: str | None = "build/spec", inputs: str = "system-spec") -> Path:
    root = (tmp_path / "project").resolve()
    (root / inputs).mkdir(parents=True)
    for name in ("spec-state.json", "fetched-references.json"):
        shutil.copy(FIXTURES / name, root / inputs / name)
    if inputs != "system-spec":
        (root / "system-spec").symlink_to(root / inputs, target_is_directory=True)
    args = ["--out-dir", out_dir] if out_dir else []
    subprocess.run(
        [sys.executable, "-I", "-B", str(COMPILER), "compile", "--repo-root", str(root),
         "--spec", str(root / "system-spec" / "spec-state.json"),
         "--references", str(root / "system-spec" / "fetched-references.json"),
         "--out-dir", str(root / (out_dir or "system-spec"))],
        check=True, capture_output=True, text=True,
    )
    return root


def _tool(root: Path, tool: str, file_path: str) -> int:
    return guard.decide({"tool_name": tool, "tool_input": {"file_path": file_path}}, root)[0]


def _bash(root: Path, command: str) -> int:
    return guard.decide({"tool_name": "Bash", "tool_input": {"command": command}}, root)[0]


@pytest.fixture
def project(tmp_path):
    root = _project(tmp_path)
    assert "status: confirmed" in (root / "build" / "spec" / "security.md").read_text(encoding="utf-8")
    return root


@pytest.mark.parametrize("tool", ["Write", "Edit", "MultiEdit"])
@pytest.mark.parametrize("chapter", ["security.md", "00-requirements-definition.md"])
def test_a_confirmed_chapter_in_the_out_dir_is_protected_like_the_default(project, tool, chapter):
    assert _tool(project, tool, f"build/spec/{chapter}") == 2
    assert _tool(project, tool, str(project / "build" / "spec" / chapter)) == 2


@pytest.mark.parametrize(
    "command",
    [
        "echo x > build/spec/security.md",
        "sed -i '' 's/a/b/' build/spec/security.md",
        "cp /tmp/other.md build/spec/security.md",
        "cp /tmp/security.md build/spec/",
        "rm -r build/spec",
        "rm -r build",
        "sed -i '' 's/a/b/' build/spec/*.md",
        "python3 -c \"open('build/spec/security.md', 'w').write('x')\"",
        "OUT=build/spec; echo x > $OUT/security.md",
        "OUT=build/spec; sed -i '' 's/a/b/' $OUT/*.md",
        "find build/spec -name '*.md' -exec sed -i '' 's/a/b/' {} +",
    ],
)
def test_a_bash_overwrite_of_the_out_dir_is_blocked(project, command):
    assert _bash(project, command) == 2


@pytest.mark.parametrize(
    "command",
    [
        "cat build/spec/security.md > notes.txt",
        "grep -n status build/spec/*.md > /tmp/status.txt",
        "cp build/spec/security.md /tmp/security.md",
        "echo x > build/spec/new-chapter.md",
    ],
)
def test_reading_the_out_dir_or_adding_a_new_file_is_not_blocked(project, command):
    assert _bash(project, command) == 0


def test_new_and_generated_files_in_the_out_dir_are_not_blocked(project):
    assert _tool(project, "Write", "build/spec/new-chapter.md") == 0
    assert _tool(project, "Write", "build/spec/index.md") == 0


def test_a_markdown_outside_any_compile_output_is_not_blocked(project):
    notes = project / "notes"
    notes.mkdir()
    shutil.copy(project / "build" / "spec" / "security.md", notes / "security.md")
    assert _tool(project, "Write", "notes/security.md") == 0
    assert _bash(project, "echo x > notes/security.md") == 0
    assert _bash(project, "sed -i '' 's/a/b/' notes/*.md") == 0


def test_a_copied_docset_is_not_the_compile_output(project):
    """写した docset の証跡は元の書き先 (build/spec) を記録しているので、写し先の章は守らない。"""
    shutil.copytree(project / "build" / "spec", project / "archive" / "spec")
    assert _tool(project, "Write", "archive/spec/security.md") == 0
    assert _bash(project, "sed -i '' 's/a/b/' archive/spec/*.md") == 0
    assert _tool(project, "Write", "build/spec/security.md") == 2


def test_the_out_dir_stays_protected_after_its_inputs_change(project):
    """入力を書き換えた docset は評価できないが、確定章の保護は外さない (再オープンだけが保護を緩める)。"""
    state_path = project / "system-spec" / "spec-state.json"
    state_path.write_text(state_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert _tool(project, "Write", "build/spec/security.md") == 2
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["matrix"]["security"]["web"] = {"state": "未収集", "reopened_from": "確定", "reopen_reason": "R4-reopen"}
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    assert _tool(project, "Write", "build/spec/security.md") == 0


def test_an_old_provenance_that_records_the_location_still_protects(project):
    provenance = project / "build" / "spec" / "compile-provenance.json"
    data = json.loads(provenance.read_text(encoding="utf-8"))
    del data["inputs"]
    provenance.write_text(json.dumps(data), encoding="utf-8")
    assert _tool(project, "Write", "build/spec/security.md") == 2


_DRAFT = "---\nstatus: draft\ncategory: notes\n---\n# 下書き\n"
_UNVERIFIABLE_PAYLOADS = {
    "broken-json": "{",
    "not-object": "[]",
    "paths-null": '{"paths": null}',
    "no-paths": '{"source_version": "compile-v1:x"}',
    "wrong-shape": '{"paths": {"out_dir": "build/spec"}}',
}
# 確定章にあたる .md への書込み (Write・Edit・MultiEdit と、静的・glob・dir の Bash)。
_CHAPTER_WRITES = [
    ("Write", "build/spec/security.md"),
    ("Edit", "build/spec/security.md"),
    ("MultiEdit", "build/spec/00-requirements-definition.md"),
    ("Bash", "echo x > build/spec/security.md"),
    ("Bash", "sed -i '' 's/a/b/' build/spec/*.md"),
    ("Bash", "rm -r build"),
]


def _decide(root: Path, tool: str, target: str) -> int:
    return _bash(root, target) if tool == "Bash" else _tool(root, tool, target)


@pytest.mark.parametrize("payload", list(_UNVERIFIABLE_PAYLOADS.values()), ids=list(_UNVERIFIABLE_PAYLOADS))
def test_a_provenance_that_cannot_be_checked_protects_the_confirmed_chapters(project, payload):
    """証跡はあるのに照らせない dir では、確定章にあたる .md への書込みを止める。

    L5h まではこの形を「docset でない」として通していた (誤爆回避)。照らせないことと、別の書き先と
    確かめたことを分けていなかったので、証跡が壊れるだけで確定章の保護が外れた。照らせない証跡は
    compile をやり直せば直り、止めても入力は壊れない。新しいファイル・生成物・draft の章は通す。
    """
    docset = project / "build" / "spec"
    (docset / "compile-provenance.json").write_text(payload, encoding="utf-8")
    (docset / "draft.md").write_text(_DRAFT, encoding="utf-8")
    for tool, target in _CHAPTER_WRITES:
        assert _decide(project, tool, target) == 2, (tool, target)
    assert _tool(project, "Write", "build/spec/new-chapter.md") == 0
    assert _tool(project, "Write", "build/spec/index.md") == 0
    assert _tool(project, "Edit", "build/spec/draft.md") == 0
    assert _bash(project, "echo x > build/spec/draft.md") == 0
    assert _bash(project, "cat build/spec/security.md > notes.txt") == 0


def test_the_unverifiable_diagnosis_names_the_cause_and_the_remedy(project):
    (project / "build" / "spec" / "compile-provenance.json").write_text("{", encoding="utf-8")
    code, reason = guard.decide({"tool_name": "Write", "tool_input": {"file_path": "build/spec/security.md"}}, project)
    assert code == 2
    assert "確定章か確かめられない" in reason and "compile-provenance.json を読めない" in reason
    assert "compile を再実行して生成証跡を書き直す" in reason


def test_a_reopened_chapter_is_not_released_in_an_unverifiable_dir(project):
    """照らせない dir では、どの spec-state が正本か決められないので、再オープンでも緩めない。

    照らせる docset (match) の章は再オープンで書ける (test_the_out_dir_stays_protected_after_its_inputs_change)。
    """
    state_path = project / "system-spec" / "spec-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["matrix"]["security"]["web"] = {"state": "未収集", "reopened_from": "確定", "reopen_reason": "R4-reopen"}
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    assert _tool(project, "Write", "build/spec/security.md") == 0
    (project / "build" / "spec" / "compile-provenance.json").write_text("{", encoding="utf-8")
    assert _tool(project, "Write", "build/spec/security.md") == 2


@pytest.mark.parametrize("form", ["directory", "dangling-symlink"])
def test_a_provenance_that_is_not_a_regular_file_is_unverifiable(project, form):
    provenance = project / "build" / "spec" / "compile-provenance.json"
    provenance.unlink()
    if form == "directory":
        provenance.mkdir()
    else:
        provenance.symlink_to(project / "missing-provenance.json")
    for tool, target in _CHAPTER_WRITES:
        assert _decide(project, tool, target) == 2, (tool, target)


def _permissions_enforced(tmp_path: Path) -> str:
    """chmod 000 が読み込みを止める環境か。止めないなら skip の理由を返す。"""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return "root は chmod 000 のファイルも読めるので、読めない証跡を作れない"
    probe = tmp_path / "permission-probe"
    probe.write_text("x", encoding="utf-8")
    probe.chmod(0)
    try:
        probe.read_text(encoding="utf-8")
    except PermissionError:
        return ""
    finally:
        probe.chmod(0o644)
    return "この環境では chmod 000 が読み込みを止めない"


@pytest.fixture
def lock(tmp_path):
    """パスを chmod 000 にし、試験の後で戻す。権限が効かない環境では skip する。"""
    reason = _permissions_enforced(tmp_path)
    if reason:
        pytest.skip(reason)
    locked: list[tuple[Path, int]] = []

    def _lock(path: Path) -> None:
        locked.append((path, path.stat().st_mode & 0o777))
        path.chmod(0)

    yield _lock
    for path, mode in reversed(locked):
        path.chmod(mode)


def test_an_unreadable_provenance_protects_the_confirmed_chapters(project, lock):
    lock(project / "build" / "spec" / "compile-provenance.json")
    for tool, target in _CHAPTER_WRITES:
        assert _decide(project, tool, target) == 2, (tool, target)
    assert _tool(project, "Write", "build/spec/new-chapter.md") == 0


def test_an_unreadable_docset_dir_protects_its_markdown(project, lock):
    """dir を読めないと、証跡も章も確かめられない (探す段階の PermissionError)。hook は落ちずに止める。"""
    lock(project / "build" / "spec")
    for tool, target in _CHAPTER_WRITES:
        assert _decide(project, tool, target) == 2, (tool, target)


def test_an_unlistable_dir_inside_a_removed_dir_blocks_the_removal(project, lock):
    """rm -r の対象の中に列挙できない dir があれば、その中に確定章が無いと言えないので止める。

    列挙できる dir は中の .md を一つずつ判定するので、docset でない dir の削除は通る。
    """
    locked = project / "scratch" / "locked"
    locked.mkdir(parents=True)
    plain = project / "plain" / "sub"
    plain.mkdir(parents=True)
    (plain / "memo.md").write_text("# メモ\n", encoding="utf-8")
    lock(project / "build" / "spec")
    lock(locked)
    assert _bash(project, "rm -r build") == 2
    assert _bash(project, "rm -r scratch") == 2
    assert _bash(project, "rm -r plain") == 0


def test_a_permission_error_while_probing_is_unverifiable(project, monkeypatch):
    """探す段階 (証跡の lstat・stat) の PermissionError を、許可にも処理されない例外にもしない。

    chmod の効かない環境 (root) でも同じ経路を通すため、OS の呼び出しで権限エラーを起こす。
    """
    real_lstat, real_stat = os.lstat, os.stat

    def denied(real):
        def call(path, *args, **kwargs):
            if str(path).endswith("compile-provenance.json"):
                raise PermissionError(13, "Permission denied", str(path))
            return real(path, *args, **kwargs)
        return call

    monkeypatch.setattr(guard.os, "lstat", denied(real_lstat))
    for tool, target in _CHAPTER_WRITES:
        assert _decide(project, tool, target) == 2, (tool, target)
    monkeypatch.setattr(guard.os, "lstat", real_lstat)
    monkeypatch.setattr(guard.os, "stat", denied(real_stat))
    assert _tool(project, "Write", "build/spec/security.md") == 2


def test_a_permission_error_while_reading_a_chapter_is_unverifiable(project, monkeypatch):
    """守る docset の中で章を stat できないときは、確定章か確かめられないので止める (既定の場所も同じ)。"""
    root_default = project
    real_stat = os.stat

    def call(path, *args, **kwargs):
        if str(path).endswith("security.md"):
            raise PermissionError(13, "Permission denied", str(path))
        return real_stat(path, *args, **kwargs)

    monkeypatch.setattr(guard.os, "stat", call)
    assert _tool(root_default, "Write", "build/spec/security.md") == 2
    assert _bash(root_default, "echo x > build/spec/security.md") == 2
    assert _tool(root_default, "Write", "notes/security.md") == 0


@pytest.mark.parametrize(
    "case, expected",
    [
        ("absent", "absent"),
        ("elsewhere", "elsewhere"),
        ("match", "match"),
        ("old-without-inputs", "match"),
        ("broken-json", "unverifiable"),
        ("paths-null", "unverifiable"),
        ("out-dir-escapes-the-project", "unverifiable"),
    ],
)
def test_the_compiler_names_the_docset_state(project, tmp_path, case, expected):
    """compile の compiled_docset_state が返す 4 つの状態 (hook はこれをそのまま使う)。"""
    compiler = guard._compiler()
    docset = project / "build" / "spec"
    provenance = docset / "compile-provenance.json"
    directory = docset
    if case == "absent":
        directory = project / "notes"
        directory.mkdir()
    elif case == "elsewhere":
        directory = project / "archive" / "spec"
        shutil.copytree(docset, directory)
    elif case == "old-without-inputs":
        data = json.loads(provenance.read_text(encoding="utf-8"))
        del data["inputs"]
        provenance.write_text(json.dumps(data), encoding="utf-8")
    elif case == "broken-json":
        provenance.write_text("{", encoding="utf-8")
    elif case == "paths-null":
        provenance.write_text('{"paths": null}', encoding="utf-8")
    elif case == "out-dir-escapes-the-project":
        outside = tmp_path / "outside"
        shutil.move(str(project / "build"), str(outside))
        (project / "build").symlink_to(outside, target_is_directory=True)
        directory = project / "build" / "spec"
    state, detail = compiler.compiled_docset_state(directory, project)
    assert state == expected, detail
    assert bool(detail) == (expected in ("elsewhere", "unverifiable"))


def test_the_compiler_reports_a_permission_error_as_unverifiable(project, monkeypatch):
    """compile の判定も、証跡の stat の PermissionError を例外にせず unverifiable と答える。"""
    compiler = guard._compiler()
    real_stat = os.stat

    def call(path, *args, **kwargs):
        if str(path).endswith("compile-provenance.json"):
            raise PermissionError(13, "Permission denied", str(path))
        return real_stat(path, *args, **kwargs)

    monkeypatch.setattr(compiler.os, "stat", call)
    state, detail = compiler.compiled_docset_state(project / "build" / "spec", project)
    assert state == "unverifiable"
    assert "Permission denied" in detail


def test_the_hook_protects_when_it_cannot_load_the_compiler(project, monkeypatch):
    """証跡はあるのに compile を読み込めないときも、照らせない (unverifiable) として守る。"""
    monkeypatch.setattr(guard, "_COMPILER", project / "missing-compile-spec-doc.py")
    monkeypatch.setattr(guard, "_compiler_module", None)
    assert _tool(project, "Write", "build/spec/security.md") == 2
    assert _tool(project, "Write", "build/spec/index.md") == 0


def test_the_default_location_without_provenance_is_protected_without_loading_the_compiler(tmp_path, monkeypatch):
    root = _project(tmp_path, out_dir=None)
    (root / "system-spec/compile-provenance.json").unlink()
    monkeypatch.setattr(guard, "_compiler", lambda: pytest.fail("既定の場所の判定で compile を読み込んだ"))
    assert _tool(root, "Write", "system-spec/security.md") == 2
    assert _bash(root, "sed -i '' 's/a/b/' system-spec/*.md") == 2


def test_a_symlinked_default_spec_dir_is_protected_through_its_real_path(tmp_path):
    """system-spec が project の中の別 dir を指すとき、書き込み先の実パスに system-spec は現れない。"""
    root = _project(tmp_path, out_dir=None, inputs="real-spec")
    assert (root / "system-spec").is_symlink()
    assert _tool(root, "Write", "system-spec/security.md") == 2
    assert _tool(root, "Write", "real-spec/security.md") == 2
    assert _bash(root, "echo x > real-spec/security.md") == 2


def test_the_hook_does_not_write_bytecode_for_the_compiler(project, tmp_path):
    """hook は compile-spec-doc.py の bytecode を書かない (書けば plugin の中に __pycache__ ができる)。

    書き先を tmp の pycache_prefix へ向けて見る。plugin の中を見ると、前からある pyc と見分けられない。
    """
    prefix = tmp_path / "pycache"
    env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
    env.update(CLAUDE_PROJECT_DIR=str(project), PYTHONPYCACHEPREFIX=str(prefix))
    process = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"tool_name": "Write", "tool_input": {"file_path": "build/spec/security.md"}}),
        env=env, cwd=project, capture_output=True, text=True, check=False,
    )
    assert process.returncode == 2, process.stderr
    assert "確定済み仕様章" in process.stderr
    assert not list(prefix.rglob("compile-spec-doc*.pyc"))


@pytest.mark.parametrize(
    "command",
    [
        "sed -i '' 's/a/b/' $OUT/*.md",
        "cd build/spec && echo x > security.md",
    ],
    ids=["outside-variable", "cd-then-relative"],
)
def test_known_gaps_shared_with_the_default_location(project, command):
    """hook-guard-protection-scope.md § 3 の残るギャップ。既定の場所でも同じ形は通る (二重化の補助ゆえ許容)。"""
    assert _bash(project, command) == 0


def test_a_markdown_below_the_out_dir_is_not_a_compiled_chapter(project):
    """compile は章を docset の直下に書く。下の dir の .md は compile の出力ではない (§ 3)。"""
    nested = project / "build" / "spec" / "notes"
    nested.mkdir()
    shutil.copy(project / "build" / "spec" / "security.md", nested / "security.md")
    assert _tool(project, "Write", "build/spec/notes/security.md") == 0


@pytest.fixture
def alternate_state(tmp_path):
    root = _project(tmp_path)
    canonical = root / "system-spec/spec-state.json"
    alternate = root / "inputs/approved.json"
    alternate.parent.mkdir()
    shutil.copyfile(canonical, alternate)
    state = json.loads(canonical.read_bytes())
    for cell in state["matrix"]["security"].values():
        cell["state"] = "未収集"
    canonical.write_text(json.dumps(state))
    return root, alternate


def test_compile_refuses_the_default_out_dir_from_another_spec_state(alternate_state):
    """既定の出力先の章は既定の正本でしか判定しないので、別の spec-state からは compile の入口で止める。"""
    root, alternate = alternate_state
    before = sorted(path.name for path in (root / "system-spec").iterdir())
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(COMPILER), "compile", "--repo-root", str(root),
         "--spec", str(alternate), "--out-dir", "system-spec"],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "--out-dir で 別の dir を指定する" in result.stderr
    assert sorted(path.name for path in (root / "system-spec").iterdir()) == before


@pytest.mark.parametrize("out_dir", ["build/spec", "build/alt"])
def test_the_matched_docset_uses_its_recorded_state_for_protection_and_reopen(alternate_state, out_dir):
    root, alternate = alternate_state
    subprocess.run(
        [sys.executable, "-I", "-B", str(COMPILER), "compile", "--repo-root", str(root),
         "--spec", str(alternate), "--out-dir", out_dir],
        check=True, capture_output=True, text=True,
    )
    chapter = f"{out_dir}/security.md"
    writes = [("Write", chapter), ("Edit", chapter), ("Bash", f"echo fixture > {chapter}")]
    assert all(_decide(root, tool, target) == 2 for tool, target in writes)
    data = json.loads(alternate.read_bytes())
    data["matrix"]["security"]["web"].update(state="未収集", reopened_from="確定", reopen_reason="再確認")
    alternate.write_text(json.dumps(data))
    assert all(_decide(root, tool, target) == 0 for tool, target in writes)


@pytest.mark.parametrize("bad", ["missing", "decode", "json", "shape", "state", "outside", "unreadable"])
def test_chapter_stays_protected_when_its_recorded_state_cannot_be_checked(
    alternate_state, tmp_path, monkeypatch, bad
):
    root, alternate = alternate_state
    provenance = root / "build/spec/compile-provenance.json"
    record = json.loads(provenance.read_bytes())
    record["paths"]["spec_state"] = "inputs/approved.json"
    provenance.write_text(json.dumps(record))
    if bad == "missing":
        alternate.unlink()
    elif bad == "outside":
        external = tmp_path / "other.json"
        alternate.rename(external)
        alternate.symlink_to(external)
    elif bad == "state":
        content = json.loads(alternate.read_bytes())
        content["matrix"]["security"]["web"]["state"] = "未定義"
        alternate.write_text(json.dumps(content))
    elif bad == "unreadable":
        real_read = Path.read_bytes

        def read(path):
            if path == alternate:
                raise PermissionError(str(path))
            return real_read(path)
        monkeypatch.setattr(Path, "read_bytes", read)
    else:
        alternate.write_bytes({"decode": b"\xff", "json": b"{", "shape": b'{"matrix": []}'}[bad])
    for tool, target in [("Write", "build/spec/security.md"), ("Edit", "build/spec/security.md"),
                         ("Bash", "echo fixture > build/spec/security.md"), ("Bash", "rm -r build")]:
        assert _decide(root, tool, target) == 2


def test_a_docset_with_visible_provenance_but_hidden_entries_blocks_recursive_removal(project):
    directory = project / "build/spec"
    directory.chmod(0o311)
    try:
        assert guard._compiler().compiled_docset_state(directory, project)[0] == "match"
        try:
            list(directory.iterdir())
        except PermissionError:
            pass
        else:
            pytest.skip("chmod でプロジェクト内の列挙を止められない")
        code, reason = guard.bash_decision("rm -r build", project)
        assert code == 2 and "列挙できない dir" in reason
    finally:
        directory.chmod(0o755)


def test_recursive_removal_does_not_follow_child_symlink_cycles(project):
    directory = project / "notes"
    directory.mkdir()
    (directory / "loop").symlink_to(directory, target_is_directory=True)
    assert _bash(project, "rm -r notes") == 0


def test_recursive_removal_walks_past_the_python_recursion_limit(project, monkeypatch):
    """OS の全パス長とは独立に、深さ 1201 の木を scandir の境界で作る。"""
    start = project / "deep"
    start.mkdir()
    real_scan = os.scandir
    visited = []

    class Directory:
        name = "d"

        def __init__(self, path):
            self.path = path

        def is_dir(self, *, follow_symlinks):
            assert not follow_symlinks
            return True

    from contextlib import nullcontext

    def scan(path):
        path = Path(path)
        if not path.is_relative_to(start):
            return real_scan(path)
        depth = len(path.relative_to(start).parts)
        visited.append(depth)
        return nullcontext([Directory(path / "d")] if depth < 1201 else [])

    monkeypatch.setattr(guard.os, "scandir", scan)
    assert _bash(project, "rm -r deep") == 0
    assert visited == list(range(1202))


def _in_deep_tree(start: Path, depth: int, *, create: bool) -> None:
    """start の下の `d/d/.../d` (depth 段) を相対の chdir で作るか消す (全パス長の上限を越える木を扱う)。"""
    saved = os.open(".", os.O_RDONLY)
    try:
        os.chdir(start)
        for _ in range(depth):
            if create:
                os.mkdir("d")
            os.chdir("d")
        if not create:
            for _ in range(depth):
                os.chdir("..")
                os.rmdir("d")
    finally:
        os.fchdir(saved)
        os.close(saved)


def test_recursive_removal_stops_at_a_real_tree_too_deep_to_list(tmp_path):
    """実 FS の深い木: 全パスが OS の上限を越えて scandir できない dir は「列挙できない dir」として止める。

    fake の scandir の試験 (上) は Python の再帰の上限を越えて歩けることを、この試験は OS が列挙を断った
    (ENAMETOOLONG など) dir の中を確かめずに通さないことを確かめる。木は相対の mkdir+chdir で作って
    相対の rmdir で片付ける (shutil.rmtree は 3.11 では再帰で、この深さを消せない)。
    深さは OS の全パス長の上限 (macOS 1024・Linux 4096) から決める。1段は "/d" の2文字なので、
    上限の半分を越えれば必ず列挙を断られる。
    """
    root = tmp_path.resolve()
    depth = max(1201, os.pathconf(root, "PC_PATH_MAX") // 2 + 1)
    start = root / "deep"
    start.mkdir()
    _in_deep_tree(start, depth, create=True)
    try:
        code, reason = guard.bash_decision("rm -r deep", root)
        assert code == 2 and "列挙できない dir" in reason, reason
        listed = reason.split("('", 1)[1].split("')", 1)[0]
        assert Path(listed).is_relative_to(start) and len(listed) < len(str(start)) + 2 * depth
    finally:
        _in_deep_tree(start, depth, create=False)
    assert list(start.iterdir()) == []


def _io_sites(*sources):
    """対象のソースを構文解析し、I/O と復号・解析を呼ぶ箇所を見つける。"""
    io_operations = {
        "stat", "lstat", "read", "read_bytes", "read_text", "open", "decode", "load", "loads",
        "resolve", "realpath", "is_file", "is_dir", "scandir", "lexists",
    }
    return {
        (str(source), node.lineno)
        for source in sources
        for node in ast.walk(ast.parse(source.read_bytes()))
        if isinstance(node, ast.Call)
        and (getattr(node.func, "attr", None) or getattr(node.func, "id", None)) in io_operations
    }


def test_each_io_site_used_by_the_guard_fails_closed_on_an_unexpected_exception(project, monkeypatch, capsys):
    guard._compiler()  # compile 側の I/O も対象にする。以後は同じ module を使う。
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    sites = _io_sites(HOOK, COMPILER)
    inputs = [
        {"tool_name": "Write", "tool_input": {"file_path": "build/spec/security.md"}},
        {"tool_name": "Edit", "tool_input": {"file_path": "system-spec/spec-state.json"}},
        {"tool_name": "Bash", "tool_input": {"command": "rm -r build"}},
    ]

    def run(payload, fail=None):
        seen = set()
        monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))

        def trace(frame, event, arg):
            site = (frame.f_code.co_filename, frame.f_lineno)
            if event == "line" and site in sites:
                seen.add(site)
                if site == fail:
                    raise LookupError("fixture I/O failure")
            return trace

        previous = sys.gettrace()
        try:
            sys.settrace(trace)
            assert guard.main() == 2, (payload, fail)
        finally:
            sys.settrace(previous)
        capsys.readouterr()
        return seen

    exercised = {}
    for payload in inputs:
        exercised.update((site, payload) for site in run(payload))
    assert {filename for filename, _ in exercised} == {str(HOOK), str(COMPILER)}
    for site, payload in sorted(exercised.items()):
        assert site in run(payload, fail=site)
    print(f"注入した I/O の箇所 {len(exercised)}")


def test_compiler_owns_the_failure_when_resolving_the_recorded_output(project, monkeypatch):
    compiler = guard._compiler()
    original = compiler._recorded_input

    def fail(root, name, expected):
        if name == "build/spec":
            raise LookupError("記録した出力先の解決に失敗")
        return original(root, name, expected)

    monkeypatch.setattr(compiler, "_recorded_input", fail)
    state, detail = compiler.compiled_docset_state(project / "build/spec", project)
    assert state == "unverifiable" and "記録した出力先の解決に失敗" in detail
