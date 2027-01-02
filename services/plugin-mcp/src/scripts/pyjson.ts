// Python の json.loads と同じ値の形 (T10 のパリティ用)。
// JS の JSON.parse では区別できないものを残す:
//   - 小数点か指数を含む数は float (PyFloat)、含まない数は int (2^53 を超えたら bigint)
//   - object のキーは文字列に書かれた順 (整数に見えるキーも先頭へ並べ替えない)
//   - NaN / Infinity / -Infinity も読む (Python の json.loads は既定で受け付ける)

export class PyFloat {
  constructor(readonly v: number) {}
}

export type PyValue = null | boolean | number | bigint | PyFloat | string | PyValue[] | PyMap;
export type PyMap = Map<string, PyValue>;

export class PyJsonError extends Error {
  override name = "PyJsonError";
}

const WS = new Set([" ", "\t", "\n", "\r"]);

/** 深すぎる入れ子は Python でも RecursionError になるので、ここで止める。 */
const MAX_DEPTH = 900;

export function pyJsonParse(text: string): PyValue {
  let i = 0;
  const n = text.length;
  const skip = () => {
    while (i < n && WS.has(text[i]!)) i++;
  };
  const fail = (msg: string): never => {
    throw new PyJsonError(`${msg} (位置 ${i})`);
  };
  const parseString = (): string => {
    // text[i] === '"'
    i++;
    let out = "";
    let start = i;
    while (true) {
      if (i >= n) fail("文字列が閉じていません");
      const c = text.charCodeAt(i);
      if (c === 0x22) {
        out += text.slice(start, i);
        i++;
        return out;
      }
      if (c < 0x20) fail("文字列に制御文字があります");
      if (c === 0x5c) {
        out += text.slice(start, i);
        i++;
        const e = text[i];
        i++;
        switch (e) {
          case '"':
            out += '"';
            break;
          case "\\":
            out += "\\";
            break;
          case "/":
            out += "/";
            break;
          case "b":
            out += "\b";
            break;
          case "f":
            out += "\f";
            break;
          case "n":
            out += "\n";
            break;
          case "r":
            out += "\r";
            break;
          case "t":
            out += "\t";
            break;
          case "u": {
            const hex = text.slice(i, i + 4);
            if (!/^[0-9a-fA-F]{4}$/.test(hex)) fail("\\u の後ろが16進4桁ではありません");
            out += String.fromCharCode(Number.parseInt(hex, 16));
            i += 4;
            break;
          }
          default:
            fail("使えない escape です");
        }
        start = i;
        continue;
      }
      i++;
    }
  };
  const NUM_RE = /-?(?:0|[1-9]\d*)(\.\d+)?([eE][-+]?\d+)?/y;
  const parseValue = (depth: number): PyValue => {
    if (depth > MAX_DEPTH) fail("入れ子が深すぎます");
    skip();
    const c = text[i];
    if (c === "{") {
      i++;
      const m: PyMap = new Map();
      skip();
      if (text[i] === "}") {
        i++;
        return m;
      }
      while (true) {
        skip();
        if (text[i] !== '"') fail("キーは文字列で書いてください");
        const k = parseString();
        skip();
        if (text[i] !== ":") fail("':' がありません");
        i++;
        m.set(k, parseValue(depth + 1));
        skip();
        if (text[i] === ",") {
          i++;
          continue;
        }
        if (text[i] === "}") {
          i++;
          return m;
        }
        fail("',' か '}' がありません");
      }
    }
    if (c === "[") {
      i++;
      const a: PyValue[] = [];
      skip();
      if (text[i] === "]") {
        i++;
        return a;
      }
      while (true) {
        a.push(parseValue(depth + 1));
        skip();
        if (text[i] === ",") {
          i++;
          continue;
        }
        if (text[i] === "]") {
          i++;
          return a;
        }
        fail("',' か ']' がありません");
      }
    }
    if (c === '"') return parseString();
    if (text.startsWith("null", i)) {
      i += 4;
      return null;
    }
    if (text.startsWith("true", i)) {
      i += 4;
      return true;
    }
    if (text.startsWith("false", i)) {
      i += 5;
      return false;
    }
    if (text.startsWith("NaN", i)) {
      i += 3;
      return new PyFloat(Number.NaN);
    }
    if (text.startsWith("Infinity", i)) {
      i += 8;
      return new PyFloat(Number.POSITIVE_INFINITY);
    }
    if (text.startsWith("-Infinity", i)) {
      i += 9;
      return new PyFloat(Number.NEGATIVE_INFINITY);
    }
    NUM_RE.lastIndex = i;
    const m = NUM_RE.exec(text);
    if (m) {
      i += m[0].length;
      if (m[1] !== undefined || m[2] !== undefined) return new PyFloat(Number(m[0]));
      const asNum = Number(m[0]);
      if (Number.isSafeInteger(asNum)) return asNum === 0 ? 0 : asNum; // -0 は int の 0
      return BigInt(m[0]);
    }
    return fail("値を読めません");
  };
  const v = parseValue(0);
  skip();
  if (i !== n) fail("値の後ろに余分な文字があります");
  return v;
}

// ---- 型の判定 (Python の isinstance に合わせる) ----

export const isPyMap = (v: PyValue): v is PyMap => v instanceof Map;
export const isPyInt = (v: PyValue): v is number | bigint => typeof v === "number" || typeof v === "bigint";
/** bool を除いた数 (int か float)。 */
export const isPyNumber = (v: PyValue): v is number | bigint | PyFloat => isPyInt(v) || v instanceof PyFloat;

/** 比較用の数値。bool は int (0/1) として扱う (Python の bool は int の下位型)。 */
export function numeric(v: PyValue): number | bigint | null {
  if (typeof v === "boolean") return v ? 1 : 0;
  if (typeof v === "number" || typeof v === "bigint") return v;
  if (v instanceof PyFloat) return v.v;
  return null;
}

/** big − f の符号。Python の int と float の比較は丸めずに厳密に行うので、それに合わせる。 */
function cmpBigFloat(big: bigint, f: number): number {
  if (Number.isNaN(f)) return Number.NaN;
  if (f === Number.POSITIVE_INFINITY) return -1;
  if (f === Number.NEGATIVE_INFINITY) return 1;
  const fl = Math.floor(f);
  const bf = BigInt(fl);
  if (big < bf) return -1;
  if (big > bf) return 1;
  return f === fl ? 0 : -1;
}

function numCmp(a: number | bigint, b: number | bigint): number {
  if (typeof a === "bigint" && typeof b === "bigint") return a < b ? -1 : a > b ? 1 : 0;
  // 安全な整数 (number) は double で正確に表せるので、厳密さが要るのは bigint と double の組だけ。
  if (typeof a === "bigint") return cmpBigFloat(a, b as number);
  if (typeof b === "bigint") {
    const r = cmpBigFloat(b, a);
    return r === 0 || Number.isNaN(r) ? r : -r;
  }
  const x = Number(a);
  const y = Number(b);
  if (Number.isNaN(x) || Number.isNaN(y)) return Number.NaN;
  return x < y ? -1 : x > y ? 1 : 0;
}

/** Python の `a < b` (数どうし)。比べられない組み合わせは TypeError 相当で投げる。 */
export function pyLess(a: PyValue, b: PyValue): boolean {
  const x = numeric(a);
  const y = numeric(b);
  if (x === null || y === null) throw new PySchemaError("'<' not supported between these types");
  return numCmp(x, y) === -1;
}

/**
 * Python の `==`。shortcut は「同じ object なら等しい」の扱いで、list の要素や `in` では真になる
 * (json.loads の NaN は 1 つの定数を共有するので、入れ物の中の NaN どうしは等しい)。
 */
export function pyEq(a: PyValue, b: PyValue, shortcut = false): boolean {
  const x = numeric(a);
  const y = numeric(b);
  if (x !== null || y !== null) {
    if (x === null || y === null) return false;
    if (shortcut && a instanceof PyFloat && b instanceof PyFloat && Number.isNaN(a.v) && Number.isNaN(b.v)) return true;
    return numCmp(x, y) === 0;
  }
  if (a === null || b === null) return a === b;
  if (typeof a === "string" || typeof b === "string") return a === b;
  if (Array.isArray(a) || Array.isArray(b)) {
    if (!Array.isArray(a) || !Array.isArray(b) || a.length !== b.length) return false;
    for (let k = 0; k < a.length; k++) if (!pyEq(a[k]!, b[k]!, true)) return false;
    return true;
  }
  if (isPyMap(a) && isPyMap(b)) {
    if (a.size !== b.size) return false;
    for (const [k, v] of a) {
      if (!b.has(k) || !pyEq(v, b.get(k)!, true)) return false;
    }
    return true;
  }
  return false;
}

/** Python の `x in list`。 */
export function pyIn(x: PyValue, list: PyValue[]): boolean {
  return list.some((e) => pyEq(x, e, true));
}

/** Python の真偽 (bool(x))。 */
export function pyTruthy(v: PyValue): boolean {
  if (v === null || v === false) return false;
  if (v === true) return true;
  if (typeof v === "number") return v !== 0;
  if (typeof v === "bigint") return v !== 0n;
  if (v instanceof PyFloat) return v.v !== 0 && !Number.isNaN(v.v) ? true : Number.isNaN(v.v);
  if (typeof v === "string") return v.length > 0;
  if (Array.isArray(v)) return v.length > 0;
  return v.size > 0;
}

/** 文字列の長さ (Python の len は code point の数)。 */
export function pyLen(s: string): number {
  let count = 0;
  for (const _ of s) count++;
  return count;
}

/** Python の文字列の大小 (code point の順)。 */
export function pyStrCmp(a: string, b: string): number {
  const ia = a[Symbol.iterator]();
  const ib = b[Symbol.iterator]();
  while (true) {
    const x = ia.next();
    const y = ib.next();
    if (x.done) return y.done ? 0 : -1;
    if (y.done) return 1;
    const cx = x.value.codePointAt(0)!;
    const cy = y.value.codePointAt(0)!;
    if (cx !== cy) return cx < cy ? -1 : 1;
  }
}

/**
 * `json.dumps(v, ensure_ascii=False, sort_keys=True)` と「同じ文字列になるか」が一致する正規形。
 * 文字列そのものは同じにならないが、等しさの判定 (uniqueItems) には十分。
 */
export function canonical(v: PyValue): string {
  if (v === null) return "n";
  if (v === true) return "t";
  if (v === false) return "f";
  if (typeof v === "number" || typeof v === "bigint") return `i${v.toString()}`;
  if (v instanceof PyFloat) {
    if (Number.isNaN(v.v)) return "dNaN";
    if (Object.is(v.v, -0)) return "d-0";
    return `d${String(v.v)}`;
  }
  if (typeof v === "string") return JSON.stringify(v);
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  const keys = [...v.keys()].sort(pyStrCmp);
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonical(v.get(k)!)}`).join(",")}}`;
}

// ---- 表示 (Python の str() と repr()) ----

/** Python の float の repr。 */
export function pyFloatRepr(x: number): string {
  if (Number.isNaN(x)) return "nan";
  if (x === Number.POSITIVE_INFINITY) return "inf";
  if (x === Number.NEGATIVE_INFINITY) return "-inf";
  if (x === 0) return Object.is(x, -0) ? "-0.0" : "0.0";
  // toExponential() は値を一意に表す最短の桁を返す。
  const [mant, expStr] = x.toExponential().split("e") as [string, string];
  const exp = Number(expStr);
  const neg = mant.startsWith("-");
  const digits = mant.replace("-", "").replace(".", "");
  let body: string;
  if (exp >= -4 && exp < 16) {
    if (exp >= 0) {
      const intPart = digits.slice(0, exp + 1).padEnd(exp + 1, "0");
      const frac = digits.slice(exp + 1);
      body = `${intPart}.${frac === "" ? "0" : frac}`;
    } else {
      body = `0.${"0".repeat(-exp - 1)}${digits}`;
    }
  } else {
    const m = digits.length > 1 ? `${digits[0]}.${digits.slice(1)}` : digits;
    const sign = exp < 0 ? "-" : "+";
    body = `${m}e${sign}${String(Math.abs(exp)).padStart(2, "0")}`;
  }
  return neg ? `-${body}` : body;
}

const NON_PRINTABLE = /[\p{Cc}\p{Cf}\p{Cs}\p{Co}\p{Cn}\p{Zl}\p{Zp}\p{Zs}]/u;

function pyStrRepr(s: string): string {
  const quote = s.includes("'") && !s.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of s) {
    if (ch === quote || ch === "\\") out += `\\${ch}`;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (ch !== " " && NON_PRINTABLE.test(ch)) {
      const cp = ch.codePointAt(0)!;
      if (cp < 0x100) out += `\\x${cp.toString(16).padStart(2, "0")}`;
      else if (cp < 0x10000) out += `\\u${cp.toString(16).padStart(4, "0")}`;
      else out += `\\U${cp.toString(16).padStart(8, "0")}`;
    } else out += ch;
  }
  return out + quote;
}

export function pyRepr(v: PyValue): string {
  if (typeof v === "string") return pyStrRepr(v);
  if (Array.isArray(v)) return `[${v.map(pyRepr).join(", ")}]`;
  if (isPyMap(v)) return `{${[...v].map(([k, x]) => `${pyStrRepr(k)}: ${pyRepr(x)}`).join(", ")}}`;
  return pyStr(v);
}

export function pyStr(v: PyValue): string {
  if (v === null) return "None";
  if (v === true) return "True";
  if (v === false) return "False";
  if (typeof v === "number" || typeof v === "bigint") return v.toString();
  if (v instanceof PyFloat) return pyFloatRepr(v.v);
  if (typeof v === "string") return v;
  return pyRepr(v);
}

/** Python なら例外 (TypeError など) で止まる場面。メッセージは種類だけを揃える。 */
export class PySchemaError extends Error {
  override name = "PySchemaError";
}
