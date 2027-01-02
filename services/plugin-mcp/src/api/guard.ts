// 管理 API の入口の検査 (T07)。順番: 応答の header → 本文の大きさ → CSRF → 利用者 → 管理者。
import { createMiddleware } from "hono/factory";
import type { z } from "zod";
import { type Viewer, getViewer } from "../auth/auth.ts";
import { type AppEnv, originOf } from "../env.ts";
import { ApiError } from "./admin.ts";

export type ApiEnv = { Bindings: AppEnv; Variables: { viewer: Viewer } };

export const MAX_BODY_BYTES = 256 * 1024;

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

/** 管理 API の応答は利用者ごとの内容なので、どこにも cache させない。 */
export const noStore = createMiddleware<ApiEnv>(async (c, next) => {
  await next();
  c.header("Cache-Control", "no-store");
  c.header("X-Content-Type-Options", "nosniff");
});

/**
 * 状態を変える要求は、Origin が自分の origin で、かつ本文が JSON のときだけ通す。
 * 別の site の form は application/json を送れず、fetch で送ると preflight で止まる (CORS は開けていない)。
 * /api/auth/* は Better Auth が trustedOrigins で同じ検査をするので、ここでは見ない。
 */
export const csrf = createMiddleware<ApiEnv>(async (c, next) => {
  if (SAFE_METHODS.has(c.req.method) || c.req.path.startsWith("/api/auth/")) return next();
  const origin = c.req.header("Origin");
  const type = (c.req.header("Content-Type") ?? "").toLowerCase();
  if (origin !== originOf(c.env) || !type.startsWith("application/json")) {
    return c.json({ error: "csrf" }, 403);
  }
  return next();
});

/** ログイン済みで、この session で TOTP を通った人だけ。 */
export const signedIn = createMiddleware<ApiEnv>(async (c, next) => {
  const viewer = await getViewer(c.env, c.req.raw.headers);
  if (!viewer) return c.json({ error: "unauthenticated" }, 401);
  if (!viewer.mfa) return c.json({ error: "mfa_required" }, 401);
  c.set("viewer", viewer);
  return next();
});

/** signedIn の後に置く。管理者 (wrangler で D1 に書いた 1 人) だけ。 */
export const adminOnly = createMiddleware<ApiEnv>(async (c, next) => {
  if (c.get("viewer").role !== "admin") return c.json({ error: "forbidden" }, 403);
  return next();
});

/** JSON の本文を読み、schema で確かめる。合わなければ 400。 */
export async function readBody<T>(req: Request, schema: z.ZodType<T>): Promise<T> {
  let raw: unknown;
  try {
    raw = await req.json();
  } catch {
    throw new ApiError(400, "invalid_json");
  }
  const r = schema.safeParse(raw);
  if (!r.success) throw new ApiError(400, "invalid_input", r.error.issues.map((i) => i.path.join(".")));
  return r.data;
}

/** query を schema で確かめる。合わなければ 400。 */
export function readQuery<T>(query: Record<string, string>, schema: z.ZodType<T>): T {
  const r = schema.safeParse(query);
  if (!r.success) throw new ApiError(400, "invalid_query", r.error.issues.map((i) => i.path.join(".")));
  return r.data;
}
