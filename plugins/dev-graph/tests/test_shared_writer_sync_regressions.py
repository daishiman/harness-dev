from __future__ import annotations

import argparse
import copy
import importlib.util
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock


PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as common
import test_build_graph_node as fixtures
import test_register_package as package_fixtures


def load_script(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, PLUGIN / "scripts" / filename)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


INIT = load_script("dev_graph_init_regression", "build-init-scaffold.py")
PROJECTS = load_script("dev_graph_projects_regression", "diff-github-project-fields.py")
ISSUES = load_script("dev_graph_issues_regression", "diff-github-issues.py")
RP = package_fixtures.RP
BGN = fixtures.BGN
STAMP = fixtures.STAMP


def github_task() -> dict:
    node = package_fixtures.task_node(0)
    node.update(parent_feature=None, feature_package_id=None, phase_ref=None,
                tracker_binding="github", priority="medium")
    node["github_publication"]["mode"] = "issue"
    return node


def project_inputs(values: tuple[str, str] = ("P1", "P3")) -> tuple[dict, dict, dict]:
    config = json.loads((PLUGIN / "templates" / "repo-config.example.json").read_text())
    projects, links = [], []
    remote = {"projects": {}}
    for index, (alias, value) in enumerate(zip(("a", "b"), values)):
        project = copy.deepcopy(fixtures.ROADMAP)
        project.update(alias=alias, default=index == 0, project_number=7 + index)
        project["field_mappings"] = project["field_mappings"][1:]
        projects.append(project)
        links.append(fixtures.roadmap_link(
            project_alias=alias, project_number=7 + index, project_id="PVT_" + alias,
            item_id="PVTI_" + alias, sync_state="synced", field_snapshot={"priority": "P2"}))
        project_remote = fixtures.roadmap_remote(priority=value)["projects"]["roadmap"]
        project_remote.update(id="PVT_" + alias, items={"PVTI_" + alias: {"Priority": value}})
        remote["projects"][alias] = project_remote
    config["github"]["projects"] = projects
    node = github_task()
    node["github_project_linkages"] = links
    return {"graph_revision": 1, "nodes": [node]}, config, remote


class SharedAtomicWriteTest(unittest.TestCase):
    def test_create_only_preserves_bytes_and_replace_updates_them_without_temp_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            target = root / "receipt.json"
            common.atomic_json(target, {"日本語": True}, create_only=True)
            original = target.read_bytes()
            self.assertTrue(original.endswith(b"\n"))
            with self.assertRaises(FileExistsError):
                common.atomic_json(target, {"changed": True}, create_only=True)
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(list(root.iterdir()), [target])
            common.atomic_bytes(target, b"replacement\n")
            self.assertEqual(target.read_bytes(), b"replacement\n")
            with mock.patch.object(common.os, "link", side_effect=OSError("link failure")):
                with self.assertRaisesRegex(OSError, "link failure"):
                    common.atomic_json(root / "new.json", {}, create_only=True)
            self.assertEqual(list(root.iterdir()), [target])

    def test_writer_wrappers_keep_their_domain_errors_and_immutable_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            target = Path(raw) / "existing.json"
            target.write_bytes(b"existing bytes\n")
            with self.assertRaises(INIT.InitError) as error:
                INIT._create_file(target, b"new")
            self.assertEqual(error.exception.code, "path_appeared_during_init")
            with self.assertRaises(BGN.WriterError) as error:
                BGN._write_atomic(target, b"new", create_only=True)
            self.assertEqual(error.exception.code, "artifact_path_exists")
            with self.assertRaises(BGN.WriterError) as error:
                BGN._create_receipt(target, {})
            self.assertEqual(error.exception.code, "immutable_receipt_exists")
            with self.assertRaisesRegex(common.ContractError, "immutable receipt already exists"):
                RP._atomic_create_json(target, {})
            self.assertEqual(target.read_bytes(), b"existing bytes\n")
            self.assertEqual(list(target.parent.iterdir()), [target])


class ParentNotDirectoryTest(unittest.TestCase):
    """A parent path occupied by a file must not read as the create-only "target already exists"."""

    def test_file_parent_raises_parent_not_directory_instead_of_file_exists(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            blocker = Path(raw) / "afile"
            blocker.write_bytes(b"x")
            for target in (blocker / "x.bin", blocker / "sub" / "x.bin"):
                for create_only in (True, False):
                    with self.subTest(target=target.relative_to(raw).as_posix(), create_only=create_only):
                        with self.assertRaises(common.ParentNotDirectoryError) as error:
                            common.atomic_bytes(target, b"x", create_only=create_only)
                        self.assertNotIsInstance(error.exception, FileExistsError)
                        self.assertIsInstance(error.exception, common.ContractError)
            self.assertEqual(blocker.read_bytes(), b"x")
            self.assertEqual(list(Path(raw).iterdir()), [blocker])

    def test_writer_wrappers_label_a_file_parent_distinctly(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            blocker = Path(raw) / "afile"
            blocker.write_bytes(b"x")
            target = blocker / "receipt.json"
            with self.assertRaises(INIT.InitError) as error:
                INIT._create_file(target, b"new")
            self.assertEqual(error.exception.code, "parent_not_directory")
            with self.assertRaises(BGN.WriterError) as error:
                BGN._write_atomic(target, b"new", create_only=True)
            self.assertEqual(error.exception.code, "parent_not_directory")
            with self.assertRaises(BGN.WriterError) as error:
                BGN._create_receipt(target, {})
            self.assertEqual(error.exception.code, "parent_not_directory")
            with self.assertRaises(common.ContractError) as error:
                RP._atomic_create_json(target, {})
            self.assertNotIn("already exists", str(error.exception))
            self.assertIn("not a directory", str(error.exception))

    def test_created_file_mode_follows_the_umask_like_an_ordinary_create(self) -> None:
        previous = os.umask(0o022)
        try:
            with tempfile.TemporaryDirectory() as raw:
                for create_only in (True, False):
                    target = Path(raw) / f"mode-{create_only}.json"
                    common.atomic_json(target, {}, create_only=create_only)
                    self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o644, create_only)
        finally:
            os.umask(previous)


class InitRollbackTest(unittest.TestCase):
    def setUp(self) -> None:
        # rollback の検査は git の無い tmp dir で _context を差し替えて回すので、link preflight (C24 を read で呼ぶ) も
        # 通過に差し替える。preflight の拒否は test_init_preflight_gate.py が実物の link で確かめる。
        patcher = mock.patch.object(INIT, "_preflight", return_value={
            "validator": "validate-harness-link.py", "status": "pass", "link_state": "absent", "in_use": False})
        patcher.start()
        self.addCleanup(patcher.stop)

    def context(self, root: Path) -> dict:
        example = json.loads((PLUGIN / "templates" / "repo-config.example.json").read_text())
        return {"repo_root": str(root), "repository_id": "local:sha256:" + "a" * 64,
                "content_roots": {"repository": str(root),
                                  **{key: str(root / value) for key, value in example["content_roots"].items()}},
                "local_state_paths": {"config": str(root / ".dev-graph/config.json"),
                                      **{key: str(root / value) for key, value in example["local_state"].items()}}}

    def snapshot(self, root: Path) -> dict:
        return {path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
                for path in root.rglob("*")}

    def test_receipt_failure_restores_all_created_parents_and_preserves_existing_state(self) -> None:
        for existing_state in (False, True):
            with self.subTest(existing_state=existing_state), tempfile.TemporaryDirectory() as raw:
                root = Path(raw).resolve()
                if existing_state:
                    (root / ".dev-graph/state").mkdir(parents=True)
                    (root / ".dev-graph/state/existing.txt").write_bytes(b"preserved\n")
                before = self.snapshot(root)
                original_link = common.os.link

                def fail_receipt(source, target):
                    if Path(target).name.startswith("init-"):
                        raise OSError("receipt failure")
                    return original_link(source, target)

                with mock.patch.object(INIT, "_context", return_value=self.context(root)), \
                        mock.patch.object(common.os, "link", side_effect=fail_receipt):
                    with self.assertRaisesRegex(OSError, "receipt failure"):
                        INIT.scaffold(argparse.Namespace(repo_root=str(root), config=".dev-graph/config.json",
                                                         dry_run=False, hook_source="plugin"))
                self.assertEqual(self.snapshot(root), before)

    def run_main(self, root: Path, *extra: str) -> tuple[int, dict]:
        output = io.StringIO()
        with mock.patch.object(INIT, "_context", return_value=self.context(root)), redirect_stdout(output):
            code = INIT.main(["--repo-root", str(root), *extra])
        return code, json.loads(output.getvalue())

    def test_file_ancestor_is_rejected_by_dry_run_exactly_like_apply(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            (root / ".dev-graph").write_bytes(b"not a directory\n")
            before = self.snapshot(root)
            for extra in (("--dry-run",), ()):
                with self.subTest(extra=extra):
                    code, report = self.run_main(root, *extra)
                    self.assertEqual((code, report["status"], report["code"], report["write_count"]),
                                     (1, "rejected", "path_not_directory", 0), report)
                    self.assertIn(".dev-graph", report["error"])
                    self.assertEqual(self.snapshot(root), before)

    def test_receipt_lists_every_directory_it_created_including_implicit_parents(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            code, preview = self.run_main(root, "--dry-run")
            self.assertEqual(code, 0, preview)
            code, report = self.run_main(root)
            self.assertEqual((code, report["status"]), (0, "applied"), report)
            made = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_dir()}
            self.assertTrue({".dev-graph", ".dev-graph/state", ".dev-graph/state/receipts"} <= made, made)
            self.assertEqual(made, {path for path in report["created"] if (root / path).is_dir()})
            self.assertEqual(preview["created"], report["created"])
            self.assertEqual(report["planned_changes"], report["write_count"])

    def test_incomplete_rollback_reports_remaining_paths_instead_of_zero_writes(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            original_link, original_unlink = common.os.link, Path.unlink

            def fail_receipt(source, target):
                if Path(target).name.startswith("init-"):
                    raise OSError("receipt failure")
                return original_link(source, target)

            def fail_config_unlink(path, *args, **kwargs):
                if path == root / ".dev-graph/config.json":
                    raise PermissionError("config restore blocked")
                return original_unlink(path, *args, **kwargs)

            output = io.StringIO()
            with mock.patch.object(INIT, "_context", return_value=self.context(root)), \
                    mock.patch.object(common.os, "link", side_effect=fail_receipt), \
                    mock.patch.object(Path, "unlink", fail_config_unlink), redirect_stdout(output):
                code = INIT.main(["--repo-root", str(root)])
            report = json.loads(output.getvalue())
            self.assertEqual((code, report["code"], report["write_count"]), (1, "rollback_incomplete", None))
            self.assertIn(".dev-graph/config.json", [row["node"] for row in report["findings"]])
            self.assertFalse((root / ".dev-graph/state").exists())


class ProjectImportJoinTest(unittest.TestCase):
    def test_conflicting_project_imports_are_all_conflicts_without_any_write_in_either_order(self) -> None:
        graph, config, remote = project_inputs()
        self.assertEqual(BGN.VGS.schema_findings(config, common.load_json(PLUGIN / "schemas/repo-config.schema.json"), 0), [])
        self.assertEqual(BGN.VGS.schema_findings(graph["nodes"][0], common.load_json(PLUGIN / "schemas/graph-node.schema.json"), 0), [])
        first = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        graph["nodes"][0]["github_project_linkages"].reverse()
        second = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        for report in (first, second):
            self.assertEqual((report["imports"], report["exports"], report["update_input"], report["link_input"]),
                             ([], [], None, None))
            self.assertEqual([row["kind"] for row in report["conflicts"]], ["cross-project-import"] * 2)
            self.assertEqual((report["changes"], report["unresolved_count"], report["converged"]), (0, 2, False))
        self.assertEqual(first["conflicts"], second["conflicts"])

    def test_equal_project_imports_are_one_order_independent_patch_with_both_origins(self) -> None:
        graph, config, remote = project_inputs(("P1", "P1"))
        first = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        graph["nodes"][0]["github_project_linkages"].reverse()
        second = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual(first["imports"], second["imports"])
        self.assertEqual(len(first["imports"]), 1)
        self.assertEqual(first["imports"][0]["source_projects"], ["a", "b"])
        self.assertEqual(first["update_input"]["updates"][0]["node_patch"], {"priority": "high"})
        self.assertEqual(first["conflicts"], [])


    def test_import_precedes_export_of_the_same_field_on_another_project(self) -> None:
        graph, config, remote = project_inputs(("P1", "P3"))
        config["github"]["projects"][1]["field_mappings"][0]["direction"] = "local_to_project"
        first = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual(first["exports"], [])
        self.assertEqual(first["update_input"]["updates"][0]["node_patch"], {"priority": "high"})
        graph["nodes"][0].update(first["update_input"]["updates"][0]["node_patch"])
        second = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual([(row["project_alias"], row["local"]) for row in second["exports"]], [("b", "P1")])

    def test_partial_project_fetch_withholds_only_the_affected_import(self) -> None:
        graph, config, remote = project_inputs()
        failed = remote["projects"].pop("a")
        remote["errors"] = {"a": {"project": "HTTP 429"}}
        plan = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual((plan["imports"], plan["exports"], plan["link_input"]), ([], [], None))
        self.assertEqual(plan["held"][0]["reason"], "same-field-project-unobserved")
        self.assertEqual(plan["missing_items"][0]["fetch_error"], "HTTP 429")

        remote["projects"]["a"] = failed
        plan = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual(plan["imports"], [])
        self.assertEqual([row["kind"] for row in plan["conflicts"]], ["cross-project-import"] * 2)

    def test_write_response_loss_replans_only_remaining_project_edits(self) -> None:
        graph, config, remote = project_inputs(("P2", "P2"))
        node = graph["nodes"][0]
        node["priority"] = "high"
        first = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual([row["project_alias"] for row in first["exports"]], ["a", "b"])

        remote["projects"]["a"]["items"]["PVTI_a"]["Priority"] = "P1"
        resumed = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual([row["project_alias"] for row in resumed["exports"]], ["b"])
        self.assertEqual((resumed["imports"], resumed["link_input"]), ([], None))

    def test_export_held_for_missing_peer_never_marks_export_target_synced(self) -> None:
        graph, config, remote = project_inputs(("P2", "P2"))
        node = graph["nodes"][0]
        node["priority"] = "high"
        node["github_project_linkages"][1]["sync_state"] = "linked"
        remote["projects"].pop("a")
        plan = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual((plan["exports"], plan["link_input"], plan["converged"]), ([], None, False))

    def test_decision_must_explicitly_bind_null_values(self) -> None:
        self.assertFalse(PROJECTS._bound({"remote": "P1"}, PROJECTS.ABSENT, None, "P1"))
        self.assertFalse(PROJECTS._bound({"local": "P1"}, PROJECTS.ABSENT, "P1", None))
        self.assertTrue(PROJECTS._bound({"local": "P1", "remote": None}, PROJECTS.ABSENT, "P1", None))


class SyncProgressTest(unittest.TestCase):
    def test_github_state_reason_preserves_pr_completion_and_allows_explicit_task_reopen(self) -> None:
        node = github_task()
        node["issue_linkage"] = {"repo": "acme/web", "issue_number": 12, "field_snapshot": {
            "state": "open", "title": node["title"]}}
        node["completion_evidence"] = {"policy": "linked_pr_merged_all"}
        graph = {"graph_revision": 1, "nodes": [node]}
        remote = fixtures.issue_remote(node["title"], node["updated_at"], state="closed")
        issue = remote["issues"]["acme/web#12"]
        issue["state_reason"] = "COMPLETED"
        report = ISSUES.plan(graph, {}, remote, {})
        self.assertEqual([row["kind"] for row in report["conflicts"]], ["remote-close-awaiting-pr"])
        self.assertIsNone(report["update_input"])

        node["completion_evidence"] = {"policy": "manual"}
        github = {"completion_policy": {"trigger": "linked_pr_merged"}}
        configured = ISSUES.plan(graph, github, remote, {})
        self.assertEqual([row["kind"] for row in configured["conflicts"]], ["remote-close-awaiting-pr"])
        self.assertIsNone(configured["update_input"])

        issue["state_reason"] = "NOT_PLANNED"
        report = ISSUES.plan(graph, github, remote, {})
        self.assertEqual(report["imports"][0]["node_patch"], {"status": "closed"})

        node["status"] = "closed"
        node["closed_at"] = "2026-12-01T00:00:00Z"
        issue["state_reason"] = "COMPLETED"
        report = ISSUES.plan(graph, github, remote, {})
        self.assertEqual([row["kind"] for row in report["conflicts"]], ["remote-close-awaiting-pr"])
        self.assertIsNone(report["update_input"])

        # The GitHub timestamp could have advanced because of a comment on an old reopen.
        issue.update(state="open", state_reason="REOPENED", updated_at="2026-12-01T00:00:01Z")
        for base in ("open", "closed", None):
            with self.subTest(base=base):
                snapshot = node["issue_linkage"]["field_snapshot"]
                snapshot.pop("state", None)
                if base:
                    snapshot["state"] = base
                report = ISSUES.plan(graph, {}, remote, {})
                if base == "open":
                    self.assertEqual(report["exports"][0]["bridge_args"][-2:], ["--reason", "not planned"])
                    self.assertIsNone(report["update_input"])
                    self.assertEqual(report["confirmations"], [])
                    continue
                if base == "closed":
                    self.assertEqual(report["imports"][0]["node_patch"], {"status": "active"})
                    self.assertEqual(report["confirmations"], [])
                    continue
                self.assertIsNone(report["update_input"])
                self.assertEqual(report["exports"], [])
                self.assertEqual([row["kind"] for row in report["confirmations"]], ["reopen-time-unverified"])
                self.assertEqual(report["confirmations"][0]["adopted"], "local")
                decision = {**report["confirmations"][0], "choose": "remote"}
                approved = ISSUES.plan(graph, {}, remote, {(node["graph_node_id"], "state"): decision})
                self.assertEqual(approved["imports"][0]["node_patch"], {"status": "active"})
                stale = {**decision, "remote_updated_at": "2026-12-01T00:00:00Z"}
                self.assertEqual(len(ISSUES.plan(graph, {}, remote, {
                    (node["graph_node_id"], "state"): stale})["stale_decisions"]), 1)
        node["status"] = "active"
        node["issue_linkage"]["field_snapshot"]["state"] = "open"
        converged = ISSUES.plan(graph, {}, remote, {})
        self.assertTrue(converged["converged"])
        self.assertEqual(converged, ISSUES.plan(graph, {}, remote, {}))

        node["status"] = "closed"
        node["issue_linkage"]["field_snapshot"]["state"] = "closed"
        node["status"] = "done"
        report = ISSUES.plan(graph, {}, remote, {})
        self.assertEqual([row["kind"] for row in report["conflicts"]], ["remote-reopen"])
        self.assertIsNone(report["update_input"])

    def test_legacy_closed_state_without_reason_waits_for_pr_when_github_says_completed(self) -> None:
        node = github_task()
        node["status"] = "closed"
        node["completion_evidence"] = {"policy": "linked_pr_merged_all"}
        node["issue_linkage"] = {"repo": "acme/web", "issue_number": 12,
                                 "field_snapshot": {"state": "closed", "title": node["title"]}}
        graph = {"graph_revision": 1, "nodes": [node]}
        remote = fixtures.issue_remote(node["title"], node["updated_at"], state="closed")
        remote["issues"]["acme/web#12"]["state_reason"] = "COMPLETED"
        report = ISSUES.plan(graph, {}, remote, {})
        self.assertIsNone(report["link_input"])
        self.assertEqual((report["imports"], report["exports"]), ([], []))
        self.assertEqual([row["kind"] for row in report["conflicts"]], ["remote-close-awaiting-pr"])
        self.assertFalse(report["converged"])
        node["issue_linkage"]["field_snapshot"]["state_reason"] = "COMPLETED"
        self.assertTrue(ISSUES.plan(graph, {}, remote, {})["converged"])

    def test_a_completed_close_after_a_previous_not_planned_close_awaits_pr(self) -> None:
        node = github_task()
        node["status"] = "closed"
        node["completion_evidence"] = {"policy": "linked_pr_merged_all"}
        node["issue_linkage"] = {"repo": "acme/web", "issue_number": 12,
                                 "field_snapshot": {"state": "closed", "title": node["title"]}}
        graph = {"graph_revision": 1, "nodes": [node]}
        remote = fixtures.issue_remote(node["title"], node["updated_at"], state="closed")
        issue = remote["issues"]["acme/web#12"]
        for reason in ("NOT_PLANNED", "DUPLICATE"):
            with self.subTest(reason=reason):
                issue["state_reason"] = reason
                saved = ISSUES.plan(graph, {}, remote, {})["link_input"]["links"][0]["issue_linkage"]["field_snapshot"]
                self.assertEqual(saved, {"state": "closed", "state_reason": reason})
                node["issue_linkage"]["field_snapshot"].update(saved)

                issue["state_reason"] = "COMPLETED"
                report = ISSUES.plan(graph, {}, remote, {})
                self.assertEqual([row["kind"] for row in report["conflicts"]], ["remote-close-awaiting-pr"])
                self.assertIsNone(report["link_input"])
                self.assertIsNone(report["update_input"])

    def test_missing_conflicted_or_flagged_issues_are_not_converged(self) -> None:
        node = github_task()
        node["issue_linkage"] = {"repo": "acme/web", "issue_number": 12}
        graph = {"graph_revision": 1, "nodes": [node]}
        cases = [("missing_issues", {"issues": {}}),
                 ("conflicts", fixtures.issue_remote("new title", None)),
                 ("confirmations", fixtures.issue_remote("new title", node["updated_at"]))]
        for key, remote in cases:
            with self.subTest(key=key):
                report = ISSUES.plan(graph, {}, remote, {})
                self.assertEqual((report["changes"], report["unresolved_count"], report["converged"]), (0, 1, False))
                self.assertEqual(len(report[key]), 1)
                self.assertNotEqual(report["next"], "converged")
        remote = fixtures.issue_remote(node["title"], node["updated_at"])
        report = ISSUES.plan(graph, {}, remote, {})
        self.assertEqual((report["converged"], report["unresolved_count"], report["next"]),
                         (False, 0, "apply link_input, then plan again"))
        node["issue_linkage"] = report["link_input"]["links"][0]["issue_linkage"]
        report = ISSUES.plan(graph, {}, remote, {})
        self.assertEqual((report["converged"], report["unresolved_count"], report["next"]), (True, 0, "converged"))

    def test_missing_skipped_and_persistent_project_conflicts_are_not_converged(self) -> None:
        graph, config, remote = project_inputs()
        missing = PROJECTS.plan(graph, config["github"], {"projects": {}}, {}, STAMP)
        self.assertEqual((missing["changes"], missing["unresolved_count"], missing["converged"]), (0, 2, False))
        for link in graph["nodes"][0]["github_project_linkages"]:
            link["sync_state"] = "pending_retry"
        skipped = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual((skipped["changes"], skipped["unresolved_count"], skipped["converged"]), (0, 2, False))
        graph["nodes"][0]["priority"] = "low"
        for link in graph["nodes"][0]["github_project_linkages"]:
            link["sync_state"] = "conflict"
        remote["projects"]["b"]["items"]["PVTI_b"]["Priority"] = "P1"
        conflict = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual((conflict["changes"], conflict["unresolved_count"], conflict["converged"]), (0, 2, False))
        self.assertNotEqual(conflict["next"], "converged")
        graph["nodes"][0]["priority"] = "high"
        for link in graph["nodes"][0]["github_project_linkages"]:
            link.update(sync_state="synced", field_snapshot={"priority": "P1"})
        converged = PROJECTS.plan(graph, config["github"], remote, {}, STAMP)
        self.assertEqual((converged["converged"], converged["next"]), (True, "converged"))

    def test_execution_context_heartbeat_keeps_remote_newer_issue_content_authority(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            node = github_task()
            node["issue_linkage"] = {"repo": "acme/web", "issue_number": 12,
                                     "issue_url": "https://github.com/acme/web/issues/12", "linked_at": node["updated_at"]}
            graph = {"graph_revision": 1, "nodes": [node]}
            common.atomic_json(root / "graph.json", graph)
            remote = fixtures.issue_remote("New remote title", "2026-07-13T00:01:00Z")
            before = ISSUES.plan(graph, {}, remote, {})
            context = package_fixtures.RegisterPackageInProcessCoverageTest.execution_context(
                seen="2026-07-13T00:02:00Z")
            args = RP._parser().parse_args([
                "execution-context", "--repo-root", str(root), "--graph", "graph.json",
                "--graph-node-id", node["graph_node_id"], "--context-json", json.dumps(context)])
            RP._project_execution_context(args)
            updated = common.load_json(root / "graph.json")
            after = ISSUES.plan(updated, {}, remote, {})
            self.assertEqual(updated["nodes"][0]["updated_at"], node["updated_at"])
            self.assertEqual(updated["nodes"][0]["title"], node["title"])
            self.assertEqual(updated["nodes"][0]["execution_contexts"], [context])
            self.assertEqual(updated["graph_revision"], 2)
            self.assertEqual(before["imports"], after["imports"])
            self.assertEqual(after["exports"], [])


if __name__ == "__main__":
    unittest.main()
