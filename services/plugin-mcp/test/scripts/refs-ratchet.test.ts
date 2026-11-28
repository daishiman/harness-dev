// 解けない参照の数の歯止め (scripts/refs-ratchet.ts) の試験。
import { describe, expect, it } from "vitest";
import baseline from "../../scripts/unresolved-refs-baseline.json";
import { readRefsBaseline, refsRatchet } from "../../scripts/refs-ratchet.ts";

describe("readRefsBaseline", () => {
  it("今の基準の file を読める", () => {
    const counts = readRefsBaseline(JSON.stringify(baseline), "baseline");
    expect(counts).toStrictEqual(baseline.counts);
  });

  it.each([
    ["{", "baseline を JSON として読めません"],
    ["[]", "baseline の counts は「プラグインの slug → 数」の object にしてください"],
    ['{"counts": [1]}', "baseline の counts は「プラグインの slug → 数」の object にしてください"],
    ['{"counts": {"a": -1}}', "baseline の counts.a は 0 以上の整数にしてください"],
    ['{"counts": {"a": 1.5}}', "baseline の counts.a は 0 以上の整数にしてください"],
  ])("形が崩れていたら止める: %s", (text, message) => {
    expect(() => readRefsBaseline(text, "baseline")).toThrow(message);
  });
});

describe("refsRatchet", () => {
  it("増えたものは raised、減ったものは lowered。片方にだけあるものは無い側を 0 とみる", () => {
    expect(refsRatchet({ a: 3, b: 1, c: 2 }, { a: 2, b: 1, d: 4 })).toStrictEqual({
      raised: ["a: 3 件 (基準 2 件)", "c: 2 件 (基準 0 件)"],
      lowered: ["d: 0 件 (基準 4 件)"],
    });
  });

  it("同じなら何も言わない", () => {
    expect(refsRatchet({ a: 1 }, { a: 1 })).toStrictEqual({ raised: [], lowered: [] });
  });
});
