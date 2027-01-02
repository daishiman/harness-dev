// run_script の CPU 予算の定数 (src/scripts/budget.ts) を決めるための計測 (T10)。
//
// Workers は実行中に時計が進まないので、Worker の中では CPU 時間を測れない。そこで次の 2 段で決める。
//   1. この script (Node の V8) で「1 歩」と「入力 1 文字の解析」にかかる時間を測る。workerd も同じ V8 なので、
//      比は近い。本番の CPU の遅さとばらつきに備えて SAFETY 倍の余裕を見る。
//   2. 固定費 (MCP の受付・D1 の 1 文・応答の組み立て) は、deploy 後に `wrangler tail --format json` の
//      cpuTime で、run_script を空に近い入力で呼んだときの値を見る (README の「CPU 予算の確かめ方」)。
//
// 使い方: pnpm tsx scripts/measure-fixed-cost.ts
import { readFileSync } from "node:fs";
import path from "node:path";
import { performance } from "node:perf_hooks";
import { pyJsonParse } from "../src/scripts/pyjson.ts";
import { stepSchemaSubset } from "../src/scripts/validate-json-schema-subset.ts";
import { validateTitle } from "../src/scripts/validate-title.ts";

const SAFETY = 3;
const PLUGIN = path.join(import.meta.dirname, "../../../plugins/system-dev-planner");
const readJson = (rel: string) => readFileSync(path.join(PLUGIN, rel), "utf8");

/** 決定論の擬似乱数 (計測を毎回同じ入力で行うため)。 */
function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

function bigArrayWorkload(n: number): { schema: string; instance: string } {
  const r = rng(n);
  const items = Array.from({ length: n }, (_, i) => ({
    id: `T-${i}`,
    kind: ["feature", "task", "bug"][Math.floor(r() * 3)],
    title: "x".repeat(Math.floor(r() * 80)),
    deps: Array.from({ length: Math.floor(r() * 4) }, () => `T-${Math.floor(r() * n)}`),
    weight: Math.floor(r() * 100),
  }));
  const schema = {
    type: "array",
    uniqueItems: true,
    items: {
      type: "object",
      required: ["id", "kind", "title"],
      additionalProperties: false,
      properties: {
        id: { type: "string", pattern: "^T-\\d+$" },
        kind: { enum: ["feature", "task"] },
        title: { type: "string", minLength: 1, maxLength: 60 },
        deps: { type: "array", items: { type: "string", pattern: "^T-\\d+$" } },
        weight: { type: "integer", minimum: 0, maximum: 50 },
      },
      if: { properties: { kind: { const: "bug" } } },
      then: { required: ["deps"] },
    },
  };
  return { schema: JSON.stringify(schema), instance: JSON.stringify(items) };
}

function median(xs: number[]): number {
  const s = [...xs].sort((a, b) => a - b);
  return s[Math.floor(s.length / 2)]!;
}

function measure(name: string, schemaText: string, instanceText: string) {
  const schema = pyJsonParse(schemaText);
  const instance = pyJsonParse(instanceText);
  const run = () => stepSchemaSubset(instance, schema, null, { budget: Infinity, maxOutputTokens: Infinity, maxOutputChars: Infinity });
  for (let i = 0; i < 20; i++) run(); // JIT を温める
  const times: number[] = [];
  let steps = 0;
  for (let i = 0; i < 30; i++) {
    const t0 = performance.now();
    steps = run().steps;
    times.push(performance.now() - t0);
  }
  const parseTimes: number[] = [];
  for (let i = 0; i < 30; i++) {
    const t0 = performance.now();
    pyJsonParse(instanceText);
    pyJsonParse(schemaText);
    parseTimes.push(performance.now() - t0);
  }
  const chars = instanceText.length + schemaText.length;
  const stepMs = median(times) / steps;
  const parseMsPerChar = median(parseTimes) / chars;
  console.log(
    `${name.padEnd(28)} chars=${String(chars).padStart(8)} steps=${String(steps).padStart(7)} ` +
      `validate=${median(times).toFixed(3)}ms parse=${median(parseTimes).toFixed(3)}ms ` +
      `step=${(stepMs * 1e6).toFixed(0)}ns char=${(parseMsPerChar * 1e6).toFixed(1)}ns`,
  );
  return { stepMs, parseMsPerChar };
}

const results = [
  measure(
    "feature-context example",
    readJson("schemas/feature-context.schema.json"),
    readJson("examples/feature-context.example.json"),
  ),
  ...[100, 1000, 5000].map((n) => {
    const w = bigArrayWorkload(n);
    return measure(`synthetic array n=${n}`, w.schema, w.instance);
  }),
];
const stepMs = Math.max(...results.map((r) => r.stepMs));
const parseMsPerChar = Math.max(...results.map((r) => r.parseMsPerChar));

// validate-title は 1 回で終わる (入力は 1 行の題名)。最大の入力での時間だけ見ておく。
const longTitle = "あ".repeat(4000);
for (let i = 0; i < 50; i++) validateTitle(longTitle);
const t0 = performance.now();
for (let i = 0; i < 50; i++) validateTitle(longTitle);
const titleMs = (performance.now() - t0) / 50;

console.log("\n提案する定数 (SAFETY = %d 倍):", SAFETY);
console.log(`  STEP_MS            = ${(stepMs * SAFETY).toPrecision(2)}`);
console.log(`  PARSE_MS_PER_CHAR  = ${(parseMsPerChar * SAFETY).toPrecision(2)}`);
console.log(`  validate-title (4000 文字) = ${titleMs.toFixed(3)}ms`);
console.log("\n固定費 FIXED_MS は deploy 後に wrangler tail の cpuTime で確かめる (README 参照)。");
