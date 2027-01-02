import tempfile
import unittest
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from goal_html import read_goal, render_goal, load_visual_plan


class NumericSourceTests(unittest.TestCase):
    """切断・別項目・別状態の値を、原文に「存在する文字列」として通さない。"""
    ACTIONS = '・課題の確認：相手と課題を確認する　期日1/10\n・改善の確認：改善前後を確認する　期日1/20\n'

    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md'
        self.path.write_text('# 管理用\n## 今月の目標\n新規110人と次の約束　を決める。\n## 今月の数字\n定員上限15名　期日1/31\n来場44人（運営4人込み）\n売上到達点：1,000万円\n差額：-50,000円\n作業時間：12時間\n既存の合意：8社　期日12/28\n受講料2,000円　募集枠30名\n売上目標は370,000から400,000へ上げた。\n## 今月の行動目標\n' + self.ACTIONS + '## 今月の売上実績\n売上：300,000円\n着金：確認中\n## 前月の目標\n相談人数：9人\n# 提出用\n## 今月の行動目標\n' + self.ACTIONS)
        self.goal = read_goal(self.path, 'monthly')

    def ref(self, title, quote, view='management'):
        return {'file': self.path.name, 'section_index': next(s.index for s in self.goal.sections if s.title == title and s.group == view), 'quote': quote}

    def load(self, **parts):
        plan = {'schema_version': 1, 'sources': {self.path.name: self.goal.digest}, **parts}
        file = self.root / 'plan.json'; file.write_text(json.dumps(plan))
        return load_visual_plan(file, [self.goal])

    def snapshot(self, label, value, unit, title, quote, state='goal', headline='新規110人と次の約束', **extra):
        return self.load(snapshots=[{'file': self.path.name, 'view': 'management', 'headline': headline, 'headline_ref': self.ref('今月の目標', '新規110人と次の約束　を決める。'),
                                     'metrics': [{'label': label, 'value': value, 'unit': unit, 'state': state, 'ref': self.ref(title, quote), **extra}]}])

    def diagram(self, title='確認の手順', detail='相手と課題を確認する　期日1/10', view='management'):
        ref = self.ref('今月の行動目標', self.ACTIONS.strip(), view)
        return self.load(content_diagrams=[{'file': self.path.name, 'section_index': ref['section_index'], 'title': title, 'kind': 'sequence', 'state': 'plan',
                                            'nodes': [{'label': '課題の確認', 'detail': detail, 'ref': ref}, {'label': '改善の確認', 'detail': '改善前後を確認する　期日1/20', 'ref': ref}]}])

    def test_numbers_cannot_lose_digits_signs_or_units(self):
        N = '今月の数字'
        for label, value, unit, quote in [('売上到達点', '1,000', '', '売上到達点：1,000万円'), ('売上到達点', '1,000', '万', '売上到達点：1,000万円'), ('差額', '50,000', '円', '差額：-50,000円'),
                                          ('作業時間', '12', '時', '作業時間：12時間'), ('既存の合意', '28', '', '既存の合意：8社　期日12/28'), ('受講料', '30', '名', '受講料2,000円　募集枠30名'), ('今月の数字', '4', '人', '来場44人（運営4人込み）')]:
            with self.subTest(label=label, value=value, unit=unit), self.assertRaises(ValueError):
                self.snapshot(label, value, unit, N, quote)
        for label, value, unit, quote in [('売上到達点', '1,000', '万円', '売上到達点：1,000万円'), ('差額', '-50,000', '円', '差額：-50,000円'), ('作業時間', '12', '時間', '作業時間：12時間'),
                                          ('既存の合意', '期日12/28', '', '既存の合意：8社　期日12/28'), ('受講料', '2,000', '円', '受講料2,000円　募集枠30名'), ('募集枠', '30', '名', '受講料2,000円　募集枠30名'), ('今月の数字', '44', '人', '来場44人（運営4人込み）')]:
            with self.subTest(label=label, value=value, unit=unit):
                self.snapshot(label, value, unit, N, quote)

    def test_headline_must_be_visible_and_keep_whole_numbers(self):
        for headline in ['　', '10人と次の約束']:
            with self.subTest(headline=headline), self.assertRaises(ValueError):
                self.snapshot('定員上限', '15', '名', '今月の数字', '定員上限15名　期日1/31', headline=headline)

    def test_deadline_belongs_to_the_same_item(self):
        for deadline in ['1/3', '定員上限']:
            with self.subTest(deadline=deadline), self.assertRaises(ValueError):
                self.snapshot('定員上限', '15', '名', '今月の数字', '定員上限15名　期日1/31', deadline=deadline)
        args = ('改善の確認', '改善前後を確認する', '', '今月の行動目標', self.ACTIONS.strip())
        with self.assertRaises(ValueError):
            self.snapshot(*args, deadline='1/10')
        page = render_goal(self.goal, [self.goal], self.snapshot(*args))
        self.assertIn('<span>期日</span><strong>1/20</strong>', page)
        self.assertNotIn('<span>期日</span><strong>1/10</strong>', page)

    def test_actual_past_unknown_and_superseded_values_are_not_goals(self):
        both = '売上：300,000円\n着金：確認中'
        changed = ('売上目標', '370,000', '', '今月の数字', '売上目標は370,000から400,000へ上げた。')
        for args in [('売上', '300,000', '円', '今月の売上実績', both), ('着金', '確認中', '', '今月の売上実績', both), ('相談人数', '9', '人', '前月の目標', '相談人数：9人'), changed]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.snapshot(*args)
            self.snapshot(*args, state='historical')
        self.snapshot('売上目標', '400,000', *changed[2:])
        self.snapshot('着金', '確認中', '', '今月の売上実績', both, state='unconfirmed')
        for label, unit in [('売上', ''), ('着金', '円')]:
            with self.subTest(label=label, unit=unit), self.assertRaises(ValueError):
                self.snapshot(label, '確認中', unit, '今月の売上実績', both, state='unconfirmed')

    def test_diagram_and_topic_labels_use_the_same_item_and_view(self):
        self.diagram(title='1/10からの確認')
        for change in [{'title': '　'}, {'title': '成果10倍の手順'}, {'detail': '改善前後を確認する　期日1/20'}, {'detail': '相手と課題を確認する　期日1/1'}, {'title': '売上300,000円への手順', 'view': 'submission'}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.diagram(**change)
        self.diagram(title='売上300,000円への手順')
        index = self.ref('今月の行動目標', '課題の確認')['section_index']
        topic = lambda title: self.load(topics=[{'file': self.path.name, 'section_index': index, 'heading': '', 'groups': [{'title': title, 'start_line': 1, 'end_line': 2}]}])
        topic('1/10からの確認')
        with self.assertRaises(ValueError):
            topic('参加費5,000円')

    def test_numeric_context_and_plan_cautions(self):
        with self.assertRaises(ValueError):
            self.snapshot('売上到達点', '1,000', '万円', '今月の数字', '売上到達点：1,000万円', state='unconfirmed')
        with self.assertRaises(ValueError):
            self.snapshot('今月の数字', '15', '名', '今月の数字', '定員上限15名　期日1/31\n来場44人（運営4人込み）')
        action = '面談確認｜やらない：未確認の実績を0で埋めない'
        self.path.write_text(self.path.read_text().replace(self.ACTIONS, self.ACTIONS + action + '\n来場44人（運営4人込み）、登壇5人\n'))
        self.goal = read_goal(self.path, 'monthly')
        ref = self.ref('今月の行動目標', action)
        nodes = [dict(label='面談確認', detail=action, ref=ref),
                 dict(label='改善の確認', ref=self.ref('今月の行動目標', '改善の確認'))]
        diagram = dict(file=self.path.name, section_index=ref['section_index'], title='行動の整理',
                       kind='parts', state='plan', nodes=nodes)
        self.load(content_diagrams=[diagram])
        nodes[0] = dict(label='来場', value='4', unit='人', ref=self.ref('今月の行動目標', '来場44人（運営4人'))
        with self.assertRaises(ValueError):
            self.load(content_diagrams=[diagram])
