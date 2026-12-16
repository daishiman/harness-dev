#!/usr/bin/env python3
# /// script
# name: sync-plugin-platforms
# purpose: 新規/既存 Claude plugin から Codex manifest、repo marketplace、指定時は Antigravity 配布物を決定論生成する。
# inputs:
#   - argv: --repo-root PATH (--plugin PLUGIN_DIR|--all) [--apply|--check（既定）]
#           [--marketplace-name NAME] [--intent create|update（非推奨の文脈ラベル）]
#           [--antigravity [--agy PATH]]
# outputs:
#   - stdout: plugin別upsert/check receipt JSON（warnings: 公開申請の掲載条件の警告。exit に影響しない）
#   - exit: 0=整合 / 1=drift・検証違反 / 2=引数不正 / 3=入力・契約を読めない
#           （repo-root や その plugins/ が無い場合を含む）
# contexts: [C, E]
# network: false
# write-scope: --apply のときだけ次へ書く: <plugin>/.claude-plugin/plugin.json（hooks 参照の正規化）,
#              <plugin>/.codex-plugin/plugin.json,
#              <plugin>/plugin.json（override で portable_manifest=true を宣言した plugin だけ）,
#              manifest・override の hooks が指す hook file（root 変数の正規化）,
#              <plugin>/hooks/hooks.json（inline hooks の初回正規化）,
#              <repo>/.agents/plugins/marketplace.json、指定時の <repo>/.build/antigravity/。
#              --check を含む全 mode で $TMPDIR/harness-plugin-sync-<repo hash>.lock を作って排他に使う
# dependencies: []
# requires-python: ">=3.10"
# ///
"""Claude Code と Codex の配布を同期し、指定時に Antigravity へも出力する。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import runpy
import shutil
import stat
import subprocess
import tempfile
from collections.abc import Callable
from contextlib import ExitStack, contextmanager
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows uses msvcrt below.
    fcntl = None


class PlatformSyncError(Exception):
    pass


PLUGIN_NAME_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(
    r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
)
OVERRIDE_FILE = ".codex-plugin-overrides.json"
OVERRIDABLE_FIELDS = {"interface", "skills", "hooks", "mcpServers", "apps"}
# manifest へ写さず、生成の仕方だけを決める override の key。
OVERRIDE_OPTION_FIELDS = {"output_language", "portable_manifest"}
# Agent Plugins の portable manifest (Codex plugins/build「Plugin structure」)。override で
# portable_manifest=true を宣言した plugin にだけ、root の plugin.json を出す。Codex 固有の設定は
# extensions.com.openai に置く。これが object のとき、Codex は .codex-plugin/plugin.json の overlay を
# 読まない (merge しない)。.codex-plugin/plugin.json は、root の manifest を読まない版の Codex の
# ために同じ内容から生成し続ける。skills は root の skills/ から見つかるので field を持たない。
PORTABLE_MANIFEST_FILE = "plugin.json"
PORTABLE_SCHEMA_URL = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
PORTABLE_IDENTITY_FIELDS = (
    "name", "version", "description", "author", "homepage", "repository",
    "license", "keywords",
)
OPENAI_EXTENSION_FIELDS = ("apps", "hooks", "interface")
# Codex が発火する 14 イベント (codex_hooks.md のイベント表)。references/codex-hook-map.json の
# codexEvents と同じ集合で、tests/test_sync_plugin_platforms.py が一致を確かめる。
CODEX_HOOK_EVENTS = {
    "PreModelRequest", "PostModelRequest",
    "PreToolUse", "PermissionRequest", "PostToolUse", "PreCompact",
    "PostCompact", "UserPromptSubmit", "SubagentStop", "Stop",
    "SessionStart", "SubagentStart", "SessionEnd", "Interrupt",
}
# 既定 1 秒・上限 3 秒のイベント (codex_hooks.md「Notes」)。codex-hook-map.json の
# eventTimeoutMaxSeconds と同じ。
CODEX_EVENT_TIMEOUT_MAX_SECONDS = {"SessionEnd": 3, "Interrupt": 3}
# Codex が実行する handler の type。prompt と agent は読まれるが飛ばされるので、
# 宣言すると「動くつもりの hook が黙って動かない」状態になる (codex_hooks.md「Notes」)。
CODEX_HANDLER_TYPES = {"command", "mcp_tool"}
# 公開申請の上限 (plugins_submission.md「Listing metadata」)。package の upload は
# もっと長い下書きを受け付けるので、超えても生成は止めずに warnings で知らせる。
LISTING_TEXT_MAX_CHARS = {"displayName": 30, "shortDescription": 30}
LISTING_REQUIRED_ICONS = ("composerIcon", "logo")
# 既定の shortDescription は description の先頭 120 字 (下書きの長さ)。30 字に縮めると
# 既存の plugin の .codex-plugin/plugin.json が一斉に変わり、しかも語の途中で切れた
# 意味の通らない文になるので、短い文は plugin ごとに override で書き、ここでは警告に留める。
DEFAULT_SHORT_DESCRIPTION_CHARS = 120
# Claude だけが発火するイベント。共有 hooks/hooks.json は両 product の union なので、
# ここに載っているイベントは「Codex では単に発火しない」だけで不正ではない。
# 未知イベントとして reject すると Claude 固有の配線を持てなくなり、逆に無条件で
# 通すと綴り間違いを見逃すため、明示 allowlist で区別する。
CLAUDE_ONLY_HOOK_EVENTS = {"PostToolUseFailure"}
# plugin の agent の frontmatter に書いても効かないキー (_assert_plugin_agents_portable)。
PLUGIN_AGENT_IGNORED_KEYS = ("hooks", "mcpServers", "permissionMode")
# 配布物に数えないディレクトリ。scripts/build-plugin-release.py の EXCLUDED_DIR_NAMES と同じ集合で、
# install-local-plugins.py も同じものを写して持つ (どちらも plugin の外の script に頼らず単独で動かすため)。
NON_CONTENT_DIR_NAMES = frozenset({"__pycache__", ".pytest_cache", ".build", "node_modules", ".git"})


def _load_json(path: Path, *, missing=None) -> dict:
    if not path.is_file():
        if missing is not None:
            return missing
        raise PlatformSyncError(f"required JSON is missing: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PlatformSyncError(f"cannot read JSON {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise PlatformSyncError(f"JSON root must be an object: {path}")
    return data


def _display_name(name: str) -> str:
    return " ".join(part.capitalize() for part in name.replace("_", "-").split("-"))


def desired_codex_manifest(claude: dict, overrides: dict, *, language: str | None = None) -> dict:
    for field in ("name", "version", "description"):
        if not isinstance(claude.get(field), str) or not claude[field].strip():
            raise PlatformSyncError(f"Claude manifest requires non-empty {field}")
    if not PLUGIN_NAME_RE.fullmatch(claude["name"]):
        raise PlatformSyncError("Claude manifest name must be kebab-case")
    if not SEMVER_RE.fullmatch(claude["version"]):
        raise PlatformSyncError("Claude manifest version must be strict semver")
    if "author" in claude:
        author = claude["author"]
        if not isinstance(author, dict):
            raise PlatformSyncError("Claude manifest author must be an object")
        if not isinstance(author.get("name"), str) or not author["name"].strip():
            raise PlatformSyncError("Claude manifest author.name must be non-empty")
    unknown_overrides = sorted(set(overrides) - (OVERRIDABLE_FIELDS | OVERRIDE_OPTION_FIELDS))
    if unknown_overrides:
        raise PlatformSyncError(
            f"unsupported Codex override fields: {', '.join(unknown_overrides)}"
        )
    desired = {
        key: claude[key]
        for key in (
            "name", "version", "description", "author", "homepage", "repository",
            "license", "keywords", "skills", "hooks", "mcpServers", "apps",
        )
        if key in claude
    }
    author = claude.get("author") if isinstance(claude.get("author"), dict) else {}
    language = language or overrides.get("output_language", "en")
    if not isinstance(language, str) or language not in {"ja", "en"}:
        raise PlatformSyncError("Codex output_language must be ja or en")
    default_interface = {
        "displayName": _display_name(claude["name"]),
        "shortDescription": claude["description"][:DEFAULT_SHORT_DESCRIPTION_CHARS],
        "longDescription": claude["description"],
        "developerName": author.get("name", "ローカル開発者" if language == "ja" else "Local developer"),
        "category": "Development Tools",
        "capabilities": ["Skills"],
        "defaultPrompt": [f"{_display_name(claude['name'])}の使い方を手伝って" if language == "ja" else f"Help me use {_display_name(claude['name'])}."],
    }
    interface = dict(default_interface)
    if isinstance(claude.get("interface"), dict):
        interface.update(claude["interface"])
    override_interface = overrides.get("interface")
    if override_interface is not None and not isinstance(override_interface, dict):
        raise PlatformSyncError("Codex override interface must be an object")
    if isinstance(override_interface, dict):
        interface.update(override_interface)
    desired["interface"] = interface
    for field in OVERRIDABLE_FIELDS - {"interface"}:
        if field in overrides:
            if overrides[field] is None:
                desired.pop(field, None)
            else:
                desired[field] = overrides[field]
    return desired


def desired_portable_manifest(codex: dict) -> dict:
    """Project the generated Codex manifest onto the portable root plugin.json."""
    if codex.get("skills") not in (None, "./skills/", "./skills"):
        raise PlatformSyncError(
            "portable_manifest finds skills only in the root skills/ directory"
        )
    if "mcpServers" in codex:
        # portable の mcp.json は server ごとに transport の type を求める。Claude の
        # mcpServers から type を推測して書くと、黙って違う transport になりうる。
        raise PlatformSyncError(
            "portable_manifest does not project mcpServers; keep this plugin on "
            ".codex-plugin/plugin.json only"
        )
    manifest = {"$schema": PORTABLE_SCHEMA_URL}
    manifest.update({key: codex[key] for key in PORTABLE_IDENTITY_FIELDS if key in codex})
    openai = {key: codex[key] for key in OPENAI_EXTENSION_FIELDS if key in codex}
    if openai:
        manifest["extensions"] = {"com.openai": openai}
    return manifest


def desired_claude_manifest(claude: dict) -> dict:
    """Use Claude's standard hooks/hooks.json auto-discovery exactly once.

    Codex still needs an explicit manifest pointer.  Inline Claude hooks are
    first materialized into the standard file by ``normalize_components`` and
    then removed from the Claude manifest to avoid double activation.
    """
    desired = json.loads(json.dumps(claude))
    hooks = desired.get("hooks")
    if isinstance(hooks, dict) or hooks == "./hooks/hooks.json":
        desired.pop("hooks", None)
    return desired


def _managed_marketplace_entry(*, name: str, source_path: str) -> dict:
    return {
        "name": name,
        "source": {"source": "local", "path": source_path},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": "Development Tools",
    }


def desired_marketplace(existing: dict, *, name: str, source_path: str, marketplace_name: str) -> dict:
    desired = json.loads(json.dumps(existing))
    plugins = desired.setdefault("plugins", [])
    if not isinstance(plugins, list) or not all(isinstance(item, dict) for item in plugins):
        raise PlatformSyncError("marketplace plugins must be an array of objects")
    desired["name"] = marketplace_name
    desired.setdefault("interface", {"displayName": _display_name(marketplace_name)})
    managed = _managed_marketplace_entry(name=name, source_path=source_path)
    next_plugins = []
    replaced = False
    for item in plugins:
        if item.get("name") != name:
            next_plugins.append(item)
        elif not replaced:
            next_plugins.append(managed)
            replaced = True
    if not replaced:
        next_plugins.append(managed)
    desired["plugins"] = next_plugins
    return desired


def desired_fleet_marketplace(
    existing: dict,
    *,
    plugin_names: list[str],
    marketplace_name: str,
) -> dict:
    """Reconcile every repo plugin while preserving unrelated marketplace entries."""
    desired = json.loads(json.dumps(existing))
    plugins = desired.setdefault("plugins", [])
    if not isinstance(plugins, list) or not all(isinstance(item, dict) for item in plugins):
        raise PlatformSyncError("marketplace plugins must be an array of objects")
    desired["name"] = marketplace_name
    desired.setdefault("interface", {"displayName": _display_name(marketplace_name)})
    managed_names = set(plugin_names)
    unmanaged = []
    for item in plugins:
        source = item.get("source")
        source_path = source.get("path") if isinstance(source, dict) else None
        is_repo_plugin = (
            isinstance(source, dict)
            and source.get("source") == "local"
            and isinstance(source_path, str)
            and re.fullmatch(r"\./plugins/[a-z][a-z0-9]*(?:-[a-z0-9]+)*", source_path)
        )
        if item.get("name") in managed_names or is_repo_plugin:
            continue
        unmanaged.append(item)
    desired["plugins"] = unmanaged + [
        _managed_marketplace_entry(
            name=name,
            source_path=f"./plugins/{name}",
        )
        for name in plugin_names
    ]
    return desired


def _text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _component_path(plugin: Path, field: str, value: str) -> Path:
    if not value.startswith("./"):
        raise PlatformSyncError(f"{field} path must start with ./: {value}")
    target = (plugin / value).resolve()
    try:
        target.relative_to(plugin.resolve())
    except ValueError as exc:
        raise PlatformSyncError(f"{field} path escapes plugin root: {value}") from exc
    if not target.exists():
        raise PlatformSyncError(f"{field} path does not exist: {value}")
    return target


def _validate_codex_hook_document(document: dict, *, source: str) -> None:
    """Reject hook shapes Codex would skip or execute with unsafe semantics."""
    events = document.get("hooks", document)
    if not isinstance(events, dict):
        raise PlatformSyncError(f"{source}: hooks must be an object")
    for event, groups in events.items():
        if event not in CODEX_HOOK_EVENTS and event not in CLAUDE_ONLY_HOOK_EVENTS:
            raise PlatformSyncError(f"{source}: unsupported Codex hook event {event}")
        if not isinstance(groups, list):
            raise PlatformSyncError(f"{source}: {event} hook groups must be an array")
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                raise PlatformSyncError(
                    f"{source}: {event} hook group must contain a hooks array"
                )
            matcher = group.get("matcher")
            if matcher is not None and not isinstance(matcher, str):
                raise PlatformSyncError(f"{source}: {event} matcher must be a string")
            for handler in group["hooks"]:
                if not isinstance(handler, dict):
                    raise PlatformSyncError(f"{source}: {event} hook handler must be an object")
                handler_type = handler.get("type")
                if handler_type not in CODEX_HANDLER_TYPES:
                    raise PlatformSyncError(
                        f"{source}: only command and mcp_tool hook handlers run in Codex"
                    )
                if handler_type == "command":
                    if not isinstance(handler.get("command"), str) or not handler["command"].strip():
                        raise PlatformSyncError(
                            f"{source}: {event} command hook requires a non-empty command"
                        )
                else:
                    for field in ("server", "tool"):
                        if not isinstance(handler.get(field), str) or not handler[field].strip():
                            raise PlatformSyncError(
                                f"{source}: {event} mcp_tool hook requires a non-empty {field}"
                            )
                    if "input" in handler and not isinstance(handler["input"], dict):
                        raise PlatformSyncError(
                            f"{source}: {event} mcp_tool input must be an object"
                        )
                timeout = handler.get("timeout")
                if timeout is not None:
                    if (
                        isinstance(timeout, bool)
                        or not isinstance(timeout, (int, float))
                        or timeout <= 0
                    ):
                        raise PlatformSyncError(
                            f"{source}: {event} timeout must be positive seconds"
                        )
                    limit = CODEX_EVENT_TIMEOUT_MAX_SECONDS.get(event)
                    if limit is not None and timeout > limit:
                        raise PlatformSyncError(
                            f"{source}: {event} timeout cannot exceed Codex's {limit} seconds; "
                            f"add {OVERRIDE_FILE} with a Codex-compatible hook definition"
                        )


def _normalize_hook_root_variables(document: dict) -> dict:
    """Prefer Codex's native root while retaining Claude Code compatibility."""
    normalized = json.loads(json.dumps(document))
    events = normalized.get("hooks", normalized)
    if not isinstance(events, dict):
        return normalized
    replacement = "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}"
    for groups in events.values():
        if not isinstance(groups, list):
            continue
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                continue
            for handler in group["hooks"]:
                if not isinstance(handler, dict):
                    continue
                command = handler.get("command")
                if not isinstance(command, str):
                    continue
                if "${PLUGIN_ROOT" in command or "$PLUGIN_ROOT" in command:
                    continue
                handler["command"] = command.replace(
                    "${CLAUDE_PLUGIN_ROOT}", replacement
                ).replace("$CLAUDE_PLUGIN_ROOT", replacement)
    return normalized


def _validate_distribution_contract(plugin: Path) -> None:
    contract_path = plugin / "references" / "package-contract.json"
    if not contract_path.is_file():
        return
    contract = _load_json(contract_path)
    distribution = contract.get("codex_distribution")
    if distribution is None:
        return
    if not isinstance(distribution, dict):
        raise PlatformSyncError("codex_distribution must be an object")
    if distribution.get("distributable") is not True:
        raise PlatformSyncError("codex_distribution.distributable=true is required")
    if distribution.get("marketplace") != ".agents/plugins/marketplace.json":
        raise PlatformSyncError("codex_distribution.marketplace is unsupported")
    expected_source = f"./plugins/{plugin.name}"
    if distribution.get("source") != expected_source:
        raise PlatformSyncError(
            f"codex_distribution.source must be {expected_source}"
        )


def discover_codex_plugins(repo: Path) -> list[Path]:
    repo = repo.resolve()
    return [
        plugin.resolve()
        for plugin in sorted(
            (repo / "plugins").iterdir() if (repo / "plugins").is_dir() else []
        )
        if plugin.is_dir() and (plugin / ".claude-plugin" / "plugin.json").is_file()
    ]


def _distributed_paths(plugin: Path) -> list[Path]:
    """plugin が配る path。scripts/build-plugin-release.py の content_paths と同じく、版管理下と
    未追跡だが ignore されていないものの和を取る。gitignore された機械ローカルの生成物
    (vendor/node_modules の .bin や playwright のブラウザ実体) は配られないので数えない。
    git の work tree でなければ、配布物に数えないディレクトリだけ除いて全部を見る。"""
    try:
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."],
            cwd=plugin, capture_output=True, text=True, check=False,
        )
    except OSError:
        listed = None
    if listed is not None and listed.returncode == 0:
        paths = [plugin / rel for rel in listed.stdout.split("\0") if rel]
    else:
        paths = []
        for current, dirnames, filenames in os.walk(plugin):
            # symlink のディレクトリは os.walk が辿らずに dirnames へ入れるので、ここで一緒に拾う。
            dirnames[:] = [name for name in dirnames if name not in NON_CONTENT_DIR_NAMES]
            paths.extend(Path(current) / name for name in [*dirnames, *filenames])
    return sorted(
        path for path in paths
        if not any(part in NON_CONTENT_DIR_NAMES for part in path.relative_to(plugin).parts)
    )


def _assert_plugin_has_no_symlinks(plugin: Path) -> None:
    # plugin の中を指す symlink も置かない。Grok の local install は plugin を copy して
    # symlink を落とし、Antigravity の変換は symlink を拒む。Claude Code と Codex では動いても、
    # 他の製品では指していた部品が黙って消える (hook の入口が消えた実例がある)。
    for candidate in _distributed_paths(plugin):
        if candidate.is_symlink():
            raise PlatformSyncError(
                f"plugin に symlink を置けません: {candidate.relative_to(plugin)}"
                " (Grok は install で落とし、Antigravity は変換を拒む)。"
                "実体を 1 か所に置き、参照する側をそのパスへ向けてください"
            )


def _assert_plugin_agents_portable(plugin: Path) -> None:
    # Claude Code は plugin の agent の frontmatter にある hooks・mcpServers・permissionMode を
    # 読み捨て (sub-agents 文書「plugin subagents don't support」)、Grok は hooks と mcpServers を
    # 受け付けない。書いても効かないので、plugin の hooks/hooks.json と .mcp.json へ移させる。
    for path in sorted((plugin / "agents").glob("*.md")):
        match = re.match(
            r"---\r?\n(.*?)\r?\n---\r?\n", path.read_text(encoding="utf-8"), re.S
        )
        if match is None:
            continue
        keys = set(re.findall(r"^([A-Za-z][\w-]*)\s*:", match.group(1), re.M))
        found = [key for key in PLUGIN_AGENT_IGNORED_KEYS if key in keys]
        if found:
            raise PlatformSyncError(
                f"{path.relative_to(plugin)}: plugin の agent の frontmatter に"
                f" {', '.join(found)} を書けません (Claude Code は読み捨て、Grok は受け付けない)。"
                "hooks は hooks/hooks.json、MCP は .mcp.json に置いてください"
            )


def _assert_output_path_confined(root: Path, path: Path) -> None:
    root = root.resolve()
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise PlatformSyncError(f"output path escapes managed root: {path}") from exc
    current = root
    for part in relative.parts:
        current = current / part
        if current.exists() or current.is_symlink():
            if current.is_symlink():
                raise PlatformSyncError(f"output path uses symlink: {current}")


def normalize_components(
    plugin: Path,
    claude: dict,
    codex: dict,
    overrides: dict,
) -> tuple[dict, dict[Path, bytes]]:
    """Normalize product differences without inventing unsupported surfaces."""
    desired = dict(codex)
    extra_files: dict[Path, bytes] = {}
    if "skills" not in desired and (plugin / "skills").is_dir():
        desired["skills"] = "./skills/"
    hooks = claude.get("hooks")
    hooks_path = plugin / "hooks" / "hooks.json"
    if "hooks" in overrides:
        pass
    elif isinstance(hooks, dict):
        _validate_codex_hook_document(hooks, source="inline Claude hooks")
        desired["hooks"] = "./hooks/hooks.json"
        extra_files[hooks_path] = _text({
            "hooks": _normalize_hook_root_variables(hooks)
        }).encode()
    elif hooks == "./hooks/hooks.json":
        desired["hooks"] = "./hooks/hooks.json"
    elif hooks is None and hooks_path.is_file():
        desired["hooks"] = "./hooks/hooks.json"
    for field in ("skills", "apps"):
        value = desired.get(field)
        if value is not None and not isinstance(value, str):
            raise PlatformSyncError(f"{field} must be a plugin-relative path")
        if isinstance(value, str):
            _component_path(plugin, field, value)
    hook_value = desired.get("hooks")
    hook_paths = []
    inline_hook_documents = []
    if isinstance(hook_value, str):
        hook_paths = [hook_value]
    elif isinstance(hook_value, dict):
        inline_hook_documents = [hook_value]
    elif isinstance(hook_value, list):
        if all(isinstance(item, str) for item in hook_value):
            hook_paths = hook_value
        elif all(isinstance(item, dict) for item in hook_value):
            inline_hook_documents = hook_value
        else:
            raise PlatformSyncError("hooks array must contain only paths or only objects")
    elif hook_value is not None:
        raise PlatformSyncError("hooks must be paths or an inline hooks object")
    for document in inline_hook_documents:
        normalized = _normalize_hook_root_variables(document)
        _validate_codex_hook_document(normalized, source="Codex inline hooks")
        if isinstance(desired.get("hooks"), dict):
            desired["hooks"] = normalized
        elif isinstance(desired.get("hooks"), list):
            desired["hooks"] = [
                _normalize_hook_root_variables(item) for item in desired["hooks"]
            ]
    for value in hook_paths:
        if value == "./hooks/hooks.json" and hooks_path in extra_files:
            document = json.loads(extra_files[hooks_path])
        else:
            path = _component_path(plugin, "hooks", value)
            document = _load_json(path)
            normalized = _normalize_hook_root_variables(document)
            if normalized != document:
                _assert_output_path_confined(plugin, path)
                extra_files[path] = _text(normalized).encode()
                document = normalized
        _validate_codex_hook_document(document, source=f"Codex hooks {value}")
    mcp = desired.get("mcpServers")
    if isinstance(mcp, str):
        _component_path(plugin, "mcpServers", mcp)
    elif mcp is not None and not isinstance(mcp, dict):
        raise PlatformSyncError("mcpServers must be a plugin-relative path or object")
    interface = desired.get("interface", {})
    if isinstance(interface, dict):
        for field in ("composerIcon", "logo", "logoDark"):
            value = interface.get(field)
            if value is not None:
                if not isinstance(value, str):
                    raise PlatformSyncError(f"interface.{field} must be a path")
                _component_path(plugin, f"interface.{field}", value)
        screenshots = interface.get("screenshots")
        if screenshots is not None:
            if not isinstance(screenshots, list) or not all(isinstance(item, str) for item in screenshots):
                raise PlatformSyncError("interface.screenshots must be an array of paths")
            for value in screenshots:
                _component_path(plugin, "interface.screenshots", value)
    return desired, extra_files


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _apply_transaction(
    desired_files: dict[Path, bytes],
    drift: list[Path],
    publish: Callable[[], None] | None = None,
) -> None:
    previous = {
        path: path.read_bytes() if path.is_file() else None
        for path in drift
    }
    applied: list[Path] = []
    try:
        for path in drift:
            _atomic_write(path, desired_files[path])
            applied.append(path)
        if publish is not None:
            publish()
    except BaseException:
        rollback_errors = []
        for path in reversed(applied):
            try:
                old_content = previous[path]
                if old_content is None:
                    path.unlink(missing_ok=True)
                else:
                    # Bypass a monkeypatched/failing writer during recovery.
                    fd, temporary = tempfile.mkstemp(prefix=path.name + ".rollback.", dir=path.parent)
                    try:
                        with os.fdopen(fd, "wb") as stream:
                            stream.write(old_content)
                        os.replace(temporary, path)
                    except BaseException:
                        Path(temporary).unlink(missing_ok=True)
                        raise
            except BaseException as rollback_error:  # pragma: no cover - catastrophic filesystem failure.
                rollback_errors.append(f"{path}: {rollback_error}")
        if rollback_errors:
            raise PlatformSyncError(
                "platform sync failed and rollback was incomplete: " + "; ".join(rollback_errors)
            )
        raise


@contextmanager
def _repo_lock(repo: Path):
    digest = hashlib.sha256(str(repo.resolve()).encode()).hexdigest()[:20]
    lock_path = Path(tempfile.gettempdir()) / f"harness-plugin-sync-{digest}.lock"
    with lock_path.open("a+b") as stream:
        if fcntl is not None:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        elif os.name == "nt":  # pragma: no cover - exercised on Windows CI only.
            import msvcrt

            stream.seek(0)
            if stream.read(1) == b"":
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:  # pragma: no cover - unsupported platforms fail closed.
            raise PlatformSyncError("platform sync requires an inter-process file lock")
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
            elif os.name == "nt":  # pragma: no cover
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def _require_repo(repo: Path) -> None:
    # 存在しない repo-root でも --apply は .agents/ を mkdir して空の marketplace を作れてしまう。
    # 打ち間違いの path へ書き出さないよう、書き込みと lock より前に入力不正として止める。
    if not (repo / "plugins").is_dir():
        raise PlatformSyncError(f"repo-root must contain a plugins directory: {repo}")


def _validate_plugin_location(repo: Path, plugin: Path) -> None:
    try:
        relative = plugin.relative_to(repo / "plugins")
    except ValueError as exc:
        raise PlatformSyncError(
            "plugin must be inside the repository plugins directory"
        ) from exc
    if len(relative.parts) != 1:
        raise PlatformSyncError(
            "plugin must be a direct child of the repository plugins directory"
        )


def _resolve_marketplace_name(
    *,
    repo: Path,
    existing_marketplace: dict,
    marketplace_name: str | None,
) -> str:
    fallback = re.sub(r"[^a-z0-9]+", "-", repo.name.lower()).strip("-")
    resolved = marketplace_name or existing_marketplace.get("name") or fallback
    if not isinstance(resolved, str) or not PLUGIN_NAME_RE.fullmatch(resolved):
        raise PlatformSyncError("marketplace name must be non-empty kebab-case")
    return resolved


LISTING_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
LISTING_IMAGE_MAX_BYTES = 5 * 1024 * 1024
LISTING_IMAGE_MIN_PX, LISTING_IMAGE_MAX_PX = 48, 4096


def _png_size(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as handle:
        head = handle.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def listing_warnings(plugin: Path, manifest: dict) -> list[dict]:
    """Report what public submission would reject; generation itself still succeeds.

    plugins_submission.md「Listing metadata」「Icons」: displayName と shortDescription は
    30 字まで、Codex の package 検証は composerIcon と logo を求め、画像は PNG/JPEG/WebP/SVG・
    5 MiB まで・正方形で 48〜4096 px。
    """
    interface = manifest.get("interface")
    interface = interface if isinstance(interface, dict) else {}
    warnings: list[dict] = []
    for field, limit in LISTING_TEXT_MAX_CHARS.items():
        value = interface.get(field)
        if isinstance(value, str) and len(value) > limit:
            warnings.append({
                "code": "listing_text_too_long",
                "field": f"interface.{field}",
                "message": f"{len(value)} chars; public submission allows at most {limit}",
            })
    for field in LISTING_REQUIRED_ICONS:
        value = interface.get(field)
        if not isinstance(value, str):
            warnings.append({
                "code": "listing_icon_missing",
                "field": f"interface.{field}",
                "message": "Codex package validation requires this icon",
            })
            continue
        path = plugin / value
        problems = []
        if path.suffix.lower() not in LISTING_IMAGE_SUFFIXES:
            problems.append("use PNG, JPEG, WebP, or SVG")
        if path.is_file() and path.stat().st_size > LISTING_IMAGE_MAX_BYTES:
            problems.append("larger than 5 MiB")
        size = _png_size(path) if path.suffix.lower() == ".png" and path.is_file() else None
        if size is not None:
            width, height = size
            if width != height:
                problems.append(f"not square ({width}x{height})")
            if not LISTING_IMAGE_MIN_PX <= min(width, height) <= max(width, height) <= LISTING_IMAGE_MAX_PX:
                problems.append(f"must be {LISTING_IMAGE_MIN_PX}-{LISTING_IMAGE_MAX_PX} px ({width}x{height})")
        if problems:
            warnings.append({
                "code": "listing_icon_invalid",
                "field": f"interface.{field}",
                "message": "; ".join(problems),
            })
    return warnings


def _desired_plugin_files(
    repo: Path, plugin: Path, warnings: list[dict] | None = None
) -> dict[Path, bytes]:
    _validate_plugin_location(repo, plugin)
    claude_path = plugin / ".claude-plugin" / "plugin.json"
    codex_path = plugin / ".codex-plugin" / "plugin.json"
    portable_path = plugin / PORTABLE_MANIFEST_FILE
    _validate_distribution_contract(plugin)
    _assert_plugin_has_no_symlinks(plugin)
    _assert_plugin_agents_portable(plugin)
    _assert_output_path_confined(plugin, claude_path)
    _assert_output_path_confined(plugin, codex_path)
    _assert_output_path_confined(plugin, portable_path)
    claude = _load_json(claude_path)
    if claude.get("name") != plugin.name:
        raise PlatformSyncError("Claude manifest name must match plugin directory")
    overrides = _load_json(plugin / OVERRIDE_FILE, missing={})
    portable = overrides.get("portable_manifest", False)
    if not isinstance(portable, bool):
        raise PlatformSyncError("Codex override portable_manifest must be true or false")
    if not portable and portable_path.exists():
        # 手書きの root manifest が extensions.com.openai を持つと、生成した
        # .codex-plugin/plugin.json は Codex に読まれなくなる。生成物だけを置く。
        raise PlatformSyncError(
            f"root {PORTABLE_MANIFEST_FILE} is generated only when {OVERRIDE_FILE} "
            "declares portable_manifest=true"
        )
    claude_manifest = desired_claude_manifest(claude)
    codex_manifest, component_files = normalize_components(
        plugin,
        claude,
        desired_codex_manifest(claude_manifest, overrides),
        overrides,
    )
    if warnings is not None:
        warnings.extend(listing_warnings(plugin, codex_manifest))
    desired_files = {
        claude_path: _text(claude_manifest).encode(),
        codex_path: _text(codex_manifest).encode(),
    }
    if portable:
        desired_files[portable_path] = _text(desired_portable_manifest(codex_manifest)).encode()
    desired_files.update(component_files)
    return desired_files


def _package_fingerprint(directory: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise PlatformSyncError(f"配布物にシンボリックリンクがあります: {path}")
        if path.is_dir():
            continue
        if not path.is_file():
            raise PlatformSyncError(f"配布物に通常ファイル以外があります: {path}")
        rel = path.relative_to(directory).as_posix()
        content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        executable = bool(path.stat().st_mode & stat.S_IXUSR)
        digest.update(json.dumps([rel, executable, content_hash]).encode())
    return digest.hexdigest()


def _validate_antigravity(
    stage: Path, agy: Path | None, *, env: dict[str, str] | None = None,
) -> dict:
    cli = str(agy.expanduser().absolute()) if agy is not None else shutil.which("agy")
    if cli is None:
        return {"status": "not-run", "reason": "agy が PATH にありません"}
    try:
        result = subprocess.run(
            [cli, "plugin", "validate", "--strict", "--json", str(stage)],
            capture_output=True, text=True, timeout=30, check=False, stdin=subprocess.DEVNULL, env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PlatformSyncError(f"Antigravity の厳格検証を実行できません: {exc}") from exc
    if result.returncode:
        detail = (result.stdout or result.stderr).strip()
        raise PlatformSyncError(f"Antigravity の厳格検証に失敗しました: {detail}")
    try:
        report = json.loads(result.stdout)
    except ValueError as exc:
        raise PlatformSyncError("Antigravity の検証結果を JSON として読めません。") from exc
    # 公式文書が示す --json の形は manifest と findings[] (severity・file) だけである。
    findings = report.get("findings") if isinstance(report, dict) else None
    if not isinstance(findings, list) or not all(isinstance(item, dict) for item in findings):
        raise PlatformSyncError("Antigravity の検証結果に findings の配列がありません。")
    counts: dict[str, int] = {}
    for item in findings:
        severity = str(item.get("severity", "unknown"))
        counts[severity] = counts.get(severity, 0) + 1
    # 文書の severity は error・warning・note の 3 種で、note だけが失敗にならない。
    # 終了コードが 0 でも、note 以外 (未知の値を含む) は配布を止める根拠として扱う。
    blocking = [item for item in findings if item.get("severity") != "note"]
    if blocking:
        detail = "; ".join(f"{item.get('severity')}: {item.get('file', '-')}" for item in blocking)
        raise PlatformSyncError(f"Antigravity の厳格検証で指摘があります: {detail}")
    return {"status": "pass", "findings": counts}


def _prepare_antigravity(
    *, repo: Path, plugin: Path, claude: dict, mode: str, agy: Path | None, stack: ExitStack,
    env: dict[str, str] | None = None,
) -> tuple[dict, Callable[[], None] | None]:
    packages = repo / ".build" / "antigravity"
    _assert_output_path_confined(repo, packages / plugin.name)
    if mode == "apply":
        packages.mkdir(parents=True, exist_ok=True)
    temporary = Path(stack.enter_context(tempfile.TemporaryDirectory(
        prefix="antigravity-", dir=packages if mode == "apply" else None
    )))
    stage = temporary / plugin.name
    stage.mkdir()
    generator = Path(__file__).resolve().with_name("build-antigravity-plugin.py")
    try:
        builder = runpy.run_path(str(generator))
        builder["build_plugin"](plugin, stage, claude)
    except (OSError, ValueError, KeyError) as exc:
        raise PlatformSyncError(f"Antigravity 用パッケージを準備できません: {exc}") from exc
    digest = _package_fingerprint(stage)
    out = packages / plugin.name / digest
    _assert_output_path_confined(repo, out)
    present = out.exists()
    if present and (not out.is_dir() or _package_fingerprint(out) != digest):
        raise PlatformSyncError(f"生成済み Antigravity パッケージが変更されています: {out}")
    validation = _validate_antigravity(stage, agy, env=env)
    report = {
        "path": str(out),
        "sha256": digest,
        "status": "noop" if present else "drift",
        "native_validation": validation,
    }
    if present or mode == "check":
        return report, None

    def publish() -> None:
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() or out.is_symlink():
            raise PlatformSyncError(f"Antigravity の出力先が同期中に作成されました: {out}")
        stage.rename(out)

    return report, publish


def run(
    *,
    repo: Path,
    plugin: Path,
    intent: str | None,
    mode: str,
    marketplace_name: str | None,
    antigravity: bool = False,
    agy: Path | None = None,
) -> tuple[dict, int]:
    repo, plugin = repo.resolve(), plugin.resolve()
    if intent not in {None, "create", "update"}:
        raise PlatformSyncError("intent must be create or update")
    if mode not in {"apply", "check"}:
        raise PlatformSyncError("mode must be apply or check")
    _require_repo(repo)
    _validate_plugin_location(repo, plugin)

    with _repo_lock(repo), ExitStack() as stack:
        marketplace_path = repo / ".agents" / "plugins" / "marketplace.json"
        _assert_output_path_confined(repo, marketplace_path)
        existing_marketplace = _load_json(marketplace_path, missing={})
        resolved_marketplace_name = _resolve_marketplace_name(
            repo=repo,
            existing_marketplace=existing_marketplace,
            marketplace_name=marketplace_name,
        )
        source_path = f"./plugins/{plugin.name}"

        warnings: list[dict] = []
        desired_files = _desired_plugin_files(repo, plugin, warnings)
        desired_files[marketplace_path] = _text(desired_marketplace(
                existing_marketplace,
                name=plugin.name,
                source_path=source_path,
                marketplace_name=resolved_marketplace_name,
            )).encode()
        drift_paths = [
            path
            for path, content in desired_files.items()
            if not path.is_file() or path.read_bytes() != content or path.is_symlink()
        ]
        drift = [str(path.relative_to(repo)) for path in drift_paths]
        publish = None
        native = None
        if antigravity:
            native, publish = _prepare_antigravity(
                repo=repo, plugin=plugin, claude=_load_json(plugin / ".claude-plugin/plugin.json"),
                mode=mode, agy=agy, stack=stack,
            )
            if native["status"] == "drift":
                drift.append(str(Path(native["path"]).relative_to(repo)))
        report = {
            "status": "drift" if drift else "noop",
            "operation": "upsert",
            "intent": intent or "auto",
            "paths": drift,
            # 掲載情報の警告。exit code は変えない (公開申請の条件で、生成や配布の条件ではない)。
            "warnings": warnings,
        }
        if native is not None:
            report["antigravity"] = native
        if mode == "apply":
            if publish is None:
                _apply_transaction(desired_files, drift_paths)
            else:
                _apply_transaction(desired_files, drift_paths, publish)
                native["status"] = "synced"
            report["status"] = "synced" if drift else "noop"
            return report, 0
        return report, 1 if drift else 0


def run_all(
    *,
    repo: Path,
    mode: str,
    marketplace_name: str | None,
    antigravity: bool = False,
    agy: Path | None = None,
) -> tuple[dict, int]:
    repo = repo.resolve()
    if mode not in {"apply", "check"}:
        raise PlatformSyncError("mode must be apply or check")
    _require_repo(repo)
    with _repo_lock(repo), ExitStack() as stack:
        plugins = discover_codex_plugins(repo)
        marketplace_path = repo / ".agents" / "plugins" / "marketplace.json"
        _assert_output_path_confined(repo, marketplace_path)
        existing_marketplace = _load_json(marketplace_path, missing={})
        resolved_marketplace_name = _resolve_marketplace_name(
            repo=repo,
            existing_marketplace=existing_marketplace,
            marketplace_name=marketplace_name,
        )
        desired_files: dict[Path, bytes] = {}
        plugin_paths: dict[str, set[Path]] = {}
        plugin_warnings: dict[str, list[dict]] = {}
        for plugin in plugins:
            plugin_warnings[plugin.name] = []
            planned = _desired_plugin_files(repo, plugin, plugin_warnings[plugin.name])
            desired_files.update(planned)
            plugin_paths[plugin.name] = set(planned)
        desired_files[marketplace_path] = _text(desired_fleet_marketplace(
            existing_marketplace,
            plugin_names=[plugin.name for plugin in plugins],
            marketplace_name=resolved_marketplace_name,
        )).encode()
        drift_paths = [
            path
            for path, content in desired_files.items()
            if not path.is_file() or path.read_bytes() != content or path.is_symlink()
        ]
        drift_set = set(drift_paths)
        report_paths = [str(path.relative_to(repo)) for path in drift_paths]
        results = []
        publications = []
        for plugin in plugins:
            plugin_drift = sorted(plugin_paths[plugin.name] & drift_set)
            paths = [str(path.relative_to(repo)) for path in plugin_drift]
            result = {
                "plugin": plugin.name,
                "status": "drift" if plugin_drift else "noop",
                "operation": "upsert",
                "intent": "auto",
                "paths": paths,
                "warnings": plugin_warnings[plugin.name],
            }
            if antigravity:
                try:
                    native, publish = _prepare_antigravity(
                        repo=repo, plugin=plugin, claude=_load_json(plugin / ".claude-plugin/plugin.json"),
                        mode=mode, agy=agy, stack=stack,
                    )
                except (OSError, PlatformSyncError) as exc:
                    raise PlatformSyncError(f"{plugin.name}: {exc}") from exc
                result["antigravity"] = native
                if native["status"] == "drift":
                    package_path = str(Path(native["path"]).relative_to(repo))
                    paths.append(package_path)
                    report_paths.append(package_path)
                    result["status"] = "drift"
                if publish is not None:
                    publications.append((native, publish))
            results.append(result)

        if mode == "apply":
            def publish_all() -> None:
                for native, publish in publications:
                    publish()
                    native["status"] = "synced"

            _apply_transaction(desired_files, drift_paths, publish_all if publications else None)
            for result in results:
                if result["status"] == "drift":
                    result["status"] = "synced"
            return {
                "status": "synced" if report_paths else "noop",
                "operation": "fleet-reconcile",
                "paths": report_paths,
                "plugins": results,
            }, 0
        return {
            "status": "drift" if report_paths else "ok",
            "operation": "fleet-reconcile",
            "paths": report_paths,
            "plugins": results,
        }, 1 if report_paths else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    targets = parser.add_mutually_exclusive_group(required=True)
    targets.add_argument("--plugin", type=Path)
    targets.add_argument(
        "--all",
        action="store_true",
        help="Check/apply every direct plugins/* directory with a Claude plugin manifest.",
    )
    parser.add_argument(
        "--intent",
        choices=("create", "update"),
        help="Deprecated context label; projection is one idempotent upsert for both lifecycles.",
    )
    parser.add_argument(
        "--marketplace-name",
        help="Marketplace identity. Existing marketplace name or repository directory name is the default.",
    )
    parser.add_argument("--antigravity", action="store_true", help="対象プラグインを Antigravity 用にも出力する")
    parser.add_argument("--agy", type=Path, help="厳格検証に使う agy のパス。既定は PATH 上の agy")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_const", const="apply", dest="mode")
    modes.add_argument("--check", action="store_const", const="check", dest="mode")
    parser.set_defaults(mode="check")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.agy is not None and not args.antigravity:
        parser.error("--agy は --antigravity と併用してください。")
    try:
        if args.all:
            report, code = run_all(
                repo=args.repo_root,
                mode=args.mode,
                marketplace_name=args.marketplace_name,
                antigravity=args.antigravity,
                agy=args.agy,
            )
        else:
            report, code = run(
                repo=args.repo_root,
                plugin=args.plugin,
                intent=args.intent,
                mode=args.mode,
                marketplace_name=args.marketplace_name,
                antigravity=args.antigravity,
                agy=args.agy,
            )
    except (OSError, PlatformSyncError) as exc:
        report, code = {"status": "invalid", "error": str(exc)}, 3
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
