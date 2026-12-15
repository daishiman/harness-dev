from __future__ import annotations

import copy
import hashlib
import json
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock


PLUGIN = Path(__file__).resolve().parents[1]
SCRIPT = PLUGIN / "scripts" / "register-package.py"
sys.path.insert(0, str(SCRIPT.parent))
SPEC = importlib.util.spec_from_file_location("dev_graph_register_package", SCRIPT)
assert SPEC and SPEC.loader
RP = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RP
SPEC.loader.exec_module(RP)
PHASES = [f"P{i:02d}" for i in range(1, 14)]
DIGEST = "sha256:" + "a" * 64
HEX_DIGEST = "a" * 64
NOW = "2026-07-13T00:00:00Z"
# The package sits at the repo root, so each spec path is the same relative to the package and to the repo.
SPEC_PATHS = [
    "task-specs/phase-01-requirements.md", "task-specs/phase-02-architecture.md",
    "task-specs/phase-03-design-review.md", "task-specs/phase-04-test-design.md",
    "task-specs/phase-05-implementation.md", "task-specs/phase-06-test-run.md",
    "task-specs/phase-07-acceptance.md", "task-specs/phase-08-refactoring-migration.md",
    "task-specs/phase-09-quality-assurance.md", "task-specs/phase-10-final-review.md",
    "task-specs/phase-11-evidence.md", "task-specs/phase-12-documentation-operations.md",
    "task-specs/phase-13-release-deploy.md",
]


def feature_node() -> dict:
    return {
        "graph_node_id": "feature-1", "artifact_kind": "feature", "artifact_subtypes": [],
        "title": "Feature", "project_id": "project", "domain": "system", "status": "active",
        "owners": ["team"], "tags": [], "priority": None, "start_date": None, "target_date": None,
        "iteration": None, "created_at": NOW, "updated_at": NOW, "depends_on": [], "related_nodes": [],
        "resource_scope": [], "parent_feature": None, "feature_package_id": None, "phase_ref": None,
        "file_path": "features/feature-1.md", "template_id": "feature", "template_version": "1.0.0",
        "confirmation_status": "confirmed", "evaluation_status": "pass",
        "confirmation_evidence": {"evaluator": "reviewer", "evidence_ref": "evidence/feature.json", "evaluated_digest": HEX_DIGEST},
        "source_lineage": {"origin_kind": "manual", "source_plugin": None, "source_path": None,
                           "source_version": None, "source_digest": None, "imported_at": None},
        "classification_confidence": 1.0, "classification_reason": "explicit fixture", "classification_candidates": [],
        "github_publication": {"mode": "local_only", "project_aliases": [], "labels": [], "milestone": None},
        "issue_linkage": None, "tracker_binding": "none", "beads_linkage": None,
        "github_project_linkages": [], "pull_request_linkages": [], "execution_contexts": [],
        "completion_evidence": {"policy": "linked_pr_merged_all", "status": "in_progress", "source": None,
                                "completed_at": None, "reconciled_at": None, "evidence_refs": []},
        "implementation_readiness": {"status": "complete", "missing_sections": [], "checked_at": NOW},
        "purpose": "Deliver the feature", "goal": "Complete it", "scope_in": ["system"],
        "scope_out": ["unrelated"], "acceptance": ["accepted"], "architecture_refs": ["architecture/system.md"],
    }


def task_node(index: int) -> dict:
    phase = PHASES[index]
    node_id = f"task-{phase}"
    return {
        "graph_node_id": node_id, "artifact_kind": "task", "artifact_subtypes": [], "title": phase,
        "project_id": "project", "domain": "system", "status": "active", "owners": ["team"], "tags": [],
        "priority": None, "start_date": None, "target_date": None, "iteration": None,
        "created_at": NOW, "updated_at": NOW, "depends_on": [] if index == 0 else [f"task-{PHASES[index - 1]}"],
        "related_nodes": [], "resource_scope": [], "parent_feature": "feature-1",
        "feature_package_id": "feature-package/demo", "phase_ref": phase,
        "file_path": f"tasks/feature-1/{phase.lower()}.md", "template_id": "task", "template_version": "1.0.0",
        "confirmation_status": "confirmed", "evaluation_status": "pass",
        "confirmation_evidence": {"evaluator": "system-dev-plan-evaluator", "evidence_ref": "plan-findings.json",
                                  "evaluated_digest": HEX_DIGEST},
        "source_lineage": {"origin_kind": "system-dev-planner", "source_plugin": "system-dev-planner",
                           "source_path": SPEC_PATHS[index], "source_version": "0.1.0",
                           "source_digest": HEX_DIGEST, "imported_at": NOW},
        "classification_confidence": 1.0, "classification_reason": "exact phase", "classification_candidates": [],
        "github_publication": {"mode": "local_only", "project_aliases": [], "labels": [], "milestone": None},
        "issue_linkage": None, "tracker_binding": "repo-config-default", "beads_linkage": None,
        "github_project_linkages": [], "pull_request_linkages": [], "execution_contexts": [],
        "completion_evidence": {"policy": "linked_pr_merged_all", "status": "in_progress", "source": None,
                                "completed_at": None, "reconciled_at": None, "evidence_refs": []},
        "implementation_readiness": {"status": "complete", "missing_sections": [], "checked_at": NOW},
    }


class RegisterPackageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.package = self.root / "feature-package.json"
        self.registration = self.root / "dev-graph-registration.json"
        self.promotion = self.root / "atomic-promotion-receipt.json"
        self.output = self.root / "graph.json"
        self.receipt = self.root / "registration-receipt.json"
        nodes = [task_node(i) for i in range(13)]
        self.write(self.package, {
            "schema_version": "1.0.0", "feature_package_id": "feature-package/demo",
            "parent_feature": "feature-1", "source_feature_digest": "sha256:" + "b" * 64,
            "task_count": 13, "phase_refs": PHASES,
            "task_spec_paths": SPEC_PATHS,
            "task_node_ids": [node["graph_node_id"] for node in nodes],
        })
        self.write(self.registration, {
            "schema_version": "1.0.0", "source_digest": DIGEST,
            "promotion_receipt": self.promotion.name, "feature_package_id": "feature-package/demo",
            "parent_feature": "feature-1", "expected_count": 13, "phase_refs": PHASES,
            "binding_intents": {node["graph_node_id"]: "auto" for node in nodes}, "nodes": nodes,
        })
        self.write(self.promotion, {
            "schema_version": "1.0.0", "status": "promoted", "published_digest": DIGEST,
            "registration_manifest": self.registration.name,
        })
        self.write(self.output, {"schema_version": "1.0.0", "graph_revision": 4, "nodes": [feature_node()]})
        # The repo config is the only source of the tracker mode; a flag can restate it but never stand in for it.
        self.config = self.root / ".dev-graph" / "config.json"
        self.config.parent.mkdir()
        self.write(self.config, {"execution_tracker": {"mode": "beads"}})
        self.tracker: tuple[str, ...] = ()
        # register writes each member's artifact from its planner spec, so the published specs must exist.
        (self.root / "task-specs").mkdir()
        for index, spec in enumerate(SPEC_PATHS):
            (self.root / spec).write_text(f"# {PHASES[index]}\n\nplanner spec body\n", encoding="utf-8")

    def fail_graph_restore(self):
        """atomic_bytes that fails only for the graph, so the member artifacts still write and undo for real."""
        real = RP.atomic_bytes

        def fake(path, data, **kwargs):
            if Path(path).resolve() == self.output.resolve():
                raise OSError("restore disk failure")
            return real(path, data, **kwargs)
        return mock.patch.object(RP, "atomic_bytes", side_effect=fake)

    def artifacts(self) -> list[Path]:
        return sorted((self.root / "tasks").rglob("*.md")) if (self.root / "tasks").exists() else []

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def write(path: Path, value: dict) -> None:
        path.write_text(json.dumps(value), encoding="utf-8")

    def invoke(self, *extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([
            sys.executable, str(SCRIPT), "register", "--repo-root", str(self.root),
            "--package", self.package.name, "--graph", self.registration.name,
            "--output", self.output.name, "--receipt", self.receipt.name, *self.tracker, *extra,
        ], text=True, capture_output=True, check=False)

    def args(self, *extra: str):
        return RP._parser().parse_args([
            "register", "--repo-root", str(self.root), "--package", self.package.name,
            "--graph", self.registration.name, "--output", self.output.name,
            "--receipt", self.receipt.name, *self.tracker, *extra,
        ])

    def test_registers_exact_13_atomically_and_is_idempotent(self) -> None:
        first = self.invoke()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        graph = json.loads(self.output.read_text())
        self.assertEqual(len(graph["nodes"]), 14)
        self.assertEqual(graph["graph_revision"], 5)
        self.assertEqual({n["tracker_binding"] for n in graph["nodes"][1:]}, {"beads"})
        receipt_before = self.receipt.read_bytes()
        second = self.invoke()
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertTrue(json.loads(second.stdout)["idempotent"])
        self.assertEqual(self.receipt.read_bytes(), receipt_before)

    def test_projects_execution_context_through_c02_consumer(self) -> None:
        context = {
            "worktree_id": "wt_" + "1" * 16,
            "branch": "devgraph/feature-1",
            "base_branch": "main",
            "head_sha": "1" * 40,
            "state": "claimed",
            "lease_acquired_at": NOW,
            "last_seen_at": NOW,
            "released_at": None,
        }
        completed = subprocess.run([
            sys.executable, str(SCRIPT), "execution-context", "--repo-root", str(self.root),
            "--graph", self.output.name, "--graph-node-id", "feature-1",
            "--context-json", json.dumps(context),
        ], text=True, capture_output=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        receipt = json.loads(completed.stdout)
        self.assertEqual(receipt["owner"], "C02/run-dev-graph-node")
        self.assertEqual(receipt["status"], "applied")
        graph = json.loads(self.output.read_text())
        self.assertEqual(graph["graph_revision"], 5)
        self.assertEqual(graph["nodes"][0]["execution_contexts"], [context])
        self.assertEqual(receipt["graph_sha256_after"], hashlib.sha256(self.output.read_bytes()).hexdigest())

        before = self.output.read_bytes()
        repeated = subprocess.run([
            sys.executable, str(SCRIPT), "execution-context", "--repo-root", str(self.root),
            "--graph", self.output.name, "--graph-node-id", "feature-1",
            "--context-json", json.dumps(context),
        ], text=True, capture_output=True, check=False)
        self.assertEqual(repeated.returncode, 0, repeated.stdout + repeated.stderr)
        repeated_receipt = json.loads(repeated.stdout)
        self.assertTrue(repeated_receipt["idempotent"])
        self.assertEqual(repeated_receipt["write_count"], 0)
        self.assertEqual(self.output.read_bytes(), before)

    def test_dry_run_writes_nothing(self) -> None:
        before = json.loads(self.output.read_text())
        result = self.invoke("--dry-run")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(self.output.read_text()), before)
        self.assertFalse(self.receipt.exists())
        self.assertEqual(json.loads(result.stdout)["write_count"], 0)

    def test_rejects_partial_registration(self) -> None:
        graph = json.loads(self.output.read_text())
        graph["nodes"].append(task_node(0))
        self.write(self.output, graph)
        before = self.output.read_bytes()
        result = self.invoke()
        self.assertEqual(result.returncode, 2)
        self.assertIn("partial registration", result.stdout)
        self.assertEqual(self.output.read_bytes(), before)

    def test_rejects_conflicting_duplicate_registration(self) -> None:
        first = self.invoke()
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        graph = json.loads(self.output.read_text())
        graph["nodes"][1]["title"] = "conflicting duplicate"
        self.write(self.output, graph)
        result = self.invoke()
        self.assertEqual(result.returncode, 2)
        self.assertIn("different content", result.stdout)

    def test_rejects_digest_mismatch(self) -> None:
        promotion = json.loads(self.promotion.read_text())
        promotion["published_digest"] = "sha256:" + "c" * 64
        self.write(self.promotion, promotion)
        result = self.invoke()
        self.assertEqual(result.returncode, 2)
        self.assertIn("digest mismatch", result.stdout)
        self.assertFalse(self.receipt.exists())

    def test_canonical_registration_checks_published_bytes_before_writing(self) -> None:
        extra = ["workstream-inventory.json", "task-graph.json", "system-build-handoff.json"]
        for path in extra:
            self.write(self.root / path, {})
        contents = {path: (self.root / path).read_bytes() for path in [self.package.name, *extra, *SPEC_PATHS]}
        payload = b"".join(path.encode() + b"\0" + contents[path] + b"\0" for path in sorted(contents))
        digest = hashlib.sha256(payload).hexdigest()
        files = {name: hashlib.sha256(content).hexdigest() for name, content in contents.items()}
        manifest = self.root / "staging-manifest.json"
        self.write(manifest, {"files": files})
        promotion = json.loads(self.promotion.read_text())
        registration = json.loads(self.registration.read_text())
        self.write(self.promotion, {**promotion, "generation_id": "example", "published_digest": "sha256:" + digest})
        registration["source_digest"] = "sha256:" + digest
        for node in registration["nodes"]:
            node["source_lineage"]["source_digest"] = digest
        self.write(self.registration, registration)

        before = self.output.read_bytes()
        spec = SPEC_PATHS[0]
        changed = contents[spec] + b"changed after promotion\n"
        (self.root / spec).write_bytes(changed)
        result = self.invoke()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("input digest mismatch", result.stdout)
        self.assertEqual(self.output.read_bytes(), before)
        self.assertFalse(self.receipt.exists())

        self.write(manifest, {"files": {**files, spec: hashlib.sha256(changed).hexdigest()}})
        result = self.invoke()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("generation digest does not match", result.stdout)
        self.assertEqual(self.output.read_bytes(), before)

        (self.root / spec).write_bytes(contents[spec])
        self.write(manifest, {"files": files})
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["applied_count"], 13)

    def test_rejects_non_forward_dependency(self) -> None:
        registration = json.loads(self.registration.read_text())
        registration["nodes"][0]["depends_on"] = ["task-P02"]
        self.write(self.registration, registration)
        result = self.invoke()
        self.assertEqual(result.returncode, 2)
        self.assertIn("non-forward", result.stdout)

    def test_preflight_rejects_upstream_version_drift(self) -> None:
        result = subprocess.run([
            sys.executable, str(SCRIPT), "preflight", "--required-version", "9.9.9",
        ], text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("version mismatch", result.stdout)

    def test_preflight_accepts_current_upstream_contract(self) -> None:
        result = subprocess.run([
            sys.executable, str(SCRIPT), "preflight",
        ], text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["valid"])


class RegisterPackageInProcessCoverageTest(RegisterPackageTest):
    """Exercise internal fail-closed branches under coverage.py in this process."""

    def test_in_process_register_dry_run_commit_and_idempotency(self) -> None:
        preview = RP._register(self.args("--dry-run"))
        self.assertTrue(preview["dry_run"])
        first = RP._register(self.args())
        self.assertEqual(first["applied_count"], 13)
        self.assertEqual(first["graph_digest_after"], RP._canonical_digest(json.loads(self.output.read_text())))
        second = RP._register(self.args())
        self.assertTrue(second["idempotent"])

    @staticmethod
    def execution_context(*, worktree: str = "1", state: str = "claimed", seen: str = NOW) -> dict:
        return {
            "worktree_id": "wt_" + worktree * 16,
            "branch": "devgraph/feature-1", "base_branch": "main", "head_sha": "1" * 40,
            "state": state, "lease_acquired_at": NOW, "last_seen_at": seen, "released_at": None,
        }

    def execution_args(self, context, *extra: str):
        raw = context if isinstance(context, str) else json.dumps(context)
        return RP._parser().parse_args([
            "execution-context", "--repo-root", str(self.root), "--graph", self.output.name,
            "--graph-node-id", "feature-1", "--context-json", raw, *extra,
        ])

    def test_execution_context_preview_apply_replace_and_idempotent_noop(self) -> None:
        context = self.execution_context()
        before = self.output.read_bytes()
        preview = RP._project_execution_context(self.execution_args(context, "--dry-run"))
        self.assertEqual((preview["status"], preview["write_count"], preview["graph_revision_after"]), ("preview", 0, 5))
        self.assertEqual(self.output.read_bytes(), before)

        applied = RP._project_execution_context(self.execution_args(context))
        self.assertEqual((applied["status"], applied["write_count"], applied["graph_revision_after"]), ("applied", 1, 5))
        self.assertEqual(applied["graph_sha256_after"], hashlib.sha256(self.output.read_bytes()).hexdigest())
        after = self.output.read_bytes()
        repeated = RP._project_execution_context(self.execution_args(context))
        self.assertTrue(repeated["idempotent"])
        self.assertEqual(repeated["write_count"], 0)
        self.assertEqual(self.output.read_bytes(), after)

        changed = self.execution_context(state="in_progress", seen="2026-07-13T00:01:00Z")
        replaced = RP._project_execution_context(self.execution_args(changed))
        self.assertFalse(replaced["idempotent"])
        graph = json.loads(self.output.read_text())
        self.assertEqual(graph["graph_revision"], 6)
        self.assertEqual(graph["nodes"][0]["execution_contexts"], [changed])

    def test_execution_context_rejects_invalid_context_graph_and_target(self) -> None:
        context = self.execution_context()
        with self.assertRaisesRegex(RP.ContractError, "invalid JSON"):
            RP._project_execution_context(self.execution_args("{"))
        with self.assertRaisesRegex(RP.ContractError, "must be an object"):
            RP._project_execution_context(self.execution_args("[]"))
        invalid = dict(context); invalid.pop("last_seen_at")
        with self.assertRaisesRegex(RP.ContractError, "missing required property"):
            RP._project_execution_context(self.execution_args(invalid))

        self.write(self.output, {"schema_version": "1.0.0", "graph_revision": 4, "nodes": "invalid"})
        with self.assertRaisesRegex(RP.ContractError, "must contain nodes array"):
            RP._project_execution_context(self.execution_args(context, "--dry-run"))
        self.write(self.output, {"schema_version": "1.0.0", "graph_revision": 4, "nodes": [feature_node()]})
        missing = self.execution_args(context, "--dry-run"); missing.graph_node_id = "missing"
        with self.assertRaisesRegex(RP.ContractError, "exactly one"):
            RP._project_execution_context(missing)
        node = feature_node(); node["execution_contexts"] = {}
        self.write(self.output, {"schema_version": "1.0.0", "graph_revision": 4, "nodes": [node]})
        with self.assertRaisesRegex(RP.ContractError, "must be an array"):
            RP._project_execution_context(self.execution_args(context, "--dry-run"))

    def test_execution_context_single_writer_rejects_contention(self) -> None:
        args = self.execution_args(self.execution_context())
        with RP._single_writer(self.output):
            with self.assertRaisesRegex(RP.ContractError, "already active"):
                RP._project_execution_context(args)

    def test_idempotent_registration_rejects_conflicting_immutable_receipt(self) -> None:
        RP._register(self.args())
        receipt = json.loads(self.receipt.read_text())
        receipt["node_ids"] = list(reversed(receipt["node_ids"]))
        self.write(self.receipt, receipt)
        with self.assertRaisesRegex(RP.ContractError, "immutable receipt conflicts"):
            RP._register(self.args())

    def test_in_process_atomic_receipt_failure_rolls_graph_back(self) -> None:
        before = json.loads(self.output.read_text())
        with mock.patch.object(RP, "_atomic_create_json", side_effect=OSError("receipt disk failure")):
            with self.assertRaisesRegex(OSError, "receipt disk failure"):
                RP._register(self.args())
        self.assertEqual(json.loads(self.output.read_text()), before)
        self.assertFalse(self.receipt.exists())

    def test_receipt_failure_restores_the_original_graph_bytes_not_a_canonical_rewrite(self) -> None:
        self.output.write_text(json.dumps(json.loads(self.output.read_text()), indent=4) + "\n\n", encoding="utf-8")
        before = self.output.read_bytes()
        with mock.patch.object(RP, "_atomic_create_json", side_effect=OSError("receipt disk failure")):
            with self.assertRaisesRegex(OSError, "receipt disk failure"):
                RP._register(self.args())
        self.assertEqual(self.output.read_bytes(), before)
        self.assertFalse(self.receipt.exists())

    def test_receipt_and_restore_failures_are_both_reported(self) -> None:
        before = self.output.read_bytes()
        with mock.patch.object(RP, "_atomic_create_json", side_effect=OSError("receipt disk failure")), \
                self.fail_graph_restore():
            with self.assertRaises(RP.RollbackIncompleteError) as caught:
                RP._register(self.args())
        message = str(caught.exception)
        self.assertIn("receipt disk failure", message)
        self.assertIn("restore disk failure", message)
        self.assertIsInstance(caught.exception.__cause__, OSError)
        self.assertEqual(caught.exception.findings, [{
            "node": self.output.name, "code": "rollback_failed",
            "detail": f"restore sha256 {hashlib.sha256(before).hexdigest()}: restore disk failure",
        }])
        # The graph keeps the new nodes without a receipt, which is why the count is not reported as 0.
        self.assertEqual(len(json.loads(self.output.read_text())["nodes"]), 14)
        self.assertFalse(self.receipt.exists())

    def test_main_reports_incomplete_rollback_with_unknown_counts(self) -> None:
        output = io.StringIO()
        with mock.patch.object(RP, "_atomic_create_json", side_effect=OSError("receipt disk failure")), \
                self.fail_graph_restore(), redirect_stdout(output):
            code = RP.main(["register", "--repo-root", str(self.root), "--package", self.package.name,
                            "--graph", self.registration.name, "--output", self.output.name,
                            "--receipt", self.receipt.name])
        self.assertEqual(code, 2)
        report = json.loads(output.getvalue())
        self.assertEqual(report["code"], "rollback_incomplete")
        self.assertIsNone(report["applied_count"])
        self.assertIsNone(report["write_count"])
        self.assertIn("receipt disk failure", report["error"])
        self.assertIn("restore disk failure", report["error"])
        self.assertEqual([finding["node"] for finding in report["findings"]], [self.output.name])

    def test_main_reports_restored_receipt_failure_as_zero_applied(self) -> None:
        before = self.output.read_bytes()
        output = io.StringIO()
        with mock.patch.object(RP, "_atomic_create_json", side_effect=OSError("receipt disk failure")), \
                redirect_stdout(output):
            code = RP.main(["register", "--repo-root", str(self.root), "--package", self.package.name,
                            "--graph", self.registration.name, "--output", self.output.name,
                            "--receipt", self.receipt.name])
        self.assertEqual(code, 2)
        report = json.loads(output.getvalue())
        self.assertEqual(report, {"valid": False, "error": "receipt disk failure", "applied_count": 0})
        self.assertEqual(self.output.read_bytes(), before)

    def test_in_process_lock_contention_is_fail_closed(self) -> None:
        lock_path = self.output.with_name(f".{self.output.name}.register.lock")
        with lock_path.open("a+") as stream:
            RP.fcntl.flock(stream.fileno(), RP.fcntl.LOCK_EX | RP.fcntl.LOCK_NB)
            with self.assertRaisesRegex(RP.ContractError, "already active"):
                RP._register(self.args())

    def test_in_process_contract_and_binding_failures(self) -> None:
        package = json.loads(self.package.read_text())
        registration = json.loads(self.registration.read_text())
        node_schema = json.loads((PLUGIN / "schemas" / "graph-node.schema.json").read_text())
        registration["nodes"][0]["source_lineage"]["source_digest"] = "b" * 64
        with self.assertRaisesRegex(RP.ContractError, "lineage digest mismatch"):
            RP._validate_registration(registration, package, node_schema)
        nodes = [task_node(i) for i in range(13)]
        intents = {node["graph_node_id"]: "auto" for node in nodes}
        with self.assertRaisesRegex(RP.ContractError, "both requires"):
            RP._resolved_nodes(nodes, intents, "both", node_schema)
        intents[nodes[0]["graph_node_id"]] = "github"
        with self.assertRaisesRegex(RP.ContractError, "not allowed"):
            RP._resolved_nodes(nodes, intents, "beads", node_schema)

    def test_tracker_mode_comes_from_repo_config_and_a_contradicting_flag_is_rejected(self) -> None:
        config = self.config
        before = self.output.read_bytes()
        config.unlink()
        # Without the config a flag alone must not decide the mode: cwd or a mistyped --config would split from C24.
        for extra in ((), ("--tracker-mode", "beads")):
            result = self.invoke("--dry-run", *extra)
            self.assertEqual(result.returncode, 2, extra)
            self.assertIn("repo config is not found", result.stdout)
            self.assertEqual(json.loads(result.stdout)["applied_count"], 0)
        for raw in ({}, {"execution_tracker": {}}, {"execution_tracker": {"mode": "none"}}):
            self.write(config, raw)
            result = self.invoke("--dry-run")
            self.assertEqual(result.returncode, 2, raw)
            self.assertIn("tracker mode is unknown", result.stdout)
        self.write(config, {"execution_tracker": {"mode": "both"}})
        result = self.invoke("--dry-run")
        self.assertEqual(result.returncode, 2)
        self.assertIn("both requires an explicit binding intent", result.stdout + result.stderr)
        self.write(config, {"execution_tracker": {"mode": "beads"}})
        for flag in ("github", "both"):
            result = self.invoke("--dry-run", "--tracker-mode", flag)
            self.assertEqual(result.returncode, 2, flag)
            self.assertIn(f"--tracker-mode {flag} contradicts execution_tracker.mode beads", result.stdout + result.stderr)
        # none is a binding intent, not a tracker mode (repo-config schema enum is beads/github/both).
        result = self.invoke("--dry-run", "--tracker-mode", "none")
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)
        self.assertFalse(self.receipt.exists())
        self.assertEqual(self.output.read_bytes(), before)
        for extra in ((), ("--tracker-mode", "beads")):
            result = self.invoke(*extra)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        graph = json.loads(self.output.read_text())
        self.assertEqual({n["tracker_binding"] for n in graph["nodes"][1:]}, {"beads"})

    def test_out3_injected_packages_are_rejected_without_any_write(self) -> None:
        """OUT3: exact-13 の崩れた package はどれも exit 2・applied_count=0 で、graph と receipt に触れない。"""
        def drop(nodes: list) -> None:
            del nodes[-1]

        def extra(nodes: list) -> None:
            nodes.append({**task_node(12), "graph_node_id": "task-P14", "phase_ref": "P14"})

        def missing_phase(nodes: list) -> None:
            nodes[5]["phase_ref"] = None

        def duplicate_phase(nodes: list) -> None:
            nodes[5]["phase_ref"] = "P05"

        def swapped(nodes: list) -> None:
            nodes[3], nodes[4] = nodes[4], nodes[3]

        def mixed_parent(nodes: list) -> None:
            nodes[3]["parent_feature"] = "feature-2"

        def mixed_package(nodes: list) -> None:
            nodes[3]["feature_package_id"] = "feature-package/other"

        def cross_feature(nodes: list) -> None:
            nodes[3]["depends_on"] = ["task-other-P01"]

        cases = {
            "12 tasks": (drop, "exactly 13 objects"), "14 tasks": (extra, "exactly 13 objects"),
            "phase missing": (missing_phase, "phase exact-set mismatch"),
            "phase duplicated": (duplicate_phase, "phase exact-set mismatch"),
            "phase order swapped": (swapped, "phase exact-set mismatch"),
            "mixed parent": (mixed_parent, "mixed parent/package"),
            "mixed package": (mixed_package, "mixed parent/package"),
            "cross-feature edge": (cross_feature, "cross-package dependency rejected: task-other-P01"),
        }
        original = self.registration.read_bytes()
        before = self.output.read_bytes()
        for name, (inject, message) in cases.items():
            with self.subTest(name):
                registration = json.loads(original)
                inject(registration["nodes"])
                self.write(self.registration, registration)
                result = self.invoke()
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                report = json.loads(result.stdout)
                self.assertIn(message, report["error"])
                self.assertEqual((report["valid"], report["applied_count"]), (False, 0))
                self.assertEqual(self.output.read_bytes(), before)
                self.assertFalse(self.receipt.exists())

    def invoke_with_tracker_spies(self) -> tuple[subprocess.CompletedProcess[str], Path]:
        """Run with bd/gh on PATH replaced by spies that log every call, so an external write would leave a trace."""
        bin_dir = self.root / "spy-bin"
        calls = self.root / "tracker-calls.log"
        bin_dir.mkdir(exist_ok=True)
        for name in ("bd", "gh"):
            spy = bin_dir / name
            spy.write_text(f'#!/bin/sh\necho "{name} $*" >> "{calls}"\n', encoding="utf-8")
            spy.chmod(0o755)
        env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"}
        result = subprocess.run([
            sys.executable, str(SCRIPT), "register", "--repo-root", str(self.root),
            "--package", self.package.name, "--graph", self.registration.name,
            "--output", self.output.name, "--receipt", self.receipt.name,
        ], text=True, capture_output=True, check=False, env=env)
        return result, calls

    def test_out4_publication_authority_conflicts_fail_closed_without_any_write(self) -> None:
        """OUT4: mode=both+auto、github+local_only、beads (と none)+Issue publication は exit 2 で、graph・receipt・bd・gh に触れない。"""
        def publish(registration: dict, intent: str, mode: str) -> None:
            node = registration["nodes"][0]
            registration["binding_intents"][node["graph_node_id"]] = intent
            node["github_publication"]["mode"] = mode

        cases = {
            "both+auto": ("both", lambda r: None, "both requires an explicit binding intent"),
            "github+local_only": ("github", lambda r: publish(r, "github", "local_only"),
                                  "binding github with github_publication.mode local_only is a publication authority conflict"),
            "beads+Issue publication": ("beads", lambda r: publish(r, "beads", "issue"),
                                        "binding beads with github_publication.mode issue is a publication authority conflict"),
            "none+Issue publication": ("github", lambda r: publish(r, "none", "issue_and_projects"),
                                       "binding none with github_publication.mode issue_and_projects is a publication authority conflict"),
        }
        original = self.registration.read_bytes()
        before = self.output.read_bytes()
        for name, (mode, inject, message) in cases.items():
            with self.subTest(name):
                self.write(self.config, {"execution_tracker": {"mode": mode}})
                registration = json.loads(original)
                inject(registration)
                self.write(self.registration, registration)
                result, calls = self.invoke_with_tracker_spies()
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                report = json.loads(result.stdout)
                self.assertIn(message, report["error"])
                self.assertEqual((report["valid"], report["applied_count"]), (False, 0))
                self.assertEqual(self.output.read_bytes(), before)
                self.assertFalse(self.receipt.exists())
                self.assertFalse(calls.exists(), calls.read_text() if calls.exists() else "")

    def test_auto_intent_aligns_publication_to_the_resolved_binding(self) -> None:
        """auto は repo config で binding が決まるので、planner が決められなかった publication をここで揃える。"""
        registration = json.loads(self.registration.read_text())
        registration["nodes"][0]["github_publication"].update(mode="issue_and_projects", project_aliases=["roadmap"])
        self.write(self.registration, registration)
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        node = json.loads(self.output.read_text())["nodes"][1]
        self.assertEqual(node["tracker_binding"], "beads")
        self.assertEqual((node["github_publication"]["mode"], node["github_publication"]["project_aliases"]), ("local_only", []))

    def test_local_only_bindings_get_a_completion_policy_they_can_reach(self) -> None:
        """PR を作らない beads/none の task に PR merge 待ちの policy を残すと done に届かない。github は PR 待ちのまま。"""
        schema = json.loads((PLUGIN / "schemas" / "graph-node.schema.json").read_text(encoding="utf-8"))
        for mode, intent, binding, expected in (("beads", "auto", "beads", "manual"), ("beads", "none", "none", "manual"),
                                                ("github", "auto", "github", None)):
            for policy in sorted(RP.PR_LINKED_COMPLETION_POLICIES):
                with self.subTest(binding=binding, policy=policy):
                    nodes = [task_node(index) for index in range(13)]
                    for node in nodes: node["completion_evidence"]["policy"] = policy
                    resolved = RP._resolved_nodes(nodes, {node["graph_node_id"]: intent for node in nodes}, mode, schema)
                    self.assertEqual({node["tracker_binding"] for node in resolved}, {binding})
                    self.assertEqual({node["completion_evidence"]["policy"] for node in resolved}, {expected or policy})

    def test_out2_none_and_github_bindings_register_one_local_set_and_rerun_as_noop(self) -> None:
        """OUT2 (register 段): none も github も 1 回目に 13 node を一組だけ登録し、2 回目は graph・receipt とも byte 不変の no-op。"""
        original = json.loads(self.registration.read_text())
        before = self.output.read_bytes()
        for mode, intent, binding, publication in (("beads", "none", "none", "local_only"),
                                                   ("github", "auto", "github", "issue")):
            with self.subTest(binding):
                self.output.write_bytes(before)
                if self.receipt.exists(): self.receipt.unlink()
                for artifact in self.artifacts(): artifact.unlink()
                self.write(self.config, {"execution_tracker": {"mode": mode}})
                registration = copy.deepcopy(original)
                registration["binding_intents"] = {node_id: intent for node_id in registration["binding_intents"]}
                self.write(self.registration, registration)
                first = self.invoke()
                self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
                graph = json.loads(self.output.read_text())
                tasks = graph["nodes"][1:]
                self.assertEqual(len(tasks), 13)
                self.assertEqual(len({n["graph_node_id"] for n in tasks}), 13)
                self.assertEqual({n["tracker_binding"] for n in tasks}, {binding})
                self.assertEqual({n["github_publication"]["mode"] for n in tasks}, {publication})
                self.assertEqual({n["beads_linkage"] is None for n in tasks}, {True})
                graph_after, receipt_after = self.output.read_bytes(), self.receipt.read_bytes()
                artifacts_after = {path: path.read_bytes() for path in self.artifacts()}
                self.assertEqual(len(artifacts_after), 13)
                second = self.invoke()
                self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
                self.assertTrue(json.loads(second.stdout)["idempotent"])
                self.assertEqual(json.loads(second.stdout)["artifacts_missing"], [])
                self.assertEqual((self.output.read_bytes(), self.receipt.read_bytes()), (graph_after, receipt_after))
                self.assertEqual({path: path.read_bytes() for path in self.artifacts()}, artifacts_after)

    def test_schema_engine_covers_ref_condition_arrays_and_objects(self) -> None:
        schema = {
            "$defs": {"word": {"type": "string", "minLength": 2, "pattern": "^[a-z]+$"}},
            "type": "object", "required": ["kind", "items"], "additionalProperties": False,
            "properties": {
                "kind": {"enum": ["x"]},
                "items": {"type": "array", "minItems": 1, "maxItems": 2, "uniqueItems": True,
                          "items": {"$ref": "#/$defs/word"}, "contains": {"const": "ok"}},
                "count": {"type": "integer", "minimum": 1, "maximum": 2},
            },
            "if": {"properties": {"kind": {"const": "x"}}},
            "then": {"required": ["count"]},
        }
        RP._validate_schema({"kind": "x", "items": ["ok"], "count": 1}, schema, schema, "$fixture")
        bad_values = [
            ({"kind": "x", "items": [], "count": 1}, "too few"),
            ({"kind": "x", "items": ["ok", "ok"], "count": 1}, "not unique"),
            ({"kind": "x", "items": ["NO"], "count": 1}, "does not match"),
            ({"kind": "x", "items": ["ok"], "count": 3}, "above maximum"),
            ({"kind": "x", "items": ["ok"], "count": 1, "extra": True}, "unknown properties"),
        ]
        for value, message in bad_values:
            with self.subTest(message=message), self.assertRaisesRegex(RP.ContractError, message):
                RP._validate_schema(value, schema, schema, "$fixture")

    def test_atomic_create_is_immutable_and_paths_are_contained(self) -> None:
        target = self.root / "immutable.json"
        RP._atomic_create_json(target, {"ok": True})
        with self.assertRaisesRegex(RP.ContractError, "already exists"):
            RP._atomic_create_json(target, {"ok": False})
        self.assertEqual(json.loads(target.read_text()), {"ok": True})
        with self.assertRaisesRegex(RP.ContractError, "escapes authority"):
            RP._path(self.root, str(self.root.parent / "escape.json"), must_exist=False)

    def test_main_reports_contract_error_as_json(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            code = RP.main(["preflight", "--required-version", "9.9.9"])
        self.assertEqual(code, 2)
        self.assertFalse(json.loads(output.getvalue())["valid"])



VGS_SPEC = importlib.util.spec_from_file_location("dev_graph_validate_graph_schema_for_rp",
                                                  SCRIPT.parent / "validate-graph-schema.py")
assert VGS_SPEC and VGS_SPEC.loader
VGS = importlib.util.module_from_spec(VGS_SPEC)
VGS_SPEC.loader.exec_module(VGS)


class RegisterPackageArtifactTest(RegisterPackageTest):
    """register writes the 13 member artifacts with the nodes; materialize converges them later from the graph."""

    def materialize(self, *extra: str) -> dict:
        return RP._materialize(RP._parser().parse_args([
            "materialize", "--repo-root", str(self.root), "--package", self.package.name,
            "--output", self.output.name, "--receipt", self.receipt.name, *extra,
        ]))

    def member_findings(self) -> list[dict[str, str]]:
        nodes = json.loads(self.output.read_text())["nodes"]
        members = {node["graph_node_id"] for node in nodes if node.get("feature_package_id")}
        return [item for item in VGS.validate(nodes, repo_root=self.root) if item["node"] in members]

    def test_register_writes_member_artifacts_that_pass_c11(self) -> None:
        report = RP._register(self.args())
        self.assertEqual(report["write_count"], 15)
        self.assertEqual(len(report["artifact_paths"]), 13)
        self.assertEqual(self.member_findings(), [])
        graph = json.loads(self.output.read_text())
        for index, node in enumerate(graph["nodes"][1:]):
            path = self.root / node["file_path"]
            front = VGS.frontmatter_of(path)
            for key in ("graph_node_id", "artifact_kind", "file_path", "template_id", "template_version",
                        "tracker_binding", "implementation_readiness", "source_lineage"):
                self.assertEqual(front[key], node[key], key)
            self.assertEqual((front["purpose"], front["scope_in"]), (None, []))
            # The planner's spec follows the frontmatter byte for byte.
            self.assertTrue(path.read_bytes().endswith(b"\n" + (self.root / SPEC_PATHS[index]).read_bytes()))

    def test_register_refuses_a_different_file_at_a_member_path_without_writing(self) -> None:
        graph_before = self.output.read_bytes()
        squatter = self.root / "tasks" / "feature-1" / "p05.md"
        squatter.parent.mkdir(parents=True)
        squatter.write_text("someone else's file\n", encoding="utf-8")
        with self.assertRaisesRegex(RP.ContractError, "artifact_exists_with_different_content: tasks/feature-1/p05.md"):
            RP._register(self.args())
        self.assertEqual(self.output.read_bytes(), graph_before)
        self.assertFalse(self.receipt.exists())
        self.assertEqual(self.artifacts(), [squatter])

    def test_graph_write_failure_removes_the_created_artifacts(self) -> None:
        graph_before = self.output.read_bytes()
        with mock.patch.object(RP, "atomic_json", side_effect=OSError("graph disk failure")):
            with self.assertRaisesRegex(OSError, "graph disk failure"):
                RP._register(self.args())
        self.assertEqual(self.output.read_bytes(), graph_before)
        self.assertEqual(self.artifacts(), [])
        self.assertFalse(self.receipt.exists())

    def test_receipt_failure_removes_the_created_artifacts(self) -> None:
        with mock.patch.object(RP, "_atomic_create_json", side_effect=OSError("receipt disk failure")):
            with self.assertRaisesRegex(OSError, "receipt disk failure"):
                RP._register(self.args())
        self.assertEqual(self.artifacts(), [])

    def test_dry_run_plans_the_artifacts_without_writing_them(self) -> None:
        report = RP._register(self.args("--dry-run"))
        self.assertEqual(report["write_count"], 0)
        self.assertEqual([row["action"] for row in report["planned_artifacts"]], ["create"] * 13)
        self.assertEqual(self.artifacts(), [])

    def test_idempotent_rerun_reports_artifacts_a_legacy_registration_lacks(self) -> None:
        RP._register(self.args())
        for artifact in self.artifacts()[:2]: artifact.unlink()
        report = RP._register(self.args())
        self.assertTrue(report["idempotent"])
        self.assertEqual(report["artifacts_missing"], ["tasks/feature-1/p01.md", "tasks/feature-1/p02.md"])
        self.assertIn("materialize", report["next"])

    def test_materialize_creates_missing_then_is_a_noop(self) -> None:
        RP._register(self.args())
        graph_before, receipt_before = self.output.read_bytes(), self.receipt.read_bytes()
        expected = {path: path.read_bytes() for path in self.artifacts()}
        for artifact in self.artifacts(): artifact.unlink()
        preview = self.materialize("--dry-run")
        self.assertEqual((preview["status"], preview["write_count"]), ("materialized", 0))
        self.assertEqual(self.artifacts(), [])
        applied = self.materialize()
        self.assertEqual((applied["status"], applied["write_count"]), ("materialized", 13))
        self.assertEqual({path: path.read_bytes() for path in self.artifacts()}, expected)
        again = self.materialize()
        self.assertEqual((again["status"], again["write_count"]), ("noop", 0))
        self.assertEqual({row["action"] for row in again["artifacts"]}, {"unchanged"})
        # materialize never touches the graph or the receipt.
        self.assertEqual((self.output.read_bytes(), self.receipt.read_bytes()), (graph_before, receipt_before))

    def test_materialize_refreshes_a_frontmatter_the_graph_moved_past(self) -> None:
        RP._register(self.args())
        graph = json.loads(self.output.read_text())
        graph["nodes"][3]["title"] = "P03 renamed by a later graph write"
        graph["graph_revision"] += 1
        self.write(self.output, graph)
        target = self.root / graph["nodes"][3]["file_path"]
        report = self.materialize()
        self.assertEqual(report["write_count"], 1)
        self.assertEqual([row["graph_node_id"] for row in report["artifacts"] if row["action"] == "refresh"],
                         [graph["nodes"][3]["graph_node_id"]])
        self.assertEqual(VGS.frontmatter_of(target)["title"], "P03 renamed by a later graph write")
        self.assertTrue(target.read_bytes().endswith(b"\n" + (self.root / SPEC_PATHS[2]).read_bytes()))

    def test_materialize_refuses_an_edited_body_and_writes_nothing(self) -> None:
        RP._register(self.args())
        graph = json.loads(self.output.read_text())
        graph["nodes"][1]["title"] = "renamed"
        graph["graph_revision"] += 1
        self.write(self.output, graph)
        edited = self.root / graph["nodes"][2]["file_path"]
        edited.write_bytes(edited.read_bytes() + b"hand edit\n")
        stale = self.root / graph["nodes"][1]["file_path"]
        stale_before, edited_before = stale.read_bytes(), edited.read_bytes()
        graph["nodes"][2]["title"] = "renamed too"
        self.write(self.output, graph)
        with self.assertRaisesRegex(RP.ContractError, "artifact_diverged: tasks/feature-1/p02.md"):
            self.materialize()
        self.assertEqual((stale.read_bytes(), edited.read_bytes()), (stale_before, edited_before))

    def test_materialize_rejects_a_receipt_of_another_package(self) -> None:
        RP._register(self.args())
        receipt = json.loads(self.receipt.read_text())
        receipt["parent_feature"] = "feature-2"
        self.write(self.receipt, receipt)
        with self.assertRaisesRegex(RP.ContractError, r"does not belong to this package and graph: \['parent_feature'\]"):
            self.materialize()

    def test_main_routes_materialize_and_reports_zero_writes_on_refusal(self) -> None:
        RP._register(self.args())
        output = io.StringIO()
        with redirect_stdout(output):
            code = RP.main(["materialize", "--repo-root", str(self.root), "--package", self.package.name,
                            "--output", self.output.name, "--receipt", self.receipt.name])
        self.assertEqual((code, json.loads(output.getvalue())["status"]), (0, "noop"))
        self.receipt.unlink()
        output = io.StringIO()
        with redirect_stdout(output):
            code = RP.main(["materialize", "--repo-root", str(self.root), "--package", self.package.name,
                            "--output", self.output.name, "--receipt", self.receipt.name])
        report = json.loads(output.getvalue())
        self.assertEqual((code, report["valid"], report["write_count"]), (2, False, 0))

if __name__ == "__main__":
    unittest.main()
