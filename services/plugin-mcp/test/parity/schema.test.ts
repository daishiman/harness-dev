// validate-json-schema-subset の移植が、移植元 (Python 3.11) と同じ違反を同じ順で出すか (T10)。
// 正解は pnpm parity:fixtures が元の script を動かして作る。ここでは workerd の中で TS 版を流して比べる。
import { describe, expect, it } from "vitest";
import { pyJsonParse, PySchemaError } from "../../src/scripts/pyjson.ts";
import { MAX_DEPTH, schemaViolations } from "../../src/scripts/validate-json-schema-subset.ts";
import { compareSchemaCase } from "./compare.ts";
import { fixtures, isFuzzCase } from "./fixtures.ts";

const named = fixtures.schema.filter((c) => !isFuzzCase(c));
const fuzz = fixtures.schema.filter(isFuzzCase);

describe("validate-json-schema-subset: 元の script との照合", () => {
  it("fixture の件数が想定どおり (生成をやり直したら件数も見直す)", () => {
    expect(named.length).toBeGreaterThan(200);
    expect(fuzz.length).toBe(fixtures.fuzz.count);
  });

  it.each(named.map((c) => [c.name, c] as const))("%s", (_name, c) => {
    const r = compareSchemaCase(c);
    expect(r.mismatch).toBeNull();
  });

  it(`fuzz ${fuzz.length} 件 (種 ${fixtures.fuzz.seed}) がすべて一致する`, () => {
    const mismatches = fuzz.map((c) => compareSchemaCase(c).mismatch).filter((m) => m !== null);
    // 食い違いは先頭の数件だけ見せる (全件を出すと読めない)。
    expect(mismatches.slice(0, 5)).toEqual([]);
    expect(mismatches.length).toBe(0);
  });
});

describe("深さの上限 (既知の差)", () => {
  // 根の frame が depth 1、根の $ref で +1、鎖 n 本で +n なので末端は n + 2。
  const refChain = (n: number) => {
    const defs: Record<string, unknown> = {};
    for (let i = 0; i < n; i++) defs[`d${i}`] = { $ref: `#/$defs/d${i + 1}` };
    defs[`d${n}`] = { type: "integer" };
    return pyJsonParse(JSON.stringify({ $defs: defs, $ref: "#/$defs/d0" }));
  };

  it(`鎖 ${MAX_DEPTH - 2} 段 (depth ${MAX_DEPTH}) は検証できる`, () => {
    expect(schemaViolations(pyJsonParse("1"), refChain(MAX_DEPTH - 2))).toEqual([]);
  });

  it(`鎖 ${MAX_DEPTH - 1} 段 (depth ${MAX_DEPTH + 1}) は TS だけが断る (Python は約 995 まで進める)`, () => {
    expect(() => schemaViolations(pyJsonParse("1"), refChain(MAX_DEPTH - 1))).toThrow(PySchemaError);
  });
});
