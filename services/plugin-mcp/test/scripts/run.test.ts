// run_script の本体 (T10)。引数・同梱 schema・分けた実行 (continuation)・応答の予算を確かめる。
import { describe, expect, it } from "vitest";
import { bundleKey } from "../../src/catalog.ts";
import { loaders } from "../../build/bundles/loaders.js";
import { RESPONSE_MAX_CHARS, RESPONSE_MAX_TOKENS, estimateTokens } from "../../src/mcp/budget.ts";
import { CONTINUATION_TTL_SEC, MAX_INPUT_CHARS, stepsBudget } from "../../src/scripts/cpu-budget.ts";
import { pyJsonParse } from "../../src/scripts/pyjson.ts";
import { type RunContext, type RunResult, SCRIPT_ARGS, SCRIPT_USAGE, TITLE_MAX_CHARS, runPortedScript } from "../../src/scripts/run.ts";
import { PORTED_SCRIPTS, isPorted, portedScriptsOf } from "../../src/scripts/ported.ts";
import { schemaViolations, stepSchemaSubset, violationLine } from "../../src/scripts/validate-json-schema-subset.ts";

const SDP = "system-dev-planner";
const XLP = "x-longpost-creator";
const SUBSET = "validate-json-schema-subset";
const NOW_MS = 1_800_000_000_000;
const ARRAY_OF_INT = JSON.stringify({ type: "array", items: { type: "integer" } });

/** 実際の同梱 bundle を読み、要求された key を記録する。 */
function realLoad() {
  const requested: string[] = [];
  const load: RunContext["load"] = async (key) => {
    requested.push(key);
    const loader = loaders[key];
    if (!loader) throw new Error(`bundle がありません: ${key}`);
    return (await loader()).default;
  };
  return { load, requested };
}

function ctx(over: Partial<RunContext> = {}): RunContext {
  return {
    userId: "user-1",
    secret: "test-secret-for-run-0123456789abcdef",
    nowMs: NOW_MS,
    load: async () => {
      throw new Error("この試験では bundle を読まないはず");
    },
    ...over,
  };
}

const run = (plugin: string, script: string, args: unknown, c = ctx(), continuation?: string) =>
  runPortedScript({ plugin, script, args, continuation }, c);

/** 拒否: error で、検証の結果 (OK / FAIL / 途中) を一つも返していない。 */
function expectRejected(r: RunResult, message: string) {
  expect(r.isError).toBe(true);
  expect(r.text).toContain(message);
  expect(r.text).not.toMatch(/: (OK|FAIL|途中) —/);
}

function fitsResponse(r: RunResult) {
  expect(r.text.length).toBeLessThanOrEqual(RESPONSE_MAX_CHARS);
  expect(estimateTokens(r.text)).toBeLessThanOrEqual(RESPONSE_MAX_TOKENS);
}

/** 途中の応答の最後の行が token。 */
function tokenOf(r: RunResult): string {
  expect(r.isError).toBe(false);
  expect(r.text).toContain("途中 —");
  const last = r.text.trimEnd().split("\n").at(-1) as string;
  expect(last).toMatch(/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/);
  return last;
}

/** 応答の「この呼び出しの違反 n 件:」以降の行。 */
function violationLines(r: RunResult): string[] {
  const m = /この呼び出しの違反 (\d+) 件:\n/.exec(r.text);
  if (!m) return [];
  const lines = r.text.slice(m.index + m[0].length).split("\n\n")[0]?.split("\n") ?? [];
  expect(lines).toHaveLength(Number(m[1]));
  return lines;
}

/**
 * 整数の配列に、ところどころ文字列を混ぜた入力。歩の合計が「1 回の予算 × ratio」に最も近い長さを探す。
 * 予算は入力の長さで変わるので、長さごとに求め直す。
 */
function arrayNeeding(ratio: number) {
  const build = (k: number) => JSON.stringify(Array.from({ length: k }, (_, i) => (i % 37 === 5 ? "x" : i)));
  for (let k = 100; k < 200_000; k += 50) {
    const instance = build(k);
    const budget = stepsBudget(instance.length + ARRAY_OF_INT.length) as number;
    const whole = stepSchemaSubset(pyJsonParse(instance), pyJsonParse(ARRAY_OF_INT), null, {
      budget: Number.POSITIVE_INFINITY,
      maxOutputTokens: Number.POSITIVE_INFINITY,
      maxOutputChars: Number.POSITIVE_INFINITY,
    });
    if (whole.steps >= budget * ratio) return { instance, budget, steps: whole.steps, violations: whole.violations };
  }
  throw new Error("見つかりません");
}

describe("run_script: script と引数", () => {
  it("このプラグインに無い script は、使えるものを示して断る", async () => {
    expectRejected(await run(SDP, "nope", {}), "このプラグインに script「nope」はありません。使えるもの: validate-json-schema-subset");
    // ほかのプラグインの script も使えない
    expectRejected(await run(SDP, "validate-title", { title: "a" }), "script「validate-title」はありません");
    expectRejected(await run("harness-creator", SUBSET, {}), "使えるもの: なし");
  });

  it("Object の prototype の名前 (constructor・toString・__proto__) のプラグインは、一覧に無いものとして断る (例外で落ちない)", async () => {
    for (const name of ["constructor", "toString", "__proto__", "hasOwnProperty"]) {
      expect(portedScriptsOf(name), name).toEqual([]);
      expect(isPorted(name, "scripts/validate-title.js"), name).toBe(false);
      expectRejected(await run(name, SUBSET, {}), "使えるもの: なし");
    }
    // 載っているものは、そのまま引ける
    expect(portedScriptsOf(XLP).map((s) => s.id)).toEqual(["validate-title"]);
    expect(isPorted(XLP, "scripts/validate-title.js")).toBe(true);
  });

  it("args の誤り (知らない項目・型・上限) は zod の説明つきで断る", async () => {
    expectRejected(await run(XLP, "validate-title", { title: "a", extra: 1 }), "args が正しくありません。");
    expectRejected(await run(XLP, "validate-title", { title: 1 }), "args が正しくありません。");
    expectRejected(await run(XLP, "validate-title", { title: "a", maxChars: 0 }), "args が正しくありません。");
    expectRejected(await run(XLP, "validate-title", { title: "a", maxChars: 1.5 }), "args が正しくありません。");
    expectRejected(
      await run(XLP, "validate-title", { title: "a".repeat(TITLE_MAX_CHARS + 1) }),
      "args が正しくありません。",
    );
    expectRejected(await run(SDP, SUBSET, { instance: "1", schemaPath: "../secret.json" }), "args が正しくありません。");
  });

  it("schema と schemaPath は、どちらか一方だけ", async () => {
    const both = await run(SDP, SUBSET, { instance: "1", schema: "{}", schemaPath: "schemas/feature-context.schema.json" });
    expectRejected(both, "schema と schemaPath のどちらか一方だけを渡してください。");
    expectRejected(await run(SDP, SUBSET, { instance: "1" }), "どちらか一方だけ");
  });
});

describe("run_script: 同梱の schema (schemaPath)", () => {
  it("プラグイン共有の bundle から読み、無ければ使えるものの一覧を示す", async () => {
    const { load, requested } = realLoad();
    const r = await run(SDP, SUBSET, { instance: "{}", schemaPath: "schemas/no-such.schema.json" }, ctx({ load }));
    expectRejected(r, "schemaPath「schemas/no-such.schema.json」はありません。使えるもの:");
    expect(r.text).toContain("- schemas/feature-context.schema.json");
    expect(r.text.match(/^- schemas\//gm)).toHaveLength(9);
    expect(requested).toEqual([bundleKey(SDP, "_plugin")]);
  });

  it("正しい schemaPath なら、その schema で検証する", async () => {
    const { load } = realLoad();
    const r = await run(SDP, SUBSET, { instance: "{}", schemaPath: "schemas/feature-context.schema.json" }, ctx({ load }));
    expect(r.isError).toBe(false);
    expect(r.text).toMatch(/^validate-json-schema-subset \(system-dev-planner\): FAIL — 違反 \d+ 件/);
    expect(r.text).toContain("- $: required property missing: graph_node_id");
  });
});

describe("run_script: 検証の結果", () => {
  it("違反が無ければ OK、あれば FAIL と違反の一覧 (FAIL は error ではない)", async () => {
    const ok = await run(SDP, SUBSET, { instance: "[1,2]", schema: ARRAY_OF_INT });
    expect(ok).toEqual({ text: "validate-json-schema-subset (system-dev-planner): OK — 違反はありません", isError: false });

    const fail = await run(SDP, SUBSET, { instance: '[1,"x"]', schema: ARRAY_OF_INT });
    expect(fail.isError).toBe(false);
    expect(fail.text).toContain("FAIL — 違反 1 件");
    expect(violationLines(fail)).toEqual(
      schemaViolations(pyJsonParse('[1,"x"]'), pyJsonParse(ARRAY_OF_INT)).map(violationLine),
    );
  });

  it("JSON として読めない・元でも例外になる schema・検証できない正規表現は、理由を示して断る", async () => {
    expectRejected(await run(SDP, SUBSET, { instance: "[1,", schema: "{}" }), "JSON として読めません");
    expectRejected(
      await run(SDP, SUBSET, { instance: "1", schema: '{"$ref":"http://example.com/x"}' }),
      "schema の形がこの検証器で扱えません",
    );
    expectRejected(
      await run(SDP, SUBSET, { instance: '"aa"', schema: '{"pattern":"(a)*\\\\1"}' }),
      "MCP では検証できない正規表現",
    );
  });

  it("instance と schema の合計が予算を超える入力は、検証を始めずに断る", async () => {
    const instance = `${" ".repeat(MAX_INPUT_CHARS - 1)}1`;
    expect(stepsBudget(instance.length)).not.toBeNull();
    const r = await run(SDP, SUBSET, { instance, schema: ARRAY_OF_INT });
    expectRejected(r, "入力が大きすぎて");
    expect(r.text).toContain(`${MAX_INPUT_CHARS} 文字まで`);
  });
});

describe("run_script: continuation で分けて続ける", () => {
  it("2 回に分けた結果を合わせると、一度に流した結果と同じ", async () => {
    const big = arrayNeeding(1.5);
    expect(big.steps).toBeGreaterThan(big.budget);
    expect(big.steps).toBeLessThan(2 * big.budget);
    const args = { instance: big.instance, schema: ARRAY_OF_INT };

    const first = await run(SDP, SUBSET, args);
    expect(first.text).toContain("(呼び出し 1/3)");
    const second = await run(SDP, SUBSET, args, ctx(), tokenOf(first));
    expect(second.isError).toBe(false);
    expect(second.text).toContain(`FAIL — 違反 ${big.violations.length} 件 (2 回の呼び出しの通算`);
    expect([...violationLines(first), ...violationLines(second)]).toEqual(big.violations.map(violationLine));
    expect(violationLines(first).length).toBeGreaterThan(0);
    expect(violationLines(second).length).toBeGreaterThan(0);
  });

  it("3 回で終わらなければ、未完了として断る (4 回目の token は出さない)", async () => {
    const huge = arrayNeeding(3.5);
    const args = { instance: huge.instance, schema: ARRAY_OF_INT };
    const first = await run(SDP, SUBSET, args);
    const second = await run(SDP, SUBSET, args, ctx(), tokenOf(first));
    expect(second.text).toContain("(呼び出し 2/3)");
    const third = await run(SDP, SUBSET, args, ctx(), tokenOf(second));
    expectRejected(third, "未完了 — 3 回の呼び出しで検証を終えられませんでした");
    expect(third.text).not.toMatch(/[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}$/);
  });

  describe("使えない continuation", () => {
    const setup = async () => {
      const big = arrayNeeding(1.5);
      const args = { instance: big.instance, schema: ARRAY_OF_INT };
      return { args, token: tokenOf(await run(SDP, SUBSET, args)) };
    };

    it("別の入力・別の利用者のものは使えない", async () => {
      const { args, token } = await setup();
      const otherInput = { ...args, instance: args.instance.replace("[0,", "[1,") };
      expectRejected(await run(SDP, SUBSET, otherInput, ctx(), token), "別の入力・別の利用者・別の script のものです");
      expectRejected(await run(SDP, SUBSET, args, ctx({ userId: "user-2" }), token), "別の入力・別の利用者");
    });

    it("期限 (15 分) が切れたものは使えない", async () => {
      const { args, token } = await setup();
      const later = ctx({ nowMs: NOW_MS + CONTINUATION_TTL_SEC * 1000 });
      expectRejected(await run(SDP, SUBSET, args, later, token), "期限 (15 分) が切れています");
    });

    it("書き換えたもの・別の secret のものは読み取れない", async () => {
      const { args, token } = await setup();
      const i = token.length - 10;
      const flipped = token.slice(0, i) + (token[i] === "A" ? "B" : "A") + token.slice(i + 1);
      expectRejected(await run(SDP, SUBSET, args, ctx(), flipped), "continuation が使えません (読み取れません)");
      expectRejected(await run(SDP, SUBSET, args, ctx({ secret: "rotated-secret-0123456789abcdef" }), token), "読み取れません");
    });

    it("validate-title は continuation を受け付けない", async () => {
      const { token } = await setup();
      expectRejected(await run(XLP, "validate-title", { title: "a" }, ctx(), token), "validate-title は continuation を使いません。");
    });
  });
});

describe("run_script: validate-title", () => {
  it("合格も不合格も、元の script と同じ形の JSON で返す (不合格は error ではない)", async () => {
    const ok = await run(XLP, "validate-title", { title: "プロンプトが動かない原因は前提の省略" });
    expect(ok.isError).toBe(false);
    expect(JSON.parse(ok.text)).toMatchObject({ ok: true, failed: [], nextAction: null });

    const ng = await run(XLP, "validate-title", { title: "前編: AI を作った話", maxChars: 5 });
    expect(ng.isError).toBe(false);
    const body = JSON.parse(ng.text);
    expect(body.ok).toBe(false);
    expect(body.failed.map((f: string) => f.split(" ")[0])).toEqual(["T1", "T5", "T6"]);
    expect(body.nextAction).toContain("get_reference");
  });

  // 1,000 文字の上限で、検査の detail が最も膨らむ入力でも応答の予算に収まる (run.ts の TITLE_MAX_CHARS の根拠)。
  const forbidden = "作った話してみた話になった話だった話理想はこんな状態このまま放置すると最悪のパターン最悪な未来と感じたことはありませんか前編後編";
  const adversarial: [string, string][] = [
    ["NFC で 3 倍に伸びる文字 (U+FB2C)", "\uFB2C".repeat(TITLE_MAX_CHARS)],
    ["絵文字だけ", "\u{1F600}".repeat(TITLE_MAX_CHARS / 2)],
    ["制御文字だけ (JSON で 6 文字ずつ)", "\u0001".repeat(TITLE_MAX_CHARS)],
    ["孤立した surrogate だけ", "\ud800".repeat(TITLE_MAX_CHARS)],
    ["禁止表現の詰め込み", forbidden.repeat(Math.floor(TITLE_MAX_CHARS / forbidden.length))],
    ["ファイル名に使えない文字だけ", "/".repeat(TITLE_MAX_CHARS)],
    ["全部の混合", "\uFB2C\u{1F600}\u0001\ud800/:*?\"<>|\n作った話".repeat(Math.floor(TITLE_MAX_CHARS / 20))],
  ];

  it.each(adversarial)("%s でも応答の上限に収まる", async (_label, title) => {
    expect(title.length).toBeLessThanOrEqual(TITLE_MAX_CHARS);
    const r = await run(XLP, "validate-title", { title, maxChars: 1 });
    expect(r.isError).toBe(false);
    fitsResponse(r);
    expect(JSON.parse(r.text).ok).toBe(false);
  });
});

describe("run_script の使い方の文 (SCRIPT_USAGE)", () => {
  it("どの script にも、移植元の path (PORTED_SCRIPTS の source) を先頭に添える", () => {
    const ported = Object.values(PORTED_SCRIPTS).flat();
    expect(Object.keys(SCRIPT_USAGE).sort()).toEqual(Object.keys(SCRIPT_ARGS).sort());
    for (const s of ported) {
      expect(s.id in SCRIPT_USAGE, s.id).toBe(true);
      expect(SCRIPT_USAGE[s.id as keyof typeof SCRIPT_USAGE].startsWith(`${s.source} の TS 版。`), s.id).toBe(true);
    }
    expect(SCRIPT_USAGE["validate-title"]).toContain("args={title, maxChars?}");
  });
});
