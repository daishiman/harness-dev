// build-bundles が使う規則 (scripts/mcp-route.ts の hook・名前・path と、scripts/runtime-tar.ts の packIncludes) の試験。
// 表は scripts/mcp-route-cases.json の cases 以外の欄 (規則の正本は実装で、表はその例)。
// Codex への写しは、build と同じ対応表 (plugins/harness-creator/references/codex-hook-map.json) で確かめる。
import { describe, expect, it } from "vitest";
import hcCodexManifest from "../../../../plugins/harness-creator/.codex-plugin/plugin.json";
import hcCodexHooks from "../../../../plugins/harness-creator/hooks/codex-hooks.json";
import hcClaudeHooks from "../../../../plugins/harness-creator/hooks/hooks.json";
import codexMapDoc from "../../../../plugins/harness-creator/references/codex-hook-map.json";
import table from "../../scripts/mcp-route-cases.json";
import { SLUG_RE } from "../../src/api/slug.ts";
import type { CatalogCodexUnreachable, CatalogHook } from "../../src/catalog.ts";
import {
  CLAUDE_HOOK_EVENTS,
  HOOKS_FILE,
  McpRouteError,
  NAME_MAX,
  type HookSettings,
  type NameKind,
  type PathRef,
  claudeHookSettings,
  codexHookSettings,
  codexHooksFile,
  extractPathRefs,
  hookEnvOf,
  isSkillAgentsMetadata,
  nameError,
  normalizeHooks,
  promptCollisions,
  readCodexHookMap,
  translateCodexMatcher,
  usesLocalRoot,
} from "../../scripts/mcp-route.ts";
import { packIncludes } from "../../scripts/runtime-tar.ts";

type HookCase = { label: string; doc?: unknown; text?: string; error?: string; hooks?: CatalogHook[] };
type NameCase = { kind: NameKind; name: string; ok: boolean; error?: string };
type CollisionCase = { label: string; skills: string[]; commands: string[]; expect: string[] };
type CodexCase = { label: string; hooks: CatalogHook[]; settings: HookSettings; unreachable: CatalogCodexUnreachable[] };
type EnvCase = { label: string; commands: string[]; env: string[] };
type LocalRootCase = { text: string; uses: boolean };
type PathRefCase = { label: string; text: string; refs: PathRef[] };
type PackCase = { path: string; pack: boolean };
type CodexFileCase = { label: string; text?: string | null; doc?: unknown; file?: string; error?: string };

const hookCases = table.hooks as HookCase[];
const codexMap = readCodexHookMap(JSON.stringify(codexMapDoc));
const labelsUnique = (rows: { label: string }[]) => new Set(rows.map((r) => r.label)).size === rows.length;

describe("normalizeHooks: 共有の表", () => {
  it("表は throw と正規化の両方を含み、label が重ならない", () => {
    expect(hookCases.some((c) => c.error !== undefined)).toBe(true);
    expect(hookCases.some((c) => c.hooks !== undefined)).toBe(true);
    expect(labelsUnique(hookCases)).toBe(true);
    for (const c of hookCases) expect((c.error === undefined) !== (c.hooks === undefined)).toBe(true);
  });

  it.each(hookCases.map((c) => [c.label, c] as const))("%s", (_, c) => {
    const text = c.text ?? JSON.stringify(c.doc);
    if (c.error !== undefined) {
      expect(() => normalizeHooks(text, "sample")).toThrow(McpRouteError);
      expect(() => normalizeHooks(text, "sample")).toThrow(c.error);
    } else {
      expect(normalizeHooks(text, "sample")).toStrictEqual(c.hooks);
    }
  });

  it("throw の文は、どのプラグインのどのファイルかを言う", () => {
    expect(() => normalizeHooks("{", "dev-graph")).toThrow("dev-graph: hooks/hooks.json の中身を JSON として読めません");
  });

  it("表の event は、どれも Claude Code の event の一覧にある", () => {
    for (const c of table.codexHooks as CodexCase[]) for (const h of c.hooks) expect(CLAUDE_HOOK_EVENTS).toContain(h.event);
  });
});

describe("claudeHookSettings", () => {
  it("平らな一覧を settings の形に戻し、元の hooks.json と同じ field を持つ", () => {
    const doc = {
      hooks: {
        PreToolUse: [{ matcher: "Bash", hooks: [{ type: "command", command: "a", timeout: 5, if: "Bash(git *)", onFailure: "block" }] }],
        Stop: [{ hooks: [{ type: "command", command: "b" }, { type: "command", command: "c", asyncRewake: true }] }],
      },
    };
    expect(claudeHookSettings(normalizeHooks(JSON.stringify(doc), "sample"))).toStrictEqual(doc.hooks);
  });
});

describe("Codex への写し (codex-hook-map.json)", () => {
  const codexCases = table.codexHooks as CodexCase[];

  it("表の label が重ならない", () => {
    expect(labelsUnique(codexCases)).toBe(true);
  });

  it.each(codexCases.map((c) => [c.label, c] as const))("%s", (_, c) => {
    const got = codexHookSettings(c.hooks, codexMap);
    expect(got.settings).toStrictEqual(c.settings);
    expect(got.unreachable).toStrictEqual(c.unreachable);
  });

  it("translateCodexMatcher は、当たらない名前を書いた順で返す", () => {
    expect(translateCodexMatcher("WebSearch|Bash|Glob", codexMap)).toStrictEqual({ matcher: "Bash", unreachable: ["WebSearch", "Glob"] });
    expect(translateCodexMatcher("Grep", codexMap)).toStrictEqual({ matcher: null, unreachable: ["Grep"] });
    expect(translateCodexMatcher("Read", codexMap)).toStrictEqual({ matcher: null, unreachable: ["Read"] });
    expect(translateCodexMatcher(" Bash | Edit ", codexMap)).toStrictEqual({ matcher: "Bash|apply_patch|Edit", unreachable: [] });
    expect(translateCodexMatcher("", codexMap)).toStrictEqual({ matcher: "", unreachable: [] });
  });

  it("readCodexHookMap は形の崩れた表を止める", () => {
    const text = (patch: Record<string, unknown>) => JSON.stringify({ ...codexMapDoc, ...patch });
    expect(() => readCodexHookMap("{")).toThrow("codex-hook-map.json の中身を JSON として読めません");
    expect(() => readCodexHookMap(text({ extra: 1 }))).toThrow("codex-hook-map.json の最上位に知らないキーがあります: extra");
    expect(() => readCodexHookMap(text({ codexEvents: "Stop" }))).toThrow("codexEvents は文字列の配列にしてください");
    expect(() => readCodexHookMap(text({ toolMap: { Bash: "Bash" } }))).toThrow("toolMap は");
    expect(() => readCodexHookMap(text({ eventTimeoutMaxSeconds: { SessionEnd: 0 } }))).toThrow("eventTimeoutMaxSeconds は");
  });

  it("対応表の Codex の event は、Codex にしか無い 3 つ (model の要求の前後と中断) を除けば Claude Code の event の名前と同じ", () => {
    const codexOnly = codexMap.codexEvents.filter((e) => !CLAUDE_HOOK_EVENTS.includes(e));
    expect(codexOnly).toStrictEqual(["PreModelRequest", "PostModelRequest", "Interrupt"]);
    for (const e of codexMap.toolScopedEvents) expect(CLAUDE_HOOK_EVENTS).toContain(e);
    for (const e of Object.keys(codexMap.eventTimeoutMaxSeconds)) expect(codexMap.codexEvents).toContain(e);
  });
});

describe("codexHooksFile: 共有の表", () => {
  const cases = table.codexHooksFile as CodexFileCase[];

  it("表は throw と path の両方を含み、label が重ならない", () => {
    expect(cases.some((c) => c.error !== undefined)).toBe(true);
    expect(cases.some((c) => c.file !== undefined)).toBe(true);
    expect(labelsUnique(cases)).toBe(true);
    for (const c of cases) {
      expect((c.error === undefined) !== (c.file === undefined)).toBe(true);
      expect(c.text !== undefined).not.toBe(c.doc !== undefined);
    }
  });

  it.each(cases.map((c) => [c.label, c] as const))("%s", (_, c) => {
    const text = c.text !== undefined ? (c.text ?? undefined) : JSON.stringify(c.doc);
    if (c.error !== undefined) {
      expect(() => codexHooksFile(text, "sample")).toThrow(McpRouteError);
      expect(() => codexHooksFile(text, "sample")).toThrow("sample: .codex-plugin/plugin.json の");
      expect(() => codexHooksFile(text, "sample")).toThrow(c.error);
    } else {
      expect(codexHooksFile(text, "sample")).toBe(c.file);
    }
  });

  it("別のファイルを読むときは、throw の文がそのファイルの名前を言う", () => {
    expect(() => normalizeHooks("{", "harness-creator", "hooks/codex-hooks.json")).toThrow(
      "harness-creator: hooks/codex-hooks.json の中身を JSON として読めません",
    );
  });

  it("harness-creator は Codex 用のファイルを指し、そこから写すと observe は Codex で当たらない hook にならない", () => {
    const file = codexHooksFile(JSON.stringify(hcCodexManifest), "harness-creator");
    expect(file).not.toBe(HOOKS_FILE);
    const codex = codexHookSettings(normalizeHooks(JSON.stringify(hcCodexHooks), "harness-creator", file), codexMap);
    expect(codex.unreachable).toStrictEqual([]);
    const observe = (codex.settings.PostToolUse ?? []).filter((g) => g.hooks.some((h) => h.command.includes("external-intelligence-observe")));
    expect(observe.map((g) => g.matcher)).toStrictEqual(["Bash|apply_patch"]);
    // hooks/hooks.json (Claude Code 用) をそのまま写すと、observe は PostToolUseFailure (Codex に無い event) で落ちる。
    const fromClaude = codexHookSettings(normalizeHooks(JSON.stringify(hcClaudeHooks), "harness-creator"), codexMap);
    expect(fromClaude.unreachable.some((u) => u.event === "PostToolUseFailure" && u.command.includes("external-intelligence-observe"))).toBe(true);
  });
});

describe("hookEnvOf: 共有の表", () => {
  it.each((table.hookEnv as EnvCase[]).map((c) => [c.label, c] as const))("%s", (_, c) => {
    expect(hookEnvOf(c.commands.map((command) => ({ event: "Stop", matcher: "", command })))).toStrictEqual(c.env);
  });
});

describe("名前の規則: 共有の表", () => {
  const names = table.names as NameCase[];

  it("表は通る名前と止める名前の両方を含む", () => {
    expect(new Set(names.map((c) => c.ok))).toEqual(new Set([true, false]));
    expect(names.some((c) => [...c.name].length === NAME_MAX && c.ok)).toBe(true);
  });

  it.each(names.map((c) => [`${c.kind} ${c.name.length > 20 ? `${c.name.length} 字` : c.name}`, c] as const))("%s", (_, c) => {
    const err = nameError(c.kind, c.name);
    if (c.ok) expect(err).toBeNull();
    else expect(err).toContain(c.error);
  });

  // build が通す plugin の名前と、Worker が URL (/<slug>/mcp) で受ける slug は同じ形でなければならない
  // (build が通しても URL で引けない plugin を作らない)。定数は別々に持つ (mcp-route.ts は import の無い pure な規則、
  // slug.ts は画面からも読む正本) ので、ここで同じ結論になることを確かめる。
  it("plugin の名前の規則は src/api/slug.ts の SLUG_RE と同じ結論になる (表の名前と境界の値)", () => {
    const boundary = ["a".repeat(NAME_MAX), "a".repeat(NAME_MAX + 1), "-a", "A", "Run-Skill", "", "a\n", "a_b", "a.b", "a-", "0"];
    const all = [...new Set([...names.map((c) => c.name), ...boundary])];
    for (const x of all) expect([x, nameError("plugin", x) === null]).toStrictEqual([x, SLUG_RE.test(x)]);
    // 境界の値は通るものと止めるものの両方を含む (どちらかに偏ると、片方の規則の緩みを見逃す)。
    expect(new Set(boundary.map((x) => SLUG_RE.test(x)))).toEqual(new Set([true, false]));
  });

  it.each((table.promptCollisions as CollisionCase[]).map((c) => [c.label, c] as const))("promptCollisions: %s", (_, c) => {
    expect(promptCollisions(c.skills, c.commands)).toStrictEqual(c.expect);
  });

  // build-bundles の readMdDir は、これが true のファイルだけを agents/ の「.md だけ」の規則から外して読み飛ばす。
  it("readMdDir が読み飛ばすのは skills/<id>/agents/openai.yaml (Codex の skill metadata) の 1 ファイルだけ", () => {
    expect(isSkillAgentsMetadata("skills/run-codex-plugin-install/agents", "openai.yaml")).toBe(true);
    const kept: [string, string][] = [
      ["agents", "openai.yaml"], // プラグイン直下の agents/ は今までどおり止める
      ["commands", "openai.yaml"],
      ["skills/run-a/agents", "other.yaml"], // skill の agents/ でも、ほかの .md でないものは止める
      ["skills/run-a/agents", "openai.yml"],
      ["skills/run-a/agents", "OpenAI.yaml"],
      ["skills/run-a/agents/nested", "openai.yaml"],
      ["skills/agents", "openai.yaml"],
      ["x/skills/run-a/agents", "openai.yaml"],
    ];
    for (const [dir, file] of kept) expect([dir, file, isSkillAgentsMetadata(dir, file)]).toStrictEqual([dir, file, false]);
  });
});

describe("本文が指す path: 共有の表", () => {
  it.each((table.localRoot as LocalRootCase[]).map((c) => [c.text, c] as const))("usesLocalRoot: %s", (_, c) => {
    expect(usesLocalRoot(c.text)).toBe(c.uses);
  });

  const refCases = table.pathRefs as PathRefCase[];
  it("表の label が重ならない", () => {
    expect(labelsUnique(refCases)).toBe(true);
  });

  it.each(refCases.map((c) => [c.label, c] as const))("extractPathRefs: %s", (_, c) => {
    expect(extractPathRefs(c.text)).toStrictEqual(c.refs);
  });
});

describe("packIncludes: 共有の表", () => {
  it.each((table.pack as PackCase[]).map((c) => [c.path, c] as const))("%s", (_, c) => {
    expect(packIncludes(c.path)).toBe(c.pack);
  });
});
