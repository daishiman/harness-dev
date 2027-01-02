// /api/* を HTTP として確かめる: 入口の検査 (CSRF・認証・TOTP・管理者)、ログインの流れ、管理の 6 操作の配線。
import { beforeAll, describe, expect, it } from "vitest";
import { totpFromBase32 } from "../../seed/otp.ts";
import catalog from "../../build/bundles/catalog.js";
import { testEnv } from "../mcp/helpers.ts";
import {
  type Client,
  client,
  enrollTotp,
  json,
  mfaClient,
  send,
  seedUser,
  signInPassword,
  uniqueEmail,
  verifyTotp,
} from "./helpers.ts";

const e = testEnv();
const [S1, S2] = catalog.plugins.map((p) => p.slug) as [string, string];
/** 追加の必須項目 (名前と所属)。値は架空。 */
const WHO = { name: "石井 誠", org: "開発部" };

async function count(sql: string, ...binds: unknown[]): Promise<number> {
  const r = await e.DB.prepare(sql).bind(...binds).first<{ n: number }>();
  return r?.n ?? 0;
}

async function viewerOf(cl: Client) {
  const r = await send(cl, "GET", "/api/session");
  return (await json<{ viewer: null | { email: string; role: string; mfa: boolean; twoFactorEnabled: boolean; hasPassword: boolean } }>(r))
    .viewer;
}

/** いまの code とは違う 6 桁 (間違いの code)。 */
async function wrongCode(secret: string): Promise<string> {
  const ok = await totpFromBase32(secret);
  return ok.replace(/^./, (d) => String((Number(d) + 5) % 10));
}

let admin: Awaited<ReturnType<typeof mfaClient>>;

beforeAll(async () => {
  // password の hash (scrypt) は遅いので、管理者は 1 回だけ作って使い回す。
  admin = await mfaClient(e, { role: "admin" });
});

describe("入口の検査", () => {
  it("匿名の /api/session は viewer:null と使えるログインの方法を返し、cache させない", async () => {
    const r = await send(client(e), "GET", "/api/session");
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ viewer: null, login: { google: false, password: true } });
    expect(r.headers.get("Cache-Control")).toBe("no-store");
    expect(r.headers.get("X-Content-Type-Options")).toBe("nosniff");
  });

  it("知らない経路は JSON の 404 (SPA の HTML を返さない)", async () => {
    const r = await send(admin.cl, "GET", "/api/no-such-route");
    expect(r.status).toBe(404);
    expect(await json(r)).toEqual({ error: "not_found" });
    expect(r.headers.get("Cache-Control")).toBe("no-store");
  });

  it("ログインしていない要求は 401 で、DB は変わらない", async () => {
    const before = await count("SELECT COUNT(*) AS n FROM users");
    const anon = client(e);
    for (const [m, p] of [
      ["GET", "/api/grants"],
      ["GET", "/api/my/plugins"],
      ["GET", `/api/my/plugins/${S1}`],
      ["POST", "/api/users"],
      ["POST", "/api/grants/bulk"],
      ["GET", `/api/plugins/${S1}`],
      ["PUT", "/api/users/x/profile"],
    ] as const) {
      const r = await send(anon, m, p, { email: uniqueEmail("anon"), ...WHO });
      expect(r.status, `${m} ${p}`).toBe(401);
      expect(await json(r)).toEqual({ error: "unauthenticated" });
    }
    expect(await count("SELECT COUNT(*) AS n FROM users")).toBe(before);
  });

  it("CSRF: Origin が無い・違う、本文が JSON でない状態変更は、管理者でも 403 で何も書かない", async () => {
    const email = uniqueEmail("csrf");
    const cases = [
      { origin: null },
      { origin: "https://evil.example" },
      { contentType: "text/plain" },
      { contentType: null },
    ];
    for (const opts of cases) {
      const r = await send(admin.cl, "POST", "/api/users", { email, ...WHO }, opts);
      expect(r.status, JSON.stringify(opts)).toBe(403);
      expect(await json(r)).toEqual({ error: "csrf" });
    }
    expect(await count("SELECT COUNT(*) AS n FROM users WHERE email = ?1", email)).toBe(0);
  });

  it("本文が大きすぎる (413)・JSON でない・形が違う (400)", async () => {
    const big = await send(admin.cl, "POST", "/api/users", undefined, { raw: JSON.stringify({ email: "x".repeat(300 * 1024) }) });
    expect(big.status).toBe(413);
    expect(await json(big)).toEqual({ error: "too_large" });

    const bad = await send(admin.cl, "POST", "/api/users", undefined, { raw: "{not json" });
    expect(bad.status).toBe(400);
    expect(await json(bad)).toEqual({ error: "invalid_json" });

    const shape = await send(admin.cl, "POST", "/api/users", { email: 42, ...WHO });
    expect(shape.status).toBe(400);
    expect(await json(shape)).toMatchObject({ error: "invalid_input", detail: ["email"] });
    // 名前と所属は必須 (無い項目の名前を detail に返す)
    const noWho = await send(admin.cl, "POST", "/api/users", { email: uniqueEmail("no-who") });
    expect(noWho.status).toBe(400);
    expect(await json(noWho)).toMatchObject({ error: "invalid_input", detail: ["name", "org"] });

    const q = await send(admin.cl, "GET", "/api/usage?days=0");
    expect(q.status).toBe(400);
    expect(await json(q)).toMatchObject({ error: "invalid_query" });
  });
});

describe("ログインと TOTP", () => {
  it("password → mfa_required → 登録 (backup code なし) → 確認 → 使える。次のログインは TOTP を求める", async () => {
    const user = await seedUser(e);
    const cl = client(e);
    expect((await signInPassword(cl, user.email, user.password)).status).toBe(200);
    expect(await viewerOf(cl)).toMatchObject({ email: user.email, role: "member", mfa: false, twoFactorEnabled: false, hasPassword: true });

    const before = await send(cl, "GET", "/api/my/plugins");
    expect(before.status).toBe(401);
    expect(await json(before)).toEqual({ error: "mfa_required" });

    const enable = await send(cl, "POST", "/api/auth/two-factor/enable", { password: user.password });
    expect(enable.status).toBe(200);
    const body = await json<{ totpURI: string; backupCodes?: unknown }>(enable);
    expect(Object.keys(body)).toEqual(["totpURI"]);
    expect(body.totpURI).toMatch(/^otpauth:\/\/totp\//);
    const secret = new URL(body.totpURI).searchParams.get("secret")!;

    // 確認の前は、まだ登録されていない (間違いの code では有効にならない)。
    const miss = await send(cl, "POST", "/api/auth/two-factor/verify-totp", { code: await wrongCode(secret) });
    expect(miss.status).not.toBe(200);
    expect(await viewerOf(cl)).toMatchObject({ mfa: false, twoFactorEnabled: false });

    expect((await verifyTotp(cl, secret)).status).toBe(200);
    expect(await viewerOf(cl)).toMatchObject({ mfa: true, twoFactorEnabled: true });
    const mine = await send(cl, "GET", "/api/my/plugins");
    expect(mine.status).toBe(200);
    expect(await json(mine)).toEqual({ plugins: [] });

    // 2 回目: password だけでは session ができない (twoFactorRedirect)。
    const cl2 = client(e);
    const r2 = await signInPassword(cl2, user.email, user.password);
    expect(r2.status).toBe(200);
    expect(await json(r2)).toMatchObject({ twoFactorRedirect: true });
    expect(await viewerOf(cl2)).toBeNull();
    expect((await send(cl2, "POST", "/api/auth/two-factor/verify-totp", { code: await wrongCode(secret) })).status).not.toBe(200);
    expect(await viewerOf(cl2)).toBeNull();
    expect((await verifyTotp(cl2, secret)).status).toBe(200);
    expect(await viewerOf(cl2)).toMatchObject({ mfa: true });
  });

  it("member は管理 API で 403、自分のプラグインは 200", async () => {
    const m = await mfaClient(e);
    for (const [method, path] of [
      ["GET", "/api/grants"],
      ["GET", "/api/audit"],
      ["GET", "/api/usage"],
      ["POST", "/api/users"],
      ["PUT", `/api/plugins/${S1}`],
      ["GET", `/api/plugins/${S1}`],
      ["PUT", `/api/users/${m.user.appUserId}/profile`],
    ] as const) {
      const r = await send(m.cl, method, path, { email: uniqueEmail("x"), published: true, ...WHO });
      expect(r.status, `${method} ${path}`).toBe(403);
      expect(await json(r)).toEqual({ error: "forbidden" });
    }
    expect((await send(m.cl, "GET", "/api/my/plugins")).status).toBe(200);
  });

  it("許可リストに無い人・停止中の人はログインできない", async () => {
    const gone = await seedUser(e);
    await e.DB.prepare("DELETE FROM users WHERE id = ?1").bind(gone.appUserId).run();
    const c1 = client(e);
    expect((await signInPassword(c1, gone.email, gone.password)).status).not.toBe(200);
    expect(await viewerOf(c1)).toBeNull();

    const sus = await seedUser(e, { status: "suspended" });
    const c2 = client(e);
    expect((await signInPassword(c2, sus.email, sus.password)).status).not.toBe(200);
    expect(await viewerOf(c2)).toBeNull();
  });

  it("本番の origin では password のログインが無効で、cookie も付かない", async () => {
    const prod = testEnv({ PUBLIC_ORIGIN: "https://mcp.example.com" });
    const s = await send(client(prod), "GET", "/api/session");
    expect(await json(s)).toMatchObject({ login: { google: false, password: false } });
    const u = await seedUser(prod);
    const cl = client(prod);
    const r = await signInPassword(cl, u.email, u.password);
    expect(r.status).not.toBe(200);
    expect(cl.jar.names()).toEqual([]);
  });
});

describe("管理の操作 (HTTP)", () => {
  it("利用者の追加 → 権限の付与 → 公開 → 利用者の画面に出る → 元に戻す", async () => {
    // 追加 (201) と重複 (409)
    const m = await mfaClient(e);
    const add = await send(admin.cl, "POST", "/api/users", { email: uniqueEmail("added").toUpperCase(), ...WHO });
    expect(add.status).toBe(201);
    const added = (await json<{ user: { id: string; email: string; name: string; org: string } }>(add)).user;
    expect(added.email).toBe(added.email.toLowerCase());
    expect(added).toMatchObject(WHO);
    const dup = await send(admin.cl, "POST", "/api/users", { email: added.email, ...WHO });
    expect(dup.status).toBe(409);
    expect(await json(dup)).toEqual({ error: "exists" });

    // 付与
    const bulk = await send(admin.cl, "POST", "/api/grants/bulk", {
      grant: [
        { userId: m.user.appUserId, slug: S1 },
        { userId: added.id, slug: S1 },
      ],
    });
    expect(bulk.status).toBe(200);
    const b = await json<{ granted: { userId: string; slug: string }[]; revoked: unknown[]; corr: string }>(bulk);
    expect(b.granted).toHaveLength(2);
    expect(b.revoked).toEqual([]);
    expect(b.corr).toMatch(/^[0-9a-f]{16}$/);
    expect(await count("SELECT COUNT(*) AS n FROM audit_log WHERE corr = ?1 AND actor = ?2", b.corr, admin.user.appUserId)).toBe(2);

    // 非公開のうちは利用者の画面に出ない
    await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: false });
    expect(await json(await send(m.cl, "GET", "/api/my/plugins"))).toEqual({ plugins: [] });
    const pub = await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: true });
    expect(await json(pub)).toEqual({ changed: true });
    const mine = await json<{ plugins: { slug: string; url: string; claudeCommand: string }[] }>(
      await send(m.cl, "GET", "/api/my/plugins"),
    );
    expect(mine.plugins.map((p) => p.slug)).toEqual([S1]);
    expect(mine.plugins[0]!.url).toBe(`http://localhost:5173/${S1}/mcp`);

    // 一覧 (格子) に反映されている
    const grid = await json<{ users: { id: string }[]; plugins: { slug: string; published: boolean }[]; grants: { userId: string; slug: string }[] }>(
      await send(admin.cl, "GET", "/api/grants"),
    );
    expect(grid.users[0]!.id).toBe(admin.user.appUserId); // 管理者が先頭
    expect(grid.plugins.find((p) => p.slug === S1)).toMatchObject({ published: true });
    expect(grid.grants).toEqual(expect.arrayContaining([{ userId: m.user.appUserId, slug: S1 }]));

    // 元に戻す (返ってきた組の逆を送る)
    const undo = await send(admin.cl, "POST", "/api/grants/bulk", { grant: b.revoked, revoke: b.granted });
    expect((await json<{ revoked: unknown[] }>(undo)).revoked).toHaveLength(2);
    expect(await json(await send(m.cl, "GET", "/api/my/plugins"))).toEqual({ plugins: [] });
  });

  it("一括の誤り (一覧に無いプラグイン・知らない利用者・付与と取消の重なり) は 400 で、何も書かない", async () => {
    const before = await count("SELECT COUNT(*) AS n FROM audit_log");
    const cases: [unknown, string][] = [
      [{ grant: [{ userId: admin.user.appUserId, slug: "no-such-plugin" }] }, "unknown_plugin"],
      [{ grant: [{ userId: "u-nobody", slug: S2 }] }, "unknown_user"],
      [{ grant: [{ userId: "u-x", slug: S2 }], revoke: [{ userId: "u-x", slug: S2 }] }, "conflict"],
      [{ grant: [{ userId: "u-x", slug: "Bad Slug" }] }, "invalid_input"],
    ];
    for (const [body, code] of cases) {
      const r = await send(admin.cl, "POST", "/api/grants/bulk", body);
      expect(r.status, code).toBe(400);
      expect(await json(r)).toMatchObject({ error: code });
    }
    expect(await count("SELECT COUNT(*) AS n FROM audit_log")).toBe(before);
  });

  it("管理者を対象にした削除・停止・TOTP のやり直しは 409、知らない人は 404", async () => {
    const id = admin.user.appUserId;
    for (const [m, p, body] of [
      ["DELETE", `/api/users/${id}`, {}],
      ["PATCH", `/api/users/${id}`, { status: "suspended" }],
      ["POST", `/api/users/${id}/reset-totp`, {}],
    ] as const) {
      const r = await send(admin.cl, m, p, body);
      expect(r.status, `${m} ${p}`).toBe(409);
      expect(await json(r)).toEqual({ error: "admin_target" });
    }
    const nf = await send(admin.cl, "DELETE", "/api/users/u-nobody");
    expect(nf.status).toBe(404);
    expect((await send(admin.cl, "PUT", "/api/plugins/no-such-plugin", { published: true })).status).toBe(404);
    expect(await viewerOf(admin.cl)).toMatchObject({ role: "admin", mfa: true });
  });

  it("停止すると session が消え、再開するまでログインできない", async () => {
    const m = await mfaClient(e);
    const sus = await send(admin.cl, "PATCH", `/api/users/${m.user.appUserId}`, { status: "suspended" });
    expect(await json(sus)).toEqual({ changed: true });
    const after = await send(m.cl, "GET", "/api/my/plugins");
    expect(after.status).toBe(401);
    const again = client(e);
    expect((await signInPassword(again, m.user.email, m.user.password)).status).not.toBe(200);
    expect(await viewerOf(again)).toBeNull();

    expect(await json(await send(admin.cl, "PATCH", `/api/users/${m.user.appUserId}`, { status: "active" }))).toEqual({ changed: true });
    const back = client(e);
    expect(await json(await signInPassword(back, m.user.email, m.user.password))).toMatchObject({ twoFactorRedirect: true });
    expect((await verifyTotp(back, m.secret)).status).toBe(200);
    expect(await viewerOf(back)).toMatchObject({ mfa: true });
  });

  it("TOTP のやり直し: session が消え、次のログインで登録から始まる", async () => {
    const m = await mfaClient(e);
    const r = await send(admin.cl, "POST", `/api/users/${m.user.appUserId}/reset-totp`);
    expect(await json(r)).toEqual({ reset: true });
    expect((await send(m.cl, "GET", "/api/my/plugins")).status).toBe(401);
    const cl = client(e);
    const s = await signInPassword(cl, m.user.email, m.user.password);
    expect(await json(s)).not.toMatchObject({ twoFactorRedirect: true });
    expect(await viewerOf(cl)).toMatchObject({ mfa: false, twoFactorEnabled: false });
    const secret = await enrollTotp(cl, m.user.password);
    expect(secret).not.toBe(m.secret); // 新しい鍵
    expect(await viewerOf(cl)).toMatchObject({ mfa: true });
  });

  it("削除した人はログインできず、権限も残らない", async () => {
    const m = await mfaClient(e);
    await send(admin.cl, "POST", "/api/grants/bulk", { grant: [{ userId: m.user.appUserId, slug: S2 }] });
    const del = await send(admin.cl, "DELETE", `/api/users/${m.user.appUserId}`);
    expect(await json(del)).toEqual({ deleted: true });
    expect((await send(m.cl, "GET", "/api/my/plugins")).status).toBe(401);
    expect(await count("SELECT COUNT(*) AS n FROM grants WHERE user_id = ?1", m.user.appUserId)).toBe(0);
    const cl = client(e);
    expect((await signInPassword(cl, m.user.email, m.user.password)).status).not.toBe(200);
  });

  it("監査ログを読み、消すと消したことが 1 行残る。稼働状況を読める", async () => {
    const m = await mfaClient(e);
    await send(admin.cl, "PATCH", `/api/users/${m.user.appUserId}`, { status: "suspended" });
    await send(admin.cl, "PATCH", `/api/users/${m.user.appUserId}`, { status: "active" });
    const list = await json<{ rows: { id: number; method: string; email: string | null; actor: string }[]; nextBefore: number | null }>(
      await send(admin.cl, "GET", `/api/audit?user=${m.user.appUserId}&limit=1`),
    );
    expect(list.rows).toHaveLength(1);
    expect(list.rows[0]).toMatchObject({ method: "user.resume", email: m.user.email, actor: admin.user.appUserId });
    expect(list.nextBefore).toBe(list.rows[0]!.id);
    const next = await json<{ rows: { method: string }[] }>(
      await send(admin.cl, "GET", `/api/audit?user=${m.user.appUserId}&limit=1&before=${list.nextBefore}`),
    );
    expect(next.rows.map((r) => r.method)).toEqual(["user.suspend"]);

    const del = await send(admin.cl, "DELETE", "/api/audit", { ids: [list.rows[0]!.id] });
    expect(await json(del)).toEqual({ deleted: 1 });
    const left = await json<{ rows: { method: string }[] }>(await send(admin.cl, "GET", `/api/audit?user=${m.user.appUserId}`));
    expect(left.rows.map((r) => r.method)).toEqual(["user.suspend"]);
    expect((await send(admin.cl, "DELETE", "/api/audit", { ids: [] })).status).toBe(400);

    const usage = await send(admin.cl, "GET", "/api/usage?days=7");
    expect(usage.status).toBe(200);
    expect(Array.isArray((await json<{ days: unknown[] }>(usage)).days)).toBe(true);
  });
});

describe("プラグインの仕様と、名前・所属 (HTTP)", () => {
  it("GET /api/plugins/:slug は目録と MCP の一覧から作った仕様を返す。一覧に無いものは 404", async () => {
    const r = await send(admin.cl, "GET", `/api/plugins/${S1}`);
    expect(r.status).toBe(200);
    expect(r.headers.get("Cache-Control")).toBe("no-store");
    const spec = await json<{
      slug: string;
      url: string;
      claudeCommand: string;
      tools: { name: string; title: string; description: string }[];
      skills: unknown[];
      prompts: number;
      resources: number;
      excluded: { kind: string; files: number }[];
    }>(r);
    expect(spec.slug).toBe(S1);
    expect(spec.url).toBe(`${e.PUBLIC_ORIGIN}/${S1}/mcp`);
    expect(spec.claudeCommand).toBe(`claude mcp add --transport http ${S1} ${spec.url}`);
    expect(spec.tools.map((t) => t.name).slice(0, 2)).toEqual(["get_skill", "get_reference"]);
    expect(spec.skills.length).toBeGreaterThan(0);

    const none = await send(admin.cl, "GET", "/api/plugins/no-such-plugin");
    expect(none.status).toBe(404);
    expect(await json(none)).toEqual({ error: "unknown_plugin" });
  });

  it("GET /api/my/plugins/:slug は、付与されていて公開中のときだけ入れ方と使い方を返す。それ以外はどれも同じ 404", async () => {
    const m = await mfaClient(e);
    const c = catalog.plugins.find((p) => p.slug === S1)!;
    const grid = await json<{ plugins: { slug: string; published: boolean }[] }>(await send(admin.cl, "GET", "/api/grants"));
    const wasPublished = grid.plugins.find((p) => p.slug === S1)?.published ?? false;
    const notFound = async (path: string) => {
      const r = await send(m.cl, "GET", path);
      expect(r.status, path).toBe(404);
      expect(await json(r)).toEqual({ error: "not_found" });
    };

    // 付与されていない (目録に有るかどうかを教えない)・目録に無い・形の合わない slug
    await notFound(`/api/my/plugins/${S1}`);
    await notFound("/api/my/plugins/no-such-plugin");
    await notFound("/api/my/plugins/Bad%20Slug");

    await send(admin.cl, "POST", "/api/grants/bulk", { grant: [{ userId: m.user.appUserId, slug: S1 }] });
    await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: true });
    const r = await send(m.cl, "GET", `/api/my/plugins/${S1}`);
    expect(r.status).toBe(200);
    expect(r.headers.get("Cache-Control")).toBe("no-store");
    const d = await json<{
      slug: string;
      claudeCommand: string;
      claudeUserCommand: string;
      guide: unknown;
      commands: { kind: string; prompt: string; slash: string }[];
      agents: { name: string }[];
      local: { mode: string };
      tools: { name: string }[];
    }>(r);
    const list = await json<{ plugins: { slug: string; claudeCommand: string }[] }>(await send(m.cl, "GET", "/api/my/plugins"));
    expect(d.claudeCommand).toBe(list.plugins.find((p) => p.slug === S1)?.claudeCommand);
    // どのフォルダでも使う形は、既定の形に --scope user を名前の前へ足しただけ (接続先は同じ)
    expect(d.claudeUserCommand).toBe(d.claudeCommand.replace(`--transport http ${S1} `, `--transport http --scope user ${S1} `));
    expect(d.claudeUserCommand).not.toBe(d.claudeCommand);
    expect(d.guide).toStrictEqual(c.guide);
    // / の一覧は skill が先、slash command が後 (MCP の prompts/list と同じ並び)
    const skillIds = c.skills.filter((s) => s.userInvocable).map((s) => s.id);
    const commandNames = c.commands.map((x) => x.name).filter((n) => !skillIds.includes(n));
    expect(d.commands.map((x) => x.prompt)).toEqual([...skillIds, ...commandNames]);
    expect(d.commands.map((x) => x.kind)).toEqual([...skillIds.map(() => "skill"), ...commandNames.map(() => "command")]);
    for (const x of d.commands) expect(x.slash).toBe(`/mcp__${S1}__${x.prompt}`);
    expect(d.agents.map((x) => x.name)).toEqual(c.agents.map((a) => a.name));
    expect(d.local.mode).toBe(c.localRuntime.mode === "off" ? "off" : c.runtime === null ? "none" : "pack");
    expect(d.tools.map((x) => x.name)).toContain("get_skill");

    // 非公開にすると見えなくなり、取り消すと見えなくなる
    await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: false });
    await notFound(`/api/my/plugins/${S1}`);
    await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: true });
    await send(admin.cl, "POST", "/api/grants/bulk", { revoke: [{ userId: m.user.appUserId, slug: S1 }] });
    await notFound(`/api/my/plugins/${S1}`);
    await send(admin.cl, "PUT", `/api/plugins/${S1}`, { published: wasPublished });
  });

  it("PUT /api/users/:id/profile で名前と所属を直せる。一覧に出て、監査には値が残らない", async () => {
    const u = await seedUser(e, { signedUp: false });
    const r = await send(admin.cl, "PUT", `/api/users/${u.appUserId}/profile`, { name: " 石井　誠 ", org: "開発部" });
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ changed: true, name: "石井 誠", org: "開発部" });
    const view = await json<{ users: { id: string; name: string | null; org: string | null }[] }>(
      await send(admin.cl, "GET", "/api/grants"),
    );
    expect(view.users.find((x) => x.id === u.appUserId)).toMatchObject({ name: "石井 誠", org: "開発部" });
    const audit = await json<{ rows: Record<string, unknown>[] }>(await send(admin.cl, "GET", `/api/audit?user=${u.appUserId}`));
    expect(audit.rows.map((x) => x.method)).toEqual(["user.profile"]);
    // 画面には、利用者の表から引いた今の名前が出る (監査ログの行が持つのではない)
    expect(audit.rows[0]).toMatchObject({ name: "石井 誠", reason: null });
    // 監査ログの行そのものは、名前と所属の値を持たない (内部の番号と「変えた」ことだけ)。利用者を消せば名前も消える
    const stored = await e.DB.prepare("SELECT * FROM audit_log WHERE user_id = ?1").bind(u.appUserId).all();
    expect(stored.results).toHaveLength(1);
    expect(JSON.stringify(stored.results)).not.toMatch(/石井|開発部/u);

    const bad = await send(admin.cl, "PUT", `/api/users/${u.appUserId}/profile`, { name: "", org: "開発部" });
    expect(bad.status).toBe(400);
    expect(await json(bad)).toEqual({ error: "invalid_name" });
    const gone = await send(admin.cl, "PUT", "/api/users/no-such-user/profile", WHO);
    expect(gone.status).toBe(404);
    expect(await json(gone)).toEqual({ error: "not_found" });
  });
});
