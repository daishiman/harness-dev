#!/usr/bin/env node
'use strict';
/**
 * check-crosslinks.js — 動画と問い合わせ先への案内が、決めた場所に入っているかを見る
 *
 * 置き場所・形・言い回しの正本は skills/run-x-longpost-create/references/crosslinks-guide.md。ここは場所と URL だけを測る。
 * 有効にするかどうかと問い合わせ先の URL は crosslinks.json（<出力先>/_style/ にあればそれ、無ければ同梱の初期値）が持つ。
 * 初期値は「使わない」なので、設定を置いていない所では何も変わらない。
 *
 * 使い方:
 *   node check-crosslinks.js links --transcript <文字起こし> [--date <投稿日>] [--out <json>] [--output-dir <dir>]
 *       その回に案内する URL を決めて JSON で出す（書き手に渡す・後の検査で使う）。URL が無い回は url:null と理由。
 *       --date YYYY-MM-DD を渡すと、その日より前の投稿（3本まで）の案内文を previous に並べる（同じ文を書かないため）
 *   node check-crosslinks.js --file <投稿> (--links <links の JSON> | --transcript <文字起こし>) [--long-only] [--out <json>]
 *       [--output-dir <dir>]（リンクの設定と、直前の投稿を読む出力先）
 *   node check-crosslinks.js selftest
 *
 * 動画の URL の取り方: 文字起こしのファイルの最初の `## ` 見出しより前にある、youtu.be の URL だけの行を1字も変えずに使う
 *   （`## ` が無いファイルは先頭 20行だけを見る。本文の途中の URL は、ほかの動画の話のことがあるので拾わない）。
 *   無い・2種類以上あるときは推測せず、その回は「省いた」とする。
 *
 * 検査（FAIL は rc 1、WARN は rc に入れない、省いた は合格でも不合格でもない）:
 *   案内文は、URL の行と同じ段（空行で区切った塊）の、URL より上の行すべて。
 *   C1 長文A のリード文（題名の後・最初の `## ` の前）の最後の行が動画の URL で、その上に案内文がある。案内の段より前に、本文の段がある
 *   C2 長文B も同じ（最初の【…】の見出しの前）
 *   C3 長文A の一番最後の行が問い合わせ先の URL で、その上に案内文がある（`====` だけの行は数えない）
 *   C4 長文B も同じ
 *   C5 投稿9 の一番最後の行が動画の URL で、その上に案内文がある（--long-only では見ない）
 *   C6 WARN: 長文A・B・投稿9 に、この回の動画と違う動画の URL（youtu.be・youtube.com）がある
 *   C7 WARN: 案内文が、直前の投稿（3本まで）の同じ場所の案内文と同じ（2行の案内文は、1行でも同じなら知らせる）。または、この投稿の中で冒頭と投稿9が同じ
 *   C8 WARN: 案内文の行数が決まり（crosslinks-guide.md §2・§3）より多い。長文A の冒頭と投稿9 は1行、長文A の一番最後は2行まで。
 *        長文B は見ない（format-blocks が長文A から作るときに読点で行を割るので、1行の案内文も2行以上になる）。
 *        同じ場所の検査が FAIL のときは出さない（冒頭は C1・C2、一番最後は C3・C4、投稿9 は C5。FAIL を先に直す）
 *   動画の URL を省く回でも、C1・C2・C5 の場所に youtu.be の URL があれば FAIL（文字起こしに無い URL を書いた形）
 *
 * 終了コード: 0=合格（省いた回も 0）/ 1=FAIL がある / 2=引数の誤り・読めない・設定の形が違う
 * 標準出力: 検査は JSON 1つ { ok, rc, enabled, fail, warn, skipped, checks:[{id,name,status,detail}], links }
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const lib = require('./style-profile-lib.js');
const xlp = require('./lib/xlp-paths.js');

const CONFIG_SCHEMA = 'x-longpost-crosslinks/1';
const LINKS_SCHEMA = 'x-longpost-crosslinks-links/1';
const HEAD_LINES = 20;
const BACK = 3;
const VIDEO_LINE = /^https:\/\/youtu\.be\/[\w-]+(?:\?\S*)?$/;
const VIDEO_ANY = /https?:\/\/(?:www\.)?(?:youtu\.be\/|youtube\.com\/(?:watch|live|shorts))[^\s）)」]*/g;
const URL_LINE = /^https?:\/\/\S+$/;
const RULE_LINE = /^[=＝-]{4,}$/;
const NO_CONFIG = '案内の設定が無い（crosslinks.json が初期値のまま）';

class BadInput extends Error {}

// ---------------------------------------------------------------- 設定と URL
function readConfig(outputDir, env = process.env) {
  const file = xlp.crosslinksPath(outputDir, env);
  let j;
  try { j = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { throw new BadInput(`リンクの設定を読めない: ${file}: ${e.message}`); }
  if (!j || j.schema !== CONFIG_SCHEMA) throw new BadInput(`リンクの設定の schema が ${CONFIG_SCHEMA} でない: ${file}`);
  if (!j.video || typeof j.video.enabled !== 'boolean') throw new BadInput(`リンクの設定の video.enabled が true/false でない: ${file}`);
  if (!j.contact || typeof j.contact.url !== 'string') throw new BadInput(`リンクの設定の contact.url が文字列でない: ${file}`);
  const url = j.contact.url;
  if (url && !/^https:\/\/\S+$/.test(url)) throw new BadInput(`リンクの設定の contact.url が https:// で始まる URL でない: ${file}`);
  return { file, bundled: file === xlp.BUNDLED_CROSSLINKS, video: j.video.enabled, contact: url };
}

/** 文字起こしの冒頭から動画の URL を取る。{ url, reason } のどちらかが null */
function videoUrlOf(text) {
  const lines = String(text || '').split(/\r?\n/);
  const at = lines.findIndex((l) => /^## /.test(l));
  const head = lines.slice(0, at < 0 ? HEAD_LINES : at).map((l) => l.trim());
  const urls = [...new Set(head.filter((l) => VIDEO_LINE.test(l)))];
  if (urls.length === 1) return { url: urls[0], reason: null };
  if (urls.length > 1) return { url: null, reason: `文字起こしの冒頭に動画の URL が ${urls.length}種類あり、どれかを決められない` };
  if (!lines.some((l) => l.trim())) return { url: null, reason: '文字起こしが空' };
  return { url: null, reason: '文字起こしの冒頭（最初の `## ` より前）に youtu.be の URL だけの行が無い' };
}

function resolveLinks(text, { outputDir, env = process.env } = {}) {
  const c = readConfig(outputDir, env);
  return {
    schema: LINKS_SCHEMA,
    config: c.file,
    config_bundled: c.bundled,
    enabled: c.video || !!c.contact,
    video: c.video ? videoUrlOf(text) : { url: null, reason: '設定で動画への案内を使わない（video.enabled が false）', off: true },
    contact: c.contact ? { url: c.contact, reason: null } : { url: null, reason: '設定に問い合わせ先の URL が無い（contact.url が空）', off: true },
  };
}

function readLinks(file) {
  let j;
  try { j = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { throw new BadInput(`--links を読めない: ${file}: ${e.message}`); }
  if (!j || j.schema !== LINKS_SCHEMA || !j.video || !j.contact) throw new BadInput(`--links の形が違う（${LINKS_SCHEMA}）: ${file}`);
  return j;
}

/** 書き手に渡す材料（prep.js が materials.txt の末尾に足す）。使わない設定なら空文字。prev は guidesBefore の返り値（同じ文を書かせないために並べる） */
function materialsText(links, prev = []) {
  if (!links.enabled) return '';
  const used = prev.flatMap((q) => [['冒頭', q.lead], ['一番最後', q.end], ['投稿9', q.post9]].filter(([, g]) => g).map(([k, g]) => `  - ${(q.file.match(/\d{4}-\d{2}-\d{2}/) || [q.file])[0]} ${k}: ${g.join(' / ')}`));
  const row = (label, x) => (x.url ? `- ${label}: ${x.url}（1字も変えずに、これだけの行にする）` : `- ${label}: 省く（${x.reason}）。推測した URL を書かない`);
  return [
    '【動画とホームページへの案内】置き場所と書き方は crosslinks-guide.md §2〜§4',
    ...(links.video.off ? [] : [row('この回の動画の URL（長文のリード文の最後・投稿9の最後）', links.video)]),
    ...(links.contact.off ? [] : [row('問い合わせ先の URL（長文の一番最後）', links.contact)]),
    ...(used.length ? ['- 直前の投稿で使った案内文（同じ文にしない）:', ...used] : []),
    '',
  ].join('\n');
}

// ---------------------------------------------------------------- 投稿の読み方
const solid = (ls) => ls.map((l) => l.trim()).filter((l) => l && !RULE_LINE.test(l));
/** 1つの場所: lines = 空行と区切り線を除いた行 / tail = 最後の段（空行で区切った塊）の行 */
const place = (ls) => ({
  lines: solid(ls),
  tail: ls.map((l) => l.trim()).filter((l) => !RULE_LINE.test(l)).join('\n').split(/\n\s*\n/).map((x) => solid(x.split('\n'))).filter((x) => x.length).at(-1) || [],
});

/** 投稿の3つの場所（place の形）。無い部分は null */
function placesOf(text) {
  const p = lib.extractParts(text);
  const upTo = (body, isHead) => {
    const ls = body.replace(/^\s*\n/, '').split('\n');
    const at = ls.findIndex((l, i) => i > 0 && isHead(l));
    return place(ls.slice(1, at < 0 ? ls.length : at)); // 1行目は題名
  };
  const shortSec = lib.sections(text).get((n) => n.startsWith('投稿文（短文）'), 1);
  const nine = shortSec.split(/\n(?=## 投稿)/).find((s) => /^## 投稿9(?!\d)/.test(s));
  const fence = nine ? lib.fenceBlocks(nine).find((b) => !b.kind && !b.unclosed) : null;
  return {
    leadA: p.longA ? upTo(p.longA, (l) => /^## /.test(l)) : null,
    leadB: p.longB ? upTo(p.longB, lib.isBHeadingLine) : null,
    endA: p.longA ? place(p.longA.split('\n')) : null,
    endB: p.longB ? place(p.longB.split('\n')) : null,
    post9: fence ? place(fence.body.split('\n')) : null,
  };
}

/** 最後の段が「案内文 → URL だけの1行」のとき、案内文の行の配列。形が違えば null */
const guideOf = (at) => {
  const t = (at && at.tail) || [];
  return t.length > 1 && URL_LINE.test(t.at(-1)) && !URL_LINE.test(t.at(-2)) ? t.slice(0, -1) : null;
};

function checkPlace(id, name, at, link, { lead = false, video = false } = {}) {
  const row = (status, detail) => ({ id, name, status, detail });
  if (link.off) return row('skip', link.reason);
  if (at === null) return row('fail', '本文を取り出せない（節かフェンスが無い）');
  const ls = at.lines;
  const lastLine = ls.at(-1) || '';
  if (!link.url) {
    if (video && VIDEO_LINE.test(lastLine)) return row('fail', `文字起こしに無い動画の URL がある: ${lastLine}`);
    return row('skip', `省いた（${link.reason}）`);
  }
  if (lastLine !== link.url) {
    const i = ls.findIndex((l) => l.includes(link.url));
    return row('fail', i < 0 ? `${link.url} の行が無い` : `${link.url} はあるが、決めた場所の最後の行ではない（後ろに ${ls.length - 1 - i}行、またはほかの文字と同じ行）`);
  }
  const guide = guideOf(at);
  if (!guide) return row('fail', 'URL のすぐ上に案内文の行が無い');
  if (lead && ls.length <= at.tail.length) return row('fail', '案内の段より前に本文の段が無い（1行目は本文の書き出しにし、案内の前に空行を1つ置く）');
  return row('pass', `案内文: ${guide.join(' / ')}`);
}

/** date より前の投稿（3本まで）の案内文。出力先が決まらないときは空 */
function guidesBefore(date, outputDir) {
  const dir = xlp.tryOutputDir(outputDir);
  if (!dir || !fs.existsSync(dir)) return [];
  const { prevPostFiles } = require('./reach-learnings.js');
  return prevPostFiles(dir, date, BACK).map((f) => {
    const p = placesOf(fs.readFileSync(f, 'utf8'));
    return { file: path.basename(f), lead: guideOf(p.leadA), end: guideOf(p.endA), post9: guideOf(p.post9) };
  });
}

/** 投稿ファイルの直前の投稿の案内文。ファイル名の日付が読めないときは空 */
function previousGuides(file, outputDir) {
  const m = path.basename(file).normalize('NFC').match(lib.FILE_RE);
  return m ? guidesBefore(m[1], outputDir) : [];
}

function checkText(text, links, { longOnly = false, prev = [] } = {}) {
  const p = placesOf(text);
  const { video, contact } = links;
  const checks = [
    checkPlace('C1', '長文A の冒頭の動画', p.leadA, video, { lead: true, video: true }),
    checkPlace('C2', '長文B の冒頭の動画', p.leadB, video, { lead: true, video: true }),
    checkPlace('C3', '長文A の最後の問い合わせ先', p.endA, contact),
    checkPlace('C4', '長文B の最後の問い合わせ先', p.endB, contact),
    longOnly ? { id: 'C5', name: '投稿9 の最後の動画', status: 'skip', detail: '--long-only（投稿9なし）' }
      : checkPlace('C5', '投稿9 の最後の動画', p.post9, video, { video: true }),
  ];
  if (!video.off) {
    const all = [p.endA, p.endB, p.post9].filter(Boolean).flatMap((x) => x.lines).join('\n').match(VIDEO_ANY) || [];
    const other = [...new Set(all)].filter((u) => u !== video.url);
    if (other.length) checks.push({ id: 'C6', name: 'この回の動画と違う動画の URL', status: 'warn', detail: other.join(' ') });
  }
  const now = { lead: video.url ? guideOf(p.leadA) : null, end: contact.url ? guideOf(p.endA) : null, post9: video.url && !longOnly ? guideOf(p.post9) : null };
  const label = { lead: '冒頭', end: '最後', post9: '投稿9' };
  const shared = (a, b) => (a && b ? a.filter((l) => b.includes(l)) : []);
  const same = [];
  for (const k of Object.keys(label)) for (const q of prev) for (const l of shared(now[k], q[k])) same.push(`${label[k]}の案内文が ${q.file} と同じ: ${l}`);
  for (const l of shared(now.lead, now.post9)) same.push(`冒頭と投稿9の案内文が同じ: ${l}`);
  if (same.length) checks.push({ id: 'C7', name: '案内文の使い回し', status: 'warn', detail: same.join(' / ') });
  // 同じ場所の検査が FAIL なら、その場所の C8 は出さない（FAIL を先に直す。形が崩れた場所では本文の行まで数え、行数に意味が無い）
  const placeIds = { lead: ['C1', 'C2'], end: ['C3', 'C4'], post9: ['C5'] };
  const failedAt = (k) => checks.some((c) => placeIds[k].includes(c.id) && c.status === 'fail');
  const most = { lead: 1, end: 2, post9: 1 };
  const over = Object.keys(most).filter((k) => now[k] && now[k].length > most[k] && !failedAt(k)).map((k) => `${label[k]}の案内文が ${now[k].length}行（${most[k]}行まで）: ${now[k].join(' / ')}`);
  if (over.length) checks.push({ id: 'C8', name: '案内文の行数', status: 'warn', detail: `${over.join(' / ')}（URL と同じ段の上の行をすべて数える。本文との間に空行が無いと、本文の行も案内文に数える）` });
  const n = (s) => checks.filter((c) => c.status === s).length;
  return { ok: n('fail') === 0, rc: n('fail') ? 1 : 0, enabled: links.enabled, fail: n('fail'), warn: n('warn'), skipped: n('skip'), checks, links };
}

// ---------------------------------------------------------------- CLI
const USAGE = 'usage: check-crosslinks.js links --transcript <f> [--date <YYYY-MM-DD>] [--out <json>] [--output-dir <dir>] | --file <投稿> (--links <json>|--transcript <f>) [--long-only] [--out <json>] [--output-dir <dir>] | selftest';

function parse(argv) {
  const o = { cmd: 'check', longOnly: false };
  const a = [...argv];
  if (a[0] === 'links') { o.cmd = 'links'; a.shift(); }
  const keys = { '--file': 'file', '--links': 'links', '--transcript': 'transcript', '--out': 'out', '--output-dir': 'outputDir', '--date': 'date' };
  while (a.length) {
    const k = a.shift();
    if (k === '--long-only') o.longOnly = true;
    else if (keys[k] && a.length && !a[0].startsWith('--')) o[keys[k]] = a.shift();
    else throw new BadInput(`知らない引数か、値が無い: ${k}（${USAGE}）`);
  }
  if (o.date && (o.cmd !== 'links' || !/^\d{4}-\d{2}-\d{2}$/.test(o.date))) throw new BadInput(`--date は links のときだけ YYYY-MM-DD で渡す（${USAGE}）`);
  if (o.out && /\.md$/i.test(o.out)) throw new BadInput('--out に .md は使わない（ボルトの同期が拾う）');
  return o;
}

const read = (f, name) => { try { return fs.readFileSync(f, 'utf8'); } catch (e) { throw new BadInput(`${name} を読めない: ${f}: ${e.message}`); } };

function main(argv) {
  const o = parse(argv);
  let result;
  if (o.cmd === 'links') {
    if (!o.transcript || o.file || o.links) throw new BadInput(`links は --transcript を取り、--file と --links は取らない（${USAGE}）`);
    result = resolveLinks(read(o.transcript, '--transcript'), { outputDir: o.outputDir });
    if (o.date && result.enabled) result.previous = guidesBefore(o.date, o.outputDir);
  } else {
    if (!o.file || !o.links === !o.transcript) throw new BadInput(`--file と、--links か --transcript のどちらか1つが要る（${USAGE}）`);
    const text = read(o.file, '--file');
    const links = o.links ? readLinks(o.links) : resolveLinks(read(o.transcript, '--transcript'), { outputDir: o.outputDir });
    result = checkText(text, links, { longOnly: o.longOnly, prev: links.enabled ? previousGuides(o.file, o.outputDir) : [] });
    if (!links.enabled) result.note = NO_CONFIG;
  }
  const json = JSON.stringify(result, null, 2) + '\n';
  if (o.out) fs.writeFileSync(o.out, json);
  process.stdout.write(json);
  return result.rc || 0;
}

// ---------------------------------------------------------------- selftest（作業用フォルダの中だけで動く）
function selftest() {
  const { spawnSync } = require('child_process');
  const V = 'https://youtu.be/AbC_12-xyz?openExternalBrowser=1';
  const Q = 'https://example.com/contact/';
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'crosslinks-selftest-'));
  const xdir = path.join(tmp, 'X');
  fs.mkdirSync(path.join(xdir, '_style'), { recursive: true });
  const conf = path.join(xdir, '_style', 'crosslinks.json');
  const setConf = (video, contact) => fs.writeFileSync(conf, JSON.stringify({ schema: CONFIG_SCHEMA, video: { enabled: video }, contact: { url: contact }, source: '試し' }));
  const env = { ...process.env, XLP_OUTPUT_DIR: xdir };
  const cli = (...args) => {
    const r = spawnSync(process.execPath, [__filename, ...args], { encoding: 'utf8', env });
    let j = null;
    try { j = JSON.parse(r.stdout); } catch (_) { /* rc 2 は JSON を出さない */ }
    return { rc: r.status, j, stderr: r.stderr };
  };
  const passed = [];
  const failed = [];
  const ok = (name, cond, got) => (cond ? passed : failed).push(cond ? name : { name, got });
  const st = (r, id) => ((r.j && r.j.checks) || []).find((c) => c.id === id)?.status;

  const yt = (url, more = '') => `# 動画の題名\n\n投稿日（予定）：2026-01-05\n\n${url ? `${url}\n` : ''}${more}## 文字起こしの集計\n\n本文 https://youtu.be/other_video の話\n`;
  const post = ({ lead = `この話は動画でも話しています。\n${V}`, end = `ご質問はホームページからどうぞ。\n${Q}`, nine = `続きは動画で話しています。\n${V}`, first = '書き出しの行です。\n\n', rule = '', bLead = lead, bEnd = end } = {}) => {
    const body = (h1, h2, l, e) => `${h1}題名の行\n\n${first}${l}\n\n${h2}\n\n本文です。\n\nありがとうございました。\n\n${e}${rule}`;
    const shorts = Array.from({ length: 9 }, (_, i) => `## 投稿${i + 1}｜型\n\n**テーマ**: 話\n\n\`\`\`\n短文の${i + 1}本目です。\n\n${i === 8 ? nine : '終わりです。'}\n\`\`\`\n`).join('\n---\n\n');
    return `# 投稿文（短文）\n\n${shorts}\n# 投稿文（長文）\n\n## Aパターン（文脈改行型）\n\n\`\`\`\n${body('# ', '## 見出し', lead, end)}\n\`\`\`\n\n## Bパターン（短文改行型）\n\n\`\`\`\n${body('', '【見出し】', bLead, bEnd)}\n\`\`\`\n\n# タイトル\n\n- 題名の行\n`;
  };
  const name = (d) => path.join(xdir, `X長文投稿-prompt作成 - ${d}_題名の行.md`);
  const run = (text, y, ...more) => {
    const f = name('2026-01-05');
    fs.writeFileSync(f, text);
    const t = path.join(tmp, 'y.txt');
    fs.writeFileSync(t, y);
    return cli('--file', f, '--transcript', t, ...more);
  };

  try {
    // URL の取り方
    ok('URL: 最初の ## より前の URL だけの行を1字も変えず取る', videoUrlOf(yt(V)).url === V, videoUrlOf(yt(V)));
    ok('URL: 冒頭に無ければ、本文の途中の URL は拾わず理由を返す', videoUrlOf(yt('')).url === null && !!videoUrlOf(yt('')).reason);
    ok('URL: 2種類あれば決めない。同じものが2回なら使う', videoUrlOf(yt(V, 'https://youtu.be/zzz\n')).url === null && videoUrlOf(yt(V, `${V}\n`)).url === V);
    ok('URL: ## が無いファイルは先頭だけ見る', videoUrlOf(`話\n${V}\n話`).url === V && videoUrlOf(`${'話\n'.repeat(30)}${V}\n`).url === null);
    ok('URL: 文の途中の URL は拾わない', videoUrlOf(`動画は ${V} です\n\n## 話\n`).url === null);

    // 設定が無い・初期値
    const none = run(post({ lead: '続きの行です。', end: 'またね。', nine: '終わり。' }), yt(V));
    ok('設定なし: 案内が無い投稿も rc 0・全部 skip・enabled false', none.rc === 0 && none.j.enabled === false && none.j.skipped === 5 && none.j.fail === 0, none);
    ok('設定なし: 書き手に渡す材料は空', materialsText(resolveLinks(yt(V), { outputDir: xdir })) === '');

    setConf(true, Q);
    const good = run(post(), yt(V));
    ok('有効: 5か所そろえば rc 0', good.rc === 0 && good.j.fail === 0 && ['C1', 'C2', 'C3', 'C4', 'C5'].every((id) => st(good, id) === 'pass'), good);
    const ruled = run(post({ rule: '\n\n====================' }), yt(V));
    ok('有効: 後ろに区切り線だけの行があっても最後と数える', ruled.rc === 0, ruled);

    const cases = [
      ['冒頭の案内が無い', { lead: '続きの行です。' }, ['C1', 'C2']],
      ['B だけ冒頭の案内が無い', { bLead: '続きの行です。' }, ['C2']],
      ['? から後ろを落とした URL', { lead: `この話は動画でも話しています。\n${V.split('?')[0]}` }, ['C1', 'C2']],
      ['案内文と URL が同じ行', { nine: `続きは動画で ${V}` }, ['C5']],
      ['URL の後ろに文がある', { end: `ご質問はこちら。\n${Q}\nではまた。` }, ['C3', 'C4']],
      ['案内文が本文の1行目', { first: '' }, ['C1', 'C2']],
      ['案内文2行だけで本文の段が無い', { first: '', lead: `この話です。\n動画でも話しています。\n${V}` }, ['C1', 'C2']],
      ['案内文と URL の間が空行', { nine: `続きは動画で話しています。\n\n${V}` }, ['C5']],
      ['問い合わせ先の後ろの / が無い', { end: `ご質問はこちら。\n${Q.slice(0, -1)}` }, ['C3', 'C4']],
      ['投稿9に URL が無い', { nine: '終わりです。' }, ['C5']],
    ];
    for (const [label, over, ids] of cases) {
      const r = run(post(over), yt(V));
      const got = ((r.j && r.j.checks) || []).filter((c) => c.status === 'fail').map((c) => c.id);
      ok(`FAIL: ${label} → ${ids.join('・')} だけ`, r.rc === 1 && got.join() === ids.join(), { rc: r.rc, got });
    }

    const skip = run(post({ lead: '続きの行です。', nine: '終わりです。' }), yt(''));
    ok('文字起こしに URL が無い回: 動画は省いた・理由が残る・rc 0', skip.rc === 0 && ['C1', 'C2', 'C5'].every((id) => st(skip, id) === 'skip') && st(skip, 'C3') === 'pass' && /省いた（.*youtu\.be/.test(skip.j.checks[0].detail), skip);
    const guessed = run(post(), yt(''));
    ok('文字起こしに URL が無い回: 決めた場所に動画の URL があれば FAIL', guessed.rc === 1 && st(guessed, 'C1') === 'fail' && st(guessed, 'C5') === 'fail', guessed);
    const long = run(post({ nine: '終わりです。' }), yt(V), '--long-only');
    ok('--long-only: 投稿9は見ない', long.rc === 0 && st(long, 'C5') === 'skip', long);
    const otherUrl = run(post({ first: '書き出しの行です。\nhttps://youtu.be/zzz\n\n' }), yt(V));
    ok('WARN: 違う動画の URL は止めずに知らせる', otherUrl.rc === 0 && st(otherUrl, 'C6') === 'warn', otherUrl);
    const c8 = (r) => ((r.j && r.j.checks) || []).find((c) => c.id === 'C8');
    ok('C8: 決まりどおりの行数なら出さない', !c8(good), good);
    const leadTwo = run(post({ lead: `この話です。\n動画でも話しています。\n${V}` }), yt(V));
    ok('C8: 冒頭の案内文が2行なら止めずに知らせる（場所はその場所だけ）', leadTwo.rc === 0 && st(leadTwo, 'C1') === 'pass' && c8(leadTwo)?.status === 'warn' && /冒頭の案内文が 2行/.test(c8(leadTwo).detail) && !/投稿9|最後/.test(c8(leadTwo).detail), leadTwo);
    const nineTwo = run(post({ nine: `続きです。\n動画で話しています。\n${V}` }), yt(V));
    ok('C8: 投稿9の案内文が2行なら知らせる', nineTwo.rc === 0 && st(nineTwo, 'C5') === 'pass' && /投稿9の案内文が 2行/.test(c8(nineTwo)?.detail || ''), nineTwo);
    const endTwo = run(post({ end: `ご質問です。\nホームページからどうぞ。\n${Q}` }), yt(V));
    const endThree = run(post({ end: `ご質問です。\nお気軽に。\nホームページからどうぞ。\n${Q}` }), yt(V));
    ok('C8: 一番最後は2行まで出さず、3行で知らせる', endTwo.rc === 0 && !c8(endTwo) && endThree.rc === 0 && /最後の案内文が 3行/.test(c8(endThree)?.detail || ''), { endTwo, endThree });
    const longTwo = run(post({ nine: `続きです。\n動画で話しています。\n${V}` }), yt(V), '--long-only');
    ok('C8: --long-only の回は投稿9の行数を見ない', longTwo.rc === 0 && !c8(longTwo), longTwo);
    const crlf = run(post().replace(/\n/g, '\r\n'), yt(V));
    ok('C8: 改行が CRLF でも、決まりどおりなら FAIL も WARN も出さない（行の数え方は LF と同じ）', crlf.rc === 0 && crlf.j.fail === 0 && crlf.j.warn === 0 && ['C1', 'C2', 'C3', 'C4', 'C5'].every((id) => st(crlf, id) === 'pass'), crlf);
    const crlfTwo = run(post({ lead: `この話です。\n動画でも話しています。\n${V}` }).replace(/\n/g, '\r\n'), yt(V));
    ok('C8: 改行が CRLF でも、冒頭の案内文が2行なら LF と同じに知らせる', crlfTwo.rc === 0 && st(crlfTwo, 'C1') === 'pass' && /冒頭の案内文が 2行/.test(c8(crlfTwo)?.detail || ''), crlfTwo);
    const noGap = run(post({ first: '書き出しの行です。\n' }), yt(V));
    ok('C8: 書き出しと案内の間に空行が無いと C1・C2 が FAIL。FAIL の場所の行数は出さない（FAIL を先に直す）', noGap.rc === 1 && st(noGap, 'C1') === 'fail' && st(noGap, 'C2') === 'fail' && !c8(noGap), noGap);
    const twoUrls = run(post({ nine: `続きは動画で話しています。\nhttps://example.com/other\n${V}` }), yt(V));
    ok('C8: 投稿9で URL が2行続くと C5 が FAIL。案内文として読まないので行数も出さない', twoUrls.rc === 1 && st(twoUrls, 'C5') === 'fail' && !c8(twoUrls), twoUrls);
    const nineNoGap = run(post({ nine: `本文の続きです。\n続きは動画で話しています。\n${V}` }), yt(V));
    ok('C8: 投稿9で本文と案内の間に空行が無いと、本文の行も案内文に数えて知らせ、空行のことを添える（C5 は pass のまま）', nineNoGap.rc === 0 && st(nineNoGap, 'C5') === 'pass' && /投稿9の案内文が 2行/.test(c8(nineNoGap)?.detail || '') && /本文との間に空行が無いと/.test(c8(nineNoGap)?.detail || ''), nineNoGap);

    fs.writeFileSync(name('2026-01-04'), post({ lead: `前の回の案内です。\n${V}`, end: `ご質問はホームページからどうぞ。\n${Q}` }));
    const again = run(post(), yt(V));
    ok('WARN: 直前の投稿と同じ案内文を、場所ごとに知らせる', again.rc === 0 && st(again, 'C7') === 'warn' && /最後の案内文が/.test(again.j.checks.at(-1).detail) && !/冒頭の案内文が/.test(again.j.checks.at(-1).detail), again);
    const two = `この回のご質問です。\nホームページからどうぞ。\n${Q}`;
    fs.writeFileSync(name('2026-01-04'), post({ lead: `前の回の案内です。\n${V}`, end: `前の回のご質問です。\nホームページからどうぞ。\n${Q}`, nine: `前の回の投稿9です。\n${V}` }));
    const twoLines = run(post({ end: two }), yt(V));
    ok('案内文2行: 両方の行を案内文として読み、1行でも直前と同じなら知らせる', twoLines.rc === 0 && /この回のご質問です。 \/ ホームページからどうぞ。/.test(twoLines.j.checks[2].detail) && /同じ: ホームページからどうぞ。$/.test(twoLines.j.checks.at(-1).detail), twoLines);
    fs.writeFileSync(path.join(tmp, 'y1.txt'), yt(V));
    const dated = cli('links', '--transcript', path.join(tmp, 'y1.txt'), '--date', '2026-01-05');
    ok('links --date: その日より前の投稿の案内文だけを previous に並べる。渡さなければ付けない', dated.rc === 0 && dated.j.previous.length === 1 && dated.j.previous[0].end.join() === '前の回のご質問です。,ホームページからどうぞ。' && !('previous' in cli('links', '--transcript', path.join(tmp, 'y1.txt')).j) && cli('links', '--transcript', path.join(tmp, 'y1.txt'), '--date', '1/5').rc === 2, dated);
    fs.unlinkSync(name('2026-01-04'));

    // links と --links
    const t = path.join(tmp, 'y2.txt');
    fs.writeFileSync(t, yt(V));
    const lj = path.join(tmp, 'links.json');
    const l = cli('links', '--transcript', t, '--out', lj);
    fs.writeFileSync(name('2026-01-05'), post());
    const viaLinks = cli('--file', name('2026-01-05'), '--links', lj);
    ok('links: 決めた URL を書き、--links で同じ判定になる', l.rc === 0 && l.j.video.url === V && l.j.contact.url === Q && viaLinks.rc === 0 && viaLinks.j.fail === 0, { l, viaLinks });
    const m = materialsText(l.j);
    ok('材料: 2つの URL が入る。URL が無い回は省く理由が入る', m.includes(V) && m.includes(Q) && /省く（/.test(materialsText(resolveLinks(yt(''), { outputDir: xdir }))), m);

    const g = guidesBefore('2026-01-06', xdir);
    const withPrev = materialsText(l.j, g);
    const lastPrev = g.at(-1) || {};
    ok('材料: 直前の投稿の案内文が並ぶ。渡さない回と、前の投稿が無い日は並ばない', !!lastPrev.lead && !!lastPrev.end && !!lastPrev.post9 && [lastPrev.lead, lastPrev.end, lastPrev.post9].flat().every((x) => withPrev.includes(x) && !m.includes(x)) && guidesBefore('2000-01-01', xdir).length === 0, { g, withPrev });

    // rc 2
    ok('crosslinksArgs: 作業フォルダに crosslinks.json がある回だけ引数を返す', crosslinksArgs(path.join(tmp, 'nai')).length === 0 && (() => { const d = path.join(tmp, 'cw'); fs.mkdirSync(d); fs.writeFileSync(path.join(d, LINKS_NAME), '{}'); return crosslinksArgs(d).join() === `--crosslinks,${path.join(d, LINKS_NAME)}`; })());
    ok('rc 2: 引数の誤り', cli('--file', name('2026-01-05')).rc === 2 && cli('--nazo').rc === 2 && cli('links').rc === 2 && cli('--file', path.join(tmp, 'nai.txt'), '--links', lj).rc === 2);
    setConf(true, 'senpai');
    ok('rc 2: 設定の URL が URL の形でない', run(post(), yt(V)).rc === 2);
    fs.writeFileSync(conf, '{ こわれた');
    ok('rc 2: 設定が JSON でない（初期値に落とさず止める）', run(post(), yt(V)).rc === 2);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  process.stdout.write(JSON.stringify({ passed: passed.length, total: passed.length + failed.length, failed }, null, failed.length ? 1 : 0) + '\n');
  return failed.length ? 1 : 0;
}

/** 作業フォルダに prep.js の crosslinks.json がある回だけ、xl-check.js へ渡す引数を返す（assemble.js と apply-review.js が使う） */
const LINKS_NAME = 'crosslinks.json';
function crosslinksArgs(dir) {
  const p = path.join(dir, LINKS_NAME);
  return fs.existsSync(p) ? ['--crosslinks', p] : [];
}

module.exports = { crosslinksArgs, LINKS_NAME, readConfig, videoUrlOf, resolveLinks, readLinks, materialsText, guidesBefore, checkText, placesOf, LINKS_SCHEMA };

if (require.main === module) {
  const argv = process.argv.slice(2);
  try {
    process.exitCode = argv[0] === 'selftest' || argv[0] === '--selftest' ? selftest() : main(argv);
  } catch (e) {
    process.stderr.write(`check-crosslinks: ${e instanceof BadInput ? e.message : e.stack}\n`);
    process.exitCode = 2;
  }
}
