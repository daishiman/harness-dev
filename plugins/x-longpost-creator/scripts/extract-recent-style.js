#!/usr/bin/env node
/**
 * extract-recent-style.js — 本人の指示・本人の手直し・本人の声から、書き手へ渡す材料（文体プロファイル）を作る
 *
 * 毎回の作成前（skills/run-x-longpost-create/SKILL.md の Step 1.5）に実行する。生成役は --report の【書き手へ渡す材料】を読んで書き、
 * check-recent-style.js が下書きと照らす（check は --profile が無ければその場で同じ計算をする）。
 * 計算は style-profile-lib.js の buildProfile にある。このファイルは台帳を集め、引数を読んで書き出すだけ。
 * 根拠の強い順は次のとおり。
 *   1. 本人の指示     <出力先>/_style/style-rules-confirmed.json（無ければ同梱の assets/style-rules-confirmed.json。本人がはっきり言った決まり。常に優先）
 *   2. 本人の手直し   台帳（style-ledger.js が <出力先>/_style/ledger.json に貯める。AI の文 → 本人の文の対）
 *   3. 本人の声       各投稿ファイルの「## 文字起こし」の """ の内側。直近3日分、例が足りなければ直近30日分
 *   4. 直近の投稿本文 長文A・短文の直近3日分。下書きが AI 側へ寄ったかを比べるためだけに使い、
 *                     語尾の割合・文頭語・平均字数は stats にだけ置く（書き手には渡さない）
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js --exclude-date 2026-10-25 --report <txt>
 *     → 台帳を集めてから、os.tmpdir()/xlp-style/profile-2026-10-25.json に書く
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js --from 2026-09-18 --until 2026-10-18 --out <json> --report <txt> --no-collect
 *   オプション: --days 3 / --voice-days 30 / --dir <出力先> / --until <YYYY-MM-DD 既定は今日(JST)>
 *               --rules <style-rules-confirmed.json> / --ledger <ledger.json 既定は <dir>/_style/ledger.json>
 *               --drafts <下書きの写しの置き場 既定は <dir>/_style/drafts> / --no-collect（台帳を集めない）
 *   試すときは --out・--ledger・--drafts を作業用の場所にする（本物の台帳と assets に書かない）
 *   --dir の既定は lib/xlp-paths.js の outputDir（XLP_OUTPUT_DIR → ${XLP_VAULT_ROOT}/05_Project/X）。決まらなければ 2
 *
 * 終了コード: 0=作成できた / 1=対象ファイルが見つからない・想定外のエラー / 2=引数の誤り・出力先が決まらない
 * 台帳のモジュールが無い・集めるのに失敗したときは、レポートに書いて先へ進む（rc は 0 のまま）。
 * 注意: Bash の stdout はフックで改変されることがある。結果は --out / --report のファイルで見る。
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const L = require('./style-profile-lib');
const xlp = require('./lib/xlp-paths');

const args = process.argv.slice(2);
const opt = (name, def) => L.opt(args, name, def);
const usage = 'usage: extract-recent-style.js [--exclude-date <YYYY-MM-DD[,...]>] [--report <txt>] [--out <json>] [--days N] [--voice-days N] [--from/--until <YYYY-MM-DD>] [--dir <dir>] [--rules <json>] [--ledger <json>] [--drafts <dir>] [--no-collect]';
const VALUED = ['out', 'report', 'dir', 'until', 'from', 'days', 'voice-days', 'exclude-date', 'rules', 'ledger', 'drafts'];

const errs = L.argErrors(args, VALUED, ['no-collect']);
const DATE = /^\d{4}-\d{2}-\d{2}$/;
for (const k of ['until', 'from']) if (opt(k) && !DATE.test(opt(k))) errs.push(`--${k} は YYYY-MM-DD: ${opt(k)}`);
const EXCLUDE = (opt('exclude-date', '') || '').split(',').filter(Boolean);
for (const d of EXCLUDE) if (!DATE.test(d)) errs.push(`--exclude-date は YYYY-MM-DD（カンマ区切り）: ${d}`);
for (const k of ['days', 'voice-days']) if (opt(k) !== undefined && !/^[1-9]\d*$/.test(opt(k))) errs.push(`--${k} は1以上の整数: ${opt(k)}`);
if (errs.length) {
  console.error(errs.join('\n') + '\n' + usage);
  process.exit(2);
}

// 出力先は lib/xlp-paths.js で解く（--dir → XLP_OUTPUT_DIR → ${XLP_VAULT_ROOT}/05_Project/X）。決まらなければ推測せず 2 で止める
let DIR;
try {
  DIR = xlp.outputDir(opt('dir'));
} catch (e) {
  if (!(e instanceof xlp.XlpPathError)) throw e;
  console.error(`${e.message}\n（このスクリプトでは --dir <出力先> で直接指定できる）\n${usage}`);
  process.exit(2);
}
const UNTIL = opt('until', L.todayJst());
const OUT = opt('out', path.join(os.tmpdir(), 'xlp-style', `profile-${EXCLUDE.length ? EXCLUDE.join('_') : UNTIL}.json`));
const REPORT = opt('report');
const LEDGER = opt('ledger', path.join(xlp.styleDir(DIR), 'ledger.json'));
const DRAFTS = opt('drafts', path.join(xlp.styleDir(DIR), 'drafts'));

// 本人の手直しを台帳へ集めてから読む（--no-collect なら集めない）
const notes = [];
if (args.includes('--no-collect')) notes.push('台帳: 集めていない（--no-collect）');
else {
  const lm = L.loadLedgerModule();
  if (!lm.mod) notes.push(`台帳: 集めていない（style-ledger.js が${lm.status === 'no_module' ? 'まだ無い' : '読めない: ' + lm.error}）`);
  else {
    try {
      const today = L.todayJst();
      // 初校の数も添え、「初校が1件も無い」と「初校はあるが投稿日がまだ先」を見分ける（collect が見るのは投稿日が今日より前の初校だけ。名前の形も collect と同じ）
      const drafts = (fs.existsSync(DRAFTS) ? fs.readdirSync(DRAFTS) : []).filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f));
      const draftCount = `初校 ${drafts.length}件（うち投稿日が今日より前 ${drafts.filter((f) => f.slice(0, 10) < today).length}件）`;
      const r = lm.mod.collect({ dir: DIR, draftsDir: DRAFTS, ledgerPath: LEDGER, today }) || {};
      const skipped = (r.skipped || []).length;
      // 初校と投稿がそろった回が無いのは失敗ではない（初校を残し始めた最初の回は必ずこうなる。CLI では rc=1）
      if (!r.targets) notes.push(`台帳: 集める回が無かった（${draftCount}・初校と投稿がそろった回 0件・飛ばした回 ${skipped}件・合計 ${r.total ?? '?'}件）。前回までの台帳で続ける`);
      else notes.push(`台帳: 集めた（${draftCount}・${r.targets}回から 追加 ${r.added ?? '?'}件・直し直しで外した ${r.removed ?? 0}件・飛ばした回 ${skipped}件・合計 ${r.total ?? '?'}件）`);
    } catch (e) {
      // BAD_ARG は台帳か初校の形の誤り（CLI の rc=2）、それ以外は想定外（CLI の rc=3）。どちらも前回までの台帳で続ける
      const kind = e.code === 'BAD_ARG' ? '台帳か初校の形が違う' : '想定外のエラー';
      notes.push(`台帳: 集めるのに失敗した（${kind}: ${e.message}）。前回までの台帳で続ける`);
    }
  }
}

let profile;
try {
  profile = L.buildProfile({
    dir: DIR,
    until: UNTIL,
    from: opt('from'),
    days: opt('days'),
    voiceDays: opt('voice-days'),
    excludeDates: EXCLUDE,
    rulesPath: opt('rules'),
    ledgerPath: LEDGER,
  });
} catch (e) {
  console.error(e.message);
  process.exit(e.code === 'BAD_ARG' ? 2 : 1);
}
profile.collect_notes = notes;

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(profile, null, 2) + '\n');
if (REPORT) {
  const lg = profile.ledger;
  const tail = [
    '',
    '---- ここから下は書き手に渡さない（確かめ用） ----',
    ...notes,
    // 予約分（ファイル名の日付が暦に無い回。例 2026-99-99）は buildProfile が外す。外したときだけ1行ずつ書く
    ...(profile.reserved_excluded || []).map((x) => `予約分を外した: ${x.file}`),
    `台帳の状態: ${lg.status}・対 ${lg.total}件・推定した向き ${lg.inferred.length}件（${lg.path}）`,
    (() => {
      const u = lg.brief_used || {};
      const keep = u.keep ? `直した所の前後およそ${u.keep}字を残して縮めた（頭と尻を別々に決め、切れ目が見つからない側は縮めていない）` : '縮めていない';
      const diff = u.diff_dropped ? `・差の項目 ${u.diff}件（${u.diff_dropped}件を省いた）` : `・差の項目 ${u.diff}件`;
      const over = u.over ? `（上限超え ${u.over.chars}字・${u.over.lines}行）` : '';
      const voice = `声の見本 ${u.voice}文（直近の声から ${u.voice_recent ?? '?'}文）`;
      const type1 = u.type1 ? '型1 あり' : '型1 なし（字数の上限で外した）';
      return `書き手への材料: 直し方 ${u.pairs}組（候補 ${u.candidates}組）・${voice}・${keep}${diff}・${type1}・${u.lines}行 ${u.chars}字${over}`;
    })(),
    // 書き方が変わっていない対は書き手に渡さない（台帳からは消さない）
    ...(lg.withheld ? [`渡さなかった組 ${lg.withheld.content + lg.withheld.tense + lg.withheld.deleted}（中身だけの足し引き ${lg.withheld.content}・時制だけ ${lg.withheld.tense}・文ごと消した ${lg.withheld.deleted}）`] : []),
    `本人の指示: ${profile.sources.rules.count}件（${profile.sources.rules.path}${profile.sources.rules.exists ? '' : ' が無い'}）`,
    `出力: ${OUT}`,
  ];
  fs.mkdirSync(path.dirname(REPORT), { recursive: true });
  fs.writeFileSync(REPORT, profile.writer_brief.join('\n') + '\n' + tail.join('\n') + '\n');
}
process.exit(0);
