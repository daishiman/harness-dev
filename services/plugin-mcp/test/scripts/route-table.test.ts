// 部品の種類ごとの届け方の表 (src/route-table.ts) が、目録の種類・届け方 (src/catalog.ts) とそろっているか。
import { describe, expect, it } from "vitest";
import { EXCLUDED_KINDS, PLUGIN_DIR_REASON, ROUTE_VIAS, type RouteKind, type RouteVia } from "../../src/catalog.ts";
import { ROUTE_ROW, ROUTE_TABLE, type RouteTableKind, type RouteTableVia } from "../../src/route-table.ts";

// 名前の型が目録と違えば tsc が止める (route-table.ts は import を持たないので、型をここで突き合わせる)。
type Same<A, B> = [A] extends [B] ? ([B] extends [A] ? true : false) : false;
const kindsSame: Same<RouteTableKind, RouteKind> = true;
const viasSame: Same<RouteTableVia, RouteVia> = true;

describe("ROUTE_TABLE", () => {
  it("行は本文の後に EXCLUDED_KINDS の順で、種類ごとに 1 行", () => {
    expect(kindsSame && viasSame).toBe(true);
    expect(ROUTE_TABLE.map((r) => r.kind)).toStrictEqual(["text", ...EXCLUDED_KINDS]);
    for (const r of ROUTE_TABLE) expect(ROUTE_ROW[r.kind]).toBe(r);
  });

  it("届け方は ROUTE_VIAS の名前か null (ファイルごとに決める)", () => {
    for (const r of ROUTE_TABLE) {
      if (r.via !== null) expect(ROUTE_VIAS).toContain(r.via);
    }
  });

  it("本文に入るのは text だけで、pack に入らないのは試験のファイルだけ", () => {
    expect(ROUTE_TABLE.filter((r) => r.inBody).map((r) => r.kind)).toStrictEqual(["text"]);
    expect(ROUTE_TABLE.filter((r) => r.inPack === false).map((r) => r.kind)).toStrictEqual(["test"]);
  });

  it("取り消した後に手元に残るかは、pack に入るかと同じ", () => {
    for (const r of ROUTE_TABLE) expect(r.keptAfterRevoke).toBe(r.inPack);
  });

  it("プラグイン直下の dir で決める種類には、本文に入れない理由がある (PLUGIN_DIR_REASON)", () => {
    const levels = ROUTE_TABLE.filter((r) => r.plugin_level_dir !== null);
    expect(levels.map((r) => r.plugin_level_dir)).toStrictEqual(["agents", "commands", "hooks"]);
    for (const r of levels) expect(Object.hasOwn(PLUGIN_DIR_REASON, r.kind)).toBe(true);
  });

  it("画面と G4 の一覧に出す名前は、どの行にもある", () => {
    for (const r of ROUTE_TABLE) {
      expect(r.adminLabel.length).toBeGreaterThan(0);
      expect(r.userLabel.length).toBeGreaterThan(0);
      expect(r.g4Label.length).toBeGreaterThan(0);
    }
    expect(new Set(ROUTE_TABLE.map((r) => r.g4Label)).size).toBe(ROUTE_TABLE.length);
  });
});
