#!/usr/bin/env python3
# /// script
# name: gh-bridge
# purpose: Provide a deterministic, dry-run-safe bridge to approved gh Issue, Projects v2 and lifecycle fact operations.
# inputs: ["argv: --op OP --repo OWNER/REPO and operation fields (issue-close accepts --reason completed|not planned)"]
# outputs: ["stdout: normalized JSON result or mutation preview"]
# requires-python = ">=3.10"
# dependencies: []
# contexts: [A, B, C, E]
# network: true
# write-scope: approved gh CLI mutations only
# ///
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import sys
from typing import Any

# 共有 harness は読取り専用。plugin の module を import する前に止め、bytecode cache (__pycache__) を
# harness に書かない (子の起動にも -B を渡す)。
sys.dont_write_bytecode = True

from _common import ContractError, dump, run

MUTATIONS = {"issue-create", "issue-update", "issue-close", "project-item-add", "project-item-edit"}
ISSUE_FIELDS = "id,number,title,state,stateReason,url,updatedAt"
# project-item-edit value flags -> (GraphQL variable, its type, ProjectV2FieldValue key); --number-value and --clear are apart.
EDIT_VALUES = {"option_id": ("option", "String!", "singleSelectOptionId"), "text": ("text", "String!", "text"),
               "date": ("date", "Date!", "date"), "iteration_id": ("iteration", "String!", "iterationId")}


PAGE_INFO = "pageInfo{hasNextPage endCursor}"
ITEM_QUERY = (
    "query($id:ID!,$cursor:String){node(id:$id){... on ProjectV2Item{id fieldValues(first:100,after:$cursor){nodes{"
    "... on ProjectV2ItemFieldSingleSelectValue{name field{... on ProjectV2FieldCommon{name}}} "
    "... on ProjectV2ItemFieldTextValue{text field{... on ProjectV2FieldCommon{name}}} "
    "... on ProjectV2ItemFieldNumberValue{number field{... on ProjectV2FieldCommon{name}}} "
    "... on ProjectV2ItemFieldDateValue{date field{... on ProjectV2FieldCommon{name}}} "
    "... on ProjectV2ItemFieldIterationValue{title field{... on ProjectV2FieldCommon{name}}}} "
    + PAGE_INFO + "}}}}"
)
PROJECT_FIELDS = (
    "fields(first:100,after:$cursor){nodes{... on ProjectV2FieldCommon{id name} "
    "... on ProjectV2SingleSelectField{id name options{id name}} "
    "... on ProjectV2IterationField{id name configuration{iterations{id title} completedIterations{id title}}}} "
    + PAGE_INFO + "}"
)


def project_pages(query: str, variables: dict[str, str], select, connection: str):
    seen = set()
    while True:
        data = graphql(query, variables).get("data") or {}
        result = select(data)
        if result is None:
            if seen:
                raise ContractError(f"GitHub project disappeared while reading {connection}")
            return
        page = result[connection]
        yield result, page["nodes"]
        info = page.get("pageInfo") or {}
        if not info.get("hasNextPage"):
            return
        cursor = info.get("endCursor")
        if not isinstance(cursor, str) or not cursor or cursor in seen:
            raise ContractError(f"GitHub returned an invalid {connection} cursor")
        seen.add(cursor)
        variables = {**variables, "cursor": cursor}


def project_item_values(item_id: str) -> dict[str, Any] | None:
    """Read all observed item fields. None denotes a missing item."""
    values = None
    for _, rows in project_pages(ITEM_QUERY, {"id": item_id}, lambda data: data.get("node"), "fieldValues"):
        if values is None:
            values = {}
        for value in rows:
            name = (value.get("field") or {}).get("name")
            if name:
                values[name] = next((value[k] for k in ("name", "text", "number", "date", "title") if k in value), None)
    return values


def resolve_project(owner: str, number: int) -> dict[str, Any]:
    query = (
        "query($login:String!,$number:Int!,$cursor:String){"
        f"user(login:$login){{projectV2(number:$number){{id title {PROJECT_FIELDS}}}}} "
        f"organization(login:$login){{projectV2(number:$number){{id title {PROJECT_FIELDS}}}}}}}"
    )

    def select(data):
        candidates = [owner["projectV2"] for key in ("user", "organization")
                      if (owner := data.get(key)) and owner.get("projectV2")]
        if len(candidates) != 1:
            raise ContractError(f"default project must resolve exactly once, got {len(candidates)}")
        return candidates[0]

    project, fields = {}, []
    for page, rows in project_pages(query, {"login": owner, "number": str(number)}, select, "fields"):
        if project and page["id"] != project["id"]:
            raise ContractError("project identity changed during pagination")
        project = page
        fields.extend(rows)
    names = [field["name"].casefold() for field in fields]
    if len(names) != len(set(names)):
        raise ContractError("project field aliases are not unique")
    return {**project, "fields": {"nodes": fields}}


def retry_classification(op: str) -> str:
    """Describe how a caller may repeat an operation after an uncertain result."""
    if op in {"issue-fetch", "lifecycle-facts", "project-resolve", "project-item-find", "project-item-values"}:
        return "safe_read"
    if op in {"issue-create", "project-item-add"}:
        return "verify_before_retry"
    return "idempotent_with_same_arguments"


def normalize_issue(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ContractError("gh issue result must be an object")
    missing = [key for key in ("id", "number", "url") if value.get(key) is None]
    if missing:
        raise ContractError(f"gh issue result missing fields: {', '.join(missing)}")
    issue = {
        "id": value["id"],
        "number": value["number"],
        "title": value.get("title", ""),
        "state": str(value.get("state", "")).lower(),
        "url": value["url"],
        "updated_at": value.get("updatedAt"),
    }
    if value.get("stateReason") is not None:
        issue["state_reason"] = value["stateReason"]
    return issue


def gh_json(argv: list[str]) -> Any:
    cp = run([os.environ.get("DEV_GRAPH_GH", "gh"), *argv])
    try: return json.loads(cp.stdout)
    except json.JSONDecodeError as exc: raise ContractError(f"gh returned invalid JSON: {exc}") from exc


def gh_text(argv: list[str]) -> str:
    return run([os.environ.get("DEV_GRAPH_GH", "gh"), *argv]).stdout.strip()


def graphql(query: str, variables: dict[str, str], raw: frozenset[str] = frozenset()) -> Any:
    """`-F` turns digits/true/false/null into JSON types and reads `@file`; free text in `raw` goes verbatim with `-f`."""
    argv = ["api", "graphql", "-f", f"query={query}"]
    for key, value in sorted(variables.items()): argv += ["-f" if key in raw else "-F", f"{key}={value}"]
    return gh_json(argv)


def item_edit_request(a: argparse.Namespace) -> tuple[str, dict[str, str]]:
    """Validate one Projects v2 field write and build its mutation: a typed value, or clearing the field."""
    given = [name for name in (*EDIT_VALUES, "number_value", "clear") if getattr(a, name) is not None]
    if not all((a.project_id, a.item_id, a.field_id)) or len(given) != 1:
        raise ContractError("project/item/field ids and exactly one of --option-id/--text/--number-value/--date/--iteration-id/--clear required")
    variables = {"project": a.project_id, "item": a.item_id, "field": a.field_id}
    head, target = "$project:ID!,$item:ID!,$field:ID!", "projectId:$project,itemId:$item,fieldId:$field"
    if a.clear:
        return f"mutation({head}){{clearProjectV2ItemFieldValue(input:{{{target}}}){{projectV2Item{{id}}}}}}", variables
    if a.number_value is not None:
        if not math.isfinite(a.number_value): raise ContractError("--number-value must be finite")
        value = f"{{number:{a.number_value!r}}}"  # gh -F types integers only, so a decimal goes in as a validated literal
    else:
        name, kind, key = EDIT_VALUES[given[0]]
        if name == "date" and not (re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date) and _iso_date(a.date)):
            raise ContractError("--date must be YYYY-MM-DD")
        head += f",${name}:{kind}"; value = f"{{{key}:${name}}}"; variables[name] = getattr(a, given[0])
    return (f"mutation({head}){{updateProjectV2ItemFieldValue(input:{{{target},value:{value}}}){{projectV2Item{{id}}}}}}",
            variables)


def _iso_date(value: str) -> bool:
    try: return bool(datetime.date.fromisoformat(value))
    except ValueError: return False


def lifecycle_facts(repo: str, number: int) -> dict[str, Any]:
    """Return the remote default branch and one PR from the same GraphQL snapshot."""
    try:
        owner, name = repo.split("/", 1)
    except ValueError as exc:
        raise ContractError("--repo must be OWNER/REPO") from exc
    if not owner or not name or number < 1:
        raise ContractError("lifecycle facts require OWNER/REPO and a positive PR number")
    query = (
        "query($owner:String!,$name:String!,$number:Int!){"
        "repository(owner:$owner,name:$name){nameWithOwner "
        "defaultBranchRef{name target{oid}} "
        "pullRequest(number:$number){number state merged mergedAt baseRefName headRefName url body "
        "mergeCommit{oid} closingIssuesReferences(first:100){nodes{number repository{nameWithOwner}}}}}}"
    )
    payload = graphql(query, {"owner": owner, "name": name, "number": str(number)})
    repository = (payload.get("data") or {}).get("repository") if isinstance(payload, dict) else None
    if not isinstance(repository, dict):
        raise ContractError("GitHub repository was not found")
    default = repository.get("defaultBranchRef")
    pr = repository.get("pullRequest")
    if not isinstance(default, dict) or not isinstance(default.get("target"), dict):
        raise ContractError("remote defaultBranchRef is unavailable")
    if not isinstance(pr, dict):
        raise ContractError("GitHub pull request was not found")
    closing = (pr.get("closingIssuesReferences") or {}).get("nodes", [])
    if not isinstance(closing, list):
        raise ContractError("closingIssuesReferences is malformed")
    return {
        "repository": repository.get("nameWithOwner"),
        "default_branch": {"name": default.get("name"), "oid": default["target"].get("oid")},
        "pull_request": {
            "number": pr.get("number"),
            "state": str(pr.get("state") or "").upper(),
            "merged": pr.get("merged") is True,
            "mergedAt": pr.get("mergedAt"),
            "mergeCommit": pr.get("mergeCommit"),
            "baseRefName": pr.get("baseRefName"),
            "headRefName": pr.get("headRefName"),
            "url": pr.get("url"),
            "body": pr.get("body") or "",
            "closingIssuesReferences": [
                {
                    "number": item.get("number"),
                    "repository": (item.get("repository") or {}).get("nameWithOwner"),
                }
                for item in closing
                if isinstance(item, dict)
            ],
        },
    }


def main() -> int:
    p = argparse.ArgumentParser(); p.add_argument("--op", required=True, choices=("issue-fetch", "issue-create", "issue-update", "issue-close", "lifecycle-facts", "project-resolve", "project-item-find", "project-item-values", "project-item-add", "project-item-edit"))
    p.add_argument("--repo"); p.add_argument("--number", type=int); p.add_argument("--title"); p.add_argument("--body")
    p.add_argument("--reason", choices=("completed", "not planned"))
    p.add_argument("--owner"); p.add_argument("--project-number", type=int); p.add_argument("--content-id"); p.add_argument("--project-id"); p.add_argument("--item-id"); p.add_argument("--field-id"); p.add_argument("--option-id"); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--text"); p.add_argument("--number-value", type=float); p.add_argument("--date"); p.add_argument("--iteration-id"); p.add_argument("--clear", action="store_true", default=None)
    a = p.parse_args(); op = a.op
    if (op.startswith("issue-") or op == "lifecycle-facts") and not a.repo: raise ContractError("--repo required")
    if op in {"issue-fetch", "issue-update", "issue-close", "lifecycle-facts"} and (a.number is None or a.number < 1):
        raise ContractError("--number must be positive")
    if op == "issue-create" and not (a.title and a.title.strip()):
        raise ContractError("--title required")
    if op == "issue-update" and not (a.title or a.body is not None):
        raise ContractError("--title or --body required")
    if a.reason and op != "issue-close":
        raise ContractError("--reason requires issue-close")
    if op in {"project-item-add", "project-item-find"} and not (a.project_id and a.content_id):
        raise ContractError("--project-id and --content-id required")
    edit = item_edit_request(a) if op == "project-item-edit" else None
    if a.dry_run and op in MUTATIONS:
        dump({"op": op, "dry_run": True, "mutation_suppressed": True,
              "preview": {k: v for k, v in vars(a).items() if v is not None and k != "dry_run"}}); return 0
    if op == "issue-fetch":
        result = normalize_issue(gh_json(["issue", "view", str(a.number), "--repo", a.repo, "--json", ISSUE_FIELDS]))
    elif op == "lifecycle-facts":
        result = lifecycle_facts(a.repo, a.number)
    elif op == "issue-create":
        created_ref = gh_text(["issue", "create", "--repo", a.repo, "--title", a.title, "--body", a.body or ""])
        created_url = next((line.strip() for line in reversed(created_ref.splitlines()) if "/issues/" in line), "")
        if not created_url:
            raise ContractError("gh issue create did not return a created issue URL")
        result = normalize_issue(gh_json(["issue", "view", created_url, "--repo", a.repo, "--json", ISSUE_FIELDS]))
    elif op in {"issue-update", "issue-close"}:
        argv = ["issue", "edit" if op == "issue-update" else "close", str(a.number), "--repo", a.repo]
        if op == "issue-update":
            if a.title: argv += ["--title", a.title]
            if a.body is not None: argv += ["--body", a.body]
        elif a.reason:
            argv += ["--reason", a.reason]
        run([os.environ.get("DEV_GRAPH_GH", "gh"), *argv]); result = {"number": a.number, "state": "closed" if op == "issue-close" else "updated"}
    elif op == "project-resolve":
        if not a.owner or not a.project_number: raise ContractError("--owner and --project-number required")
        result = resolve_project(a.owner, a.project_number)
    elif op == "project-item-find":
        query = "query($id:ID!,$cursor:String){node(id:$id){... on ProjectV2{items(first:100,after:$cursor){nodes{id content{... on Issue{id number url}}} pageInfo{hasNextPage endCursor}}}}}"
        cursor = ""; found = []; pages = 0
        while True:
            page = graphql(query, {"id": a.project_id, "cursor": cursor}); pages += 1
            items = page["data"]["node"]["items"]
            found += [x for x in items["nodes"] if (x.get("content") or {}).get("id") == a.content_id]
            if not items["pageInfo"]["hasNextPage"]: break
            cursor = items["pageInfo"]["endCursor"]
        result = {"items": found, "pages": pages}
    elif op == "project-item-values":
        if not a.item_id: raise ContractError("--item-id required")
        result = project_item_values(a.item_id)
    elif op == "project-item-add":
        q = "mutation($project:ID!,$content:ID!){addProjectV2ItemById(input:{projectId:$project,contentId:$content}){item{id}}}"
        result = graphql(q, {"project": a.project_id, "content": a.content_id})
    else:
        q, variables = edit; result = graphql(q, variables, raw=frozenset({"text"}))
    dump({"op": op, "dry_run": False, "result": result, "retry_classification": retry_classification(op)})
    return 0


if __name__ == "__main__":
    try: raise SystemExit(main())
    except ContractError as exc: print(str(exc), file=sys.stderr); raise SystemExit(1)
