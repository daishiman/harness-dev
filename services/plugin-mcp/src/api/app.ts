// 管理 UI と利用者の画面が呼ぶ API (/api/*) (T07)。
// 認可の正本は D1 だけ。ここでの変更は次の MCP 呼び出しの 3 点確認から効く。
// KV (OAuth の grant) を読み書きするのは、接続の一覧と切断 (/me/connections・/users/:id/connections) だけ。
// 切っても D1 の権限は残るので、認可は変わらない (つなぎ直せる)。
import { Hono } from "hono";
import { bodyLimit } from "hono/body-limit";
import { z } from "zod";
import { createAuth, getViewer } from "../auth/auth.ts";
import { isAuthRouteAllowed } from "../auth/routes.ts";
import { originOf, passwordLoginAllowed } from "../env.ts";
import {
  type Actor,
  ApiError,
  MAX_AUDIT_DELETE,
  MAX_BULK,
  addUser,
  bulkGrants,
  deleteAudit,
  deleteUser,
  grantsView,
  listAudit,
  listUsage,
  resetTotp,
  setPublished,
  setUserProfile,
  setUserStatus,
} from "./admin.ts";
import {
  changePassword,
  connectionsOf,
  endUserSessions,
  listSessions,
  loginMethodsOf,
  memberConnections,
  revokeConnectionOf,
  profileOf,
  revokeMemberConnection,
  revokeSession,
} from "./account.ts";
import {
  approveEmailChange,
  cancelEmailChange,
  emailChangeOf,
  listEmailChanges,
  rejectEmailChange,
  requestEmailChange,
} from "./email-change.ts";
import { type ApiEnv, MAX_BODY_BYTES, adminOnly, csrf, noStore, readBody, readQuery, signedIn } from "./guard.ts";
import { myPlugin, myPlugins } from "./my.ts";
import { pluginSpec } from "./plugin-spec.ts";
import { SLUG_RE } from "./slug.ts";

const id = z.string().min(1).max(64);
const slug = z.string().regex(SLUG_RE);
const pair = z.object({ userId: id, slug });

const Schemas = {
  // 名前・所属の詳しい形 (空白の扱い・文字数) は admin.ts の normalizeProfile が決める。ここは大きさの上限だけ。
  addUser: z.object({ email: z.string().min(3).max(254), name: z.string().max(200), org: z.string().max(200) }),
  profile: z.object({ name: z.string().max(200), org: z.string().max(200) }),
  // 形と長さは admin.ts の normalizeEmail が検査し、invalid_email で返す (画面が欄の誤りとして出せるように)。ここは大きさの上限だけ。
  emailChange: z.object({ newEmail: z.string().max(1024) }),
  status: z.object({ status: z.enum(["active", "suspended"]) }),
  bulk: z.object({
    grant: z.array(pair).max(MAX_BULK).default([]),
    revoke: z.array(pair).max(MAX_BULK).default([]),
  }),
  publish: z.object({ published: z.boolean() }),
  // 長さの決まり (src/auth/password-policy.ts) は Better Auth が検査し、欄ごとの誤り (password_too_long など) で返す。
  // ここは本文の大きさの上限だけなので、決まりより長いものも通す (invalid_input にすると、どの欄の誤りかが画面で分からない)。
  password: z.object({ currentPassword: z.string().max(1024), newPassword: z.string().max(1024) }),
  auditDelete: z.object({ ids: z.array(z.number().int().positive()).min(1).max(MAX_AUDIT_DELETE) }),
  usage: z.object({ days: z.coerce.number().int().min(1).max(400).default(30) }),
  audit: z.object({
    before: z.coerce.number().int().positive().optional(),
    limit: z.coerce.number().int().min(1).max(200).default(50),
    user: id.optional(),
    plugin: slug.optional(),
    day: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional(),
  }),
};

/** 1 回の管理操作の印。corr は一括操作の行をまとめる id。 */
function actorOf(viewerAppUserId: string): Actor {
  return { actor: viewerAppUserId, corr: crypto.randomUUID().replaceAll("-", "").slice(0, 16), at: Date.now() };
}

export const api = new Hono<ApiEnv>().basePath("/api");

api.use("*", noStore);
api.use(
  "*",
  bodyLimit({ maxSize: MAX_BODY_BYTES, onError: (c) => c.json({ error: "too_large" }, 413) }),
);
api.use("*", csrf);

// --- ログイン (Better Auth) -------------------------------------------------------------------
// HTTP から呼べるのは src/auth/routes.ts の一覧だけ。ほかは Better Auth に渡さずに 404 (無い経路と同じ応答)。
// 本人の名前・メールなどを変える Better Auth の経路は、自前の経路 (/api/me/*) の確認コードの検査と監査を通らないため。
api.on(["GET", "POST"], "/auth/*", (c) =>
  isAuthRouteAllowed(c.req.method, new URL(c.req.url).pathname) ? createAuth(c.env).handler(c.req.raw) : c.notFound(),
);

// --- 誰でも呼べる -----------------------------------------------------------------------------

/** 画面の最初の判定。ログイン前は viewer:null と、使えるログインの方法だけを返す。 */
api.get("/session", async (c) => {
  const v = await getViewer(c.env, c.req.raw.headers);
  const login = {
    google: Boolean(c.env.GOOGLE_CLIENT_ID && c.env.GOOGLE_CLIENT_SECRET),
    password: passwordLoginAllowed(c.env),
  };
  if (!v) return c.json({ viewer: null, login });
  const logins = await loginMethodsOf(c.env.DB, v.authUserId);
  return c.json({
    viewer: {
      email: v.email,
      role: v.role,
      mfa: v.mfa,
      twoFactorEnabled: v.twoFactorEnabled,
      // TOTP の登録 (two-factor/enable) で password の欄を出すか。Google の人は password を持たない。
      hasPassword: logins.includes("password"),
    },
    login,
  });
});

// --- 利用者 (TOTP 済み) ------------------------------------------------------------------------

api.get("/my/plugins", signedIn, async (c) => {
  const v = c.get("viewer");
  return c.json({ plugins: await myPlugins(c.env.DB, v.appUserId, originOf(c.env)) });
});

api.get("/my/plugins/:slug", signedIn, async (c) => {
  const s = slug.safeParse(c.req.param("slug"));
  if (!s.success) throw new ApiError(404, "not_found");
  return c.json(await myPlugin(c.env.DB, c.get("viewer").appUserId, s.data, originOf(c.env)));
});

// --- 本人のアカウント (利用者と管理者) -------------------------------------------------------------
// 一覧は画面を開いたときだけ読む (接続の一覧は KV の list を 1 回使う。1 日 1,000 回まで)。
// 名前と所属は本人も直せる (event='account')。メールアドレスは申請だけで、変わるのは管理者が承認したとき
// (docs/personal-data.md 1・1b、src/api/email-change.ts)。

/** path の id を確かめる。形が違えば 404 (在るかどうかを、形の違いで見分けさせない)。 */
function pathId(raw: string | undefined): string {
  const r = id.safeParse(raw);
  if (!r.success) throw new ApiError(404, "not_found");
  return r.data;
}

api.get("/me/profile", signedIn, async (c) => c.json(await profileOf(c.env.DB, c.get("viewer"))));

/** 名前と所属を直す。検査と監査は管理者が直すときと同じ (setUserProfile)。 */
api.patch("/me/profile", signedIn, async (c) => {
  const v = c.get("viewer");
  const body = await readBody(c.req.raw, Schemas.profile);
  return c.json(await setUserProfile(c.env.DB, v.appUserId, body, actorOf(v.appUserId), "account"));
});

api.get("/me/email-change", signedIn, async (c) => c.json({ request: await emailChangeOf(c.env.DB, c.get("viewer").appUserId) }));

api.post("/me/email-change", signedIn, async (c) => {
  const v = c.get("viewer");
  const { newEmail } = await readBody(c.req.raw, Schemas.emailChange);
  return c.json(await requestEmailChange(c.env.DB, v, newEmail, actorOf(v.appUserId)));
});

api.delete("/me/email-change", signedIn, async (c) => {
  const v = c.get("viewer");
  return c.json(await cancelEmailChange(c.env.DB, v.appUserId, actorOf(v.appUserId)));
});

/** パスワードを変える。いまの端末は残し、ほかの端末のログインを終わらせる。MCP の接続は切らない (account.ts)。 */
api.post("/me/password", signedIn, async (c) => {
  const v = c.get("viewer");
  const body = await readBody(c.req.raw, Schemas.password);
  return c.json(await changePassword(c.env, c.req.raw.headers, v, body, actorOf(v.appUserId)));
});

api.get("/me/sessions", signedIn, async (c) => {
  const v = c.get("viewer");
  return c.json({ sessions: await listSessions(c.env.DB, v.authUserId, v.sessionId) });
});

api.delete("/me/sessions/:id", signedIn, async (c) => {
  const v = c.get("viewer");
  await revokeSession(c.env.DB, v, pathId(c.req.param("id")), actorOf(v.appUserId));
  return c.json({ revoked: true });
});

api.get("/me/connections", signedIn, async (c) => {
  const v = c.get("viewer");
  return c.json(await connectionsOf(c.env, { event: "account", userId: v.appUserId, a: actorOf(v.appUserId) }));
});

api.delete("/me/connections/:id", signedIn, async (c) => {
  const v = c.get("viewer");
  const w = { event: "account", userId: v.appUserId, a: actorOf(v.appUserId) } as const;
  await revokeConnectionOf(c.env, w, pathId(c.req.param("id")));
  return c.json({ revoked: true });
});

// --- 管理者 -----------------------------------------------------------------------------------

api.get("/grants", signedIn, adminOnly, async (c) => c.json(await grantsView(c.env.DB)));

api.post("/grants/bulk", signedIn, adminOnly, async (c) => {
  const body = await readBody(c.req.raw, Schemas.bulk);
  const a = actorOf(c.get("viewer").appUserId);
  const r = await bulkGrants(c.env.DB, body, a);
  return c.json({ ...r, corr: a.corr });
});

api.post("/users", signedIn, adminOnly, async (c) => {
  const body = await readBody(c.req.raw, Schemas.addUser);
  const user = await addUser(c.env.DB, body, actorOf(c.get("viewer").appUserId));
  return c.json({ user }, 201);
});

api.delete("/users/:id", signedIn, adminOnly, async (c) => {
  await deleteUser(c.env.DB, c.req.param("id"), actorOf(c.get("viewer").appUserId));
  return c.json({ deleted: true });
});

api.patch("/users/:id", signedIn, adminOnly, async (c) => {
  const { status } = await readBody(c.req.raw, Schemas.status);
  return c.json(await setUserStatus(c.env.DB, c.req.param("id"), status, actorOf(c.get("viewer").appUserId)));
});

api.put("/users/:id/profile", signedIn, adminOnly, async (c) => {
  const body = await readBody(c.req.raw, Schemas.profile);
  return c.json(await setUserProfile(c.env.DB, c.req.param("id"), body, actorOf(c.get("viewer").appUserId)));
});

// メールアドレスの変更の申請 (本人が出したもの)。管理者本人の申請も、ここで承認・却下する。
api.get("/users/email-changes", signedIn, adminOnly, async (c) => c.json({ requests: await listEmailChanges(c.env.DB) }));

api.post("/users/:id/email-change/approve", signedIn, adminOnly, async (c) =>
  c.json(await approveEmailChange(c.env.DB, pathId(c.req.param("id")), actorOf(c.get("viewer").appUserId))),
);

api.post("/users/:id/email-change/reject", signedIn, adminOnly, async (c) =>
  c.json(await rejectEmailChange(c.env.DB, pathId(c.req.param("id")), actorOf(c.get("viewer").appUserId))),
);

api.post("/users/:id/reset-totp", signedIn, adminOnly, async (c) =>
  c.json(await resetTotp(c.env.DB, c.req.param("id"), actorOf(c.get("viewer").appUserId))),
);

api.delete("/users/:id/sessions", signedIn, adminOnly, async (c) =>
  c.json(await endUserSessions(c.env.DB, pathId(c.req.param("id")), actorOf(c.get("viewer").appUserId))),
);

api.get("/users/:id/connections", signedIn, adminOnly, async (c) =>
  c.json(await memberConnections(c.env, pathId(c.req.param("id")), actorOf(c.get("viewer").appUserId))),
);

api.delete("/users/:id/connections/:grantId", signedIn, adminOnly, async (c) => {
  const a = actorOf(c.get("viewer").appUserId);
  await revokeMemberConnection(c.env, pathId(c.req.param("id")), pathId(c.req.param("grantId")), a);
  return c.json({ revoked: true });
});

// プラグインの中身と、MCP として何を出すか (権限を付ける前に確かめる)。目録 (catalog) だけを読み、D1 は読まない。
api.get("/plugins/:slug", signedIn, adminOnly, (c) => c.json(pluginSpec(c.req.param("slug"), originOf(c.env))));

api.put("/plugins/:slug", signedIn, adminOnly, async (c) => {
  const { published } = await readBody(c.req.raw, Schemas.publish);
  return c.json(await setPublished(c.env.DB, c.req.param("slug"), published, actorOf(c.get("viewer").appUserId)));
});

api.get("/usage", signedIn, adminOnly, async (c) => {
  const { days } = readQuery(c.req.query(), Schemas.usage);
  return c.json({ days: await listUsage(c.env.DB, days) });
});

api.get("/audit", signedIn, adminOnly, async (c) => {
  const q = readQuery(c.req.query(), Schemas.audit);
  return c.json(
    await listAudit(c.env.DB, { before: q.before, limit: q.limit, userId: q.user, plugin: q.plugin, day: q.day }),
  );
});

api.delete("/audit", signedIn, adminOnly, async (c) => {
  const { ids } = await readBody(c.req.raw, Schemas.auditDelete);
  return c.json(await deleteAudit(c.env.DB, ids, actorOf(c.get("viewer").appUserId)));
});

api.notFound((c) => c.json({ error: "not_found" }, 404));

api.onError((err, c) => {
  if (err instanceof ApiError) {
    return c.json(err.detail === undefined ? { error: err.code } : { error: err.code, detail: err.detail }, err.status);
  }
  // 中身 (SQL・stack) は応答に出さない。ログにも message だけを残す (token や cookie は扱っていない)。
  console.error("api: internal error", err instanceof Error ? err.message : String(err));
  return c.json({ error: "internal" }, 500);
});
