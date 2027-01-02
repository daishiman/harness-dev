#!/usr/bin/env node
'use strict';
/**
 * assemble.js — 段5+6（ファイルの組み立てと仕上げ検査）を1コマンドで回す。値を集めてから xl-check までを決まった順に呼ぶ
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js --work <作業フォルダ> --date <YYYY-MM-DD> [--long-only] [--out <まとめ.json>] [--overwrite]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js selftest [--keep]   os.tmpdir() の一時フォルダだけで試す（区切りが欠けたら 2・ふつうは 0 か 1・手直し後は 2）。
 *                                                 通れば 0 で一時フォルダを消す。落ちたら 1 で残す
 *
 * 判定は持たない。字数も数えない。下の既存スクリプトをこの順に呼び、終了コードを読むだけ（既存スクリプトには手を入れない）:
 *   1. 入力の .txt を読み、vars.json を書く（見るのは区切り行・投稿番号・ファイルの有無と、debate.txt の形だけ）
 *   1b. check-debate.js --why debate-why.txt --debate debate.txt --out assemble-logs/check-debate.txt
 *        賛否・問いかけ短文の「賛否が分かれているか」の書き残しを見る。rc 0 以外は止める（rc 1 も 2 で止める。下の終了コード）
 *   2. generate-filename.js --date <d> --title <t> --output-dir <作業フォルダ>       rc 0 以外は止める（タイトル50字超も止める）
 *   3. expand-template.js --template assets/output-template.md --vars-file vars.json --json
 *        標準出力を expand-meta.json に書く。missingVars が空でなければ止める
 *   4. expand-template.js --template … --vars-file vars.json --output <作業フォルダ>/<filename>
 *   5. 投稿9を投稿8の後へ（`---` で区切る。skills/run-x-longpost-create/SKILL.md Step 7.4・prompts/x-longpost-create-multi-posts.md §6）、
 *      アイデアコンパスを `# Idea Compass` の下へ入れる（Step 7.5・prompts/x-longpost-generate-idea-compass.md §8）
 *   6. format-blocks.js --file <f> --out <レポート>    長文Bを長文Aから作り、短文の詰まった行を割る（Step 7.8）。rc 0 以外は止める
 *   7. validate-headings.js --file <f> --strict-h2-count   rc 0・1 は先へ進む（合否は 8 が持つ。xl-check の headings と同じ引数）。それ以外は止める
 *   8. xl-check.js --file <f> --out <作業フォルダ>/xl-check.json [--long-only]
 *      作業フォルダに crosslinks.json（prep.js が書く、その回の動画と問い合わせ先の URL）がある回だけ --crosslinks を付ける
 *   9. xl-check の rc が 0 か 1 で、作業フォルダの直下に brief-vars.json があれば brief-vars-rv.json を書く（下の「出力」）。
 *      書けなくても、brief-vars.json が無くても終了コードは変えない（理由はまとめの brief_vars_rv.reason）
 *
 * 入力（すべて作業フォルダの直下に、この名前で置く。.md は使わない）:
 *   long-a.txt        区切り行で節を分ける。区切り行は行全体がこの形（行頭に空白を置かない）
 *                       === タイトル ===        1行だけ（`#` は付けない。先頭の `- ` はあってもなくてもよい）
 *                       === キャッチコピー ===  1行1案（先頭の `- ` はあってもなくてもよい。空行は飛ばす）
 *                       === 長文A ===           長文Aの本文（`##` 見出しを含む）。先頭の `# タイトル` 行はあってもなくてもよい
 *                                               （タイトルと同じ行なら落とす。違う行は残す＝validate-headings が見る）
 *                       === 見出しの点検 ===    書き残し。無くてもよい。ファイルには入れず、まとめの heading_check_note に写す
 *                     最初の区切りより前に文がある・知らない区切り・同じ区切りが2回・タイトル/キャッチコピー/長文A の区切りが無い → 2
 *   posts-<N>-<M>.txt 投稿N〜M（例 posts-1-4.txt・posts-5-8.txt）。prompts/x-longpost-create-multi-posts.md §6 の形のまま
 *                       （`## 投稿N｜名` → `**テーマ**: …` → コードブロック。投稿の間は `---`）。
 *                     全部で投稿1〜8を欠けも重なりもなく覆い、各ファイルのコードブロックの外の `## 投稿N｜` が N〜M の順に1つずつ。
 *                     ファイル同士は空行・`---`・空行でつなぐ
 *   post9.txt         投稿9｜要約型（`## 投稿9｜要約型` → `**テーマ**: …` → コードブロック）
 *   debate.txt        賛否・問いかけ短文の問い1〜5（`## 問いN｜型` → コードブロック。形の正本は references/debate-post-formats.md §5）。
 *                     lib/debate-rules.js の shapeErrors が誤りを返したら 2（見出しの形・順・数、コードブロックの数・言語名・空、外の本文）。
 *                     中身はそのまま `# 投稿文（賛否・問いかけ）` の節に入る（字数・終わり方などは xl-check の verify-longpost Q1〜Q11 が見る）
 *   debate-why.txt    問い1〜5 の想定される返信（`問いN 賛成: … / 反対: …` か `問いN 答えA: … / 答えB: …`。§3・§5）。
 *                     ファイルには入れない。check-debate.js が見る。無ければ 2
 *   ic.txt            アイデアコンパス（`key:: [[…]]` の行。方角の間は空行）
 *   tags.txt          ハッシュタグ（1行1個）
 *   memo.txt          構造化メモ（`## 構造化` の """ の中身）
 *   transcript.txt    文字起こし原文（`## 文字起こし` の """ の中身）。文字起こしが無い回は空のファイルを置く（ファイルが無いと 2）
 *   brief-vars.json   無くてもよい（組み立てには使わない）。あれば段9で brief-vars-rv.json の元にする
 *   --long-only のときは posts-*.txt と post9.txt を読まない（短文の節は空。xl-check にも --long-only を渡す）。
 *   debate.txt と debate-why.txt は --long-only の回も読む（賛否・問いかけ短文の節は長文だけの回も作る）
 *   どの入力も BOM と CR を落とし、先頭と末尾の空行（posts-*.txt と post9.txt は区切りの `---` 行も）を落としてから使う。中の行は変えない
 *
 * 出力（すべて作業フォルダの中。X/ には書かない。X/ へ置くのは prompts/x-longpost-output-file.md §4.5.1 手順5）:
 *   vars.json / expand-meta.json / <filename>（作業ファイル。X/ と同じ名前）/ xl-check.json /
 *   assemble.json（まとめ: 作ったファイル・各段の rc・字数）/ assemble-logs/（各段の stdout・stderr・format-blocks のレポート）
 *   --out を付けると、まとめを同じ内容でそこにも書く（作業フォルダの中だけ。.md は不可）
 *   字数はまとめの chars に置く。title は generate-filename の titleLength、a・b・post9 は xl-check の highlights
 *   （verify-longpost の L7・L8・S3-9）をそのまま写す。file はできたファイルの文字数（コードポイント）
 *   brief-vars-rv.json  見直しの brief（role-pack.js brief --vars）に渡す値。brief-vars.json のキーを全部写し、
 *                       xl_values の1つだけを足す（同じキーが brief-vars.json にあればこちらで置き換える）。書き方は writeAtomic
 *                         xl_values     xl-check.json の values_line をそのまま（書式は xl-check.js の冒頭の説明。rc・長文A・
 *                                       投稿9・投稿1〜8 の字数を1行に持ち、--long-only の回は投稿9と投稿1〜8 の代わりに
 *                                       「長文だけの回（投稿9・投稿1〜8 の値なし）」を置く）
 *                       fast-path §5.3〜5.5 の「わかっている値」の行の <xl-check の値> に入る（§5.3 はこの値のまま、
 *                       §5.4・5.5 は apply-review.js が直した後の values_line に書き換えた値）。
 *                       書いた・書かなかった（とその理由）はまとめの brief_vars_rv に残す。
 *                       前の回の brief-vars-rv.json が残っていて今回書かなかったときは消さずに left_from_before: true を付ける
 *
 * 終了コード: 0 = 組み立てて xl-check rc 0
 *            1 = 組み立てたが xl-check が不合格（rc 1）。作業ファイルは残す
 *            2 = 入力が無い・区切りが欠けた・missingVars が空でない・下のスクリプトが回せなかった（そこで止める）。xl-check の rc 2 も 2。
 *                check-debate.js の rc 1（debate-why.txt の FAIL）も 2 で止める（1 は「組み立てたが xl-check が不合格」の意味に取っておく。
 *                ファイルを組み立てる前に止めるので作業ファイルはできない）
 *   作業ファイルが既にあり、前回の assemble.json に残した sha256 と違う（手で直した）ときは上書きせず 2。--overwrite で上書きする
 *   作業フォルダが Obsidian のボルトの中（lib/xlp-paths.js の findVaultRoot: XLP_VAULT_ROOT の下か、上のどこかに .obsidian が
 *   ある）なら 2（作業ファイルは .md なので同期に拾われる）
 * 標準出力: 1行の要約だけ。詳細は assemble.json を読む（環境によっては Bash の標準出力が書き換わることがある）
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawnSync } = require('child_process');
const { fenceBlocks, extractParts } = require('./style-profile-lib');
const xlp = require('./lib/xlp-paths');
const DEBATE = require('./lib/debate-rules');
const { crosslinksArgs } = require('./check-crosslinks.js');

const HERE = __dirname;
const TEMPLATE = path.join(HERE, '..', 'assets', 'output-template.md');
const STAGE_TIMEOUT_MS = 120000;
const XL_TIMEOUT_MS = 600000;

const F = {
  longA: 'long-a.txt',
  post9: 'post9.txt',
  ic: 'ic.txt',
  tags: 'tags.txt',
  memo: 'memo.txt',
  transcript: 'transcript.txt',
  debate: 'debate.txt',
  debateWhy: 'debate-why.txt',
};
const POSTS_RE = /^posts-(\d+)-(\d+)\.txt$/;
const POSTS_TOTAL = 8;
const DELIMS = ['タイトル', 'キャッチコピー', '長文A', '見出しの点検'];
const REQUIRED_DELIMS = ['タイトル', 'キャッチコピー', '長文A'];
const DELIM_RE = /^=== (.+) ===$/;
const POST_HEAD_RE = /^## 投稿 ?(\d+)｜/;
const SUMMARY_NAME = 'assemble.json';
const LOG_DIR = 'assemble-logs';
const BRIEF_VARS = 'brief-vars.json';
const BRIEF_VARS_RV = 'brief-vars-rv.json';
const USAGE = 'usage: node assemble.js --work <dir> --date <YYYY-MM-DD> [--long-only] [--out <まとめ.json>] [--overwrite] | node assemble.js selftest';

class Stop extends Error {
  constructor(reason, stage) { super(reason); this.reason = reason; this.stage = stage || null; }
}

const sha256 = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const readJson = (p) => { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (_) { return null; } };
const readText = (p) => { try { return fs.readFileSync(p, 'utf8'); } catch (_) { return null; } };
/** 同じフォルダの一時ファイルに書いてから名前を変える。読み返して中身が違えば投げる */
function writeAtomic(p, text) {
  const tmp = `${p}.tmp-${process.pid}-${Date.now()}`;
  fs.writeFileSync(tmp, text);
  fs.renameSync(tmp, p);
  if (fs.readFileSync(p, 'utf8') !== text) throw new Error(`書いた後に読み返すと中身が違う: ${p}`);
}
const isInside = (dir, p) => { const r = path.relative(dir, p); return r !== '' && !r.startsWith('..') && !path.isAbsolute(r); };

function parseArgs(argv) {
  const o = { work: null, date: null, out: null, longOnly: false, overwrite: false, help: false, bad: [] };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--work' && argv[i + 1] !== undefined) o.work = argv[++i];
    else if (a === '--date' && argv[i + 1] !== undefined) o.date = argv[++i];
    else if (a === '--out' && argv[i + 1] !== undefined) o.out = argv[++i];
    else if (a === '--long-only') o.longOnly = true;
    else if (a === '--overwrite') o.overwrite = true;
    else if (a === '-h' || a === '--help') o.help = true;
    else o.bad.push(a);
  }
  return o;
}

// ボルトの中かどうかは lib/xlp-paths.js の findVaultRoot で見る（XLP_VAULT_ROOT の下か、上のどこかに .obsidian がある）

// ---------------------------------------------------------------- 入力
function readInput(work, name, record) {
  const p = path.join(work, name);
  if (!fs.existsSync(p) || !fs.statSync(p).isFile()) throw new Stop(`入力が無い: ${name}（${p}）`, 'inputs');
  const raw = fs.readFileSync(p, 'utf8').replace(/^﻿/, '').replace(/\r\n?/g, '\n');
  record.push({ name, path: p, chars: [...raw].length });
  return raw;
}

/** 先頭と末尾の空行（dropRule なら `---` だけの行も）を落とす。中の行は変えない */
function trimEdges(text, dropRule = false) {
  const lines = text.split('\n');
  const edge = (l) => l.trim() === '' || (dropRule && l.trim() === '---');
  while (lines.length && edge(lines[0])) lines.shift();
  while (lines.length && edge(lines[lines.length - 1])) lines.pop();
  return lines.join('\n');
}

/** コードブロックの中の行に true を立てる（判定は style-profile-lib.js の fenceBlocks） */
function fenceMask(lines) {
  const mask = new Array(lines.length).fill(false);
  for (const b of fenceBlocks(lines.join('\n'))) for (let k = b.open; k <= b.close; k++) mask[k] = true;
  return mask;
}

function postNumbers(text) {
  const lines = text.split('\n');
  const mask = fenceMask(lines);
  return lines.map((l, i) => (!mask[i] && POST_HEAD_RE.test(l) ? Number(l.match(POST_HEAD_RE)[1]) : null)).filter((n) => n !== null);
}

function parseLongA(raw) {
  const secs = {};
  const errs = [];
  let cur = null;
  raw.split('\n').forEach((l, i) => {
    const m = l.trimEnd().match(DELIM_RE);
    if (m) {
      const name = m[1].trim();
      if (!DELIMS.includes(name)) { errs.push(`${F.longA} ${i + 1}行目: 知らない区切り「${l.trim()}」`); cur = '__skip__'; return; }
      if (secs[name]) { errs.push(`${F.longA} ${i + 1}行目: 区切り「=== ${name} ===」が2回ある`); cur = '__skip__'; return; }
      secs[name] = [];
      cur = name;
      return;
    }
    if (cur === '__skip__') return;
    if (cur) secs[cur].push(l);
    else if (l.trim()) errs.push(`${F.longA} ${i + 1}行目: 最初の区切りより前に文がある（どの節にも入らない）`);
  });
  for (const r of REQUIRED_DELIMS) if (!secs[r]) errs.push(`${F.longA}: 区切り「=== ${r} ===」が無い`);
  if (errs.length) throw new Stop(`${errs.join(' / ')}（使える区切りは ${DELIMS.map((d) => `=== ${d} ===`).join('・')}）`, 'inputs');

  const titleLines = secs['タイトル'].map((l) => l.trim()).filter(Boolean);
  if (titleLines.length !== 1) throw new Stop(`${F.longA}: タイトルの節は1行（今は ${titleLines.length} 行）`, 'inputs');
  // 先頭の「- 」は `# タイトル` 節の箇条書きをそのまま写した形なので落とす（雛形が `- {{タイトル}}` を持つ）
  const title = titleLines[0].replace(/^- /, '');
  if (/^#/.test(title)) throw new Stop(`${F.longA}: タイトルの行に「#」を付けない: ${title}`, 'inputs');

  const catchcopy = secs['キャッチコピー'].map((l) => l.trim()).filter(Boolean).map((l) => l.replace(/^- /, ''));

  const aLines = trimEdges(secs['長文A'].join('\n')).split('\n');
  let droppedTitleLine = false;
  if (aLines[0] === `# ${title}`) {
    aLines.shift();
    while (aLines.length && aLines[0].trim() === '') aLines.shift();
    droppedTitleLine = true;
  }
  const note = secs['見出しの点検'] ? trimEdges(secs['見出しの点検'].join('\n')) : null;
  return { title, catchcopy, longA: aLines.join('\n'), droppedTitleLine, note };
}

function readPosts(work, record) {
  const files = fs.readdirSync(work).map((n) => ({ n, m: n.match(POSTS_RE) })).filter((x) => x.m)
    .map((x) => ({ name: x.n, from: Number(x.m[1]), to: Number(x.m[2]) }))
    .sort((a, b) => a.from - b.from || a.to - b.to);
  if (!files.length) throw new Stop(`入力が無い: posts-<N>-<M>.txt（投稿1〜${POSTS_TOTAL}。--long-only でない回は要る）`, 'inputs');
  let next = 1;
  for (const f of files) {
    if (f.from > f.to) throw new Stop(`${f.name}: 番号の前後が逆`, 'inputs');
    if (f.from !== next) throw new Stop(`posts-*.txt の番号が続いていない: 投稿${next}の次に ${f.name}（欠けか重なり）`, 'inputs');
    next = f.to + 1;
  }
  if (next !== POSTS_TOTAL + 1) throw new Stop(`posts-*.txt が投稿1〜${POSTS_TOTAL}を覆っていない（投稿${next - 1}まで）`, 'inputs');
  return files.map((f) => {
    const body = trimEdges(readInput(work, f.name, record), true);
    const nums = postNumbers(body);
    const want = Array.from({ length: f.to - f.from + 1 }, (_, i) => f.from + i);
    if (nums.join(',') !== want.join(',')) {
      throw new Stop(`${f.name}: コードブロックの外の「## 投稿N｜」が ${want.join(',')} の順に1つずつではない（今は ${nums.join(',') || 'なし'}）`, 'inputs');
    }
    return body;
  });
}

function collect(work, longOnly) {
  const record = [];
  const ignored = [];
  const la = parseLongA(readInput(work, F.longA, record));
  let shorts = '';
  let post9 = null;
  if (longOnly) {
    for (const n of fs.readdirSync(work)) if (POSTS_RE.test(n) || n === F.post9) ignored.push(n);
  } else {
    shorts = readPosts(work, record).join('\n\n---\n\n');
    post9 = trimEdges(readInput(work, F.post9, record), true);
    const nums = postNumbers(post9);
    if (nums.join(',') !== '9') throw new Stop(`${F.post9}: コードブロックの外の「## 投稿N｜」が投稿9の1つだけではない（今は ${nums.join(',') || 'なし'}）`, 'inputs');
  }
  const ic = trimEdges(readInput(work, F.ic, record));
  const tags = trimEdges(readInput(work, F.tags, record));
  const memo = trimEdges(readInput(work, F.memo, record));
  const transcript = trimEdges(readInput(work, F.transcript, record));
  // 賛否・問いかけ短文（--long-only の回も読む）。形だけを見る（中身の判定は check-debate.js と verify-longpost の Q）
  const debate = trimEdges(readInput(work, F.debate, record));
  const dErr = DEBATE.shapeErrors(DEBATE.parseDebate(debate));
  if (dErr.length) throw new Stop(`${F.debate}: ${dErr.join(' / ')}（形は references/debate-post-formats.md §5）`, 'inputs');
  readInput(work, F.debateWhy, record);
  // 変数の名前と中身は prompts/x-longpost-output-file.md §4.5「変数一覧」のとおり
  const vars = {
    'タイトル': la.title,
    'キャッチコピー': la.catchcopy.join('\n- '),
    '投稿文_短文': shorts,
    '投稿文_長文A': la.longA,
    '投稿文_長文B': '',
    'メモ': memo,
    '文字起こし': transcript,
    'IdeaCompass': '',
    'ハッシュタグ': tags,
    '投稿文_賛否': debate,
  };
  return { vars, post9, ic, la, record, ignored };
}

// ---------------------------------------------------------------- 差し込み（段5+6 の 7.4・7.5）
function headIndexes(lines, mask, text) {
  const out = [];
  lines.forEach((l, i) => { if (!mask[i] && l === text) out.push(i); });
  return out;
}

/** `# Idea Compass` の下（次の `# ` 見出しまで。展開直後は空行だけ）を ic に置き換える */
function insertIc(text, ic) {
  if (!ic) return text;
  const lines = text.split('\n');
  const mask = fenceMask(lines);
  const at = headIndexes(lines, mask, '# Idea Compass');
  if (at.length !== 1) throw new Stop(`作業ファイルに「# Idea Compass」が ${at.length} 個（1個のはず。雛形が変わった？）`, 'insert');
  const s = at[0];
  let e = s + 1;
  while (e < lines.length && (mask[e] || !/^# /.test(lines[e]))) e++;
  if (e >= lines.length) throw new Stop('「# Idea Compass」の次の見出しが無い（雛形が変わった？）', 'insert');
  if (lines.slice(s + 1, e).some((l) => l.trim())) throw new Stop('「# Idea Compass」の下が空でない（雛形が変わった？）', 'insert');
  lines.splice(s + 1, e - s - 1, '', ...ic.split('\n'), '');
  return lines.join('\n');
}

/** `# 投稿文（短文）` の最後（`# 投稿文（長文）` の手前）に、空行・`---`・空行をはさんで投稿9を足す */
function insertPost9(text, post9) {
  const lines = text.split('\n');
  const mask = fenceMask(lines);
  const at = headIndexes(lines, mask, '# 投稿文（短文）');
  if (at.length !== 1) throw new Stop(`作業ファイルに「# 投稿文（短文）」が ${at.length} 個（1個のはず）`, 'insert');
  const s = at[0];
  const e = headIndexes(lines, mask, '# 投稿文（長文）').find((i) => i > s);
  if (e === undefined) throw new Stop('「# 投稿文（短文）」の後に「# 投稿文（長文）」が無い', 'insert');
  const body = lines.slice(s + 1, e);
  while (body.length && body[body.length - 1].trim() === '') body.pop();
  if (!body.some((l) => l.trim())) throw new Stop('短文の節が空なので投稿9を足す場所が無い（--long-only の回か？）', 'insert');
  lines.splice(s + 1, e - s - 1, ...body, '', '---', '', ...post9.split('\n'), '');
  return lines.join('\n');
}

// ---------------------------------------------------------------- 段の実行
function runStage(ctx, name, script, args, timeout = STAGE_TIMEOUT_MS) {
  const t0 = Date.now();
  const r = spawnSync(process.execPath, [path.join(HERE, script), ...args], {
    cwd: ctx.work, encoding: 'utf8', timeout, maxBuffer: 64 * 1024 * 1024,
  });
  const no = String(ctx.stages.length + 1).padStart(2, '0');
  const so = path.join(ctx.logs, `${no}-${name}.stdout.txt`);
  const se = path.join(ctx.logs, `${no}-${name}.stderr.txt`);
  fs.writeFileSync(so, r.stdout || '');
  fs.writeFileSync(se, r.stderr || '');
  const rec = {
    name, script, args, rc: r.status, signal: r.signal || null,
    error: r.error ? String(r.error.message || r.error) : null, ms: Date.now() - t0, stdout: so, stderr: se,
  };
  ctx.stages.push(rec);
  return { ...rec, out: r.stdout || '', err: r.stderr || '' };
}

const firstLine = (s) => (s || '').trim().split('\n')[0] || '(出力なし)';
const why = (r) => (r.error ? `起動できない・打ち切り: ${r.error}` : `終了コード ${r.rc}${r.signal ? `（${r.signal}）` : ''}: ${firstLine(r.err || r.out)}`);

// ---------------------------------------------------------------- brief-vars-rv.json（段9。判定は持たない。xl-check の値を写すだけ）
/**
 * xl-check の rc が 0 か 1 の回にだけ呼ぶ。結果は R（まとめの brief_vars_rv）に書く。例外は呼ぶ側で受ける
 * 値の形は role-pack.js の vars が受ける形（文字列か数。空・改行・<…> を入れない）
 */
function writeBriefVarsRv(work, xj, R) {
  const bvPath = path.join(work, BRIEF_VARS);
  R.source = bvPath;
  if (!fs.existsSync(bvPath)) { R.reason = `${BRIEF_VARS} が作業フォルダの直下に無いので書かなかった`; return; }
  const bv = readJson(bvPath);
  if (!bv || typeof bv !== 'object' || Array.isArray(bv)) { R.reason = `${BRIEF_VARS} が JSON のオブジェクトとして読めないので書かなかった`; return; }
  if (typeof xj.values_line !== 'string' || !xj.values_line.trim() || /[\r\n]/.test(xj.values_line)) {
    R.reason = 'xl-check.json に1行の values_line が無いので書かなかった'; return;
  }
  const XL = require('./xl-check.js');
  const vc = (xj.checks || []).find((c) => c && c.name === 'verify');
  const verifyText = vc && vc.report ? readText(vc.report) : null;
  const v = XL.valuesOf(xj, verifyText);
  const added = { xl_values: xj.values_line };
  const replaced = Object.keys(added).filter((k) => Object.prototype.hasOwnProperty.call(bv, k));
  writeAtomic(R.path, JSON.stringify({ ...bv, ...added }, null, 2) + '\n');
  R.written = true;
  R.reason = null;
  R.left_from_before = false;
  R.values = added;
  if (replaced.length) R.replaced_keys = replaced;
  // verify のレポートを読み直して作った値が values_line と合わないとき（レポートが消えたなど）は書いたうえで残す
  if (v.line !== xj.values_line) R.note = 'verify のレポートから作り直した値が values_line と合わない（xl_values は values_line のまま）';
}

// ---------------------------------------------------------------- 本体
function assemble(o) {
  const work = path.resolve(o.work);
  const ctx = { work, logs: path.join(work, LOG_DIR), stages: [] };
  const summaryPath = path.join(work, SUMMARY_NAME);
  const prev = readJson(summaryPath);
  const S = {
    tool: 'assemble', rc: null, verdict: null, reason: null, stopped_at: null,
    work, date: o.date, long_only: o.longOnly, template: TEMPLATE,
    filename: null,
    files: { work_file: null, vars: null, check_debate_report: null, expand_meta: null, format_blocks_report: null, xl_check: null, logs: ctx.logs, summary: summaryPath },
    inputs: [], ignored_inputs: [], heading_check_note: null, notes: [],
    stages: ctx.stages,
    chars: { title: null, a: null, b: null, post9: null, file: null },
    xl_check: null,
    brief_vars_rv: { path: path.join(work, BRIEF_VARS_RV), written: false, reason: 'xl-check まで回っていない（xl-check の rc が 0 か 1 の回だけ書く）' },
    work_file_sha256: null,
    finished_at: null,
  };
  if (fs.existsSync(S.brief_vars_rv.path)) S.brief_vars_rv.left_from_before = true;
  try {
    fs.rmSync(ctx.logs, { recursive: true, force: true });
    fs.mkdirSync(ctx.logs, { recursive: true });

    // 1. 値を集めて vars.json
    const c = collect(work, o.longOnly);
    S.inputs = c.record;
    S.ignored_inputs = c.ignored;
    S.heading_check_note = c.la.note;
    if (c.la.note === null) S.notes.push('long-a.txt に「=== 見出しの点検 ===」が無い（出力サマリーに書く点検の書き残しが無い）');
    if (c.la.droppedTitleLine) S.notes.push('長文Aの先頭の「# タイトル」行は雛形が持つので落とした');
    S.files.vars = path.join(work, 'vars.json');
    fs.writeFileSync(S.files.vars, JSON.stringify(c.vars, null, 2) + '\n');

    // 1b. 賛否・問いかけ短文の「賛否の確かめ」の書き残し（rc 1 も止める。ファイルを組み立てる前）
    S.files.check_debate_report = path.join(ctx.logs, 'check-debate.txt');
    const cd = runStage(ctx, 'check-debate', 'check-debate.js', ['--why', path.join(work, F.debateWhy), '--debate', path.join(work, F.debate), '--out', S.files.check_debate_report]);
    if (cd.rc === 1) {
      const rep = readText(S.files.check_debate_report) || '';
      const bad = rep.split('\n').filter((l) => /^FAIL /.test(l)).map((l) => l.replace(/^FAIL /, '')).join(' / ');
      throw new Stop(`check-debate.js が FAIL（${F.debateWhy} を直す。正本は references/debate-post-formats.md §3）: ${bad || firstLine(cd.out)}`, 'check-debate');
    }
    if (cd.rc !== 0) throw new Stop(`check-debate.js ${why(cd)}`, 'check-debate');

    // 2. ファイル名
    const gf = runStage(ctx, 'generate-filename', 'generate-filename.js', ['--date', o.date, '--title', c.vars['タイトル'], '--output-dir', work]);
    if (gf.rc !== 0) throw new Stop(`generate-filename.js ${why(gf)}`, 'generate-filename');
    let meta;
    try { meta = JSON.parse(gf.out); } catch (_) { throw new Stop('generate-filename.js の標準出力の JSON が読めない', 'generate-filename'); }
    S.filename = meta.filename;
    S.chars.title = meta.titleLength ?? null;
    const file = path.join(work, meta.filename);
    if (path.resolve(meta.fullPath) !== file) throw new Stop(`generate-filename.js の fullPath が作業フォルダの外: ${meta.fullPath}`, 'generate-filename');
    S.files.work_file = file;

    // 手で直した作業ファイルを黙って消さない
    if (fs.existsSync(file) && !o.overwrite) {
      const known = prev && prev.files && prev.files.work_file === file && prev.work_file_sha256;
      if (!known || known !== sha256(file)) {
        throw new Stop(`作業ファイルが既にあり、前回の ${SUMMARY_NAME} に残した sha256 と違う（手で直した版を消さないため止めた。消してよければ --overwrite）: ${file}`, 'guard');
      }
    }

    // 3. 変数の欠け
    const ej = runStage(ctx, 'expand-template-json', 'expand-template.js', ['--template', TEMPLATE, '--vars-file', S.files.vars, '--json']);
    S.files.expand_meta = path.join(work, 'expand-meta.json');
    fs.writeFileSync(S.files.expand_meta, ej.out);
    if (ej.rc !== 0) throw new Stop(`expand-template.js --json ${why(ej)}`, 'expand-template-json');
    const em = readJson(S.files.expand_meta);
    if (!em || !Array.isArray(em.missingVars)) throw new Stop('expand-meta.json に missingVars が無い', 'expand-template-json');
    if (em.missingVars.length) throw new Stop(`missingVars が空でない: ${em.missingVars.join(', ')}`, 'expand-template-json');

    // 4. 展開
    const eo = runStage(ctx, 'expand-template', 'expand-template.js', ['--template', TEMPLATE, '--vars-file', S.files.vars, '--output', file]);
    if (eo.rc !== 0 || !fs.existsSync(file)) throw new Stop(`expand-template.js --output ${why(eo)}`, 'expand-template');

    // 5. 投稿9・アイデアコンパス
    let text = fs.readFileSync(file, 'utf8');
    text = insertIc(text, c.ic);
    if (!o.longOnly) text = insertPost9(text, c.post9);
    fs.writeFileSync(file, text);
    ctx.stages.push({ name: 'insert', script: '(assemble.js)', args: [], rc: 0, signal: null, error: null, ms: 0, stdout: null, stderr: null });

    // 6. 長文Bを作る・短文の詰まった行を割る
    S.files.format_blocks_report = path.join(ctx.logs, 'format-blocks.txt');
    const fb = runStage(ctx, 'format-blocks', 'format-blocks.js', ['--file', file, '--out', S.files.format_blocks_report]);
    if (fb.rc !== 0) throw new Stop(`format-blocks.js ${why(fb)}`, 'format-blocks');

    // 7. 見出し（rc 1 は xl-check の headings でも出るので先へ進む）
    const vh = runStage(ctx, 'validate-headings', 'validate-headings.js', ['--file', file, '--strict-h2-count']);
    if (vh.rc !== 0 && vh.rc !== 1) throw new Stop(`validate-headings.js ${why(vh)}`, 'validate-headings');
    if (vh.rc === 1) S.notes.push('validate-headings.js が rc 1（違反あり。中身は assemble-logs の stdout）');

    // 8. 仕上げ検査
    S.files.xl_check = path.join(work, 'xl-check.json');
    const xl = runStage(ctx, 'xl-check', 'xl-check.js', ['--file', file, '--out', S.files.xl_check, ...(o.longOnly ? ['--long-only'] : []), ...crosslinksArgs(work)], XL_TIMEOUT_MS);
    const xj = readJson(S.files.xl_check);
    if (xj) {
      S.xl_check = { rc: xj.rc, verdict: xj.verdict, failed: xj.failed || [], errors: xj.errors || [], highlights: xj.highlights || null, work_dir: xj.work_dir || null };
      const h = xj.highlights || {};
      S.chars.a = h.a_chars ?? null;
      S.chars.b = h.b_chars ?? null;
      S.chars.post9 = h.post9_chars ?? null;
    }
    if (xl.rc === 0 || xl.rc === 1) {
      if (!xj || xj.rc !== xl.rc) throw new Stop(`xl-check.json が読めない、または rc が終了コード ${xl.rc} と食い違う`, 'xl-check');
      S.rc = xl.rc;
      // 9. 見直しの brief に渡す値（書けなくても rc は変えない）
      try {
        writeBriefVarsRv(work, xj, S.brief_vars_rv);
      } catch (e) {
        S.brief_vars_rv.written = false;
        S.brief_vars_rv.reason = `書けなかった: ${e && e.message || e}`;
      }
    } else {
      throw new Stop(`xl-check.js ${why(xl)}`, 'xl-check');
    }
  } catch (e) {
    if (!(e instanceof Stop)) throw e;
    S.rc = 2;
    S.reason = e.reason;
    S.stopped_at = e.stage;
    S.brief_vars_rv.reason = `${e.stage || '途中'} の段で止めたので書かなかった（xl-check の rc が 0 か 1 の回だけ書く）`;
  }
  S.verdict = S.rc === 0 ? 'pass' : S.rc === 1 ? 'fail' : 'error';
  if (S.files.work_file && fs.existsSync(S.files.work_file) && S.stopped_at !== 'guard') {
    S.work_file_sha256 = sha256(S.files.work_file);
    S.chars.file = [...fs.readFileSync(S.files.work_file, 'utf8')].length;
  } else if (S.stopped_at === 'guard' && prev) {
    // 止めた回は前回の記録を引き継ぐ（手で直した版の sha256 で上書きしない）
    S.work_file_sha256 = prev.work_file_sha256 || null;
  }
  S.finished_at = new Date().toISOString();
  return S;
}

function writeSummary(S, outOpt) {
  const json = JSON.stringify(S, null, 2) + '\n';
  if (fs.existsSync(S.work)) fs.writeFileSync(S.files.summary, json);
  if (outOpt) {
    const p = path.resolve(outOpt);
    if (p !== S.files.summary) { fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, json); }
  }
}

function mainAssemble(argv) {
  const o = parseArgs(argv);
  if (o.help) { process.stdout.write(USAGE + '\n'); return 0; }
  const bail = (reason) => { process.stdout.write(`assemble rc=2 止めた: ${reason}\n`); return 2; };
  if (o.bad.length) return bail(`知らない引数 ${o.bad.join(' ')}（${USAGE}）`);
  if (!o.work) return bail(`--work が要る（${USAGE}）`);
  if (!o.date) return bail(`--date が要る（${USAGE}）`);
  const work = path.resolve(o.work);
  if (!fs.existsSync(work) || !fs.statSync(work).isDirectory()) return bail(`作業フォルダが無い: ${work}`);
  const vault = xlp.findVaultRoot(fs.realpathSync(work));
  if (vault) return bail(`作業フォルダが Obsidian のボルトの中（${vault}）。os.tmpdir() の下などボルトの外にする`);
  if (o.out) {
    if (/\.md$/i.test(o.out)) return bail('--out に .md は使わない（Obsidian の同期が消す）');
    if (!isInside(work, path.resolve(o.out))) return bail(`--out は作業フォルダの中にする: ${path.resolve(o.out)}`);
  }
  const S = assemble({ ...o, work });
  writeSummary(S, o.out);
  const head = S.rc === 0 ? '合格' : S.rc === 1 ? '組み立てた・xl-check 不合格' : `止めた（${S.stopped_at}）: ${S.reason}`;
  process.stdout.write(
    `assemble rc=${S.rc} ${head}` +
    ` | stages ${S.stages.map((s) => `${s.name}=${s.rc}`).join(' ')}` +
    ` | A${S.chars.a ?? '?'}字 B${S.chars.b ?? '?'}字 投稿9 ${o.longOnly ? '対象外' : `${S.chars.post9 ?? '?'}字`}` +
    ` | ${o.out ? path.resolve(o.out) : S.files.summary}\n`,
  );
  return S.rc;
}

// ---------------------------------------------------------------- selftest（os.tmpdir() の一時フォルダだけを使う）
// 賛否・問いかけ短文の試しの入力（verify-longpost の Q1〜Q11 と check-debate.js の W1〜W6 を通る形）
const FIX_DEBATE = [
  ['言い切り型', '組み立ては、1回で回すのが一番です。\n途中で手を入れると、かえって遅くなる。'],
  ['二択型', '新しく投稿を作るとき、\n先に形を作る派？中身から書く派？'],
  ['経験を聞く型', '試しの投稿で、組み立てを何度も回しました。\nみなさんは、どこでつまずきましたか？'],
  ['突っ込み待ち型', '手で直すより、作り直す方が早いです。\n直した所を探す時間がもったいないと思っています。'],
  ['一言募集型', '一番時間がかかっている所を、\n一言で言うと？'],
].map(([type, body], i) => `## 問い${i + 1}｜${type}\n\n\`\`\`\n${body}\n\`\`\``).join('\n\n') + '\n';
const FIX_WHY = [
  '問い1 賛成: 一度に回せば、抜けた所がすぐ分かる / 反対: 途中で見ないと、最後に全部やり直しになる',
  '問い2 答えA: 先に見出しを並べてから書き始める / 答えB: 書きたい所から書いて、後で並べる',
  '問い3 答えA: 区切りの行を書き忘れて止まった / 答えB: 番号が飛んでいて読み込めなかった',
  '問い4 賛成: 探すより作り直す方が、抜けが残らない / 反対: 作り直すと、良かった所まで消えてしまう',
  '問い5 答えA: 見出しを決める所 / 答えB: 最後の見直し',
].join('\n') + '\n';

function fixture(dir, { dropADelim = false, debate = FIX_DEBATE, why = FIX_WHY } = {}) {
  fs.mkdirSync(dir, { recursive: true });
  const title = '組み立てを1回で回すための試しの投稿';
  const h2 = ['一つ目の見出しをここに置いて試します', '二つ目の見出しをここに置いて試します', '三つ目の見出しをここに置いて試します'];
  const longA = [
    `# ${title}`, '',
    '書き出しの一文です。', '試しのために置いています。', '',
    ...h2.flatMap((h, i) => [`## ${h}`, '', `${i + 1}つ目の節の一文目です。`, '二文目をここに置きます。', '三文目で節を閉じます。', '']),
  ].join('\n');
  fs.writeFileSync(path.join(dir, F.longA), [
    '=== タイトル ===', title, '',
    '=== キャッチコピー ===', '- 一つ目の案です。', '- 二つ目の案です。', '- 三つ目の案です。', '',
    ...(dropADelim ? [] : ['=== 長文A ===']), longA,
    '=== 見出しの点検 ===', '試しの書き残しです。', '',
  ].join('\n'));
  const post = (n, name) => [`## 投稿${n}｜${name}`, `**テーマ**: 試しの${n}本目`, '', '```', `投稿${n}の一行目です。`, '二行目です。', '', '三行目で閉じます。', '```'].join('\n');
  const group = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => post(a + i, `試し型${a + i}`)).join('\n\n---\n\n');
  fs.writeFileSync(path.join(dir, 'posts-1-4.txt'), group(1, 4) + '\n');
  fs.writeFileSync(path.join(dir, 'posts-5-8.txt'), group(5, 8) + '\n');
  fs.writeFileSync(path.join(dir, F.post9), post(9, '要約型') + '\n');
  fs.writeFileSync(path.join(dir, F.ic), 'supercharged by:: [[試しのノートA]]\nso why:: [[試しのノートB]]\n\nsupports:: [[試しのノートC]]\n');
  fs.writeFileSync(path.join(dir, F.tags), Array.from({ length: 10 }, (_, i) => `#試しのタグ${i + 1}`).join('\n') + '\n');
  fs.writeFileSync(path.join(dir, F.memo), '試しの構造化メモです。\n');
  fs.writeFileSync(path.join(dir, F.transcript), '');
  if (debate !== null) fs.writeFileSync(path.join(dir, F.debate), debate);
  if (why !== null) fs.writeFileSync(path.join(dir, F.debateWhy), why);
  return { title };
}

/** role-pack.js の makeResolver が受ける値か（文字列か数・空でない・改行なし・<…> の穴に見えない） */
const rolePackOk = (v) => (typeof v === 'string' || typeof v === 'number') && String(v).trim() !== '' && !/[\r\n]/.test(String(v)) && !/<[^<>\n]+>/.test(String(v));

function selftest(keepDir = false) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'assemble-selftest-'));
  const results = [];
  const ok = (name, cond, detail) => results.push({ name, ok: !!cond, detail });
  const DATE = '2026-01-05';
  // xl-check の check-recent-style・reach-learnings variety が読む出力先は、この一時フォルダの中に作る（本物の投稿を読まない。
  // 呼んだ側の XLP_* にも左右されない）。投稿は下の「前の投稿」を1本だけ置く
  const xOut = path.join(root, 'x-out');
  fs.mkdirSync(xOut, { recursive: true });
  const ENV = { ...process.env, XLP_OUTPUT_DIR: xOut, XLP_VAULT_ROOT: '', XLP_NETA_FILE: '', XLP_LOG_FILE: '' };
  const call = (work, extra = []) => {
    const r = spawnSync(process.execPath, [__filename, '--work', work, '--date', DATE, ...extra], { encoding: 'utf8', timeout: XL_TIMEOUT_MS + 60000, env: ENV });
    return { rc: r.status, out: r.stdout || '', summary: readJson(path.join(work, SUMMARY_NAME)) };
  };
  try {
    // 前の投稿: 1回組み立てた作業ファイルを、1日前の日付の名前で出力先へ置く（この回は投稿が無いので check-recent-style が回らず rc 2 でよい）
    const seed = path.join(root, 'seed');
    fixture(seed);
    const rs = call(seed);
    const seedWf = rs.summary && rs.summary.files && rs.summary.files.work_file;
    ok('前の投稿にする作業ファイルができる', seedWf && fs.existsSync(seedWf), `rc=${rs.rc} ${rs.summary && rs.summary.reason}`);
    if (seedWf && fs.existsSync(seedWf)) fs.copyFileSync(seedWf, path.join(xOut, 'X長文投稿-prompt作成 - 2026-01-04_試しの前の投稿.md'));

    // 区切りが欠けたら 2（ファイルは作らない）
    const a = path.join(root, 'missing-delim');
    fixture(a, { dropADelim: true });
    const ra = call(a);
    const mdA = fs.readdirSync(a).filter((n) => n.endsWith('.md'));
    ok('区切り「=== 長文A ===」が欠けたら rc 2', ra.rc === 2, `rc=${ra.rc}`);
    ok('rc 2 の理由に長文Aの区切りが出る', ra.summary && /長文A/.test(ra.summary.reason || ''), ra.summary && ra.summary.reason);
    ok('rc 2 で止めたときは作業ファイルを作らない', mdA.length === 0, `.md=${mdA.length}`);

    // 作業フォルダがボルトの中（XLP_VAULT_ROOT の下。.obsidian は無い）なら 2 で、作業ファイルを作らない
    const vRoot = path.join(root, 'vault-root');
    const inV = path.join(vRoot, 'work');
    fixture(inV);
    const rvV = spawnSync(process.execPath, [__filename, '--work', inV, '--date', DATE], { encoding: 'utf8', timeout: 60000, env: { ...ENV, XLP_VAULT_ROOT: vRoot } });
    ok('作業フォルダが XLP_VAULT_ROOT の下なら rc 2 で、作業ファイルを作らない',
      rvV.status === 2 && /ボルトの中/.test(rvV.stdout || '') && fs.readdirSync(inV).filter((n) => n.endsWith('.md')).length === 0, `rc=${rvV.status} ${rvV.stdout}`);

    // ふつうに回すと 0 か 1
    const b = path.join(root, 'normal');
    const { title } = fixture(b);
    const rb = call(b);
    const sb = rb.summary;
    ok('ふつうに回すと rc 0 か 1', rb.rc === 0 || rb.rc === 1, `rc=${rb.rc} ${sb && sb.reason ? sb.reason : ''}`);
    const wf = sb && sb.files && sb.files.work_file;
    const text = wf && fs.existsSync(wf) ? fs.readFileSync(wf, 'utf8') : '';
    const parts = text ? extractParts(text) : null;
    ok('作業ファイルが作業フォルダの中にできる', wf && path.dirname(wf) === b && text.length > 0, wf);
    ok('投稿が9本入る（投稿9は投稿8の後）', parts && parts.shorts.length === 9 && /## 投稿8｜[\s\S]*\n---\n\n## 投稿9｜/.test(text), parts && parts.shorts.length);
    ok('長文Bが長文Aから作られている', parts && parts.longB.startsWith(title) && parts.longB.includes('【一つ目の見出しをここに置いて試します】'));
    ok('アイデアコンパスが「# Idea Compass」の下に入る', /# Idea Compass\n\nsupercharged by:: \[\[試しのノートA\]\]\nso why:: \[\[試しのノートB\]\]\n\nsupports:: \[\[試しのノートC\]\]\n\n# Next Action/.test(text));
    const iLong = text.indexOf('\n# 投稿文（長文）\n');
    const iDeb = text.indexOf(`\n${DEBATE.DEBATE_SEC}\n\n## 問い1｜言い切り型\n`);
    const iTitle = text.indexOf('\n# タイトル\n');
    ok('賛否・問いかけ短文の節が「# 投稿文（長文）」の後・「# タイトル」の前に入り、問いが5本読める',
      iLong >= 0 && iDeb > iLong && iTitle > iDeb && parts && parts.debate.length === 5 && parts.debate[4] === '一番時間がかかっている所を、\n一言で言うと？', `長文 ${iLong} 賛否 ${iDeb} タイトル ${iTitle} 本数 ${parts && parts.debate.length}`);
    ok('debate-why.txt の中身はファイルに入らない', !text.includes('問い1 賛成:') && !text.includes('最後の見直し'));
    ok('見出しの点検はファイルに入らずまとめに写る', !text.includes('試しの書き残しです。') && sb && sb.heading_check_note === '試しの書き残しです。');
    ok('まとめに各段の rc が残る', sb && ['check-debate', 'generate-filename', 'expand-template-json', 'expand-template', 'format-blocks', 'validate-headings', 'xl-check'].every((n) => sb.stages.some((s) => s.name === n && typeof s.rc === 'number')));
    ok('段7の validate-headings は xl-check の headings と同じ --strict-h2-count で回す', sb && sb.stages.some((s) => s.name === 'validate-headings' && Array.isArray(s.args) && s.args.includes('--strict-h2-count')), sb && sb.stages.filter((s) => s.name === 'validate-headings').map((s) => s.args));

    // xl-check.json の values_line（xl-check.js の冒頭の書式）
    const xjb = readJson(path.join(b, 'xl-check.json'));
    const vl = xjb && xjb.values_line;
    const hb = (xjb && xjb.highlights) || {};
    ok('xl-check.json に1行の values_line があり、rc・長文A・投稿9 が highlights と合う',
      typeof vl === 'string' && !/[\r\n<>]/.test(vl) && vl.startsWith(`rc=${xjb.rc}（`) && vl.includes(`長文A ${hb.a_chars}字`) && vl.includes(`投稿9 ${hb.post9_chars}字`) && /投稿1〜8 1=\d+字/.test(vl), vl);
    ok('values_line の最後に賛否短文の字数（verify の Q5）があり、highlights.debate_chars と合う（5本とも範囲内）',
      typeof vl === 'string' && /^1=\d+字・2=\d+字・3=\d+字・4=\d+字・5=\d+字$/.test(hb.debate_chars || '') && vl.endsWith(`、賛否短文 ${hb.debate_chars}`), `${hb.debate_chars} | ${vl}`);

    // brief-vars.json が無い回は brief-vars-rv.json を書かず、理由をまとめに残す（rc は上で 0 か 1）
    const bvr = path.join(b, BRIEF_VARS_RV);
    ok('brief-vars.json が無い回は brief-vars-rv.json を書かず、まとめに理由が残る',
      sb && sb.brief_vars_rv && sb.brief_vars_rv.written === false && /brief-vars\.json/.test(sb.brief_vars_rv.reason || '') && !fs.existsSync(bvr), sb && JSON.stringify(sb.brief_vars_rv));

    // brief-vars.json を置いてもう一度回す（作業ファイルは前回のまま。sha256 が合うので上書きしてよい回）
    const bvIn = { work: b, date: DATE, note: '試しの値' };
    fs.writeFileSync(path.join(b, BRIEF_VARS), JSON.stringify(bvIn, null, 2) + '\n');
    const rb2 = call(b);
    const sb2 = rb2.summary;
    const rv = readJson(bvr);
    const xjb2 = readJson(path.join(b, 'xl-check.json'));
    ok('brief-vars.json があっても rc は変わらず、brief-vars-rv.json を書く', rb2.rc === rb.rc && rv && sb2 && sb2.brief_vars_rv.written === true, `rc=${rb2.rc}（前 ${rb.rc}） ${sb2 && JSON.stringify(sb2.brief_vars_rv)}`);
    ok('brief-vars-rv.json は brief-vars.json のキーを全部写し、足すのは xl_values の1つだけ',
      rv && Object.keys(bvIn).every((k) => rv[k] === bvIn[k]) && JSON.stringify(Object.keys(rv)) === JSON.stringify([...Object.keys(bvIn), 'xl_values']), rv && Object.keys(rv).join(','));
    ok('brief-vars-rv.json の値は role-pack の vars が受ける形（文字列か数・空でない・改行と <…> なし）', rv && Object.values(rv).every(rolePackOk), rv && JSON.stringify(rv));
    ok('brief-vars-rv.json の xl_values が xl-check.json の values_line と同じ', rv && xjb2 && rv.xl_values === xjb2.values_line, rv && rv.xl_values);
    const line53 = rv ? `わかっている値（段5+6の xl-check。測り直さない）: ${rv.xl_values}` : '';
    ok('fast-path §5.3 の「わかっている値」の行に入れて読める（不明が無く、rc・長文A・投稿9・投稿1〜8 の字数を含む）',
      rv && !line53.includes('不明') && /: rc=[01]（/.test(line53) && /長文A \d+字/.test(line53) && /投稿9 \d+字/.test(line53) && /投稿1〜8 1=\d+字/.test(line53) && /賛否短文 1=\d+字/.test(line53), line53);

    // 手で直した作業ファイルは上書きしない
    if (wf && fs.existsSync(wf)) {
      const rvBefore = fs.existsSync(bvr) ? fs.readFileSync(bvr, 'utf8') : null;
      fs.appendFileSync(wf, '手で足した行\n');
      const rc2 = call(b);
      ok('手で直した作業ファイルがあると rc 2 で止まり、上書きしない', rc2.rc === 2 && fs.readFileSync(wf, 'utf8').endsWith('手で足した行\n'), `rc=${rc2.rc}`);
      const br2 = rc2.summary && rc2.summary.brief_vars_rv;
      ok('止めた回は brief-vars-rv.json を書き換えず、前の回の分が残っていることをまとめに書く',
        br2 && br2.written === false && br2.left_from_before === true && rvBefore !== null && fs.readFileSync(bvr, 'utf8') === rvBefore, br2 && JSON.stringify(br2));
    } else {
      ok('手で直した作業ファイルがあると rc 2 で止まり、上書きしない', false, '作業ファイルが無いので試せない');
    }

    // 作業フォルダに crosslinks.json がある回だけ、xl-check が動画と問い合わせの案内も見る
    ok('crosslinks.json が無い回の xl-check は7本のまま（values_line にも案内の値が無い）', xjb && xjb.checks.length === 7 && !('crosslinks' in xjb.highlights) && !xjb.values_line.includes('check-crosslinks'), xjb && xjb.values_line);
    if (wf && fs.existsSync(wf)) {
      const V = 'https://youtu.be/abcDEF12345?openExternalBrowser=1';
      const Q = 'https://example.com/contact/';
      const L = (video) => ({ schema: 'x-longpost-crosslinks-links/1', enabled: true, video, contact: { url: Q, reason: null } });
      const d = path.join(root, 'links');
      fixture(d);
      const lf = path.join(d, 'crosslinks.json');
      fs.writeFileSync(lf, JSON.stringify(L({ url: V, reason: null })));
      const rd = call(d);
      const xd = readJson(path.join(d, 'xl-check.json'));
      ok('crosslinks.json がある回は、案内の無い投稿を不合格にして場所を書く', rd.rc !== 0 && xd && xd.failed.includes('crosslinks') && xd.checks.at(-1).items.length === 5 && /check-crosslinks FAIL 5件/.test(xd.values_line), `rc=${rd.rc} ${xd && xd.values_line}`);
      const none = path.join(root, 'links-none.json');
      fs.writeFileSync(none, JSON.stringify({ ...L({ url: null, reason: '文字起こしに無い' }), contact: { url: null, reason: '設定に無い', off: true } }));
      const outN = path.join(root, 'xl-none.json');
      const rn = spawnSync(process.execPath, [path.join(HERE, 'xl-check.js'), '--file', wf, '--crosslinks', none, '--out', outN], { encoding: 'utf8', timeout: XL_TIMEOUT_MS, env: ENV });
      const xn = readJson(outN);
      const cn = xn && xn.checks.at(-1);
      ok('URL の無い回は案内の検査を「省いた」にし、7本の判定を変えない', xn && xn.rc === xjb.rc && rn.status === xn.rc && cn.name === 'crosslinks' && cn.status === 'skip' && cn.notes.some((x) => x.includes('文字起こしに無い')) && xn.values_line.endsWith('check-crosslinks 省いた'), cn && JSON.stringify(cn));
      const rm = spawnSync(process.execPath, [path.join(HERE, 'xl-check.js'), '--file', wf, '--crosslinks', path.join(root, 'nai.json')], { encoding: 'utf8', timeout: 60000, env: ENV });
      ok('--crosslinks のファイルが無ければ rc 2（黙って飛ばさない）', rm.status === 2 && /--crosslinks のファイルが無い/.test(rm.stdout), rm.stdout);
    }

    // --long-only の回の brief-vars-rv.json
    const c = path.join(root, 'long-only');
    fixture(c);
    fs.writeFileSync(path.join(c, BRIEF_VARS), JSON.stringify({ work: c, date: DATE }, null, 2) + '\n');
    const rcL = call(c, ['--long-only']);
    const rvL = readJson(path.join(c, BRIEF_VARS_RV));
    const xjL = readJson(path.join(c, 'xl-check.json'));
    ok('--long-only の回も rc 0 か 1 で brief-vars-rv.json を書く', (rcL.rc === 0 || rcL.rc === 1) && rvL && rcL.summary && rcL.summary.brief_vars_rv.written === true, `rc=${rcL.rc} ${rcL.summary && rcL.summary.reason}`);
    ok('--long-only の回の xl_values は「長文だけの回（投稿9・投稿1〜8 の値なし）」を含み、改行と <…> が無い（足すキーは xl_values だけ）',
      rvL && typeof rvL.xl_values === 'string' && rvL.xl_values.includes('長文だけの回（投稿9・投稿1〜8 の値なし）') && /長文A \d+字/.test(rvL.xl_values) &&
      !/[\r\n]/.test(rvL.xl_values) && !/<[^<>\n]+>/.test(rvL.xl_values) && JSON.stringify(Object.keys(rvL)) === '["work","date","xl_values"]' && Object.values(rvL).every(rolePackOk), rvL && JSON.stringify(rvL));
    ok('--long-only の回の values_line は短文の値を書かない',
      xjL && typeof xjL.values_line === 'string' && xjL.values_line.includes('長文だけの回') && !/投稿9 (\d|不明)|投稿1〜8 (\d|不明)/.test(xjL.values_line) && rvL && rvL.xl_values === xjL.values_line, xjL && xjL.values_line);
    const wfL = rcL.summary && rcL.summary.files && rcL.summary.files.work_file;
    const pL = wfL && fs.existsSync(wfL) ? extractParts(fs.readFileSync(wfL, 'utf8')) : null;
    ok('--long-only の回も賛否・問いかけ短文の節を作り、values_line に賛否短文の字数がある',
      pL && pL.debate.length === 5 && pL.shorts.length === 0 && xjL && /、賛否短文 1=\d+字・/.test(xjL.values_line), `${pL && pL.debate.length} | ${xjL && xjL.values_line}`);

    // 賛否・問いかけ短文の入力が悪いと 2 で止め、作業ファイルを作らない
    const badCase = (name, opts, stage, re) => {
      const d = path.join(root, name);
      fixture(d, opts);
      const r = call(d);
      const md = fs.readdirSync(d).filter((n) => n.endsWith('.md'));
      ok(`${name}: rc 2・${stage} の段で止まり、理由に ${re} が出て、作業ファイルを作らない`,
        r.rc === 2 && r.summary && r.summary.stopped_at === stage && re.test(r.summary.reason || '') && md.length === 0,
        `rc=${r.rc} ${r.summary && r.summary.stopped_at} ${r.summary && r.summary.reason} .md=${md.length}`);
    };
    badCase('debate-missing', { debate: null }, 'inputs', /debate\.txt/);
    badCase('debate-why-missing', { why: null }, 'inputs', /debate-why\.txt/);
    badCase('debate-order', { debate: FIX_DEBATE.replace('## 問い2｜二択型', '## 問い2｜一言募集型') }, 'inputs', /2番目の見出し/);
    badCase('debate-four', { debate: FIX_DEBATE.split('\n\n## 問い5｜')[0] + '\n' }, 'inputs', /見出しが4個/);
    badCase('debate-lang', { debate: FIX_DEBATE.replace('```\n組み立ては', '```text\n組み立ては') }, 'inputs', /言語名「text」/);
    badCase('debate-why-w5', { why: FIX_WHY.replace('反対: 途中で見ないと、最後に全部やり直しになる', '反対: 特にない') }, 'check-debate', /W5-/);
    badCase('debate-why-order', { why: FIX_WHY.split('\n').filter(Boolean).reverse().join('\n') + '\n' }, 'check-debate', /W1-/);

    // values_line の作り方（xl-check.js の valuesOf・oneLine）を作り物の値で
    const XL = require('./xl-check.js');
    const vt = ['PASS S3-1文字数: 198字 (180-220)', 'FAIL S3-2文字数: 226字 (180-220)', 'PASS S3-9文字数: 452字 (400-499)'].join('\n');
    const sum = { rc: 2, long_only: false, errors: ['verify'], failed: ['crs'],
      highlights: { verify_fail: null, crs_fail: 1, crs_warn: 2, crs_v3_warn: 0, variety_warn: 0, a_chars: 2104, post9_chars: 452, post9_in_range: true } };
    const vv = XL.valuesOf(sum, vt);
    const expect = 'rc=2（回せなかった: verify-longpost／不合格: check-recent-style）、verify-longpost FAIL 不明、check-recent-style FAIL 1件・WARN 2件（うちV3 0件）、' +
      'variety WARN 0件、長文A 2104字、投稿9 452字、投稿1〜8 1=198字・2=226字（範囲外）・3=不明・4=不明・5=不明・6=不明・7=不明・8=不明、賛否短文 不明';
    ok('valuesOf: 回せなかった・不合格を両方書き、範囲外を添え、読めない値は「不明」', vv.line === expect && vv.posts_chars === expect.split('投稿1〜8 ')[1].split('、')[0] && vv.debate_chars === null, vv.line);
    ok('valuesOf: 投稿1〜8 が1つも読めなければ「不明」', XL.valuesOf({ ...sum, rc: 0, errors: [], failed: [] }, null).line.endsWith('投稿1〜8 不明、賛否短文 不明'));
    ok('valuesOf: 賛否の節が無いファイル（INFO Q0）は「賛否短文 節なし」、Q5 が範囲外なら「（範囲外）」をそのまま写す',
      XL.valuesOf(sum, vt + '\nINFO Q0-賛否の節: 節なし').line.endsWith('、賛否短文 節なし')
      && XL.valuesOf(sum, vt + '\nFAIL Q5-20〜90字: 1=47字・2=95字（範囲外）・3=48字・4=46字・5=27字 (20-90)').line.endsWith('、賛否短文 1=47字・2=95字（範囲外）・3=48字・4=46字・5=27字'));
    ok('oneLine: 改行を空白に、< > を〈 〉にする', XL.oneLine('一行目\n<穴>') === '一行目 〈穴〉');
    const bailOut = path.join(root, 'xl-bail.json');
    const rBail = spawnSync(process.execPath, [path.join(HERE, 'xl-check.js'), '--bogus', '--out', bailOut], { encoding: 'utf8', timeout: 60000 });
    const jBail = readJson(bailOut);
    ok('xl-check: 引数の誤りで止まっても rc 2 のままで、values_line は「rc=2（回せなかった: …）」の1行',
      rBail.status === 2 && jBail && jBail.rc === 2 && /^rc=2（回せなかった: 知らない引数 --bogus/.test(jBail.values_line || '') && !/[\r\n<>]/.test(jBail.values_line), jBail && jBail.values_line);
  } catch (e) {
    ok('selftest が最後まで回る', false, String(e && e.stack || e));
  }
  const failed = results.filter((r) => !r.ok);
  const report = path.join(root, 'selftest.json');
  fs.writeFileSync(report, JSON.stringify({ tool: 'assemble selftest', root, passed: results.length - failed.length, total: results.length, results }, null, 2) + '\n');
  // 通ったら一時フォルダを消す。落ちたら中身を見られるように残す（--keep なら通っても残す）
  const keep = failed.length > 0 || keepDir;
  if (!keep) fs.rmSync(root, { recursive: true, force: true });
  process.stdout.write(`assemble selftest ${failed.length ? 'FAIL' : 'PASS'} ${results.length - failed.length}/${results.length} | ${keep ? report : '一時フォルダは消した（残すなら selftest --keep）'}\n`);
  for (const f of failed) process.stdout.write(`FAIL ${f.name}: ${f.detail ?? ''}\n`);
  return failed.length ? 1 : 0;
}

if (require.main === module) {
  try {
    process.exitCode = process.argv[2] === 'selftest' ? selftest(process.argv.includes('--keep')) : mainAssemble(process.argv);
  } catch (e) {
    process.stdout.write(`assemble rc=2 想定外のエラー: ${e && e.stack || e}\n`);
    process.exitCode = 2;
  }
}

module.exports = { parseLongA, trimEdges, insertIc, insertPost9, postNumbers };
