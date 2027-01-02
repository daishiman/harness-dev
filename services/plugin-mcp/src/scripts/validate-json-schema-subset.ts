// plugins/system-dev-planner/scripts/validate-json-schema-subset.py の schema_violations の移植 (T10)。
//
// 違反の文言と順序は元と同じにする (test/parity で Python 3.11 と照合)。元は schema の形を確かめずに
// 動くので、`required` が文字列なら 1 文字ずつ回り、`enum` が文字列なら部分一致になる。こうした
// Python の動的な挙動も写す。元が例外で止まる入力は PySchemaError を投げる (文言は同じでなくてよい)。
//
// Workers Free の CPU 予算に収めるため、検証は「歩 (step)」で数えて途中で止められる:
//   - 1 歩 = frame に入る 1 回・ループの 1 回・enum や const の node 1 つ。
//   - 予算を超えそうになったら Suspend を投げ、巻き戻りながら各 frame の位置を cursor に書き足す。
//   - 続きは cursor を根から辿り直して再開する。辿り直しの歩は数えるが「進んだ」とは数えない。
//   - この呼び出しで 1 歩も進んでいないときは止めない (同じ場所で止まり続けないため)。
import { estimateTokens } from "../mcp/budget.ts";
import {
  type PyMap,
  type PyValue,
  PyFloat,
  PySchemaError,
  canonical,
  isPyMap,
  isPyNumber,
  pyEq,
  pyIn,
  pyLen,
  pyLess,
  pyRepr,
  pyStr,
  pyStrCmp,
  pyTruthy,
} from "./pyjson.ts";
import { isPyDateTimeWithTz } from "./pydatetime.ts";
import { compilePyRegex } from "./pyregex.ts";

/** 検証の入れ子の上限。Python は既定の再帰の上限 (1000) の手前で RecursionError になる。 */
export const MAX_DEPTH = 900;
/** 1 件の違反を表示するときの上限 (path が長いときに応答の予算を守るため)。 */
export const MESSAGE_DISPLAY_MAX_CHARS = 400;

/**
 * 応答に載せる 1 行。出力の上限はこの行の長さで数える (run.ts も同じ関数で行を作る)。
 * key に入った改行などの制御文字が一覧の行を壊さないよう `\uXXXX` で見せ、長すぎる行は切る
 * (切る位置で surrogate の対を割らない)。判定 (違反の本文) は変えない。表示だけの加工。
 */
export function violationLine(message: string): string {
  let shown = message.replace(
    /[\u0000-\u001f\u007f\u2028\u2029]/g,
    (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, "0")}`,
  );
  if (shown.length > MESSAGE_DISPLAY_MAX_CHARS) {
    let cut = MESSAGE_DISPLAY_MAX_CHARS;
    const last = shown.charCodeAt(cut - 1);
    if (last >= 0xd800 && last <= 0xdbff) cut -= 1;
    shown = `${shown.slice(0, cut)}…（省略）`;
  }
  return `- ${shown}`;
}

/** cursor が入力と合わない (署名済みの token なら起きないはずの不整合)。 */
export class CursorError extends Error {
  override name = "CursorError";
}

// ---- Python の動的な挙動 ----

function typeName(v: PyValue): string {
  if (v === null) return "NoneType";
  if (typeof v === "boolean") return "bool";
  if (typeof v === "number" || typeof v === "bigint") return "int";
  if (v instanceof PyFloat) return "float";
  if (typeof v === "string") return "str";
  if (Array.isArray(v)) return "list";
  return "dict";
}

const isHashable = (v: PyValue) => !Array.isArray(v) && !isPyMap(v);

/** `for x in v` で回る要素。str は code point、dict は key。 */
function pyIter(v: PyValue): PyValue[] {
  if (Array.isArray(v)) return v;
  if (typeof v === "string") return [...v];
  if (isPyMap(v)) return [...v.keys()];
  throw new PySchemaError(`'${typeName(v)}' object is not iterable`);
}

const isHigh = (c: number) => c >= 0xd800 && c <= 0xdbff;
const isLow = (c: number) => c >= 0xdc00 && c <= 0xdfff;

/** Python の `sub in s` (code point の列としての部分一致。surrogate の対を割る一致は数えない)。 */
function pyStrContains(s: string, sub: string): boolean {
  if (sub === "") return true;
  const first = sub.charCodeAt(0);
  const last = sub.charCodeAt(sub.length - 1);
  for (let at = s.indexOf(sub); at >= 0; at = s.indexOf(sub, at + 1)) {
    if (isLow(first) && at > 0 && isHigh(s.charCodeAt(at - 1))) continue;
    const end = at + sub.length;
    if (isHigh(last) && end < s.length && isLow(s.charCodeAt(end))) continue;
    return true;
  }
  return false;
}

/** Python の `x in container`。 */
function pyContains(container: PyValue, x: PyValue): boolean {
  if (Array.isArray(container)) return pyIn(x, container);
  if (typeof container === "string") {
    if (typeof x !== "string") {
      throw new PySchemaError(`'in <string>' requires string as left operand, not ${typeName(x)}`);
    }
    return pyStrContains(container, x);
  }
  if (isPyMap(container)) {
    if (!isHashable(x)) throw new PySchemaError(`unhashable type: '${typeName(x)}'`);
    // dict の key は文字列だけなので、文字列以外は (等しい key が無く) 含まれない。
    return typeof x === "string" && container.has(x);
  }
  throw new PySchemaError(`argument of type '${typeName(container)}' is not iterable`);
}

/** Python の `v[:n]` (prefixItems)。list と str 以外は TypeError。 */
function pySliceHead(v: PyValue, n: number): PyValue[] {
  if (Array.isArray(v)) return v.slice(0, n);
  if (typeof v === "string") return [...v].slice(0, n);
  if (isPyMap(v)) throw new PySchemaError("unhashable type: 'slice'");
  throw new PySchemaError(`'${typeName(v)}' object is not subscriptable`);
}

/** Python の `len(v)` (prefixItems の長さ)。 */
function pyLenAny(v: PyValue): number {
  if (Array.isArray(v)) return v.length;
  if (typeof v === "string") return pyLen(v);
  if (isPyMap(v)) return v.size;
  throw new PySchemaError(`object of type '${typeName(v)}' has no len()`);
}

/** dict の `.get(key)` (無ければ None、既定値つき)。 */
function get(schema: PyMap, key: string, fallback: PyValue = null): PyValue {
  return schema.has(key) ? (schema.get(key) as PyValue) : fallback;
}

const TYPE_CHECKS: Record<string, (v: PyValue) => boolean> = {
  object: isPyMap,
  array: Array.isArray,
  string: (v) => typeof v === "string",
  integer: (v) => typeof v === "number" || typeof v === "bigint",
  number: isPyNumber,
  boolean: (v) => typeof v === "boolean",
  null: (v) => v === null,
};

/** `_type_matches`。any() なので、一致した後ろの要素は評価しない (unhashable でも例外にならない)。 */
function typeMatches(value: PyValue, expected: PyValue): boolean {
  const choices = Array.isArray(expected) ? expected : [expected];
  for (const kind of choices) {
    if (!isHashable(kind)) throw new PySchemaError(`unhashable type: '${typeName(kind)}'`);
    if (typeof kind === "string" && Object.hasOwn(TYPE_CHECKS, kind) && TYPE_CHECKS[kind]!(value)) return true;
  }
  return false;
}

/** `_resolve_local_ref`。 */
function resolveLocalRef(root: PyValue, ref: PyValue): PyMap {
  if (typeof ref !== "string") throw new PySchemaError(`'${typeName(ref)}' object has no attribute 'startswith'`);
  if (!ref.startsWith("#/")) throw new PySchemaError(`unsupported non-local schema ref: ${ref}`);
  let value: PyValue = root;
  for (const raw of ref.slice(2).split("/")) {
    const key = raw.replaceAll("~1", "/").replaceAll("~0", "~");
    if (!isPyMap(value) || !value.has(key)) throw new PySchemaError(`unresolved local schema ref: ${ref}`);
    value = value.get(key) as PyValue;
  }
  if (!isPyMap(value)) throw new PySchemaError(`schema ref does not resolve to object: ${ref}`);
  return value;
}

/** schema が dict でないときに Python が出す例外の種類 (`"$ref" in schema` か `schema.get`)。 */
function nonDictSchemaMessage(schema: PyValue): string {
  if (typeof schema === "string" || Array.isArray(schema)) return `'${typeName(schema)}' object has no attribute 'get'`;
  return `argument of type '${typeName(schema)}' is not iterable`;
}

// 正規表現は isolate の中で使い回す (Python の re も compile の結果を cache する)。
const REGEX_CACHE_MAX = 128;
const regexCache = new Map<string, RegExp>();

function pySearch(pattern: PyValue, value: string): boolean {
  if (typeof pattern !== "string") {
    throw new PySchemaError(
      isHashable(pattern) ? "first argument must be string or compiled pattern" : `unhashable type: '${typeName(pattern)}'`,
    );
  }
  let rx = regexCache.get(pattern);
  if (!rx) {
    rx = compilePyRegex(pattern); // PyRegexError はそのまま外へ (Python の re.error に当たる)
    if (regexCache.size >= REGEX_CACHE_MAX) regexCache.delete(regexCache.keys().next().value as string);
    regexCache.set(pattern, rx);
  }
  return rx.test(value);
}

/** 比較や符号化で触る node の数 (歩の見積り)。入れ物は object なので WeakMap で覚える。 */
const nodeCache = new WeakMap<object, number>();
function nodes(v: PyValue): number {
  if (Array.isArray(v) || isPyMap(v)) {
    const hit = nodeCache.get(v);
    if (hit !== undefined) return hit;
    let n = 1;
    for (const child of Array.isArray(v) ? v : v.values()) n += nodes(child);
    nodeCache.set(v, n);
    return n;
  }
  return 1;
}

// ---- 歩で止められる検証機械 ----

/** pattern の照合で 1 歩に数える文字数 (線形の正規表現を前提にした見積り)。 */
const PATTERN_CHARS_PER_STEP = 100;

// frame の中の段 (Python の schema_violations の上から順)。cursor の 1 項は「段 + 添字」。
const P_ENTRY = 0; // $ref の解決、または type・const・enum・文字列・数の検査
const P_REQUIRED = 1;
const P_PROPS = 2;
const P_EXTRA = 3;
const P_PROPCOUNT = 4;
const P_ITEMCHECK = 5; // minItems・maxItems・uniqueItems
const P_PREFIX = 6;
const P_ITEMS = 7;
const P_ALLOF = 8;
const P_IF = 9; // 添字は probe の旗 (0/1)
const P_THEN = 10;
const P_DONE = 11;

type Pos = readonly [phase: number, i: number];

class Suspend {
  /** 葉から根の順。最後に反転して cursor にする。 */
  readonly trail: string[] = [];
}

const encodePos = (phase: number, i: number) => `${phase.toString(36)}${i.toString(36)}`;

function decodeCursor(cursor: string): Pos[] {
  const parts = cursor.split(".");
  return parts.map((p) => {
    if (!/^[0-9a][0-9a-z]+$/.test(p)) throw new CursorError("cursor の形が正しくありません");
    const phase = Number.parseInt(p[0]!, 36);
    const i = Number.parseInt(p.slice(1), 36);
    if (!Number.isSafeInteger(i) || phase > P_THEN) throw new CursorError("cursor の形が正しくありません");
    return [phase, i] as const;
  });
}

export interface StepLimits {
  /** この呼び出しで使ってよい歩の数。 */
  budget: number;
  /** この呼び出しで出す違反の大きさ (token の見積り / 文字数) の上限。超えたら次の区切りで止める。 */
  maxOutputTokens: number;
  maxOutputChars: number;
}

class Machine {
  used = 0;
  progressed = false;
  readonly out: string[] = [];
  private outTokens = 0;
  private outChars = 0;
  /** if の条件を評価している間の旗 (違反が出たら true)。入れ子の if ごとに積む。 */
  private readonly probes: boolean[] = [];

  constructor(
    private readonly root: PyValue,
    private readonly limits: StepLimits,
  ) {}

  /** 新しい処理に cost 歩を使う。進んだ後で予算か出力の上限を超えるなら、ここで止める。 */
  private gate(cost: number): void {
    if (this.progressed && (this.used + cost > this.limits.budget || this.outputFull())) throw new Suspend();
    this.used += cost;
    this.progressed = true;
  }

  private outputFull(): boolean {
    return this.outTokens >= this.limits.maxOutputTokens || this.outChars >= this.limits.maxOutputChars;
  }

  private emit(message: string): void {
    if (this.probes.length > 0) {
      this.probes[this.probes.length - 1] = true;
      return;
    }
    this.out.push(message);
    const line = violationLine(message);
    this.outTokens += estimateTokens(line) + 1; // 改行の分
    this.outChars += line.length + 1;
  }

  /** 子へ降りる。resume が null なら新しく始め (進んだと数える)、あれば辿り直す (数えない)。 */
  private descend(value: PyValue, schema: PyValue, path: string, depth: number, resume: Pos[] | null): void {
    if (resume === null) this.gate(1);
    else this.used += 1;
    this.frame(value, schema, path, depth, resume);
  }

  enterRoot(value: PyValue, schema: PyValue, resume: Pos[] | null): void {
    // 根に入るだけでは「進んだ」と数えない (最初の分けられない単位を必ずこの呼び出しで実行するため)。
    this.used += 1;
    this.frame(value, schema, "$", 1, resume);
  }

  private frame(value: PyValue, schema: PyValue, path: string, depth: number, resume: Pos[] | null): void {
    if (depth > MAX_DEPTH) throw new PySchemaError("maximum recursion depth exceeded");
    if (!isPyMap(schema)) throw new PySchemaError(nonDictSchemaMessage(schema));
    let phase = resume ? resume[0]![0] : P_ENTRY;
    let i = resume ? resume[0]![1] : 0;
    // 辿り直す子の cursor。最初の 1 回だけ使う。
    let child: Pos[] | null = resume && resume.length > 1 ? resume.slice(1) : null;
    let resumingHere = resume !== null;
    const takeChild = () => {
      const c = child;
      child = null;
      return c;
    };
    const next = (p: number) => {
      if (child !== null) throw new CursorError("cursor が入力と合いません");
      phase = p;
      i = 0;
      resumingHere = false;
    };
    try {
      if (phase === P_ENTRY) {
        if (schema.has("$ref")) {
          const target = resolveLocalRef(this.root, schema.get("$ref") as PyValue);
          this.descend(value, target, path, depth + 1, takeChild());
          next(P_DONE);
          return;
        }
        if (this.entryChecks(value, schema, path)) return; // type が合わなければ他は見ない
        next(P_REQUIRED);
      } else if (schema.has("$ref")) {
        throw new CursorError("cursor が入力と合いません");
      }

      if (isPyMap(value)) {
        if (phase === P_REQUIRED) {
          const keys = pyIter(get(schema, "required", []));
          for (; i < keys.length; i++) {
            this.gate(1);
            const key = keys[i]!;
            if (!pyContains(value, key)) this.emit(`${path}: required property missing: ${pyStr(key)}`);
          }
          next(P_PROPS);
        }
        const props = get(schema, "properties", new Map());
        if (!isPyMap(props)) throw new PySchemaError(`'${typeName(props)}' object has no attribute 'items'`);
        if (phase === P_PROPS) {
          const entries = [...props];
          if (i > entries.length) throw new CursorError("cursor が入力と合いません");
          for (; i < entries.length; i++) {
            const [key, sub] = entries[i]!;
            const r = takeChild();
            if (value.has(key)) this.descend(value.get(key) as PyValue, sub, `${path}.${key}`, depth + 1, r);
            else if (r !== null) throw new CursorError("cursor が入力と合いません");
            else this.gate(1);
          }
          next(P_EXTRA);
        }
        if (phase === P_EXTRA) {
          const additional = get(schema, "additionalProperties", true);
          if (additional === false || isPyMap(additional)) {
            // 差集合と整列は分けられないので、値の大きさぶんをまとめて払う (辿り直しは進みに数えない)。
            if (resumingHere) this.used += value.size;
            else this.gate(1 + value.size);
            const extras = [...value.keys()].filter((k) => !props.has(k)).sort(pyStrCmp);
            if (i > extras.length) throw new CursorError("cursor が入力と合いません");
            for (; i < extras.length; i++) {
              const key = extras[i]!;
              if (additional === false) {
                this.gate(1);
                this.emit(`${path}: additional property forbidden: ${key}`);
              } else {
                this.descend(value.get(key) as PyValue, additional, `${path}.${key}`, depth + 1, takeChild());
              }
            }
          }
          next(P_PROPCOUNT);
        }
        if (phase === P_PROPCOUNT) {
          if (schema.has("minProperties") || schema.has("maxProperties")) {
            this.gate(1);
            if (schema.has("minProperties") && pyLess(value.size, schema.get("minProperties") as PyValue)) {
              this.emit(`${path}: fewer than minProperties`);
            }
            if (schema.has("maxProperties") && pyLess(schema.get("maxProperties") as PyValue, value.size)) {
              this.emit(`${path}: more than maxProperties`);
            }
          }
          next(P_ITEMCHECK);
        }
      } else if (phase <= P_PROPCOUNT) {
        next(P_ITEMCHECK);
      }

      if (Array.isArray(value)) {
        if (phase === P_ITEMCHECK) {
          this.itemChecks(value, schema, path);
          next(P_PREFIX);
        }
        const prefix = get(schema, "prefixItems", []);
        if (phase === P_PREFIX) {
          const heads = pySliceHead(prefix, value.length);
          if (i > heads.length) throw new CursorError("cursor が入力と合いません");
          for (; i < heads.length; i++) {
            this.descend(value[i]!, heads[i]!, `${path}[${i}]`, depth + 1, takeChild());
          }
          next(P_ITEMS);
        }
        if (phase === P_ITEMS) {
          const items = get(schema, "items");
          const start = pyTruthy(prefix) ? pyLenAny(prefix) : 0;
          if (items === false) {
            if (value.length > start) {
              this.gate(1);
              this.emit(`${path}: additional array items forbidden`);
            }
          } else if (isPyMap(items)) {
            if (!resumingHere) i = start;
            else if (i < start || i > value.length) throw new CursorError("cursor が入力と合いません");
            for (; i < value.length; i++) {
              this.descend(value[i]!, items, `${path}[${i}]`, depth + 1, takeChild());
            }
          }
          next(P_ALLOF);
        }
      } else if (phase <= P_ITEMS) {
        next(P_ALLOF);
      }

      if (phase === P_ALLOF) {
        const subs = pyIter(get(schema, "allOf", []));
        if (i > subs.length) throw new CursorError("cursor が入力と合いません");
        for (; i < subs.length; i++) this.descend(value, subs[i]!, path, depth + 1, takeChild());
        next(P_IF);
      }
      if (phase === P_IF) {
        const condition = get(schema, "if");
        if (!isPyMap(condition)) {
          next(P_DONE);
          return;
        }
        const r = takeChild();
        this.probes.push(r !== null && i === 1);
        try {
          this.descend(value, condition, path, depth + 1, r);
        } catch (e) {
          // 中断するときは旗を添字に写す (再開で同じ旗から続ける)。
          if (e instanceof Suspend) i = this.probes.pop() ? 1 : 0;
          throw e;
        }
        const dirty = this.probes.pop() === true;
        next(dirty ? P_DONE : P_THEN);
      }
      if (phase === P_THEN) {
        const then = get(schema, "then");
        if (isPyMap(then)) this.descend(value, then, path, depth + 1, takeChild());
        next(P_DONE);
      }
    } catch (e) {
      if (e instanceof Suspend) e.trail.push(encodePos(phase, i));
      throw e;
    }
  }

  /** P_ENTRY の検査。type が合わなければ違反を 1 件出して true (frame はここで終わる)。 */
  private entryChecks(value: PyValue, schema: PyMap, path: string): boolean {
    let cost = 1;
    if (schema.has("const")) cost += nodes(schema.get("const") as PyValue);
    if (schema.has("enum")) cost += nodes(schema.get("enum") as PyValue);
    if (typeof value === "string" && schema.has("pattern")) cost += Math.ceil(value.length / PATTERN_CHARS_PER_STEP);
    this.gate(cost);

    const expected = get(schema, "type");
    if (expected !== null && !typeMatches(value, expected)) {
      this.emit(`${path}: type must be ${pyRepr(expected)}`);
      return true;
    }
    if (schema.has("const") && !pyEq(value, schema.get("const") as PyValue)) this.emit(`${path}: const mismatch`);
    if (schema.has("enum") && !pyContains(schema.get("enum") as PyValue, value)) {
      this.emit(`${path}: value is outside enum`);
    }
    if (typeof value === "string") {
      const n = pyLen(value);
      if (schema.has("minLength") && pyLess(n, schema.get("minLength") as PyValue)) {
        this.emit(`${path}: shorter than minLength`);
      }
      if (schema.has("maxLength") && pyLess(schema.get("maxLength") as PyValue, n)) {
        this.emit(`${path}: longer than maxLength`);
      }
      if (schema.has("pattern") && !pySearch(schema.get("pattern") as PyValue, value)) {
        this.emit(`${path}: pattern mismatch`);
      }
      if (get(schema, "format") === "date-time" && !isPyDateTimeWithTz(value)) {
        this.emit(`${path}: invalid date-time`);
      }
    }
    if (isPyNumber(value)) {
      if (schema.has("minimum") && pyLess(value, schema.get("minimum") as PyValue)) this.emit(`${path}: below minimum`);
      if (schema.has("maximum") && pyLess(schema.get("maximum") as PyValue, value)) this.emit(`${path}: above maximum`);
    }
    return false;
  }

  /** P_ITEMCHECK の検査 (uniqueItems は分けられないので、まとめて 1 回の gate にする)。 */
  private itemChecks(value: PyValue[], schema: PyMap, path: string): void {
    const unique = pyTruthy(get(schema, "uniqueItems"));
    if (!unique && !schema.has("minItems") && !schema.has("maxItems")) return;
    this.gate(1 + (unique ? nodes(value) : 0));
    if (schema.has("minItems") && pyLess(value.length, schema.get("minItems") as PyValue)) {
      this.emit(`${path}: fewer than minItems`);
    }
    if (schema.has("maxItems") && pyLess(schema.get("maxItems") as PyValue, value.length)) {
      this.emit(`${path}: more than maxItems`);
    }
    if (unique) {
      // json.dumps(item, ensure_ascii=False, sort_keys=True) の重複 (1 と 1.0、0.0 と -0.0 は別物)。
      const seen = new Set<string>();
      for (const item of value) seen.add(canonical(item));
      if (seen.size !== value.length) this.emit(`${path}: items are not unique`);
    }
  }
}

export interface SubsetStep {
  /** この呼び出しで出た違反 (元と同じ順)。 */
  violations: string[];
  /** 続きの位置。null なら完了。 */
  cursor: string | null;
  /** 使った歩 (計測と試験用)。 */
  steps: number;
}

/**
 * 1 呼び出しぶん検証を進める。cursor は前の呼び出しが返したもの (最初は null)。
 * 元が例外で止まる入力では PySchemaError (正規表現は PyRegexError) を投げる。
 */
export function stepSchemaSubset(
  instance: PyValue,
  schema: PyValue,
  cursor: string | null,
  limits: StepLimits,
): SubsetStep {
  const machine = new Machine(schema, limits);
  try {
    machine.enterRoot(instance, schema, cursor === null ? null : decodeCursor(cursor));
    return { violations: machine.out, cursor: null, steps: machine.used };
  } catch (e) {
    if (e instanceof Suspend) {
      return { violations: machine.out, cursor: e.trail.reverse().join("."), steps: machine.used };
    }
    throw e;
  }
}

/** 予算なしで最後まで検証する (`schema_violations(instance, schema)` と同じ)。 */
export function schemaViolations(instance: PyValue, schema: PyValue): string[] {
  return stepSchemaSubset(instance, schema, null, {
    budget: Number.POSITIVE_INFINITY,
    maxOutputTokens: Number.POSITIVE_INFINITY,
    maxOutputChars: Number.POSITIVE_INFINITY,
  }).violations;
}
