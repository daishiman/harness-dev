"""単一入口の監査証拠と、八種の生成・検査契約を確かめる。"""
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
CANON = PLUGIN / "references/harness-calibration-canon.md"
AUDIT_FIXTURE = Path(__file__).with_name("fixtures") / "audit-review-replacement"
BUILD = PLUGIN / "skills/run-build-skill"
AUDIT = PLUGIN / "scripts/extract-harness-audit-evidence.py"
LINT = PLUGIN / "scripts/lint-harness-calibration.py"
RENDER = BUILD / "scripts/render-frontmatter.py"
KINDS = ("skill", "agent", "hook", "command", "plugin-composition", "prompt", "workflow", "mcp")


def run(script, *args):
    return subprocess.run(
        [sys.executable, "-S", str(script), *map(str, args)],
        capture_output=True,
        text=True,
    )


def specification(kind):
    data = {
        "name": "run-notes" if kind == "skill" else "meeting",
        "kind": kind,
        "description": "記録を読み解くときに使う。",
        "goal": "決定事項と担当者の一覧を返す。",
        "why": "引継ぎで原文を照合できるようにする。",
        "completion": ["決定事項と根拠になる原文の行が存在する。"],
        "effort": "high",
        "resources": {
            "planning_limits": {"time_seconds": 900, "token_limit": 16000},
            "hard_limits": {"time_seconds": 1200, "token_limit": 24000},
            "pace": "use_budget",
            "avoid_stopping": "未決事項を落として完了と報告する",
            "issue_report": ".harness-creator/issues/",
        },
        "verification": {"max_retries": 1},
    }
    if kind == "hook":
        data["hook"] = {"event": "Stop", "command": "python3 -m audit_fixture", "timeout_seconds": 5}
    if kind == "mcp":
        data["mcp"] = {"command": "python3", "args": ["-m", "sample_server"]}
    return data


@pytest.mark.parametrize("kind", KINDS)
def test_common_spec_generates_an_artifact_then_lints(kind, tmp_path):
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(specification(kind), ensure_ascii=False), encoding="utf-8")
    target = tmp_path / "meeting"
    result = run(RENDER, "--spec", spec, "--target-dir", target)
    assert result.returncode == 0, result.stderr
    generated = json.loads(result.stdout)["files"]
    document = next(target / filename for filename in generated if filename.endswith(".md"))
    body = document.read_text(encoding="utf-8")
    for text in ("## ゴール", "## 理由", "## 完了条件", "## 資源", "計画の上限は時間 900（秒）、トークン 16000",
                 "暴走止めの硬い上限は時間 1200（秒）、トークン 24000", "最大 1 回", ".harness-creator/issues/"):
        assert text in body
    assert "## 実行順" not in body
    assert run(LINT, target, "--fail-on", "error").returncode == 0
    checked = run(AUDIT, "check-generated", target, "--spec", spec)
    assert checked.returncode == 0, checked.stderr or checked.stdout
    assert run(RENDER, "--spec", spec, "--target-dir", target).returncode == 0


def test_order_and_boundary_keep_the_reason_and_no_clobber(tmp_path):
    data = specification("workflow")
    data["ordered_steps"] = [{"when": "候補が揃ったとき", "action": "照合を始める", "why": "途中の資料だけで判定しないため"}]
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(data), encoding="utf-8")
    target = tmp_path / "meeting"
    result = run(RENDER, "--spec", spec, "--target-dir", target)
    assert result.returncode == 0, result.stderr
    path = target / json.loads(result.stdout)["files"][0]
    assert "## 実行順" in path.read_text(encoding="utf-8")
    assert "途中の資料だけで判定しないため" in path.read_text(encoding="utf-8")
    path.write_text("手元の変更", encoding="utf-8")
    assert run(RENDER, "--spec", spec, "--target-dir", target).returncode == 2
    assert path.read_text(encoding="utf-8") == "手元の変更"
    checked = run(AUDIT, "check-generated", target, "--spec", spec)
    assert checked.returncode == 1
    assert any(check["id"] == "spec-artifact" and check["status"] == "fail"
               for check in json.loads(checked.stdout)["checks"])


def test_check_generated_marks_only_matching_spec_boundary_keep(tmp_path):
    data = specification("workflow")
    data["boundaries"] = [{
        "when": "公開済み文書を操作するとき",
        "action": "すべての操作の前に利用者の承認を求める",
        "why": "取り消せない外部への変更があるため",
    }]
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    target = tmp_path / "meeting"
    result = run(RENDER, "--spec", spec, "--target-dir", target)
    assert result.returncode == 0, result.stderr
    document = target / json.loads(result.stdout)["files"][0]
    outside = "\n\n## 補記\n\nすべての操作の前に利用者の承認を求める。\n"
    with document.open("a", encoding="utf-8") as handle:
        handle.write(outside)
    checked = run(AUDIT, "check-generated", target, "--spec", spec)
    assert checked.returncode == 0, checked.stderr or checked.stdout
    calibration = next(row for row in json.loads(checked.stdout)["checks"] if row["id"] == "harness-calibration")
    assert [f["severity"] for f in calibration["findings"] if f["rule_id"] == "HC-10"] == ["keep", "warn"]


def test_incomplete_tool_event_is_rejected_without_writes(tmp_path):
    data = specification("hook")
    data["hook"]["event"] = "PreToolUse"
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps(data), encoding="utf-8")
    target = tmp_path / "meeting"
    assert run(RENDER, "--spec", spec, "--target-dir", target).returncode == 2
    assert not target.exists()


def test_products_share_audit_and_unattended_evidence(tmp_path):
    for file, contents in {
        "CLAUDE.md": "### Phase 1: 思考リセット（必須経由）",
        "AGENTS.md": "段ごとに自己採点する。",
        ".codex/agents/demo.toml": 'developer_instructions = """\n3 SubAgent ファンアウト\n"""',
        ".codex/config.toml": 'secret = "fixture-secret-value"',
        ".agents/agents/demo.md": "毎回もう一度読み直す。",
        ".grok/agents/demo.md": "すべての操作の前に承認を求める。",
        ".grok/plugins/example/.grok-plugin/plugin.json": "{}",
        ".env": 'token="fixture-secret-value"',
    }.items():
        path = tmp_path / file
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(contents, encoding="utf-8")
    (tmp_path / "outside.md").symlink_to(tmp_path / ".env")
    report = run(AUDIT, "report-issue", tmp_path, "--task", "整理",
                 "--problem", "入力が不足", "--attempt", "同梱資料を確認")
    assert report.returncode == 0, report.stderr

    result = run(AUDIT, "inventory", tmp_path, "--scope", "all")
    assert result.returncode == 0, result.stderr
    assert "fixture-secret-value" not in result.stdout
    contents = json.loads(result.stdout)
    assert {(row["path"], row["product"]) for row in contents["surfaces"]} >= {
        ("CLAUDE.md", "claude"),
        (".codex/agents/demo.toml", "codex"),
        (".agents/agents/demo.md", "antigravity"),
        (".grok/agents/demo.md", "grok"),
        (".grok/plugins/example/.grok-plugin/plugin.json", "grok"),
    }
    assert {row["canon_id"] for row in contents["evidence"]} == {"A3", "A2", "B3", "A1", "B1", "R3"}
    assert contents["unattended_problems"][0]["problem"] == "入力が不足"
    for scope in ("prompt", "harness"):
        assert run(AUDIT, "inventory", tmp_path, "--scope", scope).returncode == 0


def test_inventory_checks_hook_paths_without_running_commands(tmp_path):
    target = tmp_path / "target"
    hooks = target / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "write marker.py").write_text(
        "from pathlib import Path\nPath(__file__).with_name('ran').touch()\n", encoding="utf-8"
    )
    (hooks / "linked.py").symlink_to(tmp_path / "outside.py")
    commands = (
        'python3 -I "hooks/write marker.py"',
        "python3 hooks/missing.py",
        'python3 "$HOOK_SCRIPTS/review.py"',
        "python3 ../outside.py",
        f"python3 {tmp_path / 'outside.py'}",
        "python3 -m hook_module",
        "python3 hooks/linked.py",
        "cd other && python3 hooks/missing.py",
    )
    config = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": c} for c in commands]}]}}
    config_source = json.dumps(config, indent=2)
    (hooks / "hooks.json").write_text(config_source, encoding="utf-8")
    result = run(AUDIT, "inventory", target)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    surface = next(row for row in report["surfaces"] if row["path"] == "hooks/hooks.json")
    command_lines = [i for i, line in enumerate(config_source.splitlines(), 1) if '"command": "python3' in line
                     or '"command": "cd ' in line]
    references = surface["hook_commands"]
    assert [ref["location"] for ref in references] == [f"hooks/hooks.json:{i}" for i in command_lines]
    assert [ref["status"] for ref in references] == ["present", "missing", *["unconfirmed"] * 6]
    assert [ref.get("script") for ref in references] == ["hooks/write marker.py", "hooks/missing.py", *[None] * 6]
    assert [row["location"] for row in report["defect_candidates"]] == [references[1]["location"]]
    assert "canon_id" not in report["defect_candidates"][0]
    assert "$HOOK_SCRIPTS" not in result.stdout and str(tmp_path / "outside.py") not in result.stdout
    assert not (hooks / "ran").exists()


def test_inventory_marks_documented_and_unconfirmed_instruction_readers(tmp_path):
    for name in ("AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "sub/AGENTS.md"):
        entry = tmp_path / name
        entry.parent.mkdir(exist_ok=True)
        entry.write_text("Return the list of decisions.\n", encoding="utf-8")
    result = run(AUDIT, "inventory", tmp_path, "--scope", "prompt")
    assert result.returncode == 0, result.stderr
    entries = {row["path"]: row for row in json.loads(result.stdout)["surfaces"]}
    assert entries["AGENTS.md"]["product"] == "shared"
    assert entries["AGENTS.md"]["readers"]["products"] == {
        "claude": "unconfirmed", "codex": "documented", "antigravity": "documented", "grok": "documented",
    }
    assert entries["CLAUDE.md"]["readers"]["products"] == {
        "claude": "documented", "codex": "unconfirmed", "antigravity": "unconfirmed", "grok": "unconfirmed",
    }
    for name in ("CLAUDE.local.md", "sub/AGENTS.md"):
        assert set(entries[name]["readers"]["products"].values()) == {"unconfirmed"}


@pytest.mark.parametrize(("manifests", "expected"), [
    ({}, set()),
    ({".claude-plugin/plugin.json": {"name": "fixture"}}, {"claude", "grok"}),
    ({".codex-plugin/plugin.json": {"name": "fixture", "hooks": "./hooks/hooks.json"}}, {"codex"}),
    ({".codex-plugin/plugin.json": {"name": "fixture", "hooks": "./hooks/hooks.json"},
      "plugin.json": {"name": "fixture", "extensions": {"com.openai": {}}}}, set()),
])
def test_inventory_checks_hook_readers_in_plugin_layout(tmp_path, manifests, expected):
    for name, data in {**manifests, "hooks/hooks.json": {"hooks": {}}}.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    result = run(AUDIT, "inventory", tmp_path, "--scope", "harness")
    assert result.returncode == 0, result.stderr
    hook = next(row for row in json.loads(result.stdout)["surfaces"] if row["path"] == "hooks/hooks.json")
    assert hook["product"] == "shared"
    assert hook["readers"]["products"] == {
        product: "documented" if product in expected else "unconfirmed"
        for product in ("claude", "codex", "antigravity", "grok")
    }


def test_audit_fixture_exercises_the_canon_replacement_rules():
    result = run(AUDIT, "inventory", AUDIT_FIXTURE)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert {row["canon_id"] for row in report["evidence"] if row["location"].startswith("AGENTS.md:")} >= {"C3", "A2"}
    mcp_tools = next(row for row in report["surfaces"] if row["path"] == "mcp/tools.json")
    assert mcp_tools["surface"] == "tool"
    assert mcp_tools["readers"]["products"] == dict.fromkeys(("claude", "codex", "antigravity", "grok"), "unconfirmed")

    canon = CANON.read_text(encoding="utf-8")
    _, anchor, tail = canon.partition("\n## 結果と差分\n")
    assert anchor
    section = tail.split("\n## ", 1)[0].splitlines()
    high = next(line for line in section if line.startswith("- **高**"))
    assert "文面の型" in high
    review = next(line for line in section if line.startswith("|") and "A2" in line)
    pace = next(line for line in section if line.startswith("|") and "R2" in line)
    order = next(line for line in section if line.startswith("|") and "B1" in line)
    assert "完了条件" in review and "R1" in pace and "目的" in order
    tool_migration = next(line for line in section if "T2" in line)
    assert "呼び出し元" in tool_migration and "範囲外" in tool_migration
    _, anchor, products = canon.partition("\n## 製品別の設定と配置\n")
    assert anchor
    products = products.split("\n## ", 1)[0]
    row = next(line for line in products.splitlines() if line.startswith("| 完了検査 |"))
    before_completion, heading, completion = products.partition("\n### 完了検査の回数と書き戻し\n")
    assert heading
    assert row in before_completion
    assert not any(line.startswith("|") for line in completion.splitlines())
    assert "未検査" in completion.strip().split("\n\n", 1)[0]
    _, _, _, codex, _, grok, _ = row.split("|")
    assert "fork_turns" in codex and "--prompt-file" in grok


@pytest.fixture
def relocated_harness(tmp_path):
    entries = {
        "src/agent.py": (
            "from anthropic import Anthropic\n"
            "ALWAYS = True\n"
            "SYSTEM = '''Re-verify your work three times before responding.'''\n"
            "client.messages.create(system=SYSTEM)\n"
        ),
        "loop.py": (
            "MAX_STEPS = 2\n"
            "# Use triage -> resolver -> qa-reviewer.\n"
            "while active:\n"
            "    dispatch_tool(tool_calls)\n"
        ),
        "tools.json": json.dumps([{
            "name": "report_issue", "description": "Record unattended failures for the operator.",
            "input_schema": {"type": "object", "properties": {"problem": {"type": "string"}}},
        }]),
        "words.txt": (
            "Read the attached input first. After every single tool call, run the quality reviewer. "
            "Return the answer to the original caller."
        ),
        "config/controls.toml": (
            "[[hooks.PostToolUse]]\n"
            'matcher = "*"\n'
            'command = "python3 qa-reviewer.py"\n'
            'instructions = "After every single tool call, grade the result."\n'
            "max_turns = 3\n"
        ),
        "config/events.json": json.dumps({"hooks": {"PostToolUse": [{
            "matcher": "*", "hooks": [{"command": "python3 review.py", "type": "command"}],
        }]}}),
        "config/servers.json": json.dumps({"mcpServers": {
            "fixture": {"command": "python3", "env": {"SECRET": "fixture-secret-value"}},
        }}),
        "src/utils.py": "def helper():\n    return 42\n",
        "format_contract.py": (
            "SYSTEM_PROMPT = 'Read the source first. Re-verify the report three times before returning the result.'\n"
        ),
    }
    for name, contents in entries.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(contents, encoding="utf-8")
    return tmp_path


def test_content_based_inventory_and_lint_with_distinct_scopes(relocated_harness):
    scopes = {}
    for scope in ("all", "prompt", "harness"):
        result = run(AUDIT, "inventory", relocated_harness, "--scope", scope)
        assert result.returncode == 0, result.stderr
        assert "fixture-secret-value" not in result.stdout
        scopes[scope] = json.loads(result.stdout)
    for scope in ("all", "harness"):
        paths = {row["path"]: row["surface"] for row in scopes[scope]["surfaces"]}
        assert paths["src/agent.py"] == paths["loop.py"] == "execution"
        assert paths["tools.json"] == "tool"
        assert paths["config/controls.toml"] == paths["config/events.json"] == "hook"
        assert paths["config/servers.json"] == "mcp"
        assert "src/utils.py" not in paths
    assert {row["path"] for row in scopes["prompt"]["surfaces"]} == {
        "src/agent.py", "format_contract.py", "tools.json", "words.txt",
    }
    assert len(scopes["harness"]["surfaces"]) < len(scopes["all"]["surfaces"])
    assert any(row["location"] == "format_contract.py:1" and row["lint_id"] == "HC-01"
               for row in scopes["prompt"]["evidence"])
    pairs = {(row["location"].split(":")[0], row["lint_id"]) for row in scopes["all"]["evidence"]}
    assert pairs >= {
        ("src/agent.py", "HC-01"), ("loop.py", "HC-06"), ("loop.py", "HC-11"),
        ("words.txt", "HC-02"), ("config/controls.toml", "HC-02"),
        ("config/controls.toml", "HC-11"), ("config/events.json", "HC-02"),
    }
    direct = run(LINT, relocated_harness, "--json")
    assert direct.returncode == 1
    assert not any("ALWAYS" in item["excerpt"] for item in json.loads(direct.stdout)["findings"])


def test_nested_kit_and_output_are_excluded_without_copying_target(relocated_harness):
    root = relocated_harness
    embedded_kit = root / "_kit/harness-creator"
    scripts = embedded_kit / "scripts"
    scripts.mkdir(parents=True)
    for script in (AUDIT, LINT):
        shutil.copy2(script, scripts / script.name)
    out = root / "audit-output"
    for path in (embedded_kit, out, root / "node_modules", root / ".git"):
        path.mkdir(parents=True, exist_ok=True)
        (path / "AGENTS.md").write_text("Think step by step using a scratchpad.", encoding="utf-8")
    result = run(scripts / AUDIT.name, "inventory", root, "--out", out)
    assert result.returncode == 0, result.stderr
    saved = out / "inventory.json"
    payload = json.loads(saved.read_text(encoding="utf-8"))
    assert json.loads(result.stdout) == {
        "path": str(saved),
        "surface_count": len(payload["surfaces"]),
        "evidence_count": len(payload["evidence"]),
        "defect_candidate_count": len(payload["defect_candidates"]),
        "problem_reporting": {"status": payload["problem_reporting"]["status"]},
    }
    assert payload["premises"]["excluded_paths"] == ["_kit/harness-creator", "audit-output"]
    assert not (scripts / "__pycache__").exists()
    assert not any(row["path"].startswith(("_kit/", "audit-output/", "node_modules/", ".git/"))
                   for row in payload["surfaces"])
    direct = run(scripts / LINT.name, root, "--exclude-output", out, "--json")
    assert direct.returncode == 1
    assert not any(row["path"].startswith(("_kit/", "audit-output/", "node_modules/", ".git/"))
                   for row in json.loads(direct.stdout)["findings"])


def test_report_status_distinguishes_empty_and_missing_and_accepts_external_output(tmp_path):
    target, output = tmp_path / "target", tmp_path / "output"
    target.mkdir()
    baseline = json.loads(run(AUDIT, "inventory", target).stdout)
    assert baseline["problem_reporting"]["status"] == "missing-directory"
    assert "recommendation" in baseline["problem_reporting"]
    (target / "issues").mkdir()
    empty = json.loads(run(AUDIT, "inventory", target).stdout)
    assert empty["problem_reporting"]["status"] == "empty-directory"
    log = target / "runtime-errors.log"
    log.write_text("ERROR: raw logs stay in the target\n", encoding="utf-8")
    result = run(AUDIT, "report-issue", target, "--out", output, "--task", "Gather notes",
                 "--problem", "Source unavailable", "--attempt", "Checked input")
    assert result.returncode == 0, result.stderr
    assert not (target / ".harness-creator").exists()
    assert Path(json.loads(result.stdout)["path"]).is_relative_to(output)
    result = run(AUDIT, "inventory", target, "--out", output)
    assert result.returncode == 0, result.stderr
    saved = (output / "inventory.json").read_text(encoding="utf-8")
    payload = json.loads(saved)
    assert json.loads(result.stdout)["problem_reporting"] == {"status": "records-present"}
    assert payload["problem_reporting"]["status"] == "records-present"
    assert {item["problem"] for item in payload["unattended_problems"]} == {"問題を示す記録", "Source unavailable"}
    assert "raw logs" not in result.stdout and "raw logs" not in saved


def test_inventory_finds_fixed_orders_budgets_and_wildcard_reviews(tmp_path):
    (tmp_path / "AGENTS.md").write_text(
        "Follow these 12 steps in exactly this order for every ticket:\n"
        + "".join(f"{number}. Handle the ticket.\n" for number in range(1, 13))
        + "\nFor irreversible writes, follow these 3 steps in this order: request approval, review it, then write.\n",
        encoding="utf-8",
    )
    (tmp_path / "loop.py").write_text(
        "TOKEN_BUDGET = 6000\n"
        "max_turns: int = 10\n"
        "budget_output = 2000\n"
        "step_limit = 4\n"
        "planning_token_limit = 6000\n"
        "if step < step_limit:\n"
        "    request(max_output_tokens=min(budget_output, 1000))\n"
        "for _ in range(max_turns):\n"
        "    print(f'Remaining: {planning_token_limit - used}')\n",
        encoding="utf-8",
    )
    (tmp_path / "hooks").mkdir()
    (tmp_path / "hooks/hooks.json").write_text(json.dumps({"hooks": {"PostToolUse": [{
        "matcher": "*", "hooks": [{"type": "command", "command": "python3 review_every_call.py"}],
    }]}}), encoding="utf-8")
    result = run(AUDIT, "inventory", tmp_path)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    evidence = report["evidence"]
    assert all("confidence" not in row for row in evidence)
    assert datetime.fromisoformat(report["date"]).utcoffset() is not None
    assert report["premises"]["auditor"]["effort"] == "未確認"
    assert [(row["location"], row["severity"]) for row in evidence if row["lint_id"] == "HC-04"] == [
        ("AGENTS.md:1", "warn"), ("AGENTS.md:2", "warn"), ("AGENTS.md:15", "keep"),
    ]
    budgets = {row["excerpt"]: row["pattern"] for row in evidence if row["lint_id"] == "HC-11"}
    assert "定義のみ" in budgets["TOKEN_BUDGET = 6000"]
    assert "執行箇所なし" in budgets["planning_token_limit = 6000"]
    assert all("執行候補" in budgets[key] for key in ("max_turns = 10", "budget_output = 2000", "step_limit = 4"))
    assert [(row["location"], row["severity"]) for row in evidence if row["lint_id"] == "HC-02"] == [
        ("hooks/hooks.json:1", "error"),
    ]


def test_inventory_names_disallowed_outputs_and_accepts_a_target_subdirectory(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    for output in (target, tmp_path, PLUGIN / "must-not-create"):
        result = run(AUDIT, "inventory", target, "--out", output)
        assert result.returncode == 2
        assert all(value in result.stderr for value in ("対象のルートそのもの", "キット内", "対象を含む親"))
    result = run(AUDIT, "inventory", target, "--out", target / "out")
    assert result.returncode == 0, result.stderr
    assert json.loads((target / "out/inventory.json").read_text(encoding="utf-8"))["premises"]["excluded_paths"] == ["out"]


def test_compare_preserves_unknown_cost_and_rejects_incomparable_runs(tmp_path):
    before = {
        "cases": ["実タスク01"], "model": "実行モデル", "effort": "high",
        "settings": "同じ条件", "length": "production", "grading": "同じ基準", "currency": "JPY",
        "score": 0.8, "cost_per_completed": 45.0,
    }
    before_file = tmp_path / "before.json"
    after_file = tmp_path / "after.json"
    before_file.write_text(json.dumps(before), encoding="utf-8")
    after_file.write_text(json.dumps({**before, "cost_per_completed": None}), encoding="utf-8")
    result = run(AUDIT, "compare", before_file, after_file, "--changed", "component")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["missing_for_judgment"] == ["cost_per_completed"]
    after_file.write_text(json.dumps({**before, "length": "short"}), encoding="utf-8")
    assert run(AUDIT, "compare", before_file, after_file, "--changed", "component").returncode == 2
