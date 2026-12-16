// package-contract.json の mcp_distribution を読む規則 (pure。node の import を持たない)。
//
// - 書いていなければ included と読む (既存の plugin は何も書かずに MCP の経路に載る)。
// - excluded は理由が要る。理由は G4 の一覧 (g4-excluded.md) に 1 行で載せる。
// - 形が崩れていたら throw する。黙って included にすると、外したつもりの plugin が配られる。
// - guide (任意) は、利用者の画面に出す「頼み方の例」。excluded には書けない (MCP に載らないので出す先が無い)。
//   例が指す skill が実在して利用者に呼べるかは、skill の一覧を持つ build-bundles が確かめる (ここは形だけ)。
// - local_runtime (任意) は、手元で動かす部品 (hook・手元の script) を runtime pack に入れて配るかどうか。
//   書いていなければ pack (配る)。off にするなら理由が要る (G4 の一覧と、利用者の画面に出す)。
//   excluded には書けない (MCP に載らないので、pack を渡す入口が無い)。
//
// package-contract の形は schema (plugins/harness-creator/skills/ref-pkg-contract/schemas/package-contract.schema.json)、
// 判定の規則はこの mcp-route.ts の実装、scripts/mcp-route-cases.json は TS と Python が共有する例の表、
// plugins/harness-creator/scripts/validate-mcp-route.py は同じ表に従う写し。経路の考え方の説明は
// plugins/harness-creator/skills/ref-pkg-contract/SKILL.md の「MCP の経路」が正本。
// 表の cases は test/scripts/mcp-route.test.ts と plugins/harness-creator/tests/test_validate_mcp_route.py の両方が回す。
//
// 後半は、目録を作るときの名前と hook の規則の正本 (build-bundles が使い、ほかの層は結果だけを読む):
// - 名前 (plugin の slug・skill の id・agent と command の名前): nameError。prompt 名の衝突: promptCollisions。
//   skills/<id>/agents/ に置ける agent でないファイル (Codex の skill metadata): isSkillAgentsMetadata。
// - hooks/hooks.json の正規化: normalizeHooks。Claude Code へ写す形: claudeHookSettings。
//   Codex へ写す形と、Codex で動かないもの: codexHookSettings (対応表は plugins/harness-creator/references/codex-hook-map.json)。
//   Codex が読む hook のファイル (.codex-plugin/plugin.json の hooks。書いていなければ hooks/hooks.json): codexHooksFile。
//   runtime pack の _plugin-mcp/manifest.json はこの結果を持ち、runtime.py は hooks.json を読み直さない。
// - 本文が手元の dir を使うか: usesLocalRoot。本文が指す path: extractPathRefs。
// 表 (mcp-route-cases.json の hooks・names・promptCollisions・codexHooks・codexHooksFile・hookEnv・localRoot と、runtime-tar.ts の
// 規則の pack) は test/scripts/mcp-route-rules.test.ts と plugins/harness-creator/tests/test_validate_mcp_route.py の両方が回す。
// pathRefs は build-bundles だけが数えるので mcp-route-rules.test.ts だけが回す (Python は表の形だけを見る)。
// names は test/runtime/test_runtime.py も回す (runtime.py の name_error)。どの試験がどの表を回すかの一覧は表の description。
// 規則の定数 (字数の上限・名前・hook のキーなど) は、build が build/bundles/route-rules.json に書き出す (scripts/route-rules.ts)。
// Python の写しは TS の字面を読まず、この JSON と照らす。
import {
  AGENTS_BUNDLE,
  COMMANDS_BUNDLE,
  PLUGIN_BUNDLE,
  type CatalogCodexUnreachable,
  type CatalogHook,
  type CatalogLocalRuntime,
  type CatalogRuntimeSetup,
  type GuideExample,
} from "../src/catalog.ts";

/** 利用者に見せる頼み方の例 (形の正本は catalog.ts の GuideExample)。skill を書くと、その skill の / コマンドも並べて出す。 */
export type McpGuideExample = GuideExample;

export interface McpGuide {
  /** このプラグインで何ができるかを 1 行で。 */
  summary?: string;
  examples: McpGuideExample[];
}

/**
 * 手元で動かす部品の配り方 (形の正本は catalog.ts の CatalogLocalRuntime)。pack は runtime pack (何を運ぶかは
 * catalog.ts の RUNTIME_PACK_TEXT) を、権限のある人にだけ MCP の prepare_runtime から渡す。off は配らない (理由が要る)。
 * 下の型の検査で、正本とずれたら tsc を止める。
 */
export type McpLocalRuntime = { mode: "pack" } | { mode: "off"; reason: string };
const SAME_LOCAL_RUNTIME: [McpLocalRuntime, CatalogLocalRuntime] extends [CatalogLocalRuntime, McpLocalRuntime] ? true : never = true;
void SAME_LOCAL_RUNTIME;

export type McpRoute =
  | { route: "included"; guide?: McpGuide; localRuntime?: McpLocalRuntime }
  | { route: "excluded"; reason: string };

export const REASON_MAX = 200;
export const SUMMARY_MAX = 200;
export const PROMPT_MAX = 300;
export const EXAMPLES_MAX = 6;
/** skill のフォルダ名。/mcp__<plugin>__<skill> にそのまま入る字だけ。 */
export const SKILL_ID_RE = /^[a-z0-9][a-z0-9-]*$/;

export class McpRouteError extends Error {
  override name = "McpRouteError";
}

const isObject = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);

// 入れてはいけない字。schema の pattern と同じ範囲 (C0・DEL・C1 の制御文字、U+2028、U+2029、U+FEFF)。
// JS と Python で空白かどうかの結論がずれる字 (U+0085・U+FEFF など) もここに入るので、
// 残りの字では \S の結論が 3 つ (TS・Python・jsonschema) で同じになる。
export const FORBIDDEN = /[\u0000-\u001f\u007f-\u009f\u2028\u2029\ufeff]/u;

/**
 * 1 行の文 (reason・guide の summary と prompt) が規則に合わなければ、直し方を言う文を返す。合えば null。
 * name は文の頭に出す場所、what は空のときに「何を書くか」として出す語。
 */
export function lineError(value: unknown, name: string, max: number, what: string): string | null {
  if (typeof value !== "string") return `${name} は文字列にしてください`;
  const length = [...value].length; // schema の maxLength と同じく、code point で数える
  if (length === 0 || !/\S/u.test(value)) return `${name} に、${what}を書いてください`;
  if (length > max) return `${name} は ${max} 字までにしてください`;
  if (FORBIDDEN.test(value)) return `${name} に改行・タブなどの制御文字を入れないでください (1 行で書きます)`;
  return null;
}

/** 理由の文が規則に合わなければ、直し方を言う文を返す。合えば null。 */
export function reasonError(reason: unknown): string | null {
  return lineError(reason, "reason", REASON_MAX, "外す理由");
}

const unknownKeysOf = (o: Record<string, unknown>, known: readonly string[]) =>
  Object.keys(o)
    .filter((k) => !known.includes(k))
    .sort();

/** local_runtime の形を確かめて、知っているキーだけを写して返す。合わなければ、直し方を言う文を throw する。 */
function readLocalRuntime(v: unknown, slug: string): McpLocalRuntime {
  const at = `${slug}: mcp_distribution.local_runtime`;
  if (!isObject(v)) throw new McpRouteError(`${at} は object にしてください`);
  const unknownKeys = unknownKeysOf(v, ["mode", "reason"]);
  if (unknownKeys.length > 0) throw new McpRouteError(`${at} に知らないキーがあります: ${unknownKeys.join(", ")}`);
  if (v.mode === "pack") {
    if (v.reason !== undefined) {
      throw new McpRouteError(`${at}.reason は mode が off のときだけ書きます (pack は配るので、理由は要りません)`);
    }
    return { mode: "pack" };
  }
  if (v.mode === "off") {
    const problem = lineError(v.reason, "reason", REASON_MAX, "手元で動かす部品を配らない理由");
    if (problem) throw new McpRouteError(`${at}.${problem}`);
    return { mode: "off", reason: v.reason as string };
  }
  throw new McpRouteError(`${at}.mode は "pack" か "off" にしてください`);
}

/** guide の形を確かめて、知っているキーだけを写して返す。合わなければ、直し方を言う文を throw する。 */
function readGuide(g: unknown, slug: string): McpGuide {
  const at = `${slug}: mcp_distribution.guide`;
  if (!isObject(g)) throw new McpRouteError(`${at} は object にしてください`);
  const unknownKeys = unknownKeysOf(g, ["summary", "examples"]);
  if (unknownKeys.length > 0) throw new McpRouteError(`${at} に知らないキーがあります: ${unknownKeys.join(", ")}`);
  const guide: McpGuide = { examples: [] };
  if (g.summary !== undefined) {
    const problem = lineError(g.summary, "summary", SUMMARY_MAX, "何ができるか");
    if (problem) throw new McpRouteError(`${at}.${problem}`);
    guide.summary = g.summary as string;
  }
  const examples = g.examples;
  if (!Array.isArray(examples) || examples.length === 0 || examples.length > EXAMPLES_MAX) {
    throw new McpRouteError(`${at}.examples は 1〜${EXAMPLES_MAX} 件の配列にしてください`);
  }
  examples.forEach((e: unknown, i) => {
    const ex = `${at}.examples[${i}]`;
    if (!isObject(e)) throw new McpRouteError(`${ex} は object にしてください`);
    const extra = unknownKeysOf(e, ["prompt", "skill"]);
    if (extra.length > 0) throw new McpRouteError(`${ex} に知らないキーがあります: ${extra.join(", ")}`);
    const problem = lineError(e.prompt, "prompt", PROMPT_MAX, "利用者が打つ頼み方");
    if (problem) throw new McpRouteError(`${ex}.${problem}`);
    const item: McpGuideExample = { prompt: e.prompt as string };
    if (e.skill !== undefined) {
      if (typeof e.skill !== "string" || !SKILL_ID_RE.test(e.skill)) {
        throw new McpRouteError(`${ex}.skill は skill のフォルダ名 (英小文字・数字・-) にしてください`);
      }
      item.skill = e.skill;
    }
    guide.examples.push(item);
  });
  return guide;
}

/**
 * contract の文 (無ければ undefined) から、MCP の経路を決める。
 * slug は throw の文に入れるだけで、判定には使わない。
 */
export function readMcpRoute(contractText: string | undefined, slug: string): McpRoute {
  if (contractText === undefined) return { route: "included" };
  let parsed: unknown;
  try {
    parsed = JSON.parse(contractText);
  } catch {
    throw new McpRouteError(`${slug}: package-contract.json を JSON として読めません`);
  }
  if (!isObject(parsed)) throw new McpRouteError(`${slug}: package-contract.json の最上位は object にしてください`);

  const md = parsed.mcp_distribution;
  if (md === undefined) return { route: "included" };
  if (!isObject(md)) throw new McpRouteError(`${slug}: mcp_distribution は object にしてください`);

  const unknownKeys = unknownKeysOf(md, ["route", "reason", "guide", "local_runtime"]);
  if (unknownKeys.length > 0) {
    throw new McpRouteError(`${slug}: mcp_distribution に知らないキーがあります: ${unknownKeys.join(", ")}`);
  }

  if (md.route !== "included" && md.route !== "excluded") {
    throw new McpRouteError(`${slug}: mcp_distribution.route は "included" か "excluded" にしてください`);
  }
  // included でも reason を書いてよい (schema と同じ)。書いたなら同じ規則で検査する。
  if (md.route === "excluded" || md.reason !== undefined) {
    const problem = reasonError(md.reason);
    if (problem) throw new McpRouteError(`${slug}: mcp_distribution.${problem}`);
  }
  if (md.route === "excluded") {
    if (md.guide !== undefined) {
      throw new McpRouteError(
        `${slug}: mcp_distribution.guide は route が excluded のときは書けません (MCP に載らないので、使い方を出す先がありません)`,
      );
    }
    if (md.local_runtime !== undefined) {
      throw new McpRouteError(
        `${slug}: mcp_distribution.local_runtime は route が excluded のときは書けません (MCP に載らないので、手元の部品を渡す入口がありません)`,
      );
    }
    return { route: "excluded", reason: md.reason as string };
  }
  // 書かなかったキーは、返す値にも持たせない (呼び出し側が「書いたかどうか」を見分けられるように)。
  const out: { route: "included"; guide?: McpGuide; localRuntime?: McpLocalRuntime } = { route: "included" };
  if (md.guide !== undefined) out.guide = readGuide(md.guide, slug);
  if (md.local_runtime !== undefined) out.localRuntime = readLocalRuntime(md.local_runtime, slug);
  return out;
}

// --- 名前の規則 ---------------------------------------------------------------------------

/** 名前 (slug・skill の id・agent と command の名前) の長さの上限 (code point)。/mcp__<plugin>__<skill> と TOML の key に入る。 */
export const NAME_MAX = 64;
/** skill の id に使えない名前 (束の名前と重なる)。SKILL_ID_RE も先頭の _ を通さないが、文で理由を言うために別に持つ。 */
export const RESERVED_SKILL_NAMES: readonly string[] = [PLUGIN_BUNDLE, AGENTS_BUNDLE, COMMANDS_BUNDLE];

export type NameKind = "plugin" | "skill" | "agent" | "command";
export const NAME_LABEL: Record<NameKind, string> = {
  plugin: "plugin の slug (フォルダ名)",
  skill: "skill の id (フォルダ名)",
  agent: "agent の名前 (ファイル名)",
  command: "command の名前 (ファイル名)",
};

/** 名前が規則に合わなければ、直し方を言う文を返す。合えば null。 */
export function nameError(kind: NameKind, name: string): string | null {
  const label = NAME_LABEL[kind];
  if (kind === "skill" && RESERVED_SKILL_NAMES.includes(name)) {
    return `${label} ${name} は予約済みです (${RESERVED_SKILL_NAMES.join("・")} は束の名前に使います)`;
  }
  if (!SKILL_ID_RE.test(name)) return `${label} ${name} は英小文字・数字・- にしてください (先頭は英小文字か数字)`;
  if ([...name].length > NAME_MAX) return `${label} ${name} は ${NAME_MAX} 字までにしてください`;
  return null;
}

/**
 * skills/<id>/agents/ に置いてよい、agent ではない 1 ファイル。Codex が読む skill の metadata (暗黙起動の可否など) で、
 * agent の一覧と get_agent には載せない (中身は本文として skill の束に入る)。プラグイン直下の agents/ と commands/ には置けない。
 */
export const SKILL_AGENTS_METADATA = "openai.yaml";

/** dir (プラグインの根からの相対) の file が、agents/ の「.md だけ」の規則から外す skill の metadata か。 */
export function isSkillAgentsMetadata(dir: string, file: string): boolean {
  return file === SKILL_AGENTS_METADATA && /^skills\/[^/]+\/agents$/.test(dir);
}

/**
 * command と skill で、MCP の prompt 名がぶつかる名前 (名前順)。
 * user-invocable が false の skill も比べる (prompt にならなくても、名前は get_skill の引数と画面で同じ場所に並ぶ)。
 */
export function promptCollisions(skillIds: readonly string[], commandNames: readonly string[]): string[] {
  const skills = new Set(skillIds);
  return [...new Set(commandNames.filter((n) => skills.has(n)))].sort();
}

// --- 手元の dir を使う本文 ----------------------------------------------------------------

/** 手元の dir を指す変数。本文がこれを使うなら、runtime pack を展開していないと path が解決しない。 */
export const LOCAL_ROOT_RE = /\$\{?(?:CLAUDE_PLUGIN_ROOT|CLAUDE_SKILL_DIR|PLUGIN_ROOT)\b/;

export function usesLocalRoot(text: string): boolean {
  return LOCAL_ROOT_RE.test(text);
}

/** 本文が指す path。base は、どこからの相対か (skill は skill の dir から読み、無ければプラグインの根から読む)。 */
export interface PathRef {
  ref: string;
  base: "plugin" | "skill" | "relative";
}

/** 相対 path として拾う、先頭の dir の名前 (これ以外の語は path と見分けにくいので拾わない)。 */
const REF_TOP_DIRS = [
  "references", "scripts", "assets", "schemas", "templates", "agents", "prompts", "examples", "knowledge",
  "hooks", "commands", "skills", "fixtures", "docs", "config", "lib",
];
/**
 * 変数の後の path は区切りの記号が無いので、ASCII の外 (日本語の文が続く) と括弧・句読点で切る。
 * … (U+2026) だけは path の中に含めて、雛形として PLACEHOLDER_RE で捨てる (切ると dir を指す path に見える)。
 */
const ROOT_REF_RE =
  /\$\{?(CLAUDE_PLUGIN_ROOT|PLUGIN_ROOT|CLAUDE_SKILL_DIR)(?::-\$\{CLAUDE_PLUGIN_ROOT\})?\}?\/([^\s"'`()\]>|,;\u0080-\u2025\u2027-\uffff]+)/g;
const RELATIVE_REF_RE = new RegExp(`\`((?:${REF_TOP_DIRS.join("|")})/[^\`\\s]*)\``, "g");
/** 雛形の字 (glob・placeholder・変数) を含む path は、実在のファイルを指さないので拾わない。 */
const PLACEHOLDER_RE = /[*?<>{}$[\]…]|\.\.\./u;

function cleanRef(raw: string): string | null {
  // 括弧と句読点から後は文 (`a.py(x)` の呼び出し、`a.md（説明）`)。# から後は見出し。
  const head = raw.replace(/[(（。、，].*$/u, "").replace(/#.*$/, "");
  // 雛形の ... は、末尾の句読点として落とす前に見る。
  if (PLACEHOLDER_RE.test(head)) return null;
  const ref = head
    .replace(/[.,;:)。、」』]+$/u, "")
    // 行番号 (`a.py:12-20`) と、中の名前 (`a.py:HEADERS`)。
    .replace(/:(?:\d+(?:-\d+)?|[A-Za-z_][\w.]*)$/, "");
  if (ref === "" || ref.split("/").some((p) => p === "..")) return null;
  return ref;
}

/** 本文から、手元の dir の変数か `相対 path` で指したファイルと dir を拾う (書いた順、重なりは 1 つ)。 */
export function extractPathRefs(text: string): PathRef[] {
  const out: PathRef[] = [];
  const seen = new Set<string>();
  const push = (raw: string, base: PathRef["base"]) => {
    const ref = cleanRef(raw);
    if (ref === null || seen.has(`${base}:${ref}`)) return;
    seen.add(`${base}:${ref}`);
    out.push({ ref, base });
  };
  const found = [
    ...[...text.matchAll(ROOT_REF_RE)].map((m) => ({ at: m.index, raw: m[2]!, base: m[1] === "CLAUDE_SKILL_DIR" ? ("skill" as const) : ("plugin" as const) })),
    ...[...text.matchAll(RELATIVE_REF_RE)].map((m) => ({ at: m.index, raw: m[1]!, base: "relative" as const })),
  ].sort((a, b) => a.at - b.at);
  for (const f of found) push(f.raw, f.base);
  return out;
}

// --- hook ---------------------------------------------------------------------------------

/**
 * Claude Code の hook の event (Claude Code の公式文書の hooks reference。2026-11-26 に確認)。
 * 表に無い名前は build を止める (綴りを誤った hook は、黙って一度も動かない)。
 */
export const CLAUDE_HOOK_EVENTS: readonly string[] = [
  "SessionStart", "Setup", "InstructionsLoaded", "UserPromptSubmit", "UserPromptExpansion", "MessageDisplay",
  "PreToolUse", "PermissionRequest", "PostToolUse", "PostToolUseFailure", "PostToolBatch", "PermissionDenied",
  "Notification", "SubagentStart", "SubagentStop", "TaskCreated", "TaskCompleted", "Stop", "StopFailure",
  "TeammateIdle", "ConfigChange", "CwdChanged", "DirectoryAdded", "FileChanged", "WorktreeCreate", "WorktreeRemove",
  "PreCompact", "PostCompact", "PreModelSwitch", "PostModelSwitch", "SessionEnd", "Elicitation", "ElicitationResult",
];

/** hook の 1 件に書いてよいキー。値の形は normalizeHooks が確かめる。 */
export const HOOK_HANDLER_KEYS: readonly string[] = ["type", "command", "timeout", "async", "asyncRewake", "statusMessage", "if", "onFailure"];
/**
 * 受け入れないキーと理由。runtime.py は command を sh で包み (手元の dir が無ければ何もしない・自分の入れた印を付ける)、
 * 包めない形は手元で同じには動かせない。
 */
export const HOOK_REJECTED_KEYS: Readonly<Record<string, string>> = {
  args: "args (sh を通さない形) は、runtime.py が command を包めないので使えません。command の 1 つの文字列にしてください",
  shell: "shell は、runtime.py が sh で包むので使えません",
  once: "once は skill の frontmatter の hook だけの field です。hooks/hooks.json には書けません",
};

/** Claude Code が読む hook のファイル (プラグインの根からの相対)。Codex も、manifest に hooks が無ければこれを読む。 */
export const HOOKS_FILE = "hooks/hooks.json";
/** Codex の manifest (プラグインの根からの相対)。 */
export const CODEX_MANIFEST = ".codex-plugin/plugin.json";

const hookError = (where: string, what: string) => new McpRouteError(`${where} の${what}`);

/**
 * hooks/hooks.json の文を、平らな hook の一覧 (書いた順) にする。形が崩れていたら、直し方を言う文を throw する
 * (手元の設定へ壊れた hook を写さない)。最上位の description は捨てる (動きに関わらない)。
 * file は throw の文に出すファイルの名前 (Codex の manifest が別のファイルを指すときに、そのファイルを読む)。
 */
export function normalizeHooks(text: string, slug: string, file: string = HOOKS_FILE): CatalogHook[] {
  const where = `${slug}: ${file}`;
  let doc: unknown;
  try {
    doc = JSON.parse(text);
  } catch {
    throw hookError(where, "中身を JSON として読めません");
  }
  if (!isObject(doc) || !isObject(doc.hooks)) throw hookError(where, "最上位に hooks の object が要ります");
  const topExtra = unknownKeysOf(doc, ["hooks", "description"]);
  if (topExtra.length > 0) throw hookError(where, `最上位に知らないキーがあります: ${topExtra.join(", ")}`);
  if (doc.description !== undefined && typeof doc.description !== "string") {
    throw hookError(where, "description は文字列にしてください");
  }
  const out: CatalogHook[] = [];
  for (const [event, groups] of Object.entries(doc.hooks)) {
    if (!CLAUDE_HOOK_EVENTS.includes(event)) {
      throw hookError(where, `event ${event} は Claude Code の hook の event ではありません (綴りを確かめてください)`);
    }
    if (!Array.isArray(groups) || groups.length === 0) throw hookError(where, `${event} は 1 件以上の配列にしてください`);
    groups.forEach((g: unknown, gi) => {
      const at = `${event}[${gi}]`;
      if (!isObject(g)) throw hookError(where, `${at} は object にしてください`);
      const gExtra = unknownKeysOf(g, ["matcher", "hooks"]);
      if (gExtra.length > 0) throw hookError(where, `${at} に知らないキーがあります: ${gExtra.join(", ")} (書けるのは matcher と hooks)`);
      if (g.matcher !== undefined && typeof g.matcher !== "string") throw hookError(where, `${at}.matcher は文字列にしてください`);
      if (!Array.isArray(g.hooks) || g.hooks.length === 0) throw hookError(where, `${at}.hooks は 1 件以上の配列にしてください`);
      g.hooks.forEach((h: unknown, hi) => {
        const hat = `${at}.hooks[${hi}]`;
        if (!isObject(h)) throw hookError(where, `${hat} は object にしてください`);
        for (const k of Object.keys(h).sort()) {
          // 自分のキーだけを引く (constructor・toString・__proto__ で Object.prototype の値を拾わない)。
          if (Object.hasOwn(HOOK_REJECTED_KEYS, k)) throw hookError(where, `${hat}: ${HOOK_REJECTED_KEYS[k]}`);
        }
        const extra = unknownKeysOf(h, HOOK_HANDLER_KEYS);
        if (extra.length > 0) throw hookError(where, `${hat} に知らないキーがあります: ${extra.join(", ")}`);
        if (h.type !== "command") {
          throw hookError(
            where,
            `${hat}.type は "command" にしてください (http・mcp_tool・prompt・agent は、runtime.py が印を付けて包めないので手元に写せません)`,
          );
        }
        if (typeof h.command !== "string" || h.command.trim() === "") throw hookError(where, `${hat}.command に実行する command を書いてください`);
        const hook: CatalogHook = { event, matcher: typeof g.matcher === "string" ? g.matcher : "", command: h.command };
        if (h.timeout !== undefined) {
          if (typeof h.timeout !== "number" || !Number.isFinite(h.timeout) || h.timeout <= 0) {
            throw hookError(where, `${hat}.timeout は正の秒数 (数値。例: 30) にしてください`);
          }
          hook.timeout = h.timeout;
        }
        for (const k of ["async", "asyncRewake"] as const) {
          const v = h[k];
          if (v === undefined) continue;
          if (typeof v !== "boolean") throw hookError(where, `${hat}.${k} は true か false にしてください`);
          hook[k] = v;
        }
        for (const k of ["statusMessage", "if"] as const) {
          const v = h[k];
          if (v === undefined) continue;
          if (typeof v !== "string") throw hookError(where, `${hat}.${k} は文字列にしてください`);
          hook[k] = v;
        }
        if (h.onFailure !== undefined) {
          if (h.onFailure !== "continue" && h.onFailure !== "block") throw hookError(where, `${hat}.onFailure は "continue" か "block" にしてください`);
          hook.onFailure = h.onFailure;
        }
        out.push(hook);
      });
    });
  }
  return out;
}

/**
 * Codex が読む hook のファイル (プラグインの根からの相対)。manifest (.codex-plugin/plugin.json) が無い・hooks を
 * 書いていないなら、Claude Code と同じ hooks/hooks.json。Codex は hooks に path の配列や inline の object も受けるが、
 * runtime pack の Codex 用の hook は 1 つのファイルから作るので、"./" で始まる 1 つの path だけを受け、
 * ほかの形とプラグインの外を指す path は、直し方を言う文を throw する。
 */
export function codexHooksFile(manifestText: string | undefined, slug: string): string {
  if (manifestText === undefined) return HOOKS_FILE;
  const bad = (what: string) => new McpRouteError(`${slug}: ${CODEX_MANIFEST} の${what}`);
  let doc: unknown;
  try {
    doc = JSON.parse(manifestText);
  } catch {
    throw bad("中身を JSON として読めません");
  }
  if (!isObject(doc)) throw bad("最上位は object にしてください");
  const ref = doc.hooks;
  if (ref === undefined) return HOOKS_FILE;
  if (typeof ref !== "string" || !ref.startsWith("./")) {
    throw bad(' hooks は "./" で始まる 1 つのファイルの path にしてください (runtime pack の Codex 用の hook は 1 つのファイルから作ります)');
  }
  const parts = ref.slice(2).split("/");
  if (parts.some((p) => p === "" || p === "." || p === "..")) throw bad(` hooks (${ref}) は、プラグインの中のファイルを指してください`);
  return parts.join("/");
}

/** settings の hooks の 1 件 (Claude Code と Codex で同じ形。field は client ごとに絞る)。 */
export interface HookHandlerSetting {
  type: "command";
  command: string;
  timeout?: number;
  async?: boolean;
  asyncRewake?: boolean;
  statusMessage?: string;
  if?: string;
  onFailure?: "continue" | "block";
}
export interface HookGroupSetting {
  /** 空 (どれにも当たる) なら書かない。 */
  matcher?: string;
  hooks: HookHandlerSetting[];
}
/** settings の "hooks" の値: event → group の配列。 */
export type HookSettings = Record<string, HookGroupSetting[]>;

function handlerOf(h: CatalogHook, keep: readonly string[]): HookHandlerSetting {
  const out: HookHandlerSetting = { type: "command", command: h.command };
  for (const k of ["timeout", "async", "asyncRewake", "statusMessage", "if", "onFailure"] as const) {
    if (h[k] !== undefined && keep.includes(k)) (out as unknown as Record<string, unknown>)[k] = h[k];
  }
  return out;
}

/** 平らな一覧を settings の形に戻す。並びは書いた順で、続く同じ (event, matcher) は 1 つの group にまとめる。 */
function groupHooks(items: { hook: CatalogHook; matcher: string; handler: HookHandlerSetting }[]): HookSettings {
  const out: HookSettings = {};
  for (const { hook, matcher, handler } of items) {
    const groups = (out[hook.event] ??= []);
    const last = groups.at(-1);
    if (last && (last.matcher ?? "") === matcher) last.hooks.push(handler);
    else groups.push({ ...(matcher === "" ? {} : { matcher }), hooks: [handler] });
  }
  return out;
}

/** Claude Code の settings へ写す hook の field (type と command のほか)。 */
export const CLAUDE_HANDLER_FIELDS: readonly string[] = ["timeout", "async", "asyncRewake", "statusMessage", "if", "onFailure"];

/** Claude Code の settings (.claude/settings.local.json) の hooks へ写す形。 */
export function claudeHookSettings(hooks: readonly CatalogHook[]): HookSettings {
  return groupHooks(hooks.map((hook) => ({ hook, matcher: hook.matcher, handler: handlerOf(hook, CLAUDE_HANDLER_FIELDS) })));
}

/** plugins/harness-creator/references/codex-hook-map.json の形。 */
export interface CodexHookMap {
  codexEvents: string[];
  toolScopedEvents: string[];
  toolMap: Record<string, string[]>;
  matcherAliases: string[];
  eventTimeoutMaxSeconds: Record<string, number>;
  codexHandlerFields: string[];
}

const isStringArray = (v: unknown): v is string[] => Array.isArray(v) && v.every((x) => typeof x === "string");

/** 対応表の最上位に書いてよいキー。 */
export const CODEX_MAP_KEYS: readonly string[] = [
  "description", "sources", "rules", "codexEvents", "toolScopedEvents", "toolMap", "matcherAliases", "eventTimeoutMaxSeconds", "codexHandlerFields",
];

/** 対応表の文を読み、形を確かめる。崩れていたら throw する (Codex へ誤った hook を写さない)。 */
export function readCodexHookMap(text: string): CodexHookMap {
  const bad = (what: string) => new McpRouteError(`codex-hook-map.json の${what}`);
  let doc: unknown;
  try {
    doc = JSON.parse(text);
  } catch {
    throw bad("中身を JSON として読めません");
  }
  if (!isObject(doc)) throw bad("最上位は object にしてください");
  const extra = unknownKeysOf(doc, CODEX_MAP_KEYS);
  if (extra.length > 0) throw bad(`最上位に知らないキーがあります: ${extra.join(", ")}`);
  for (const k of ["codexEvents", "toolScopedEvents", "matcherAliases", "codexHandlerFields"] as const) {
    if (!isStringArray(doc[k])) throw bad(`${k} は文字列の配列にしてください`);
  }
  const toolMap = doc.toolMap;
  if (!isObject(toolMap) || !Object.values(toolMap).every(isStringArray)) throw bad("toolMap は「Claude の tool 名 → Codex の tool 名の配列」にしてください");
  const limits = doc.eventTimeoutMaxSeconds;
  if (!isObject(limits) || !Object.values(limits).every((v) => typeof v === "number" && Number.isFinite(v) && v > 0)) {
    throw bad("eventTimeoutMaxSeconds は「event → 正の秒数」にしてください");
  }
  return {
    codexEvents: doc.codexEvents as string[],
    toolScopedEvents: doc.toolScopedEvents as string[],
    toolMap: toolMap as Record<string, string[]>,
    matcherAliases: doc.matcherAliases as string[],
    eventTimeoutMaxSeconds: limits as Record<string, number>,
    codexHandlerFields: doc.codexHandlerFields as string[],
  };
}

/** どの tool にも当たる matcher (どの event でも、そのまま写す)。 */
export const MATCH_ALL: ReadonlySet<string> = new Set(["", ".*"]);

/**
 * tool の event の matcher を Codex の名前へ写す。matcher は写した後の文 (全部が当たらなければ null)、
 * unreachable は Codex で当たらない名前 (書いた順)。
 */
export function translateCodexMatcher(matcher: string, map: CodexHookMap): { matcher: string | null; unreachable: string[] } {
  if (MATCH_ALL.has(matcher)) return { matcher, unreachable: [] };
  const codexNames = new Set(Object.values(map.toolMap).flat());
  const kept: string[] = [];
  const unreachable: string[] = [];
  const keep = (n: string) => {
    if (!kept.includes(n)) kept.push(n);
  };
  for (const raw of matcher.split("|")) {
    const name = raw.trim();
    if (name === "") continue;
    const mapped = Object.hasOwn(map.toolMap, name) ? map.toolMap[name]! : undefined;
    if (codexNames.has(name)) keep(name);
    else if (mapped && mapped.length > 0) {
      for (const n of mapped) keep(n);
      if (map.matcherAliases.includes(name)) keep(name);
    } else if (!mapped && map.matcherAliases.includes(name)) keep(name);
    else unreachable.push(name);
  }
  return { matcher: kept.length > 0 ? kept.join("|") : null, unreachable };
}

/**
 * Codex の project の .codex/hooks.json の "hooks" へ写す形と、Codex で動かない (一部だけ動く) hook。
 * 判定の順: event が Codex に無い → Codex に無い field を使う → matcher の tool が Codex に無い。
 */
export function codexHookSettings(
  hooks: readonly CatalogHook[],
  map: CodexHookMap,
): { settings: HookSettings; unreachable: CatalogCodexUnreachable[] } {
  const items: { hook: CatalogHook; matcher: string; handler: HookHandlerSetting }[] = [];
  const unreachable: CatalogCodexUnreachable[] = [];
  const passFields = map.codexHandlerFields.filter((f) => f !== "type" && f !== "command");
  for (const hook of hooks) {
    const base = { event: hook.event, matcher: hook.matcher, command: hook.command };
    if (!map.codexEvents.includes(hook.event)) {
      unreachable.push({ ...base, reason: "event", projected: false });
      continue;
    }
    const fields = CLAUDE_HANDLER_FIELDS.filter((f) => hook[f as keyof CatalogHook] !== undefined && !map.codexHandlerFields.includes(f));
    if (fields.length > 0) {
      unreachable.push({ ...base, reason: "field", fields, projected: false });
      continue;
    }
    let matcher = hook.matcher;
    if (map.toolScopedEvents.includes(hook.event)) {
      const t = translateCodexMatcher(hook.matcher, map);
      if (t.unreachable.length > 0) unreachable.push({ ...base, reason: "tool", tools: t.unreachable, projected: t.matcher !== null });
      if (t.matcher === null) continue;
      matcher = t.matcher;
    }
    const handler = handlerOf(hook, passFields);
    const max = map.eventTimeoutMaxSeconds[hook.event];
    // 上限のある event は、timeout を書いていない hook にも上限の値を入れる (manifest を読めば、何秒で切られるかが分かる)。
    if (max !== undefined && (handler.timeout === undefined || handler.timeout > max)) handler.timeout = max;
    items.push({ hook, matcher, handler });
  }
  return { settings: groupHooks(items), unreachable };
}

/** hook の command の中の環境変数 ($NAME・${NAME})。 */
export const HOOK_ENV_RE = /\$\{?([A-Za-z_][A-Za-z0-9_]*)/g;

/** hook の command が使う環境変数の名前 (名前順)。runtime.py が、手元の値を export するものを決めるのに使う。 */
export function hookEnvOf(hooks: readonly CatalogHook[]): string[] {
  const names = new Set<string>();
  for (const h of hooks) for (const m of h.command.matchAll(HOOK_ENV_RE)) names.add(m[1]!);
  return [...names].sort();
}

/**
 * runtime pack の _plugin-mcp/manifest.json。runtime.py (手元の準備) はこれだけを読み、hooks.json を読み直さない。
 * schema が知らない値なら、runtime.py は何もせずに止まる。
 */
export interface RuntimePackManifest {
  schema: 1;
  slug: string;
  version: string;
  hooks: {
    /** Claude Code の .claude/settings.local.json の "hooks" に足す形 (command は runtime.py が包む)。 */
    claude: HookSettings;
    /** Codex の project の .codex/hooks.json の "hooks" に足す形。 */
    codex: HookSettings;
    /** Codex で動かない (一部だけ動く) hook。runtime.py は利用者に見せる。 */
    codexUnreachable: CatalogCodexUnreachable[];
  };
  /** hook の command が使う環境変数の名前。runtime.py が手元の値を export する (Codex には CLAUDE_* が無い)。 */
  hookEnv: string[];
  /** 手元に入れる subagent の定義 (path はプラグインの根からの相対。pack の中でも同じ path)。 */
  agents: { name: string; description: string; tools: string; model: string; path: string; skill?: string }[];
  /** 展開した後に依存を入れる手順 (catalog の runtime.setup と同じ)。 */
  setup: CatalogRuntimeSetup[];
}
