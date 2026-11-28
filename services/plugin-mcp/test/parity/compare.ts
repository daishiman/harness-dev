// 移植元の正解と TS 版を比べる共通の手順 (T10)。
// vitest の試験 (workerd の中) と scripts/parity-fuzz.ts (Node) の両方から使うので、実行環境に依らない
// 純粋な TS だけで書く。
import { PyJsonError, pyJsonParse } from "../../src/scripts/pyjson.ts";
import { PyRegexError } from "../../src/scripts/pyregex.ts";
import { schemaViolations, stepSchemaSubset } from "../../src/scripts/validate-json-schema-subset.ts";
import { type TitleResult, validateTitle } from "../../src/scripts/validate-title.ts";

export type Expected = { ok: string[] } | { error: string };

export interface SchemaCase {
  name?: string;
  instance: string;
  schema: string;
  result: Expected;
  /** TS 版が「MCP では検証できない」(PyRegexError unsupported) と断るべき入力。 */
  expectUnsupported?: boolean;
  /** 分けて再開する試験の予算 (省略時は RESUME_BUDGETS)。深い入力は小さな予算だと O(深さ²) で遅いので大きめにする。 */
  resumeBudgets?: readonly number[];
}

/** 分けて再開する試験の予算 (歩)。出力の上限も小さくして、出力で止まる経路も通す。 */
export const RESUME_BUDGETS = [1, 2, 3, 6] as const;
const MAX_RESUME_CALLS = 1_000_000;

type Outcome = { ok: string[] } | { error: string; unsupported: boolean };

function run(fn: () => string[]): Outcome {
  try {
    return { ok: fn() };
  } catch (e) {
    return { error: (e as Error).name, unsupported: e instanceof PyRegexError && e.unsupported };
  }
}

const same = (a: string[], b: string[]) => a.length === b.length && a.every((x, i) => x === b[i]);

export interface CompareResult {
  /** 食い違いの説明。一致なら null。 */
  mismatch: string | null;
  /** 分けて再開したときの最大の呼び出し回数 (参考)。 */
  maxCalls: number;
}

export function compareSchemaCase(c: SchemaCase): CompareResult {
  const label = c.name ?? `schema=${c.schema.slice(0, 120)} instance=${c.instance.slice(0, 80)}`;
  let instance;
  let schema;
  try {
    instance = pyJsonParse(c.instance);
    schema = pyJsonParse(c.schema);
  } catch (e) {
    // 元は json.loads で読めている。TS で読めなければそれ自体が食い違い。
    const why = e instanceof PyJsonError ? e.message : String(e);
    return { mismatch: `${label}: TS で JSON を読めません (${why})`, maxCalls: 0 };
  }

  const whole = run(() => schemaViolations(instance, schema));
  if (c.expectUnsupported) {
    const okUnsupported = "error" in whole && whole.unsupported;
    return {
      mismatch: okUnsupported ? null : `${label}: unsupported で断るはずが ${JSON.stringify(whole)}`,
      maxCalls: 0,
    };
  }
  if ("error" in whole && whole.unsupported) {
    return { mismatch: `${label}: 元は検証できるのに TS が unsupported で断りました`, maxCalls: 0 };
  }
  const exp = c.result;
  if ("error" in exp) {
    if (!("error" in whole)) return { mismatch: `${label}: 元は ${exp.error} で止まるのに TS は完了しました`, maxCalls: 0 };
  } else if (!("ok" in whole) || !same(whole.ok, exp.ok)) {
    return { mismatch: `${label}: 違反が違います\n  元: ${JSON.stringify(exp.ok)}\n  TS: ${JSON.stringify(whole)}`, maxCalls: 0 };
  }

  // 分けて再開: 小さな予算で最後まで回し、つないだ結果が元と同じになるか。
  let maxCalls = 0;
  for (const budget of c.resumeBudgets ?? RESUME_BUDGETS) {
    const limits = { budget, maxOutputTokens: budget * 7, maxOutputChars: budget * 40 };
    const acc: string[] = [];
    let cursor: string | null = null;
    let calls = 0;
    let stepError: string | null = null;
    try {
      do {
        const r = stepSchemaSubset(instance, schema, cursor, limits);
        acc.push(...r.violations);
        cursor = r.cursor;
        calls += 1;
        if (calls > MAX_RESUME_CALLS) throw new Error("進まない (同じ場所で止まり続けています)");
      } while (cursor !== null);
    } catch (e) {
      stepError = `${(e as Error).name}: ${(e as Error).message}`;
    }
    maxCalls = Math.max(maxCalls, calls);
    const ok =
      "error" in exp
        ? stepError !== null && !stepError.startsWith("CursorError") && !stepError.startsWith("Error: 進まない")
        : stepError === null && same(acc, exp.ok);
    if (!ok) {
      return {
        mismatch: `${label}: budget=${budget} で分けた結果が違います (${stepError ?? JSON.stringify(acc)})`,
        maxCalls,
      };
    }
  }
  return { mismatch: null, maxCalls };
}

export interface TitleCase {
  name: string;
  title: string;
  max: number;
  /** 元の script の終了コード (0 = PASS / 1 = FAIL / 2 = 引数の誤り)。 */
  exit: number;
  /** 元の script の stdout の JSON (exit 2 のときは null)。 */
  output: (Omit<TitleResult, "nextAction"> & { nextAction: string | null }) | null;
}

/** 判定の部分 (nextAction 以外) と終了コードを比べる。nextAction は MCP 向けに書き換えている。 */
export function compareTitleCase(c: TitleCase): string | null {
  if (c.exit === 2) {
    // 元は引数を断る。TS は run.ts の zod (正の整数) で断る。ここでは「断る側の値」であることだけ確かめる。
    return Number.isInteger(c.max) && c.max > 0 ? `${c.name}: 元は exit 2 なのに max=${c.max} は正の整数です` : null;
  }
  if (c.output === null) return `${c.name}: 元の出力がありません`;
  const got = validateTitle(c.title, c.max);
  const { nextAction: _a, ...gotJudge } = got;
  const { nextAction: _b, ...expJudge } = c.output;
  if (JSON.stringify(gotJudge) !== JSON.stringify(expJudge)) {
    return `${c.name}: 判定が違います\n  元: ${JSON.stringify(expJudge)}\n  TS: ${JSON.stringify(gotJudge)}`;
  }
  if ((c.exit === 0) !== got.ok) return `${c.name}: 終了コード ${c.exit} と ok=${got.ok} が合いません`;
  if ((got.nextAction === null) !== got.ok) return `${c.name}: nextAction は FAIL のときだけ出します`;
  return null;
}
