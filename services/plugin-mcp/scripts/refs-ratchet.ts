// 入口の本文 (SKILL.md・agent・command) が指す path のうち、解けないもの (routes.json の unresolvedRefs) の数の歯止め。
// 基準はプラグインごとの数で、scripts/unresolved-refs-baseline.json に置く (書いていないプラグインは 0)。
// - 基準より増えたら build を止める (新しく足した参照の欠けを、WARN だけで通さない)。
// - 減ったら止めずに、基準を下げるよう言う (下げた基準は人が commit する)。
// node の import を持たない (test/scripts/refs-ratchet.test.ts が直に呼ぶ)。

export type RefsCounts = Record<string, number>;

/** 基準の file の文を読む。形が崩れていたら throw する (基準が無いまま、黙って比べずに通さない)。 */
export function readRefsBaseline(text: string, where: string): RefsCounts {
  let doc: unknown;
  try {
    doc = JSON.parse(text);
  } catch {
    throw new Error(`${where} を JSON として読めません`);
  }
  const counts = typeof doc === "object" && doc !== null && !Array.isArray(doc) ? (doc as Record<string, unknown>).counts : undefined;
  if (typeof counts !== "object" || counts === null || Array.isArray(counts)) {
    throw new Error(`${where} の counts は「プラグインの slug → 数」の object にしてください`);
  }
  for (const [slug, n] of Object.entries(counts)) {
    if (!Number.isInteger(n) || (n as number) < 0) throw new Error(`${where} の counts.${slug} は 0 以上の整数にしてください`);
  }
  return counts as RefsCounts;
}

export interface RefsRatchet {
  /** 基準より増えたプラグイン (「slug: 今の数 (基準 n)」。slug の順)。1 件でもあれば build を止める。 */
  raised: string[];
  /** 基準より減ったプラグイン (同じ形)。基準を下げてよい。 */
  lowered: string[];
}

/** 今の数を基準と比べる。どちらかにだけあるプラグインは、無い側を 0 とみる。 */
export function refsRatchet(now: RefsCounts, baseline: RefsCounts): RefsRatchet {
  const raised: string[] = [];
  const lowered: string[] = [];
  for (const slug of [...new Set([...Object.keys(now), ...Object.keys(baseline)])].sort()) {
    const n = Object.hasOwn(now, slug) ? now[slug]! : 0;
    const b = Object.hasOwn(baseline, slug) ? baseline[slug]! : 0;
    if (n > b) raised.push(`${slug}: ${n} 件 (基準 ${b} 件)`);
    else if (n < b) lowered.push(`${slug}: ${n} 件 (基準 ${b} 件)`);
  }
  return { raised, lowered };
}
