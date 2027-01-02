// Python 3.11 の `re.search(pattern, value)` を JS の RegExp で再現する (T10)。
// 移植元の validate-json-schema-subset.py は schema の `pattern` を Python の re で評価する。
// JS の RegExp に pattern をそのまま渡すと、構文 (`(?P<n>…)`、`\Z`、`(?x)`) も意味 (`$`、`.`、`\b`、`\w`) もずれる。
// そこで CPython 3.11 の Lib/re/_parser.py の構文解析を手続きごと移し、得た構文木から
// 同じ意味の JS の正規表現 (u フラグ) を組み立てる。
//
// 再現できないものは PyRegexError(unsupported=true) にする (推測で別の意味の正規表現を作らない)。
//   - `\N{…}`、条件付き group `(?(1)…)`、ASCII + IGNORECASE の後方参照
//   - 参加しなかった可能性のある group への後方参照 (JS は空文字として一致し、Python は失敗する)
//   - 入れ子が 100 段を超える pattern (Python 側は RecursionError の手前)
//   - 局所的な i フラグの切替 (`(?i:…)`) を JS の実行環境が扱えない場合 (Node 22。workerd は扱える)
// 既知の差 (文書化して受け入れる): IGNORECASE の非 ASCII の細部 (ı、İ、ß、U+0345 など)、
// Unicode の版の違い (Python 3.11 は Unicode 14.0)、ReDoS は Worker の CPU 上限で失敗する。
import { pyRepr } from "./pyjson.ts";

export class PyRegexError extends Error {
  override name = "PyRegexError";
  constructor(
    message: string,
    readonly unsupported = false,
  ) {
    super(message);
  }
}

const MAXREPEAT = 4294967295;
/** 入れ子の上限 (parseSeq の nested。group 1 段で 2 増える)。 */
const NEST_LIMIT = 200;
/** width の途中計算の頭打ち (MAXREPEAT より十分大きく、2^53 より十分小さい)。 */
const WIDTH_CAP = 2 ** 40;

// SRE_FLAG_*
const F_T = 1;
const F_I = 2;
const F_L = 4;
const F_M = 8;
const F_S = 16;
const F_U = 32;
const F_X = 64;
const F_A = 256;
const FLAGS = new Map<string, number>([
  ["i", F_I],
  ["L", F_L],
  ["m", F_M],
  ["s", F_S],
  ["x", F_X],
  ["a", F_A],
  ["t", F_T],
  ["u", F_U],
]);
const TYPE_FLAGS = F_A | F_L | F_U;
const GLOBAL_FLAGS = F_T;

const charSet = (s: string) => new Set([...s]);
const DIGITS = charSet("0123456789");
const OCTDIGITS = charSet("01234567");
const HEXDIGITS = charSet("0123456789abcdefABCDEF");
const ASCIILETTERS = charSet("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ");
const WHITESPACE = charSet(" \t\n\r\v\f");
const SPECIAL_CHARS = charSet(".\\[{()*+?^$|");
const REPEAT_CHARS = charSet("*+?{");

const ESCAPES = new Map<string, number>([
  ["\\a", 7],
  ["\\b", 8],
  ["\\f", 12],
  ["\\n", 10],
  ["\\r", 13],
  ["\\t", 9],
  ["\\v", 11],
  ["\\\\", 92],
]);

type Cat = "d" | "D" | "s" | "S" | "w" | "W";
type SetItem = { t: "lit"; c: number } | { t: "range"; lo: number; hi: number } | { t: "cat"; cat: Cat };
type AtKind = "bol" | "eol" | "A" | "Z" | "b" | "B";
type RepKind = "max" | "min" | "poss";
type Node =
  | { t: "lit"; c: number }
  | { t: "notlit"; c: number }
  | { t: "any" }
  | { t: "in"; neg: boolean; items: SetItem[] }
  | { t: "at"; at: AtKind }
  | { t: "ref"; g: number }
  | { t: "sub"; g: number | null; add: number; del: number; p: Seq }
  | { t: "atomic"; p: Seq }
  | { t: "assert"; dir: 1 | -1; neg: boolean; p: Seq }
  | { t: "rep"; kind: RepKind; min: number; max: number; item: Seq }
  | { t: "branch"; alts: Seq[] };
interface Seq {
  nodes: Node[];
  width?: [number, number];
}

const CATEGORIES = new Map<string, () => Node>([
  ["\\A", () => ({ t: "at", at: "A" })],
  ["\\b", () => ({ t: "at", at: "b" })],
  ["\\B", () => ({ t: "at", at: "B" })],
  ["\\d", () => ({ t: "in", neg: false, items: [{ t: "cat", cat: "d" }] })],
  ["\\D", () => ({ t: "in", neg: false, items: [{ t: "cat", cat: "D" }] })],
  ["\\s", () => ({ t: "in", neg: false, items: [{ t: "cat", cat: "s" }] })],
  ["\\S", () => ({ t: "in", neg: false, items: [{ t: "cat", cat: "S" }] })],
  ["\\w", () => ({ t: "in", neg: false, items: [{ t: "cat", cat: "w" }] })],
  ["\\W", () => ({ t: "in", neg: false, items: [{ t: "cat", cat: "W" }] })],
  ["\\Z", () => ({ t: "at", at: "Z" })],
]);
const CLASS_CATS = new Map<string, Cat>([
  ["\\d", "d"],
  ["\\D", "D"],
  ["\\s", "s"],
  ["\\S", "S"],
  ["\\w", "w"],
  ["\\W", "W"],
]);

const cpLen = (s: string) => [...s].length;
const cpOf = (tok: string) => tok.codePointAt(0)!;
const isIdentifier = (s: string) => /^[\p{XID_Start}_]\p{XID_Continue}*$/u.test(s);
const isAlpha = (s: string) => /^\p{L}+$/u.test(s);

function unsupported(what: string): PyRegexError {
  return new PyRegexError(`この正規表現は MCP では検証できません（未対応: ${what}）`, true);
}

/** re.error の文言: `msg at position N` と、pattern が改行を含めば `(line L, column C)`。 */
function positioned(pattern: string, cps: string[], msg: string, pos: number): PyRegexError {
  let text = `${msg} at position ${pos}`;
  if (pattern.includes("\n")) {
    let line = 1;
    let lastNl = -1;
    for (let i = 0; i < pos && i < cps.length; i++) {
      if (cps[i] === "\n") {
        line++;
        lastNl = i;
      }
    }
    text += ` (line ${line}, column ${pos - lastNl})`;
  }
  return new PyRegexError(text);
}

/** _parser.Tokenizer。位置は code point で数える (Python の str の添字と同じ)。 */
class Tokenizer {
  readonly cps: string[];
  index = 0;
  next: string | null = null;

  constructor(readonly pattern: string) {
    this.cps = [...pattern];
    this.advance();
  }

  private advance(): void {
    let i = this.index;
    if (i >= this.cps.length) {
      this.next = null;
      return;
    }
    let ch = this.cps[i]!;
    if (ch === "\\") {
      i += 1;
      if (i >= this.cps.length) {
        throw positioned(this.pattern, this.cps, "bad escape (end of pattern)", this.cps.length - 1);
      }
      ch += this.cps[i]!;
    }
    this.index = i + 1;
    this.next = ch;
  }

  match(ch: string): boolean {
    if (ch === this.next) {
      this.advance();
      return true;
    }
    return false;
  }

  get(): string | null {
    const t = this.next;
    this.advance();
    return t;
  }

  getwhile(n: number, set: Set<string>): string {
    let result = "";
    for (let k = 0; k < n; k++) {
      const c = this.next;
      if (c === null || !set.has(c)) break;
      result += c;
      this.advance();
    }
    return result;
  }

  getuntil(term: string, name: string): string {
    let result = "";
    for (;;) {
      const c = this.next;
      this.advance();
      if (c === null) {
        if (!result) throw this.error(`missing ${name}`);
        throw this.error(`missing ${term}, unterminated name`, cpLen(result));
      }
      if (c === term) {
        if (!result) throw this.error(`missing ${name}`, 1);
        break;
      }
      result += c;
    }
    return result;
  }

  tell(): number {
    return this.index - (this.next === null ? 0 : this.next[0] === "\\" ? 2 : 1);
  }

  seek(i: number): void {
    this.index = i;
    this.advance();
  }

  error(msg: string, offset = 0): PyRegexError {
    return positioned(this.pattern, this.cps, msg, this.tell() - offset);
  }
}

class GroupNameError extends Error {}

/** _parser.State。 */
class State {
  flags = 0;
  readonly groupdict = new Map<string, number>();
  readonly groupwidths: ([number, number] | null)[] = [null];
  lookbehindgroups: number | null = null;

  get groups(): number {
    return this.groupwidths.length;
  }

  opengroup(name: string | null): number {
    const gid = this.groups;
    this.groupwidths.push(null);
    if (name !== null) {
      const ogid = this.groupdict.get(name);
      if (ogid !== undefined) {
        throw new GroupNameError(`redefinition of group name ${pyRepr(name)} as group ${gid}; was group ${ogid}`);
      }
      this.groupdict.set(name, gid);
    }
    return gid;
  }

  closegroup(gid: number, p: Seq): void {
    this.groupwidths[gid] = width(p, this);
  }

  checkgroup(gid: number): boolean {
    return gid < this.groups && this.groupwidths[gid] !== null;
  }

  checklookbehindgroup(gid: number, src: Tokenizer): void {
    if (this.lookbehindgroups !== null) {
      if (!this.checkgroup(gid)) throw src.error("cannot refer to an open group");
      if (gid >= this.lookbehindgroups) {
        throw src.error("cannot refer to group defined in the same lookbehind subpattern");
      }
    }
  }
}

const capAdd = (a: number, b: number) => Math.min(a + b, WIDTH_CAP);
const capMul = (a: number, b: number) => Math.min(a * b, WIDTH_CAP);

/** SubPattern.getwidth。 */
function width(seq: Seq, state: State): [number, number] {
  if (seq.width) return seq.width;
  let lo = 0;
  let hi = 0;
  for (const n of seq.nodes) {
    switch (n.t) {
      case "branch": {
        let i = MAXREPEAT - 1;
        let j = 0;
        for (const a of n.alts) {
          const [l, h] = width(a, state);
          i = Math.min(i, l);
          j = Math.max(j, h);
        }
        lo = capAdd(lo, i);
        hi = capAdd(hi, j);
        break;
      }
      case "atomic":
      case "sub": {
        const [i, j] = width(n.p, state);
        lo = capAdd(lo, i);
        hi = capAdd(hi, j);
        break;
      }
      case "rep": {
        const [i, j] = width(n.item, state);
        lo = capAdd(lo, capMul(i, n.min));
        hi = n.max === MAXREPEAT && j ? MAXREPEAT : capAdd(hi, capMul(j, n.max));
        break;
      }
      case "lit":
      case "notlit":
      case "any":
      case "in":
        lo = capAdd(lo, 1);
        hi = capAdd(hi, 1);
        break;
      case "ref": {
        const w = state.groupwidths[n.g]!;
        lo = capAdd(lo, w[0]);
        hi = capAdd(hi, w[1]);
        break;
      }
      case "at":
      case "assert":
        break;
    }
  }
  seq.width = [Math.min(lo, MAXREPEAT - 1), Math.min(hi, MAXREPEAT)];
  return seq.width;
}

/** _escape (character class の外)。 */
function escape(src: Tokenizer, esc0: string, state: State): Node {
  let esc = esc0;
  const cat = CATEGORIES.get(esc);
  if (cat) return cat();
  const e = ESCAPES.get(esc);
  if (e !== undefined) return { t: "lit", c: e };
  const c = esc.slice(1);
  if (c === "x" || c === "u" || c === "U") {
    const n = c === "x" ? 2 : c === "u" ? 4 : 8;
    esc += src.getwhile(n, HEXDIGITS);
    if (cpLen(esc) !== n + 2) throw src.error(`incomplete escape ${esc}`, cpLen(esc));
    const v = Number.parseInt(esc.slice(2), 16);
    if (v > 0x10ffff) throw src.error(`bad escape ${esc}`, cpLen(esc));
    return { t: "lit", c: v };
  }
  if (c === "N") {
    if (!src.match("{")) throw src.error("missing {");
    src.getuntil("}", "character name");
    throw unsupported("\\N{…} (Unicode の文字名)");
  }
  if (c === "0") {
    esc += src.getwhile(2, OCTDIGITS);
    return { t: "lit", c: Number.parseInt(esc.slice(1), 8) };
  }
  if (DIGITS.has(c)) {
    // 8 進数の escape か、10 進数の group 番号か。
    if (src.next !== null && DIGITS.has(src.next)) {
      esc += src.get();
      if (OCTDIGITS.has(esc[1]!) && OCTDIGITS.has(esc[2]!) && src.next !== null && OCTDIGITS.has(src.next)) {
        esc += src.get();
        const v = Number.parseInt(esc.slice(1), 8);
        if (v > 0o377) throw src.error(`octal escape value ${esc} outside of range 0-0o377`, cpLen(esc));
        return { t: "lit", c: v };
      }
    }
    const group = Number.parseInt(esc.slice(1), 10);
    if (group < state.groups) {
      if (!state.checkgroup(group)) throw src.error("cannot refer to an open group", cpLen(esc));
      state.checklookbehindgroup(group, src);
      return { t: "ref", g: group };
    }
    throw src.error(`invalid group reference ${group}`, cpLen(esc) - 1);
  }
  if (ASCIILETTERS.has(c)) throw src.error(`bad escape ${esc}`, cpLen(esc));
  return { t: "lit", c: cpOf(c) };
}

/** _class_escape (character class の中)。 */
function classEscape(src: Tokenizer, esc0: string): SetItem {
  let esc = esc0;
  const e = ESCAPES.get(esc);
  if (e !== undefined) return { t: "lit", c: e };
  const cat = CLASS_CATS.get(esc);
  if (cat) return { t: "cat", cat };
  const c = esc.slice(1);
  if (c === "x" || c === "u" || c === "U") {
    const n = c === "x" ? 2 : c === "u" ? 4 : 8;
    esc += src.getwhile(n, HEXDIGITS);
    if (cpLen(esc) !== n + 2) throw src.error(`incomplete escape ${esc}`, cpLen(esc));
    const v = Number.parseInt(esc.slice(2), 16);
    if (v > 0x10ffff) throw src.error(`bad escape ${esc}`, cpLen(esc));
    return { t: "lit", c: v };
  }
  if (c === "N") {
    if (!src.match("{")) throw src.error("missing {");
    src.getuntil("}", "character name");
    throw unsupported("\\N{…} (Unicode の文字名)");
  }
  if (OCTDIGITS.has(c)) {
    esc += src.getwhile(2, OCTDIGITS);
    const v = Number.parseInt(esc.slice(1), 8);
    if (v > 0o377) throw src.error(`octal escape value ${esc} outside of range 0-0o377`, cpLen(esc));
    return { t: "lit", c: v };
  }
  if (DIGITS.has(c) || ASCIILETTERS.has(c)) throw src.error(`bad escape ${esc}`, cpLen(esc));
  return { t: "lit", c: cpOf(c) };
}

/** _parse_flags。null は「全体の flag」(state.flags に足した)。 */
function parseFlags(src: Tokenizer, state: State, ch0: string): [number, number] | null {
  let ch: string | null = ch0;
  let add = 0;
  let del = 0;
  if (ch !== "-") {
    for (;;) {
      const flag = FLAGS.get(ch)!;
      if (ch === "L") throw src.error("bad inline flags: cannot use 'L' flag with a str pattern");
      add |= flag;
      if (flag & TYPE_FLAGS && (add & TYPE_FLAGS) !== flag) {
        throw src.error("bad inline flags: flags 'a', 'u' and 'L' are incompatible");
      }
      ch = src.get();
      if (ch === null) throw src.error("missing -, : or )");
      if (ch === ")" || ch === "-" || ch === ":") break;
      if (!FLAGS.has(ch)) throw src.error(isAlpha(ch) ? "unknown flag" : "missing -, : or )", cpLen(ch));
    }
  }
  if (ch === ")") {
    state.flags |= add;
    return null;
  }
  if (add & GLOBAL_FLAGS) throw src.error("bad inline flags: cannot turn on global flag", 1);
  if (ch === "-") {
    ch = src.get();
    if (ch === null) throw src.error("missing flag");
    if (!FLAGS.has(ch)) throw src.error(isAlpha(ch) ? "unknown flag" : "missing flag", cpLen(ch));
    for (;;) {
      const flag = FLAGS.get(ch)!;
      if (flag & TYPE_FLAGS) throw src.error("bad inline flags: cannot turn off flags 'a', 'u' and 'L'");
      del |= flag;
      ch = src.get();
      if (ch === null) throw src.error("missing :");
      if (ch === ":") break;
      if (!FLAGS.has(ch)) throw src.error(isAlpha(ch) ? "unknown flag" : "missing :", cpLen(ch));
    }
  }
  if (del & GLOBAL_FLAGS) throw src.error("bad inline flags: cannot turn off global flag", 1);
  if (add & del) throw src.error("bad inline flags: flag turned on and off", 1);
  return [add, del];
}

/** _parse_sub: a|b|c。 */
function parseSub(src: Tokenizer, state: State, verbose0: boolean, nested: number): Seq {
  let verbose = verbose0;
  const items: Seq[] = [];
  for (;;) {
    items.push(parseSeq(src, state, verbose, nested + 1, nested === 0 && items.length === 0));
    if (!src.match("|")) break;
    if (nested === 0) verbose = (state.flags & F_X) !== 0;
  }
  if (items.length === 1) return items[0]!;
  return { nodes: [{ t: "branch", alts: items }] };
}

/** character class `[...]` (`[` は読んだ後)。 */
function parseClass(src: Tokenizer): Node {
  const here = src.tell() - 1;
  const negate = src.match("^");
  const items: SetItem[] = [];
  for (;;) {
    const tok = src.get();
    if (tok === null) throw src.error("unterminated character set", src.tell() - here);
    if (tok === "]" && items.length > 0) break;
    const code1: SetItem = tok[0] === "\\" ? classEscape(src, tok) : { t: "lit", c: cpOf(tok) };
    if (src.match("-")) {
      const that = src.get();
      if (that === null) throw src.error("unterminated character set", src.tell() - here);
      if (that === "]") {
        items.push(code1, { t: "lit", c: 0x2d });
        break;
      }
      const code2: SetItem = that[0] === "\\" ? classEscape(src, that) : { t: "lit", c: cpOf(that) };
      if (code1.t !== "lit" || code2.t !== "lit" || code2.c < code1.c) {
        throw src.error(`bad character range ${tok}-${that}`, cpLen(tok) + 1 + cpLen(that));
      }
      items.push({ t: "range", lo: code1.c, hi: code2.c });
    } else {
      items.push(code1);
    }
  }
  // _uniq: 順序を保って重複を除く。
  const seen = new Set<string>();
  const uniq = items.filter((it) => {
    const key = it.t === "lit" ? `l${it.c}` : it.t === "range" ? `r${it.lo}-${it.hi}` : `c${it.cat}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
  const only = uniq[0]!;
  if (uniq.length === 1 && only.t === "lit") return negate ? { t: "notlit", c: only.c } : { t: "lit", c: only.c };
  return { t: "in", neg: negate, items: uniq };
}

/** _parse: 連接 (選択肢 1 つ分)。 */
function parseSeq(src: Tokenizer, state: State, verbose0: boolean, nested: number, first: boolean): Seq {
  if (nested > NEST_LIMIT) throw unsupported("入れ子が深すぎる pattern");
  let verbose = verbose0;
  const nodes: Node[] = [];
  for (;;) {
    const tok = src.next;
    if (tok === null || tok === "|" || tok === ")") break;
    src.get();

    if (verbose) {
      if (WHITESPACE.has(tok)) continue;
      if (tok === "#") {
        for (;;) {
          const t = src.get();
          if (t === null || t === "\n") break;
        }
        continue;
      }
    }

    if (tok[0] === "\\") {
      nodes.push(escape(src, tok, state));
    } else if (!SPECIAL_CHARS.has(tok)) {
      nodes.push({ t: "lit", c: cpOf(tok) });
    } else if (tok === "[") {
      nodes.push(parseClass(src));
    } else if (REPEAT_CHARS.has(tok)) {
      const here = src.tell();
      let min: number;
      let max: number;
      if (tok === "?") [min, max] = [0, 1];
      else if (tok === "*") [min, max] = [0, MAXREPEAT];
      else if (tok === "+") [min, max] = [1, MAXREPEAT];
      else {
        if (src.next === "}") {
          nodes.push({ t: "lit", c: 0x7b });
          continue;
        }
        [min, max] = [0, MAXREPEAT];
        let lo = "";
        let hi = "";
        while (src.next !== null && DIGITS.has(src.next)) lo += src.get();
        if (src.match(",")) {
          while (src.next !== null && DIGITS.has(src.next)) hi += src.get();
        } else {
          hi = lo;
        }
        if (!src.match("}")) {
          nodes.push({ t: "lit", c: 0x7b });
          src.seek(here);
          continue;
        }
        if (lo) {
          min = Number(lo);
          if (min >= MAXREPEAT) throw new PyRegexError("the repetition number is too large");
        }
        if (hi) {
          max = Number(hi);
          if (max >= MAXREPEAT) throw new PyRegexError("the repetition number is too large");
          if (max < min) throw src.error("min repeat greater than max repeat", src.tell() - here);
        }
      }
      const last = nodes[nodes.length - 1];
      if (!last || last.t === "at") throw src.error("nothing to repeat", src.tell() - here + cpLen(tok));
      if (last.t === "rep") throw src.error("multiple repeat", src.tell() - here + cpLen(tok));
      const item: Seq =
        last.t === "sub" && last.g === null && last.add === 0 && last.del === 0 ? last.p : { nodes: [last] };
      const kind: RepKind = src.match("?") ? "min" : src.match("+") ? "poss" : "max";
      nodes[nodes.length - 1] = { t: "rep", kind, min, max, item };
    } else if (tok === ".") {
      nodes.push({ t: "any" });
    } else if (tok === "(") {
      const start = src.tell() - 1;
      let capture = true;
      let atomic = false;
      let name: string | null = null;
      let add = 0;
      let del = 0;
      if (src.match("?")) {
        const ch = src.get();
        if (ch === null) throw src.error("unexpected end of pattern");
        if (ch === "P") {
          if (src.match("<")) {
            name = src.getuntil(">", "group name");
            if (!isIdentifier(name)) {
              throw src.error(`bad character in group name ${pyRepr(name)}`, cpLen(name) + 1);
            }
          } else if (src.match("=")) {
            const nm = src.getuntil(")", "group name");
            if (!isIdentifier(nm)) throw src.error(`bad character in group name ${pyRepr(nm)}`, cpLen(nm) + 1);
            const gid = state.groupdict.get(nm);
            if (gid === undefined) throw src.error(`unknown group name ${pyRepr(nm)}`, cpLen(nm) + 1);
            if (!state.checkgroup(gid)) throw src.error("cannot refer to an open group", cpLen(nm) + 1);
            state.checklookbehindgroup(gid, src);
            nodes.push({ t: "ref", g: gid });
            continue;
          } else {
            const c2 = src.get();
            if (c2 === null) throw src.error("unexpected end of pattern");
            throw src.error(`unknown extension ?P${c2}`, cpLen(c2) + 2);
          }
        } else if (ch === ":") {
          capture = false;
        } else if (ch === "#") {
          for (;;) {
            if (src.next === null) throw src.error("missing ), unterminated comment", src.tell() - start);
            if (src.get() === ")") break;
          }
          continue;
        } else if (ch === "=" || ch === "!" || ch === "<") {
          let kind = ch;
          let dir: 1 | -1 = 1;
          let prevLb: number | null = null;
          if (ch === "<") {
            const c2 = src.get();
            if (c2 === null) throw src.error("unexpected end of pattern");
            if (c2 !== "=" && c2 !== "!") throw src.error(`unknown extension ?<${c2}`, cpLen(c2) + 2);
            kind = c2;
            dir = -1;
            prevLb = state.lookbehindgroups;
            if (prevLb === null) state.lookbehindgroups = state.groups;
          }
          const p = parseSub(src, state, verbose, nested + 1);
          if (dir < 0 && prevLb === null) state.lookbehindgroups = null;
          if (!src.match(")")) throw src.error("missing ), unterminated subpattern", src.tell() - start);
          nodes.push({ t: "assert", dir, neg: kind === "!", p });
          continue;
        } else if (ch === "(") {
          throw unsupported("条件付き group (?(…)…)");
        } else if (ch === ">") {
          capture = false;
          atomic = true;
        } else if (FLAGS.has(ch) || ch === "-") {
          const fl = parseFlags(src, state, ch);
          if (fl === null) {
            if (!first || nodes.length > 0) {
              throw src.error("global flags not at the start of the expression", src.tell() - start);
            }
            verbose = (state.flags & F_X) !== 0;
            continue;
          }
          [add, del] = fl;
          capture = false;
        } else {
          throw src.error(`unknown extension ?${ch}`, cpLen(ch) + 1);
        }
      }
      let group: number | null = null;
      if (capture) {
        try {
          group = state.opengroup(name);
        } catch (e) {
          if (e instanceof GroupNameError) throw src.error(e.message, cpLen(name ?? "") + 1);
          throw e;
        }
      }
      const subVerbose = (verbose || (add & F_X) !== 0) && (del & F_X) === 0;
      const p = parseSub(src, state, subVerbose, nested + 1);
      if (!src.match(")")) throw src.error("missing ), unterminated subpattern", src.tell() - start);
      if (group !== null) state.closegroup(group, p);
      nodes.push(atomic ? { t: "atomic", p } : { t: "sub", g: group, add, del, p });
    } else if (tok === "^") {
      nodes.push({ t: "at", at: "bol" });
    } else if (tok === "$") {
      nodes.push({ t: "at", at: "eol" });
    }
  }
  return { nodes };
}

const REP_OP_NAME: Record<RepKind, string> = { max: "MAX_REPEAT", min: "MIN_REPEAT", poss: "POSSESSIVE_REPEAT" };

/** _compiler._compile が投げる error を、同じ順 (前順) で調べる。 */
function checkCompile(seq: Seq, state: State, template: boolean): void {
  for (const n of seq.nodes) {
    switch (n.t) {
      case "rep":
        if (template) throw new PyRegexError(`internal: unsupported template operator ${REP_OP_NAME[n.kind]}`);
        checkCompile(n.item, state, template);
        break;
      case "assert":
        if (n.dir < 0) {
          const [lo, hi] = width(n.p, state);
          if (lo !== hi) throw new PyRegexError("look-behind requires fixed-width pattern");
        }
        checkCompile(n.p, state, template);
        break;
      case "sub":
      case "atomic":
        checkCompile(n.p, state, template);
        break;
      case "branch":
        for (const a of n.alts) checkCompile(a, state, template);
        break;
      default:
        break;
    }
  }
}

/**
 * 後方参照の意味の差を検出する。参照先の group が、参照と共通の祖先より下で
 * 「通らないことがある」構造 (繰り返し・選択肢・否定の先読み) の中にあれば、
 * Python (未参加の group への参照は失敗) と JS (空文字として一致) で結果が変わり得る。
 */
function checkRefs(root: Seq): void {
  interface Entry {
    seq: Seq;
    unsafe: boolean;
  }
  const stack: Entry[] = [];
  const groupPaths = new Map<number, Entry[]>();
  const refs: { g: number; path: Entry[] }[] = [];
  const visit = (seq: Seq, unsafe: boolean) => {
    stack.push({ seq, unsafe });
    for (const n of seq.nodes) {
      switch (n.t) {
        case "sub":
          if (n.g !== null) groupPaths.set(n.g, stack.slice());
          visit(n.p, false);
          break;
        case "atomic":
          visit(n.p, false);
          break;
        case "assert":
          visit(n.p, n.neg);
          break;
        case "rep":
          visit(n.item, true);
          break;
        case "branch":
          for (const a of n.alts) visit(a, true);
          break;
        case "ref":
          refs.push({ g: n.g, path: stack.slice() });
          break;
        default:
          break;
      }
    }
    stack.pop();
  };
  visit(root, false);
  for (const r of refs) {
    const gp = groupPaths.get(r.g);
    if (!gp) throw unsupported("後方参照");
    let l = 0;
    while (l < gp.length && l < r.path.length && gp[l]!.seq === r.path[l]!.seq) l++;
    if (gp.slice(l).some((e) => e.unsafe)) {
      throw unsupported("繰り返し・選択肢・否定の先読みの中の group への後方参照");
    }
  }
}

let modifiersSupported: boolean | undefined;
/** RegExp の modifiers `(?i:…)` を使えるか (workerd は使える。Node 22 は SyntaxError)。 */
function supportsModifiers(): boolean {
  if (modifiersSupported === undefined) {
    try {
      new RegExp("(?i:a)", "u");
      modifiersSupported = true;
    } catch {
      modifiersSupported = false;
    }
  }
  return modifiersSupported;
}

/** _combine_flags。 */
function combine(flags: number, add: number, del: number): number {
  let f = flags;
  if (add & TYPE_FLAGS) f &= ~TYPE_FLAGS;
  return (f | add) & ~del;
}

/** JS の i フラグを効かせる場所か (ASCII + IGNORECASE は ASCII の大小だけを手で展開する)。 */
const wantJsI = (flags: number) => (flags & F_I) !== 0 && (flags & F_A) === 0;
const asciiIgnore = (flags: number) => (flags & F_I) !== 0 && (flags & F_A) !== 0;

interface Ctx {
  flags: number;
  /** この位置で JS の i フラグが効いているか。 */
  jsI: boolean;
  /** 1: 前向き、-1: 後読みの中 (JS は後ろ向きに照合する)。 */
  dir: 1 | -1;
}

const isAsciiAlnum = (c: number) => (c >= 0x30 && c <= 0x39) || (c >= 0x41 && c <= 0x5a) || (c >= 0x61 && c <= 0x7a);
/** 正規表現の中に置く 1 文字 (英数字以外は \u{…} にして構文と衝突させない)。 */
const cc = (c: number) => (isAsciiAlnum(c) ? String.fromCodePoint(c) : `\\u{${c.toString(16)}}`);
function asciiMate(c: number): number | null {
  if (c >= 0x41 && c <= 0x5a) return c + 0x20;
  if (c >= 0x61 && c <= 0x7a) return c - 0x20;
  return null;
}

/**
 * Unicode + IGNORECASE で Python と JS の同一視が食い違う唯一の組 {i, I, ı, İ}。
 * Python は lower(ch) と _compiler._equivalences の (i, ı) で比べるので 4 文字が互いに一致する。
 * JS (u+i) は simple case folding で比べ、ı と İ は自分自身としか一致しない。
 * (ſ/s、µ/μ、ς/σ、K/k、Cherokee などは simple case folding でも同じ組になる。)
 */
const I_GROUP = [0x69, 0x49, 0x131, 0x130];
const I_GROUP_BODY = I_GROUP.map(cc).join("");
const coversIGroup = (lo: number, hi: number) => I_GROUP.some((c) => c >= lo && c <= hi);

const UNI_SPACE = "\\u{9}-\\u{d}\\u{1c}-\\u{20}\\u{85}\\u{a0}\\u{1680}\\u{2000}-\\u{200a}\\u{2028}\\u{2029}\\u{202f}\\u{205f}\\u{3000}";
/** category の中身 (character class の `[...]` に入れる形)。 */
function catBody(cat: "d" | "s" | "w", ascii: boolean): string {
  if (cat === "d") return ascii ? "0-9" : "\\p{Nd}";
  if (cat === "s") return ascii ? "\\u{9}-\\u{d}\\u{20}" : UNI_SPACE;
  return ascii ? "A-Za-z0-9_" : "\\p{L}\\p{N}_";
}

function emitIn(neg: boolean, items: SetItem[], flags: number): string {
  const ascii = (flags & F_A) !== 0;
  const ci = asciiIgnore(flags);
  const jsI = wantJsI(flags);
  let pos = "";
  const negs: string[] = [];
  for (const it of items) {
    if (jsI && it.t !== "cat" && coversIGroup(it.t === "lit" ? it.c : it.lo, it.t === "lit" ? it.c : it.hi)) {
      pos += I_GROUP_BODY;
    }
    if (it.t === "lit") {
      pos += cc(it.c);
      const m = ci ? asciiMate(it.c) : null;
      if (m !== null) pos += cc(m);
    } else if (it.t === "range") {
      pos += `${cc(it.lo)}-${cc(it.hi)}`;
      if (ci) {
        // 範囲の ASCII 英字の部分に、大小の相方の範囲を足す (Python: lower(ch) ∈ lower(set))。
        const l1 = Math.max(it.lo, 0x61);
        const h1 = Math.min(it.hi, 0x7a);
        if (l1 <= h1) pos += `${cc(l1 - 0x20)}-${cc(h1 - 0x20)}`;
        const l2 = Math.max(it.lo, 0x41);
        const h2 = Math.min(it.hi, 0x5a);
        if (l2 <= h2) pos += `${cc(l2 + 0x20)}-${cc(h2 + 0x20)}`;
      }
    } else {
      const lower = it.cat.toLowerCase() as "d" | "s" | "w";
      const body = catBody(lower, ascii);
      if (it.cat === lower) pos += body;
      else negs.push(body);
    }
  }
  const alts = [...(pos ? [`[${pos}]`] : []), ...negs.map((b) => `[^${b}]`)];
  const union = alts.length === 1 ? alts[0]! : `(?:${alts.join("|")})`;
  if (!neg) return union;
  if (negs.length === 0) return `[^${pos}]`;
  return `(?:(?!${union})[\\s\\S])`;
}

class Emitter {
  private atomicCount = 0;

  atomic(x: string, ctx: Ctx): string {
    // 後読みの中は固定幅なので、戻り読みを禁じなくても一致する文字列は変わらない。
    if (ctx.dir < 0) return `(?:${x})`;
    const k = `a${++this.atomicCount}`;
    return `(?=(?<${k}>${x}))\\k<${k}>`;
  }

  seq(seq: Seq, ctx: Ctx): string {
    let out = "";
    for (const n of seq.nodes) out += this.node(n, ctx);
    return out;
  }

  node(n: Node, ctx: Ctx): string {
    const ascii = (ctx.flags & F_A) !== 0;
    switch (n.t) {
      case "lit": {
        if (ctx.jsI && I_GROUP.includes(n.c)) return `[${I_GROUP_BODY}]`;
        const m = asciiIgnore(ctx.flags) ? asciiMate(n.c) : null;
        return m === null ? cc(n.c) : `[${cc(n.c)}${cc(m)}]`;
      }
      case "notlit": {
        if (ctx.jsI && I_GROUP.includes(n.c)) return `[^${I_GROUP_BODY}]`;
        const m = asciiIgnore(ctx.flags) ? asciiMate(n.c) : null;
        return `[^${cc(n.c)}${m === null ? "" : cc(m)}]`;
      }
      case "any":
        return ctx.flags & F_S ? "[\\s\\S]" : "[^\\n]";
      case "in":
        return emitIn(n.neg, n.items, ctx.flags);
      case "at": {
        const multiline = (ctx.flags & F_M) !== 0;
        const w = `[${catBody("w", ascii)}]`;
        switch (n.at) {
          case "bol":
            return multiline ? "(?:^|(?<=\\n))" : "^";
          case "eol":
            return multiline ? "(?=\\n|$)" : "(?=\\n?$)";
          case "A":
            return "^";
          case "Z":
            return "$";
          case "b":
            return `(?:(?<=${w})(?!${w})|(?<!${w})(?=${w}))`;
          case "B":
            // Python は空の文字列では \B も \b も一致しない。
            return `(?!^$)(?:(?<=${w})(?=${w})|(?<!${w})(?!${w}))`;
        }
        throw new Error("unreachable");
      }
      case "ref":
        if (asciiIgnore(ctx.flags)) throw unsupported("ASCII + IGNORECASE の後方参照");
        return `\\k<p${n.g}>`;
      case "sub": {
        const flags = combine(ctx.flags, n.add, n.del);
        const jsI = wantJsI(flags);
        const inner = this.seq(n.p, { flags, jsI, dir: ctx.dir });
        if (n.g !== null) return `(?<p${n.g}>${inner})`;
        if (jsI !== ctx.jsI) {
          if (!supportsModifiers()) throw unsupported("局所的な i フラグの切替 (この実行環境の RegExp が modifiers を扱えない)");
          return `(?${jsI ? "i" : "-i"}:${inner})`;
        }
        return `(?:${inner})`;
      }
      case "atomic":
        return this.atomic(this.seq(n.p, ctx), ctx);
      case "assert": {
        const inner = this.seq(n.p, { ...ctx, dir: n.dir });
        return `(?${n.dir < 0 ? "<" : ""}${n.neg ? "!" : "="}${inner})`;
      }
      case "rep": {
        const body = `(?:${this.seq(n.item, ctx)})${quantifier(n.min, n.max)}${n.kind === "min" ? "?" : ""}`;
        return n.kind === "poss" ? this.atomic(body, ctx) : body;
      }
      case "branch":
        return `(?:${n.alts.map((a) => this.seq(a, ctx)).join("|")})`;
    }
  }
}

function quantifier(min: number, max: number): string {
  if (max === MAXREPEAT) return min === 0 ? "*" : min === 1 ? "+" : `{${min},}`;
  if (min === max) return `{${min}}`;
  if (min === 0 && max === 1) return "?";
  return `{${min},${max}}`;
}

/**
 * Python 3.11 の re.compile(pattern) と同じ順で error を調べ、同じ意味の JS の RegExp を返す。
 * `.test(value)` が `re.search(pattern, value) is not None` に当たる。
 */
export function compilePyRegex(pattern: string): RegExp {
  const src = new Tokenizer(pattern);
  const state = new State();
  const p = parseSub(src, state, false, 0);
  // fix_flags
  let flags = state.flags;
  if (flags & F_L) throw new PyRegexError("cannot use LOCALE flag with a str pattern");
  if (!(flags & F_A)) flags |= F_U;
  else if (flags & F_U) throw new PyRegexError("ASCII and UNICODE flags are incompatible");
  state.flags = flags;
  if (src.next !== null) throw src.error("unbalanced parenthesis");
  checkCompile(p, state, (flags & F_T) !== 0);
  checkRefs(p);
  const ctx: Ctx = { flags, jsI: wantJsI(flags), dir: 1 };
  const body = new Emitter().seq(p, ctx);
  try {
    return new RegExp(body, ctx.jsI ? "ui" : "u");
  } catch (e) {
    throw unsupported(`JS の RegExp に変換できない (${e instanceof Error ? e.message : String(e)})`);
  }
}
