// build の規則の定数を 1 つの JSON (build/bundles/route-rules.json) にまとめる。node の import を持たない。
//
// - build-bundles が書き出し、Python の写し (plugins/harness-creator/scripts/validate-mcp-route.py) が照らす。
//   validate-mcp-route.py --check-catalog は、写しと違えば止める (exit 3)。Python の試験も同じ JSON を読み、TS の字面は読まない。
// - Set は名前順の配列、正規表現は source (Python の re でも同じ字面) にする。
// - 振り分けの定数 (TEXT_EXT・SKIP_DIRS・PLUGIN_TOP_DIRS・npm の lifecycle と lockfile) の正本はここ。build-bundles が import する。
// - test/scripts/route-rules.test.ts が、生成済みの route-rules.json と routeRules() の一致を確かめる。
import { AGENTS_BUNDLE, COMMANDS_BUNDLE, PLUGIN_BUNDLE, ROUTE_VIAS, type CatalogLocalRuntime } from "../src/catalog.ts";
import {
  COMMAND_ARGUMENTS_BUDGET,
  RESERVE_CHARS,
  RESERVE_TOKENS,
  RESPONSE_MAX_CHARS,
  RESPONSE_MAX_TOKENS,
} from "../src/mcp/budget.ts";
import { ROUTE_TABLE, type RouteRow } from "../src/route-table.ts";
import { FRONTMATTER_RE, USER_INVOCABLE_KEY } from "./frontmatter.ts";
import {
  CLAUDE_HANDLER_FIELDS,
  CLAUDE_HOOK_EVENTS,
  CODEX_MAP_KEYS,
  EXAMPLES_MAX,
  FORBIDDEN,
  HOOK_ENV_RE,
  HOOK_HANDLER_KEYS,
  HOOK_REJECTED_KEYS,
  LOCAL_ROOT_RE,
  MATCH_ALL,
  NAME_LABEL,
  NAME_MAX,
  PROMPT_MAX,
  REASON_MAX,
  RESERVED_SKILL_NAMES,
  SKILL_AGENTS_METADATA,
  SKILL_ID_RE,
  SUMMARY_MAX,
} from "./mcp-route.ts";
import {
  CODE_EXT,
  COMMAND_ALIASES,
  DOT_TEMPLATE_RE,
  GENERATED_DIRS,
  GENERATED_FILES,
  HOOK_COMMANDS,
  NEEDS_BY_EXT,
  PACK_KEEP_TOP_DOT,
  PACK_META_DIR,
  PACK_SKIP_DIRS,
  TEST_DIRS,
  UNSUPPORTED_COMPONENTS,
} from "./runtime-tar.ts";

/** 本文として同梱する text の拡張子。 */
export const TEXT_EXT: ReadonlySet<string> = new Set([
  ".md", ".json", ".yaml", ".yml", ".txt", ".toml", ".csv", ".html", ".css", ".svg", ".jsonl",
  ".tmpl", ".template", ".j2", ".xml", ".mmd", ".patch", ".ini", ".example",
]);
/** どこにあっても中を本文に入れない dir (配布物に入っている依存。G4 の一覧に dir 単位で載せ、pack には入れる)。 */
export const SKIP_DIRS: ReadonlySet<string> = new Set(["vendor"]);
/** プラグイン直下の dir → その下をまるごと 1 つの種類にする行 (src/route-table.ts の plugin_level_dir を持つ行)。 */
export const PLUGIN_LEVEL_ROWS: ReadonlyMap<string, RouteRow> = new Map(
  ROUTE_TABLE.filter((r) => r.plugin_level_dir !== null).map((r) => [r.plugin_level_dir!, r]),
);
/**
 * プラグイン直下に置いてよい dir (PLUGIN_LEVEL_ROWS と skills/ のほかは、中を拡張子の規則で振り分ける)。
 * tests/・vendor/・dot で始まる dir は、どの深さでも別の規則で振り分けるので、ここには書かない。
 * 表に無い dir は build を止める。Claude Code の部品 (bin/・output-styles/ など) は runtime-tar.ts の UNSUPPORTED_COMPONENTS。
 */
export const PLUGIN_TOP_DIRS: ReadonlySet<string> = new Set([
  "skills", ...PLUGIN_LEVEL_ROWS.keys(), "scripts", "references", "schemas", "assets", "knowledge", "examples",
  "prompts", "lib", "docs", "config", "templates", "reference", "genomes", "fixtures", "codex", "lessons-learned", "eval-log",
]);
/** npm ci が動かす lifecycle script (--ignore-scripts で動かさないもの。利用者に見せる)。 */
export const NPM_LIFECYCLE: readonly string[] = ["preinstall", "install", "postinstall", "preprepare", "prepare", "postprepare"];
export const NPM_LOCKFILES: readonly string[] = ["package-lock.json", "npm-shrinkwrap.json"];

/** local_runtime の mode (形の正本は src/catalog.ts の CatalogLocalRuntime。ずれたら下の型の検査で tsc を止める)。 */
export const LOCAL_RUNTIME_MODES = ["pack", "off"] as const satisfies readonly CatalogLocalRuntime["mode"][];
const ALL_MODES: Exclude<CatalogLocalRuntime["mode"], (typeof LOCAL_RUNTIME_MODES)[number]> extends never ? true : never = true;
void ALL_MODES;

const sorted = (s: Iterable<string>) => [...s].sort();

/** route-rules.json の中身。key の一覧は Python の写し (validate-mcp-route.py の route_rules) と同じ。 */
export function routeRules() {
  return {
    schema: 1,
    contract: {
      REASON_MAX,
      SUMMARY_MAX,
      PROMPT_MAX,
      EXAMPLES_MAX,
      SKILL_ID_RE: SKILL_ID_RE.source,
      FORBIDDEN: FORBIDDEN.source,
      LOCAL_RUNTIME_MODES: [...LOCAL_RUNTIME_MODES],
    },
    names: {
      NAME_MAX,
      PLUGIN_BUNDLE,
      AGENTS_BUNDLE,
      COMMANDS_BUNDLE,
      RESERVED_SKILL_NAMES: [...RESERVED_SKILL_NAMES],
      NAME_LABEL: { ...NAME_LABEL },
      SKILL_AGENTS_METADATA,
    },
    hooks: {
      CLAUDE_HOOK_EVENTS: [...CLAUDE_HOOK_EVENTS],
      HOOK_HANDLER_KEYS: [...HOOK_HANDLER_KEYS],
      HOOK_REJECTED_KEYS: { ...HOOK_REJECTED_KEYS },
      CLAUDE_HANDLER_FIELDS: [...CLAUDE_HANDLER_FIELDS],
      CODEX_MAP_KEYS: [...CODEX_MAP_KEYS],
      MATCH_ALL: sorted(MATCH_ALL),
      LOCAL_ROOT_RE: LOCAL_ROOT_RE.source,
      HOOK_ENV_RE: HOOK_ENV_RE.source,
    },
    pack: {
      PACK_META_DIR,
      TEST_DIRS: sorted(TEST_DIRS),
      GENERATED_DIRS: sorted(GENERATED_DIRS),
      GENERATED_FILES: sorted(GENERATED_FILES),
      PACK_SKIP_DIRS: sorted(PACK_SKIP_DIRS),
      PACK_KEEP_TOP_DOT: sorted(PACK_KEEP_TOP_DOT),
      DOT_TEMPLATE_RE: DOT_TEMPLATE_RE.source,
      UNSUPPORTED_COMPONENTS: { ...UNSUPPORTED_COMPONENTS },
      NEEDS_BY_EXT: { ...NEEDS_BY_EXT },
      COMMAND_ALIASES: { ...COMMAND_ALIASES },
      HOOK_COMMANDS: [...HOOK_COMMANDS],
    },
    classify: {
      TEXT_EXT: sorted(TEXT_EXT),
      CODE_EXT: sorted(CODE_EXT),
      SKIP_DIRS: sorted(SKIP_DIRS),
      PLUGIN_TOP_DIRS: sorted(PLUGIN_TOP_DIRS),
      NPM_LIFECYCLE: [...NPM_LIFECYCLE],
      NPM_LOCKFILES: [...NPM_LOCKFILES],
      ROUTE_VIAS: [...ROUTE_VIAS],
      PLUGIN_LEVEL_EXCLUDED: Object.fromEntries([...PLUGIN_LEVEL_ROWS].map(([dir, r]) => [dir, { kind: r.kind, via: r.via }])),
    },
    frontmatter: {
      FRONTMATTER_RE: FRONTMATTER_RE.source,
      USER_INVOCABLE_KEY,
    },
    routeTable: ROUTE_TABLE.map((r) => ({ ...r })),
    budget: {
      RESPONSE_MAX_TOKENS,
      RESPONSE_MAX_CHARS,
      RESERVE_TOKENS,
      RESERVE_CHARS,
      COMMAND_ARGUMENTS_BUDGET,
    },
  };
}

export type RouteRules = ReturnType<typeof routeRules>;
