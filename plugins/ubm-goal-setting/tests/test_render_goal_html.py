import tempfile
import unittest
import subprocess
import shutil
import json
from pathlib import Path
from html.parser import HTMLParser
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from goal_html import render_markdown, read_goal, render_goal, render_index, related_records, metrics, format_money_text, load_visual_plan, narrative_parts


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class GoalHTMLTests(unittest.TestCase):




    def test_explicit_common_heading_at_level_two_is_visible_in_both_views(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'UBM - 4-年報 - 2027-01-01〜2027-12-31.md'
            path.write_text('# 提出用\n## 提出だけ\n共有する。\n# 管理用\n## 管理だけ\n管理の秘密。\n## 日々の実行と確認（両セクション共通）\n共通の本文。\n## 共通の続き\n確認する。\n')
            goal = read_goal(path, 'yearly')
            for view in ['management', 'submission']:
                self.assertTrue(any('共通の本文。' in s.body for s in goal.in_view(view)))
                self.assertTrue(any('確認する。' in s.body for s in goal.in_view(view)))
            self.assertFalse(any('管理の秘密。' in s.body for s in goal.in_view('submission')))

    def test_deadline_cannot_come_from_another_item_on_the_same_line(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'UBM - 2-月報 - 2027-02-01〜2027-02-28.md'
            path.write_text('## 今月の目標\n次の支援を合意する。\n## 行動目標\n相談：10件　期日2/10・提案：3件　期日2/20\n')
            goal = read_goal(path, 'monthly')
            plan = {'schema_version': 1, 'sources': {path.name: goal.digest}, 'snapshots': [{
                'file': path.name, 'view': 'common', 'headline': '次の支援を合意する。',
                'headline_ref': {'file': path.name, 'section_index': 0, 'quote': goal.sections[0].body},
                'metrics': [{'label': '提案', 'value': '3', 'unit': '件', 'state': 'goal',
                             'ref': {'file': path.name, 'section_index': 1, 'quote': goal.sections[1].body}}]}]}
            target = root / 'plan.json'
            target.write_text(json.dumps(plan))
            output = render_goal(goal, [goal], load_visual_plan(target, [goal]))
            self.assertIn('<strong>2/20</strong>', output)
            plan['snapshots'][0]['metrics'][0]['deadline'] = '2/10'
            target.write_text(json.dumps(plan))
            with self.assertRaises(ValueError):
                load_visual_plan(target, [goal])

    def test_blank_visual_values_and_unconfirmed_relabel_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'UBM - 2-月報（１ヶ月） - 2027-02-01〜2027-02-28.md'
            path.write_text('## 今月の目標\n次の支援を合意する。\n## 今月の売上実績\n確認中\n')
            goal = read_goal(path, 'monthly')
            plan = {'schema_version': 1, 'sources': {path.name: goal.digest}, 'snapshots': [{
                'file': path.name, 'view': 'common', 'headline': '次の支援を合意する。',
                'headline_ref': {'file': path.name, 'section_index': 0, 'quote': goal.sections[0].body},
                'metrics': [{'label': '売上実績', 'value': '確認中', 'unit': '', 'state': 'unconfirmed',
                             'ref': {'file': path.name, 'section_index': 1, 'quote': goal.sections[1].body}}]}]}
            target = root / 'plan.json'
            target.write_text(json.dumps(plan))
            load_visual_plan(target, [goal])
            for field, value in [('headline', '\n'), ('value', '\n'), ('state', 'goal')]:
                broken = json.loads(json.dumps(plan))
                if field == 'headline':
                    broken['snapshots'][0][field] = value
                else:
                    broken['snapshots'][0]['metrics'][0][field] = value
                target.write_text(json.dumps(broken))
                with self.assertRaises(ValueError):
                    load_visual_plan(target, [goal])
    def test_diagram_rejects_parenthetical_subcount_and_invented_title(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md';path.write_text('## 結果\n来場44人（運営4人込み）、登壇5人、面談約束4人。\n');goal=read_goal(path,'monthly');quote='来場44人（運営4人込み）、登壇5人、面談約束4人。';ref={'file':path.name,'section_index':0,'quote':quote}
            diagram={'file':path.name,'section_index':0,'title':'結果の内訳','kind':'parts','state':'reference','nodes':[{'label':'来場','detail':'','value':'44','unit':'人','ref':ref},{'label':'登壇','detail':'','value':'5','unit':'人','ref':ref}]};plan={'schema_version':1,'sources':{path.name:goal.digest},'content_diagrams':[diagram]};p=root/'plan.json';p.write_text(json.dumps(plan));load_visual_plan(p,[goal])
            for wrong in ['count','title']:
                bad=json.loads(json.dumps(plan))
                if wrong=='count':bad['content_diagrams'][0]['nodes'][0]['value']='4'
                else:bad['content_diagrams'][0]['title']='確定実績100億円達成'
                p.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):load_visual_plan(p,[goal])
    def test_snapshot_rejects_mixing_values_units_or_labels_from_other_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md';path.write_text('## 1ヶ月の目標\n次の約束を決める。\n## 開催条件\n参加費1,000円　期日1/31・定員上限15名\n');goal=read_goal(path,'monthly')
            ref={'file':path.name,'section_index':1,'quote':'参加費1,000円　期日1/31・定員上限15名'}
            plan={'schema_version':1,'sources':{path.name:goal.digest},'snapshots':[{'file':path.name,'view':'common','headline':'次の約束を決める。','headline_ref':{'file':path.name,'section_index':0,'quote':'次の約束を決める。'},'metrics':[{'label':'参加費','value':'1,000','unit':'円','state':'goal','ref':ref}]}]};p=root/'plan.json';p.write_text(json.dumps(plan));output=render_goal(goal,[goal],load_visual_plan(p,[goal]));self.assertIn('class="snapshot-deadline"',output);self.assertIn('<strong>1/31</strong>',output)
            for label,value,unit in [('参加費','15','円'),('参加費','15','名'),('参加費','1','円'),('確定実績100億円達成','1,000','円')]:
                broken=json.loads(json.dumps(plan));broken['snapshots'][0]['metrics'][0].update(label=label,value=value,unit=unit);p.write_text(json.dumps(broken))
                with self.assertRaises(ValueError):load_visual_plan(p,[goal])
    def test_source_bound_snapshot_and_content_diagram_preserve_original(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md'
            path.write_text('## 1ヶ月の目標\n今月は相談相手と次の約束を決める。\n## 今月の最重要数字\n相談日程10人を1/31までに決める。\n## 習慣\n朝に確認する。作業する。記録する。\n')
            before=path.read_bytes();goal=read_goal(path,'monthly');ref=lambda i,q:{'file':path.name,'section_index':i,'quote':q}
            plan={'schema_version':1,'sources':{path.name:goal.digest},'snapshots':[{'file':path.name,'view':'common','headline':'今月は相談相手と次の約束を決める。','headline_ref':ref(0,'今月は相談相手と次の約束を決める。'),'metrics':[{'label':'相談日程','value':'10','unit':'人','state':'goal','ref':ref(1,'相談日程10人を1/31までに決める。')}]}],'content_diagrams':[{'file':path.name,'section_index':2,'title':'朝の実行手順','kind':'sequence','state':'plan','nodes':[{'label':'朝に確認する','detail':'朝に確認する。','ref':ref(2,'朝に確認する。作業する。記録する。')},{'label':'作業する','detail':'作業する。','ref':ref(2,'朝に確認する。作業する。記録する。')}]}]}
            p=root/'plan.json';p.write_text(json.dumps(plan));checked=load_visual_plan(p,[goal]);output=render_goal(goal,[goal],checked)
            self.assertIn('class="goal-snapshot"',output);self.assertIn('class="snapshot-value">10</strong>',output)
            self.assertIn('class="content-diagram"',output);self.assertIn('content-arrow',output);self.assertIn('朝に確認する。作業する。記録する。',output)
            tags = Tags()
            tags.feed(output)
            links = [attrs for tag, attrs in tags.tags if attrs.get('class') == 'content-source']
            self.assertEqual([link['aria-label'] for link in links], ['原文「朝に確認する」', '原文「作業する」'])
            target = links[0]['href'].split('#')[1]
            self.assertEqual(target, links[1]['href'].split('#')[1])
            self.assertIn(f'</details><div class="diagram-original" id="{target}" tabindex="-1">', output)
            self.assertIn('aria-label="相談日程の根拠"',output)
            self.assertLess(output.index('class="snapshot-state"'), output.index('class="snapshot-value"'))
            self.assertEqual(before,path.read_bytes())
            for item in ['number','detail','reverse']:
                broken=json.loads(json.dumps(plan))
                if item=='number':broken['snapshots'][0]['metrics'][0]['value']='99'
                elif item=='detail':broken['content_diagrams'][0]['nodes'][0]['detail']='利益を保証する'
                else:broken['content_diagrams'][0]['nodes'].reverse()
                p.write_text(json.dumps(broken))
                with self.assertRaises(ValueError):load_visual_plan(p,[goal])
    def test_unconfirmed_snapshot_stays_unconfirmed(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md';path.write_text('## 1ヶ月の目標\n次の約束を決める。\n## 今月の売上目標\n確認中\n')
            goal=read_goal(path,'monthly');p=root/'plan.json';p.write_text(json.dumps({'schema_version':1,'sources':{path.name:goal.digest},'snapshots':[{'file':path.name,'view':'common','headline':'次の約束を決める。','headline_ref':{'file':path.name,'section_index':0,'quote':'次の約束を決める。'},'metrics':[{'label':'売上目標','value':'確認中','unit':'','state':'unconfirmed','ref':{'file':path.name,'section_index':1,'quote':'確認中'}}]}]}))
            output=render_goal(goal,[goal],load_visual_plan(p,[goal]));self.assertIn('class="snapshot-value">確認中</strong>',output);self.assertNotIn('class="snapshot-value">0',output)
    def test_content_snapshot_cannot_copy_management_only_values_to_submission(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md';path.write_text('# 管理用\n## 今月の目標\n秘密の目標99社\n# 提出用\n## 今月の目標\n共有の目標\n');goal=read_goal(path,'monthly');p=root/'plan.json'
            private=next(s for s in goal.sections if '秘密' in s.body)
            ref={'file':path.name,'section_index':private.index,'quote':'秘密の目標99社'}
            p.write_text(json.dumps({'schema_version':1,'sources':{path.name:goal.digest},'snapshots':[{'file':path.name,'view':'submission','headline':'秘密の目標99社','headline_ref':ref,'metrics':[{'label':'目標','value':'99','unit':'社','state':'goal','ref':ref}]}]}))
            with self.assertRaisesRegex(ValueError,'混在'):load_visual_plan(p,[goal])
    def test_relationships_are_drawn_with_source_nodes_and_distinct_review_arrows(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);annual=root/'UBM - 4-年報（１年） - 2027-01-01〜2027-12-31.md';monthly=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md'
            annual.write_text('## 今年の売上目標\n1000000\n');monthly.write_text('## 今月の売上目標\n100000\n')
            year=read_goal(annual,'yearly');month=read_goal(monthly,'monthly');edge={'from':{'file':annual.name,'section_index':0,'quote':'1000000'},'to':{'file':monthly.name,'section_index':0,'quote':'100000'},'status':'explicit','label':'年から月への目標'}
            plan={'schema_version':1,'sources':{annual.name:year.digest,monthly.name:month.digest},'relationships':[edge]};path=root/'plan.json'
            for status in ['explicit','needs_review']:
                edge['status']=status;path.write_text(json.dumps(plan));checked=load_visual_plan(path,[year,month]);output=render_goal(month,[year,month],checked)
                self.assertIn('目標のつながりを図で見る',output);self.assertIn('<figure class="goal-flow',output)
                self.assertIn('上位目標',output);self.assertIn('下位目標',output);self.assertIn('<svg viewBox="0 0 24 52"',output)
                self.assertIn('1,000,000',output);self.assertIn('100,000',output)
                self.assertEqual('stroke-dasharray="5 5"' in output,status=='needs_review')
    def test_plan_rejects_splitting_a_markdown_block(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md'
            for block in ['```\ncode\n```\n','|a|b|\n|---|---|\n|1|2|\n','- 第一\n  続き\n- 第二\n']:
                path.write_text('## 1ヶ月の目標\n### 前提\n'+block);goal=read_goal(path,'monthly');plan=root/'plan.json'
                plan.write_text(json.dumps({'schema_version':1,'sources':{path.name:goal.digest},'topics':[{'file':path.name,'section_index':0,'heading':'前提','groups':[{'title':'前半','start_line':1,'end_line':1},{'title':'後半','start_line':2,'end_line':3}]}]}))
                with self.assertRaisesRegex(ValueError,'途中'):load_visual_plan(plan,[goal])
    def test_submission_does_not_quote_management_only_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);annual=root/'UBM - 4-年報（１年） - 2027-01-01〜2027-12-31.md';monthly=root/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md'
            annual.write_text('# 管理用\n## 今年の売上目標\n非公開の金額12345678\n');monthly.write_text('# 提出用\n## 今月の最重要数字\n共有する数字\n')
            year=read_goal(annual,'yearly');month=read_goal(monthly,'monthly');output=render_goal(month,[year,month])
            self.assertNotIn('非公開の金額',output);self.assertIn('提出用の記録なし',output)
    def test_visual_plan_preserves_all_lines_and_rejects_stale_or_fabricated_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp); path=base/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md'
            path.write_text('## 1ヶ月の目標\n### 【今月の前提】\n会費は1000円。\n\n報告を毎週行う。\n')
            goal=read_goal(path,'monthly'); plan_path=base/'plan.json'
            plan={'schema_version':1,'sources':{path.name:goal.digest},'topics':[{'file':path.name,'section_index':0,'heading':'【今月の前提】','groups':[{'title':'会費','start_line':1,'end_line':2},{'title':'報告','start_line':3,'end_line':3}]}],'relationships':[]}
            plan_path.write_text(json.dumps(plan));checked=load_visual_plan(plan_path,[goal]);output=render_goal(goal,[goal],checked)
            self.assertIn('topic-card',output);self.assertIn('会費は1,000円。',output);self.assertIn('報告を毎週行う。',output)
            self.assertIn('<h5 class="topic-title">会費</h5>',output)
            for change in ['stale','gap','quote']:
                broken=json.loads(json.dumps(plan))
                if change=='stale':broken['sources'][path.name]='bad'
                elif change=='gap':broken['topics'][0]['groups'][1]['start_line']=2
                else:broken['relationships']=[{'from':{'file':path.name,'section_index':0,'quote':'存在しない文'},'to':{'file':path.name,'section_index':0,'quote':'報告を毎週行う。'},'status':'explicit','label':'関係'}]
                plan_path.write_text(json.dumps(broken))
                with self.assertRaises(ValueError):load_visual_plan(plan_path,[goal])
    def test_visual_topics_do_not_parse_code_headings_or_expose_management_in_submission(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'UBM - 2-月報（１ヶ月） - 2027-01-01〜2027-01-31.md'
            path.write_text('# 管理用\n## 今月の最重要数字\n秘密の数字\n# 提出用\n## 今月の最重要数字\n共有の数字\n')
            goal=read_goal(path,'monthly');output=render_goal(goal,[goal])
            class Views(HTMLParser):
                def __init__(self):super().__init__();self.depth=0;self.active=None;self.text={}
                def handle_starttag(self,tag,attrs):
                    attrs=dict(attrs)
                    if tag=='div':
                        self.depth+=1
                        if attrs.get('class')=='reading-view':self.active=(attrs['data-view'],self.depth);self.text[self.active[0]]=[]
                def handle_endtag(self,tag):
                    if tag=='div':
                        if self.active and self.depth==self.active[1]:self.active=None
                        self.depth-=1
                def handle_data(self,text):
                    if self.active:self.text[self.active[0]].append(text)
            parsed=Views();parsed.feed(output);submission=''.join(parsed.text['submission'])
            self.assertNotIn('秘密の数字',submission)
            self.assertIn('共有の数字',submission)
            self.assertEqual(narrative_parts('```\n### コード\n```\n'),[('','```\n### コード\n```\n')])
    def test_missing_annual_record_is_not_presented_as_confirmed_dependency(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'UBM - 1-週報 - 2026-09-14〜2026-09-20.md';path.write_text('## 今週の売上目標\n50000\n')
            goal=read_goal(path,'weekly');output=render_goal(goal,[goal])
            self.assertIn('対応期間の記録なし',output);self.assertIn('内容のつながり：未確認',output)
    def cli(self, *args):
        script = Path(__file__).resolve().parents[1] / 'scripts/render-goal-html.py'
        return subprocess.run([sys.executable, '-B', str(script), *map(str, args)], text=True, capture_output=True)
    def fixture(self, root, month='01'):
        path = root / f'UBM - 2-月報（１ヶ月） - 2027-{month}-01〜2027-{month}-28.md'
        path.write_text('## 【今月の売上目標】\n確認中\n\n## 【今月の行動目標】\n・相談：次の候補日を送る　期日1/4\n')
        return path
    def plan(self, base, draft, **changes):
        """下書きの最後の節から、共通表示1つ分の最小の選定を作る。"""
        goal = read_goal(draft, 'monthly'); section = goal.sections[-1]; quote = section.body.strip()
        ref = {'file': draft.name, 'section_index': section.index, 'quote': quote}
        plan = {'schema_version': 1, 'sources': {draft.name: goal.digest},
                'snapshots': [{'file': draft.name, 'view': 'common', 'headline': quote, 'headline_ref': ref,
                               'metrics': [{'label': '行動目標', 'value': quote, 'unit': '', 'state': 'plan', 'ref': ref}]}],
                'diagram_decisions': [{'file': draft.name, 'view': 'common', 'decision': 'omit', 'reason': '行動が1件だけで、図にする順序や構成がない'}]}
        plan.update(changes); path = base / 'plan.json'; path.write_text(json.dumps(plan)); return path
    def test_generation_requires_ai_selection_for_every_target_view(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp); draft = self.fixture(base); out = base / 'html'; args = ('--file', draft, '--output-dir', out)
            self.assertEqual(self.cli(*args).returncode, 2)
            for changes in [{'snapshots': []}, {'diagram_decisions': []}, {'sources': {}, 'snapshots': [], 'diagram_decisions': []}]:
                result = self.cli(*args, '--visual-map', self.plan(base, draft, **changes))
                self.assertEqual(result.returncode, 2, changes); self.assertFalse(out.exists())
            result = self.cli(*args, '--visual-map', self.plan(base, draft))
            self.assertEqual(result.returncode, 0, result.stderr)
            target = json.loads(result.stdout)['visual_selection']['targets'][0]
            self.assertEqual((target['metrics'], target['diagrams']), (1, 0)); self.assertIn('1件だけ', target['diagram_omitted_reason'])
            self.assertEqual(self.cli(*args, '--check').returncode, 2)
            self.assertEqual(self.cli(*args, '--history-only').returncode, 2)
            draft.write_text(draft.read_text().replace('1/4', '1/9'))
            self.assertEqual(self.cli(*args, '--visual-map', base / 'plan.json').returncode, 2)
            self.assertEqual(self.cli(*args, '--visual-map', self.plan(base, draft)).returncode, 0)
            page = (out / draft.with_suffix('.html').name).read_text()
            self.assertIn('期日1/9', page); self.assertNotIn('期日1/4', page)
    def test_missing_submission_view_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp); draft = self.fixture(base)
            draft.write_text('# 管理用\n## 【今月の行動目標】\n相談する\n# 提出用\n## 【今月の行動目標】\n相談する\n')
            goal = read_goal(draft, 'monthly'); ref = {'file': draft.name, 'section_index': 1, 'quote': '相談する'}
            plan = self.plan(base, draft, snapshots=[{'file': draft.name, 'view': 'management', 'headline': '相談する', 'headline_ref': ref, 'metrics': [{'label': '行動目標', 'value': '相談する', 'unit': '', 'state': 'plan', 'ref': ref}]}],
                             diagram_decisions=[{'file': draft.name, 'view': v, 'decision': 'omit', 'reason': '行動が1件'} for v in goal.views])
            result = self.cli('--file', draft, '--visual-map', plan, '--output-dir', base / 'html')
            self.assertEqual(result.returncode, 2); self.assertIn('submission', result.stderr); self.assertNotIn('management:', result.stderr)
    def test_deadline_and_state_stay_with_the_selected_item(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp); draft = self.fixture(base); draft.write_text('## 【今月の行動目標】\n・相談：3件　期日1/4\n・提案：5件　期日1/20\n・売上：確認中\n')
            goal = read_goal(draft, 'monthly'); ref = {'file': draft.name, 'section_index': 0, 'quote': goal.sections[0].body.strip()}
            def load(**metric):
                item = {'file': draft.name, 'view': 'common', 'headline': '相談：3件', 'headline_ref': ref, 'metrics': [{'label': '提案', 'value': '5', 'unit': '件', 'state': 'goal', 'ref': ref, **metric}]}
                return render_goal(goal, [goal], load_visual_plan(self.plan(base, draft, snapshots=[item]), [goal]))
            self.assertIn('<span>期日</span><strong>1/20</strong>', load())
            for bad in [{'deadline': '1/4'}, {'deadline': '5'}, {'label': '売上', 'value': '確認中', 'unit': ''}]:
                with self.assertRaises(ValueError): load(**bad)
            self.assertIn('確認中', load(label='売上', value='確認中', unit='', state='unconfirmed'))
    def test_snapshot_money_in_headline_and_notice_has_commas(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp); draft = self.fixture(base); draft.write_text('## 【今月の行動目標】\n売上765000を目指す。面談1200人。\n')
            goal = read_goal(draft, 'monthly'); plan = json.loads(self.plan(base, draft).read_text()); item = plan['snapshots'][0]
            item['notice'] = {'text': item['headline'], 'ref': item['headline_ref']}
            output = render_goal(goal, [goal], load_visual_plan(self.plan(base, draft, snapshots=[item]), [goal]))
            for name in ['snapshot-headline">', '記載の注意</strong><p>']:
                self.assertIn(name + '売上765,000を目指す。面談1200人。', output)
    def test_workflow_commands_include_ai_selection_step(self):
        manifest = json.loads((Path(__file__).resolve().parents[1] / 'skills/run-ubm-goal-setting/workflow-manifest.json').read_text())
        commands = next(p for p in manifest['phases'] if p['id'] == 'phase5-validate')['commands']
        render = [i for i, c in enumerate(commands) if 'render-goal-html.py' in c]
        prepare = next(i for i, c in enumerate(commands) if 'extract-goal-visuals.py' in c)
        self.assertEqual(len(render), 2); self.assertLess(prepare, render[0])
        self.assertTrue(all('--visual-map <stage-visual-plan>' in commands[i] for i in render))
    def test_first_goal_can_generate_before_history_directory_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);drafts=base/'drafts';drafts.mkdir()
            draft=self.fixture(drafts);history=base/'not-created';out=base/'html'
            result=self.cli('--goal-dir',history,'--file',draft,'--visual-map',self.plan(base,draft),'--output-dir',out)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertTrue(json.loads(result.stdout)['notices'])
            self.assertFalse(history.exists())
    def test_check_rejects_missing_wrong_and_duplicate_source_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);source=base/'goals';source.mkdir();draft=self.fixture(source);out=base/'html'
            self.assertEqual(self.cli('--goal-dir',source,'--history-only','--output-dir',out).returncode,0)
            page=out/draft.with_suffix('.html').name;original=page.read_text()
            import re
            meta=re.search(r'<meta name="ubm-source-sha256"[^>]+>',original)[0]
            for changed in [original.replace(meta,''),original.replace(meta,meta+meta),original.replace(meta,meta.replace('content="','content="WRONG'))]:
                page.write_text(changed)
                result=self.cli('--goal-dir',source,'--history-only','--output-dir',out,'--check')
                self.assertEqual(result.returncode,2,result.stderr)
                self.assertIn('原文ハッシュmeta',result.stderr)
    def test_check_rejects_stale_assets_and_chapter_target(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);source=base/'goals';source.mkdir();draft=self.fixture(source);out=base/'html'
            self.assertEqual(self.cli('--goal-dir',source,'--history-only','--output-dir',out).returncode,0)
            css=out/'goal.css';original=css.read_text();css.write_text(original+'/* changed */')
            self.assertEqual(self.cli('--goal-dir',source,'--history-only','--output-dir',out,'--check').returncode,2)
            css.write_text(original)
            page=out/draft.with_suffix('.html').name
            page.write_text(page.read_text().replace('href="#common-chapter-actions"','href="#missing-chapter"'))
            self.assertEqual(self.cli('--goal-dir',source,'--history-only','--output-dir',out,'--check').returncode,2)
    def test_cli_refuses_direct_source_output(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'goals'; source.mkdir()
            self.fixture(source)
            result = self.cli('--goal-dir', source, '--history-only', '--output-dir', source / 'HTML')
            self.assertEqual(result.returncode, 2)
            self.assertFalse((source / 'HTML').exists())
    def test_cli_checks_published_html_without_rewriting_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'goals'; source.mkdir()
            original = self.fixture(source)
            original_bytes = original.read_bytes()
            legacy = self.fixture(source, '02')
            legacy.rename(legacy.with_name(legacy.name.replace('〜', '~')))
            output = Path(temp) / 'staged-html'
            result = self.cli('--goal-dir', source, '--history-only', '--output-dir', output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['goal_pages'], 2)
            published = source / 'HTML'
            shutil.copytree(output, published)
            result = self.cli('--goal-dir', source, '--history-only', '--output-dir', published, '--check')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(original.read_bytes(), original_bytes)
    def test_cli_uses_explicit_draft_over_matching_old_goal(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'goals'; source.mkdir()
            original = self.fixture(source)
            drafts = Path(temp) / 'drafts'; drafts.mkdir()
            draft = drafts / original.name
            draft.write_text('## 【今月の行動目標】\n・新しい目標：一緒に確認する　期日1/4\n')
            output = Path(temp) / 'html'
            result = self.cli('--goal-dir', source, '--file', draft, '--visual-map', self.plan(Path(temp), draft), '--output-dir', output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['goal_pages'], 1)
            self.assertIn('新しい目標', (output / draft.with_suffix('.html').name).read_text())
            self.assertNotIn('新しい目標', original.read_text())
    def test_japanese_bullets_are_separate_items(self):
        markup = render_markdown('・面談：話を聞く　期日1/4\n・提案：範囲を伝える　期日1/5\n')
        tags = Tags(); tags.feed(markup)
        self.assertEqual(sum(t == 'li' for t, _ in tags.tags), 2)
        self.assertEqual(markup.count('class="due-date"'), 2)
        self.assertEqual(markup.count('class="item-label"'), 2)
    def test_bullet_inside_code_or_sentence_is_not_a_new_item(self):
        markup = render_markdown('健康・信頼・家族\n\n```text\n・この行はコード\n```\n')
        self.assertNotIn('<li>', markup)
        self.assertIn('・この行はコード', markup)
        self.assertIn('・インデントされたコード', render_markdown('    ・インデントされたコード\n'))
    def test_source_html_cannot_execute(self):
        markup = render_markdown('・確認：<script>alert(1)</script>　期日<img src=x onerror=alert(1)>\n')
        self.assertNotIn('<script>', markup)
        self.assertNotIn('<img ', markup)
        self.assertIn('&lt;script&gt;', markup)
    def test_checkbox_source_state_is_preserved(self):
        markup = render_markdown('- [x] 実施：記録する\n- [ ] 未実施：候補日を送る\n')
        tags = Tags(); tags.feed(markup)
        boxes = [a for t, a in tags.tags if t == 'input']
        self.assertEqual(len(boxes), 2)
        self.assertIn('checked', boxes[0]); self.assertNotIn('checked', boxes[1])
        self.assertTrue(all('disabled' in b for b in boxes))
    def test_view_partition_and_original_are_preserved(self):
        text = '---\nstatus: draft\n---\n## 【今年の最重要数字】\n・継続コンサル人数：20社\n\n# 北原さん提出用（下書き）\n## 【今年の行動目標（提出）】\n・提出側：相談する\n\n# 管理用（下書き）\n## 【今年の行動目標】\n### → 相談の合意\n・管理側：候補日を送る\n'
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'UBM - 4-年報（１年） - 2027-01-01〜2027-12-31.md'
            path.write_text(text)
            goal = read_goal(path, 'yearly')
            self.assertEqual(goal.views, ['management', 'submission'])
            self.assertFalse(any('提出側' in s.body for s in goal.in_view('management')))
            self.assertTrue(any('管理側' in s.body for s in goal.in_view('management')))
            output = render_goal(goal, [goal])
            self.assertIn('data-view-button="submission"', output)
            self.assertIn('aria-label="ページ内目次"', output)
            self.assertIn('-sub-1', output)
            self.assertEqual(path.read_text(), text)
            self.assertEqual(goal.original, text)
            self.assertNotIn('提出側', render_index([goal]))


class RegressionTests(unittest.TestCase):
    def test_sentences_break_without_touching_protected_text(self):
        self.assertIn('最初の文。<br />\n次の文。',render_markdown('最初の文。次の文。'))
        self.assertIn('「引用の一文。引用の二文。」<br />\n本文です。',render_markdown('「引用の一文。引用の二文。」本文です。'))
        for text in ['`第一。第二。`','### 見出し。一文。','[第一。第二。](https://example.com)','| 項目 | 内容 |\n|---|---|\n| 一。二。 | 三。四。 |']:
            self.assertNotIn('<br',render_markdown(text))
        self.assertEqual(render_markdown('最初の文。\n次の文。').count('<br'),1)
    def test_tabs_are_in_header_and_heading_levels_are_distinct(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'UBM - 1-週報 - 2026-12-07〜2026-12-13.md'
            p.write_text('## 今週の行動目標\n### 大項目\n#### 内訳\n本文です。続きです。\n')
            g=read_goal(p,'weekly');page=render_goal(g,[g]);header=page.split('<header class="app-header">',1)[1].split('</header>',1)[0]
            self.assertIn('class="period-grid"',header);self.assertIn('class="chapter-shortcuts"',header)
            self.assertIn('id="mobile-toc-open"',header)
            self.assertEqual(page.count('id="mobile-toc-open"'),1)
            self.assertIn('<h5>内訳</h5>',page);self.assertIn('<h4 id=',page)
    def test_money_commas_apply_without_changing_dates_or_counts(self):
        self.assertEqual(format_money_text('月額500000、給与300000円、2027年に20社、1000人'), '月額500,000、給与300,000円、2027年に20社、1000人')
        self.assertEqual(format_money_text('1000万円、105000.50円'), '1,000万円、105,000.50円')
        self.assertIn('30,000,000円', render_markdown('### 有料支援：継続する（30000000円）'))
        self.assertIn('500,000×20社×3回＝30,000,000',render_markdown('・売上貢献：500000×20社×3回＝30000000'))
        self.assertEqual(format_money_text('2026-12-30 月額500000 / 2027年1月'), '2026-12-30 月額500,000 / 2027年1月')
        self.assertIn('500000円', render_markdown('`500000円`'))
    def test_top_level_legacy_sections_still_have_cards(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'UBM - 1-週報 - 2026-12-07〜2026-12-13.md'
            p.write_text('# 【今週の行動目標】\n・相談：話を聞く\n')
            g=read_goal(p,'weekly'); self.assertFalse(g.sections[0].is_group_header)
            self.assertIn('class="source-section"',render_goal(g,[g]))

    def test_times_urls_headings_and_tables_do_not_become_labels(self):
        for text in ['MTG（13:30〜14:30）', '23:00までの就寝', 'https://example.com', '### 成果：行動の親見出し']:
            self.assertNotIn('item-label', render_markdown(text))
        self.assertNotIn('item-label', render_markdown('| 項目 | 内容 |\n|---|---|\n| ラベル：値 | 確認 |'))
        self.assertIn('item-label', render_markdown('・候補者の整理：話を聞く'))
    def test_multi_indicator_sentence_is_not_misrepresented(self):
        markup=render_markdown('・月間売上到達点：10000000、継続コンサル人数：20社。維持する。')
        self.assertNotIn('item-label', markup)
    def test_unindented_paragraph_after_japanese_list_is_separate(self):
        markup=render_markdown('・避けること：未実施を達成と報告しない\n判断基準：信頼を守る\n')
        self.assertLess(markup.index('</li>'),markup.index('判断基準'))
    def test_milestones_use_only_explicit_source_stages(self):
        text='四半期：3/31稼働10社→6/30稼働15社→9/30に合意→10〜12月は維持'
        markup=render_markdown('・'+text)
        self.assertEqual(markup.count('class="milestone-step"'),4)
        from html import unescape
        import re
        rendered=unescape(re.sub('<[^>]+>','',markup)).strip()
        self.assertEqual(rendered,text)
    def test_related_period_and_common_blocks_and_money_units(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            def goal(kind,filename,text='## 行動目標\n・行動：確認する\n'):
                p=root/filename;p.write_text(text);return read_goal(p,kind)
            weekly=goal('weekly','UBM - 1-週報 - 2026-12-07〜2026-12-13.md')
            old=goal('quarterly','UBM - 3-月報 - 2026-10-01〜2026-12-31.md')
            new=goal('quarterly','UBM - 3-月報 - 2027-01-01〜2027-03-31.md')
            self.assertEqual(related_records(weekly,[weekly,old,new])['quarterly'],(old,True))
            self.assertEqual(related_records(weekly,[weekly,new])['quarterly'],(new,False))
            both=goal('yearly','UBM - 4-年報 - 2027-01-01〜2027-12-31.md','# 提出用\n## 提出側\n提出\n# 管理用\n## 管理側\n管理\n# 日々の実行（両セクション共通）\n## 判断基準\n共通本文\n')
            for view in ['submission','management']:
                self.assertTrue(any('共通本文' in s.body for s in both.in_view(view)))
            money=goal('yearly','UBM - 4-年報 - 2028-01-01〜2028-12-31.md','## 今年の最重要数字\n・月間売上到達点：1000万円\n')
            markup=metrics(money)
            self.assertIn('1,000万円',markup)
            self.assertNotIn('>1,000<',markup)



if __name__ == '__main__':
    unittest.main()
