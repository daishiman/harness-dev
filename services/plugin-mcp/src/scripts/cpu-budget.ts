// run_script の CPU と出力の予算 (T10)。Worker の中では時計が進まないので、時間ではなく「歩」で数える。
//
// 1 呼び出しの CPU は Free の上限 10ms に対して 8ms を予算にする (残り 2ms は揺れへの備え)。
//   予算 8ms = 固定費 (MCP の受付・D1 の 1 文・応答の組み立て) + 入力の解析 + 検証の歩
// STEP_MS と PARSE_MS_PER_CHAR は scripts/measure-fixed-cost.ts で V8 の実測に 3 倍の余裕を見た値。
// FIXED_MS は deploy 後に `wrangler tail --format json` の cpuTime で確かめて直す (README 参照)。
import { RESERVE_CHARS, RESERVE_TOKENS, RESPONSE_MAX_CHARS, RESPONSE_MAX_TOKENS } from "../mcp/budget.ts";
import { MESSAGE_DISPLAY_MAX_CHARS } from "./validate-json-schema-subset.ts";

export const CALL_BUDGET_MS = 8;
export const FIXED_MS = 2;
/** 検証 1 歩の時間 (実測 185〜661ns の最大 × 3)。 */
export const STEP_MS = 0.002;
/** 入力 1 文字の解析の時間 (実測 7.3〜14.6ns の最大 × 3)。解析は毎回の呼び出しでやり直す。 */
export const PARSE_MS_PER_CHAR = 0.000044;
/** 1 呼び出しで最低これだけ進めないなら、分けても終わらないので最初から断る。 */
export const MIN_STEPS = 64;
/** 1 回目を含めた呼び出しの上限 (backend.md の k ≤ 3)。 */
export const MAX_CALLS = 3;
/** continuation token の上限 (この長さを超える token は発行しない)。 */
export const TOKEN_MAX_CHARS = 512;
/** continuation の有効期間。 */
export const CONTINUATION_TTL_SEC = 15 * 60;

/**
 * 1 単位の検証が出しうる違反の大きさ。gate は単位の頭でしか止まらないので、上限の判定のあとに
 * この分まではみ出しうる (entryChecks が 1 単位で出す違反は最大 6 件)。
 */
const MAX_EMITS_PER_UNIT = 6;
const LINE_MAX = MESSAGE_DISPLAY_MAX_CHARS + 10;
const OVERSHOOT = MAX_EMITS_PER_UNIT * LINE_MAX;

/** 違反の一覧に使える出力の大きさ。見出し・要約・token の分 (RESERVE) とはみ出しの分を引く。 */
export const OUTPUT_MAX_TOKENS = RESPONSE_MAX_TOKENS - RESERVE_TOKENS - OVERSHOOT;
export const OUTPUT_MAX_CHARS = RESPONSE_MAX_CHARS - RESERVE_CHARS - OVERSHOOT;

/** 入力の大きさから、この呼び出しで使える歩を求める。MIN_STEPS 未満なら null (大きすぎる)。 */
export function stepsBudget(inputChars: number): number | null {
  const steps = Math.floor((CALL_BUDGET_MS - FIXED_MS - inputChars * PARSE_MS_PER_CHAR) / STEP_MS);
  return steps >= MIN_STEPS ? steps : null;
}

/** stepsBudget が null にならない入力の大きさの上限 (説明文と引数の上限に使う)。 */
export const MAX_INPUT_CHARS = Math.floor((CALL_BUDGET_MS - FIXED_MS - MIN_STEPS * STEP_MS) / PARSE_MS_PER_CHAR);
