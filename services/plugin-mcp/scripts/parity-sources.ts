// 照合の正解を作った移植元の一覧と、その sha256 (T10)。
// fixture を作ったときの hash を fixtures.json に残し、試験のたびに今の hash と比べる
// (移植元が変わったのに fixture を作り直していなければ、試験が落ちて気づける)。
// vitest.config.ts (Node) と scripts/gen-parity-fixtures.ts が使う。Worker の中では読まない。
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import path from "node:path";

/** repo の根からの path。 */
export const PARITY_SOURCES = [
  "plugins/system-dev-planner/scripts/validate-json-schema-subset.py",
  "plugins/x-longpost-creator/scripts/validate-title.js",
  "plugins/x-longpost-creator/scripts/lib/text-rules.js",
] as const;

export type ParitySource = (typeof PARITY_SOURCES)[number];

export function paritySourceHashes(repoRoot: string): Record<ParitySource, string> {
  const out = {} as Record<ParitySource, string>;
  for (const rel of PARITY_SOURCES) {
    out[rel] = createHash("sha256").update(readFileSync(path.join(repoRoot, rel))).digest("hex");
  }
  return out;
}
