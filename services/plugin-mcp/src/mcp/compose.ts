// get_skill / get_reference / prompts / resources の応答本文を組み立てる (T06)。
// 予算 (budget.ts) は build-bundles と同じ数え方をし、最後に実物で確かめて超えたら削る (fail safe)。
import {
  type CatalogFile,
  type CatalogPlugin,
  type CatalogSkill,
  type ExcludedVia,
  type FileRef,
  ROUTE_TEXT,
} from "../catalog.ts";
import { RESPONSE_MAX_CHARS, RESPONSE_MAX_TOKENS, estimateTokens, pageText } from "./budget.ts";
import { forkLines, localNote, notEnforced, prepStep, runtimeDirExpr } from "./local.ts";
import { resolveRef } from "./resolve.ts";
import { clip } from "./text.ts";

export type LoadBundle = (key: string) => Promise<Record<string, string>>;

export type Composed = { ok: true; text: string } | { ok: false; message: string };

/** 見出しに入れる説明の上限 (日本語は 1 文字 1 token で数えるので短めにする)。 */
const DESCRIPTION_MAX = 160;
/** 未同梱の参照を案内する行の上限。 */
const OVERFLOW_LIST_MAX = 15;
/** 実行時の参照の見出し (1 件あたり 200 文字以内という build の見積りに合わせる)。 */
const HEADING_PATH_MAX = 150;
/** 見出しに入れる allowed-tools の上限。 */
const ALLOWED_TOOLS_MAX = 200;

function fits(text: string, extraTokens = 0, extraChars = 0): boolean {
  return text.length + extraChars <= RESPONSE_MAX_CHARS && estimateTokens(text) + extraTokens <= RESPONSE_MAX_TOKENS;
}

function refDisplay(plugin: CatalogPlugin, ref: FileRef): string {
  const [, name] = ref.bundle.split("/") as [string, string];
  const skill = plugin.skills.find((s) => s.bundle === ref.bundle);
  return skill ? `skills/${name}/${ref.path}` : ref.path;
}

function skillFile(skill: CatalogSkill): CatalogFile | undefined {
  return skill.files.find((f) => f.path === "SKILL.md");
}

export function findSkill(plugin: CatalogPlugin, id: string): CatalogSkill | undefined {
  return plugin.skills.find((s) => s.id === id);
}

export interface ComposeSkillOptions {
  page?: number | undefined;
  /** 呼び出し側が後ろに足す分 (prompts の依頼文など)。この分も予算に入れる。 */
  extraTokens?: number | undefined;
  extraChars?: number | undefined;
}

export interface SkillPage1Attempt {
  /** 同梱の参照を入れるか (外しても get_reference で読める)。 */
  inline: boolean;
  description: boolean;
  /** 手元の準備を短い形にするか。 */
  compact: boolean;
  overflowMax: number;
}

/**
 * 1 ページ目の組み立て方。予算に収まるまで順に試す。
 * 手元の準備・fork・allowed-tools の案内は落とさない (落とすと、本文どおりに動かない)。
 * 先に準備を短くし、それでも足りないときだけ、get_reference で読み直せる同梱の参照を外す。
 */
export const SKILL_PAGE1_ATTEMPTS: readonly SkillPage1Attempt[] = [
  { inline: true, description: true, compact: false, overflowMax: OVERFLOW_LIST_MAX },
  { inline: true, description: true, compact: true, overflowMax: OVERFLOW_LIST_MAX },
  { inline: true, description: false, compact: true, overflowMax: OVERFLOW_LIST_MAX },
  { inline: false, description: true, compact: false, overflowMax: OVERFLOW_LIST_MAX },
  { inline: false, description: false, compact: true, overflowMax: 5 },
];

/**
 * get_skill の本文。1 ページ目は「見出し + SKILL.md + 同梱の参照 + 未同梱の参照の案内」。
 * 2 ページ目以降は SKILL.md のそのページだけ。
 */
export async function composeSkill(
  plugin: CatalogPlugin,
  skill: CatalogSkill,
  load: LoadBundle,
  opts: ComposeSkillOptions = {},
): Promise<Composed> {
  const page = opts.page ?? 1;
  const file = skillFile(skill);
  if (!file) return { ok: false, message: `skill「${skill.id}」に SKILL.md がありません。` };
  if (!Number.isInteger(page) || page < 1 || page > file.pages.length) {
    return { ok: false, message: `page は 1〜${file.pages.length} で指定してください。` };
  }
  const texts = await load(skill.bundle);
  const md = texts["SKILL.md"];
  if (md === undefined) return { ok: false, message: `skill「${skill.id}」の本文を読めませんでした。` };
  const body = pageText(md, file.pages, page);
  const total = file.pages.length;
  const nav =
    page < total
      ? `\n\n---\n（SKILL.md は全 ${total} ページです。続きは get_skill(skill="${skill.id}", page=${page + 1}) で読めます。）`
      : "";
  if (page > 1) {
    return { ok: true, text: `# ${skill.name}（SKILL.md ${page}/${total} ページ）\n\n${body}${nav}` };
  }

  const inlineTexts: { ref: FileRef; text: string }[] = [];
  for (const ref of skill.inline) {
    const t = ref.bundle === skill.bundle ? texts[ref.path] : (await load(ref.bundle))[ref.path];
    if (t !== undefined) inlineTexts.push({ ref, text: t });
  }
  const extraTokens = opts.extraTokens ?? 0;
  const extraChars = opts.extraChars ?? 0;

  for (const a of SKILL_PAGE1_ATTEMPTS) {
    const text = buildSkillPage1(plugin, skill, body, nav, a.inline ? inlineTexts : [], a);
    if (fits(text, extraTokens, extraChars)) return { ok: true, text };
  }
  return { ok: false, message: `skill「${skill.id}」の本文が応答の上限を超えました。get_reference で分けて読んでください。` };
}

/**
 * 1 ページ目: 名前 → 説明 → 手元の準備 (要る skill だけ) → 資料の読み方 → fork の案内 → allowed-tools の注記 → 本文。
 * 準備・subagent・「強制されない」の文は local.ts の正本 (get_agent・command と同じ文) を使う。
 */
function buildSkillPage1(
  plugin: CatalogPlugin,
  skill: CatalogSkill,
  body: string,
  nav: string,
  inlineTexts: { ref: FileRef; text: string }[],
  a: SkillPage1Attempt,
): string {
  const runtime = skill.needsRuntime ? plugin.runtime : null;
  const parts: string[] = [];
  parts.push(`# ${skill.name}（${plugin.name} / skill: ${skill.id}）`);
  if (a.description && skill.description) parts.push(`\n${clip(skill.description, DESCRIPTION_MAX)}`);
  if (runtime) parts.push(`\n\n${prepStep(plugin, runtime, { compact: a.compact, skill: skill.id })}\n`);
  const notes = [
    `この skill の資料は MCP から読みます。本文中のファイル参照は get_reference(skill="${skill.id}", path="…") で開いてください。` +
      localNote(plugin, { prep: runtime !== null }),
    ...forkLines(plugin, skill, runtime !== null),
  ];
  if (skill.allowedTools) {
    notes.push(notEnforced(`frontmatter の allowed-tools (${clip(skill.allowedTools, ALLOWED_TOOLS_MAX)})`));
  }
  parts.push(`\n${notes.map((n) => `> ${n}`).join("\n")}`);
  parts.push(`\n---\n\n${body}${nav}`);
  const inlined = new Set(inlineTexts.map((x) => `${x.ref.bundle}\u0000${x.ref.path}`));
  for (const { ref, text } of inlineTexts) {
    parts.push(`\n\n---\n## 参照: ${clip(refDisplay(plugin, ref), HEADING_PATH_MAX)}\n\n${text}`);
  }
  const rest = [...skill.inline, ...skill.overflow].filter((r) => !inlined.has(`${r.bundle}\u0000${r.path}`));
  if (rest.length > 0) {
    const lines = rest
      .slice(0, a.overflowMax)
      .map((r) => `- get_reference(path="${clip(refDisplay(plugin, r), HEADING_PATH_MAX)}")`);
    if (rest.length > a.overflowMax) lines.push(`- ほか ${rest.length - a.overflowMax} 件`);
    parts.push(`\n\n---\n## 先に読む参照（大きいので同梱していません）\n\n${lines.join("\n")}`);
  }
  return parts.join("");
}

export interface ComposeRefOptions {
  page?: number | undefined;
}

const SKILL_DIR_HINT =
  "\n${CLAUDE_SKILL_DIR} は、その skill の dir です。書いてあった skill の id を skill=\"<id>\" で渡してください。";

/** get_reference と resources/read の本文。 */
export async function composeReference(
  plugin: CatalogPlugin,
  skill: CatalogSkill | undefined,
  rawPath: string,
  load: LoadBundle,
  opts: ComposeRefOptions = {},
): Promise<Composed> {
  const r = resolveRef(plugin, skill, rawPath);
  if (!r.ok) {
    const undelivered = undeliveredNote(plugin, rawPath, r.tried);
    if (undelivered) return { ok: false, message: undelivered };
    const hint =
      r.candidates.length > 0
        ? `\n近い名前のファイル:\n${r.candidates.map((c) => `- ${c}`).join("\n")}`
        : "\nプラグインの根からの相対 (例: skills/<skill>/references/x.md) で指定してください。";
    const needsSkill = r.needsSkill ? SKILL_DIR_HINT : "";
    return { ok: false, message: `「${clip(rawPath, 200)}」は見つかりませんでした。${needsSkill}${hint}` };
  }
  const { ref } = r;
  const page = opts.page ?? 1;
  const total = ref.file.pages.length;
  if (!Number.isInteger(page) || page < 1 || page > total) {
    return { ok: false, message: `page は 1〜${total} で指定してください (${ref.display})。` };
  }
  const text = (await load(ref.bundle))[ref.file.path];
  if (text === undefined) return { ok: false, message: `「${ref.display}」を読めませんでした。` };
  const body = pageText(text, ref.file.pages, page);
  const head = total > 1 ? `# ${ref.display}（${page}/${total} ページ）\n\n` : `# ${ref.display}\n\n`;
  const nav =
    page < total ? `\n\n---\n（続きは get_reference(path="${ref.display}", page=${page + 1}) で読めます。）` : "";
  return { ok: true, text: `${head}${body}${nav}` };
}

/**
 * 見つからなかった path が、MCP の本文に入れていないもの (TS に移した script・excluded) なら、
 * そのことと次にすることを返す。打ち間違いと「本文では配っていない」を区別できるようにする (F-0320)。
 * 届け方の句の正本は catalog.ts の ROUTE_TEXT。
 */
function undeliveredNote(plugin: CatalogPlugin, rawPath: string, tried: readonly string[]): string | null {
  const shown = clip(rawPath, 200);
  for (const t of tried) {
    const ported = plugin.scripts.find((s) => s.source === t);
    if (ported) {
      return `「${shown}」(${t}) は MCP の本文に入れていない script です。run_script(script="${ported.id}") で動かします (pack は要りません)。`;
    }
  }
  for (const t of tried) {
    const e = plugin.excluded.find((x) => x.path === t || (x.path.endsWith("/") && t.startsWith(x.path)));
    if (!e) continue;
    return [
      `「${shown}」(${t}) は MCP の本文に入れていません。`,
      `- 種類: ${e.kind}`,
      `- 届け方: ${ROUTE_TEXT[e.via]}`,
      `- 理由: ${clip(e.reason, 200)}`,
      `次に: ${nextForExcluded(plugin, e.via, t)}`,
    ].join("\n");
  }
  return null;
}

function nextForExcluded(plugin: CatalogPlugin, via: ExcludedVia, path: string): string {
  switch (via) {
    case "pack":
      if (!plugin.runtime) return "このプラグインは手元の pack を配っていません。要るなら、プラグインの管理者に頼みます。";
      return `prepare_runtime (get_skill の「0. 手元の準備」) で用意した pack の "$DIR/${path}" にあります (DIR=${runtimeDirExpr(plugin, plugin.runtime)})。script なら、動かす前に export の行も流します。`;
    case "agent": {
      const agent = plugin.agents.find((a) => a.path === path);
      return agent ? `get_agent(name="${agent.name}") で定義を読みます。` : 'get_agent(name="<name>") で定義を読みます。';
    }
    case "prompt": {
      const stem = (path.split("/").pop() ?? "").replace(/\.md$/, "");
      const cmd = plugin.commands.find((c) => c.name === stem);
      return cmd
        ? `get_command(name="${cmd.name}") で本文を読みます (/ の一覧の prompt としても呼べます)。`
        : 'get_command(name="<name>") か、/ の一覧の prompt で呼びます。';
    }
    case "none":
      return "この MCP では届けていません。要るなら、プラグインの管理者に頼みます。";
  }
}
