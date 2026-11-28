// runtime/runtime.py が利用者に見せる文のうち、MCP の応答と画面にも出るもの (正本は src/mcp/prep-text.ts の PREP_TEXT)。
// runtime.py は TS を読めないので、同じ文を定数に写して持つ。その写しが正本と食い違っていないかを、ここで照らす。
// わざと違えた所は、下の表の expected で正本から作り、why に理由を書く (表に無い違いは試験が落ちる)。
import { describe, expect, it } from "vitest";
import { PREP_TEXT } from "../../src/mcp/prep-text.ts";
import runtimePy from "../../runtime/runtime.py?raw";

/**
 * runtime.py の module の定数 (文字列) を読む。形は `NAME = "…"` か、括弧の中に "…" を並べた形だけ。
 * 並べた "…" は Python と同じくつないで 1 つの文にする。
 */
function pyConst(name: string): string {
  const m = new RegExp(`^${name} = (\\(\\n[\\s\\S]*?\\n\\)|"[^"\\n]*")$`, "m").exec(runtimePy);
  if (!m) throw new Error(`runtime.py に ${name} がありません`);
  const parts = m[1]!.match(/"(?:[^"\\\n]|\\.)*"/g) ?? [];
  return parts.map((p) => JSON.parse(p) as string).join("");
}

/** text の中の marker から後ろ。marker が無ければ試験を落とす (正本の文が変わったら表を見直す)。 */
function from(text: string, marker: string): string {
  const at = text.indexOf(marker);
  if (at < 0) throw new Error(`正本の文に「${marker}」がありません: ${text}`);
  return text.slice(at);
}

/** text の中の a を 1 回だけ b にする。a が 1 回だけ出るのでなければ試験を落とす。 */
function swap(text: string, a: string, b: string): string {
  if (text.split(a).length !== 2) throw new Error(`正本の文に「${a}」が 1 回だけ出るのではありません: ${text}`);
  return text.replace(a, b);
}

interface Row {
  /** runtime.py の定数の名前。 */
  py: string;
  /** 写しの正本 (PREP_TEXT の key)。 */
  key: keyof typeof PREP_TEXT;
  /** 正本の文から、runtime.py が持つはずの文を作る。 */
  expected: (text: string) => string;
  /** 正本と違えた所と、その理由。 */
  why: string;
}

const ROWS: Row[] = [
  {
    py: "CODEX_TRUST_NOTE",
    key: "codexHooks",
    expected: (t) => from(t, "Codex は、"),
    why: "先頭の書き先 (<git の根>/.codex/hooks.json) は写さない。runtime.py は、本当の書き先の path を別の行に出すため。",
  },
  {
    py: "CLAUDE_HOOKS_NOTE",
    key: "claudeHooks",
    expected: (t) => from(t, "入れた後は"),
    why: "先頭の書き先 (<project>/.claude/settings.local.json) は写さない。runtime.py は、install の行に本当の書き先の path を出すため。",
  },
  {
    py: "DECLINED_NOTE",
    key: "consent",
    expected: (t) => from(t, "利用者が断った項目は"),
    why: "前の文 (print で中身を見せ、同意を得てから入れる) は写さない。status は、足りない項目の行ごとに「print で内容を見せ、同意を得てから」を出すため。",
  },
  {
    py: "SKIPPED_NOTE",
    key: "setupSkipped",
    expected: (t) => swap(t, "は動きません。", "と、skippedScripts の script は動きません。"),
    why:
      "「skippedScripts の script」を足す。setup print の JSON は、動かさない script を skippedScripts の欄にだけ出すので、その欄の名前で指す" +
      " (MCP の応答と画面は、段ごとに「動かさない script: …」を並べるので足さない)。",
  },
];

describe("runtime.py の文と PREP_TEXT", () => {
  for (const row of ROWS) {
    it(`${row.py} は PREP_TEXT.${row.key} の写し (違い: ${row.why})`, () => {
      expect(pyConst(row.py)).toBe(row.expected(PREP_TEXT[row.key]));
    });
  }

  it("表の定数は、runtime.py の中で使われている (写しだけが残っていない)", () => {
    for (const row of ROWS) {
      const uses = runtimePy.split(row.py).length - 1;
      expect(uses, row.py).toBeGreaterThanOrEqual(2);
    }
  });

  it("書き先の守りで止まったときの次の手は、どちらも --project <dir> を名指す", () => {
    expect(pyConst("SCOPE_NEXT_STEP")).toContain("--project <dir>");
    expect(PREP_TEXT.writeScope).toContain("`--project <dir>`");
  });
});
