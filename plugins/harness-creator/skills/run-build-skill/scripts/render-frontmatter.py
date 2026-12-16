#!/usr/bin/env python3
# /// script
# name: render-frontmatter
# purpose: 共通仕様からプラグインの部品を生成する。
# inputs:
#   - argv: --spec FILE --target-dir DIR [--owner NAME]、または --convert-brief FILE
# outputs:
#   - stdout: 生成先の一覧または変換後の仕様 JSON
#   - stderr: 不正な仕様または書き込み先の説明
# contexts: [A, B]
# network: false
# write-scope: --target-dir 内の生成先のみ。既存ファイルは上書きしない。
# dependencies: []
# requires-python: ">=3.10"
# ///
"""brief を共通仕様に変換し、確定した仕様から八種の部品を生成する。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BUILD_ROOT = Path(__file__).resolve().parents[1]
CANON = BUILD_ROOT.parents[1] / "references/harness-calibration-canon.md"
PLACEHOLDER = re.compile(r"\{\{([a-z_]+)\}\}")


_CAPABILITY_PATHS = {
    "skill": "skills/{name}/SKILL.md",
    "agent": "agents/{name}.md",
    "hook": "hooks/{name}.md",
    "command": "commands/{name}.md",
    "plugin-composition": "README.md",
    "prompt": "prompts/{name}.md",
    "workflow": "workflows/{name}.md",
    "mcp": "references/mcp/{name}.md",
}
_SCHEMA_TYPES = {
    "object": dict, "array": list, "string": str, "integer": int,
    "boolean": bool, "null": type(None),
}
_LIMIT_FIELDS = ("time_seconds", "token_limit")
_UNKNOWN_LIMITS = dict.fromkeys(_LIMIT_FIELDS)
_ISSUE_REPORT = ".harness-creator/issues/"
_PORTABLE_MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
_PRODUCTS = ("Claude Code", "Codex", "Antigravity", "Grok")
_LOCALES = {
    "ja": {
        "goal_title": "ゴール",
        "why_title": "理由",
        "completion_title": "完了条件",
        "tools_title": "道具",
        "delegation_title": "委譲",
        "effort_title": "製品の設定",
        "ordered_title": "実行順",
        "boundaries_title": "境界",
        "resources_title": "資源",
        "verification_title": "完了検査",
        "runtime_root_title": "実行時のルートの決め方",
        "runtime_root": "- `runtime_root_policy: host-skill-path` を適用する。Claude Code では `CLAUDE_PLUGIN_ROOT` を使う。\n- Codex・Antigravity・Grok では、ホストが示すこの `SKILL.md` の絶対パスから上へたどり、プラグインの定義ファイルを持つ最も近い祖先を `PLUGIN_ROOT` とする。定義ファイルには `plugin.json`、`.claude-plugin/plugin.json`、`.codex-plugin/plugin.json`、`.antigravity-plugin/plugin.json`、`.grok-plugin/plugin.json` がある。\n- `cwd` は対象の作業場所に使う。置き換える前のプレースホルダが展開されないときは実行を止める。シェルを呼ぶたびに、その中で解決済みの絶対パスを `PLUGIN_ROOT` に入れる。\n- `prompts/` の下のファイルも、このスキルの決まりに従う。",
        "delegation": "別の文脈で進める利益が受け渡しの費用を上回る場合は、担当の名前を決める前に各作業に要る資料と権限で分ける。",
        "default_tools": "ファイル操作や shell など、作業と権限に合う汎用ツールから使う。",
        "effort_note": "選んだモデルが対応する値を設定する。結果が浅い場合は、指示を増やす前に設定を一段変えて、同じ完了条件で測る。",
        "unknown": "未確認",
        "planning_limits": "計画の上限は時間 {time_seconds}（秒）、トークン {token_limit}。代表作業の所要時間と利用量を測って調整する。",
        "hard_limits": "暴走止めの硬い上限は時間 {time_seconds}（秒）、トークン {token_limit}。値を設定した軸については、実行側で上限に達したときに打ち切る。",
        "quick": "上限の中で早さを優先する。",
        "use_budget": "使える資源の範囲で完了条件を満たす。",
        "avoid_stopping": "避けたい止まり方は「{avoid_stopping}」。承認待ちと上限到達のときは実行した内容と未達を返す。",
        "issue_report": "無人実行で行き詰まったときは、作業名・現象・試行を、秘密を省いて `{issue_report}` に記録する。",
        "clock": "実行開始の日付と時刻を時計から取り、長い実行ではそこからの経過時間を確認する。",
        "external_boundary": "外部へ変更を送る場合は対象と承認を確かめる。意図しない通知や公開を避けるため。",
        "secret_boundary": "秘密を扱う場合はホストの資格情報機構に置き、成果物とログへの転記を避ける。配布先から値に触れられないようにするため。",
        "irreversible_boundary": "取り消せない操作の前には、対象と人の承認を確かめる。作業を復元できないため。",
        "rule": "{when}は、{action}。{why}。",
        "verification": "最後に完成物を完了条件と照合する。評価の独立性を保つため、作成を担当した会話と分離した一つの読み取り専用文脈で行う。失敗時は未達の条件、観測結果、再現方法を返す。修正できる項目だけを最大 {max_retries} 回まで直し、当該条件を再検査する。",
        "argument_hint": "<入力>",
        "entrypoint": "起動先は `{entrypoint}`。入力と完了条件を渡して結果を返す。",
        "os_unknown": "OS によって実行する操作が変わる場合は、その操作の前に現在の OS を確かめる。",
        "brief_condition": "この依頼を実行するとき",
        "brief_boundary_reason": "利用者が指定した適用範囲を守るため",
        "brief_constraint_reason": "利用者が指定した条件を満たすため",
        "brief_avoid_stopping": "未達の完了条件を記録せずに完了を宣言する",
    },
    "en": {
        "goal_title": "Goal",
        "why_title": "Why",
        "completion_title": "Completion criteria",
        "tools_title": "Tools",
        "delegation_title": "Delegation",
        "effort_title": "Product settings",
        "ordered_title": "Execution order",
        "boundaries_title": "Boundaries",
        "resources_title": "Resources",
        "verification_title": "Completion check",
        "runtime_root_title": "Runtime root contract",
        "runtime_root": "- Apply `runtime_root_policy: host-skill-path`. In Claude Code, use `CLAUDE_PLUGIN_ROOT`.\n- In Codex, Antigravity, and Grok, walk up from the absolute `SKILL.md` path supplied by the host and use the closest ancestor with a plugin manifest as `PLUGIN_ROOT`. Manifest locations include `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.antigravity-plugin/plugin.json`, and `.grok-plugin/plugin.json`.\n- Use `cwd` for the task's working directory. Stop if a literal placeholder has not been resolved. Set `PLUGIN_ROOT` to the resolved absolute path inside each shell invocation.\n- Files under `prompts/` inherit this contract.",
        "delegation": "Delegate when working in separate contexts is worth the handoff. Split the work by the context and permissions each part needs.",
        "default_tools": "Start with general-purpose tools that fit the task and its permissions, such as file operations or the shell.",
        "effort_note": "Use an effort level supported by the selected model. When the result lacks depth, measure one higher level against the same criteria before adding instructions.",
        "unknown": "unverified",
        "planning_limits": "The planning caps are {time_seconds} seconds and {token_limit} tokens. Adjust them based on recorded time and usage for representative work.",
        "hard_limits": "The hard caps that stop runaway execution are {time_seconds} seconds and {token_limit} tokens. Stop execution when a configured cap is reached.",
        "quick": "Prioritize speed within the available limits.",
        "use_budget": "Use the available budget to meet the completion criteria.",
        "avoid_stopping": "Avoid stopping as follows: {avoid_stopping}. While awaiting approval or when reaching a cap, report what ran and what is incomplete.",
        "issue_report": "If an unattended run gets stuck, write the task, problem, and attempts to `{issue_report}` with secrets omitted.",
        "clock": "Record the current date and start time, then check the elapsed time during long runs.",
        "external_boundary": "Check the destination and approval before sending external changes to avoid unintended notifications or publication.",
        "secret_boundary": "Use the host's credential store for secrets and keep them out of artifacts and logs to prevent disclosure.",
        "irreversible_boundary": "Verify the target and obtain human approval before irreversible operations because the work cannot be restored.",
        "rule": "When {when}, {action}. {why}.",
        "verification": "Check the finished artifact against the completion criteria. Keep the check independent by using one read-only context separate from the author. For failures, return the unmet criterion, the observation, and steps to reproduce it. Fix actionable findings and retest the affected criteria up to {max_retries} times.",
        "argument_hint": "<input>",
        "entrypoint": "Call `{entrypoint}` with the input and completion criteria, and return its result.",
        "os_unknown": "If an operation varies by OS, confirm the current OS before running it.",
        "brief_condition": "working on this request",
        "brief_boundary_reason": "This preserves the scope the user specified",
        "brief_constraint_reason": "This meets the user's stated constraints",
        "brief_avoid_stopping": "declaring completion before recording unmet criteria",
    },
}
_BOUNDARY_KEYS = ("external_boundary", "secret_boundary", "irreversible_boundary")


def _matches_schema(value, fragment, definitions):
    return _schema_error(value, fragment, definitions) is None


def _schema_error(value, fragment, definitions, path="$"):
    """同梱した schema の語彙を評価し、最初に違反した JSON パスと条件を返す。"""
    if fragment is False:
        return f"{path} (false schema)"
    if fragment is True:
        return None
    if "$ref" in fragment:
        return _schema_error(value, definitions[fragment["$ref"].rsplit("/", 1)[1]], definitions, path)
    if "type" in fragment:
        accepted = fragment["type"]
        if isinstance(accepted, str):
            accepted = [accepted]
        if type(value) not in {_SCHEMA_TYPES[key] for key in accepted}:
            return f"{path} (type: {fragment['type']})"
    if "const" in fragment and value != fragment["const"]:
        return f"{path} (const: {json.dumps(fragment['const'], ensure_ascii=False)})"
    if "enum" in fragment and value not in fragment["enum"]:
        return f"{path} (enum)"
    if "anyOf" in fragment and not any(_matches_schema(value, option, definitions) for option in fragment["anyOf"]):
        return f"{path} (anyOf)"
    if "not" in fragment and _matches_schema(value, fragment["not"], definitions):
        return f"{path} (not)"
    if isinstance(value, dict):
        properties = fragment.get("properties", {})
        for key in fragment.get("required", ()):
            if key not in value:
                return f"{path}.{key} (required)"
        extra = fragment.get("additionalProperties")
        for key, item in value.items():
            child = properties.get(key, extra)
            if child is False and key not in properties:
                return f"{path}.{key} (additionalProperties)"
            if isinstance(child, (dict, bool)):
                error = _schema_error(item, child, definitions, f"{path}.{key}")
                if error is not None:
                    return error
    if isinstance(value, list):
        if len(value) < fragment.get("minItems", 0):
            return f"{path} (minItems: {fragment['minItems']})"
        if "maxItems" in fragment and len(value) > fragment["maxItems"]:
            return f"{path} (maxItems: {fragment['maxItems']})"
        if fragment.get("uniqueItems") and any(item in value[:index] for index, item in enumerate(value)):
            return f"{path} (uniqueItems)"
        if "items" in fragment:
            for index, item in enumerate(value):
                error = _schema_error(item, fragment["items"], definitions, f"{path}[{index}]")
                if error is not None:
                    return error
    if isinstance(value, str):
        if "minLength" in fragment and len(value) < fragment["minLength"]:
            return f"{path} (minLength: {fragment['minLength']})"
        if "maxLength" in fragment and len(value) > fragment["maxLength"]:
            return f"{path} (maxLength: {fragment['maxLength']})"
        if "pattern" in fragment:
            pattern = fragment["pattern"]
            compatible = re.fullmatch(pattern, value) if pattern.startswith("^") and pattern.endswith("$") else re.search(pattern, value)
            if not compatible:
                return f"{path} (pattern)"
    if type(value) is int and "minimum" in fragment and value < fragment["minimum"]:
        return f"{path} (minimum: {fragment['minimum']})"
    for subschema in fragment.get("allOf", ()):
        error = _schema_error(value, subschema, definitions, path)
        if error is not None:
            return error
    if "if" in fragment:
        branch = "then" if _matches_schema(value, fragment["if"], definitions) else "else"
        if branch in fragment:
            return _schema_error(value, fragment[branch], definitions, path)
    return None


def _json_document(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _locale(language, localization=None):
    prefix = language.split("-", 1)[0]
    labels = _LOCALES.get(prefix)
    if localization is None and labels is not None:
        return labels
    if localization is None or set(localization) - {"revision_learning"} != set(_LOCALES["ja"]):
        raise ValueError("出力言語に対応する localization の全項目を指定する")
    return localization


def rule_sentence(item, language="ja", localization=None):
    format_rule = _locale(language, localization)["rule"]
    return format_rule.format(**{key: val.rstrip("。.") for key, val in item.items()})


def _limits(resources):
    planned = resources.get("planning_limits", {field: resources.get(field) for field in _LIMIT_FIELDS})
    hard = resources.get("hard_limits", _UNKNOWN_LIMITS)
    if any(planned[field] is not None and hard[field] is not None and planned[field] > hard[field]
           for field in _LIMIT_FIELDS):
        raise ValueError("計画の上限を実行側の硬い上限より大きくできない")
    return planned, hard


def _product_effort_options(canon=CANON):
    """正本の設定欄から製品で使う名前だけを取り出す。"""
    product_columns = effort_columns = None
    for line in canon.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells[1:] == list(_PRODUCTS):
            product_columns = cells[1:]
        if product_columns and cells[0] == "effort":
            effort_columns = cells[1:]
            break
    if not effort_columns or len(effort_columns) != len(_PRODUCTS):
        raise ValueError("正本の製品別の表に effort の設定欄が必要")
    options = []
    for index, cell in enumerate(effort_columns):
        option = next((name for name in re.findall(r"`([^\s`]+)`", cell)
                       if name.startswith("--") == (index >= 2)), None)
        if option is None:
            raise ValueError(f"正本の effort の設定名を確認できない: {_PRODUCTS[index]}")
        options.append(option)
    return options


def _product_settings(effort, labels):
    if effort == "inherit":
        return ""
    claude, codex, agy, grok = _product_effort_options()
    values = (f"{claude}: {effort}", f'{codex} = "{effort}"', f"agy {agy} {effort}", f"grok {grok} {effort}")
    lines = "\n".join(f"- {product} — `{value}`" for product, value in zip(_PRODUCTS, values))
    return f"## {labels['effort_title']}\n\n{lines}\n\n{labels['effort_note']}\n\n"


def _contract_body(spec, root):
    language = spec.get("output_language", "ja")
    localization = spec.get("localization")
    labels = _locale(language, localization)
    resource = spec["resources"]
    planned, hard = _limits(resource)
    planned_display = {key: labels["unknown"] if val is None else val for key, val in planned.items()}
    hard_display = {key: labels["unknown"] if val is None else val for key, val in hard.items()}
    resources = [
        labels["planning_limits"].format(**planned_display),
        labels["hard_limits"].format(**hard_display),
        labels[resource["pace"]],
        labels["avoid_stopping"].format(**resource),
        labels["clock"],
        labels["issue_report"].format(issue_report=resource.get("issue_report", _ISSUE_REPORT)),
    ]
    boundaries = [labels[key] for key in _BOUNDARY_KEYS]
    boundaries += [rule_sentence(item, language, localization) for item in spec.get("boundaries", ())]
    ordered_section = ""
    if spec.get("ordered_steps"):
        operations = [f"{index}. {rule_sentence(item, language, localization)}"
                      for index, item in enumerate(spec["ordered_steps"], 1)]
        ordered_section = f"## {labels['ordered_title']}\n\n" + "\n".join(operations) + "\n\n"
    as_list = lambda entries: "\n".join(f"- {entry}" for entry in entries)
    mapping = {
        **labels,
        **spec,
        "completion": as_list(spec["completion"]),
        "tools": as_list(spec.get("tools", [labels["default_tools"]])),
        "resources": as_list(resources),
        "verification": labels["verification"].format(**spec["verification"]),
        "ordered_section": ordered_section,
        "boundaries": as_list(boundaries),
        "effort_section": _product_settings(spec["effort"], labels),
        "entrypoint_section": labels["entrypoint"].format(**spec) + "\n\n" if "entrypoint" in spec else "",
        "runtime_root_section": (
            f"## {labels['runtime_root_title']}\n\n{labels['runtime_root']}\n\n" if spec["kind"] == "skill" else ""
        ),
    }
    template = (root / "templates/capability.md").read_text(encoding="utf-8")
    body = PLACEHOLDER.sub(lambda match: mapping[match[1]], template)
    if spec.get("os_preamble_required", spec.get("cross_platform", False)):
        body = f'!`uname -s 2>/dev/null || ver`\n\n<important if="os=unknown">\n{labels["os_unknown"]}\n</important>\n\n{body}'
    return body


def capability_document_path(spec):
    if spec["kind"] == "prompt" and "target_skill" in spec:
        return Path("skills", spec["target_skill"], "prompts", f"{spec['responsibility_id']}-{spec['name']}.md")
    return Path(_CAPABILITY_PATHS[spec["kind"]].format(name=spec["name"]))


def contract_headings(template_path, language="ja", localization=None):
    labels = _locale(language, localization)
    template = template_path.read_text(encoding="utf-8")
    return [labels[key] for key in re.findall(r"(?m)## \{\{([a-z_]+)\}\}[ \t]*$", template)]


def _knowledge_files(root, folder, options):
    harness_root = root.parents[1]
    sys.path.insert(0, str(harness_root / "scripts"))
    from plugin_resources import resolve_root

    provider = resolve_root("skill-governance-adapters", harness_root)
    if provider is None:
        raise ValueError("知見を保存する正本のプラグインが見つからない")
    skeleton = root / "templates/knowledge-skeleton"
    scripts = {
        code.name: code.read_bytes() for code in (skeleton / "scripts").glob("*.py")
    }
    engine = provider / "scripts/build-external-intelligence.py"
    scripts[engine.name] = engine.read_bytes()
    if options.get("revision_learning", False):
        revision = harness_root / "scripts/record-revision.py"
        scripts[revision.name] = revision.read_bytes()
    files = {folder / "scripts" / name: content for name, content in scripts.items()}

    pattern = options.get("pattern", "index-search")
    knowledge = skeleton / pattern / "knowledge"
    if pattern == "index-search":
        index = json.loads((knowledge / "knowledge-index.json").read_text(encoding="utf-8"))
        index["categories"], index["global_keywords"], index["synonyms"] = [], {}, {}
        index.pop("_comment", None)
        index["output_dir"] = "."
        files[folder / "knowledge/knowledge-index.json"] = _json_document(index)
    else:
        router = json.loads((knowledge / "router.json").read_text(encoding="utf-8"))
        router["categories"], router["quick_lookup"] = {}, {"by_phase": {}, "by_issue": {}}
        router.pop("_comment", None)
        files[folder / "knowledge/router.json"] = _json_document(router)
        for name in ("registry.json", "schema.json"):
            files[folder / "knowledge" / name] = (knowledge / name).read_bytes()
    return files


def _capability_files(spec, root, plugin_name, owner):
    kind, name = spec["kind"], spec["name"]
    body = _contract_body(spec, root)
    labels = _locale(spec.get("output_language", "ja"), spec.get("localization"))
    invariants = [labels[key] for key in _BOUNDARY_KEYS]
    metadata = {
        "name": name, "kind": kind, "description": spec["description"],
        "version": "0.1.0", "owner": owner, "effort": spec["effort"],
        "contract": {"intent": spec["why"], "interface": {"output": spec["goal"]}, "invariant": invariants},
    }
    if kind == "skill":
        prefix = name.split("-", 1)[0]
        if prefix not in {"run", "assign", "ref", "wrap", "delegate"} or "-" not in name:
            raise ValueError("skill の名前には run・assign・ref・wrap・delegate の接頭辞が必要")
        metadata["kind"] = prefix
        metadata["source"] = spec.get("source", "internal")
        metadata["source-tier"] = spec.get("source_tier", "internal")
        metadata["user-invocable"] = prefix in {"run", "wrap", "delegate"}
        metadata["runtime_root_policy"] = "host-skill-path"
        if prefix == "assign":
            metadata["context"] = "fork"
            if "pair" in spec:
                metadata["pair"] = spec["pair"]
        for key in ("cross_platform", "os_preamble_required"):
            if key in spec:
                metadata[key] = spec[key]
        if "disable_model_invocation" in spec or prefix == "ref":
            metadata["disable-model-invocation"] = spec.get("disable_model_invocation", True)
    if kind == "agent":
        metadata["model"] = "inherit"
        agent = spec.get("agent", {})
        metadata["context_isolation"] = agent.get("context_isolation", "inherit")
        if agent.get("access") == "read-only":
            metadata["tools"] = "Read, Glob, Grep"
        else:
            metadata["tools-inherit"] = True
    if kind in {"agent", "prompt", "workflow"}:
        metadata["prompt_format"] = "completion-contract"
    if kind == "prompt" and "responsibility_id" in spec:
        metadata["responsibility_id"] = spec["responsibility_id"]
    if kind == "hook":
        metadata["event"] = spec["hook"]["event"]
        metadata["command"] = spec["hook"]["command"]
    if kind == "command":
        metadata["allowed-tools"] = "Read, Skill, Bash"
        metadata["argument-hint"] = labels["argument_hint"]
    if kind == "mcp":
        metadata["registration"] = ".mcp.json"
    if "entrypoint" in spec:
        metadata["entrypoint"] = spec["entrypoint"]
        if metadata["kind"] == "wrap":
            metadata["base"] = spec["entrypoint"]
    if spec["effort"] == "inherit":
        metadata.pop("effort")
    frontmatter = "\n".join(f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in metadata.items())
    if "responsibility_refs" in spec:
        refs = "\n".join(f"  - {json.dumps(ref, ensure_ascii=False)}" for ref in spec["responsibility_refs"])
        frontmatter += f"\nresponsibility_refs:\n{refs}"
    document = capability_document_path(spec)
    files = {}
    knowledge = spec.get("with_knowledge", {})
    if knowledge.get("enabled", False):
        files.update(_knowledge_files(root, document.parent, knowledge))
        frontmatter += (
            "\nknowledge_loop:\n  contract_version: 1"
            f"\n  pattern: {knowledge.get('pattern', 'index-search')}"
            "\n  consult_at: [runtime]\n  runtime_store: external-intelligence-v1"
            "\n  runtime_scope: project"
        )
        body += ("\n## ナレッジループ\n\n"
                 "利用前に `scripts/search_knowledge.py` で `knowledge/` を検索し、"
                 "`scripts/record_usage.py` で利用結果を記録する。500行または25件で分割を検討する。\n")
        if knowledge.get("revision_learning", False):
            frontmatter += "\n  revision_learning: true"
            template = root / "templates/knowledge-skeleton/revision-learning.md"
            learning = spec.get("localization", {}).get("revision_learning")
            if learning is None:
                learning = template.read_text(encoding="utf-8")
            body += "\n" + learning.replace("{{skill_name}}", name)
    files[document] = f"---\n{frontmatter}\n---\n\n{body}"
    if metadata.get("disable-model-invocation"):
        files[document.parent / "agents/openai.yaml"] = (root / "templates/agents-openai.yaml").read_text(encoding="utf-8")
    if kind == "plugin-composition":
        if name != plugin_name:
            raise ValueError("プラグイン名と出力先のディレクトリ名を合わせる")
        portable = {key: metadata[key] for key in ("name", "description", "version")}
        files[Path(".claude-plugin/plugin.json")] = _json_document(portable)
        files[Path(".codex-plugin-overrides.json")] = _json_document({"portable_manifest": True})
        component_paths = {
            Path(_CAPABILITY_PATHS[item["kind"]].format(name=item["name"])): item["kind"]
            for item in spec.get("components", ())
        }
        if len(component_paths) != len(spec.get("components", ())):
            raise ValueError("構成部品の種別と名前が重複している")
        # JSON の集合と文字列は YAML の構文でも有効。
        files[Path("plugin-composition.yaml")] = _json_document({
            **portable, "kind": kind, "owner": owner,
            "contract": {
                "intent": spec["why"],
                "interface": {"entrypoints": [path.as_posix() for path, child_kind in component_paths.items()
                                               if child_kind in {"skill", "command"}]},
                "invariant": invariants,
            },
            "capabilities": [{"kind": child_kind, "ref": path.as_posix(), "tier": "core"}
                             for path, child_kind in component_paths.items()],
            "dependencies": [],
        })
    if kind == "hook":
        hook = spec["hook"]
        command = hook["command"]
        if re.search(r"\$\{?(?:CLAUDE_PLUGIN_(?:ROOT|DATA)|PLUGIN_ROOT)\b", command):
            raise ValueError("共通 hook は製品固有の相対パス解決を用意してから投影する")
        handler = {"type": "command", "command": command, "timeout": hook["timeout_seconds"]}
        tool_event = hook["event"] in {"PreToolUse", "PostToolUse"}
        shared = {"hooks": [handler]}
        if tool_event:
            shared["matcher"] = hook["matcher"]
        files[Path("hooks/hooks.json")] = _json_document({"hooks": {hook["event"]: [shared]}})
        agy = {"matcher": hook["antigravity_matcher"], "hooks": [handler]} if tool_event else handler
        files[Path(".antigravity-plugin/hooks.json")] = _json_document({name: {hook["event"]: [agy]}})
    if kind == "mcp":
        legacy_mcp = _json_document({"mcpServers": {name: spec["mcp"]}})
        files[Path(".mcp.json")] = legacy_mcp
        files[Path(".antigravity-plugin/mcp_config.json")] = legacy_mcp
        files[Path("mcp.json")] = _json_document({
            "$schema": _PORTABLE_MCP_SCHEMA,
            "mcpServers": {name: {"type": "stdio", **spec["mcp"]}},
        })
    if kind == "workflow" and "target_skill" in spec:
        manifest = {
            "name": name,
            "entrypoint": "SKILL.md",
            "completion": spec["completion"],
        }
        if "ordered_steps" in spec:
            manifest["ordered_steps"] = spec["ordered_steps"]
        files[Path("skills", spec["target_skill"], "workflow-manifest.json")] = _json_document(manifest)
    return files


def load_spec(spec_path):
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    _validate_spec(spec)
    return spec


def _validate_spec(spec):
    schema = json.loads((BUILD_ROOT / "schemas/capability-spec.schema.json").read_text(encoding="utf-8"))
    if not _matches_schema(spec, schema, schema["$defs"]):
        raise ValueError("生成仕様が capability-spec.schema.json と一致しない")
    if "with_knowledge" in spec and spec["kind"] != "skill":
        raise ValueError("with_knowledge は skill に指定する")
    if "pair" in spec and (spec["kind"] != "skill" or not spec["name"].startswith("assign-")):
        raise ValueError("pair は assign スキルに指定する")
    _limits(spec["resources"])
    _locale(spec.get("output_language", "ja"), spec.get("localization"))
    if "mcp" in spec and ".." in spec["mcp"]["command"].split("/"):
        raise ValueError("MCP の実行ファイルはプラグインの外を指せない")


def brief_to_spec(brief):
    """計画・移行レビューの skill brief または prompt brief を仕様に変換する。"""
    if not isinstance(brief, dict) or ("skill_name" in brief) == ("prompt_name" in brief):
        raise ValueError("skill_name または prompt_name を一方だけ持つ brief を指定する")
    is_prompt = "prompt_name" in brief
    name = brief["prompt_name" if is_prompt else "skill_name"]
    output = brief.get("output_contract")
    if not isinstance(name, str) or not name.strip() or not isinstance(output, str) or not output.strip():
        raise ValueError("brief に名前と出力契約が必要")

    language = brief.get("output_language", "ja")
    localization = brief.get("localization")
    if not isinstance(language, str) or (localization is not None and not isinstance(localization, dict)):
        raise ValueError("brief の出力言語または localization が不正")
    labels = _locale(language, localization)

    triggers = brief.get("trigger_conditions", [])
    completion = [output]
    entrypoint = None
    if is_prompt:
        goal = "\n\n".join(brief.get("goals", []))
        why = "\n\n".join(value for key in ("purpose", "background") if (value := brief.get(key)))
        for item in brief.get("checklist", []):
            completion.append("\n  ".join((item["item"], item["judgement"])))
    else:
        is_migration = "origin_heading" in brief
        if is_migration and "-migration-draft-" in name:
            raise ValueError("移行 brief の仮名を確定名に置き換える: $.skill_name")
        if is_migration or "pair" in brief:
            schema = json.loads((BUILD_ROOT / "schemas/skill-brief.schema.json").read_text(encoding="utf-8"))
            definitions = schema["$defs"]
            fragment = schema if is_migration else definitions["pair_for_assign"]
            error = _schema_error(brief, fragment, definitions)
            if error is not None:
                raise ValueError(f"brief が skill-brief.schema.json の条件を満たさない: {error}")
        prefix = name.split("-", 1)[0]
        kind = brief.get("kind") or brief.get("prefix") or prefix
        if kind != prefix:
            raise ValueError("brief の kind と名前の接頭辞が一致しない")
        goal = brief.get("goal") or output
        why = brief.get("purpose_background")
        completion.extend(brief.get("checklist", ()))
        completion.extend(brief.get("deterministic_checks", ()))
        entry_field = {"wrap": "base_skill", "delegate": "delegate_agent"}.get(kind)
        if entry_field:
            entrypoint = brief.get(entry_field)
            if not entrypoint or entrypoint == "none":
                raise ValueError(f"{kind} の brief に {entry_field} が必要")

    boundaries = []
    if action := brief.get("boundary"):
        boundaries.append({"when": labels["brief_condition"], "action": action,
                           "why": labels["brief_boundary_reason"]})
    for constraint in brief.get("key_constraints", ()):
        boundaries.append({"when": labels["brief_condition"], "action": constraint,
                           "why": labels["brief_constraint_reason"]})
    feedback = brief.get("feedback_contract", {})
    completion.extend(item["text"] for item in feedback.get("criteria", ()))
    spec = {
        "name": name,
        "kind": "prompt" if is_prompt else "skill",
        "description": " / ".join(triggers) or output,
        "goal": goal,
        "why": why or "\n\n".join(triggers),
        "completion": list(dict.fromkeys(completion)),
        "output_language": language,
        "effort": brief.get("effort", "inherit"),
        "resources": brief.get("resources", {
            "planning_limits": _UNKNOWN_LIMITS.copy(),
            "hard_limits": _UNKNOWN_LIMITS.copy(),
            "pace": "use_budget",
            "avoid_stopping": labels["brief_avoid_stopping"],
            "issue_report": _ISSUE_REPORT,
        }),
        "verification": brief.get("verification", {"max_retries": feedback.get("max_iterations", 1)}),
    }
    if localization is not None:
        spec["localization"] = localization
    if is_prompt and "target_skill" in brief:
        spec["target_skill"] = brief["target_skill"]
        spec["responsibility_id"] = brief.get("responsibility_id")
    if boundaries:
        spec["boundaries"] = boundaries
    if entrypoint:
        spec["entrypoint"] = entrypoint
    tools = [*brief.get("cli_tools", ()), *brief.get("mcp_tools", ())]
    if tools:
        spec["tools"] = [labels["default_tools"], *tools]
    if not is_prompt:
        if options := brief.get("knowledge_loop"):
            spec["with_knowledge"] = {
                "enabled": True,
                "pattern": options.get("pattern", "index-search"),
                "revision_learning": options.get("revision_learning", False),
            }
        if "source_url_or_path" in brief:
            spec["source"] = brief["source_url_or_path"]
        for field in ("source_tier", "cross_platform", "os_preamble_required", "disable_model_invocation", "pair"):
            if field in brief:
                spec[field] = brief[field]
    _validate_spec(spec)
    return spec


def render_capability(spec_path, target, owner):
    spec = load_spec(spec_path)
    target = target.absolute()
    files = {
        relative: content.encode("utf-8") if isinstance(content, str) else content
        for relative, content in _capability_files(spec, BUILD_ROOT, target.name, owner).items()
    }
    skill_dir = target / capability_document_path(spec).parent
    for ref in spec.get("responsibility_refs", ()):
        prompt = skill_dir / ref
        if prompt.is_symlink() or any(parent.is_symlink() for parent in prompt.parents) or not prompt.is_file():
            raise ValueError(f"責務の参照先に通常ファイルが必要: {ref}")
    for relative, content in files.items():
        path = target / relative
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            raise ValueError(f"生成先にシンボリックリンクがある: {relative}")
        if path.exists() and (not path.is_file() or path.read_bytes() != content):
            raise ValueError(f"現行ファイルとの差分を確認してから更新する: {relative}")
    for relative, content in files.items():
        path = target / relative
        if path.is_file():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(content)
    return sorted(str(relative) for relative in files)


def main():
    parser = argparse.ArgumentParser(description="brief の変換と、共通仕様からのハーネス生成")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--spec", type=Path, help="八種の部品の共通生成仕様")
    mode.add_argument("--convert-brief", type=Path, help="brief を共通生成仕様へ変換して標準出力へ返す")
    parser.add_argument("--target-dir", type=Path, help="部品を生成するプラグインのルート")
    parser.add_argument("--owner", default="team-skills", help="生成物に記載する所有者")
    args = parser.parse_args()
    if args.convert_brief is not None and args.target_dir is not None:
        parser.error("--convert-brief は仕様の変換だけを行う")
    if args.spec is not None and args.target_dir is None:
        parser.error("--spec には --target-dir を指定する")
    try:
        if args.convert_brief is not None:
            brief = json.loads(args.convert_brief.read_text(encoding="utf-8"))
            result = brief_to_spec(brief)
        else:
            result = {"files": render_capability(args.spec, args.target_dir, args.owner)}
    except (ValueError, OSError, KeyError, TypeError, IndexError, AttributeError, RuntimeError) as exc:
        parser.exit(2, f"処理できない: {exc}\n")
    print(_json_document(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
