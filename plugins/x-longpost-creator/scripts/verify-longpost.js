#!/usr/bin/env node
/**
 * verify-longpost.js — 完成した成果物ファイル1本を最終検証する
 *
 * count-chars.js / validate-title.js / validate-headings.js / check-no-emoji.js は
 * それぞれ断片（text や1項目）を見るため、「ファイルとして完成しているか」は誰も見ていない。
 * 本スクリプトは出力済みファイルを丸ごと読み、次を1回で判定する。
 *
 *   F  ファイル存在・ファイル名とタイトルの一致
 *   T  タイトルセクション
 *   CC キャッチコピーが空でない（中身のある `- ` の行が1行以上。案の数は見ない）
 *   L  長文A/B（見出し1の一致と個数・見出し2の存在・A/B見出しの文言と順序一致・文字数 1800〜2500）
 *   S  短文（本数・各文字数・フォーマット重複なし・投稿9は要約型。投稿9 は 400〜499字、投稿1〜8 は 180〜220字）
 *   H  ハッシュタグ（個数・重複・形式）
 *   I  Idea Compass（12行・キー順序）
 *   M  構造化メモが空でない
 *   BR 改行と塊（1行2文以上の混在・塊あたり行数。長文Bの1行2文以上は先頭のタイトル行を数えない。
 *      短文の投稿1〜8 は1本ずつ、1行平均13-20字（BR6）・各行30字以下（BR7。URL だけの行は数えない）。投稿9 は見ない。
 *      値の正本は references/short-post-voice.md §3）
 *   NG 禁止語・絵文字（禁止語は精神論と自分を疑う枕言葉。絵文字の判定は lib/text-rules.js の findEmoji）
 *   Q  賛否・問いかけ短文（`# 投稿文（賛否・問いかけ）` の問い1〜5。判定は lib/debate-rules.js、正本は references/debate-post-formats.md §4・§6）
 *      Q0 節の形（見出しより前の本文・閉じていないフェンス・言語付き・フェンスの外の本文）・Q1 5本・Q2 型の順・Q3 2〜3行で空行なし・
 *      Q4 各行30字以下・Q5 20〜90字・Q6 終わり方・Q7 ハッシュタグ・URL・@なし・Q8 使わない語尾なし・Q9「意味あるの」の形なし → FAIL
 *      Q10 書き出し・締めの重なり・Q11 長文A・投稿1〜9 と同じ文 → WARN（「WARN id:」の行。合否に使わない）
 *      節が無いファイル（1.10.0 より前）は「INFO Q0-賛否の節:」の行だけを出し、Q1〜Q11 は見ない（前のファイルの合否は変わらない）。
 *      節があるときは「FAIL件数:」の次の行に「WARN件数: <M>」を足す。--long-only でも見る
 *
 * validate-headings.js との関係: 見出しの判定（L1〜L6）は style-profile-lib.js の aHeadingOf・aH2Texts・bHeadingTexts を
 * validate-headings.js の F6 と共有する。validate-headings.js の F4（A/B 本文の一致）・F5（長文B の1行に2文以上）は
 * ここでは見ない。BR2 は「。」が2つ以上ある行だけを数える別の物差しで、F5 の代わりにはならない。
 * 完成と呼ぶのは validate-headings.js --file と本スクリプトの両方が終了コード0になってから
 * （skills/run-x-longpost-create/references/heading-structure-rules.md §3.3）。
 *
 * セクション抽出はコードフェンスを見て行う。長文Aのコードブロック内にも
 * `# タイトル` 行があるため、`^# ` の素朴な正規表現では誤抽出になる。
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js --file <成果物の絶対パス>
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js --file <path> --out <レポート出力先>
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js --file <path> --title "タイトル"   # 既定はファイル名の "_" 以降
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js --file <path> --long-only          # 短文を作らない回。短文の項目を対象外にする
 *
 * --title: ファイル名は generate-filename.js がタイトルの空白を "_" に置き換え、ファイル名に使えない記号（? : * など）を
 *   除いて作る。タイトルに空白やそれらの記号があるときはファイル名から元のタイトルへ戻せないので、--title で渡す
 *   （渡さないと T1・L1・L4 が FAIL になる）
 *
 * --long-only: 短文を見る項目（SHORT_ITEM の S1・S2・S3-1〜S3-9・S4・S5・BR1・BR3・BR6・BR7）を「対象外」の行にし、
 *   PASS にも FAIL にも数えない。レポートの末尾に「判定した項目」（対象外を除いた数）と対象外の一覧を足す。
 *   付けないときのレポートと終了コードは、この引数が無かったときと同じ
 *
 * 終了コード: 0=全項目PASS / 1=FAILあり / 2=回せなかった（引数の誤り・ファイルが無い・読めない・想定外のエラー）
 *   --long-only のときの 0 は、対象外を除いた項目がすべて PASS の意味
 *   2 のときは判定していない。--out があれば、前の回のレポートと読み違えないよう「回せなかった（終了コード2）: <理由>」で始まる内容で上書きする
 *
 * 注意: 呼ぶ側の環境によっては、標準出力が途中で書き換わることがある。
 *       判定は --out でファイルへ落として読むか、終了コードの値で見る。
 */
const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
// 1（FAILあり）と見分けられるよう、回せなかったときは 2 で終える。lib を読めないときも同じ
const notRun = (msg) => {
  console.error(msg);
  const i = args.indexOf('--out');
  const o = i >= 0 && args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : null;
  if (o) try { fs.writeFileSync(o, `回せなかった（終了コード2）: ${msg}\n`); } catch (e) { /* 書けない先は stderr だけ */ }
  process.exit(2);
};
process.on('uncaughtException', (e) => notRun('想定外のエラー: ' + ((e && e.stack) || e)));
const L = require('./style-profile-lib');
const { findEmoji } = require('./lib/text-rules.js');
const DEBATE = require('./lib/debate-rules');
const opt = (name, def) => L.opt(args, name, def);

const usage = [
  'usage: node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js --file <path> [--title "..."] [--out <path>] [--long-only]',
  '終了コード: 0=全項目PASS / 1=FAILあり / 2=回せなかった（引数の誤り・ファイルが無い・読めない・想定外のエラー）',
].join('\n');
if (args.includes('--help') || args.includes('-h')) {
  console.log(usage);
  process.exit(0);
}
const errs = L.argErrors(args, ['file', 'out', 'title'], ['long-only']);
if (errs.length) notRun(errs.join('\n') + '\n' + usage);
const file = opt('file');
const outPath = opt('out');
const LONG_ONLY = args.includes('--long-only');
if (!file) notRun('--file を指定する\n' + usage);
if (L.fileError(file)) notRun(L.fileError(file));

const out = [];
// 短文を見る項目（--long-only のとき対象外にする）。BR2・BR4・BR5 と NG は長文も見るので入れない
const SHORT_ITEM = /^(?:S\d|BR1-|BR3-|BR6-|BR7-)/;
const skipped = [];
const push = (id, ok, detail) => {
  if (LONG_ONLY && SHORT_ITEM.test(id)) {
    skipped.push(id.match(/^S3-\d+|^[A-Z]+\d+/)[0]);
    out.push(`対象外 ${id}: ${detail}`);
    return;
  }
  out.push(`${ok ? 'PASS' : 'FAIL'} ${id}: ${detail}`);
};
// 賛否・問いかけ短文の節があったか・WARN の数（Q10・Q11。節が無い回は「WARN件数:」の行を出さない）
let hasDebate = false;
let warns = 0;
const finish = () => {
  const fails = out.filter((l) => l.startsWith('FAIL')).length;
  const judged = out.filter((l) => /^(?:PASS|FAIL) /.test(l)).length;
  const scope = LONG_ONLY ? `\n判定した項目: ${judged}（対象外 ${skipped.length}項目: ${skipped.join('・') || 'なし'}）` : '';
  const report = out.join('\n') + `\n${scope}\nFAIL件数: ${fails}\n` + (hasDebate ? `WARN件数: ${warns}\n` : '');
  if (outPath) fs.writeFileSync(outPath, report);
  else console.log(report);
  process.exit(fails ? 1 : 0);
};

// 無いときは上で終了コード2にしている。項目の並びと数をそろえるため PASS の行は残す
push('F1-ファイル存在', true, path.basename(file));

const text = fs.readFileSync(file, 'utf8');
const base = path.basename(file, '.md');
const TITLE = opt('title', base.includes('_') ? base.slice(base.indexOf('_') + 1) : '');
push('F2-タイトル取得', !!TITLE, TITLE || '(ファイル名に "_" が無い。--title を渡す)');
if (!TITLE) finish();

// --- コードフェンスを避けてセクションを切る（style-profile-lib.js の sections）。見出しが無ければ null
const secs = L.sections(text);
const sec = (prefix) => secs.get((n) => n.startsWith(prefix), 1, null);
// フェンスは行単位で取る（style-profile-lib.js の fenceBlocks）。空のフェンスも1ブロックとして数え、言語付きは数えない
const blocksIn = (s) => (s ? L.fenceBlocks(s).filter((b) => !b.kind).map((b) => b.body) : []);
// 字数は空白（改行を含む）を除いた UTF-16 の長さ。count-chars.js の withoutSpaces と同じ数え方
const cnt = (s) => s.replace(/\s/g, '').length;

// --- タイトルセクション ----------------------------------------------------
const titleSec = sec('タイトル');
const titleLine = titleSec && titleSec.split('\n').find((l) => l.startsWith('- '));
push('T1-タイトルセクション一致', titleLine === '- ' + TITLE, JSON.stringify(titleLine));
push('T2-タイトル50字以内', TITLE.length <= 50, `${TITLE.length}字`);

// --- キャッチコピーセクション ------------------------------------------------
// 中身のある `- ` の行を数える。テンプレートの置き場（{{…}}）のままの行は数えない。案の数は見ない
const ccSec = sec('キャッチコピー');
const ccLines = (ccSec || '').split('\n').filter((l) => l.startsWith('- ') && l.slice(2).trim() && !/\{\{[^}]*\}\}/.test(l));
push('CC1-キャッチコピーが空でない', ccLines.length > 0, ccSec === null ? '(セクションなし)' : `${ccLines.length}行`);

// --- 長文 ------------------------------------------------------------------
const longSec = sec('投稿文（長文）');
const longBlocks = blocksIn(longSec);
const emptyLong = longBlocks.filter((b) => !b.trim()).length;
push('L0-長文2ブロック', longBlocks.length === 2 && emptyLong === 0,
  `${longBlocks.length}個` + (emptyLong ? `（うち空${emptyLong}個）` : ''));
const [A = '', B = ''] = longBlocks;

// 見出しの判定は style-profile-lib.js（aHeadingOf / aH2Texts / bHeadingTexts）。validate-headings.js の F6 と同じ数え方
const aLines = A.split('\n');
push('L1-A見出し1一致', aLines[0] === '# ' + TITLE, JSON.stringify(aLines[0]));
const aH1 = aLines.map(L.aHeadingOf).filter((h) => h && h.level === 1).length;
push('L2-A見出し1は1個', aH1 === 1, `${aH1}個`);
const aH2 = L.aH2Texts(A);
push('L3-A見出し2が1つ以上', aH2.length >= 1, `${aH2.length}個`);

const bLines = B.split('\n');
push('L4-B先頭行一致', bLines[0] === TITLE, JSON.stringify(bLines[0]));
const bHeadOpen = ((bLines[0] || '').match(/【/g) || []).length;
push('L5-B先頭行に【】なし', bHeadOpen === 0, `B先頭行の「【」${bHeadOpen}個`);
// B の【】行のうち、A の本文にもある【】行（告知の題名など）は見出しに数えない
const bH = L.bHeadingTexts(B, A);
push('L6-A/B見出しの文言と順序一致', JSON.stringify(aH2) === JSON.stringify(bH), `A=${aH2.length} B=${bH.length}`);
push('L7-A文字数1800-2500', cnt(A) >= 1800 && cnt(A) <= 2500, `${cnt(A)}字`);
push('L8-B文字数1800-2500', cnt(B) >= 1800 && cnt(B) <= 2500, `${cnt(B)}字`);

// --- 短文 ------------------------------------------------------------------
const shortSec = sec('投稿文（短文）');
const shortHeads = (shortSec || '').split('\n').filter((l) => l.startsWith('## '));
const shortBlocks = blocksIn(shortSec);
push('S1-短文9本', shortHeads.length === 9, `${shortHeads.length}本`);
push('S2-短文ブロック9個', shortBlocks.length === 9, `${shortBlocks.length}個`);
shortBlocks.forEach((s, i) => {
  const n = cnt(s);
  const [min, max] = i === 8 ? [400, 499] : [180, 220];
  push(`S3-${i + 1}文字数`, n >= min && n <= max, `${n}字 (${min}-${max})`);
});
const fmts = shortHeads.map((h) => h.replace(/^## 投稿\d+｜/, ''));
push('S4-フォーマット重複なし', new Set(fmts).size === fmts.length, fmts.join(','));
push('S5-投稿9は要約型', fmts[8] === '要約型', fmts[8] || '(なし)');

// --- ハッシュタグ ----------------------------------------------------------
const tags = (sec('ハッシュタグ') || '').split('\n').map((l) => l.trim()).filter((l) => l.startsWith('#'));
push('H1-10個', tags.length === 10, `${tags.length}個`);
push('H2-重複なし', new Set(tags).size === tags.length, 'ok');
push('H3-全て#始まり1行', tags.length > 0 && tags.every((t) => /^#[^\s#]+$/.test(t)), tags.join(' '));

// --- Idea Compass ----------------------------------------------------------
const icLines = (sec('Idea Compass') || '').split('\n').filter((l) => l.includes('::'));
const keys = ['supercharged by', 'so why', 'origin', 'supports', 'advantages', 'similar to',
  'children', 'contributes to', 'so what', 'transforms', 'opposite', 'background'];
push('I1-12行', icLines.length === 12, `${icLines.length}行`);
push('I2-キー順序', keys.every((k, i) => (icLines[i] || '').startsWith(k + ':: [[')), 'ok');

// --- 構造化メモ ------------------------------------------------------------
push('M1-構造化が空でない', /## 構造化\n\n"""\n### /.test(text), 'ok');

// --- 改行と塊（skills/run-x-longpost-create/references/writing-guidelines.md §7）---
// 測り方は style-profile-lib.js の blockMetrics（format-blocks.js の報告と同じ）
// 長文Bの先頭のタイトル行は題名なので「1行2文以上」（BR2）に数えない。塊あたり行数（BR5）は今までどおり数える
const mS = L.blockMetrics(shortBlocks.join('\n\n'));
const mA = L.blockMetrics(A);
const mB = L.blockMetrics(B, { skipTitle: true });
push('BR1-短文の1行2文以上が5件以下', mS.multi <= 5, `${mS.multi}件`);
push('BR2-長文Bの1行2文以上が0件', mB.multi === 0, `${mB.multi}件`);
push('BR3-短文が塊になっている(1.5行/塊以上)', mS.perPara >= 1.5, `${mS.perPara.toFixed(1)}行/塊`);
push('BR4-長文Aが塊になっている(1.5行/塊以上)', mA.perPara >= 1.5, `${mA.perPara.toFixed(1)}行/塊`);
push('BR5-長文Bが塊になっている(2.5行/塊以上)', mB.perPara >= 2.5, `${mB.perPara.toFixed(1)}行/塊`);
// 短文の投稿1〜8 は1本ずつ測る（投稿9 は要約型で行が長いので見ない。値の正本は references/short-post-voice.md §3）。
// 行の取り方は blockMetrics と同じ（空行と見出しの塊は数えない）。平均は表示と判定がずれないよう小数1桁に丸めて比べる
const posts18 = shortBlocks.slice(0, 8);
const avgOut = posts18.map((s, i) => [i + 1, L.blockMetrics(s)])
  .filter(([, m]) => { const a = Math.round(m.avg * 10) / 10; return !m.lines || a < 13 || a > 20; });
push('BR6-短文の投稿1〜8の1行平均13-20字', posts18.length > 0 && avgOut.length === 0, !posts18.length ? '投稿が0本'
  : avgOut.length ? avgOut.map(([n, m]) => `投稿${n} ${m.lines ? m.avg.toFixed(1) + '字' : '行なし'}`).join(' / ') : `${posts18.length}本とも範囲内`);
const URL_ONLY = /^\s*https?:\/\/\S+\s*$/;
const longLines = posts18.flatMap((s, i) => L.blockLines(s).map((l, j) => [i + 1, j + 1, l])
  .filter(([, , l]) => !URL_ONLY.test(l) && l.length > 30));
push('BR7-短文の投稿1〜8の各行30字以下', posts18.length > 0 && longLines.length === 0, !posts18.length ? '投稿が0本'
  : longLines.length ? longLines.map(([n, j, l]) => `投稿${n} ${j}行目 ${l.length}字「${l.slice(0, 12)}…」`).join(' / ') + '（行は空行を数えない）'
  : `${posts18.length}本とも30字以下（URL だけの行は数えない）`);

// --- 禁止語・絵文字（投稿本文のみ。構造化メモと文字起こしは本人の発話なので対象外）---
const bodyStart = text.indexOf('\n# ハッシュタグ');
const bodyEnd = text.indexOf('\n# メモ（');
const body = bodyStart >= 0 && bodyEnd > bodyStart ? text.slice(bodyStart, bodyEnd) : '';
const NG = ['頑張', '意識する', '気をつけ', '心がけ', '努力す', '自分なんか', '下手くそ'];
const hit = NG.filter((w) => body.includes(w));
push('NG1-禁止語ゼロ', hit.length === 0, hit.length ? hit.join(',') : '0件 / 対象' + body.length + '字');
// 絵文字は lib/text-rules.js の findEmoji で数える（validate-headings.js の H6・check-no-emoji.js・validate-title.js と同じ判定）。
// 異体字セレクタ・ゼロ幅接合子でつながった並びは1件と数える
const emoji = findEmoji(body).length;
push('NG2-絵文字ゼロ', emoji === 0, `${emoji}件`);

// --- 賛否・問いかけ短文（`# 投稿文（賛否・問いかけ）`。正本は references/debate-post-formats.md §4・§6）---
// 判定は lib/debate-rules.js の shapeErrors（Q0）と bodyChecks（Q1〜Q11）。--long-only でも見る（短文を作らない回も5本は作る）。
// 節が無いファイル（1.10.0 より前に作ったもの）は INFO の行だけを出し、Q1〜Q11 は見ない（前のファイルの合否を変えないため）。
// Q10・Q11 は WARN の行（合否に使わない。FAIL件数にも PASS にも数えない）。節があるときだけ末尾に「WARN件数:」の行を足す
const debSec = secs.get((n) => n === DEBATE.DEBATE_NAME, 1, null);
if (debSec === null) {
  out.push(`INFO Q0-賛否の節: 節なし（「${DEBATE.DEBATE_SEC}」が無い。1.10.0 より前のファイルとして Q1〜Q11 は見ない）`);
} else {
  const parsed = DEBATE.parseDebate(debSec);
  const shape = DEBATE.shapeErrors(parsed);
  push('Q0-賛否の節の形', shape.length === 0, shape.length ? shape.join(' / ') : `問い${parsed.items.length}本・形の誤りなし`);
  for (const c of DEBATE.bodyChecks(parsed, { others: [A, ...shortBlocks] })) {
    if (c.level === 'WARN') { out.push(`${c.ok ? 'PASS' : 'WARN'} ${c.id}: ${c.detail}`); if (!c.ok) warns++; } else push(c.id, c.ok, c.detail);
  }
  hasDebate = true;
}

finish();
