"use strict";

// Plugin 内の Unicode 境界をここに固定する。RegExp は global state を持つため、
// 実行ごとに生成して利用者間で lastIndex を共有しない。
const EMOJI_PATTERN = "\\p{Extended_Pictographic}(?:️|‍\\p{Extended_Pictographic})*";

function findEmoji(text) {
  return String(text).match(new RegExp(EMOJI_PATTERN, "gu")) || [];
}

function findEmojiByLine(text) {
  const hits = [];
  String(text).split("\n").forEach((line, index) => {
    const emoji = findEmoji(line);
    if (emoji.length > 0) hits.push({ line: index + 1, emoji });
  });
  return hits;
}

function collectStringLeaves(value, field = "") {
  if (typeof value === "string") return [{ field: field || "$", value }];
  if (Array.isArray(value)) {
    return value.flatMap((item, index) => collectStringLeaves(item, `${field}[${index}]`));
  }
  if (value && typeof value === "object") {
    return Object.entries(value).flatMap(([key, item]) =>
      collectStringLeaves(item, field ? `${field}.${key}` : key));
  }
  return [];
}

function findDisallowedSymbols(text, allowedSymbols) {
  const allowed = new Set(allowedSymbols);
  return [...String(text)].filter((character) => {
    if (allowed.has(character)) return false;
    if (findEmoji(character).length > 0) return false;
    return /\p{S}/u.test(character);
  });
}

function validateVisualTextLeaves(value, textRules) {
  const violations = [];
  for (const leaf of collectStringLeaves(value)) {
    for (const word of textRules.forbiddenWords) {
      if (leaf.value.includes(word)) {
        violations.push({
          field: leaf.field,
          rule: "VA-C05",
          detail: `禁止語「${word}」を含む: "${leaf.value}"`,
        });
      }
    }

    const emoji = findEmoji(leaf.value);
    if (emoji.length > 0) {
      violations.push({
        field: leaf.field,
        rule: "VA-C06",
        detail: `絵文字を含む: ${emoji.join(" ")}`,
      });
    }

    const symbols = [...new Set(findDisallowedSymbols(leaf.value, textRules.allowedSymbols))];
    if (symbols.length > 0) {
      violations.push({
        field: leaf.field,
        rule: "VA-C08",
        detail: `未許可の記号を含む: ${symbols.join(" ")}。許可: ${textRules.allowedSymbols.join(" ")}`,
      });
    }
  }
  return violations;
}

// --- 文の切れ目 -------------------------------------------------------------
// 長文Bの「1文」の定義はここに1つだけ置く。format-blocks.js が長文Bを割る点と、
// validate-headings.js の F5 が「1行に2文以上」と数える点は、どちらも scanSentenceBreaks の切れ目を使う。
// 作る側と測る側で切れ目を別々に書くと、括弧の中の問いかけのような本人の自然な文が必ずどちらかで落ちるため。
// （style-profile-lib.js の splitSentences は文体を数えるための別の物差しで、ここには含めない）
const SENTENCE_OPEN_BRACKETS = "「『（(【［〔《〈“‘";
const SENTENCE_CLOSE_BRACKETS = "」』）)】］〕》〉”’";
const SENTENCE_TERMINATORS = "。？！!?";

/**
 * 1行の中の文の切れ目を返す。戻り値 { breaks, depth }:
 *   breaks  切れ目の位置（その位置の文字から次の文が始まる）。行末は切れ目に入れない
 *   depth   行末での括弧の深さ（次の行へ引き継ぐとき用）
 * startDepth は行頭での括弧の深さ（括弧が前の行で開いたままのとき 1 以上）。
 *
 * 切れ目の決め方:
 *   「。」の直後ではいつも切る（括弧の中でも、直後に閉じ括弧が続くときも切る）
 *   括弧（「」『』（）など）の外にある全角の「？」「！」は文の終わりとして切る:
 *     直後に文末の記号（。？！!?）が続くときは、その並びを1組の文末として並びの後ろで切る（「？！」「？!」の間では切らない）
 *     並びの直後が閉じ括弧のときは切らない
 *   括弧の中の「？」「！」は1文の一部として切らない。半角の「!」「?」だけの並びでは切らない
 */
function scanSentenceBreaks(text, startDepth = 0) {
  const line = String(text);
  const breaks = [];
  let depth = startDepth;
  let pending = false; // 括弧の外の「？」「！」で始まった文末の記号の並びの中にいる
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (SENTENCE_OPEN_BRACKETS.includes(c)) depth++;
    else if (SENTENCE_CLOSE_BRACKETS.includes(c)) depth = Math.max(0, depth - 1);
    if ((c === "？" || c === "！") && depth === 0) pending = true;
    const next = line[i + 1];
    if (next === undefined) break;
    if (c === "。") { breaks.push(i + 1); pending = false; continue; }
    if (pending && !SENTENCE_TERMINATORS.includes(next)) {
      if (!SENTENCE_CLOSE_BRACKETS.includes(next)) breaks.push(i + 1);
      pending = false;
    }
  }
  return { breaks, depth };
}

/**
 * 1行を scanSentenceBreaks の切れ目で文に割る（format-blocks.js が長文Bを作るときに使う）。
 * startDepth は行頭での括弧の深さ。前の行で開いた括弧の中から始まる行は 1 以上を渡す
 * （渡さないと、前の行から続く括弧の中の「？」「！」で割ってしまう）。
 * 次の行へ渡す深さは stepSentenceLine で決める（F5 と同じ点で 0 に戻すため）。
 */
function splitSentences(text, startDepth = 0) {
  const line = String(text);
  const out = [];
  let from = 0;
  for (const at of scanSentenceBreaks(line, startDepth).breaks) {
    out.push(line.slice(from, at));
    from = at;
  }
  if (from < line.length) out.push(line.slice(from));
  return out;
}

/**
 * 長文Bの本文を1行ずつ進めるときの1行分。括弧の深さをどこで次の行へ持ち越し、どこで 0 に戻すかはここだけが決める
 * （validate-headings.js の F5 と、format-blocks.js が次の行へ渡す深さの両方がこれを使う）。
 * 空行（前後の空白を除いて空）と skipLine が真を返す行（`【…】` の見出し行など）は判定せず、深さを 0 に戻す。
 * それ以外の行は NFC にして前後の空白を除いてから scanSentenceBreaks に depth を渡して数える。
 * 戻り値 { breaks, depth, skipped }: breaks はその行の切れ目、depth は次の行の行頭での深さ、skipped は判定しなかった行か
 */
function stepSentenceLine(raw, depth, skipLine = () => false) {
  const text = String(raw).normalize("NFC").trim();
  if (text === "" || skipLine(raw)) return { breaks: [], depth: 0, skipped: true };
  const result = scanSentenceBreaks(text, depth);
  return { breaks: result.breaks, depth: result.depth, skipped: false };
}

/**
 * 行の並び（長文Bの本文）のうち、行の中に文の切れ目がある行（1行に2文以上を詰めた行）を返す。
 * validate-headings.js の F5 が使う。切れ目は scanSentenceBreaks と同じなので、format-blocks.js が割った行は落ちない。
 * 括弧の深さは前の行から引き継ぐ（1文を「、」で複数行に割ると、括弧が前の行で開いたままになるため）。
 * 空行と skipLine が真を返す行（`【…】` の見出し行など）は判定せず、括弧の深さを0に戻す（stepSentenceLine）。
 * 各行は NFC にして前後の空白を除いてから見る。戻り値: [{ index, breaks }]（index は lines の添え字）
 */
function findLinesWithSentenceBreak(lines, skipLine = () => false) {
  const hits = [];
  let depth = 0;
  lines.forEach((raw, index) => {
    const step = stepSentenceLine(raw, depth, skipLine);
    if (step.breaks.length > 0) hits.push({ index, breaks: step.breaks });
    depth = step.depth;
  });
  return hits;
}

module.exports = {
  collectStringLeaves,
  findEmoji,
  findEmojiByLine,
  findLinesWithSentenceBreak,
  scanSentenceBreaks,
  splitSentences,
  stepSentenceLine,
  validateVisualTextLeaves,
};
