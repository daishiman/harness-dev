// 応答の文に使う小さな部品の正本。compose.ts・local.ts・server.ts は、ここの関数を使う (同じ処理を写さない)。

/**
 * 空白 (改行を含む) を 1 つの空白にまとめ、max 個の code point に収める。超えたら末尾を「…」にする。
 * 説明・path・名前の一覧など、1 行に入れる値に使う。改行を残したい本文には使わない。
 */
export function clip(s: string, max: number): string {
  const cps = [...s.replace(/\s+/g, " ").trim()];
  return cps.length <= max ? cps.join("") : `${cps.slice(0, Math.max(0, max - 1)).join("")}…`;
}

/** UTF-16 の長さが max 以下になるところまでを、code point の境目で残す。 */
export function clipChars(s: string, max: number): { text: string; clipped: boolean } {
  if (s.length <= max) return { text: s, clipped: false };
  let out = "";
  for (const cp of s) {
    if (out.length + cp.length > max) break;
    out += cp;
  }
  return { text: out, clipped: true };
}

/** sh の単一引用符で囲む ( ' は '\'' にする)。 */
export function shQuote(value: string): string {
  return `'${value.replace(/'/g, "'\\''")}'`;
}
