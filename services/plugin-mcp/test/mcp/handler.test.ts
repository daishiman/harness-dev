// MCP の入口 (T06)。handler を直接呼び、入口の検査の順番・拒否の形・回数の制限・監査を確かめる。
import { SERVER_INFO_META_KEY } from "@modelcontextprotocol/server";
import { env } from "cloudflare:workers";
import { beforeAll, describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import { SLUG_RE } from "../../src/api/slug.ts";
import type { AppEnv } from "../../src/env.ts";
import {
  DENIED_CODE,
  MAX_BODY_BYTES,
  MCP_PATH_RE,
  MCP_SCOPE,
  RATE_LIMITED_CODE,
  RATE_LIMIT_RETRY_AFTER_SEC,
  auditMethod,
} from "../../src/mcp/handler.ts";
import { SCOPE } from "../../src/oauth/server.ts";
import {
  MODERN,
  auditCount,
  call,
  fakeLimiter,
  lastAudit,
  legacyRequest,
  mcpUrl,
  modernRequest,
  readRpc,
  rpc,
  seedAccess,
  testEnv,
  toolText,
} from "./helpers.ts";

const DB = (env as unknown as AppEnv).DB;

const SDP = "system-dev-planner";
const XLP = "x-longpost-creator";
const HC = "harness-creator";
const DG = "dev-graph";
/** plugins の行を入れない slug (no_plugin を作る)。catalog には在る。 */
const NO_ROW = "prompt-creator";

const ACTIVE = { userId: "u-active", plugin: SDP };
const asUser = (userId: string, plugin: string) => ({ userId, plugin });

beforeAll(async () => {
  await seedAccess(DB, {
    users: [{ id: "u-active" }, { id: "u-susp", status: "suspended" }, { id: "u-nogrant" }],
    plugins: [
      { slug: SDP, published: 1 },
      { slug: XLP, published: 1 },
      { slug: DG, published: 1 },
      { slug: HC, published: 0 },
    ],
    grants: [
      { userId: "u-active", slug: SDP },
      { userId: "u-active", slug: XLP },
      { userId: "u-active", slug: DG },
      { userId: "u-active", slug: HC },
      { userId: "u-susp", slug: SDP },
    ],
  });
});

function post(slug: string, body: BodyInit, headers: Record<string, string> = {}) {
  return new Request(mcpUrl(slug), {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream", ...headers },
    body,
  });
}

describe("定数", () => {
  it("MCP_SCOPE は OAuth の SCOPE と同じ", () => {
    expect(MCP_SCOPE).toBe(SCOPE);
  });
  it("拒否の code は JSON-RPC の実装定義の範囲で、MCP が予約した番号ではない", () => {
    expect(DENIED_CODE).toBeGreaterThanOrEqual(-32099);
    expect(DENIED_CODE).toBeLessThanOrEqual(-32000);
    // MCP が使う番号 (header の食い違い・URL elicitation など)。
    for (const reserved of [-32002, -32020, -32021, -32022, -32042]) expect(DENIED_CODE).not.toBe(reserved);
  });
});

describe("入口の検査 (D1 に触れる前に断る)", () => {
  it("catalog に無い slug と、/mcp 以外の path は 404", async () => {
    const before = await auditCount(DB);
    for (const path of ["/no-such-plugin/mcp", `/${SDP}/mcp/extra`, `/${SDP}`, "/mcp"]) {
      const res = await call(new Request(`http://localhost:5173${path}`, { method: "POST" }), ACTIVE);
      expect(res.status, path).toBe(404);
    }
    expect(await auditCount(DB)).toBe(before);
  });

  it("path の slug の部分は、slug の正本 (SLUG_RE) と同じものだけを通す (長さの上限も同じ)", () => {
    const slugs = [SDP, "9-lives", "a", "a".repeat(64), "a".repeat(65), "-a", "A", "a_b", "a.b", "", "a\n"];
    for (const s of slugs) {
      expect(MCP_PATH_RE.test(`/${s}/mcp`), JSON.stringify(s)).toBe(SLUG_RE.test(s));
    }
    expect(MCP_PATH_RE.exec(`/${SDP}/mcp`)?.[1]).toBe(SDP);
  });

  it("scope に mcp が無い token は 403 insufficient_scope", async () => {
    const res = await call(legacyRequest(SDP, "tools/list"), ACTIVE, testEnv(), ["other"]);
    expect(res.status).toBe(403);
    expect(res.headers.get("WWW-Authenticate")).toContain('error="insufficient_scope"');
    expect(res.headers.get("WWW-Authenticate")).toContain('scope="mcp"');
    expect(await res.json()).toMatchObject({ error: "insufficient_scope" });
  });

  it("許されない Origin は 403。公開 origin と、Origin が無い要求 (CLI) は通す", async () => {
    const bad = await call(legacyRequest(SDP, "ping", undefined, { Origin: "https://evil.example" }), ACTIVE);
    expect(bad.status).toBe(403);
    const same = await call(legacyRequest(SDP, "ping", undefined, { Origin: "http://localhost:5173" }), ACTIVE);
    expect(same.status).toBe(200);
    const none = await call(legacyRequest(SDP, "ping"), ACTIVE);
    expect(none.status).toBe(200);
  });

  it("POST 以外は 405 で Allow: POST", async () => {
    for (const method of ["GET", "DELETE", "PUT"]) {
      const res = await call(new Request(mcpUrl(SDP), { method }), ACTIVE);
      expect(res.status, method).toBe(405);
      expect(res.headers.get("Allow")).toBe("POST");
    }
  });

  it("Content-Type が JSON でなければ 415", async () => {
    const res = await call(
      new Request(mcpUrl(SDP), { method: "POST", headers: { "Content-Type": "text/plain" }, body: "{}" }),
      ACTIVE,
    );
    expect(res.status).toBe(415);
    expect((await readRpc(res)).body.error?.code).toBe(-32700);
  });

  it("Content-Length が上限を超えると、本文を読まずに 413", async () => {
    const res = await call(post(SDP, "{}", { "Content-Length": String(MAX_BODY_BYTES + 1) }), ACTIVE);
    expect(res.status).toBe(413);
  });

  it("Content-Length が無くても、実際の長さが上限を超えたら 413 (stream を途中で止める)", async () => {
    const chunk = new TextEncoder().encode("x".repeat(64 * 1024));
    let sent = 0;
    const stream = new ReadableStream<Uint8Array>({
      pull(c) {
        if (sent > MAX_BODY_BYTES * 2) return c.close();
        sent += chunk.byteLength;
        c.enqueue(chunk);
      },
    });
    const req = new Request(mcpUrl(SDP), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: stream,
      // @ts-expect-error workerd の Request は duplex を要しないが、型の上では要る環境がある。
      duplex: "half",
    });
    const res = await call(req, ACTIVE);
    expect(res.status).toBe(413);
    // 上限を少し超えたところで読むのをやめている。
    expect(sent).toBeLessThan(MAX_BODY_BYTES + 256 * 1024);
  });

  it("JSON として読めない本文と、UTF-8 として不正な本文は 400 / -32700", async () => {
    const a = await readRpc(await call(post(SDP, "{not json"), ACTIVE));
    expect(a.status).toBe(400);
    expect(a.body.error?.code).toBe(-32700);
    const b = await readRpc(await call(post(SDP, new Uint8Array([0x7b, 0xff, 0x7d])), ACTIVE));
    expect(b.status).toBe(400);
    expect(b.body.error?.code).toBe(-32700);
  });

  it("batch (配列) は 400 / -32600", async () => {
    const body = JSON.stringify([{ jsonrpc: "2.0", id: 1, method: "ping" }]);
    const r = await readRpc(await call(post(SDP, body), ACTIVE));
    expect(r.status).toBe(400);
    expect(r.body.error?.code).toBe(-32600);
  });

  it("通知は 202 で受け流し、D1 にも回数の制限にも触れない", async () => {
    const before = await auditCount(DB);
    const lim = fakeLimiter();
    const res = await call(
      post(SDP, JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" })),
      ACTIVE,
      testEnv({ MCP_RATE_LIMITER: lim.limiter }),
    );
    expect(res.status).toBe(202);
    expect(await res.text()).toBe("");
    expect(lim.keys).toEqual([]);
    expect(await auditCount(DB)).toBe(before);
  });

  it("JSON-RPC の要求の形でないもの (応答・method 無し) は 400 / -32600", async () => {
    for (const body of [{ jsonrpc: "2.0", id: 1, result: {} }, { jsonrpc: "2.0", id: 1 }, { hello: "world" }]) {
      const r = await readRpc(await call(post(SDP, JSON.stringify(body)), ACTIVE));
      expect(r.status, JSON.stringify(body)).toBe(400);
      expect(r.body.error?.code).toBe(-32600);
    }
  });

  it("subscriptions/listen は -32601 (通知の stream を持たない)", async () => {
    const before = await auditCount(DB);
    const r = await rpc(modernRequest(SDP, "subscriptions/listen", {}), ACTIVE);
    expect(r.status).toBe(200);
    expect(r.body.error?.code).toBe(-32601);
    expect(await auditCount(DB)).toBe(before);
  });

  it("token の props と path のプラグインが食い違えば 403 / 拒否の code", async () => {
    const r = await rpc(legacyRequest(XLP, "tools/list"), ACTIVE);
    expect(r.status).toBe(403);
    expect(r.body.error?.code).toBe(DENIED_CODE);
  });
});

describe("回数の制限", () => {
  it("超えたら 429 と Retry-After。D1 には触れない", async () => {
    const before = await auditCount(DB);
    const lim = fakeLimiter(false);
    const res = await call(legacyRequest(SDP, "tools/list"), ACTIVE, testEnv({ MCP_RATE_LIMITER: lim.limiter }));
    const r = await readRpc(res);
    expect(r.status).toBe(429);
    expect(res.headers.get("Retry-After")).toBe(String(RATE_LIMIT_RETRY_AFTER_SEC));
    expect(r.body.error?.code).toBe(RATE_LIMITED_CODE);
    expect(lim.keys).toEqual(["u-active"]);
    expect(await auditCount(DB)).toBe(before);
  });

  it("制限の key は内部 ID (email や token ではない)", async () => {
    const lim = fakeLimiter();
    await call(legacyRequest(SDP, "ping"), ACTIVE, testEnv({ MCP_RATE_LIMITER: lim.limiter }));
    expect(lim.keys).toEqual(["u-active"]);
  });

  it("binding が無ければ断る (fail closed)", async () => {
    const r = await rpc(
      legacyRequest(SDP, "ping"),
      ACTIVE,
      testEnv({ MCP_RATE_LIMITER: undefined as unknown as RateLimit }),
    );
    expect(r.status).toBe(429);
  });
});

describe("権限の確認と監査", () => {
  const cases = [
    { name: "利用者が無い", props: asUser("u-missing", SDP), reason: "no_user" },
    { name: "停止中の利用者", props: asUser("u-susp", SDP), reason: "suspended" },
    { name: "プラグインの行が無い", props: asUser("u-active", NO_ROW), reason: "no_plugin" },
    { name: "非公開のプラグイン", props: asUser("u-active", HC), reason: "unpublished" },
    { name: "grant が無い", props: asUser("u-nogrant", SDP), reason: "no_grant" },
  ] as const;

  for (const c of cases) {
    it(`${c.name}: tools/list は 200 の JSON-RPC error (${DENIED_CODE})、監査に理由が残る`, async () => {
      const before = await auditCount(DB);
      const r = await rpc(legacyRequest(c.props.plugin, "tools/list"), c.props);
      expect(r.status).toBe(200);
      expect(r.body.error?.code).toBe(DENIED_CODE);
      expect(r.body.error?.message).toContain("権限がありません");
      expect(await auditCount(DB)).toBe(before + 1);
      const row = await lastAudit(DB);
      expect(row).toMatchObject({ event: "mcp", user_id: c.props.userId, method: "tools/list", allowed: 0, reason: c.reason });
    });
  }

  it("legacy の tools/call の拒否は isError の結果 (印は付けない)", async () => {
    const r = await rpc(legacyRequest(SDP, "tools/call", { name: "get_skill", arguments: { skill: "x" } }), asUser("u-nogrant", SDP));
    expect(r.status).toBe(200);
    expect(r.body.error).toBeUndefined();
    expect(r.body.result?.isError).toBe(true);
    expect(toolText(r)).toContain("権限がありません");
    expect(r.body.result?.resultType).toBeUndefined();
    expect(r.body.result?._meta).toBeUndefined();
  });

  it("modern の tools/call の拒否には resultType と serverInfo を付ける", async () => {
    const r = await rpc(
      modernRequest(SDP, "tools/call", { name: "get_skill", arguments: { skill: "x" } }),
      asUser("u-nogrant", SDP),
    );
    expect(r.status).toBe(200);
    expect(r.body.result?.isError).toBe(true);
    expect(r.body.result?.resultType).toBe("complete");
    expect(r.body.result?._meta?.[SERVER_INFO_META_KEY]).toMatchObject({ name: `plugin-mcp-${SDP}` });
  });

  it("modern の tools/list の拒否は -32003", async () => {
    const r = await rpc(modernRequest(SDP, "tools/list"), asUser("u-susp", SDP));
    expect(r.status).toBe(200);
    expect(r.body.error?.code).toBe(DENIED_CODE);
  });

  it("許可された呼び出しも監査に残り、tools/call は tool 名まで、continuation は hash の先頭だけ", async () => {
    await rpc(legacyRequest(SDP, "tools/list"), ACTIVE);
    expect(await lastAudit(DB)).toMatchObject({ method: "tools/list", allowed: 1, reason: null, corr: null });

    const cont = "c".repeat(40);
    await rpc(
      legacyRequest(SDP, "tools/call", {
        name: "run_script",
        arguments: { script: "validate-json-schema-subset", continuation: cont },
      }),
      ACTIVE,
    );
    const row = await lastAudit(DB);
    expect(row?.method).toBe("tools/call:run_script");
    expect(row?.corr).toMatch(/^[0-9a-f]{16}$/);
    expect(row?.corr).not.toContain(cont.slice(0, 8));
  });

  it("取消は次の呼び出しから効く (isolate に結果を残さない)", async () => {
    await seedAccess(DB, { users: [{ id: "u-revoke" }], plugins: [], grants: [{ userId: "u-revoke", slug: SDP }] });
    const who = asUser("u-revoke", SDP);
    const ok = await rpc(legacyRequest(SDP, "tools/list"), who);
    expect(ok.body.result?.tools).toBeDefined();
    await DB.prepare("DELETE FROM grants WHERE user_id = 'u-revoke'").run();
    const denied = await rpc(legacyRequest(SDP, "tools/list"), who);
    expect(denied.body.error?.code).toBe(DENIED_CODE);
  });
});

describe("auditMethod", () => {
  const req = (method: string, params?: unknown) => ({ jsonrpc: "2.0" as const, id: 1, method, params: params as never });
  it("tools/call は tool 名を付け、想定外の名前は ?", () => {
    expect(auditMethod(req("tools/call", { name: "get_skill" }))).toBe("tools/call:get_skill");
    expect(auditMethod(req("tools/call", { name: "Bad Name!" }))).toBe("tools/call:?");
    expect(auditMethod(req("tools/call", { name: "a".repeat(41) }))).toBe("tools/call:?");
    expect(auditMethod(req("tools/call", {}))).toBe("tools/call:?");
  });
  it("method は形が想定外なら ?", () => {
    expect(auditMethod(req("resources/read"))).toBe("resources/read");
    expect(auditMethod(req("x".repeat(65)))).toBe("?");
    expect(auditMethod(req("drop table;"))).toBe("?");
  });
});

describe("許可された呼び出し (SDK まで届く)", () => {
  it("legacy の initialize: serverInfo・instructions・capabilities", async () => {
    const r = await rpc(
      legacyRequest(SDP, "initialize", {
        protocolVersion: "2025-11-25",
        capabilities: {},
        clientInfo: { name: "test", version: "0" },
      }),
      ACTIVE,
    );
    expect(r.status).toBe(200);
    const result = r.body.result as {
      serverInfo: { name: string; version: string };
      instructions: string;
      capabilities: Record<string, { listChanged?: boolean }>;
    };
    expect(result.serverInfo.name).toBe(`plugin-mcp-${SDP}`);
    expect(result.instructions).toContain("run-system-dev-plan");
    expect(result.capabilities.tools).toBeDefined();
    expect(result.capabilities.prompts).toBeDefined();
    expect(result.capabilities.resources).toBeDefined();
  });

  it("legacy の tools/list: 持っている部品に応じて出す (script→run_script・subagent→get_agent・pack→prepare_runtime)", async () => {
    const sdp = await rpc(legacyRequest(SDP, "tools/list"), ACTIVE);
    const names = (sdp.body.result?.tools as { name: string }[]).map((t) => t.name).sort();
    // slash command を持つので get_command も出す (/ の一覧に prompt が出ない client のため)。
    expect(names).toEqual(["get_agent", "get_command", "get_reference", "get_skill", "prepare_runtime", "run_script"]);

    // dev-graph は移した script を持たない (run_script を出さない)。
    const dg = await rpc(legacyRequest(DG, "tools/list"), asUser("u-active", DG));
    expect((dg.body.result?.tools as { name: string }[]).map((t) => t.name).sort()).toEqual([
      "get_agent",
      "get_command",
      "get_reference",
      "get_skill",
      "prepare_runtime",
    ]);
  });

  it("tools は読むだけの印 (readOnlyHint) を持つ", async () => {
    const r = await rpc(legacyRequest(SDP, "tools/list"), ACTIVE);
    for (const t of r.body.result?.tools as { name: string; annotations?: { readOnlyHint?: boolean } }[]) {
      expect(t.annotations?.readOnlyHint, t.name).toBe(true);
    }
  });

  it("modern の tools/list は resultType・cache の印・serverInfo を持つ", async () => {
    const r = await rpc(modernRequest(SDP, "tools/list"), ACTIVE);
    expect(r.status).toBe(200);
    expect(r.body.result?.resultType).toBe("complete");
    expect(r.body.result?._meta?.[SERVER_INFO_META_KEY]).toMatchObject({ name: `plugin-mcp-${SDP}` });
    expect((r.body.result?.tools as unknown[]).length).toBe(6);
  });

  it("modern の server/discover が通る", async () => {
    const r = await rpc(modernRequest(SDP, "server/discover"), ACTIVE);
    expect(r.status).toBe(200);
    expect(r.body.error).toBeUndefined();
    expect(r.body.result?.resultType).toBe("complete");
  });

  it("modern で header の版と本文の版が食い違えば SDK が断る", async () => {
    const r = await rpc(modernRequest(SDP, "tools/list", {}, { "MCP-Protocol-Version": "2025-11-25" }), ACTIVE);
    expect(r.body.error).toBeDefined();
    expect(r.body.result).toBeUndefined();
  });

  it("get_skill: 本文を返し、知らない skill は一覧つきの isError", async () => {
    const ok = await rpc(
      modernRequest(SDP, "tools/call", { name: "get_skill", arguments: { skill: "run-system-dev-plan" } }),
      ACTIVE,
    );
    expect(ok.body.result?.isError).not.toBe(true);
    expect(toolText(ok)).toContain("run-system-dev-plan");

    const ng = await rpc(
      modernRequest(SDP, "tools/call", { name: "get_skill", arguments: { skill: "nope" } }),
      ACTIVE,
    );
    expect(ng.body.result?.isError).toBe(true);
    expect(toolText(ng)).toContain("使える skill:");
    expect(toolText(ng)).toContain("run-skill-feedback");
  });

  it("get_reference: プラグインの根からの相対で読め、2 ページ目は page で読む", async () => {
    const dg = asUser("u-active", DG);
    const p1 = await rpc(
      legacyRequest(DG, "tools/call", { name: "get_reference", arguments: { path: "references/execution-tracker-contract.md" } }),
      dg,
    );
    expect(toolText(p1)).toContain("（1/2 ページ）");
    expect(toolText(p1)).toContain("page=2");
    const p2 = await rpc(
      legacyRequest(DG, "tools/call", {
        name: "get_reference",
        arguments: { path: "references/execution-tracker-contract.md", page: 2 },
      }),
      dg,
    );
    expect(toolText(p2)).toContain("（2/2 ページ）");
    const out = await rpc(
      legacyRequest(DG, "tools/call", { name: "get_reference", arguments: { path: "../../etc/passwd" } }),
      dg,
    );
    expect(out.body.result?.isError).toBe(true);
  });

  it("run_script: 同梱 script を動かせる", async () => {
    const r = await rpc(
      legacyRequest(XLP, "tools/call", {
        name: "run_script",
        arguments: { script: "validate-title", args: { title: "短い題" } },
      }),
      asUser("u-active", XLP),
    );
    expect(r.status).toBe(200);
    expect(r.body.error).toBeUndefined();
    expect(toolText(r).length).toBeGreaterThan(0);
  });

  it("prompts/list は userInvocable の skill と slash command、prompts/get は本文と依頼文", async () => {
    const list = await rpc(legacyRequest(SDP, "prompts/list"), ACTIVE);
    const prompts = list.body.result?.prompts as { name: string; arguments?: { name: string }[] }[];
    expect(prompts.map((p) => p.name).sort()).toEqual(["run-skill-feedback", "run-system-dev-plan", "system-dev-plan"]);
    // 本文に $ARGUMENTS がある command だけが引数を持つ。skill の prompt は引数を持たない。
    expect(prompts.find((p) => p.name === "system-dev-plan")?.arguments?.map((a) => a.name)).toEqual(["arguments"]);
    expect(prompts.find((p) => p.name === "run-system-dev-plan")?.arguments ?? []).toEqual([]);

    const cmd = await rpc(legacyRequest(SDP, "prompts/get", { name: "system-dev-plan", arguments: { arguments: "init" } }), ACTIVE);
    const cmdText = (cmd.body.result?.messages as { content: { text: string } }[])[0]?.content.text ?? "";
    expect(cmdText).toContain("これは system-dev-planner の slash command「/system-dev-plan」の本文です。");
    // get_command も同じ本文を返す (prompt が / の一覧に出ない client のため)。
    const viaTool = await rpc(
      legacyRequest(SDP, "tools/call", { name: "get_command", arguments: { name: "/system-dev-plan", arguments: "init" } }),
      ACTIVE,
    );
    expect(toolText(viaTool)).toBe(cmdText);
    expect(cmdText).not.toContain("$ARGUMENTS");

    const got = await rpc(legacyRequest(SDP, "prompts/get", { name: "run-system-dev-plan" }), ACTIVE);
    const msgs = got.body.result?.messages as { role: string; content: { type: string; text: string } }[];
    expect(msgs[0]?.role).toBe("user");
    expect(msgs[0]?.content.text).toContain("skill「run-system-dev-plan」の手順に従って作業を進めてください。");
  });

  it("resources/list と resources/read (modern)", async () => {
    const list = await rpc(modernRequest(SDP, "resources/list"), ACTIVE);
    expect(list.body.result?.resultType).toBe("complete");
    const resources = list.body.result?.resources as { uri: string; name: string; mimeType: string }[];
    const skillMd = resources.find((r) => r.name === "skills/run-system-dev-plan/SKILL.md");
    expect(skillMd?.uri).toBe(`plugin-mcp://${SDP}/skills/run-system-dev-plan/SKILL.md`);
    expect(skillMd?.mimeType).toBe("text/markdown");

    const read = await rpc(modernRequest(SDP, "resources/read", { uri: skillMd!.uri }), ACTIVE);
    const contents = read.body.result?.contents as { uri: string; text: string; mimeType: string }[];
    expect(contents[0]?.uri).toBe(skillMd!.uri);
    expect(contents[0]?.text.length).toBeGreaterThan(0);

    const missing = await rpc(modernRequest(SDP, "resources/read", { uri: `plugin-mcp://${SDP}/no/such.md` }), ACTIVE);
    // 2026-07-28 の仕様では、見つからない資料は -32602 (引数の誤り) と data.uri で返す (-32002 は受け取り側の互換だけ)。
    expect(missing.body.error?.code).toBe(-32602);
    expect(missing.body.error?.data).toMatchObject({ uri: `plugin-mcp://${SDP}/no/such.md` });
  });

  it("応答に token の値が出ない", async () => {
    const res = await call(legacyRequest(SDP, "tools/list"), ACTIVE);
    expect(await res.text()).not.toContain("secret-token-value");
  });
});

describe("全プラグイン", () => {
  it("23 件すべてで server/discover と tools/list が通る (非公開の 1 件は拒否)", async () => {
    const slugs = catalog.plugins.map((p) => p.slug);
    expect(slugs.length).toBe(23);
    await seedAccess(DB, {
      users: [{ id: "u-all" }],
      plugins: slugs.map((slug) => ({ slug, published: 1 as const })),
      grants: slugs.map((slug) => ({ userId: "u-all", slug })),
    });
    // harness-creator は上で非公開にしてあるので、拒否されることを確かめる。
    for (const slug of slugs) {
      const who = asUser("u-all", slug);
      if (slug === HC) {
        expect((await rpc(legacyRequest(slug, "tools/list"), who)).body.error?.code).toBe(DENIED_CODE);
        continue;
      }
      const init = await rpc(modernRequest(slug, "server/discover"), who);
      expect(init.status, slug).toBe(200);
      expect(init.body.error, slug).toBeUndefined();
      const tools = await rpc(legacyRequest(slug, "tools/list"), who);
      expect((tools.body.result?.tools as unknown[]).length, slug).toBeGreaterThanOrEqual(2);
    }
  });

  it(`modern の版は ${MODERN}`, () => {
    expect(MODERN).toBe("2026-07-28");
  });
});
