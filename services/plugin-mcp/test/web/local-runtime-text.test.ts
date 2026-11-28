// 手元の準備の文が 1 か所 (src/mcp/prep-text.ts) にあり、MCP の応答 (local.ts) と画面の手順 (web/components/local-runtime.tsx) が
// 同じ文を読んでいること。local-runtime.tsx は React の部品なので、source の文字列を読んで照らす。
import { describe, expect, it } from "vitest";
import * as local from "../../src/mcp/local.ts";
import * as prep from "../../src/mcp/prep-text.ts";
import prepSource from "../../src/mcp/prep-text.ts?raw";
import screen from "../../web/components/local-runtime.tsx?raw";
import guide from "../../web/screens/Guide.tsx?raw";
import pluginGuide from "../../web/screens/PluginGuide.tsx?raw";
import pluginsHome from "../../web/screens/PluginsHome.tsx?raw";

describe("手元の準備の文の正本", () => {
  it("prep-text.ts は import を持たない (画面の bundle に Worker の部品を持ち込まない)", () => {
    expect(prepSource).not.toMatch(/^\s*import\s/m);
  });

  it("local.ts は同じ PREP_TEXT を re-export する (写しを持たない)", () => {
    expect(local.PREP_TEXT).toBe(prep.PREP_TEXT);
  });

  it("画面は prep-text.ts から読み、Codex の hook・subagent の書き先・依存・取り消しの文を PREP_TEXT で出す", () => {
    expect(screen).toContain('from "../../src/mcp/prep-text.ts"');
    for (const key of ["claudeHooks", "codexHooks", "claudeAgents", "codexAgents", "setupWhere", "setupSkipped", "noOverwrite", "writeScope"]) {
      expect(screen, key).toContain(`PREP_TEXT.${key}`);
    }
    expect(screen).toContain("RUNTIME_BASE_NEEDS");
    // 取り消した後の片付けは、ほかの画面と同じ部品 (web/components/prep-text.tsx の CleanupText) で出す
    expect(screen).toContain("<CleanupText slug={plugin === null ? null : plugin.slug} />");
  });

  it("画面に、PREP_TEXT の文の写しや、今の事実と食い違う古い文が無い", () => {
    for (const text of Object.values(prep.PREP_TEXT)) expect(screen).not.toContain(text);
    expect(screen).not.toContain("Codex には入れません");
  });

  it("使い方の画面は、サブエージェントの数を手順に渡し、入れれば名前で呼べることと食い違う古い文を持たない", () => {
    expect(pluginGuide).toContain("<LocalRuntimeSteps plugin={{ slug: p.slug, spec: local, agents: p.agents.length }} />");
    expect(pluginsHome).toContain("<LocalRuntimeSummary slug={spec.slug} spec={local} agents={spec.agents.length} />");
    for (const [name, src] of [["Guide", guide], ["PluginGuide", pluginGuide]] as const) {
      expect(src, name).not.toContain("入れる物がありません");
      expect(src, name).not.toContain("入れる物はありません");
      expect(src, name).not.toContain("同じ会話の中で定義の手順をたどります");
    }
  });

  it("画面は、手元の client を Claude Code・Codex と言い、pack をフックとスクリプトだけの束と言わない", () => {
    for (const [name, src] of [["Guide", guide], ["PluginGuide", pluginGuide], ["PluginsHome", pluginsHome]] as const) {
      expect(src, name).not.toMatch(/手元の Claude(?! Code)/);
    }
    // pack はプラグインの木の全体 (src/catalog.ts の RUNTIME_PACK_TEXT)。off の文の「フックとスクリプト」は、get_agent で届く subagent を除いた分なので残す。
    expect(pluginsHome).not.toContain("フックとスクリプトを 1 つの束");
  });
});
