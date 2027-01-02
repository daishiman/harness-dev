"""共通仕様の生成で、明示起動の設定が製品間で一致することを確かめる。"""
from __future__ import annotations

import importlib.util
import json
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
    "spec_renderer_codex_policy",
    PLUGIN / "skills/run-build-skill/scripts/render-frontmatter.py",
)
LINT = _load(
    "lint_skill_runtime_profiles_codex_policy",
    PLUGIN / "scripts/lint-skill-runtime-profiles.py",
)
TEMPLATE = (PLUGIN / "skills/run-build-skill/templates/agents-openai.yaml").read_text(encoding="utf-8")


def _render(tmp_path, *, name="ref-demo", explicit=None):
    spec = {
        "name": name, "kind": "skill", "description": "台帳を確かめるときに使う。",
        "goal": "台帳の状態が分かる。", "why": "引継ぎで確認できるようにする。",
        "completion": ["現在の状態を示す。"], "effort": "inherit",
        "resources": {
            "planning_limits": {"time_seconds": None, "token_limit": None},
            "hard_limits": {"time_seconds": None, "token_limit": None},
            "pace": "quick", "avoid_stopping": "状態が分からないまま終了する",
        },
        "verification": {"max_retries": 0},
    }
    if explicit is not None:
        spec["disable_model_invocation"] = explicit
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    RENDER.render_capability(spec_path, tmp_path, "fixture")
    return tmp_path / "skills" / name / "SKILL.md"


def _lint(skill_md):
    return LINT._implicit_policy_findings(skill_md, LINT._frontmatter(skill_md.read_text(encoding="utf-8")))


@pytest.mark.parametrize("name,explicit", [("ref-demo", None), ("run-demo", True)])
def test_explicit_invocation_agrees_in_both_products(tmp_path, name, explicit):
    skill = _render(tmp_path, name=name, explicit=explicit)
    assert "disable-model-invocation: true" in skill.read_text(encoding="utf-8")
    assert (skill.parent / "agents/openai.yaml").read_text(encoding="utf-8") == TEMPLATE
    assert _lint(skill) == []


def test_run_skill_does_not_add_a_policy_by_default(tmp_path):
    skill = _render(tmp_path, name="run-demo")
    assert not (skill.parent / "agents").exists()
    assert _lint(skill) == []


@pytest.mark.parametrize(
    "existing",
    [
        "policy: { allow_implicit_invocation: true }\n",
        "policy:\n  allow_implicit_invocation: true\npolicy:\n  products: []\n",
        "policy:\n  allow_implicit_invocation: true\n  allow_implicit_invocation: true\n",
        "# 利用者が編集した製品固有の設定\ninterface:\n  display_name: Demo\n",
    ],
)
def test_conflicting_policy_stops_before_the_skill_is_written(tmp_path, existing):
    skill = tmp_path / "skills/ref-demo/SKILL.md"
    policy = skill.parent / "agents/openai.yaml"
    policy.parent.mkdir(parents=True)
    policy.write_text(existing, encoding="utf-8")
    with pytest.raises(ValueError, match="差分"):
        _render(tmp_path)
    assert not skill.exists()
    assert policy.read_text(encoding="utf-8") == existing


def test_identical_policy_is_not_rewritten(tmp_path):
    skill = _render(tmp_path)
    policy = skill.parent / "agents/openai.yaml"
    original = policy.stat().st_mtime_ns
    _render(tmp_path)
    assert policy.stat().st_mtime_ns == original


def test_symlinked_agents_dir_is_refused(tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    skill_dir = tmp_path / "skills/ref-demo"
    skill_dir.mkdir(parents=True)
    (skill_dir / "agents").symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(ValueError, match="シンボリックリンク"):
        _render(tmp_path)
    assert not (elsewhere / "openai.yaml").exists()
    assert not (skill_dir / "SKILL.md").exists()
