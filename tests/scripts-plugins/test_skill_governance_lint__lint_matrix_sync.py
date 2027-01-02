"""生成物の検査設定と CI を実ファイルと検証用の設定で照合する。"""
from __future__ import annotations

import hashlib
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


SCOPED_LINTER = (
    "EXEMPT_NAMES = frozenset({'__init__.py'})\n"
    "EXEMPT_DIRECTORIES: frozenset[str] = {'__pycache__'}\n"
    "REPO_EXCLUDABLE_DIRECTORIES = frozenset({'tests', 'vendor'})\n"
)


@pytest.fixture
def scoped_matrix(generated_matrix, tmp_path):
    path, matrix = generated_matrix
    (tmp_path / "lint-a.py").write_text(SCOPED_LINTER, encoding="utf-8")
    vendored = tmp_path / "plugins/p/vendor/lib3p/a.py"
    vendored.parent.mkdir(parents=True)
    vendored.write_text("pass\n", encoding="utf-8")
    record = {"version": "1.0", "reason": "第三者のパッケージ",
              "files": {"plugins/p/vendor/lib3p/a.py": hashlib.sha256(b"pass\n").hexdigest()}}
    matrix["lints"][0]["id"] = "script-frontmatter"
    matrix["lints"][0]["ci_scope"] = {
        "description": "plugins/ を再帰検査する",
        "exclude_directories": {"tests": "pytest で検証する", "vendor": "配布元の形式を保つ"},
        "vendored_third_party": {"lib3p": record},
        "file_exemptions": {"canonical": ["EXEMPT_NAMES", "EXEMPT_DIRECTORIES"], "description": "検査器の定数が正本"},
    }
    return path, matrix


def _scope_errors(path, matrix, tmp_path):
    save(path, matrix)
    return [error for error in MOD.check_matrix(path, tmp_path) if error.startswith(("a: ", "script-frontmatter: "))]


def test_check_matrix_accepts_scope_backed_by_linter_constants(scoped_matrix, tmp_path):
    path, matrix = scoped_matrix
    assert _scope_errors(path, matrix, tmp_path) == []


@pytest.mark.parametrize(("edit", "message"), [
    (lambda scope: scope["file_exemptions"].__setitem__("canonical", ["EXEMPT_NAMES", "EXEMPT_FILES"]), "file_exemptions"),
    (lambda scope: scope["file_exemptions"].__setitem__("names", ["__init__.py"]), "file_exemptions は"),
    (lambda scope: scope["file_exemptions"].__setitem__("canonical", []), "file_exemptions は"),
    (lambda scope: scope["vendored_third_party"]["lib3p"]["files"].__setitem__("plugins/p/vendor/gone.py", "0" * 64),
     "plugins/p/vendor/gone.py"),
    (lambda scope: scope["vendored_third_party"]["lib3p"]["files"].__setitem__("plugins/p/lib3p.py", "0" * 64), "plugins/p/lib3p.py"),
    (lambda scope: scope["vendored_third_party"]["lib3p"].__setitem__("reason", " "), "vendored_third_party"),
    (lambda scope: scope["exclude_directories"].__setitem__("fixtures", "x"), "fixtures"),
    (lambda scope: scope["exclude_directories"].__setitem__("tests", "   "), "exclude_directories"),
    (lambda scope: scope.__setitem__("exclude_directory", {}), "未知のキー"),
    (lambda scope: scope.__setitem__("description", ""), "description"),
], ids=[
    "missing-constant", "unknown-exemption-key", "empty-canonical", "absent-third-party",
    "third-party-outside-vendor", "blank-third-party-reason", "unlisted-exclusion", "blank-exclusion-reason",
    "unknown-scope-key", "blank-description",
])
def test_check_matrix_rejects_scope_out_of_sync(scoped_matrix, tmp_path, edit, message):
    path, matrix = scoped_matrix
    edit(matrix["lints"][0]["ci_scope"])
    errors = _scope_errors(path, matrix, tmp_path)
    assert any(message in error for error in errors), errors


@pytest.mark.parametrize("source", [
    "REPO_EXCLUDABLE_DIRECTORIES = ['tests', 'vendor']\nEXEMPT_NAMES = EXEMPT_DIRECTORIES = {'x'}\n",
    SCOPED_LINTER + "REPO_EXCLUDABLE_DIRECTORIES = compute()\n",
    "def (\n",
], ids=["list-literal", "reassigned", "syntax-error"])
def test_check_matrix_requires_set_literal_constants(scoped_matrix, tmp_path, source):
    path, matrix = scoped_matrix
    (tmp_path / "lint-a.py").write_text(source, encoding="utf-8")
    errors = _scope_errors(path, matrix, tmp_path)
    assert any("REPO_EXCLUDABLE_DIRECTORIES" in error for error in errors), errors


@pytest.mark.parametrize(
    ("scope", "message"), [("", "空でない説明文"), (["plugins"], "空でない説明文")], ids=["empty-string", "list"],
)
def test_check_matrix_rejects_invalid_scope_type(generated_matrix, tmp_path, scope, message):
    path, matrix = generated_matrix
    matrix["lints"][0]["ci_scope"] = scope
    assert any(message in error for error in _scope_errors(path, matrix, tmp_path))


@pytest.mark.parametrize(("edit", "diagnostic"), [
    (lambda entry: entry.update(ci_scope="L7 の記述"), "ci_scope"),
    (lambda entry: entry["ci_scope"].pop("exclude_directories"), "exclude_directories"),
    (lambda entry: entry["ci_scope"].pop("file_exemptions"), "file_exemptions"),
    (lambda entry: entry["ci_scope"]["file_exemptions"].update(canonical=["REPO_EXCLUDABLE_DIRECTORIES"]), "file_exemptions"),
], ids=["legacy-scope", "missing-directories", "missing-exemptions", "wrong-canonical"])
def test_frontmatter_scope_rejects_invalid_contract(scoped_matrix, tmp_path, edit, diagnostic):
    path, matrix = scoped_matrix
    entry = matrix["lints"][0]
    entry["id"] = "script-frontmatter"
    entry["ci_scope"]["vendored_third_party"] = {}
    edit(entry)
    save(path, matrix)

    assert any(diagnostic in error and "script-frontmatter" in error for error in MOD.check_matrix(path, tmp_path))


def test_frontmatter_scope_allows_literal_forms_and_descriptive_text(scoped_matrix, tmp_path):
    path, matrix = scoped_matrix
    entry = matrix["lints"][0]
    entry["id"] = "script-frontmatter"
    entry["ci_scope"]["vendored_third_party"] = {}
    entry["ci_scope"]["file_exemptions"]["description"] = "起動される __init__.py は検査する"
    (tmp_path / "lint-a.py").write_text(
        "EXEMPT_NAMES = ('__init__.py',)\nEXEMPT_DIRECTORIES = frozenset()\n"
        "REPO_EXCLUDABLE_DIRECTORIES = set(frozenset(('tests', 'vendor')))\n",
        encoding="utf-8",
    )
    save(path, matrix)

    assert MOD.check_matrix(path, tmp_path) == []


def test_frontmatter_scope_detects_exclusion_constant_drift(scoped_matrix, tmp_path):
    path, matrix = scoped_matrix
    entry = matrix["lints"][0]
    entry["id"] = "script-frontmatter"
    entry["ci_scope"]["vendored_third_party"] = {}
    (tmp_path / "lint-a.py").write_text(SCOPED_LINTER.replace("'vendor'", "'vendor', 'extra'"), encoding="utf-8")
    save(path, matrix)

    assert any("exclude_directories" in error and "extra" in error for error in MOD.check_matrix(path, tmp_path))


def test_frontmatter_scope_detects_changed_vendor_bytes(scoped_matrix, tmp_path):
    path, matrix = scoped_matrix
    (tmp_path / "plugins/p/vendor/lib3p/a.py").write_text("print('local change')\n", encoding="utf-8")

    assert any("SHA-256" in error for error in _scope_errors(path, matrix, tmp_path))


def test_matrix_requires_frontmatter_row_when_ci_runs_it(generated_matrix, tmp_path):
    path, matrix = generated_matrix
    (tmp_path / "ci.yml").write_text("run: python3 lint-a.py && python3 lint-script-frontmatter.py\n", encoding="utf-8")
    save(path, matrix)

    assert any("script-frontmatter: CI が使う検査台帳の項目が不在" in error for error in MOD.check_matrix(path, tmp_path))
