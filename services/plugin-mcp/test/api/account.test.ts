// アカウントの画面の API (本人の情報・パスワードの変更・本人のログイン・確認コードの登録し直し) と、
// 管理者が member のログインを終わらせる操作。
// MCP の接続 (KV の grant) の一覧と切断、パスワードを変えても接続が残ることは、認可の流れで grant を作る
// test/oauth/flow.test.ts で確かめる。
// 画面の「この MCP で届かないもの」と管理者の「配らないもの」が読む excluded の形も、ここで確かめる。
// 本人が名前と所属を直すこと、メールアドレスの変更の申請と承認 (docs/personal-data.md 1・1b) もここで確かめる。
import { beforeAll, describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import { testEnv } from "../mcp/helpers.ts";
import { PASSWORD_MAX, PASSWORD_MIN } from "../../src/auth/password-policy.ts";
import {
  type Client,
  client,
  enrollTotp,
  json,
  mfaClient,
  seedUser,
  send,
  signInPassword,
  uniqueEmail,
  verifyTotp,
} from "./helpers.ts";

const e = testEnv();
const [S1] = catalog.plugins.map((p) => p.slug) as [string];

interface Session {
  id: string;
  createdAt: number;
  expiresAt: number;
  current: boolean;
}

async function sessionsOf(cl: Client): Promise<Session[]> {
  const r = await send(cl, "GET", "/api/me/sessions");
  expect(r.status).toBe(200);
  expect(r.headers.get("Cache-Control")).toBe("no-store");
  return (await json<{ sessions: Session[] }>(r)).sessions;
}

async function auditOf(userId: string): Promise<{ event: string; method: string; actor: string; plugin_id: string | null }[]> {
  const r = await e.DB.prepare("SELECT event, method, actor, plugin_id FROM audit_log WHERE user_id = ?1 ORDER BY id")
    .bind(userId)
    .all<{ event: string; method: string; actor: string; plugin_id: string | null }>();
  return r.results;
}

async function viewerOf(cl: Client) {
  const r = await send(cl, "GET", "/api/session");
  return (await json<{ viewer: null | { mfa: boolean; twoFactorEnabled: boolean; hasPassword: boolean } }>(r)).viewer;
}

/** 同じ人で、もう 1 台の端末からログインする (password → 確認コード)。 */
async function secondDevice(m: Awaited<ReturnType<typeof mfaClient>>): Promise<Client> {
  const cl = client(e);
  expect(await json(await signInPassword(cl, m.user.email, m.user.password))).toMatchObject({ twoFactorRedirect: true });
  expect((await verifyTotp(cl, m.secret)).status).toBe(200);
  return cl;
}

let admin: Awaited<ReturnType<typeof mfaClient>>;

beforeAll(async () => {
  admin = await mfaClient(e, { role: "admin" });
});

/** Google でログインする人にする (password のハッシュを持たない account にする)。session はそのまま使える。 */
async function toGoogle(authUserId: string | null): Promise<void> {
  await e.DB.prepare(`UPDATE "account" SET providerId = 'google', password = NULL WHERE userId = ?1`).bind(authUserId).run();
}

describe("本人の情報 (/api/me/profile)", () => {
  it("メールアドレス・名前・所属・役割・ログインの方法だけを返す。名前と所属が空なら null", async () => {
    const m = await mfaClient(e);
    const r = await send(m.cl, "GET", "/api/me/profile");
    expect(r.status).toBe(200);
    expect(r.headers.get("Cache-Control")).toBe("no-store");
    // token・password のハッシュ・内部の番号は返さない
    expect(await json(r)).toEqual({ email: m.user.email.toLowerCase(), name: null, org: null, role: "member", logins: ["password"] });

    await e.DB.prepare("UPDATE users SET name = ?1, org = ?2 WHERE id = ?3").bind("山本 花", "開発部", m.user.appUserId).run();
    expect(await json(await send(m.cl, "GET", "/api/me/profile"))).toMatchObject({ name: "山本 花", org: "開発部" });
    expect(await json(await send(admin.cl, "GET", "/api/me/profile"))).toMatchObject({ role: "admin" });
    // 見ただけでは監査に残さない
    expect(await auditOf(m.user.appUserId)).toEqual([]);
  });

  it("Google でログインする人は logins が google だけになり、/api/session の hasPassword も false", async () => {
    const m = await mfaClient(e);
    await toGoogle(m.user.authUserId);
    expect(await json(await send(m.cl, "GET", "/api/me/profile"))).toMatchObject({ logins: ["google"] });
    expect(await viewerOf(m.cl)).toMatchObject({ hasPassword: false });
  });

  it("確認コードを通っていない session には返さない (401 mfa_required)", async () => {
    const u = await seedUser(e);
    const cl = client(e);
    expect((await signInPassword(cl, u.email, u.password)).status).toBe(200);
    const r = await send(cl, "GET", "/api/me/profile");
    expect(r.status).toBe(401);
    expect(await json(r)).toEqual({ error: "mfa_required" });
  });
});

describe("パスワードの変更 (/api/me/password)", () => {
  const NEW_PW = "new-password-0002";
  const change = (cl: Client, currentPassword: string, newPassword: string) =>
    send(cl, "POST", "/api/me/password", { currentPassword, newPassword });

  it("変えると新しいパスワードでログインでき、古いものは断られる。監査には変えたことだけを残す", async () => {
    const m = await mfaClient(e);
    const r = await change(m.cl, m.user.password, NEW_PW);
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ changed: true, ended: 0 });

    expect((await signInPassword(client(e), m.user.email, m.user.password)).status).toBe(401);
    // 新しいパスワードは通り、確認コードを求められる (確認コードの登録は変わらない)
    expect(await json(await signInPassword(client(e), m.user.email, NEW_PW))).toMatchObject({ twoFactorRedirect: true });

    expect(await auditOf(m.user.appUserId)).toEqual([
      { event: "account", method: "password.change", actor: m.user.appUserId, plugin_id: null },
    ]);
    // 行のどの列にも、前後のパスワードを残さない
    const rows = await e.DB.prepare("SELECT * FROM audit_log WHERE user_id = ?1").bind(m.user.appUserId).all();
    const flat = JSON.stringify(rows.results);
    expect(flat).not.toContain(NEW_PW);
    expect(flat).not.toContain(m.user.password);
  });

  it("ほかの端末のログインは終わり、この端末は確認コードを通ったまま残る", async () => {
    const m = await mfaClient(e);
    const other = await secondDevice(m);
    const before = await sessionsOf(m.cl);
    expect(before).toHaveLength(2);

    const r = await change(m.cl, m.user.password, NEW_PW);
    expect(await json(r)).toEqual({ changed: true, ended: 1 });
    expect(await viewerOf(other)).toBeNull();
    expect(await viewerOf(m.cl)).toMatchObject({ mfa: true, twoFactorEnabled: true, hasPassword: true });
    expect((await sessionsOf(m.cl)).map((s) => s.id)).toEqual([before.find((s) => s.current)!.id]);
    expect((await send(m.cl, "GET", "/api/my/plugins")).status).toBe(200);
  });

  it("長さの決まりの境目 (password-policy.ts の値) は通る", async () => {
    const m = await mfaClient(e);
    const longest = "x".repeat(PASSWORD_MAX);
    const shortest = "y".repeat(PASSWORD_MIN);
    expect((await change(m.cl, m.user.password, longest)).status).toBe(200);
    expect((await change(m.cl, longest, shortest)).status).toBe(200);
    expect(await json(await signInPassword(client(e), m.user.email, shortest))).toMatchObject({ twoFactorRedirect: true });
  });

  it("誤りは欄ごとの code で返し、パスワードは変わらない (失敗は監査に残さない)", async () => {
    const m = await mfaClient(e);
    const cases: [string, string, string][] = [
      ["wrong-password-9999", NEW_PW, "wrong_password"],
      ["", NEW_PW, "wrong_password"],
      ["x".repeat(PASSWORD_MAX + 1), NEW_PW, "wrong_password"],
      [m.user.password, "y".repeat(PASSWORD_MIN - 1), "password_too_short"],
      [m.user.password, "", "password_too_short"],
      [m.user.password, "y".repeat(PASSWORD_MAX + 1), "password_too_long"],
    ];
    for (const [cur, next, code] of cases) {
      const r = await change(m.cl, cur, next);
      expect(r.status, `${code} (${cur.length}/${next.length})`).toBe(400);
      expect(await json(r)).toEqual({ error: code });
    }
    // 本文の大きさの上限を超えたものは、Better Auth に渡さずに断る
    expect((await change(m.cl, m.user.password, "y".repeat(1025))).status).toBe(400);
    expect(await json(await signInPassword(client(e), m.user.email, m.user.password))).toMatchObject({ twoFactorRedirect: true });
    expect(await auditOf(m.user.appUserId)).toEqual([]);
  });

  it("Google でログインする人 (パスワードを持たない) は 409 no_password", async () => {
    const m = await mfaClient(e);
    await toGoogle(m.user.authUserId);
    const r = await change(m.cl, m.user.password, NEW_PW);
    expect(r.status).toBe(409);
    expect(await json(r)).toEqual({ error: "no_password" });
    expect(await auditOf(m.user.appUserId)).toEqual([]);
  });

  it("確認コードを通っていない session からは変えられない。Better Auth の経路は HTTP から 404", async () => {
    const u = await seedUser(e);
    const cl = client(e);
    expect((await signInPassword(cl, u.email, u.password)).status).toBe(200);

    const r = await change(cl, u.password, NEW_PW);
    expect(r.status).toBe(401);
    expect(await json(r)).toEqual({ error: "mfa_required" });
    const direct = await send(cl, "POST", "/api/auth/change-password", { currentPassword: u.password, newPassword: NEW_PW });
    expect(direct.status).toBe(404);
    expect((await signInPassword(client(e), u.email, u.password)).status).toBe(200);
  });

  it("確認コードを通った session でも、Better Auth の /change-password は 404 (末尾の / を付けても)", async () => {
    const m = await mfaClient(e);
    for (const path of ["/api/auth/change-password", "/api/auth/change-password/"]) {
      const r = await send(m.cl, "POST", path, { currentPassword: m.user.password, newPassword: NEW_PW, revokeOtherSessions: true });
      expect(r.status, path).toBe(404);
    }
    expect(await json(await signInPassword(client(e), m.user.email, m.user.password))).toMatchObject({ twoFactorRedirect: true });
    expect(await auditOf(m.user.appUserId)).toEqual([]);
  });
});

describe("本人のログイン (/api/me/sessions)", () => {
  it("いまの端末を先頭に、ログインした日時と期限だけを返す (token は返さない)", async () => {
    const m = await mfaClient(e);
    const other = await secondDevice(m);
    const list = await sessionsOf(m.cl);
    expect(list).toHaveLength(2);
    expect(list.map((s) => s.current)).toEqual([true, false]);
    for (const s of list) {
      expect(Object.keys(s).sort()).toEqual(["createdAt", "current", "expiresAt", "id"]);
      expect(s.expiresAt).toBeGreaterThan(Date.now());
    }
    // 別の端末から見ると、そちらが「いまの端末」
    expect((await sessionsOf(other)).find((s) => s.current)?.id).toBe(list[1]!.id);
    // 一覧を見ただけでは監査に残さない (接続の一覧と違い、KV を使わない)
    expect(await auditOf(m.user.appUserId)).toEqual([]);
  });

  it("ほかの端末のログインを終わらせると、その端末は 401 になり、監査に 1 行残る", async () => {
    const m = await mfaClient(e);
    const other = await secondDevice(m);
    const target = (await sessionsOf(m.cl)).find((s) => !s.current)!;

    const r = await send(m.cl, "DELETE", `/api/me/sessions/${target.id}`);
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ revoked: true });
    expect(await viewerOf(other)).toBeNull();
    expect((await send(m.cl, "GET", "/api/my/plugins")).status).toBe(200);
    expect(await auditOf(m.user.appUserId)).toEqual([
      { event: "account", method: "session.revoke", actor: m.user.appUserId, plugin_id: null },
    ]);

    // もう無い・形の違う id は 404 で、監査は増えない
    for (const id of [target.id, "x".repeat(65)]) {
      const nf = await send(m.cl, "DELETE", `/api/me/sessions/${id}`);
      expect(nf.status, id).toBe(404);
      expect(await json(nf)).toEqual({ error: "not_found" });
    }
    expect(await auditOf(m.user.appUserId)).toHaveLength(1);
  });

  it("いまの端末のログインは 409 で断る (ログアウトを使う)。別の人のログインは 404 で消さない", async () => {
    const m = await mfaClient(e);
    const mine = (await sessionsOf(m.cl))[0]!;
    const cur = await send(m.cl, "DELETE", `/api/me/sessions/${mine.id}`);
    expect(cur.status).toBe(409);
    expect(await json(cur)).toEqual({ error: "current_session" });
    expect(await viewerOf(m.cl)).toMatchObject({ mfa: true });

    const stranger = await mfaClient(e);
    const nf = await send(stranger.cl, "DELETE", `/api/me/sessions/${mine.id}`);
    expect(nf.status).toBe(404);
    expect(await viewerOf(m.cl)).toMatchObject({ mfa: true });
    expect(await auditOf(m.user.appUserId)).toEqual([]);
    expect(await auditOf(stranger.user.appUserId)).toEqual([]);
  });

  it("確認コードを登録し直す (disable → enable → verify-totp)。途中でも mfa の印は残り、画面から追い出されない", async () => {
    const m = await mfaClient(e);
    const off = await send(m.cl, "POST", "/api/auth/two-factor/disable", { password: m.user.password });
    expect(off.status).toBe(200);
    // 前の鍵は消えたが、この端末のログインは mfa 済みのまま (アカウントの画面で登録を続けられる)
    expect(await viewerOf(m.cl)).toMatchObject({ mfa: true, twoFactorEnabled: false });
    expect((await send(m.cl, "GET", "/api/me/sessions")).status).toBe(200);

    const secret = await enrollTotp(m.cl, m.user.password);
    expect(secret).not.toBe(m.secret);
    expect(await viewerOf(m.cl)).toMatchObject({ mfa: true, twoFactorEnabled: true });

    // 次のログインは新しい鍵の 6 桁で通る
    const next = client(e);
    expect(await json(await signInPassword(next, m.user.email, m.user.password))).toMatchObject({ twoFactorRedirect: true });
    expect((await verifyTotp(next, secret)).status).toBe(200);
    expect(await viewerOf(next)).toMatchObject({ mfa: true });
  });
});

describe("管理者が member のログインを終わらせる (DELETE /api/users/:id/sessions)", () => {
  it("全部の端末のログインを終わらせて数を返し、監査に 1 行残す。もう無ければ 0 で、監査は増えない", async () => {
    const m = await mfaClient(e);
    const other = await secondDevice(m);
    const r = await send(admin.cl, "DELETE", `/api/users/${m.user.appUserId}/sessions`);
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ ended: 2 });
    expect(await viewerOf(m.cl)).toBeNull();
    expect(await viewerOf(other)).toBeNull();
    expect(await auditOf(m.user.appUserId)).toEqual([
      { event: "admin", method: "session.revoke", actor: admin.user.appUserId, plugin_id: null },
    ]);

    expect(await json(await send(admin.cl, "DELETE", `/api/users/${m.user.appUserId}/sessions`))).toEqual({ ended: 0 });
    expect(await auditOf(m.user.appUserId)).toHaveLength(1);
    // 停止とは違い、許可リストの状態は変えない (もう一度ログインできる)
    const back = client(e);
    expect(await json(await signInPassword(back, m.user.email, m.user.password))).toMatchObject({ twoFactorRedirect: true });
  });

  it("管理者は対象にできず (409)、知らない人は 404。member は呼べない (403)", async () => {
    const self = await send(admin.cl, "DELETE", `/api/users/${admin.user.appUserId}/sessions`);
    expect(self.status).toBe(409);
    expect(await json(self)).toEqual({ error: "admin_target" });
    expect(await viewerOf(admin.cl)).toMatchObject({ mfa: true });
    expect((await send(admin.cl, "DELETE", "/api/users/u-nobody/sessions")).status).toBe(404);

    const m = await mfaClient(e);
    for (const [method, path] of [
      ["DELETE", `/api/users/${m.user.appUserId}/sessions`],
      ["GET", `/api/users/${m.user.appUserId}/connections`],
      ["DELETE", `/api/users/${m.user.appUserId}/connections/g1`],
    ] as const) {
      const r = await send(m.cl, method, path);
      expect(r.status, `${method} ${path}`).toBe(403);
    }
  });

  it("ログインしていない・確認コードがまだの人は、自分の一覧も読めない (401)", async () => {
    expect((await send(client(e), "GET", "/api/me/sessions")).status).toBe(401);
    expect((await send(client(e), "GET", "/api/me/connections")).status).toBe(401);
    const m = await mfaClient(e);
    const half = client(e);
    await signInPassword(half, m.user.email, m.user.password);
    const r = await send(half, "GET", "/api/me/sessions");
    expect(r.status).toBe(401);
  });
});

describe("MCP で届かないもの (excluded)", () => {
  const c = catalog.plugins.find((p) => p.slug === S1)!;

  it("GET /api/plugins/:slug は種類と届け方の組ごとの件数と、目録の理由を返す", async () => {
    const spec = await json<{ excluded: { kind: string; via: string; files: number; reasons: string[] }[] }>(
      await send(admin.cl, "GET", `/api/plugins/${S1}`),
    );
    const total = c.excluded.reduce((n, x) => n + (x.files ?? 1), 0);
    expect(spec.excluded.reduce((n, x) => n + x.files, 0)).toBe(total);
    for (const g of spec.excluded) {
      const own = c.excluded.filter((x) => x.kind === g.kind && x.via === g.via);
      expect(own.length, `${g.kind}/${g.via}`).toBeGreaterThan(0);
      // 理由は目録の値を重ねずに持つ (空の理由は出さない)
      expect(g.reasons).toEqual([...new Set(own.map((x) => x.reason).filter((x) => x !== ""))]);
    }
  });

  it("GET /api/my/plugins/:slug は、目録の excluded の項目を選んで写す", async () => {
    const m = await mfaClient(e);
    const grid = await json<{ plugins: { slug: string; published: boolean }[] }>(await send(admin.cl, "GET", "/api/grants"));
    const wasPublished = grid.plugins.find((p) => p.slug === S1)?.published ?? false;
    await send(admin.cl, "POST", "/api/grants/bulk", { grant: [{ userId: m.user.appUserId, slug: S1 }] });
    await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: true });
    try {
      const d = await json<{ excluded: Record<string, unknown>[] }>(await send(m.cl, "GET", `/api/my/plugins/${S1}`));
      expect(d.excluded).toEqual(
        c.excluded.map((x) => ({
          path: x.path,
          kind: x.kind,
          via: x.via,
          reason: x.reason,
          ...(x.files === undefined ? {} : { files: x.files }),
        })),
      );
    } finally {
      await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: wasPublished });
    }
  });
});

// --- 本人が直す名前と所属、メールアドレスの変更 (docs/personal-data.md 1・1b) ------------------------------------

const PROFILE = { name: "山本 花", org: "開発部" };

/** 監査の行を丸ごと文字にする (メールアドレス・名前が紛れ込んでいないかを見る)。 */
async function auditText(userId: string): Promise<string> {
  const r = await e.DB.prepare("SELECT * FROM audit_log WHERE user_id = ?1 OR actor = ?1").bind(userId).all();
  return JSON.stringify(r.results);
}

async function expectError(p: Promise<Response>, status: number, error: string): Promise<void> {
  const r = await p;
  expect(r.status).toBe(status);
  expect(await json(r)).toEqual({ error });
}

describe("本人が名前と所属を直す (PATCH /api/me/profile)", () => {
  it("未登録の人も入れられ、/api/me/profile に出る。監査は event=account・actor=本人で、値は残さない", async () => {
    const m = await mfaClient(e);
    const r = await send(m.cl, "PATCH", "/api/me/profile", { name: "  山本　 花 ", org: "開発部" });
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ changed: true, ...PROFILE });
    expect(await json(await send(m.cl, "GET", "/api/me/profile"))).toMatchObject(PROFILE);
    // 同じ値なら変わらず、監査も増えない
    expect(await json(await send(m.cl, "PATCH", "/api/me/profile", PROFILE))).toEqual({ changed: false, ...PROFILE });
    expect(await auditOf(m.user.appUserId)).toEqual([
      { event: "account", method: "user.profile", actor: m.user.appUserId, plugin_id: null },
    ]);
    const text = await auditText(m.user.appUserId);
    expect(text).not.toContain("山本");
    expect(text).not.toContain("開発部");
  });

  it("検査は管理者が直すときと同じ (normalizeProfile)。確認コードの前の session からは直せない", async () => {
    const m = await mfaClient(e);
    await expectError(send(m.cl, "PATCH", "/api/me/profile", { name: " ", org: "開発部" }), 400, "invalid_name");
    await expectError(send(m.cl, "PATCH", "/api/me/profile", { name: "山本\t花", org: "開発部" }), 400, "invalid_name");
    await expectError(send(m.cl, "PATCH", "/api/me/profile", { name: "山本 花", org: "部".repeat(81) }), 400, "invalid_org");
    expect(await auditOf(m.user.appUserId)).toEqual([]);

    const u = await seedUser(e);
    const cl = client(e);
    expect((await signInPassword(cl, u.email, u.password)).status).toBe(200);
    await expectError(send(cl, "PATCH", "/api/me/profile", PROFILE), 401, "mfa_required");
    const row = await e.DB.prepare("SELECT name, org FROM users WHERE id = ?1").bind(u.appUserId).first();
    expect(row).toEqual({ name: null, org: null });
  });
});

interface AuthState {
  email: string;
  emailVerified: number;
  providers: string[];
  twoFactor: number;
  sessions: number;
}

/** Better Auth の側の、その人の行 (user・account・twoFactor・session)。 */
async function authState(authUserId: string): Promise<AuthState> {
  const [u, a, t, s] = await e.DB.batch([
    e.DB.prepare('SELECT email, emailVerified FROM "user" WHERE id = ?1').bind(authUserId),
    e.DB.prepare('SELECT providerId FROM "account" WHERE userId = ?1 ORDER BY providerId').bind(authUserId),
    e.DB.prepare('SELECT COUNT(*) AS n FROM "twoFactor" WHERE userId = ?1').bind(authUserId),
    e.DB.prepare('SELECT COUNT(*) AS n FROM "session" WHERE userId = ?1').bind(authUserId),
  ]);
  const user = u!.results[0] as { email: string; emailVerified: number };
  return {
    email: user.email,
    emailVerified: user.emailVerified,
    providers: (a!.results as { providerId: string }[]).map((r) => r.providerId),
    twoFactor: (t!.results[0] as { n: number }).n,
    sessions: (s!.results[0] as { n: number }).n,
  };
}

async function appEmail(userId: string): Promise<string | undefined> {
  const r = await e.DB.prepare("SELECT email FROM users WHERE id = ?1").bind(userId).first<{ email: string }>();
  return r?.email;
}

/** password の行に加えて、Google の行も持つ人にする (accountId は Google の利用者番号に当たる)。 */
async function addGoogle(authUserId: string): Promise<void> {
  const now = new Date().toISOString();
  await e.DB.prepare(
    `INSERT INTO "account" (id, accountId, providerId, userId, createdAt, updatedAt) VALUES (?1, ?2, 'google', ?3, ?4, ?4)`,
  )
    .bind(`acc-${crypto.randomUUID()}`, `g-${crypto.randomUUID()}`, authUserId, now)
    .run();
}

/** 許可リストに無い、ログインの仕組みだけの行 (許可リストから外れた人の名残に当たる)。返すのは id。 */
async function orphanAuthUser(email: string): Promise<string> {
  const id = `au-${crypto.randomUUID()}`;
  const now = new Date().toISOString();
  await e.DB.prepare(`INSERT INTO "user" (id, name, email, emailVerified, createdAt, updatedAt) VALUES (?1, ?2, ?2, 1, ?3, ?3)`)
    .bind(id, email, now)
    .run();
  return id;
}

const emailAudit = async (userId: string) =>
  (await auditOf(userId)).filter((x) => x.method.startsWith("email.")).map((x) => [x.event, x.method, x.actor]);

describe("メールアドレスの変更の申請 (本人、/api/me/email-change)", () => {
  it("小文字にそろえて持ち、もう一度出すと置き換える。同じアドレスでは何も変えない。取り下げると消える", async () => {
    const m = await mfaClient(e);
    const id = m.user.appUserId;
    expect(await json(await send(m.cl, "GET", "/api/me/email-change"))).toEqual({ request: null });

    const to = uniqueEmail("next");
    const r = await send(m.cl, "POST", "/api/me/email-change", { newEmail: `  ${to.toUpperCase()} ` });
    expect(r.status).toBe(200);
    const first = await json<{ changed: boolean; request: { newEmail: string; createdAt: number } }>(r);
    expect(first).toEqual({ changed: true, request: { newEmail: to, createdAt: expect.any(Number) } });
    expect(await json(await send(m.cl, "GET", "/api/me/email-change"))).toEqual({ request: first.request });
    expect(await json(await send(m.cl, "POST", "/api/me/email-change", { newEmail: to }))).toEqual({
      changed: false,
      request: first.request,
    });

    const to2 = uniqueEmail("next");
    expect(await json(await send(m.cl, "POST", "/api/me/email-change", { newEmail: to2 }))).toMatchObject({
      changed: true,
      request: { newEmail: to2 },
    });
    expect(await json(await send(m.cl, "DELETE", "/api/me/email-change"))).toEqual({ cancelled: true });
    expect(await json(await send(m.cl, "DELETE", "/api/me/email-change"))).toEqual({ cancelled: false });
    expect(await json(await send(m.cl, "GET", "/api/me/email-change"))).toEqual({ request: null });

    // 申請だけでは許可リストは変わらない
    expect(await appEmail(id)).toBe(m.user.email.toLowerCase());
    expect(await emailAudit(id)).toEqual([
      ["account", "email.request", id],
      ["account", "email.request", id],
      ["account", "email.cancel", id],
    ]);
    // 監査にはアドレスを書かない (新しいものも、今のものも)
    expect(await auditText(id)).not.toContain("@");
  });

  it("今と同じは 400 same_email、許可リストかログインの仕組みにあれば 409 exists、ほかの人が申請中なら 409 taken", async () => {
    const m = await mfaClient(e);
    const other = await mfaClient(e);
    const post = (cl: Client, newEmail: string) => send(cl, "POST", "/api/me/email-change", { newEmail });
    await expectError(post(m.cl, m.user.email.toUpperCase()), 400, "same_email");
    await expectError(post(m.cl, other.user.email), 409, "exists");
    const orphan = uniqueEmail("orphan");
    await orphanAuthUser(orphan);
    await expectError(post(m.cl, orphan), 409, "exists");
    const wanted = uniqueEmail("wanted");
    expect((await post(other.cl, wanted)).status).toBe(200);
    await expectError(post(m.cl, wanted), 409, "taken");
    await expectError(post(m.cl, "not-an-email"), 400, "invalid_email");

    expect(await json(await send(m.cl, "GET", "/api/me/email-change"))).toEqual({ request: null });
    expect(await emailAudit(m.user.appUserId)).toEqual([]);
    await expectError(send(client(e), "GET", "/api/me/email-change"), 401, "unauthenticated");
  });
});

describe("メールアドレスの変更の承認と却下 (管理者、/api/users/email-changes)", () => {
  it("承認の batch は users と \"user\" の email をそろえ、Google の行だけを消す。password・確認コード・session・権限・接続は残る", async () => {
    const m = await mfaClient(e);
    const id = m.user.appUserId;
    const auth = m.user.authUserId!;
    const old = m.user.email.toLowerCase();
    await addGoogle(auth);
    expect((await send(admin.cl, "POST", "/api/grants/bulk", { grant: [{ userId: id, slug: S1 }] })).status).toBe(200);
    // MCP の接続は KV の grant で、鍵は users.id (変わらない)
    const grantKey = `grant:${id}:g-${crypto.randomUUID()}`;
    await e.OAUTH_KV.put(grantKey, JSON.stringify({ userId: id }));
    const before = await authState(auth);
    expect(before).toMatchObject({ email: old, emailVerified: 1, providers: ["credential", "google"], twoFactor: 1, sessions: 1 });
    const grantsOf = async () =>
      (await e.DB.prepare("SELECT COUNT(*) AS n FROM grants WHERE user_id = ?1").bind(id).first<{ n: number }>())?.n;
    expect(await grantsOf()).toBe(1);

    const to = uniqueEmail("moved");
    expect((await send(m.cl, "POST", "/api/me/email-change", { newEmail: to })).status).toBe(200);
    const list = await json<{ requests: unknown[] }>(await send(admin.cl, "GET", "/api/users/email-changes"));
    expect(list.requests).toContainEqual({
      userId: id,
      email: old,
      newEmail: to,
      name: null,
      org: null,
      role: "member",
      createdAt: expect.any(Number),
    });

    const r = await send(admin.cl, "POST", `/api/users/${id}/email-change/approve`);
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ approved: true, email: to });

    // 1. 許可リストと Better Auth の user の両方が新しいアドレス (emailVerified は 1 のまま。Google の暗黙の結び付けに要る)
    expect(await appEmail(id)).toBe(to);
    // 2. Google の行だけが消え、3. password の行・確認コード・session は残る
    expect(await authState(auth)).toEqual({ ...before, email: to, providers: ["credential"] });
    expect(await grantsOf()).toBe(1);
    expect(await e.OAUTH_KV.get(grantKey)).not.toBeNull();
    expect(await json(await send(m.cl, "GET", "/api/users/email-changes"))).toEqual({ error: "forbidden" });

    // いまのログインは続き、新しいアドレスで見える
    expect(await json(await send(m.cl, "GET", "/api/me/profile"))).toMatchObject({ email: to, logins: ["password"] });
    expect(await json(await send(m.cl, "GET", "/api/me/email-change"))).toEqual({ request: null });
    // 次のログインは新しいアドレスで、確認コードはそのまま。古いアドレスでは入れない
    const next = client(e);
    expect(await json(await signInPassword(next, to, m.user.password))).toMatchObject({ twoFactorRedirect: true });
    expect((await verifyTotp(next, m.secret)).status).toBe(200);
    expect((await signInPassword(client(e), old, m.user.password)).status).toBe(401);

    expect(await emailAudit(id)).toEqual([
      ["account", "email.request", id],
      ["admin", "email.approve", admin.user.appUserId],
    ]);
    expect(await auditText(id)).not.toContain("@");
    expect((await json<{ requests: { userId: string }[] }>(await send(admin.cl, "GET", "/api/users/email-changes"))).requests).not.toContainEqual(
      expect.objectContaining({ userId: id }),
    );
  });

  it("承認の時点で新しいアドレスが \"user\" か users にあれば 409 exists で、batch は何も変えない", async () => {
    const m = await mfaClient(e);
    const id = m.user.appUserId;
    const auth = m.user.authUserId!;
    await addGoogle(auth);
    const to = uniqueEmail("clash");
    expect((await send(m.cl, "POST", "/api/me/email-change", { newEmail: to })).status).toBe(200);
    const snapshot = async () => ({
      app: await appEmail(id),
      auth: await authState(auth),
      request: await json(await send(m.cl, "GET", "/api/me/email-change")),
      audit: await emailAudit(id),
    });
    const before = await snapshot();
    const approve = () => send(admin.cl, "POST", `/api/users/${id}/email-change/approve`);

    // ログインの仕組みにだけ、同じアドレスの行が入った
    const orphan = await orphanAuthUser(to);
    await expectError(approve(), 409, "exists");
    expect(await snapshot()).toEqual(before);
    await e.DB.prepare('DELETE FROM "user" WHERE id = ?1').bind(orphan).run();

    // 許可リストに、同じアドレスの人を管理者が足した
    expect((await send(admin.cl, "POST", "/api/users", { email: to, ...PROFILE })).status).toBe(201);
    await expectError(approve(), 409, "exists");
    expect(await snapshot()).toEqual(before);
  });

  it("管理者本人の申請も承認でき、両方の email が変わる (member に絞る AUTH_USER_IDS を使わない)", async () => {
    const a2 = await mfaClient(e, { role: "admin" });
    const id = a2.user.appUserId;
    const to = uniqueEmail("admin-moved");
    expect((await send(a2.cl, "POST", "/api/me/email-change", { newEmail: to })).status).toBe(200);
    expect((await send(a2.cl, "POST", `/api/users/${id}/email-change/approve`)).status).toBe(200);
    expect(await appEmail(id)).toBe(to);
    expect((await authState(a2.user.authUserId!)).email).toBe(to);
    expect(await json(await send(a2.cl, "GET", "/api/me/profile"))).toMatchObject({ email: to, role: "admin" });
    expect(await emailAudit(id)).toEqual([
      ["account", "email.request", id],
      ["admin", "email.approve", id],
    ]);
  });

  it("一覧・承認・却下は管理者だけ (member は 403)。却下すると申請だけが消え、もう一度は 404", async () => {
    const m = await mfaClient(e);
    const id = m.user.appUserId;
    const to = uniqueEmail("nope");
    expect((await send(m.cl, "POST", "/api/me/email-change", { newEmail: to })).status).toBe(200);
    const approvePath = `/api/users/${id}/email-change/approve`;
    const rejectPath = `/api/users/${id}/email-change/reject`;
    for (const [method, path] of [
      ["GET", "/api/users/email-changes"],
      ["POST", approvePath],
      ["POST", rejectPath],
    ] as const) {
      await expectError(send(m.cl, method, path), 403, "forbidden");
    }
    expect(await json(await send(m.cl, "GET", "/api/me/email-change"))).toMatchObject({ request: { newEmail: to } });

    expect(await json(await send(admin.cl, "POST", rejectPath))).toEqual({ rejected: true });
    expect(await json(await send(m.cl, "GET", "/api/me/email-change"))).toEqual({ request: null });
    expect(await appEmail(id)).toBe(m.user.email.toLowerCase());
    await expectError(send(admin.cl, "POST", rejectPath), 404, "not_found");
    await expectError(send(admin.cl, "POST", approvePath), 404, "not_found");
    expect(await emailAudit(id)).toEqual([
      ["account", "email.request", id],
      ["admin", "email.reject", admin.user.appUserId],
    ]);
  });
});
