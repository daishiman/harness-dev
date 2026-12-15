#!/usr/bin/env python3
"""Render intake-final.md from per-phase JSON outputs.

Usage:
    python3 render-intake-final.py <output_dir>

通常の Phase 9 では Phase 1〜8 の JSON と summary.md を生成元の契約で検査し、
intake-final.md と intake-publication.json にまとめる。
既存の context.json と従来の分割コンテキストは旧テンプレートで再描画できる。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from prepare_notion_assets import read_visual_png
from _vendor import activate as _activate_vendor
_activate_vendor()
import _jsonschema_compat as jsonschema
try:
    from jinja2 import Environment, FileSystemLoader, StrictUndefined
except Exception as exc:
    Environment = FileSystemLoader = StrictUndefined = None
    _JINJA_IMPORT_ERROR = exc
else:
    _JINJA_IMPORT_ERROR = None

REFERENCES = (
    Path(__file__).resolve().parent.parent
    / "references"
)
TEMPLATE_NAME = "intake-final-template.md.tmpl"
SCHEMA_NAME = "intake-final-schema.json"
SKILLS = REFERENCES.parent / "skills"
PHASE_SOURCES = {
    "kickoff": "run-intake-kickoff/schemas/output.schema.json",
    "assumption": "run-skill-intake/schemas/phase2-assumption.schema.json",
    "profile": "run-skill-intake/schemas/phase3-profile.schema.json",
    "interview": "run-intake-interview/schemas/output.schema.json",
    "purpose": "run-skill-intake/schemas/phase5-purpose.schema.json",
    "options": "run-intake-option-catalog/schemas/output.schema.json",
    "visuals": "run-intake-visualize/schemas/output.schema.json",
    "summary": "run-skill-intake/schemas/phase8-summary.schema.json",
}
AXES = {
    "output_target": "出力先", "info_source": "情報源", "share_target": "共有相手",
    "true_problem": "真の課題", "knowledge_assets": "ナレッジ資産",
}

AUTO_MERGE_KEYS = [
    "meta",
    "executive_summary",
    "assumption",
    "profile",
    "purpose",
    "options",
    "figures",
    "five_axes",
    "design_decisions",
    "open_questions",
    "handoff",
    "self_update",
    "artifacts",
    "section_diagrams",
    "notion_target",
    "notion_db_properties",
]


def load_context(output_dir: Path) -> dict:
    ctx_path = output_dir / "context.json"
    merged: dict = {}
    if ctx_path.exists():
        merged = json.loads(ctx_path.read_text(encoding="utf-8"))
        if not isinstance(merged, dict):
            raise ValueError("context.json は JSON object が必要")
    else:
        for json_file in sorted(output_dir.glob("*.json")):
            if json_file.name == "intake-publication.json":
                continue
            data = json.loads(json_file.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            for key, value in data.items():
                if key in AUTO_MERGE_KEYS and key not in merged:
                    merged[key] = value

    intake_path = output_dir / "intake.json"
    if intake_path.is_file():
        intake = json.loads(intake_path.read_text(encoding="utf-8"))
        if not isinstance(intake, dict):
            raise ValueError("intake.json は JSON object が必要")
        if "notion_target" in intake:
            known_target = intake["notion_target"]
            context_target = merged.setdefault("notion_target", known_target)
            if context_target != known_target:
                raise ValueError("context の notion_target が Phase 1 の intake.json と一致しない")
    return merged


def validate_adopted_uniqueness(context: dict) -> list[str]:
    errors: list[str] = []
    groups = context.get("options", {}).get("groups", [])
    for group in groups:
        adopted_count = sum(1 for opt in group.get("options", []) if opt.get("adopted"))
        if adopted_count != 1:
            errors.append(
                f"options group '{group.get('title')}' has {adopted_count} adopted items (expected 1)"
            )
    return errors


def bind_visuals(output_dir: Path, manifest: dict) -> dict:
    """Phase 7 が配置した PNG を Phase 9 の公開候補に固定する。"""
    sections = {}
    for section, figures in manifest["sections"].items():
        bound = []
        for figure in figures:
            try:
                relative, data = read_visual_png(output_dir / "visuals", figure["png_path"])
            except (OSError, ValueError) as exc:
                raise ValueError(f"retry_phase=P7 {exc}") from exc
            bound.append({**figure, "png_path": f"visuals/{relative.as_posix()}",
                          "sha256": hashlib.sha256(data).hexdigest()})
        sections[section] = bound
    return {**manifest, "sections": sections}


def assemble_phase_report(output_dir: Path) -> tuple[str, dict]:
    """P1〜P8 が実際に発行するファイルから、未実施フェーズの値を作らず正本を組む。"""
    data = {}
    for phase, (source, schema_rel) in enumerate(PHASE_SOURCES.items(), start=1):
        path = output_dir / f"{source}.json"
        schema = json.loads((SKILLS / schema_rel).read_text(encoding="utf-8"))
        try:
            artifact = json.loads(path.read_text(encoding="utf-8"))
            jsonschema.validate(instance=artifact, schema=schema)
        except (OSError, ValueError, jsonschema.ValidationError) as exc:
            raise ValueError(f"retry_phase=P{phase} {path.name}: {exc}") from exc
        data[source] = artifact
    if not data["interview"]["five_axes_complete"]:
        raise ValueError("retry_phase=P4 5 軸の確認が完了していません")
    if data["summary"]["approval_status"] != "approved":
        raise ValueError("retry_phase=P8 要約の承認が完了していません")
    if set(data["visuals"]["sections"]) != {f"§{index}" for index in range(12)}:
        raise ValueError("retry_phase=P7 図解の対象セクションが揃っていません")

    visuals = bind_visuals(output_dir, data["visuals"])
    kickoff = data["kickoff"]
    assumption = data["assumption"]
    profile = data["profile"]
    purpose = data["purpose"]
    summary_path = output_dir / "summary.md"
    summary = summary_path.read_text(encoding="utf-8").strip() if summary_path.is_file() else ""
    if not summary:
        raise ValueError("retry_phase=P8 summary.md に承認済みの要約がありません")
    opts = data["options"]
    five = data["summary"]["five_axes"]
    intent = data["interview"]["intent_contract"]
    adopted = [row["name"] for row in opts["selected_integrations"]]
    unresolved = data["interview"]["unresolved"]
    hint = kickoff["skill_name_hint"]

    def single(value):
        return " ".join(str(value).split())

    sections = {
        "0. エグゼクティブサマリ": summary,
        "1. 前提逆転": "\n".join([
            f"表層リクエスト: {single(assumption['surface_request'])}",
            f"確定課題: {single(assumption['confirmed_deep_problem'])}",
            *(f"- {item['label']}: {item['reason']}" for item in assumption["deep_candidates"]),
        ]),
        "2. ユーザー像": "\n".join(
            f"- {dimension['dim']}: {dimension['value']} ({dimension['confidence']})"
            for dimension in profile["dimensions"]
        ),
        "3. 本質的な目的": "\n\n".join([
            purpose["true_purpose"]["verb_object"], purpose["true_purpose"]["underlying_motivation"],
            *(f"- {round_['finding']}" for round_ in purpose["rounds"]),
        ]),
        "4. 選んだ外部連携": "\n".join(f"- {name}" for name in adopted) or "選択なし",
        "5. 図解": "\n".join(
            f"- {section} {figure.get('caption') or figure['figure_id']}"
            for section, figures in sorted(visuals["sections"].items())
            for figure in figures
        ),
        "7. 設計判断": "\n".join(f"- {item['id']} を見送った理由: {item['reason']}" for item in opts["rejected"]) or "除外された連携なし",
        "8. 未解決事項": "\n".join(f"- {single(issue)}" for issue in unresolved) or "未解決事項なし",
        "9. 引き渡し": "Notion 公開後に引き渡しモードを確定する。",
        "10. 自己評価": "成果物の品質検証後に自己評価を記録する。",
        "11. 成果物": "\n".join(f"- {source}.json" for source in PHASE_SOURCES),
    }
    table = ["| 軸 | 内容 | 根拠 |", "| --- | --- | --- |"]
    for key, label in AXES.items():
        value = "、".join(five[key]) if isinstance(five[key], list) else five[key]
        table.append(f"| {label} | {single(value).replace('|', '&#124;')} | 確認済み |")
    sections["6. 5 軸サマリ"] = "\n".join([
        *table, "", "### 入力→出力 intent contract", "```json",
        json.dumps(intent, ensure_ascii=False, sort_keys=True), "```",
    ])
    ordered = sorted(
        ((heading, body.strip()) for heading, body in sections.items()),
        key=lambda item: int(item[0].split(".", 1)[0]),
    )
    title = f"---\nskill_name_hint: {hint}\npattern: {kickoff['pattern']}\n---\n# {hint}\n"
    markdown = title + "".join(f"\n## {heading}\n\n{body}\n" for heading, body in ordered)
    return markdown, {
        "markdown_sha256": hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
        "sections": dict(ordered), "visuals": visuals,
        "meta": {"skill_name_hint": hint, "generated_at": kickoff["timestamp"], "pattern_code": kickoff["pattern"],
                 "depth": kickoff["depth"], "vocabulary_tier": profile["vocabulary_tier"]},
        "notion_db_properties": {"名前": hint, "パターン": kickoff["pattern"], "深度": kickoff["depth"],
                                 "真の課題": single(five["true_problem"])[:200]},
    }


def render_legacy_context(context: dict) -> str:
    schema = json.loads((REFERENCES / SCHEMA_NAME).read_text(encoding="utf-8"))

    jsonschema.validate(instance=context, schema=schema)
    extra_errors = validate_adopted_uniqueness(context)
    if extra_errors:
        raise ValueError("adopted uniqueness check failed:\n  - " + "\n  - ".join(extra_errors))

    if Environment is None:
        raise RuntimeError(f"bundled jinja2 unavailable: {_JINJA_IMPORT_ERROR}")
    env = Environment(
        loader=FileSystemLoader(str(REFERENCES)),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    env.filters["json_dumps"] = lambda value: json.dumps(
        value, ensure_ascii=False, sort_keys=True, indent=2
    )
    template = env.get_template(TEMPLATE_NAME)
    return template.render(**context)


def render(output_dir: Path) -> Path:
    publication = output_dir / "intake-publication.json"
    context_file = output_dir / "context.json"
    known_kickoff = output_dir / "kickoff.json"
    legacy_context = None
    if not context_file.exists() and not known_kickoff.exists():
        legacy_context = load_context(output_dir)
    if not context_file.exists() and (known_kickoff.exists() or not (legacy_context or {}).get("executive_summary")):
        rendered, projection = assemble_phase_report(output_dir)
        output = output_dir / "intake-final.md"
        output.write_text(rendered, encoding="utf-8")
        publication.write_text(
            json.dumps(projection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
        )
        items = {
            figure["png_path"]: {"path": figure["png_path"], "sha256_16": figure["sha256"][:16], "ext": ".png"}
            for figures in projection["visuals"]["sections"].values() for figure in figures
        }
        manifest = {"items": list(items.values()), "summary": {"total": len(items), "by_ext": {".png": len(items)}}}
        (output_dir / "notion-manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
        )
        return output
    context = legacy_context if legacy_context is not None else load_context(output_dir)
    rendered = render_legacy_context(context)
    out_path = output_dir / "intake-final.md"
    out_path.write_text(rendered, encoding="utf-8")
    publication.write_text(json.dumps({
        "markdown_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
        "legacy_context": context,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: render-intake-final.py <output_dir>", file=sys.stderr)
        return 2
    output_dir = Path(sys.argv[1]).resolve()
    if not output_dir.is_dir():
        print(f"not a directory: {output_dir}", file=sys.stderr)
        return 2
    try:
        out_path = render(output_dir)
    except (OSError, ValueError, jsonschema.ValidationError) as exc:
        print(f"Phase 9 の入力を確認できません: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
