// plugins/ の skill の本文を Worker に同梱する束 (build/bundles/) と、手元で動かす部品の runtime pack (build/public/_runtime/) を作る (T03)。
//
// - 出力は src の外 (build/) に置く。生成物 (他のプラグインの本文) を実装と分け、src を手で書くコードだけにするため。
//
// - skill ごとに 1 つの JS module (`skills/<plugin>/<skill>.js`) にして dynamic import で遅らせる。
//   global scope の評価 (startup 1 秒) に全プラグインの本文を載せないため。
// - プラグイン直下の共有 text (references/ など) は `skills/<plugin>/_plugin.js` にまとめる。
// - subagent の定義 (agents/*.md と skills/<id>/agents/*.md) は `_agents`、slash command (commands/*.md) は `_commands` の束にする。
//   MCP では get_agent と prompt で出す (手元の client (Claude Code・Codex) が読んで動かす)。
// - プラグインの木を 1 回だけ歩き、全ファイルを 1 つずつ classify で振り分ける (本文・run_script・agent・prompt・pack・none)。
//   振り分けの結果は build/bundles/routes.json に 1 ファイル 1 行で書き、目録には届け方ごとの件数 (routes) を載せる。
//   表に無いプラグイン直下の dir は build を止める (知らない部品を、黙って本文に入れない)。
//   振り分けの規則の定数は build/bundles/route-rules.json にも書く (Python の写しが照らす。scripts/route-rules.ts)。
// - .md の頭書き (SKILL.md・agents・commands の YAML) が読めなければ build を止める (scripts/frontmatter.ts)。
// - 入口の本文が指す path のうち解けないものは、プラグインごとの数が基準 (scripts/unresolved-refs-baseline.json) より
//   増えたら build を止める (scripts/refs-ratchet.ts)。
// - hook と、TS 版の無い script は MCP の本文に入れない。local_runtime が pack (既定) なら、プラグインの木を
//   runtime pack (tar.gz) にまとめて static assets に置き、権限のある人にだけ prepare_runtime から渡す。
//   pack の _plugin-mcp/manifest.json に、正規化した hook (Claude Code と Codex の形)・subagent・依存の install の手順を書く。
//   本文に入れなかったものは、理由と届け方 (via) と一緒に catalog の excluded (G4 の一覧) に載せる。
//   TS 版がある script (src/scripts/ported.ts) は外さない。
// - package-contract.json の mcp_distribution.route が excluded のプラグインは、まるごと載せない
//   (束に入れず、目録の skippedPlugins と G4 の一覧に理由を書く)。名前・hook・経路の規則は scripts/mcp-route.ts。
// - 利用者の画面に出す使い方 (guide) は、mcp_distribution.guide があればそれを、無ければ skill の説明から作る
//   (scripts/mcp-guide.ts)。
// - 出力は決定的にする (並びは名前順、時刻を入れない。tar と gzip も同じ bytes になるようにする)。
//
// 使い方: pnpm bundles  (PLUGINS_DIR で plugins/ の場所を変えられる)
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  existsSync,
  lstatSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  realpathSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import path from "node:path";
import { gzipSync } from "node:zlib";
import { parse as parseYaml } from "yaml";
import {
  AGENTS_BUNDLE,
  COMMANDS_BUNDLE,
  EXCLUDED_VIAS,
  PLUGIN_BUNDLE,
  PLUGIN_DIR_REASON,
  ROUTE_TEXT,
  ROUTE_VIAS,
  RUNTIME_PACK_TEXT,
  bundleKey,
  type Catalog,
  type CatalogAgent,
  type CatalogCommand,
  type CatalogFile,
  type CatalogLocalRuntime,
  type CatalogPlugin,
  type CatalogRuntime,
  type CatalogRuntimeSetup,
  type CatalogSkill,
  type CatalogSkippedPlugin,
  type ExcludedEntry,
  type ExcludedVia,
  type FileRef,
  type RouteFileRow,
  type RouteKind,
  type RouteVia,
  type RoutesDoc,
  type UnresolvedRef,
  runtimeAssetPath,
} from "../src/catalog.ts";
import {
  COMMAND_ARGUMENTS_BUDGET,
  RESERVE_CHARS,
  RESERVE_TOKENS,
  RESPONSE_MAX_CHARS,
  RESPONSE_MAX_TOKENS,
  estimateTokens,
  paginate,
} from "../src/mcp/budget.ts";
import { ROUTE_ROW } from "../src/route-table.ts";
import { isPorted, portedScriptsOf } from "../src/scripts/ported.ts";
import { readFrontmatter, skillHead } from "./frontmatter.ts";
import { buildGuide } from "./mcp-guide.ts";
import {
  CODEX_MANIFEST,
  HOOKS_FILE,
  type RuntimePackManifest,
  claudeHookSettings,
  codexHookSettings,
  codexHooksFile,
  extractPathRefs,
  hookEnvOf,
  isSkillAgentsMetadata,
  nameError,
  normalizeHooks,
  promptCollisions,
  readCodexHookMap,
  readMcpRoute,
  usesLocalRoot,
} from "./mcp-route.ts";
import { readRefsBaseline, refsRatchet } from "./refs-ratchet.ts";
import { NPM_LIFECYCLE, NPM_LOCKFILES, PLUGIN_LEVEL_ROWS, PLUGIN_TOP_DIRS, SKIP_DIRS, TEXT_EXT, routeRules } from "./route-rules.ts";
import {
  CODE_EXT,
  DOT_TEMPLATE_RE,
  GENERATED_DIRS,
  GENERATED_FILES,
  PACK_KEEP_TOP_DOT,
  PACK_META_DIR,
  TEST_DIRS,
  UNSUPPORTED_COMPONENTS,
  buildTar,
  packIncludes,
  runtimeNeeds,
  type TarEntry,
} from "./runtime-tar.ts";

const root = path.join(import.meta.dirname, "..");
const pluginsDir = path.resolve(process.env.PLUGINS_DIR ?? path.join(root, "..", "..", "plugins"));
const outDir = path.join(root, "build", "bundles");
/** static assets として配るものの置き場 (vite の publicDir)。runtime pack は `_runtime/<slug>/<sha256>.pack` (URL は .tar.gz)。 */
const publicDir = path.join(root, "build", "public");
const runtimeDir = path.join(publicDir, "_runtime");
/** pack に足す、手元の部品の入口 (hook と subagent を手元の設定に入れる)。 */
const runtimePyPath = path.join(root, "runtime", "runtime.py");
/** Claude Code の hook を Codex へ写す対応表 (規則の表なので、PLUGINS_DIR を変えても repo の正本を読む)。 */
const codexHookMapPath = path.join(root, "..", "..", "plugins", "harness-creator", "references", "codex-hook-map.json");
/** 解けない参照の数の基準 (scripts/refs-ratchet.ts)。PLUGINS_DIR を変えたときは比べない (別の木の数なので)。 */
const refsBaselinePath = path.join(root, "scripts", "unresolved-refs-baseline.json");

/**
 * Worker の大きさの上限は、どの plan でも非圧縮 64MiB。Worker のコードと依存の分を 8MiB 残す。
 * 圧縮後の上限 (Free 3MB・Paid 10MB) は 2026-09-04 になくなった
 * (https://developers.cloudflare.com/changelog/2026-09-04-increased-worker-size-limit/ ・
 * https://developers.cloudflare.com/workers/platform/limits/)。
 * 大きさのほかに残る制約は、global scope の評価 (startup) の 1 秒と、Free の CPU の 1 回の request あたり 10ms。
 * 本文を skill ごとの束にして dynamic import で遅らせるのは、startup のため (冒頭の説明)。
 * レビューの時点で測った dist/plugin_mcp は 196 files・25.15MiB (gzip で 7.2MB)。
 */
export const WORKER_LIMIT_BYTES = 64 * 1024 * 1024;
export const CODE_HEADROOM_BYTES = 8 * 1024 * 1024;
/** static assets の上限 (Free): 1 file 25MiB、1 版 20,000 files。web の画面の分を 1,000 files 残す。 */
export const ASSET_FILE_LIMIT_BYTES = 25 * 1024 * 1024;
export const ASSET_COUNT_LIMIT = 20_000;
export const ASSET_COUNT_HEADROOM = 1_000;

// 振り分けの表 (TEXT_EXT・SKIP_DIRS・PLUGIN_TOP_DIRS など) は scripts/route-rules.ts、種類ごとの行は src/route-table.ts。
// 実行される code の拡張子 (CODE_EXT) は runtime-tar.ts の NEEDS_BY_EXT の key。
/** dot で始まる名前のうち、道具 (git・試験・plugin の build) の設定と分かっているもの。理由の文だけが違う (どちらも配らない)。 */
const TOOL_CONFIG_DOT = new Set([
  ".gitignore", ".gitkeep", ".gitattributes", ".editorconfig", ".coveragerc", ".codex-plugin-overrides.json", ".github",
]);
const ALWAYS_RE = /最初に読む|常に読む|必ず読む|\balways\b/i;

const REASON = {
  test: "試験用のファイルで、利用者には要らない",
  vendor: "依存の置き場 (vendor など) で、skill の本文ではない",
  dotTool: "道具 (git・試験・build) の設定で、利用者には要らない",
  dot: "dot で始まる名前は、秘密や手元の設定になりうるので配らない",
  manifest: "plugin の manifest (名前・版・説明は目録に写す)",
  scriptAttachment: "script の付属ファイル (script と一緒に手元で使う)",
  binary: "text でないファイル (画像など)。MCP の本文には入れない",
  unsupported: (label: string) => `Claude Code の plugin の部品 (${label}) で、MCP の経路では働かない`,
  noManifest: "manifest (.claude-plugin/plugin.json) が無いので、プラグインとして読まない",
};

const sha256Hex = (data: string | Uint8Array) => createHash("sha256").update(data).digest("hex");
const byPath = <T extends { path: string }>(a: T, b: T) => a.path.localeCompare(b.path);

interface WalkedFile {
  /** プラグインの根からの相対 (POSIX)。 */
  rel: string;
  data: Buffer;
  executable: boolean;
}

/**
 * git が無視する (.gitignore など) 未追跡のファイルと dir の、プラグインの根からの相対の集合。dir は末尾に / が付く
 * (git ls-files --directory の形)。手元にだけある生成物 (試験の coverage・取ってきた browser・handoff) を、
 * CI の checkout と同じく束にも pack にも入れないため。追跡しているファイルは無視の規則に合っても配る (git と同じ)。
 * git が無い・repo の外 (PLUGINS_DIR を手元の別の木にしたとき) なら空 (何も外さない)。
 * Python の写しは validate-mcp-route.py の git_ignored。
 */
function gitIgnored(pdir: string): Set<string> {
  const r = spawnSync(
    "git",
    ["-C", pdir, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z", "--", "."],
    { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 },
  );
  if (r.error || r.status !== 0) return new Set();
  return new Set(r.stdout.split("\0").filter((p) => p !== ""));
}

/**
 * プラグインの木を名前順に歩く。生成物 (GENERATED_DIRS・GENERATED_FILES) と git が無視するもの (gitIgnored) は黙って読み飛ばす。
 * symlink は中身を読み (tar の中では普通のファイル)、行き先がプラグインの根の外なら止める (別のプラグインや手元のファイルを配らない)。
 */
function walk(pdir: string, slug: string): WalkedFile[] {
  const rootReal = realpathSync(pdir);
  const inside = (real: string) => real === rootReal || real.startsWith(rootReal + path.sep);
  const ignored = gitIgnored(pdir);
  const out: WalkedFile[] = [];
  const visit = (rel: string, stack: Set<string>) => {
    const full = rel === "" ? pdir : path.join(pdir, rel);
    for (const name of readdirSync(full).sort()) {
      const childRel = rel === "" ? name : `${rel}/${name}`;
      if (ignored.has(childRel) || ignored.has(`${childRel}/`)) continue; // CI の checkout に無いもの
      if (childRel === PACK_META_DIR) throw new Error(`${slug}: ${PACK_META_DIR} は runtime pack の予約の名前です`);
      const childFull = path.join(full, name);
      const real = realpathSync(childFull);
      if (lstatSync(childFull).isSymbolicLink() && !inside(real)) {
        throw new Error(`${slug}: ${childRel} の symlink が、プラグインの外を指しています`);
      }
      const st = statSync(childFull);
      if (st.isDirectory()) {
        if (GENERATED_DIRS.has(name) || stack.has(real)) continue; // 生成物と、symlink の輪
        visit(childRel, new Set([...stack, real]));
      } else if (st.isFile() && !GENERATED_FILES.has(name)) {
        out.push({ rel: childRel, data: readFileSync(childFull), executable: (st.mode & 0o111) !== 0 });
      }
    }
  };
  visit("", new Set([rootReal]));
  return out;
}

function scriptReason(text: string, file: string): string {
  if (file.endsWith(".sh") || /subprocess|os\.system|\bgit\b|execSync|execFile|spawn|Popen/.test(text)) {
    return "git や外部コマンドを呼ぶので、利用者の手元で動かす";
  }
  if (/urllib|requests\.|fetch\(|http\.client|socket/.test(text)) {
    return "外部へ通信するので、Worker の予算と方針の外 (手元で動かす)";
  }
  if (/open\(|Path\(|read_text|write_text|os\.walk|glob|readFileSync|writeFileSync|listdir|shutil|os\.path|sys\.stdin|argparse/.test(text)) {
    return "手元のファイルを読み書きするので、利用者の手元で動かす";
  }
  return "純粋な計算だが、TS 版とパリティ試験がまだ無い";
}

/** 1 ファイルの振り分け。via が無ければ、pack に入れたかで pack か none に決める。 */
interface Rule {
  kind: RouteKind;
  via?: RouteVia;
  reason?: string;
  /** G4 の一覧で dir 単位にまとめるときの dir (プラグインの根からの相対、末尾 "/")。 */
  group?: string;
  /** kind が text のとき、入れる束 (skill の id か PLUGIN_BUNDLE)。 */
  bundle?: string;
}

const dirOf = (parts: readonly string[], i: number) => `${parts.slice(0, i + 1).join("/")}/`;

/**
 * 1 ファイル (プラグインの根からの相対) の種類と届け方を決める。判定の順:
 * 1. Claude Code の部品で MCP では働かないもの (UNSUPPORTED_COMPONENTS)、top の manifest の dir
 * 2. いちばん外側の tests/・vendor/・dot で始まる dir (どの深さでも。hooks/ の中でも先に効く)
 * 3. dot で始まるファイル (雛形の .example は除く)
 * 4. プラグイン直下の hooks/・agents/・commands/
 * 5. skills/<id>/ と、表 (PLUGIN_TOP_DIRS) にある dir と、直下のファイル: 拡張子で script・本文・binary に分ける
 */
function classify(slug: string, rel: string, data: Buffer): Rule {
  const parts = rel.split("/");
  const top = parts[0]!;
  const name = parts.at(-1)!;
  const nested = parts.length > 1;
  if (Object.hasOwn(UNSUPPORTED_COMPONENTS, top)) {
    return { kind: "other", via: "none", reason: REASON.unsupported(UNSUPPORTED_COMPONENTS[top]!), ...(nested ? { group: `${top}/` } : {}) };
  }
  if (nested && PACK_KEEP_TOP_DOT.has(top)) return { kind: "other", reason: REASON.manifest, group: `${top}/` };
  for (let i = 0; i < parts.length - 1; i++) {
    const p = parts[i]!;
    if (TEST_DIRS.has(p)) return { kind: "test", reason: REASON.test, group: dirOf(parts, i) };
    if (SKIP_DIRS.has(p)) return { kind: "other", reason: REASON.vendor, group: dirOf(parts, i) };
    if (p.startsWith(".")) return { kind: "other", reason: TOOL_CONFIG_DOT.has(p) ? REASON.dotTool : REASON.dot, group: dirOf(parts, i) };
  }
  if (name.startsWith(".") && !DOT_TEMPLATE_RE.test(name)) {
    return { kind: "other", via: "none", reason: TOOL_CONFIG_DOT.has(name) ? REASON.dotTool : REASON.dot };
  }
  // 直下の部品の dir (src/route-table.ts の plugin_level_dir)。via が null の行 (hook) は、pack に入れたかで決める。
  const level = nested ? PLUGIN_LEVEL_ROWS.get(top) : undefined;
  if (level) {
    const reason = Object.hasOwn(PLUGIN_DIR_REASON, level.kind) ? PLUGIN_DIR_REASON[level.kind as keyof typeof PLUGIN_DIR_REASON] : undefined;
    if (reason === undefined) throw new Error(`src/catalog.ts の PLUGIN_DIR_REASON に ${level.kind} の理由がありません (${top}/ の部品)`);
    return { kind: level.kind, reason, group: `${top}/`, ...(level.via ? { via: level.via } : {}) };
  }
  let bundle = PLUGIN_BUNDLE;
  if (top === "skills") {
    if (parts.length === 2) throw new Error(`${slug}: skills/ の直下にはファイルを置けません (${rel})。skill ごとの dir に入れてください`);
    const problem = nameError("skill", parts[1]!);
    if (problem) throw new Error(`${slug}: ${problem}`);
    bundle = parts[1]!;
  } else if (nested && !PLUGIN_TOP_DIRS.has(top)) {
    throw new Error(
      `${slug}: プラグイン直下の dir ${top}/ は、MCP の経路の表 (route-rules.ts の PLUGIN_TOP_DIRS) にありません。` +
        "中身を本文として配ってよいなら表に足し、Claude Code の部品なら runtime-tar.ts の UNSUPPORTED_COMPONENTS に足してください",
    );
  }
  const ext = path.extname(rel).toLowerCase();
  if (CODE_EXT.has(ext)) {
    if (isPorted(slug, rel)) return { kind: "script", via: "run_script" };
    return { kind: "script", reason: scriptReason(data.toString("utf8"), rel) };
  }
  const scriptsIdx = parts.indexOf("scripts");
  if (scriptsIdx !== -1 && scriptsIdx < parts.length - 1) {
    return { kind: "script", reason: REASON.scriptAttachment, group: dirOf(parts, scriptsIdx) };
  }
  if (!TEXT_EXT.has(ext)) return { kind: "binary", reason: REASON.binary };
  return { kind: "text", via: "body", bundle };
}

/** resource-map.yaml の中から {file|path, read_when|when|when_to_read} の組をすべて拾う。 */
function resourceEntries(node: unknown, out: { file: string; when: string }[] = []) {
  if (Array.isArray(node)) for (const n of node) resourceEntries(n, out);
  else if (node && typeof node === "object") {
    const o = node as Record<string, unknown>;
    const file = typeof o.file === "string" ? o.file : typeof o.path === "string" ? o.path : undefined;
    const when = [o.read_when, o.when, o.when_to_read].find((w) => typeof w === "string") as string | undefined;
    if (file && when) out.push({ file, when });
    for (const v of Object.values(o)) resourceEntries(v, out);
  }
  return out;
}

function toCatalogFile(p: string, text: string): CatalogFile {
  return { path: p, chars: text.length, tokens: estimateTokens(text), pages: paginate(text), sha256: sha256Hex(text) };
}

/** frontmatter を除いた本文。 */
function stripFrontmatter(text: string): string {
  const m = /^---\r?\n[\s\S]*?\r?\n---[ \t]*(?:\r?\n|$)/.exec(text);
  return m ? text.slice(m[0].length).replace(/^\r?\n/, "") : text;
}

/** frontmatter の値を 1 行の文字列にする (配列は ", " でつなぐ。無ければ "")。 */
function fmString(v: unknown): string {
  if (typeof v === "string") return v.replace(/\s+/g, " ").trim();
  if (Array.isArray(v)) return v.filter((x): x is string => typeof x === "string").join(", ");
  return "";
}

interface MdItem {
  name: string;
  /** プラグインの根からの相対。 */
  path: string;
  text: string;
  fm: Record<string, unknown>;
}

/**
 * agents/ か commands/ (dir はプラグインの根からの相対) の .md を名前順に読む。名前 (ファイル名の stem) は prompt 名と
 * get_agent の引数にそのまま入るので、名前の規則 (nameError) に合わなければ止め、frontmatter の name と違っても止める。
 * skills/<id>/agents/openai.yaml (Codex の skill metadata。isSkillAgentsMetadata) だけは agent ではないので読み飛ばす。
 */
function readMdDir(pdir: string, dir: string, slug: string, kind: "agent" | "command"): MdItem[] {
  const full = path.join(pdir, dir);
  if (!existsSync(full)) return [];
  const out: MdItem[] = [];
  for (const file of readdirSync(full).sort()) {
    if (file.startsWith(".")) continue; // dot は classify が G4 の一覧に載せる
    const isFile = statSync(path.join(full, file)).isFile();
    if (isFile && isSkillAgentsMetadata(dir, file)) continue; // 本文として skill の束に入る (classify)
    if (!isFile || !file.endsWith(".md")) {
      throw new Error(`${slug}: ${dir}/ には .md のファイルだけを置きます (${file})`);
    }
    const name = file.slice(0, -".md".length);
    const problem = nameError(kind, name);
    if (problem) throw new Error(`${slug}: ${dir}/${file}: ${problem}`);
    const text = readFileSync(path.join(full, file), "utf8");
    const fm = readFrontmatter(text, `${slug}: ${dir}/${file}`);
    if (fm.name !== undefined && fm.name !== name) {
      throw new Error(`${slug}: ${dir}/${file} の frontmatter の name (${String(fm.name)}) を、ファイル名と同じにしてください`);
    }
    out.push({ name, path: `${dir}/${file}`, text, fm });
  }
  return out;
}

/**
 * pack に入る package.json から、展開した後に依存を入れる手順を作る。dependencies が空なら要らない。
 * lockfile が無いと入れる版が決まらない (手元ごとに違う版が入る) ので、build を止める。
 */
function detectSetup(slug: string, files: Map<string, WalkedFile>): CatalogRuntimeSetup[] {
  const out: CatalogRuntimeSetup[] = [];
  for (const [rel, f] of files) {
    if (path.posix.basename(rel) !== "package.json" || !packIncludes(rel)) continue;
    let doc: unknown;
    try {
      doc = JSON.parse(f.data.toString("utf8"));
    } catch {
      throw new Error(`${slug}: ${rel} を JSON として読めません`);
    }
    const o = (doc ?? {}) as Record<string, unknown>;
    const deps = o.dependencies;
    if (typeof deps !== "object" || deps === null || Object.keys(deps).length === 0) continue;
    const dir = path.posix.dirname(rel);
    const lock = NPM_LOCKFILES.find((l) => files.has(dir === "." ? l : `${dir}/${l}`));
    if (!lock) {
      throw new Error(
        `${slug}: ${rel} に dependencies があるのに、隣に package-lock.json がありません。` +
          "手元で入れる版が決まらないので、npm install で lockfile を作って一緒に置いてください",
      );
    }
    const scripts = typeof o.scripts === "object" && o.scripts !== null ? (o.scripts as Record<string, unknown>) : {};
    out.push({
      run: "npm ci --ignore-scripts",
      needs: "npm",
      cwd: dir,
      skippedScripts: NPM_LIFECYCLE.filter((s) => typeof scripts[s] === "string"),
    });
  }
  return out.sort((a, b) => a.cwd.localeCompare(b.cwd));
}

/** pack の tar.gz を作って build/public/_runtime/ に置く。gzip の header の OS は 255 (不明) にそろえ、OS が違っても同じ sha にする。 */
function writeRuntimePack(entries: TarEntry[], manifest: RuntimePackManifest, needs: string[]): CatalogRuntime {
  const { slug } = manifest;
  const meta: TarEntry[] = [
    { path: `${PACK_META_DIR}/runtime.py`, data: readFileSync(runtimePyPath), mode: 0o755 },
    { path: `${PACK_META_DIR}/manifest.json`, data: Buffer.from(`${JSON.stringify(manifest, null, 2)}\n`), mode: 0o644 },
  ];
  const gz = gzipSync(buildTar([...entries, ...meta]), { level: 9 });
  gz[9] = 255;
  if (gz.length > ASSET_FILE_LIMIT_BYTES) {
    throw new Error(`${slug}: runtime pack が ${(gz.length / 1048576).toFixed(1)}MiB で、static assets の 1 file の上限 25MiB を超えます`);
  }
  const sha256 = sha256Hex(gz);
  const urlPath = `/_runtime/${slug}/${sha256}.tar.gz`;
  mkdirSync(path.join(runtimeDir, slug), { recursive: true });
  // assets 上の名前は .gz で終わらせない (catalog.ts の RUNTIME_ASSET_EXT)。
  writeFileSync(path.join(publicDir, runtimeAssetPath(urlPath)), gz);
  return { path: urlPath, sha256, bytes: gz.length, files: entries.length + meta.length, needs, setup: manifest.setup };
}

/** 1 ファイルの振り分けの途中の形 (via は pack の中身が決まってから付ける)。 */
type Draft = Omit<RouteFileRow, "via" | "pack"> & { via?: RouteVia; group?: string };

/** routes の行を G4 の一覧 (excluded) にまとめる。本文 (body) と run_script は載せない (届いている)。 */
function toExcluded(rows: readonly (RouteFileRow & { group?: string })[]): ExcludedEntry[] {
  const groups = new Map<string, ExcludedEntry>();
  for (const r of rows) {
    if (r.via === "body" || r.via === "run_script" || r.kind === "text") continue;
    const at = r.group ?? r.path;
    const key = [at, r.kind, r.via, r.reason ?? ""].join("\0");
    const e = groups.get(key);
    if (e) e.files = (e.files ?? 0) + 1;
    else {
      groups.set(key, {
        path: at,
        kind: r.kind,
        reason: r.reason ?? "",
        via: r.via as ExcludedVia,
        ...(r.group ? { files: 1 } : {}),
      });
    }
  }
  const viaRank = (v: ExcludedVia) => EXCLUDED_VIAS.indexOf(v);
  return [...groups.values()].sort((a, b) => byPath(a, b) || a.kind.localeCompare(b.kind) || viaRank(a.via) - viaRank(b.via));
}

/**
 * 入口の本文 (SKILL.md・agent・command) が指す path を、プラグインのファイルに当てる。解けないものだけを返す。
 * - `${CLAUDE_PLUGIN_ROOT}/…` はプラグインの根、`${CLAUDE_SKILL_DIR}/…` は skill の dir から読む。
 * - 変数の無い相対 path は、skill の本文なら skill の dir、次にプラグインの根から読む。
 *   プラグイン直下の agent と command は自分の skill の dir を持たないので、根の次に各 skill の dir から読む。
 */
function unresolvedRefsOf(
  sources: readonly { from: string; text: string; skillDir?: string }[],
  rows: ReadonlyMap<string, RouteFileRow>,
  skillDirs: readonly string[],
): UnresolvedRef[] {
  const paths = [...rows.keys()];
  const delivered = (target: string): boolean | undefined => {
    const exact = rows.get(target);
    if (exact) return exact.via !== "none";
    const under = paths.filter((p) => p.startsWith(`${target.replace(/\/$/, "")}/`));
    if (under.length === 0) return undefined;
    return under.some((p) => rows.get(p)!.via !== "none");
  };
  const out: UnresolvedRef[] = [];
  for (const s of sources) {
    for (const r of extractPathRefs(s.text)) {
      const bases =
        r.base === "plugin" ? [""] : s.skillDir ? [s.skillDir, ...(r.base === "relative" ? [""] : [])] : ["", ...skillDirs];
      let problem: UnresolvedRef["problem"] | null = "missing";
      let target = path.posix.normalize(r.ref).replace(/\/$/, "");
      for (const b of bases) {
        const t = path.posix.normalize(b === "" ? r.ref : `${b}/${r.ref}`).replace(/\/$/, "");
        const d = delivered(t);
        if (d === undefined) continue;
        target = t;
        problem = d ? null : "undelivered";
        break;
      }
      if (problem) out.push({ from: s.from, ref: r.ref, target, problem });
    }
  }
  return out;
}

function main() {
  if (!existsSync(pluginsDir)) throw new Error(`plugins/ が見つかりません: ${pluginsDir}`);
  const codexMap = readCodexHookMap(readFileSync(codexHookMapPath, "utf8"));
  rmSync(path.join(outDir, "skills"), { recursive: true, force: true });
  mkdirSync(path.join(outDir, "skills"), { recursive: true });
  rmSync(runtimeDir, { recursive: true, force: true });
  mkdirSync(runtimeDir, { recursive: true });

  const plugins: CatalogPlugin[] = [];
  const skippedPlugins: CatalogSkippedPlugin[] = [];
  const routesDoc: RoutesDoc = { schema: 1, plugins: [] };
  const loaders: string[] = [];
  let bundleBytes = 0;
  let runtimeBytes = 0;
  let runtimePacks = 0;
  const writeOut = (rel: string, body: string) => {
    const full = path.join(outDir, rel);
    mkdirSync(path.dirname(full), { recursive: true });
    writeFileSync(full, body);
    bundleBytes += Buffer.byteLength(body);
  };
  const writeBundle = (plugin: string, name: string, files: Map<string, string>) => {
    const obj = Object.fromEntries([...files].sort(([a], [b]) => a.localeCompare(b)));
    const rel = `skills/${plugin}/${name}.js`;
    writeOut(rel, `export default ${JSON.stringify(obj)};\n`);
    loaders.push(`  ${JSON.stringify(bundleKey(plugin, name))}: () => import("./${rel}"),`);
  };

  for (const slug of readdirSync(pluginsDir).sort()) {
    const pdir = path.join(pluginsDir, slug);
    const manifestPath = path.join(pdir, ".claude-plugin", "plugin.json");
    if (!existsSync(manifestPath)) {
      // dir なら目録の skippedPlugins に残す (黙って読み飛ばさない)。plugins/ 直下のファイルと dot で始まる名前は部品ではない。
      if (!slug.startsWith(".") && statSync(pdir).isDirectory()) skippedPlugins.push({ slug, reason: REASON.noManifest });
      continue;
    }
    const slugProblem = nameError("plugin", slug);
    if (slugProblem) throw new Error(slugProblem);
    const manifest = JSON.parse(readFileSync(manifestPath, "utf8")) as Record<string, unknown>;
    const contractPath = path.join(pdir, "references", "package-contract.json");
    const route = readMcpRoute(existsSync(contractPath) ? readFileSync(contractPath, "utf8") : undefined, slug);
    if (route.route === "excluded") {
      skippedPlugins.push({ slug, reason: route.reason });
      continue;
    }

    // 1. 全ファイルを 1 回だけ歩いて振り分ける。本文の text は束ごとに分けて持つ。
    const walked = walk(pdir, slug);
    const walkedByPath = new Map(walked.map((f) => [f.rel, f]));
    const drafts: Draft[] = [];
    const shared = new Map<string, string>();
    const skillTexts = new Map<string, Map<string, string>>();
    for (const f of walked) {
      const rule = classify(slug, f.rel, f.data);
      const skill = f.rel.startsWith("skills/") ? f.rel.split("/")[1]! : undefined;
      drafts.push({
        path: f.rel,
        kind: rule.kind,
        sha256: sha256Hex(f.data),
        ...(rule.via ? { via: rule.via } : {}),
        ...(rule.reason ? { reason: rule.reason } : {}),
        ...(rule.group ? { group: rule.group } : {}),
        ...(skill ? { skill } : {}),
      });
      if (rule.kind !== "text") continue;
      const text = f.data.toString("utf8");
      if (rule.bundle === PLUGIN_BUNDLE) shared.set(f.rel, text);
      else {
        const files = skillTexts.get(rule.bundle!) ?? new Map<string, string>();
        files.set(f.rel.slice(`skills/${rule.bundle}/`.length), text);
        skillTexts.set(rule.bundle!, files);
      }
    }
    const draftByPath = new Map(drafts.map((d) => [d.path, d]));

    // 2. skill の dir は、どれも SKILL.md を持つ (持たない dir は、本文が届いても入口が無い)。
    const sdir = path.join(pdir, "skills");
    const skillIds = existsSync(sdir) ? readdirSync(sdir).sort().filter((s) => statSync(path.join(sdir, s)).isDirectory()) : [];
    for (const id of skillIds) {
      if (!skillTexts.get(id)?.has("SKILL.md")) throw new Error(`${slug}: skills/${id}/ に SKILL.md がありません`);
    }

    // 3. subagent の定義 (プラグイン直下と skill の中) と slash command。
    const agentItems: (MdItem & { skill?: string })[] = readMdDir(pdir, "agents", slug, "agent");
    for (const id of skillIds) {
      for (const a of readMdDir(pdir, `skills/${id}/agents`, slug, "agent")) agentItems.push({ ...a, skill: id });
    }
    const agentAt = new Map<string, string>();
    for (const a of agentItems) {
      const prev = agentAt.get(a.name);
      if (prev) throw new Error(`${slug}: agent ${a.name} が ${prev} と ${a.path} の 2 か所にあります (get_agent の名前がぶつかります)`);
      agentAt.set(a.name, a.path);
      draftByPath.get(a.path)!.agent = a.name;
    }
    const commandItems = readMdDir(pdir, "commands", slug, "command");
    const collisions = promptCollisions(skillIds, commandItems.map((c) => c.name));
    if (collisions.length > 0) {
      throw new Error(`${slug}: commands/ の ${collisions.join("・")} が skill と同じ名前です (MCP の prompt 名がぶつかります)`);
    }

    // 4. hook (正規化は mcp-route.ts の normalizeHooks の 1 か所だけ)。Codex は manifest の hooks が指すファイルを読む
    //    (書いていなければ hooks/hooks.json)。違うファイルを指すなら、Codex へはそのファイルの hook を写す。
    const hooksJson = walkedByPath.get(HOOKS_FILE);
    const hooks = hooksJson ? normalizeHooks(hooksJson.data.toString("utf8"), slug) : [];
    const codexFile = codexHooksFile(walkedByPath.get(CODEX_MANIFEST)?.data.toString("utf8"), slug);
    let codexHooks = hooks;
    if (codexFile !== HOOKS_FILE) {
      const file = walkedByPath.get(codexFile);
      if (!file) throw new Error(`${slug}: ${CODEX_MANIFEST} の hooks が指す ${codexFile} がありません`);
      codexHooks = normalizeHooks(file.data.toString("utf8"), slug, codexFile);
    }
    const codex = codexHookSettings(codexHooks, codexMap);
    // 手元で動かす hook (Claude Code と Codex のどちらかに写すもの)。pack を作るか・依存・環境変数は、両方の command で決める。
    const localHooks = codexHooks === hooks ? hooks : [...hooks, ...codexHooks];

    // 5. runtime pack を作るか。手元で動かす部品 (hook・TS 版の無い script・手元の dir を使う本文・依存) があるときだけ。
    const localRuntime: CatalogLocalRuntime = route.localRuntime ?? { mode: "pack" };
    const version = typeof manifest.version === "string" ? manifest.version : "0.0.0";
    const unported = drafts.filter((d) => d.kind === "script" && d.via === undefined && CODE_EXT.has(path.extname(d.path).toLowerCase())).map((d) => d.path);
    const commandBodies = new Map(commandItems.map((c) => [c.name, stripFrontmatter(c.text)]));
    const bodyTexts = [...shared.values(), ...[...skillTexts.values()].flatMap((m) => [...m.values()]), ...agentItems.map((a) => a.text), ...commandBodies.values()];
    const setup = localRuntime.mode === "pack" ? detectSetup(slug, walkedByPath) : [];
    let runtime: CatalogRuntime | null = null;
    let packed: Set<string> | null = null;
    const wantsPack =
      localHooks.length > 0 || drafts.some((d) => d.kind === "hook") || unported.length > 0 || setup.length > 0 || bodyTexts.some(usesLocalRoot);
    if (localRuntime.mode === "pack" && wantsPack) {
      const entries: TarEntry[] = walked
        .filter((f) => packIncludes(f.rel))
        .map((f) => ({ path: f.rel, data: f.data, mode: f.executable ? 0o755 : 0o644 }));
      packed = new Set(entries.map((e) => e.path));
      const packManifest: RuntimePackManifest = {
        schema: 1,
        slug,
        version,
        hooks: { claude: claudeHookSettings(hooks), codex: codex.settings, codexUnreachable: codex.unreachable },
        hookEnv: hookEnvOf(localHooks),
        agents: agentItems.map((a) => ({
          name: a.name,
          description: fmString(a.fm.description),
          tools: fmString(a.fm.tools),
          model: fmString(a.fm.model),
          path: a.path,
          ...(a.skill ? { skill: a.skill } : {}),
        })),
        setup,
      };
      const needs = runtimeNeeds(unported, localHooks.map((h) => h.command), setup.map((s) => s.needs));
      runtime = writeRuntimePack(entries, packManifest, needs);
      runtimeBytes += runtime.bytes;
      runtimePacks++;
    }
    const needsRuntime = (body: string) => runtime !== null && (localHooks.length > 0 || usesLocalRoot(body));

    // 6. 届け方を決める (決まっていないものは、pack に入れたかで pack か none)。
    const rows: (RouteFileRow & { group?: string })[] = drafts.map((d) => {
      const pack = packed?.has(d.path) ?? false;
      return { ...d, via: d.via ?? (pack ? "pack" : "none"), pack };
    });
    const rowByPath = new Map(rows.map((r) => [r.path, r]));
    for (const p of packed ?? []) if (!rowByPath.has(p)) throw new Error(`${slug}: pack の ${p} が、経路の一覧にありません`);

    // 7. skill ごとの目録と束。
    /** プラグインの根からの相対 path を、どの束のどのファイルかに直す。 */
    const resolveRef = (pluginRel: string): FileRef | undefined => {
      const norm = path.posix.normalize(pluginRel);
      if (norm.startsWith("..")) return undefined;
      const m = /^skills\/([^/]+)\/(.+)$/.exec(norm);
      if (m) return skillTexts.get(m[1]!)?.has(m[2]!) ? { bundle: bundleKey(slug, m[1]!), path: m[2]! } : undefined;
      return shared.has(norm) ? { bundle: bundleKey(slug, PLUGIN_BUNDLE), path: norm } : undefined;
    };
    const lookupText = (ref: FileRef) => {
      const [, name] = ref.bundle.split("/") as [string, string];
      return name === PLUGIN_BUNDLE ? shared.get(ref.path)! : skillTexts.get(name)!.get(ref.path)!;
    };
    const skills: CatalogSkill[] = [];
    for (const id of skillIds) {
      const files = skillTexts.get(id)!;
      const skillMd = files.get("SKILL.md")!;
      const where = `${slug}: skills/${id}/SKILL.md`;
      const fm = readFrontmatter(skillMd, where);
      const always: FileRef[] = [];
      const rmText = files.get("references/resource-map.yaml");
      if (rmText !== undefined) {
        let doc: unknown;
        try {
          doc = parseYaml(rmText, { uniqueKeys: false });
        } catch {
          doc = undefined;
        }
        for (const e of resourceEntries(doc)) {
          if (!ALWAYS_RE.test(e.when)) continue;
          const ref = resolveRef(path.posix.join("skills", id, "references", e.file.trim()));
          if (ref && !always.some((a) => a.bundle === ref.bundle && a.path === ref.path)) always.push(ref);
        }
      }
      // get_skill の応答に何を同梱するかを、予算に沿って決める。
      let tokens = RESERVE_TOKENS;
      let chars = RESERVE_CHARS;
      const skillFile = toCatalogFile("SKILL.md", skillMd);
      const firstPage = skillMd.slice(0, skillFile.pages[1] ?? skillMd.length);
      tokens += estimateTokens(firstPage);
      chars += firstPage.length;
      const inline: FileRef[] = [];
      const overflow: FileRef[] = [];
      for (const ref of always) {
        const t = lookupText(ref);
        const extra = estimateTokens(t) + 40;
        if (skillFile.pages.length === 1 && tokens + extra <= RESPONSE_MAX_TOKENS && chars + t.length + 200 <= RESPONSE_MAX_CHARS) {
          inline.push(ref);
          tokens += extra;
          chars += t.length + 200;
        } else {
          overflow.push(ref);
        }
      }
      skills.push({
        id,
        ...skillHead(fm, id, where),
        bundle: bundleKey(slug, id),
        files: [...files].sort(([a], [b]) => a.localeCompare(b)).map(([p, t]) => toCatalogFile(p, t)),
        always,
        inline,
        overflow,
        context: fmString(fm.context),
        agent: fmString(fm.agent),
        allowedTools: fmString(fm["allowed-tools"]),
        needsRuntime: needsRuntime([skillMd, ...inline.map(lookupText)].join("\n")),
      });
      writeBundle(slug, id, files);
    }
    writeBundle(slug, PLUGIN_BUNDLE, shared);

    // subagent の定義: 全文 (frontmatter 込み) を get_agent で出す。
    const agents: CatalogAgent[] = [];
    const agentFiles = new Map<string, string>();
    for (const a of [...agentItems].sort((x, y) => x.name.localeCompare(y.name))) {
      agents.push({
        name: a.name,
        description: fmString(a.fm.description),
        tools: fmString(a.fm.tools),
        model: fmString(a.fm.model),
        file: toCatalogFile(`${a.name}.md`, a.text),
        path: a.path,
        ...(a.skill ? { skill: a.skill } : {}),
        needsRuntime: needsRuntime(a.text),
      });
      agentFiles.set(`${a.name}.md`, a.text);
    }
    if (agentFiles.size > 0) writeBundle(slug, AGENTS_BUNDLE, agentFiles);

    // slash command: 本文 (frontmatter を除く) を MCP の prompt で出す。prompt は 1 回で返すので、予算に収まらなければ止める。
    const commands: CatalogCommand[] = [];
    const commandFiles = new Map<string, string>();
    for (const c of commandItems) {
      const body = commandBodies.get(c.name)!;
      const argSlots = body.split("$ARGUMENTS").length - 1;
      // $ARGUMENTS が無くても、引数は末尾の「ARGUMENTS: …」に入るので、引数の分はどの command にも取っておく。
      if (
        body.length + RESERVE_CHARS + COMMAND_ARGUMENTS_BUDGET > RESPONSE_MAX_CHARS ||
        estimateTokens(body) + RESERVE_TOKENS + COMMAND_ARGUMENTS_BUDGET > RESPONSE_MAX_TOKENS
      ) {
        throw new Error(`${slug}: commands/${c.name}.md が MCP の prompt の予算 (1 回の応答) に収まりません`);
      }
      commands.push({
        name: c.name,
        description: fmString(c.fm.description),
        argumentHint: fmString(c.fm["argument-hint"]),
        allowedTools: fmString(c.fm["allowed-tools"]),
        usesArguments: argSlots > 0,
        file: toCatalogFile(`${c.name}.md`, body),
        needsRuntime: needsRuntime(body),
      });
      commandFiles.set(`${c.name}.md`, body);
    }
    if (commandFiles.size > 0) writeBundle(slug, COMMANDS_BUNDLE, commandFiles);

    // 8. 入口の本文が指す path が、どれかの経路で届くか。
    const unresolved = unresolvedRefsOf(
      [
        ...skillIds.map((id) => ({ from: `skills/${id}/SKILL.md`, text: skillTexts.get(id)!.get("SKILL.md")!, skillDir: `skills/${id}` })),
        ...agentItems.map((a) => ({ from: a.path, text: a.text, ...(a.skill ? { skillDir: `skills/${a.skill}` } : {}) })),
        ...commandItems.map((c) => ({ from: c.path, text: commandBodies.get(c.name)! })),
      ],
      rowByPath,
      skillIds.map((id) => `skills/${id}`),
    );

    // 移植した script は、元の sha256 を持つ (元だけ直したずれを照合で見つける)。
    const scripts = portedScriptsOf(slug).map((s) => {
      const src = walkedByPath.get(s.source);
      if (!src) throw new Error(`${slug}: TS に移した script の元 ${s.source} がありません (src/scripts/ported.ts を直してください)`);
      return { ...s, sourceSha256: sha256Hex(src.data) };
    });

    const byVia = Object.fromEntries(ROUTE_VIAS.map((v) => [v, 0])) as Record<RouteVia, number>;
    for (const r of rows) byVia[r.via]++;
    const description = typeof manifest.description === "string" ? manifest.description : "";
    plugins.push({
      slug,
      name: typeof manifest.name === "string" ? manifest.name : slug,
      description,
      version,
      skills,
      shared: [...shared].sort(([a], [b]) => a.localeCompare(b)).map(([p, t]) => toCatalogFile(p, t)),
      scripts,
      excluded: toExcluded(rows),
      routes: { files: rows.length, byVia, unresolvedRefs: unresolved.length },
      // 例が指す skill が無い・利用者が呼べないときは、ここで止める (画面に、押しても動かない頼み方を出さない)。
      guide: buildGuide(slug, description, skills, route.guide),
      agents,
      commands,
      hooks,
      codexUnreachable: codex.unreachable,
      localRuntime,
      runtime,
    });
    routesDoc.plugins.push({
      slug,
      files: rows.sort(byPath).map(({ group: _group, ...r }) => r),
      unresolvedRefs: unresolved,
    });
  }

  writeOut(
    "loaders.js",
    `// 生成物 (pnpm bundles)。束ごとに dynamic import する。\nexport const loaders = {\n${loaders.join("\n")}\n};\n`,
  );
  writeOut(
    "loaders.d.ts",
    "export declare const loaders: Record<string, () => Promise<{ default: Record<string, string> }>>;\n",
  );
  writeOut(
    "catalog.d.ts",
    'import type { Catalog } from "../../src/catalog.ts";\ndeclare const catalog: Catalog;\nexport default catalog;\n',
  );

  const totals: Catalog["totals"] = {
    plugins: plugins.length,
    skills: plugins.reduce((n, p) => n + p.skills.length, 0),
    files: plugins.reduce((n, p) => n + p.shared.length + p.skills.reduce((m, s) => m + s.files.length, 0), 0),
    chars: plugins.reduce(
      (n, p) => n + p.shared.reduce((m, f) => m + f.chars, 0) + p.skills.reduce((m, s) => m + s.files.reduce((k, f) => k + f.chars, 0), 0),
      0,
    ),
    bundleBytes: 0,
    excluded: plugins.reduce((n, p) => n + p.excluded.length, 0),
    runtimePacks,
    runtimeBytes,
  };
  // catalog.js 自身の大きさも数に入れる (書く前の見積りで十分: 数字の桁が変わる程度)。
  const draft = `export default ${JSON.stringify({ plugins, skippedPlugins, totals })};\n`;
  totals.bundleBytes = bundleBytes + Buffer.byteLength(draft);
  writeOut("catalog.js", `export default ${JSON.stringify({ plugins, skippedPlugins, totals } satisfies Catalog)};\n`);
  writeOut("g4-excluded.md", renderG4(plugins, skippedPlugins, routesDoc));
  // 1 ファイル 1 行の一覧は Worker に同梱しない (import しないので、同梱物の大きさにも数えない)。
  writeFileSync(path.join(outDir, "routes.json"), `${JSON.stringify(routesDoc, null, 1)}\n`);
  // 規則の定数 (Python の写しが照らす。scripts/route-rules.ts)。Worker は import しないので、同梱物の大きさに数えない。
  writeFileSync(path.join(outDir, "route-rules.json"), `${JSON.stringify(routeRules(), null, 1)}\n`);

  if (runtimePacks + ASSET_COUNT_HEADROOM > ASSET_COUNT_LIMIT) {
    throw new Error(`runtime pack が ${runtimePacks} 個で、static assets の 1 版の上限 (20,000 files) に近すぎます`);
  }
  if (totals.bundleBytes > WORKER_LIMIT_BYTES - CODE_HEADROOM_BYTES) {
    throw new Error(
      `同梱物が ${(totals.bundleBytes / 1048576).toFixed(1)}MiB で、Worker の上限 64MiB からコードの分 8MiB を引いた値を超えます`,
    );
  }
  const unresolved = routesDoc.plugins.flatMap((p) => p.unresolvedRefs);
  const count = (problem: UnresolvedRef["problem"]) => unresolved.filter((u) => u.problem === problem).length;
  if (unresolved.length > 0) {
    console.warn(
      `WARN 入口の本文が指す path のうち、解けないもの ${unresolved.length} 件 ` +
        `(プラグインに無い ${count("missing")} 件 / どの経路でも届かない ${count("undelivered")} 件)。一覧は build/bundles/routes.json と g4-excluded.md`,
    );
  }
  if (process.env.PLUGINS_DIR === undefined) {
    const now = Object.fromEntries(routesDoc.plugins.filter((p) => p.unresolvedRefs.length > 0).map((p) => [p.slug, p.unresolvedRefs.length]));
    const { raised, lowered } = refsRatchet(now, readRefsBaseline(readFileSync(refsBaselinePath, "utf8"), refsBaselinePath));
    if (raised.length > 0) {
      throw new Error(
        `入口の本文が指す path のうち、解けないものが基準より増えました (${raised.join(" / ")})。` +
          "参照を直すか、指す先を配ってください。一覧は build/bundles/routes.json と g4-excluded.md",
      );
    }
    if (lowered.length > 0) {
      console.log(`解けない参照が基準より減りました (${lowered.join(" / ")})。scripts/unresolved-refs-baseline.json の数を下げてください`);
    }
  } else {
    console.log("PLUGINS_DIR を変えたので、解けない参照の数を基準 (scripts/unresolved-refs-baseline.json) と比べない");
  }
  console.log(
    `bundles: ${totals.plugins} plugins / ${totals.skills} skills / ${totals.files} files / ` +
      `${(totals.bundleBytes / 1048576).toFixed(2)}MiB (上限 ${(WORKER_LIMIT_BYTES - CODE_HEADROOM_BYTES) / 1048576}MiB) / ` +
      `G4 の一覧 ${totals.excluded} 件 / 経路から外したプラグイン ${skippedPlugins.length} 件 / ` +
      `runtime pack ${runtimePacks} 個 ${(runtimeBytes / 1048576).toFixed(2)}MiB / ` +
      `経路の一覧 ${routesDoc.plugins.reduce((n, p) => n + p.files.length, 0)} files`,
  );
}

function runtimeLine(p: CatalogPlugin): string {
  if (p.runtime) {
    const needs = p.runtime.needs.length > 0 ? p.runtime.needs.join(", ") : "なし";
    return `- runtime pack: \`${p.runtime.path}\` (${p.runtime.files} files, ${(p.runtime.bytes / 1048576).toFixed(2)}MiB, 手元に要るもの: ${needs})`;
  }
  if (p.localRuntime.mode === "off") return `- runtime pack: 作らない (local_runtime が off: ${p.localRuntime.reason})`;
  return "- runtime pack: 作らない (手元で動かす部品が無い: hook・TS 版の無い script・手元の dir を使う本文・依存の install のどれも無い)";
}

const CODEX_REASON: Record<CatalogPlugin["codexUnreachable"][number]["reason"], string> = {
  event: "Codex に無い event",
  tool: "matcher の tool が Codex に無い",
  field: "Codex に無い field を使う",
};

function renderG4(plugins: CatalogPlugin[], skipped: CatalogSkippedPlugin[], routes: RoutesDoc): string {
  const lines = [
    "# G4 の一覧: MCP の本文に入れなかったものと、その届け方 (生成物: pnpm bundles)",
    "",
    "プラグインの全ファイルを、次のどれか 1 つの届け方に振り分ける (1 ファイル 1 行の一覧は build/bundles/routes.json)。",
    "",
    ...ROUTE_VIAS.map((v) => `- ${v}: ${ROUTE_TEXT[v]}`),
    "",
    RUNTIME_PACK_TEXT,
    "",
  ];
  if (skipped.length > 0) {
    lines.push(
      "## プラグインごと外したもの",
      "",
      "package-contract.json の `mcp_distribution.route` が `excluded` のものと、manifest の無い dir。" +
        "MCP の経路には載らず、権限も付けられない (目録の skippedPlugins に、slug と理由だけを残す)。",
      "",
    );
    for (const s of skipped) lines.push(`- \`${s.slug}\`: ${s.reason}`);
    lines.push("");
  }
  const unresolvedOf = new Map(routes.plugins.map((p) => [p.slug, p.unresolvedRefs]));
  for (const p of plugins) {
    const counts = ROUTE_VIAS.filter((v) => p.routes.byVia[v] > 0).map((v) => `${v} ${p.routes.byVia[v]}`);
    lines.push(`## ${p.slug}`, "", runtimeLine(p), `- 届け方の件数: ${counts.join(" / ")} (全 ${p.routes.files} files)`);
    for (const s of p.runtime?.setup ?? []) {
      const skippedScripts = s.skippedScripts.length > 0 ? `。動かさない script: ${s.skippedScripts.join(", ")}` : "";
      lines.push(`- 手元で依存を入れる: \`${s.run}\` (dir: \`${s.cwd}\`${skippedScripts})`);
    }
    for (const s of p.scripts) lines.push(`- (TS 版あり) \`${s.source}\` → ${ROUTE_TEXT.run_script} (\`${s.id}\`)`);
    for (const e of p.excluded) {
      lines.push(`- [${ROUTE_ROW[e.kind].g4Label}] \`${e.path}\`${e.files ? ` (${e.files} files)` : ""} → ${ROUTE_TEXT[e.via]}: ${e.reason}`);
    }
    for (const u of p.codexUnreachable) {
      const what = u.reason === "tool" ? `: ${u.tools!.join(", ")}` : u.reason === "field" ? `: ${u.fields!.join(", ")}` : "";
      const matcher = u.matcher === "" ? "" : ` \`${u.matcher}\``;
      lines.push(`- (Codex) [${u.event}]${matcher} \`${u.command}\` → ${u.projected ? "一部だけ写す" : "写さない"} (${CODEX_REASON[u.reason]}${what})`);
    }
    for (const u of unresolvedOf.get(p.slug) ?? []) {
      lines.push(`- (解けない参照) \`${u.from}\` の \`${u.ref}\` → ${u.problem === "missing" ? "プラグインに無い" : "どの経路でも届かない"}`);
    }
    lines.push("");
  }
  return lines.join("\n");
}

main();
