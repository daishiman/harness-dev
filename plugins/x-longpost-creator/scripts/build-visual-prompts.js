#!/usr/bin/env node
/**
 * build-visual-prompts.js - 図解構造データの検証・図解プロンプトの組み立て・meta 生成（決定論的処理）
 *
 * x-longpost-analyze-visual-structure.md が出力した visual-structure.json を
 * スキーマと字数制約で検証し、標準の4種（diagram / x-thumb / note-thumb / x-hook）の meta.json を
 * 出力ディレクトリへ書き出す（--only で絞れる）。
 *
 * x-hook（X投稿に貼る図解サムネイル・16:9。2026-12-27 の本人の依頼で標準の4枚目にした）の
 * x-hook.prompt.txt は、--only に x-hook を含む回は既定で構造データの hook から組み立てて書く。
 * 定型文は visual-spec.json の hook.prompt と hook.layouts だけが持ち、ここには書かない。
 * 手で書いた x-hook.prompt.txt を残すときは --keep-hook-prompt を付ける（組み立てず、置いてある
 * 本文を HB-11 で照らすだけにする）。hook の欄の検査（下の HB-01〜HB-10）は --only に x-hook を
 * 含む回だけ回し、出力の hookChecks に "checked" / "skipped-not-in-only" と書く。
 *
 * --write-diagram-prompt を付けると、図解の diagram.prompt.txt も構造データから組み立てて書く
 * （2026-12-16 の差し戻し「図解がシンプルすぎます」を受け、手で組んだ量の指示文を毎回同じ形で
 * 出すため）。定型文・枠の並べ方の雛形・数の言葉は visual-spec.json の diagram.prompt と
 * diagram.arrangements だけが持ち、ここには書かない。組み立てた本文は書く前に下の DP-C09・DP-C10・DP-C12 で
 * 自分を照らし、1つでも欠けたら書かずに exit 1 で止まる。サムネイルの prompt.txt は従来どおり
 * LLM が x-longpost-design-thumbnail-prompt.md に従って書く。
 *
 * 検証する制約（prompts/x-longpost-analyze-visual-structure.md §4）。字数・ゾーン数の
 * 数値は visual-spec.json の diagram / thumbnailText だけが持ち、ここには書かない:
 *   VA-C02  layout は diagram.layouts のいずれか（省略時は defaultLayout）。zones の数は
 *           その layout の範囲内。版面は本文の論理構造で選び、三分割に固定しない
 *   VA-C03  primaryType は T1-T4。nestedType は T1-T4 または null
 *   VA-C04  図解の headline / heading / label / bubble / callout / cycleCenter / iconRow の label /
 *           conclusion / summary とサムネイルの main / sub / main+sub の字数
 *   VA-C05  「僕」「私」「コメント」「キャッチコピー」をどのフィールドにも含めない
 *   VA-C06  絵文字を含めない（check-no-emoji.js と同一の判定器を使う）
 *   VA-C07  chain[].icon と iconRow[].icon は空でない描画の指示
 *   VA-C08  visual-spec.json で明示された記号以外の Unicode symbol を含めない
 *   VA-C11  図に描く文字（diagram.drawnFields に挙げた欄）は日本語だけ。英字（全角を含む）を
 *           含めない（VS-06）。例外は diagram.text.latinAllowlist の語（半角の「AI」）だけで、
 *           それ以外の固有名詞はカタカナか日本語に言い換える。描かれない欄（title・zones[].id・
 *           icon・arrangement・doNotDraw）とサムネイルの文字は対象外
 *   VA-C12  図解の情報量（2026-12-16 の差し戻し）。各ゾーンのアイコンとラベルの組は
 *           chainMin〜chainMax、図全体の組は totalChainMin〜totalChainMax、summary は必須
 *   VA-C13  ゾーンの見出しは「ラベル：中身」の形（全角の「：」を1つ、前後とも空でない）
 *   VA-C14  ゾーンの並べ方と付属の欄の形。arrangement は diagram.arrangements のいずれか
 *           （省略時は defaultArrangement）で、その組の数の置き場所を持つこと。cycleCenter・arrow は
 *           その arrangement の allows にあるときだけ置ける。iconRow は iconRowMin〜iconRowMax 個。
 *           chain[].number は全部の組に付けるか1つも付けないかで、付けるなら diagram.numbers の
 *           先頭から順に付け、label の側には丸数字を書かない。bubbleShape は bubbleShapes の
 *           いずれかで、bubble がある組にだけ置く
 *   VA-C15  プロンプトへ英語の指示として入る欄。doNotDraw（その回だけ描かない物）は常に、
 *           chain[].icon・iconRow[].icon は --write-diagram-prompt のときだけ、diagram.instruction の
 *           文字（ASCII と allowedNonAscii）・字数の上限を守り、二重引用符を含めない。
 *           --write-diagram-prompt のときは図に描く文字にも二重引用符を含めない（引用の区切りが
 *           崩れるため）
 *   VA-C16  図に描く文字の塊（diagram.drawnFields の欄の空でないもの）は textBlocksMin 以上。
 *           上限の textBlocksGuideMax は目安で、合否には使わない（量の多い図を止めないため）
 *   TP-C04  サムネイルの象徴物 icons は 1〜3 要素（icons[0] が主役の象徴物、残りは添える小物で2つまで）
 *   TP-C08  thumbnails.palette は background / text / accent（任意で support）の #RRGGBB。
 *           背景は純白にしない
 *   TP-C09  text / accent は背景に対して最小コントラスト比を持つ
 *   TP-C10  thumbnails.{x,note}.emphasis（任意）は main か sub の一部である
 *
 * X投稿に貼る図解サムネイルの欄 hook の検査（prompts/x-longpost-analyze-visual-structure.md の
 * hook の節。字数・枚数の数値は visual-spec.json の hookText だけが持つ）:
 *   HB-01  hook はオブジェクト。layout は hook.layouts のいずれか（省略時は defaultLayout）
 *   HB-02  headline（読む人の今の状況・悩みの1行）の字数
 *   HB-03  cards の枚数は layout ごとに決まった数（gap 3 / question 2）。各 label の字数
 *   HB-04  問いの札（question: true）は layout の questionIndex の1枚だけで、label は
 *          hook.questionSuffix（全角の「？」）で終わる。絵は大きな「？」に決まっているので
 *          icon・iconPrompt を書かない
 *   HB-05  問いでない札は icon（日本語の絵の説明）が必須。iconPrompt（同じ絵の英語の描画の指示）は
 *          組み立てる回は必須で、書いたときは ASCII と allowedNonAscii だけ・二重引用符なし・上限以内
 *   HB-06  headline と全 label の合計の字数
 *   HB-07  emphasis（任意）は headline にちょうど1回現れる部分
 *   HB-08  描く文字（headline・label）に、許す英字（diagram.text.latinAllowlist。半角の「AI」）以外の
 *          英字を含めない。文字の種類で止めるのはこの英字だけで、数字と記号は通す（日本語を含むことまでは
 *          求めない）。二重引用符は引用の区切りが崩れるので別に止める。emphasis は「」と二重引用符を含めない
 *   HB-09  blankObjects（任意。字を書かせない物の英語の名前）の数・字数・文字
 *   HB-10  x-hook を作る回に hook が無い
 *   HB-11  x-hook.prompt.txt に headline と全 label が引用符つきでそのままある（組み立てた本文も、
 *          --keep-hook-prompt で残した本文も同じ物差しで照らす）
 *
 * 図解の欄（headline・primaryType・nestedType・layout・zones・summary・doNotDraw）の検査
 * （VA-C02〜C04 の図解分・VA-C11〜C16）は --only に diagram を含むときだけ回し、出力の
 * diagramChecks に "checked" / "skipped-not-in-only" と書く。サムネイルだけを作り直す回で、
 * 描かない図解の欄の古さに止められないようにするため。title・サムネイルの欄と、全欄に
 * かける VA-C05 / C06 / C08 は --only によらず常に回す。
 *
 * 図解の prompt.txt と構造データの照合（prompts/x-longpost-design-diagram-prompt.md §4）:
 *   DP-C09  summary の各行を引用符つきでそのまま書き、下の帯（Bottom band）の1文を残す
 *   DP-C10  引用符の外に丸数字（①②…）を書かない。steps の番号は言葉で指示する
 *   DP-C12  図に描く文字（diagram.drawnFields の check が DP-C12 の欄）を、どれも引用符つきで
 *           1回以上書く。chain の組は number と label を空白なしでつないだ文字列で照らす
 * --write-diagram-prompt のときは組み立てた本文を照らし、出力の promptChecks.diagram に
 * "composed" と書く（構造データに違反があるときは組み立てず "skipped-structure-invalid"）。
 * 付けないときは、--out-dir に diagram.prompt.txt が既にあれば照らして "checked"、無ければ
 * "skipped-no-prompt" と書く（構造データだけを先に検証する回）。
 *
 * 文字の塊の数は、図に描く文字の欄を数えた値を出力の density.textBlocks に書き、組み立てる
 * STYLE の「約 N 組・約 M 個」にも使う。下限（diagram.text.textBlocksMin）は VA-C16 で合否に使い、
 * 上限（textBlocksGuideMax）は目安で合否に使わない。指示文は build が構造データから組み立て、
 * 引用した文字以外を描かせない（TYPOGRAPHY の最後の文・DP-C12）ので、構造データから数えた値が
 * そのまま図に描く字の塊の数になる。
 *
 * 使用例:
 *   node scripts/build-visual-prompts.js --structure /path/to/visual-structure.json --out-dir /path/to/images
 *   node scripts/build-visual-prompts.js --structure ... --out-dir ... --only diagram --write-diagram-prompt
 *   node scripts/build-visual-prompts.js --structure ... --out-dir ... --only x-hook
 *   node scripts/build-visual-prompts.js --structure ... --out-dir ... --only x-hook --keep-hook-prompt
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
// 1投稿の標準成果物は図解1枚・サムネイル2枚（2026-12-16）と、X投稿に貼る図解サムネイル1枚
// （2026-12-27）の4枚。
const STANDARD_KINDS = VISUAL_SPEC.standardKinds;
// X投稿に貼る図解サムネイル。種別の名前でなく kinds[].family で引く。
const HOOK_KINDS = Object.keys(KINDS).filter((kind) => KINDS[kind].family === "hook");
const HOOK = VISUAL_SPEC.hook;
const HOOK_TEXT = VISUAL_SPEC.hookText;
const HOOK_PROMPT = HOOK.prompt;
const DIAGRAM = VISUAL_SPEC.diagram;
const DIAGRAM_TEXT = DIAGRAM.text;
const ARRANGEMENTS = DIAGRAM.arrangements;
const NUMBERS = DIAGRAM.numbers;
const BUBBLE_SHAPES = DIAGRAM.bubbleShapes;
const INSTRUCTION = DIAGRAM.instruction;
const DRAWN_FIELDS = DIAGRAM.drawnFields;
const PROMPT = DIAGRAM.prompt;
const THUMB_TEXT = VISUAL_SPEC.thumbnailText;
const THUMB_PALETTE = VISUAL_SPEC.palettes.thumbnail;
const VALID_TYPES = ["T1", "T2", "T3", "T4"];
// arrangement の allows で許すゾーンの任意の欄。allows に無い arrangement では置けない。
const GATED_ZONE_FIELDS = ["cycleCenter", "arrow"];

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--structure") args.structure = argv[++i];
    else if (argv[i] === "--out-dir") args.outDir = argv[++i];
    else if (argv[i] === "--only") args.only = argv[++i];
    else if (argv[i] === "--write-diagram-prompt") args.writeDiagramPrompt = true;
    else if (argv[i] === "--keep-hook-prompt") args.keepHookPrompt = true;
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

function isAbsent(value) {
  return value === undefined || value === null;
}

/** layout を省略した構造データは既定の版面（三分割）として扱う。 */
function resolveLayout(structure) {
  return isAbsent(structure.layout) ? DIAGRAM.defaultLayout : structure.layout;
}

/** arrangement を省略したゾーンは既定の並べ方（横一列）として扱う。 */
function resolveArrangement(zone) {
  return isAbsent(zone.arrangement) ? DIAGRAM.defaultArrangement : zone.arrangement;
}

/** 0〜maxLines 行の短文。欄そのものの省略も許す（ゾーンの補足の一文は任意）。 */
function validateLines(violations, lines, at, maxLines, lineMax) {
  if (isAbsent(lines)) return;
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

/** 任意の短い字の欄（bubble・callout・cycleCenter）。置くなら min〜max 字。 */
function validateOptionalText(violations, value, at, min, max, hint) {
  if (isAbsent(value)) return;
  if (typeof value !== "string") {
    pushViolation(violations, at, "schema", "文字列である必要がある");
    return;
  }
  const n = charLen(value);
  if (n < min || n > max) {
    pushViolation(violations, at, "VA-C04", `${min}〜${max}字である必要がある（実際 ${n} 字）。${hint}`);
  }
}

function validateLabel(violations, label, at) {
  if (typeof label !== "string") {
    pushViolation(violations, at, "schema", "label は文字列である必要がある");
  } else if (charLen(label) < DIAGRAM_TEXT.labelMin || charLen(label) > DIAGRAM_TEXT.labelMax) {
    pushViolation(violations, at, "VA-C04", `${DIAGRAM_TEXT.labelMin}〜${DIAGRAM_TEXT.labelMax}字である必要がある（実際 ${charLen(label)} 字）。アイコンには必ず短いラベルを添える`);
  }
}

/** chain[].number は全部に付けるか1つも付けないか。付けるなら diagram.numbers の先頭から順に。 */
function validateNumbers(violations, chain, at) {
  const links = chain.filter((link) => link && typeof link === "object");
  const numbered = links.filter((link) => !isAbsent(link.number));
  if (numbered.length === 0) return;
  if (numbered.length !== chain.length) {
    pushViolation(violations, `${at}.chain`, "VA-C14", `number は全部の組に付けるか1つも付けない（実際 ${chain.length} 組中 ${numbered.length} 組）`);
    return;
  }
  const expected = NUMBERS.slice(0, chain.length);
  const actual = chain.map((link) => link.number);
  if (actual.some((value, i) => value !== expected[i])) {
    pushViolation(violations, `${at}.chain`, "VA-C14", `number は ${expected.join("")} の順に付ける（実際 ${JSON.stringify(actual)}）`);
  }
  chain.forEach((link, li) => {
    if (typeof link.label === "string" && CIRCLED_NUMBER_RE.test(link.label)) {
      pushViolation(violations, `${at}.chain[${li}].label`, "VA-C14", `number を付けた組は label に丸数字を書かない（番号は number の欄だけに置く）。実際 ${JSON.stringify(link.label)}`);
    }
  });
}

function validateArrangement(violations, zone, at) {
  const name = resolveArrangement(zone);
  const arrangement = typeof name === "string" && Object.prototype.hasOwnProperty.call(ARRANGEMENTS, name)
    ? ARRANGEMENTS[name]
    : null;
  if (!arrangement) {
    pushViolation(violations, `${at}.arrangement`, "VA-C14", `arrangement は ${Object.keys(ARRANGEMENTS).join(" / ")} のいずれか（省略時は ${DIAGRAM.defaultArrangement}。実際 ${JSON.stringify(zone.arrangement)}）`);
  } else if (Array.isArray(zone.chain)
    // 組の数が VA-C12 の幅の外なら、そちらが1件だけ報告する（同じ1点を2つの rule で数えない）
    && zone.chain.length >= DIAGRAM_TEXT.chainMin && zone.chain.length <= DIAGRAM_TEXT.chainMax
    && !arrangement.positions[String(zone.chain.length)]) {
    pushViolation(violations, `${at}.arrangement`, "VA-C14", `arrangement ${name} で並べられる組の数は ${Object.keys(arrangement.positions).join("・")} だけ（実際 ${zone.chain.length}）`);
  }
  const allows = arrangement && Array.isArray(arrangement.allows) ? arrangement.allows : [];
  for (const key of GATED_ZONE_FIELDS) {
    if (!isAbsent(zone[key]) && arrangement && !allows.includes(key)) {
      pushViolation(violations, `${at}.${key}`, "VA-C14", `${key} は allows に ${key} を持つ arrangement（${Object.keys(ARRANGEMENTS).filter((k) => (ARRANGEMENTS[k].allows || []).includes(key)).join(" / ")}）のゾーンだけに置ける（実際 ${name}）`);
    }
  }
  if (!isAbsent(zone.arrow) && arrangement && allows.includes("arrow")
    && !(typeof zone.arrow === "string" && Object.prototype.hasOwnProperty.call(arrangement.arrows, zone.arrow))) {
    pushViolation(violations, `${at}.arrow`, "VA-C14", `arrow は ${Object.keys(arrangement.arrows).join(" / ")} のいずれか（実際 ${JSON.stringify(zone.arrow)}）`);
  }
  validateOptionalText(violations, zone.cycleCenter, `${at}.cycleCenter`, DIAGRAM_TEXT.cycleCenterMin, DIAGRAM_TEXT.cycleCenterMax, "円環の中央に置く一言");
}

function validateIconRow(violations, iconRow, at) {
  if (isAbsent(iconRow)) return;
  if (!Array.isArray(iconRow)) {
    pushViolation(violations, at, "schema", `配列である必要がある（実際 ${typeof iconRow}）`);
    return;
  }
  if (iconRow.length < DIAGRAM_TEXT.iconRowMin || iconRow.length > DIAGRAM_TEXT.iconRowMax) {
    pushViolation(violations, at, "VA-C14", `iconRow（ゾーンの下に並べる小さな絵記号の列）は${DIAGRAM_TEXT.iconRowMin}〜${DIAGRAM_TEXT.iconRowMax}個である必要がある（実際 ${iconRow.length}）`);
  }
  iconRow.forEach((item, ii) => {
    const iat = `${at}[${ii}]`;
    if (!item || typeof item.icon !== "string" || item.icon.length === 0) {
      pushViolation(violations, `${iat}.icon`, "VA-C07", "icon は非空の描画の指示である必要がある");
    }
    validateLabel(violations, item ? item.label : undefined, `${iat}.label`);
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
        pushViolation(violations, `${lat}.icon`, "VA-C07", "icon は非空の描画の指示である必要がある");
      }
      validateLabel(violations, link ? link.label : undefined, `${lat}.label`);
      if (!link || typeof link !== "object") return;
      validateOptionalText(violations, link.bubble, `${lat}.bubble`, DIAGRAM_TEXT.bubbleMin, DIAGRAM_TEXT.bubbleMax, "吹き出しの中の一言。本文の発言・心の声から取る");
      validateOptionalText(violations, link.callout, `${lat}.callout`, DIAGRAM_TEXT.calloutMin, DIAGRAM_TEXT.calloutMax, "ラベルの下の補足の囲み。本文の条件・数字から取る");
      if (!isAbsent(link.bubbleShape)) {
        if (!BUBBLE_SHAPES.includes(link.bubbleShape)) {
          pushViolation(violations, `${lat}.bubbleShape`, "VA-C14", `bubbleShape は ${BUBBLE_SHAPES.join(" / ")} のいずれか（省略時は ${DIAGRAM.defaultBubbleShape}。実際 ${JSON.stringify(link.bubbleShape)}）`);
        } else if (isAbsent(link.bubble)) {
          pushViolation(violations, `${lat}.bubbleShape`, "VA-C14", "bubbleShape は bubble がある組にだけ置く");
        }
      }
    });
    validateNumbers(violations, zone.chain, at);
  }

  validateArrangement(violations, zone, at);
  validateIconRow(violations, zone.iconRow, `${at}.iconRow`);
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
  if (isAbsent(summary)) {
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

function iconRowTotal(zones) {
  return zones.reduce((sum, zone) => sum + (zone && Array.isArray(zone.iconRow) ? zone.iconRow.length : 0), 0);
}

/**
 * diagram.drawnFields の path（"zones[].chain[].bubble" の形）を構造データの値へ広げる。
 * "[]" の段は配列を展開し、位置は VA-C11 と同じ "zones[0].chain[1].bubble" の形で返す。
 */
function resolveFieldPath(root, fieldPath) {
  let nodes = [{ at: "", value: root }];
  for (const segment of fieldPath.split(".")) {
    const expand = segment.endsWith("[]");
    const key = expand ? segment.slice(0, -2) : segment;
    const next = [];
    for (const node of nodes) {
      if (!node.value || typeof node.value !== "object" || Array.isArray(node.value)) continue;
      const child = node.value[key];
      const at = node.at ? `${node.at}.${key}` : key;
      if (expand) {
        if (Array.isArray(child)) child.forEach((item, i) => next.push({ at: `${at}[${i}]`, value: item }));
      } else if (!isAbsent(child)) {
        next.push({ at, value: child });
      }
    }
    nodes = next;
  }
  return nodes;
}

/**
 * 図に字として描かれる文字の一覧。DP-C12 の照合・VA-C11・textBlocks が同じ一覧を使う。
 * join のある欄（chain の組）は部品を空白なしでつないだ文字列を1つの塊とする。
 * 返す値: [{ at, text, parts: [{ at, value }], check }]（文字列でない部品は schema 側で止まる）
 */
function drawnTexts(structure) {
  const items = [];
  for (const field of DRAWN_FIELDS) {
    for (const node of resolveFieldPath(structure, field.path)) {
      let parts;
      if (Array.isArray(field.join)) {
        if (!node.value || typeof node.value !== "object") continue;
        parts = field.join
          .filter((key) => typeof node.value[key] === "string")
          .map((key) => ({ at: `${node.at}.${key}`, value: node.value[key] }));
      } else {
        parts = typeof node.value === "string" ? [{ at: node.at, value: node.value }] : [];
      }
      if (parts.length === 0) continue;
      items.push({ at: node.at, text: parts.map((part) => part.value).join(""), parts, check: field.check });
    }
  }
  return items;
}

/**
 * 図に描く文字の塊の数（diagram.drawnFields の欄の空でないもの）。VA-C16 の判定と
 * density.textBlocks が同じ数え方を使う。
 */
function countTextBlocks(structure) {
  return drawnTexts(structure).filter((item) => item.text.trim() !== "").length;
}

/**
 * VA-C16: 図に描く文字の塊は diagram.text.textBlocksMin 以上。上限 textBlocksGuideMax は目安で、
 * ここでは見ない（量の多い図を止めないため）。
 */
function validateTextBlocks(violations, structure) {
  const blocks = countTextBlocks(structure);
  if (blocks < DIAGRAM_TEXT.textBlocksMin) {
    pushViolation(
      violations,
      "textBlocks",
      "VA-C16",
      `図に描く文字の塊が ${blocks} 個で、下限 ${DIAGRAM_TEXT.textBlocksMin} 個に足りない` +
        `（数える欄: headline・zones[].heading・chain の組・bubble・callout・cycleCenter・iconRow の label・` +
        `conclusion・summary の空でないもの。上限 ${DIAGRAM_TEXT.textBlocksGuideMax} 個は目安で止めない）。` +
        `本文の言葉で、吹き出し（bubble）・補足の囲み（callout）・小さな絵記号の列（iconRow）・` +
        `枠の下の補足の一文（conclusion）を足す`,
    );
  }
}

/**
 * 出力に載せる量の実測。合否は VA-C04 / VA-C12 / VA-C16 が決め、ここは読む人のための写しである。
 * pairs は絵記号とラベルの組（chain と iconRow）、textBlocks は図に描く文字の塊
 * （countTextBlocks）で、下限（textBlocksMin・VA-C16）と目安の上限（textBlocksGuideMax）と比べる値。
 * 組み立てる STYLE の「約 N 組・約 M 個」もこの2つから出す。
 */
function measureDensity(structure) {
  const zones = Array.isArray(structure.zones) ? structure.zones : [];
  const lines = (value) => (Array.isArray(value) ? value.filter((line) => typeof line === "string" && line.trim() !== "").length : 0);
  const summaryLineCount = lines(structure.summary);
  const chains = chainTotal(zones);
  const iconRows = iconRowTotal(zones);
  return {
    headlineChars: typeof structure.headline === "string" ? charLen(structure.headline) : null,
    zones: zones.length,
    chainPerZone: zones.map((zone) => (zone && Array.isArray(zone.chain) ? zone.chain.length : null)),
    chainTotal: chains,
    iconRowTotal: iconRows,
    pairs: chains + iconRows,
    summaryLines: summaryLineCount,
    summaryChars: Array.isArray(structure.summary)
      ? structure.summary.reduce((sum, line) => sum + (typeof line === "string" ? charLen(line) : 0), 0)
      : 0,
    textBlocks: countTextBlocks(structure),
    textBlocksMin: DIAGRAM_TEXT.textBlocksMin,
    textBlocksGuideMax: DIAGRAM_TEXT.textBlocksGuideMax,
  };
}

// VA-C11 の対象。図に字として描かれる欄（diagram.drawnFields）だけを見る。icon は描画指示で字にはならないので入れない。
const LATIN_LETTER_RE = /[A-Za-zＡ-Ｚａ-ｚ]/;
// 本人の図解が使っている英字だけを許す（2026-12-16）。半角の完全一致だけで、全角の「ＡＩ」は許さない。
const LATIN_ALLOWLIST = DIAGRAM_TEXT.latinAllowlist;

function withoutAllowedLatin(value) {
  return LATIN_ALLOWLIST.reduce((text, word) => text.split(word).join(""), value);
}

function validateDrawnTextIsJapanese(violations, structure) {
  for (const item of drawnTexts(structure)) {
    for (const part of item.parts) {
      if (LATIN_LETTER_RE.test(withoutAllowedLatin(part.value))) {
        pushViolation(violations, part.at, "VA-C11", `図に描く文字は日本語だけ（VS-06）。許す英字は ${LATIN_ALLOWLIST.map((word) => `「${word}」`).join("")} だけ。英字を含む: ${JSON.stringify(part.value)}。それ以外の固有名詞はカタカナか日本語に言い換える`);
      }
    }
  }
}

/** 英語の描画の指示として引用符の外に入る文字。ASCII の印字可能文字と allowedNonAscii だけ。 */
function isInstructionText(value) {
  return [...value].every((ch) => {
    const code = ch.codePointAt(0);
    return (code >= 0x20 && code <= 0x7e) || INSTRUCTION.allowedNonAscii.includes(ch);
  });
}

function validateInstructionText(violations, value, at, max, what, rule = "VA-C15") {
  if (typeof value !== "string" || value.trim() === "") {
    pushViolation(violations, at, rule, `${what}は空でない文字列である必要がある`);
    return;
  }
  if (!isInstructionText(value)) {
    const bad = [...new Set([...value].filter((ch) => !isInstructionText(ch)))];
    pushViolation(violations, at, rule, `${what}は英語の描画の指示として引用符の外に入るので、ASCII と ${INSTRUCTION.allowedNonAscii.join(" ")} だけで書く（日本語は字として描かれる）。使えない文字: ${bad.join(" ")}`);
  }
  if (value.includes("\"")) {
    pushViolation(violations, at, rule, `${what}に二重引用符を含めない（描く文字の引用の区切りが崩れる）`);
  }
  if (charLen(value) > max) {
    pushViolation(violations, at, rule, `${what}は${max}字以内（実際 ${charLen(value)} 字）`);
  }
}

/**
 * VA-C15。doNotDraw は常に、icon と描く文字の二重引用符は組み立てる回（compose）だけ照らす。
 * 手で書いたプロンプトを使う回は icon を日本語で書いてもよい（従来どおり）。
 */
function validateInstructionFields(violations, structure, { compose }) {
  const doNotDraw = structure.doNotDraw;
  if (!isAbsent(doNotDraw)) {
    if (!Array.isArray(doNotDraw) || doNotDraw.length > INSTRUCTION.doNotDrawMax) {
      pushViolation(violations, "doNotDraw", "VA-C15", `doNotDraw は0〜${INSTRUCTION.doNotDrawMax}要素の配列である必要がある（実際 ${Array.isArray(doNotDraw) ? doNotDraw.length : typeof doNotDraw}）`);
    } else {
      doNotDraw.forEach((item, i) => validateInstructionText(violations, item, `doNotDraw[${i}]`, INSTRUCTION.doNotDrawItemMax, "doNotDraw の項目"));
    }
  }
  if (!compose || !Array.isArray(structure.zones)) return;
  structure.zones.forEach((zone, zi) => {
    if (!zone || typeof zone !== "object") return;
    for (const key of ["chain", "iconRow"]) {
      if (!Array.isArray(zone[key])) continue;
      zone[key].forEach((item, ii) => {
        if (item && typeof item.icon === "string" && item.icon.length > 0) {
          validateInstructionText(violations, item.icon, `zones[${zi}].${key}[${ii}].icon`, INSTRUCTION.iconMax, "icon");
        }
      });
    }
  });
  for (const item of drawnTexts(structure)) {
    for (const part of item.parts) {
      if (part.value.includes("\"")) {
        pushViolation(violations, part.at, "VA-C15", "図に描く文字に二重引用符を含めない（プロンプトの引用の区切りが崩れる）。「」か『』を使う");
      }
    }
  }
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

// --- X投稿に貼る図解サムネイル（x-hook）の欄 -----------------------------------------

/** layout を省略した hook は既定の版面（前 → ？ → 後 の3枚）として扱う。 */
function resolveHookLayout(hook) {
  return isAbsent(hook.layout) ? HOOK.defaultLayout : hook.layout;
}

function hookLayoutOf(hook) {
  const name = resolveHookLayout(hook);
  return typeof name === "string" && Object.prototype.hasOwnProperty.call(HOOK.layouts, name)
    ? { name, layout: HOOK.layouts[name] }
    : { name, layout: null };
}

/** 画像に字として描く hook の文字（headline と各札の label）。HB-08・HB-11・組み立てが同じ一覧を使う。 */
function hookDrawnTexts(hook) {
  const items = [];
  if (typeof hook.headline === "string") items.push({ at: "hook.headline", text: hook.headline });
  if (Array.isArray(hook.cards)) {
    hook.cards.forEach((card, i) => {
      if (card && typeof card.label === "string") items.push({ at: `hook.cards[${i}].label`, text: card.label });
    });
  }
  return items;
}

function validateHookCard(violations, card, at, { isQuestionSlot, layoutKnown, compose }) {
  if (!card || typeof card !== "object" || Array.isArray(card)) {
    pushViolation(violations, at, "schema", "オブジェクトが必要");
    return null;
  }
  let labelLen = null;
  if (typeof card.label !== "string") {
    pushViolation(violations, `${at}.label`, "schema", "label は文字列である必要がある");
  } else {
    labelLen = charLen(card.label);
    if (labelLen < HOOK_TEXT.labelMin || labelLen > HOOK_TEXT.labelMax) {
      pushViolation(violations, `${at}.label`, "HB-03", `${HOOK_TEXT.labelMin}〜${HOOK_TEXT.labelMax}字である必要がある（実際 ${labelLen} 字）。札の文字はスマホの幅でも読める短さにする`);
    }
  }
  if (!isAbsent(card.question) && typeof card.question !== "boolean") {
    pushViolation(violations, `${at}.question`, "schema", "question は true か false（省略は false）");
  }
  const isQuestion = card.question === true;
  if (isQuestion) {
    if (layoutKnown && !isQuestionSlot) {
      pushViolation(violations, `${at}.question`, "HB-04", "問いの札（question: true）は layout で決まった位置の1枚だけに置く");
    }
    if (typeof card.label === "string" && !card.label.endsWith(HOOK.questionSuffix)) {
      pushViolation(violations, `${at}.label`, "HB-04", `問いの札の label は全角の「${HOOK.questionSuffix}」で終える（実際 ${JSON.stringify(card.label)}）。やり方は伏せて、答えは本文に書く`);
    }
    for (const key of ["icon", "iconPrompt"]) {
      if (!isAbsent(card[key])) {
        pushViolation(violations, `${at}.${key}`, "HB-04", `問いの札の絵は大きな「${HOOK.questionSuffix}」に決まっているので ${key} を書かない`);
      }
    }
    return labelLen;
  }
  if (layoutKnown && isQuestionSlot) {
    pushViolation(violations, `${at}.question`, "HB-04", "この位置の札は問いの札にする（question: true と、全角の「？」で終わる label）");
  }
  if (typeof card.icon !== "string" || card.icon.trim() === "") {
    pushViolation(violations, `${at}.icon`, "HB-05", "問いでない札は icon（札に描く絵の日本語の説明。人物は使わず、人数は椅子・カップ・ノートなどの物で表す）が必要");
  }
  if (compose || !isAbsent(card.iconPrompt)) {
    validateInstructionText(violations, card.iconPrompt, `${at}.iconPrompt`, HOOK.instruction.iconPromptMax, "iconPrompt（icon と同じ絵の英語の描画の指示）", "HB-05");
  }
  return labelLen;
}

/**
 * hook の欄の検査（HB-01〜HB-10）。--only に x-hook を含むときだけ呼ぶ。
 * compose は build が x-hook.prompt.txt を組み立てる回（既定）で、iconPrompt を必須にする。
 */
function validateHook(violations, structure, { compose }) {
  const hook = structure.hook;
  if (isAbsent(hook)) {
    pushViolation(violations, "hook", "HB-10", `x-hook（X投稿に貼る図解サムネイル）を作る回は hook が必要。layout（${Object.keys(HOOK.layouts).join(" / ")}）・headline・cards を書く（prompts/x-longpost-analyze-visual-structure.md の hook の節）。x-hook を作らない回は --only で外す`);
    return;
  }
  if (typeof hook !== "object" || Array.isArray(hook)) {
    pushViolation(violations, "hook", "HB-01", `hook はオブジェクトである必要がある（実際 ${Array.isArray(hook) ? "array" : typeof hook}）`);
    return;
  }
  const { name: layoutName, layout } = hookLayoutOf(hook);
  if (!layout) {
    pushViolation(violations, "hook.layout", "HB-01", `layout は ${Object.keys(HOOK.layouts).join(" / ")} のいずれか（省略時は ${HOOK.defaultLayout}。実際 ${JSON.stringify(hook.layout)}）`);
  }

  let total = 0;
  let totalKnown = true;
  if (typeof hook.headline !== "string") {
    pushViolation(violations, "hook.headline", "schema", "headline は文字列である必要がある");
    totalKnown = false;
  } else {
    const n = charLen(hook.headline);
    total += n;
    if (n < HOOK_TEXT.headlineMin || n > HOOK_TEXT.headlineMax) {
      pushViolation(violations, "hook.headline", "HB-02", `${HOOK_TEXT.headlineMin}〜${HOOK_TEXT.headlineMax}字である必要がある（実際 ${n} 字）。読む人の今の状況・悩みを1行で書く`);
    }
  }

  if (!Array.isArray(hook.cards)) {
    pushViolation(violations, "hook.cards", "schema", `配列である必要がある（実際 ${typeof hook.cards}）`);
    totalKnown = false;
  } else {
    const expected = layout ? HOOK_TEXT.cards[layoutName] : null;
    if (expected !== null && hook.cards.length !== expected) {
      pushViolation(violations, "hook.cards", "HB-03", `layout ${layoutName} の cards はちょうど${expected}枚（実際 ${hook.cards.length}）`);
    }
    hook.cards.forEach((card, i) => {
      const labelLen = validateHookCard(violations, card, `hook.cards[${i}]`, {
        isQuestionSlot: Boolean(layout) && i === layout.questionIndex,
        layoutKnown: Boolean(layout),
        compose,
      });
      if (labelLen === null) totalKnown = false;
      else total += labelLen;
    });
    // 問いの札が1枚も無い形は、決まった位置の札への HB-04（「この位置の札は問いの札にする」）が
    // 1件だけ報告する（同じ1点を2つの文で数えない）。
  }
  if (totalKnown && total > HOOK_TEXT.totalMax) {
    pushViolation(violations, "hook", "HB-06", `headline と全 label の合計は${HOOK_TEXT.totalMax}字以内（実際 ${total} 字）。文字が多いと直感的に見たいと思われない`);
  }

  if (!isAbsent(hook.emphasis)) {
    const count = typeof hook.emphasis === "string" && hook.emphasis !== "" && typeof hook.headline === "string"
      ? hook.headline.split(hook.emphasis).length - 1
      : 0;
    if (count !== 1) {
      pushViolation(violations, "hook.emphasis", "HB-07", `emphasis は headline にちょうど1回現れる部分（アクセント色で塗る核の語）である必要がある（実際 ${count} 回）`);
    }
  }

  for (const item of hookDrawnTexts(hook)) {
    if (LATIN_LETTER_RE.test(withoutAllowedLatin(item.text))) {
      pushViolation(violations, item.at, "HB-08", `画像に描く文字は日本語だけ。許す英字は ${LATIN_ALLOWLIST.map((word) => `「${word}」`).join("")} だけ。英字を含む: ${JSON.stringify(item.text)}`);
    }
    if (item.text.includes("\"")) {
      pushViolation(violations, item.at, "HB-08", "画像に描く文字に二重引用符を含めない（プロンプトの引用の区切りが崩れる）。「」か『』を使う");
    }
  }
  if (typeof hook.emphasis === "string" && /[「」"]/.test(hook.emphasis)) {
    pushViolation(violations, "hook.emphasis", "HB-08", "emphasis に「」や二重引用符を含めない（プロンプトでは「」で囲んで指す）");
  }

  const blank = hook.blankObjects;
  if (!isAbsent(blank)) {
    if (!Array.isArray(blank) || blank.length > HOOK.instruction.blankObjectsMax) {
      pushViolation(violations, "hook.blankObjects", "HB-09", `blankObjects は0〜${HOOK.instruction.blankObjectsMax}要素の配列である必要がある（実際 ${Array.isArray(blank) ? blank.length : typeof blank}）`);
    } else {
      blank.forEach((item, i) => validateInstructionText(violations, item, `hook.blankObjects[${i}]`, HOOK.instruction.blankObjectItemMax, "blankObjects の項目（字を書かせない物の英語の名前）", "HB-09"));
    }
  }
}

/**
 * 図解の欄の検査。--only に diagram を含むときだけ呼ぶ（サムネイルだけの回は描かない欄で止めない）。
 */
function validateDiagram(violations, structure, { compose }) {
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
  validateTextBlocks(violations, structure);
  validateDrawnTextIsJapanese(violations, structure);
  validateInstructionFields(violations, structure, { compose });
}

function validate(structure, { diagram = true, compose = false, hook = true, composeHook = true } = {}) {
  const violations = [];

  if (typeof structure.title !== "string" || structure.title.length === 0) {
    pushViolation(violations, "title", "schema", "title は非空文字列である必要がある");
  }

  if (diagram) validateDiagram(violations, structure, { compose });
  if (hook) validateHook(violations, structure, { compose: composeHook });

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

function quote(text) {
  return `"${text}"`;
}

/**
 * 図解の prompt.txt を構造データと照らす。組み立てた本文も、手で書いた本文も同じ物差しで見る。
 * summary が無い構造データは VA-C12 で止まるので、DP-C09 は summary がある回だけ照らす。
 */
function validateDiagramPrompt(structure, promptText, at) {
  const violations = [];
  const lines = summaryLines(structure);
  if (lines.length > 0) {
    const missing = lines.filter((line) => !promptText.includes(quote(line)));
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
  for (const item of drawnTexts(structure)) {
    if (item.check !== "DP-C12" || item.text.trim() === "") continue;
    if (!promptText.includes(quote(item.text))) {
      pushViolation(violations, at, "DP-C12", `構造データの ${item.at} の文字列 ${JSON.stringify(item.text)} が引用符つきでプロンプトに無い。図に描く文字はどれも "…" でそのまま書く（chain の組は number と label を空白なしでつなぐ）`);
    }
  }
  return violations;
}

// --- 図解プロンプトの組み立て（--write-diagram-prompt） ------------------------------

/** 雛形の {key} を1回だけ置き換える。差し込んだ値は読み直さない。雛形に未知の鍵があれば止める。 */
function fill(template, values) {
  return String(template).replace(/\{(\w+)\}/g, (match, key) => {
    if (!Object.prototype.hasOwnProperty.call(values, key)) {
      throw new Error(`visual-spec.json の雛形に値の無い鍵 {${key}} がある: ${template}`);
    }
    return String(values[key]);
  });
}

function numberWord(n) {
  const word = PROMPT.numberWords[String(n)];
  if (!word) throw new Error(`visual-spec.json の diagram.prompt.numberWords に ${n} が無い`);
  return word;
}

/** icon は英語の描画の指示。文の途中に差し込むので、末尾の句点と前後の空白を落とす。 */
function iconPhrase(icon) {
  return String(icon).trim().replace(/[.\s]+$/, "");
}

function zoneLayoutLines(zone, zoneName) {
  const arrangement = ARRANGEMENTS[resolveArrangement(zone)];
  const count = String(zone.chain.length);
  const arrowText = arrangement.arrows
    ? arrangement.arrows[isAbsent(zone.arrow) ? arrangement.defaultArrow : zone.arrow]
    : "";
  const lines = [fill(arrangement.layout[count], { zone: zoneName, arrow: arrowText })];
  if ((arrangement.allows || []).includes("cycleCenter")) {
    lines.push(fill(isAbsent(zone.cycleCenter) ? arrangement.noCenter : arrangement.center, { zone: zoneName }));
  }
  if (Array.isArray(zone.iconRow) && zone.iconRow.length > 0) {
    lines.push(fill(PROMPT.attachments.iconRow, { zone: zoneName, count: numberWord(zone.iconRow.length) }));
  }
  const conclusion = Array.isArray(zone.conclusion) ? zone.conclusion.filter((line) => typeof line === "string" && line.trim() !== "") : [];
  if (conclusion.length > 0) {
    lines.push(fill(PROMPT.attachments.conclusion[String(conclusion.length)], { zone: zoneName }));
  }
  return lines;
}

function zoneContentLines(zone, zoneName) {
  const content = PROMPT.content;
  const arrangement = ARRANGEMENTS[resolveArrangement(zone)];
  const positions = arrangement.positions[String(zone.chain.length)];
  const lines = [fill(content.heading, { zone: zoneName, text: quote(zone.heading) })];
  zone.chain.forEach((link, i) => {
    const bubble = isAbsent(link.bubble)
      ? ""
      : fill(content.bubble[isAbsent(link.bubbleShape) ? DIAGRAM.defaultBubbleShape : link.bubbleShape], { text: quote(link.bubble) });
    const callout = isAbsent(link.callout) ? "" : fill(content.callout, { text: quote(link.callout) });
    lines.push(fill(content.item, {
      zone: zoneName,
      position: positions[i],
      icon: iconPhrase(link.icon),
      bubble,
      label: quote(`${isAbsent(link.number) ? "" : link.number}${link.label}`),
      callout,
    }));
  });
  if (!isAbsent(zone.cycleCenter)) {
    lines.push(fill(content.cycleCenter, { zone: zoneName, text: quote(zone.cycleCenter) }));
  }
  if (Array.isArray(zone.iconRow) && zone.iconRow.length > 0) {
    const items = zone.iconRow
      .map((item) => fill(content.iconRowItem, { icon: iconPhrase(item.icon), label: quote(item.label) }))
      .join(content.iconRowSeparator);
    lines.push(fill(content.iconRow, { zone: zoneName, items }));
  }
  const conclusion = Array.isArray(zone.conclusion) ? zone.conclusion.filter((line) => typeof line === "string" && line.trim() !== "") : [];
  if (conclusion.length > 0) {
    lines.push(fill(content.conclusion, { zone: zoneName, lines: conclusion.map(quote).join(content.lineSeparator) }));
  }
  return lines;
}

/**
 * 構造データから diagram.prompt.txt の本文を組み立てる。validate を通った構造データだけを渡す。
 * ブロックは STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE の5つで、ブロックの間に空行を1つ置く。
 */
function composeDiagramPrompt(structure) {
  const layoutName = resolveLayout(structure);
  const layoutPrompt = PROMPT.layouts[layoutName];
  const zones = structure.zones;
  const zoneNames = layoutPrompt.zoneNames[String(zones.length)];
  const summary = summaryLines(structure);
  const summaryLinesText = PROMPT.layoutCommon.summaryLines[String(summary.length)];
  const density = measureDensity(structure);
  const common = {
    zoneNoun: layoutPrompt.zoneNoun,
    zoneNounPlural: layoutPrompt.zoneNounPlural,
    summaryLines: summaryLinesText,
  };

  const style = PROMPT.style.map((line) => fill(line, {
    pairs: density.pairs,
    textBlocks: density.textBlocks,
    zoneCount: numberWord(zones.length),
    zoneNounPlural: layoutPrompt.zoneNounPlural,
  }));

  const layout = [
    ...PROMPT.layoutCommon.head.map((line) => fill(line, common)),
    ...layoutPrompt.middle[String(zones.length)].map((line) => fill(line, common)),
    ...zones.flatMap((zone, zi) => zoneLayoutLines(zone, zoneNames[zi])),
    ...PROMPT.layoutCommon.tail.map((line) => fill(line, common)),
  ];

  const content = [
    PROMPT.content.head,
    fill(PROMPT.content.title, { text: quote(structure.headline) }),
    ...zones.flatMap((zone, zi) => zoneContentLines(zone, zoneNames[zi])),
    fill(PROMPT.content.summary, { summaryLines: summaryLinesText, lines: summary.map(quote).join(PROMPT.content.lineSeparator) }),
  ];

  const typography = [
    ...PROMPT.typography.lines,
    layoutName === "steps" ? PROMPT.typography.lastSteps : PROMPT.typography.last,
  ];

  const doNotDraw = Array.isArray(structure.doNotDraw) ? structure.doNotDraw : [];
  const negative = [
    ...PROMPT.negative,
    ...doNotDraw.map((item) => fill(PROMPT.doNotDraw, { item: iconPhrase(item) })),
  ];

  return `${[style, layout, content, typography, negative].map((block) => block.join("\n")).join("\n\n")}\n`;
}

// --- X投稿に貼る図解サムネイルのプロンプトの組み立て（x-hook。既定で組み立てる） -------------

/** 英語の物の名前を「a, b, c or d」の形でつなぐ。区切りの語は visual-spec.json が持つ。 */
function joinObjects(items) {
  const negative = HOOK_PROMPT.negative;
  if (items.length <= 1) return items.join("");
  return `${items.slice(0, -1).join(negative.listSeparator)}${negative.listLast}${items[items.length - 1]}`;
}

function capitalize(word) {
  return word.charAt(0).toUpperCase() + word.slice(1);
}

/**
 * 構造データの hook から x-hook.prompt.txt の本文を組み立てる。validate を通った構造データだけを渡す。
 * ブロックは STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE の5つで、ブロックの間に空行を1つ置く。
 * 色は thumbnails.palette（X サムネ・note サムネと同じ配色）の background / text / accent だけを使い、
 * support は使わない（HK-04）。
 */
function composeHookPrompt(structure, kind) {
  const hook = structure.hook;
  const { layout } = hookLayoutOf(hook);
  const palette = structure.thumbnails.palette;
  const colors = { background: palette.background, text: palette.text, accent: palette.accent };
  const hasEmphasis = !isAbsent(hook.emphasis);
  const hasLatin = hookDrawnTexts(hook).some((item) => LATIN_ALLOWLIST.some((word) => item.text.includes(word)));

  const accentLine = fill(HOOK_PROMPT.accentLine[hasEmphasis ? "emphasis" : "plain"], colors);
  const style = HOOK_PROMPT.style.map((line) => fill(line, { ...colors, accentLine }));

  const layoutLines = [
    ...HOOK_PROMPT.layoutHead.map((line) => fill(line, { ratio: KINDS[kind].ratio.label })),
    ...layout.cards.map((line) => fill(line, colors)),
    ...HOOK_PROMPT.layoutTail.map((line) => fill(line, colors)),
  ];

  const content = [
    HOOK_PROMPT.content.head,
    fill(HOOK_PROMPT.content.headline, { headline: quote(hook.headline) }),
  ];
  if (hasEmphasis) content.push(fill(HOOK_PROMPT.content.emphasis, { ...colors, emphasis: hook.emphasis }));
  hook.cards.forEach((card, i) => {
    const position = layout.positions[i];
    const pictogram = card.question === true
      ? fill(HOOK_PROMPT.content.questionPictogram, colors)
      : iconPhrase(card.iconPrompt);
    content.push(fill(HOOK_PROMPT.content.card, {
      Position: capitalize(position),
      position,
      pictogram,
      label: quote(card.label),
    }));
  });

  const typography = [
    HOOK_PROMPT.typography.head,
    ...(hasLatin ? [HOOK_PROMPT.typography.latin] : []),
    ...HOOK_PROMPT.typography.body,
    fill(HOOK_PROMPT.typography.color[hasEmphasis ? "emphasis" : "plain"], colors),
    ...HOOK_PROMPT.typography.tail,
  ];

  const negativeSpec = HOOK_PROMPT.negative;
  const blankObjects = Array.isArray(hook.blankObjects) ? hook.blankObjects.map(iconPhrase) : [];
  const negative = [
    ...negativeSpec.head.map((line) => fill(line, { arrowLimit: layout.arrowLimit })),
    blankObjects.length > 0 ? fill(negativeSpec.blank, { objects: joinObjects(blankObjects) }) : negativeSpec.blankDefault,
    fill(negativeSpec.cards, { extraCard: layout.extraCard }),
    negativeSpec.latin[hasLatin ? "allowed" : "plain"],
    ...negativeSpec.tail,
  ];

  return `${[style, layoutLines, content, typography, negative].map((block) => block.join("\n")).join("\n\n")}\n`;
}

/**
 * HB-11: x-hook.prompt.txt に headline と全 label が引用符つきでそのままあるか。組み立てた本文も、
 * --keep-hook-prompt で残した本文も同じ物差しで見る（並び・配色・NEGATIVE は lint-thumbnail-prompt.js の HL が見る）。
 */
function validateHookPrompt(structure, promptText, at) {
  const violations = [];
  const hook = structure.hook;
  if (!hook || typeof hook !== "object") return violations;
  for (const item of hookDrawnTexts(hook)) {
    if (item.text.trim() === "") continue;
    if (!promptText.includes(quote(item.text))) {
      pushViolation(violations, at, "HB-11", `構造データの ${item.at} の文字列 ${JSON.stringify(item.text)} が引用符つきでプロンプトに無い。画像に描く文字はどれも "…" でそのまま書く`);
    }
  }
  return violations;
}

function buildMeta(kind, structure) {
  const spec = KINDS[kind];
  const generationSize = `${spec.generation.width}x${spec.generation.height}`;
  const deliverySize = `${spec.delivery.width}x${spec.delivery.height}`;
  // 生成の起動指示文（generate-images-codex.js）が読む見た目の情報。図解は版面の種類、
  // サムネイルは投稿ごとに選んだ配色。どちらも構造データが正本で、ここは写しを置くだけ。
  // X投稿に貼る図解サムネイルは配色に加え、版面と強調の語の有無（アクセント色を塗る所の数）を写す。
  const appearance = spec.palette === "diagram"
    ? { layout: resolveLayout(structure), layoutDefaulted: isAbsent(structure.layout) }
    : { palette: { ...structure.thumbnails.palette } };
  if (spec.family === "hook") {
    appearance.hook = {
      layout: resolveHookLayout(structure.hook),
      emphasis: !isAbsent(structure.hook.emphasis),
    };
  }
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
  const compose = Boolean(args.writeDiagramPrompt);
  if (compose && !diagramIncluded) {
    console.error(JSON.stringify({ error: "--write-diagram-prompt は --only に diagram を含む回だけに付ける" }));
    process.exit(2);
  }
  const hookKinds = kinds.filter((kind) => HOOK_KINDS.includes(kind));
  const hookIncluded = hookKinds.length > 0;
  const keepHookPrompt = Boolean(args.keepHookPrompt);
  if (keepHookPrompt && !hookIncluded) {
    console.error(JSON.stringify({ error: `--keep-hook-prompt は --only に ${HOOK_KINDS.join(" / ")} を含む回だけに付ける` }));
    process.exit(2);
  }
  // X投稿に貼る図解サムネイルのプロンプトは既定で組み立てる。--keep-hook-prompt は手で書いた本文を残す口。
  const composeHook = hookIncluded && !keepHookPrompt;
  if (keepHookPrompt) {
    const missing = hookKinds.filter((kind) => !fs.existsSync(path.join(args.outDir, `${kind}.prompt.txt`)));
    if (missing.length > 0) {
      console.error(JSON.stringify({ error: `--keep-hook-prompt で残すプロンプトが無い: ${missing.map((kind) => path.join(args.outDir, `${kind}.prompt.txt`)).join(", ")}。組み立てるなら --keep-hook-prompt を外す` }));
      process.exit(2);
    }
  }
  const violations = validate(structure, { diagram: diagramIncluded, compose, hook: hookIncluded, composeHook });
  // プロンプトの照合で足した違反と区別するため、構造データの検査が通ったかをここで控える。
  const structureValid = violations.length === 0;
  const diagramChecks = diagramIncluded ? "checked" : "skipped-not-in-only";
  const hookChecks = hookIncluded ? "checked" : "skipped-not-in-only";
  // 図解を検査した回は、合否の根拠になった量を出力に写す（ok のときも fail のときも）。
  const density = diagramIncluded ? { density: measureDensity(structure) } : {};
  const promptChecks = {};
  const promptPath = path.join(args.outDir, "diagram.prompt.txt");
  let composedText = null;
  if (compose) {
    if (!structureValid) {
      promptChecks.diagram = "skipped-structure-invalid";
    } else {
      try {
        composedText = composeDiagramPrompt(structure);
      } catch (err) {
        console.error(JSON.stringify({ error: `図解プロンプトを組み立てられません: ${err.message}` }));
        process.exit(2);
      }
      violations.push(...validateDiagramPrompt(structure, composedText, "diagram.prompt.txt (composed)"));
      promptChecks.diagram = "composed";
    }
  } else if (diagramIncluded) {
    if (fs.existsSync(promptPath)) {
      violations.push(...validateDiagramPrompt(structure, fs.readFileSync(promptPath, "utf8"), "diagram.prompt.txt"));
      promptChecks.diagram = "checked";
    } else {
      promptChecks.diagram = "skipped-no-prompt";
    }
  }
  const composedHook = {};
  for (const kind of hookKinds) {
    const hookPromptPath = path.join(args.outDir, `${kind}.prompt.txt`);
    if (!composeHook) {
      violations.push(...validateHookPrompt(structure, fs.readFileSync(hookPromptPath, "utf8"), `${kind}.prompt.txt`));
      promptChecks[kind] = "kept";
    } else if (!structureValid) {
      promptChecks[kind] = "skipped-structure-invalid";
    } else {
      let text;
      try {
        text = composeHookPrompt(structure, kind);
      } catch (err) {
        console.error(JSON.stringify({ error: `X投稿に貼る図解サムネイルのプロンプトを組み立てられません: ${err.message}` }));
        process.exit(2);
      }
      violations.push(...validateHookPrompt(structure, text, `${kind}.prompt.txt (composed)`));
      composedHook[kind] = { path: hookPromptPath, text };
      promptChecks[kind] = "composed";
    }
  }
  if (violations.length > 0) {
    console.log(JSON.stringify({ ok: false, violationCount: violations.length, violations, promptChecks, diagramChecks, hookChecks, ...density }, null, 2));
    process.exit(1);
  }

  try {
    fs.mkdirSync(args.outDir, { recursive: true });
  } catch (err) {
    console.error(JSON.stringify({ error: `出力ディレクトリを作成できません: ${err.message}` }));
    process.exit(2);
  }

  const composed = {};
  if (composedText !== null) {
    fs.writeFileSync(promptPath, composedText, "utf8");
    composed.composedPrompt = promptPath;
  }
  for (const [kind, { path: hookPromptPath, text }] of Object.entries(composedHook)) {
    fs.writeFileSync(hookPromptPath, text, "utf8");
    composed.composedHookPrompts = { ...(composed.composedHookPrompts || {}), [kind]: hookPromptPath };
  }

  const written = [];
  for (const kind of kinds) {
    const metaPath = path.join(args.outDir, `${kind}.meta.json`);
    fs.writeFileSync(metaPath, `${JSON.stringify(buildMeta(kind, structure), null, 2)}\n`, "utf8");
    written.push(metaPath);
  }

  console.log(JSON.stringify({ ok: true, violationCount: 0, written, ...composed, promptChecks, diagramChecks, hookChecks, ...density }, null, 2));
  process.exit(0);
}

main();
