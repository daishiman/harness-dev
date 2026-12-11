"""render-combinators.py が明示呼び出し専用 skill に Codex の openai.yaml を添えることの検査。"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins/harness-creator"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RENDER = _load(
    "render_combinators_codex_policy",
    PLUGIN / "skills/run-build-skill/scripts/render-combinators.py",
)
LINT = _load(
    "lint_skill_runtime_profiles_codex_policy",
    PLUGIN / "scripts/lint-skill-runtime-profiles.py",
)
TEMPLATE = (PLUGIN / "skills/run-build-skill/templates/agents-openai.yaml").read_text(encoding="utf-8")


def _render(output: Path | None, *, kind: str = "ref") -> int:
    argv = ["--kind", kind]
    if output is not None:
        argv += ["--output", str(output)]
    return RENDER.main(argv)


def _lint(skill_md: Path) -> list[str]:
    return LINT._implicit_policy_findings(skill_md, LINT._frontmatter(skill_md.read_text(encoding="utf-8")))


def test_ref_skill_gets_openai_yaml_that_passes_the_lint(tmp_path: Path) -> None:
    skill_md = tmp_path / "ref-demo/SKILL.md"
    assert _render(skill_md) == 0
    assert "disable-model-invocation: true" in skill_md.read_text(encoding="utf-8")
    assert (tmp_path / "ref-demo/agents/openai.yaml").read_text(encoding="utf-8") == TEMPLATE
    assert _lint(skill_md) == []


def test_template_alone_satisfies_the_lint(tmp_path: Path) -> None:
    """雛形そのものが lint の読み方で false と読めること (雛形と lint のずれ防止)。"""
    value, problem = LINT._policy_block_value(TEMPLATE, "policy", "allow_implicit_invocation")
    assert (value, problem) == ("false", None)


def test_run_skill_gets_no_openai_yaml(tmp_path: Path) -> None:
    skill_md = tmp_path / "run-demo/SKILL.md"
    assert _render(skill_md, kind="run") == 0
    assert not (tmp_path / "run-demo/agents").exists()
    assert _lint(skill_md) == []


@pytest.mark.parametrize("output_name", [None, "draft.md"])
def test_without_skill_md_output_only_a_note_is_printed(tmp_path: Path, capsys, output_name) -> None:
    output = tmp_path / output_name if output_name else None
    assert _render(output) == 0
    assert "agents/openai.yaml" in capsys.readouterr().err
    assert not (tmp_path / "agents").exists()


@pytest.mark.parametrize(
    ("existing", "expected"),
    [
        (
            'interface:\n  display_name: "Demo"\n',
            'interface:\n  display_name: "Demo"\npolicy:\n  allow_implicit_invocation: false\n',
        ),
        (
            'interface:\n  display_name: "Demo"',
            'interface:\n  display_name: "Demo"\npolicy:\n  allow_implicit_invocation: false\n',
        ),
        (
            "policy:\n    products:\n      - codex\ndependencies:\n  tools: []\n",
            "policy:\n    products:\n      - codex\n    allow_implicit_invocation: false\n"
            "dependencies:\n  tools: []\n",
        ),
        (
            "policy:\n  allow_implicit_invocation: true # 旧設定\n  products: [codex]\n",
            "policy:\n  allow_implicit_invocation: false # 旧設定\n  products: [codex]\n",
        ),
    ],
)
def test_existing_openai_yaml_keeps_other_keys(existing: str, expected: str) -> None:
    merged = RENDER.merge_codex_policy(existing, TEMPLATE)
    assert merged == expected
    assert LINT._policy_block_value(merged, "policy", "allow_implicit_invocation") == ("false", None)


def test_already_false_is_not_rewritten(tmp_path: Path) -> None:
    skill_md = tmp_path / "ref-demo/SKILL.md"
    policy = tmp_path / "ref-demo/agents/openai.yaml"
    policy.parent.mkdir(parents=True)
    original = "# 手書き\npolicy:\n  allow_implicit_invocation: false\n"
    policy.write_text(original, encoding="utf-8")
    assert _render(skill_md) == 0
    assert policy.read_text(encoding="utf-8") == original


@pytest.mark.parametrize(
    "existing",
    [
        "policy: { allow_implicit_invocation: true }\n",
        "policy:\n  allow_implicit_invocation: true\npolicy:\n  products: []\n",
        "policy:\n  allow_implicit_invocation: true\n  allow_implicit_invocation: true\n",
    ],
)
def test_unreadable_policy_stops_before_writing_skill_md(tmp_path: Path, capsys, existing: str) -> None:
    skill_md = tmp_path / "ref-demo/SKILL.md"
    policy = tmp_path / "ref-demo/agents/openai.yaml"
    policy.parent.mkdir(parents=True)
    policy.write_text(existing, encoding="utf-8")
    assert _render(skill_md) == 1
    assert "error:" in capsys.readouterr().err
    assert not skill_md.exists()
    assert policy.read_text(encoding="utf-8") == existing


def test_symlinked_agents_dir_is_refused(tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    skill_dir = tmp_path / "ref-demo"
    skill_dir.mkdir()
    (skill_dir / "agents").symlink_to(elsewhere, target_is_directory=True)
    assert _render(skill_dir / "SKILL.md") == 1
    assert not (elsewhere / "openai.yaml").exists()
