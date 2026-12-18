#!/usr/bin/env python3
# /// script
# name: lint-plugin-composition
# purpose: plugin-composition.yaml の SemVer・capability 実在・hook配線・dependency DAG/parityを検査する。
# inputs:
#   - argv: plugin-composition.yaml path(s) or --self-test
# outputs:
#   - stdout: OK status
#   - stderr: violation findings (FAIL) / warnings (WARN)
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: [extract-plugin-root.py]
# requires-python: ">=3.10"
# ///
"""Lint plugin-composition.yaml (CapabilityBundle 宣言) の構造整合を検査する。

検査項目:
  (a) capabilities[] の ref 重複            → FAIL
  (b) capabilities[] の ref 実在
      - kind=skill:   <plugin>/<ref>/SKILL.md   → FAIL
      - kind=agent:   <plugin>/<ref>.md         → FAIL
      - kind=command: <plugin>/<ref>.md         → FAIL
      - kind=hook:    "hook:<Event>[-<hint>]/<name>" 形式           → FAIL
  (c) hooks 宣言 ↔ .claude-plugin/plugin.json の hook 配線対応       → FAIL
      論理名(例: external-intelligence-observe)と script 実体名は 1:1 でないため
      イベント単位の件数一致で照合する (宣言数 == 配線 command 数)。
  (d) contract.interface.outputs のパス実在                          → WARN
      proposals/*.md 等は governance 発火まで空が正当なため FAIL にしない
      (オオカミ少年回避)。パス形でない概念名 (CapabilityManifest 等) は skip。
  (e) skill frontmatter script_refs ↔ dependencies(type=calls)      → FAIL
  (f) command 本文の同 bundle Skill/script dispatch ↔ dependencies      → FAIL
  (g) top-level version の SemVer X.Y.Z                              → FAIL
  (h) dependency endpoint 実在 / DAG 循環 / exact edge 重複      → FAIL

YAML パーサ非依存 (stdlib only): CI は pip install を行わないため、
flow-mapping 行 `- { kind: x, ref: y, tier: z }` と block 形
`- kind: x` + 字下げ `ref:/path:` の両形式を行ベースで読む。
YAML の JSON 表現は標準 json で読み、同じ構造・依存関係検査へ渡す。

Usage:
  lint-plugin-composition.py plugins/harness-creator/plugin-composition.yaml
  lint-plugin-composition.py --self-test

Exit 0 = ok (WARN は許容), 1 = violation (入力の parse/IO 不能を含む), 2 = usage error。

parse/IO 不能は 1 側に置く。2 を usage error と共有すると「引数を間違えただけ」と
読み分けられ、構造検査が 1 件も走っていないことが「違反 0 件」と同じ姿になる。
その状態では _unmeasured_finding() が未実施 N 件を明示する。
"""
from __future__ import annotations

import importlib.util
import json
import posixpath
import re
import shlex
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path, PurePosixPath

FLOW_ENTRY_RE = re.compile(r"^\s*-\s*\{(.*)\}\s*(?:#.*)?$")
BLOCK_ENTRY_RE = re.compile(r"^(\s*)-\s+([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*(?:#.*)?$")
KV_RE = re.compile(r"""([A-Za-z_][\w-]*)\s*:\s*("(?:[^"\\]|\\.)*"|'[^']*'|[^,}]+)""")
TOP_KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):\s*(?:#.*)?")
OUTPUTS_RE = re.compile(r"^\s*outputs:\s*\[(.*)\]\s*(?:#.*)?$")
HOOK_REF_RE = re.compile(r"^hook:([A-Za-z]+)(?:-[\w-]+)?/[\w.-]+$")
GLOB_CHARS = ("*", "?", "[")
FRONTMATTER_BOUNDARY_RE = re.compile(r"^---\s*$", re.MULTILINE)
BACKTICK_SCRIPT_RE = re.compile(r"`(scripts/[A-Za-z0-9_.\-/]+\.py)`")
SKILL_DISPATCH_RE = re.compile(r"\bSkill\s+`([A-Za-z0-9_.\-/]+)`", re.IGNORECASE)
SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
VERSION_REQUIREMENT_RE = re.compile(
    r"^(?:[<>=~^]{0,2}[0-9]+\.[0-9]+\.[0-9]+)"
    r"(?:\s+(?:[<>=~^]{0,2}[0-9]+\.[0-9]+\.[0-9]+))*$"
)
_SCHEMA_REL = Path("skills/run-build-skill/references/capability-manifest.schema.json")


def _capability_schema_path() -> Path:
    """harness-creator の CapabilityManifest schema を install 配置に依存せず解決する。

    親ディレクトリ起点の兄弟パスは install 先 (<cache>/<marketplace>/<plugin>/<version>/)
    で届かないので、同梱の scripts/extract-plugin-root.py に root を解かせる。
    見つからなければ実在しないパスを返し、_load_dependency_types() の fallback に任せる。
    """
    plugin_root = Path(__file__).resolve().parents[1]
    resolver = plugin_root / "scripts" / "extract-plugin-root.py"
    if not resolver.is_file():
        return Path("plugin:harness-creator") / _SCHEMA_REL
    spec = importlib.util.spec_from_file_location("_extract_plugin_root", resolver)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    found = module.resolve("harness-creator", plugin_root, Path.cwd())
    if found is None:
        return Path("plugin:harness-creator") / _SCHEMA_REL
    return Path(found) / _SCHEMA_REL


CAPABILITY_SCHEMA_PATH = _capability_schema_path()
_DEPENDENCY_TYPE_FALLBACK = {
    "calls", "reads", "extends", "evaluates", "emits", "writes", "delegates", "deploys"
}


def _load_dependency_types() -> set[str]:
    """Load the legal edge enum from the CapabilityManifest schema SSOT."""
    try:
        schema = json.loads(CAPABILITY_SCHEMA_PATH.read_text(encoding="utf-8"))
        values = (
            schema["definitions"]["kindPluginComposition"]["properties"]
            ["dependencies"]["items"]["properties"]["type"]["enum"]
        )
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return set(_DEPENDENCY_TYPE_FALLBACK)
    if not isinstance(values, list) or any(not isinstance(item, str) for item in values):
        return set(_DEPENDENCY_TYPE_FALLBACK)
    return set(values)


ALLOWED_DEPENDENCY_TYPES = _load_dependency_types()


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        return v[1:-1]
    return v


def _json_composition(text: str) -> tuple[dict | None, list[str]]:
    """JSON 表現の YAML を読む。壊れた JSON を空の YAML として扱わない。"""
    if not text.lstrip().startswith(("{", "[")):
        return None, []
    try:
        document = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, [f"composition JSON parse error: {exc}"]
    if not isinstance(document, dict):
        return None, ["composition must be an object"]
    return document, []


def _json_mapping_entries(document: dict, key: str, required: tuple[str, ...]) -> tuple[list[dict], list[str]]:
    entries = document.get(key, [])
    if not isinstance(entries, list):
        return [], [f"{key} must be an array"]
    errors = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"{key}[{index}] must be an object")
        elif any(not isinstance(entry.get(field), str) or not entry[field] for field in required):
            errors.append(f"{key}[{index}] requires string fields: {','.join(required)}")
    return entries if not errors else [], errors


def parse_composition(text: str) -> tuple[list[dict], list[str], list[str]]:
    """Returns (capabilities, outputs, parse_errors).

    capabilities: [{"kind": ..., "ref": ...}, ...] (ref は ref/path キーの値)
    outputs: contract.interface.outputs の要素リスト
    """
    document, errors = _json_composition(text)
    if errors:
        return [], [], errors
    if document is not None:
        caps, errors = _json_mapping_entries(document, "capabilities", ("kind",))
        for index, cap in enumerate(caps):
            ref = cap.get("ref", cap.get("path"))
            if not isinstance(ref, str) or not ref:
                errors.append(f"capabilities[{index}] requires a string ref/path")
        contract = document.get("contract", {})
        interface = contract.get("interface", {}) if isinstance(contract, dict) else None
        outputs = interface.get("outputs", []) if isinstance(interface, dict) else None
        if not isinstance(outputs, list) or any(not isinstance(item, str) for item in outputs):
            errors.append("contract.interface.outputs must be an array of strings")
            outputs = []
        return caps, outputs, errors
    caps: list[dict] = []
    outputs: list[str] = []
    errors: list[str] = []
    section = None
    current_block: dict | None = None

    def flush_block() -> None:
        nonlocal current_block
        if current_block is not None:
            caps.append(current_block)
            current_block = None

    for lineno, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        top = TOP_KEY_RE.match(raw)
        if top:
            flush_block()
            section = top.group(1)
            continue
        m = OUTPUTS_RE.match(raw)
        if m and section == "contract":
            outputs = [_unquote(x) for x in m.group(1).split(",") if x.strip()]
            continue
        if section != "capabilities":
            continue
        m = FLOW_ENTRY_RE.match(raw)
        if m:
            flush_block()
            entry = {k: _unquote(v) for k, v in KV_RE.findall(m.group(1))}
            if "ref" not in entry and "path" not in entry:
                errors.append(f"line {lineno}: capability entry has no ref/path: {stripped}")
            else:
                caps.append(entry)
            continue
        m = BLOCK_ENTRY_RE.match(raw)
        if m:
            flush_block()
            current_block = {m.group(2): _unquote(m.group(3))}
            continue
        if current_block is not None:
            kv = re.match(r"^\s+([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*(?:#.*)?$", raw)
            if kv:
                current_block[kv.group(1)] = _unquote(kv.group(2))
    flush_block()
    return caps, outputs, errors


def parse_dependencies(text: str) -> tuple[list[dict], list[str]]:
    """dependencies[] のflow/block mappingをstdlibだけで読み取る。"""
    document, errors = _json_composition(text)
    if errors:
        return [], errors
    if document is not None:
        return _json_mapping_entries(document, "dependencies", ("from", "to", "type"))
    entries: list[dict] = []
    errors: list[str] = []
    section = None
    current_block: dict | None = None

    def flush_block(lineno: int) -> None:
        nonlocal current_block
        if current_block is None:
            return
        missing = [key for key in ("from", "to", "type") if not current_block.get(key)]
        if missing:
            errors.append(
                f"line {lineno}: dependency entry missing {','.join(missing)}: {current_block}"
            )
        else:
            entries.append(current_block)
        current_block = None

    lines = text.splitlines()
    for lineno, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        top = TOP_KEY_RE.match(raw)
        if top:
            flush_block(lineno)
            section = top.group(1)
            continue
        if section != "dependencies":
            continue
        flow = FLOW_ENTRY_RE.match(raw)
        if flow:
            flush_block(lineno)
            entry = {k: _unquote(v) for k, v in KV_RE.findall(flow.group(1))}
            missing = [key for key in ("from", "to", "type") if not entry.get(key)]
            if missing:
                errors.append(
                    f"line {lineno}: dependency entry missing {','.join(missing)}: {stripped}"
                )
            else:
                entries.append(entry)
            continue
        block = BLOCK_ENTRY_RE.match(raw)
        if block:
            flush_block(lineno)
            current_block = {block.group(2): _unquote(block.group(3))}
            continue
        if current_block is not None:
            kv = re.match(r"^\s+([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*(?:#.*)?$", raw)
            if kv:
                current_block[kv.group(1)] = _unquote(kv.group(2))
                continue
        errors.append(f"line {lineno}: dependency entry is not a supported mapping: {stripped}")
    flush_block(len(lines) + 1)
    return entries, errors


def parse_external_dependencies(text: str) -> tuple[dict[str, dict], list[str]]:
    """Parse external_dependencies.<plugin> without a YAML dependency.

    One section feeds two independent gates, so both shapes are parsed here:
    ``version`` + ``edges`` for the cross-plugin graph validator, and
    ``required_entry_points`` for the package-contract owner validator.  Edges
    have the same flow/block mapping shape as dependencies[]; inline ``[a, b]``
    lists are materialised so the owner validator sees a real list.
    """
    document, errors = _json_composition(text)
    if errors:
        return {}, errors
    if document is not None:
        external = document.get("external_dependencies", {})
        if not isinstance(external, dict):
            return {}, ["external_dependencies must be an object"]
        for owner, spec in external.items():
            if not isinstance(spec, dict):
                errors.append(f"external_dependencies.{owner} must be an object")
                continue
            _, edge_errors = _json_mapping_entries(spec, "edges", ("from", "to", "type"))
            errors.extend(f"external_dependencies.{owner}: {error}" for error in edge_errors)
            if "required_entry_points" not in spec:
                errors.append(f"external dependency {owner} must declare required_entry_points")
            required = spec.get("required_entry_points", [])
            if not isinstance(required, list) or any(not isinstance(entry, str) for entry in required):
                errors.append(f"external_dependencies.{owner}.required_entry_points must be an array of strings")
        return external if not errors else {}, errors
    external: dict[str, dict] = {}
    errors: list[str] = []
    in_section = False
    current_plugin: str | None = None
    in_edges = False
    current_edge: dict | None = None

    def flush_edge(lineno: int) -> None:
        nonlocal current_edge
        if current_edge is None or current_plugin is None:
            return
        missing = [key for key in ("from", "to", "type") if not current_edge.get(key)]
        if missing:
            errors.append(
                f"line {lineno}: external dependency edge missing "
                f"{','.join(missing)}: {current_edge}"
            )
        else:
            external[current_plugin].setdefault("edges", []).append(current_edge)
        current_edge = None

    lines = text.splitlines()
    for lineno, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        if indent == 0:
            flush_edge(lineno)
            in_section = stripped == "external_dependencies:"
            current_plugin = None
            in_edges = False
            continue
        if not in_section:
            continue
        plugin_match = re.match(r"^\s{2}([a-z][a-z0-9-]*)\s*:\s*(?:#.*)?$", raw)
        if plugin_match:
            flush_edge(lineno)
            current_plugin = plugin_match.group(1)
            external[current_plugin] = {"edges": []}
            in_edges = False
            continue
        if current_plugin is None:
            errors.append(f"line {lineno}: external dependency entry has no plugin key")
            continue
        key_match = re.match(
            r"^\s{4}([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*(?:#.*)?$", raw
        )
        if key_match:
            flush_edge(lineno)
            key, raw_value = key_match.groups()
            in_edges = key == "edges"
            if in_edges or not raw_value:
                continue
            inline = re.fullmatch(r"\[(.*)\]", raw_value)
            if inline is None:
                external[current_plugin][key] = _unquote(raw_value)
                continue
            entries = [
                _unquote(item.strip())
                for item in inline.group(1).split(",")
                if item.strip()
            ]
            if key == "required_entry_points" and (
                not entries or len(entries) != len(set(entries))
            ):
                errors.append(
                    f"line {lineno}: external dependency {current_plugin} requires "
                    "a unique non-empty required_entry_points list"
                )
            external[current_plugin][key] = entries
            continue
        if not in_edges:
            continue  # list-valued non-edge contract metadata
        flow = FLOW_ENTRY_RE.match(raw)
        if flow and indent >= 6:
            flush_edge(lineno)
            entry = {k: _unquote(v) for k, v in KV_RE.findall(flow.group(1))}
            missing = [key for key in ("from", "to", "type") if not entry.get(key)]
            if missing:
                errors.append(
                    f"line {lineno}: external dependency edge missing "
                    f"{','.join(missing)}: {stripped}"
                )
            else:
                external[current_plugin]["edges"].append(entry)
            continue
        block = BLOCK_ENTRY_RE.match(raw)
        if block and indent >= 6:
            flush_edge(lineno)
            current_edge = {block.group(2): _unquote(block.group(3))}
            continue
        if current_edge is not None:
            kv = re.match(r"^\s{8}([A-Za-z_][\w-]*)\s*:\s*(.*?)\s*(?:#.*)?$", raw)
            if kv:
                current_edge[kv.group(1)] = _unquote(kv.group(2))
                continue
        errors.append(
            f"line {lineno}: external dependency edge is not a supported mapping: {stripped}"
        )
    flush_edge(len(lines) + 1)
    for plugin_name, spec in external.items():
        if "required_entry_points" not in spec:
            errors.append(
                f"external dependency {plugin_name} must declare required_entry_points"
            )
    return external, errors


def _top_level_scalar(text: str, key: str) -> str | None:
    """Read one unindented scalar without accepting nested lookalikes."""
    document, errors = _json_composition(text)
    if errors:
        return None
    if document is not None:
        value = document.get(key)
        return value if isinstance(value, str) else None
    pattern = re.compile(rf"^{re.escape(key)}\s*:\s*(.*?)\s*$")
    for raw in text.splitlines():
        if not raw or raw[0].isspace() or raw.startswith("#"):
            continue
        match = pattern.match(raw)
        if not match:
            continue
        value = match.group(1).split("#", 1)[0].strip()
        return _unquote(value)
    return None


def check_semver(text: str) -> list[str]:
    version = _top_level_scalar(text, "version")
    if not version:
        return ["top-level version is required"]
    if not SEMVER_RE.fullmatch(version):
        return [f"version={version!r} must be SemVer X.Y.Z"]
    return []


def _dependency_endpoint_aliases(caps: list[dict]) -> dict[str, str]:
    """Map accepted dependency spellings to one declared capability ref."""
    aliases: dict[str, str] = {}
    for cap in caps:
        ref = _canonical_cap_ref(cap)
        if not ref:
            continue
        aliases[ref] = ref
        if cap.get("kind") in {"agent", "command"}:
            aliases[f"{ref}.md"] = ref
    return aliases


def _resolve_dependency_endpoint(
    endpoint: str,
    *,
    aliases: dict[str, str],
    plugin_dir: Path,
    allow_external_capability_path: bool = False,
) -> str | None:
    declared = aliases.get(endpoint)
    if declared is not None:
        return declared
    normalized = endpoint.removesuffix(".md").removesuffix("/SKILL.md")
    parts = PurePosixPath(normalized.replace("\\", "/")).parts
    is_bare_capability_path = (
        len(parts) == 2 and parts[0] in {"skills", "agents", "commands"}
    ) or endpoint.startswith("hook:")
    if is_bare_capability_path and not allow_external_capability_path:
        return None
    relative = Path(endpoint)
    if relative.is_absolute():
        return None
    if ".." in PurePosixPath(endpoint.replace("\\", "/")).parts:
        return None
    validation_root = plugin_dir.resolve()
    candidate = plugin_dir / relative
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(validation_root)
    except (OSError, ValueError):
        return None
    return resolved.as_posix()


def _has_cycle(graph: dict[str, list[str]]) -> bool:
    white, gray, black = 0, 1, 2
    color: dict[str, int] = {node: white for node in graph}
    for node in list(graph):
        if color.get(node, white) != white:
            continue
        color[node] = gray
        stack = [(node, iter(graph.get(node, [])))]
        while stack:
            current, children = stack[-1]
            try:
                child = next(children)
            except StopIteration:
                color[current] = black
                stack.pop()
                continue
            state = color.get(child, white)
            if state == gray:
                return True
            if state == white:
                color[child] = gray
                stack.append((child, iter(graph.get(child, []))))
    return False


def check_dependency_graph(
    caps: list[dict], dependencies: list[dict], plugin_dir: Path
) -> list[str]:
    findings: list[str] = []
    aliases = _dependency_endpoint_aliases(caps)
    graph: dict[str, list[str]] = {}
    seen_edges: set[tuple[str, str, str]] = set()
    for index, dependency in enumerate(dependencies):
        source = str(dependency.get("from", "")).strip()
        target = str(dependency.get("to", "")).strip()
        dep_type = str(dependency.get("type", "")).strip()
        if dep_type not in ALLOWED_DEPENDENCY_TYPES:
            findings.append(
                f"dependencies[{index}].type invalid: {dep_type!r}; "
                f"expected one of {sorted(ALLOWED_DEPENDENCY_TYPES)}"
            )
        edge = (source, target, dep_type)
        if edge in seen_edges:
            findings.append(
                f"duplicate dependency edge: {source} -> {target} ({dep_type})"
            )
        seen_edges.add(edge)
        source_ref = _resolve_dependency_endpoint(
            source, aliases=aliases, plugin_dir=plugin_dir
        )
        target_ref = _resolve_dependency_endpoint(
            target, aliases=aliases, plugin_dir=plugin_dir
        )
        if source_ref is None:
            findings.append(
                f"dependencies[{index}].from is a dangling dependency endpoint: {source}"
            )
        if target_ref is None:
            findings.append(
                f"dependencies[{index}].to is a dangling dependency endpoint: {target}"
            )
        if source_ref is not None and target_ref is not None:
            graph.setdefault(source_ref, []).append(target_ref)
    if _has_cycle(graph):
        findings.append("dependencies contains cycle")
    return findings


def _external_plugins_root(plugin_dir: Path) -> Path | None:
    if plugin_dir.parent.name == "plugins":
        return plugin_dir.parent
    for ancestor in plugin_dir.parents:
        candidate = ancestor / "plugins"
        try:
            plugin_dir.resolve().relative_to(candidate.resolve())
        except ValueError:
            continue
        if candidate.is_dir():
            return candidate
    return None


def check_external_dependency_graph(
    caps: list[dict], external_dependencies: dict[str, dict], plugin_dir: Path
) -> list[str]:
    findings: list[str] = []
    local_aliases = _dependency_endpoint_aliases(caps)
    plugins_root = _external_plugins_root(plugin_dir)
    seen_edges: set[tuple[str, str, str, str]] = set()
    for plugin_name, spec in external_dependencies.items():
        prefix = f"external_dependencies.{plugin_name}"
        version = spec.get("version")
        if not isinstance(version, str) or not version.strip():
            findings.append(f"{prefix}.version is required")
        elif not VERSION_REQUIREMENT_RE.fullmatch(version.strip()):
            findings.append(f"{prefix}.version requirement invalid: {version!r}")
        external_dir = plugins_root / plugin_name if plugins_root is not None else None
        if external_dir is None or not external_dir.is_dir():
            findings.append(f"{prefix} plugin not found: {plugin_name}")
            external_dir = None
        edges = spec.get("edges", [])
        if not isinstance(edges, list):
            findings.append(f"{prefix}.edges must be array")
            continue
        for index, edge in enumerate(edges):
            edge_prefix = f"{prefix}.edges[{index}]"
            if not isinstance(edge, dict):
                findings.append(f"{edge_prefix} must be object")
                continue
            source = str(edge.get("from", "")).strip()
            target = str(edge.get("to", "")).strip()
            dep_type = str(edge.get("type", "")).strip()
            if dep_type not in ALLOWED_DEPENDENCY_TYPES:
                findings.append(f"{edge_prefix}.type invalid: {dep_type!r}")
            duplicate_key = (plugin_name, source, target, dep_type)
            if duplicate_key in seen_edges:
                findings.append(
                    f"duplicate external dependency edge: {plugin_name}: "
                    f"{source} -> {target} ({dep_type})"
                )
            seen_edges.add(duplicate_key)
            local_source = _resolve_dependency_endpoint(
                source, aliases=local_aliases, plugin_dir=plugin_dir
            )
            local_target = _resolve_dependency_endpoint(
                target, aliases=local_aliases, plugin_dir=plugin_dir
            )
            external_source = (
                _resolve_dependency_endpoint(
                    source,
                    aliases={},
                    plugin_dir=external_dir,
                    allow_external_capability_path=True,
                )
                if external_dir is not None
                else None
            )
            external_target = (
                _resolve_dependency_endpoint(
                    target,
                    aliases={},
                    plugin_dir=external_dir,
                    allow_external_capability_path=True,
                )
                if external_dir is not None
                else None
            )
            valid_direction = (
                local_source is not None
                and external_target is not None
                and external_source is None
                and local_target is None
            ) or (
                external_source is not None
                and local_target is not None
                and local_source is None
                and external_target is None
            )
            if not valid_direction:
                findings.append(
                    f"{edge_prefix} has dangling external dependency endpoint or "
                    "must connect exactly one local endpoint to one declared external plugin endpoint"
                )
    return findings


def _cap_ref(cap: dict) -> str | None:
    return cap.get("ref") or cap.get("path")


def check_duplicate_refs(caps: list[dict]) -> list[str]:
    seen: dict[str, int] = {}
    for cap in caps:
        ref = _cap_ref(cap)
        if ref:
            seen[ref] = seen.get(ref, 0) + 1
    return [
        f"duplicate capability ref: {ref} (declared {n} times)"
        for ref, n in seen.items()
        if n > 1
    ]


# hook command が plugin root 経由で指す script (例: "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/x.py")。
WIRED_HOOK_SCRIPT_RE = re.compile(r"PLUGIN_ROOT[^/\s\"']*/(?P<path>[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.(?:py|sh))")


# BEGIN hook-retirement parser
from datetime import timedelta

RETIREMENT_ZONE = timezone(timedelta(hours=14))
SCRIPT_PATH = re.compile(r"(?:[\w.-]+/)*[\w.-]+\.(?:py|sh)", re.ASCII)
MARKER = re.compile(r"# retired-hook: since=(\d{4}-\d{2}-\d{2}) replaced_by=(\S+)")
PYTHON_DRAIN = """import sys

if __name__ == "__main__":
    sys.stdin.buffer.read()
"""
PYTHON_FORWARD = """import os
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    target = (Path(__file__).resolve().parent / {relative}).resolve()
    argv = [sys.executable, "-I", str(target), *sys.argv[1:]]
    if sys.platform == "win32":
        raise SystemExit(subprocess.run(argv, check=False).returncode)
    os.execv(sys.executable, argv)
"""
SHELL_DRAIN = "cat >/dev/null\nexit 0\n"
SHELL_FORWARD = 'exec "$(dirname -- "$0")"/{relative} "$@"\n'


def retirement_date(now: datetime) -> date:
    """UTC+14 の日付を上限にして、どの地域の当日も受け付ける。"""
    return now.astimezone(RETIREMENT_ZONE).date()


def valid_script(path: str) -> bool:
    return SCRIPT_PATH.fullmatch(path) is not None and not {".", ".."}.intersection(path.split("/"))


def parse_tombstone(path: str, source: str, today: date) -> tuple[date, str]:
    """リポジトリ相対パスを受け取り、退役日・転送先の形式・本体を照合する。"""
    parts = path.split("/", 2)
    if len(parts) != 3 or parts[0] != "plugins" or not valid_script(parts[2]):
        raise ValueError("退役ファイルにはプラグイン内の .py または .sh のパスが必要です")
    local = parts[2]
    if source.startswith("\ufeff"):
        raise ValueError("退役ファイルの先頭の UTF-8 BOM を外してください")
    shell = local.endswith(".sh")
    shebang = "#!/bin/sh\n" if shell else "#!/usr/bin/env python3\n"
    content = source.removeprefix(shebang)
    if shell and content == source:
        raise ValueError("退役するシェルスクリプトに #!/bin/sh がありません")
    header, _, body = content.partition("\n")
    match = MARKER.fullmatch(header)
    if not match:
        raise ValueError("冒頭に '# retired-hook: since=YYYY-MM-DD replaced_by=<相対パス|none>' が必要です")
    since = date.fromisoformat(match[1])
    if since > today:
        raise ValueError("退役日が検査日より後です")
    target = match[2]
    if target == "none":
        expected = SHELL_DRAIN if shell else PYTHON_DRAIN
    else:
        suffix = ".sh" if shell else ".py"
        if not valid_script(target) or target == local or not target.endswith(suffix):
            raise ValueError("replaced_by は同じプラグインの同じ種類のスクリプトを指してください")
        relative = posixpath.relpath(target, posixpath.dirname(local))
        expected = (
            SHELL_FORWARD.format(relative=shlex.quote(relative))
            if shell else PYTHON_FORWARD.format(relative=json.dumps(relative))
        )
    if body != expected:
        raise ValueError("退役ファイルの処理が退役契約の雛形と一致しません")
    return since, target


def is_retired_hook(path: Path, plugin_dir: Path, *, today: date | None = None) -> bool:
    """正規の退役ファイルだけを現役フックの列挙から外す。"""
    try:
        if path.suffix not in {".py", ".sh"} or path.is_symlink():
            return False
        local = path.relative_to(plugin_dir).as_posix()
        source = path.read_bytes().decode("utf-8")
        parse_tombstone(f"plugins/{plugin_dir.name}/{local}", source, today or retirement_date(datetime.now(timezone.utc)))
    except (OSError, ValueError):
        return False
    return True
# END hook-retirement parser


def _active_hook_paths(plugin_dir: Path) -> set[Path]:
    return {
        path for path in plugin_dir.glob("hooks/*")
        if path.is_file() and path.suffix in {".py", ".sh"} and not is_retired_hook(path, plugin_dir)
    }


def _wired_hook_scripts(plugin_dir: Path, plugin_json: dict | None) -> set[str]:
    """hook manifest が hooks/ の外から直接呼ぶ script を plugin root からの path で返す。

    CLI と hook で 1 本の script を共用するときは hooks.json が scripts/ の実体を直接呼ぶ
    (hooks/ に symlink の別名を置くと、Grok の local install は落とし、Antigravity の変換は拒む)。
    """
    if not isinstance(plugin_json, dict) or not isinstance(plugin_json.get("hooks"), dict):
        return set()
    root = plugin_dir.resolve()
    wired: set[str] = set()
    for groups in plugin_json["hooks"].values():
        for group in groups if isinstance(groups, list) else []:
            hooks = group.get("hooks") if isinstance(group, dict) else None
            for hook in hooks if isinstance(hooks, list) else []:
                command = hook.get("command") if isinstance(hook, dict) else None
                for match in WIRED_HOOK_SCRIPT_RE.finditer(command if isinstance(command, str) else ""):
                    relative = match.group("path")
                    target = (plugin_dir / relative).resolve()
                    if (
                        not relative.startswith("hooks/")
                        and target.is_relative_to(root)
                        and target.is_file()
                        and not is_retired_hook(plugin_dir / relative, plugin_dir)
                    ):
                        wired.add(relative)
    return wired


def _actual_public_surfaces(plugin_dir: Path, plugin_json: dict | None = None) -> dict[str, set[str]]:
    return {
        "skill": {
            f"skills/{path.parent.name}"
            for path in plugin_dir.glob("skills/*/SKILL.md")
        },
        "agent": {
            f"agents/{path.stem}" for path in plugin_dir.glob("agents/*.md")
        },
        "command": {
            f"commands/{path.stem}" for path in plugin_dir.glob("commands/*.md")
        },
        "hook": {f"hooks/{path.name}" for path in _active_hook_paths(plugin_dir)}
        | _wired_hook_scripts(plugin_dir, plugin_json),
    }


def _declared_public_surfaces(caps: list[dict], actual_hooks: set[str]) -> dict[str, set[str]]:
    hook_by_stem = {Path(ref).stem: ref for ref in actual_hooks}
    declared = {kind: set() for kind in ("skill", "agent", "command", "hook")}
    for cap in caps:
        kind = str(cap.get("kind", ""))
        if kind not in declared:
            continue
        ref = _canonical_cap_ref(cap)
        if kind == "skill":
            declared[kind].add(f"skills/{Path(ref).name}")
        elif kind in {"agent", "command"}:
            declared[kind].add(f"{kind}s/{Path(ref).stem}")
        elif ref.startswith("hook:"):
            stem = Path(ref.split("/", 1)[-1]).stem
            declared[kind].add(hook_by_stem.get(stem, f"hooks/{stem}"))
        else:
            declared[kind].add(f"hooks/{Path(ref).name}")
    return declared


def check_public_surface_parity(
    caps: list[dict], plugin_dir: Path, plugin_json: dict | None = None
) -> list[str]:
    """Composition is the exact public S/A/C/H inventory, not a sample."""

    findings: list[str] = []
    actual = _actual_public_surfaces(plugin_dir, plugin_json)
    declared = _declared_public_surfaces(caps, actual["hook"])
    for kind in ("skill", "agent", "command", "hook"):
        for ref in sorted(actual[kind] - declared[kind]):
            findings.append(f"composition omits {kind} surface: {ref}")
        for ref in sorted(declared[kind] - actual[kind]):
            findings.append(f"composition declares non-public {kind} surface: {ref}")
    return findings


def check_ref_exists(caps: list[dict], plugin_dir: Path) -> list[str]:
    findings: list[str] = []
    for cap in caps:
        kind = cap.get("kind", "")
        ref = _cap_ref(cap)
        if not ref:
            continue
        if ref.startswith("hook:"):
            if not HOOK_REF_RE.match(ref):
                findings.append(
                    f"malformed hook ref: {ref} (expected hook:<Event>[-<hint>]/<name>)"
                )
            continue
        target = plugin_dir / ref
        if target.is_file():
            continue
        if kind == "skill":
            if not (target / "SKILL.md").is_file():
                findings.append(f"capability ref not found: {ref} (expected {ref}/SKILL.md)")
        elif kind in ("agent", "command"):
            if not target.with_suffix(".md").is_file() and not target.is_dir():
                findings.append(f"capability ref not found: {ref} (expected {ref}.md)")
        else:
            if not target.exists():
                findings.append(f"capability ref not found: {ref}")
    return findings


def _canonical_cap_ref(cap: dict) -> str:
    ref = str(_cap_ref(cap) or "").strip().rstrip("/")
    kind = str(cap.get("kind", "")).strip()
    if kind == "skill" and ref.endswith("/SKILL.md"):
        return ref[: -len("/SKILL.md")]
    if kind in ("agent", "command") and ref.endswith(".md"):
        return ref[:-3]
    return ref


def _frontmatter_list(text: str, key: str) -> tuple[list[str], str | None]:
    """Read an inline or block string list from the first YAML frontmatter."""
    boundaries = list(FRONTMATTER_BOUNDARY_RE.finditer(text))
    if len(boundaries) < 2 or boundaries[0].start() != 0:
        return [], None
    body = text[boundaries[0].end() : boundaries[1].start()]
    lines = body.splitlines()
    for idx, raw in enumerate(lines):
        match = re.match(rf"^{re.escape(key)}\s*:\s*(.*?)\s*$", raw)
        if not match:
            continue
        value = match.group(1).strip()
        if value:
            if not (value.startswith("[") and value.endswith("]")):
                return [], f"frontmatter {key} must be an inline list or block list"
            inner = value[1:-1].strip()
            if not inner:
                return [], None
            items = [_unquote(part) for part in inner.split(",")]
            if any(not item for item in items):
                return [], f"frontmatter {key} contains an empty item"
            return items, None
        items: list[str] = []
        for continuation in lines[idx + 1 :]:
            if not continuation.strip():
                continue
            item = re.match(r"^\s+-\s+(.+?)\s*$", continuation)
            if item:
                items.append(_unquote(item.group(1)))
                continue
            if re.match(r"^[A-Za-z_][\w-]*\s*:", continuation):
                break
            return [], f"frontmatter {key} block contains an unsupported line: {continuation.strip()}"
        return items, None
    return [], None


def _calls_set(dependencies: list[dict]) -> set[tuple[str, str]]:
    return {
        (str(dep.get("from", "")).strip(), str(dep.get("to", "")).strip())
        for dep in dependencies
        if str(dep.get("type", "")).strip() == "calls"
    }


def check_skill_script_dependencies(
    caps: list[dict], dependencies: list[dict], plugin_dir: Path
) -> list[str]:
    """Require every script_ref targeting a declared script capability to have a calls edge."""
    findings: list[str] = []
    calls = _calls_set(dependencies)
    plugin_root = plugin_dir.resolve()
    script_caps = {
        _canonical_cap_ref(cap) for cap in caps if cap.get("kind") == "script"
    }
    for cap in caps:
        if cap.get("kind") != "skill":
            continue
        source = _canonical_cap_ref(cap)
        skill_path = plugin_dir / source / "SKILL.md"
        if not skill_path.is_file():
            continue  # check_ref_exists owns the missing capability finding
        try:
            refs, parse_error = _frontmatter_list(
                skill_path.read_text(encoding="utf-8"), "script_refs"
            )
        except OSError as exc:
            findings.append(f"cannot read skill frontmatter for dependency parity: {source}: {exc}")
            continue
        if parse_error:
            findings.append(f"{source}/SKILL.md: {parse_error}")
            continue
        for declared in refs:
            target_path = (skill_path.parent / declared).resolve()
            try:
                target = target_path.relative_to(plugin_root).as_posix()
            except ValueError:
                continue  # cross-plugin refs are governed by external_dependencies
            if target not in script_caps:
                continue  # skill-private helper, not a bundle-level capability edge
            if (source, target) not in calls:
                findings.append(
                    f"missing calls dependency for skill script_ref: {source} -> {target}"
                )
    return findings


def check_command_dispatch_dependencies(
    caps: list[dict], dependencies: list[dict], plugin_dir: Path
) -> list[str]:
    """Require calls edges for same-bundle targets explicitly dispatched by commands."""
    findings: list[str] = []
    calls = _calls_set(dependencies)
    skills = {
        Path(_canonical_cap_ref(cap)).name: _canonical_cap_ref(cap)
        for cap in caps
        if cap.get("kind") == "skill"
    }
    scripts = {
        _canonical_cap_ref(cap)
        for cap in caps
        if cap.get("kind") == "script"
    }
    for cap in caps:
        if cap.get("kind") != "command":
            continue
        canonical = _canonical_cap_ref(cap)
        command_path = plugin_dir / f"{canonical}.md"
        if not command_path.is_file():
            continue  # check_ref_exists owns the missing capability finding
        try:
            body = command_path.read_text(encoding="utf-8")
        except OSError as exc:
            findings.append(f"cannot read command body for dependency parity: {canonical}: {exc}")
            continue
        source = f"{canonical}.md"
        targets: set[str] = set()
        for name in SKILL_DISPATCH_RE.findall(body):
            if name in skills:
                targets.add(skills[name])
        for target in BACKTICK_SCRIPT_RE.findall(body):
            if target in scripts:
                targets.add(target)
        for target in sorted(targets):
            if (source, target) not in calls:
                findings.append(
                    f"missing calls dependency for command dispatch: {source} -> {target}"
                )
    return findings


def _load_package_contract(plugin_dir: Path) -> tuple[dict, str | None]:
    path = plugin_dir / "references" / "package-contract.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, f"package contract cannot be read: {path}: {exc}"
    if not isinstance(payload, dict):
        return {}, f"package contract must be an object: {path}"
    return payload, None


def _repo_and_slug(plugin_dir: Path) -> tuple[Path, str] | None:
    if plugin_dir.parent.name != "plugins":
        return None
    return plugin_dir.parent.parent, plugin_dir.name


def _cross_endpoint(endpoint: str, plugin_dir: Path) -> tuple[str, str, str] | None:
    """Return (owner, kind plural, entrypoint) for a structured plugin endpoint."""

    normalized = endpoint.strip().strip("\"'")
    match = re.match(
        r"^\.\./(?P<owner>[a-z][a-z0-9-]*)/(?P<kind>skills|agents|commands|hooks)/(?P<entry>[^/]+)",
        normalized,
    )
    if match is None:
        match = re.match(
            r"^plugins/(?P<owner>[a-z][a-z0-9-]*)/(?P<kind>skills|agents|commands|hooks)/(?P<entry>[^/]+)",
            normalized,
        )
    if match is None:
        return None
    kind = match.group("kind")
    entry = match.group("entry")
    if kind == "skills":
        entry = entry.removesuffix("/SKILL.md")
    elif kind in {"agents", "commands"}:
        entry = Path(entry).stem
    return match.group("owner"), kind, entry


def check_cross_plugin_dependencies(
    dependencies: list[dict], plugin_dir: Path
) -> list[str]:
    """Cross-plugin routes must resolve to a public entry point and package edge."""

    context = _repo_and_slug(plugin_dir)
    if context is None:
        return []
    repo, slug = context
    caller_contract, error = _load_package_contract(plugin_dir)
    findings = [error] if error else []
    package_edges = caller_contract.get("depends_on", [])
    if not isinstance(package_edges, list):
        package_edges = []
    for dep in dependencies:
        dep_type = str(dep.get("type", ""))
        for side in ("from", "to"):
            endpoint = str(dep.get(side, ""))
            cross = _cross_endpoint(endpoint, plugin_dir)
            if cross is None:
                if endpoint.startswith("../") or endpoint.startswith("plugins/"):
                    findings.append(
                        f"cross-plugin endpoint must name a public skills/agents/commands/hooks entry point: {endpoint}"
                    )
                continue
            owner, kind, entry = cross
            owner_dir = repo / "plugins" / owner
            owner_contract, owner_error = _load_package_contract(owner_dir)
            if owner_error:
                findings.append(owner_error)
                continue
            declared = owner_contract.get("entry_points", {}).get(kind, [])
            expected = entry
            if kind == "hooks":
                # Hook package identities retain their language suffix.
                expected = Path(endpoint).name
            if not isinstance(declared, list) or expected not in declared:
                findings.append(
                    f"cross-plugin required entry point is not declared by {owner}: {kind}.{expected}"
                )
            # called-by is descriptive incoming provenance.  All executable
            # outgoing relations require the package installation edge.
            outgoing = side == "to" and dep_type != "called-by"
            if outgoing and owner != slug and owner not in package_edges:
                findings.append(
                    f"cross-plugin dependency edge missing from package contract: {owner}"
                )
    return findings


def check_external_dependencies(
    external: dict[str, dict], plugin_dir: Path
) -> list[str]:
    context = _repo_and_slug(plugin_dir)
    if context is None:
        return []
    repo, _ = context
    caller_contract, error = _load_package_contract(plugin_dir)
    findings = [error] if error else []
    package_edges = caller_contract.get("depends_on", [])
    if not isinstance(package_edges, list):
        package_edges = []
    for owner, spec in sorted(external.items()):
        if owner not in package_edges:
            findings.append(
                f"external dependency edge missing from package contract: {owner}"
            )
        owner_dir = repo / "plugins" / owner
        owner_contract, owner_error = _load_package_contract(owner_dir)
        if owner_error:
            findings.append(owner_error)
            continue
        entry_points = owner_contract.get("entry_points", {})
        declared = {
            entry
            for values in entry_points.values()
            if isinstance(values, list)
            for entry in values
        }
        actual = {
            path.parent.name for path in owner_dir.glob("skills/*/SKILL.md")
        } | {
            path.stem for path in owner_dir.glob("agents/*.md")
        } | {
            path.stem for path in owner_dir.glob("commands/*.md")
        } | {
            path.name for path in _active_hook_paths(owner_dir)
        }
        for required in spec.get("required_entry_points", []):
            if required not in declared or required not in actual:
                findings.append(
                    f"external required entry point is unresolved: {owner}.{required}"
                )
    return findings


def _wired_hook_counts(plugin_json: dict) -> dict[str, int]:
    counts: dict[str, int] = {}
    for event, groups in (plugin_json.get("hooks") or {}).items():
        n = 0
        for group in groups or []:
            n += len(group.get("hooks") or [])
        counts[event] = n
    return counts


def _resolve_hook_manifest(plugin_json: dict, plugin_dir: Path) -> dict:
    """Normalize inline hooks and Claude's supported external hooks manifest form."""
    raw = plugin_json.get("hooks")
    if raw is None and (plugin_dir / "hooks" / "hooks.json").is_file():
        raw = "./hooks/hooks.json"
    if not isinstance(raw, str):
        return plugin_json
    rel = Path(raw)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"external hooks path must stay inside plugin: {raw}")
    plugin_root = plugin_dir.resolve()
    path = (plugin_dir / rel).resolve()
    if not path.is_relative_to(plugin_root):
        raise ValueError(f"external hooks path escapes plugin: {raw}")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"external hooks manifest read/parse error: {path}: {exc}") from exc
    if not isinstance(manifest, dict):
        raise ValueError(f"external hooks manifest must be an object: {path}")
    hooks = manifest.get("hooks", manifest)
    if not isinstance(hooks, dict):
        raise ValueError(f"external hooks manifest hooks must be an object: {path}")
    normalized = dict(plugin_json)
    normalized["hooks"] = hooks
    return normalized


def check_hook_wiring(caps: list[dict], plugin_json: dict | None) -> list[str]:
    declared: dict[str, int] = {}
    for cap in caps:
        ref = _cap_ref(cap) or ""
        m = HOOK_REF_RE.match(ref)
        if m:
            declared[m.group(1)] = declared.get(m.group(1), 0) + 1
    if plugin_json is None:
        if declared:
            return [
                "hooks declared in composition but .claude-plugin/plugin.json not found: "
                + ", ".join(sorted(declared))
            ]
        return []
    wired = _wired_hook_counts(plugin_json)
    findings: list[str] = []
    for event in sorted(set(declared) | set(wired)):
        d, w = declared.get(event, 0), wired.get(event, 0)
        if d != w:
            findings.append(
                f"hook wiring mismatch for event {event}: "
                f"composition declares {d}, plugin.json wires {w}"
            )
    return findings


def _is_path_like(entry: str) -> bool:
    return "/" in entry or "." in entry


def check_outputs(outputs: list[str], plugin_dir: Path) -> list[str]:
    warnings: list[str] = []
    for entry in outputs:
        if not _is_path_like(entry):
            continue  # 概念名 (CapabilityManifest 等) は対象外
        if any(c in entry for c in GLOB_CHARS):
            if not any(plugin_dir.glob(entry)):
                warnings.append(f"output path has no match yet: {entry} (WARN のみ・生成前は正当)")
        elif not (plugin_dir / entry).exists():
            warnings.append(f"output path not found: {entry} (WARN のみ・生成前は正当)")
    return warnings


STRUCTURAL_CHECK_NAMES = (
    "semver",
    "duplicate-refs",
    "ref-exists",
    "public-surface-parity",
    "hook-wiring",
    "dependency-graph",
    "external-dependency-graph",
    "skill-script-dependencies",
    "command-dispatch-dependencies",
    "cross-plugin-dependencies",
    "external-dependencies",
)


def _unmeasured_finding(path: Path) -> str:
    """parse/IO 不能で構造検査が 1 件も走らなかったことを finding として明示する。

    parse が壊れている間は caps/dependencies が揃わないため構造検査は走らせられない。
    黙って打ち切ると「違反 0 件」と「検査 0 件」が出力上は同じ姿になり、実際に
    semver 違反と ref 重複を同時に仕込んだ入力が parse error だけを出して
    違反 2 件を落とした (実測)。分母を添えて未実施であることを残す。
    """
    return (
        f"{path}: parse/IO error のため構造検査 {len(STRUCTURAL_CHECK_NAMES)} 件は"
        f"未実施 (violation 0 件ではない): {', '.join(STRUCTURAL_CHECK_NAMES)}"
    )


def lint_composition(path: Path) -> tuple[list[str], list[str], int | None]:
    """Returns (findings, warnings, error_exit). error_exit は parse/IO 不能時のみ非 None。"""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        return [f"{path}: read error: {e}", _unmeasured_finding(path)], [], 2
    plugin_dir = path.parent
    caps, outputs, parse_errors = parse_composition(text)
    dependencies, dependency_parse_errors = parse_dependencies(text)
    external_dependencies, external_parse_errors = parse_external_dependencies(text)
    parse_errors.extend(dependency_parse_errors)
    parse_errors.extend(external_parse_errors)
    if parse_errors:
        return (
            [f"{path}: {e}" for e in parse_errors] + [_unmeasured_finding(path)],
            [],
            2,
        )
    if not caps:
        return (
            [
                f"{path}: no capabilities entries parsed (capabilities: section missing or empty)",
                _unmeasured_finding(path),
            ],
            [],
            2,
        )

    plugin_json: dict | None = None
    pj_path = plugin_dir / ".claude-plugin" / "plugin.json"
    if pj_path.is_file():
        try:
            plugin_json = json.loads(pj_path.read_text(encoding="utf-8"))
            plugin_json = _resolve_hook_manifest(plugin_json, plugin_dir)
        except (OSError, json.JSONDecodeError, ValueError) as e:
            return [f"{pj_path}: read/parse error: {e}", _unmeasured_finding(path)], [], 2

    # 名前付きテーブルで回す。_unmeasured_finding が「未実施 N 件」の分母として同じ
    # roster を参照するので、検査を足すときは STRUCTURAL_CHECK_NAMES も同時に動く。
    checks = {
        "semver": lambda: check_semver(text),
        "duplicate-refs": lambda: check_duplicate_refs(caps),
        "ref-exists": lambda: check_ref_exists(caps, plugin_dir),
        "public-surface-parity": lambda: check_public_surface_parity(caps, plugin_dir, plugin_json),
        "hook-wiring": lambda: check_hook_wiring(caps, plugin_json),
        "dependency-graph": lambda: check_dependency_graph(
            caps, dependencies, plugin_dir
        ),
        "external-dependency-graph": lambda: check_external_dependency_graph(
            caps, external_dependencies, plugin_dir
        ),
        "skill-script-dependencies": lambda: check_skill_script_dependencies(
            caps, dependencies, plugin_dir
        ),
        "command-dispatch-dependencies": lambda: check_command_dispatch_dependencies(
            caps, dependencies, plugin_dir
        ),
        "cross-plugin-dependencies": lambda: check_cross_plugin_dependencies(
            dependencies, plugin_dir
        ),
        "external-dependencies": lambda: check_external_dependencies(
            external_dependencies, plugin_dir
        ),
    }
    if set(checks) != set(STRUCTURAL_CHECK_NAMES):
        # roster が実装から外れたら「未実施 N 件」の分母が嘘になるので先に落とす。
        return (
            [
                f"{path}: internal: structural check roster drift: "
                f"{sorted(set(checks) ^ set(STRUCTURAL_CHECK_NAMES))}"
            ],
            [],
            2,
        )
    findings: list[str] = []
    for name in STRUCTURAL_CHECK_NAMES:
        findings += checks[name]()
    warnings = check_outputs(outputs, plugin_dir)
    return (
        [f"{path}: {f}" for f in findings],
        [f"{path}: WARN: {w}" for w in warnings],
        None,
    )


# ── self-test fixtures ──────────────────────────────────────────────

_FIXTURE_PASS = """\
name: fixture-plugin
description: fixture plugin composition for the built-in self-test.
kind: plugin-composition
version: 1.0.0
owner: team-test

contract:
  interface:
    inputs: [user-request]
    outputs: [EVALS.json, proposals/*.md, CapabilityManifest]

capabilities:
  - { kind: skill, ref: skills/run-alpha, tier: core }
  - { kind: agent, ref: agents/beta-agent, tier: core }
  - { kind: hook, ref: "hook:Stop/gamma-trigger", tier: core }
"""

_FIXTURE_PLUGIN_JSON = {
    "name": "fixture-plugin",
    "hooks": {
        "Stop": [
            {"matcher": ".*", "hooks": [{"type": "command", "command": "python3 x.py"}]}
        ]
    },
}


def _build_fixture(root: Path, composition: str, plugin_json: dict | None) -> Path:
    (root / "skills" / "run-alpha").mkdir(parents=True)
    (root / "skills" / "run-alpha" / "SKILL.md").write_text("# alpha\n", encoding="utf-8")
    if "agents/beta-agent" in composition:
        (root / "agents").mkdir()
        (root / "agents" / "beta-agent.md").write_text("# beta\n", encoding="utf-8")
    if "gamma-trigger" in composition:
        (root / "hooks").mkdir()
        (root / "hooks" / "gamma-trigger.py").write_text("# hook\n", encoding="utf-8")
    (root / "EVALS.json").write_text("{}\n", encoding="utf-8")
    if plugin_json is not None:
        (root / ".claude-plugin").mkdir()
        (root / ".claude-plugin" / "plugin.json").write_text(
            json.dumps(plugin_json), encoding="utf-8"
        )
    comp = root / "plugin-composition.yaml"
    comp.write_text(composition, encoding="utf-8")
    return comp


def self_test() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)

        # 1. 合格 fixture: FAIL 0 / WARN 1 (proposals/*.md 未生成)
        comp = _build_fixture(base / "ok", _FIXTURE_PASS, _FIXTURE_PLUGIN_JSON)
        findings, warnings, err = lint_composition(comp)
        if err is not None or findings:
            failures.append(f"case1 pass fixture: unexpected findings={findings} err={err}")
        if not any("proposals/*.md" in w for w in warnings):
            failures.append(f"case1 pass fixture: expected proposals WARN, got {warnings}")

        # 2. ref 重複 → FAIL
        dup = _FIXTURE_PASS + "  - { kind: skill, ref: skills/run-alpha, tier: core }\n"
        comp = _build_fixture(base / "dup", dup, _FIXTURE_PLUGIN_JSON)
        findings, _, err = lint_composition(comp)
        if err is not None or not any("duplicate capability ref" in f for f in findings):
            failures.append(f"case2 duplicate: expected FAIL, got findings={findings} err={err}")

        # 3. ref 実体不在 → FAIL
        ghost = _FIXTURE_PASS + "  - { kind: skill, ref: skills/run-ghost, tier: core }\n"
        comp = _build_fixture(base / "ghost", ghost, _FIXTURE_PLUGIN_JSON)
        findings, _, err = lint_composition(comp)
        if err is not None or not any("run-ghost" in f for f in findings):
            failures.append(f"case3 missing ref: expected FAIL, got findings={findings} err={err}")

        # 4. hook 配線数不一致 → FAIL
        comp = _build_fixture(
            base / "hookless", _FIXTURE_PASS, {"name": "fixture-plugin", "hooks": {}}
        )
        findings, _, err = lint_composition(comp)
        if err is not None or not any("hook wiring mismatch" in f for f in findings):
            failures.append(f"case4 hook mismatch: expected FAIL, got findings={findings} err={err}")

        # 5. block 形 entry (path キー) も読める
        block = (
            "name: fixture-plugin\n"
            "description: fixture plugin composition for block syntax self-test.\n"
            "kind: plugin-composition\nversion: 1.0.0\nowner: team-test\n"
            "capabilities:\n"
            "  - kind: skill\n    path: skills/run-alpha/SKILL.md\n"
        )
        comp = _build_fixture(base / "block", block, None)
        findings, _, err = lint_composition(comp)
        if err is not None or findings:
            failures.append(f"case5 block style: unexpected findings={findings} err={err}")

    if failures:
        for f in failures:
            sys.stderr.write(f"self-test FAIL: {f}\n")
        return 1
    sys.stdout.write("self-test ok: 5 case(s) passed\n")
    return 0


def main(argv: list[str]) -> int:
    if "--self-test" in argv:
        return self_test()
    targets = [Path(a) for a in argv if not a.startswith("--")]
    if not targets:
        sys.stderr.write(
            "usage: lint-plugin-composition.py <plugin-composition.yaml> [...] | --self-test\n"
        )
        return 2
    all_findings: list[str] = []
    all_warnings: list[str] = []
    for path in targets:
        findings, warnings, _err = lint_composition(path)
        all_findings.extend(findings)
        all_warnings.extend(warnings)
    for w in all_warnings:
        sys.stderr.write(w + "\n")
    if all_findings:
        # 入力の parse/IO 不能も violation として 1 を返す。usage error と同じ 2 に
        # 丸めると「引数を間違えただけ」と読み分けられ、同じ run に混ざっていた
        # 他ファイルの本物の violation まで「検査 FAIL ではない」側へ落ちる (実測)。
        for f in all_findings:
            sys.stderr.write(f + "\n")
        return 1
    sys.stdout.write(
        f"OK: {len(targets)} composition file(s) passed"
        f" ({len(all_warnings)} warning(s))\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
