#!/usr/bin/env node
/**
 * embed-visual-paths.js - 生成画像を投稿ファイルの図解・サムネイル欄へ差し込む（決定論的処理）
 *
 * assets/output-template.md は図解・Xサムネイル・noteサムネイル・X投稿に貼る図解サムネイルの
 * 4つのラベル行と、その直後の空行だけを持つ。本スクリプトはその空行へ画像への
 * 参照を書き込む。ラベル行は**行全体の完全一致**で探すため、`# Next Action` 配下の
 * `- [ ] 図解` を誤って書き換えることはない。
 *
 * 冪等である。既に参照が入っている欄は置き換えるので、再生成後に何度実行してもよい。
 *
 * X投稿に貼る図解サムネイルの欄は 1.9.0（2026-12-27）で足した。それより前に作った投稿には
 * この欄が無いので、x-hook を差し込む回に限り、noteサムネイルの欄（ラベル行と、あれば
 * 埋め込み行）の後ろへ空行＋ラベル行＋埋め込みを足す（action は "slot-added"）。
 * noteサムネイルの欄も無い投稿は今まで通り slot-missing で止める。
 *
 * 差し込む前に、各画像（図解・サムネ2種とも）に validate-visual-assets.js --strict の合格と、
 * record-thumbnail-review.js が書いた {kind}.review.json（現在の画像 hash と一致し、
 * visual-spec.json の reviewChecks の kind ごとの全項目（図解6・サムネイル5・X投稿に貼る図解サムネイル6）がすべて PASS）を要求する。1件でも欠ければ何も書かない。
 *
 * 記法は既定で Obsidian の埋め込み。--attachment-dir を指定すると、実運用投稿と
 * 同じく投稿 basename を含む一意名で画像を指定添付先へ公開し、その basename を
 * `![[...]]` で参照する。vault 外では --markdown で絶対パスの Markdown 記法にする。
 *
 * --attachment-dir の値が空（未設定の環境変数を展開した場合など）なら、deliver-visual-assets.js と
 * 同じ lib/xlp-paths.js の順（XLP_ATTACHMENT_DIR → output-config.json の paths.obsidianAttachmentDir を
 * XLP_VAULT_ROOT で解く）で添付先を決める。決まらなければ終了コード 2 で止め、投稿を変えない。
 * 空の値を「指定なし」と読んで固定名の埋め込みへ落とすと、添付先に画像が置かれないまま
 * rc=0 で終わるため（output-config.json の「どちらも未解決なら最終差し込みは行わない」）。
 * --attachment-dir を付けない呼び方（deliver-visual-assets.js が投稿の写しで前検査だけを借りる回）は変えない。
 *
 * 使用例:
 *   node scripts/embed-visual-paths.js --file /path/to/post.md --image-dir /path/to/work --attachment-dir /vault/02_Configs/Extra
 *   node scripts/embed-visual-paths.js --file /path/to/post.md --image-dir /path/to/images --markdown
 *
 * 終了コード: 0 = 差し込み完了 / 1 = 欄または画像が見つからない / 2 = 引数・入出力エラー
 */

const fs = require("fs");
const childProcess = require("child_process");
const crypto = require("crypto");
const path = require("path");
const { presentationToolFor } = require("./lib/presentation-tools");
const xlpPaths = require("./lib/xlp-paths");
const VISUAL_SPEC = require("../skills/run-x-visual-generate/references/visual-spec.json");

// 目視確認の項目は kind の family ごとに visual-spec.json の reviewChecks が正本。
// 2026-12-16 から図解も標準に入り、1.9.0（2026-12-27）で X投稿に貼る図解サムネイルを足して4枚になった。
// 4枚すべてに strict 検証と receipt を要求する。x-hook は配色がサムネイルと同じ（palette）でも
// 目視の項目が違うので、palette でなく family で引く（record-thumbnail-review.js と同じ引き方）。
function expectedReviewKeys(kind) {
  const familyName = VISUAL_SPEC.kinds[kind].family;
  return Object.values(VISUAL_SPEC.reviewChecks[familyName]).sort();
}

// ラベル行と画像種別の対応。寸法は visual-spec.json から組む（寸法をここに書かない）。
// 組んだ文字列は assets/output-template.md のラベル行と一字一句一致させる。spec の比率や
// 寸法を変えたらテンプレートのラベルも変える。ずれた欄は slot-missing で止まる。
// insertAfter は「欄が無い投稿ではこの欄の後ろへ足す」の印。1.9.0 より前の投稿に無い x-hook だけが持つ。
const NOTE_DELIVERY = VISUAL_SPEC.kinds["note-thumb"].delivery;
const SLOTS = [
  { label: "図解", kind: "diagram", alt: "図解" },
  { label: `Xサムネイル（${VISUAL_SPEC.kinds["x-thumb"].ratio.label}）`, kind: "x-thumb", alt: "Xサムネイル" },
  { label: `noteサムネイル（${NOTE_DELIVERY.width}×${NOTE_DELIVERY.height}px）`, kind: "note-thumb", alt: "noteサムネイル" },
  {
    label: `X投稿に貼る図解サムネイル（${VISUAL_SPEC.kinds["x-hook"].ratio.label}）`,
    kind: "x-hook",
    alt: "X投稿に貼る図解サムネイル",
    insertAfter: "note-thumb",
  },
];

// 欄が無い投稿で、足す位置の手前になる欄（insertAfter）のラベル行を返す。無ければ null。
function anchorSlotOf(slot) {
  if (!slot.insertAfter) return null;
  return SLOTS.find((item) => item.kind === slot.insertAfter) || null;
}

// insertAfter の欄の後ろへ「空行＋ラベル行＋埋め込み」を足し、足したラベル行の位置を返す。
// 手前の欄のラベル行の次が埋め込みか空行ならその1行は手前の欄のものとして飛ばす。
// 足した埋め込みの次が空行でなければ空行を1つ足し、次の見出しとくっつけない。
function addSlotAfterAnchor(lines, slot, embed) {
  const anchor = anchorSlotOf(slot);
  const anchorIdx = lines.findIndex((line) => line === anchor.label);
  let pos = anchorIdx + 1;
  if (pos < lines.length && (EMBED_RE.test(lines[pos].trim()) || lines[pos].trim() === "")) pos += 1;
  const block = ["", slot.label, embed];
  const after = pos < lines.length ? lines[pos] : null;
  if (after === null || after.trim() !== "") block.push("");
  lines.splice(pos, 0, ...block);
  return pos + 1;
}

// 既存の差し込みを判定する。Obsidian 記法と Markdown 記法の両方を拾う。
const EMBED_RE = /^(!\[\[.*\]\]|!\[.*\]\(.*\))$/;

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--file") args.file = argv[++i];
    else if (argv[i] === "--image-dir") args.imageDir = argv[++i];
    else if (argv[i] === "--attachment-dir") {
      args.attachmentDirGiven = true;
      args.attachmentDir = argv[++i];
    }
    else if (argv[i] === "--only") args.only = argv[++i];
    else if (argv[i] === "--markdown") args.markdown = true;
  }
  return args;
}

function sha256File(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

function strictVisualProblem(imageDir, artifact) {
  if (!fs.existsSync(artifact.source)) return null;
  const validator = path.join(__dirname, "validate-visual-assets.js");
  const proc = childProcess.spawnSync(
    process.execPath,
    [validator, "--image-dir", imageDir, "--only", artifact.slot.kind, "--strict"],
    { encoding: "utf8" }
  );
  let payload = null;
  try {
    payload = JSON.parse(proc.stdout || "null");
  } catch {
    payload = { detail: proc.stderr || proc.stdout || "validator output is not JSON" };
  }
  if (proc.status === 0 && payload && payload.ok === true && payload.strict === true) return null;
  return {
    kind: artifact.slot.kind,
    reason: "strict-visual-validation-failed",
    detail: payload,
  };
}

function reviewProblem(imageDir, artifact) {
  if (!fs.existsSync(artifact.source)) return null;
  const receiptPath = path.join(imageDir, `${artifact.slot.kind}.review.json`);
  if (!fs.existsSync(receiptPath)) {
    return {
      kind: artifact.slot.kind,
      reason: "review-receipt-missing",
      detail: `${receiptPath} がありません。画像をホストの表示ツール（lib/presentation-tools.js）で開いて kind ごとの目視項目を確認してください`,
    };
  }
  let receipt;
  try {
    receipt = JSON.parse(fs.readFileSync(receiptPath, "utf8"));
  } catch (err) {
    return { kind: artifact.slot.kind, reason: "review-receipt-invalid", detail: err.message };
  }
  const checks = receipt.checks || {};
  const expectedKeys = expectedReviewKeys(artifact.slot.kind);
  const actualKeys = Object.keys(checks).sort();
  const presentation = receipt.presentation || {};
  const validation = receipt.validation || {};
  const expectedTool = presentationToolFor(presentation.host);
  const validPresentation = expectedTool !== null && presentation.tool === expectedTool;
  if (
    receipt.ok !== true ||
    receipt.kind !== artifact.slot.kind ||
    !validPresentation ||
    validation.strict !== true ||
    validation.kind !== artifact.slot.kind ||
    validation.actual !== validation.expected ||
    actualKeys.join(",") !== expectedKeys.join(",") ||
    Object.values(checks).some((value) => value !== "PASS")
  ) {
    return {
      kind: artifact.slot.kind,
      reason: "review-receipt-not-passed",
      detail: `${receiptPath} の目視項目がすべてPASSではありません`,
    };
  }
  if (receipt.imagePath !== path.resolve(artifact.source) || receipt.imageSha256 !== sha256File(artifact.source)) {
    return {
      kind: artifact.slot.kind,
      reason: "review-image-hash-mismatch",
      detail: `${artifact.source} は目視確認後に変更されています`,
    };
  }
  return null;
}

function buildEmbed(slot, pngPath, useMarkdown) {
  return useMarkdown
    ? `![${slot.alt}](${pngPath})`
    : `![[${path.basename(pngPath)}]]`;
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.file || !args.imageDir) {
    console.error(JSON.stringify({ error: "--file <path> と --image-dir <dir> を指定してください" }));
    process.exit(2);
  }
  if (!fs.existsSync(args.file)) {
    console.error(JSON.stringify({ error: `投稿ファイルが見つかりません: ${args.file}` }));
    process.exit(2);
  }
  args.file = path.resolve(args.file);
  args.imageDir = path.resolve(args.imageDir);
  const requestedKinds = args.only
    ? String(args.only).split(",").map((item) => item.trim()).filter(Boolean)
    : SLOTS.map((slot) => slot.kind);
  const unknownKinds = requestedKinds.filter((kind) => !SLOTS.some((slot) => slot.kind === kind));
  if (unknownKinds.length > 0) {
    console.error(JSON.stringify({ error: `未知の種別: ${unknownKinds.join(", ")}` }));
    process.exit(2);
  }
  if (args.attachmentDirGiven) {
    const explicit = typeof args.attachmentDir === "string" && args.attachmentDir.trim() !== ""
      ? args.attachmentDir.trim()
      : null;
    try {
      args.attachmentDir = xlpPaths.tryAttachmentDir(explicit);
    } catch (err) {
      console.error(JSON.stringify({ error: `添付先を決められません: ${err.message}` }));
      process.exit(2);
    }
    if (!args.attachmentDir) {
      console.error(JSON.stringify({
        error: "添付先を決められません。--attachment-dir に値を渡すか、XLP_ATTACHMENT_DIR か XLP_VAULT_ROOT を設定してください（固定名の埋め込みでは代用しない）",
      }));
      process.exit(2);
    }
    if (!fs.existsSync(args.attachmentDir) || !fs.statSync(args.attachmentDir).isDirectory()) {
      console.error(JSON.stringify({ error: `添付ディレクトリが見つかりません: ${args.attachmentDir}` }));
      process.exit(2);
    }
  }

  let lines;
  try {
    lines = fs.readFileSync(args.file, "utf8").split("\n");
  } catch (err) {
    console.error(JSON.stringify({ error: `読み込めません: ${err.message}` }));
    process.exit(2);
  }

  const embedded = [];
  const problems = [];
  const postStem = path.basename(args.file, path.extname(args.file));
  const artifacts = SLOTS.filter((slot) => requestedKinds.includes(slot.kind)).map((slot) => {
    const source = path.join(args.imageDir, `${slot.kind}.png`);
    const published = args.attachmentDir
      ? path.join(args.attachmentDir, `${postStem}-${slot.kind}.png`)
      : source;
    return { slot, source, published };
  });

  // 前半は read-only preflight。全 slot と全 image を先に確かめ、
  // 1件でも問題があれば元ファイルの bytes を変えない。
  for (const artifact of artifacts) {
    const { slot, source } = artifact;
    if (!fs.existsSync(source)) {
      problems.push({ kind: slot.kind, reason: "image-missing", detail: `${source} がありません` });
    }

    const review = reviewProblem(args.imageDir, artifact);
    if (review) problems.push(review);
    const strictVisual = strictVisualProblem(args.imageDir, artifact);
    if (strictVisual) problems.push(strictVisual);

    const idx = lines.findIndex((line) => line === slot.label);
    const anchor = anchorSlotOf(slot);
    const canAdd = idx === -1 && anchor !== null && lines.some((line) => line === anchor.label);
    if (idx === -1 && !canAdd) {
      problems.push({ kind: slot.kind, reason: "slot-missing", detail: `ラベル行「${slot.label}」が投稿ファイルにありません` });
    }
  }

  if (problems.length > 0) {
    console.log(JSON.stringify({ ok: false, embedded, artifacts: [], problems }, null, 2));
    process.exit(1);
  }

  // 実運用の Obsidian 添付先を指定した場合だけ、固定名の作業画像を投稿固有名へ公開する。
  // 各ファイルは同一ディレクトリの一時ファイルへ書いてから rename し、中途半端な bytes を見せない。
  if (args.attachmentDir) {
    const staged = [];
    try {
      for (let index = 0; index < artifacts.length; index++) {
        const artifact = artifacts[index];
        const temporary = path.join(
          args.attachmentDir,
          `.${path.basename(artifact.published)}.${process.pid}.${index}.tmp`
        );
        fs.copyFileSync(artifact.source, temporary);
        staged.push({ temporary, published: artifact.published });
      }
      for (const item of staged) fs.renameSync(item.temporary, item.published);
    } catch (err) {
      for (const item of staged) {
        try { fs.rmSync(item.temporary, { force: true }); } catch { /* noop */ }
      }
      console.error(JSON.stringify({ error: `画像を添付先へ配置できません: ${err.message}` }));
      process.exit(2);
    }
  }

  // preflight PASS 後にのみメモリ上で全差し込みを完成させ、最後に1回だけ書く。
  for (const artifact of artifacts) {
    const { slot, published: pngPath } = artifact;
    const idx = lines.findIndex((line) => line === slot.label);

    const embed = buildEmbed(slot, pngPath, Boolean(args.markdown));
    if (idx === -1) {
      // 1.9.0 より前の投稿で欄が無い（preflight で insertAfter の欄があることは確かめ済み）。
      const labelAt = addSlotAfterAnchor(lines, slot, embed);
      embedded.push({ kind: slot.kind, action: "slot-added", line: labelAt + 2, embed });
      continue;
    }
    const next = idx + 1;

    if (next < lines.length && EMBED_RE.test(lines[next].trim())) {
      // 既に差し込み済み。冪等になるよう置き換える。
      const before = lines[next];
      lines[next] = embed;
      embedded.push({ kind: slot.kind, action: before === embed ? "unchanged" : "replaced", line: next + 1, embed });
    } else {
      // ラベル直後へ挿入する。テンプレートは直後に空行を持つので、その1行を使う。
      if (next < lines.length && lines[next].trim() === "") {
        lines[next] = embed;
      } else {
        lines.splice(next, 0, embed);
      }
      embedded.push({ kind: slot.kind, action: "inserted", line: next + 1, embed });
    }
  }

  try {
    fs.writeFileSync(args.file, lines.join("\n"), "utf8");
  } catch (err) {
    console.error(JSON.stringify({ error: `書き込めません: ${err.message}` }));
    process.exit(2);
  }

  console.log(JSON.stringify({
    ok: true,
    embedded,
    artifacts: artifacts.map(({ slot, source, published }) => ({
      kind: slot.kind,
      source,
      path: published,
    })),
    problems,
  }, null, 2));
  process.exit(0);
}

main();
