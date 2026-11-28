// test/parity/fixtures.json を作る (T10)。移植元の Python / Node を実際に動かし、その結果を正解として残す。
//
// 使い方: pnpm parity:fixtures
//   - validate-json-schema-subset: test/parity/oracle.py を `python3 -I` で動かす (種を固めた fuzz と、狙った入力)。
//   - validate-title: 元の script を `node validate-title.js --title … --max …` で動かす (stdout の JSON と終了コード)。
// 移植元の sha256 も残す。移植元が変わったら、この script を回し直して fixture を作り直す。
// 大量の fuzz (数万件) は scripts/parity-fuzz.ts で手動で回す。
import { spawnSync } from "node:child_process";
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import type { SchemaCase, TitleCase } from "../test/parity/compare.ts";
import { paritySourceHashes } from "./parity-sources.ts";

const SERVICE = path.join(import.meta.dirname, "..");
const REPO = path.join(SERVICE, "../..");
const PLANNER = path.join(REPO, "plugins/system-dev-planner");
const VALIDATOR_PY = path.join(PLANNER, "scripts/validate-json-schema-subset.py");
const TITLE_JS = path.join(REPO, "plugins/x-longpost-creator/scripts/validate-title.js");
const ORACLE = path.join(SERVICE, "test/parity/oracle.py");
const OUT = path.join(SERVICE, "test/parity/fixtures.json");

const FUZZ_SEED = 20261126;
const FUZZ_COUNT = 1_200;

type Req = { name: string; instance: string; schema: string; expectUnsupported?: boolean; resumeBudgets?: number[] };

/**
 * 深い入力の分割再開に使う予算。cursor は根から辿り直して再開し、辿り直しも CPU を使うので予算に数える。
 * 深さ d で止めた次の呼び出しは d を辿り直しに使うため、予算が小さいと 1 回に 1 歩しか進まず O(d²) になる。
 * 鎖 (歩数のほぼ全部が深さ) は 850 で約 50 回、入れ子の配列 (1 段ごとに items と $ref の 2 frame なので深さ約 800・
 * 1,200 歩) は 850 と 1,000 で数回に分けて再開する。
 */
const CHAIN_RESUME_BUDGETS = [850];
const NESTED_RESUME_BUDGETS = [850, 1000];

// ---- 実例: 同梱の schema と example ----

function realCases(): Req[] {
  const cases: Req[] = [];
  const example = readFileSync(path.join(PLANNER, "examples/feature-context.example.json"), "utf8");
  const featureSchema = readFileSync(path.join(PLANNER, "schemas/feature-context.schema.json"), "utf8");
  cases.push({ name: "feature-context: 同梱の example", instance: example, schema: featureSchema });

  // example を少しずつ壊す (必須の欠落・型の誤り・余分な項目・空の配列)。
  const base = JSON.parse(example) as Record<string, unknown>;
  const keys = Object.keys(base);
  for (const key of keys) {
    const { [key]: _drop, ...rest } = base;
    cases.push({ name: `feature-context: ${key} を外す`, instance: JSON.stringify(rest), schema: featureSchema });
    cases.push({
      name: `feature-context: ${key} を数にする`,
      instance: JSON.stringify({ ...base, [key]: 12345 }),
      schema: featureSchema,
    });
  }
  cases.push({
    name: "feature-context: 余分な項目",
    instance: JSON.stringify({ ...base, unexpected: true, "改行\nを含む key": 1 }),
    schema: featureSchema,
  });

  // 同梱の 9 本の schema を、いろいろな形の instance に当てる (実際の keyword の組み合わせを通す)。
  const generic = ["{}", "[]", '"x"', "null", "0", "1.5", example];
  for (const file of readdirSync(path.join(PLANNER, "schemas")).sort()) {
    if (!file.endsWith(".schema.json")) continue;
    const schema = readFileSync(path.join(PLANNER, "schemas", file), "utf8");
    generic.forEach((instance, i) => cases.push({ name: `${file} × instance#${i}`, instance, schema }));
  }
  return cases;
}

// ---- 深さの境界 ($ref の鎖で入れ子を作る。JSON 自体は浅いので json.loads の再帰には当たらない) ----

function refChain(n: number): string {
  const defs: Record<string, unknown> = {};
  for (let i = 0; i < n; i++) defs[`d${i}`] = { $ref: `#/$defs/d${i + 1}` };
  defs[`d${n}`] = { type: "integer" };
  return JSON.stringify({ $defs: defs, $ref: "#/$defs/d0" });
}

function depthCases(): Req[] {
  // 根の frame が depth 1。根の $ref で 1 段、鎖の n 本で n 段を足すので、末端の depth は n + 2。
  // n = 898 で depth 900 (MAX_DEPTH ちょうど)。n = 899 (depth 901) は TS だけが断る既知の差なので
  // 照合には入れず、test/parity/schema.test.ts で別に確かめる。1,100 段は Python も再帰の上限 (1,000) で止まる。
  const nestedArrays = (n: number) => "[".repeat(n) + "]".repeat(n);
  const recursiveArray = JSON.stringify({
    $defs: { n: { type: "array", items: { $ref: "#/$defs/n" } } },
    $ref: "#/$defs/n",
  });
  return [
    { name: "深さ: $ref の鎖 898 段 (depth 900 = 上限ちょうど)", instance: "1", schema: refChain(898) },
    { name: "深さ: $ref の鎖 898 段 (型の違反)", instance: '"x"', schema: refChain(898) },
    { name: "深さ: $ref の鎖 1,100 段 (両方とも再帰の上限で止まる)", instance: "1", schema: refChain(1100) },
    { name: "深さ: $ref の循環", instance: "1", schema: JSON.stringify({ $ref: "#" }) },
  ]
    .map((c): Req => ({ ...c, resumeBudgets: CHAIN_RESUME_BUDGETS }))
    .concat({
      name: "深さ: 入れ子の配列 400 段",
      instance: nestedArrays(400),
      schema: recursiveArray,
      resumeBudgets: NESTED_RESUME_BUDGETS,
    });
}

// ---- 正規表現 (pattern) の probe ----

const REGEX_PROBES: [pattern: string, subjects: string[]][] = [
  ["^(a)\\1$", ["aa", "ab", "a"]],
  ["^(?P<x>[ab])(?P=x)$", ["aa", "bb", "ab"]],
  ["^(?:x(a))\\1$", ["xaa", "xab"]],
  ["(?i)^(a)\\1$", ["aA", "Aa", "ab"]],
  ["\\1(a)", ["aa"]],
  ["(a\\1)", ["aa"]],
  ["(a)\\2", ["aa"]],
  ["\\d", ["5", "١", "a", "²", "५"]],
  ["\\w", ["\u00e9", "_", "-", "\u0663", "\u00aa", "\u{1f600}"]],
  ["\\s", [" ", "\u001c", "\u0085", "\u00a0", "\u200b", "\u3000", "\u2028"]],
  ["^\\S+$", ["abc", "a b", "a\u00a0b"]],
  ["\\b\\w+\\b", ["日本語", "a-b", "-"]],
  ["\\Bb", ["ab", "b"]],
  ["a$", ["a", "a\n", "a\n\n", "ab"]],
  ["^a\\Z", ["a", "a\n"]],
  ["\\Aab", ["ab", "xab"]],
  ["(?i)stra\u00dfe", ["STRASSE", "Stra\u00dfe", "STRA\u1e9eE"]],
  ["(?i)k", ["K", "\u212a"]],
  ["(?i)[a-z]+", ["ABC", "\u017f", "\u0131"]],
  ["(?i)\u00e9", ["\u00c9"]],
  ["(?s)a.b", ["a\nb"]],
  ["a.b", ["a\nb", "a\rb", "a\u2028b"]],
  ["(?m)^b", ["a\nb", "a\rb"]],
  ["(?m)a$", ["a\nb", "a\rb"]],
  ["(?x) a b # comment", ["ab", "a b"]],
  ["^.{2}$", ["\u{1f600}x", "ab", "\u00e9", "e\u0301"]],
  ["[^a]", ["😀"]],
  ["^[😀-😂]$", ["😁", "😃"]],
  ["x*?y", ["xxy"]],
  ["(?=a)a", ["a"]],
  ["(?<=a)b", ["ab", "b"]],
  ["(?<!a)b", ["ab", "cb"]],
  ["a{2,}", ["aa", "a"]],
  ["^a{,2}b$", ["ab", "aaab", "b"]],
  ["a{", ["a{"]],
  ["a{1", ["a{1"]],
  ["\\u00e9", ["é"]],
  ["\\x41", ["A"]],
  ["\\101", ["A"]],
  ["\\0", ["\u0000"]],
  ["[\\d-z]", ["-", "5", "y"]],
  ["[a-]", ["-"]],
  ["[]a]", ["]"]],
  ["[[]", ["["]],
  ["[\\w--a]", ["-", "b"]],
  ["(?P<n>a)b", ["ab"]],
  ["(?:ab)+$", ["abab", "aba"]],
  ["a|", ["", "b"]],
  ["", ["x"]],
  ["(?i:a)b", ["Ab", "AB"]],
  ["(?-i:a)b", ["ab"]],
  ["(?u)\\w", ["é"]],
  ["(?a)\\w", ["é", "a"]],
  ["(?a)\\d", ["١"]],
  ["^\\d{4}-\\d{2}-\\d{2}$", ["2024-01-01", "２０２４-01-01"]],
  ["^[A-Z]{2,}-\\d+$", ["AB-12", "ab-12"]],
  ["^T-\\d+$", ["T-1", "T-"]],
  ["^[a-z0-9-]+$", ["feature-1", "Feature"]],
  ["a++b", ["aab"]],
  ["(?>ab|a)c", ["ac", "abc"]],
  ["\\$\\{[A-Z_]+\\}", ["${HOME}"]],
  // 元でも例外になる (両方とも error で一致すればよい)
  ["\\p{L}", ["a"]],
  ["(", ["a"]],
  ["*a", ["a"]],
  ["a**", ["a"]],
  ["[a", ["a"]],
  ["(?L)a", ["a"]],
  ["\\z", ["a"]],
  ["(?<n>a)", ["a"]],
];

/** 元 (Python) は検証できるが、TS では正しく写せないので断るもの (推測で別の意味にしない)。 */
// 後方参照は、繰り返し・選択肢・否定の先読みの外の group を指すものだけ JS へ移せる (pyregex.ts)。
// 中の group を指すと、group の取り直し (JS は繰り返しのたびに捕捉を消す) が Python と違うので断る。
const REGEX_UNSUPPORTED: [pattern: string, subject: string][] = [
  ["(a)*\\1", "aaa"],
  ["(?:(a)|b)\\1", "aa"],
  ["(?!(a)b)\\1", "a"],
  ["(a)?(?(1)b|c)", "ab"],
  ["\\N{DIGIT ONE}", "1"],
];

function regexCases(): Req[] {
  const cases: Req[] = [];
  for (const [pattern, subjects] of REGEX_PROBES) {
    for (const s of subjects) {
      cases.push({
        name: `pattern ${JSON.stringify(pattern)} × ${JSON.stringify(s)}`,
        instance: JSON.stringify(s),
        schema: JSON.stringify({ pattern }),
      });
    }
  }
  for (const [pattern, s] of REGEX_UNSUPPORTED) {
    cases.push({
      name: `unsupported ${JSON.stringify(pattern)}`,
      instance: JSON.stringify(s),
      schema: JSON.stringify({ pattern }),
      expectUnsupported: true,
    });
  }
  return cases;
}

// ---- Python の数と比較の細部 (NaN の共有 object・bool と int・大きな整数・-0.0) ----

function numericCases(): Req[] {
  const c = (name: string, instance: string, schema: string): Req => ({ name: `数: ${name}`, instance, schema });
  return [
    c("const NaN", "NaN", '{"const": NaN}'),
    c("enum [NaN]", "NaN", '{"enum": [NaN]}'),
    c("const [NaN]", "[NaN]", '{"const": [NaN]}'),
    c("uniqueItems [NaN, NaN]", "[NaN, NaN]", '{"uniqueItems": true}'),
    c("enum [1] と true", "true", '{"enum": [1]}'),
    c("enum [true] と 1.0", "1.0", '{"enum": [true]}'),
    c("const 1 と 1.0", "1.0", '{"const": 1}'),
    c("uniqueItems 1 と 1.0", "[1, 1.0]", '{"uniqueItems": true}'),
    c("uniqueItems 0.0 と -0.0", "[0.0, -0.0]", '{"uniqueItems": true}'),
    c("uniqueItems の key の順", '[{"a":1,"b":2},{"b":2,"a":1}]', '{"uniqueItems": true}'),
    c("2**53+1 と float", "9007199254740993", '{"maximum": 9007199254740992.0}'),
    c("巨大な整数", "123456789012345678901234567890", '{"minimum": 1e29, "type": "integer"}'),
    c("1e400 は inf", "1e400", '{"maximum": 1e308}'),
    c("minimum に bool", "0", '{"minimum": true}'),
    c("minLength に float", '"ab"', '{"minLength": 2.5}'),
    c("minLength に文字列 (元は TypeError)", '"ab"', '{"minLength": "x"}'),
    c("サロゲートの長さ", '"😀"', '{"maxLength": 1}'),
    c("date-time の Z", '"2024-01-01T00:00:00Z"', '{"format": "date-time"}'),
    c("date-time のずれ", '"2024-01-01T00:00:00+09:00"', '{"format": "date-time"}'),
    c("date-time の時差なし", '"2024-01-01T00:00:00"', '{"format": "date-time"}'),
    c("date-time の日付だけ", '"2024-01-01"', '{"format": "date-time"}'),
    c("date-time の小数秒", '"2024-01-01T00:00:00.123456Z"', '{"format": "date-time"}'),
    c("date-time の ZZ", '"2024-01-01T00:00:00ZZ"', '{"format": "date-time"}'),
    c("date-time の空白区切り", '"2024-01-01 00:00:00Z"', '{"format": "date-time"}'),
    c("date-time の 24 時", '"2024-01-01T24:00:00Z"', '{"format": "date-time"}'),
    c("required が文字列", '{"a": 1}', '{"required": "ab"}'),
    c("enum が文字列 (部分一致)", '"b"', '{"enum": "abc"}'),
    c("enum が dict (key の一致)", '"a"', '{"enum": {"a": 1}}'),
    c("properties の key の順", '{"b": 1, "a": "x"}', '{"properties": {"b": {"type":"string"}, "a": {"type":"integer"}}}'),
    c("additionalProperties の並び (code point 順)", '{"é": 1, "z": 1, "😀": 1, "a": 1, "ｚ": 1}', '{"additionalProperties": false}'),
    c("重複した key (後勝ち)", '{"a": 1, "a": "x"}', '{"properties": {"a": {"type": "string"}}}'),
  ];
}

// ---- validate-title ----

const TITLE_CASES: [name: string, title: string, max?: number][] = [
  ["通常", "プロンプトが思い通りに動かない。原因は前提の省略"],
  ["ちょうど 50 文字", "あ".repeat(50)],
  ["51 文字", "あ".repeat(51)],
  ["サロゲート 50 文字", "𠮷".repeat(50)],
  ["サロゲート 51 文字", "𠮷".repeat(51)],
  ["NFD の濁点", "\u304b\u3099".repeat(30)],
  ["前後の空白", "  タイトル　 "],
  ["空", ""],
  ["空白だけ", " 　 "],
  ["改行", "一行目\n二行目"],
  ["CR", "一行目\r二行目"],
  ["前後の改行 (trim で消えるが T3 は元の文字列で見る)", "\nタイトル\n"],
  ["絵文字", "成功した😀"],
  ["ZWJ の絵文字", "家族👨‍👩‍👧の話題"],
  ["異体字セレクタ付き", "ハート❤️の数"],
  ["国旗 (Extended_Pictographic ではない)", "日本🇯🇵の制度"],
  ["数字の keycap", "1️⃣から始める"],
  ["〜した話", "AIでアプリを作った話"],
  ["決めた話。", "転職を決めた話。次の一歩"],
  ["だ話", "それは大事だ話"],
  ["昔話 (対象外)", "昔話から学ぶ設計"],
  ["してみた話", "毎朝走ってみた話"],
  ["になった話", "エンジニアになった話"],
  ["だった話", "原因はDNSだった話"],
  ["理想はこんな状態", "理想はこんな状態です"],
  ["このまま放置すると", "このまま放置するとどうなるか"],
  ["最悪のパターン", "最悪のパターンは何か"],
  ["最悪な未来", "さらに最悪な未来は"],
  ["と感じたことはありませんか", "疲れたと感じたことはありませんか？"],
  ["前編", "設計入門 前編"],
  ["Vol.", "設計入門 Vol. 3"],
  ["第 N 回", "設計入門 第 12 回"],
  ["ファイル名の禁止文字", 'A/B: "C" <D> | E? F* G\\'],
  ["禁止文字の重複", "a/b/c/d"],
  ["複数の違反", "第1回 😀 作った話/まとめ\n" + "あ".repeat(60)],
  ["max 10", "あいうえおかきくけこさ", 10],
  ["max 1", "あ", 1],
  ["max 200", "あ".repeat(150), 200],
  ["max 0 (元は引数の誤り)", "あ", 0],
  ["max -1 (元は引数の誤り)", "あ", -1],
  ["12 文字を超える前置き＋た話", "あいうえおかきくけこさしすせそた話"],
  ["ASCII", "How I fixed the DNS"],
  ["タブ", "a\tb"],
];

function runTitle(title: string, max: number): { exit: number; output: TitleCase["output"] } {
  const r = spawnSync("node", [TITLE_JS, "--title", title, "--max", String(max)], { encoding: "utf8" });
  if (r.error) throw r.error;
  const exit = r.status ?? -1;
  if (exit !== 0 && exit !== 1 && exit !== 2) throw new Error(`validate-title.js が想定外の終了コード ${exit}: ${r.stderr}`);
  return { exit, output: exit === 2 ? null : (JSON.parse(r.stdout) as TitleCase["output"]) };
}

// ---- 組み立て ----

function runOracle(cases: Req[]): { python: string; fuzz: SchemaCase[]; cases: (Req & { result: SchemaCase["result"] })[] } {
  const r = spawnSync("python3", ["-I", ORACLE, VALIDATOR_PY], {
    input: JSON.stringify({ fuzz: { seed: FUZZ_SEED, count: FUZZ_COUNT }, cases }),
    encoding: "utf8",
    maxBuffer: 256 * 1024 * 1024,
  });
  if (r.error) throw r.error;
  if (r.status !== 0) throw new Error(`oracle.py が失敗しました (exit ${r.status}):\n${r.stderr}`);
  return JSON.parse(r.stdout);
}

function main(): void {
  const requests = [...realCases(), ...depthCases(), ...regexCases(), ...numericCases()];
  const oracle = runOracle(requests);
  const schema: SchemaCase[] = [
    ...oracle.cases.map(({ name, instance, schema: s, result, expectUnsupported, resumeBudgets }) => ({
      name,
      instance,
      schema: s,
      result,
      ...(expectUnsupported ? { expectUnsupported } : {}),
      ...(resumeBudgets ? { resumeBudgets } : {}),
    })),
    ...oracle.fuzz.map((f, i) => ({ name: `fuzz#${i}`, ...f })),
  ];

  const title: TitleCase[] = TITLE_CASES.map(([name, t, max = 50]) => ({ name, title: t, max, ...runTitle(t, max) }));
  const node = spawnSync("node", ["--version"], { encoding: "utf8" }).stdout.trim();

  const fixtures = {
    note: "生成物: pnpm parity:fixtures (手で直さない)。移植元を動かした結果を正解として残す。",
    python: oracle.python,
    node,
    fuzz: { seed: FUZZ_SEED, count: FUZZ_COUNT },
    sources: paritySourceHashes(REPO),
    schema,
    title,
  };
  // 1 行に 1 件 (差分を行で追えるように・整形の空白で膨らませない)。
  const lines = (xs: unknown[]) => xs.map((x) => `  ${JSON.stringify(x)}`).join(",\n");
  const { schema: _s, title: _t, ...head } = fixtures;
  const headJson = JSON.stringify(head, null, 1).slice(0, -2);
  writeFileSync(OUT, `${headJson},\n "schema": [\n${lines(schema)}\n ],\n "title": [\n${lines(title)}\n ]\n}\n`);
  const errors = schema.filter((c) => "error" in c.result).length;
  console.log(
    `fixtures.json: schema ${schema.length} 件 (うち元が例外 ${errors} 件) / title ${title.length} 件 ` +
      `(python ${oracle.python}, node ${node})`,
  );
}

main();
