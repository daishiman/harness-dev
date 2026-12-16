"""capability-build の薄い入口と遅延 runtime 契約の fail-closed 配線検査。"""
from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins" / "harness-creator"
COMMAND = PLUGIN / "commands" / "capability-build.md"
RUNTIME = PLUGIN / "references" / "capability-build-runtime-contract.md"
PIPELINE = PLUGIN / "references" / "pipeline-boundary-contract.md"
SKILL = PLUGIN / "skills" / "run-build-skill" / "SKILL.md"
RESOURCE_MAP = PLUGIN / "references" / "resource-map.yaml"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_command_is_a_thin_adapter_to_the_shared_entry() -> None:
    text = _text(COMMAND)
    assert "entrypoint: run-build-skill" in text
    assert (COMMAND.parent / "../skills/run-build-skill/SKILL.md").resolve() == SKILL.resolve()
    assert "## task-graph" not in text
    assert not (PLUGIN / "commands/capability-review.md").exists()
    assert not (PLUGIN / "commands/skill-improve.md").exists()


def test_skill_runtime_reference_resolves_and_all_declared_sections_exist() -> None:
    skill = _text(SKILL)
    match = re.search(r"\]\(([^)]+capability-build-runtime-contract\.md)\)", skill)
    assert match, "共有入口の実行契約への参照が必要"
    resolved = (SKILL.parent / match.group(1)).resolve()
    assert resolved == RUNTIME.resolve()
    runtime = _text(resolved)
    for heading in (
        "## 振る舞い",
        "## 本質的なコストモデル (Verification-as-program)",
        "## build stage (`--stage draft|release`)",
        "## 検証 profile とコスト上限",
        "## task-graph route モード (並列 dispatch + 2 ループ)",
        "### 内ループ (build-execution loop・現 task-graph を完了へ駆動)",
        "### 外ループ (spec-improvement loop・task 仕様書を改善して再実行)",
    ):
        assert heading in runtime, f"遅延参照 heading 欠落: {heading}"


def test_runtime_reference_retains_moved_gate_and_evidence_contracts() -> None:
    runtime = _text(RUNTIME)
    for anchor in (
        "build-script-route.py",
        "validate-route-build-reports.py",
        "verification-obligation-protocol.md",
        "plan-verification-obligations.py",
        "build-usable-draft-proof.py",
        "build-improvement-gate.py",
        "validate-improvement-result.py",
        "dispatch-ready-set.py",
        "sync-task-state.py",
        "inject-task-inputs.py",
        "emit-discovered-task.py",
        "summarize-task-progress.py",
        "manage-build-lease.py",
        "record-task-graph-knowledge.py",
        "project-task-status.py",
        "completion-evidence.json",
        "build-summary.json",
        "task-execution-report.html",
        "pending_user_gate",
        "covered_task_ids",
        "--execution-contract",
        "--unit-id",
        "--project-phase-gates",
        "atomic replace",
        "owner_token",
        "graph_hash_pin",
    ):
        assert anchor in runtime, f"移動した runtime 契約 anchor 欠落: {anchor}"

    pipeline = _text(PIPELINE)
    for anchor in ("proof_projection_batch", "repeatable `--task-id`", "1 unit=1 process"):
        assert anchor in pipeline, f"pipeline boundary の execution-unit anchor 欠落: {anchor}"


def test_all_discovery_surfaces_point_to_runtime_ssot() -> None:
    path = "references/capability-build-runtime-contract.md"
    assert path in _text(SKILL)
    assert path in _text(PIPELINE)
    assert not (PLUGIN / "references/command-usage-prompts").joinpath("capability-build.md").exists()

    resource_map = _text(RESOURCE_MAP)
    assert "id: capability-build-runtime-contract" in resource_map
    assert f"path: {path}" in resource_map
    assert "run-build-skill の create が handoff" in resource_map
