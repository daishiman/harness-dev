"""Phase 3 usable-first artifact delivery regression contracts.

These tests intentionally exercise the public workflow manifests and generated
goal-seek prose.  The invariant is chronological: an actual artifact is created,
class-specific mechanical guards pass, the artifact is presented, the user makes
a choice, and only then may a semantic evaluator or improver start.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def _manifest(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def _lint_module():
    spec = importlib.util.spec_from_file_location(
        "lint_entrypoint_artifact_first_for_phase3", ROOT / "scripts/lint-entrypoint-artifact-first.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_all_owned_workflows_publish_the_same_delivery_event_order():
    """3 本の workflow は同じ契約 id を参照し、その state machine は lint の正本 1 か所にある (harness-vvd)。"""
    paths = (
        "plugins/harness-creator/skills/run-build-skill/workflow-manifest.json",
        "plugins/slide-report-generator/skills/run-slide-report-generate/workflow-manifest.json",
        "plugins/prompt-creator/skills/run-prompt-create/workflow-manifest.json",
    )
    expected_states = [
        "artifact_created",
        "minimal_guard_passed",
        "artifact_presented",
        "user_choice_recorded",
        "semantic_evaluator_started",
        "handoff_complete",
    ]
    canonical = _lint_module().CANONICAL_CONTRACT
    for path in paths:
        contract = _manifest(path)["artifact_delivery_contract"]
        assert set(contract) == {"contract", "phase_activation"}, path
        assert contract["contract"] == canonical["contract"], path
    machine = canonical["state_machine"]
    assert machine["states"] == expected_states
    assert machine["accept_contexts"] == {"evaluator": 0, "improver": 0}
    assert canonical["release"] == "explicit-only"
    assert canonical["exhaustive"] == "explicit-only"


def test_harness_creator_records_order_only_for_real_dependencies():
    manifest = _manifest("plugins/harness-creator/skills/run-build-skill/workflow-manifest.json")
    modes = manifest["modes"]
    assert set(modes) == {"audit", "improve", "create"}
    assert ["適用範囲を確認する", "対象へ書き込む"] in modes["improve"]["requires_before"]
    assert ["現物を揃える", "完了検査に渡す"] in modes["create"]["requires_before"]


def test_slide_heavy_review_is_post_choice_and_not_a_handoff_dependency():
    manifest = _manifest(
        "plugins/slide-report-generator/skills/run-slide-report-generate/workflow-manifest.json"
    )
    phases = {phase["id"]: phase for phase in manifest["phases"]}
    assert phases["R4-artifact-present-handoff"]["dependsOn"] == [
        "R3-generate-minimal-guard"
    ]
    assert phases["R5-diagnostic-choice"]["dependsOn"] == [
        "R4-artifact-present-handoff"
    ]
    review = phases["R6-selected-semantic-review"]
    assert review["dependsOn"] == ["R5-diagnostic-choice"]
    assert review["default_on"] is False
    assert review["evaluator_contexts_when_accept_as_is"] == 0
    assert review["improver_contexts_when_accept_as_is"] == 0
    assert review["max_iterations"] == 3
    assert review["thought_method_count"] == 30
    assert review["agent_roster_count"] == 15


def test_prompt_handoff_does_not_depend_on_semantic_or_governance_review():
    manifest = _manifest(
        "plugins/prompt-creator/skills/run-prompt-create/workflow-manifest.json"
    )
    phases = {phase["id"]: phase for phase in manifest["phases"]}
    assert phases["artifact-present-handoff"]["dependsOn"] == ["p0-lint"]
    assert phases["diagnostic-choice"]["dependsOn"] == [
        "artifact-present-handoff"
    ]
    assert phases["design-evaluate"]["dependsOn"] == ["diagnostic-choice"]
    assert phases["design-evaluate"]["default_on"] is False
    # C1-C4 の評価は design-evaluate だけで行い、elegant-review を自動で重ねない
    assert "elegant-review" not in phases
    assert "fast_mode" not in manifest
    assert phases["governance"]["dependsOn"] == ["design-evaluate"]
    assert phases["governance"]["post_choice_only"] is True
    assert phases["diagnostic-choice"]["accept_as_is_evaluator_contexts"] == 0
    assert phases["diagnostic-choice"]["accept_as_is_improver_contexts"] == 0


def test_harness_creator_presents_real_artifact_before_acceptance_choice():
    path = ROOT / "plugins/harness-creator/skills/run-build-skill/SKILL.md"
    text = path.read_text(encoding="utf-8")
    before_choice = text.split("## 選ぶ前の実成果物の作成", 1)[1].split("\n## ", 1)[0]
    after_choice = text.split("## 選んだ深さでの改善の実行", 1)[1].split("\n## ", 1)[0]
    present = before_choice.index("最小の安全検査を通した現物と試し方を先に提示")
    recorded = before_choice.index("利用者の選択を記録する", present)
    assert present < recorded
    assert "`--handoff`" in before_choice and "`--handoff`" in after_choice
    assert "../../references/capability-build-runtime-contract.md#build-stage---stage-draftrelease" in before_choice
    contract = ROOT / "plugins/harness-creator/references/capability-build-runtime-contract.md"
    stage = contract.read_text(encoding="utf-8").split("## build stage", 1)[1].split("\n## ", 1)[0]
    assert stage.index("artifact-presentation-receipt.schema.json") < stage.index("pre-diagnostic-choice-event.schema.json")
    assert "利用者が現状で試すか診断するかを答えた後" in stage
    assert "`--artifact-presentation-receipt` と `--pre-diagnostic-choice-event`" in stage
    assert "state に記録された利用者の選択範囲で改善" in after_choice


def test_slide_postgen_hook_is_silent_on_pass_and_never_starts_the_evaluator(
    monkeypatch, tmp_path
):
    script = ROOT / "plugins/slide-report-generator/hooks/hook-postgen-eval.py"
    spec = importlib.util.spec_from_file_location("phase3_postgen_hook", script)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    artifact = tmp_path / "index.html"
    artifact.write_text("<!doctype html><html><body>draft</body></html>", encoding="utf-8")
    context, guard_status = module.build_context("slide", str(tmp_path))
    # 提示と選択の順は SKILL.md の R4/R5 が持つ。PASS の書込には何も差し込まない。
    assert guard_status == "pass"
    assert context == ""

    artifact.write_bytes(b"<html>\x00</html>")
    context, guard_status = module.build_context("slide", str(tmp_path))
    assert guard_status == "fail"
    assert "corrupt" in context
    assert "deck-evaluator" not in context
    assert "30 種思考法" not in context


def test_slide_hook_is_subprocess_free_minimal_guard_only():
    source = (
        ROOT / "plugins/slide-report-generator/hooks/hook-postgen-eval.py"
    ).read_text(encoding="utf-8")
    assert "import subprocess" not in source
    assert "subprocess.run" not in source
    assert "def run_svg_diagram_lint" not in source
    assert "def run_information_lint" not in source
    assert "def run_slide_layout_gate" not in source


def test_slide_runtime_docs_composition_and_workflow_share_post_choice_contract():
    plugin = ROOT / "plugins/slide-report-generator"
    readme = (plugin / "README.md").read_text(encoding="utf-8")
    reference = (plugin / "references/post-generation-evaluation.md").read_text(
        encoding="utf-8"
    )
    skill = (plugin / "skills/run-slide-report-generate/SKILL.md").read_text(
        encoding="utf-8"
    )
    resource_map = (
        plugin / "skills/run-slide-report-generate/references/resource-map.yaml"
    ).read_text(encoding="utf-8")
    composition = (plugin / "plugin-composition.yaml").read_text(encoding="utf-8")
    manifest = _manifest(
        "plugins/slide-report-generator/skills/run-slide-report-generate/workflow-manifest.json"
    )
    phases = {phase["id"]: phase for phase in manifest["phases"]}

    assert "最小guard。落ちたときだけ知らせる" in readme
    assert "生成後評価の自動起動" not in readme
    assert "利用者選択後のみ" in reference
    assert "自動起動(フック)" not in reference
    assert "hook-postgen-eval が生成検知時に機械実行" not in skill
    assert "両者とも `hook-postgen-eval` が生成検知時に機械実行" not in skill
    assert "hook-postgen-eval も消費" not in resource_map
    assert (
        'from: "hook:PostToolUse/hook-postgen-eval", to: agents/deck-evaluator'
        not in composition
    )
    assert (
        "from: skills/run-slide-report-generate, to: agents/deck-evaluator,"
        in composition
    )
    choice = phases["R5-diagnostic-choice"]
    assert choice["choices"] == ["accept-as-is", "diagnose"]
    assert choice["release_event"] == "explicit-only"
    assert choice["exhaustive_event"] == "explicit-only"
    review = phases["R6-selected-semantic-review"]
    assert review["condition"] == "user_choice_recorded == diagnose"
    post_choice_resources = {
        "ref-deck-evaluation-rubric",
        "ref-ui-quality-checklist",
        "ref-report-quality-checklist",
        "vendor-evaluate-deck",
        "glue-validate-svg-diagram",
        "glue-validate-diagram-information",
        "glue-validate-slide-layout",
        "glue-validate-report-layout",
    }
    minimal = phases["R3-generate-minimal-guard"]
    assert post_choice_resources.isdisjoint(minimal["resourceIds"])
    assert post_choice_resources <= set(review["resourceIds"])
    resources = {resource["id"]: resource for resource in manifest["resources"]}
    for resource_id in post_choice_resources:
        assert resources[resource_id]["phaseIds"] == ["R6-selected-semantic-review"]


def test_slide_minimal_guard_rejects_secret_corruption_and_symlink(tmp_path):
    script = ROOT / "plugins/slide-report-generator/hooks/hook-postgen-eval.py"
    spec = importlib.util.spec_from_file_location("phase3_postgen_hook_negative", script)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    artifact = tmp_path / "index.html"
    artifact.write_text(
        '<html><body>api_key="abcdefghijklmnop"</body></html>', encoding="utf-8"
    )
    status, failures = module.run_minimal_artifact_guard("slide", str(tmp_path))
    assert status == "fail" and "possible embedded secret" in failures

    artifact.write_bytes(b"<html>\x00</html>")
    status, failures = module.run_minimal_artifact_guard("slide", str(tmp_path))
    assert status == "fail" and any("corrupt" in item for item in failures)

    artifact.unlink()
    target = tmp_path / "outside.html"
    target.write_text("<html><body>outside</body></html>", encoding="utf-8")
    artifact.symlink_to(target)
    status, failures = module.run_minimal_artifact_guard("slide", str(tmp_path))
    assert status == "fail" and any("symlink" in item for item in failures)
