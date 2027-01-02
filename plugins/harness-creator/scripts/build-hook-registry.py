#!/usr/bin/env python3
# /// script
# name: build-hook-registry
# purpose: plugins/*/hooks/hooks.json (Claude 側の正本) と native-surfaces.toml の codex_matcher を入力として、(1) hook-router が読む .codex/hooks/registry.json と、その router を呼ぶ .codex/hooks.json の managed entry、(2) Codex の manifest の hooks が ./hooks/codex-hooks.json を指す plugin の hooks/codex-hooks.json を、同じ写し方 (validate-mcp-route.py の codex_hook_of) で決定論生成する。Codex は有効にした plugin の hooks を自分で読むので (codex_plugins_build.md 861-916)、(1) は plugin を有効にしていない利用者への配達経路で、有効にしている plugin の hook は router が実行時に飛ばす。
# inputs:
#   - argv: --repo-root PATH [--apply|--check|--dry-run(既定 check)] [--json]
#   - file: references/codex-hook-map.json (Claude と Codex の event・tool の対応表の正本)
#   - file: scripts/validate-mcp-route.py (import して使う。hooks.json の読み方と Codex への写し方の規則)
#   - file: scripts/check-native-surface-parity.py (import して使う。command の root 変数の揃え方)
#   - file: scripts/sync-plugin-platforms.py (import して使う。hooks/codex-hooks.json の root 変数を Codex manifest の正規形に揃える)
#   - file: plugins/*/native-surfaces.toml ([[hooks]] の codex_matcher)、plugins/*/.codex-plugin-overrides.json (hooks)
# outputs:
#   - stdout: 状態文字列 (既定) / JSON report (--json)。drift path・Codex で動かない (一部だけ動く) handler。
#   - write: .codex/hooks/registry.json 全体・.codex/hooks.json の managed entry のみ・plugins/*/hooks/codex-hooks.json 全体 (atomic replace)。foreign handler (bd 等) は温存。
#   - exit: 0=synced/noop / 1=drift / 3=contract invalid
# contexts: [C, E]
# network: false
# write-scope: .codex/hooks/registry.json / .codex/hooks.json (managed entry のみ) / plugins/*/hooks/codex-hooks.json (overrides の hooks がそれを指す plugin だけ)
# dependencies: []
# requires-python: ">=3.11"
# ///
"""Project per-plugin Claude hooks onto Codex, in two places that share one rule.

Codex reads an enabled plugin's own hooks (the manifest's ``hooks``, or
``hooks/hooks.json`` when the manifest names none).  A plugin whose Codex
matcher must differ from Claude's points its Codex manifest at a generated
``hooks/codex-hooks.json``.  Users who have not enabled the plugin still get the
hooks through the project-layer hook-router, whose registry is written here by
the same function; the router skips plugins Codex already runs, so a handler
never runs twice.  Every handler that cannot reach Codex is reported.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import tempfile
import tomllib
from pathlib import Path

ROUTER_REL = "plugins/harness-creator/scripts/hook-router.py"
REGISTRY_REL = ".codex/hooks/registry.json"
CODEX_HOOKS_REL = ".codex/hooks.json"
MARKER = "# harness-managed:hook-router"
# Codex の manifest の hooks がこれを指す plugin にだけ hooks/codex-hooks.json を作る (opt-in。指していない
# plugin の manifest と hooks/hooks.json は変えない)。値は .codex-plugin-overrides.json の hooks で決める。
OVERRIDES_FILE = ".codex-plugin-overrides.json"
CODEX_PLUGIN_HOOKS_REF = "./hooks/codex-hooks.json"
CODEX_PLUGIN_HOOKS_NOTE = ("生成物。hooks/hooks.json と native-surfaces.toml の codex_matcher から "
                           "plugins/harness-creator/scripts/build-hook-registry.py が作る。手で編集しない。")

# Claude と Codex の event・tool の対応表の正本は references/codex-hook-map.json。写し方の規則 (matcher の訳・
# Codex に無い event と field の除外・event ごとの timeout の上限) は自分で持たず、validate-mcp-route.py の
# codex_hook_of を使う。これは services/plugin-mcp の build (scripts/mcp-route.ts の codexHookSettings) の写しで、
# tests/test_validate_mcp_route.py と tests/test_build_hook_registry.py が mcp-route-cases.json の codexHooks の表で照らす。
# この script が足すのは、repo の hook-router が読む registry の形だけ:
#   - entry の id と products (どのホストの router が実行するか)。
#   - Codex で timeout が Claude と違う (上限で切り詰めた) hook は、Codex 用の entry を別に作る (id の末尾 :codex-timeout)。
#   - PreToolUse の skill 起動 guard は、Codex で UserPromptSubmit の entry として作る (id の末尾 :codex-skill-invocation)。
CODEX_HOOK_MAP_PATH = Path(__file__).resolve().parents[1] / "references" / "codex-hook-map.json"
RULES_PATH = Path(__file__).resolve().parent / "validate-mcp-route.py"
PARITY_PATH = Path(__file__).resolve().parent / "check-native-surface-parity.py"

# codex_unreachable の reason (registry の語)。キーは codex_hook_of の reason。
UNREACHABLE_REASONS = {
    "event": "event-unsupported-on-codex",
    "field": "handler-field-unsupported-on-codex",
    "tool": "no-codex-tool-equivalent",
}


class ContractError(Exception):
    pass


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ContractError(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RULES = _load_module("validate_mcp_route", RULES_PATH)
# native-surfaces.toml の command ($CLAUDE_PLUGIN_ROOT) と hooks.json の command (${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}})
# を同じ hook と見る揃え方。parity の検査と同じ関数を使い、「同じ hook」の意味を 2 つに割らない。
canonical_command = _load_module("check_native_surface_parity", PARITY_PATH)._canonical_hook_command
# hooks/codex-hooks.json は Codex の manifest が指す hook file なので、sync-plugin-platforms.py --apply も
# plugin root の変数を ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}} に揃えて書き直す。同じ関数で揃えてから書き、
# 2 つの生成器が同じ file を交互に書き換えない (どちらの --check も緑になる 1 つの不動点にする)。
normalize_root_variables = _load_module(
    "sync_plugin_platforms", Path(__file__).resolve().parent / "sync-plugin-platforms.py"
)._normalize_hook_root_variables


def load_codex_hook_map(path: Path = CODEX_HOOK_MAP_PATH) -> dict:
    """対応表を読み、形を確かめる (validate-mcp-route.py と同じ確かめ方)。読めなければ ContractError。"""
    try:
        return RULES.load_codex_hook_map(path)
    except RULES.InputError as exc:
        raise ContractError(str(exc)) from exc


try:
    CODEX_MAP = load_codex_hook_map()
except ContractError as _exc:  # import 時に落とさず、run() で exit 3 にする
    CODEX_MAP: dict = {}
    _MAP_ERROR: ContractError | None = _exc
else:
    _MAP_ERROR = None


def translate_matcher(matcher: str) -> tuple[str, list[str]]:
    """Claude の tool matcher を Codex の tool 名へ翻訳する (validate-mcp-route.py の translate_codex_matcher)。

    戻り値は (Codex matcher, 到達不能だった Claude tool 名)。すべての選択肢が
    到達不能なら matcher は空文字になる。collect_entries は使わず (codex_hook_of が訳す)、試験が訳だけを見るのに使う。
    """
    t = RULES.translate_codex_matcher(matcher, CODEX_MAP)
    return t["matcher"] or "", t["unreachable"]


def _router_matcher(matcher: str) -> str:
    """hook-router は空の matcher を「このホストでは動かない」と読むので、どれにも当たる matcher は .* と書く。"""
    return ".*" if matcher in RULES.MATCH_ALL else matcher


def load_codex_matchers(repo: Path) -> dict[tuple[str, str, str, str], str]:
    """plugins/*/native-surfaces.toml の [[hooks]] のうち、codex_matcher を持つ plugin 配達の hook。

    キーは (owner の plugin, event, Claude の matcher, root 変数を揃えた command)、値は codex_matcher。
    codex_matcher は Codex に渡す matcher そのもので、Codex の tool 名で書く (写しても変わらないこと)。
    Claude では成功応答に exit code が無いので成功時の Bash を拾わず、Codex には PostToolUseFailure が
    無いので成功時の Bash を拾う、のように、当てたい tool が 2 つのホストで違う hook に使う。
    delivery = "project" の hook は hooks.json に無く、sync-codex-project-settings.py が codex_matcher を読む。
    """
    table: dict[tuple[str, str, str, str], str] = {}
    for path in sorted((repo / "plugins").glob("*/native-surfaces.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
            raise ContractError(f"cannot read {path}: {exc}") from exc
        hooks = data.get("hooks", [])
        if not isinstance(hooks, list) or not all(isinstance(h, dict) for h in hooks):
            raise ContractError(f"{path.relative_to(repo)}: [[hooks]] は table の配列にしてください")
        for hook in hooks:
            if "codex_matcher" not in hook or hook.get("delivery") != "plugin":
                continue
            where = f"{path.relative_to(repo)}: hook {hook.get('id')}"
            cm = hook["codex_matcher"]
            if not isinstance(cm, str) or not cm:
                raise ContractError(f"{where}: codex_matcher は空でない文字列にしてください")
            fields = {k: hook.get(k, "" if k == "matcher" else None) for k in ("owner", "event", "matcher", "command")}
            bad = [k for k, v in fields.items() if not isinstance(v, str) or (k != "matcher" and not v)]
            if bad:
                raise ContractError(f"{where}: {', '.join(bad)} を文字列で書いてください")
            if "codex" not in hook.get("products", []):
                raise ContractError(f"{where}: codex_matcher を書いた hook は products に codex を入れてください")
            if fields["event"] not in CODEX_MAP["codexEvents"]:
                raise ContractError(f"{where}: event {fields['event']} は Codex に無いので codex_matcher は使われません")
            if fields["event"] in CODEX_MAP["toolScopedEvents"]:
                t = RULES.translate_codex_matcher(cm, CODEX_MAP)
                if t["unreachable"] or t["matcher"] != cm:
                    raise ContractError(
                        f"{where}: codex_matcher {cm!r} は Codex の tool 名で書いてください "
                        f"(写すと {t['matcher']!r}、Codex に無い名前 {t['unreachable']})")
            key = (fields["owner"], fields["event"], fields["matcher"], canonical_command(fields["command"]))
            if key in table:
                raise ContractError(f"{where}: 同じ (owner, event, matcher, command) の hook が 2 つあります")
            table[key] = cm
    return table


def scan_plugins(repo: Path) -> list[tuple[str, str, list[dict], list[dict]]]:
    """plugins/*/hooks/hooks.json を読む。plugin ごとに (plugin, 文, hook の一覧, Codex へ写すときの hook の一覧)。

    hooks.json の形は build と同じ規則 (validate-mcp-route.py の normalize_hooks) で確かめる。Codex へ写すときの
    hook は、native-surfaces.toml に codex_matcher がある hook だけ matcher を差し替えた写し。どの hooks.json の
    handler にも当たらない codex_matcher は ContractError (書き間違いを黙って捨てない)。
    """
    codex_matchers = load_codex_matchers(repo)
    used: set[tuple[str, str, str, str]] = set()
    scanned = []
    for hooks_path in sorted((repo / "plugins").glob("*/hooks/hooks.json")):
        plugin = hooks_path.parents[1].name
        try:
            text = hooks_path.read_text(encoding="utf-8")
            hooks = RULES.normalize_hooks(text, plugin)
        except (OSError, UnicodeDecodeError) as exc:
            raise ContractError(f"cannot read {hooks_path}: {exc}") from exc
        except RULES.McpRouteError as exc:
            raise ContractError(str(exc)) from exc
        codex_hooks = []
        for hook in hooks:
            key = (plugin, hook["event"], hook["matcher"], canonical_command(hook["command"]))
            if key in codex_matchers:
                used.add(key)
                hook = {**hook, "matcher": codex_matchers[key]}
            codex_hooks.append(hook)
        scanned.append((plugin, text, hooks, codex_hooks))
    for owner, event, matcher, command in sorted(set(codex_matchers) - used):
        raise ContractError(
            f"plugins/{owner}/native-surfaces.toml: codex_matcher の hook ({event} matcher={matcher!r} "
            f"command={command!r}) が plugins/{owner}/hooks/hooks.json にありません")
    return scanned


def collect_entries(repo: Path, scanned: list | None = None) -> tuple[list[dict], list[dict]]:
    """plugins/*/hooks/hooks.json を registry entry 群へ正規化する。

    どの handler も、Codex の router に載る (自身・:codex-timeout・:codex-skill-invocation のどれか) か、
    codex_unreachable に出るかのどちらかになる。一部の tool だけ Codex に無いときは両方 (codex_unreachable の
    projected が true)。Claude 側の matcher は hooks.json のまま、Codex 側は codex_matcher があればそれを写す。
    """
    entries: list[dict] = []
    unreachable: list[dict] = []
    for plugin, text, hooks, codex_hooks in (scan_plugins(repo) if scanned is None else scanned):
        groups_of = json.loads(text)["hooks"]
        by_event: dict[str, list[tuple[dict, dict]]] = {}
        for hook, codex_hook in zip(hooks, codex_hooks):
            by_event.setdefault(hook["event"], []).append((hook, codex_hook))
        for event in sorted(by_event):
            written = iter(by_event[event])  # normalize_hooks は group・handler を書いた順に並べる
            for group_index, group in enumerate(groups_of[event]):
                for handler_index in range(len(group["hooks"])):
                    hook, codex_hook = next(written)
                    entry = {
                        "id": f"{plugin}:{event}:{group_index}:{handler_index}",
                        "plugin": plugin,
                        "event": event,
                        "tool_scoped": event in CODEX_MAP["toolScopedEvents"],
                        "matcher": {"claude": _router_matcher(hook["matcher"]), "codex": ""},
                        "scope": {},
                        "command": hook["command"],
                        "timeout": hook.get("timeout"),
                        "async": bool(hook.get("async")),
                        "products": ["claude"],
                    }
                    entries.append(entry)
                    projected, missed = RULES.codex_hook_of(codex_hook, CODEX_MAP)
                    if projected is not None:
                        codex_matcher, handler = projected
                        if handler.get("timeout") == entry["timeout"]:
                            entry["matcher"]["codex"] = _router_matcher(codex_matcher)
                            entry["products"].append("codex")
                        else:
                            entries.append(codex_timeout_entry(entry, _router_matcher(codex_matcher), handler["timeout"]))
                    dead = missed["tools"] if missed is not None and missed["reason"] == "tool" else []
                    companion = skill_invocation_companion(entry, dead)
                    if companion is not None:
                        entries.append(companion)
                        continue
                    if missed is not None:
                        item = {"id": entry["id"], "reason": UNREACHABLE_REASONS[missed["reason"]], "tools": dead}
                        if "fields" in missed:
                            item["fields"] = missed["fields"]
                        item["projected"] = missed["projected"]
                        unreachable.append(item)
    return entries, unreachable


def codex_timeout_entry(entry: dict, codex_matcher: str, timeout: float) -> dict:
    """Codex で timeout の上限がある event (codex-hook-map.json の eventTimeoutMaxSeconds) の、Codex 用の entry。

    hook-router は entry の timeout をホストに関係なく使うので、Claude の timeout を変えないよう entry を分ける。
    """
    derived = json.loads(json.dumps(entry))
    derived.update({
        "id": entry["id"] + ":codex-timeout",
        "matcher": {"claude": "", "codex": codex_matcher},
        "timeout": timeout,
        "products": ["codex"],
        "derived_from": entry["id"],
    })
    return derived


# Codex に skill/subagent の tool は存在せず、skill はプロンプト内の `$skill-name`
# で起動される。よって「skill 実行の直前に走る guard」は UserPromptSubmit でしか
# 拾えない。PreToolUse に限って companion を生成するのは、事前判定という意味が
# 保たれるのがこの向きだけだから (PostToolUse+Skill = 実行後は Codex に相当機構が
# 無く、companion を作ると発火時点が変わって嘘になる)。
# matcher が Skill|Task|Agent のように Codex の Agent (spawn_agent) に届く選択肢を
# 含むときも、Skill の起動は Codex に届かないまま残るので companion を作る。
SKILL_INVOCATION_TOOLS = {"Skill", "Task"}


def skill_invocation_companion(entry: dict, dead: list[str]) -> dict | None:
    if entry["event"] != "PreToolUse":
        return None
    if not dead or not set(dead) <= SKILL_INVOCATION_TOOLS:
        return None
    if "codex" in entry["products"] and "Skill" not in dead:
        return None
    companion = json.loads(json.dumps(entry))
    companion.update({
        "id": entry["id"] + ":codex-skill-invocation",
        "event": "UserPromptSubmit",
        "tool_scoped": False,
        "matcher": {"claude": "", "codex": ".*"},
        # skills スコープの fail-closed 規則により、skill 名を特定できない
        # 通常プロンプトでは発火しない。
        "scope": {"skills": ["*"]},
        "products": ["codex"],
        "derived_from": entry["id"],
    })
    return companion


def desired_registry(entries: list[dict], unreachable: list[dict]) -> str:
    doc = {
        "schema_version": 1,
        "generated_by": "plugins/harness-creator/scripts/build-hook-registry.py",
        "note": "生成物。編集は plugins/*/hooks/hooks.json 側で行い make hook-registry で再生成する。",
        "entries": entries,
        "codex_unreachable": unreachable,
    }
    return json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def router_command(event: str) -> str:
    """Codex は hook を session の cwd で実行するので、repo の下の directory から始めても届くよう git の root から
    辿る (codex_hooks.md「Commands run with the session cwd」「prefer resolving from the git root」)。印は event を
    含めず 1 つにする (どの event の router も同じ印で取り除き、入れ直す)。"""
    return f'python3 "$(git rev-parse --show-toplevel)/{ROUTER_REL}" --event {event} --host codex {MARKER}'


def router_handler(event: str) -> dict:
    """router の handler。SessionEnd・Interrupt は既定 1 秒・上限 3 秒 (codex_hooks.md「Notes」) なので、
    その event では上限 (codex-hook-map.json の eventTimeoutMaxSeconds) を明示する。"""
    handler = {"type": "command", "command": router_command(event)}
    limit = CODEX_MAP["eventTimeoutMaxSeconds"].get(event)
    if limit is not None:
        handler["timeout"] = limit
    return handler


def desired_codex_hooks(existing: dict, entries: list[dict]) -> dict:
    """Router entry だけを再生成し、foreign handler (bd 等) は温存する。"""
    desired = json.loads(json.dumps(existing))
    hooks_obj = desired.setdefault("hooks", {})
    if not isinstance(hooks_obj, dict):
        raise ContractError(".codex/hooks.json hooks must be an object")
    # 既存の router entry を全撤去してから、必要な event だけ入れ直す。
    for event in list(hooks_obj):
        kept_groups = []
        for group in hooks_obj[event]:
            handlers = [h for h in group.get("hooks", []) if MARKER not in h.get("command", "")]
            if handlers:
                kept_groups.append({**group, "hooks": handlers})
        if kept_groups:
            hooks_obj[event] = kept_groups
        else:
            hooks_obj.pop(event, None)

    by_event: dict[str, list[dict]] = {}
    for entry in entries:
        if "codex" in entry["products"]:
            by_event.setdefault(entry["event"], []).append(entry)
    for event in sorted(by_event):
        alternatives: list[str] = []
        for entry in by_event[event]:
            for token in entry["matcher"]["codex"].split("|"):
                if token and token not in alternatives:
                    alternatives.append(token)
        # hooks.json 側は粗く受け、正確な絞り込みは router が payload を見て行う。
        group = {"hooks": [router_handler(event)]}
        if alternatives and alternatives != [".*"]:
            group = {"matcher": "|".join(sorted(alternatives)), **group}
        hooks_obj.setdefault(event, []).append(group)
    return desired


def desired_codex_plugin_hooks(repo: Path, scanned: list) -> dict[str, str]:
    """Codex の manifest の hooks が ./hooks/codex-hooks.json を指す plugin の、その file の中身 (repo 相対 path → 文)。

    写し方は registry と同じ codex_hook_of (codex_hook_settings)。違いは registry の形 (id・products・
    :codex-timeout) を持たないことと、:codex-skill-invocation を作れないこと (UserPromptSubmit で skill 名を見て
    絞るのは hook-router の scope の働きで、plain な hooks の file では書けない)。
    """
    hooks_of = {plugin: codex_hooks for plugin, _text, _hooks, codex_hooks in scanned}
    out: dict[str, str] = {}
    for overrides_path in sorted((repo / "plugins").glob(f"*/{OVERRIDES_FILE}")):
        plugin = overrides_path.parent.name
        try:
            overrides = json.loads(overrides_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ContractError(f"cannot read {overrides_path}: {exc}") from exc
        if not isinstance(overrides, dict) or overrides.get("hooks") != CODEX_PLUGIN_HOOKS_REF:
            continue
        if plugin not in hooks_of:
            raise ContractError(f"plugins/{plugin}/{OVERRIDES_FILE}: hooks が {CODEX_PLUGIN_HOOKS_REF} を指すのに "
                                f"plugins/{plugin}/hooks/hooks.json がありません")
        doc = normalize_root_variables({"description": CODEX_PLUGIN_HOOKS_NOTE,
                                        "hooks": RULES.codex_hook_settings(hooks_of[plugin], CODEX_MAP)["settings"]})
        rel = f"plugins/{plugin}/{CODEX_PLUGIN_HOOKS_REF.removeprefix('./')}"
        out[rel] = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    return out


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False)
    try:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    finally:
        handle.close()
    os.replace(handle.name, path)


def run(repo: Path, mode: str) -> tuple[dict, int]:
    if _MAP_ERROR is not None:
        raise _MAP_ERROR
    if not (repo / ROUTER_REL).is_file():
        raise ContractError(f"router missing: {ROUTER_REL}")
    scanned = scan_plugins(repo)
    entries, unreachable = collect_entries(repo, scanned)
    codex_path = repo / CODEX_HOOKS_REL
    existing = json.loads(codex_path.read_text(encoding="utf-8")) if codex_path.is_file() else {"hooks": {}}
    desired = {
        REGISTRY_REL: desired_registry(entries, unreachable),
        CODEX_HOOKS_REL: json.dumps(desired_codex_hooks(existing, entries), ensure_ascii=False,
                                    indent=2, sort_keys=True) + "\n",
        **desired_codex_plugin_hooks(repo, scanned),
    }

    drift = []
    for rel, text in desired.items():
        path = repo / rel
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            drift.append(rel)
    if mode == "apply":
        for rel in drift:
            atomic_write(repo / rel, desired[rel])
        status, code = ("synced" if drift else "noop"), 0
    elif drift and mode == "check":
        status, code = "drift", 1
    else:
        status, code = ("would-sync" if drift else "noop"), 0
    return {
        "status": status,
        "paths": drift,
        "entries": len(entries),
        "codex_reachable": sum(1 for e in entries if "codex" in e["products"]),
        "codex_unreachable": unreachable,
    }, code


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_const", const="apply", dest="mode")
    modes.add_argument("--check", action="store_const", const="check", dest="mode")
    modes.add_argument("--dry-run", action="store_const", const="dry-run", dest="mode")
    parser.set_defaults(mode="check")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report, code = run(Path(args.repo_root).resolve(), args.mode)
    except ContractError as exc:
        print(f"build-hook-registry: {exc}")
        return 3
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{report['status']} entries={report['entries']} "
              f"codex_reachable={report['codex_reachable']} "
              f"codex_unreachable={len(report['codex_unreachable'])}")
        for item in report["codex_unreachable"]:
            names = item["tools"] or item.get("fields", [])
            print(f"  - {item['id']}: {item['reason']}"
                  + (f" ({'|'.join(names)})" if names else "")
                  + (" ※残りは Codex に写した" if item["projected"] else ""))
        for path in report["paths"]:
            print(f"  drift: {path}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
