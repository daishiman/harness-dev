#!/usr/bin/env python3
# /// script
# name: test-compile-spec-paths
# version: 0.2.0
# purpose: compile-spec-doc.py の paths (入力と出力の場所の正本) を検証する。既定の場所、project root からの相対解決、生成証跡への書き先と読んだ入力の中身の記録、評価側が docset から同じ場所を解き直すこと、記録と位置か入力の中身が食い違う docset を止めることを確かめる。記録する相対パスの正規形を compile とゲートが同じ規則で判定すること、記録できない out_dir へは書かないことも見る。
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
"""compile が書いた場所と、評価が読む場所を 1 つの解決に結ぶ試験。"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1]
FIXTURES = SKILL_DIR / "fixtures"
COMPILER = SKILL_DIR / "scripts" / "compile-spec-doc.py"


def _load_mod():
    spec = importlib.util.spec_from_file_location("compile_spec_doc_paths", COMPILER)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mod = _load_mod()


def _project(tmp_path: Path) -> Path:
    """入力の正本だけを置いた利用側の project。"""
    root = tmp_path / "project"
    inputs = root / "system-spec"
    inputs.mkdir(parents=True)
    shutil.copy(FIXTURES / "spec-state.json", inputs / "spec-state.json")
    shutil.copy(FIXTURES / "fetched-references.json", inputs / "fetched-references.json")
    return root


def _cli(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", "-B", str(COMPILER), *args],
        capture_output=True, text=True, check=False, cwd=cwd,
    )


def _paths(*args: str, cwd: Path) -> dict:
    process = _cli("paths", *args, cwd=cwd)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout)


def _compile(root: Path, *args: str, cwd: Path) -> None:
    process = _cli("compile", "--repo-root", str(root), *args, cwd=cwd)
    assert process.returncode == 0, process.stdout + process.stderr


def test_default_paths_keep_inputs_and_outputs_in_system_spec(tmp_path):
    root = tmp_path.resolve()
    paths = mod.resolve_spec_paths(root)
    assert paths.spec_state == root / "system-spec" / "spec-state.json"
    assert paths.references == root / "system-spec" / "fetched-references.json"
    assert paths.out_dir == root / "system-spec"
    assert paths.provenance == root / "system-spec" / "compile-provenance.json"
    assert paths.recorded() == {
        "out_dir": "system-spec",
        "spec_state": "system-spec/spec-state.json",
        "references": "system-spec/fetched-references.json",
    }
    assert _paths("--repo-root", str(root), cwd=tmp_path) == paths.as_json()
    field = _cli("paths", "--repo-root", str(root), "--field", "out_dir", cwd=tmp_path)
    assert field.returncode == 0 and field.stdout == f"{root / 'system-spec'}\n"


def test_relative_out_dir_is_resolved_from_the_project_root_not_the_cwd(tmp_path):
    root = _project(tmp_path).resolve()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    assert mod.resolve_spec_paths(root, "build/spec").out_dir == root / "build" / "spec"
    _compile(root, "--out-dir", "build/spec", cwd=elsewhere)
    assert (root / "build" / "spec" / "index.md").is_file()
    assert not (elsewhere / "build").exists()


def test_compile_records_where_it_wrote_and_the_docset_resolves_back_to_it(tmp_path):
    """compile・生成証跡・評価の入口が、同じ絶対パスを 1 つの解決から受け取る。"""
    root = _project(tmp_path).resolve()
    _compile(root, "--out-dir", "build/spec", cwd=tmp_path)
    out = root / "build" / "spec"
    provenance = json.loads((out / "compile-provenance.json").read_text(encoding="utf-8"))
    assert provenance["paths"] == {
        "out_dir": "build/spec",
        "spec_state": "system-spec/spec-state.json",
        "references": "system-spec/fetched-references.json",
    }
    assert not (root / "system-spec" / "index.md").exists()
    expected = _paths("--repo-root", str(root), "--out-dir", "build/spec", cwd=tmp_path)
    assert _paths("--docset", str(out), cwd=tmp_path) == expected
    assert _paths("--docset", "build/spec", "--repo-root", str(root), cwd=tmp_path) == expected
    assert mod.docset_paths(out) == mod.resolve_spec_paths(root, "build/spec")


def test_default_compile_resolves_to_the_same_paths_as_before(tmp_path):
    root = _project(tmp_path).resolve()
    _compile(root, cwd=tmp_path)
    assert (root / "system-spec" / "index.md").is_file()
    assert mod.docset_paths(root / "system-spec", root) == mod.resolve_spec_paths(root)


def test_a_moved_docset_no_longer_matches_where_compile_wrote(tmp_path):
    root = _project(tmp_path).resolve()
    _compile(root, "--out-dir", "build/spec", cwd=tmp_path)
    moved = root / "other" / "spec"
    shutil.copytree(root / "build" / "spec", moved)
    with pytest.raises(mod.CompileError, match="一致しない"):
        mod.docset_paths(moved)
    process = _cli("paths", "--docset", str(moved), cwd=tmp_path)
    assert process.returncode != 0


def test_a_shallower_docset_than_the_recorded_out_dir_is_rejected(tmp_path):
    root = _project(tmp_path).resolve()
    _compile(root, "--out-dir", "a/b/c/d", cwd=tmp_path)
    shallow = tmp_path / "x"
    shutil.copytree(root / "a" / "b" / "c" / "d", shallow)
    with pytest.raises(mod.CompileError, match="一致しない"):
        mod.docset_paths(shallow)


def test_the_project_root_given_by_the_caller_must_match_the_compile(tmp_path):
    root = _project(tmp_path).resolve()
    _compile(root, "--out-dir", "build/spec", cwd=tmp_path)
    with pytest.raises(mod.CompileError, match="project root"):
        mod.docset_paths(root / "build" / "spec", root / "build")


@pytest.mark.parametrize(("args", "where"), [((), "system-spec"), (("--out-dir", "build/spec"), "build/spec")])
def test_a_docset_without_provenance_is_never_evaluated(tmp_path, args, where):
    """生成証跡の無い docset は、既定の場所にあっても評価しない (compile の出力と確かめられない)。

    compile した docset から証跡だけを除くと、入力を書き換えていなくても paths --docset が止まり、
    compile を実行するよう診断する。手書きの docset を受ける分岐は無い (選ぶ CLI 引数も無い)。
    """
    root = _project(tmp_path).resolve()
    _compile(root, *args, cwd=tmp_path)
    assert mod.docset_paths(root / where) == mod.resolve_spec_paths(root, *args[1:])
    (root / where / "compile-provenance.json").unlink()
    with pytest.raises(mod.CompileError, match=r"生成証跡 \(compile-provenance.json\) が無い.*compile を実行する"):
        mod.docset_paths(root / where)
    process = _cli("paths", "--docset", where, "--repo-root", str(root), cwd=tmp_path)
    assert process.returncode == 1 and "compile を実行する" in process.stderr
    assert process.stdout == ""


@pytest.mark.parametrize(
    "provenance",
    [
        {"source_version": "v", "artifacts": {}},
        {
            "source_version": "v",
            "artifacts": {},
            "paths": {
                "out_dir": "system-spec",
                "spec_state": "system-spec/spec-state.json",
                "references": "system-spec/fetched-references.json",
            },
        },
    ],
    ids=["no-paths", "paths-without-inputs"],
)
@pytest.mark.parametrize("where", ["system-spec", "build/spec"])
def test_a_provenance_that_does_not_record_the_inputs_asks_for_a_recompile(tmp_path, provenance, where):
    """読んだ入力の中身を記録していない古い形の証跡は、既定の場所でも推し量って受けない。"""
    root = _project(tmp_path).resolve()
    docset = root / where
    docset.mkdir(parents=True, exist_ok=True)
    (docset / "compile-provenance.json").write_text(json.dumps(provenance))
    with pytest.raises(mod.CompileError, match="古い形の生成証跡。compile を再実行する"):
        mod.docset_paths(docset)


def test_a_compile_from_outside_the_project_records_null_and_is_not_evaluable(tmp_path):
    root = _project(tmp_path).resolve()
    outside = tmp_path / "outside"
    _compile(root, "--out-dir", str(outside), cwd=tmp_path)
    assert json.loads((outside / "compile-provenance.json").read_text(encoding="utf-8"))["paths"] is None
    with pytest.raises(mod.CompileError, match="project の外"):
        mod.docset_paths(outside)


_STATE, _REFS = "system-spec/spec-state.json", "system-spec/fetched-references.json"
_DIGEST = "0" * 64
_INPUTS = {_STATE: _DIGEST, _REFS: _DIGEST}


@pytest.mark.parametrize(
    "recorded",
    [
        {"out_dir": "/abs/spec", "spec_state": _STATE, "references": _REFS},
        {"out_dir": "../spec", "spec_state": _STATE, "references": _REFS},
        {"out_dir": "spec/", "spec_state": _STATE, "references": _REFS},
        {"out_dir": "spec", "spec_state": _STATE},
        {"out_dir": "spec", "spec_state": "", "references": _REFS},
        ["spec"],
    ],
)
def test_malformed_recorded_locations_are_rejected(tmp_path, recorded):
    out = tmp_path / "spec"
    out.mkdir()
    provenance = {"source_version": "v", "artifacts": {}, "paths": recorded, "inputs": _INPUTS}
    (out / "compile-provenance.json").write_text(json.dumps(provenance))
    with pytest.raises(mod.CompileError, match="paths"):
        mod.docset_paths(out)


@pytest.mark.parametrize(
    ("inputs", "message"),
    [
        (["system-spec/spec-state.json"], "inputs は"),
        ({}, "入力の正本"),
        ({_STATE: _DIGEST}, "入力の正本"),
        ({**_INPUTS, "/abs/card.md": _DIGEST}, "inputs の項目"),
        ({**_INPUTS, "../card.md": _DIGEST}, "inputs の項目"),
        ({_STATE: "not-a-digest", _REFS: _DIGEST}, "inputs の項目"),
        ({_STATE: "ab" * 32, _REFS: "AB" * 32}, "inputs の項目"),
    ],
)
def test_malformed_recorded_inputs_are_rejected(tmp_path, inputs, message):
    out = tmp_path / "spec"
    out.mkdir()
    recorded = {"out_dir": "spec", "spec_state": _STATE, "references": _REFS}
    provenance = {"source_version": "v", "artifacts": {}, "paths": recorded, "inputs": inputs}
    (out / "compile-provenance.json").write_text(json.dumps(provenance))
    with pytest.raises(mod.CompileError, match=message):
        mod.docset_paths(out)


# --------------------------------------------------------------------------- #
# docset を、compile が読んだ入力の中身に結ぶ                                   #
# --------------------------------------------------------------------------- #
WHERE = [pytest.param((), "system-spec", id="default"), pytest.param(("--out-dir", "build/spec"), "build/spec", id="build-spec")]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _with_project_knowledge_ref(root: Path) -> str:
    """design_applications が project の中の doctrine 文書を引く spec-state にする。"""
    doctrine = root / "docs" / "doctrine.md"
    doctrine.parent.mkdir()
    doctrine.write_text("# 設計原則\n\n## 境界を先に決める\n\n本文。\n", encoding="utf-8")
    state_path = root / "system-spec" / "spec-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["qa_log"][0]["design_applications"] = [
        {
            "knowledge_ref": "docs/doctrine.md#境界を先に決める",
            "principle": "境界を先に決める",
            "applicability": "applied",
            "rationale": "入力の中身の照合の試験",
            "tradeoffs": ["境界の変更は章の作り直しを伴う"],
        }
    ]
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    return "docs/doctrine.md"


@pytest.mark.parametrize(("args", "where"), WHERE)
def test_compile_records_the_digest_of_every_input_it_read(tmp_path, args, where):
    root = _project(tmp_path).resolve()
    card = _with_project_knowledge_ref(root)
    _compile(root, *args, cwd=tmp_path)
    provenance = json.loads((root / where / "compile-provenance.json").read_text(encoding="utf-8"))
    assert provenance["inputs"] == {name: _sha(root / name) for name in (_STATE, _REFS, card)}
    assert all(not Path(name).is_absolute() for name in provenance["inputs"])


@pytest.mark.parametrize(("args", "where"), WHERE)
def test_a_docset_copied_to_another_project_is_rejected(tmp_path, args, where):
    """別 project へ同じ場所に写した docset は、写し先の入力から作られていないので止まる。"""
    source = _project(tmp_path / "a").resolve()
    _compile(source, *args, cwd=tmp_path)
    other = _project(tmp_path / "b").resolve()
    state_path = other / _STATE
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["qa_log"] = state["qa_log"][1:]
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    # 既定の場所では入力と docset が同じ dir にある。写すのは compile の出力 (章と証跡) だけ。
    (other / where).mkdir(parents=True, exist_ok=True)
    for path in (source / where).iterdir():
        if path.suffix == ".md" or path.name == "compile-provenance.json":
            shutil.copy(path, other / where / path.name)
    with pytest.raises(mod.CompileError, match=f"{_STATE} \\(中身が違う\\)。compile を再実行する"):
        mod.docset_paths(other / where)
    process = _cli("paths", "--docset", where, "--repo-root", str(other), cwd=tmp_path)
    assert process.returncode == 1 and "中身が違う" in process.stderr
    assert "fetched-references.json" not in process.stderr


@pytest.mark.parametrize(("args", "where"), WHERE)
@pytest.mark.parametrize("changed", ["state", "references", "knowledge", "removed-knowledge"])
def test_an_input_rewritten_after_compile_is_rejected(tmp_path, args, where, changed):
    root = _project(tmp_path).resolve()
    card = _with_project_knowledge_ref(root)
    _compile(root, *args, cwd=tmp_path)
    assert mod.docset_paths(root / where) == mod.resolve_spec_paths(root, *args[1:])
    target = {"state": _STATE, "references": _REFS, "knowledge": card, "removed-knowledge": card}[changed]
    if changed == "removed-knowledge":
        (root / target).unlink()
        expected = f"{target} (読めない)"
    else:
        with (root / target).open("ab") as stream:
            stream.write(b"\n")
        expected = f"{target} (中身が違う)"
    with pytest.raises(mod.CompileError) as caught:
        mod.docset_paths(root / where)
    assert f": {expected}。compile を再実行する" in str(caught.value)


@pytest.mark.parametrize(("args", "where"), WHERE)
def test_a_renamed_project_with_the_same_inputs_still_resolves(tmp_path, args, where):
    """記録は project からの相対と中身だけなので、project の dir を別名に移しても通る。"""
    root = _project(tmp_path).resolve()
    _with_project_knowledge_ref(root)
    _compile(root, *args, cwd=tmp_path)
    renamed = (tmp_path / "renamed").resolve()
    shutil.move(str(root), str(renamed))
    assert mod.docset_paths(renamed / where) == mod.resolve_spec_paths(renamed, *args[1:])
    assert mod.docset_paths(where, renamed) == mod.resolve_spec_paths(renamed, *args[1:])
    assert str(root) not in (renamed / where / "compile-provenance.json").read_text(encoding="utf-8")


@pytest.mark.parametrize(("args", "where"), WHERE)
def test_the_resolved_locations_of_the_normal_chain_are_unchanged(tmp_path, args, where):
    """compile → paths --docset が返す場所は、compile 前に paths が返した場所と同じ。"""
    root = _project(tmp_path).resolve()
    before = _paths("--repo-root", str(root), *args, cwd=tmp_path)
    _compile(root, *args, cwd=tmp_path)
    assert _paths("--docset", where, "--repo-root", str(root), cwd=tmp_path) == before
    assert _paths("--docset", str(root / where), cwd=tmp_path) == before


# --------------------------------------------------------------------------- #
# 既定値の正規化と、project の外への出力                                         #
# --------------------------------------------------------------------------- #
def test_a_symlinked_default_spec_dir_resolves_to_the_same_path_for_compile_and_evaluation(tmp_path):
    """system-spec が project の中の別 dir を指す symlink でも、compile と C05 は同じ実パスを使う。"""
    root = _project(tmp_path).resolve()
    real = root / "real"
    (root / "system-spec").rename(real)
    (root / "system-spec").symlink_to(real, target_is_directory=True)
    compile_side = _paths("--repo-root", str(root), cwd=tmp_path)
    assert compile_side["out_dir"] == str(real)
    assert compile_side["spec_state"] == str(real / "spec-state.json")
    _compile(root, cwd=tmp_path)
    assert json.loads((real / "compile-provenance.json").read_text(encoding="utf-8"))["paths"]["out_dir"] == "real"
    assert _paths("--docset", "system-spec", "--repo-root", str(root), cwd=tmp_path) == compile_side
    assert _paths("--docset", str(root / "system-spec"), cwd=tmp_path) == compile_side


@pytest.mark.parametrize(
    "out_dir",
    ["../outside", "outside-link", "ABSOLUTE"],
    ids=["dotdot", "symlink-to-outside", "absolute"],
)
def test_require_evaluable_stops_an_out_dir_outside_the_project_before_writing(tmp_path, out_dir):
    root = _project(tmp_path).resolve()
    outside = (tmp_path / "outside").resolve()
    outside.mkdir()
    (root / "outside-link").symlink_to(outside, target_is_directory=True)
    value = str(outside) if out_dir == "ABSOLUTE" else out_dir
    plain = _paths("--repo-root", str(root), "--out-dir", value, cwd=tmp_path)
    assert plain["out_dir"] == str(outside)
    process = _cli("paths", "--repo-root", str(root), "--out-dir", value, "--require-evaluable", cwd=tmp_path)
    assert process.returncode == 1 and "project の外へ書いた docset は評価できない" in process.stderr
    assert process.stdout == ""
    assert list(outside.iterdir()) == []


def test_require_evaluable_passes_an_out_dir_inside_the_project(tmp_path):
    root = _project(tmp_path).resolve()
    expected = _paths("--repo-root", str(root), "--out-dir", "build/spec", cwd=tmp_path)
    assert _paths("--repo-root", str(root), "--out-dir", "build/spec", "--require-evaluable", cwd=tmp_path) == expected
    assert _paths("--repo-root", str(root), "--require-evaluable", cwd=tmp_path) == _paths("--repo-root", str(root), cwd=tmp_path)


def test_paths_cli_rejects_out_dir_together_with_docset(tmp_path):
    process = _cli("paths", "--out-dir", "a", "--docset", "b", cwd=tmp_path)
    assert process.returncode != 0


@pytest.mark.parametrize("relative", ["absolute", "../escape", "", "nul\0path"])
def test_recorded_input_problem_rejects_non_relative_path_without_reading(tmp_path, relative):
    if relative == "absolute":
        relative = str(tmp_path / "inside.md")
    assert "project からの相対パスではない" in mod.recorded_input_problem(tmp_path, relative)


_GATE = SKILL_DIR.parents[1] / "scripts" / "validate-design-knowledge-refs.py"
_gate_spec = importlib.util.spec_from_file_location("validate_design_knowledge_refs_paths", _GATE)
gate = importlib.util.module_from_spec(_gate_spec)
_gate_spec.loader.exec_module(gate)

# 記録と参照に書くパスの正規形の表 (True=受け付ける)。`./x`・`x/` は正規化せずに拒む。
RECORDED_PATHS = [
    ("C:\\x", False), ("c:x", False), ("\\\\server\\share", False), ("//server/share", False),
    ("~/x", False), (".", False), ("./x", False), ("x/", False), ("x//y", False), ("x/./y", False),
    ("a\\b", False), ("", False), ("/abs", False), ("../x", False), ("x/../y", False), ("nul\0path", False),
    ("x", True), ("docs/a.md", True), (".hidden/x.md", True), ("x~", True),
]


@pytest.mark.parametrize(("value", "accepted"), RECORDED_PATHS, ids=[repr(value) for value, _ in RECORDED_PATHS])
def test_the_compiler_and_the_gate_judge_a_recorded_path_by_one_rule(tmp_path, value, accepted):
    """compile が証跡の記載名を照らす入口と、ゲートが参照名を照らす入口は、同じ行で同じ結論になる。"""
    finding = gate.check_knowledge_ref(f"{value}#中核概念", "ref", tmp_path, {})
    gate_accepts = finding is None or "参照先が実在しない" in finding
    assert (mod.recorded_input_problem(None, value) is None) == mod._is_project_relative(value) == gate_accepts == accepted, (
        mod.recorded_input_problem(None, value), finding
    )


@pytest.mark.parametrize("out_dir", [".", "~spec"], ids=["project-root", "tilde-name"])
def test_compile_refuses_an_out_dir_it_could_not_record(tmp_path, out_dir):
    """記録すると照合が拒む out_dir へは書かない (書けば、その docset は評価も保護の照合もできない)。"""
    root = _project(tmp_path).resolve()
    before = sorted(path.relative_to(root) for path in root.rglob("*"))
    process = _cli("compile", "--repo-root", str(root), "--out-dir", out_dir, cwd=root)
    assert process.returncode == 1 and "記録できない" in process.stderr, process.stdout + process.stderr
    assert sorted(path.relative_to(root) for path in root.rglob("*")) == before
    evaluable = _cli("paths", "--repo-root", str(root), "--out-dir", out_dir, "--require-evaluable", cwd=root)
    assert evaluable.returncode == 1 and "記録できない" in evaluable.stderr and evaluable.stdout == ""


@pytest.mark.parametrize("bad", [b"", b"{", None], ids=["empty", "json", "directory"])
def test_broken_provenance_explains_how_to_repair_and_compile_again(tmp_path, bad):
    root = _project(tmp_path).resolve()
    proof = root / "system-spec/compile-provenance.json"
    if bad is None:
        proof.mkdir()
    else:
        proof.write_bytes(bad)
    result = _cli("paths", "--docset", "system-spec", "--repo-root", str(root), cwd=root)
    assert result.returncode == 1
    assert str(proof) in result.stderr
    assert "生成証跡のパスを直すか、そこにあるファイル・ディレクトリを退けてから compile を再実行する" in result.stderr


def test_provenance_from_before_knowledge_target_binding_requires_recompile(tmp_path):
    root = _project(tmp_path).resolve()
    _compile(root, cwd=root)
    proof = root / "system-spec/compile-provenance.json"
    data = json.loads(proof.read_bytes())
    del data["knowledge_refs"]
    proof.write_text(json.dumps(data))
    with pytest.raises(mod.CompileError, match="古い形の生成証跡。compile を再実行する"):
        mod.docset_paths(root / "system-spec")
