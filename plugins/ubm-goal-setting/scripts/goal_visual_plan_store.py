#!/usr/bin/env python3
"""今回のAI選定と保存済みの履歴を統合し、原文改訂の見落としを防ぐ。"""
import hashlib
import json
from pathlib import Path

OWNED_ARRAYS = ('topics', 'snapshots', 'content_diagrams', 'diagram_decisions')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plan_text(plan):
    return json.dumps(plan, ensure_ascii=False, sort_keys=True, indent=2) + '\n'


def unique_drafts(paths):
    found = {}
    for path in paths:
        if path.name in found and path.resolve() != found[path.name].resolve():
            raise ValueError('同名の別下書きを同時に渡せません: ' + path.name)
        found[path.name] = path
    return list(found.values())


def previous_plan_paths(explicit, output, goal_dir=None):
    if explicit:
        if not explicit.is_file():
            raise ValueError('引継ぐ表示プランがありません: ' + str(explicit))
    candidates = ([goal_dir / 'HTML/visual-plan.json'] if goal_dir else []) + ([explicit] if explicit else []) + [output / 'visual-plan.json']
    found = {}
    for path in candidates:
        if path.is_file():
            found.setdefault(path.resolve(), path)
    return list(found.values())


def entry_key(key, item):
    if key == 'snapshots' or key == 'diagram_decisions':
        return item['file'], item['view']
    if key == 'relationships':
        return tuple((item[end]['file'], item[end]['section_index'], item[end]['quote']) for end in ('from', 'to'))
    return item['file'], item['section_index'], item.get('heading', '')


def coalesce_saved_plans(paths, targets):
    """正式保存と作業中の選定を両方保全し、同じ根拠の判断が異なる場合は止める。"""
    if not paths:
        return None
    result = {'schema_version': 1, 'sources': {}}
    rows = {key: {} for key in (*OWNED_ARRAYS, 'relationships')}
    for path in paths:
        plan = json.loads(path.read_text())
        if not isinstance(plan, dict) or plan.get('schema_version') != 1 or not isinstance(plan.get('sources'), dict):
            raise ValueError('保存済み表示プランの形式を確認してください: ' + str(path))
        for name, source_digest in plan['sources'].items():
            if name in targets:
                continue
            if name in result['sources'] and result['sources'][name] != source_digest:
                raise ValueError('保存済みプランの原文SHAが競合しています。--fileで選び直してください: ' + name)
            result['sources'][name] = source_digest
        for key in rows:
            items = plan.get(key, [])
            if not isinstance(items, list) or any(not isinstance(x, dict) for x in items):
                raise ValueError('保存済みプランの配列が不正です: ' + key)
            for item in items:
                try:
                    touches = any(item[end]['file'] in targets for end in ('from', 'to')) if key == 'relationships' else item['file'] in targets
                    if touches:
                        continue
                    identity = entry_key(key, item)
                except (KeyError, TypeError) as exc:
                    raise ValueError('保存済みプランの項目形式が不正です: ' + key) from exc
                if identity in rows[key] and rows[key][identity] != item:
                    raise ValueError('保存済みの選定が競合しています。対象ファイルを--fileで選び直してください: ' + key)
                rows[key][identity] = item
        for key, value in plan.items():
            if key not in (*OWNED_ARRAYS, 'relationships', 'sources'):
                result.setdefault(key, value)
    for key, items in rows.items():
        result[key] = list(items.values())
    return result


def merge_visual_plans(incoming, previous, records, targets):
    """今回対象は選び直し、対象外の選定済み履歴は同じ原文SHAでのみ引き継ぐ。"""
    by_name = {record.path.name: record for record in records}
    if not isinstance(incoming, dict) or incoming.get('schema_version') != 1:
        raise ValueError('今回の表示プランはschema_version:1の辞書が必要です')
    if previous is None:
        normalized = dict(incoming)
        for key in (*OWNED_ARRAYS, 'relationships'):
            normalized.setdefault(key, [])
        return normalized
    if not isinstance(previous, dict) or previous.get('schema_version') != 1:
        raise ValueError('保存済み表示プランの形式を確認してください')
    for plan in (incoming, previous):
        if not isinstance(plan.get('sources', {}), dict):
            raise ValueError('表示プランのsourcesは辞書にしてください')
        for key in (*OWNED_ARRAYS, 'relationships'):
            items = plan.get(key, [])
            if not isinstance(items, list) or any(not isinstance(x, dict) for x in items):
                raise ValueError('表示プランの配列形式が不正です: ' + key)
        if any(not isinstance(x.get(end), dict) for x in plan.get('relationships', []) for end in ('from', 'to')):
            raise ValueError('表示プランの関係の端点が不正です')
    targets = set(targets)
    for name, source_digest in previous.get('sources', {}).items():
        if name not in targets and (name not in by_name or by_name[name].digest != source_digest):
            raise ValueError('過去の選定元が変更されています。--fileで再選定対象へ追加してください: ' + name)
    # 対象外の過去選定を今回のJSONで上書きしない。今回変更するファイルは--fileで明示する。
    for key in OWNED_ARRAYS:
        for item in incoming.get(key, []):
            if item.get('file') in targets:
                continue
            prior = [x for x in previous.get(key, []) if x.get('file') == item.get('file')]
            if item not in prior:
                raise ValueError('過去の選定を変更するファイルも--fileへ追加してください: ' + item['file'])
    for edge in incoming.get('relationships', []):
        if not any(edge[end]['file'] in targets for end in ('from', 'to')) and edge not in previous.get('relationships', []):
            raise ValueError('対象外の履歴関係を変更できません。関係するファイルを--fileへ追加してください')
    merged = dict(previous)
    merged.update(incoming)
    merged['sources'] = {name: sha for name, sha in previous.get('sources', {}).items() if name not in targets}
    merged['sources'].update(incoming.get('sources', {}))
    for key in OWNED_ARRAYS:
        kept = [x for x in previous.get(key, []) if x.get('file') not in targets]
        fresh = incoming.get(key, [])
        merged[key] = fresh + [x for x in kept if x not in fresh]
    def touches_target(edge):
        return any(edge.get(end, {}).get('file') in targets for end in ('from', 'to'))
    kept = [x for x in previous.get('relationships', []) if not touches_target(x)]
    fresh = incoming.get('relationships', [])
    merged['relationships'] = fresh + [x for x in kept if x not in fresh]
    return merged
