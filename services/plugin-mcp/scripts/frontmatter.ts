// .md の頭書き (先頭の --- の間の YAML) を読む規則の正本。build-bundles が SKILL.md・agents・commands に使う。
//
// - 頭書きが無い・空 (注釈だけ) なら {} と読む。
// - YAML として読めない・「key: 値」の形でない頭書きは throw する。黙って {} にすると、
//   user-invocable: false の skill が呼べる skill として目録に載り、description が空のまま出る。
// - SKILL.md の user-invocable は bool だけを受ける (skillHead)。綴りの違うキー (user_invocable など) と、
//   bool でない値 (引用符で囲んだ "false"・no・空) は throw する (false のつもりの値を、黙って true と読まない)。
// 例の表は scripts/mcp-route-cases.json の frontmatter。test/scripts/frontmatter.test.ts と
// plugins/harness-creator/tests/test_validate_mcp_route.py の両方が回す (Python の写しは validate-mcp-route.py)。
import { parse as parseYaml } from "yaml";
import { McpRouteError } from "./mcp-route.ts";

/** 頭書き (先頭の --- から次の --- まで)。 */
export const FRONTMATTER_RE = /^---\r?\n([\s\S]*?)\r?\n---/;
/** SKILL.md で、false なら利用者に呼ばせない (prompt に出さない) キー。 */
export const USER_INVOCABLE_KEY = "user-invocable";

const READ_HINT = "値に「: 」や記号 (` @ % - など) を含むなら、値を引用符で囲んでください";

/** 頭書きの最上位のキーと値。頭書きが無い・空なら {}。読めなければ throw する (where は文の頭に出す場所)。 */
export function readFrontmatter(text: string, where: string): Record<string, unknown> {
  const m = FRONTMATTER_RE.exec(text);
  if (!m) return {};
  let v: unknown;
  try {
    v = parseYaml(m[1]!, { uniqueKeys: false });
  } catch (e) {
    const detail = (e instanceof Error ? e.message : String(e)).split("\n")[0];
    throw new McpRouteError(`${where}: 頭書き (先頭の --- の間) を YAML として読めません。${READ_HINT} (yaml: ${detail})`);
  }
  if (v === null || v === undefined) return {};
  if (typeof v !== "object" || Array.isArray(v)) {
    throw new McpRouteError(`${where}: 頭書き (先頭の --- の間) は「key: 値」の行で書いてください`);
  }
  return v as Record<string, unknown>;
}

/** キーの綴りの違いを見分けるための形 (小文字にし、-・_・空白を除く)。 */
const squash = (key: string) => key.toLowerCase().replace(/[-_\s]/g, "");

export interface SkillHead {
  /** 頭書きの name (文字列でなければ skill の id)。 */
  name: string;
  /** 頭書きの description (文字列でなければ "")。両端の空白は落とす。 */
  description: string;
  userInvocable: boolean;
}

/** SKILL.md の頭書きから、目録の skill の name・description・userInvocable を決める。 */
export function skillHead(fm: Record<string, unknown>, id: string, where: string): SkillHead {
  for (const key of Object.keys(fm)) {
    if (key !== USER_INVOCABLE_KEY && squash(key) === squash(USER_INVOCABLE_KEY)) {
      throw new McpRouteError(`${where}: 頭書きの ${key} は綴りが違います。${USER_INVOCABLE_KEY} と書いてください`);
    }
  }
  const flag = Object.hasOwn(fm, USER_INVOCABLE_KEY) ? fm[USER_INVOCABLE_KEY] : true;
  if (typeof flag !== "boolean") {
    throw new McpRouteError(
      `${where}: 頭書きの ${USER_INVOCABLE_KEY} は true か false にしてください (引用符で囲むと文字列になり、false と読みません)`,
    );
  }
  return {
    name: typeof fm.name === "string" ? fm.name : id,
    description: typeof fm.description === "string" ? fm.description.trim() : "",
    userInvocable: flag,
  };
}
