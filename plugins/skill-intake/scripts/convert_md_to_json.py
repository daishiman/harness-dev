#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# [tool.harness]
# metadata = '''
# name: convert_md_to_json
# purpose: 承認済みの Markdown と公開写しを照合して intake.json を作る
# inputs: intake.md と隣の公開候補・公開先の記録
# outputs: intake.json または差し戻し理由
# contexts: [C, E]
# network: false
# write-scope: 指定した JSON と置き換え用の一時ファイル
# dependencies: 冒頭の dependencies を参照
# '''
# ///
"""Convert intake.md (front-matter + sections) to intake.json.

Phase 9 の phase 成果物の経路 (run-intake-finalize の SKILL.md) では、intake.md の隣に
render-intake-final.py が書いた公開候補 intake-publication.json がある。そのときは
  - markdown_sha256 と節の並びが intake.md と一致するかを確かめて `publication` に埋め込み、
  - notion_target を隣の intake-request.json から組み立て表の規則で作る
    (intake-final-source-map.yaml の notion_target。build-intake-json.py の _check_notion_target と同じ規則)。
公開候補が無いときは intake.md を写すだけで、既存の出力先にある notion_target を引き継ぐ。
隣に context.json があるときは context.json の経路 (build-intake-json.py で v2 を作る) なので変換しない。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from notion_config import canonical_notion_id  # noqa: E402

AXIS_HEADINGS: dict[str, list[str]] = {
    'output_target': ['出力先', 'Output Destination'],
    'info_source': ['情報源', 'Information Source'],
    'share_target': ['共有相手', 'Sharing Target'],
    'true_problem': ['真の課題', 'True Problem'],
    'knowledge_assets': ['ナレッジ資産', 'Knowledge Assets'],
}

_HEADING = re.compile(r'^#{1,4}\s+(.*?)\s*$')
_FRONTMATTER = re.compile(r'^---\n([\s\S]*?)\n---\n')
_FM_KV = re.compile(r'^(\w[\w_-]*)\s*:\s*(.*)$')
_INTENT_BLOCK = re.compile(
    r'###\s+入力→出力 intent contract\s*```json\s*([\s\S]*?)\s*```',
    re.M,
)


def parse_sections(md: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    for line in md.splitlines():
        m = _HEADING.match(line)
        if m:
            if current is not None:
                sections[current] = '\n'.join(buf).strip()
            current = m.group(1)
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = '\n'.join(buf).strip()
    return sections


def pick_axis(sections: dict[str, str], keys: list[str]) -> str:
    for k in sections:
        if any(needle in k for needle in keys):
            return sections[k]
    return ''


def parse_five_axes_table(body: str) -> dict[str, str]:
    """Extract §6 5-axis summary table from intake-final-template output."""
    out: dict[str, str] = {}
    axis_by_label = {
        '出力先': 'output_target',
        '情報源': 'info_source',
        '共有相手': 'share_target',
        '真の課題': 'true_problem',
        'ナレッジ資産': 'knowledge_assets',
    }
    for line in body.splitlines():
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 3 or cells[0] in ('軸', '---'):
            continue
        label = re.sub(r'[*`]', '', cells[0]).replace('（MUST）', '').strip()
        key = axis_by_label.get(label)
        # cross_check.py と同じく先勝ち (§6 の 5 軸表を後ろの表で上書きしない)。
        if key and key not in out:
            out[key] = cells[1].strip()
    return out


def parse_intent_contract(body: str) -> dict[str, Any] | None:
    """Extract fenced intent_contract JSON from §6, if present."""
    m = _INTENT_BLOCK.search(body)
    if not m:
        return None
    try:
        value = json.loads(m.group(1))
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def normalize_pattern(raw: str) -> str:
    value = (raw or '').strip().upper()
    if value in {'A', 'B', 'C', 'D', 'E'}:
        return value
    m = re.search(r'パターン:\s*([A-E])', raw or '')
    if m:
        return m.group(1)
    return 'E'


def pick_user_profile(sections: dict[str, str]) -> str:
    for key, value in sections.items():
        if key in ('User Profile', '利用者プロファイル') or 'user-profiler' in key or 'ユーザー像' in key:
            return value
    return ''


def pick_skill_name(meta: dict[str, str], body: str) -> str:
    if meta.get('skill_name_hint') or meta.get('name'):
        return meta.get('skill_name_hint') or meta.get('name') or ''
    m = re.search(r'^#\s+(.+?)(?:\s+—|\s+-|\n)', body, re.M)
    if m:
        raw = m.group(1).strip()
        slug = re.sub(r'[^a-z0-9-]+', '-', raw.lower()).strip('-')
        return slug or raw
    return 'intake-final'


def extract_frontmatter(md: str) -> tuple[dict[str, str], str]:
    m = _FRONTMATTER.match(md)
    if not m:
        return {}, md
    meta: dict[str, str] = {}
    for line in m.group(1).split('\n'):
        kv = _FM_KV.match(line)
        if kv:
            meta[kv.group(1)] = kv.group(2).strip().strip("'\"")
    return meta, md[m.end():]


def convert(md: str) -> dict[str, Any]:
    meta, body = extract_frontmatter(md)
    sections = parse_sections(body)
    five_axes = parse_five_axes_table(body)
    intent_contract = parse_intent_contract(body)
    if not five_axes:
        five_axes = {k: pick_axis(sections, v) for k, v in AXIS_HEADINGS.items()}
    if intent_contract:
        five_axes['intent_contract'] = intent_contract
    integrations_raw = meta.get('integrations', '')
    integrations = [s.strip() for s in re.split(r'\s*,\s*', integrations_raw)] if integrations_raw else []
    pattern = normalize_pattern(meta.get('pattern') or sections.get('skill') or body[:500])
    return {
        'skill_name_hint': pick_skill_name(meta, body),
        'pattern': pattern,
        'user_profile': pick_user_profile(sections),
        '5_axes': five_axes,
        'sections': sections,
        'open_questions': [],
        'integrations': integrations,
        'raw_meta': meta,
        # 検査の前なので PENDING。run-intake-finalize の record-finalize-gates.py が書き戻す。
        'validation': {
            'render': 'PENDING',
            'quality_gate': 'PENDING',
            'cross_check': 'PENDING',
            'failures': [],
        },
    }


def phase_publication_sections(markdown: str) -> list[tuple[str, str]]:
    """番号付き H2 を境界にし、要約や説明内の下位見出しも残す。"""
    parts = re.split(r"^## (\d+\. [^\n]+)\n", markdown, flags=re.MULTILINE)
    return [(label, body.strip()) for label, body in zip(parts[1::2], parts[2::2])]


def read_json(path: Path, retry_phase: str) -> Any:
    """JSON を読む。開けない (権限・ディレクトリ等) か JSON として読めないときは、
    差し戻し先を付けた ValueError にする (validation-flow.md)。"""
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except OSError as exc:
        raise ValueError(f'{path.name} を開けない: {exc} (retry_phase={retry_phase})') from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f'{path.name} を JSON として読めない: {exc} (retry_phase={retry_phase})') from exc


def derive_notion_target(request_path: Path) -> dict[str, Any]:
    """intake-request.json の notion_target から公開先を作る (intake-final-source-map.yaml の notion_target)。

    page_id か page_url の指定があれば mode=update でその page、指定が無ければ (ファイルが無い・null・
    database_id だけ) mode=create-explicit。database_id の指定はそのまま入れる。
    指定の誤りは P1 へ戻す (利用者に確かめ直して intake-request.json を作り直す。validation-flow.md)。
    その名前のものがあるのに開けないとき (ディレクトリ・権限) も、指定が無いとは見なさずに P1 へ戻す。
    """
    requested: Any = None
    if request_path.exists():
        request = read_json(request_path, 'P1')
        if not isinstance(request, dict):
            raise ValueError('intake-request.json は JSON object が必要 (retry_phase=P1)')
        requested = request.get('notion_target')
    if requested is not None and not isinstance(requested, dict):
        raise ValueError('intake-request.json の notion_target が object でも null でもない (retry_phase=P1)')
    requested = requested or {}
    pages = {key: canonical_notion_id(requested[key]) for key in ('page_id', 'page_url') if requested.get(key)}
    if any(value is None for value in pages.values()):
        raise ValueError('intake-request.json の page_id / page_url から Notion の page_id を取り出せない (retry_phase=P1)')
    if len(set(pages.values())) > 1:
        raise ValueError('intake-request.json の page_id と page_url が別のページを指す (retry_phase=P1)')
    if pages:
        target: dict[str, Any] = {
            'mode': 'update', 'page_id': next(iter(pages.values())),
            'source': 'arg' if 'page_id' in pages else 'url',
            'require_update': True, 'allow_create': False,
        }
    else:
        target = {'mode': 'create-explicit', 'source': 'explicit_create',
                  'require_update': False, 'allow_create': True}
    if requested.get('database_id'):
        target['database_id'] = requested['database_id']
    return target


def attach_publication(j: dict[str, Any], md: str, source: Path) -> bool:
    """隣の公開候補を確かめて j に埋め込む。公開候補が無ければ False を返す。"""
    publication = source.with_name('intake-publication.json')
    if not publication.is_file():
        return False
    payload = read_json(publication, 'P9: render からやり直す')
    if not isinstance(payload, dict) or payload.get('markdown_sha256') != hashlib.sha256(md.encode('utf-8')).hexdigest():
        raise ValueError('公開用の内容が intake.md と一致しません (retry_phase=P9: render からやり直す)')
    if 'legacy_context' in payload:
        raise ValueError('intake-publication.json が legacy_context を持つ旧形式です。今の render-intake-final.py は '
                         'context.json の経路で公開候補を書かないので、render からやり直す (retry_phase=P9)')
    sections = payload.get('sections')
    if not isinstance(sections, dict) or list(sections.items()) != phase_publication_sections(md):
        raise ValueError('公開用のセクションと intake.md の本文が一致しません (retry_phase=P9: render からやり直す)')
    j['publication'] = payload
    return True


def write_atomic(destination: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(prefix=f'.{destination.name}.', suffix='.tmp', dir=destination.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            handle.write(text)
        os.replace(tmp, destination)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def main(argv: list[str]) -> int:
    if len(argv) < 1:
        sys.stderr.write('usage: convert_md_to_json.py <intake.md> [intake.json]\n')
        return 2
    source = Path(argv[0]).resolve()
    destination = Path(argv[1]).resolve() if len(argv) > 1 else None
    try:
        if source.with_name('context.json').exists():
            raise ValueError('intake.md の隣に context.json があります。context.json の経路では '
                             'build-intake-json.py で v2 の intake.json を作り、この変換は使いません (retry_phase=P9)')
        md = source.read_text(encoding='utf-8')
        j = convert(md)
        derived = derive_notion_target(source.with_name('intake-request.json')) if attach_publication(j, md, source) else None
        existing_target = None
        if destination is not None and destination.exists():
            existing = read_json(destination, 'P9')
            if not isinstance(existing, dict):
                raise ValueError('既存の intake.json は JSON object が必要 (retry_phase=P9)')
            if 'notion_target' in existing:
                existing_target = existing['notion_target']
                if not isinstance(existing_target, dict):
                    raise ValueError('既存の notion_target は JSON object が必要 (retry_phase=P9)')
        if derived is not None:
            if existing_target is not None and existing_target != derived:
                raise ValueError('既存の intake.json の notion_target が intake-request.json から決まる公開先と違います。'
                                 '公開先の指定を利用者に確かめ直す (retry_phase=P1)')
            j['notion_target'] = derived
        elif existing_target is not None:
            j['notion_target'] = existing_target
    except (OSError, ValueError) as e:
        # exit 2 は必ず差し戻し先を持つ (validation-flow.md)。個別の phase が無い失敗 (intake.md が読めない等) は P9。
        message = str(e) if 'retry_phase=' in str(e) else f'{e} (retry_phase=P9)'
        sys.stderr.write(f'input error: {message}\n')
        return 2
    text = json.dumps(j, ensure_ascii=False, indent=2) + '\n'
    if destination is not None:
        write_atomic(destination, text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
