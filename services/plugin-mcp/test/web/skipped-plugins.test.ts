// 目録を作るときに MCP の経路から外したプラグイン (src/catalog.ts の skippedPlugins) が、管理画面のプラグインの一覧の末尾に出ること。
// あわせて、プラグインの詳細の「配らないもの」に、部品ごとの理由 (src/api/plugin-spec.ts の excluded[].reasons) が出ること。
// 応答の欄 (src/api/admin.ts の grantsView) は test/api/admin.test.ts、型の写しは test/web/api-types.test.ts が見る。
// ここでは画面 (React の部品) の source の文字列を読んで照らす (test/web/local-runtime-text.test.ts と同じやり方)。
import { describe, expect, it } from "vitest";
import pluginsHome from "../../web/screens/PluginsHome.tsx?raw";

describe("MCP に載せていないプラグイン (管理画面のプラグインの一覧)", () => {
  it("一覧の末尾に出す。プラグインが 1 つも無いときも出す", () => {
    expect(pluginsHome.match(/<SkippedPlugins list=\{view\.skippedPlugins\} \/>/g)).toHaveLength(2);
    // どちらも一覧 (.plugins-list) の最後の子
    expect(pluginsHome.match(/<SkippedPlugins list=\{view\.skippedPlugins\} \/>\s*<\/div>/g)).toHaveLength(2);
  });

  it("0 件なら節ごと出さない。slug と目録の理由をそのまま出し、選べる行 (link) にしない", () => {
    const part = pluginsHome.slice(pluginsHome.indexOf("function SkippedPlugins("));
    const body = part.slice(0, part.indexOf("\n}\n"));
    expect(body).toContain("if (list.length === 0) return null;");
    expect(body).toContain("MCP に載せていないプラグイン");
    expect(body).toContain("{s.slug}");
    expect(body).toContain("{s.reason}");
    expect(body).not.toContain("<a ");
    expect(body).not.toContain("onPick");
  });
});

describe("プラグインの詳細の「配らないもの」(管理画面)", () => {
  it("届け方が none の部品を並べ、部品ごとに目録の理由 (excluded[].reasons) をそのまま出す。理由が無い部品は理由の行を出さない", () => {
    expect(pluginsHome).toContain('const notShipped = spec.excluded.filter((e) => e.via === "none");');
    const start = pluginsHome.indexOf("<dt>配らないもの</dt>");
    const end = pluginsHome.indexOf("<dt>", start + 1);
    expect(start).toBeGreaterThan(0);
    expect(end).toBeGreaterThan(start);
    const part = pluginsHome.slice(start, end);
    expect(part).toContain("{notShipped.map((e) => (");
    expect(part).toContain("{e.reasons.length === 0 ? null : (");
    expect(part).toContain("{e.reasons.map((r) => (");
    expect(part).toMatch(/<li key=\{r\}[^>]*>\s*\{r\}\s*<\/li>/);
  });
});
