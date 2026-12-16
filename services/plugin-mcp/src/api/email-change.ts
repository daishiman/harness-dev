// メールアドレスの変更の申請 (本人) と、その承認・却下 (管理者)。扱う範囲は docs/personal-data.md の 1b が正本。
//
// メールアドレスは許可リストの鍵なので、本人だけでは変えられない。本人が申請し、管理者が承認すると変わる。
// admin.ts の不変条件 (batch 1 回・監査は変わる分だけを先に・監査にアドレスを書かない) をここでも守る。
//   - 本人の操作は event='account' (email.request・email.cancel)、管理者の操作は event='admin' (email.approve・email.reject)。
//   - 管理者本人の申請も承認できる (もともと許可リストを書ける人なので、新しい権限は増えない)。
//     そのため、Better Auth の user を引く join は役割で絞らない (admin.ts の AUTH_USER_IDS は member だけ)。
//
// 承認の batch がそろえるもの (どれか 1 つでも欠けると、許可リストとログインが食い違う):
//   - users.email と "user".email を新しいアドレスにする。getViewer は session の user.email で users を引き、
//     session の作成の hook (src/auth/options.ts) も "user".email で許可リストを見るので、両方を同じ batch で変える。
//     いまの session はそのまま続く (cookieCache は使っていないので、次の要求から新しいアドレスで引く)。
//   - その人の Google の account の行 (providerId='google') を消す。Better Auth は (providerId, accountId) で
//     account を探してから email を見るので、残すと古いアドレスの Google でそのまま入れてしまう。
//   - 次に新しいアドレスの Google でログインすると、Better Auth が email の一致で今の user に account を結ぶ
//     (node_modules/better-auth/dist/oauth2/link-account.mjs の handleOAuthUserInfo。"user".emailVerified=1 が要るので触らない)。
//   - password の行 (credential)・確認コード (twoFactor)・session・権限 (grants)・MCP の接続 (KV の grant は users.id で結ぶ) は残す。
//     打ち間違いで知らない人のアドレスになっても、確認コードが本人のままなので乗っ取られず、本人は申請をやり直せる。
import { AUDIT_COLS, type Actor, ApiError, normalizeEmail } from "./admin.ts";

/** 本人の待っている申請。 */
export interface EmailChangeRequest {
  newEmail: string;
  /** 申請した日時 (ms)。 */
  createdAt: number;
}

/** 管理者の一覧の 1 行。名前と所属は users の値 (未登録なら null)。 */
export interface PendingEmailChange extends EmailChangeRequest {
  userId: string;
  /** 今のアドレス (許可リストの鍵)。 */
  email: string;
  name: string | null;
  org: string | null;
  role: "admin" | "member";
}

const REQUEST_COLS = "new_email AS newEmail, created_at AS createdAt";

/** そのアドレス (SQL の式) が、許可リストかログインの仕組みに既にあるか。 */
function registered(addr: string): string {
  return `(EXISTS (SELECT 1 FROM users WHERE email = ${addr}) OR EXISTS (SELECT 1 FROM "user" WHERE email = ${addr}))`;
}
const REGISTERED = registered("?2");

/** ?2 のアドレスを ?1 の人が申請してよいか (誰のものでもなく、ほかの人も申請していない)。 */
const FREE_FOR = `EXISTS (SELECT 1 FROM users WHERE id = ?1) AND NOT ${REGISTERED}
  AND NOT EXISTS (SELECT 1 FROM email_change_requests WHERE new_email = ?2 AND user_id <> ?1)`;

export async function emailChangeOf(db: D1Database, userId: string): Promise<EmailChangeRequest | null> {
  return db
    .prepare(`SELECT ${REQUEST_COLS} FROM email_change_requests WHERE user_id = ?1`)
    .bind(userId)
    .first<EmailChangeRequest>();
}

/**
 * 本人が申請する。前の申請は置き換える。同じアドレスでもう一度申請しても、何も変えない (監査も増えない)。
 *   - 今と同じ: 400 same_email。許可リストかログインの仕組みに既にある: 409 exists。ほかの人が申請中: 409 taken。
 * 判定の読み出しと、同じ条件を持つ書き込みを 1 回の batch で行う (読んだ後に変わっても、条件に合わない書き込みはしない)。
 */
export async function requestEmailChange(
  db: D1Database,
  v: { appUserId: string; email: string },
  raw: string,
  a: Actor,
): Promise<{ changed: boolean; request: EmailChangeRequest }> {
  const newEmail = normalizeEmail(raw);
  if (newEmail === v.email.toLowerCase()) throw new ApiError(400, "same_email");
  const res = await db.batch([
    db
      .prepare(
        `SELECT ${REGISTERED} AS registered,
           EXISTS (SELECT 1 FROM email_change_requests WHERE new_email = ?2 AND user_id <> ?1) AS taken`,
      )
      .bind(v.appUserId, newEmail),
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?3, 'account', ?1, NULL, 'email.request', 1, NULL, ?4, ?5
         WHERE ${FREE_FOR} AND NOT EXISTS (SELECT 1 FROM email_change_requests WHERE user_id = ?1 AND new_email = ?2)`,
      )
      .bind(v.appUserId, newEmail, a.at, a.corr, a.actor),
    // upsert の SELECT には WHERE が要る (SQLite の構文の曖昧さを避ける決まり)。
    db
      .prepare(
        `INSERT INTO email_change_requests (user_id, new_email, created_at) SELECT ?1, ?2, ?3 WHERE ${FREE_FOR}
         ON CONFLICT(user_id) DO UPDATE SET new_email = excluded.new_email, created_at = excluded.created_at
         WHERE email_change_requests.new_email <> excluded.new_email
         RETURNING user_id`,
      )
      .bind(v.appUserId, newEmail, a.at),
    db.prepare(`SELECT ${REQUEST_COLS} FROM email_change_requests WHERE user_id = ?1`).bind(v.appUserId),
  ]);
  const chk = res[0]!.results[0] as { registered: number; taken: number };
  if (chk.registered) throw new ApiError(409, "exists");
  if (chk.taken) throw new ApiError(409, "taken");
  const request = res[3]!.results[0] as EmailChangeRequest | undefined;
  // 読み込みの間に本人の行が消えたとき (削除された)
  if (!request) throw new ApiError(404, "not_found");
  return { changed: res[2]!.results.length > 0, request };
}

/** 申請を消す 1 回の batch (取り下げ・却下)。無ければ何もしない。 */
async function dropRequest(db: D1Database, userId: string, event: "account" | "admin", method: string, a: Actor): Promise<boolean> {
  const res = await db.batch([
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?2, ?5, user_id, NULL, ?6, 1, NULL, ?3, ?4 FROM email_change_requests WHERE user_id = ?1`,
      )
      .bind(userId, a.at, a.corr, a.actor, event, method),
    db.prepare("DELETE FROM email_change_requests WHERE user_id = ?1 RETURNING user_id").bind(userId),
  ]);
  return res[1]!.results.length > 0;
}

/** 本人が取り下げる。もう無ければ (承認・却下の後) cancelled:false。 */
export async function cancelEmailChange(db: D1Database, userId: string, a: Actor): Promise<{ cancelled: boolean }> {
  return { cancelled: await dropRequest(db, userId, "account", "email.cancel", a) };
}

/** 管理者が却下する。無ければ 404。 */
export async function rejectEmailChange(db: D1Database, userId: string, a: Actor): Promise<{ rejected: true }> {
  if (!(await dropRequest(db, userId, "admin", "email.reject", a))) throw new ApiError(404, "not_found");
  return { rejected: true };
}

/** 待っている申請の一覧 (古い順)。件数は利用者の数を超えない。 */
export async function listEmailChanges(db: D1Database): Promise<PendingEmailChange[]> {
  const r = await db
    .prepare(
      `SELECT r.user_id AS userId, u.email AS email, r.new_email AS newEmail, r.created_at AS createdAt,
         u.name AS name, u.org AS org, u.role AS role
       FROM email_change_requests r JOIN users u ON u.id = r.user_id
       ORDER BY r.created_at, r.user_id`,
    )
    .all<PendingEmailChange>();
  return r.results;
}

/**
 * 管理者が承認する。無ければ 404。新しいアドレスが許可リストかログインの仕組みに既にあれば 409 exists で、何も変えない。
 *
 * batch の文は、どれも同じ条件 STILL を持つ。STILL は「申請がまだあり、新しいアドレスがこの人以外の行に無い」ことで、
 * この batch 自身の書き換え (この人の行を新しいアドレスにする) では真偽が変わらない。だから全部が動くか、全部が動かない。
 * Better Auth の user の id (?3) は先に読んで bind する (users.email で結ぶ join は、途中で email を変えると切れる)。
 * まだ一度もログインしていない人 (?3 が NULL) は、users だけが変わる。
 */
export async function approveEmailChange(db: D1Database, userId: string, a: Actor): Promise<{ approved: true; email: string }> {
  const row = await db
    .prepare(
      `SELECT r.new_email AS newEmail,
         (SELECT au.id FROM "user" au JOIN users u ON u.email = au.email WHERE u.id = r.user_id) AS authUserId,
         ${registered("r.new_email")} AS registered
       FROM email_change_requests r WHERE r.user_id = ?1`,
    )
    .bind(userId)
    .first<{ newEmail: string; authUserId: string | null; registered: number }>();
  if (!row) throw new ApiError(404, "not_found");
  if (row.registered) throw new ApiError(409, "exists");

  const STILL = `EXISTS (SELECT 1 FROM email_change_requests WHERE user_id = ?1 AND new_email = ?2)
    AND NOT EXISTS (SELECT 1 FROM users WHERE email = ?2 AND id <> ?1)
    AND NOT EXISTS (SELECT 1 FROM "user" WHERE email = ?2 AND id IS NOT ?3)`;
  const b = [userId, row.newEmail, row.authUserId] as const;
  const res = await db.batch([
    db
      .prepare(`${AUDIT_COLS} SELECT ?4, 'admin', ?1, NULL, 'email.approve', 1, NULL, ?5, ?6 WHERE ${STILL}`)
      .bind(...b, a.at, a.corr, a.actor),
    db.prepare(`DELETE FROM "account" WHERE userId = ?3 AND providerId = 'google' AND ${STILL}`).bind(...b),
    db.prepare(`UPDATE "user" SET email = ?2 WHERE id = ?3 AND ${STILL}`).bind(...b),
    db.prepare(`UPDATE users SET email = ?2 WHERE id = ?1 AND ${STILL}`).bind(...b),
    db.prepare(`DELETE FROM email_change_requests WHERE user_id = ?1 AND ${STILL} RETURNING user_id`).bind(...b),
  ]);
  // 読んだ後に、取り下げ・置き換え・同じアドレスの登録が挟まった (batch は何も変えていない)
  if (res[4]!.results.length === 0) throw new ApiError(409, "request_changed");
  return { approved: true, email: row.newEmail };
}
