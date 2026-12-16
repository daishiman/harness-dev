// 参照パスの解決 (T06)。SKILL.md に書かれた参照は書き方がまちまちなので、決まった順で探す。
//   1. skill の dir からの相対 (`references/x.md`、`../../references/x.md` など)
//   2. skill の `references/` からの相対 (`x.md` だけ書かれているとき)
//   3. プラグインの根からの相対 (`skills/<id>/…`、`references/…`、`${CLAUDE_PLUGIN_ROOT}/…`)
// 先頭の path 変数は、意味の決まったものだけを外す (正本は plugins/skill-governance-lint/scripts/lint-external-refs.py の PLUGIN_ROOT_VARIABLES・SKILL_DIR_VARIABLES)。
//   - プラグインの根 (CLAUDE_PLUGIN_ROOT・PLUGIN_ROOT・PLUGIN_DIR): 根から先に探す
//   - その SKILL.md の dir (CLAUDE_SKILL_DIR・SKILL_DIR): その skill の dir だけを探す (根の同じ名前のファイルに当てない)
//   - それ以外の変数 (${HOME} など) は外さない (プラグインの中のファイルとは見なさない)
// どれにも無ければ、名前の似たファイルを候補として返す (推測で別のファイルを読ませない)。
import { type CatalogFile, type CatalogPlugin, type CatalogSkill, PLUGIN_BUNDLE, bundleKey } from "../catalog.ts";

export interface ResolvedRef {
  /** loaders の key。 */
  bundle: string;
  file: CatalogFile;
  /** プラグインの根からの相対 (利用者に見せる名前)。 */
  display: string;
}

export type ResolveResult =
  | { ok: true; ref: ResolvedRef }
  | {
      ok: false;
      candidates: string[];
      /** 探した path (プラグインの根からの相対)。配っていないもの (excluded) を引くのに使う。 */
      tried: string[];
      /** skill の dir の変数で書かれていたのに、skill が渡されなかった。 */
      needsSkill?: boolean;
    };

/** プラグインの根を指す変数 (lint-external-refs.py の PLUGIN_ROOT_VARIABLES と同じ)。 */
export const ROOT_VARS: ReadonlySet<string> = new Set(["CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT", "PLUGIN_DIR"]);
/** その SKILL.md の dir を指す変数 (lint-external-refs.py の SKILL_DIR_VARIABLES と同じ)。 */
export const SKILL_VARS: ReadonlySet<string> = new Set(["CLAUDE_SKILL_DIR", "SKILL_DIR"]);

/**
 * 先頭の変数: `${NAME}`・`$NAME`・`${NAME:-…}` (既定値の中の `${…}` は入れ子 1 段まで)。直後は / か終わり (閉じの引用符は許す)。
 * 例: `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/x` の NAME は PLUGIN_ROOT。
 */
const LEADING_VAR_RE = /^\$(?:\{([A-Za-z_][A-Za-z0-9_]*)(?::?[-=+?](?:[^{}]|\$\{[^{}]*\})*)?\}|([A-Za-z_][A-Za-z0-9_]*))["']?(?:\/|$)/;

/** posix の normalize。根より上へ出る `..` は null (プラグインの外は読ませない)。 */
export function normalizePath(p: string): string | null {
  const out: string[] = [];
  for (const seg of p.split("/")) {
    if (seg === "" || seg === ".") continue;
    if (seg === "..") {
      if (out.length === 0) return null;
      out.pop();
      continue;
    }
    out.push(seg);
  }
  return out.join("/");
}

function findInPlugin(plugin: CatalogPlugin, rootRel: string): ResolvedRef | null {
  const m = /^skills\/([^/]+)\/(.+)$/.exec(rootRel);
  if (m) {
    const skill = plugin.skills.find((s) => s.id === m[1]);
    const file = skill?.files.find((f) => f.path === m[2]);
    return skill && file ? { bundle: skill.bundle, file, display: rootRel } : null;
  }
  const file = plugin.shared.find((f) => f.path === rootRel);
  return file ? { bundle: bundleKey(plugin.slug, PLUGIN_BUNDLE), file, display: rootRel } : null;
}

/** プラグイン内の全ファイルを、根からの相対で列挙する。 */
export function allPaths(plugin: CatalogPlugin): string[] {
  const out: string[] = [];
  for (const s of plugin.skills) for (const f of s.files) out.push(`skills/${s.id}/${f.path}`);
  for (const f of plugin.shared) out.push(f.path);
  return out;
}

const MAX_CANDIDATES = 10;

export function resolveRef(plugin: CatalogPlugin, skill: CatalogSkill | undefined, raw: string): ResolveResult {
  // 本文から写すと、引用符や backtick が付いてくることがある。
  let p = raw.trim().replace(/\\/g, "/").replace(/^[`"']+|[`"']+$/g, "");
  let base: "root" | "skill" | null = null;
  const v = LEADING_VAR_RE.exec(p);
  const name = v ? (v[1] ?? v[2] ?? "") : "";
  if (v && (ROOT_VARS.has(name) || SKILL_VARS.has(name))) {
    p = p.slice(v[0].length);
    base = ROOT_VARS.has(name) ? "root" : "skill";
  }
  // 行番号やアンカー (`x.md#見出し`、`x.md:12`) は外して探す。
  p = p.replace(/#.*$/, "").replace(/:\d+(?:-\d+)?$/, "");
  const tries: string[] = [];
  const add = (q: string | null) => {
    if (q !== null && q !== "" && !tries.includes(q)) tries.push(q);
  };
  if (base === "skill") {
    // CLAUDE_SKILL_DIR は「その SKILL.md の dir」。skill が分からなければ探さない (別の skill のファイルに当てない)。
    if (!skill) return { ok: false, candidates: candidatesFor(plugin, skill, p), tried: [], needsSkill: true };
    add(normalizePath(`skills/${skill.id}/${p}`));
  } else {
    if (base === "root" || p.startsWith("/")) add(normalizePath(p));
    if (skill) {
      add(normalizePath(`skills/${skill.id}/${p}`));
      add(normalizePath(`skills/${skill.id}/references/${p}`));
    }
    add(normalizePath(p));
  }
  for (const q of tries) {
    const hit = findInPlugin(plugin, q);
    if (hit) return { ok: true, ref: hit };
  }
  return { ok: false, candidates: candidatesFor(plugin, skill, p), tried: tries };
}

function candidatesFor(plugin: CatalogPlugin, skill: CatalogSkill | undefined, p: string): string[] {
  const base = (p.split("/").pop() ?? "").toLowerCase();
  if (base === "") return [];
  const stem = base.replace(/\.[^.]+$/, "");
  const all = allPaths(plugin);
  const score = (path: string): number => {
    const b = (path.split("/").pop() ?? "").toLowerCase();
    let s = 0;
    if (b === base) s += 4;
    else if (stem.length >= 3 && b.includes(stem)) s += 2;
    else return 0;
    // 同じ skill のファイルを先に出す。
    if (skill && path.startsWith(`skills/${skill.id}/`)) s += 1;
    return s;
  };
  return all
    .map((path) => ({ path, s: score(path) }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s || a.path.localeCompare(b.path))
    .slice(0, MAX_CANDIDATES)
    .map((x) => x.path);
}
