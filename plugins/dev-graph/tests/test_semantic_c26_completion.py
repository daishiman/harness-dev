from __future__ import annotations

import errno
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from pathlib import Path
from types import SimpleNamespace

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
SCRIPTS = PLUGIN / "scripts"
sys.path.insert(0, str(SCRIPTS))


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call_main(module, monkeypatch, capsys, *argv):
    monkeypatch.setattr(sys, "argv", [str(module.__file__), *map(str, argv)])
    code = module.main()
    output = capsys.readouterr().out.strip()
    return code, json.loads(output) if output else None


def markdown(node_id: str, *, status: str = "active", phase: str | None = None, evidence: str = "evidence/run.json") -> str:
    phase_line = f'phase_ref: "{phase}"\n' if phase else ""
    return (
        "---\n"
        f'graph_node_id: "{node_id}"\n'
        f'status: "{status}"\n'
        f"{phase_line}"
        "---\n"
        "# Task\n\n"
        "## Verification and evidence\n\n"
        "- Automated commands: `python3 -m pytest`\n"
        f"- Required evidence: {evidence}\n"
    )


def facts(node_id: str = "G", *, closing: list[dict] | None = None) -> dict:
    return {
        "repository": "o/r",
        "default_branch": {"name": "main", "oid": "1" * 40},
        "pull_request": {
            "number": 1,
            "state": "MERGED",
            "merged": True,
            "mergedAt": "2026-01-01T00:00:00Z",
            "mergeCommit": {"oid": "2" * 40},
            "baseRefName": "main",
            "headRefName": "devgraph/G",
            "url": "https://example.test/o/r/pull/1",
            "body": f"Implements task\n\ndev-graph: {node_id}\n",
            "closingIssuesReferences": closing or [],
        },
    }


def git_context(monkeypatch, module, common: Path) -> None:
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="", stderr=""))
    monkeypatch.setattr(module, "c24_context", lambda root, resolver: {
        "repo_root": str(root),
        "repository_id": "github:o/r",
        "git_common_dir": str(common),
        "branch": "main",
        "head_sha": "1" * 40,
        "coordination_paths": {"root": str(common / "dev-graph")},
    })


BUILD_NODE = SCRIPTS / "build-graph-node.py"
CONTRACT = json.loads((PLUGIN / "templates" / "template-contract.json").read_text(encoding="utf-8"))
ROOTS = {"issues": "issues", "tasks": "tasks", "specifications": "specs", "architecture": "architecture",
         "features": "features", "documents": "docs", "system_spec": "system-spec"}
VERIFICATION = "- Automated commands: `python3 -m pytest`\n- Required evidence: evidence/run.json"


def lifecycle_workspace(tmp_path: Path) -> tuple[Path, Path, Path, str]:
    """C02 add で登録した task を、C26 が完了へ進められる active/confirmed/pass へ上げた managed repo。"""
    root = (tmp_path / "repo").resolve()
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                    "commit", "-q", "--allow-empty", "-m", "init"], check=True)
    inputs = root / ".dev-graph" / "cache" / "inputs"
    inputs.mkdir(parents=True)
    (root / ".dev-graph" / "state").mkdir()
    (root / ".dev-graph" / "config.json").write_text(json.dumps({
        "schema_version": "1.0.0", "content_roots": ROOTS,
        "local_state": {"graph": ".dev-graph/state/graph.json", "cache": ".dev-graph/cache", "locks": ".dev-graph/locks"},
        "execution_tracker": {"mode": "beads"},
    }), encoding="utf-8")
    graph = root / ".dev-graph" / "state" / "graph.json"
    graph.write_text(json.dumps({"graph_revision": 0, "nodes": [], "schema_version": "1.0.0"}), encoding="utf-8")
    for directory in ROOTS.values():
        (root / directory).mkdir()
    sections = {name: f"{name} の確定内容。" for name in CONTRACT["artifacts"]["task"]["required_sections"]}
    sections["検証方法"] = VERIFICATION
    entry = {"artifact_kind": "task", "slug": "g", "title": "Lifecycle task", "project_id": "web", "domain": "auth",
             "tracker_binding": "none", "sections": sections,
             "classification": {"reason": "explicit task request", "decision": "auto",
                                "candidates": [{"artifact_kind": "task", "confidence": 0.95},
                                               {"artifact_kind": "document", "confidence": 0.05}]}}
    payload = inputs / "add.json"
    payload.write_text(json.dumps({"expected_graph_revision": 0, "artifacts": [entry]}, ensure_ascii=False), encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    added = subprocess.run([sys.executable, "-B", str(BUILD_NODE), "add", "--repo-root", str(root), "--input", str(payload)],
                           capture_output=True, text=True, env=env, cwd=root, check=False)
    assert added.returncode == 0, added.stdout + added.stderr
    saved = json.loads(graph.read_text(encoding="utf-8"))
    node = saved["nodes"][0]
    node.update({
        "status": "active", "confirmation_status": "confirmed", "evaluation_status": "pass",
        "confirmation_evidence": {"evaluator": "reviewer", "evidence_ref": "eval-log/x.json", "evaluated_digest": "a" * 64},
        "completion_evidence": {"policy": "linked_pr_merged_all", "status": "in_progress", "source": None,
                                "completed_at": None, "reconciled_at": None, "evidence_refs": []},
    })
    graph.write_text(json.dumps(saved), encoding="utf-8")
    artifact = root / node["file_path"]
    writer = load(BUILD_NODE, f"c26_seed_{tmp_path.name}")
    _, body = writer._split_frontmatter(artifact.read_text(encoding="utf-8"), node["file_path"])
    artifact.write_text(writer._frontmatter(node, list(CONTRACT["common_frontmatter"]["required"])) + "".join(body),
                        encoding="utf-8")
    return root, graph, artifact, node["graph_node_id"]


def lifecycle_request(root: Path, graph: Path, artifact: Path, node_id: str) -> dict:
    """reconcile `_writer_request` が C02 へ渡す形 (graph_path は repo 相対、digest は request_digest を除いた正規 JSON)。"""
    completion = {"policy": "linked_pr_merged_all", "status": "done", "source": "github_pr_merge",
                  "completed_at": "2026-01-01T00:00:00Z", "reconciled_at": "2026-01-01T00:00:01Z",
                  "evidence_refs": ["https://example.test/o/r/pull/1"]}
    linkage = {"repo": "o/r", "pr_number": 1, "url": "https://example.test/o/r/pull/1", "base_branch": "main",
               "head_branch": f"devgraph/{node_id}", "state": "merged", "merged_at": "2026-01-01T00:00:00Z",
               "merge_commit_sha": "2" * 40, "linked_at": "2026-01-01T00:00:01Z", "closing_reference_verified": True}
    request = {
        "schema_version": "1.1", "owner": "C02/run-dev-graph-node", "operation": "apply-lifecycle-request",
        "event_key": f"o/r#task:{node_id}#policy:test", "status": "pending",
        "graph_path": graph.relative_to(root).as_posix(),
        "graph_revision_before": json.loads(graph.read_text(encoding="utf-8"))["graph_revision"],
        "graph_sha256_before": hashlib.sha256(graph.read_bytes()).hexdigest(),
        "task_patch": {
            "graph_node_id": node_id, "file_path": artifact.relative_to(root).as_posix(),
            "artifact_sha256_before": hashlib.sha256(artifact.read_bytes()).hexdigest(),
            "set": {"status": "done", "updated_at": "2026-01-01T00:00:01Z", "completion_evidence": completion,
                    "pull_request_linkages": [linkage]},
        },
        "feature_patch": None,
    }
    request["request_digest"] = hashlib.sha256(
        json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return request


def consume(root: Path, request: Path, receipt: Path) -> tuple[int, dict]:
    """C26 `_consume_writer` と同じ起動: cwd = repo root、--repo-root なし。"""
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    cp = subprocess.run([sys.executable, "-B", str(BUILD_NODE), "--operation", "apply-lifecycle-request",
                         "--request", str(request), "--receipt", str(receipt)],
                        capture_output=True, text=True, env=env, cwd=root, check=False)
    return cp.returncode, json.loads(cp.stdout)


def test_c12_lifecycle_facts_returns_default_oid_and_exact_pr_snapshot(monkeypatch):
    module = load(SCRIPTS / "gh-bridge.py", "c12_lifecycle_facts")
    monkeypatch.setattr(module, "graphql", lambda query, variables: {"data": {"repository": {
        "nameWithOwner": "o/r",
        "defaultBranchRef": {"name": "main", "target": {"oid": "1" * 40}},
        "pullRequest": {
            "number": 7, "state": "MERGED", "merged": True, "mergedAt": "2026-01-01T00:00:00Z",
            "mergeCommit": {"oid": "2" * 40}, "baseRefName": "main", "headRefName": "devgraph/G",
            "url": "https://example.test/o/r/pull/7", "body": "dev-graph: G",
            "closingIssuesReferences": {"nodes": [{"number": 9, "repository": {"nameWithOwner": "o/r"}}]},
        },
    }}})
    result = module.lifecycle_facts("o/r", 7)
    assert result["default_branch"] == {"name": "main", "oid": "1" * 40}
    assert result["pull_request"]["closingIssuesReferences"] == [{"number": 9, "repository": "o/r"}]
    assert module.retry_classification("lifecycle-facts") == "safe_read"


def test_c26_consumes_c24_canonical_repository_context(tmp_path, monkeypatch):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_c24_context")
    common = tmp_path / ".git"
    receipt = {
        "repo_root": str(tmp_path),
        "repository_id": "github:o/r",
        "git_common_dir": str(common),
        "branch": "main",
        "head_sha": "1" * 40,
        "coordination_paths": {"root": str(common / "dev-graph")},
    }
    monkeypatch.setattr(module, "_invoke_json", lambda *args: dict(receipt))
    assert module.c24_context(tmp_path, SCRIPTS / "resolve-repo-context.py")["repository_id"] == "github:o/r"
    monkeypatch.setattr(module, "_invoke_json", lambda *args: {**receipt, "repository_id": "repo_legacy"})
    with pytest.raises(module.ContractError, match="non-canonical"):
        module.c24_context(tmp_path, SCRIPTS / "resolve-repo-context.py")
    # detached HEAD は branch=None として受け、key の欠落と空文字は identity 不備として落とす。
    monkeypatch.setattr(module, "_invoke_json", lambda *args: {**receipt, "branch": None})
    assert module.c24_context(tmp_path, SCRIPTS / "resolve-repo-context.py")["branch"] is None
    monkeypatch.setattr(module, "_invoke_json", lambda *args: {key: value for key, value in receipt.items() if key != "branch"})
    with pytest.raises(module.ContractError, match="omits required identity"):
        module.c24_context(tmp_path, SCRIPTS / "resolve-repo-context.py")
    monkeypatch.setattr(module, "_invoke_json", lambda *args: {**receipt, "branch": ""})
    with pytest.raises(module.ContractError, match="invalid branch state"):
        module.c24_context(tmp_path, SCRIPTS / "resolve-repo-context.py")


def test_c26_detached_check_reports_pending_without_identity_failure(tmp_path, monkeypatch, capsys):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_detached_check")
    common = tmp_path / "common"
    common.mkdir()
    git_context(monkeypatch, module, common)
    monkeypatch.setattr(module, "c24_context", lambda root, resolver: {
        "repo_root": str(root), "repository_id": "github:o/r", "git_common_dir": str(common), "branch": None,
        "head_sha": "1" * 40, "coordination_paths": {"root": str(common / "dev-graph")},
    })
    monkeypatch.setattr(module, "c12_lifecycle_facts", lambda *args: facts())
    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "G.md").write_text(markdown("G"), encoding="utf-8")
    graph = tmp_path / "graph.json"
    graph.write_text(json.dumps({"graph_revision": 1, "nodes": [{
        "graph_node_id": "G", "artifact_kind": "task", "status": "active", "tracker_binding": "none",
        "file_path": "tasks/G.md", "pull_request_linkages": [],
        "completion_evidence": {"policy": "linked_pr_merged_all", "status": "in_progress", "evidence_refs": []},
    }]}), encoding="utf-8")
    code, result = call_main(module, monkeypatch, capsys, "--repo-root", tmp_path, "--graph", graph, "--graph-node-id", "G",
                             "--repo", "o/r", "--pr", "1", "--mode", "check")
    assert code == 1 and result["policy_decision"] == "pending"
    assert result["worktree_decision"]["branch"] is None
    assert result["required_pr_decisions"][0]["linkage"]["marker_verified"] is True
    assert result["conflicts"] == ["worktree is not clean and synchronized on the remote default branch"]


def test_c26_requires_unique_marker_and_exact_bound_issue_closing_reference(tmp_path, monkeypatch):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_linkage")
    node = {"graph_node_id": "G", "tracker_binding": "github", "issue_linkage": {"repo": "o/r", "issue_number": 9}}
    pr = facts(closing=[{"number": 9, "repository": "o/r"}])["pull_request"]
    assert module._linkage_decision(node, "o/r", pr)["eligible"] is True
    assert module._linkage_decision(node, "o/r", {**pr, "body": "dev-graph: G\ndev-graph: G\n"})["marker_verified"] is False
    wrong = {**pr, "closingIssuesReferences": [{"number": 9, "repository": "someone/else"}]}
    assert module._linkage_decision(node, "o/r", wrong)["closing_reference_verified"] is False

    # gh:pr gate を持たない Beads task は「未検証」であって C28 の失敗ではない。
    beads_node = {"graph_node_id": "G", "tracker_binding": "beads", "beads_linkage": {"bd_issue_id": "B1"}}
    monkeypatch.setattr(module, "_invoke_json", lambda *args: (_ for _ in ()).throw(
        module.ContractError("C28 gh:pr gate check failed (1): gh:pr gate does not exist")))
    assert module._beads_gate_verified(tmp_path, tmp_path / "bridge.py", beads_node, 1) is False


def test_c26_writer_consumer_cli_route_creates_receipt(tmp_path):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_consumer")
    request = tmp_path / "request.json"
    receipt = tmp_path / "receipt.json"
    request.write_text('{"request_digest":"abc"}', encoding="utf-8")
    consumer = tmp_path / "consumer.py"
    consumer.write_text(
        "import argparse,json\n"
        "p=argparse.ArgumentParser();p.add_argument('--operation');p.add_argument('--request');p.add_argument('--receipt');a=p.parse_args()\n"
        "open(a.receipt,'w').write(json.dumps({'owner':'C02/run-dev-graph-node','operation':a.operation,'status':'applied'}))\n"
        "print(json.dumps({'ok':True,'operation':a.operation}))\n",
        encoding="utf-8",
    )
    module._consume_writer(tmp_path, consumer, request, receipt)
    value = json.loads(receipt.read_text(encoding="utf-8"))
    assert value["owner"] == "C02/run-dev-graph-node"
    assert value["operation"] == "apply-lifecycle-request"


def test_c02_apply_lifecycle_request_is_typed_and_crash_retry_idempotent(tmp_path):
    root, graph, artifact, node_id = lifecycle_workspace(tmp_path)
    body_before = artifact.read_text(encoding="utf-8").split("\n---\n", 1)[1]
    coordination = root / ".git" / "dev-graph" / "completion-receipts"
    coordination.mkdir(parents=True)
    request_path, receipt_path = coordination / "request.json", coordination / "receipt.json"
    request = lifecycle_request(root, graph, artifact, node_id)
    request_path.write_text(json.dumps(request), encoding="utf-8")

    code, receipt = consume(root, request_path, receipt_path)
    assert code == 0, receipt
    assert receipt == json.loads(receipt_path.read_text(encoding="utf-8"))
    assert (receipt["owner"], receipt["operation"], receipt["status"], receipt["idempotent"]) == (
        "C02/run-dev-graph-node", "apply-lifecycle-request", "applied", False)
    assert (receipt["request_digest"], receipt["graph_revision_after"]) == (request["request_digest"], 2)
    assert receipt["graph_sha256_after"] == hashlib.sha256(graph.read_bytes()).hexdigest()
    assert receipt["task_artifact_sha256_after"] == hashlib.sha256(artifact.read_bytes()).hexdigest()
    saved = json.loads(graph.read_text(encoding="utf-8"))["nodes"][0]
    assert (saved["status"], saved["completion_evidence"]["status"], saved["evaluation_status"]) == ("done", "done", "pass")
    assert saved["pull_request_linkages"] == request["task_patch"]["set"]["pull_request_linkages"]
    text = artifact.read_text(encoding="utf-8")
    assert 'status: "done"' in text and text.split("\n---\n", 1)[1] == body_before, "completion must not touch the body"
    assert (root / receipt["node_receipt_path"]).is_file()
    validated = subprocess.run([sys.executable, "-B", str(SCRIPTS / "validate-graph-schema.py"), "--graph", str(graph),
                                "--repo-root", str(root)], capture_output=True, text=True, check=False)
    assert validated.returncode == 0, validated.stdout

    # receipt を書く前に落ちた retry: graph は既に revision+1 の完了状態なので、書き直さず idempotent な receipt だけ返す。
    receipt_path.unlink()
    graph_bytes = graph.read_bytes()
    code, repeated = consume(root, request_path, receipt_path)
    assert code == 0 and repeated["idempotent"] is True and repeated["node_receipt_path"] is None
    assert graph.read_bytes() == graph_bytes and repeated["graph_sha256_after"] == receipt["graph_sha256_after"]


def test_c02_apply_lifecycle_request_refuses_foreign_paths_tampering_and_moved_before_image(tmp_path):
    root, graph, artifact, node_id = lifecycle_workspace(tmp_path)
    coordination = root / ".git" / "dev-graph" / "completion-receipts"
    coordination.mkdir(parents=True)
    request = lifecycle_request(root, graph, artifact, node_id)
    outside = root / ".dev-graph" / "cache" / "request.json"
    outside.write_text(json.dumps(request), encoding="utf-8")
    code, report = consume(root, outside, coordination / "receipt.json")
    assert (code, report["code"]) == (1, "lifecycle_path_outside_authority")

    request_path, receipt_path = coordination / "request.json", coordination / "receipt.json"
    cases = {
        "lifecycle_request_invalid": {**request, "event_key": "o/r#task:other#policy:test"},  # digest no longer matches
        "feature_rollup_not_supported": {**request, "feature_patch": {"graph_node_id": "feature-x"}},
    }
    for expected, tampered in cases.items():
        if expected == "feature_rollup_not_supported":
            tampered["request_digest"] = hashlib.sha256(json.dumps(
                {key: value for key, value in tampered.items() if key != "request_digest"},
                ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        request_path.write_text(json.dumps(tampered), encoding="utf-8")
        code, report = consume(root, request_path, receipt_path)
        assert (code, report["code"]) == (1, expected), report

    request_path.write_text(json.dumps(request), encoding="utf-8")
    artifact.write_text(artifact.read_text(encoding="utf-8") + "\n追記。\n", encoding="utf-8")
    graph_bytes = graph.read_bytes()
    code, report = consume(root, request_path, receipt_path)
    assert (code, report["code"]) == (1, "lifecycle_before_image_mismatch")
    assert graph.read_bytes() == graph_bytes and not receipt_path.exists()


def test_c02_apply_lifecycle_request_keeps_package_member_frontmatter_owned_by_the_planner(tmp_path, monkeypatch):
    # exact-13 member の task Markdown は system-dev-planner の frontmatter で C02 の 46 key を持たない。完了は
    # その file を C02 の形へ作り直さず status 行だけを置き換え、宣言の無い key は増やさない。
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent))
    import test_register_package as package

    root, graph, _, _ = lifecycle_workspace(tmp_path)
    saved = json.loads(graph.read_text(encoding="utf-8"))
    saved["nodes"] += [package.feature_node(), *(package.task_node(index) for index in range(13))]
    graph.write_text(json.dumps(saved), encoding="utf-8")
    member = root / "tasks" / "feature-1" / "p01.md"
    member.parent.mkdir()
    front = 'graph_node_id: "task-P01"\nphase_ref: "P01"\nstatus: "active"\nplanner_note: "keep"\n'
    body = f"# P01\n\n## 検証方法\n\n{VERIFICATION}\n"
    member.write_text(f"---\n{front}---\n{body}", encoding="utf-8")
    coordination = root / ".git" / "dev-graph" / "completion-receipts"
    coordination.mkdir(parents=True)
    request_path, receipt_path = coordination / "request.json", coordination / "receipt.json"
    request_path.write_text(json.dumps(lifecycle_request(root, graph, member, "task-P01")), encoding="utf-8")

    code, receipt = consume(root, request_path, receipt_path)
    assert code == 0, receipt
    assert member.read_text(encoding="utf-8") == f"---\n{front.replace('active', 'done')}---\n{body}"
    assert receipt["task_artifact_sha256_after"] == hashlib.sha256(member.read_bytes()).hexdigest()
    durable = next(node for node in json.loads(graph.read_text(encoding="utf-8"))["nodes"] if node["graph_node_id"] == "task-P01")
    assert (durable["status"], durable["phase_ref"], durable["completion_evidence"]["status"]) == ("done", "P01", "done")


def test_c26_uses_default_c02_consumer_without_cli_injection(tmp_path, monkeypatch, capsys):
    root, graph, _, node_id = lifecycle_workspace(tmp_path)
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_default_consumer")
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    actual_run = module.run
    git_context(monkeypatch, module, root / ".git")
    # git の照会は fixture で固定し、既定 consumer (build-graph-node.py) の起動だけを本物で通す。
    monkeypatch.setattr(module, "run", lambda argv, *args, **kwargs: (
        actual_run(argv, *args, **kwargs) if any(str(part).endswith("build-graph-node.py") for part in argv)
        else SimpleNamespace(returncode=0, stdout="", stderr="")))
    monkeypatch.setattr(module, "c12_lifecycle_facts", lambda *args: facts(node_id))
    args = ("--repo-root", root, "--graph", graph, "--graph-node-id", node_id, "--repo", "o/r", "--pr", "1")

    code, completed = call_main(module, monkeypatch, capsys, *args)
    assert code == 0, completed
    assert completed["policy_decision"] == "complete"
    assert completed["completion_step_ledger"]["c02_writer"] == "applied"
    assert completed["completion_step_ledger"]["completion_event"] == "applied"
    assert completed["local_patch"]["operation"] == "apply-lifecycle-request"
    assert completed["completion_event"]["graph_node_id"] == node_id
    saved = json.loads(graph.read_text(encoding="utf-8"))
    assert saved["nodes"][0]["status"] == "done"

    code, repeated = call_main(module, monkeypatch, capsys, *args)
    assert code == 0 and repeated["policy_decision"] == "complete"
    assert json.loads(graph.read_text(encoding="utf-8"))["graph_revision"] == saved["graph_revision"]

    def with_new_merge(_root, _bridge, _repo, number):
        result = facts(node_id)
        if number == 2:
            result["pull_request"].update(number=2, url="https://example.test/o/r/pull/2", mergeCommit={"oid": "4" * 40})
        return result

    monkeypatch.setattr(module, "c12_lifecycle_facts", with_new_merge)
    code, extended = call_main(module, monkeypatch, capsys, *args[:-1], "2")
    assert code == 0 and extended["policy_decision"] == "complete"
    assert extended["completion_event"]["event_key"] != completed["completion_event"]["event_key"]
    final = json.loads(graph.read_text(encoding="utf-8"))["nodes"][0]
    assert "https://example.test/o/r/pull/2" in final["completion_evidence"]["evidence_refs"]
    assert [link["pr_number"] for link in final["pull_request_linkages"]] == [1, 2]
    ledger = json.loads((root / ".git/dev-graph/events.json").read_text(encoding="utf-8"))
    assert len(ledger["events"]) == 2


def test_c26_backfill_done_uses_stored_verified_merge_and_is_idempotent(tmp_path, monkeypatch, capsys):
    root, graph, artifact, node_id = lifecycle_workspace(tmp_path)
    coordination = root / ".git" / "dev-graph" / "completion-receipts"
    coordination.mkdir(parents=True)
    request_path = coordination / "request.json"
    request_path.write_text(json.dumps(lifecycle_request(root, graph, artifact, node_id)), encoding="utf-8")
    assert consume(root, request_path, coordination / "receipt.json")[0] == 0

    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_backfill_done")
    common = root / ".git"
    monkeypatch.setattr(module, "c24_context", lambda root_path, resolver: {
        "repo_root": str(root_path), "repository_id": "github:o/r", "git_common_dir": str(common), "branch": None,
        "head_sha": "3" * 40, "coordination_paths": {"root": str(common / "dev-graph")},
    })
    args = ("--repo-root", root, "--graph", graph, "--graph-node-id", node_id, "--mode", "backfill-done",
            "--repo", "o/r", "--pr", "1")

    def completion_events() -> list[dict]:
        ledger = json.loads((common / "dev-graph" / "events.json").read_text(encoding="utf-8"))
        return [event for event in ledger["events"] if event.get("graph_node_id") == node_id]

    code, result = call_main(module, monkeypatch, capsys, *args)
    assert code == 0, result
    assert result["backfill_mode"] == "verified_existing_done"
    assert result["completion_step_ledger"]["c02_writer"] == "verified_existing"
    assert result["completion_event"]["backfilled_from_durable_completion"] is True
    assert len(completion_events()) == 1
    code, repeated = call_main(module, monkeypatch, capsys, *args)
    assert code == 0 and repeated["completion_event"]["event_key"] == result["completion_event"]["event_key"]
    assert len(completion_events()) == 1

    (common / "dev-graph" / "leases.json").write_text(json.dumps(
        {"schema_version": "1.1", "leases": [{"graph_node_id": node_id, "state": "pending_merge"}]}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [str(module.__file__), *map(str, args)])
    with pytest.raises(module.ContractError, match="active common-dir lease"):
        module.main()


def test_c26_local_first_transaction_calls_c27_before_beads_and_is_idempotent(tmp_path, monkeypatch, capsys):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_transaction")
    common = tmp_path / "common"
    common.mkdir()
    git_context(monkeypatch, module, common)
    monkeypatch.setattr(module, "c12_lifecycle_facts", lambda *args: facts())
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    artifact = tasks / "G.md"
    artifact.write_text(markdown("G"), encoding="utf-8")
    node = {
        "graph_node_id": "G", "artifact_kind": "task", "status": "active", "tracker_binding": "beads",
        "file_path": "tasks/G.md", "completion_evidence": {"policy": "linked_pr_merged_all", "status": "in_progress", "evidence_refs": []},
        "beads_linkage": {"bd_issue_id": "B1"}, "execution_contexts": [{"state": "pending_review"}],
    }
    graph = tmp_path / "graph.json"
    graph.write_text(json.dumps({"graph_revision": 4, "nodes": [node]}), encoding="utf-8")
    original = graph.read_bytes()
    args = ("--repo-root", tmp_path, "--graph", graph, "--graph-node-id", "G", "--repo", "o/r", "--pr", "1")
    # --writer-request-only は既定の C02 consumer を起動せず、request を書いて止まる。
    code, pending = call_main(module, monkeypatch, capsys, *args, "--writer-request-only")
    assert code == 0 and pending["policy_decision"] == "writer_pending"
    assert graph.read_bytes() == original
    request = pending["writer_request"]
    assert Path(pending["writer_request_path"]).is_file(), "C02 request must have a concrete consumable path"

    updated = json.loads(graph.read_text(encoding="utf-8"))
    updated["graph_revision"] = 5
    updated["nodes"][0].update(request["task_patch"]["set"])
    graph.write_text(json.dumps(updated), encoding="utf-8")
    artifact.write_text(markdown("G", status="done"), encoding="utf-8")
    writer = tmp_path / "writer.json"
    writer.write_text(json.dumps({
        "owner": "C02/run-dev-graph-node", "operation": "apply-lifecycle-request", "status": "applied",
        "event_key": request["event_key"], "graph_node_id": "G", "request_digest": request["request_digest"],
        "graph_sha256_after": hashlib.sha256(graph.read_bytes()).hexdigest(), "graph_revision_after": 5,
        "task_artifact_sha256_after": hashlib.sha256(artifact.read_bytes()).hexdigest(),
    }), encoding="utf-8")
    order: list[str] = []
    def release_failure(*args):
        order.append("C27-fail")
        raise module.ContractError("lease unavailable")
    monkeypatch.setattr(module, "_invoke_system_release", release_failure)
    monkeypatch.setattr(module, "_invoke_bd_close", lambda *args: pytest.fail("Beads close must not run before C27 succeeds"))
    code, completed = call_main(module, monkeypatch, capsys, *args, "--writer-receipt", writer)
    assert code == 1 and completed["policy_decision"] == "pending_retry"
    assert completed["completion_step_ledger"]["system_release"] == "pending_retry"
    event_ledger = json.loads((common / "dev-graph" / "events.json").read_text(encoding="utf-8"))
    assert event_ledger["events"][0]["repository_id"] == "github:o/r"

    monkeypatch.setattr(module, "_invoke_system_release", lambda *args: order.append("C27") or {"lease": {"state": "released", "completion_event_key": request["event_key"]}})
    def beads_failure(*args):
        order.append("C28-fail")
        raise module.ContractError("beads unavailable")
    monkeypatch.setattr(module, "_invoke_bd_close", beads_failure)
    code, completed = call_main(module, monkeypatch, capsys, *args)
    assert code == 1 and completed["completion_step_ledger"]["system_release"] == "applied"
    assert completed["completion_step_ledger"]["beads_close"] == "pending_retry"

    monkeypatch.setattr(module, "_invoke_bd_close", lambda *args: order.append("C28") or {"op": "close", "result": {"status": "closed"}})
    code, completed = call_main(module, monkeypatch, capsys, *args)
    assert code == 0 and completed["policy_decision"] == "complete"
    assert completed["completion_step_ledger"] == {
        "event_key": request["event_key"], "c02_writer": "applied", "completion_event": "applied",
        "system_release": "applied", "beads_close": "applied",
    }
    assert order == ["C27-fail", "C27", "C28-fail", "C28"], "C27 local release must precede the final external Beads projection"
    case_variant = tuple("O/R" if arg == "o/r" else arg for arg in args)
    code, repeated = call_main(module, monkeypatch, capsys, *case_variant)
    assert code == 0 and repeated["policy_decision"] == "complete" and order == ["C27-fail", "C27", "C28-fail", "C28"]
    assert repeated["completion_event"]["event_key"] == request["event_key"]


def test_c26_same_merged_set_has_one_event_key_across_repositories(tmp_path, monkeypatch, capsys):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_cross_repository")
    common = tmp_path / "common"
    common.mkdir()
    git_context(monkeypatch, module, common)
    monkeypatch.setattr(module, "_completion_policy", lambda root: "any")
    (tmp_path / "G.md").write_text(markdown("G"), encoding="utf-8")
    graph = tmp_path / "graph.json"

    def read_facts(root, bridge, repo, number):
        result = facts()
        result["repository"] = repo
        result["pull_request"].update(number=number, url=f"https://example.test/{repo}/pull/{number}")
        if repo == "other/open":
            result["pull_request"].update(state="OPEN", merged=False, mergedAt=None, mergeCommit=None)
        return result

    monkeypatch.setattr(module, "c12_lifecycle_facts", read_facts)
    linkages = [{"repo": "O/R", "pr_number": 1}, {"repo": "other/merged", "pr_number": 2}]
    node = {"graph_node_id": "G", "artifact_kind": "task", "status": "active", "tracker_binding": "none",
            "file_path": "G.md", "pull_request_linkages": linkages}
    args = ("--repo-root", tmp_path, "--graph", graph, "--graph-node-id", "G", "--mode", "check")
    graph.write_text(json.dumps({"graph_revision": 1, "nodes": [node]}), encoding="utf-8")
    code, first = call_main(module, monkeypatch, capsys, *args, "--repo", "o/r", "--pr", "1")
    assert code == 0, first

    linkages.append({"repo": "other/open", "pr_number": 3})
    graph.write_text(json.dumps({"graph_revision": 2, "nodes": [node]}), encoding="utf-8")
    code, second = call_main(module, monkeypatch, capsys, *args, "--repo", "other/merged", "--pr", "2")
    assert code == 0, second
    assert second["writer_request"]["event_key"] == first["writer_request"]["event_key"]
    assert len(second["required_pr_decisions"]) == 3
    assert {item["repo"] for item in second["writer_request"]["task_patch"]["set"]["pull_request_linkages"]} >= {"O/R"}


def _legacy_key(repo, *members, policy="all", node_id="G"):
    digest = hashlib.sha256("\0".join((policy, *members)).encode()).hexdigest()
    return f"{repo}#task:{node_id}#policy:{digest}", digest


def test_c26_inherits_completed_legacy_backfill_with_casefolded_pr_order(tmp_path):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_backfill_key")
    members = [("Acme/Z", 3, "a" * 40, True), ("acme/a", 6, "b" * 40, True)]
    legacy, digest = _legacy_key("Acme/Z", f"acme/a#6#{'b' * 40}#True", f"Acme/Z#3#{'a' * 40}#True")
    event = {"type": "completion", "repository_id": "repo", "graph_node_id": "G",
             "event_key": legacy, "policy_digest": digest}
    # No live PR observations: this exercises only the old backfill-key path.
    assert module._completion_identity("G", "all", members, [event], repository_id="repo",
                                        transaction_dir=tmp_path) == (legacy, digest)


def test_c26_reports_both_pending_records_without_adopting_wrongly_named_record(tmp_path):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_duplicate_pending")
    members = [("O/R", 1, "a" * 40, True)]
    legacy, _ = _legacy_key("O/R", f"O/R#1#{'a' * 40}#True")
    current, _ = _legacy_key("o/r", f"o/r#1#{'a' * 40}#True")
    files = []
    for key, status, stamp in ((legacy, "event_applied", "2026-12-15T02:00:00Z"),
                               (current, "pending_writer", "2026-12-16T01:00:00Z")):
        path = tmp_path / (hashlib.sha256(key.encode()).hexdigest() + ".json")
        path.write_text(json.dumps({"event_key": key, "graph_node_id": "G", "status": status, "created_at": stamp}))
        files.append(path)
    with pytest.raises(module.ContractError, match="multiple matching pending") as exc:
        module._completion_identity("G", "all", members, [], repository_id="repo", transaction_dir=tmp_path)
    assert all(path.name in str(exc.value) for path in files)
    assert "event_applied" in str(exc.value) and "2026-12-16T01:00:00Z" in str(exc.value)
    wrong_path = tmp_path / ("0" * 64 + ".json")
    files[0].rename(wrong_path)
    selected, _ = module._completion_identity("G", "all", members, [], repository_id="repo", transaction_dir=tmp_path)
    assert selected == current and wrong_path.is_file()


def test_c26_serializes_writers_in_the_common_git_directory(tmp_path, monkeypatch, capsys):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_duplicate_writer")
    coord = tmp_path / "common" / "dev-graph"
    coord.mkdir(parents=True)
    git_context(monkeypatch, module, coord.parent)
    monkeypatch.setattr(module, "_run", lambda *args: pytest.fail("another C26 already holds the write lock"))
    with (coord / "completion.lock").open("a+b") as stream, module.lock_stream(stream):
        with pytest.raises(module.ContractError, match="another C26 completion is running"):
            call_main(module, monkeypatch, capsys, "--repo-root", tmp_path, "--mode", "backfill-done")


def windows(monkeypatch, common, locking) -> None:
    """Run lock_stream's Windows branch against a recording msvcrt.locking."""
    monkeypatch.setattr(common, "os", SimpleNamespace(name="nt", lseek=os.lseek, SEEK_SET=os.SEEK_SET, SEEK_CUR=os.SEEK_CUR))
    monkeypatch.setitem(sys.modules, "msvcrt", SimpleNamespace(LK_NBLCK=2, LK_NBRLCK=4, LK_UNLCK=0, locking=locking))


def posix(monkeypatch, common, flock) -> None:
    """Run lock_stream's POSIX branch against a recording fcntl.flock."""
    monkeypatch.setattr(common, "os", SimpleNamespace(name="posix"))
    monkeypatch.setitem(sys.modules, "fcntl", SimpleNamespace(LOCK_SH=1, LOCK_EX=2, LOCK_NB=4, LOCK_UN=8, flock=flock))


def test_dev_graph_lock_uses_the_first_byte_on_windows(tmp_path, monkeypatch):
    import _common as common

    calls = []

    def locking(fd, mode, count):
        calls.append((os.lseek(fd, 0, os.SEEK_CUR), mode, count))
        if len(calls) <= 2:
            raise OSError(errno.EACCES, "file region locked")

    windows(monkeypatch, common, locking)
    monkeypatch.setattr(common, "time", SimpleNamespace(sleep=lambda _: None))
    path = tmp_path / "lock"
    path.write_bytes(b"fixture")
    with path.open("a+b") as writer:
        writer.seek(0, os.SEEK_END)
        with pytest.raises(BlockingIOError), common.lock_stream(writer, blocking=False):
            pytest.fail("the contested lock was acquired")
    with path.open("rb") as reader:
        with pytest.raises(RuntimeError, match="abort"), common.lock_stream(reader, shared=True):
            reader.seek(1)
            raise RuntimeError("abort")
        assert not reader.closed
    assert calls == [(0, 2, 1), (0, 4, 1), (0, 4, 1), (0, 0, 1)]
    assert path.read_bytes() == b"fixture"


def test_windows_lock_keeps_the_position_of_a_buffered_reader(tmp_path, monkeypatch):
    import _common as common

    calls = []
    windows(monkeypatch, common, lambda fd, mode, count: calls.append((os.lseek(fd, 0, os.SEEK_CUR), mode, count)))
    path = tmp_path / "lock"
    path.write_bytes(b"fixture")
    with path.open("rb") as reader:
        # The first read buffers the whole file, so the descriptor is at the end
        # while the stream reports position 1.
        assert reader.read(1) == b"f" and os.lseek(reader.fileno(), 0, os.SEEK_CUR) == 7
        with common.lock_stream(reader, shared=True):
            assert reader.read(2) == b"ix"
        assert reader.read() == b"ture"
    assert calls == [(0, 4, 1), (0, 0, 1)]


@pytest.mark.parametrize("platform", ["nt", "posix"])
def test_a_failed_release_does_not_hide_the_error_from_the_body(tmp_path, monkeypatch, platform):
    import _common as common

    def fail_release(fd, mode, *count):
        if mode in (0, 8):
            raise OSError(errno.EBADF, "release failed")

    (windows if platform == "nt" else posix)(monkeypatch, common, fail_release)
    with (tmp_path / "lock").open("a+b") as stream:
        with pytest.raises(RuntimeError, match="abort"), common.lock_stream(stream):
            raise RuntimeError("abort")
        with pytest.raises(OSError, match="release failed"), common.lock_stream(stream):
            pass


def test_posix_lock_releases_after_the_body_returns_or_raises(tmp_path, monkeypatch):
    import _common as common

    calls = []
    posix(monkeypatch, common, lambda fd, operation: calls.append((fd, operation)))
    with (tmp_path / "lock").open("a+b") as stream:
        fd = stream.fileno()
        with common.lock_stream(stream):
            assert calls == [(fd, 2)]
        with pytest.raises(RuntimeError, match="abort"), common.lock_stream(stream, shared=True, blocking=False):
            assert calls[-1] == (fd, 1 | 4)
            raise RuntimeError("abort")
    assert calls == [(fd, 2), (fd, 8), (fd, 1 | 4), (fd, 8)]


def test_posix_lock_that_loses_reports_busy_without_releasing(tmp_path, monkeypatch):
    import _common as common

    calls = []

    def flock(fd, operation):
        calls.append(operation)
        raise BlockingIOError(errno.EWOULDBLOCK, "held elsewhere")

    posix(monkeypatch, common, flock)
    with (tmp_path / "lock").open("a+b") as stream:
        with pytest.raises(common.LockBusyError), common.lock_stream(stream, blocking=False):
            pytest.fail("the contested lock was acquired")
    assert calls == [2 | 4]


@pytest.fixture
def other_lock(tmp_path):
    """Hold a second lock that the body of a writer then fails to take."""
    import _common as common

    path = tmp_path / "other.lock"
    with path.open("a+b") as stream, common.lock_stream(stream):
        yield path


def take(path: Path) -> None:
    import _common as common

    with path.open("a+b") as stream, common.lock_stream(stream, blocking=False):
        pytest.fail(f"{path.name} was taken while another holder had it")


def c02_writer(tmp_path, monkeypatch, script: str, body):
    module = load(SCRIPTS / f"{script}.py", f"i2_{script.replace('-', '_')}")
    graph = tmp_path / "graph.json"
    if script == "build-merged-graph":
        monkeypatch.setattr(module, "atomic_json", lambda *args: body())
        return graph.with_name(f".{graph.name}.register.lock"), lambda: module._write_under_c02_lock(graph, {})

    def write():
        with module._single_writer(graph):
            body()

    return graph.with_name(f".{graph.name}.register.lock"), write


def c26_writer(tmp_path, monkeypatch, capsys, body):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "i2_reconcile_github_lifecycle")
    coord = tmp_path / "common" / "dev-graph"
    coord.mkdir(parents=True, exist_ok=True)
    git_context(monkeypatch, module, coord.parent)
    monkeypatch.setattr(module, "_run", lambda *args: body())
    return coord / "completion.lock", lambda: call_main(module, monkeypatch, capsys, "--repo-root", tmp_path, "--mode", "backfill-done")


@pytest.mark.parametrize(
    ("writer", "busy"),
    [
        ("build-graph-node", "writer_busy: another C02 writer holds .graph.json.register.lock"),
        ("register-package", "registration writer is already active"),
        ("build-merged-graph", "another C02 writer holds .graph.json.register.lock"),
        ("reconcile-github-lifecycle", "another C26 completion is running"),
    ],
)
def test_only_the_writer_lock_itself_is_reported_as_busy(tmp_path, monkeypatch, capsys, other_lock, writer, busy):
    import _common as common

    def start(body):
        if writer == "reconcile-github-lifecycle":
            return c26_writer(tmp_path, monkeypatch, capsys, body)
        return c02_writer(tmp_path, monkeypatch, writer, body)

    lock_path, write = start(lambda: take(other_lock))
    with pytest.raises(common.LockBusyError) as inner:
        write()
    assert not isinstance(inner.value, common.ContractError)
    lock_path, write = start(lambda: pytest.fail("the writer ran while its lock was held"))
    with lock_path.open("a+b") as stream, common.lock_stream(stream):
        with pytest.raises(common.ContractError, match=busy) as contention:
            write()
    assert isinstance(contention.value.__cause__, common.LockBusyError)


def test_documents_describe_the_lock_by_its_shared_helper():
    stale = [
        f"{doc.relative_to(PLUGIN)}:{number}"
        for doc in sorted(PLUGIN.rglob("*.md"))
        for number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1)
        if "fcntl" in line and not ("_common.lock_stream" in line and "msvcrt" in line)
    ]
    assert stale == [], "describe the lock as _common.lock_stream with both platform backends"


def test_locking_commands_import_without_fcntl(monkeypatch):
    # A module imported earlier in the run would hide a top-level fcntl import.
    monkeypatch.delitem(sys.modules, "_common", raising=False)
    monkeypatch.setitem(sys.modules, "fcntl", None)
    for script in ("build-graph-node", "build-merged-graph", "manage-worktree-lease",
                   "reconcile-github-lifecycle", "register-package"):
        assert callable(load(SCRIPTS / f"{script}.py", f"startup_{script}").main)
    assert callable(load(PLUGIN / "hooks/reconcile-task-lifecycle.py", "startup_lifecycle_hook").main)


def test_c26_waits_for_lease_writer_before_reading_and_appending(tmp_path):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_lease_writer_contention")
    path = tmp_path / "events.json"
    prior = {"type": "completion", "event_key": "prior"}
    incoming = {"type": "completion", "event_key": "incoming"}
    module.atomic_json(path, {"schema_version": "1.0", "events": [prior]})
    attempted = threading.Event()

    def append():
        attempted.set()
        return module._append_completion_event(path, incoming)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with (tmp_path / "leases.lock").open("a+b") as stream, module.lock_stream(stream):
            result = pool.submit(append)
            assert attempted.wait(2)
            with pytest.raises(TimeoutError):
                result.result(timeout=0.2)
            prior["consumed_at"] = "2026-12-16T00:00:00Z"
            module.atomic_json(path, {"schema_version": "1.0", "events": [prior]})
        assert result.result(timeout=2) == incoming
    assert module.load_json(path)["events"] == [prior, incoming]


def test_c26_append_preserves_c27_event_consumption_during_reconciliation(tmp_path, monkeypatch, capsys):
    root, graph, _, node_id = lifecycle_workspace(tmp_path)
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_event_ledger_race")
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    actual_run = module.run
    git_context(monkeypatch, module, root / ".git")
    monkeypatch.setattr(module, "run", lambda argv, *args, **kwargs: (
        actual_run(argv, *args, **kwargs) if any(str(part).endswith("build-graph-node.py") for part in argv)
        else SimpleNamespace(returncode=0, stdout="", stderr="")))
    resolver = subprocess.run([sys.executable, "-B", str(SCRIPTS / "resolve-repo-context.py"),
                               "--repo-root", str(root), "--mode", "read"], check=True, text=True,
                              capture_output=True, cwd=root)
    repo_id = json.loads(resolver.stdout)["repository_id"]
    coord = root / ".git/dev-graph"
    coord.mkdir(exist_ok=True)
    events_path = coord / "events.json"
    prior = {"type": "completion", "event_key": "prior", "graph_node_id": "other",
             "repository_id": repo_id, "merge_commit_sha": "3" * 40, "policy_digest": "known"}
    events_path.write_text(json.dumps({"schema_version": "1.0", "events": [prior]}))
    (coord / "leases.json").write_text(json.dumps({"schema_version": "1.1", "leases": [
        {"graph_node_id": "other", "state": "pending_review"},
    ]}))

    def facts_after_c27(*args):
        # C26 has read the ledger. Another process now consumes a prior event via C27.
        release = subprocess.run([sys.executable, "-B", str(SCRIPTS / "manage-worktree-lease.py"),
                                   "--repo-root", str(root), "--op", "system-release", "--graph-node-id",
                                   "other", "--completion-event-key", "prior"], cwd=root, text=True,
                                 capture_output=True, timeout=10)
        assert release.returncode == 0, release.stderr
        assert json.loads(release.stdout)["lease"]["state"] == "released"
        return facts(node_id)

    monkeypatch.setattr(module, "c12_lifecycle_facts", facts_after_c27)
    code, result = call_main(module, monkeypatch, capsys, "--repo-root", root, "--graph", graph,
                             "--graph-node-id", node_id, "--repo", "o/r", "--pr", "1")
    assert code == 0 and result["policy_decision"] == "complete"
    consumed, completed = json.loads(events_path.read_text())["events"]
    assert consumed["event_key"] == "prior" and consumed["consumed_at"]
    assert completed == result["completion_event"]


def test_c26_only_inherits_matching_legacy_event_when_node_has_multiple_completions(tmp_path, monkeypatch, capsys):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_legacy_event")
    common = tmp_path / "common"
    events_path = common / "dev-graph" / "events.json"
    events_path.parent.mkdir(parents=True)
    git_context(monkeypatch, module, common)
    monkeypatch.setattr(module, "c12_lifecycle_facts", lambda root, bridge, repo, number: {
        **facts(), "repository": repo,
        "pull_request": {**facts()["pull_request"], "number": number},
    })
    (tmp_path / "G.md").write_text(markdown("G", status="done"), encoding="utf-8")
    graph = tmp_path / "graph.json"
    node = {"graph_node_id": "G", "artifact_kind": "task", "status": "done", "tracker_binding": "none",
            "file_path": "G.md", "pull_request_linkages": [{"repo": "O/R", "pr_number": 1}]}
    graph.write_text(json.dumps({"graph_revision": 1, "nodes": [node]}), encoding="utf-8")

    old_key, old_digest = _legacy_key("O/R", f"O/R#1#{'2' * 40}#True")
    other_key, other_digest = _legacy_key("O/R", f"O/R#9#{'2' * 40}#True")
    events_path.write_text(json.dumps({"events": [
        {"type": "completion", "graph_node_id": "G", "repository_id": "github:o/r",
         "policy_digest": digest, "event_key": key} for key, digest in (
             (other_key, other_digest), (old_key, old_digest))
    ]}), encoding="utf-8")
    args = ("--repo-root", tmp_path, "--graph", graph, "--graph-node-id", "G", "--mode", "check")
    code, same = call_main(module, monkeypatch, capsys, *args, "--repo", "o/r", "--pr", "1")
    assert code == 0
    assert same["writer_request"]["event_key"] == old_key
    code, extended = call_main(module, monkeypatch, capsys, *args, "--repo", "o/r", "--pr", "2")
    assert code == 0
    assert extended["writer_request"]["event_key"] not in {old_key, other_key}


def test_c26_resumes_legacy_pending_transaction_before_node_is_done(tmp_path, monkeypatch, capsys):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_legacy_pending")
    common = tmp_path / "common"
    receipts = common / "dev-graph" / "completion-receipts"
    receipts.mkdir(parents=True)
    git_context(monkeypatch, module, common)
    monkeypatch.setattr(module, "c12_lifecycle_facts", lambda *args: facts())
    (tmp_path / "G.md").write_text(markdown("G"), encoding="utf-8")
    graph = tmp_path / "graph.json"
    graph.write_text(json.dumps({"graph_revision": 1, "nodes": [{
        "graph_node_id": "G", "artifact_kind": "task", "status": "active",
        "tracker_binding": "none", "file_path": "G.md",
    }]}), encoding="utf-8")
    args = ("--repo-root", tmp_path, "--graph", graph, "--graph-node-id", "G", "--repo", "o/r", "--pr", "1")
    code, planned = call_main(module, monkeypatch, capsys, *args, "--mode", "check")
    assert code == 0
    old_key, _ = _legacy_key("O/R", f"O/R#1#{'2' * 40}#True")
    request = {**planned["writer_request"], "event_key": old_key}
    request.pop("request_digest")
    request["request_digest"] = hashlib.sha256(
        json.dumps(request, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    receipt = receipts / (hashlib.sha256(old_key.encode()).hexdigest() + ".json")
    receipt.write_text(json.dumps({"status": "pending_writer", "graph_node_id": "G", "event_key": old_key,
                                   "writer_request": request, "steps": {"event_key": old_key}}))
    code, resumed = call_main(module, monkeypatch, capsys, *args, "--writer-request-only")
    assert code == 0 and resumed["writer_request"] == request
    assert sorted(path.name for path in receipts.glob("*.json")) == sorted([
        receipt.name, receipt.stem + ".writer-request.json"])


def test_c26_feature_rollup_requires_deep_p07_p10_p11_markdown_and_receipts(tmp_path):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_rollup")
    acceptance = ["criterion-A", "criterion-B"]
    feature = {"graph_node_id": "F", "artifact_kind": "feature", "status": "active", "acceptance": acceptance}
    (tmp_path / "tasks").mkdir()
    (tmp_path / "evidence").mkdir()
    children = []
    for index, phase in enumerate(module.PHASES, 1):
        reference = f"evidence/{phase}.json"
        child = {
            "graph_node_id": f"T{index}", "artifact_kind": "task", "status": "done", "parent_feature": "F",
            "feature_package_id": "feature-package/F", "phase_ref": phase, "file_path": f"tasks/{phase}.md",
            "completion_evidence": {"status": "done", "evidence_refs": [reference]},
        }
        children.append(child)
        if phase in module.EVIDENCE_PHASES:
            (tmp_path / reference).write_text(json.dumps({
                "result": "PASS", "covered_task_ids": [child["graph_node_id"]], "phase_ref": phase,
                "feature_acceptance": acceptance,
            }), encoding="utf-8")
            (tmp_path / child["file_path"]).write_text(markdown(child["graph_node_id"], status="done", phase=phase, evidence=reference), encoding="utf-8")
    registration = tmp_path / "registration.json"
    registration.write_text(json.dumps({
        "status": "registered", "expected_count": 13, "applied_count": 13, "phase_refs": module.PHASES,
        "node_ids": [child["graph_node_id"] for child in children], "feature_package_id": "feature-package/F", "parent_feature": "F",
    }), encoding="utf-8")
    rollup = module.feature_rollup(tmp_path, [feature, *children], children[0], str(registration))
    assert rollup and rollup["eligible"] is True
    bad = tmp_path / "evidence" / "P10.json"
    value = json.loads(bad.read_text(encoding="utf-8"))
    value["feature_acceptance"] = ["criterion-A"]
    bad.write_text(json.dumps(value), encoding="utf-8")
    rollup = module.feature_rollup(tmp_path, [feature, *children], children[0], str(registration))
    assert rollup and rollup["eligible"] is False
    assert any("P10" in blocker and "exactly" in blocker for blocker in rollup["blockers"])


def test_c26_fails_closed_on_malformed_c12_fixture(tmp_path, monkeypatch):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_errors")
    monkeypatch.setenv("DEV_GRAPH_GH_FIXTURE", "{")
    with pytest.raises(module.ContractError, match="invalid JSON"):
        module.c12_lifecycle_facts(tmp_path, tmp_path / "gh-bridge.py", "o/r", 1)
    with pytest.raises(module.ContractError, match="graph nodes"):
        module._nodes({"nodes": "not-an-array"})


def test_c26_boundary_helpers_fail_closed_with_typed_receipts(tmp_path, monkeypatch):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_helper_errors")
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: SimpleNamespace(returncode=2, stdout="", stderr="denied"))
    with pytest.raises(module.ContractError, match="failed"):
        module._invoke_json(["tool"], tmp_path, "boundary")
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="{", stderr=""))
    with pytest.raises(module.ContractError, match="invalid JSON"):
        module._invoke_json(["tool"], tmp_path, "boundary")
    monkeypatch.setattr(module, "run", lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="[]", stderr=""))
    with pytest.raises(module.ContractError, match="must be an object"):
        module._invoke_json(["tool"], tmp_path, "boundary")

    monkeypatch.delenv("DEV_GRAPH_GH_FIXTURE", raising=False)
    monkeypatch.setattr(module, "_invoke_json", lambda *args: {"op": "wrong", "result": {}})
    with pytest.raises(module.ContractError, match="identity mismatch"):
        module.c12_lifecycle_facts(tmp_path, tmp_path / "bridge.py", "o/r", 1)
    expected = facts()
    monkeypatch.setattr(module, "_invoke_json", lambda *args: {"op": "lifecycle-facts", "result": expected})
    assert module.c12_lifecycle_facts(tmp_path, tmp_path / "bridge.py", "o/r", 1) == expected

    with pytest.raises(module.ContractError, match="no frontmatter"):
        module._frontmatter("plain")
    with pytest.raises(module.ContractError, match="not terminated"):
        module._frontmatter("---\nstatus: active")
    with pytest.raises(module.ContractError, match="invalid task Markdown"):
        module._artifact_path(tmp_path, {"graph_node_id": "G", "file_path": "../G.md"})
    assert module._local_evidence(tmp_path, "https://example.test/evidence") is None
    with pytest.raises(module.ContractError, match="escapes"):
        module._local_evidence(tmp_path, "/outside.json")

    tasks = tmp_path / "tasks"
    tasks.mkdir()
    task = tasks / "G.md"
    task.write_text(markdown("wrong"), encoding="utf-8")
    node = {"graph_node_id": "G", "file_path": "tasks/G.md"}
    with pytest.raises(module.ContractError, match="does not match graph"):
        module._validate_task_artifact(tmp_path, node)
    task.write_text(markdown("G").replace("`python3 -m pytest`", "TODO"), encoding="utf-8")
    with pytest.raises(module.ContractError, match="incomplete verification"):
        module._validate_task_artifact(tmp_path, node)

    monkeypatch.setattr(module, "_invoke_json", lambda *args: {"lease": {"state": "pending_review"}})
    with pytest.raises(module.ContractError, match="does not match"):
        module._invoke_system_release(tmp_path, tmp_path / "lease.py", "G", "E")
    assert module._needs_system_release({"execution_contexts": [{"state": "pending_merge"}]}) is True
    assert module._needs_system_release({"execution_contexts": [{"state": "released"}]}) is False


def test_c26_writer_receipt_rejects_digest_revision_and_durable_state_drift(tmp_path):
    module = load(SCRIPTS / "reconcile-github-lifecycle.py", "c26_writer_errors")
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    artifact = tasks / "G.md"
    artifact.write_text(markdown("G", status="done"), encoding="utf-8")
    completion = {"policy": "linked_pr_merged_all", "status": "done", "source": "github_pr_merge", "completed_at": "2026-01-01T00:00:00Z", "reconciled_at": "2026-01-01T00:00:01Z", "evidence_refs": ["https://example.test/pr/1"]}
    linkages: list[dict] = []
    graph = tmp_path / "graph.json"
    graph.write_text(json.dumps({"graph_revision": 2, "nodes": [{"graph_node_id": "G", "status": "done", "file_path": "tasks/G.md", "completion_evidence": completion, "pull_request_linkages": linkages}]}), encoding="utf-8")
    request = {"event_key": "E", "request_digest": "D", "graph_revision_before": 1, "task_patch": {"graph_node_id": "G", "set": {"completion_evidence": completion, "pull_request_linkages": linkages}}}
    base = {"owner": "C02/run-dev-graph-node", "operation": "apply-lifecycle-request", "status": "applied", "event_key": "E", "graph_node_id": "G", "request_digest": "D", "graph_sha256_after": hashlib.sha256(graph.read_bytes()).hexdigest(), "graph_revision_after": 2, "task_artifact_sha256_after": hashlib.sha256(artifact.read_bytes()).hexdigest()}
    receipt = tmp_path / "receipt.json"
    receipt.write_text(json.dumps({**base, "request_digest": "wrong"}), encoding="utf-8")
    with pytest.raises(module.ContractError, match="request digest"):
        module._writer_applied(receipt, request, graph, tmp_path)
    receipt.write_text(json.dumps({**base, "graph_sha256_after": "stale"}), encoding="utf-8")
    with pytest.raises(module.ContractError, match="graph digest"):
        module._writer_applied(receipt, request, graph, tmp_path)
    receipt.write_text(json.dumps({**base, "graph_revision_after": 3}), encoding="utf-8")
    with pytest.raises(module.ContractError, match="graph revision"):
        module._writer_applied(receipt, request, graph, tmp_path)
    receipt.write_text(json.dumps(base), encoding="utf-8")
    assert module._writer_applied(receipt, request, graph, tmp_path)["status"] == "applied"
