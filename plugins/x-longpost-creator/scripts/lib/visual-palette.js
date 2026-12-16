/**
 * visual-palette.js - サムネイルの投稿ごとの配色（thumbnails.palette）を扱う共有部品
 *
 * サムネイルの配色は投稿ごとに visual-structure.json の thumbnails.palette で選ぶ
 * （2026-12-16 に固定の4色から切り替えた）。どの色を選んでよいかの規則は
 * visual-spec.json の palettes.thumbnail が持ち、ここはその規則を当てる計算だけを持つ。
 * 使うのは2か所で、使う関数は別である。build-visual-prompts.js は validateThumbnailPalette で
 * TP-C08/TP-C09（役割・コントラスト）を検査し、lint-thumbnail-prompt.js は paletteEntries と
 * structurePalette で TL-02 のための色の一覧を取り出すだけで、コントラストは判定しない。
 * 色の規則の読み方をこの部品1か所に置く。generate-images-codex.js はこの部品を読まず、
 * build が検査して meta.json に書いた meta.palette を起動指示文へ写すだけである。
 */

const HEX_RE = /^#[0-9A-Fa-f]{6}$/;

function parseHex(hex) {
  if (typeof hex !== "string" || !HEX_RE.test(hex)) return null;
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
}

// WCAG 2.x の相対輝度とコントラスト比。
function relativeLuminance(rgb) {
  const [r, g, b] = rgb.map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrastRatio(hexA, hexB) {
  const a = parseHex(hexA);
  const b = parseHex(hexB);
  if (!a || !b) return null;
  const la = relativeLuminance(a);
  const lb = relativeLuminance(b);
  const [hi, lo] = la >= lb ? [la, lb] : [lb, la];
  return (hi + 0.05) / (lo + 0.05);
}

/** palette に書かれた role → hex を、spec の役割順（必須 → 任意）で返す。 */
function paletteEntries(palette, paletteSpec) {
  if (!palette || typeof palette !== "object") return [];
  const roles = [...(paletteSpec.requiredRoles || []), ...(paletteSpec.optionalRoles || [])];
  return roles
    .filter((role) => palette[role] !== undefined && palette[role] !== null)
    .map((role) => ({ role, hex: palette[role] }));
}

/**
 * thumbnails.palette を検査する。
 *   TP-C08  必須の役割（background / text / accent）がそろい、全色が #RRGGBB。未知の役割を置かない
 *   TP-C08  background は純白にしない（全チャンネルが backgroundMaxChannel を超えない）
 *   TP-C09  text と accent は background に対して minContrast 以上のコントラスト比を持つ
 * @returns {{field: string, rule: string, detail: string}[]}
 */
function validateThumbnailPalette(palette, paletteSpec, at = "thumbnails.palette") {
  const violations = [];
  const push = (field, rule, detail) => violations.push({ field, rule, detail });
  if (!palette || typeof palette !== "object" || Array.isArray(palette)) {
    push(at, "TP-C08", "サムネイルの配色 {background, text, accent} が必要（投稿ごとに選ぶ）");
    return violations;
  }
  const required = paletteSpec.requiredRoles || [];
  const optional = paletteSpec.optionalRoles || [];
  for (const role of required) {
    if (palette[role] === undefined || palette[role] === null) {
      push(`${at}.${role}`, "TP-C08", `${role} の色が必要`);
    }
  }
  for (const [role, value] of Object.entries(palette)) {
    if (!required.includes(role) && !optional.includes(role)) {
      push(`${at}.${role}`, "TP-C08", `未知の役割（有効: ${[...required, ...optional].join(", ")}）`);
      continue;
    }
    if (value === null && optional.includes(role)) continue;
    if (!parseHex(value)) {
      push(`${at}.${role}`, "TP-C08", `#RRGGBB の hex で書く（実際 ${JSON.stringify(value)}）`);
    }
  }
  const bg = parseHex(palette.background);
  if (bg && bg.every((v) => v > paletteSpec.backgroundMaxChannel)) {
    push(`${at}.background`, "TP-C08", `背景が純白に寄りすぎている（${palette.background}）。貼り先の白い UI と地続きになり画像の輪郭が消える`);
  }
  for (const [role, min] of Object.entries(paletteSpec.minContrast || {})) {
    if (!parseHex(palette[role]) || !bg) continue;
    const ratio = contrastRatio(palette[role], palette.background);
    if (ratio < min) {
      push(`${at}.${role}`, "TP-C09", `背景とのコントラスト比 ${ratio.toFixed(2)} が ${min} 未満。遠目で ${role} が背景に溶ける`);
    }
  }
  return violations;
}

/** 構造データから palette を読む。無ければ null。 */
function structurePalette(structure) {
  if (!structure || typeof structure !== "object") return null;
  const thumbs = structure.thumbnails;
  if (!thumbs || typeof thumbs !== "object") return null;
  const palette = thumbs.palette;
  return palette && typeof palette === "object" && !Array.isArray(palette) ? palette : null;
}

module.exports = {
  HEX_RE,
  parseHex,
  contrastRatio,
  paletteEntries,
  validateThumbnailPalette,
  structurePalette,
};
