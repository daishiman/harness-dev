// continuation token (T10)。分けて実行する script の「続きの位置」を、署名付きで利用者へ預ける。
//
// サーバーは途中の状態を持たない (D1 にも KV にも書かない)。token に入れるのは
//   v 版 / u 利用者 / p プラグイン / s script / h 入力の hash / c 続きの位置 / n 次の呼び出しの番号 /
//   e 期限 (epoch 秒) / t ここまでの違反の数
// だけで、入力そのものは入れない (利用者が毎回同じ入力を送り直し、h で同じものか確かめる)。
// 受け取るたびに、署名・期限・利用者・プラグイン・script・入力を確かめ直す。権限の確認と監査は
// handler が毎回の呼び出しで行うので、token は権限の代わりにはならない。
import { sha256Hex, signToken, verifyToken } from "../domain/hmac.ts";
import { CONTINUATION_TTL_SEC, MAX_CALLS, TOKEN_MAX_CHARS } from "./cpu-budget.ts";

const PURPOSE = "continuation";
const VERSION = 1;

export interface ContinuationState {
  cursor: string;
  /** 次の呼び出しの番号 (2..MAX_CALLS)。 */
  call: number;
  /** ここまでの呼び出しで出た違反の数。 */
  total: number;
}

interface Payload {
  v: number;
  u: string;
  p: string;
  s: string;
  h: string;
  c: string;
  n: number;
  e: number;
  t: number;
}

export interface TokenScope {
  userId: string;
  plugin: string;
  script: string;
  /** inputHash() の値。 */
  hash: string;
}

/** 入力の同一性。引数の並びを固定した JSON の sha256 の先頭 32 文字 (128 bit)。 */
export async function inputHash(parts: unknown[]): Promise<string> {
  return (await sha256Hex(JSON.stringify(parts))).slice(0, 32);
}

export type IssueResult = { ok: true; token: string } | { ok: false; reason: "too-long" };

export async function issueContinuation(
  secret: string,
  scope: TokenScope,
  state: ContinuationState,
  nowSec: number,
): Promise<IssueResult> {
  const payload: Payload = {
    v: VERSION,
    u: scope.userId,
    p: scope.plugin,
    s: scope.script,
    h: scope.hash,
    c: state.cursor,
    n: state.call,
    e: nowSec + CONTINUATION_TTL_SEC,
    t: state.total,
  };
  const token = await signToken(secret, PURPOSE, payload);
  return token.length <= TOKEN_MAX_CHARS ? { ok: true, token } : { ok: false, reason: "too-long" };
}

export type VerifyResult =
  | { ok: true; state: ContinuationState }
  | { ok: false; reason: "invalid" | "expired" | "mismatch" };

const isCount = (x: unknown): x is number => typeof x === "number" && Number.isSafeInteger(x) && x >= 0;

export async function verifyContinuation(
  secret: string,
  token: string,
  scope: TokenScope,
  nowSec: number,
): Promise<VerifyResult> {
  if (token.length > TOKEN_MAX_CHARS) return { ok: false, reason: "invalid" };
  const p = await verifyToken<Partial<Payload>>(secret, PURPOSE, token);
  if (
    p === null ||
    typeof p !== "object" ||
    p.v !== VERSION ||
    typeof p.u !== "string" ||
    typeof p.p !== "string" ||
    typeof p.s !== "string" ||
    typeof p.h !== "string" ||
    typeof p.c !== "string" ||
    !isCount(p.n) ||
    !isCount(p.e) ||
    !isCount(p.t) ||
    p.n < 2 ||
    p.n > MAX_CALLS
  ) {
    return { ok: false, reason: "invalid" };
  }
  if (p.e <= nowSec) return { ok: false, reason: "expired" };
  if (p.u !== scope.userId || p.p !== scope.plugin || p.s !== scope.script || p.h !== scope.hash) {
    return { ok: false, reason: "mismatch" };
  }
  return { ok: true, state: { cursor: p.c, call: p.n, total: p.t } };
}
