#!/usr/bin/env node
/**
 * read-post-material.js - 毎朝の分析が置く post-material.json（schema: post-material/1）を、
 * 長文1本を書く前の材料として読む入口。
 *
 * 本人が post-material.json のパスを渡した回だけ回す。ファイルを自分で探さない・投稿しない。
 * 回す段と材料の示し方は skills/run-x-longpost-create/references/post-material-entry.md が正本。
 *
 * 読む側の決まり（分析側の取り決め post-material/1 の「読む側の決まり」をこのスクリプトで確かめる）:
 *   1. schema が post-material/1 でなければ読まずに止める（知らない版を推測で読まない）
 *   2. auto_post が false でなければ読まずに止める
 *   3. day が作る回の日付（--date）より --max-age-days 日（既定 3）を超えて前なら stale を立てる（止めない）
 *      取り決めの外で、day が --date より後なら future を立てる（止めない。日付の取り違えを本人に示すため）
 *   4. x.state が「完了」でなければ x の中身は使わない（idea を null・learning_ids を空にし、
 *      unavailable・notice と読んだ日の欄を返す。idea の中の形は確かめない）
 *   5. 中身は材料として返すだけ。題名・本文・語尾・字数・禁止事項はここでは決めない
 *   6. youtube の欄は読まない（thumbnail_evidence の決まりは YouTube 側のもの）
 * 学びは learning_ids の ID だけを reach-learnings.js のカタログと照らす。学びの中身は返さない。
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/read-post-material.js \
 *     --file <post-material.json> --date <作る回の日付 YYYY-MM-DD> [--max-age-days 3] [--out <結果.json>]
 *
 * 結果は JSON で stdout へ出す。--out を付けると同じ JSON をファイルにも書く（.json に限る。
 * --file と同じファイルを指すパスは、リンクを挟んだ書き方も受け付けない（入力を結果で上書きするため）。
 * 置き先のフォルダが無ければ作る）。
 * ただし引数の誤り（bad-args。終了コード 2）と想定外のエラー（unexpected。終了コード 3）は、
 * JSON を stderr にだけ出し、stdout にも --out にも書かない。
 * ファイルの先頭の BOM は外してから読む。
 *
 * 終了コード:
 *   0 = 材料あり（x.state が完了で idea がある。古ければ stale: true、--date より後なら future: true）
 *   1 = 読んだが使う材料が無い（x.state が完了でない、または idea が null）
 *   2 = 読まずに止めた（schema 違い・auto_post が false でない・ファイルが無い・ファイルでない・JSON でない・
 *       形が違う・引数の誤り（--out が .json でないとき・--file と同じパスのときも））
 *   3 = 想定外のエラー
 */

"use strict";

const fs = require("fs");
const path = require("path");

const EXIT_OK = 0;
const EXIT_NO_MATERIAL = 1;
const EXIT_STOPPED = 2;
const EXIT_UNEXPECTED = 3;

const SCHEMA = "post-material/1";
const DEFAULT_MAX_AGE_DAYS = 3;
const DONE = "完了";
const STATES = ["完了", "取得待ち", "要判断", "停止", "未実行"];
const LEARNING_ID_RE = /^[A-Z]-[A-Z]-\d{2}$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const IDEA_TEXT_FIELDS = ["first_line", "aim", "draft", "source"];

const NOTICE_MATERIAL =
  "x.idea は次に書く長文1本の材料として示すだけです。本文の根拠は文字起こし（とメモ）だけで、" +
  "idea の draft・first_line を本文へそのまま写しません。題名・本文・語尾・字数・禁止事項は、" +
  "このスキルの手順と検査（xl-check.js ほか）で決めます。";
const NOTICE_LEARNINGS =
  "当てる学びは Step 1.6 の reach-learnings.js brief の active で決めます。" +
  "learning_ids は分析側が当てた学びの ID の控えで、ここでは中身を持ちません。";

class ArgError extends Error {}

function parseArgs(argv) {
  const args = { maxAgeDays: DEFAULT_MAX_AGE_DAYS };
  const takeValue = (i, flag) => {
    const value = argv[i + 1];
    if (value === undefined || value.startsWith("--")) throw new ArgError(`${flag} に値がありません`);
    return value;
  };
  for (let i = 2; i < argv.length; i++) {
    const token = argv[i];
    if (token === "--file") args.file = takeValue(i++, token);
    else if (token === "--date") args.date = takeValue(i++, token);
    else if (token === "--out") args.out = takeValue(i++, token);
    else if (token === "--max-age-days") {
      const raw = takeValue(i++, token);
      if (!/^\d+$/.test(raw)) throw new ArgError(`--max-age-days は 0 以上の整数で指定してください: ${raw}`);
      args.maxAgeDays = Number(raw);
    } else throw new ArgError(`知らない引数です: ${token}`);
  }
  if (!args.file) throw new ArgError("--file <post-material.json> を指定してください");
  if (!args.date) throw new ArgError("--date <作る回の日付 YYYY-MM-DD> を指定してください");
  if (!isDate(args.date)) throw new ArgError(`--date は YYYY-MM-DD の実在する日付で指定してください: ${args.date}`);
  // 結果は JSON なので、--out も .json に限る（拡張子と中身を揃え、取り違えた置き先を上書きしないため）。
  if (args.out !== undefined && path.extname(args.out).toLowerCase() !== ".json") {
    throw new ArgError(`--out は .json のファイルで指定してください: ${args.out}`);
  }
  // --out が --file と同じパスだと、読んだ post-material.json を結果で上書きしてしまうので止める。
  if (args.out !== undefined && isSameFile(args.out, args.file)) {
    throw new ArgError(`--out が --file と同じパスです。入力の post-material.json を結果で上書きするため止めました。--out には別のパスを指定してください: ${args.out}`);
  }
  return args;
}

// 2つのパスが同じファイルを指すか。path.resolve した形が同じなら同じとみなす。
// 形が違っても、どちらも在って同じ実体なら同じとみなす（macOS の /tmp と /private/tmp のような
// リンクを挟んだ書き方を、文字の比べだけでは見落とすため）。--out がまだ無いなら、上書きは起きない。
function isSameFile(a, b) {
  if (path.resolve(a) === path.resolve(b)) return true;
  let sa;
  let sb;
  try {
    sa = fs.statSync(a);
    sb = fs.statSync(b);
  } catch {
    return false;
  }
  return sa.ino !== 0 && sa.dev === sb.dev && sa.ino === sb.ino;
}

function isDate(value) {
  if (typeof value !== "string" || !DATE_RE.test(value)) return false;
  const d = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === value;
}

function daysBetween(from, to) {
  return Math.round((Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86400000);
}

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function isNullOrString(value) {
  return value === null || typeof value === "string";
}

// 読まずに止める理由・材料が無い理由を、同じ形の結果にまとめる。
function stopped(reason, detail, extra = {}) {
  return { rc: EXIT_STOPPED, result: { ok: false, reason, detail, ...extra } };
}

// x の欄の形を確かめる。違えば理由の文字列、合っていれば null。
function shapeErrorOfX(x) {
  if (!isPlainObject(x)) return "x の欄がありません（媒体が止まった日も x は必ず置く取り決めです）";
  if (!STATES.includes(x.state)) return `x.state が取り決めの値（${STATES.join("|")}）ではありません: ${JSON.stringify(x.state)}`;
  if (!("idea" in x)) return "x.idea がありません（中身が無い日は null を置く取り決めです）";
  if (!isNullOrString(x.unavailable === undefined ? null : x.unavailable)) return "x.unavailable は null か文字列です";
  // 決まり4: 完了でない日は idea を使わないので、その中の形でも止めない。
  if (x.state !== DONE) return null;
  if (x.idea === null) return null;
  const idea = x.idea;
  if (!isPlainObject(idea)) return "x.idea は null かオブジェクトです";
  if (typeof idea.id !== "string" || idea.id === "") return "x.idea.id がありません";
  if (typeof idea.title !== "string" || idea.title === "") return "x.idea.title がありません";
  for (const key of IDEA_TEXT_FIELDS) {
    if (!isNullOrString(idea[key] === undefined ? null : idea[key])) return `x.idea.${key} は null か文字列です`;
  }
  if (!Array.isArray(idea.learning_ids) || idea.learning_ids.some((id) => typeof id !== "string")) {
    return "x.idea.learning_ids は文字列の配列です（学びは ID だけを持つ取り決めです）";
  }
  return null;
}

// learning_ids を ID の形とカタログで分ける。学びの中身（rule・label など）は返さない。
function classifyLearningIds(ids) {
  let catalogIds = null;
  const known = [];
  const unknown = [];
  for (const id of ids) {
    if (!LEARNING_ID_RE.test(id)) {
      unknown.push(id);
      continue;
    }
    if (catalogIds === null) {
      const { CATALOG } = require("./reach-learnings");
      catalogIds = new Set(CATALOG.map((entry) => entry.id));
    }
    (catalogIds.has(id) ? known : unknown).push(id);
  }
  return { known, unknown };
}

function read(args) {
  const file = path.resolve(args.file);
  if (!fs.existsSync(file)) return stopped("file-not-found", `ファイルがありません: ${file}`, { file });
  if (!fs.statSync(file).isFile()) return stopped("not-a-file", `ファイルではありません（フォルダなど）: ${file}`, { file });

  let data;
  try {
    // 先頭の BOM は外す（Windows のメモ帳などで保存した JSON に付く）。
    const raw = fs.readFileSync(file, "utf8");
    data = JSON.parse(raw.charCodeAt(0) === 0xfeff ? raw.slice(1) : raw);
  } catch (error) {
    return stopped("invalid-json", `JSON として読めません: ${error.message}`, { file });
  }

  // 決まり1: 知らない版は推測で読まない。
  const schema = isPlainObject(data) ? data.schema : undefined;
  if (schema !== SCHEMA) {
    return stopped("schema-mismatch", `schema が ${SCHEMA} ではありません: ${JSON.stringify(schema === undefined ? null : schema)}`, { file, schema: schema === undefined ? null : schema });
  }
  // 決まり2: 自動投稿の印が false でなければ読まない。
  if (data.auto_post !== false) {
    return stopped("auto-post-not-false", `auto_post が false ではありません: ${JSON.stringify(data.auto_post === undefined ? null : data.auto_post)}`, { file, schema });
  }
  if (!isDate(data.day)) {
    return stopped("bad-shape", `day が YYYY-MM-DD の日付ではありません: ${JSON.stringify(data.day === undefined ? null : data.day)}`, { file, schema });
  }
  const xShapeError = shapeErrorOfX(data.x);
  if (xShapeError) return stopped("bad-shape", xShapeError, { file, schema, day: data.day });

  // 決まり3: 古ければ止めずに印を付け、本人に示してから使う。
  const ageDays = daysBetween(data.day, args.date);
  const stale = ageDays > args.maxAgeDays;
  // 取り決めの外: 分析日が作る回の日付より後なら、日付の取り違えを疑って本人に示す（止めない）。
  const future = ageDays < 0;
  const base = {
    file,
    schema,
    day: data.day,
    date: args.date,
    age_days: ageDays,
    max_age_days: args.maxAgeDays,
    stale,
    future,
    x_state: data.x.state,
  };
  const notice = [];
  if (stale) {
    notice.push(`分析日 ${data.day} は作る回の日付 ${args.date} より ${ageDays} 日前です（${args.maxAgeDays} 日を超えています）。古いことを本人に示してから使います。`);
  }
  if (future) {
    notice.push(`分析日 ${data.day} は作る回の日付 ${args.date} より ${-ageDays} 日後です。日付の取り違えでないかを本人に示してから使います。`);
  }

  // 決まり4: 完了でない媒体の中身は使わない。idea を null にし、理由と読んだ日の欄を返す。
  if (data.x.state !== DONE) {
    const unavailable = data.x.unavailable || `X の state は「${data.x.state}」です`;
    return {
      rc: EXIT_NO_MATERIAL,
      result: { ok: false, reason: "x-not-complete", ...base, unavailable, idea: null, learning_ids: { known: [], unknown: [] }, notice },
    };
  }
  if (data.x.idea === null) {
    const unavailable = data.x.unavailable || "X は完了ですが、次に書く1本の材料（idea）がありません";
    return {
      rc: EXIT_NO_MATERIAL,
      result: { ok: false, reason: "no-idea", ...base, unavailable, idea: null, learning_ids: { known: [], unknown: [] }, notice },
    };
  }

  // 決まり5: 材料として返すだけ。決まり6: youtube の欄は読まない。
  const idea = data.x.idea;
  const learningIds = classifyLearningIds(idea.learning_ids);
  if (learningIds.unknown.length > 0) {
    notice.push(`learning_ids のうちカタログに無い ID: ${learningIds.unknown.join(", ")}。中身は推測しません。`);
  }
  notice.push(NOTICE_MATERIAL, NOTICE_LEARNINGS);
  const picked = { id: idea.id, title: idea.title };
  for (const key of IDEA_TEXT_FIELDS) picked[key] = idea[key] === undefined ? null : idea[key];
  // 完了の日でも、分析側が null にした欄（report_html など）の理由は unavailable にある。捨てずにそのまま示す。
  const unavailable = data.x.unavailable === undefined ? null : data.x.unavailable;
  return {
    rc: EXIT_OK,
    result: { ok: true, reason: null, ...base, unavailable, idea: picked, learning_ids: learningIds, notice },
  };
}

function main() {
  let args;
  try {
    args = parseArgs(process.argv);
  } catch (error) {
    if (!(error instanceof ArgError)) throw error;
    console.error(JSON.stringify({ ok: false, reason: "bad-args", detail: error.message }));
    process.exit(EXIT_STOPPED);
  }
  const { rc, result } = read(args);
  const text = `${JSON.stringify(result, null, 2)}\n`;
  if (args.out) {
    const out = path.resolve(args.out);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, text, "utf8");
  }
  process.stdout.write(text);
  process.exit(rc);
}

if (require.main === module) {
  try {
    main();
  } catch (error) {
    console.error(JSON.stringify({ ok: false, reason: "unexpected", detail: error && error.stack ? error.stack : String(error) }));
    process.exit(EXIT_UNEXPECTED);
  }
}

module.exports = { SCHEMA, STATES, parseArgs, read, shapeErrorOfX, classifyLearningIds, daysBetween, isDate };
