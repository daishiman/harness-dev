// HTTP から呼べる Better Auth の経路は src/auth/routes.ts の一覧 (allowlist) だけ (docs/personal-data.md 2)。
// 一覧に無い経路は、src/api/app.ts の入口が Better Auth に渡さずに 404 にする。
// 経路の一覧は、導入済みの Better Auth (plugin を含む) から毎回列挙する。版を上げて経路が増えても、この試験が全部を回す。
import { describe, expect, it } from "vitest";
import { createAuth } from "../../src/auth/auth.ts";
import { AUTH_BASE_PATH, AUTH_HTTP_ROUTES, isAuthRouteAllowed } from "../../src/auth/routes.ts";
import { testEnv } from "../mcp/helpers.ts";
import { client, json, mfaClient, send } from "./helpers.ts";

// Google を有効にした env (sign-in/social と callback/google が本物の経路になる)。値は架空。
const e = testEnv({ GOOGLE_CLIENT_ID: "test-google-client", GOOGLE_CLIENT_SECRET: "test-google-secret" });

type Method = "GET" | "POST";
/** Better Auth の経路 1 つ。path は Better Auth の定義のまま (:id のような引数を含む)。 */
interface Route {
  method: Method;
  path: string;
}

/** Better Auth (plugin を含む) が HTTP に出す経路のすべて。path の無いもの (server だけで使うもの) は除く。 */
function betterAuthRoutes(): Route[] {
  const out: Route[] = [];
  for (const ep of Object.values(createAuth(e).api) as { path?: unknown; options?: { method?: unknown } }[]) {
    if (typeof ep.path !== "string" || ep.path === "") continue;
    const m = ep.options?.method;
    const methods = m === undefined || m === "*" ? ["GET", "POST"] : Array.isArray(m) ? m : [m];
    for (const method of methods) if (method === "GET" || method === "POST") out.push({ method, path: ep.path });
  }
  return out;
}

/** 定義の path (引数つき) に、実際の path が当てはまるか。 */
function matches(pattern: string, path: string): boolean {
  const p = pattern.split("/");
  const q = path.split("/");
  return p.length === q.length && p.every((seg, i) => (seg.startsWith(":") ? q[i] !== "" : seg === q[i]));
}

/** 引数に適当な値を入れた、実際に送る path。 */
function concrete(pattern: string): string {
  return pattern
    .split("/")
    .map((seg) => (seg.startsWith(":") ? "x" : seg))
    .join("/");
}

const allowlist = Object.keys(AUTH_HTTP_ROUTES).map((key) => {
  const [method, path] = key.split(" ") as [Method, string];
  return { key, method, path };
});

/** 入口の門が返す 404 (アプリの notFound と同じ形)。Better Auth の応答とは本文で見分ける。 */
async function expectGate404(res: Response, label: string): Promise<void> {
  expect(res.status, label).toBe(404);
  expect(await res.json(), label).toEqual({ error: "not_found" });
}

async function count(sql: string, ...binds: unknown[]): Promise<number> {
  return (await e.DB.prepare(sql).bind(...binds).first<{ n: number }>())?.n ?? 0;
}

describe("Better Auth の HTTP の経路 (src/auth/routes.ts の allowlist)", () => {
  it("一覧の各項目は、導入済みの Better Auth に実在する (死んだ項目がない)", () => {
    const routes = betterAuthRoutes();
    for (const a of allowlist) {
      expect(
        routes.some((r) => r.method === a.method && matches(r.path, a.path)),
        a.key,
      ).toBe(true);
    }
  });

  it("一覧の各項目は、入口を通って Better Auth に届く (門の 404 にならない)", async () => {
    const cl = client(e);
    const body: Record<string, unknown> = {
      "/sign-in/social": { provider: "google", callbackURL: "/", errorCallbackURL: "/login?error=denied" },
    };
    for (const a of allowlist) {
      const res = await send(cl, a.method, `${AUTH_BASE_PATH}${a.path}`, body[a.path] ?? {});
      expect(res.status, a.key).not.toBe(404);
      await res.body?.cancel();
    }
  });

  it("一覧に無い経路は、Better Auth と plugin の全部を列挙して、どれも 404 (確認コードを通った session からでも)", async () => {
    const m = await mfaClient(e);
    const routes = betterAuthRoutes();
    const blocked = routes
      .map((r) => ({ ...r, url: `${AUTH_BASE_PATH}${concrete(r.path)}` }))
      .filter((r) => !isAuthRouteAllowed(r.method, r.url));
    // 列挙が空回りしていない: 自前の経路を素通りする経路が、塞ぐ側に入っている
    const blockedKeys = new Set(blocked.map((r) => `${r.method} ${r.path}`));
    for (const key of [
      "POST /update-user",
      "POST /change-email",
      "POST /change-password",
      "POST /delete-user",
      "POST /link-social",
      "POST /unlink-account",
      "GET /list-accounts",
      "POST /revoke-sessions",
      "POST /sign-up/email",
      "POST /two-factor/generate-backup-codes",
      "POST /get-session",
      "POST /callback/:id",
      "GET /callback/:id",
    ]) {
      expect(blockedKeys.has(key), key).toBe(true);
    }
    // 塞ぐ側に入らなかった経路は、一覧の項目そのもの (引数を持たない経路) だけ。
    // 引数を持つ経路 (GET /callback/:id) は、一覧の google 以外の値では塞ぐ側に入る。
    const passed = routes.filter((r) => !blocked.some((b) => b.method === r.method && b.path === r.path));
    const exact = allowlist.filter((a) => routes.some((r) => r.method === a.method && r.path === a.path));
    expect(passed.map((r) => `${r.method} ${r.path}`).sort()).toEqual(exact.map((a) => a.key).sort());
    for (const r of blocked) await expectGate404(await send(m.cl, r.method, r.url, {}), `${r.method} ${r.path}`);
    // 塞いだ要求では session は消えていない (delete-user・revoke-sessions・sign-out の類が届いていない)
    expect((await send(m.cl, "GET", "/api/me/profile")).status).toBe(200);
  });

  it("一覧の経路でも、method・末尾の /・大文字・符号化・二重の / が違えば 404。一覧の外の provider の callback も 404", async () => {
    const cl = client(e);
    const cases: [string, string][] = [
      ["POST", "/api/auth/get-session"],
      ["GET", "/api/auth/sign-out"],
      ["POST", "/api/auth/callback/google"],
      ["GET", "/api/auth/callback/github"],
      ["GET", "/api/auth/get-session/"],
      ["GET", "/api/auth/Get-Session"],
      ["GET", "/api/auth/get%2Dsession"],
      ["GET", "/api/auth//get-session"],
      ["POST", "/api/auth/two-factor/verify-totp/"],
      ["POST", "/api/auth/change-password/"],
      ["GET", "/api/auth/"],
      ["GET", "/api/auth/ok"],
    ];
    for (const [method, path] of cases) await expectGate404(await send(cl, method, path, {}), `${method} ${path}`);
    for (const method of ["PUT", "PATCH", "DELETE"]) {
      expect((await send(cl, method, "/api/auth/update-user", {})).status, method).toBe(404);
    }
  });

  it("塞いだ経路では、名前・メール・ログインの方法・session・利用者の行のどれも変わらない", async () => {
    const m = await mfaClient(e);
    const authId = m.user.authUserId!;
    const snapshot = async () => ({
      user: await e.DB.prepare('SELECT name, email, emailVerified FROM "user" WHERE id = ?1').bind(authId).first(),
      accounts: await count('SELECT COUNT(*) AS n FROM "account" WHERE userId = ?1', authId),
      sessions: await count('SELECT COUNT(*) AS n FROM "session" WHERE userId = ?1', authId),
      app: await e.DB.prepare("SELECT email, status FROM users WHERE id = ?1").bind(m.user.appUserId).first(),
    });
    const before = await snapshot();
    const tries: [string, string, unknown][] = [
      ["POST", "/api/auth/update-user", { name: "乗っ取り" }],
      ["POST", "/api/auth/change-email", { newEmail: "someone-else@example.test", callbackURL: "/" }],
      ["POST", "/api/auth/unlink-account", { providerId: "credential" }],
      ["POST", "/api/auth/link-social", { provider: "google", callbackURL: "/" }],
      ["POST", "/api/auth/revoke-sessions", {}],
      ["POST", "/api/auth/delete-user", { password: m.user.password }],
      ["GET", "/api/auth/list-accounts", undefined],
      ["GET", "/api/auth/list-sessions", undefined],
    ];
    for (const [method, path, body] of tries) await expectGate404(await send(m.cl, method, path, body), `${method} ${path}`);
    expect(await snapshot()).toEqual(before);
    expect(await json(await send(m.cl, "GET", "/api/me/profile"))).toMatchObject({ email: m.user.email.toLowerCase() });
  });
});

