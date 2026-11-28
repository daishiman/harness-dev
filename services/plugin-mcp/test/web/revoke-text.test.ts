// 取り消したときの効き方 (接続の取消・権限の取消) と、手元に残る部品の片付け方を、画面が 1 つの正本から出すこと。
//   - 正本: src/mcp/prep-text.ts の PREP_TEXT (MCP の応答と同じ文)
//   - 画面の部品: web/components/prep-text.tsx (権限の取消の文と、片付けの文を 1 度だけ書く)
// 写しを持つと、URL の期限や片付け方を直したときに、そこだけ古い文が残る。
// React の部品なので、source の文字列を読んで照らす (test/web/local-runtime-text.test.ts と同じやり方)。
import { describe, expect, it } from "vitest";
import { PREP_TEXT } from "../../src/mcp/prep-text.ts";
import connections from "../../web/components/connections.tsx?raw";
import localRuntime from "../../web/components/local-runtime.tsx?raw";
import prepParts from "../../web/components/prep-text.tsx?raw";
import accessSheet from "../../web/screens/AccessSheet.tsx?raw";
import guide from "../../web/screens/Guide.tsx?raw";
import myPlugins from "../../web/screens/MyPlugins.tsx?raw";
import pluginGuide from "../../web/screens/PluginGuide.tsx?raw";
import pluginsHome from "../../web/screens/PluginsHome.tsx?raw";

const tsx = import.meta.glob<string>("../../web/**/*.tsx", { query: "?raw", import: "default", eager: true });
const ts = import.meta.glob<string>("../../web/**/*.ts", { query: "?raw", import: "default", eager: true });
const sources = Object.entries({ ...tsx, ...ts });

describe("画面の取消の文の部品 (web/components/prep-text.tsx)", () => {
  it("権限の取消と片付けの文は PREP_TEXT から出し、import は react と prep-text.ts だけ (画面の bundle に Worker の部品を入れない)", () => {
    expect(prepParts).toContain("{PREP_TEXT.revokePermission}");
    expect(prepParts).toContain("<PrepText text={PREP_TEXT.cleanup} />");
    const imports = [...prepParts.matchAll(/^import .* from "([^"]+)";$/gm)].map((m) => m[1]);
    expect(imports).toEqual(["react", "../../src/mcp/prep-text.ts"]);
  });
});

describe("画面は取消の文を写さず、部品か PREP_TEXT から出す", () => {
  it("権限を外す側 (管理者) と外される側 (利用者) の画面は、同じ RevokedPermissionText を出す", () => {
    for (const [name, src] of [
      ["Guide", guide],
      ["AccessSheet", accessSheet],
      ["MyPlugins", myPlugins],
      ["PluginGuide", pluginGuide],
      ["PluginsHome", pluginsHome],
    ] as const) {
      expect(src, name).toContain("<RevokedPermissionText />");
    }
  });

  it("接続の取消の効き方は PREP_TEXT.revokeConnection で出す (使い方と、本人・管理者の接続の一覧)", () => {
    expect(guide).toContain("{PREP_TEXT.revokeConnection}");
    expect(connections.match(/\$\{PREP_TEXT\.revokeConnection\}/g)).toHaveLength(2);
  });

  it("片付けの文は、手順 (local-runtime.tsx) は CleanupText で、権限の sheet は PREP_TEXT.cleanup で出す", () => {
    expect(localRuntime).toContain("<CleanupText slug=");
    expect(accessSheet).toContain("<PrepText text={PREP_TEXT.cleanup} />");
  });

  it("web のどの source にも、PREP_TEXT の文の写しが無い", () => {
    expect(sources.length).toBeGreaterThan(20);
    for (const [path, src] of sources) {
      for (const [key, text] of Object.entries(PREP_TEXT)) expect(src, `${path} ${key}`).not.toContain(text);
    }
  });

  it("2 つの文をつないだ PREP_TEXT.revoke (末尾は「。」) は画面で使わず、「。」を重ねない", () => {
    expect(PREP_TEXT.revoke.endsWith("。")).toBe(true);
    for (const [path, src] of sources) {
      expect(src, path).not.toMatch(/PREP_TEXT\.revoke\b(?!Connection|Permission)/);
      expect(src, path).not.toContain("。。");
    }
  });

  it("URL の期限の長さ (何分) を画面に書かない (長さは PREP_TEXT.revokeConnection の文にだけある)", () => {
    expect(PREP_TEXT.revokeConnection).toMatch(/\d+ 分/);
    for (const [name, src] of [
      ["local-runtime", localRuntime],
      ["Guide", guide],
      ["connections", connections],
    ] as const) {
      expect(src, name).not.toMatch(/期限[^。\n]*\d+\s*分/);
      expect(src, name).not.toContain("10 分");
    }
  });

  it("会話に読み込んだ内容は消せないこと・片付けの頼み方は、部品の中に 1 度だけ書く", () => {
    for (const [path, src] of sources) {
      if (path.endsWith("/web/components/prep-text.tsx")) continue;
      expect(src, path).not.toContain("読み込んだ内容");
      expect(src, path).not.toContain("の手元の部品を片付けて");
    }
  });
});
