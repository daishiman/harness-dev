// .md の頭書きの読み方 (scripts/frontmatter.ts) の試験。表は scripts/mcp-route-cases.json の frontmatter
// (plugins/harness-creator/tests/test_validate_mcp_route.py も同じ表を Python の写しに当てる)。
import { describe, expect, it } from "vitest";
import table from "../../scripts/mcp-route-cases.json";
import { FRONTMATTER_RE, readFrontmatter, skillHead, type SkillHead } from "../../scripts/frontmatter.ts";
import { McpRouteError } from "../../scripts/mcp-route.ts";

type FrontmatterCase = { label: string; text: string; skill?: SkillHead; error?: string };

const cases = table.frontmatter as FrontmatterCase[];
const head = (text: string) => skillHead(readFrontmatter(text, "sample"), "sample-skill", "sample");

describe("頭書き: 共有の表", () => {
  it("表は読めるものと止めるものの両方を含み、label が重ならない", () => {
    expect(cases.some((c) => c.skill !== undefined)).toBe(true);
    expect(cases.some((c) => c.error !== undefined)).toBe(true);
    expect(new Set(cases.map((c) => c.label)).size).toBe(cases.length);
    for (const c of cases) expect((c.skill === undefined) !== (c.error === undefined)).toBe(true);
  });

  it.each(cases.map((c) => [c.label, c] as const))("%s", (_, c) => {
    if (c.error !== undefined) {
      expect(() => head(c.text)).toThrow(McpRouteError);
      expect(() => head(c.text)).toThrow(c.error);
    } else {
      expect(head(c.text)).toStrictEqual(c.skill);
    }
  });
});

describe("readFrontmatter", () => {
  it("頭書きが無い・空なら {} (読めないものだけを止める)", () => {
    expect(readFrontmatter("本文だけ", "x")).toStrictEqual({});
    expect(readFrontmatter("---\n\n---\n", "x")).toStrictEqual({});
    expect(FRONTMATTER_RE.exec("---\nname: a\n---\n本文")?.[1]).toBe("name: a");
  });

  it("止める文は、どのファイルかを頭に出す", () => {
    expect(() => readFrontmatter("---\ndescription: a: b\n---\n", "p: skills/a/SKILL.md")).toThrow(
      /^p: skills\/a\/SKILL\.md: 頭書き \(先頭の --- の間\) を YAML として読めません。/,
    );
  });
});
