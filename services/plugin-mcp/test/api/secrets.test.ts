// 署名の鍵 (BETTER_AUTH_SECRET・CONTINUATION_SECRET) が足りない Worker は、入口でどの経路も動かさない。
// secret を入れ忘れて deploy すると、better-auth は誰でも知っている既定の鍵で session に署名してしまうため。
import { createExecutionContext, waitOnExecutionContext } from "cloudflare:test";
import { describe, expect, it, vi } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import { type AppEnv, MIN_SECRET_LENGTH, weakSecrets } from "../../src/env.ts";
import worker from "../../src/index.ts";
import { ORIGIN, testEnv } from "../mcp/helpers.ts";

const GOOD = "a".repeat(MIN_SECRET_LENGTH);
const FALLBACK = "better-auth-secret-12345678901234567890";
const [S1] = catalog.plugins.map((p) => p.slug) as [string];

type WorkerRequest = Parameters<typeof worker.fetch>[0];

async function hit(path: string, e: AppEnv): Promise<Response> {
  const ctx = createExecutionContext();
  const res = await worker.fetch(new Request(`${ORIGIN}${path}`) as WorkerRequest, e, ctx);
  await waitOnExecutionContext(ctx);
  return res;
}

describe("weakSecrets", () => {
  it("十分な長さの 2 つの鍵なら空", () => {
    expect(weakSecrets({ BETTER_AUTH_SECRET: GOOD, CONTINUATION_SECRET: GOOD })).toEqual([]);
  });

  it("無い・空・短い・既定値の鍵の名前を返す (値は返さない)", () => {
    const missing = { CONTINUATION_SECRET: GOOD } as unknown as Parameters<typeof weakSecrets>[0];
    expect(weakSecrets(missing)).toEqual(["BETTER_AUTH_SECRET"]);
    expect(weakSecrets({ BETTER_AUTH_SECRET: "", CONTINUATION_SECRET: GOOD })).toEqual(["BETTER_AUTH_SECRET"]);
    expect(weakSecrets({ BETTER_AUTH_SECRET: GOOD, CONTINUATION_SECRET: "a".repeat(MIN_SECRET_LENGTH - 1) })).toEqual([
      "CONTINUATION_SECRET",
    ]);
    expect(weakSecrets({ BETTER_AUTH_SECRET: FALLBACK, CONTINUATION_SECRET: FALLBACK })).toEqual([
      "BETTER_AUTH_SECRET",
      "CONTINUATION_SECRET",
    ]);
  });
});

describe("入口", () => {
  it("鍵が足りなければ、API・MCP・OAuth のどれも 503 にして、鍵の名前だけを残す", async () => {
    const log = vi.spyOn(console, "error").mockImplementation(() => {});
    try {
      const e = testEnv({ BETTER_AUTH_SECRET: FALLBACK });
      for (const path of ["/api/session", `/${S1}/mcp`, "/.well-known/oauth-authorization-server", "/authorize"]) {
        const res = await hit(path, e);
        expect(res.status, path).toBe(503);
        expect(res.headers.get("Cache-Control"), path).toBe("no-store");
      }
      const logged = log.mock.calls.map((c) => c.join(" ")).join("\n");
      expect(logged).toContain("BETTER_AUTH_SECRET");
      expect(logged).not.toContain(FALLBACK);
    } finally {
      log.mockRestore();
    }
  });

  it("鍵が揃っていれば、いつもどおり振り分ける", async () => {
    const res = await hit("/.well-known/oauth-authorization-server", testEnv());
    expect(res.status).toBe(200);
  });
});
