#!/usr/bin/env node
/**
 * format-blocks.js — 改行と塊（段落）を決定論的に整える
 *
 * 目的:
 *   生成直後の投稿文は、1文ごとに改行し、その1行ずつを別の塊にした形に潰れがちで、読み手には縦に細長い箇条書きに見える。
 *   skills/run-x-longpost-create/references/writing-guidelines.md §7 と references/style-genome.md L1（プラグイン直下）が求める
 *   「1文につき1回以上改行」かつ「関連する2-3文は同じ塊にまとめる」形へ機械的に寄せる。
 *
 * やること:
 *   1. 短文ブロック: 1行に句点が2つ以上ある行を句点の直後で分割する（1行に2文を詰めない）
 *   2. 長文Bパターン: 長文Aパターンから決定論的に再生成する
 *      - `# タイトル` → プレーンなタイトル行（【】なし）
 *      - `## 見出し` → `【見出し】`
 *      - 本文 → 文の終わり（「。」と、括弧の外で文を閉じる「？」「！」）で文に割り、読点の切れ目で --max-width 以下の塊に詰める
 *      分割点は必ず「、」「。」か、文を閉じる「？」「！」の直後なので、文節の途中では切れない
 *      （「？」「！」は、括弧の中・直後に閉じ括弧が続くとき・直後に文末の記号が続くときは割らない。
 *       括弧の中かどうかは前の行から持ち越して数え、空行・`【…】` だけの行・タイトルの後で 0 に戻す）
 *      文の切れ目は lib/text-rules.js の scanSentenceBreaks が正本で、validate-headings.js の F5 も同じ切れ目で数える
 *      （深さを持ち越す点・0 に戻す点も同じ lib/text-rules.js の stepSentenceLine で決める）
 *   3. 整形後のメトリクス（塊数 / 塊あたり行数 / 1行平均字数 / 1行2文以上の件数）を出力
 *
 * 長文Bを長文Aから生成することで、A/Bの本文と見出しの一致が構造的に保証される
 * （手作業のミラーリングによるズレが起きない）。長文Aは触らない。
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file <成果物の絶対パス>
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file <path> --check        # 書き換えず測定のみ
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file <path> --max-width 28 # B の1行上限（既定28）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file <path> --out <path>   # 結果をファイルへ書く
 *
 * 終了コード: 0=成功 / 1=引数不正・対象セクション不在・閉じていない区切り線がある（書き換えない）
 */
const fs = require('fs');
const { fenceBlocks, opt: libOpt, aHeadingOf, toBHeading, isBHeadingLine, blockMetrics } = require('./style-profile-lib');
const { splitSentences, stepSentenceLine } = require('./lib/text-rules.js');

const args = process.argv.slice(2);
const opt = (name, def) => libOpt(args, name, def);
const has = (name) => args.includes('--' + name);

const file = opt('file');
const outPath = opt('out');
const MAXW = parseInt(opt('max-width', '28'), 10);
const CHECK = has('check');

if (!file) {
  console.error('usage: node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file <path> [--check] [--max-width 28] [--out <path>]');
  process.exit(1);
}
if (!fs.existsSync(file)) {
  console.error('file not found: ' + file);
  process.exit(1);
}

const SHORT_SEC = '# 投稿文（短文）';
const LONG_SEC = '# 投稿文（長文）';
const A_MARK = '## Aパターン（文脈改行型）';
const B_MARK = '## Bパターン（短文改行型）';

let text = fs.readFileSync(file, 'utf8');
const before = text.length;

// 閉じていない区切り線が1つでもあれば（長文A・長文B・短文のどれでも）、--check でも書き換えでも止める。
// 判定は fenceBlocks の unclosed だけ（check-recent-style.js の G4 と同じ）。出すのは最初の1つ:
// 1つ閉じ忘れると後ろの開きと閉じが1つずつずれ、本当の閉じ忘れは出した行より前にあることがある
// 当たらない閉じ忘れもある（長文Bで後ろに区切り線が1本も無い形は --check を通り、書き換えは B_MARK の節不在で止まる。
// 正本は skills/run-x-longpost-create/references/heading-structure-rules.md §3.3）
const unclosed = fenceBlocks(text).find((b) => b.unclosed);
if (unclosed) {
  console.error(`区切り線の開きと閉じが合わない（${unclosed.open + 1}行目で気づいた。閉じ忘れはこの行より前にあることがある）。書き換えずに止めた: ${file}`);
  process.exit(1);
}

// --- 長文Bの生成 -----------------------------------------------------------
/**
 * 1行を splitSentences で文に割り、「、」の切れ目で MAXW 以下の塊に詰める。
 * 文の切れ目は lib/text-rules.js の scanSentenceBreaks だけが決める（validate-headings.js の F5 と同じ切れ目。
 * ここに別の判定を書かない）。startDepth は行頭での括弧の深さ（前の行で開いた括弧の中から始まる行は 1 以上）。
 */
function breakLine(line, startDepth) {
  const outLines = [];
  for (const sent of splitSentences(line, startDepth)) {
    let cur = '';
    for (const seg of sent.split(/(?<=、)/).filter(Boolean)) {
      if (cur && (cur + seg).length > MAXW) { outLines.push(cur); cur = seg; }
      else cur += seg;
    }
    if (cur) outLines.push(cur);
  }
  return outLines;
}

/**
 * 見出しの判定は style-profile-lib.js の aHeadingOf / toBHeading（verify の L6・validate-headings の F6 と同じ）。
 *
 * 括弧の深さは A の行をまたいで持ち越す（A の1文が「？」「！」を含む括弧の途中で改行されていると、
 * 次の行の頭は括弧の中にいる。行ごとに 0 から数えると、その「？」「！」で B を割り、測る側の F5 と食い違う）。
 * 次の行へ渡す深さは、作った B の行を F5 と同じ並びで lib/text-rules.js の stepSentenceLine に通して決める:
 *   B の最初の空でない行（タイトル）は数えず、その次の行を深さ 0 から始める（validate-headings.js の extractBBodyLines と同じ点）
 *   空行・`【…】` だけの行（isBHeadingLine）で 0 に戻す
 */
function buildB(a) {
  const out = [];
  let depth = 0;
  let titleSeen = false;
  for (const l of a.split('\n')) {
    let lines;
    if (l === '') lines = [''];
    else {
      const h = aHeadingOf(l);
      if (h && h.level === 1) lines = [h.text];                 // タイトル行はプレーン
      else if (h && h.level === 2) lines = [toBHeading(h.text)]; // 見出し2は【】
      else lines = breakLine(l, depth);
    }
    for (const bl of lines) {
      if (!titleSeen) {
        if (bl.trim() !== '') titleSeen = true;
        continue;
      }
      depth = stepSentenceLine(bl, depth, isBHeadingLine).depth;
    }
    out.push(...lines);
  }
  return out.join('\n');
}

// --- 短文の分割 ------------------------------------------------------------
/** 1行に句点が2つ以上ある行を句点の直後で分割。箇条書き・対比行は触らない */
function splitShort(block) {
  return block.split('\n').flatMap((l) => {
    if (/^[・①②③④⑤「【-]/.test(l)) return [l];
    if ((l.match(/。/g) || []).length < 2) return [l];
    return l.split(/(?<=。)/).filter(Boolean);
  }).join('\n');
}

// --- 本体 ------------------------------------------------------------------
/**
 * marker 以降の最初のフェンスブロック。フェンスの取り出しはすべて style-profile-lib.js の
 * fenceBlocks（行単位）を通す。
 *
 * 正規表現 /```\n([\s\S]*?)\n```/ を使ってはいけない。空フェンス（``` の直後に ```）に
 * 一致しないため、まだ中身が無い長文Bを探したときに後続の ```json（Excalidraw Data）を
 * 掴み、そこから先を丸ごと置換してファイル後半（タイトル・キャッチコピー・メモ・
 * 文字起こし）を消す。2026-10-04 に実際に起こした事故。
 *
 * 言語付きフェンス（```json 等）が先に現れた場合・閉じていない場合は null を返す（fail-closed）。
 * 閉じ忘れたフェンスには fenceBlocks が unclosed: true を付ける（形は fenceBlocks のコメントの (a)(b)）。
 * 長文Bの閉じ忘れは後ろの ```json の閉じまでが1ブロックになり、そのまま長文Bを置き換えるとファイル後半を消す
 * （25299字→9975字になった）。長文Aの閉じ忘れは `## Bパターン（短文改行型）` を飲み込んで長文Bの開きで閉じたと
 * 読まれ、そのまま進むとその行が【…】の見出しとして長文Bに入る。どちらもその印で null にする。
 * ファイル全体の unclosed は先に止めている（本体の手前）。ここでも見るのは、marker から切り出してから fenceBlocks を
 * 通すため、marker が前の塊に飲み込まれた形ではファイル全体と開き・閉じの組み方が変わりうるから（止める側にだけ倒れる）。
 */
const firstBlockAfter = (marker) => {
  const i = text.indexOf(marker);
  if (i < 0) return null;
  const lines = text.slice(i).split('\n');
  const b = fenceBlocks(text.slice(i))[0];
  if (!b || b.kind || b.unclosed) return null;
  return {
    abs: i + lines.slice(0, b.open).reduce((s, l) => s + l.length + 1, 0),
    raw: lines.slice(b.open, b.close + 1).join('\n'),
    body: b.body,
  };
};

const aBlk = firstBlockAfter(A_MARK);
if (!aBlk) {
  console.error('section not found（見出しが無い・最初のフェンスが言語付き・閉じていない）: ' + A_MARK);
  process.exit(1);
}
const A = aBlk.body;
const B = buildB(A);

if (!CHECK) {
  // 短文セクション（長文セクションの手前まで）
  const si = text.indexOf(SHORT_SEC);
  const sj = text.indexOf(LONG_SEC);
  // ブロックごとに行の範囲を確かめ、中身の行だけを置き換える（後ろから。前のブロックの行番号をずらさない）
  if (si >= 0 && sj > si) {
    const secLines = text.slice(si, sj).split('\n');
    for (const b of fenceBlocks(text.slice(si, sj)).filter((x) => !x.kind).reverse()) {
      const nb = splitShort(b.body);
      if (nb !== b.body) secLines.splice(b.open + 1, b.close - b.open - 1, ...nb.split('\n'));
    }
    text = text.slice(0, si) + secLines.join('\n') + text.slice(sj);
  }
  // 長文Bを差し替え
  const bBlk = firstBlockAfter(B_MARK);
  if (!bBlk) {
    console.error('section not found（見出しが無い・最初のフェンスが言語付き・閉じていない）: ' + B_MARK);
    process.exit(1);
  }
  text = text.slice(0, bBlk.abs) + '```\n' + B + '\n```' + text.slice(bBlk.abs + bBlk.raw.length);
  fs.writeFileSync(file, text);
}

// --- メトリクス ------------------------------------------------------------
/** 測り方は style-profile-lib.js の blockMetrics（verify-longpost.js の BR 判定と同じ。長文Bは先頭のタイトル行を1行2文以上に数えない） */
function stat(label, s, opts) {
  const m = blockMetrics(s, opts);
  if (!m.lines) return `${label}: (対象なし)`;
  return `${label}: 塊数=${m.paras} 塊あたり行数=${m.perPara.toFixed(1)} `
    + `1行平均=${m.avg.toFixed(1)}字 `
    + `最大=${m.max}字 1行2文以上=${m.multi}`;
}

const t2 = fs.readFileSync(file, 'utf8');
const si2 = t2.indexOf(SHORT_SEC);
const sj2 = t2.indexOf(LONG_SEC);
const shortBodies = si2 >= 0 && sj2 > si2
  ? fenceBlocks(t2.slice(si2, sj2)).filter((b) => !b.kind).map((b) => b.body)
  : [];
const shortBody = shortBodies.join('\n\n');
// 投稿1〜8 は1本ずつ（目安の下の行と比べる。全9本をまとめた「短文」の行には投稿9 も入る）
const perPost = shortBodies.slice(0, 8).map((b) => blockMetrics(b))
  .map((m, i) => `${i + 1}:${m.lines ? m.avg.toFixed(1) : '-'}/${m.max}`).join(' ');

const report = [
  CHECK ? '[check] 書き換えなし' : '[format] 書き換え済み',
  shortBody ? stat('短文', shortBody) : '短文: (セクションなし)',
  ...(perPost ? [`短文 投稿1〜8（投稿番号:1行平均/最大字数）: ${perPost}`] : []),
  stat('長文A', A),
  stat('長文B', B, { skipTitle: true }),
  `ファイル長: ${before} -> ${t2.length}`,
  '',
  '目安（塊あたり行数は、投稿日が測った日以前の新しい30本 2026-09-20〜2026-10-19 の10%点を下へ・90%点を上へ丸めた値。長文Bの下限は verify の BR5 と同じ2.5行。長文Bを詰める1行の最大幅は --max-width 既定28字）',
  '  短文 塊あたり1.5-3.0行 / 長文A 塊あたり2.0-3.0行 / 長文B 塊あたり2.5-4.0行',
  '目安（短文の投稿1〜8 を1本ずつ。verify の BR6・BR7 と同じ値。正本は references/short-post-voice.md §3。投稿9 は見ない）: 1行平均13-20字（目安15-17）/ 最大30字',
  '目安（1行2文以上。上限は verify の BR1・BR2 と同じ値。長文Bは先頭のタイトル行を数えない）: 短文 0-5 / 長文B 0',
].join('\n') + '\n';

if (outPath) fs.writeFileSync(outPath, report);
else console.log(report);
