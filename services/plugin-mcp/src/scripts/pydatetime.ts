// Python 3.11 の `datetime.fromisoformat(s)` が「成功し、tzinfo を持つ」かどうか (T10)。
// CPython の Modules/_datetimemodule.c (3.11) の手続きを UTF-8 のバイト列の上でそのまま移した。
// 正規表現で近似すると `12:30:45:67` (= 45.67 秒) や `+00:99` (= +01:39) のような端の挙動がずれるため。

const NUL = 0;
const C_DASH = 0x2d;
const C_PLUS = 0x2b;
const C_COLON = 0x3a;
const C_DOT = 0x2e;
const C_COMMA = 0x2c;
const C_W = 0x57;
const C_Z = 0x5a;

/** C の NUL 終端文字列の読み出し (範囲外は NUL)。 */
type Bytes = { b: Uint8Array; at(i: number): number };

function bytesOf(s: string): Bytes {
  const b = new TextEncoder().encode(s);
  return { b, at: (i) => (i >= 0 && i < b.length ? b[i]! : NUL) };
}

const isDigit = (c: number) => c >= 0x30 && c <= 0x39;

/** parse_digits: ちょうど n 桁の数字。失敗は -1。 */
function parseDigits(s: Bytes, p: number, n: number): { p: number; v: number } | null {
  let v = 0;
  for (let i = 0; i < n; i++) {
    const c = s.at(p++);
    if (!isDigit(c)) return null;
    v = v * 10 + (c - 0x30);
  }
  return { p, v };
}

function isLeap(y: number): boolean {
  return y % 4 === 0 && (y % 100 !== 0 || y % 400 === 0);
}
const DAYS_IN_MONTH = [0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
const DAYS_BEFORE_MONTH = [0, 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
function daysInMonth(y: number, m: number): number {
  return m === 2 && isLeap(y) ? 29 : DAYS_IN_MONTH[m]!;
}
const fdiv = (a: number, b: number) => Math.floor(a / b);
function daysBeforeYear(y: number): number {
  const z = y - 1;
  return z * 365 + fdiv(z, 4) - fdiv(z, 100) + fdiv(z, 400);
}
function ymdToOrd(y: number, m: number, d: number): number {
  return daysBeforeYear(y) + DAYS_BEFORE_MONTH[m]! + (m > 2 && isLeap(y) ? 1 : 0) + d;
}
/** ord_to_ymd (0001-01-01 が 1)。 */
function ordToYmd(ord: number): [number, number, number] {
  // 400 年 = 146097 日の周期で年を求める (CPython と同じ手順)。
  let n = ord - 1;
  const n400 = fdiv(n, 146097);
  n -= n400 * 146097;
  const n100 = fdiv(n, 36524);
  n -= n100 * 36524;
  const n4 = fdiv(n, 1461);
  n -= n4 * 1461;
  const n1 = fdiv(n, 365);
  n -= n1 * 365;
  let year = n400 * 400 + n100 * 100 + n4 * 4 + n1 + 1;
  if (n1 === 4 || n100 === 4) return [year - 1, 12, 31];
  const leap = n1 === 3 && (n4 !== 24 || n100 === 3);
  let month = (n + 50) >> 5;
  let preceding = DAYS_BEFORE_MONTH[month]! + (month > 2 && leap ? 1 : 0);
  if (preceding > n) {
    month -= 1;
    preceding -= month === 2 && leap ? 29 : DAYS_IN_MONTH[month]!;
  }
  n -= preceding;
  year = year | 0;
  return [year, month, n + 1];
}
function isoWeek1Monday(year: number): number {
  const firstDay = ymdToOrd(year, 1, 1);
  const firstWeekday = (((firstDay + 6) % 7) + 7) % 7;
  let w1 = firstDay - firstWeekday;
  if (firstWeekday > 3) w1 += 7;
  return w1;
}
function isoToYmd(isoYear: number, week: number, day: number): [number, number, number] | null {
  if (week <= 0 || week >= 53) {
    let outOfRange = true;
    if (week === 53) {
      const firstWeekday = (((ymdToOrd(isoYear, 1, 1) + 6) % 7) + 7) % 7;
      if (firstWeekday === 3 || (firstWeekday === 2 && isLeap(isoYear))) outOfRange = false;
    }
    if (outOfRange) return null;
  }
  if (day <= 0 || day >= 8) return null;
  return ordToYmd(isoWeek1Monday(isoYear) + (week - 1) * 7 + day - 1);
}

function findSeparator(s: Bytes, len: number): number {
  if (len === 7) return 7;
  if (s.at(4) === C_DASH) {
    if (s.at(5) === C_W) {
      if (len < 8) return -1;
      if (len > 8 && s.at(8) === C_DASH) {
        if (len === 9) return -1;
        if (len > 10 && isDigit(s.at(10))) return 8;
        return 10;
      }
      return 8;
    }
    return 10;
  }
  if (s.at(4) === C_W) {
    let idx = 7;
    for (; idx < len; ++idx) if (!isDigit(s.at(idx))) break;
    if (idx < 9) return idx;
    return idx % 2 === 0 ? 7 : 8;
  }
  return 8;
}

function parseDate(s: Bytes, len: number): [number, number, number] | null {
  let r = parseDigits(s, 0, 4);
  if (!r) return null;
  const year = r.v;
  let p = r.p;
  const usesSep = s.at(p) === C_DASH;
  if (usesSep) ++p;
  if (s.at(p) === C_W) {
    p++;
    r = parseDigits(s, p, 2);
    if (!r) return null;
    const week = r.v;
    p = r.p;
    let day = 1;
    if (p < len) {
      if (usesSep && s.at(p++) !== C_DASH) return null;
      r = parseDigits(s, p, 1);
      if (!r) return null;
      day = r.v;
    }
    return isoToYmd(year, week, day);
  }
  r = parseDigits(s, p, 2);
  if (!r) return null;
  const month = r.v;
  p = r.p;
  if (usesSep && s.at(p++) !== C_DASH) return null;
  r = parseDigits(s, p, 2);
  if (!r) return null;
  return [year, month, r.v];
}

interface Hms {
  rv: number;
  h: number;
  m: number;
  s: number;
  us: number;
}

/** parse_hh_mm_ss_ff。rv: 0 成功 / 1 後ろに続きあり / 負は失敗。 */
function parseHmsf(s: Bytes, start: number, end: number): Hms {
  const out: Hms = { rv: 0, h: 0, m: 0, s: 0, us: 0 };
  const vals: ("h" | "m" | "s")[] = ["h", "m", "s"];
  let p = start;
  let hasSep = true;
  let broke = false;
  for (let i = 0; i < 3; ++i) {
    const r = parseDigits(s, p, 2);
    if (!r) return { ...out, rv: -3 };
    out[vals[i]!] = r.v;
    p = r.p;
    const c = s.at(p++);
    if (i === 0) hasSep = c === C_COLON;
    if (p >= end) return { ...out, rv: c !== NUL ? 1 : 0 };
    if (hasSep && c === C_COLON) continue;
    if (c === C_DOT || c === C_COMMA) {
      broke = true;
      break;
    }
    if (!hasSep) --p;
    else return { ...out, rv: -4 };
  }
  void broke;
  const remains = end - p;
  const toParse = remains >= 6 ? 6 : remains;
  const r = parseDigits(s, p, toParse);
  if (!r) return { ...out, rv: -3 };
  const correction = [100000, 10000, 1000, 100, 10];
  out.us = toParse > 0 && toParse < 6 ? r.v * correction[toParse - 1]! : r.v;
  p = r.p;
  while (isDigit(s.at(p))) ++p;
  return { ...out, rv: s.at(p) !== NUL ? 1 : 0 };
}

interface TimeResult {
  rv: number;
  h: number;
  m: number;
  s: number;
  us: number;
  tzSec: number;
  tzUs: number;
}

function parseTime(s: Bytes, start: number, end: number): TimeResult {
  let tz = start;
  do {
    const c = s.at(tz);
    if (c === C_Z || c === C_PLUS || c === C_DASH) break;
  } while (++tz < end);
  const t = parseHmsf(s, start, tz);
  const base = { h: t.h, m: t.m, s: t.s, us: t.us, tzSec: 0, tzUs: 0 };
  if (t.rv < 0) return { ...base, rv: t.rv };
  if (tz === end) return { ...base, rv: t.rv === 1 ? -5 : 0 };
  if (s.at(tz) === C_Z) return { ...base, rv: s.at(tz + 1) !== NUL ? -5 : 1 };
  const sign = s.at(tz) === C_DASH ? -1 : 1;
  const z = parseHmsf(s, tz + 1, end);
  return {
    ...base,
    tzSec: sign * (z.h * 3600 + z.m * 60 + z.s),
    tzUs: sign * z.us,
    rv: z.rv !== 0 ? -5 : 1,
  };
}

/** `value.replace("Z", "+00:00")` を fromisoformat に渡し、tz 付きで成功するか。 */
export function isPyDateTimeWithTz(value: string): boolean {
  let str = value.replaceAll("Z", "+00:00");
  // _sanitize_isoformat_str: 7 code point 未満は失敗。区切りの位置 (7, 8, 10) の surrogate は T にする。
  const cps = [...str];
  if (cps.length < 7) return false;
  for (const pos of [7, 8, 10]) {
    if (pos > cps.length) break;
    const cp = cps[pos]?.codePointAt(0);
    if (cp !== undefined && cp >= 0xd800 && cp <= 0xdfff) {
      cps[pos] = "T";
      str = cps.join("");
      break;
    }
  }
  // UTF-8 にできない (surrogate が残る) なら失敗。
  if (/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/.test(str)) return false;
  const s = bytesOf(str);
  const len = s.b.length;
  const sep = findSeparator(s, len);
  if (sep < 0) return false;
  const date = parseDate(s, sep);
  if (!date) return false;
  if (!(sep < len)) return false; // 時刻が無い → tzinfo なし
  let p = sep;
  const lead = s.at(p);
  if ((lead & 0x80) === 0) p += 1;
  else if ((lead & 0xf0) === 0xe0) p += 3;
  else if ((lead & 0xf0) === 0xf0) p += 4;
  else p += 2;
  const t = parseTime(s, p, len);
  if (t.rv < 0 || t.rv !== 1) return false;
  const [y, mo, d] = date;
  if (y < 1 || y > 9999 || mo < 1 || mo > 12 || d < 1 || d > daysInMonth(y, mo)) return false;
  if (t.h > 23 || t.m > 59 || t.s > 59 || t.us > 999999) return false;
  // timezone(timedelta(seconds=tzSec, microseconds=tzUs)) は ±24 時間の「内側」だけ。
  const offsetUs = t.tzSec * 1_000_000 + t.tzUs;
  return Math.abs(offsetUs) < 86_400_000_000;
}
