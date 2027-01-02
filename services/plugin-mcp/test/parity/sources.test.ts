// 照合の正解が、今の移植元から作られたものか (T10)。
// 移植元が変わったのに pnpm parity:fixtures をやり直していなければ、ここで落ちて気づける。
import { describe, expect, inject, it } from "vitest";
import { PORTED_SCRIPTS } from "../../src/scripts/ported.ts";
import { fixtures } from "./fixtures.ts";

describe("照合の正解の鮮度", () => {
  it("fixture を作ったときの移植元の hash が、今の hash と同じ", () => {
    expect(fixtures.sources).toEqual(inject("paritySources"));
  });

  it("Worker で動かす script はすべて照合の対象に入っている", () => {
    const sources = Object.keys(fixtures.sources);
    for (const [plugin, scripts] of Object.entries(PORTED_SCRIPTS)) {
      for (const s of scripts) expect(sources).toContain(`plugins/${plugin}/${s.source}`);
    }
  });
});
