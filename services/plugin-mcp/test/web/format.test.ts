// 表示用の pure な関数 (web/format.ts) の試験。DOM を持たないので、workerd の vitest でそのまま試せる。
import { describe, expect, it } from "vitest";
import { EXCLUDED_KINDS, EXCLUDED_VIAS, ROUTE_TEXT } from "../../src/catalog.ts";
import { ROUTE_ROW } from "../../src/route-table.ts";
import {
  bytesToMb,
  excludedFilesLabel,
  excludedKindLabel,
  formatDate,
  formatDateTime,
  groupExcluded,
  groupHooks,
  methodLabel,
  viaLabel,
} from "../../web/format.ts";
import formatSource from "../../web/format.ts?raw";

describe("groupHooks", () => {
  it("同じ event と matcher の組を数え、最初に出た順を保つ", () => {
    const hooks = [
      { event: "PreToolUse", matcher: "Bash|Write" },
      { event: "PostToolUse", matcher: "Bash" },
      { event: "SessionStart", matcher: "" },
      { event: "PostToolUse", matcher: "Bash" },
    ];
    expect(groupHooks(hooks)).toEqual([
      { event: "PreToolUse", matcher: "Bash|Write", count: 1 },
      { event: "PostToolUse", matcher: "Bash", count: 2 },
      { event: "SessionStart", matcher: "", count: 1 },
    ]);
  });

  it("matcher が違えば別の組にする (event が同じでも)", () => {
    const grouped = groupHooks([
      { event: "PostToolUse", matcher: "Bash" },
      { event: "PostToolUse", matcher: "" },
    ]);
    expect(grouped.map((g) => g.count)).toEqual([1, 1]);
  });

  it("まとめても合計の件数は変わらない", () => {
    const hooks = Array.from({ length: 7 }, (_, i) => ({ event: i % 2 === 0 ? "A" : "B", matcher: "" }));
    expect(groupHooks(hooks).reduce((n, g) => n + g.count, 0)).toBe(7);
  });

  it("空なら空", () => {
    expect(groupHooks([])).toEqual([]);
  });
});

describe("runtime の表示", () => {
  it("bytes を MB (小数 1 桁) にする", () => {
    expect(bytesToMb(422_998)).toBe("0.4");
  });

  it("部品の数はファイルの数だと分かる名前にする (名前がもうファイルなら重ねない)", () => {
    expect(excludedFilesLabel("hook", 4)).toBe("フックのファイル 4件");
    expect(excludedFilesLabel("script", 1234)).toBe("スクリプトのファイル 1,234件");
    expect(excludedFilesLabel("test", 65)).toBe("試験のファイル 65件");
    expect(excludedFilesLabel("binary", 2)).toBe("画像などのファイル 2件");
  });

  it("部品の種類の名前は src/route-table.ts の ROUTE_ROW の userLabel をそのまま使う (画面に表を持たない)", () => {
    for (const kind of EXCLUDED_KINDS) expect(excludedKindLabel(kind), kind).toBe(ROUTE_ROW[kind].userLabel);
    expect(formatSource).not.toContain("EXCLUDED_LABELS");
  });

  it("届け方の句は src/catalog.ts の ROUTE_TEXT をそのまま使う (画面に写しを持たない)", () => {
    for (const via of EXCLUDED_VIAS) expect(viaLabel(via)).toBe(ROUTE_TEXT[via]);
  });

  it("届かないものは、届け方 (EXCLUDED_VIAS の順) ごとにまとめ、種類 (EXCLUDED_KINDS の順) ごとにファイルを数える", () => {
    const entries = [
      { path: "hooks/hooks.json", kind: "hook" as const, via: "pack" as const },
      { path: "agents/", kind: "agent" as const, via: "agent" as const, files: 7 },
      { path: "scripts/a.py", kind: "script" as const, via: "pack" as const },
      { path: "hooks/", kind: "hook" as const, via: "pack" as const, files: 3 },
      { path: "commands/", kind: "command" as const, via: "prompt" as const, files: 2 },
      { path: "tests/", kind: "test" as const, via: "none" as const, files: 65 },
    ];
    const groups = groupExcluded(entries);
    expect(groups.map((g) => g.via)).toEqual(EXCLUDED_VIAS.filter((v) => entries.some((e) => e.via === v)));
    const pack = groups.find((g) => g.via === "pack");
    expect(pack?.files).toBe(5);
    expect(pack?.kinds).toEqual([
      { kind: "hook", files: 4 },
      { kind: "script", files: 1 },
    ]);
    // 項目は目録に出てきた順のまま
    expect(pack?.items.map((e) => e.path)).toEqual(["hooks/hooks.json", "scripts/a.py", "hooks/"]);
    expect(groups.reduce((n, g) => n + g.files, 0)).toBe(1 + 7 + 1 + 3 + 2 + 65);
    expect(groupExcluded([])).toEqual([]);
  });
});

describe("アカウントの画面の表示", () => {
  it("日時が無い・読めないときは「記録なし」にする (Invalid Date を出さない)", () => {
    for (const v of [null, undefined, Number.NaN, Number.POSITIVE_INFINITY]) {
      expect(formatDateTime(v)).toBe("記録なし");
      expect(formatDate(v)).toBe("記録なし");
    }
    expect(formatDate(Date.UTC(2026, 10, 26, 3))).toMatch(/^2026年11月2[56]日$/);
  });

  it("本人の操作 (event=account) と、管理者が member にした同じ操作 (event=admin) を書き分ける", () => {
    expect(methodLabel("account", "session.revoke")).toBe("ほかの端末のログインを終了");
    expect(methodLabel("admin", "session.revoke")).toBe("ログインを終了");
    expect(methodLabel("account", "connection.list")).toBe("自分の MCP の接続を表示");
    expect(methodLabel("admin", "connection.revoke")).toBe("MCP の接続を切断");
    expect(methodLabel("account", "no.such")).toBe("その他のアカウントの操作");
  });
});
