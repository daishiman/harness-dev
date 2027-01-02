'use strict';
/**
 * lib/debate-rules.js — 賛否・問いかけ短文（問い1〜5）の読み方と、機械で見られる決まりの判定（CLI なし）
 *
 * 決まりの正本は references/debate-post-formats.md（§2 型・§3 賛否の確かめ・§4 形・§5 出力の形・§6 検査との対応）。
 * ここは §6 の表で「スクリプトが見る」とした部分だけを持つ。賛否が分かれているか・文字起こしの範囲か・改行が文脈で
 * 切れているかは機械では見ない（書き手が §3 で確かめ、段7 の見直しの役が見る）。
 *
 * 使う側（同じ読み方・同じ判定を1か所に置くため、ここから読む）:
 *   assemble.js           作業フォルダの debate.txt を parseDebate で読み、shapeErrors が空でなければ止める（終了コード2）
 *   check-debate.js       作業フォルダの debate-why.txt を whyChecks で見る（FAIL があれば assemble.js が止める）
 *   verify-longpost.js    出力ファイルの `# 投稿文（賛否・問いかけ）` の節を parseDebate で読み、bodyChecks で Q1〜Q11 を出す
 *   style-profile-lib.js  extractParts の debate（check-recent-style.js が投稿1〜9 と同じ規則を当てる）
 *   apply-review.js       節の名前（DEBATE_NAME）と見出しの形（HEAD_RE）
 *
 * 他のモジュールを読まない（style-profile-lib.js から読まれるので、循環させない）。
 */

const DEBATE_NAME = '投稿文（賛否・問いかけ）';
const DEBATE_SEC = `# ${DEBATE_NAME}`;
const TYPES = ['言い切り型', '二択型', '経験を聞く型', '突っ込み待ち型', '一言募集型'];
// 終わり方（§2 の表）。no-q=「？」で終わらない / q=「？」で終わる / any=どちらでもよい
const ENDINGS = ['no-q', 'q', 'q', 'any', 'q'];
const HEAD_RE = /^## 問い(\d+)｜(.*?)\s*$/;
const RANGE = { min: 20, max: 90, line: 30, linesMin: 2, linesMax: 3 };

// 字数は空白（改行を含む）を除いた UTF-16 の長さ（verify-longpost.js の cnt・count-chars.js の withoutSpaces と同じ）
const cnt = (s) => String(s).replace(/\s/g, '').length;

/**
 * debate.txt（または出力ファイルの節の中身）を読む。判定はしない（shapeErrors が見る）。
 * `#` で始まる見出し行（コードフェンスの外）で区切り、区切りごとにコードフェンスと、フェンスの外の空でない行を集める。
 * 戻り値: { pre, items, unclosed }
 *   pre       最初の見出しより前（{ fences, extra }。extra は空でない行の行番号）
 *   items     見出しごとに { n, type, head, line, fences: [{ lang, body, line }], extra, body }
 *             n・type は `## 問いN｜型` の形のときだけ入る（違う形は null）。body は言語なしのフェンスがちょうど1つのときの本文（ほかは ''）
 *   unclosed  閉じていないフェンスの開きの行番号（無ければ null）
 */
function parseDebate(text) {
  const lines = String(text).replace(/\r\n?/g, '\n').split('\n');
  const pre = { fences: [], extra: [] };
  const items = [];
  let cur = pre;
  let fence = null;
  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i];
    const t = raw.trim();
    if (fence) {
      if (t === '```') { cur.fences.push({ lang: fence.lang, body: fence.lines.join('\n'), line: fence.line }); fence = null; }
      else fence.lines.push(raw);
      continue;
    }
    if (t.startsWith('```')) { fence = { lang: t.slice(3).trim(), lines: [], line: i + 1 }; continue; }
    if (/^#{1,6} /.test(raw)) {
      const m = raw.match(HEAD_RE);
      cur = { n: m ? Number(m[1]) : null, type: m ? m[2] : null, head: raw.trim(), line: i + 1, fences: [], extra: [], body: '' };
      items.push(cur);
      continue;
    }
    if (t) cur.extra.push(i + 1);
  }
  for (const it of items) it.body = it.fences.length === 1 && !it.fences[0].lang ? it.fences[0].body : '';
  return { pre, items, unclosed: fence ? fence.line : null };
}

/**
 * 形の誤り（§5。assemble.js が debate.txt を入れる前に見る）。空の配列なら形は合っている。
 * 見るもの: 閉じていないフェンス・最初の見出しより前の本文・見出しが `## 問いN｜型` で問い1〜5 の順に5つ・
 * 各見出しの下に言語なしのコードブロックがちょうど1つ・コードブロックの外に本文が無い・コードブロックが空でない
 */
function shapeErrors(parsed) {
  const errs = [];
  if (parsed.unclosed) errs.push(`${parsed.unclosed}行目のコードブロックが閉じていない`);
  const pre = parsed.pre;
  if (pre.extra.length || pre.fences.length) errs.push(`問い1 の見出しより前に本文かコードブロックがある（${[...pre.extra, ...pre.fences.map((f) => f.line)].join('・')}行目）`);
  const its = parsed.items;
  if (its.length !== TYPES.length) errs.push(`見出しが${its.length}個（「## 問いN｜型」が問い1〜5 の5個）`);
  its.forEach((it, i) => {
    const want = `## 問い${i + 1}｜${TYPES[i] || '(6本目は置かない)'}`;
    if (it.n === null) errs.push(`${it.line}行目の見出し「${it.head}」が「## 問いN｜型」の形でない（${i + 1}番目は「${want}」）`);
    else if (it.n !== i + 1 || it.type !== TYPES[i]) errs.push(`${i + 1}番目の見出しが「${it.head}」（「${want}」）`);
    const label = it.n ? `問い${it.n}` : `${it.line}行目の見出し`;
    if (it.fences.length !== 1) errs.push(`${label} のコードブロックが${it.fences.length}個（1個）`);
    else if (it.fences[0].lang) errs.push(`${label} のコードブロックに言語名「${it.fences[0].lang}」が付いている（\`\`\` だけで開く）`);
    else if (!it.body.trim()) errs.push(`${label} のコードブロックが空`);
    if (it.extra.length) errs.push(`${label} のコードブロックの外に本文がある（${it.extra.join('・')}行目）`);
  });
  return errs;
}

/** 本文の行（前後の空白を除く）。空行も残す（Q3 が空行を数える） */
const bodyLines = (body) => String(body).split('\n').map((l) => l.trim());
const QMARK_END = /[？?][」』）)]*$/;
const NG_ENDINGS = [['ません', /ません/g], ['でしょうか', /でしょうか/g], ['ですよね', /ですよね/g]];
const MEANING_RE = /意味(?:が|って)?ある(?:の|んですか|ん[？?])/;
const TAG_URL_AT = /[#＃@＠]|https?:\/\/|www\./;
// 文に割る（Q11）。改行と文末の記号で割る
const sentencesOf = (s) => String(s).split(/\n+|(?<=[。！？!?])/).map((x) => x.replace(/\s/g, '')).filter(Boolean);
const opener = (body) => (bodyLines(body).find(Boolean) || '').replace(/\s/g, '').slice(0, 4);
const closer = (body) => String(body).replace(/\s/g, '').replace(/[。、！？!?…」』）)]+$/, '').slice(-6);

/**
 * 節の中身の判定（§4。verify-longpost.js の Q1〜Q11）。parsed は parseDebate の戻り値。
 * others は長文A と投稿1〜9 の本文（Q11 で同じ文を探す）。
 * 戻り値: [{ id, level: 'FAIL'|'WARN', ok, detail }]（並びは Q1→Q11。WARN の項目は ok が false でも合否に使わない）
 */
function bodyChecks(parsed, { others = [] } = {}) {
  const its = parsed.items;
  const res = [];
  const add = (id, level, ok, detail) => res.push({ id, level, ok, detail });
  const label = (i) => `問い${i + 1}`;
  const blocks = its.filter((it) => it.fences.length === 1 && !it.fences[0].lang).length;
  add('Q1-賛否5本', 'FAIL', its.length === TYPES.length && blocks === TYPES.length, `見出し${its.length}本・コードブロック${blocks}個`);
  const types = its.map((it) => (it.type === null ? '(形違い)' : it.type));
  const typesOk = its.length === TYPES.length && its.every((it, i) => it.n === i + 1 && it.type === TYPES[i]);
  add('Q2-型の順', 'FAIL', typesOk, types.join(',') || '(見出しなし)');

  const lineBad = [];
  const longBad = [];
  its.forEach((it, i) => {
    const ls = bodyLines(it.body);
    if (!it.body.trim()) { lineBad.push(`${label(i)} 本文なし`); return; }
    if (ls.length < RANGE.linesMin || ls.length > RANGE.linesMax) lineBad.push(`${label(i)} ${ls.length}行`);
    if (ls.some((l) => !l)) lineBad.push(`${label(i)} 空行あり`);
    ls.forEach((l, j) => { if (l.length > RANGE.line) longBad.push(`${label(i)} ${j + 1}行目 ${l.length}字「${l.slice(0, 12)}…」`); });
  });
  add('Q3-2〜3行で空行なし', 'FAIL', its.length > 0 && lineBad.length === 0, lineBad.length ? lineBad.join(' / ') : its.length ? `${its.length}本とも${RANGE.linesMin}〜${RANGE.linesMax}行・空行なし` : '0本');
  add(`Q4-各行${RANGE.line}字以下`, 'FAIL', its.length > 0 && longBad.length === 0, longBad.length ? longBad.join(' / ') : its.length ? `${its.length}本とも${RANGE.line}字以下` : '0本');

  const chars = its.map((it, i) => {
    const n = cnt(it.body);
    return { no: i + 1, chars: n, ok: n >= RANGE.min && n <= RANGE.max };
  });
  add(`Q5-${RANGE.min}〜${RANGE.max}字`, 'FAIL', chars.length > 0 && chars.every((c) => c.ok),
    chars.length ? `${formatChars(chars)} (${RANGE.min}-${RANGE.max})` : '0本');

  const endBad = [];
  its.forEach((it, i) => {
    const rule = ENDINGS[i];
    const body = it.body.trim();
    if (!body || !rule || rule === 'any') return;
    const q = QMARK_END.test(body);
    if (rule === 'q' && !q) endBad.push(`${label(i)}（${TYPES[i]}）が「？」で終わらない`);
    if (rule === 'no-q' && q) endBad.push(`${label(i)}（${TYPES[i]}）が「？」で終わる`);
  });
  add('Q6-終わり方', 'FAIL', its.length > 0 && endBad.length === 0, endBad.length ? endBad.join(' / ') : '問い1 は言い切り・問い2・3・5 は「？」で終わる');

  const tagBad = its.map((it, i) => [label(i), (it.body.match(TAG_URL_AT) || [])[0]]).filter(([, h]) => h);
  add('Q7-ハッシュタグ・URL・@なし', 'FAIL', tagBad.length === 0, tagBad.length ? tagBad.map(([l, h]) => `${l}「${h}」`).join(' / ') : '0件');

  const endingBad = [];
  its.forEach((it, i) => {
    const t = it.body.replace(/すみません/g, '');
    for (const [name, re] of NG_ENDINGS) if ((t.match(re) || []).length) endingBad.push(`${label(i)}「${name}」`);
  });
  add('Q8-使わない語尾なし', 'FAIL', endingBad.length === 0, endingBad.length ? endingBad.join(' / ') : '0件（ません・でしょうか・ですよね）');

  const meanBad = its.map((it, i) => [label(i), it.body.replace(/\s/g, '').match(MEANING_RE)]).filter(([, m]) => m);
  add('Q9-「意味あるの」の形なし', 'FAIL', meanBad.length === 0, meanBad.length ? meanBad.map(([l, m]) => `${l}「${m[0]}」`).join(' / ') : '0件');

  const dupOf = (fn) => {
    const seen = new Map();
    its.forEach((it, i) => { const k = fn(it.body); if (k) seen.set(k, [...(seen.get(k) || []), label(i)]); });
    return [...seen].filter(([, ls]) => ls.length > 1);
  };
  const dups = [...dupOf(opener).map(([k, ls]) => `書き出し「${k}」が${ls.join('・')}`), ...dupOf(closer).map(([k, ls]) => `締め「${k}」が${ls.join('・')}`)];
  add('Q10-書き出し・締めの重なりなし', 'WARN', dups.length === 0, dups.length ? dups.join(' / ') : '重なりなし（書き出し4字・締め6字で比べる）');

  const pool = others.map((s) => String(s).replace(/\s/g, '')).join('\n');
  const copied = [];
  its.forEach((it, i) => { for (const s of sentencesOf(it.body)) if (s.length >= 10 && pool.includes(s)) copied.push(`${label(i)}「${s.slice(0, 16)}${s.length > 16 ? '…' : ''}」`); });
  add('Q11-長文A・投稿1〜9と同じ文なし', 'WARN', copied.length === 0, copied.length ? copied.join(' / ') : `0件（10字以上の文を ${others.length}本と比べた）`);
  return res;
}

/** 字数の並び「1=45字・2=60字・3=95字（範囲外）」 */
const formatChars = (chars) => chars.map((c) => `${c.no}=${c.chars}字${c.ok ? '' : '（範囲外）'}`).join('・');

// --- debate-why.txt（§3・§5）-------------------------------------------------
const WHY_RE = /^問い(\d+)\s*(賛成|答えA)\s*[:：]\s*(.*?)\s*[\/／]\s*(反対|答えB)\s*[:：]\s*(.*?)\s*$/;
// 「賛否が分かれていない」返信（§3）。記号と空白を除いてから、これだけかを見る
const NON_ANSWERS = ['特にない', '特になし', '特にありません', '人による', '人それぞれ', '場合による', 'ケースバイケース', 'なし', 'ない'];
const normReply = (s) => String(s).replace(/[\s、。，．,.!！?？「」『』（）()・…〜~]/g, '');
const WHY_SHORT = 8;

/**
 * debate-why.txt の判定（check-debate.js の W1〜W6）。
 * 戻り値: [{ id, level, ok, detail }]（W6 だけ WARN）
 */
function whyChecks(text) {
  const ls = String(text).replace(/\r\n?/g, '\n').split('\n').map((l) => l.trim()).filter(Boolean);
  const res = [];
  const add = (id, level, ok, detail) => res.push({ id, level, ok, detail });
  const nums = ls.map((l) => (l.match(/^問い(\d+)/) || [])[1] || '?');
  add('W1-5行で問い1〜5の順', 'FAIL', ls.length === TYPES.length && nums.every((n, i) => n === String(i + 1)), `${ls.length}行（${nums.join(',') || 'なし'}）`);
  const parsed = ls.map((l) => l.match(WHY_RE));
  const formBad = [];
  parsed.forEach((m, i) => {
    if (!m) { formBad.push(`${i + 1}行目「${ls[i].slice(0, 20)}」`); return; }
    const pairOk = (m[2] === '賛成' && m[4] === '反対') || (m[2] === '答えA' && m[4] === '答えB');
    if (!pairOk) formBad.push(`問い${m[1]} が「${m[2]}／${m[4]}」の組`);
    else if (['1', '4'].includes(m[1]) && m[2] !== '賛成') formBad.push(`問い${m[1]} は「賛成: … / 反対: …」で書く`);
  });
  add('W2-賛成/反対か答えA/答えBの形', 'FAIL', ls.length > 0 && formBad.length === 0, formBad.length ? formBad.join(' / ') : `${ls.length}行とも形が合う`);
  const ok = parsed.filter(Boolean);
  const empty = ok.filter((m) => !normReply(m[3]) || !normReply(m[5])).map((m) => `問い${m[1]}`);
  add('W3-返信が空でない', 'FAIL', empty.length === 0, empty.length ? empty.join('・') : `${ok.length}行とも2つある`);
  const same = ok.filter((m) => normReply(m[3]) && normReply(m[3]) === normReply(m[5])).map((m) => `問い${m[1]}`);
  add('W4-2つの返信が同じでない', 'FAIL', same.length === 0, same.length ? same.join('・') : '0件');
  const non = ok.flatMap((m) => [[m[1], m[2], m[3]], [m[1], m[4], m[5]]]).filter(([, , r]) => NON_ANSWERS.includes(normReply(r)));
  add('W5-「特にない」「人による」だけの返信なし', 'FAIL', non.length === 0, non.length ? non.map(([n, k, r]) => `問い${n} ${k}「${r}」`).join(' / ') : '0件');
  const short = ok.filter((m) => m[2] === '賛成').flatMap((m) => [[m[1], m[2], m[3]], [m[1], m[4], m[5]]]).filter(([, , r]) => normReply(r) && cnt(r) < WHY_SHORT);
  add(`W6-賛成・反対の返信が${WHY_SHORT}字以上`, 'WARN', short.length === 0, short.length ? short.map(([n, k, r]) => `問い${n} ${k}「${r}」${cnt(r)}字`).join(' / ') : '0件（具体的に書けているかの目安）');
  return res;
}

/** 判定の行（verify-longpost.js・check-debate.js が同じ形で書く）。WARN の項目で ok のものは PASS */
const lineOf = (c) => `${c.ok ? 'PASS' : c.level} ${c.id}: ${c.detail}`;

module.exports = {
  DEBATE_NAME, DEBATE_SEC, TYPES, ENDINGS, HEAD_RE, RANGE, NON_ANSWERS,
  parseDebate, shapeErrors, bodyChecks, whyChecks, formatChars, lineOf, cnt,
};
