#!/usr/bin/env node
'use strict';
/**
 * xl-check.js — X長文投稿の仕上げ検査7本を同時に回し、結果を1つの JSON にまとめる
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/xl-check.js --file <投稿ファイルの絶対パス> [--long-only] [--out <summary.json>]
 *        [--crosslinks <作業フォルダの crosslinks.json | 文字起こしのファイル>]
 *
 * 呼ぶスクリプトは本ファイルと同じフォルダ（__dirname）から解く。作業ディレクトリには依らない。
 * 判定の中身は変えない。7本は今のまま呼ぶだけで、7本の側には手を入れない。
 *   1. verify-longpost.js --file <f> --out <verify.txt> [--long-only]
 *        rc 0/1/2。FAIL 件数・FAIL の項目・L7/L8 の A/B 字数を拾う
 *   2. check-recent-style.js --file <f> --out <crs.txt>
 *        rc 0/1/2。末尾の「FAIL件数: N / WARN件数: M」を拾う。不合格は FAIL が1件以上か、投稿1〜8 の V3 の WARN が1件以上
 *        （skills/run-x-longpost-create/SKILL.md の仕上げの完了条件と同じ）。ほかの WARN（P・R・L・E・K・Y・X）は notes に載せるだけで合否に使わない
 *   3. 投稿9の 400〜499字: count-chars.js は呼ばない。verify-longpost.js の「S3-9文字数」の行（短文セクションの9個目の
 *        ブロックを空白を除いて数え、400-499 と比べる。count-chars.js の withoutSpaces と同じ数え方）で決める。
 *        投稿9の切り出しが呼ぶ側の仕事になり、同じ字数を2か所で数えることになるため。--long-only では飛ばす
 *        （count-chars.js は範囲外で終了コード1（validation.isValid も false）。呼ぶ形に変えるときは、その1を
 *        「範囲外（判定結果）」として不合格に読み、2（引数の誤り）・3（ファイルが読めない）だけを回せなかったに数える）
 *   4. validate-headings.js --file <f> --strict-h2-count
 *        rc 0/1（違反あり）/それ以外は回せなかった。見出し2の個数（H5）が 3〜8 を外れたら FAIL にする
 *        （本 plugin は validate-headings を常に --strict-h2-count で回す。skills/ref-x-longpost-canon/SKILL.md の見出し2の個数の行）。
 *        --title は渡さない（題名を持たないため）。H8 は呼ぶ側が --title を付けて別に1回回す
 *   5. check-no-emoji.js --file <f>          rc 0/1（絵文字あり）/2。JSON {ok,count}
 *   6. reach-learnings.js variety --file <f> --out <variety.txt>
 *        WARN があっても rc 0。合否には使わず（gate=false）、warn の件数をまとめに載せるだけ（人が見て直す項目）
 *   7. format-blocks.js --file <f> --check --out <blocks.txt>
 *        --check は必ず付ける（外すとファイルを書き換える）。目安（塊あたり行数など）を外れても rc 0 のままなので、
 *        目安の外れは notes に載せるだけで合否に使わない（同じ値の合否は verify の BR1〜BR7 が持つ）。
 *        rc 1 は閉じていない区切り線・長文Aの節が見つからないなど、測れない形 → 不合格
 *   （8. --crosslinks を渡した回だけ）check-crosslinks.js --file <f> --links <.json> か --transcript <それ以外> [--long-only]
 *        rc 0/1（決めた場所に動画・問い合わせの案内が無い）/2。URL の無い回・設定が無効の回は「省いた」（skip）で、不合格にしない。
 *        C6〜C8 の WARN は notes に載せるだけ。--crosslinks を渡さない回は起動もせず、まとめ・標準出力・rc は7本の回と同じ
 *
 * 全体の終了コード: 0=全部合格 / 1=どれか不合格 / 2=回せなかった検査がある（1 より優先）
 *   検査の前後で対象ファイルの sha256 が変わったときも 2（測っている間に書き換わった。判定が混ざる）
 * 標準出力: 1行の要約と、不合格・回せなかった検査名だけ。詳細はまとめ JSON とレポートを見る
 * レポートは os.tmpdir() の下の作業フォルダ（xl-check-XXXXXX）に置く。拡張子 .md は使わない（Obsidian の同期が消す）
 * 本物のデータ（<出力先>/_style・<出力先>/_reach。出力先は lib/xlp-paths.js の outputDir）は書かない。呼ぶのは読むだけのサブコマンドだけ
 *
 * values_line（まとめ JSON の一番上の階層。1行の文字列で改行を含めない。判定には使わない）:
 *   見直し役へ「わかっている値（測り直さない）」として渡す値。skills/run-x-longpost-create/references/fast-path-roles.md
 *   §5.3〜5.5 の雛形の「わかっている値（…）: 」の後ろに
 *   そのまま入れて読める形にしてある。assemble.js が brief-vars-rv.json の xl_values に、apply-review.js が同じキーに写す。
 *   項目は「、」でつなぎ、この順に並べる:
 *     rc=<rc>（<合格 | 不合格: 検査名・… | 回せなかった: 検査名・…>）
 *     verify-longpost FAIL <N>件
 *     check-recent-style FAIL <N>件・WARN <M>件（うちV3 <K>件）
 *     variety WARN <N>件
 *     長文A <N>字                                 （verify の L7 の字数）
 *     投稿9 <N>字[（範囲外）]                      （verify の S3-9 の字数。範囲は 400-499）
 *     投稿1〜8 1=<N>字[（範囲外）]・2=<N>字・…・8=<N>字（verify の S3-1〜S3-8 の字数。範囲は 180-220）
 *   --long-only の回は、投稿9 と投稿1〜8 の2項目の代わりに「長文だけの回（投稿9・投稿1〜8 の値なし）」を置く
 *   その次に、賛否・問いかけ短文の字数を置く（--long-only の回も置く）:
 *     賛否短文 1=<N>字[（範囲外）]・2=<N>字・…・5=<N>字（verify の Q5 の字数。範囲は 20-90。正本は references/debate-post-formats.md §4）
 *     節が無いファイル（verify が「INFO Q0-賛否の節:」の行を出した。1.10.0 より前のもの）は「賛否短文 節なし」、Q5 の行が読めなければ「賛否短文 不明」
 *   --crosslinks を渡した回だけ、最後に案内の検査の件数を置く:
 *     check-crosslinks FAIL <N>件・WARN <M>件（全部を省いた回は「check-crosslinks 省いた」）
 *   検査名は verify-longpost・check-recent-style・投稿9の字数・validate-headings・check-no-emoji・reach-learnings variety・
 *   format-blocks・測っている間にファイルが変わった。rc=2 で不合格の検査もあるときは「回せなかった: …／不合格: …」
 *   読めなかった値は「不明」と書く。< と > は〈 〉に置き換える（role-pack.js の雛形の穴と取り違えないため）
 *   引数の誤りなどで検査を回す前に止まったときは「rc=2（回せなかった: <理由>）」だけ
 *   例: rc=1（不合格: check-recent-style）、verify-longpost FAIL 0件、check-recent-style FAIL 0件・WARN 2件（うちV3 1件）、
 *       variety WARN 0件、長文A 2104字、投稿9 452字、投稿1〜8 1=198字・2=203字・3=187字・4=210字・5=199字・6=215字・7=192字・8=226字（範囲外）、
 *       賛否短文 1=47字・2=34字・3=48字・4=46字・5=27字
 *       （実際は1行。ここでは折り返している）
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawn } = require('child_process');

const HERE = __dirname;
const TIMEOUT_MS = 180000;
const POST9_RANGE = [400, 499];

function parseArgs(argv) {
  const o = { file: null, out: null, crosslinks: null, longOnly: false, help: false, bad: [] };
  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--file' && argv[i + 1] !== undefined) o.file = argv[++i];
    else if (a === '--out' && argv[i + 1] !== undefined) o.out = argv[++i];
    else if (a === '--crosslinks' && argv[i + 1] !== undefined) o.crosslinks = argv[++i];
    else if (a === '--long-only') o.longOnly = true;
    else if (a === '-h' || a === '--help') o.help = true;
    else o.bad.push(a);
  }
  return o;
}

const USAGE = 'usage: node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/xl-check.js --file <path> [--long-only] [--out <summary.json>] [--crosslinks <crosslinks.json|文字起こし>]';
const sha256 = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const readIf = (p) => { try { return fs.readFileSync(p, 'utf8'); } catch (_) { return null; } };
const parseJson = (s) => { try { return JSON.parse(s); } catch (_) { return null; } };
const lines = (s) => (s || '').split('\n');

/** 1本を起動し、終わるまでの ms と出力を返す（同時に走らせるため Promise で返す） */
function run(name, script, args, work) {
  return new Promise((resolve) => {
    const t0 = process.hrtime.bigint();
    let stdout = '';
    let stderr = '';
    let spawnErr = null;
    let timedOut = false;
    const child = spawn(process.execPath, [path.join(HERE, script), ...args], { cwd: work, stdio: ['ignore', 'pipe', 'pipe'] });
    child.stdout.setEncoding('utf8');
    child.stderr.setEncoding('utf8');
    child.stdout.on('data', (d) => { stdout += d; });
    child.stderr.on('data', (d) => { stderr += d; });
    const timer = setTimeout(() => { timedOut = true; child.kill('SIGKILL'); }, TIMEOUT_MS);
    child.on('error', (e) => { spawnErr = String(e && e.message || e); });
    child.on('close', (code, signal) => {
      clearTimeout(timer);
      const ms = Number((process.hrtime.bigint() - t0) / 1000000n);
      const so = path.join(work, `${name}.stdout.txt`);
      const se = path.join(work, `${name}.stderr.txt`);
      fs.writeFileSync(so, stdout);
      fs.writeFileSync(se, stderr);
      resolve({ rc: code, signal, timedOut, spawnErr, stdout, stderr, ms, stdoutPath: so, stderrPath: se });
    });
  });
}

const ERR = (reason, extra = {}) => ({ status: 'error', reason, ...extra });
const ranOk = (r, okCodes) => !r.timedOut && !r.spawnErr && okCodes.includes(r.rc);
const whyNot = (r) => (r.timedOut ? `${TIMEOUT_MS}ms で打ち切り` : r.spawnErr ? `起動できない: ${r.spawnErr}`
  : `終了コード ${r.rc}${r.signal ? `（${r.signal}）` : ''}: ${(r.stderr || '').trim().split('\n')[0] || '(stderr なし)'}`);

// ---------------------------------------------------------------- 各検査の読み方
function evalVerify(r, rep) {
  if (!ranOk(r, [0, 1])) return ERR(whyNot(r));
  const txt = readIf(rep);
  if (txt === null) return ERR('レポートが無い');
  const m = txt.match(/^FAIL件数: (\d+)$/m);
  if (!m) return ERR('レポートに「FAIL件数:」の行が無い');
  const fail = Number(m[1]);
  const failLines = lines(txt).filter((l) => /^FAIL /.test(l));
  if (failLines.length !== fail) return ERR(`FAIL の行 ${failLines.length} と FAIL件数 ${fail} が食い違う`);
  if ((r.rc === 0) !== (fail === 0)) return ERR(`終了コード ${r.rc} と FAIL件数 ${fail} が食い違う`);
  const chars = (id) => {
    const l = lines(txt).find((x) => new RegExp(`^(PASS|FAIL) ${id}-[^:]*: (\\d+)字`).test(x));
    return l ? Number(l.match(/: (\d+)字/)[1]) : null;
  };
  return {
    status: fail ? 'fail' : 'pass',
    counts: {
      fail,
      pass: lines(txt).filter((l) => /^PASS /.test(l)).length,
      skipped: lines(txt).filter((l) => /^対象外 /.test(l)).length,
      a_chars: chars('L7'),
      b_chars: chars('L8'),
    },
    items: failLines.map((l) => l.replace(/^FAIL /, '').split(':')[0]),
  };
}

/** 投稿9の字数は verify の S3-9 の行で決める（count-chars.js は呼ばない。理由は冒頭のコメント） */
function evalPost9(verifyRes, rep, longOnly) {
  if (longOnly) return { status: 'skip', reason: '--long-only（投稿9なし）' };
  if (verifyRes.status === 'error') return ERR('verify-longpost.js が回せなかったので S3-9 を読めない');
  const l = lines(readIf(rep)).find((x) => /^(PASS|FAIL|対象外) S3-9文字数/.test(x));
  if (!l) return { status: 'fail', reason: '投稿9が無い（verify に S3-9 の行なし。S1・S2 を見る）', counts: { chars: null } };
  const m = l.match(/^(PASS|FAIL|対象外) S3-9文字数: (\d+)字 \((\d+)-(\d+)\)/);
  if (!m) return ERR(`S3-9 の行の形が読めない: ${l}`);
  if (m[1] === '対象外') return ERR('--long-only でないのに S3-9 が対象外になっている');
  const [min, max] = [Number(m[3]), Number(m[4])];
  if (min !== POST9_RANGE[0] || max !== POST9_RANGE[1]) return ERR(`S3-9 の範囲が ${min}-${max}（想定 ${POST9_RANGE.join('-')}）。verify の仕様が変わった`);
  return { status: m[1] === 'PASS' ? 'pass' : 'fail', counts: { chars: Number(m[2]), min, max }, items: m[1] === 'PASS' ? [] : ['S3-9'], source: l };
}

function evalCrs(r, rep) {
  if (!ranOk(r, [0, 1])) return ERR(whyNot(r));
  const txt = readIf(rep);
  if (txt === null) return ERR('レポートが無い');
  const all = [...txt.matchAll(/FAIL件数: (\d+) \/ WARN件数: (\d+)/g)];
  if (!all.length) return ERR('レポートに「FAIL件数: N / WARN件数: M」の行が無い');
  const [, f, w] = all[all.length - 1];
  const fail = Number(f);
  const warn = Number(w);
  if ((r.rc === 0) !== (fail === 0)) return ERR(`終了コード ${r.rc} と FAIL件数 ${fail} が食い違う`);
  const marks = lines(txt).map((l) => l.match(/^(FAIL|WARN) ([^:]+):/)).filter(Boolean);
  if (marks.filter((m) => m[1] === 'WARN').length !== warn) return ERR(`WARN の行と WARN件数 ${warn} が食い違う`);
  // 合否は skills/run-x-longpost-create/SKILL.md の仕上げの完了条件のとおり: FAIL 0 かつ投稿1〜8 の V3 の WARN 0。ほかの WARN（P・R・L・E・K・Y・X）は表示だけ
  const v3 = marks.filter((m) => m[1] === 'WARN' && m[2] === 'V3').length;
  const items = marks.filter((m) => m[1] === 'FAIL' || m[2] === 'V3').map((m) => `${m[1]} ${m[2]}`);
  const notes = marks.filter((m) => m[1] === 'WARN' && m[2] !== 'V3').map((m) => `WARN ${m[2]}（表示だけ。合否に使わない）`);
  return {
    status: fail || v3 ? 'fail' : 'pass',
    counts: { fail, warn, v3_warn: v3 },
    items,
    ...(notes.length ? { notes } : {}),
    ...(v3 && !fail ? { reason: '投稿1〜8 の V3 の WARN が1件以上（0件にしないと完成と呼べない）' } : {}),
  };
}

function evalHeadings(r) {
  if (!ranOk(r, [0, 1])) return ERR(whyNot(r));
  const j = parseJson(r.stdout);
  if (!j || typeof j.ok !== 'boolean') return ERR('標準出力の JSON が読めない');
  if (j.ok !== (r.rc === 0)) return ERR(`終了コード ${r.rc} と ok=${j.ok} が食い違う`);
  const bad = (j.checks || []).filter((c) => c && c.ok === false);
  return { status: j.ok ? 'pass' : 'fail', counts: { violations: bad.length, h2: j.h2Count ?? null }, items: bad.map((c) => c.id) };
}

function evalEmoji(r) {
  if (!ranOk(r, [0, 1])) return ERR(whyNot(r));
  const j = parseJson(r.stdout);
  if (!j || typeof j.ok !== 'boolean' || typeof j.count !== 'number') return ERR('標準出力の JSON が読めない');
  if (j.ok !== (r.rc === 0) || j.ok !== (j.count === 0)) return ERR(`終了コード ${r.rc}・ok=${j.ok}・count=${j.count} が食い違う`);
  return { status: j.ok ? 'pass' : 'fail', counts: { count: j.count } };
}

function evalVariety(r) {
  if (!ranOk(r, [0])) return ERR(whyNot(r));
  const j = parseJson(r.stdout.trim());
  if (!j || typeof j.warn !== 'number') return ERR('標準出力の JSON に warn が無い');
  return {
    status: 'pass',
    counts: { warn: j.warn, note: j.note ?? null, prev_files: j.prev_files ?? null, units: j.units ?? null },
    ...(j.warn ? { reason: `WARN ${j.warn}件（止めない。人が見て直す）` } : {}),
  };
}

function evalBlocks(r, rep) {
  if (r.timedOut || r.spawnErr || (r.rc !== 0 && r.rc !== 1)) return ERR(whyNot(r));
  if (r.rc === 1) return { status: 'fail', reason: (r.stderr || '').trim().split('\n')[0] || '終了コード 1' };
  const txt = readIf(rep);
  if (txt === null) return ERR('レポートが無い');
  if (!txt.startsWith('[check] 書き換えなし')) return ERR('レポートが「[check] 書き換えなし」で始まらない');
  const counts = {};
  const notes = [];
  // 塊あたり行数（目安はレポートの目安の行から読む。xl-check に値を持たない）
  const ranges = {};
  for (const m of txt.matchAll(/(短文|長文A|長文B) 塊あたり([\d.]+)-([\d.]+)行/g)) ranges[m[1]] = [Number(m[2]), Number(m[3])];
  for (const label of ['短文', '長文A', '長文B']) {
    const m = txt.match(new RegExp(`^${label}: 塊数=(\\d+) 塊あたり行数=([\\d.]+) 1行平均=([\\d.]+)字 最大=(\\d+)字 1行2文以上=(\\d+)`, 'm'));
    if (!m) continue;
    const per = Number(m[2]);
    counts[label] = { paras: Number(m[1]), per_para: per, avg: Number(m[3]), max: Number(m[4]), multi: Number(m[5]) };
    const g = ranges[label];
    if (g && (per < g[0] || per > g[1])) notes.push(`${label} 塊あたり行数 ${per}（目安 ${g[0]}-${g[1]}）`);
  }
  // 短文の投稿1〜8（1行平均・最大字数）
  const pm = txt.match(/^短文 投稿1〜8（投稿番号:1行平均\/最大字数）: (.+)$/m);
  const am = txt.match(/1行平均(\d+)-(\d+)字（目安[^）]*）\/ 最大(\d+)字/);
  if (pm && am) {
    const [lo, hi, mx] = [Number(am[1]), Number(am[2]), Number(am[3])];
    for (const t of pm[1].trim().split(/\s+/)) {
      const m = t.match(/^(\d+):([\d.]+|-)\/(\d+)$/);
      if (!m || m[2] === '-') continue;
      const [avg, max] = [Number(m[2]), Number(m[3])];
      if (avg < lo || avg > hi || max > mx) notes.push(`投稿${m[1]} 1行平均${avg}字/最大${max}字（目安 ${lo}-${hi}字 / ${mx}字以下）`);
    }
  }
  counts.outside = notes.length;
  return { status: 'pass', counts, ...(notes.length ? { notes } : {}) };
}

/** check-crosslinks（--crosslinks を渡した回だけ）。案内を省いた項目は不合格にせず、理由を notes に残す */
function evalCrosslinks(r) {
  if (!ranOk(r, [0, 1])) return ERR(whyNot(r));
  const j = parseJson(r.stdout);
  if (!j || !Array.isArray(j.checks) || typeof j.ok !== 'boolean') return ERR('標準出力の JSON が読めない');
  const of = (st) => j.checks.filter((c) => c.status === st);
  const fails = of('fail');
  if (j.ok !== (r.rc === 0) || j.ok !== (fails.length === 0)) return ERR(`終了コード ${r.rc}・ok=${j.ok}・FAIL の項目 ${fails.length} が食い違う`);
  const say = (c) => `${c.id} ${c.name}: ${c.detail}`;
  const notes = [...of('warn').map((c) => `WARN ${say(c)}`), ...of('skip').map((c) => `省いた ${say(c)}`)];
  const judged = j.checks.length - of('skip').length;
  return {
    status: fails.length ? 'fail' : judged ? 'pass' : 'skip',
    counts: { fail: fails.length, warn: of('warn').length, skipped: of('skip').length },
    items: fails.map(say),
    ...(judged ? {} : { reason: '案内を入れる URL が無い、または設定が無効（省いた理由は notes）' }),
    ...(notes.length ? { notes } : {}),
  };
}

// ---------------------------------------------------------------- values_line（書式は冒頭の説明）
const CHECK_LABEL = {
  verify: 'verify-longpost', crs: 'check-recent-style', post9: '投稿9の字数', headings: 'validate-headings',
  emoji: 'check-no-emoji', variety: 'reach-learnings variety', blocks: 'format-blocks', crosslinks: 'check-crosslinks', file_changed: '測っている間にファイルが変わった',
};
const LONG_ONLY_NOTE = '長文だけの回（投稿9・投稿1〜8 の値なし）';

/** 1行にする。改行は空白へ、< と > は〈 〉へ（role-pack.js の穴 <…> と取り違えないため） */
const oneLine = (s) => String(s).replace(/\s*[\r\n]+\s*/g, ' ').replace(/</g, '〈').replace(/>/g, '〉').trim();

/** verify のレポートから投稿1〜8 の字数を読む。行が無い・読めないものは chars:null */
function postsCharsFrom(verifyText) {
  const ls = lines(verifyText);
  const out = [];
  for (let no = 1; no <= 8; no++) {
    const l = ls.find((x) => new RegExp(`^(PASS|FAIL|対象外) S3-${no}文字数: `).test(x));
    const m = l && l.match(/^(PASS|FAIL|対象外) S3-\d+文字数: (\d+)字/);
    out.push(m ? { no, chars: Number(m[2]), pass: m[1] === 'PASS' ? true : m[1] === 'FAIL' ? false : null } : { no, chars: null, pass: null });
  }
  return out;
}

/** 投稿1〜8 の字数を「1=198字・2=203字・…」にする。1つも読めなければ「不明」 */
function formatPosts(arr) {
  if (!arr || !arr.length || arr.every((p) => p.chars === null)) return '不明';
  return arr.map((p) => (p.chars === null ? `${p.no}=不明` : `${p.no}=${p.chars}字${p.pass === false ? '（範囲外）' : ''}`)).join('・');
}

/**
 * verify のレポートから賛否・問いかけ短文の字数を読む（Q5 の行の「1=47字・…」をそのまま使う）。
 * 節が無い（INFO Q0-賛否の節 の行がある）ときは '節なし'、Q5 の行が無い・読めないときは null
 */
function debateCharsFrom(verifyText) {
  const ls = lines(verifyText);
  if (ls.some((x) => /^INFO Q0-賛否の節: /.test(x))) return '節なし';
  const l = ls.find((x) => /^(PASS|FAIL) Q5-[^:]*: /.test(x));
  const m = l && l.match(/^(?:PASS|FAIL) Q5-[^:]*: (\d+=\d+字.*?) \(\d+-\d+\)$/);
  return m ? m[1] : null;
}

const nOf = (v, unit) => (v === null || v === undefined ? '不明' : `${v}${unit}`);

/**
 * まとめ（summary）と verify のレポートの本文から、見直し役へ渡す値を作る。判定はしない（summary の値を写すだけ）
 * 戻り値: { xl_rc, long_a_chars, post9_chars, posts, posts_chars, debate_chars, long_only, line }
 *   debate_chars は debateCharsFrom の値（'1=47字・…' / '節なし' / null）
 *   long_only の回は post9_chars・posts・posts_chars を null にする（入れる言葉は呼ぶ側が決める）
 */
function valuesOf(summary, verifyText) {
  const h = summary.highlights || {};
  const longOnly = !!summary.long_only;
  const label = (ns) => ns.map((n) => CHECK_LABEL[n] || n).join('・');
  const errs = summary.errors || [];
  const fails = summary.failed || [];
  const verdict = summary.rc === 0 ? '合格'
    : [errs.length ? `回せなかった: ${label(errs)}` : '', fails.length ? `不合格: ${label(fails)}` : ''].filter(Boolean).join('／') || '不明';
  const posts = longOnly ? null : postsCharsFrom(verifyText);
  const post9 = longOnly ? null : (h.post9_chars ?? null);
  const debate = debateCharsFrom(verifyText);
  const parts = [
    `rc=${summary.rc}（${verdict}）`,
    `verify-longpost FAIL ${nOf(h.verify_fail, '件')}`,
    `check-recent-style FAIL ${nOf(h.crs_fail, '件')}・WARN ${nOf(h.crs_warn, '件')}（うちV3 ${nOf(h.crs_v3_warn, '件')}）`,
    `variety WARN ${nOf(h.variety_warn, '件')}`,
    `長文A ${nOf(h.a_chars, '字')}`,
    ...(longOnly ? [LONG_ONLY_NOTE] : [
      `投稿9 ${post9 === null ? '不明' : `${post9}字${h.post9_in_range === false ? '（範囲外）' : ''}`}`,
      `投稿1〜8 ${formatPosts(posts)}`,
    ]),
    `賛否短文 ${debate === null ? '不明' : debate}`,
    ...(h.crosslinks ? [h.crosslinks.status === 'skip' ? 'check-crosslinks 省いた' : `check-crosslinks FAIL ${nOf(h.crosslinks.fail, '件')}・WARN ${nOf(h.crosslinks.warn, '件')}`] : []),
  ];
  return {
    xl_rc: summary.rc,
    long_a_chars: h.a_chars ?? null,
    post9_chars: post9,
    posts,
    posts_chars: longOnly ? null : formatPosts(posts),
    debate_chars: debate,
    long_only: longOnly,
    line: oneLine(parts.join('、')),
  };
}

// ---------------------------------------------------------------- 本体
async function main() {
  const o = parseArgs(process.argv);
  if (o.help) { process.stdout.write(USAGE + '\n'); return 0; }
  const bail = (reason) => {
    process.stdout.write(`xl-check rc=2 回せなかった: ${reason}\n`);
    if (o.out && !/\.md$/i.test(o.out)) {
      try { fs.writeFileSync(o.out, JSON.stringify({ tool: 'xl-check', file: o.file, rc: 2, reason, values_line: oneLine(`rc=2（回せなかった: ${reason}）`) }, null, 2) + '\n'); } catch (_) { /* 書けなくても rc は 2 */ }
    }
    return 2;
  };
  if (o.bad.length) return bail(`知らない引数 ${o.bad.join(' ')}（${USAGE}）`);
  if (!o.file) return bail(`--file が要る（${USAGE}）`);
  if (o.out && /\.md$/i.test(o.out)) return bail('--out に .md は使わない（Obsidian の同期が消す）');
  const file = path.resolve(o.file);
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return bail(`ファイルが無い: ${file}`);
  const crosslinks = o.crosslinks === null ? null : path.resolve(o.crosslinks);
  if (crosslinks && (!fs.existsSync(crosslinks) || !fs.statSync(crosslinks).isFile())) return bail(`--crosslinks のファイルが無い: ${crosslinks}`);

  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'xl-check-'));
  const rep = {
    verify: path.join(work, 'verify.txt'),
    crs: path.join(work, 'crs.txt'),
    variety: path.join(work, 'variety.txt'),
    blocks: path.join(work, 'blocks.txt'),
  };
  const jobs = [
    { name: 'verify', script: 'verify-longpost.js', args: ['--file', file, '--out', rep.verify, ...(o.longOnly ? ['--long-only'] : [])], report: rep.verify },
    { name: 'crs', script: 'check-recent-style.js', args: ['--file', file, '--out', rep.crs], report: rep.crs },
    { name: 'headings', script: 'validate-headings.js', args: ['--file', file, '--strict-h2-count'], report: 'stdout' },
    { name: 'emoji', script: 'check-no-emoji.js', args: ['--file', file], report: 'stdout' },
    { name: 'variety', script: 'reach-learnings.js', args: ['variety', '--file', file, '--out', rep.variety], report: rep.variety, gate: false },
    { name: 'blocks', script: 'format-blocks.js', args: ['--file', file, '--check', '--out', rep.blocks], report: rep.blocks },
    ...(crosslinks ? [{
      name: 'crosslinks', script: 'check-crosslinks.js', report: 'stdout',
      args: ['--file', file, /\.json$/i.test(crosslinks) ? '--links' : '--transcript', crosslinks, ...(o.longOnly ? ['--long-only'] : [])],
    }] : []),
  ];
  // format-blocks は --check を外すと対象を書き換える。並べ替えなどで落ちたら起動しない
  if (!jobs.find((j) => j.name === 'blocks').args.includes('--check')) return bail('format-blocks.js に --check が付いていない');

  const shaBefore = sha256(file);
  const started = new Date().toISOString();
  const t0 = process.hrtime.bigint();
  const results = await Promise.all(jobs.map((j) => run(j.name, j.script, j.args, work)));
  const wallMs = Number((process.hrtime.bigint() - t0) / 1000000n);
  const shaAfter = sha256(file);

  const R = Object.fromEntries(jobs.map((j, i) => [j.name, results[i]]));
  const ev = {
    verify: evalVerify(R.verify, rep.verify),
    crs: evalCrs(R.crs, rep.crs),
    headings: evalHeadings(R.headings),
    emoji: evalEmoji(R.emoji),
    variety: evalVariety(R.variety),
    blocks: evalBlocks(R.blocks, rep.blocks),
  };
  ev.post9 = evalPost9(ev.verify, rep.verify, o.longOnly);
  if (crosslinks) ev.crosslinks = evalCrosslinks(R.crosslinks);

  const order = ['verify', 'crs', 'post9', 'headings', 'emoji', 'variety', 'blocks', ...(crosslinks ? ['crosslinks'] : [])];
  const checks = order.map((name) => {
    const j = jobs.find((x) => x.name === name);
    const r = R[name];
    const e = ev[name];
    const base = {
      name,
      script: j ? j.script : 'verify-longpost.js（S3-9 の行）',
      gate: j ? j.gate !== false : true,
      status: e.status,
      pass: e.status === 'pass' ? true : e.status === 'fail' ? false : null,
      rc: r ? r.rc : null,
      counts: e.counts || {},
      items: e.items || [],
      ...(e.reason ? { reason: e.reason } : {}),
      ...(e.notes ? { notes: e.notes } : {}),
      ...(e.source ? { source: e.source } : {}),
      report: j ? (j.report === 'stdout' ? r.stdoutPath : j.report) : rep.verify,
      stdout: r ? r.stdoutPath : null,
      stderr: r ? r.stderrPath : null,
      ms: r ? r.ms : 0,
    };
    return base;
  });

  const errors = checks.filter((c) => c.status === 'error').map((c) => c.name);
  const failed = checks.filter((c) => c.gate && c.status === 'fail').map((c) => c.name);
  const changed = shaBefore !== shaAfter;
  if (changed) errors.push('file_changed');
  const rc = errors.length ? 2 : failed.length ? 1 : 0;
  const C = Object.fromEntries(checks.map((c) => [c.name, c]));
  const summary = {
    tool: 'xl-check',
    file,
    long_only: o.longOnly,
    rc,
    verdict: rc === 0 ? 'pass' : rc === 1 ? 'fail' : 'error',
    failed,
    errors,
    values_line: null, // 下で highlights から作る（キーの並びをここに置くための仮の値）
    highlights: {
      verify_fail: C.verify.counts.fail ?? null,
      crs_fail: C.crs.counts.fail ?? null,
      crs_warn: C.crs.counts.warn ?? null,
      crs_v3_warn: C.crs.counts.v3_warn ?? null,
      a_chars: C.verify.counts.a_chars ?? null,
      b_chars: C.verify.counts.b_chars ?? null,
      post9_chars: C.post9.counts ? C.post9.counts.chars ?? null : null,
      post9_in_range: C.post9.status === 'skip' ? null : C.post9.pass,
      headings_violations: C.headings.counts.violations ?? null,
      emoji_count: C.emoji.counts.count ?? null,
      variety_warn: C.variety.counts.warn ?? null,
      blocks_outside_guide: C.blocks.counts.outside ?? null,
      debate_chars: debateCharsFrom(readIf(rep.verify)), // 賛否・問いかけ短文の字数（'1=47字・…' / '節なし' / null）
      ...(C.crosslinks ? { crosslinks: { status: C.crosslinks.status, fail: C.crosslinks.counts.fail ?? null, warn: C.crosslinks.counts.warn ?? null, skipped: C.crosslinks.counts.skipped ?? null } } : {}),
    },
    file_sha256: shaBefore,
    file_unchanged: !changed,
    started_at: started,
    wall_ms: wallMs,
    sum_ms: checks.reduce((s, c) => s + c.ms, 0),
    work_dir: work,
    checks,
  };
  summary.values_line = valuesOf(summary, readIf(rep.verify)).line;
  const json = JSON.stringify(summary, null, 2) + '\n';
  const summaryPath = path.join(work, 'summary.json');
  fs.writeFileSync(summaryPath, json);
  if (o.out) {
    fs.mkdirSync(path.dirname(path.resolve(o.out)), { recursive: true });
    fs.writeFileSync(o.out, json);
  }

  const h = summary.highlights;
  const ok = checks.filter((c) => c.status === 'pass').length;
  const judged = checks.filter((c) => c.status !== 'skip').length;
  const head = rc === 0 ? '合格' : rc === 1 ? '不合格' : '回せなかった検査あり';
  process.stdout.write(
    `xl-check rc=${rc} ${head} ${ok}/${judged} wall=${wallMs}ms` +
    ` | verify FAIL${h.verify_fail ?? '?'} A${h.a_chars ?? '?'}字 B${h.b_chars ?? '?'}字` +
    ` | crs FAIL${h.crs_fail ?? '?'} WARN${h.crs_warn ?? '?'}（うちV3 ${h.crs_v3_warn ?? '?'}）` +
    ` | 投稿9 ${o.longOnly ? '対象外' : `${h.post9_chars ?? '?'}字`}` +
    ` | variety WARN${h.variety_warn ?? '?'}` +
    ` | blocks 目安外${h.blocks_outside_guide ?? '?'}` +
    (h.crosslinks ? ` | 案内 ${h.crosslinks.status === 'skip' ? '省いた' : `FAIL${h.crosslinks.fail ?? '?'} WARN${h.crosslinks.warn ?? '?'} 省いた${h.crosslinks.skipped ?? '?'}`}` : '') +
    ` | ${o.out ? path.resolve(o.out) : summaryPath}\n`,
  );
  if (failed.length) process.stdout.write(`不合格: ${failed.join(' ')}\n`);
  if (errors.length) process.stdout.write(`回せなかった: ${errors.join(' ')}\n`);
  return rc;
}

// assemble.js が values_line の作り方を使い回すため、require されたときは main を回さない
module.exports = { valuesOf, postsCharsFrom, formatPosts, debateCharsFrom, oneLine, LONG_ONLY_NOTE };

if (require.main === module) {
  main().then((rc) => { process.exitCode = rc; }, (e) => {
    process.stdout.write(`xl-check rc=2 回せなかった: ${e && e.stack || e}\n`);
    process.exitCode = 2;
  });
}
