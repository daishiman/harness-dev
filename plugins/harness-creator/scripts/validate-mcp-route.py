#!/usr/bin/env python3
# /// script
# name: validate-mcp-route
# purpose: plugin を認証付き MCP (services/plugin-mcp) の経路に載せる前提を、目録を作る build (build-bundles) と同じ規則で確かめる。package-contract.json の mcp_distribution (guide・local_runtime を含む)・manifest・SKILL.md の頭書き・名前と置き場所・UTF-8・guide の例が指す skill・手元で動かす部品 (hooks.json・commands・agents) を検査し、--check-catalog のときは生成済みの目録・経路の一覧・runtime pack が手元から build が作るものと一致するかも照合する
# inputs:
#   - argv: [--repo-root PATH] (--plugin PLUGIN_DIR|--all) [--check-catalog]
#   - <plugin>/ の木の全体（読むだけ。build-bundles と同じ順と規則で歩く）
#   - plugins/harness-creator/references/codex-hook-map.json（読むだけ。hook を Codex へ写す対応表）
#   - <repo>/services/plugin-mcp/build/bundles/catalog.js・routes.json・route-rules.json、build/public/_runtime/<slug>/<sha256>.pack、runtime/runtime.py（--check-catalog のときだけ読む。services/plugin-mcp が無い repo では目録の照合を n/a にする）
# outputs:
#   - stdout: plugin ごとの判定 JSON（route・checks・warnings）、--all のとき manifest が無くて読まない dir (skipped)、全体の status
#   - exit: 0=すべて満たす（n/a を含む） / 1=規則の違反がある / 2=引数の誤り / 3=repo-root・plugin・目録・対応表を読めない (route-rules.json が無い・この写しと違う、目録に skippedPlugins が無い、も 3)
# contexts: [C, E]
# network: false
# write-scope: none
# dependencies: []
# requires-python: ">=3.10"
# ///
"""MCP の経路 (G4) の検査。

package-contract の形は schema、判定の規則は mcp-route.ts の実装、mcp-route-cases.json は TS と Python が
共有する例の表、validate-mcp-route.py は同じ表に従う写し。
- schema: plugins/harness-creator/skills/ref-pkg-contract/schemas/package-contract.schema.json
- 実装: services/plugin-mcp/scripts/mcp-route.ts (contract・名前・hook)、build-bundles.ts (歩き方と振り分け)、
  runtime-tar.ts (pack に入れるファイルと、読み飛ばす名前)、frontmatter.ts (頭書きの読み方)、
  src/route-table.ts (部品の種類ごとの届け方の表)
- 規則の定数: build が build/bundles/route-rules.json に書き出す (scripts/route-rules.ts)。--check-catalog は
  この写しの定数と照らし、違えば exit 3 で止める
- 例の表: services/plugin-mcp/scripts/mcp-route-cases.json (tests/test_validate_mcp_route.py と
  services/plugin-mcp/test/scripts/ の試験が同じ表を流す)
経路の考え方の説明は skills/ref-pkg-contract/SKILL.md の「MCP の経路」が正本。

検査:
  MR-001 contract の mcp_distribution の形 (無ければ included)
  MR-002 manifest の name (= plugin のフォルダ名)・description・version
  MR-003 SKILL.md の頭書き。build が止まる書き方 (YAML として読めない・「key: 値」でない・user-invocable の綴りの
         違いと bool でない値) と、name (= skill のフォルダ名) と description。この写しが読み切らない書き方
         (tag・flow など) は止めずに warnings に書き、照合を build に任せる
  MR-004 名前と置き場所。plugin の slug・skill の id が名前の規則 (英小文字・数字・-、64 字まで、skill は予約名
         _plugin・_agents・_commands でない) に合い、skills/<id>/ にはどれも SKILL.md があり、skills/ の直下に
         ファイルを置かず、プラグイン直下の dir が build の表にあり、_plugin-mcp を使わず、symlink がプラグインの中を指す。
         slug は excluded の plugin でも確かめる (build はすべての plugin の slug を見てから contract を読む)
  MR-005 本文になるファイル・agents と commands の .md・hooks/hooks.json が UTF-8 で読める
         (Node は読めない byte を黙って置き換えるため)
  MR-006 (--check-catalog) 目録 (catalog.js)・経路の一覧 (routes.json)・runtime pack (.pack) が、手元から build が
         作るものと一致する: 版・skill の一覧と name・description・user-invocable・本文のファイルの字数と sha256・guide・localRuntime・
         agents (skills/*/agents を含む) と commands の path と sha256・hooks と codexUnreachable・TS に移した script の
         sourceSha256・ファイルごとの経路 (routes の件数と byVia、routes.json の行)・runtime pack の有無と中身
         (sha256・bytes・files・needs・setup・tar の各ファイルの mode と sha256・manifest.json)。
         excluded なら目録に無く、目録の skippedPlugins に slug と contract の reason がある。included なら skippedPlugins に
         無い。MR-003 の build が止まる書き方・MR-004・MR-007・MR-008 に違反がある (build が目録を作れない) なら n/a
  MR-007 contract の guide の例が指す skill が実在し、利用者が呼べる (頭書きの user-invocable が false
         でない)。guide が無ければ pass にして、skill の説明から作った例が出ることを warnings に書く
  MR-008 手元で動かす部品。agents/・skills/<id>/agents/・commands/ には .md だけを置き (skills/<id>/agents/openai.yaml は
         Codex の skill metadata なので読み飛ばす)、名前が規則に合い、頭書きの
         name (書いたとき) がファイル名と同じ。agent の名前は 1 か所だけ。command の名前はどの skill の id とも
         重ならない (user-invocable によらない)。command の本文が MCP の prompt の予算に収まる。hooks/hooks.json は
         normalizeHooks の規則で読める (local_runtime が off でも確かめる)。pack なら dependencies を持つ package.json の
         隣に lockfile がある。agent・command の description が無いことと、Codex に写せない hook は warnings に書く
excluded の plugin は MCP に載らないので、MR-002〜MR-008 の載せる前提は n/a にする (MR-004 の slug と、
MR-006 の「目録に無く、skippedPlugins に理由がある」だけは確かめる)。
--all は plugins/ の下で manifest が無い dir (dot で始まる名前は除く) を skipped に並べる。build も読まず、目録の
skippedPlugins に残す。--check-catalog のとき、skippedPlugins に無ければ fail にする (黙って読み飛ばさない)。

写していない規則: 本文が指す path を解く処理 (extractPathRefs・unresolvedRefs) は Python に写さず、目録の
routes.unresolvedRefs と routes.json の件数が合うことだけを見る。どの script を TS に移したか (src/scripts/ported.ts)
は目録の scripts から読む。
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import posixpath
import re
import stat
import subprocess
import sys
import tarfile
from pathlib import Path

REASON_MAX = 200
SUMMARY_MAX = 200
PROMPT_MAX = 300
EXAMPLES_MAX = 6
# skill のフォルダ名。mcp-route.ts の SKILL_ID_RE と同じ字面で、必ず fullmatch で使う (re の $ は末尾の改行の前でも合うため)。
SKILL_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
# JS の String.prototype.trim が両端から落とす字 (WhiteSpace と LineTerminator。JS の正規表現の \s も同じ範囲)。
# Python の str.strip() と違い、U+001C〜U+001F・U+0085 は落とさず、U+FEFF は落とす。
JS_TRIM_CHARS = (
    "\t\n\v\f\r \u00a0\u1680" + "".join(map(chr, range(0x2000, 0x200B))) + "\u2028\u2029\u202f\u205f\u3000\ufeff"
)
_JS_SPACE = f"[{re.escape(JS_TRIM_CHARS)}]"
# 入れてはいけない字。schema の pattern と mcp-route.ts の FORBIDDEN と同じ範囲。
FORBIDDEN_RE = re.compile(r"[\u0000-\u001f\u007f-\u009f\u2028\u2029\ufeff]")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
SERVICE_REL = Path("services") / "plugin-mcp"
BUILD_CMD = "pnpm -C services/plugin-mcp bundles"
# 目録が手元と違うときの直し方 (MR-006 の文の最後に 1 回だけ付ける)。
REBUILD_HINT = f"{BUILD_CMD} を流し直してください"
CODEX_HOOK_MAP = Path(__file__).resolve().parents[1] / "references" / "codex-hook-map.json"

# --- build の規則の写し。正本は括弧の file。build が build/bundles/route-rules.json に書き出し (scripts/route-rules.ts)、
#     route_rules_problems がこの写しと照らす (--check-catalog は違えば exit 3。tests も同じ JSON を読む) ---
# 部品の種類ごとの届け方 (src/route-table.ts の ROUTE_TABLE。画面に出す名前と keptAfterRevoke は写さない)
ROUTE_TABLE = (
    {"kind": "text", "plugin_level_dir": None, "anyDepthDir": None, "via": "body", "inBody": True, "inPack": True},
    {"kind": "agent", "plugin_level_dir": "agents", "anyDepthDir": None, "via": "agent", "inBody": False, "inPack": True},
    {"kind": "command", "plugin_level_dir": "commands", "anyDepthDir": None, "via": "prompt", "inBody": False, "inPack": True},
    {"kind": "hook", "plugin_level_dir": "hooks", "anyDepthDir": None, "via": None, "inBody": False, "inPack": True},
    {"kind": "script", "plugin_level_dir": None, "anyDepthDir": None, "via": None, "inBody": False, "inPack": True},
    {"kind": "test", "plugin_level_dir": None, "anyDepthDir": "tests", "via": "none", "inBody": False, "inPack": False},
    {"kind": "binary", "plugin_level_dir": None, "anyDepthDir": None, "via": None, "inBody": False, "inPack": True},
    {"kind": "other", "plugin_level_dir": None, "anyDepthDir": None, "via": None, "inBody": False, "inPack": "some"},
)
ROUTE_ROW_KEYS = ("kind", "plugin_level_dir", "anyDepthDir", "via", "inBody", "inPack")
# local_runtime の mode (src/catalog.ts の CatalogLocalRuntime。読む処理は _read_local_runtime)
LOCAL_RUNTIME_MODES = ("pack", "off")
# 名前 (mcp-route.ts の NAME_MAX・RESERVED_SKILL_NAMES・nameError。束の名前は src/catalog.ts)
NAME_MAX = 64
PLUGIN_BUNDLE = "_plugin"
AGENTS_BUNDLE = "_agents"
COMMANDS_BUNDLE = "_commands"
RESERVED_SKILL_NAMES = (PLUGIN_BUNDLE, AGENTS_BUNDLE, COMMANDS_BUNDLE)
NAME_LABEL = {
    "plugin": "plugin の slug (フォルダ名)",
    "skill": "skill の id (フォルダ名)",
    "agent": "agent の名前 (ファイル名)",
    "command": "command の名前 (ファイル名)",
}
# skills/<id>/agents/ に置ける agent でない 1 ファイル (mcp-route.ts の SKILL_AGENTS_METADATA・isSkillAgentsMetadata)。
# Codex の skill metadata で、agent の一覧には載せない (本文として skill の束に入る)
SKILL_AGENTS_METADATA = "openai.yaml"
_SKILL_AGENTS_DIR_RE = re.compile(r"skills/[^/]+/agents")
# 歩き方と pack (runtime-tar.ts)
PACK_META_DIR = "_plugin-mcp"
TEST_DIRS = frozenset(r["anyDepthDir"] for r in ROUTE_TABLE if r["anyDepthDir"] and r["kind"] == "test")
GENERATED_DIRS = frozenset({"__pycache__", "node_modules", ".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache"})
GENERATED_FILES = frozenset({".DS_Store", "Thumbs.db"})
PACK_SKIP_DIRS = frozenset(r["anyDepthDir"] for r in ROUTE_TABLE if r["anyDepthDir"] and r["inPack"] is False) | GENERATED_DIRS
PACK_KEEP_TOP_DOT = frozenset({".claude-plugin", ".codex-plugin"})
DOT_TEMPLATE_RE = re.compile(r"\.[^/]*\.example(?:\.[A-Za-z0-9]+)?")  # fullmatch で使う
UNSUPPORTED_COMPONENTS = {
    ".mcp.json": "MCP server の設定",
    ".lsp.json": "LSP server の設定",
    "settings.json": "plugin の既定の settings",
    "output-styles": "output style",
    "bin": "PATH に足す実行ファイル",
}
# script の拡張子 → 手元に要るコマンド。CODE_EXT と hook の command の読み方も、この表から作る。
NEEDS_BY_EXT = {".py": "python3", ".sh": "bash", ".js": "node", ".mjs": "node", ".cjs": "node", ".ts": "node",
                ".rb": "ruby", ".pl": "perl"}
COMMAND_ALIASES = {"python": "python3", "sh": "bash"}
CODE_EXT = frozenset(NEEDS_BY_EXT)
HOOK_COMMANDS = tuple(sorted({*NEEDS_BY_EXT.values(), *COMMAND_ALIASES}, key=lambda c: (-len(c), c)))  # 長い順、同じ長さなら名前順
_HOOK_HEAD_RE = re.compile(rf"{_JS_SPACE}*({'|'.join(HOOK_COMMANDS)})\b", re.ASCII)
_HOOK_DIRECT_RE = re.compile(rf"\.({'|'.join(e[1:] for e in NEEDS_BY_EXT)})[\"']?(?:{_JS_SPACE}|\Z)")
# 振り分け (scripts/route-rules.ts)
TEXT_EXT = frozenset({
    ".md", ".json", ".yaml", ".yml", ".txt", ".toml", ".csv", ".html", ".css", ".svg", ".jsonl",
    ".tmpl", ".template", ".j2", ".xml", ".mmd", ".patch", ".ini", ".example",
})
SKIP_DIRS = frozenset({"vendor"})
# プラグイン直下の部品の dir → (kind, via)。via が None なら、pack に入れたかで pack か none になる。
PLUGIN_LEVEL_EXCLUDED = {r["plugin_level_dir"]: (r["kind"], r["via"]) for r in ROUTE_TABLE if r["plugin_level_dir"]}
PLUGIN_TOP_DIRS = frozenset({
    "skills", *PLUGIN_LEVEL_EXCLUDED, "scripts", "references", "schemas", "assets", "knowledge", "examples",
    "prompts", "lib", "docs", "config", "templates", "reference", "genomes", "fixtures", "codex", "lessons-learned", "eval-log",
})
ROUTE_VIAS = ("body", "run_script", "prompt", "agent", "pack", "none")  # src/catalog.ts
NPM_LIFECYCLE = ("preinstall", "install", "postinstall", "preprepare", "prepare", "postprepare")
NPM_LOCKFILES = ("package-lock.json", "npm-shrinkwrap.json")
# 1 回の応答の予算 (src/mcp/budget.ts)
RESPONSE_MAX_TOKENS = 10_000
RESPONSE_MAX_CHARS = 49_999
RESERVE_TOKENS = 600
RESERVE_CHARS = 3_000
COMMAND_ARGUMENTS_BUDGET = 2_000
# hook (mcp-route.ts)
CLAUDE_HOOK_EVENTS = (
    "SessionStart", "Setup", "InstructionsLoaded", "UserPromptSubmit", "UserPromptExpansion", "MessageDisplay",
    "PreToolUse", "PermissionRequest", "PostToolUse", "PostToolUseFailure", "PostToolBatch", "PermissionDenied",
    "Notification", "SubagentStart", "SubagentStop", "TaskCreated", "TaskCompleted", "Stop", "StopFailure",
    "TeammateIdle", "ConfigChange", "CwdChanged", "DirectoryAdded", "FileChanged", "WorktreeCreate", "WorktreeRemove",
    "PreCompact", "PostCompact", "PreModelSwitch", "PostModelSwitch", "SessionEnd", "Elicitation", "ElicitationResult",
)
HOOK_HANDLER_KEYS = ("type", "command", "timeout", "async", "asyncRewake", "statusMessage", "if", "onFailure")
HOOK_REJECTED_KEYS = {
    "args": "args (sh を通さない形) は、runtime.py が command を包めないので使えません。command の 1 つの文字列にしてください",
    "shell": "shell は、runtime.py が sh で包むので使えません",
    "once": "once は skill の frontmatter の hook だけの field です。hooks/hooks.json には書けません",
}
CLAUDE_HANDLER_FIELDS = ("timeout", "async", "asyncRewake", "statusMessage", "if", "onFailure")
CODEX_MAP_KEYS = ("description", "sources", "rules", "codexEvents", "toolScopedEvents", "toolMap", "matcherAliases",
                  "eventTimeoutMaxSeconds", "codexHandlerFields")
MATCH_ALL = frozenset({"", ".*"})
LOCAL_ROOT_RE = re.compile(r"\$\{?(?:CLAUDE_PLUGIN_ROOT|CLAUDE_SKILL_DIR|PLUGIN_ROOT)\b", re.ASCII)
HOOK_ENV_RE = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)")


class McpRouteError(Exception):
    """contract・hooks.json・名前が規則に合わない (build が止まる)。"""


class InputError(Exception):
    """repo-root・plugin・目録・対応表を読めない (exit 3)。"""


# --- JS とそろえる小さな道具 ---------------------------------------------------------------

def _js_key(s: str) -> bytes:
    """JS の Array.prototype.sort (既定) と同じ、UTF-16 の単位の順に並べる鍵。"""
    return s.encode("utf-16-be", "surrogatepass")


def _js_length(text: str) -> int:
    """JS の String.prototype.length (UTF-16 の単位の数)。目録の chars はこの数え方。"""
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


_ARRAY_INDEX_RE = re.compile(r"0|[1-9][0-9]*")


def _js_keys(obj: dict) -> list[str]:
    """Object.keys と同じ順 (配列の添字に読めるキーが先に数の順、残りは書いた順)。"""
    index = sorted((k for k in obj if _ARRAY_INDEX_RE.fullmatch(k) and int(k) < 2**32 - 1), key=int)
    taken = set(index)
    return index + [k for k in obj if k not in taken]


def _reject_constant(name: str):
    raise ValueError(f"JSON に無い値です: {name}")


def _loads_js(text: str):
    """JSON.parse と同じ範囲で読む (NaN・Infinity は通さない)。読めなければ ValueError か RecursionError。"""
    return json.loads(text, parse_constant=_reject_constant)


def _is_number(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _positive_finite(v: object) -> bool:
    """typeof v === "number" && Number.isFinite(v) && v > 0 と同じ。"""
    if not _is_number(v):
        return False
    try:
        f = float(v)
    except OverflowError:  # JS では Infinity になる桁の整数
        return False
    return math.isfinite(f) and f > 0


def _is_str_list(v: object) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _js_extname(rel: str) -> str:
    """Node の path.extname と同じ (名前の先頭の . は拡張子にしない)。"""
    base = rel.rsplit("/", 1)[-1]
    i = base.rfind(".")
    if i <= 0 or base == "..":
        return ""
    return base[i:]


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _text_sha256(text: str) -> str:
    """目録の sha256 (Node が utf8 で読んだ文を、utf8 に戻して数える)。"""
    return _sha256(text.encode("utf-8", "surrogatepass"))


def _decode(data: bytes) -> tuple[str, bool]:
    """Node の toString("utf8") と同じく読めない byte を置き換えた文と、厳密に UTF-8 として読めたか。"""
    try:
        return data.decode("utf-8"), True
    except UnicodeDecodeError:
        return data.decode("utf-8", errors="replace"), False


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _shown(keys: list[str], limit: int = 5) -> str:
    return ", ".join(keys[:limit]) + (f" ほか {len(keys) - limit} 件" if len(keys) > limit else "")


def _keyed_diff(label: str, expected: dict, actual: dict) -> str | None:
    """名前 (path) で引いた 2 つの表の違いを 1 文にする。並び (localeCompare) には頼らない。"""
    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    changed = sorted(k for k in expected.keys() & actual.keys() if expected[k] != actual[k])
    if not (missing or extra or changed):
        return None
    out = f"目録の {label} が手元と違う"
    for what, keys in (("足りない", missing), ("余分", extra), ("中身が違う", changed)):
        if keys:
            out += f" ({what}: {_shown(keys)})"
    return out


# --- contract (mcp-route.ts の readMcpRoute とその部品) --------------------------------------

def line_error(value: object, name: str, max_len: int, what: str) -> str | None:
    """1 行の文 (reason・guide の summary と prompt) が規則に合わなければ、直し方を言う文を返す。合えば None。

    mcp-route.ts の lineError と同じ順で判定し、同じ文を返す。name は文の頭に出す場所、what は空のときに
    「何を書くか」として出す語。
    """
    if not isinstance(value, str):
        return f"{name} は文字列にしてください"
    # len は code point で数える (schema の maxLength・TS の [...value] と同じ)。空白かどうかは JS の \s
    # (= trim が落とす字) で決める。U+0085・U+FEFF などは結論が FORBIDDEN でも止まるが、文も TS とそろえる。
    if len(value) == 0 or not value.strip(JS_TRIM_CHARS):
        return f"{name} に、{what}を書いてください"
    if len(value) > max_len:
        return f"{name} は {max_len} 字までにしてください"
    if FORBIDDEN_RE.search(value):
        return f"{name} に改行・タブなどの制御文字を入れないでください (1 行で書きます)"
    return None


def reason_error(reason: object) -> str | None:
    """理由の文が規則に合わなければ、直し方を言う文を返す。合えば None。"""
    return line_error(reason, "reason", REASON_MAX, "外す理由")


def _unknown_keys(obj: dict, known: tuple[str, ...]) -> list[str]:
    """知らないキーを、JS の Array.prototype.sort と同じ UTF-16 の単位の順に並べる (文を TS とそろえる)。"""
    return sorted((k for k in obj if k not in known), key=_js_key)


def _read_guide(g: object, slug: str) -> dict:
    """guide の形を確かめて、知っているキーだけを写して返す。mcp-route.ts の readGuide と同じ。"""
    at = f"{slug}: mcp_distribution.guide"
    if not isinstance(g, dict):
        raise McpRouteError(f"{at} は object にしてください")
    unknown = _unknown_keys(g, ("summary", "examples"))
    if unknown:
        raise McpRouteError(f"{at} に知らないキーがあります: {', '.join(unknown)}")
    guide: dict = {"examples": []}
    if "summary" in g:
        problem = line_error(g["summary"], "summary", SUMMARY_MAX, "何ができるか")
        if problem:
            raise McpRouteError(f"{at}.{problem}")
        guide["summary"] = g["summary"]
    examples = g.get("examples")
    if not isinstance(examples, list) or not 1 <= len(examples) <= EXAMPLES_MAX:
        raise McpRouteError(f"{at}.examples は 1〜{EXAMPLES_MAX} 件の配列にしてください")
    for i, e in enumerate(examples):
        ex = f"{at}.examples[{i}]"
        if not isinstance(e, dict):
            raise McpRouteError(f"{ex} は object にしてください")
        extra = _unknown_keys(e, ("prompt", "skill"))
        if extra:
            raise McpRouteError(f"{ex} に知らないキーがあります: {', '.join(extra)}")
        problem = line_error(e.get("prompt"), "prompt", PROMPT_MAX, "利用者が打つ頼み方")
        if problem:
            raise McpRouteError(f"{ex}.{problem}")
        item = {"prompt": e["prompt"]}
        if "skill" in e:
            if not isinstance(e["skill"], str) or not SKILL_ID_RE.fullmatch(e["skill"]):
                raise McpRouteError(f"{ex}.skill は skill のフォルダ名 (英小文字・数字・-) にしてください")
            item["skill"] = e["skill"]
        guide["examples"].append(item)
    return guide


def _read_local_runtime(v: object, slug: str) -> dict:
    """local_runtime の形を確かめて、知っているキーだけを写して返す。mcp-route.ts の readLocalRuntime と同じ。

    pack は hook と手元の script を runtime pack に入れて、権限のある人にだけ prepare_runtime から渡す。
    off は配らない (理由が要る)。
    """
    at = f"{slug}: mcp_distribution.local_runtime"
    if not isinstance(v, dict):
        raise McpRouteError(f"{at} は object にしてください")
    unknown = _unknown_keys(v, ("mode", "reason"))
    if unknown:
        raise McpRouteError(f"{at} に知らないキーがあります: {', '.join(unknown)}")
    mode = v.get("mode")
    if mode == "pack":
        if "reason" in v:
            raise McpRouteError(f"{at}.reason は mode が off のときだけ書きます (pack は配るので、理由は要りません)")
        return {"mode": "pack"}
    if mode == "off":
        problem = line_error(v.get("reason"), "reason", REASON_MAX, "手元で動かす部品を配らない理由")
        if problem:
            raise McpRouteError(f"{at}.{problem}")
        return {"mode": "off", "reason": v["reason"]}
    raise McpRouteError(f'{at}.mode は "pack" か "off" にしてください')


def effective_local_runtime(route: dict) -> dict | None:
    """contract に書いた local_runtime の実効値。書いていなければ pack。excluded なら None (MCP に載らない)。"""
    if route.get("route") != "included":
        return None
    return route.get("local_runtime", {"mode": "pack"})


def read_mcp_route(text: str | None, slug: str) -> dict:
    """contract の文 (無ければ None) から、MCP の経路を決める。mcp-route.ts の readMcpRoute と同じ。

    included のとき、contract に書いたキー (guide・local_runtime) だけを返す dict に持たせる
    (目録の照合で「contract に書いたか」を見分けるため)。
    """
    if text is None:
        return {"route": "included"}
    try:
        parsed = json.loads(text)
    except (ValueError, RecursionError):
        raise McpRouteError(f"{slug}: package-contract.json を JSON として読めません") from None
    if not isinstance(parsed, dict):
        raise McpRouteError(f"{slug}: package-contract.json の最上位は object にしてください")
    if "mcp_distribution" not in parsed:
        return {"route": "included"}
    md = parsed["mcp_distribution"]
    if not isinstance(md, dict):
        raise McpRouteError(f"{slug}: mcp_distribution は object にしてください")
    unknown = _unknown_keys(md, ("route", "reason", "guide", "local_runtime"))
    if unknown:
        raise McpRouteError(f"{slug}: mcp_distribution に知らないキーがあります: {', '.join(unknown)}")
    route = md.get("route")
    if not isinstance(route, str) or route not in ("included", "excluded"):
        raise McpRouteError(f'{slug}: mcp_distribution.route は "included" か "excluded" にしてください')
    # included でも reason を書いてよい (schema と同じ)。書いたなら同じ規則で検査する。
    if route == "excluded" or "reason" in md:
        problem = reason_error(md.get("reason"))
        if problem:
            raise McpRouteError(f"{slug}: mcp_distribution.{problem}")
    if route == "excluded":
        if "guide" in md:
            raise McpRouteError(
                f"{slug}: mcp_distribution.guide は route が excluded のときは書けません (MCP に載らないので、使い方を出す先がありません)"
            )
        if "local_runtime" in md:
            raise McpRouteError(
                f"{slug}: mcp_distribution.local_runtime は route が excluded のときは書けません (MCP に載らないので、手元の部品を渡す入口がありません)"
            )
        return {"route": "excluded", "reason": md["reason"]}
    # 書かなかったキーは、返す値にも持たせない (目録の照合で「contract に書いたか」を見分けるため)。
    out: dict = {"route": "included"}
    if "guide" in md:
        out["guide"] = _read_guide(md["guide"], slug)
    if "local_runtime" in md:
        out["local_runtime"] = _read_local_runtime(md["local_runtime"], slug)
    return out


# --- 名前 (mcp-route.ts の nameError・promptCollisions) ---------------------------------------

def name_error(kind: str, name: str) -> str | None:
    """名前が規則に合わなければ、直し方を言う文を返す。合えば None。"""
    label = NAME_LABEL[kind]
    if kind == "skill" and name in RESERVED_SKILL_NAMES:
        return f"{label} {name} は予約済みです ({'・'.join(RESERVED_SKILL_NAMES)} は束の名前に使います)"
    if not SKILL_ID_RE.fullmatch(name):
        return f"{label} {name} は英小文字・数字・- にしてください (先頭は英小文字か数字)"
    if len(name) > NAME_MAX:
        return f"{label} {name} は {NAME_MAX} 字までにしてください"
    return None


def prompt_collisions(skill_ids: list[str], command_names: list[str]) -> list[str]:
    """command と skill で、MCP の prompt 名がぶつかる名前 (名前順)。user-invocable が false の skill も比べる。"""
    skills = set(skill_ids)
    return sorted({n for n in command_names if n in skills}, key=_js_key)


# --- hook (mcp-route.ts の normalizeHooks・readCodexHookMap・codexHookSettings ほか) ----------

HOOKS_FILE = "hooks/hooks.json"
CODEX_MANIFEST = ".codex-plugin/plugin.json"


def normalize_hooks(text: str, slug: str, file: str = HOOKS_FILE) -> list[dict]:
    """hooks/hooks.json の文を、平らな hook の一覧 (書いた順) にする。形が崩れていたら McpRouteError。

    file は文に出すファイルの名前 (Codex の manifest が別のファイルを指すときに、そのファイルを読む)。
    """
    def bad(what: str) -> McpRouteError:
        return McpRouteError(f"{slug}: {file} の{what}")

    try:
        doc = _loads_js(text)
    except (ValueError, RecursionError):
        raise bad("中身を JSON として読めません") from None
    if not isinstance(doc, dict) or not isinstance(doc.get("hooks"), dict):
        raise bad("最上位に hooks の object が要ります")
    top_extra = _unknown_keys(doc, ("hooks", "description"))
    if top_extra:
        raise bad(f"最上位に知らないキーがあります: {', '.join(top_extra)}")
    if "description" in doc and not isinstance(doc["description"], str):
        raise bad("description は文字列にしてください")
    out: list[dict] = []
    events = doc["hooks"]
    for event in _js_keys(events):
        groups = events[event]
        if event not in CLAUDE_HOOK_EVENTS:
            raise bad(f"event {event} は Claude Code の hook の event ではありません (綴りを確かめてください)")
        if not isinstance(groups, list) or not groups:
            raise bad(f"{event} は 1 件以上の配列にしてください")
        for gi, g in enumerate(groups):
            at = f"{event}[{gi}]"
            if not isinstance(g, dict):
                raise bad(f"{at} は object にしてください")
            g_extra = _unknown_keys(g, ("matcher", "hooks"))
            if g_extra:
                raise bad(f"{at} に知らないキーがあります: {', '.join(g_extra)} (書けるのは matcher と hooks)")
            if "matcher" in g and not isinstance(g["matcher"], str):
                raise bad(f"{at}.matcher は文字列にしてください")
            if not isinstance(g.get("hooks"), list) or not g["hooks"]:
                raise bad(f"{at}.hooks は 1 件以上の配列にしてください")
            for hi, h in enumerate(g["hooks"]):
                hat = f"{at}.hooks[{hi}]"
                if not isinstance(h, dict):
                    raise bad(f"{hat} は object にしてください")
                for k in sorted(h, key=_js_key):
                    if k in HOOK_REJECTED_KEYS:
                        raise bad(f"{hat}: {HOOK_REJECTED_KEYS[k]}")
                extra = _unknown_keys(h, HOOK_HANDLER_KEYS)
                if extra:
                    raise bad(f"{hat} に知らないキーがあります: {', '.join(extra)}")
                if h.get("type") != "command" or not isinstance(h.get("type"), str):
                    raise bad(
                        f'{hat}.type は "command" にしてください (http・mcp_tool・prompt・agent は、runtime.py が印を付けて包めないので手元に写せません)'
                    )
                command = h.get("command")
                if not isinstance(command, str) or command.strip(JS_TRIM_CHARS) == "":
                    raise bad(f"{hat}.command に実行する command を書いてください")
                hook: dict = {"event": event, "matcher": g["matcher"] if isinstance(g.get("matcher"), str) else "",
                              "command": command}
                if "timeout" in h:
                    if not _positive_finite(h["timeout"]):
                        raise bad(f"{hat}.timeout は正の秒数 (数値。例: 30) にしてください")
                    hook["timeout"] = h["timeout"]
                for k in ("async", "asyncRewake"):
                    if k in h:
                        if not isinstance(h[k], bool):
                            raise bad(f"{hat}.{k} は true か false にしてください")
                        hook[k] = h[k]
                for k in ("statusMessage", "if"):
                    if k in h:
                        if not isinstance(h[k], str):
                            raise bad(f"{hat}.{k} は文字列にしてください")
                        hook[k] = h[k]
                if "onFailure" in h:
                    if h["onFailure"] not in ("continue", "block") or not isinstance(h["onFailure"], str):
                        raise bad(f'{hat}.onFailure は "continue" か "block" にしてください')
                    hook["onFailure"] = h["onFailure"]
                out.append(hook)
    return out


def codex_hooks_file(manifest_text: str | None, slug: str) -> str:
    """Codex が読む hook のファイル (mcp-route.ts の codexHooksFile の写し)。

    manifest (.codex-plugin/plugin.json) が無い・hooks を書いていないなら hooks/hooks.json。"./" で始まる 1 つの
    path だけを受け、配列・inline の object・プラグインの外を指す path は McpRouteError。
    """
    if manifest_text is None:
        return HOOKS_FILE

    def bad(what: str) -> McpRouteError:
        return McpRouteError(f"{slug}: {CODEX_MANIFEST} の{what}")

    try:
        doc = _loads_js(manifest_text)
    except (ValueError, RecursionError):
        raise bad("中身を JSON として読めません") from None
    if not isinstance(doc, dict):
        raise bad("最上位は object にしてください")
    if "hooks" not in doc:
        return HOOKS_FILE
    ref = doc["hooks"]
    if not isinstance(ref, str) or not ref.startswith("./"):
        raise bad(' hooks は "./" で始まる 1 つのファイルの path にしてください (runtime pack の Codex 用の hook は 1 つのファイルから作ります)')
    parts = ref[2:].split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise bad(f" hooks ({ref}) は、プラグインの中のファイルを指してください")
    return "/".join(parts)


def _handler_of(h: dict, keep: tuple[str, ...]) -> dict:
    out = {"type": "command", "command": h["command"]}
    for k in CLAUDE_HANDLER_FIELDS:
        if k in h and k in keep:
            out[k] = h[k]
    return out


def _group_hooks(items: list[tuple[str, str, dict]]) -> dict:
    """平らな一覧を settings の形に戻す。続く同じ (event, matcher) は 1 つの group にまとめる。"""
    out: dict[str, list[dict]] = {}
    for event, matcher, handler in items:
        groups = out.setdefault(event, [])
        if groups and groups[-1].get("matcher", "") == matcher:
            groups[-1]["hooks"].append(handler)
        else:
            groups.append(({"matcher": matcher} if matcher != "" else {}) | {"hooks": [handler]})
    return out


def claude_hook_settings(hooks: list[dict]) -> dict:
    """Claude Code の settings (.claude/settings.local.json) の hooks へ写す形。"""
    return _group_hooks([(h["event"], h["matcher"], _handler_of(h, CLAUDE_HANDLER_FIELDS)) for h in hooks])


def read_codex_hook_map(text: str) -> dict:
    """対応表の文を読み、形を確かめる。崩れていたら McpRouteError。"""
    def bad(what: str) -> McpRouteError:
        return McpRouteError(f"codex-hook-map.json の{what}")

    try:
        doc = _loads_js(text)
    except (ValueError, RecursionError):
        raise bad("中身を JSON として読めません") from None
    if not isinstance(doc, dict):
        raise bad("最上位は object にしてください")
    extra = _unknown_keys(doc, CODEX_MAP_KEYS)
    if extra:
        raise bad(f"最上位に知らないキーがあります: {', '.join(extra)}")
    for k in ("codexEvents", "toolScopedEvents", "matcherAliases", "codexHandlerFields"):
        if not _is_str_list(doc.get(k)):
            raise bad(f"{k} は文字列の配列にしてください")
    tool_map = doc.get("toolMap")
    if not isinstance(tool_map, dict) or not all(_is_str_list(v) for v in tool_map.values()):
        raise bad("toolMap は「Claude の tool 名 → Codex の tool 名の配列」にしてください")
    limits = doc.get("eventTimeoutMaxSeconds")
    if not isinstance(limits, dict) or not all(_positive_finite(v) for v in limits.values()):
        raise bad("eventTimeoutMaxSeconds は「event → 正の秒数」にしてください")
    return {k: doc[k] for k in ("codexEvents", "toolScopedEvents", "toolMap", "matcherAliases",
                                "eventTimeoutMaxSeconds", "codexHandlerFields")}


def load_codex_hook_map(path: Path = CODEX_HOOK_MAP) -> dict:
    try:
        return read_codex_hook_map(path.read_bytes().decode("utf-8", errors="replace"))
    except OSError as exc:
        raise InputError(f"{path} を読めません: {exc}") from None
    except McpRouteError as exc:
        raise InputError(f"{path}: {exc}") from None


def translate_codex_matcher(matcher: str, cmap: dict) -> dict:
    """tool の event の matcher を Codex の名前へ写す。{"matcher": 写した文か None, "unreachable": 当たらない名前}。"""
    if matcher in MATCH_ALL:
        return {"matcher": matcher, "unreachable": []}
    tool_map = cmap["toolMap"]
    codex_names = {n for names in tool_map.values() for n in names}
    kept: list[str] = []
    unreachable: list[str] = []

    def keep(n: str) -> None:
        if n not in kept:
            kept.append(n)

    for raw in matcher.split("|"):
        name = raw.strip(JS_TRIM_CHARS)
        if name == "":
            continue
        mapped = tool_map.get(name)
        if name in codex_names:
            keep(name)
        elif mapped:
            for n in mapped:
                keep(n)
            if name in cmap["matcherAliases"]:
                keep(name)
        elif mapped is None and name in cmap["matcherAliases"]:
            keep(name)
        else:
            unreachable.append(name)
    return {"matcher": "|".join(kept) if kept else None, "unreachable": unreachable}


def codex_hook_of(hook: dict, cmap: dict) -> tuple[tuple[str, dict] | None, dict | None]:
    """1 つの hook を Codex へ写す。(写した (matcher, handler) か None, codexUnreachable の項か None)。

    判定の順: event が Codex に無い → Codex に無い field を使う → matcher の tool が Codex に無い。
    build-hook-registry.py (repo の .codex/hooks/registry.json) もこの関数で写す。
    """
    base = {"event": hook["event"], "matcher": hook["matcher"], "command": hook["command"]}
    if hook["event"] not in cmap["codexEvents"]:
        return None, base | {"reason": "event", "projected": False}
    fields = [f for f in CLAUDE_HANDLER_FIELDS if f in hook and f not in cmap["codexHandlerFields"]]
    if fields:
        return None, base | {"reason": "field", "fields": fields, "projected": False}
    matcher, missed = hook["matcher"], None
    if hook["event"] in cmap["toolScopedEvents"]:
        t = translate_codex_matcher(hook["matcher"], cmap)
        if t["unreachable"]:
            missed = base | {"reason": "tool", "tools": t["unreachable"], "projected": t["matcher"] is not None}
        if t["matcher"] is None:
            return None, missed
        matcher = t["matcher"]
    handler = _handler_of(hook, tuple(f for f in cmap["codexHandlerFields"] if f not in ("type", "command")))
    limit = cmap["eventTimeoutMaxSeconds"].get(hook["event"])
    if limit is not None and ("timeout" not in handler or handler["timeout"] > limit):
        handler["timeout"] = limit
    return (matcher, handler), missed


def codex_hook_settings(hooks: list[dict], cmap: dict) -> dict:
    """Codex の .codex/hooks.json の "hooks" へ写す形と、Codex で動かない (一部だけ動く) hook。"""
    items: list[tuple[str, str, dict]] = []
    unreachable: list[dict] = []
    for hook in hooks:
        projected, missed = codex_hook_of(hook, cmap)
        if missed is not None:
            unreachable.append(missed)
        if projected is not None:
            items.append((hook["event"], *projected))
    return {"settings": _group_hooks(items), "unreachable": unreachable}


def hook_env(hooks: list[dict]) -> list[str]:
    """hook の command が使う環境変数の名前 (名前順)。"""
    return sorted({m.group(1) for h in hooks for m in HOOK_ENV_RE.finditer(h["command"])})


def uses_local_root(text: str) -> bool:
    return LOCAL_ROOT_RE.search(text) is not None


# --- 歩き方・振り分け・pack (build-bundles.ts・runtime-tar.ts) -------------------------------

def pack_includes(rel: str) -> bool:
    """プラグインの根からの相対 path (file) を runtime pack に入れるか。runtime-tar.ts の packIncludes と同じ。"""
    parts = rel.split("/")
    if parts[0] in UNSUPPORTED_COMPONENTS:
        return False
    for i, part in enumerate(parts):
        if part in ("", ".", ".."):
            return False
        if part in PACK_SKIP_DIRS or part in GENERATED_FILES:
            return False
        if part.startswith("."):
            if i == len(parts) - 1:
                if not DOT_TEMPLATE_RE.fullmatch(part):
                    return False
            elif not (i == 0 and part in PACK_KEEP_TOP_DOT):
                return False
    return True


def runtime_needs(script_paths: list[str], hook_commands: list[str], extra: list[str] = ()) -> list[str]:
    """runtime pack を手元で動かすのに要る道具。runtime-tar.ts の runtimeNeeds と同じ。"""
    needs: set[str] = set()
    for p in script_paths:
        dot = p.rfind(".")
        need = NEEDS_BY_EXT.get(p[dot:].lower()) if dot >= 0 else None
        if need:
            needs.add(need)
    for c in hook_commands:
        m = _HOOK_HEAD_RE.match(c)
        head = m.group(1) if m else None
        if head == "python":
            needs.add("python3")
        elif head == "sh":
            needs.add("bash")
        elif head:
            needs.add(head)
        direct = _HOOK_DIRECT_RE.search(c)
        if direct:
            needs.add(NEEDS_BY_EXT[f".{direct.group(1)}"])
    if hook_commands:
        needs.add("python3")
    needs.update(extra)
    return sorted(needs, key=_js_key)


def git_ignored(pdir: Path) -> frozenset[str]:
    """git が無視する未追跡のファイルと dir (dir は末尾に /)。build-bundles の gitIgnored と同じ。

    手元にだけある生成物を、CI の checkout と同じく数えないため。git が無い・repo の外なら空 (何も外さない)。
    """
    try:
        r = subprocess.run(
            ["git", "-C", str(pdir), "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z", "--", "."],
            capture_output=True,
            check=False,
        )
    except OSError:
        return frozenset()
    if r.returncode != 0:
        return frozenset()
    return frozenset(os.fsdecode(p) for p in r.stdout.split(b"\0") if p)


def walk_plugin(pdir: Path, slug: str) -> tuple[list[tuple[str, bytes, bool]], list[str]]:
    """build-bundles の walk と同じ順で歩く。(rel, bytes, 実行 bit) の一覧と、build が止まる問題。"""
    root_real = os.path.realpath(pdir)
    ignored = git_ignored(pdir)
    out: list[tuple[str, bytes, bool]] = []
    problems: list[str] = []

    def inside(real: str) -> bool:
        return real == root_real or real.startswith(root_real + os.sep)

    def visit(rel: str, stack: frozenset[str]) -> None:
        full = str(pdir) if rel == "" else os.path.join(pdir, rel)
        for name in sorted(os.listdir(full), key=_js_key):
            child_rel = name if rel == "" else f"{rel}/{name}"
            if child_rel in ignored or f"{child_rel}/" in ignored:
                continue  # CI の checkout に無いもの
            if child_rel == PACK_META_DIR:
                problems.append(f"{slug}: {PACK_META_DIR} は runtime pack の予約の名前です")
                continue
            child_full = os.path.join(full, name)
            try:
                real = os.path.realpath(child_full, strict=True)
                if os.path.islink(child_full) and not inside(real):
                    problems.append(f"{slug}: {child_rel} の symlink が、プラグインの外を指しています")
                    continue
                st = os.stat(child_full)
                if stat.S_ISDIR(st.st_mode):
                    if name in GENERATED_DIRS or real in stack:
                        continue
                    visit(child_rel, stack | {real})
                elif stat.S_ISREG(st.st_mode) and name not in GENERATED_FILES:
                    out.append((child_rel, Path(child_full).read_bytes(), (st.st_mode & 0o111) != 0))
            except OSError:
                problems.append(f"{slug}: {child_rel} を読めません (壊れた symlink か、読めないファイル)")

    visit("", frozenset({root_real}))
    return out, problems


def route_kind(slug: str, rel: str, ported: frozenset[str] = frozenset()) -> tuple[str, str | None, str | None]:
    """1 ファイルの (kind, via, 束)。build-bundles の classify と同じ順で決め、build が止まる置き場所なら McpRouteError。

    via が None なら、pack に入れたかで pack か none になる。束は kind が text のときだけ (skill の id か _plugin)。
    """
    parts = rel.split("/")
    top, name, nested = parts[0], parts[-1], len(parts) > 1
    if top in UNSUPPORTED_COMPONENTS:
        return "other", "none", None
    if nested and top in PACK_KEEP_TOP_DOT:
        return "other", None, None
    for p in parts[:-1]:
        if p in TEST_DIRS:
            return "test", None, None
        if p in SKIP_DIRS or p.startswith("."):
            return "other", None, None
    if name.startswith(".") and not DOT_TEMPLATE_RE.fullmatch(name):
        return "other", "none", None
    if nested and top in PLUGIN_LEVEL_EXCLUDED:
        kind, via = PLUGIN_LEVEL_EXCLUDED[top]
        return kind, via, None
    bundle = PLUGIN_BUNDLE
    if top == "skills":
        if len(parts) == 2:
            raise McpRouteError(f"{slug}: skills/ の直下にはファイルを置けません ({rel})。skill ごとの dir に入れてください")
        problem = name_error("skill", parts[1])
        if problem:
            raise McpRouteError(f"{slug}: {problem}")
        bundle = parts[1]
    elif nested and top not in PLUGIN_TOP_DIRS:
        raise McpRouteError(
            f"{slug}: プラグイン直下の dir {top}/ は、MCP の経路の表 (build-bundles.ts の PLUGIN_TOP_DIRS) にありません。"
            "中身を本文として配ってよいなら表に足し、Claude Code の部品なら runtime-tar.ts の UNSUPPORTED_COMPONENTS に足してください"
        )
    ext = _js_extname(rel).lower()
    if ext in CODE_EXT:
        return "script", ("run_script" if rel in ported else None), None
    if "scripts" in parts[:-1]:
        return "script", None, None
    if ext not in TEXT_EXT:
        return "binary", None, None
    return "text", "body", bundle


def bundled_text_files(plugin_dir: Path) -> list[Path]:
    """build-bundles が本文 (kind text) として utf8 で読むファイル。置き場所の誤りで止まるファイルは除く。"""
    walked, _ = walk_plugin(plugin_dir, plugin_dir.name)
    out = []
    for rel, _data, _x in walked:
        try:
            if route_kind(plugin_dir.name, rel)[0] == "text":
                out.append(plugin_dir / rel)
        except McpRouteError:
            continue
    return out


# --- 頭書き (scripts/frontmatter.ts の readFrontmatter・skillHead と、build-bundles の stripFrontmatter・fmString) ---
#
# build は頭書きを yaml (npm) で読み、読めなければ止める。ここは YAML を読み切らず、頭書きで使う形 (最上位の
# 「key: 値」・引用符・| と > のブロック・続きの行・入れ子の集まり) だけを読む。
# - 止める (McpRouteError) のは、yaml が必ず止める書き方だけ。例は mcp-route-cases.json の frontmatter。
# - 写していない書き方 (tag・anchor・flow の [ ] { }・引用符で囲んだキーなど) の値は _UNREAD にし、照合を build に任せる。

_FM_RE = re.compile(r"---\r?\n([\s\S]*?)\r?\n---")  # frontmatter.ts の FRONTMATTER_RE (match で使う)
_STRIP_FM_RE = re.compile(r"---\r?\n[\s\S]*?\r?\n---[ \t]*(?:\r?\n|\Z)")
_MISSING = object()  # 頭書きにキーが無い (JS の undefined)
_UNREAD = object()  # この写しが読み切らない値 (build は読めるかもしれない)
USER_INVOCABLE_KEY = "user-invocable"
_FM_READ_HINT = "値に「: 」や記号 (` @ % - など) を含むなら、値を引用符で囲んでください"
_FM_NOT_MAP = "頭書き (先頭の --- の間) は「key: 値」の行で書いてください"
_KEY_SEP_RE = re.compile(r":(?=[ \t]|$)")
_COMMENT_RE = re.compile(r"(?:^|[ \t])#")
_UNREAD_START = "[]{}!&*|>'\"%@`,?:#"  # 字下げの後の 1 字目がこれなら、写しでは読まない (キーの頭・続きの行の頭)


class _Opaque:
    """入れ子の集まり (配列・object) の値。String(v) の代わりに文へ出す字面を持つ。"""

    def __init__(self, shown: str) -> None:
        self.shown = shown


class _FmUnread(Exception):
    """続きの行の形を写しが読み切らない (ほかのキーができるかもしれないので、頭書きの全体を読まない)。"""


class _FmBad(Exception):
    """yaml が必ず止める書き方 (行の番号と理由)。"""

    def __init__(self, no: int, why: str) -> None:
        super().__init__(f"{no} 行目: {why}")


def strip_frontmatter(text: str) -> str:
    """frontmatter を除いた本文 (command の prompt に出す文)。"""
    m = _STRIP_FM_RE.match(text)
    if not m:
        return text
    return re.sub(r"\A\r?\n", "", text[m.end():], count=1)


def _yaml_plain(raw: str):
    """YAML 1.2 の core schema で、引用符の無い 1 つの値を読む。"""
    if raw in ("", "~", "null", "Null", "NULL"):
        return None
    if raw in ("true", "True", "TRUE"):
        return True
    if raw in ("false", "False", "FALSE"):
        return False
    if re.fullmatch(r"[-+]?[0-9]+", raw):
        return int(raw)
    if re.fullmatch(r"0o[0-7]+", raw):
        return int(raw[2:], 8)
    if re.fullmatch(r"0x[0-9a-fA-F]+", raw):
        return int(raw[2:], 16)
    if re.fullmatch(r"[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?", raw):
        return float(raw)
    if re.fullmatch(r"[-+]?\.(?:inf|Inf|INF)", raw):
        return -math.inf if raw.startswith("-") else math.inf
    if re.fullmatch(r"\.(?:nan|NaN|NAN)", raw):
        return math.nan
    return raw


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _blank(line: str) -> bool:
    return not line.strip(" \t")


def _comment_line(line: str) -> bool:
    return line.lstrip(" \t").startswith("#")


def _cut_comment(s: str) -> tuple[str, bool]:
    """値の後ろの注釈 (空白の後の # から行末) を落とす。落としたかも返す。"""
    m = _COMMENT_RE.search(s)
    return (s[: m.start()].rstrip(" \t"), True) if m else (s.rstrip(" \t"), False)


def _seq_item(s: str) -> bool:
    return s.startswith("-") and (len(s) == 1 or s[1] in " \t")


def _key_split(s: str):
    """字下げを除いた行が「key: 値」なら (key, 値の字面)。key の行でなければ None、読まない形なら _UNREAD。"""
    if s[0] in _UNREAD_START or _seq_item(s):
        return _UNREAD if not _seq_item(s) else None
    m = _KEY_SEP_RE.search(s)
    if not m or _COMMENT_RE.search(s[: m.start()]):
        return None
    return s[: m.start()].rstrip(" \t"), s[m.end():].lstrip(" \t")


def _fold(pieces: list[str]) -> str:
    """続きの行をつなぐ (YAML の folding: 空行の無い改行は空白 1 つ、空行 k 個は改行 k 個)。"""
    out, blanks = pieces[0], 0
    for i, p in enumerate(pieces[1:], 1):
        if p == "" and i < len(pieces) - 1:
            blanks += 1
            continue
        out += ("\n" * blanks if blanks else " ") + p
        blanks = 0
    return out


def _fm_block(raw: str, cont: list[tuple[int, str]], base: int, no: int):
    """| と > のブロック。"""
    head = re.fullmatch(r"([|>])([+-]?)(?:[ \t]+(?:#.*)?)?", raw)
    if not head:
        if re.fullmatch(r"[|>](?:[1-9][+-]?|[+-][1-9])(?:[ \t].*)?", raw):
            return _UNREAD  # 字下げの数を書いたブロック
        raise _FmBad(no, f"ブロック ({raw[0]}) の頭の後ろに字があります")
    style, chomp = head.groups()
    body = [(n, ln) for n, ln in cont]
    first = next((k for k, (_n, ln) in enumerate(body) if not _blank(ln) and _indent(ln) > base), None)
    if first is None:
        return _UNREAD if any(not _blank(ln) and not _comment_line(ln) for _n, ln in body) else ("" if chomp != "+" else _UNREAD)
    ci = _indent(body[first][1])
    lines: list[str] = []
    for k, (n, ln) in enumerate(body):
        if _blank(ln):
            if "\t" in ln or len(ln) > ci:
                if k < first and len(ln) > ci and "\t" not in ln:
                    raise _FmBad(n, "ブロックの頭の空行が、最初の行より深く字下げされています")
                return _UNREAD
            lines.append("")
            continue
        ind = _indent(ln)
        if ind >= ci:
            if style == ">" and ln[ci] in " \t":
                return _UNREAD  # > の中の深い字下げ (改行を残す行)
            lines.append(ln[ci:])
            continue
        if ind > base and not _comment_line(ln):
            raise _FmBad(n, "ブロックの行の字下げが、最初の行より浅くなっています")
        # 最初の行より浅い注釈の行でブロックが終わる。後ろに値の行があれば読まない。
        if any(not _blank(x) and not _comment_line(x) for _m, x in body[k:]):
            raise _FmUnread
        if chomp == "+" and any(not _blank(x) for _m, x in body[k:]):
            return _UNREAD
        break
    trailing = 0
    while lines and lines[-1] == "":
        lines.pop()
        trailing += 1
    if style == "|":
        text = "\n".join(lines)
    else:
        lead = 0
        while lead < len(lines) and lines[lead] == "":
            lead += 1
        text = "\n" * lead + _fold(lines[lead:])
    if chomp == "-":
        return text
    return text + "\n" * (1 + (trailing if chomp == "+" else 0))


def _fm_quoted(raw: str, cont: list[tuple[int, str]], base: int, no: int):
    """引用符で囲んだ値 (続きの行にまたがってよい)。"""
    q = raw[0]
    segs = [(no, raw[1:])] + cont
    inner: list[str] = []
    for k, (n, t) in enumerate(segs):
        if k > 0 and not _blank(t) and _indent(t) <= base:
            raise _FmBad(n, f"引用符 ({q}) の続きの行は、キーより深く字下げしてください")
        i, close = 0, -1
        while i < len(t):
            c = t[i]
            if q == '"' and c == "\\":
                i += 2
                continue
            if c == q:
                if q == "'" and t[i + 1: i + 2] == "'":
                    i += 2
                    continue
                close = i
                break
            i += 1
        if close < 0:
            inner.append(t)
            continue
        inner.append(t[:close])
        after = t[close + 1:]
        if after.startswith("#"):
            raise _FmBad(n, "引用符の後ろの注釈 (#) の前に空白を入れてください")
        if after.strip(" \t") and not re.fullmatch(r"[ \t]+#.*", after):
            raise _FmBad(n, "引用符を閉じた後ろに字があります")
        for m, rest in segs[k + 1:]:
            if not _blank(rest) and not _comment_line(rest):
                raise _FmBad(m, "引用符を閉じた値の後ろに、字下げした行があります")
        break
    else:
        raise _FmBad(no, f"引用符 ({q}) が閉じていません")
    if len(inner) == 1:
        text = inner[0]
    else:
        if q == '"' and any(re.search(r"(?<!\\)(?:\\\\)*\\[ \t]*$", s) for s in inner[:-1]):
            return _UNREAD  # 行末の \ (改行を消す書き方)
        pieces = [inner[0].rstrip(" \t"), *(s.strip(" \t") for s in inner[1:-1]), inner[-1].lstrip(" \t")]
        text = _fold(pieces)
    if q == "'":
        return text.replace("''", "'")
    try:
        return json.loads(f'"{text}"', strict=False)
    except ValueError:
        return _UNREAD  # JSON に無い YAML の書き方 (\x41・\e など)


def _fm_plain(raw: str, cont: list[tuple[int, str]], no: int):
    """引用符の無い値 (続きの字下げした行は空白でつなぐ)。"""
    value, ended = _cut_comment(raw)
    if _KEY_SEP_RE.search(value):
        raise _FmBad(no, "値の中に「: 」があります")
    pieces = [value]
    for n, line in cont:
        if _blank(line):
            pieces.append("")
            continue
        if _comment_line(line):
            ended = True
            continue
        if ended:
            raise _FmBad(n, "注釈 (#) の後ろに、値の続きの行があります")
        t = line.strip(" \t")
        if t[0] in _UNREAD_START and not (t[0] in "-?" and len(t) > 1 and t[1] in " \t"):
            raise _FmUnread
        tv, ended = _cut_comment(t)
        if _KEY_SEP_RE.search(tv):
            raise _FmBad(n, "続きの行の中に「: 」があります")
        pieces.append(tv)
    while len(pieces) > 1 and pieces[-1] == "":
        pieces.pop()
    return _yaml_plain(_fold(pieces) if len(pieces) > 1 else value)


def _fm_value(raw: str, cont: list[tuple[int, str]], base: int, no: int):
    """最上位の 1 つのキーの値。raw は「:」の後ろ、cont は続く行 (行の番号と行)。"""
    if raw == "" or raw.startswith("#"):
        rest = [(n, ln) for n, ln in cont if not _blank(ln) and not _comment_line(ln)]
        if not rest:
            return None
        n, line = rest[0]
        s = line.strip(" \t")
        if _seq_item(s) or _key_split(s) not in (None, _UNREAD):
            return _Opaque("(入れ子の値)")
        if s[0] in "|>":
            return _UNREAD
        k = next(i for i, (m, _l) in enumerate(cont) if m == n)
        return _fm_value(s, cont[k + 1:], base, n)
    c = raw[0]
    if c in "|>":
        return _fm_block(raw, cont, base, no)
    if c in "\"'":
        return _fm_quoted(raw, cont, base, no)
    if c in "@`":
        raise _FmBad(no, f"値を {c} で始められません")
    if c in "%,":
        raise _FmBad(no, f"引用符の無い値を {c} で始められません")
    if c in "-?:" and len(raw) > 1 and raw[1] == " ":
        raise _FmBad(no, f"値の頭の「{c} 」は、キーと同じ行に書けません")
    if c in _UNREAD_START or (c in "-?:" and (len(raw) == 1 or raw[1] == "\t")):
        return _UNREAD
    return _fm_plain(raw, cont, no)


def _fm_doc(lines: list[str]):
    """頭書きの最上位。dict か _UNREAD を返す (形が「key: 値」でなければ ValueError)。"""
    numbered = list(enumerate(lines, 1))
    content = [(n, ln) for n, ln in numbered if not _blank(ln) and not _comment_line(ln)]
    if not content:
        return {}
    base = _indent(content[0][1])
    first = content[0][1][base:]
    if _key_split(first) is _UNREAD:
        return _UNREAD
    if _key_split(first) is None:
        # 最上位が文か「- 」の並び。どれも同じ字下げの素の行なら、yaml は object でない値に読む。
        seq = _seq_item(first)
        if all(_indent(ln) == base and _seq_item(ln[base:]) == seq for _n, ln in content):
            items = [ln[base:][1:].strip(" \t") if seq else ln[base:].rstrip(" \t") for _n, ln in content]
            if all(s and s[0] not in _UNREAD_START and not _KEY_SEP_RE.search(s) and not _COMMENT_RE.search(s)
                   for s in items) and len(content) == len([ln for _n, ln in numbered if not _blank(ln)]):
                if not seq and _yaml_plain(" ".join(items)) is None:
                    return {}  # 頭書きが null (readFrontmatter は {} と読む)
                raise ValueError(_FM_NOT_MAP)
        if any(_indent(ln) == base and _key_split(ln[base:]) not in (None, _UNREAD) for _n, ln in content[1:]):
            raise _FmBad(content[0][0], "「key: 値」の行の前に、キーの無い行があります")
        return _UNREAD
    out: dict = {}
    i = 0
    while i < len(numbered):
        n, line = numbered[i]
        i += 1
        if _blank(line) or _comment_line(line):
            continue
        ind = _indent(line)
        if ind != base:
            raise _FmBad(n, "最上位のキーの字下げがそろっていません")
        split = _key_split(line[base:])
        if split is _UNREAD:
            return _UNREAD
        if split is None:
            raise _FmBad(n, "「key: 値」の形ではありません (値の続きなら、キーより深く字下げしてください)")
        key, raw = split
        cont: list[tuple[int, str]] = []
        # 値が空なら、キーと同じ字下げで続く「- 」の並びも、このキーの値 (yaml はそう読む)
        seq_ok = raw == "" or raw.startswith("#")
        while i < len(numbered):
            m, nxt = numbered[i]
            if _blank(nxt) or _comment_line(nxt):
                cont.append((m, nxt))
            elif _indent(nxt) > base:
                cont.append((m, nxt))
                seq_ok = seq_ok and any(_indent(ln) == base + 1 and _seq_item(ln.lstrip(" ")) for _m, ln in cont[:-1])
            elif seq_ok and _indent(nxt) == base and _seq_item(nxt[base:]):
                cont.append((m, " " * (base + 1) + nxt[base:]))
            else:
                break
            i += 1
        out[key] = _fm_value(raw, cont, base, n)
    return out


def read_frontmatter(text: str, where: str):
    """頭書きの最上位のキーと値 (frontmatter.ts の readFrontmatter)。頭書きが無ければ None、空なら {}。

    yaml が必ず止める書き方なら McpRouteError (文は TS と同じ頭)。写しが読み切らない頭書きは _UNREAD。
    同じキーが 2 度あれば後の値 (build は uniqueKeys: false で読む)。
    """
    m = _FM_RE.match(text)
    if not m:
        return None
    body = m.group(1).replace("\r\n", "\n")
    if "\r" in body:
        return _UNREAD
    lines = body.split("\n")
    if body.endswith("\n"):
        lines.pop()  # 最後の改行の後ろは行ではない
    try:
        for n, line in enumerate(lines, 1):
            if line.startswith("\t") and not _blank(line):
                raise _FmBad(n, "字下げにタブは使えません")
        return _fm_doc(lines)
    except _FmBad as exc:
        raise McpRouteError(f"{where}: 頭書き (先頭の --- の間) を YAML として読めません。{_FM_READ_HINT} ({exc})") from None
    except ValueError as exc:
        raise McpRouteError(f"{where}: {exc}") from None
    except _FmUnread:
        return _UNREAD


def _squash(key: str) -> str:
    """キーの綴りの違いを見分けるための形 (frontmatter.ts の squash)。"""
    return re.sub(r"[-_\s]", "", key.lower())


def skill_head(fm, sid: str, where: str) -> dict:
    """SKILL.md の頭書きから、目録の skill の name・description・userInvocable を決める (frontmatter.ts の skillHead)。

    fm は read_frontmatter の値。写しが読み切らない欄は _UNREAD のまま返す (照合では目録の値を見ない)。
    """
    if fm is _UNREAD:
        return {"name": _UNREAD, "description": _UNREAD, "userInvocable": _UNREAD}
    fm = fm or {}
    for key in fm:
        if key != USER_INVOCABLE_KEY and _squash(key) == _squash(USER_INVOCABLE_KEY):
            raise McpRouteError(f"{where}: 頭書きの {key} は綴りが違います。{USER_INVOCABLE_KEY} と書いてください")
    flag = fm.get(USER_INVOCABLE_KEY, True)
    if flag is not _UNREAD and not isinstance(flag, bool):
        raise McpRouteError(
            f"{where}: 頭書きの {USER_INVOCABLE_KEY} は true か false にしてください (引用符で囲むと文字列になり、false と読みません)"
        )
    name = fm.get("name")
    desc = fm.get("description")
    return {
        "name": name if isinstance(name, str) or name is _UNREAD else sid,
        "description": desc.strip(JS_TRIM_CHARS) if isinstance(desc, str) else (_UNREAD if desc is _UNREAD else ""),
        "userInvocable": flag,
    }


def _js_string(v) -> str:
    """String(v) と同じ字面 (frontmatter の name を文に出す)。"""
    if isinstance(v, _Opaque):
        return v.shown
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "-Infinity" if v < 0 else "Infinity"
        if v.is_integer() and abs(v) < 1e21:
            return str(int(v))
    return str(v)


def _fm_text_empty(v) -> bool:
    """fmString(v) が空か (description が無い)。入れ子の集まりと読み切らない値は空と言わない。"""
    if isinstance(v, _Opaque) or v is _UNREAD:
        return False
    return not (isinstance(v, str) and v.strip(JS_TRIM_CHARS))


def first_sentence(text: str) -> str:
    """mcp-guide.ts の firstSentence と同じ: 両端を JS の trim で落とし、最初の「。」まで。無ければ全体。"""
    t = text.strip(JS_TRIM_CHARS)
    i = t.find("。")
    return t if i < 0 else t[: i + 1]


def estimate_tokens(text: str) -> int:
    """src/mcp/budget.ts の estimateTokens (ascii は 4 字で 1 token、ほかは UTF-16 の 1 単位で 1 token)。"""
    ascii_count = sum(1 for ch in text if ord(ch) < 128)
    return -(-ascii_count // 4) + (_js_length(text) - ascii_count)


# --- 1 つの plugin から build が作るもの -------------------------------------------------------

def _read_md_dir(pdir: Path, rel_dir: str, slug: str, kind: str, model: dict) -> list[dict]:
    """agents/ か commands/ の .md を名前順に読む (build-bundles の readMdDir と同じ規則)。問題は model に足す。

    skills/<id>/agents/openai.yaml (Codex の skill metadata) だけは agent ではないので読み飛ばす。
    """
    full = pdir / rel_dir
    if not full.exists():
        return []
    if not full.is_dir():
        model["parts"].append(f"{slug}: {rel_dir} が dir ではありません")
        return []
    items = []
    for file in sorted(os.listdir(full), key=_js_key):
        if file.startswith("."):
            continue  # dot は振り分け (route_kind) が other にする
        is_file = (full / file).is_file()
        if is_file and file == SKILL_AGENTS_METADATA and _SKILL_AGENTS_DIR_RE.fullmatch(rel_dir):
            continue  # 本文として skill の束に入る (route_kind)
        if not is_file or not file.endswith(".md"):
            model["parts"].append(f"{slug}: {rel_dir}/ には .md のファイルだけを置きます ({file})")
            continue
        name = file[: -len(".md")]
        problem = name_error(kind, name)
        if problem:
            model["parts"].append(f"{slug}: {rel_dir}/{file}: {problem}")
            continue
        text, strict = _decode((full / file).read_bytes())
        if not strict:
            model["not_utf8"].append(f"{rel_dir}/{file}")
        try:
            fm = read_frontmatter(text, f"{slug}: {rel_dir}/{file}") or {}
        except McpRouteError as exc:
            model["parts"].append(str(exc))
            continue
        if fm is _UNREAD:
            model["warnings"].append(f"{rel_dir}/{file} の頭書きは、この検査が読み切らない書き方なので、照合を build に任せます")
            fm = {}
        fm_name = fm.get("name", _MISSING)
        if fm_name not in (_MISSING, _UNREAD) and not (isinstance(fm_name, str) and fm_name == name):
            model["parts"].append(
                f"{slug}: {rel_dir}/{file} の frontmatter の name ({_js_string(fm_name)}) を、ファイル名と同じにしてください"
            )
        if _fm_text_empty(fm.get("description")):
            model["warnings"].append(f"{rel_dir}/{file} の頭書きに description が無いので、MCP の一覧に説明が出ません")
        items.append({"name": name, "path": f"{rel_dir}/{file}", "text": text})
    return items


def _detect_setup(slug: str, by_path: dict[str, tuple[bytes, bool]], model: dict) -> list[dict]:
    """pack に入る package.json から、展開した後に依存を入れる手順を作る (build-bundles の detectSetup と同じ)。"""
    out = []
    for rel, (data, _x) in by_path.items():
        if posixpath.basename(rel) != "package.json" or not pack_includes(rel):
            continue
        try:
            doc = _loads_js(data.decode("utf-8", errors="replace"))
        except (ValueError, RecursionError):
            model["parts"].append(f"{slug}: {rel} を JSON として読めません")
            continue
        o = doc if isinstance(doc, dict) else {}
        deps = o.get("dependencies")
        if not isinstance(deps, (dict, list)) or len(deps) == 0:
            continue
        d = posixpath.dirname(rel) or "."
        if not any((lock if d == "." else f"{d}/{lock}") in by_path for lock in NPM_LOCKFILES):
            model["parts"].append(
                f"{slug}: {rel} に dependencies があるのに、隣に package-lock.json がありません。"
                "手元で入れる版が決まらないので、npm install で lockfile を作って一緒に置いてください"
            )
            continue
        scripts = o.get("scripts") if isinstance(o.get("scripts"), dict) else {}
        out.append({"run": "npm ci --ignore-scripts", "needs": "npm", "cwd": d,
                    "skippedScripts": [s for s in NPM_LIFECYCLE if isinstance(scripts.get(s), str)]})
    return out


def build_model(pdir: Path, slug: str, route: dict, codex_map: dict, ported: frozenset[str] = frozenset()) -> dict:
    """included の plugin について、build-bundles が作るもの (照合に使う分) と、build が止まる問題を集める。

    build は最初の問題で止まるが、ここでは直す人が一度に見られるように、見つけた問題をすべて集める。
    ported は TS に移した script の元の path (目録の scripts から読む。無ければ空)。
    """
    local_runtime = effective_local_runtime(route) or {"mode": "pack"}
    # heads: build が止まる頭書き (MR-003 と MR-006 の前提)。skill_rules: build は通すが MR-003 が求める頭書き。
    model: dict = {"names": [], "heads": [], "skill_rules": [], "parts": [], "not_utf8": [], "warnings": [], "manifest_ok": True}
    slug_problem = name_error("plugin", slug)
    if slug_problem:
        model["names"].append(slug_problem)
    walked, walk_problems = walk_plugin(pdir, slug)
    model["names"].extend(walk_problems)
    by_path = {rel: (data, x) for rel, data, x in walked}

    drafts: dict[str, dict] = {}
    shared: dict[str, str] = {}
    skill_texts: dict[str, dict[str, str]] = {}
    for rel, data, _x in walked:
        try:
            kind, via, bundle = route_kind(slug, rel, ported)
        except McpRouteError as exc:
            model["names"].append(str(exc))
            continue
        row: dict = {"kind": kind, "sha256": _sha256(data)}
        if via:
            row["via"] = via
        if rel.startswith("skills/"):
            row["skill"] = rel.split("/")[1]
        drafts[rel] = row
        if kind != "text":
            continue
        text, strict = _decode(data)
        if not strict:
            model["not_utf8"].append(rel)
        if bundle == PLUGIN_BUNDLE:
            shared[rel] = text
        else:
            skill_texts.setdefault(bundle, {})[rel[len(f"skills/{bundle}/"):]] = text

    sdir = pdir / "skills"
    skill_ids = sorted((n for n in os.listdir(sdir) if (sdir / n).is_dir()), key=_js_key) if sdir.is_dir() else []
    heads: dict[str, dict] = {}
    for sid in skill_ids:
        if "SKILL.md" not in skill_texts.get(sid, {}):
            model["names"].append(f"{slug}: skills/{sid}/ に SKILL.md がありません")
            continue
        where = f"{slug}: skills/{sid}/SKILL.md"
        try:
            fm = read_frontmatter(skill_texts[sid]["SKILL.md"], where)
            heads[sid] = skill_head(fm, sid, where)
        except McpRouteError as exc:
            model["heads"].append(str(exc))
            continue
        if fm is None:
            model["skill_rules"].append(f"{sid}: SKILL.md の頭書き (--- で囲む) がありません")
            continue
        if fm is _UNREAD:
            model["warnings"].append(
                f"skills/{sid}/SKILL.md の頭書きは、この検査が読み切らない書き方なので、name・description・user-invocable の照合を build に任せます"
            )
            continue
        if fm.get("name", _MISSING) is not _UNREAD and fm.get("name") != sid:
            model["skill_rules"].append(f"{sid}: 頭書きの name をフォルダ名と同じにしてください")
        if heads[sid]["description"] == "":
            model["skill_rules"].append(f"{sid}: 頭書きの description を書いてください (MCP の skill 一覧に出す)")

    agent_items = _read_md_dir(pdir, "agents", slug, "agent", model)
    for sid in skill_ids:
        for a in _read_md_dir(pdir, f"skills/{sid}/agents", slug, "agent", model):
            agent_items.append(a | {"skill": sid})
    agent_at: dict[str, str] = {}
    for a in agent_items:
        prev = agent_at.get(a["name"])
        if prev:
            model["parts"].append(
                f"{slug}: agent {a['name']} が {prev} と {a['path']} の 2 か所にあります (get_agent の名前がぶつかります)"
            )
            continue
        agent_at[a["name"]] = a["path"]
        if a["path"] in drafts:
            drafts[a["path"]]["agent"] = a["name"]
    command_items = _read_md_dir(pdir, "commands", slug, "command", model)
    collisions = prompt_collisions(skill_ids, [c["name"] for c in command_items])
    if collisions:
        model["parts"].append(f"{slug}: commands/ の {'・'.join(collisions)} が skill と同じ名前です (MCP の prompt 名がぶつかります)")
    command_bodies = {c["name"]: strip_frontmatter(c["text"]) for c in command_items}
    for name, body in command_bodies.items():
        if (_js_length(body) + RESERVE_CHARS + COMMAND_ARGUMENTS_BUDGET > RESPONSE_MAX_CHARS
                or estimate_tokens(body) + RESERVE_TOKENS + COMMAND_ARGUMENTS_BUDGET > RESPONSE_MAX_TOKENS):
            model["parts"].append(f"{slug}: commands/{name}.md が MCP の prompt の予算 (1 回の応答) に収まりません")

    def read_hooks(rel: str) -> list[dict]:
        text, strict = _decode(by_path[rel][0])
        if not strict:
            model["not_utf8"].append(rel)
        try:
            return normalize_hooks(text, slug, rel)
        except McpRouteError as exc:
            model["parts"].append(str(exc))
            return []

    hooks = read_hooks(HOOKS_FILE) if HOOKS_FILE in by_path else []
    # Codex は manifest の hooks が指すファイルを読む (書いていなければ hooks/hooks.json)。違うファイルなら、そちらを写す。
    codex_file = HOOKS_FILE
    if CODEX_MANIFEST in by_path:
        manifest_text, strict = _decode(by_path[CODEX_MANIFEST][0])
        if not strict:
            model["not_utf8"].append(CODEX_MANIFEST)
        try:
            codex_file = codex_hooks_file(manifest_text, slug)
        except McpRouteError as exc:
            model["parts"].append(str(exc))
    codex_hooks = hooks
    if codex_file != HOOKS_FILE:
        if codex_file in by_path:
            codex_hooks = read_hooks(codex_file)
        else:
            model["parts"].append(f"{slug}: {CODEX_MANIFEST} の hooks が指す {codex_file} がありません")
            codex_hooks = []
    codex = codex_hook_settings(codex_hooks, codex_map)
    # 手元で動かす hook (Claude Code と Codex のどちらかに写すもの)。pack を作るか・依存・環境変数は両方の command で決める。
    local_hooks = hooks if codex_hooks is hooks else [*hooks, *codex_hooks]

    try:
        manifest = _loads_js((pdir / ".claude-plugin" / "plugin.json").read_bytes().decode("utf-8", errors="replace"))
    except (OSError, ValueError, RecursionError):
        manifest, model["manifest_ok"] = {}, False
    version = manifest.get("version") if isinstance(manifest, dict) and isinstance(manifest.get("version"), str) else "0.0.0"

    unported = [rel for rel, d in drafts.items()
                if d["kind"] == "script" and "via" not in d and _js_extname(rel).lower() in CODE_EXT]
    body_texts = [*shared.values(), *(t for files in skill_texts.values() for t in files.values()),
                  *(a["text"] for a in agent_items), *command_bodies.values()]
    setup = _detect_setup(slug, by_path, model) if local_runtime["mode"] == "pack" else []
    wants_pack = (bool(local_hooks) or any(d["kind"] == "hook" for d in drafts.values()) or bool(unported)
                  or bool(setup) or any(uses_local_root(t) for t in body_texts))
    runtime = None
    packed: set[str] = set()
    if local_runtime["mode"] == "pack" and wants_pack:
        entries = {rel: (0o755 if x else 0o644, _sha256(data)) for rel, data, x in walked if pack_includes(rel)}
        packed = set(entries)
        runtime = {
            "entries": entries,
            "needs": runtime_needs(unported, [h["command"] for h in local_hooks], [s["needs"] for s in setup]),
            "setup": setup,
            "manifest": {
                "schema": 1, "slug": slug, "version": version,
                "hooks": {"claude": claude_hook_settings(hooks), "codex": codex["settings"],
                          "codexUnreachable": codex["unreachable"]},
                "hookEnv": hook_env(local_hooks),
                "setup": setup,
            },
            # manifest の agents の説明・tools・model は、目録の agents と同じ値かを見る (YAML を読み切らない)。
            "agents": {a["name"]: {"path": a["path"], **({"skill": a["skill"]} if "skill" in a else {})} for a in agent_items},
        }

    rows = {}
    for rel, d in drafts.items():
        pack = rel in packed
        rows[rel] = d | {"via": d.get("via") or ("pack" if pack else "none"), "pack": pack}
    by_via = {v: 0 for v in ROUTE_VIAS}
    for r in rows.values():
        by_via[r["via"]] += 1

    files = {rel: (_js_length(t), _text_sha256(t)) for rel, t in shared.items()}
    for sid, texts in skill_texts.items():
        for p, t in texts.items():
            files[f"skills/{sid}/{p}"] = (_js_length(t), _text_sha256(t))
    model.update({
        "local_runtime": local_runtime,
        "version": version,
        "file_count": len(walked),
        "skills": heads,
        "files": files,
        "agents": {a["name"]: {"path": a["path"], "skill": a.get("skill"), "chars": _js_length(a["text"]),
                               "sha256": _text_sha256(a["text"])} for a in agent_items},
        "commands": {n: {"chars": _js_length(b), "sha256": _text_sha256(b)} for n, b in command_bodies.items()},
        "hooks": hooks,
        "codex_unreachable": codex["unreachable"],
        "rows": rows,
        "by_via": by_via,
        "runtime": runtime,
        "sha_by_path": {rel: d["sha256"] for rel, d in drafts.items()},
    })
    for key in ("names", "heads", "skill_rules", "parts", "not_utf8", "warnings"):
        model[key] = _dedupe(model[key])
    return model


# --- 目録 ------------------------------------------------------------------------------------

def route_rules() -> dict:
    """build が build/bundles/route-rules.json に書くはずの中身 (scripts/route-rules.ts の routeRules の写し)。

    Set は UTF-16 の単位の順の配列、正規表現は JS の source と同じ字面にする。routeTable は ROUTE_ROW_KEYS だけ。
    """
    def srt(items) -> list[str]:
        return sorted(items, key=_js_key)

    return {
        "schema": 1,
        "contract": {
            "REASON_MAX": REASON_MAX, "SUMMARY_MAX": SUMMARY_MAX, "PROMPT_MAX": PROMPT_MAX, "EXAMPLES_MAX": EXAMPLES_MAX,
            "SKILL_ID_RE": SKILL_ID_RE.pattern, "FORBIDDEN": FORBIDDEN_RE.pattern,
            "LOCAL_RUNTIME_MODES": list(LOCAL_RUNTIME_MODES),
        },
        "names": {
            "NAME_MAX": NAME_MAX, "PLUGIN_BUNDLE": PLUGIN_BUNDLE, "AGENTS_BUNDLE": AGENTS_BUNDLE,
            "COMMANDS_BUNDLE": COMMANDS_BUNDLE, "RESERVED_SKILL_NAMES": list(RESERVED_SKILL_NAMES), "NAME_LABEL": dict(NAME_LABEL),
            "SKILL_AGENTS_METADATA": SKILL_AGENTS_METADATA,
        },
        "hooks": {
            "CLAUDE_HOOK_EVENTS": list(CLAUDE_HOOK_EVENTS), "HOOK_HANDLER_KEYS": list(HOOK_HANDLER_KEYS),
            "HOOK_REJECTED_KEYS": dict(HOOK_REJECTED_KEYS), "CLAUDE_HANDLER_FIELDS": list(CLAUDE_HANDLER_FIELDS),
            "CODEX_MAP_KEYS": list(CODEX_MAP_KEYS), "MATCH_ALL": srt(MATCH_ALL),
            "LOCAL_ROOT_RE": LOCAL_ROOT_RE.pattern, "HOOK_ENV_RE": HOOK_ENV_RE.pattern,
        },
        "pack": {
            "PACK_META_DIR": PACK_META_DIR, "TEST_DIRS": srt(TEST_DIRS), "GENERATED_DIRS": srt(GENERATED_DIRS),
            "GENERATED_FILES": srt(GENERATED_FILES), "PACK_SKIP_DIRS": srt(PACK_SKIP_DIRS),
            "PACK_KEEP_TOP_DOT": srt(PACK_KEEP_TOP_DOT), "DOT_TEMPLATE_RE": f"^{DOT_TEMPLATE_RE.pattern}$",
            "UNSUPPORTED_COMPONENTS": dict(UNSUPPORTED_COMPONENTS), "NEEDS_BY_EXT": dict(NEEDS_BY_EXT),
            "COMMAND_ALIASES": dict(COMMAND_ALIASES), "HOOK_COMMANDS": list(HOOK_COMMANDS),
        },
        "classify": {
            "TEXT_EXT": srt(TEXT_EXT), "CODE_EXT": srt(CODE_EXT), "SKIP_DIRS": srt(SKIP_DIRS),
            "PLUGIN_TOP_DIRS": srt(PLUGIN_TOP_DIRS), "NPM_LIFECYCLE": list(NPM_LIFECYCLE), "NPM_LOCKFILES": list(NPM_LOCKFILES),
            "ROUTE_VIAS": list(ROUTE_VIAS),
            "PLUGIN_LEVEL_EXCLUDED": {d: {"kind": k, "via": v} for d, (k, v) in PLUGIN_LEVEL_EXCLUDED.items()},
        },
        "frontmatter": {"FRONTMATTER_RE": f"^{_FM_RE.pattern}", "USER_INVOCABLE_KEY": USER_INVOCABLE_KEY},
        "routeTable": [dict(r) for r in ROUTE_TABLE],
        "budget": {
            "RESPONSE_MAX_TOKENS": RESPONSE_MAX_TOKENS, "RESPONSE_MAX_CHARS": RESPONSE_MAX_CHARS,
            "RESERVE_TOKENS": RESERVE_TOKENS, "RESERVE_CHARS": RESERVE_CHARS,
            "COMMAND_ARGUMENTS_BUDGET": COMMAND_ARGUMENTS_BUDGET,
        },
    }


def route_rules_problems(doc: object) -> list[str]:
    """build が書いた route-rules.json と写し (route_rules) の違う欄 ("節.名前")。同じなら []。"""
    if not isinstance(doc, dict):
        return ["(最上位が object でない)"]
    mine = route_rules()
    got = dict(doc)
    if _dict_list(got.get("routeTable")):
        got["routeTable"] = [{k: r.get(k, _MISSING) for k in ROUTE_ROW_KEYS} for r in got["routeTable"]]
    problems = []
    for section in sorted(mine.keys() | got.keys()):
        a, b = mine.get(section, _MISSING), got.get(section, _MISSING)
        if isinstance(a, dict) and isinstance(b, dict):
            problems.extend(f"{section}.{k}" for k in sorted(a.keys() | b.keys()) if a.get(k, _MISSING) != b.get(k, _MISSING))
        elif a != b:
            problems.append(section)
    return problems


def _check_route_rules(bundles: Path) -> None:
    """build の規則 (route-rules.json) が写しと同じか。違えば InputError (写しが古いまま照合しない)。"""
    path = bundles / "route-rules.json"
    if not path.is_file():
        raise InputError(f"{path} がありません。先に {BUILD_CMD} を流してください")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise InputError(f"{path} の JSON を読めません: {exc}") from None
    problems = route_rules_problems(doc)
    if problems:
        raise InputError(
            f"{path} の {_shown(problems)} が、この検査の写し (validate-mcp-route.py) と違います。"
            "build の規則を変えたなら、写しも同じに直してください (古い build なら流し直してください)"
        )


def load_catalog(repo_root: Path) -> dict | None:
    """生成済みの目録と経路の一覧。services/plugin-mcp が無ければ None。在るのに読めなければ InputError。

    返す値は {"plugins": 目録の plugins, "skipped": slug → 目録の skippedPlugins の reason,
    "routes": slug → routes.json の 1 件, "service": services/plugin-mcp の path}。
    build の規則 (route-rules.json) が写しと違っても InputError にする。
    """
    service = repo_root / SERVICE_REL
    if not service.is_dir():
        return None
    bundles = service / "build" / "bundles"
    _check_route_rules(bundles)
    path = bundles / "catalog.js"
    if not path.is_file():
        raise InputError(f"{path} がありません。先に {BUILD_CMD} を流してください")
    text = path.read_text(encoding="utf-8").strip()
    prefix = "export default "
    if not text.startswith(prefix):
        raise InputError(f"{path} の形が想定と違います (export default で始まらない)")
    try:
        data = json.loads(text[len(prefix):].rstrip(";"))
    except ValueError as exc:
        raise InputError(f"{path} の JSON を読めません: {exc}") from None
    if not isinstance(data, dict) or not isinstance(data.get("plugins"), list):
        raise InputError(f"{path} に plugins の配列がありません")
    skipped = data.get("skippedPlugins")
    if not _dict_list(skipped) or not all(isinstance(x.get("slug"), str) and isinstance(x.get("reason"), str) for x in skipped):
        raise InputError(f"{path} に skippedPlugins ({{slug, reason}} の配列) がありません (古い build の目録)。{REBUILD_HINT}")
    routes_path = bundles / "routes.json"
    if not routes_path.is_file():
        raise InputError(f"{routes_path} がありません。先に {BUILD_CMD} を流してください")
    try:
        routes = json.loads(routes_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise InputError(f"{routes_path} の JSON を読めません: {exc}") from None
    if not isinstance(routes, dict) or not isinstance(routes.get("plugins"), list):
        raise InputError(f"{routes_path} に plugins の配列がありません")
    return {
        "plugins": data["plugins"],
        "skipped": {x["slug"]: x["reason"] for x in skipped},
        "routes": {p.get("slug"): p for p in routes["plugins"] if isinstance(p, dict)},
        "service": service,
    }


def _dict_list(v: object) -> bool:
    return isinstance(v, list) and all(isinstance(x, dict) for x in v)


def _file_of(item: dict) -> tuple[object, object]:
    f = item.get("file")
    return (f.get("chars"), f.get("sha256")) if isinstance(f, dict) else (None, None)


def _guide_problems(entry: dict, guide: dict | None, description: str) -> list[str]:
    """目録の guide が、contract の guide (無ければ skill の説明から作る derived) と合っているか。

    derived の中身 (skill の説明から作る例) は build-bundles だけが作る。ここでは source だけを見る。
    """
    actual = entry.get("guide")
    source = actual.get("source") if isinstance(actual, dict) else None
    if guide is None:
        return [] if source == "derived" else [f"目録の guide.source が {source} (contract に guide が無いので derived のはず)"]
    if source != "contract":
        return [f"目録の guide.source が {source} (contract に guide を書いたので contract のはず)"]
    problems = []
    if actual.get("examples") != guide["examples"]:
        problems.append("目録の guide.examples が contract の guide.examples と違う")
    if "summary" in guide:
        if actual.get("summary") != guide["summary"]:
            problems.append("目録の guide.summary が contract の guide.summary と違う")
    elif actual.get("summary") != first_sentence(description):
        problems.append("目録の guide.summary が plugin.json の description の最初の文と違う (contract に summary が無いとき)")
    return problems


def _setup_key(setup: object) -> list:
    if not _dict_list(setup):
        return [repr(setup)]
    return sorted((json.dumps(s, sort_keys=True, ensure_ascii=False) for s in setup))


def _pack_members(data: bytes) -> dict[str, tuple[int, bytes]]:
    """runtime pack (tar.gz) の各ファイルの mode と中身。展開せずに読む。読めなければ ValueError。"""
    members: dict[str, tuple[int, bytes]] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            for m in tf.getmembers():
                if not m.isfile():
                    raise ValueError(f"file でない entry ({m.name}) があります")
                f = tf.extractfile(m)
                members[m.name] = (m.mode & 0o7777, f.read() if f else b"")
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise ValueError(str(exc)) from None
    return members


def _runtime_problems(slug: str, expected: dict, actual: dict, catalog_agents: dict, service: Path) -> list[str]:
    """目録の runtime と、build/public の .pack が、手元から作る pack と合っているか。"""
    problems = []
    url = actual.get("path")
    sha = actual.get("sha256")
    m = re.fullmatch(rf"/_runtime/{re.escape(slug)}/([0-9a-f]{{64}})\.tar\.gz", url) if isinstance(url, str) else None
    if not m or m.group(1) != sha:
        return [f"目録の runtime.path {url} が /_runtime/{slug}/<sha256>.tar.gz の形でない"]
    asset = service / "build" / "public" / f"{url[1:-len('.tar.gz')]}.pack"
    if actual.get("files") != len(expected["entries"]) + 2:
        problems.append(f"目録の runtime.files {actual.get('files')} が pack に入るはずの数 {len(expected['entries']) + 2} と違う")
    if actual.get("needs") != expected["needs"]:
        problems.append(f"目録の runtime.needs {actual.get('needs')} が手元からは {expected['needs']} のはず")
    if _setup_key(actual.get("setup")) != _setup_key(expected["setup"]):
        problems.append("目録の runtime.setup が手元の package.json から作る手順と違う")
    if not asset.is_file():
        problems.append(f"runtime pack の {asset.relative_to(service).as_posix()} が無い")
        return problems
    data = asset.read_bytes()
    if _sha256(data) != sha or len(data) != actual.get("bytes"):
        problems.append("runtime pack の file が目録の sha256・bytes と違う")
    try:
        members = _pack_members(data)
    except ValueError as exc:
        return [*problems, f"runtime pack を tar.gz として読めません ({exc})"]
    meta_py = f"{PACK_META_DIR}/runtime.py"
    meta_manifest = f"{PACK_META_DIR}/manifest.json"
    runtime_py = service / "runtime" / "runtime.py"
    want = {rel: entry for rel, entry in expected["entries"].items()}
    if runtime_py.is_file():
        want[meta_py] = (0o755, _sha256(runtime_py.read_bytes()))
    got = {name: (mode, _sha256(body)) for name, (mode, body) in members.items() if name != meta_manifest}
    if not runtime_py.is_file():
        got.pop(meta_py, None)
    diff = _keyed_diff("runtime pack の中のファイル", want, got)
    if diff:
        problems.append(diff)
    if meta_manifest not in members or members[meta_manifest][0] != 0o644:
        problems.append(f"runtime pack に {meta_manifest} (mode 0644) が無い")
        return problems
    try:
        manifest = json.loads(members[meta_manifest][1].decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return [*problems, f"runtime pack の {meta_manifest} を JSON として読めません"]
    if not isinstance(manifest, dict):
        return [*problems, f"runtime pack の {meta_manifest} の最上位が object でない"]
    for key, value in expected["manifest"].items():
        same = _setup_key(manifest.get(key)) == _setup_key(value) if key == "setup" else manifest.get(key) == value
        if not same:
            problems.append(f"runtime pack の manifest.json の {key} が手元から作るものと違う")
    agents = manifest.get("agents")
    if not _dict_list(agents):
        problems.append("runtime pack の manifest.json の agents が配列でない")
    else:
        got_agents = {a.get("name"): {k: a[k] for k in ("path", "skill") if k in a} for a in agents}
        diff = _keyed_diff("runtime pack の manifest.json の agents", expected["agents"], got_agents)
        if diff:
            problems.append(diff)
        shown = {a.get("name"): tuple(a.get(k) for k in ("description", "tools", "model")) for a in agents}
        if shown != {n: v for n, v in catalog_agents.items() if n in shown}:
            problems.append("runtime pack の manifest.json の agents の description・tools・model が目録の agents と違う")
    return problems


def _catalog_problems(entry: dict, routes_doc: dict | None, model: dict, route: dict, description: str,
                      service: Path, slug: str) -> list[str]:
    """included の plugin の目録・routes.json・runtime pack が、手元から build が作るものと合っているか。"""
    problems: list[str] = []
    if entry.get("version") != model["version"]:
        problems.append(f"目録の version {entry.get('version')} が manifest の {model['version']} と違う")
    skills = entry.get("skills")
    shared = entry.get("shared")
    if not _dict_list(skills) or not _dict_list(shared):
        problems.append("目録の skills か shared が object の配列になっていない (古い build の目録)")
    else:
        listed = {str(s.get("id")): {k: s.get(k) for k in ("name", "description", "userInvocable")} for s in skills}
        # 写しが読み切らない欄 (_UNREAD) は、目録の値を見ない
        expected = {sid: {k: listed.get(sid, {}).get(k) if h[k] is _UNREAD else h[k]
                          for k in ("name", "description", "userInvocable")} for sid, h in model["skills"].items()}
        problems.append(_keyed_diff("skill (id・name・description・user-invocable)", expected, listed))
        files = {str(f.get("path")): (f.get("chars"), f.get("sha256")) for f in shared if isinstance(f, dict)}
        for s in skills:
            for f in s.get("files", []) if _dict_list(s.get("files")) else []:
                files[f"skills/{s.get('id')}/{f.get('path')}"] = (f.get("chars"), f.get("sha256"))
        problems.append(_keyed_diff("本文のファイル (字数と sha256)", model["files"], files))
    problems.extend(_guide_problems(entry, route.get("guide"), description))
    local_runtime = model["local_runtime"]
    if entry.get("localRuntime") != local_runtime:
        want = json.dumps(local_runtime, ensure_ascii=False)
        if "localRuntime" not in entry:
            problems.append(f"目録に localRuntime が無い (古い build の目録。contract からは {want} のはず)")
        else:
            got = json.dumps(entry["localRuntime"], ensure_ascii=False)
            problems.append(f"目録の localRuntime が {got} (contract からは {want} のはず)")
    catalog_agents: dict = {}
    for key in ("agents", "commands"):
        listed = entry.get(key)
        if not _dict_list(listed) or not all(isinstance(x.get("name"), str) for x in listed):
            problems.append(f"目録の {key} が name を持つ要素の配列になっていない (古い build の目録)")
            continue
        if key == "agents":
            actual = {a["name"]: {"path": a.get("path"), "skill": a.get("skill"), "chars": _file_of(a)[0],
                                  "sha256": _file_of(a)[1]} for a in listed}
            catalog_agents = {a["name"]: tuple(a.get(k) for k in ("description", "tools", "model")) for a in listed}
            label = "agents (agents/*.md と skills/*/agents/*.md。path と sha256)"
        else:
            actual = {c["name"]: {"chars": _file_of(c)[0], "sha256": _file_of(c)[1]} for c in listed}
            label = "commands (commands/*.md の本文の sha256)"
        problems.append(_keyed_diff(label, model[key], actual))
    if entry.get("hooks") != model["hooks"]:
        problems.append("目録の hooks が hooks/hooks.json を normalizeHooks の規則で読んだものと違う")
    if entry.get("codexUnreachable") != model["codex_unreachable"]:
        problems.append("目録の codexUnreachable が codex-hook-map.json で写した結果と違う")
    scripts = entry.get("scripts", [])
    if not _dict_list(scripts):
        problems.append("目録の scripts が object の配列になっていない (古い build の目録)")
    else:
        missing = sorted(str(s.get("source")) for s in scripts if s.get("source") not in model["sha_by_path"])
        stale = sorted(str(s.get("source")) for s in scripts
                       if s.get("source") in model["sha_by_path"] and s.get("sourceSha256") != model["sha_by_path"][s["source"]])
        if missing:
            problems.append(f"目録の scripts の元がプラグインに無い: {_shown(missing)}")
        if stale:
            problems.append(f"目録の scripts の sourceSha256 が元の script と違う: {_shown(stale)}")
    routes = entry.get("routes")
    if not isinstance(routes, dict):
        problems.append("目録に routes が無い (古い build の目録)")
    else:
        if routes.get("files") != len(model["rows"]):
            problems.append(f"目録の routes.files {routes.get('files')} が手元のファイル数 {len(model['rows'])} と違う")
        if routes.get("byVia") != model["by_via"]:
            problems.append(f"目録の routes.byVia が手元から数えた {json.dumps(model['by_via'], ensure_ascii=False)} と違う")
    if routes_doc is None or not _dict_list(routes_doc.get("files")):
        problems.append("経路の一覧 (routes.json) にこの plugin の files が無い")
    else:
        keys = ("kind", "via", "pack", "sha256", "skill", "agent")
        actual_rows = {str(r.get("path")): {k: r[k] for k in keys if k in r} for r in routes_doc["files"]}
        problems.append(_keyed_diff("経路の一覧 (routes.json の行。kind・via・pack・sha256)", model["rows"], actual_rows))
        refs = routes_doc.get("unresolvedRefs")
        if isinstance(routes, dict) and (not isinstance(refs, list) or len(refs) != routes.get("unresolvedRefs")):
            problems.append("目録の routes.unresolvedRefs が routes.json の unresolvedRefs の件数と違う")
    runtime = entry.get("runtime")
    if model["runtime"] is None:
        if runtime is not None:
            problems.append("目録に runtime pack があるが、手元からは作らない (手元で動かす部品が無いか、local_runtime が off)")
    elif not isinstance(runtime, dict):
        problems.append("目録に runtime pack が無い (手元で動かす部品があり、local_runtime が pack なので作るはず)")
    else:
        problems.extend(_runtime_problems(slug, model["runtime"], runtime, catalog_agents, service))
    return [p for p in problems if p]


def _check_catalog(slug: str, included: bool, catalog: dict, model: dict | None, route: dict, description: str) -> dict:
    entry = next((p for p in catalog["plugins"] if isinstance(p, dict) and p.get("slug") == slug), None)
    if not included:
        if entry is not None or slug in catalog["routes"]:
            return _check("MR-006", "fail", f"excluded なのに目録に載っています。{REBUILD_HINT}")
        if catalog["skipped"].get(slug) != route["reason"]:
            return _check("MR-006", "fail",
                          f"excluded なのに、目録の skippedPlugins に slug と contract の reason がありません。{REBUILD_HINT}")
        return _check("MR-006", "pass", "excluded で、目録に載らず skippedPlugins に理由がある")
    if slug in catalog["skipped"]:
        return _check("MR-006", "fail", f"included なのに、目録の skippedPlugins に載っています。{REBUILD_HINT}")
    if entry is None:
        return _check("MR-006", "fail", f"目録に載っていません。{REBUILD_HINT}")
    problems = _catalog_problems(entry, catalog["routes"].get(slug), model, route, description, catalog["service"], slug)
    if problems:
        return _check("MR-006", "fail", "; ".join([*problems, REBUILD_HINT]))
    pack = "あり" if model["runtime"] else "なし"
    return _check("MR-006", "pass",
                  f"目録と一致 ({len(model['skills'])} skills・ファイル {len(model['rows'])} 件・runtime pack {pack})")


# --- 判定 ------------------------------------------------------------------------------------

def _check(check_id: str, status: str, detail: str) -> dict:
    return {"id": check_id, "status": status, "detail": detail}


def _check_guide_skills(plugin_dir: Path, slug: str, guide: dict, skills: dict) -> dict:
    """MR-007: build-bundles の buildGuide が throw する条件を、目録を作る前に止める。

    skills は build_model の skills (頭書きを読めた skill の name・description・userInvocable)。
    """
    sdir = plugin_dir / "skills"
    problems = []
    named = 0
    for i, e in enumerate(guide["examples"]):
        if "skill" not in e:
            continue
        named += 1
        skill = e["skill"]
        head = skills.get(skill)
        # 写しが読み切らない user-invocable (_UNREAD) は止めない (照合は build に任せる)
        if head is not None and head["userInvocable"] is not False:
            continue
        if head is not None:
            cause = "頭書きが user-invocable: false"
        elif (sdir / skill / "SKILL.md").is_file():
            cause = "頭書きを読めません (MR-003)"
        else:
            cause = "SKILL.md がありません"
        problems.append(
            f"{slug}: mcp_distribution.guide.examples[{i}].skill の {skill} は、このプラグインの利用者が呼べる skill にありません"
            f" (skills/<id>/ のフォルダ名を書き、user-invocable: false の skill は指さない) [skills/{skill}/: {cause}]"
        )
    total = len(guide["examples"])
    return _check("MR-007", "fail" if problems else "pass",
                  "; ".join(problems) or f"guide の例 {total} 件 (skill を指す {named} 件はすべて利用者が呼べる)")


def _check_manifest(plugin_dir: Path, slug: str) -> dict:
    path = plugin_dir / ".claude-plugin" / "plugin.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _check("MR-002", "fail", f".claude-plugin/plugin.json を読めません: {exc}")
    problems = []
    if not isinstance(manifest, dict):
        return _check("MR-002", "fail", ".claude-plugin/plugin.json の最上位は object にしてください")
    if manifest.get("name") != slug:
        problems.append(f"name をフォルダ名 {slug} と同じにしてください")
    if not isinstance(manifest.get("description"), str) or not manifest["description"].strip():
        problems.append("description を書いてください (管理の画面で、付けてよいかの判断に使う)")
    if not isinstance(manifest.get("version"), str) or not VERSION_RE.match(manifest["version"]):
        problems.append("version を x.y.z の形で書いてください")
    return _check("MR-002", "fail" if problems else "pass", "; ".join(problems) or "name・description・version がそろっている")


def _check_skills(model: dict) -> dict:
    """MR-003: SKILL.md の頭書き。build が止まる書き方 (heads) と、この検査が求める name・description (skill_rules)。

    UTF-8 で読めないことは MR-005、SKILL.md が無いことは MR-004 が止める。
    """
    problems = model["heads"] + model["skill_rules"]
    if problems:
        return _check("MR-003", "fail", "; ".join(problems))
    if not model["skills"]:
        return _check("MR-003", "pass", "skill が無い (MCP には共有の text だけが載る)")
    return _check("MR-003", "pass", f"{len(model['skills'])} skills の頭書きがそろっている")


def _check_local_parts(model: dict, warnings: list[str]) -> dict:
    """MR-008: 手元で動かす部品 (agent・command・hook・依存) を、build-bundles と同じ規則で確かめる。"""
    warnings.extend(model["warnings"])
    if model["parts"]:
        return _check("MR-008", "fail", "; ".join(model["parts"]))
    counts = [f"commands {len(model['commands'])} 件", f"agents {len(model['agents'])} 件"]
    hooks = model["hooks"]
    if "hooks/hooks.json" not in model["rows"]:
        hooks_note = "hooks/hooks.json は無い"
    else:
        shape = f"hooks/hooks.json は event {len({h['event'] for h in hooks})} 件・hook {len(hooks)} 件"
        if model["local_runtime"]["mode"] == "off":
            hooks_note = f"{shape} (local_runtime が off なので hook は配らない)"
            warnings.append(
                "local_runtime が off なので、hooks/hooks.json の hook と手元の script は MCP の利用者に配りません"
                f" (理由: {model['local_runtime']['reason']})"
            )
        else:
            unreachable = model["codex_unreachable"]
            hooks_note = f"{shape} (runtime pack で配る。Codex に写せない hook は {len(unreachable)} 件)"
            if unreachable:
                warnings.append(
                    f"Codex に写せない hook が {len(unreachable)} 件 (event・field・tool が Codex に無い。"
                    "runtime pack の manifest.json の hooks.codexUnreachable に載り、prepare_runtime が利用者に見せる)"
                )
    return _check("MR-008", "pass", f"{'・'.join(counts)}の頭書きがそろっている。{hooks_note}")


def check_plugin(plugin_dir: Path, repo_root: Path, catalog: dict | None, check_catalog: bool,
                 codex_map: dict | None = None) -> dict:
    slug = plugin_dir.name
    checks: list[dict] = []
    warnings: list[str] = []
    contract_path = plugin_dir / "references" / "package-contract.json"
    try:
        text = contract_path.read_text(encoding="utf-8") if contract_path.is_file() else None
        route = read_mcp_route(text, slug)
        checks.append(_check("MR-001", "pass", f"route={route['route']}" + ("" if text else " (contract が無いので included)")))
    except (McpRouteError, UnicodeDecodeError) as exc:
        checks.append(_check("MR-001", "fail", str(exc)))
        return {"plugin": slug, "route": None, "checks": checks, "warnings": warnings}

    included = route["route"] == "included"
    na = "excluded のため MCP に載せない"
    model = None
    description = ""
    if not included:
        slug_problem = name_error("plugin", slug)
        for cid in ("MR-002", "MR-003", "MR-005", "MR-007", "MR-008"):
            checks.append(_check(cid, "n/a", na))
        checks.append(_check("MR-004", "fail", slug_problem) if slug_problem else _check("MR-004", "n/a", na))
    else:
        entry = None
        if check_catalog and catalog is not None:
            entry = next((p for p in catalog["plugins"] if isinstance(p, dict) and p.get("slug") == slug), None)
        listed_scripts = entry.get("scripts") if isinstance(entry, dict) else None
        ported = frozenset(s.get("source") for s in listed_scripts if isinstance(s, dict)) if _dict_list(listed_scripts) else frozenset()
        model = build_model(plugin_dir, slug, route, codex_map or load_codex_hook_map(), ported)
        manifest_check = _check_manifest(plugin_dir, slug)
        checks.append(manifest_check)
        checks.append(_check_skills(model))
        checks.append(_check("MR-004", "fail", "; ".join(model["names"])) if model["names"] else _check(
            "MR-004", "pass", f"名前と置き場所が build の規則どおり (ファイル {model['file_count']} 件・skill {len(model['skills'])} 件)"))
        bad = model["not_utf8"]
        checks.append(_check("MR-005", "fail" if bad else "pass",
                             ("UTF-8 で読めない: " + ", ".join(bad)) if bad else "text のファイルはすべて UTF-8"))
        if "guide" not in route:
            checks.append(_check("MR-007", "pass", "guide が無い (skill の説明から例を作る)"))
            warnings.append(
                "guide が無いので、画面には skill の説明から作った例が出ます"
                " (references/package-contract.json の mcp_distribution.guide に、何ができるかと頼み方の例を書けます)"
            )
        else:
            checks.append(_check_guide_skills(plugin_dir, slug, route["guide"], model["skills"]))
        checks.append(_check_local_parts(model, warnings))
        try:
            manifest = json.loads((plugin_dir / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
        # build-bundles と同じ: description が文字列でなければ空として要約を作る。
        description = manifest["description"] if isinstance(manifest, dict) and isinstance(manifest.get("description"), str) else ""

    if not check_catalog:
        checks.append(_check("MR-006", "n/a", "--check-catalog を指定していない"))
    elif catalog is None:
        checks.append(_check("MR-006", "n/a", f"{SERVICE_REL.as_posix()} が無い repo"))
    else:
        blockers = [c["id"] for c in checks if c["status"] == "fail" and c["id"] in ("MR-004", "MR-007", "MR-008")]
        if model is not None and model["heads"]:
            blockers.insert(0, "MR-003")
        if model is not None and not model["manifest_ok"]:
            blockers.insert(0, "MR-002")
        if included and blockers:
            checks.append(_check("MR-006", "n/a", f"{'・'.join(blockers)} の違反があり、build が目録を作れないので照合しない"))
        else:
            checks.append(_check_catalog(slug, included, catalog, model, route, description))
        entry = next((p for p in catalog["plugins"] if isinstance(p, dict) and p.get("slug") == slug), None)
        if included and entry is not None:
            excluded = entry.get("excluded", []) if _dict_list(entry.get("excluded")) else []
            scripts = [e for e in excluded if e.get("kind") == "script" and not str(e.get("path", "")).endswith("/")]
            if scripts:
                how = ("local_runtime が pack なので、runtime pack に入れて prepare_runtime から手元に渡す"
                       if effective_local_runtime(route)["mode"] == "pack"
                       else "local_runtime が off なので MCP からは配らない。プラグインの経路で入れて手元で動かす")
                warnings.insert(0, f"MCP の上では動かない script が {len(scripts)} 件 ({how}。一覧は build/bundles/g4-excluded.md)")
            ported_scripts = entry.get("scripts", [])
            if ported_scripts:
                warnings.insert(1 if scripts else 0, f"TS 版を run_script で出す script が {len(ported_scripts)} 件")
    checks.sort(key=lambda c: c["id"])
    return {"plugin": slug, "route": route["route"], "checks": checks, "warnings": warnings}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="plugin を MCP の経路に載せる前提を確かめる")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd(), help="repo の根 (既定は今の dir)")
    targets = parser.add_mutually_exclusive_group(required=True)
    targets.add_argument("--plugin", type=Path, help="plugins/<name> (repo-root からの相対か絶対)")
    targets.add_argument("--all", action="store_true", help="plugins/ の下の manifest を持つ plugin すべて")
    parser.add_argument("--check-catalog", action="store_true",
                        help="生成済みの目録 (build/bundles/catalog.js・routes.json) と runtime pack とも照合する")
    return parser


def _targets(repo_root: Path, plugin: Path | None) -> list[Path]:
    plugins_dir = repo_root / "plugins"
    if plugin is None:
        if not plugins_dir.is_dir():
            raise InputError(f"{plugins_dir} がありません")
        return [d for d in sorted(plugins_dir.iterdir()) if (d / ".claude-plugin" / "plugin.json").is_file()]
    target = (plugin if plugin.is_absolute() else repo_root / plugin).resolve()
    if not (target / ".claude-plugin" / "plugin.json").is_file():
        raise InputError(f"{target} に .claude-plugin/plugin.json がありません")
    return [target]


def _skipped_dirs(repo_root: Path, catalog: dict | None) -> list[dict]:
    """plugins/ の下で manifest が無い dir (build-bundles も読まず、目録の skippedPlugins に残す)。"""
    out = []
    for d in sorted((repo_root / "plugins").iterdir()):
        if d.name.startswith(".") or not d.is_dir() or (d / ".claude-plugin" / "plugin.json").is_file():
            continue
        row = {"plugin": d.name, "status": "pass", "detail": ".claude-plugin/plugin.json が無いので、plugin として確かめない"}
        if catalog is not None:
            if d.name in catalog["skipped"]:
                row["detail"] += f" (目録の skippedPlugins: {catalog['skipped'][d.name]})"
            else:
                row |= {"status": "fail", "detail": row["detail"] + f"。目録の skippedPlugins にもありません。{REBUILD_HINT}"}
        out.append(row)
    return out


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    repo_root = args.repo_root.resolve()
    try:
        if not repo_root.is_dir():
            raise InputError(f"{repo_root} がありません")
        targets = _targets(repo_root, args.plugin)
        codex_map = load_codex_hook_map()
        catalog = load_catalog(repo_root) if args.check_catalog else None
    except (InputError, OSError, UnicodeDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    results = [check_plugin(t, repo_root, catalog, args.check_catalog, codex_map) for t in targets]
    failed = any(c["status"] == "fail" for r in results for c in r["checks"])
    report = {"status": "", "plugins": results}
    if args.all:
        report["skipped"] = _skipped_dirs(repo_root, catalog)
        failed = failed or any(s["status"] == "fail" for s in report["skipped"])
    report["status"] = "fail" if failed else "pass"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
