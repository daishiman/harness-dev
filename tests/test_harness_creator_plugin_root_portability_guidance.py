"""harness-creator が plugin-root 空展開事故を再発させない生成契約を持つことの回帰テスト。"""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_BUILD = ROOT / "plugins" / "harness-creator" / "skills" / "run-build-skill"
RUNTIME_REF = (
    ROOT
    / "plugins"
    / "harness-creator"
    / "skills"
    / "ref-cross-platform-runtime"
    / "references"
    / "runtime-portability.md"
)


def test_run_build_skill_points_to_the_portable_root_contract():
    text = (RUN_BUILD / "SKILL.md").read_text(encoding="utf-8")
    assert "../ref-cross-platform-runtime/references/runtime-portability.md" in text
    runtime = RUNTIME_REF.read_text(encoding="utf-8")
    assert "absolute `SKILL.md` path" in runtime
    assert "祖先を上方探索" in runtime
    assert "manifest `name`一致" in runtime


def test_cross_platform_runtime_documents_readme_empty_expansion_failure_mode():
    text = RUNTIME_REF.read_text(encoding="utf-8")
    assert "README ドキュメント層" in text
    assert "can't open file '/lib/...'" in text
    assert "scripts/lint-readme-plugin-root-portability.py" in text
    assert "doctor スクリプト" in text
    assert "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT:-plugins/<name>}}" in text
    assert "marketplaces/local" in text
    assert ".agents/plugins/marketplace.json" in text
    # lint の走査対象が README のみでなく setup 手順まで及ぶことを正本に明記させる。
    assert "references/*-setup.md" in text


def test_command_authoring_uses_the_common_template():
    template = (RUN_BUILD / "templates/capability.md").read_text(encoding="utf-8")
    assert "## {{goal_title}}" in template and "## {{completion_title}}" in template
    assert not (RUN_BUILD / "templates/command-skeleton.md").exists()


def test_command_schema_allows_direct_script_command_with_portability_contract():
    text = (RUN_BUILD / "references" / "capability-manifest.schema.json").read_text(
        encoding="utf-8"
    )
    assert "direct-script command" in text
    assert "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT:-plugins/<plugin-name>}}" in text
    assert "__file__" in text


def test_plugin_composition_and_hook_use_the_native_generator():
    renderer = (RUN_BUILD / "scripts/render-frontmatter.py").read_text(encoding="utf-8")
    assert 'component_paths' in renderer
    assert 'hooks/hooks.json' in renderer and '.antigravity-plugin/hooks.json' in renderer
    assert not (RUN_BUILD / "templates/plugin-composition-skeleton.yaml").exists()
    assert not (RUN_BUILD / "templates/hook-skeleton.md").exists()
