// 応答の大きさの予算。build (node) と Worker の両方から使うので、ここは純粋な計算だけにする。
//
// Claude Code は MCP の tool の結果が 10,000 tokens を超えると警告し、Codex も大きな結果を切る。
// get_skill と prompts/get は本文といつも読む references をこの予算に収め、
// 収まらない分は get_reference に回す (maxResultSizeChars の宣言は予備の手段)。

export const RESPONSE_MAX_TOKENS = 10_000;
/** 50,000 文字「未満」にする。 */
export const RESPONSE_MAX_CHARS = 49_999;
/** 見出し・案内文に取っておく分。 */
export const RESERVE_TOKENS = 600;
export const RESERVE_CHARS = 3_000;
/** get_reference の1ページ。見出しを足しても応答の予算に収まる大きさ。 */
export const PAGE_TOKENS = RESPONSE_MAX_TOKENS - RESERVE_TOKENS;
export const PAGE_CHARS = RESPONSE_MAX_CHARS - RESERVE_CHARS;
/**
 * slash command の prompt で、引数が本文に足してよい字数の合計。
 * 実行時は引数を「この数 ÷ $ARGUMENTS の数」の字数で切る (commandArgumentsLimit)。$ARGUMENTS が無い本文は、
 * Claude Code と同じく末尾に「ARGUMENTS: <引数>」を 1 回足すので、1 か所として数える。
 * build は、どの command にも「本文 + 予備 + この数」が予算に収まるかを確かめる。字は 1 字 1 token と見て、token の予算にも同じ数を足す。
 */
export const COMMAND_ARGUMENTS_BUDGET = 2_000;

/** $ARGUMENTS が slots か所ある command で、引数を何字まで入れるか (0 か所なら末尾に 1 回足すので、1 か所と同じ)。 */
export function commandArgumentsLimit(slots: number): number {
  return Math.floor(COMMAND_ARGUMENTS_BUDGET / Math.max(1, slots));
}

/**
 * token 数の保守的な見積り。ascii は 4 文字で 1 token、それ以外は 1 文字 (UTF-16 の単位) で 1 token。
 * 日本語は実際には 1 文字 1 token 弱なので、多めに見積もる側に倒している。
 */
export function estimateTokens(text: string): number {
  let ascii = 0;
  let other = 0;
  for (let i = 0; i < text.length; i++) {
    if (text.charCodeAt(i) < 128) ascii++;
    else other++;
  }
  return Math.ceil(ascii / 4) + other;
}

function fits(text: string, maxTokens: number, maxChars: number): boolean {
  return text.length <= maxChars && estimateTokens(text) <= maxTokens;
}

/**
 * 行の境目でページに分け、各ページの開始位置を返す。1 行が大きすぎるときだけ行の途中で切る。
 * 同じ入力からはいつも同じ分け方になる (build で焼き込み、実行時は slice するだけ)。
 */
export function paginate(text: string, maxTokens = PAGE_TOKENS, maxChars = PAGE_CHARS): number[] {
  if (fits(text, maxTokens, maxChars)) return [0];
  const starts: number[] = [0];
  let pageStart = 0;
  let pageTokens = 0;
  let pos = 0;
  while (pos < text.length) {
    const nl = text.indexOf("\n", pos);
    const lineEnd = nl === -1 ? text.length : nl + 1;
    const line = text.slice(pos, lineEnd);
    const lineTokens = estimateTokens(line);
    const pageChars = pos - pageStart;
    if (pageChars + line.length <= maxChars && pageTokens + lineTokens <= maxTokens) {
      pageTokens += lineTokens;
      pos = lineEnd;
      continue;
    }
    if (pageChars > 0) {
      // 今のページを閉じて、この行から次のページを始める。
      pageStart = pos;
      starts.push(pageStart);
      pageTokens = 0;
      continue;
    }
    // 1 行だけでページを超える: 文字単位で切る (非 ascii は 1 文字 1 token なので maxTokens も上限にする)。
    const cut = Math.max(1, Math.min(maxChars, maxTokens));
    pos += cut;
    pageStart = pos;
    if (pos < text.length) starts.push(pageStart);
    pageTokens = 0;
  }
  return starts;
}

export function pageText(text: string, starts: number[], page: number): string {
  const start = starts[page - 1];
  if (start === undefined) throw new RangeError(`page ${page} は範囲外です (全 ${starts.length} ページ)`);
  const end = starts[page] ?? text.length;
  return text.slice(start, end);
}
