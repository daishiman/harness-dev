// 取消と片付けの文 (src/mcp/prep-text.ts の PREP_TEXT)。prep-text.ts は import を書けないので、
// 文に書いた値 (download の URL の期限) を、正本の定数とここで照らす。
// 取消の効き方そのもの (接続の取消は download を止めない・権限の取消は止める) は test/runtime/route.test.ts が確かめる。
import { describe, expect, it } from "vitest";
import { PREP_TEXT } from "../../src/mcp/prep-text.ts";
import { TOOL_TEXT } from "../../src/mcp/tool-text.ts";
import { RUNTIME_TOKEN_TTL_MS } from "../../src/runtime/token.ts";

/** 文に出てくる「N 分」の N。 */
function minutes(text: string): number[] {
  return [...text.matchAll(/(\d+) 分/g)].map((m) => Number(m[1]));
}

describe("取消と片付けの文", () => {
  it("文に書いた download の URL の期限 (N 分) は、runtime token の期限 (RUNTIME_TOKEN_TTL_MS) と同じ", () => {
    const ttl = RUNTIME_TOKEN_TTL_MS / 60_000;
    expect(minutes(PREP_TEXT.revokeConnection)).toEqual([ttl]);
    expect(minutes(TOOL_TEXT.prepare_runtime.description)).toEqual([ttl]);
    // ほかの文にも「N 分」を書くなら、同じ期限でなければならない。
    for (const [key, text] of Object.entries(PREP_TEXT)) {
      for (const n of minutes(text)) expect(n, key).toBe(ttl);
    }
  });

  it("revoke は、接続の取消と権限の取消の 2 つの文を並べたもの", () => {
    expect(PREP_TEXT.revoke).toBe(PREP_TEXT.revokeConnection + PREP_TEXT.revokePermission);
  });

  it("接続の取消は download を止めると言わず、権限の取消は download も止めると言う", () => {
    expect(PREP_TEXT.revokeConnection).toContain("pack を取りに行けます");
    expect(PREP_TEXT.revokeConnection).not.toMatch(/download[^。]*止まり/);
    expect(PREP_TEXT.revokePermission).toContain("pack の download も止まります");
  });

  it("片付けは、Claude Code と Codex の両方の分を外してから、<slug> の dir ごと消す", () => {
    const c = PREP_TEXT.cleanup;
    for (const word of ["Claude Code", "Codex", "`runtime.py hooks uninstall`", "`agents uninstall`", "<slug> の dir ごと"]) {
      expect(c, word).toContain(word);
    }
    expect(c.indexOf("uninstall")).toBeLessThan(c.indexOf("<slug> の dir ごと"));
  });
});
