// 利用者が自分で見る「使えるプラグイン」と、MCP の追加のしかた・使い方 (T07)。
import catalog from "../../build/bundles/catalog.js";
import type { CatalogGuide, CatalogPlugin, ExcludedEntry } from "../catalog.ts";
import { TOOL_TEXT, promptCommands, promptSkills, toolNamesFor } from "../mcp/server.ts";
import { ApiError } from "./admin.ts";
import { localRuntimeSpec } from "./plugin-spec.ts";
import type { LocalRuntimeSpec } from "./plugin-spec.ts";

export interface MyPlugin {
  slug: string;
  name: string;
  description: string;
  /** MCP の URL (resource = audience の単位)。 */
  url: string;
  /** Claude Code に追加するコマンド。初回の呼び出しでブラウザが開き、OAuth の同意に進む。 */
  claudeCommand: string;
  /** Codex の ~/.codex/config.toml に足す設定。 */
  codexConfig: string;
  /** Codex で OAuth のログインを始めるコマンド。 */
  codexLogin: string;
}

/** 1 つのプラグインの入れ方と使い方 (/my/<slug> の画面)。 */
export interface MyPluginDetail extends MyPlugin {
  version: string;
  /**
   * どのフォルダでも使える形で登録するコマンド (--scope user)。claudeCommand は既定の範囲 (実行したフォルダだけ)。
   * Claude Code の claude mcp add は、option を名前より前に置く。
   */
  claudeUserCommand: string;
  /** 頼み方の例。contract に書いたもの (contract) か、skill の説明から作ったもの (derived)。 */
  guide: CatalogGuide;
  /**
   * / で呼べるもの (MCP の prompt)。skill と、プラグインの slash command を、Claude Code の一覧と同じ順 (skill が先) に並べる。
   * slash は Claude Code に打つ形 (登録の名前が slug のとき)。argumentHint は command だけ (skill は "")。
   */
  commands: { kind: "skill" | "command"; prompt: string; name: string; description: string; argumentHint: string; slash: string }[];
  /** subagent (手元の client (Claude Code・Codex) が get_agent で定義を読み、subagent として動かす)。 */
  agents: { name: string; description: string }[];
  /** 手元で動かす部品 (script・hook・subagent と依存)。管理画面 (plugin-spec) と同じ値。 */
  local: LocalRuntimeSpec;
  /** AI が裏で呼ぶ tool (利用者が打つものではない。何が届くかを知るために出す)。 */
  tools: { name: string; title: string; description: string }[];
  /**
   * この MCP の本文に入れなかった部品 (目録の excluded そのまま。path はプラグインの根からの相対)。
   * 利用者が「何が届かないか」を、付与されたプラグインについてだけ知るために出す。
   */
  excluded: ExcludedEntry[];
}

/** その人に付与されていて、公開中か (grants の主キーと plugins の slug の索引で 1 件を引く。test/db/query-plan.test.ts)。 */
export const MY_PLUGIN_SQL =
  "SELECT 1 AS ok FROM grants g JOIN plugins p ON p.id = g.plugin_id WHERE g.user_id = ?1 AND p.slug = ?2 AND p.published = 1";

function toMyPlugin(c: CatalogPlugin, origin: string): MyPlugin {
  const url = `${origin}/${c.slug}/mcp`;
  return {
    slug: c.slug,
    name: c.name,
    description: c.description,
    url,
    claudeCommand: `claude mcp add --transport http ${c.slug} ${url}`,
    // slug は [a-z0-9-] だけなので、TOML の裸の key としてそのまま書ける。
    codexConfig: `[mcp_servers.${c.slug}]\nurl = ${JSON.stringify(url)}`,
    codexLogin: `codex mcp login ${c.slug}`,
  };
}

/**
 * 付与されていて、公開中のプラグインだけを返す (MCP の 3 点確認のうち、利用者の status は呼び出し側の
 * getViewer が確かめ済み)。D1 にあっても plugins/ から消えたプラグインは出さない。
 */
export async function myPlugins(db: D1Database, userId: string, origin: string): Promise<MyPlugin[]> {
  const res = await db
    .prepare(
      "SELECT p.slug FROM grants g JOIN plugins p ON p.id = g.plugin_id WHERE g.user_id = ?1 AND p.published = 1 ORDER BY p.slug",
    )
    .bind(userId)
    .all<{ slug: string }>();
  const bySlug = new Map(catalog.plugins.map((p) => [p.slug, p]));
  const out: MyPlugin[] = [];
  for (const { slug } of res.results) {
    const c = bySlug.get(slug);
    if (c) out.push(toMyPlugin(c, origin));
  }
  return out;
}

/**
 * 1 つのプラグインの入れ方と使い方。一覧 (myPlugins) と同じく、付与されていて公開中のものだけ。
 * 付与されていない・非公開・目録に無いは、どれも同じ 404 not_found にする (付与されていない人に、
 * どのプラグインがあるかを教えない)。
 */
export async function myPlugin(db: D1Database, userId: string, slug: string, origin: string): Promise<MyPluginDetail> {
  const c = catalog.plugins.find((p) => p.slug === slug);
  if (!c) throw new ApiError(404, "not_found");
  const ok = await db.prepare(MY_PLUGIN_SQL).bind(userId, slug).first();
  if (ok === null) throw new ApiError(404, "not_found");
  const base = toMyPlugin(c, origin);
  return {
    ...base,
    version: c.version,
    claudeUserCommand: `claude mcp add --transport http --scope user ${c.slug} ${base.url}`,
    guide: c.guide,
    commands: [
      ...promptSkills(c).map((s) => ({
        kind: "skill" as const,
        prompt: s.id,
        name: s.name,
        description: s.description,
        argumentHint: "",
        slash: `/mcp__${c.slug}__${s.id}`,
      })),
      ...promptCommands(c).map((cmd) => ({
        kind: "command" as const,
        prompt: cmd.name,
        name: cmd.name,
        description: cmd.description,
        argumentHint: cmd.argumentHint,
        slash: `/mcp__${c.slug}__${cmd.name}`,
      })),
    ],
    agents: c.agents.map((a) => ({ name: a.name, description: a.description })),
    local: localRuntimeSpec(c),
    tools: toolNamesFor(c).map((name) => ({ name, ...TOOL_TEXT[name] })),
    // 目録の項目を選んで写す (目録に後から項目が増えても、ここで出すものは増えない)。
    excluded: c.excluded.map((e) => ({
      path: e.path,
      kind: e.kind,
      via: e.via,
      reason: e.reason,
      ...(e.files === undefined ? {} : { files: e.files }),
    })),
  };
}
