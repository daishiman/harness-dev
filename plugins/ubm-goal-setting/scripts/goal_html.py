#!/usr/bin/env python3
"""目標の原文を保持したまま、見出し・箇条書き・期日を表示用に構造化する。"""
from dataclasses import dataclass
from pathlib import Path
from datetime import date, timedelta
import hashlib
import html
import json
import re
from urllib.parse import quote
from markdown_it import MarkdownIt
from markdown_it.token import Token
from goal_content_visuals import validate_content_visuals, snapshot_html, content_diagrams_html, label_numbers, visible_text, visible, MONEY_LABEL

KINDS = {'yearly': '年間', 'quarterly': '3か月', 'monthly': '月間', 'weekly': '週間'}
CATEGORIES = [('goals', '目標・成果'), ('actions', '行動・習慣'), ('review', '実績・振り返り'), ('context', '前提・基本情報')]
DATE_RANGE = re.compile(r'(\d{4}-\d{2}-\d{2})[〜~～](\d{4}-\d{2}-\d{2})')
MD = MarkdownIt('commonmark', {'html': False, 'breaks': True}).enable('table').enable('strikethrough').disable('image')


def e(value):
    return html.escape(str(value), quote=True)


def inline(value):
    return MD.renderInline(value)


MONEY_WORD = MONEY_LABEL


def format_money_text(text, money_context=False):
    """表示だけを整形。円・金額ラベル、金額を扱う節の値に限定し、年・人数・日付は除く。"""
    monetary = money_context or bool(MONEY_WORD.search(text))
    number = re.compile(r'(?<![0-9A-Za-z_,])([0-9][0-9,]*(?:\.[0-9]+)?)(?![0-9,])')

    def replace(match):
        raw = match[1]
        after, before = text[match.end():], text[:match.start()]
        explicit_currency = bool(re.match(r'\s*(?:兆|億|万)?円', after))
        if not explicit_currency:
            if not monetary or re.match(r'\s*(?:年|月|日|時|分|秒|人|社|名|件|回|本|個|%|％)', after):
                return raw
            if re.search(r'[./:]$', before) or re.match(r'[./:]|-\d', after):
                return raw
        clean = raw.replace(',', '')
        integer, dot, decimal = clean.partition('.')
        if len(integer) <= 3:
            return raw
        return f'{int(integer):,}' + (dot + decimal if dot else '')

    return number.sub(replace, text)


def plain_label(value):
    value = re.sub(r'（提出）|\(提出\)', '', value.replace('【', '').replace('】', '')).strip()
    return format_money_text(re.sub(r'\s*\d{4}-\d{2}-\d{2}[〜~～]\d{4}-\d{2}-\d{2}\s*$', '', value).strip())


def normalize_display_markdown(text):
    """行頭の和文箇条書きだけをMarkdown記法へ。コード内・本文中の中黒は触らない。"""
    output = []
    fence = None
    japanese_list = False
    for line in text.splitlines(keepends=True):
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            japanese_list = False
            if fence is None:
                fence = marker[1][0]
            elif marker[1][0] == fence:
                fence = None
        if fence is None and not line.startswith(('    ', '\t')):
            if japanese_list and line.strip() and not re.match(r'^(\s|・|[-*+#>`]|\d+[.)])', line):
                output.append('\n')
                japanese_list = False
            if line.startswith('・'):
                japanese_list = True
            elif not line.strip() or re.match(r'^#{1,6}\s', line):
                japanese_list = False
            line = re.sub(r'^(\s*)・\s?', r'\1- ', line)
        output.append(line)
    return ''.join(output)


def sentence_breaks(children):
    """句点の後を改行する。引用・括弧の中、リンク、コード、既存改行は保つ。"""
    result, brackets = [], []
    pending = False
    link_depth = 0
    opening = {'「': '」', '『': '』', '（': '）', '(': ')'}
    for child in children:
        if child.type in {'softbreak', 'hardbreak'}:
            pending = False
            result.append(child)
            continue
        if child.type == 'link_open':
            if pending:
                result.append(Token('softbreak', 'br', 0))
                pending = False
            link_depth += 1
        elif child.type == 'link_close':
            link_depth -= 1
        if child.type != 'text' or link_depth:
            if child.type == 'code_inline' and pending:
                result.append(Token('softbreak', 'br', 0))
                pending = False
            result.append(child)
            continue
        buffer = ''
        for char in child.content:
            if pending and not char.isspace() and char not in '。！？、」』）)':
                if buffer:
                    part = Token('text', '', 0); part.content = buffer; result.append(part)
                    buffer = ''
                result.append(Token('softbreak', 'br', 0))
                pending = False
            if char in opening:
                brackets.append(opening[char])
            elif brackets and char == brackets[-1]:
                brackets.pop()
                if not brackets and buffer.rstrip('」』）)').endswith('。'):
                    pending = True
            buffer += char
            if char == '。' and not brackets:
                pending = True
        if buffer:
            part = Token('text', '', 0); part.content = buffer; result.append(part)
    return result


def render_markdown(text, money_context=False):
    tokens = MD.parse(normalize_display_markdown(text))
    for token_index, token in enumerate(tokens):
        if token.type == 'paragraph_open':
            token.attrSet('data-aidd-copy', 'value')
        if token.type != 'inline' or not token.children:
            continue
        monetary = money_context or bool(MONEY_WORD.search(token.content))
        for child in token.children:
            if child.type == 'text':
                child.content = format_money_text(child.content, monetary)
        if token_index and tokens[token_index - 1].type in {'heading_open', 'th_open', 'td_open'}:
            continue
        children = token.children
        # 装飾は文字列の既存のラベルと期日に限る。語句や数字の推定は行わない。
        first = children[0]
        task = None
        if first.type == 'text':
            task_match = re.match(r'^\[([ xX])\]\s*', first.content)
            if task_match:
                task = task_match[1].lower() == 'x'
                first.content = first.content[task_match.end():]
        if first.type == 'text':
            milestone = re.match(r'^(四半期[：:]\s*)(.+)$', first.content)
            if milestone and len(children) == 1:
                parts = milestone[2].split('→')
                if len(parts) >= 2 and all(re.match(r'^\s*\d{1,2}(?:/\d{1,2}|[〜~～]\d{1,2}月)', part) for part in parts):
                    first.type = 'html_inline'
                    first.content = '<strong class="item-label">' + e(milestone[1]) + '</strong><span class="milestone-list">' + '<span class="milestone-separator">→</span>'.join('<span class="milestone-step">' + e(part) + '</span>' for part in parts) + '</span>'
                    continue
            match = re.match(r'^([^：:\n]{1,36})(：|:\s+)(.*)$', first.content, re.S)
            if match and (re.search(r'[（(][^）)]*$', match[1]) or re.search(r'\d$', match[1]) or re.search(r'[。！？]', match[1])):
                match = None
            # 1行に複数指標がある文は、先頭だけを値の親に見せない。
            if match and re.search(r'[、。]\s*[^：\n]{1,20}：', match[3]):
                match = None
            if match:
                opening = Token('strong_open', 'strong', 1)
                opening.attrSet('class', 'item-label')
                label = Token('text', '', 0)
                label.content = match[1] + match[2]
                closing = Token('strong_close', 'strong', -1)
                remainder = Token('text', '', 0)
                remainder.content = match[3]
                children[:1] = [opening, label, closing, remainder]
        for child in list(children):
            if child.type != 'text':
                continue
            match = re.search(r'([ \u3000]+)(期日[^\n]+)$', child.content)
            if match:
                suffix = Token('html_inline', '', 0)
                suffix.content = '<span class="due-date" data-aidd-copy="value"><span class="due-label">期日</span><span class="due-value">' + e(match[2][2:]) + '</span></span>'
                position = children.index(child)
                child.content = child.content[:match.start()]
                children.insert(position + 1, suffix)
        if task is not None:
            checkbox = Token('html_inline', '', 0)
            checkbox.content = '<input type="checkbox" disabled aria-label="' + e(token.content) + '：' + ('チェックあり' if task else 'チェックなし') + '"' + (' checked' if task else '') + '>'
            children.insert(0, checkbox)
            token.meta['goal_task'] = True
        token.children = sentence_breaks(children)
    for index, token in enumerate(tokens):
        if token.type == 'list_item_open':
            for inner in tokens[index + 1:]:
                if inner.type == 'list_item_close' and inner.level == token.level:
                    break
                if inner.meta.get('goal_task'):
                    token.attrSet('class', 'task-item')
                    break
    result = MD.renderer.render(tokens, MD.options, {})
    result = re.sub(r'<li>\s*(?:<p>)?\[([ xX])\]\s*',
                    lambda m: '<li class="task-item">' + ('<p>' if '<p>' in m[0] else '')
                    + '<input type="checkbox" disabled aria-label="原文のチェック状態"'
                    + (' checked' if m[1].lower() == 'x' else '') + '>', result)
    return result


@dataclass
class Section:
    index: int
    title: str
    raw: str
    body: str
    group: str
    level: int
    anchor: str = ''

    @property
    def is_group_header(self):
        return self.level == 1 and bool(re.fullmatch(r'(?:(?:北原さん)?提出用|管理用)(?:[（(][^）)]*[）)])?', self.title) or '両セクション共通' in self.title)

    @property
    def category(self):
        title = self.title
        if re.search(r'前回|前週|前月|前年|前期|振り返り|見直し|差分|売上実績|累計売上', title):
            return 'review'
        if re.search(r'行動目標|習慣|到達ライン|やらないこと|達成させること|実行手順|ルーティン|判断基準', title):
            return 'actions'
        if re.search(r'最重要|売上目標|成果目標|[123１年ヶ月週間]+の目標|今週の位置づけ', title):
            return 'goals'
        return 'context'


@dataclass
class Goal:
    kind: str
    path: Path
    original: str
    metadata: dict
    sections: list
    period: str
    digest: str

    @property
    def filename(self):
        return self.path.with_suffix('.html').name

    @property
    def href(self):
        return quote(self.filename)

    @property
    def label(self):
        return KINDS[self.kind]

    @property
    def start(self):
        return self.period[:10]

    @property
    def end(self):
        return self.period[-10:]

    @property
    def canonical_name(self):
        match = DATE_RANGE.search(self.path.stem)
        return bool(match and match.end() == len(self.path.stem))

    @property
    def views(self):
        groups = {s.group for s in self.sections}
        return [v for v in ['management', 'submission'] if v in groups] or ['common']

    def in_view(self, view):
        return [s for s in self.sections if s.group in {'common', view}]


def infer_goal_kind(path):
    match = re.match(r'^UBM - ([1-4])-', Path(path).name)
    return {'1': 'weekly', '2': 'monthly', '3': 'quarterly', '4': 'yearly'}[match[1]] if match and DATE_RANGE.search(Path(path).name) else None


def read_goal(path, kind):
    path = Path(path)
    original = path.read_text()
    body = original
    metadata = {}
    frontmatter = re.match(r'^---\n(.*?)\n---\n', body, re.S)
    if frontmatter:
        body = body[frontmatter.end():]
        for line in frontmatter[1].splitlines():
            match = re.match(r'^([a-z_]+):\s*(.*)$', line)
            if match:
                metadata[match[1]] = match[2].strip()
    period = DATE_RANGE.search(path.name)
    if not period:
        raise ValueError('期間が読み取れません: ' + path.name)
    sections = []
    group = 'common'
    raw_lines = []
    title = '原文の補足'
    level = 0
    fence = None

    def flush():
        if not raw_lines or not ''.join(raw_lines).strip():
            return
        raw = ''.join(raw_lines)
        section_body = re.sub(r'^#{1,2}\s+[^\n]*\n?', '', raw, count=1) if level else raw
        base_anchor = hashlib.sha256((group + '\0' + title).encode()).hexdigest()[:12]
        occurrence = sum(s.title == title and s.group == group for s in sections)
        anchor = base_anchor + (f'-{occurrence + 1}' if occurrence else '')
        sections.append(Section(len(sections), title, raw, section_body, group, level, anchor))

    for line in body.splitlines(keepends=True):
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            if fence is None:
                fence = marker[1][0]
            elif marker[1][0] == fence:
                fence = None
        match = re.match(r'^(#{1,2})\s+(.+?)\s*$', line) if fence is None else None
        if match:
            flush()
            title, level = match[2], len(match[1])
            if level == 1 and re.fullmatch(r'(?:北原さん)?提出用(?:[（(][^）)]*[）)])?', title):
                group = 'submission'
            elif level == 1 and re.fullmatch(r'管理用(?:[（(][^）)]*[）)])?', title):
                group = 'management'
            elif (level == 1 and '両セクション共通' in title) or re.search(r'[（(]両セクション共通[）)]', title):
                group = 'common'
            raw_lines = [line]
        else:
            raw_lines.append(line)
    flush()
    if ''.join(s.raw for s in sections).strip() != body.strip():
        raise ValueError('原文のセクションを完全に保持できませんでした: ' + path.name)
    return Goal(kind, path, original, metadata, sections, period[1] + '〜' + period[2], hashlib.sha256(path.read_bytes()).hexdigest())


def frame(title, content, detail=True, navigation=''):
    controls = '<button class="btn btn-secondary mobile-toc-open" type="button" id="mobile-toc-open" aria-haspopup="dialog" aria-controls="toc-dialog">目次</button><button type="button" class="btn btn-secondary" id="expand-all">すべて開く</button><button type="button" class="btn btn-secondary" id="print">印刷</button>' if detail else ''
    return '<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' \
        '<meta name="color-scheme" content="light"><title>' + e(title) + ' | UBM目標</title><link rel="stylesheet" href="goal.css"></head><body data-aidd-screen="' + ('goal-preview' if detail else 'goal-home') + '">' \
        '<a class="skip-link" href="#main">本文へ移動</a><header class="app-header"><div class="header-inner">' \
        '<a class="brand" href="index.html">UBM 目標</a><span class="header-divider"></span><span class="header-context" data-aidd-copy="value">' + e(title) \
        + '</span><div class="header-actions">' + controls + '</div></div>' + navigation + '</header>' + content + '<script src="goal.js"></script></body></html>'


def latest_records(records):
    return {kind: max((r for r in records if r.kind == kind), key=lambda r: (r.end, r.start, r.canonical_name)) for kind in KINDS if any(r.kind == kind for r in records)}


def related_records(goal, records):
    """開始日を含む期間、重なる日数、正規名の順。重ならなければ最新と明記する。"""
    result = {}
    for kind in KINDS:
        peers = [r for r in records if r.kind == kind]
        if not peers:
            continue
        overlapping = [r for r in peers if r.start <= goal.end and r.end >= goal.start]
        if kind == goal.kind:
            result[kind] = (goal, True)
        elif overlapping:
            chosen = max(overlapping, key=lambda r: (r.start <= goal.start <= r.end,
                (min(date.fromisoformat(r.end), date.fromisoformat(goal.end)) - max(date.fromisoformat(r.start), date.fromisoformat(goal.start))).days,
                r.canonical_name, r.start))
            result[kind] = (chosen, True)
        else:
            result[kind] = (max(peers, key=lambda r: (r.end, r.start, r.canonical_name)), False)
    return result


def load_visual_plan(path, records):
    try:
        return _load_visual_plan(path, records)
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError('図解プランの形式が不正です。入力用索引から再作成してください') from exc


def _load_visual_plan(path, records):
    """AIの表示案も原文の位置・引用・ハッシュに拘束する。目標本文は編集しない。"""
    return validate_visual_plan(json.loads(Path(path).read_text()), records)


def validate_visual_plan(plan, records):
    """保存済みの履歴と今回のAI選定を合成したプランにも同じ検査を適用する。"""
    try:
        return _validate_visual_plan(plan, records)
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError('図解プランの形式が不正です。入力用索引から再作成してください') from exc


def _validate_visual_plan(plan, records):
    if plan.get('schema_version') != 1:
        raise ValueError('図解プランのschema_versionは1が必要です')
    by_name = {r.path.name: r for r in records}
    sources = plan.get('sources', {})
    for name, digest in sources.items():
        if name not in by_name or digest != by_name[name].digest:
            raise ValueError('図解プランの原文が変更されています。再作成してください: ' + name)
    seen = set()
    for topic in plan.get('topics', []):
        name, index = topic['file'], topic['section_index']
        if name not in sources or type(index) is not int or not 0 <= index < len(by_name[name].sections):
            raise ValueError('話題の原文位置が不正です')
        identity = (name, index, topic['heading'])
        if identity in seen:
            raise ValueError('話題の図解プランが重複しています')
        seen.add(identity)
        blocks = narrative_parts(by_name[name].sections[index].body)
        matched = [body for heading, body in blocks if heading == topic['heading']]
        if len(matched) != 1:
            raise ValueError('話題の見出しが一意に見つかりません')
        total, cursor = len(matched[0].splitlines(keepends=True)), 1
        for group in topic.get('groups', []):
            if not visible(group.get('title')) or not 1 <= len(group['title']) <= 60:
                raise ValueError('話題ラベルは1〜60文字が必要です')
            if type(group.get('start_line')) is not int or type(group.get('end_line')) is not int or group['start_line'] != cursor or not cursor <= group['end_line'] <= total:
                raise ValueError('話題の原文に欠落・重複・範囲外があります')
            covered = matched[0].splitlines(keepends=True)[group['start_line'] - 1:group['end_line']]
            label_numbers(group['title'], topic['heading'] + '\n' + ''.join(covered), '話題ラベル')
            cursor = group['end_line'] + 1
        if cursor != total + 1:
            raise ValueError('話題の原文を全て含めてください')
        boundaries = {g['end_line'] for g in topic['groups'][:-1]}
        for token in MD.parse(matched[0]):
            if token.level == 0 and token.map and any(token.map[0] < boundary < token.map[1] for boundary in boundaries):
                raise ValueError('話題の境界がMarkdownの段落・表・リスト・コードの途中にあります')
    for edge in plan.get('relationships', []):
        if edge.get('status') not in {'explicit', 'needs_review'} or not isinstance(edge.get('label'), str) or not 1 <= len(edge['label']) <= 80:
            raise ValueError('目標の対応関係の状態・ラベルが不正です')
        for key in ['from', 'to']:
            ref = edge[key]; name, index = ref['file'], ref['section_index']
            if name not in sources or type(index) is not int or not 0 <= index < len(by_name[name].sections):
                raise ValueError('関係の原文位置が不正です')
            if not isinstance(ref.get('quote'), str) or not ref['quote'].strip() or ref['quote'] not in by_name[name].sections[index].body:
                raise ValueError('関係の引用が原文に存在しません')
        order = list(KINDS)
        if order.index(by_name[edge['from']['file']].kind) >= order.index(by_name[edge['to']['file']].kind):
            raise ValueError('関係は年間→3か月→月間→週間の順が必要です')
        endpoints = [(by_name[edge[key]['file']], edge[key]['section_index']) for key in ['from', 'to']]
        label_numbers(edge['label'], '\n'.join(visible_text(rec, rec.sections[index]) for rec, index in endpoints), '関係のラベル')
    validate_content_visuals(plan, records)
    return plan


def narrative_parts(body):
    """Markdownトークンの行位置を使い、コード内の見出しを誤って分割しない。"""
    lines = body.splitlines(keepends=True)
    positions = [(t.map[0], t.map[1]) for t in MD.parse(body) if t.type == 'heading_open' and t.tag == 'h3']
    result, cursor = [], 0
    for number, (start, end) in enumerate(positions):
        if cursor < start:
            result.append(('', ''.join(lines[cursor:start])))
        until = positions[number + 1][0] if number + 1 < len(positions) else len(lines)
        title = re.sub(r'^###\s+', '', lines[start].strip())
        result.append((title, ''.join(lines[end:until])))
        cursor = until
    if cursor < len(lines):
        result.append(('', ''.join(lines[cursor:])))
    return result


def structured_body(goal, section, view, plan=None):
    """表示ラベルだけを追加し、グループの本文は元の行を全件・同順で描画する。"""
    planned = {t['heading']: t for t in (plan or {}).get('topics', []) if t['file'] == goal.path.name and t['section_index'] == section.index}
    output = []
    for heading, body in narrative_parts(section.body):
        prefix = render_markdown('### ' + heading + '\n') if heading else ''
        automatic = None
        if len(body) >= 600:
            tokens = MD.parse(body)
            top = [t for t in tokens if t.level == 0 and t.map]
            paragraphs = [t for t in top if t.type == 'paragraph_open']
            # 表・箇条書き・コードを含む部分はAIの明示プランなしで分断しない。
            if len(paragraphs) >= 2 and all(t.type in {'paragraph_open', 'hr'} for t in top):
                raw_lines = body.splitlines(keepends=True)
                starts = [0] + [t.map[0] for t in paragraphs[1:]]
                groups = []
                for n, start in enumerate(starts):
                    end = starts[n + 1] if n + 1 < len(starts) else len(raw_lines)
                    text = ''.join(raw_lines[start:end]).strip()
                    lead = re.split(r'[。\n]', text, maxsplit=1)[0]
                    title = lead if len(lead) <= 32 else lead[:32] + '…'
                    groups.append({'title': title, 'start_line': start + 1, 'end_line': end})
                automatic = {'groups': groups}
        if heading not in planned and not automatic:
            output.append(prefix + render_markdown(body, bool(MONEY_WORD.search(section.title))))
            continue
        lines = body.splitlines(keepends=True)
        topic = planned.get(heading, automatic)
        index = '<nav class="topic-index" aria-label="' + e(plain_label(heading or section.title)) + 'の話題">'
        groups = []
        for n, group in enumerate(topic['groups'], 1):
            anchor = 'topic-' + (section.anchor or str(section.index)) + '-' + hashlib.sha256(heading.encode()).hexdigest()[:6] + '-' + str(n)
            index += '<a class="topic-jump" href="#' + view + '-' + anchor + '">' + e(group['title']) + '</a>'
            text = ''.join(lines[group['start_line'] - 1:group['end_line']])
            excerpt = next((t.content for t in MD.parse(text) if t.type == 'inline' and t.content.strip()), '')
            evidence = [ref['quote'] for ref in group.get('evidence', []) if isinstance(ref, dict) and isinstance(ref.get('quote'), str) and ref['quote'] in text]
            if evidence:
                excerpt = max(evidence, key=lambda value: (bool(re.search(r'\d', value)), -len(value)))
            sentence = re.match(r'.*?。(?:[」』）])?', excerpt)
            excerpt = sentence[0] if sentence else excerpt.splitlines()[0] if excerpt else ''
            groups.append('<details class="topic-card" id="' + view + '-' + anchor + '"><summary><h4 class="topic-title">' + e(group['title']) + '</h4><span class="topic-excerpt">' + inline(format_money_text(excerpt, bool(MONEY_WORD.search(section.title)))) + '</span></summary><div class="topic-detail">' + render_markdown(text, bool(MONEY_WORD.search(section.title))) + '</div></details>')
        output.append(prefix + index + '</nav><div class="topic-groups">' + ''.join(groups) + '</div>')
    return ''.join(output)


def section_link(record, section, preferred_view):
    if preferred_view == 'submission' and 'submission' not in record.views and 'common' not in record.views:
        return None
    view = preferred_view if preferred_view in record.views else record.views[0]
    if section not in record.in_view(view):
        return None
    return record.href + '#' + view + '-section-' + (section.anchor or str(section.index))


def goal_path(goal, records, view, plan=None, compact=False):
    """期間の対応と内容の依存を区別して示す。達成率を捏造しない。"""
    related = related_records(goal, records)
    nodes, selected, previews = [], {}, {}
    for kind, label in KINDS.items():
        pair = related.get(kind)
        record = pair[0] if pair and pair[1] else None
        if not record:
            nodes.append((kind, '<p class="target-missing">対応期間の記録なし</p>'))
            previews[kind] = '対応期間の記録なし'
            continue
        target_view = view if view in record.views else 'common' if 'common' in record.views else record.views[0]
        if view == 'submission' and target_view == 'management':
            nodes.append((kind, '<p class="target-missing">提出用の記録なし</p>'))
            previews[kind] = '提出用の記録なし'
            continue
        selected[kind] = record
        candidates = [s for s in record.in_view(target_view) if not s.is_group_header]
        focus = next((s for s in candidates if '最重要数字' in s.title), None)
        focus = focus or next((s for s in candidates if '売上目標' in s.title and not re.search(r'前|累計|差分', s.title)), None)
        quote_text, paragraph = '', ''
        if focus:
            paragraph = next((t.content for t in MD.parse(focus.body) if t.type == 'inline' and t.content.strip() and not t.content.startswith('（※')), '')
            quote_text = '<div class="target-focus"><h3>' + e(plain_label(focus.title)) + '</h3>' + render_markdown(paragraph, bool(MONEY_WORD.search(focus.title))) + '</div>'
        current = record.path == goal.path
        target_href = section_link(record, focus or candidates[0], target_view) if candidates else record.href
        previews[kind] = re.sub(r'^\[[ xX]\]\s*', '', format_money_text(paragraph, bool(focus and MONEY_WORD.search(focus.title)))) or '本文を確認'
        nodes.append((kind, '<div class="target-period"><strong>' + label + ' ' + e(period_caption(record)) + '</strong>' + ('<span class="path-current">閲覧中の期間</span>' if current else '') + '</div>' + quote_text + '<a class="goal-path-link target-source-link" href="' + target_href + '">' + label + '目標の本文を開く</a>'))
    active = next(iter(selected), goal.kind)
    tabs = ''.join('<button type="button" data-goal-select="' + kind + '" data-goal-view="' + view + '" ' + ('aria-pressed="' + str(kind == active).lower() + '"' if compact else 'role="tab" aria-selected="' + str(kind == active).lower() + '" tabindex="' + ('0' if kind == active else '-1') + '" id="' + view + '-target-tab-' + kind + '"') + ' aria-controls="' + view + '-target-' + kind + '">' + label + '</button>' for kind, label in KINDS.items())
    if compact:
        picker = '<select class="goal-peek-select" data-goal-view="' + view + '" aria-label="参照する目標">' + ''.join('<option value="' + kind + '"' + (' selected' if kind == active else '') + '>' + label + '</option>' for kind, label in KINDS.items()) + '</select>'
        return '<div class="goal-peek" data-view="' + view + '"' + (' hidden' if view != goal.views[0] else '') + '><span class="peek-caption">参照目標</span><div class="peek-buttons" role="group" aria-label="参照する目標">' + tabs + '</div>' + picker + ''.join('<p class="goal-peek-text" data-goal-preview="' + kind + '" data-goal-view="' + view + '" title="' + e(previews[kind]) + '"' + (' hidden' if kind != active else '') + '>' + e(previews[kind]) + '</p>' for kind in KINDS) + '<a class="goal-peek-open" href="#' + view + '-goal-alignment">詳細</a></div>'
    panels = ''.join('<section class="goal-target-panel" role="tabpanel" tabindex="0" id="' + view + '-target-' + kind + '" aria-labelledby="' + view + '-target-tab-' + kind + '" data-goal-panel="' + kind + '" data-goal-view="' + view + '"' + (' hidden' if kind != active else '') + '>' + node + '</section>' for kind, node in nodes)
    evidence, review_count = [], 0
    names = {r.path.name for r in selected.values()}
    by_name = {r.path.name: r for r in records}
    for edge in (plan or {}).get('relationships', []):
        endpoints = {edge['from']['file'], edge['to']['file']}
        if not (endpoints <= names or goal.path.name in endpoints):
            continue
        refs = []
        for key in ['from', 'to']:
            ref = edge[key]; record = by_name[ref['file']]; section = record.sections[ref['section_index']]
            link = section_link(record, section, view)
            if not link: break
            refs.append('<div><a class="evidence-link" href="' + link + '">' + record.label + ' ' + e(period_caption(record)) + '</a><blockquote>' + inline(format_money_text(ref['quote'], bool(MONEY_WORD.search(section.title)))) + '</blockquote></div>')
        if len(refs) == 2:
            parent, child = by_name[edge['from']['file']], by_name[edge['to']['file']]
            period_overlap = parent.start <= child.end and parent.end >= child.start
            confirmed = edge['status'] == 'explicit' and period_overlap
            review_count += not confirmed
            status = '本文に記載' if confirmed else '対応を要確認' if period_overlap else '期間をまたぐ・要確認'
            connector = '<div class="flow-connector"><svg viewBox="0 0 24 52" width="24" height="52" aria-hidden="true"><path d="M12 2 V46" fill="none" stroke="currentColor" stroke-width="2"' + ('' if confirmed else ' stroke-dasharray="5 5"') + '/><path d="M5 38 L12 47 L19 38" fill="none" stroke="currentColor" stroke-width="2"/></svg><span>' + ('原文に対応の記載' if confirmed else '対応を確認') + '</span></div>'
            flow = '<figure class="goal-flow' + ('' if confirmed else ' flow-needs-review') + '" aria-label="' + e(parent.label + '目標から' + child.label + '目標への対応：' + status) + '"><div class="flow-node"><span class="flow-role">上位目標</span>' + refs[0] + '</div>' + connector + '<div class="flow-node"><span class="flow-role">下位目標</span>' + refs[1] + '</div></figure>'
            evidence.append('<details class="relationship-evidence"' + (' open' if not evidence else '') + '><summary><span class="relation-status">' + status + '</span>' + e(edge['label']) + '</summary>' + flow + '</details>')
    state = '<p class="relationship-state">内容のつながり：' + (('本文の根拠 ' + str(len(evidence) - review_count) + '件／対応を要確認 ' + str(review_count) + '件') if evidence else '未確認') + '</p>'
    details = '<details class="relationship-list relationship-diagram" id="' + view + '-goal-diagram"><summary>目標のつながりを図で見る<span class="diagram-count">' + str(len(evidence)) + '件</span></summary><p class="flow-legend">実線：本文に対応の記載／破線：対応を要確認</p>' + ''.join(evidence) + '</details>' if evidence else ''
    return '<section class="goal-alignment" id="' + view + '-goal-alignment" tabindex="-1" aria-label="年間目標へのつながり"><h2>年間目標へのつながり</h2><div class="goal-target-tabs" role="tablist" aria-label="表示する参照目標">' + tabs + '</div>' + panels + state + details + '</section>'


def period_caption(goal):
    start, end = date.fromisoformat(goal.start), date.fromisoformat(goal.end)
    if goal.kind == 'weekly':
        return f'{start.month}/{start.day}〜{end.month}/{end.day}'
    if goal.kind == 'yearly' and start.month == 1 and start.day == 1:
        return f'{start.year}年'
    if goal.kind == 'monthly' and start.day == 1 and (start.year, start.month) == (end.year, end.month):
        return f'{start.year}年{start.month}月'
    if goal.kind == 'quarterly' and start.day == 1 and start.year == end.year:
        return f'{start.year}年{start.month}〜{end.month}月'
    return f'{start.year}/{start.month}/{start.day}〜' + (f'{end.year}/' if end.year != start.year else '') + f'{end.month}/{end.day}'


def period_navigation(goal, records):
    peers = sorted([r for r in records if r.kind == goal.kind], key=lambda r: (r.start, r.end, r.path.name))
    before = [r for r in peers if (r.start, r.end) < (goal.start, goal.end)]
    after = [r for r in peers if (r.start, r.end) > (goal.start, goal.end)]
    previous = max(before, key=lambda r: (r.start, r.end, r.canonical_name)) if before else None
    following = min(after, key=lambda r: (r.start, r.end, not r.canonical_name)) if after else None
    words = {'weekly': ('先週', '翌週'), 'monthly': ('先月', '翌月'), 'quarterly': ('前の期', '次の期'), 'yearly': ('前年', '翌年')}[goal.kind]

    def adjacent(other):
        start, other_start = date.fromisoformat(goal.start), date.fromisoformat(other.start)
        earlier, later = sorted([goal, other], key=lambda r: r.start)
        if date.fromisoformat(earlier.end) + timedelta(days=1) != date.fromisoformat(later.start):
            return False
        if goal.kind == 'weekly':
            return abs((start - other_start).days) == 7 and all((date.fromisoformat(r.end) - date.fromisoformat(r.start)).days == 6 for r in [goal, other])
        months = abs((start.year - other_start.year) * 12 + start.month - other_start.month)
        expected_months = {'monthly': 1, 'quarterly': 3, 'yearly': 12}[goal.kind]
        for record in [goal, other]:
            beginning = date.fromisoformat(record.start)
            year_offset, month_offset = divmod(beginning.month - 1 + expected_months, 12)
            if beginning.day != 1 or date(beginning.year + year_offset, month_offset + 1, 1) - timedelta(days=1) != date.fromisoformat(record.end):
                return False
        return months == expected_months

    controls, missing = [], []
    for position, other in enumerate([previous, following]):
        label = words[position]
        direction = 'previous' if position == 0 else 'next'
        if other:
            if not adjacent(other):
                label = '前回の目標' if position == 0 else '次の記録'
            controls.append(f'<a class="record-link btn btn-secondary period-step" data-direction="{direction}" href="{other.href}" title="{e(other.period)}" aria-label="{e(label + "：" + other.period)}"><span>{label}</span><span class="step-period">{e(period_caption(other))}</span></a>')
        else:
            controls.append(f'<button type="button" class="btn period-step unavailable" data-direction="{direction}" disabled aria-label="{label}の記録なし" title="出力済みの記録に{label}はありません"><span>{label}</span><span class="step-period">記録なし</span></button>')
            missing.append(label + 'の記録なし')
    options = []
    option_year = None
    for record in reversed(peers):
        year = record.start[:4]
        if year != option_year:
            if option_year is not None:
                options.append('</optgroup>')
            options.append(f'<optgroup label="{year}年">')
            option_year = year
        period_match = DATE_RANGE.search(record.path.stem)
        suffix = record.path.stem[period_match.end():].strip() if period_match else ''
        caption = period_caption(record) + (' ' + suffix if suffix else '')
        options.append(f'<option value="{record.href}" title="{e(record.period)}" {"selected" if record.path == goal.path else ""}>{e(caption)}</option>')
    if option_year is not None:
        options.append('</optgroup>')
    picker = '<div class="period-picker"><select id="period-jump" aria-label="表示する' + goal.label + '目標の期間" title="' + e(goal.period) + '">' + ''.join(options) + '</select><button type="button" class="btn period-open" id="period-open" aria-label="選択した期間の目標を開く">開く</button></div>'
    return '<nav class="period-toolbar" aria-label="前後の期間へ移動"><div class="period-controls">' + controls[0] + picker + controls[1] + '</div></nav>'


def render_section(section, view, display_number, goal=None, plan=None, records=None):
    sid = view + '-section-' + (section.anchor or str(section.index))
    title = plain_label(section.title)
    if section.is_group_header:
        return f'<div class="source-group-title" id="{sid}" tabindex="-1" data-source-section="{section.index}"><span data-aidd-copy="value">{e(title)}</span>{render_markdown(section.body)}</div>'
    number = f'{display_number:02d}'
    sub_number = 0

    def subheading(match):
        nonlocal sub_number
        sub_number += 1
        return '<h4 id="' + sid + '-sub-' + str(sub_number) + '" tabindex="-1">'

    rendered_body = structured_body(goal, section, view, plan) if goal else render_markdown(section.body, bool(MONEY_WORD.search(section.title)))
    if goal and records:
        diagram = content_diagrams_html(goal, records, section, view, plan, format_money_text)
        if diagram:
            rendered_body = diagram + f'<div class="diagram-original" id="{sid}-body" tabindex="-1">{rendered_body}</div>'
    rendered_body = re.sub(r'<(/?)h([3-6])([^>]*)>', lambda match: ('</h' + str(min(int(match[2]) + 1, 6)) + '>') if match[1] else (subheading(match) if match[2] == '3' else '<h' + str(min(int(match[2]) + 1, 6)) + match[3] + '>'), rendered_body)
    if section.category in {'review', 'context'} and section.body.strip():
        return f'<details class="source-section folded-section" id="{sid}" data-source-section="{section.index}"><summary><h3><span class="section-number" data-aidd-copy="value">{number}</span><span>{e(title)}</span></h3></summary><div class="section-body">{rendered_body}</div></details>'
    return f'<section class="source-section" id="{sid}" data-source-section="{section.index}" tabindex="-1"><h3><span class="section-number" data-aidd-copy="value">{number}</span>{e(title)}</h3><div class="section-body">{rendered_body}</div></section>'


def subheading_titles(section):
    tokens = MD.parse(normalize_display_markdown(section.body))
    return [tokens[i + 1].content for i, token in enumerate(tokens[:-1]) if token.type == 'heading_open' and token.tag == 'h3']


def metrics(goal):
    candidates = [s for s in goal.sections if s.group == 'common' and '最重要数字' in s.title]
    text = '\n'.join(s.body for s in candidates)
    fields = [('月間売上到達点', r'月間売上到達点[：:]\s*([\d,]+(?:\.\d+)?(?:[万億]円|円)?)(?=[\s、。]|$)', '円'), ('継続コンサル人数', r'継続コンサル人数[：:]\s*([\d,]+)\s*社', '社')]
    cards = []
    for label, pattern, unit in fields:
        match = re.search(pattern, text)
        if match:
            raw = match[1]
            if re.fullmatch(r'[\d,]+', raw):
                number = f'{int(raw.replace(",", "")):,}'
            else:
                number = format_money_text(raw, True)
                unit = ''
            cards.append(f'<div class="key-metric"><dt>{label}</dt><dd><span class="metric-number" data-aidd-copy="value" title="原文: {e(raw)}">{e(number)}</span><span class="metric-unit" data-aidd-copy="value">{unit}</span></dd></div>')
    return '<div class="metric-context">目標値・条件は本文の最重要数字を参照</div><dl class="key-metrics">' + ''.join(cards) + '</dl>' if cards else ''


def render_goal(goal, records, visual_plan=None):
    related = related_records(goal, records)
    period_nav = []
    for kind, name in KINDS.items():
        if kind in related:
            record, overlaps = related[kind]
            caption = period_caption(record)
            period_nav.append(f'<a class="period-link" href="{record.href}" title="{e(record.period)}" {"aria-current=page" if record.path == goal.path else ""}><span>{name}</span><span class="related-period">{e(caption)}</span>' + ('' if overlaps else '<span class="period-fallback">最新</span>') + '</a>')
    default = goal.views[0]
    modes = ''
    if len(goal.views) > 1:
        modes = '<div class="view-switch" role="group" aria-label="表示する資料">' + ''.join(
            f'<button type="button" class="btn view-button" data-view-button="{view}" aria-pressed="{str(view == default).lower()}">{"管理用" if view == "management" else "提出用"}</button>' for view in goal.views) + '</div>'
    has_snapshot = any(x['file'] == goal.path.name for x in (visual_plan or {}).get('snapshots', []))
    toc_views, reading_views, shortcut_views = [], [], []

    def mobile_index(navs):
        return '<details class="mobile-index"><summary>このページの目次</summary>' + navs.replace('class="toc-view"', 'class="toc-view mobile-toc-view"') + '</details>'

    for view in goal.views:
        active_sections = goal.in_view(view)
        ordered = [s for category, _ in CATEGORIES for s in active_sections if s.category == category and not s.is_group_header]
        numbers = {s.index: n for n, s in enumerate(ordered, 1)}
        toc_groups, chapters = [], []
        for key, name in CATEGORIES:
            category_sections = [s for s in active_sections if s.category == key]
            if not category_sections:
                continue
            links = []
            for s in category_sections:
                if s.is_group_header:
                    continue
                section_id = view + '-section-' + (s.anchor or str(s.index))
                links.append(f'<a class="toc-link" href="#{section_id}" title="{e(s.title)}"><span class="toc-number" data-aidd-copy="value">{numbers[s.index]:02d}</span>{e(plain_label(s.title))}</a>')
                for sub_index, sub_title in enumerate(subheading_titles(s), 1):
                    short_title = format_money_text(re.sub(r'^→\s*', '', sub_title))
                    links.append(f'<a class="toc-link toc-sub-link" href="#{section_id}-sub-{sub_index}" title="{e(sub_title)}">{e(short_title)}</a>')
            links = ''.join(links)
            toc_groups.append(f'<div class="toc-group"><h3><a class="toc-category-link" href="#{view}-chapter-{key}">{name}</a></h3>{links}</div>')
            chapters.append(f'<section class="chapter" tabindex="-1" id="{view}-chapter-{key}"><h2 class="chapter-heading">{name}</h2>' + ''.join(render_section(s, view, numbers.get(s.index, 0), goal, visual_plan, records) for s in category_sections) + '</section>')
        hidden = ' hidden' if view != default else ''
        toc_views.append(f'<nav class="toc-view" data-view="{view}" aria-label="ページ内目次"{hidden}>' + ''.join(toc_groups) + '</nav>')
        short_names = {'goals': '目標', 'actions': '行動', 'review': '振り返り', 'context': '基本情報'}
        shortcuts = '<nav class="chapter-shortcuts" aria-label="章へ移動">' + ''.join(f'<a href="#{view}-chapter-{key}" aria-label="{name}" class="chapter-shortcut {"action-shortcut" if key == "actions" else ""}"><span class="tab-label-full">{name}</span><span class="tab-label-short">{short_names[key]}</span></a>' for key, name in CATEGORIES if any(s.category == key for s in active_sections)) + '</nav>'
        shortcut_views.append(f'<div class="shortcut-view" data-view="{view}"{hidden}>' + shortcuts + '</div>')
        reading_views.append(f'<div class="reading-view" data-view="{view}"{hidden}>' + snapshot_html(goal, records, view, visual_plan, format_money_text) + (mobile_index(toc_views[-1]) if has_snapshot else '') + goal_path(goal, records, view, visual_plan) + ''.join(chapters) + '</div>')
    raw_status = goal.metadata.get('status', '記録')
    status = {'draft': '下書き', 'hearing': '確認中'}.get(raw_status, raw_status)
    # 摘要がある頁では重要数字を先に見せ、目次はその直後へ置く。
    mobile_toc = '' if has_snapshot else mobile_index(''.join(toc_views))
    header_navigation = '<div class="header-navigation"><div class="header-goal-controls"><nav class="period-grid" aria-label="目標の種類">' + ''.join(period_nav) + '</nav>' + modes + '</div>' + ''.join(shortcut_views) + '</div><div class="goal-peek-wrapper">' + ''.join(goal_path(goal, records, view, visual_plan, compact=True) for view in goal.views) + '</div>'
    sidebar = '<aside class="sidebar"><div class="sidebar-inner"><a class="all-records" href="index.html">目標一覧へ</a><h2 class="side-label index-label">ページ内目次</h2><div class="desktop-index">' + ''.join(toc_views) + '</div></div></aside>'
    title = goal.label + 'の目標'
    header = f'<header class="page-heading"><div><div class="period-range" data-aidd-copy="value">{e(goal.period)}</div><h1>{title}</h1></div><span class="record-state" data-aidd-copy="value">{status}</span></header>'
    original = f'<details class="original-source" id="original-source"><summary>元のMarkdown全文</summary><pre>{e(goal.original)}</pre></details>'
    modal = '<dialog id="toc-dialog" aria-labelledby="toc-dialog-title"><div class="toc-dialog-header"><h2 id="toc-dialog-title">ページ内目次</h2><button type="button" class="btn" id="close-toc">閉じる</button></div>' + ''.join(toc_views) + '</dialog>'
    old_metrics = '' if has_snapshot else metrics(goal)
    main = '<main id="main" class="reading-main">' + period_navigation(goal, records) + header + old_metrics + mobile_toc + ''.join(reading_views) + original + '<a class="back-to-top" href="#main">ページの先頭へ</a>' + modal + '</main>'
    return frame(title, '<div class="workspace">' + sidebar + main + '</div>', navigation=header_navigation).replace('<meta name="color-scheme"', '<meta name="ubm-source-sha256" content="' + goal.digest + '"><meta name="ubm-renderer-version" content="1.0-preview"><meta name="color-scheme"', 1)


def render_index(records):
    latest = latest_records(records)
    groups = []
    for kind, label in KINDS.items():
        rows = []
        for record in sorted((r for r in records if r.kind == kind), key=lambda r: (r.end, r.start), reverse=True):
            badge = '<span class="latest-label" data-aidd-copy="value">最新の記録</span>' if record == latest[kind] else ''
            rows.append(f'<a class="archive-row btn" data-kind="{kind}" data-start="{record.start}" data-end="{record.end}" data-canonical="{str(record.canonical_name).lower()}" data-search="{e(label + " " + record.period)}" href="{record.href}"><span class="archive-period" data-aidd-copy="value">{e(record.period)}</span>{badge}<span class="current-period-label" hidden>今日を含む</span><span class="open-label" data-aidd-copy="next_action">開く</span></a>')
        groups.append(f'<section class="archive-group" id="archive-{kind}"><h2>{label}の目標<span class="record-count" data-aidd-copy="value">{len(rows)}件</span></h2><div class="archive-list">' + ''.join(rows) + '</div></section>')
    nav = '<nav class="archive-index" aria-label="種類別インデックス">' + ''.join(f'<a href="#archive-{k}">{v}</a>' for k, v in KINDS.items()) + '</nav>'
    today = '<section id="current-records" class="current-records" hidden><h2>今日を含む記録</h2><div id="current-record-links"></div></section>'
    content = '<main id="main" class="index-main"><header class="index-heading"><h1>目標のインデックス</h1></header>' + today + '<div class="index-controls"><label for="record-search">期間・種類で探す</label><input id="record-search" type="search" placeholder="例：2026-12、週間"></div>' + nav + '<p id="search-empty" role="status" hidden>該当する記録がありません。</p>' + ''.join(groups) + '</main>'
    return frame('目標一覧', content, detail=False)
