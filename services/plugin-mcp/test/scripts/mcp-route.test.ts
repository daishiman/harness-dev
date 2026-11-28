// package-contract.json の mcp_distribution を読む規則 (scripts/mcp-route.ts) の試験。
// 表 (scripts/mcp-route-cases.json) は plugins/harness-creator/tests/test_validate_mcp_route.py も回す。
// こちらで TS の実装、あちらで Python の実装と JSON Schema を同じ表に当て、3 つのずれを止める。
import { describe, expect, it } from "vitest";
import table from "../../scripts/mcp-route-cases.json";
import { EXAMPLES_MAX, McpRouteError, PROMPT_MAX, REASON_MAX, SUMMARY_MAX, lineError, readMcpRoute, reasonError } from "../../scripts/mcp-route.ts";

type Expect = "included" | "excluded" | "error";
type Case = { label: string; text: string | null; expect: Expect };
const cases = table.cases as Case[];

const outcome = (text: string | null): Expect => {
  try {
    return readMcpRoute(text ?? undefined, "sample").route;
  } catch (e) {
    if (e instanceof McpRouteError) return "error";
    throw e; // 規則の外の失敗 (TypeError など) は、試験を落として知らせる
  }
};

describe("readMcpRoute: 共有の表", () => {
  it("表は 3 つの結論をすべて含み、label が重ならない", () => {
    expect(new Set(cases.map((c) => c.expect))).toEqual(new Set(["included", "excluded", "error"]));
    expect(new Set(cases.map((c) => c.label)).size).toBe(cases.length);
  });

  it.each(cases.map((c) => [c.label, c] as const))("%s", (_, c) => {
    expect(outcome(c.text)).toBe(c.expect);
  });
});

describe("readMcpRoute: 返す値と文", () => {
  it("excluded は理由を変えずに返す (前後の空白も残す)", () => {
    const text = JSON.stringify({ mcp_distribution: { route: "excluded", reason: " 手元の git を書き換える " } });
    expect(readMcpRoute(text, "sample")).toEqual({ route: "excluded", reason: " 手元の git を書き換える " });
  });

  it("included は理由を返さない", () => {
    const text = JSON.stringify({ mcp_distribution: { route: "included", reason: "全部載せる" } });
    expect(readMcpRoute(text, "sample")).toEqual({ route: "included" });
  });

  it("throw の文は、どのプラグインかと、どこを直すかを言う", () => {
    const text = JSON.stringify({ mcp_distribution: { route: "excluded" } });
    expect(() => readMcpRoute(text, "harness-creator")).toThrow(
      "harness-creator: mcp_distribution.reason は文字列にしてください",
    );
    expect(() => readMcpRoute('{"mcp_distribution":{"route":"x","extra":1,"another":2}}', "p")).toThrow(
      "p: mcp_distribution に知らないキーがあります: another, extra",
    );
  });

  it("guide は知っているキーだけを写して返す (summary は書いたときだけ)", () => {
    const guide = { summary: "skill を作る", examples: [{ prompt: "新しい skill を作りたい", skill: "run-skill-create" }, { prompt: "直したい" }] };
    const text = JSON.stringify({ mcp_distribution: { route: "included", guide } });
    expect(readMcpRoute(text, "sample")).toStrictEqual({ route: "included", guide });
    const bare = JSON.stringify({ mcp_distribution: { route: "included", guide: { examples: [{ prompt: "直したい" }] } } });
    expect(readMcpRoute(bare, "sample")).toStrictEqual({ route: "included", guide: { examples: [{ prompt: "直したい" }] } });
    // guide を書かなければ、guide のキー自体を持たない (目録が「contract に書いたか」を見分けるため)。
    expect(Object.keys(readMcpRoute(JSON.stringify({ mcp_distribution: { route: "included" } }), "sample"))).toEqual(["route"]);
  });

  it("guide の throw の文は、何件目のどこを直すかを言う", () => {
    const text = (guide: unknown) => JSON.stringify({ mcp_distribution: { route: "included", guide } });
    expect(() => readMcpRoute(text({ examples: [{ prompt: "a" }, { prompt: "b\nc" }] }), "p")).toThrow(
      "p: mcp_distribution.guide.examples[1].prompt に改行・タブなどの制御文字を入れないでください (1 行で書きます)",
    );
    expect(() => readMcpRoute(text({ examples: [] }), "p")).toThrow(`p: mcp_distribution.guide.examples は 1〜${EXAMPLES_MAX} 件の配列にしてください`);
    expect(() => readMcpRoute(text({ examples: [{ prompt: "a", skill: "A" }] }), "p")).toThrow(
      "p: mcp_distribution.guide.examples[0].skill は skill のフォルダ名 (英小文字・数字・-) にしてください",
    );
    const excluded = JSON.stringify({ mcp_distribution: { route: "excluded", reason: "r", guide: { examples: [{ prompt: "a" }] } } });
    expect(() => readMcpRoute(excluded, "p")).toThrow("p: mcp_distribution.guide は route が excluded のときは書けません");
  });

  it("local_runtime は書いたときだけ返し、pack に理由は持たせない", () => {
    const text = (lr: unknown) => JSON.stringify({ mcp_distribution: { route: "included", local_runtime: lr } });
    expect(readMcpRoute(text({ mode: "pack" }), "sample")).toStrictEqual({ route: "included", localRuntime: { mode: "pack" } });
    expect(readMcpRoute(text({ mode: "off", reason: " 配らない " }), "sample")).toStrictEqual({
      route: "included",
      localRuntime: { mode: "off", reason: " 配らない " },
    });
    // 書かなければキー自体を持たない (目録は「書いていない = pack」と読む)。
    expect("localRuntime" in readMcpRoute(JSON.stringify({ mcp_distribution: { route: "included" } }), "sample")).toBe(false);
  });

  it("local_runtime の throw の文は、どこを直すかを言う", () => {
    const text = (lr: unknown) => JSON.stringify({ mcp_distribution: { route: "included", local_runtime: lr } });
    expect(() => readMcpRoute(text({ mode: "off" }), "p")).toThrow("p: mcp_distribution.local_runtime.reason は文字列にしてください");
    expect(() => readMcpRoute(text({ mode: "pack", reason: "r" }), "p")).toThrow(
      "p: mcp_distribution.local_runtime.reason は mode が off のときだけ書きます",
    );
    expect(() => readMcpRoute(text({ mode: "x" }), "p")).toThrow('p: mcp_distribution.local_runtime.mode は "pack" か "off" にしてください');
    expect(() => readMcpRoute(text({ mode: "pack", b: 1, a: 2 }), "p")).toThrow("p: mcp_distribution.local_runtime に知らないキーがあります: a, b");
    const excluded = JSON.stringify({ mcp_distribution: { route: "excluded", reason: "r", local_runtime: { mode: "pack" } } });
    expect(() => readMcpRoute(excluded, "p")).toThrow("p: mcp_distribution.local_runtime は route が excluded のときは書けません");
  });

  it("lineError は場所の名前と上限を文に入れる", () => {
    expect(lineError("あ".repeat(PROMPT_MAX + 1), "prompt", PROMPT_MAX, "頼み方")).toBe(`prompt は ${PROMPT_MAX} 字までにしてください`);
    expect(lineError(" ", "summary", SUMMARY_MAX, "何ができるか")).toBe("summary に、何ができるかを書いてください");
  });

  it("reasonError は上限の数を文に入れる", () => {
    expect(reasonError("あ".repeat(REASON_MAX + 1))).toBe(`reason は ${REASON_MAX} 字までにしてください`);
    expect(reasonError("ふつうの理由")).toBeNull();
  });
});
