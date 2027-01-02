"""生成物の検査設定と CI を実ファイルと検証用の設定で照合する。"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/skill-governance-lint/scripts/lint-matrix-sync.py"
REAL_MATRIX = ROOT / "plugins/harness-creator/references/lint-matrix.json"

SPEC = importlib.util.spec_from_file_location("lint_matrix_sync_under_test", SCRIPT)
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


@pytest.fixture
def generated_matrix(tmp_path):
    (tmp_path / "checker.py").write_text("check-generated / lint-matrix.json", encoding="utf-8")
    (tmp_path / "lint-a.py").touch()
    (tmp_path / "validate-b.py").touch()
    (tmp_path / "ci.yml").write_text("run: python3 lint-a.py\n", encoding="utf-8")
    matrix = {
        "version": 2,
        "consumers": {"generated": "checker.py", "ci": ["ci.yml"]},
        "lints": [
            {"id": "a", "script": "lint-a.py", "script_path": "lint-a.py",
             "contexts": ["generated", "ci"], "generated": {"when": "always", "args": []}},
            {"id": "b", "script": "validate-b.py", "script_path": "validate-b.py",
             "contexts": ["generated"], "generated": {"when": "governed-skill", "args": ["$skill"]},
             "ci_exclusion_reason": "生成物を使用する検査"},
        ],
    }
    return tmp_path / "lint-matrix.json", matrix


def save(path, matrix):
    path.write_text(json.dumps(matrix), encoding="utf-8")


def test_check_matrix_passes_when_consistent(generated_matrix, tmp_path):
    path, matrix = generated_matrix
    save(path, matrix)
    assert MOD.check_matrix(path, tmp_path) == []


@pytest.mark.parametrize(("field", "value", "message"), [
    ("when", "invalid", "generated.when"),
    ("when", [], "generated.when"),
    ("args", ["$missing"], "generated.args"),
    ("args", "--argument", "generated.args"),
])
def test_check_matrix_rejects_invalid_generated_configuration(generated_matrix, tmp_path, field, value, message):
    path, matrix = generated_matrix
    matrix["lints"][1]["generated"][field] = value
    save(path, matrix)
    assert any(message in error for error in MOD.check_matrix(path, tmp_path))


def test_generated_consumer_must_use_the_matrix(generated_matrix, tmp_path):
    path, matrix = generated_matrix
    (tmp_path / "checker.py").write_text("check-generated", encoding="utf-8")
    save(path, matrix)
    assert any("consumers.generated" in error for error in MOD.check_matrix(path, tmp_path))


def test_generated_context_requires_an_invocation(generated_matrix, tmp_path):
    path, matrix = generated_matrix
    del matrix["lints"][1]["generated"]
    save(path, matrix)
    assert any("when/args" in error for error in MOD.check_matrix(path, tmp_path))


@pytest.mark.parametrize("ci", ["", "# python3 lint-a.py\n", "run: python3 example.py # lint-a.py\n"])
def test_check_matrix_ignores_comment_only_ci_mentions(generated_matrix, tmp_path, ci):
    path, matrix = generated_matrix
    (tmp_path / "ci.yml").write_text(ci, encoding="utf-8")
    save(path, matrix)
    assert any("lint-a.py" in error and "実行行に不在" in error for error in MOD.check_matrix(path, tmp_path))


def test_check_matrix_requires_exclusion_reason_when_ci_absent(generated_matrix, tmp_path):
    path, matrix = generated_matrix
    del matrix["lints"][1]["ci_exclusion_reason"]
    save(path, matrix)
    assert any("ci_exclusion_reason" in error for error in MOD.check_matrix(path, tmp_path))


def test_main_real_repo_matrix_is_consistent():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(REAL_MATRIX.relative_to(ROOT))],
        capture_output=True, text=True, cwd=ROOT,
    )
    assert proc.returncode == 0, proc.stderr
    assert "整合" in proc.stdout


def test_main_self_test_ok():
    proc = subprocess.run([sys.executable, str(SCRIPT), "--self-test"], capture_output=True, text=True)
    assert proc.returncode == 0 and "ok" in proc.stdout


def test_main_usage_without_args():
    proc = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    assert proc.returncode == 2


def test_main_violation_exit1(generated_matrix, tmp_path):
    path, matrix = generated_matrix
    del matrix["lints"][1]["ci_exclusion_reason"]
    save(path, matrix)
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, cwd=tmp_path,
    )
    assert proc.returncode == 1 and "FAIL" in proc.stderr
