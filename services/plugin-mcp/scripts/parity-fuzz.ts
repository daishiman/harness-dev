// 大量の fuzz による照合 (T10・手動)。vitest の fixture (2,000 件) より多くの入力で、移植元の Python と比べる。
//
// 使い方: pnpm parity:fuzz [種=1] [件数=8000] [回数=1]
//   例) pnpm parity:fuzz 1 8000 8   … 種 1〜8 で 8,000 件ずつ、計 64,000 件
// 予算なしの結果と、小さな予算で分けて再開した結果の両方を比べる (test/parity/compare.ts)。
import { spawnSync } from "node:child_process";
import path from "node:path";
import { type SchemaCase, compareSchemaCase } from "../test/parity/compare.ts";

const SERVICE = path.join(import.meta.dirname, "..");
const VALIDATOR_PY = path.join(SERVICE, "../../plugins/system-dev-planner/scripts/validate-json-schema-subset.py");
const ORACLE = path.join(SERVICE, "test/parity/oracle.py");

const [seedArg = "1", countArg = "8000", roundsArg = "1"] = process.argv.slice(2);
const firstSeed = Number(seedArg);
const count = Number(countArg);
const rounds = Number(roundsArg);
if (![firstSeed, count, rounds].every((n) => Number.isSafeInteger(n) && n >= 0)) {
  throw new Error("usage: pnpm parity:fuzz [種] [件数] [回数]");
}

let total = 0;
let bad = 0;
let maxCalls = 0;
for (let seed = firstSeed; seed < firstSeed + rounds; seed++) {
  const r = spawnSync("python3", ["-I", ORACLE, VALIDATOR_PY], {
    input: JSON.stringify({ fuzz: { seed, count }, cases: [] }),
    encoding: "utf8",
    maxBuffer: 1024 * 1024 * 1024,
  });
  if (r.status !== 0) throw new Error(`oracle.py が失敗しました: ${r.stderr}`);
  const { fuzz } = JSON.parse(r.stdout) as { fuzz: SchemaCase[] };
  for (const [i, c] of fuzz.entries()) {
    const res = compareSchemaCase({ ...c, name: `seed ${seed} #${i}` });
    total += 1;
    maxCalls = Math.max(maxCalls, res.maxCalls);
    if (res.mismatch !== null) {
      bad += 1;
      if (bad <= 10) console.log(`食い違い: ${res.mismatch}\n  schema=${c.schema}\n  instance=${c.instance}`);
    }
  }
  console.log(`種 ${seed}: ${fuzz.length} 件 (累計 ${total} 件・食い違い ${bad} 件)`);
}
console.log(`\n結果: ${total} 件中 食い違い ${bad} 件 (分けた再開の最大の呼び出し回数 ${maxCalls})`);
process.exitCode = bad === 0 ? 0 : 1;
