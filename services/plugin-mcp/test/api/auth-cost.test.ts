// 認証の CPU を Free の上限 (要求ごとに 10 ms) に収めるための 2 つの約束。
//   1. session cookie の無い要求は Better Auth を組み立てない (src/auth/auth.ts の getViewer の入口で断る)。
//      新しい isolate での組み立てと最初の getSession は数十 ms かかるので、ログイン前の画面ごとに払わせない。
//   2. 実行時の schema 検査を切っても (src/auth/options.ts の validateSchema: false)、migration の schema は
//      Better Auth が書く形と合っている。本番と同じ設定のまま、明示の検査 (explicitSchemaCheck) で確かめる。
import { createExecutionContext, waitOnExecutionContext } from "cloudflare:test";
import { betterAuth } from "better-auth";
import { describe, expect, it } from "vitest";
import { createAuth, getViewer } from "../../src/auth/auth.ts";
import { authOptions } from "../../src/auth/options.ts";
import type { AppEnv } from "../../src/env.ts";
import worker from "../../src/index.ts";
import { ORIGIN, testEnv } from "../mcp/helpers.ts";

const TOUCHED = "D1 に触れた";

/** DB を読んだ瞬間に例外になる env。Better Auth の組み立て (build) は database: env.DB を最初に読む。 */
function envWithoutDb(): AppEnv {
  const e = testEnv();
  Object.defineProperty(e, "DB", {
    get() {
      throw new Error(TOUCHED);
    },
  });
  return e;
}

function headers(cookie?: string): Headers {
  return new Headers(cookie === undefined ? {} : { Cookie: cookie });
}

describe("session cookie の無い要求", () => {
  it("cookie が無い・関係の無い cookie だけなら、D1 にも Better Auth にも触れずに null", async () => {
    const e = envWithoutDb();
    expect(await getViewer(e, headers())).toBeNull();
    expect(await getViewer(e, headers("theme=dark; other=1"))).toBeNull();
  });

  it("session cookie があれば (http の名前でも https の __Secure- 付きでも)、Better Auth に確かめさせる", async () => {
    for (const cookie of ["better-auth.session_token=x", "__Secure-better-auth.session_token=x"]) {
      await expect(getViewer(envWithoutDb(), headers(cookie)), cookie).rejects.toThrow(TOUCHED);
    }
  });

  it("/api/session はログイン前なら D1 に触れずに viewer:null を返す", async () => {
    type WorkerRequest = Parameters<typeof worker.fetch>[0];
    const ctx = createExecutionContext();
    const res = await worker.fetch(new Request(`${ORIGIN}/api/session`) as WorkerRequest, envWithoutDb(), ctx);
    await waitOnExecutionContext(ctx);
    expect(res.status).toBe(200);
    expect(((await res.json()) as { viewer: unknown }).viewer).toBeNull();
  });
});

describe("migration の schema", () => {
  // "false" が本番と同じ形 (rate limit を D1 に持つので rateLimit の表も要る)。
  for (const allow of ["true", "false"]) {
    it(`実行時の検査は切ったまま、明示の検査は通る (ALLOW_PASSWORD_LOGIN=${allow})`, async () => {
      const ctx = await createAuth(testEnv({ ALLOW_PASSWORD_LOGIN: allow })).$context;
      expect(ctx.checkSchema).toBeUndefined();
      expect(ctx.explicitSchemaCheck).toBeTypeOf("function");
      await expect(Promise.resolve(ctx.explicitSchemaCheck!())).resolves.toBeUndefined();
    });
  }

  it("明示の検査は、migration に無い列を見逃さない (上の試験が空振りでないことの確かめ)", async () => {
    const e = testEnv();
    const base = authOptions({
      database: e.DB,
      secret: e.BETTER_AUTH_SECRET,
      baseURL: ORIGIN,
      allowPassword: true,
      isAllowed: async () => true,
      markMfa: async () => {},
    });
    const auth = betterAuth({
      ...base,
      user: { additionalFields: { notMigrated: { type: "string", required: false } } },
    });
    const ctx = await auth.$context;
    await expect(Promise.resolve(ctx.explicitSchemaCheck!())).rejects.toMatchObject({ code: "SCHEMA_MISMATCH" });
  });
});
