"""AI選定の必須経路と、保存した選定を次回も使う契約の回帰検査。"""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from goal_html import read_goal, load_visual_plan

PLUGIN = Path(__file__).resolve().parents[1]


def fixture(root, month='02', paired=False):
    path = root / f'UBM - 2-月報 - 2027-{month}-01〜2027-{month}-28.md'
    body = '## 今月の目標\n相談を次の支援につなげる。\n## 今月の最重要数字\n相談：12件　期日2/28\n'
    body = body.replace('2/28', f'{int(month)}/28')
    path.write_text(('# 管理用\n' + body + '# 提出用\n' + body) if paired else body)
    return path


def plan_for(path):
    record = read_goal(path, 'monthly')
    plan = dict(schema_version=1, sources={path.name: record.digest}, snapshots=[], content_diagrams=[], diagram_decisions=[])
    for view in record.views:
        sections = record.in_view(view)
        head = next(s for s in sections if '次の支援' in s.body)
        metric = next(s for s in sections if '12件' in s.body)
        ref = lambda section: dict(file=path.name, section_index=section.index, quote=section.body)
        plan['snapshots'].append(dict(file=path.name, view=view, headline=head.body.strip(), headline_ref=ref(head),
            metrics=[dict(label='相談', value='12', unit='件', state='goal', ref=ref(metric))]))
        plan['diagram_decisions'].append(dict(file=path.name, view=view, decision='omit', reason='単一の到達点なので要点と原文を示す。'))
    return plan


class VisualPlanStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.goals = self.root / 'goals'; self.goals.mkdir()
    def tearDown(self):
        self.temp.cleanup()
    def cli(self, *args):
        return subprocess.run([sys.executable, '-B', str(PLUGIN / 'scripts/render-goal-html.py'), *map(str, args)], capture_output=True, text=True)
    def save(self, name, plan):
        path = self.root / name; path.write_text(json.dumps(plan, ensure_ascii=False)); return path
    def test_prepare_cannot_overwrite_its_previous_plan(self):
        source = fixture(self.goals); previous = self.save('previous.json', plan_for(source)); before=previous.read_bytes()
        result = subprocess.run([sys.executable, '-B', str(PLUGIN/'scripts/extract-goal-visuals.py'),
            '--goal-dir', str(self.goals), '--file', str(source), '--previous-visual-map', str(previous), '--output', str(previous)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2); self.assertEqual(previous.read_bytes(), before)
    def test_official_and_stage_history_are_both_retained(self):
        jan=fixture(self.goals, '01'); feb=fixture(self.goals, '02'); mar=fixture(self.goals, '03')
        plans=[plan_for(p) for p in (jan,feb)]
        combined=dict(schema_version=1,sources={},snapshots=[],content_diagrams=[],diagram_decisions=[])
        for item in plans:
            combined['sources'].update(item['sources'])
            for key in ['snapshots','content_diagrams','diagram_decisions']:combined[key].extend(item[key])
        official=self.goals/'HTML';official.mkdir();(official/'visual-plan.json').write_text(json.dumps(combined))
        output=self.root/'html';output.mkdir();(output/'visual-plan.json').write_text(json.dumps(plans[0]))
        incoming=self.save('march.json',plan_for(mar));args=('--goal-dir',self.goals,'--file',mar,'--visual-map',incoming,'--output-dir',output)
        result=self.cli(*args);self.assertEqual(result.returncode,0,result.stderr)
        merged=json.loads((output/'visual-plan.json').read_text());self.assertEqual({x['file'] for x in merged['snapshots']},{jan.name,feb.name,mar.name})
        self.assertEqual(self.cli(*args,'--check').returncode,0)
    def test_target_cannot_change_an_unrelated_historical_relationship(self):
        jan=fixture(self.goals,'01');mar=fixture(self.goals,'03');year=self.goals/'UBM - 4-年報 - 2027-01-01〜2027-12-31.md';year.write_text('## 年間の目標\n年間の支援を続ける。\n')
        annual=read_goal(year,'yearly');monthly=read_goal(jan,'monthly')
        edge=dict(status='needs_review',label='年間から月間への対応',**{'from':dict(file=year.name,section_index=0,quote=annual.sections[0].body),'to':dict(file=jan.name,section_index=0,quote=monthly.sections[0].body)})
        prior=plan_for(jan);prior['sources'][year.name]=annual.digest;prior['relationships']=[edge];previous=self.save('prior.json',prior)
        incoming=plan_for(mar);incoming['sources'].update(prior['sources']);incoming['relationships']=[dict(edge,status='explicit')];path=self.save('incoming.json',incoming)
        result=self.cli('--goal-dir',self.goals,'--file',mar,'--visual-map',path,'--previous-visual-map',previous,'--output-dir',self.root/'html')
        self.assertEqual(result.returncode,2);self.assertIn('対象外の履歴関係',result.stderr);self.assertFalse((self.root/'html').exists())
    def test_different_drafts_with_the_same_filename_are_not_last_wins(self):
        first=self.root/'a';second=self.root/'b';first.mkdir();second.mkdir();a=fixture(first);b=fixture(second);b.write_text(b.read_text().replace('12件','13件'))
        plan=self.save('incoming.json',plan_for(a));output=self.root/'html'
        args=('--goal-dir',self.goals,'--file',a,'--file',b,'--visual-map',plan,'--output-dir',output)
        result=self.cli(*args);self.assertEqual(result.returncode,2);self.assertFalse(output.exists())
        result=subprocess.run([sys.executable,'-B',str(PLUGIN/'scripts/extract-goal-visuals.py'),'--goal-dir',str(self.goals),'--file',str(a),'--file',str(b),'--output',str(self.root/'request.json')],capture_output=True,text=True)
        self.assertEqual(result.returncode,2);self.assertFalse((self.root/'request.json').exists())
        result=self.cli('--file',a,'--file',a,'--visual-map',plan,'--output-dir',output);self.assertEqual(result.returncode,0,result.stderr)
    def test_numeric_qualifier_is_preserved(self):
        source=fixture(self.goals);source.write_text('## 今月の目標\n面談の目標：30人以上\n');record=read_goal(source,'monthly');ref=dict(file=source.name,section_index=0,quote=record.sections[0].body)
        plan=dict(schema_version=1,sources={source.name:record.digest},snapshots=[dict(file=source.name,view='common',headline='面談の目標',headline_ref=ref,metrics=[dict(label='面談の目標',value='30',unit='人以上',state='goal',ref=ref)])])
        path=self.save('qualified.json',plan);load_visual_plan(path,[record]);plan['snapshots'][0]['metrics'][0]['unit']='人';path=self.save('truncated.json',plan)
        with self.assertRaises(ValueError):load_visual_plan(path,[record])
        plan['snapshots'][0]['metrics'][0]['ref']['quote']='面談の目標：30人';path=self.save('short-quote.json',plan)
        with self.assertRaises(ValueError):load_visual_plan(path,[record])
    def test_check_detects_a_nonvisual_plan_change_using_generation_record(self):
        source=fixture(self.goals);incoming=self.save('incoming.json',plan_for(source));output=self.root/'html'
        result=self.cli('--file',source,'--visual-map',incoming,'--output-dir',output);self.assertEqual(result.returncode,0,result.stderr)
        saved=output/'visual-plan.json';plan=json.loads(saved.read_text());plan['diagram_decisions'][0]['reason']='単純な値なので図は省く。';saved.write_text(json.dumps(plan,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
        result=self.cli('--file',source,'--visual-map',saved,'--output-dir',output,'--check');self.assertEqual(result.returncode,2);self.assertIn('生成記録',result.stderr)
    def test_publication_must_include_plan_and_generation_record(self):
        source=fixture(self.goals);incoming=self.save('incoming.json',plan_for(source));output=self.root/'html'
        args=('--goal-dir',self.goals,'--file',source,'--visual-map',incoming,'--output-dir',output);result=self.cli(*args);self.assertEqual(result.returncode,0,result.stderr)
        outputs=json.loads(result.stdout)['outputs'];manifest=dict(roots={'goals':str(self.goals)},entries=[dict(root='goals',path='HTML/'+Path(x['path']).name,operation='write',source=x['path'],old_sha256=None,new_sha256=x['sha256']) for x in outputs]);path=self.save('publication.json',manifest)
        result=self.cli(*args,'--check','--publication-manifest',path);self.assertEqual(result.returncode,0,result.stderr)
        for omitted in ['visual-plan.json','html-generation.json']:
            bad=copy.deepcopy(manifest);bad['entries']=[x for x in bad['entries'] if Path(x['source']).name!=omitted];path=self.save('missing.json',bad)
            result=self.cli(*args,'--check','--publication-manifest',path);self.assertEqual(result.returncode,2);self.assertIn(omitted,result.stderr)
        for change in [('operation','delete'),('path','elsewhere/visual-plan.json')]:
            bad=copy.deepcopy(manifest);entry=next(x for x in bad['entries'] if Path(x['source']).name=='visual-plan.json');entry[change[0]]=change[1];path=self.save('wrong-target.json',bad)
            self.assertEqual(self.cli(*args,'--check','--publication-manifest',path).returncode,2)
        for broken in [[], manifest['entries'], 'publication']:
            path=self.save('not-an-object.json',broken);result=self.cli(*args,'--check','--publication-manifest',path)
            self.assertEqual(result.returncode,2);self.assertNotIn('Traceback',result.stderr)
    def test_money_formatting_keeps_count_units(self):
        from goal_content_visuals import money_value
        from goal_html import format_money_text
        self.assertEqual(money_value('1000','件','売上の件数',format_money_text),'1000')
        self.assertEqual(money_value('500000','円','報酬',format_money_text),'500,000')
    def test_planned_review_of_past_results_is_still_an_action(self):
        source=fixture(self.goals);source.write_text('## 今週の行動目標\n前週実績を確認する。次の相談を決める。\n');record=read_goal(source,'monthly');ref=dict(file=source.name,section_index=0,quote=record.sections[0].body)
        diagram=dict(file=source.name,section_index=0,title='確認の手順',kind='sequence',state='plan',nodes=[dict(label='前週実績',detail='前週実績を確認する。',ref=ref),dict(label='次の相談',detail='次の相談を決める。',ref=ref)])
        plan=dict(schema_version=1,sources={source.name:record.digest},content_diagrams=[diagram]);path=self.save('actions.json',plan);load_visual_plan(path,[record])
        plan['content_diagrams'][0]['title']='撤回前の指標';plan['content_diagrams'][0]['state']='goal';path=self.save('old-values.json',plan)
        with self.assertRaises(ValueError):load_visual_plan(path,[record])
    def test_past_goal_values_are_labelled_as_goal_records(self):
        from goal_html import render_goal
        source=fixture(self.goals);record=read_goal(source,'monthly');plan=plan_for(source);plan['snapshots'][0]['metrics'][0]['state']='historical';path=self.save('historical.json',plan)
        output=render_goal(record,[record],load_visual_plan(path,[record]));self.assertIn('目標の記載・要照合',output)
    def test_deadline_only_sentence_can_follow_the_same_item(self):
        from goal_html import render_goal
        source=fixture(self.goals);source.write_text('## 今月の目標\n相談：12件。期日2/28\n');record=read_goal(source,'monthly');ref=dict(file=source.name,section_index=0,quote=record.sections[0].body)
        plan=dict(schema_version=1,sources={source.name:record.digest},snapshots=[dict(file=source.name,view='common',headline='相談',headline_ref=ref,metrics=[dict(label='相談',value='12',unit='件',state='goal',ref=ref)])]);path=self.save('deadline.json',plan)
        output=render_goal(record,[record],load_visual_plan(path,[record]));self.assertIn('<strong>2/28</strong>',output)
    def test_missing_plan_and_missing_view_do_not_create_outputs(self):
        source = fixture(self.goals, paired=True); output = self.root / 'html'
        result = self.cli('--file', source, '--output-dir', output)
        self.assertEqual(result.returncode, 2); self.assertFalse(output.exists())
        plan = plan_for(source); plan['snapshots'].pop(); path = self.save('partial.json', plan)
        result = self.cli('--file', source, '--visual-map', path, '--output-dir', output)
        self.assertEqual(result.returncode, 2); self.assertFalse(output.exists())
    def test_saved_plan_is_an_output_and_tampering_is_detected(self):
        source = fixture(self.goals, paired=True); plan = self.save('incoming.json', plan_for(source)); output = self.root / 'html'
        args = ('--file', source, '--visual-map', plan, '--output-dir', output)
        result = self.cli(*args); self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('visual-plan.json', [Path(x['path']).name for x in json.loads(result.stdout)['outputs']])
        self.assertEqual(self.cli(*args, '--check').returncode, 0)
        (output / 'visual-plan.json').write_text('{}')
        result = self.cli(*args, '--check'); self.assertEqual(result.returncode, 2)
    def test_new_target_keeps_prior_snapshot_and_no_diagram_reason(self):
        old = fixture(self.goals, '01'); old_plan = self.save('old.json', plan_for(old)); first = self.root / 'first'
        result = self.cli('--file', old, '--visual-map', old_plan, '--output-dir', first)
        self.assertEqual(result.returncode, 0, result.stderr)
        saved = self.goals / 'HTML'; saved.mkdir(); shutil.copyfile(first/'visual-plan.json', saved/'visual-plan.json')
        new = fixture(self.goals, '02', paired=True); incoming = self.save('new.json', plan_for(new)); output = self.root/'new-html'
        args = ('--goal-dir', self.goals, '--file', new, '--visual-map', incoming, '--output-dir', output)
        result = self.cli(*args); self.assertEqual(result.returncode, 0, result.stderr)
        merged = json.loads((output/'visual-plan.json').read_text())
        self.assertEqual(len(merged['snapshots']), 3); self.assertEqual(len(merged['diagram_decisions']), 3)
        self.assertEqual((first/old.with_suffix('.html').name).read_text().count('class="goal-snapshot"'), 1)
        self.assertEqual((output/old.with_suffix('.html').name).read_text().count('class="goal-snapshot"'), 1)
        self.assertEqual(self.cli(*args, '--check').returncode, 0)
        self.assertEqual(json.loads((saved/'visual-plan.json').read_text())['snapshots'], plan_for(old)['snapshots'])
    def test_changed_history_requires_explicit_reselection_before_any_write(self):
        old = fixture(self.goals, '01'); old_plan = self.save('old.json', plan_for(old))
        old.write_text(old.read_text().replace('12件', '18件'))
        new = fixture(self.goals, '02'); incoming = self.save('new.json', plan_for(new)); output = self.root/'html'
        result = self.cli('--goal-dir', self.goals, '--file', new, '--visual-map', incoming,
                          '--previous-visual-map', old_plan, '--output-dir', output)
        self.assertEqual(result.returncode, 2); self.assertIn('--file', result.stderr); self.assertFalse(output.exists())
    def test_new_selection_cannot_borrow_coverage_from_the_previous_plan(self):
        source = fixture(self.goals, paired=True); previous = self.save('previous.json', plan_for(source))
        new_plan = plan_for(source); new_plan['snapshots'].pop(); incoming = self.save('partial.json', new_plan)
        result = self.cli('--file', source, '--visual-map', incoming, '--previous-visual-map', previous, '--output-dir', self.root/'html')
        self.assertEqual(result.returncode, 2); self.assertFalse((self.root/'html').exists())
    def test_compound_item_name_accepts_own_count_and_rejects_supplement_or_neighbour(self):
        source = fixture(self.goals); source.write_text('## 今月の成果目標\n有料支援の成約・開始：3社（紹介1社）　期日12/31・研修5社\n')
        record = read_goal(source, 'monthly'); ref = dict(file=source.name, section_index=0, quote=record.sections[0].body)
        item = dict(file=source.name, view='common', headline='有料支援の成約・開始', headline_ref=ref,
                    metrics=[dict(label='成約・開始', value='3', unit='社', state='goal', ref=ref)])
        plan = dict(schema_version=1, sources={source.name:record.digest}, snapshots=[item]); path=self.save('plan.json', plan)
        load_visual_plan(path, [record])
        for value in ['1', '5', '12', '　']:
            bad = copy.deepcopy(plan); bad['snapshots'][0]['metrics'][0]['value']=value; path=self.save('bad.json', bad)
            with self.assertRaises(ValueError): load_visual_plan(path, [record])
    def test_diagram_cannot_target_an_invisible_group_heading(self):
        source = fixture(self.goals, paired=True); record = read_goal(source, 'monthly'); plan=plan_for(source)
        ref=dict(file=source.name, section_index=1, quote=record.sections[1].body)
        plan['content_diagrams']=[dict(file=source.name, section_index=0, kind='parts', state='plan', title='支援の構成',
            nodes=[dict(label='相談', ref=ref), dict(label='支援', ref=ref)])]
        path=self.save('hidden.json',plan)
        with self.assertRaisesRegex(ValueError, '本文のある'): load_visual_plan(path, [record])

if __name__ == '__main__':
    unittest.main()


def test_prepare_and_render_guide_when_markdown_it_is_missing(tmp_path):
    """markdown-it-py が無い環境では、traceback でなく導入の案内を出して終了コード2で止まる。"""
    import subprocess
    import sys
    from pathlib import Path

    scripts = Path(__file__).resolve().parents[1] / "scripts"
    # 先に見つかる偽の markdown_it で「未導入」を再現する。
    (tmp_path / "markdown_it.py").write_text(
        "raise ModuleNotFoundError(\"No module named 'markdown_it'\", name='markdown_it')\n", encoding="utf-8")
    runner = ("import runpy, sys; sys.path[:0] = [sys.argv[1], sys.argv[2]]; "
              "runpy.run_path(sys.argv[3], run_name='__main__')")
    for name in ("extract-goal-visuals.py", "render-goal-html.py"):
        result = subprocess.run([sys.executable, "-c", runner, str(tmp_path), str(scripts), str(scripts / name)],
                                capture_output=True, text=True, check=False)
        assert result.returncode == 2, result.stderr
        assert "requirements-html.txt" in result.stderr
        assert "Traceback" not in result.stderr
