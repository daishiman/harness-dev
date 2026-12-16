#!/usr/bin/env node
/**
 * build-visual-prompts.js - 図解構造データの検証と meta 生成（決定論的処理）
 *
 * x-longpost-analyze-visual-structure.md が出力した visual-structure.json を
 * スキーマと字数制約で検証し、標準の3種（diagram / x-thumb / note-thumb）の meta.json を
 * 出力ディレクトリへ書き出す（--only で絞れる）。プロンプト本文（.prompt.txt）はLLMが
 * x-longpost-design-{diagram,thumbnail}-prompt.md に従って書くため、本スクリプトは
 * 生成しない。ここで担うのは「LLMが守ったつもりの制約を機械で確かめる」ことだけである。
 *
 * 検証する制約（prompts/x-longpost-analyze-visual-structure.md §4）。字数・ゾーン数の
 * 数値は visual-spec.json の diagram / thumbnailText だけが持ち、ここには書かない:
 *   VA-C02  layout は diagram.layouts のいずれか（省略時は defaultLayout）。zones の数は
 *           その layout の範囲内。版面は本文の論理構造で選び、三分割に固定しない
 *   VA-C03  primaryType は T1-T4。nestedType は T1-T4 または null
 *   VA-C04  図解の headline / heading / label / conclusion / summary と
 *           サムネイルの main / sub / main+sub の字数
 *   VA-C05  「僕」「私」「コメント」「キャッチコピー」をどのフィールドにも含めない
 *   VA-C06  絵文字を含めない（check-no-emoji.js と同一の判定器を使う）
 *   VA-C08  visual-spec.json で明示された記号以外の Unicode symbol を含めない
 *   VA-C11  図に描く文字（headline / zones[].heading / chain[].label / zones[].conclusion /
 *           summary）は日本語だけ。英字（全角を含む）を含めない（VS-06）。例外は
 *           diagram.text.latinAllowlist の語（半角の「AI」）だけで、それ以外の固有名詞は
 *           カタカナか日本語に言い換える。描かれない識別子（title・zones[].id・chain[].icon）と
 *           サムネイルの文字は対象外
 *   VA-C12  図解の情報量（2026-12-16 の差し戻し「図解がシンプルすぎます」）。各ゾーンの
 *           アイコンとラベルの組は chainMin〜chainMax、図全体の組は totalChainMin〜
 *           totalChainMax、summary（図の下の結論の文）は必須
 *   VA-C13  ゾーンの見出しは「ラベル：中身」の形（全角の「：」を1つ、前後とも空でない）
 *   TP-C04  サムネイルの象徴物 icons は 1〜3 要素（icons[0] が主役の象徴物、残りは添える小物で2つまで）
 *   TP-C08  thumbnails.palette は background / text / accent（任意で support）の #RRGGBB。
 *           背景は純白にしない
 *   TP-C09  text / accent は背景に対して最小コントラスト比を持つ
 *   TP-C10  thumbnails.{x,note}.emphasis（任意）は main か sub の一部である
 *
 * 図解の欄（headline・primaryType・nestedType・layout・zones・summary）の検査
 * （VA-C02〜C04 の図解分・VA-C11〜C13）は --only に diagram を含むときだけ回し、出力の
 * diagramChecks に "checked" / "skipped-not-in-only" と書く。サムネイルだけを作り直す回で、
 * 描かない図解の欄の古さに止められないようにするため。title・サムネイルの欄と、全欄に
 * かける VA-C05 / C06 / C08 は --only によらず常に回す。
 *
 * --only に diagram を含み、--out-dir に diagram.prompt.txt が既にあるときは、図解の定型文が
 * 構造データと食い違っていないかも照らす（prompts/x-longpost-design-diagram-prompt.md §4）。
 * prompt.txt がまだ無いとき（構造データだけを先に検証する回）は照らさず、出力の
 * promptChecks.diagram に "skipped-no-prompt" と書く:
 *   DP-C09  summary の各行を引用符つきでそのまま書き、下の帯（Bottom band）の1文を残す
 *           （summary は必須なので、図の下の結論の文を描かせないプロンプトを止める）
 *   DP-C10  引用符の外に丸数字（①②…）を書かない。steps の番号は言葉で指示する
 *
 * 文字の塊の数（diagram.text.textBlocksGuide）は目安で、合否には使わない。構造データから
 * 数えた値を出力の density.textBlocks に書くだけにする（吹き出しなど構造データに無い字を
 * プロンプトが足せるので、構造データだけでは数え切れないため）。
 *
 * 使用例:
 *   node scripts/build-visual-prompts.js --structure /path/to/visual-structure.json --out-dir /path/to/images
 *   node scripts/build-visual-prompts.js --structure ... --out-dir ... --only diagram
 *
 * 終了コード: 0 = 検証PASS・meta出力済み / 1 = 制約違反 / 2 = 引数・入出力エラー
 */

const fs = require("fs");
const path = require("path");
const VISUAL_SPEC = require("../skills/run-x-visual-generate/references/visual-spec.json");
const { validateVisualTextLeaves } = require("./lib/text-rules.js");
const { validateThumbnailPalette } = require("./lib/visual-palette.js");

// 生成・納品寸法と比率の唯一の機械可読正本。
const KINDS = VISUAL_SPEC.kinds;
// 1投稿の標準成果物は図解1枚とサムネイル2枚の3枚（2026-12-16）。
const STANDARD_KINDS = VISUAL_SPEC.standardKinds;
const DIAGRAM = VISUAL_SPEC.diagram;
const DIAGRAM_TEXT = DIAGRAM.text;
const THUMB_TEXT = VISUAL_SPEC.thumbnailText;
const THUMB_PALETTE = VISUAL_SPEC.palettes.thumbnail;
const VALID_TYPES = ["T1", "T2", "T3", "T4"];

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--structure") args.structure = argv[++i];
    else if (argv[i] === "--out-dir") args.outDir = argv[++i];
    else if (argv[i] === "--only") args.only = argv[++i];
  }
  return args;
}

// 日本語の字数はコードポイントで数える（サロゲートペアを2字と数えない）。
function charLen(s) {
  return [...String(s)].length;
}

function pushViolation(violations, field, rule, detail) {
  violations.push({ field, rule, detail });
}

/** layout を省略した構造データは既定の版面（三分割）として扱う。 */
function resolveLayout(structure) {
  return structure.layout === undefined || structure.layout === null
    ? DIAGRAM.defaultLayout
    : structure.layout;
}

/** 0〜maxLines 行の短文。欄そのものの省略も許す（ゾーンの補足の一文は任意）。 */
function validateLines(violations, lines, at, maxLines, lineMax) {
  if (lines === undefined || lines === null) return;
  if (!Array.isArray(lines) || lines.length > maxLines) {
    pushViolation(violations, at, "schema", `0〜${maxLines}要素の配列である必要がある（実際 ${Array.isArray(lines) ? lines.length : typeof lines}）`);
    return;
  }
  lines.forEach((line, li) => {
    const lat = `${at}[${li}]`;
    if (typeof line !== "string") {
      pushViolation(violations, lat, "schema", "文字列である必要がある");
      return;
    }
    if (charLen(line) > lineMax) {
      pushViolation(violations, lat, "VA-C04", `${lineMax}字以内である必要がある（実際 ${charLen(line)} 字）`);
    }
  });
}

function validateZone(violations, zone, at) {
  if (!zone || typeof zone !== "object") {
    pushViolation(violations, at, "schema", "オブジェクトが必要");
    return;
  }
  const headingLen = typeof zone.heading === "string" ? charLen(zone.heading) : null;
  if (headingLen === null || headingLen < DIAGRAM_TEXT.headingMin || headingLen > DIAGRAM_TEXT.headingMax) {
    pushViolation(violations, `${at}.heading`, "VA-C04", `${DIAGRAM_TEXT.headingMin}〜${DIAGRAM_TEXT.headingMax}字である必要がある（実際 ${headingLen === null ? typeof zone.heading : headingLen}）`);
  }
  if (typeof zone.heading === "string" && !isLabelledHeading(zone.heading)) {
    pushViolation(violations, `${at}.heading`, "VA-C13", `見出しは「ラベル${HEADING_SEPARATOR}中身」の形（全角の「${HEADING_SEPARATOR}」を1つ、前後とも空でない）である必要がある（実際 ${JSON.stringify(zone.heading)}）。例「以前の課題${HEADING_SEPARATOR}いきなり収束」`);
  }

  if (!Array.isArray(zone.chain)) {
    pushViolation(violations, `${at}.chain`, "schema", `配列である必要がある（実際 ${typeof zone.chain}）`);
  } else {
    if (zone.chain.length < DIAGRAM_TEXT.chainMin || zone.chain.length > DIAGRAM_TEXT.chainMax) {
      pushViolation(violations, `${at}.chain`, "VA-C12", `1ゾーンのアイコンとラベルの組は${DIAGRAM_TEXT.chainMin}〜${DIAGRAM_TEXT.chainMax}つである必要がある（実際 ${zone.chain.length}）。見本 diagram-sample-cycle.png と同じ量にする`);
    }
    zone.chain.forEach((link, li) => {
      const lat = `${at}.chain[${li}]`;
      if (!link || typeof link.icon !== "string" || link.icon.length === 0) {
        pushViolation(violations, `${lat}.icon`, "VA-C07", "icon は非空の概念記述である必要がある");
      }
      if (!link || typeof link.label !== "string") {
        pushViolation(violations, `${lat}.label`, "schema", "label は文字列である必要がある");
      } else if (charLen(link.label) < DIAGRAM_TEXT.labelMin || charLen(link.label) > DIAGRAM_TEXT.labelMax) {
        pushViolation(violations, `${lat}.label`, "VA-C04", `${DIAGRAM_TEXT.labelMin}〜${DIAGRAM_TEXT.labelMax}字である必要がある（実際 ${charLen(link.label)} 字）。アイコンには必ず短いラベルを添える`);
      }
    });
  }

  validateLines(violations, zone.conclusion, `${at}.conclusion`, DIAGRAM_TEXT.conclusionMaxLines, DIAGRAM_TEXT.conclusionLineMax);
}

const HEADING_SEPARATOR = DIAGRAM_TEXT.headingSeparator;

/** 「ラベル：中身」の形か。区切りはちょうど1つで、前後とも空白だけにしない。 */
function isLabelledHeading(heading) {
  const parts = heading.split(HEADING_SEPARATOR);
  return parts.length === 2 && parts.every((part) => part.trim() !== "");
}

/** 図の下の結論の文（summary）。必須で、1〜2行・各行の上限・合計の範囲を見る。 */
function validateSummary(violations, summary) {
  if (summary === undefined || summary === null) {
    pushViolation(violations, "summary", "VA-C12", `summary（図の下の結論の文）は必須。投稿の結論を${DIAGRAM_TEXT.summaryMinLines}〜${DIAGRAM_TEXT.summaryMaxLines}行・合計${DIAGRAM_TEXT.summaryTotalMin}〜${DIAGRAM_TEXT.summaryTotalMax}字で言い切る`);
    return;
  }
  if (!Array.isArray(summary) || summary.length < DIAGRAM_TEXT.summaryMinLines || summary.length > DIAGRAM_TEXT.summaryMaxLines) {
    pushViolation(violations, "summary", "schema", `${DIAGRAM_TEXT.summaryMinLines}〜${DIAGRAM_TEXT.summaryMaxLines}要素の配列である必要がある（実際 ${Array.isArray(summary) ? summary.length : typeof summary}）`);
    return;
  }
  let total = 0;
  let allStrings = true;
  summary.forEach((line, li) => {
    const lat = `summary[${li}]`;
    if (typeof line !== "string" || line.trim() === "") {
      pushViolation(violations, lat, "schema", "空でない文字列である必要がある");
      allStrings = false;
      return;
    }
    total += charLen(line);
    if (charLen(line) > DIAGRAM_TEXT.summaryLineMax) {
      pushViolation(violations, lat, "VA-C04", `${DIAGRAM_TEXT.summaryLineMax}字以内である必要がある（実際 ${charLen(line)} 字）`);
    }
  });
  if (allStrings && (total < DIAGRAM_TEXT.summaryTotalMin || total > DIAGRAM_TEXT.summaryTotalMax)) {
    pushViolation(violations, "summary", "VA-C04", `合計${DIAGRAM_TEXT.summaryTotalMin}〜${DIAGRAM_TEXT.summaryTotalMax}字である必要がある（実際 ${total} 字）`);
  }
}

/** 図全体のアイコンとラベルの組の数（VA-C12）。chain が配列でないゾーンは schema 側で止まる。 */
function validateTotalChain(violations, zones) {
  const total = chainTotal(zones);
  if (total < DIAGRAM_TEXT.totalChainMin || total > DIAGRAM_TEXT.totalChainMax) {
    pushViolation(violations, "zones", "VA-C12", `図全体のアイコンとラベルの組は${DIAGRAM_TEXT.totalChainMin}〜${DIAGRAM_TEXT.totalChainMax}つである必要がある（実際 ${total}）。見本 diagram-sample-cycle.png と同じ量にする`);
  }
}

function chainTotal(zones) {
  return zones.reduce((sum, zone) => sum + (zone && Array.isArray(zone.chain) ? zone.chain.length : 0), 0);
}

/**
 * 出力に載せる量の実測。合否は VA-C04 / VA-C12 が決め、ここは読む人のための写しである。
 * textBlocks は構造データから数えた文字の塊（見出し・ラベル・補足・結論の各行）で、
 * 目安（textBlocksGuide）と比べるための値。吹き出しのようにプロンプトが足す字は数えられない。
 */
function measureDensity(structure) {
  const zones = Array.isArray(structure.zones) ? structure.zones : [];
  const lines = (value) => (Array.isArray(value) ? value.filter((line) => typeof line === "string" && line.trim() !== "").length : 0);
  const labels = zones.reduce((sum, zone) => sum + (zone && Array.isArray(zone.chain)
    ? zone.chain.filter((link) => link && typeof link.label === "string" && link.label.trim() !== "").length
    : 0), 0);
  const headings = zones.filter((zone) => zone && typeof zone.heading === "string" && zone.heading.trim() !== "").length;
  const conclusionLines = zones.reduce((sum, zone) => sum + (zone ? lines(zone.conclusion) : 0), 0);
  const summaryLines = lines(structure.summary);
  return {
    headlineChars: typeof structure.headline === "string" ? charLen(structure.headline) : null,
    zones: zones.length,
    chainPerZone: zones.map((zone) => (zone && Array.isArray(zone.chain) ? zone.chain.length : null)),
    chainTotal: chainTotal(zones),
    summaryLines,
    summaryChars: Array.isArray(structure.summary)
      ? structure.summary.reduce((sum, line) => sum + (typeof line === "string" ? charLen(line) : 0), 0)
      : 0,
    textBlocks: (typeof structure.headline === "string" && structure.headline.trim() !== "" ? 1 : 0)
      + headings + labels + conclusionLines + summaryLines,
    textBlocksGuide: DIAGRAM_TEXT.textBlocksGuide,
  };
}

// VA-C11 の対象。図に字として描かれる欄だけを挙げる。icon は描画指示で字にはならないので入れない。
const LATIN_LETTER_RE = /[A-Za-zＡ-Ｚａ-ｚ]/;
// 本人の図解が使っている英字だけを許す（2026-12-16）。半角の完全一致だけで、全角の「ＡＩ」は許さない。
const LATIN_ALLOWLIST = DIAGRAM_TEXT.latinAllowlist;

function withoutAllowedLatin(value) {
  return LATIN_ALLOWLIST.reduce((text, word) => text.split(word).join(""), value);
}

function validateDrawnTextIsJapanese(violations, structure) {
  const check = (value, at) => {
    if (typeof value === "string" && LATIN_LETTER_RE.test(withoutAllowedLatin(value))) {
      pushViolation(violations, at, "VA-C11", `図に描く文字は日本語だけ（VS-06）。許す英字は ${LATIN_ALLOWLIST.map((word) => `「${word}」`).join("")} だけ。英字を含む: ${JSON.stringify(value)}。それ以外の固有名詞はカタカナか日本語に言い換える`);
    }
  };
  const eachLine = (lines, at) => {
    if (Array.isArray(lines)) lines.forEach((line, li) => check(line, `${at}[${li}]`));
  };
  check(structure.headline, "headline");
  if (Array.isArray(structure.zones)) {
    structure.zones.forEach((zone, zi) => {
      if (!zone || typeof zone !== "object") return;
      check(zone.heading, `zones[${zi}].heading`);
      if (Array.isArray(zone.chain)) {
        zone.chain.forEach((link, li) => {
          if (link && typeof link === "object") check(link.label, `zones[${zi}].chain[${li}].label`);
        });
      }
      eachLine(zone.conclusion, `zones[${zi}].conclusion`);
    });
  }
  eachLine(structure.summary, "summary");
}

function validateThumbnailText(violations, t, at) {
  if (!t || typeof t !== "object") {
    pushViolation(violations, at, "schema", "オブジェクトが必要");
    return;
  }
  const mainLen = typeof t.main === "string" ? charLen(t.main) : null;
  if (mainLen === null || mainLen < THUMB_TEXT.mainMin || mainLen > THUMB_TEXT.mainMax) {
    pushViolation(violations, `${at}.main`, "VA-C04", `${THUMB_TEXT.mainMin}〜${THUMB_TEXT.mainMax}字である必要がある（実際 ${mainLen === null ? typeof t.main : mainLen}）`);
  }
  let subLen = 0;
  if (t.sub !== null && t.sub !== undefined) {
    if (typeof t.sub !== "string" || charLen(t.sub) > THUMB_TEXT.subMax) {
      pushViolation(violations, `${at}.sub`, "VA-C04", `${THUMB_TEXT.subMax}字以内または null である必要がある`);
    } else {
      subLen = charLen(t.sub);
    }
  }
  if (mainLen !== null && mainLen + subLen > THUMB_TEXT.totalMax) {
    pushViolation(violations, at, "VA-C04", `main と sub の合計は${THUMB_TEXT.totalMax}字以内（実際 ${mainLen + subLen} 字）。文字が多いと直感的に見たいと思わない`);
  }
  if (!Array.isArray(t.icons) || t.icons.length < THUMB_TEXT.iconsMin || t.icons.length > THUMB_TEXT.iconsMax) {
    pushViolation(violations, `${at}.icons`, "TP-C04", `${THUMB_TEXT.iconsMin}〜${THUMB_TEXT.iconsMax}要素である必要がある。1つ目が主役の象徴物、残りは添える小物（実際 ${Array.isArray(t.icons) ? t.icons.length : typeof t.icons}）`);
  }
  if (t.emphasis !== undefined && t.emphasis !== null) {
    const inMain = typeof t.main === "string" && t.main.includes(t.emphasis);
    const inSub = typeof t.sub === "string" && t.sub.includes(t.emphasis);
    if (typeof t.emphasis !== "string" || t.emphasis.length === 0 || !(inMain || inSub)) {
      pushViolation(violations, `${at}.emphasis`, "TP-C10", "emphasis は main か sub の一部（アクセント色で塗る核の語）である必要がある");
    }
  }
}

/**
 * 図解の欄の検査。--only に diagram を含むときだけ呼ぶ（サムネイルだけの回は描かない欄で止めない）。
 */
function validateDiagram(violations, structure) {
  const headline = structure.headline;
  if (typeof headline !== "string") {
    pushViolation(violations, "headline", "schema", "headline は文字列である必要がある");
  } else {
    const n = charLen(headline);
    if (n < DIAGRAM_TEXT.headlineMin || n > DIAGRAM_TEXT.headlineMax) {
      pushViolation(violations, "headline", "VA-C04", `${DIAGRAM_TEXT.headlineMin}〜${DIAGRAM_TEXT.headlineMax}字である必要がある（実際 ${n} 字）。タイトルは1行で、核の語を『』で囲んで言い切る`);
    }
  }

  if (!VALID_TYPES.includes(structure.primaryType)) {
    pushViolation(violations, "primaryType", "VA-C03", `T1〜T4 のいずれかである必要がある（実際 ${JSON.stringify(structure.primaryType)}）`);
  }
  if (structure.nestedType !== null && !VALID_TYPES.includes(structure.nestedType)) {
    pushViolation(violations, "nestedType", "VA-C03", `T1〜T4 または null である必要がある（実際 ${JSON.stringify(structure.nestedType)}）`);
  }
  if (structure.nestedType !== null && structure.nestedType === structure.primaryType) {
    pushViolation(violations, "nestedType", "VA-C03", "nestedType が primaryType と同一。従型を入れないなら null にする");
  }

  const layoutName = resolveLayout(structure);
  const layout = DIAGRAM.layouts[layoutName];
  if (!layout) {
    pushViolation(violations, "layout", "VA-C02", `layout は ${Object.keys(DIAGRAM.layouts).join(" / ")} のいずれか（実際 ${JSON.stringify(structure.layout)}）`);
  }

  const zones = structure.zones;
  if (!Array.isArray(zones)) {
    pushViolation(violations, "zones", "VA-C02", `配列である必要がある（実際 ${typeof zones}）`);
  } else {
    if (layout && (zones.length < layout.zones.min || zones.length > layout.zones.max)) {
      const range = layout.zones.min === layout.zones.max
        ? `ちょうど${layout.zones.min}要素`
        : `${layout.zones.min}〜${layout.zones.max}要素`;
      pushViolation(violations, "zones", "VA-C02", `layout ${layoutName} の zones は${range}である必要がある（実際 ${zones.length}）`);
    }
    zones.forEach((zone, zi) => validateZone(violations, zone, `zones[${zi}]`));
    validateTotalChain(violations, zones);
  }

  validateSummary(violations, structure.summary);
  validateDrawnTextIsJapanese(violations, structure);
}

function validate(structure, { diagram = true } = {}) {
  const violations = [];

  if (typeof structure.title !== "string" || structure.title.length === 0) {
    pushViolation(violations, "title", "schema", "title は非空文字列である必要がある");
  }

  if (diagram) validateDiagram(violations, structure);

  const thumbs = structure.thumbnails;
  if (!thumbs || typeof thumbs !== "object") {
    pushViolation(violations, "thumbnails", "schema", "thumbnails オブジェクトが必要");
  } else {
    for (const key of ["x", "note"]) {
      validateThumbnailText(violations, thumbs[key], `thumbnails.${key}`);
    }
    violations.push(...validateThumbnailPalette(thumbs.palette, THUMB_PALETTE));
  }

  // title や将来追加される field を含む全文字列 leaf に同じ横断規則を適用する。
  violations.push(...validateVisualTextLeaves(structure, VISUAL_SPEC.textRules));
  return violations;
}

// DP-C09: 図の下の結論の文を置く帯。LAYOUT の定型文の「Bottom band」。
const BOTTOM_BAND_RE = /bottom[\s-]+band/i;
// DP-C10: 丸数字（①〜⑳・㉑〜㊿・❶〜➓ など）。引用符の外に書くと、引用した文字列以外の字として描かれる。
const CIRCLED_NUMBER_RE = /[①-⓿❶-➓㉑-㉟㊱-㊿]/;

function summaryLines(structure) {
  return Array.isArray(structure.summary)
    ? structure.summary.filter((line) => typeof line === "string" && line.trim() !== "")
    : [];
}

/**
 * 図解の prompt.txt を構造データと照らす。プロンプトは LLM が設計書の定型文から書くので、
 * 必須の結論の文（summary）を描かせているか、番号を記号のまま書いていないかを見る。
 * summary が無い構造データは VA-C12 で止まるので、ここでは summary がある回だけ照らす。
 */
function validateDiagramPrompt(structure, promptText, at) {
  const violations = [];
  const lines = summaryLines(structure);
  if (lines.length > 0) {
    const missing = lines.filter((line) => !promptText.includes(`"${line}"`));
    if (missing.length > 0) {
      pushViolation(violations, at, "DP-C09", `summary の行が引用符つきでプロンプトに無い: ${missing.map((line) => JSON.stringify(line)).join(" / ")}。CONTENT の Summary 行に構造データの文字列をそのまま "…" で書く`);
    }
    if (!BOTTOM_BAND_RE.test(promptText)) {
      pushViolation(violations, at, "DP-C09", "LAYOUT に下の帯（Bottom band）の1文が無い。結論の文は必須なので、図の下に置く帯を定型文のとおり書く");
    }
  }
  const outsideQuotes = promptText.replace(/"[^"]*"/g, "");
  if (CIRCLED_NUMBER_RE.test(outsideQuotes)) {
    pushViolation(violations, at, "DP-C10", "引用符の外に丸数字がある。引用した文字列以外の字として描かれるので、steps の番号は LAYOUT の定型文のとおり言葉で指示する（a bold black numeral inside a thin black circle）");
  }
  return violations;
}

function buildMeta(kind, structure) {
  const spec = KINDS[kind];
  const generationSize = `${spec.generation.width}x${spec.generation.height}`;
  const deliverySize = `${spec.delivery.width}x${spec.delivery.height}`;
  // 生成の起動指示文（generate-images-codex.js）が読む見た目の情報。図解は版面の種類、
  // サムネイルは投稿ごとに選んだ配色。どちらも構造データが正本で、ここは写しを置くだけ。
  const appearance = spec.palette === "diagram"
    ? { layout: resolveLayout(structure), layoutDefaulted: structure.layout === undefined || structure.layout === null }
    : { palette: { ...structure.thumbnails.palette } };
  return {
    kind,
    slug: kind,
    title: structure.title,
    generation: { size: generationSize, ratio: spec.ratio.label },
    deliverSize: deliverySize,
    // source は generate-images-codex.js が実生成後に実体名で上書きする。
    // 未生成の段階で backend 名を書かない（生成していない出自を記録しないため）。
    source: null,
    seed: null,
    promptFile: `${kind}.prompt.txt`,
    structureRef: "visual-structure.json",
    ...appearance,
  };
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.structure || !args.outDir) {
    console.error(JSON.stringify({ error: "--structure <path> と --out-dir <dir> を指定してください" }));
    process.exit(2);
  }
  if (!fs.existsSync(args.structure)) {
    console.error(JSON.stringify({ error: `構造データが見つかりません: ${args.structure}` }));
    process.exit(2);
  }

  let structure;
  try {
    structure = JSON.parse(fs.readFileSync(args.structure, "utf8"));
  } catch (err) {
    console.error(JSON.stringify({ error: `JSON として解析できません: ${err.message}` }));
    process.exit(2);
  }

  const kinds = args.only
    ? String(args.only).split(",").map((s) => s.trim()).filter(Boolean)
    : STANDARD_KINDS;
  for (const kind of kinds) {
    if (!KINDS[kind]) {
      console.error(JSON.stringify({ error: `未知の種別: ${kind}（有効: ${Object.keys(KINDS).join(", ")}）` }));
      process.exit(2);
    }
  }

  const diagramIncluded = kinds.includes("diagram");
  const violations = validate(structure, { diagram: diagramIncluded });
  const diagramChecks = diagramIncluded ? "checked" : "skipped-not-in-only";
  // 図解を検査した回は、合否の根拠になった量を出力に写す（ok のときも fail のときも）。
  const density = diagramIncluded ? { density: measureDensity(structure) } : {};
  const promptChecks = {};
  if (diagramIncluded) {
    const promptPath = path.join(args.outDir, "diagram.prompt.txt");
    if (fs.existsSync(promptPath)) {
      violations.push(...validateDiagramPrompt(structure, fs.readFileSync(promptPath, "utf8"), "diagram.prompt.txt"));
      promptChecks.diagram = "checked";
    } else {
      promptChecks.diagram = "skipped-no-prompt";
    }
  }
  if (violations.length > 0) {
    console.log(JSON.stringify({ ok: false, violationCount: violations.length, violations, diagramChecks, ...density }, null, 2));
    process.exit(1);
  }

  try {
    fs.mkdirSync(args.outDir, { recursive: true });
  } catch (err) {
    console.error(JSON.stringify({ error: `出力ディレクトリを作成できません: ${err.message}` }));
    process.exit(2);
  }

  const written = [];
  for (const kind of kinds) {
    const metaPath = path.join(args.outDir, `${kind}.meta.json`);
    fs.writeFileSync(metaPath, `${JSON.stringify(buildMeta(kind, structure), null, 2)}\n`, "utf8");
    written.push(metaPath);
  }

  console.log(JSON.stringify({ ok: true, violationCount: 0, written, promptChecks, diagramChecks, ...density }, null, 2));
  process.exit(0);
}

main();
