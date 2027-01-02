#!/usr/bin/env node
'use strict';
/**
 * prep.js — 長文投稿+8投稿の回（skills/run-x-longpost-create/references/fast-path.md §1 の順番で回す回）の段1と段2で、主が手で行っていたつなぎを
 *   1つのコマンドで順に回し、結果を1つの JSON（prep.json）にまとめる。主が style-report.txt と reach-brief.txt を
 *   Read しなくても、段2と段3の最初に立てる役の brief がそろうようにする
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/prep.js --transcript <文字起こしのファイル> [--work <作業フォルダ>] [--date <YYYY-MM-DD>] [--long-only]
 *        [--out <prep.json>] [--overwrite] [--neta-file <00ネタ>] [--x-dir <X>] [--no-collect] [--skill-dir <プラグインのフォルダ>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/prep.js --no-transcript [同じ任意の引数]   文字起こしが無い回（transcript.txt を空のファイルで置く）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/prep.js selftest [--keep]                  os.tmpdir() の下に偽のプラグインのフォルダ（子の代わりに決まった出力を
 *                                                           返す小さな .js）を作り、その中だけで確かめる
 *
 * 引数と既定値:
 *   --transcript <path>  文字起こしのファイル。中身を1バイトも変えずに <work>/transcript.txt へ写す。無い・読めないと 2
 *   --no-transcript      文字起こしが無い回（主が決めて渡す）。<work>/transcript.txt を空のファイルで置く。
 *                        --transcript と一緒には使えない。どちらも無いと 2
 *   --work <dir>         作業フォルダ。無ければ作る。省くと os.tmpdir()/xlp-work-<作成日>-XXXXXX を新しく作る（fast-path §1 段1
 *                        「作業フォルダをボルトの外（os.tmpdir() の下など）に作り」）。ボルトの中（lib/xlp-paths.js の findVaultRoot:
 *                        XLP_VAULT_ROOT の下か、上のどこかに .obsidian がある）・プラグインのフォルダの中・名前が .md のときは 2
 *   --date <YYYY-MM-DD>  作成日を渡す（calculate-next-date.js を回さない）。既定は calculate-next-date.js の nextDate
 *   --long-only          長文だけの回（主が決めて渡す。prep は決めない）。段3のテーマ割り（themes）の brief を作らない
 *                        （fast-path §1 の注「長文だけの回: …段3のテーマ割りと投稿1〜8…を省き」。style の brief は作る。
 *                        §5.7 の雛形が「長文だけの回も短文用を書く」としている。段3の賛否・問いかけ短文（debate）の brief も作る。
 *                        問い1〜5 は長文だけの回も作るため。references/debate-post-formats.md §1）
 *   --out <path>         prep.json の置き場。既定は <work>/prep.json。作業フォルダの中だけ・.md は不可（--work と一緒に使う）
 *   --overwrite          作業フォルダに前の回の prep の出力（下の「書くもの」の名前）があっても上書きする。無ければ 2 で止める
 *                        （前の回の times.txt を黙って消さないため）。上書きの回は、子が書く style-report.txt・reach-brief.txt・
 *                        brief-<役>.txt とその .result.json を、子を回す前に消す（止まった子の古い出力を新しい物と取り違えないため）
 *   --neta-file <path>   calculate-next-date.js に渡す 00ネタ。--x-dir を渡したときの既定は
 *                        <x-dir>/X長文投稿-prompt作成 - 0000-00-00_ネタ - プロンプト作りで大事なこと.md。渡さないときは lib/xlp-paths.js の
 *                        netaFile（XLP_NETA_FILE、未設定なら ${XLP_VAULT_ROOT}/05_Project/X/ の同じ名前。place.js の既定と同じ）。
 *                        決まらないときは何も書かず 2。--date のときは解かない
 *   --x-dir <dir>        投稿の置き場（既定は lib/xlp-paths.js の outputDir: ${XLP_OUTPUT_DIR}、未設定なら
 *                        ${XLP_VAULT_ROOT}/05_Project/X。ほかのスクリプトの既定と同じ。どちらも無く決まらないときは何も書かず 2）。
 *                        渡したときだけ、extract と brief に
 *                        --dir <x-dir> で渡す（渡さないときは fast-path §1 段2 のコマンドと1字も違わない引数で回す）
 *   --no-collect         extract-recent-style.js に --no-collect を渡す（台帳を集めない。試すときに <出力先>/_style に書かないため。
 *                        本番の回は付けない）
 *   --skill-dir <dir>    子のスクリプト（<dir>/scripts/*.js）を探すプラグインのフォルダ。既定は lib/xlp-paths.js の PLUGIN_ROOT
 *                        （このファイルの1つ上。selftest が偽のフォルダを指す）
 *
 * 判定は持たない。既存のスクリプトを今のまま呼び、出力を見出しで逐語に切り出してつなぐだけ。呼ばれる側には手を入れない。順番:
 *   段1  calculate-next-date.js --neta-file <00ネタ>（--date のときは回さない）→ 作業フォルダを用意 → transcript.txt を置く
 *        → times.txt に「段1 HH:MM」（fast-path §4 の形。時刻は prep を回し始めた時刻）
 *   段2  times.txt に「段2 HH:MM」を足す → 次の2本を同時に回す
 *          extract-recent-style.js --exclude-date <作成日> --report <work>/style-report.txt [--dir <x-dir>] [--no-collect]
 *          reach-learnings.js brief --out <work>/reach-brief.txt [--dir <x-dir>]
 *        → materials.txt → brief-vars.json → 次の brief を同時に回す
 *          role-pack.js brief --role <役> --vars <work>/brief-vars.json --out <work>/brief-<役>.txt
 *          役は memo・style（段2で立てる役）と long-a・themes・debate（段3の最初に立てる役。--long-only は themes を作らない）
 *   最初に止めた段より後の段は回さない（同時に回した2本はどちらも最後まで回し、両方の rc を prep.json に残す）。
 *   prep の後に主がすること（構造化メモが届いた後の apply-review.js quotes、段3からの段）は回さない
 *
 * materials.txt（fast-path §1 段1・段2「materials.txt（【書き手へ渡す材料】と、brief の前置きと3節）」。12-03 の回に主が手で作った形と同じ）:
 *   1. style-report.txt の先頭から「---- ここから下は書き手に渡さない（確かめ用） ----」の行の直前まで（その前の空行は落とし、
 *      最後の行の改行1つで終える）。1行目が【書き手へ渡す材料】で始まらない・【書き手へ渡す材料】で始まる行が2つ以上ある・
 *      区切りの行が1回でないときは推測せず 2
 *   2. 空行1つ
 *   3. reach-brief.txt の前置き: 先頭の行（【届け方の学び】（正本…）の見出し）から「前回の測定（」で始まる行の直前まで
 *      （その行が無い回は「自分の表現（」の直前まで）。当てる場所・優先の順・入口の行がここに入る。書き手の pack には
 *      skills/run-x-longpost-create/SKILL.md Step 1.6 が入らないので、優先の順と当てる場所を書き手が知るのはこの行だけ。先頭の行が【届け方の学び】で
 *      始まらない・「前回の測定（」が2回以上ある・「自分の表現（」より後にあるときは推測せず 2
 *   4. reach-brief.txt の「自分の表現（」「当てる（」「前回までと変える所（」で始まる見出し行それぞれから、次の見出し行の直前まで。
 *      3節目の終わりは「当てない・外した（」で始まる見出し行の直前。3節は brief の中で続いているので、つなぐとひと続きの部分文字列に
 *      なる。どの見出しも行頭で1回だけ・この順でないときは推測せず 2（見出しの形は reach-learnings.js の briefText のとおり）
 *   brief が rc 1（学びの正本が無い。skills/run-x-longpost-create/SKILL.md Step 1.6「学び無しで作り、そう報告する」）の回は、3 と 4 の代わりに次の1行を置く
 *     「【届け方の学び】この回は無し（reach-learnings brief rc=1。学びの正本が無い）」（prep が自分で足す行はこの1行だけ）
 *   5. 出力先の設定（assets/crosslinks.json か <出力先>/_style/crosslinks.json）で案内が有効な回だけ、空行1つと、その回の動画・
 *      問い合わせ先の URL（無い回は省く理由）と、直前の投稿（3本まで）の案内文。同じ中身を <作業フォルダ>/crosslinks.json にも書く（assemble・apply-review が
 *      xl-check の --crosslinks に渡す）。設定が無効な回は、5 も crosslinks.json も書かない。動画の URL を文字起こしの冒頭でなく
 *      文の中から拾った回（check-crosslinks.js の video.from が 'body'）は、拾った行を prep.json の warn に1行残す（rc は変えない）
 *   書いた後に読み直し、1 が style-report.txt の先頭と、3 と 4 がそれぞれ reach-brief.txt の部分文字列と1字も違わないことを
 *   確かめる（違えば 2）。「前回の測定（…）から変わったこと」の節と「当てない・外した」より後は入れない（読み直しでも、
 *   その2つの見出しの行が入っていないことを確かめる）
 *
 * brief-vars.json: {"work": "<作業フォルダ>", "materials": "<作業フォルダ>/materials.txt"}（fast-path §1 段2 の形のまま。キーはこの2つだけ）
 *
 * 書くもの（作業フォルダの中だけ。.md は書かない。prep が書くものは書いた後に読み直して比べ、違えば 2）:
 *   prep が書く: transcript.txt・times.txt・materials.txt・brief-vars.json・crosslinks.json（案内が有効な回だけ）・prep.json・logs/prep-NN-<名前>.stdout.txt と .stderr.txt
 *   子が書く:    style-report.txt（extract）・reach-brief.txt（brief。rc 1 の回は書かれない）・
 *                brief-<役>.txt と brief-<役>.txt.result.json と pack-<役>.txt（role-pack。pack は書き手の役だけ）
 *   作業フォルダの外に書くのは子だけ。extract-recent-style.js は既定で os.tmpdir()/xlp-style/profile-<作成日>.json を書き、
 *   --no-collect が無ければ台帳を <x-dir>/_style/ に集める（fast-path §1 段2 を手で回したときと同じ）
 *
 * 子の終了コードの扱い（place.js と同じく、判定を持つ子のほかは 0 以外をすべて 2 にする）:
 *   calculate-next-date.js   0 以外 → 2（標準出力が JSON でない・nextDate が YYYY-MM-DD でないときも 2）
 *   extract-recent-style.js  0 以外 → 2（rc 1 の「対象ファイルが見つからない」も、【書き手へ渡す材料】が作れないので止める）
 *   reach-learnings.js brief 0 = 学びあり / 1 = 学びが無い（止めずに続け、prep.json の learnings に書く）/ ほか（2・3）→ 2
 *   role-pack.js brief       0 以外 → 2（role-pack の WARN は rc 0 のまま prep.json の warn に写す）
 *
 * 終了コード: 0 = できた（brief の rc 1 も 0）
 *             2 = 引数の誤り・出力先や 00ネタが決まらない・子が 0 以外（brief の 1 を除く）・読めない・書けない・見出しが無い・2回ある・前の回の出力がある・想定外のエラー
 *             （判定を持たないので 1 は使わない）
 * 標準出力: 1行だけ。できた回は rc・作成日・作業フォルダ・学びの有無と段8の place に渡すもの・作った brief・WARN の数・prep.json のパス。
 *   止めた回は止めた段と理由（prep.json を書けた回はそのパス）。詳細は prep.json で読む
 * prep.json: 引数の誤り（段 args）で止めた回は書かない（作業フォルダに何も書かない）。それ以外は止めた回も書く。
 *   { tool, ok, rc, stopped_at, reason, started_at, finished_at, ms, argv, date, date_source, calculate, long_only, work, work_created,
 *     files, transcript, times, children: [{ name, script, args, cwd, rc, signal, error, start_ms, end_ms, ms, stdout_head, stderr_head,
 *     log_stdout, log_stderr }], style_report: { path, chars, check_lines }, learnings, materials: { path, chars, parts, verbatim_checked },
 *     brief_vars, briefs: { <役>: { stage, path, exists, rc, pack, result_json, warn } }, warn: [] }
 *   children の start_ms・end_ms は prep を回し始めてからのミリ秒（同時に回したかはここで見る）
 *   learnings: { brief_rc, status, reason, own_ids, active_ids, other_lines, place_flag, place_flag_basis }
 *     status: あり（ID がある）/ 自分の表現と当てるがどちらも無し / 学びが無い（brief rc=1）
 *     own_ids・active_ids は「自分の表現」「当てる」の節の「- 〔ID〕［」で始まる行の ID（ID の形は place.js の learn-*.txt と同じ
 *     英大文字-英大文字-数字2桁）。other_lines は、その2節にある ID の形でも「- （…）」の形でもない行
 *     place_flag は fast-path §1 段8 の文をそのまま当てたもの: brief が rc 1・2節がどちらも「- （…）」の行だけ → --no-record、
 *     ID がある → --learn-dir、ID が無く other_lines だけがある → null（WARN を出す。主が brief を見て決める）
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawn, spawnSync } = require('child_process');
const xlp = require('./lib/xlp-paths');
const { resolveLinks, materialsText, guidesBefore, LINKS_NAME } = require('./check-crosslinks.js');

const TIMEOUT_MS = 180000;
// 子のスクリプトを探すフォルダの既定はプラグインの根（lib/xlp-paths.js の PLUGIN_ROOT。このファイルの1つ上）。
// 出力先と 00ネタは引数の段で lib/xlp-paths.js から解く（決まらないときは何も書かず 2。推測した場所へは書かない）
const DEFAULT_SKILL_DIR = xlp.PLUGIN_ROOT;
const NETA_NAME = 'X長文投稿-prompt作成 - 0000-00-00_ネタ - プロンプト作りで大事なこと.md';
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const STYLE_MARK = '【書き手へ渡す材料】';
const STYLE_DELIM = '---- ここから下は書き手に渡さない（確かめ用） ----';
const BRIEF_HEADS = [
  { key: 'own', name: '自分の表現', prefix: '自分の表現（' },
  { key: 'active', name: '当てる', prefix: '当てる（' },
  { key: 'change', name: '前回までと変える所', prefix: '前回までと変える所（' },
];
const BRIEF_END = { key: 'off', name: '当てない・外した', prefix: '当てない・外した（' };
// brief の前置き: 先頭の行（【届け方の学び】で始まる）から「前回の測定（」の行の直前まで（その行が無い回は「自分の表現（」の直前まで）
const BRIEF_TOP = { name: '【届け方の学び】', prefix: '【届け方の学び】' };
const BRIEF_SINCE = { name: '前回の測定', prefix: '前回の測定（' };
const NO_LEARN_LINE = '【届け方の学び】この回は無し（reach-learnings brief rc=1。学びの正本が無い）';
const ID_LINE_RE = /^- ([A-Z]-[A-Z]-\d{2})［/;
const PLACEHOLDER_RE = /^- （.*）$/;
const FLAG_BASIS = 'skills/run-x-longpost-create/references/fast-path.md §1 段8「段2の reach-learnings brief が rc=1 の回（学びが無い回）と、brief の「自分の表現」と「当てる」がどちらも無しの回は、--learn-dir の代わりに --no-record を付ける」';
const ROLES = [
  { id: 'memo', stage: 2 },
  { id: 'style', stage: 2 },
  { id: 'long-a', stage: 3 },
  { id: 'themes', stage: 3, notLongOnly: true },
  { id: 'debate', stage: 3 },
];
const CHILD_SCRIPTS = ['calculate-next-date.js', 'extract-recent-style.js', 'reach-learnings.js', 'role-pack.js'];
const VALUED = ['work', 'transcript', 'date', 'out', 'neta-file', 'x-dir', 'skill-dir'];
const FLAGS = ['long-only', 'no-transcript', 'overwrite', 'no-collect', 'help'];
const PREP_NAMES = ['transcript.txt', 'times.txt', 'style-report.txt', 'reach-brief.txt', 'materials.txt', 'brief-vars.json', 'crosslinks.json', 'prep.json'];
const USAGE = [
  'usage: node prep.js (--transcript <文字起こし> | --no-transcript) [--work <作業フォルダ>] [--date <YYYY-MM-DD>] [--long-only]',
  '                    [--out <prep.json>] [--overwrite] [--neta-file <00ネタ>] [--x-dir <X>] [--no-collect] [--skill-dir <dir>]',
  '       node prep.js selftest [--keep]',
  '終了コード: 0 = できた（reach-learnings brief の rc 1 = 学びが無い も 0）/ 2 = 引数の誤り・出力先や 00ネタが決まらない・子が止まった・読めない・書けない・見出しが無い・2回ある',
].join('\n');

class Stop extends Error {
  constructor(reason, stage) { super(reason); this.reason = reason; this.stage = stage || null; }
}
const stop = (stage, reason) => { throw new Stop(reason, stage); };
const isInside = (dir, p) => { const r = path.relative(dir, p); return r !== '' && !r.startsWith('..') && !path.isAbsolute(r); };
const isMd = (p) => /\.md$/i.test(p);
const cp = (s) => [...String(s)].length;
const sha256 = (b) => crypto.createHash('sha256').update(b).digest('hex');
const firstLine = (s) => (String(s || '').split('\n').find((l) => l.trim()) || '').trim();
const oneLine = (s, n = 300) => {
  const t = String(s ?? '').replace(/\s*\n\s*/g, ' / ').trim();
  const a = [...t];
  return a.length > n ? a.slice(0, n).join('') + '…' : t;
};
const head = (s, n = 2000) => { const t = String(s || ''); return t.length > n ? `${t.slice(0, n)}…（${t.length}字のうち先頭${n}字）` : t; };
const p2 = (n) => String(Math.floor(Math.abs(n))).padStart(2, '0');
const hhmm = (d) => `${p2(d.getHours())}:${p2(d.getMinutes())}`;
function isoLocal(d) {
  const off = -d.getTimezoneOffset();
  return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}T${p2(d.getHours())}:${p2(d.getMinutes())}:${p2(d.getSeconds())}`
    + `${off >= 0 ? '+' : '-'}${p2(off / 60)}:${p2(off % 60)}`;
}

/** 一時の名前に書いてから置き換え、読み直して書いた中身と1バイトも違わないことを確かめる */
function writeAtomic(p, data) {
  const buf = Buffer.isBuffer(data) ? data : Buffer.from(String(data), 'utf8');
  const tmp = `${p}.tmp-${process.pid}-${Date.now()}`;
  fs.writeFileSync(tmp, buf);
  fs.renameSync(tmp, p);
  if (!fs.readFileSync(p).equals(buf)) throw new Error(`書いた後に読み返すと中身が違う: ${p}`);
}

function parseArgs(argv) {
  const o = { _errors: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) { o._errors.push(`余分な引数: ${a}`); continue; }
    const k = a.slice(2);
    if (FLAGS.includes(k)) {
      if (o[k]) o._errors.push(`--${k} が2回ある`);
      o[k] = true;
    } else if (VALUED.includes(k)) {
      const v = argv[i + 1];
      if (v === undefined || v.startsWith('--')) { o._errors.push(`--${k} に値が無い`); continue; }
      if (v === '') { o._errors.push(`--${k} の値が空`); i++; continue; }
      if (o[k] !== undefined) o._errors.push(`--${k} が2回ある`);
      o[k] = v;
      i++;
    } else o._errors.push(`知らない引数: ${a}`);
  }
  return o;
}

function nearestExisting(p) {
  let d = p;
  while (!fs.existsSync(d)) {
    const up = path.dirname(d);
    if (up === d) return d;
    d = up;
  }
  return d;
}
/** まだ無いパスも、在る所までを realpath にしてから残りをつなぐ（/tmp → /private/tmp などをそろえる） */
function realish(p) {
  const n = nearestExisting(p);
  return path.join(fs.realpathSync(n), path.relative(n, p));
}
// ボルトの判定は lib/xlp-paths.js の findVaultRoot（XLP_VAULT_ROOT の下か、上のどこかに .obsidian がある所）。
// まだ無い作業フォルダは、在る所までを realpath にしてから渡す（/var → /private/var などで XLP_VAULT_ROOT の下と比べ損ねないため）
function checkWorkPath(work, skillDir) {
  if (isMd(work)) stop('args', `--work の名前に .md は使えない: ${work}`);
  const vault = xlp.findVaultRoot(realish(work));
  if (vault) stop('args', `作業フォルダがボルトの中にある（${vault}）。ボルトの外（os.tmpdir() の下など）にする: ${work}`);
  const rw = realish(work);
  const rs = realish(skillDir);
  if (rw === rs || isInside(rs, rw)) stop('args', `作業フォルダがプラグインのフォルダの中にある: ${work}`);
}

/** 子を1本回す（spawn。同時に回すときは Promise.all で待つ）。結果は ctx.S.children に積む */
function runChild(ctx, name, script, args) {
  const file = path.join(ctx.scriptsDir, script);
  const cwd = ctx.work && fs.existsSync(ctx.work) ? ctx.work : os.tmpdir();
  const rec = {
    name, script, args, cwd, rc: null, signal: null, error: null, start_ms: null, end_ms: null, ms: null,
    stdout_head: '', stderr_head: '', log_stdout: null, log_stderr: null,
  };
  ctx.S.children.push(rec);
  return new Promise((resolve) => {
    const out = [];
    const err = [];
    let done = false;
    let timer = null;
    let child = null;
    const finish = (rc, signal, error) => {
      if (done) return;
      done = true;
      if (timer) clearTimeout(timer);
      rec.end_ms = Date.now() - ctx.t0;
      rec.ms = rec.end_ms - rec.start_ms;
      rec.rc = rc;
      rec.signal = signal || null;
      rec.error = error || null;
      const so = Buffer.concat(out).toString('utf8');
      const se = Buffer.concat(err).toString('utf8');
      rec.stdout_head = head(so);
      rec.stderr_head = head(se);
      ctx.logs.push({ rec, so, se });
      resolve({ rc, signal, error, stdout: so, stderr: se, rec });
    };
    rec.start_ms = Date.now() - ctx.t0;
    try {
      child = spawn(process.execPath, [file, ...args], { cwd, env: process.env, stdio: ['ignore', 'pipe', 'pipe'] });
    } catch (e) {
      finish(null, null, `回せない: ${e.message}`);
      return;
    }
    timer = setTimeout(() => { try { child.kill('SIGKILL'); } catch (_) { /* 止まっている */ } }, TIMEOUT_MS);
    child.stdout.on('data', (b) => out.push(b));
    child.stderr.on('data', (b) => err.push(b));
    child.on('error', (e) => finish(null, null, `回せない: ${e.message}`));
    child.on('close', (code, signal) => finish(code, signal, signal === 'SIGKILL' ? `${TIMEOUT_MS}ms で止めた` : null));
  });
}
const childWhy = (r) => `rc=${r.rc}${r.signal ? ` ${r.signal}` : ''}: ${oneLine(firstLine(r.stderr) || firstLine(r.stdout) || r.error || '-', 200)}`;

function flushLogs(ctx) {
  if (!ctx.work || !ctx.logs.length) return;
  const dir = path.join(ctx.work, 'logs');
  fs.mkdirSync(dir, { recursive: true });
  for (const { rec, so, se } of ctx.logs) {
    const n = String(ctx.S.children.indexOf(rec) + 1).padStart(2, '0');
    rec.log_stdout = path.join(dir, `prep-${n}-${rec.name}.stdout.txt`);
    rec.log_stderr = path.join(dir, `prep-${n}-${rec.name}.stderr.txt`);
    fs.writeFileSync(rec.log_stdout, so);
    fs.writeFileSync(rec.log_stderr, se);
  }
  ctx.logs = [];
}
function finishWrite(ctx, outPath) {
  const S = ctx.S;
  try { flushLogs(ctx); } catch (e) { S.warn.push(`logs を書けない: ${e.message}`); }
  S.finished_at = isoLocal(new Date());
  S.ms = Date.now() - ctx.t0;
  try {
    writeAtomic(outPath, JSON.stringify(S, null, 2) + '\n');
    return null;
  } catch (e) {
    return `${outPath} を書けない: ${e.message}`;
  }
}

// ---------------------------------------------------------------- 切り出し（見出しで逐語に。推測しない）
/** style-report.txt の先頭から区切りの行の直前まで（その前の空行は落とし、改行1つで終える） */
function cutStyle(report) {
  if (!report.startsWith(STYLE_MARK)) stop('materials', `style-report.txt の1行目が${STYLE_MARK}で始まらない: ${oneLine(firstLine(report), 80)}`);
  const lines = report.split('\n');
  const marks = lines.filter((l) => l.startsWith(STYLE_MARK)).length;
  if (marks !== 1) stop('materials', `style-report.txt に${STYLE_MARK}で始まる行が ${marks}回ある（1回のはず）`);
  const delims = [];
  lines.forEach((l, i) => { if (l === STYLE_DELIM) delims.push(i); });
  if (delims.length !== 1) stop('materials', `style-report.txt に区切りの行「${STYLE_DELIM}」が ${delims.length}回ある（1回のはず）`);
  const offset = lines.slice(0, delims[0]).reduce((a, l) => a + l.length + 1, 0);
  const text = report.slice(0, offset).replace(/\n+$/, '\n');
  if (!text.endsWith('\n') || !text.trim()) stop('materials', 'style-report.txt の【書き手へ渡す材料】が空');
  const tail = lines.slice(delims[0] + 1).filter((l) => l !== '');
  return { text, tail };
}

/**
 * reach-brief.txt の前置きと3節（自分の表現・当てる・前回までと変える所）。見出しは行頭で1回だけ・この順。
 * 前置きは先頭の行から「前回の測定（」の行の直前まで（無い回は「自分の表現（」の直前まで）。先頭の行が【届け方の学び】で
 * 始まらない・「前回の測定（」が2回以上ある・「自分の表現」より後にあるときは推測せず 2
 */
function cutBrief(text) {
  const lines = text.split('\n');
  if (!lines[0].startsWith(BRIEF_TOP.prefix)) stop('materials', `reach-brief.txt の先頭の行が「${BRIEF_TOP.prefix}」で始まらない（前置きの始まりが決まらない）`);
  const find = (h) => {
    const at = [];
    lines.forEach((l, i) => { if (l.startsWith(h.prefix)) at.push(i); });
    if (at.length !== 1) stop('materials', `reach-brief.txt に「${h.name}」の見出し（行頭が「${h.prefix}」）が ${at.length}回ある（1回のはず）`);
    return at[0];
  };
  const starts = BRIEF_HEADS.map(find);
  const end = find(BRIEF_END);
  const order = [...starts, end];
  for (let i = 0; i + 1 < order.length; i++) {
    if (order[i] >= order[i + 1]) stop('materials', `reach-brief.txt の見出しの順が違う（${[...BRIEF_HEADS, BRIEF_END].map((h) => h.name).join(' → ')} のはず）`);
  }
  const off = (li) => lines.slice(0, li).reduce((a, l) => a + l.length + 1, 0);
  const sections = BRIEF_HEADS.map((h, k) => {
    const s = off(order[k]);
    const e = off(order[k + 1]);
    return { key: h.key, name: h.name, heading: lines[order[k]], start: s, end: e, text: text.slice(s, e) };
  });
  const since = [];
  lines.forEach((l, i) => { if (l.startsWith(BRIEF_SINCE.prefix)) since.push(i); });
  if (since.length > 1) stop('materials', `reach-brief.txt に「${BRIEF_SINCE.name}」の行（行頭が「${BRIEF_SINCE.prefix}」）が ${since.length}回ある（0回か1回のはず）`);
  if (since.length === 1 && since[0] > starts[0]) stop('materials', `reach-brief.txt の「${BRIEF_SINCE.name}」の行が「${BRIEF_HEADS[0].name}」より後にある（前置きの終わりが決まらない）`);
  const preEnd = since.length ? since[0] : starts[0];
  const pre = { start: 0, end: off(preEnd), lines: preEnd, until: since.length ? BRIEF_SINCE.name : BRIEF_HEADS[0].name, text: text.slice(0, off(preEnd)) };
  return { pre, start: sections[0].start, end: sections[2].end, sections };
}

function idsOf(sectionText) {
  const ids = [];
  const other = [];
  for (const l of sectionText.split('\n').slice(1)) {
    if (l === '') continue;
    const m = ID_LINE_RE.exec(l);
    if (m) ids.push(m[1]);
    else if (!PLACEHOLDER_RE.test(l)) other.push(l);
  }
  return { ids, other };
}

// ---------------------------------------------------------------- 本体
async function runPrep(argv) {
  const o = parseArgs(argv);
  if (o.help) { process.stdout.write(USAGE + '\n'); return 0; }
  const t0 = Date.now();
  const S = {
    tool: 'prep', ok: false, rc: 2, stopped_at: null, reason: null, started_at: isoLocal(new Date(t0)), finished_at: null, ms: null,
    argv, date: null, date_source: null, calculate: null, long_only: !!o['long-only'], work: null, work_created: false,
    files: {}, transcript: null, times: [], children: [], style_report: null, learnings: null, materials: null,
    brief_vars: null, briefs: {}, warn: [],
  };
  const ctx = { S, t0, work: null, scriptsDir: null, logs: [] };
  let outPath = null;
  let stage = 'args';
  try {
    // ---- 引数（ここで止めた回は何も書かない）
    if (o._errors.length) stop('args', o._errors.join(' / '));
    if (o.transcript !== undefined && o['no-transcript']) stop('args', '--transcript と --no-transcript は一緒に使えない');
    if (o.transcript === undefined && !o['no-transcript']) stop('args', '--transcript <文字起こしのファイル> か --no-transcript（文字起こしが無い回）のどちらかが要る');
    if (o.date !== undefined && !DATE_RE.test(o.date)) stop('args', `--date は YYYY-MM-DD: ${o.date}`);
    const skillDir = path.resolve(o['skill-dir'] || DEFAULT_SKILL_DIR);
    ctx.scriptsDir = path.join(skillDir, 'scripts');
    const missing = CHILD_SCRIPTS.filter((s) => !fs.existsSync(path.join(ctx.scriptsDir, s)));
    if (missing.length) stop('args', `子のスクリプトが無い: ${missing.join('・')}（${ctx.scriptsDir}）`);
    // 出力先（extract と brief が使う）と 00ネタ（calculate が使う）を、何も書く前に解く。引数があればそれを使い、無ければ
    // lib/xlp-paths.js（env と output-config.json）で解く。決まらないときは推測した場所へ書かず、ここ（段 args）で 2
    const resolved = (what, fn) => {
      try { return fn(); } catch (e) {
        if (e instanceof xlp.XlpPathError) stop('args', `${what}が決まらない: ${oneLine(e.message, 400)}`);
        throw e;
      }
    };
    const xDir = o['x-dir'] ? path.resolve(o['x-dir']) : resolved('出力先（--x-dir も無い）', () => xlp.outputDir());
    const neta = o.date ? null
      : o['neta-file'] ? path.resolve(o['neta-file'])
        : o['x-dir'] ? path.join(xDir, NETA_NAME)
          : resolved('00ネタ（--neta-file も --x-dir も無い）', () => xlp.netaFile());
    let src = null;
    if (o.transcript !== undefined) {
      src = path.resolve(o.transcript);
      let st = null;
      try { st = fs.statSync(src); } catch (_) { stop('args', `--transcript のファイルが無い: ${src}`); }
      if (!st.isFile()) stop('args', `--transcript がファイルでない: ${src}`);
    }
    let work = o.work !== undefined ? path.resolve(o.work) : null;
    if (work) checkWorkPath(work, skillDir);
    if (o.out !== undefined) {
      outPath = path.resolve(o.out);
      if (isMd(outPath)) stop('args', `--out に .md は使えない（Obsidian の同期が消す）: ${outPath}`);
      if (!work) stop('args', '--out は --work と一緒に使う（作業フォルダの中に置く）');
      if (!isInside(work, outPath)) stop('args', `--out は作業フォルダの中にする: ${outPath}`);
    }
    const roles = ROLES.filter((r) => !(S.long_only && r.notLongOnly));
    const sameTranscript = (w) => {
      const t = path.join(w, 'transcript.txt');
      return !!src && fs.existsSync(t) && fs.realpathSync(src) === fs.realpathSync(t);
    };
    if (work && fs.existsSync(work)) {
      if (!fs.statSync(work).isDirectory()) stop('args', `--work がフォルダでない: ${work}`);
      const names = [...PREP_NAMES, ...ROLES.map((r) => `brief-${r.id}.txt`)];
      const prev = names
        .map((n) => path.join(work, n))
        .concat(outPath && !names.includes(path.relative(work, outPath)) ? [outPath] : [])
        .filter((f) => fs.existsSync(f))
        .filter((f) => !(path.basename(f) === 'transcript.txt' && path.dirname(f) === work && sameTranscript(work)));
      if (prev.length && !o.overwrite) {
        stop('args', `作業フォルダに前の回の prep の出力がある: ${prev.map((f) => path.relative(work, f)).join('・')}（上書きするなら --overwrite）`);
      }
    }

    // ---- 段1
    const t1 = new Date(t0);
    if (work) {
      stage = 'work';
      if (!fs.existsSync(work)) { fs.mkdirSync(work, { recursive: true }); S.work_created = true; }
      ctx.work = work;
      S.work = work;
      if (!outPath) outPath = path.join(work, 'prep.json');
    }
    stage = 'calculate';
    if (o.date) {
      S.date = o.date;
      S.date_source = '--date';
    } else {
      const r = await runChild(ctx, 'calculate', 'calculate-next-date.js', ['--neta-file', neta]);
      if (r.rc !== 0) stop('calculate', `calculate-next-date.js ${childWhy(r)}`);
      let j = null;
      try { j = JSON.parse(r.stdout); } catch (_) { stop('calculate', `calculate-next-date.js の標準出力が JSON でない: ${oneLine(firstLine(r.stdout), 80)}`); }
      if (!j || !DATE_RE.test(String(j.nextDate || ''))) stop('calculate', `calculate-next-date.js の nextDate が YYYY-MM-DD でない: ${j && j.nextDate}`);
      // calculate-next-date.js は 00ネタに日付が無いと rc 0 以外で止まり、今日の日付を返さない（別の規則で作った日付を正しい作成日として渡さないため）。
      // rc 0 なのに latestDate が日付でないのはその約束から外れた出力なので、警告で流さず止める
      if (!DATE_RE.test(String(j.latestDate || ''))) stop('calculate', `calculate-next-date.js の latestDate が YYYY-MM-DD でない: ${j.latestDate}`);
      S.date = j.nextDate;
      S.date_source = 'calculate-next-date.js';
      S.calculate = { neta_file: neta, nextDate: j.nextDate, latestDate: j.latestDate, source: j.source ?? null, reservedExcluded: j.reservedExcluded || [] };
    }
    if (!work) {
      stage = 'work';
      work = fs.mkdtempSync(path.join(os.tmpdir(), `xlp-work-${S.date}-`));
      S.work_created = true;
      checkWorkPath(work, skillDir);
      ctx.work = work;
      S.work = work;
      outPath = path.join(work, 'prep.json');
      for (const rec of S.children) rec.cwd_note = '作業フォルダを作る前に回した（cwd は os.tmpdir()）';
    }
    const F = {
      transcript: path.join(work, 'transcript.txt'),
      times: path.join(work, 'times.txt'),
      style_report: path.join(work, 'style-report.txt'),
      reach_brief: path.join(work, 'reach-brief.txt'),
      materials: path.join(work, 'materials.txt'),
      brief_vars: path.join(work, 'brief-vars.json'),
      crosslinks: path.join(work, LINKS_NAME),
      prep_json: outPath,
      logs: path.join(work, 'logs'),
    };
    S.files = F;

    stage = 'transcript';
    let buf = Buffer.alloc(0);
    if (src) {
      try { buf = fs.readFileSync(src); } catch (e) { stop('transcript', `--transcript を読めない: ${src}: ${e.message}`); }
    }
    const same = sameTranscript(work);
    if (!same) writeAtomic(F.transcript, buf);
    S.transcript = { from: src, path: F.transcript, bytes: buf.length, chars: cp(buf.toString('utf8')), sha256: sha256(buf), copied: !same };
    if (!buf.length) S.warn.push(src ? `文字起こしのファイルが空: ${src}` : '文字起こしが無い回（--no-transcript）。transcript.txt は空のファイル');

    stage = 'times';
    S.times = [`段1 ${hhmm(t1)}`];
    writeAtomic(F.times, S.times.join('\n') + '\n');

    // ---- 段2
    stage = 'style+brief';
    S.times.push(`段2 ${hhmm(new Date())}`);
    writeAtomic(F.times, S.times.join('\n') + '\n');
    const stale = [F.style_report, F.reach_brief, F.materials, F.brief_vars, F.crosslinks];
    for (const r of ROLES) stale.push(path.join(work, `brief-${r.id}.txt`), path.join(work, `brief-${r.id}.txt.result.json`));
    for (const f of stale) if (fs.existsSync(f)) fs.unlinkSync(f);
    const dirArg = o['x-dir'] ? ['--dir', xDir] : [];
    const [rs, rb] = await Promise.all([
      runChild(ctx, 'extract', 'extract-recent-style.js', ['--exclude-date', S.date, '--report', F.style_report, ...dirArg, ...(o['no-collect'] ? ['--no-collect'] : [])]),
      runChild(ctx, 'brief', 'reach-learnings.js', ['brief', '--out', F.reach_brief, ...dirArg]),
    ]);
    stage = 'extract';
    if (rs.rc !== 0) stop('extract', `extract-recent-style.js ${childWhy(rs)}`);
    if (firstLine(rs.stderr)) S.warn.push(`extract-recent-style.js の標準エラー（rc 0）: ${oneLine(firstLine(rs.stderr), 200)}`);
    stage = 'brief';
    if (rb.rc !== 0 && rb.rc !== 1) stop('brief', `reach-learnings.js brief ${childWhy(rb)}`);
    const learn = rb.rc === 0;
    if (learn && !fs.existsSync(F.reach_brief)) stop('brief', `reach-learnings.js brief は rc 0 だが ${F.reach_brief} が無い`);

    stage = 'materials';
    let report = null;
    try { report = fs.readFileSync(F.style_report, 'utf8'); } catch (e) { stop('materials', `style-report.txt を読めない: ${e.message}`); }
    const style = cutStyle(report);
    S.style_report = { path: F.style_report, chars: cp(report), check_lines: style.tail };
    for (const l of style.tail) if (l.startsWith('台帳: 集めるのに失敗した')) S.warn.push(`extract-recent-style.js: ${l}`);
    let briefText = null;
    let cut = null;
    if (learn) {
      try { briefText = fs.readFileSync(F.reach_brief, 'utf8'); } catch (e) { stop('materials', `reach-brief.txt を読めない: ${e.message}`); }
      cut = cutBrief(briefText);
    }
    const prePart = learn ? briefText.slice(cut.pre.start, cut.pre.end) : '';
    const secPart = learn ? briefText.slice(cut.start, cut.end) : '';
    const part2 = learn ? prePart + secPart : NO_LEARN_LINE + '\n';
    // その回の動画と問い合わせ先（設定が有効な回だけ。URL は文字起こしにあるものをそのまま使い、無い回は理由を書く）
    let links = null;
    let prevGuides = [];
    try { links = resolveLinks(buf.toString('utf8'), { outputDir: xDir }); } catch (e) { stop('materials', `動画と問い合わせ先の設定を読めない: ${oneLine((e && e.message) || e, 300)}`); }
    // 直前の投稿の案内文は、同じ文を書かせないための添え物。読めなくても止めない
    if (links.enabled) try { prevGuides = guidesBefore(S.date, xDir); } catch (e) { S.warn.push(`直前の投稿の案内文を読めない: ${oneLine((e && e.message) || e, 200)}`); }
    const linkText = links.enabled ? `\n${materialsText(links, prevGuides)}` : '';
    if (links.enabled) {
      writeAtomic(F.crosslinks, JSON.stringify(links, null, 2) + '\n');
      for (const [name, v] of [['動画の案内', links.video], ['問い合わせの案内', links.contact]]) if (!v.url && !v.off) S.warn.push(`${name}は省く: ${oneLine(v.reason, 200)}`);
      // 冒頭に URL だけの行が無く、文の中から拾った回は、拾った行を主が最後の報告に書く（crosslinks-guide.md §6）。
      // line_text は check-crosslinks.js の clipLine で縮めてあり（202字以内）、改行も含まないので、ここで切り直さない。
      // 切り直すと長い行で warn と links の video.line_text が1字ずれる
      if (links.video.url && links.video.from === 'body') S.warn.push(`動画の URL は文字起こしの冒頭に無く、${links.video.line}行目の文の中から拾った（最後の報告にこの行を書く）: ${links.video.line_text}`);
    }
    S.crosslinks = { enabled: links.enabled, path: links.enabled ? F.crosslinks : null, config: links.config, video: links.video, contact: links.contact };
    const materials = `${style.text}\n${part2}${linkText}`;
    writeAtomic(F.materials, materials);
    // 逐語の照らし（書いた物を読み直し、元のファイルも読み直して比べる）
    const whole = fs.readFileSync(F.materials, 'utf8');
    if (!whole.endsWith(linkText)) stop('materials', 'materials.txt の最後が動画と問い合わせ先の節と違う');
    const back = whole.slice(0, whole.length - linkText.length);
    if (!(back.startsWith(style.text) && fs.readFileSync(F.style_report, 'utf8').startsWith(style.text))) {
      stop('materials', 'materials.txt の【書き手へ渡す材料】が style-report.txt の先頭と違う');
    }
    if (back.slice(style.text.length, style.text.length + 1) !== '\n') stop('materials', 'materials.txt の2つの部分の間の空行が無い');
    if (learn) {
      const src = fs.readFileSync(F.reach_brief, 'utf8');
      const got = back.slice(style.text.length + 1);
      const preLen = cut.pre.end - cut.pre.start;
      if (got.slice(0, preLen) !== src.slice(cut.pre.start, cut.pre.end) || !got.startsWith(BRIEF_TOP.prefix)) {
        stop('materials', 'materials.txt の brief の前置きが reach-brief.txt の先頭の切り出しと違う');
      }
      if (got.slice(preLen) !== src.slice(cut.start, cut.end)) stop('materials', 'materials.txt の brief の3節が reach-brief.txt の切り出しと違う');
      const leak = got.split('\n').filter((l) => l.startsWith(BRIEF_SINCE.prefix) || l.startsWith(BRIEF_END.prefix));
      if (leak.length) stop('materials', `materials.txt に入れない行が入った（「${BRIEF_SINCE.name}」か「${BRIEF_END.name}」の見出し）: ${oneLine(leak[0], 80)}`);
    }
    S.materials = {
      path: F.materials,
      chars: cp(materials),
      lines: materials.split('\n').length - 1,
      parts: [
        { kind: '【書き手へ渡す材料】', from: F.style_report, start: 0, end: style.text.length, chars: cp(style.text), first_line: oneLine(firstLine(style.text), 120) },
        { kind: '空行', text: '\n' },
        ...(learn
          ? [
            { kind: 'brief の前置き', from: F.reach_brief, start: cut.pre.start, end: cut.pre.end, chars: cp(prePart), lines: cut.pre.lines, until: `「${cut.pre.until}」の行の直前まで`, first_line: oneLine(firstLine(prePart), 120) },
            { kind: 'brief の3節', from: F.reach_brief, start: cut.start, end: cut.end, chars: cp(secPart), headings: cut.sections.map((s) => s.heading) },
          ]
          : [{ kind: 'prep が足した1行（brief rc=1）', from: null, text: NO_LEARN_LINE }]),
        ...(linkText ? [{ kind: '動画とホームページへの案内', from: F.crosslinks, chars: cp(linkText), text: linkText }] : []),
      ],
      verbatim_checked: true,
      offsets_note: 'start・end は JavaScript の文字列の位置（UTF-16）。元のファイルを utf8 で読んで slice(start, end) すると、その部分と同じになる',
    };
    if (learn) {
      const own = idsOf(cut.sections[0].text);
      const active = idsOf(cut.sections[1].text);
      const other = [...own.other, ...active.other];
      const ids = [...own.ids, ...active.ids];
      let flag = null;
      if (ids.length) flag = '--learn-dir';
      else if (!other.length) flag = '--no-record';
      if (other.length) S.warn.push(`reach-brief.txt の「自分の表現」「当てる」に ID の形でない行が ${other.length}行ある（prep.json の learnings.other_lines）${flag ? '' : '。段8の渡し方は主が brief を見て決める'}`);
      S.learnings = {
        brief_rc: 0,
        status: ids.length ? 'あり' : (other.length ? 'ID の形でない行だけがある' : '自分の表現と当てるがどちらも無し'),
        reason: null, own_ids: own.ids, active_ids: active.ids, other_lines: other, place_flag: flag, place_flag_basis: FLAG_BASIS,
      };
    } else {
      S.learnings = {
        brief_rc: 1, status: '学びが無い（brief rc=1）', reason: oneLine(firstLine(rb.stderr), 300),
        own_ids: [], active_ids: [], other_lines: [], place_flag: '--no-record', place_flag_basis: FLAG_BASIS,
      };
      S.warn.push(`reach-learnings.js brief rc=1（学びが無い。学び無しで作り、そう報告する）: ${oneLine(firstLine(rb.stderr), 200)}`);
    }

    stage = 'brief-vars';
    const vars = { work, materials: F.materials };
    writeAtomic(F.brief_vars, JSON.stringify(vars, null, 2) + '\n');
    S.brief_vars = vars;

    stage = 'role-pack';
    const rr = await Promise.all(roles.map((r) => runChild(ctx, `role-pack-${r.id}`, 'role-pack.js',
      ['brief', '--role', r.id, '--vars', F.brief_vars, '--out', path.join(work, `brief-${r.id}.txt`)])));
    const bad = [];
    roles.forEach((r, i) => {
      const out = path.join(work, `brief-${r.id}.txt`);
      const rj = `${out}.result.json`;
      let res = null;
      try { res = JSON.parse(fs.readFileSync(rj, 'utf8')); } catch (_) { res = null; }
      const warn = res && Array.isArray(res.warn) ? res.warn.map((w) => (typeof w === 'string' ? w : JSON.stringify(w))) : [];
      S.briefs[r.id] = {
        stage: r.stage, path: out, exists: fs.existsSync(out), rc: rr[i].rc,
        pack: res ? (res.pack ?? null) : null, result_json: fs.existsSync(rj) ? rj : null, warn,
      };
      for (const w of warn) S.warn.push(`role-pack ${r.id}: ${oneLine(w, 300)}`);
      if (rr[i].rc !== 0) bad.push(`${r.id} ${childWhy(rr[i])}`);
      else if (!fs.existsSync(out)) bad.push(`${r.id} は rc 0 だが ${out} が無い`);
    });
    if (bad.length) stop('role-pack', `role-pack.js brief が止まった: ${bad.join(' / ')}`);

    // ---- まとめ
    stage = 'prep.json';
    S.ok = true;
    S.rc = 0;
    const err = finishWrite(ctx, outPath);
    if (err) { process.stdout.write(`prep rc=2 止めた: prep.json: ${oneLine(err)}\n`); return 2; }
    const L = S.learnings;
    process.stdout.write(
      `prep rc=0 作成日 ${S.date}（${S.date_source}） | 作業フォルダ ${work} | 学び ${L.status}・段8は ${L.place_flag || '主が決める（prep.json の warn）'}`
      + ` | brief ${roles.map((r) => r.id).join('・')} | WARN ${S.warn.length}件 → ${outPath}\n`,
    );
    return 0;
  } catch (e) {
    const st = e instanceof Stop ? (e.stage || stage) : stage;
    const reason = e instanceof Stop ? e.reason : `想定外のエラー: ${(e && e.message) || e}`;
    if (!(e instanceof Stop)) S.error_stack = String((e && e.stack) || e);
    S.ok = false;
    S.rc = 2;
    S.stopped_at = st;
    S.reason = reason;
    let wrote = null;
    if (st !== 'args' && ctx.work && fs.existsSync(ctx.work)) {
      if (!outPath) outPath = path.join(ctx.work, 'prep.json');
      wrote = finishWrite(ctx, outPath) === null;
    }
    process.stdout.write(`prep rc=2 止めた: ${st}: ${oneLine(reason)}${wrote ? ` → ${outPath}` : (wrote === false ? '（prep.json も書けない）' : '')}\n`);
    return 2;
  }
}

// ---------------------------------------------------------------- selftest（os.tmpdir() の一時フォルダだけを使う）
const H_OWN = '自分の表現（試して効き、効いた後の投稿でも続いて効いている形。本人が戻していない。毎回当てる）';
const H_ACT = '当てる（試し中・効いた）';
const H_CHG = '前回までと変える所（毎回同じと思わせない。場面から入る・一歩で締めるのは変えず、入り方・1行目の最初の言葉・締めの言い方を変える。材料は文字起こしから）';
const H_OFF = '当てない・外した（参考。当てない）';
function fixtures() {
  const writer = [
    '【書き手へ渡す材料】本人の指示 2件・本人の手直し 1組・本人の声 直近30日 3本から作った。（テスト）',
    '語尾と言い回しの正本: references/style-genome.md「語尾と言い回しの正本」',
    '- 本人の指示: 絵文字を使わない',
    '- 本人の声: 「毎朝のメールに30分かかっていました」',
  ];
  // extract-recent-style.js と同じ組み立て: writer_brief.join('\n') + '\n' + ['', 区切り, ...].join('\n') + '\n'
  const styleOk = `${writer.join('\n')}\n${['', STYLE_DELIM, '台帳: 集めていない（--no-collect）', '出力: /tmp/xlp-style/profile-test.json'].join('\n')}\n`;
  // brief の前置き（materials に入る）と「前回の測定」の節（入らない）。reach-learnings.js の briefText と同じ並び
  const top = [
    '【届け方の学び】（正本: /x/_reach/learnings.json・測定 2031-01-01・データ 〜2030-12-31）',
    '当てる場所は 書き出し（短文は1〜2行目、長文は題名と本文の最初の1〜2行）・段の並び・終わり方 だけ。',
    '優先: 文字起こしの中身 > 本人の声 > この学び。',
    '入口は、AI に詳しくない人も「私のこと？」と思う日常の場面に。',
  ];
  const since = ['前回の測定（2030-12-01）から変わったこと', '- 〔変化〕S-O-01: 試し中 → 自分の表現（テスト）'];
  const pre = [...top, ...since];
  const mid = [
    H_OWN,
    '- S-O-01［短文・書き出し・強・自分の表現］場面から入る　根拠: テスト',
    H_ACT,
    '- L-T-02［長文・題名・中・試し中］問いの題名　根拠: テスト',
    '- S-E-03［短文・締め・弱・効いた］一歩で締める　根拠: テスト',
    H_CHG,
    '- 次のファイルの短文: 隣り合う投稿で同じ書き出しの形にしない（S-V-01）',
    '- 次の長文: 題名を「問い」以外の形にする（L-V-01）',
  ];
  const midEmpty = [H_OWN, '- （まだ無し。試し中の形が効いて、効いた後も続けば、ここに入る）', H_ACT, '- （無し）', H_CHG, '- 次の長文: 題名を「問い」以外の形にする（L-V-01）'];
  const post = [H_OFF, '- （無し）', '記録のみ 0件（数が少ない・向きがそろわない。渡さない）', '書いた後・置く前: node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js variety --file <下書き.md> --out <結果.txt>'];
  const j = (a) => `${a.join('\n')}\n`;
  return {
    delim: STYLE_DELIM,
    styleOk,
    expectStyle: j(writer),
    expectPre: j(top),
    expectBrief: j(mid),
    expectBriefEmpty: j(midEmpty),
    top,
    since,
    calc: { nextDate: '2031-01-02', latestDate: '2031-01-01', source: '00ネタファイル' },
    brief: {
      ok: j([...pre, ...mid, ...post]),
      empty: j([...pre, ...midEmpty, ...post]),
      nohead: j([...pre, ...mid.filter((l) => l !== H_ACT), ...post]),
      duphead: j([...pre, ...mid, H_OWN, '- S-O-09［短文・書き出し・強・自分の表現］二つ目　根拠: テスト', ...post]),
      noend: j([...pre, ...mid, ...post.slice(1)]),
      order: j([...pre, H_ACT, '- L-T-02［長文・題名・中・試し中］問いの題名　根拠: テスト', H_OWN, '- （まだ無し。）', H_CHG, '- 変える', ...post]),
      nosince: j([...top, ...mid, ...post]),
      notop: j(['〔届け方の学び〕（正本: /x/_reach/learnings.json）', ...top.slice(1), ...since, ...mid, ...post]),
      blanktop: j(['', ...pre, ...mid, ...post]),
      dupsince: j([...top, ...since, ...since, ...mid, ...post]),
      sincelate: j([...top, mid[0], mid[1], ...since, ...mid.slice(2), ...post]),
    },
  };
}
function fakeSource(T) {
  return `'use strict';
// prep.js selftest の偽の子。名前（calculate-next-date / extract-recent-style / reach-learnings / role-pack）で振る舞いを変える
const fs = require('fs');
const path = require('path');
const start = Date.now();
const cfg = JSON.parse(process.env.PREP_FAKE || '{}');
const name = path.basename(__filename, '.js');
const argv = process.argv.slice(2);
const val = (k) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : undefined; };
const sleep = (ms) => { if (ms > 0) Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms); };
const T = ${JSON.stringify(T)};
function done(rc, extra) {
  if (cfg.calls) {
    fs.mkdirSync(cfg.calls, { recursive: true });
    const tag = name === 'role-pack' ? name + '-' + val('--role') : name;
    fs.writeFileSync(path.join(cfg.calls, tag + '-' + process.pid + '.json'), JSON.stringify(Object.assign({ name: tag, argv, cwd: process.cwd(), start, end: Date.now(), rc }, extra || {})));
  }
  process.exit(rc);
}
if (name === 'calculate-next-date') {
  const m = cfg.calculate || 'ok';
  if (m === 'rc3') { process.stderr.write('Error: ファイルを読み込めません\\n'); done(3); }
  process.stdout.write(m === 'badjson' ? 'not json\\n' : JSON.stringify(m === 'nolatest' ? Object.assign({}, T.calc, { latestDate: null, source: '今日の日付' }) : T.calc, null, 2) + '\\n');
  done(0);
} else if (name === 'extract-recent-style') {
  sleep(cfg.sleep || 0);
  const m = cfg.extract || 'ok';
  if (m === 'rc1' || m === 'rc2') { process.stderr.write('extract の偽 ' + m + '\\n'); done(m === 'rc1' ? 1 : 2); }
  let t = T.styleOk;
  if (m === 'nomark') t = t.replace('【書き手へ渡す材料】', '〔材料〕');
  if (m === 'nodelim') t = t.replace(T.delim, '----');
  if (m === 'twodelim') t = t + T.delim + '\\n';
  fs.writeFileSync(val('--report'), t);
  done(0);
} else if (name === 'reach-learnings') {
  sleep(cfg.sleep || 0);
  const m = cfg.brief || 'ok';
  if (m === 'rc1' || m === 'rc2' || m === 'rc3') {
    process.stderr.write(m === 'rc1' ? 'reach-learnings: 学びの正本が無い: /x/_reach/learnings.json（学び無しで作り、そう報告する）\\n' : 'reach-learnings: 偽 ' + m + '\\n');
    done(Number(m.slice(2)));
  }
  fs.writeFileSync(val('--out'), T.brief[m]);
  done(0);
} else if (name === 'role-pack') {
  sleep(cfg.sleep || 0);
  const role = val('--role');
  const out = val('--out');
  let vars = null;
  try { vars = JSON.parse(fs.readFileSync(val('--vars'), 'utf8')); } catch (e) { vars = null; }
  const okVars = vars && Object.keys(vars).length === 2 && typeof vars.work === 'string' && typeof vars.materials === 'string' && fs.existsSync(vars.materials);
  if (!okVars) { process.stderr.write('vars がおかしい\\n'); done(2, { vars }); }
  if (cfg.rp_fail === role) { process.stderr.write('role-pack の偽が止まった: ' + role + '\\n'); done(2); }
  fs.writeFileSync(out, 'brief ' + role + '\\nmaterials: ' + vars.materials + '\\n');
  fs.writeFileSync(out + '.result.json', JSON.stringify({ ok: true, rc: 0, warn: cfg.rp_warn === role ? ['上限を超えた（テスト）'] : [], pack: path.join(vars.work, 'pack-' + role + '.txt') }));
  done(0, { vars, materials_at_call: fs.readFileSync(vars.materials, 'utf8') });
} else {
  process.stderr.write('知らない偽: ' + name + '\\n');
  process.exit(9);
}
`;
}

function selftest(keepDir = false) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'prep-selftest-'));
  const results = [];
  const ok = (name, cond, detail) => results.push({ name, ok: !!cond, ...(cond ? {} : { detail: detail === undefined ? null : detail }) });
  try {
    const T = fixtures();
    const fake = path.join(root, 'skill');
    fs.mkdirSync(path.join(fake, 'scripts'), { recursive: true });
    const src = fakeSource(T);
    for (const s of CHILD_SCRIPTS) fs.writeFileSync(path.join(fake, 'scripts', s), src);
    const transcript = path.join(root, 'src-transcript.txt');
    const transcriptText = '文字起こしのテスト。\n毎朝のメールに30分かかっていました。\n';
    fs.writeFileSync(transcript, transcriptText);
    const neta = path.join(root, 'neta.txt');
    fs.writeFileSync(neta, 'x\n');
    const W = (label) => path.join(root, 'work', label);
    const readJ = (p) => { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (_) { return null; } };
    const readT = (p) => { try { return fs.readFileSync(p, 'utf8'); } catch (_) { return null; } };
    const walk = (d) => (fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)])) : []);
    const overlap = (cs) => cs.length >= 2 && Math.max(...cs.map((c) => c.start)) < Math.min(...cs.map((c) => c.end));
    let n = 0;
    // 出力先は一時フォルダの下の X を env で渡す（呼んだ側の XLP_* は引き継がない）。opt.env で足す・上書きする。
    // opt.noNeta は --neta-file を渡さない（00ネタの解き方を見るケース）
    const baseEnv = { XLP_OUTPUT_DIR: path.join(root, 'X'), XLP_VAULT_ROOT: '', XLP_NETA_FILE: '' };
    const run = (label, args, cfg = {}, opt = {}) => {
      const calls = path.join(root, `calls-${String(++n).padStart(2, '0')}-${label}`);
      const r = spawnSync(process.execPath, [__filename, '--skill-dir', fake, ...(opt.noNeta ? [] : ['--neta-file', neta]), ...args], {
        encoding: 'utf8', timeout: 120000, env: { ...process.env, ...baseEnv, ...(opt.env || {}), PREP_FAKE: JSON.stringify({ calls, ...cfg }) },
      });
      const list = fs.existsSync(calls) ? fs.readdirSync(calls).map((f) => readJ(path.join(calls, f))).filter(Boolean) : [];
      const by = (prefix) => list.filter((c) => c.name.startsWith(prefix));
      return { rc: r.status, stdout: r.stdout || '', stderr: r.stderr || '', calls: list, by };
    };
    const oneOut = (r) => r.stdout.split('\n').filter((l) => l !== '').length === 1;
    // ケースごとに例外を受け止める（1つのケースの確かめが例外を投げても、ほかのケースは最後まで測る）
    const step = (label, fn) => { try { fn(); } catch (e) { ok(`${label}: このケースの確かめが最後まで回る`, false, String((e && e.stack) || e)); } };

    // 1. ふつうの回（同時に回すかを見るため、偽の子を 700ms 待たせる）
    step('ふつうの回', () => {
      const w = W('ok');
      const r = run('ok', ['--work', w, '--transcript', transcript], { sleep: 700, rp_warn: 'style' });
      const j = readJ(path.join(w, 'prep.json'));
      const mat = readT(path.join(w, 'materials.txt'));
      ok('ふつうの回: rc 0', r.rc === 0, { rc: r.rc, stdout: r.stdout, stderr: r.stderr });
      ok('ふつうの回: 標準出力は1行で prep rc=0 から始まる', oneOut(r) && r.stdout.startsWith('prep rc=0 '), r.stdout);
      ok('ふつうの回: prep.json の ok・rc・作成日（calculate-next-date の nextDate）', j && j.ok === true && j.rc === 0 && j.date === '2031-01-02' && j.date_source === 'calculate-next-date.js', j && { ok: j.ok, rc: j.rc, date: j.date });
      ok('ふつうの回: transcript.txt は元のファイルと1バイトも違わない', fs.existsSync(path.join(w, 'transcript.txt')) && fs.readFileSync(path.join(w, 'transcript.txt')).equals(fs.readFileSync(transcript)));
      ok('ふつうの回: times.txt は「段1 HH:MM」「段2 HH:MM」の2行（§4 の形）', /^段1 \d{2}:\d{2}\n段2 \d{2}:\d{2}\n$/.test(readT(path.join(w, 'times.txt')) || ''), readT(path.join(w, 'times.txt')));
      ok('ふつうの回: materials.txt は【書き手へ渡す材料】・空行・brief の前置き・brief の3節そのまま', mat === `${T.expectStyle}\n${T.expectPre}${T.expectBrief}`, mat);
      const rep = readT(path.join(w, 'style-report.txt')) || '';
      const br = readT(path.join(w, 'reach-brief.txt')) || '';
      ok('ふつうの回: materials の前半は style-report.txt の先頭の逐語', !!mat && rep.startsWith(mat.slice(0, T.expectStyle.length)) && mat.slice(0, T.expectStyle.length) === T.expectStyle);
      const back2 = mat ? mat.slice(T.expectStyle.length + 1) : '';
      ok('ふつうの回: materials の後半は reach-brief.txt の先頭（前置き）の逐語と3節の逐語をつないだもの', !!mat && back2 === T.expectPre + T.expectBrief && br.startsWith(T.expectPre) && br.includes(T.expectBrief), back2);
      ok('ふつうの回: materials に brief の前置き（【届け方の学び】・当てる場所・優先・入口）の4行が入る', !!mat && T.top.every((l) => mat.split('\n').includes(l)) && back2.startsWith('【届け方の学び】'), back2);
      ok('ふつうの回: materials に区切りの行・「前回の測定」の節（見出しと中の行）・当てない・外したが入らない', !!mat && !mat.includes(STYLE_DELIM) && !T.since.some((l) => mat.includes(l)) && !mat.split('\n').some((l) => l.startsWith('前回の測定（')) && !mat.includes(H_OFF), mat);
      const parts = (j && j.materials && j.materials.parts) || [];
      ok('ふつうの回: prep.json の parts は4つ（材料・空行・前置き・3節）', parts.length === 4 && parts[2].kind === 'brief の前置き' && parts[3].kind === 'brief の3節', parts.map((p) => p.kind));
      ok('ふつうの回: prep.json の前置きの start・end で reach-brief.txt を切ると前置きと同じ・「前回の測定」の直前まで', !!parts[2] && parts[2].start === 0 && br.slice(parts[2].start, parts[2].end) === T.expectPre && parts[2].lines === 4 && String(parts[2].until).includes('前回の測定'), parts[2]);
      ok('ふつうの回: prep.json の3節の start・end で reach-brief.txt を切ると3節と同じ', !!parts[3] && br.slice(parts[3].start, parts[3].end) === T.expectBrief, parts[3]);
      const vars = readJ(path.join(w, 'brief-vars.json'));
      ok('ふつうの回: brief-vars.json は work と materials の2つだけ', vars && JSON.stringify(vars) === JSON.stringify({ work: w, materials: path.join(w, 'materials.txt') }), vars);
      const rp = r.by('role-pack-');
      ok('ふつうの回: role-pack brief を memo・style・long-a・themes・debate で回した', JSON.stringify(rp.map((c) => c.name).sort()) === JSON.stringify(['role-pack-debate', 'role-pack-long-a', 'role-pack-memo', 'role-pack-style', 'role-pack-themes']), rp.map((c) => c.name));
      ok('ふつうの回: role-pack は materials.txt を書いた後に回った', rp.length === 5 && rp.every((c) => c.materials_at_call === mat));
      ok('ふつうの回: brief-<役>.txt が5本あり prep.json の briefs が rc 0', ['memo', 'style', 'long-a', 'themes', 'debate'].every((id) => fs.existsSync(path.join(w, `brief-${id}.txt`)) && j && j.briefs[id] && j.briefs[id].rc === 0), j && j.briefs);
      ok('ふつうの回: brief の段（memo・style は 2、long-a・themes・debate は 3）', j && j.briefs.memo.stage === 2 && j.briefs.style.stage === 2 && j.briefs['long-a'].stage === 3 && j.briefs.themes.stage === 3 && j.briefs.debate.stage === 3);
      const ex = r.by('extract-recent-style')[0];
      const bf = r.by('reach-learnings')[0];
      ok('ふつうの回: extract の引数は fast-path 段2 のとおり（--dir・--no-collect なし）', ex && JSON.stringify(ex.argv) === JSON.stringify(['--exclude-date', '2031-01-02', '--report', path.join(w, 'style-report.txt')]), ex && ex.argv);
      ok('ふつうの回: brief の引数は fast-path 段2 のとおり', bf && JSON.stringify(bf.argv) === JSON.stringify(['brief', '--out', path.join(w, 'reach-brief.txt')]), bf && bf.argv);
      ok('ふつうの回: extract と brief を同時に回した（偽の子の時刻が重なる）', ex && bf && overlap([ex, bf]), ex && bf && { ex: [ex.start, ex.end], bf: [bf.start, bf.end] });
      ok('ふつうの回: role-pack の5本を同時に回した', overlap(rp), rp.map((c) => [c.name, c.start, c.end]));
      const kids = j ? j.children : [];
      const kc = (nm) => kids.find((c) => c.name === nm);
      ok('ふつうの回: prep.json の children でも extract と brief が重なる', kc('extract') && kc('brief') && kc('extract').start_ms < kc('brief').end_ms && kc('brief').start_ms < kc('extract').end_ms);
      ok('ふつうの回: 子の rc を prep.json の children に写した', kids.length === 8 && kids.every((c) => c.rc === 0), kids.map((c) => [c.name, c.rc]));
      ok('ふつうの回: 学び あり・ID・段8は --learn-dir', j && j.learnings.status === 'あり' && JSON.stringify(j.learnings.own_ids) === '["S-O-01"]' && JSON.stringify(j.learnings.active_ids) === '["L-T-02","S-E-03"]' && j.learnings.place_flag === '--learn-dir', j && j.learnings);
      ok('ふつうの回: role-pack の WARN を prep.json の warn に写した', j && j.warn.some((x) => x.startsWith('role-pack style: 上限を超えた')), j && j.warn);
      ok('ふつうの回: 作業フォルダに .md が無い', walk(w).every((f) => !isMd(f)), walk(w).filter(isMd));
      ok('ふつうの回: logs に子の標準出力と標準エラーを書いた', kids.every((c) => c.log_stdout && fs.existsSync(c.log_stdout) && c.log_stderr && fs.existsSync(c.log_stderr)));
    });
    // 2. 長文だけの回・--date
    step('長文だけ・--date', () => {
      const w = W('long-only');
      const r = run('long-only', ['--work', w, '--transcript', transcript, '--long-only', '--date', '2031-02-03']);
      const j = readJ(path.join(w, 'prep.json'));
      ok('長文だけ: rc 0', r.rc === 0, r.stdout);
      ok('長文だけ: themes の brief を作らない（memo・style・long-a・debate）', JSON.stringify(r.by('role-pack-').map((c) => c.name).sort()) === JSON.stringify(['role-pack-debate', 'role-pack-long-a', 'role-pack-memo', 'role-pack-style']) && !fs.existsSync(path.join(w, 'brief-themes.txt')), r.by('role-pack-').map((c) => c.name));
      ok('長文だけ: debate の brief は作る（問い1〜5 は長文だけの回も作る）', fs.existsSync(path.join(w, 'brief-debate.txt')) && j && j.briefs.debate && j.briefs.debate.rc === 0 && j.briefs.debate.stage === 3, j && j.briefs);
      ok('--date: calculate-next-date を回さず、その日を使う', r.by('calculate-next-date').length === 0 && j && j.date === '2031-02-03' && j.date_source === '--date');
      const ex = r.by('extract-recent-style')[0];
      ok('--date: extract の --exclude-date はその日', ex && ex.argv[1] === '2031-02-03', ex && ex.argv);
    });
    // 3. 学びが無い（brief rc 1）でも 0
    step('学びが無い(1)', () => {
      const w = W('no-learn');
      const r = run('no-learn', ['--work', w, '--transcript', transcript], { brief: 'rc1' });
      const j = readJ(path.join(w, 'prep.json'));
      ok('学びが無い(1): rc 0', r.rc === 0, r.stdout);
      ok('学びが無い(1): materials は【書き手へ渡す材料】・空行・無しの1行', readT(path.join(w, 'materials.txt')) === `${T.expectStyle}\n${NO_LEARN_LINE}\n`, readT(path.join(w, 'materials.txt')));
      ok('学びが無い(1): prep.json の parts は3つ（材料・空行・無しの1行）', j && j.materials && j.materials.parts.length === 3 && j.materials.parts[2].text === NO_LEARN_LINE, j && j.materials && j.materials.parts);
      ok('学びが無い(1): prep.json の learnings（brief_rc 1・段8は --no-record）', j && j.learnings.brief_rc === 1 && j.learnings.place_flag === '--no-record' && j.children.find((c) => c.name === 'brief').rc === 1, j && j.learnings);
      ok('学びが無い(1): reach-brief.txt は無い・role-pack は回った', !fs.existsSync(path.join(w, 'reach-brief.txt')) && r.by('role-pack-').length === 5);
    });
    // 4. 自分の表現と当てるがどちらも無し
    step('どちらも無し', () => {
      const w = W('empty-learn');
      const r = run('empty-learn', ['--work', w, '--transcript', transcript], { brief: 'empty' });
      const j = readJ(path.join(w, 'prep.json'));
      ok('どちらも無し: rc 0・materials は前置きと3節そのまま', r.rc === 0 && readT(path.join(w, 'materials.txt')) === `${T.expectStyle}\n${T.expectPre}${T.expectBriefEmpty}`, r.stdout);
      ok('どちらも無し: ID 無し・段8は --no-record', j && j.learnings.own_ids.length === 0 && j.learnings.active_ids.length === 0 && j.learnings.place_flag === '--no-record' && j.learnings.status === '自分の表現と当てるがどちらも無し', j && j.learnings);
    });
    // 4b. 「前回の測定（」の行が無い回は、前置きを「自分の表現（」の直前まで取る
    step('前回の測定が無い', () => {
      const w = W('no-since');
      const r = run('no-since', ['--work', w, '--transcript', transcript], { brief: 'nosince' });
      const j = readJ(path.join(w, 'prep.json'));
      const mat = readT(path.join(w, 'materials.txt'));
      const p = j && j.materials && j.materials.parts && j.materials.parts[2];
      ok('前回の測定が無い: rc 0・materials は前置き（自分の表現の直前まで）と3節', r.rc === 0 && mat === `${T.expectStyle}\n${T.expectPre}${T.expectBrief}`, { rc: r.rc, stdout: r.stdout, mat });
      ok('前回の測定が無い: prep.json の前置きは「自分の表現」の直前まで', !!p && p.kind === 'brief の前置き' && p.end === T.expectPre.length && String(p.until).includes('自分の表現'), p);
    });
    // 5. 子の rc の伝え方
    const childCases = [
      ['extract rc 2', { extract: 'rc2' }, 'extract', 'extract', 2],
      ['extract rc 1', { extract: 'rc1' }, 'extract', 'extract', 1],
      ['brief rc 2', { brief: 'rc2' }, 'brief', 'brief', 2],
      ['brief rc 3', { brief: 'rc3' }, 'brief', 'brief', 3],
      ['calculate rc 3', { calculate: 'rc3' }, 'calculate', 'calculate', 3],
      ['calculate の出力が JSON でない', { calculate: 'badjson' }, 'calculate', 'calculate', 0],
      ['calculate rc 0 で latestDate が日付でない', { calculate: 'nolatest' }, 'calculate', 'calculate', 0],
    ];
    for (const [label, cfg, stoppedAt, child, childRc] of childCases) step(`子の rc: ${label}`, () => {
      const w = W(label.replace(/[^A-Za-z0-9]+/g, '-'));
      const r = run(label.replace(/[^A-Za-z0-9]+/g, '-'), ['--work', w, '--transcript', transcript], cfg);
      const j = readJ(path.join(w, 'prep.json'));
      ok(`子の rc: ${label} → rc 2・止めた段 ${stoppedAt}・children に子の rc`, r.rc === 2 && j && j.stopped_at === stoppedAt && j.children.find((c) => c.name === child).rc === childRc && oneOut(r), { rc: r.rc, stdout: r.stdout, stopped: j && j.stopped_at });
      ok(`子の rc: ${label} → materials.txt を書かず role-pack を回さない`, !fs.existsSync(path.join(w, 'materials.txt')) && r.by('role-pack-').length === 0);
    });
    step('子の rc: role-pack', () => {
      const w = W('rp-fail');
      const r = run('rp-fail', ['--work', w, '--transcript', transcript], { rp_fail: 'style' });
      const j = readJ(path.join(w, 'prep.json'));
      ok('子の rc: role-pack style rc 2 → rc 2・止めた段 role-pack・ほかの役は rc 0', r.rc === 2 && j && j.stopped_at === 'role-pack' && j.briefs.style.rc === 2 && j.briefs.memo.rc === 0 && j.briefs['long-a'].rc === 0, { stdout: r.stdout, briefs: j && j.briefs });
    });
    step('子の rc: role-pack debate', () => {
      const w = W('rp-fail-debate');
      const r = run('rp-fail-debate', ['--work', w, '--transcript', transcript], { rp_fail: 'debate' });
      const j = readJ(path.join(w, 'prep.json'));
      ok('子の rc: role-pack debate rc 2 → rc 2・止めた段 role-pack・ほかの役は rc 0', r.rc === 2 && j && j.stopped_at === 'role-pack' && j.briefs.debate.rc === 2 && j.briefs.memo.rc === 0 && j.briefs.themes.rc === 0 && oneOut(r) && r.stdout.startsWith('prep rc=2 '), { stdout: r.stdout, briefs: j && j.briefs });
    });
    step('子の rc: role-pack debate（長文だけ）', () => {
      const w = W('rp-fail-debate-long');
      const r = run('rp-fail-debate-long', ['--work', w, '--transcript', transcript, '--long-only'], { rp_fail: 'debate' });
      const j = readJ(path.join(w, 'prep.json'));
      ok('子の rc: 長文だけの回も role-pack debate rc 2 → rc 2・止めた段 role-pack', r.rc === 2 && j && j.stopped_at === 'role-pack' && j.briefs.debate.rc === 2 && !j.briefs.themes, { stdout: r.stdout, briefs: j && j.briefs });
    });
    // 6. 見出しが無い・2回ある・順が違う → 推測せず 2
    const headCases = [
      ['brief に「当てる」の見出しが無い', { brief: 'nohead' }],
      ['brief に「自分の表現」の見出しが2回ある', { brief: 'duphead' }],
      ['brief に「当てない・外した」の見出しが無い', { brief: 'noend' }],
      ['brief の見出しの順が違う', { brief: 'order' }],
      ['brief の先頭の行が【届け方の学び】で始まらない', { brief: 'notop' }],
      ['brief の先頭の行が空行（【届け方の学び】が2行目）', { brief: 'blanktop' }],
      ['brief に「前回の測定」の行が2回ある', { brief: 'dupsince' }],
      ['brief の「前回の測定」の行が「自分の表現」より後', { brief: 'sincelate' }],
      ['style-report の1行目が【書き手へ渡す材料】でない', { extract: 'nomark' }],
      ['style-report に区切りの行が無い', { extract: 'nodelim' }],
      ['style-report に区切りの行が2回ある', { extract: 'twodelim' }],
    ];
    headCases.forEach(([label, cfg], i) => step(`見出し: ${label}`, () => {
      const w = W(`head-${i}`);
      const r = run(`head-${i}`, ['--work', w, '--transcript', transcript], cfg);
      const j = readJ(path.join(w, 'prep.json'));
      ok(`見出し: ${label} → rc 2・止めた段 materials・materials.txt を書かない`, r.rc === 2 && j && j.stopped_at === 'materials' && !fs.existsSync(path.join(w, 'materials.txt')), { rc: r.rc, stdout: r.stdout });
    }));
    // 7. .md を拒む・transcript が無い・引数の誤り（何も書かない）
    step('.md', () => {
      const w = W('md');
      const r = run('md', ['--work', w, '--transcript', transcript, '--out', path.join(w, 'prep.md')]);
      ok('.md: --out に .md → rc 2・作業フォルダを作らない', r.rc === 2 && !fs.existsSync(w) && r.calls.length === 0, r.stdout);
      const w2 = W('md-work.md');
      const r2 = run('md-work', ['--work', w2, '--transcript', transcript]);
      ok('.md: --work の名前が .md → rc 2', r2.rc === 2 && !fs.existsSync(w2), r2.stdout);
    });
    step('transcript', () => {
      const w = W('no-transcript-file');
      const r = run('no-transcript-file', ['--work', w, '--transcript', path.join(root, 'none.txt')]);
      ok('transcript: ファイルが無い → rc 2・作業フォルダを作らない・子を回さない', r.rc === 2 && !fs.existsSync(w) && r.calls.length === 0, r.stdout);
      const w2 = W('no-transcript-arg');
      const r2 = run('no-transcript-arg', ['--work', w2]);
      ok('transcript: --transcript も --no-transcript も無い → rc 2', r2.rc === 2 && !fs.existsSync(w2), r2.stdout);
      const w3 = W('both');
      const r3 = run('both', ['--work', w3, '--transcript', transcript, '--no-transcript']);
      ok('transcript: --transcript と --no-transcript を一緒に → rc 2', r3.rc === 2 && !fs.existsSync(w3), r3.stdout);
      const w4 = W('no-transcript');
      const r4 = run('no-transcript', ['--work', w4, '--no-transcript']);
      const j4 = readJ(path.join(w4, 'prep.json'));
      ok('transcript: --no-transcript → rc 0・transcript.txt は空・WARN', r4.rc === 0 && fs.existsSync(path.join(w4, 'transcript.txt')) && fs.statSync(path.join(w4, 'transcript.txt')).size === 0 && j4 && j4.warn.some((x) => x.includes('--no-transcript')), r4.stdout);
    });
    step('引数', () => {
      const r = run('bogus', ['--work', W('bogus'), '--transcript', transcript, '--bogus']);
      ok('引数: 知らない引数 → rc 2', r.rc === 2 && !fs.existsSync(W('bogus')), r.stdout);
      const r2 = run('bad-date', ['--work', W('bad-date'), '--transcript', transcript, '--date', '2031/01/02']);
      ok('引数: --date の形が違う → rc 2', r2.rc === 2, r2.stdout);
      const r3 = run('out-outside', ['--work', W('out-outside'), '--transcript', transcript, '--out', path.join(root, 'prep.json')]);
      ok('引数: --out が作業フォルダの外 → rc 2', r3.rc === 2 && !fs.existsSync(path.join(root, 'prep.json')), r3.stdout);
      const vault = path.join(root, 'vault');
      fs.mkdirSync(path.join(vault, '.obsidian'), { recursive: true });
      const r4 = run('vault', ['--work', path.join(vault, 'w'), '--transcript', transcript]);
      ok('引数: 作業フォルダがボルトの中 → rc 2・作らない', r4.rc === 2 && !fs.existsSync(path.join(vault, 'w')), r4.stdout);
      const r5 = run('in-skill', ['--work', path.join(fake, 'w'), '--transcript', transcript]);
      ok('引数: 作業フォルダがプラグインのフォルダの中 → rc 2・作らない', r5.rc === 2 && !fs.existsSync(path.join(fake, 'w')), r5.stdout);
      // XLP_VAULT_ROOT の下は .obsidian が無くてもボルトの中
      const vaultEnv = path.join(root, 'vault-env');
      fs.mkdirSync(vaultEnv, { recursive: true });
      const r6 = run('vault-env', ['--work', path.join(vaultEnv, 'w'), '--transcript', transcript], {}, { env: { XLP_VAULT_ROOT: vaultEnv } });
      ok('引数: 作業フォルダが XLP_VAULT_ROOT の下 → rc 2・作らない', r6.rc === 2 && !fs.existsSync(path.join(vaultEnv, 'w')) && r6.stdout.includes('ボルトの中'), r6.stdout);
      // 出力先も 00ネタも推測しない（決まらないときは段 args で 2。作業フォルダも作らず、子も回さない）
      const r7 = run('no-out', ['--work', W('no-out'), '--transcript', transcript], {}, { env: { XLP_OUTPUT_DIR: '' } });
      ok('引数: --x-dir も XLP_OUTPUT_DIR も XLP_VAULT_ROOT も無い → rc 2・作らない・子を回さない', r7.rc === 2 && !fs.existsSync(W('no-out')) && r7.calls.length === 0 && r7.stdout.includes('出力先'), r7.stdout);
      const r8 = run('no-neta', ['--work', W('no-neta'), '--transcript', transcript], {}, { noNeta: true });
      ok('引数: --neta-file も --x-dir も XLP_NETA_FILE も XLP_VAULT_ROOT も無い → rc 2・作らない・子を回さない', r8.rc === 2 && !fs.existsSync(W('no-neta')) && r8.calls.length === 0 && r8.stdout.includes('00ネタ'), r8.stdout);
      const r9 = run('no-neta-date', ['--work', W('no-neta-date'), '--transcript', transcript, '--date', '2031-01-02'], {}, { noNeta: true });
      ok('引数: --date の回は 00ネタを解かない → rc 0・calculate を回さない', r9.rc === 0 && r9.by('calculate-next-date').length === 0, r9.stdout);
      const vaultCfg = path.join(root, 'vault-cfg');
      const r10 = run('neta-env', ['--work', W('neta-env'), '--transcript', transcript], {}, { noNeta: true, env: { XLP_VAULT_ROOT: vaultCfg } });
      const c10 = r10.by('calculate-next-date')[0];
      ok('引数: 00ネタの既定は XLP_VAULT_ROOT/05_Project/X/ の 00ネタ（output-config.json の paths.netaFile）', r10.rc === 0 && c10 && JSON.stringify(c10.argv) === JSON.stringify(['--neta-file', path.join(vaultCfg, '05_Project', 'X', NETA_NAME)]), c10 && c10.argv);
    });
    // 8. 前の回の出力がある・--overwrite・上書きの回に古い出力を残さない
    step('前の回', () => {
      const w = W('again');
      const r1 = run('again-1', ['--work', w, '--transcript', transcript]);
      const before = fs.existsSync(path.join(w, 'prep.json')) ? sha256(fs.readFileSync(path.join(w, 'prep.json'))) : null;
      const r2 = run('again-2', ['--work', w, '--transcript', transcript]);
      const after = fs.existsSync(path.join(w, 'prep.json')) ? sha256(fs.readFileSync(path.join(w, 'prep.json'))) : null;
      ok('前の回: 1回目 rc 0・2回目（--overwrite なし）rc 2・prep.json は変えない・子を回さない', r1.rc === 0 && r2.rc === 2 && before && before === after && r2.calls.length === 0 && r2.stdout.includes('--overwrite'), r2.stdout);
      const r3 = run('again-3', ['--work', w, '--transcript', transcript, '--overwrite'], { brief: 'rc1' });
      ok('前の回: --overwrite → rc 0・学びが無い回は古い reach-brief.txt を残さない', r3.rc === 0 && !fs.existsSync(path.join(w, 'reach-brief.txt')) && readT(path.join(w, 'materials.txt')) === `${T.expectStyle}\n${NO_LEARN_LINE}\n`, r3.stdout);
      const wt = W('transcript-in-work');
      fs.mkdirSync(wt, { recursive: true });
      fs.writeFileSync(path.join(wt, 'transcript.txt'), transcriptText);
      const r4 = run('transcript-in-work', ['--work', wt, '--transcript', path.join(wt, 'transcript.txt')]);
      const j4 = readJ(path.join(wt, 'prep.json'));
      ok('前の回: 作業フォルダの transcript.txt をそのまま渡す回は前の回の出力に数えない', r4.rc === 0 && j4 && j4.transcript.copied === false && readT(path.join(wt, 'transcript.txt')) === transcriptText, r4.stdout);
    });
    // 9. --x-dir と --no-collect を子へ渡す
    step('--x-dir・--no-collect', () => {
      const w = W('x-dir');
      const xd = path.join(root, 'xdir');
      const r = run('x-dir', ['--work', w, '--transcript', transcript, '--x-dir', xd, '--no-collect'], {}, { env: { XLP_OUTPUT_DIR: '' } });
      const ex = r.by('extract-recent-style')[0];
      const bf = r.by('reach-learnings')[0];
      ok('--x-dir・--no-collect: extract に --dir と --no-collect、brief に --dir だけ（XLP_OUTPUT_DIR が無くても --x-dir で回る）', r.rc === 0 && ex && bf
        && JSON.stringify(ex.argv) === JSON.stringify(['--exclude-date', '2031-01-02', '--report', path.join(w, 'style-report.txt'), '--dir', xd, '--no-collect'])
        && JSON.stringify(bf.argv) === JSON.stringify(['brief', '--out', path.join(w, 'reach-brief.txt'), '--dir', xd]), { ex: ex && ex.argv, bf: bf && bf.argv });
    });
    // 10. --work を省くと os.tmpdir() の下に作る
    step('動画と問い合わせ先の案内', () => {
      const V = 'https://youtu.be/abcDEF12345?openExternalBrowser=1';
      const Q = 'https://example.com/contact/';
      const xl = path.join(root, 'X-links');
      fs.mkdirSync(path.join(xl, '_style'), { recursive: true });
      fs.writeFileSync(path.join(xl, '_style', 'crosslinks.json'), JSON.stringify({ schema: 'x-longpost-crosslinks/1', video: { enabled: true }, contact: { url: Q } }));
      const yt = path.join(root, 'src-yt.txt');
      fs.writeFileSync(yt, `# 題名\n\n${V}\n\n## 文字起こし\n本文です。\n`);
      const plain = `${T.expectStyle}\n${T.expectPre}${T.expectBrief}`;
      const env = { XLP_OUTPUT_DIR: xl };
      const w1 = W('links');
      const r1 = run('links', ['--work', w1, '--transcript', yt], {}, { env });
      const j1 = readJ(path.join(w1, 'prep.json'));
      const m1 = readT(path.join(w1, 'materials.txt')) || '';
      const l1 = readJ(path.join(w1, 'crosslinks.json'));
      ok('案内: 設定が有効なら crosslinks.json に2つの URL を書く', r1.rc === 0 && l1 && l1.video.url === V && l1.contact.url === Q, { rc: r1.rc, l1, out: r1.stdout });
      ok('案内: materials.txt は今までの中身の後ろに URL の節が続く', m1.startsWith(plain + '\n【動画とホームページへの案内】') && m1.includes(V) && m1.includes(Q), m1);
      ok('案内: brief-vars.json のキーは work と materials のまま', JSON.stringify(Object.keys(readJ(path.join(w1, 'brief-vars.json')) || {})) === '["work","materials"]');
      ok('案内: URL がある回は省いた知らせを出さない', j1 && !j1.warn.some((x) => /省く/.test(x)), j1 && j1.warn);
      // 同じ作業フォルダで URL の無い文字起こしに替えて回し直すと、前の URL は残らない
      const r2 = run('links-none', ['--work', w1, '--transcript', transcript, '--overwrite'], {}, { env });
      const j2 = readJ(path.join(w1, 'prep.json'));
      const l2 = readJ(path.join(w1, 'crosslinks.json'));
      ok('案内: URL の無い回は止めずに理由を warn に残し、前の回の URL を残さない', r2.rc === 0 && l2 && l2.video.url === null && j2.warn.some((x) => x.startsWith('動画の案内は省く')) && !(readT(path.join(w1, 'materials.txt')) || V).includes(V), { rc: r2.rc, l2, warn: j2 && j2.warn, out: r2.stdout });
      // 冒頭に URL だけの行が無く、本文の文の中にだけある回（12-29 の回の形）
      const ytBody = path.join(root, 'src-yt-body.txt');
      const said = `X告知: 動画はこちら ${V} です。`;
      fs.writeFileSync(ytBody, `# 題名\n\n## 文字起こし\n本文です。\n${said}\n`);
      const w5 = W('links-body');
      const r5 = run('links-body', ['--work', w5, '--transcript', ytBody], {}, { env });
      const j5 = readJ(path.join(w5, 'prep.json'));
      const l5 = readJ(path.join(w5, 'crosslinks.json'));
      const m5 = readT(path.join(w5, 'materials.txt')) || '';
      ok('案内: 冒頭に無く本文の文の中にだけ URL がある回は、それを使い、拾った行を crosslinks.json と warn に残す（省いた知らせは出さない）',
        r5.rc === 0 && l5 && l5.video.url === V && l5.video.from === 'body' && l5.video.line === 5 && l5.video.line_text === said
        && j5 && j5.crosslinks.video.from === 'body' && j5.warn.some((x) => x.startsWith('動画の URL は文字起こしの冒頭に無く、5行目') && x.endsWith(said)) && !j5.warn.some((x) => /省く/.test(x))
        && m5.includes(`${V}（1字も変えずに、これだけの行にする。文字起こしの冒頭に URL だけの行が無いので、5行目の文の中から拾った）`),
        { rc: r5.rc, l5, warn: j5 && j5.warn, out: r5.stdout });
      // 200字を超える行: line_text は URL の前後を残して両側に … を付けた202字になる。warn の末尾はそれと1字も違わない
      // （201字だと、200字で切って … を足した形と偶然同じになるので、202字になる長さにしてある）
      const ytLong = path.join(root, 'src-yt-long.txt');
      fs.writeFileSync(ytLong, `# 題名\n\n## 文字起こし\n本文です。\n${'あ'.repeat(300)}${V}${'い'.repeat(300)}\n`);
      const w6 = W('links-long');
      const r6 = run('links-long', ['--work', w6, '--transcript', ytLong], {}, { env });
      const j6 = readJ(path.join(w6, 'prep.json'));
      const l6 = readJ(path.join(w6, 'crosslinks.json'));
      const lt6 = l6 && l6.video && l6.video.line_text;
      ok('案内: 200字を超える行から拾った回も、warn の行の末尾は crosslinks.json の video.line_text と同じ',
        r6.rc === 0 && l6 && l6.video.url === V && l6.video.from === 'body' && Array.from(lt6 || '').length === 202
        && j6 && j6.warn.some((x) => x.startsWith('動画の URL は文字起こしの冒頭に無く、5行目') && x.endsWith(`）: ${lt6}`)),
        { rc: r6.rc, line_text: lt6, warn: j6 && j6.warn, out: r6.stdout });
      const w3 = W('links-off');
      const r3 = run('links-off', ['--work', w3, '--transcript', yt]);
      ok('案内: 設定が無い出力先では crosslinks.json を書かず、materials.txt も今までと同じ', r3.rc === 0 && !fs.existsSync(path.join(w3, 'crosslinks.json')) && readT(path.join(w3, 'materials.txt')) === plain, { rc: r3.rc, out: r3.stdout });
      fs.writeFileSync(path.join(xl, '_style', 'crosslinks.json'), '{');
      const r4 = run('links-bad', ['--work', W('links-bad'), '--transcript', yt], {}, { env });
      ok('案内: 設定が JSON でなければ初期値に落とさず rc 2', r4.rc === 2 && /動画と問い合わせ先の設定を読めない/.test(r4.stdout), r4.stdout);
    });
    step('--work なし', () => {
      const r = run('auto-work', ['--transcript', transcript]);
      const m = /作業フォルダ (\S+) \|/.exec(r.stdout);
      const w = m ? m[1] : null;
      ok('--work なし: os.tmpdir() の下に xlp-work-<作成日>- で作る', r.rc === 0 && w && path.basename(w).startsWith('xlp-work-2031-01-02-') && fs.existsSync(path.join(w, 'prep.json')), r.stdout);
      if (w && path.basename(w).startsWith('xlp-work-') && isInside(fs.realpathSync(os.tmpdir()), fs.realpathSync(w))) fs.rmSync(w, { recursive: true, force: true });
    });
  } catch (e) {
    ok('selftest が最後まで回る', false, String((e && e.stack) || e));
  }
  const failed = results.filter((x) => !x.ok);
  const report = path.join(root, 'selftest.json');
  fs.writeFileSync(report, JSON.stringify({ tool: 'prep selftest', root, at: isoLocal(new Date()), passed: results.length - failed.length, total: results.length, results }, null, 2) + '\n');
  const keep = keepDir || failed.length > 0;
  if (!keep) fs.rmSync(root, { recursive: true, force: true });
  process.stdout.write(`prep selftest ${failed.length ? 'FAIL' : 'PASS'} ${results.length - failed.length}/${results.length} | ${keep ? report : '一時フォルダは消した（残すなら selftest --keep）'}\n`);
  for (const f of failed) process.stdout.write(`FAIL ${f.name}: ${oneLine(JSON.stringify(f.detail), 400)}\n`);
  return failed.length ? 1 : 0;
}

if (require.main === module) {
  (async () => {
    try {
      process.exitCode = process.argv[2] === 'selftest' ? selftest(process.argv.includes('--keep')) : await runPrep(process.argv.slice(2));
    } catch (e) {
      process.stdout.write(`prep rc=2 想定外のエラー: ${oneLine((e && e.stack) || e)}\n`);
      process.exitCode = 2;
    }
  })();
}

module.exports = { cutStyle, cutBrief, idsOf, STYLE_DELIM, NO_LEARN_LINE };
