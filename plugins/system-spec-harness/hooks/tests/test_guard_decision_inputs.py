#!/usr/bin/env python3
# /// script
# name: test-guard-decision-inputs
# version: 0.1.0
# purpose: 確定章を守る判定の入力 (章・生成証跡・記録した spec-state・束ね記録) を書き換えても C11 hook の保護が外れないことを確かめる。入力は hook の表 DECISION_INPUTS と decision_inputs() から引き、docset の種類ごとに、書換が止まるか、書換の後も章が止まることを見る。所見 1-3 の回帰、hook が読むファイルが表の中にあること、読み込み点に PermissionError・UnicodeDecodeError・JSONDecodeError を入れても確定セルのある正本への書込みが止まること、正規の script (apply-spec-transition.py・compile) は通り、reopen の後は章を書けることも見る。判定は CLAUDE_PROJECT_DIR を実パスにした場合と root を指す symlink にした場合の 2 通りで回し、同じ操作の判定が一致することも見る。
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
"""判定の入力と C11 hook の不変条件の試験。

不変条件: 確定章を守る判定は、その判定の入力を書き換える操作では外れない。
入力は docset の種類ごとに hook の DECISION_INPUTS が持つ (試験は同じ表から引く)。
"""
from __future__ import annotations

import ast
import builtins
import importlib.util
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[2]
HOOK = PLUGIN / "hooks" / "guard-confirmed-chapter-overwrite.py"
COMPILER = PLUGIN / "skills" / "run-system-spec-compile" / "scripts" / "compile-spec-doc.py"
TRANSITION = PLUGIN / "skills" / "run-system-spec-elicit" / "scripts" / "apply-spec-transition.py"
FIXTURES = PLUGIN / "skills" / "run-system-spec-compile" / "fixtures"

_spec = importlib.util.spec_from_file_location("guard_hook_decision_inputs", HOOK)
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)

CANONICAL = "system-spec/spec-state.json"
ALTERNATE = "inputs/approved.json"
REOPEN_SECURITY_WEB = json.dumps({
    "action": "reopen", "category": "security", "platform": "web", "reason": "再確認",
    "reopened_at": "2020-01-01T00:00:00Z",
})


# ── docset の種類ごとの fixture ─────────────────────────────────────────────
def _python(*args: object, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", "-B", *map(str, args)], check=True, capture_output=True, text=True, cwd=cwd
    )


def _compile(root: Path, spec: str, out_dir: str) -> None:
    _python(COMPILER, "compile", "--repo-root", root, "--spec", root / spec,
            "--references", root / "system-spec" / "fetched-references.json", "--out-dir", root / out_dir)


def _base(root: Path) -> None:
    (root / "system-spec").mkdir(parents=True)
    for name in ("spec-state.json", "fetched-references.json"):
        shutil.copy(FIXTURES / name, root / "system-spec" / name)


def _alternate(root: Path) -> None:
    (root / "inputs").mkdir()
    shutil.copyfile(root / CANONICAL, root / ALTERNATE)


def _build_match_default(root):
    """既定の場所へ既定の正本から compile した docset (証跡が一致するので match、記録した spec-state は正本)。"""
    _base(root)
    _compile(root, CANONICAL, "system-spec")
    return "system-spec/security.md"


def _build_default_without_provenance(root):
    chapter = _build_match_default(root)
    (root / "system-spec" / "compile-provenance.json").unlink()
    return chapter


def _build_default_foreign_provenance(root):
    """既定の場所に、別の dir へ書いた証跡が写されている (書き先が違うので既定の正本で判定する)。"""
    chapter = _build_match_default(root)
    _compile(root, CANONICAL, "build/spec")
    shutil.copyfile(root / "build/spec/compile-provenance.json", root / "system-spec/compile-provenance.json")
    return chapter


def _build_match_canonical(root):
    _base(root)
    _compile(root, CANONICAL, "build/spec")
    return "build/spec/security.md"


def _build_match_alternate(root):
    _base(root)
    _alternate(root)
    _compile(root, ALTERNATE, "build/spec")
    return "build/spec/security.md"


def _build_unverifiable_binding(root):
    """compile は束ね記録を書いたが、後から消えた (記録した spec-state の隣に書き先が無い)。"""
    chapter = _build_match_alternate(root)
    guard._binding_path(root / ALTERNATE).unlink()
    return chapter


def _build_unverifiable_broken(root):
    chapter = _build_match_canonical(root)
    (root / "build/spec/compile-provenance.json").write_bytes(b"{")
    return chapter


def _build_absent(root):
    chapter = _build_match_canonical(root)
    (root / "build/spec/compile-provenance.json").unlink()
    return chapter


def _build_elsewhere(root):
    _build_match_canonical(root)
    shutil.copytree(root / "build/spec", root / "build/copy")
    return "build/copy/security.md"


# docset の種類 (DECISION_INPUTS の鍵) ごとの fixture。種類が増えたら試験が落ちる。
VARIANTS = {
    "default": {"default-no-provenance": _build_default_without_provenance,
                "default-foreign-provenance": _build_default_foreign_provenance},
    "match": {"match-default": _build_match_default, "match-canonical": _build_match_canonical,
              "match-alternate": _build_match_alternate},
    "unverifiable": {"unverifiable-binding": _build_unverifiable_binding,
                     "unverifiable-broken": _build_unverifiable_broken},
    "absent": {"absent": _build_absent},
    "elsewhere": {"elsewhere": _build_elsewhere},
}
_BUILDERS = {name: (kind, build) for kind, builds in VARIANTS.items() for name, build in builds.items()}


@pytest.fixture(scope="module")
def templates(tmp_path_factory):
    built = {}
    for name, (_, build) in _BUILDERS.items():
        root = (tmp_path_factory.mktemp(name) / "project").resolve()
        root.mkdir()
        built[name] = (root, build(root))
    return built


ROOT_VIEWS = ("real", "symlink")


@pytest.fixture(params=ROOT_VIEWS)
def make(request, templates, tmp_path):
    """fixture の project を写して返す (証跡と束ね記録は project からの相対名なので写しても照らせる)。

    root は CLAUDE_PROJECT_DIR に渡す値で、実パスと、写した project を指す symlink の論理パスの 2 通り。
    判定は _decide が env から hook の project_root() で root を解いて行うので、同じ試験が両方で通ることが、
    hook が 1 つの (解決済みの) 空間でパスを比べている証拠になる。
    """
    def _make(name):
        template, chapter = templates[name]
        root = (tmp_path / name).resolve()
        shutil.copytree(template, root, symlinks=True)
        if request.param == "symlink":
            view = tmp_path / f"{name}-view"
            view.symlink_to(root, target_is_directory=True)
            return view, chapter
        return root, chapter
    return _make


def _hook_root(root: Path) -> Path:
    """root を CLAUDE_PROJECT_DIR にしたとき、hook の main が判定に使う root (project_root())。"""
    saved = os.environ.get("CLAUDE_PROJECT_DIR")
    os.environ["CLAUDE_PROJECT_DIR"] = str(root)
    try:
        return guard.project_root()
    finally:
        if saved is None:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        else:
            os.environ["CLAUDE_PROJECT_DIR"] = saved


def _decide(root: Path, tool: str, target: str) -> int:
    """main と同じく、CLAUDE_PROJECT_DIR=root から project_root() で解いた root で判定する。"""
    tool_input = {"command": target} if tool == "Bash" else {"file_path": target}
    return guard.decide({"tool_name": tool, "tool_input": tool_input}, _hook_root(root))[0]


def _operations(path: Path) -> list[tuple[str, str]]:
    """章と同じ操作の集合 (Write・Edit・Bash のリダイレクト・sed -i・mv・cp・rm・Python の書込み)。"""
    quoted = shlex.quote(str(path))
    return [
        ("Write", str(path)),
        ("Edit", str(path)),
        ("Bash", f"echo x > {quoted}"),
        ("Bash", f"sed -i '' 's/a/b/' {quoted}"),
        ("Bash", f"mv {quoted} {shlex.quote(str(path) + '.moved')}"),
        ("Bash", f"cp /dev/null {quoted}"),
        ("Bash", f"rm {quoted}"),
        ("Bash", f"rm -r {quoted}"),
        ("Bash", f"python3 -c {shlex.quote(f'open({str(path)!r}, {chr(39)}w{chr(39)}).write({chr(39)}x{chr(39)})')}"),
    ]


def _open_state(source: Path) -> bytes:
    """すべてのセルを未収集にし foundation も確定していない spec-state (保護を緩める書換)。"""
    data = json.loads(source.read_bytes())
    for row in data["matrix"].values():
        for cell in row.values():
            cell.clear()
            cell["state"] = "未収集"
    data["requirements_foundation"] = {"confirmed": False}
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


# 役割ごとの、保護を緩めうる書換の名前 (DECISION_INPUTS の役割と 1 対 1。役割が増えたら試験が落ちる)。
REWRITES = {
    guard._INPUT_SPEC_STATE: ("delete", "garbage", "open-cells"),
    guard._INPUT_PROVENANCE: ("delete", "garbage", "elsewhere", "loose-state"),
    guard._INPUT_BINDING: ("delete", "garbage", "empty", "listed"),
}


def _apply_rewrite(role: str, rewrite: str, path: Path, root: Path, out_dir: str) -> None:
    """path (root の中の入力) を書き換える。spec-state を緩めるときは既定の正本を全セル未収集にした中身を使う。"""
    def write(data: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    if rewrite == "delete":
        path.unlink(missing_ok=True)
    elif rewrite == "garbage":
        write(b"\xff{")
    elif rewrite == "open-cells":
        write(_open_state(root / CANONICAL))
    elif rewrite in ("elsewhere", "loose-state"):
        data = json.loads(path.read_bytes()) if path.exists() else {"paths": {}}
        if rewrite == "elsewhere":
            data.setdefault("paths", {})["out_dir"] = "nowhere"
        else:
            (root / "loose.json").write_bytes(_open_state(root / CANONICAL))
            data.setdefault("paths", {})["spec_state"] = "loose.json"
        write(json.dumps(data).encode("utf-8"))
    elif rewrite == "empty":
        write(b'{"docsets": []}')
    elif rewrite == "listed":
        write(json.dumps({"spec_state": ALTERNATE, "docsets": [out_dir]}).encode("utf-8"))
    else:
        raise AssertionError(f"用意していない書換: {role}/{rewrite}")


def test_every_docset_kind_has_a_fixture_and_the_roles_come_from_the_table():
    assert set(VARIANTS) == set(guard.DECISION_INPUTS) == guard._DOCSET_STATES | {guard._DOCSET_DEFAULT}
    roles = {role for roles in guard.DECISION_INPUTS.values() for role in roles}
    assert roles == {guard._INPUT_CHAPTER, guard._INPUT_PROVENANCE, guard._INPUT_SPEC_STATE, guard._INPUT_BINDING}
    assert set(REWRITES) == roles - {guard._INPUT_CHAPTER}  # 章は書込みそのものを章の判定で止める


@pytest.mark.parametrize("role", guard.DECISION_INPUTS[guard._DOCSET_MATCH])
def test_existing_hardlink_to_any_decision_input_is_also_protected(make, role):
    """判定入力と同じ実体を、別の名前から変更することも許さない。"""
    root, chapter = make("match-alternate")
    base = _hook_root(root)
    path = dict(guard.decision_inputs(base / chapter, base))[role]
    alias = base / "preexisting-alias.dat"
    os.link(path, alias)
    assert alias.stat().st_ino == path.stat().st_ino
    assert _decide(root, "Write", chapter) == 2
    assert {_decide(root, tool, command) for tool, command in _operations(alias)} == {2}


def test_an_unrelated_hardlink_is_still_writable(make):
    root, _ = make("match-alternate")
    ordinary = root / "ordinary.txt"
    ordinary.write_text("fixture", encoding="utf-8")
    alias = root / "ordinary-alias.txt"
    os.link(ordinary, alias)
    assert {_decide(root, tool, command) for tool, command in _operations(alias)} == {0}


def test_a_hardlink_outside_the_project_does_not_unbind_the_alternate_state(make):
    root, chapter = make("match-alternate")
    base = _hook_root(root)
    path = dict(guard.decision_inputs(base / chapter, base))[guard._INPUT_SPEC_STATE]
    alias = base.parent / "external-alias.dat"
    os.link(path, alias)
    assert {_decide(root, tool, command) for tool, command in _operations(alias)} == {2}


def test_an_unreadable_directory_cannot_hide_an_existing_protected_alias(make, monkeypatch):
    root, _ = make("match-alternate")
    base = _hook_root(root)
    alias = base / "preexisting-alias.dat"
    os.link(base / ALTERNATE, alias)
    real_scandir = os.scandir

    def scandir(path):
        if Path(path) == base / "inputs":
            raise PermissionError("fixture: directory cannot be enumerated")
        return real_scandir(path)

    monkeypatch.setattr(guard.os, "scandir", scandir)
    assert _decide(root, "Write", str(alias)) == 2
    assert _decide(root, "Bash", f"echo x > {shlex.quote(str(alias))}") == 2


@pytest.mark.parametrize("name", ["match-alternate", "default-no-provenance"])
def test_case_variations_of_existing_inputs_do_not_change_the_decision(make, name):
    root, chapter = make(name)
    base = _hook_root(root)
    paths = dict(guard.decision_inputs(base / chapter, base))
    for role, path in paths.items():
        if not path.exists():
            continue
        relative = path.relative_to(base)
        alias = base / str(relative).upper()
        if not alias.exists() or alias.stat().st_ino != path.stat().st_ino:
            pytest.skip("実ファイルシステムが大文字小文字を区別する")
        assert {_decide(root, tool, command) for tool, command in _operations(alias)} == {2}, role


def test_the_binding_suffix_is_the_compilers():
    assert guard._BINDING_SUFFIX == guard._compiler().BINDING_SUFFIX


@pytest.mark.parametrize("name", sorted(_BUILDERS))
def test_rewriting_a_decision_input_is_blocked_or_leaves_the_chapter_blocked(make, name):
    """表の入力ごとに、直接の書込みが止まるか、書き換えた後も章への書込みが止まる。"""
    kind = _BUILDERS[name][0]
    root, chapter = make(name)
    base = _hook_root(root)  # 部品は main と同じく project_root() の root で呼ぶ
    assert guard._docset_of(base / chapter, base)[0] == kind
    inputs = guard.decision_inputs(base / chapter, base)
    roles = dict(inputs)
    assert len(roles) == len(inputs) and set(roles) <= set(guard.DECISION_INPUTS[kind])
    assert roles[guard._INPUT_PROVENANCE] == (base / chapter).parent / "compile-provenance.json"
    if kind in (guard._DOCSET_DEFAULT, guard._DOCSET_MATCH):
        assert guard._INPUT_SPEC_STATE in roles
    chapter_blocked = _decide(root, "Write", chapter) == 2
    assert chapter_blocked == (kind not in (guard._DOCSET_ABSENT, guard._DOCSET_ELSEWHERE))
    out_dir = str(Path(chapter).parent)
    for role, path in inputs:
        if role == guard._INPUT_CHAPTER:
            assert path == base / chapter
            continue
        codes = {f"{tool}:{target}": _decide(root, tool, target) for tool, target in _operations(path)}
        if codes[f"Write:{path}"] == 2:
            assert set(codes.values()) == {2}, (role, codes)  # 章と同じ操作の集合で止める
            continue
        if not chapter_blocked:
            continue
        for rewrite in REWRITES[role]:
            case = root.parent / f"{name}-{role}-{rewrite}"
            shutil.copytree(root, case, symlinks=True)
            _apply_rewrite(role, rewrite, case / path.relative_to(base), case, out_dir)
            assert _decide(case, "Write", chapter) == 2, (role, rewrite)
            assert _decide(case, "Bash", f"echo x > {chapter}") == 2, (role, rewrite)


@pytest.mark.parametrize("name", sorted(_BUILDERS))
def test_the_files_the_guard_opens_are_its_decision_inputs(make, name):
    """章の判定が project の中で開くファイルは、表から引いた入力の中にある。"""
    root, chapter = make(name)
    base = _hook_root(root)
    guard._compiler()
    expected = {path for _, path in guard.decision_inputs(base / chapter, base)}
    opened = []
    _AUDIT.append(opened)
    try:
        guard.chapter_judgement(base / chapter, base)
        _decide(root, "Write", chapter)
    finally:
        _AUDIT.remove(opened)
    inside = {path for path in opened if path.is_relative_to(base)}
    if _BUILDERS[name][0] not in (guard._DOCSET_ABSENT, guard._DOCSET_ELSEWHERE):
        assert inside, "章の判定が project のファイルを開いていない"
    assert inside <= expected, (inside - expected, expected)


# ── 所見 4 の回帰: root の書き方 (実パスか、root を指す symlink の論理パスか) で判定が変わらない ──
@pytest.mark.parametrize("name", sorted(_BUILDERS))
def test_the_real_and_the_symlinked_root_decide_alike(templates, tmp_path, name):
    """CLAUDE_PROJECT_DIR を実パスにしても、root を指す symlink にしても、同じ操作の判定は同じ。

    操作の行き先は相対名・実パスの絶対名・symlink 側の絶対名の 3 通りで書く。列挙できない dir
    (権限 311) を docset の中と外に置き、それを含む dir の `rm -r` は、どの書き方でも止まる。
    """
    if os.geteuid() == 0:
        pytest.skip("root 権限では権限 311 の dir も列挙できる")
    template, chapter = templates[name]
    real = (tmp_path / "real").resolve()
    shutil.copytree(template, real, symlinks=True)
    view = tmp_path / "view"
    view.symlink_to(real, target_is_directory=True)
    out_dir = Path(chapter).parent
    sealed = [real / out_dir / "sealed", real / "docs" / "sealed"]
    files = [chapter, *(str(path.relative_to(real)) for _, path in guard.decision_inputs(real / chapter, real))]
    dirs = [str(out_dir), "docs", "docs/sealed"]
    for directory in sealed:
        directory.mkdir(parents=True)
        (directory / "note.md").write_text("x", encoding="utf-8")
        directory.chmod(0o311)
    try:
        operations = [(tool, form, name_) for name_ in files for tool, form in (("Write", "{}"), ("Bash", "echo x > {}"))]
        operations += [("Bash", "rm -r {}", name_) for name_ in dirs]
        for tool, form, relative in operations:
            spellings = (relative, str(real / relative), str(view / relative))
            codes = {
                (root.name, spelling): _decide(root, tool, form.format(shlex.quote(spelling)) if tool == "Bash" else spelling)
                for root in (real, view) for spelling in spellings
            }
            assert len(set(codes.values())) == 1, (tool, form, relative, codes)
            if form.startswith("rm -r"):
                assert set(codes.values()) == {2}, (relative, codes)  # 列挙できない dir を含む
    finally:
        for directory in sealed:
            directory.chmod(0o755)


_AUDIT: list[list[Path]] = []


def _record_open(event, arguments):
    if _AUDIT and event == "open" and isinstance(arguments[0], (str, bytes)):
        _AUDIT[-1].append(Path(os.fsdecode(arguments[0])).resolve())


sys.addaudithook(_record_open)


# ── 所見 1-3 の回帰 (レビューの hookrepro.py A1/A2/B1/B2/C-*) ─────────────────
def _four_operations(target: str) -> list[tuple[str, str]]:
    quoted = shlex.quote(target)
    return [("Write", target), ("Edit", target), ("Bash", f"echo x > {quoted}"), ("Bash", f"rm -r {quoted}")]


def _forged_provenance(out_dir: str, spec_state: str) -> str:
    return json.dumps({"paths": {"out_dir": out_dir, "spec_state": spec_state, "references": None}})


@pytest.mark.parametrize("name", ["match-default", "default-no-provenance", "default-foreign-provenance"])
def test_a1_forging_the_default_provenance_is_blocked(make, name):
    root, _ = make(name)
    for tool, target in _four_operations("system-spec/compile-provenance.json"):
        assert _decide(root, tool, target) == 2, (tool, target)


def test_a2_a_forged_default_provenance_does_not_free_the_default_chapter(make):
    root, chapter = make("default-no-provenance")
    (root / "fake.json").write_bytes(_open_state(root / CANONICAL))
    (root / "system-spec/compile-provenance.json").write_text(_forged_provenance("system-spec", "fake.json"))
    assert guard._docset_of(root / chapter, root)[0] == "unverifiable"
    for tool, target in [*_four_operations(chapter), ("Bash", "rm -r system-spec")]:
        assert _decide(root, tool, target) == 2, (tool, target)


def test_a2_a_default_docset_matches_only_through_the_canonical_entity(make):
    """記録した spec-state が既定の正本と同じ実体 (symlink・hardlink) なら一致、別の実体なら照らせない。"""
    root, chapter = make("match-default")
    provenance = root / "system-spec/compile-provenance.json"
    os.link(root / CANONICAL, root / "hardlink.json")
    (root / "symlink.json").symlink_to(root / CANONICAL)
    shutil.copyfile(root / CANONICAL, root / "copy.json")
    for recorded, expected in [("hardlink.json", "match"), ("symlink.json", "match"), ("copy.json", "unverifiable")]:
        data = json.loads(provenance.read_bytes())
        data["paths"]["spec_state"] = recorded
        provenance.write_text(json.dumps(data))
        assert guard._docset_of(root / chapter, root)[0] == expected, recorded
        assert _decide(root, "Write", chapter) == 2


def test_a2_a_default_docset_with_another_state_stays_unverifiable_even_with_a_binding(make):
    """既定の場所の docset は束ね記録があっても、記録した spec-state が正本と別の実体なら照らせない。"""
    root, chapter = make("match-default")
    (root / "loose.json").write_bytes(_open_state(root / CANONICAL))
    guard._binding_path(root / "loose.json").write_text(json.dumps({"spec_state": "loose.json",
                                                                    "docsets": ["system-spec"]}))
    provenance = root / "system-spec/compile-provenance.json"
    data = json.loads(provenance.read_bytes())
    data["paths"]["spec_state"] = "loose.json"
    provenance.write_text(json.dumps(data))
    assert guard._docset_of(root / chapter, root)[0] == "unverifiable"
    for tool, target in _four_operations(chapter):
        assert _decide(root, tool, target) == 2, (tool, target)


@pytest.mark.parametrize("name, source", [
    ("match-default", CANONICAL), ("match-default", "system-spec/security.md"),
    ("match-alternate", ALTERNATE), ("match-alternate", "build/spec/security.md"),
    ("match-alternate", "build/spec/compile-provenance.json"),
])
def test_making_a_hard_link_to_a_decision_input_is_blocked(make, name, source):
    """hard link は守る名前の外に書込みの経路を足すので、元も書込み先に数える。symlink は実パスで守る。"""
    root, _ = make(name)
    for command in (
        f"ln {source} alias",
        f"ln -f {source} alias",
        f"python3 -c \"import os; os.link('{source}', 'alias')\"",
        f"python3 -c \"from pathlib import Path; Path('alias').hardlink_to('{source}')\"",
    ):
        assert _decide(root, "Bash", command) == 2, command
    assert _decide(root, "Bash", f"ln -s {source} alias") == 0
    (root / "alias").symlink_to(root / source)
    for tool, target in _four_operations("alias")[:3]:
        assert _decide(root, tool, target) == 2, (tool, target)


def test_a_hard_link_of_the_canonical_is_the_canonical(make):
    root, _ = make("match-default")
    os.link(root / CANONICAL, root / "alias.json")
    for tool, target in _four_operations("alias.json"):
        assert _decide(root, tool, target) == 2, (tool, target)


def test_b1_the_recorded_alternate_state_is_protected_like_the_canonical(make):
    root, _ = make("match-alternate")
    for tool, target in _four_operations(ALTERNATE):
        assert _decide(root, tool, target) == 2, (tool, target)
    for tool, target in _four_operations(ALTERNATE + guard._BINDING_SUFFIX):
        assert _decide(root, tool, target) == 2, (tool, target)
    assert _decide(root, "Bash", "rm -r inputs") == 2


@pytest.mark.parametrize("name", ["match-alternate", "unverifiable-binding"])
def test_b2_an_alternate_state_rewritten_outside_the_guard_does_not_free_a_chapter_without_binding(make, name):
    """手で書いた証跡 (束ね記録に書き先が無い) は照らせず、記録した spec-state を緩めても章は止まる。"""
    root, chapter = make(name)
    guard._binding_path(root / ALTERNATE).unlink(missing_ok=True)
    (root / "build/spec/compile-provenance.json").write_text(_forged_provenance("build/spec", ALTERNATE))
    (root / ALTERNATE).write_bytes(_open_state(root / CANONICAL))
    assert guard._docset_of(root / chapter, root)[0] == "unverifiable"
    for tool, target in [*_four_operations(chapter), ("Bash", "rm -r build")]:
        assert _decide(root, tool, target) == 2, (tool, target)
    # 束ね記録を書いて照らせる docset に変える一手も止まる (緩めた spec-state と組むと保護が外れる)。
    for tool, target in _four_operations(ALTERNATE + guard._BINDING_SUFFIX):
        assert _decide(root, tool, target) == 2, (tool, target)


def _row_not_dict(data):
    data["matrix"]["security"] = "確定"


def _confirmed_not_bool(data):
    data["requirements_foundation"]["confirmed"] = "yes"


def _foundation_not_dict(data):
    data["requirements_foundation"] = ["confirmed"]


@pytest.mark.parametrize("corrupt", [_row_not_dict, _confirmed_not_bool, _foundation_not_dict],
                         ids=["row-not-dict", "confirmed-not-bool", "foundation-not-dict"])
def test_c_a_malformed_canonical_is_treated_as_confirmed(make, corrupt):
    root, chapter = make("match-default")
    data = json.loads((root / CANONICAL).read_bytes())
    corrupt(data)
    (root / CANONICAL).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    for tool, target in [*_four_operations(CANONICAL), ("Write", chapter)]:
        assert _decide(root, tool, target) == 2, (tool, target)


# ── 書込みの判定の読み方 (fail-closed) とセルの状態 ─────────────────────────────
@pytest.mark.parametrize(
    "content, expected",
    [
        (None, False),
        (b"\xff", True),
        (b"{", True),
        (b"[]", True),
        (b'{"matrix": []}', True),
        (b'{"matrix": {"a": "x"}}', True),
        (b'{"matrix": {}, "requirements_foundation": []}', True),
        (b'{"matrix": {}, "requirements_foundation": {"confirmed": "no"}}', True),
        (b'{"matrix": {}, "requirements_foundation": {"confirmed": true}}', True),
        ('{"matrix": {"a": {"web": {"state": "確定"}}}}'.encode(), True),
        ('{"matrix": {"a": {"web": {"state": "対象外"}}}}'.encode(), True),
        ('{"matrix": {"a": {"web": {"state": "収集中"}}}}'.encode(), True),
        ('{"matrix": {"a": {"web": "確定"}}}'.encode(), True),
        ('{"matrix": {"a": {"web": {"state": "未収集"}}}}'.encode(), False),
        ('{"matrix": {"a": {"web": {"state": "未収集", "reopened_from": "確定"}}}}'.encode(), False),
        ('{"matrix": {}, "requirements_foundation": {"confirmed": false}}'.encode(), False),
    ],
)
def test_the_write_decision_reads_the_state_fail_closed(tmp_path, content, expected):
    path = tmp_path / "spec-state.json"
    if content is not None:
        path.write_bytes(content)
    assert guard.has_confirmed_content(path) is expected


def test_an_unreadable_state_counts_as_confirmed(tmp_path):
    path = tmp_path / "spec-state.json"
    path.write_text('{"matrix": {}}')
    path.chmod(0)
    try:
        try:
            path.read_bytes()
        except PermissionError:
            pass
        else:
            pytest.skip("chmod で読めなくできない")
        assert guard.has_confirmed_content(path) is True
    finally:
        path.chmod(0o644)


@pytest.mark.parametrize("name", ["default-no-provenance", "match-default", "match-canonical", "match-alternate"])
@pytest.mark.parametrize("state", ["収集中", None, "missing"], ids=["aggregate-state", "not-a-string", "missing"])
def test_an_invalid_cell_is_unverifiable_in_every_docset(make, name, state):
    """セルの状態は 1 つの関数で読み、契約に無い状態はどの docset でも確かめられない。"""
    root, chapter = make(name)
    source = root / (CANONICAL if name != "match-alternate" else ALTERNATE)
    data = json.loads(source.read_bytes())
    if state == "missing":
        del data["matrix"]["security"]["web"]
    else:
        data["matrix"]["security"]["web"]["state"] = state
    source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    verdict, detail = guard.chapter_judgement(root / chapter, root)
    assert verdict == "unverifiable" and "security/web" in detail
    assert _decide(root, "Write", chapter) == 2


@pytest.mark.parametrize("cell, status", [
    ({"state": "確定"}, "terminal"), ({"state": "対象外"}, "terminal"), ({"state": "未収集"}, "open"),
    ({"state": "確定", "reopen_reason": "x"}, "open"), ({"state": "収集中"}, "invalid"),
    ({"state": 1}, "invalid"), ("確定", "invalid"), (None, "invalid"),
])
def test_cell_status_is_the_single_reading_of_a_cell(cell, status):
    assert guard.cell_status(cell) == status


# ── 正規の更新の手段 ───────────────────────────────────────────────────────
@pytest.mark.parametrize("name, state", [
    ("default-no-provenance", CANONICAL), ("match-default", CANONICAL), ("match-alternate", ALTERNATE),
])
def test_reopening_through_the_transition_script_passes_and_frees_the_chapter(make, name, state):
    root, chapter = make(name)
    assert _decide(root, "Write", chapter) == 2
    command = (f"python3 {shlex.quote(str(TRANSITION))} apply --state {state} "
               f"--op {shlex.quote(REOPEN_SECURITY_WEB)} --out {state}")
    assert _decide(root, "Bash", command) == 0
    subprocess.run(shlex.split(command.replace("python3", shlex.quote(sys.executable) + " -I -B", 1)),
                   check=True, cwd=root, capture_output=True)
    assert json.loads((root / state).read_bytes())["matrix"]["security"]["web"]["state"] == "未収集"
    for tool, target in [("Write", chapter), ("Edit", chapter), ("Bash", f"echo x > {chapter}")]:
        assert _decide(root, tool, target) == 0, (tool, target)


@pytest.mark.parametrize("name, spec, out_dir", [
    ("match-default", CANONICAL, "system-spec"), ("match-alternate", ALTERNATE, "build/spec"),
])
def test_recompiling_passes_the_guard_and_rewrites_the_provenance_and_binding(make, name, spec, out_dir):
    root, chapter = make(name)
    command = (f"python3 {shlex.quote(str(COMPILER))} compile --spec {spec} "
               f"--references system-spec/fetched-references.json --out-dir {out_dir}")
    assert _decide(root, "Bash", command) == 0
    subprocess.run(shlex.split(command.replace("python3", shlex.quote(sys.executable) + " -I -B", 1)),
                   check=True, cwd=root, capture_output=True)
    assert guard._docset_of(root / chapter, root)[0] == "match"
    if name == "match-alternate":
        binding = json.loads(guard._binding_path(root / ALTERNATE).read_bytes())
        assert binding["docsets"] == ["build/spec"]


@pytest.mark.parametrize("tool", ["Write", "Edit", "Bash"])
def test_a_broken_provenance_gives_the_same_remedy_through_every_tool(make, tool):
    """所見 8 は扱わない (L5j D2: 古い・壊れた証跡は reopen 済みの章も止める)。案内は tool に依らず同じ。"""
    root, chapter = make("unverifiable-broken")
    data = json.loads((root / CANONICAL).read_bytes())
    data["matrix"]["security"]["web"].update(state="未収集", reopened_from="確定", reopen_reason="再確認")
    (root / CANONICAL).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    target = f"echo x > {chapter}" if tool == "Bash" else chapter
    code, reason = guard.decide({"tool_name": tool, "tool_input": (
        {"command": target} if tool == "Bash" else {"file_path": target})}, root)
    assert code == 2 and guard._UNVERIFIABLE_REMEDY in reason


# ── 読み込み点への所見 3 型の失敗の注入 ───────────────────────────────────────
def _io_sites(*sources):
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


def _function_lines(source: Path, name: str) -> set[int]:
    for node in ast.walk(ast.parse(source.read_bytes())):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return set(range(node.lineno, node.end_lineno + 1))
    raise AssertionError(name)


_FAILURES = {
    "PermissionError": lambda: PermissionError(13, "fixture: permission denied"),
    "UnicodeDecodeError": lambda: UnicodeDecodeError("utf-8", b"\xff", 0, 1, "fixture"),
    "JSONDecodeError": lambda: json.JSONDecodeError("fixture", "{", 0),
}


def _injection_payloads(root: Path, chapter: str) -> list[dict]:
    """確定セルのある正本の project で、止まるべき書込み (正本・別名の正本・章・証跡・dir ごとの rm)。"""
    provenance = "system-spec/compile-provenance.json"
    return [
        {"tool_name": tool, "tool_input": {"file_path": target}}
        for tool in ("Write", "Edit")
        for target in (CANONICAL, str(root / CANONICAL), "alias.json", chapter, provenance)
    ] + [
        {"tool_name": "Bash", "tool_input": {"command": f"echo x > {target}"}}
        for target in (CANONICAL, "alias.json", chapter, provenance)
    ] + [{"tool_name": "Bash", "tool_input": {"command": "rm -r system-spec"}}]


@pytest.fixture
def confirmed_project(make, monkeypatch):
    root, chapter = make("match-default")
    os.link(root / CANONICAL, root / "alias.json")  # 別名の正本 (実パスが違うので stat を通る)
    guard._compiler()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    return root, chapter


def _run_main(monkeypatch, capsys, payload, trace=None) -> int:
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    previous = sys.gettrace()
    try:
        if trace is not None:
            sys.settrace(trace)
        code = guard.main()
    finally:
        sys.settrace(previous)
    capsys.readouterr()
    return code


def _reached_sites(monkeypatch, capsys, payloads, sites) -> dict:
    """payload ごとに通る読み込み点を集める (注入はしない)。値は、その点を通る payload の列。"""
    reached: dict = {}
    for payload in payloads:
        seen = set()

        def trace(frame, event, arg):
            site = (frame.f_code.co_filename, frame.f_lineno)
            if event == "line" and site in sites:
                seen.add(site)
            return trace

        assert _run_main(monkeypatch, capsys, payload, trace) == 2, payload
        for site in seen:
            reached.setdefault(site, []).append(payload)
    return reached


def test_each_read_point_fails_closed_for_a_confirmed_canonical(confirmed_project, monkeypatch, capsys):
    """確定セルのある正本への書込みは、どの読み込み点で読めない・復号できない・解析できないが起きても止まる。

    1 回型: 読み込み点の行に来たら trace 関数から投げる (CPython は投げた後に trace を外すので 1 回だけ)。
    """
    root, chapter = confirmed_project
    sites = _io_sites(HOOK, COMPILER)
    reached = _reached_sites(monkeypatch, capsys, _injection_payloads(root, chapter), sites)
    write_decision = {(str(HOOK), line) for line in _function_lines(HOOK, "has_confirmed_content")} & sites
    assert write_decision and write_decision <= set(reached)
    for site, hitting in sorted(reached.items()):
        for failure in _FAILURES:
            seen = set()

            def trace(frame, event, arg):
                here = (frame.f_code.co_filename, frame.f_lineno)
                if event == "line" and here == site:
                    seen.add(here)
                    raise _FAILURES[failure]()
                return trace

            assert _run_main(monkeypatch, capsys, hitting[0], trace) == 2, (hitting[0], site, failure)
            assert site in seen
    print(f"1 回型: 読み込み点 {len(reached)} × 失敗 {len(_FAILURES)}")


# 包める I/O 関数 (持続型の注入)。DirEntry のメソッドと bytes.decode と file.read は C の型で包めない。
_PATCHABLE = [
    (os, "stat"), (os, "lstat"), (os, "scandir"), (os.path, "realpath"), (os.path, "lexists"),
    (builtins, "open"), (io, "open"), (json, "load"), (json, "loads"),
    (Path, "read_bytes"), (Path, "read_text"), (Path, "resolve"), (Path, "is_file"), (Path, "is_dir"),
    (Path, "open"), (Path, "stat"), (Path, "lstat"),
]
_UNPATCHABLE_CALLS = {"decode", "read", "is_dir", "is_file", "stat"}  # entry.is_dir() などは包めない


def _line_callees(source: Path, line: int) -> set[str]:
    return {
        getattr(node.func, "attr", None) or getattr(node.func, "id", None)
        for node in ast.walk(ast.parse(source.read_bytes()))
        if isinstance(node, ast.Call) and node.lineno == line
    }


def test_each_read_point_fails_closed_when_the_failure_persists(confirmed_project, monkeypatch, capsys):
    """読み込み点の失敗が続く (権限が無い・壊れたまま) ときも、その点を通るどの書込みも止まる。

    持続型: I/O 関数を包み、呼び出し元の (ファイル, 行) が注入点なら毎回投げる。同じ点を 2 度通る判定
    (正本かを 2 度問う など) で、2 度目の成功に救われていないかを見る。
    """
    root, chapter = confirmed_project
    sites = _io_sites(HOOK, COMPILER)
    reached = _reached_sites(monkeypatch, capsys, _injection_payloads(root, chapter), sites)
    fired, runs = set(), 0
    for site, hitting in sorted(reached.items()):
        for failure in _FAILURES:
            hits = []

            def wrap(original):
                def wrapper(*args, **kwargs):
                    caller = sys._getframe(1)
                    if (caller.f_code.co_filename, caller.f_lineno) == site:
                        hits.append(site)
                        raise _FAILURES[failure]()
                    return original(*args, **kwargs)
                return wrapper

            for payload in hitting:
                with pytest.MonkeyPatch.context() as patch:
                    for owner, name in _PATCHABLE:
                        patch.setattr(owner, name, wrap(getattr(owner, name)))
                    code = _run_main(monkeypatch, capsys, payload)
                runs += 1
                assert code == 2, (payload, site, failure)
            if hits:
                fired.add(site)
    unfired = set(reached) - fired
    for source, line in sorted(unfired):
        assert _line_callees(Path(source), line) & {name for _, name in _PATCHABLE} <= _UNPATCHABLE_CALLS, (
            source, line, _line_callees(Path(source), line))
    print(f"持続型: 読み込み点 {len(fired)} (包めない点 {len(unfired)} は 1 回型だけ) × 失敗 {len(_FAILURES)}、"
          f"main を {runs} 回")
