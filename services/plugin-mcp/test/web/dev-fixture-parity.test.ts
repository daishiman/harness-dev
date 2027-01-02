// 画面の見本 (web/dev-fixture.ts) が、正本とずれていないこと。
// tool の見出しと説明・直下の dir の理由は、見本が正本 (src/mcp/tool-text.ts・src/catalog.ts) を import するので照らさない。
// ここで照らすのは、正本を import できないもの (server.ts の toolNamesFor・promptCommands の決め方と、
// build-bundles.ts の理由の文 (部品の理由と、経路から外したプラグインの理由)) の写しだけ。dev-fixture は document・sessionStorage を使うので Worker の試験から import できず、
// source の文字列を読んで照らす。
import { describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import builder from "../../scripts/build-bundles.ts?raw";
import * as server from "../../src/mcp/server.ts";
import * as toolText from "../../src/mcp/tool-text.ts";
import toolTextSource from "../../src/mcp/tool-text.ts?raw";
import fixture from "../../web/dev-fixture.ts?raw";

const { toolNamesFor } = server;
const NAMES = Object.keys(toolText.TOOL_TEXT);

describe("dev-fixture の写し", () => {
  it("tool の見出しと説明は正本を読む (tool-text.ts は import の無い pure な module で、server.ts は同じものを re-export する)", () => {
    expect(toolTextSource).not.toMatch(/^\s*import\s/m);
    expect(server.TOOL_TEXT).toBe(toolText.TOOL_TEXT);
    expect(fixture).toContain('from "../src/mcp/tool-text.ts"');
    for (const t of Object.values(toolText.TOOL_TEXT)) expect(fixture).not.toContain(t.title);
  });

  it("toolsOf の並びが server.ts の toolNamesFor と同じ (全部の部品を持つプラグインで比べる)", () => {
    const full = catalog.plugins.find((p) => toolNamesFor(p).length === NAMES.length);
    expect(full, "全部の tool を出すプラグインが目録にある").toBeDefined();
    const body = fixture.slice(fixture.indexOf("function toolsOf"), fixture.indexOf("function promptsOf"));
    const order = [...body.matchAll(/"(\w+)"/g)].map((m) => m[1]).filter((n) => NAMES.includes(n!));
    expect(order).toEqual(toolNamesFor(full!));
  });

  it("promptsOf は command を全件出す (server.ts の promptCommands と同じく、skill と同じ名前で外さない)", () => {
    const body = fixture.slice(fixture.indexOf("function promptsOf"), fixture.indexOf("function toDetail"));
    expect(body).toContain("commands: partsOf(p).commands }");
  });

  it("EXCLUDED_SAMPLE の理由の写しは、build-bundles.ts にある文と同じ (直下の dir の理由は正本を読む)", () => {
    const body = fixture.slice(fixture.indexOf("const EXCLUDED_SAMPLE"), fixture.indexOf("\n};", fixture.indexOf("const EXCLUDED_SAMPLE")));
    const copied = [...body.matchAll(/reason: "([^"]+)"/g)].map((m) => m[1]!);
    expect(copied.length, "script・test・binary・other の 4 つ").toBe(4);
    for (const reason of copied) expect(builder, reason).toContain(`"${reason}"`);
    for (const kind of ["agent", "command", "hook"]) expect(body).toContain(`reason: PLUGIN_DIR_REASON.${kind} }`);
  });

  it("SKIPPED_SAMPLE (MCP の経路から外したプラグイン) の理由の写しは、build-bundles.ts にある文と同じ", () => {
    const start = fixture.indexOf("const SKIPPED_SAMPLE");
    const body = fixture.slice(start, fixture.indexOf("\n];", start));
    const copied = [...body.matchAll(/reason: "([^"]+)"/g)].map((m) => m[1]!);
    expect(copied.length, "見本は 1 件以上").toBeGreaterThan(0);
    for (const reason of copied) expect(builder, reason).toContain(`"${reason}"`);
  });
});
