// build-bundles が作る一覧 (build/bundles/catalog.js) の型。生成物は gitignore 済みで、型だけをここに置く。
// path はすべて「束 (bundle) の根からの相対」。束は skill の dir (`<plugin>/<skill>`) か
// プラグイン直下の共有 text (`<plugin>/_plugin`) のどちらか。
import { PREP_TEXT } from "./mcp/prep-text.ts";

export const PLUGIN_BUNDLE = "_plugin";
/** subagent の定義 (agents/*.md) の束。`<plugin>/_agents` の "<name>.md" に、frontmatter を含む全文を置く。 */
export const AGENTS_BUNDLE = "_agents";
/** slash command (commands/*.md) の束。`<plugin>/_commands` の "<name>.md" に、frontmatter を除いた本文を置く。 */
export const COMMANDS_BUNDLE = "_commands";

export interface CatalogFile {
  path: string;
  chars: number;
  tokens: number;
  /** ページの開始位置 (文字の offset)。1ページなら [0]。 */
  pages: number[];
  /** 束に入れた text (UTF-8) の sha256 (hex)。目録の照合 (MR-006) が、同じ文字数の書き換えも見分けるため。 */
  sha256: string;
}

export interface FileRef {
  /** `<plugin>/<skill>` または `<plugin>/_plugin` */
  bundle: string;
  path: string;
}

export interface CatalogSkill {
  /** dir 名。MCP の引数・prompt 名に使う。 */
  id: string;
  /** frontmatter の name (無ければ id)。 */
  name: string;
  description: string;
  userInvocable: boolean;
  bundle: string;
  files: CatalogFile[];
  /** resource-map で「最初に読む」などと書かれた参照 (SKILL.md 以外)。 */
  always: FileRef[];
  /** get_skill の応答に同梱する always 参照。予算は build 時に決める。 */
  inline: FileRef[];
  /** 予算に収まらず get_reference に回す always 参照。 */
  overflow: FileRef[];
  /**
   * frontmatter の context (例: "fork"。書いていなければ "")。fork なら、手元の client (Claude Code・Codex) が subagent の中で動かす。
   * MCP では強制できないので、案内として出す。
   */
  context: string;
  /** frontmatter の agent (context が fork のときに使う subagent の種類。書いていなければ "")。 */
  agent: string;
  /** frontmatter の allowed-tools (書いていなければ "")。MCP では強制できないので、案内として出す。 */
  allowedTools: string;
  /**
   * get_skill の最初のページの前に「手元の準備」(prepare_runtime) を付けるか。build が決める (Worker は本文を走査しない)。
   * runtime pack があり、かつ「プラグインが hook を持つ」か「本文 (SKILL.md と同梱する参照) が
   * ${CLAUDE_PLUGIN_ROOT}・${CLAUDE_SKILL_DIR}・${PLUGIN_ROOT} を使う」とき true。
   */
  needsRuntime: boolean;
}

/** MCP の本文に入れなかったものの種類。並びは画面と G4 の一覧に出す順 (src/api/plugin-spec.ts もこれを使う)。 */
export const EXCLUDED_KINDS = ["agent", "command", "hook", "script", "test", "binary", "other"] as const;
export type ExcludedKind = (typeof EXCLUDED_KINDS)[number];

/** MCP の本文に入れなかったものを、どう届けるか。並びは画面に出す順。句は ROUTE_TEXT。 */
export const EXCLUDED_VIAS = ["prompt", "agent", "pack", "none"] as const;
export type ExcludedVia = (typeof EXCLUDED_VIAS)[number];

/** プラグインの 1 ファイルの種類。text は MCP の本文 (束) に入る text。 */
export type RouteKind = "text" | ExcludedKind;
/** プラグインの 1 ファイルの届け方。body と run_script は本文の側、残りは ExcludedVia。 */
export const ROUTE_VIAS = ["body", "run_script", ...EXCLUDED_VIAS] as const;
export type RouteVia = (typeof ROUTE_VIAS)[number];

/** 届け方の句の正本。G4 の一覧 (build-bundles の renderG4) と画面はここから引く。pack が何を運ぶかは RUNTIME_PACK_TEXT。 */
export const ROUTE_TEXT: Record<RouteVia, string> = {
  body: "MCP の本文 (get_skill・get_reference) で読む",
  run_script: "MCP の run_script で TS 版を動かす",
  agent: "get_agent で定義を読み、手元の client (Claude Code・Codex) が subagent として動かす",
  prompt: "MCP の prompt (/ の一覧) に出す",
  pack: "runtime pack (prepare_runtime) で手元へ",
  none: "届けない",
};

/**
 * runtime pack が何を運ぶかの句の正本 (G4 の一覧の頭に出す)。何を入れるかの規則は scripts/runtime-tar.ts の packIncludes。
 * 取り消した後に手元に残るものの文は、手元の準備の文と同じもの (src/mcp/prep-text.ts の PREP_TEXT.cleanup) を引く。
 */
export const RUNTIME_PACK_TEXT =
  "runtime pack: plugin の木全体 (tests と dot file を除く) を 1 つの tar.gz にまとめたもの。" +
  "雛形の .example と manifest の dir は入れ、MCP の経路で働かない Claude Code の部品 (bin/・output-styles/ など) は入れない。" +
  "prepare_runtime が、権限のある人にだけ短い期限の URL を渡す。" +
  PREP_TEXT.cleanup;

/**
 * プラグイン直下の hooks/・agents/・commands/ を MCP の本文に入れない理由の正本 (目録の excluded の reason)。
 * 目録を作る scripts/build-bundles.ts の振り分けと、画面の見本 (web/dev-fixture.ts) がここから読む。どう届けるかの句は ROUTE_TEXT。
 * - hook: pack の runtime.py が hooks install --client claude|codex で Claude Code と Codex の両方に入れる。
 *   Codex に無い event・field・tool の hook は写さない (manifest の hooks.codexUnreachable)
 * - command: 本文の $ARGUMENTS は server が埋める (mcp/local.ts の composeCommand。prompt と get_command が同じものを返す)
 */
export const PLUGIN_DIR_REASON = {
  hook: "Claude Code・Codex が手元で起動する hook で (Codex で動かないものもある)、MCP の本文としては動かない",
  agent: "subagent の定義で、手元の client (Claude Code・Codex) が読んで動かす",
  command: "slash command の定義で、引数を入れた本文を prompt と get_command で手元の client (Claude Code・Codex) に返す (参照ファイルとしては配らない)",
} as const satisfies Partial<Record<ExcludedKind, string>>;

export interface ExcludedEntry {
  /** プラグインの根からの相対。dir 単位のときは末尾が "/"。 */
  path: string;
  kind: ExcludedKind;
  /** なぜ MCP の本文 (get_skill・get_reference) に入れないか。 */
  reason: string;
  via: ExcludedVia;
  /** dir 単位で外したときのファイル数。 */
  files?: number;
}

/** subagent の定義。get_agent(name) で返す。 */
export interface CatalogAgent {
  /** frontmatter の name (= ファイル名の stem)。 */
  name: string;
  description: string;
  /** frontmatter の tools (書いていなければ "")。MCP では強制できないので、案内として出す。 */
  tools: string;
  /** frontmatter の model (書いていなければ "")。 */
  model: string;
  /** 束 `<plugin>/_agents` の "<name>.md"。 */
  file: CatalogFile;
  /** 定義の元のファイル (プラグインの根からの相対。pack の中でも同じ path)。 */
  path: string;
  /** skill の中の agents/ に置いた定義なら、その skill の id。プラグイン直下の agents/ なら持たない。 */
  skill?: string;
  /** get_agent の前に「手元の準備」を付けるか (CatalogSkill.needsRuntime と同じ規則で、本文は定義の全文)。 */
  needsRuntime: boolean;
}

/** slash command。MCP の prompt (名前は name) として出す。 */
export interface CatalogCommand {
  name: string;
  description: string;
  argumentHint: string;
  /** frontmatter の allowed-tools。MCP では強制できないので、案内として出す。 */
  allowedTools: string;
  /**
   * 本文に $ARGUMENTS があるか。prompt はどの command にも任意の引数を持たせる (Claude Code の slash command と同じ)。
   * true なら $ARGUMENTS を引数に置き換え、false なら本文の末尾に「ARGUMENTS: <引数>」を足す。
   */
  usesArguments: boolean;
  /** 束 `<plugin>/_commands` の "<name>.md"。 */
  file: CatalogFile;
  /** prompt の前に「手元の準備」を付けるか (CatalogSkill.needsRuntime と同じ規則で、本文は frontmatter を除いた本文)。 */
  needsRuntime: boolean;
}

/**
 * hooks/hooks.json の 1 件 (scripts/mcp-route.ts の normalizeHooks が正規化したもの)。
 * runtime pack の _plugin-mcp/manifest.json の hooks.claude・hooks.codex は、この一覧から作る。
 */
export interface CatalogHook {
  event: string;
  /** 書いていなければ ""。 */
  matcher: string;
  command: string;
  /** 秒。 */
  timeout?: number;
  async?: boolean;
  asyncRewake?: boolean;
  statusMessage?: string;
  /** Claude Code の権限規則の形の絞り込み (例: "Bash(git *)")。Codex には無い。 */
  if?: string;
  onFailure?: "continue" | "block";
}

/** Codex で動かない (または一部だけ動く) hook。manifest の hooks.codexUnreachable と同じ形。 */
export interface CatalogCodexUnreachable {
  event: string;
  matcher: string;
  command: string;
  /** event: Codex に無い event。tool: matcher の tool が Codex に無い。field: Codex に無い field を使う。 */
  reason: "event" | "tool" | "field";
  /** reason が tool のとき、Codex で当たらない tool の名前。 */
  tools?: string[];
  /** reason が field のとき、Codex に無い field の名前。 */
  fields?: string[];
  /** Codex の hooks に写したか (tool の一部だけが当たらないときは true)。 */
  projected: boolean;
}

/** 手元で動かす部品の配り方 (package-contract.json の mcp_distribution.local_runtime の実効値)。 */
export type CatalogLocalRuntime = { mode: "pack" } | { mode: "off"; reason: string };

/**
 * runtime pack を static assets に置くときの拡張子。URL は `.tar.gz` だが、assets 上の file は `.gz` で終わらせない。
 * `.gz` で終わると、配る側 (vite の dev の sirv など) が `Content-Encoding: gzip` を付け、Worker の fetch が
 * 本文を勝手に展開する。そうなると利用者の手元に届く bytes が目録の sha256 と合わなくなる。
 */
export const RUNTIME_ASSET_EXT = ".pack";

/** URL の path (`/_runtime/<slug>/<sha256>.tar.gz`) を、assets 上の path (`/_runtime/<slug>/<sha256>.pack`) へ写す。 */
export function runtimeAssetPath(urlPath: string): string {
  if (!urlPath.endsWith(".tar.gz")) throw new Error(`runtime pack の path ではありません: ${urlPath}`);
  return `${urlPath.slice(0, -".tar.gz".length)}${RUNTIME_ASSET_EXT}`;
}

/** pack を展開した後に、手元で依存を入れる手順 (manifest の setup と同じ形)。 */
export interface CatalogRuntimeSetup {
  /** 実行する command (sh)。例: "npm ci --ignore-scripts"。 */
  run: string;
  /** 手元に要るコマンド。 */
  needs: string;
  /** pack の根からの相対の dir ("." は根)。 */
  cwd: string;
  /** --ignore-scripts で動かさない lifecycle script の名前 (postinstall など)。利用者に見せる。 */
  skippedScripts: string[];
}

/** runtime pack (プラグインの木の全体をまとめた tar.gz。中身は RUNTIME_PACK_TEXT)。 */
export interface CatalogRuntime {
  /** Worker の配る path: `/_runtime/<slug>/<sha256>.tar.gz`。assets 上の file は runtimeAssetPath で写した名前。 */
  path: string;
  sha256: string;
  bytes: number;
  /** tar に入れたファイル数。 */
  files: number;
  /** 手元に要るコマンド (python3・bash・node・npm など)。 */
  needs: string[];
  /** 展開した後に依存を入れる手順 (package.json の dependencies と npm の lockfile があるときだけ)。 */
  setup: CatalogRuntimeSetup[];
}

export interface PortedScriptMeta {
  /** run_script の script 引数。 */
  id: string;
  /** 元の script (プラグインの根からの相対)。 */
  source: string;
  title: string;
}

/** 目録に載せる、TS に移した script。元の script の sha256 で、TS 版と元のずれ (元だけ直した) を照合できるようにする。 */
export interface CatalogPortedScript extends PortedScriptMeta {
  sourceSha256: string;
}

/**
 * プラグインの全ファイルの届け方の集計。1 件ずつの一覧は build/bundles/routes.json (Worker には同梱しない)。
 * files は byVia の合計と等しい。
 */
export interface CatalogRoutes {
  files: number;
  byVia: Record<RouteVia, number>;
  /** 入口の本文 (SKILL.md・agent・command) が指す path のうち、プラグインに無いか、どの経路でも届かないものの数。 */
  unresolvedRefs: number;
}

/** build/bundles/routes.json の 1 ファイル分。プラグインの根の下の全ファイル (生成物を除く) が、ちょうど 1 行ずつある。 */
export interface RouteFileRow {
  /** プラグインの根からの相対。 */
  path: string;
  kind: RouteKind;
  via: RouteVia;
  /** runtime pack に入れたか (via が body でも、pack を作ったなら同じ path で手元にも届く)。 */
  pack: boolean;
  /** ファイルの bytes の sha256 (hex)。 */
  sha256: string;
  /** MCP の本文に入れなかった理由 (kind が text・via が run_script のときは持たない)。 */
  reason?: string;
  /** skills/<id>/ の下なら、その id。 */
  skill?: string;
  /** subagent の定義なら、get_agent の名前。 */
  agent?: string;
}

/** 入口の本文が指す path で、解けなかったもの。 */
export interface UnresolvedRef {
  /** 指している本文 (プラグインの根からの相対)。 */
  from: string;
  /** 本文に書かれた形。 */
  ref: string;
  /** プラグインの根からの相対に直した path。 */
  target: string;
  /** missing: プラグインに無い。undelivered: あるが、どの経路でも届けない (via が none)。 */
  problem: "missing" | "undelivered";
}

/** build/bundles/routes.json (Worker には同梱しない。照合 (MR-006) と G4 の一覧の根拠)。 */
export interface RoutesDoc {
  schema: 1;
  plugins: { slug: string; files: RouteFileRow[]; unresolvedRefs: UnresolvedRef[] }[];
}

/** 利用者の画面 (/my/<slug>) に出す頼み方の例。skill は MCP の prompt 名 (userInvocable な skill の id)。 */
export interface GuideExample {
  prompt: string;
  skill?: string;
}

/**
 * このプラグインの使い方。package-contract.json の mcp_distribution.guide に書いてあれば source は "contract"、
 * 無ければ skill の説明から作り "derived" (scripts/mcp-guide.ts)。
 */
export interface CatalogGuide {
  source: "contract" | "derived";
  /** このプラグインで何ができるかを 1 行で。 */
  summary: string;
  examples: GuideExample[];
}

export interface CatalogPlugin {
  slug: string;
  name: string;
  description: string;
  version: string;
  skills: CatalogSkill[];
  /** プラグイン直下の共有 text (references/ など)。束は `<plugin>/_plugin`。 */
  shared: CatalogFile[];
  scripts: CatalogPortedScript[];
  excluded: ExcludedEntry[];
  /** 全ファイルの届け方の集計。 */
  routes: CatalogRoutes;
  guide: CatalogGuide;
  agents: CatalogAgent[];
  commands: CatalogCommand[];
  hooks: CatalogHook[];
  /** hooks のうち Codex で動かない (一部だけ動く) もの。 */
  codexUnreachable: CatalogCodexUnreachable[];
  /** 常にある (contract に書いていなければ pack)。 */
  localRuntime: CatalogLocalRuntime;
  /** pack を作らなかったとき (off・配るものが無い) は null。 */
  runtime: CatalogRuntime | null;
}

/** package-contract.json の mcp_distribution.route が excluded で、まるごと MCP に載せなかったプラグイン。 */
export interface CatalogSkippedPlugin {
  slug: string;
  /** mcp_distribution.reason (G4 の一覧と管理の画面に出す)。 */
  reason: string;
}

export interface Catalog {
  plugins: CatalogPlugin[];
  /** 経路から外したプラグイン (slug の順)。plugins には入れないが、黙って消さずにここに残す。 */
  skippedPlugins: CatalogSkippedPlugin[];
  totals: {
    plugins: number;
    skills: number;
    files: number;
    chars: number;
    /** 生成した build/bundles の合計 bytes (非圧縮)。 */
    bundleBytes: number;
    excluded: number;
    /** 作った runtime pack の数と、その合計 bytes (gzip 後)。 */
    runtimePacks: number;
    runtimeBytes: number;
  };
}

export function bundleKey(plugin: string, skillOrShared: string): string {
  return `${plugin}/${skillOrShared}`;
}
