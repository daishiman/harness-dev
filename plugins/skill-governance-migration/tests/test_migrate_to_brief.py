"""既存の指示から構築仕様まで、移行の引き渡しを CLI で確かめる。"""
import json
from pathlib import Path
import subprocess
import sys

import pytest
from jsonschema import Draft7Validator, Draft202012Validator

PLUGINS = Path(__file__).resolve().parents[2]
MIGRATE = PLUGINS / "skill-governance-migration/scripts/migrate"
RENDER = PLUGINS / "harness-creator/skills/run-build-skill/scripts/render-frontmatter.py"
FRONTMATTER = PLUGINS / "skill-governance-lint/scripts/validate-frontmatter.py"
STEP7 = PLUGINS / "skill-governance-lint/scripts/lint-skill-dep-step7.py"
DEPENDENCY_DIRECTION = STEP7.with_name("lint-dependency-direction.py")
BRIEF_SCHEMA = RENDER.parents[1] / "schemas/skill-brief.schema.json"
AUDIT_SCHEMA = PLUGINS / "harness-creator/skills/run-migrate-audit/schemas/output.schema.json"


def cli(script, *args):
    run = subprocess.run([sys.executable, "-I", str(script), *map(str, args)],
                         text=True, capture_output=True)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def finish_brief(brief):
    brief.update(
        goal="確認結果が記録されている。",
        purpose_background="記録に欠けた項目を見つけて作業の手戻りを減らす。",
        checklist=["対象の確認結果を記録した。"],
        trigger_conditions=["記録を点検するとき", "点検結果を引き渡す場合"],
    )


def generate(brief, path, out):
    path.write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")
    spec = cli(RENDER, "--convert-brief", path)
    assert spec["description"] == " / ".join(brief["trigger_conditions"])
    spec_path = path.with_suffix(".spec.json")
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    cli(RENDER, "--spec", spec_path, "--target-dir", out, "--owner", brief["owner"])
    return out / "skills" / brief["skill_name"] / "SKILL.md"


def check(script, *args, code=0):
    run = subprocess.run([sys.executable, "-I", str(script), *map(str, args)],
                         text=True, capture_output=True)
    assert run.returncode == code, run.stdout + run.stderr
    return run


def test_audit_to_rendered_spec(tmp_path):
    source = tmp_path / "external-spec" / "CLAUDE.md"
    source.parent.mkdir()
    source.write_text(
        "## Guide\n項目名の仕様を確認する。\n"
        "## Workflow\n記録を整える手順。\n"
        "## Validation\n実行前検査のラッパー。\n"
        "## Delegation\n長い調査は外部へ委譲する。\n"
        "## Scoring Evaluator\n項目を評価する。\n"
        "## Guard\n作業中の変更を禁止する。\n"
        "## Notes\n議事録。\n"
        "## Defaults\n全タスクの前提。\n",
        encoding="utf-8",
    )
    audit_path = tmp_path / "audit.json"
    audit_result = cli(MIGRATE / "audit.py", "--input", source, "--output", audit_path)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    hook = next(item for item in audit["sections"] if item["classification"] == "hook")
    assert hook["suggested_skill_name"] is None
    assert hook["rationale"].startswith("決定論の禁則。昇格先はレビューで決める。")
    assert audit_result["summary"]["hook_candidates"] == 1
    assert audit["origin"] == "unknown"
    result = cli(MIGRATE / "to-brief.py", "--audit-json", audit_path)
    assert {brief["source_tier"] for brief in result["briefs"]} == {"internal"}

    cli(MIGRATE / "audit.py", "--input", source, "--output", audit_path, "--origin", "external-spec")
    brief_list = tmp_path / "migrate-brief-session.json"
    check(MIGRATE / "to-brief.py", "--audit-json", audit_path, "--output", brief_list, "--owner", "team-migration")
    assert "skill_name または prompt_name" in check(RENDER, "--convert-brief", brief_list, code=2).stderr
    result = json.loads(brief_list.read_text(encoding="utf-8"))

    assert result["count"] == 5
    assert result["skipped"] == []
    assert {brief["kind"] for brief in result["briefs"]} == {"ref", "run", "wrap", "delegate", "assign"}
    validator = Draft202012Validator(json.loads(BRIEF_SCHEMA.read_text(encoding="utf-8")))
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    out = tmp_path / ".claude"
    brief_dir = brief_list.with_suffix("")
    brief_dir.mkdir()
    for brief in result["briefs"]:
        assert brief["source_url_or_path"] == str(source)
        assert brief["source_tier"] == "external-spec"
        assert brief["trigger_conditions"] == []
        assert brief["purpose_background"] == "TODO_SET_PURPOSE_BACKGROUND"
        assert not validator.is_valid(brief)
        finish_brief(brief)
        if brief["kind"] == "run":
            assert "disable_model_invocation" not in brief
            brief["disable_model_invocation"] = False
        # wrap と delegate ではレビューで判明した実在の接続先を補う。
        if brief["kind"] == "wrap":
            brief["base_skill"] = "run-workflow"
        if brief["kind"] == "delegate":
            brief["delegate_agent"] = "inspect-records"
        if brief["kind"] == "assign":
            assert not validator.is_valid(brief)
            brief["pair"] = "run-workflow"
        validator.validate(brief)
        assert not validator.is_valid({key: value for key, value in brief.items() if key != "origin_heading"})
        skill = generate(brief, brief_dir / f"{brief['skill_name']}.json", out)
        text = skill.read_text(encoding="utf-8")
        assert f'source: "{source}"' in text
        assert 'source-tier: "external-spec"' in text
        assert 'owner: "team-migration"' in text
        if brief["kind"] == "assign":
            assert 'pair: "run-workflow"' in text
            evaluator = skill
    check(FRONTMATTER, "--skills-dir", out / "skills")
    check(STEP7, evaluator)


def test_japanese_headings_generate_reachable_skills(tmp_path):
    source = tmp_path / "CLAUDE.md"
    source.write_text(
        "## リポジトリの概要\n全タスクに共通する事項。\n"
        "## コーディング規約\n命名と書式の規約。\n"
        "## 用語集\n用語の定義と表記。\n"
        "## デプロイ手順\n1. ビルドする。\n2. 本番へ配備する。\n"
        "## {{PROJECT_ROOT}} の初期化手順\n初期化の手順。\n"
        "## 成果物の評価\n原稿を採点する観点。\n"
        "## 長い調査の委譲\n長い調査は Codex に委譲する。\n"
        "## 実行前検査\ngit commit の前に検査するラッパ。\n",
        encoding="utf-8",
    )
    audit_path = tmp_path / "audit.json"
    cli(MIGRATE / "audit.py", "--input", source, "--output", audit_path)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    drafts = [section for section in audit["sections"] if section["suggested_skill_name"]]
    assert [section["suggested_skill_name"] for section in drafts] == [
        "ref-migration-draft-2", "ref-migration-draft-3", "run-migration-draft-4",
        "run-migration-draft-5", "assign-migration-draft-6", "delegate-migration-draft-7",
        "wrap-migration-draft-8",
    ]
    names = [
        "ref-coding-conventions", "ref-glossary", "run-deploy", "run-initialize",
        "assign-draft-evaluator", "delegate-research", "wrap-check-commit",
    ]
    for section, name in zip(drafts, names, strict=True):
        section["suggested_skill_name"] = name
    audit_path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
    result = cli(MIGRATE / "to-brief.py", "--audit-json", audit_path, "--owner", "team-migration")
    assert [brief["skill_name"] for brief in result["briefs"]] == names
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    out = tmp_path / ".claude"
    for brief in result["briefs"]:
        finish_brief(brief)
        brief_path = tmp_path / f"{brief['skill_name']}.json"
        if brief["kind"] == "run":
            assert "disable_model_invocation" not in brief
            if brief["skill_name"] == "run-deploy":
                brief_path.write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")
                rejected = check(RENDER, "--convert-brief", brief_path, code=2)
                assert "$.disable_model_invocation (required)" in rejected.stderr
            brief["disable_model_invocation"] = brief["skill_name"] == "run-deploy"
        if brief["kind"] == "assign":
            brief["pair"] = "run-deploy"
        if brief["kind"] == "delegate":
            brief["delegate_agent"] = "inspect-records"
        if brief["kind"] == "wrap":
            brief["base_skill"] = "run-deploy"
        skill = generate(brief, brief_path, out)
        if brief["kind"] == "ref":
            assert brief["disable_model_invocation"] is False
            assert "disable-model-invocation: false" in skill.read_text(encoding="utf-8")
        if brief["skill_name"] == "run-deploy":
            assert "disable-model-invocation: true" in skill.read_text(encoding="utf-8")
            metadata = skill.parent / "agents/openai.yaml"
            assert "allow_implicit_invocation: false" in metadata.read_text(encoding="utf-8")
            # 別内容の生成仕様で同名の既存スキルを上書きできない。
            deployed = skill.read_bytes()
            spec_path = brief_path.with_suffix(".spec.json")
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
            spec["goal"] = "異なる移行先の作業。"
            spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            check(RENDER, "--spec", spec_path, "--target-dir", out, "--owner", brief["owner"], code=2)
            assert skill.read_bytes() == deployed
    check(FRONTMATTER, "--skills-dir", out / "skills")
    check(DEPENDENCY_DIRECTION, "--skills-dir", out / "skills")
    step7 = check(STEP7, "--skills-dir", out / "skills")
    assert "unreachable" not in step7.stdout + step7.stderr


def test_convert_rejects_reviewed_brief_with_draft_name(tmp_path):
    source = tmp_path / "CLAUDE.md"
    source.write_text("## 用語集\n用語の定義。\n", encoding="utf-8")
    audit_path = tmp_path / "audit.json"
    cli(MIGRATE / "audit.py", "--input", source, "--output", audit_path)
    (brief,) = cli(MIGRATE / "to-brief.py", "--audit-json", audit_path, "--owner", "team-migration")["briefs"]
    finish_brief(brief)
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")
    assert "仮名" in check(RENDER, "--convert-brief", path, code=2).stderr


def test_audit_repeated_inputs_preserve_names_and_sources(tmp_path):
    claude = tmp_path / "CLAUDE.md"
    prompt = tmp_path / "doc/prompt.md"
    prompt.parent.mkdir()
    for source in (claude, prompt):
        source.write_text("## 用語集\n用語の定義。\n## Deploy\n配備手順。\n", encoding="utf-8")
    audit_path = tmp_path / "audit.json"
    cli(MIGRATE / "audit.py", "--input", claude, "--input", prompt, "--output", audit_path)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    validator = Draft7Validator(json.loads(AUDIT_SCHEMA.read_text(encoding="utf-8")))
    validator.validate(audit)
    assert audit["input_files"] == [str(claude), str(prompt)]
    assert audit["summary"]["total_sections"] == 4
    result = cli(MIGRATE / "to-brief.py", "--audit-json", audit_path)
    assert [(b["skill_name"], b["source_url_or_path"], b["origin"]) for b in result["briefs"]] == [
        ("ref-migration-draft-1", str(claude), "unknown"),
        ("run-deploy", str(claude), "unknown"),
        ("ref-migration-draft-3", str(prompt), "internal-doc"),
        ("run-migration-draft-4", str(prompt), "internal-doc"),
    ]
    for section in audit["sections"]:
        if section["classification"] == "run":
            section["suggested_skill_name"] = "run-deploy"
    audit_path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
    brief_path = tmp_path / "briefs.json"
    rejected = check(MIGRATE / "to-brief.py", "--audit-json", audit_path, "--output", brief_path, code=2)
    assert "skill_name が重複している: run-deploy" in rejected.stderr
    assert not brief_path.exists()

    audit["input_files"] = [str(claude)] * 2
    assert not validator.is_valid(audit)


def test_audit_rejects_duplicate_resolved_input(tmp_path):
    source = tmp_path / "CLAUDE.md"
    source.write_text("## 用語集\n用語の定義。\n", encoding="utf-8")
    alias = tmp_path / "alias.md"
    alias.symlink_to(source)
    out = tmp_path / "audit.json"
    for duplicate in (source, alias):
        rejected = check(MIGRATE / "audit.py", "--input", source, "--input", duplicate, "--output", out, code=1)
        assert "入力ファイルが重複している" in json.loads(rejected.stdout)["errors"][0]
        assert not out.exists()


@pytest.mark.parametrize(("kind", "field", "invalid", "condition"), [
    ("ref", "disable_model_invocation", None, "required"),
    ("ref", "disable_model_invocation", True, "const: false"),
    ("ref", "owner", "TODO_SET_OWNER", "not"),
    ("ref", "purpose_background", "TODO_SET_PURPOSE_BACKGROUND", "not"),
    ("ref", "trigger_conditions", ["一つ目", "二つ目", "三つ目"], "maxItems: 2"),
    ("run", "disable_model_invocation", None, "required"),
    ("run", "disable_model_invocation", "true", "type: boolean"),
])
def test_convert_reports_migration_schema_path(tmp_path, kind, field, invalid, condition):
    brief = {
        "skill_name": f"{kind}-example", "kind": kind, "origin_heading": "出典の見出し",
        "origin": "unknown", "rationale": "出典を確認した。", "owner": "team-migration",
        "source_url_or_path": "CLAUDE.md", "source_tier": "internal",
        "output_contract": "作業結果を返す。", "disable_model_invocation": False,
    }
    finish_brief(brief)
    validator = Draft202012Validator(json.loads(BRIEF_SCHEMA.read_text(encoding="utf-8")))
    validator.validate(brief)
    if invalid is None:
        brief.pop(field)
    else:
        brief[field] = invalid
    assert not validator.is_valid(brief)
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")
    assert f"$.{field} ({condition})" in check(RENDER, "--convert-brief", path, code=2).stderr


def test_slug_ignores_variables_and_disambiguates_equal_headings(tmp_path):
    source = tmp_path / "CLAUDE.md"
    source.write_text(
        "## {{PROJECT_ROOT}} Deploy\n配備の手順。\n"
        "## Deploy\n別環境への配備手順。\n"
        "## Migration Draft 2\n予約された名前と同じ見出しの手順。\n",
        encoding="utf-8",
    )
    out = tmp_path / "audit.json"
    cli(MIGRATE / "audit.py", "--input", source, "--output", out)
    audit = json.loads(out.read_text(encoding="utf-8"))
    assert [item["suggested_skill_name"] for item in audit["sections"]] == [
        "run-deploy", "run-migration-draft-2", "run-migration-draft-3",
    ]


def test_reviewed_section_without_name_is_reported(tmp_path):
    source = tmp_path / "CLAUDE.md"
    source.write_text("## Defaults\n全タスクの前提。\n", encoding="utf-8")
    audit_path = tmp_path / "audit.json"
    cli(MIGRATE / "audit.py", "--input", source, "--output", audit_path)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    section = audit["sections"][0]
    assert section["suggested_skill_name"] is None
    section["classification"] = "run"
    audit_path.write_text(json.dumps(audit, ensure_ascii=False), encoding="utf-8")
    result = cli(MIGRATE / "to-brief.py", "--audit-json", audit_path)
    assert result == {"briefs": [], "count": 0, "skipped": [
        {"heading": "Defaults", "classification": "run", "reason": "suggested_skill_name が未設定"},
    ]}
