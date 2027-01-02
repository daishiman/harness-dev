#!/usr/bin/env python3
"""4層の目標Markdownから、独立HTML・履歴インデックス・共通資産を生成する。"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

try:
    from goal_html import DATE_RANGE, read_goal, render_goal, render_index, load_visual_plan, validate_visual_plan, infer_goal_kind as infer_kind
    from goal_content_visuals import require_ai_selection
    from goal_visual_plan_store import previous_plan_paths, coalesce_saved_plans, merge_visual_plans, plan_text, unique_drafts
except ModuleNotFoundError as exc:
    if exc.name and exc.name.startswith('markdown_it'):
        print(json.dumps({'status': 'FAIL', 'error': 'HTML生成にmarkdown-it-pyが必要です。requirements-html.txtを利用してください。Markdownは変更していません。'}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
    raise

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
ASSETS = PLUGIN_ROOT / 'assets/goal-html'
KINDS = {'1': 'weekly', '2': 'monthly', '3': 'quarterly', '4': 'yearly'}
PERIOD = DATE_RANGE


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.duplicates = []
        self.links = []
        self.original = []
        self.capture_original = False
        self.in_original = False
        self.source_hashes = []
        self.navigation_select = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and attrs.get('name') == 'ubm-source-sha256':
            self.source_hashes.append(attrs.get('content', ''))
        if attrs.get('id'):
            if attrs['id'] in self.ids:
                self.duplicates.append(attrs['id'])
            self.ids.add(attrs['id'])
        if tag == 'details' and attrs.get('id') == 'original-source':
            self.in_original = True
        if tag == 'pre' and self.in_original:
            self.capture_original = True
        if tag == 'a' and set(attrs.get('class', '').split()) & {'toc-link', 'toc-category-link', 'chapter-shortcut', 'period-link', 'record-link', 'archive-row', 'brand', 'back-to-top', 'skip-link', 'topic-jump', 'goal-path-link', 'evidence-link', 'goal-peek-open', 'snapshot-source', 'snapshot-detail', 'content-source'}:
            self.links.append(attrs.get('href', ''))
        if tag == 'select':
            self.navigation_select = attrs.get('id') == 'period-jump'
        if tag == 'option' and attrs.get('value') and self.navigation_select:
            self.links.append(attrs['value'])
    def handle_endtag(self, tag):
        if tag == 'pre':
            self.capture_original = False
        if tag == 'details':
            self.in_original = False
        if tag == 'select':
            self.navigation_select = False
    def handle_data(self, data):
        if self.capture_original:
            self.original.append(data)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_output(output, records, visual_plan=None):
    if (output / 'index.html').read_text() != render_index(records):
        raise ValueError('履歴インデックスが原文からの生成結果に一致しません')
    parsers = {}
    for path in [output / 'index.html', *(output / r.filename for r in records)]:
        parser = Structure(); parser.feed(path.read_text()); parsers[path.name] = parser
        if parser.duplicates:
            raise ValueError('HTML内のID重複: ' + path.name)
    for record in records:
        if parsers[record.filename].source_hashes != [record.digest]:
            raise ValueError('原文ハッシュmetaの欠落・重複・不一致: ' + record.filename)
        if ''.join(parsers[record.filename].original) != record.original:
            raise ValueError('原文全文の保持に失敗: ' + record.filename)
        if sha(record.path) != record.digest:
            raise ValueError('生成中に元のMarkdownが変更されました: ' + str(record.path))
        if (output / record.filename).read_text() != render_goal(record, records, visual_plan):
            raise ValueError('HTMLが原文と図解プランからの生成結果に一致しません: ' + record.filename)
    for name, parser in parsers.items():
        for href in parser.links:
            url = urlsplit(href)
            if url.scheme or url.netloc:
                raise ValueError('ナビゲーションに外部URLを使えません: ' + href)
            target_name = unquote(url.path) if url.path else name
            if target_name not in parsers:
                raise ValueError('リンク先のHTMLがありません: ' + href)
            if url.fragment and unquote(url.fragment) not in parsers[target_name].ids:
                raise ValueError('目次のリンク先がありません: ' + href)
    for name in ['goal.css', 'goal.js']:
        if sha(output / name) != sha(ASSETS / name):
            raise ValueError('共通表示資産の欠落またはバージョン不一致: ' + name)
    return {'original_preserved': True, 'source_hash_meta_matches': True, 'unique_ids': True, 'navigation_targets_exist': True, 'source_files_unchanged': True, 'shared_assets_match': True, 'render_matches_source_and_visual_plan': True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--goal-dir', type=Path, help='既存目標のディレクトリ。archiveは走査しない')
    parser.add_argument('--file', type=Path, action='append', default=[], help='今回の検証済み下書き。既存の同名ファイルより優先。反復可')
    parser.add_argument('--output-dir', type=Path, required=True, help='正式保存前の一時HTML生成先')
    parser.add_argument('--check', action='store_true', help='再生成せず、既存HTMLの内容とリンクを検査する')
    parser.add_argument('--visual-map', type=Path, help='原文のハッシュ・行範囲・引用に拘束したAIの表示プランJSON')
    parser.add_argument('--previous-visual-map', type=Path, help='引継ぐ過去の表示プラン。省略時は出力先、次に目標設定/HTMLの保存済みプランを使う')
    parser.add_argument('--publication-manifest', type=Path, help='--check時に、全生成物が同じ保存計画へSHA付きで列挙されていることも検査する')
    parser.add_argument('--history-only', action='store_true', help='今回の目標を含まない履歴だけの変換。AIの選定なしと結果へ記録する')
    args = parser.parse_args(argv)
    args.file = unique_drafts(args.file)
    if args.publication_manifest and not args.check:
        raise ValueError('--publication-manifestは--checkと併用してください')
    if args.publication_manifest and not args.goal_dir:
        raise ValueError('保存位置の照合には--goal-dirも指定してください')
    if not args.goal_dir and not args.file:
        parser.error('--goal-dir または --file が必要です')
    if args.history_only and (args.file or args.visual_map or args.previous_visual_map):
        raise ValueError('--history-only は --file・--visual-map と併用できません')
    if not args.visual_map and not args.history_only:
        raise ValueError('AIによる主目標・重要数字の選定がありません。extract-goal-visuals.pyの入力から原文を読んで図解プランを作り、--visual-mapで渡してください')
    output = args.output_dir.resolve()
    if args.goal_dir and not args.check:
        source_root = args.goal_dir.resolve()
        if output == source_root or source_root in output.parents:
            raise ValueError('正式な目標ディレクトリ内へ直接生成できません。一時ディレクトリを指定してください')
    vault = os.environ.get('UBM_VAULT_ROOT')
    if vault and not args.check:
        official = (Path(vault).resolve() / '05_Project/UBM/目標設定')
        if output == official or official in output.parents:
            raise ValueError('正式保存は承認付きpublicationで行ってください')
    paths = {}
    skipped = []
    notices = []
    if args.goal_dir:
        if args.goal_dir.exists() and not args.goal_dir.is_dir():
            raise ValueError('目標ディレクトリがありません')
        if not args.goal_dir.exists():
            if not args.file:
                raise ValueError('目標ディレクトリがありません')
            notices.append('目標ディレクトリは未作成のため既存記録0件として処理。今回の下書きだけを生成します')
        for path in sorted(args.goal_dir.glob('UBM - *.md')):
            if infer_kind(path) and '（提出）' not in path.name:
                paths[path.name] = path
            else:
                skipped.append(path.name)
    for path in args.file:
        if not path.is_file() or not infer_kind(path):
            raise ValueError('種別と期間が分かるUBMファイル名が必要です: ' + str(path))
        paths[path.name] = path
    if not paths:
        raise ValueError('生成できる目標ファイルがありません')
    records = [read_goal(path, infer_kind(path)) for path in paths.values()]
    visual_plan = load_visual_plan(args.visual_map, records) if args.visual_map else None
    previous = previous_plan_paths(args.previous_visual_map, output, args.goal_dir)
    if args.history_only and previous:
        raise ValueError('保存済みの選定を消さないため、--history-onlyではなく--visual-mapで今回のプランを指定してください')
    selection = {'mode': 'history_only', 'targets': []}
    if visual_plan is not None:
        selected = {x['file'] for x in visual_plan.get('snapshots', [])}
        targets = sorted({p.name for p in args.file} or selected)
        if not targets:
            raise ValueError('AIの選定が不足しています。図解プランに主目標と重要数字（snapshots）がありません')
        # 今回のAI返却自体を先に検査する。履歴の摘要で今回の欠落を埋めない。
        coverage = require_ai_selection(visual_plan, records, sorted(set(targets) | selected))
        visual_plan = merge_visual_plans(visual_plan, coalesce_saved_plans(previous, set(targets)), records, targets)
        validate_visual_plan(visual_plan, records)
        selected = {x['file'] for x in visual_plan.get('snapshots', [])}
        selection = {'mode': 'ai_plan' if args.file else 'saved_plan_rebuild', 'plan_sha256': sha(args.visual_map), 'targets': coverage,
                     'previous_plans': [{'path': str(path), 'sha256': sha(path)} for path in previous],
                     'pages_without_snapshot': sum(r.path.name not in selected for r in records)}
    if not args.check:
        output.mkdir(parents=True, exist_ok=True)
        (output / 'goal.css').write_bytes((ASSETS / 'goal.css').read_bytes())
        (output / 'goal.js').write_bytes((ASSETS / 'goal.js').read_bytes())
        for record in records:
            (output / record.filename).write_text(render_goal(record, records, visual_plan))
        (output / 'index.html').write_text(render_index(records))
        if visual_plan is not None:
            (output / 'visual-plan.json').write_text(plan_text(visual_plan))
    if visual_plan is not None and (not (output / 'visual-plan.json').is_file() or (output / 'visual-plan.json').read_text() != plan_text(visual_plan)):
        raise ValueError('生成に使った表示プランが保存されていないか変更されています')
    checks = validate_output(output, records, visual_plan)
    files = [output / 'index.html', output / 'goal.css', output / 'goal.js', *(output / r.filename for r in records)]
    if visual_plan is not None:
        files.append(output / 'visual-plan.json')
    artifact_hashes = {path.name: sha(path) for path in files}
    metadata_path = output / 'html-generation.json'
    metadata = {'schema_version': 1, 'sources': {record.path.name: record.digest for record in records},
                'plan_sha256': sha(output / 'visual-plan.json') if visual_plan is not None else None,
                'outputs': artifact_hashes, 'selection_mode': selection['mode']}
    if args.check:
        if not metadata_path.is_file():
            raise ValueError('生成記録html-generation.jsonがありません。原文と表示プランから再生成してください')
        saved = json.loads(metadata_path.read_text())
        if not isinstance(saved, dict) or any(saved.get(key) != metadata[key] for key in ['schema_version', 'sources', 'plan_sha256', 'outputs']):
            raise ValueError('表示プランまたは成果物が生成記録のSHAと一致しません')
    else:
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, sort_keys=True, indent=2) + '\n')
    files.append(metadata_path)
    if args.publication_manifest:
        manifest = json.loads(args.publication_manifest.read_text())
        if not isinstance(manifest, dict):
            raise ValueError('保存計画は辞書が必要です')
        entries = manifest.get('entries', [])
        if not isinstance(entries, list):
            raise ValueError('保存計画のentriesは配列が必要です')
        roots = manifest.get('roots', {})
        if not isinstance(roots, dict):
            raise ValueError('保存計画のrootsは辞書が必要です')
        for path in files:
            included = any(isinstance(entry, dict) and isinstance(entry.get('source'), str)
                           and entry.get('operation') == 'write'
                           and isinstance(roots.get(entry.get('root')), str)
                           and entry.get('path') == 'HTML/' + path.name
                           and Path(roots[entry['root']]).resolve() == args.goal_dir.resolve()
                           and Path(entry['source']).resolve() == path.resolve()
                           and entry.get('new_sha256') == sha(path) for entry in entries)
            if not included:
                raise ValueError('保存計画に生成物がないかSHAが異なります: ' + path.name)
        checks['publication_includes_all_generated_outputs'] = True
    result = {'status': 'PASS', 'checks': checks, 'visual_selection': selection, 'goal_pages': len(records), 'skipped': skipped, 'notices': notices,
              'outputs': [{'path': str(path), 'sha256': sha(path)} for path in files]}
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        print(json.dumps({'status': 'FAIL', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
