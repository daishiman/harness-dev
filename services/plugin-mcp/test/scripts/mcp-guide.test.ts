// 利用者の画面に出す「使い方」(scripts/mcp-guide.ts) の試験。
import { describe, expect, it } from "vitest";
import { DERIVED_MAX, buildGuide, deriveGuide, firstSentence, generalPrompt, wishOf } from "../../scripts/mcp-guide.ts";

const skill = (id: string, description: string, userInvocable = true) => ({ id, description, userInvocable });

describe("wishOf: skill の説明から「したいこと」を取り出す", () => {
  it.each([
    ["新しい skill を作りたいとき、直したいときに使う。", "新しい skill を作りたい"],
    ["Skill名を変更するとき、参照を確かめるときに使う。", "Skill名を変更したい"],
    ["ナレッジを同期する。差分を検知したいとき、分類したいときに使う。", "差分を検知したい"],
    ["  前後に空白があっても読みたいときに使う。 ", "前後に空白があっても読みたい"],
  ])("%s → %s", (description, wish) => {
    expect(wishOf(description)).toBe(wish);
  });

  it.each([
    ["「とき」が無い", "仕様書を章ごとにまとめる。"],
    ["「とき」で始まる", "ときどき使う。"],
    ["頼み方の文にならない終わり方", "トリアージが必要なとき、使う。"],
    ["短すぎる", "見たいとき、使う。"],
    ["長すぎる", `${"あ".repeat(80)}したいとき、使う。`],
  ])("%s なら null", (_, description) => {
    expect(wishOf(description)).toBeNull();
  });
});

describe("deriveGuide: contract に guide が無いとき", () => {
  it("run-* を先に名前の順で並べ、改善要望と利用者が呼べない skill を外し、最後に何ができるかを聞く例を足す", () => {
    const g = deriveGuide("sample", "見本のプラグイン。二文目は要約に入れない。", [
      skill("ref-notes", "メモを参照したいときに使う。"),
      skill("run-skill-feedback", "改善要望を登録したいときに使う。"),
      skill("run-b", "B を作りたいときに使う。"),
      skill("run-hidden", "裏で動かしたいときに使う。", false),
      skill("run-a", "A を作りたいときに使う。"),
    ]);
    expect(g).toStrictEqual({
      source: "derived",
      summary: "見本のプラグイン。",
      examples: [
        { prompt: "sample の run-a を使って、A を作りたい。", skill: "run-a" },
        { prompt: "sample の run-b を使って、B を作りたい。", skill: "run-b" },
        { prompt: "sample の ref-notes を使って、メモを参照したい。", skill: "ref-notes" },
        { prompt: generalPrompt("sample") },
      ],
    });
  });

  it(`skill を指す例は ${DERIVED_MAX} 件までで、説明から作れない skill は飛ばす`, () => {
    const skills = [skill("run-0", "読めない説明。"), ...[1, 2, 3, 4, 5].map((i) => skill(`run-${i}`, `作業 ${i} をしたいときに使う。`))];
    const g = deriveGuide("p", "", skills);
    expect(g.examples.filter((e) => e.skill !== undefined).map((e) => e.skill)).toEqual(["run-1", "run-2", "run-3"]);
    expect(g.examples).toHaveLength(DERIVED_MAX + 1);
  });

  it("説明から 1 件も作れなくても、何ができるかを聞く例は残る", () => {
    expect(deriveGuide("p", "", [skill("run-x", "読めない説明。")]).examples).toStrictEqual([{ prompt: generalPrompt("p") }]);
  });
});

describe("buildGuide: contract に guide があるとき", () => {
  const skills = [skill("run-create", "作りたいときに使う。"), skill("run-hidden", "裏で使う。", false)];

  it("書いた例をそのまま使い、summary を書いていなければ説明の最初の文を使う", () => {
    const contract = { examples: [{ prompt: "新しく作って", skill: "run-create" }, { prompt: "何ができる?" }] };
    expect(buildGuide("p", "作るプラグイン。詳しくは後で。", skills, contract)).toStrictEqual({
      source: "contract",
      summary: "作るプラグイン。",
      examples: [{ prompt: "新しく作って", skill: "run-create" }, { prompt: "何ができる?" }],
    });
    expect(buildGuide("p", "説明", skills, { summary: "書いた要約", examples: [{ prompt: "a" }] }).summary).toBe("書いた要約");
  });

  it("例が無い skill や、利用者が呼べない skill を指していたら止める", () => {
    expect(() => buildGuide("p", "", skills, { examples: [{ prompt: "a", skill: "run-missing" }] })).toThrow(
      "p: mcp_distribution.guide.examples[0].skill の run-missing は、このプラグインの利用者が呼べる skill にありません",
    );
    expect(() => buildGuide("p", "", skills, { examples: [{ prompt: "a" }, { prompt: "b", skill: "run-hidden" }] })).toThrow(
      "examples[1].skill の run-hidden",
    );
  });
});

describe("firstSentence", () => {
  it("最初の「。」まで。無ければ全体", () => {
    expect(firstSentence(" 一文目。二文目。")).toBe("一文目。");
    expect(firstSentence("句点の無い説明")).toBe("句点の無い説明");
  });
});
