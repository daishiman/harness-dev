import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPT = Path("scripts/build-antigravity-plugin.py")
MANIFEST = Path(".antigravity-plugin/plugin.json")


def build(script, *args, cwd):
    return subprocess.run(
        [sys.executable, "-S", str(script), *map(str, args)],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def draft(root, *, name="ref-example", body="入力から決定事項を抽出してください。",
          description="決定事項の記録を読み解くときに使う。"):
    skill_dir = root / "ref-example"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n"
        "version: 0.1.0\nkind: ref\nowner: test\n---\n\n"
        f"{body}\n",
        encoding="utf-8",
    )
    return skill_dir


def test_creator_bundle_packages_a_draft_from_another_workspace(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    package = tmp_path / "creator-package"
    result = build(PLUGIN / SCRIPT, "--creator", "--out", package, cwd=workspace)
    assert result.returncode == 0, result.stderr
    manifest = json.loads((package / MANIFEST).read_text(encoding="utf-8"))
    source = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert (manifest["name"], manifest["version"]) == (source["name"], source["version"])
    assert manifest["$schema"] == "https://antigravity.google/schemas/v1/plugin.json"
    assert manifest["repository"] == source["repository"]
    assert list(package.glob("skills/*/SKILL.md")) == [package / "skills/capability-build/SKILL.md"]
    assert not (package / ".claude-plugin").exists()
    assert not (package / ".codex-plugin").exists()

    installed = tmp_path / "installed-harness-creator"
    package.rename(installed)
    source_draft = draft(workspace)
    references = source_draft / "references"
    references.mkdir()
    (references / "examples.md").write_text("参照例", encoding="utf-8")
    output = workspace / "distribution"
    result = build(installed / SCRIPT, "--skill", source_draft, "--out", output, cwd=workspace)
    assert result.returncode == 0, result.stderr
    receipt = json.loads(result.stdout)["capability_validation"]
    skill_file = output / receipt["skill"]
    assert receipt["valid"] is True
    assert receipt["sha256"] == hashlib.sha256(skill_file.read_bytes()).hexdigest()
    assert skill_file.read_bytes() == (source_draft / "SKILL.md").read_bytes()
    assert (skill_file.parent / "references/examples.md").read_text(encoding="utf-8") == "参照例"
    assert not list(installed.rglob("__pycache__"))

    downstream = tmp_path / "consumer"
    shutil.copytree(output, downstream / "plugin")
    assert (downstream / "plugin" / receipt["skill"]).is_file()
    repeat = build(installed / SCRIPT, "--skill", source_draft, "--out", output, cwd=workspace)
    assert repeat.returncode != 0
    assert skill_file.read_bytes() == (source_draft / "SKILL.md").read_bytes()


def test_full_creator_projects_commands_agents_and_keeps_shared_contracts(tmp_path):
    package = tmp_path / "full-package"
    result = build(PLUGIN / SCRIPT, "--plugin", PLUGIN, "--out", package, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    original = {path.parent.name for path in PLUGIN.glob("skills/*/SKILL.md")}
    commands = {path.stem for path in PLUGIN.glob("commands/*.md") if path.name.lower() != "readme.md"}
    assert {path.parent.name for path in package.glob("skills/*/SKILL.md")} == original | commands
    assert set(path.name for path in package.glob("agents/*.md")) == {
        path.name for path in PLUGIN.glob("agents/*.md")
    }
    overrides = json.loads((PLUGIN / ".antigravity-plugin/source-contracts.json").read_text())
    for skill in overrides["skills"]:
        assert (package / "skills" / skill / "shared-skill-contract.md").read_bytes() == (
            PLUGIN / "skills" / skill / "SKILL.md"
        ).read_bytes()
    observer = (package / "agents/elegant-reset-observer.md").read_text()
    assert "tools: [\"read_file\"]" in observer
    assert "inheritMcp: false" in observer
    assert "## Layer 1" in observer
    assert (package / "hooks.json").is_file()
    assert (package / "references/source-commands/capability-build.md").read_bytes() == (
        PLUGIN / "commands/capability-build.md"
    ).read_bytes()
    assert (package / "vendor/skill-governance-adapters/scripts/build-external-intelligence.py").is_file()
    assert not any(path.is_symlink() for path in package.rglob("*"))

    result = build(package / SCRIPT, "--skill", draft(tmp_path), "--out", tmp_path / "downstream", cwd=tmp_path)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("invalid", [
    "different-name", "large-body", "long-description", "symlink", "nested-output",
])
def test_failure_does_not_publish_a_partial_package(tmp_path, invalid):
    source = draft(
        tmp_path,
        name="ref-other" if invalid == "different-name" else "ref-example",
        body="あ" * 8001 if invalid == "large-body" else "参照の指示。",
        description="あ" * 1025 if invalid == "long-description" else "決定事項の記録を読み解くときに使う。",
    )
    if invalid == "symlink":
        outside = tmp_path / "outside.md"
        outside.write_text("同梱対象外", encoding="utf-8")
        (source / "outside.md").symlink_to(outside)
    output = (source if invalid == "nested-output" else tmp_path) / "package"
    result = build(PLUGIN / SCRIPT, "--skill", source, "--out", output, cwd=tmp_path)
    assert result.returncode != 0
    if invalid == "long-description":
        assert "1024 文字以内" in result.stderr
    assert not output.exists()
    assert not list(tmp_path.glob(".antigravity-*"))
