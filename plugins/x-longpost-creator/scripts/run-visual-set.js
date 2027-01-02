#!/usr/bin/env node
/**
 * run-visual-set.js - 1投稿の画像4枚（図解・Xサムネ・noteサムネ・X投稿に貼る図解サムネイル）を作る
 * 手順を順に束ねる。
 *
 * 判定は持たない。各段の合否は呼び出す CLI の終了コードそのもので、ここでは
 * 「どの段がいくつで終わったか」と「できた画像の事実（絶対パス・sha256・寸法・署名）」を
 * summary.json へ書くだけにする。目視確認（record-thumbnail-review.js）と投稿への差し込み
 * （embed-visual-paths.js）は画像を開いた人・エージェントが行うので、ここには入れない。
 *
 * 前提: <image-dir> に visual-structure.json と、サムネの kind の {kind}.prompt.txt が置いてある
 * （構造データとサムネのプロンプトは設計役が書く。ここでは作らない）。
 * 図解の diagram.prompt.txt は、build に --write-diagram-prompt を渡して構造データから組み立てる
 * （既定）。設計役が手で書いた diagram.prompt.txt を使う回だけ --keep-diagram-prompt を付ける。
 * その場合も build が DP-C09・DP-C10・DP-C12 で照らし、通らなければ build の段で止まる
 * （DP-C01〜DP-C12 をすべて守るのは手で書く設計役）。
 * X投稿に貼る図解サムネイルの x-hook.prompt.txt は、build が構造データの hook から既定で組み立てる
 * （--write-diagram-prompt のようなフラグは要らない）。設計役が手で書いた x-hook.prompt.txt を使う回だけ
 * --keep-hook-prompt を付ける。その場合も build が HB-11（見出しと札の文字がすべて引用されているか）で照らす。
 *
 * 段の順序（前の段が 0 以外で終わったら、その先は走らせない）:
 *   1. build     build-visual-prompts.js --structure <dir>/visual-structure.json --out-dir <dir> --only <kinds>
 *                [--write-diagram-prompt]（kinds に diagram があり、--keep-diagram-prompt が無いとき）
 *                [--keep-hook-prompt]（kinds に x-hook があり、--keep-hook-prompt を付けたとき）
 *   2. no-emoji  check-no-emoji.js --file <dir>/<kind>.prompt.txt（kind ごと）
 *   3. lint      lint-thumbnail-prompt.js --image-dir <dir> --structure ... --only <サムネのkind>（サムネが無ければ skipped）
 *                サムネの kind は配色がサムネイル（palette "thumbnail"）のもので、x-hook も入る（lint の HL-01〜HL-13）
 *   4. generate  generate-images-codex.js --image-dir <dir> --only <kinds> --require-reference-images [--dry-run]
 *                --parallel のときは kind ごとに別プロセスで同時に回す。生成されたままの画像は
 *                {kind}.raw.png に残り、規定の寸法に直したものが {kind}.png になる
 *   5. validate  validate-visual-assets.js --image-dir <dir> --only <kinds> --strict（--dry-run では skipped）
 *
 * 使用例:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/run-visual-set.js --image-dir /path/to/images --out /path/to/summary.json
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/run-visual-set.js --image-dir /path/to/images --only diagram --dry-run --out /path/to/summary.json
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/run-visual-set.js --image-dir /path/to/images --parallel --out /path/to/summary.json
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/run-visual-set.js --image-dir /path/to/images --keep-diagram-prompt --out /path/to/summary.json
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/run-visual-set.js --image-dir /path/to/images --only x-hook --dry-run --out /path/to/summary.json
 *
 * 終了コード: 0 = 全段 0 / 1 = どこかの段で止まった / 2 = 引数・入力の誤り（summary は書かない）
 */

"use strict";

const childProcess = require("child_process");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const VISUAL_SPEC = require("../skills/run-x-visual-generate/references/visual-spec.json");

const SCRIPTS_DIR = __dirname;
const KNOWN_KINDS = Object.keys(VISUAL_SPEC.kinds);
// lint へ回す kind。配色がサムネイルのもの（x-thumb・note-thumb と、同じ配色の x-hook）。
const THUMB_KINDS = KNOWN_KINDS.filter((kind) => VISUAL_SPEC.kinds[kind].palette === "thumbnail");
const HOOK_KINDS = KNOWN_KINDS.filter((kind) => VISUAL_SPEC.kinds[kind].family === "hook");
const TAIL_CHARS = 4000;

function usageError(message) {
  console.error(JSON.stringify({
    ok: false,
    error: message,
    usage: "node run-visual-set.js --image-dir <dir> [--only diagram,x-thumb,note-thumb,x-hook] [--dry-run] [--parallel] [--keep-diagram-prompt] [--keep-hook-prompt] --out <summary.json>",
  }, null, 2));
  process.exit(2);
}

function parseArgs(argv) {
  const args = { dryRun: false, parallel: false, keepDiagramPrompt: false, keepHookPrompt: false };
  for (let i = 2; i < argv.length; i++) {
    const token = argv[i];
    if (token === "--image-dir" || token === "--only" || token === "--out") {
      const value = argv[++i];
      if (value === undefined || value.startsWith("--")) usageError(`${token} に値がありません`);
      if (token === "--image-dir") args.imageDir = value;
      else if (token === "--only") args.only = value;
      else args.out = value;
    } else if (token === "--dry-run") args.dryRun = true;
    else if (token === "--parallel") args.parallel = true;
    else if (token === "--keep-diagram-prompt") args.keepDiagramPrompt = true;
    else if (token === "--keep-hook-prompt") args.keepHookPrompt = true;
    else usageError(`未知の引数: ${token}`);
  }
  return args;
}

function tail(text) {
  const value = String(text || "");
  return value.length > TAIL_CHARS ? value.slice(value.length - TAIL_CHARS) : value;
}

function runSync(script, argv) {
  const scriptPath = path.join(SCRIPTS_DIR, script);
  const proc = childProcess.spawnSync(process.execPath, [scriptPath, ...argv], {
    encoding: "utf8",
    env: process.env,
    maxBuffer: 64 * 1024 * 1024,
  });
  return {
    argv: [script, ...argv],
    rc: proc.status === null ? 1 : proc.status,
    signal: proc.signal || null,
    stdoutTail: tail(proc.stdout),
    stderrTail: tail(proc.stderr || (proc.error ? proc.error.message : "")),
  };
}

function runAsync(script, argv) {
  const scriptPath = path.join(SCRIPTS_DIR, script);
  return new Promise((resolve) => {
    const child = childProcess.spawn(process.execPath, [scriptPath, ...argv], { env: process.env });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => { stdout += chunk; });
    child.stderr.on("data", (chunk) => { stderr += chunk; });
    child.on("error", (err) => { stderr += err.message; });
    child.on("close", (code, signal) => {
      resolve({
        argv: [script, ...argv],
        rc: code === null ? 1 : code,
        signal: signal || null,
        stdoutTail: tail(stdout),
        stderrTail: tail(stderr),
      });
    });
  });
}

// 画像の事実だけを読む。署名は先頭バイト、寸法は PNG の IHDR から取る（判定はしない）。
// raw は generate-images-codex.js が残す生成されたままの画像（{kind}.raw.png）で、
// 寸法を直す前の実体。納品・差し込みに使うのは {kind}.png だけ。
function imageFacts(kind, imageDir) {
  return {
    kind,
    ...fileFacts(path.join(imageDir, `${kind}.png`)),
    raw: fileFacts(path.join(imageDir, `${kind}.raw.png`)),
  };
}

function fileFacts(absolutePath) {
  if (!fs.existsSync(absolutePath)) {
    return { absolutePath, exists: false, sha256: null, width: null, height: null, signature: null };
  }
  const bytes = fs.readFileSync(absolutePath);
  const pngMagic = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  let signature = "unknown";
  let width = null;
  let height = null;
  if (bytes.length >= 8 && bytes.subarray(0, 8).equals(pngMagic)) {
    signature = "png";
    if (bytes.length >= 24 && bytes.toString("ascii", 12, 16) === "IHDR") {
      width = bytes.readUInt32BE(16);
      height = bytes.readUInt32BE(20);
    }
  } else if (bytes.length >= 12 && bytes.toString("ascii", 0, 4) === "RIFF" && bytes.toString("ascii", 8, 12) === "WEBP") {
    signature = "webp";
  }
  return {
    absolutePath,
    exists: true,
    sha256: crypto.createHash("sha256").update(bytes).digest("hex"),
    width,
    height,
    signature,
  };
}

async function runStages(args, imageDir, kinds, structurePath) {
  const stages = [];
  const stop = (name) => ({ stages, stoppedAt: name });

  // 1. build（図解の指示文は既定で構造データから組み立てる）
  const buildArgv = ["--structure", structurePath, "--out-dir", imageDir, "--only", kinds.join(",")];
  if (kinds.includes("diagram") && !args.keepDiagramPrompt) buildArgv.push("--write-diagram-prompt");
  if (args.keepHookPrompt && kinds.some((kind) => HOOK_KINDS.includes(kind))) buildArgv.push("--keep-hook-prompt");
  const build = runSync("build-visual-prompts.js", buildArgv);
  stages.push({ name: "build", ...build });
  if (build.rc !== 0) return stop("build");

  // 2. no-emoji（kind ごとの prompt.txt）
  const files = kinds.map((kind) => {
    const file = path.join(imageDir, `${kind}.prompt.txt`);
    const result = runSync("check-no-emoji.js", ["--file", file]);
    return { kind, file, ...result };
  });
  const emojiRc = files.every((item) => item.rc === 0) ? 0 : 1;
  stages.push({ name: "no-emoji", rc: emojiRc, files });
  if (emojiRc !== 0) return stop("no-emoji");

  // 3. lint（サムネだけ）
  const thumbKinds = kinds.filter((kind) => THUMB_KINDS.includes(kind));
  if (thumbKinds.length === 0) {
    stages.push({ name: "lint", rc: 0, skipped: true, reason: "no-thumbnail-kind" });
  } else {
    const lint = runSync("lint-thumbnail-prompt.js", [
      "--image-dir", imageDir, "--structure", structurePath, "--only", thumbKinds.join(","),
    ]);
    stages.push({ name: "lint", ...lint });
    if (lint.rc !== 0) return stop("lint");
  }

  // 4. generate（図解にアイコンリストを毎回添付するため --require-reference-images を常に付ける）
  const genArgs = (only) => {
    const argv = ["--image-dir", imageDir, "--only", only, "--require-reference-images"];
    if (args.dryRun) argv.push("--dry-run");
    return argv;
  };
  if (args.parallel && kinds.length > 1) {
    const runs = await Promise.all(kinds.map(async (kind) => ({
      kind,
      ...(await runAsync("generate-images-codex.js", genArgs(kind))),
    })));
    const genRc = runs.every((run) => run.rc === 0) ? 0 : 1;
    stages.push({ name: "generate", rc: genRc, parallel: true, runs });
    if (genRc !== 0) return stop("generate");
  } else {
    const generate = runSync("generate-images-codex.js", genArgs(kinds.join(",")));
    stages.push({ name: "generate", parallel: false, ...generate });
    if (generate.rc !== 0) return stop("generate");
  }

  // 5. validate --strict（dry-run では画像が無いので回さない）
  if (args.dryRun) {
    stages.push({ name: "validate", rc: 0, skipped: true, reason: "dry-run" });
  } else {
    const validate = runSync("validate-visual-assets.js", [
      "--image-dir", imageDir, "--only", kinds.join(","), "--strict",
    ]);
    stages.push({ name: "validate", ...validate });
    if (validate.rc !== 0) return stop("validate");
  }
  return { stages, stoppedAt: null };
}

async function main() {
  const args = parseArgs(process.argv);
  if (!args.imageDir) usageError("--image-dir <dir> を指定してください");
  if (!args.out) usageError("--out <summary.json> を指定してください");

  const imageDir = path.resolve(args.imageDir);
  if (!fs.existsSync(imageDir) || !fs.statSync(imageDir).isDirectory()) {
    usageError(`画像ディレクトリが見つかりません: ${imageDir}`);
  }
  const structurePath = path.join(imageDir, "visual-structure.json");
  if (!fs.existsSync(structurePath)) {
    usageError(`構造データが見つかりません: ${structurePath}（設計役が先に書きます）`);
  }

  const kinds = args.only
    ? String(args.only).split(",").map((item) => item.trim()).filter(Boolean)
    : VISUAL_SPEC.standardKinds.slice();
  if (kinds.length === 0) usageError("--only が空です");
  const unknown = kinds.filter((kind) => !KNOWN_KINDS.includes(kind));
  if (unknown.length > 0) usageError(`未知の種別: ${unknown.join(", ")}（有効: ${KNOWN_KINDS.join(", ")}）`);
  if (new Set(kinds).size !== kinds.length) usageError(`--only に重複があります: ${kinds.join(",")}`);
  // build は x-hook を含まない回の --keep-hook-prompt を exit 2 で止める。束ねる側でも同じ所で止め、
  // 黙って捨てない（付けた本人は手で書いたプロンプトが使われると思っている）。
  if (args.keepHookPrompt && !kinds.some((kind) => HOOK_KINDS.includes(kind))) {
    usageError(`--keep-hook-prompt は ${HOOK_KINDS.join(",")} を含む回だけに付けます（--only: ${kinds.join(",")}）`);
  }

  const outPath = path.resolve(args.out);
  const startedAt = new Date().toISOString();
  const { stages, stoppedAt } = await runStages(args, imageDir, kinds, structurePath);
  const rc = stoppedAt === null ? 0 : 1;
  const summary = {
    version: 1,
    ok: rc === 0,
    rc,
    stoppedAt,
    dryRun: args.dryRun,
    parallel: args.parallel,
    keepDiagramPrompt: args.keepDiagramPrompt,
    keepHookPrompt: args.keepHookPrompt,
    imageDir,
    structurePath,
    kinds,
    startedAt,
    finishedAt: new Date().toISOString(),
    stages,
    images: kinds.map((kind) => imageFacts(kind, imageDir)),
  };
  try {
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, `${JSON.stringify(summary, null, 2)}\n`, "utf8");
  } catch (err) {
    console.error(JSON.stringify({ ok: false, error: `summary を書けません: ${err.message}` }));
    process.exit(2);
  }
  console.log(JSON.stringify({
    ok: summary.ok,
    rc,
    stoppedAt,
    summary: outPath,
    stages: stages.map((stage) => ({ name: stage.name, rc: stage.rc, skipped: Boolean(stage.skipped) })),
  }, null, 2));
  process.exit(rc);
}

module.exports = { imageFacts };

if (require.main === module) {
  main().catch((err) => {
    console.error(JSON.stringify({ ok: false, error: err && err.stack ? err.stack : String(err) }));
    process.exit(2);
  });
}
