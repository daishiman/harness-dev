#!/usr/bin/env node
/**
 * lint-thumbnail-prompt.js - サムネイル生成プロンプトの機械検証（決定論的処理）
 *
 * x-longpost-design-thumbnail-prompt.md に従って LLM が書いた x-thumb.prompt.txt /
 * note-thumb.prompt.txt を、画像生成に**入る前**に検査する。画像生成は課金される操作
 * なので、「守れているかを出力で確かめる」のではなく「守らせる指示が書けているか」を
 * 先に止める。thumbnail-style-canon.md §6 の3層のうち第3層にあたる。
 *
 * 検査する制約（thumbnail-style-canon.md / x-longpost-design-thumbnail-prompt.md §4）:
 *   TL-01  5ブロックが STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE の順に揃う
 *   TL-02  STYLE が visual-structure.json の thumbnails.palette の全色を hex で書いている
 *          （配色は投稿ごとに選ぶ。2026-12-16 に固定の4色から切り替えた）
 *   TL-03  図解の STYLE の混入がない（純白背景・白黒限定・黒塗りシルエット・アイコンリストの指定が残っていない）
 *   TL-04  NEGATIVE が人物の描画を禁じている（TS-03）
 *   TL-05  NEGATIVE が §3 の情報商材的意匠を分類ごとに禁じている（TS-09）
 *   TL-06  NEGATIVE が透過背景とアルファチャンネルを禁じている（TS-02）
 *   TL-07  LAYOUT が四辺 5% 余白と枠線禁止を書いている（TS-08）
 *   TL-08  LAYOUT の canvas 比率が kind と一致する（TS-01）
 *   TL-09  引用符で囲まれた日本語が2本以内で、各字数上限を満たす（TS-06。上限は
 *          visual-spec.json の thumbnailText）
 *   TL-10  絵文字・禁止語を含まない（TS-10。判定器は check-no-emoji.js と共通）
 *   TL-11  引用した主文・補助句が visual-structure.json と一字一句一致する（TP-C03）
 *   TL-12  2本の STYLE / TYPOGRAPHY / NEGATIVE が完全一致する（TP-C02）
 *   TL-13  引用符の外（地の文）に日本語が無い（TP-C01）。TL-04〜TL-08 は英語の語句で
 *          照合するので、日本語で書いた指示は語句表を足さずにこの規則で止める。核の語を
 *          示す「」（TP-C11）は、中身が引用した主文・補助句の一部のときだけ地の文に数えない
 *   TL-14  visual-structure.json の thumbnails.x と thumbnails.note で main / sub / emphasis /
 *          icons が同じ値である（TS-12。--only で x-thumb か note-thumb の1枚に絞った実行でも回る）
 *
 * X投稿に貼る図解サムネイル（x-hook。kinds[].family が "hook"）の x-hook.prompt.txt は、
 * build-visual-prompts.js が構造データの hook から組み立てる（--keep-hook-prompt のときは手で
 * 書いた本文）。どちらも画像生成の前に下の HL で照らす（x-hook-style-canon.md の HK-xx）:
 *   HL-01  5ブロックが STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE の順に揃う
 *   HL-02  STYLE が thumbnails.palette の background / text / accent を hex で書いている（HK-02・HK-04）
 *   HL-03  図解の STYLE の混入がない（TL-03 と同じ語）
 *   HL-04  NEGATIVE が人物の描画を禁じている（HK-03）
 *   HL-05  NEGATIVE が情報商材的意匠を6分類ごとに禁じている（HK-09。TL-05 と同じ語）
 *   HL-06  NEGATIVE が透過背景とアルファチャンネルを禁じている（HK-02）
 *   HL-07  LAYOUT が四辺 5% 以上の余白と枠線禁止を書いている（HK-08。build の定型文は 6%）
 *   HL-08  LAYOUT の canvas 比率が kind と一致する（HK-01）
 *   HL-09  画像に描ける文字の引用が hook の headline と全札の label と、順番どおり一字一句一致する（HK-11）。
 *          数えるのは、日本語を含む引用と、許す英字（diagram.text.latinAllowlist。半角の「AI」）を除くと英字が
 *          残らない引用のうち「AI」を含むものか見出し・札と同じ文字列のもの（"AI"・"AI？"・数字と記号だけの
 *          "100%" の札。build が通す札を HL-09 で落とさない）。札でない引用でも、日本語を含む引用と、AI のほかに
 *          英字を含まず AI を含む引用（"AI"・"AI2026"）は止める。札でない引用のうち、日本語を含まず AI 以外の
 *          英字を含むもの（"OK"・"OpenAI"）と、見出し・札に無い数字と記号だけのもの（"16:9"）は HL-09 では止めず、
 *          生成後の目視（HK-11）で見る。日本語を含まず AI 以外の英字を含む札（"OK"）は数えないので、その回は
 *          HL-09 が「札が1枚足りない」で止める（build も HB-08 で止める）
 *   HL-10  絵文字・禁止語を含まない（HK-10）
 *   HL-11  LAYOUT が矢印の本数を layout どおりに決めている（HK-05。gap は2本・question は1本）
 *   HL-12  support 色の hex を書かない（HK-04。support は X 投稿に貼る図解サムネイルでは使わない）
 *   HL-13  引用符の外（地の文）に日本語が無い（TL-13 と同じ処理。核の語を示す「」は、中身が
 *          引用した文字列の一部のときだけ地の文に数えない）
 *
 * 使用例:
 *   node scripts/lint-thumbnail-prompt.js --image-dir /path/to/images --structure /path/to/images/visual-structure.json
 *   node scripts/lint-thumbnail-prompt.js --image-dir /path/to/images --structure /path/to/images/visual-structure.json --only x-thumb
 *   node scripts/lint-thumbnail-prompt.js --image-dir /path/to/images --structure /path/to/images/visual-structure.json --only x-hook
 *
 * 終了コード: 0 = 全件PASS / 1 = 1件以上の違反 / 2 = 引数・入出力エラー
 */

"use strict";

const fs = require("fs");
const path = require("path");
const VISUAL_SPEC = require("../skills/run-x-visual-generate/references/visual-spec.json");
const { findEmoji } = require("./lib/text-rules.js");
const { paletteEntries, structurePalette } = require("./lib/visual-palette.js");

const BLOCKS = ["STYLE", "LAYOUT", "CONTENT", "TYPOGRAPHY", "NEGATIVE"];
// サムネイル（x-thumb / note-thumb）と、同じ配色を使う X投稿に貼る図解サムネイル（x-hook）は
// 版面と文字の正本が違うので、kinds[].family で分けて別の物差しで照らす。
const THUMB_KINDS = Object.keys(VISUAL_SPEC.kinds).filter(
  (kind) => VISUAL_SPEC.kinds[kind].palette === "thumbnail" && VISUAL_SPEC.kinds[kind].family === "thumbnail"
);
const HOOK_KINDS = Object.keys(VISUAL_SPEC.kinds).filter(
  (kind) => VISUAL_SPEC.kinds[kind].family === "hook"
);
// 既定で照らす種別。run-visual-set.js も同じ条件（palette が thumbnail）で lint の対象を決める。
const LINT_KINDS = [...THUMB_KINDS, ...HOOK_KINDS];
const HOOK = VISUAL_SPEC.hook;
const THUMB_TEXT = VISUAL_SPEC.thumbnailText;
const THUMB_PALETTE = VISUAL_SPEC.palettes.thumbnail;

// thumbnail-style-canon.md §3 の6分類。分類ごとに1語でも当たれば「その分類を禁じている」
// とみなす。完全一致の文言を強制すると、言い回しの改善が違反になってしまうため。
const NEGATIVE_TERM_GROUPS = [
  // 影を禁じるのは文字だけ（TS-04）。サムネイルの象徴物には柔らかい影を許すので、
  // 限定なしの "drop shadow" は分類の語に置かない（起動指示文の finishRule と食い違うため）。
  { id: "文字の装飾", terms: ["outlined text", "text outline", "text shadow", "3d text", "gradient text"] },
  // 高コントラストの配色（濃紺の地に黄色の核の語など）は投稿ごとに選んでよい（2026-12-16）。
  // 禁じるのは光らせる・虹色にするといった煽りの配色だけで、彩度の高さそのものは禁じない。
  { id: "配色", terms: ["neon", "glowing", "fluorescent", "rainbow"] },
  { id: "記号", terms: ["starburst", "star burst", "explosion", "speed lines", "sunburst", "lightning bolt", "crown"] },
  { id: "数字の煽り", terms: ["large number", "huge number", "circled number", "price"] },
  // 象徴物の背後に置く斜めの面1枚は support 色の役割として許す。禁じるのは要素の詰め込み。
  { id: "版面", terms: ["cluttered", "decorative rule", "collage"] },
  // 主役の象徴物と添える小物（合わせて3つまで）の質感・奥行きは許す。禁じるのは写真素材（ストックフォト・人物写真）。
  { id: "写真素材", terms: ["stock photo", "photograph"] },
];

// TS-03（人物禁止）と TS-02（不透明背景）は分類ではなく単一の要件なので別枠で見る。
const HUMAN_TERMS = ["no human", "no person", "no people", "no human figures", "no silhouette"];
const OPAQUE_TERMS = ["transparent background", "alpha channel"];

// 図解の STYLE の混入。サムネイルは図解の STYLE を継承しない（TP-C02 の廃止）。
// 語は x-longpost-design-diagram-prompt.md のブロック1（STYLE）の現行の定型文から取る。
// 定型文を変えたら、テストの test_diagram_style_block_leak_is_rejected が実物の STYLE で照らす。
// "#ffffff" はここに置かない。濃い地に白い文字を選んだ投稿では、文字色として正しく現れるため。
// 1.4.0 まであった "red ✕" / "single red" は、図解から赤をやめた 1.5.0 で定型文から消えたため外した。
const DIAGRAM_LEAK_TERMS = [
  "pure white background",
  "strictly black and white",
  "strictly black-and-white",
  "black (#000000) on white only",
  "solid black filled silhouettes",
  "attached icon list",
];

// palette のロール名の日本語表記。検査するロールは visual-spec.json の
// palettes.thumbnail の requiredRoles / optionalRoles から導き、ここへ並べ直さない。
const PALETTE_ROLE_LABELS = {
  background: "背景",
  text: "文字",
  accent: "アクセント",
  support: "補助面",
};

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--image-dir") args.imageDir = argv[++i];
    else if (argv[i] === "--structure") args.structure = argv[++i];
    else if (argv[i] === "--only") args.only = argv[++i];
  }
  return args;
}

function charLen(s) {
  return [...String(s)].length;
}

/** ブロック名から次のブロック名までを切り出す。見つからないブロックは null。 */
function splitBlocks(text) {
  const found = BLOCKS.map((name) => ({ name, index: text.indexOf(`${name}:`) }));
  const present = found.filter((b) => b.index >= 0).sort((a, b) => a.index - b.index);
  const blocks = {};
  present.forEach((b, i) => {
    const end = i + 1 < present.length ? present[i + 1].index : text.length;
    blocks[b.name] = text.slice(b.index, end);
  });
  return { blocks, order: present.map((b) => b.name) };
}

const JAPANESE_RE = /[぀-ヿ一-鿿]/;

/** 画像へ描かれる日本語は「引用符で囲まれた行」だけである（TS-11）。 */
function extractQuotedJapanese(contentBlock) {
  const hits = String(contentBlock).match(/"([^"]*)"/g) || [];
  return hits
    .map((h) => h.slice(1, -1))
    .filter((s) => JAPANESE_RE.test(s));
}

// HL-09 の引用。prompts の §11 は、引用符で囲むのを hook.headline と各札の label だけに決めている。ただし HL-09 が
// 数えるのは、画像に描ける文字の引用だけである。描ける文字は日本語と diagram.text.latinAllowlist の英字（半角の
// 「AI」）である。build の HB-08 が描く文字（hookDrawnTexts の見出しと札）を文字の種類で止めるのは AI 以外の英字
// だけで、数字と記号は通す（二重引用符は引用の区切りが崩れるので別に止める）。日本語を含むことまでは求めず、札は
// HB-03、見出しは HB-02 も字数しか見ないので、"AI"・"AI？" や数字と記号だけの "100%" の札も build は通す。日本語を
// 含む引用だけを拾うと、そうした札の回は build が通るのに HL-09 が「札が1枚足りない」で落ちる。
// そこで数える引用は次の3つにする。
//   - 日本語を含む引用
//   - 許す英字を除くと英字が残らず、許す英字を含む引用（"AI"・"AI2026"）。札でない引用でも、この類のものは HL-09
//     で止める。日本語と AI は画像に描ける文字なので、札に無い引用は画像に余分な文字を湧かせる
//   - 許す英字を除くと英字が残らず、見出し・札と同じ文字列の引用（expected に在る。数字と記号だけの札など）
// 札でない引用のうち、日本語を含まず AI 以外の英字を含むもの（"OK"・"OpenAI"）と、見出し・札に無い数字と
// 記号だけのもの（"16:9"）は HL-09 では止めず、生成後の目視（HK-11）で見る。日本語を含まず AI 以外の英字を
// 含む札（"OK"）は数えないので、その回は HL-09 が「札が1枚足りない」で止める（build も HB-08 で止める）。
// 英字は、x-hook の NEGATIVE の1文（visual-spec.json の
// hook.prompt.negative.latin）と HB-08 が描かせない。数字と記号だけの引用を止めないのは、§11 には反するが、
// 1.9.0 から通してきた指示文（数字・記号だけの引用を書いた否定の指示など）を lint で新たに落とさないため。
// 描かれたら HK-11 の目視（x-hook-style-canon.md §4 の「文字の湧き」）で落とす。
const LATIN_LETTER_RE = /[A-Za-zＡ-Ｚａ-ｚ]/;
const LATIN_ALLOWLIST = VISUAL_SPEC.diagram.text.latinAllowlist;

function withoutAllowedLatin(value) {
  return LATIN_ALLOWLIST.reduce((text, word) => text.split(word).join(""), value);
}

function extractQuotedHookText(contentBlock, expected) {
  const drawn = new Set((Array.isArray(expected) ? expected : []).filter((text) => typeof text === "string"));
  const hits = String(contentBlock).match(/"([^"]*)"/g) || [];
  return hits
    .map((h) => h.slice(1, -1))
    .filter((s) => JAPANESE_RE.test(s)
      || (!LATIN_LETTER_RE.test(withoutAllowedLatin(s))
        && (LATIN_ALLOWLIST.some((word) => s.includes(word)) || drawn.has(s))));
}

function lintOne(kind, promptPath, structure) {
  const violations = [];
  const push = (rule, detail) => violations.push({ kind, rule, detail });

  if (!fs.existsSync(promptPath)) {
    return [{ kind, rule: "TL-01", detail: `${promptPath} がありません` }];
  }
  const text = fs.readFileSync(promptPath, "utf8");
  const lower = text.toLowerCase();
  const spec = VISUAL_SPEC.kinds[kind];

  const { blocks, order } = splitBlocks(text);
  const missing = BLOCKS.filter((b) => !blocks[b]);
  if (missing.length > 0) {
    push("TL-01", `ブロックが欠けている: ${missing.join(", ")}`);
  }
  if (missing.length === 0 && order.join(",") !== BLOCKS.join(",")) {
    push("TL-01", `ブロックの順序が違う（実際 ${order.join(" -> ")}）`);
  }

  const style = blocks.STYLE || "";
  // 検査する色は、その投稿の構造データが選んだ palette から導く。規範の固定値と
  // 照らすと、投稿ごとに選んだ配色がすべて違反になり、逆に選んだ色が書かれていない
  // プロンプトが課金前の関門を素通りする。
  const styleLower = style.toLowerCase();
  const palette = structurePalette(structure);
  if (!palette) {
    push("TL-02", "visual-structure.json に thumbnails.palette がない。STYLE の色を照らす正本が無い");
  } else {
    for (const { role, hex } of paletteEntries(palette, THUMB_PALETTE)) {
      if (typeof hex !== "string" || !styleLower.includes(hex.toLowerCase())) {
        push("TL-02", `STYLE に${PALETTE_ROLE_LABELS[role] || role}色 ${hex} の hex 指定がない。色名だけでは生成のたびに色味が動く`);
      }
    }
  }

  // 図解の定型文は複数行に折り返されているので、改行をまたいだ語も当たるよう空白を1つに畳んで照らす。
  const flatLower = lower.replace(/\s+/g, " ");
  for (const leak of DIAGRAM_LEAK_TERMS) {
    if (flatLower.includes(leak)) {
      push("TL-03", `図解 palette の指定が混入している: "${leak}"。サムネイルは図解の STYLE を継承しない`);
    }
  }

  const negative = (blocks.NEGATIVE || "").toLowerCase();
  if (!HUMAN_TERMS.some((t) => negative.includes(t))) {
    push("TL-04", `NEGATIVE に人物の描画禁止がない（TS-03）。想定語のいずれか: ${HUMAN_TERMS.join(" / ")}`);
  }
  for (const group of NEGATIVE_TERM_GROUPS) {
    if (!group.terms.some((t) => negative.includes(t))) {
      push("TL-05", `NEGATIVE に「${group.id}」の禁止がない（TS-09）。想定語のいずれか: ${group.terms.join(" / ")}`);
    }
  }
  for (const t of OPAQUE_TERMS) {
    if (!negative.includes(t)) {
      push("TL-06", `NEGATIVE に "${t}" の禁止がない（TS-02）。透過背景はダークテーマで全文が消える`);
    }
  }

  // 核の語（emphasis）は TP-C11 で引用符の外の「」に置く。核の語は主文の一部なので、
  // 「」の中身が引用した文字列のどれかに含まれるときだけ地の文から外す。引用に無い
  // 日本語を「」で囲んだ指示（例:「人物を描かない」）は外さず、TL-13 で止める。
  const quotedAll = [...text.matchAll(/"([^"]*)"/g)].map((m) => m[1]);
  const prose = text
    .replace(/"[^"]*"/g, "")
    .replace(/「([^「」]+)」/g, (whole, inner) => (quotedAll.some((q) => q.includes(inner)) ? "" : whole));
  if (JAPANESE_RE.test(prose)) {
    push("TL-13", "引用符の外に日本語がある（TP-C01: 地の文は英語）。TL-04〜TL-08 は英語の語句で照合するため、日本語で書いた指示は検査されない。英語で書き直す");
  }

  const layout = (blocks.LAYOUT || "").toLowerCase();
  // 単なる "5%" の部分一致では、ゾーン幅の "65% width" / "35% width" にも当たってしまう。
  // 直前が数字でない 5% と、margin の語の両方を要求する。
  if (!/(?<![0-9])5%/.test(layout) || !layout.includes("margin")) {
    push("TL-07", "LAYOUT に四辺 5% 余白の指示がない（TS-08）");
  }
  if (!layout.includes("border") && !layout.includes("frame")) {
    push("TL-07", "LAYOUT に枠線で囲まない指示がない（TS-08）");
  }
  if (!layout.includes(spec.ratio.label.toLowerCase())) {
    push("TL-08", `LAYOUT の canvas 比率が ${spec.ratio.label} でない（TS-01）`);
  }

  const quoted = extractQuotedJapanese(blocks.CONTENT || "");
  if (quoted.length === 0) {
    push("TL-09", "CONTENT に引用符で囲まれた日本語がない。画像内テキストの正本が定まらない");
  } else if (quoted.length > 2) {
    push("TL-09", `画像へ描く日本語が ${quoted.length} 本ある。主文1本 + 補助句1本まで（TS-06）`);
  }
  quoted.forEach((s, i) => {
    const n = charLen(s);
    const max = i === 0 ? THUMB_TEXT.mainMax : THUMB_TEXT.subMax;
    if (i === 0 && n < THUMB_TEXT.mainMin) {
      push("TL-09", `主文が ${n} 字（下限 ${THUMB_TEXT.mainMin} 字。TS-06）: "${s}"`);
    }
    if (n > max) {
      push("TL-09", `引用文字列 ${i + 1} 本目が ${n} 字（上限 ${max} 字）: "${s}"`);
    }
  });
  const total = quoted.reduce((sum, s) => sum + charLen(s), 0);
  if (total > THUMB_TEXT.totalMax) {
    push("TL-09", `画像内の総字数が ${total} 字（上限 ${THUMB_TEXT.totalMax} 字。TS-06）`);
  }

  const structureKey = kind === "x-thumb" ? "x" : "note";
  const expectedThumb = structure.thumbnails && structure.thumbnails[structureKey];
  if (!expectedThumb || typeof expectedThumb.main !== "string") {
    push("TL-11", `visual-structure.json の thumbnails.${structureKey} が不正`);
  } else {
    const expected = [expectedThumb.main];
    if (expectedThumb.sub !== null && expectedThumb.sub !== undefined) expected.push(expectedThumb.sub);
    if (JSON.stringify(quoted) !== JSON.stringify(expected)) {
      push(
        "TL-11",
        `引用文が visual-structure.json と一致しない（期待 ${JSON.stringify(expected)} / 実際 ${JSON.stringify(quoted)}）`
      );
    }
  }

  const emoji = findEmoji(text);
  if (emoji.length > 0) {
    push("TL-10", `絵文字を含む: ${emoji.join(" ")}`);
  }
  for (const word of VISUAL_SPEC.textRules.forbiddenWords) {
    if (text.includes(word)) {
      push("TL-10", `禁止語「${word}」を含む（TS-10）`);
    }
  }

  return violations;
}

// TS-12: 2サイズは同じコピー・同じ象徴物で、配置だけを変える。主文だけでなく副文・核の語・
// 象徴物も比べる。どれか1つでもずれると、同じ投稿の2枚が別の主張に見えるため。
const SAME_COPY_FIELDS = ["main", "sub", "emphasis", "icons"];

function lintSameCopy(structure) {
  const thumbs = (structure && structure.thumbnails) || {};
  const x = thumbs.x;
  const note = thumbs.note;
  if (!x || typeof x !== "object" || !note || typeof note !== "object") {
    return [{
      kind: "x-thumb,note-thumb",
      rule: "TL-14",
      detail: "visual-structure.json に thumbnails.x と thumbnails.note の両方が要る（TS-12）",
    }];
  }
  const out = [];
  for (const field of SAME_COPY_FIELDS) {
    const a = JSON.stringify(x[field] ?? null);
    const b = JSON.stringify(note[field] ?? null);
    if (a !== b) {
      out.push({
        kind: "x-thumb,note-thumb",
        rule: "TL-14",
        detail: `thumbnails.x.${field} と thumbnails.note.${field} が違う（x ${a} / note ${b}）。2枚は同じコピー・同じ象徴物で、配置だけを変える（TS-12）`,
      });
    }
  }
  return out;
}

/** 引用符の外の日本語。核の語を示す「」は、中身が引用した文字列の一部のときだけ外す（TL-13 と同じ）。 */
function hasJapaneseOutsideQuotes(text) {
  const quotedAll = [...text.matchAll(/"([^"]*)"/g)].map((m) => m[1]);
  const prose = text
    .replace(/"[^"]*"/g, "")
    .replace(/「([^「」]+)」/g, (whole, inner) => (quotedAll.some((q) => q.includes(inner)) ? "" : whole));
  return JAPANESE_RE.test(prose);
}

// x-hook の余白の合格線（HK-08）。build の定型文はこれより広く 6% と書く（visual-spec.json の
// hook.prompt.layoutTail）。5% と書いた 2026-12-29 分は左右が 3.44%・2.93% で 5% を割り、6% と
// 左右を上下と同じ幅にと書いた 2026-12-28 分は左右 8.36%・8.32% だった（2026-12-27 実測、各1枚）。
// 手で書いた本文（--keep-hook-prompt）と 5% で生成済みの回の本文は 5% のままでも通す。
const HOOK_MARGIN_MIN_PCT = 5;

/**
 * LAYOUT に書いた余白の割合を読む。「N% (empty) margin」と「margin(s) of (at least) N%」の2つの形だけを読み、
 * margin の語と隣り合わない割合（"65% width" など）は数えない。直前が数字・小数点の数字も読まない。
 */
function hookMarginPercents(layoutText) {
  const found = [];
  for (const m of layoutText.matchAll(/(?<![0-9.])(\d+(?:\.\d+)?)\s*%\s+(?:empty\s+|blank\s+)?margins?\b/g)) found.push(Number(m[1]));
  for (const m of layoutText.matchAll(/\bmargins?\s+(?:of\s+)?(?:at\s+least\s+)?(?<![0-9.])(\d+(?:\.\d+)?)\s*%/g)) found.push(Number(m[1]));
  return found;
}

/** X投稿に貼る図解サムネイルの prompt.txt の検査（HL-01〜HL-13）。 */
function lintHook(kind, promptPath, structure) {
  const violations = [];
  const push = (rule, detail) => violations.push({ kind, rule, detail });

  if (!fs.existsSync(promptPath)) {
    return [{ kind, rule: "HL-01", detail: `${promptPath} がありません。build-visual-prompts.js を --only ${kind} で回すと構造データの hook から組み立てる` }];
  }
  const text = fs.readFileSync(promptPath, "utf8");
  const lower = text.toLowerCase();
  const spec = VISUAL_SPEC.kinds[kind];

  const { blocks, order } = splitBlocks(text);
  const missing = BLOCKS.filter((b) => !blocks[b]);
  if (missing.length > 0) {
    push("HL-01", `ブロックが欠けている: ${missing.join(", ")}`);
  }
  if (missing.length === 0 && order.join(",") !== BLOCKS.join(",")) {
    push("HL-01", `ブロックの順序が違う（実際 ${order.join(" -> ")}）`);
  }

  const styleLower = (blocks.STYLE || "").toLowerCase();
  const palette = structurePalette(structure);
  if (!palette) {
    push("HL-02", "visual-structure.json に thumbnails.palette がない。STYLE の色を照らす正本が無い");
  } else {
    for (const role of THUMB_PALETTE.requiredRoles) {
      const hex = palette[role];
      if (typeof hex !== "string" || !styleLower.includes(hex.toLowerCase())) {
        push("HL-02", `STYLE に${PALETTE_ROLE_LABELS[role] || role}色 ${hex} の hex 指定がない。X サムネ・note サムネと同じ配色にする（HK-12）`);
      }
    }
    const requiredHexes = THUMB_PALETTE.requiredRoles
      .map((role) => palette[role])
      .filter((hex) => typeof hex === "string")
      .map((hex) => hex.toLowerCase());
    for (const role of THUMB_PALETTE.optionalRoles || []) {
      const hex = palette[role];
      // 必須の色と同じ値の support は、書いてあっても必須の色として書いたものと区別できないので見ない。
      if (typeof hex === "string" && !requiredHexes.includes(hex.toLowerCase()) && lower.includes(hex.toLowerCase())) {
        push("HL-12", `${PALETTE_ROLE_LABELS[role] || role}色 ${hex} を書いている。X投稿に貼る図解サムネイルの色は背景・文字・アクセントの3つだけ（HK-04）`);
      }
    }
  }

  const flatLower = lower.replace(/\s+/g, " ");
  for (const leak of DIAGRAM_LEAK_TERMS) {
    if (flatLower.includes(leak)) {
      push("HL-03", `図解 palette の指定が混入している: "${leak}"。背景は palette.background の単色にする`);
    }
  }

  const negative = (blocks.NEGATIVE || "").toLowerCase();
  if (!HUMAN_TERMS.some((t) => negative.includes(t))) {
    push("HL-04", `NEGATIVE に人物の描画禁止がない（HK-03）。想定語のいずれか: ${HUMAN_TERMS.join(" / ")}`);
  }
  for (const group of NEGATIVE_TERM_GROUPS) {
    if (!group.terms.some((t) => negative.includes(t))) {
      push("HL-05", `NEGATIVE に「${group.id}」の禁止がない（HK-09）。想定語のいずれか: ${group.terms.join(" / ")}`);
    }
  }
  for (const t of OPAQUE_TERMS) {
    if (!negative.includes(t)) {
      push("HL-06", `NEGATIVE に "${t}" の禁止がない（HK-02）。透過背景はダークテーマで全文が消える`);
    }
  }

  const layoutText = (blocks.LAYOUT || "").toLowerCase();
  const margins = hookMarginPercents(layoutText);
  if (!margins.some((n) => n >= HOOK_MARGIN_MIN_PCT)) {
    const written = margins.length > 0 ? `。書いてある値: ${margins.map((n) => `${n}%`).join(" / ")}` : "";
    push("HL-07", `LAYOUT に四辺 ${HOOK_MARGIN_MIN_PCT}% 以上の余白の指示がない（HK-08。build の定型文は 6%）${written}`);
  }
  if (!layoutText.includes("border") && !layoutText.includes("frame")) {
    push("HL-07", "LAYOUT に枠線で囲まない指示がない（HK-08）");
  }
  if (!layoutText.includes(spec.ratio.label.toLowerCase())) {
    push("HL-08", `LAYOUT の canvas 比率が ${spec.ratio.label} でない（HK-01）`);
  }

  const hook = structure && structure.hook;
  if (!hook || typeof hook !== "object" || Array.isArray(hook)) {
    push("HL-09", "visual-structure.json に hook が無い。引用した文字を照らす正本が無い");
  } else {
    const expected = [hook.headline, ...(Array.isArray(hook.cards) ? hook.cards.map((card) => card && card.label) : [])];
    const quoted = extractQuotedHookText(blocks.CONTENT || "", expected);
    if (JSON.stringify(quoted) !== JSON.stringify(expected)) {
      push("HL-09", `引用文が visual-structure.json の hook と一致しない（期待 ${JSON.stringify(expected)} / 実際 ${JSON.stringify(quoted)}）。見出し・札の順に、構造データの文字をそのまま "…" で書く`);
    }
    const layoutName = hook.layout === undefined || hook.layout === null ? HOOK.defaultLayout : hook.layout;
    const layout = Object.prototype.hasOwnProperty.call(HOOK.layouts, layoutName) ? HOOK.layouts[layoutName] : null;
    if (!layout) {
      push("HL-11", `hook.layout が ${Object.keys(HOOK.layouts).join(" / ")} のどれでもない（実際 ${JSON.stringify(hook.layout)}）`);
    } else if (!layoutText.replace(/\s+/g, " ").includes(`exactly ${layout.arrowLimit}`)) {
      // 矢印の本数は LAYOUT の文で決める（NEGATIVE の「no more than」だけでは少ない側を止めない）。
      push("HL-11", `LAYOUT に矢印の本数「exactly ${layout.arrowLimit}」の指示がない（HK-05。layout ${layoutName}）`);
    }
  }

  const emoji = findEmoji(text);
  if (emoji.length > 0) {
    push("HL-10", `絵文字を含む: ${emoji.join(" ")}`);
  }
  for (const word of VISUAL_SPEC.textRules.forbiddenWords) {
    if (text.includes(word)) {
      push("HL-10", `禁止語「${word}」を含む（HK-10）`);
    }
  }

  if (hasJapaneseOutsideQuotes(text)) {
    push("HL-13", "引用符の外に日本語がある（地の文は英語）。HL-04〜HL-08 は英語の語句で照合するため、日本語で書いた指示は検査されない。英語で書き直す");
  }

  return violations;
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.imageDir || !args.structure) {
    console.error(JSON.stringify({ error: "--image-dir <dir> と --structure <visual-structure.json> を指定してください" }));
    process.exit(2);
  }
  if (!fs.existsSync(args.imageDir)) {
    console.error(JSON.stringify({ error: `画像ディレクトリが見つかりません: ${args.imageDir}` }));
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
    console.error(JSON.stringify({ error: `構造データを解析できません: ${err.message}` }));
    process.exit(2);
  }

  const kinds = args.only
    ? String(args.only).split(",").map((s) => s.trim()).filter(Boolean)
    : LINT_KINDS;
  for (const kind of kinds) {
    if (!LINT_KINDS.includes(kind)) {
      console.error(JSON.stringify({ error: `サムネイル種別ではありません: ${kind}（有効: ${LINT_KINDS.join(", ")}）` }));
      process.exit(2);
    }
  }

  const violations = [];
  const checked = [];
  for (const kind of kinds) {
    const promptPath = path.join(path.resolve(args.imageDir), `${kind}.prompt.txt`);
    checked.push(promptPath);
    violations.push(...(HOOK_KINDS.includes(kind) ? lintHook : lintOne)(kind, promptPath, structure));
  }

  // TL-14 は構造データだけを見るので、--only で x-thumb か note-thumb の1枚に絞った実行でも回す。
  // 1枚ずつ作り直す運用でも、もう1枚とコピーがずれたまま進まないようにするため。
  // X投稿に貼る図解サムネイルだけを作り直す回は、その2枚のコピーを使わないので回さない。
  if (kinds.some((kind) => THUMB_KINDS.includes(kind))) {
    violations.push(...lintSameCopy(structure));
  }

  if (kinds.includes("x-thumb") && kinds.includes("note-thumb")) {
    const shared = ["STYLE", "TYPOGRAPHY", "NEGATIVE"];
    const xText = fs.existsSync(path.join(path.resolve(args.imageDir), "x-thumb.prompt.txt"))
      ? fs.readFileSync(path.join(path.resolve(args.imageDir), "x-thumb.prompt.txt"), "utf8") : "";
    const noteText = fs.existsSync(path.join(path.resolve(args.imageDir), "note-thumb.prompt.txt"))
      ? fs.readFileSync(path.join(path.resolve(args.imageDir), "note-thumb.prompt.txt"), "utf8") : "";
    const xBlocks = splitBlocks(xText).blocks;
    const noteBlocks = splitBlocks(noteText).blocks;
    for (const block of shared) {
      if (xBlocks[block] && noteBlocks[block] && xBlocks[block] !== noteBlocks[block]) {
        violations.push({
          kind: "x-thumb,note-thumb",
          rule: "TL-12",
          detail: `${block} は2枚で完全に同一である必要がある`,
        });
      }
    }
  }

  console.log(JSON.stringify({
    ok: violations.length === 0,
    checked,
    violationCount: violations.length,
    violations,
    note: "本検査はプロンプト文の充足だけを見る。描かれた絵が規範どおりかは thumbnail-style-canon.md §5（X投稿に貼る図解サムネイルは x-hook-style-canon.md）に従って目視する",
  }, null, 2));
  process.exit(violations.length === 0 ? 0 : 1);
}

main();
