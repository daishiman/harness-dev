// 手元で動かす部品の組み立てを、本物の目録の全件で確かめる。
// - runtime pack の tar (scripts/runtime-tar.ts): 同じ入力から同じ bytes が出ること、ustar と PAX の形
// - slash command (prompt): 長すぎる引数でも応答の上限に収まること
// - subagent (get_agent): 全 subagent の全ページを返せること
// - prepare_runtime の手順 (composeRuntime): 値が sh の単一引用符の中だけに入ること
import { describe, expect, it } from "vitest";
import catalog from "../../build/bundles/catalog.js";
import { loaders } from "../../build/bundles/loaders.js";
import { type CatalogPlugin, RUNTIME_ASSET_EXT, runtimeAssetPath } from "../../src/catalog.ts";
import { COMMAND_ARGUMENTS_BUDGET, RESPONSE_MAX_CHARS, commandArgumentsLimit } from "../../src/mcp/budget.ts";
import type { LoadBundle } from "../../src/mcp/compose.ts";
import { PREP_TEXT, argumentSlots, composeAgent, composeCommand, composeRuntime, shQuote } from "../../src/mcp/local.ts";
import { RUNTIME_PATH } from "../../src/runtime/route.ts";
import { PACK_META_DIR, buildTar, packIncludes, paxRecord, runtimeNeeds, type TarEntry } from "../../scripts/runtime-tar.ts";

const PLUGINS = catalog.plugins as CatalogPlugin[];
const load: LoadBundle = async (key) => {
  const l = loaders[key];
  if (!l) throw new Error(`bundle not found: ${key}`);
  return (await l()).default;
};

const enc = new TextEncoder();
const dec = new TextDecoder();
const entry = (path: string, data: string, mode = 0o644): TarEntry => ({ path, data: enc.encode(data), mode });

/** header の欄を読む (NUL まで)。 */
function field(block: Uint8Array, offset: number, length: number): string {
  const raw = block.subarray(offset, offset + length);
  const end = raw.indexOf(0);
  return dec.decode(end < 0 ? raw : raw.subarray(0, end));
}

/** tar を header の並びに読み戻す (中身の検査用の小さな reader)。 */
function readTar(tar: Uint8Array): { name: string; type: string; mode: number; size: number; data: Uint8Array; sumOk: boolean }[] {
  const out = [];
  let at = 0;
  while (at + 512 <= tar.length) {
    const h = tar.subarray(at, at + 512);
    if (h.every((b) => b === 0)) break;
    const size = Number.parseInt(field(h, 124, 12), 8);
    const copy = Uint8Array.from(h);
    copy.fill(0x20, 148, 156);
    const sum = copy.reduce((n, b) => n + b, 0);
    out.push({
      name: field(h, 0, 100),
      type: field(h, 156, 1),
      mode: Number.parseInt(field(h, 100, 8), 8),
      size,
      data: tar.subarray(at + 512, at + 512 + size),
      sumOk: Number.parseInt(field(h, 148, 8), 8) === sum && field(h, 257, 6) === "ustar",
    });
    at += 512 + Math.ceil(size / 512) * 512;
  }
  return out;
}

describe("runtime pack の tar", () => {
  it("並べ方が違っても同じ bytes になる (名前順・mtime と uid は 0)", () => {
    const a = buildTar([entry("b.txt", "B"), entry("a/x.py", "print(1)\n", 0o755)]);
    const b = buildTar([entry("a/x.py", "print(1)\n", 0o755), entry("b.txt", "B")]);
    expect(a).toEqual(b);
  });

  it("512 byte の block で並び、0 の block 2 つで終わる。header の checksum と mode と大きさが合う", () => {
    const tar = buildTar([entry("hooks/h.py", "x".repeat(700), 0o755), entry("README.md", "hello")]);
    expect(tar.length % 512).toBe(0);
    expect(tar.subarray(tar.length - 1024).every((b) => b === 0)).toBe(true);
    const items = readTar(tar);
    expect(items.map((i) => [i.name, i.type, i.mode, i.size, i.sumOk])).toEqual([
      ["README.md", "0", 0o644, 5, true],
      ["hooks/h.py", "0", 0o755, 700, true],
    ]);
    expect(dec.decode(items[0]!.data)).toBe("hello");
  });

  it("100 byte を超える path と ASCII 以外の path は PAX の record で本当の名前を渡す", () => {
    const long = `skills/${"d".repeat(120)}/x.md`;
    const jp = "skills/参考資料/説明.md";
    const items = readTar(buildTar([entry(long, "L"), entry(jp, "J")]));
    // 名前順: "skills/d…" < "skills/参…" (UTF-16 の code unit の順)。
    expect(items.map((i) => i.type)).toEqual(["x", "0", "x", "0"]);
    expect(dec.decode(items[0]!.data)).toBe(`${paxRecord("path", long).length} path=${long}\n`);
    expect(dec.decode(items[2]!.data)).toContain(`path=${jp}\n`);
    expect(items.every((i) => i.sumOk && enc.encode(i.name).length <= 100)).toBe(true);
    // 代わりの ustar の名前は ASCII だけ。
    expect(items[3]!.name).toMatch(/^[\x20-\x7e]+$/);
  });

  it("PAX の record の長さは、桁が繰り上がるところでも自分の byte 数と合う", () => {
    for (let n = 80; n <= 1010; n++) {
      const r = paxRecord("path", "a".repeat(n));
      const len = Number.parseInt(dec.decode(r).split(" ")[0]!, 10);
      expect(len, String(n)).toBe(r.length);
    }
  });

  it("同じ path・dir の上り・絶対 path・知らない mode は作らずに止める", () => {
    expect(() => buildTar([entry("a", "1"), entry("a", "2")])).toThrow("同じ path");
    for (const p of ["../x", "/etc/x", "a//b", "a/./b", ""]) {
      expect(() => buildTar([entry(p, "1")]), p).toThrow("path が不正");
    }
    expect(() => buildTar([entry("a", "1", 0o777)])).toThrow("mode");
  });

  it("試験・生成物・dot で始まる名前は入れない (top の manifest の dir だけは残す)", () => {
    expect(packIncludes("hooks/guard.py")).toBe(true);
    expect(packIncludes(".claude-plugin/plugin.json")).toBe(true);
    expect(packIncludes(".codex-plugin/plugin.json")).toBe(true);
    for (const p of ["tests/test_x.py", "scripts/__pycache__/x.pyc", "node_modules/a/b.js", ".git/config", "a/.claude-plugin/x", ".env", "x/../y"]) {
      expect(packIncludes(p), p).toBe(false);
    }
  });

  it("要るコマンドは script の拡張子と hook の command から決め、hook があれば python3 を足す", () => {
    expect(runtimeNeeds(["scripts/a.py", "scripts/b.mjs", "scripts/c.txt"], [])).toEqual(["node", "python3"]);
    expect(runtimeNeeds([], ['bash "${CLAUDE_PLUGIN_ROOT}/hooks/x.sh"'])).toEqual(["bash", "python3"]);
    expect(runtimeNeeds([], ['"${CLAUDE_PLUGIN_ROOT}/hooks/x.js" --a'])).toEqual(["node", "python3"]);
  });
});

describe("本物の目録の command と subagent", () => {
  const commands = PLUGINS.flatMap((p) => p.commands.map((c) => ({ p, c })));
  const agents = PLUGINS.flatMap((p) => p.agents.map((a) => ({ p, a })));

  it("目録に command と subagent がある (下の全件の検査が空回りしない)", () => {
    expect(commands.length).toBeGreaterThan(0);
    expect(agents.length).toBeGreaterThan(0);
  });

  it("全 command は、引数なしでも 10,000 字の引数でも応答の上限に収まる", async () => {
    // 本文にも案内にも出てこない字で数える (x などは allowed-tools の名前や本文にも出てくる)。
    const MARK = "ζ";
    const huge = MARK.repeat(10_000);
    const count = (s: string) => s.split(MARK).length - 1;
    for (const { p, c } of commands) {
      const none = await composeCommand(p, c, load, undefined);
      expect(none.ok, `${p.slug}/${c.name}`).toBe(true);
      if (none.ok) expect(count(none.text)).toBe(0);
      const big = await composeCommand(p, c, load, huge);
      expect(big.ok, `${p.slug}/${c.name}`).toBe(true);
      if (!big.ok) continue;
      expect(big.text.length).toBeLessThanOrEqual(RESPONSE_MAX_CHARS);
      const body = (await load(`${p.slug}/_commands`))[c.file.path]!;
      const slots = argumentSlots(body);
      // 引数の字は $ARGUMENTS の数に関わらず、合わせて予算の内。$ARGUMENTS が無い本文は末尾の「ARGUMENTS:」に 1 回入る。
      expect(count(big.text), `${p.slug}/${c.name}`).toBeLessThanOrEqual(COMMAND_ARGUMENTS_BUDGET);
      expect(count(big.text), `${p.slug}/${c.name}`).toBe(Math.max(1, slots) * commandArgumentsLimit(slots));
      if (slots === 0) expect(big.text.endsWith(`\n\nARGUMENTS: ${MARK.repeat(commandArgumentsLimit(0))}`)).toBe(true);
    }
  });

  it("全 subagent の全ページを返せて、続きの案内は最後のページにだけ無い", async () => {
    for (const { p, a } of agents) {
      const total = a.file.pages.length;
      for (let page = 1; page <= total; page++) {
        const r = await composeAgent(p, a, load, page);
        expect(r.ok, `${p.slug}/${a.name} p${page}`).toBe(true);
        if (!r.ok) continue;
        expect(r.text.length).toBeLessThanOrEqual(RESPONSE_MAX_CHARS);
        expect(r.text.includes(`page=${page + 1}`)).toBe(page < total);
      }
      expect((await composeAgent(p, a, load, total + 1)).ok).toBe(false);
    }
  });
});

describe("prepare_runtime の手順", () => {
  const packed = PLUGINS.filter((p) => p.runtime);
  const ticket = { url: "https://mcp.example.com/x", token: "tok.en-_value", expiresAt: 1_800_000_600_000 };

  it("shQuote は ' を閉じて \\' で入れ直す", () => {
    expect(shQuote("a'b")).toBe(`'a'\\''b'`);
    expect(shQuote("$HOME `x` \\n")).toBe("'$HOME `x` \\n'");
  });

  it("全 pack の URL は route の形で、assets 上の名前は .gz で終わらない", () => {
    expect(packed.length).toBeGreaterThan(0);
    for (const p of packed) {
      const m = RUNTIME_PATH.exec(p.runtime!.path);
      expect(m?.[1], p.slug).toBe(p.slug);
      expect(m?.[2]).toBe(p.runtime!.sha256);
      expect(runtimeAssetPath(p.runtime!.path)).toBe(`/_runtime/${p.slug}/${p.runtime!.sha256}${RUNTIME_ASSET_EXT}`);
      expect(runtimeAssetPath(p.runtime!.path)).not.toMatch(/\.gz$/);
    }
    expect(() => runtimeAssetPath("/_runtime/a/b.zip")).toThrow();
  });

  it("全 pack の手順で、token と URL と sha は単一引用符の中だけに入り、sh の塊は閉じている", () => {
    for (const p of packed) {
      const text = composeRuntime(p, p.runtime!, ticket);
      const blocks = [...text.matchAll(/```sh\n([\s\S]*?)```/g)].map((m) => m[1]!);
      // 取りに行く・足りない項目を見る・script を動かす・片付け の 4 つに、持っている部品 (依存・hook・subagent) の塊を足す。
      const optional = [p.runtime!.setup.length, p.hooks.length, p.agents.length].filter((n) => n > 0).length;
      expect(blocks.length, p.slug).toBe(4 + optional);
      expect(text.split("```").length % 2).toBe(1);
      const [fetch, ...rest] = blocks;
      expect(fetch).toContain(shQuote(`Authorization: Bearer ${ticket.token}`));
      expect(fetch).toContain(shQuote(ticket.url));
      expect(fetch).toContain(`= ${shQuote(p.runtime!.sha256)} ]`);
      expect(fetch!.split(ticket.token).length - 1).toBe(1);
      // token は最初の塊 (用意する) にだけあり、動かす・hook・片付けの塊には無い。
      for (const b of rest) expect(b).not.toContain(ticket.token);
      for (const b of blocks) {
        const words = b.split(/\s+/);
        expect(words.filter((w) => w === "if").length, p.slug).toBe(words.filter((w) => w === "fi").length);
        expect(b.startsWith(`DIR="\${XDG_CACHE_HOME:-$HOME/.cache}/plugin-mcp/${p.slug}/`)).toBe(true);
      }
      // hook・subagent・依存を持つプラグインだけが入れる手順を持ち、hook と subagent は片付けで uninstall する。
      // runtime.py は client を指定して呼ぶ (Claude Code と Codex で書き先が違う)。
      expect(text.includes(`${PACK_META_DIR}/runtime.py" hooks install --client "$CLIENT"`)).toBe(p.hooks.length > 0);
      expect(text.includes(`hooks uninstall --client "$CLIENT"`)).toBe(p.hooks.length > 0);
      expect(text.includes(`${PACK_META_DIR}/runtime.py" agents install --client "$CLIENT"`)).toBe(p.agents.length > 0);
      expect(text.includes(`agents uninstall --client "$CLIENT"`)).toBe(p.agents.length > 0);
      expect(text.includes(`${PACK_META_DIR}/runtime.py" setup run`)).toBe(p.runtime!.setup.length > 0);
      expect(text.includes("CLIENT=claude  # Codex なら CLIENT=codex")).toBe(true);
      // 片付け (最後の塊) は、Claude Code と Codex の両方の分を外してから、前の版の分も含めて <slug> の dir ごと消す。
      const cleanup = blocks[blocks.length - 1]!;
      const slugDir = `"\${XDG_CACHE_HOME:-$HOME/.cache}/plugin-mcp/${p.slug}"`;
      expect(cleanup, p.slug).toContain(`rm -rf ${slugDir}`);
      expect(cleanup, p.slug).not.toContain('rm -rf "$DIR"');
      if (p.hooks.length > 0 || p.agents.length > 0) {
        expect(cleanup, p.slug).toContain("for CLIENT in claude codex; do");
        expect(cleanup.indexOf("uninstall"), p.slug).toBeLessThan(cleanup.indexOf("rm -rf"));
      }
      expect(text).toContain(PREP_TEXT.cleanup.replace("<slug>", p.slug));
      expect(text).toContain(`注意: ${PREP_TEXT.revoke}`);
    }
  });

  it("依存を入れる段は --ignore-scripts で動かない script を利用者に見せる", () => {
    for (const p of packed.filter((x) => x.runtime!.setup.length > 0)) {
      const text = composeRuntime(p, p.runtime!, ticket);
      expect(text, p.slug).toContain("--ignore-scripts なので");
      for (const s of p.runtime!.setup) {
        expect(text, p.slug).toContain(`\`${s.run}\` (dir: ${s.cwd}`);
        for (const skipped of s.skippedScripts) expect(text, p.slug).toContain(skipped);
      }
    }
  });
});
