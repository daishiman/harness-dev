"""公開前の schema hook が、guard に渡す JSON argv からも intake.json を正しく取り出す契約。

外部変更 guard の preview・execute は `--command-json '<JSON argv>'` を受け取り、そのコマンド文字列にも
PreToolUse hook が発火する。JSON の要素区切り (`", "` と `","`)・相対パス・絶対パスのどれでも
同じ intake.json を検証し、取り出せないときは block することを確かめる。
v2 の intake.json は intake.schema.json で、phase 成果物の経路の公開写し (publication を持つ intake.json と、
承認した SHA-256 つきの改訂候補 intake-revision-<rev>.json) は finalize の output.schema.json と v2 の
notion_target の形で検証する (validate_intake_schema.py が中身で契約を選ぶ)。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import publication_copy, write_phase_artifacts


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
HOOK = PLUGIN_ROOT / "hooks" / "pre-publish-schema-validate.py"
BASE_INTAKE = PLUGIN_ROOT / "fixtures" / "example-team-onboarding" / "intake.json"
PIPELINE = f"{PLUGIN_ROOT}/scripts/intake_publish_pipeline.py"
GATES = PLUGIN_ROOT / "skills" / "run-intake-finalize" / "scripts" / "record-finalize-gates.py"
HINT = "team-onboarding"


def _env() -> dict:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("CLAUDE_PLUGIN_ROOT", None)
    return env


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """tmp_path を project root とし、output/<hint>/intake.json に schema 適合の fixture を置く。"""
    out = tmp_path / "output" / HINT
    out.mkdir(parents=True)
    shutil.copyfile(BASE_INTAKE, out / "intake.json")
    shutil.copyfile(BASE_INTAKE.with_name("purpose.json"), out / "purpose.json")
    return tmp_path


@pytest.fixture
def phase_project(tmp_path: Path) -> Path:
    """output/<hint>/intake.json に、phase 成果物から render → convert → gates まで進めた公開写しを置く。"""
    out = write_phase_artifacts(tmp_path / "output" / HINT)
    converted = publication_copy(out)
    assert converted.returncode == 0, converted.stderr
    gates = subprocess.run([sys.executable, str(GATES), str(out)], capture_output=True, text=True, check=False)
    assert gates.returncode == 0, gates.stdout + gates.stderr
    return tmp_path


def run_hook(command: str, cwd: Path) -> subprocess.CompletedProcess:
    payload = {"tool_input": {"command": command}, "cwd": str(cwd)}
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload), capture_output=True, text=True, env=_env(), check=False,
    )


def guard_preview(argv: list[str], *, separators=(", ", ": ")) -> str:
    """SKILL の receipt flow と同じ形の preview コマンドを作る (JSON は single quote で囲む)。"""
    argv_json = json.dumps(argv, ensure_ascii=False, separators=separators)
    return (
        'python3 "/opt/guard/scripts/build-external-mutation-guard.py" preview --project-root "$PWD" '
        '--entrypoint-ref "plugin:skill-intake/skills/run-notion-intake-publish/SKILL.md" '
        f"--target-scope \"notion page\" --command-json '{argv_json}'"
    )


def pipeline_argv(intake: str, *extra: str) -> list[str]:
    return ["python3", PIPELINE, "--intake", intake, "--manifest", f"output/{HINT}/notion-manifest.json", *extra]


def test_json_argv_with_absolute_path_is_validated(project):
    intake = project / "output" / HINT / "intake.json"
    result = run_hook(guard_preview(pipeline_argv(str(intake))), cwd=project)
    assert result.returncode == 0, result.stderr
    assert f"PASS: {intake}" in result.stderr


def test_json_argv_with_relative_path_resolves_from_cwd(project):
    result = run_hook(guard_preview(pipeline_argv(f"output/{HINT}/intake.json", "--revise")), cwd=project)
    assert result.returncode == 0, result.stderr
    # 旧 regex は JSON 中の相対パスから `/<hint>/intake.json` を取り出して「不在」と誤判定していた。
    assert f"PASS: {project.resolve() / 'output' / HINT / 'intake.json'}" in result.stderr


def test_compact_json_separator_does_not_cross_elements(project):
    command = guard_preview(pipeline_argv(f"output/{HINT}/intake.json"), separators=(",", ":"))
    assert '"--intake","output/' in command
    result = run_hook(command, cwd=project)
    assert result.returncode == 0, result.stderr
    assert "PASS:" in result.stderr


def test_json_argv_with_equals_form_and_command_json_equals(project):
    argv = ["python3", PIPELINE, f"--intake=output/{HINT}/intake.json"]
    command = f"python3 /opt/guard/guard.py execute --command-json='{json.dumps(argv)}'"
    result = run_hook(command, cwd=project)
    assert result.returncode == 0, result.stderr
    assert "PASS:" in result.stderr


def test_json_argv_blocks_schema_violation(project):
    (project / "output" / HINT / "intake.json").write_text("{}", encoding="utf-8")
    result = run_hook(guard_preview(pipeline_argv(f"output/{HINT}/intake.json")), cwd=project)
    assert result.returncode == 2
    assert "validation failed" in result.stderr


def test_json_argv_blocks_missing_intake(project):
    result = run_hook(guard_preview(pipeline_argv("output/other-hint/intake.json")), cwd=project)
    assert result.returncode == 2
    assert f"not found at {project.resolve() / 'output' / 'other-hint' / 'intake.json'}" in result.stderr


@pytest.mark.parametrize(
    "argv",
    [
        ["python3", PIPELINE, "--manifest", "output/x/notion-manifest.json", "--intake"],
        ["python3", PIPELINE, "--intake", "$PROJECT_ROOT/output/x/intake.json"],
        ["python3", PIPELINE, "--intake", "`pwd`/output/x/intake.json"],
        ["python3", PIPELINE, "--intake="],
    ],
    ids=["no-value", "shell-var", "backtick", "empty-equals"],
)
def test_json_argv_without_literal_path_blocks(project, argv):
    result = run_hook(guard_preview(argv), cwd=project)
    assert result.returncode == 2
    assert "BLOCK" in result.stderr


def test_json_argv_with_revision_context_passes_through(project):
    argv = ["python3", PIPELINE, "--intake", f"output/{HINT}/context-revision-3.json", "--intake-sha256", "0" * 64,
            "--manifest", f"output/{HINT}/notion-manifest.json", "--revise", "--page-id", "abc"]
    result = run_hook(guard_preview(argv, separators=(",", ":")), cwd=project)
    assert result.returncode == 0, result.stderr
    assert "NOTE:" in result.stderr


@pytest.mark.parametrize(
    "intake, extra",
    [
        (f"output/{HINT}/context.json", ["--intake-sha256", "0" * 64]),  # 改訂候補でないファイル名
        (f"output/{HINT}/context-revision-3.json", []),  # 承認した SHA-256 が無い
        (f"output/{HINT}/context-revision-3.json", ["--intake-sha256", "abc"]),  # 64 桁の 16 進でない
        (f"output/{HINT}/intake-revision-2.json", []),  # 公開写しの改訂候補でも承認した SHA-256 が無い
    ],
)
def test_json_argv_with_other_non_intake_input_blocks(project, intake, extra):
    argv = ["python3", PIPELINE, "--intake", intake, *extra, "--manifest", f"output/{HINT}/notion-manifest.json"]
    result = run_hook(guard_preview(argv), cwd=project)
    assert result.returncode == 2, result.stderr
    assert "BLOCK" in result.stderr


def test_publication_copy_from_phase_artifacts_passes(phase_project):
    """phase 成果物の経路の intake.json (公開写し) は v2 の schema ではなく公開写しの契約で検証して通す。"""
    intake = phase_project / "output" / HINT / "intake.json"
    result = run_hook(guard_preview(pipeline_argv(f"output/{HINT}/intake.json")), cwd=phase_project)
    assert result.returncode == 0, result.stderr
    assert f"PASS: {intake.resolve()} は公開写しとして" in result.stderr


def test_publication_copy_without_notion_target_blocks(phase_project):
    intake = phase_project / "output" / HINT / "intake.json"
    data = json.loads(intake.read_text(encoding="utf-8"))
    del data["notion_target"]
    intake.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = run_hook(guard_preview(pipeline_argv(f"output/{HINT}/intake.json")), cwd=phase_project)
    assert result.returncode == 2
    assert "notion_target" in result.stderr
    assert "BLOCK: intake contract validation failed" in result.stderr


@pytest.mark.parametrize("break_copy, expected_rc", [(False, 0), (True, 2)], ids=["valid", "invalid"])
def test_approved_publication_revision_candidate_is_validated(phase_project, break_copy, expected_rc):
    """改訂の公開写し intake-revision-<rev>.json は、承認した SHA-256 があれば intake.json と同じく検証する。"""
    out = phase_project / "output" / HINT
    candidate = json.loads((out / "intake.json").read_text(encoding="utf-8"))
    if break_copy:
        candidate["validation"]["render"] = "PENDING"
    (out / "intake-revision-2.json").write_text(json.dumps(candidate, ensure_ascii=False), encoding="utf-8")
    # SKILL.md「正規の外部変更 argv」を publication-copy-revision.md の通りに読み替えた形 (--intake-markdown を伴う)。
    argv = ["python3", PIPELINE, "--intake", f"output/{HINT}/intake-revision-2.json", "--intake-sha256", "0" * 64,
            "--intake-markdown", f"output/{HINT}/intake-revision-2.md",
            "--manifest", f"output/{HINT}/notion-manifest.json", "--revise", "--page-id", "abc"]
    result = run_hook(guard_preview(argv), cwd=phase_project)
    assert result.returncode == expected_rc, result.stderr
    assert ("PASS:" in result.stderr) is (expected_rc == 0)


def test_json_argv_without_intake_falls_back_to_regex(project):
    argv = ["python3", f"{PLUGIN_ROOT}/scripts/render_notion_page.py", "--ctx", f"output/{HINT}/context.json"]
    result = run_hook(guard_preview(argv), cwd=project)
    assert result.returncode == 0, result.stderr


def test_space_form_keeps_fail_closed_when_path_not_extractable(project):
    command = f"python3 {PIPELINE} --intake output/{HINT}/context-revision-3.json"
    result = run_hook(command, cwd=project)
    assert result.returncode == 2
    assert "not extractable" in result.stderr


def test_space_form_with_relative_path_still_validates(project):
    command = f"python3 {PIPELINE} --intake output/{HINT}/intake.json --manifest output/{HINT}/notion-manifest.json"
    result = run_hook(command, cwd=project)
    assert result.returncode == 0, result.stderr
    assert "PASS:" in result.stderr


def test_unrelated_command_is_ignored(project):
    result = run_hook('python3 -c \'print(["--intake", "x"])\'', cwd=project)
    assert result.returncode == 0
    assert result.stderr == ""
