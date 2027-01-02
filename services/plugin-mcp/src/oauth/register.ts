// /register (client の動的な登録、RFC 7591) の入口 (T01)。
//
// /register は認証なしで呼べ、成功 1 回で KV へ 1 回書く。Free の KV の書込みは 1,000 回/日なので、
// 放っておくと約 1,000 回の登録で、その日の OAuth (承認・token の発行と更新) が止まる。
// 利用者ごとの制限 (MCP_RATE_LIMITER) は登録の前には使えず、IP ごとの分単位の制限では 1 日の量を守れない。
// そこで D1 の日ごとの回数 (counters) で、試行を 1 日 REGISTER_DAILY_CAP 回までにする。
// 正しい使い方では、登録は「Claude Code / Codex をプラグインの MCP につなぐとき 1 回」だけなので、
// 上限に届くのは濫用されたときだけ。
//
// 成功・失敗のどちらも監査ログに 1 行書く (event='register')。Cron はこの行で KV の書込みを見積もる。
import type { OAuthAuthorizationServer } from "@cloudflare/workers-oauth-provider";
import { REGISTER_DAILY_CAP, addDays, dayStartMs, utcDay } from "../cron/limits.ts";
import type { AppEnv } from "../env.ts";

export { REGISTER_DAILY_CAP };
export const REGISTER_COUNTER = "register";

/**
 * その日の枠を 1 つ取る。取れたら true。上限に達していれば false (行は変えず、D1 の書込みも生まない)。
 * 読んでから書くと、同時の呼び出しで上限を超えるので、1 文の upsert で数える。
 */
export async function takeRegisterSlot(db: D1Database, now: number, cap: number = REGISTER_DAILY_CAP): Promise<boolean> {
  const row = await db
    .prepare(
      `INSERT INTO counters (day, name, n) VALUES (?1, ?2, 1)
       ON CONFLICT (day, name) DO UPDATE SET n = n + 1 WHERE n < ?3
       RETURNING n`,
    )
    .bind(utcDay(now), REGISTER_COUNTER, cap)
    .first<{ n: number }>();
  return row !== null;
}

/** 次の 00:00 UTC (D1 の日ごとの回数が新しい日になる時刻) までの秒数。 */
export function secondsUntilNextUtcDay(now: number): number {
  const next = dayStartMs(addDays(utcDay(now), 1));
  return Math.max(1, Math.ceil((next - now) / 1000));
}

function errorOf(e: unknown): string {
  return e instanceof Error ? e.message : String(e);
}

/**
 * OAuth の形の error 応答。ブラウザの client (MCP Inspector など) が読めるように、
 * workers-oauth-provider と同じく Origin を映した CORS の header を付け、Retry-After を見せる。
 */
function oauthError(request: Request, status: number, description: string, retryAfter?: number): Response {
  const headers = new Headers({ "Content-Type": "application/json", "Cache-Control": "no-store" });
  if (retryAfter !== undefined) headers.set("Retry-After", String(retryAfter));
  const origin = request.headers.get("Origin");
  if (origin) {
    headers.set("Access-Control-Allow-Origin", origin);
    headers.set("Access-Control-Expose-Headers", "Retry-After");
    headers.set("Vary", "Origin");
  }
  return new Response(JSON.stringify({ error: "temporarily_unavailable", error_description: description }), {
    status,
    headers,
  });
}

export async function handleRegister(
  request: Request,
  env: AppEnv,
  ctx: ExecutionContext,
  as: OAuthAuthorizationServer<AppEnv>,
): Promise<Response> {
  // OPTIONS (preflight) と POST 以外 (405) は KV に書かないので、数えずに渡す。
  if (request.method !== "POST") return as.fetch(request, env, ctx);

  const now = Date.now();
  let ok: boolean;
  try {
    ok = await takeRegisterSlot(env.DB, now);
  } catch (e) {
    // 数えられないときは登録しない (fail closed)。D1 が使えなければ、どのみち認可も通らない。
    console.error("register: counter failed", errorOf(e));
    return oauthError(request, 503, "一時的に登録できません。少し待ってからやり直してください。");
  }
  if (!ok) {
    return oauthError(
      request,
      429,
      "本日の client の登録の上限に達しました。日付が変わってから (00:00 UTC 以降に) やり直してください。",
      secondsUntilNextUtcDay(now),
    );
  }

  const res = await as.fetch(request, env, ctx);
  const allowed = res.status === 201;
  try {
    await env.DB.prepare(
      "INSERT INTO audit_log (at, event, user_id, plugin_id, method, allowed, reason) VALUES (?1, 'register', NULL, NULL, 'register', ?2, ?3)",
    )
      .bind(now, allowed ? 1 : 0, allowed ? null : "rejected")
      .run();
  } catch (e) {
    // 監査に書けなくても、登録そのものは済んでいるので止めない (message だけを残す。本文や client の値は出さない)。
    console.error("register: audit failed", errorOf(e));
  }
  return res;
}
