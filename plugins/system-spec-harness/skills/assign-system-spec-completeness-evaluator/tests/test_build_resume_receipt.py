"""build-resume-receipt.py (再利用 receipt の production writer) の振る舞いテスト。

writer は canonical PASS report・fork ledger・具体的 session・現在の artifact snapshot・
3 gate の再実行がすべて揃ったときだけ receipt を書く。ここでは正常系 1 件と、
拒否すべき 4 種 (canonical 以外の report / session "unknown" / snapshot 不一致 / gate 失敗)
を実プロセスで確かめる。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from completeness_test_support import SKILL_DIR, golden_report, write_ledger, write_matrix

WRITER = SKILL_DIR / "scripts" / "build-resume-receipt.py"
LEDGER = Path("eval-log/system-spec-harness/audit-fork-ledger.jsonl")
REPORT = Path("system-spec/completeness-report.json")
RECEIPT = Path("system-spec/resume-receipt.json")
COMPILER = SKILL_DIR.parent / "run-system-spec-compile/scripts/compile-spec-doc.py"
COMPILE_FIXTURES = SKILL_DIR.parent / "run-system-spec-compile/fixtures"
INPUTS = {"system-spec/spec-state.json", "system-spec/fetched-references.json"}


def _run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", "-B", str(WRITER), "--repo-root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _snapshot(root: Path, *args: str) -> dict:
    process = _run(root, *args, "--print-artifact-snapshot")
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout)


def _version() -> str:
    return subprocess.check_output([sys.executable, "-I", "-B", str(COMPILER), "source-version"], text=True).strip()


def _provenance(root: Path, version: str, *, indent: int | None = None) -> str:
    """既定の場所への compile が書く形の生成証跡 (読んだ入力の今の中身を記録する)。"""
    return json.dumps({
        "source_version": version,
        "artifacts": {},
        "paths": {
            "out_dir": "system-spec",
            "spec_state": "system-spec/spec-state.json",
            "references": "system-spec/fetched-references.json",
        },
        "knowledge_refs": {},
        "inputs": {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in sorted(INPUTS)},
    }, indent=indent)


def _project(tmp_path: Path) -> Path:
    """writer が受理する最小の利用側 repo (完全な matrix・空の出典・生成証跡・PASS report・ledger)。

    評価は compile の生成証跡がある docset だけを受けるので、手で置いた章にも、既定の場所への
    compile が書く形の証跡を添える (章の中身は writer の試験の関心ではない)。
    """
    root = tmp_path / "project"
    spec = root / "system-spec"
    spec.mkdir(parents=True)
    write_matrix(spec / "spec-state.json")
    (spec / "fetched-references.json").write_text(json.dumps({"references": []}), encoding="utf-8")
    (spec / "index.md").write_text("# index\n", encoding="utf-8")
    (spec / "00-requirements-definition.md").write_text("# 要件定義\n", encoding="utf-8")
    (spec / "compile-provenance.json").write_text(_provenance(root, _version()), encoding="utf-8")
    ledger = root / LEDGER
    ledger.parent.mkdir(parents=True)
    write_ledger(ledger)
    report = golden_report()
    report["artifact_snapshot"] = _snapshot(root)
    (root / REPORT).write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    return root


def _write_args(session: str = "sess-1", report: Path = REPORT) -> list[str]:
    return ["--report", str(report), "--fork-ledger", str(LEDGER), "--session", session, "--output", str(RECEIPT)]


def test_writer_builds_a_digest_bound_receipt_from_a_canonical_pass_report(tmp_path):
    root = _project(tmp_path)
    process = _run(root, *_write_args())
    assert process.returncode == 0, process.stdout + process.stderr
    receipt = json.loads((root / RECEIPT).read_text(encoding="utf-8"))
    assert receipt["verdict"] == "PASS"
    assert receipt["evaluator"]["session_id"] == "sess-1"
    assert receipt["evaluator"]["report_path"] == REPORT.as_posix()
    assert receipt["artifacts"][REPORT.as_posix()] == receipt["evaluator"]["report_sha256"]


def test_writer_rejects_a_report_outside_the_canonical_path(tmp_path):
    root = _project(tmp_path)
    other = root / "eval-log" / "completeness-report.json"
    other.write_text((root / REPORT).read_text(encoding="utf-8"), encoding="utf-8")
    process = _run(root, *_write_args(report=other.relative_to(root)))
    assert process.returncode == 2
    assert "canonical path" in json.loads(process.stdout)["error"]
    assert not (root / RECEIPT).exists()


def test_writer_rejects_the_unknown_session(tmp_path):
    root = _project(tmp_path)
    process = _run(root, *_write_args(session="unknown"))
    assert process.returncode == 2
    assert "concrete evaluator session" in json.loads(process.stdout)["error"]
    assert not (root / RECEIPT).exists()


def test_writer_rejects_inputs_changed_after_the_snapshot(tmp_path):
    root = _project(tmp_path)
    (root / "system-spec" / "index.md").write_text("# index (評価後に変更)\n", encoding="utf-8")
    process = _run(root, *_write_args())
    assert process.returncode == 2
    assert "artifact snapshot differs" in json.loads(process.stdout)["error"]
    assert not (root / RECEIPT).exists()


def test_snapshot_pins_current_compile_provenance_before_evaluation(tmp_path):
    root = _project(tmp_path)
    relative = "system-spec/compile-provenance.json"
    path = root / relative
    assert _snapshot(root)["artifacts"][relative] == hashlib.sha256(path.read_bytes()).hexdigest()

    # 評価の後で証跡の bytes が変われば (記録の中身が同じでも)、report の snapshot と食い違う。
    path.write_text(_provenance(root, _version(), indent=2))
    process = _run(root, *_write_args())
    assert process.returncode == 2
    assert "artifact snapshot differs" in json.loads(process.stdout)["error"]

    path.write_text(_provenance(root, "old"))
    process = _run(root, "--print-artifact-snapshot")
    assert process.returncode == 2 and "現在の生成契約" in json.loads(process.stdout)["error"]


def test_snapshot_stops_on_a_docset_without_compile_provenance(tmp_path):
    """証跡の無い docset は、既定の場所でも snapshot を取らずに止め、compile を実行するよう診断する。

    束縛を「証跡があれば」に戻すと、compile の出力と確かめられない docset に receipt ができる。
    """
    root = _project(tmp_path)
    (root / "system-spec" / "compile-provenance.json").unlink()
    for args in ((), ("--spec-dir", "system-spec")):
        process = _run(root, *args, "--print-artifact-snapshot")
        assert process.returncode == 2
        error = json.loads(process.stdout)["error"]
        assert "compile-provenance.json) が無い" in error and "compile を実行する" in error
    process = _run(root, *_write_args())
    assert process.returncode == 2 and "compile を実行する" in json.loads(process.stdout)["error"]
    assert not (root / RECEIPT).exists()


def test_writer_rejects_a_failing_gate_even_when_the_report_claims_pass(tmp_path):
    root = _project(tmp_path)
    write_matrix(root / "system-spec" / "spec-state.json", complete=False)
    # 入力を変えた後に compile し直した状態にする (証跡の照合ではなく gate の再実行で止まることを見る)。
    (root / "system-spec" / "compile-provenance.json").write_text(_provenance(root, _version()), encoding="utf-8")
    report = json.loads((root / REPORT).read_text(encoding="utf-8"))
    report["artifact_snapshot"] = _snapshot(root)
    (root / REPORT).write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    process = _run(root, *_write_args())
    assert process.returncode == 2
    assert "G-matrix failed" in json.loads(process.stdout)["error"]
    assert not (root / RECEIPT).exists()


KNOWLEDGE_DOC = "docs/doctrine.md"


def _cite_project_knowledge(root: Path) -> None:
    """design_applications が project の中の doctrine 文書を引く spec-state にする。"""
    doctrine = root / KNOWLEDGE_DOC
    doctrine.parent.mkdir(parents=True)
    doctrine.write_text("# 設計原則\n\n## 境界を先に決める\n\n本文。\n", encoding="utf-8")
    state_path = root / "system-spec" / "spec-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["qa_log"][0]["design_applications"] = [{
        "knowledge_ref": f"{KNOWLEDGE_DOC}#境界を先に決める",
        "principle": "境界を先に決める",
        "applicability": "applied",
        "rationale": "記録した入力の照合の試験",
        "tradeoffs": ["境界の変更は章の作り直しを伴う"],
    }]
    state_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")


def _compiled_project(tmp_path: Path, *compile_args: str, knowledge: bool = False) -> Path:
    """入力の正本を <project>/system-spec に置き、実際の compile で docset を書いた project。"""
    root = (tmp_path / "project").resolve()
    inputs = root / "system-spec"
    inputs.mkdir(parents=True)
    for name in ("spec-state.json", "fetched-references.json"):
        shutil.copy(COMPILE_FIXTURES / name, inputs / name)
    if knowledge:
        _cite_project_knowledge(root)
    process = subprocess.run(
        [sys.executable, "-I", "-B", str(COMPILER), "compile", "--repo-root", str(root), *compile_args],
        capture_output=True, text=True, check=False, cwd=tmp_path,
    )
    assert process.returncode == 0, process.stdout + process.stderr
    return root


def _docset_keys(root: Path, docset: Path) -> set[str]:
    relative = docset.relative_to(root).as_posix()
    return {f"{relative}/{path.name}" for path in docset.glob("*.md")} | {f"{relative}/compile-provenance.json"} | INPUTS


def test_a_docset_compiled_elsewhere_is_evaluated_where_compile_wrote_it(tmp_path):
    """compile --out-dir から C05 Step 0 の照合値と snapshot まで、同じ解決済みの場所が届く。"""
    root = _compiled_project(tmp_path, "--out-dir", "build/spec")
    docset = root / "build" / "spec"
    resolved = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", str(COMPILER), "paths", "--docset", str(docset), "--repo-root", str(root)],
        text=True,
    ))
    assert resolved["out_dir"] == str(docset)
    assert resolved["project_root"] == str(root)
    assert resolved["spec_state"] == str(root / "system-spec" / "spec-state.json")
    assert resolved["provenance"] == str(docset / "compile-provenance.json")

    snapshot = _snapshot(root, "--spec-dir", resolved["out_dir"])
    assert set(snapshot["artifacts"]) == _docset_keys(root, docset)
    assert snapshot["artifacts"]["build/spec/index.md"] == hashlib.sha256((docset / "index.md").read_bytes()).hexdigest()
    assert _snapshot(root, "--spec-dir", "build/spec") == snapshot
    # 既定の場所には章が無い。既定値で組み立て直す実装はここで止まる。
    assert _run(root, "--print-artifact-snapshot").returncode == 2


def test_the_default_docset_snapshot_keeps_the_same_keys(tmp_path):
    root = _compiled_project(tmp_path)
    docset = root / "system-spec"
    snapshot = _snapshot(root)
    assert set(snapshot["artifacts"]) == _docset_keys(root, docset)
    assert _snapshot(root, "--spec-dir", str(docset)) == snapshot


def test_a_moved_docset_is_not_evaluated(tmp_path):
    root = _compiled_project(tmp_path, "--out-dir", "build/spec")
    shutil.copytree(root / "build" / "spec", root / "moved")
    process = _run(root, "--spec-dir", "moved", "--print-artifact-snapshot")
    assert process.returncode == 2
    assert "一致しない" in json.loads(process.stdout)["error"]


def test_writer_binds_only_the_docset_compiled_to_the_canonical_location(tmp_path):
    root = _compiled_project(tmp_path, "--out-dir", "build/spec")
    process = _run(root, "--spec-dir", "build/spec", *_write_args())
    assert process.returncode == 2
    assert "canonical location" in json.loads(process.stdout)["error"]
    assert not (root / RECEIPT).exists()


def test_a_docset_compiled_from_other_inputs_is_not_evaluated(tmp_path):
    """compile の後で入力を書き換えた docset は、snapshot を取る前に止まる (R1 はこの値で評価する)。"""
    for args, where in (((), "system-spec"), (("--out-dir", "build/spec"), "build/spec")):
        root = _compiled_project(tmp_path / where.replace("/", "-"), *args)
        assert _snapshot(root, "--spec-dir", where)
        state = root / "system-spec" / "spec-state.json"
        state.write_bytes(state.read_bytes() + b"\n")
        process = _run(root, "--spec-dir", where, "--print-artifact-snapshot")
        assert process.returncode == 2
        assert "system-spec/spec-state.json (中身が違う)" in json.loads(process.stdout)["error"]


RECORDED = ["system-spec/spec-state.json", "system-spec/fetched-references.json", KNOWLEDGE_DOC]


def _swap_for_symlink(root: Path, relative: str, target_dir: Path) -> Path:
    """記録した入力を、同じ bytes を持つ target_dir の下のファイルへの symlink に替える。"""
    target_dir.mkdir(parents=True, exist_ok=True)
    real = target_dir / Path(relative).name
    real.write_bytes((root / relative).read_bytes())
    (root / relative).unlink()
    (root / relative).symlink_to(real)
    return real


def _docset_paths(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-I", "-B", str(COMPILER), "paths", "--docset", "system-spec", "--repo-root", str(root)],
        capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize("relative", RECORDED)
def test_an_input_swapped_for_an_outside_symlink_stops_both_entry_points_with_one_diagnosis(tmp_path, relative):
    """中身が同じでも、実パスが project の外へ出る入力は評価の入口 (paths --docset) と snapshot の両方で止まる。

    snapshot は compile の照合 (recorded_input_problem) の診断をそのまま返す。snapshot だけが別の照合
    (例えば path escapes repo root) を持つと、入口ごとに止まる理由が食い違う。
    """
    root = _compiled_project(tmp_path, knowledge=True)
    real = _swap_for_symlink(root, relative, (tmp_path / "outside").resolve())
    paths = _docset_paths(root)
    assert paths.returncode == 1 and paths.stdout == ""
    assert f"{relative} (実パスが project の外: {real})。compile を再実行する" in paths.stderr
    snapshot = _run(root, "--print-artifact-snapshot")
    assert snapshot.returncode == 2
    assert json.loads(snapshot.stdout)["error"] == paths.stderr.strip()


@pytest.mark.parametrize("relative", sorted(INPUTS))
def test_a_fixed_input_swapped_for_an_inside_symlink_with_the_same_bytes_passes(tmp_path, relative):
    root = _compiled_project(tmp_path, knowledge=True)
    _swap_for_symlink(root, relative, root / "mirror")
    assert _docset_paths(root).returncode == 0
    assert _snapshot(root)


def test_the_snapshot_itself_requires_the_provenance_it_binds(tmp_path):
    """snapshot は証跡の存在を条件にせず束縛する。paths --docset の照合を経ずに呼んでも、証跡が無ければ止まる。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_resume_receipt_snapshot", WRITER)
    assert spec and spec.loader
    writer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(writer)
    root = _project(tmp_path).resolve()
    docset = root / "system-spec"
    paths = {
        "out_dir": docset,
        "spec_state": docset / "spec-state.json",
        "references": docset / "fetched-references.json",
        "provenance": docset / "compile-provenance.json",
    }
    assert "system-spec/compile-provenance.json" in writer.build_artifact_snapshot(root, paths, set())["artifacts"]
    paths["provenance"].unlink()
    with pytest.raises(ValueError, match="生成証跡 .* が無い"):
        writer.build_artifact_snapshot(root, paths, set())


@pytest.mark.parametrize("name", sorted(INPUTS))
def test_snapshot_rejects_a_fixed_input_swapped_between_paths_and_snapshot(tmp_path, name):
    import runpy

    writer = runpy.run_path(str(WRITER))
    root = _project(tmp_path).resolve()
    paths = writer["resolve_docset"](root, None)
    changed = root / name
    changed.write_bytes(changed.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="中身が違う"):
        writer["build_artifact_snapshot"](root, paths, set())


def test_snapshot_digests_are_the_bytes_checked_by_the_compiler(tmp_path, monkeypatch):
    import runpy

    writer = runpy.run_path(str(WRITER))
    root = _project(tmp_path).resolve()
    paths = writer["resolve_docset"](root, None)
    compiler = writer["compiler"]
    received = root / "system-spec/spec-state.json"
    expected = hashlib.sha256(received.read_bytes()).hexdigest()

    def swap_after_snapshot_read(*args):
        response = compiler(*args)
        if "--snapshot" in args:
            received.write_bytes(received.read_bytes() + b"\n")
        return response

    monkeypatch.setitem(writer["build_artifact_snapshot"].__globals__, "compiler", swap_after_snapshot_read)
    snapshot = writer["build_artifact_snapshot"](root, paths, set())
    assert snapshot["artifacts"][received.relative_to(root).as_posix()] == expected
    assert hashlib.sha256(received.read_bytes()).hexdigest() != expected


@pytest.mark.parametrize("swap", ["incomplete", "same-meaning-other-bytes"])
def test_receipt_gates_judge_the_snapshot_bytes_when_the_spec_state_changes_after_it(tmp_path, monkeypatch, capsys, swap):
    """snapshot の後で spec-state を差し替えても、G-matrix と G-source-citation は snapshot の中身を判定する。

    判定した bytes の digest、snapshot と receipt に記録した digest、compile の生成証跡の digest が全部一致する。
    差し替えた中身 (未収集セルが残る matrix / 同じ意味で bytes だけ違う matrix) はどのゲートも読まない。
    """
    import runpy

    writer = runpy.run_path(str(WRITER))
    root = _project(tmp_path).resolve()
    relative = sorted(INPUTS)[1]
    assert relative.endswith("spec-state.json")
    state = root / relative
    original = state.read_bytes()
    expected = hashlib.sha256(original).hexdigest()
    compiler = writer["compiler"]
    checked_gate = writer["checked_gate"]
    judged: dict[str, set[str]] = {}

    def swap_after_snapshot(*args):
        response = compiler(*args)
        if "--snapshot" in args:
            if swap == "incomplete":
                write_matrix(state, complete=False)
            else:
                state.write_bytes(original + b"\n\n")
            assert state.read_bytes() != original
        return response

    def observed_gate(command, *, label):
        for flag in ("--matrix", "--targets", "--state"):
            if flag in command:
                judged.setdefault(label, set()).add(
                    hashlib.sha256(Path(command[command.index(flag) + 1]).read_bytes()).hexdigest()
                )
        return checked_gate(command, label=label)

    # run_path が返すのは globals の写しなので、main が引く globals そのものを差し替える。
    module_globals = writer["main"].__globals__
    monkeypatch.setitem(module_globals, "compiler", swap_after_snapshot)
    monkeypatch.setitem(module_globals, "checked_gate", observed_gate)
    assert writer["main"](["--repo-root", str(root), *_write_args()]) == 0, capsys.readouterr().out
    assert state.read_bytes() != original
    assert judged == {"G-matrix": {expected}, "G-source-citation": {expected}}
    receipt = json.loads((root / RECEIPT).read_text(encoding="utf-8"))
    provenance = json.loads((root / "system-spec" / "compile-provenance.json").read_text(encoding="utf-8"))
    assert receipt["artifacts"][relative] == provenance["inputs"][relative] == expected
    assert hashlib.sha256(state.read_bytes()).hexdigest() != expected
