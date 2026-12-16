"""brief の変換と、変換後の共通仕様で生成できることを検査する。"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest


RENDER = Path(__file__).resolve().parents[1] / "skills/run-build-skill/scripts/render-frontmatter.py"
LOADER = importlib.util.spec_from_file_location("render_capability_spec_fixture", RENDER)
MODULE = importlib.util.module_from_spec(LOADER)
LOADER.loader.exec_module(MODULE)


def test_skill_brief_carries_source_checks_and_boundary(tmp_path):
    brief = {
        "skill_name": "wrap-reconcile-records",
        "kind": "wrap",
        "goal": "記録と照合結果が対応する。",
        "purpose_background": "引継ぎ時に根拠が読めるようにする。",
        "checklist": ["記録ごとに照合結果がある。"],
        "deterministic_checks": ["重複する記録 ID の件数が 0。"],
        "trigger_conditions": ["記録の照合を依頼された。"],
        "output_contract": "照合結果を JSON で返す。",
        "boundary": "入力の記録は編集しない。",
        "base_skill": "run-reconcile-records",
        "cli_tools": ["check-records"],
        "source_url_or_path": "references/records.md",
        "source_tier": "internal",
        "cross_platform": True,
    }
    spec = MODULE.brief_to_spec(brief)
    assert spec["kind"] == "skill"
    assert spec["entrypoint"] == brief["base_skill"]
    assert spec["goal"] == brief["goal"]
    assert spec["why"] == brief["purpose_background"]
    assert spec["completion"] == [brief["output_contract"], *brief["checklist"], *brief["deterministic_checks"]]
    assert spec["boundaries"][0]["action"] == brief["boundary"]
    assert spec["tools"][-1] == "check-records"
    assert spec["source"] == brief["source_url_or_path"]
    assert spec["cross_platform"] is True
    assert MODULE.brief_to_spec(brief) == spec
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    target = tmp_path / "out"
    MODULE.render_capability(spec_path, target, "fixture")
    skill = target / "skills" / spec["name"] / "SKILL.md"
    assert f'base: "{brief["base_skill"]}"' in skill.read_text(encoding="utf-8").split("---", 2)[1]
    lint = RENDER.parents[4] / "skill-governance-lint/scripts/lint-skill-dep-step7.py"
    result = subprocess.run([sys.executable, "-I", str(lint), str(skill)], text=True, capture_output=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_prompt_brief_is_converted_then_rendered_in_english(tmp_path):
    brief = {
        "prompt_name": "extract-decisions",
        "trigger_conditions": ["A reader submits meeting notes."],
        "purpose": "Enable an auditable handoff.",
        "background": "Meeting notes contain questions as well as decisions.",
        "goals": ["The reader can trace each decision."],
        "checklist": [{"item": "Every decision has a reference.", "judgement": "Check against the source lines."}],
        "output_contract": "Return a list of decisions.",
        "boundary": "Omit private notes.",
        "output_language": "en",
        "effort": "high",
        "resources": {
            "planning_limits": {"time_seconds": 90, "token_limit": 8_000},
            "hard_limits": {"time_seconds": 120, "token_limit": 16_000},
            "pace": "use_budget",
            "avoid_stopping": "omitting decisions",
        },
    }
    path = tmp_path / "prompt-brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    converted = subprocess.run(
        [sys.executable, "-S", str(RENDER), "--convert-brief", str(path)],
        text=True, capture_output=True, check=True,
    )
    assert list(tmp_path.iterdir()) == [path]
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(converted.stdout, encoding="utf-8")
    target = tmp_path / "target"
    rendered = subprocess.run(
        [sys.executable, "-S", str(RENDER), "--spec", str(spec_path), "--target-dir", str(target)],
        text=True, capture_output=True, check=True,
    )
    document = target / json.loads(rendered.stdout)["files"][0]
    text = document.read_text(encoding="utf-8")
    assert document.name == "extract-decisions.md"
    for expected in (
        "## Goal", "## Completion criteria", "## Boundaries", "Check against the source lines.",
        "planning caps are 90 seconds and 8000 tokens", "120 seconds and 16000 tokens",
        "`effort: high`", '`model_reasoning_effort = "high"`', "`agy --effort high`", "`grok --reasoning-effort high`",
        ".harness-creator/issues/", "Omit private notes.",
    ):
        assert expected in text
    assert "## 完了条件" not in text


def test_planning_cap_cannot_exceed_hard_cap(tmp_path):
    spec = {
        "name": "run-notes", "kind": "skill", "description": "議事録の確認を依頼されたときに使う。",
        "goal": "根拠のある決定事項を返す。", "why": "引継ぎで確認できるようにする。",
        "completion": ["決定事項がすべて記録されている。"], "effort": "inherit",
        "resources": {
            "planning_limits": {"time_seconds": 90, "token_limit": None},
            "hard_limits": {"time_seconds": 30, "token_limit": None},
            "pace": "quick", "avoid_stopping": "決定事項の根拠が揃っていない",
        },
        "verification": {"max_retries": 0},
    }
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    target = tmp_path / "draft"
    with pytest.raises(ValueError, match="硬い上限"):
        MODULE.render_capability(path, target, "fixture")
    assert not target.exists()


def test_invalid_or_ambiguous_brief_is_rejected():
    for invalid in ([], {"skill_name": "run-x", "prompt_name": "x"}, {"prompt_name": "x"}):
        with pytest.raises(ValueError):
            MODULE.brief_to_spec(invalid)


def test_skill_prompt_and_manifest_can_be_generated_from_specs(tmp_path):
    common = {
        "description": "会議メモの決定事項を見るときに使う。",
        "goal": "決定事項を原文の行と一緒に返す。",
        "why": "作業の引継ぎで証拠を確認するため。",
        "completion": ["決定事項に根拠行が付いている。"],
        "effort": "inherit",
        "resources": {
            "planning_limits": {"time_seconds": 60, "token_limit": 8000},
            "hard_limits": {"time_seconds": 120, "token_limit": 12000},
            "pace": "quick", "avoid_stopping": "根拠行を確認せずに終了する",
        },
        "verification": {"max_retries": 0},
    }
    target = tmp_path / "kit"
    spec = tmp_path / "spec.json"

    def generate(kind, name, **settings):
        value = {**common, "kind": kind, "name": name, **settings}
        spec.write_text(json.dumps(value), encoding="utf-8")
        return MODULE.render_capability(spec, target, "fixture")

    ref = "prompts/R1-extract-decisions.md"
    with pytest.raises(ValueError, match="責務の参照先"):
        generate("skill", "run-notes", responsibility_refs=[ref])
    assert not target.exists()
    assert generate("prompt", "extract-decisions", target_skill="run-notes", responsibility_id="R1") == [
        "skills/run-notes/" + ref
    ]
    assert generate("skill", "run-notes", responsibility_refs=[ref]) == ["skills/run-notes/SKILL.md"]
    skill = target / "skills/run-notes"
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    assert f'responsibility_refs:\n  - "{ref}"' in text
    assert 'responsibility_id: "R1"' in (skill / ref).read_text(encoding="utf-8")
    assert "skills/run-notes/workflow-manifest.json" in generate("workflow", "reconcile", target_skill="run-notes")
    manifest = json.loads((skill / "workflow-manifest.json").read_text(encoding="utf-8"))
    assert manifest["entrypoint"] == "SKILL.md"
    assert manifest["completion"] == common["completion"]


def test_mcp_portable_transport_matches_the_other_products(tmp_path):
    spec = MODULE.brief_to_spec({
        "prompt_name": "notes", "trigger_conditions": ["Check the notes."],
        "goals": ["List each action."], "output_contract": "Return a table.", "output_language": "en",
    })
    spec["kind"] = "mcp"
    spec["mcp"] = {"command": "python3", "args": ["-m", "notes"]}
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    target = tmp_path / "target"
    MODULE.render_capability(path, target, "fixture")
    portable = json.loads((target / "mcp.json").read_text(encoding="utf-8"))
    legacy = json.loads((target / ".mcp.json").read_text(encoding="utf-8"))
    assert portable["$schema"] == "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
    assert portable["mcpServers"]["notes"] == {"type": "stdio", **legacy["mcpServers"]["notes"]}


@pytest.mark.parametrize("pattern", ["index-search", "router-registry"])
def test_revision_learning_generates_verified_copies(tmp_path, pattern):
    brief = {
        "skill_name": "run-revision-sample",
        "kind": "run",
        "goal": "手順書を更新する。",
        "purpose_background": "繰り返しの修正を次回の作成に使う。",
        "output_contract": "確認結果を Markdown で返す。",
        "knowledge_loop": {"pattern": pattern, "revision_learning": True},
    }
    brief_path = tmp_path / "brief.json"
    brief_path.write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")

    def command(script, *args, code=0):
        result = subprocess.run([sys.executable, "-I", str(script), *map(str, args)],
                                text=True, capture_output=True)
        assert result.returncode == code, result.stderr or result.stdout
        return json.loads(result.stdout)

    spec = command(RENDER, "--convert-brief", brief_path)
    assert spec["with_knowledge"] == {"enabled": True, "pattern": pattern, "revision_learning": True}
    plan = command(RENDER.with_name("validate-build-plan.py"), "--brief", brief_path)
    assert plan["flags"]["with_knowledge"] == {"enabled": True, "revision_learning": True}
    assert "修正から学ぶ" in plan["required_sections"]
    assert any(d["path"] == "scripts/record-revision.py" for d in plan["required_deliverables"])
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    skill = tmp_path / "skills" / brief["skill_name"]
    command(RENDER, "--spec", spec_path, "--target-dir", tmp_path)
    copy = skill / "scripts/record-revision.py"
    canonical = RENDER.parents[3] / "scripts/record-revision.py"
    assert copy.read_bytes() == canonical.read_bytes()
    doc = (skill / "SKILL.md").read_text(encoding="utf-8")
    assert "## 修正から学ぶ" in doc and "revision_learning: true" in doc
    assert f'--namespace {brief["skill_name"]}' in doc

    # KL-001 の審査済み知見の下限は新規配線でも維持する。
    entries = [{"id": f"seed-{i}", "title": f"試験用の知見 {i}", "intent": "利用例を確認する。",
                "background": "試験用の入力で照合する。", "keywords": ["照合"],
                "source": {"file": "fixture.md"}} for i in range(3)]
    (skill / "knowledge/knowledge-seed.json").write_text(json.dumps({"items": entries}), encoding="utf-8")
    lint = RENDER.with_name("lint-knowledge-loop.py")
    assert command(lint, skill, "--strict")["status"] == "pass"
    copy.write_bytes(copy.read_bytes() + b"\n")
    assert [f["rule"] for f in command(lint, skill, "--strict", code=1)["findings"]] == ["KL-009"]
    copy.unlink()
    assert [f["rule"] for f in command(lint, skill, "--strict", code=1)["findings"]] == ["KL-009"]


def test_revision_learning_localization_expands_skill_name(tmp_path):
    spec = MODULE.brief_to_spec({
        "skill_name": "run-localized-example", "kind": "run",
        "purpose_background": "レビューの記録を次の作業に活かす。",
        "output_contract": "記録を返す。",
        "knowledge_loop": {"pattern": "index-search", "revision_learning": True},
        "localization": {**MODULE._LOCALES["ja"], "revision_learning": (
            "## 修正から学ぶ\n\n同梱の道具に `--namespace {{skill_name}}` を渡す。\n"
        )},
    })
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    target = tmp_path / "out"
    MODULE.render_capability(spec_path, target, "fixture")
    text = (target / "skills" / spec["name"] / "SKILL.md").read_text(encoding="utf-8")
    assert "同梱の道具に `--namespace run-localized-example` を渡す。" in text
    assert "{{skill_name}}" not in text


def test_revision_learning_is_opt_in(tmp_path):
    spec = MODULE.brief_to_spec({
        "skill_name": "run-topic", "kind": "run", "output_contract": "要点を 1 行で返す。",
        "purpose_background": "要点を見直しやすくする。",
        "knowledge_loop": {"pattern": "index-search"},
    })
    assert spec["with_knowledge"]["revision_learning"] is False
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")
    files = MODULE.render_capability(spec_path, tmp_path / "out", "team-test")
    assert not any("record-revision.py" in filename for filename in files)
