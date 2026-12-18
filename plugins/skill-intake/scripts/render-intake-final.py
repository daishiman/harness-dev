#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["Jinja2"]
# [tool.harness]
# metadata = '''
# name: render-intake-final
# purpose: phase の成果物または既存 context から確定文書を描画
# inputs: 成果物ディレクトリと任意の --context、--out
# outputs: Markdown、phase 成果物の経路では公開候補と添付 manifest
# contexts: [C, E]
# network: false
# write-scope: 成果物ディレクトリまたは指定した Markdown
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""Render intake-final.md from per-phase JSON outputs or an assembled context.json.

Usage:
    python3 render-intake-final.py <output_dir>
    python3 render-intake-final.py <output_dir> --context <context.json> --out <markdown>

Phase 9 の経路は <output_dir>/context.json の有無で決まる (run-intake-finalize の SKILL.md)。
  - phase 成果物の経路 (context.json が無い。新しい試行の既定): Phase 1〜8 の JSON と summary.md を
    生成元の契約で検査し、intake-final.md と公開候補 intake-publication.json と notion-manifest.json に
    まとめる。intake.json は convert_md_to_json.py が公開候補を埋め込んで作る。
  - context.json の経路 (組み立て表で context.json を組んだとき): context.json (intake-final-schema.json
    の形) を Jinja2 テンプレートで描画し、intake-final.md だけを書く。intake.json は build-intake-json.py
    が v2 で作り、公開は context.json から行うので、公開候補は書かない。
--context / --out を渡したときは、その context だけを描画して --out へ Markdown だけを書く
(改訂候補用。正本の intake-final.md には触れない)。
各 phase の JSON を寄せ集めて context の代わりにすることはしない
(欠けた項目が別ファイルの同名キーで黙って埋まるのを防ぐ)。

context の検証 (どれか 1 つでも落ちたら何も書かずに exit 1):
  1. context が JSON object であること
  2. context と <output_dir>/intake.json の両方に notion_target があれば一致すること
     (context に無いときは intake.json から補わない。欠けは 3 の required で落とす)
  3. intake-final-schema.json による JSON Schema 検証
  4. options.groups[].options[] で adopted:true が各グループ厳密に 1 件であること
  5. template が context に無い項目を読まないこと (StrictUndefined で止まったら
     その項目名を出して落とす。書きかけの intake-final.md は残さない)

exit: 0 = 書いた / 1 = 入力の欠けか検証の不合格 (フェーズ成果物の欠けは retry_phase を示す)
      2 = 使い方の誤りまたは同梱スキーマの不備
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from prepare_notion_assets import read_visual_png
from _vendor import activate as _activate_vendor
_activate_vendor()
import _jsonschema_compat as jsonschema
try:
    from jinja2 import Environment, FileSystemLoader, StrictUndefined, UndefinedError
except Exception as exc:
    Environment = FileSystemLoader = StrictUndefined = None

    class UndefinedError(Exception):
        """jinja2 が読めないときの置き場。render() は jinja2 無しでは先に止まる。"""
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


class RenderInputError(ValueError):
    """context が無い・読めない・検証に落ちたときの失敗。"""


def load_context(output_dir: Path, context_path: Path) -> dict:
    if not context_path.is_file():
        raise RenderInputError(
            f"context が無い: {context_path} "
            "(--context または --out を指定したときは既存の context.json が必要。"
            "新しく実行するときは引数なしで phase 成果物の経路を使う)"
        )
    try:
        context = json.loads(context_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RenderInputError(f"context を JSON として読めない: {context_path}: {exc}") from exc
    if not isinstance(context, dict):
        raise RenderInputError("context は JSON object が必要")

    intake_path = output_dir / "intake.json"
    if intake_path.is_file():
        try:
            intake = json.loads(intake_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise RenderInputError(f"intake.json を JSON として読めない: {intake_path}: {exc}") from exc
        if not isinstance(intake, dict):
            raise RenderInputError("intake.json は JSON object が必要")
        if "notion_target" in intake and "notion_target" in context:
            if context["notion_target"] != intake["notion_target"]:
                raise RenderInputError("context の notion_target が前回の intake.json と一致しない (改訂で出力先を変えない)")
    return context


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
        try:
            artifact = json.loads(path.read_text(encoding="utf-8"))
            jsonschema.validate_file(artifact, SKILLS / schema_rel)
        except RecursionError as exc:
            raise ValueError(f"retry_phase=P{phase} {path.name}: 入力が検査できる入れ子の深さを超えています") from exc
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
    """intake-final-schema.json の形の context をテンプレートで描画した Markdown を返す (書かない)。"""
    try:
        jsonschema.validate_file(context, REFERENCES / SCHEMA_NAME)
    except jsonschema.ValidationError as exc:
        location = "/".join(str(part) for part in getattr(exc, "absolute_path", ()) or ())
        raise RenderInputError(f"context が intake-final-schema.json に合わない ({location or '<root>'}): {exc}") from exc
    extra_errors = validate_adopted_uniqueness(context)
    if extra_errors:
        raise RenderInputError("adopted uniqueness check failed:\n  - " + "\n  - ".join(extra_errors))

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
    try:
        return template.render(**context)
    except UndefinedError as exc:
        raise RenderInputError(
            f"template が context に無い項目を読んだ: {exc} "
            "(schema で必須でない項目なら template 側で `is defined` か `| default(...)` を通す)"
        ) from exc


def render(output_dir: Path, context_path: Path | None = None, out_path: Path | None = None) -> Path:
    """context_path も out_path も無いときは正本を描画する。どちらかを渡したときは候補の Markdown だけを書く。"""
    canonical = context_path is None and out_path is None
    context_file = context_path or output_dir / "context.json"
    out_path = out_path or output_dir / "intake-final.md"
    if canonical and not context_file.exists():
        rendered, projection = assemble_phase_report(output_dir)
        out_path.write_text(rendered, encoding="utf-8")
        (output_dir / "intake-publication.json").write_text(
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
        return out_path
    context = load_context(output_dir, context_file)
    rendered = render_legacy_context(context)
    out_path.write_text(rendered, encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="render-intake-final.py", description=__doc__.splitlines()[0])
    parser.add_argument("output_dir")
    parser.add_argument("--context", help="改訂候補の context。既定は <output_dir>/context.json、無ければフェーズ成果物")
    parser.add_argument("--out", help="候補の Markdown の書き先。既定は <output_dir>/intake-final.md")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    output_dir = Path(args.output_dir).resolve()
    if not output_dir.is_dir():
        print(f"not a directory: {output_dir}", file=sys.stderr)
        return 2
    context_path = Path(args.context).resolve() if args.context else None
    out_path = Path(args.out).resolve() if args.out else None
    try:
        written = render(output_dir, context_path, out_path)
    except jsonschema.SchemaError as exc:
        print(f"render-intake-final: 同梱スキーマの不備: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError, jsonschema.ValidationError) as exc:
        print(f"render-intake-final: Phase 9 の入力を確認できません: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
