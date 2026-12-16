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
 *   TP-C04  サムネイルの象徴物 icons は 1〜3 要素（icons[0] が主役の象徴物、残りは添える小物で2つまで）
 *   TP-C08  thumbnails.palette は background / text / accent（任意で support）の #RRGGBB。
 *           背景は純白にしない
 *   TP-C09  text / accent は背景に対して最小コントラスト比を持つ
 *   TP-C10  thumbnails.{x,note}.emphasis（任意）は main か sub の一部である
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

/** 0〜maxLines 行の短文。欄そのものの省略も許す（図解の文字は極限まで減らす）。 */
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

  if (!Array.isArray(zone.chain) || zone.chain.length < DIAGRAM_TEXT.chainMin || zone.chain.length > DIAGRAM_TEXT.chainMax) {
    pushViolation(violations, `${at}.chain`, "schema", `${DIAGRAM_TEXT.chainMin}〜${DIAGRAM_TEXT.chainMax}要素である必要がある（実際 ${Array.isArray(zone.chain) ? zone.chain.length : typeof zone.chain}）`);
  } else {
    zone.chain.forEach((link, li) => {
      const lat = `${at}.chain[${li}]`;
      if (!link || typeof link.icon !== "string" || link.icon.length === 0) {
        pushViolation(violations, `${lat}.icon`, "VA-C07", "icon は非空の概念記述である必要がある");
      }
      if (!link || typeof link.label !== "string") {
        pushViolation(violations, `${lat}.label`, "schema", "label は文字列である必要がある（不要なら空文字）");
      } else if (charLen(link.label) > DIAGRAM_TEXT.labelMax) {
        pushViolation(violations, `${lat}.label`, "VA-C04", `${DIAGRAM_TEXT.labelMax}字以内である必要がある（実際 ${charLen(link.label)} 字）`);
      }
    });
  }

  validateLines(violations, zone.conclusion, `${at}.conclusion`, DIAGRAM_TEXT.conclusionMaxLines, DIAGRAM_TEXT.conclusionLineMax);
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

function validate(structure) {
  const violations = [];

  if (typeof structure.title !== "string" || structure.title.length === 0) {
    pushViolation(violations, "title", "schema", "title は非空文字列である必要がある");
  }

  const headline = structure.headline;
  if (typeof headline !== "string") {
    pushViolation(violations, "headline", "schema", "headline は文字列である必要がある");
  } else {
    const n = charLen(headline);
    if (n < DIAGRAM_TEXT.headlineMin || n > DIAGRAM_TEXT.headlineMax) {
      pushViolation(violations, "headline", "VA-C04", `${DIAGRAM_TEXT.headlineMin}〜${DIAGRAM_TEXT.headlineMax}字である必要がある（実際 ${n} 字）。タイトルは極めて短くする`);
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
  }

  validateLines(violations, structure.summary, "summary", DIAGRAM_TEXT.summaryMaxLines, DIAGRAM_TEXT.summaryLineMax);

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

  const violations = validate(structure);
  if (violations.length > 0) {
    console.log(JSON.stringify({ ok: false, violationCount: violations.length, violations }, null, 2));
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

  console.log(JSON.stringify({ ok: true, violationCount: 0, written }, null, 2));
  process.exit(0);
}

main();
