#!/usr/bin/env python3
# /// script
# name: lint-capability-manifest
# purpose: SKILL.md・commands/agents の *.md・plugin-composition.yaml を CapabilityManifest schema で検証する非ブロックの PostToolUse hook（jsonschema・pyyaml が無いときは、必須キーと最上位の値だけの最小検査に縮退する）
# inputs:
#   - stdin: hook JSON。Claude Code の Edit / Write は tool_input.file_path、Codex の apply_patch は tool_input.command（patch 本文の Add File・Update File・Move to の行）から対象を取る
# outputs:
#   - stdout: 違反があったときだけ {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext"}}（モデルに届く形。Claude Code と Codex で共通）
#   - stderr: hook 内部の不具合（internal error）だけ
#   - exit: 常に 0（hook を止めない）
# requires-python: ">=3.9"
# dependencies: [../../../scripts/hook_payload.py]
# contexts: [C]
# network: false
# write-scope: none
# ///
# 発火: PostToolUse:Edit|Write hook (Claude Code) / PostToolUse の apply_patch (Codex。matcher の Edit・Write は apply_patch にも当たる)
# 副作用境界: 違反を stdout の additionalContext で返すのみ。ファイル変更なし。常に exit 0(非ブロック)。
# 想定 input: Claude Code は {"tool_input": {"file_path": "..."}}、Codex は {"tool_name": "apply_patch", "tool_input": {"command": "<patch>"}}。
# 対象: SKILL.md / commands|agents の *.md / plugin-composition.yaml。
"""CapabilityManifest schema で frontmatter を検証する lint hook (非ブロック)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from hook_payload import additional_context_json, edited_paths, read_payload  # noqa: E402

try:
    import jsonschema  # type: ignore

    HAS_JSONSCHEMA = True
except Exception:
    HAS_JSONSCHEMA = False

try:
    import yaml  # type: ignore

    HAS_YAML = True
except Exception:
    HAS_YAML = False

SCHEMA_PATH = (
    Path(__file__).resolve().parent.parent
    / "references"
    / "capability-manifest.schema.json"
)


def _is_target(path: Path) -> bool:
    name = path.name
    if name == "SKILL.md":
        return True
    if name == "plugin-composition.yaml":
        return True
    if path.suffix == ".md":
        parts = {p.lower() for p in path.parts}
        if "commands" in parts or "agents" in parts:
            return True
    return False


def _extract_frontmatter(text: str) -> dict | None:
    # YAML frontmatter (--- ... ---) を抽出する。nested list/object は
    # responsibility_refs / responsibilities / goal_seek / feedback_contract で標準利用
    # されるため、PyYAML 利用可能時は必ず完全 parse する。
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not m:
        return None
    block = m.group(1)
    if HAS_YAML:
        try:
            data = yaml.safe_load(block)
            if isinstance(data, dict):
                return _stringify_dates(data)
            # scalar/list-only または壊れた legacy frontmatter は、既存の
            # top-level scalar fallback に委ねて後方互換を保つ。
        except Exception:
            pass

    # PyYAML なしの graceful fallback。commonCore の top-level scalar だけを検査する。
    data: dict = {}
    for line in block.splitlines():
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line or line.startswith(" "):
            # ネスト/リストはスタブでは無視
            continue
        key, _, val = line.partition(":")
        data[key.strip()] = val.strip().strip('"').strip("'")
    return data


def _stringify_dates(obj):
    # YAML は無引用の日付を datetime.date に自動変換するが schema は string を要求するため ISO 文字列へ正規化する。
    import datetime

    if isinstance(obj, dict):
        return {k: _stringify_dates(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_stringify_dates(v) for v in obj]
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    return obj


def _load_composition(text: str) -> tuple[dict | None, str]:
    # plugin-composition.yaml は frontmatter ではなくファイル全体が YAML ドキュメント。
    # yaml があれば全文パース、無ければ最上位キーのみの最小パースへ graceful fallback する。
    if HAS_YAML:
        try:
            data = yaml.safe_load(text)
            if isinstance(data, dict):
                return _stringify_dates(data), "yaml"
            return None, "yaml"
        except Exception:
            return None, "yaml"
    # 最小パース: インデントなし top-level `key:` 行のみ拾う (yaml 非搭載環境の safety net)
    data = {}
    for line in text.splitlines():
        if not line or line[0] in (" ", "\t", "#", "-"):
            continue
        if ":" in line:
            key = line.split(":", 1)[0].strip()
            if key:
                data.setdefault(key, True)
    return data, "minimal"


def _composition_errors(data: dict, mode: str, schema: dict | None) -> list[str]:
    if mode == "yaml" and HAS_JSONSCHEMA and schema:
        try:
            jsonschema.validate(data, schema)
            return []
        except jsonschema.ValidationError as e:  # type: ignore
            return [str(e.message)]
        except Exception as e:
            return [f"validator error: {e}"]
    # fallback: kindPluginComposition の必須キーのみ確認
    errors = []
    for key in ("name", "kind", "capabilities"):
        if key not in data or not data[key]:
            errors.append(f"missing required key: {key}")
    if data.get("kind") not in (None, True) and data.get("kind") != "plugin-composition":
        errors.append("kind must be 'plugin-composition'")
    return errors


def _load_schema() -> dict | None:
    try:
        if SCHEMA_PATH.exists():
            return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None
    return None


def _fallback_check(fm: dict) -> list[str]:
    # jsonschema 無しでも最低限の必須キーを確認
    errors = []
    for key in ("name", "description"):
        if key not in fm or not fm[key]:
            errors.append(f"missing required key: {key}")
    return errors


def _lint_file(path: Path) -> dict | None:
    """1 ファイルを検査し、違反があれば報告の dict を、無ければ None を返す。"""
    if not _is_target(path) or not path.exists():
        return None
    text = path.read_text(encoding="utf-8", errors="ignore")
    schema = _load_schema()
    errors: list[str] = []
    schema_used = False

    if path.name == "plugin-composition.yaml":
        # ファイル全体を YAML ドキュメントとして検証する (frontmatter ではない)。
        data, mode = _load_composition(text)
        if data is None:
            return {"file": str(path), "errors": ["yaml parse failed"], "schema_used": False}
        errors = _composition_errors(data, mode, schema)
        schema_used = bool(mode == "yaml" and HAS_JSONSCHEMA and schema)
    else:
        fm = _extract_frontmatter(text)
        if fm is None:
            return {"file": str(path), "errors": ["frontmatter not found"], "schema_used": False}
        if HAS_JSONSCHEMA and schema:
            schema_used = True
            try:
                jsonschema.validate(fm, schema)
            except jsonschema.ValidationError as e:  # type: ignore
                errors.append(str(e.message))
            except Exception as e:
                errors.append(f"validator error: {e}")
        else:
            errors.extend(_fallback_check(fm))

    if errors:
        return {"file": str(path), "errors": errors, "schema_used": schema_used}
    return None


def main() -> int:
    try:
        reports = [r for r in (_lint_file(Path(p)) for p in edited_paths(read_payload())) if r]
        if reports:
            # stderr は exit 0 のときモデルに届かない。違反は additionalContext で返す。
            lines = ["lint-capability-manifest: CapabilityManifest の違反があります。frontmatter を直してください。"]
            for report in reports:
                lines.append(f"- {report['file']}: " + "; ".join(report["errors"]))
            print(additional_context_json("PostToolUse", "\n".join(lines)))
    except Exception as exc:
        # hook は止めない (exit 0) が、内部の不具合を黙って握り潰すと lint が効いていないことに誰も気づけない
        try:
            sys.stderr.write(
                json.dumps(
                    {
                        "hook": "lint-capability-manifest",
                        "error": f"internal error: {type(exc).__name__}: {exc}",
                    },
                    ensure_ascii=False,
                )
            )
        except OSError:
            pass  # stderr 自体が閉じているときは出す先が無い
    return 0


if __name__ == "__main__":
    sys.exit(main())
