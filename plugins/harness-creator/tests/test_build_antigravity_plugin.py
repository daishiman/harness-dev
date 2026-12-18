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


def draft_plugin(root, *, name="ref-example", body="入力から決定事項を抽出してください。",
                 description="決定事項の記録を読み解くときに使う。"):
    """スキル 1 件を同名のプラグインに入れた初稿を、creator の手順どおりに作る。"""
    plugin = root / "plugins" / "ref-example"
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / ".claude-plugin/plugin.json").write_text(json.dumps({
        "name": "ref-example", "version": "0.1.0", "description": "決定事項の記録を読み解く参照スキル。",
    }, ensure_ascii=False), encoding="utf-8")
    skill_dir = plugin / "skills" / "ref-example"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n"
        "version: 0.1.0\nkind: ref\nowner: test\n---\n\n"
        f"{body}\n",
        encoding="utf-8",
    )
    return plugin


def sync(script, workspace, plugin, *flags):
    return build(script, "--repo-root", workspace, "--plugin", plugin, *flags, cwd=workspace)


def test_creator_bundle_packages_a_one_skill_plugin_for_four_products(tmp_path):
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
    assert (package / "skills/run-build-skill/SKILL.md").is_file()
    assert not (package / "skills/capability-build/SKILL.md").exists()
    assert not (package / ".claude-plugin").exists()
    assert not (package / ".codex-plugin").exists()

    installed = tmp_path / "installed-harness-creator"
    package.rename(installed)
    plugin = draft_plugin(workspace)
    skill_file = plugin / "skills/ref-example/SKILL.md"
    (skill_file.parent / "references").mkdir()
    (skill_file.parent / "references/examples.md").write_text("参照例", encoding="utf-8")
    validator = installed / "skills/run-build-skill/scripts/validate-build-trace.py"
    checked = build(validator, "--manifest", skill_file, cwd=workspace)
    assert checked.returncode == 0, checked.stderr
    assert json.loads(checked.stdout)["valid"] is True

    synchronizer = installed / "scripts/sync-plugin-platforms.py"
    for flags in (("--apply",), ("--check",)):
        result = sync(synchronizer, workspace, plugin, *flags)
        assert result.returncode == 0, result.stderr
    assert (plugin / ".codex-plugin/plugin.json").is_file()
    for flags in (("--antigravity", "--apply"), ("--antigravity", "--check")):
        result = sync(synchronizer, workspace, plugin, *flags)
        assert result.returncode == 0, result.stderr
    output = Path(json.loads(result.stdout)["antigravity"]["path"])
    assert output.is_relative_to(workspace / ".build/antigravity/ref-example")
    assert json.loads((output / MANIFEST).read_text(encoding="utf-8"))["name"] == "ref-example"
    assert (output / "skills/ref-example/SKILL.md").read_bytes() == skill_file.read_bytes()
    assert (output / "skills/ref-example/references/examples.md").read_text(encoding="utf-8") == "参照例"
    assert not list(installed.rglob("__pycache__"))

    downstream = tmp_path / "consumer"
    shutil.copytree(output, downstream / "plugin")
    assert (downstream / "plugin/skills/ref-example/SKILL.md").is_file()
    repeat = sync(synchronizer, workspace, plugin, "--antigravity", "--apply")
    assert repeat.returncode == 0, repeat.stderr
    assert json.loads(repeat.stdout)["antigravity"]["path"] == str(output)
    assert (output / "skills/ref-example/SKILL.md").read_bytes() == skill_file.read_bytes()


def test_full_creator_projects_commands_agents_and_keeps_shared_contracts(tmp_path):
    package = tmp_path / "full-package"
    result = build(PLUGIN / SCRIPT, "--plugin", PLUGIN, "--out", package, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    original = {path.parent.name for path in PLUGIN.glob("skills/*/SKILL.md")}
    commands = {path.stem for path in PLUGIN.glob("commands/*.md") if path.name.lower() != "readme.md"}
    assert {path.parent.name for path in package.glob("skills/*/SKILL.md")} == original | (commands - {"capability-build"})
    assert set(path.name for path in package.glob("agents/*.md")) == {
        path.name for path in PLUGIN.glob("agents/*.md")
    }
    overrides = json.loads((PLUGIN / ".antigravity-plugin/source-contracts.json").read_text())
    for skill in overrides["skills"]:
        assert (package / "skills" / skill / "shared-skill-contract.md").read_bytes() == (
            PLUGIN / "skills" / skill / "SKILL.md"
        ).read_bytes()
    observer = (package / "agents/elegant-initial-draft-evaluator.md").read_text()
    assert "tools: [\"read_file\"]" in observer
    assert "inheritMcp: false" in observer
    assert "## 完了条件" in observer
    assert (package / "hooks.json").is_file()
    assert (package / "references/source-commands/capability-build.md").read_bytes() == (
        PLUGIN / "commands/capability-build.md"
    ).read_bytes()
    assert (package / "vendor/skill-governance-adapters/scripts/build-external-intelligence.py").is_file()
    assert not any(path.is_symlink() for path in package.rglob("*"))

    workspace = tmp_path / "workspace"
    plugin = draft_plugin(workspace)
    result = sync(package / "scripts/sync-plugin-platforms.py", workspace, plugin, "--antigravity", "--apply")
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("invalid", [
    "different-name", "large-body", "long-description", "symlink", "nested-output",
])
def test_failure_does_not_publish_a_partial_package(tmp_path, invalid):
    source = draft_plugin(
        tmp_path,
        name="ref-other" if invalid == "different-name" else "ref-example",
        # 見出しが無いと節で分けられないので、上限を超えた本文は配布を止める。
        body="あ" * 8001 if invalid == "large-body" else "参照の指示。",
        description="あ" * 1025 if invalid == "long-description" else "決定事項の記録を読み解くときに使う。",
    )
    if invalid == "symlink":
        outside = tmp_path / "outside.md"
        outside.write_text("同梱対象外", encoding="utf-8")
        (source / "skills/ref-example/outside.md").symlink_to(outside)
    output = (source if invalid == "nested-output" else tmp_path) / "package"
    result = build(PLUGIN / SCRIPT, "--plugin", source, "--out", output, cwd=tmp_path)
    assert result.returncode != 0
    if invalid == "long-description":
        assert "1024 文字以内" in result.stderr
    assert not output.exists()
    assert not list(tmp_path.glob(".antigravity-*"))


def test_oversized_skill_moves_trailing_sections_beside_the_skill(tmp_path):
    sections = "".join(f"## 節{index}\n\n" + "あ" * 2000 + "\n\n" for index in range(6))
    fence = "```\n## コードの中の見出し\n```\n\n"
    source = draft_plugin(tmp_path, body="冒頭。\n\n" + fence + sections)
    package = tmp_path / "package"
    result = build(PLUGIN / SCRIPT, "--plugin", source, "--out", package, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    skill = (package / "skills/ref-example/SKILL.md").read_text(encoding="utf-8")
    continued = (package / "skills/ref-example/SKILL-continued.md").read_text(encoding="utf-8")
    assert len(skill.split("---\n", 2)[2].encode("utf-8")) <= 24_000
    assert "[SKILL-continued.md](SKILL-continued.md)" in skill and "- 節5" in skill
    assert "## コードの中の見出し" in skill
    moved = [title for title in (f"節{index}" for index in range(6)) if f"## {title}\n" in continued]
    assert moved and all(f"## {title}\n" not in skill for title in moved)
    assert "あ" * 2000 in continued
    original = (source / "skills/ref-example/SKILL.md").read_text(encoding="utf-8")
    assert "SKILL-continued" not in original


def test_agents_commands_and_hooks_are_projected_from_claude_definitions(tmp_path):
    source = draft_plugin(tmp_path)
    (source / "agents").mkdir()
    (source / "agents/checker.md").write_text(
        "---\nname: checker\ndescription: 読んで確かめたいときに使う。\ntools: Read, Grep\n---\n\n確かめる。\n",
        encoding="utf-8")
    (source / "commands").mkdir()
    (source / "commands/run-check.md").write_text(
        "---\ndescription: 確かめる入口\nargument-hint: <path>\n---\n\n$ARGUMENTS を確かめる。\n", encoding="utf-8")
    (source / "hooks").mkdir()
    (source / "hooks/hooks.json").write_text(json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "python3 ${CLAUDE_PLUGIN_ROOT}/hooks/guard.py"}]},
    ]}}), encoding="utf-8")
    (source / "hooks/guard.py").write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
    package = tmp_path / "package"
    missing = build(PLUGIN / SCRIPT, "--plugin", source, "--out", package, cwd=tmp_path)
    assert missing.returncode != 0 and "hooks.json" in missing.stderr
    (source / ".antigravity-plugin").mkdir()
    (source / ".antigravity-plugin/hooks.json").write_text(json.dumps({"guard": {"PreToolUse": [
        {"matcher": "run_command", "hooks": [
            {"command": "python3 -B ./scripts/antigravity-hook-bridge.py PreToolUse hooks/guard.py"}]},
    ]}}), encoding="utf-8")
    result = build(PLUGIN / SCRIPT, "--plugin", source, "--out", package, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    agent = (package / "agents/checker.md").read_text(encoding="utf-8")
    assert 'tools: ["read_file"]' in agent and "commandExecutionPolicy: off" in agent
    assert "確かめる。" in agent
    command = (package / "skills/run-check/SKILL.md").read_text(encoding="utf-8")
    assert "references/source-commands/run-check.md" in command and "<path>" in command
    assert (package / "scripts/antigravity-hook-bridge.py").read_bytes() == (
        PLUGIN / "scripts/antigravity-hook-bridge.py").read_bytes()
    assert (package / "hooks/guard.py").is_file() and not (package / "hooks/hooks.json").exists()


def test_packaged_dev_graph_hooks_can_import_their_libraries_in_isolation(tmp_path):
    source = PLUGIN.parent / "dev-graph"
    package = tmp_path / "package"
    result = build(PLUGIN / SCRIPT, "--plugin", source, "--out", package, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    for script in ("guard-graph-schema.py", "audit-graph-authority-drift.py"):
        process = subprocess.run(
            [sys.executable, "-I", "-B", str(package / "hooks" / script), "--repo-root", str(tmp_path)],
            input="{}", cwd=tmp_path, capture_output=True, text=True, check=False,
        )
        assert process.returncode == 0, process.stderr


def test_git_ignored_files_are_not_distributed(tmp_path):
    source = draft_plugin(tmp_path)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("plugins/**/.claude/handoff/\nnode_modules/\n", encoding="utf-8")
    handoff = source / "skills/ref-example/.claude/handoff"
    handoff.mkdir(parents=True)
    (handoff / "note.md").write_text("手元の記録", encoding="utf-8")
    (source / "vendor/node_modules/.bin").mkdir(parents=True)
    (source / "vendor/kept.js").write_text("// 配る", encoding="utf-8")
    package = tmp_path / "package"
    result = build(PLUGIN / SCRIPT, "--plugin", source, "--out", package, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert (package / "vendor/kept.js").is_file()
    assert not (package / "vendor/node_modules").exists()
    assert not (package / "skills/ref-example/.claude").exists()
