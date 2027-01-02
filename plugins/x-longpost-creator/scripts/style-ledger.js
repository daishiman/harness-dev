#!/usr/bin/env node
/**
 * style-ledger.js — 本人の手直しの台帳（AIの初校 → 本人が直した文 の対を積む）
 *
 * AI が書き上げた直後の長文A・長文B・短文・題名を「初校」として残し（snapshot）、
 * 後から現在の版と文ごとに比べて、変わった文の対を台帳に足す（collect）。
 * 語尾だけでなく、言い出し・記号・改行・言い換え・削除もそのまま対として残し、
 * 書き手へ渡す対（briefPairs）と、2日以上出た向き（inferredDirections。check の L）を作る。
 *
 * 置き場（取り決め 2-3）:
 *   <出力先>/_style/drafts/<投稿日>.json   AIの初校（.md にしない。出力先がボルトの中だと同期で消えるため）
 *   <出力先>/_style/ledger.json            手直しの台帳
 *   <出力先> は lib/xlp-paths.js の outputDir（${XLP_OUTPUT_DIR}、未設定なら ${XLP_VAULT_ROOT}/05_Project/X）。
 *   決まらないときは推測した場所へ書かず 2 で止める
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js snapshot --file <投稿.md>     いつ・どのファイルで回すかは prompts/x-longpost-output-file.md §4.5.1 手順5「置く」（8投稿だけ作るときは skills/run-x-multipost-create/SKILL.md）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js collect [--file <投稿.md>]    skills/run-x-longpost-create/SKILL.md の Step 1.5（extract が呼ぶ）と、再編集の前
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js import --in <pairs.json>      過去分の取り込み（1回だけ）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js candidates --out <一覧.txt>   2日以上出た向きの一覧（本人が confirmed に上げるか決める材料）
 *   場所を変える: --dir <投稿の置き場> --drafts <初校の置き場> --ledger <台帳.json>
 *   collect は --dir を渡すと、初校と台帳の既定もその場所の _style/ になる。--file だけでは変わらない
 *   （再編集の前に /private/tmp/ の写しで collect --file を回しても、本物の初校と台帳を使うため）。
 *   試すときは --drafts と --ledger を必ず作業場所の側にする
 *   candidates も collect と同じく、--dir を渡すと台帳の既定がその場所の _style/ledger.json になり、本人の声もそこから読む。
 *   --dir が無ければ台帳は既定の出力先の _style/、声は台帳の2つ上（本番の回はこちらで、動きは前と同じ）。
 *   作業用の台帳を試すときは --ledger に作業用、--dir に本物の出力先を渡すと、本番と同じ声の窓で「本人も使う形」を測れる（--ledger は --dir より先に効く）
 *
 * 終了コード: 0 = 成功 / 1 = 対象が無い / 2 = 引数の誤り・出力先が決まらない・ファイルが無い・台帳や初校が壊れている / 3 = 想定外の失敗
 */
const fs = require('fs');
const path = require('path');

// style-profile-lib.js（buildProfile）からも呼ばれるので、lib は使うときに読む（循環 require で中身が空になるのを避ける）
const lib = () => require('./style-profile-lib');
const xlp = require('./lib/xlp-paths');

const DRAFT_SCHEMA = 'x-longpost-style-draft/1';
const LEDGER_SCHEMA = 'x-longpost-style-ledger/1';
const LEDGER_NOTE = '本人の手直しの台帳。AIの初校（_style/drafts/<投稿日>.json）と現在の版を比べて style-ledger.js collect が足す。'
  + '同じ向きが2日以上出たら推定（check の WARN）。FAIL にするのは本人が認めて <出力先>/_style/style-rules-confirmed.json に入れたものだけ。'
  + '違う対は消さずに "ignore": true を付ける（消すと次の collect で戻る）。';
// 出力先は lib/xlp-paths.js の outputDir で、使うときだけ解く。決まらないときは lib の defaultDir が BAD_ARG（2）で止める
const defaultDir = () => lib().defaultDir();
// 同じ対が複数の部分にあるときは、この順で最初の部分に付ける（長文Bと題名は長文Aから作るため）
const PARTS = ['longA', 'title', 'longB', 'short'];

const fail = (code, message) => Object.assign(new Error(message), { code });
const todayJst = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
const stampJst = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 16).replace('T', ' ');
const cps = (s) => [...s];
const len = (s) => cps(s.replace(/\s/g, '')).length;
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const keyOf = (p) => [p.date, p.before, p.after].join('\u0000');
const shown = (s) => (s ? s.replace(/\n/g, '／') : '（なし）');
const stylePaths = (base) => ({ drafts: path.join(xlp.styleDir(base), 'drafts'), ledger: path.join(xlp.styleDir(base), 'ledger.json') });
const dateOfFile = (file) => (path.basename(file).normalize('NFC').match(lib().FILE_RE) || [])[1] || null;
const newestFirst = (x, y) => (x.date !== y.date ? (x.date < y.date ? 1 : -1) : x.id < y.id ? -1 : 1);

/** 一時ファイルに書いてから rename する（書きかけを残さない）。読み返して同じかを確かめる */
function writeJsonAtomic(file, obj) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const body = JSON.stringify(obj, null, 2) + '\n';
  const tmp = `${file}.tmp-${process.pid}`;
  fs.writeFileSync(tmp, body);
  fs.renameSync(tmp, file);
  if (fs.readFileSync(file, 'utf8') !== body) throw fail('WRITE', '書いた内容を読み返せない: ' + file);
}

// ---------------------------------------------------------------- 文の類似度と対応づけ

const PUNCT = /[\s、。，．,.「」『』（）()！？!?⋯…・:：;；"'“”‘’]/g;

function lcs(x, y) {
  const dp = new Array(y.length + 1).fill(0);
  for (let i = 1; i <= x.length; i++) {
    let prev = 0;
    for (let j = 1; j <= y.length; j++) {
      const t = dp[j];
      dp[j] = x[i - 1] === y[j - 1] ? prev + 1 : Math.max(dp[j], dp[j - 1]);
      prev = t;
    }
  }
  return dp[y.length];
}

/** 句読点・かっこ・空白を除いた文字の最長共通部分の割合（0..1）。記号だけが違う文は 1 */
function similarity(a, b) {
  const x = cps(String(a).replace(PUNCT, ''));
  const y = cps(String(b).replace(PUNCT, ''));
  if (!x.length || !y.length) return x.length === y.length ? 1 : 0;
  return (2 * lcs(x, y)) / (x.length + y.length);
}

/**
 * 前後の文の並びを対応づける。同じ文を先に組み、残りを似ている順（同点なら位置が近い順）に min 以上で組む。
 * 組めなかった前の文は after ''（本人が消した）、後の文は before ''（本人が足した）。
 * 戻り値は前の並び順の [{ before, after, score, bi, aj }]（bi / aj は元の位置。無い側は -1）
 */
function alignSentences(beforeList, afterList, { min = 0.6 } = {}) {
  const usedB = new Set();
  const usedA = new Set();
  const out = [];
  const where = new Map();
  afterList.forEach((s, j) => where.set(s, [...(where.get(s) || []), j]));
  beforeList.forEach((s, i) => {
    const q = where.get(s);
    if (!q || !q.length) return;
    const j = q.shift();
    usedB.add(i); usedA.add(j);
    out.push({ before: s, after: s, score: 1, bi: i, aj: j });
  });
  const cand = [];
  beforeList.forEach((b, i) => {
    if (usedB.has(i)) return;
    afterList.forEach((a, j) => {
      if (usedA.has(j)) return;
      const sc = similarity(b, a);
      if (sc >= min) cand.push({ i, j, sc, d: Math.abs(i / beforeList.length - j / afterList.length) });
    });
  });
  cand.sort((x, y) => y.sc - x.sc || x.d - y.d);
  for (const c of cand) {
    if (usedB.has(c.i) || usedA.has(c.j)) continue;
    usedB.add(c.i); usedA.add(c.j);
    out.push({ before: beforeList[c.i], after: afterList[c.j], score: +c.sc.toFixed(3), bi: c.i, aj: c.j });
  }
  beforeList.forEach((s, i) => { if (!usedB.has(i)) out.push({ before: s, after: '', score: 0, bi: i, aj: -1 }); });
  afterList.forEach((s, j) => { if (!usedA.has(j)) out.push({ before: '', after: s, score: 0, bi: -1, aj: j }); });
  // 足した文は、後の並びでの位置を前の並びの長さに引き直して差し込む
  const scale = beforeList.length / Math.max(1, afterList.length);
  const at = (r) => (r.bi >= 0 ? r.bi : r.aj * scale - 0.5);
  return out.sort((x, y) => at(x) - at(y));
}

/**
 * 文ごとに、元の本文での改行を残した形（shape）を添える。text は splitSentences の文（行をつないだもの）。
 * 改行だけを直した手直しを拾うため。元の本文で見つからない文は shape = text
 */
function withShapes(block, sents) {
  let from = 0;
  return sents.map((text) => {
    const re = new RegExp(cps(text).map(esc).join('[^\\S\\n]*(?:\\n[^\\S\\n]*)?'), 'g');
    re.lastIndex = from;
    const m = re.exec(block);
    if (!m) return { text, shape: text };
    from = m.index + m[0].length;
    return { text, shape: m[0].replace(/[^\S\n]*\n[^\S\n]*/g, '\n') };
  });
}

/** 部分ごとの文（短文は投稿ごとの配列）。題名は「- 」の箇条を1件ずつ段落にして文に分ける */
function partItems(parts) {
  const items = (block) => withShapes(block, lib().splitSentences(block));
  const title = (parts.title || '').split('\n').map((l) => l.replace(/^\s*-\s+/, '').trim()).filter(Boolean).join('\n\n');
  return { longA: items(parts.longA || ''), title: items(title), longB: items(parts.longB || ''), short: (parts.shorts || []).map(items) };
}

/** 2つの文の並びの違い。文が同じで改行の位置だけが違うものは、改行を残した形で返す */
function diffItems(before, after) {
  const out = [];
  for (const r of alignSentences(before.map((x) => x.text), after.map((x) => x.text))) {
    if (r.before !== r.after) out.push({ before: r.before, after: r.after });
    else if (before[r.bi].shape !== after[r.aj].shape) out.push({ before: before[r.bi].shape, after: after[r.aj].shape });
  }
  return out;
}

/**
 * 初校と現在の版の、部分ごとの違い。
 * 現在の版で部分が丸ごと空なのは、ファイルが壊れているか書きかけ（毎時の同期）なので、全文を「消した」にせず skipped に入れる
 */
function diffParts(draft, current) {
  const b = partItems(draft);
  const a = partItems(current);
  const pairs = [];
  const skipped = [];
  for (const part of PARTS) {
    // 短文は投稿の数が同じなら投稿ごと、違えば（投稿を消した・足した）まとめて比べる
    const lists = part !== 'short' ? [[b[part], a[part]]]
      : b.short.length === a.short.length ? b.short.map((x, i) => [x, a.short[i]]) : [[b.short.flat(), a.short.flat()]];
    if (lists.some(([x]) => x.length) && lists.every(([, y]) => !y.length)) { skipped.push(part); continue; }
    for (const [x, y] of lists) for (const d of diffItems(x, y)) pairs.push({ part, ...d });
  }
  return { pairs, skipped };
}

// ---------------------------------------------------------------- 対の種類（kind）と向き（direction）

// 数字（単位・範囲つき）と場所の語。これだけが変わった対は事実の訂正（kind: fact。文体の対から外す。取り決め 0 の Q6）
const UNIT = '万円|億円|千円|万人|時間|日間|週間|か月|ヶ月|ケ月|カ月|円|万|億|千|分|秒|日|週|月|年|歳|才|人|名|回|件|本|個|社|割|倍|枚|冊|台|周|%|％|位|番|章|つ|期|部|点|キロ|km|kg';
const NUM = `(?:[0-9０-９]+(?:[.,．，][0-9０-９]+)*(?:${UNIT})?|[〇一二三四五六七八九十百千万億]+(?:${UNIT}))`;
const PLACE = '[\\p{Script=Han}\\p{Script=Katakana}ー]{0,8}?(?:市|町|村|県|府|駅|会場|ホール|センター|公園|会館|ホテル)';
const FACT_RE = new RegExp(`${NUM}(?:(?:か|から|〜|～|~|-|－|や|・)${NUM})*|${PLACE}`, 'gu');
const KANJI_DIGIT = { '〇': '0', '一': '1', '二': '2', '三': '3', '四': '4', '五': '5', '六': '6', '七': '7', '八': '8', '九': '9' };
// 「一人」と「1人」のような書き方だけの違いは同じ値にする（事実の訂正ではなく言い換え）
const factValues = (s) => (s.match(FACT_RE) || [])
  .map((t) => t.replace(/[０-９]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xfee0)).replace(/[〇一二三四五六七八九]/g, (c) => KANJI_DIGIT[c]))
  .join('|');
const factOnly = (b, a) => b.replace(FACT_RE, '〓') === a.replace(FACT_RE, '〓') && factValues(b) !== factValues(a);

/** 前後で共通の頭と尻を除いた、変わったところ（コードポイント単位） */
function middle(b, a) {
  const x = cps(b);
  const y = cps(a);
  let p = 0;
  while (p < x.length && p < y.length && x[p] === y[p]) p++;
  let s = 0;
  while (s < x.length - p && s < y.length - p && x[x.length - 1 - s] === y[y.length - 1 - s]) s++;
  return { x, y, p, s, from: x.slice(p, x.length - s).join(''), to: y.slice(p, y.length - s).join('') };
}

// 文頭の接続語・言い出し（読点まで）。lib の CONNECTIVES に、本人の手直しで足し引きされた言い出しを加える（02B m6 の opener+ / opener-）
const OPENERS = ['例えば', 'もちろん', 'ここからは', 'まず', '正直', '結局', 'そのため', '特に', 'むしろ', 'なお', 'あと', 'だけど', 'それで',
  'ところが', 'じつは', '結果的に', 'おかげで', '逆に', '改めて', 'いまは', '今は', 'これまでは', '今回は', '最初は'];
let openerRe = null;
const opener = (s) => {
  if (!openerRe) {
    const words = [...new Set([...(lib().CONNECTIVES || []), ...OPENERS])].sort((x, y) => y.length - x.length);
    openerRe = new RegExp(`^(?:${words.map(esc).join('|')})、`);
  }
  return (s.match(openerRe) || [''])[0];
};

/** 締めの分類の正規表現（classify と同じもの。文末の閉じかっこを外した文に当てる）。何にでも当たる最後の分類は null */
const endingMatch = (bucket) => {
  const hit = (lib().BUCKETS || []).find(([name]) => name === bucket);
  return hit && hit[1].source !== '[\\s\\S]' ? hit[1].source : null;
};

const MARK_ONLY = /^[。！？!?⋯…]*$/;
const MARK = /[！？!?⋯…]/;

/** 文が変わった対の向き。上から順に当て、最初に当たったものにする */
function styleDirection(b, a) {
  const m = middle(b, a);
  if (MARK_ONLY.test(m.from) && MARK_ONLY.test(m.to) && MARK.test(m.from + m.to)) {
    return { category: 'mark', from: m.from, to: m.to, match: MARK.test(m.from) ? esc(m.from) : null };
  }
  if (/^、*$/.test(m.from) && /^、*$/.test(m.to)) return { category: 'other', from: m.from, to: m.to, match: null };
  const cb = lib().classify(b);
  const ca = lib().classify(a);
  if (cb !== ca) return { category: 'ending', from: cb, to: ca, match: endingMatch(cb) };
  const ob = opener(b);
  const oa = opener(a);
  if (ob !== oa) return { category: 'connective', from: ob, to: oa, match: ob ? '^' + esc(ob) : null };
  // 1字だけの違い（い抜き等）は前後1字ずつ広げて、どこで使う言い方か分かる形にする
  let { from, to } = m;
  if (Math.max(len(from), len(to)) < 2) {
    const l = m.p > 0 ? 1 : 0;
    const r = m.s > 0 ? 1 : 0;
    from = m.x.slice(m.p - l, m.x.length - m.s + r).join('');
    to = m.y.slice(m.p - l, m.y.length - m.s + r).join('');
  }
  if (Math.max(len(from), len(to)) <= 8) {
    return { category: 'wording', from, to, match: len(from) >= 2 && !/^[0-9０-９]+$/.test(from) ? esc(from) : null };
  }
  const shorter = len(a) <= len(b) * 0.8;
  const longer = len(a) >= len(b) * 1.25;
  return { category: 'other', from: shorter ? '長い言い方' : longer ? '短い言い方' : null, to: shorter ? '短い言い方' : longer ? '長い言い方' : null, match: null };
}

/**
 * 対の種類と向き。
 * - kind: 数字（単位・範囲つき）と場所の語だけが変わった対は 'fact'（direction は null）、それ以外は 'style'
 * - direction: 消した・足した文は null。改行だけ → break、！？⋯ だけ → mark、締めの分類 → ending、
 *   文頭の言い出し → connective、8字以内の言い換え → wording、それ以外 → other（読点だけの足し引きと、長さの向き）
 */
function classifyPair(before, after) {
  if (!before || !after) return { kind: 'style', direction: null };
  const b = before.replace(/\n/g, '');
  const a = after.replace(/\n/g, '');
  if (b === a) {
    const hb = before.includes('\n');
    const ha = after.includes('\n');
    return { kind: 'style', direction: { category: 'break', from: hb ? '文中で改行' : '1行', to: !ha ? '1行' : hb ? '改行の位置を変える' : '文中で改行', match: null } };
  }
  if (factOnly(b, a)) return { kind: 'fact', direction: null };
  return { kind: 'style', direction: styleDirection(b, a) };
}

// 直した所の前後に残す字数と、削った所の印（…と⋯は本人の文体の記号なので、削った印に使わない）。縮め方はここ1か所（lib もこれを呼ぶ）
const PAIR_KEEP = 12;
const ELIDE = '（略）';
const CUT_PUNCT = /[、。！？!?\n]/;
const CUT_PARTICLE = /[はがをにでともの]/;
// 助詞の字で始まるが助詞ではない並び（です・できる・ところ・もらう・もっと・のる、送りがなの 上がる・進もう・落とす 等）
const NOT_PARTICLE = /^(?:です|でし|でき|とこ|もら|もっ|のる|のっ|が[るっりられろ]|も[うし]|と[すしさせそ])/;
const HIRA = /\p{Script=Hiragana}/u;
const EDGE = /[、。！？!?\n\s「」『』（）()・]/;
const CUT_NEAR = 4;

/**
 * z[k-1] と z[k] の間で切ってよいか（語の途中で切らない）。句読点の直後か、助詞の直後。
 * 助詞は、前に語があり（z[k-2] が句読点・かっこでない）、次の字が助詞でなく、前後の両方が平仮名ではないときだけ。
 * 次の字が漢字・片仮名なら語の切れ目がはっきりしているので先に探し、次が平仮名のとき（送りがなと区別しにくい）は後に回す
 */
const cutAfterPunct = (z, k) => CUT_PUNCT.test(z[k - 1]);
const particleCut = (z, k) => CUT_PARTICLE.test(z[k - 1]) && !CUT_PARTICLE.test(z[k]) && !!z[k - 2] && !EDGE.test(z[k - 2])
  && !NOT_PARTICLE.test(z[k - 1] + z[k]) && (!HIRA.test(z[k - 2]) || !HIRA.test(z[k]));
const cutBeforeWord = (z, k) => particleCut(z, k) && !HIRA.test(z[k]);
const cutAfterParticle = (z, k) => particleCut(z, k);

/** 切る位置を探す。目標 goal から ±CUT_NEAR 字の [lo, hi] で、句読点の直後 → 助詞の直後の順。近い順・同じ距離なら残す字が多い側。無ければ -1 */
function cutPoint(z, goal, lo, hi, keepMoreIsLower) {
  const from = Math.max(lo, goal - CUT_NEAR);
  const to = Math.min(hi, goal + CUT_NEAR);
  for (const ok of [cutAfterPunct, cutBeforeWord, cutAfterParticle]) {
    for (let d = 0; d <= CUT_NEAR; d++) {
      for (const k of keepMoreIsLower ? [goal - d, goal + d] : [goal + d, goal - d]) if (k >= from && k <= to && ok(z, k)) return k;
    }
  }
  return -1;
}

/**
 * 対を1行にする（「AI: … → 本人: …」）。keep が正の数なら、前後で同じ頭と尻を、直した所の前後およそ keep 字を残して「（略）」にする。
 * 語の途中では切らない: 目標の位置から ±4字で句読点の直後を探し、無ければ助詞の直後を探す。どちらも無い側は縮めない（片側ずつ決める）。
 * 直した所の前後は4字以上残し、削る字が4字未満なら削らない。keep が 0・Infinity・未指定の数でないときと、本人が消した文は縮めない
 */
function formatPair(p, keep = PAIR_KEEP) {
  if (!p.after) return `AI: ${shown(p.before)} → 本人: （消した）`;
  const { x, y, p: same, s: tailSame } = middle(p.before || '', p.after);
  let head = 0;
  let tail = 0;
  if (keep > 0 && Number.isFinite(keep)) {
    // 頭: x[0..head) を削る。目標は直した所の keep 字手前
    const h0 = same - keep;
    if (h0 > len(ELIDE)) head = Math.max(0, cutPoint(x, h0, len(ELIDE) + 1, same - 4, true));
    // 尻: x[end..) を削る。目標は直した所の keep 字先
    const changedEnd = x.length - tailSame;
    const e0 = changedEnd + keep;
    if (x.length - e0 > len(ELIDE)) {
      const e = cutPoint(x, e0, changedEnd + 4, x.length - len(ELIDE) - 1, false);
      tail = e < 0 ? 0 : x.length - e;
    }
  }
  const cut = (z) => (head ? ELIDE : '') + z.slice(head, z.length - tail).join('') + (tail ? ELIDE : '');
  return `AI: ${shown(cut(x))} → 本人: ${shown(cut(y))}`;
}

// ---------------------------------------------------------------- 台帳と初校の読み書き

const emptyLedger = () => ({ schema: LEDGER_SCHEMA, note: LEDGER_NOTE, updated_at: null, pairs: [] });

/** 台帳を読む。無ければ空。JSON として読めない・形が違うときは止める（上書きして中身を消さないため） */
function loadLedger(ledgerPath) {
  if (!ledgerPath || !fs.existsSync(ledgerPath)) return emptyLedger();
  let o;
  try { o = JSON.parse(fs.readFileSync(ledgerPath, 'utf8')); } catch (e) { throw fail('BAD_ARG', '台帳が JSON として読めない: ' + ledgerPath); }
  if (!o || o.schema !== LEDGER_SCHEMA || !Array.isArray(o.pairs)) throw fail('BAD_ARG', `台帳の形が違う（schema ${LEDGER_SCHEMA} と pairs[] が要る）: ${ledgerPath}`);
  return o;
}

function saveLedger(ledgerPath, ledger) {
  const { schema, note, updated_at, pairs, ...rest } = ledger;
  const rank = (p) => [p.date, PARTS.indexOf(p.part), p.id];
  const sorted = pairs.slice().sort((x, y) => {
    const [a, b] = [rank(x), rank(y)];
    return a[0] !== b[0] ? (a[0] < b[0] ? -1 : 1) : a[1] !== b[1] ? a[1] - b[1] : a[2] < b[2] ? -1 : 1;
  });
  writeJsonAtomic(ledgerPath, { schema: LEDGER_SCHEMA, note: note || LEDGER_NOTE, updated_at: new Date().toISOString(), ...rest, pairs: sorted });
}

/** 台帳に入れる形にする（取り決め 3-3）。id は日付と部分ごとの通し番号 */
function makePair(ledger, p) {
  const { kind, direction } = classifyPair(p.before, p.after);
  const prefix = `${p.date}-${p.part}-`;
  const n = ledger.pairs.filter((x) => String(x.id).startsWith(prefix)).reduce((mx, x) => Math.max(mx, +String(x.id).slice(prefix.length) || 0), 0) + 1;
  return {
    id: prefix + String(n).padStart(3, '0'), date: p.date, file: p.file, part: p.part, before: p.before, after: p.after,
    kind, direction, source: p.source, added_at: new Date().toISOString(),
    ...(p.draft_saved_at ? { draft_saved_at: p.draft_saved_at } : {}),
    ...(p.evidence !== undefined ? { evidence: p.evidence } : {}),
  };
}

function readDraft(file) {
  if (!fs.existsSync(file)) return null;
  let d = null;
  try { d = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { /* 下で形の違いとして止める */ }
  if (!d || d.schema !== DRAFT_SCHEMA || !d.parts || !/^\d{4}-\d{2}-\d{2}$/.test(d.date)) throw fail('BAD_ARG', '初校の形が違う: ' + file);
  return d;
}

/**
 * 投稿日が同じファイルを探す。題名を直してファイル名が変わっていても日付で見つける（同じ名前を優先、無ければ新しく書かれたもの）。
 * 直下と 旧/ の両方を見る（同じ名前なら直下。並べ方は lib の postDirEntries）
 */
function findPost(base, draft) {
  const names = lib().postDirEntries(base).filter((x) => dateOfFile(x.name) === draft.date);
  const exact = names.find((x) => x.name === draft.file);
  const mtime = (x) => fs.statSync(x.file).mtimeMs;
  const pick = exact || names.sort((x, y) => mtime(y) - mtime(x))[0];
  return pick ? pick.file : null;
}

// ---------------------------------------------------------------- snapshot / collect / import

/** AIの初校を drafts/<投稿日>.json に保存する（上書き）。再編集の前に collect --file を回しておくこと（取り決め 2-4） */
function snapshot({ file, draftsDir } = {}) {
  if (!file || !fs.existsSync(file)) throw fail('BAD_ARG', '投稿ファイルが無い: ' + file);
  const date = dateOfFile(file);
  if (!date) throw fail('BAD_ARG', '投稿ファイルの名前ではない（X長文投稿-prompt作成 - YYYY-MM-DD_….md）: ' + file);
  const p = lib().extractParts(fs.readFileSync(file, 'utf8'));
  if (!p.longA && !p.shorts.length) throw fail('NO_TARGET', '長文Aも短文も見つからない: ' + file);
  const out = path.join(draftsDir || stylePaths(defaultDir()).drafts, date + '.json');
  let overwrote = null;
  try { overwrote = readDraft(out)?.saved_at || null; } catch (e) { overwrote = 'unreadable'; }
  const draft = {
    schema: DRAFT_SCHEMA, date, file: path.basename(file).normalize('NFC'), saved_at: new Date().toISOString(),
    parts: { title: p.title, longA: p.longA, longB: p.longB, shorts: p.shorts },
  };
  writeJsonAtomic(out, draft);
  return { path: out, date, saved_at: draft.saved_at, overwrote };
}

/**
 * 初校がある回について、初校と現在の版の違う文の対を台帳に足す（冪等）。
 * - file が無いときは投稿日が today（JST）より前の回だけ。file のときはその回だけ、日付を問わない
 * - 同じ初校（saved_at）から前に取った対は、今の差分で置き換える（本人が直し直した・戻した分を反映し、書きかけの版で取った対も次で直る）。
 *   別の初校から取った対・import した対・ignore を付けた対は消さない
 * - 同じ日付で before と after が同じ対は1件（長文A・題名・長文B・短文の順で最初の部分に付ける）
 * 戻り値: { added, removed, total, targets, files, skipped, ledger }
 */
function collect({ dir, draftsDir, ledgerPath, file, today } = {}) {
  if (file && !fs.existsSync(file)) throw fail('BAD_ARG', '投稿ファイルが無い: ' + file);
  // 出力先は要るときだけ解く（--drafts・--ledger・--file が揃っていれば要らない）
  let baseCache = dir || null;
  const base = () => baseCache || (baseCache = defaultDir());
  const DRAFTS = draftsDir || stylePaths(base()).drafts;
  const LEDGER = ledgerPath || stylePaths(base()).ledger;
  const TODAY = today || todayJst();
  const ledger = loadLedger(LEDGER);
  const targets = [];
  const skipped = [];
  if (file) {
    const date = dateOfFile(file);
    if (!date) throw fail('BAD_ARG', '投稿ファイルの名前ではない: ' + file);
    const draft = readDraft(path.join(DRAFTS, date + '.json'));
    if (draft) targets.push({ draft, post: file });
  } else {
    for (const f of fs.existsSync(DRAFTS) ? fs.readdirSync(DRAFTS).sort() : []) {
      if (!/^\d{4}-\d{2}-\d{2}\.json$/.test(f) || f.slice(0, 10) >= TODAY) continue;
      let draft;
      try { draft = readDraft(path.join(DRAFTS, f)); } catch (e) { skipped.push({ date: f.slice(0, 10), reason: e.message }); continue; }
      const post = fs.existsSync(base()) ? findPost(base(), draft) : null;
      if (post) targets.push({ draft, post });
      else skipped.push({ date: draft.date, reason: '投稿ファイルが見つからない' });
    }
  }

  let added = 0;
  let removed = 0;
  const files = [];
  for (const { draft, post } of targets) {
    const name = path.basename(post).normalize('NFC');
    const d = diffParts(draft.parts, lib().extractParts(fs.readFileSync(post, 'utf8')));
    const fresh = new Map();
    for (const x of d.pairs) {
      const p = { date: draft.date, file: name, part: x.part, before: x.before, after: x.after };
      if (!fresh.has(keyOf(p))) fresh.set(keyOf(p), p);
    }
    const mine = (p) => p.source === 'draft-snapshot' && p.date === draft.date && p.draft_saved_at === draft.saved_at && !p.ignore && !d.skipped.includes(p.part);
    const n0 = ledger.pairs.length;
    ledger.pairs = ledger.pairs.filter((p) => !mine(p) || fresh.has(keyOf(p)));
    removed += n0 - ledger.pairs.length;
    const known = new Set(ledger.pairs.map(keyOf));
    for (const [k, p] of fresh) {
      if (known.has(k)) continue;
      ledger.pairs.push(makePair(ledger, { ...p, source: 'draft-snapshot', draft_saved_at: draft.saved_at }));
      known.add(k);
      added++;
    }
    files.push({ date: draft.date, file: name, pairs: fresh.size, skipped_parts: d.skipped });
  }
  if (added || removed) saveLedger(LEDGER, ledger);
  return { added, removed, total: ledger.pairs.length, targets: targets.length, files, skipped, ledger: LEDGER };
}

/**
 * 過去分の対（[{ date, file, part, before, after, source, evidence? }]、または { pairs: [...] }）を、
 * kind と direction を付けて足す。日付・before・after が同じ対は足さない（何度回しても同じ）
 * 戻り値: { added, total, read, invalid, ledger }
 */
function importPairs({ inPath, ledgerPath } = {}) {
  if (!inPath || !fs.existsSync(inPath)) throw fail('BAD_ARG', '取り込むファイルが無い: ' + inPath);
  let raw;
  try { raw = JSON.parse(fs.readFileSync(inPath, 'utf8')); } catch (e) { throw fail('BAD_ARG', 'JSON として読めない: ' + inPath); }
  const list = Array.isArray(raw) ? raw : raw && Array.isArray(raw.pairs) ? raw.pairs : null;
  if (!list) throw fail('BAD_ARG', '対の配列が無い（配列か { pairs: [...] }）: ' + inPath);
  const LEDGER = ledgerPath || stylePaths(defaultDir()).ledger;
  const ledger = loadLedger(LEDGER);
  const known = new Set(ledger.pairs.map(keyOf));
  let added = 0;
  let invalid = 0;
  for (const x of list) {
    const before = typeof x?.before === 'string' ? x.before.trim() : null;
    const after = typeof x?.after === 'string' ? x.after.trim() : null;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(x?.date) || !PARTS.includes(x.part) || before === null || after === null || before === after) { invalid++; continue; }
    const p = { date: x.date, file: String(x.file || '').normalize('NFC'), part: x.part, before, after };
    if (known.has(keyOf(p))) continue;
    ledger.pairs.push(makePair(ledger, { ...p, source: x.source || 'bootstrap-session-log', evidence: x.evidence }));
    known.add(keyOf(p));
    added++;
  }
  if (added) saveLedger(LEDGER, ledger);
  return { added, total: ledger.pairs.length, read: list.length, invalid, ledger: LEDGER };
}

// ---------------------------------------------------------------- 書き手へ渡す対と、2日以上の向き

// rules を渡さないときは本人の指示（lib/xlp-paths.js の styleRulesPath: <出力先>/_style/ にあればそれ、無ければ同梱の assets/）を読む（buildProfile は渡さずに呼ぶ）。[] を渡すと見ない
let defaultRules = null;
const ruleRes = (rules) => {
  if (rules === undefined) {
    if (!defaultRules) {
      try { defaultRules = JSON.parse(fs.readFileSync(xlp.styleRulesPath(), 'utf8')).rules || []; } catch (e) { defaultRules = []; }
    }
    rules = defaultRules;
  }
  return (rules || []).filter((r) => r && r.pattern).flatMap((r) => {
    try { return [new RegExp(r.pattern, r.flags || '')]; } catch (e) { return []; }
  });
};
// 本人の指示に当たる文へ直した対（指示より前の手直し）は使わない。かぎかっこの中と決まり文句は見ない
const masked = (s) => (lib().unexempt || ((t) => t))(lib().maskQuotes(s));
const conflicts = (p, res) => !!p.after && res.some((re) => re.test(masked(p.after)));
// AI の文（before）が本人の指示に当たる対。指示で済んでいる直し（取り決め: L の除外 (a)・直し方は後ろへ）
const covered = (p, res) => !!p.before && res.some((re) => re.test(masked(p.before)));
const dirKey = (d) => `${d.category}:${d.from}>${d.to}`;
// 向きは読むたびに今の分類で付け直す（台帳に残した向きは保存した時の分類のままなので、分類を直すと古くなる。台帳は書き換えない）
const withDirection = (pairs) => pairs.map((p) => (p.kind === 'style' && p.before && p.after ? { ...p, direction: classifyPair(p.before, p.after).direction } : p));
// 逆の向きが後の日付に出ていたら、前の手直しは本人が考えを変える前のものとして使わない（同じ段では新しい日付が勝つ）
const latestByDirection = (pairs) => {
  const m = new Map();
  for (const p of pairs) {
    if (p.kind !== 'style' || p.ignore || !p.direction) continue;
    const k = dirKey(p.direction);
    if ((m.get(k) || '') < p.date) m.set(k, p.date);
  }
  return m;
};
const overruled = (p, latest) => {
  const d = p.direction;
  return !!d && d.from !== d.to && (latest.get(dirKey({ category: d.category, from: d.to, to: d.from })) || '') > p.date;
};

// 書き方の数（styleShift が前後で比べる）。lib の features（接続語・い抜き・けど・強調・問いかけ・呼びかけ・！・⋯・常体）、
// 語尾の分類（classify）、言い方の組（spanCounts）、伝聞の言い方、改行。かぎかっこの中と決まり文句は数えない
const HEARSAY = [['伝聞そう', /(?:た|だ|る|い)そう(?:です|だ)/g], ['みたい', /みたい(?:です|だ|な)/g], ['らしい', /らしい/g], ['よう', /ようです|ようだ/g]];
const PAST_ENDINGS = new Set(['ました', 'でした', 'なかったです', 'ませんでした']);
function styleCounts(text) {
  const L = lib();
  const t = masked(text);
  const sents = L.splitSentences(t);
  const m = { 改行: (text.match(/\n/g) || []).length };
  for (const [k, v] of Object.entries(L.features(sents).counts)) {
    if (typeof v === 'number') m[k] = v;
    else for (const [w, c] of Object.entries(v)) m['接続:' + w] = c;
  }
  for (const s of sents) m['語尾:' + L.classify(s)] = (m['語尾:' + L.classify(s)] || 0) + 1;
  for (const [id, c] of Object.entries(L.spanCounts(t))) { m[`組:${id}:a`] = c.a; m[`組:${id}:b`] = c.b; }
  for (const [k, re] of HEARSAY) m[k] = (t.match(re) || []).length;
  return m;
}

/**
 * 本人が書き方を変えた対か（書き手へ渡す対の条件。team-lead 2026-10-19）。
 * - before と after で styleCounts の数が1つ以上違えば、書き方を変えた（shifted: true）
 * - 本人が文ごと消した対は 'deleted'、数が全部同じ対（その回の事実や中身だけの足し引き）は 'content'
 * - 違いが語尾の分類だけで、その中に過去の形（ました・でした・なかったです・ませんでした）がある対は 'tense'。
 *   その回の出来事を過去の事実として書き直しただけで（「見えています → 準備しました」「〜かなと考えています → 〜でした」）、
 *   次の回で同じ向きに書けない。台帳（2026-10-19 06:45Z 測定・style 65対）では5対で、語尾だけ変わったほかの3対（です → 常体・です → 〜たりします 等）は渡す
 * 戻り値: { shifted, reason: null | 'deleted' | 'content' | 'tense', keys: [前後で違った数の名前] }
 */
function styleShift(before, after) {
  if (!after) return { shifted: false, reason: 'deleted', keys: [] };
  const a = styleCounts(before || '');
  const b = styleCounts(after);
  const keys = [...new Set([...Object.keys(a), ...Object.keys(b)])].filter((k) => (a[k] || 0) !== (b[k] || 0));
  if (!keys.length) return { shifted: false, reason: 'content', keys };
  if (keys.every((k) => k.startsWith('語尾:')) && keys.some((k) => PAST_ENDINGS.has(k.slice(3)))) return { shifted: false, reason: 'tense', keys };
  return { shifted: true, reason: null, keys };
}

/**
 * 書き手へ渡せる対と、書き方が変わっていないので渡さない対の数（briefPairs と briefWithheld が使う）。
 * kind=style・ignore なし・本人が足しただけの文（before が空）でない・数字や場所の訂正を含まない・rules に当たる文へ直していない・
 * 逆の向きが後の日付に出ていない対のうち、styleShift で書き方が変わった対だけを渡す。台帳からは消さない
 */
function briefPool(ledger, rules) {
  const avoid = ruleRes(rules);
  const all = withDirection((ledger && ledger.pairs) || []);
  const latest = latestByDirection(all);
  const pool = [];
  const withheld = { content: 0, tense: 0, deleted: 0 };
  for (const p of all) {
    if (p.kind !== 'style' || p.ignore || !p.before || (p.after && factValues(p.before) !== factValues(p.after))) continue;
    if (conflicts(p, avoid) || overruled(p, latest)) continue;
    const s = styleShift(p.before, p.after);
    if (s.shifted) pool.push(p);
    else withheld[s.reason]++;
  }
  return { pool, withheld, avoid };
}

/** 書き手へ渡さなかった対の数 { content, tense, deleted }（extract の確かめ用の行に出す） */
const briefWithheld = (ledger, { rules } = {}) => briefPool(ledger, rules).withheld;

/**
 * 書き手へ渡す対（取り決め 3-4【本人の直し方】）。opts: { max=12, maxChars=700, maxLine=110, rules=本人の指示ファイル }
 * - briefPool の対（本人が書き方を変えた対）だけ。事実や中身だけの足し引き・過去の事実への書き直し・文ごと消した対は渡さない
 * - 新しい順に、向き（category+from+to）ごとに1組ずつ順に取る。改行は1組まで、語尾（ending）は max の半分まで。
 *   AI の文が本人の指示に当たる対（指示で済んでいる直し）は、ほかの対を取り終えてから取る
 * - 語尾以外が足りないときは、語尾を語尾以外と同じ数まで減らす（合計が8組を切ってもよい。語尾は本人の指示でも渡るため）
 * - 1組が maxLine 字を超えるものは外し、合計を maxChars 字に収める
 * 戻り値: 台帳の対に line（formatPair。同じ頭と尻は「（略）」）を添えたもの。新しい順。direction は今の分類で付け直したもの
 */
function briefPairs(ledger, { max = 12, maxChars = 700, maxLine = 110, rules } = {}) {
  const { pool: shifted, avoid } = briefPool(ledger, rules);
  const pool = shifted
    .map((p) => ({ ...p, line: formatPair(p) }))
    .filter((p) => len(p.line) <= maxLine)
    .sort(newestFirst);
  const kindOf = (p) => (p.direction ? p.direction.category : 'other');
  const groupOf = (p) => {
    const d = p.direction;
    return d && (d.from !== null || d.to !== null) ? dirKey(d) : 'one:' + p.id;
  };
  const groups = new Map();
  for (const p of pool) groups.set(groupOf(p), [...(groups.get(groupOf(p)) || []), p]);
  const rr = [];
  for (let round = 0; rr.length < pool.length; round++) for (const list of groups.values()) if (list[round]) rr.push(list[round]);
  // AI の文が本人の指示に当たる対（指示で済んでいる直し）は後ろへ回し、ほかの直し方を先に渡す
  const order = [...rr.filter((p) => !covered(p, avoid)), ...rr.filter((p) => covered(p, avoid))];

  const cap = { break: 1, ending: Math.floor(max / 2) };
  const n = {};
  const picked = [];
  let chars = 0;
  for (const p of order) {
    if (picked.length >= max) break;
    const k = kindOf(p);
    if (cap[k] !== undefined && (n[k] || 0) >= cap[k]) continue;
    if (chars + len(p.line) > maxChars) continue;
    picked.push(p);
    n[k] = (n[k] || 0) + 1;
    chars += len(p.line);
  }
  let excess = (n.ending || 0) - (picked.length - (n.ending || 0));
  for (let i = picked.length - 1; i >= 0 && excess > 0; i--) if (kindOf(picked[i]) === 'ending') { picked.splice(i, 1); excess--; }
  return picked.sort(newestFirst);
}

// 本人も使う形の基準: 本人側の文か本人の声のどちらかで、当たる割合が SHARED_RATE 以上かつ SHARED_MIN 件以上。
// 2026-10-19 の台帳（style 65対）と声（2604区切り）で、ます。$ は 24.2%・20.4%、ほかの2日以上の向きは 1.6% 以下だった。その間に置く
const SHARED_RATE = 0.1;
const SHARED_MIN = 3;
const SKIP_LABEL = { a: '指示で済み', b: '直し先が分かれている', c: '本人も使う形' };

/**
 * 同じ向き（category+from+to）が2日以上で出たもの（推定。check の L で WARN）。opts: { rules=本人の指示ファイル, voice=本人の声の文[] }
 * - 消した・足した文、from も to も無い other、fact、ignore は数えない
 * - rules（本人の指示）に当たる文へ直す向きは出さない（指示が勝つ）
 * - 逆向きの対があり、そちらの最新の日付が同じか新しければ出さない（同じ段では新しい日付が勝つ）
 * - 次の向きは skip に印を付けて L に使わない（一覧には残す。1つの向きが2つ以上に当たることがある）
 *   a 指示で済み: 向きの対の AI の文が、すべて rules に当たる
 *   b 直し先が分かれている: 同じ category・from で to が2種類以上ある（1日だけの向きも数える）
 *   c 本人も使う形: match が、本人側の文（直した後）か本人の声に SHARED_RATE 以上・SHARED_MIN 件以上で当たる
 * 戻り値: [{ id, category, from, to, match, instead, dates, examples, skip, skip_reason, shared }]（日数の多い順）。
 *   shared は c の測った値 { after: {n, d}, voice: {n, d} | null }（match が無い向きは null）
 */
function inferredDirections(ledger, { rules, voice } = {}) {
  const avoid = ruleRes(rules);
  const pairs = withDirection((ledger && ledger.pairs) || []);
  const groups = new Map();
  const tos = new Map();
  for (const p of pairs) {
    const d = p.direction;
    if (p.kind !== 'style' || p.ignore || !d || (d.from === null && d.to === null)) continue;
    const id = `${d.category}:${d.from}>${d.to}`;
    if (!groups.has(id)) groups.set(id, { id, category: d.category, from: d.from, to: d.to, match: d.match, pairs: [] });
    groups.get(id).pairs.push(p);
    const k = `${d.category}:${d.from}`;
    if (d.from !== null) tos.set(k, new Set([...(tos.get(k) || []), d.to]));
  }
  // 本人側の文（直した後の文。同じ文は1回）と本人の声。check の L と同じく、かぎかっこの中と決まり文句を伏せて当てる
  const own = [...new Set(pairs.filter((p) => p.kind === 'style' && !p.ignore && p.after).flatMap((p) => lib().splitSentences(p.after)))].map(masked);
  const voiced = Array.isArray(voice) ? voice.map(masked) : null;
  const rate = (re, list) => ({ n: list.filter((s) => re.test(s)).length, d: list.length });
  const high = (r) => !!r && r.n >= SHARED_MIN && r.n / r.d >= SHARED_RATE;
  const pct = (r) => (r ? `${r.n}/${r.d}=${((r.n / (r.d || 1)) * 100).toFixed(1)}%` : '渡されていない');
  const latest = (g) => g.pairs.reduce((mx, p) => (p.date > mx ? p.date : mx), '');
  const out = [];
  for (const g of groups.values()) {
    const dates = [...new Set(g.pairs.map((p) => p.date))].sort();
    if (dates.length < 2 || g.pairs.some((p) => conflicts(p, avoid))) continue;
    const opp = groups.get(`${g.category}:${g.to}>${g.from}`);
    if (opp && opp !== g && latest(opp) >= latest(g)) continue;
    const ex = g.pairs.slice().sort(newestFirst);
    const skip = [];
    const why = [];
    if (g.pairs.every((p) => covered(p, avoid))) {
      skip.push('a');
      why.push(`${SKIP_LABEL.a}（AI の文 ${g.pairs.length}件がすべて本人の指示に当たる）`);
    }
    const to = [...(tos.get(`${g.category}:${g.from}`) || [])];
    if (to.length >= 2) {
      skip.push('b');
      why.push(`${SKIP_LABEL.b}（${shown(g.from)} → ${to.map(shown).join('／')}）`);
    }
    let shared = null;
    let re = null;
    try { re = g.match ? new RegExp(g.match) : null; } catch (e) { re = null; }
    if (re) {
      shared = { after: rate(re, own), voice: voiced ? rate(re, voiced) : null };
      if (high(shared.after) || high(shared.voice)) {
        skip.push('c');
        why.push(`${SKIP_LABEL.c}（本人側の文 ${pct(shared.after)}・声 ${pct(shared.voice)}。基準 ${SHARED_RATE * 100}%以上かつ${SHARED_MIN}件以上）`);
      }
    }
    out.push({
      id: g.id, category: g.category, from: g.from, to: g.to, match: g.match,
      instead: `${shown(g.to)}（例: ${shown(ex[0].after)}）`, dates,
      examples: ex.slice(0, 3).map((p) => ({ date: p.date, before: p.before, after: p.after })),
      skip, skip_reason: why.length ? why.join('・') : null, shared,
    });
  }
  return out.sort((x, y) => y.dates.length - x.dates.length || (x.dates[x.dates.length - 1] < y.dates[y.dates.length - 1] ? 1 : -1));
}

/** L に当てる形（check の L と candidates の数え方の正本）。skip の付いた向きと、当てる形が無い・読めない向きは null */
function lPattern(d) {
  if (!d || (d.skip && d.skip.length) || typeof d.match !== 'string' || !d.match) return null;
  try { return new RegExp(d.match); } catch (e) { return null; }
}

/** 向きのうち L に使う数と、使わない理由ごとの数（check の INFO と candidates の一覧の文言の正本） */
function skipSummary(dirs) {
  const used = dirs.filter(lPattern).length;
  const by = Object.keys(SKIP_LABEL).map((k) => `${SKIP_LABEL[k]} ${dirs.filter((d) => (d.skip || []).includes(k)).length}件`);
  const noPattern = dirs.filter((d) => !(d.skip && d.skip.length) && !lPattern(d)).length;
  if (noPattern) by.push(`当てる形なし ${noPattern}件`);
  const overlap = dirs.some((d) => (d.skip || []).length > 1);
  return `台帳の向き ${dirs.length}件のうち L に使ったもの ${used}件（${by.join('・')}${overlap ? '。1つの向きが2つ以上に当たるものがある' : ''}）`;
}

function candidatesText(ledger, dirs, ledgerPath, voiceNote) {
  const count = (pred) => ledger.pairs.filter(pred).length;
  const dates = [...new Set(ledger.pairs.map((p) => p.date))].sort();
  const lines = [
    `本人の手直しで2日以上出た向き（style-ledger.js candidates、${stampJst()} JST）`,
    `台帳: ${ledgerPath}`,
    `分母: 対 ${ledger.pairs.length}件（style ${count((p) => p.kind === 'style' && !p.ignore)}・fact ${count((p) => p.kind === 'fact')}・ignore ${count((p) => p.ignore)}）、`
      + `日付 ${dates.length}日${dates.length ? `（${dates[0]}〜${dates[dates.length - 1]}）` : ''}`,
    `本人の声: ${voiceNote || '渡されていない（本人も使う形は、台帳の本人側の文だけで測った）'}`,
    '本人が認めた向きだけ <出力先>/_style/style-rules-confirmed.json に入れる（無ければ同梱の assets/ から写してから足す。同梱品へは書かない。入れると check で FAIL）。入れない向きは check で WARN のまま。',
    'L に使わない向きにも「L に使わない」の行を付けて残す（指示で済み・直し先が分かれている・本人も使う形）。',
    skipSummary(dirs),
    '',
  ];
  dirs.forEach((d, i) => {
    lines.push(`${i + 1}. [${d.category}] ${shown(d.from)} → ${shown(d.to)}（${d.dates.length}日: ${d.dates.join('、')}）`);
    lines.push(`   当てる形: ${d.match || '（なし。文の中の位置を決められない向き）'}`);
    lines.push(`   代わり: ${d.instead}`);
    if (d.skip && d.skip.length) lines.push(`   L に使わない: ${d.skip_reason}`);
    else if (!lPattern(d)) lines.push('   L に使わない: 当てる形なし');
    for (const e of d.examples) lines.push(`   例 ${e.date}: AI「${shown(e.before)}」→ 本人「${shown(e.after)}」`);
  });
  if (!dirs.length) lines.push('2日以上出た向きは0件');
  return lines.join('\n') + '\n';
}

// ---------------------------------------------------------------- CLI

const USAGE = [
  '使い方:',
  '  node style-ledger.js snapshot --file <投稿.md> [--drafts <dir>]',
  '  node style-ledger.js collect [--file <投稿.md>] [--dir <dir>] [--drafts <dir>] [--ledger <json>] [--today YYYY-MM-DD]',
  '  node style-ledger.js import --in <pairs.json> [--ledger <json>]',
  '  node style-ledger.js candidates --out <txt> [--ledger <json>] [--rules <confirmed.json>] [--dir <dir>]',
].join('\n') + '\n';
// 知らない引数は止める（--ledgr のような打ち間違いで本物の台帳に書かないため）
const OPTIONS = { snapshot: ['file', 'drafts'], collect: ['file', 'dir', 'drafts', 'ledger', 'today'], import: ['in', 'ledger'], candidates: ['out', 'ledger', 'rules', 'dir'] };

function parseArgs(argv) {
  const [cmd, ...rest] = argv;
  if (!OPTIONS[cmd]) throw fail('BAD_ARG', cmd ? '知らないサブコマンド: ' + cmd : 'サブコマンドが無い');
  const o = {};
  for (let i = 0; i < rest.length; i += 2) {
    const name = rest[i].startsWith('--') ? rest[i].slice(2) : '';
    if (!OPTIONS[cmd].includes(name)) throw fail('BAD_ARG', `${cmd} に使えない引数: ${rest[i]}`);
    if (rest[i + 1] === undefined || rest[i + 1].startsWith('--')) throw fail('BAD_ARG', `--${name} の値が無い`);
    o[name] = path.isAbsolute(rest[i + 1]) || name === 'today' ? rest[i + 1] : path.resolve(rest[i + 1]);
  }
  return { cmd, o };
}

function main(argv) {
  const { cmd, o } = parseArgs(argv);
  if (cmd === 'snapshot') {
    if (!o.file) throw fail('BAD_ARG', 'snapshot には --file が要る');
    return { rc: 0, result: snapshot({ file: o.file, draftsDir: o.drafts }) };
  }
  if (cmd === 'collect') {
    if (o.today && !/^\d{4}-\d{2}-\d{2}$/.test(o.today)) throw fail('BAD_ARG', '--today は YYYY-MM-DD');
    const r = collect({ file: o.file, dir: o.dir, draftsDir: o.drafts, ledgerPath: o.ledger, today: o.today });
    return { rc: r.targets ? 0 : 1, result: r };
  }
  if (cmd === 'import') {
    if (!o.in) throw fail('BAD_ARG', 'import には --in が要る');
    const r = importPairs({ inPath: o.in, ledgerPath: o.ledger });
    return { rc: !r.read ? 1 : r.invalid === r.read ? 2 : 0, result: r };
  }
  if (!o.out) throw fail('BAD_ARG', 'candidates には --out が要る');
  const ledgerPath = o.ledger || stylePaths(o.dir || defaultDir()).ledger;
  const ledger = loadLedger(ledgerPath);
  const rulesPath = o.rules || xlp.styleRulesPath(o.dir);
  const rules = fs.existsSync(rulesPath) ? JSON.parse(fs.readFileSync(rulesPath, 'utf8')).rules || [] : [];
  // 本人も使う形（c）は check の L と同じ値で測るため、buildProfile（本人の声の窓が同じ）の向きを使う。
  // 投稿が読めないときは台帳の本人側の文だけで測る。声を読む場所は --dir、無ければ台帳の2つ上（<X>/_style/ledger.json の <X>）
  let dirs = null;
  let voiceNote = null;
  try {
    const prof = lib().buildProfile({ dir: o.dir || path.dirname(path.dirname(ledgerPath)), ledgerPath, rulesPath });
    if (prof.ledger && prof.ledger.status === 'ok') {
      dirs = prof.ledger.inferred || [];
      const vw = prof.sources.voice_wide || [];
      // 声を渡さずに測った向き（lib が古い等）は、声の欄を「渡されていない」のままにする
      if (dirs.some((d) => d.shared && d.shared.voice)) voiceNote = `${prof.stats.features.voice_wide.units}区切り（${vw.length}本・${vw[0] || '-'}〜${vw[vw.length - 1] || '-'}）`;
    }
  } catch (e) {
    voiceNote = null;
  }
  if (!dirs) dirs = inferredDirections(ledger, { rules });
  fs.mkdirSync(path.dirname(o.out), { recursive: true });
  fs.writeFileSync(o.out, candidatesText(ledger, dirs, ledgerPath, voiceNote));
  return { rc: dirs.length ? 0 : 1, result: { directions: dirs.length, used_for_l: dirs.filter(lPattern).length, pairs: ledger.pairs.length, out: o.out } };
}

module.exports = {
  DRAFT_SCHEMA, LEDGER_SCHEMA, ELIDE, stylePaths,
  loadLedger, snapshot, collect, importPairs, briefPairs, briefWithheld, styleShift, inferredDirections, skipSummary, lPattern,
  alignSentences, similarity, classifyPair, formatPair,
};

// lib の buildProfile がこのファイルを require し直すので、main は module.exports を置いた後で呼ぶ
if (require.main === module) {
  try {
    const r = main(process.argv.slice(2));
    process.stdout.write(JSON.stringify(r.result) + '\n');
    process.exitCode = r.rc;
  } catch (e) {
    const known = e.code === 'NO_TARGET' || e.code === 'BAD_ARG';
    process.stderr.write(`style-ledger: ${known ? e.message : e.stack}\n${e.code === 'BAD_ARG' ? USAGE : ''}`);
    process.exitCode = e.code === 'NO_TARGET' ? 1 : e.code === 'BAD_ARG' ? 2 : 3;
  }
}
