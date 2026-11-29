#!/usr/bin/env node
'use strict';
/**
 * place.js — 仕上がった作業ファイルを X/ に「置く」手順を1つのコマンドで順に回し、結果を1つの JSON にまとめる
 *   （skills/run-x-longpost-create/SKILL.md Step 8 の後・prompts/x-longpost-output-file.md §4.5.1 手順5「置く」・
 *    skills/run-x-longpost-create/references/fast-path.md §1 の段8）
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js --work-file <作業ファイル> --learn-dir <作業フォルダ>
 *        [--long-only] [--archive] [--run-log <times.txt>] [--out <まとめ.json>] [--dry-run] [--log-usage]
 *        [--overwrite-md5 <作り直す前に控えた X/ の版の md5>]
 *        [--x-dir <X>] [--neta-file <00ネタ>] [--link-root <リンクを探す根>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js --work-file <作業ファイル> --applied <ID,…> --skipped "<ID>:<理由>;…" [同じ任意の引数]
 *        （--learn-dir を使わずに ID を手で渡す形。今までどおり使える）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js --work-file <作業ファイル> --no-record [同じ任意の引数]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js selftest        os.tmpdir() の下だけで、旧/ へ移すものの選び方・引数の誤り・learn-*.txt の読み方・
 *                                         runs の review・止まった回の stopped.json・log_usage.js に渡す1行と argv などを
 *                                         確かめる（log_usage.js は回さない）
 *
 * --log-usage: 最後に1回だけ node <scripts>/log_usage.js --result <success|failure> --phase "Step 8 place" --notes "<1行>"
 *   [--error "<止めた段>: <理由の先頭120字>"] を回す（--dry-run のときは回さない）。まとめ JSON を作った後に回す。
 *   止まった回も回す（戻しと stopped.json の後）。引数の誤りで止めた回も回す（止めた段は args）
 *     --result: 終了コードが 0 なら success、ほかは failure。--error は failure のときだけ付ける
 *     --notes: place date=<投稿日> rc=<終了コード> file=<作業ファイルの名前> stopped_at=<止めた段> xl_rc=<review の assemble の xl_rc>
 *       applied=<review の apply の applied の合計> rejected=<rejected の合計> runs=<書いた runs のファイル名>
 *       まとめから決まった形で作る（判断を入れない）。無い値と review を作れなかった項目は -（review は run_log の段が
 *       runs に書いたもの。止まった回・--run-log の無い回は -。apply の1本でも数が null なら合計も -）。runs は
 *       <投稿日>.json か <投稿日>.place.json、止まった回は <投稿日>.stopped.json、書いていなければ -。
 *       --notes と --error には改行と | を入れない（改行は空白に、| は / にする。120字は文字の数で数える）
 *   まとめ JSON の log_usage: { argv, ran, rc, reason } は --log-usage が無くても入れる（argv は先頭が node で、主がそのまま
 *     回せる形）。ran は回したか。回さなかった回は ran: false・rc: null と理由（--log-usage なし / --dry-run）。
 *     --dry-run の回は commands の最後にも並べる。log_usage.js が失敗しても終了コードと戻しは変えない
 *     （stopped_log と同じ扱い。rc と reason に残し、標準出力に1行出す）
 *
 * --learn-dir <dir>: <dir> 直下の learn-*.txt（名前の順。長文Aは learn-long-a.txt、投稿は learn-posts-<N>-<M>.txt、
 *   投稿9は learn-post9.txt。fast-path §3「届け方の学び」）を読み、当てた ID を --applied に、外した ID を --skipped に
 *   まとめて、今の record_check と record にそのまま渡す（record の中の判定は変えず、ここで複製もしない）
 *     1行の形: `ID | 当てた | 理由` か `ID | 外した | 理由`（| は全角の ｜ でもよい。空行は飛ばす。BOM と行末の CR は落とす）
 *       ID は reach-learnings の --skipped と同じ形（英大文字-英大文字-数字2桁）。理由は空にしない。| を3つ以上にしない。
 *       外した行の理由に ; と ； を入れない（--skipped の区切りに使う）。当てた行の理由は record に渡らないので ; は見ない
 *     同じ ID・同じ向きが何度出ても1つにする（並びは初めて出た順。外した理由が違えば「／」でつなぐ。同じ理由は1つ）
 *     当てた ID が無ければ --applied を、外した ID が無ければ --skipped を渡さない（手で渡す形で省いたときと同じ）
 *   rc 2 で止めて何も書かない（X/ にも runs/ にも。まとめ JSON だけ書く）とき:
 *     - learn-*.txt が1本も無い（学びが無い回は --learn-dir の代わりに --no-record。正本が無い回は record が rc 1、
 *       当てる学びがある回の ID の漏れは record が rc 2 で止めるので、ファイルが無いまま record に回しても通らない。
 *       「自分の表現」と「当てる」がどちらも無しの回は ID 無しでも record が通るが、skills/run-x-longpost-create/SKILL.md Step 8 の record の注と
 *       prompts/x-longpost-output-file.md §4.5.1 手順5 がその回も --no-record にしているので、同じ案内にする）
 *     - 形に合わない行がある（learn.bad_lines に ファイル名:行番号 と理由）
 *     - 同じ ID が「当てた」と「外した」に分かれた（learn.conflicts に ID と、それぞれの ファイル名:行番号。
 *       どちらにするかはスクリプトが決めない。主が learn-*.txt を直して回し直す）
 *   --applied・--skipped・--no-record と一緒には使えない（rc 2）
 *   まとめ JSON の learn: { dir, files: [{ file, rows }], applied: [ID…], skipped: [{ id, reason }], applied_arg, skipped_arg,
 *     bad_lines, conflicts }（--learn-dir を使わない回は null。applied_arg・skipped_arg は record に渡した値そのもの）
 *
 * 既定の置き場（試すときは --x-dir で丸ごと向け替える。この回の書き込みはすべて --x-dir の下に入る）。
 * 渡さなかったものは lib/xlp-paths.js で解き、決まらなければ推測した場所へ書かずに rc 2（引数の誤りと同じ。何も書かない）:
 *   --x-dir      xlp の outputDir（${XLP_OUTPUT_DIR}、未設定なら ${XLP_VAULT_ROOT}/05_Project/X。ほかのスクリプトの既定と同じ）
 *   --neta-file  --x-dir を渡した回は <x-dir>/X長文投稿-prompt作成 - 0000-00-00_ネタ - プロンプト作りで大事なこと.md。
 *                渡さない回は xlp の netaFile（${XLP_NETA_FILE}、未設定なら ${XLP_VAULT_ROOT}/05_Project/X/ の同じ名前。
 *                prep.js の既定と同じ）
 *   --link-root  --x-dir を渡した回は <x-dir>/../..、渡さない回は ${XLP_VAULT_ROOT}（ボルトの根。旧/ へ移した投稿を指す
 *                パスつきリンクを探す。読むだけ）。--archive の回だけ解く
 *   snapshot には --drafts <x-dir>/_style/drafts、record には --dir <x-dir> を必ず渡す。
 *   渡さないと本物の _style・_reach に書くため（--x-dir を変えたのに本物へ書く形を作らない）
 *
 * 判定は持たない。既存のスクリプトを今のまま呼ぶだけで、呼ばれる側には手を入れない。
 * 段の順番（最初に rc が0でなかった段で止め、それより後の段は回さない）:
 *   same_date     X/ 直下と 旧/ 直下に同じ日付の投稿があるか（別のセッションが先に置いた版）
 *                   無い → 写す / 同じ名前で md5 も同じ → 写すのを飛ばして続ける（前に置いた回の回し直し）
 *                   同じ名前で md5 が違う → --overwrite-md5 がその md5 と同じときだけ上書き（作り直しの回。
 *                     prompts/x-longpost-output-file.md §4.5.1「既存の投稿を作り直すとき」の1で控えた値）。違えば止める（本人がその間に直した）
 *                   別の名前で同じ日付・旧/ に同じ日付 → 止める（drafts と applied は日付だけが鍵なので、置くと先の回の記録を上書きする）
 *   record_check  reach-learnings.js record --file <作業ファイル> --dir <x-dir> --applied-dir <一時フォルダ>
 *                   ID の漏れ・二重・正本に無い ID（rc 2）と学びの正本が無い回（rc 1）を、X/ に何か書く前に見つける。
 *                   書くのは一時フォルダだけ。record と同じ中身（md5 で確かめる）と同じ X/ を見るので、結果も同じになる
 *   copy          fs.copyFileSync で X/ へ写す（名前は変えない。NFC の名前で置く。新しく置くときは先客があれば失敗させる）
 *   md5           写し元と写し先の md5 を比べる
 *   verify        verify-longpost.js --file <写し先> --out <一時フォルダ>/verify.txt [--long-only]
 *   snapshot      style-ledger.js snapshot --file <写し先> --drafts <x-dir>/_style/drafts
 *   record        reach-learnings.js record --file <写し先> --dir <x-dir> [--applied …] [--skipped …]
 *                   （--learn-dir の回は、learn-*.txt から組み立てた --applied・--skipped を record_check と record の両方に渡す）
 *   neta          update-neta-file.js --neta-file <00ネタ> --filename <名前>（同じリンクが既にあれば追記しない）
 *   archive       --archive のときだけ。基準日（作業ファイル名の日付。回した日でない）の14日前より前の日付の投稿ファイルを
 *                 X/旧/ 直下へ fs.renameSync で移す（mtime を残す。サブフォルダには入れない）。14日前ちょうどの回は残す。
 *                 移さないもの: 基準日より後の予約・暦に無い日付（2026-99-99 など）・0000-00-00 のネタ一覧・日付の無いファイル・
 *                 フォルダ。旧/ に同じ名前があれば移さずに報告する。移した投稿を指すパスつきリンク
 *                 （ボルトの根からのパスで書いたリンク。例: [[05_Project/X/<名前>]]）が残っていれば報告する（書き換えない）
 *   run_log       --run-log のときだけ、ここまでの段がすべて rc 0 だったら、times.txt の中身と段ごとの ms を
 *                 <x-dir>/_reach/runs/<投稿日>.json に書く（.md にしない）。同じ名前で place.js の形でないファイルが
 *                 先にあれば上書きせず <投稿日>.place.json に書く。runs/ はほかのスクリプトが読まない
 *                 review（見直しの数）も入れる。times.txt と同じフォルダの assemble.json と apply-*.json から作る:
 *                   assemble: { file, xl_rc, failed, verify_fail, crs_fail, crs_v3_warn }。assemble.json の xl_check
 *                     （段5+6 の xl-check。見直しの前の値）を写す。assemble を回し直した回は最後の回の値になる
 *                   apply: apply-*.json（.xl-check.json は除く。apply-<数>.json は数の順、ほかは名前の順）ごとに
 *                     { file, rc, dry_run, rolled_back, applied, applied_by_origin, rejected }。applied・rejected は件数。
 *                     applied_by_origin は役ごとの applied の件数。origin（merge が付けた出どころ）の「（… の直した後: …）」より
 *                     前を「, 」で分けた役それぞれに1つずつ数える（2人とも出した指摘は両方に1つ）。origin の無い指摘は
 *                     src の「:行番号」と「.txt」を外した名前（rv2.txt:3 → rv2）に数える。rolled_back の回も applied は
 *                     そのまま数え、rolled_back: true を付ける
 *                   ファイルが無い・読めない・形が違うときは、その項目を null にして reasons.<項目> に理由を書く
 *                   （apply-*.json の1本が読めないときは、その1本の数を null にして reason を付ける）。
 *                   review を作れなくても run_log の段の rc と place の終了コードは変えない
 * 止まった回（--run-log を渡していて --dry-run でなく、どこかの段で止まった回）は、戻し（rollback）の後に
 *   <x-dir>/_reach/runs/<投稿日>.stopped.json に times.txt の中身・止めた段・理由・終了コード・そこまでの段ごとの ms・
 *   rollback を書く（同じ名前があれば上書き。.md にしない）。引数の誤りで止めた回（段を1つも回していない）は書かない。
 *   書けなくても終了コードと戻しは変えない（まとめ JSON の stopped_log に書けたかと理由を残す）
 *
 * md5 か verify で止まったときは、この回に写した分を戻す（新しく置いたファイルは X/ から外し、上書きしたときは前の版に戻す）。
 *   写したまま止めると、直した作業ファイルで回し直したときに same_date が「中身の違う版がある」で止まるため。
 *   snapshot から後で止まったときは戻さない（verify を通った版なので、回し直すと same_date が写すのを飛ばして続ける）
 * --no-record: record_check と record を回さない（skills/run-x-longpost-create/SKILL.md Step 1.6 の brief が rc 1 の回・「自分の表現」と「当てる」が
 *   どちらも無しの回）。--applied・--skipped・--learn-dir と一緒には使えない
 * --dry-run: X/・旧/・_style・_reach・00ネタに何も書かない。verify は作業ファイルで、snapshot は --drafts <一時フォルダ> で、
 *   record は record_check（一時フォルダ）だけ、00ネタは update-neta-file.js --dry-run で回す。旧/ へ移すものとパスつきリンクを
 *   一覧にし、本番で回すコマンドを commands に並べる
 *
 * 終了コード: 0 = 全段 rc 0 / 1 = 判定で落ちた（verify が rc 1） / 2 = 引数の誤り・置き場が決まらない・同じ日付の別の版がある・段が回せなかった
 *   （verify 以外の段の 0 以外はすべて 2。record の ID の漏れ・二重は引数の誤りなので 2）
 * 標準出力: 1行の要約と、止めた段とその理由だけ（--log-usage で log_usage.js が失敗した回は、もう1行）。
 *   詳細はまとめ JSON（--out と <一時フォルダ>/summary.json。止まったときも書く）
 * 一時フォルダは os.tmpdir() の下（place-XXXXXX）。拡張子 .md は使わない（Obsidian の同期が消す）
 * log_usage.js は --log-usage を付けたときだけ最後に1回呼ぶ（既定では呼ばない。--dry-run と selftest でも呼ばない）。
 *   書く先は log_usage.js が決める（${XLP_LOG_FILE}、未設定なら ${XLP_OUTPUT_DIR}/x-longpost-usage-log.md。どちらも無ければ
 *   書かない）。--x-dir には従わないので、--x-dir で試す回は XLP_LOG_FILE も向け替えるか --log-usage を付けない
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawn, spawnSync } = require('child_process');
const { FILE_RE, isCalendarDate, OLD_DIR } = require('./style-profile-lib');
const xlp = require('./lib/xlp-paths');

const HERE = __dirname;
const TIMEOUT_MS = 180000;
// 既定の置き場（--x-dir・--neta-file・--link-root を渡さなかったもの）は main の中で lib/xlp-paths.js から解く
const NETA_NAME = 'X長文投稿-prompt作成 - 0000-00-00_ネタ - プロンプト作りで大事なこと.md';
const ARCHIVE_DAYS = 14;
const RUN_SCHEMA = 'x-longpost-place-run/1';
const STOPPED_SCHEMA = 'x-longpost-place-stopped/1';
// --learn-dir で読むファイルと1行の形（fast-path §3「届け方の学び」）。ID の形は reach-learnings の parseSkipped と同じ
const LEARN_FILE_RE = /^learn-.+\.txt$/;
const LEARN_LINE_RE = /^([A-Z]-[A-Z]-\d{2})\s*[|｜]\s*(当てた|外した)\s*[|｜]\s*(.*?)\s*$/;
// apply-review の merge が origin に付ける「（<役> の直した後: …）」の始まり（apply-review.js の mergeText）
const ORIGIN_ALT_RE = /（[^（）]*? の直した後: /;
// フォルダの名前が投稿ファイルの形に見えるかを見るときだけ使う（.md で終わらないフォルダもある）
const DATED_PREFIX = /^X長文投稿-prompt作成 - (\d{4}-\d{2}-\d{2})_/;
// パスつきリンクを探すとき入らないフォルダ（点で始まるフォルダも入らない）
const LINK_SKIP = new Set(['node_modules', 'logs']);

const USAGE = [
  'usage: node place.js --work-file <作業ファイル> [--learn-dir <作業フォルダ> | --applied <ID,…> --skipped "<ID>:<理由>;…" | --no-record]',
  '         [--long-only] [--archive] [--run-log <times.txt>] [--out <まとめ.json>] [--dry-run] [--log-usage] [--overwrite-md5 <md5>]',
  '         [--x-dir <X>] [--neta-file <00ネタ>] [--link-root <dir>]',
  '       node place.js selftest',
].join('\n');

const VALUE_OPTS = {
  'work-file': 'workFile', applied: 'applied', skipped: 'skipped', 'run-log': 'runLog', out: 'out',
  'overwrite-md5': 'overwriteMd5', 'x-dir': 'xDir', 'neta-file': 'netaFile', 'link-root': 'linkRoot', 'learn-dir': 'learnDir',
};
const FLAG_OPTS = { 'long-only': 'longOnly', archive: 'archive', 'dry-run': 'dryRun', 'no-record': 'noRecord', 'log-usage': 'logUsage' };

function parseArgs(argv) {
  const o = { bad: [], help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '-h' || a === '--help') { o.help = true; continue; }
    const key = a.startsWith('--') ? a.slice(2) : null;
    if (key && VALUE_OPTS[key]) {
      const v = argv[i + 1];
      if (v === undefined || v.startsWith('--')) { o.bad.push(`--${key} の値が無い`); continue; }
      if (o[VALUE_OPTS[key]] !== undefined) o.bad.push(`--${key} が2回ある`);
      o[VALUE_OPTS[key]] = v;
      i++;
    } else if (key && FLAG_OPTS[key]) o[FLAG_OPTS[key]] = true;
    else o.bad.push(`知らない引数 ${a}`);
  }
  return o;
}

const nfc = (s) => String(s).normalize('NFC');
const md5 = (p) => crypto.createHash('md5').update(fs.readFileSync(p)).digest('hex');
const readIf = (p) => { try { return fs.readFileSync(p, 'utf8'); } catch (_) { return null; } };
const parseJson = (s) => { try { return JSON.parse(s); } catch (_) { return null; } };
const isDir = (p) => { try { return fs.statSync(p).isDirectory(); } catch (_) { return false; } };
const isFile = (p) => { try { return fs.statSync(p).isFile(); } catch (_) { return false; } };
const round1 = (n) => Math.round(n * 10) / 10;
const quote = (s) => (/^[\w./@:,=+-]+$/.test(String(s)) ? String(s) : `"${String(s).replace(/(["\\$`])/g, '\\$1')}"`);
const cmdLine = (script, args) => ['node', `scripts/${script}`, ...args].map(quote).join(' ');

/** YYYY-MM-DD に n 日足す（暦の日付だけを渡す） */
function addDays(date, n) {
  const [y, m, d] = date.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d) + n * 86400000).toISOString().slice(0, 10);
}

function writeJsonAtomic(file, obj) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const body = JSON.stringify(obj, null, 2) + '\n';
  const tmp = `${file}.tmp-${process.pid}`;
  fs.writeFileSync(tmp, body);
  fs.renameSync(tmp, file);
  if (fs.readFileSync(file, 'utf8') !== body) throw new Error('書いた内容を読み返せない: ' + file);
}

// ---------------------------------------------------------------- 子のスクリプト
/** 1本を起動し、終わるまでの ms と出力を返す。出力は一時フォルダにも残す */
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
      resolve({ rc: code, signal, timedOut, spawnErr, stdout, stderr, ms, stdoutPath: so, stderrPath: se, cmd: cmdLine(script, args) });
    });
  });
}

const ranOk = (r) => !r.timedOut && !r.spawnErr && r.rc === 0;
const errLine = (r) => (r.stderr || '').trim().split('\n')[0] || '(stderr なし)';
const whyNot = (r) => (r.timedOut ? `${TIMEOUT_MS}ms で打ち切り` : r.spawnErr ? `起動できない: ${r.spawnErr}`
  : `終了コード ${r.rc}${r.signal ? `（${r.signal}）` : ''}: ${errLine(r)}`);
const childRec = (r) => ({ rc: r.rc, ms: r.ms, cmd: r.cmd, stdout: r.stdoutPath, stderr: r.stderrPath });

// ---------------------------------------------------------------- 同じ日付の版
/** X/ 直下と 旧/ 直下の、date の日付の投稿ファイル（フォルダは見ない。名前は NFC） */
function sameDateHits(xDir, date) {
  const hits = [];
  for (const [where, dir] of [['X', xDir], [OLD_DIR, path.join(xDir, OLD_DIR)]]) {
    if (!isDir(dir)) continue;
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      if (!ent.isFile()) continue;
      const name = nfc(ent.name);
      const m = name.match(FILE_RE);
      if (!m || m[1] !== date) continue;
      const file = path.join(dir, ent.name);
      hits.push({ where, name, file, md5: md5(file) });
    }
  }
  return hits;
}

/**
 * 同じ日付の版があったときにどうするか。hits は sameDateHits の戻り値、name は置く名前（NFC）、
 * srcMd5 は作業ファイルの md5、overwriteMd5 は作り直しの回に控えた X/ の版の md5（無ければ undefined）。
 * 戻り値: { action: 'copy' | 'skip_copy' | 'overwrite' | 'stop', reason }
 */
function decideSameDate(hits, name, srcMd5, overwriteMd5) {
  const old = hits.filter((h) => h.where === OLD_DIR);
  if (old.length) {
    return { action: 'stop', reason: `旧/ に同じ日付の投稿がある: ${old.map((h) => h.name).join(' / ')}。X/ に置くと同じ日付の回が2つになり、drafts と applied（日付だけが鍵）も上書きするので置かない` };
  }
  const others = hits.filter((h) => h.name !== name);
  if (others.length) {
    return { action: 'stop', reason: `X/ に同じ日付で別の名前の版がある（別のセッションが先に置いた・題名を変えた）: ${others.map((h) => h.name).join(' / ')}。drafts と applied は日付だけが鍵なので、置くと先の回の記録を上書きする。どちらを残すか本人に聞く` };
  }
  const same = hits.find((h) => h.name === name);
  if (!same) {
    if (overwriteMd5) return { action: 'stop', reason: '--overwrite-md5 を渡したが X/ に同じ名前の版が無い（移された・名前が変わった）。X/ を確かめる' };
    return { action: 'copy', reason: '同じ日付の版は無い' };
  }
  if (same.md5 === srcMd5) return { action: 'skip_copy', reason: 'X/ に同じ名前・同じ md5 の版がある（前に置いた）。写さずに続ける' };
  if (overwriteMd5 && overwriteMd5 === same.md5) return { action: 'overwrite', reason: 'X/ の版が控えた md5 と同じ（作り直しの回）。上書きする' };
  if (overwriteMd5) return { action: 'stop', reason: `X/ の版の md5 ${same.md5} が控えた ${overwriteMd5} と違う。本人がその間に直している。上書きせず、X/ の版から作り直す` };
  return { action: 'stop', reason: `X/ に同じ名前で中身の違う版がある（md5 ${same.md5}）。別のセッションが先に置いたか、本人が直した版。作り直しの回なら、作業フォルダへ写したときに控えた md5 を --overwrite-md5 で渡す` };
}

// ---------------------------------------------------------------- 旧/ へ移す
/**
 * X/ 直下から旧/ へ移すものを選ぶ（移さない）。基準日 baseDate（暦の日付）の14日前より前の日付の投稿ファイルだけ。
 * 戻り値: { base_date, cutoff, rule, move: [{ name, date, from, to }], conflicts: [{ name, date, reason }], kept: {...} }
 */
function selectArchive(xDir, baseDate) {
  if (!isCalendarDate(baseDate)) throw new Error(`基準日が暦の日付でない: ${baseDate}`);
  const cutoff = addDays(baseDate, -ARCHIVE_DAYS);
  const oldDir = path.join(xDir, OLD_DIR);
  const oldNames = new Set(isDir(oldDir) ? fs.readdirSync(oldDir).map(nfc) : []);
  const r = {
    base_date: baseDate, cutoff, rule: `日付が ${cutoff} より前の投稿ファイルを移す（${cutoff} の回は残す）`,
    move: [], conflicts: [],
    kept: { recent: 0, future: [], reserved: [], neta: [], undated: [], folders: [], other: [] },
  };
  for (const ent of fs.readdirSync(xDir, { withFileTypes: true })) {
    const name = nfc(ent.name);
    if (ent.isDirectory()) { if (DATED_PREFIX.test(name)) r.kept.folders.push(name); continue; }
    if (!ent.isFile()) { r.kept.other.push(name); continue; }
    const m = name.match(FILE_RE);
    if (!m) { r.kept.undated.push(name); continue; }
    const date = m[1];
    if (date === '0000-00-00') { r.kept.neta.push(name); continue; }
    if (!isCalendarDate(date)) { r.kept.reserved.push(name); continue; }
    if (date > baseDate) { r.kept.future.push(name); continue; }
    if (date >= cutoff) { r.kept.recent++; continue; }
    const to = path.join(oldDir, ent.name);
    if (oldNames.has(name) || fs.existsSync(to)) {
      r.conflicts.push({ name, date, reason: '旧/ に同じ名前がある。移さない（どちらを残すか本人が見る）' });
      continue;
    }
    r.move.push({ name, date, from: path.join(xDir, ent.name), to });
  }
  const byDate = (a, b) => a.date.localeCompare(b.date) || a.name.localeCompare(b.name);
  r.move.sort(byDate);
  r.conflicts.sort(byDate);
  for (const k of Object.keys(r.kept)) if (Array.isArray(r.kept[k])) r.kept[k].sort();
  return r;
}

/** selectArchive の move を旧/ 直下へ移す。最初に失敗したところで止める。戻り値: { moved, errors } */
function doArchive(sel, xDir) {
  const oldDir = path.join(xDir, OLD_DIR);
  fs.mkdirSync(oldDir, { recursive: true });
  const moved = [];
  const errors = [];
  for (const x of sel.move) {
    try {
      if (fs.existsSync(x.to)) {
        sel.conflicts.push({ name: x.name, date: x.date, reason: '移す直前に 旧/ に同じ名前ができていた。移さない' });
        continue;
      }
      const before = fs.statSync(x.from).mtimeMs;
      fs.renameSync(x.from, x.to);
      const after = fs.statSync(x.to).mtimeMs;
      moved.push({ name: x.name, date: x.date, to: x.to, mtime_kept: before === after });
    } catch (e) {
      errors.push({ name: x.name, error: e.message });
      break;
    }
  }
  return { moved, errors };
}

/** 1行の中のリンク先（wikilink と markdown のリンク）。戻り値: [{ raw, target }] */
function linkTargets(line) {
  const out = [];
  for (const m of line.matchAll(/!?\[\[([^\]\n]+?)\]\]/g)) {
    out.push({ raw: m[0], target: nfc(m[1].split('|')[0].replace(/\\$/, '').split('#')[0].trim()) });
  }
  for (const m of line.matchAll(/\]\(([^)\n]+)\)/g)) {
    let t = m[1].trim().replace(/^<|>$/g, '');
    try { t = decodeURIComponent(t); } catch (_) { /* そのまま見る */ }
    out.push({ raw: m[0], target: nfc(t.split('#')[0].trim()) });
  }
  return out;
}

/**
 * root の下の .md から、names（旧/ へ移した投稿の名前）をパスつきで指すリンクを探す（書き換えない）。
 * 名前だけのリンク（[[名前]]）は移しても切れないので数えない。旧/ を指しているものも数えない。
 * 戻り値: { scanned, hits: [{ file, line, link, name }] }
 */
function scanPathLinks(root, names) {
  const stems = new Map(names.map((n) => [nfc(n).replace(/\.md$/, ''), nfc(n)]));
  const hits = [];
  let scanned = 0;
  if (!stems.size) return { scanned, hits };
  const needles = [];
  for (const s of stems.keys()) needles.push(s, s.replace(/ /g, '%20'), encodeURI(s));
  const walk = (dir) => {
    let ents;
    try { ents = fs.readdirSync(dir, { withFileTypes: true }); } catch (_) { return; }
    for (const ent of ents) {
      const name = nfc(ent.name);
      const p = path.join(dir, ent.name);
      if (ent.isDirectory()) {
        if (!name.startsWith('.') && !LINK_SKIP.has(name)) walk(p);
        continue;
      }
      if (!ent.isFile() || !/\.md$/i.test(name)) continue;
      scanned++;
      const text = readIf(p);
      if (text === null) continue;
      const t = nfc(text);
      if (!needles.some((s) => t.includes(s))) continue;
      t.split('\n').forEach((line, i) => {
        for (const { raw, target } of linkTargets(line)) {
          const segs = target.replace(/\\/g, '/').split('/').filter(Boolean);
          if (segs.length < 2) continue;
          const last = segs.pop().replace(/\.md$/i, '');
          if (!stems.has(last) || segs[segs.length - 1] === OLD_DIR) continue;
          hits.push({ file: path.relative(root, p), line: i + 1, link: raw, name: stems.get(last) });
        }
      });
    }
  };
  walk(root);
  return { scanned, hits };
}

// ---------------------------------------------------------------- times.txt
/** times.txt を行ごとに読み、時刻（HH:MM か HH:MM:SS）のある行に次の時刻までの分を付ける。行は書き換えない */
function parseRunLog(text) {
  const rows = [];
  String(text).split('\n').forEach((raw, i) => {
    const line = raw.replace(/\r$/, '');
    if (!line.trim()) return;
    const m = line.match(/(?:^|[^\d:])([01]?\d|2[0-3]):([0-5]\d)(?::([0-5]\d))?(?![\d:])/);
    rows.push({
      line: i + 1, text: line,
      time: m ? `${m[1].padStart(2, '0')}:${m[2]}${m[3] ? ':' + m[3] : ''}` : null,
      sec: m ? Number(m[1]) * 3600 + Number(m[2]) * 60 + Number(m[3] || 0) : null,
    });
  });
  const timed = rows.filter((r) => r.sec !== null);
  let total = 0;
  timed.forEach((r, k) => {
    const next = timed[k + 1];
    r.minutes_to_next = next ? round1(((next.sec - r.sec + 86400) % 86400) / 60) : null;
    if (next) total += r.minutes_to_next;
  });
  for (const r of rows) delete r.sec;
  return { rows, timed_lines: timed.length, total_minutes: timed.length >= 2 ? round1(total) : null };
}

/** runs/ の書き先。同じ名前で place.js の形でないファイルがあれば上書きせず <日付>.place.json へ */
function runLogTarget(xDir, date) {
  const dir = path.join(xlp.reachDir(xDir), 'runs');
  const main = path.join(dir, `${date}.json`);
  const ours = (p) => { const j = parseJson(readIf(p)); return !!(j && j.schema === RUN_SCHEMA); };
  if (!fs.existsSync(main)) return { path: main, existing: null };
  if (ours(main)) return { path: main, existing: 'ours' };
  const alt = path.join(dir, `${date}.place.json`);
  if (!fs.existsSync(alt)) return { path: alt, existing: null, other: main };
  if (ours(alt)) return { path: alt, existing: 'ours', other: main };
  return { path: alt, existing: 'blocked', other: main };
}

// ---------------------------------------------------------------- learn-*.txt（--learn-dir）
/**
 * dir 直下の learn-*.txt を読み、record に渡す --applied・--skipped の値を組み立てる（判定は持たない。record に任せる）。
 * 戻り値: { dir, files: [{ file, rows }], applied, skipped: [{ id, reason }], applied_arg, skipped_arg, bad_lines, conflicts, reason }
 *   reason が null でなければ止める（ファイルが1本も無い・形に合わない行・当てたと外したに分かれた ID）。
 *   止めるときも applied_arg・skipped_arg は null にする（record に渡さない）
 */
function readLearnDir(dir) {
  const r = { dir, files: [], applied: [], skipped: [], applied_arg: null, skipped_arg: null, bad_lines: [], conflicts: [], reason: null };
  const names = fs.readdirSync(dir, { withFileTypes: true })
    .filter((e) => e.isFile() && LEARN_FILE_RE.test(nfc(e.name)))
    .map((e) => e.name)
    .sort((a, b) => (nfc(a) < nfc(b) ? -1 : nfc(a) > nfc(b) ? 1 : 0));
  if (!names.length) {
    r.reason = `--learn-dir に learn-*.txt が1本も無い: ${dir}。学びが無い回（skills/run-x-longpost-create/SKILL.md Step 1.6 の brief が rc 1 の回）と、brief の「自分の表現」と「当てる」がどちらも無しの回は、--learn-dir の代わりに --no-record を付ける`;
    return r;
  }
  const seen = new Map(); // id → { order, 当てた: [ファイル名:行], 外した: [ファイル名:行], reasons: [] }
  for (const n of names) {
    const file = nfc(n);
    const raw0 = fs.readFileSync(path.join(dir, n), 'utf8');
    const text = raw0.charCodeAt(0) === 0xfeff ? raw0.slice(1) : raw0; // BOM を落とす
    let rows = 0;
    text.split('\n').forEach((raw, i) => {
      const line = raw.replace(/\r$/, '');
      if (!line.trim()) return;
      const at = `${file}:${i + 1}`;
      const m = line.trim().match(LEARN_LINE_RE);
      const why = !m ? '`ID | 当てた | 理由` か `ID | 外した | 理由` の形でない'
        : !m[3] ? '理由が空'
          : /[|｜]/.test(m[3]) ? '| が3つ以上ある（区切りは2つ）'
            : m[2] === '外した' && /[;；]/.test(m[3]) ? '外した理由に ; か ； がある（--skipped の区切りに使う）' : null;
      if (why) { r.bad_lines.push({ at, file, line: i + 1, text: line, why }); return; }
      rows++;
      const [, id, dir2, why2] = m;
      if (!seen.has(id)) seen.set(id, { order: seen.size, 当てた: [], 外した: [], reasons: [] });
      const s = seen.get(id);
      s[dir2].push(at);
      if (dir2 === '外した' && !s.reasons.includes(why2)) s.reasons.push(why2);
    });
    r.files.push({ file, rows });
  }
  for (const [id, s] of seen) {
    if (s.当てた.length && s.外した.length) r.conflicts.push({ id, applied_at: s.当てた, skipped_at: s.外した });
  }
  const problems = [];
  if (r.bad_lines.length) {
    problems.push(`learn-*.txt に形の合わない行がある（\`ID | 当てた | 理由\` か \`ID | 外した | 理由\`）: ${r.bad_lines.map((b) => `${b.at}（${b.why}）`).join(' / ')}`);
  }
  if (r.conflicts.length) {
    problems.push(`同じ ID が「当てた」と「外した」に分かれた（どちらにするかは learn-*.txt を直して決める）: ${r.conflicts
      .map((c) => `${c.id}（当てた ${c.applied_at.join('・')} ／ 外した ${c.skipped_at.join('・')}）`).join(' / ')}`);
  }
  if (problems.length) {
    r.reason = `${problems.join(' | ')}。X/ にはまだ何も書いていない`;
    return r;
  }
  const ordered = [...seen.entries()].sort((a, b) => a[1].order - b[1].order);
  r.applied = ordered.filter(([, s]) => s.当てた.length).map(([id]) => id);
  r.skipped = ordered.filter(([, s]) => s.外した.length).map(([id, s]) => ({ id, reason: s.reasons.join('／') }));
  r.applied_arg = r.applied.length ? r.applied.join(',') : null;
  r.skipped_arg = r.skipped.length ? r.skipped.map((s) => `${s.id}:${s.reason}`).join(';') : null;
  return r;
}

// ---------------------------------------------------------------- runs の review（見直しの数）
/** apply-review の applied の1件を、数える役の名前の配列にする（同じ役は1つ） */
function originRoles(a) {
  if (a && a.origin) {
    const head = String(a.origin).split(ORIGIN_ALT_RE)[0];
    const roles = [...new Set(head.split(/\s*,\s*/).map((s) => s.trim()).filter(Boolean))];
    if (roles.length) return roles;
  }
  const src = String((a && a.src) || '').replace(/:\d+$/, '').replace(/\.txt$/i, '');
  return [src || '不明'];
}

/** apply-*.json の1本を数える（読めない・形が違うときは数を null にして reason を付ける） */
function applyCounts(file) {
  const base = { file: path.basename(file), rc: null, dry_run: null, rolled_back: null, applied: null, applied_by_origin: null, rejected: null };
  const text = readIf(file);
  if (text === null) return { ...base, reason: '読めない' };
  const j = parseJson(text);
  if (!j || typeof j !== 'object' || j.tool !== 'apply-review') return { ...base, reason: 'apply-review の結果 JSON でない（tool が apply-review でない・JSON として読めない）' };
  const out = { ...base, rc: j.rc ?? null, dry_run: !!j.dry_run, rolled_back: !!j.rolled_back };
  if (Array.isArray(j.applied)) {
    out.applied = j.applied.length;
    const by = {};
    for (const a of j.applied) for (const role of originRoles(a)) by[role] = (by[role] || 0) + 1;
    out.applied_by_origin = by;
  }
  if (Array.isArray(j.rejected)) out.rejected = j.rejected.length;
  if (out.applied === null || out.rejected === null) out.reason = `${[out.applied === null ? 'applied' : null, out.rejected === null ? 'rejected' : null].filter(Boolean).join('・')} が無い（rc ${out.rc} で止まった回など）`;
  return out;
}

/** dir（times.txt のフォルダ）の assemble.json と apply-*.json から review を作る。投げない */
function buildReview(dir) {
  const rv = { dir, assemble: null, apply: null, reasons: {} };
  const ap = path.join(dir, 'assemble.json');
  const at = readIf(ap);
  const aj = at === null ? null : parseJson(at);
  if (at === null) rv.reasons.assemble = `assemble.json が無い・読めない: ${ap}`;
  else if (!aj || typeof aj !== 'object' || aj.tool !== 'assemble') rv.reasons.assemble = 'assemble.json が assemble のまとめとして読めない（JSON でない・tool が assemble でない）';
  else if (!aj.xl_check || typeof aj.xl_check !== 'object') rv.reasons.assemble = `assemble.json に xl_check が無い（xl-check まで回っていない回。stopped_at: ${aj.stopped_at ?? '不明'}）`;
  else {
    const h = aj.xl_check.highlights || {};
    rv.assemble = {
      file: ap, xl_rc: aj.xl_check.rc ?? null, failed: Array.isArray(aj.xl_check.failed) ? aj.xl_check.failed : null,
      verify_fail: h.verify_fail ?? null, crs_fail: h.crs_fail ?? null, crs_v3_warn: h.crs_v3_warn ?? null,
    };
  }
  let names = null;
  try {
    names = fs.readdirSync(dir).map(nfc).filter((n) => /^apply-.+\.json$/.test(n) && !/\.xl-check\.json$/.test(n));
  } catch (e) { rv.reasons.apply = `フォルダが読めない: ${e.message}`; }
  if (names) {
    const num = (n) => { const m = n.match(/^apply-(\d+)\.json$/); return m ? Number(m[1]) : Infinity; };
    names.sort((a, b) => num(a) - num(b) || (a < b ? -1 : a > b ? 1 : 0));
    if (!names.length) rv.reasons.apply = `apply-*.json が無い（見直しで apply を回していない回）: ${dir}`;
    else rv.apply = names.map((n) => applyCounts(path.join(dir, n)));
  }
  return rv;
}

// ---------------------------------------------------------------- 使った記録（log_usage.js）
// --notes と --error はまとめから決まった形で作る（判断を入れない）。記録先（x-longpost-usage-log.md）の1項目を崩さないよう改行と | を入れない
const LOG_USAGE_SCRIPT = path.join(HERE, 'log_usage.js');
const LOG_USAGE_PHASE = 'Step 8 place';
const LOG_USAGE_ERROR_CHARS = 120;
const LOG_USAGE_TIMEOUT_MS = 30000;
const flatLine = (s) => String(s).replace(/\r\n|[\r\n]/g, ' ').replace(/\|/g, '/');
const orDash = (v) => (v === null || v === undefined || v === '' ? '-' : flatLine(v));

/** review.apply の applied か rejected の合計。review・apply が無い、または数が null の本が1本でもある → null（- にする） */
function reviewSum(review, key) {
  const ap = review && review.apply;
  if (!Array.isArray(ap)) return null;
  let n = 0;
  for (const a of ap) {
    if (!a || typeof a[key] !== 'number') return null;
    n += a[key];
  }
  return n;
}

/**
 * log_usage.js の --notes の1行。s はまとめ（date・rc・name・stopped_at）に review（run_log の段が runs に書いた review。
 * 書いていなければ null）と runs（書いた runs のファイル名。書いていなければ null）を足したもの
 */
function logUsageNotes(s) {
  const rv = s.review || null;
  const xl = rv && rv.assemble ? rv.assemble.xl_rc : null;
  return [
    'place', `date=${orDash(s.date)}`, `rc=${orDash(s.rc)}`, `file=${orDash(s.name)}`, `stopped_at=${orDash(s.stopped_at)}`,
    `xl_rc=${orDash(xl)}`, `applied=${orDash(reviewSum(rv, 'applied'))}`, `rejected=${orDash(reviewSum(rv, 'rejected'))}`, `runs=${orDash(s.runs)}`,
  ].join(' ');
}

/** 回す argv（先頭は 'node'。主がそのまま回せる形）。rc 0 → success、ほか → failure と --error "<止めた段>: <理由の先頭120字>" */
function logUsageArgv(s) {
  const failure = s.rc !== 0;
  const why = Array.from(orDash(s.reason)).slice(0, LOG_USAGE_ERROR_CHARS).join('');
  return [
    'node', LOG_USAGE_SCRIPT, '--result', failure ? 'failure' : 'success', '--phase', LOG_USAGE_PHASE, '--notes', logUsageNotes(s),
    ...(failure ? ['--error', `${orDash(s.stopped_at)}: ${why}`] : []),
  ];
}

/**
 * まとめ JSON の log_usage の初めの形と、回すかどうか。opts は { logUsage, dryRun }。
 * 回すのは --log-usage があり --dry-run でないときだけ（回すまでは ran: false・rc: null・reason: null）
 */
function logUsagePlan(s, opts) {
  const argv = logUsageArgv(s);
  const why = !opts.logUsage ? '--log-usage なし（argv をそのまま回せば記録できる）' : opts.dryRun ? '--dry-run（回さない）' : null;
  return { run: why === null, log_usage: { argv, ran: false, rc: null, reason: why } };
}

/** --dry-run の commands に並べる1行（argv をそのまま並べる） */
const logUsageCommand = (argv) => argv.map(quote).join(' ');

/**
 * log_usage.js を1回回す。投げない（place の終了コードと戻しは変えない。rc と reason に残す）。
 * spawnFn は selftest が代わりを差し込むためだけに使う（selftest では log_usage.js を回さない）
 */
function runLogUsage(argv, spawnFn = spawnSync) {
  let r;
  try {
    r = spawnFn(process.execPath, argv.slice(1), { encoding: 'utf8', timeout: LOG_USAGE_TIMEOUT_MS });
  } catch (e) {
    return { argv, ran: false, rc: null, reason: `回せなかった（終了コードと戻しは変えない）: ${e && e.message || e}` };
  }
  if (!r || (r.error && r.error.code !== 'ETIMEDOUT')) {
    return { argv, ran: false, rc: null, reason: `回せなかった（終了コードと戻しは変えない）: ${r && r.error ? r.error.message : '結果が無い'}` };
  }
  const rc = typeof r.status === 'number' ? r.status : null;
  if (rc === 0) return { argv, ran: true, rc: 0, reason: null };
  const err = r.error ? `${LOG_USAGE_TIMEOUT_MS}ms で止めた` : r.signal ? `signal ${r.signal}` : String(r.stderr || '').trim().split('\n')[0] || '理由が出ていない';
  return { argv, ran: true, rc, reason: `記録できなかった（終了コードと戻しは変えない）: rc ${rc === null ? '-' : rc}: ${err}` };
}

// ---------------------------------------------------------------- 本体
// deps.run は selftest が子のスクリプトの代わりを差し込むためだけに使う（CLI からは渡らないので、いつも run）。
// deps.spawnLogUsage も同じ（selftest で log_usage.js の代わりを差し込む）
async function place(o, deps = {}) {
  const runChild = deps.run || run;
  const started = new Date().toISOString();
  const t0 = process.hrtime.bigint();
  const outPath = o.out ? path.resolve(o.out) : null;
  const writeSummary = (summary) => {
    const json = JSON.stringify(summary, null, 2) + '\n';
    if (summary.work_dir) fs.writeFileSync(path.join(summary.work_dir, 'summary.json'), json);
    if (outPath && !/\.md$/i.test(outPath)) {
      try {
        fs.mkdirSync(path.dirname(outPath), { recursive: true });
        fs.writeFileSync(outPath, json);
      } catch (e) { process.stdout.write(`--out に書けない: ${e.message}\n`); }
    }
  };
  // まとめを書く（使った記録も）。log_usage の argv はいつも組み立ててまとめに入れ、--log-usage があり --dry-run でないときだけ、
  // まとめを書いた後に1回回して、結果を入れて書き直す。失敗しても終了コードと戻しは変えない（log_usage に残し、標準出力に1行出す）
  const finishSummary = (summary, extra) => {
    const plan = logUsagePlan({ ...summary, ...extra }, { logUsage: !!o.logUsage, dryRun: !!o.dryRun });
    summary.log_usage = plan.log_usage;
    if (o.dryRun && Array.isArray(summary.commands)) summary.commands.push(logUsageCommand(plan.log_usage.argv));
    writeSummary(summary);
    if (!plan.run) return;
    summary.log_usage = runLogUsage(plan.log_usage.argv, deps.spawnLogUsage);
    writeSummary(summary);
  };
  const noteLogUsage = (lu) => {
    if (o.logUsage && !o.dryRun && lu && lu.rc !== 0) process.stdout.write(`log_usage.js: ${lu.reason}\n`);
  };
  // extra は --learn-dir で止めたときの learn（bad_lines・conflicts を残す）
  const bail = (reason, extra = {}) => {
    const summary = { tool: 'place', rc: 2, verdict: 'error', dry_run: !!o.dryRun, stopped_at: 'args', reason, work_file: o.workFile || null, learn: null, ...extra, log_usage: null, stages: [] };
    finishSummary(summary, { review: null, runs: null });
    process.stdout.write(`place rc=2 回せなかった（引数）: ${reason}\n`);
    noteLogUsage(summary.log_usage);
    return 2;
  };

  if (o.bad.length) return bail(`${o.bad.join(' / ')}\n${USAGE}`);
  if (!o.workFile) return bail(`--work-file が要る\n${USAGE}`);
  if (outPath && /\.md$/i.test(outPath)) return bail('--out に .md は使わない（Obsidian の同期が消す）');
  if (o.learnDir !== undefined && (o.applied !== undefined || o.skipped !== undefined || o.noRecord)) {
    return bail('--learn-dir と --applied・--skipped・--no-record は一緒に使えない（--learn-dir は learn-*.txt から --applied・--skipped を組み立てる）');
  }
  if (o.noRecord && (o.applied !== undefined || o.skipped !== undefined)) return bail('--no-record と --applied・--skipped は一緒に使えない');
  if (o.overwriteMd5 !== undefined && !/^[0-9a-f]{32}$/i.test(o.overwriteMd5)) return bail('--overwrite-md5 は md5（16進32桁）');
  const work = path.resolve(o.workFile);
  if (!isFile(work)) return bail(`作業ファイルが無い: ${work}`);
  const name = nfc(path.basename(work));
  const fm = name.match(FILE_RE);
  if (!fm) return bail(`作業ファイルの名前が X長文投稿-prompt作成 - YYYY-MM-DD_….md でない: ${name}`);
  const date = fm[1];
  if (date === '0000-00-00') return bail('0000-00-00 はネタ一覧の日付。投稿ファイルを渡す');
  if (o.archive && !isCalendarDate(date)) return bail(`--archive は基準日（作業ファイル名の日付）が暦にある日付のときだけ使える: ${date}`);
  // 渡さなかった置き場は lib/xlp-paths.js で解く。XlpPathError は推測した場所へ書かずに rc 2（引数の誤りと同じ扱い）
  let xlpStop = null;
  const fromXlp = (what, fn) => {
    try { return fn(); } catch (e) {
      if (!(e instanceof xlp.XlpPathError)) throw e;
      xlpStop = `${what}が決まらない: ${String(e.message).split('\n').map((s) => s.trim()).filter(Boolean).join(' ')}`;
      return null;
    }
  };
  const xDir = o.xDir ? path.resolve(o.xDir) : fromXlp('出力先（--x-dir も無い）', () => xlp.outputDir());
  if (xlpStop) return bail(xlpStop);
  if (!isDir(xDir)) return bail(`X/ が無い: ${xDir}`);
  const realX = nfc(fs.realpathSync(xDir));
  const realWorkDir = nfc(fs.realpathSync(path.dirname(work)));
  if (realWorkDir === realX || realWorkDir.startsWith(realX + path.sep)) return bail(`作業ファイルが X/ の中にある（写し元と写し先が同じになる）。作業フォルダのファイルを渡す: ${work}`);
  // 00ネタ: --neta-file → --x-dir を渡した回は <x-dir>/<NETA_NAME>（今までどおり）→ xlp の netaFile（prep.js と同じ規則）
  const netaFile = o.netaFile ? path.resolve(o.netaFile)
    : o.xDir ? path.join(xDir, NETA_NAME)
      : fromXlp('00ネタ（--neta-file も --x-dir も無い）', () => xlp.netaFile());
  if (xlpStop) return bail(xlpStop);
  if (!isFile(netaFile)) return bail(`00ネタファイルが無い: ${netaFile}`);
  // リンクを探す根: --archive の回だけ解く。--link-root → --x-dir を渡した回は <x-dir>/../..（今までどおり）→ ${XLP_VAULT_ROOT}
  const linkRoot = !o.archive ? null
    : o.linkRoot ? path.resolve(o.linkRoot)
      : o.xDir ? path.resolve(xDir, '..', '..')
        : fromXlp('リンクを探す根（--link-root も --x-dir も無い）', () => xlp.requireVaultRoot('旧/ へ移した投稿を指すリンクを探す根（--link-root）'));
  if (xlpStop) return bail(xlpStop);
  if (o.archive && !isDir(linkRoot)) return bail(`--link-root が無い: ${linkRoot}`);
  let runLogText = null;
  const runLogPath = o.runLog !== undefined ? path.resolve(o.runLog) : null;
  if (runLogPath) {
    if (!isFile(runLogPath)) return bail(`--run-log のファイルが無い: ${runLogPath}`);
    runLogText = fs.readFileSync(runLogPath, 'utf8');
  }
  // --learn-dir: learn-*.txt から --applied・--skipped を組み立てる（判定は record に任せる。分かれた・崩れた・無いは止める）
  let learn = null;
  let recApplied = o.applied;
  let recSkipped = o.skipped;
  if (o.learnDir !== undefined) {
    const learnDir = path.resolve(o.learnDir);
    if (!isDir(learnDir)) return bail(`--learn-dir がフォルダでない: ${learnDir}`);
    let L;
    try { L = readLearnDir(learnDir); } catch (e) { return bail(`--learn-dir を読めない: ${e.message}`); }
    const { reason: learnStop, ...rest } = L;
    learn = rest;
    if (learnStop) return bail(learnStop, { learn });
    if (learn.applied_arg !== null) recApplied = learn.applied_arg;
    if (learn.skipped_arg !== null) recSkipped = learn.skipped_arg;
  }

  const dest = path.join(xDir, name);
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'place-'));
  const draftsDir = path.join(xlp.styleDir(xDir), 'drafts');
  const recArgs = [
    ...(recApplied !== undefined ? ['--applied', recApplied] : []),
    ...(recSkipped !== undefined ? ['--skipped', recSkipped] : []),
  ];
  const verifyOut = path.join(tmp, 'verify.txt');
  const target = () => (o.dryRun ? work : dest);
  const stages = [];
  const md5s = { work: null, x_before: null, dest: null };
  let decision = null;
  let backup = null;
  let exit = 0;
  let stoppedAt = null;
  let reason = null;
  let runReview = null; // run_log の段が runs に書いた review（使った記録の --notes に使う）

  const step = async (stageName, fn) => {
    if (stoppedAt) { stages.push({ name: stageName, status: 'not_run', rc: null }); return; }
    const t = Date.now();
    let rec;
    try { rec = await fn(); } catch (e) { rec = { status: 'error', rc: 2, reason: `想定外の失敗: ${e && e.message || e}`, exit: 2 }; }
    const code = rec.exit;
    delete rec.exit;
    const full = { name: stageName, ...rec };
    if (full.ms === undefined) full.ms = Date.now() - t;
    stages.push(full);
    if (code) { exit = code; stoppedAt = stageName; reason = full.reason; }
  };

  await step('same_date', async () => {
    md5s.work = md5(work);
    const hits = sameDateHits(xDir, date);
    decision = decideSameDate(hits, name, md5s.work, o.overwriteMd5 && o.overwriteMd5.toLowerCase());
    const same = hits.find((h) => h.where === 'X' && h.name === name);
    md5s.x_before = same ? same.md5 : null;
    const stop = decision.action === 'stop';
    return {
      status: stop ? 'stop' : 'ok', rc: stop ? 2 : 0, action: decision.action, reason: decision.reason,
      hits: hits.map((h) => ({ where: h.where, name: h.name, md5: h.md5 })), ...(stop ? { exit: 2 } : {}),
    };
  });

  await step('record_check', async () => {
    if (o.noRecord) return { status: 'skip', rc: null, reason: '--no-record' };
    const r = await runChild('record_check', 'reach-learnings.js',
      ['record', '--file', work, '--dir', xDir, '--applied-dir', path.join(tmp, 'applied-check'), ...recArgs], tmp);
    const base = { ...childRec(r), result: parseJson(r.stdout.trim()) };
    if (ranOk(r)) return { status: 'ok', ...base };
    const why = r.rc === 1 && !r.timedOut ? `学びの正本が無い（${path.join(xlp.reachDir(xDir), 'learnings.json')}）。skills/run-x-longpost-create/SKILL.md Step 1.6 の brief が rc 1 だった回は --no-record を付ける`
      : r.rc === 2 && !r.timedOut ? `record が受け付けない（ID の漏れ・二重・正本に無い ID など。X/ にはまだ何も書いていない）: ${errLine(r)}`
        : whyNot(r);
    return { status: 'error', ...base, reason: why, exit: 2 };
  });

  await step('copy', async () => {
    if (o.dryRun) {
      return { status: 'dry_run', rc: null, action: decision.action,
        reason: decision.action === 'skip_copy' ? '同じ md5 の版が X/ にあるので写さない' : `写す先: ${dest}${decision.action === 'overwrite' ? '（上書き）' : ''}` };
    }
    if (decision.action === 'skip_copy') return { status: 'skip', rc: 0, action: decision.action, reason: decision.reason };
    try {
      if (decision.action === 'overwrite') {
        if (md5(dest) !== md5s.x_before) return { status: 'error', rc: 2, reason: '上書きする直前に X/ の版が変わった。上書きしない', exit: 2 };
        backup = { file: path.join(tmp, 'before-overwrite', name), stat: fs.statSync(dest, { bigint: true }) };
        fs.mkdirSync(path.dirname(backup.file), { recursive: true });
        fs.copyFileSync(dest, backup.file);
        fs.copyFileSync(work, dest);
      } else {
        fs.copyFileSync(work, dest, fs.constants.COPYFILE_EXCL);
      }
      return { status: 'ok', rc: 0, action: decision.action, dest, ...(backup ? { backup: backup.file } : {}) };
    } catch (e) {
      return { status: 'error', rc: 2, reason: `写せない: ${e.message}`, exit: 2 };
    }
  });

  await step('md5', async () => {
    if (o.dryRun) return { status: 'dry_run', rc: null, work: md5s.work };
    md5s.dest = md5(dest);
    const now = md5(work);
    if (md5s.dest === md5s.work && now === md5s.work) return { status: 'ok', rc: 0, work: md5s.work, dest: md5s.dest };
    return { status: 'error', rc: 2, work: md5s.work, work_now: now, dest: md5s.dest,
      reason: now !== md5s.work ? '置いている間に作業ファイルが変わった' : '写し元と写し先の md5 が違う', exit: 2 };
  });

  await step('verify', async () => {
    const r = await runChild('verify', 'verify-longpost.js', ['--file', target(), '--out', verifyOut, ...(o.longOnly ? ['--long-only'] : [])], tmp);
    const txt = readIf(verifyOut) || '';
    const fc = txt.match(/^FAIL件数: (\d+)$/m);
    const base = {
      ...childRec(r), file: target(), report: verifyOut, fail_count: fc ? Number(fc[1]) : null,
      fail_items: txt.split('\n').filter((l) => /^FAIL /.test(l)).map((l) => l.slice(5).split(':')[0]),
    };
    if (ranOk(r)) return { status: 'ok', ...base };
    if (!r.timedOut && !r.spawnErr && r.rc === 1) {
      return { status: 'fail', ...base, reason: `verify-longpost に FAIL がある（${base.fail_items.join(' ') || 'レポートを見る'}）。作業ファイルを直して Step 7.8 から`, exit: 1 };
    }
    return { status: 'error', ...base, reason: whyNot(r), exit: 2 };
  });

  await step('snapshot', async () => {
    const drafts = o.dryRun ? path.join(tmp, 'drafts') : draftsDir;
    const r = await runChild('snapshot', 'style-ledger.js', ['snapshot', '--file', target(), '--drafts', drafts], tmp);
    const base = { ...childRec(r), result: parseJson(r.stdout.trim()) };
    if (ranOk(r)) return { status: 'ok', ...base };
    return { status: 'error', ...base, reason: whyNot(r), exit: 2 };
  });

  await step('record', async () => {
    if (o.noRecord) return { status: 'skip', rc: null, reason: '--no-record' };
    if (o.dryRun) return { status: 'dry_run', rc: null, reason: 'record_check と同じ（一時フォルダに書いた）。本番は <x-dir>/_reach/applied/<投稿日>.json に書く' };
    const r = await runChild('record', 'reach-learnings.js', ['record', '--file', dest, '--dir', xDir, ...recArgs], tmp);
    const base = { ...childRec(r), result: parseJson(r.stdout.trim()) };
    if (ranOk(r)) return { status: 'ok', ...base };
    return { status: 'error', ...base, reason: whyNot(r), exit: 2 };
  });

  await step('neta', async () => {
    const r = await runChild('neta', 'update-neta-file.js', ['--neta-file', netaFile, '--filename', name, ...(o.dryRun ? ['--dry-run'] : [])], tmp);
    const res = parseJson(r.stdout.trim());
    const base = {
      ...childRec(r),
      result: res ? { skipped: !!res.skipped, reason: res.reason || null, link: res.link || null, insertPosition: res.insertPosition ?? null, message: res.message || null } : null,
    };
    if (ranOk(r)) return { status: 'ok', ...base };
    return { status: 'error', ...base, reason: whyNot(r), exit: 2 };
  });

  await step('archive', async () => {
    if (!o.archive) return { status: 'skip', rc: null, reason: '--archive なし' };
    const sel = selectArchive(xDir, date);
    const done = o.dryRun ? { moved: [], errors: [] } : doArchive(sel, xDir);
    const names = o.dryRun ? sel.move.map((x) => x.name) : done.moved.map((x) => x.name);
    const links = scanPathLinks(linkRoot, names);
    const base = {
      base_date: sel.base_date, cutoff: sel.cutoff, rule: sel.rule,
      selected: sel.move.map((x) => ({ name: x.name, date: x.date })), moved: done.moved, conflicts: sel.conflicts, kept: sel.kept,
      link_root: linkRoot, scanned_md: links.scanned, path_links: links.hits,
    };
    if (done.errors.length) return { status: 'error', rc: 2, ...base, errors: done.errors, reason: `旧/ へ移せなかった: ${done.errors[0].name}: ${done.errors[0].error}`, exit: 2 };
    return { status: o.dryRun ? 'dry_run' : 'ok', rc: o.dryRun ? null : 0, ...base };
  });

  await step('run_log', async () => {
    if (runLogText === null) return { status: 'skip', rc: null, reason: '--run-log なし' };
    const t = runLogTarget(xDir, date);
    const other = t.other ? { kept_other: t.other, note: `${path.basename(t.other)} は place.js の形でないので上書きしない` } : {};
    if (t.existing === 'blocked') return { status: 'error', rc: 2, path: t.path, ...other, reason: `${path.basename(t.path)} も place.js の形でない。書かない`, exit: 2 };
    if (o.dryRun) return { status: 'dry_run', rc: null, path: t.path, ...other };
    const arch = stages.find((s) => s.name === 'archive') || {};
    // review は作れなくても段の rc を変えない（buildReview は投げない作りだが、念のため受け止める）
    const reviewDir = path.dirname(runLogPath);
    let review;
    try { review = buildReview(reviewDir); } catch (e) { review = { dir: reviewDir, assemble: null, apply: null, reasons: { review: `作れなかった: ${e && e.message || e}` } }; }
    writeJsonAtomic(t.path, {
      schema: RUN_SCHEMA, date, file: name, dest, placed_at: new Date().toISOString(),
      run_log: { source: runLogPath, text: runLogText, ...parseRunLog(runLogText) },
      place: {
        stages: stages.map((s) => ({ name: s.name, status: s.status, rc: s.rc, ms: s.ms })),
        md5: md5s, archive_moved: (arch.moved || []).map((x) => x.name), archive_conflicts: (arch.conflicts || []).map((x) => x.name),
      },
      review,
    });
    runReview = review;
    return { status: 'ok', rc: 0, path: t.path, overwrote: t.existing === 'ours', ...other };
  });

  // md5 か verify で止まったら、この回に写した分を戻す（X/ を回す前のままにする）
  let rollback = null;
  if (!o.dryRun && (stoppedAt === 'md5' || stoppedAt === 'verify')) {
    const copyRec = stages.find((s) => s.name === 'copy');
    if (!copyRec || copyRec.status !== 'ok') rollback = { done: false, reason: '写していない（前からあった版はそのまま）' };
    else {
      try {
        if (backup) {
          // copyFileSync は mtime を写さないので utimesSync で戻す（秒の小数で渡すため1マイクロ秒未満はずれる）
          fs.copyFileSync(backup.file, dest);
          fs.utimesSync(dest, Number(backup.stat.atimeNs) / 1e9, Number(backup.stat.mtimeNs) / 1e9);
          const diffNs = Number(fs.statSync(dest, { bigint: true }).mtimeNs - backup.stat.mtimeNs);
          const same = md5(dest) === md5s.x_before;
          rollback = { done: same, action: 'restored', reason: same ? '上書きする前の X/ の版に戻した' : '戻したが md5 が前の版と違う（X/ を確かめる）', backup: backup.file, mtime_diff_ns: diffNs };
          if (!same) exit = 2;
        } else {
          fs.unlinkSync(dest);
          rollback = { done: true, action: 'removed', reason: 'この回に写したファイルを X/ から外した（X/ は回す前のまま）' };
        }
      } catch (e) {
        rollback = { done: false, reason: `戻せなかった（X/ を確かめる）: ${e.message}`, dest };
        exit = 2;
      }
    }
  }

  // 止まった回の記録（--run-log があり --dry-run でないときだけ。戻しの後に書く。書けなくても終了コードと戻しは変えない）
  let stoppedLog = null;
  if (stoppedAt && runLogText !== null && !o.dryRun) {
    const sp = path.join(xlp.reachDir(xDir), 'runs', `${date}.stopped.json`);
    try {
      writeJsonAtomic(sp, {
        schema: STOPPED_SCHEMA, date, file: name, dest, stopped_at: stoppedAt, reason, rc: exit, written_at: new Date().toISOString(),
        run_log: { source: runLogPath, text: runLogText, ...parseRunLog(runLogText) },
        place: { stages: stages.map((s) => ({ name: s.name, status: s.status, rc: s.rc, ms: s.ms ?? null })), md5: md5s, rollback },
      });
      stoppedLog = { path: sp, written: true };
    } catch (e) {
      stoppedLog = { path: sp, written: false, reason: `書けなかった（終了コードと戻しは変えない）: ${e && e.message || e}` };
    }
  }

  const planned = [
    `fs.copyFileSync(${quote(work)}, ${quote(dest)})`,
    cmdLine('verify-longpost.js', ['--file', dest, '--out', '<一時フォルダ>/verify.txt', ...(o.longOnly ? ['--long-only'] : [])]),
    cmdLine('style-ledger.js', ['snapshot', '--file', dest, '--drafts', draftsDir]),
    ...(o.noRecord ? [] : [cmdLine('reach-learnings.js', ['record', '--file', dest, '--dir', xDir, ...recArgs])]),
    cmdLine('update-neta-file.js', ['--neta-file', netaFile, '--filename', name]),
    ...(o.archive ? ['fs.renameSync(<X>/<名前>, <X>/旧/<名前>)  # archive の selected の分'] : []),
    ...(runLogText !== null ? [`write ${runLogTarget(xDir, date).path}`] : []),
  ];
  const wallMs = Number((process.hrtime.bigint() - t0) / 1000000n);
  const summaryFile = outPath || path.join(tmp, 'summary.json');
  const summary = {
    tool: 'place', rc: exit, verdict: exit === 0 ? (o.dryRun ? 'dry_run' : 'placed') : exit === 1 ? 'fail' : 'error',
    dry_run: !!o.dryRun, stopped_at: stoppedAt, reason,
    work_file: work, name, date, dest, x_dir: xDir, neta_file: netaFile,
    drafts_dir: o.dryRun ? path.join(tmp, 'drafts') : draftsDir,
    applied_dir: o.dryRun ? path.join(tmp, 'applied-check') : path.join(xlp.reachDir(xDir), 'applied'),
    options: { long_only: !!o.longOnly, archive: !!o.archive, no_record: !!o.noRecord, overwrite_md5: o.overwriteMd5 || null, run_log: runLogPath },
    learn,
    md5: md5s, rollback, stopped_log: stoppedLog, log_usage: null, stages,
    ...(o.dryRun ? { commands: planned } : {}),
    work_dir: tmp, started_at: started, wall_ms: wallMs,
  };
  // 使った記録は戻しと stopped.json の後。runs は書いた runs のファイル名（run_log の段が書いた回か、stopped.json を書けた回）
  const runLogRec = stages.find((s) => s.name === 'run_log') || {};
  const runsFile = runLogRec.status === 'ok' ? path.basename(runLogRec.path) : stoppedLog && stoppedLog.written ? path.basename(stoppedLog.path) : null;
  finishSummary(summary, { review: runReview, runs: runsFile });

  const g = (n) => stages.find((s) => s.name === n) || {};
  if (exit === 0) {
    const rec = o.dryRun ? g('record_check') : g('record');
    const arch = g('archive');
    const parts = [
      `place rc=0 ${o.dryRun ? 'dry-run（何も書いていない）' : '置いた'}: ${name}`,
      `copy ${g('copy').status}`,
      `verify FAIL${g('verify').fail_count ?? '?'}`,
      `snapshot ${g('snapshot').result && g('snapshot').result.path ? g('snapshot').result.path : g('snapshot').status}`,
      o.noRecord ? 'record 回さない' : `record ${o.dryRun ? '確認だけ' : 'ok'} variety_warn ${rec.result ? rec.result.variety_warn ?? '?' : '?'}`,
      `00ネタ ${g('neta').result ? (g('neta').result.skipped ? '既にある' : o.dryRun ? '追記する' : '追記した') : '?'}`,
      ...(o.archive ? [`旧/へ ${o.dryRun ? `移す ${arch.selected.length}` : `移した ${arch.moved.length}`} 件・移さなかった ${arch.conflicts.length} 件・パスつきリンク ${arch.path_links.length} 件`] : []),
      ...(runLogText !== null ? [`runs ${g('run_log').path}`] : []),
      summaryFile,
    ];
    process.stdout.write(parts.join(' | ') + '\n');
    if (o.archive && arch.conflicts.length) process.stdout.write(`旧/ に同じ名前があって移さなかった: ${arch.conflicts.map((c) => c.name).join(' / ')}\n`);
    if (o.archive && arch.path_links.length) {
      process.stdout.write(`パスつきリンクが残っている（書き換えていない）: ${arch.path_links.slice(0, 5).map((h) => `${h.file}:${h.line}`).join(' / ')}${arch.path_links.length > 5 ? ' …' : ''}\n`);
    }
  } else {
    process.stdout.write(`place rc=${exit} 止めた段: ${stoppedAt}: ${reason}${rollback ? ` | ${rollback.reason}` : ''} | ${summaryFile}\n`);
  }
  noteLogUsage(summary.log_usage);
  return exit;
}

// ---------------------------------------------------------------- selftest
async function selftest() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'place-selftest-'));
  const placeTmps = []; // 回した place の一時フォルダ（通ったら消す）
  // 子の place に渡す env。外の XLP_*（本物の置き場）を空にする（xlp-paths は空の値を未設定と同じに扱う）
  const NO_XLP_ENV = { XLP_OUTPUT_DIR: '', XLP_VAULT_ROOT: '', XLP_NETA_FILE: '', XLP_LOG_FILE: '' };
  const results = [];
  const ok = (label, cond, detail) => results.push({ label, pass: !!cond, ...(cond ? {} : { detail }) });
  const touch = (p, body = '') => { fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, body); };
  const namesIn = (dir) => new Set(fs.readdirSync(dir).map(nfc));
  const listing = (dir) => {
    const out = [];
    const walk = (d) => {
      for (const e of fs.readdirSync(d, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
        const p = path.join(d, e.name);
        const st = fs.statSync(p);
        out.push(`${path.relative(dir, p)}\t${e.isDirectory() ? 'D' : st.size}\t${st.mtimeMs}`);
        if (e.isDirectory()) walk(p);
      }
    };
    walk(dir);
    return out.join('\n');
  };
  const P = 'X長文投稿-prompt作成 - ';
  // 一時のボルト。X/ と 01_Notes は本番と同じく lib/xlp-paths.js で解く（渡す env は XLP_VAULT_ROOT だけ。外の env は見ない）
  const vault = path.join(root, 'vault');
  const vaultEnv = { XLP_VAULT_ROOT: vault };
  const x = xlp.outputDir(undefined, vaultEnv);
  const old = path.join(x, OLD_DIR);
  fs.mkdirSync(path.join(old, '控え_2026-11-06_先に置かれていた版'), { recursive: true });
  for (const d of ['_reach', '_style', '分析']) fs.mkdirSync(path.join(x, d), { recursive: true });
  const F = {
    move1: `${P}2026-11-18_いちばん新しい移す回.md`,
    nfd: `${P}2026-11-10_濁点ガギグゲゴのある回.md`,
    edge: `${P}2026-11-19_境目の回.md`,
    base: `${P}2026-12-03_今回の回.md`,
    future: `${P}2026-12-05_先の予約.md`,
    reserved: `${P}2026-99-99_予約分.md`,
    badcal: `${P}2026-02-30_暦に無い日付.md`,
    neta: NETA_NAME,
    conflict: `${P}2026-11-05_旧にも同じ名前.md`,
    genome: 'X長文投稿-スタイルゲノム取り出し.md',
    pasted: 'Pasted Image 20260315130716_787.png.md',
    png: 'orca-paste-1.png',
  };
  for (const [k, n] of Object.entries(F)) touch(path.join(x, k === 'nfd' ? n.normalize('NFD') : n), `本文 ${k}`);
  touch(path.join(old, F.conflict), '旧の版');
  const dirs = [`${P}2026-10-01_日付つきのフォルダ.md`, `${P}2024-12-07_人生の目的のスコープを絞る.mdepo_root=$(git rev-parse --show-toplevel 2>`];
  for (const d of dirs) touch(path.join(x, d, '中身.txt'), 'フォルダの中');
  const fixed = new Date('2026-11-18T10:00:00Z');
  fs.utimesSync(path.join(x, F.move1), fixed, fixed);

  // 1. 日付の計算
  ok('14日前: 月をまたぐ（2026-12-03 → 2026-11-19）', addDays('2026-12-03', -14) === '2026-11-19');
  ok('14日前: うるう年の2月（2028-03-01 → 2028-02-16）', addDays('2028-03-01', -14) === '2028-02-16');
  ok('14日前: 年をまたぐ（2027-01-05 → 2026-12-22）', addDays('2027-01-05', -14) === '2026-12-22');

  // 2. 選び方（移さない）
  const sel = selectArchive(x, '2026-12-03');
  const moveNames = sel.move.map((m) => m.name);
  ok('移すのは基準日の14日前より前の投稿ファイルだけ（NFD の名前も NFC で見る）', JSON.stringify(moveNames) === JSON.stringify([F.nfd, F.move1]), moveNames);
  ok('14日前ちょうど（2026-11-19）と基準日の回は残す', !moveNames.includes(F.edge) && sel.kept.recent === 2, sel.kept);
  ok('基準日より後の予約は残す', sel.kept.future.includes(F.future));
  ok('暦に無い日付（2026-99-99・2026-02-30）は残す', sel.kept.reserved.includes(F.reserved) && sel.kept.reserved.includes(F.badcal));
  ok('0000-00-00 のネタ一覧は残す', sel.kept.neta.includes(NETA_NAME));
  ok('日付の無いファイルは残す', [F.genome, F.pasted, F.png].every((n) => sel.kept.undated.includes(n)), sel.kept.undated);
  ok('フォルダは日付があっても移さない', dirs.every((d) => sel.kept.folders.includes(nfc(d))), sel.kept.folders);
  ok('旧/ に同じ名前があれば移さずに報告する', sel.conflicts.length === 1 && sel.conflicts[0].name === F.conflict, sel.conflicts);
  ok('基準日を1日進めると 2026-11-19 の回も移す', selectArchive(x, '2026-12-04').move.some((m) => m.name === F.edge));
  let threw = false;
  try { selectArchive(x, '2026-99-99'); } catch (_) { threw = true; }
  ok('基準日が暦に無い日付なら選ばない', threw);

  // 3. 移す・パスつきリンク
  const stem = F.move1.replace(/\.md$/, '');
  const linkFile = path.join(xlp.requireVaultRoot('01_Notes', vaultEnv), '01_Notes', 'リンクの試験.md');
  const linkBody = [
    `- [[05_Project/X/${stem}]]`,
    `- [[05_Project/X/${stem}.md|別名]]`,
    `- [リンク](05_Project/X/${encodeURI(F.move1)})`,
    `- [[${stem}]]`,
    `- [[05_Project/X/旧/${stem}]]`,
    `- [[05_Project/X/${F.edge.replace(/\.md$/, '')}]]`,
  ].join('\n');
  touch(linkFile, linkBody);
  touch(path.join(vault, '.obsidian', 'メモ.md'), `[[05_Project/X/${stem}]]`);
  touch(path.join(vault, 'logs', 'sync.md'), `[[05_Project/X/${stem}]]`);
  const mtimeBefore = fs.statSync(path.join(x, F.move1)).mtimeMs;
  const done = doArchive(sel, x);
  const oldNow = namesIn(old);
  const xNow = namesIn(x);
  ok('移した2件は X/ から消え、旧/ 直下にある', done.errors.length === 0 && done.moved.length === 2
    && [F.move1, F.nfd].every((n) => oldNow.has(n) && !xNow.has(n))
    && fs.readdirSync(path.join(old, '控え_2026-11-06_先に置かれていた版')).length === 0, { done, oldNow: [...oldNow] });
  ok('mtime を残す', fs.statSync(path.join(old, F.move1)).mtimeMs === mtimeBefore && done.moved.every((m) => m.mtime_kept));
  ok('旧/ の同じ名前のファイルも X/ の版も書き換えない', readIf(path.join(old, F.conflict)) === '旧の版' && readIf(path.join(x, F.conflict)) === '本文 conflict');
  ok('移さないものは X/ に残る', [F.edge, F.base, F.future, F.reserved, F.badcal, F.neta, F.genome, F.pasted, F.png].every((n) => xNow.has(n))
    && dirs.every((d) => isDir(path.join(x, d)) && isFile(path.join(x, d, '中身.txt'))));
  const links = scanPathLinks(vault, done.moved.map((m) => m.name));
  ok('パスつきリンクを3件見つける（名前だけ・旧/ を指すもの・移さない回・点で始まるフォルダ・logs は数えない）',
    links.hits.length === 3 && links.hits.every((h) => h.file === path.join('01_Notes', 'リンクの試験.md')) && links.hits.map((h) => h.line).join(',') === '1,2,3', links.hits);
  ok('リンクは書き換えない', readIf(linkFile) === linkBody);
  ok('移したものが無ければリンクを探さない', scanPathLinks(vault, []).scanned === 0);

  // 4. 同じ日付の版
  const N = `${P}2026-12-03_今回.md`;
  const A = 'a'.repeat(32);
  const B = 'b'.repeat(32);
  ok('同じ日付の版が無ければ写す', decideSameDate([], N, A).action === 'copy');
  ok('同じ名前・同じ md5 なら写さずに続ける', decideSameDate([{ where: 'X', name: N, md5: A }], N, A).action === 'skip_copy');
  ok('同じ名前で md5 が違えば止める', decideSameDate([{ where: 'X', name: N, md5: B }], N, A).action === 'stop');
  ok('控えた md5 が X/ の版と同じなら上書き', decideSameDate([{ where: 'X', name: N, md5: B }], N, A, B).action === 'overwrite');
  ok('控えた md5 が X/ の版と違えば止める', decideSameDate([{ where: 'X', name: N, md5: B }], N, A, 'c'.repeat(32)).action === 'stop');
  ok('別の名前で同じ日付があれば止める', decideSameDate([{ where: 'X', name: N.replace('今回', '別の題'), md5: A }], N, A).action === 'stop');
  ok('旧/ に同じ日付があれば止める', decideSameDate([{ where: OLD_DIR, name: N, md5: A }], N, A).action === 'stop');
  ok('--overwrite-md5 を渡したのに X/ に版が無ければ止める', decideSameDate([], N, A, B).action === 'stop');
  const hits = sameDateHits(x, '2026-11-05');
  ok('同じ日付の版は X/ 直下と 旧/ 直下の両方から拾う', hits.length === 2 && hits.some((h) => h.where === 'X') && hits.some((h) => h.where === OLD_DIR), hits);
  ok('フォルダは同じ日付の版に数えない', sameDateHits(x, '2026-10-01').length === 0);

  // 5. times.txt と runs/
  const rl = parseRunLog('09:00 段1 開始\n09:12 段2\n\n10:05:30 段8\n要約 書き手0回\n');
  ok('times.txt の時刻の差を分で出す', rl.rows[0].minutes_to_next === 12 && rl.rows[1].minutes_to_next === 53.5 && rl.rows[2].minutes_to_next === null && rl.total_minutes === 65.5, rl);
  ok('日をまたいでも負にならない', parseRunLog('23:50 a\n00:10 b').rows[0].minutes_to_next === 20);
  ok('時刻の無い行もそのまま残す', rl.rows.some((r) => r.time === null && r.text === '要約 書き手0回'));
  ok('日付（2026-11-28）は時刻に読まない', parseRunLog('2026-11-28 段1').rows[0].time === null);
  const runsDir = path.join(x, '_reach', 'runs');
  ok('runs/ に無ければ <日付>.json', runLogTarget(x, '2026-12-03').path === path.join(runsDir, '2026-12-03.json'));
  touch(path.join(runsDir, '2026-11-09.json'), JSON.stringify({ 投稿日: '2026-11-09' }));
  const t2 = runLogTarget(x, '2026-11-09');
  ok('ほかの形の runs/<日付>.json は上書きせず <日付>.place.json へ', t2.path === path.join(runsDir, '2026-11-09.place.json') && t2.other === path.join(runsDir, '2026-11-09.json'));
  touch(path.join(runsDir, '2026-11-10.json'), JSON.stringify({ schema: RUN_SCHEMA }));
  ok('place.js が書いた runs/<日付>.json は上書きする', runLogTarget(x, '2026-11-10').existing === 'ours');

  // 6. learn-*.txt の読み方（--learn-dir。材料は vault の外に置く）
  const LD = (n, files) => {
    const d = path.join(root, 'learn', n);
    fs.mkdirSync(d, { recursive: true });
    for (const [f, body] of Object.entries(files)) fs.writeFileSync(path.join(d, f), body);
    return d;
  };
  const BOM = String.fromCharCode(0xfeff);
  const ldOk = LD('ok', {
    'learn-long-a.txt': 'L-O-01 | 外した | 題名が長くなる\n\nS-O-10｜当てた｜書き出しを問いに\n',
    'learn-posts-1-4.txt': `${BOM}S-O-10 | 当てた | 投稿2でも当てた\r\nL-O-01 | 外した | 題名が長くなる\r\nS-E-02 | 外した | 締めが命令形になる\r\n`,
    'learn-posts-5-8.txt': 'L-O-01 | 外した | 段の並びに合わない\nS-O-11 | 当てた | 問いで始め; 次に事実\n',
    'learn-post9.txt': 'S-E-02 | 外した | 締めが命令形になる\n',
    'notes.txt': 'X-X-99 | 当てた | 読まないファイル\n',
    'learn-memo.json': '{}',
  });
  const ldBad = LD('bad', {
    'learn-long-a.txt': 'S-O-10 | 当てた | よい\nS-O-10 当てた 区切りが無い\n',
    'learn-post9.txt': 'L-O-01 | 外した | \nL-O-01 | 外した | 理由a;理由b\nS-E-02 | 当てた | a | b\ns-o-10 | 当てた | 小文字\n',
  });
  const ldConf = LD('conflict', {
    'learn-long-a.txt': 'S-O-10 | 当てた | 問いで始めた\n',
    'learn-posts-1-4.txt': 'L-O-01 | 外した | 合わない\nS-O-10 | 外した | 投稿には合わない\n',
  });
  const ldEmpty = LD('empty', { 'times.txt': '09:00 段1\n', 'learn-memo.json': '{}' });
  const L1 = readLearnDir(ldOk);
  ok('learn: 当てたは --applied、外したは --skipped にまとめる（初めて出た順・同じ ID と向きは1つ）',
    JSON.stringify(L1.applied) === JSON.stringify(['S-O-10', 'S-O-11']) && L1.applied_arg === 'S-O-10,S-O-11', L1);
  ok('learn: 同じ ID の外した理由は「／」でつなぎ、同じ理由は1つにする',
    L1.skipped_arg === 'L-O-01:題名が長くなる／段の並びに合わない;S-E-02:締めが命令形になる', L1.skipped);
  ok('learn: 全角の ｜・BOM・CRLF・空行を読み、learn-*.txt 以外は読まない',
    JSON.stringify(L1.files) === JSON.stringify([
      { file: 'learn-long-a.txt', rows: 2 }, { file: 'learn-post9.txt', rows: 1 }, { file: 'learn-posts-1-4.txt', rows: 3 }, { file: 'learn-posts-5-8.txt', rows: 2 },
    ]) && !L1.applied.includes('X-X-99'), L1.files);
  ok('learn: 当てた行の理由の ; は見ない（record に渡らない）', L1.reason === null && !L1.bad_lines.length && !L1.conflicts.length, L1);
  const L2 = readLearnDir(ldBad);
  ok('learn: 形の合わない行は ファイル名:行番号 で返し、record に渡す値を作らない',
    !!L2.reason && L2.bad_lines.map((b) => b.at).join(',') === 'learn-long-a.txt:2,learn-post9.txt:1,learn-post9.txt:2,learn-post9.txt:3,learn-post9.txt:4'
    && L2.applied_arg === null && L2.skipped_arg === null && L2.reason.includes('learn-post9.txt:4'), L2.bad_lines);
  ok('learn: 理由が空・外した理由の ;・| が3つ以上を分けて書く',
    L2.bad_lines.length === 5 && /理由が空/.test(L2.bad_lines[1].why) && /;/.test(L2.bad_lines[2].why) && /3つ以上/.test(L2.bad_lines[3].why), L2.bad_lines);
  const L3 = readLearnDir(ldConf);
  const c0 = L3.conflicts[0] || {};
  ok('learn: 当てたと外したに分かれた ID は両方の ファイル名:行番号 を返し、値を作らない',
    !!L3.reason && L3.conflicts.length === 1 && c0.id === 'S-O-10' && (c0.applied_at || []).join() === 'learn-long-a.txt:1'
    && (c0.skipped_at || []).join() === 'learn-posts-1-4.txt:2' && L3.reason.includes('learn-long-a.txt:1') && L3.reason.includes('learn-posts-1-4.txt:2')
    && L3.applied_arg === null && L3.skipped_arg === null, L3);
  const L4 = readLearnDir(ldEmpty);
  ok('learn: learn-*.txt が1本も無ければ止め、--no-record を案内する', !!L4.reason && L4.reason.includes('--no-record') && L4.files.length === 0, L4);

  // 7. 引数の誤りは何も書く前に rc 2
  const learnTimes = path.join(root, 'learn', 'times.txt');
  touch(learnTimes, '09:00 段1\n09:10 段8\n');
  const work = path.join(root, 'work');
  const wf = path.join(work, N);
  touch(wf, '本文');
  touch(path.join(work, `${P}2026-99-99_予約.md`), '本文');
  touch(path.join(work, 'memo.md'), '本文');
  const before = listing(vault);
  const sum = path.join(root, 'bad-summary.json');
  const cases = [
    ['--work-file が無い', ['--x-dir', x]],
    ['知らない引数', ['--work-file', wf, '--x-dir', x, '--force']],
    ['--out に .md', ['--work-file', wf, '--x-dir', x, '--out', path.join(root, 's.md')]],
    ['--no-record と --applied', ['--work-file', wf, '--x-dir', x, '--no-record', '--applied', 'S-O-10']],
    ['作業ファイルが X/ の中', ['--work-file', path.join(x, F.base), '--x-dir', x]],
    ['予約分で --archive', ['--work-file', path.join(work, `${P}2026-99-99_予約.md`), '--x-dir', x, '--archive']],
    ['名前が投稿ファイルの形でない', ['--work-file', path.join(work, 'memo.md'), '--x-dir', x]],
    ['--run-log のファイルが無い', ['--work-file', wf, '--x-dir', x, '--run-log', path.join(root, 'nai.txt')]],
    ['--overwrite-md5 が md5 でない', ['--work-file', wf, '--x-dir', x, '--overwrite-md5', 'xyz']],
    ['00ネタファイルが無い', ['--work-file', wf, '--x-dir', x, '--neta-file', path.join(root, 'nai.md')]],
    ['--learn-dir と --applied', ['--work-file', wf, '--x-dir', x, '--learn-dir', ldOk, '--applied', 'S-O-10']],
    ['--learn-dir と --skipped', ['--work-file', wf, '--x-dir', x, '--learn-dir', ldOk, '--skipped', 'S-O-10:理由']],
    ['--learn-dir と --no-record', ['--work-file', wf, '--x-dir', x, '--learn-dir', ldOk, '--no-record']],
    ['--learn-dir がフォルダでない', ['--work-file', wf, '--x-dir', x, '--learn-dir', path.join(root, 'learn', 'nai')]],
    ['learn-*.txt が無い', ['--work-file', wf, '--x-dir', x, '--learn-dir', ldEmpty, '--run-log', learnTimes]],
    ['学びが分かれた', ['--work-file', wf, '--x-dir', x, '--learn-dir', ldConf, '--run-log', learnTimes]],
    ['行の形が崩れた', ['--work-file', wf, '--x-dir', x, '--learn-dir', ldBad, '--run-log', learnTimes]],
    // 置き場が決まらない（--x-dir・--neta-file・--link-root を渡さず、env も足りない）。推測した場所へ書かずに rc 2
    ['出力先が決まらない', ['--work-file', wf, '--no-record'], {}],
    ['00ネタが決まらない', ['--work-file', wf, '--no-record'], { XLP_OUTPUT_DIR: x }],
    ['リンクを探す根が決まらない', ['--work-file', wf, '--no-record', '--archive', '--neta-file', path.join(x, NETA_NAME)], { XLP_OUTPUT_DIR: x }],
  ];
  const badRes = {};
  for (const [label, args, env] of cases) {
    const r = spawnSync(process.execPath, [__filename, ...args, ...(args.includes('--out') ? [] : ['--out', sum])], { encoding: 'utf8', env: { ...process.env, ...NO_XLP_ENV, ...(env || {}) } });
    const j = parseJson(readIf(sum) || '');
    badRes[label] = j || {};
    ok(`引数の誤りは rc 2: ${label}`, r.status === 2 && (args.includes('--out') || (j && j.rc === 2 && j.stopped_at === 'args')), { status: r.status, stdout: r.stdout });
    try { fs.unlinkSync(sum); } catch (_) { /* 無ければよい */ }
  }
  ok('引数の誤りでは X/ に何も書かない', listing(vault) === before);
  const xlpLabels = ['出力先が決まらない', '00ネタが決まらない', 'リンクを探す根が決まらない'];
  ok('置き場が決まらない回は、理由に決まらなかったもの（出力先・00ネタ・リンクを探す根）を書く',
    [/出力先.*決まらない/, /00ネタ.*決まらない/, /リンクを探す根.*決まらない/].every((re, i) => re.test(badRes[xlpLabels[i]].reason || '')),
    xlpLabels.map((l) => badRes[l].reason));
  {
    // env の XLP_VAULT_ROOT だけで置き場が決まる回（--x-dir・--neta-file を渡さない）。--dry-run なので X/ には何も書かない
    const sumV = path.join(root, 'vault-env-summary.json');
    const beforeV = listing(vault);
    const r = spawnSync(process.execPath, [__filename, '--work-file', wf, '--no-record', '--dry-run', '--out', sumV], { encoding: 'utf8', timeout: TIMEOUT_MS, env: { ...process.env, ...NO_XLP_ENV, ...vaultEnv } });
    const j = parseJson(readIf(sumV) || '') || {};
    if (j.work_dir) placeTmps.push(j.work_dir);
    ok('env の XLP_VAULT_ROOT だけで回すと X/ は <ボルト>/05_Project/X、00ネタはその下の同じ名前になり、--dry-run で何も書かない',
      j.x_dir === x && j.neta_file === path.join(x, NETA_NAME) && j.stopped_at !== 'args' && listing(vault) === beforeV,
      { status: r.status, x_dir: j.x_dir, neta_file: j.neta_file, stopped_at: j.stopped_at, reason: j.reason });
  }
  ok('--learn-dir と --applied・--skipped・--no-record を一緒に使った回は、理由にそう書く',
    ['--learn-dir と --applied', '--learn-dir と --skipped', '--learn-dir と --no-record'].every((l) => /--learn-dir と .*一緒に使えない/.test(badRes[l].reason || '')),
    ['--learn-dir と --applied', '--learn-dir と --skipped', '--learn-dir と --no-record'].map((l) => badRes[l].reason));
  const bNo = badRes['learn-*.txt が無い'];
  ok('learn-*.txt が無い回は --no-record を案内し、まとめ JSON の learn.files が空', /--no-record/.test(bNo.reason || '') && bNo.learn && bNo.learn.files.length === 0, bNo);
  const bConf = badRes['学びが分かれた'];
  const bc = (bConf.learn && bConf.learn.conflicts && bConf.learn.conflicts[0]) || {};
  ok('学びが分かれた回はまとめ JSON の learn.conflicts に両方の ファイル名:行番号 を書き、record に渡す値は無い',
    bc.id === 'S-O-10' && (bc.applied_at || []).join() === 'learn-long-a.txt:1' && (bc.skipped_at || []).join() === 'learn-posts-1-4.txt:2'
    && bConf.learn.applied_arg === null && bConf.learn.skipped_arg === null && (bConf.stages || []).length === 0, bConf);
  const bBad = badRes['行の形が崩れた'];
  ok('行の形が崩れた回はまとめ JSON の learn.bad_lines に ファイル名:行番号 を書く',
    bBad.learn && bBad.learn.bad_lines.map((b) => b.at).join(',') === 'learn-long-a.txt:2,learn-post9.txt:1,learn-post9.txt:2,learn-post9.txt:3,learn-post9.txt:4', bBad.learn);
  ok('学びが分かれた・崩れた・無い回は --run-log があっても stopped.json を書かない（段を回していない）',
    !isFile(path.join(x, '_reach', 'runs', '2026-12-03.stopped.json')));
  ok('--learn-dir を使わない回のまとめ JSON の learn は null', badRes['--overwrite-md5 が md5 でない'].learn === null, badRes['--overwrite-md5 が md5 でない']);

  // 8. runs の review（assemble.json・apply-*.json の数え方）
  const rvd = path.join(root, 'review', 'full');
  touch(path.join(rvd, 'assemble.json'), JSON.stringify({ tool: 'assemble', rc: 1, xl_check: { rc: 1, failed: ['verify-longpost'], highlights: { verify_fail: 3, crs_fail: 0, crs_v3_warn: 2 } } }));
  touch(path.join(rvd, 'apply-1.json'), JSON.stringify({
    tool: 'apply-review', rc: 0, dry_run: false, rejected: [{ no: 3 }], applied: [
      { no: 1, src: 'merged.txt:2', origin: 'rv1-a, rv1-b（rv1-b の直した後: 別の案, もう一つ）' },
      { no: 2, src: 'merged.txt:3', origin: 'rv1-a' },
    ],
  }));
  touch(path.join(rvd, 'apply-1.xl-check.json'), JSON.stringify({ tool: 'xl-check', rc: 0 }));
  touch(path.join(rvd, 'apply-2.json'), JSON.stringify({ tool: 'apply-review', rc: 1, dry_run: false, rolled_back: true, applied: [{ no: 1, src: 'rv2.txt:4' }], rejected: [] }));
  touch(path.join(rvd, 'apply-10.json'), JSON.stringify({ tool: 'apply-review', rc: 2, rc_reasons: ['bad_args'], errors: ['--fixes が無い'] }));
  touch(path.join(rvd, 'apply-x.json'), '{ 壊れた');
  const R1 = buildReview(rvd);
  const RA = R1.apply || [];
  ok('review: assemble.json の xl_check（見直しの前の rc と FAIL の件数）を写す',
    R1.assemble && R1.assemble.xl_rc === 1 && JSON.stringify(R1.assemble.failed) === '["verify-longpost"]' && R1.assemble.verify_fail === 3
    && R1.assemble.crs_fail === 0 && R1.assemble.crs_v3_warn === 2 && !R1.reasons.assemble, R1.assemble);
  ok('review: apply-*.json は数の順に並べ、.xl-check.json は数えない', RA.map((a) => a.file).join(',') === 'apply-1.json,apply-2.json,apply-10.json,apply-x.json', RA);
  ok('review: 2人とも出した指摘は両方に1つずつ数える（直した後の違いの中の「, 」は役に数えない）',
    RA[0] && RA[0].rc === 0 && RA[0].applied === 2 && RA[0].rejected === 1 && JSON.stringify(RA[0].applied_by_origin) === JSON.stringify({ 'rv1-a': 2, 'rv1-b': 1 }), RA[0]);
  ok('review: origin の無い指摘は src の名前（rv2.txt:4 → rv2）に数え、rolled_back を残す',
    RA[1] && RA[1].applied === 1 && JSON.stringify(RA[1].applied_by_origin) === '{"rv2":1}' && RA[1].rolled_back === true && RA[1].rc === 1, RA[1]);
  ok('review: applied の無い1本・読めない1本は数を null にして理由を書く（ほかの本は数える）',
    RA[2] && RA[2].applied === null && RA[2].rejected === null && RA[2].rc === 2 && /applied/.test(RA[2].reason || '')
    && RA[3] && RA[3].applied === null && RA[3].rc === null && /JSON/.test(RA[3].reason || ''), RA.slice(2));
  const rvEmpty = path.join(root, 'review', 'empty');
  fs.mkdirSync(rvEmpty, { recursive: true });
  const R2 = buildReview(rvEmpty);
  ok('review: assemble.json も apply-*.json も無ければ両方 null にして理由を書く',
    R2.assemble === null && R2.apply === null && /assemble\.json が無い/.test(R2.reasons.assemble || '') && /apply-\*\.json が無い/.test(R2.reasons.apply || ''), R2);
  const rvBad = path.join(root, 'review', 'bad');
  touch(path.join(rvBad, 'assemble.json'), '{ 壊れた');
  const R3 = buildReview(rvBad);
  touch(path.join(rvBad, 'assemble.json'), JSON.stringify({ tool: 'assemble', rc: 2, stopped_at: 'args' }));
  const R4 = buildReview(rvBad);
  let R5 = null;
  try { R5 = buildReview(path.join(root, 'review', 'nai')); } catch (_) { R5 = null; }
  ok('review: 壊れた assemble.json・xl_check の無い assemble.json・無いフォルダでも投げずに理由を書く',
    R3.assemble === null && /読めない/.test(R3.reasons.assemble || '') && R4.assemble === null && /xl_check が無い/.test(R4.reasons.assemble || '')
    && R5 && R5.assemble === null && R5.apply === null && /フォルダが読めない/.test(R5.reasons.apply || ''), { R3: R3.reasons, R4: R4.reasons, R5: R5 && R5.reasons });

  // 9. 本物のスクリプトで回す: learn-*.txt から組み立てた値が record_check にそのまま渡り、止まった回は stopped.json を書く
  const x2 = xlp.outputDir(undefined, { XLP_VAULT_ROOT: path.join(root, 'vault2') });
  touch(path.join(x2, NETA_NAME), '# ネタ\n');
  fs.mkdirSync(path.join(x2, '_style', 'drafts'), { recursive: true });
  touch(path.join(x2, '_reach', 'learnings.json'), JSON.stringify({
    schema: 'x-reach-learnings/1', measured: '2026-01-01', learnings: [
      { id: 'S-O-10', scope: '短文', where: '書き出し', status: '試し中', strength: '傾向', rule: '試しの決まり（短文）', favored: 'yes' },
      { id: 'L-O-01', scope: '長文', where: '書き出し', status: '試し中', strength: '傾向', rule: '試しの決まり（長文）', favored: 'yes' },
      { id: 'S-E-02', scope: '短文', where: '終わり方', status: '外した', strength: '揺れ', rule: '試しの決まり（外した）', favored: 'no' },
    ],
  }, null, 2));
  const work2 = path.join(root, 'work2');
  const D2 = '2026-12-10';
  const wf2 = path.join(work2, `${P}${D2}_本物で回す回.md`);
  touch(wf2, '# 試しの回\n\n本文だけの短いファイル\n');
  const times2 = path.join(work2, 'times.txt');
  touch(times2, '09:00 段1 開始\n09:40 段8\n');
  const stopped2 = path.join(x2, '_reach', 'runs', `${D2}.stopped.json`);
  const sum2 = path.join(root, 'sum2.json');
  const cli = (args) => {
    try { fs.unlinkSync(sum2); } catch (_) { /* 無ければよい */ }
    const r = spawnSync(process.execPath, [__filename, ...args, '--out', sum2], { encoding: 'utf8', timeout: TIMEOUT_MS, env: { ...process.env, ...NO_XLP_ENV } });
    const j = parseJson(readIf(sum2) || '') || {};
    if (j.work_dir) placeTmps.push(j.work_dir);
    return { status: r.status, j, stdout: r.stdout };
  };
  const args2 = ['--work-file', wf2, '--x-dir', x2, '--learn-dir', work2, '--run-log', times2];
  touch(path.join(work2, 'learn-long-a.txt'), 'S-O-99 | 当てた | 正本に無い ID\n');
  const c1 = cli(args2);
  const s1 = parseJson(readIf(stopped2) || '') || {};
  const s1rc = ((s1.place && s1.place.stages) || []).find((s) => s.name === 'record_check') || {};
  ok('本物: 正本に無い ID は record_check が rc 2 で止め、X/ に写さない',
    c1.status === 2 && c1.j.stopped_at === 'record_check' && c1.j.learn && c1.j.learn.applied_arg === 'S-O-99' && !isFile(path.join(x2, path.basename(wf2))),
    { status: c1.status, stopped_at: c1.j.stopped_at, reason: c1.j.reason, stdout: c1.stdout });
  ok('本物: 止まった回は runs/<投稿日>.stopped.json に times.txt の中身・止めた段・理由・段ごとの ms を書く',
    s1.schema === STOPPED_SCHEMA && s1.stopped_at === 'record_check' && s1.rc === 2 && s1.reason === c1.j.reason && s1.run_log && s1.run_log.text === readIf(times2)
    && typeof s1rc.ms === 'number' && c1.j.stopped_log && c1.j.stopped_log.written === true && c1.j.stopped_log.path === stopped2, { s1, stopped_log: c1.j.stopped_log });
  touch(path.join(work2, 'learn-long-a.txt'), 'L-O-01 | 外した | 題名が長くなる\n');
  touch(path.join(work2, 'learn-posts-1-4.txt'), 'S-O-10 | 当てた | 問いで始めた\nL-O-01 | 外した | 段に合わない\n');
  const c2 = cli(args2);
  const s2 = parseJson(readIf(stopped2) || '') || {};
  const st2 = (n) => (c2.j.stages || []).find((s) => s.name === n) || {};
  const chk2 = c2.j.work_dir ? parseJson(readIf(path.join(c2.j.work_dir, 'applied-check', `${D2}.json`)) || '') : null;
  ok('本物: learn-*.txt から組み立てた --applied・--skipped を record_check がそのまま受け付け、同じ値を記録する',
    st2('record_check').status === 'ok' && c2.j.learn && c2.j.learn.applied_arg === 'S-O-10' && c2.j.learn.skipped_arg === 'L-O-01:題名が長くなる／段に合わない'
    && chk2 && JSON.stringify(chk2.applied) === '["S-O-10"]' && JSON.stringify(chk2.skipped) === JSON.stringify([{ id: 'L-O-01', reason: '題名が長くなる／段に合わない' }]),
    { record_check: st2('record_check'), learn: c2.j.learn, chk2 });
  ok('本物: verify で止まった回は写した分を外し、stopped.json を上書きし、runs/<投稿日>.json は書かない',
    (c2.status === 1 || c2.status === 2) && c2.j.stopped_at === 'verify' && c2.j.rollback && c2.j.rollback.action === 'removed' && !isFile(path.join(x2, path.basename(wf2)))
    && s2.stopped_at === 'verify' && s2.rc === c2.status && s2.place && s2.place.rollback && s2.place.rollback.action === 'removed'
    && !isFile(path.join(x2, '_reach', 'runs', `${D2}.json`)), { status: c2.status, stopped_at: c2.j.stopped_at, reason: c2.j.reason, rollback: c2.j.rollback, s2_stopped_at: s2.stopped_at });

  // 10. 子の代わり（stub）を差し込んで同じプロセスで回す: 全段が通った回の review と、止まった回の stopped.json
  const x3 = xlp.outputDir(undefined, { XLP_VAULT_ROOT: path.join(root, 'vault3') });
  touch(path.join(x3, NETA_NAME), '# ネタ\n');
  fs.mkdirSync(path.join(x3, '_reach'), { recursive: true });
  const work3 = path.join(root, 'work3');
  const times3 = path.join(work3, 'times.txt');
  touch(times3, '10:00 段1\n10:30 段8\n');
  touch(path.join(work3, 'learn-long-a.txt'), 'S-O-10 | 当てた | 問い\nL-O-01 | 外した | 合わない\n');
  const calls = [];
  let verifyRc = 0;
  const stub = async (name, script, args) => {
    calls.push({ name, args });
    if (name === 'verify') fs.writeFileSync(args[args.indexOf('--out') + 1], verifyRc ? 'FAIL 字数: 試し\nFAIL件数: 1\n' : 'FAIL件数: 0\n');
    return {
      rc: name === 'verify' ? verifyRc : 0, signal: null, timedOut: false, spawnErr: null, stderr: '', ms: 1, stdoutPath: null, stderrPath: null, cmd: cmdLine(script, args),
      stdout: name === 'neta' ? JSON.stringify({ skipped: false, link: '[[試し]]' }) : '{}',
    };
  };
  const sum3 = path.join(root, 'sum3.json');
  // more は 11. で log_usage.js の代わり（spawnLogUsage）を差し込むときだけ使う
  const inProc = async (args, more = {}) => {
    try { fs.unlinkSync(sum3); } catch (_) { /* 無ければよい */ }
    const w = process.stdout.write;
    process.stdout.write = () => true;
    let rc;
    try { rc = await place(parseArgs([...args, '--out', sum3]), { run: stub, ...more }); } finally { process.stdout.write = w; }
    const j = parseJson(readIf(sum3) || '') || {};
    if (j.work_dir) placeTmps.push(j.work_dir);
    return { rc, j };
  };
  const runsOf = (xd, d, ext = 'json') => path.join(xd, '_reach', 'runs', `${d}.${ext}`);
  const D3 = '2026-12-11';
  const wf3 = path.join(work3, `${P}${D3}_子の代わりで回す回.md`);
  touch(wf3, '本文\n');
  const base3 = ['--work-file', wf3, '--x-dir', x3, '--learn-dir', work3, '--run-log', times3];
  const p1 = await inProc(base3);
  const r1 = parseJson(readIf(runsOf(x3, D3)) || '') || {};
  ok('子の代わり: assemble.json と apply-*.json が無くても rc 0 で runs に書き、review の両方を null にして理由を書く',
    p1.rc === 0 && r1.schema === RUN_SCHEMA && r1.review && r1.review.dir === work3 && r1.review.assemble === null && r1.review.apply === null
    && !!r1.review.reasons.assemble && !!r1.review.reasons.apply && p1.j.stopped_log === null, { rc: p1.rc, reason: p1.j.reason, review: r1.review });
  const recCalls = calls.filter((c) => c.name === 'record_check' || c.name === 'record');
  ok('子の代わり: record_check と record の両方に、learn-*.txt から組み立てた --applied・--skipped を渡す',
    recCalls.length === 2 && recCalls.every((c) => c.args[c.args.indexOf('--applied') + 1] === 'S-O-10' && c.args[c.args.indexOf('--skipped') + 1] === 'L-O-01:合わない'), recCalls);
  for (const f of ['assemble.json', 'apply-1.json', 'apply-1.xl-check.json', 'apply-2.json']) fs.copyFileSync(path.join(rvd, f), path.join(work3, f));
  touch(path.join(work3, 'apply-3.json'), '{ 壊れた');
  const p2 = await inProc(base3);
  const r2 = parseJson(readIf(runsOf(x3, D3)) || '') || {};
  const r2a = (r2.review && r2.review.apply) || [];
  ok('子の代わり: ある回は review に assemble と apply ごとの数を入れ、壊れた1本があっても rc 0',
    p2.rc === 0 && r2.review && r2.review.assemble && r2.review.assemble.xl_rc === 1 && r2a.map((a) => a.file).join(',') === 'apply-1.json,apply-2.json,apply-3.json'
    && r2a[0].applied === 2 && r2a[2].applied === null && !!r2a[2].reason, { rc: p2.rc, reason: p2.j.reason, review: r2.review });
  touch(path.join(work3, 'assemble.json'), '{ 壊れた');
  const p3 = await inProc(base3);
  const r3 = parseJson(readIf(runsOf(x3, D3)) || '') || {};
  ok('子の代わり: assemble.json が読めなくても rc 0 で、review.assemble を null にして理由を書く',
    p3.rc === 0 && r3.review && r3.review.assemble === null && /読めない/.test(r3.review.reasons.assemble || '') && (r3.review.apply || []).length === 3, { rc: p3.rc, review: r3.review });
  verifyRc = 1;
  const D4 = '2026-12-12';
  const wf4 = path.join(work3, `${P}${D4}_止まる回.md`);
  touch(wf4, '本文\n');
  touch(runsOf(x3, D4, 'stopped.json'), JSON.stringify({ old: true }));
  const p4 = await inProc(['--work-file', wf4, '--x-dir', x3, '--learn-dir', work3, '--run-log', times3]);
  const s4 = parseJson(readIf(runsOf(x3, D4, 'stopped.json')) || '') || {};
  const s4st = (s4.place && s4.place.stages) || [];
  ok('子の代わり: verify で止まった回は rc 1 と戻しを変えず、stopped.json を上書きして止めた段・理由・times.txt・段ごとの ms・戻しを書く',
    p4.rc === 1 && p4.j.stopped_at === 'verify' && p4.j.rollback && p4.j.rollback.action === 'removed' && !isFile(path.join(x3, path.basename(wf4)))
    && s4.old === undefined && s4.schema === STOPPED_SCHEMA && s4.stopped_at === 'verify' && s4.rc === 1 && s4.reason === p4.j.reason && s4.run_log && s4.run_log.text === readIf(times3)
    && s4st.length === p4.j.stages.length && s4st.every((s) => 'ms' in s) && typeof (s4st.find((s) => s.name === 'verify') || {}).ms === 'number'
    && s4.place.rollback && s4.place.rollback.action === 'removed' && !isFile(runsOf(x3, D4)) && p4.j.stopped_log && p4.j.stopped_log.written === true,
    { rc: p4.rc, stopped_at: p4.j.stopped_at, rollback: p4.j.rollback, s4 });
  const D5 = '2026-12-13';
  const wf5 = path.join(work3, `${P}${D5}_試しだけの回.md`);
  touch(wf5, '本文\n');
  const p5 = await inProc(['--work-file', wf5, '--x-dir', x3, '--learn-dir', work3, '--run-log', times3, '--dry-run']);
  const D6 = '2026-12-14';
  const wf6 = path.join(work3, `${P}${D6}_記録なしの回.md`);
  touch(wf6, '本文\n');
  const p6 = await inProc(['--work-file', wf6, '--x-dir', x3, '--learn-dir', work3]);
  ok('子の代わり: --dry-run の回と --run-log の無い回は、止まっても stopped.json を書かない',
    p5.rc === 1 && p5.j.stopped_at === 'verify' && p5.j.stopped_log === null && !isFile(runsOf(x3, D5, 'stopped.json'))
    && p6.rc === 1 && p6.j.stopped_at === 'verify' && p6.j.stopped_log === null && !isFile(runsOf(x3, D6, 'stopped.json')),
    { p5: [p5.rc, p5.j.stopped_at, p5.j.stopped_log], p6: [p6.rc, p6.j.stopped_at, p6.j.stopped_log] });
  const x4 = xlp.outputDir(undefined, { XLP_VAULT_ROOT: path.join(root, 'vault4') });
  touch(path.join(x4, NETA_NAME), '# ネタ\n');
  touch(path.join(x4, '_reach', 'runs'), 'フォルダでなくファイル');
  const D7 = '2026-12-15';
  const wf7 = path.join(work3, `${P}${D7}_書けない回.md`);
  touch(wf7, '本文\n');
  const p7 = await inProc(['--work-file', wf7, '--x-dir', x4, '--learn-dir', work3, '--run-log', times3]);
  ok('子の代わり: stopped.json が書けなくても rc と戻しは変えず、まとめ JSON の stopped_log に書けなかったことを残す',
    p7.rc === 1 && p7.j.rollback && p7.j.rollback.action === 'removed' && !isFile(path.join(x4, path.basename(wf7)))
    && p7.j.stopped_log && p7.j.stopped_log.written === false && /書けなかった/.test(p7.j.stopped_log.reason || ''), { rc: p7.rc, stopped_log: p7.j.stopped_log });

  // 11. 使った記録（log_usage.js）。1行と argv は純関数で確かめる。log_usage.js は回さない（書く先は env で決まり、本物の記録先に書かないため）。
  //     place() の中の流れは、log_usage.js の代わり（spawnLogUsage）を差し込んで確かめる
  const LU = path.join(HERE, 'log_usage.js');
  const luName = `${P}2026-12-20_使った記録の回.md`;
  const noBreak = (v) => !/[\r\n|]/.test(String(v));
  const revNums = { dir: '/w', assemble: { file: 'assemble.json', xl_rc: 1 }, reasons: {},
    apply: [{ file: 'apply-1.json', applied: 2, rejected: 1 }, { file: 'apply-2.json', applied: 1, rejected: 0 }] };
  const sOk = { rc: 0, date: '2026-12-20', name: luName, stopped_at: null, reason: null, review: revNums, runs: '2026-12-20.json' };
  const aOk = logUsageArgv(sOk);
  const nOk = `place date=2026-12-20 rc=0 file=${luName} stopped_at=- xl_rc=1 applied=3 rejected=1 runs=2026-12-20.json`;
  ok('使った記録（純関数・成功の回）: success で --error を付けず、--notes に投稿日・rc・名前・xl_rc・applied と rejected の合計・runs の名前を並べる',
    JSON.stringify(aOk) === JSON.stringify(['node', LU, '--result', 'success', '--phase', LOG_USAGE_PHASE, '--notes', nOk]) && LOG_USAGE_PHASE === 'Step 8 place'
    && logUsageNotes(sOk) === nOk, aOk);
  const sStop = { rc: 1, date: '2026-12-21', name: luName, stopped_at: 'verify', reason: `1行目\r\n2行目 | 縦棒\n${'𠮷'.repeat(200)}`, review: null, runs: '2026-12-21.stopped.json' };
  const aStop = logUsageArgv(sStop);
  const eStop = aStop[aStop.indexOf('--error') + 1];
  ok('使った記録（純関数・止まった回）: failure と --error "<止めた段>: <理由の先頭120字>"（改行は空白・| は / にし、120字は文字の数で数える）',
    aStop.length === 10 && aStop[3] === 'failure' && aStop[8] === '--error' && eStop === `verify: 1行目 2行目 / 縦棒 ${'𠮷'.repeat(107)}`
    && Array.from(eStop).length === 'verify: '.length + LOG_USAGE_ERROR_CHARS && noBreak(eStop)
    && aStop[7] === `place date=2026-12-21 rc=1 file=${luName} stopped_at=verify xl_rc=- applied=- rejected=- runs=2026-12-21.stopped.json`, aStop);
  const aArgs = logUsageArgv({ tool: 'place', rc: 2, stopped_at: 'args', reason: `--work-file が要る\n${USAGE}`, work_file: null });
  const eArgs = aArgs[aArgs.indexOf('--error') + 1] || '';
  ok('使った記録（純関数・引数の誤りの回）: 名前と投稿日も - にし、--error の usage の改行と | を崩さない形にする',
    aArgs[3] === 'failure' && aArgs[7] === 'place date=- rc=2 file=- stopped_at=args xl_rc=- applied=- rejected=- runs=-'
    && eArgs.startsWith('args: --work-file が要る usage: node place.js') && noBreak(eArgs) && Array.from(eArgs).length === 'args: '.length + LOG_USAGE_ERROR_CHARS, aArgs);
  const nOf = (review, extra = {}) => logUsageNotes({ rc: 0, date: '2026-12-22', name: luName, stopped_at: null, review, runs: null, ...extra });
  const tailOf = (n) => n.slice(n.indexOf(' xl_rc='));
  const noRv = {
    null: tailOf(nOf(null)), R1: tailOf(nOf(R1)), R2: tailOf(nOf(R2)),
    part: tailOf(nOf({ assemble: { xl_rc: 0 }, apply: [{ applied: 2, rejected: 0 }, { applied: null, rejected: null, reason: '読めない' }] })),
    zero: tailOf(nOf({ assemble: { xl_rc: null }, apply: [{ applied: 0, rejected: 2 }] }, { runs: '2026-12-22.place.json' })),
    bad: nOf(null, { name: 'a|b\nc' }),
  };
  ok('使った記録（純関数・review が無い回）: review が無い・作れなかった項目は -（apply の1本でも数が null なら合計も -）、0 は 0 のまま',
    noRv.null === ' xl_rc=- applied=- rejected=- runs=-' && noRv.R2 === ' xl_rc=- applied=- rejected=- runs=-' && noRv.R1 === ' xl_rc=1 applied=- rejected=- runs=-'
    && noRv.part === ' xl_rc=0 applied=- rejected=- runs=-' && noRv.zero === ' xl_rc=- applied=0 rejected=2 runs=2026-12-22.place.json'
    && noRv.bad.includes(' file=a/b c ') && noBreak(noRv.bad), noRv);
  const plDry = logUsagePlan(sOk, { logUsage: true, dryRun: true });
  const plOff = logUsagePlan(sOk, { logUsage: false, dryRun: false });
  const plOn = logUsagePlan(sOk, { logUsage: true, dryRun: false });
  ok('使った記録（純関数・--dry-run の回）: 回さず ran: false・rc: null と理由を書き、argv は --log-usage が無い回と同じく組み立てる',
    plDry.run === false && plDry.log_usage.ran === false && plDry.log_usage.rc === null && /--dry-run/.test(plDry.log_usage.reason || '')
    && plOff.run === false && plOff.log_usage.ran === false && /--log-usage なし/.test(plOff.log_usage.reason || '')
    && plOn.run === true && plOn.log_usage.reason === null
    && [plDry, plOff, plOn].every((p) => JSON.stringify(p.log_usage.argv) === JSON.stringify(aOk))
    && logUsageCommand(aOk) === `node ${quote(LU)} --result success --phase "Step 8 place" --notes "${nOk}"`, { plDry, plOff, plOn, cmd: logUsageCommand(aOk) });

  // place() の中の流れ: --log-usage の無い回もまとめに log_usage が入る（ここまでの回はどれも log_usage.js を回していない）
  const luOf = (j) => j.log_usage || {};
  const noteOf = (j) => (luOf(j).argv || [])[7] || '';
  const offAll = [p1, p2, p3, p4, p5, p6, p7].map((p) => luOf(p.j));
  ok('使った記録: --log-usage の無い回もまとめに log_usage を入れ、ran: false・rc: null・理由を書く（argv の先頭は node と log_usage.js）',
    offAll.every((l) => l.ran === false && l.rc === null && /--log-usage なし/.test(l.reason || '') && Array.isArray(l.argv) && l.argv[0] === 'node' && l.argv[1] === LU), offAll);
  ok('使った記録: --notes はまとめから作る（全段が通った回は runs/<投稿日>.json、止まった回は stopped.json の名前、書いていなければ -）',
    noteOf(p1.j) === `place date=${D3} rc=0 file=${path.basename(wf3)} stopped_at=- xl_rc=- applied=- rejected=- runs=${D3}.json`
    && noteOf(p2.j) === `place date=${D3} rc=0 file=${path.basename(wf3)} stopped_at=- xl_rc=1 applied=- rejected=- runs=${D3}.json`
    && noteOf(p4.j) === `place date=${D4} rc=1 file=${path.basename(wf4)} stopped_at=verify xl_rc=- applied=- rejected=- runs=${D4}.stopped.json`
    && luOf(p4.j).argv[9] === `verify: ${Array.from(flatLine(p4.j.reason)).slice(0, LOG_USAGE_ERROR_CHARS).join('')}`
    && / runs=-$/.test(noteOf(p6.j)) && / runs=-$/.test(noteOf(p7.j)) && / runs=-$/.test(noteOf(p5.j)),
    [p1, p2, p4, p5, p6, p7].map((p) => luOf(p.j).argv));
  ok('使った記録: --dry-run の回は commands の最後に log_usage の argv を並べる',
    Array.isArray(p5.j.commands) && p5.j.commands[p5.j.commands.length - 1] === logUsageCommand(luOf(p5.j).argv), p5.j.commands);
  const bOver = badRes['--overwrite-md5 が md5 でない'];
  ok('使った記録: 引数の誤りで止めた回のまとめにも log_usage を入れ、failure と --error "args: <理由>" を組み立てる',
    luOf(bOver).ran === false && JSON.stringify((luOf(bOver).argv || []).slice(2)) === JSON.stringify(['--result', 'failure', '--phase', LOG_USAGE_PHASE, '--notes',
      'place date=- rc=2 file=- stopped_at=args xl_rc=- applied=- rejected=- runs=-', '--error', 'args: --overwrite-md5 は md5（16進32桁）']), luOf(bOver));

  // --log-usage を付けた回（log_usage.js の代わりを差し込む。代わりは呼ばれた時の stopped.json・X/・まとめを見ておく）
  const luCalls = [];
  const fakeLu = (status, extra = {}) => (cmd, args, opts) => {
    const at = parseJson(readIf(sum3) || '') || {};
    luCalls.push({ cmd, args, opts, summary_ran: at.log_usage ? at.log_usage.ran : undefined, files: extra.files ? extra.files() : null });
    if (extra.throws) throw new Error(extra.throws);
    return { status, signal: null, stdout: '', stderr: extra.stderr || '' };
  };
  verifyRc = 0;
  const D8 = '2026-12-16';
  const wf8 = path.join(work3, `${P}${D8}_記録する回.md`);
  touch(wf8, '本文\n');
  luCalls.length = 0;
  const p8 = await inProc(['--work-file', wf8, '--x-dir', x3, '--learn-dir', work3, '--run-log', times3, '--log-usage'], { spawnLogUsage: fakeLu(0) });
  const c8 = luCalls[0] || {};
  ok('使った記録（--log-usage）: まとめを書いた後に1回だけ、node で argv をそのまま回し、ran: true・rc 0 を書き直す',
    p8.rc === 0 && luCalls.length === 1 && c8.cmd === process.execPath && JSON.stringify(c8.args) === JSON.stringify(luOf(p8.j).argv.slice(1))
    && c8.summary_ran === false && luOf(p8.j).ran === true && luOf(p8.j).rc === 0 && luOf(p8.j).reason === null && / runs=2026-12-16\.json$/.test(noteOf(p8.j))
    && luOf(p8.j).argv[3] === 'success', { rc: p8.rc, calls: luCalls, log_usage: luOf(p8.j) });
  verifyRc = 1;
  const D9 = '2026-12-17';
  const wf9 = path.join(work3, `${P}${D9}_記録が失敗する回.md`);
  touch(wf9, '本文\n');
  luCalls.length = 0;
  const p9 = await inProc(['--work-file', wf9, '--x-dir', x3, '--learn-dir', work3, '--run-log', times3, '--log-usage'],
    { spawnLogUsage: fakeLu(3, { stderr: '書けない\n2行目', files: () => ({ stopped: isFile(runsOf(x3, D9, 'stopped.json')), dest: isFile(path.join(x3, path.basename(wf9))) }) }) });
  const c9 = luCalls[0] || {};
  ok('使った記録（--log-usage）: 止まった回も戻しと stopped.json の後に回し、log_usage.js が失敗しても rc 1 と戻しを変えず、rc と理由を残す',
    p9.rc === 1 && p9.j.stopped_at === 'verify' && p9.j.rollback && p9.j.rollback.action === 'removed' && luCalls.length === 1
    && c9.files && c9.files.stopped === true && c9.files.dest === false && luOf(p9.j).ran === true && luOf(p9.j).rc === 3
    && /記録できなかった/.test(luOf(p9.j).reason || '') && /書けない/.test(luOf(p9.j).reason || '') && luOf(p9.j).argv[3] === 'failure'
    && (luOf(p9.j).argv[9] || '').startsWith('verify: ') && / runs=2026-12-17\.stopped\.json$/.test(noteOf(p9.j)), { rc: p9.rc, calls: luCalls, log_usage: luOf(p9.j) });
  verifyRc = 0;
  const D10 = '2026-12-18';
  const wf10 = path.join(work3, `${P}${D10}_記録を起動できない回.md`);
  touch(wf10, '本文\n');
  luCalls.length = 0;
  const p10 = await inProc(['--work-file', wf10, '--x-dir', x3, '--learn-dir', work3, '--log-usage'], { spawnLogUsage: fakeLu(0, { throws: '起動できない' }) });
  ok('使った記録（--log-usage）: log_usage.js を起動できなくても rc 0 のままで、ran: false と理由を残す',
    p10.rc === 0 && luCalls.length === 1 && luOf(p10.j).ran === false && luOf(p10.j).rc === null && /回せなかった.*起動できない/.test(luOf(p10.j).reason || ''),
    { rc: p10.rc, log_usage: luOf(p10.j) });
  const D11 = '2026-12-19';
  const wf11 = path.join(work3, `${P}${D11}_記録を試すだけの回.md`);
  touch(wf11, '本文\n');
  luCalls.length = 0;
  const p11 = await inProc(['--work-file', wf11, '--x-dir', x3, '--learn-dir', work3, '--run-log', times3, '--dry-run', '--log-usage'], { spawnLogUsage: fakeLu(0) });
  ok('使った記録（--log-usage）: --dry-run の回は回さず ran: false と理由を書き、commands の最後に argv を並べる',
    p11.rc === 0 && luCalls.length === 0 && luOf(p11.j).ran === false && /--dry-run/.test(luOf(p11.j).reason || '')
    && p11.j.commands[p11.j.commands.length - 1] === logUsageCommand(luOf(p11.j).argv), { rc: p11.rc, log_usage: luOf(p11.j), commands: p11.j.commands });
  luCalls.length = 0;
  const p12 = await inProc(['--x-dir', x3, '--log-usage'], { spawnLogUsage: fakeLu(0) });
  ok('使った記録（--log-usage）: 引数の誤りで止めた回も1回回し、failure と --error "args: …" を渡す（rc 2 は変えない）',
    p12.rc === 2 && p12.j.stopped_at === 'args' && luCalls.length === 1 && luOf(p12.j).ran === true && luOf(p12.j).rc === 0
    && (luCalls[0].args || [])[2] === 'failure' && ((luCalls[0].args || [])[8] || '').startsWith('args: --work-file が要る') && noBreak((luCalls[0].args || [])[8]),
    { rc: p12.rc, calls: luCalls, log_usage: luOf(p12.j) });

  const failed = results.filter((r) => !r.pass);
  process.stdout.write(`place selftest: ${results.length - failed.length}/${results.length} 通過${failed.length ? '' : `（作業フォルダは消した: ${root}）`}\n`);
  for (const f of failed) process.stdout.write(`NG ${f.label}: ${JSON.stringify(f.detail)}\n`);
  if (!failed.length) {
    fs.rmSync(root, { recursive: true, force: true });
    for (const d of placeTmps) fs.rmSync(d, { recursive: true, force: true });
  } else process.stdout.write(`作業フォルダ（残した）: ${root}${placeTmps.length ? ` / place の一時フォルダ: ${placeTmps.join(' ')}` : ''}\n`);
  return failed.length ? 1 : 0;
}

async function main(argv) {
  if (argv[0] === 'selftest') return selftest();
  const o = parseArgs(argv);
  if (o.help) { process.stdout.write(USAGE + '\n'); return 0; }
  return place(o);
}

module.exports = {
  parseArgs, addDays, sameDateHits, decideSameDate, selectArchive, doArchive, scanPathLinks, linkTargets, parseRunLog, runLogTarget, RUN_SCHEMA,
  readLearnDir, buildReview, originRoles, STOPPED_SCHEMA,
  logUsageNotes, logUsageArgv, logUsagePlan, logUsageCommand, runLogUsage, LOG_USAGE_PHASE,
};

if (require.main === module) {
  main(process.argv.slice(2)).then((rc) => { process.exitCode = rc; }, (e) => {
    process.stdout.write(`place rc=2 回せなかった: ${e && e.stack || e}\n`);
    process.exitCode = 2;
  });
}
