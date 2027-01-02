// MCP サーバーの中身 (T06)。要求ごとに McpServer を作り、プラグイン 1 つ分の tools・prompts・resources を登録する。
//
// - skill は get_skill・get_reference で本文を返す。slash command は prompt と get_command、subagent は get_agent で定義を返し、
//   hook・subagent・依存・手元の script は prepare_runtime が runtime pack の用意と入れ方の手順を返す (組み立ては local.ts)。
//
// - 権限の確認・監査・回数の制限は handler.ts が済ませている。ここでは catalog と束 (bundle) を読んで本文を返すだけ。
// - isolate の中で使い回すのは一覧の定義 (instructions・tool の schema・resources の一覧) だけ。
//   権限の判定結果と公開状態は持たない (毎回 handler.ts が D1 で確かめる)。
// - 応答は「要約 → 本文 → 次に呼ぶ tool」の順。正常系も誤りも人が読める日本語にする。
import {
  type CallToolResult,
  McpServer,
  ProtocolError,
  ProtocolErrorCode,
  ResourceNotFoundError,
  ResourceTemplate,
} from "@modelcontextprotocol/server";
import { z } from "zod";
import type { CatalogCommand, CatalogPlugin, CatalogSkill } from "../catalog.ts";
import { issueRuntimeToken } from "../runtime/token.ts";
import { TOKEN_MAX_CHARS } from "../scripts/cpu-budget.ts";
import { SCRIPT_USAGE, type ScriptId, runPortedScript } from "../scripts/run.ts";
import { estimateTokens } from "./budget.ts";
import { type LoadBundle, composeReference, composeSkill } from "./compose.ts";
import {
  commandDescription,
  composeAgent,
  composeCommand,
  composeRuntime,
  lookupAgent,
  lookupCommand,
  nameList,
  needsList,
  prepLead,
  unknownAgent,
  unknownCommand,
} from "./local.ts";
import { allPaths } from "./resolve.ts";
import { clip } from "./text.ts";
import { TOOL_TEXT, type ToolName } from "./tool-text.ts";

export interface ServerDeps {
  /** users.id (GrantProps.userId)。run_script の continuation を利用者に結びつける。 */
  userId: string;
  /** CONTINUATION_SECRET。run_script の continuation と、runtime pack の download token に署名する (purpose で分ける)。 */
  continuationSecret: string;
  nowMs: number;
  load: LoadBundle;
  /** この Worker の origin (末尾の / なし)。runtime pack の URL に使う。 */
  origin: string;
}

/**
 * instructions の上限 (文字)。Claude Code は server instructions を 4,096 字で切るので、その内側に収める。
 * 使い方を先に、skill の一覧を後ろに置き、溢れたら一覧の説明から削る (切られても使い方は残る)。
 */
export const INSTRUCTIONS_MAX_CHARS = 4_000;
/** instructions の skill 一覧で、説明を何文字まで残すか (順に短くして上限に収める)。 */
const LIST_DESCRIPTION_STEPS = [120, 60, 0] as const;
const PROMPT_DESCRIPTION_MAX = 300;
const PLUGIN_DESCRIPTION_MAX = 200;

export const RESOURCE_SCHEME = "plugin-mcp";

const ok = (text: string): CallToolResult => ({ content: [{ type: "text", text }] });
const fail = (text: string): CallToolResult => ({ content: [{ type: "text", text }], isError: true });

// ---- tool の入力 (module の階層で 1 回だけ作る) ----

const SKILL_ID = z.string().min(1).max(200);
const PAGE = z
  .number()
  .int()
  .min(1)
  .optional()
  .describe("ページ番号 (1 から)。長い本文は応答の末尾に続きのページが案内されます。");

const GET_SKILL_INPUT = z.object({
  skill: SKILL_ID.describe("skill の id (instructions の skill 一覧にある名前)"),
  page: PAGE,
});

const GET_REFERENCE_INPUT = z.object({
  path: z.string().min(1).max(500).describe("本文に書かれていた参照のパス。書かれていたとおりに渡してかまいません"),
  skill: SKILL_ID.optional().describe("その参照を書いていた skill の id。相対パスはこの skill から探します"),
  page: PAGE,
});

const GET_AGENT_INPUT = z.object({
  name: z.string().min(1).max(200).describe("subagent の名前 (plugin:name の形でもかまいません)"),
  page: PAGE,
});

const PREPARE_RUNTIME_INPUT = z.object({});

const COMMAND_ARGS = z.object({
  arguments: z.string().max(10_000).optional().describe("command に渡す引数 (本文の $ARGUMENTS に入ります。無ければ末尾に足します)"),
});

const GET_COMMAND_INPUT = z.object({
  name: z.string().min(1).max(200).describe("slash command の名前 (/name や plugin:name の形でもかまいません)"),
  arguments: COMMAND_ARGS.shape.arguments,
});

const runScriptInputs = new Map<string, z.ZodType>();

function runScriptInput(plugin: CatalogPlugin): z.ZodType {
  let schema = runScriptInputs.get(plugin.slug);
  if (!schema) {
    const ids = plugin.scripts.map((s) => s.id) as [string, ...string[]];
    schema = z.object({
      script: z.enum(ids).describe("動かす script の id"),
      args: z
        .record(z.string(), z.unknown())
        .optional()
        .describe("script の引数。script ごとの形は tool の説明を見てください"),
      continuation: z
        .string()
        .min(1)
        .max(TOKEN_MAX_CHARS)
        .optional()
        .describe("前の応答が返した続きの token。最初の呼び出しでは付けません"),
    });
    runScriptInputs.set(plugin.slug, schema);
  }
  return schema;
}

// ---- tool の見出しと説明 ----

// 正本は tool-text.ts (画面の bundle にも入る pure な module)。既存の import を壊さないように、ここから re-export する。
export { TOOL_TEXT };
export type { ToolName };

/** このプラグインの MCP が出す tool の名前。持っている部品に応じて出す (無い tool は案内しない)。 */
export function toolNamesFor(plugin: CatalogPlugin): ToolName[] {
  const names: ToolName[] = ["get_skill", "get_reference"];
  if (plugin.commands.length > 0) names.push("get_command");
  if (plugin.agents.length > 0) names.push("get_agent");
  if (plugin.scripts.length > 0) names.push("run_script");
  if (plugin.runtime) names.push("prepare_runtime");
  return names;
}

/** prompt にする skill (利用者が / で呼べるもの)。 */
export function promptSkills(plugin: CatalogPlugin): CatalogSkill[] {
  return plugin.skills.filter((s) => s.userInvocable);
}

/**
 * prompt にする slash command (全件)。prompt の名前は skill の id と一意でなければならないが、
 * command の名前がどれかの skill の id と同じなら build-bundles が止まる (目録に載らない) ので、ここでは外さない (F-0617)。
 */
export function promptCommands(plugin: CatalogPlugin): CatalogCommand[] {
  return plugin.commands;
}

// ---- 一覧の定義 (slug ごとに cache) ----

const instructionsCache = new Map<string, string>();

/** skill の一覧と使い方。initialize の応答に入り、利用者の Claude Code / Codex が最初に読む。 */
export function instructionsFor(plugin: CatalogPlugin): string {
  const cached = instructionsCache.get(plugin.slug);
  if (cached !== undefined) return cached;
  let text = "";
  for (const max of LIST_DESCRIPTION_STEPS) {
    text = buildInstructions(plugin, max);
    if (text.length <= INSTRUCTIONS_MAX_CHARS) break;
  }
  // 説明を全部外しても収まらないときは、末尾の行を外して上限を守る (一覧は get_skill の誤りの応答でも示す)。
  if (text.length > INSTRUCTIONS_MAX_CHARS) text = clipLines(text, INSTRUCTIONS_MAX_CHARS);
  instructionsCache.set(plugin.slug, text);
  return text;
}

/**
 * 行の途中では切らず、上限に収まるところまでの行を残して、外した行の数を書き添える。
 * (clip は空白をまとめるので、ここで使うと改行が消えて一覧が 1 行につながる。)
 */
function clipLines(text: string, max: number): string {
  const lines = text.split("\n");
  let len = text.length;
  for (let keep = lines.length - 1; keep >= 1; keep--) {
    len -= lines[keep]!.length + 1; // 末尾の行と、その前の改行を外す
    const note = `\n- …ほか ${lines.length - keep} 行は省きました。get_skill に知らない id を渡すと、全件の一覧が返ります。`;
    if (len + note.length <= max) return `${lines.slice(0, keep).join("\n")}${note}`;
  }
  return clip(text, max);
}

/** 使い方の行。プラグインが持っている部品の行だけを出す。 */
function usageLines(plugin: CatalogPlugin): string[] {
  const lines = [
    "使い方:",
    '- skill: 下の一覧から目的に合うものを選び、get_skill(skill="<id>") で本文を読みます。' +
      '本文の中のファイル参照は get_reference(skill="<id>", path="…") で開きます。長い本文は応答の末尾の案内どおり page で続きを読みます。',
  ];
  const commands = promptCommands(plugin);
  if (commands.length > 0) {
    lines.push(
      `- slash command: / の一覧に、この MCP の prompt として出ます。出ない client や、本文が別の command を使うときは get_command(name="<name>") で本文を読みます (${nameList(commands.map((c) => c.name))})。`,
    );
  }
  if (plugin.agents.length > 0) {
    lines.push(
      `- subagent: get_agent(name="<name>") で定義を読み、手元の subagent として動かします (${nameList(plugin.agents.map((a) => a.name))})。`,
    );
  }
  // 移植した script は pack より先に案内する (pack を用意しなくても動く。F-0312)。
  if (plugin.scripts.length > 0) {
    lines.push(
      `- run_script: このサーバーの中で動かせる検査の script: ${plugin.scripts.map((s) => `${s.id}（${s.title}）`).join("、")}`,
    );
  }
  if (plugin.runtime) {
    lines.push(
      `- 手元の部品: prepare_runtime が、runtime pack の用意と、依存・hook・subagent を入れる手順を返します (要るもの: ${needsList(plugin.runtime)})。`,
    );
  } else if (plugin.localRuntime.mode === "off") {
    lines.push(`- 手元の script・hook: 配っていません (${clip(plugin.localRuntime.reason, 120)})。`);
  }
  return lines;
}

function buildInstructions(plugin: CatalogPlugin, descMax: number): string {
  const lines: string[] = [];
  // 「使い始めに 1 回準備する」を先頭に置く (instructions が切られても残るように)。文の正本は local.ts の prepLead。
  const lead = prepLead(plugin);
  if (lead) lines.push(lead, "");
  lines.push(
    `${plugin.name}（${plugin.slug} v${plugin.version}）の MCP です。skill の本文と資料を返し、手元で動かす部品の用意を手伝います。`,
  );
  if (plugin.description) lines.push(clip(plugin.description, PLUGIN_DESCRIPTION_MAX));
  lines.push("", ...usageLines(plugin));
  lines.push("", `skill 一覧（${plugin.skills.length} 件）:`);
  for (const s of plugin.skills) {
    const desc = descMax > 0 && s.description ? `: ${clip(s.description, descMax)}` : "";
    lines.push(`- ${s.id}${desc}`);
  }
  return lines.join("\n");
}

const resourceListCache = new Map<string, { uri: string; name: string; mimeType: string }[]>();

export function resourceUri(slug: string, path: string): string {
  return `${RESOURCE_SCHEME}://${slug}/${path.split("/").map(encodeURIComponent).join("/")}`;
}

function mimeOf(path: string): string {
  const ext = path.slice(path.lastIndexOf(".") + 1).toLowerCase();
  if (ext === "md") return "text/markdown";
  if (ext === "json") return "application/json";
  if (ext === "yaml" || ext === "yml") return "application/yaml";
  return "text/plain";
}

function resourceList(plugin: CatalogPlugin) {
  let list = resourceListCache.get(plugin.slug);
  if (!list) {
    list = allPaths(plugin).map((p) => ({ uri: resourceUri(plugin.slug, p), name: p, mimeType: mimeOf(p) }));
    resourceListCache.set(plugin.slug, list);
  }
  return list;
}

// ---- 本体 ----

/** id か frontmatter の name で skill を探す (LLM は name の方を渡すことがある)。 */
function lookupSkill(plugin: CatalogPlugin, idOrName: string): CatalogSkill | undefined {
  return plugin.skills.find((s) => s.id === idOrName) ?? plugin.skills.find((s) => s.name === idOrName);
}

function unknownSkill(plugin: CatalogPlugin, id: string): string {
  return (
    `skill「${clip(id, 100)}」はこのプラグインにありません。\n` +
    `使える skill: ${plugin.skills.map((s) => s.id).join(", ")}\n` +
    'どれかを選んで get_skill(skill="<id>") を呼んでください。'
  );
}

/** skill の prompt (prompts/get) の末尾に足す依頼文。本文はこの分も予算に入れて組み立てる。 */
export function promptTail(skill: CatalogSkill): string {
  return `\n\n---\nskill「${skill.id}」の手順に従って作業を進めてください。`;
}

export function createPluginServer(plugin: CatalogPlugin, deps: ServerDeps): McpServer {
  const server = new McpServer(
    { name: `plugin-mcp-${plugin.slug}`, title: plugin.name, version: plugin.version },
    {
      instructions: instructionsFor(plugin),
      // 一覧は deploy の間は変わらず、stateless なので通知の stream も持たない (subscriptions/listen は断る)。
      // 何も書かないと SDK は listChanged: true を宣言するので、実際の振る舞いに合わせて false を明示する。
      capabilities: {
        tools: { listChanged: false },
        prompts: { listChanged: false },
        resources: { listChanged: false },
      },
    },
  );

  server.registerTool(
    "get_skill",
    {
      ...TOOL_TEXT.get_skill,
      inputSchema: GET_SKILL_INPUT,
      annotations: { readOnlyHint: true, openWorldHint: false },
    },
    async ({ skill: id, page }) => {
      const skill = lookupSkill(plugin, id);
      if (!skill) return fail(unknownSkill(plugin, id));
      const r = await composeSkill(plugin, skill, deps.load, { page });
      return r.ok ? ok(r.text) : fail(r.message);
    },
  );

  server.registerTool(
    "get_reference",
    {
      ...TOOL_TEXT.get_reference,
      inputSchema: GET_REFERENCE_INPUT,
      annotations: { readOnlyHint: true, openWorldHint: false },
    },
    async ({ path, skill: id, page }) => {
      let skill: CatalogSkill | undefined;
      if (id !== undefined) {
        skill = lookupSkill(plugin, id);
        if (!skill) return fail(unknownSkill(plugin, id));
      }
      const r = await composeReference(plugin, skill, path, deps.load, { page });
      return r.ok ? ok(r.text) : fail(r.message);
    },
  );

  const tools = toolNamesFor(plugin);

  if (tools.includes("get_command")) {
    server.registerTool(
      "get_command",
      {
        title: TOOL_TEXT.get_command.title,
        description: `${TOOL_TEXT.get_command.description}\n使える name: ${nameList(plugin.commands.map((c) => c.name))}`,
        inputSchema: GET_COMMAND_INPUT,
        annotations: { readOnlyHint: true, openWorldHint: false },
      },
      async ({ name, arguments: raw }) => {
        const cmd = lookupCommand(plugin, name);
        if (!cmd) return fail(unknownCommand(plugin, name));
        // / の prompt (下の registerPrompt) と同じ composeCommand で組み立てる (2 つの経路で本文を食い違わせない)。
        const r = await composeCommand(plugin, cmd, deps.load, raw);
        return r.ok ? ok(r.text) : fail(r.message);
      },
    );
  }

  if (tools.includes("get_agent")) {
    server.registerTool(
      "get_agent",
      {
        title: TOOL_TEXT.get_agent.title,
        description: `${TOOL_TEXT.get_agent.description}\n使える name: ${nameList(plugin.agents.map((a) => a.name))}`,
        inputSchema: GET_AGENT_INPUT,
        annotations: { readOnlyHint: true, openWorldHint: false },
      },
      async ({ name, page }) => {
        const agent = lookupAgent(plugin, name);
        if (!agent) return fail(unknownAgent(plugin, name));
        const r = await composeAgent(plugin, agent, deps.load, page);
        return r.ok ? ok(r.text) : fail(r.message);
      },
    );
  }

  if (tools.includes("run_script")) {
    const usage = plugin.scripts
      .map((s) => `- ${s.id}（${s.title}）: ${SCRIPT_USAGE[s.id as ScriptId] ?? ""}`)
      .join("\n");
    server.registerTool(
      "run_script",
      {
        title: TOOL_TEXT.run_script.title,
        description: `${TOOL_TEXT.run_script.description}\n${usage}`,
        inputSchema: runScriptInput(plugin),
        annotations: { readOnlyHint: true, openWorldHint: false },
      },
      async (input) => {
        const { script, args, continuation } = input as { script: string; args?: unknown; continuation?: string };
        const r = await runPortedScript(
          { plugin: plugin.slug, script, args: args ?? {}, continuation },
          { userId: deps.userId, secret: deps.continuationSecret, nowMs: deps.nowMs, load: deps.load },
        );
        return r.isError ? fail(r.text) : ok(r.text);
      },
    );
  }

  const runtime = plugin.runtime;
  if (runtime && tools.includes("prepare_runtime")) {
    server.registerTool(
      "prepare_runtime",
      {
        ...TOOL_TEXT.prepare_runtime,
        inputSchema: PREPARE_RUNTIME_INPUT,
        // サーバーの側では何も変えない (短い期限の URL を出すだけ)。手元で実行するかは利用者の Claude が決める。
        annotations: { readOnlyHint: true, openWorldHint: false },
      },
      async () => {
        const { token, expiresAt } = await issueRuntimeToken(deps.continuationSecret, {
          slug: plugin.slug,
          sha256: runtime.sha256,
          userId: deps.userId,
          nowMs: deps.nowMs,
        });
        return ok(composeRuntime(plugin, runtime, { url: `${deps.origin}${runtime.path}`, token, expiresAt }));
      },
    );
  }

  for (const skill of promptSkills(plugin)) {
    const tail = promptTail(skill);
    server.registerPrompt(
      skill.id,
      { title: skill.name, description: clip(skill.description, PROMPT_DESCRIPTION_MAX) },
      async () => {
        const r = await composeSkill(plugin, skill, deps.load, {
          extraTokens: estimateTokens(tail),
          extraChars: tail.length,
        });
        if (!r.ok) throw new ProtocolError(ProtocolErrorCode.InternalError, r.message);
        return {
          description: clip(skill.description, PROMPT_DESCRIPTION_MAX),
          messages: [{ role: "user", content: { type: "text", text: r.text + tail } }],
        };
      },
    );
  }

  for (const cmd of promptCommands(plugin)) {
    const description = commandDescription(cmd);
    const render = async (raw: string | undefined) => {
      const r = await composeCommand(plugin, cmd, deps.load, raw);
      if (!r.ok) throw new ProtocolError(ProtocolErrorCode.InternalError, r.message);
      return { description, messages: [{ role: "user" as const, content: { type: "text" as const, text: r.text } }] };
    };
    // どの command にも任意の引数を持たせる (Claude Code の slash command と同じ)。
    // 本文に $ARGUMENTS が無い command は、引数を本文の末尾に「ARGUMENTS: …」として足す (composeCommand)。
    server.registerPrompt(
      cmd.name,
      {
        title: `/${cmd.name}`,
        description,
        argsSchema: cmd.argumentHint
          ? z.object({ arguments: COMMAND_ARGS.shape.arguments.describe(`引数: ${clip(cmd.argumentHint, 200)}`) })
          : COMMAND_ARGS,
      },
      async ({ arguments: raw }) => render(raw),
    );
  }

  server.registerResource(
    "files",
    new ResourceTemplate(`${RESOURCE_SCHEME}://${plugin.slug}/{+path}`, {
      list: () => ({ resources: resourceList(plugin) }),
    }),
    {
      title: `${plugin.name} のファイル`,
      description: "プラグインの資料 (skill の本文と参照)。長いファイルは 1 ページ目を返し、続きは get_reference で読みます。",
    },
    async (uri, variables) => {
      const raw = Array.isArray(variables.path) ? variables.path.join("/") : (variables.path ?? "");
      let path: string;
      try {
        path = decodeURIComponent(raw);
      } catch {
        throw new ResourceNotFoundError(uri.href, "URI の path を読めませんでした。");
      }
      const r = await composeReference(plugin, undefined, path, deps.load);
      if (!r.ok) throw new ResourceNotFoundError(uri.href, r.message);
      return { contents: [{ uri: uri.href, mimeType: mimeOf(path), text: r.text }] };
    },
  );

  return server;
}
