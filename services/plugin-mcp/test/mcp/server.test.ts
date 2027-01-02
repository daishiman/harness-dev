// MCP サーバーの中身 (src/mcp/server.ts) の試験。権限の確認 (handler.ts) は通さず、
// 合成したプラグイン (日本語の path・name と id が違う skill・prompt にしない skill・script の有無・
// subagent と slash command と runtime pack の有無) で、tools・prompts・resources と instructions の組み立てを確かめる。
import { type McpHttpHandler, createMcpHandler } from "@modelcontextprotocol/server";
import { describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import type { CatalogFile, CatalogPlugin, CatalogRoutes, CatalogSkill } from "../../src/catalog.ts";
import { estimateTokens } from "../../src/mcp/budget.ts";
import { readRuntimeToken } from "../../src/runtime/token.ts";
import type { LoadBundle } from "../../src/mcp/compose.ts";
import { PREP_TEXT, RUNTIME_BASE_NEEDS } from "../../src/mcp/prep-text.ts";
import {
  INSTRUCTIONS_MAX_CHARS,
  RESOURCE_SCHEME,
  type ServerDeps,
  createPluginServer,
  instructionsFor,
  promptCommands,
  resourceUri,
} from "../../src/mcp/server.ts";
import { type RpcResponse, legacyRequest, modernRequest, readRpc, toolText } from "./helpers.ts";

// ---- 合成したプラグイン ----

function file(path: string, text: string): CatalogFile {
  return { path, chars: text.length, tokens: estimateTokens(text), pages: [0], sha256: "0".repeat(64) };
}

/** 試験では使わない集計 (型を満たすだけ)。 */
const NO_ROUTES: CatalogRoutes = {
  files: 0,
  byVia: { body: 0, run_script: 0, prompt: 0, agent: 0, pack: 0, none: 0 },
  unresolvedRefs: 0,
};

type Bundles = Record<string, Record<string, string>>;

function skill(slug: string, id: string, texts: Record<string, string>, over: Partial<CatalogSkill> = {}): CatalogSkill {
  return {
    id,
    name: id,
    description: `${id} の説明`,
    userInvocable: true,
    bundle: `${slug}/${id}`,
    files: Object.entries(texts).map(([p, t]) => file(p, t)),
    always: [],
    inline: [],
    overflow: [],
    context: "",
    agent: "",
    allowedTools: "",
    needsRuntime: false,
    ...over,
  };
}

const JA_PATH = "references/日本語の資料.md";
const SPACE_PATH = "references/a b+c.md";
const SHARED_PATH = "references/共有の約束.md";

/** slug は instructions と resource の一覧の cache の key なので、本物と重ならない名前にする。 */
function syntheticPlugin(
  slug: string,
  opts: { scripts?: boolean; local?: boolean } = {},
): { plugin: CatalogPlugin; bundles: Bundles } {
  const alphaTexts = {
    "SKILL.md": "# アルファ\n\n手順の本文 (alpha)。references/日本語の資料.md を読む。",
    [JA_PATH]: "日本語の path の資料の本文。",
    [SPACE_PATH]: "空白と + を含む path の本文。",
  };
  const betaTexts = { "SKILL.md": "# ベータ\n\n内部用の手順 (beta)。" };
  const sharedTexts = { [SHARED_PATH]: "プラグイン全体の約束ごと。" };
  const plugin: CatalogPlugin = {
    slug,
    name: `合成 ${slug}`,
    description: "試験のために合成したプラグイン。",
    version: "0.0.1",
    skills: [
      skill(slug, "alpha", alphaTexts, { name: "アルファ手順" }),
      skill(slug, "beta", betaTexts, { userInvocable: false }),
    ],
    shared: Object.entries(sharedTexts).map(([p, t]) => file(p, t)),
    scripts: opts.scripts
      ? [{ id: "validate-title", source: "scripts/validate-title.py", title: "タイトルの検査", sourceSha256: "0".repeat(64) }]
      : [],
    excluded: [],
    routes: NO_ROUTES,
    guide: { source: "derived", summary: "試験のために合成したプラグイン。", examples: [] },
    agents: [],
    commands: [],
    hooks: [],
    codexUnreachable: [],
    localRuntime: { mode: "pack" },
    runtime: null,
  };
  const bundles: Bundles = {
    [`${slug}/alpha`]: alphaTexts,
    [`${slug}/beta`]: betaTexts,
    [`${slug}/_plugin`]: sharedTexts,
  };
  if (opts.local) {
    const agentTexts = { "reviewer.md": AGENT_TEXT };
    const commandTexts = { "do-it.md": DO_IT_TEXT, "status.md": "状態を表示する。" };
    plugin.agents = [
      {
        name: "reviewer",
        description: "見直す担当",
        tools: "Read, Grep",
        model: "sonnet",
        file: file("reviewer.md", AGENT_TEXT),
        path: "agents/reviewer.md",
        needsRuntime: false,
      },
    ];
    plugin.commands = [
      {
        name: "do-it",
        description: "実行する",
        argumentHint: "<topic>",
        allowedTools: "Read, Bash",
        usesArguments: true,
        file: file("do-it.md", DO_IT_TEXT),
        needsRuntime: true,
      },
      {
        name: "status",
        description: "状態を見る",
        argumentHint: "",
        allowedTools: "",
        usesArguments: false,
        file: file("status.md", "状態を表示する。"),
        needsRuntime: false,
      },
    ];
    plugin.hooks = [{ event: "PreToolUse", matcher: "Bash", command: 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/guard.py"' }];
    plugin.runtime = {
      path: `/_runtime/${slug}/${RUNTIME_SHA}.tar.gz`,
      sha256: RUNTIME_SHA,
      bytes: 3 * 1024 * 1024,
      files: 4,
      needs: ["python3"],
      setup: [],
    };
    // alpha は手元の準備が要る skill、gamma は context: fork の skill (prompt にはしない)。
    plugin.skills[0] = { ...plugin.skills[0]!, needsRuntime: true };
    plugin.skills.push(
      skill(slug, "gamma", GAMMA_TEXTS, { userInvocable: false, context: "fork", agent: "reviewer", allowedTools: "Read, Grep" }),
    );
    bundles[`${slug}/gamma`] = GAMMA_TEXTS;
    plugin.excluded = [
      { path: "hooks/", kind: "hook", reason: "hook は event で動くので本文には入れない", via: "pack", files: 1 },
      { path: "agents/reviewer.md", kind: "agent", reason: "subagent の定義", via: "agent" },
      { path: "commands/do-it.md", kind: "command", reason: "slash command", via: "prompt" },
      { path: ".gitignore", kind: "other", reason: "配る意味が無い", via: "none" },
    ];
    bundles[`${slug}/_agents`] = agentTexts;
    bundles[`${slug}/_commands`] = commandTexts;
  }
  return { plugin, bundles };
}

const GAMMA_TEXTS = { "SKILL.md": "# ガンマ\n\n別の context で動かす手順 (gamma)。" };
const AGENT_TEXT = "---\nname: reviewer\ndescription: 見直す担当\ntools: Read, Grep\nmodel: sonnet\n---\n\n見直しの手順。";
const DO_IT_TEXT = "手順: [$ARGUMENTS] を扱う。もう一度 [$ARGUMENTS]。";
const RUNTIME_SHA = "0123456789abcdef".repeat(4);
const SECRET = "test-only-continuation-secret-0123456789abcdef";
const ORIGIN = "https://mcp.test";

/** createPluginServer を handler.ts と同じ option の SDK handler で包み、fetch で叩けるようにする。 */
function serve(plugin: CatalogPlugin, bundles: Bundles) {
  const load: LoadBundle = async (key) => {
    const b = bundles[key];
    if (!b) throw new Error("bundle not found");
    return b;
  };
  const deps: ServerDeps = {
    userId: "u-server-test",
    continuationSecret: SECRET,
    nowMs: Date.now(),
    load,
    origin: ORIGIN,
  };
  const h: McpHttpHandler = createMcpHandler(() => createPluginServer(plugin, deps), {
    legacy: "stateless",
    responseMode: "json",
    keepAliveMs: 0,
  });
  return async (req: Request): Promise<RpcResponse> => readRpc(await h.fetch(req));
}

const A = syntheticPlugin("synthetic-a");
const B = syntheticPlugin("synthetic-b", { scripts: true });
const C = syntheticPlugin("synthetic-c", { local: true });
const callA = serve(A.plugin, A.bundles);
const callB = serve(B.plugin, B.bundles);
const callC = serve(C.plugin, C.bundles);

type Tool = { name: string; inputSchema: { properties?: Record<string, { enum?: string[] }> } };

// ---- tools ----

describe("tools", () => {
  it("run_script は scripts のあるプラグインにだけ出る", async () => {
    const a = await callA(legacyRequest("synthetic-a", "tools/list"));
    const b = await callB(legacyRequest("synthetic-b", "tools/list"));
    const names = (r: RpcResponse) => (r.body.result?.tools as Tool[]).map((t) => t.name).sort();
    expect(names(a)).toEqual(["get_reference", "get_skill"]);
    expect(names(b)).toEqual(["get_reference", "get_skill", "run_script"]);
    const run = (b.body.result?.tools as Tool[]).find((t) => t.name === "run_script");
    expect(run?.inputSchema.properties?.script?.enum).toEqual(["validate-title"]);
  });

  it("get_skill は id でも frontmatter の name でも引ける", async () => {
    for (const key of ["alpha", "アルファ手順"]) {
      const r = await callA(legacyRequest("synthetic-a", "tools/call", { name: "get_skill", arguments: { skill: key } }));
      expect(r.body.result?.isError).toBeUndefined();
      const text = toolText(r);
      expect(text.startsWith("# アルファ手順（合成 synthetic-a / skill: alpha）")).toBe(true);
      expect(text).toContain("手順の本文 (alpha)");
    }
  });

  it("知らない skill は isError で、使える id の一覧を返す", async () => {
    const r = await callA(legacyRequest("synthetic-a", "tools/call", { name: "get_skill", arguments: { skill: "gamma" } }));
    expect(r.body.result?.isError).toBe(true);
    expect(toolText(r)).toContain("使える skill: alpha, beta");
  });

  it("get_reference は skill からの相対で日本語の path を開ける", async () => {
    const r = await callA(
      legacyRequest("synthetic-a", "tools/call", {
        name: "get_reference",
        arguments: { skill: "alpha", path: "日本語の資料.md" },
      }),
    );
    expect(r.body.result?.isError).toBeUndefined();
    expect(toolText(r)).toBe(`# skills/alpha/${JA_PATH}\n\n日本語の path の資料の本文。`);
  });

  it("modern の tools/call も同じ本文を返す (Mcp-Name は ASCII なのでそのまま)", async () => {
    const r = await callA(modernRequest("synthetic-a", "tools/call", { name: "get_skill", arguments: { skill: "beta" } }));
    expect(r.body.error).toBeUndefined();
    expect(toolText(r)).toContain("内部用の手順 (beta)");
  });
});

// ---- prompts ----

describe("prompts", () => {
  it("userInvocable の skill だけが prompt になる", async () => {
    const r = await callA(legacyRequest("synthetic-a", "prompts/list"));
    const prompts = r.body.result?.prompts as { name: string; title?: string }[];
    expect(prompts.map((p) => p.name)).toEqual(["alpha"]);
    expect(prompts[0]?.title).toBe("アルファ手順");
  });

  it("prompts/get は本文に依頼文を足して返す", async () => {
    const r = await callA(legacyRequest("synthetic-a", "prompts/get", { name: "alpha" }));
    const messages = r.body.result?.messages as { role: string; content: { type: string; text: string } }[];
    expect(messages).toHaveLength(1);
    expect(messages[0]?.role).toBe("user");
    expect(messages[0]?.content.text).toContain("手順の本文 (alpha)");
    expect(messages[0]?.content.text.endsWith("skill「alpha」の手順に従って作業を進めてください。")).toBe(true);
  });

  it("prompt にしない skill は prompts/get でも引けない", async () => {
    const r = await callA(legacyRequest("synthetic-a", "prompts/get", { name: "beta" }));
    expect(r.body.error?.code).toBe(-32602);
  });
});

// ---- resources ----

describe("resources", () => {
  it("resourceUri は path の segment ごとに encode する (/ は残す)", () => {
    expect(resourceUri("p", "skills/x/references/a b+c.md")).toBe(`${RESOURCE_SCHEME}://p/skills/x/references/a%20b%2Bc.md`);
    expect(resourceUri("p", "日本/語.md")).toBe(
      `${RESOURCE_SCHEME}://p/${encodeURIComponent("日本")}/${encodeURIComponent("語.md")}`,
    );
  });

  it("一覧に skill のファイルと共有のファイルが全部出て、どれも read で開ける", async () => {
    const list = await callA(legacyRequest("synthetic-a", "resources/list"));
    const resources = list.body.result?.resources as { uri: string; name: string; mimeType: string }[];
    expect(resources.map((x) => x.name)).toEqual([
      "skills/alpha/SKILL.md",
      `skills/alpha/${JA_PATH}`,
      `skills/alpha/${SPACE_PATH}`,
      "skills/beta/SKILL.md",
      SHARED_PATH,
    ]);
    for (const res of resources) {
      expect(res.uri).toBe(resourceUri("synthetic-a", res.name));
      expect(res.mimeType).toBe("text/markdown");
      const read = await callA(legacyRequest("synthetic-a", "resources/read", { uri: res.uri }));
      expect(read.body.error).toBeUndefined();
      const contents = read.body.result?.contents as { uri: string; mimeType: string; text: string }[];
      expect(contents[0]?.uri).toBe(res.uri);
      // 本文の見出しは decode した path (encode したままの path を利用者に見せない)。
      expect(contents[0]?.text.startsWith(`# ${res.name}\n\n`)).toBe(true);
    }
  });

  it("modern の resources/read: Mcp-Name に ASCII 以外を含む URI でも読める", async () => {
    const uri = resourceUri("synthetic-a", SHARED_PATH);
    const r = await callA(modernRequest("synthetic-a", "resources/read", { uri }));
    expect(r.body.error).toBeUndefined();
    const contents = r.body.result?.contents as { text: string }[];
    expect(contents[0]?.text).toContain("プラグイン全体の約束ごと。");
  });

  it("decode できない % は見つからない扱い (-32602 と data.uri)", async () => {
    const uri = `${RESOURCE_SCHEME}://synthetic-a/skills/alpha/%E6%97`;
    const r = await callA(legacyRequest("synthetic-a", "resources/read", { uri }));
    expect(r.body.error?.code).toBe(-32602);
    expect(r.body.error?.data).toMatchObject({ uri });
  });

  it("encode した ../ でもプラグインの外は読めない", async () => {
    const uri = `${RESOURCE_SCHEME}://synthetic-a/${encodeURIComponent("../../etc/passwd")}`;
    const r = await callA(legacyRequest("synthetic-a", "resources/read", { uri }));
    expect(r.body.error?.code).toBe(-32602);
  });

  it("別のプラグインの URI は照合しない", async () => {
    const uri = resourceUri("synthetic-b", SHARED_PATH);
    const r = await callA(legacyRequest("synthetic-a", "resources/read", { uri }));
    expect(r.body.error?.code).toBe(-32602);
  });
});

// ---- 手元で動かす部品 (slash command・subagent・runtime pack) ----

type PromptInfo = { name: string; title?: string; arguments?: { name: string; required?: boolean }[] };

function promptText(r: RpcResponse): string {
  const messages = r.body.result?.messages as { content: { text: string } }[] | undefined;
  return messages?.[0]?.content.text ?? "";
}

const LONE_SURROGATE = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/;

describe("手元で動かす部品", () => {
  it("get_command・get_agent・prepare_runtime は、command・subagent・runtime pack を持つプラグインにだけ出る", async () => {
    const a = await callA(legacyRequest("synthetic-a", "tools/list"));
    const c = await callC(legacyRequest("synthetic-c", "tools/list"));
    const names = (r: RpcResponse) => (r.body.result?.tools as Tool[]).map((t) => t.name);
    expect(names(a)).toEqual(["get_skill", "get_reference"]);
    expect(names(c)).toEqual(["get_skill", "get_reference", "get_command", "get_agent", "prepare_runtime"]);
    const tools = c.body.result?.tools as (Tool & { description: string })[];
    expect(tools.find((t) => t.name === "get_agent")?.description).toContain("使える name: reviewer");
    expect(tools.find((t) => t.name === "get_command")?.description).toContain("使える name: do-it, status");
  });

  it("promptCommands は command を全件返す (skill と同じ名前の command は build-bundles が止めるので、ここでは外さない)", () => {
    const collide = { ...C.plugin.commands[1]!, name: "alpha" };
    const plugin = { ...C.plugin, commands: [...C.plugin.commands, collide] };
    expect(promptCommands(plugin).map((c) => c.name)).toEqual(["do-it", "status", "alpha"]);
  });

  it("slash command は prompt になり、どの command も任意の引数を受ける", async () => {
    const r = await callC(legacyRequest("synthetic-c", "prompts/list"));
    const prompts = r.body.result?.prompts as PromptInfo[];
    expect(prompts.map((p) => p.name)).toEqual(["alpha", "do-it", "status"]);
    expect(prompts.find((p) => p.name === "alpha")?.title).toBe("アルファ手順");
    const doIt = prompts.find((p) => p.name === "do-it");
    expect(doIt?.title).toBe("/do-it");
    expect(doIt?.arguments).toEqual([expect.objectContaining({ name: "arguments" })]);
    expect(doIt?.arguments?.[0]?.required).not.toBe(true);
    // $ARGUMENTS が無い command も、Claude Code の slash command と同じく任意の引数を受ける。
    const status = prompts.find((p) => p.name === "status");
    expect(status?.arguments).toEqual([expect.objectContaining({ name: "arguments" })]);
    expect(status?.arguments?.[0]?.required).not.toBe(true);
  });

  it("$ARGUMENTS は文字どおりに入る ($& や $$ を特別扱いしない)", async () => {
    const arg = "x$&y$$z$'";
    const r = await callC(legacyRequest("synthetic-c", "prompts/get", { name: "do-it", arguments: { arguments: arg } }));
    expect(r.body.error).toBeUndefined();
    const text = promptText(r);
    expect(text).toContain(`手順: [${arg}] を扱う。もう一度 [${arg}]。`);
    expect(text).not.toContain("$ARGUMENTS");
    // 頭の注記: どの command か・手元の準備・skill と command と subagent の読み方・強制されない allowed-tools。
    expect(text).toContain("slash command「/do-it」の本文です");
    expect(text).toContain("## 0. 手元の準備");
    expect(text.indexOf("## 0. 手元の準備")).toBeLessThan(text.indexOf("---\n\n手順:"));
    expect(text).toContain("get_skill");
    expect(text).toContain("get_command");
    expect(text).toContain("get_agent");
    expect(text).toContain("prepare_runtime");
    expect(text).toContain("allowed-tools (Read, Bash) は MCP からは強制されません");
    expect(text).toContain("1 語目だけが届く");
  });

  it("get_command は /name・plugin:name でも引け、prompts/get と同じ本文を返す", async () => {
    const arg = "論点 A";
    const viaPrompt = promptText(
      await callC(legacyRequest("synthetic-c", "prompts/get", { name: "do-it", arguments: { arguments: arg } })),
    );
    for (const name of ["do-it", "/do-it", "synthetic-c:do-it", "/synthetic-c:do-it"]) {
      const r = await callC(
        legacyRequest("synthetic-c", "tools/call", { name: "get_command", arguments: { name, arguments: arg } }),
      );
      expect(r.body.result?.isError, name).toBeUndefined();
      expect(toolText(r), name).toBe(viaPrompt);
    }
  });

  it("知らない command は isError で、使える名前の一覧を返す", async () => {
    const r = await callC(legacyRequest("synthetic-c", "tools/call", { name: "get_command", arguments: { name: "nope" } }));
    expect(r.body.result?.isError).toBe(true);
    expect(toolText(r)).toContain("使える command: do-it, status");
    expect(toolText(r)).toContain('get_command(name="<name>")');
  });

  it("手元の準備が要らない command には「0. 手元の準備」を付けない", async () => {
    const text = promptText(await callC(legacyRequest("synthetic-c", "prompts/get", { name: "status" })));
    expect(text).not.toContain("## 0. 手元の準備");
    expect(text).toContain("prepare_runtime で手元に用意した dir に読み替えて");
  });

  it("引数が無いときは利用者に尋ねるよう書き添える", async () => {
    const r = await callC(legacyRequest("synthetic-c", "prompts/get", { name: "do-it" }));
    const text = promptText(r);
    expect(text).toContain("引数はありません (形: <topic>)");
    expect(text).toContain("手順: [] を扱う。");
  });

  it("長い引数は $ARGUMENTS の数で割った字数で切り、surrogate の組を割らない", async () => {
    const arg = "😀".repeat(1200); // UTF-16 で 2,400 単位。$ARGUMENTS が 2 か所なので 1,000 単位で切る
    const r = await callC(legacyRequest("synthetic-c", "prompts/get", { name: "do-it", arguments: { arguments: arg } }));
    const text = promptText(r);
    expect(text).toContain("先頭の 1000 字で切りました");
    expect(text).toContain(`[${"😀".repeat(500)}]`);
    expect(text).not.toContain("😀".repeat(501));
    expect(LONE_SURROGATE.test(text)).toBe(false);
  });

  it("$ARGUMENTS を持たない command は、引数が無ければ本文をそのまま返す", async () => {
    const r = await callC(legacyRequest("synthetic-c", "prompts/get", { name: "status" }));
    const text = promptText(r);
    expect(text.endsWith("---\n\n状態を表示する。")).toBe(true);
    expect(text).not.toContain("引数");
    expect(text).not.toContain("ARGUMENTS:");
  });

  it("$ARGUMENTS を持たない command に引数が来たら、本文の末尾に「ARGUMENTS: …」を文字どおりに足す", async () => {
    const arg = "verify $& --all";
    const r = await callC(legacyRequest("synthetic-c", "prompts/get", { name: "status", arguments: { arguments: `  ${arg} ` } }));
    expect(r.body.error).toBeUndefined();
    const text = promptText(r);
    expect(text.endsWith(`---\n\n状態を表示する。\n\nARGUMENTS: ${arg}`)).toBe(true);
    expect(text.split("ARGUMENTS:").length - 1).toBe(1);
    expect(text).toContain("1 語目だけが届く");
  });

  it("get_agent は plugin:name でも引け、定義の全文と動かし方を返す", async () => {
    for (const name of ["reviewer", "synthetic-c:reviewer"]) {
      const r = await callC(legacyRequest("synthetic-c", "tools/call", { name: "get_agent", arguments: { name } }));
      expect(r.body.result?.isError).toBeUndefined();
      const text = toolText(r);
      expect(text.startsWith("# subagent: reviewer（合成 synthetic-c）")).toBe(true);
      expect(text).toContain("tools (Read, Grep)");
      expect(text).toContain("model (sonnet)");
      expect(text).toContain('"general-purpose"');
      expect(text.endsWith(AGENT_TEXT)).toBe(true);
    }
  });

  it("知らない subagent は isError で、使える名前の一覧を返す", async () => {
    const r = await callC(legacyRequest("synthetic-c", "tools/call", { name: "get_agent", arguments: { name: "nobody" } }));
    expect(r.body.result?.isError).toBe(true);
    expect(toolText(r)).toContain("使える subagent: reviewer");
  });

  it("prepare_runtime は、この pack だけに使える短い期限の token と手順を返す", async () => {
    const before = Date.now();
    const r = await callC(legacyRequest("synthetic-c", "tools/call", { name: "prepare_runtime", arguments: {} }));
    expect(r.body.result?.isError).toBeUndefined();
    const text = toolText(r);
    expect(text).toContain(`'${ORIGIN}/_runtime/synthetic-c/${RUNTIME_SHA}.tar.gz'`);
    expect(text).toContain(`= '${RUNTIME_SHA}' ]`);
    expect(text).toContain(`plugin-mcp/synthetic-c/0.0.1-${RUNTIME_SHA.slice(0, 12)}"`);
    expect(text).toContain("要るもの: curl, tar, sha256sum か shasum, python3");
    expect(text).toContain("3.00 MiB");
    expect(text).toContain("hook を入れる (1 件: PreToolUse)");
    expect(text).toContain('hooks install --client "$CLIENT"');
    expect(text).toContain("subagent を入れる (1 件)");
    expect(text).toContain('agents install --client "$CLIENT"');
    expect(text).toContain("同意を得てから");
    expect(text).toContain("CLIENT=claude  # Codex なら CLIENT=codex");
    // 片付けは両方の client の分を外してから <slug> の dir ごと消し、取消の効き方を PREP_TEXT の文で言う。
    expect(text).toContain(PREP_TEXT.cleanup.replace("<slug>", "synthetic-c"));
    expect(text).toContain("for CLIENT in claude codex; do");
    expect(text).toContain('rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/plugin-mcp/synthetic-c";');
    expect(text).toContain(`注意: ${PREP_TEXT.revoke}`);
    // token が入るのは最初の sh の塊だけ。
    const blocks = text.split("```sh\n").slice(1);
    expect(blocks[0]).toContain("Authorization: Bearer");
    for (const b of blocks.slice(1)) expect(b).not.toContain("Authorization");
    const token = /Authorization: Bearer ([^']+)'/.exec(text)?.[1];
    expect(token).toBeDefined();
    const payload = await readRuntimeToken(SECRET, token!);
    expect(payload).toMatchObject({ s: "synthetic-c", h: RUNTIME_SHA, u: "u-server-test" });
    expect(payload!.e).toBeGreaterThan(before);
    // 別の secret では読めない。
    expect(await readRuntimeToken(`${SECRET}-other`, token!)).toBeNull();
  });

  it("get_skill の注記と instructions は、持っている部品に合わせて案内する", async () => {
    const skillC = toolText(await callC(legacyRequest("synthetic-c", "tools/call", { name: "get_skill", arguments: { skill: "alpha" } })));
    expect(skillC).toContain("get_agent");
    expect(skillC).toContain("prepare_runtime");
    const skillA = toolText(await callA(legacyRequest("synthetic-a", "tools/call", { name: "get_skill", arguments: { skill: "alpha" } })));
    expect(skillA).not.toContain("get_agent");
    expect(skillA).not.toContain("prepare_runtime");
    expect(skillA).not.toContain("動きません");
    expect(skillA).not.toContain("手元の準備");
    const inst = instructionsFor(C.plugin);
    expect(inst.startsWith("使い始めに 1 回準備する: ")).toBe(true);
    expect(inst).toContain("skill を使わない作業でも、始める前に prepare_runtime を呼んで準備します");
    expect(inst).toContain('get_command(name="<name>") で本文を読みます (do-it, status)。');
    expect(inst).toContain("- subagent: get_agent");
    expect(inst).toContain("- 手元の部品: prepare_runtime が");
    expect(inst).toContain("要るもの: curl, tar, sha256sum か shasum, python3");
    expect(inst.indexOf("使い方:")).toBeLessThan(inst.indexOf("skill 一覧"));
    // pack の無いプラグインの instructions は、準備の文で始めない。
    expect(instructionsFor(A.plugin).startsWith("合成 synthetic-a")).toBe(true);
  });

  it("instructions と prepare_runtime は、同じ「要るもの」の一覧 (RUNTIME_BASE_NEEDS の後にプラグインの needs) を出す", async () => {
    const want = `要るもの: ${[...RUNTIME_BASE_NEEDS, ...C.plugin.runtime!.needs].join(", ")}`;
    expect(want).toContain("sha256sum か shasum");
    expect(instructionsFor(C.plugin)).toContain(want);
    expect(toolText(await callC(legacyRequest("synthetic-c", "tools/call", { name: "prepare_runtime", arguments: {} })))).toContain(want);
    // 本物の目録の pack を持つプラグインでも、instructions は同じ一覧を出す。
    for (const p of catalog.plugins.filter((x) => x.runtime)) {
      expect(instructionsFor(p), p.slug).toContain(`要るもの: ${[...RUNTIME_BASE_NEEDS, ...p.runtime!.needs].join(", ")}`);
    }
  });

  it("手元の準備が要る skill は、本文の前に「0. 手元の準備」を付け、CLAUDE_SKILL_DIR も export する", async () => {
    const text = toolText(await callC(legacyRequest("synthetic-c", "tools/call", { name: "get_skill", arguments: { skill: "alpha" } })));
    const prep = text.indexOf("## 0. 手元の準備");
    expect(prep).toBeGreaterThan(0);
    expect(prep).toBeLessThan(text.indexOf("手順の本文 (alpha)"));
    expect(text).toContain(`DIR="\${XDG_CACHE_HOME:-$HOME/.cache}/plugin-mcp/synthetic-c/0.0.1-${RUNTIME_SHA.slice(0, 12)}"`);
    expect(text).toContain('status --client "$CLIENT"');
    expect(text).toContain('CLAUDE_SKILL_DIR="$DIR/skills/alpha"');
    // 準備の段が pack の dir への読み替えを言うので、注記で同じことを繰り返さない。
    expect(text).not.toContain("手元に用意した dir に読み替えて");
  });

  it("context: fork の skill は、subagent に渡す手順と allowed-tools の注記を見出しに出す", async () => {
    const text = toolText(await callC(legacyRequest("synthetic-c", "tools/call", { name: "get_skill", arguments: { skill: "gamma" } })));
    const body = text.indexOf("別の context で動かす手順 (gamma)");
    for (const phrase of [
      "この skill は context: fork です",
      'subagent_type に "reviewer"',
      'custom agent「reviewer」',
      "frontmatter の allowed-tools (Read, Grep) は MCP からは強制されません",
    ]) {
      const at = text.indexOf(phrase);
      expect(at, phrase).toBeGreaterThan(0);
      expect(at, phrase).toBeLessThan(body);
    }
    // 手元の準備が要らない skill なので、準備の段は付けない。
    expect(text).not.toContain("## 0. 手元の準備");
  });

  it("get_reference は、本文に入れていないファイルを打ち間違いと区別して、次にすることを返す", async () => {
    const ask = async (path: string, call = callC, slug = "synthetic-c") => {
      const r = await call(legacyRequest(slug, "tools/call", { name: "get_reference", arguments: { path } }));
      expect(r.body.result?.isError, path).toBe(true);
      return toolText(r);
    };
    const hook = await ask("${CLAUDE_PLUGIN_ROOT}/hooks/guard.py");
    expect(hook).toContain("(hooks/guard.py) は MCP の本文に入れていません");
    expect(hook).toContain("- 届け方: runtime pack (prepare_runtime) で手元へ");
    expect(hook).toContain('"$DIR/hooks/guard.py"');
    expect(await ask("agents/reviewer.md")).toContain('get_agent(name="reviewer")');
    expect(await ask("commands/do-it.md")).toContain('get_command(name="do-it")');
    expect(await ask(".gitignore")).toContain("- 届け方: 届けない");
    const ported = await ask("scripts/validate-title.py", callB, "synthetic-b");
    expect(ported).toContain('run_script(script="validate-title")');
    // 本当に無いものは、これまでどおり「見つかりませんでした」。
    expect(await ask("references/無い.md")).toContain("は見つかりませんでした");
  });

  it("${CLAUDE_SKILL_DIR} の参照は、skill を渡さないと探さず、渡し方を案内する", async () => {
    const r = await callA(
      legacyRequest("synthetic-a", "tools/call", { name: "get_reference", arguments: { path: `\${CLAUDE_SKILL_DIR}/${JA_PATH}` } }),
    );
    expect(r.body.result?.isError).toBe(true);
    expect(toolText(r)).toContain('skill="<id>" で渡してください');
    const ok = await callA(
      legacyRequest("synthetic-a", "tools/call", {
        name: "get_reference",
        arguments: { skill: "alpha", path: `\${CLAUDE_SKILL_DIR}/${JA_PATH}` },
      }),
    );
    expect(toolText(ok)).toBe(`# skills/alpha/${JA_PATH}\n\n日本語の path の資料の本文。`);
  });
});

// ---- initialize ----

describe("initialize", () => {
  it("serverInfo と instructions と capabilities", async () => {
    const r = await callB(
      legacyRequest("synthetic-b", "initialize", {
        protocolVersion: "2025-11-25",
        capabilities: {},
        clientInfo: { name: "test", version: "0" },
      }),
    );
    const result = r.body.result as {
      serverInfo: { name: string; title?: string; version: string };
      instructions: string;
      capabilities: Record<string, { listChanged?: boolean } | undefined>;
    };
    expect(result.serverInfo).toMatchObject({ name: "plugin-mcp-synthetic-b", title: "合成 synthetic-b", version: "0.0.1" });
    expect(result.instructions).toBe(instructionsFor(B.plugin));
    expect(result.instructions).toContain("- run_script: このサーバーの中で動かせる検査の script: validate-title（タイトルの検査）");
    // 持っていない部品の行は出さない。
    expect(result.instructions).not.toContain("get_agent");
    expect(result.instructions).not.toContain("prepare_runtime");
    // stateless で通知の stream を持たないので、一覧の変更の通知は約束しない。
    for (const cap of ["tools", "prompts", "resources"]) {
      expect(result.capabilities[cap], cap).toEqual({ listChanged: false });
    }
  });
});

// ---- instructions ----

/** 説明の長い skill を n 件持つプラグイン (instructions の切り詰めの段階を確かめる)。 */
function manySkills(slug: string, n: number): CatalogPlugin {
  const desc = "あ".repeat(200);
  return {
    slug,
    name: slug,
    description: "",
    version: "0.0.1",
    skills: Array.from({ length: n }, (_, i) => skill(slug, `s-${String(i).padStart(4, "0")}`, {}, { description: desc })),
    shared: [],
    scripts: [],
    excluded: [],
    routes: NO_ROUTES,
    guide: { source: "derived", summary: "", examples: [] },
    agents: [],
    commands: [],
    hooks: [],
    codexUnreachable: [],
    localRuntime: { mode: "pack" },
    runtime: null,
  };
}

/** instructions の skill の行 ("- <id>..." の行)。 */
function skillLines(text: string): string[] {
  return text.split("\n").filter((l) => l.startsWith("- s-"));
}

describe("instructions の長さ", () => {
  it("本物の 23 件すべてが上限に収まり、skill の id を全部含む", () => {
    expect(catalog.plugins).toHaveLength(23);
    for (const p of catalog.plugins) {
      const text = instructionsFor(p);
      expect(text.length, p.slug).toBeLessThanOrEqual(INSTRUCTIONS_MAX_CHARS);
      const ids = new Set(
        text
          .split("\n")
          .filter((l) => l.startsWith("- "))
          .map((l) => l.slice(2).split(":")[0]),
      );
      for (const s of p.skills) expect(ids.has(s.id), `${p.slug}/${s.id}`).toBe(true);
    }
  });

  it("収まるうちは説明を 120 文字で残す", () => {
    const lines = skillLines(instructionsFor(manySkills("inst-120", 10)));
    expect(lines).toHaveLength(10);
    expect(lines[0]).toBe(`- s-0000: ${"あ".repeat(119)}…`);
  });

  it("120 文字で溢れたら 60 文字に縮める", () => {
    const text = instructionsFor(manySkills("inst-60", 30));
    expect(text.length).toBeLessThanOrEqual(INSTRUCTIONS_MAX_CHARS);
    expect(skillLines(text)[0]).toBe(`- s-0000: ${"あ".repeat(59)}…`);
  });

  it("60 文字でも溢れたら説明を外して id だけにする", () => {
    const text = instructionsFor(manySkills("inst-0", 120));
    expect(text.length).toBeLessThanOrEqual(INSTRUCTIONS_MAX_CHARS);
    const lines = skillLines(text);
    expect(lines).toHaveLength(120);
    expect(lines[0]).toBe("- s-0000");
  });

  it("id だけでも溢れたら行の単位で切り、省いた行の数を書き添える (改行は残す)", () => {
    const text = instructionsFor(manySkills("inst-clip", 1500));
    expect(text.length).toBeLessThanOrEqual(INSTRUCTIONS_MAX_CHARS);
    const lines = text.split("\n");
    const kept = skillLines(text);
    expect(kept.length).toBeGreaterThan(300);
    expect(kept.every((l) => /^- s-\d{4}$/.test(l))).toBe(true);
    expect(lines.at(-1)).toBe(
      `- …ほか ${1500 - kept.length} 行は省きました。get_skill に知らない id を渡すと、全件の一覧が返ります。`,
    );
    // 冒頭の使い方は残る。
    expect(text).toContain("使い方:");
  });
});
