// Worker の入口 (T01) と OAuth の端から端まで (T04)。worker を直接呼び、経路の振り分け・/register の上限・
// 認可 → token → MCP → 取消 の流れを、ブラウザと Claude Code / Codex が実際に踏む順番で確かめる。
//
// 試験の中では ASSETS が無い (wrangler.jsonc の assets に directory が無い) ので、偽物を差し込む。
import { createExecutionContext, createScheduledController, waitOnExecutionContext } from "cloudflare:test";
import { beforeAll, describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import { utcDay } from "../../src/cron/limits.ts";
import type { AppEnv } from "../../src/env.ts";
import worker from "../../src/index.ts";
import { DENIED_CODE } from "../../src/mcp/handler.ts";
import { REGISTER_DAILY_CAP } from "../../src/oauth/register.ts";
import { oauthFor } from "../../src/oauth/server.ts";
import { type Client, json, mfaClient, send } from "../api/helpers.ts";
import { ORIGIN, legacyRequest, readRpc, seedAccess, testEnv } from "../mcp/helpers.ts";

const [S1, S2, S3] = catalog.plugins.map((p) => p.slug) as [string, string, string];
const REDIRECT = "http://127.0.0.1:33418/callback";

const assetPaths: string[] = [];
const fakeAssets = {
  async fetch(input: RequestInfo | URL) {
    const url = new URL(input instanceof Request ? input.url : String(input));
    assetPaths.push(url.pathname);
    return new Response("spa", { headers: { "Content-Type": "text/html" } });
  },
  connect() {
    throw new Error("not used");
  },
} as unknown as Fetcher;

const E: AppEnv = testEnv({ ASSETS: fakeAssets });

type WorkerRequest = Parameters<typeof worker.fetch>[0];

async function hit(req: Request, e: AppEnv = E): Promise<Response> {
  const ctx = createExecutionContext();
  const res = await worker.fetch(req as WorkerRequest, e, ctx);
  await waitOnExecutionContext(ctx);
  return res;
}

function get(path: string, headers: Record<string, string> = {}): Promise<Response> {
  return hit(new Request(`${ORIGIN}${path}`, { headers }));
}

function b64url(bytes: Uint8Array): string {
  return btoa(String.fromCharCode(...bytes))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

async function pkce(): Promise<{ verifier: string; challenge: string }> {
  const verifier = b64url(crypto.getRandomValues(new Uint8Array(32)));
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return { verifier, challenge: b64url(digest) };
}

function resourceOf(slug: string): string {
  return `${ORIGIN}/${slug}/mcp`;
}

async function register(body: unknown = registration()): Promise<Response> {
  return hit(
    new Request(`${ORIGIN}/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  );
}

function registration() {
  return {
    redirect_uris: [REDIRECT],
    client_name: "試験の client",
    token_endpoint_auth_method: "none",
    grant_types: ["authorization_code", "refresh_token"],
    response_types: ["code"],
  };
}

async function newClientId(): Promise<string> {
  const res = await register();
  expect(res.status).toBe(201);
  const body = (await res.json()) as { client_id: string };
  return body.client_id;
}

function tokenRequest(params: Record<string, string>): Request {
  return new Request(`${ORIGIN}/oauth/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams(params).toString(),
  });
}

interface Tokens {
  access_token: string;
  refresh_token: string;
}

interface Authorized {
  clientId: string;
  tokens: Tokens;
}

function authorizeQuery(clientId: string, slug: string, challenge: string, state: string): string {
  return new URLSearchParams({
    response_type: "code",
    client_id: clientId,
    redirect_uri: REDIRECT,
    code_challenge: challenge,
    code_challenge_method: "S256",
    state,
    scope: "mcp",
    resource: resourceOf(slug),
  }).toString();
}

/**
 * 画面の form から POST するとき、ブラウザが付ける Origin。手で ORIGIN を書くと、ブラウザが
 * `Origin: null` を送る設定 (no-referrer) でもテストが通ってしまう。Fetch 仕様の
 * "append a request Origin header" の、CORS でない POST の分岐をそのまま写す。
 */
function browserFormOrigin(referrerPolicy: string | null, pageOrigin: string, actionOrigin: string): string {
  const policy = (referrerPolicy ?? "").split(",").map((s) => s.trim()).filter(Boolean).at(-1) ?? "";
  if (policy === "no-referrer") return "null";
  if (policy === "same-origin") return pageOrigin === actionOrigin ? pageOrigin : "null";
  const downgrade = pageOrigin.startsWith("https:") && !actionOrigin.startsWith("https:");
  if (["no-referrer-when-downgrade", "strict-origin", "strict-origin-when-cross-origin", ""].includes(policy) && downgrade) return "null";
  return pageOrigin;
}

/** ログイン済みの cl で、slug の MCP の token を取るまでを通す (同意画面 → 許可 → code → token)。 */
async function authorize(cl: Client, slug: string, clientId?: string): Promise<Authorized> {
  const id = clientId ?? (await newClientId());
  const { verifier, challenge } = await pkce();
  const state = crypto.randomUUID();
  const cookie = cl.jar.header();

  const shown = await get(`/authorize?${authorizeQuery(id, slug, challenge, state)}`, { Cookie: cookie });
  expect(shown.status).toBe(200);
  const tx = /name="tx" value="([^"]+)"/.exec(await shown.text())?.[1];
  expect(tx).toBeDefined();

  const origin = browserFormOrigin(shown.headers.get("Referrer-Policy"), ORIGIN, ORIGIN);
  const decided = await hit(
    new Request(`${ORIGIN}/authorize`, {
      method: "POST",
      headers: { Origin: origin, Cookie: cookie, "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ tx: tx!, decision: "approve" }).toString(),
    }),
  );
  expect(decided.status).toBe(303);
  const back = new URL(decided.headers.get("Location")!);
  expect(`${back.origin}${back.pathname}`).toBe(REDIRECT);
  expect(back.searchParams.get("state")).toBe(state);
  const code = back.searchParams.get("code");
  expect(code).toBeTruthy();

  const tok = await hit(
    tokenRequest({
      grant_type: "authorization_code",
      code: code!,
      redirect_uri: REDIRECT,
      client_id: id,
      code_verifier: verifier,
      resource: resourceOf(slug),
    }),
  );
  expect(tok.status).toBe(200);
  const tokens = (await tok.json()) as Tokens;
  expect(tokens.access_token).toBeTruthy();
  expect(tokens.refresh_token).toBeTruthy();
  return { clientId: id, tokens };
}

function refresh(a: Authorized, slug: string): Promise<Response> {
  return hit(
    tokenRequest({
      grant_type: "refresh_token",
      refresh_token: a.tokens.refresh_token,
      client_id: a.clientId,
      resource: resourceOf(slug),
    }),
  );
}

function toolsList(slug: string, accessToken: string): Promise<Response> {
  return hit(legacyRequest(slug, "tools/list", undefined, { Authorization: `Bearer ${accessToken}` }));
}

async function countAudit(where: string, ...binds: unknown[]): Promise<number> {
  const row = await E.DB.prepare(`SELECT COUNT(*) AS n FROM audit_log WHERE ${where}`)
    .bind(...binds)
    .first<{ n: number }>();
  return row?.n ?? 0;
}

async function registerCount(): Promise<number> {
  const row = await E.DB.prepare("SELECT n FROM counters WHERE day = ?1 AND name = 'register'")
    .bind(utcDay(Date.now()))
    .first<{ n: number }>();
  return row?.n ?? 0;
}

/** 公開中の S1・S2・S3 と、user に grants の slug の権限を入れる。 */
async function grant(userId: string, slugs: string[]): Promise<void> {
  await seedAccess(E.DB, {
    users: [],
    plugins: [S1, S2, S3].map((slug) => ({ slug, published: 1 as const })),
    grants: slugs.map((slug) => ({ userId, slug })),
  });
}

beforeAll(async () => {
  // 3 点確認が見るのは D1 の plugins なので、最初に公開しておく (権限は試験ごとに入れる)。
  await grant("nobody", []);
});

describe("経路の振り分け (T01)", () => {
  it("プラグインごとの PRM は canonical resource と AS を示す", async () => {
    const res = await get(`/.well-known/oauth-protected-resource/${S1}/mcp`);
    expect(res.status).toBe(200);
    const body = (await res.json()) as { resource: string; authorization_servers: string[] };
    expect(body.resource).toBe(resourceOf(S1));
    expect(body.authorization_servers).toEqual([ORIGIN]);
  });

  it("一覧に無い slug の PRM と MCP は 404 (認可を始めさせない)", async () => {
    expect((await get("/.well-known/oauth-protected-resource/nope/mcp")).status).toBe(404);
    expect((await get("/.well-known/oauth-protected-resource/")).status).toBe(404);
    const mcp = await hit(legacyRequest("nope", "tools/list"));
    expect(mcp.status).toBe(404);
    expect(mcp.headers.get("WWW-Authenticate")).toBeNull();
  });

  it("AS の metadata は /register と /oauth/token を示す", async () => {
    const res = await get("/.well-known/oauth-authorization-server");
    expect(res.status).toBe(200);
    const body = (await res.json()) as Record<string, unknown>;
    expect(body.registration_endpoint).toBe(`${ORIGIN}/register`);
    expect(body.token_endpoint).toBe(`${ORIGIN}/oauth/token`);
    expect(body.authorization_endpoint).toBe(`${ORIGIN}/authorize`);
  });

  it("token の無い MCP は 401 と PRM の場所を返す", async () => {
    const res = await hit(legacyRequest(S1, "tools/list"));
    expect(res.status).toBe(401);
    const challenge = res.headers.get("WWW-Authenticate") ?? "";
    expect(challenge).toContain("resource_metadata=");
    expect(challenge).toContain(`/.well-known/oauth-protected-resource/${S1}/mcp`);
  });

  it("/api/* は API へ、それ以外は静的な SPA へ届く", async () => {
    const before = assetPaths.length;
    const s = await get("/api/session");
    expect(s.status).toBe(200);
    expect(await s.json()).toMatchObject({ viewer: null });
    expect(assetPaths.length).toBe(before);

    const spa = await get("/login");
    expect(await spa.text()).toBe("spa");
    expect(assetPaths.slice(before)).toEqual(["/login"]);
  });

  it("scheduled は前日の usage_daily を 1 行つくる", async () => {
    const scheduledTime = Date.UTC(2098, 0, 2, 3, 0, 0);
    await worker.scheduled(createScheduledController({ scheduledTime, cron: "0 3 * * *" }), E);
    const row = await E.DB.prepare("SELECT day FROM usage_daily WHERE day = '2098-01-01'").first<{ day: string }>();
    expect(row?.day).toBe("2098-01-01");
  });
});

describe("/register の 1 日の上限 (T01)", () => {
  it("成功は 201 で、監査に allowed=1 の 1 行と、回数に 1 を足す", async () => {
    const n0 = await registerCount();
    const a0 = await countAudit("event = 'register' AND allowed = 1");
    const res = await register();
    expect(res.status).toBe(201);
    expect(((await res.json()) as { client_id?: string }).client_id).toBeTruthy();
    expect(await registerCount()).toBe(n0 + 1);
    expect(await countAudit("event = 'register' AND allowed = 1")).toBe(a0 + 1);
  });

  it("不正な本文は 400 で、監査に rejected を残す (試行は数える)", async () => {
    const n0 = await registerCount();
    const a0 = await countAudit("event = 'register' AND allowed = 0 AND reason = 'rejected'");
    const res = await register({ redirect_uris: "not-a-list" });
    expect(res.status).toBe(400);
    expect(await registerCount()).toBe(n0 + 1);
    expect(await countAudit("event = 'register' AND allowed = 0 AND reason = 'rejected'")).toBe(a0 + 1);
  });

  it("上限に達したら 429 と Retry-After を返し、KV にも監査にも書かない", async () => {
    const day = utcDay(Date.now());
    const saved = await registerCount();
    await E.DB.prepare(
      "INSERT INTO counters (day, name, n) VALUES (?1, 'register', ?2) ON CONFLICT (day, name) DO UPDATE SET n = excluded.n",
    )
      .bind(day, REGISTER_DAILY_CAP)
      .run();
    try {
      const a0 = await countAudit("event = 'register'");
      const res = await hit(
        new Request(`${ORIGIN}/register`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Origin: "http://localhost:6274" },
          body: JSON.stringify(registration()),
        }),
      );
      expect(res.status).toBe(429);
      const retry = Number(res.headers.get("Retry-After"));
      expect(Number.isInteger(retry) && retry >= 1 && retry <= 86400).toBe(true);
      expect(res.headers.get("Access-Control-Allow-Origin")).toBe("http://localhost:6274");
      expect(res.headers.get("Access-Control-Expose-Headers")).toContain("Retry-After");
      expect(((await res.json()) as { error: string }).error).toBe("temporarily_unavailable");
      expect(await registerCount()).toBe(REGISTER_DAILY_CAP);
      expect(await countAudit("event = 'register'")).toBe(a0);
    } finally {
      await E.DB.prepare("UPDATE counters SET n = ?2 WHERE day = ?1 AND name = 'register'").bind(day, saved).run();
    }
  });

  it("OPTIONS (preflight) は数えない", async () => {
    const n0 = await registerCount();
    const res = await hit(
      new Request(`${ORIGIN}/register`, {
        method: "OPTIONS",
        headers: { Origin: "http://localhost:6274", "Access-Control-Request-Method": "POST" },
      }),
    );
    expect(res.status).toBeLessThan(300);
    expect(await registerCount()).toBe(n0);
  });
});

describe("認可 → token → MCP → 取消 (T04)", () => {
  it("権限のある人は token を得て、そのプラグインの MCP だけを使える", async () => {
    const { cl, user } = await mfaClient(E);
    await grant(user.appUserId, [S1, S2]);
    const a = await authorize(cl, S1);

    const ok = await readRpc(await toolsList(S1, a.tokens.access_token));
    expect(ok.status).toBe(200);
    expect(Array.isArray(ok.body.result?.tools)).toBe(true);

    // 別のプラグインの token は、そのプラグインの RS が受け付けない (audience が違う)。
    const other = await toolsList(S2, a.tokens.access_token);
    expect(other.status).toBe(401);

    const r = await refresh(a, S1);
    expect(r.status).toBe(200);
    expect(await countAudit("event = 'token' AND user_id = ?1 AND allowed = 1", user.appUserId)).toBe(2);
  });

  it("grant を外すと、次の MCP は拒否 (DENIED_CODE)、refresh は invalid_grant になり、他のプラグインは使えたまま", async () => {
    const { cl, user } = await mfaClient(E);
    await grant(user.appUserId, [S1, S2]);
    const a1 = await authorize(cl, S1);
    const a2 = await authorize(cl, S2);

    await E.DB.prepare("DELETE FROM grants WHERE user_id = ?1 AND plugin_id = ?2").bind(user.appUserId, `p-${S1}`).run();

    // 発行済みの access token でも、次の呼び出しから断られる (毎回 D1 の 3 点確認を通るため)。
    // 3 点確認の拒否は HTTP 200 の in-band の JSON-RPC error (T06。理由を client と model が読めるように)。
    const denied = await readRpc(await toolsList(S1, a1.tokens.access_token));
    expect(denied.status).toBe(200);
    expect(denied.body.error?.code).toBe(DENIED_CODE);

    const r1 = await refresh(a1, S1);
    expect(r1.status).toBe(400);
    expect(((await r1.json()) as { error: string }).error).toBe("invalid_grant");

    // invalid_grant でライブラリがその grant と token を消すので、今度は token そのものが通らない。
    expect((await toolsList(S1, a1.tokens.access_token)).status).toBe(401);

    // 同じ人の別のプラグインは影響を受けない。
    expect((await refresh(a2, S2)).status).toBe(200);
    expect((await readRpc(await toolsList(S2, a2.tokens.access_token))).status).toBe(200);
  });

  it("同意画面の「できること」は、pack のあるプラグインでは pack を受け取ることまで書き、無ければその話をしない", async () => {
    const { cl, user } = await mfaClient(E);
    await grant(user.appUserId, [S1]);
    const clientId = await newClientId();
    const canDo = async () => {
      const { challenge } = await pkce();
      const res = await get(`/authorize?${authorizeQuery(clientId, S1, challenge, "s")}`, { Cookie: cl.jar.header() });
      expect(res.status).toBe(200);
      return /<dt>できること<\/dt><dd>([^<]*)<\/dd>/.exec(await res.text())?.[1] ?? "";
    };

    const plugin = catalog.plugins.find((p) => p.slug === S1) as { runtime: unknown };
    expect(plugin.runtime).not.toBeNull();
    const withPack = await canDo();
    expect(withPack).toContain("pack を受け取ること");
    expect(withPack).toContain("このサービスが端末に直接書き込むことはありません");

    // 今の目録は全部が pack を持つので、pack の無いプラグインは目録を一時的に書き換えて見る。
    const saved = plugin.runtime;
    try {
      plugin.runtime = null;
      const readOnly = await canDo();
      expect(readOnly).toContain("skill と参照を読むこと");
      expect(readOnly).not.toContain("pack");
    } finally {
      plugin.runtime = saved;
    }
  });

  it("権限の無い人には同意画面を出さず、grant も token も作らない", async () => {
    const { cl, user } = await mfaClient(E);
    const clientId = await newClientId();
    const { challenge } = await pkce();
    const res = await get(`/authorize?${authorizeQuery(clientId, S1, challenge, "s")}`, { Cookie: cl.jar.header() });
    expect(res.status).toBe(403);
    expect(await res.text()).not.toContain('name="tx"');
    expect(await countAudit("event = 'authorize' AND user_id = ?1 AND allowed = 0 AND reason = 'no_grant'", user.appUserId)).toBe(1);
    expect(await countAudit("event = 'token' AND user_id = ?1", user.appUserId)).toBe(0);
    // KV にも grant が無い (completeAuthorization まで進んでいない)。
    const listed = await oauthFor(E).as.getOAuthApi(E).listUserGrants(user.appUserId);
    expect(listed.items).toEqual([]);
  });

  it("ログインしていなければ /login へ送り、戻り先に認可要求を残す", async () => {
    const clientId = await newClientId();
    const { challenge } = await pkce();
    const q = authorizeQuery(clientId, S1, challenge, "s");
    const res = await get(`/authorize?${q}`);
    expect(res.status).toBe(302);
    const loc = res.headers.get("Location") ?? "";
    expect(loc.startsWith("/login?next=")).toBe(true);
    expect(decodeURIComponent(loc.slice("/login?next=".length))).toBe(`/authorize?${q}`);
  });

  it("他のサイトからの POST /authorize は断る", async () => {
    const { cl } = await mfaClient(E);
    const res = await hit(
      new Request(`${ORIGIN}/authorize`, {
        method: "POST",
        headers: { Origin: "https://evil.example", Cookie: cl.jar.header(), "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ tx: "x", decision: "approve" }).toString(),
      }),
    );
    expect(res.status).toBe(403);
  });

  it("利用者を止めると、MCP は拒否 (DENIED_CODE)、refresh は invalid_grant になる", async () => {
    const { cl, user } = await mfaClient(E);
    await grant(user.appUserId, [S1]);
    const a = await authorize(cl, S1);

    await E.DB.prepare("UPDATE users SET status = 'suspended' WHERE id = ?1").bind(user.appUserId).run();
    const denied = await readRpc(await toolsList(S1, a.tokens.access_token));
    expect(denied.status).toBe(200);
    expect(denied.body.error?.code).toBe(DENIED_CODE);
    const r = await refresh(a, S1);
    expect(r.status).toBe(400);
    expect(((await r.json()) as { error: string }).error).toBe("invalid_grant");
    expect(await countAudit("event = 'token' AND user_id = ?1 AND reason = 'suspended'", user.appUserId)).toBe(1);
  });

  it("プラグインを非公開にすると、MCP は拒否 (DENIED_CODE)、refresh は invalid_grant になる", async () => {
    const { cl, user } = await mfaClient(E);
    await grant(user.appUserId, [S3]);
    const a = await authorize(cl, S3);

    await E.DB.prepare("UPDATE plugins SET published = 0 WHERE slug = ?1").bind(S3).run();
    try {
      const denied = await readRpc(await toolsList(S3, a.tokens.access_token));
      expect(denied.status).toBe(200);
      expect(denied.body.error?.code).toBe(DENIED_CODE);
      const r = await refresh(a, S3);
      expect(r.status).toBe(400);
      expect(((await r.json()) as { error: string }).error).toBe("invalid_grant");
      expect(await countAudit("event = 'token' AND user_id = ?1 AND reason = 'unpublished'", user.appUserId)).toBe(1);
    } finally {
      await E.DB.prepare("UPDATE plugins SET published = 1 WHERE slug = ?1").bind(S3).run();
    }
  });
});

describe("MCP の接続の一覧と切断 (アカウントの画面・利用者の画面)", () => {
  interface Conn {
    id: string;
    plugin: string | null;
    client: string | null;
    createdAt: number;
    expiresAt: number | null;
  }

  async function listOf(cl: Client, path = "/api/me/connections"): Promise<{ connections: Conn[]; truncated: boolean }> {
    const r = await send(cl, "GET", path);
    expect(r.status, path).toBe(200);
    expect(r.headers.get("Cache-Control")).toBe("no-store");
    return json(r);
  }

  async function grantCount(userId: string): Promise<number> {
    const row = await E.DB.prepare("SELECT COUNT(*) AS n FROM grants WHERE user_id = ?1").bind(userId).first<{ n: number }>();
    return row?.n ?? 0;
  }

  it("本人は自分の接続を見て切れる。切った接続の token は通らず、D1 の権限と他の接続は残り、つなぎ直せる", async () => {
    const { cl, user } = await mfaClient(E);
    await grant(user.appUserId, [S1, S2]);
    const a1 = await authorize(cl, S1);
    const a2 = await authorize(cl, S2);

    const list = await listOf(cl);
    expect(list.truncated).toBe(false);
    expect(list.connections.map((c) => c.plugin).sort()).toEqual([S1, S2].sort());
    for (const c of list.connections) {
      // 出すのはプラグイン・アプリの名前・日時だけ (token や IP アドレスは持たない)
      expect(Object.keys(c).sort()).toEqual(["client", "createdAt", "expiresAt", "id", "plugin"]);
      expect(c.client).toBe("試験の client");
      expect(c.createdAt).toBeLessThanOrEqual(Date.now());
    }
    const listed = "event = 'account' AND user_id = ?1 AND method = 'connection.list' AND plugin_id IS NULL";
    expect(await countAudit(listed, user.appUserId)).toBe(1);

    const c1 = list.connections.find((c) => c.plugin === S1)!;
    const r = await send(cl, "DELETE", `/api/me/connections/${c1.id}`);
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ revoked: true });
    const revoked = "event = 'account' AND user_id = ?1 AND method = 'connection.revoke' AND plugin_id = ?2 AND actor = ?1";
    expect(await countAudit(revoked, user.appUserId, `p-${S1}`)).toBe(1);

    // 切った接続の token は、access も refresh も通らない
    expect((await toolsList(S1, a1.tokens.access_token)).status).toBe(401);
    expect((await refresh(a1, S1)).status).not.toBe(200);
    // 同じ人の別の接続と、D1 の権限は残る
    expect((await readRpc(await toolsList(S2, a2.tokens.access_token))).status).toBe(200);
    expect(await grantCount(user.appUserId)).toBe(2);
    // 権限が残っているので、アプリからつなぎ直せる
    const again = await authorize(cl, S1);
    expect((await readRpc(await toolsList(S1, again.tokens.access_token))).status).toBe(200);

    // もう無い id・形の違う id は 404 で、監査は増えない
    for (const id of [c1.id, "bad%20id"]) {
      const nf = await send(cl, "DELETE", `/api/me/connections/${id}`);
      expect(nf.status, id).toBe(404);
      expect(await json(nf)).toEqual({ error: "not_found" });
    }
    expect(await countAudit(revoked, user.appUserId, `p-${S1}`)).toBe(1);
  });

  it("パスワードを変えても MCP の接続は切れない (access も refresh も通り、一覧に残る)", async () => {
    const { cl, user } = await mfaClient(E);
    await grant(user.appUserId, [S1]);
    const a = await authorize(cl, S1);

    const r = await send(cl, "POST", "/api/me/password", { currentPassword: user.password, newPassword: "new-password-0002" });
    expect(r.status).toBe(200);
    expect((await readRpc(await toolsList(S1, a.tokens.access_token))).status).toBe(200);
    expect((await refresh(a, S1)).status).toBe(200);
    expect((await listOf(cl)).connections.map((c) => c.plugin)).toEqual([S1]);
    expect(await countAudit("method = 'connection.revoke' AND user_id = ?1", user.appUserId)).toBe(0);
  });

  it("別の人の接続は、id を知っていても切れない (404)。その接続は使えたまま", async () => {
    const owner = await mfaClient(E);
    await grant(owner.user.appUserId, [S1]);
    const a = await authorize(owner.cl, S1);
    const [c] = (await listOf(owner.cl)).connections;

    const other = await mfaClient(E);
    const r = await send(other.cl, "DELETE", `/api/me/connections/${c!.id}`);
    expect(r.status).toBe(404);
    expect(await json(r)).toEqual({ error: "not_found" });
    expect((await readRpc(await toolsList(S1, a.tokens.access_token))).status).toBe(200);
    expect(await countAudit("method = 'connection.revoke' AND user_id IN (?1, ?2)", owner.user.appUserId, other.user.appUserId)).toBe(0);
    // 自分の一覧に、別の人の接続は出ない
    expect((await listOf(other.cl)).connections).toEqual([]);
  });

  it("管理者は member の接続を見て切れ、監査は event='admin' で残る。管理者の接続は対象にしない (409)", async () => {
    const admin = await mfaClient(E, { role: "admin" });
    const m = await mfaClient(E);
    await grant(m.user.appUserId, [S1]);
    const a = await authorize(m.cl, S1);

    const path = `/api/users/${m.user.appUserId}/connections`;
    const list = await listOf(admin.cl, path);
    expect(list.connections.map((c) => c.plugin)).toEqual([S1]);
    const listed = "event = 'admin' AND user_id = ?1 AND method = 'connection.list' AND actor = ?2";
    expect(await countAudit(listed, m.user.appUserId, admin.user.appUserId)).toBe(1);

    const r = await send(admin.cl, "DELETE", `${path}/${list.connections[0]!.id}`);
    expect(r.status).toBe(200);
    expect(await json(r)).toEqual({ revoked: true });
    expect((await toolsList(S1, a.tokens.access_token)).status).toBe(401);
    const revoked = "event = 'admin' AND user_id = ?1 AND method = 'connection.revoke' AND plugin_id = ?2 AND actor = ?3";
    expect(await countAudit(revoked, m.user.appUserId, `p-${S1}`, admin.user.appUserId)).toBe(1);
    expect(await grantCount(m.user.appUserId)).toBe(1);

    const self = await send(admin.cl, "GET", `/api/users/${admin.user.appUserId}/connections`);
    expect(self.status).toBe(409);
    expect(await json(self)).toEqual({ error: "admin_target" });
    expect((await send(admin.cl, "GET", "/api/users/u-nobody/connections")).status).toBe(404);
  });
});
