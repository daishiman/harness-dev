// validate-title の移植が、移植元 (Node の validate-title.js) と同じ判定を返すか (T10)。
// nextAction だけは MCP 向けの文言に置き換えているので比べない (compare.ts)。
import { describe, expect, it } from "vitest";
import { compareTitleCase } from "./compare.ts";
import { fixtures } from "./fixtures.ts";

describe("validate-title: 元の script との照合", () => {
  it("case がある", () => {
    expect(fixtures.title.length).toBeGreaterThan(20);
  });

  it.each(fixtures.title.map((c) => [c.name, c] as const))("%s", (_name, c) => {
    expect(compareTitleCase(c)).toBeNull();
  });
});
