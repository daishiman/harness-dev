// 本物の目録の全件で、利用者が最初に読む応答の形を確かめる。
// - get_skill の 1 ページ目: 全 skill が上限に収まり、手元の準備・fork・allowed-tools の案内を落とさない
// - skill の prompt: 末尾の依頼文を足しても上限に収まる
// - get_agent・slash command: 手元の部品が要るものには「0. 手元の準備」が付く
// - instructions: 上限に収まり、pack のあるプラグインでは「使い始めに 1 回準備する」が先頭に来る
import { describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import { loaders } from "../../build/bundles/loaders.js";
import type { CatalogPlugin } from "../../src/catalog.ts";
import { estimateTokens } from "../../src/mcp/budget.ts";
import { type LoadBundle, composeSkill } from "../../src/mcp/compose.ts";
import { composeAgent, composeCommand, prepLead } from "../../src/mcp/local.ts";
import { INSTRUCTIONS_MAX_CHARS, instructionsFor, promptSkills, promptTail } from "../../src/mcp/server.ts";

const PLUGINS = catalog.plugins as CatalogPlugin[];
const load: LoadBundle = async (key) => {
  const l = loaders[key];
  if (!l) throw new Error(`bundle not found: ${key}`);
  return (await l()).default;
};
const PREP_HEADING = "## 0. 手元の準備";
// 全件の束を読むので、ほかの試験と並ぶと既定の 5 秒を超えることがある。
const ALL_TIMEOUT = 60_000;

describe("本物の目録: get_skill の 1 ページ目", () => {
  it("全 skill が組み立てられ、要る案内を落とさない", async () => {
    const failures: string[] = [];
    for (const plugin of PLUGINS) {
      for (const skill of plugin.skills) {
        const where = `${plugin.slug}/${skill.id}`;
        const r = await composeSkill(plugin, skill, load);
        if (!r.ok) {
          failures.push(`${where}: ${r.message}`);
          continue;
        }
        const prep = skill.needsRuntime && plugin.runtime !== null;
        if (r.text.includes(PREP_HEADING) !== prep) failures.push(`${where}: 手元の準備の有無が needsRuntime と合わない`);
        if (prep && !r.text.includes(`CLAUDE_SKILL_DIR="$DIR/skills/${skill.id}"`)) failures.push(`${where}: CLAUDE_SKILL_DIR が無い`);
        if (skill.context === "fork" && !r.text.includes("context: fork")) failures.push(`${where}: fork の案内が無い`);
        if (skill.allowedTools && !r.text.includes("allowed-tools")) failures.push(`${where}: allowed-tools の注記が無い`);
        // 本文より前 (見出し) に置く: 本文が長くても読み落とされないように。
        const head = r.text.split("\n---\n")[0] ?? "";
        if (prep && !head.includes(PREP_HEADING)) failures.push(`${where}: 手元の準備が本文より後ろにある`);
      }
    }
    expect(failures).toEqual([]);
  }, ALL_TIMEOUT);
});

describe("本物の目録: skill の prompt (prompts/get)", () => {
  it("依頼文を足しても全 skill が上限に収まり、手元の準備を落とさない", async () => {
    const failures: string[] = [];
    for (const plugin of PLUGINS) {
      for (const skill of promptSkills(plugin)) {
        const tail = promptTail(skill);
        const r = await composeSkill(plugin, skill, load, { extraTokens: estimateTokens(tail), extraChars: tail.length });
        const where = `${plugin.slug}/${skill.id}`;
        if (!r.ok) failures.push(`${where}: ${r.message}`);
        else if (skill.needsRuntime && plugin.runtime && !r.text.includes(PREP_HEADING)) failures.push(`${where}: 手元の準備が無い`);
      }
    }
    expect(failures).toEqual([]);
  }, ALL_TIMEOUT);
});

describe("本物の目録: get_agent と slash command", () => {
  it("手元の部品が要る subagent には「0. 手元の準備」が付く", async () => {
    const failures: string[] = [];
    for (const plugin of PLUGINS) {
      for (const agent of plugin.agents) {
        const r = await composeAgent(plugin, agent, load);
        const where = `${plugin.slug}/${agent.name}`;
        if (!r.ok) failures.push(`${where}: ${r.message}`);
        else if (r.text.includes(PREP_HEADING) !== (agent.needsRuntime && plugin.runtime !== null)) {
          failures.push(`${where}: 手元の準備の有無が needsRuntime と合わない`);
        }
      }
    }
    expect(failures).toEqual([]);
  }, ALL_TIMEOUT);

  it("手元の部品が要る command には「0. 手元の準備」が付く (本文より前)", async () => {
    const failures: string[] = [];
    for (const plugin of PLUGINS) {
      for (const cmd of plugin.commands) {
        const r = await composeCommand(plugin, cmd, load, undefined);
        const where = `${plugin.slug}/${cmd.name}`;
        if (!r.ok) {
          failures.push(`${where}: ${r.message}`);
          continue;
        }
        const prep = cmd.needsRuntime && plugin.runtime !== null;
        const head = r.text.split("\n---\n")[0] ?? "";
        if (head.includes(PREP_HEADING) !== prep) failures.push(`${where}: 手元の準備の有無が needsRuntime と合わない`);
      }
    }
    expect(failures).toEqual([]);
  }, ALL_TIMEOUT);
});

describe("本物の目録: instructions", () => {
  it.each(PLUGINS.map((p) => [p.slug, p] as const))("%s: 上限に収まり、準備の文が先頭に丸ごと入る", (_slug, plugin) => {
    const text = instructionsFor(plugin);
    expect(text.length).toBeLessThanOrEqual(INSTRUCTIONS_MAX_CHARS);
    const lead = prepLead(plugin);
    if (plugin.runtime) {
      expect(text.startsWith("使い始めに 1 回準備する: ")).toBe(true);
      expect(text.startsWith(lead)).toBe(true);
    } else {
      expect(lead).toBe("");
    }
    // 一覧を行で切らずに収まっている (切ると、get_skill の誤りの応答まで一覧が見えない)。
    expect(text).not.toContain("行は省きました");
  });
});
