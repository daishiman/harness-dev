// TS 版を Worker で動かす script の一覧 (T10)。build-bundles はここに載ったものを G4 の一覧から外す。
// 純粋なデータだけを置く (build の node からも読むため、実装は import しない)。
import type { PortedScriptMeta } from "../catalog.ts";

export const PORTED_SCRIPTS: Record<string, PortedScriptMeta[]> = {
  "x-longpost-creator": [
    {
      id: "validate-title",
      source: "scripts/validate-title.js",
      title: "見出し1タイトルの絶対ルール検証 (T1〜T6)",
    },
  ],
  "system-dev-planner": [
    {
      id: "validate-json-schema-subset",
      source: "scripts/validate-json-schema-subset.py",
      title: "JSON Schema サブセットによる決定論検証",
    },
  ],
};

/**
 * プラグインの移植済み script。一覧に無い名前は空 (Object の prototype の名前 (constructor・toString など) も、
 * 一覧の own property ではないので空。`PORTED_SCRIPTS[plugin] ?? []` と引くと関数が返り、.some などで落ちる)。
 * 一覧を名前で引くところは、ここだけを通す。
 */
export function portedScriptsOf(plugin: string): readonly PortedScriptMeta[] {
  return Object.hasOwn(PORTED_SCRIPTS, plugin) ? (PORTED_SCRIPTS[plugin] as PortedScriptMeta[]) : [];
}

export function isPorted(plugin: string, source: string): boolean {
  return portedScriptsOf(plugin).some((s) => s.source === source);
}
