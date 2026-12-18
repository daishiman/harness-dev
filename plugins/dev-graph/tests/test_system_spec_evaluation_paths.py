"""評価先を開始時の C24 receipt に束縛し、fork の cwd から分離する。"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
PREPARE = PLUGIN / "skills/run-dev-graph-system-spec/scripts/build-evaluation-context.py"
RESOLVE = PLUGIN / "scripts/resolve-repo-context.py"


@pytest.fixture
def evaluation_repo(tmp_path):
    root = tmp_path / "caller repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "-q", "--allow-empty",
                    "-m", "fixture"], check=True)
    (root / "system-spec").mkdir()
    (root / "system-spec/index.md").write_text("# specification\n")
    (root / "system-spec/compile-provenance.json").write_text("{}\n")
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    proc = subprocess.run([sys.executable, "-B", str(RESOLVE), "--repo-root", str(root),
                           "--mode", "write"], env=env, check=True, capture_output=True, text=True)
    receipt = tmp_path / "context.json"
    receipt.write_text(proc.stdout)
    return root, receipt, env


def run_prepare(data, cwd, output="eval-log/completeness.json"):
    _, receipt, env = data
    output_args = ["--new-report"] if output is None else ["--output", output]
    return subprocess.run([sys.executable, "-B", str(PREPARE), "--context-receipt",
                           str(receipt), *output_args], cwd=cwd, env=env,
                          capture_output=True, text=True, check=False)


def test_fork_cwd_does_not_change_evaluation_target(evaluation_repo, tmp_path):
    root, _, _ = evaluation_repo
    foreign = tmp_path / "different repo"
    (foreign / "system-spec").mkdir(parents=True)
    (foreign / "system-spec/index.md").write_text("# unrelated\n")
    before = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
    caller = run_prepare(evaluation_repo, root)
    fork = run_prepare(evaluation_repo, foreign)
    assert caller.returncode == fork.returncode == 0, fork.stderr
    assert json.loads(caller.stdout) == json.loads(fork.stdout)
    result = json.loads(fork.stdout)
    assert shlex.split(result["skill_args"]) == [
        "--spec-dir", str(root / "system-spec"), "--output", str(root / "eval-log/completeness.json")]
    assert result["evidence_ref"] == "eval-log/completeness.json"
    assert before == sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def test_repeated_evaluation_preserves_prior_report(evaluation_repo):
    root, _, _ = evaluation_repo
    first = run_prepare(evaluation_repo, root, output=None)
    assert first.returncode == 0, first.stderr
    previous = json.loads(first.stdout)
    previous_path = root / previous["evidence_ref"]
    previous_path.parent.mkdir()
    previous_path.write_text('{"verdict":"PASS"}\n')

    second = run_prepare(evaluation_repo, root, output=None)
    assert second.returncode == 0, second.stderr
    current = json.loads(second.stdout)
    assert current["evidence_ref"] != previous["evidence_ref"]
    assert Path(current["output"]) == root / current["evidence_ref"]
    assert not Path(current["output"]).exists()

    repeated = run_prepare(evaluation_repo, root, output=previous["evidence_ref"])
    assert repeated.returncode == 1 and "already exists" in repeated.stderr
    assert json.loads(previous_path.read_text()) == {"verdict": "PASS"}


@pytest.mark.parametrize("output", [None, "eval-log/completeness.json"])
def test_evaluation_rejects_missing_compile_provenance(evaluation_repo, output):
    root, _, _ = evaluation_repo
    (root / "system-spec/compile-provenance.json").unlink()
    proc = run_prepare(evaluation_repo, root, output=output)
    assert proc.returncode == 1
    assert proc.stdout == ""
    assert "compile-provenance.json" in proc.stderr
    assert not (root / "eval-log").exists()


@pytest.mark.parametrize("field", ["repo_root", "repository_id", "worktree_id", "git_common_dir", "git_dir"])
def test_rejects_changed_context_identity(evaluation_repo, tmp_path, field):
    _, receipt, _ = evaluation_repo
    doc = json.loads(receipt.read_text())
    doc[field] = str(tmp_path) if field.endswith("root") or field.endswith("dir") else "foreign"
    receipt.write_text(json.dumps(doc))
    proc = run_prepare(evaluation_repo, tmp_path)
    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "evaluation_context_invalid:" in proc.stderr


def test_rejects_changed_content_root(evaluation_repo, tmp_path):
    _, receipt, _ = evaluation_repo
    doc = json.loads(receipt.read_text())
    doc["content_roots"]["system_spec"] = str(tmp_path)
    receipt.write_text(json.dumps(doc))
    assert run_prepare(evaluation_repo, tmp_path).returncode != 0


@pytest.mark.parametrize("output", ["../outside.json", "/tmp/outside.json", "docs/report.json", "eval-log/../report.json"])
def test_rejects_unbound_output(evaluation_repo, tmp_path, output):
    proc = run_prepare(evaluation_repo, tmp_path, output)
    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "evaluation_context_invalid:" in proc.stderr


@pytest.mark.parametrize("link", ["system-spec", "eval-log"])
def test_rejects_symlink_escape(evaluation_repo, tmp_path, link):
    root, _, _ = evaluation_repo
    outside = tmp_path / "outside"
    outside.mkdir()
    if link == "system-spec":
        (root / link / "index.md").unlink()
        (root / link / "compile-provenance.json").unlink()
        (root / link).rmdir()
    (root / link).symlink_to(outside, target_is_directory=True)
    proc = run_prepare(evaluation_repo, tmp_path)
    assert proc.returncode != 0
    assert proc.stdout == ""
    assert "evaluation_context_invalid:" in proc.stderr


def test_rejects_conflicting_project_environment(evaluation_repo, tmp_path):
    evaluation_repo[2]["CLAUDE_PROJECT_DIR"] = str(tmp_path)
    assert run_prepare(evaluation_repo, tmp_path).returncode != 0


def test_preflight_checks_writer_location_before_spec_creation(evaluation_repo):
    root, receipt, env = evaluation_repo
    (root / "system-spec/index.md").unlink()
    (root / "system-spec/compile-provenance.json").unlink()
    (root / "system-spec").rmdir()

    def preflight():
        return subprocess.run([sys.executable, "-B", str(PREPARE), "--context-receipt", str(receipt), "--preflight"],
                              cwd=root, env=env, capture_output=True, text=True, check=False)

    before = preflight()
    assert before.returncode == 0, before.stderr
    assert not (root / "system-spec").exists()
    assert run_prepare(evaluation_repo, root).returncode != 0

    config = root / ".dev-graph/config.json"
    config.parent.mkdir(exist_ok=True)
    config.write_text(json.dumps({"content_roots": {"system_spec": "private/specifications"}}))
    changed = subprocess.run([sys.executable, "-B", str(RESOLVE), "--repo-root", str(root), "--mode", "write"],
                             env=env, check=True, capture_output=True, text=True)
    receipt.write_text(changed.stdout)
    failure = preflight()
    assert failure.returncode == 1 and "<repo-root>/system-spec" in failure.stderr
    assert not (root / "private").exists()
