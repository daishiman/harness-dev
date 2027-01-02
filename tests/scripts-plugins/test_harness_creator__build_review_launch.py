"""Runtime-neutral launch contract for the one initial draft evaluator."""
from __future__ import annotations

import importlib.util
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft7Validator


REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGIN = REPO_ROOT / "plugins/harness-creator"
RUN_BUILD = PLUGIN / "skills/run-build-skill"
SCRIPT = RUN_BUILD / "scripts/build-review-launch.py"
SCHEMA = RUN_BUILD / "schemas/review-launch-request.schema.json"
RUNTIME_CONTRACT = PLUGIN / "references/capability-build-runtime-contract.md"

CAPABILITY_KINDS = {
    "skill",
    "agent",
    "hook",
    "command",
    "plugin-composition",
    "prompt",
    "workflow",
}


def _load_module():
    spec = importlib.util.spec_from_file_location("build_review_launch", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def mod():
    return _load_module()


def _canonical_sha(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _binding(target_manifest_sha256: str = "1" * 64) -> dict:
    return {
        "target_manifest_sha256": target_manifest_sha256,
        "completion_contract_sha256": "2" * 64,
        "prompt_sha256": "3" * 64,
        "review_schema_sha256": "4" * 64,
        "review_schema_version": 2,
    }


def _gate_plan(tmp_path: Path, *, state_name: str = "state") -> dict:
    readme = tmp_path / "plugins/demo/README.md"
    composition = tmp_path / "plugins/demo/plugin-composition.yaml"
    readme.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text("demo readme\n", encoding="utf-8")
    composition.write_text("schemaVersion: 1\nname: demo\n", encoding="utf-8")
    target_manifest = [
        {"path": path.relative_to(tmp_path).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "size": path.stat().st_size}
        for path in (readme, composition)
    ]
    binding = _binding(_canonical_sha(target_manifest))
    baseline = "c" * 64
    state_path = tmp_path / state_name / f"initial-draft-review-{baseline}.json"
    presentation = {
        "schema_version": 1,
        "event_id": "artifact-presented-current-turn",
        "event_type": "artifact-presented",
        "source": "host",
        "run_id": "build-20260820-01",
        "subject": "demo-harness",
        "artifact_path": target_manifest[0]["path"],
        "artifact_sha256": target_manifest[0]["sha256"],
        "target_manifest_sha256": binding["target_manifest_sha256"],
        "contract_binding_sha256": _canonical_sha(binding),
        "usable_draft_proof_sha256": "9" * 64,
        "artifact_created_at": "2026-08-20T00:00:00Z",
        "smoke": {"status": "PASS", "mode": "parse-or-open", "exit_code": 0},
        "occurred_at": "2026-08-20T00:00:01Z",
    }
    pre_choice = {
        "schema_version": 1,
        "event_id": "pre-diagnostic-choice-current-turn",
        "event_type": "pre-diagnostic-choice",
        "source": "user",
        "run_id": "build-20260820-01",
        "subject": "demo-harness",
        "artifact_path": target_manifest[0]["path"],
        "artifact_sha256": target_manifest[0]["sha256"],
        "target_manifest_sha256": binding["target_manifest_sha256"],
        "contract_binding_sha256": _canonical_sha(binding),
        "presentation_receipt_sha256": _canonical_sha(presentation),
        "selected_level": "diagnose",
        "occurred_at": "2026-08-20T00:00:02Z",
    }
    pre_diagnostic = {
        "selected_level": "diagnose",
        "presentation_receipt_sha256": _canonical_sha(presentation),
        "choice_event_sha256": _canonical_sha(pre_choice),
        "presentation_event_id": presentation["event_id"],
        "choice_event_id": pre_choice["event_id"],
    }
    gate = {
        "schema_version": 1,
        "status": "initial-review-required",
        "subject": "demo-harness",
        "run_id": "build-20260820-01",
        "baseline_fingerprint_sha256": baseline,
        "artifact_fingerprint_sha256": baseline,
        "contract_binding": binding,
        "target_root": str(tmp_path.resolve()),
        "target_roots": [
            {"path": "plugins/demo/README.md", "kind": "file"},
            {"path": "plugins/demo/plugin-composition.yaml", "kind": "file"},
        ],
        "target_exclusions": [],
        "state_ref": str(state_path),
        "auto_promote_release": False,
        "auto_promote_exhaustive": False,
        "artifact_presentation_receipt": presentation,
        "pre_diagnostic_choice_event": pre_choice,
        "initial_review": {
            "authorized": True,
            "action": "run-once",
            "claim_id": "IRC-" + "d" * 32,
            "claimed_run_id": "build-20260820-01",
            "evaluator_id": "elegant-initial-draft-evaluator",
            "evaluator_context_limit": 1,
            "review_mode": "diagnostic-only",
            "target_edits_allowed": False,
            "target_manifest": target_manifest,
            "contract_binding": binding,
            "artifact_presentation_receipt_sha256": pre_diagnostic["presentation_receipt_sha256"],
            "pre_diagnostic_choice_event_sha256": pre_diagnostic["choice_event_sha256"],
            "pre_diagnostic_level": pre_diagnostic["selected_level"],
            "schema_ref": "schemas/initial-draft-review.schema.json",
            "prompt_ref": "prompts/R5-initial-draft-evaluate.md",
        },
        "improvement": {"authorized": False},
        "instruction": "run once",
    }
    state = {
        "schema_version": 2,
        "artifact_fingerprint_sha256": baseline,
        "subject": gate["subject"],
        "contract_binding": binding,
        "target_root": gate["target_root"],
        "target_roots": gate["target_roots"],
        "target_exclusions": gate["target_exclusions"],
        "target_manifest": target_manifest,
        "status": "claimed",
        "claim_id": gate["initial_review"]["claim_id"],
        "claimed_run_id": gate["run_id"],
        "created_at": "2026-08-20T00:00:00Z",
        "review": None,
        "review_sha256": None,
        "review_content_sha256": None,
        "decisions": {"pre_diagnostic": pre_diagnostic},
    }
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state), encoding="utf-8")
    return gate


def test_two_runtimes_share_one_strict_read_only_request(mod, tmp_path: Path):
    claude_gate = _gate_plan(tmp_path, state_name="claude")
    codex_gate = _gate_plan(tmp_path, state_name="codex")
    claude = mod.build_launch_request(claude_gate, runtime="claude-code")
    codex = mod.build_launch_request(codex_gate, runtime="codex")

    assert claude["runtime_neutral_request"] == codex["runtime_neutral_request"]
    common = claude["runtime_neutral_request"]
    assert Path(common["target_root"]) == tmp_path.resolve()
    for item in common["target_manifest"]:
        artifact = Path(common["target_root"]) / item["path"]
        assert hashlib.sha256(artifact.read_bytes()).hexdigest() == item["sha256"]
    assert common["context_policy"] == {
        "context_count": 1,
        "fresh_context": True,
        "parent_history_used": False,
    }
    assert common["tool_policy"]["mode"] == "read-only"
    assert common["tool_policy"]["allowed_tools"] == ["Read", "Glob", "Grep"]
    assert set(common["tool_policy"]["forbidden_capabilities"]) == {
        "write",
        "edit",
        "shell",
        "agent-spawn",
    }
    assert "thought_reset" not in common
    assert "required_method_ids" not in common

    assert claude["authorized"] is codex["authorized"] is True
    assert claude["launch_count"] == codex["launch_count"] == 1
    assert common["launch_request_id"] == claude["request_id"]
    assert common["idempotency_key"] == claude["idempotency_key"] == claude["request_id"]
    assert claude["runtime_adapter"] == {
        "runtime": "claude-code",
        "invocation_kind": "task",
        "entrypoint": "elegant-initial-draft-evaluator",
    }
    assert codex["runtime_adapter"] == {
        "runtime": "codex",
        "invocation_kind": "subagent",
        "entrypoint": "prompts/R5-initial-draft-evaluate.md",
    }


@pytest.mark.parametrize(
    ("runtime", "entrypoint"),
    [
        ("antigravity", "elegant-initial-draft-evaluator"),
        ("grok", "harness-creator:elegant-initial-draft-evaluator"),
    ],
)
def test_single_product_runtime_gets_the_same_request(mod, tmp_path: Path, runtime, entrypoint):
    # 利用者が Antigravity か Grok だけを入れていても、同じ request で初稿の診断を起動できる
    reference = mod.build_launch_request(_gate_plan(tmp_path, state_name="reference"), runtime="codex")
    launch = mod.build_launch_request(_gate_plan(tmp_path, state_name=runtime), runtime=runtime)

    assert launch["runtime_neutral_request"] == reference["runtime_neutral_request"]
    assert launch["runtime_adapter"] == {
        "runtime": runtime,
        "invocation_kind": "subagent",
        "entrypoint": entrypoint,
    }
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert list(Draft7Validator(schema).iter_errors(launch)) == []


def test_runtime_sets_agree_across_launcher_gate_and_schemas(mod):
    spec = importlib.util.spec_from_file_location(
        "build_improvement_gate", RUN_BUILD / "scripts/build-improvement-gate.py"
    )
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    launch_schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    review_schema = json.loads(
        (RUN_BUILD / "schemas/initial-draft-review.schema.json").read_text(encoding="utf-8")
    )
    schema_adapters = {}
    for ref in launch_schema["properties"]["runtime_adapter"]["oneOf"]:
        props = launch_schema["definitions"][ref["$ref"].rsplit("/", 1)[1]]["properties"]
        schema_adapters[props["runtime"]["const"]] = {
            "invocation_kind": props["invocation_kind"]["const"],
            "entrypoint": props["entrypoint"]["const"],
        }

    assert schema_adapters == mod.RUNTIME_ADAPTERS
    assert set(gate.REVIEW_RUNTIMES) == set(mod.RUNTIME_ADAPTERS)
    assert set(review_schema["properties"]["evaluator"]["properties"]["runtime"]["enum"]) == set(
        mod.RUNTIME_ADAPTERS
    )


def test_launcher_rejects_forged_proof_only_gate_without_presentation_and_prechoice(mod, tmp_path: Path):
    gate = _gate_plan(tmp_path)
    gate.pop("artifact_presentation_receipt")
    gate.pop("pre_diagnostic_choice_event")

    with pytest.raises(mod.LaunchError, match="artifact presentation"):
        mod.build_launch_request(gate, runtime="codex")

    assert not mod.launch_state_path(Path(gate["state_ref"])).exists()


def test_launch_request_is_schema_valid_and_sequential_replay_is_rejected(
    mod, tmp_path: Path
):
    gate = _gate_plan(tmp_path)
    first = mod.build_launch_request(gate, runtime="codex")
    with pytest.raises(mod.LaunchError, match="already consumed"):
        mod.build_launch_request(gate, runtime="codex")
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert list(Draft7Validator(schema).iter_errors(first)) == []
    launch_state = json.loads(
        mod.launch_state_path(Path(gate["state_ref"])).read_text(encoding="utf-8")
    )
    assert launch_state == {
        "claim_id": gate["initial_review"]["claim_id"],
        "artifact_fingerprint_sha256": gate["artifact_fingerprint_sha256"],
        "run_id": gate["run_id"],
        "runtime": "codex",
        "request_id": first["request_id"],
        "consumed_at": launch_state["consumed_at"],
        "lease_expires_at": launch_state["lease_expires_at"],
        "delivery_attempts": 1,
    }


def test_stale_lease_recovers_the_same_idempotency_identity(mod, tmp_path: Path):
    gate = _gate_plan(tmp_path)
    first = mod.build_launch_request(gate, runtime="codex")
    assert first["idempotency_key"] == first["request_id"]
    assert first["runtime_neutral_request"]["idempotency_key"] == first["request_id"]
    with pytest.raises(mod.LaunchError, match="lease is active"):
        mod.build_launch_request(gate, runtime="codex")

    receipt_path = mod.launch_state_path(Path(gate["state_ref"]))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["lease_expires_at"] = "2000-01-01T00:00:00Z"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(mod.LaunchError, match="same idempotency identity"):
        mod.build_launch_request(gate, runtime="claude-code")
    recovered = mod.build_launch_request(gate, runtime="codex")
    assert recovered == first
    refreshed = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert refreshed["request_id"] == first["request_id"]
    assert refreshed["delivery_attempts"] == 2
    assert refreshed["lease_expires_at"] != "2000-01-01T00:00:00Z"


def test_tampered_authoritative_state_is_rejected_without_consumption(
    mod, tmp_path: Path
):
    gate = _gate_plan(tmp_path)
    state_path = Path(gate["state_ref"])
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["claim_id"] = "IRC-" + "0" * 32
    state_path.write_text(json.dumps(state), encoding="utf-8")

    with pytest.raises(mod.LaunchError, match="does not match"):
        mod.build_launch_request(gate, runtime="claude-code")
    assert not mod.launch_state_path(state_path).exists()


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (lambda value: value.update(status="initial-review-in-progress"), "status"),
        (
            lambda value: value["initial_review"].update(authorized=False),
            "authorized",
        ),
        (
            lambda value: value["initial_review"].update(evaluator_context_limit=2),
            "exactly one",
        ),
        (
            lambda value: value["initial_review"].update(target_edits_allowed=True),
            "read-only",
        ),
        (
            lambda value: value["contract_binding"].update(review_schema_version=1),
            "version must be 2",
        ),
    ],
)
def test_gate_contract_fails_closed_before_launch(mod, tmp_path: Path, mutate, match):
    gate = _gate_plan(tmp_path)
    mutate(gate)
    with pytest.raises(mod.LaunchError, match=match):
        mod.build_launch_request(gate, runtime="codex")


def _with_intent(gate: dict, text: str = "会議メモから決定事項だけを抜き出すスキルが欲しい") -> dict:
    gate["initial_review"]["intent_anchor"] = {
        "text": text,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }
    return gate


def test_intent_anchor_is_carried_verbatim_and_bound_into_request_identity(mod, tmp_path: Path):
    """初回依頼原文は evaluator の当初目的の正本。改変なく渡り、request_id にも効く。"""
    plain = mod.build_launch_request(_gate_plan(tmp_path, state_name="plain"), runtime="codex")
    anchored_gate = _with_intent(_gate_plan(tmp_path, state_name="anchored"))
    anchored = mod.build_launch_request(anchored_gate, runtime="codex")

    assert "intent_anchor" not in plain["runtime_neutral_request"]
    assert anchored["runtime_neutral_request"]["intent_anchor"] == anchored_gate["initial_review"]["intent_anchor"]
    assert anchored["request_id"] != plain["request_id"]
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert list(Draft7Validator(schema).iter_errors(anchored)) == []


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (lambda anchor: anchor.update(sha256="0" * 64), "does not match"),
        (lambda anchor: anchor.update(summary="言い換え"), "exactly text and sha256"),
        (
            lambda anchor: anchor.update(text="", sha256=hashlib.sha256(b"").hexdigest()),
            "1-8000",
        ),
    ],
)
def test_tampered_intent_anchor_is_rejected_before_consumption(mod, tmp_path: Path, mutate, match):
    gate = _with_intent(_gate_plan(tmp_path))
    mutate(gate["initial_review"]["intent_anchor"])
    with pytest.raises(mod.LaunchError, match=match):
        mod.build_launch_request(gate, runtime="codex")
    assert not mod.launch_state_path(Path(gate["state_ref"])).exists()


def test_unsupported_runtime_fails_closed_without_writing(tmp_path: Path):
    gate_path = tmp_path / "gate.json"
    out_path = tmp_path / "launch.json"
    gate = _gate_plan(tmp_path)
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--gate-plan",
            str(gate_path),
            "--runtime",
            "other",
            "--out",
            str(out_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
    assert "unsupported runtime" in proc.stderr
    assert json.loads(proc.stdout)["authorized"] is False
    assert not out_path.exists()
    assert not Path(f"{gate['state_ref']}.launch.json").exists()


def test_cli_writes_the_same_schema_valid_request(tmp_path: Path):
    gate_path = tmp_path / "gate.json"
    out_path = tmp_path / "launch.json"
    gate_path.write_text(json.dumps(_gate_plan(tmp_path)), encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--gate-plan",
            str(gate_path),
            "--runtime",
            "claude-code",
            "--out",
            str(out_path),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert json.loads(proc.stdout) == written
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert list(Draft7Validator(schema).iter_errors(written)) == []


def test_cli_multiprocess_replay_allows_exactly_one_launch(tmp_path: Path):
    gate_path = tmp_path / "gate.json"
    gate = _gate_plan(tmp_path)
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    command = [
        sys.executable,
        str(SCRIPT),
        "--gate-plan",
        str(gate_path),
        "--runtime",
        "codex",
    ]
    processes = [
        subprocess.Popen(
            command,
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(2)
    ]
    results = [process.communicate(timeout=10) for process in processes]
    codes = [process.returncode for process in processes]
    assert sorted(codes) == [0, 2]
    payloads = [json.loads(stdout) for stdout, _ in results]
    assert sorted(payload["launch_count"] for payload in payloads) == [0, 1]
    assert sorted(payload["authorized"] for payload in payloads) == [False, True]
    assert sum("already consumed" in stderr for _, stderr in results) == 1


def test_cli_multiprocess_stale_lease_allows_one_same_identity_redelivery(mod, tmp_path: Path):
    gate_path = tmp_path / "gate.json"
    gate = _gate_plan(tmp_path)
    first = mod.build_launch_request(gate, runtime="codex")
    receipt_path = mod.launch_state_path(Path(gate["state_ref"]))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["lease_expires_at"] = "2000-01-01T00:00:00Z"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    command = [sys.executable, str(SCRIPT), "--gate-plan", str(gate_path), "--runtime", "codex"]
    processes = [
        subprocess.Popen(command, cwd=REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for _ in range(2)
    ]
    results = [process.communicate(timeout=10) for process in processes]
    assert sorted(process.returncode for process in processes) == [0, 2]
    payloads = [json.loads(stdout) for stdout, _ in results]
    authorized = next(payload for payload in payloads if payload["authorized"] is True)
    assert authorized["request_id"] == first["request_id"]
    assert authorized["idempotency_key"] == first["idempotency_key"]
    refreshed = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert refreshed["delivery_attempts"] == 2


@pytest.mark.parametrize(
    ("mutate", "match"),
    [
        (
            lambda value: value.update(baseline_fingerprint_sha256="bad"),
            "SHA-256",
        ),
        (
            lambda value: value.update(auto_promote_release=True),
            "auto promotion",
        ),
        (
            lambda value: value.update(target_root="relative-workspace"),
            "target_root must be absolute",
        ),
        (
            lambda value: value["initial_review"].update(
                evaluator_id="different-evaluator"
            ),
            "evaluator",
        ),
        (
            lambda value: value["initial_review"].update(claim_id="bad"),
            "claim",
        ),
        (
            lambda value: value["initial_review"].update(prompt_ref="other.md"),
            "prompt/schema",
        ),
        (
            lambda value: value["initial_review"]["target_manifest"].append(
                dict(value["initial_review"]["target_manifest"][0])
            ),
            "duplicate target",
        ),
    ],
)
def test_additional_tampering_is_rejected(mod, tmp_path: Path, mutate, match):
    gate = _gate_plan(tmp_path)
    mutate(gate)
    with pytest.raises(mod.LaunchError, match=match):
        mod.build_launch_request(gate, runtime="claude-code")


def test_build_stage_routes_every_kind_through_common_usable_draft_proof():
    contract = RUNTIME_CONTRACT.read_text(encoding="utf-8")
    stage = contract.split("## build stage", 1)[1].split("\n## ", 1)[0]
    draft = stage.split("1. **第1稿", 1)[1].split("\n2. ", 1)[0]
    review = stage.split("\n2. ", 1)[1].split("\n3. ", 1)[0]
    improvement = stage.split("\n3. ", 1)[1]
    schema = json.loads((RUN_BUILD / "schemas/capability-spec.schema.json").read_text(encoding="utf-8"))
    # MCP は作成仕様で直接生成する。handoff の初稿証明の対象は構築契約の 7 種別。
    assert set(schema["properties"]["kind"]["enum"]) == CAPABILITY_KINDS | {"mcp"}
    assert "`--handoff`" in stage.split("1. **第1稿", 1)[0]
    assert "artifact-presentation-receipt.schema.json" in draft
    assert "pre-diagnostic-choice-event.schema.json" in review
    assert review.index("--pre-diagnostic-choice-event") < review.index("build-review-launch.py")
    assert "現状で試すという選択では評価者も改善役も起動しない" in stage
    for kind in CAPABILITY_KINDS:
        assert kind in review
    assert "build-usable-draft-proof.py --capability-artifact <repo-relative-artifact>" in draft
    assert "validate-build-trace.py" in draft
    assert "exit 0" in draft and "valid=true" in draft and "reported kind一致" in draft
    assert "stage_gate.status=usable-draft AND handoff_ready=true" in draft
    assert "共通proofにだけ依存" in review
    assert review.index("build-improvement-gate.py") < review.index("build-review-launch.py")
    assert "同時active leaseは1つに制限" in review
    assert "同一idempotency identityで再配送" in review
    assert "完了receiptは再利用" in review
    assert "exactly-once resultは保証しない" in review
    assert "unsupported runtimeは停止" in review
    assert review.index("改善深度を聞く") < review.index("--user-choice-event")
    assert all(marker in improvement for marker in (
        "R6-bounded-improve.md", "run-build-skill-subagent", "selected_finding_ids", "max_rounds",
    ))
    assert "`現状で試す`はexecutor 0" in improvement
    assert "validate-improvement-result.py --gate-state" in improvement
    assert "release/exhaustiveは明示decisionだけ" in improvement


def test_completion_prompt_and_agent_require_observed_evidence():
    prompt = (RUN_BUILD / "prompts/R5-initial-draft-evaluate.md").read_text()
    agent = (PLUGIN / "agents/elegant-initial-draft-evaluator.md").read_text()
    assert "evidence_refs" in prompt
    assert "対象を編集せず" in agent
    assert "## 完了条件" in agent
    for text in (prompt, agent):
        assert "30思考法" not in text and "思考リセット" not in text


def test_skill_points_to_one_native_projection_and_records_approval_scope():
    text = (RUN_BUILD / "SKILL.md").read_text(encoding="utf-8")
    generation = text.split("## 生成", 1)[1].split("\n## ", 1)[0]
    assert "scripts/sync-plugin-platforms.py" in generation
    assert "`--apply` し、同じ対象で `--check`" in generation
    assert "sync-codex-agents.py" in generation
    assert "利用者の選択範囲" in text
    contract = RUNTIME_CONTRACT.read_text(encoding="utf-8")
    assert "scripts/sync-native-surfaces.py" in contract
    assert "apply と check が同一 desired-set/source-selection を共有" in contract
    assert "sync-skills-to-claude.sh --apply" not in text + contract


# --- run-level model-action budget: the evaluator is not delivered without a reservation ---

BUDGET_SCRIPT = RUN_BUILD / "scripts/validate-run-model-budget.py"
BUDGET_POLICY = PLUGIN / "skills/run-build-skill/references/convergence-policy.json"


def _budget():
    spec = importlib.util.spec_from_file_location("validate_run_model_budget_for_launch_test", BUDGET_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module, module.load_budget(BUDGET_POLICY)["total"]


def test_legacy_claim_without_reservation_is_reserved_once_across_redelivery(mod, tmp_path: Path):
    gate = _gate_plan(tmp_path)
    state_dir = Path(gate["state_ref"]).parent
    budget_mod, total = _budget()
    mod.build_launch_request(gate, runtime="codex")
    ledger = budget_mod.read_ledger(state_dir, gate["run_id"])
    assert [(e["action_id"], e["count"]) for e in ledger["entries"]] == [(gate["initial_review"]["claim_id"], 1)]

    receipt_path = mod.launch_state_path(Path(gate["state_ref"]))
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["lease_expires_at"] = "2000-01-01T00:00:00Z"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    mod.build_launch_request(gate, runtime="codex")
    assert budget_mod.ledger_consumed(budget_mod.read_ledger(state_dir, gate["run_id"])) == 1


def test_exhausted_run_budget_refuses_delivery_without_consumption(mod, tmp_path: Path):
    gate = _gate_plan(tmp_path)
    state_dir = Path(gate["state_ref"]).parent
    budget_mod, total = _budget()
    budget_mod.reserve(state_dir, gate["run_id"], action_id="prefill", component="bounded_improvement", count=total, total=total)
    with pytest.raises(mod.LaunchError, match="run model-action budget"):
        mod.build_launch_request(gate, runtime="codex")
    assert not mod.launch_state_path(Path(gate["state_ref"])).exists()


def test_cli_reports_zero_launches_when_the_run_budget_is_exhausted(tmp_path: Path):
    gate = _gate_plan(tmp_path)
    budget_mod, total = _budget()
    budget_mod.reserve(Path(gate["state_ref"]).parent, gate["run_id"], action_id="prefill", component="bounded_improvement", count=total, total=total)
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    completed = subprocess.run([sys.executable, str(SCRIPT), "--gate-plan", str(gate_path), "--runtime", "codex"], capture_output=True, text=True, check=False)
    assert completed.returncode == 2
    refusal = json.loads(completed.stdout)
    assert refusal["authorized"] is False and refusal["launch_count"] == 0
    assert "run model-action budget" in refusal["error"]


def test_verification_spend_counted_by_the_gate_also_binds_the_launcher(mod, tmp_path: Path):
    # 古い claim (予約なし) を launcher が引き受けるとき、gate が数えた検証の消費も足し込む。
    # 足さないと、台帳の外で使い切った分を launcher だけが見落として 1 context を出してしまう。
    gate = _gate_plan(tmp_path)
    _, total = _budget()
    gate["run_budget"] = {**(gate.get("run_budget") or {}), "verification_model_actions": total}
    with pytest.raises(mod.LaunchError, match="run model-action budget"):
        mod.build_launch_request(gate, runtime="codex")
    assert not mod.launch_state_path(Path(gate["state_ref"])).exists()


@pytest.mark.parametrize("value", [-1, "3", 1.5, True, None])
def test_malformed_verification_spend_is_refused_before_reserving(mod, tmp_path: Path, value):
    gate = _gate_plan(tmp_path)
    gate["run_budget"] = {"verification_model_actions": value}
    budget_mod, _ = _budget()
    with pytest.raises(mod.LaunchError, match="verification_model_actions"):
        mod.build_launch_request(gate, runtime="codex")
    assert budget_mod.read_ledger(Path(gate["state_ref"]).parent, gate["run_id"])["entries"] == []


def test_a_run_budget_that_is_not_an_object_is_refused(mod, tmp_path: Path):
    gate = _gate_plan(tmp_path)
    gate["run_budget"] = []
    with pytest.raises(mod.LaunchError, match="verification_model_actions"):
        mod.build_launch_request(gate, runtime="codex")
