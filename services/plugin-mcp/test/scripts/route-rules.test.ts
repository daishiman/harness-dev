// build の規則の定数 (scripts/route-rules.ts) の試験。生成済みの build/bundles/route-rules.json が今の routeRules() と
// 同じかを見る (Python の写しは validate-mcp-route.py --check-catalog がこの JSON と照らす)。
import { describe, expect, it } from "vitest";
import rules from "../../build/bundles/route-rules.json";
import { LOCAL_RUNTIME_MODES, PLUGIN_LEVEL_ROWS, PLUGIN_TOP_DIRS, TEXT_EXT, routeRules } from "../../scripts/route-rules.ts";
import { CODE_EXT, HOOK_COMMANDS, HOOK_DIRECT_RE, HOOK_HEAD_RE, NEEDS_BY_EXT } from "../../scripts/runtime-tar.ts";
import { ROUTE_TABLE } from "../../src/route-table.ts";

describe("route-rules.json", () => {
  it("生成済みの JSON は今の routeRules() と同じ (違えば pnpm -C services/plugin-mcp bundles を流し直す)", () => {
    expect(rules).toStrictEqual(routeRules());
  });

  it("正規表現は source で書き、JSON から作り直しても同じに当たる", () => {
    const r = routeRules();
    expect(new RegExp(r.pack.DOT_TEMPLATE_RE).test(".env.example")).toBe(true);
    expect(new RegExp(r.frontmatter.FRONTMATTER_RE).exec("---\nname: a\n---\n")?.[1]).toBe("name: a");
    expect(new RegExp(r.contract.SKILL_ID_RE).test("run-a")).toBe(true);
  });

  it("routeTable は src/route-table.ts の行をそのまま持つ", () => {
    expect(routeRules().routeTable).toStrictEqual(ROUTE_TABLE.map((row) => ({ ...row })));
  });
});

describe("振り分けの定数", () => {
  it("プラグイン直下の部品の dir は、置いてよい dir に入っている", () => {
    for (const dir of PLUGIN_LEVEL_ROWS.keys()) expect(PLUGIN_TOP_DIRS.has(dir)).toBe(true);
    expect([...PLUGIN_LEVEL_ROWS.keys()].sort()).toStrictEqual(["agents", "commands", "hooks"]);
  });

  it("本文の拡張子と、実行される code の拡張子は重ならない", () => {
    expect([...TEXT_EXT].filter((e) => CODE_EXT.has(e))).toStrictEqual([]);
  });

  it("local_runtime の mode は pack と off", () => {
    expect([...LOCAL_RUNTIME_MODES]).toStrictEqual(["pack", "off"]);
  });
});

describe("拡張子の表 (NEEDS_BY_EXT) から作る規則", () => {
  it("CODE_EXT は NEEDS_BY_EXT の拡張子", () => {
    expect([...CODE_EXT].sort()).toStrictEqual(Object.keys(NEEDS_BY_EXT).sort());
  });

  it("hook の頭のコマンドは長い順で、python3 を python より先に当てる", () => {
    for (let i = 1; i < HOOK_COMMANDS.length; i++) {
      expect(HOOK_COMMANDS[i - 1]!.length).toBeGreaterThanOrEqual(HOOK_COMMANDS[i]!.length);
    }
    expect(HOOK_HEAD_RE.exec("python3 x.py")?.[1]).toBe("python3");
    expect(HOOK_HEAD_RE.exec("  python x.py")?.[1]).toBe("python");
    expect(HOOK_HEAD_RE.exec("shellcheck x")).toBeNull();
  });

  it("直に呼ぶ script は、表の拡張子で終わるときだけ当たる", () => {
    expect(HOOK_DIRECT_RE.exec('"${CLAUDE_PLUGIN_ROOT}/hooks/x.ts" --a')?.[1]).toBe("ts");
    expect(HOOK_DIRECT_RE.exec("${CLAUDE_PLUGIN_ROOT}/hooks/x.rb")?.[1]).toBe("rb");
    expect(HOOK_DIRECT_RE.exec("${CLAUDE_PLUGIN_ROOT}/hooks/x.tsx")).toBeNull();
  });
});
