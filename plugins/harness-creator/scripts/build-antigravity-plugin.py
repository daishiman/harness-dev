#!/usr/bin/env python3
# /// script
# name: build-antigravity-plugin
# purpose: harness-creator、単体スキル、または複数部品を持つハーネスを Antigravity 用にパッケージ化する。
# inputs:
#   - argv: (--creator | --skill SKILL_DIR | --plugin SOURCE_DIR) --out PLUGIN_DIR
# outputs:
#   - stdout: 配布先、名前、版、およびスキルの検証結果の JSON
#   - stderr: 入力または出力に関するエラー
# requires-python: ">=3.10"
# dependencies: []
# contexts: [A, B]
# network: false
# write-scope: --out の新規ディレクトリとその親の一時ディレクトリ
# ///
"""Antigravity 用のローカル導入パッケージを生成する。"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import runpy
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path(".antigravity-plugin/plugin.json")
BUILDER = Path("skills/run-build-skill")
ENTRY = Path("skills/capability-build")
VALIDATOR = Path("scripts/validate-build-trace.py")
NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
SKILL_BYTES = 24_000
IGNORED = {"__pycache__", ".pytest_cache", ".DS_Store", ".gitkeep"}
SHARED_RESOURCES = (
    "README.md", "LICENSE", "NOTICE", "EVALS.json", "assets", "knowledge", "prompts",
    "references", "rules", "schemas", "scripts", "vendor",
)
NATIVE_COMPONENTS = ("skills", "agents", "rules", "hooks.json", "mcp_config.json")
SCHEMA_URL = "https://antigravity.google/schemas/v1/plugin.json"
DESCRIPTION_CHARS = 1024
# 以下の値の集合は https://antigravity.google/docs/build-plugins と hooks / rules / mcp の各ページに合わせる。
AGENT_MODELS = {"inherit", "flash_lite", "flash", "pro"}
COMMAND_POLICIES = {"off", "auto", "eager", "sandbox"}
AGENT_FLAGS = ("mainAgent", "subagent", "inheritMcp", "inheritCustomizations")
RULE_TRIGGERS = {"always_on", "model_decision", "glob", "manual"}
ALWAYS_ON_RULES = {"AGENTS.md", "GEMINI.md"}
TOOL_EVENTS = {"PreToolUse", "PostToolUse"}
HOOK_EVENTS = {"SessionStart", "PreInvocation", "PostInvocation", "Stop", *TOOL_EVENTS}
HOOK_ROOT_VARIABLE = re.compile(r"\$\{?(?:CLAUDE_PLUGIN_(?:ROOT|DATA)|PLUGIN_ROOT)\b")
SECRET_REFERENCE = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}\Z")
SPDX_EXPRESSION = re.compile(r"[A-Za-z0-9.+-]+(?: (?:AND|OR|WITH) [A-Za-z0-9.+-]+)*\Z")
FRONTMATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)
TOP_KEY = re.compile(r"([A-Za-z][\w-]*):(?:[ \t]+(.*))?\Z")


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_manifest(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"マニフェストの先頭はオブジェクトにしてください: {path}")
    return data


def copy_asset(source: Path, target: Path, *, omit: tuple[str, ...] = ()) -> None:
    if source.is_symlink():
        raise ValueError(f"シンボリックリンクを配布できません: {source}")
    if source.is_dir():
        target.mkdir(parents=True, exist_ok=True)
        for item in sorted(source.iterdir()):
            if item.name in IGNORED or item.name in omit:
                continue
            if item.name.startswith("."):
                raise ValueError(f"隠しファイルまたは隠しディレクトリを配布できません: {item}")
            copy_asset(item, target / item.name)
    elif source.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    else:
        raise ValueError(f"通常のファイルまたはディレクトリを指定してください: {source}")


def exists(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def build_creator(stage: Path) -> dict:
    source = read_manifest(ROOT / ".claude-plugin/plugin.json")
    manifest = {
        "$schema": SCHEMA_URL,
        "name": source["name"],
        "displayName": "Harness Creator",
        "version": source["version"],
        "description": "スキルや複数部品を持つハーネスを作り、導入用プラグインにまとめます。",
        **portable_manifest_fields(source),
    }
    copy_asset(ROOT / "assets/antigravity/capability-build", stage / ENTRY)
    copy_asset(Path(__file__), stage / "scripts" / Path(__file__).name)
    copy_asset(ROOT / "scripts/sync-plugin-platforms.py", stage / "scripts/sync-plugin-platforms.py")
    for resource in (
        VALIDATOR,
        Path("references/capability-manifest.schema.json"),
        Path("templates/ref.md"),
        Path("templates/run.md"),
    ):
        copy_asset(ROOT / BUILDER / resource, stage / ENTRY / "resources" / resource)
    return manifest


def load_validator() -> dict:
    validator_root = ROOT / BUILDER
    if not (validator_root / VALIDATOR).is_file():
        validator_root = ROOT / ENTRY / "resources"
    return runpy.run_path(str(validator_root / VALIDATOR))


def read_skill(skill_file: Path, validator: dict) -> dict:
    text = skill_file.read_text(encoding="utf-8")
    frontmatter = re.match(r"\A---[ \t]*\n.*?\n---[ \t]*\n", text, re.DOTALL)
    if not frontmatter:
        raise ValueError(f"{skill_file.parent.name}: SKILL.md の先頭に YAML frontmatter が必要です。")
    body = text[frontmatter.end():]
    if not body.strip() or len(body.encode("utf-8")) > SKILL_BYTES:
        raise ValueError(
            f"{skill_file.parent.name}: SKILL.md の本文は空欄を避け、{SKILL_BYTES} バイト以内にしてください。"
        )
    data, error = validator["_load_manifest"](skill_file)
    if data is None:
        raise ValueError(error)
    if data.get("name") != skill_file.parent.name:
        raise ValueError("frontmatter の name とスキルのディレクトリ名を揃えてください。")
    if not NAME.fullmatch(data["name"]) or len(data["name"]) > 64:
        raise ValueError("スキル名には 64 文字以内の kebab-case を指定してください。")
    if not isinstance(data.get("description"), str) or not data["description"].strip():
        raise ValueError(f"{data['name']}: description が必要です。")
    if len(data["description"]) > DESCRIPTION_CHARS:
        raise ValueError(f"{data['name']}: description は {DESCRIPTION_CHARS} 文字以内にしてください。")
    return data


def frontmatter_keys(path: Path) -> dict[str, str]:
    """字下げの無い行だけを読み、frontmatter の最上位の key と値を返す。"""
    match = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    fields: dict[str, str] = {}
    for line in (match.group(1).splitlines() if match else ()):
        found = TOP_KEY.match(line)
        if not found:
            continue
        value = (found.group(2) or "").strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].strip()
        fields[found.group(1)] = value
    return fields


def check_agents(stage: Path) -> None:
    for agent in sorted([*stage.glob("agents/*.md"), *stage.glob("agents/*/agent.md")]):
        if agent.name.lower() == "readme.md":
            continue
        shown = agent.relative_to(stage).as_posix()
        fields = frontmatter_keys(agent)
        name = fields.get("name", "")
        if not NAME.fullmatch(name) or len(name) > 64:
            raise ValueError(f"{shown}: frontmatter の name に 64 文字以内の kebab-case を指定してください。")
        if not fields.get("description"):
            raise ValueError(f"{shown}: frontmatter に description が必要です。")
        if "model" in fields and fields["model"] not in AGENT_MODELS:
            raise ValueError(f"{shown}: model は {', '.join(sorted(AGENT_MODELS))} のどれかにしてください。")
        policy = fields.get("commandExecutionPolicy")
        if policy is not None and policy not in COMMAND_POLICIES:
            raise ValueError(
                f"{shown}: commandExecutionPolicy は {', '.join(sorted(COMMAND_POLICIES))} のどれかにしてください。"
            )
        for flag in AGENT_FLAGS:
            if flag in fields and fields[flag].lower() not in {"true", "false"}:
                raise ValueError(f"{shown}: {flag} は true か false にしてください。")


def check_rules(stage: Path) -> None:
    for rule in sorted(stage.glob("rules/*.md")):
        if rule.name in ALWAYS_ON_RULES:
            continue
        shown = rule.relative_to(stage).as_posix()
        fields = frontmatter_keys(rule)
        trigger = fields.get("trigger")
        if trigger not in RULE_TRIGGERS:
            raise ValueError(
                f"{shown}: Antigravity は trigger の無い rule を黙って読み飛ばします。"
                f"frontmatter の trigger に {', '.join(sorted(RULE_TRIGGERS))} のどれかを書くか、"
                "rule でない資料は rules/ の外に置いてください。"
            )
        if trigger == "model_decision" and not fields.get("description"):
            raise ValueError(f"{shown}: trigger が model_decision の rule には description が必要です。")
        if trigger == "glob" and (not fields.get("globs") or fields["globs"].startswith("[")):
            raise ValueError(f"{shown}: globs はカンマ区切りの文字列で書いてください (YAML の配列は読まれません)。")


def check_hook_handler(handler: object, where: str) -> None:
    if not isinstance(handler, dict):
        raise ValueError(f"{where}: handler はオブジェクトにしてください。")
    if handler.get("type", "command") != "command":
        raise ValueError(f"{where}: Antigravity が実行できる handler の type は command だけです。")
    command = handler.get("command")
    if not isinstance(command, str) or not command.strip():
        raise ValueError(f"{where}: command が必要です。")
    if HOOK_ROOT_VARIABLE.search(command):
        raise ValueError(
            f"{where}: 同梱ファイルは hooks.json からの相対パス (./scripts/...) で指定してください。"
            "CLAUDE_PLUGIN_ROOT は Antigravity では設定されず、PLUGIN_ROOT も command へは置換されません。"
        )
    timeout = handler.get("timeout", 30)
    if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout <= 0:
        raise ValueError(f"{where}: timeout は正の整数 (秒) にしてください。")


def check_hooks(path: Path, shown: str) -> None:
    handlers = 0
    for group_name, group in read_manifest(path).items():
        if not isinstance(group, dict):
            raise ValueError(f"{shown} の {group_name}: フックのグループはオブジェクトにしてください。")
        for event, entries in group.items():
            where = f"{shown} の {group_name}.{event}"
            if event == "enabled":
                if not isinstance(entries, bool):
                    raise ValueError(f"{where}: enabled は true か false にしてください。")
                continue
            if event not in HOOK_EVENTS:
                raise ValueError(f"{where}: Antigravity に無いイベントです ({', '.join(sorted(HOOK_EVENTS))})。")
            if not isinstance(entries, list) or not entries:
                raise ValueError(f"{where}: handler の配列が空です。")
            for index, entry in enumerate(entries):
                if event not in TOOL_EVENTS:
                    if isinstance(entry, dict) and ("matcher" in entry or "hooks" in entry):
                        raise ValueError(f"{where}[{index}]: {event} は matcher で包まず handler を直接並べてください。")
                    check_hook_handler(entry, f"{where}[{index}]")
                    handlers += 1
                    continue
                if not isinstance(entry, dict) or not isinstance(entry.get("matcher"), str) \
                        or not isinstance(entry.get("hooks"), list) or not entry["hooks"]:
                    raise ValueError(f"{where}[{index}]: {event} は matcher と hooks の組で handler を包んでください。")
                for position, handler in enumerate(entry["hooks"]):
                    check_hook_handler(handler, f"{where}[{index}].hooks[{position}]")
                    handlers += 1
    if not handlers:
        raise ValueError(f"{shown}: フックの定義がありません。")


def check_mcp(path: Path, shown: str) -> None:
    config = read_manifest(path)
    if "variables" in config:
        raise ValueError(f"{shown}: variables は各サーバーの定義の中に置いてください。")
    servers = config.get("mcpServers")
    if not isinstance(servers, dict) or not servers:
        raise ValueError(f"{shown}: MCP サーバーの定義がありません。")
    for name, server in servers.items():
        where = f"{shown} の {name}"
        if not isinstance(server, dict):
            raise ValueError(f"{where}: サーバーの定義はオブジェクトにしてください。")
        if any(key in server for key in ("httpUrl", "sseUrl")) or server.get("type") == "sse":
            raise ValueError(f"{where}: Antigravity は SSE と httpUrl / sseUrl を受け付けません。serverUrl を使ってください。")
        transports = [key for key in ("command", "serverUrl", "url") if key in server]
        if len(transports) != 1 or not isinstance(server[transports[0]], str) or not server[transports[0]].strip():
            raise ValueError(f"{where}: command (stdio) か serverUrl (HTTP) のどちらか 1 つだけを指定してください。")
        env = server.get("env", {})
        if not isinstance(env, dict):
            raise ValueError(f"{where}: env はオブジェクトにしてください。")
        if {"PLUGIN_ROOT", "PLUGIN_DATA"} & set(env):
            raise ValueError(f"{where}: env に PLUGIN_ROOT と PLUGIN_DATA を書かないでください (Antigravity が渡します)。")
        secret = server.get("oauth", {}).get("clientSecret") if isinstance(server.get("oauth"), dict) else None
        if secret is not None and not (isinstance(secret, str) and SECRET_REFERENCE.fullmatch(secret)):
            raise ValueError(f"{where}: oauth.clientSecret は値を書かず ${{変数名}} で参照してください。")
        if "CLAUDE_PLUGIN_" in json.dumps(server):
            raise ValueError(f"{where}: CLAUDE_PLUGIN_ROOT などは Antigravity で設定されません。${{PLUGIN_ROOT}} を使ってください。")
        variables = server.get("variables", [])
        if not isinstance(variables, list) or any(
            not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip()
            for item in variables
        ):
            raise ValueError(f"{where}: variables は name を持つオブジェクトの配列にしてください。")


def portable_manifest_fields(claude: dict) -> dict:
    """Claude のマニフェストから、Antigravity の schema にもある任意項目だけを写す。"""
    fields: dict = {}
    author = claude.get("author")
    if isinstance(author, str) and author.strip():
        fields["author"] = author
    elif isinstance(author, dict):
        picked = {
            key: value for key, value in author.items()
            if key in ("name", "email", "url") and isinstance(value, str) and value.strip()
        }
        if not picked.get("url", "https://").startswith("https://"):
            picked.pop("url")
        if picked.get("name"):
            fields["author"] = picked
    for key in ("homepage", "repository"):
        value = claude.get(key)
        if isinstance(value, str) and value.startswith("https://"):
            fields[key] = value
    license_id = claude.get("license")
    if isinstance(license_id, str) and SPDX_EXPRESSION.fullmatch(license_id):
        fields["license"] = license_id
    keywords = claude.get("keywords")
    if isinstance(keywords, list) and keywords and all(isinstance(item, str) and item.strip() for item in keywords):
        fields["keywords"] = keywords
    return fields


def build_skill(source: Path, stage: Path) -> tuple[dict, dict]:
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f"実在するスキルのディレクトリを指定してください: {source}")
    bundled = stage / "skills" / source.name
    copy_asset(source, bundled)
    skill_file = bundled / "SKILL.md"
    validator = load_validator()
    data = read_skill(skill_file, validator)
    valid, kind, findings = validator["validate_manifest"](data, manifest_path=skill_file)
    if not valid or kind != "skill":
        raise ValueError("スキルの CapabilityManifest 検証に失敗しました: " + ", ".join(findings))
    manifest = {"$schema": SCHEMA_URL, **{key: data[key] for key in ("name", "version", "description")}}
    receipt = {
        "validator": "validate-build-trace.py --manifest",
        "valid": True,
        "kind": kind,
        "skill": skill_file.relative_to(stage).as_posix(),
        "sha256": hashlib.sha256(skill_file.read_bytes()).hexdigest(),
    }
    return manifest, receipt


def preserve_source_contracts(source: Path, native: Path, stage: Path) -> None:
    """明示された共有スキルとエージェント契約を、ネイティブ定義から読める場所に置く。"""
    plan = native / "source-contracts.json"
    if not exists(plan):
        return
    if plan.is_symlink():
        raise ValueError(f"シンボリックリンクを配布元に指定できません: {plan}")
    contract = read_manifest(plan)
    if set(contract) - {"skills", "agents", "local_intelligence", "required_files"}:
        raise ValueError(f"未対応の契約種別があります: {plan}")
    required_files = contract.get("required_files", [])
    if not isinstance(required_files, list) or any(
        not isinstance(name, str) or not name.strip() for name in required_files
    ):
        raise ValueError(f"required_files は相対パスの配列にしてください: {plan}")
    for name in required_files:
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts or not (stage / relative).is_file():
            raise ValueError(f"Antigravity の配布に必要なファイルがありません: {name}")
    local_intelligence = contract.get("local_intelligence", False)
    if not isinstance(local_intelligence, bool):
        raise ValueError(f"local_intelligence は true か false を指定してください: {plan}")
    for kind in ("skills", "agents"):
        names = contract.get(kind, [])
        if not isinstance(names, list) or any(
            not isinstance(name, str) or not NAME.fullmatch(name) for name in names
        ) or len(names) != len(set(names)):
            raise ValueError(f"{kind} は重複のない kebab-case の配列にしてください: {plan}")
        for name in names:
            if kind == "skills":
                relative = Path("skills") / name / "SKILL.md"
                original = source / relative
                reference = stage / relative.with_name("shared-skill-contract.md")
                if not (native / relative).is_file() or exists(reference):
                    raise ValueError(f"スキル契約用の上書きが無いか、参照ファイル名が重複しています: {relative}")
                copy_asset(original, reference)
            else:
                relative = Path("agents") / f"{name}.md"
                original = source / relative
                projected = stage / relative
                if not (native / relative).is_file() or not original.is_file() or original.is_symlink():
                    raise ValueError(f"共有契約と Antigravity の定義の両方が必要です: {relative}")
                text = original.read_text(encoding="utf-8")
                header = FRONTMATTER.match(text)
                if not header:
                    raise ValueError(f"エージェントの frontmatter がありません: {original}")
                combined = projected.read_text(encoding="utf-8").rstrip() + "\n\n" + text[header.end():].lstrip()
                projected.write_text(combined, encoding="utf-8")
    if local_intelligence:
        provider = source.parent / "skill-governance-adapters"
        if provider.is_symlink():
            raise ValueError(f"シンボリックリンクを依存プラグインに指定できません: {provider}")
        identity = read_manifest(provider / ".claude-plugin/plugin.json")
        if identity.get("name") != provider.name or not isinstance(identity.get("version"), str):
            raise ValueError(f"依存プラグインの名前と版を確認できません: {provider}")
        bundled = stage / "vendor" / provider.name
        if exists(bundled):
            raise ValueError(f"配布先が重複しています: {bundled}")
        for filename in ("build-external-intelligence.py", "build-external-intelligence-runtime.py"):
            copy_asset(provider / "scripts" / filename, bundled / "scripts" / filename)
        write_json(bundled / "plugin.json", {"name": provider.name, "version": identity["version"]})


def build_plugin(source: Path, stage: Path, claude: dict) -> dict:
    """共通資産に、同じハーネス内で作成した Antigravity 専用の部品を重ねる。"""
    manifest = {key: claude[key] for key in ("name", "version", "description")}
    if manifest["name"] != source.name or not NAME.fullmatch(source.name) or len(source.name) > 64:
        raise ValueError("プラグイン名はディレクトリ名と一致する 64 文字以内の kebab-case にしてください。")
    if any(not isinstance(value, str) or not value.strip() for value in manifest.values()):
        raise ValueError("プラグインには name・version・description が必要です。")
    native = source / ".antigravity-plugin"
    if native.is_symlink():
        raise ValueError(f"シンボリックリンクを配布元に指定できません: {native}")
    required = []
    for command in sorted((source / "commands").glob("*.md")):
        if command.name.lower() != "readme.md":
            required.append(Path("skills") / command.stem / "SKILL.md")
    for agent in sorted((source / "agents").glob("*.md")):
        if agent.name.lower() != "readme.md":
            required.append(Path("agents") / agent.name)
    for agent in sorted((source / "agents").glob("*/agent.md")):
        required.append(agent.relative_to(source))
    legacy_hooks = source / "hooks/hooks.json"
    hook_definition = claude.get("hooks")
    if hook_definition == "./hooks/hooks.json" or hook_definition is None:
        hook_definition = read_manifest(legacy_hooks).get("hooks") if legacy_hooks.is_file() else hook_definition
    if hook_definition:
        required.append(Path("hooks.json"))
    legacy_mcp = source / ".mcp.json"
    if claude.get("mcpServers") or (legacy_mcp.is_file() and read_manifest(legacy_mcp).get("mcpServers")):
        required.append(Path("mcp_config.json"))
    missing = [str(native / path) for path in required if not (native / path).is_file()]
    if missing:
        raise ValueError("実行形式が異なる部品の Antigravity 定義が必要です: " + ", ".join(missing))

    for name in (*SHARED_RESOURCES, "skills"):
        if exists(source / name):
            copy_asset(source / name, stage / name)
    # Antigravity はルートの workflows/ を読み込まず、厳格検証でも警告する。
    # 共有手順はスキルから参照できる資料として配布する。
    for original, destination in (
        ("workflows", "references/workflows"),
        ("commands", "references/source-commands"),
        ("plugin-composition.yaml", "references/source-plugin-composition.yaml"),
    ):
        if exists(source / original):
            if exists(stage / destination):
                raise ValueError(f"{source / original} の配布先が重複しています: {destination}")
            copy_asset(source / original, stage / destination)
    if exists(source / "hooks"):
        copy_asset(source / "hooks", stage / "hooks", omit=("hooks.json", "codex-hooks.json"))
    for name in NATIVE_COMPONENTS:
        if exists(native / name):
            copy_asset(native / name, stage / name)
    preserve_source_contracts(source, native, stage)
    if (stage / "hooks.json").is_file():
        check_hooks(stage / "hooks.json", str(native / "hooks.json"))
    if (stage / "mcp_config.json").is_file():
        check_mcp(stage / "mcp_config.json", str(native / "mcp_config.json"))
    check_agents(stage)
    check_rules(stage)
    manifest = {"$schema": SCHEMA_URL, **manifest, **portable_manifest_fields(claude)}
    validator = load_validator()
    for skill_file in sorted((stage / "skills").glob("*/SKILL.md")):
        read_skill(skill_file, validator)
    write_json(stage / MANIFEST, manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    targets = parser.add_mutually_exclusive_group(required=True)
    targets.add_argument("--creator", action="store_true", help="harness-creator から初稿作成入口を出力する")
    targets.add_argument("--skill", type=Path, help="SKILL.md を含む単体スキルを出力する")
    targets.add_argument("--plugin", type=Path, help="共通資産から Antigravity 用のハーネスを出力する")
    parser.add_argument("--out", type=Path, required=True, help="新規の配布ディレクトリ")
    args = parser.parse_args()
    out = args.out.absolute()
    try:
        if out.exists() or out.is_symlink():
            raise ValueError(f"出力先はすでに存在します: {out}")
        source_arg = args.skill or args.plugin
        source = source_arg.absolute() if source_arg is not None else None
        if source is not None and out.resolve().is_relative_to(source.resolve()):
            raise ValueError("スキルの配下を配布先に指定できません。")
        if args.creator and (ROOT / MANIFEST).is_file():
            raise ValueError("--creator は harness-creator のソースから実行してください。")
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".antigravity-", dir=out.parent) as temporary:
            stage = Path(temporary) / "plugin"
            stage.mkdir()
            if args.creator:
                manifest = build_creator(stage)
                receipt = None
            elif args.plugin:
                if source.is_symlink():
                    raise ValueError(f"シンボリックリンクを配布元に指定できません: {source}")
                manifest = build_plugin(source, stage, read_manifest(source / ".claude-plugin/plugin.json"))
                receipt = None
            else:
                manifest, receipt = build_skill(source, stage)
            write_json(stage / MANIFEST, manifest)
            lock = out.with_name(f".{out.name}.antigravity-lock")
            lock.touch(exist_ok=False)
            try:
                if out.exists() or out.is_symlink():
                    raise ValueError(f"出力先はすでに存在します: {out}")
                stage.rename(out)
            finally:
                lock.unlink()
        result = {**manifest, "path": str(out)}
        if receipt is not None:
            result["capability_validation"] = receipt
        print(json.dumps(result, ensure_ascii=False))
    except (KeyError, OSError, ValueError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    raise SystemExit(main())
