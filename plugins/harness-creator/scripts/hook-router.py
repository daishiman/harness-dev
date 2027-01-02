#!/usr/bin/env python3
# /// script
# name: hook-router
# purpose: 単一 hook entry point。生成済み registry を正本に、event / tool 名 / plugin / slash-command / skill の 4 粒度で発火対象 handler を決定し、Claude Code と Codex の双方で等価に dispatch する。Codex は plugin として有効化された plugin の hooks.json を自分で実行するので、--host codex のときはその plugin の entry を実行時に外し、同じ hook が二度走らないようにする。
# inputs:
#   - stdin: hook event JSON (両ホスト共通スキーマ: hook_event_name / tool_name / tool_input / session_id / cwd ...)
#   - argv: --event EVENT [--host claude|codex|auto] [--registry PATH] [--dry-run]
#   - file: Codex の config 層 (system / $CODEX_HOME / project の config.toml) と repo の marketplace manifest。--host codex のときだけ読む
# outputs:
#   - stdout: 子 handler の JSON 出力を 1 個の JSON object に合成したもの。平文は、平文を文脈として読む event でだけ stdout に残す
#   - stderr: 子 handler の stderr、文脈にならない平文、router の注記 (timeout / deadline / Codex での skip / 落とした field)
#   - exit: 0=許可 / 2=ブロック (いずれかの handler が 2) / 1=非ブロック失敗
# contexts: [C, E]
# network: false
# write-scope: none (委譲先 handler の write-scope に従う)
# dependencies: []
# requires-python: ">=3.11"
# ///
"""Dispatch hook handlers with per-tool / per-plugin / per-command / per-skill scope.

Neither Claude Code nor Codex can match on a slash-command or a skill: both
compare `matcher` against the tool name only.  Eighteen of this repository's
hook scripts already re-implement that missing filter internally, each in its
own way.  This router makes the filter one declarative layer so the same
registry drives both hosts identically.

Three host rules shape what the router does after selecting handlers:

* Codex runs the hooks.json of every plugin it has enabled.  Under
  ``--host codex`` the router therefore drops the entries of such plugins, so
  each hook runs exactly once (``codex_plugin_skips``).
* A host reads exactly one stdout per hook.  Concatenating several children's
  JSON produces invalid JSON and silently loses a deny, so the router merges
  the children's JSON into one object (``merge_outputs``) and, for Codex,
  removes fields Codex rejects (``codex_sanitize``).
* Codex stops ``SessionEnd`` / ``Interrupt`` hooks after at most 3 seconds,
  so the router shares one deadline among the children of those events.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path

# repo root は cwd ではなく自身の位置から解決する。hook の cwd はホストと
# 起動経路で変わるが、このファイルの位置は repo 構造そのものなので不変。
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_REGISTRY = REPO_ROOT / ".codex" / "hooks" / "registry.json"

# ブロック相当の終了コード。両ホストとも 2 を「拒否」として解釈する。
BLOCK = 2


def load_registry(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        # registry が読めないまま 0 を返すと、hook が沈黙しているのに緑に見える。
        print(f"hook-router: registry unreadable {path}: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    if not isinstance(data.get("entries"), list):
        print(f"hook-router: registry lacks entries[]: {path}", file=sys.stderr)
        raise SystemExit(1)
    return data


def read_payload() -> tuple[dict, str]:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    return (payload if isinstance(payload, dict) else {}), raw


def detect_host() -> str:
    """`--host auto` のときだけ使う推測。正は `--host` の明示。

    生成済みの `.codex/hooks.json` は常に `--host codex` を渡すので、Codex
    経由の起動でこの関数は使われない。ここは手で起動したときの補助に過ぎない。

    router は Codex では project 層の hook として起動され、Codex はそこへ
    会話開始時の環境をそのまま渡すだけで、Codex だと示す変数を足さない。
    一方 plugin hook には Codex も `PLUGIN_ROOT` に加えて互換用の
    `CLAUDE_PLUGIN_ROOT` を渡すので、`CLAUDE_*` の有無だけでは区別できない。
    そこで手掛かりの強い順に見る:

    1. `CLAUDE_PROJECT_DIR`: Claude Code が hook に渡す。Codex は渡さない → claude
    2. `PLUGIN_ROOT`: Codex が plugin hook に渡す Codex 独自の変数 → codex
    3. `CLAUDE_PLUGIN_ROOT`: 2 が無いときだけ Claude の plugin hook と読む → claude
    4. `CODEX_HOME`: 利用者が export したときだけある弱い手掛かり → codex
    5. どれも無ければ claude
    """
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return "claude"
    if os.environ.get("PLUGIN_ROOT"):
        return "codex"
    if os.environ.get("CLAUDE_PLUGIN_ROOT"):
        return "claude"
    if os.environ.get("CODEX_HOME"):
        return "codex"
    return "claude"


def resolve_skill(payload: dict) -> str | None:
    """発火中の skill 名を payload から取り出す (無ければ None)。

    Claude は Skill tool の tool_input に載せる。tool_input を読むのは Skill
    tool のときだけにする。Bash / apply_patch の `tool_input.command` は shell
    command や patch 本文で、skill 名ではないため。Codex に skill tool は無く、
    プロンプト内の `$skill-name` が唯一の起動表現なので、そちらも見る。
    """
    tool_name = payload.get("tool_name") or payload.get("toolName")
    tool_input = payload.get("tool_input") or payload.get("toolInput") or {}
    if tool_name == "Skill" and isinstance(tool_input, dict):
        for key in ("skill_name", "skill", "name", "command"):
            value = tool_input.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    prompt = payload.get("prompt")
    if isinstance(prompt, str):
        match = re.match(r"\s*[$/]([A-Za-z0-9][A-Za-z0-9:_-]*)", prompt)
        if match:
            return match.group(1)
    return None


def resolve_slash_command(payload: dict) -> str | None:
    """先頭の slash command を取り出す (無ければ None)。"""
    prompt = payload.get("prompt")
    if not isinstance(prompt, str):
        return None
    match = re.match(r"\s*/([A-Za-z0-9][A-Za-z0-9:_-]*)", prompt)
    return match.group(1) if match else None


def matches_tool(entry: dict, host: str, tool_name: str | None) -> bool:
    """matcher は tool 名にのみ効く。tool を伴わない event は matcher を無視する。"""
    matcher = (entry.get("matcher") or {}).get(host)
    if not matcher:
        # そのホストに到達手段が無い entry (例: Skill 相当が無い Codex)。
        return False
    if tool_name is None:
        return True
    try:
        return re.search(matcher, tool_name) is not None
    except re.error:
        return False


def matches_scope(entry: dict, skill: str | None, command: str | None) -> bool:
    """skills / commands スコープ。宣言が無い entry は全実行に発火する。"""
    for key, actual in (("skills", skill), ("commands", command)):
        patterns = entry.get("scope", {}).get(key)
        if not patterns:
            continue
        if actual is None:
            # スコープを宣言した entry は、対象を特定できない実行には発火しない。
            return False
        if not any(fnmatch.fnmatch(actual, pattern) for pattern in patterns):
            return False
    return True


def select(registry: dict, event: str, host: str, payload: dict) -> list[dict]:
    tool_name = payload.get("tool_name") or payload.get("toolName")
    skill = resolve_skill(payload)
    command = resolve_slash_command(payload)
    selected = []
    for entry in registry["entries"]:
        if entry.get("event") != event:
            continue
        if host not in (entry.get("products") or []):
            continue
        if not matches_tool(entry, host, tool_name if entry.get("tool_scoped") else None):
            continue
        if not matches_scope(entry, skill, command):
            continue
        selected.append(entry)
    return selected


# --- Codex で plugin として有効な plugin の entry を外す ---------------------
#
# Codex は有効化された plugin の hooks.json を自分で実行する。router が同じ
# entry を配ると hook が二度走るので、--host codex のときは Codex と同じ規則で
# 「その plugin が Codex で有効か」を判定し、有効なら router は配らない。
# 判定できないとき (config が壊れている等) は外さない。二度走るのは目に見えるが、
# 一度も走らないのは guard が黙って消えることになるため。

# Codex が marketplace 名を読む manifest の探索順。最初に見つかった 1 個だけを使う。
MARKETPLACE_MANIFESTS = (
    Path(".agents") / "plugins" / "marketplace.json",
    Path(".agents") / "plugins" / "api_marketplace.json",
    Path(".claude-plugin") / "marketplace.json",
    Path(".cursor-plugin") / "marketplace.json",
)

# [plugins."<plugin>@<marketplace>"] の各 field の型。型が違うと Codex は
# [plugins] 全体の読み込みに失敗し、plugin を 1 個も有効にしない。
PLUGIN_FIELD_TYPES = {
    "enabled": bool,
    "remote_plugin_id": str,
    "release_id": str,
    "auto_provision": bool,
    "mcp_servers": dict,
    "apps": dict,
}


def default_system_config() -> Path:
    if os.name == "nt":
        program_data = os.environ.get("ProgramData") or r"C:\ProgramData"
        return Path(program_data) / "OpenAI" / "Codex" / "config.toml"
    return Path("/etc/codex/config.toml")


# テストが差し替えられるよう module 変数に置く。
SYSTEM_CONFIG = default_system_config()


def default_codex_home() -> Path:
    value = os.environ.get("CODEX_HOME")
    return Path(value).expanduser() if value else Path.home() / ".codex"


class CodexConfigError(Exception):
    """Codex 自身も読み込みに失敗する config。"""


def _read_toml(path: Path) -> dict | None:
    """無い file は None。読めない・TOML として壊れている file は CodexConfigError。"""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        raise CodexConfigError(f"{path}: {exc}") from exc
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise CodexConfigError(f"{path}: {exc}") from exc


def merge_toml(base: dict, overlay: dict) -> dict:
    """後の層が勝つ。table 同士は再帰的に合成し、それ以外は丸ごと置き換える。"""
    merged = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_toml(merged[key], value)
        else:
            merged[key] = value
    return merged


def _root_markers(config: dict) -> list[str]:
    if "project_root_markers" not in config:
        return [".git"]
    markers = config["project_root_markers"]
    if not isinstance(markers, list) or not all(isinstance(m, str) for m in markers):
        raise CodexConfigError("project_root_markers must be an array of strings")
    return markers


def _project_root(cwd: Path, markers: list[str]) -> Path:
    """cwd から上へ marker を探す。見つからなければ cwd。`.git` は HEAD のある dir か file。"""
    if not markers:
        return cwd
    for directory in (cwd, *cwd.parents):
        for marker in markers:
            candidate = directory / marker
            if not candidate.exists():
                continue
            if marker == ".git" and candidate.is_dir() and not (candidate / "HEAD").exists():
                continue
            return directory
    return cwd


def _resolved(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def load_codex_config(cwd: Path, codex_home: Path, system_config: Path) -> tuple[dict, list[Path]]:
    """Codex と同じ順に config.toml を重ねる。戻り値は (合成結果, 読んだ file)。

    順は system → user ($CODEX_HOME/config.toml) → project の root から cwd へ
    下る各 `.codex/config.toml`。project root の marker は system と user を
    重ねた結果から読む。`.codex` が dir でないか $CODEX_HOME そのものなら飛ばす。
    project 層は信頼していない project では無効になるが、router 自体が project
    層の hook として動いている以上その project は信頼済みなので、有効として扱う。
    """
    merged: dict = {}
    used: list[Path] = []
    for path in (system_config, codex_home / "config.toml"):
        data = _read_toml(path)
        if data is not None:
            merged = merge_toml(merged, data)
            used.append(path)
    root = _project_root(cwd, _root_markers(merged))
    chain = [cwd, *cwd.parents]
    directories = chain[: chain.index(root) + 1] if root in chain else [cwd]
    home = _resolved(codex_home)
    for directory in reversed(directories):
        dot_codex = directory / ".codex"
        if not dot_codex.is_dir() or _resolved(dot_codex) == home:
            continue
        path = dot_codex / "config.toml"
        data = _read_toml(path)
        if data is not None:
            merged = merge_toml(merged, data)
            used.append(path)
    return merged, used


def enabled_plugin_keys(config: dict) -> tuple[set[str], str | None]:
    """Codex が有効とみなす `<plugin>@<marketplace>` の集合と、[plugins] の不備。

    Codex は [plugins] に載った key だけを読み込み対象にし、有効かどうかを
    「明示の enabled > [plugins._default].enabled > true」で決める。[plugins]
    の型が崩れていると Codex は plugin を 1 個も読み込まないので、そのときは
    空集合と理由を返す。
    """
    plugins = config.get("plugins")
    if plugins is None:
        return set(), None
    if not isinstance(plugins, dict):
        return set(), "[plugins] が table ではない"
    default_enabled = None
    if "_default" in plugins:
        default = plugins["_default"]
        if not isinstance(default, dict) or not isinstance(default.get("enabled"), bool):
            return set(), "[plugins._default] に bool の enabled が無い"
        default_enabled = default["enabled"]
    enabled: set[str] = set()
    for key, value in plugins.items():
        if key == "_default":
            continue
        if not isinstance(value, dict):
            return set(), f'[plugins."{key}"] が table ではない'
        for field, kind in PLUGIN_FIELD_TYPES.items():
            if field in value and not isinstance(value[field], kind):
                return set(), f'[plugins."{key}"].{field} の型が違う'
        explicit = value.get("enabled")
        if explicit is not None:
            effective = explicit
        elif default_enabled is not None:
            effective = default_enabled
        else:
            effective = True
        if effective:
            enabled.add(key)
    return enabled, None


def plugin_installed(codex_home: Path, plugin: str, marketplace: str) -> bool:
    """Codex が実行できるのは cache に版が置かれた plugin だけ。"""
    base = codex_home / "plugins" / "cache" / marketplace / plugin
    try:
        return any(child.is_dir() for child in base.iterdir())
    except OSError:
        return False


def repo_marketplace_name(repo_root: Path) -> str | None:
    """この repo を marketplace として登録したときの名前。最初に見つかった manifest で決まる。"""
    for relative in MARKETPLACE_MANIFESTS:
        path = repo_root / relative
        if not path.is_file():
            continue
        try:
            name = json.loads(path.read_text(encoding="utf-8")).get("name")
        except (OSError, ValueError, AttributeError):
            return None
        return name if isinstance(name, str) and name else None
    return None


def router_only(entry: dict) -> bool:
    """plugin の hooks.json には無く、router だけが配る entry か。

    build-hook-registry は Codex で届かない hook の代わりに別 event の entry を
    作る (例: PreToolUse の Skill guard → UserPromptSubmit)。plugin を Codex で
    有効にしても Codex が実行するのは元の hook だけなので、これは外さない。
    同じ event の派生 (timeout だけを Codex 向けに付け替えたもの) は元の hook と
    同じ物なので、plugin が有効なら外す。
    """
    origin = entry.get("derived_from")
    if not isinstance(origin, str):
        return False
    parts = origin.split(":")
    return len(parts) > 1 and parts[1] != entry.get("event")


def codex_plugin_skips(
    entries: list[dict],
    payload: dict,
    *,
    codex_home: Path | None = None,
    system_config: Path | None = None,
    repo_root: Path | None = None,
) -> tuple[list[dict], list[tuple[str, str]], list[str]]:
    """Codex で plugin として有効な plugin の entry を外す。

    戻り値は (実行する entry, [(外した id, 理由)], stderr へ出す注記)。
    plugin key は `<plugin>@<repo の marketplace 名>` と完全一致で照合する。
    """
    if not entries:
        return entries, [], []
    codex_home = codex_home if codex_home is not None else default_codex_home()
    system_config = system_config if system_config is not None else SYSTEM_CONFIG
    repo_root = repo_root if repo_root is not None else REPO_ROOT
    cwd_value = payload.get("cwd")
    cwd = Path(cwd_value) if isinstance(cwd_value, str) and cwd_value and Path(cwd_value).is_dir() else Path.cwd()
    cwd = Path(os.path.abspath(cwd))
    try:
        config, _ = load_codex_config(cwd, codex_home, system_config)
    except CodexConfigError as exc:
        return entries, [], [f"hook-router: Codex の config を読めないので plugin の判定をやめ、全 entry を配る: {exc}"]
    enabled, problem = enabled_plugin_keys(config)
    if problem:
        return entries, [], [f"hook-router: Codex は plugin を読み込めない ({problem}) ので、全 entry を配る"]
    if not enabled:
        return entries, [], []
    marketplace = repo_marketplace_name(repo_root)
    if marketplace is None:
        return entries, [], ["hook-router: repo の marketplace 名が分からないので plugin の判定をやめ、全 entry を配る"]
    kept: list[dict] = []
    skipped: list[tuple[str, str]] = []
    notes: list[str] = []
    for entry in entries:
        plugin = entry.get("plugin")
        key = f"{plugin}@{marketplace}"
        if key not in enabled or router_only(entry):
            kept.append(entry)
            continue
        if not plugin_installed(codex_home, str(plugin), marketplace):
            note = f"hook-router: {key} は有効だが Codex の plugin cache に無いので router が配る"
            if note not in notes:
                notes.append(note)
            kept.append(entry)
            continue
        skipped.append((entry["id"], f"{key} は Codex で plugin として有効 (Codex が plugin の hooks.json を実行する)"))
    return kept, skipped, notes


# --- 子 handler の stdout を 1 個にまとめる ------------------------------------

# 平文の stdout を「追加の文脈」として読む event。ほかの event では平文は無視
# されるか不正な出力になるので、router は stdout に流さず stderr へ回す。
PLAIN_CONTEXT_EVENTS = {
    "claude": frozenset({"SessionStart", "UserPromptSubmit"}),
    "codex": frozenset({"SessionStart", "UserPromptSubmit", "SubagentStart"}),
}

# Codex が受け付ける出力 field。Codex は知らない field が 1 個でもあると hook の
# 出力全体を捨てる (fail-open) ので、合成結果からこれ以外を落とす。
# 読めても「未対応」として扱われる field (PreToolUse の continue など) も落とす。
_CODEX_COMMON = frozenset({"continue", "stopReason", "systemMessage", "suppressOutput"})
CODEX_TOP_KEYS = {
    "PreToolUse": frozenset({"systemMessage", "decision", "reason", "hookSpecificOutput"}),
    "PermissionRequest": frozenset({"systemMessage", "hookSpecificOutput"}),
    "PostToolUse": frozenset({"continue", "stopReason", "systemMessage", "decision", "reason",
                              "hookSpecificOutput"}),
    "SessionStart": _CODEX_COMMON | {"hookSpecificOutput"},
    "SubagentStart": _CODEX_COMMON | {"hookSpecificOutput"},
    "UserPromptSubmit": _CODEX_COMMON | {"decision", "reason", "hookSpecificOutput"},
    "Stop": _CODEX_COMMON | {"decision", "reason"},
    "SubagentStop": _CODEX_COMMON | {"decision", "reason"},
    "PreCompact": _CODEX_COMMON,
    "PostCompact": _CODEX_COMMON,
    "Interrupt": frozenset({"systemMessage"}),
    # SessionEnd の stdout を Codex は読まない。
    "SessionEnd": frozenset(),
}
CODEX_HOOK_SPECIFIC_KEYS = {
    "PreToolUse": frozenset({"hookEventName", "permissionDecision", "permissionDecisionReason",
                             "updatedInput", "additionalContext"}),
    "PermissionRequest": frozenset({"hookEventName", "decision"}),
    "PostToolUse": frozenset({"hookEventName", "additionalContext"}),
    "SessionStart": frozenset({"hookEventName", "additionalContext"}),
    "SubagentStart": frozenset({"hookEventName", "additionalContext"}),
    "UserPromptSubmit": frozenset({"hookEventName", "additionalContext"}),
}

# PreToolUse の許可判断の強さ。どの guard も単独で拒否権を持つ。
PERMISSION_RANK = {"allow": 1, "ask": 2, "deny": 3}
_PERMISSION_NAME = {rank: name for name, rank in PERMISSION_RANK.items()}

# merge_outputs が意味を知っていて自分で合成する top-level field。
_MERGED_TOP_KEYS = frozenset({"continue", "stopReason", "systemMessage", "suppressOutput",
                              "decision", "reason", "hookSpecificOutput"})


def classify_stdout(text: str) -> tuple[str, object]:
    """子の stdout を empty / json (object) / invalid (JSON のつもりで壊れている) / plain に分ける。

    ホストと同じく、`{` か `[` で始まれば JSON として読む。
    """
    stripped = text.strip()
    if not stripped:
        return "empty", None
    if stripped[0] in "{[":
        try:
            value = json.loads(stripped)
        except json.JSONDecodeError:
            return "invalid", text
        return ("json", value) if isinstance(value, dict) else ("invalid", text)
    return "plain", text


def _text(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def merge_outputs(event: str, items: list[tuple[str, object]]) -> dict | str | None:
    """子の出力 (child 順の (id, dict か平文)) を 1 個にまとめる。

    * 全部が平文なら、そのまま連結して返す (平文は文脈を読む event でしか届かない)。
    * 強い判断が勝つ: continue:false、decision:"block"、PreToolUse の
      deny > ask > allow、PermissionRequest の deny > allow。
    * additionalContext / systemMessage / stopReason / 理由は child 順に改行で連結する。
      JSON と混ざった平文は additionalContext に入れる。
    * PreToolUse の旧形式 decision (block / approve) は permissionDecision に寄せる。
    * updatedInput は最初のものを使い、最終判断が deny なら捨てる。
    * 意味を知らない field は最初に出した child のものを使う。
    """
    if not items:
        return None
    if all(isinstance(value, str) for _, value in items):
        return "".join(value for _, value in items)
    merged: dict = {}
    specific: dict = {}
    contexts: list[str] = []
    messages: list[str] = []
    stop_reasons: list[str] = []
    blocks: list[tuple[str, str | None]] = []
    approvals: list[tuple[str, str | None]] = []
    other_decision: object = None
    permissions: list[tuple[int, str, str | None]] = []
    updated_inputs: list[object] = []
    request_decisions: list[dict] = []
    stop = False
    suppress = False
    for hook_id, value in items:
        if isinstance(value, str):
            if value.strip():
                contexts.append(value.strip("\n"))
            continue
        stop = stop or value.get("continue") is False
        suppress = suppress or value.get("suppressOutput") is True
        for key, bucket in (("stopReason", stop_reasons), ("systemMessage", messages)):
            text = _text(value.get(key))
            if text:
                bucket.append(text)
        decision = value.get("decision")
        if decision == "block":
            blocks.append((hook_id, _text(value.get("reason"))))
        elif decision == "approve":
            approvals.append((hook_id, _text(value.get("reason"))))
        elif decision is not None and other_decision is None:
            other_decision = decision
        hook_specific = value.get("hookSpecificOutput")
        if isinstance(hook_specific, dict):
            for key, item in hook_specific.items():
                if key in ("hookEventName", "permissionDecisionReason"):
                    continue
                if key == "additionalContext":
                    text = _text(item)
                    if text:
                        contexts.append(text)
                elif key == "permissionDecision":
                    if item in PERMISSION_RANK:
                        reason = _text(hook_specific.get("permissionDecisionReason"))
                        permissions.append((PERMISSION_RANK[item], hook_id, reason))
                elif key == "updatedInput":
                    updated_inputs.append(item)
                elif key == "decision" and isinstance(item, dict):
                    request_decisions.append(item)
                else:
                    specific.setdefault(key, item)
        for key, item in value.items():
            if key not in _MERGED_TOP_KEYS:
                merged.setdefault(key, item)

    if stop:
        merged["continue"] = False
        if stop_reasons:
            merged["stopReason"] = "\n".join(stop_reasons)
    if messages:
        merged["systemMessage"] = "\n".join(messages)
    if suppress:
        merged["suppressOutput"] = True

    if event == "PreToolUse":
        # 旧形式は hook 固有の判断と同じ物差しで比べる。
        permissions += [(PERMISSION_RANK["deny"], hook_id, reason) for hook_id, reason in blocks]
        permissions += [(PERMISSION_RANK["allow"], hook_id, reason) for hook_id, reason in approvals]
        blocks, approvals = [], []
    final_rank = max((rank for rank, _, _ in permissions), default=0)
    if final_rank:
        winners = [(hook_id, reason) for rank, hook_id, reason in permissions if rank == final_rank]
        specific["permissionDecision"] = _PERMISSION_NAME[final_rank]
        reasons = [reason for _, reason in winners if reason]
        if reasons:
            specific["permissionDecisionReason"] = "\n".join(reasons)
        elif final_rank == PERMISSION_RANK["deny"]:
            specific["permissionDecisionReason"] = (
                "hook-router: denied by " + ", ".join(hook_id for hook_id, _ in winners))
    if updated_inputs and final_rank != PERMISSION_RANK["deny"]:
        specific["updatedInput"] = updated_inputs[0]

    if request_decisions:
        denies = [d for d in request_decisions if d.get("behavior") == "deny"]
        if denies:
            chosen = dict(denies[0])
            deny_messages = [m for m in (_text(d.get("message")) for d in denies) if m]
            if deny_messages:
                chosen["message"] = "\n".join(deny_messages)
            if any(d.get("interrupt") is True for d in denies):
                chosen["interrupt"] = True
        else:
            chosen = dict(request_decisions[0])
        specific["decision"] = chosen

    if blocks:
        merged["decision"] = "block"
        reasons = [reason for _, reason in blocks if reason]
        merged["reason"] = ("\n".join(reasons) if reasons
                            else "hook-router: blocked by " + ", ".join(hook_id for hook_id, _ in blocks))
    elif approvals:
        merged["decision"] = "approve"
        reasons = [reason for _, reason in approvals if reason]
        if reasons:
            merged["reason"] = "\n".join(reasons)
    elif other_decision is not None:
        merged["decision"] = other_decision

    if contexts:
        specific["additionalContext"] = "\n".join(contexts)
    if specific:
        merged["hookSpecificOutput"] = {"hookEventName": event, **specific}
    return merged


def codex_sanitize(event: str, output: dict) -> tuple[dict, list[str]]:
    """Codex が受け付けない field を落とす。戻り値は (残した出力, 落とした field の説明)。

    Codex の出力型は知らない field を許さず、1 個でもあれば hook の出力全体が
    捨てられる。PreToolUse では ask と updatedInput 無しの allow も不正扱いで、
    やはり全体が捨てられるので落とす。Codex が知らない event はそのまま返す。
    """
    top_keys = CODEX_TOP_KEYS.get(event)
    if top_keys is None:
        return output, []
    dropped: list[str] = []
    clean: dict = {}
    for key, value in output.items():
        if key in top_keys:
            clean[key] = value
        else:
            dropped.append(key)
    if "decision" in clean and clean["decision"] != "block":
        dropped.append(f"decision={clean.pop('decision')}")
    if "reason" in clean and "decision" not in clean:
        clean.pop("reason")
        dropped.append("reason")
    specific = clean.pop("hookSpecificOutput", None)
    if isinstance(specific, dict):
        allowed = CODEX_HOOK_SPECIFIC_KEYS.get(event, frozenset({"hookEventName"}))
        kept = {}
        for key, value in specific.items():
            if key in allowed:
                kept[key] = value
            else:
                dropped.append(f"hookSpecificOutput.{key}")
        if event == "PreToolUse":
            # Codex の PreToolUse が受け付ける判断は deny と「updatedInput 付きの allow」だけ。
            decision = kept.get("permissionDecision")
            if decision == "ask" or (decision == "allow" and "updatedInput" not in kept):
                kept.pop("permissionDecision")
                dropped.append(f"hookSpecificOutput.permissionDecision={decision}")
                decision = None
            stale = ["updatedInput"] if decision != "allow" else []
            stale += ["permissionDecisionReason"] if decision is None else []
            for key in stale:
                if key in kept:
                    kept.pop(key)
                    dropped.append(f"hookSpecificOutput.{key}")
        if event == "PermissionRequest" and isinstance(kept.get("decision"), dict):
            decision = kept["decision"]
            for key in [k for k in decision if k not in ("behavior", "message")]:
                dropped.append(f"hookSpecificOutput.decision.{key}")
            kept["decision"] = {k: v for k, v in decision.items() if k in ("behavior", "message")}
        if set(kept) - {"hookEventName"}:
            clean["hookSpecificOutput"] = kept
    elif specific is not None:
        dropped.append("hookSpecificOutput")
    return clean, dropped


def _with_failure_message(event: str, output: dict | str, message: str) -> dict:
    """出力に失敗の知らせを systemMessage として足す (平文は additionalContext に包む)。"""
    if isinstance(output, str):
        output = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": output.strip("\n")}}
    result = dict(output)
    previous = _text(result.get("systemMessage"))
    result["systemMessage"] = f"{previous}\n{message}" if previous else message
    return result


# --- 子 handler の実行 ----------------------------------------------------------

# Codex は SessionEnd / Interrupt の hook を最大 3 秒で止める。router は子を
# 順に実行するので、main() に入った時刻から数えた 1 本の締切を子で分け合う。
# Codex の 3 秒は main() より前 (sh と git rev-parse、Python の起動と import) から
# 数えられ、そこに 0.14-0.25 秒かかる。子が固まったときの実測では、予算 2.8 秒で
# 総時間が 2.95-3.00 秒になり上限に届いた。0.5 秒を起動と後始末に残す。
DEADLINE_BUDGET_SECONDS = {
    ("codex", "SessionEnd"): 2.5,
    ("codex", "Interrupt"): 2.5,
}
# 締切までの残りがこれ以下なら、子を起動しても意味のある仕事はできない。
MIN_CHILD_SECONDS = 0.1


def handler_env(entry: dict) -> dict:
    """委譲先が両ホストで同じ変数を読めるようにする。

    router は project 層の hook として起動されるので、ホストは plugin hook 用の
    変数 (PLUGIN_ROOT / CLAUDE_PLUGIN_ROOT) を router に渡さない。委譲先が plugin
    hook として直接起動されたときと同じ変数を読めるよう、repo 構造から復元する。
    """
    plugin_root = str(REPO_ROOT / "plugins" / entry["plugin"])
    env = dict(os.environ)
    env.setdefault("CLAUDE_PROJECT_DIR", str(REPO_ROOT))
    env["PLUGIN_ROOT"] = plugin_root
    env["CLAUDE_PLUGIN_ROOT"] = plugin_root
    env["HARNESS_HOOK_HOST"] = entry["_host"]
    return env


def run_handler(entry: dict, raw: str, deadline: float | None = None) -> tuple[int, str, str]:
    """子を 1 個実行し (終了コード, stdout, stderr) を返す。

    deadline (time.monotonic() の値) があれば、子の timeout を残り時間以下に
    縮め、残りが足りなければ起動せずに非ブロック失敗として返す。
    """
    command = entry["command"]
    env = handler_env(entry)
    if entry.get("async"):
        # async handler の結果は判定に使えない。待たずに投げ、失敗も判定に混ぜない。
        subprocess.Popen(  # noqa: S602 - command は registry 由来 (repo 所有)
            command, shell=True, cwd=str(REPO_ROOT), env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return 0, "", ""
    timeout = float(entry.get("timeout") or 30)
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= MIN_CHILD_SECONDS:
            return 1, "", f"hook-router: deadline skip {entry['id']} (残り {max(remaining, 0):.2f}s)\n"
        timeout = min(timeout, remaining)
    try:
        proc = subprocess.run(  # noqa: S602 - 同上
            command, shell=True, cwd=str(REPO_ROOT), env=env,
            input=raw, text=True, capture_output=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        # timeout を成功扱いにすると guard が沈黙する。非ブロック失敗として上げる。
        return 1, "", f"hook-router: timeout {entry['id']} ({timeout:.2f}s)\n"
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def combine_verdicts(codes: list[int]) -> int:
    """複数 handler の終了コードを router 1 個の verdict へ畳み込む。

    規則は「どの guard も単独で拒否権を持つ」。多数決にすると、guard を 1 個
    足すだけで既存の拒否が薄まるため、guard の追加が安全性を下げる方向に働く。

    ブロック (2) > 非ブロック失敗 (それ以外の非零) > 許可 (0) の順で優先する。
    失敗を 0 に丸めないのは、guard が壊れているのに緑に見える状態を作らない
    ため (registry が読めないときに 1 を返すのと同じ理由)。
    """
    if BLOCK in codes:
        return BLOCK
    if any(code != 0 for code in codes):
        return 1
    return 0


def main(argv=None) -> int:
    started = time.monotonic()
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", required=True)
    parser.add_argument("--host", default="auto", choices=["auto", "claude", "codex"])
    parser.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    host = detect_host() if args.host == "auto" else args.host
    registry = load_registry(Path(args.registry))
    payload, raw = read_payload()
    selected = select(registry, args.event, host, payload)
    skipped: list[tuple[str, str]] = []
    if host == "codex" and selected:
        selected, skipped, notes = codex_plugin_skips(selected, payload)
        for note in notes:
            print(note, file=sys.stderr)
    for entry in selected:
        entry["_host"] = host

    if args.dry_run:
        for entry_id, reason in skipped:
            print(f"hook-router: skip {entry_id}: {reason}", file=sys.stderr)
        print(json.dumps({"host": host, "event": args.event,
                          "selected": [e["id"] for e in selected],
                          "skipped": [entry_id for entry_id, _ in skipped]}, ensure_ascii=False))
        return 0

    budget = DEADLINE_BUDGET_SECONDS.get((host, args.event))
    deadline = started + budget if budget is not None else None
    plain_is_context = args.event in PLAIN_CONTEXT_EVENTS.get(host, frozenset())
    codes: list[int] = []
    outputs: list[tuple[str, object]] = []
    failed: list[str] = []
    blockers_without_reason: list[str] = []
    for entry in selected:
        if entry.get("async"):
            continue
        code, out, err = run_handler(entry, raw, deadline)
        codes.append(code)
        if err:
            sys.stderr.write(err if err.endswith("\n") else err + "\n")
        if code == BLOCK and not err.strip():
            blockers_without_reason.append(entry["id"])
        if code != 0:
            # ホストは非零終了の hook の stdout を読まない。router もそれに合わせる。
            if code != BLOCK:
                failed.append(entry["id"])
            continue
        kind, value = classify_stdout(out)
        if kind == "json" or (kind == "plain" and plain_is_context):
            outputs.append((entry["id"], value))
        elif kind in ("plain", "invalid"):
            why = (f"平文 stdout は {host} の {args.event} では文脈にならない" if kind == "plain"
                   else "stdout が JSON object として読めない")
            body = out if out.endswith("\n") else out + "\n"
            sys.stderr.write(f"hook-router: {entry['id']} の{why}ので stderr へ回す\n{body}")
    for entry in selected:
        if entry.get("async"):
            run_handler(entry, raw)

    verdict = combine_verdicts(codes)
    if verdict == BLOCK:
        # 終了コード 2 のとき、ホストは stdout を読まず stderr を理由として使う。
        if blockers_without_reason:
            print("hook-router: blocked by " + ", ".join(blockers_without_reason), file=sys.stderr)
        return BLOCK

    output = merge_outputs(args.event, outputs)
    if host == "codex" and isinstance(output, dict):
        output, dropped = codex_sanitize(args.event, output)
        if dropped:
            print(f"hook-router: Codex の {args.event} が受け付けない field を落とした: "
                  + ", ".join(dropped), file=sys.stderr)
    if verdict == 1 and output:
        # 非零で返すとホストは stdout を読まず、ほかの子の deny や文脈が消える。
        # 失敗は systemMessage と stderr で知らせ、出力が届くよう 0 で返す。
        message = "hook-router: handler failed: " + ", ".join(failed)
        print(message, file=sys.stderr)
        output = _with_failure_message(args.event, output, message)
        verdict = 0
    if isinstance(output, str):
        sys.stdout.write(output)
    elif output:
        sys.stdout.write(json.dumps(output, ensure_ascii=False) + "\n")
    return verdict


if __name__ == "__main__":
    raise SystemExit(main())
