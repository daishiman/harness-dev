// runtime pack の tar (ustar + PAX) を作る (pure。node の import を持たないので、試験 (workers) から import できる)。
//
// runtime pack は、プラグインの木の全体 (catalog.ts の RUNTIME_PACK_TEXT) を利用者の手元へ渡す tar.gz。
// 手元で動かす部品 (hook・agent・TS に移植していない script) と、それらが読む本文・参照を同じ path で置く。
// build-bundles が中身を集めて buildTar に渡し、node:zlib で gzip して build/public/_runtime/ に置く。
// どのファイルを入れるか (packIncludes) と、本文の側が読み飛ばす名前 (GENERATED_*) の正本はここ。
// 試験の dir と、pack に入れない種類は src/route-table.ts の表から引く。
// script の拡張子と手元に要るコマンドの表 (NEEDS_BY_EXT) の正本もここ (build-bundles の CODE_EXT はこの表の拡張子)。
//
// 同じ入力から同じ bytes を作る (sha256 を URL に入れて、版の取り違えを防ぐため):
// - 名前順に並べる。dir の entry は入れない (tar -x が親 dir を作る)
// - mtime・uid・gid は 0、uname・gname は空。mode は実行 bit の有無で 0755 か 0644 だけ
// - 名前が 100 byte を超えるか ASCII でない字を含むときは、PAX の path を前に置く (ustar の name は 100 byte まで)

import { ROUTE_TABLE } from "../src/route-table.ts";

export interface TarEntry {
  /** tar の中の path (POSIX。先頭に / を付けない)。 */
  path: string;
  data: Uint8Array;
  /** 0o755 か 0o644。 */
  mode: number;
}

const BLOCK = 512;
const encoder = new TextEncoder();

/** pack の中で、手元の部品を置く dir。プラグインがこの名前を使っていたら、build を止める。 */
export const PACK_META_DIR = "_plugin-mcp";

/** どの深さでも、その名前の dir の下を 1 つの種類にする行 (src/route-table.ts の anyDepthDir を持つ行)。 */
const ANY_DEPTH_DIRS = ROUTE_TABLE.filter((r) => r.anyDepthDir !== null);
/**
 * 試験の dir (どの深さでも。src/route-table.ts の test の行)。利用者には要らないので、本文にも pack にも入れない
 * (G4 の一覧には dir 単位で載せる)。
 * fixtures/ は入れない: skill の参照が「見本のデータ」として指している (例: system-spec-harness の chapter-template.md)。
 */
export const TEST_DIRS: ReadonlySet<string> = new Set(ANY_DEPTH_DIRS.filter((r) => r.kind === "test").map((r) => r.anyDepthDir!));
/**
 * 手元で試験や install をするとできる生成物の dir (.gitignore の対象で、配布物に入らない)。
 * 本文・pack・G4 の一覧のどれにも載せずに読み飛ばす。載せると、件数が手元の状態で変わってしまう。
 */
export const GENERATED_DIRS = new Set(["__pycache__", "node_modules", ".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache"]);
/** 生成物のファイル (OS が作る)。GENERATED_DIRS と同じく、どこにも載せずに読み飛ばす。 */
export const GENERATED_FILES = new Set([".DS_Store", "Thumbs.db"]);
/** pack に入れない dir (どの深さでも): 表で pack に入れない種類の dir と、生成物の dir。 */
export const PACK_SKIP_DIRS: ReadonlySet<string> = new Set([
  ...ANY_DEPTH_DIRS.filter((r) => r.inPack === false).map((r) => r.anyDepthDir!),
  ...GENERATED_DIRS,
]);
/** dot で始まる名前は入れない。ただし top の manifest の dir は残す (plugin.json の版を手元で確かめるため)。 */
export const PACK_KEEP_TOP_DOT = new Set([".claude-plugin", ".codex-plugin"]);
/** dot で始まるが雛形のファイル (例: .notion-config.example.json・.env.example)。秘密を持たないので、本文にも pack にも入れる。 */
export const DOT_TEMPLATE_RE = /^\.[^/]*\.example(?:\.[A-Za-z0-9]+)?$/;
/**
 * Claude Code の plugin の部品のうち、MCP の経路では働かないもの (プラグインの根の直下の名前 → 部品の名前)。
 * pack にも入れず、build が G4 の一覧に kind other・via none で載せる (黙って落とさない)。
 */
export const UNSUPPORTED_COMPONENTS: Readonly<Record<string, string>> = {
  ".mcp.json": "MCP server の設定",
  ".lsp.json": "LSP server の設定",
  "settings.json": "plugin の既定の settings",
  "output-styles": "output style",
  bin: "PATH に足す実行ファイル",
};

/** プラグインの根からの相対 path (file) を pack に入れるか。 */
export function packIncludes(rel: string): boolean {
  const parts = rel.split("/");
  if (Object.hasOwn(UNSUPPORTED_COMPONENTS, parts[0]!)) return false;
  return parts.every((part, i) => {
    if (part === "" || part === "." || part === "..") return false;
    if (PACK_SKIP_DIRS.has(part) || GENERATED_FILES.has(part)) return false;
    if (part.startsWith(".")) {
      if (i === parts.length - 1) return DOT_TEMPLATE_RE.test(part);
      return i === 0 && PACK_KEEP_TOP_DOT.has(part);
    }
    return true;
  });
}

const isAsciiPrintable = (s: string) => /^[\x20-\x7e]*$/.test(s);

function writeText(block: Uint8Array, offset: number, length: number, text: string): void {
  const bytes = encoder.encode(text);
  if (bytes.length > length) throw new Error(`tar の欄 (${length} byte) に入りません: ${text}`);
  block.set(bytes, offset);
}

/** 8 進の数値欄 (末尾に NUL)。width は欄の幅 (NUL を含む)。 */
function writeOctal(block: Uint8Array, offset: number, width: number, value: number): void {
  const digits = value.toString(8);
  if (digits.length > width - 1) throw new Error(`tar の数値欄に入りません: ${value}`);
  writeText(block, offset, width, `${digits.padStart(width - 1, "0")}\0`);
}

/** ustar の header を 1 block 作る。name は 100 byte 以内の ASCII。 */
function header(name: string, size: number, mode: number, typeflag: string): Uint8Array {
  const h = new Uint8Array(BLOCK);
  writeText(h, 0, 100, name);
  writeOctal(h, 100, 8, mode);
  writeOctal(h, 108, 8, 0); // uid
  writeOctal(h, 116, 8, 0); // gid
  writeOctal(h, 124, 12, size);
  writeOctal(h, 136, 12, 0); // mtime
  writeText(h, 156, 1, typeflag);
  writeText(h, 257, 6, "ustar\0");
  writeText(h, 263, 2, "00");
  // chksum: 欄を空白 8 個とみなして全 byte を足し、6 桁の 8 進 + NUL + 空白で書く。
  h.fill(0x20, 148, 156);
  let sum = 0;
  for (const b of h) sum += b;
  writeText(h, 148, 8, `${sum.toString(8).padStart(6, "0")}\0 `);
  return h;
}

/** PAX の record `"<len> <key>=<value>\n"`。len は record 自身の byte 数 (len の桁も含む)。 */
export function paxRecord(key: string, value: string): Uint8Array {
  const body = encoder.encode(` ${key}=${value}\n`).length;
  let len = body + 1;
  while (String(len).length + body !== len) len = String(len).length + body;
  return encoder.encode(`${len} ${key}=${value}\n`);
}

/** PAX を使うときの ustar の name (古い tar 向けの代わりの名前)。ASCII だけにして 100 byte に収める。 */
function fallbackName(path: string, room: number): string {
  const ascii = path.replace(/[^\x20-\x7e]/g, "_");
  return ascii.length <= room ? ascii : ascii.slice(ascii.length - room);
}

const padded = (n: number) => Math.ceil(n / BLOCK) * BLOCK;

/** entries を名前順の tar にする。同じ path が 2 つあれば throw する。 */
export function buildTar(entries: readonly TarEntry[]): Uint8Array {
  const sorted = [...entries].sort((a, b) => (a.path < b.path ? -1 : a.path > b.path ? 1 : 0));
  const parts: Uint8Array[] = [];
  let prev: string | null = null;
  for (const e of sorted) {
    if (e.path === prev) throw new Error(`tar に同じ path が 2 つあります: ${e.path}`);
    prev = e.path;
    if (e.path === "" || e.path.startsWith("/") || e.path.split("/").some((p) => p === "" || p === "." || p === "..")) {
      throw new Error(`tar の path が不正です: ${e.path}`);
    }
    if (e.mode !== 0o755 && e.mode !== 0o644) throw new Error(`tar の mode は 0755 か 0644 です: ${e.path}`);
    const nameBytes = encoder.encode(e.path).length;
    let name = e.path;
    if (nameBytes > 100 || !isAsciiPrintable(e.path)) {
      const record = paxRecord("path", e.path);
      parts.push(header(`PaxHeader/${fallbackName(e.path, 90)}`, record.length, 0o644, "x"));
      const body = new Uint8Array(padded(record.length));
      body.set(record);
      parts.push(body);
      name = fallbackName(e.path, 100);
    }
    parts.push(header(name, e.data.length, e.mode, "0"));
    const body = new Uint8Array(padded(e.data.length));
    body.set(e.data);
    parts.push(body);
  }
  parts.push(new Uint8Array(BLOCK * 2)); // 終わりの印 (0 の block を 2 つ)
  const total = parts.reduce((n, p) => n + p.length, 0);
  const out = new Uint8Array(total);
  let at = 0;
  for (const p of parts) {
    out.set(p, at);
    at += p.length;
  }
  return out;
}

/**
 * script の拡張子 → 手元に要るコマンド (正本)。拡張子の集合は「実行される code」(CODE_EXT) でもあり、
 * hook の command の読み方 (HOOK_HEAD_RE・HOOK_DIRECT_RE) もこの表から作る。
 */
export const NEEDS_BY_EXT: Readonly<Record<string, string>> = {
  ".py": "python3",
  ".sh": "bash",
  ".js": "node",
  ".mjs": "node",
  ".cjs": "node",
  ".ts": "node",
  ".rb": "ruby",
  ".pl": "perl",
};
/** hook の command の頭に書く別名 → 手元に要るコマンド。 */
export const COMMAND_ALIASES: Readonly<Record<string, string>> = { python: "python3", sh: "bash" };
/** 実行される code の拡張子。どこにあっても本文に入れず、script とする (build-bundles の振り分け)。 */
export const CODE_EXT: ReadonlySet<string> = new Set(Object.keys(NEEDS_BY_EXT));
/** hook の command の頭に来るコマンドの名前 (長い順、同じ長さなら名前順)。 */
export const HOOK_COMMANDS: readonly string[] = [...new Set([...Object.values(NEEDS_BY_EXT), ...Object.keys(COMMAND_ALIASES)])].sort(
  (a, b) => b.length - a.length || (a < b ? -1 : a > b ? 1 : 0),
);
/** hook の command の頭のコマンド (例: "python3 x.py")。 */
export const HOOK_HEAD_RE = new RegExp(`^\\s*(${HOOK_COMMANDS.join("|")})\\b`);
/** 直に script の path を呼ぶ形 ("${…}/hooks/x.sh")。拡張子は NEEDS_BY_EXT のもの。 */
export const HOOK_DIRECT_RE = new RegExp(`\\.(${Object.keys(NEEDS_BY_EXT).map((e) => e.slice(1)).join("|")})["']?(?:\\s|$)`);

/**
 * script の path と hook の command から、手元に要るコマンドを名前順で返す。
 * extra は、ほかの理由で要るコマンド (setup の npm など)。
 */
export function runtimeNeeds(scriptPaths: readonly string[], hookCommands: readonly string[], extra: readonly string[] = []): string[] {
  const needs = new Set<string>();
  for (const p of scriptPaths) {
    const dot = p.lastIndexOf(".");
    const need = dot < 0 ? undefined : NEEDS_BY_EXT[p.slice(dot).toLowerCase()];
    if (need) needs.add(need);
  }
  for (const c of hookCommands) {
    const head = HOOK_HEAD_RE.exec(c)?.[1];
    if (head) needs.add(Object.hasOwn(COMMAND_ALIASES, head) ? COMMAND_ALIASES[head]! : head);
    // 直に script の path を呼ぶ形 ("${…}/hooks/x.sh") は、拡張子から決める。
    const direct = HOOK_DIRECT_RE.exec(c)?.[1];
    if (direct) needs.add(NEEDS_BY_EXT[`.${direct}`]!);
  }
  // runtime.py (hook の install) は python3 で動く。hook があれば要る。
  if (hookCommands.length > 0) needs.add("python3");
  for (const e of extra) needs.add(e);
  return [...needs].sort();
}
