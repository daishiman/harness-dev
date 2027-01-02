#!/usr/bin/env node
/**
 * validate-headings.js - 見出し構造の絶対ルール検証（決定論的処理）
 *
 * 長文Aパターン（文脈改行型）の見出し構造が
 * prompts/x-longpost-optimize-length.md §4.2 の絶対ルールを満たすか検証する。
 *
 * 検証項目:
 *   H1  先頭の非空行が見出し1（# ）で始まる
 *   H2  見出し1は本文中にちょうど1つ
 *   H3  見出し1のタイトルが50文字以内
 *   H4  見出し1の後に見出し2（## ）が必ず1つ以上存在する
 *   H4b 見出し1と最初の見出し2の間はリード文のみ（見出しを挟まず、空行を除き最大行数以内）
 *   H5  見出し2が3〜8個ある（デフォルトは警告のみ。--strict-h2-count でFAIL扱い）
 *   H6  見出しに絵文字が含まれない
 *   H7  見出し3以下（###）を使っていない
 *   H8  見出し1が --title と完全一致する（--text 使用時は --title 必須。--allow-no-title で省略可）
 *   H9  見出し2の長さが12〜28字の範囲内（範囲外は警告）
 *   H10 見出し2が構成の役割名そのものになっていない（一覧は style-profile-lib.js の NG_ROLE_HEADINGS。
 *       references/heading-title-guide.md の NG 役割名と references/heading-structure-rules.md の H10 の語。
 *       前後の空白と【】を除いてから完全一致で比べる）
 *   H11 見出しに予備知識が要る語がない（警告のみ。終了コードは変えない）。見る行は見出し1・見出し2と、
 *       --file のときはタイトルの節・キャッチコピーの節の行。語の一覧と拾い方は style-profile-lib.js の findJargon
 *       （当たった行ごとに語と言い換えの例を出す）
 *   （references/ は skills/run-x-longpost-create/references/ を指す）
 *
 * --file でファイル全体を渡した場合の追加検証:
 *   F1  Bパターン先頭行が見出し1のタイトルと完全一致する
 *   F2  `# タイトル` セクションの値が見出し1のタイトルと完全一致する
 *   F3  ファイル名のタイトル部が見出し1のタイトル（サニタイズ後）と完全一致する
 *   F4  Markdown 見出しを除いた A 本文と、先頭タイトルと `【…】` 見出し行を除いた B 本文が空白正規化後に同値
 *       （外す `【…】` 行は F6 と同じく bHeadingTexts が見出しに数えた行だけ。A の本文にもある `【…】` だけの行は B に残して比べる）
 *   F5  B の非空本文行に2文以上を詰めない（1文が複数行にまたがる文脈改行は正。`【…】` の見出し行は対象外）
 *       （文の切れ目は format-blocks.js が長文Bを割る点と同じ。判定は lib/text-rules.js の findLinesWithSentenceBreak。
 *       括弧の中の「？」「！」は1文の一部として数えない）
 *   F6  B の見出しが `【…】` で囲まれ、A の見出し2と順序込みで一致する
 *       （A の本文にもある `【…】` だけの行は B でも見出しに数えない。判定は style-profile-lib.js の bHeadingTexts）
 *
 * 使用例:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --file "/path/to/X長文投稿-prompt作成 - 2026-08-11_タイトル.md"
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --text "$(cat body.txt)" --title "タイトル"
 *
 * 終了コード: 0 = 全項目PASS / 1 = FAILあり / 2 = 引数エラー / 3 = ファイルが読めない・Aパターン直後のコードブロックが無い
 */

const fs = require("fs");
const path = require("path");
const { findEmoji, findLinesWithSentenceBreak } = require("./lib/text-rules.js");
// 見出しの判定（A の `#`・`##` と B の `【…】`）は format-blocks.js の buildB・verify-longpost.js の L6 と共通。
// H10 の役割名・H11 の予備知識が要る語・節の取り出しも lib に1つだけ置く
const { aHeadingOf, isBHeadingLine, aH2Texts: aH2TextsOf, bHeadingTexts: bHeadingTextsOf, NG_ROLE_HEADINGS, findJargon, extractParts } = require("./style-profile-lib");

const EXIT_PASS = 0;
const EXIT_FAIL = 1;
const EXIT_ARGS_ERROR = 2;
const EXIT_FILE_ERROR = 3;

const DEFAULT_MAX_TITLE_CHARS = 50;
const DEFAULT_MIN_H2 = 3;
const DEFAULT_MAX_H2 = 8;
// 見出し1と最初の見出し2の間に置けるリード文（冒頭フック）の最大行数・最大文字数
const DEFAULT_MAX_LEAD_LINES = 8;
const DEFAULT_MAX_LEAD_CHARS = 300;
// 見出し2の推奨長（範囲外は警告）
const DEFAULT_MIN_H2_CHARS = 12;
const DEFAULT_MAX_H2_CHARS = 28;

const FILENAME_PREFIX = "X長文投稿-prompt作成 - ";

function showHelp() {
  console.log(`
Usage: node validate-headings.js (--file <path> | --text <string>) [options]

Options:
  --file <path>       検証対象の生成ファイル（Aパターンのコードブロックを自動抽出）
  --text <string>     Aパターン本文を直接渡す（--file との排他）
  --title <string>    期待する見出し1タイトル（--text 使用時は必須）
  --allow-no-title    --text 使用時に --title の指定を省略する（H8は判定しない）
  --max-title <n>     見出し1の最大文字数（デフォルト: ${DEFAULT_MAX_TITLE_CHARS}）
  --min-h2 <n>        見出し2の最小個数（デフォルト: ${DEFAULT_MIN_H2}）
  --max-h2 <n>        見出し2の最大個数（デフォルト: ${DEFAULT_MAX_H2}）
  --min-h2-chars <n>  見出し2の最小文字数（デフォルト: ${DEFAULT_MIN_H2_CHARS}・警告）
  --max-h2-chars <n>  見出し2の最大文字数（デフォルト: ${DEFAULT_MAX_H2_CHARS}・警告）
  --strict-h2-count   見出し2の個数を警告でなくFAIL扱いにする
  --strict-adjacent   見出し1の直後（リード文なし）に見出し2を強制する
  --max-lead-lines <n> リード文の最大行数（デフォルト: ${DEFAULT_MAX_LEAD_LINES}）
  --max-lead-chars <n> リード文の最大文字数（デフォルト: ${DEFAULT_MAX_LEAD_CHARS}）
  -h, --help          このヘルプを表示

警告だけの項目（warnings に出し、終了コードは変えない）:
  H5  見出し2の個数（--strict-h2-count のときは FAIL）
  H9  見出し2の長さ
  H11 見出しに予備知識が要る語（見出し1・見出し2。--file のときはタイトルの節・キャッチコピーの節も。
      当たった行ごとに語と言い換えの例を出す。一覧は style-profile-lib.js の findJargon）

終了コード: 0 = PASS / 1 = FAIL / 2 = 引数エラー / 3 = ファイルが読めない・Aパターン直後のコードブロックが無い
`);
}

function parseArgs(argv) {
  const result = {
    maxTitle: DEFAULT_MAX_TITLE_CHARS,
    minH2: DEFAULT_MIN_H2,
    maxH2: DEFAULT_MAX_H2,
    maxLeadLines: DEFAULT_MAX_LEAD_LINES,
    maxLeadChars: DEFAULT_MAX_LEAD_CHARS,
    minH2Chars: DEFAULT_MIN_H2_CHARS,
    maxH2Chars: DEFAULT_MAX_H2_CHARS,
    strictH2Count: false,
    strictAdjacent: false,
    allowNoTitle: false,
  };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "-h" || argv[i] === "--help") result.help = true;
    else if (argv[i] === "--file" && argv[i + 1] !== undefined) result.file = argv[++i];
    else if (argv[i] === "--text" && argv[i + 1] !== undefined) result.text = argv[++i];
    else if (argv[i] === "--title" && argv[i + 1] !== undefined) result.title = argv[++i];
    else if (argv[i] === "--max-title" && argv[i + 1] !== undefined) result.maxTitle = parseInt(argv[++i], 10);
    else if (argv[i] === "--min-h2" && argv[i + 1] !== undefined) result.minH2 = parseInt(argv[++i], 10);
    else if (argv[i] === "--max-h2" && argv[i + 1] !== undefined) result.maxH2 = parseInt(argv[++i], 10);
    else if (argv[i] === "--max-lead-lines" && argv[i + 1] !== undefined) result.maxLeadLines = parseInt(argv[++i], 10);
    else if (argv[i] === "--max-lead-chars" && argv[i + 1] !== undefined) result.maxLeadChars = parseInt(argv[++i], 10);
    else if (argv[i] === "--min-h2-chars" && argv[i + 1] !== undefined) result.minH2Chars = parseInt(argv[++i], 10);
    else if (argv[i] === "--max-h2-chars" && argv[i + 1] !== undefined) result.maxH2Chars = parseInt(argv[++i], 10);
    else if (argv[i] === "--allow-no-title") result.allowNoTitle = true;
    else if (argv[i] === "--strict-h2-count") result.strictH2Count = true;
    else if (argv[i] === "--strict-adjacent") result.strictAdjacent = true;
  }
  return result;
}

function countChars(text) {
  // NFD 保存（macOS の濁点分解）でも同じ文字数になるよう NFC へ正規化してから数える
  return [...text.normalize("NFC")].length;
}

/** generate-filename.js の sanitizeTitle と同一ロジック */
function sanitizeTitle(title) {
  return title.replace(/[\\/:*?"<>|]/g, "").replace(/\s+/g, "_");
}

/**
 * 指定見出し直後のフェンス付きコードブロック本体を取り出す。
 * 見つからない場合は null。
 */
function extractCodeBlockAfter(fileText, headingRe) {
  const lines = fileText.split("\n");
  let start = -1;
  for (let i = 0; i < lines.length; i++) {
    if (headingRe.test(lines[i])) { start = i; break; }
  }
  if (start === -1) return null;

  let fenceStart = -1;
  for (let i = start + 1; i < lines.length; i++) {
    if (/^```/.test(lines[i])) { fenceStart = i; break; }
    // 次の見出しに到達したらコードブロックなしと判断
    if (/^#{1,2}\s/.test(lines[i])) return null;
  }
  if (fenceStart === -1) return null;

  const body = [];
  for (let i = fenceStart + 1; i < lines.length; i++) {
    if (/^```/.test(lines[i])) return body.join("\n");
    body.push(lines[i]);
  }
  return null;
}

/** `# タイトル` セクション直下の `- 値` を取り出す */
function extractTitleSection(fileText) {
  const lines = fileText.split("\n");
  for (let i = 0; i < lines.length; i++) {
    if (/^#\s*タイトル\s*$/.test(lines[i])) {
      for (let j = i + 1; j < lines.length; j++) {
        const line = lines[j];
        if (line.trim() === "") continue;
        if (/^#{1,6}\s/.test(line)) return null;
        const m = line.match(/^-\s+(.*\S)\s*$/);
        return m ? m[1] : null;
      }
      return null;
    }
  }
  return null;
}

/** ファイル名からタイトル部（`_` 以降・拡張子除く）を取り出す */
function extractFilenameTitle(filePath) {
  const base = path.basename(filePath, ".md");
  if (!base.startsWith(FILENAME_PREFIX)) return null;
  const rest = base.slice(FILENAME_PREFIX.length);
  const m = rest.match(/^\d{4}-\d{2}-\d{2}_(.+)$/);
  return m ? m[1] : null;
}

/** 改行形式の差だけを無視するため、Unicode と空白を正規化する。 */
function normalizeComparableBody(text) {
  return String(text).normalize("NFC").replace(/\s+/gu, "");
}

/** A の表示用 Markdown 見出しを除き、本文だけを比較可能な形にする。 */
function extractComparableABody(aBody) {
  return normalizeComparableBody(
    String(aBody)
      .split("\n")
      .filter(line => !/^#{1,6}\s+\S/u.test(line.trim()))
      .join("\n")
  );
}

/** B の先頭非空行（確定タイトル）を除き、本文行を返す。 */
function extractBBodyLines(bBody) {
  const lines = String(bBody).split("\n");
  const titleIndex = lines.findIndex(line => line.trim() !== "");
  return titleIndex === -1 ? [] : lines.slice(titleIndex + 1);
}

// B の見出し行（`【…】` だけの行）の判定は style-profile-lib.js の isBHeadingLine（NFC・前後の空白を除いてから見る）

/**
 * F4 で A の本文と比べる B の本文行を返す（先頭タイトルの後ろの行から、見出しに数えた `【…】` 行を除いたもの）。
 * どの `【…】` 行を見出しに数えるかは style-profile-lib.js の bHeadingTexts に任せる（F6・verify-longpost.js の L6 と同じ数え方）。
 * A の本文にもある `【…】` だけの行（告知の題名など）は見出しに数えないので、B から外さずに残して A の本文と比べる。
 * bHeadingTexts は B の行を先頭から順に見て決めるため、行 j までの B で数えた見出しの数が
 * 行 j-1 までより1つ増えたときだけ、行 j を見出しとして外す。
 */
function extractComparableBLines(bBody, aBody) {
  const lines = String(bBody).split("\n");
  const titleIndex = lines.findIndex(line => line.trim() !== "");
  if (titleIndex === -1) return [];
  const out = [];
  let counted = 0;
  for (let j = titleIndex + 1; j < lines.length; j++) {
    if (!isBHeadingLine(lines[j])) {
      out.push(lines[j]);
      continue;
    }
    const n = bHeadingTextsOf(lines.slice(0, j + 1).join("\n"), aBody).length;
    if (n === counted) out.push(lines[j]); // A の本文にもある `【…】` 行: 見出しに数えないので本文に残す
    counted = n;
  }
  return out;
}

// F5（B の1行に2文以上を詰めない）の文の切れ目は lib/text-rules.js の findLinesWithSentenceBreak が持つ。
// format-blocks.js が長文Bを割る点と同じ切れ目なので、ここに別の判定を書かない。
// B は文字数でなく文脈（文節・句読点の切れ目）で改行するため、1文が複数行にまたがるのは正しい。
// 禁じるのは「行の中に文の切れ目がある」ことだけ（括弧の中の「？」「！」は1文の一部として数えない）

function analyzeBody(body, opts) {
  const lines = body.split("\n");
  const checks = [];

  // 見出し行の収集（コードフェンス内は対象外だが、本文自体がブロック内なので単純走査で足りる）
  const headings = [];
  lines.forEach((line, i) => {
    const h = aHeadingOf(line);
    if (h) headings.push({ line: i + 1, level: h.level, text: h.text });
  });

  const firstNonEmptyIndex = lines.findIndex(l => l.trim() !== "");
  const firstNonEmpty = firstNonEmptyIndex === -1 ? "" : lines[firstNonEmptyIndex];
  const h1s = headings.filter(h => h.level === 1);
  const h2s = headings.filter(h => h.level === 2);
  const deep = headings.filter(h => h.level >= 3);

  const startsWithH1 = /^#\s+\S/.test(firstNonEmpty);
  checks.push({
    id: "H1",
    name: "先頭が見出し1",
    ok: startsWithH1,
    detail: startsWithH1 ? `先頭行: ${firstNonEmpty}` : `先頭の非空行が見出し1ではない: ${firstNonEmpty || "(本文が空)"}`,
  });

  checks.push({
    id: "H2",
    name: "見出し1は1つ",
    ok: h1s.length === 1,
    detail: `見出し1の個数: ${h1s.length}`,
  });

  const title = h1s.length > 0 ? h1s[0].text : null;
  const titleLength = title === null ? 0 : countChars(title);
  checks.push({
    id: "H3",
    name: "見出し1が50文字以内",
    ok: title !== null && titleLength <= opts.maxTitle,
    detail: title === null
      ? "見出し1が存在しない"
      : `${titleLength}文字 / 上限${opts.maxTitle}文字`,
  });

  // H4: 見出し1の後に見出し2が必ず存在すること（絶対ルール）
  const h1Line = h1s.length > 0 ? h1s[0].line : null;
  const firstH2 = h1Line === null ? null : (h2s.find(h => h.line > h1Line) || null);
  checks.push({
    id: "H4",
    name: "見出し1の後に見出し2が存在",
    ok: firstH2 !== null,
    detail: h1Line === null
      ? "見出し1が存在しない"
      : firstH2 === null
        ? "見出し1の後に見出し2（##）が1つも存在しない"
        : `最初の見出し2: ${firstH2.text}`,
  });

  // H4b: 見出し1と最初の見出し2の間はリード文（冒頭フック）のみ
  let lead = [];
  let leadHasHeading = false;
  if (h1Line !== null && firstH2 !== null) {
    const between = lines.slice(h1Line, firstH2.line - 1);
    lead = between.filter(l => l.trim() !== "");
    leadHasHeading = lead.some(l => /^#{1,6}\s/.test(l));
  }
  const leadChars = countChars(lead.join(""));
  // H4 未達（見出し2がゼロ）のときは H4b を skipped 扱いにし、本質的な指摘（H4）を埋もれさせない
  const leadSkipped = firstH2 === null;
  const leadOk = leadSkipped
    ? true
    : !leadHasHeading
      && (opts.strictAdjacent ? lead.length === 0 : lead.length <= opts.maxLeadLines && leadChars <= opts.maxLeadChars);
  checks.push({
    id: "H4b",
    name: opts.strictAdjacent
      ? "見出し1の直後が見出し2（リード文なし）"
      : `見出し1と最初の見出し2の間はリード文のみ（${opts.maxLeadLines}行・${opts.maxLeadChars}字以内）`,
    ok: leadOk,
    ...(leadSkipped ? { severity: "skipped" } : {}),
    detail: leadSkipped
      ? "見出し2が存在しないため判定をスキップ（H4を先に解消する）"
      : leadHasHeading
        ? "リード文に見出しが混入している"
        : `リード文 ${lead.length}行 / ${leadChars}文字`,
  });

  const h2CountOk = h2s.length >= opts.minH2 && h2s.length <= opts.maxH2;
  checks.push({
    id: "H5",
    name: `見出し2が${opts.minH2}〜${opts.maxH2}個`,
    // 「3〜8個」は目安のため、デフォルトは警告扱い
    ok: opts.strictH2Count ? h2CountOk : true,
    severity: h2CountOk ? "info" : "warning",
    detail: h2CountOk
      ? `見出し2の個数: ${h2s.length}`
      : `見出し2の個数: ${h2s.length}（目安${opts.minH2}〜${opts.maxH2}個から外れている${opts.strictH2Count ? "" : "・警告"}）`,
  });

  const emojiHeadings = headings
    .filter(h => findEmoji(h.text).length > 0)
    .map(h => `L${h.line}: ${h.text}`);
  checks.push({
    id: "H6",
    name: "見出しに絵文字なし",
    ok: emojiHeadings.length === 0,
    detail: emojiHeadings.length === 0 ? "絵文字なし" : `絵文字あり: ${emojiHeadings.join(" / ")}`,
  });

  checks.push({
    id: "H7",
    name: "見出し3以下を使わない",
    ok: deep.length === 0,
    detail: deep.length === 0 ? "見出し3以下なし" : `検出: ${deep.map(h => `L${h.line}: ${"#".repeat(h.level)} ${h.text}`).join(" / ")}`,
  });

  if (typeof opts.title === "string") {
    const expectedTitle = opts.title.normalize("NFC").trim();
    const actualTitle = title === null ? null : title.normalize("NFC");
    checks.push({
      id: "H8",
      name: "見出し1が指定タイトルと一致",
      ok: actualTitle === expectedTitle,
      detail: actualTitle === expectedTitle
        ? "一致"
        : `見出し1「${title}」 / 指定「${opts.title.trim()}」`,
    });
  }

  // H9: 見出し2の長さ（範囲外は警告。FAILにはしない）
  const h2LengthOut = h2s
    .map(h => ({ ...h, len: countChars(h.text) }))
    .filter(h => h.len < opts.minH2Chars || h.len > opts.maxH2Chars);
  checks.push({
    id: "H9",
    name: `見出し2の長さが${opts.minH2Chars}〜${opts.maxH2Chars}字`,
    ok: true,
    severity: h2LengthOut.length === 0 ? "info" : "warning",
    detail: h2LengthOut.length === 0
      ? `見出し2 ${h2s.length}件はすべて${opts.minH2Chars}〜${opts.maxH2Chars}字`
      : `範囲外 ${h2LengthOut.length}件: ${h2LengthOut.map(h => `L${h.line}(${h.len}字): ${h.text}`).join(" / ")}`,
  });

  // H10: 見出し2が構成の役割名そのもの（NG役割名と完全一致）になっていないか。前後の空白と【】を除いてから比べる
  const roleText = (text) => text.normalize("NFC").trim().replace(/^【(.*)】$/u, "$1").trim();
  const roleHeadings = h2s.filter(h => NG_ROLE_HEADINGS.includes(roleText(h.text)));
  checks.push({
    id: "H10",
    name: "見出し2が役割名そのものでない",
    ok: roleHeadings.length === 0,
    detail: roleHeadings.length === 0
      ? "役割名の見出しなし"
      : `役割名の見出し: ${roleHeadings.map(h => `L${h.line}: ${h.text}`).join(" / ")}（references/heading-title-guide.md の具体的なタイトルへ書き換える）`,
  });

  // H11: 見出しに予備知識が要る語（警告のみ）。見出し1・見出し2と、--file のときはタイトルの節・キャッチコピーの節の行
  const jargonLines = [
    ...headings.filter(h => h.level <= 2).map(h => ({ where: `見出し${h.level} L${h.line}`, text: h.text })),
    ...(opts.jargonLines || []),
  ]
    .map(item => ({ ...item, found: findJargon(item.text) }))
    .filter(item => item.found.length > 0);
  checks.push({
    id: "H11",
    name: "見出しに予備知識が要る語がない",
    ok: true,
    severity: jargonLines.length === 0 ? "info" : "warning",
    detail: jargonLines.length === 0
      ? "予備知識が要る語なし（一覧にある語と〇〇力の形だけを見た。一覧に無い語は人が確かめる）"
      : `${jargonLines.length}行: ${jargonLines.map(item => `${item.where}: ${item.text}（${item.found.map(f => `「${f.term}」→ 言い換えの例「${f.hint}」`).join("・")}）`).join(" / ")}`,
  });

  return { checks, title, h2Count: h2s.length, headings };
}

function main() {
  const args = parseArgs(process.argv);

  if (args.help) {
    showHelp();
    process.exit(EXIT_PASS);
  }

  if (!args.file && typeof args.text !== "string") {
    console.error(JSON.stringify({ error: "--file <path> または --text <string> を指定してください" }));
    showHelp();
    process.exit(EXIT_ARGS_ERROR);
  }

  if (args.file && typeof args.text === "string") {
    console.error(JSON.stringify({ error: "--file と --text は同時に指定できません" }));
    process.exit(EXIT_ARGS_ERROR);
  }

  // H8 を実効化する: --text 使用時は --title を必須にする（4箇所一致の唯一の破れ口を塞ぐ）
  if (typeof args.text === "string" && typeof args.title !== "string" && !args.allowNoTitle) {
    console.error(JSON.stringify({
      error: "--text 使用時は --title <string> が必須です（H8: 見出し1と確定タイトルの一致検証）",
      hint: "従来どおり --title なしで実行する場合は --allow-no-title を付けてください",
    }));
    process.exit(EXIT_ARGS_ERROR);
  }

  const numericArgs = [
    ["--max-title", args.maxTitle, 1],
    ["--min-h2", args.minH2, 1],
    ["--max-h2", args.maxH2, 1],
    ["--min-h2-chars", args.minH2Chars, 1],
    ["--max-h2-chars", args.maxH2Chars, 1],
    ["--max-lead-lines", args.maxLeadLines, 0],
    ["--max-lead-chars", args.maxLeadChars, 0],
  ];
  for (const [key, value, min] of numericArgs) {
    if (!Number.isInteger(value) || value < min) {
      console.error(JSON.stringify({ error: `${key} は${min}以上の整数で指定してください` }));
      process.exit(EXIT_ARGS_ERROR);
    }
  }

  let body;
  let fileText = null;
  const extraChecks = [];

  if (args.file) {
    try {
      fileText = fs.readFileSync(args.file, "utf8");
    } catch (err) {
      console.error(JSON.stringify({ error: `ファイルを読み込めません: ${args.file}`, message: err.message }));
      process.exit(EXIT_FILE_ERROR);
    }
    body = extractCodeBlockAfter(fileText, /^##\s*Aパターン/);
    if (body === null) {
      console.error(JSON.stringify({
        error: "`## Aパターン（文脈改行型）` 直後のコードブロックを抽出できません",
        hint: "assets/output-template.md の構造に一致しているか確認する",
      }));
      process.exit(EXIT_FILE_ERROR);
    }
  } else {
    body = args.text;
  }

  // H11 でも見る行: タイトルの節・キャッチコピーの節（--file のとき）。先頭の `- ` は外し、区切り線と `{{…}}` の置き場のままの行は見ない
  const jargonLines = [];
  if (fileText !== null) {
    const parts = extractParts(fileText);
    for (const [where, sectionBody] of [["タイトルの節", parts.title], ["キャッチコピーの節", parts.catchcopy]]) {
      for (const line of sectionBody.split("\n")) {
        if (/^\s*[-=]{3,}\s*$/.test(line) || /\{\{[^}]*\}\}/.test(line)) continue;
        const text = line.trim().replace(/^[-*]\s*/, "").trim();
        if (text) jargonLines.push({ where, text });
      }
    }
  }

  const analysis = analyzeBody(body, {
    maxTitle: args.maxTitle,
    minH2: args.minH2,
    maxH2: args.maxH2,
    maxLeadLines: args.maxLeadLines,
    maxLeadChars: args.maxLeadChars,
    minH2Chars: args.minH2Chars,
    maxH2Chars: args.maxH2Chars,
    strictH2Count: args.strictH2Count,
    strictAdjacent: args.strictAdjacent,
    title: args.title,
    jargonLines,
  });

  // ファイル全体を渡した場合の一貫性検証
  if (fileText !== null) {
    const title = analysis.title;

    const bBody = extractCodeBlockAfter(fileText, /^##\s*Bパターン/);
    const bFirst = bBody === null ? null : (bBody.split("\n").find(l => l.trim() !== "") || "").trim();
    extraChecks.push({
      id: "F1",
      name: "Bパターン先頭行が見出し1と一致",
      ok: bFirst !== null && title !== null && bFirst === title,
      detail: bBody === null
        ? "Bパターンのコードブロックを抽出できない"
        : `Bパターン先頭「${bFirst}」 / 見出し1「${title}」`,
    });

    const titleSection = extractTitleSection(fileText);
    extraChecks.push({
      id: "F2",
      name: "`# タイトル` セクションが見出し1と一致",
      ok: titleSection !== null && title !== null && titleSection === title,
      detail: titleSection === null
        ? "`# タイトル` セクションの値を抽出できない"
        : `セクション「${titleSection}」 / 見出し1「${title}」`,
    });

    // macOS は NFD で保存することがあるため、ファイル名と見出し1を NFC 同士で比較する
    const rawFilenameTitle = extractFilenameTitle(args.file);
    const filenameTitle = rawFilenameTitle === null ? null : rawFilenameTitle.normalize("NFC");
    const expected = title === null ? null : sanitizeTitle(title).normalize("NFC");
    extraChecks.push({
      id: "F3",
      name: "ファイル名のタイトル部が見出し1と一致",
      ok: filenameTitle !== null && expected !== null && filenameTitle === expected,
      detail: filenameTitle === null
        ? `ファイル名が命名規則（${FILENAME_PREFIX}YYYY-MM-DD_タイトル.md）に一致しない`
        : `ファイル名「${filenameTitle}」 / 見出し1（サニタイズ後）「${expected}」`,
    });

    const bBodyLines = bBody === null ? [] : extractBBodyLines(bBody);
    // F5 の対象行（`【…】` だけの行はすべて外す。F5 は文の数だけを見るため）
    const bProseLines = bBodyLines.filter(line => !isBHeadingLine(line));
    // A は Markdown 見出しを除いて比較するため、B も見出しの `【…】` 行を除いて比較する。
    // 外すのは F6 と同じ数え方で見出しに数えた行だけで、A の本文にもある `【…】` 行は残す
    const normalizedA = extractComparableABody(body);
    const normalizedB = normalizeComparableBody(bBody === null ? "" : extractComparableBLines(bBody, body).join("\n"));
    extraChecks.push({
      id: "F4",
      name: "A/B本文が空白・改行正規化後に同値",
      ok: bBody !== null && normalizedA === normalizedB,
      detail: bBody === null
        ? "Bパターンのコードブロックを抽出できない"
        : normalizedA === normalizedB
          ? `一致（正規化後 ${countChars(normalizedA)}文字）`
          : `不一致（A ${countChars(normalizedA)}文字 / B ${countChars(normalizedB)}文字）`,
    });

    // 文の切れ目は format-blocks.js と同じ（lib/text-rules.js）。`【…】` の見出し行は判定せず、括弧の深さをそこで0に戻す
    const invalidBLines = findLinesWithSentenceBreak(bBodyLines, isBHeadingLine)
      .map(hit => ({ line: bBodyLines[hit.index], lineNumber: hit.index + 2 }));
    extraChecks.push({
      id: "F5",
      name: "B本文に1行2文が無い",
      ok: bBody !== null && invalidBLines.length === 0 && bProseLines.some(line => line.trim() !== ""),
      detail: bBody === null
        ? "Bパターンのコードブロックを抽出できない"
        : invalidBLines.length > 0
          ? `1行に2文以上を詰めた本文行: ${invalidBLines.map(item => `B内L${item.lineNumber}: ${item.line.trim()}`).join(" / ")}`
          : bProseLines.some(line => line.trim() !== "")
            ? "2文以上を詰めた非空本文行なし（1文が複数行にまたがる文脈改行は正。`【…】` の見出し行は対象外）"
            : "Bパターンの本文が空",
    });

    // F6: B の見出しが `【…】` で囲まれ、A の見出し2と順序込みで一致する
    // B の `【…】` 行のうち、A の本文にもある `【…】` 行（告知の題名など）は見出しに数えない（style-profile-lib.js の bHeadingTexts）
    const aH2Texts = aH2TextsOf(body);
    const bHeadingTexts = bBody === null ? [] : bHeadingTextsOf(bBody, body);
    // `【】` が付いていない見出し行の取りこぼしを拾う（A の見出し2と同一文言の素の行）
    const unbracketed = bBodyLines
      .map((line, index) => ({ text: line.normalize("NFC").trim(), lineNumber: index + 2 }))
      .filter(item => item.text !== "" && !isBHeadingLine(item.text) && aH2Texts.includes(item.text));
    const headingsMatch = aH2Texts.length === bHeadingTexts.length
      && aH2Texts.every((text, index) => text === bHeadingTexts[index]);
    extraChecks.push({
      id: "F6",
      name: "Bの見出しが `【】` で囲まれ、Aの見出し2と一致",
      ok: bBody !== null && unbracketed.length === 0 && headingsMatch,
      detail: bBody === null
        ? "Bパターンのコードブロックを抽出できない"
        : unbracketed.length > 0
          ? `【】で囲まれていない見出し行: ${unbracketed.map(item => `B内L${item.lineNumber}: ${item.text}`).join(" / ")}`
          : headingsMatch
            ? `見出し ${bHeadingTexts.length}件がAの見出し2と一致`
            : `不一致（A ${aH2Texts.length}件 / B ${bHeadingTexts.length}件）: A[${aH2Texts.join(" | ")}] / B[${bHeadingTexts.join(" | ")}]`,
    });
  }

  const checks = [...analysis.checks, ...extraChecks];
  const failed = checks.filter(c => !c.ok);
  const warnings = checks.filter(c => c.ok && c.severity === "warning");

  const result = {
    ok: failed.length === 0,
    source: args.file ? { file: args.file } : { text: true },
    title: analysis.title,
    titleLength: analysis.title === null ? 0 : countChars(analysis.title),
    h2Count: analysis.h2Count,
    checks,
    failed: failed.map(c => `${c.id} ${c.name}: ${c.detail}`),
    warnings: warnings.map(c => `${c.id} ${c.name}: ${c.detail}`),
    nextAction: failed.length === 0
      ? null
      : "FAIL項目を修正してから再実行する。H3はタイトルを50文字以内へリライト、H4は見出し1の後に見出し2を必ず置く、H10は役割名の見出しを内容の核心を表す具体的な見出しへ書き換える。F4はA/Bの本文内容を一致させ、F5は該当行を分割して1行に2文以上を詰めた行を無くし（1文を文脈で複数行に割るのは正）、F6はBの見出し行を `【】` で囲んでAの見出し2と同一文言・同一順序へ揃える。PASSするまで出力を確定しない。本スクリプトがPASSしても完成ではない（区切り線の閉じを見ないため）。完成と呼ぶのは validate-headings.js --file と verify-longpost.js --file の両方が終了コード0になってから（skills/run-x-longpost-create/references/heading-structure-rules.md §3.3）。",
  };

  console.log(JSON.stringify(result, null, 2));
  process.exit(result.ok ? EXIT_PASS : EXIT_FAIL);
}

main();
