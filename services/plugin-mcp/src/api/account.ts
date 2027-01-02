// アカウントの画面 (本人) と、利用者の画面 (管理者が member に) の、本人の情報・パスワード・ログイン・MCP の接続の読み書き。
//
// 出す項目は docs/personal-data.md の 1・2・2a・4 で決めたものだけ:
//   - 本人の情報: メールアドレス・名前・所属 (管理者か本人が入れた users の値)・役割・ログインの方法 (google か password か)。
//     名前と所属の変更は admin.ts の setUserProfile、メールアドレスの変更の申請は email-change.ts。
//   - ログイン (session): id・作成日時・期限・いまの端末か。token・IP アドレス・ブラウザの名前は出さない。
//   - 接続 (OAuth の grant): src/oauth/connections.ts の Connection。
// password のハッシュと token は、どの応答にも出さない (account の表から読むのは providerId と「password があるか」だけ)。
// 監査ログには内部の番号とプラグインだけを残す (grant の id・アプリの名前・パスワードの値は残さない)。
//   - 本人の操作は event='account'、管理者が member にした操作は event='admin'。
//   - method は password.change・session.revoke・connection.list・connection.revoke。
import { APIError } from "better-auth/api";
import { createAuth } from "../auth/auth.ts";
import { PASSWORD_MAX } from "../auth/password-policy.ts";
import type { AppEnv } from "../env.ts";
import { type Connection, type ConnectionList, listConnections, revokeConnection } from "../oauth/connections.ts";
import { AUDIT_COLS, AUTH_USER_IDS, type Actor, ApiError, requireMember } from "./admin.ts";

/** 一覧に出すログインの数の上限 (7 日で切れるので、ふつうは数個)。 */
export const SESSIONS_MAX = 50;

export interface SessionRow {
  id: string;
  /** ログインした日時 (ms)。 */
  createdAt: number;
  /** 切れる日時 (ms)。 */
  expiresAt: number;
  /** いま画面を開いている、このログインか。 */
  current: boolean;
}

/** Better Auth の date の列を ms にする (D1 には ISO の文字列か数で入る)。読めないものは null。 */
export function dateMs(v: unknown): number | null {
  if (typeof v === "number" && Number.isFinite(v)) return v < 1e12 ? v * 1000 : v;
  if (typeof v === "string" && v !== "") {
    if (/^\d+$/.test(v)) return dateMs(Number(v));
    const t = Date.parse(v);
    return Number.isNaN(t) ? null : t;
  }
  return null;
}

type Who = { event: "account" | "admin"; userId: string; a: Actor };

/** 監査の 1 行 (allowed=1)。plugin は slug で受け、plugins の表から id を引く (無ければ NULL)。 */
function auditStmt(db: D1Database, w: Who, method: string, plugin: string | null): D1PreparedStatement {
  return db
    .prepare(`${AUDIT_COLS} VALUES (?1, ?2, ?3, (SELECT id FROM plugins WHERE slug = ?4), ?5, 1, NULL, ?6, ?7)`)
    .bind(w.a.at, w.event, w.userId, plugin, method, w.a.corr, w.a.actor);
}

// --- 本人の情報 ----------------------------------------------------------------------------------

/** ログインの方法。Better Auth の account の providerId から決める (credential は password を持つときだけ password)。 */
export type LoginMethod = "google" | "password";

/** 本人の情報 (アカウントの画面)。名前と所属は管理者か本人が入れた値で、まだ誰も入れていなければ null (未登録)。 */
export interface Profile {
  /** 許可リストの鍵 (管理者が入れたもの。小文字にそろえてある)。 */
  email: string;
  name: string | null;
  org: string | null;
  role: "admin" | "member";
  /** google・password の順。どちらも無ければ空。 */
  logins: LoginMethod[];
}

/** account の表から読むのは providerId と「password があるか」だけ (ハッシュと token は読まない)。 */
function loginsStmt(db: D1Database, authUserId: string): D1PreparedStatement {
  return db
    .prepare('SELECT providerId, password IS NOT NULL AS hasPassword FROM "account" WHERE userId = ?1')
    .bind(authUserId);
}

function toLogins(rows: readonly { providerId: string; hasPassword: number }[]): LoginMethod[] {
  const has = new Set<LoginMethod>();
  for (const r of rows) {
    if (r.providerId === "google") has.add("google");
    else if (r.providerId === "credential" && r.hasPassword === 1) has.add("password");
  }
  return (["google", "password"] as const).filter((m) => has.has(m));
}

export async function loginMethodsOf(db: D1Database, authUserId: string): Promise<LoginMethod[]> {
  const r = await loginsStmt(db, authUserId).all<{ providerId: string; hasPassword: number }>();
  return toLogins(r.results);
}

/** 本人の情報を 1 回の往復 (batch) で読む。 */
export async function profileOf(
  db: D1Database,
  v: { appUserId: string; authUserId: string; role: "admin" | "member" },
): Promise<Profile> {
  const [u, l] = await db.batch([
    db.prepare("SELECT email, name, org FROM users WHERE id = ?1").bind(v.appUserId),
    loginsStmt(db, v.authUserId),
  ]);
  const row = u!.results[0] as { email: string; name: string | null; org: string | null } | undefined;
  // viewer は users の行から作るので、行は在る。読み込みの間に削除されたときは、ログインしていない扱いと同じにする
  if (!row) throw new ApiError(404, "not_found");
  return {
    email: row.email,
    name: row.name,
    org: row.org,
    role: v.role,
    logins: toLogins(l!.results as { providerId: string; hasPassword: number }[]),
  };
}

// --- パスワード ----------------------------------------------------------------------------------

/** Better Auth の誤りの code と、画面が欄ごとに出す自前の code の対応。ここに無い誤りは、そのまま投げる (500)。 */
export const PASSWORD_FAILURES: Readonly<Record<string, { status: 400 | 409; code: string }>> = {
  INVALID_PASSWORD: { status: 400, code: "wrong_password" },
  PASSWORD_TOO_SHORT: { status: 400, code: "password_too_short" },
  PASSWORD_TOO_LONG: { status: 400, code: "password_too_long" },
  // password を持たない人 (Google でログインしている人)
  CREDENTIAL_ACCOUNT_NOT_FOUND: { status: 409, code: "no_password" },
};

/**
 * 本人のパスワードを変える。呼べるのは確認コードを通った session だけ (経路の signedIn が確かめる)。
 *   - 今のパスワードの照合・長さの検査・ハッシュは Better Auth の changePassword に任せる
 *     (HTTP の /api/auth/change-password は src/auth/routes.ts の一覧に入れていないので 404。server の中の auth.api は通る)。
 *   - いまの端末のログインは残し、mfa の印もそのまま。ほかの端末のログインは終わらせる。
 *     Better Auth の revokeOtherSessions は使わない (session を作り直すので、mfa の印が落ちる)。
 *   - MCP の接続 (KV の grant) は切らない。使えるかどうかは毎回 D1 で決まり、パスワードとは関わらない。
 * Better Auth の更新は自前の batch に入れられないので、監査は「変わった後に書く」順にする。値は残さない。
 */
export async function changePassword(
  env: AppEnv,
  headers: Headers,
  viewer: { authUserId: string; appUserId: string; sessionId: string },
  body: { currentPassword: string; newPassword: string },
  a: Actor,
): Promise<{ changed: true; ended: number }> {
  // 空のものと、決まりより長いものは、今のパスワードと一致しえない。ハッシュの計算 (CPU) を使わずに断る
  const cur = body.currentPassword.length;
  if (cur === 0 || cur > PASSWORD_MAX) throw new ApiError(400, "wrong_password");
  try {
    await createAuth(env).api.changePassword({
      body: { currentPassword: body.currentPassword, newPassword: body.newPassword },
      headers,
    });
  } catch (e) {
    const f = e instanceof APIError ? PASSWORD_FAILURES[String(e.body?.code ?? "")] : undefined;
    if (f) throw new ApiError(f.status, f.code);
    throw e;
  }
  const db = env.DB;
  const res = await db.batch([
    auditStmt(db, { event: "account", userId: viewer.appUserId, a }, "password.change", null),
    db
      .prepare('DELETE FROM "session" WHERE userId = ?1 AND id != ?2 RETURNING id')
      .bind(viewer.authUserId, viewer.sessionId),
  ]);
  return { changed: true, ended: res[1]!.results.length };
}

// --- ログイン (session) ------------------------------------------------------------------------

/** 本人のログインの一覧。切れたものは出さない (Better Auth は読んだときにしか消さないので、表には残っている)。 */
export async function listSessions(
  db: D1Database,
  authUserId: string,
  currentId: string,
  now = Date.now(),
): Promise<SessionRow[]> {
  const res = await db
    .prepare(`SELECT id, createdAt, expiresAt FROM "session" WHERE userId = ?1 LIMIT ${SESSIONS_MAX}`)
    .bind(authUserId)
    .all<{ id: string; createdAt: unknown; expiresAt: unknown }>();
  const rows: SessionRow[] = [];
  for (const r of res.results) {
    const createdAt = dateMs(r.createdAt);
    const expiresAt = dateMs(r.expiresAt);
    if (createdAt === null || expiresAt === null || expiresAt <= now) continue;
    rows.push({ id: r.id, createdAt, expiresAt, current: r.id === currentId });
  }
  return rows.sort((x, y) => Number(y.current) - Number(x.current) || y.createdAt - x.createdAt);
}

/**
 * 本人の、ほかの端末のログインを 1 つ終わらせる。いまのログインはここでは消さない (ログアウトを使う)。
 * 監査の行は、消す行が在るときだけ、消す文より先に同じ batch で書く (admin.ts の不変条件 2)。
 */
export async function revokeSession(
  db: D1Database,
  viewer: { authUserId: string; appUserId: string; sessionId: string },
  sessionId: string,
  a: Actor,
): Promise<void> {
  if (sessionId === viewer.sessionId) throw new ApiError(409, "current_session");
  const w: Who = { event: "account", userId: viewer.appUserId, a };
  const res = await db.batch([
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?3, 'account', ?4, NULL, 'session.revoke', 1, NULL, ?5, ?6
         WHERE EXISTS (SELECT 1 FROM "session" WHERE id = ?1 AND userId = ?2)`,
      )
      .bind(sessionId, viewer.authUserId, w.a.at, w.userId, w.a.corr, w.a.actor),
    db.prepare('DELETE FROM "session" WHERE id = ?1 AND userId = ?2 RETURNING id').bind(sessionId, viewer.authUserId),
  ]);
  if (res[1]!.results.length === 0) throw new ApiError(404, "not_found");
}

/**
 * 管理者が member のログインを全部終わらせる (端末を失くした・共用の端末に残した、などのとき)。
 * 停止と違い、許可リストの状態は変えない。MCP の接続も切らない (切るときは接続の一覧から)。
 */
export async function endUserSessions(db: D1Database, userId: string, a: Actor): Promise<{ ended: number }> {
  await requireMember(db, userId);
  const res = await db.batch([
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?2, 'admin', ?1, NULL, 'session.revoke', 1, NULL, ?3, ?4
         WHERE EXISTS (SELECT 1 FROM "session" WHERE userId IN (${AUTH_USER_IDS}))`,
      )
      .bind(userId, a.at, a.corr, a.actor),
    db.prepare(`DELETE FROM "session" WHERE userId IN (${AUTH_USER_IDS}) RETURNING id`).bind(userId),
  ]);
  return { ended: res[1]!.results.length };
}

// --- MCP の接続 (OAuth の grant) ---------------------------------------------------------------

/** 接続の一覧を返し、見たことを監査に残す。userId は users.id。 */
export async function connectionsOf(env: AppEnv, w: Who): Promise<ConnectionList> {
  const list = await listConnections(env, w.userId);
  await auditStmt(env.DB, w, "connection.list", null).run();
  return list;
}

/**
 * 1 つの接続を切り、切ったことを監査に残す。KV は D1 の batch に入れられないので、
 * 「切れたあとに監査を書く」順にする (監査を先に書くと、KV で失敗したときに切れていない接続が記録に残る)。
 */
export async function revokeConnectionOf(env: AppEnv, w: Who, grantId: string): Promise<void> {
  const r = await revokeConnection(env, w.userId, grantId);
  if (!r) throw new ApiError(404, "not_found");
  await auditStmt(env.DB, w, "connection.revoke", r.plugin).run();
}

/** 管理者が member の接続を見る・切る。対象が member でなければ 404・409 (admin.ts の requireMember)。 */
export async function memberConnections(env: AppEnv, userId: string, a: Actor): Promise<ConnectionList> {
  await requireMember(env.DB, userId);
  return connectionsOf(env, { event: "admin", userId, a });
}

export async function revokeMemberConnection(env: AppEnv, userId: string, grantId: string, a: Actor): Promise<void> {
  await requireMember(env.DB, userId);
  await revokeConnectionOf(env, { event: "admin", userId, a }, grantId);
}

export type { Connection, ConnectionList, Who };
