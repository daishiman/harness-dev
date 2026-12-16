// 管理者の 6 操作 (利用者の追加・削除、権限の付与・取消、プラグインの公開・非公開) と、その周辺の読み書き (T07)。
//
// 不変条件:
//   1. 1 つの操作は D1 の batch 1 回 (= 1 つの transaction)。途中の文が失敗したら全部戻る。
//   2. 監査の行は「実際に変わる分だけ」を、変更の文より先に同じ batch で書く。変わらない操作は監査に残らない。
//   3. 一括操作は件数によらず文の数が一定 (json_each で 1 つの JSON 引数を展開する)。D1 Free の
//      「1 回の呼び出しで 50 クエリ」と「1 文の引数は 100 個まで」の両方に件数が効かない。
//   4. 管理者 (role='admin') の役割・状態・削除は API から変えない。管理者の追加・変更は wrangler で D1 に書く。
//      名前と所属は誰の行でも直せる (認可に効かない、判断のための記録なので)。本人も自分の行を直せる (PATCH /api/me/profile)。
//      メールアドレスは、本人の申請を承認したときだけ変わる。管理者本人の申請も承認できる (email-change.ts)。
//   5. 監査ログには名前・所属・メールアドレスを書かない (内部 ID だけ)。
import catalog from "../../build/bundles/catalog.js";
import type { CatalogSkippedPlugin } from "../catalog.ts";

export const MAX_BULK = 2000;
export const MAX_AUDIT_DELETE = 500;

const SLUGS = new Set(catalog.plugins.map((p) => p.slug));

export function knownSlug(slug: string): boolean {
  return SLUGS.has(slug);
}

/** 監査の行に共通で入れる値。 */
export interface Actor {
  /** 操作した管理者の users.id */
  actor: string;
  /** 1 回の操作の id (一括の行をまとめる)。 */
  corr: string;
  at: number;
}

export interface Pair {
  userId: string;
  slug: string;
}

export interface BulkResult {
  /** 実際に付与された組 (もともと付与済みのものは入らない)。 */
  granted: Pair[];
  /** 実際に取り消された組 (もともと無かったものは入らない)。 */
  revoked: Pair[];
}

export class ApiError extends Error {
  constructor(
    readonly status: 400 | 404 | 409,
    readonly code: string,
    readonly detail?: unknown,
  ) {
    super(code);
  }
}

export const AUDIT_COLS = "INSERT INTO audit_log (at, event, user_id, plugin_id, method, allowed, reason, corr, actor)";

function pairsJson(pairs: Pair[]): string {
  return JSON.stringify(pairs.map((p) => ({ u: p.userId, s: p.slug })));
}

function key(p: Pair): string {
  return `${p.userId}\u0000${p.slug}`;
}

/** 重複を除き、付与と取消の両方に出る組・一覧に無いプラグインを断る。 */
export function normalizeBulk(grant: Pair[], revoke: Pair[]): { grant: Pair[]; revoke: Pair[] } {
  const dedupe = (xs: Pair[]) => [...new Map(xs.map((p) => [key(p), p])).values()];
  const g = dedupe(grant);
  const r = dedupe(revoke);
  if (g.length + r.length > MAX_BULK) throw new ApiError(400, "too_many", { max: MAX_BULK });
  const unknown = [...new Set([...g, ...r].map((p) => p.slug).filter((s) => !SLUGS.has(s)))];
  if (unknown.length > 0) throw new ApiError(400, "unknown_plugin", { slugs: unknown });
  const gk = new Set(g.map(key));
  const both = r.filter((p) => gk.has(key(p)));
  if (both.length > 0) throw new ApiError(400, "conflict", { pairs: both });
  return { grant: g, revoke: r };
}

// --- 権限 (一括) ---------------------------------------------------------------------------

// ?1 = slug の JSON 配列。付与の前にプラグインの行を用意する (公開の状態は変えない)。
const ENSURE_PLUGINS = `INSERT OR IGNORE INTO plugins (id, slug, published, updated_at)
SELECT 'p-' || value, value, 0, ?2 FROM json_each(?1)`;

// ?1 = {u,s} の JSON 配列。まだ無い組だけを監査に書く (INSERT より先に評価する)。
const AUDIT_GRANTS = `${AUDIT_COLS}
SELECT ?2, 'admin', u.id, p.id, 'grant', 1, NULL, ?3, ?4
FROM json_each(?1) AS j
JOIN users u ON u.id = json_extract(j.value, '$.u')
JOIN plugins p ON p.slug = json_extract(j.value, '$.s')
WHERE NOT EXISTS (SELECT 1 FROM grants g WHERE g.user_id = u.id AND g.plugin_id = p.id)
RETURNING user_id, plugin_id`;

const INSERT_GRANTS = `INSERT OR IGNORE INTO grants (user_id, plugin_id, granted_by, created_at)
SELECT u.id, p.id, ?3, ?2
FROM json_each(?1) AS j
JOIN users u ON u.id = json_extract(j.value, '$.u')
JOIN plugins p ON p.slug = json_extract(j.value, '$.s')`;

// 今ある組だけを監査に書く (DELETE より先に評価する)。
const AUDIT_REVOKES = `${AUDIT_COLS}
SELECT ?2, 'admin', g.user_id, g.plugin_id, 'revoke', 1, NULL, ?3, ?4
FROM json_each(?1) AS j
JOIN plugins p ON p.slug = json_extract(j.value, '$.s')
JOIN grants g ON g.user_id = json_extract(j.value, '$.u') AND g.plugin_id = p.id
RETURNING user_id, plugin_id`;

const DELETE_GRANTS = `DELETE FROM grants WHERE (user_id, plugin_id) IN (
  SELECT json_extract(j.value, '$.u'), p.id
  FROM json_each(?1) AS j
  JOIN plugins p ON p.slug = json_extract(j.value, '$.s'))`;

const PLUGIN_IDS = "SELECT id, slug FROM plugins WHERE slug IN (SELECT value FROM json_each(?1))";

/**
 * 付与と取消をまとめて 1 つの transaction で行う。返すのは実際に変わった組だけで、
 * UI は「元に戻す」をその逆 ({grant: revoked, revoke: granted}) の一括操作として送る。
 * 取り消した組は、MCP の呼び出しも runtime pack の download も、次の要求から 3 点確認で断られる
 * (download の URL の期限の内でも。利用者に見せる文は PREP_TEXT.revokePermission)。手元に置いた pack は消えない。
 */
export async function bulkGrants(db: D1Database, input: { grant: Pair[]; revoke: Pair[] }, a: Actor): Promise<BulkResult> {
  const { grant, revoke } = normalizeBulk(input.grant, input.revoke);
  if (grant.length === 0 && revoke.length === 0) return { granted: [], revoked: [] };

  // 知らない利用者は先に断る (後から消された場合は JOIN で落ちて、変わった分に入らないだけ)。
  const userIds = [...new Set([...grant, ...revoke].map((p) => p.userId))];
  const missing = await db
    .prepare("SELECT value AS id FROM json_each(?1) WHERE value NOT IN (SELECT id FROM users)")
    .bind(JSON.stringify(userIds))
    .all<{ id: string }>();
  if (missing.results.length > 0) {
    throw new ApiError(400, "unknown_user", { userIds: missing.results.map((r) => r.id) });
  }

  const grantSlugs = JSON.stringify([...new Set(grant.map((p) => p.slug))]);
  const allSlugs = JSON.stringify([...new Set([...grant, ...revoke].map((p) => p.slug))]);
  const g = pairsJson(grant);
  const r = pairsJson(revoke);
  const res = await db.batch([
    db.prepare(ENSURE_PLUGINS).bind(grantSlugs, a.at),
    db.prepare(AUDIT_GRANTS).bind(g, a.at, a.corr, a.actor),
    db.prepare(INSERT_GRANTS).bind(g, a.at, a.actor),
    db.prepare(AUDIT_REVOKES).bind(r, a.at, a.corr, a.actor),
    db.prepare(DELETE_GRANTS).bind(r),
    db.prepare(PLUGIN_IDS).bind(allSlugs),
  ]);
  const slugOf = new Map((res[5]!.results as { id: string; slug: string }[]).map((x) => [x.id, x.slug]));
  const toPairs = (rows: unknown[]) =>
    (rows as { user_id: string; plugin_id: string }[]).map((x) => ({
      userId: x.user_id,
      slug: slugOf.get(x.plugin_id) ?? x.plugin_id,
    }));
  return { granted: toPairs(res[1]!.results), revoked: toPairs(res[3]!.results) };
}

// --- 一覧 (格子) ---------------------------------------------------------------------------

export interface UserRow {
  id: string;
  email: string;
  /** 管理者が入れた名前。前からある行は null (未登録)。 */
  name: string | null;
  /** 管理者が入れた所属 (会社・部署・チームなど)。前からある行は null。 */
  org: string | null;
  status: "active" | "suspended";
  role: "admin" | "member";
  createdAt: number;
  /** 一度でもログインしたか (Better Auth の user の行があるか)。 */
  signedIn: boolean;
  /** TOTP を登録済みか。 */
  totp: boolean;
}

export interface PluginRow {
  slug: string;
  name: string;
  description: string;
  version: string;
  skills: number;
  published: boolean;
  /** plugins/ に今もあるか (消えたプラグインの行は D1 にだけ残る)。 */
  inCatalog: boolean;
  updatedAt: number | null;
}

export interface GrantsView {
  users: UserRow[];
  plugins: PluginRow[];
  grants: Pair[];
  /** 目録の skippedPlugins (MCP の経路から外したプラグイン)。plugins に入らないので、権限も付けられない (SLUGS に無い)。 */
  skippedPlugins: CatalogSkippedPlugin[];
}

export async function grantsView(db: D1Database): Promise<GrantsView> {
  const [u, p, g] = await db.batch([
    db.prepare(
      `SELECT u.id, u.email, u.name, u.org, u.status, u.role, u.created_at AS createdAt,
         a.id IS NOT NULL AS signedIn, COALESCE(a.twoFactorEnabled, 0) AS totp
       FROM users u LEFT JOIN "user" a ON a.email = u.email
       ORDER BY u.role = 'admin' DESC, u.email`,
    ),
    db.prepare("SELECT slug, published, updated_at AS updatedAt FROM plugins"),
    db.prepare("SELECT g.user_id AS userId, p.slug FROM grants g JOIN plugins p ON p.id = g.plugin_id ORDER BY p.slug"),
  ]);
  const users = (u!.results as Record<string, unknown>[]).map((x) => ({
    id: String(x.id),
    email: String(x.email),
    name: typeof x.name === "string" ? x.name : null,
    org: typeof x.org === "string" ? x.org : null,
    status: x.status === "suspended" ? ("suspended" as const) : ("active" as const),
    role: x.role === "admin" ? ("admin" as const) : ("member" as const),
    createdAt: Number(x.createdAt),
    signedIn: Number(x.signedIn) === 1,
    totp: Number(x.totp) === 1,
  }));
  const rows = new Map(
    (p!.results as { slug: string; published: number; updatedAt: number }[]).map((x) => [x.slug, x]),
  );
  const plugins: PluginRow[] = catalog.plugins.map((c) => {
    const row = rows.get(c.slug);
    return {
      slug: c.slug,
      name: c.name,
      description: c.description,
      version: c.version,
      skills: c.skills.length,
      published: row?.published === 1,
      inCatalog: true,
      updatedAt: row?.updatedAt ?? null,
    };
  });
  for (const [slug, row] of rows) {
    if (SLUGS.has(slug)) continue;
    plugins.push({
      slug,
      name: slug,
      description: "",
      version: "",
      skills: 0,
      published: row.published === 1,
      inCatalog: false,
      updatedAt: row.updatedAt,
    });
  }
  return { users, plugins, grants: g!.results as unknown as Pair[], skippedPlugins: catalog.skippedPlugins };
}

// --- 利用者 -------------------------------------------------------------------------------

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function normalizeEmail(raw: string): string {
  const email = raw.trim().toLowerCase();
  if (email.length > 254 || !EMAIL_RE.test(email)) throw new ApiError(400, "invalid_email");
  return email;
}

export const NAME_MAX = 60;
export const ORG_MAX = 80;

/**
 * 名前・所属の書き方をそろえる。前後の空白を落とし、続く空白 (全角を含む) を 1 つにする。
 * 制御文字は入れさせない (一覧の表示が崩れるのと、ログへ紛れ込むのを防ぐ)。
 */
export function normalizeText(raw: string, max: number, code: string): string {
  // eslint-disable-next-line no-control-regex
  if (/[\u0000-\u001f\u007f]/.test(raw)) throw new ApiError(400, code);
  const v = raw.replace(/[\s\u3000]+/gu, " ").trim();
  if (v.length === 0 || [...v].length > max) throw new ApiError(400, code);
  return v;
}

export interface Profile {
  name: string;
  org: string;
}

export function normalizeProfile(raw: { name: string; org: string }): Profile {
  return { name: normalizeText(raw.name, NAME_MAX, "invalid_name"), org: normalizeText(raw.org, ORG_MAX, "invalid_org") };
}

/** 許可リストに member として足す。名前と所属は必須。既にあれば 409。 */
export async function addUser(
  db: D1Database,
  input: { email: string; name: string; org: string },
  a: Actor,
): Promise<{ id: string; email: string } & Profile> {
  const email = normalizeEmail(input.email);
  const { name, org } = normalizeProfile(input);
  const id = crypto.randomUUID();
  const [ins] = await db.batch([
    db
      .prepare(
        "INSERT INTO users (id, email, name, org, status, role, created_at) VALUES (?1, ?2, ?4, ?5, 'active', 'member', ?3) ON CONFLICT(email) DO NOTHING RETURNING id",
      )
      .bind(id, email, a.at, name, org),
    db
      .prepare(`${AUDIT_COLS} SELECT ?2, 'admin', ?1, NULL, 'user.add', 1, NULL, ?3, ?4 WHERE EXISTS (SELECT 1 FROM users WHERE id = ?1)`)
      .bind(id, a.at, a.corr, a.actor),
  ]);
  if (ins!.results.length === 0) throw new ApiError(409, "exists");
  return { id, email, name, org };
}

/**
 * 名前と所属を直す。管理者の行も直せる (不変条件 4)。値が変わるときだけ監査に 1 行残す (値そのものは書かない)。
 * 管理者が利用者の画面で直すときは event='admin'、本人がアカウントの画面で直すときは event='account' (actor は本人)。
 */
export async function setUserProfile(
  db: D1Database,
  userId: string,
  input: { name: string; org: string },
  a: Actor,
  event: "admin" | "account" = "admin",
): Promise<{ changed: boolean } & Profile> {
  const { name, org } = normalizeProfile(input);
  const res = await db.batch([
    db.prepare("SELECT 1 FROM users WHERE id = ?1").bind(userId),
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?4, ?7, id, NULL, 'user.profile', 1, NULL, ?5, ?6 FROM users
         WHERE id = ?1 AND (name IS NOT ?2 OR org IS NOT ?3)`,
      )
      .bind(userId, name, org, a.at, a.corr, a.actor, event),
    db
      .prepare("UPDATE users SET name = ?2, org = ?3 WHERE id = ?1 AND (name IS NOT ?2 OR org IS NOT ?3) RETURNING id")
      .bind(userId, name, org),
  ]);
  if (res[0]!.results.length === 0) throw new ApiError(404, "not_found");
  return { changed: res[2]!.results.length > 0, name, org };
}

/** 対象が member として居るかを確かめる。居なければ 404、管理者なら 409。 */
export async function requireMember(db: D1Database, userId: string): Promise<{ email: string; status: string }> {
  const row = await db
    .prepare("SELECT email, status, role FROM users WHERE id = ?1")
    .bind(userId)
    .first<{ email: string; status: string; role: string }>();
  if (!row) throw new ApiError(404, "not_found");
  if (row.role !== "member") throw new ApiError(409, "admin_target");
  return row;
}

// 以降の文は「対象が member である」ことを WHERE にも持つ (確かめた後に変わっても管理者には効かない)。
export const AUTH_USER_IDS = `SELECT a.id FROM "user" a JOIN users u ON u.email = a.email WHERE u.id = ?1 AND u.role = 'member'`;

/**
 * 許可リストから消す。grants は cascade で消え、Better Auth の user (と session・account・twoFactor) も
 * 同じ batch で消す。監査の行は残る (user_id は内部 ID のまま)。
 */
export async function deleteUser(db: D1Database, userId: string, a: Actor): Promise<void> {
  await requireMember(db, userId);
  const res = await db.batch([
    db
      .prepare(`${AUDIT_COLS} SELECT ?2, 'admin', id, NULL, 'user.delete', 1, NULL, ?3, ?4 FROM users WHERE id = ?1 AND role = 'member'`)
      .bind(userId, a.at, a.corr, a.actor),
    db.prepare(`DELETE FROM "user" WHERE id IN (${AUTH_USER_IDS})`).bind(userId),
    db.prepare("DELETE FROM users WHERE id = ?1 AND role = 'member' RETURNING id").bind(userId),
  ]);
  if (res[2]!.results.length === 0) throw new ApiError(404, "not_found");
}

/** 停止・再開。停止のときは管理 UI の session も消す (MCP の呼び出しと runtime pack の download は、次の要求から 3 点確認で拒否される)。 */
export async function setUserStatus(
  db: D1Database,
  userId: string,
  status: "active" | "suspended",
  a: Actor,
): Promise<{ changed: boolean }> {
  await requireMember(db, userId);
  const method = status === "suspended" ? "user.suspend" : "user.resume";
  const res = await db.batch([
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?3, 'admin', id, NULL, ?6, 1, NULL, ?4, ?5 FROM users WHERE id = ?1 AND role = 'member' AND status <> ?2`,
      )
      .bind(userId, status, a.at, a.corr, a.actor, method),
    db
      .prepare("UPDATE users SET status = ?2 WHERE id = ?1 AND role = 'member' AND status <> ?2 RETURNING id")
      .bind(userId, status),
    db.prepare(`DELETE FROM "session" WHERE ?2 = 'suspended' AND userId IN (${AUTH_USER_IDS})`).bind(userId, status),
  ]);
  return { changed: res[1]!.results.length > 0 };
}

/**
 * TOTP の登録を消す (backup code は無いので、失くした人はこれで登録をやり直す)。
 * session も消すので、次のログインで TOTP の登録から始まる。まだ一度もログインしていない人は何もしない。
 */
export async function resetTotp(db: D1Database, userId: string, a: Actor): Promise<{ reset: boolean }> {
  await requireMember(db, userId);
  const res = await db.batch([
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?2, 'admin', u.id, NULL, 'totp.reset', 1, NULL, ?3, ?4
         FROM users u JOIN "user" a ON a.email = u.email WHERE u.id = ?1 AND u.role = 'member'`,
      )
      .bind(userId, a.at, a.corr, a.actor),
    db.prepare(`DELETE FROM "twoFactor" WHERE userId IN (${AUTH_USER_IDS})`).bind(userId),
    db.prepare(`DELETE FROM "session" WHERE userId IN (${AUTH_USER_IDS})`).bind(userId),
    db.prepare(`UPDATE "user" SET twoFactorEnabled = 0 WHERE id IN (${AUTH_USER_IDS}) RETURNING id`).bind(userId),
  ]);
  return { reset: res[3]!.results.length > 0 };
}

// --- プラグインの公開 -------------------------------------------------------------------------

export async function setPublished(db: D1Database, slug: string, published: boolean, a: Actor): Promise<{ changed: boolean }> {
  if (!SLUGS.has(slug)) throw new ApiError(404, "unknown_plugin");
  const p = published ? 1 : 0;
  const res = await db.batch([
    // 行が無い = 非公開。非公開を非公開にするのは変化ではないので監査しない。
    db
      .prepare(
        `${AUDIT_COLS}
         SELECT ?3, 'admin', NULL, COALESCE((SELECT id FROM plugins WHERE slug = ?1), 'p-' || ?1),
           CASE ?2 WHEN 1 THEN 'publish' ELSE 'unpublish' END, 1, NULL, ?4, ?5
         WHERE COALESCE((SELECT published FROM plugins WHERE slug = ?1), 0) <> ?2
         RETURNING id`,
      )
      .bind(slug, p, a.at, a.corr, a.actor),
    db
      .prepare(
        `INSERT INTO plugins (id, slug, published, updated_at) VALUES ('p-' || ?1, ?1, ?2, ?3)
         ON CONFLICT(slug) DO UPDATE SET published = excluded.published, updated_at = excluded.updated_at
         WHERE plugins.published <> excluded.published`,
      )
      .bind(slug, p, a.at),
  ]);
  return { changed: res[0]!.results.length > 0 };
}

// --- 監査ログ -----------------------------------------------------------------------------

export interface AuditQuery {
  /** この id より古い行 (ページ送り)。 */
  before?: number | undefined;
  limit: number;
  userId?: string | undefined;
  plugin?: string | undefined;
  /** UTC の日付 (YYYY-MM-DD)。 */
  day?: string | undefined;
}

export interface AuditRow {
  id: number;
  at: number;
  event: string;
  userId: string | null;
  /** いまの許可リストの値 (監査の行そのものは内部 ID だけを持つ。消えた人は null)。 */
  email: string | null;
  name: string | null;
  plugin: string | null;
  method: string | null;
  allowed: boolean;
  reason: string | null;
  actor: string | null;
  corr: string | null;
}

const DAY_RE = /^\d{4}-\d{2}-\d{2}$/;

export function dayStart(day: string): number {
  if (!DAY_RE.test(day)) throw new ApiError(400, "invalid_day");
  const t = Date.parse(`${day}T00:00:00Z`);
  if (Number.isNaN(t)) throw new ApiError(400, "invalid_day");
  return t;
}

/**
 * 新しい順に読む。日付で絞るときは day_marks で id の範囲に直す (audit_log に日時の索引は無い)。
 * その日の印がまだ無い (今日・Cron の前) ときだけ at で絞る。
 */
export async function listAudit(db: D1Database, q: AuditQuery): Promise<{ rows: AuditRow[]; nextBefore: number | null }> {
  const where: string[] = [];
  const binds: unknown[] = [];
  const bind = (v: unknown) => {
    binds.push(v);
    return `?${binds.length}`;
  };
  if (q.before !== undefined) where.push(`a.id < ${bind(q.before)}`);
  if (q.userId !== undefined) where.push(`a.user_id = ${bind(q.userId)}`);
  if (q.plugin !== undefined) where.push(`a.plugin_id = (SELECT id FROM plugins WHERE slug = ${bind(q.plugin)})`);
  if (q.day !== undefined) {
    const start = dayStart(q.day);
    const marks = await db
      .prepare(
        `SELECT (SELECT first_id FROM day_marks WHERE day = ?1) AS lo,
                (SELECT MIN(first_id) FROM day_marks WHERE day > ?1) AS hi`,
      )
      .bind(q.day)
      .first<{ lo: number | null; hi: number | null }>();
    if (marks?.lo != null) {
      where.push(`a.id >= ${bind(marks.lo)}`);
      if (marks.hi != null) where.push(`a.id < ${bind(marks.hi)}`);
    } else {
      where.push(`a.at >= ${bind(start)}`, `a.at < ${bind(start + 86_400_000)}`);
    }
  }
  const sql = `SELECT a.id, a.at, a.event, a.user_id AS userId, u.email, u.name, p.slug AS plugin, a.method, a.allowed,
      a.reason, a.actor, a.corr
    FROM audit_log a
    LEFT JOIN users u ON u.id = a.user_id
    LEFT JOIN plugins p ON p.id = a.plugin_id
    ${where.length > 0 ? `WHERE ${where.join(" AND ")}` : ""}
    ORDER BY a.id DESC LIMIT ${bind(q.limit)}`;
  const res = await db
    .prepare(sql)
    .bind(...binds)
    .all<Omit<AuditRow, "allowed"> & { allowed: number }>();
  const rows = res.results.map((r) => ({ ...r, allowed: r.allowed === 1 }));
  return { rows, nextBefore: rows.length === q.limit ? rows.at(-1)!.id : null };
}

/**
 * 監査ログの行を消す。消したこと自体を 1 行の監査に残し、その行 (audit.delete) は API からは消せない
 * (90 日を過ぎたら Cron が他の行と一緒に消す)。
 */
export async function deleteAudit(db: D1Database, ids: number[], a: Actor): Promise<{ deleted: number }> {
  const uniq = [...new Set(ids)];
  if (uniq.length === 0) return { deleted: 0 };
  if (uniq.length > MAX_AUDIT_DELETE) throw new ApiError(400, "too_many", { max: MAX_AUDIT_DELETE });
  const json = JSON.stringify(uniq);
  const target = "id IN (SELECT value FROM json_each(?1)) AND method IS NOT 'audit.delete'";
  const res = await db.batch([
    db
      .prepare(
        `${AUDIT_COLS} SELECT ?2, 'admin', NULL, NULL, 'audit.delete', 1, 'deleted:' || COUNT(*), ?3, ?4
         FROM audit_log WHERE ${target} HAVING COUNT(*) > 0`,
      )
      .bind(json, a.at, a.corr, a.actor),
    db.prepare(`DELETE FROM audit_log WHERE ${target} RETURNING id`).bind(json),
  ]);
  return { deleted: res[1]!.results.length };
}

// --- 稼働状況 -----------------------------------------------------------------------------

export interface UsageRow {
  day: string;
  calls: number;
  denied: number;
  d1RowsWritten: number;
  dbSizeBytes: number;
  kvWritesEst: number;
  purgeBacklog: number;
  warnings: string[];
  computedAt: number;
}

/** 稼働状況の画面は usage_daily だけを読む (Cron が前日分を 1 行にまとめたもの)。 */
export async function listUsage(db: D1Database, days: number): Promise<UsageRow[]> {
  const res = await db
    .prepare(
      `SELECT day, calls, denied, d1_rows_written AS d1RowsWritten, db_size_bytes AS dbSizeBytes,
         kv_writes_est AS kvWritesEst, purge_backlog AS purgeBacklog, warnings, computed_at AS computedAt
       FROM usage_daily ORDER BY day DESC LIMIT ?1`,
    )
    .bind(days)
    .all<Omit<UsageRow, "warnings"> & { warnings: string }>();
  return res.results.map((r) => {
    let warnings: string[] = [];
    try {
      const w: unknown = JSON.parse(r.warnings);
      if (Array.isArray(w)) warnings = w.map(String);
    } catch {
      warnings = [];
    }
    return { ...r, warnings };
  });
}
