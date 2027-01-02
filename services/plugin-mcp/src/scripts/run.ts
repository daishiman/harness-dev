// run_script の本体 (T10)。TS 版の script を Worker の予算の中で動かし、応答の本文を返す。
//
// - 推論はしない。決定論の検査だけを動かす (課金の原則: Worker は推論しない)。
// - 権限の確認・監査・回数の制限は handler (T06) が毎回の呼び出しの前に済ませている。
//   ここで確かめるのは「この plugin にその script があるか」と引数・continuation だけ。
// - 結果の不合格 (FAIL) は正常な結果なので isError は false。引数の誤り・予算超過・途中の例外は true。
import { z } from "zod";
import { PLUGIN_BUNDLE, bundleKey } from "../catalog.ts";
import { RESPONSE_MAX_CHARS, RESPONSE_MAX_TOKENS, estimateTokens } from "../mcp/budget.ts";
import type { LoadBundle } from "../mcp/compose.ts";
import { issueContinuation, inputHash, verifyContinuation } from "./continuation.ts";
import {
  CONTINUATION_TTL_SEC,
  MAX_CALLS,
  MAX_INPUT_CHARS,
  OUTPUT_MAX_CHARS,
  OUTPUT_MAX_TOKENS,
  stepsBudget,
} from "./cpu-budget.ts";
import { PORTED_SCRIPTS, portedScriptsOf } from "./ported.ts";
import { PyJsonError, PySchemaError, pyJsonParse } from "./pyjson.ts";
import { PyRegexError } from "./pyregex.ts";
import { CursorError, stepSchemaSubset, violationLine } from "./validate-json-schema-subset.ts";
import { DEFAULT_MAX_CHARS, validateTitle } from "./validate-title.ts";

export interface RunRequest {
  plugin: string;
  script: string;
  args: unknown;
  continuation?: string | undefined;
}

export interface RunContext {
  /** users.id (GrantProps.userId)。continuation を利用者に結びつける。 */
  userId: string;
  /** CONTINUATION_SECRET。 */
  secret: string;
  nowMs: number;
  load: LoadBundle;
}

export interface RunResult {
  text: string;
  isError: boolean;
}

/** 題名 1 行としては十分に長く、結果の JSON が応答の予算に必ず収まる長さ (試験で確かめる)。 */
export const TITLE_MAX_CHARS = 1_000;
export const SCHEMA_PATH_RE = /^schemas\/[a-z0-9-]+\.schema\.json$/;

/** server.ts が tool の inputSchema に使う。run.ts でも同じ schema で確かめる。 */
export const SCRIPT_ARGS = {
  "validate-title": z
    .object({
      title: z.string().max(TITLE_MAX_CHARS).describe("検証する見出し1のタイトル"),
      maxChars: z.number().int().positive().optional().describe(`最大文字数 (既定 ${DEFAULT_MAX_CHARS})`),
    })
    .strict(),
  "validate-json-schema-subset": z
    .object({
      instance: z.string().max(MAX_INPUT_CHARS).describe("検証する JSON の本文 (文字列)"),
      schema: z.string().max(MAX_INPUT_CHARS).optional().describe("JSON Schema の本文。schemaPath と同時には渡さない"),
      schemaPath: z
        .string()
        .regex(SCHEMA_PATH_RE)
        .optional()
        .describe("プラグイン同梱の schema (例: schemas/feature-context.schema.json)"),
    })
    .strict(),
} as const;

export type ScriptId = keyof typeof SCRIPT_ARGS;

/** script ごとの args と結果の説明 (移植元の path は、下の SCRIPT_USAGE が PORTED_SCRIPTS から足す)。 */
const SCRIPT_HOW: Record<ScriptId, string> = {
  "validate-title": "args={title, maxChars?}。結果は元の script と同じ JSON (ok / checks / failed / nextAction)。",
  "validate-json-schema-subset":
    "args={instance, schema | schemaPath}。違反の一覧を返す。大きな入力は continuation で最大 " +
    `${MAX_CALLS} 回に分けて続ける。`,
};

/** 移植元の script (プラグインの根からの相対)。正本は ported.ts の PORTED_SCRIPTS の source (ここに写さない)。 */
function portedSources(id: ScriptId): string[] {
  return [...new Set(Object.values(PORTED_SCRIPTS).flatMap((list) => list.filter((s) => s.id === id).map((s) => s.source)))];
}

/**
 * tool の説明文に載せる、script ごとの使い方。先頭に移植元の path を置く
 * (skill の本文は元の script の path で書いてあるので、どの run_script の script に当たるかが分かる)。
 */
export const SCRIPT_USAGE = Object.fromEntries(
  (Object.keys(SCRIPT_HOW) as ScriptId[]).map((id) => {
    const sources = portedSources(id);
    return [id, sources.length > 0 ? `${sources.join("・")} の TS 版。${SCRIPT_HOW[id]}` : SCRIPT_HOW[id]];
  }),
) as Record<ScriptId, string>;

const err = (text: string): RunResult => ({ text, isError: true });

function fitsResponse(text: string): boolean {
  return text.length <= RESPONSE_MAX_CHARS && estimateTokens(text) <= RESPONSE_MAX_TOKENS;
}

export async function runPortedScript(req: RunRequest, ctx: RunContext): Promise<RunResult> {
  const available = portedScriptsOf(req.plugin).map((s) => s.id);
  if (!available.includes(req.script) || !(req.script in SCRIPT_ARGS)) {
    const list = available.length > 0 ? available.join(", ") : "なし";
    return err(`このプラグインに script「${req.script}」はありません。使えるもの: ${list}`);
  }
  const script = req.script as ScriptId;
  const parsed = SCRIPT_ARGS[script].safeParse(req.args ?? {});
  if (!parsed.success) return err(`args が正しくありません。\n${z.prettifyError(parsed.error)}`);

  const result =
    script === "validate-title"
      ? runTitle(parsed.data as z.infer<(typeof SCRIPT_ARGS)["validate-title"]>, req)
      : await runSchemaSubset(parsed.data as z.infer<(typeof SCRIPT_ARGS)["validate-json-schema-subset"]>, req, ctx);
  // 予算は組み立ての段階で守っている。万一の超過は、途中で切った本文を返さずに error にする。
  if (!fitsResponse(result.text)) return err("結果が応答の上限を超えました。入力を小さく分けて呼び直してください。");
  return result;
}

function runTitle(args: z.infer<(typeof SCRIPT_ARGS)["validate-title"]>, req: RunRequest): RunResult {
  if (req.continuation !== undefined) return err("validate-title は continuation を使いません。外して呼び直してください。");
  const result = validateTitle(args.title, args.maxChars ?? DEFAULT_MAX_CHARS);
  // 元の script と同じく JSON で返す。不合格 (ok=false) も正常な結果。
  return { text: JSON.stringify(result, null, 2), isError: false };
}

const SCRIPT = "validate-json-schema-subset";

async function runSchemaSubset(
  args: z.infer<(typeof SCRIPT_ARGS)["validate-json-schema-subset"]>,
  req: RunRequest,
  ctx: RunContext,
): Promise<RunResult> {
  if ((args.schema === undefined) === (args.schemaPath === undefined)) {
    return err("schema と schemaPath のどちらか一方だけを渡してください。");
  }
  let schemaText = args.schema;
  if (args.schemaPath !== undefined) {
    const files = await ctx.load(bundleKey(req.plugin, PLUGIN_BUNDLE));
    schemaText = files[args.schemaPath];
    if (schemaText === undefined) {
      const known = Object.keys(files)
        .filter((p) => SCHEMA_PATH_RE.test(p))
        .sort();
      return err(`schemaPath「${args.schemaPath}」はありません。使えるもの:\n${known.map((p) => `- ${p}`).join("\n")}`);
    }
  }
  const schemaBody = schemaText as string;

  const budget = stepsBudget(args.instance.length + schemaBody.length);
  if (budget === null) {
    return err(
      `入力が大きすぎて、MCP の 1 回の予算では検証を始められません (instance と schema の合計は ${MAX_INPUT_CHARS} 文字まで)。入力を分けて呼び直してください。`,
    );
  }

  const nowSec = Math.floor(ctx.nowMs / 1000);
  // 同一性の確かめは、同梱の schema でも本文で行う (deploy で schema が変われば続きは使えない)。
  const scope = {
    userId: ctx.userId,
    plugin: req.plugin,
    script: SCRIPT,
    hash: await inputHash([SCRIPT, args.instance, schemaBody]),
  };
  let cursor: string | null = null;
  let call = 1;
  let before = 0;
  if (req.continuation !== undefined) {
    const v = await verifyContinuation(ctx.secret, req.continuation, scope, nowSec);
    if (!v.ok) {
      const why =
        v.reason === "expired"
          ? "期限 (15 分) が切れています"
          : v.reason === "mismatch"
            ? "別の入力・別の利用者・別の script のものです"
            : "読み取れません";
      return err(`continuation が使えません (${why})。continuation を付けずに、最初から呼び直してください。`);
    }
    ({ cursor, call, total: before } = v.state);
  }

  let step: ReturnType<typeof stepSchemaSubset>;
  try {
    const instance = pyJsonParse(args.instance);
    const schema = pyJsonParse(schemaBody);
    step = stepSchemaSubset(instance, schema, cursor, {
      budget,
      maxOutputTokens: OUTPUT_MAX_TOKENS,
      maxOutputChars: OUTPUT_MAX_CHARS,
    });
  } catch (e) {
    return err(describeFailure(e));
  }

  const total = before + step.violations.length;
  const lines = step.violations.map(violationLine);
  const body = lines.length > 0 ? `\nこの呼び出しの違反 ${lines.length} 件:\n${lines.join("\n")}` : "";
  const head = `${SCRIPT} (${req.plugin})`;

  if (step.cursor === null) {
    const verdict = total === 0 ? "OK — 違反はありません" : `FAIL — 違反 ${total} 件`;
    const across = call > 1 ? ` (${call} 回の呼び出しの通算。前の呼び出しの違反も合わせて直してください)` : "";
    return { text: `${head}: ${verdict}${across}${body}`, isError: false };
  }

  if (call >= MAX_CALLS) {
    return err(
      `${head}: 未完了 — ${MAX_CALLS} 回の呼び出しで検証を終えられませんでした (ここまでの違反 ${total} 件)。` +
        `入力を分けて (配列を分割する・部分ごとに schema を当てる)、continuation を付けずに呼び直してください。${body}`,
    );
  }
  const issued = await issueContinuation(ctx.secret, scope, { cursor: step.cursor, call: call + 1, total }, nowSec);
  if (!issued.ok) {
    return err(
      `${head}: 未完了 — 入れ子が深すぎて続きの位置を預けられません (ここまでの違反 ${total} 件)。` +
        `入力を分けて、continuation を付けずに呼び直してください。${body}`,
    );
  }
  return {
    text:
      `${head}: 途中 — ここまでの違反 ${total} 件 (呼び出し ${call}/${MAX_CALLS})${body}\n\n` +
      `続きがあります。args は変えずに、continuation に次の値を入れて run_script をもう一度呼んでください ` +
      `(${CONTINUATION_TTL_SEC / 60} 分以内):\n${issued.token}`,
    isError: false,
  };
}

function describeFailure(e: unknown): string {
  if (e instanceof PyJsonError) return `JSON として読めません: ${e.message}`;
  if (e instanceof PyRegexError) {
    return e.unsupported
      ? `schema の pattern に、MCP では検証できない正規表現があります: ${e.message}。手元の元の script で検証してください。`
      : `schema の pattern が正規表現として正しくありません (元の script でも例外になります): ${e.message}`;
  }
  if (e instanceof PySchemaError) {
    return `schema の形がこの検証器で扱えません (元の script でも例外になります): ${e.message}`;
  }
  if (e instanceof CursorError) return "continuation の位置が入力と合いません。continuation を付けずに呼び直してください。";
  if (e instanceof RangeError) return "入力の入れ子が深すぎるか大きすぎて検証できません。入力を分けて呼び直してください。";
  return "検証の途中で想定外の失敗が起きました。入力を分けて呼び直してください。";
}
