// メールアドレスの変更を承認したあとの Google ログイン (docs/personal-data.md 1b・2)。
// 承認は Google の行 (account) を消し、users と "user" の email を新しいアドレスにする (src/api/email-change.ts)。
// 新しいアドレスの Google アカウントでログインすると、Better Auth は email で同じ人を見つけ、Google の行を結び付け直す
// (better-auth/dist/oauth2/link-account.mjs の handleOAuthUserInfo)。そのとき自前の検査 (databaseHooks の許可リスト) も通ることを確かめる。
// Google との通信は、token の交換 (https://oauth2.googleapis.com/token) だけを差し替える。id_token は署名を確かめずに読まれる
// (@better-auth/core の google provider の getUserInfo) ので、署名の無い試験用の id_token で足りる。値はすべて架空。
import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { testEnv } from "../mcp/helpers.ts";
import { type Client, client, json, mfaClient, send, uniqueEmail, verifyTotp } from "./helpers.ts";

const e = testEnv({ GOOGLE_CLIENT_ID: "test-google-client", GOOGLE_CLIENT_SECRET: "test-google-secret" });
const TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token";

let admin: Awaited<ReturnType<typeof mfaClient>>;
beforeAll(async () => {
  admin = await mfaClient(e, { role: "admin" });
});
afterEach(() => {
  vi.restoreAllMocks();
});

function b64url(o: unknown): string {
  const bytes = new TextEncoder().encode(JSON.stringify(o));
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/** Google の token の交換だけを差し替え、指定の利用者の id_token を返す。ほかの通信はそのまま通す。 */
function stubGoogle(claims: { sub: string; email: string; email_verified: boolean }): void {
  const real = globalThis.fetch;
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url = input instanceof Request ? input.url : String(input);
    if (url !== TOKEN_ENDPOINT) return real(input, init);
    const idToken = [b64url({ alg: "RS256", typ: "JWT" }), b64url({ ...claims, name: "試験の人", iss: "https://accounts.google.com" }), "x"].join(".");
    return Response.json({ access_token: "test-access", id_token: idToken, token_type: "Bearer", expires_in: 3600 });
  });
}

/** ログイン画面と同じ要求で Google ログインを始め、Google から戻った callback の応答を返す。 */
async function googleLogin(cl: Client): Promise<Response> {
  const start = await send(cl, "POST", "/api/auth/sign-in/social", {
    provider: "google",
    callbackURL: "/",
    errorCallbackURL: "/login?error=denied",
  });
  expect(start.status).toBe(200);
  const { url } = await json<{ url: string }>(start);
  const state = new URL(url).searchParams.get("state");
  expect(state).toBeTruthy();
  return send(cl, "GET", `/api/auth/callback/google?code=test-code&state=${encodeURIComponent(state!)}`);
}

async function accountsOf(authUserId: string): Promise<{ providerId: string; accountId: string }[]> {
  const r = await e.DB.prepare('SELECT providerId, accountId FROM "account" WHERE userId = ?1 ORDER BY providerId')
    .bind(authUserId)
    .all<{ providerId: string; accountId: string }>();
  return r.results;
}

async function authUsersWith(email: string): Promise<number> {
  return (await e.DB.prepare('SELECT COUNT(*) AS n FROM "user" WHERE email = ?1').bind(email).first<{ n: number }>())?.n ?? 0;
}

/** Google の行を持つ利用者を作り、本人がメールアドレスの変更を申請し、管理者が承認する。 */
async function movedUser() {
  const m = await mfaClient(e);
  const auth = m.user.authUserId!;
  const old = m.user.email.toLowerCase();
  const now = new Date().toISOString();
  await e.DB.prepare(`INSERT INTO "account" (id, accountId, providerId, userId, createdAt, updatedAt) VALUES (?1, ?2, 'google', ?3, ?4, ?4)`)
    .bind(`acc-${crypto.randomUUID()}`, `g-old-${crypto.randomUUID()}`, auth, now)
    .run();
  const to = uniqueEmail("moved");
  expect((await send(m.cl, "POST", "/api/me/email-change", { newEmail: to })).status).toBe(200);
  expect((await send(admin.cl, "POST", `/api/users/${m.user.appUserId}/email-change/approve`)).status).toBe(200);
  expect(await accountsOf(auth)).toEqual([{ providerId: "credential", accountId: auth }]);
  return { m, auth, old, to };
}

describe("メールアドレスの変更の承認のあとの Google ログイン", () => {
  it("新しいアドレスの Google アカウントは同じ人に結び付き、許可リストの検査を通り、確認コードを求められる", async () => {
    const { m, auth, to } = await movedUser();
    const sub = `g-new-${crypto.randomUUID()}`;
    stubGoogle({ sub, email: to, email_verified: true });

    const cl = client(e);
    const r = await googleLogin(cl);
    expect(r.status).toBe(302);
    expect(r.headers.get("Location")).toBe("/");
    // 新しい人は作られず、もとの人に Google の行が足される
    expect(await authUsersWith(to)).toBe(1);
    expect(await accountsOf(auth)).toEqual([
      { providerId: "credential", accountId: auth },
      { providerId: "google", accountId: sub },
    ]);
    // ログインした (session.create.before の許可リストの検査を通った)。まだ確認コードを通っていない
    const s = await json<{ viewer: { email: string; mfa: boolean } | null }>(await send(cl, "GET", "/api/session"));
    expect(s.viewer).toMatchObject({ email: to, mfa: false });
    // 確認コードは承認の前のものがそのまま使え、通るとアカウントの画面が開く
    expect((await verifyTotp(cl, m.secret)).status).toBe(200);
    expect(await json(await send(cl, "GET", "/api/me/profile"))).toMatchObject({ email: to, logins: ["google", "password"] });
  });

  it("古いアドレスの Google アカウントでは入れない (Google の行は消え、新しい人も作らない)", async () => {
    const { auth, old } = await movedUser();
    stubGoogle({ sub: `g-old-other-${crypto.randomUUID()}`, email: old, email_verified: true });

    const cl = client(e);
    const r = await googleLogin(cl);
    expect(r.status).toBe(302);
    const to = new URL(r.headers.get("Location")!, "http://x");
    // 古いアドレスの人はもう居ないので登録の扱いになり、user.create.before の許可リストの検査が断る
    expect(to.pathname).toBe("/login");
    expect(to.searchParams.getAll("error")).toEqual(["denied", "unable_to_create_user"]);
    expect(await authUsersWith(old)).toBe(0);
    expect(await accountsOf(auth)).toEqual([{ providerId: "credential", accountId: auth }]);
    expect((await json<{ viewer: unknown }>(await send(cl, "GET", "/api/session"))).viewer).toBeNull();
  });

  it("Google が確かめていないアドレス (email_verified=false) は、同じ人に結び付けない", async () => {
    const { auth, to } = await movedUser();
    stubGoogle({ sub: `g-unverified-${crypto.randomUUID()}`, email: to, email_verified: false });

    const cl = client(e);
    const r = await googleLogin(cl);
    expect(r.status).toBe(302);
    // trustedProviders は空なので、Google の email_verified が要る (link-account.mjs の暗黙の結び付けの条件)
    const to2 = new URL(r.headers.get("Location")!, "http://x");
    expect(to2.pathname).toBe("/login");
    expect(to2.searchParams.getAll("error")).toEqual(["denied", "account_not_linked"]);
    expect(await accountsOf(auth)).toEqual([{ providerId: "credential", accountId: auth }]);
    expect((await json<{ viewer: unknown }>(await send(cl, "GET", "/api/session"))).viewer).toBeNull();
  });
});
