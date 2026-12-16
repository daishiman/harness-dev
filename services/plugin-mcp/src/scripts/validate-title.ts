// plugins/x-longpost-creator/scripts/validate-title.js の移植 (T10)。
// 判定 (ok/title/length/maxChars/checks/failed) は元の script と同じにする (test/parity で照合)。
// nextAction だけは MCP 向けに書き換える (手元の ${CLAUDE_PLUGIN_ROOT} は MCP の利用者には無い)。

export const DEFAULT_MAX_CHARS = 50;

// 元: lib/text-rules.js の EMOJI_PATTERN (U+FE0F と U+200D を escape で書いた)。
const EMOJI_PATTERN = "\\p{Extended_Pictographic}(?:\\uFE0F|\\u200D\\p{Extended_Pictographic})*";

function findEmoji(text: string): string[] {
  // RegExp は lastIndex を持つので、呼ぶたびに作る (元の実装と同じ理由)。
  return text.match(new RegExp(EMOJI_PATTERN, "gu")) ?? [];
}

// 元の FORBIDDEN_PATTERNS と同じ (u フラグを付けない: `[^\s]{1,12}` は UTF-16 の単位で数える)。
const FORBIDDEN_PATTERNS: { pattern: RegExp; label: string }[] = [
  { pattern: /[^\s]{1,12}(た|だ)話(?=$|[。、])/, label: "「動詞連体形＋話」型（〜した話・〜決めた話など）" },
  { pattern: /した話$|した話[。、]/, label: "「〜した話」型" },
  { pattern: /作った話/, label: "「〜を作った話」型" },
  { pattern: /してみた話/, label: "「〜してみた話」型" },
  { pattern: /になった話/, label: "「〜になった話」型" },
  { pattern: /だった話/, label: "「〜だった話」型" },
  { pattern: /理想はこんな状態/, label: "「理想はこんな状態です」" },
  { pattern: /このまま放置すると/, label: "「このまま放置するとどうなるか」" },
  { pattern: /最悪のパターン/, label: "「最悪のパターンは」" },
  { pattern: /最悪な未来/, label: "「さらに最悪な未来は」" },
  { pattern: /と感じたことはありませんか/, label: "「〜と感じたことはありませんか？」" },
  { pattern: /(前編|後編|Vol\.\s*\d|第\s*\d+\s*回)/, label: "シリーズ物表現（前編/後編/Vol.N/第N回）" },
];

const FILENAME_NG_CHARS = /[\\/:*?"<>|]/g;

export const NEXT_ACTION_MCP =
  'get_reference(path="references/title-guidelines.md") で構文パターンA〜Hを読み、それに沿ってタイトルを作り直してください。' +
  "末尾の切り捨てではなく、前半30文字のホリゾンタル入口を維持したまま後半を圧縮します。";

export interface TitleCheck {
  id: string;
  name: string;
  ok: boolean;
  detail: string;
  over?: number;
}

export interface TitleResult {
  ok: boolean;
  title: string;
  length: number;
  maxChars: number;
  checks: TitleCheck[];
  failed: string[];
  nextAction: string | null;
}

function countChars(text: string): number {
  return [...text.normalize("NFC")].length;
}

export function validateTitle(rawTitle: string, maxChars: number = DEFAULT_MAX_CHARS): TitleResult {
  const title = rawTitle.normalize("NFC").trim();
  const checks: TitleCheck[] = [];

  const length = countChars(title);
  checks.push({
    id: "T1",
    name: "文字数",
    ok: length <= maxChars,
    detail: `${length}文字 / 上限${maxChars}文字`,
    ...(length > maxChars ? { over: length - maxChars } : {}),
  });

  checks.push({ id: "T2", name: "非空", ok: length > 0, detail: length > 0 ? "1文字以上" : "空文字" });

  const multiline = /[\r\n]/.test(rawTitle);
  checks.push({ id: "T3", name: "単一行", ok: !multiline, detail: multiline ? "改行が含まれている" : "改行なし" });

  const emoji = findEmoji(title);
  checks.push({
    id: "T4",
    name: "絵文字なし",
    ok: emoji.length === 0,
    detail: emoji.length === 0 ? "絵文字なし" : `絵文字あり: ${emoji.join(" ")}`,
  });

  const forbidden = FORBIDDEN_PATTERNS.filter((f) => f.pattern.test(title)).map((f) => f.label);
  checks.push({
    id: "T5",
    name: "禁止表現なし",
    ok: forbidden.length === 0,
    detail: forbidden.length === 0 ? "禁止表現なし" : `検出: ${forbidden.join(" / ")}`,
  });

  const ngChars = title.match(FILENAME_NG_CHARS) ?? [];
  checks.push({
    id: "T6",
    name: "ファイル名安全",
    ok: ngChars.length === 0,
    detail: ngChars.length === 0 ? "ファイル名に使えない文字なし" : `使用不可文字: ${[...new Set(ngChars)].join(" ")}`,
  });

  const failed = checks.filter((c) => !c.ok);
  return {
    ok: failed.length === 0,
    title,
    length,
    maxChars,
    checks,
    failed: failed.map((c) => `${c.id} ${c.name}: ${c.detail}`),
    nextAction: failed.length === 0 ? null : NEXT_ACTION_MCP,
  };
}
