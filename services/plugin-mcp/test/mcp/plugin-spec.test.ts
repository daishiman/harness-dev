// 管理 UI の「MCP としての仕様」(src/api/plugin-spec.ts) が、実際の MCP サーバー (src/mcp/server.ts) の一覧と食い違わないこと。
// 画面の説明を見て権限を付けるので、ずれると「書いてあることと届くものが違う」ことになる。全プラグインで確かめる。
import { createMcpHandler } from "@modelcontextprotocol/server";
import { describe, expect, it } from "vitest";
import { ApiError } from "../../src/api/admin.ts";
import { pluginSpec } from "../../src/api/plugin-spec.ts";
import catalog from "../../build/bundles/catalog.js";
import type { CatalogPlugin } from "../../src/catalog.ts";
import { TOOL_TEXT, createPluginServer, instructionsFor } from "../../src/mcp/server.ts";
import { ORIGIN, legacyRequest, readRpc } from "./helpers.ts";
import specSource from "../../src/api/plugin-spec.ts?raw";
import { RUNTIME_TOKEN_TTL_MS } from "../../src/runtime/token.ts";

function serve(plugin: CatalogPlugin) {
  const h = createMcpHandler(
    () =>
      createPluginServer(plugin, {
        userId: "u-spec-test",
        continuationSecret: "test-only-continuation-secret-0123456789abcdef",
        nowMs: Date.now(),
        origin: ORIGIN,
        // 一覧は目録だけで作る。本文を読みに行ったら試験を落とす
        load: () => {
          throw new Error("一覧の作成で本文を読んだ");
        },
      }),
    { legacy: "stateless", responseMode: "json", keepAliveMs: 0 },
  );
  return async (method: string) => (await readRpc(await h.fetch(legacyRequest(plugin.slug, method)))).body.result ?? {};
}

describe("プラグインの仕様 (pluginSpec) と MCP の一覧", () => {
  for (const plugin of catalog.plugins) {
    it(`${plugin.slug}: tools・prompts・resources の数と名前が一致する`, async () => {
      const spec = pluginSpec(plugin.slug, ORIGIN);
      const call = serve(plugin);
      const tools = (await call("tools/list")).tools as { name: string; title?: string }[];
      expect(spec.tools.map((t) => t.name)).toEqual(tools.map((t) => t.name));
      expect(spec.tools.map((t) => t.title)).toEqual(tools.map((t) => t.title));
      const prompts = (await call("prompts/list")).prompts as { name: string }[];
      expect(spec.prompts).toBe(prompts.length);
      // 利用者の画面の頼み方が指す skill は、MCP の prompt として実際に出ている (押しても動かない例を出さない)
      expect(spec.guide).toStrictEqual(plugin.guide);
      const promptNames = prompts.map((p) => p.name);
      for (const ex of spec.guide.examples) if (ex.skill !== undefined) expect(promptNames).toContain(ex.skill);
      expect(spec.guide.examples.length).toBeGreaterThan(0);
      for (const c of spec.commands) expect(promptNames).toContain(c.name);
      // instructions は Claude Code が 4,096 字で切る。切られても skill の一覧まで届くよう、4,000 字に収める
      // (initialize の応答の instructions が instructionsFor と同じことは server.test.ts が確かめる)
      const instructions = instructionsFor(plugin);
      expect(instructions.length).toBeLessThanOrEqual(4_000);
      for (const sk of plugin.skills) expect(instructions).toContain(sk.id);
      const resources = (await call("resources/list")).resources as unknown[];
      expect(spec.resources).toBe(resources.length);
      // run_script は script を持つプラグインにだけある
      expect(spec.tools.some((t) => t.name === "run_script")).toBe(spec.scripts.length > 0);
      expect(spec.skills).toHaveLength(plugin.skills.length);
      expect(spec.url).toBe(`${ORIGIN}/${plugin.slug}/mcp`);
    });
  }

  it("本文に入れなかった部品は、種類 × 届け方の組ごとに数を足し、並びは固定", () => {
    for (const plugin of catalog.plugins) {
      const spec = pluginSpec(plugin.slug, ORIGIN);
      const total = plugin.excluded.reduce((n, e) => n + (e.files ?? 1), 0);
      expect(spec.excluded.reduce((n, e) => n + e.files, 0)).toBe(total);
      expect(new Set(spec.excluded.map((e) => `${e.kind}/${e.via}`)).size).toBe(spec.excluded.length);
      // 2 回作っても同じ並び
      expect(pluginSpec(plugin.slug, ORIGIN).excluded).toStrictEqual(spec.excluded);
      // agent は get_agent、command は prompt、hook は pack で届ける (none になるのは試験と、配らないと決めたものだけ)
      for (const e of spec.excluded) {
        if (e.kind === "agent") expect(e.via).toBe("agent");
        if (e.kind === "command") expect(e.via).toBe("prompt");
        if (e.kind === "hook") expect(e.via).toBe(plugin.localRuntime.mode === "off" ? "none" : "pack");
      }
    }
  });

  it("手元で動かす部品の案内は、目録の runtime と hooks から作る", () => {
    for (const plugin of catalog.plugins) {
      const spec = pluginSpec(plugin.slug, ORIGIN);
      expect(spec.agents.map((a) => a.name)).toStrictEqual(plugin.agents.map((a) => a.name));
      if (plugin.localRuntime.mode === "off") {
        expect(spec.local.mode).toBe("off");
      } else if (plugin.runtime === null) {
        expect(spec.local.mode).toBe("none");
        expect(plugin.hooks).toHaveLength(0);
      } else {
        expect(spec.local).toStrictEqual({
          mode: "pack",
          bytes: plugin.runtime.bytes,
          files: plugin.runtime.files,
          needs: plugin.runtime.needs,
          hooks: plugin.hooks.map((h) => ({ event: h.event, matcher: h.matcher })),
        });
        expect(spec.tools.some((t) => t.name === "prepare_runtime")).toBe(true);
      }
      expect(spec.tools.some((t) => t.name === "get_agent")).toBe(plugin.agents.length > 0);
    }
  });

  it("get_command と slash command は、目録と TOOL_TEXT から自動で画面に出る (写しを持たない・全件)", async () => {
    const withCommands = catalog.plugins.filter((p) => p.commands.length > 0);
    expect(withCommands.length).toBeGreaterThan(0);
    for (const plugin of catalog.plugins) {
      const spec = pluginSpec(plugin.slug, ORIGIN);
      // command を持つプラグインにだけ get_command があり、説明は TOOL_TEXT のまま (tools/list は使える name を後ろに足す)
      const getCommand = spec.tools.find((t) => t.name === "get_command");
      expect(getCommand !== undefined).toBe(plugin.commands.length > 0);
      for (const t of spec.tools) expect({ title: t.title, description: t.description }).toStrictEqual(TOOL_TEXT[t.name as keyof typeof TOOL_TEXT]);
      // command は全件 (skill と同じ名前の command を外さない。そういう command は build-bundles が止める)
      expect(spec.commands.map((c) => c.name)).toStrictEqual(plugin.commands.map((c) => c.name));
    }
    for (const plugin of withCommands) {
      const listed = ((await serve(plugin)("tools/list")).tools as { name: string; description?: string }[]).find((t) => t.name === "get_command");
      expect(listed?.description?.startsWith(TOOL_TEXT.get_command.description)).toBe(true);
      for (const c of plugin.commands) expect(listed?.description).toContain(c.name);
    }
  });

  it("pack の URL の期限は RUNTIME_TOKEN_TTL_MS から引く (説明に「N 分」を書くなら、同じ期限)", () => {
    const ttl = RUNTIME_TOKEN_TTL_MS / 60_000;
    for (const m of specSource.matchAll(/(\d+) 分/g)) expect(Number(m[1]), m[0]).toBe(ttl);
    expect(specSource).toContain("RUNTIME_TOKEN_TTL_MS");
  });

  it("一覧に無い slug は 404 unknown_plugin", () => {
    let err: unknown;
    try {
      pluginSpec("no-such-plugin", ORIGIN);
    } catch (e) {
      err = e;
    }
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(404);
    expect((err as ApiError).code).toBe("unknown_plugin");
  });
});
