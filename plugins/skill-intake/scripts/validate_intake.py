#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: validate_intake
# purpose: intake の 5 軸とユーザープロファイルの必須項目を検査
# inputs: v1 または v2 の intake JSON
# outputs: 必須項目の検査結果
# contexts: [C, E]
# network: false
# write-scope: なし
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""5 軸 + user_profile の必須キー存在を検証。v1 (5_axes / five_axes.rows[]) と v2 (sections.6_five_axes_summary.axes[]) の両方を読む。"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_completeness import axis_value_text, normalize_axes  # noqa: E402  (正規化の正本)

REQUIRED_AXES = ['output_target', 'info_source', 'share_target', 'true_problem', 'knowledge_assets']
AXIS_FALLBACK = {'output_target': 'output_destination'}


def _sections(intake):
    sections = intake.get('sections')
    return sections if isinstance(sections, dict) else {}


def has_five_axes(intake):
    """v1 5_axes / five_axes と v2 sections.6_five_axes_summary のどれかがあれば真。"""
    return ('5_axes' in intake or 'five_axes' in intake
            or isinstance(_sections(intake).get('6_five_axes_summary'), dict))


def has_user_profile(intake):
    """v1 user_profile / profile(.dimensions) / v2 sections.2_user_profile.dimensions のどれかがあれば真。"""
    if 'user_profile' in intake:
        return True
    prof = intake.get('profile')
    if isinstance(prof, dict) and bool(prof.get('dimensions') or prof):
        return True
    v2 = _sections(intake).get('2_user_profile')
    return isinstance(v2, dict) and bool(v2.get('dimensions'))


def validate(intake):
    errors = []
    if not isinstance(intake, dict):
        return {'ok': False, 'errors': ['intake is not an object']}
    if not has_five_axes(intake):
        errors.append('missing top-level key: 5_axes (or five_axes / sections.6_five_axes_summary)')
    if not has_user_profile(intake):
        errors.append('missing top-level key: user_profile (or profile / sections.2_user_profile)')
    axes = normalize_axes(intake) if has_five_axes(intake) else None
    if not axes:
        errors.append('5_axes/five_axes missing or not an object')
    else:
        for k in REQUIRED_AXES:
            fb = AXIS_FALLBACK.get(k)
            present = (k in axes) or (fb and fb in axes)
            if not present:
                errors.append(f'5_axes.{k} missing')
                continue
            raw = axes[k] if k in axes else axes[fb]
            text = axis_value_text(raw)
            if text is None or text.strip() == '':
                errors.append(f'5_axes.{k} empty')
    up = intake.get('user_profile')
    if up is not None and not isinstance(up, (dict, str)):
        errors.append('user_profile invalid type')
    return {'ok': len(errors) == 0, 'errors': errors}


def main(argv):
    if len(argv) < 2:
        sys.stderr.write('usage: validate_intake.py <intake.json>\n')
        return 2
    try:
        with open(argv[1], 'r', encoding='utf-8') as f:
            intake = json.load(f)
    except Exception as e:
        sys.stderr.write(f'input error: {e}\n')
        return 2
    r = validate(intake)
    sys.stdout.write(json.dumps(r, ensure_ascii=False, indent=2) + '\n')
    return 0 if r['ok'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
