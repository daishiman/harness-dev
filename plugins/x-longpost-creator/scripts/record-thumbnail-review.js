#!/usr/bin/env node
/**
 * record-thumbnail-review.js - 図解・サムネイルの目視確認を画像hashへ結びつける。
 *
 * 製品ごとの道具（lib/presentation-tools.js の表）で指定フォルダの同じ絶対パスを
 * 開いた後に実行する。kind ごとの全項目（図解6・サムネイル5・X投稿に貼る図解サムネイル6）がすべて PASS の場合だけ
 * {kind}.review.json を書く。
 * embed-visual-paths.js は現在のPNG hashとreceiptが一致しない限り公開しない。
 *
 * 名前は thumbnail のままだが、2026-12-16 から図解（diagram）も対象にした（図解も標準の
 * 3枚に入ったため）。1.9.0（2026-12-27）から X投稿に貼る図解サムネイル（x-hook）も対象にした
 * （標準の4枚目）。確認項目の正本は visual-spec.json の reviewChecks で、kind の
 * family（diagram / thumbnail / hook）ごとに違う。x-hook は配色（palette）がサムネイルと同じでも
 * 確認項目が違うので、palette ではなく family で引く:
 *   diagram    --white-background --monochrome --silhouette-people --no-forbidden-text --logical-structure
 *              --information-density（2026-12-16 の差し戻し「図解がシンプルすぎます」で足した6項目目）
 *   thumbnail  --no-people --no-info-product --text-readable-correct --high-contrast --impact
 *   hook       --no-people --no-info-product --text-readable-correct --high-contrast --question-gap
 *              --phone-readable（答えを画像に書かず問いの札がある・400px前後で見出しと札が読める）
 *
 * 使用例:
 *   node scripts/record-thumbnail-review.js --image-dir <dir> --kind diagram --host claude-code \
 *     --white-background PASS --monochrome PASS --silhouette-people PASS \
 *     --no-forbidden-text PASS --logical-structure PASS --information-density PASS
 *   node scripts/record-thumbnail-review.js --image-dir <dir> --kind x-hook --host claude-code \
 *     --no-people PASS --no-info-product PASS --text-readable-correct PASS \
 *     --high-contrast PASS --question-gap PASS --phone-readable PASS
 *
 * 終了コード: 0=receipt記録 / 1=確認NG / 2=引数・入出力エラー
 */

"use strict";

const crypto = require("crypto");
const childProcess = require("child_process");
const fs = require("fs");
const path = require("path");
const { PRESENTATION_TOOLS, presentationToolFor } = require("./lib/presentation-tools");
const VISUAL_SPEC = require("../skills/run-x-visual-generate/references/visual-spec.json");

const REVIEW_KINDS = VISUAL_SPEC.standardKinds;
// 全 kind の確認フラグ。解析は和集合で受け、kind に合わないフラグは unexpected として落とす。
const ALL_CHECK_ARGS = Object.assign({}, ...Object.values(VISUAL_SPEC.reviewChecks));

function checkArgsFor(kind) {
  return VISUAL_SPEC.reviewChecks[VISUAL_SPEC.kinds[kind].family];
}

function parseArgs(argv) {
  const args = { checks: {} };
  for (let i = 2; i < argv.length; i++) {
    const token = argv[i];
    if (token === "--image-dir") args.imageDir = argv[++i];
    else if (token === "--kind") args.kind = argv[++i];
    else if (token === "--host") args.host = argv[++i];
    else if (token === "--out") args.out = argv[++i];
    else if (ALL_CHECK_ARGS[token]) args.checks[ALL_CHECK_ARGS[token]] = argv[++i];
  }
  return args;
}

function sha256File(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

function validateStrict(imageDir, kind) {
  const validator = path.join(__dirname, "validate-visual-assets.js");
  const proc = childProcess.spawnSync(
    process.execPath,
    [validator, "--image-dir", imageDir, "--only", kind, "--strict"],
    { encoding: "utf8" }
  );
  let payload = null;
  try {
    payload = JSON.parse(proc.stdout || "null");
  } catch {
    return { ok: false, detail: proc.stderr || proc.stdout || "validator output is not JSON" };
  }
  const result = payload && Array.isArray(payload.results) ? payload.results[0] : null;
  if (proc.status !== 0 || payload.ok !== true || payload.strict !== true || !result || result.ok !== true) {
    return { ok: false, detail: payload };
  }
  return {
    ok: true,
    receipt: {
      strict: true,
      kind,
      actual: result.actual,
      expected: result.expected,
    },
  };
}

function main() {
  const args = parseArgs(process.argv);
  const tool = presentationToolFor(args.host);
  if (!args.imageDir || !REVIEW_KINDS.includes(args.kind) || !tool) {
    console.error(JSON.stringify({
      error: `--image-dir <dir>、--kind ${REVIEW_KINDS.join("|")}、--host ${Object.keys(PRESENTATION_TOOLS).join("|")} を指定してください`,
    }));
    process.exit(2);
  }

  const imageDir = path.resolve(args.imageDir);
  const imagePath = path.join(imageDir, `${args.kind}.png`);
  if (!fs.existsSync(imagePath)) {
    console.error(JSON.stringify({ error: `画像が見つかりません: ${imagePath}` }));
    process.exit(2);
  }

  const strictValidation = validateStrict(imageDir, args.kind);
  if (!strictValidation.ok) {
    console.log(JSON.stringify({
      ok: false,
      reason: "strict-visual-validation-failed",
      validation: strictValidation.detail,
    }, null, 2));
    process.exit(1);
  }

  const expectedKeys = Object.values(checkArgsFor(args.kind));
  const missing = expectedKeys.filter((key) => !(key in args.checks));
  const unexpected = Object.keys(args.checks).filter((key) => !expectedKeys.includes(key));
  const failed = Object.entries(args.checks)
    .filter(([key, value]) => expectedKeys.includes(key) && value !== "PASS")
    .map(([key, value]) => ({ key, value }));
  if (missing.length > 0 || unexpected.length > 0 || failed.length > 0) {
    console.log(JSON.stringify({ ok: false, kind: args.kind, missing, unexpected, failed }, null, 2));
    process.exit(1);
  }

  const receipt = {
    version: 1,
    kind: args.kind,
    ok: true,
    imagePath,
    imageSha256: sha256File(imagePath),
    presentation: { host: args.host, tool },
    validation: strictValidation.receipt,
    checks: args.checks,
  };
  const outPath = path.resolve(args.out || path.join(imageDir, `${args.kind}.review.json`));
  fs.writeFileSync(outPath, `${JSON.stringify(receipt, null, 2)}\n`, "utf8");
  console.log(JSON.stringify({ ok: true, receipt: outPath, review: receipt }, null, 2));
  process.exit(0);
}

main();
