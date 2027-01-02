#!/usr/bin/env node
'use strict';
/**
 * check-debate.js — 賛否・問いかけ短文（問い1〜5）の「賛否の確かめ」（作業フォルダの debate-why.txt）を見る
 *
 * 決まりの正本は references/debate-post-formats.md §3（賛否の確かめ）・§5（出力の形）。
 * 判定は lib/debate-rules.js の whyChecks（verify-longpost.js の Q 群と同じ lib を使う）:
 *   W1 5行で問い1〜5 の順
 *   W2 「問いN 賛成: … / 反対: …」か「問いN 答えA: … / 答えB: …」の形（問い1・4 は賛成/反対だけ）
 *   W3 返信が2つとも空でない
 *   W4 2つの返信が同じでない（空白と記号を除いて比べる）
 *   W5 「特にない」「人による」などだけの返信が無い（賛否が分かれていない印）
 *                                                                  → ここまで FAIL
 *   W6 賛成・反対の返信が8字未満（具体的に書けているかの目安）       → WARN（合否に使わない）
 *   --debate を渡すと W0（debate.txt の形。lib/debate-rules.js の shapeErrors）も見る → FAIL
 *   --body（--debate と一緒に）を付けると、verify-longpost.js の Q1〜Q10（同じ lib の bodyChecks）も見る。書き手が
 *     組み立ての前に自分で回すため（fast-path-roles §5.11）。Q11（長文A・投稿1〜9 と同じ文）は比べる本文が無いので見ない
 *     （段5+6 の xl-check の中の verify が見る）。assemble.js は --body を付けない（Q は組み立てた後の verify が見る）
 * 賛否が本当に分かれているか（返信の中身）は機械では見ない。段7 の見直しの役が見る（§3）。
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js --why <debate-why.txt> [--debate <debate.txt> [--body]] [--out <レポート>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js selftest
 *
 * 終了コード: 0=FAIL なし（WARN はあってよい） / 1=FAIL あり / 2=回せなかった（引数の誤り・ファイルが無い・読めない・想定外のエラー）
 *   2 のときは判定していない。--out があれば「回せなかった（終了コード2）: <理由>」で始まる内容で上書きする
 * レポート: 1項目1行（PASS|FAIL|WARN <id>: <中身>）と、末尾の「FAIL件数: N / WARN件数: M」
 * assemble.js が段 check-debate で回し、0 以外なら組み立てずに止める（終了コード2）。
 *
 * 注意: 呼ぶ側の環境によっては、標準出力が途中で書き換わることがある。判定は --out でファイルへ落として読むか、終了コードの値で見る。
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const args = process.argv.slice(2);
const notRun = (msg) => {
  console.error(msg);
  const i = args.indexOf('--out');
  const o = i >= 0 && args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : null;
  if (o) try { fs.writeFileSync(o, `回せなかった（終了コード2）: ${msg}\n`); } catch (e) { /* 書けない先は stderr だけ */ }
  process.exit(2);
};

const usage = [
  'usage: node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js --why <debate-why.txt> [--debate <debate.txt> [--body]] [--out <path>]',
  '       node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js selftest',
  '終了コード: 0=FAIL なし / 1=FAIL あり / 2=回せなかった（引数の誤り・ファイルが無い・読めない・想定外のエラー）',
].join('\n');

/** 判定してレポートの本文と FAIL・WARN の数を返す（ファイルは読まない） */
function report(whyText, debateText, { body = false } = {}) {
  const D = require('./lib/debate-rules');
  const checks = [];
  if (debateText !== null && debateText !== undefined) {
    const parsed = D.parseDebate(debateText);
    const errs = D.shapeErrors(parsed);
    checks.push({ id: 'W0-debate.txtの形', level: 'FAIL', ok: errs.length === 0, detail: errs.length ? errs.join(' / ') : '問い1〜5 の見出しとコードブロックが合う' });
    if (body) checks.push(...D.bodyChecks(parsed, { others: [] }).filter((c) => !c.id.startsWith('Q11-')));
  }
  checks.push(...D.whyChecks(whyText));
  const ls = checks.map(D.lineOf);
  const fail = checks.filter((c) => !c.ok && c.level === 'FAIL').length;
  const warn = checks.filter((c) => !c.ok && c.level === 'WARN').length;
  return { text: `${ls.join('\n')}\n\nFAIL件数: ${fail} / WARN件数: ${warn}\n`, fail, warn };
}

function main() {
  process.on('uncaughtException', (e) => notRun('想定外のエラー: ' + ((e && e.stack) || e)));
  const L = require('./style-profile-lib');
  if (args.includes('--help') || args.includes('-h')) { console.log(usage); process.exit(0); }
  const errs = L.argErrors(args, ['why', 'debate', 'out'], ['body']);
  if (errs.length) notRun(errs.join('\n') + '\n' + usage);
  const why = L.opt(args, 'why');
  const deb = L.opt(args, 'debate');
  const out = L.opt(args, 'out');
  const body = args.includes('--body');
  if (!why) notRun('--why を指定する\n' + usage);
  if (body && !deb) notRun('--body は --debate と一緒に使う\n' + usage);
  for (const f of [why, deb].filter(Boolean)) if (L.fileError(f)) notRun(L.fileError(f));
  const r = report(fs.readFileSync(why, 'utf8'), deb ? fs.readFileSync(deb, 'utf8') : null, { body });
  if (out) fs.writeFileSync(out, r.text);
  else process.stdout.write(r.text);
  process.exit(r.fail ? 1 : 0);
}

// ---------------------------------------------------------------- selftest
// 悪い入力で落ちることを、実際にこのスクリプトを子として回して確かめる（ソースの文字列は見ない）
const GOOD_DEBATE = [
  '## 問い1｜言い切り型', '', '```', '子どもの宿題にAIを使うのは、全然ありです。', 'ただし、答えを確かめずに出すなら使わない方がいい。', '```', '',
  '## 問い2｜二択型', '', '```', '分からない問題をAIに聞くなら、', '答えを先に見る派？考え方から聞く派？', '```', '',
  '## 問い3｜経験を聞く型', '', '```', '高1の数学を、中3のレベルで教えてもらいました。', 'みなさんは、苦手な所をAIにどう聞いていますか？', '```', '',
  '## 問い4｜突っ込み待ち型', '', '```', 'AIで宿題をするのは、ずるではないです。', '確かめないまま出す方が、よほど問題だと思っています。', '```', '',
  '## 問い5｜一言募集型', '', '```', '子どもにAIを使わせないなら、', 'その理由を一言で言うと？', '```', '',
].join('\n');
const GOOD_WHY = [
  '問い1 賛成: 分からない所をすぐ聞けるなら、塾より早くて助かる / 反対: 自分で考える時間が減るので、宿題には使わせたくない',
  '問い2 答えA: 先に答えを見て、解き方を逆からたどる / 答えB: 答えは見ずに、考え方のヒントだけもらう',
  '問い3 答えA: 好きなゲームに置き換えて説明してもらっている / 答えB: 分からない所の写真を撮って、どこが違うか聞いている',
  '問い4 賛成: 確かめずに出すのは、自分で写すのと同じだと思う / 反対: 答えが出てしまう道具を渡すこと自体が、ずるに近い',
  '問い5 答えA: 自分で考える力が育たないから / 答えB: 間違った答えをそのまま信じてしまうから',
].join('\n') + '\n';

function selftest() {
  const D = require('./lib/debate-rules');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'check-debate-selftest-'));
  const results = [];
  const t = (name, cond, info) => results.push({ name, ok: !!cond, info });
  const put = (name, body) => { const p = path.join(dir, name); fs.writeFileSync(p, body); return p; };
  const run = (argv) => {
    const out = path.join(dir, `out-${results.length}-${Math.random().toString(36).slice(2, 8)}.txt`);
    const r = spawnSync(process.execPath, [__filename, ...argv, '--out', out], { encoding: 'utf8', timeout: 30000 });
    return { rc: r.status, text: fs.existsSync(out) ? fs.readFileSync(out, 'utf8') : '' };
  };
  const whyWith = (i, line) => GOOD_WHY.split('\n').map((l, j) => (j === i ? line : l)).join('\n');
  const failIds = (text) => text.split('\n').filter((l) => l.startsWith('FAIL ')).map((l) => l.slice(5).split('-')[0]);
  try {
    const good = run(['--why', put('why-good.txt', GOOD_WHY), '--debate', put('debate-good.txt', GOOD_DEBATE)]);
    t('整った debate-why.txt と debate.txt は rc=0・FAIL 0', good.rc === 0 && /FAIL件数: 0 \/ WARN件数: 0\n$/.test(good.text), good.text.slice(-60));
    const four = run(['--why', put('why-4.txt', GOOD_WHY.split('\n').slice(0, 4).join('\n'))]);
    t('4行しかない → rc=1・W1', four.rc === 1 && failIds(four.text).includes('W1'), failIds(four.text));
    const swapped = run(['--why', put('why-swap.txt', [1, 0, 2, 3, 4].map((i) => GOOD_WHY.split('\n')[i]).join('\n'))]);
    t('問い1 と問い2 の行が入れ替わる → rc=1・W1', swapped.rc === 1 && failIds(swapped.text).includes('W1'), failIds(swapped.text));
    const none = run(['--why', put('why-none.txt', whyWith(3, '問い4 賛成: 確かめずに出すのは、自分で写すのと同じだと思う / 反対: 特にない'))]);
    t('反対が「特にない」→ rc=1・W5', none.rc === 1 && failIds(none.text).includes('W5'), failIds(none.text));
    const dep = run(['--why', put('why-dep.txt', whyWith(1, '問い2 答えA: 人それぞれ。 / 答えB: 先に答えを見て、逆からたどる'))]);
    t('答えが「人それぞれ。」（記号付き）→ rc=1・W5', dep.rc === 1 && failIds(dep.text).includes('W5'), failIds(dep.text));
    const same = run(['--why', put('why-same.txt', whyWith(4, '問い5 答えA: 自分で考える力が育たないから / 答えB: 自分で考える力が、育たないから。'))]);
    t('2つの答えが同じ（読点・句点だけ違う）→ rc=1・W4', same.rc === 1 && failIds(same.text).includes('W4'), failIds(same.text));
    const pairBad = run(['--why', put('why-pair.txt', whyWith(0, '問い1 答えA: 塾より早くて助かると思う / 答えB: 自分で考える時間が減ってしまう'))]);
    t('問い1 を答えA/答えBで書く → rc=1・W2', pairBad.rc === 1 && failIds(pairBad.text).includes('W2'), failIds(pairBad.text));
    const mixed = run(['--why', put('why-mixed.txt', whyWith(2, '問い3 賛成: 好きなゲームに置き換えて聞いている / 答えB: 写真を撮って聞いている'))]);
    t('賛成と答えB の組 → rc=1・W2', mixed.rc === 1 && failIds(mixed.text).includes('W2'), failIds(mixed.text));
    const noSep = run(['--why', put('why-nosep.txt', whyWith(0, '問い1 賛成だと思う人が多いはず'))]);
    t('「/ 反対:」が無い行 → rc=1・W2', noSep.rc === 1 && failIds(noSep.text).includes('W2'), failIds(noSep.text));
    const empty = run(['--why', put('why-empty.txt', whyWith(3, '問い4 賛成: 確かめずに出すのは、写すのと同じ / 反対:'))]);
    t('返信が空 → rc=1・W3', empty.rc === 1 && failIds(empty.text).includes('W3'), failIds(empty.text));
    const shortR = run(['--why', put('why-short.txt', whyWith(0, '問い1 賛成: 助かる / 反対: 自分で考える時間が減るので、宿題には使わせたくない'))]);
    t('賛成の返信が8字未満 → rc=0（WARN だけ）・WARN件数 1', shortR.rc === 0 && /FAIL件数: 0 \/ WARN件数: 1\n$/.test(shortR.text) && /^WARN W6-/m.test(shortR.text), shortR.text.slice(-40));
    const badOrder = run(['--why', put('why-ok2.txt', GOOD_WHY), '--debate', put('debate-order.txt', GOOD_DEBATE.replace('## 問い2｜二択型', '## 問い2｜一言募集型'))]);
    t('--debate の型の順が違う → rc=1・W0', badOrder.rc === 1 && failIds(badOrder.text).includes('W0'), failIds(badOrder.text));
    // --body（書き手が組み立ての前に回す形。fast-path-roles §5.11）
    const qIds = (text) => text.split('\n').filter((l) => /^(PASS|FAIL|WARN) Q\d+-/.test(l)).map((l) => l.split(' ')[1].split('-')[0]);
    const bodyGood = run(['--why', put('why-b0.txt', GOOD_WHY), '--debate', put('debate-b0.txt', GOOD_DEBATE), '--body']);
    t('--body: 整った5本は rc=0・Q1〜Q10 の10行（Q11 は出さない）', bodyGood.rc === 0 && qIds(bodyGood.text).join() === 'Q1,Q2,Q3,Q4,Q5,Q6,Q7,Q8,Q9,Q10' && /FAIL件数: 0 \/ WARN件数: 0\n$/.test(bodyGood.text), qIds(bodyGood.text));
    const longDeb = GOOD_DEBATE.replace('AIで宿題をするのは、ずるではないです。', 'AIで宿題をするのは、ずるではないですし、むしろ使い方の練習になります。');
    const bodyLong = run(['--why', put('why-b1.txt', GOOD_WHY), '--debate', put('debate-b1.txt', longDeb), '--body']);
    t('--body: 31字以上の行 → rc=1・Q4', bodyLong.rc === 1 && failIds(bodyLong.text).includes('Q4'), failIds(bodyLong.text));
    const noBody = run(['--why', put('why-b2.txt', GOOD_WHY), '--debate', put('debate-b2.txt', longDeb)]);
    t('--body なし（assemble.js の形）は同じ入力でも Q を見ず rc=0', noBody.rc === 0 && qIds(noBody.text).length === 0, noBody.text.slice(-60));
    const bodyDup = run(['--why', put('why-b3.txt', GOOD_WHY), '--debate', put('debate-b3.txt', GOOD_DEBATE.replace('分からない問題をAIに聞くなら、', '子どもの宿題でAIに聞くなら、')), '--body']);
    t('--body: 書き出しの重なりは Q10 の WARN で rc=0', bodyDup.rc === 0 && /^WARN Q10-/m.test(bodyDup.text) && /FAIL件数: 0 \/ WARN件数: 1\n$/.test(bodyDup.text), bodyDup.text.slice(-60));
    const bodyAlone = run(['--why', put('why-b4.txt', GOOD_WHY), '--body']);
    t('--body だけ（--debate なし）→ rc=2', bodyAlone.rc === 2 && bodyAlone.text.startsWith('回せなかった（終了コード2）') && /--debate と一緒/.test(bodyAlone.text), bodyAlone.text.slice(0, 60));
    const missing = run(['--why', path.join(dir, 'no-such.txt')]);
    t('debate-why.txt が無い → rc=2・レポートは「回せなかった」', missing.rc === 2 && missing.text.startsWith('回せなかった（終了コード2）'), missing.text.slice(0, 40));
    const unknown = run(['--why', put('why-ok3.txt', GOOD_WHY), '--bogus', 'x']);
    t('知らない引数 → rc=2', unknown.rc === 2 && /知らない引数: --bogus/.test(unknown.text), unknown.text.slice(0, 60));

    // lib/debate-rules.js の形の検査（assemble.js が debate.txt に当てる）
    const shape = (s) => D.shapeErrors(D.parseDebate(s));
    t('shapeErrors: 整った debate.txt は誤り0', shape(GOOD_DEBATE).length === 0, shape(GOOD_DEBATE));
    t('shapeErrors: 4本しかない', shape(GOOD_DEBATE.split('## 問い5')[0]).some((e) => e.startsWith('見出しが4個')), shape(GOOD_DEBATE.split('## 問い5')[0]));
    t('shapeErrors: 見出しの前に本文がある', shape('前置きの文\n\n' + GOOD_DEBATE).some((e) => e.startsWith('問い1 の見出しより前')));
    t('shapeErrors: 言語付きのコードブロック', shape(GOOD_DEBATE.replace('```\n子ども', '```text\n子ども')).some((e) => e.includes('言語名「text」')));
    t('shapeErrors: コードブロックが2つ', shape(GOOD_DEBATE.replace('## 問い2｜二択型\n', '## 問い2｜二択型\n\n```\n余分\n```\n')).some((e) => e.startsWith('問い2 のコードブロックが2個')));
    t('shapeErrors: 閉じていないコードブロック', shape(GOOD_DEBATE.trimEnd().replace(/```$/, '')).some((e) => e.includes('閉じていない')));
    t('shapeErrors: 見出しの形が違う（｜ が無い）', shape(GOOD_DEBATE.replace('## 問い3｜経験を聞く型', '## 問い3 経験を聞く型')).some((e) => e.includes('「## 問いN｜型」の形でない')));
    t('shapeErrors: コードブロックの外に本文', shape(GOOD_DEBATE.replace('## 問い4｜突っ込み待ち型\n', '## 問い4｜突っ込み待ち型\n外の文\n')).some((e) => e.startsWith('問い4 のコードブロックの外に本文')));

    // lib/debate-rules.js の本文の検査（verify-longpost.js の Q1〜Q11）
    const q = (s, others) => Object.fromEntries(D.bodyChecks(D.parseDebate(s), { others }).map((c) => [c.id.split('-')[0], c]));
    const qg = q(GOOD_DEBATE, []);
    t('bodyChecks: 整った5本は Q1〜Q11 が全部 ok', Object.values(qg).length === 11 && Object.values(qg).every((c) => c.ok), Object.values(qg).filter((c) => !c.ok).map(D.lineOf));
    const swapBody = GOOD_DEBATE.replace('答えを先に見る派？考え方から聞く派？', '答えを先に見る派か、考え方から聞く派か。');
    t('bodyChecks: 二択型が「？」で終わらない → Q6', !q(swapBody, []).Q6.ok && q(swapBody, []).Q6.level === 'FAIL');
    const qEnd1 = GOOD_DEBATE.replace('使わない方がいい。', '使わない方がいい？');
    t('bodyChecks: 言い切り型が「？」で終わる → Q6', !q(qEnd1, []).Q6.ok);
    const fourLines = GOOD_DEBATE.replace('その理由を一言で言うと？', 'その理由を一言で\n言うと何ですか？\nどうですか？');
    t('bodyChecks: 4行 → Q3', !q(fourLines, []).Q3.ok && /問い5 4行/.test(q(fourLines, []).Q3.detail), q(fourLines, []).Q3.detail);
    const blank = GOOD_DEBATE.replace('子どもにAIを使わせないなら、\n', '子どもにAIを使わせないなら、\n\n');
    t('bodyChecks: 空行 → Q3', !q(blank, []).Q3.ok && /空行あり/.test(q(blank, []).Q3.detail));
    const long31 = GOOD_DEBATE.replace('AIで宿題をするのは、ずるではないです。', 'AIで宿題をするのは、ずるではないですし、むしろ使い方の練習になります。');
    t('bodyChecks: 31字以上の行 → Q4', !q(long31, []).Q4.ok);
    const short19 = GOOD_DEBATE.replace('子どもにAIを使わせないなら、\nその理由を一言で言うと？', 'AIなし派、\n理由は？');
    t('bodyChecks: 20字未満 → Q5（範囲外を添える）', !q(short19, []).Q5.ok && /5=\d+字（範囲外）/.test(q(short19, []).Q5.detail), q(short19, []).Q5.detail);
    const tag = GOOD_DEBATE.replace('その理由を一言で言うと？', 'その理由を一言で #AI活用');
    t('bodyChecks: ハッシュタグ → Q7', !q(tag, []).Q7.ok);
    const masen = GOOD_DEBATE.replace('ずるではないです。', 'ずるではありません。');
    t('bodyChecks: 「ません」→ Q8', !q(masen, []).Q8.ok && /問い4「ません」/.test(q(masen, []).Q8.detail));
    const sumimasen = GOOD_DEBATE.replace('子どもにAIを使わせないなら、', 'すみません、AIを使わせないなら、');
    t('bodyChecks: 「すみません」は Q8 に数えない', q(sumimasen, []).Q8.ok);
    const meaning = GOOD_DEBATE.replace('確かめないまま出す方が、よほど問題だと思っています。', 'それ、確かめないで出して意味あるの？');
    t('bodyChecks: 「意味あるの」→ Q9', !q(meaning, []).Q9.ok);
    const dupOpen = GOOD_DEBATE.replace('分からない問題をAIに聞くなら、', '子どもの宿題でAIに聞くなら、');
    t('bodyChecks: 書き出しの重なりは Q10 の WARN（FAIL にしない）', !q(dupOpen, []).Q10.ok && q(dupOpen, []).Q10.level === 'WARN', q(dupOpen, []).Q10.detail);
    const copied = q(GOOD_DEBATE, ['前の文。高1の数学を、中3のレベルで教えてもらいました。後ろの文。']);
    t('bodyChecks: 投稿と同じ10字以上の文は Q11 の WARN', !copied.Q11.ok && copied.Q11.level === 'WARN', copied.Q11.detail);
    t('bodyChecks: 型の順が違う → Q2', !q(GOOD_DEBATE.replace('## 問い2｜二択型', '## 問い2｜一言募集型'), []).Q2.ok);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  const passed = results.filter((r) => r.ok).length;
  for (const r of results.filter((x) => !x.ok)) console.log(`NG ${r.name}: ${JSON.stringify(r.info)}`);
  console.log(`check-debate selftest ${passed === results.length ? 'PASS' : 'FAIL'} ${passed}/${results.length} | lib/debate-rules.js の形・本文の検査と、子として回した check-debate.js の rc`);
  process.exit(passed === results.length ? 0 : 1);
}

module.exports = { report };

if (require.main === module) {
  if (args[0] === 'selftest') selftest();
  else main();
}
