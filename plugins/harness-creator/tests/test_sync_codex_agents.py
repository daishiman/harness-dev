from __future__ import annotations

import importlib.util
import json
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "plugins/harness-creator/scripts/sync-codex-agents.py"
SPEC = importlib.util.spec_from_file_location("sync_codex_agents", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)

MARK = "# HARNESS_CODEX_AGENT=demo"


def _agent(
    repo: Path,
    name: str = "demo-reader",
    *,
    description: str = "demo を読むときに使う。",
    tools: str = "Read, Glob, Grep",
    model: str = "inherit",
    body: str = "## Layer 1\n\n本文。\n",
    extra: str = "",
) -> Path:
    path = repo / "plugins/demo/agents" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        f"name: {name}",
        f"description: {description}",
        *( [f"tools: {tools}"] if tools is not None else [] ),
        *( [f"model: {model}"] if model is not None else [] ),
        "context_isolation: fork",
    ]
    if extra:
        lines.append(extra)
    path.write_text("\n".join(lines) + "\n---\n" + body, encoding="utf-8")
    return path


def _run(repo: Path, *args: str, capsys) -> tuple[int, dict]:
    code = MODULE.main(["--repo-root", str(repo), "--plugin", "demo", "--json", *args])
    return code, json.loads(capsys.readouterr().out)


def _target(repo: Path, name: str = "demo-reader") -> Path:
    return repo / ".codex/agents" / f"{name}.toml"


def test_check_apply_then_noop(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)

    code, report = _run(tmp_path, "--check", capsys=capsys)
    assert (code, report["status"]) == (1, "drift")
    assert report["agents"][0]["state"] == "missing"
    assert not _target(tmp_path).exists()

    code, report = _run(tmp_path, "--apply", capsys=capsys)
    assert (code, report["status"], report["changed"]) == (0, "synced", 1)
    text = _target(tmp_path).read_text(encoding="utf-8")
    assert text.splitlines()[0] == MARK
    data = tomllib.loads(text)
    assert set(data) == {"name", "description", "developer_instructions"}
    assert data["name"] == "demo_reader"
    assert data["description"] == "demo を読むときに使う。"
    assert data["developer_instructions"].endswith("## Layer 1\n\n本文。\n")
    assert "plugins/demo/agents/demo-reader.md" in data["developer_instructions"]

    code, report = _run(tmp_path, "--check", capsys=capsys)
    assert (code, report["status"], report["agents"][0]["state"]) == (0, "noop", "installed")


def test_output_is_deterministic(tmp_path: Path) -> None:
    _agent(tmp_path)
    first = MODULE.build_plan(tmp_path, "demo", tmp_path / ".codex/agents")["rows"][0]["_text"]
    second = MODULE.build_plan(tmp_path, "demo", tmp_path / ".codex/agents")["rows"][0]["_text"]
    assert first == second


def test_escapes_round_trip(tmp_path: Path, capsys) -> None:
    body = 'a "quote" and \\backslash and """triple""" and\ttab\r\nnext line\n'
    _agent(tmp_path, description="'引用 \"x\" と \\ を含む'", body=body)
    code, _ = _run(tmp_path, "--apply", capsys=capsys)
    assert code == 0
    data = tomllib.loads(_target(tmp_path).read_text(encoding="utf-8"))
    assert data["description"] == '引用 "x" と \\ を含む'
    assert data["developer_instructions"].endswith(body.replace("\r\n", "\n"))


def test_read_only_tools_become_instruction(tmp_path: Path) -> None:
    _agent(tmp_path)
    text = MODULE.build_plan(tmp_path, "demo", tmp_path / ".codex/agents")["rows"][0]["_text"]
    assert "読むだけの役" in text
    assert "shell は" not in text


def test_bash_patterns_become_instruction(tmp_path: Path) -> None:
    _agent(tmp_path, tools="Read, Write, Bash(python3 *), Bash(git diff *)")
    text = MODULE.build_plan(tmp_path, "demo", tmp_path / ".codex/agents")["rows"][0]["_text"]
    assert "shell は python3 * / git diff * の形のコマンドだけ" in text
    assert "読むだけの役" not in text


def test_unrestricted_bash_has_no_shell_limit(tmp_path: Path) -> None:
    _agent(tmp_path, tools="Read, Bash")
    text = MODULE.build_plan(tmp_path, "demo", tmp_path / ".codex/agents")["rows"][0]["_text"]
    assert "shell は" not in text
    assert "読むだけの役" not in text


@pytest.mark.parametrize(
    "tools_line",
    ["tools: [Read, Glob]", "tools:\n  - Read\n  - Glob"],
)
def test_tools_list_forms(tmp_path: Path, tools_line: str) -> None:
    _agent(tmp_path, tools=None, extra=tools_line)
    agent = MODULE.load_agents(tmp_path, "demo")[0]
    assert agent.tools == ("Read", "Glob")


def test_non_inherit_model_is_warned_and_not_written(tmp_path: Path, capsys) -> None:
    _agent(tmp_path, model="opus")
    code, report = _run(tmp_path, "--apply", capsys=capsys)
    assert code == 0
    assert any("model 'opus'" in line for line in report["warnings"])
    assert "model" not in tomllib.loads(_target(tmp_path).read_text(encoding="utf-8"))


def test_foreign_file_is_conflict_and_apply_writes_nothing(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)
    _agent(tmp_path, "demo-writer", tools="Read, Write")
    foreign = _target(tmp_path)
    foreign.parent.mkdir(parents=True)
    foreign.write_text('name = "hand"\ndescription = "x"\ndeveloper_instructions = "y"\n', encoding="utf-8")

    code, report = _run(tmp_path, "--apply", capsys=capsys)
    assert (code, report["status"]) == (2, "conflict")
    assert "印の無いファイル" in report["conflicts"][0]
    assert foreign.read_text(encoding="utf-8").startswith('name = "hand"')
    assert not _target(tmp_path, "demo-writer").exists()


def test_other_plugin_marker_is_conflict(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)
    other = _target(tmp_path)
    other.parent.mkdir(parents=True)
    other.write_text("# HARNESS_CODEX_AGENT=other\nname = \"x\"\n", encoding="utf-8")
    code, report = _run(tmp_path, "--check", capsys=capsys)
    assert code == 2
    assert "plugin other" in report["conflicts"][0]


def test_same_name_in_other_file_is_conflict(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)
    other = tmp_path / ".codex/agents/hand-written.toml"
    other.parent.mkdir(parents=True)
    other.write_text('name = "demo_reader"\ndescription = "x"\ndeveloper_instructions = "y"\n', encoding="utf-8")
    code, report = _run(tmp_path, "--check", capsys=capsys)
    assert code == 2
    assert "demo_reader" in report["conflicts"][0]


def test_unrelated_foreign_file_is_left_alone(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)
    other = tmp_path / ".codex/agents/app-orchestrator.toml"
    other.parent.mkdir(parents=True)
    original = 'name = "app_orchestrator"\ndescription = "x"\ndeveloper_instructions = "y"\n'
    other.write_text(original, encoding="utf-8")
    code, report = _run(tmp_path, "--apply", capsys=capsys)
    assert (code, report["stale"], report["conflicts"]) == (0, [], [])
    assert other.read_text(encoding="utf-8") == original


def test_symlink_target_is_conflict(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)
    real = tmp_path / "elsewhere.toml"
    real.write_text(MARK + "\n", encoding="utf-8")
    link = _target(tmp_path)
    link.parent.mkdir(parents=True)
    link.symlink_to(real)
    code, report = _run(tmp_path, "--apply", capsys=capsys)
    assert code == 2
    assert "通常のファイルではありません" in report["conflicts"][0]
    assert real.read_text(encoding="utf-8") == MARK + "\n"


def test_outdated_and_stale_are_drift_then_fixed(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)
    _run(tmp_path, "--apply", capsys=capsys)
    _agent(tmp_path, description="変わった説明。")
    stale = tmp_path / ".codex/agents/removed-agent.toml"
    stale.write_text(MARK + '\nname = "removed_agent"\n', encoding="utf-8")

    code, report = _run(tmp_path, "--check", capsys=capsys)
    assert code == 1
    assert report["agents"][0]["state"] == "outdated"
    assert report["stale"] == [".codex/agents/removed-agent.toml"]

    code, report = _run(tmp_path, "--apply", capsys=capsys)
    assert (code, report["changed"]) == (0, 2)
    assert not stale.exists()
    assert tomllib.loads(_target(tmp_path).read_text(encoding="utf-8"))["description"] == "変わった説明。"


def test_dry_run_shows_diff_without_writing(tmp_path: Path, capsys) -> None:
    _agent(tmp_path)
    code, report = _run(tmp_path, "--dry-run", capsys=capsys)
    assert (code, report["status"]) == (1, "drift")
    assert "+++ .codex/agents/demo-reader.toml" in report["diff"]
    assert not (tmp_path / ".codex").exists()


def test_apply_rolls_back_on_failure(tmp_path: Path, capsys, monkeypatch) -> None:
    _agent(tmp_path)
    _agent(tmp_path, "demo-second")
    _run(tmp_path, "--apply", capsys=capsys)
    first_before = _target(tmp_path).read_text(encoding="utf-8")
    _agent(tmp_path, description="新しい説明。")
    _agent(tmp_path, "demo-second", description="新しい説明。")

    real_write = MODULE._atomic_write
    calls = {"n": 0}

    def flaky(path: Path, text: str) -> None:
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("disk full")
        real_write(path, text)

    monkeypatch.setattr(MODULE, "_atomic_write", flaky)
    code, report = _run(tmp_path, "--apply", capsys=capsys)
    assert (code, report["status"]) == (3, "invalid")
    assert "戻しました" in report["error"]
    assert _target(tmp_path).read_text(encoding="utf-8") == first_before
    assert sorted(p.name for p in (tmp_path / ".codex/agents").iterdir()) == [
        "demo-reader.toml",
        "demo-second.toml",
    ]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"description": ""}, "description が空"),
        ({"name": "Demo"}, "name は英小文字"),
        ({"name": "worker"}, "組み込み agent"),
        ({"description": "| 複数行"}, "block scalar"),
    ],
)
def test_invalid_definitions_exit_3(tmp_path: Path, capsys, kwargs: dict, message: str) -> None:
    _agent(tmp_path, **kwargs)
    code, report = _run(tmp_path, "--check", capsys=capsys)
    assert (code, report["status"]) == (3, "invalid")
    assert message in report["error"]


def test_missing_frontmatter_exit_3(tmp_path: Path, capsys) -> None:
    path = tmp_path / "plugins/demo/agents/x.md"
    path.parent.mkdir(parents=True)
    path.write_text("本文だけ\n", encoding="utf-8")
    code, report = _run(tmp_path, "--check", capsys=capsys)
    assert code == 3
    assert "frontmatter がありません" in report["error"]


def test_bad_plugin_name_is_usage_error(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        MODULE.main(["--repo-root", str(tmp_path), "--plugin", "../x"])
    assert exc.value.code == 2


def test_real_harness_creator_agents_render_without_conflict() -> None:
    """repo の正本 7 体が読めて、TOML として読み戻せることだけを確かめる (書かない)。"""
    plan = MODULE.build_plan(ROOT, "harness-creator", ROOT / ".codex/agents")
    sources = sorted((ROOT / "plugins/harness-creator/agents").glob("*.md"))
    assert len(plan["rows"]) == len(sources)
    assert plan["conflicts"] == []
    for row in plan["rows"]:
        data = tomllib.loads(row["_text"])
        assert data["name"] == row["name"]
        assert "model" not in data and "sandbox_mode" not in data


def test_all_covers_every_plugin_with_agents(tmp_path: Path, capsys) -> None:
    """--all は agents/*.md を持つ plugin だけを順に見て、1 つでも欠ければ drift にする。"""
    _agent(tmp_path)
    other = tmp_path / "plugins/other/agents/other-reader.md"
    other.parent.mkdir(parents=True)
    other.write_text("---\nname: other-reader\ndescription: other を読むときに使う。\ntools: Read\n---\n本文。\n", encoding="utf-8")
    (tmp_path / "plugins/no-agents/skills").mkdir(parents=True)

    code = MODULE.main(["--repo-root", str(tmp_path), "--all", "--json", "--check"])
    report = json.loads(capsys.readouterr().out)
    assert (code, report["status"]) == (1, "drift")
    assert [row["plugin"] for row in report["plugins"]] == ["demo", "other"]

    assert MODULE.main(["--repo-root", str(tmp_path), "--all", "--apply"]) == 0
    capsys.readouterr()
    code = MODULE.main(["--repo-root", str(tmp_path), "--all", "--json", "--check"])
    report = json.loads(capsys.readouterr().out)
    assert (code, report["status"]) == (0, "noop")
    assert _target(tmp_path).is_file() and _target(tmp_path, "other-reader").is_file()


def test_all_and_plugin_are_exclusive(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        MODULE.main(["--repo-root", str(tmp_path), "--all", "--plugin", "demo"])
    assert exc.value.code == 2
