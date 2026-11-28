// 利用者の画面に出す「使い方」(頼み方の例) を、目録の 1 プラグインぶん組み立てる (pure。node の import を持たない)。
//
// - package-contract.json の mcp_distribution.guide に書いてあれば、それを使う (source: "contract")。
//   例が指す skill は、このプラグインの利用者が呼べる skill (userInvocable) でなければ throw する。
// - 書いていなければ、skill の説明 (「〜したいとき、…に使う。」) から作る (source: "derived")。
//   書いた人の言葉ではないので、画面では「skill の説明から作った例」と分かるように出す。
//
// 例の skill は、MCP の prompt 名 (src/mcp/server.ts の promptSkills と同じ userInvocable な skill の id) と同じ。

import type { CatalogGuide } from "../src/catalog.ts";
import type { McpGuide } from "./mcp-route.ts";

export type { CatalogGuide };

export interface GuideSkill {
  id: string;
  description: string;
  userInvocable: boolean;
}

/** 説明から例を作るときに、skill を指す例をいくつまで並べるか (最後に、何ができるかを聞く例を 1 件足す)。 */
export const DERIVED_MAX = 3;
/** ほぼ全プラグインにある改善要望の skill。どのプラグインでも同じ例になるので、作る例からは外す。 */
const COMMON_SKILLS = new Set(["run-skill-feedback"]);
/** 説明から取り出した節がこれより長いと、頼み方として読みにくいので使わない。 */
const CLAUSE_MAX = 80;

/** 最初の文 (最初の「。」まで)。「。」が無ければ全体。 */
export function firstSentence(text: string): string {
  const t = text.trim();
  const i = t.indexOf("。");
  return i < 0 ? t : t.slice(0, i + 1);
}

/**
 * skill の説明から「したいこと」の節を取り出す。取り出せなければ null。
 * 「Xしたいとき、Yしたいときに使う。」なら「Xしたい」。「〜する。Xしたいとき」なら最後の文の「Xしたい」。
 * 「〜するとき」は「〜したい」に直す。それ以外の終わり方 (「〜な」など) は頼み方の文にならないので null。
 */
export function wishOf(description: string): string | null {
  const d = description.trim();
  const i = d.indexOf("とき");
  if (i <= 0) return null;
  let clause = d.slice(0, i).trim();
  const last = clause.lastIndexOf("。");
  if (last >= 0) clause = clause.slice(last + 1).trim();
  if (clause.endsWith("する")) clause = `${clause.slice(0, -2)}したい`;
  if (!clause.endsWith("たい")) return null;
  const length = [...clause].length;
  return length >= 4 && length <= CLAUSE_MAX ? clause : null;
}

/** 説明から作る例の並び: run-* を先に、名前の順。改善要望の skill と、利用者が呼べない skill は外す。 */
function candidates(skills: GuideSkill[]): GuideSkill[] {
  const rank = (s: GuideSkill) => (s.id.startsWith("run-") ? 0 : 1);
  return skills
    .filter((s) => s.userInvocable && !COMMON_SKILLS.has(s.id))
    .sort((a, b) => rank(a) - rank(b) || a.id.localeCompare(b.id));
}

export function deriveGuide(slug: string, description: string, skills: GuideSkill[]): CatalogGuide {
  const examples: CatalogGuide["examples"] = [];
  for (const s of candidates(skills)) {
    const wish = wishOf(s.description);
    if (wish === null) continue;
    examples.push({ prompt: `${slug} の ${s.id} を使って、${wish}。`, skill: s.id });
    if (examples.length === DERIVED_MAX) break;
  }
  // どのプラグインでも通じる聞き方を最後に置く (説明から 1 件も作れないプラグインでも、例が空にならない)。
  examples.push({ prompt: generalPrompt(slug) });
  return { source: "derived", summary: firstSentence(description), examples };
}

/** skill を指さずに、何ができるかを聞く頼み方。MCP の instructions と prompt の一覧から、AI が答えられる。 */
export function generalPrompt(slug: string): string {
  return `${slug} でできることを一覧にして、いまの作業に合うものを教えて。`;
}

/** contract の guide (無ければ undefined) と skill の一覧から、目録に載せる guide を決める。 */
export function buildGuide(
  slug: string,
  description: string,
  skills: GuideSkill[],
  contract: McpGuide | undefined,
): CatalogGuide {
  if (contract === undefined) return deriveGuide(slug, description, skills);
  const invocable = new Set(skills.filter((s) => s.userInvocable).map((s) => s.id));
  contract.examples.forEach((e, i) => {
    if (e.skill !== undefined && !invocable.has(e.skill)) {
      throw new Error(
        `${slug}: mcp_distribution.guide.examples[${i}].skill の ${e.skill} は、このプラグインの利用者が呼べる skill にありません (skills/<id>/ のフォルダ名を書き、user-invocable: false の skill は指さない)`,
      );
    }
  });
  return {
    source: "contract",
    summary: contract.summary ?? firstSentence(description),
    examples: contract.examples.map((e) => ({ ...e })),
  };
}
