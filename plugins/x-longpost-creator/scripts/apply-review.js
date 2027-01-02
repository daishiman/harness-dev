#!/usr/bin/env node
'use strict';
/**
 * apply-review.js — 見直しの指摘（1件1行）を作業ファイルへ当て、長文Bの作り直しと xl-check までを回す
 *
 * どの指摘を採るかは決めない（--take で主が選ぶ）。字数・語尾などの判定も持たない（format-blocks.js と xl-check.js を呼ぶだけ）。
 * 呼ぶスクリプトには手を入れない。
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js list  --fixes <rv1-a.txt>[,<rv1-b.txt>…] [--file <作業ファイル>] [--transcript <transcript.txt>] [--out <list.json>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js merge --fixes <a.txt>,<b.txt>[,…] --out <merged.txt>
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js apply --file <作業ファイル> --fixes <rv*.txt>[,…] --take <番号,…>
 *        [--transcript <transcript.txt>] [--out <結果.json>] [--outdir <dir>] [--long-only] [--dry-run]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js target --file <作業ファイル> --out <作業フォルダ>/rv-target.txt [--long-only]      （1回目）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js target --file <作業ファイル> --out <作業フォルダ>/rv3-target.txt [--long-only]     （新しい目）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js target --file <作業ファイル> --out <作業フォルダ>/rv2-target.txt --zero-round
 *        --transcript <作業フォルダ>/transcript.txt --transcript-out <作業フォルダ>/rv2-transcript.txt [--long-only]
 *                                                       （1回目が0件で直した節が無い回の2回目だけ）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js quotes --work <作業フォルダ> --out <作業フォルダ>/quotes.json [--drop]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js selftest [--out <selftest.json>]
 *
 * 指摘ファイルの読み方（fast-path-roles.md §2「指摘の書き方」の1行）:
 *   `節 | 直す前（そのまま抜く） | 直した後 | 観点の記号 | 根拠`
 *   - 半角 | で区切って5列以上ある行だけを指摘として読む。6列目以降は | ごと根拠に足す。4列で1列目の節が読める行は、
 *     根拠の列を書き忘れた指摘として読む（根拠が空なので当てずに no_basis で返る）。
 *     空行・# で始まる行・見出しの行（1列目が「節」）・表の区切り行（|---|）・列が足りない前書きやメモは数えない。
 *     先頭と末尾が | の表の行（| a | b | … |）も読む
 *   - 番号: --fixes に並べた順にファイルを読み、指摘として読めた行へ 1 から通しで振る。list と apply には同じ --fixes を同じ順で渡す
 *   - 改行: 直す前・直した後の「／」と「⏎」を改行として読む（「／／」は空行1つ）
 *   - 節: 先頭の語で決める（NFKC で全角英数をそろえてから）。後ろの行番号・段の書き添えは見ない
 *       長文A / Aパターン                          → 長文Aのフェンスの中
 *       投稿N（「投稿3｜対比構造型 4段目」も可）    → # 投稿文（短文）の ## 投稿N の最初のフェンスの中
 *       問いN（「問い2｜二択型 2行目」も可）        → # 投稿文（賛否・問いかけ）の ## 問いN の最初のフェンスの中
 *       キャッチコピー（先頭の「見出し」は外す）    → # キャッチコピー の節
 *       長文B / Bパターン                          → 当てない（format-blocks が長文Aから作る）
 *       タイトル                                   → 当てない（ファイル名・# タイトル・長文Aの1行目に出るので主が直す）
 *       1行に節が2つ（「長文A・投稿9」「投稿1〜8」「問い1〜5」）・読めない節 → 当てない
 *   - 直した後が「（削除）」なら直す前を消す（行ごと消すときは改行も消す）。ほかの括弧書きだけの直した後
 *     （「（この3行を削る）」など）は指示文として当てない
 *   - 根拠の末尾の「 [出どころ: …]」は merge が付けたもので、根拠には数えない
 *
 * 当て方（apply）:
 *   - 直す前が、その節の中にちょうど1回あるときだけ置き換える。0回・2回以上・根拠が空・直す前が空・直した後が空・
 *     直した後が直す前と同じ・採った別の指摘と同じ所に当たる、は当てずに理由を付けて返す。近い所を探して当てることはしない
 *     （0回のとき、空白と改行を除けば一致する・外側の「」を外せば一致する、は hint に書くだけで当てない）
 *   - 位置は全部、当てる前の本文で決める。同じ節の中は前から組み立て直す
 *   - 長文Aを1件でも直したら format-blocks.js --file で長文Bを作り直し、post9_recheck_b: true を付ける（投稿9を (b) で照らし直す印）。
 *     format-blocks が変えた節（長文Bのほか、1行に句点が2つある短文の分割など）は format_blocks.changed_sections に返す
 *   - 1件でも当てたら、最後に xl-check.js --file --out を回す（結果を書くフォルダに crosslinks.json がある回だけ --crosslinks を付ける）
 *   - --transcript があれば、採った指摘の根拠の「」『』の中が文字起こしに一字一句あるかを確かめ、無いものを unverified_quotes に返す。
 *     当てる・当てないは変えない。空白・改行・行頭の時刻（0:033 秒 など）・[鼻息] などの注記は除いて比べる。「…」で切れた引用は
 *     切れ目ごとに探す。観点が (a)(f)(h) の指摘は文字起こしだけで探す。ほかの観点は文字起こしか投稿の本文（長文A・投稿・キャッチコピー）に
 *     あればよい（投稿の本文には問い1〜5 も入る）。「長文A「…」」「投稿3「…」」「問い2「…」」のように節名の後の引用は投稿の本文で探す。「….md「…」」「§6「…」」の引用は正本の節名
 *     として確かめない。句読点と括弧を除けば一致するものは loose_match: true を添える
 *   - 書くもの（--outdir。既定は作業ファイルと同じフォルダ）:
 *       adopted.txt          採った指摘の節と直した後だけ（新しい目に「一覧に挙がった所は重ねて書かない」と渡す）。前の回の分は残して足す
 *       rv2-target.txt       直した節と前後3行（作業ファイルの行番号を見出しに書く）。長文Aを直した回は投稿9の全文も足す
 *       rv2-transcript.txt   --transcript があるとき、当てた指摘の根拠が当たった文字起こしの行と前後1行（時刻付きのまま）。
 *                            当たる行が1本も無い回（引用の無い指摘・正本の節名だけ・投稿の本文だけに当たる引用・文字起こしが空など）も
 *                            書き、見出し1行の後に文字起こしの全文を1字も変えずに置く（結果 JSON の outputs.rv2_transcript_whole: true）。
 *                            どちらの回も前の回の写しは残さない（2回目の見直し役が照らす文字起こしを失わないため）
 *       写しを書かない回は、前の回の写しを消す（残ると role-pack.js brief --role rv2 が古い写しを2回目の見直し役へ渡す）。
 *         当てた指摘が0件の回（--dry-run でない）は rv2-target.txt と rv2-transcript.txt を、--transcript が無い回は
 *         rv2-transcript.txt を消す。消すのはこの2つだけ（adopted.txt などには触れない）。消したパスは結果 JSON の
 *         outputs.rv2_removed に並べる（消したものが無ければキーを付けない）。ENOENT 以外で消せなければ rc 2
 *         （rc_reasons に rv2_remove_failed:<名前>:<code>。--transcript が無い回は xl-check まで回してから 2）
 *       apply-review.xl-check.json  xl-check のまとめ（--out があれば <--out から .json を除いた名前>.xl-check.json）
 *       brief-vars-rv.json   このフォルダに前からあり、xl-check の rc が 0 か 1 で、xl-check のまとめに values_line（改行の無い
 *                            1行の文字列。書式は xl-check.js の冒頭）があるときだけ、xl_values をその値にする（ほかのキーは変えない）。
 *                            結果 JSON の vars_updated に { path, value } を書く。しなかったときは vars_updated: null と
 *                            vars_updated_reason（xl_check_not_run・xl_check_rc_<rc>・no_xl_check_json・no_values_line・
 *                            values_line_not_one_line・no_brief_vars_rv・brief_vars_rv_unreadable・brief_vars_rv_not_json・
 *                            brief_vars_rv_not_object・write_failed:<code>）。終了コードには効かない
 *   - 書き込みは同じフォルダの一時ファイルに書いてから rename する。format-blocks が回せなかったときは当てる前の本文へ戻す
 *   - --dry-run: 作業ファイル・adopted.txt・rv2-target.txt を書かず、format-blocks と xl-check も回さない。--out の結果 JSON だけ書く
 *     （前の回の rv2 の写しも消さない）
 *
 * merge: 同じ節（上の読み方で決めた節）で直す前が同じ行を1つにまとめ、根拠の末尾に [出どころ: rv1-a, rv1-b] と書く
 *   （出どころはファイル名から .txt を除いたもの）。記号は合わせて並べ、根拠が2つ以上あれば [rv1-a] 根拠 のように役を付けて並べる。
 *   直した後が違うときは先のものを残し、ほかは出どころの中に（rv1-b の直した後: …）と書く。ほかの行は最初に出た順のまま写す。
 *   直す前の改行は「／」で書く
 *
 * list --transcript（--file と一緒に渡す。引用を投稿の本文でも探すため）:
 *   - list.json の各番号に unverified_quotes（apply の unverified_quotes と同じ判定・同じ形のうち、その番号の分。無ければ []）を付け、
 *     上の階層に unverified_count（unverified_quotes の件数の合計）を足す。--transcript が無いときの list.json は前と同じ
 *   - expect と終了コードは変えない。unverified_quotes が付いた番号を採るかどうかは主が決める
 *
 * target（見直し役に渡す本文を作業ファイルから切り出す）:
 *   - 長文A・投稿1〜9（--long-only は長文Aだけ）のフェンスの中を、作業ファイルから1字も変えずにこの順で書く。
 *     ファイルに「# 投稿文（賛否・問いかけ）」の節があれば、その後に問い1〜5 を続ける（--long-only の回も。節の形は
 *     references/debate-post-formats.md §5）。節が無いファイル（1.10.0 より前）は問いを書かず、前と同じものを書く
 *     節の見出しは `== 名前 N〜M行 ==`（名前は「長文A」か ## 投稿N・## 問いN の見出しの文字。N〜M は作業ファイルの行番号）
 *   - 1行目は「見直す本文: 長文A・投稿1〜9。…」（問いがある回は「長文A・投稿1〜9・問い1〜5」、--long-only は「長文A・問い1〜5」）。--zero-round は「1回目の指摘は0件で、直した節は無い。下の全文を8つの観点で
 *     見る（…）。…」にして、--transcript を --transcript-out へ1字も変えずに写す
 *   - --transcript と --transcript-out は2つそろえて渡す。--zero-round はこの2つを要る（2回目の見直し役が読む写しを書くため）
 *   - 見出しかフェンスが無い節・フェンスの中が空の節が1つでもあれば、何も書かずに 2（前のファイルはそのまま）。
 *     「# 投稿文（賛否・問いかけ）」の節があって ## 問い1〜5 のどれかが欠けている・空のときも 2
 *   - 本体（--out と --transcript-out）を書いた後に、それぞれの名前に .src.json を足した控えを書く（例 rv-target.txt.src.json。
 *     中身は { tool, file, file_sha256, transcript, transcript_sha256, written_at }。file と transcript は読んだファイルの絶対パス）。
 *     role-pack.js brief の fresh_check が、作業ファイルが切り出した後に変わっていないかをこれで見る。
 *     控えを書けなかったら、本体と控えを書く前へ戻して 2。apply が書く rv2-target.txt には控えを書かない
 *
 * quotes（構造化メモの控えが文字起こしの原文どおりかを照らす）:
 *   - <作業フォルダ>/transcript.txt に、phrases.txt の1列目・scenes.txt の2列目・steps.txt の2列目を照らす（列は | で区切る。
 *     空行と # で始まる行は飛ばす）。notspoken.txt は照らさない（話していないことの控えなので）
 *   - 照らし方は apply の --transcript と同じ（normalizeWithMap。空白・改行・行頭の時刻・[鼻息] などの注記を除いて一字一句。
 *     「…」で切れた引用は切れ目ごとに探す）。列の中の「」の外にある「／」で分けた1つずつを照らし、全体を「」『』で包んだものは
 *     中身を照らす。1つでも無ければその行は当たらない。句読点と括弧を除けば一致するものは loose_match: true を添える（当たらないまま）
 *   - 照らす列が無い行も当たらない行に数える（reason: no_column）
 *   - --drop: 当たらない行を外した写しで控えを置き換える。元の行は先に quotes.json の unmatched[].text へ書いてから置き換える
 *   - transcript.txt が空の回は照らさず 0（quotes.json の skipped に transcript_empty）
 *
 * 終了コード:
 *   apply: 0=採った指摘を全部当て、xl-check も rc=0 / 1=当てられなかった指摘がある、または xl-check が rc=1
 *          / 2=引数の誤り・ファイルが読めない・format-blocks か xl-check が回せなかった（xl-check の rc=2 を含む。1 より優先）
 *            ・前の回の rv2 の写しを消せなかった
 *          区別は結果 JSON の rc_reasons に書く（rejected:N / xl_check:1 / xl_check:2 / format_blocks:1 / rv2_remove_failed:<名前>:<code>
 *          / bad_args など）
 *   list・merge: 0=できた / 2=引数の誤り・ファイルが読めない
 *   target: 0=書いた / 2=引数の誤り・読めない・切り出せない節がある・本体か控えを書けない（このときは何も書かない・書く前へ戻す）
 *   quotes: 0=全部当たった・--drop で外し終えた・文字起こしが空で照らさなかった / 1=当たらない行がある（--drop なし）
 *           / 2=引数の誤り・ファイルが読めない・書けない
 *   selftest: 0=全部通った / 1=落ちたものがある
 * 標準出力: apply・list は短い JSON か一覧、merge・target・quotes・selftest は1行の要約。この環境では標準出力が書き換わることがあるので、
 *   値は --out のファイルで読む
 * 書くファイルに .md は使わない（--out は .md を拒む。Obsidian の同期が消す）。作業ファイル自体は投稿ファイルの写しなので .md の名前の
 *   ままでよい（validate-headings・check-recent-style などがファイル名の日付を読むため）
 * selftest は os.tmpdir() の下の一時フォルダだけで回る（format-blocks は本物を呼ぶ。xl-check は呼ばず、返った値の扱いだけを確かめる）
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawnSync } = require('child_process');
const { fenceBlocks } = require('./style-profile-lib');
const { DEBATE_NAME } = require('./lib/debate-rules');
const { crosslinksArgs } = require('./check-crosslinks.js');

const HERE = __dirname;
const FORMAT_BLOCKS = path.join(HERE, 'format-blocks.js');
const XL_CHECK = path.join(HERE, 'xl-check.js');
const CONTEXT_LINES = 3;
const TRANSCRIPT_CONTEXT = 1;
const FB_TIMEOUT_MS = 60000;
const XL_TIMEOUT_MS = 300000;
const HEADER_ROW = '節 | 直す前（そのまま抜く） | 直した後 | 観点の記号 | 根拠';
const ORIGIN_MARK = ' [出どころ: ';

const USAGE = [
  'usage:',
  '  node apply-review.js list  --fixes <a.txt>[,<b.txt>…] [--file <作業ファイル>] [--transcript <transcript.txt>] [--out <list.json>]',
  '                             （--transcript は --file と一緒に渡す）',
  '  node apply-review.js merge --fixes <a.txt>,<b.txt>[,…] --out <merged.txt>',
  '  node apply-review.js apply --file <作業ファイル> --fixes <a.txt>[,…] --take <番号,…> [--transcript <transcript.txt>]',
  '                             [--out <結果.json>] [--outdir <dir>] [--long-only] [--dry-run]',
  '  node apply-review.js target --file <作業ファイル> --out <rv-target.txt|rv3-target.txt> [--long-only]',
  '  node apply-review.js target --file <作業ファイル> --out <rv2-target.txt> --zero-round',
  '                             --transcript <transcript.txt> --transcript-out <rv2-transcript.txt> [--long-only]',
  '  node apply-review.js quotes --work <作業フォルダ> --out <quotes.json> [--drop]',
  '  node apply-review.js selftest [--out <selftest.json>]',
].join('\n');

const SPEC = {
  list: { value: ['fixes', 'file', 'transcript', 'out'], bool: [], required: ['fixes'] },
  merge: { value: ['fixes', 'out'], bool: [], required: ['fixes', 'out'] },
  apply: { value: ['file', 'fixes', 'take', 'transcript', 'out', 'outdir'], bool: ['dry-run', 'long-only'], required: ['file', 'fixes', 'take'] },
  target: { value: ['file', 'out', 'transcript', 'transcript-out'], bool: ['long-only', 'zero-round'], required: ['file', 'out'] },
  quotes: { value: ['work', 'out'], bool: ['drop'], required: ['work', 'out'] },
  selftest: { value: ['out'], bool: [], required: [] },
};

// ---------------------------------------------------------------- 小さな道具

const sha256 = (s) => crypto.createHash('sha256').update(s).digest('hex');
const trimCell = (s) => s.replace(/^[\s　]+|[\s　]+$/g, '');
const decodeBreaks = (s) => s.replace(/⏎/g, '\n').replace(/／/g, '\n');
const encodeBreaks = (s) => s.replace(/\n/g, '／');
const countNL = (s) => { let n = 0; for (let i = 0; i < s.length; i++) if (s[i] === '\n') n++; return n; };
const head = (s, n = 24) => { const t = encodeBreaks(s); return t.length > n ? t.slice(0, n) + '…' : t; };
const nowJst = () => new Date(Date.now() + 9 * 3600e3).toISOString().replace('Z', '+09:00');

function countAll(hay, needle) {
  const pos = [];
  if (!needle) return pos;
  let p = hay.indexOf(needle);
  while (p >= 0) { pos.push(p); p = hay.indexOf(needle, p + 1); }
  return pos;
}

/** 同じフォルダの一時ファイルに書いてから rename する（途中で止まっても半端なファイルを残さない） */
function writeAtomic(p, content) {
  const tmp = path.join(path.dirname(p), '.' + path.basename(p) + '.' + process.pid + '.' + Date.now() + '.tmp');
  fs.writeFileSync(tmp, content);
  fs.renameSync(tmp, p);
}

function parseArgs(argv) {
  const sub = argv[0];
  const o = { sub, flags: {}, errors: [] };
  const spec = SPEC[sub];
  if (!spec) { o.errors.push(sub ? '知らないサブコマンド: ' + sub : 'サブコマンドが無い'); return o; }
  for (let i = 1; i < argv.length; i++) {
    const a = argv[i];
    const name = a.startsWith('--') ? a.slice(2) : null;
    if (name && spec.bool.includes(name)) o.flags[name] = true;
    else if (name && spec.value.includes(name)) {
      const v = argv[i + 1];
      if (v === undefined || v.startsWith('--')) o.errors.push(a + ' に値が無い');
      else { o.flags[name] = v; i++; }
    } else o.errors.push('知らない引数: ' + a);
  }
  for (const r of spec.required) if (o.flags[r] === undefined) o.errors.push('--' + r + ' が無い');
  if (o.flags.out && /\.md$/i.test(o.flags.out)) o.errors.push('--out に .md は使わない（Obsidian の同期が消す）');
  return o;
}

// ---------------------------------------------------------------- 指摘ファイルを読む

const SEP_CELL = /^:?-{2,}:?$/;
const DELETE_RE = /^[（(]\s*削除\s*[）)]$/;
const NOTE_RE = /^[（(][\s\S]*[）)]$/;

/** 1本の指摘ファイルから、指摘として読める行だけを返す（番号はまだ振らない） */
function parseFixText(text, src) {
  const fixes = [];
  let ignored = 0;
  text.replace(/^﻿/, '').split(/\r?\n/).forEach((raw, i) => {
    let t = trimCell(raw);
    if (!t || t.startsWith('#')) return;
    if (t.length > 1 && t.startsWith('|') && t.endsWith('|')) t = t.slice(1, -1);
    const cells = t.split('|').map(trimCell);
    // 根拠の列ごと書き忘れた4列の行は、節が読めれば根拠が空の指摘として数える（黙って飛ばすと番号がずれ、no_basis でも返らない）
    if (cells.length === 4 && cells[0] !== '節' && resolveSection(cells[0]).key !== 'unknown') cells.push('');
    if (cells.length < 5) { ignored++; return; }
    if (cells.every((c) => c === '' || SEP_CELL.test(c))) return;
    if (cells[0] === '節' || cells[1].startsWith('直す前')) return;
    let basis = cells.slice(4).join('|').trim();
    let origin = null;
    const k = basis.lastIndexOf(ORIGIN_MARK.trim());
    if (k >= 0 && basis.endsWith(']')) { origin = basis.slice(k + ORIGIN_MARK.trim().length, -1).trim(); basis = basis.slice(0, k).trim(); }
    fixes.push({ src, line: i + 1, section_raw: cells[0], before_raw: cells[1], after_raw: cells[2], mark_raw: cells[3], basis, origin });
  });
  return { fixes, ignored };
}

/** 節の書き方から、当てる先を決める（先頭の語だけを見る） */
function resolveSection(label) {
  let s = label.normalize('NFKC').trim();
  s = s.replace(/^見出し\s*(?=(キャッチコピー|タイトル))/, '');
  const rest = (h) => s.slice(h.length).replace(/「[^」]*」/g, '').replace(/[（(][^）)]*[）)]/g, '');
  const SECOND = /(長文\s*[AB]|[AB]パターン|投稿\s*\d|問い\s*\d|キャッチコピー|タイトル)/;
  let m;
  if (/^(長文\s*B|Bパターン)/.test(s)) return { key: 'longB', name: '長文B' };
  if ((m = s.match(/^(長文\s*A|Aパターン)/))) return SECOND.test(rest(m[0])) ? { key: 'multi', name: label } : { key: 'longA', name: '長文A' };
  if ((m = s.match(/^投稿\s*(\d+)/))) {
    const tail = rest(m[0]);
    if (/^\s*[〜~\-－ー–]\s*\d/.test(tail) || SECOND.test(tail)) return { key: 'multi', name: label };
    return { key: 'post' + Number(m[1]), name: '投稿' + Number(m[1]) };
  }
  if ((m = s.match(/^問い\s*(\d+)/))) {
    const tail = rest(m[0]);
    if (/^\s*[〜~\-－ー–]\s*\d/.test(tail) || SECOND.test(tail)) return { key: 'multi', name: label };
    return { key: 'debate' + Number(m[1]), name: '問い' + Number(m[1]) };
  }
  if ((m = s.match(/^キャッチコピー/))) return SECOND.test(rest(m[0])) ? { key: 'multi', name: label } : { key: 'catchcopy', name: 'キャッチコピー' };
  if (/^タイトル/.test(s)) return { key: 'title', name: 'タイトル' };
  return { key: 'unknown', name: label };
}

/** 観点の記号を a〜h の並びにする（「(e)」「g・漏れ」「a・f」など） */
function marksOf(raw) {
  const s = raw.normalize('NFKC').toLowerCase();
  const out = [];
  const re = /(^|[^a-z])([a-h])(?=$|[^a-z])/g;
  let m;
  while ((m = re.exec(s))) if (!out.includes(m[2])) out.push(m[2]);
  return out;
}

function normalizeFix(fx) {
  const before = decodeBreaks(fx.before_raw.normalize('NFC'));
  const afterRaw = fx.after_raw.normalize('NFC');
  let after = null;
  let afterKind = 'text';
  if (afterRaw === '') afterKind = 'empty';
  else if (DELETE_RE.test(afterRaw)) { afterKind = 'delete'; after = ''; }
  else if (NOTE_RE.test(afterRaw)) afterKind = 'note';
  else after = decodeBreaks(afterRaw);
  return { sec: resolveSection(fx.section_raw.normalize('NFC')), before, after, after_kind: afterKind, marks: marksOf(fx.mark_raw), basis: fx.basis.normalize('NFC') };
}

/** --fixes の並び順に読み、指摘へ 1 から通し番号を振る */
function loadFixes(list) {
  const files = list.split(',').map((s) => s.trim()).filter(Boolean);
  if (!files.length) return { error: '--fixes が空' };
  const all = [];
  const perFile = [];
  for (const f of files) {
    const p = path.resolve(f);
    let text;
    try { text = fs.readFileSync(p, 'utf8'); } catch (e) { return { error: '指摘ファイルが読めない: ' + p + '（' + (e.code || e.message) + '）' }; }
    const r = parseFixText(text, path.basename(p));
    perFile.push({ file: p, fixes: r.fixes.length, ignored_lines: r.ignored });
    for (const fx of r.fixes) all.push(fx);
  }
  all.forEach((fx, i) => { fx.no = i + 1; Object.assign(fx, normalizeFix(fx)); });
  return { fixes: all, files: perFile };
}

function parseTake(s, max) {
  const out = [];
  for (const part of s.split(',').map((x) => x.trim()).filter(Boolean)) {
    const m = part.match(/^(\d+)(?:-(\d+))?$/);
    if (!m) return { error: '--take の書き方が違う: ' + part + '（例: 1,3,5-7）' };
    const a = Number(m[1]);
    const b = m[2] ? Number(m[2]) : a;
    if (a < 1 || b < a || b > max) return { error: '--take の番号が範囲の外: ' + part + '（指摘は 1〜' + max + '）' };
    for (let n = a; n <= b; n++) if (!out.includes(n)) out.push(n);
  }
  if (!out.length) return { error: '--take が空' };
  return { take: out.sort((x, y) => x - y) };
}

// ---------------------------------------------------------------- 作業ファイルの節

function postNo(name) { const m = name.normalize('NFKC').match(/^投稿\s*(\d+)/); return m ? Number(m[1]) : null; }
function debNo(name) { const m = name.normalize('NFKC').match(/^問い\s*(\d+)/); return m ? Number(m[1]) : null; }
const DEBATE_KEYS = ['debate1', 'debate2', 'debate3', 'debate4', 'debate5'];
const hasDebateSection = (lay) => lay.heads.some((h) => h.level === 1 && h.name === DEBATE_NAME);
/** 節の鍵の表示名（長文A・長文B・キャッチコピー・投稿N・問いN） */
const keyName = (k) => (k === 'longA' ? '長文A' : k === 'longB' ? '長文B' : k === 'catchcopy' ? 'キャッチコピー' : /^debate\d+$/.test(k) ? '問い' + k.slice(6) : '投稿' + k.slice(4));

/** 行・フェンス・見出し（フェンスの外の # 行）を取り出す */
function layout(text) {
  const lines = text.split('\n');
  const fences = fenceBlocks(text);
  const inside = new Uint8Array(lines.length);
  for (const f of fences) for (let k = f.open; k <= f.close; k++) inside[k] = 1;
  const heads = [];
  lines.forEach((l, i) => {
    if (inside[i]) return;
    const m = l.match(/^(#{1,6})\s+(.+?)\s*$/);
    if (m) heads.push({ level: m[1].length, name: m[2], line: i });
  });
  return { lines, fences, heads };
}

/** 節の範囲（行番号は0始まり、end は含まない）。フェンスの節はフェンスの中だけ */
function regionOf(lay, key) {
  const { lines, fences, heads } = lay;
  const endOf = (idx) => { const h = heads[idx]; const nx = heads.slice(idx + 1).find((x) => x.level <= h.level); return nx ? nx.line : lines.length; };
  const fenceAfter = (idx, label) => {
    const from = heads[idx].line;
    const to = endOf(idx);
    const f = fences.find((x) => x.open > from && x.open < to);
    if (!f) return { error: label + ' の下にフェンスが無い' };
    if (f.kind || f.unclosed) return { error: label + ' のフェンスが閉じていないか、言語付き' };
    return { start: f.open + 1, end: f.close };
  };
  if (key === 'longA' || key === 'longB') {
    const want = key === 'longA' ? 'Aパターン' : 'Bパターン';
    const i = heads.findIndex((h) => h.level === 2 && h.name.startsWith(want));
    return i < 0 ? { error: '## ' + want + ' の見出しが無い' } : fenceAfter(i, '## ' + want);
  }
  if (/^post\d+$/.test(key)) {
    const n = Number(key.slice(4));
    const si = heads.findIndex((h) => h.level === 1 && h.name.startsWith('投稿文（短文）'));
    if (si < 0) return { error: '# 投稿文（短文） の見出しが無い' };
    const sEnd = endOf(si);
    const i = heads.findIndex((h) => h.level === 2 && h.line > heads[si].line && h.line < sEnd && postNo(h.name) === n);
    return i < 0 ? { error: '## 投稿' + n + ' の見出しが無い' } : fenceAfter(i, '## 投稿' + n);
  }
  if (/^debate\d+$/.test(key)) {
    const n = Number(key.slice(6));
    const si = heads.findIndex((h) => h.level === 1 && h.name === DEBATE_NAME);
    if (si < 0) return { error: '# ' + DEBATE_NAME + ' の見出しが無い' };
    const sEnd = endOf(si);
    const i = heads.findIndex((h) => h.level === 2 && h.line > heads[si].line && h.line < sEnd && debNo(h.name) === n);
    return i < 0 ? { error: '## 問い' + n + ' の見出しが無い' } : fenceAfter(i, '## 問い' + n);
  }
  if (key === 'catchcopy') {
    const i = heads.findIndex((h) => h.level === 1 && h.name === 'キャッチコピー');
    return i < 0 ? { error: '# キャッチコピー の見出しが無い' } : { start: heads[i].line + 1, end: endOf(i) };
  }
  return { error: '当てる節ではない' };
}

function regionText(lay, r) { return lay.lines.slice(r.start, r.end).join('\n'); }

/** 2つの本文で中身が違う節の名前（format-blocks が長文B以外に何を変えたかを返すため） */
function changedSections(a, b) {
  const la = layout(a);
  const lb = layout(b);
  const keys = ['longA', 'longB'];
  for (const h of la.heads) { const n = h.level === 2 ? postNo(h.name) : null; if (n && !keys.includes('post' + n)) keys.push('post' + n); }
  keys.push('catchcopy');
  if (hasDebateSection(la) || hasDebateSection(lb)) keys.push(...DEBATE_KEYS);
  const name = keyName;
  return keys.filter((k) => {
    const ra = regionOf(la, k);
    const rb = regionOf(lb, k);
    if (ra.error || rb.error) return !!ra.error !== !!rb.error;
    return regionText(la, ra) !== regionText(lb, rb);
  }).map(name);
}

/** 投稿の本文（長文A・投稿1〜N・キャッチコピー・問い1〜5）。引用を投稿の側で探すときに使う */
function postBodies(lay) {
  const keys = ['longA', 'catchcopy'];
  for (const h of lay.heads) { const n = h.level === 2 ? postNo(h.name) : null; if (n) keys.push('post' + n); }
  if (hasDebateSection(lay)) keys.push(...DEBATE_KEYS);
  const out = [];
  for (const k of keys) { const r = regionOf(lay, k); if (!r.error) out.push(regionText(lay, r)); }
  return out.join('\n');
}

// ---------------------------------------------------------------- 当てる（本文だけを扱う。ファイルは触らない）

/** 行ごと消すときは、その行の改行も消す。前後が空行なら空行が2つ続かないよう1つ消す */
function widenDeletion(t, s, e, floor) {
  const lineStart = s === 0 || t[s - 1] === '\n';
  const lineEnd = e === t.length || t[e] === '\n';
  if (!lineStart || !lineEnd) return [s, e];
  if (e < t.length) {
    e++;
    const blankBefore = s === 0 || s === 1 || t[s - 2] === '\n';
    if (blankBefore && t[e] === '\n') e++;
  } else if (s > floor) {
    s--;
    if (s - 1 >= floor && t[s - 1] === '\n') s--;
  }
  return [s, e];
}

function hintFor(text, before) {
  const sq = (s) => s.replace(/[\s　]/g, '');
  const h = [];
  const n1 = countAll(sq(text), sq(before)).length;
  if (n1) h.push('空白と改行を除くと ' + n1 + ' 回一致');
  const m = before.match(/^「([\s\S]+)」$/);
  if (m) { const n2 = countAll(text, m[1]).length; if (n2) h.push('外側の「」を外すと ' + n2 + ' 回一致'); }
  return h.length ? { hint: h.join('・') + '（当てていない）' } : {};
}

/**
 * 採った指摘を本文に当てた結果を返す。位置は全部、当てる前の本文で決める
 * 戻り値: { newText, accepted, rejected, regions, newRegions }
 */
function planFixes(text, taken) {
  const lay = layout(text);
  const regions = {};
  const getRegion = (key) => {
    if (!(key in regions)) { const r = regionOf(lay, key); regions[key] = r.error ? r : { ...r, text: regionText(lay, r) }; }
    return regions[key];
  };
  const accepted = [];
  const rejected = [];
  const rej = (fx, reason, message, extra) => rejected.push({ no: fx.no, src: fx.src + ':' + fx.line, section: fx.section_raw, reason, message, before: encodeBreaks(fx.before), ...(extra || {}) });
  for (const fx of taken) {
    const k = fx.sec.key;
    if (k === 'longB') { rej(fx, 'longB', '長文Bは format-blocks が長文Aから作るので手で直さない。長文Aの同じ所への指摘にして当てる'); continue; }
    if (k === 'title') { rej(fx, 'title', 'タイトルはファイル名・# タイトル・長文Aの1行目に出るので、主が3か所をそろえて直す'); continue; }
    if (k === 'multi') { rej(fx, 'multi_section', '1行に節が2つ以上ある。節ごとに1行にする'); continue; }
    if (k === 'unknown') { rej(fx, 'unknown_section', '節が読めない（長文A・投稿N・問いN・キャッチコピーのどれかで始める）'); continue; }
    if (!fx.basis) { rej(fx, 'no_basis', '根拠が空。根拠を書けない指摘は直さない（fast-path-roles.md §2）'); continue; }
    if (!fx.before) { rej(fx, 'before_empty', '直す前が空'); continue; }
    if (fx.after_kind === 'empty') { rej(fx, 'after_empty', '直した後が空。消すときは「（削除）」と書く'); continue; }
    if (fx.after_kind === 'note') { rej(fx, 'after_is_note', '直した後が括弧書きの指示文。当てる文に書き直す'); continue; }
    if (fx.after === fx.before) { rej(fx, 'same_text', '直す前と直した後が同じ'); continue; }
    if (fx.after.split('\n').some((l) => l.trim().startsWith('```'))) { rej(fx, 'after_breaks_fence', '直した後に ``` の行がある（フェンスが壊れる）'); continue; }
    const r = getRegion(k);
    if (r.error) { rej(fx, 'section_missing', r.error); continue; }
    const where = { region_lines: [r.start + 1, r.end] };
    const pos = countAll(r.text, fx.before);
    if (pos.length === 0) { rej(fx, 'not_found', '直す前が' + fx.sec.name + 'の中に無い（0回）', { ...where, ...hintFor(r.text, fx.before) }); continue; }
    if (pos.length > 1) {
      rej(fx, 'ambiguous', '直す前が' + fx.sec.name + 'の中に' + pos.length + '回ある。1回だけ当たる長さで抜き直す',
        { ...where, count: pos.length, lines: pos.map((p) => r.start + countNL(r.text.slice(0, p)) + 1) });
      continue;
    }
    let s = pos[0];
    let e = s + fx.before.length;
    if (fx.after_kind === 'delete') {
      const floor = accepted.filter((a) => a.fx.sec.key === k && a.e <= s).reduce((m, a) => Math.max(m, a.e), 0);
      [s, e] = widenDeletion(r.text, s, e, floor);
    }
    const clash = accepted.find((a) => a.fx.sec.key === k && s < a.e && a.s < e);
    if (clash) { rej(fx, 'overlap', '指摘 ' + clash.fx.no + ' と同じ所に当たる（merge でまとめるか、どちらか1つを採る）', { with: clash.fx.no }); continue; }
    accepted.push({ fx, s, e, repl: fx.after });
  }

  // 節ごとに、前から組み立て直す
  const newRegions = {};
  const byKey = {};
  for (const a of accepted) (byKey[a.fx.sec.key] = byKey[a.fx.sec.key] || []).push(a);
  for (const [k, list] of Object.entries(byKey)) {
    const r = regions[k];
    list.sort((x, y) => x.s - y.s);
    let out = '';
    let cur = 0;
    for (const a of list) { out += r.text.slice(cur, a.s); a.ns = out.length; out += a.repl; a.ne = out.length; cur = a.e; }
    out += r.text.slice(cur);
    newRegions[k] = out;
    const nLines = countNL(out) + 1;
    for (const a of list) {
      a.relStart = countNL(out.slice(0, a.ns));
      a.relEnd = Math.min(nLines - 1, a.ne > a.ns ? countNL(out.slice(0, a.ne - 1)) : a.relStart);
    }
  }
  // 行へ戻す（上の節から）
  const keys = Object.keys(newRegions).sort((x, y) => regions[x].start - regions[y].start);
  const outLines = [];
  let cl = 0;
  for (const k of keys) {
    const r = regions[k];
    for (let i = cl; i < r.start; i++) outLines.push(lay.lines[i]);
    r.newStart = outLines.length;
    for (const l of newRegions[k].split('\n')) outLines.push(l);
    r.newEnd = outLines.length;
    r.newText = newRegions[k];
    cl = r.end;
  }
  for (let i = cl; i < lay.lines.length; i++) outLines.push(lay.lines[i]);
  accepted.sort((x, y) => x.fx.no - y.fx.no);
  return { newText: accepted.length ? outLines.join('\n') : text, accepted, rejected: rejected.sort((x, y) => x.no - y.no), regions, newRegions };
}

// ---------------------------------------------------------------- 根拠の引用を確かめる

// 「0:033 秒」「10:0310 分 3 秒」のほか、ちょうど分の変わり目は「1:001 分」で秒が付かない
const TS_RE = /^\s*[[(（]?(?:\d{1,2}:)?\d{1,2}:\d{2}[\])）]?(?:\s*\d+\s*時間)?(?:\s*\d+\s*分)?(?:\s*\d+\s*秒)?/;
const NOTE_BR = /\[[^\]]*\]/g;
const DROP_CH = /[\s　／⏎]/;
const LOOSE_DROP = /[、。，．,.!！?？・「」『』（）()"“”'’…]/g;

/** 空白・改行・注記（と、文字起こしなら行頭の時刻）を除いた文字列と、各文字の元の行番号 */
function normalizeWithMap(lines, stripTs) {
  let s = '';
  const map = [];
  lines.forEach((l, li) => {
    let t = (stripTs ? l.replace(TS_RE, '') : l).normalize('NFC');
    t = t.replace(NOTE_BR, '');
    for (const ch of t) { if (DROP_CH.test(ch)) continue; s += ch; for (let k = 0; k < ch.length; k++) map.push(li); }
  });
  return { s, map };
}
const normQuote = (q) => q.normalize('NFC').replace(/[（(]\d{1,2}:\d{2}[)）]/g, '').replace(NOTE_BR, '').replace(/[\s　／⏎]/g, '');
const loose = (s) => s.replace(LOOSE_DROP, '');

/** 根拠の中の、いちばん外側の「」『』の中身と、その直前の数文字 */
function quotesOf(basis) {
  const out = [];
  let depth = 0;
  let start = -1;
  for (let i = 0; i < basis.length; i++) {
    const c = basis[i];
    if (c === '「' || c === '『') { if (depth === 0) start = i; depth++; }
    else if ((c === '」' || c === '』') && depth > 0) { depth--; if (depth === 0) out.push({ text: basis.slice(start + 1, i), pre: basis.slice(Math.max(0, start - 16), start) }); }
  }
  return out;
}

function classifyQuote(pre) {
  if (/(\.md|§|正本|SKILL|規則|ルール)[^「」『』]*$/.test(pre)) return 'rule';
  if (/(長文\s*[AＡBＢ]|[AＡBＢ]パターン|投稿\s*[0-9０-９]+|問い\s*[0-9０-９]+|タイトル|キャッチコピー|見出し|本文)[^「」『』]{0,8}$/.test(pre)) return 'post';
  return 'transcript';
}

function verifyQuotes(text, taken, transcriptLines) {
  const tr = normalizeWithMap(transcriptLines, true);
  const trLoose = loose(tr.s);
  const post = normalizeWithMap(postBodies(layout(text)).split('\n'), false).s;
  const postLoose = loose(post);
  const unverified = [];
  const trLinesByNo = {};
  const summary = { fixes_checked: taken.length, quotes: 0, verified: 0, unverified: 0, rule_refs_skipped: 0, fixes_without_quotes: [] };
  for (const fx of taken) {
    const qs = quotesOf(fx.basis);
    if (!qs.length) { summary.fixes_without_quotes.push(fx.no); continue; }
    const strict = fx.marks.some((m) => 'afh'.includes(m));
    for (const q of qs) {
      const kind = classifyQuote(q.pre);
      if (kind === 'rule') { summary.rule_refs_skipped++; continue; }
      const pieces = q.text.split(/…+|\.{3,}|⋯+|‥+/).map(normQuote).filter(Boolean);
      if (!pieces.length) continue;
      summary.quotes++;
      const inT = pieces.every((p) => tr.s.includes(p));
      const inP = pieces.every((p) => post.includes(p));
      const ok = kind === 'post' ? inP : strict ? inT : inT || inP;
      if (inT) {
        const set = trLinesByNo[fx.no] || (trLinesByNo[fx.no] = new Set());
        for (const p of pieces) { const at = tr.s.indexOf(p); for (let li = tr.map[at]; li <= tr.map[at + p.length - 1]; li++) set.add(li); }
      }
      if (ok) { summary.verified++; continue; }
      summary.unverified++;
      const looseHit = pieces.every((p) => (kind === 'post' ? postLoose : trLoose).includes(loose(p)));
      unverified.push({ no: fx.no, src: fx.src + ':' + fx.line, marks: fx.mark_raw, quote: q.text, looked_in: kind === 'post' ? 'post' : strict ? 'transcript' : 'transcript_or_post', in_transcript: inT, in_post: inP, loose_match: looseHit });
    }
  }
  return { unverified, summary, trLinesByNo };
}

// ---------------------------------------------------------------- 書き出す材料

/** 当てた指摘の、作業ファイルでの行（1始まり）。format-blocks の後の本文で数え直す */
function locateApplied(finalText, plan) {
  const lay = layout(finalText);
  const loc = {};
  for (const k of Object.keys(plan.newRegions)) {
    const r = regionOf(lay, k);
    if (r.error) { loc[k] = { error: r.error }; continue; }
    loc[k] = { start: r.start, end: r.end, same: regionText(lay, r) === plan.regions[k].newText };
  }
  const applied = plan.accepted.map((a) => {
    const fr = loc[a.fx.sec.key];
    let lines = null;
    if (fr && !fr.error) lines = fr.same ? [fr.start + a.relStart + 1, fr.start + a.relEnd + 1] : [fr.start + 1, fr.end];
    return {
      no: a.fx.no, src: a.fx.src + ':' + a.fx.line, section: a.fx.sec.name, section_raw: a.fx.section_raw, marks: a.fx.mark_raw,
      before: encodeBreaks(a.fx.before), after: a.fx.after_kind === 'delete' ? '（削除）' : encodeBreaks(a.fx.after),
      lines, ...(fr && !fr.error && !fr.same ? { lines_note: 'format-blocks がこの節を整えたので、節の全体を指す' } : {}),
      ...(a.fx.origin ? { origin: a.fx.origin } : {}),
    };
  });
  return { lay, loc, applied };
}

function mergeRanges(ranges) {
  const rs = ranges.slice().sort((x, y) => x[0] - y[0]);
  const out = [];
  for (const r of rs) {
    const last = out[out.length - 1];
    if (last && r[0] <= last[1] + 1) last[1] = Math.max(last[1], r[1]);
    else out.push([r[0], r[1]]);
  }
  return out;
}

function buildRv2Target(located, plan, post9Recheck) {
  const { lay, loc } = located;
  const parts = [];
  const keys = Object.keys(loc).filter((k) => !loc[k].error).sort((x, y) => loc[x].start - loc[y].start);
  const block = (title, start, endIncl) => { parts.push('== ' + title + ' =='); for (let i = start; i <= endIncl; i++) parts.push(lay.lines[i]); parts.push(''); };
  for (const k of keys) {
    const fr = loc[k];
    const n = fr.end - fr.start;
    const list = plan.accepted.filter((a) => a.fx.sec.key === k);
    const name = list[0].fx.sec.name;
    const full = !fr.same || (post9Recheck && k === 'post9');
    const ranges = full ? [[0, n - 1]] : mergeRanges(list.map((a) => [Math.max(0, a.relStart - CONTEXT_LINES), Math.min(n - 1, a.relEnd + CONTEXT_LINES)]));
    for (const [a, b] of ranges) {
      const nos = list.filter((x) => full || (x.relEnd >= a && x.relStart <= b)).map((x) => x.fx.no);
      const note = post9Recheck && k === 'post9' ? '・長文Aを直したので (b) で照らし直す' : '';
      block(name + ' ' + (fr.start + a + 1) + '〜' + (fr.start + b + 1) + '行（直した指摘: ' + nos.join(', ') + note + '）', fr.start + a, fr.start + b);
    }
  }
  if (post9Recheck && !loc.post9) {
    const r = regionOf(lay, 'post9');
    if (!r.error && r.end > r.start) block('投稿9 全文 ' + (r.start + 1) + '〜' + r.end + '行（長文Aを直したので (b) で照らし直す）', r.start, r.end - 1);
  }
  return parts.join('\n');
}

function buildAdopted(prev, applied) {
  const headLine = '# 見直しで直した所（節 | 直した後）。ここに挙がった所は重ねて指摘しない';
  const lines = prev ? prev.split('\n').filter((l) => l.trim() && l !== headLine) : [];
  for (const a of applied) { const l = a.section + ' | ' + a.after; if (!lines.includes(l)) lines.push(l); }
  return [headLine, ...lines].join('\n') + '\n';
}

function buildRv2Transcript(transcriptLines, plan, trLinesByNo) {
  const ranges = [];
  for (const a of plan.accepted) {
    const set = trLinesByNo[a.fx.no];
    if (!set) continue;
    for (const li of set) ranges.push([Math.max(0, li - TRANSCRIPT_CONTEXT), Math.min(transcriptLines.length - 1, li + TRANSCRIPT_CONTEXT)]);
  }
  if (!ranges.length) return null;
  const out = ['# 直した指摘の根拠に当たる文字起こしの行（前後' + TRANSCRIPT_CONTEXT + '行・時刻付き）'];
  mergeRanges(ranges).forEach(([a, b], i) => { if (i) out.push('…'); for (let k = a; k <= b; k++) out.push(transcriptLines[k]); });
  return out.join('\n') + '\n';
}

/** 当たる行が1本も無い回の rv2-transcript.txt。見出し1行の後に、読んだ文字起こしを1バイトも変えずに置く */
const RV2_TRANSCRIPT_WHOLE_HEAD = '# 直した指摘の根拠に当たる文字起こしの行が無かったので、文字起こしの全文（時刻付き）';
function buildRv2TranscriptWhole(transcriptBuf) {
  return Buffer.concat([Buffer.from(RV2_TRANSCRIPT_WHOLE_HEAD + '\n', 'utf8'), transcriptBuf]);
}

// ---------------------------------------------------------------- サブコマンド

function defaultRunScript(script, args, timeout) {
  const r = spawnSync(process.execPath, [script, ...args], { encoding: 'utf8', timeout, maxBuffer: 64 * 1024 * 1024 });
  return { rc: r.status, error: r.error ? String(r.error.code || r.error.message) : r.signal ? 'signal:' + r.signal : null, stdout: r.stdout || '', stderr: r.stderr || '' };
}

/**
 * apply が回した xl-check の values_line を、outdir の brief-vars-rv.json の xl_values へ写す（ほかのキーは変えない）。
 * 値を選んだり直したりはしない。写せないときは何も書かず、理由だけを返す
 */
function refreshBriefVarsRv(outdir, xlRc, summary) {
  const p = path.join(outdir, 'brief-vars-rv.json');
  const skip = (reason) => ({ updated: null, reason });
  if (xlRc !== 0 && xlRc !== 1) return skip('xl_check_rc_' + (xlRc === null || xlRc === undefined ? 'error' : xlRc));
  if (!summary) return skip('no_xl_check_json');
  const v = summary.values_line;
  if (v === undefined || v === null) return skip('no_values_line');
  if (typeof v !== 'string' || !v.trim() || /[\r\n]/.test(v)) return skip('values_line_not_one_line');
  if (!fs.existsSync(p)) return skip('no_brief_vars_rv');
  let raw;
  try { raw = fs.readFileSync(p, 'utf8'); } catch (_) { return skip('brief_vars_rv_unreadable'); }
  let obj;
  try { obj = JSON.parse(raw.replace(/^﻿/, '')); } catch (_) { return skip('brief_vars_rv_not_json'); }
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return skip('brief_vars_rv_not_object');
  obj.xl_values = v;
  try { writeAtomic(p, JSON.stringify(obj, null, 2) + '\n'); } catch (e) { return skip('write_failed:' + (e.code || e.message)); }
  return { updated: { path: p, value: v }, reason: null };
}

const RV2_TARGET_NAME = 'rv2-target.txt';
const RV2_TRANSCRIPT_NAME = 'rv2-transcript.txt';

/**
 * 写しを書かない回に、outdir にある前の回の rv2 の写し（names に並べた名前だけ）を消す。ほかのファイルには触れない。
 * removed は消したパス。ENOENT（もともと無い）は数えない。それ以外で消せなかったものは failed に返す（呼ぶ側が rc 2 にする）
 */
function removeStaleRv2(outdir, names) {
  const removed = [];
  const failed = [];
  for (const n of names) {
    const p = path.join(outdir, n);
    try { fs.unlinkSync(p); removed.push(p); } catch (e) { if (e.code !== 'ENOENT') failed.push({ name: n, path: p, code: e.code || e.message }); }
  }
  return { removed, failed };
}

function runApply(f, deps = {}) {
  const runScript = deps.runScript || defaultRunScript;
  const result = {
    tool: 'apply-review', schema: 'apply-review/1', measured_at: nowJst(), file: null, fixes_files: [], take: [], dry_run: !!f['dry-run'],
    rc: 2, rc_reasons: [], applied: [], rejected: [], unverified_quotes: null, quote_check: null,
    longA_changed: false, rebuilt_longB: false, post9_recheck_b: false, format_blocks: null, xl_check: null, outputs: {},
    vars_updated: null, vars_updated_reason: 'xl_check_not_run',
  };
  const finish = (rc) => { result.rc = rc; if (f.out) writeAtomic(path.resolve(f.out), JSON.stringify(result, null, 2) + '\n'); return result; };
  const fail = (reason, message) => { result.rc_reasons.push(reason); result.error = message; return finish(2); };
  const dropStaleRv2 = (outdir, names) => {
    const r = removeStaleRv2(outdir, names);
    for (const x of r.failed) result.rc_reasons.push('rv2_remove_failed:' + x.name + ':' + x.code);
    if (r.failed.length && !result.error) result.error = '前の回の rv2 の写しを消せなかった: ' + r.failed.map((x) => x.path + '（' + x.code + '）').join('、');
    return r;
  };

  const file = path.resolve(f.file);
  result.file = file;
  let text;
  try { text = fs.readFileSync(file, 'utf8'); } catch (e) { return fail('file_unreadable', '作業ファイルが読めない: ' + file + '（' + (e.code || e.message) + '）'); }
  const lf = loadFixes(f.fixes);
  if (lf.error) return fail('fixes_unreadable', lf.error);
  result.fixes_files = lf.files;
  const tk = parseTake(f.take, lf.fixes.length);
  if (tk.error) return fail('bad_args', tk.error);
  result.take = tk.take;
  let transcriptLines = null;
  let transcriptBuf = null;
  if (f.transcript) {
    try { transcriptBuf = fs.readFileSync(path.resolve(f.transcript)); } catch (e) { return fail('transcript_unreadable', '文字起こしが読めない: ' + path.resolve(f.transcript) + '（' + (e.code || e.message) + '）'); }
    transcriptLines = transcriptBuf.toString('utf8').split(/\r?\n/);
  }
  const outdir = path.resolve(f.outdir || path.dirname(file));
  if (!result.dry_run) { try { fs.mkdirSync(outdir, { recursive: true }); } catch (e) { return fail('outdir_unwritable', '--outdir を作れない: ' + outdir); } }

  const taken = tk.take.map((n) => lf.fixes[n - 1]);
  const plan = planFixes(text, taken);
  result.rejected = plan.rejected;
  let trLinesByNo = {};
  if (transcriptLines) {
    const q = verifyQuotes(text, taken, transcriptLines);
    result.unverified_quotes = q.unverified;
    result.quote_check = q.summary;
    trLinesByNo = q.trLinesByNo;
  } else result.quote_check = { skipped: 'no_transcript' };
  result.longA_changed = plan.accepted.some((a) => a.fx.sec.key === 'longA');
  result.post9_recheck_b = result.longA_changed;
  result.sha256_before = sha256(text);
  if (plan.rejected.length) result.rc_reasons.push('rejected:' + plan.rejected.length);
  if (!plan.accepted.length) {
    result.format_blocks = { skipped: 'nothing_applied' };
    result.xl_check = { skipped: 'nothing_applied' };
    if (!result.dry_run) {
      // 0件の回は rv2 の写しを2つとも書かない。書かない回に前の写しが残ると、brief rv2 が古い写しを渡すので消す（dry-run は消さない）
      const rm = dropStaleRv2(outdir, [RV2_TARGET_NAME, RV2_TRANSCRIPT_NAME]);
      if (rm.removed.length) result.outputs.rv2_removed = rm.removed;
      if (rm.failed.length) return finish(2);
    }
    return finish(plan.rejected.length ? 1 : 0);
  }
  if (result.dry_run) {
    result.applied = locateApplied(plan.newText, plan).applied;
    result.format_blocks = { skipped: 'dry_run', would_run: result.longA_changed };
    result.xl_check = { skipped: 'dry_run' };
    return finish(plan.rejected.length ? 1 : 0);
  }

  writeAtomic(file, plan.newText);
  if (result.longA_changed) {
    const r = runScript(FORMAT_BLOCKS, ['--file', file], FB_TIMEOUT_MS);
    result.format_blocks = { rc: r.rc, ...(r.error ? { error: r.error } : {}), ...(r.rc !== 0 && r.stderr ? { stderr: r.stderr.slice(-800) } : {}) };
    if (r.rc !== 0) {
      writeAtomic(file, text);
      result.rolled_back = true;
      result.applied = locateApplied(plan.newText, plan).applied.map((a) => ({ ...a, rolled_back: true }));
      result.rc_reasons.push('format_blocks:' + (r.rc === null ? 'error' : r.rc));
      result.error = 'format-blocks が回せなかったので、当てる前の本文へ戻した';
      return finish(2);
    }
    result.rebuilt_longB = true;
  } else result.format_blocks = { skipped: 'longA_unchanged' };

  const finalText = fs.readFileSync(file, 'utf8');
  if (result.rebuilt_longB) result.format_blocks.changed_sections = changedSections(plan.newText, finalText);
  result.sha256_after = sha256(finalText);
  const located = locateApplied(finalText, plan);
  result.applied = located.applied;

  const adoptedPath = path.join(outdir, 'adopted.txt');
  let prev = null;
  try { prev = fs.readFileSync(adoptedPath, 'utf8'); } catch (_) { /* 初回 */ }
  writeAtomic(adoptedPath, buildAdopted(prev, result.applied));
  result.outputs.adopted = adoptedPath;
  const rv2Path = path.join(outdir, RV2_TARGET_NAME);
  writeAtomic(rv2Path, buildRv2Target(located, plan, result.post9_recheck_b));
  result.outputs.rv2_target = rv2Path;
  let rv2Removed = null;
  if (transcriptLines) {
    // 当たる行が無い回も書く（書かないと前の回の写しが残り、brief rv2 がそれを渡す。must_exist は rv2-target.txt だけに付けていて、rv2-transcript.txt には付けていない）。そのときは全文を渡す
    const t = buildRv2Transcript(transcriptLines, plan, trLinesByNo);
    const p = path.join(outdir, RV2_TRANSCRIPT_NAME);
    writeAtomic(p, t !== null ? t : buildRv2TranscriptWhole(transcriptBuf));
    result.outputs.rv2_transcript = p;
    if (t === null) result.outputs.rv2_transcript_whole = true;
  } else {
    // --transcript が無い回は rv2-transcript.txt を書かない。書かない回に前の写しが残ると、brief rv2 が古い写しを渡すので消す
    // （outputs.rv2_removed は今ある outputs のキーの並びを変えないよう、xl_check の後に付ける）
    rv2Removed = dropStaleRv2(outdir, [RV2_TRANSCRIPT_NAME]);
  }

  const sumPath = f.out ? path.resolve(f.out).replace(/\.json$/i, '') + '.xl-check.json' : path.join(outdir, 'apply-review.xl-check.json');
  try { fs.unlinkSync(sumPath); } catch (_) { /* 前の回の分が無ければよい */ }
  const xr = runScript(XL_CHECK, ['--file', file, '--out', sumPath, ...(f['long-only'] ? ['--long-only'] : []), ...crosslinksArgs(outdir)], XL_TIMEOUT_MS);
  let summary = null;
  try { summary = JSON.parse(fs.readFileSync(sumPath, 'utf8')); } catch (_) { /* 書かれていない */ }
  result.xl_check = {
    rc: xr.rc, verdict: summary ? summary.verdict : null, failed: summary ? summary.failed : null, errors: summary ? summary.errors : null,
    summary_path: summary ? sumPath : null, ...(xr.error ? { spawn_error: xr.error } : {}),
  };
  result.outputs.xl_check = summary ? sumPath : null;
  if (rv2Removed && rv2Removed.removed.length) result.outputs.rv2_removed = rv2Removed.removed;
  const vu = refreshBriefVarsRv(outdir, xr.rc, summary);
  result.vars_updated = vu.updated;
  result.vars_updated_reason = vu.reason;
  if (xr.rc === 1) result.rc_reasons.push('xl_check:1');
  else if (xr.rc !== 0) { result.rc_reasons.push('xl_check:' + (xr.rc === null ? 'error' : xr.rc)); return finish(2); }
  if (rv2Removed && rv2Removed.failed.length) return finish(2);
  return finish(result.rc_reasons.length ? 1 : 0);
}

/** 標準出力・標準エラーの書き先（selftest は黙らせる） */
function sinks(deps) {
  return { say: deps.stdout || ((s) => process.stdout.write(s)), warn: deps.stderr || ((s) => process.stderr.write(s)) };
}

function runList(f, deps = {}) {
  const { say, warn } = sinks(deps);
  if (f.transcript && !f.file) { warn('--transcript は --file と一緒に渡す（引用を投稿の本文でも探すため）\n' + USAGE + '\n'); return 2; }
  const lf = loadFixes(f.fixes);
  if (lf.error) { warn(lf.error + '\n'); return 2; }
  let text = null;
  if (f.file) {
    try { text = fs.readFileSync(path.resolve(f.file), 'utf8'); } catch (e) { warn('作業ファイルが読めない: ' + path.resolve(f.file) + '\n'); return 2; }
  }
  // --transcript のときだけ、apply と同じ verifyQuotes を全部の番号に回す（番号ごとの判定は、採った組に依らず同じ）
  let uv = null;
  if (f.transcript) {
    const tp = path.resolve(f.transcript);
    let trLines;
    try { trLines = fs.readFileSync(tp, 'utf8').split(/\r?\n/); } catch (e) { warn('文字起こしが読めない: ' + tp + '（' + (e.code || e.message) + '）\n'); return 2; }
    uv = verifyQuotes(text, lf.fixes, trLines).unverified;
  }
  const rows = lf.fixes.map((fx) => {
    const row = { no: fx.no, src: fx.src + ':' + fx.line, section: fx.section_raw, target: fx.sec.key, marks: fx.mark_raw, before: head(fx.before), after: head(fx.after_raw), basis_empty: !fx.basis };
    if (fx.origin) row.origin = fx.origin;
    if (text !== null) { const p = planFixes(text, [fx]); row.expect = p.accepted.length ? 'ok' : p.rejected[0].reason; }
    if (uv) row.unverified_quotes = uv.filter((u) => u.no === fx.no);
    return row;
  });
  const out = rows.map((r) => [r.no, r.src, r.section, r.marks, r.before].concat(r.expect ? [r.expect] : [])
    .concat(r.unverified_quotes && r.unverified_quotes.length ? ['引用未確認 ' + r.unverified_quotes.length] : []).join(' | '));
  say(out.join('\n') + (out.length ? '\n' : '') + '指摘 ' + rows.length + ' 件' + (text !== null ? '（expect は1件ずつ当てた見込み。重なりは apply で見る）' : '')
    + (uv ? '・引用未確認 ' + uv.length + ' 件' : '') + '\n');
  if (f.out) {
    const doc = { tool: 'apply-review list', measured_at: nowJst(), files: lf.files, count: rows.length };
    if (uv) doc.unverified_count = uv.length;
    doc.rows = rows;
    writeAtomic(path.resolve(f.out), JSON.stringify(doc, null, 2) + '\n');
  }
  return 0;
}

/** 同じ節で直す前が同じ行を1つにまとめた本文を返す */
function mergeText(fixes) {
  const groups = [];
  const index = new Map();
  for (const fx of fixes) {
    const role = fx.src.replace(/\.txt$/i, '');
    const k = fx.sec.key === 'unknown' || fx.sec.key === 'multi' ? 'raw:' + fx.section_raw : fx.sec.key;
    const id = k + '\u0000' + fx.before;
    if (fx.before && index.has(id)) { index.get(id).push({ fx, role }); continue; }
    const g = [{ fx, role }];
    groups.push(g);
    if (fx.before) index.set(id, g);
  }
  const lines = [HEADER_ROW];
  let mergedGroups = 0;
  for (const g of groups) {
    const first = g[0].fx;
    if (g.length > 1) mergedGroups++;
    const marks = [...new Set(g.map((m) => m.fx.mark_raw).filter(Boolean))].join('・');
    const withBasis = g.filter((m) => m.fx.basis);
    const basis = withBasis.length > 1 ? withBasis.map((m) => '[' + m.role + '] ' + m.fx.basis).join('　') : withBasis.length ? withBasis[0].fx.basis : '';
    const roles = [];
    for (const m of g) {
      const prevOrigins = m.fx.origin ? [m.fx.origin] : [m.role];
      for (const r of prevOrigins) if (!roles.includes(r)) roles.push(r);
    }
    const alt = g.slice(1).filter((m) => m.fx.after_raw !== first.after_raw).map((m) => '（' + m.role + ' の直した後: ' + m.fx.after_raw + '）').join('');
    lines.push([first.section_raw, encodeBreaks(first.before), first.after_raw, marks, (basis ? basis : '') + ORIGIN_MARK + roles.join(', ') + alt + ']'].join(' | '));
  }
  return { text: lines.join('\n') + '\n', groups: groups.length, merged_groups: mergedGroups };
}

function runMerge(f) {
  const lf = loadFixes(f.fixes);
  if (lf.error) { process.stderr.write(lf.error + '\n'); return 2; }
  const m = mergeText(lf.fixes);
  const out = path.resolve(f.out);
  try { writeAtomic(out, m.text); } catch (e) { process.stderr.write('--out に書けない: ' + out + '\n'); return 2; }
  process.stdout.write('merge: 入力 ' + lf.fixes.length + ' 件 → ' + m.groups + ' 件（まとめた組 ' + m.merged_groups + '）: ' + out + '\n');
  return 0;
}

// ---------------------------------------------------------------- target（見直し役に渡す本文を切り出す）

const TARGET_HEAD = '見直す本文: ';
const ZERO_ROUND_HEAD = '1回目の指摘は0件で、直した節は無い。下の全文を8つの観点で見る';

/** 見直し役に渡す本文（長文A・投稿1〜9・問い1〜5）を、作業ファイルから1字も変えずに切り出す。欠けた節があれば missing に入れる */
function buildTarget(text, longOnly, zeroRound) {
  const lay = layout(text);
  const withDebate = hasDebateSection(lay);
  const keys = (longOnly ? ['longA'] : ['longA', 'post1', 'post2', 'post3', 'post4', 'post5', 'post6', 'post7', 'post8', 'post9']).concat(withDebate ? DEBATE_KEYS : []);
  const parts = [];
  const missing = [];
  const sections = [];
  for (const k of keys) {
    const r = regionOf(lay, k);
    if (r.error) { missing.push(k + ': ' + r.error); continue; }
    if (!lay.lines.slice(r.start, r.end).some((l) => l.trim())) { missing.push(k + ': フェンスの中が空'); continue; }
    let name = '長文A';
    if (/^debate\d+$/.test(k)) {
      const n = Number(k.slice(6));
      const h = lay.heads.filter((x) => x.level === 2 && x.line < r.start && debNo(x.name) === n).pop();
      name = h ? h.name : '問い' + n;
    } else if (k !== 'longA') {
      const n = Number(k.slice(4));
      const h = lay.heads.filter((x) => x.level === 2 && x.line < r.start && postNo(x.name) === n).pop();
      name = h ? h.name : '投稿' + n;
    }
    parts.push('== ' + name + ' ' + (r.start + 1) + '〜' + r.end + '行 ==');
    for (let i = r.start; i < r.end; i++) parts.push(lay.lines[i]);
    parts.push('');
    sections.push({ key: k, name, start: r.start + 1, end: r.end });
  }
  const what = (longOnly ? '長文A' : '長文A・投稿1〜9') + (withDebate ? '・問い1〜5' : '');
  const headLines = [(zeroRound ? ZERO_ROUND_HEAD + '（' + what + '）' : TARGET_HEAD + what) + '。== の行の数字は作業ファイルの行番号', ''];
  return { text: headLines.concat(parts).join('\n'), missing, sections };
}

function runTarget(f, deps = {}) {
  const { say, warn } = sinks(deps);
  const bad = (msg) => { warn(msg + '\n'); return 2; };
  if (!!f.transcript !== !!f['transcript-out']) return bad('--transcript と --transcript-out は2つそろえて渡す\n' + USAGE);
  if (f['zero-round'] && !f.transcript) return bad('--zero-round は --transcript と --transcript-out を要る（2回目の見直し役が読む文字起こしの写しを書くため）\n' + USAGE);
  if (f['transcript-out'] && /\.md$/i.test(f['transcript-out'])) return bad('--transcript-out に .md は使わない（Obsidian の同期が消す）');
  const file = path.resolve(f.file);
  const out = path.resolve(f.out);
  const trIn = f.transcript ? path.resolve(f.transcript) : null;
  const trOut = f['transcript-out'] ? path.resolve(f['transcript-out']) : null;
  const same = (a, b) => !!a && !!b && a.normalize('NFC') === b.normalize('NFC');
  if (same(out, file) || same(out, trIn) || same(trOut, file) || same(trOut, trIn)) return bad('--out か --transcript-out が、読むファイル（--file・--transcript）そのものを指している');
  if (same(out, trOut)) return bad('--out と --transcript-out が同じ');
  const outCtl = targetControlPath(out);
  const trCtl = trOut ? targetControlPath(trOut) : null;
  if (same(outCtl, file) || same(outCtl, trIn) || same(outCtl, trOut) || same(trCtl, file) || same(trCtl, trIn) || same(trCtl, out)) return bad('控え（' + TARGET_CONTROL_EXT + '）の名前が、読むファイルか書くファイルと同じになる');
  let rawFile;
  try { rawFile = fs.readFileSync(file); } catch (e) { return bad('作業ファイルが読めない: ' + file + '（' + (e.code || e.message) + '）'); }
  const text = rawFile.toString('utf8');
  let trBuf = null;
  if (trIn) { try { trBuf = fs.readFileSync(trIn); } catch (e) { return bad('文字起こしが読めない: ' + trIn + '（' + (e.code || e.message) + '）'); } }
  const b = buildTarget(text, !!f['long-only'], !!f['zero-round']);
  if (b.missing.length) return bad('切り出せない節があるので書かない: ' + b.missing.join(' / '));
  for (const p of [out, trOut]) if (p && !fs.existsSync(path.dirname(p))) return bad('書く先のフォルダが無い: ' + path.dirname(p));
  // 書く前の中身（失敗したらこの形へ戻す。null は「無かった」）
  const before = new Map();
  for (const p of [out, trOut, outCtl, trCtl]) if (p) { let v = null; try { v = fs.readFileSync(p); } catch (_) { /* 初めて書く */ } before.set(p, v); }
  const written = [];
  const rollback = () => {
    for (const p of written.reverse()) {
      try { const v = before.get(p); if (v) writeAtomic(p, v); else fs.unlinkSync(p); } catch (_) { /* 戻せなくても rc は 2 */ }
    }
  };
  try { writeAtomic(out, b.text); written.push(out); } catch (e) { return bad('--out に書けない: ' + out + '（' + (e.code || e.message) + '）'); }
  if (trOut) {
    try { writeAtomic(trOut, trBuf); written.push(trOut); } catch (e) {
      rollback();
      return bad('--transcript-out に書けない: ' + trOut + '（' + (e.code || e.message) + '）。--out は書く前へ戻した');
    }
  }
  // 控え（本体を書いた後に書く。brief の fresh_check が、作業ファイルが切り出した後に変わっていないかをこれで見る）
  const ctlText = JSON.stringify(targetControl(file, rawFile, trIn, trBuf), null, 2) + '\n';
  for (const p of [outCtl, trCtl]) {
    if (!p) continue;
    try { writeAtomic(p, ctlText); written.push(p); } catch (e) {
      rollback();
      return bad('控えに書けない: ' + p + '（' + (e.code || e.message) + '）。--out' + (trOut ? '・--transcript-out' : '') + '・控えは書く前へ戻した');
    }
  }
  say('target: ' + b.sections.length + '節 → ' + out + (trOut ? '・文字起こしの写し → ' + trOut : '') + '・控え → ' + outCtl + (trCtl ? '・' + trCtl : '') + '\n');
  return 0;
}

/** target の控えの置き先（書いたファイルの名前に .src.json を足す。例 rv-target.txt.src.json） */
const TARGET_CONTROL_EXT = '.src.json';
function targetControlPath(p) { return p + TARGET_CONTROL_EXT; }

/** target の控えの中身。role-pack.js brief の fresh_check が file と transcript を今読んで sha256 を比べる */
function targetControl(file, fileBuf, transcript, trBuf) {
  return {
    tool: 'apply-review target',
    file,
    file_sha256: sha256(fileBuf),
    transcript: transcript || null,
    transcript_sha256: trBuf ? sha256(trBuf) : null,
    written_at: nowJst(),
  };
}

// ---------------------------------------------------------------- quotes（構造化メモの控えを文字起こしに照らす）

const QUOTE_FILES = [
  { name: 'phrases.txt', column: 1 },
  { name: 'scenes.txt', column: 2 },
  { name: 'steps.txt', column: 2 },
];
const LIST_MARK_RE = /^(?:[-*]\s+|・\s*|\d{1,2}[.．)）]\s+)/;

/** 控えの1列から照らす引用を取り出す。「」『』の外の「／」で分け、全体を「」『』で包んだものは中身にする。頭の時刻は除く */
function splitQuoteCell(cell) {
  const parts = [];
  let depth = 0;
  let cur = '';
  for (const ch of cell) {
    if (ch === '「' || ch === '『') depth++;
    else if ((ch === '」' || ch === '』') && depth > 0) depth--;
    if (ch === '／' && depth === 0) { parts.push(cur); cur = ''; continue; }
    cur += ch;
  }
  parts.push(cur);
  const out = [];
  for (const p of parts) {
    let q = trimCell(trimCell(p).replace(TS_RE, ''));
    const qs = quotesOf(q);
    if (/^[「『]/.test(q) && qs.length === 1 && qs[0].text === q.slice(1, -1)) q = qs[0].text;
    const pieces = q.split(/…+|\.{3,}|⋯+|‥+/).map(normQuote).filter(Boolean);
    if (pieces.length) out.push({ quote: q, pieces });
  }
  return out;
}

/** 控え1本の各行を照らす（行番号は1始まり。空行・# の行・表の区切り行は飛ばす）。tr は normalizeWithMap 済みの文字起こし */
function checkControlLines(text, column, tr, trLoose) {
  const lines = text.split('\n');
  const rows = [];
  lines.forEach((raw, i) => {
    let shown = raw.replace(/\r$/, '');
    if (i === 0) shown = shown.replace(/^﻿/, '');
    let t = trimCell(shown);
    if (!t || t.startsWith('#')) return;
    if (t.length > 1 && t.startsWith('|') && t.endsWith('|')) t = t.slice(1, -1);
    const cells = t.split(/\s*\|\s*/).map(trimCell);
    if (cells.every((c) => c === '' || SEP_CELL.test(c))) return;
    const row = { line: i + 1, text: shown, ok: false };
    let cell = cells.length >= column ? cells[column - 1] : '';
    if (column === 1) cell = cell.replace(LIST_MARK_RE, '');
    if (!cell) { rows.push({ ...row, reason: 'no_column', quotes: [] }); return; }
    const qs = splitQuoteCell(cell);
    if (!qs.length) { rows.push({ ...row, reason: 'no_quote', quotes: [] }); return; }
    const missed = qs.filter((q) => !q.pieces.every((p) => tr.includes(p)));
    if (!missed.length) { rows.push({ ...row, ok: true }); return; }
    rows.push({ ...row, reason: 'not_in_transcript', quotes: missed.map((q) => ({ quote: q.quote, loose_match: q.pieces.every((p) => trLoose.includes(loose(p))) })) });
  });
  return { lines, rows };
}

function runQuotes(f, deps = {}) {
  const { say, warn } = sinks(deps);
  const work = path.resolve(f.work);
  const outPath = path.resolve(f.out);
  const trPath = path.join(work, 'transcript.txt');
  const doc = {
    tool: 'apply-review quotes', schema: 'apply-review-quotes/1', measured_at: nowJst(), work, transcript: trPath, drop: !!f.drop,
    rc: 2, skipped: null, files: [], checked_lines: 0, unmatched_count: 0, unmatched: [],
  };
  const save = () => { try { writeAtomic(outPath, JSON.stringify(doc, null, 2) + '\n'); return true; } catch (e) { warn('--out に書けない: ' + outPath + '（' + (e.code || e.message) + '）\n'); return false; } };
  const fail = (msg) => { doc.rc = 2; doc.error = msg; warn(msg + '\n'); save(); return 2; };
  let trText;
  try { trText = fs.readFileSync(trPath, 'utf8'); } catch (e) { return fail('文字起こしが読めない: ' + trPath + '（' + (e.code || e.message) + '）'); }
  const tr = normalizeWithMap(trText.split(/\r?\n/), true).s;
  if (!tr) {
    doc.rc = 0;
    doc.skipped = 'transcript_empty';
    if (!save()) return 2;
    say('quotes: 文字起こしが空なので照らさない → ' + outPath + '\n');
    return 0;
  }
  const trLoose = loose(tr);
  const checked = [];
  for (const qf of QUOTE_FILES) {
    const p = path.join(work, qf.name);
    let text;
    try { text = fs.readFileSync(p, 'utf8'); } catch (e) { return fail('控えが読めない: ' + p + '（' + (e.code || e.message) + '）'); }
    const c = checkControlLines(text, qf.column, tr, trLoose);
    const miss = c.rows.filter((r) => !r.ok);
    doc.files.push({ name: qf.name, path: p, column: qf.column, lines: c.rows.length, matched: c.rows.length - miss.length, unmatched: miss.length, dropped: false });
    for (const r of miss) doc.unmatched.push({ file: qf.name, line: r.line, text: r.text, reason: r.reason, quotes: r.quotes });
    checked.push({ name: qf.name, p, lines: c.lines, miss });
  }
  doc.checked_lines = doc.files.reduce((n, x) => n + x.lines, 0);
  doc.unmatched_count = doc.unmatched.length;
  const where = doc.unmatched.map((u) => u.file.replace(/\.txt$/, '') + ':' + u.line).join(', ');
  const tell = (tail) => say('quotes: 照らした ' + doc.checked_lines + ' 行・当たらない ' + doc.unmatched_count + ' 行' + (where ? '（' + where + '）' : '') + tail + ' → ' + outPath + '\n');
  if (!doc.unmatched.length) { doc.rc = 0; if (!save()) return 2; tell(''); return 0; }
  if (!f.drop) { doc.rc = 1; if (!save()) return 2; tell(''); return 1; }
  // --drop: 元の行を quotes.json に残してから、当たらない行を外した写しで控えを置き換える（改行と残す行は1字も変えない）
  doc.rc = 0;
  for (const u of doc.unmatched) u.dropped = true;
  for (const x of doc.files) x.dropped = x.unmatched > 0;
  if (!save()) return 2;
  const done = new Set();
  for (const k of checked) {
    if (!k.miss.length) continue;
    const drop = new Set(k.miss.map((r) => r.line - 1));
    try { writeAtomic(k.p, k.lines.filter((_, i) => !drop.has(i)).join('\n')); done.add(k.name); } catch (e) {
      for (const x of doc.files) x.dropped = done.has(x.name);
      for (const u of doc.unmatched) u.dropped = done.has(u.file);
      return fail('控えを置き換えられない: ' + k.p + '（' + (e.code || e.message) + '）。dropped が true の控えだけ置き換えた');
    }
  }
  tell('・控えから外した');
  return 0;
}

// ---------------------------------------------------------------- selftest（os.tmpdir() の下だけで回る）

const FIXTURE = [
  '# 投稿文（短文）', '', '## 投稿1｜振り返り助言型', '', '**テーマ**: テスト', '', '```', '一行目です。', '同じ言葉です。', '同じ言葉です。', '```', '',
  '---', '', '## 投稿9｜要約型', '', '```', '投稿9の本文です。', '最初の段落の話です。', '```', '',
  '# 投稿文（長文）', '', '## Aパターン（文脈改行型）', '', '```', '# テストのタイトル', '', '最初の段落です。', 'ここを直します。', '',
  '## 見出しです', '', '二つ目の段落です。', '消す行です。', '', '最後の行です。', '```', '',
  '## Bパターン（短文改行型）', '', '```', '（あとで作り直す）', '```', '',
  '# タイトル', '', '- テストのタイトル', '', '# キャッチコピー', '', '- 案その一', '- 案その二', '- 案その三', '',
  '# メモ（下記の内容を漏れなく長文投稿に変換して）', '', '## 文字起こし', '', '"""', '0:000 秒ここを 直しますと話しました。[鼻息]', '0:033 秒最後の行ですって言いました。', '"""', '',
].join('\n');
const FIXTURE_TRANSCRIPT = ['0:000 秒ここを 直しますと話しました。[鼻息]', '0:033 秒最後の行ですって言いました。', '10:0310 分 3 秒一行目のことです。'];
const FIX_A = [
  '見直し1回目・照らし合わせ役（表記: 改行は／）',
  HEADER_ROW,
  '# コメントの行',
  '長文A（rv-target 5行） | ここを直します。 | ここを直しました。 | (a) | 文字起こし「ここを直しますと話しました」(0:00)',
  '投稿1 L3 | 同じ言葉です。 | 違う言葉です。 | g | 「同じ言葉です。」が2回',
  '投稿1 | 無い文です。 | 何か | a | 「ここを直します」',
  '長文A | 二つ目の段落です。 |  | f | 「最後の行です」',
  '長文B | （あとで作り直す） | 何か | g | 根拠あり',
  '長文A | 最初の段落です。 | 最初の段落でした。 | a | ',
  '長文A | 消す行です。 | （削除） | h | 「最後の行ですって言いました」',
  '長文A | 最後の行です。 | （この行を前へ動かす） | h | 「最後」',
  '見出し キャッチコピー2（rv-target 10行） | 案その二 | 案その2 | e | heading-structure-rules.md §6「点検の4項目」',
  'タイトル | テストのタイトル | 新しいタイトル | e | 根拠',
  '投稿9 | 投稿9の本文です。／最初の段落の 話です。 | x | b | 長文A「最初の段落です。」',
  '| 投稿１ | 一行目です。 | 一行目でした。 | (a) | 「話していない引用」 |',
  '点検メモ: 以上の12件',
].join('\n');
const FIX_B = [HEADER_ROW, '長文A L5 | ここを直します。 | ここを直しました！ | h | 「最後の行です」', '長文A・投稿9 | 最初の段落です。 | 最初の段落 | b | 「最初の段落です」', '長文A | 最後の行です。 | 最後の行でした。 | a', 'メモ | 4列でも | 節が読めない | 行'].join('\n');

function selftest(f) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'apply-review-selftest-'));
  const results = [];
  const t = (name, ok, detail) => results.push({ name, ok: !!ok, ...(ok ? {} : { detail }) });
  try {
    // 節の読み方
    const sec = (s) => resolveSection(s).key;
    t('節: 投稿3｜対比構造型 4段目', sec('投稿3｜対比構造型 4段目・5段目') === 'post3');
    t('節: 全角数字の投稿９', sec('投稿９ 締め（最後の2行）') === 'post9');
    t('節: 長文Ａ L56（見出し）', sec('長文Ａ L56（見出し）') === 'longA');
    t('節: 長文A「…」3行目', sec('長文A「投稿9にも出る」3行目') === 'longA');
    t('節: 長文A・投稿9 は2つ', sec('長文A・投稿9') === 'multi');
    t('節: 投稿1〜8 は2つ以上', sec('投稿1〜8') === 'multi');
    t('節: Bパターン', sec('Bパターン 3行目') === 'longB');
    t('節: 見出し キャッチコピー3', sec('見出し キャッチコピー3（rv-target 10行）') === 'catchcopy');
    t('節: 読めない節', sec('メモ') === 'unknown');
    t('節: 問い2｜二択型 2行目', sec('問い2｜二択型 2行目') === 'debate2' && resolveSection('問い２').name === '問い2');
    t('節: 問い1〜5・長文A・問い2・問い1・投稿3 は2つ以上', sec('問い1〜5') === 'multi' && sec('長文A・問い2') === 'multi' && sec('問い1・投稿3') === 'multi');
    t('引用: 問い2「…」は投稿の本文で探す', classifyQuote('問い2') === 'post' && classifyQuote('文字起こし') === 'transcript');
    t('記号: (a)(f)・g・漏れ', JSON.stringify(marksOf('(a)(f)・g・漏れ')) === '["a","f","g"]');
    t('時刻: 10:0310 分 3 秒 を除く', normalizeWithMap(['10:0310 分 3 秒あ い[鼻息]う'], true).s === 'あいう');
    t('時刻: 0:033 秒 を除く', normalizeWithMap(['0:033 秒最近'], true).s === '最近');
    t('時刻: 分の変わり目の 1:001 分 を除く', normalizeWithMap(['1:001 分れている方'], true).s === 'れている方');
    t('時刻: 本文の先頭の数字は残す', normalizeWithMap(['0:033 秒10人とか'], true).s === '10人とか');
    // 引数
    t('引数: apply で --fixes と --take が無い', parseArgs(['apply', '--file', 'x']).errors.length === 2);
    t('引数: --out に .md', parseArgs(['merge', '--fixes', 'a', '--out', 'x.md']).errors.some((e) => e.includes('.md')));
    t('引数: 知らないサブコマンド', parseArgs(['fix']).errors.length === 1);
    t('引数: --take 範囲の外', !!parseTake('1,14', 13).error && parseTake('1,3-4', 13).take.join() === '1,3,4');

    const pa = path.join(dir, 'rv1-a.txt');
    const pb = path.join(dir, 'rv1-b.txt');
    fs.writeFileSync(pa, FIX_A);
    fs.writeFileSync(pb, FIX_B);
    const lf = loadFixes(pa + ',' + pb);
    t('読む: 指摘は 12+3 件・前書きとメモは数えない', lf.fixes.length === 15 && lf.files[0].fixes === 12 && lf.files[1].ignored_lines === 1, lf.fixes.length);
    t('読む: 根拠の列が無い4列の行は根拠が空の指摘', lf.fixes[14].basis === '' && planFixes(FIXTURE, [lf.fixes[14]]).rejected[0].reason === 'no_basis');
    t('読む: 番号は並べた順の通し', lf.fixes[12].src === 'rv1-b.txt' && lf.fixes[12].no === 13);
    t('読む: ／ を改行に', lf.fixes[10].before === '投稿9の本文です。\n最初の段落の 話です。');

    const all = lf.fixes;
    const plan = planFixes(FIXTURE, all.slice(0, 14));
    const reasons = Object.fromEntries(plan.rejected.map((r) => [r.no, r.reason]));
    const want = { 2: 'ambiguous', 3: 'not_found', 4: 'after_empty', 5: 'longB', 6: 'no_basis', 8: 'after_is_note', 10: 'title', 11: 'not_found', 13: 'overlap', 14: 'multi_section' };
    t('当てる: 当たるのは 1・7・9・12', plan.accepted.map((a) => a.fx.no).join() === '1,7,9,12', plan.accepted.map((a) => a.fx.no).join());
    t('当てる: 当てない理由', JSON.stringify(reasons) === JSON.stringify(want), JSON.stringify(reasons));
    t('当てる: 0回のときの hint（当てない）', (plan.rejected.find((r) => r.no === 11) || {}).hint && !plan.newText.includes('x\n'));
    t('当てる: 2回のときの行番号', JSON.stringify((plan.rejected.find((r) => r.no === 2) || {}).lines) === '[9,10]');
    t('当てる: 置き換えた本文', plan.newText.includes('ここを直しました。') && plan.newText.includes('- 案その2') && plan.newText.includes('一行目でした。'));
    t('当てる: （削除）は行ごと消す', plan.newText.includes('二つ目の段落です。\n\n最後の行です。') && !plan.newText.includes('消す行です。'));
    t('当てる: 当てない所は元のまま', countAll(plan.newText, '同じ言葉です。').length === 2 && plan.newText.includes('- テストのタイトル'));

    const q = verifyQuotes(FIXTURE, all.slice(0, 14), FIXTURE_TRANSCRIPT);
    const uv = q.unverified.map((u) => u.no);
    t('引用: 文字起こしに無いものだけを返す', uv.join() === '12' && q.unverified[0].looked_in === 'transcript', JSON.stringify(q.unverified));
    t('引用: 正本の節名は確かめない', q.summary.rule_refs_skipped === 1, q.summary);
    t('引用: 引用の無い指摘を数える', q.summary.fixes_without_quotes.join() === '5,6,10', q.summary.fixes_without_quotes.join());

    // ファイルで回す（format-blocks は本物、xl-check は返った値だけ）
    const stub = (xlRc, extra = {}) => (script, args, timeout) => {
      if (script !== XL_CHECK) return defaultRunScript(script, args, timeout);
      const out = args[args.indexOf('--out') + 1];
      fs.writeFileSync(out, JSON.stringify({ rc: xlRc, verdict: xlRc === 0 ? 'pass' : xlRc === 1 ? 'fail' : 'error', failed: xlRc === 1 ? ['verify'] : [], errors: xlRc === 2 ? ['verify'] : [], ...extra }));
      return { rc: xlRc, error: null, stdout: '', stderr: '' };
    };
    const work = (name, body) => { const d = path.join(dir, name); fs.mkdirSync(d); const p = path.join(d, 'work.md'); fs.writeFileSync(p, body); return p; };
    const tr = path.join(dir, 'transcript.txt');
    fs.writeFileSync(tr, FIXTURE_TRANSCRIPT.join('\n'));

    const w1 = work('w1', FIXTURE);
    const r1 = runApply({ file: w1, fixes: pa + ',' + pb, take: '1-14', transcript: tr, out: path.join(dir, 'w1', 'res.json') }, { runScript: stub(0) });
    const b1 = fs.readFileSync(w1, 'utf8');
    t('ファイル: 当てられないものがあれば rc=1', r1.rc === 1 && r1.rc_reasons.join() === 'rejected:10', r1.rc_reasons.join() + ' rc=' + r1.rc);
    t('ファイル: 長文Aを直したら長文Bを作り直す', r1.rebuilt_longB && r1.post9_recheck_b && !b1.includes('（あとで作り直す）') && countAll(b1, 'ここを直しました。').length === 2, r1.format_blocks);
    t('ファイル: format-blocks が変えた節を返す', JSON.stringify(r1.format_blocks.changed_sections) === '["長文B"]', r1.format_blocks);
    t('ファイル: 行番号は作業ファイルの行', JSON.stringify((r1.applied.find((a) => a.no === 1) || {}).lines) === '[30,30]', JSON.stringify(r1.applied));
    const adopted = fs.readFileSync(path.join(dir, 'w1', 'adopted.txt'), 'utf8');
    t('ファイル: adopted.txt は節と直した後だけ', adopted.includes('長文A | ここを直しました。') && adopted.includes('長文A | （削除）') && !adopted.includes('ここを直します。'), adopted);
    const rv2 = fs.readFileSync(path.join(dir, 'w1', 'rv2-target.txt'), 'utf8');
    t('ファイル: rv2-target.txt に直した節と投稿9', rv2.includes('== 長文A 27〜36行') && rv2.includes('投稿9 全文') && rv2.includes('== キャッチコピー'), rv2);
    const rv2t = fs.readFileSync(path.join(dir, 'w1', 'rv2-transcript.txt'), 'utf8');
    t('ファイル: rv2-transcript.txt は時刻付きのまま', rv2t.includes('0:000 秒ここを 直しますと話しました。'), rv2t);
    t('ファイル: 一時ファイルが残っていない', !fs.readdirSync(path.join(dir, 'w1')).some((n) => n.endsWith('.tmp')));
    t('ファイル: xl-check のまとめを読む', r1.xl_check.rc === 0 && r1.xl_check.verdict === 'pass');

    const w2 = work('w2', FIXTURE);
    t('rc: 全部当たり xl-check rc=0 なら 0', runApply({ file: w2, fixes: pa, take: '9' }, { runScript: stub(0) }).rc === 0);
    const w3 = work('w3', FIXTURE);
    const r3 = runApply({ file: w3, fixes: pa, take: '9' }, { runScript: stub(1) });
    t('rc: xl-check rc=1 なら 1', r3.rc === 1 && r3.rc_reasons.join() === 'xl_check:1' && r3.format_blocks.skipped === 'longA_unchanged');
    const w4 = work('w4', FIXTURE);
    t('rc: xl-check rc=2 なら 2', runApply({ file: w4, fixes: pa, take: '9' }, { runScript: stub(2) }).rc === 2);
    const w5 = work('w5', FIXTURE);
    const r5 = runApply({ file: w5, fixes: pa, take: '1', 'dry-run': true }, { runScript: stub(0) });
    t('dry-run: 書かない', r5.rc === 0 && fs.readFileSync(w5, 'utf8') === FIXTURE && !fs.existsSync(path.join(dir, 'w5', 'adopted.txt')) && r5.applied.length === 1);
    const noB = FIXTURE.replace(/## Bパターン（短文改行型）\n\n```\n（あとで作り直す）\n```\n\n/, '');
    const w6 = work('w6', noB);
    const r6 = runApply({ file: w6, fixes: pa, take: '1' }, { runScript: stub(0) });
    t('rc: format-blocks が回せなければ戻して 2', noB !== FIXTURE && r6.rc === 2 && r6.rolled_back && fs.readFileSync(w6, 'utf8') === noB, r6.rc_reasons.join());
    t('rc: 引数の誤りは 2', runApply({ file: path.join(dir, 'none.md'), fixes: pa, take: '1' }).rc === 2);

    // apply: brief-vars-rv.json の xl_values を xl-check の values_line にする
    const VL = 'xl-check rc=0・FAIL 0・WARN 1・長文A 2380字';
    const bvBody = JSON.stringify({ theme: 'テスト', xl_rc: 0, xl_values: '古い値', posts_chars: '120・130' }, null, 2) + '\n';
    const bvOf = (name) => path.join(dir, name, 'brief-vars-rv.json');
    const withBv = (name) => { const p = work(name, FIXTURE); fs.writeFileSync(bvOf(name), bvBody); return p; };
    const r7 = runApply({ file: withBv('w7'), fixes: pa, take: '9', out: path.join(dir, 'w7', 'res.json') }, { runScript: stub(0, { values_line: VL }) });
    const bv7 = JSON.parse(fs.readFileSync(bvOf('w7'), 'utf8'));
    const res7 = JSON.parse(fs.readFileSync(path.join(dir, 'w7', 'res.json'), 'utf8'));
    t('vars: values_line を xl_values に写し、ほかのキーと並びは変えない', r7.rc === 0 && bv7.xl_values === VL && JSON.stringify(Object.keys(bv7)) === '["theme","xl_rc","xl_values","posts_chars"]'
      && bv7.theme === 'テスト' && bv7.xl_rc === 0 && bv7.posts_chars === '120・130', JSON.stringify(bv7));
    t('vars: 結果 JSON にパスと値', res7.vars_updated && res7.vars_updated.path === bvOf('w7') && res7.vars_updated.value === VL && res7.vars_updated_reason === null, JSON.stringify(res7.vars_updated));
    const r8 = runApply({ file: withBv('w8'), fixes: pa, take: '9' }, { runScript: stub(0) });
    t('vars: values_line が無ければ何もしない', r8.rc === 0 && fs.readFileSync(bvOf('w8'), 'utf8') === bvBody && r8.vars_updated === null && r8.vars_updated_reason === 'no_values_line', r8.vars_updated_reason);
    const r9 = runApply({ file: work('w9', FIXTURE), fixes: pa, take: '9' }, { runScript: stub(0, { values_line: VL }) });
    t('vars: brief-vars-rv.json が無ければ作らない', r9.rc === 0 && !fs.existsSync(bvOf('w9')) && r9.vars_updated === null && r9.vars_updated_reason === 'no_brief_vars_rv', r9.vars_updated_reason);
    const r10 = runApply({ file: withBv('w10'), fixes: pa, take: '9' }, { runScript: stub(1, { values_line: VL }) });
    t('vars: xl-check rc=1 でも写し、rc は 1 のまま', r10.rc === 1 && r10.rc_reasons.join() === 'xl_check:1' && JSON.parse(fs.readFileSync(bvOf('w10'), 'utf8')).xl_values === VL, r10.rc_reasons.join());
    const r11 = runApply({ file: withBv('w11'), fixes: pa, take: '9' }, { runScript: stub(2, { values_line: VL }) });
    t('vars: xl-check rc=2 なら写さず rc は 2', r11.rc === 2 && fs.readFileSync(bvOf('w11'), 'utf8') === bvBody && r11.vars_updated === null && r11.vars_updated_reason === 'xl_check_rc_2', r11.vars_updated_reason);
    const r12 = runApply({ file: withBv('w12'), fixes: pa, take: '9' }, { runScript: stub(0, { values_line: 'xl-check rc=0\nFAIL 0' }) });
    t('vars: 改行を含む values_line は写さない', r12.rc === 0 && fs.readFileSync(bvOf('w12'), 'utf8') === bvBody && r12.vars_updated_reason === 'values_line_not_one_line', r12.vars_updated_reason);
    t('vars: xl-check を回さない回（dry-run）は xl_check_not_run', r5.vars_updated === null && r5.vars_updated_reason === 'xl_check_not_run', r5.vars_updated_reason);

    // apply: --transcript を受けた回は rv2-transcript.txt をいつも書く（当たる行が無い回は見出し1行の後に全文）
    const WHOLE_HEAD = '# 直した指摘の根拠に当たる文字起こしの行が無かったので、文字起こしの全文（時刻付き）\n';
    const rv2tOf = (name) => path.join(dir, name, 'rv2-transcript.txt');
    const trOf = (name, body) => { const p = path.join(dir, name); fs.writeFileSync(p, body); return p; };
    const rv2tIs = (name, buf) => fs.existsSync(rv2tOf(name)) && fs.readFileSync(rv2tOf(name)).equals(buf);
    const rv2tText = (name) => (fs.existsSync(rv2tOf(name)) ? fs.readFileSync(rv2tOf(name), 'utf8') : '(無い)');
    const r13 = runApply({ file: work('w13', FIXTURE), fixes: pa, take: '9', transcript: tr }, { runScript: stub(0) });
    t('rv2-transcript: 根拠が文字起こしに当たらない指摘だけの回も書き、中身は見出し1行と全文', r13.rc === 0
      && rv2tIs('w13', Buffer.from(WHOLE_HEAD + FIXTURE_TRANSCRIPT.join('\n'), 'utf8'))
      && r13.outputs.rv2_transcript === rv2tOf('w13') && r13.outputs.rv2_transcript_whole === true, rv2tText('w13') + ' ' + JSON.stringify(r13.outputs));
    const trCrlf = trOf('transcript-crlf.txt', FIXTURE_TRANSCRIPT.join('\r\n') + '\r\n');
    const r14 = runApply({ file: work('w14', FIXTURE), fixes: pa, take: '9', transcript: trCrlf }, { runScript: stub(0) });
    t('rv2-transcript: 全文は1バイトも変えない（CRLF のまま）', r14.rc === 0
      && rv2tIs('w14', Buffer.concat([Buffer.from(WHOLE_HEAD, 'utf8'), fs.readFileSync(trCrlf)])) && r14.outputs.rv2_transcript_whole === true, rv2tText('w14'));
    const r15 = runApply({ file: work('w15', FIXTURE), fixes: pa, take: '9', transcript: trOf('transcript-empty.txt', '') }, { runScript: stub(0) });
    t('rv2-transcript: 文字起こしが空でも見出し1行だけ書く', r15.rc === 0 && rv2tIs('w15', Buffer.from(WHOLE_HEAD, 'utf8')) && r15.outputs.rv2_transcript_whole === true, rv2tText('w15'));
    const TR7 = ['0:000 秒ここを 直しますと話しました。[鼻息]', '0:011 秒間の話です。', '0:022 秒間の話その二です。', '0:033 秒間の話その三です。', '0:044 秒間の話その四です。', '0:055 秒最後の行ですって言いました。', '0:066 秒おわりです。'];
    const r16 = runApply({ file: work('w16', FIXTURE), fixes: pa, take: '1,7', transcript: trOf('transcript-7.txt', TR7.join('\n')) }, { runScript: stub(0) });
    t('rv2-transcript: 当たる行がある回は当たった行と前後1行だけ（全文にしない）', r16.rc === 0 && rv2tText('w16') === '# 直した指摘の根拠に当たる文字起こしの行（前後1行・時刻付き）\n'
      + [TR7[0], TR7[1], '…', TR7[4], TR7[5], TR7[6]].join('\n') + '\n' && r16.outputs.rv2_transcript === rv2tOf('w16') && !('rv2_transcript_whole' in r16.outputs), rv2tText('w16'));
    const w17 = work('w17', FIXTURE);
    fs.writeFileSync(rv2tOf('w17'), 'まえの回の写し\n');
    const r17 = runApply({ file: w17, fixes: pa, take: '9', transcript: tr }, { runScript: stub(0) });
    t('rv2-transcript: 前の回の写しが残っていても、当たる行が無い回に上書きする', r17.rc === 0 && rv2tText('w17') === WHOLE_HEAD + FIXTURE_TRANSCRIPT.join('\n')
      && !fs.readdirSync(path.join(dir, 'w17')).some((n) => n.endsWith('.tmp')), rv2tText('w17'));
    const r18 = runApply({ file: work('w18', FIXTURE), fixes: pa, take: '9' }, { runScript: stub(0) });
    t('rv2-transcript: --transcript が無い回は書かない（前の写しが無ければ outputs.rv2_removed も付けない）', r18.rc === 0 && !fs.existsSync(rv2tOf('w18'))
      && !('rv2_transcript' in r18.outputs) && !('rv2_removed' in r18.outputs), JSON.stringify(r18.outputs));

    // apply: 写しを書かない回は前の回の rv2 の写しを消す（残ると brief rv2 が古い写しを2回目の見直し役へ渡す）
    const rv2gOf = (name) => path.join(dir, name, 'rv2-target.txt');
    const adOf = (name) => path.join(dir, name, 'adopted.txt');
    const OLD_G = 'まえの回の切り出し\n';
    const OLD_T = 'まえの回の写し\n';
    const OLD_AD = 'まえの回の採用\n';
    const withOld = (name) => { const p = work(name, FIXTURE); fs.writeFileSync(rv2gOf(name), OLD_G); fs.writeFileSync(rv2tOf(name), OLD_T); fs.writeFileSync(adOf(name), OLD_AD); return p; };
    const textOf = (p) => (fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : '(無い)');
    const r19 = runApply({ file: withOld('w19'), fixes: pa, take: '3', transcript: tr }, { runScript: stub(0) });
    t('rv2-removed: 当てた指摘が0件の回は前の rv2-target.txt・rv2-transcript.txt を消して rc 1（adopted.txt と作業ファイルは触れない）', r19.rc === 1 && r19.rc_reasons.join() === 'rejected:1'
      && !fs.existsSync(rv2gOf('w19')) && !fs.existsSync(rv2tOf('w19')) && JSON.stringify(r19.outputs) === JSON.stringify({ rv2_removed: [rv2gOf('w19'), rv2tOf('w19')] })
      && textOf(adOf('w19')) === OLD_AD && textOf(path.join(dir, 'w19', 'work.md')) === FIXTURE, JSON.stringify(r19.outputs) + ' ' + r19.rc_reasons.join());
    const r20 = runApply({ file: withOld('w20'), fixes: pa, take: '3', transcript: tr, 'dry-run': true }, { runScript: stub(0) });
    t('rv2-removed: dry-run の0件の回は消さない', r20.rc === 1 && textOf(rv2gOf('w20')) === OLD_G && textOf(rv2tOf('w20')) === OLD_T && textOf(adOf('w20')) === OLD_AD
      && !('rv2_removed' in r20.outputs), JSON.stringify(r20.outputs));
    const r20b = runApply({ file: withOld('w20b'), fixes: pa, take: '9', 'dry-run': true }, { runScript: stub(0) });
    t('rv2-removed: dry-run で当たる回（--transcript 無し）も消さない', r20b.rc === 0 && r20b.applied.length === 1 && textOf(rv2gOf('w20b')) === OLD_G && textOf(rv2tOf('w20b')) === OLD_T
      && !('rv2_removed' in r20b.outputs), JSON.stringify(r20b.outputs));
    const r21 = runApply({ file: withOld('w21'), fixes: pa, take: '9' }, { runScript: stub(0) });
    const g21 = textOf(rv2gOf('w21'));
    t('rv2-removed: --transcript が無い回は前の rv2-transcript.txt を消し、rv2-target.txt は新しく書く', r21.rc === 0 && !fs.existsSync(rv2tOf('w21'))
      && g21 !== OLD_G && g21.includes('== キャッチコピー') && !('rv2_transcript' in r21.outputs)
      && JSON.stringify(r21.outputs.rv2_removed) === JSON.stringify([rv2tOf('w21')])
      && JSON.stringify(Object.keys(r21.outputs)) === '["adopted","rv2_target","xl_check","rv2_removed"]', JSON.stringify(r21.outputs) + ' ' + g21);
    const r22 = runApply({ file: work('w22', FIXTURE), fixes: pa, take: '3' }, { runScript: stub(0) });
    t('rv2-removed: 写しがもともと無い0件の回は outputs に rv2_removed を付けない', r22.rc === 1 && r22.rc_reasons.join() === 'rejected:1' && JSON.stringify(r22.outputs) === '{}', JSON.stringify(r22.outputs));
    const w23 = withOld('w23');
    fs.unlinkSync(rv2tOf('w23'));
    fs.mkdirSync(rv2tOf('w23')); // 写しの置き先をフォルダにして、消せなくする（ENOENT でない失敗）
    const r23 = runApply({ file: w23, fixes: pa, take: '3' }, { runScript: stub(0) });
    t('rv2-removed: 0件の回に消せなければ rc 2・rc_reasons に理由（消せた分は rv2_removed に書く）', r23.rc === 2 && r23.rc_reasons.length === 2 && r23.rc_reasons[0] === 'rejected:1'
      && r23.rc_reasons[1].startsWith('rv2_remove_failed:rv2-transcript.txt:') && !r23.rc_reasons[1].endsWith(':ENOENT') && !!r23.error
      && !fs.existsSync(rv2gOf('w23')) && JSON.stringify(r23.outputs) === JSON.stringify({ rv2_removed: [rv2gOf('w23')] }), r23.rc_reasons.join() + ' ' + JSON.stringify(r23.outputs));
    const w24 = withOld('w24');
    fs.unlinkSync(rv2tOf('w24'));
    fs.mkdirSync(rv2tOf('w24'));
    const r24 = runApply({ file: w24, fixes: pa, take: '9' }, { runScript: stub(0) });
    t('rv2-removed: --transcript が無い回に消せなければ xl-check まで回して rc 2（rv2-target.txt は書き、rv2_removed は付けない）', r24.rc === 2 && r24.rc_reasons.length === 1
      && r24.rc_reasons[0].startsWith('rv2_remove_failed:rv2-transcript.txt:') && !!r24.error && textOf(rv2gOf('w24')) !== OLD_G && textOf(rv2gOf('w24')).includes('== キャッチコピー')
      && r24.xl_check.rc === 0 && !('rv2_removed' in r24.outputs), r24.rc_reasons.join() + ' ' + JSON.stringify(r24.outputs));

    // merge
    const m = mergeText(all);
    const mp = path.join(dir, 'merged.txt');
    fs.writeFileSync(mp, m.text);
    const ml = loadFixes(mp).fixes;
    const one = ml.filter((x) => x.before === 'ここを直します。');
    t('merge: 同じ直す前は1つ', m.merged_groups === 2 && ml.length === 13 && one.length === 1, m);
    t('merge: 出どころと記号を併記', one[0] && one[0].origin.startsWith('rv1-a, rv1-b') && one[0].mark_raw === '(a)・h' && one[0].basis.includes('[rv1-b]'), one[0]);
    t('merge: 直した後の違いを残す', one[0] && one[0].after_raw === 'ここを直しました。' && one[0].origin.includes('rv1-b の直した後: ここを直しました！'));
    t('merge: 根拠が空の行は空のまま', (ml.find((x) => x.before === '最初の段落です。' && x.sec.key === 'longA') || {}).basis === '');

    // target
    const quiet = { stdout: () => {}, stderr: () => {} };
    const POSTS_2_8 = [2, 3, 4, 5, 6, 7, 8].flatMap((n) => ['## 投稿' + n + '｜型' + n, '', '**テーマ**: t', '', '```', '投稿' + n + 'の本文です。', '```', '']);
    const FULL = FIXTURE.replace('---\n\n## 投稿9｜要約型', POSTS_2_8.join('\n') + '\n---\n\n## 投稿9｜要約型');
    // 賛否・問いかけ短文の節（# 投稿文（長文）の後・# タイトル の前）
    const DEB_TYPES = ['言い切り型', '二択型', '経験を聞く型', '突っ込み待ち型', '一言募集型'];
    const DEB_SEC = ['# ' + DEBATE_NAME, ''].concat(DEB_TYPES.flatMap((ty, i) => ['## 問い' + (i + 1) + '｜' + ty, '', '```', '問い' + (i + 1) + 'の一行目です。', '問い' + (i + 1) + 'の二行目ですか？', '```', ''])).join('\n') + '\n';
    const FULLD = FULL.replace('# タイトル\n', DEB_SEC + '# タイトル\n');
    const btd = buildTarget(FULLD, false, false);
    const posd = ['== 長文A ', '== 投稿1｜', '== 投稿9｜', '== 問い1｜言い切り型 ', '== 問い2｜二択型 ', '== 問い3｜', '== 問い4｜', '== 問い5｜一言募集型 '].map((s) => btd.text.indexOf(s));
    const fdl = FULLD.split('\n');
    const tdl = btd.text.split('\n');
    const lineOkD = btd.sections.every((s) => { const at = tdl.indexOf(tdl.find((l) => l.startsWith('== ' + s.name + ' ' + s.start + '〜' + s.end + '行'))); return at >= 0 && fdl.slice(s.start - 1, s.end).every((l, j) => tdl[at + 1 + j] === l); });
    t('target: 賛否の節があれば投稿9の後に問い1〜5 を続け、1行目に「・問い1〜5」を足す（行番号は作業ファイルの行・本文は1字も変えない）',
      FULLD !== FULL && !btd.missing.length && btd.sections.length === 15 && posd.every((p, i) => p >= 0 && (i === 0 || p > posd[i - 1])) && lineOkD
      && btd.text.startsWith(TARGET_HEAD + '長文A・投稿1〜9・問い1〜5。'), JSON.stringify({ posd, missing: btd.missing, n: btd.sections.length }));
    const btdL = buildTarget(FULLD, true, false);
    t('target: --long-only でも賛否の節があれば長文Aの後に問い1〜5', !btdL.missing.length && btdL.sections.map((s) => s.key).join() === 'longA,debate1,debate2,debate3,debate4,debate5'
      && btdL.text.startsWith(TARGET_HEAD + '長文A・問い1〜5。') && !btdL.text.includes('== 投稿'), JSON.stringify(btdL.sections.map((s) => s.key)));
    const tdA = path.join(dir, 'tg-da.txt');
    fs.writeFileSync(tdA, 'まえの中身');
    const noQ4 = FULLD.replace(/## 問い4｜突っ込み待ち型\n\n```\n[^`]*```\n\n/, '');
    t('target: 賛否の節があって問い4が欠けていれば前のファイルを残して 2', noQ4 !== FULLD && runTarget({ file: work('tgd1', noQ4), out: tdA }, quiet) === 2 && fs.readFileSync(tdA, 'utf8') === 'まえの中身');
    const emptyQ2 = FULLD.replace('問い2の一行目です。\n問い2の二行目ですか？\n', '');
    t('target: 賛否の節があって問い2の中身が空なら 2', emptyQ2 !== FULLD && runTarget({ file: work('tgd2', emptyQ2), out: tdA }, quiet) === 2 && fs.readFileSync(tdA, 'utf8') === 'まえの中身');
    t('target: 賛否の節が無いファイル（1.10.0 より前）は前と同じ10節', buildTarget(FULL, false, false).sections.length === 10 && !buildTarget(FULL, false, false).text.includes('問い'));
    // 問いN への指摘は、その問いのフェンスの中だけに当たる
    const dq = parseFixText([HEADER_ROW,
      '問い2｜二択型 2行目 | 問い2の二行目ですか？ | 問い2の二行目はどっち派？ | g | 問い2「問い2の二行目ですか」',
      '問い4 | 問い2の一行目です。 | 何か | g | 根拠',
      '問い1〜5 | 一行目です。 | 何か | g | 根拠'].join('\n'), 'rv-d.txt');
    dq.fixes.forEach((fx, i) => { fx.no = i + 1; Object.assign(fx, normalizeFix(fx)); });
    const dplan = planFixes(FULLD, dq.fixes);
    const dl = layout(dplan.newText);
    const dr2 = regionOf(dl, 'debate2');
    t('当てる: 問い2 への指摘は ## 問い2 のフェンスの中だけを直す（ほかの節は1字も変えない）', dplan.accepted.map((a) => a.fx.no).join() === '1' && !dr2.error
      && regionText(dl, dr2) === '問い2の一行目です。\n問い2の二行目はどっち派？' && dplan.newText.replace('問い2の二行目はどっち派？', '問い2の二行目ですか？') === FULLD, JSON.stringify(dplan.rejected));
    t('当てる: 問い4 の中に無い文は not_found・問い1〜5 は multi_section', JSON.stringify(dplan.rejected.map((r) => r.no + ':' + r.reason)) === '["2:not_found","3:multi_section"]', JSON.stringify(dplan.rejected));
    t('当てる: 賛否の節が無いファイルへの問いN は section_missing', planFixes(FULL, [dq.fixes[0]]).rejected.map((r) => r.reason).join() === 'section_missing');
    t('format-blocks の変えた節: 問いN の違いも名前で返す', JSON.stringify(changedSections(FULLD, dplan.newText)) === '["問い2"]', JSON.stringify(changedSections(FULLD, dplan.newText)));
    t('引用: 問いの本文は投稿の本文として当たる', verifyQuotes(FULLD, dq.fixes.slice(0, 1), []).summary.verified === 1, JSON.stringify(verifyQuotes(FULLD, dq.fixes.slice(0, 1), []).unverified));
    const bt = buildTarget(FULL, false, false);
    const pos = ['== 長文A ', '== 投稿1｜', '== 投稿2｜', '== 投稿3｜', '== 投稿4｜', '== 投稿5｜', '== 投稿6｜', '== 投稿7｜', '== 投稿8｜', '== 投稿9｜'].map((s) => bt.text.indexOf(s));
    t('target: 長文A・投稿1〜9 をこの順に', FULL !== FIXTURE && !bt.missing.length && pos.every((p, i) => p >= 0 && (i === 0 || p > pos[i - 1])), JSON.stringify({ pos, missing: bt.missing }));
    const fl = FULL.split('\n');
    const tl = bt.text.split('\n');
    const lineOk = bt.sections.every((s) => { const at = tl.indexOf(tl.find((l) => l.startsWith('== ' + s.name + ' ' + s.start + '〜' + s.end + '行'))); return at >= 0 && fl.slice(s.start - 1, s.end).every((l, j) => tl[at + 1 + j] === l); });
    const aStart = fl.indexOf('# テストのタイトル') + 1;
    const aEnd = fl.indexOf('最後の行です。') + 1;
    t('target: 行番号は作業ファイルの行で、本文は1字も変えない', lineOk && bt.sections.length === 10 && aStart > 1 && bt.sections[0].start === aStart && bt.sections[0].end === aEnd, JSON.stringify(bt.sections[0]));
    const ta = path.join(dir, 'tg-a.txt');
    t('target: 投稿2〜8が無ければ書かずに 2', runTarget({ file: work('tg1', FIXTURE), out: ta }, quiet) === 2 && !fs.existsSync(ta));
    const fx0 = FIXTURE.split('\n');
    const head0 = '== 長文A ' + (fx0.indexOf('# テストのタイトル') + 1) + '〜' + (fx0.indexOf('最後の行です。') + 1) + '行 ==';
    t('target: --long-only は長文Aだけ', runTarget({ file: work('tg2', FIXTURE), out: ta, 'long-only': true }, quiet) === 0 && fs.readFileSync(ta, 'utf8').includes(head0) && !fs.readFileSync(ta, 'utf8').includes('== 投稿'), head0);
    const empty9 = FULL.replace('投稿9の本文です。\n最初の段落の話です。\n', '');
    fs.writeFileSync(ta, 'まえの中身');
    t('target: 中身が空の節があれば前のファイルを残して 2', empty9 !== FULL && runTarget({ file: work('tg3', empty9), out: ta }, quiet) === 2 && fs.readFileSync(ta, 'utf8') === 'まえの中身');
    const tto = path.join(dir, 'tg-tr.txt');
    t('target: --transcript だけでは 2', runTarget({ file: work('tg4', FULL), out: ta, transcript: tr }, quiet) === 2 && fs.readFileSync(ta, 'utf8') === 'まえの中身' && !fs.existsSync(tto));
    t('target: --zero-round だけ（文字起こし無し）では 2', runTarget({ file: work('tg6', FULL), out: ta, 'zero-round': true }, quiet) === 2 && fs.readFileSync(ta, 'utf8') === 'まえの中身');
    const wf = work('tg7', FULL);
    t('target: --out が作業ファイルそのものなら 2 で作業ファイルは元のまま', runTarget({ file: wf, out: wf }, quiet) === 2 && fs.readFileSync(wf, 'utf8') === FULL);
    const tb = path.join(dir, 'tg-b.txt');
    t('target: 写しの先のフォルダが無ければ何も書かずに 2', runTarget({ file: work('tg8', FULL), out: tb, transcript: tr, 'transcript-out': path.join(dir, 'nope', 'x.txt'), 'zero-round': true }, quiet) === 2 && !fs.existsSync(tb));
    t('target: 全文の回は buildTarget のとおりに書く', runTarget({ file: work('tg9', FULL), out: tb }, quiet) === 0 && fs.readFileSync(tb, 'utf8') === bt.text && bt.text.startsWith(TARGET_HEAD + '長文A・投稿1〜9。'));
    const zr = runTarget({ file: work('tg5', FULL), out: ta, transcript: tr, 'transcript-out': tto, 'zero-round': true }, quiet);
    const zt = fs.readFileSync(ta, 'utf8');
    t('target: 0件の回は見出しを替え、文字起こしを1字も変えずに写す', zr === 0 && zt.startsWith(ZERO_ROUND_HEAD + '（長文A・投稿1〜9）。')
      && zt.split('\n').slice(1).join('\n') === bt.text.split('\n').slice(1).join('\n') && fs.readFileSync(tto).equals(fs.readFileSync(tr)), zt.split('\n')[0]);
    // target の控え（.src.json）
    const readCtl = (p) => { try { return JSON.parse(fs.readFileSync(targetControlPath(p), 'utf8')); } catch (_) { return null; } };
    const cb = readCtl(tb);
    const wf9 = path.join(dir, 'tg9', 'work.md');
    t('target: 控え（.src.json）を書き、file と sha256 が作業ファイルに合う', !!cb && cb.tool === 'apply-review target' && cb.file === path.resolve(wf9)
      && cb.file_sha256 === sha256(fs.readFileSync(wf9)) && cb.transcript === null && cb.transcript_sha256 === null && typeof cb.written_at === 'string', cb);
    const ca = readCtl(ta);
    const ct = readCtl(tto);
    t('target: --transcript-out の写しにも同じ控えを書き、文字起こしの sha256 が合う', !!ca && !!ct && JSON.stringify(ca) === JSON.stringify(ct)
      && ca.file === path.resolve(path.join(dir, 'tg5', 'work.md')) && ca.file_sha256 === sha256(fs.readFileSync(path.join(dir, 'tg5', 'work.md')))
      && ca.transcript === path.resolve(tr) && ca.transcript_sha256 === sha256(fs.readFileSync(tr)), { ca, ct });
    const tc = path.join(dir, 'tg-c.txt');
    fs.writeFileSync(tc, 'まえの中身');
    fs.mkdirSync(targetControlPath(tc)); // 控えの置き先をフォルダにして、書けなくする
    t('target: 控えを書けなければ本体を書く前へ戻して 2', runTarget({ file: work('tg10', FULL), out: tc }, quiet) === 2 && fs.readFileSync(tc, 'utf8') === 'まえの中身');
    const td = path.join(dir, 'tg-d.txt');
    const tdt = path.join(dir, 'tg-dtr.txt');
    fs.mkdirSync(targetControlPath(tdt));
    t('target: 写しの控えを書けなければ、本体・写し・先に書いた控えを消して 2', runTarget({ file: work('tg11', FULL), out: td, transcript: tr, 'transcript-out': tdt, 'zero-round': true }, quiet) === 2
      && !fs.existsSync(td) && !fs.existsSync(tdt) && !fs.existsSync(targetControlPath(td)));
    t('target: 引数（--out が無い・.md）', parseArgs(['target', '--file', 'x']).errors.includes('--out が無い') && parseArgs(['target', '--file', 'x', '--out', 'rv-target.md']).errors.some((e) => e.includes('.md')));

    // list --transcript
    const lw = work('l1', FIXTURE);
    const lj0 = path.join(dir, 'l1', 'list0.json');
    const lj1 = path.join(dir, 'l1', 'list1.json');
    const lj2 = path.join(dir, 'l1', 'list2.json');
    const lrc0 = runList({ fixes: pa + ',' + pb, file: lw, out: lj0 }, quiet);
    const L0 = JSON.parse(fs.readFileSync(lj0, 'utf8'));
    t('list: --transcript が無ければ list.json は前と同じ形', lrc0 === 0 && JSON.stringify(Object.keys(L0)) === '["tool","measured_at","files","count","rows"]' && L0.rows.length === 15 && L0.rows.every((r) => !('unverified_quotes' in r)), JSON.stringify(Object.keys(L0)));
    const lrc1 = runList({ fixes: pa + ',' + pb, file: lw, transcript: tr, out: lj1 }, quiet);
    const L1 = JSON.parse(fs.readFileSync(lj1, 'utf8'));
    t('list: --transcript で各番号に unverified_quotes、上に unverified_count', lrc1 === 0 && JSON.stringify(Object.keys(L1)) === '["tool","measured_at","files","count","unverified_count","rows"]' && L1.unverified_count === 1
      && L1.rows.every((r) => Array.isArray(r.unverified_quotes)) && L1.rows.filter((r) => r.unverified_quotes.length).map((r) => r.no).join() === '12', JSON.stringify(L1.rows.map((r) => r.unverified_quotes)));
    t('list: unverified_quotes は apply と同じ中身（loose_match などの名前も同じ）', JSON.stringify(L1.rows[11].unverified_quotes) === JSON.stringify(r1.unverified_quotes) && 'loose_match' in L1.rows[11].unverified_quotes[0], JSON.stringify(L1.rows[11].unverified_quotes));
    const noUv = (rows) => JSON.stringify(rows.map((r) => { const c = { ...r }; delete c.unverified_quotes; return c; }));
    t('list: unverified_quotes のほかは --transcript 無しと同じ', noUv(L1.rows) === noUv(L0.rows) && JSON.stringify(L1.files) === JSON.stringify(L0.files) && L1.count === L0.count);
    t('list: --transcript だけ（--file 無し）は書かずに 2', runList({ fixes: pa, transcript: tr, out: lj2 }, quiet) === 2 && !fs.existsSync(lj2));
    t('list: 文字起こしが読めなければ書かずに 2', runList({ fixes: pa, file: lw, transcript: path.join(dir, 'none.txt'), out: lj2 }, quiet) === 2 && !fs.existsSync(lj2));

    // quotes
    const qdir = (name, files) => { const d = path.join(dir, name); fs.mkdirSync(d); for (const [n, body] of Object.entries(files)) fs.writeFileSync(path.join(d, n), body); return d; };
    const qj = (d, n = 'quotes.json') => JSON.parse(fs.readFileSync(path.join(d, n), 'utf8'));
    const PHRASES = ['直しますと話しました | 0:00付近', '「最後の行ですって」 | 0:03', '話していない言い回し | 1:00', '', '一行目のこと／最後の行です | 10:03', '一行目のこと／話していない | 10:03', '# メモ', ''].join('\n');
    const SCENES = ['場面の要約 | 0:000 秒ここを 直しますと話しました。', '場面2 | 「一行目の…ことです」', '列の無い行', ''].join('\r\n');
    const STEPS = ['一歩 | 最後の行ですって言いました。', '一歩2 | 最後の行でした', '一歩3 | 最後の行です、って言いました', ''].join('\n');
    const NOTSPOKEN = '話していない数字 | 照らさない\n';
    const QFILES = { 'transcript.txt': FIXTURE_TRANSCRIPT.join('\n'), 'phrases.txt': PHRASES, 'scenes.txt': SCENES, 'steps.txt': STEPS, 'notspoken.txt': NOTSPOKEN };
    const q1 = qdir('q1', QFILES);
    const qrc1 = runQuotes({ work: q1, out: path.join(q1, 'quotes.json') }, quiet);
    const Q1 = qj(q1);
    const um = Q1.unmatched.map((u) => u.file.replace('.txt', '') + ':' + u.line + ':' + u.reason + (u.quotes.length ? ':' + u.quotes.map((x) => x.loose_match).join('/') : '')).join(',');
    t('quotes: 当たらない行だけを返し rc=1', qrc1 === 1 && Q1.rc === 1
      && um === 'phrases:3:not_in_transcript:false,phrases:6:not_in_transcript:false,scenes:3:no_column,steps:2:not_in_transcript:false,steps:3:not_in_transcript:true', um);
    t('quotes: 照らした行の数（空行・# の行は数えない。notspoken.txt は照らさない）', Q1.checked_lines === 11 && Q1.unmatched_count === 5 && Q1.files.map((x) => x.name + ':' + x.lines).join() === 'phrases.txt:5,scenes.txt:3,steps.txt:3', JSON.stringify(Q1.files));
    t('quotes: 「／」で分けた引用は1つでも無ければ当たらない', Q1.unmatched[1].quotes.length === 1 && Q1.unmatched[1].quotes[0].quote === '話していない', JSON.stringify(Q1.unmatched[1]));
    t('quotes: --drop 無しは控えを変えない', fs.readFileSync(path.join(q1, 'phrases.txt'), 'utf8') === PHRASES && fs.readFileSync(path.join(q1, 'scenes.txt'), 'utf8') === SCENES && fs.readFileSync(path.join(q1, 'steps.txt'), 'utf8') === STEPS);
    const trS = normalizeWithMap(FIXTURE_TRANSCRIPT, true).s;
    const cl = checkControlLines('- 直しますと話しました | 0:00\n| 最後の行です | 0:03 |\n|---|---|\n', 1, trS, loose(trS));
    t('quotes: 頭の「- 」と表の行の | は外して照らし、区切り行は飛ばす', cl.rows.length === 2 && cl.rows.every((r) => r.ok), JSON.stringify(cl.rows));
    const q2 = qdir('q2', QFILES);
    const qrc2 = runQuotes({ work: q2, out: path.join(q2, 'quotes.json'), drop: true }, quiet);
    const Q2 = qj(q2);
    t('quotes: --drop で当たらない行を外し rc=0（改行・残す行はそのまま）', qrc2 === 0 && Q2.rc === 0
      && fs.readFileSync(path.join(q2, 'phrases.txt'), 'utf8') === ['直しますと話しました | 0:00付近', '「最後の行ですって」 | 0:03', '', '一行目のこと／最後の行です | 10:03', '# メモ', ''].join('\n')
      && fs.readFileSync(path.join(q2, 'scenes.txt'), 'utf8') === ['場面の要約 | 0:000 秒ここを 直しますと話しました。', '場面2 | 「一行目の…ことです」', ''].join('\r\n')
      && fs.readFileSync(path.join(q2, 'steps.txt'), 'utf8') === ['一歩 | 最後の行ですって言いました。', ''].join('\n')
      && fs.readFileSync(path.join(q2, 'notspoken.txt'), 'utf8') === NOTSPOKEN);
    t('quotes: --drop で外した元の行は quotes.json に残る', Q2.unmatched.length === 5 && Q2.unmatched.every((u) => u.dropped === true) && Q2.unmatched[0].text === '話していない言い回し | 1:00'
      && Q2.files.every((x) => x.dropped === (x.unmatched > 0)), JSON.stringify(Q2.unmatched.map((u) => u.text)));
    const qrc2b = runQuotes({ work: q2, out: path.join(q2, 'quotes2.json') }, quiet);
    t('quotes: 外した後に回し直すと rc=0', qrc2b === 0 && qj(q2, 'quotes2.json').unmatched_count === 0 && qj(q2, 'quotes2.json').checked_lines === 6, qrc2b);
    const q3 = qdir('q3', { ...QFILES, 'transcript.txt': '\n' });
    t('quotes: 文字起こしが空なら照らさず rc=0（--drop でも控えは変えない）', runQuotes({ work: q3, out: path.join(q3, 'quotes.json'), drop: true }, quiet) === 0
      && qj(q3).skipped === 'transcript_empty' && fs.readFileSync(path.join(q3, 'phrases.txt'), 'utf8') === PHRASES);
    const q4f = { ...QFILES };
    delete q4f['steps.txt'];
    const q4 = qdir('q4', q4f);
    t('quotes: 控えが読めなければ rc=2 で控えは変えない', runQuotes({ work: q4, out: path.join(q4, 'quotes.json'), drop: true }, quiet) === 2 && qj(q4).rc === 2 && !!qj(q4).error
      && fs.readFileSync(path.join(q4, 'phrases.txt'), 'utf8') === PHRASES);
    t('quotes: 引数（--work が無い・知らない引数）', parseArgs(['quotes', '--out', 'q.json']).errors.includes('--work が無い') && parseArgs(['quotes', '--work', 'w', '--out', 'q.json', '--dry-run']).errors.length === 1);
  } catch (e) {
    t('例外', false, String(e && e.stack || e));
  } finally {
    try { fs.rmSync(dir, { recursive: true, force: true }); } catch (_) { /* 消せなくても結果は変えない */ }
  }
  const failed = results.filter((r) => !r.ok);
  const rc = failed.length ? 1 : 0;
  if (f.out) writeAtomic(path.resolve(f.out), JSON.stringify({ tool: 'apply-review selftest', measured_at: nowJst(), rc, passed: results.length - failed.length, total: results.length, failed }, null, 2) + '\n');
  process.stdout.write('selftest: ' + (results.length - failed.length) + '/' + results.length + ' 通過' + (failed.length ? '（落ちた: ' + failed.map((x) => x.name).join(' / ') + '）' : '') + '\n');
  return rc;
}

// ---------------------------------------------------------------- 入口

function main(argv) {
  const a = parseArgs(argv);
  if (a.errors.length) {
    process.stderr.write(a.errors.join('\n') + '\n' + USAGE + '\n');
    if (a.sub === 'apply' && a.flags.out && !/\.md$/i.test(a.flags.out)) {
      try { writeAtomic(path.resolve(a.flags.out), JSON.stringify({ tool: 'apply-review', rc: 2, rc_reasons: ['bad_args'], errors: a.errors }, null, 2) + '\n'); } catch (_) { /* rc は 2 のまま */ }
    }
    return 2;
  }
  if (a.sub === 'list') return runList(a.flags);
  if (a.sub === 'merge') return runMerge(a.flags);
  if (a.sub === 'target') return runTarget(a.flags);
  if (a.sub === 'quotes') return runQuotes(a.flags);
  if (a.sub === 'selftest') return selftest(a.flags);
  const r = runApply(a.flags);
  process.stdout.write(JSON.stringify({
    rc: r.rc, rc_reasons: r.rc_reasons, applied: r.applied.map((x) => x.no), rejected: r.rejected.map((x) => x.no + ':' + x.reason),
    unverified_quotes: r.unverified_quotes ? r.unverified_quotes.length : null, xl_check: r.xl_check && r.xl_check.rc !== undefined ? r.xl_check.rc : r.xl_check, out: a.flags.out || null,
  }) + '\n');
  return r.rc;
}

if (require.main === module) {
  try { process.exitCode = main(process.argv.slice(2)); } catch (e) {
    process.stderr.write('apply-review: ' + (e && e.stack || e) + '\n');
    process.exitCode = 2;
  }
}

module.exports = {
  parseFixText, resolveSection, marksOf, planFixes, verifyQuotes, mergeText, layout, regionOf,
  buildTarget, runTarget, runList, runQuotes, checkControlLines, splitQuoteCell, refreshBriefVarsRv,
  targetControlPath, targetControl, TARGET_CONTROL_EXT,
};
