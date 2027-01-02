#!/usr/bin/env python3
"""原文に拘束した摘要と本文図解。原文を書き換えず派生表示だけを返す。"""
import html
import re
import unicodedata

MONEY_LABEL = re.compile(r'月額|月商|年商|日商|売上|利益|費用|予算|単価|年収|月収|金額|料金|価格|給与|給料|報酬|人件費|交通費|開発費|運用費|参加費|会場費|経費')


def esc(value):
    return html.escape(str(value), quote=True)


def money_value(value, unit, label, money):
    # 単位を付けたまま整形し、売上件数の「1000件」などを金額と誤認しない。
    formatted = money(value + unit, bool(MONEY_LABEL.search(label)))
    return formatted[:-len(unit)] if unit and formatted.endswith(unit) else formatted


NUMBER = r'\d[\d,]*(?:\.\d+)?'
UNIT = r'(?:[兆億万千]*円|[兆億万千]|時間|[かヶカヵケ]月|年|月|日|時(?!点)|分(?!割|析)|秒|人|社(?!会|内|員)|名|件|回(?!収|答|復)|本(?!人)|個(?!別|人)|%|％|倍|割(?!引)|歳|週)'
SIGN = r'(?<![-−▲△])'
PAST_SECTION = re.compile(r'^【?(?:前回|前週|先週|前月|先月|前期|前年|昨年)の(?!.*挽回)|実績(?=】?$|[（(])')
UNKNOWN = re.compile(r'確認中|未確認|未定|未確定|未配分|未集計')
DEADLINE = re.compile(r'期日\s*(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2})(?!\d)')
DATE_LIKE = re.compile(r'\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}|\d{1,2}\s*(?:[年月日時週]|[かヶカヵケ]月)|[末旬頭曜]|[年月週期]内|未定|確認中')


def visible(value):
    return isinstance(value, str) and any(unicodedata.category(c)[0] not in 'ZC' for c in value)


def tail_guard(text):
    """数や単位の途中で終わる抜粋（1/31→1/3、1,000万円→1,000、12時間→12時）を除く条件。"""
    if re.search(r'\d$', text):
        return r'(?![\d,.]|[/:〜~～-]\d| ?' + UNIT + ')'
    if re.search(r'\d\s*[兆億万千]$', text):
        return r'(?![兆億万千円])'
    if re.search(r'\d\s*時$', text):
        return r'(?!間)'
    return r'(?!月)' if re.search(r'\d\s*[かヶカヵケ]$', text) else ''


def exact(value, source):
    head = r'(?<![\d,.])(?<!\d[/:])' + SIGN if re.match(r'\d', value) else ''
    return bool(re.search(head + re.escape(value) + tail_guard(value), source))


def item_blocks(source, label):
    """項目名のある行と、その配下の行だけを返す。隣の箇条書きの期日・説明を混ぜない。"""
    def rank(line):
        heading = re.match(r'(#{1,6})\s', line)
        if heading:
            return len(heading[1])
        marker = re.match(r'([ \u3000]*)(?:・|[-*+]\s|\d+[.)]\s)', line)
        return 20 + len(marker[1]) if marker else 99 if not line.strip() or line[0] in ' \t\u3000' else 10

    lines = source.splitlines(keepends=True)
    blocks = []
    for start, line in enumerate(lines):
        if label in line:
            end = next((i for i in range(start + 1, len(lines)) if rank(lines[i]) <= rank(line)), len(lines))
            blocks.append(''.join(lines[start:end]))
    return blocks


def metric_blocks(metric):
    """項目名が引用にあればその項目、節見出しだけにあれば値のある行を期限の範囲とする。"""
    quote = metric['ref']['quote']
    label, value = metric['label'], metric['value']
    protected = quote.replace(label, label.replace('・', '\x00'))
    fields = [x.replace('\x00', '・') for x in re.split(r'[・、。;；\n]', protected)]
    direct = []
    for index, field in enumerate(fields):
        if label in field and value in field:
            if index + 1 < len(fields) and DEADLINE.fullmatch(fields[index + 1].strip()):
                field += '\n' + fields[index + 1]
            direct.append(field)
    if direct:
        return direct
    blocks = item_blocks(quote, label) or item_blocks(quote, value)
    contained = [field for block in blocks for field in re.split(r'[・、。;；\n]', block) if value in field]
    return contained or [quote]


def metric_dates(metric):
    return sorted({m[1] for block in metric_blocks(metric) for m in DEADLINE.finditer(block)})


def visible_text(record, section):
    """この節と同じ表示用途で読める本文だけ。管理用だけの数値は提出用のラベルに使えない。"""
    months = ' '.join(f'{int(day[:4])}年 {int(day[5:7])}月' for day in (record.start, record.end))
    return record.period + '\n' + months + '\n' + '\n'.join(s.title + '\n' + s.body for s in record.sections if s.group in {'common', section.group})


def label_numbers(label, context, name):
    # 4/11・9:00・10〜12月は、割らずに一つの表記として照合する。
    for match in re.finditer(NUMBER + r'(?:[/:〜~～-]' + NUMBER + ')*(?:' + UNIT + ')?', label):
        if not exact(match[0], context):
            raise ValueError(name + 'に原文にない数値・単位を追加できません')


def quantity_reference(item, section):
    """引用自体を短くして、桁・符号・単位・数量条件や内数を隠すことも拒否する。"""
    quote = item['ref']['quote']
    matches = list(re.finditer(re.escape(quote), section.body))
    if len(matches) > 1 and item['label'] not in quote:
        raise ValueError('数量の引用が複数箇所にあります。項目名を含む原文へ絞ってください')
    for match in matches:
        before, after = section.body[:match.start()], section.body[match.end():]
        if quote[:1].isdigit() and re.search(r'[\d,.]$|[-−▲△]\s*$|\d[/:〜~～-]\s*$', before):
            continue
        if not re.match(tail_guard(quote), after):
            continue
        if re.search(r'\d\s*(?:' + UNIT + r')?$', quote) and re.match(r'\s*(?:以上|以下|未満|超|以内|[〜~～-]\s*\d)', after):
            continue
        if item['label'] not in quote and re.search(r'[（(][^（）()\n]*$', before):
            continue
        return
    raise ValueError('数量の引用には符号・単位・限定条件を含め、括弧内の内数を主値へ移さないでください')


def explicit_state(state, field, section, quote, title=''):
    prefix = re.split(r'[・、。\n;；]|(?<=\d[円名人社件回])[\t 　]+(?!期日|期限)(?=\S+?[:：\d])', section.body.partition(quote)[0])[-1]
    context = '\n'.join((title, section.title, prefix + field))
    if state in {'goal', 'plan'} and re.search(r'確認中|未確認|未確定|旧指標|撤回済み|撤回前|(?:前月|前週|前期|前年)(?!比)|実績', context):
        raise ValueError('原文の未確認・過去の指標・実績を目標や実行案へ変更できません')
    if state == 'goal' and re.search(r'実行案|実施案|実行計画', context):
        raise ValueError('原文の実行案はplanのまま表示してください')


def require_ai_selection(plan, records, targets):
    """今回の目標の全表示用途に、AIの摘要と図解判断（描く／省く理由）があることを確かめる。"""
    by_name = {r.path.name: r for r in records}
    coverage, missing = [], []
    for name in targets:
        record = by_name[name]
        for view in record.views:
            snapshot = next((x for x in plan.get('snapshots', []) if x['file'] == name and x['view'] == view), None)
            visible = {s.index for s in record.in_view(view)}
            diagrams = sum(x['file'] == name and x['section_index'] in visible for x in plan.get('content_diagrams', []))
            omitted = next((x for x in plan.get('diagram_decisions', []) if x['file'] == name and x['view'] == view), None)
            if not snapshot:
                missing.append(name + ' / ' + view + ': 主目標と重要数字（snapshots）')
            if not diagrams and not omitted:
                missing.append(name + ' / ' + view + ': 図解（content_diagrams）または省く理由（diagram_decisions）')
            coverage.append({'file': name, 'view': view, 'metrics': len(snapshot['metrics']) if snapshot else 0, 'diagrams': diagrams, 'diagram_omitted_reason': omitted['reason'] if omitted else None})
    if missing:
        raise ValueError('AIの選定が不足しています。原文を読んで図解プランへ追加してください: ' + '; '.join(missing))
    return coverage

def validate_content_visuals(plan, records):
    by_name = {r.path.name: r for r in records}

    def reference(ref, owner, view=None, same_file=True):
        name, index = ref['file'], ref['section_index']
        if name not in plan.get('sources', {}) or name not in by_name or type(index) is not int:
            raise ValueError('本文図解の原文位置が不正です')
        if same_file and name != owner.path.name:
            raise ValueError('別期間の数字をこの期間の摘要へ移せません')
        source = by_name[name]
        if not 0 <= index < len(source.sections):
            raise ValueError('本文図解の節が存在しません')
        section = source.sections[index]
        if not isinstance(ref.get('quote'), str) or not ref['quote'].strip() or ref['quote'] not in section.body:
            raise ValueError('本文図解の引用が原文に存在しません')
        if view and section.group not in {'common', view}:
            raise ValueError('管理用と提出用の図解・摘要を混在させられません')
        return ref['quote']

    def literal(value, source, maximum, name, optional=False, whole=True):
        if not isinstance(value, str) or len(value) > maximum or (not value and not optional) or (value and (not visible(value) or not (exact(value, source) if whole else value in source))):
            raise ValueError(name + 'は引用に存在する文字列を使ってください')

    def quantity(value, unit, source, label=None, section_title='', splitter=r'[・、。\n;；]'):
        scopes = [source]
        if label:
            principal = source
            for _ in range(5):
                cleaned = re.sub(r'（[^（）]*）|\([^()]*\)', ' ', principal)
                if cleaned == principal:
                    break
                principal = cleaned
            principal = re.split(r'[（(]', principal, maxsplit=1)[0]
            fields = re.split(splitter, principal)
            scopes = []
            # 「受講料2,000円　募集枠30名」は空白でも別項目。期日と補足は同じ項目に残す。
            spaced = r'(?<=[円名人社件回個%％])[ \u3000]+(?=[^\s\d（(：:]+[：:]?\s*\d)(?!期日)'
            fields = [part for field in fields for part in (re.split(spaced, field) if label in field else [field])]
            for pos, field in enumerate(fields):
                if label not in field:
                    continue
                if field.rstrip().endswith('は') and pos + 1 < len(fields) and re.match(r'\s*(?:この|その)?\d', fields[pos + 1]):
                    field += fields[pos + 1]
                scopes.append(field)
            if '・' in label and not re.search(r'[：:、。\n;；\d]', label):
                for match in re.finditer(re.escape(label) + r'[：:]', principal):
                    field = re.split(splitter, principal[match.end():], maxsplit=1)[0]
                    scopes.append(field.partition('期日')[0])
            if not scopes and label not in section_title:
                raise ValueError('重要数字の項目名は原文の同じ項目を使ってください')
            if not scopes:
                scopes = [source] if value == source and not unit else [field for field in fields if field.strip()]
                if len(scopes) != 1:
                    raise ValueError('節見出しを使う数量は対象の一項目だけを引用してください')
        if re.search(r'\d', value):
            pattern = (r'(?<![\d,.])(?<!\d[/:〜~～])' + SIGN if value[0].isdigit() else '') + re.escape(value) + (r'(?![\d,.])' if value[-1].isdigit() else '') + (r'\s*' + re.escape(unit) if unit else '') + tail_guard(value + unit) + r'(?!以上|以下|未満|超|以内|[〜~～-]\s*\d)'
            if not any(re.search(pattern, field) for field in scopes):
                raise ValueError('値と単位を別の項目から合成できません')
        elif not any(value + unit in block for block in (item_blocks(source, label) if label else []) or [source]):
            raise ValueError('値と単位を別の項目から合成できません')

    identities = set()
    for item in plan.get('snapshots', []):
        record = by_name[item['file']]; view = item['view']
        if view not in record.views or (item['file'], view) in identities:
            raise ValueError('目標摘要の表示区分が不正または重複しています')
        identities.add((item['file'], view))
        text = reference(item['headline_ref'], record, view)
        literal(item['headline'], text, 300, '主目標')
        if not isinstance(item['metrics'], list) or not 1 <= len(item['metrics']) <= 3:
            raise ValueError('目標摘要の重要項目は1〜3件にしてください')
        for metric in item['metrics']:
            text = reference(metric['ref'], record, view)
            if not isinstance(metric['label'], str) or not 1 <= len(metric['label']) <= 24 or metric['state'] not in {'goal', 'plan', 'unconfirmed', 'historical'}:
                raise ValueError('目標摘要のラベル・状態が不正です')
            literal(metric['value'], text, 80, '重要な数字', whole=False)
            literal(metric.get('unit', ''), text, 16, '単位', True)
            title = record.sections[metric['ref']['section_index']].title
            if metric['label'] not in text + title:
                raise ValueError('重要数字の項目名が原文に存在しません')
            if not visible(metric['label']):
                raise ValueError('目標摘要のラベル・状態が不正です')
            quantity(metric['value'], metric.get('unit', ''), text, metric['label'], title)
            section = record.sections[metric['ref']['section_index']]
            if re.search(r'\d', metric['value']):
                quantity_reference(metric, section)
            explicit_state(metric['state'], '\n'.join(metric_blocks(metric)), section, text)
            if metric['state'] == 'unconfirmed' and re.search(r'\d', metric['value']) and not any(UNKNOWN.search(block) for block in metric_blocks(metric)):
                raise ValueError('確認中の数値は同じ項目の確認状況を引用してください')
            if metric['state'] in {'goal', 'plan'}:
                if PAST_SECTION.search(title) or re.search(r'実績$', metric['label']):
                    raise ValueError('実績・前の期間の値を現在の目標として表示できません')
                if UNKNOWN.search(metric['value']):
                    raise ValueError('確認中の値はunconfirmedで表示してください')
                if re.search(r'\d', metric['value']) and re.search(re.escape(metric['value'] + metric.get('unit', '')) + r'[^\s、。\d]{0,3}から\s*' + NUMBER + r'[^\s、。\d]{0,3}へ', text):
                    raise ValueError('変更前の値を現在の目標として表示できません')
            if metric.get('deadline'):
                literal(metric['deadline'], text, 80, '期限')
                if not DATE_LIKE.search(metric['deadline']) or not any(exact(metric['deadline'], block) for block in metric_blocks(metric)):
                    raise ValueError('期限は同じ項目に書かれた日付を使ってください')
            elif len(metric_dates(metric)) > 1:
                raise ValueError('期限を一つに決められません。引用を対象の項目だけに絞るかdeadlineを指定してください')
        if item.get('notice'):
            text = reference(item['notice']['ref'], record, view, same_file=False)
            literal(item['notice']['text'], text, 300, '注意書き')
    identities = set()
    for item in plan.get('content_diagrams', []):
        record = by_name[item['file']]; index = item['section_index']
        if type(index) is not int or not 0 <= index < len(record.sections) or (item['file'], index) in identities:
            raise ValueError('本文図解の対象節が不正または重複しています')
        if record.sections[index].is_group_header or not record.sections[index].body.strip():
            raise ValueError('本文図解には本文のある表示節を指定してください')
        identities.add((item['file'], index))
        if item['kind'] not in {'sequence', 'timeline', 'parts'} or item['state'] not in {'goal', 'plan', 'reference', 'historical'}:
            raise ValueError('本文図解の種類・状態が不正です')
        if not isinstance(item['title'], str) or not 1 <= len(item['title']) <= 60 or not 2 <= len(item['nodes']) <= 9:
            raise ValueError('本文図解は短い題名と2〜9ノードが必要です')
        if not visible(item['title']):
            raise ValueError('本文図解は短い題名と2〜9ノードが必要です')
        label_numbers(item['title'], visible_text(record, record.sections[index]), '図題')
        views = [v for v in record.views if record.sections[index] in record.in_view(v)]
        positions = []
        for node in item['nodes']:
            for view in views:
                text = reference(node['ref'], record, view)
            literal(node['label'], text, 100, 'ノード名')
            literal(node.get('detail', ''), text, 160, 'ノードの説明', True)
            literal(node.get('value', ''), text, 80, 'ノードの値', True, whole=False)
            literal(node.get('unit', ''), text, 16, 'ノードの単位', True)
            if node.get('detail') and not any(exact(node['detail'], block) for block in item_blocks(text, node['label']) or [text]):
                raise ValueError('ノードの説明は同じ項目の原文を使ってください')
            if node.get('value'):
                quantity(node['value'], node.get('unit', ''), text, node['label'])
                if re.search(r'\d', node['value']):
                    quantity_reference(node, record.sections[node['ref']['section_index']])
            elif node.get('unit'):
                raise ValueError('図解の単位には値も必要です')
            if node.get('value'):
                action = re.split(r'[｜|]\s*やらない[：:]', node.get('detail', ''), maxsplit=1)[0]
                explicit_state(item['state'], node['label'] + '\n' + action, record.sections[node['ref']['section_index']], text, item['title'])
            elif re.search(r'\d', node['label']):
                explicit_state(item['state'], node['label'], record.sections[node['ref']['section_index']], text, item['title'])
            elif item['state'] in {'goal', 'plan'} and (PAST_SECTION.search(record.sections[index].title) or re.search(r'旧指標|撤回済み|撤回前', item['title'])):
                raise ValueError('旧指標の図解を現在の目標や実行案として表示できません')
            source_index = node['ref']['section_index']
            source_body = record.sections[source_index].body
            positions.append((source_index, source_body.find(text) + text.find(node['label'])))
        if item['kind'] in {'sequence', 'timeline'} and positions != sorted(positions):
            raise ValueError('手順・日程の図解は原文の順序を守ってください')
    identities = set()
    for item in plan.get('diagram_decisions', []):
        record = by_name[item['file']]; view = item['view']
        if item['file'] not in plan.get('sources', {}) or view not in record.views or (item['file'], view) in identities:
            raise ValueError('図解を省く判断の表示区分が不正または重複しています')
        identities.add((item['file'], view))
        if item['decision'] != 'omit' or not isinstance(item['reason'], str) or not 1 <= len(item['reason'].strip()) <= 200:
            raise ValueError('図解を省く判断には200字以内の理由が必要です')
        visible_sections = {s.index for s in record.in_view(view)}
        if any(x['file'] == item['file'] and x['section_index'] in visible_sections for x in plan.get('content_diagrams', [])):
            raise ValueError('図解がある表示用途に、省く判断を重ねられません')

def source_link(ref, records, view, plan):
    record = next(r for r in records if r.path.name == ref['file'])
    section = record.sections[ref['section_index']]
    target_view = view if view in record.views else record.views[0]
    anchor = target_view + '-section-' + (section.anchor or str(section.index))
    if any(d['file'] == ref['file'] and d['section_index'] == section.index for d in (plan or {}).get('content_diagrams', [])):
        anchor += '-body'
    return record.href + '#' + anchor

def snapshot_html(record, records, view, plan, money):
    item = next((x for x in (plan or {}).get('snapshots', []) if x['file'] == record.path.name and x['view'] == view), None)
    if not item:
        return ''
    cards = []
    states = {'goal': '目標', 'plan': '実行案', 'unconfirmed': '確認中', 'historical': '原文の記載・要照合'}
    for metric in item['metrics']:
        value = money_value(metric['value'], metric.get('unit', ''), metric['label'], money)
        prefix = ''
        if re.fullmatch(r'期日\d{1,2}/\d{1,2}', value):
            value = value[2:]
            prefix = '<span class="snapshot-date-prefix">期日</span>'
        deadline = metric.get('deadline') or next(iter(metric_dates(metric)), '')
        date_html = '<p class="snapshot-deadline"><span>期日</span><strong>' + esc(deadline) + '</strong></p>' if deadline and not prefix and deadline not in metric['value'] else ''
        state = states[metric['state']]
        if metric['state'] == 'historical' and record.sections[metric['ref']['section_index']].category == 'goals':
            state = '目標の記載・要照合'
        label = esc(metric['label'])
        cards.append(
            '<div class="snapshot-metric"><dt>' + label + '<span class="snapshot-state">' + state + '</span></dt><dd>'
            '<div class="snapshot-quantity">' + prefix + '<strong class="snapshot-value">' + esc(value) + '</strong>'
            '<span class="snapshot-unit">' + esc(metric.get('unit', '')) + '</span></div>' + date_html +
            '<a class="snapshot-source" aria-label="' + label + 'の根拠" href="' + source_link(metric['ref'], records, view, plan) + '">根拠</a></dd></div>')
    notice = ''
    if item.get('notice'):
        note = item['notice']
        notice = '<div class="snapshot-notice"><strong>記載の注意</strong><p>' + esc(money(note['text'])) + '</p><a class="snapshot-source" href="' + source_link(note['ref'], records, view, plan) + '">注意の原文</a></div>'
    has_goals = any(s.category == 'goals' for s in record.in_view(view))
    detail = '#' + view + '-chapter-goals' if has_goals else source_link(item['headline_ref'], records, view, plan)
    return '<section class="goal-snapshot" aria-label="' + record.label + 'の目標の要点"><div class="snapshot-eyebrow">' + record.label + 'の目標の要点</div><p class="snapshot-headline">' + esc(money(item['headline'])) + '</p><dl class="snapshot-metrics">' + ''.join(cards) + '</dl>' + notice + '<a class="snapshot-detail" href="' + detail + '">目標の詳細へ</a></section>'

def content_diagrams_html(record, records, section, view, plan, money):
    diagrams = [x for x in (plan or {}).get('content_diagrams', []) if x['file'] == record.path.name and x['section_index'] == section.index]
    output = []
    states = {'goal': '目標', 'plan': '実行案', 'reference': '原文の整理', 'historical': '過去の記載'}
    arrow = '<span class="content-arrow" aria-hidden="true"><svg viewBox="0 0 24 40" width="24" height="40"><path d="M12 2 V33 M5 26 L12 34 L19 26" fill="none" stroke="currentColor" stroke-width="2"/></svg></span>'
    for item in diagrams:
        nodes = []
        for number, node in enumerate(item['nodes'], 1):
            value = ''
            if node.get('value'):
                value = '<div class="content-number"><strong>' + esc(money_value(node['value'], node.get('unit', ''), node['label'], money)) + '</strong><span>' + esc(node.get('unit', '')) + '</span></div>'
            detail = '<p>' + esc(money(node.get('detail', ''))) + '</p>' if node.get('detail') else ''
            nodes.append('<li><div class="content-diagram-node"><span class="content-node-order">' + f'{number:02d}' + '</span><div class="content-node-body"><strong class="content-node-label">' + esc(money(node['label'])) + '</strong>' + value + detail + '<a class="content-source" aria-label="原文「' + esc(money(node['label'])) + '」" href="' + source_link(node['ref'], records, view, plan) + '">原文</a></div></div>' + (arrow if number < len(item['nodes']) and item['kind'] != 'parts' else '') + '</li>')
        open_state = ' open' if len(item['nodes']) <= 4 else ''
        output.append('<details class="content-diagram"' + open_state + '><summary><span>図解</span>' + esc(money(item['title'])) + '<span class="content-state">' + states[item['state']] + '</span></summary><figure aria-label="' + esc(money(item['title'])) + '"><ol class="content-nodes content-' + item['kind'] + '">' + ''.join(nodes) + '</ol></figure></details>')
    return ''.join(output)
