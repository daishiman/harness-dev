#!/usr/bin/env python3
"""Claude Code等の親セッションへ渡す、原文拘束付きの図解入力を準備する。"""
import argparse
import json
import os
import sys
from pathlib import Path

try:
    from goal_html import read_goal, related_records, narrative_parts, infer_goal_kind
    from goal_visual_plan_store import previous_plan_paths, digest, unique_drafts
except ModuleNotFoundError as exc:
    # render-goal-html.py より先に走るので、依存の不足はここで案内する。
    if exc.name and exc.name.startswith('markdown_it'):
        print(json.dumps({'status': 'FAIL', 'error': 'HTML生成にmarkdown-it-pyが必要です。requirements-html.txtを利用してください。Markdownは変更していません。'}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
    raise

KINDS = {'1': 'weekly', '2': 'monthly', '3': 'quarterly', '4': 'yearly'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--goal-dir', type=Path, required=True)
    parser.add_argument('--file', type=Path, action='append', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--previous-visual-map', type=Path, help='保存済み表示プラン。省略時は目標設定/HTML/visual-plan.jsonを参照する')
    args = parser.parse_args()
    args.file = unique_drafts(args.file)
    if args.output.suffix.lower() != '.json':
        raise ValueError('入力索引は一時の.jsonファイルへ出力してください')
    if os.environ.get('UBM_VAULT_ROOT'):
        official = Path(os.environ['UBM_VAULT_ROOT']).resolve() / '05_Project/UBM/目標設定'
        if args.output.resolve() == official or official in args.output.resolve().parents:
            raise ValueError('正式な目標フォルダへ入力索引を直接保存できません')
    if args.goal_dir.exists() and not args.goal_dir.is_dir():
        raise ValueError('目標ディレクトリがありません')
    paths = {p.name: p for p in args.goal_dir.glob('UBM - *.md') if infer_goal_kind(p) and '（提出）' not in p.name}
    for path in args.file:
        if not path.is_file() or not infer_goal_kind(path):
            raise ValueError('種別と期間が分かるUBMファイル名が必要です: ' + str(path))
        paths[path.name] = path
    records = [read_goal(p, infer_goal_kind(p)) for p in paths.values()]
    if args.goal_dir.resolve() in args.output.resolve().parents or args.output.resolve() in {r.path.resolve() for r in records}:
        raise ValueError('原文ディレクトリ内へ直接保存せず、一時JSONの出力先を指定してください')
    selected = {}
    for path in args.file:
        record = next(r for r in records if r.path.name == path.name)
        selected[record.path.name] = record
        for related, overlaps in related_records(record, records).values():
            if overlaps:
                selected[related.path.name] = related
    outline = {'schema_version': 1, 'sources': {name: r.digest for name, r in selected.items()}, 'targets': [{'file': r.path.name, 'views': r.views} for r in (next(x for x in records if x.path.name == p.name) for p in args.file)], 'records': []}
    previous = previous_plan_paths(args.previous_visual_map, args.output.parent / 'html', args.goal_dir)
    if args.output.resolve() in {path.resolve() for path in previous}:
        raise ValueError('保存済み表示プランを入力索引で上書きできません。別の一時JSONへ出力してください')
    outline['previous_plans'] = [{'path': str(path.resolve()), 'sha256': digest(path)} for path in previous]
    outline['handoff'] = {'actor': 'host_ai_session', 'required': '原文を読み、targets全viewの主目標・重要数字と図の作成または省く理由を選定する。参照・履歴は今回の対象と区別する。'}
    for record in selected.values():
        sections = []
        for section in record.sections:
            sections.append({'section_index': section.index, 'title': section.title, 'view': section.group, 'body': section.body,
                             'topics': [{'heading': heading, 'lines': [{'line': i, 'text': line} for i, line in enumerate(body.splitlines(keepends=True), 1)]}
                                        for heading, body in narrative_parts(section.body) if heading and len(body) >= 600]})
        outline['records'].append({'file': record.path.name, 'kind': record.kind, 'period': record.period, 'sections': sections})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(outline, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': 'PASS', 'records': len(selected), 'output': str(args.output), 'source_files_changed': False}, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        import sys
        print(json.dumps({'status': 'FAIL', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
