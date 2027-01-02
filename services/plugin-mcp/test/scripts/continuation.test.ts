// continuation token の発行と検証 (T10)。サーバーは途中の状態を持たないので、token の検証が唯一の守り。
import { describe, expect, it } from "vitest";
import { base64urlDecode, base64urlEncode, signToken } from "../../src/domain/hmac.ts";
import {
  type TokenScope,
  inputHash,
  issueContinuation,
  verifyContinuation,
} from "../../src/scripts/continuation.ts";
import { CONTINUATION_TTL_SEC, TOKEN_MAX_CHARS } from "../../src/scripts/cpu-budget.ts";

const SECRET = "test-secret-for-continuation-0123456789";
const NOW = 1_800_000_000;
const STATE = { cursor: "0.items.12", call: 2, total: 5 };

async function scope(over: Partial<TokenScope> = {}): Promise<TokenScope> {
  return {
    userId: "user-1",
    plugin: "system-dev-planner",
    script: "validate-json-schema-subset",
    hash: await inputHash(["validate-json-schema-subset", "[1]", "{}"]),
    ...over,
  };
}

async function issue(s?: TokenScope, state = STATE): Promise<string> {
  const r = await issueContinuation(SECRET, s ?? (await scope()), state, NOW);
  if (!r.ok) throw new Error(`発行できません: ${r.reason}`);
  return r.token;
}

/** 正しく署名した任意の payload (中身の検査を確かめる)。 */
async function forge(over: Record<string, unknown>): Promise<string> {
  const s = await scope();
  const payload = { v: 1, u: s.userId, p: s.plugin, s: s.script, h: s.hash, c: "0", n: 2, e: NOW + 60, t: 0, ...over };
  return signToken(SECRET, "continuation", payload);
}

describe("continuation token", () => {
  it("発行した token を検証すると、預けた状態が戻る", async () => {
    const token = await issue();
    expect(token.length).toBeLessThanOrEqual(TOKEN_MAX_CHARS);
    expect(await verifyContinuation(SECRET, token, await scope(), NOW)).toEqual({ ok: true, state: STATE });
  });

  it("入力の hash は引数の並びで変わる", async () => {
    expect(await inputHash(["a", "b"])).not.toBe(await inputHash(["b", "a"]));
    expect(await inputHash(["a", "b"])).toHaveLength(32);
  });

  describe("拒否", () => {
    it("payload を書き換えると invalid (署名が合わない)", async () => {
      const token = await issue();
      const [body, sig] = token.split(".") as [string, string];
      const payload = JSON.parse(new TextDecoder().decode(base64urlDecode(body) as Uint8Array));
      payload.t = 0; // 違反の数を減らす改ざん
      const tampered = `${base64urlEncode(new TextEncoder().encode(JSON.stringify(payload)))}.${sig}`;
      expect(await verifyContinuation(SECRET, tampered, await scope(), NOW)).toEqual({ ok: false, reason: "invalid" });
    });

    it("署名の途中の 1 文字を変えると invalid", async () => {
      const token = await issue();
      const i = token.length - 10;
      const flipped = token.slice(0, i) + (token[i] === "A" ? "B" : "A") + token.slice(i + 1);
      expect(await verifyContinuation(SECRET, flipped, await scope(), NOW)).toEqual({ ok: false, reason: "invalid" });
    });

    it("別の secret で作った token は invalid", async () => {
      const r = await issueContinuation("another-secret-0123456789abcdef", await scope(), STATE, NOW);
      if (!r.ok) throw new Error("発行できません");
      expect(await verifyContinuation(SECRET, r.token, await scope(), NOW)).toEqual({ ok: false, reason: "invalid" });
    });

    it("別の用途 (purpose) で署名した token は invalid", async () => {
      const s = await scope();
      const payload = { v: 1, u: s.userId, p: s.plugin, s: s.script, h: s.hash, c: "0", n: 2, e: NOW + 60, t: 0 };
      const other = await signToken(SECRET, "other", payload);
      expect(await verifyContinuation(SECRET, other, s, NOW)).toEqual({ ok: false, reason: "invalid" });
    });

    it("期限ちょうどで expired (1 秒前までは使える)", async () => {
      const token = await issue();
      const s = await scope();
      expect((await verifyContinuation(SECRET, token, s, NOW + CONTINUATION_TTL_SEC - 1)).ok).toBe(true);
      expect(await verifyContinuation(SECRET, token, s, NOW + CONTINUATION_TTL_SEC)).toEqual({
        ok: false,
        reason: "expired",
      });
    });

    it.each([
      ["別の利用者", { userId: "user-2" }],
      ["別のプラグイン", { plugin: "x-longpost-creator" }],
      ["別の script", { script: "validate-title" }],
      ["別の入力", { hash: "0".repeat(32) }],
    ] as const)("%s の token は mismatch", async (_label, over) => {
      const token = await issue();
      expect(await verifyContinuation(SECRET, token, await scope(over), NOW)).toEqual({
        ok: false,
        reason: "mismatch",
      });
    });

    it.each([
      ["呼び出しの番号 1 (1 回目は token を使わない)", { n: 1 }],
      ["呼び出しの番号 4 (上限 3 を超える)", { n: 4 }],
      ["版 2", { v: 2 }],
      ["番号が文字列", { n: "2" }],
      ["違反の数が負", { t: -1 }],
      ["位置が無い", { c: undefined }],
    ] as const)("正しく署名されていても %s は invalid", async (_label, over) => {
      const token = await forge(over);
      expect(await verifyContinuation(SECRET, token, await scope(), NOW)).toEqual({ ok: false, reason: "invalid" });
    });

    it(`${TOKEN_MAX_CHARS} 文字を超える token は発行せず、受け取っても invalid`, async () => {
      const long = await issueContinuation(SECRET, await scope(), { ...STATE, cursor: "1.".repeat(300) }, NOW);
      expect(long).toEqual({ ok: false, reason: "too-long" });
      const forged = await forge({ c: "1.".repeat(300) });
      expect(forged.length).toBeGreaterThan(TOKEN_MAX_CHARS);
      expect(await verifyContinuation(SECRET, forged, await scope(), NOW)).toEqual({ ok: false, reason: "invalid" });
    });

    it("token の形でない文字列は invalid", async () => {
      for (const bad of ["", ".", "abc", "a.b.c", "%%%.%%%"]) {
        expect(await verifyContinuation(SECRET, bad, await scope(), NOW)).toEqual({ ok: false, reason: "invalid" });
      }
    });
  });
});
