#!/usr/bin/env node

/**
 * 次の投稿日を計算するスクリプト
 *
 * 00ネタファイルから最新投稿日を抽出し、+1日した日付を返す
 *
 * Usage:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js [--neta-file <path>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js --neta-file "${XLP_NETA_FILE}"
 *
 * 00ネタの場所: --neta-file → XLP_NETA_FILE → output-config.json の paths.netaFile（XLP_VAULT_ROOT で解く）。
 * 解き方は lib/xlp-paths.js の netaFile。どれでも決まらないときは推測したパスで代用せず、終了コード1で止める。
 *
 * Output:
 *   JSON形式で次の投稿日を出力
 *   { "nextDate": "2026-02-05", "latestDate": "2026-02-04", "source": "00ネタファイル" }
 *
 * 予約分（リンクの日付が暦に無い回。例 2026-99-99）は最新日付の候補から外す。
 * 外したときだけ、出力の最後に reservedExcluded（[{ date, name }]。name はネタファイルに書かれたリンク名）を足す。
 * 0000-00-00 は予約分に数えない（これまでどおり）。最新日付の候補にも入れない（候補は暦にある日付だけ）。
 * 予約分の判定は style-profile-lib.js の isReservedDate、暦にある日付かは isCalendarDate。
 *
 * 終了コード: 0 = 成功 / 1 = 日付を抽出できない・00ネタの場所が決まらない / 2 = 引数エラー / 3 = ファイルエラー
 */

const fs = require("fs");
const xlp = require("./lib/xlp-paths");
const { isReservedDate, isCalendarDate } = require("./style-profile-lib");

const EXIT_SUCCESS = 0;
const EXIT_FAIL = 1;
const EXIT_ARGS_ERROR = 2;
const EXIT_FILE_ERROR = 3;

function showHelp() {
  console.log(`
Usage: node \${PLUGIN_ROOT:-\${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js [options]

Options:
  --neta-file <path>  00ネタファイルのパス
                      省略時は XLP_NETA_FILE → output-config.json の paths.netaFile（XLP_VAULT_ROOT で解く）。
                      どれでも決まらないときは終了コード1で止める
  -h, --help          このヘルプを表示

終了コード: 0 = 成功 / 1 = 日付を抽出できない・00ネタの場所が決まらない / 2 = 引数エラー / 3 = ファイルエラー
  `);
}

function parseArgs(args) {
  const result = {};
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "-h" || args[i] === "--help") {
      result.help = true;
    } else if (args[i] === "--neta-file") {
      // 値の無い --neta-file を黙って無視すると、本人が渡したつもりのファイルでなく env 側のファイルを読んでしまう
      if (!args[i + 1] || args[i + 1].startsWith("--")) {
        result.error = "--neta-file の後にパスを指定してください";
      } else {
        result.netaFile = args[++i];
      }
    }
  }
  return result;
}

function extractLatestDate(content) {
  // パターン: X長文投稿-prompt作成 - YYYY-MM-DD
  const datePattern = /X長文投稿-prompt作成 - (\d{4}-\d{2}-\d{2})/g;
  const dates = [];

  let match;
  while ((match = datePattern.exec(content)) !== null) {
    // 予約分（暦に無い日付）は投稿日がまだ無いので、最新日付の候補に入れない。
    // 0000-00-00（ネタ一覧そのもの）も投稿日ではないので候補に入れない（予約分にも数えない）。
    // 候補に入れると、ほかに日付が無いときに +1日 の計算が RangeError で落ちる
    if (isCalendarDate(match[1])) dates.push(match[1]);
  }

  if (dates.length === 0) {
    return null;
  }

  // 最新日付を取得（日付文字列をソートして最大値を取得）
  dates.sort((a, b) => b.localeCompare(a));
  return dates[0];
}

/** 外した予約分を、ネタファイルに出た順に重複なく返す（[{ date, name }]。name はリンク名） */
function findReserved(content) {
  const pattern = /X長文投稿-prompt作成 - (\d{4}-\d{2}-\d{2})[^\]|\r\n]*/g;
  const seen = new Set();
  const found = [];
  let match;
  while ((match = pattern.exec(content)) !== null) {
    const name = match[0].trim();
    if (!isReservedDate(match[1]) || seen.has(name)) continue;
    seen.add(name);
    found.push({ date: match[1], name });
  }
  return found;
}

function addDays(dateStr, days) {
  // "YYYY-MM-DD" は UTC の 0時として読まれる。足すのも UTC で行い、
  // 夏時間のある地域で 23 時間の日をまたいでも同じ日付に戻らないようにする
  const date = new Date(dateStr);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().split("T")[0];
}

function main() {
  const args = process.argv.slice(2);
  const parsed = parseArgs(args);

  if (parsed.help) {
    showHelp();
    process.exit(EXIT_SUCCESS);
  }

  if (parsed.error) {
    console.error(`Error: ${parsed.error}`);
    showHelp();
    process.exit(EXIT_ARGS_ERROR);
  }

  // 00ネタの場所を決める（引数 → XLP_NETA_FILE → output-config.json）
  let netaFile;
  try {
    netaFile = xlp.netaFile(parsed.netaFile);
  } catch (err) {
    if (!(err instanceof xlp.XlpPathError)) throw err;
    console.error(`Error: ${err.message}`);
    process.exit(EXIT_FAIL);
  }

  // ファイル読み込み
  let content;
  try {
    content = fs.readFileSync(netaFile, "utf-8");
  } catch (err) {
    console.error(`Error: ファイルを読み込めません: ${netaFile}`);
    console.error(err.message);
    process.exit(EXIT_FILE_ERROR);
  }

  // 最新日付を抽出
  const latestDate = extractLatestDate(content);
  const reserved = findReserved(content);

  if (!latestDate) {
    // 本スクリプトの唯一の責務は「ネタファイルの最新日付 + 1日」を返すこと。
    // 抽出できなかったときに今日の日付を返すと、それは別の規則で作られた値であり、
    // 呼び出し側は正しい日付として受け取ってしまう（既存の投稿日と重複・逆行し得る）。
    // 警告を出しつつ値を返す選択肢もあるが、JSON を機械的に読む呼び出し側は
    // stderr を無視するため沈黙のフォールバックと変わらない。よって停止する。
    console.error(`Error: ネタファイルから投稿日を抽出できません: ${netaFile}`);
    console.error("期待する記載形式: X長文投稿-prompt作成 - YYYY-MM-DD");
    if (reserved.length) {
      console.error(`予約分（暦に無い日付）だけが見つかりました（最新日付の候補から外しています）: ${reserved.map((r) => r.date).join(", ")}`);
    }
    console.error("ネタファイルのパスが正しいか、日付付きの行が存在するかを確認してください。");
    process.exit(EXIT_FAIL);
  }

  // +1日した日付を計算
  const nextDate = addDays(latestDate, 1);

  const result = {
    nextDate,
    latestDate,
    source: "00ネタファイル"
  };
  if (reserved.length) result.reservedExcluded = reserved;

  console.log(JSON.stringify(result, null, 2));
  process.exit(EXIT_SUCCESS);
}

main();
