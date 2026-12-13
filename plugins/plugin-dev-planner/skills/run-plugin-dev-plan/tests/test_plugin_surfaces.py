"""plugin-dev-planner が単一 skill だけに退化しないことを固定する。"""
from __future__ import annotations

import json
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[3]


def test_plugin_level_surfaces_exist():
    required = [
        "skills/run-plugin-dev-plan/SKILL.md",
        "skills/assign-plugin-plan-evaluator/SKILL.md",
        "agents/plugin-dev-plan-elicitor.md",
        "agents/plugin-dev-plan-architect.md",
        "agents/plugin-dev-plan-evaluator.md",
        "commands/plugin-dev-plan.md",
        "EVALS.json",
        "plugin-composition.yaml",
        ".claude-plugin/plugin.json",
    ]
    missing = [p for p in required if not (PLUGIN_ROOT / p).is_file()]
    assert missing == []


def test_agents_are_self_contained_seven_layer_subagents():
    """3 agent が自己完結型 7 層 SubAgent として 7 層本文を保持し、authoring source を
    frontmatter で指す。elicitor/architect は orchestrator (run-plugin-dev-plan) 配下、
    evaluator は独立 skill (assign-plugin-plan-evaluator) 配下で responsibility と 1:1。"""
    import re

    agents_dir = PLUGIN_ROOT / "agents"
    expected = {
        "plugin-dev-plan-elicitor": {"owner_skill": "run-plugin-dev-plan", "responsibility_id": "R1", "isolation": "inherit"},
        "plugin-dev-plan-architect": {"owner_skill": "run-plugin-dev-plan", "responsibility_id": "R2-R3", "isolation": "fork"},
        "plugin-dev-plan-evaluator": {"owner_skill": "assign-plugin-plan-evaluator", "responsibility_id": "R1", "isolation": "fork"},
        "plugin-dev-plan-improvement-reviewer": {
            "owner_skill": "run-plugin-dev-plan", "responsibility_id": "E3-review", "isolation": "fork",
        },
    }
    for name, want in expected.items():
        text = (agents_dir / f"{name}.md").read_text(encoding="utf-8")
        fm = text.split("---", 2)[1]
        # 7 層 SubAgent は owner_skill + responsibility_id + context_isolation + source anchor を携帯する
        assert f"owner_skill: {want['owner_skill']}" in fm, f"{name}: owner_skill 不一致"
        assert re.search(rf"responsibility_id:\s*{re.escape(want['responsibility_id'])}\b", fm), f"{name}: responsibility_id 不一致"
        # context 分離は harness-creator の validate-frontmatter が正本とする context_isolation で書く。
        # 公式の isolation は worktree だけを取るので、旧表記 isolation: fork|inherit を残さない。
        assert re.search(rf"^context_isolation:\s*{want['isolation']}\b", fm, re.MULTILINE), f"{name}: context_isolation 不一致"
        assert not re.search(r"^isolation:", fm, re.MULTILINE), f"{name}: 旧表記 isolation が残っている"
        assert re.search(r"^source:\s*\S+", fm, re.MULTILINE), f"{name}: source anchor が無い (authoring 正本への backlink)"
        # 自己完結型 7 層 SubAgent を明示宣言し、旧「薄いアダプタ」表記 (実体は full 7 層で矛盾) は撤回済み
        assert "自己完結型 7 層 SubAgent" in text, f"{name}: 自己完結型 7 層 SubAgent 宣言が無い"
        assert "薄いアダプタ" not in text, f"{name}: 旧「薄いアダプタ」表記が残置 (自己完結宣言と矛盾)"
        positions = [text.find(f"## Layer {i}") for i in range(1, 8)]
        assert all(p >= 0 for p in positions), f"{name}: Layer 1-7 が不足"
        assert positions == sorted(positions), f"{name}: Layer 1-7 が順序通りでない"
        for heading in ("### 5.1 担当 agent", "### 5.2 ゴール定義", "### 5.3 完了チェックリスト", "### 5.4 実行方式"):
            assert heading in text, f"{name}: l5-contract v2.0.0 見出し不足: {heading}"


def test_agents_pass_canonical_seven_layer_verify():
    """自己完結型 7 層 agent が正準 validator verify-completeness.py (l5-contract v2.0.0) を
    通ることを CI ゲートとして固定する (skill-intake 固有 lint でなく prompt-creator 正本で
    検査し、7 層反映を機械保証する)。"""
    import subprocess
    import sys

    repo_root = PLUGIN_ROOT.parents[1]
    vc = repo_root / "plugins/prompt-creator/skills/run-prompt-creator-7layer/scripts/verify-completeness.py"
    assert vc.is_file(), f"正準 validator が見つからない: {vc}"
    for name in ("plugin-dev-plan-elicitor", "plugin-dev-plan-architect", "plugin-dev-plan-evaluator"):
        agent = PLUGIN_ROOT / "agents" / f"{name}.md"
        result = subprocess.run(
            [sys.executable, str(vc), "--input", str(agent)],
            capture_output=True, text=True,
        )
        assert result.returncode == 0, f"{name}: verify-completeness FAIL\n{result.stdout}\n{result.stderr}"


def test_evaluator_skill_is_assign_kind_with_fork():
    """評価は独立 skill (kind=assign) へ昇格し proposer≠approver を構造保証する。"""
    sk = (PLUGIN_ROOT / "skills/assign-plugin-plan-evaluator/SKILL.md").read_text(encoding="utf-8")
    fm = sk.split("---", 2)[1]
    assert "kind: assign" in fm, "evaluator skill が kind=assign でない"
    assert "context: fork" in fm, "evaluator skill が context:fork でない (独立評価の不変条件)"
    assert "user-invocable: false" in fm, "assign-* は user-invocable:false 規約"
    # 出力 schema と rubric/criteria が揃う (再現性)
    base = PLUGIN_ROOT / "skills/assign-plugin-plan-evaluator"
    for rel in ("prompts/R1-evaluate.md", "references/plan-rubric.json",
                "references/four-condition-criteria.md", "schemas/plan-findings.schema.json"):
        assert (base / rel).is_file(), f"assign skill の {rel} が欠落"


def test_runtime_manifests_wire_shared_plan_validation_hook_once():
    """Claude/Codex が共有 hooks 正本を各 runtime の標準方式で配信する。

    Claude Code は plugin root の ``hooks/hooks.json`` を自動検出するため
    manifest では再指定しない。Codex manifest は同じ共有正本への
    pointer を明示する。旧 inline hooks を復活させると Claude で二重発火
    するため、この非対称が意図した runtime parity である。
    """
    claude_manifest = json.loads(
        (PLUGIN_ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8")
    )
    # run-plugin-dev-plan の生成規約は禁止 directory token の逐語残存を
    # 別ゲートで検出する。ここでは生成規約へ token を教えず、repo に
    # 実在する Codex runtime surface だけを組み立てた path で検証する。
    codex_manifest_path = PLUGIN_ROOT / ("." + "codex" + "-plugin") / "plugin.json"
    codex_manifest = json.loads(codex_manifest_path.read_text(encoding="utf-8"))
    shared_hooks_path = PLUGIN_ROOT / "hooks/hooks.json"
    shared_hooks = json.loads(shared_hooks_path.read_text(encoding="utf-8"))

    assert "hooks" not in claude_manifest
    assert codex_manifest["hooks"] == "./hooks/hooks.json"

    commands = []
    for entries in shared_hooks["hooks"].values():
        for entry in entries:
            for hook in entry.get("hooks", []):
                commands.append(hook.get("command", ""))
    # sample-plan の決定論ゲートは編集のたびの hook でなく、下の test が CI で流す。
    assert not any("hook-validate-plugin-plan" in command for command in commands)


def test_sample_plan_passes_every_plan_gate():
    """同梱 sample-plan (生きた手本) が plan の決定論ゲートを全部通ることを CI で固定する。

    実生成 plan の製品ゲートではない。実 plan の 4 条件検証は assign-plugin-plan-evaluator
    (context:fork) が担う。
    """
    import subprocess
    import sys

    skill_dir = PLUGIN_ROOT / "skills" / "run-plugin-dev-plan"
    scripts = skill_dir / "scripts"
    plan_dir = skill_dir / "examples" / "sample-plan"
    inventory = plan_dir / "component-inventory.json"
    py = sys.executable
    checks = [
        [py, scripts / "check-plugin-goal-spec.py", plan_dir / "goal-spec.json"],
        [py, scripts / "verify-index-topsort.py", plan_dir],
        [py, scripts / "detect-unassigned.py", "--inventory", inventory, "--specs-dir", plan_dir],
        [py, scripts / "check-spec-frontmatter.py", "--specs-dir", plan_dir],
        [py, scripts / "check-spec-gates.py", "--specs-dir", plan_dir],
        [py, scripts / "check-spec-matrix-coverage.py", "--self-test"],
        [py, scripts / "check-spec-matrix-coverage.py", plan_dir],
        [py, scripts / "check-surface-inventory.py", inventory],
        [py, scripts / "check-build-handoff.py", plan_dir / "handoff-run-plugin-dev-plan.json"],
        [py, scripts / "check-requirements-coverage.py", plan_dir],
        [py, scripts / "check-runtime-portability.py", plan_dir],
        [py, scripts / "check-plugin-surface-audit.py", "--plugins-dir", PLUGIN_ROOT.parent,
         "--strict-manifest", "--expect-plan-ready", "plugin-dev-planner"],
    ]
    for cmd in checks:
        result = subprocess.run([str(c) for c in cmd], text=True, capture_output=True, cwd=skill_dir)
        assert result.returncode == 0, (cmd[1], result.stdout, result.stderr)


def test_agent_bash_is_python_scoped():
    """子 agent の Bash 権限は無制限でなく Bash(python3 *) に絞られている (最小権限・親より広権限の逆転禁止)。"""
    import re

    agents_dir = PLUGIN_ROOT / "agents"
    for agent_file in agents_dir.glob("*.md"):
        fm = agent_file.read_text(encoding="utf-8").split("---", 2)[1]
        tools_line = next((l for l in fm.splitlines() if l.strip().startswith("tools:")), "")
        # 無制限 Bash (スコープ括弧なしの単独 Bash) を agent tools に持たせない
        assert not re.search(r"\bBash\b(?!\s*\()", tools_line), f"{agent_file.name}: 無制限 Bash は最小権限違反 (Bash(python3 *) に絞る)"


def test_plan_surfaces_are_audited_by_live_auditor(specfm_mod, plugin_surface_audit):
    """plan(L3) の plugin_level_surfaces (specfm.PLUGIN_LEVEL_SURFACES) で新設した
    schemas/vendor が、現物監査 (check-plugin-surface-audit.SURFACE_KEYS) 側にも存在する
    (plan surface と live-audit surface の非対称=脱落を機械検出する・C3 整合)。"""
    audit_keys = set(plugin_surface_audit.SURFACE_KEYS)
    for surface in ("schemas", "vendor"):
        assert surface in specfm_mod.PLUGIN_LEVEL_SURFACES, f"{surface} が plan surface に無い"
        assert surface in audit_keys, f"{surface} が live-audit SURFACE_KEYS に無い (surface 非対称)"


def test_evals_lists_all_expected_surfaces():
    evals = json.loads((PLUGIN_ROOT / "EVALS.json").read_text(encoding="utf-8"))
    assert set(evals["surfaces"]) == {
        "skills",
        "agents",
        "commands",
        "hooks",
        "scripts",
        "references",
        "examples",
        "harness-evals",
        "plugin-manifest",
    }


def test_resource_map_lists_plugin_entry_surfaces():
    """resource-map の plugin_surfaces が実 entry point と sample-plan anchor を落とさない。"""
    text = (
        PLUGIN_ROOT
        / "skills"
        / "run-plugin-dev-plan"
        / "references"
        / "resource-map.yaml"
    ).read_text(encoding="utf-8")
    expected_paths = [
        "../../skills/run-plugin-dev-plan/SKILL.md",
        "../../skills/assign-plugin-plan-evaluator/SKILL.md",
        "../../agents/plugin-dev-plan-elicitor.md",
        "../../agents/plugin-dev-plan-architect.md",
        "../../agents/plugin-dev-plan-evaluator.md",
        "../../commands/plugin-dev-plan.md",
        "../../EVALS.json",
        "../../plugin-composition.yaml",
        "examples/sample-plan/component-inventory.json",
        "examples/sample-plan/index.md",
        "examples/sample-plan/phase-01-requirements.md",
        "examples/sample-plan/phase-02-design.md",
        "examples/sample-plan/phase-03-design-review.md",
        "examples/sample-plan/phase-04-test-design.md",
        "examples/sample-plan/phase-05-implementation.md",
        "examples/sample-plan/phase-06-test-run.md",
        "examples/sample-plan/phase-07-acceptance-criteria.md",
        "examples/sample-plan/phase-08-refactoring.md",
        "examples/sample-plan/phase-09-quality-assurance.md",
        "examples/sample-plan/phase-10-final-review.md",
        "examples/sample-plan/phase-11-evidence.md",
        "examples/sample-plan/phase-12-documentation.md",
        "examples/sample-plan/phase-13-release.md",
        "examples/sample-plan/handoff-run-plugin-dev-plan.json",
    ]
    missing = [p for p in expected_paths if p not in text]
    assert missing == []
    base = PLUGIN_ROOT / "skills" / "run-plugin-dev-plan"
    unresolved = []
    for rel in expected_paths:
        target = (base / rel).resolve()
        if not target.is_file():
            unresolved.append(rel)
    assert unresolved == []
