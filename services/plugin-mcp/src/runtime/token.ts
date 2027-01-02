// runtime pack の download に使う、短い期限の token。prepare_runtime (src/mcp/server.ts) が出し、
// /_runtime/ の route (src/runtime/route.ts) が確かめる。形は hmac.ts の signToken と同じ。
//
// - 1 つの token で落とせるのは 1 つの pack (slug と sha256 の組) だけ。別の版・別のプラグインには使えない。
// - 利用者の id を含めるので、route は download のたびに D1 でその人の権限を確かめ、監査に残せる。
// - pack の中身は公開 repository と同じ。token は秘密を守るためではなく、権限の確認と監査のためにある。
import { signToken, verifyToken } from "../domain/hmac.ts";

export const RUNTIME_PURPOSE = "runtime";
/**
 * token の期限。prepare_runtime の応答から、手元で curl を実行するまでの時間に足りる長さ。
 * 文に書いた「10 分」(PREP_TEXT.revokeConnection・TOOL_TEXT.prepare_runtime) は、test/mcp/prep-text.test.ts がこの値と照らす。
 */
export const RUNTIME_TOKEN_TTL_MS = 10 * 60 * 1000;
/** これより長い token は読まずに断る (署名の検査の前に、無駄な計算をしない)。 */
export const RUNTIME_TOKEN_MAX_CHARS = 1_024;

export interface RuntimeTokenPayload {
  /** プラグインの slug。 */
  s: string;
  /** pack の sha256 (hex)。 */
  h: string;
  /** users.id。 */
  u: string;
  /** 期限 (ms)。 */
  e: number;
}

export async function issueRuntimeToken(
  secret: string,
  input: { slug: string; sha256: string; userId: string; nowMs: number },
): Promise<{ token: string; expiresAt: number }> {
  const expiresAt = input.nowMs + RUNTIME_TOKEN_TTL_MS;
  const payload: RuntimeTokenPayload = { s: input.slug, h: input.sha256, u: input.userId, e: expiresAt };
  return { token: await signToken(secret, RUNTIME_PURPOSE, payload), expiresAt };
}

/** 署名と形が合えば payload を返す。期限と、path との一致は呼び出し側で確かめる。 */
export async function readRuntimeToken(secret: string, token: string): Promise<RuntimeTokenPayload | null> {
  if (token.length === 0 || token.length > RUNTIME_TOKEN_MAX_CHARS) return null;
  const p = await verifyToken<Partial<RuntimeTokenPayload>>(secret, RUNTIME_PURPOSE, token);
  if (!p || typeof p !== "object") return null;
  if (typeof p.s !== "string" || typeof p.h !== "string" || typeof p.u !== "string") return null;
  if (typeof p.e !== "number" || !Number.isFinite(p.e)) return null;
  return { s: p.s, h: p.h, u: p.u, e: p.e };
}
