// プラグインの中身と、MCP として外へ出すものの一覧 (管理 UI の詳細の画面が読む)。
//
// 権限を付ける前に「このプラグインは何をするもので、付けた人の手元に何が届くか」を確かめられるようにする。
// 値は目録 (catalog) と MCP の登録 (mcp/server.ts) と同じ関数から作り、画面の説明と実際の MCP を食い違わせない
// (一致は test/mcp/plugin-spec.test.ts が全プラグインで確かめる)。D1 は読まないので、無料枠の行の読みを使わない。
import catalog from "../../build/bundles/catalog.js";
import { EXCLUDED_KINDS, EXCLUDED_VIAS } from "../catalog.ts";
import type { CatalogGuide, CatalogPlugin, ExcludedKind, ExcludedVia } from "../catalog.ts";
import { allPaths } from "../mcp/resolve.ts";
import { TOOL_TEXT, promptCommands, promptSkills, toolNamesFor } from "../mcp/server.ts";
import { ApiError } from "./admin.ts";

export interface PluginSpec {
  slug: string;
  name: string;
  description: string;
  version: string;
  /** MCP の接続先 (my.ts と同じ形)。 */
  url: string;
  /** Claude Code に登録するコマンド (my.ts と同じ形)。 */
  claudeCommand: string;
  skills: { id: string; name: string; description: string; userInvocable: boolean }[];
  /** MCP の tools/list に出る tool。 */
  tools: { name: string; title: string; description: string }[];
  /** run_script で動かせる検査 (Worker の中で TS として動く。推論はしない)。 */
  scripts: { id: string; title: string }[];
  /** prompts/list に出る件数 (/ で呼べる skill と slash command の合計)。 */
  prompts: number;
  /** slash command (MCP の prompt として / の一覧に出る)。 */
  commands: { name: string; description: string; argumentHint: string }[];
  /** subagent (get_agent で定義を読み、手元の client (Claude Code・Codex) が subagent として動かす)。tools・model は MCP からは強制できない。 */
  agents: { name: string; description: string; tools: string; model: string }[];
  /** 手元で動かす部品 (script・hook・subagent と依存)。prepare_runtime で pack を手元に用意する。 */
  local: LocalRuntimeSpec;
  /** resources/list に出る件数 (skill の本文と参照ファイル)。 */
  resources: number;
  /**
   * MCP の本文 (get_skill・get_reference) に入れなかった部品。種類と届け方の組ごとの件数と、目録の excluded の理由
   * (同じ文は 1 つにまとめ、目録に出てきた順)。理由の文は build-bundles が書くもので、画面は持たない。
   */
  excluded: { kind: ExcludedKind; via: ExcludedVia; files: number; reasons: string[] }[];
  /** 利用者の画面 (/my/<slug>) に出る使い方 (my.ts と同じ値)。 */
  guide: CatalogGuide;
}

/**
 * 手元で動かす部品の配り方。
 * - pack: prepare_runtime が出す期限つきの URL から、手元に tar.gz を落とす。期限は src/runtime/token.ts の RUNTIME_TOKEN_TTL_MS
 *   (利用者に見せる文は PREP_TEXT.revokeConnection)。中身は src/catalog.ts の RUNTIME_PACK_TEXT。
 *   落とした後の依存・hook・subagent は、どれも利用者に中身を見せて同意を得てから入れる (文の正本は src/mcp/prep-text.ts の PREP_TEXT):
 *   依存は pack の dir の中に --ignore-scripts で入れ、hook は Claude Code の <project>/.claude/settings.local.json と
 *   Codex の <git の根>/.codex/hooks.json に、subagent は .claude/agents/<name>.md と .codex/agents/<name>.toml に書く。
 *   ここでは needs (要るコマンド) と hooks (登録の一覧) だけを返す。依存の手順は返さず (画面は「依存のあるプラグインでは」の文で出す)、
 *   subagent は PluginSpec.agents にある
 * - off: 配らない (contract の mcp_distribution.local_runtime で止めた)
 * - none: 手元で動かす部品が無い
 */
export type LocalRuntimeSpec =
  | { mode: "pack"; bytes: number; files: number; needs: string[]; hooks: { event: string; matcher: string }[] }
  | { mode: "off"; reason: string }
  | { mode: "none" };

export function localRuntimeSpec(plugin: CatalogPlugin): LocalRuntimeSpec {
  if (plugin.localRuntime.mode === "off") return { mode: "off", reason: plugin.localRuntime.reason };
  const r = plugin.runtime;
  if (r === null) return { mode: "none" };
  return {
    mode: "pack",
    bytes: r.bytes,
    files: r.files,
    needs: r.needs,
    hooks: plugin.hooks.map((h) => ({ event: h.event, matcher: h.matcher })),
  };
}

/** 種類 × 届け方の組で数を足し、並びを固定する (画面が同じ順で出す。並びの正本は catalog.ts の EXCLUDED_KINDS・EXCLUDED_VIAS)。 */
function excludedSummary(plugin: CatalogPlugin): PluginSpec["excluded"] {
  const groups = new Map<string, { files: number; reasons: Set<string> }>();
  for (const e of plugin.excluded) {
    const key = `${e.kind}/${e.via}`;
    let g = groups.get(key);
    if (!g) {
      g = { files: 0, reasons: new Set() };
      groups.set(key, g);
    }
    g.files += e.files ?? 1;
    if (e.reason !== "") g.reasons.add(e.reason);
  }
  const out: PluginSpec["excluded"] = [];
  for (const kind of EXCLUDED_KINDS) {
    for (const via of EXCLUDED_VIAS) {
      const g = groups.get(`${kind}/${via}`);
      if (g !== undefined) out.push({ kind, via, files: g.files, reasons: [...g.reasons] });
    }
  }
  return out;
}

export function pluginSpec(slug: string, origin: string): PluginSpec {
  const plugin = catalog.plugins.find((p) => p.slug === slug);
  if (!plugin) throw new ApiError(404, "unknown_plugin");
  const url = `${origin}/${slug}/mcp`;
  const commands = promptCommands(plugin);
  return {
    slug,
    name: plugin.name,
    description: plugin.description,
    version: plugin.version,
    url,
    claudeCommand: `claude mcp add --transport http ${slug} ${url}`,
    skills: plugin.skills.map((s) => ({ id: s.id, name: s.name, description: s.description, userInvocable: s.userInvocable })),
    tools: toolNamesFor(plugin).map((name) => ({ name, ...TOOL_TEXT[name] })),
    scripts: plugin.scripts.map((s) => ({ id: s.id, title: s.title })),
    prompts: promptSkills(plugin).length + commands.length,
    commands: commands.map((c) => ({ name: c.name, description: c.description, argumentHint: c.argumentHint })),
    agents: plugin.agents.map((a) => ({ name: a.name, description: a.description, tools: a.tools, model: a.model })),
    local: localRuntimeSpec(plugin),
    resources: allPaths(plugin).length,
    excluded: excludedSummary(plugin),
    guide: plugin.guide,
  };
}
