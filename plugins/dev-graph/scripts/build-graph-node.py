#!/usr/bin/env python3
# /// script
# name: build-graph-node
# purpose: C02 single writer for ordinary dev-graph artifacts and C14 macro features; compose kind templates, validate the staged graph, then atomically add, diff-update, switch confirmed issue/task nodes to the github binding, record GitHub or Beads linkage, or confirm a feature from its promoted exact-13 package with an immutable receipt, and apply the C26 completion lifecycle request as its built-in consumer.
# inputs: ["argv: add|update|bind-github|link-github|link-beads|confirm-feature --repo-root PATH --input JSON [--config PATH] [--dry-run]", "argv: --operation apply-lifecycle-request --request PATH --receipt PATH [--repo-root PATH] [--config PATH]"]
# outputs: ["stdout: JSON preview/receipt or rejection report", "file: <git-common-dir>/dev-graph/completion-receipts/*.writer-receipt.json"]
# requires-python = ">=3.10"
# dependencies: [_common.py, validate-graph-schema.py, validate-source-lineage.py, resolve-repo-context.py]
# contexts: [A, B, C, E]
# network: false
# write-scope: caller repository content roots, the C24-resolved graph, immutable receipts beside that graph, and the lifecycle receipt C26 names under <git-common-dir>/dev-graph/completion-receipts
# ///
"""C02 artifact writer (add/update/bind-github/link-github/link-beads/confirm-feature/apply-lifecycle-request) that shares the register-package writer lock."""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

# 共有 harness は読取り専用。plugin の module を import する前に止め、bytecode cache (__pycache__) を
# harness に書かない (子の起動にも -B を渡す)。
sys.dont_write_bytecode = True

from _common import (PACKAGE_KEYS, ContractError, ParentNotDirectoryError, atomic_bytes, atomic_json, contained,
                     dump, frontmatter_block, is_package_member, json_bytes, load_json, lock_stream_or_busy, markdown_fence_after,
                     utc_now)

HERE = Path(__file__).resolve().parent
PLUGIN_ROOT = HERE.parent
OWNER = "C02/run-dev-graph-node"
KIND_PREFIX = {"issue": "issue", "task": "task", "specification": "spec", "architecture": "arch", "document": "doc",
               "feature": "feature"}
C24_ROOT_KEY = {"issue": "issues", "task": "tasks", "specification": "specifications",
                "architecture": "architecture", "document": "documents", "feature": "features"}
ROUTABLE_KINDS = set(KIND_PREFIX) - {"feature"}
SUBTYPE_ORDER = ["frontend", "backend", "infrastructure", "data", "security", "api"]
ARCH_SUBTYPES = SUBTYPE_ORDER[:5]
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
OPERATION = re.compile(r"^[A-Za-z0-9_.:/ -]{1,80}$")
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")
FRONT_KEY = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)[ \t]*:")
LIST_MARK = re.compile(r"^(?:[-*+>]\s+|\d+[.)]\s+)?(?:\[[ xX]\]\s+)?")
# mask 後の placeholder の前に付いた `ラベル:` (`メモ: \0`、`N/A: \0`)。ラベルだけでは slot は埋まらない。
PLACEHOLDER_LABEL = re.compile(r"^[^:：\0]{1,40}[:：]\s*")
# Every code point str.splitlines() ends a line on: a key holding one would split into several headings on re-read.
LINE_BREAK = re.compile(r"[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")
HEADING_MAX = 120
# Names readiness reports (`api-contract`, `<subtype>:<leaf>`, `api:<op>:<leaf>`); they address leaves, never H2 titles.
READINESS_ITEM = re.compile(rf"^(?:api-contract$|(?:{'|'.join(SUBTYPE_ORDER)}):)")
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,})")
AUTO_CONFIDENCE, AUTO_MARGIN = 0.80, 0.15
# repo-config schema の execution_tracker.mode は beads/github/both だけ。none は binding intent の語彙で mode ではない。
TRACKER_FROM_CONFIG = {"beads": "beads", "github": "github"}
MACRO_TEXT_KEYS = ("purpose", "goal")
MACRO_LIST_KEYS = ("scope_in", "scope_out", "acceptance", "architecture_refs")
# feature body sections that are projections of frontmatter: callers change them through macro_patch/node_patch only.
MACRO_SECTIONS = ("目的", "到達状態", "スコープ", "受入", "アーキテクチャ参照", "機能間依存")
# readiness_fill {via, key} for each projection: the field whose value the section renders.
MACRO_FILL = {"目的": ("macro_patch", "purpose"), "到達状態": ("macro_patch", "goal"), "スコープ": ("macro_patch", "scope_in"),
              "受入": ("macro_patch", "acceptance"), "アーキテクチャ参照": ("macro_patch", "architecture_refs"),
              "機能間依存": ("node_patch", "depends_on")}
ADD_KEYS = {
    "artifact_kind", "slug", "title", "project_id", "domain", "tracker_binding", "owners", "tags",
    "priority", "start_date", "target_date", "iteration", "depends_on", "related_nodes", "resource_scope",
    "artifact_subtypes", "classification", "sections", "subtype_sections", "api_contracts", "source_lineage",
    "macro", "confirmation_evidence",
}
# C19 R3: the only evaluator whose PASS may confirm a system-spec-harness import (the harness completeness evaluator).
SPEC_EVALUATOR = "system-spec-harness:assign-system-spec-completeness-evaluator"
SPEC_IMPORT_KINDS = {"specification", "architecture"}
REIMPORT_KEYS = {"graph_node_id", "expected_source_digest", "source_version", "confirmation_evidence", "set_sections"}
# The planner's fork evaluator whose PASS on a promoted exact-13 package confirms the feature it was planned from.
FEATURE_EVALUATOR = "system-dev-planner:assign-system-dev-plan-evaluator"
PLAN_EVALUATOR_NAME = FEATURE_EVALUATOR.split(":", 1)[1]
# bd-bridge.PROMOTED: the state register-package gives every member, and the one the tracker gate requires.
PROMOTED_STATE = ("confirmed", "pass", "complete")
# graph-node.schema beads_linkage.sync_state: an unlinked node is beads_linkage=null, never a state.
BEADS_SYNC_STATES = {"linked", "synced", "pending_retry", "conflict"}
CONFIRM_KEYS = {"graph_node_id", "package", "receipt", "feature_context"}
DIGEST = re.compile(r"^sha256:[a-f0-9]{64}$")
PATCH_KEYS = {
    "title", "project_id", "domain", "owners", "tags", "priority", "start_date", "target_date",
    "iteration", "depends_on", "related_nodes", "resource_scope", "status",
}
# Fields GitHub mirrors both ways for a github-bound node (Issue title, Project schedule fields). They name or schedule
# the work rather than change what was evaluated, and the schema keeps a published or active node at pass, so a sync
# import of them must not send pass back to stale. Body and other fields still do; that import stays a manual conflict.
TRACKER_MIRRORED_KEYS = {"title", "priority", "start_date", "target_date", "iteration"}
UPDATE_KEYS = {"graph_node_id", "node_patch", "set_sections", "append_sections", "add_subtypes",
               "subtype_sections", "add_api_contracts", "macro_patch"}


def _load_script(file_name: str, module_name: str) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, HERE / file_name)
    if spec is None or spec.loader is None:
        raise ContractError(f"cannot load {file_name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


VGS = _load_script("validate-graph-schema.py", "dev_graph_validate_graph_schema")
# C19 の R0/R3 gate と同じ関数で、system-spec-harness 由来の lineage を登録前に検査する。
LINEAGE = _load_script("validate-source-lineage.py", "dev_graph_validate_source_lineage")


class WriterError(ContractError):
    def __init__(self, code: str, detail: str, findings: list[dict[str, str]] | None = None) -> None:
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.findings = code, detail, findings or []


# ---------------------------------------------------------------- C24 / lock / io

def _context(repo_root: str, config: str) -> dict[str, Any]:
    argv = [sys.executable, "-B", str(HERE / "resolve-repo-context.py"), "--repo-root", repo_root,
            "--config", config, "--mode", "write"]
    cp = subprocess.run(argv, text=True, capture_output=True, check=False)
    if cp.returncode:
        raise WriterError("c24_context_failed", (cp.stderr or cp.stdout).strip())
    ctx = json.loads(cp.stdout)
    root = Path(ctx["repo_root"]).resolve(strict=True)
    if Path(ctx["content_roots"]["repository"]).resolve(strict=True) != root:
        raise WriterError("c24_context_failed", "content_roots.repository differs from repo_root")
    return ctx


def _content_root(ctx: dict[str, Any], root: Path, kind: str) -> Path:
    canonical = root / VGS.ROOT_BY_KIND[kind]
    declared = (ctx.get("content_roots") or {}).get(C24_ROOT_KEY[kind])
    if declared is not None and Path(declared).resolve(strict=False) != canonical.resolve(strict=False):
        raise WriterError("content_root_mismatch", f"{C24_ROOT_KEY[kind]} must resolve to {VGS.ROOT_BY_KIND[kind]}/ for file_path parity")
    if canonical.is_symlink() or not canonical.is_dir():
        raise WriterError("content_root_missing", f"{VGS.ROOT_BY_KIND[kind]}/ is absent; run run-dev-graph-init first")
    return canonical


@contextmanager
def _single_writer(graph: Path) -> Iterator[None]:
    # Same lock file as register-package.py so both C02 entry points serialize on one graph.
    lock_path = graph.with_name(f".{graph.name}.register.lock")
    busy = WriterError("writer_busy", f"another C02 writer holds {lock_path.name}")
    with lock_path.open("a+b") as stream, lock_stream_or_busy(stream, busy):
        yield


def _write_atomic(path: Path, data: bytes, *, create_only: bool) -> None:
    try:
        atomic_bytes(path, data, create_only=create_only)
    except FileExistsError as exc:
        raise WriterError("artifact_path_exists", str(path)) from exc
    except ParentNotDirectoryError as exc:
        raise WriterError("parent_not_directory", str(exc)) from exc


def _canonical_digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- markdown model

def _unfenced(lines: list[str], *, section_label: str | None = None) -> Iterator[tuple[int, str]]:
    fence = None
    for index, raw in enumerate(lines):
        text = raw.rstrip("\r\n")
        previous, fence = fence, markdown_fence_after(text, fence)
        if previous is None and fence is None:
            yield index, text
    if fence is not None and section_label is not None:
        raise WriterError("section_unbalanced_fence", f"{section_label}: an open code fence would hide every later heading")


def _headings(lines: list[str]) -> list[dict[str, Any]]:
    found = []
    for index, text in _unfenced(lines):
        match = HEADING.match(text)
        if match:
            found.append({"level": len(match.group(1)), "title": match.group(2), "line": index})
    stack: list[dict[str, Any]] = []
    for pos, head in enumerate(found):
        head["own_end"] = found[pos + 1]["line"] if pos + 1 < len(found) else len(lines)
        head["end"] = next((other["line"] for other in found[pos + 1:] if other["level"] <= head["level"]), len(lines))
        while stack and stack[-1]["level"] >= head["level"]:
            stack.pop()
        head["ancestors"] = [item["title"] for item in stack]
        head["path"] = [item["title"] for item in stack if item["level"] > 1]
        stack.append(head)
    return found


def _own_text(lines: list[str], head: dict[str, Any]) -> str:
    return "".join(lines[head["line"] + 1:head["own_end"]])


def _placeholder_mask(tokens: list[str]) -> re.Pattern[str]:
    """The contract token `<` opens a `<...>` span; a bare `<` (`p95 < 300ms`) is prose, not a placeholder.
    CommonMark の URI autolink (`<https://…>`: scheme と `:` の後に空白なし) は内容なので mask しない。"""
    span = r"<(?![A-Za-z][A-Za-z0-9+.-]{1,31}:[^\s<>]*>)[^<>\n]*>"
    return re.compile("|".join(span if token == "<" else re.escape(token) for token in tokens))


def _substantive(text: str, template: str, mask: re.Pattern[str]) -> bool:
    """template-contract `placeholder_only_section`: a section stays unfilled only while every line is still a
    template line or nothing but placeholders, both compared with each placeholder masked.
    ラベルと placeholder だけの行 (`- メモ: <TBD>`、理由を書いていない `N/A: <reason>`) も未充足とする。"""
    def shape(line: str) -> str:
        # Adjacent placeholders (`<a> <b>`) are still one unfilled slot.
        return re.sub(r"\0[\s\0]*\0", "\0", mask.sub("\0", line.strip()))

    scaffold = {shape(line) for line in template.splitlines() if line.strip()}
    for line in text.splitlines():
        if not line.strip():
            continue
        masked = shape(line)
        if masked in scaffold:
            continue
        rest = LIST_MARK.sub("", masked, count=1)
        if "\0" in rest:
            rest = PLACEHOLDER_LABEL.sub("", rest, count=1)
        if re.sub(r"[\0\s|`]", "", rest):
            return True
    return False


def _section_text(value: Any, label: str) -> str:
    if not isinstance(value, str):
        raise WriterError("invalid_input", f"{label} must be a string")
    if SECRET.search(value):
        raise WriterError("secret_like_content", label)
    # Check the text the way it is read back (splitlines), not the way it is written ("\n").
    visible = list(_unfenced(value.splitlines(), section_label=label))
    if any(HEADING.match(text) for _, text in visible):
        raise WriterError("section_contains_heading", f"{label}: section text must not contain markdown headings")
    return value.strip("\n")


def _heading_key(key: Any, label: str) -> str:
    """A caller-chosen H2 title becomes document structure, so it must stay one addressable line."""
    if not isinstance(key, str) or not key.strip() or key != key.strip() or len(key) > HEADING_MAX:
        raise WriterError("invalid_section_key", f"{label}: section keys are trimmed non-empty strings of at most {HEADING_MAX} chars")
    if LINE_BREAK.search(key) or key.startswith("#") or " > " in key:
        raise WriterError("invalid_section_key", f"{label}: {key!r} must be one line without a leading '#' or ' > '")
    if SECRET.search(key):
        raise WriterError("secret_like_content", f"{label}: section key")
    if READINESS_ITEM.match(key):
        # 見出し単位で予約を絞ると readiness 名と見出しが衝突しうるので、接頭辞ごと予約したままにする。
        raise WriterError("readiness_item_is_not_a_heading",
                          f"{label}: {key!r} is reserved: subtype prefixes ({', '.join(f'{item}:' for item in SUBTYPE_ORDER)}) "
                          "and api-contract name readiness items, not headings; fill a reported item with the via/key "
                          "its readiness_fill entry names, or choose a heading without that prefix")
    return key


def _line_item(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or LINE_BREAK.search(value):
        raise WriterError("invalid_input", f"{label} must be a non-empty single-line string")
    if SECRET.search(value):
        raise WriterError("secret_like_content", label)
    return value.strip()


def _apply_edits(lines: list[str], edits: list[tuple[int, int, list[str]]], label: str) -> list[str]:
    """Splice (start, end, replacement) edits in document order; inserts at one point keep request order."""
    out: list[str] = []
    cursor = 0
    for _, (start, end, replacement) in sorted(enumerate(edits), key=lambda pair: (pair[1][0], pair[0])):
        if start < cursor:
            raise WriterError("overlapping_edits", f"{label}: section edits overlap")
        out += lines[cursor:start] + replacement
        cursor = end
    return out + lines[cursor:]


def _block(level: int, title: str, text: str) -> list[str]:
    out = [f"{'#' * level} {title}\n", "\n"]
    if text.strip():
        out += [line + "\n" for line in text.split("\n")]
        out.append("\n")
    return out


def _template(root: Path, name: str) -> tuple[list[tuple[int, str, str]], str]:
    """Prefer the init-scaffolded editable copy; fall back to the plugin canonical template."""
    local = root / ".dev-graph" / "templates" / name
    if local.is_file() and not local.is_symlink():
        path, source = contained(local, root), "repository"
    else:
        path, source = PLUGIN_ROOT / "templates" / name, "plugin"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    return [(head["level"], head["title"], _own_text(lines, head).strip("\n")) for head in _headings(lines)], source


def _overlay_leaves(sections: list[tuple[int, str, str]]) -> list[tuple[str, str]]:
    return [(title, own) for level, title, own in sections if level == 2]


# ---------------------------------------------------------------- composition

class Composer:
    def __init__(self, root: Path, contract: dict[str, Any]) -> None:
        self.root, self.contract = root, contract
        self.mask = _placeholder_mask(list(contract["placeholder_tokens"]))
        self.sources: set[str] = set()

    def _load(self, name: str) -> list[tuple[int, str, str]]:
        sections, source = _template(self.root, name)
        self.sources.add(f"{source}:{name}")
        return sections

    def subtype_title(self, subtype: str) -> str:
        sections = self._load(self.contract["artifacts"]["architecture"]["subtype_templates"][subtype])
        return next(title for level, title, _ in sections if level == 1)

    def subtype_block(self, subtype: str, inputs: dict[str, Any]) -> list[str]:
        sections = self._load(self.contract["artifacts"]["architecture"]["subtype_templates"][subtype])
        title = self.subtype_title(subtype)
        leaves = _overlay_leaves(sections)
        unknown = sorted(set(inputs) - {leaf for leaf, _ in leaves})
        if unknown:
            raise WriterError("unknown_section", f"subtype {subtype} has no sections {unknown}")
        out = _block(3, title, "")
        for leaf, default in leaves:
            out += _block(4, leaf, _section_text(inputs[leaf], f"{subtype}:{leaf}") if leaf in inputs else default)
        return out

    def api_block(self, contract_input: Any) -> list[str]:
        if not isinstance(contract_input, dict) or set(contract_input) - {"operation", "sections"}:
            raise WriterError("invalid_input", "api_contracts[] items are {operation, sections}")
        operation = contract_input.get("operation")
        if not isinstance(operation, str) or not OPERATION.match(operation):
            raise WriterError("invalid_input", f"api operation must match {OPERATION.pattern}")
        inputs = contract_input.get("sections") or {}
        if not isinstance(inputs, dict):
            raise WriterError("invalid_input", "api_contracts[].sections must be an object")
        leaves = _overlay_leaves(self._load(self.contract["artifacts"]["specification"]["conditional_templates"]["api_changed"]))
        unknown = sorted(set(inputs) - {leaf for leaf, _ in leaves})
        if unknown:
            raise WriterError("unknown_section", f"api {operation} has no sections {unknown}")
        out = _block(3, f"API: {operation}", "")
        for leaf, default in leaves:
            out += _block(4, leaf, _section_text(inputs[leaf], f"api:{operation}:{leaf}") if leaf in inputs else default)
        return out

    def generated(self, kind: str, name: str, state: dict[str, Any]) -> str | None:
        """Section text derived from node state; update regenerates it when that state changes."""
        if kind == "architecture" and name == "Subtype architecture":
            rows = []
            for subtype in ARCH_SUBTYPES:
                template = self.contract["artifacts"]["architecture"]["subtype_templates"][subtype]
                label = subtype.capitalize()
                rows.append(f"- {label}: 合成済み (`{template}`)" if subtype in state["subtypes"] else f"- {label}: N/A: subtype 非選択")
            return "合成対象の subtype と該当テンプレート:\n\n" + "\n".join(rows)
        if kind == "specification" and name == "API契約" and state["api_count"]:
            return "API を公開・変更する。endpoint ごとの契約を以下に合成する (`api-contract.md`)。"
        if kind == "feature":
            return _feature_text(name, state["node"])
        return None

    def expected(self, kind: str, name: str, state: dict[str, Any]) -> str:
        """What a writer-composed section holds for this state: generated text, else the template default."""
        text = self.generated(kind, name, state)
        if text is not None:
            return text
        sections = self._load(self.contract["artifacts"][kind]["template"])
        return next((own for _, title, own in sections if title == name), "")

    def compose(self, kind: str, state: dict[str, Any], sections: dict[str, Any],
                subtype_sections: dict[str, Any], api_contracts: list[Any]) -> list[str]:
        spec = self.contract["artifacts"][kind]
        levels = {title: level for level, title, _ in self._load(spec["template"])}
        required = list(spec["required_sections"])
        if kind == "feature" and set(sections) & set(MACRO_SECTIONS):
            raise WriterError("macro_section_is_projection",
                              f"{sorted(set(sections) & set(MACRO_SECTIONS))} are rendered from macro/depends_on; pass the values there")
        out: list[str] = []
        for index, name in enumerate(required):
            level = levels.get(name, 1 if index == 0 else 2)
            text = _section_text(sections[name], name) if name in sections else self.expected(kind, name, state)
            out += _block(level, name, text)
            if kind == "architecture" and name == "Subtype architecture":
                for subtype in [item for item in ARCH_SUBTYPES if item in state["subtypes"]]:
                    out += self.subtype_block(subtype, subtype_sections.get(subtype) or {})
            if kind == "specification" and name == "API契約":
                for item in api_contracts:
                    out += self.api_block(item)
        for name in [key for key in sections if key not in required]:
            out += _block(2, _heading_key(name, "sections"), _section_text(sections[name], name))
        return out

    def readiness(self, kind: str, subtypes: list[str], lines: list[str]) -> list[dict[str, Any]]:
        """Missing sections as {item, via, key}: the update input that fills each one, so callers never
        translate readiness names into heading paths. via=None means no writer path (a heading removed by hand)."""
        heads = _headings(lines)
        missing: dict[str, dict[str, Any]] = {}

        def need(item: str, via: str | None, key: str | None) -> None:
            missing.setdefault(item, {"item": item, "via": via, "key": key})

        top: dict[str, dict[str, Any]] = {}
        for head in heads:
            if head["level"] <= 2:
                top.setdefault(head["title"], head)
        spec = self.contract["artifacts"][kind]
        defaults = {title: own for _, title, own in self._load(spec["template"])}
        for name in spec["required_sections"]:
            head = top.get(name)
            # A feature projection is filled at its source field, never as section text.
            projection = MACRO_FILL.get(name) if kind == "feature" else None
            if head is None:
                need(name, *(projection or ("append_sections", name)))
            elif not _substantive(_own_text(lines, head), defaults.get(name, ""), self.mask):
                need(name, *(projection or ("set_sections", name)))

        def leaves_under(block: dict[str, Any], leaves: list[tuple[str, str]], prefix: str) -> None:
            children = {head["title"]: head for head in heads
                        if head["level"] == 4 and block["line"] < head["line"] < block["end"]}
            for leaf, default in leaves:
                if leaf not in children:
                    need(f"{prefix}:{leaf}", None, None)
                elif not _substantive(_own_text(lines, children[leaf]), default, self.mask):
                    need(f"{prefix}:{leaf}", "set_sections", f"{block['title']} > {leaf}")

        if kind == "architecture":
            for subtype in [item for item in ARCH_SUBTYPES if item in subtypes]:
                sections = self._load(self.contract["artifacts"]["architecture"]["subtype_templates"][subtype])
                title = next(title for level, title, _ in sections if level == 1)
                block = next((head for head in heads if head["level"] == 3 and head["title"] == title), None)
                if block is None:
                    need(f"{subtype}:{title}", None, None)
                else:
                    leaves_under(block, _overlay_leaves(sections), subtype)
        if kind == "specification" and "api" in subtypes:
            leaves = _overlay_leaves(self._load(self.contract["artifacts"]["specification"]["conditional_templates"]["api_changed"]))
            blocks = [head for head in heads if head["level"] == 3 and head["title"].startswith("API: ") and "API契約" in head["ancestors"]]
            if not blocks:
                need("api-contract", "add_api_contracts", None)
            for block in blocks:
                leaves_under(block, leaves, f"api:{block['title'][5:]}")
        return list(missing.values())


LINE_BREAKERS = {"\x85": "\\u0085", "\u2028": "\\u2028", "\u2029": "\\u2029"}


def _front_line(key: str, value: Any) -> str:
    # One JSON value per line: escape the code points str.splitlines() treats as line ends.
    # sort_keys matches graph.json, so an update re-serialising a node read back from the graph moves no keys.
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    for raw, escaped in LINE_BREAKERS.items():
        text = text.replace(raw, escaped)
    return f"{key}: {text}\n"


_frontmatter = frontmatter_block


def _split_frontmatter(text: str, label: str) -> tuple[list[str], list[str]]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise WriterError("frontmatter_invalid", f"{label} has no frontmatter")
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return lines[1:index], lines[index + 1:]
    raise WriterError("frontmatter_invalid", f"{label} frontmatter is not terminated")


def _unmanaged_frontmatter(front: list[str], keys: list[str]) -> list[str]:
    """Raw lines (with continuations) of keys outside the contract; update keeps them verbatim."""
    kept: list[str] = []
    keep = False
    for line in front:
        match = FRONT_KEY.match(line)
        if match:
            keep = match.group(1) not in keys
        if keep:
            kept.append(line if line.endswith(("\n", "\r")) else line + "\n")
    return kept


def _replace_frontmatter(front: list[str], values: dict[str, Any], label: str) -> list[str]:
    """Rewrite only the given top-level keys (with their continuation lines) of a frontmatter C02 does not own.

    Keys the file never declared stay absent; the status line a completion projects onto must already be there.
    """
    kept: list[str] = []
    seen: set[str] = set()
    skip = False
    for line in front:
        match = FRONT_KEY.match(line)
        if match:
            skip = match.group(1) in values
            if skip:
                if match.group(1) in seen:
                    raise WriterError("frontmatter_invalid", f"{label} repeats {match.group(1)}")
                seen.add(match.group(1))
                kept.append(_front_line(match.group(1), values[match.group(1)]))
        if not skip:
            kept.append(line)
    if "status" not in seen:
        raise WriterError("frontmatter_status_missing", f"{label} has no top-level status line to complete")
    return kept


def _feature_text(name: str, node: dict[str, Any]) -> str | None:
    """feature body projected from frontmatter, so body and graph cannot drift apart."""
    if name == "目的":
        return node["purpose"]
    if name == "到達状態":
        return node["goal"]
    if name == "スコープ":
        return "\n".join([*(f"- スコープ内: {item}" for item in node["scope_in"]),
                          *(f"- スコープ外: {item}" for item in node["scope_out"])])
    if name == "受入":
        return "\n".join(f"- [ ] {item}" for item in node["acceptance"])
    if name == "アーキテクチャ参照":
        return "\n".join(f"- `{item}`" for item in node["architecture_refs"])
    if name == "機能間依存":
        depends = node.get("depends_on") or []
        return "\n".join(f"- `{item}`" for item in depends) if depends else "- 先行 feature なし (`depends_on` は空)"
    if name == "Handoff":
        return ("- per-feature planning: ready 時に run-system-dev-plan を自動起動するか、手動 `/system-dev-plan` の結果を同じ登録経路で受理する\n"
                "- 生成物: P01..P13 の exact 13 executable task specs と 13-node intra-feature DAG\n"
                f"- 登録先: `register-package.py register` が parent_feature=`{node['graph_node_id']}` で 13 件を atomic 登録する (expected/applied=13)\n"
                "- 完了rollup: exact 13 全 done かつ P07/P10/P11 の evidence が受入を満たす場合だけ done")
    return None


# ---------------------------------------------------------------- input rules

def _reject_feature(kind: Any) -> None:
    if kind == "feature":
        raise WriterError("feature_requires_c14_macro_contract",
                          "feature nodes are declared by the C14 macro contract (add with artifact_kind=feature and macro{...}); R1/R2 routing never yields them")


def _macro(raw: Any, label: str, *, partial: bool) -> dict[str, Any]:
    """C14 macro contract: purpose/goal text and non-empty unique single-line lists (graph-node schema allOf[3])."""
    keys = set(MACRO_TEXT_KEYS) | set(MACRO_LIST_KEYS)
    if not isinstance(raw, dict) or set(raw) - keys or (not partial and set(raw) != keys) or not raw:
        raise WriterError("invalid_macro", f"{label}: macro is {{{', '.join(sorted(keys))}}}" + (" (any subset)" if partial else ""))
    macro: dict[str, Any] = {}
    for key in MACRO_TEXT_KEYS:
        if key in raw:
            text = _section_text(raw[key], f"{label}.macro.{key}").strip()
            if not text:
                raise WriterError("invalid_macro", f"{label}.macro.{key} must be non-empty")
            macro[key] = text
    for key in MACRO_LIST_KEYS:
        if key in raw:
            items = raw[key]
            if not isinstance(items, list) or not items:
                raise WriterError("invalid_macro", f"{label}.macro.{key} must be a non-empty list")
            values = [_line_item(item, f"{label}.macro.{key}[]") for item in items]
            if len(set(values)) != len(values):
                raise WriterError("invalid_macro", f"{label}.macro.{key} has duplicates")
            macro[key] = values
    return macro


def _macro_edges(node: dict[str, Any], kinds: dict[Any, Any], label: str) -> None:
    """Macro layer purity: architecture_refs name architecture nodes, depends_on names features only."""
    for ref in node["architecture_refs"]:
        if kinds.get(ref) != "architecture":
            raise WriterError("invalid_macro_reference", f"{label}: architecture_refs {ref!r} is not an architecture node")
    for dep in node.get("depends_on") or []:
        if kinds.get(dep) != "feature":
            raise WriterError("invalid_macro_reference", f"{label}: feature depends_on {dep!r} is not a feature node")


def _check_keys(entry: dict[str, Any], allowed: set[str], label: str) -> None:
    extra = set(entry) - allowed
    if extra & PACKAGE_KEYS:
        raise WriterError("package_member_requires_register_package",
                          f"{label}: {sorted(extra & PACKAGE_KEYS)} belong to exact-13 packages; use register-package.py register")
    if extra:
        raise WriterError("writer_owned_or_unknown_field", f"{label}: {sorted(extra)} cannot be supplied")


def _require_keys(node: dict[str, Any], keys: list[str], label: str) -> None:
    """graph 上の node に schema/frontmatter の必須キーが欠けていれば、生の KeyError ではなく欠けたキー名で止める。"""
    required = list(dict.fromkeys([*load_json(VGS.SCHEMA_PATH).get("required", []), *keys]))
    missing = [key for key in required if key not in node]
    if missing:
        graph_node_id = str(node.get("graph_node_id"))
        raise WriterError("node_missing_required_keys",
                          f"{label}: {graph_node_id} lacks required keys {missing}; repair the graph node before changing it",
                          [{"node": graph_node_id, "code": "missing_required_key", "detail": key} for key in missing])


def _subtypes(kind: str, raw: Any, api_count: int) -> list[str]:
    if not isinstance(raw, list) or any(item not in SUBTYPE_ORDER for item in raw) or len(set(raw)) != len(raw):
        raise WriterError("invalid_subtypes", f"artifact_subtypes must be unique values of {SUBTYPE_ORDER}")
    chosen = [item for item in SUBTYPE_ORDER if item in raw]
    if kind == "architecture" and (not chosen or "api" in chosen):
        raise WriterError("invalid_subtypes", "architecture needs one or more of frontend/backend/infrastructure/data/security")
    if kind == "specification" and (set(chosen) - {"api"} or ("api" in chosen and not api_count)):
        raise WriterError("invalid_subtypes", "specification subtype is only api, and api needs api_contracts")
    if kind == "specification" and api_count and "api" not in chosen:
        chosen.append("api")  # same rule as update/add_api_contracts: contracts imply the api subtype
    if kind not in {"architecture", "specification"} and chosen:
        raise WriterError("invalid_subtypes", f"{kind} has no subtypes")
    return chosen


def _declared(kind: str, file_path: str, reason: str) -> dict[str, Any]:
    """C14 declares the macro layer (features and the architecture they cite); routing confidence does not apply."""
    return {"confidence": 1.0, "margin": 1.0, "decision": "c14_macro_contract", "reason": reason,
            "candidates": [{"artifact_kind": kind, "confidence": 1.0, "candidate_path": file_path}]}


def _classification(raw: Any, kind: str, slug: str) -> dict[str, Any]:
    if not isinstance(raw, dict) or set(raw) - {"reason", "candidates", "decision"}:
        raise WriterError("invalid_classification", "classification is {reason, candidates, decision}")
    reason, candidates, decision = raw.get("reason"), raw.get("candidates"), raw.get("decision")
    if not isinstance(reason, str) or not reason.strip():
        raise WriterError("invalid_classification", "classification.reason is required")
    if decision == "c14_macro_contract":
        if kind != "architecture" or "candidates" in raw:
            raise WriterError("invalid_classification",
                              "decision=c14_macro_contract is {reason, decision} on an architecture a same-batch feature cites")
        return _declared(kind, f"{VGS.ROOT_BY_KIND[kind]}/{slug}.md", reason.strip())
    if not isinstance(candidates, list) or not candidates:
        raise WriterError("invalid_classification", "classification.candidates must be a non-empty list")
    scores: dict[str, float] = {}
    for item in candidates:
        if not isinstance(item, dict) or set(item) != {"artifact_kind", "confidence"}:
            raise WriterError("invalid_classification", "candidates[] items are {artifact_kind, confidence}")
        _reject_feature(item["artifact_kind"])
        if item["artifact_kind"] not in ROUTABLE_KINDS or item["artifact_kind"] in scores:
            raise WriterError("invalid_classification", f"candidate kind invalid or duplicated: {item['artifact_kind']}")
        value = item["confidence"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise WriterError("invalid_classification", "candidate confidence must be within 0..1")
        scores[item["artifact_kind"]] = float(value)
    if kind not in scores:
        raise WriterError("invalid_classification", f"artifact_kind {kind} is not among the candidates")
    ranked = sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))
    confidence = scores[kind]
    margin = round(confidence - max((score for other, score in scores.items() if other != kind), default=0.0), 6)
    automatic = ranked[0][0] == kind and confidence >= AUTO_CONFIDENCE and margin >= AUTO_MARGIN
    decision = decision or ("auto" if automatic else None)
    if decision not in {"auto", "user_confirmed"}:
        raise WriterError("classification_requires_user_confirmation",
                          f"confidence={confidence} margin={margin} is below auto thresholds; confirm via R2 and pass decision=user_confirmed")
    if decision == "auto" and not automatic:
        raise WriterError("classification_requires_user_confirmation",
                          f"decision=auto needs top candidate, confidence>={AUTO_CONFIDENCE} and margin>={AUTO_MARGIN} (got {confidence}/{margin})")
    return {
        "confidence": confidence, "margin": margin, "decision": decision, "reason": reason.strip(),
        "candidates": [{"artifact_kind": other, "confidence": score,
                        "candidate_path": f"{VGS.ROOT_BY_KIND[other]}/{slug}.md"} for other, score in ranked],
    }


def _tracker_mode(ctx: dict[str, Any]) -> Any:
    config_path = Path(ctx["local_state_paths"]["config"])
    return ((load_json(config_path) if config_path.is_file() else {}).get("execution_tracker") or {}).get("mode")


def _tracker(raw: Any, mode: Any) -> str:
    """register-package._resolve_binding's rule: none always; beads/github only where the repo tracker mode allows."""
    if raw == "repo-config-default":
        binding = TRACKER_FROM_CONFIG.get(mode)
        if binding is None:
            raise WriterError("tracker_binding_unresolved",
                              f"repo-config-default cannot resolve tracker mode {mode!r}; mode both needs an explicit beads/github/none")
    elif raw in {"beads", "github", "none"}:
        if raw != "none" and mode not in {raw, "both"}:
            raise WriterError("tracker_binding_not_allowed", f"binding intent {raw} is not allowed by tracker mode {mode!r}")
        binding = raw
    else:
        raise WriterError("tracker_binding_unresolved", "tracker_binding must be beads/github/none or repo-config-default")
    if binding == "github":
        # schema allOf[14]+[9]: github binding needs an issue publication mode, which only confirmed/pass/complete
        # issue|task nodes may carry. A writer that creates drafts cannot satisfy it, so it refuses up front.
        raise WriterError("github_binding_requires_confirmed_node",
                          "register the draft with tracker_binding=none; after confirm/pass switch it with `build-graph-node.py bind-github`, then C12 (gh-bridge) publishes it")
    return binding


def _spec_confirmation(raw: Any, kind: str, lineage: dict[str, Any], root: Path, spec_root: Path, label: str) -> dict[str, str]:
    """C19 R3 の確定取込み: 完成度 evaluator の PASS report を根拠に、system-spec-harness 由来の章だけを確定で登録する。

    evaluated_digest は取込元 bytes の source_digest に pin する。取込後に章が変われば lineage gate が落ち、
    PASS が別の bytes へ流用されることはない。report は repo 内の通常ファイルで、評価した spec_dir が取込元の
    ディレクトリと一致し、verdict が PASS のものだけを受ける。
    """
    if kind not in SPEC_IMPORT_KINDS or lineage.get("origin_kind") != "system-spec-harness":
        raise WriterError("confirmation_requires_spec_import",
                          f"{label}: confirmation_evidence is only for specification/architecture imported from system-spec-harness")
    if not isinstance(raw, dict) or set(raw) != {"evaluator", "evidence_ref", "evaluated_digest"}:
        raise WriterError("invalid_confirmation_evidence", f"{label}: confirmation_evidence is {{evaluator, evidence_ref, evaluated_digest}}")
    if raw["evaluator"] != SPEC_EVALUATOR:
        raise WriterError("invalid_confirmation_evidence", f"{label}: evaluator must be {SPEC_EVALUATOR}")
    if raw["evaluated_digest"] != lineage.get("source_digest"):
        raise WriterError("invalid_confirmation_evidence", f"{label}: evaluated_digest must equal source_lineage.source_digest")
    ref = raw["evidence_ref"]
    if not isinstance(ref, str) or not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
        raise WriterError("invalid_confirmation_evidence", f"{label}: evidence_ref must be a repo-relative path")
    try:
        report = load_json(contained(root / ref, root, must_exist=True))
    except (ContractError, OSError, ValueError) as exc:
        raise WriterError("invalid_confirmation_evidence", f"{label}: evidence_ref {ref} is unreadable ({exc})") from exc
    if not isinstance(report, dict) or report.get("verdict") != "PASS":
        raise WriterError("confirmation_evidence_not_pass", f"{label}: {ref} verdict is not PASS")
    spec_dir = report.get("spec_dir")
    source_path = (root / lineage["source_path"]).resolve()
    evaluated = Path(spec_dir).expanduser() if isinstance(spec_dir, str) and spec_dir else None
    if (evaluated is None or (root / evaluated).resolve() != spec_root
            or not source_path.is_relative_to(spec_root)):
        raise WriterError("invalid_confirmation_evidence", f"{label}: {ref} must evaluate the configured system-spec directory")
    snapshot_root = spec_root.parent
    evaluator = report.get("evaluator")
    snapshot = report.get("artifact_snapshot")
    artifacts = snapshot.get("artifacts") if isinstance(snapshot, dict) else None
    source_ref = source_path.relative_to(snapshot_root).as_posix()
    if (
        not isinstance(evaluator, dict) or evaluator.get("name") != SPEC_EVALUATOR.split(":", 1)[1]
        or evaluator.get("context") != "fork" or not isinstance(evaluator.get("version"), str) or not evaluator["version"]
        or not isinstance(artifacts, dict) or snapshot.get("schema_version") != "system-spec-artifact-snapshot/v1"
        or artifacts.get(source_ref) != raw["evaluated_digest"]
    ):
        raise WriterError("confirmation_snapshot_mismatch",
                          f"{label}: {ref} must bind the current source digest in an independent evaluator snapshot")
    files = {path.relative_to(snapshot_root).as_posix() for path in spec_root.rglob("*.md") if path.is_file()}
    if files - artifacts.keys():
        raise WriterError("confirmation_snapshot_mismatch", f"{label}: specification files were added after evaluation")
    version = lineage.get("source_version")
    compile_ref = (spec_root / "compile-provenance.json").relative_to(snapshot_root).as_posix()
    if compile_ref in artifacts or (isinstance(version, str) and version.startswith("compile-v1:")):
        try:
            metadata = contained(snapshot_root / compile_ref, snapshot_root, must_exist=True).read_bytes()
            provenance = json.loads(metadata)
            if (not isinstance(version, str) or not re.fullmatch(r"compile-v1:[a-f0-9]{64}", version)
                    or artifacts.get(compile_ref) != _sha256(metadata)
                    or provenance["source_version"] != version
                    or provenance["artifacts"][source_path.relative_to(spec_root).as_posix()] != raw["evaluated_digest"]):
                raise ValueError("compile version or chapter digest differs")
        except (ContractError, OSError, ValueError, KeyError, TypeError) as exc:
            raise WriterError("confirmation_source_version_mismatch",
                              f"{label}: {ref} must bind the compiled chapter and source_version via compile-provenance.json") from exc
    for relative, recorded in artifacts.items():
        try:
            path = Path(relative)
            if path.is_absolute() or ".." in path.parts or path.as_posix() != relative:
                raise ValueError(relative)
            actual = _sha256(contained(snapshot_root / path, snapshot_root, must_exist=True).read_bytes())
        except (ContractError, OSError, RuntimeError, ValueError) as exc:
            raise WriterError("confirmation_snapshot_mismatch", f"{label}: snapshot path {relative!r} is unreadable") from exc
        if actual != recorded:
            raise WriterError("confirmation_snapshot_mismatch", f"{label}: snapshot input {relative} changed after evaluation")
    return {"evaluator": raw["evaluator"], "evidence_ref": ref, "evaluated_digest": raw["evaluated_digest"]}


# ---------------------------------------------------------------- operations

def _plan_add(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
              composer: Composer, now: str) -> list[dict[str, Any]]:
    entries = payload.get("artifacts")
    if not isinstance(entries, list) or not entries or not all(isinstance(item, dict) for item in entries):
        raise WriterError("invalid_input", "add input needs artifacts[] objects")
    keys = list(composer.contract["common_frontmatter"]["required"])
    mode = _tracker_mode(ctx)
    taken_ids = {node.get("graph_node_id") for node in nodes}
    taken_paths = {node.get("file_path") for node in nodes}
    plan = []
    for index, entry in enumerate(entries):
        label = f"artifacts[{index}]"
        kind = entry.get("artifact_kind")
        _check_keys(entry, ADD_KEYS, label)
        if kind == "feature" and "macro" not in entry:
            _reject_feature(kind)
        if kind not in KIND_PREFIX:
            raise WriterError("invalid_kind", f"{label}: artifact_kind must be one of {sorted(KIND_PREFIX)}")
        if kind != "feature" and "macro" in entry:
            raise WriterError("invalid_input", f"{label}: macro is the C14 contract of feature nodes only")
        if kind == "feature" and "classification" in entry:
            raise WriterError("invalid_input", f"{label}: features are declared by C14, not classified; drop classification")
        slug = entry.get("slug")
        if not isinstance(slug, str) or not SLUG.match(slug):
            raise WriterError("invalid_slug", f"{label}: slug must match {SLUG.pattern}")
        graph_node_id, file_path = f"{KIND_PREFIX[kind]}-{slug}", f"{VGS.ROOT_BY_KIND[kind]}/{slug}.md"
        if graph_node_id in taken_ids or file_path in taken_paths:
            raise WriterError("duplicate_node", f"{label}: {graph_node_id} or {file_path} already exists")
        target = contained(_content_root(ctx, root, kind) / f"{slug}.md", root, must_exist=False)
        if target.exists() or target.is_symlink():
            raise WriterError("artifact_path_exists", f"{label}: {file_path} exists outside the graph")
        sections = entry.get("sections") or {}
        subtype_sections = entry.get("subtype_sections") or {}
        api_contracts = entry.get("api_contracts") or []
        if not isinstance(sections, dict) or not isinstance(subtype_sections, dict) or not isinstance(api_contracts, list):
            raise WriterError("invalid_input", f"{label}: sections/subtype_sections are objects and api_contracts is a list")
        subtypes = _subtypes(kind, entry.get("artifact_subtypes", []), len(api_contracts))
        if kind != "architecture" and subtype_sections or set(subtype_sections) - set(subtypes):
            raise WriterError("invalid_input", f"{label}: subtype_sections must target selected architecture subtypes")
        if kind != "specification" and api_contracts:
            raise WriterError("invalid_input", f"{label}: api_contracts apply to specification only")
        operations = [item.get("operation") for item in api_contracts if isinstance(item, dict)]
        if len(set(operations)) != len(operations):
            raise WriterError("duplicate_section", f"{label}: api_contracts repeat an operation")
        if kind == "feature":
            macro = _macro(entry.get("macro"), label, partial=False)
            classified = _declared(kind, file_path, "declared by the C14 macro contract (run-dev-graph-decompose)")
        else:
            macro = {"purpose": None, "goal": None, "scope_in": [], "scope_out": [], "acceptance": [], "architecture_refs": []}
            classified = _classification(entry.get("classification"), kind, slug)
        for field in ("title", "project_id", "domain"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise WriterError("missing_required_field", f"{label}.{field} must be a non-empty string")
            if SECRET.search(entry[field]):
                raise WriterError("secret_like_content", f"{label}.{field}")
        node = {
            "graph_node_id": graph_node_id, "artifact_kind": kind, "artifact_subtypes": subtypes,
            "title": entry.get("title"), "project_id": entry.get("project_id"), "domain": entry.get("domain"),
            "status": "draft", "owners": entry.get("owners", []), "tags": entry.get("tags", []),
            "priority": entry.get("priority"), "start_date": entry.get("start_date"),
            "target_date": entry.get("target_date"), "iteration": entry.get("iteration"),
            "created_at": now, "updated_at": now, "depends_on": entry.get("depends_on", []),
            "related_nodes": entry.get("related_nodes", []), "resource_scope": entry.get("resource_scope", []),
            **macro,
            "parent_feature": None, "feature_package_id": None, "phase_ref": None,
            "file_path": file_path, "template_id": kind, "template_version": composer.contract["template_version"],
            "confirmation_status": "draft", "evaluation_status": "pending",
            "confirmation_evidence": {"evaluator": None, "evidence_ref": None, "evaluated_digest": None},
            "source_lineage": entry.get("source_lineage") or {
                "origin_kind": "generated" if kind == "feature" else "manual",
                "source_plugin": "dev-graph" if kind == "feature" else None, "source_path": None,
                "source_version": None, "source_digest": None, "imported_at": None},
            "classification_confidence": classified["confidence"], "classification_reason": classified["reason"],
            "classification_candidates": classified["candidates"],
            "github_publication": {"mode": "local_only", "project_aliases": [], "labels": [], "milestone": None},
            "issue_linkage": None, "tracker_binding": _tracker(entry.get("tracker_binding"), mode), "beads_linkage": None,
            "github_project_linkages": [], "pull_request_linkages": [], "execution_contexts": [],
            "completion_evidence": {"policy": "manual", "status": "not_applicable", "source": None,
                                    "completed_at": None, "reconciled_at": None, "evidence_refs": []},
        }
        lineage = LINEAGE.lineage_findings([node], root)
        if lineage:
            # 取込元が消えた・変わった lineage を登録すると、C19 の resume gate が後から必ず落ちる node になる。
            raise WriterError("source_lineage_unverified",
                              f"{label}: source_lineage does not resolve to the current system-spec bytes", lineage)
        evidence = None
        if "confirmation_evidence" in entry:
            evidence = _spec_confirmation(entry["confirmation_evidence"], kind, node["source_lineage"], root,
                                          Path(ctx["content_roots"]["system_spec"]), label)
        state = {"subtypes": subtypes, "api_count": len(api_contracts), "node": node}
        body = composer.compose(kind, state, sections, subtype_sections, api_contracts)
        fill = composer.readiness(kind, subtypes, body)
        missing = [item["item"] for item in fill]
        node["implementation_readiness"] = {"status": "incomplete" if missing else "complete",
                                            "missing_sections": missing, "checked_at": now}
        if evidence is not None:
            if missing:
                # schema allOf[7]: pass は readiness complete を要する。確定で取り込む章は全 section を埋めて渡す。
                raise WriterError("confirmed_import_requires_complete_readiness",
                                  f"{label}: fill {missing} before importing as confirmed")
            # 確定した仕様は書き終えた成果物なので done にする。active だと schedule が着手候補として推薦してしまう。
            node.update({"status": "done", "confirmation_status": "confirmed", "evaluation_status": "pass",
                         "confirmation_evidence": evidence})
        text = _frontmatter(node, keys) + "\n" + "".join(body)
        taken_ids.add(graph_node_id)
        taken_paths.add(file_path)
        detail = {"graph_node_id": graph_node_id, "file_path": file_path,
                  "classification": {key: classified[key] for key in ("decision", "confidence", "margin")},
                  "implementation_readiness": node["implementation_readiness"]["status"],
                  "missing_sections": missing, "readiness_fill": fill}
        plan.append({"node": node, "before_node": None, "path": target, "before": None, "text": text,
                     "label": label, "detail": detail, "declared": classified["decision"] == "c14_macro_contract"})
    kinds = {node.get("graph_node_id"): node.get("artifact_kind") for node in nodes}
    kinds.update({item["node"]["graph_node_id"]: item["node"]["artifact_kind"] for item in plan})
    cited = {ref for item in plan if item["node"]["artifact_kind"] == "feature" for ref in item["node"]["architecture_refs"]}
    for item in plan:
        if item["node"]["artifact_kind"] == "feature":
            _macro_edges(item["node"], kinds, item["label"])
        elif item["declared"] and item["node"]["graph_node_id"] not in cited:
            raise WriterError("invalid_classification",
                              f"{item['label']}: decision=c14_macro_contract needs a feature in the same batch whose architecture_refs cite {item['node']['graph_node_id']}")
    return plan


def _locate(heads: list[dict[str, Any]], key: str) -> dict[str, Any]:
    parts = [part.strip() for part in key.split(" > ")]
    title, ancestors = parts[-1], parts[:-1]
    matches = [head for head in heads if head["title"] == title and all(item in head["ancestors"] for item in ancestors)]
    if len(matches) > 1:
        # A key that spells the whole path below the H1 is exact: `認証・認可` is the H2 even where an API block repeats it as a leaf.
        matches = [head for head in matches if head["path"] == ancestors] or matches
    if len(matches) != 1:
        code = "section_not_found" if not matches else "section_ambiguous"
        raise WriterError(code, f"{key} (qualify with 'Ancestor > Heading' when ambiguous)")
    return matches[0]


def _tail(lines: list[str]) -> list[str]:
    """Blank lines that separate a block added at the end of the document from what precedes it."""
    if lines and not lines[-1].endswith("\n"):
        return ["\n", "\n"]
    return [] if not lines or lines[-1].strip() == "" else ["\n"]


def _body_lines(text: str) -> list[str]:
    return ["\n", *[line + "\n" for line in text.split("\n")], "\n"] if text.strip() else ["\n"]


def _plan_update(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
                 composer: Composer, now: str, *, reimports: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    entries = payload.get("updates")
    if not isinstance(entries, list) or not entries or not all(isinstance(item, dict) for item in entries):
        raise WriterError("invalid_input", "update input needs updates[] objects")
    keys = list(composer.contract["common_frontmatter"]["required"])
    by_id = {node.get("graph_node_id"): node for node in nodes}
    kinds = {node_id: node.get("artifact_kind") for node_id, node in by_id.items()}
    seen: set[str] = set()
    plan = []
    for index, entry in enumerate(entries):
        label = f"updates[{index}]"
        _check_keys(entry, UPDATE_KEYS, label)
        graph_node_id = entry.get("graph_node_id")
        if graph_node_id not in by_id or graph_node_id in seen:
            raise WriterError("unknown_node", f"{label}: {graph_node_id!r} is absent or repeated")
        seen.add(graph_node_id)
        before_node = by_id[graph_node_id]
        kind = before_node.get("artifact_kind")
        if kind not in KIND_PREFIX:
            raise WriterError("invalid_kind", f"{label}: {graph_node_id} has unsupported artifact_kind {kind!r}")
        if is_package_member(before_node):
            raise WriterError("package_member_requires_register_package", f"{label}: exact-13 package members are owned by system-dev-planner")
        _require_keys(before_node, keys, label)
        node = copy.deepcopy(before_node)
        patch = entry.get("node_patch") or {}
        if not isinstance(patch, dict):
            raise WriterError("invalid_input", f"{label}.node_patch must be an object")
        immutable = set(patch) - PATCH_KEYS
        if immutable:
            raise WriterError("writer_owned_or_unknown_field", f"{label}.node_patch cannot change {sorted(immutable)}")
        for field, value in patch.items():
            if isinstance(value, str) and SECRET.search(value):
                raise WriterError("secret_like_content", f"{label}.node_patch.{field}")
            node[field] = value
        if patch.get("status") in {"closed", "tombstoned"} and before_node.get("status") != patch["status"]:
            node["closed_at"] = now
        elif patch.get("status") == "active" and before_node.get("status") == "closed":
            node["closed_at"] = None
        macro_patch = entry.get("macro_patch")
        if macro_patch is not None:
            if kind != "feature":
                raise WriterError("invalid_input", f"{label}: macro_patch applies to feature nodes only")
            node.update(_macro(macro_patch, label, partial=True))
        if kind == "feature":
            _macro_edges(node, kinds, label)
        target = contained(root / str(before_node.get("file_path")), root, must_exist=True)
        _content_root(ctx, root, kind)
        before_bytes = target.read_bytes()
        frontmatter = VGS.frontmatter_of(target)
        if frontmatter.get("graph_node_id") != graph_node_id or frontmatter.get("file_path") != before_node.get("file_path"):
            raise WriterError("artifact_parity_error", f"{label}: frontmatter identity differs from the graph node")
        front, lines = _split_frontmatter(before_bytes.decode("utf-8"), str(before_node.get("file_path")))
        heads = _headings(lines)
        top = [head for head in heads if head["level"] <= 2]
        edits: list[tuple[int, int, list[str]]] = []
        replaced, appended, regenerated = [], [], []
        explicit: set[int] = set()
        set_sections = entry.get("set_sections") or {}
        append_sections = entry.get("append_sections") or {}
        if not isinstance(set_sections, dict) or not isinstance(append_sections, dict):
            raise WriterError("invalid_input", f"{label}: set_sections/append_sections must be objects")
        for key, value in set_sections.items():
            head = _locate(heads, key)
            if kind == "feature" and head["level"] <= 2 and head["title"] in MACRO_SECTIONS:
                raise WriterError("macro_section_is_projection", f"{label}: {key} is rendered from macro/depends_on; use macro_patch or node_patch")
            if head["line"] in explicit:
                raise WriterError("overlapping_edits", f"{label}: {key} names a section that is already being replaced")
            explicit.add(head["line"])
            edits.append((head["line"] + 1, head["own_end"], _body_lines(_section_text(value, key))))
            replaced.append(key)
        subtypes = list(node.get("artifact_subtypes") or [])
        add_subtypes = entry.get("add_subtypes") or []
        subtype_sections = entry.get("subtype_sections") or {}
        if not isinstance(add_subtypes, list) or not isinstance(subtype_sections, dict) or set(subtype_sections) - set(add_subtypes):
            raise WriterError("invalid_input", f"{label}: subtype_sections must target add_subtypes")
        for subtype in add_subtypes:
            if kind != "architecture" or subtype in subtypes or subtype not in ARCH_SUBTYPES:
                raise WriterError("invalid_subtypes", f"{label}: cannot add subtype {subtype!r} to {kind} (specification api comes from add_api_contracts; subtypes are never removed)")
            subtypes.append(subtype)
        if kind == "architecture" and add_subtypes:
            anchor = _locate(top, "Subtype architecture")
            by_title = {composer.subtype_title(subtype): subtype for subtype in ARCH_SUBTYPES}
            blocks = [(head["line"], by_title[head["title"]]) for head in heads
                      if head["level"] == 3 and anchor["line"] < head["line"] < anchor["end"] and head["title"] in by_title]
            for subtype in [item for item in ARCH_SUBTYPES if item in add_subtypes]:
                # Canonical SUBTYPE_ORDER position: before the first existing block that ranks after it.
                rank = SUBTYPE_ORDER.index(subtype)
                at = next((line for line, other in blocks if SUBTYPE_ORDER.index(other) > rank), anchor["end"])
                edits.append((at, at, composer.subtype_block(subtype, subtype_sections.get(subtype) or {})))
        api_contracts = entry.get("add_api_contracts") or []
        if not isinstance(api_contracts, list) or api_contracts and kind != "specification":
            raise WriterError("invalid_input", f"{label}: add_api_contracts apply to specification only")
        existing_api = [head for head in heads
                        if head["level"] == 3 and head["title"].startswith("API: ") and "API契約" in head["ancestors"]]
        if api_contracts:
            operations = [f"API: {item.get('operation')}" for item in api_contracts if isinstance(item, dict)]
            clash = set(operations) & {head["title"] for head in existing_api}
            if clash or len(set(operations)) != len(operations):
                raise WriterError("duplicate_section", f"{label}: API operations repeat or already exist: {sorted(clash) or operations}")
            anchor = _locate(top, "API契約")
            edits.append((anchor["end"], anchor["end"], [line for item in api_contracts for line in composer.api_block(item)]))
            if "api" not in subtypes:
                subtypes.append("api")
        node["artifact_subtypes"] = [item for item in SUBTYPE_ORDER if item in subtypes]
        before_state = {"subtypes": list(before_node.get("artifact_subtypes") or []),
                        "api_count": len(existing_api), "node": before_node}
        after_state = {"subtypes": node["artifact_subtypes"],
                       "api_count": len(existing_api) + len(api_contracts), "node": node}
        required = list(composer.contract["artifacts"][kind]["required_sections"])
        for index, name in enumerate(required):
            old, new = composer.expected(kind, name, before_state), composer.expected(kind, name, after_state)
            if kind == "feature" and name in MACRO_SECTIONS:
                # A projection always mirrors its frontmatter, so update re-renders it even when the fields
                # did not move: a hand edit or a removed heading is put back, never left to block readiness.
                head = next((item for item in top if item["title"] == name), None)
                if head is None:
                    levels = {title: level for level, title, _ in composer._load(composer.contract["artifacts"][kind]["template"])}
                    after = next((item["line"] for later in required[index + 1:] for item in top if item["title"] == later), None)
                    block = _block(levels.get(name, 2), name, new)
                    edits.append((after, after, block) if after is not None else (len(lines), len(lines), _tail(lines) + block))
                elif _own_text(lines, head).strip("\n") != new.strip("\n"):
                    edits.append((head["line"] + 1, head["own_end"], _body_lines(new)))
                else:
                    continue
                regenerated.append(name)
                continue
            if old == new:
                continue
            head = _locate(top, name)
            if head["line"] in explicit:
                continue
            # Other generated text is regenerated only while it still equals what the writer composed, never over a hand edit.
            if kind != "feature" and _own_text(lines, head).strip("\n") != old.strip("\n"):
                raise WriterError("generated_section_diverged",
                                  f"{label}: {name} was edited by hand, so it is not regenerated; pass set_sections[{name!r}] with the new text")
            edits.append((head["line"] + 1, head["own_end"], _body_lines(new)))
            regenerated.append(name)
        titles = {head["title"] for head in top}
        for key, value in append_sections.items():
            _heading_key(key, f"{label}.append_sections")
            if kind == "feature" and key in MACRO_SECTIONS:
                raise WriterError("macro_section_is_projection", f"{label}: {key} is rendered from macro/depends_on; use macro_patch or node_patch")
            if key in titles:
                raise WriterError("duplicate_section", f"{label}: {key} exists; use set_sections to change it")
            edits.append((len(lines), len(lines), _tail(lines) + _block(2, key, _section_text(value, key))))
            appended.append(key)
        body = _apply_edits(lines, edits, label)
        fill = composer.readiness(kind, node["artifact_subtypes"], body)
        missing = [item["item"] for item in fill]
        node["implementation_readiness"] = {"status": "incomplete" if missing else "complete",
                                            "missing_sections": missing, "checked_at": now}
        reimport = reimports.get(graph_node_id) if reimports else None
        if reimport is not None:
            if missing:
                raise WriterError("confirmed_import_requires_complete_readiness", f"{label}: fill {missing} before reimport")
            node.update(reimport)
        unchanged_node = {**node, "updated_at": before_node.get("updated_at"),
                          "implementation_readiness": {**node["implementation_readiness"],
                                                       "checked_at": (before_node.get("implementation_readiness") or {}).get("checked_at")}}
        if body == lines and unchanged_node == before_node:
            continue
        node["updated_at"] = now
        content_fields = {key for key in node if node.get(key) != before_node.get(key)} - {
            "status", "closed_at", "updated_at", "implementation_readiness"}
        if node.get("tracker_binding") == "github":
            content_fields -= TRACKER_MIRRORED_KEYS
        if reimport is None and node.get("evaluation_status") == "pass" and (body != lines or content_fields):
            node["evaluation_status"] = "stale"
        unmanaged = _unmanaged_frontmatter(front, keys)
        text = _frontmatter(node, keys, unmanaged) + "".join(body)
        plan.append({"node": node, "before_node": before_node, "path": target, "before": before_bytes, "text": text,
                     "detail": {"graph_node_id": graph_node_id, "file_path": node["file_path"],
                                "sections_replaced": replaced, "sections_appended": appended,
                                "sections_regenerated": regenerated,
                                "subtypes_added": add_subtypes,
                                "api_contracts_added": [item.get("operation") for item in api_contracts if isinstance(item, dict)],
                                "node_fields_patched": sorted(patch),
                                "macro_fields_patched": sorted(macro_patch or {}),
                                "unmanaged_frontmatter_kept": [FRONT_KEY.match(line).group(1) for line in unmanaged if FRONT_KEY.match(line)],
                                "unmanaged_body_preserved": True,
                                "implementation_readiness": node["implementation_readiness"]["status"],
                                "missing_sections": missing, "readiness_fill": fill}})
    return plan


def _plan_reimport(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
                   composer: Composer, now: str) -> list[dict[str, Any]]:
    """同じ ID と出典を、新しい評価に結びつけて単一の C02 transaction で更新する。"""
    entries = payload.get("reimports")
    if set(payload) != {"reimports"} or not isinstance(entries, list) or not entries:
        raise WriterError("invalid_input", "reimport-spec input needs reimports[] objects")
    by_id = {node.get("graph_node_id"): node for node in nodes}
    updates = []
    reimports = {}
    for index, entry in enumerate(entries):
        label = f"reimports[{index}]"
        if not isinstance(entry, dict):
            raise WriterError("invalid_input", f"{label} must be an object")
        _check_keys(entry, REIMPORT_KEYS, label)
        node_id = entry.get("graph_node_id")
        before = by_id.get(node_id) if isinstance(node_id, str) else None
        if before is None or node_id in reimports:
            raise WriterError("unknown_node", f"{label}: {node_id!r} is absent or repeated")
        kind = before.get("artifact_kind")
        if kind not in SPEC_IMPORT_KINDS or not LINEAGE.imported(before) or before.get("status") in {"closed", "tombstoned"}:
            raise WriterError("reimport_requires_active_spec_import", f"{label}: {node_id} is not an existing live system-spec import")
        old_lineage = before["source_lineage"]
        if not isinstance(entry.get("expected_source_digest"), str) or entry["expected_source_digest"] != old_lineage.get("source_digest"):
            raise WriterError("source_digest_conflict", f"{label}: pin expected_source_digest to the previous import")
        evidence = entry.get("confirmation_evidence")
        expected_digest = evidence.get("evaluated_digest") if isinstance(evidence, dict) else None
        lineage = {**old_lineage, "source_digest": expected_digest}
        if "source_version" in entry:
            version = entry["source_version"]
            if not isinstance(version, str) or not version.strip() or version != version.strip():
                raise WriterError("invalid_input", f"{label}.source_version must be a non-empty version string")
            if version != old_lineage.get("source_version") and not re.fullmatch(r"compile-v1:[a-f0-9]{64}", version):
                raise WriterError("confirmation_source_version_mismatch",
                                  f"{label}: a source_version change requires the compile contract and its evaluated provenance")
            lineage["source_version"] = version
        findings = LINEAGE.lineage_findings([{**before, "source_lineage": lineage}], root)
        if findings:
            raise WriterError("source_lineage_unverified", f"{label}: re-evaluate the present source file", findings)
        approved = _spec_confirmation(evidence, kind, lineage, root, Path(ctx["content_roots"]["system_spec"]), label)
        if lineage != old_lineage:
            lineage["imported_at"] = now
        reimports[node_id] = {"source_lineage": lineage, "confirmation_evidence": approved,
                              "status": "done", "confirmation_status": "confirmed", "evaluation_status": "pass"}
        sections = entry.get("set_sections", {})
        if not isinstance(sections, dict):
            raise WriterError("invalid_input", f"{label}.set_sections must be an object")
        updates.append({"graph_node_id": node_id, "set_sections": sections})

    proposed = [{**node, **reimports.get(node.get("graph_node_id"), {})} for node in nodes]
    remaining = LINEAGE.lineage_findings(proposed, root)
    if remaining:
        raise WriterError("source_lineage_unverified", "include every stale import in the same reimport", remaining)
    plan = _plan_update({"updates": updates}, nodes, root, ctx, composer, now, reimports=reimports)
    for item in plan:
        item["detail"].update({"source_lineage_before": item["before_node"]["source_lineage"],
                               "source_lineage_after": item["node"]["source_lineage"],
                               "confirmation_evidence": item["node"]["confirmation_evidence"]})
    return plan


def _plan_bind_github(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
                      composer: Composer, now: str) -> list[dict[str, Any]]:
    """confirm/pass 済みの issue/task node を tracker_binding=github へ切り替える (schema allOf[9][14] を満たす形で)。

    本文は変えず frontmatter だけを再生成する。binding は内容ではないので evaluation_status は pass のまま残す。
    """
    entries = payload.get("bindings")
    if set(payload) - {"bindings"} or not isinstance(entries, list) or not entries or not all(isinstance(item, dict) for item in entries):
        raise WriterError("invalid_input", "bind-github input is {bindings:[{graph_node_id, publication_mode?}]}")
    mode = _tracker_mode(ctx)
    if mode not in {"github", "both"}:
        raise WriterError("tracker_binding_not_allowed", f"binding github is not allowed by tracker mode {mode!r}")
    keys = list(composer.contract["common_frontmatter"]["required"])
    by_id = {node.get("graph_node_id"): node for node in nodes}
    seen: set[str] = set()
    plan = []
    for index, entry in enumerate(entries):
        label = f"bindings[{index}]"
        _check_keys(entry, {"graph_node_id", "publication_mode"}, label)
        graph_node_id = entry.get("graph_node_id")
        if graph_node_id not in by_id or graph_node_id in seen:
            raise WriterError("unknown_node", f"{label}: {graph_node_id!r} is absent or repeated")
        seen.add(graph_node_id)
        before_node = by_id[graph_node_id]
        if is_package_member(before_node):
            raise WriterError("package_member_requires_register_package", f"{label}: exact-13 package members are owned by system-dev-planner")
        _require_keys(before_node, keys, label)
        if before_node["artifact_kind"] not in {"issue", "task"}:
            raise WriterError("bind_github_requires_issue_or_task", f"{label}: {graph_node_id} is {before_node['artifact_kind']}; only issue/task publish to GitHub")
        readiness = (before_node["implementation_readiness"] or {}).get("status")
        state = (before_node["confirmation_status"], before_node["evaluation_status"], readiness)
        if state != ("confirmed", "pass", "complete"):
            raise WriterError("github_binding_requires_confirmed_node",
                              f"{label}: {graph_node_id} is confirmation/evaluation/readiness={'/'.join(map(str, state))}; confirm and pass it first")
        publication = before_node["github_publication"] or {}
        current = publication.get("mode")
        target = entry.get("publication_mode") or (current if current in {"issue", "issue_and_projects"} else "issue")
        if target not in {"issue", "issue_and_projects"}:
            raise WriterError("invalid_input", f"{label}.publication_mode must be issue or issue_and_projects")
        if before_node["tracker_binding"] == "github" and current == target:
            continue
        if before_node["beads_linkage"] is not None:
            # beads 側に実体がある node を github へ移すと、同じ作業が 2 つの tracker に残る。
            raise WriterError("beads_linkage_present", f"{label}: {graph_node_id} is linked to beads; unlink it through bd-bridge before switching")
        node = copy.deepcopy(before_node)
        node["tracker_binding"] = "github"
        node["beads_linkage"] = None
        node["github_publication"] = {**publication, "mode": target}
        node["updated_at"] = now
        target_path = contained(root / str(before_node["file_path"]), root, must_exist=True)
        before_bytes = target_path.read_bytes()
        frontmatter = VGS.frontmatter_of(target_path)
        if frontmatter.get("graph_node_id") != graph_node_id or frontmatter.get("file_path") != before_node["file_path"]:
            raise WriterError("artifact_parity_error", f"{label}: frontmatter identity differs from the graph node")
        front, lines = _split_frontmatter(before_bytes.decode("utf-8"), str(before_node["file_path"]))
        text = _frontmatter(node, keys, _unmanaged_frontmatter(front, keys)) + "".join(lines)
        plan.append({"node": node, "before_node": before_node, "path": target_path, "before": before_bytes, "text": text,
                     "detail": {"graph_node_id": graph_node_id, "file_path": node["file_path"],
                                "tracker_binding": {"before": before_node["tracker_binding"], "after": "github"},
                                "publication_mode": {"before": current, "after": target},
                                "body_preserved": True}})
    return plan


def _plan_link_github(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
                      composer: Composer, now: str) -> list[dict[str, Any]]:
    """C14 の linkage_proposal と C03 の同期結果を、github 束縛の issue/task の linkage として記録する。

    linkage は GitHub 側の状態を写すだけで内容でも local の編集でもないので、evaluation_status と updated_at は変えない
    (updated_at を動かすと、次の C03 が local 側の変更と取り違える)。project linkage は project_alias ごとに置き換え、
    field_snapshot (C03 の 3-way base) はキーごとに重ねる: 渡されなかったキーは前の観測を残し、値の消去は null で渡す。
    exact-13 package member も受ける: C14 は package member も投影し、linkage は system-dev-planner が持つ内容
    (本文・binding・package key) ではなく GitHub 側の状態なので、update/bind-github と違って register-package へ回さない。
    member の task 文書は register-package が書く。linkage は graph だけに記録し (receipt は graph_only)、文書の
    frontmatter が graph より古くなったら `register-package.py materialize` で揃える。
    """
    entries = payload.get("links")
    if set(payload) - {"links"} or not isinstance(entries, list) or not entries or not all(isinstance(item, dict) for item in entries):
        raise WriterError("invalid_input", "link-github input is {links:[{graph_node_id, issue_linkage?, github_project_linkages?}]}")
    config_path = Path(ctx["local_state_paths"]["config"])
    github = (load_json(config_path) if config_path.is_file() else {}).get("github") or {}
    projects = {project.get("alias"): project for project in github.get("projects") or [] if isinstance(project, dict)}
    keys = list(composer.contract["common_frontmatter"]["required"])
    by_id = {node.get("graph_node_id"): node for node in nodes}
    seen: set[str] = set()
    plan = []
    for index, entry in enumerate(entries):
        label = f"links[{index}]"
        _check_keys(entry, {"graph_node_id", "issue_linkage", "github_project_linkages"}, label)
        graph_node_id = entry.get("graph_node_id")
        if graph_node_id not in by_id or graph_node_id in seen:
            raise WriterError("unknown_node", f"{label}: {graph_node_id!r} is absent or repeated")
        seen.add(graph_node_id)
        before_node = by_id[graph_node_id]
        # A member's task document belongs to register-package (materialize refreshes it), so link-github writes the graph only.
        member = is_package_member(before_node)
        _require_keys(before_node, [] if member else keys, label)
        if before_node["tracker_binding"] != "github":
            raise WriterError("link_github_requires_github_binding",
                              f"{label}: {graph_node_id} is tracker_binding={before_node['tracker_binding']}; switch it with bind-github first")
        node = copy.deepcopy(before_node)
        issue = entry.get("issue_linkage")
        if issue is not None:  # a failed issue-create proposes null: nothing to record, and this verb never unlinks.
            if not isinstance(issue, dict) or issue.get("repo") != github.get("issue_repository"):
                raise WriterError("issue_linkage_conflict", f"{label}.issue_linkage must name github.issue_repository {github.get('issue_repository')!r}")
            current = before_node["issue_linkage"]
            if current and (current.get("repo"), current.get("issue_number")) != (issue.get("repo"), issue.get("issue_number")):
                raise WriterError("issue_linkage_conflict", f"{label}: {graph_node_id} is already linked to {current.get('repo')}#{current.get('issue_number')}")
            saved = dict(current or issue)
            if "field_snapshot" in issue:
                snapshot = issue["field_snapshot"]
                observed = {"title": node["title"],
                            "state": "closed" if node["status"] in {"done", "closed", "tombstoned"} else "open"}
                if not isinstance(snapshot, dict) or not snapshot or any(
                    observed.get(field) != value or field not in observed
                    for field, value in snapshot.items() if field != "state_reason"
                ) or ("state_reason" in snapshot and (snapshot.get("state"), snapshot["state_reason"]) not in (
                    ("open", None), ("closed", "COMPLETED"), ("closed", "NOT_PLANNED"), ("closed", "DUPLICATE"),
                )):
                    raise WriterError("invalid_issue_snapshot", f"{label}: Issue snapshot must match the local title/state")
                saved["field_snapshot"] = {**((current or {}).get("field_snapshot") or {}), **snapshot}
            node["issue_linkage"] = saved  # retain the first linked_at on repeat observations
        links = entry.get("github_project_linkages")
        if links is not None:
            if not isinstance(links, list) or not all(isinstance(link, dict) for link in links):
                raise WriterError("invalid_input", f"{label}.github_project_linkages must be an array of objects")
            merged = {link.get("project_alias"): link for link in before_node["github_project_linkages"]}
            aliases: set[str] = set()
            for link in links:
                alias = link.get("project_alias")
                project = projects.get(alias)
                if alias in aliases or project is None:
                    raise WriterError("unknown_project_alias", f"{label}: project alias {alias!r} is repeated or not configured in github.projects")
                aliases.add(alias)
                if any(link.get(key) != project.get(key) for key in ("owner_type", "owner_login", "project_number")):
                    raise WriterError("project_identity_mismatch", f"{label}: {alias} owner/project_number differs from github.projects")
                previous = merged.get(alias) or {}
                if link.get("sync_state") == "pending_retry":
                    link = {**link}
                    # A read failure leaves these observations unknown. Keep the existing linkage.
                    for key in ("project_id", "item_id", "last_synced_at"):
                        if link.get(key) is None:
                            link[key] = previous.get(key)
                if previous.get("project_id") and link.get("project_id") != previous["project_id"]:
                    raise WriterError("project_identity_mismatch", f"{label}: {alias} is already linked to project {previous['project_id']}")
                if previous.get("item_id") and link.get("item_id") != previous["item_id"]:
                    raise WriterError("project_item_conflict", f"{label}: {alias} is already linked to item {previous['item_id']}")
                snapshot = link.get("field_snapshot", {})
                if not isinstance(snapshot, dict):
                    raise WriterError("invalid_input", f"{label}: {alias} field_snapshot must be an object")
                merged[alias] = {**link, "linked_at": previous.get("linked_at") or link.get("linked_at"),
                                 "field_snapshot": {**(previous.get("field_snapshot") or {}), **snapshot}}
            node["github_project_linkages"] = list(merged.values())
        if node == before_node:
            continue
        detail = {"graph_node_id": graph_node_id, "file_path": node["file_path"],
                  "issue_linked": node["issue_linkage"] != before_node["issue_linkage"],
                  "project_aliases_linked": sorted(a for a in aliases) if links is not None else [],
                  "body_preserved": True, "graph_only": member}
        if member:  # the member's file, if any, is system-dev-planner's; record the linkage in the graph alone.
            plan.append({"node": node, "before_node": before_node, "path": None, "before": None, "text": None, "detail": detail})
            continue
        target_path = contained(root / str(before_node["file_path"]), root, must_exist=True)
        before_bytes = target_path.read_bytes()
        frontmatter = VGS.frontmatter_of(target_path)
        if frontmatter.get("graph_node_id") != graph_node_id or frontmatter.get("file_path") != before_node["file_path"]:
            raise WriterError("artifact_parity_error", f"{label}: frontmatter identity differs from the graph node")
        front, lines = _split_frontmatter(before_bytes.decode("utf-8"), str(before_node["file_path"]))
        text = _frontmatter(node, keys, _unmanaged_frontmatter(front, keys)) + "".join(lines)
        plan.append({"node": node, "before_node": before_node, "path": target_path, "before": before_bytes, "text": text,
                     "detail": detail})
    return plan


def _plan_lifecycle(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
                    composer: Composer, now: str) -> list[dict[str, Any]]:
    """C26 の完了要求を task へ投影する: task_patch.set の key だけを graph と frontmatter に写し、本文は変えない。

    完了は内容の変更ではないので evaluation_status と readiness は残す。before-image (graph と artifact の sha256) は
    lock の中で照合し直し、C26 が request を書いた後に動いた graph/artifact へは書かない。exact-13 package member の
    file は system-dev-planner の frontmatter なので、作り直さず set の key の行だけを置き換える。
    """
    patch = payload["task_patch"]
    graph_node_id = patch["graph_node_id"]
    label = f"task_patch {graph_node_id}"
    before_node = next((node for node in nodes if node.get("graph_node_id") == graph_node_id), None)
    if before_node is None or before_node.get("file_path") != patch.get("file_path"):
        raise WriterError("unknown_node", f"{label}: node or file_path is not in the graph")
    graph_path = contained(Path(ctx["local_state_paths"]["graph"]), root, must_exist=True)
    target_path = contained(root / str(before_node["file_path"]), root, must_exist=True)
    before_bytes = target_path.read_bytes()
    if (_sha256(graph_path.read_bytes()), _sha256(before_bytes)) != (payload["graph_sha256_before"], patch["artifact_sha256_before"]):
        raise WriterError("lifecycle_before_image_mismatch", f"{label}: graph/artifact changed after C26 wrote the request")
    node = {**copy.deepcopy(before_node), **copy.deepcopy(patch["set"])}
    member = is_package_member(before_node)
    front, lines = _split_frontmatter(before_bytes.decode("utf-8"), str(before_node["file_path"]))
    if member:
        text = "---\n" + "".join(_replace_frontmatter(front, patch["set"], label)) + "---\n" + "".join(lines)
    else:
        keys = list(composer.contract["common_frontmatter"]["required"])
        _require_keys(before_node, keys, label)
        text = _frontmatter(node, keys, _unmanaged_frontmatter(front, keys)) + "".join(lines)
    return [{"node": node, "before_node": before_node, "path": target_path, "before": before_bytes, "text": text,
             "member": member, "detail": {"graph_node_id": graph_node_id, "file_path": node["file_path"],
                                          "status": {"before": before_node.get("status"), "after": node["status"]},
                                          "body_preserved": True, "package_member": member}}]


def _plan_link_beads(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
                     composer: Composer, now: str) -> list[dict[str, Any]]:
    """C28 (bd-bridge create) の起票結果を、beads 束縛の node の beads_linkage として記録する。

    link-github と対称に、linkage は Beads 側の状態の写しなので evaluation_status と updated_at は変えず、最初の
    linked_at と github_mirror (bd github sync --push-only の viewer) を保つ。bd issue の付け替えと、同じ bd issue を
    2つの node に付けることは拒否する (external_ref=graph_node_id が冪等キーで、1 node に 1 issue)。linkage を外す
    操作はしない。exact-13 package member も受け、member の linkage は graph だけに記録する (receipt は graph_only。
    文書は `register-package.py materialize` で揃える)。
    """
    entries = payload.get("links")
    if set(payload) - {"links"} or not isinstance(entries, list) or not entries or not all(isinstance(item, dict) for item in entries):
        raise WriterError("invalid_input", "link-beads input is {links:[{graph_node_id, bd_issue_id, sync_state?}]}")
    keys = list(composer.contract["common_frontmatter"]["required"])
    by_id = {node.get("graph_node_id"): node for node in nodes}
    owners = {(node.get("beads_linkage") or {}).get("bd_issue_id"): node.get("graph_node_id")
              for node in nodes if node.get("beads_linkage")}
    seen: set[str] = set()
    plan = []
    for index, entry in enumerate(entries):
        label = f"links[{index}]"
        _check_keys(entry, {"graph_node_id", "bd_issue_id", "sync_state"}, label)
        graph_node_id = entry.get("graph_node_id")
        if graph_node_id not in by_id or graph_node_id in seen:
            raise WriterError("unknown_node", f"{label}: {graph_node_id!r} is absent or repeated")
        seen.add(graph_node_id)
        before_node = by_id[graph_node_id]
        member = is_package_member(before_node)
        _require_keys(before_node, [] if member else keys, label)
        if before_node["tracker_binding"] != "beads":
            raise WriterError("link_beads_requires_beads_binding",
                              f"{label}: {graph_node_id} is tracker_binding={before_node['tracker_binding']}; only beads-bound nodes link to bd issues")
        issue_id = entry.get("bd_issue_id")
        if not isinstance(issue_id, str) or not issue_id.strip():
            raise WriterError("invalid_input", f"{label}.bd_issue_id must be a non-empty string")
        current = before_node["beads_linkage"] or {}
        state = entry.get("sync_state") or current.get("sync_state") or "linked"
        if state not in BEADS_SYNC_STATES:
            raise WriterError("invalid_input", f"{label}.sync_state must be one of {sorted(BEADS_SYNC_STATES)}")
        if current.get("bd_issue_id") not in {None, issue_id}:
            raise WriterError("beads_linkage_conflict", f"{label}: {graph_node_id} is already linked to {current['bd_issue_id']}")
        if owners.get(issue_id, graph_node_id) != graph_node_id:
            raise WriterError("beads_linkage_conflict", f"{label}: {issue_id} is already linked to {owners[issue_id]}")
        owners[issue_id] = graph_node_id  # a second entry naming the same issue in this batch hits the check above
        node = copy.deepcopy(before_node)
        node["beads_linkage"] = {**current, "bd_issue_id": issue_id, "linked_at": current.get("linked_at") or now, "sync_state": state}
        if node == before_node:
            continue
        detail = {"graph_node_id": graph_node_id, "file_path": node["file_path"], "bd_issue_id": issue_id,
                  "sync_state": {"before": current.get("sync_state"), "after": state},
                  "body_preserved": True, "graph_only": member}
        if member:
            plan.append({"node": node, "before_node": before_node, "path": None, "before": None, "text": None, "detail": detail})
            continue
        target_path = contained(root / str(before_node["file_path"]), root, must_exist=True)
        before_bytes = target_path.read_bytes()
        frontmatter = VGS.frontmatter_of(target_path)
        if frontmatter.get("graph_node_id") != graph_node_id or frontmatter.get("file_path") != before_node["file_path"]:
            raise WriterError("artifact_parity_error", f"{label}: frontmatter identity differs from the graph node")
        front, lines = _split_frontmatter(before_bytes.decode("utf-8"), str(before_node["file_path"]))
        text = _frontmatter(node, keys, _unmanaged_frontmatter(front, keys)) + "".join(lines)
        plan.append({"node": node, "before_node": before_node, "path": target_path, "before": before_bytes, "text": text,
                     "detail": detail})
    return plan


def _repo_json(root: Path, ref: Any, label: str) -> tuple[str, bytes, dict[str, Any]]:
    """A repo-relative JSON object as (normalized ref, bytes, value); anything else is an input error."""
    if not isinstance(ref, str) or not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
        raise WriterError("invalid_input", f"{label} must be a repo-relative path")
    try:
        data = contained(root / ref, root, must_exist=True).read_bytes()
        value = json.loads(data)
    except (ContractError, OSError, ValueError) as exc:
        raise WriterError("invalid_input", f"{label}: {ref} is unreadable ({exc})") from exc
    if not isinstance(value, dict):
        raise WriterError("invalid_input", f"{label}: {ref} is not a JSON object")
    return Path(ref).as_posix(), data, value


def _promoted_member(node: dict[str, Any] | None, feature: str, package_id: Any) -> bool:
    if not node or (node.get("parent_feature"), node.get("feature_package_id")) != (feature, package_id):
        return False
    readiness = (node.get("implementation_readiness") or {}).get("status")
    return node.get("status") != "tombstoned" and (node.get("confirmation_status"), node.get("evaluation_status"), readiness) == PROMOTED_STATE


def _plan_confirm_feature(payload: dict[str, Any], nodes: list[dict[str, Any]], root: Path, ctx: dict[str, Any],
                          composer: Composer, now: str) -> list[dict[str, Any]]:
    """system-dev-planner の評価 PASS で昇格し register-package が登録した exact-13 package を根拠に、計画元の feature を確定する。

    feature は C14 の macro contract で draft として登録され、確定へ進める経路はこれだけである (update は pass を
    stale へ戻すだけ)。根拠の鎖は feature context → package の source_feature_digest → 昇格の receipt と
    plan-findings (同じ canonical digest で PASS) → C02 の登録 receipt → graph 上の昇格済みの 13 member で、1 つでも
    食い違えば止める。evaluated_digest には evaluator が実際に評価した package の canonical digest を pin する
    (member の evaluated_digest と同じ値なので、validate-readiness-binding と同じ物差しで照合できる)。
    本文は変えず frontmatter だけを再生成する (bind-github と同じ形)。
    """
    entries = payload.get("confirmations")
    if set(payload) - {"confirmations"} or not isinstance(entries, list) or not entries or not all(isinstance(item, dict) for item in entries):
        raise WriterError("invalid_input", "confirm-feature input is {confirmations:[{graph_node_id, package, receipt, feature_context}]}")
    keys = list(composer.contract["common_frontmatter"]["required"])
    by_id = {node.get("graph_node_id"): node for node in nodes}
    seen: set[str] = set()
    plan = []
    for index, entry in enumerate(entries):
        label = f"confirmations[{index}]"
        _check_keys(entry, CONFIRM_KEYS, label)
        if set(entry) != CONFIRM_KEYS:
            raise WriterError("invalid_input", f"{label} lacks {sorted(CONFIRM_KEYS - set(entry))}")
        graph_node_id = entry.get("graph_node_id")
        if graph_node_id not in by_id or graph_node_id in seen:
            raise WriterError("unknown_node", f"{label}: {graph_node_id!r} is absent or repeated")
        seen.add(graph_node_id)
        before_node = by_id[graph_node_id]
        # The kind comes first: a task lacks the macro keys, and "not a feature" is the reason to report.
        if before_node.get("artifact_kind") != "feature" or before_node.get("status") in {"closed", "tombstoned"}:
            raise WriterError("feature_confirmation_requires_feature",
                              f"{label}: {graph_node_id} is a {before_node.get('status')} {before_node.get('artifact_kind')}; only a live feature is confirmed")
        _require_keys(before_node, keys, label)
        context_ref, context_bytes, context = _repo_json(root, entry["feature_context"], f"{label}.feature_context")
        package_ref, _, package = _repo_json(root, entry["package"], f"{label}.package")
        receipt_ref, _, receipt = _repo_json(root, entry["receipt"], f"{label}.receipt")
        published = Path(package_ref).parent
        promotion_ref, _, promotion = _repo_json(root, (published / "atomic-promotion-receipt.json").as_posix(), f"{label}.package")
        _, _, registration = _repo_json(root, (published / "dev-graph-registration.json").as_posix(), f"{label}.package")
        findings_ref, _, findings = _repo_json(root, (published / "plan-findings.json").as_posix(), f"{label}.package")

        # The context the planner read must still say what the feature node says (architecture_refs are cited by id or path).
        if context.get("graph_node_id") != graph_node_id or context.get("artifact_kind") != "feature":
            raise WriterError("feature_context_mismatch", f"{label}: {context_ref} is not the feature context of {graph_node_id}")
        differ = [key for key in (*MACRO_TEXT_KEYS, *MACRO_LIST_KEYS) if key != "architecture_refs" and context.get(key) != before_node.get(key)]
        cited = context.get("architecture_refs")
        cited = {ref for ref in cited if isinstance(ref, str)} if isinstance(cited, list) else set()
        uncited = [ref for ref in before_node["architecture_refs"] if ref not in cited and (by_id.get(ref) or {}).get("file_path") not in cited]
        if differ or uncited:
            raise WriterError("feature_context_mismatch",
                              f"{label}: {context_ref} differs from {graph_node_id} in {differ} and does not cite architecture {uncited}")
        context_digest = "sha256:" + hashlib.sha256(context_bytes).hexdigest()

        package_id, digest, members = package.get("feature_package_id"), receipt.get("source_digest"), package.get("task_node_ids")
        registered = receipt.get("node_ids")
        promotion_path = registration.get("promotion_receipt")
        chain = {
            "package.parent_feature": package.get("parent_feature") == graph_node_id,
            "package.source_feature_digest": package.get("source_feature_digest") == context_digest,
            "package.task_node_ids": isinstance(members, list) and len(members) == len(set(members)) == 13,
            "receipt.status": receipt.get("status") == "registered",
            "receipt.package": (receipt.get("parent_feature"), receipt.get("feature_package_id")) == (graph_node_id, package_id),
            "receipt.node_ids": isinstance(registered, list) and isinstance(members, list) and sorted(registered) == sorted(members),
            "receipt.source_digest": isinstance(digest, str) and bool(DIGEST.match(digest)),
            "registration": (registration.get("source_digest"), registration.get("parent_feature"), registration.get("feature_package_id"))
            == (digest, graph_node_id, package_id) and isinstance(promotion_path, str)
            and (root / promotion_path).resolve() == (root / promotion_ref).resolve(),
        }
        broken = sorted(name for name, ok in chain.items() if not ok)
        if broken:
            raise WriterError("package_receipt_mismatch", f"{label}: {context_ref}, {package_ref} and {receipt_ref} disagree on {broken}")
        quality = promotion.get("quality_conditions")
        if (promotion.get("status") != "promoted" or promotion.get("implementation_readiness") != "complete"
                or {promotion.get(key) for key in ("staging_digest", "evaluated_digest", "published_digest")} != {digest}
                or not isinstance(quality, dict) or not quality or set(quality.values()) != {"PASS"}):
            raise WriterError("package_not_promoted", f"{label}: {promotion_ref} is not a promotion of {digest} with every quality condition PASS")
        evaluator = findings.get("evaluator")
        if (findings.get("verdict") != "PASS" or findings.get("evaluated_digest") != digest
                or not isinstance(evaluator, dict) or evaluator.get("name") != PLAN_EVALUATOR_NAME):
            raise WriterError("plan_evaluation_not_pass", f"{label}: {findings_ref} is not a {PLAN_EVALUATOR_NAME} PASS on {digest}")
        unpromoted = [member for member in members if not _promoted_member(by_id.get(member), graph_node_id, package_id)]
        if unpromoted:
            raise WriterError("package_member_not_promoted", f"{label}: {unpromoted} are not promoted members of {package_id} in the graph",
                              [{"node": member, "code": "package_member_not_promoted", "detail": str(package_id)} for member in unpromoted])

        target_path = contained(root / str(before_node["file_path"]), root, must_exist=True)
        before_bytes = target_path.read_bytes()
        frontmatter = VGS.frontmatter_of(target_path)
        if frontmatter.get("graph_node_id") != graph_node_id or frontmatter.get("file_path") != before_node["file_path"]:
            raise WriterError("artifact_parity_error", f"{label}: frontmatter identity differs from the graph node")
        front, lines = _split_frontmatter(before_bytes.decode("utf-8"), str(before_node["file_path"]))
        # The body is kept as is, so its projections must already mirror the macro being confirmed.
        top: dict[str, dict[str, Any]] = {}
        for head in _headings(lines):
            if head["level"] <= 2:
                top.setdefault(head["title"], head)
        state = {"subtypes": [], "api_count": 0, "node": before_node}
        diverged = [name for name in MACRO_SECTIONS if name not in top
                    or _own_text(lines, top[name]).strip("\n") != composer.expected("feature", name, state).strip("\n")]
        if diverged:
            raise WriterError("feature_projection_diverged",
                              f"{label}: {diverged} no longer mirror the frontmatter; re-render them with `update` before confirming")
        fill = composer.readiness("feature", before_node["artifact_subtypes"], lines)
        if fill:
            raise WriterError("feature_readiness_incomplete", f"{label}: fill {[item['item'] for item in fill]} before confirming",
                              [{"node": graph_node_id, "code": "missing_section", "detail": item["item"]} for item in fill])

        evidence = {"evaluator": FEATURE_EVALUATOR, "evidence_ref": findings_ref, "evaluated_digest": digest.split(":", 1)[1]}
        status = "active" if before_node["status"] == "draft" else before_node["status"]
        readiness = (before_node["implementation_readiness"] or {}).get("status")
        if (before_node["status"], before_node["confirmation_status"], before_node["evaluation_status"], readiness,
                before_node["confirmation_evidence"]) == (status, *PROMOTED_STATE, evidence):
            continue
        node = copy.deepcopy(before_node)
        node.update({"status": status, "confirmation_status": "confirmed", "evaluation_status": "pass",
                     "confirmation_evidence": evidence, "updated_at": now,
                     "implementation_readiness": {"status": "complete", "missing_sections": [], "checked_at": now}})
        text = _frontmatter(node, keys, _unmanaged_frontmatter(front, keys)) + "".join(lines)
        plan.append({"node": node, "before_node": before_node, "path": target_path, "before": before_bytes, "text": text,
                     "detail": {"graph_node_id": graph_node_id, "file_path": node["file_path"],
                                **{key: {"before": before_node[key], "after": node[key]}
                                   for key in ("status", "confirmation_status", "evaluation_status")},
                                "confirmation_evidence": evidence, "feature_context": context_ref,
                                "feature_context_digest": context_digest, "package": package_ref, "receipt": receipt_ref,
                                "promoted_members": len(members), "body_preserved": True}})
    return plan


# ---------------------------------------------------------------- transaction

PLANNED_KEYS = ("graph_node_id", "artifact_kind", "status", "confirmation_status", "evaluation_status",
                "depends_on", "parent_feature", "tracker_binding")


def _findings(proposed: list[dict[str, Any]], baseline: list[dict[str, Any]], staged_ids: set[str],
              staging: Path, root: Path, schema: dict[str, Any], contract: dict[str, Any]) -> list[dict[str, str]]:
    def collect(nodes: list[dict[str, Any]], staged: set[str]) -> list[dict[str, str]]:
        found = [item for index, node in enumerate(nodes) for item in VGS.schema_findings(node, schema, index)]
        found += VGS.domain_findings(nodes)
        found += VGS.artifact_findings([node for node in nodes if node.get("graph_node_id") not in staged], root, contract)
        found += VGS.artifact_findings([node for node in nodes if node.get("graph_node_id") in staged], staging, contract)
        return found

    known = {json.dumps(item, sort_keys=True) for item in collect(baseline, set())}
    return [item for item in collect(proposed, staged_ids)
            if item["node"] in staged_ids or json.dumps(item, sort_keys=True) not in known]


def _transact(args: argparse.Namespace, planner: Callable[..., list[dict[str, Any]]],
              source: tuple[dict[str, Any], bytes, dict[str, Any]] | None = None) -> dict[str, Any]:
    ctx = source[0] if source else _context(args.repo_root, args.config)
    root = Path(ctx["repo_root"]).resolve(strict=True)
    if source:
        # apply-lifecycle-request: the request C26 left under the git-common-dir (outside a linked worktree) is the input.
        _, input_bytes, payload = source
    else:
        # A relative --input is repo-relative, like every other path the writer handles; cwd never matters.
        input_path = contained(Path(args.input) if Path(args.input).is_absolute() else root / args.input, root)
        input_bytes = input_path.read_bytes()
        payload = json.loads(input_bytes)
    if not isinstance(payload, dict):
        raise WriterError("invalid_input", "input must be a JSON object")
    graph_path = contained(Path(ctx["local_state_paths"]["graph"]), root, must_exist=False)
    if not graph_path.is_file():
        raise WriterError("graph_missing", "C24 graph is absent; run run-dev-graph-init first")
    receipts = contained(graph_path.parent / "receipts", root, must_exist=False)
    schema = load_json(VGS.SCHEMA_PATH)
    contract = load_json(VGS.TEMPLATE_CONTRACT_PATH)

    def perform() -> dict[str, Any]:
        graph_bytes = graph_path.read_bytes()
        current = json.loads(graph_bytes)
        nodes = VGS.nodes_of(current) if isinstance(current, dict) and "nodes" in current else None
        if nodes is None:
            raise WriterError("graph_invalid", "graph must be an object with nodes[]")
        revision_before = current.get("graph_revision", 0)
        if isinstance(revision_before, bool) or not isinstance(revision_before, int) or revision_before < 0:
            raise WriterError("graph_invalid", "graph_revision must be a non-negative integer")
        expected = payload.get("expected_graph_revision")
        if expected is None and not args.dry_run:
            # The CAS is what binds an apply to the preview the user saw; an apply without it could land on any revision.
            raise WriterError("missing_expected_graph_revision", "apply needs expected_graph_revision = graph_revision_before of the R2 preview")
        if expected is not None and (isinstance(expected, bool) or not isinstance(expected, int)):
            raise WriterError("invalid_input", "expected_graph_revision must be an integer")
        if expected is not None and expected != revision_before:
            raise WriterError("graph_revision_conflict", f"expected {expected}, graph is at {revision_before}")
        composer = Composer(root, contract)
        now = utc_now()
        plan = planner({key: value for key, value in payload.items() if key != "expected_graph_revision"},
                       nodes, root, ctx, composer, now)
        base = {"owner": OWNER, "operation": args.command, "repository_id": ctx["repository_id"],
                "graph_path": graph_path.relative_to(root).as_posix(), "graph_revision_before": revision_before,
                "input_sha256": _sha256(input_bytes)}
        if not plan:
            return {**base, "status": "noop", "valid": True, "dry_run": bool(args.dry_run), "idempotent": True,
                    "applied_count": 0, "write_count": 0, "graph_revision_after": revision_before}
        # A graph-only entry (path None: a package member's linkage) stages no artifact, so only the findings it
        # introduces block it; every staged node must come out clean. A package member's own file keeps
        # system-dev-planner's frontmatter rather than the C02 contract, so its lifecycle edit is judged the same way.
        staged_ids = {item["node"]["graph_node_id"] for item in plan if item["path"] is not None and not item.get("member")}
        replacements = {item["node"]["graph_node_id"]: item["node"] for item in plan}
        proposed_nodes = [replacements.pop(node.get("graph_node_id"), node) for node in nodes]
        proposed_nodes += [item["node"] for item in plan if item["before_node"] is None]
        proposed = copy.deepcopy(current)
        proposed["nodes"] = proposed_nodes
        proposed["graph_revision"] = revision_before + 1
        with tempfile.TemporaryDirectory(prefix="dev-graph-node-") as staging_dir:
            staging = Path(staging_dir).resolve()
            for item in plan:
                if item["node"]["graph_node_id"] not in staged_ids:
                    continue
                staged = staging / item["node"]["file_path"]
                staged.parent.mkdir(parents=True, exist_ok=True)
                staged.write_text(item["text"], encoding="utf-8")
            findings = _findings(proposed_nodes, nodes, staged_ids, staging, root, schema, contract)
        if findings:
            raise WriterError("pre_write_validation_failed", f"{len(findings)} validate-graph-schema finding(s)", findings)
        receipt_path = receipts / f"node-r{revision_before + 1:06d}-{args.command}.json"
        receipt = {
            **base, "schema_version": "1.0.0", "status": "applied", "recorded_at": now,
            "graph_revision_after": revision_before + 1, "graph_digest_after": _canonical_digest(proposed),
            "applied_count": len(plan), "node_ids": [item["node"]["graph_node_id"] for item in plan],
            "pre_write_validation": {"validator": "validate-graph-schema.py", "findings": 0},
            "template_sources": sorted(composer.sources),
            "artifacts": [{**item["detail"],
                           "sha256_before": _sha256(item["before"]) if item["before"] is not None else None,
                           "sha256_after": _sha256(item["text"].encode("utf-8")) if item["text"] is not None else None}
                          for item in plan],
            "receipt_path": receipt_path.relative_to(root).as_posix(),
        }
        if args.dry_run:
            # planned_nodes carries the state each node would be registered with, so a downstream dry-run (C28
            # create --dry-run --planned-preview) judges the promotion gate without this graph write.
            planned_nodes = [{**{key: item["node"][key] for key in PLANNED_KEYS if key in item["node"]},
                              "implementation_readiness": {"status": (item["node"].get("implementation_readiness") or {}).get("status")}}
                             for item in plan]
            return {**receipt, "status": "preview", "valid": True, "dry_run": True, "planned_count": len(plan),
                    "planned_nodes": planned_nodes, "applied_count": 0, "write_count": 0}
        written: list[tuple[Path, bytes | None]] = []
        graph_written = False
        try:
            for item in plan:
                if item["path"] is None:
                    continue
                if item["before"] is not None and item["path"].read_bytes() != item["before"]:
                    raise WriterError("artifact_changed_during_write", item["node"]["file_path"])
                _write_atomic(item["path"], item["text"].encode("utf-8"), create_only=item["before"] is None)
                written.append((item["path"], item["before"]))
            atomic_json(graph_path, proposed)
            graph_written = True
            _create_receipt(receipt_path, receipt)
        except BaseException as exc:
            # Restore every step independently so one failed restore does not strand the others.
            restores = ([(graph_path, graph_bytes)] if graph_written else []) + list(reversed(written))
            failures = []
            for path, before in restores:
                try:
                    if before is None:
                        path.unlink(missing_ok=True)
                    else:
                        _write_atomic(path, before, create_only=False)
                except OSError as error:
                    action = "remove created file" if before is None else f"restore sha256 {_sha256(before)}"
                    failures.append({"node": path.relative_to(root).as_posix(), "code": "rollback_failed",
                                     "detail": f"{action}: {error}"})
            if failures:
                raise WriterError("rollback_incomplete", f"{type(exc).__name__}: {exc}; restore the listed paths by hand", failures) from exc
            raise
        return {**receipt, "valid": True, "dry_run": False, "write_count": len(plan) + 2}

    if args.dry_run:
        return perform()
    with _single_writer(graph_path):
        return perform()


def _create_receipt(path: Path, receipt: dict[str, Any]) -> None:
    data = json_bytes(receipt)
    try:
        _write_atomic(path, data, create_only=True)
    except WriterError as exc:
        if exc.code != "artifact_path_exists":
            raise
        raise WriterError("immutable_receipt_exists", str(path)) from exc


# ---------------------------------------------------------------- C26 lifecycle request

LIFECYCLE_OPERATION = "apply-lifecycle-request"
LIFECYCLE_SET_KEYS = {"status", "updated_at", "completion_evidence", "pull_request_linkages"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _coordination_path(authority: Path, raw: str, *, must_exist: bool) -> Path:
    candidate = Path(raw).expanduser().resolve(strict=must_exist)
    if candidate.parent != authority:
        raise WriterError("lifecycle_path_outside_authority", f"{raw} must be a direct child of {authority}")
    return candidate


def _check_lifecycle_request(request: Any, graph_relative: str) -> None:
    """The request reconcile-github-lifecycle `_writer_request` writes; anything else is refused before the graph is read."""
    def invalid(detail: str) -> WriterError:
        return WriterError("lifecycle_request_invalid", detail)

    if not isinstance(request, dict) or (request.get("schema_version"), request.get("owner"), request.get("operation"),
                                         request.get("status")) != ("1.1", OWNER, LIFECYCLE_OPERATION, "pending"):
        raise invalid("identity/status mismatch")
    if request.get("request_digest") != _canonical_digest({key: value for key, value in request.items()
                                                           if key != "request_digest"}).removeprefix("sha256:"):
        raise invalid("request_digest mismatch")
    if not isinstance(request.get("event_key"), str) or not request["event_key"]:
        raise invalid("event_key is required")
    if request.get("graph_path") != graph_relative:
        raise invalid(f"graph_path must be the C24 graph {graph_relative}")
    revision = request.get("graph_revision_before")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        raise invalid("graph_revision_before must be a non-negative integer")
    patch = request.get("task_patch")
    if not isinstance(patch, dict) or not isinstance(patch.get("graph_node_id"), str) or not isinstance(patch.get("set"), dict):
        raise invalid("task_patch is {graph_node_id, file_path, artifact_sha256_before, set}")
    if not all(isinstance(value, str) and HEX64.match(value)
               for value in (request.get("graph_sha256_before"), patch.get("artifact_sha256_before"))):
        raise invalid("graph_sha256_before and artifact_sha256_before must be sha256 hex")
    if set(patch["set"]) - LIFECYCLE_SET_KEYS:
        raise invalid(f"task_patch.set accepts only {sorted(LIFECYCLE_SET_KEYS)}")
    completion = patch["set"].get("completion_evidence")
    if patch["set"].get("status") != "done" or not isinstance(completion, dict) or completion.get("status") != "done":
        raise invalid("task_patch.set must project the durable done state")
    if request.get("feature_patch") is not None:
        raise WriterError("feature_rollup_not_supported", "apply-lifecycle-request does not take a feature rollup; complete "
                          "the task without --registration-receipt, then run the feature rollup")


def _front_status(path: Path) -> str | None:
    front, _ = _split_frontmatter(path.read_text(encoding="utf-8"), path.name)
    for line in front:
        match = FRONT_KEY.match(line)
        if match and match.group(1) == "status":
            return line[match.end():].strip().strip("\"'")
    return None


def _apply_lifecycle(args: argparse.Namespace) -> dict[str, Any]:
    """C26 の writer request を C02 として適用し、C26 が照合する receipt を completion-receipts へ書く。

    request と receipt は `<git-common-dir>/dev-graph/completion-receipts` 直下だけを受ける。receipt を書く前に落ちた
    retry は、graph が既に request の完了状態 (revision+1) を持つので書き直さず idempotent な receipt だけを返す。
    """
    ctx = _context(args.repo_root, args.config)
    root = Path(ctx["repo_root"]).resolve(strict=True)
    authority = (Path(ctx["git_common_dir"]) / "dev-graph" / "completion-receipts").resolve()
    request_path = _coordination_path(authority, args.request, must_exist=True)
    receipt_path = _coordination_path(authority, args.receipt, must_exist=False)
    if request_path == receipt_path:
        raise WriterError("lifecycle_request_invalid", "request and receipt paths must differ")
    request_bytes = request_path.read_bytes()
    request = json.loads(request_bytes)
    graph_path = contained(Path(ctx["local_state_paths"]["graph"]), root, must_exist=True)
    _check_lifecycle_request(request, graph_path.relative_to(root).as_posix())
    patch, revision = request["task_patch"], request["graph_revision_before"]
    graph_bytes = graph_path.read_bytes()
    graph = json.loads(graph_bytes)
    node = next((row for row in VGS.nodes_of(graph) if row.get("graph_node_id") == patch["graph_node_id"]), None)
    if node is None or node.get("file_path") != patch.get("file_path"):
        raise WriterError("unknown_node", f"task_patch {patch['graph_node_id']}: node or file_path is not in the graph")
    artifact = contained(root / str(node["file_path"]), root, must_exist=True)
    if graph.get("graph_revision") == revision + 1 and all(node.get(key) == value for key, value in patch["set"].items()):
        if _front_status(artifact) != "done":
            raise WriterError("artifact_parity_error", f"{node['file_path']}: graph is done but the Markdown status is not")
        applied = {"graph_sha256_after": _sha256(graph_bytes), "graph_revision_after": revision + 1,
                   "task_artifact_sha256_after": _sha256(artifact.read_bytes()), "idempotent": True,
                   "node_receipt_path": None}
    else:
        payload = {"expected_graph_revision": revision, "graph_sha256_before": request["graph_sha256_before"], "task_patch": patch}
        written = _transact(argparse.Namespace(command=LIFECYCLE_OPERATION, dry_run=False), _plan_lifecycle,
                            (ctx, request_bytes, payload))
        graph_after = graph_path.read_bytes()
        if _canonical_digest(json.loads(graph_after)) != written["graph_digest_after"]:
            raise WriterError("graph_changed_after_write", "another writer moved the graph before the lifecycle receipt was written")
        applied = {"graph_sha256_after": _sha256(graph_after), "graph_revision_after": written["graph_revision_after"],
                   "task_artifact_sha256_after": written["artifacts"][0]["sha256_after"], "idempotent": False,
                   "node_receipt_path": written["receipt_path"]}
    receipt = {"schema_version": "1.0", "owner": OWNER, "operation": LIFECYCLE_OPERATION, "status": "applied",
               "event_key": request["event_key"], "graph_node_id": patch["graph_node_id"],
               "request_digest": request["request_digest"], **applied, "applied_at": utc_now()}
    atomic_json(receipt_path, receipt)
    return receipt


PLANNERS: dict[str, Callable[..., list[dict[str, Any]]]] = {
    "add": _plan_add, "update": _plan_update, "reimport-spec": _plan_reimport, "bind-github": _plan_bind_github, "link-github": _plan_link_github,
    "link-beads": _plan_link_beads, "confirm-feature": _plan_confirm_feature}


def _validate_spec_import(args: argparse.Namespace) -> dict[str, Any]:
    root = Path(args.repo_root).resolve(strict=True)
    spec_root = contained(Path(args.spec_dir), root)
    graph_path = contained(Path(args.graph), root)
    nodes = VGS.nodes_of(load_json(graph_path))
    if nodes is None:
        raise WriterError("graph_invalid", "graph must contain nodes[]")
    lineage = LINEAGE.lineage_findings(nodes, root, source_version=args.source_version)
    if lineage:
        if all(item["code"] == "lineage_version_mismatch" for item in lineage):
            raise WriterError("source_version_mismatch", "reimport live nodes with the current system-spec version", lineage)
        raise WriterError("source_lineage_unverified", "current system-spec inputs changed", lineage)
    by_id = {node.get("graph_node_id"): node for node in nodes}
    for node_id in args.node_id:
        node = by_id.get(node_id, {})
        if (node.get("status"), node.get("confirmation_status"), node.get("evaluation_status"),
                (node.get("implementation_readiness") or {}).get("status")) != ("done", "confirmed", "pass", "complete"):
            raise WriterError("spec_import_not_confirmed", f"{node_id}: current graph node is not a confirmed, complete import")
        _spec_confirmation(node.get("confirmation_evidence"), node.get("artifact_kind"),
                           node.get("source_lineage") or {}, root, spec_root, node_id)
    return {"valid": True, "node_ids": sorted(set(args.node_id)), "write_count": 0}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="C02 single writer for ordinary dev-graph artifacts")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate-spec-import", help="verify current source and confirmation evidence without writing")
    for key in ("--repo-root", "--graph", "--spec-dir"):
        validate.add_argument(key, required=True)
    validate.add_argument("--node-id", action="append", required=True)
    validate.add_argument("--source-version", help="verify the source version recorded by the caller")
    for name in PLANNERS:
        command = sub.add_parser(name)
        command.add_argument("--repo-root", required=True)
        command.add_argument("--input", required=True, help="repo-relative or absolute JSON inside the repo: add={artifacts:[...]}, update={updates:[...]}, reimport-spec={reimports:[...]}, bind-github={bindings:[...]}, link-github={links:[...]}, link-beads={links:[{graph_node_id, bd_issue_id, sync_state?}]}, confirm-feature={confirmations:[{graph_node_id, package, receipt, feature_context}]}")
        command.add_argument("--config", default=".dev-graph/config.json")
        command.add_argument("--dry-run", action="store_true")
    return parser


def _lifecycle_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="C02 consumer of the C26 completion lifecycle request")
    parser.add_argument("--operation", required=True, choices=[LIFECYCLE_OPERATION])
    parser.add_argument("--request", required=True, help="<git-common-dir>/dev-graph/completion-receipts/*.writer-request.json")
    parser.add_argument("--receipt", required=True, help="sibling path the applied receipt is written to")
    parser.add_argument("--repo-root", default=".", help="C26 starts the consumer with cwd = repo root")
    parser.add_argument("--config", default=".dev-graph/config.json")
    return parser


def main(argv: list[str] | None = None) -> int:
    raw = sys.argv[1:] if argv is None else argv
    lifecycle = any(arg == "--operation" or arg.startswith("--operation=") for arg in raw)
    args = (_lifecycle_parser() if lifecycle else _parser()).parse_args(raw)
    try:
        if lifecycle:
            result = _apply_lifecycle(args)
        elif args.command == "validate-spec-import":
            result = _validate_spec_import(args)
        else:
            result = _transact(args, PLANNERS[args.command])
        dump(result)
        return 0
    except WriterError as exc:
        broken = exc.code == "rollback_incomplete"
        # A broken rollback leaves the listed paths written, so the write count is unknown rather than 0.
        dump({"valid": False, "status": "error" if broken else "rejected", "code": exc.code, "error": exc.detail,
              "findings": exc.findings, "applied_count": 0, "write_count": None if broken else 0})
        return 2 if broken else 1
    except (ContractError, OSError, json.JSONDecodeError, KeyError, TypeError, ValueError, UnicodeDecodeError) as exc:
        dump({"valid": False, "status": "error", "code": type(exc).__name__, "error": str(exc),
              "applied_count": 0, "write_count": 0})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
