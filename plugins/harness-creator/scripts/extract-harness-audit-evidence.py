#!/usr/bin/env python3
# /// script
# name: extract-harness-audit-evidence
# purpose: 製品の配置から監査対象を列挙し、較正 lint と無人実行の問題報告を監査の証拠にまとめる。
# inputs:
#   - argv: inventory | report-issue | compare | check-generated の各引数
# outputs:
#   - stdout: 監査証拠（--out 指定時は保存先と件数の要約）、問題報告の保存先、または測定の前後差の JSON
#   - exit: 0=成功、1=生成物の検査に未達あり、2=入力・証拠が不正
# contexts: [A, B, C, E]
# network: false
# write-scope: repo
# dependencies: [lint-harness-calibration.py, ../skills/run-build-skill/scripts/render-frontmatter.py]
# requires-python: ">=3.10"
# ///
"""四製品で共通の監査証拠を集め、前後の測定値を比べる。"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import math
import os
import re
import shlex
import stat
import subprocess
import sys
import uuid
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent
CANON = Path("references/harness-calibration-canon.md")
NATIVE_SURFACES = "references/native-surface-contract.md#native-surface-対照表"
PACKAGING = "references/antigravity-packaging.md#準備するファイル"
GROK_PACKAGING = "references/antigravity-packaging.md"
PRODUCTS = {"Claude Code": "claude", "Codex": "codex", "Antigravity": "antigravity", "Grok": "grok"}
ENTRY_ROW = "入口の指示ファイル（対象ルート）"
ENTRY_NAMES = frozenset({"AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "GROK.md", "GEMINI.md"})
PROBLEM_DIR = Path(".harness-creator/issues")
AFTER_RUN_QUESTION = "この実行で作業を妨げたハーネスの部品はどれですか。見えた事実と影響を挙げてください。"
PROMPT_KINDS = frozenset({"instruction", "skill", "command", "prompt", "reference", "template", "workflow"})
SCOPE_KINDS = {
    "prompt": PROMPT_KINDS | {"agent", "tool"},
    "harness": frozenset({"agent", "tool", "execution", "hook", "mcp", "plugin", "settings", "report-log"}),
}
SDK_IMPORT_RE = re.compile(
    r"""(?im)^\s*(?:from|import)\s+(?:anthropic|openai|xai_sdk|litellm|langchain|pydantic_ai|google[.]genai)\b"""
    r"""|(?:\bfrom\s+|\brequire\(\s*)["'](?:@anthropic-ai/sdk|openai|@google/(?:genai|generative-ai)|@ai-sdk/[^"']+)["']"""
    r"""|^\s*import\s+["'](?:github\.com/(?:anthropics|openai)/[^"']+)["']"""
)
MODEL_CALL_RE = re.compile(
    r"\b(?:(?:messages|responses|chat\.completions)\s*\.\s*(?:create|stream)|"
    r"(?:generate_content|generateContent|streamText|generateText))\s*\("
)
LOOP_RE = re.compile(r"(?im)^\s*(?:while|for)\b[^\n]*[:{]")
AGENT_LOOP_RE = re.compile(
    r"\b(?:tool_calls|tool_results?|function_calls?|messages\.append|"
    r"(?:run|call|dispatch|execute)_(?:tool|agent)|invoke_agent|finish_reason)\b", re.I
)
PROMPT_NAME_RE = re.compile(r"(?:^|[-_.])(?:system|instructions?|developer|prompt|personas?|agent)(?:$|[-_.])", re.I)
PROSE_RE = re.compile(r"[A-Za-z㐀-鿿ぁ-ゖァ-ヺ].{8,}[.!?。！？]", re.M)
PROMPT_FIELD_RE = re.compile(
    r"(?i)(?:(?:system|developer|user)[_]?)?(?:prompts?|instructions?)|system"
)
PROMPT_CUE_RE = re.compile(
    r"(?im)(?:^|[.!?。]\s+)(?:you are|you will|act as|use the|return the|read the|follow the)\b"
    r"|あなたは|次の指示|回答してください"
)
REPORT_DIR_NAMES = frozenset({"issues", "incident-reports", "problem-reports", "run-issues", "error-reports", "failures"})
REPORT_NAME_RE = re.compile(
    r"(?:^|[-_])(?:issues?|problems?|incidents?|failures?|errors?)(?:$|[-_])|"
    r"(?:report|record|log)[-_]?(?:issue|problem|incident|failure|error)", re.I
)
REPORT_TOOL_RE = re.compile(
    r"\b(?:report|record|log|submit)[_-](?:issue|problem|incident|failure|error)s?\b", re.I
)
MCP_KEY_RE = re.compile(r"\b(?:mcpServers|mcp_servers)\b", re.I)
SETTING_KEY_RE = re.compile(r"\b(?:model_reasoning_effort|model_id|reasoning_effort|permission_mode|sandbox_mode)\b", re.I)
HOOK_KEYS_RE = re.compile(r"\b(?:hooks?|handler|matcher|command)\b", re.I)
JSON_COMMAND_RE = re.compile(r'"command"\s*:\s*("(?:\\.|[^"\\])*")')
HOOK_COMMAND_RE = re.compile(r"(?m)^[ \t]*(?:- +)?command[ \t]*[:=][ \t]*(.*)$")
SCRIPT_RUNNER_RE = re.compile(r"python(?:3(?:[.]\d+)?)?|node|bash|sh|zsh|dash|ruby|perl")
PYTHON_NO_VALUE_FLAGS = frozenset({"-B", "-E", "-I", "-O", "-OO", "-s", "-S", "-u"})
REPORT_EVENTS = frozenset({"error", "failure", "failed", "blocked", "issue", "incident", "problem"})


def load_script(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    # 読み取り専用の棚卸しでも、import がキット内にバイトコードを残さないようにする。
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


lint = load_script(KIT_ROOT / "scripts/lint-harness-calibration.py", "harness_calibration_lint")


def named_surface(path: Path) -> tuple[str, str | None]:
    """製品が実際に読む既知の配置を優先する。その他は内容から判別する。"""
    parts = set(path.parts)
    name = path.name
    suffix = path.suffix.lower()
    if ".codex" in parts or ".codex-plugin" in parts:
        product = "codex"
    elif ".grok" in parts or ".grok-plugin" in parts:
        product = "grok"
    elif parts & {".antigravity-plugin", ".antigravity", ".agents", ".gemini"}:
        product = "antigravity"
    elif parts & {".claude", ".claude-plugin"} or name in {"CLAUDE.md", "CLAUDE.local.md"}:
        product = "claude"
    elif name in {"GEMINI.md", "GROK.md"}:
        product = {"GEMINI.md": "antigravity", "GROK.md": "grok"}[name]
    else:
        product = "shared"

    if name in ENTRY_NAMES:
        return product, "instruction"
    if name == "SKILL.md":
        return product, "skill"
    if parts & {"agents", "personas", "roles"} and suffix in lint.TEXT_SUFFIXES | lint.CONFIG_SUFFIXES:
        return product, "agent"
    for directory, kind in (
        ("commands", "command"), ("prompts", "prompt"), ("rules", "instruction"),
        ("workflows", "workflow"), ("references", "reference"), ("templates", "template"),
    ):
        if directory in parts and suffix in lint.TEXT_SUFFIXES | lint.CONFIG_SUFFIXES:
            return product, kind
    if name == "plugin.json" or name in {"plugin-composition.yaml", "marketplace.json"}:
        return product, "plugin"
    if name in {".mcp.json", "mcp.json", "mcp_config.json", "mcp.toml"}:
        return product, "mcp"
    if name in {"settings.json", "settings.local.json", "config.toml", "settings.toml"}:
        return product, "settings"
    if ("hooks" in parts and suffix in lint.CONFIG_SUFFIXES) or name in {"hooks.json", "hooks.toml"}:
        return product, "hook"
    return product, None


def redact(value: str) -> str:
    return lint.redact(value)


def load_text(path: Path) -> str | None:
    if path.name.lower() not in lint.PATH_ONLY_NAMES and path.stat().st_size <= lint.TEXT_MAX_BYTES:
        return path.read_text(encoding="utf-8", errors="replace")
    return None


def json_objects(data):
    if isinstance(data, dict):
        yield data
        for child in data.values():
            yield from json_objects(child)
    elif isinstance(data, list):
        for child in data:
            yield from json_objects(child)


def documented_entries() -> dict[str, set[str]]:
    """入口の対応を配布キットの正本の製品表から採る。"""
    columns = []
    entries: dict[str, set[str]] = {}
    try:
        lines = (KIT_ROOT / CANON).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return entries
    for line in lines:
        if not line.startswith("|"):
            continue
        heading, *cells = (cell.strip() for cell in line.strip("|").split("|"))
        if heading == "項目" and set(cells) == PRODUCTS.keys():
            columns = [PRODUCTS[cell] for cell in cells]
        elif heading == ENTRY_ROW and len(cells) == len(PRODUCTS) and columns:
            for product, cell in zip(columns, cells):
                for path in re.findall(r"`([^`]+)`", cell):
                    entries.setdefault(path, set()).add(product)
            break
    return entries


def local_manifest(path: Path, excluded: tuple[Path, ...]) -> bool:
    return path.is_file() and path.resolve() == path and not any(path.is_relative_to(p) for p in excluded)


def manifest_object(path: Path, excluded: tuple[Path, ...]) -> dict:
    if not local_manifest(path, excluded):
        return {}
    try:
        data = json.loads(load_text(path) or "{}")
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def documented_config_readers(root: Path, relative: Path, kind: str,
                              excluded: tuple[Path, ...]) -> tuple[str, set[str]]:
    """既存の読込契約に合う配置を示す。導入、信頼、起動は実行記録で確認する。"""
    label = relative.as_posix()
    if label in {".codex/hooks.json", ".codex/config.toml", ".claude/settings.json"}:
        return NATIVE_SURFACES, {"claude" if label.startswith(".claude/") else "codex"}

    if relative.parent.name == ".antigravity-plugin":
        manifest = root / relative.parent / "plugin.json"
        if relative.name in {"hooks.json", "mcp_config.json"} and local_manifest(manifest, excluded):
            return PACKAGING, {"antigravity"}

    if relative.name == ".mcp.json":
        plugin = root / relative.parent
        present = local_manifest(plugin / ".claude-plugin/plugin.json", excluded)
        return GROK_PACKAGING, {"claude", "grok"} if present else set()

    if kind == "hook" and relative.name == "hooks.json" and relative.parent.name in {"hooks", "codex"}:
        plugin = root / relative.parent.parent
        hook_path = (root / relative).relative_to(plugin)
        docs, products = NATIVE_SURFACES, set()
        if hook_path == Path("hooks/hooks.json") and local_manifest(plugin / ".claude-plugin/plugin.json", excluded):
            products.update(("claude", "grok"))
            docs = f"{NATIVE_SURFACES}、{GROK_PACKAGING}"
        extensions = manifest_object(plugin / "plugin.json", excluded).get("extensions")
        codex = extensions.get("com.openai") if isinstance(extensions, dict) else None
        if not isinstance(codex, dict):
            codex = manifest_object(plugin / ".codex-plugin/plugin.json", excluded)
        registered = codex.get("hooks")
        if isinstance(registered, str) and Path(registered) == hook_path:
            products.add("codex")
        return docs, products

    return (NATIVE_SURFACES if kind == "hook" else PACKAGING), set()


def hook_commands(source: str, suffix: str):
    """command の行と値を取り出す。シェルや対象コードとしては解釈しない。"""
    if suffix == ".json":
        try:
            data = json.loads(source)
        except (ValueError, RecursionError):
            return
        handlers = data.get("hooks", data) if isinstance(data, dict) else data
        commands = {row["command"] for row in json_objects(handlers)
                    if row.get("type", "command") == "command" and isinstance(row.get("command"), str)}
        for match in JSON_COMMAND_RE.finditer(source):
            command = json.loads(match[1])
            if command in commands:
                yield source.count("\n", 0, match.start()) + 1, command
        return

    for match in HOOK_COMMAND_RE.finditer(source):
        raw = match[1].strip()
        if raw.startswith('"'):
            try:
                command, _ = json.JSONDecoder().raw_decode(raw)
            except ValueError:
                command = ""
        elif raw.startswith("'"):
            command = raw.split("'", 2)[1] if raw.count("'") == 2 else ""
        else:
            command = raw if suffix in {".yaml", ".yml"} else ""
        yield source.count("\n", 0, match.start()) + 1, command


def local_hook_script(root: Path, command: str, excluded: tuple[Path, ...]) -> tuple[Path | None, str]:
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        lexer.commenters = ""
        args = list(lexer)
    except ValueError:
        return None, "unconfirmed"
    if not args or any(arg and set(arg) <= set("();<>|&") for arg in args):
        return None, "unconfirmed"
    program, *arguments = args
    runner = Path(program).name
    if SCRIPT_RUNNER_RE.fullmatch(runner):
        # 引数を取らないインタプリタフラグを読み飛ばす。-c、-m 等の起動は未確認扱いにする。
        flags = PYTHON_NO_VALUE_FLAGS if runner.startswith("python") else ()
        script = next((arg for arg in arguments if arg not in flags), "")
    else:
        script = program if "/" in program else ""
    relative = Path(script)
    if (not relative.parts or script.startswith("-") or re.search(r"[\x00\r\n$~`*?\[\]{}%:\\]", script)
            or relative.is_absolute() or ".." in relative.parts
            or any(lint.SECRET_NAME.search(part) or part in lint.EXCLUDE_DIR_PARTS for part in relative.parts)
            or any((root / relative).is_relative_to(path) for path in excluded)):
        return None, "unconfirmed"
    try:
        current = root
        mode = 0
        for part in relative.parts:
            current /= part
            mode = current.lstat().st_mode
            if stat.S_ISLNK(mode):
                return None, "unconfirmed"
    except (FileNotFoundError, NotADirectoryError):
        return relative, "missing"
    except OSError:
        return None, "unconfirmed"
    return relative, "present" if stat.S_ISREG(mode) else "missing"


def code_prompt_rows(source: str, suffix: str) -> list[tuple[int, str]]:
    """API 呼び出しを持たないソースでも、指示の変数や文面から候補を拾う。"""
    strings = []
    if suffix == ".py":
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return []
        named = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                if any(isinstance(target, ast.Name) and PROMPT_FIELD_RE.fullmatch(target.id) for target in node.targets):
                    named.add(node.value)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and PROMPT_FIELD_RE.fullmatch(node.target.id):
                named.add(node.value)
            elif isinstance(node, ast.keyword) and PROMPT_FIELD_RE.fullmatch(node.arg or ""):
                named.add(node.value)
        strings = [(node.lineno, node.value, node in named) for node in ast.walk(tree)
                   if isinstance(node, ast.Constant) and isinstance(node.value, str)]
        # f-string の名前付き変数は静的な文面を読む。式は対象コードとして実行しない。
        strings.extend((node.lineno, "".join(part.value for part in node.values if isinstance(part, ast.Constant)), True)
                       for node in named if isinstance(node, ast.JoinedStr))
    else:
        assignment = re.compile(r"(?i)\b((?:system|developer|user)?_?(?:prompts?|instructions?)|system)\s*[:=]\s*$")
        token_re = lint.SHELL_TOKEN_RE if suffix == ".sh" else lint.CODE_TOKEN_RE
        for match in token_re.finditer(source):
            if match["string"]:
                start = source.rfind("\n", 0, match.start()) + 1
                strings.append((source.count("\n", 0, start) + 1, match[0][1:-1], bool(assignment.search(source[start:match.start()]))))
    return [(line, text) for line, literal, named in strings
            if len(literal) >= (30 if named else 80) and PROSE_RE.search(literal)
            and (named or PROMPT_CUE_RE.search(literal))
            for line, text in lint.numbered_lines(literal, line)]


def content_surface(path: Path, source: str, scope: str, code_prompts) -> tuple[str | None, list[str]]:
    suffix = path.suffix.lower()
    if suffix in lint.CODE_SUFFIXES:
        if code_prompts and scope == "prompt":
            return "prompt", ["コードの文字列で定義した指示"]
        signals = [label for matcher, label in (
            (SDK_IMPORT_RE, "LLM SDK"), (MODEL_CALL_RE, "モデル呼び出し"),
        ) if matcher.search(source)]
        if LOOP_RE.search(source) and AGENT_LOOP_RE.search(source):
            signals.append("ツール結果を扱うループ")
        if REPORT_TOOL_RE.search(source):
            signals.append("問題報告用の処理")
        if not signals and scope != "prompt" and next(lint.budget_signals(source, suffix), None):
            signals.append("上限の名前を持つ整数値")
        if signals:
            if code_prompts:
                signals.append("コードの文字列で定義した指示")
            return "execution", signals
        if code_prompts:
            return "prompt", ["コードの文字列で定義した指示"]
    if suffix in lint.CONFIG_SUFFIXES:
        if suffix == ".json":
            try:
                parsed = json.loads(source)
                if any(key in item and isinstance(item[key], dict)
                       for item in json_objects(parsed) for key in ("mcpServers", "mcp_servers")):
                    return "mcp", ["MCP サーバー登録のオブジェクト"]
                if any(lint.HOOK_EVENT_RE.fullmatch(key) and isinstance(value, (list, dict))
                       for item in json_objects(parsed) for key, value in item.items()):
                    return "hook", ["ツールのイベントとハンドラー"]
                if any(("name" in item and bool(set(item) & {"input_schema", "parameters", "inputSchema"}))
                       or (item.get("type") == "function" and isinstance(item.get("function"), dict))
                       for item in json_objects(parsed)):
                    return "tool", ["名前と入力スキーマを持つツール定義"]
            except (ValueError, RecursionError):
                pass
        elif MCP_KEY_RE.search(source):
            return "mcp", ["MCP サーバー登録のキー"]
        elif lint.HOOK_EVENT_RE.search(source) and HOOK_KEYS_RE.search(source):
            return "hook", ["ツールのイベントとハンドラー"]
        if SETTING_KEY_RE.search(source):
            return "settings", ["モデルや権限の設定キー"]
        if scope != "prompt" and not path.name.endswith(".schema.json") and next(lint.budget_signals(source, suffix), None):
            return "settings", ["上限の名前を持つ整数値"]
        if scope != "harness" and any(len(body.strip()) >= 32 for _, body in lint.source_prose(source, suffix)):
            return "prompt", ["定義内の指示・説明"]
    if scope != "harness" and suffix in lint.TEXT_SUFFIXES:
        if PROMPT_NAME_RE.search(path.stem) or (suffix == ".txt" and len(source) >= 65 and PROSE_RE.search(source)):
            return "prompt", ["指示の名前またはまとまった文面"]
    return None, []


def read_problem_file(path: Path, label: str, *, kit_record: bool, report_dir: bool = False) -> list[dict]:
    source = load_text(path)
    if source is None:
        return []
    if path.suffix.lower() != ".json":
        # 外部ログの生文面は出力しない。イベントの存在と位置だけを示す。
        events = [
            {"source": f"{label}:{line}", "status": "event", "problem": "問題を示す記録"}
            for line, body in enumerate(source.splitlines(), 1)
            if re.search(r"(?i)\b(?:error|failure|failed|blocked|issue|incident)\b|失敗|障害|問題", body)
        ][:100]
        if not events and report_dir and path.suffix.lower() in {".md", ".txt"} and source.strip() and not path.stem.lower().startswith("readme"):
            return [{"source": f"{label}:1", "status": "candidate", "problem": "問題報告用のディレクトリにある文書"}]
        return events
    try:
        data = json.loads(source)
    except (ValueError, RecursionError):
        return [{"source": f"{label}:1", "status": "invalid"}] if kit_record else []
    keys = ("time", "task", "problem", "attempt")
    if kit_record:
        if not isinstance(data, dict) or not all(isinstance(data.get(key), str) for key in keys):
            return [{"source": f"{label}:1", "status": "invalid"}]
        return [{"source": f"{label}:1", **{key: redact(data[key]) for key in keys}}]
    return [
        {"source": f"{label}:1", "status": "event", "problem": "問題を示す構造化記録"}
        for item in json_objects(data)
        if any(item.get(key) for key in ("problem", "issue", "error", "failure"))
        or any(str(item.get(key, "")).lower() in REPORT_EVENTS for key in ("level", "event", "status"))
    ][:100]


def problem_reports(root: Path, excluded: tuple[Path, ...], output: Path | None, tools: list[str]):
    directories, logs, records = [], [], []
    for parent, dirs, files in os.walk(root, followlinks=False):
        directory = Path(parent)
        dirs[:] = sorted(name for name in dirs if name not in lint.EXCLUDE_DIRS
                         and not lint.SECRET_NAME.search(name) and not (directory / name).is_symlink()
                         and directory / name not in excluded)
        relative = directory.relative_to(root)
        report_dir = any(part.lower() in REPORT_DIR_NAMES for part in relative.parts)
        if directory.name.lower() in REPORT_DIR_NAMES and directory != root:
            directories.append(relative.as_posix())
        for name in sorted(files):
            path = directory / name
            if path.is_symlink() or not path.is_file() or lint.SECRET_NAME.search(name):
                continue
            suffix = path.suffix.lower()
            if suffix not in {".json", ".jsonl", ".log", ".txt", ".md"}:
                continue
            if not report_dir and not REPORT_NAME_RE.search(path.stem):
                continue
            if not report_dir and suffix in {".txt", ".md"}:
                continue
            label = path.relative_to(root).as_posix()
            logs.append(label)
            records.extend(read_problem_file(path, label, kit_record=relative == PROBLEM_DIR, report_dir=report_dir))
    # 出力先は対象の棚卸しから除く。別権限で作った報告だけを既知の場所から確認する。
    if output:
        issue_directory = output / PROBLEM_DIR
        if issue_directory.is_dir() and not issue_directory.is_symlink() and not issue_directory.parent.is_symlink():
            directories.append(f"--out/{PROBLEM_DIR.as_posix()}")
            for path in sorted(issue_directory.glob("*.json")):
                if not path.is_symlink() and path.is_file() and not lint.SECRET_NAME.search(path.name):
                    label = f"--out/{PROBLEM_DIR.as_posix()}/{path.name}"
                    logs.append(label)
                    records.extend(read_problem_file(path, label, kit_record=True))
    status = "records-present" if records else ("empty-directory" if directories else "missing-directory")
    reporting = {"status": status, "directories": sorted(directories), "logs": sorted(logs), "tools": sorted(tools)}
    if not (directories or logs or tools):
        reporting["recommendation"] = "無人実行に問題を報告する道具と、その記録を監査で読める置き場所を足す案を添える。"
    return reporting, records


def inventory(root: Path, scope: str, model: str, effort: str, *, output: Path | None = None,
              auditor_model: str = "未確認", auditor_effort: str = "未確認",
              configured: str = "未確認", defaults: str = "未確認") -> dict:
    items, evidence, reporting_tools, defects = [], [], [], []
    excluded = lint.excluded_subtrees(root, output)
    entry_products = documented_entries() if scope != "harness" else {}
    for path in lint.walk_files(root, excluded=excluded, skip_dirs=lint.EXCLUDE_DIR_PARTS):
        suffix = path.suffix.lower()
        if path.name.startswith("CHANGELOG") or suffix not in lint.TEXT_SUFFIXES | lint.CONFIG_SUFFIXES | lint.CODE_SUFFIXES:
            continue
        relative = path.relative_to(root)
        product, kind = named_surface(relative)
        if scope != "all" and (kind and kind not in SCOPE_KINDS[scope]
                               or suffix in lint.TEXT_SUFFIXES and not kind and scope == "harness"):
            continue
        source = load_text(path)
        signals = []
        code_prompts = code_prompt_rows(source, suffix) if source and suffix in lint.CODE_SUFFIXES else []
        if source is not None and not kind:
            kind, signals = content_surface(relative, source, scope, code_prompts)
        if not kind or scope != "all" and kind not in SCOPE_KINDS[scope]:
            continue
        label = relative.as_posix()
        if source and kind in {"tool", "execution", "hook"} and REPORT_TOOL_RE.search(source):
            reporting_tools.append(label)
        reading = "path-only" if source is None or kind == "mcp" else (
            "instruction" if kind in SCOPE_KINDS["prompt"] else "structure"
        )
        item = {"path": label, "product": product, "surface": kind, "reading": reading, "signals": signals}
        items.append(item)
        if kind == "instruction" and relative.name in ENTRY_NAMES:
            readers = (f"{CANON.as_posix()}#製品別の設定と配置", entry_products.get(label, set()))
        elif (kind in {"hook", "mcp"} or kind == "tool" and "mcp" in relative.parts[:-1]
              or label in {".codex/config.toml", ".claude/settings.json"}):
            readers = documented_config_readers(root, relative, kind, excluded)
        else:
            readers = None
        if readers is not None:
            documentation, documented = readers
            item["readers"] = {
                "source": documentation,
                "products": {name: "documented" if name in documented else "unconfirmed" for name in PRODUCTS.values()},
            }
        if kind == "hook" and source is not None:
            item["hook_commands"] = commands = []
            for line, command in hook_commands(source, suffix):
                script, status = local_hook_script(root, command, excluded)
                reference = {"location": f"{label}:{line}", "status": status}
                if script is not None:
                    reference["script"] = redact(script.as_posix())
                commands.append(reference)
                if status == "missing":
                    defects.append({**reference, "problem": "対象ルートからのフックの相対スクリプトが見つからない。実際の登録と作業ディレクトリを照合する。"})
        if reading == "path-only":
            continue
        findings = (lint.lint_prose(code_prompts, label) if scope == "prompt" and suffix in lint.CODE_SUFFIXES
                    else lint.lint_text(source, label))
        for finding in findings:
            evidence.append({
                "location": f"{label}:{finding.line}",
                "canon_id": lint.CANON_IDS[finding.rule_id],
                "lint_id": finding.rule_id,
                "pattern": finding.name,
                "excerpt": finding.excerpt,
                "suggested_action": finding.fix,
                "severity": finding.severity,
            })
    reporting, records = problem_reports(root, excluded, output, reporting_tools) if scope != "prompt" else (
        {"status": "out-of-scope", "directories": [], "logs": [], "tools": []}, []
    )
    for path in reporting["logs"]:
        if not path.startswith("--out/") and not any(row["path"] == path for row in items):
            product, _ = named_surface(Path(path))
            items.append({"path": path, "product": product, "surface": "report-log",
                          "reading": "events-only", "signals": ["問題報告の置き場所または名前"]})
    now = datetime.now().astimezone()
    return {
        "scope": scope,
        "model": redact(model),
        "effort": redact(effort),
        "date": now.isoformat(timespec="seconds"),
        "premises": {
            "target": {"model": redact(model), "effort": redact(effort)},
            "auditor": {"model": redact(auditor_model), "effort": redact(auditor_effort)},
            "settings": {"configured": redact(configured), "defaults": redact(defaults)},
            "excluded_paths": [path.relative_to(root).as_posix() for path in excluded],
        },
        "assumptions": [
            "対象と監査セッションの指定値は、実行記録で照合するまでは申告値として扱う。",
            "秘密や認証情報のファイルは除外し、接続設定や設定の混在ファイルは配置のみ記録する。",
            "対象内のキットと指定された出力先は棚卸しと lint から除外する。",
            "readers は文書で確認できる配置を、フックの参照先は対象ルート基準の存在を示す。実行時の読込み・起動は記録と照合する。",
            "字面の指摘は来歴や実測との照合前の手掛かり。差分を自動適用しない。",
        ],
        "surfaces": sorted(items, key=lambda row: row["path"]),
        "evidence": sorted(evidence, key=lambda item: (item["location"].rsplit(":", 1)[0], int(item["location"].rsplit(":", 1)[1]), item["lint_id"])),
        "defect_candidates": defects,
        "problem_reporting": reporting,
        "unattended_problems": records,
        "after_run_question": AFTER_RUN_QUESTION,
    }


def report_issue(root: Path, task: str, problem: str, attempt: str, output: Path | None = None) -> dict:
    if not all(value.strip() and len(value) <= 4000 for value in (task, problem, attempt)):
        raise ValueError("作業名・問題・試したことは 1～4000 文字で指定する")
    directory = output or root
    for part in PROBLEM_DIR.parts:
        directory = directory / part
        if directory.is_symlink():
            raise ValueError(f"報告先にシンボリックリンクがある: {directory.relative_to(output or root)}")
        directory.mkdir(mode=0o700, exist_ok=True)
    record = dict(time=datetime.now().astimezone().isoformat(), task=redact(task), problem=redact(problem), attempt=redact(attempt))
    target = directory / f"{uuid.uuid4().hex}.json"
    write_json(target, record)
    return {"path": str(target) if output else target.relative_to(root).as_posix()}


def write_json(target: Path, record: dict):
    if target.is_symlink():
        raise ValueError(f"出力先にシンボリックリンクがある: {target.name}")
    pending = target.with_name(f".{uuid.uuid4().hex}.tmp")
    try:
        descriptor = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)


def output_directory(requested: Path, root: Path) -> Path:
    output = Path(os.path.abspath(requested))
    if output == root or output.is_relative_to(KIT_ROOT) or root.is_relative_to(output):
        raise ValueError("対象のルートそのもの、キット内（ルートを含む）、対象を含む親ディレクトリは出力先にできない")
    if any(path.is_symlink() for path in (output, *output.parents)):
        raise ValueError("出力ディレクトリまでにシンボリックリンクがある")
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    return output


def generated_file(root: Path, relative: Path) -> Path:
    path = root / relative
    if not path.resolve().is_relative_to(root) or any(
        item.is_symlink() for item in (path, *path.parents) if item.is_relative_to(root)
    ):
        raise ValueError(f"生成物のパスが対象外かシンボリックリンク: {relative}")
    return path


def generated_checks(root: Path, spec_path: Path, *, governance: bool, trace: Path | None) -> dict:
    build = KIT_ROOT / "skills/run-build-skill"
    render = load_script(build / "scripts/render-frontmatter.py", "harness_capability_render")
    spec = render.load_spec(spec_path)
    primary = render.capability_document_path(spec)
    document = generated_file(root, primary)
    source = load_text(document) if document.is_file() else ""
    owner = re.search(r"(?m)^owner: (\"(?:\\.|[^\"\\])*\")$", (source or "").split("\n---\n", 1)[0])
    expected = render._capability_files(spec, build, root.name, json.loads(owner[1]) if owner else "")
    checks, texts = [], {}
    for relative, content in expected.items():
        path = generated_file(root, relative)
        actual = load_text(path) if path.is_file() else None
        valid = False
        if path.name.lower() in lint.PATH_ONLY_NAMES and path.is_file():
            # 接続先の追加の項目は開いて列挙せず、生成時に出た登録との一致だけを見る。
            data = content.encode("utf-8")
            valid = path.stat().st_size == len(data) and path.read_bytes() == data
        elif actual is not None:
            texts[relative] = actual
            if relative.suffix in {".json", ".yaml"}:
                try:
                    wanted = json.loads(content)
                except ValueError:
                    valid = actual.strip() == content.strip()
                else:
                    try:
                        parsed = json.loads(actual)
                        # 投影が独自の項目を加える場合も、生成元の項目を照合する。
                        valid = isinstance(parsed, dict) and all(parsed.get(key) == value for key, value in wanted.items())
                    except ValueError:
                        pass
            else:
                valid = actual.strip() == content.strip() or actual.startswith(content.rstrip() + "\n\n")
        checks.append({"id": "spec-artifact", "path": relative.as_posix(), "status": "pass" if valid else "fail",
                       "detail": "仕様に対応する現物を照合" if valid else "仕様に対応する現物が無いか内容が異なる"})
    for component in spec.get("components", ()):
        relative = render.capability_document_path(component)
        valid = generated_file(root, relative).is_file()
        checks.append({"id": "composition-component", "path": relative.as_posix(), "status": "pass" if valid else "fail"})

    language = spec.get("output_language", "ja")
    locale = spec.get("localization")
    boundary_title = "## " + render._locale(language, locale)["boundaries_title"]
    approved_sentences = {"- " + render.rule_sentence(item, language, locale) for item in spec.get("boundaries", ())}
    findings = []
    if spec["kind"] == "skill":
        for extra in lint.iter_targets([document.parent], lint.excluded_subtrees(root)):
            relative = extra.relative_to(root)
            if relative not in texts:
                texts[relative] = load_text(extra)
    for relative, content in texts.items():
        if content is None:
            continue
        in_boundary = False
        approved_lines = set()
        if relative == primary:
            for line, body in enumerate(content.splitlines(), 1):
                if body.startswith("## "):
                    in_boundary = body == boundary_title
                elif in_boundary and body in approved_sentences:
                    approved_lines.add(line)
        findings.extend(lint.lint_text(content, relative.as_posix(), spec_boundary_lines=frozenset(approved_lines)))
    checks.append({
        "id": "harness-calibration",
        "status": "fail" if not texts or any(f.severity == "error" for f in findings) else "pass",
        "scanned": len(texts), "findings": [asdict(finding) for finding in findings],
    })
    checks.extend(applicable_checks(root, document, source or "", spec["kind"], governance, trace))
    statuses = {check["status"] for check in checks}
    status = "fail" if "fail" in statuses else ("incomplete" if "not-run" in statuses else "pass")
    return {"kind": spec["kind"], "status": status, "checks": checks}


def applicable_checks(root: Path, document: Path, source: str, kind: str, governance: bool, trace: Path | None):
    repo = next((path for path in (root, *root.parents)
                 if (path / ".github/workflows/governance-check.yml").is_file()), None)
    governed = governance or repo is not None
    skill = document.parent
    loop = kind == "skill" and re.search(r"(?m)^(?:goal_seek:|#{2,3} (?:ゴールシーク|Goal[- ]seek))", source)
    when = {
        "always": True,
        "governed-skill": governed and kind == "skill",
        "skill-loops": bool(loop),
        "skill-knowledge": kind == "skill" and (skill / "knowledge").is_dir(),
        "skill-task-graph": bool(loop) and re.search(r"\bengine:\s*task-graph\b", source),
        "build-trace": trace is not None,
        "governed-plugin": governed and kind == "plugin-composition",
    }
    args = {
        "$document": document, "$skill": skill, "$skills": skill.parent, "$target": root,
        "$manifest": root / ".claude-plugin/plugin.json", "$trace": trace,
        "$repo": repo or root,
    }
    matrix = json.loads((KIT_ROOT / "references/lint-matrix.json").read_text(encoding="utf-8"))
    for entry in matrix["lints"]:
        invocation = entry.get("generated")
        if not invocation or entry["id"] == "harness-calibration":
            continue
        if when[invocation["when"]]:
            yield run_checker(entry, invocation, args, root)
    if governed and kind == "plugin-composition":
        entry = {"id": "capability-parity", "script_path": "plugins/harness-creator/scripts/audit-capability-parity.py"}
        if repo is not None and root.parent == repo / "plugins":
            invocation = {"args": ["--repo-root", "$repo", "--plugin", root.name]}
            yield run_checker(entry, invocation, args, root)
        else:
            yield {"id": entry["id"], "status": "not-run", "detail": "対象を収める管理リポジトリが確認できない"}


def run_checker(entry: dict, invocation: dict, args: dict, root: Path) -> dict:
    relative = Path(entry["script_path"])
    # 対象内の同名スクリプトを検査器として起動しない。
    candidates = [KIT_ROOT.parent.parent / relative] if KIT_ROOT.parent.name == "plugins" else []
    if relative.parts[:2] == ("plugins", "harness-creator"):
        candidates.insert(0, KIT_ROOT.joinpath(*relative.parts[2:]))
    script = next((path for path in candidates if path.is_file()), None)
    identifier = entry["id"]
    if script is None:
        return {"id": identifier, "status": "not-run", "detail": "この環境に対象の検査器がない"}
    command = [sys.executable, "-I", "-B", str(script), *(str(args.get(arg, arg)) for arg in invocation["args"])]
    proc = subprocess.run(command, cwd=root, text=True, encoding="utf-8", errors="replace",
                          capture_output=True, stdin=subprocess.DEVNULL, check=False)
    return {
        "id": identifier, "status": "pass" if proc.returncode == 0 else "fail", "exit": proc.returncode,
        "detail": redact((proc.stdout + proc.stderr).strip())[:4000],
    }


def compare(before: dict, after: dict, changed: str) -> dict:
    if not isinstance(before, dict) or not isinstance(after, dict):
        raise ValueError("測定は JSON オブジェクトで指定する")
    dimensions = ("cases", "model", "effort", "settings", "length", "grading", "currency")
    chosen = {"model", "effort", "settings"}
    for key in dimensions:
        if key not in before or key not in after or before[key] in (None, "", []) or after[key] in (None, "", []):
            raise ValueError(f"測定の条件が未記録: {key}")
        if key != changed and before[key] != after[key]:
            raise ValueError(f"前後の条件が異なる: {key}")
    if changed in chosen and before[changed] == after[changed]:
        raise ValueError(f"指定した設定の変更が前後に見つからない: {changed}")
    if before["length"] != "production":
        raise ValueError("作業は本番と同じ長さで測定する")
    keys = ("score", "cost_per_completed", "input_tokens", "output_tokens", "seconds", "capped")
    result = {}
    for key in keys:
        values = [side.get(key) for side in (before, after)]
        for value in values:
            if value is not None and (type(value) not in {int, float} or not math.isfinite(value) or value < 0):
                raise ValueError(f"測定値が不正: {key}")
        delta = None if None in values else values[1] - values[0]
        result[key] = {"before": values[0], "after": values[1], "delta": delta}
    return {
        "changed": changed, "currency": before["currency"], "metrics": result,
        "re_audit": before["model"] != after["model"],
        "missing_for_judgment": [key for key in ("score", "cost_per_completed") if result[key]["delta"] is None],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("inventory", help="読取専用で監査の証拠を出す")
    check.add_argument("root", type=Path)
    check.add_argument("--scope", default="all", choices=("prompt", "harness", "all"))
    check.add_argument("--model", default="未確認")
    check.add_argument("--effort", default="未確認")
    check.add_argument("--auditor-model", default="未確認")
    check.add_argument("--auditor-effort", default="未確認")
    check.add_argument("--configured", default="未確認", help="対象コードで指定された値")
    check.add_argument("--defaults", default="未確認", help="対象製品の既定値")
    check.add_argument("--out", type=Path, help="inventory.json の保存先。対象内にあれば走査から除き、標準出力には要約を返す")
    report = commands.add_parser("report-issue", help="無人実行で観測した問題を保存する")
    report.add_argument("root", type=Path)
    report.add_argument("--task", required=True, help="秘密を含まない作業名")
    report.add_argument("--problem", required=True, help="秘密を含まない問題の説明")
    report.add_argument("--attempt", required=True, help="試したことと現在の状態")
    report.add_argument("--out", type=Path, help="対象に書き込めない場合の報告の出力ディレクトリ")
    measure = commands.add_parser("compare", help="同じ条件で走らせた測定の差を出す")
    measure.add_argument("before", type=Path)
    measure.add_argument("after", type=Path)
    measure.add_argument("--changed", required=True, choices=("component", "effort", "model", "settings"))
    generated = commands.add_parser("check-generated", help="仕様と生成物を突き合わせて該当する検査をまとめる")
    generated.add_argument("root", type=Path, help="生成器の出力先")
    generated.add_argument("--spec", required=True, type=Path)
    generated.add_argument("--governance", action="store_true", help="管理契約を導入済みの対象に該当検査を適用する")
    generated.add_argument("--trace", type=Path, help="生成物に対応する既存の実行記録")
    args = parser.parse_args(argv)
    try:
        if args.command == "compare":
            if any(lint.SECRET_NAME.search(p.name) for p in (args.before, args.after)):
                raise ValueError("測定の証拠には秘密情報ファイルを指定できない")
            result = compare(
                json.loads(args.before.read_text(encoding="utf-8")),
                json.loads(args.after.read_text(encoding="utf-8")),
                args.changed,
            )
        else:
            root = args.root.resolve(strict=True)
            if not root.is_dir():
                raise ValueError("監査対象にはディレクトリを指定する")
            output = output_directory(args.out, root) if getattr(args, "out", None) else None
            if args.command == "check-generated":
                if lint.SECRET_NAME.search(args.spec.name):
                    raise ValueError("仕様には秘密情報ファイルを指定できない")
                result = generated_checks(root, args.spec, governance=args.governance,
                                          trace=args.trace.absolute() if args.trace else None)
            elif args.command == "inventory":
                result = inventory(root, args.scope, args.model, args.effort, output=output,
                                   auditor_model=args.auditor_model, auditor_effort=args.auditor_effort,
                                   configured=args.configured, defaults=args.defaults)
                if output:
                    inventory_path = output / "inventory.json"
                    write_json(inventory_path, result)
                    result = {
                        "path": str(inventory_path),
                        "surface_count": len(result["surfaces"]),
                        "evidence_count": len(result["evidence"]),
                        "defect_candidate_count": len(result["defect_candidates"]),
                        "problem_reporting": {"status": result["problem_reporting"]["status"]},
                    }
            else:
                result = report_issue(root, args.task, args.problem, args.attempt, output)
    except (OSError, ValueError) as exc:
        print(f"処理を完了できない: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if args.command == "check-generated" and result["status"] != "pass" else 0


if __name__ == "__main__":
    raise SystemExit(main())
