// Better Auth の instance と、管理 UI・consent 画面が使う「いま誰か」の判定 (T07)。
import { betterAuth } from "better-auth";
import { getSessionCookie } from "better-auth/cookies";
import { type AppEnv, originOf, passwordLoginAllowed } from "../env.ts";
import { authOptions } from "./options.ts";

/** ログインを許す人か (許可リストにあり、停止されていない)。email の UNIQUE 索引で引く (test/db/query-plan.test.ts)。 */
export const ALLOWLIST_SQL = "SELECT 1 AS ok FROM users WHERE email = lower(?1) AND status = 'active'";
/** session の email から、アプリの利用者を読む。要求ごとに流れるので、同じく email の索引で引く。 */
export const VIEWER_SQL = "SELECT id, role, status FROM users WHERE email = lower(?1)";

function build(env: AppEnv) {
  const google =
    env.GOOGLE_CLIENT_ID && env.GOOGLE_CLIENT_SECRET
      ? { clientId: env.GOOGLE_CLIENT_ID, clientSecret: env.GOOGLE_CLIENT_SECRET }
      : undefined;
  return betterAuth(
    authOptions({
      database: env.DB,
      secret: env.BETTER_AUTH_SECRET,
      baseURL: originOf(env),
      allowPassword: passwordLoginAllowed(env),
      google,
      isAllowed: async (email) =>
        (await env.DB.prepare(ALLOWLIST_SQL)
          .bind(email)
          .first()) !== null,
      markMfa: async (token, at) => {
        await env.DB.prepare('UPDATE "session" SET mfaVerifiedAt = ?1 WHERE token = ?2').bind(at, token).run();
      },
    }),
  );
}

export type Auth = ReturnType<typeof build>;

// instance は binding だけを閉じ込めるので、同じ env の間は使い回す (初期化の CPU を毎回払わない)。
const cache = new WeakMap<AppEnv, Auth>();

export function createAuth(env: AppEnv): Auth {
  let auth = cache.get(env);
  if (!auth) {
    auth = build(env);
    cache.set(env, auth);
  }
  return auth;
}

export interface Viewer {
  /** Better Auth の user.id */
  authUserId: string;
  email: string;
  /** users.id (アプリの内部 ID) */
  appUserId: string;
  role: "admin" | "member";
  /** この session で TOTP を通ったか */
  mfa: boolean;
  twoFactorEnabled: boolean;
  /** いまの session の id (Better Auth の session.id)。アカウントの画面で「この端末」を見分けるのに使う。token ではない。 */
  sessionId: string;
}

/**
 * session を D1 から読み、許可リスト (users) で active な人だけを返す。
 * session があっても、許可リストから外された・停止された人は null (ログインしていない扱い)。
 */
export async function getViewer(env: AppEnv, headers: Headers): Promise<Viewer | null> {
  // session cookie の無い要求 (ログイン前の画面・初めての /authorize) は、Better Auth を組み立てずに null にする。
  // 組み立てと最初の getSession は isolate ごとに数十 ms の CPU を使い、Free の上限 (10 ms) を超えるため。
  // ここは cookie の有無を見るだけで、本物かどうかは getSession が確かめる。cookie の名前と https の
  // __Secure- 接頭辞は Better Auth 自身の関数に任せる (名前を自前で書かない)。
  if (!getSessionCookie(headers)) return null;
  const s = await createAuth(env).api.getSession({ headers });
  if (!s) return null;
  const row = await env.DB.prepare(VIEWER_SQL)
    .bind(s.user.email)
    .first<{ id: string; role: string; status: string }>();
  if (!row || row.status !== "active") return null;
  const mfaAt = (s.session as { mfaVerifiedAt?: unknown }).mfaVerifiedAt;
  return {
    authUserId: s.user.id,
    email: s.user.email,
    appUserId: row.id,
    role: row.role === "admin" ? "admin" : "member",
    mfa: typeof mfaAt === "number" && mfaAt > 0,
    twoFactorEnabled: (s.user as { twoFactorEnabled?: unknown }).twoFactorEnabled === true,
    sessionId: s.session.id,
  };
}
