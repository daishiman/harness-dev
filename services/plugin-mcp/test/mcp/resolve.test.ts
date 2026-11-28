// 参照パスの解決 (src/mcp/resolve.ts) の試験。先頭の path 変数は、意味の決まったものだけを外す
// (正本は plugins/skill-governance-lint/scripts/lint-external-refs.py の PLUGIN_ROOT_VARIABLES・SKILL_DIR_VARIABLES)。
import { describe, expect, it } from "vitest";
import type { CatalogFile, CatalogPlugin, CatalogSkill } from "../../src/catalog.ts";
import { ROOT_VARS, SKILL_VARS, resolveRef } from "../../src/mcp/resolve.ts";

function file(path: string): CatalogFile {
  return { path, chars: 1, tokens: 1, pages: [0], sha256: "0".repeat(64) };
}

function skill(id: string, paths: string[]): CatalogSkill {
  return {
    id,
    name: id,
    description: "",
    userInvocable: true,
    bundle: `p/${id}`,
    files: paths.map(file),
    always: [],
    inline: [],
    overflow: [],
    context: "",
    agent: "",
    allowedTools: "",
    needsRuntime: false,
  };
}

// 根と skill の dir の両方に references/x.md がある (どちらに当てるかを変数で決める)。
const ALPHA = skill("alpha", ["SKILL.md", "references/x.md", "references/only-alpha.md"]);
const BETA = skill("beta", ["SKILL.md", "references/x.md"]);
const PLUGIN = {
  slug: "p",
  skills: [ALPHA, BETA],
  shared: [file("references/x.md"), file("references/root-only.md")],
} as unknown as CatalogPlugin;

function hit(skillArg: CatalogSkill | undefined, raw: string): string | null {
  const r = resolveRef(PLUGIN, skillArg, raw);
  return r.ok ? r.ref.display : null;
}

describe("resolveRef の先頭の変数", () => {
  it("変数の組は lint-external-refs.py と同じ", () => {
    expect([...ROOT_VARS].sort()).toEqual(["CLAUDE_PLUGIN_ROOT", "PLUGIN_DIR", "PLUGIN_ROOT"]);
    expect([...SKILL_VARS].sort()).toEqual(["CLAUDE_SKILL_DIR", "SKILL_DIR"]);
  });

  it("${CLAUDE_SKILL_DIR} は、根に同じ名前があってもその skill の dir に当てる", () => {
    expect(hit(ALPHA, "${CLAUDE_SKILL_DIR}/references/x.md")).toBe("skills/alpha/references/x.md");
    expect(hit(BETA, "$SKILL_DIR/references/x.md")).toBe("skills/beta/references/x.md");
    // 根にしか無いものは、skill の dir の変数では当てない (別の場所のファイルを読ませない)。
    expect(hit(ALPHA, "${CLAUDE_SKILL_DIR}/references/root-only.md")).toBeNull();
  });

  it("${CLAUDE_SKILL_DIR} で skill が渡されなければ探さず、needsSkill を返す", () => {
    const r = resolveRef(PLUGIN, undefined, "${CLAUDE_SKILL_DIR}/references/only-alpha.md");
    expect(r.ok).toBe(false);
    if (!r.ok) {
      expect(r.needsSkill).toBe(true);
      expect(r.tried).toEqual([]);
      // 候補は出す (どの skill のものかの手がかりになる)。
      expect(r.candidates).toContain("skills/alpha/references/only-alpha.md");
    }
  });

  it("プラグインの根の変数は、skill の dir より根を先に探す", () => {
    expect(hit(ALPHA, "$CLAUDE_PLUGIN_ROOT/references/x.md")).toBe("references/x.md");
    expect(hit(ALPHA, "${PLUGIN_ROOT}/references/x.md")).toBe("references/x.md");
    expect(hit(ALPHA, "${PLUGIN_DIR}/references/x.md")).toBe("references/x.md");
    // 変数の無い相対は、これまでどおり skill の dir が先。
    expect(hit(ALPHA, "references/x.md")).toBe("skills/alpha/references/x.md");
  });

  it("既定値つきの形 ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}} も根として外す", () => {
    expect(hit(ALPHA, "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/references/x.md")).toBe("references/x.md");
    expect(hit(ALPHA, "${CLAUDE_PLUGIN_ROOT:-.}/references/root-only.md")).toBe("references/root-only.md");
  });

  it("意味の決まっていない変数 (${HOME} など) は外さない", () => {
    expect(hit(ALPHA, "${HOME}/references/x.md")).toBeNull();
    expect(hit(ALPHA, "$TMPDIR/references/x.md")).toBeNull();
    const r = resolveRef(PLUGIN, ALPHA, "${HOME}/references/x.md");
    if (!r.ok) expect(r.tried.every((t) => t.includes("${HOME}"))).toBe(true);
  });

  it("本文から写した引用符と backtick、行番号とアンカーは外して探す", () => {
    expect(hit(ALPHA, '"${CLAUDE_PLUGIN_ROOT}/references/x.md"')).toBe("references/x.md");
    expect(hit(ALPHA, "`${CLAUDE_SKILL_DIR}/references/x.md`")).toBe("skills/alpha/references/x.md");
    expect(hit(ALPHA, '"$CLAUDE_PLUGIN_ROOT"/references/root-only.md')).toBe("references/root-only.md");
    expect(hit(ALPHA, "references/only-alpha.md#見出し")).toBe("skills/alpha/references/only-alpha.md");
    expect(hit(ALPHA, "references/only-alpha.md:12-20")).toBe("skills/alpha/references/only-alpha.md");
  });

  it("見つからなければ、探した path を tried に返す (excluded を引くのに使う)", () => {
    const r = resolveRef(PLUGIN, ALPHA, "scripts/run.py");
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.tried).toEqual(["skills/alpha/scripts/run.py", "skills/alpha/references/scripts/run.py", "scripts/run.py"]);
  });

  it("根より上へ出る path は探さない", () => {
    expect(hit(ALPHA, "${CLAUDE_SKILL_DIR}/../../../etc/passwd")).toBeNull();
    expect(hit(undefined, "../references/x.md")).toBeNull();
  });
});
