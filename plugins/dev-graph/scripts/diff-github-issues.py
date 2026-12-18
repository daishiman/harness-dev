#!/usr/bin/env python3
# /// script
# name: diff-github-issues
# purpose: Plan C03 Issue title/state reconciliation from the last shared values, with timestamps for legacy links and lifecycle rules for close and reopen.
# inputs: ["argv: --repo-root PATH [--config PATH] [--graph PATH] [--remote FILE] [--decisions FILE] [--output PATH]"]
# outputs: ["stdout: JSON plan with exports (gh-bridge argv), imports (C02 update input, including status=tombstoned for a deleted Issue), confirmations (manual confirmation flags), conflicts, missing_issues (retry/investigate) and deleted_issues (settled tombstones)"]
# requires-python = ">=3.10"
# dependencies: [_common.py, gh-bridge.py]
# contexts: [A, B, C, E]
# network: true
# write-scope: the explicitly selected --output report only; the graph belongs to C02 and remote writes to gh-bridge
# ///
"""C03 Issue planner.

For every node with tracker_binding=github and an issue_linkage it compares the local title and state (status
done / closed / tombstoned reads "closed", any other "open") with the Issue, and settles a difference by
the last values equal on both sides (issue_linkage.field_snapshot) when available. A field changed
on one side only propagates from that side; two edits require a decision bound to the observed base
and both values. Existing linkages without a snapshot retain their timestamp reconciliation until the
two sides agree. Only an observed equality can seed or advance a snapshot, through C02 link-github.

For a field without a base, the timestamp policy is:

* the node is newer: export through gh-bridge (issue-update for the title, issue-close for the state);
* the Issue is newer: import through C02 update (the title, or status=closed);
* the same instant: nothing is written. GitHub's value is the one shown (``adopted: remote``) and the row stays a
  ``confirmations`` flag until a ``--decisions`` entry bound to the same local / remote / updated_at values chooses
  a side; a decision made against other values is reported stale and ignored. The flag is derived from what is
  observed, so it lasts exactly until the chosen side is applied: the next plan then sees both sides agree.

Any other C02 update moves the node's updated_at and would tip this comparison, so this plan goes first: apply it,
plan again, and pass that plan to diff-github-project-fields.py --issue-plan, which holds its imports into every node
still carrying a row here.

An explicit remote reopen can reactivate a closed task when only GitHub changed since the shared base.
Without a state base, confirmation is required because issue-fetch has no reopen timestamp.
A completed or tombstoned node still requires lifecycle reconciliation. A new remote close as COMPLETED is held
when the node requires a merged PR. A legacy shared closed state seeds the first observed close reason.
Local reopen remains a
conflict because gh-bridge has no reopen write operation. For local close, done projects as completed, and closed or
tombstoned projects as not planned. Exact-13 members use the package owner's writer.
A missing or unreadable timestamp is a conflict. The remote is read with gh-bridge issue-fetch (read-only) unless
``--remote`` supplies {issues: {"OWNER/REPO#N": {title, state, state_reason?, updated_at}}}.

An Issue that cannot be read is classified by the error kept for it (``errors`` of the remote snapshot):

* deleted: GitHub answers that the linked number itself does not resolve (``Could not resolve to an issue or pull
  request with the number of N``) or ``HTTP 410``. The node is never removed: the plan imports status=tombstoned
  through C02 update, and once the node is tombstoned the row is reported in ``deleted_issues`` as settled.
  A package member stays a local-authority conflict because C02 update refuses it.
* transient: rate limit, HTTP 429 / 5xx, time-outs and dropped connections. Nothing is planned for the node; the row
  stays in ``missing_issues`` with ``action: retry``.
* anything else (no error kept, HTTP 401 / 403 / 404, an unresolved repository) is never read as a deletion, because
  GitHub answers the same way for a private repository it hides. The row stays in ``missing_issues``; without an error
  the snapshot simply lacks it (``action: retry``), with one a human checks access first (``action: investigate``).
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path
from typing import Any

# 共有 harness は読取り専用。plugin の module を import する前に止め、bytecode cache (__pycache__) を
# harness に書かない (子の起動にも -B を渡す)。
sys.dont_write_bytecode = True

from _common import ContractError, atomic_json, contained, dump, is_package_member, load_json, run

BRIDGE = Path(__file__).resolve().parent / "gh-bridge.py"
CLOSED = {"done", "closed", "tombstoned"}
PR_COMPLETION_POLICIES = {"linked_pr_merged_all", "linked_pr_merged_any"}
BOUND_KEYS = ("local", "remote", "local_updated_at", "remote_updated_at")
DELETED_NUMBER = re.compile(r"Could not resolve to an issue or pull request with the number of (\d+)")
DELETED_GONE = re.compile(r"\bHTTP 410\b")
TRANSIENT = re.compile(r"rate limit|abuse detection|\bHTTP (?:429|5\d\d)\b|bad gateway|service unavailable|gateway time-?out"
                       r"|internal server error|timed out|\btimeout\b|connection (?:reset|refused)|temporar(?:y|ily)", re.I)
ACTIONS = {"transient": "retry", "not-fetched": "retry", "unclassified": "investigate"}


def _path(root: Path, value: str, *, must_exist: bool = True) -> Path:
    candidate = Path(value)
    return contained(candidate if candidate.is_absolute() else root / candidate, root, must_exist=must_exist)


def _instant(value: Any) -> datetime.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def linked_issues(graph: dict[str, Any], github: dict[str, Any]) -> list[tuple[dict[str, Any], str, int]]:
    rows = []
    for node in sorted(graph.get("nodes") or [], key=lambda n: str(n.get("graph_node_id"))):
        linkage = node.get("issue_linkage")
        if node.get("tracker_binding") == "github" and isinstance(linkage, dict) and isinstance(linkage.get("issue_number"), int):
            rows.append((node, str(linkage.get("repo") or github.get("issue_repository") or ""), linkage["issue_number"]))
    return rows


def fetch_remote(targets: list[tuple[str, int]]) -> dict[str, Any]:
    """Read each linked Issue through gh-bridge issue-fetch (no mutation); a failed read is kept as its error."""
    issues: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for repo, number in sorted(set(targets)):
        cp = run([sys.executable, "-B", str(BRIDGE), "--op", "issue-fetch", "--repo", repo, "--number", str(number)], check=False)
        if cp.returncode:
            errors[f"{repo}#{number}"] = (cp.stderr or cp.stdout).strip()
        else:
            issues[f"{repo}#{number}"] = json.loads(cp.stdout)["result"]
    return {"issues": issues, "errors": errors}


def classify_error(error: Any, number: int) -> str:
    """deleted / transient / not-fetched / unclassified for the error kept for Issue ``number``."""
    if not isinstance(error, str) or not error.strip():
        return "not-fetched"
    resolved = DELETED_NUMBER.search(error)
    if (resolved and int(resolved.group(1)) == number) or DELETED_GONE.search(error):
        return "deleted"
    return "transient" if TRANSIENT.search(error) else "unclassified"


def _decisions(path: Path | None) -> dict[tuple[str, str], dict[str, Any]]:
    if path is None:
        return {}
    rows = load_json(path).get("decisions")
    if not isinstance(rows, list) or not all(isinstance(row, dict) and row.get("choose") in {"local", "remote"} for row in rows):
        raise ContractError("decisions must be {decisions:[{graph_node_id, field, choose: local|remote, local, remote, local_updated_at, remote_updated_at}]}")
    return {(row.get("graph_node_id"), row.get("field")): row for row in rows}


def plan(graph: dict[str, Any], github: dict[str, Any], remote: dict[str, Any],
         decisions: dict[tuple[str, str], dict[str, Any]]) -> dict[str, Any]:
    issues, errors = remote.get("issues") or {}, remote.get("errors") or {}
    exports: list[dict[str, Any]] = []
    imports: list[dict[str, Any]] = []
    confirmations: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    stale: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    deleted: list[dict[str, Any]] = []
    used: set[tuple[str, str]] = set()
    snapshots = []
    for node, repo, number in linked_issues(graph, github):
        node_id = node.get("graph_node_id")
        issue = issues.get(f"{repo}#{number}")
        package_member = is_package_member(node)
        if issue is None:
            error = errors.get(f"{repo}#{number}")
            row = {"graph_node_id": node_id, "repo": repo, "issue_number": number, "error": error}
            error_class = classify_error(error, number)
            if error_class != "deleted":
                missing.append({**row, "error_class": error_class, "action": ACTIONS[error_class]})
            elif node.get("status") == "tombstoned":
                deleted.append({**row, "status": "tombstoned"})
            else:
                row = {**row, "field": "status", "local": node.get("status"), "remote": "deleted",
                       "local_updated_at": node.get("updated_at"), "remote_updated_at": None}
                if package_member:
                    conflicts.append({**row, "kind": "remote-deleted", "cause": "local-authority"})  # C02 update refuses it
                else:
                    imports.append({**row, "kind": "remote-deleted", "node_patch": {"status": "tombstoned"}})
            continue
        local_at, remote_at = _instant(node.get("updated_at")), _instant(issue.get("updated_at"))
        local_state = "closed" if node.get("status") in CLOSED else "open"
        link = node["issue_linkage"]
        base = link.get("field_snapshot") or {}
        equal = {}
        state_reason = issue.get("state_reason")
        policy = (node.get("completion_evidence") or {}).get("policy")
        trigger = (github.get("completion_policy") or {}).get("trigger")
        expects_pr = policy in PR_COMPLETION_POLICIES or (
            node.get("artifact_kind") == "task" and trigger == "linked_pr_merged"
        )
        for field, local, remote_value in (("title", node.get("title"), issue.get("title")),
                                           ("state", local_state, str(issue.get("state") or "").lower())):
            row = {"graph_node_id": node_id, "repo": repo, "issue_number": number, "field": field, "local": local,
                   "remote": remote_value, "local_updated_at": node.get("updated_at"), "remote_updated_at": issue.get("updated_at")}
            if field == "state" and isinstance(state_reason, str) and state_reason:
                row["remote_reason"] = state_reason.upper()
            if (field == "state" and remote_value not in {"open", "closed"}) or (
                field == "title" and (not isinstance(remote_value, str) or not remote_value.strip())
            ):
                conflicts.append({**row, "kind": "invalid-remote-value"})
                continue
            if local == remote_value:
                if (field == "state" and (base.get("state") != "closed" or base.get("state_reason") != "COMPLETED")
                        and node.get("status") == "closed" and not package_member
                        and row.get("remote_reason") == "COMPLETED" and expects_pr):
                    conflicts.append({**row, "kind": "remote-close-awaiting-pr", "cause": "reason-changed"})
                    continue
                if field not in base or base[field] != local:
                    equal[field] = local
                if field == "state":
                    reason = row.get("remote_reason")
                    if local == "closed" and reason in {"COMPLETED", "NOT_PLANNED", "DUPLICATE"} and reason != base.get("state_reason"):
                        equal.update(state=local, state_reason=reason)
                    elif local == "open" and base.get("state_reason") is not None:
                        equal.update(state=local, state_reason=None)
                continue
            reopen_needs_confirmation = (
                field == "state" and remote_value == "open" and row.get("remote_reason") == "REOPENED"
                and field not in base and node.get("artifact_kind") == "task" and node.get("status") == "closed"
            )
            if package_member:
                side, kind = "local", "local-authority"
            elif not reopen_needs_confirmation and field in base and (local == base[field] or remote_value == base[field]):
                row["base"] = base[field]
                side, kind = ("remote", "remote-only") if local == base[field] else ("local", "local-only")
            elif not reopen_needs_confirmation and field not in base and (local_at is None or remote_at is None):
                conflicts.append({**row, "kind": "no-updated-at"})
                continue
            elif not reopen_needs_confirmation and field not in base and local_at != remote_at:
                side, kind = ("local", "local-newer") if local_at > remote_at else ("remote", "remote-newer")
            else:
                conflict_kind = ("reopen-time-unverified" if reopen_needs_confirmation
                                 else "both-changed" if field in base else "same-time")
                if field in base:
                    row["base"] = base[field]
                keys = (*BOUND_KEYS, "base") if field in base else BOUND_KEYS
                decision = decisions.get((node_id, field))
                if field == "state" and ("remote_reason" in row or "remote_reason" in (decision or {})):
                    keys = (*keys, "remote_reason")
                if decision is None or any(key not in row or key not in decision or decision[key] != row[key] for key in keys):
                    if decision is not None:
                        stale.append({**row, "decision": decision})
                    adopted = "local" if reopen_needs_confirmation else "remote"
                    confirmations.append({**row, "kind": conflict_kind, "adopted": adopted,
                                          "display_value": row[adopted]})
                    continue
                used.add((node_id, field))
                side, kind = decision["choose"], f"decided-{conflict_kind}"
            if side == "local":
                if field == "title":
                    args = ["--op", "issue-update", "--repo", repo, "--number", str(number), f"--title={local}"]
                elif local == "closed":
                    reason = "completed" if node.get("status") == "done" else "not planned"
                    args = ["--op", "issue-close", "--repo", repo, "--number", str(number), "--reason", reason]
                else:
                    conflicts.append({**row, "kind": "unsupported-export", "cause": kind})  # gh-bridge cannot reopen
                    continue
                exports.append({**row, "kind": kind, "bridge_args": args})
            elif field == "title":
                imports.append({**row, "kind": kind, "node_patch": {"title": remote_value}})
            elif remote_value == "closed":
                if row.get("remote_reason") == "COMPLETED" and expects_pr:
                    conflicts.append({**row, "kind": "remote-close-awaiting-pr", "cause": kind})
                else:
                    imports.append({**row, "kind": kind, "node_patch": {"status": "closed"}})
            elif (row.get("remote_reason") == "REOPENED" and node.get("artifact_kind") == "task"
                  and node.get("status") == "closed"):
                imports.append({**row, "kind": kind, "node_patch": {"status": "active"}})
            else:
                conflicts.append({**row, "kind": "remote-reopen", "cause": kind})
        if equal:
            snapshots.append({"graph_node_id": node_id, "issue_linkage": {**link, "field_snapshot": equal}})
    revision = graph.get("graph_revision")
    patches: dict[str, dict[str, Any]] = {}
    for entry in imports:
        patches.setdefault(entry["graph_node_id"], {}).update(entry["node_patch"])
    update_input = ({"expected_graph_revision": revision,
                     "updates": [{"graph_node_id": node_id, "node_patch": patch} for node_id, patch in sorted(patches.items())]}
                    if patches else None)
    # An import advances the revision, so preview again before applying any snapshot alongside it.
    link_input = ({"expected_graph_revision": revision, "links": snapshots}
                  if snapshots and not imports else None)
    unused = [{"graph_node_id": key[0], "field": key[1]} for key in sorted(set(decisions) - used)]
    changes = len(exports) + len(imports)
    unresolved = len(confirmations) + len(conflicts) + len(missing)
    return {"schema_version": "1.0.0", "graph_revision": revision, "exports": exports, "imports": imports,
            "confirmations": confirmations, "conflicts": conflicts, "stale_decisions": stale, "unused_decisions": unused,
            "missing_issues": missing, "deleted_issues": deleted, "update_input": update_input, "link_input": link_input,
            "counts": {"exports": len(exports), "imports": len(imports), "confirmations": len(confirmations),
                       "conflicts": len(conflicts), "missing_issues": len(missing), "deleted_issues": len(deleted),
                       "tombstones": sum(entry["kind"] == "remote-deleted" for entry in imports)},
            "changes": changes, "unresolved_count": unresolved,
            "converged": changes == 0 and unresolved == 0 and link_input is None,
            "next": ("apply exports and imports, then plan again" if exports or imports
                     else "retry missing Issues, then plan again" if any(row["action"] == "retry" for row in missing)
                     else "check access to the missing Issues (R6), then plan again" if missing
                     else "resolve the reported conflicts (R6), then plan again" if conflicts
                     else "confirm each flagged row (R6), then plan again with --decisions" if confirmations
                     else "apply link_input, then plan again" if link_input else "converged")}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo-root", required=True)
    p.add_argument("--config", default=".dev-graph/config.json")
    p.add_argument("--graph", help="defaults to local_state.graph in --config")
    p.add_argument("--remote", help='JSON {issues:{"OWNER/REPO#N":{title, state, updated_at}}, errors?:{...}} instead of gh')
    p.add_argument("--decisions", help="JSON {decisions:[...]} bound to the local/remote/updated_at values of a flagged row")
    p.add_argument("--output", help="repo-relative path that also receives the plan (the flags R6 reads)")
    a = p.parse_args(argv)
    root = Path(a.repo_root).resolve(strict=True)
    config = load_json(_path(root, a.config))
    github = config.get("github") or {}
    graph_ref = a.graph or (config.get("local_state") or {}).get("graph")
    if not graph_ref:
        raise ContractError("repo config omits local_state.graph")
    graph = load_json(_path(root, graph_ref))
    if not isinstance(graph.get("nodes"), list):
        raise ContractError("graph nodes must be an array")
    if a.remote:
        remote = load_json(_path(root, a.remote))
    else:
        remote = fetch_remote([(repo, number) for _, repo, number in linked_issues(graph, github)])
    report = plan(graph, github, remote, _decisions(_path(root, a.decisions) if a.decisions else None))
    if a.output:
        atomic_json(_path(root, a.output, must_exist=False), report)
    dump(report)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ContractError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
