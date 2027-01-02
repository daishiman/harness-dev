#!/usr/bin/env node
/**
 * check-recent-style.js — 下書きの語尾・言い回しを、本人の指示・本人の声・本人の手直しに照らす
 *
 * 本人の指示（<出力先>/_style/style-rules-confirmed.json。無ければ同梱の assets/style-rules-confirmed.json）を直接読み、文体プロファイルは --profile が無ければ
 * その場で style-profile-lib.js の buildProfile（除外日 = 下書きの日付）で作る。長文A・長文B・短文・賛否短文（問い1〜5）の各文を調べる。
 * 賛否短文は短文と同じ規則に当てる（V1〜V3 は投稿1〜8 だけ。正本は references/debate-post-formats.md §4）。
 *
 *   C0  本人の指示が0件・pattern が正規表現として読めない（ファイルが無い・読めないときは終了コード2） → FAIL
 *   C   本人の指示に反する言い方。pair 付きの規則は言い方の組の側だけで1回報告する → FAIL
 *   P   言い方の組（PAIRS）で、使わないと決まった側の言い方                  → 本人の声が根拠なら FAIL、投稿本文だけが根拠なら WARN
 *       1か所は、いちばん狭い組で1回だけ数える（「かもしれません」を「否定全体」でも数えない）
 *   R   同じ締め方（語尾の分類が同じ）が同じ段落で4文以上続く                  → WARN
 *   L   本人が2日以上同じ向きに直した言い方（台帳の推定）が出た                → WARN（代わりの言い方を添える）
 *   E   文頭の接続語が多い（下書きでの割合が声の2倍を超え、かつ3件以上）       → WARN
 *   K   --before と比べて ！・⋯・常体の言い切り・い抜きが減った（本文の文と見出しを別々に比べる） → WARN
 *       本人の言い方だった文が、避ける側の言い方に変わった（本文の文だけ。見出しには当てない） → FAIL
 *   Y   「ですよね」以外の「よね」                                          → WARN
 *   X   プロファイルの見本と15字以上同じ並び（締め・告知の定型は除く）         → WARN
 *   V1  短文の投稿1〜8 のうち、丁寧体の文が1つも無い投稿                      → INFO（--file のとき。表示だけで合否に使わない）
 *   V2  短文の投稿1〜8 のうち、常体・体言止めの文を含む投稿の数                → INFO（--file のとき。表示だけで合否に使わない）
 *       丁寧体は、文末の記号と閉じかっこを除いて です・ます・でした・ました・ましょう・でしょう・ください・ません で終わる文
 *       （後ろに か・ね・よ・よね が付いてもよい）。「」だけの行は数えない。正本は references/short-post-voice.md §1・§7
 *       「〜ません。」は C が FAIL にするが、直した「〜ないです」も丁寧体なので V1 の数は直す前後で変わらない（「すみません」も丁寧体に数える）
 *   V3  短文の投稿1〜8 に見本の言い回し（SAMPLE_PHRASES）があり、文字起こしの声に同じ語幹が1回も無い → WARN（--file のとき）
 *       --before の投稿1〜8 に同じ文（空白を除いて一致）があれば INFO（本人の手直しかもしれないので触らない）
 *       台帳（--ledger）の短文の本人の手直し（kind style・ignore なし・after あり。日付は問わない）と同じ文も INFO（台帳の id を添える）。
 *       台帳が無い・読めないときは照らさず WARN のままにし、そのことを INFO で出す
 *       文字起こしが無い・空のときと --text のときは INFO（調べていない）
 *   G4 長文Aが無い（--file のとき）・閉じていない区切り線がある・調べる文が0件 → FAIL
 *
 * 調べない所（かぎかっこの中・決まった言い方・文の途中の「〜ません」）は references/style-genome.md 冒頭の「語尾と言い回しの正本」と本人の指示（<出力先>/_style/style-rules-confirmed.json か同梱の assets/style-rules-confirmed.json）に従う。
 * 長文Bは長文Aを組み直したものなので、長文Aと同じ文は調べない（二重に数えない）。
 * 見出し（長文Aの `#`・`##`、`【…】` だけの行、長文Bの題名の行、タイトルの節、キャッチコピーの節）には語尾と言い回しの規則
 * （C・P・R・L・E・Y・X）を当てない。見出しで見るのは K の件数の比較（WARN）だけ（本人の回答 2026-10-19。正本は
 * skills/run-x-longpost-create/references/heading-structure-rules.md §6.4）。長文Bの題名の行は、長文Bの塊の先頭の段落（次の空行まで）。長文Aの見出し1と違う文言でも見出しとする。
 * C（本人の指示）だけは、本文の文に加えて「・」・①〜⑩・「→」で始まる本文の行も調べる（本人の指示は「文末は全部」のため）。
 * ほかの規則は本文の文だけ。免除は本文と同じ。
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js --file <投稿.md> --out <レポート.txt>
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js --text <段落だけの下書き.txt> --out <レポート.txt>
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js --file <投稿.md> --before <再編集前の写し.md> --out <レポート.txt>
 *   オプション: --rules <style-rules-confirmed.json> / --dir <出力先> / --ledger <ledger.json>
 *               --until <YYYY-MM-DD> / --exclude-date <YYYY-MM-DD> / --profile <プロファイル.json（テスト用）>
 *
 *   --dir の既定は lib/xlp-paths.js の outputDir（XLP_OUTPUT_DIR → ${XLP_VAULT_ROOT}/05_Project/X）。決まらなければ 2
 *
 * 終了コード: 0=FAILなし / 1=FAILあり / 2=回せなかった（引数の誤り・出力先が決まらない・ファイルが無い・読めない・想定外のエラー）
 *   2 のときは判定していない。--out があれば、前の回のレポートと読み違えないよう「回せなかった（終了コード2）: <理由>」で始まる内容で上書きする
 * 注意: Bash の stdout はフックで改変されることがある。判定は --out のファイルか終了コードで見る。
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
const opt = (name, def) => L.opt(args, name, def);
const usage = [
  'usage: check-recent-style.js (--file <投稿.md> | --text <下書き.txt>) [--before <再編集前の写し>] [--out <レポート.txt>] [--rules <json>] [--dir <dir>] [--ledger <json>] [--until <YYYY-MM-DD>] [--exclude-date <YYYY-MM-DD>] [--profile <json>]',
  '終了コード: 0=FAILなし / 1=FAILあり / 2=回せなかった（引数の誤り・ファイルが無い・読めない・出力先が決まらない・比べる過去の投稿が無い・想定外のエラー）',
  '見出し（長文Aの # ・## 、【…】だけの行、長文Bの題名の行、タイトルの節、キャッチコピーの節）には語尾と言い回しの規則を当てない。',
  '  見出しは --before のときだけ、！・⋯・常体の言い切り・い抜きが減ったかを K（WARN）で比べる',
  '短文の投稿1〜8（--file のとき）: V1・V2（丁寧体・常体の混ざり方）は表示だけ（INFO）。V3 は見本の言い回し（SAMPLE_PHRASES）が',
  '  文字起こしに無いと WARN。--before の投稿1〜8 か、台帳（--ledger）の短文の本人の手直しに同じ文があれば INFO。--text では V1・V2・V3 を調べない',
].join('\n');
const bad = (msg) => notRun(msg + '\n' + usage);
if (args.includes('--help') || args.includes('-h')) {
  console.log(usage);
  process.exit(0);
}

const errs = L.argErrors(args, ['file', 'text', 'before', 'out', 'profile', 'rules', 'dir', 'ledger', 'until', 'exclude-date']);
if (errs.length) bad(errs.join('\n'));
const FILE = opt('file');
const TEXT = opt('text');
const BEFORE = opt('before');
if (!FILE === !TEXT) bad('--file か --text のどちらか1つを指定する');
const INPUT = FILE || TEXT;
for (const p of [INPUT, BEFORE]) if (p && L.fileError(p)) bad(L.fileError(p));
for (const k of ['until', 'exclude-date']) if (opt(k) && !/^\d{4}-\d{2}-\d{2}$/.test(opt(k))) bad(`--${k} は YYYY-MM-DD: ${opt(k)}`);

// 置き場は lib/xlp-paths.js で解く。出力先は --dir → XLP_OUTPUT_DIR → ${XLP_VAULT_ROOT}/05_Project/X。
// 本人の指示は --rules → <出力先>/_style/style-rules-confirmed.json → 同梱の assets/style-rules-confirmed.json。
// 出力先が決まらないときは推測した既定値で代用せず、回せなかった（2）で止める
const xlp = require('./lib/xlp-paths');
const resolveOr2 = (fn) => {
  try { return fn(); } catch (e) {
    if (e instanceof xlp.XlpPathError) notRun(`${e.message}\n（このスクリプトでは --dir <出力先> で直接指定できる）`);
    throw e;
  }
};
const RULES = opt('rules') || xlp.styleRulesPath(opt('dir'));
// 出力先は、プロファイルをその場で作るときと、台帳を既定の場所から読むときだけ要る
let dirCache = null;
const dirOf = () => dirCache || (dirCache = resolveOr2(() => xlp.outputDir(opt('dir'))));
const LEDGER = opt('ledger') || (!opt('profile') || FILE ? path.join(xlp.styleDir(dirOf()), 'ledger.json') : null);
const OUT = opt('out');

const fileDate = FILE ? (path.basename(FILE).normalize('NFC').match(L.FILE_RE) || [])[1] : undefined;
const EXCLUDE = opt('exclude-date') ? [opt('exclude-date')] : fileDate ? [fileDate] : [];

const out = [];
const add = (level, code, detail) => out.push(`${level} ${code}: ${detail}`);
const info = (detail) => out.push(`INFO: ${detail}`);

// 本人の指示はプロファイルを通さず、ルールファイルから直接読む
const rf = L.readRules(RULES);
// 指示ファイルが無い・読めないときは C を判定できないので、FAIL でなく回せなかった（2）にする
if (!rf.exists) bad('本人の指示ファイルが無い: ' + RULES);
if (rf.error) bad(`本人の指示ファイルが読めない: ${RULES}（${rf.error}）`);
const confirmed = [];
for (const r of rf.rules) {
  if (!r.pattern) continue; // pattern の無い規則は検査に使わない（全文に当たるのを防ぐ）
  try {
    confirmed.push({ ...r, re: new RegExp(r.pattern, 'g') });
  } catch (e) {
    add('FAIL', 'C0', `本人の指示 ${r.id} の pattern が正規表現として読めない（${e.message}）`);
  }
}
if (!rf.rules.length) add('FAIL', 'C0', `本人の指示が0件（${RULES}）`);
else add('PASS', 'C0', `本人の指示 ${rf.rules.length}件（pattern あり ${confirmed.length}件）`);
const pairRules = confirmed.filter((r) => r.pair);
const plainRules = confirmed.filter((r) => !r.pair);

let profile;
const PROFILE = opt('profile');
if (PROFILE) {
  if (L.fileError(PROFILE)) bad(L.fileError(PROFILE));
  try {
    profile = JSON.parse(fs.readFileSync(PROFILE, 'utf8'));
  } catch (e) {
    bad('プロファイルが読めない: ' + e.message);
  }
  if (profile.schema !== 'x-longpost-style-profile/3') bad(`プロファイルの形式が違う（${profile.schema}）。--profile を外すか extract-recent-style.js で作り直す`);
  info(`プロファイル: ${PROFILE}（${profile.mode}・作成 ${profile.generated_on_jst}）`);
} else {
  try {
    profile = L.buildProfile({ dir: dirOf(), until: opt('until'), excludeDates: EXCLUDE, rulesPath: RULES, ledgerPath: LEDGER });
  } catch (e) {
    bad('プロファイルを作れない: ' + e.message);
  }
  info(`プロファイル: その場で作成（投稿 ${profile.sources.posted.map((p) => p.date).join('・') || 'なし'}・除外 ${EXCLUDE.join('・') || 'なし'}）`);
}
// 予約分（ファイル名の日付が暦に無い回。例 2026-99-99）は buildProfile が外す。外したときだけ1行ずつ書く
for (const x of profile.reserved_excluded || []) info(`予約分を外した: ${x.file}`);

// 判定のある組（use_a / use_b）だけが箇所を取る。both・none の組は広い組へ回す
const verdicts = Object.fromEntries((profile.pairs || []).map((p) => [p.id, p]));
for (const r of pairRules) verdicts[r.pair] = { ...(verdicts[r.pair] || {}), id: r.pair, verdict: r.use === 'b' ? 'use_b' : 'use_a', basis: 'confirmed', level: 'FAIL' };
const decided = (id) => ['use_a', 'use_b'].includes(verdicts[id]?.verdict);
const PAIR = Object.fromEntries(L.PAIRS.map((p) => [p.id, p]));
const overlaps = (a, b) => a[0] < b[1] && b[0] < a[1];
const midSentence = (text, end, frag) => /ません/.test(frag) && !L.isSentenceEnd(text, end);

/**
 * 1文を調べる。C と P の当たり（範囲つき）と、本人の言い方の側で使っている組（useIds）を返す。
 * K（再編集の前後）でも同じものを使う
 */
function analyze(s, where = '') {
  const masked = L.unexempt(L.maskQuotes(s));
  const hits = [];
  const handled = [];
  const useIds = new Set();
  let midSkipped = 0;
  for (const sp of L.pairSpans(masked, decided)) {
    const v = verdicts[sp.id];
    const avoidSide = v.verdict === 'use_a' ? 'b' : 'a';
    if (sp.side !== avoidSide) { useIds.add(sp.id); continue; }
    const rg = [sp.index, sp.end];
    handled.push(rg);
    if (midSentence(masked, sp.end, sp.text)) { midSkipped++; continue; }
    const pair = PAIR[sp.id];
    const use = pair[avoidSide === 'b' ? 'a' : 'b'][0];
    // 指示が勝つ: 組の判定が本人の指示か、本人の指示の pattern がこの箇所に当たるなら C で報告する
    const rule = v.basis === 'confirmed'
      ? pairRules.find((r) => r.pair === sp.id)
      : pairRules.find((r) => [...masked.matchAll(r.re)].some((m) => overlaps([m.index, m.index + m[0].length], rg)));
    // 指示が広い組（否定全体など）のものなら、この箇所の組の使う側を先に添える（「かもしれません」→「かもしれないです」）
    const narrow = rule && rule.pair !== sp.id ? `${pair.label}は「${use}」。` : '';
    if (rule) hits.push({ code: 'C', level: 'FAIL', key: rule.id, pairId: sp.id, range: rg, label: rule.id, line: `[${where}] ${rule.id}「${sp.text}」: ${s} → ${narrow}${rule.instead}` });
    else {
      const level = v.level || L.levelOf(v.basis);
      if (level) hits.push({ code: 'P', level, key: sp.id, pairId: sp.id, range: rg, label: pair.label, line: `[${where}] ${pair.label}「${sp.text}」→「${use}」（根拠: ${v.basis}）: ${s}` });
    }
  }
  // pair 付きの指示: 組の側で拾えなかった当たり（狭い組が本人の言い方の側だった等）だけを C にする
  for (const r of pairRules) {
    for (const m of masked.matchAll(r.re)) {
      const rg = [m.index, m.index + m[0].length];
      if (handled.some((h) => overlaps(h, rg))) continue;
      handled.push(rg);
      if (midSentence(masked, rg[1], m[0])) { midSkipped++; continue; }
      hits.push({ code: 'C', level: 'FAIL', key: r.id, pairId: r.pair, range: rg, label: r.id, line: `[${where}] ${r.id}「${m[0]}」: ${s} → ${r.instead}` });
    }
  }
  for (const r of plainRules) {
    for (const m of masked.matchAll(r.re)) {
      const rg = [m.index, m.index + m[0].length];
      if (midSentence(masked, rg[1], m[0])) { midSkipped++; continue; }
      hits.push({ code: 'C', level: 'FAIL', key: r.id, pairId: null, range: rg, label: r.id, line: `[${where}] ${r.id}「${m[0]}」: ${s} → ${r.instead}` });
    }
  }
  return { masked, hits, useIds, midSkipped };
}

/**
 * 投稿ファイルなら長文A・長文B・短文・賛否短文（`# 投稿文（賛否・問いかけ）` の問い1〜5。節が無ければ足さない）、--text なら全体を「本文」として返す。
 * unclosed は fenceBlocks の最初の閉じていない塊（extractParts はその塊を本文にせず、黙って抜ける）。
 * 最初の1つだけ持つ: 1つ閉じ忘れると後ろの開きと閉じが1つずつずれ、2つ目からの位置は当てにならない
 */
const parse = (p) => {
  const raw = fs.readFileSync(p, 'utf8');
  if (TEXT) return { parts: null, blocks: [['本文', raw]] };
  const parts = L.extractParts(raw);
  const unclosed = L.fenceBlocks(raw).find((b) => b.unclosed);
  return { parts, unclosed, blocks: [['長文A', parts.longA], ['長文B', parts.longB], ...parts.shorts.map((b, i) => [`短文${i + 1}`, b]), ...(parts.debate || []).map((b, i) => [`問い${i + 1}`, b])] };
};
const norm = (s) => s.replace(/\s/g, '');
const cur = parse(INPUT);
const aSet = new Set(cur.blocks.filter(([w]) => w === '長文A').flatMap(([, b]) => L.splitSentences(b)).map(norm));
/**
 * 長文Bの題名の行の位置（行番号の Set）。長文Bの塊の先頭の段落（先頭の空行を飛ばし、次の空行まで）を題名とする。
 * 長文Aの見出し1と同じ文字列かどうかは問わない（本人の回答 2026-10-19: 長文Bの題名の行は見出し）。題名が折り返されて
 * 複数行になっていても、まとめて見出しにする。`【…】` だけの行は headingLines が【】の行として数えるので、ここには入れない。
 * 長文Aの `# ` は splitParagraphs が飛ばすが、buildB は `#` を外して書くので、外さないと長文Bでは本文として調べられる
 */
function bTitleIndexes(block) {
  const ls = block.split('\n');
  const res = new Set();
  let i = 0;
  while (i < ls.length && !ls[i].trim()) i++;
  for (; i < ls.length && ls[i].trim(); i++) if (!L.isBHeadingLine(ls[i].trim())) res.add(i);
  return res;
}
let dupB = 0;
let titleB = 0;
const units = cur.blocks.map(([where, block]) => {
  if (where === '長文B') {
    const t = bTitleIndexes(block);
    titleB += t.size;
    block = block.split('\n').filter((_, i) => !t.has(i)).join('\n');
  }
  let paras = L.splitParagraphs(block);
  if (where === '長文B') {
    paras = paras.map((ps) => ps.filter((s) => (aSet.has(norm(s)) ? (dupB++, false) : true))).filter((ps) => ps.length);
  }
  return { where, paras };
});
const checked = units.reduce((a, u) => a + u.paras.flat().length, 0);

/**
 * 見出しの行（語尾と言い回しの規則を当てない行）を { kind, text } で上から順に返す。INFO の行数と K の見出しの比較に使う。
 * 長文Aと本文の `#`・`##`、どのブロックでも `【…】` だけの行、タイトルの節・キャッチコピーの節の行（--file のとき）。
 * 節の行は先頭の `- ` を外し、区切り線と `{{…}}` の置き場のままの行は数えない。
 * 長文Bの題名の行は units の手前で外して titleB で数えるので、ここには入れない。skipB なら長文Bのブロックを見ない（K 用）
 */
const HEADING_KINDS = ['# の行', '## の行', '【】の行', 'タイトルの節', 'キャッチコピーの節'];
function headingLines(x, { skipB = false } = {}) {
  const res = [];
  for (const [where, block] of x.blocks) {
    if (skipB && where === '長文B') continue;
    for (const l of block.split('\n')) {
      const line = l.trim();
      const h = where === '長文A' || where === '本文' ? L.aHeadingOf(line) : null;
      if (h) {
        if (h.level <= 2) res.push({ kind: HEADING_KINDS[h.level - 1], text: h.text.trim() });
        continue;
      }
      if (L.isBHeadingLine(line)) res.push({ kind: '【】の行', text: L.bHeadingText(line) });
    }
  }
  for (const [kind, body] of x.parts ? [['タイトルの節', x.parts.title], ['キャッチコピーの節', x.parts.catchcopy]] : []) {
    for (const l of body.split('\n')) {
      if (/^\s*[-=]{3,}\s*$/.test(l) || /\{\{[^}]*\}\}/.test(l)) continue;
      const t = l.trim().replace(/^[-*]\s*/, '').trim();
      if (t) res.push({ kind, text: t });
    }
  }
  return res;
}

// C（本人の指示）だけを調べる行。本人の指示は「文末の〜ませんは全部直す」で置き場を問わないので、
// splitParagraphs が飛ばす本文の行（「・」・①〜⑩・「→」で始まる行）も見る。
// 見出し（headingLines の行と長文Bの題名の行）は見ない。見出しは語尾の規則から外す（本人の回答 2026-10-19。
// 正本は skills/run-x-longpost-create/references/heading-structure-rules.md §6.4）。見出しで見るのは K の件数の比較だけ。
// 長文Aの `###` 以下の行は見出しの範囲（`#`・`##`）の外なので、これまでどおり C だけ調べる。
// P・R・L・E・Y・X は本文の文だけ（SKIP_LINE は声の数に響くので変えない）。免除（かぎかっこの中・決まった言い方・文の途中）は本文と同じ analyze を通す。
const C_LINE_KINDS = [['「・」の行', /^・/], ['①〜⑩の行', /^[①-⑩]/], ['「→」の行', /^→/]];
const cLineText = (line) => line.replace(/^(?:[・→①-⑩]\s*)+/, '').trim();
const cLines = [];
const pushC = (tag, kind, text) => { if (text) cLines.push({ tag, kind, text }); };
for (const [where, block] of cur.blocks) {
  const bTitle = where === '長文B' ? bTitleIndexes(block) : new Set();
  for (const [i, l] of block.split('\n').entries()) {
    if (bTitle.has(i)) continue;
    const line = l.trim();
    const h = where === '長文A' || where === '本文' ? L.aHeadingOf(line) : null;
    if (h) {
      if (h.level >= 3) pushC(`${where} 見出し${h.level}の行`, `見出し${h.level}の行`, h.text.trim());
      continue;
    }
    if (L.isBHeadingLine(line)) continue;
    const k = C_LINE_KINDS.find(([, re]) => re.test(line));
    if (k) pushC(`${where} ${k[0]}`, k[0], cLineText(line));
  }
}
const headings = headingLines(cur);
// 本文で調べた文・先に調べた行と同じ文は二重に数えない（長文Bの行は長文Aの組み直し）
const seen = new Set([...aSet, ...units.flatMap((u) => u.paras.flat()).map(norm)]);
const cOnly = { lines: {}, sents: 0, dup: 0 };
if (FILE && !cur.parts.longA) add('FAIL', 'G4', '長文A（## Aパターン のコードブロック）が見つからない');
if (cur.unclosed) add('FAIL', 'G4', `区切り線の開きと閉じが合わない（${cur.unclosed.open + 1}行目で気づいた。閉じ忘れはこの行より前にあることがある）`);
if (!checked) add('FAIL', 'G4', '調べる文が0件');

// 締め・告知・自己紹介の定型。毎回同じ文で書くので、見本と重なっても写しとは扱わない
const STOCK = /最後まで読んで|チャンネル登録|いただけると|もらえたら|嬉しいです|ありがたいです|僕は明石で|発信しています/;
const examples = [
  ...(profile.voice?.samples || []).map((v) => v.text),
  ...Object.values(profile.posted?.samples || {}).flat().map((s) => s.replace(/（\d{4}-\d{2}-\d{2}）$/, '')),
  ...(profile.posted?.frames || []).flatMap((f) => [...f.opening, ...f.closing]),
].filter((s) => !STOCK.test(s));
const longestCommon = (a, b) => {
  const x = [...a];
  const y = [...b];
  let best = 0;
  const prev = new Array(y.length + 1).fill(0);
  for (let i = 1; i <= x.length; i++) {
    let diag = 0;
    for (let j = 1; j <= y.length; j++) {
      const tmp = prev[j];
      prev[j] = x[i - 1] === y[j - 1] ? diag + 1 : 0;
      if (prev[j] > best) best = prev[j];
      diag = tmp;
    }
  }
  return best;
};

// 台帳の推定（本人が2日以上同じ向きに直した言い方）。L に使う向きの選び方と内訳の文言は style-ledger.js の lPattern・skipSummary が正本
const ledger = profile.ledger || { status: 'no_module', inferred: [] };
const inferredAll = ledger.inferred || [];
const lm = L.loadLedgerModule();
const lPattern = lm.mod && typeof lm.mod.lPattern === 'function' ? lm.mod.lPattern : () => null;
const inferred = inferredAll.map((d) => ({ ...d, re: lPattern(d) })).filter((d) => d.re);

const hits = { C: [], P: [], R: [], L: [], E: [], K: [], Y: [], X: [] };
let midSkipped = 0;
const ENDLESS = '常体・体言止め・その他';
for (const u of units) {
  for (const ps of u.paras) {
    for (const s of ps) {
      const a = analyze(s, u.where);
      midSkipped += a.midSkipped;
      for (const h of a.hits) hits[h.code].push(h);
      const reported = a.hits.map((h) => h.range);
      for (const d of inferred) {
        const m = d.re.exec(a.masked);
        if (!m || reported.some((r) => overlaps(r, [m.index, m.index + m[0].length]))) continue;
        const shown = (x) => (x ? x : '（なし）');
        hits.L.push(`[${u.where}] 本人が${(d.dates || []).length}日直した向き「${shown(d.from)}」→「${shown(d.to)}」: ${s}${d.instead ? ' → ' + d.instead : ''}`);
      }
      const yone = [...a.masked.matchAll(/よね/g)].some((m) => !reported.some((r) => overlaps(r, [m.index, m.index + 2])));
      if (yone) hits.Y.push(`[${u.where}] ${s}`);
      if (L.len(s) >= 15 && !STOCK.test(s)) {
        const ex = examples.find((e) => longestCommon(s, e) >= 15);
        if (ex) hits.X.push(`[${u.where}] ${s} ≒ 見本「${ex}」`);
      }
    }
    // R: 同じ締め方が同じ段落で4文以上続く（常体・体言止め・その他は型が混ざるので数えない）
    let run = [];
    let kind = null;
    const flush = () => {
      if (run.length >= 4) hits.R.push(`[${u.where}] 「${kind}」で終わる文が${run.length}文続く: ${run[0]} … ${run[run.length - 1]}`);
      run = [];
    };
    for (const s of ps) {
      const k = L.classify(s);
      if (k !== kind) { flush(); kind = k; }
      if (k !== ENDLESS) run.push(s);
    }
    flush();
  }
}
for (const c of cLines) {
  let fresh = 0;
  for (const s of L.splitSentences(c.text)) {
    if (seen.has(norm(s))) { cOnly.dup++; continue; }
    seen.add(norm(s));
    fresh++;
    const a = analyze(s, c.tag);
    midSkipped += a.midSkipped;
    hits.C.push(...a.hits.filter((h) => h.code === 'C'));
  }
  if (fresh) cOnly.lines[c.kind] = (cOnly.lines[c.kind] || 0) + 1;
  cOnly.sents += fresh;
}

// E: 文頭の接続語。声（直近30日）の割合の2倍を超え、かつ3件以上
const draftSents = units.flatMap((u) => u.paras.flat());
const fd = L.features(draftSents);
const vw = profile.stats?.features?.voice_wide;
for (const [w, c] of Object.entries(fd.counts.connectives)) {
  const v = vw?.per100?.connectives?.[w] || 0;
  const d = fd.per100.connectives[w];
  if (c >= 3 && d > 2 * v) hits.E.push(`${L.connectiveLabel(w)}で始まる文が${c}件（100文あたり 下書き ${d} / 声 ${v}）。本人の声ではここまで使わない。外すか、前の文とつなぎ直す`);
}

// K: 再編集の前と比べる（長文Bは長文Aの組み直しなので見ない）
const kNotes = [];
if (BEFORE) {
  const prev = parse(BEFORE);
  const pick = (x) => x.blocks.filter(([w]) => w !== '長文B').flatMap(([, b]) => L.splitSentences(b));
  const bs = pick(prev);
  const as = pick(cur);
  const fb = L.features(bs);
  const fa = L.features(as);
  const K_FEATURES = [['exclaim', '！'], ['ellipsis', '⋯'], ['plain', '常体の言い切り'], ['ikenuki', 'い抜き']];
  for (const [k, label] of K_FEATURES) {
    if (fa.counts[k] < fb.counts[k]) hits.K.push({ level: 'WARN', line: `${label}が ${fb.counts[k]} → ${fa.counts[k]} に減った（再編集前 ${bs.length}文 → 後 ${as.length}文）。本人の書き方を戻す` });
  }
  // 見出しも比べる（本人の回答 2026-10-19）。見出しで出すのは件数が減った WARN だけで、下の FAIL（文の対応づけ）は本文の文だけに当てる。
  // 長文Bは本文と同じく見ない。同じ文言の見出し（題名とタイトルの節など）も重ねて数える
  const hPick = (x) => headingLines(x, { skipB: true }).flatMap((h) => {
    const s = L.splitSentences(h.text);
    return s.length ? s : [h.text];
  });
  const hb = hPick(prev);
  const ha = hPick(cur);
  const hfb = L.features(hb);
  const hfa = L.features(ha);
  for (const [k, label] of K_FEATURES) {
    if (hfa.counts[k] < hfb.counts[k]) hits.K.push({ level: 'WARN', line: `見出しの${label}が ${hfb.counts[k]} → ${hfa.counts[k]} に減った（再編集前 見出し ${hb.length}文 → 後 ${ha.length}文）。本人が足した言い方を戻す` });
  }
  kNotes.push(`K: 見出しも比べた（# ・## ・【】の行・タイトルの節・キャッチコピーの節。長文Bは見ない。再編集前 ${hb.length}文・後 ${ha.length}文）`);
  if (lm.mod && typeof lm.mod.alignSentences === 'function') {
    let aligned = [];
    try {
      aligned = lm.mod.alignSentences(bs, as, { min: 0.6 }) || [];
    } catch (e) {
      kNotes.push(`K: 文の対応づけに失敗した（${e.message}）`);
    }
    for (const { before, after, score } of aligned) {
      if (!before || !after) continue;
      const ab = analyze(before, '再編集前');
      const aa = analyze(after, '再編集後');
      for (const h of aa.hits.filter((x) => x.level === 'FAIL')) {
        if (ab.hits.some((x) => x.level === 'FAIL' && x.key === h.key)) continue;
        // 前の文がその組の使う側だったときだけ（別の言い方から変わったものは C・P で足りる）
        if (!h.pairId || !ab.useIds.has(h.pairId)) continue;
        const sc = typeof score === 'number' ? `・一致度 ${score.toFixed(2)}` : '';
        hits.K.push({ level: 'FAIL', line: `本人の言い方だった文が避ける側に変わった（${h.label}${sc}）: ${before} → ${after}` });
      }
    }
    kNotes.push(`K: 文の対応づけ ${aligned.length}組（再編集前 ${bs.length}文・後 ${as.length}文）`);
  } else kNotes.push('K: 文の対応づけは未実施（style-ledger.js がまだ無い）。件数の比較だけ行った');
}

// V: 短文の投稿1〜8 の語り口（references/short-post-voice.md §1・§7）。常体と丁寧体は混ざってもよいし、混ざらなくてもよい
// （本人の決定 2026-10-21）。V1・V2 は表示だけで、WARN の件数と終了コードに入れない。
// 文は段落の行をつないで 。！？ で切る（かぎかっこの内側では切らない）。句読点の無い行末はそのまま次の行へつなぐ。
// 行末の「〜」は、次の行が助詞（を・が・に・で・と・は・も・の・へ・や・って・から・まで・より）で始まるときだけつなぎ、
// それ以外は文の終わりとする（「作ろう〜\nをやってみました。」は1文）。「」だけの行（人の声の引用）は数えない
const V_QUOTE_ONLY = /^[「『][^「」『』]*[」』][、。]?$/;
const V_CONT = /^(?:を|が|に|で|と|は|も|の|へ|や|って|から|まで|より)/;
const V_POLITE = /(?:です|ます|でした|ました|ましょう|でしょう|ください|ません)(?:か|ね|よ|よね)?$/;
const vPolite = (s) => V_POLITE.test(s.replace(/[。！？!?〜～ー…⋯」』）)\s]+$/, ''));
function vSentences(block) {
  const res = [];
  let quoteOnly = 0;
  for (const para of block.split(/\n\s*\n/)) {
    const ls = para.split('\n').map((l) => l.trim()).filter((l) => l && !L.SKIP_LINE.test(l))
      .filter((l) => (V_QUOTE_ONLY.test(l) ? (quoteOnly++, false) : true));
    let cur = '';
    let depth = 0;
    const end = () => { if (cur.trim()) res.push(cur.trim()); cur = ''; };
    ls.forEach((l, li) => {
      const chars = [...l];
      for (let i = 0; i < chars.length; i++) {
        const c = chars[i];
        cur += c;
        if ('「『（('.includes(c)) depth++;
        if ('」』）)'.includes(c)) depth = Math.max(0, depth - 1);
        if (depth === 0 && '。！？!?'.includes(c)) {
          while (i + 1 < chars.length && '。！？!?'.includes(chars[i + 1])) cur += chars[++i];
          end();
        }
      }
      if (depth === 0 && /[〜～]$/.test(cur) && !(li + 1 < ls.length && V_CONT.test(ls[li + 1]))) end();
    });
    end();
  }
  return { sents: res, quoteOnly };
}
const vPosts = FILE ? cur.parts.shorts.slice(0, 8).map((b, i) => ({ n: i + 1, ...vSentences(b) })) : [];
const vNoPolite = vPosts.filter((p) => p.sents.length && !p.sents.some(vPolite));
const vMixed = vPosts.filter((p) => p.sents.some((s) => !vPolite(s))).length;

// V3: 見本の言い回し（references/short-post-voice.md §8）は、その回に話していなければ使わない（本人の決定 2026-10-21）。
// 語尾の切り替え（気がします→気がする）はよいので語幹で照らす。post は投稿の文に当てる形、src は文字起こしで「話した」と数える形。
// 表記の揺れ（めっちゃ／めちゃくちゃ、なんか／何か、わからない／分からない など）は src を広く取り、どれかがあれば話したと数える（誤検出を避ける側）。
// 文字起こしは extractParts の transcript（""" の内側。時刻と言いよどみを外したもの）。節の後ろの、投稿を作らせる指示文
// （「いい感じに整えてください」など）は話した言葉ではないので見ない。「おじさん」は入れない（禁止ではなく、無理に入れなくてよい言葉）
const SAMPLE_PHRASES = [
  { label: 'って感じ', post: /って(?:いう)?(?:感じ|かんじ)(?![るたてまなれさよ])/, src: /(?:って|っていう|って言う|ってゆう|という|と言う)(?:感じ|かんじ)/ },
  { label: 'ていこう', post: /[てで](?:いこう|行こう)/, src: /[てで](?:いこう|行こう|いきましょう|行きましょう)/ },
  // 気がし・気にな の post は「〜な気がする」「〜た気になる」の 気 だけに当てる。前に漢字が付く 寒気・雰囲気・病気・元気 と、
  // 心配の「気になる」（当初気になっていた所・まだ気になる）は見本の言い回しではないので拾わない
  { label: '気がし', post: /(?<![一-鿿々き])気が(?:し|す)/, src: /(?:気|き)が(?:し|す)/ },
  { label: '気にな', post: /(?<=(?<!ま)[ただ])気にな/, src: /(?:気|き)にな/ },
  { label: 'わからないです', post: /(?:わから|分から|解ら)ないです/, src: /(?:わから|分から|解ら)(?:な|ん|へん|ず)|(?:わか|分か)んな/ },
  { label: 'いい感じに', post: /(?:いい|良い|よい)(?:感じ|かんじ)に/, src: /(?:いい|良い|よい)(?:感じ|かんじ)/ },
  { label: 'ダラダラ', post: /ダラダラ|だらだら/, src: /ダラ|だらだら/ },
  { label: 'ガクンっ', post: /ガクン|がくん/, src: /ガク[ンッ]|がく[んっ]/ },
  { label: 'もらえたらです', post: /もらえたらです/, src: /(?:もらえ|貰え)たら/ },
  { label: 'めっちゃ', post: /めっちゃ|めちゃ/, src: /めっちゃ|めちゃ|メッチャ|メチャ|滅茶/ },
  { label: 'なんか', post: /なんか/, src: /なんか|何か|なにか/ },
  { label: 'ちなみに', post: /ちなみに|因みに/, src: /ちなみに|因みに/ },
  { label: '軌道修正', post: /軌道修正/, src: /軌道修正/ },
];
const vVoice = FILE ? norm(cur.parts.transcript) : '';
// --before の投稿1〜8 にある文は、本人が前の版で残した（直した）文かもしれないので WARN にしない
const vPrev = BEFORE && FILE ? new Set(parse(BEFORE).parts.shorts.slice(0, 8).flatMap((b) => vSentences(b).sents).map(norm)) : new Set();
// 台帳にある本人の手直し（kind style・ignore なし・短文・after あり）と同じ文も WARN にしない。--before を付け忘れても本人の文を戻させないため。
// 日付は問わない（別の日に本人が使った言い回しも本人のもの）。台帳が無い・読めないときは照らさず、今の動き（WARN）のまま
const vOwn = new Map();
let vOwnRead = false;
if (FILE && fs.existsSync(LEDGER)) {
  try {
    const lg = lm.mod ? lm.mod.loadLedger(LEDGER) : JSON.parse(fs.readFileSync(LEDGER, 'utf8'));
    if (!Array.isArray(lg && lg.pairs)) throw new Error('pairs が無い');
    for (const p of lg.pairs) {
      if (p.kind !== 'style' || p.ignore || p.part !== 'short' || !p.after) continue;
      for (const s of [p.after, ...vSentences(p.after).sents]) if (!vOwn.has(norm(s))) vOwn.set(norm(s), p.id);
    }
    vOwnRead = true;
  } catch (e) { /* 読めない台帳は照らさない */ }
}
const v3Kept = [];
function v3Check() {
  const res = [];
  for (const p of vPosts) {
    for (const s of p.sents) {
      const found = SAMPLE_PHRASES.map((ph) => [ph, s.match(ph.post)]).filter(([ph, m]) => m && !ph.src.test(vVoice)).map(([, m]) => `「${m[0]}」`);
      if (!found.length) continue;
      const head = `投稿${p.n}: ${found.join('')}は文字起こしに無い（見本の言い回し）`;
      if (vPrev.has(norm(s))) v3Kept.push(`${head}が、前からある文。本人の手直しかもしれないので触らない: ${s}`);
      else if (vOwn.has(norm(s))) v3Kept.push(`${head}が、本人の手直し（台帳 ${vOwn.get(norm(s))}）と同じ文なので触らない: ${s}`);
      else res.push(`${head}。その回の言葉に戻すか文を削る。言葉を足して消さない: ${s}`);
    }
  }
  return res;
}
hits.V3 = vVoice ? v3Check() : [];

const list = (code, items, passMsg) => {
  if (!items.length) { if (passMsg) add('PASS', code, passMsg); return; }
  for (const h of items) add(typeof h === 'string' ? (code === 'C' ? 'FAIL' : 'WARN') : h.level, code, typeof h === 'string' ? h : h.line);
};
const avoidList = Object.values(verdicts).filter((v) => ['use_a', 'use_b'].includes(v.verdict)).map((v) => v.id).join('・') || 'なし';
list('C', hits.C, `本人の指示に反する言い方なし（pattern あり ${confirmed.length}件）`);
list('P', hits.P, `使わないと決まった言い方なし（判定のある組: ${avoidList}）`);
list('R', hits.R, '同じ締め方が4文以上続く段落なし');
if (ledger.status === 'ok') {
  // L に使う向きが0件なら何も調べていないので PASS にせず、内訳だけを出す
  if (inferred.length) list('L', hits.L, `本人が2日以上直した向きは出ていない（推定 ${inferred.length}件・台帳 ${ledger.total}件）`);
  if (inferred.length < inferredAll.length || !inferred.length) {
    info('L: ' + (lm.mod && typeof lm.mod.skipSummary === 'function'
      ? lm.mod.skipSummary(inferredAll)
      : `台帳の向き ${inferredAll.length}件のうち L に使ったもの ${inferred.length}件（style-ledger.js が読めないので内訳は出せない）`));
  }
} else info(`L: ${ledger.status === 'no_module' ? '台帳がまだ無い（style-ledger.js が無い）' : ledger.status === 'no_file' ? '台帳がまだ無い（' + ledger.path + '）' : '台帳を読めない（' + (ledger.error || ledger.status) + '）'}。L は調べていない`);
list('E', hits.E, `文頭の接続語の多用なし（下書き ${fd.units}文）`);
if (BEFORE) list('K', hits.K, '再編集の前から本人の書き方は減っていない');
list('Y', hits.Y.map((h) => `「よね」は本人の声ではほぼ使わない: ${h}`));
list('X', hits.X.map((h) => `見本と同じ並びが15字以上: ${h}`));
if (vPosts.length) {
  const vSents = vPosts.reduce((a, p) => a + p.sents.length, 0);
  const vQuote = vPosts.reduce((a, p) => a + p.quoteOnly, 0);
  if (vNoPolite.length) for (const p of vNoPolite) info(`V1: 投稿${p.n}: 丁寧体の文が無い（参考。独り言だけの回ならそのままでよい。${p.sents.length}文。例「${p.sents[p.sents.length - 1]}」）`);
  else info(`V1: 短文の投稿1〜${vPosts.length} はどれも丁寧体の文がある（参考）`);
  info(`V2: 常体・体言止めの文を含む投稿 ${vMixed}/${vPosts.length}本（参考。混ざっても混ざらなくてもよい）`);
  if (vVoice) list('V3', hits.V3, `短文の投稿1〜${vPosts.length} に、文字起こしに無い見本の言い回しなし（SAMPLE_PHRASES ${SAMPLE_PHRASES.length}種）`);
  else info('V3: 文字起こしが無いので調べていない');
  for (const l of v3Kept) info('V3: ' + l);
  if (vVoice && !vOwnRead) info('V3: 台帳が読めないので、本人の手直しとは照らしていない');
  info(`V: 短文の投稿1〜${vPosts.length}（${vSents}文）を調べた。「」だけの行 ${vQuote}行は数えていない。投稿9 は見ない`);
} else info(FILE ? 'V: 短文の投稿が見つからないので V1・V2・V3 は調べていない' : 'V: --text では短文の投稿と文字起こしが分からないので V1・V2・V3 は調べていない');
kNotes.forEach(info);
if (dupB) info(`長文Bで長文Aと同じ文 ${dupB}文は調べていない`);
if (titleB) info(`長文Bの題名（長文Bの先頭の段落）${titleB}行は見出しなので語尾の規則で調べていない`);
const headingKinds = HEADING_KINDS.map((k) => [k, headings.filter((h) => h.kind === k).length]).filter(([, n]) => n).map(([k, n]) => `${k} ${n}`).join('・') || 'なし';
info(`見出し（# ・## ・【】の行・タイトルの節・キャッチコピーの節）は語尾の規則で調べない: ${headings.length}行（${headingKinds}）`);
if (midSkipped) info(`文の途中の「〜ません」${midSkipped}か所は直さない（本人の指示 2026-10-19）`);
const cKinds = Object.entries(cOnly.lines).map(([k, n]) => `${k} ${n}行`).join('・') || 'なし';
info(`C（本人の指示）だけ調べた行: ${cKinds}（${cOnly.sents}文。本文や先の行と同じ文 ${cOnly.dup}文は二重に数えない。P・R・L・E・Y・X は本文の文だけ）`);

const fails = out.filter((l) => l.startsWith('FAIL')).length;
const warns = out.filter((l) => l.startsWith('WARN')).length;
const report = out.join('\n') + `\n\n調べた文: ${checked}（長文Bで長文Aと同じ文 ${dupB}・長文Bの題名 ${titleB}行・見出し ${headings.length}行 を除く）・C だけ調べた文: ${cOnly.sents} / FAIL件数: ${fails} / WARN件数: ${warns}\n`;
if (OUT) fs.writeFileSync(OUT, report);
else console.log(report);
process.exit(fails ? 1 : 0);
