// runtime pack の download (src/runtime/route.ts)。判定の順・拒否の形・監査・assets の読み方を確かめる。
import { env } from "cloudflare:workers";
import { beforeAll, describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import { type CatalogPlugin, runtimeAssetPath } from "../../src/catalog.ts";
import type { AppEnv } from "../../src/env.ts";
import worker from "../../src/index.ts";
import { SLUG_RE } from "../../src/api/slug.ts";
import { RATE_LIMIT_RETRY_AFTER_SEC } from "../../src/mcp/handler.ts";
import { RUNTIME_AUDIT_METHOD, RUNTIME_PATH, handleRuntime, type RuntimePackStore } from "../../src/runtime/route.ts";
import { RUNTIME_TOKEN_TTL_MS, issueRuntimeToken } from "../../src/runtime/token.ts";
import {
  ORIGIN,
  auditCount,
  fakeLimiter,
  lastAudit,
  legacyRequest,
  rpc,
  seedAccess,
  testEnv,
  toolText,
} from "../mcp/helpers.ts";

const DB = (env as unknown as AppEnv).DB;
const SECRET = (env as unknown as AppEnv).CONTINUATION_SECRET;

const PLUGIN = catalog.plugins.find((p) => p.runtime) as CatalogPlugin & { runtime: NonNullable<CatalogPlugin["runtime"]> };
const OTHER = catalog.plugins.find((p) => p.runtime && p.slug !== PLUGIN.slug)!;
const SLUG = PLUGIN.slug;
const SHA = PLUGIN.runtime.sha256;
const URL_OK = `${ORIGIN}${PLUGIN.runtime.path}`;
const NOW = 1_800_000_000_000;
const BODY = "pack-bytes";

const ACTIVE = "rt-active";

/** 読んだ path と header を記録する store の偽物。 */
function fakeStore(make: () => Response = () => new Response(BODY, { headers: { "Content-Type": "application/gzip" } })) {
  const calls: { path: string; auth: string | null }[] = [];
  const store: RuntimePackStore = {
    async get(request) {
      calls.push({ path: new URL(request.url).pathname, auth: request.headers.get("Authorization") });
      return make();
    },
  };
  return { calls, store };
}

async function tokenFor(over: Partial<{ slug: string; sha256: string; userId: string; nowMs: number }> = {}, secret = SECRET) {
  const r = await issueRuntimeToken(secret, { slug: SLUG, sha256: SHA, userId: ACTIVE, nowMs: NOW, ...over });
  return r.token;
}

function get(url: string, token?: string, init: RequestInit = {}): Request {
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  return new Request(url, { method: "GET", ...init, headers });
}

beforeAll(async () => {
  await seedAccess(DB, {
    users: [{ id: ACTIVE }, { id: "rt-nogrant" }, { id: "rt-susp", status: "suspended" }],
    plugins: [
      { slug: SLUG, published: 1 },
      { slug: OTHER.slug, published: 0 },
    ],
    grants: [
      { userId: ACTIVE, slug: SLUG },
      { userId: "rt-susp", slug: SLUG },
      { userId: ACTIVE, slug: OTHER.slug },
    ],
  });
});

describe("runtime pack の download", () => {
  it("許可された利用者には pack を返し、監査に 1 行残す (token は残さない)", async () => {
    const token = await tokenFor();
    const { calls, store } = fakeStore();
    const before = await auditCount(DB);
    const res = await handleRuntime(get(URL_OK, token), testEnv(), { nowMs: NOW, store });
    expect(res.status).toBe(200);
    expect(new TextDecoder().decode(await res.arrayBuffer())).toBe(BODY);
    expect(res.headers.get("Content-Type")).toBe("application/gzip");
    expect(res.headers.get("Cache-Control")).toBe("private, no-store");
    expect(res.headers.get("X-Content-Type-Options")).toBe("nosniff");
    expect(res.headers.get("Content-Disposition")).toBe(`attachment; filename="${SLUG}-${SHA.slice(0, 12)}.tar.gz"`);
    // assets には Authorization を渡さない。読む先は .gz で終わらない名前 (配る側に Content-Encoding を付けさせない)。
    expect(calls).toEqual([{ path: runtimeAssetPath(PLUGIN.runtime.path), auth: null }]);
    expect(calls[0]!.path).toMatch(/\.pack$/);
    expect(await auditCount(DB)).toBe(before + 1);
    const a = await lastAudit(DB);
    expect(a).toMatchObject({ event: "runtime", user_id: ACTIVE, method: RUNTIME_AUDIT_METHOD, allowed: 1, reason: null });
    expect(a?.plugin_id).toBe(`p-${SLUG}`);
    expect(a?.corr).toMatch(/^[0-9a-f]{16}$/);
    expect(token).not.toContain(a!.corr!);
  });

  it("GET 以外は 405 で、D1 にも store にも触れない", async () => {
    const token = await tokenFor();
    const { calls, store } = fakeStore();
    const before = await auditCount(DB);
    for (const method of ["POST", "PUT", "DELETE", "HEAD"]) {
      const res = await handleRuntime(get(URL_OK, token, { method }), testEnv(), { nowMs: NOW, store });
      expect(res.status).toBe(405);
      expect(res.headers.get("Allow")).toBe("GET");
    }
    expect(calls).toEqual([]);
    expect(await auditCount(DB)).toBe(before);
  });

  it("path の形が違えば 404 (大文字の hex・別の拡張子・dir の上り)", async () => {
    const token = await tokenFor();
    const { calls, store } = fakeStore();
    for (const path of [
      `/_runtime/${SLUG}/${SHA.toUpperCase()}.tar.gz`,
      `/_runtime/${SLUG}/${SHA}.tgz`,
      `/_runtime/${SLUG}/${SHA}.tar.gz/x`,
      `/_runtime/${SLUG}/${SHA.slice(1)}.tar.gz`,
      `/_runtime/../${SLUG}/${SHA}.tar.gz`,
      `/_runtime/Bad/${SHA}.tar.gz`,
      // assets 上の名前を URL として直に叩いても通さない。
      runtimeAssetPath(PLUGIN.runtime.path),
      "/_runtime/",
    ]) {
      const res = await handleRuntime(get(`${ORIGIN}${path}`, token), testEnv(), { nowMs: NOW, store });
      expect(res.status, path).toBe(404);
    }
    expect(calls).toEqual([]);
  });

  it("path の slug の部分は、slug の正本 (SLUG_RE) と同じものだけを通す", () => {
    const slugs = [SLUG, "9-lives", "a", "a".repeat(64), "a".repeat(65), "-a", "A", "a_b", "a.b", "", "a\n"];
    for (const s of slugs) {
      expect(RUNTIME_PATH.test(`/_runtime/${s}/${SHA}.tar.gz`), JSON.stringify(s)).toBe(SLUG_RE.test(s));
    }
    expect(RUNTIME_PATH.exec(`/_runtime/${SLUG}/${SHA}.tar.gz`)?.slice(1)).toEqual([SLUG, SHA]);
  });

  it("token が無い・読めない・別の pack・期限切れ・別の鍵なら 401 で、D1 に触れない", async () => {
    const { calls, store } = fakeStore();
    const before = await auditCount(DB);
    const cases: [string, string | undefined][] = [
      ["無い", undefined],
      ["読めない", "not-a-token"],
      ["長すぎる", "a".repeat(2_000)],
      ["別のプラグイン", await tokenFor({ slug: OTHER.slug })],
      ["別の sha", await tokenFor({ sha256: OTHER.runtime!.sha256 })],
      ["期限ちょうど", await tokenFor({ nowMs: NOW - RUNTIME_TOKEN_TTL_MS })],
      ["期限切れ", await tokenFor({ nowMs: NOW - RUNTIME_TOKEN_TTL_MS - 1 })],
      ["別の鍵", await tokenFor({}, "another-secret-0123456789abcdef-0123456789")],
    ];
    for (const [name, token] of cases) {
      const res = await handleRuntime(get(URL_OK, token), testEnv(), { nowMs: NOW, store });
      expect(res.status, name).toBe(401);
      expect(res.headers.get("WWW-Authenticate"), name).toBe('Bearer error="invalid_token"');
      expect(await res.text(), name).toContain("prepare_runtime をもう一度呼んで");
    }
    // scheme が Bearer でなければ token とは見なさない。
    const basic = await handleRuntime(
      new Request(URL_OK, { headers: { Authorization: `Basic ${await tokenFor()}` } }),
      testEnv(),
      { nowMs: NOW, store },
    );
    expect(basic.status).toBe(401);
    expect(calls).toEqual([]);
    expect(await auditCount(DB)).toBe(before);
  });

  it("scheme の大文字小文字は問わない", async () => {
    const { store } = fakeStore();
    const res = await handleRuntime(
      new Request(URL_OK, { headers: { Authorization: `bearer ${await tokenFor()}` } }),
      testEnv(),
      { nowMs: NOW, store },
    );
    expect(res.status).toBe(200);
  });

  it("目録の今の版でない pack は、正しい token でも 404 (版を上げた後の古い URL)", async () => {
    const oldSha = "0".repeat(64);
    const token = await tokenFor({ sha256: oldSha });
    const { calls, store } = fakeStore();
    const before = await auditCount(DB);
    const res = await handleRuntime(get(`${ORIGIN}/_runtime/${SLUG}/${oldSha}.tar.gz`, token), testEnv(), { nowMs: NOW, store });
    expect(res.status).toBe(404);
    expect(await res.text()).toContain("この版の pack はもうありません");
    // 目録に無い slug も同じ。
    const ghost = await handleRuntime(
      get(`${ORIGIN}/_runtime/no-such-plugin/${SHA}.tar.gz`, await tokenFor({ slug: "no-such-plugin" })),
      testEnv(),
      { nowMs: NOW, store },
    );
    expect(ghost.status).toBe(404);
    expect(calls).toEqual([]);
    expect(await auditCount(DB)).toBe(before);
  });

  it("回数制限を超えたら 429 で、利用者ごとの鍵を使い、D1 に触れない", async () => {
    const limited = fakeLimiter(false);
    const { calls, store } = fakeStore();
    const before = await auditCount(DB);
    const res = await handleRuntime(get(URL_OK, await tokenFor()), testEnv({ MCP_RATE_LIMITER: limited.limiter }), {
      nowMs: NOW,
      store,
    });
    expect(res.status).toBe(429);
    expect(res.headers.get("Retry-After")).toBe(String(RATE_LIMIT_RETRY_AFTER_SEC));
    expect(limited.keys).toEqual([`runtime:${ACTIVE}`]);
    expect(calls).toEqual([]);
    expect(await auditCount(DB)).toBe(before);
    // binding が無いときも断る (fail closed)。
    const none = await handleRuntime(get(URL_OK, await tokenFor()), testEnv({ MCP_RATE_LIMITER: undefined as unknown as RateLimit }), {
      nowMs: NOW,
      store,
    });
    expect(none.status).toBe(429);
  });

  it("権限が無い・停止中・非公開なら、期限内の token でも 403 で、拒否も監査に残す", async () => {
    const { calls, store } = fakeStore();
    const cases: { name: string; token: string; url: string; reason: string }[] = [
      { name: "grant が無い", token: await tokenFor({ userId: "rt-nogrant" }), url: URL_OK, reason: "no_grant" },
      { name: "停止中", token: await tokenFor({ userId: "rt-susp" }), url: URL_OK, reason: "suspended" },
      { name: "利用者が無い", token: await tokenFor({ userId: "rt-missing" }), url: URL_OK, reason: "no_user" },
      {
        name: "非公開",
        token: await tokenFor({ slug: OTHER.slug, sha256: OTHER.runtime!.sha256 }),
        url: `${ORIGIN}${OTHER.runtime!.path}`,
        reason: "unpublished",
      },
    ];
    for (const c of cases) {
      const before = await auditCount(DB);
      const res = await handleRuntime(get(c.url, c.token), testEnv(), { nowMs: NOW, store });
      expect(res.status, c.name).toBe(403);
      expect(await res.text(), c.name).not.toContain(c.reason);
      expect(await auditCount(DB), c.name).toBe(before + 1);
      expect(await lastAudit(DB), c.name).toMatchObject({ event: "runtime", allowed: 0, reason: c.reason });
    }
    expect(calls).toEqual([]);
  });

  it("assets に無い (SPA の index.html・404・例外) ときは 404", async () => {
    const token = await tokenFor();
    const makers: [string, RuntimePackStore][] = [
      ["index.html", fakeStore(() => new Response("<!doctype html>", { headers: { "Content-Type": "text/html; charset=utf-8" } })).store],
      ["404", fakeStore(() => new Response("missing", { status: 404 })).store],
      ["本文なし", fakeStore(() => new Response(null, { headers: { "Content-Type": "application/gzip" } })).store],
      [
        "例外",
        {
          async get() {
            throw new TypeError("boom");
          },
        },
      ],
    ];
    for (const [name, store] of makers) {
      const res = await handleRuntime(get(URL_OK, token), testEnv(), { nowMs: NOW, store });
      expect(res.status, name).toBe(404);
      expect(res.headers.get("Content-Type"), name).toBe("text/plain; charset=utf-8");
    }
  });

  it("Worker の入口は /_runtime/ を SPA に渡さず route に回す", async () => {
    const ctx = { waitUntil() {}, passThroughOnException() {} } as unknown as ExecutionContext;
    const res = await worker.fetch(new Request(URL_OK), testEnv(), ctx);
    expect(res.status).toBe(401);
    expect(res.headers.get("Content-Type")).toBe("text/plain; charset=utf-8");
  });

  it("prepare_runtime の手順に入っている URL と token で、そのまま落とせる", async () => {
    const r = await rpc(legacyRequest(SLUG, "tools/call", { name: "prepare_runtime", arguments: {} }), {
      userId: ACTIVE,
      plugin: SLUG,
    });
    const text = toolText(r);
    const token = /Authorization: Bearer ([^']+)'/.exec(text)?.[1];
    const url = new RegExp(`'(${ORIGIN.replace(/[.]/g, "\\.")}/_runtime/[^']+)'`).exec(text)?.[1];
    expect(token).toBeTruthy();
    expect(url).toBe(URL_OK);
    const { store } = fakeStore();
    const res = await handleRuntime(get(url!, token), testEnv(), { store });
    expect(res.status).toBe(200);
  });
});

// 利用者に見せる取消の文 (src/mcp/prep-text.ts の PREP_TEXT.revokeConnection・revokePermission) の元になる事実。
describe("取消と runtime pack の download", () => {
  it("接続 (KV の OAuth の grant) は見ないので、接続を取り消しても、出した token は期限まで通る", async () => {
    const read: string[] = [];
    const kv = new Proxy(
      {},
      {
        get(_target, key) {
          read.push(String(key));
          throw new Error("runtime pack の門は KV を読まない");
        },
      },
    ) as unknown as KVNamespace;
    const { store } = fakeStore();
    const res = await handleRuntime(get(URL_OK, await tokenFor()), testEnv({ OAUTH_KV: kv }), {
      nowMs: NOW + RUNTIME_TOKEN_TTL_MS - 1,
      store,
    });
    expect(res.status).toBe(200);
    expect(read).toEqual([]);
  });

  it("権限を外すと、外す前に出した token でも、期限の内に 403 になる", async () => {
    const user = "rt-revoked";
    await seedAccess(DB, { users: [{ id: user }], plugins: [], grants: [{ userId: user, slug: SLUG }] });
    const token = await tokenFor({ userId: user });
    const { calls, store } = fakeStore();
    expect((await handleRuntime(get(URL_OK, token), testEnv(), { nowMs: NOW, store })).status).toBe(200);
    await DB.prepare("DELETE FROM grants WHERE user_id = ?1 AND plugin_id = ?2").bind(user, `p-${SLUG}`).run();
    const res = await handleRuntime(get(URL_OK, token), testEnv(), { nowMs: NOW + 1, store });
    expect(res.status).toBe(403);
    expect(await lastAudit(DB)).toMatchObject({ event: "runtime", user_id: user, allowed: 0, reason: "no_grant" });
    // pack を読んだのは、外す前の 1 回だけ。
    expect(calls.length).toBe(1);
  });
});
