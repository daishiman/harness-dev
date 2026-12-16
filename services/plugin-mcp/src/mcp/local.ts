// 手元で動かす部品の応答を組み立てる: slash command の本文 (prompt と get_command)・subagent の定義 (get_agent)・
// runtime pack (prepare_runtime)、と、それらと get_skill の頭に付ける「手元の準備」。
//
// MCP は資料を返すだけで、利用者の手元のファイルや shell には触れない。そこで
// - command は本文を返し、利用者の Claude / Codex がその手順を実行する
// - subagent は定義を返し、利用者の client が自分の subagent に渡して動かす (手元に入れれば名前で呼べる)
// - hook・subagent・Worker に移植していない script は runtime pack (tar.gz) にまとめ、手元に展開して入れる手順を返す
// という形で、プラグインの部品を MCP の経路でも動かす。強制できないこと (allowed-tools・tools・model) は案内に書く。
//
// 手元の準備の文の正本は prep-text.ts (PREP_TEXT。画面の手順も同じ文を読む)。組み立てはこのファイル
// (prepLead・prepStep・composeRuntime)。instructions (server.ts) と get_skill の見出し (compose.ts) は、ここの関数を呼ぶ
// (別の散文を書かない)。手元で動く runtime/runtime.py の status・print の出力と、言っていることを揃える (命令の名前・exit の意味・書き先)。
import type { CatalogAgent, CatalogCommand, CatalogPlugin, CatalogRuntime, CatalogSkill } from "../catalog.ts";
import { AGENTS_BUNDLE, COMMANDS_BUNDLE, bundleKey } from "../catalog.ts";
import { RESPONSE_MAX_CHARS, RESPONSE_MAX_TOKENS, commandArgumentsLimit, estimateTokens, pageText } from "./budget.ts";
import type { Composed, LoadBundle } from "./compose.ts";
import { PREP_TEXT, RUNTIME_BASE_NEEDS } from "./prep-text.ts";
import { clip, clipChars, shQuote } from "./text.ts";

// local-parts.test などが local.ts から読んでいた名前。正本は text.ts と prep-text.ts。
export { PREP_TEXT, clipChars, shQuote };

const DESCRIPTION_MAX = 200;
/** 案内に並べる名前の一覧の上限 (文字)。 */
const NAMES_MAX = 600;
const ARGUMENTS_TOKEN = "$ARGUMENTS";
const RUNTIME_PY = '"$DIR/_plugin-mcp/runtime.py"';
const CLIENT_LINE = "CLIENT=claude  # Codex なら CLIENT=codex";

function fits(text: string): boolean {
  return text.length <= RESPONSE_MAX_CHARS && estimateTokens(text) <= RESPONSE_MAX_TOKENS;
}

export function nameList(names: readonly string[]): string {
  return clip(names.join(", "), NAMES_MAX);
}

// ---- 手元の準備 (文の正本) ----

/** 手元の準備の段 (prepStep) の sh が、pack がまだ無いときに出す 1 行。案内の文もこの文字列で指す。 */
const PREP_MISSING = "未準備: prepare_runtime を呼びます";

/** runtime.py の codex の agent の名前と同じ規則 (TOML の name は - を _ にする)。 */
export function codexAgentName(name: string): string {
  return name.replace(/-/g, "_");
}

/** script を呼ぶ前に流す export の行。skill の本文から呼ぶときは CLAUDE_SKILL_DIR も入れる (その SKILL.md の dir)。 */
export function envExport(skill?: string): string {
  const skillDir = skill ? ` CLAUDE_SKILL_DIR="$DIR/skills/${skill}"` : "";
  return `export CLAUDE_PLUGIN_ROOT="$DIR" PLUGIN_ROOT="$DIR"${skillDir}`;
}

/** pack が運ぶ部品の句 (instructions の先頭と prepare_runtime の見出しに出す)。 */
function packParts(plugin: CatalogPlugin, runtime: CatalogRuntime): string {
  const parts = ["script"];
  if (plugin.hooks.length > 0) parts.push("hook");
  if (plugin.agents.length > 0) parts.push("subagent");
  if (runtime.setup.length > 0) parts.push("依存");
  return parts.join("・");
}

/**
 * instructions の先頭に置く文 (「使い始めに 1 回準備する」)。pack の無いプラグインでは空。
 * hook は event で動き本文からは呼ばれないので、hook を持つプラグインでは skill を使わない作業でも準備する。
 */
export function prepLead(plugin: CatalogPlugin): string {
  const runtime = plugin.runtime;
  if (!runtime) return "";
  const hooks =
    plugin.hooks.length > 0
      ? "hook は event で自動で動くので、skill を使わない作業でも、始める前に prepare_runtime を呼んで準備します。"
      : "";
  return (
    `使い始めに 1 回準備する: このプラグインは手元で動かす部品 (${packParts(plugin, runtime)}) を持ちます。` +
    "応答 (get_skill など) の先頭に「0. 手元の準備」があれば、この会話で 1 回だけ流してから本文へ進みます (何度流しても同じ結果です)。" +
    hooks +
    PREP_TEXT.consent
  );
}

export interface PrepOptions {
  /** 予算が足りないときの短い形 (箇条を 1 つにまとめる)。 */
  compact?: boolean | undefined;
  /** skill の本文から呼ぶときの skill の id (CLAUDE_SKILL_DIR に入れる)。 */
  skill?: string | undefined;
}

/**
 * get_skill・get_agent・command の頭に付ける「0. 手元の準備」。何度流しても同じ結果になる (済んでいれば status を見るだけ)。
 * tools/call には client の名前が来ない (stateless) ので、Claude Code と Codex の両方の流し方を書く。
 */
export function prepStep(plugin: CatalogPlugin, runtime: CatalogRuntime, opts: PrepOptions = {}): string {
  const sh = [
    `DIR=${runtimeDirExpr(plugin, runtime)}`,
    CLIENT_LINE,
    `if [ -f "$DIR/.ok" ]; then python3 ${RUNTIME_PY} status --client "$CLIENT"; else echo "${PREP_MISSING}"; fi`,
  ].join("\n");
  const exportLine = `\`${envExport(opts.skill)}\``;
  const bullets = opts.compact
    ? [
        `「準備済みです」以外なら、prepare_runtime を呼ぶか出た行の → のとおりに入れます (print の中身を利用者に見せ、同意を得てから)。script の前には毎回 DIR= の行と ${exportLine} を流します。`,
      ]
    : [
        `「準備済みです」なら本文へ進みます。「${PREP_MISSING}」なら prepare_runtime を呼んで手順どおりに用意し、この段をもう一度流します。`,
        `「未準備の項目があります」なら、出た行の → のとおりに入れます。${PREP_TEXT.consent}`,
        `${PREP_TEXT.envReset} (上の DIR= の行と ${exportLine})`,
      ];
  return [
    "## 0. 手元の準備 (この会話で 1 回。済んでいれば何もしません)",
    "",
    "```sh",
    sh,
    "```",
    "",
    ...bullets.map((b) => `- ${b}`),
  ].join("\n");
}

/** frontmatter の指定のうち、MCP からは強制できないものの注記。skill・command・subagent で同じ文を使う。 */
export function notEnforced(what: string, then = "使う道具はこの範囲に絞ります。"): string {
  return `${what} は MCP からは強制されません。${then}`;
}

/**
 * subagent に渡して動かす手順 (Claude Code と Codex の 2 行)。get_agent と、context: fork の skill の見出しが使う。
 * agentName: プラグインの subagent の名前か、client の組み込みの種類 (general-purpose など)。空なら general-purpose。
 * payload: subagent の prompt に入れるもの (空なら今回の依頼・入力だけ)。
 */
export function subagentSteps(plugin: CatalogPlugin, agentName: string, payload: string, inGetAgent = false): string[] {
  const what = payload ? `${payload}と今回の依頼・入力` : "今回の依頼・入力";
  const agent = agentName ? lookupAgent(plugin, agentName) : undefined;
  if (!agent) {
    const type = agentName || "general-purpose";
    return [
      `Claude Code: Agent (Task) tool で subagent_type に "${type}" を選び、prompt に${what}を書きます。`,
      `Codex: subagent を起こし、${what}を渡します。`,
    ];
  }
  const def = inGetAgent ? "下の定義の本文 (frontmatter の後ろ)" : `get_agent(name="${agent.name}") の定義の本文`;
  if (!plugin.runtime) {
    return [
      `Claude Code: Agent (Task) tool で subagent_type に "general-purpose" を選び、prompt の先頭に${def}を置いて、続けて${what}を書きます。`,
      `Codex: subagent を起こし、${def}を先頭に置いて${what}を渡します。`,
    ];
  }
  return [
    `Claude Code: 手元の準備で subagent を入れてあれば、Agent (Task) tool の subagent_type に "${agent.name}" を指定し、prompt に${what}を書きます。` +
      `入れていなければ subagent_type に "general-purpose" を選び、prompt の先頭に${def}を置いて、続けて${what}を書きます。`,
    `Codex: 手元の準備で入れてあれば custom agent「${codexAgentName(agent.name)}」に${what}を渡して委ねます。` +
      `入れていなければ subagent を起こし、${def}を先頭に置いて同じものを渡します。`,
  ];
}

/** context: fork の skill の見出しの行 (fork でなければ空)。prep: 見出しに「0. 手元の準備」を付けたか。 */
export function forkLines(plugin: CatalogPlugin, skill: CatalogSkill, prep: boolean): string[] {
  if (skill.context !== "fork") return [];
  const lines = [
    "この skill は context: fork です。本文 (--- の後ろ) を別の subagent に渡し、呼び出した会話とは別の context で動かします。",
    ...subagentSteps(plugin, skill.agent, "この skill の本文 (--- の後ろ)"),
  ];
  if (prep) lines.push("手元の準備は呼び出す側で済ませ、subagent の prompt には 0. の DIR= の行と export の行も添えます。");
  return lines;
}

/** 移植した script の行 (F-0312: 手元の pack より run_script を先に使う)。 */
function portedScriptLines(plugin: CatalogPlugin): string[] {
  return plugin.scripts.map((s) => `${s.source} は run_script(script="${s.id}") で動かします (pack は要りません)。`);
}

/**
 * get_skill の見出しに添える、手元の部品の案内 (1 行)。
 * プラグインが何を持っているかで文を変える (持っていない tool を案内しない)。
 * prep: 見出しに「0. 手元の準備」を付けたか (付けたなら、pack の dir への読み替えはそちらが言う)。
 */
export function localNote(plugin: CatalogPlugin, opts: { prep?: boolean } = {}): string {
  const parts: string[] = [];
  if (plugin.agents.length > 0) parts.push('subagent は get_agent(name="…") で定義を読みます。');
  parts.push(...portedScriptLines(plugin));
  if (plugin.runtime) {
    if (!opts.prep) {
      parts.push(
        "本文の ${CLAUDE_PLUGIN_ROOT}・${CLAUDE_SKILL_DIR} の下の script は、prepare_runtime で手元に用意した dir に読み替えて動かします。",
      );
    }
  } else if (plugin.localRuntime.mode === "off") {
    parts.push(`手元の script・hook は配っていません (${clip(plugin.localRuntime.reason, 120)})。`);
  }
  return parts.join("");
}

// ---- slash command (prompt と get_command) ----

/** $ARGUMENTS の数。本文は build で frontmatter を外してある。 */
export function argumentSlots(body: string): number {
  return body.split(ARGUMENTS_TOKEN).length - 1;
}

/** name か "/name" か "<plugin>:name" で command を探す (Claude Code の / の一覧はプラグイン名を前に付ける)。 */
export function lookupCommand(plugin: CatalogPlugin, raw: string): CatalogCommand | undefined {
  const name = raw.trim().replace(/^\//, "");
  const bare = name.startsWith(`${plugin.slug}:`) ? name.slice(plugin.slug.length + 1) : name;
  return plugin.commands.find((c) => c.name === bare);
}

export function unknownCommand(plugin: CatalogPlugin, raw: string): string {
  return (
    `command「${clip(raw, 100)}」はこのプラグインにありません。\n` +
    `使える command: ${plugin.commands.map((c) => c.name).join(", ")}\n` +
    'どれかを選んで get_command(name="<name>") を呼んでください。'
  );
}

/** command の本文。prompts/get と get_command が同じものを返す。 */
export async function composeCommand(
  plugin: CatalogPlugin,
  cmd: CatalogCommand,
  load: LoadBundle,
  rawArgs: string | undefined,
): Promise<Composed> {
  const body = (await load(bundleKey(plugin.slug, COMMANDS_BUNDLE)))[cmd.file.path];
  if (body === undefined) return { ok: false, message: `command「${cmd.name}」の本文を読めませんでした。` };
  const slots = argumentSlots(body);
  const given = (rawArgs ?? "").trim();
  const { text: arg, clipped } = clipChars(given, commandArgumentsLimit(slots));
  const runtime = cmd.needsRuntime ? plugin.runtime : null;

  const intro = `これは ${plugin.name} の slash command「/${cmd.name}」の本文です。下の手順を実行してください。`;
  const notes: string[] = [
    '本文が skill (Skill(…) や skill の名前) を使うときは get_skill(skill="<id>") で本文を読みます。' +
      '別の slash command を使うときは get_command(name="<name>") で本文を読みます。',
  ];
  if (plugin.agents.length > 0) notes.push('subagent (Task・Agent) を使うときは get_agent(name="<name>") で定義を読みます。');
  notes.push(...portedScriptLines(plugin));
  if (plugin.runtime && !runtime) {
    notes.push(
      "本文の ${CLAUDE_PLUGIN_ROOT}・$CLAUDE_PLUGIN_ROOT の下の script は、prepare_runtime で手元に用意した dir に読み替えて動かします。",
    );
  }
  if (cmd.allowedTools) notes.push(notEnforced(`frontmatter の allowed-tools (${clip(cmd.allowedTools, 200)})`));
  // 引数の案内は、本文が引数を使う ($ARGUMENTS がある) か、引数が来たか、形 (argument-hint) が書いてあるときだけ出す。
  if (given !== "") {
    notes.push("空白を含む引数は 1 語目だけが届くことがあります。足りないと思えば、利用者に続きを尋ねてください。");
    if (clipped) notes.push(`引数が長いので、先頭の ${arg.length} 字で切りました。`);
  } else if (slots > 0 || cmd.argumentHint) {
    const hint = cmd.argumentHint ? ` (形: ${clip(cmd.argumentHint, 200)})` : "";
    notes.push(`引数はありません${hint}。本文が引数を求めるときは、利用者に尋ねてください。`);
  }
  // replaceAll の置き換え文字列は $& などを特別扱いするので、split と join で文字どおりに入れる。
  // $ARGUMENTS が無い本文には、Claude Code と同じく末尾に「ARGUMENTS: <引数>」を足す (引数が来たときだけ)。
  const expanded = slots > 0 ? body.split(ARGUMENTS_TOKEN).join(arg) : arg === "" ? body : `${body.replace(/\s+$/, "")}\n\nARGUMENTS: ${arg}`;
  const quote = (lines: string[]) => lines.map((n) => `> ${n}`).join("\n");
  // 予算に収まるまで、手元の準備を短い形にする。
  for (const compact of [false, true]) {
    const prep = runtime ? `\n\n${prepStep(plugin, runtime, { compact })}` : "";
    const text = `> ${intro}${prep}\n\n${quote(notes)}\n\n---\n\n${expanded}`;
    if (fits(text)) return { ok: true, text };
  }
  return { ok: false, message: `command「${cmd.name}」の本文が応答の上限を超えました。` };
}

export function commandDescription(cmd: CatalogCommand): string {
  const hint = cmd.argumentHint ? ` 引数: ${cmd.argumentHint}` : "";
  return clip(`${cmd.description}${hint}`, 300);
}

// ---- subagent (get_agent) ----

/** name か "<plugin>:<name>" で subagent を探す (Claude Code の一覧はプラグイン名を前に付ける)。 */
export function lookupAgent(plugin: CatalogPlugin, raw: string): CatalogAgent | undefined {
  const name = raw.trim();
  const bare = name.startsWith(`${plugin.slug}:`) ? name.slice(plugin.slug.length + 1) : name;
  return plugin.agents.find((a) => a.name === bare);
}

export async function composeAgent(
  plugin: CatalogPlugin,
  agent: CatalogAgent,
  load: LoadBundle,
  page = 1,
): Promise<Composed> {
  const total = agent.file.pages.length;
  if (!Number.isInteger(page) || page < 1 || page > total) {
    return { ok: false, message: `page は 1〜${total} で指定してください。` };
  }
  const full = (await load(bundleKey(plugin.slug, AGENTS_BUNDLE)))[agent.file.path];
  if (full === undefined) return { ok: false, message: `subagent「${agent.name}」の定義を読めませんでした。` };
  const body = pageText(full, agent.file.pages, page);
  const nav =
    page < total
      ? `\n\n---\n（定義は全 ${total} ページです。続きは get_agent(name="${agent.name}", page=${page + 1}) で読めます。）`
      : "";
  if (page > 1) return { ok: true, text: `# subagent: ${agent.name}（${page}/${total} ページ）\n\n${body}${nav}` };

  const runtime = agent.needsRuntime ? plugin.runtime : null;
  const guide = [
    "この定義を、手元の client の subagent に渡して動かします (呼び出した会話とは別の context で動きます)。",
    ...subagentSteps(plugin, agent.name, "", true),
    notEnforced(
      `定義の tools (${agent.tools || "指定なし"})・model (${agent.model || "指定なし"})`,
      "subagent に渡す prompt で、使う道具をこの tools に絞るよう伝えます。",
    ),
    `定義の中の相対の参照は、元の定義 (${agent.path}) の dir から数えたプラグインの根からの path にして get_reference(path="…") で開きます。`,
  ];
  // 予算に収まるまで、説明 → 手元の準備の長さの順に削る。
  const attempts = [
    { description: true, compact: false },
    { description: false, compact: false },
    { description: false, compact: true },
  ];
  for (const a of attempts) {
    const head = [
      `# subagent: ${agent.name}（${plugin.name}）`,
      a.description && agent.description ? `\n${clip(agent.description, DESCRIPTION_MAX)}` : "",
      runtime ? `\n\n${prepStep(plugin, runtime, { compact: a.compact, skill: agent.skill })}\n` : "",
      `\n${guide.map((g) => `> ${g}`).join("\n")}`,
      "\n\n---\n\n",
    ].join("");
    const text = `${head}${body}${nav}`;
    if (fits(text)) return { ok: true, text };
  }
  return { ok: false, message: `subagent「${agent.name}」の定義が応答の上限を超えました。` };
}

export function unknownAgent(plugin: CatalogPlugin, raw: string): string {
  return (
    `subagent「${clip(raw, 100)}」はこのプラグインにありません。\n` +
    `使える subagent: ${plugin.agents.map((a) => a.name).join(", ")}\n` +
    'どれかを選んで get_agent(name="<name>") を呼んでください。'
  );
}

// ---- runtime pack (prepare_runtime) ----

/** 手元の cache の dir 名に使う版 (path に使えない字は _ にする)。 */
function safeVersion(version: string): string {
  return version.replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 40) || "0";
}

/** pack の置き場の根 (sh の式。" で囲んで使う)。 */
const RUNTIME_CACHE_ROOT = "${XDG_CACHE_HOME:-$HOME/.cache}/plugin-mcp";

/** プラグインごとの dir。版ごとの dir (runtimeDirExpr) はこの下にでき、片付けではこの dir ごと消す。 */
export function runtimeSlugDirExpr(plugin: CatalogPlugin): string {
  return `"${RUNTIME_CACHE_ROOT}/${plugin.slug}"`;
}

/** 手元の dir。版と sha の先頭を名前に入れるので、版を上げると別の dir になる。 */
export function runtimeDirExpr(plugin: CatalogPlugin, runtime: CatalogRuntime): string {
  return `"${RUNTIME_CACHE_ROOT}/${plugin.slug}/${safeVersion(plugin.version)}-${runtime.sha256.slice(0, 12)}"`;
}

/**
 * 手元で要るコマンドの一覧。どのプラグインでも要るもの (RUNTIME_BASE_NEEDS) の後に、プラグインの needs が続く。
 * instructions (server.ts) と prepare_runtime の応答は、どちらもこの一覧を出す。
 */
export function needsList(runtime: CatalogRuntime): string {
  return [...RUNTIME_BASE_NEEDS, ...runtime.needs].join(", ");
}

function mib(bytes: number): string {
  return (bytes / 1024 / 1024).toFixed(2);
}

export interface RuntimeTicket {
  url: string;
  token: string;
  expiresAt: number;
}

/**
 * prepare_runtime の応答。取りに行く → 足りない項目を見る → (依存・hook・subagent を入れる) → script を動かす → 片付け。
 * sh の塊はどれも DIR= の行で始める (Bash の呼び出しをまたぐと変数が消えるので、塊ごとに単独で流せるようにする)。
 * download の token が入るのは最初の塊だけ。
 */
export function composeRuntime(plugin: CatalogPlugin, runtime: CatalogRuntime, ticket: RuntimeTicket): string {
  const dirLine = `DIR=${runtimeDirExpr(plugin, runtime)}`;
  const needs = needsList(runtime);
  const until = new Date(ticket.expiresAt).toISOString().replace(/\.\d{3}Z$/, "Z");
  const fetchSh = [
    dirLine,
    'if [ ! -f "$DIR/.ok" ]; then',
    '  TMP="$(mktemp)" || exit 1',
    `  if curl -fsSL -H ${shQuote(`Authorization: Bearer ${ticket.token}`)} -o "$TMP" ${shQuote(ticket.url)} &&`,
    `     [ "$( (sha256sum "$TMP" 2>/dev/null || shasum -a 256 "$TMP") | cut -d' ' -f1)" = ${shQuote(runtime.sha256)} ] &&`,
    '     mkdir -p "$DIR" && tar -xzf "$TMP" -C "$DIR"; then',
    '    touch "$DIR/.ok"; echo "用意しました: $DIR"',
    "  else",
    '    echo "用意できませんでした (期限切れなら prepare_runtime をもう一度呼びます)" >&2',
    "  fi",
    '  rm -f "$TMP"',
    "fi",
  ].join("\n");
  const block = (...sh: string[]) => ["```sh", dirLine, ...sh, "```"];

  let n = 0;
  const heading = (title: string) => `## ${++n}. ${title}`;
  const lines: string[] = [
    `# runtime pack: ${plugin.name} v${plugin.version}`,
    "",
    `このプラグインの手元で動かす部品 (${packParts(plugin, runtime)}) を、利用者の手元に用意します。${runtime.files} files・${mib(runtime.bytes)} MiB。要るもの: ${needs}。`,
    "",
    heading(`取りに行く (同じ版がもうあれば何もしません。download の URL は ${until} まで使えます)`),
    "",
    "```sh",
    fetchSh,
    "```",
    "",
    heading("足りない項目を見る"),
    "",
    ...block(CLIENT_LINE, `python3 ${RUNTIME_PY} status --client "$CLIENT"`),
    "",
    `「準備済みです」なら、script を動かす段へ進みます。足りない項目は、出た行の → か下の段のとおりに入れます。${PREP_TEXT.consent}`,
  ];

  if (runtime.setup.length > 0) {
    const steps = runtime.setup.map((s) => {
      const skipped = s.skippedScripts.length > 0 ? `。動かさない script: ${s.skippedScripts.join(", ")}` : "";
      return `- \`${s.run}\` (dir: ${s.cwd}・要るもの: ${s.needs}${skipped})`;
    });
    lines.push(
      "",
      heading(`依存を入れる (${runtime.setup.length} 件)`),
      "",
      PREP_TEXT.setupWhere,
      ...steps,
      PREP_TEXT.setupSkipped,
      "",
      ...block(
        `python3 ${RUNTIME_PY} setup print   # 入れる内容を見る (書き込まない)`,
        `python3 ${RUNTIME_PY} setup run     # 入れる (利用者の同意を得てから)`,
      ),
    );
  }

  if (plugin.hooks.length > 0) {
    const events = [...new Set(plugin.hooks.map((h) => h.event))].join(", ");
    const unreachable = plugin.codexUnreachable.length;
    const codex =
      unreachable > 0
        ? `${PREP_TEXT.codexHooks} Codex に無い event・tool・欄を使う hook ${unreachable} 件は、Codex では (一部または全部が) 動きません (print に出ます)。`
        : PREP_TEXT.codexHooks;
    lines.push(
      "",
      heading(`hook を入れる (${plugin.hooks.length} 件: ${events})`),
      "",
      `hook は利用者の client が event で自動で動かします。入れる前に print の内容を利用者に見せ、同意を得てからだけ install します。何度入れても同じ結果です。${PREP_TEXT.writeScope}`,
      `- ${PREP_TEXT.claudeHooks}`,
      `- ${codex}`,
      "",
      ...block(
        CLIENT_LINE,
        `python3 ${RUNTIME_PY} hooks print --client "$CLIENT"     # 入れる内容を見る (書き込まない)`,
        `python3 ${RUNTIME_PY} hooks install --client "$CLIENT"   # 入れる`,
      ),
    );
  }

  if (plugin.agents.length > 0) {
    lines.push(
      "",
      heading(`subagent を入れる (${plugin.agents.length} 件)`),
      "",
      `入れると、get_agent を呼ばずに名前で subagent を呼べます。入れる前に print の内容を利用者に見せ、同意を得てから install します。${PREP_TEXT.noOverwrite}${PREP_TEXT.writeScope}`,
      `- ${PREP_TEXT.claudeAgents}`,
      `- ${PREP_TEXT.codexAgents}`,
      "",
      ...block(
        CLIENT_LINE,
        `python3 ${RUNTIME_PY} agents print --client "$CLIENT"     # 入れる内容を見る (書き込まない)`,
        `python3 ${RUNTIME_PY} agents install --client "$CLIENT"   # 入れる`,
      ),
    );
  }

  lines.push(
    "",
    heading("script を動かす"),
    "",
    PREP_TEXT.envReset,
    "",
    ...block(
      envExport(),
      '# skill の本文から呼ぶときは、その skill の dir も: export CLAUDE_SKILL_DIR="$DIR/skills/<skill>"',
      '# 例: python3 "$CLAUDE_PLUGIN_ROOT/scripts/<script>.py" …',
    ),
    ...portedScriptLines(plugin).flatMap((l) => ["", l]),
  );

  // 片付け: Claude Code と Codex の両方の分を外してから、<slug> の dir ごと消す (前の版の dir も残さない)。
  // runtime.py は消す dir の中にあるので、外す命令を先に流す。1 つでも止まったら、外し直せるように pack は消さない。
  const uninstall: string[] = [];
  if (plugin.hooks.length > 0) uninstall.push(`  python3 ${RUNTIME_PY} hooks uninstall --client "$CLIENT" || OK=0`);
  if (plugin.agents.length > 0) uninstall.push(`  python3 ${RUNTIME_PY} agents uninstall --client "$CLIENT" || OK=0`);
  const remove = `rm -rf ${runtimeSlugDirExpr(plugin)}`;
  lines.push(
    "",
    "## 使わなくなったら",
    "",
    PREP_TEXT.cleanup.replace("<slug>", plugin.slug),
    "",
    ...block(
      ...(uninstall.length > 0
        ? [
            "OK=1",
            "for CLIENT in claude codex; do",
            ...uninstall,
            "done",
            `if [ "$OK" = 1 ]; then ${remove}; else echo "外せなかった項目があるので、pack は消していません (出た理由を直してから、もう一度流します)" >&2; fi`,
          ]
        : [remove]),
    ),
    "",
    `注意: ${PREP_TEXT.revoke}`,
  );
  return lines.join("\n");
}
