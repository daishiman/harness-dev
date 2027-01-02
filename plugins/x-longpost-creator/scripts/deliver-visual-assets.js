#!/usr/bin/env node
/**
 * deliver-visual-assets.js - 目視の記録まで済んだ画像を、上書きせずに投稿の欄へ納品する（作り直した画像の差し替えも）
 *
 * embed-visual-paths.js との違い:
 *   embed-visual-paths.js は冪等で、置く名前が <投稿名>-<kind>.png 固定、既に差し込んだ欄は置き換える。
 *   本スクリプトは上書きしない。名前は毎回 <投稿名>-<13桁>.webp（cwebp が無ければ .png）で、
 *   埋め込み済みの欄を替えるのは --replace を付けた回だけ。前の画像は <置き場>/旧/ へ移す（消さない）。
 *   前検査は作り直さず、embed-visual-paths.js を投稿の写しに回して借りる（目視の記録・strict 検証・ラベル行）。
 *
 * 使い方:
 *   node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/deliver-visual-assets.js" \
 *     --image-dir <dir> --post <投稿ファイルの絶対パス> --out <まとめ.json> \
 *     [--only diagram,x-thumb,note-thumb,x-hook] [--replace] [--dry-run] \
 *     [--visual-dir <dir>] [--extra-dir <dir>] [--quality 80] [--cwebp <path>] [--stamp <13桁>]
 *   例（作り直した図解だけを差し替える）:
 *     ... --image-dir "${XLP_IMAGE_DIR}" --post <投稿> --only diagram --replace --out "${XLP_IMAGE_DIR}/deliver-replace.json"
 *
 * 置き場（実パスは持たない。lib/xlp-paths.js で解く）:
 *   置く先  : --visual-dir → <出力先>/_visual（出力先は XLP_OUTPUT_DIR → XLP_VAULT_ROOT/05_Project/X）。決まらなければ rc=2
 *   添付先  : --extra-dir → XLP_ATTACHMENT_DIR → XLP_VAULT_ROOT/02_Configs/Extra。読むだけ（名前の重なりと、前の画像の在りか）。
 *             決まらなければ rc=2（output-config.json の「どちらも未解決なら画像の最終差し込みは行わない」に合わせる）
 *
 * 流れ（どこかで止まったら、その先はしない）:
 *   1. <image-dir>/<kind>.png の先頭8バイトを PNG 署名で確かめ、一時英字パス（os.tmpdir()）へ写して sha256 を控える
 *   2. embed-visual-paths.js を投稿の写し（一時英字パス）に --attachment-dir なしで回す（前検査だけを借りる。写しは捨てる）
 *   2b. 目視の記録 <kind>.review.json の ok・kind・imagePath・imageSha256 を、今の画像と 1 で写した画像の両方に照らす
 *       （変換するのは 1 の写しなので、目視した画像と同じバイトであることをここで結ぶ）
 *   3. 本物の投稿でラベル行（行全体の完全一致）をちょうど1回見つける。
 *      --replace なし: 次の行が既に埋め込みなら止める（上書きしない）
 *      --replace あり: 次の行が埋め込みのときだけ差し替える。埋め込みの無い欄は止める
 *      X投稿に貼る図解サムネイル（x-hook）の欄は 1.9.0（2026-12-27）で足したので、それより前の投稿には無い。
 *      その投稿では --replace なしの回に限り、noteサムネイルの埋め込み行（無ければラベル行の次の空行）の後ろへ
 *      空行＋欄名＋埋め込みを足す（action "add-slot"）。--replace ありの回は差し替える物が無いので止める。
 *      noteサムネイルのラベル行もちょうど1回でなければ止める
 *   3b. --replace のとき、前の埋め込みの名前を置く先と添付先で探す。置く先にあれば <置く先>/旧/ へ移す予定にする
 *       （旧/ に同じ名前があれば止める）。添付先にあれば動かさない。どちらにも無ければ埋め込みの行だけ差し替える
 *   4. 名前は <投稿ファイル名から .md を除いたもの（NFC）>-<13桁><拡張子>。13桁は --stamp か Date.now() に、
 *      選んだ kind の並び順（diagram・x-thumb・note-thumb・x-hook の順）で 0,1,2,3 を足す。置く先・添付先に同じ名前があれば止める
 *   5. 一時英字パスで cwebp -q <quality> を回し、RIFF....WEBP の署名を確かめる。cwebp が無ければ png のまま置く
 *   6. 置く先へ COPYFILE_EXCL で置く（途中で失敗したら今回置いた分を消す）
 *   7. 書く直前に投稿の sha256 を読み直し、3 と違えば置いた画像を消して止める。同じフォルダの .tmp に書いて rename
 *   7b. --replace のとき、前の画像を 旧/ へ移す（link → unlink。上書きしない）。失敗したら移した分・投稿・置いた画像を戻す
 *   8. 画像の存在・サイズ・署名、投稿の各ラベルの次の行、移した画像の在りかを読み直して測る
 *   --dry-run は 1〜5（--replace なら 3b も）まで回し、置く予定だけをまとめに書く（画像も投稿も変えない）
 *
 * 日本語パス: 投稿・前の画像の名前は NFC/NFD のどちらで渡されても、node の fs でフォルダの中身と NFC で照らして探す。
 *   cwebp は日本語パスで失敗することがあるので、入力も出力も一時英字パスに置いて回す。
 *
 * 終了コード: 0 = 置いて読み直しも一致（--dry-run は 5 まで通った）
 *             1 = 前検査・目視の記録・署名・欄・名前の重なり・旧/ の名前の重なりで止めた（何も変えていない）
 *             2 = 引数・置き場の誤り・変換や書き込みや 旧/ への移動の失敗・置いた後の読み直しが合わない
 * 標準出力: {"ok","rc","out"} の1行だけ。中身は --out のまとめ JSON を読む（.md は不可）
 */

"use strict";

const childProcess = require("child_process");
const crypto = require("crypto");
const fs = require("fs");
const os = require("os");
const path = require("path");
const xlpPaths = require("./lib/xlp-paths");
const VISUAL_SPEC = require("../skills/run-x-visual-generate/references/visual-spec.json");

// ラベル行は embed-visual-paths.js の SLOTS と同じ式で visual-spec.json から組む（寸法をここに書かない）。
// ずれても前検査（embed-visual-paths.js の slot-missing）か 3 のラベル行の数で止まる。
// insertAfter は「欄が無い投稿ではこの欄の後ろへ足す」の印（embed-visual-paths.js と同じ。x-hook だけが持つ）。
const NOTE_DELIVERY = VISUAL_SPEC.kinds["note-thumb"].delivery;
const SLOTS = [
  { kind: "diagram", label: "図解" },
  { kind: "x-thumb", label: `Xサムネイル（${VISUAL_SPEC.kinds["x-thumb"].ratio.label}）` },
  { kind: "note-thumb", label: `noteサムネイル（${NOTE_DELIVERY.width}×${NOTE_DELIVERY.height}px）` },
  { kind: "x-hook", label: `X投稿に貼る図解サムネイル（${VISUAL_SPEC.kinds["x-hook"].ratio.label}）`, insertAfter: "note-thumb" },
];
const KINDS = SLOTS.map((slot) => slot.kind);
const LABELS = Object.fromEntries(SLOTS.map((slot) => [slot.kind, slot.label]));
const INSERT_AFTER = Object.fromEntries(SLOTS.filter((slot) => slot.insertAfter).map((slot) => [slot.kind, slot.insertAfter]));

const EMBED_SCRIPT = path.join(__dirname, "embed-visual-paths.js");
const EMBED_RE = /^(!\[\[.*\]\]|!\[.*\]\(.*\))$/;
const OLD_SUBDIR = "旧";
const PNG_SIG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const TAIL_CHARS = 4000;
const MAX_BUFFER = 64 * 1024 * 1024;

const USAGE =
  "usage: node deliver-visual-assets.js --image-dir <dir> --post <post.md> --out <summary.json> " +
  "[--only kinds] [--replace] [--dry-run] [--visual-dir <dir>] [--extra-dir <dir>] [--quality 80] [--cwebp <path>] [--stamp <13桁>]";

const nfc = (s) => String(s).normalize("NFC");
const sha256File = (p) => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const tail = (s) => (s ? String(s).slice(-TAIL_CHARS) : "");
const parseJson = (s) => {
  try {
    return JSON.parse(s);
  } catch (_) {
    return null;
  }
};
const nowIso = () => new Date().toISOString();

// ---------- 引数 ----------

function parseArgs(tokens) {
  const o = {
    out: null, imageDir: null, post: null, only: null, quality: "80", visualDir: null, extraDir: null,
    cwebp: null, stamp: null, dryRun: false, replace: false, help: false, bad: [],
  };
  const needsValue = {
    "--out": "out", "--image-dir": "imageDir", "--post": "post", "--only": "only", "--quality": "quality",
    "--visual-dir": "visualDir", "--extra-dir": "extraDir", "--cwebp": "cwebp", "--stamp": "stamp",
  };
  for (let i = 0; i < tokens.length; i++) {
    const t = tokens[i];
    if (t === "-h" || t === "--help") o.help = true;
    else if (t === "--dry-run") o.dryRun = true;
    else if (t === "--replace") o.replace = true;
    else if (needsValue[t] && tokens[i + 1] !== undefined && !tokens[i + 1].startsWith("--")) o[needsValue[t]] = tokens[++i];
    else o.bad.push(t);
  }
  return o;
}

// ---------- ファイル ----------

function signatureOf(p) {
  let fd;
  try {
    fd = fs.openSync(p, "r");
    const b = Buffer.alloc(12);
    const n = fs.readSync(fd, b, 0, 12, 0);
    if (n >= 8 && b.subarray(0, 8).equals(PNG_SIG)) return "png";
    if (n >= 12 && b.toString("latin1", 0, 4) === "RIFF" && b.toString("latin1", 8, 12) === "WEBP") return "webp";
    return "unknown";
  } catch (_) {
    return "unreadable";
  } finally {
    if (fd !== undefined) fs.closeSync(fd);
  }
}

function isFile(p) {
  try {
    return fs.statSync(p).isFile();
  } catch (_) {
    return false;
  }
}

/**
 * dir の中で name のファイルを探し、フォルダに保存されている形の名前でパスを返す（無ければ null）。
 * フォルダの中身を NFC で照らすので、NFC/NFD のどちらで保存されていても、どちらで渡されても拾う。
 * 保存されている形を返すのは、書き戻し（rename）や移動で名前の正規化を変えないため。
 */
function findEntry(dir, name) {
  if (!dir || !name) return null;
  let names = null;
  try {
    names = fs.readdirSync(dir);
  } catch (_) { /* フォルダが無ければ下の直の確認だけ */ }
  const want = nfc(name);
  const hit = names ? names.find((n) => nfc(n) === want && isFile(path.join(dir, n))) : undefined;
  if (hit !== undefined) return path.join(dir, hit);
  const direct = path.join(dir, name);
  return isFile(direct) ? direct : null;
}

/** 渡されたパスのファイルを、NFC/NFD のどちらで渡されても、保存されている形の名前で探す（無ければ null） */
function locateFile(p) {
  const abs = path.resolve(p);
  const base = path.basename(abs);
  for (const dir of [path.dirname(abs), nfc(path.dirname(abs)), path.dirname(abs).normalize("NFD")]) {
    const hit = findEntry(dir, base);
    if (hit) return hit;
  }
  return null;
}

/** 上書きしない移動（link → unlink。link が使えなければ COPYFILE_EXCL → unlink） */
function moveNoOverwrite(src, dst) {
  try {
    fs.linkSync(src, dst);
  } catch (e) {
    if (e.code === "EEXIST") throw e;
    fs.copyFileSync(src, dst, fs.constants.COPYFILE_EXCL);
  }
  try {
    fs.unlinkSync(src);
  } catch (e) {
    try { fs.unlinkSync(dst); } catch (_) { /* 残れば読み直しで出る */ }
    throw e;
  }
}

function findCwebp(explicit, env = process.env) {
  if (explicit) {
    try {
      fs.accessSync(explicit, fs.constants.X_OK);
      return { path: path.resolve(explicit), source: "--cwebp" };
    } catch (_) {
      return { error: `--cwebp に実行できるファイルが無い: ${explicit}` };
    }
  }
  for (const d of (env.PATH || "").split(path.delimiter)) {
    if (!d) continue;
    const p = path.join(d, "cwebp");
    try {
      fs.accessSync(p, fs.constants.X_OK);
      if (isFile(p)) return { path: p, source: "PATH" };
    } catch (_) { /* 次へ */ }
  }
  return null;
}

// ---------- 投稿の行 ----------

function splitLines(text) {
  const eol = text.includes("\r\n") ? "\r\n" : "\n";
  return { eol, lines: text.split(/\r?\n/) };
}

function labelIndexes(lines, label) {
  const idx = [];
  lines.forEach((l, i) => {
    if (l === label) idx.push(i);
  });
  return idx;
}

function planSlot(lines, kind, replace) {
  const label = LABELS[kind];
  const idx = labelIndexes(lines, label);
  if (idx.length === 0 && INSERT_AFTER[kind]) {
    // 1.9.0 より前の投稿で欄が無い。手前の欄（insertAfter）のラベル行がちょうど1回なら、その後ろへ欄ごと足す
    const anchorLabel = LABELS[INSERT_AFTER[kind]];
    const anchorIdx = labelIndexes(lines, anchorLabel);
    if (anchorIdx.length !== 1) return { kind, label, problem: `ラベル行「${label}」が無く、足す位置の「${anchorLabel}」も ${anchorIdx.length} 回ある（ちょうど1回のときだけ欄を足す）` };
    if (replace) return { kind, label, problem: `--replace: ラベル行「${label}」が投稿に無い（差し替える物が無い。欄を足して置くなら --replace を外す）` };
    return { kind, label, line: anchorIdx[0] + 1, action: "add-slot", anchorLabel };
  }
  if (idx.length !== 1) return { kind, label, problem: `ラベル行「${label}」が ${idx.length} 回ある（ちょうど1回のときだけ差し込む）` };
  const li = idx[0];
  const next = lines[li + 1];
  const hasEmbed = next !== undefined && EMBED_RE.test(next.trim());
  // 判定は1行ずつに置く（試験で1行を外したときに止まらなくなることを測るため）
  if (replace && !hasEmbed) return { kind, label, problem: `--replace: ラベル行「${label}」の次の行に埋め込みが無い（差し替える物が無い。新しく置くなら --replace を外す）` };
  if (replace) return { kind, label, line: li + 1, action: "swap", oldEmbed: next.trim() };
  if (hasEmbed) return { kind, label, problem: `ラベル行「${label}」の次の行が既に埋め込み（${next.trim()}）。上書きしない（作り直した画像に替えるなら --replace）` };
  const after = lines[li + 2];
  const action = next !== undefined && next.trim() === "" && (after === undefined || after.trim() === "") ? "replace-blank" : "insert";
  return { kind, label, line: li + 1, action };
}

/**
 * 欄が無い投稿へ「空行＋欄名＋埋め込み」を足す（lines を直接変える）。手前の欄のラベル行の次が
 * 埋め込みか空行ならその1行は手前の欄のものとして飛ばし、足した埋め込みの次が空行でなければ空行を1つ足す。
 * embed-visual-paths.js の addSlotAfterAnchor と同じ置き方（足した後の形は雛形の欄と同じになる）。
 */
function addSlotLines(lines, anchorLabel, label, embed) {
  const anchorIdx = labelIndexes(lines, anchorLabel)[0];
  let pos = anchorIdx + 1;
  if (pos < lines.length && (EMBED_RE.test(lines[pos].trim()) || lines[pos].trim() === "")) pos += 1;
  const block = ["", label, embed];
  if (pos >= lines.length || lines[pos].trim() !== "") block.push("");
  lines.splice(pos, 0, ...block);
  return pos + 1;
}

/** 埋め込みの行から、指している画像のファイル名を取る（![[名前|幅]]・![[名前#…]]・![代替](パス)） */
function embedTarget(line) {
  let m = /^!\[\[(.*)\]\]$/.exec(line);
  let target = null;
  if (m) target = m[1].split("|")[0].split("#")[0].trim();
  else if ((m = /^!\[.*\]\((.*)\)$/.exec(line))) {
    target = m[1].trim().replace(/^<(.*)>$/, "$1");
    try {
      target = decodeURI(target);
    } catch (_) { /* そのまま */ }
  }
  if (!target) return { target: null, name: null };
  return { target, name: path.basename(target) };
}

/** 前の画像の在りかと、どうするか（--replace のとき）。旧/ に同じ名前があれば problem */
function planOld(oldEmbed, visualDir, extraDir) {
  const { target, name } = embedTarget(oldEmbed);
  const old = { embed: oldEmbed, target, name, location: null, path: null, also_in: [], action: "not-found", moved_to: null, moved: false };
  if (!name) {
    old.note = "埋め込みからファイル名を読めない（埋め込みの行だけ差し替える）";
    return { old };
  }
  const inVisual = findEntry(visualDir, name);
  const inExtra = findEntry(extraDir, name);
  if (inVisual) {
    const oldDir = path.join(visualDir, OLD_SUBDIR);
    Object.assign(old, { location: "visual-dir", path: inVisual, action: "move-to-old-dir", moved_to: path.join(oldDir, path.basename(inVisual)) });
    if (inExtra) old.also_in.push({ location: "extra-dir", path: inExtra, note: "読み取り専用なので動かさない" });
    old.sha256 = sha256File(inVisual);
    old.signature = signatureOf(inVisual);
    if (findEntry(oldDir, name)) return { old, problem: `${name} が既に ${oldDir} にある（上書きしない。旧/ の同じ名前を片付けてから回す）` };
  } else if (inExtra) {
    Object.assign(old, { location: "extra-dir", path: inExtra, action: "keep-readonly", note: "添付先は読み取り専用なので動かさない" });
  } else {
    old.note = `置く先・添付先のどちらにも ${name} が無い（動かさず、埋め込みの行だけ差し替える）`;
  }
  return { old };
}

/**
 * 目視の記録が今の画像と、変換に使う写しの両方を指しているかを測る。
 * 項目の中身（kind ごとの PASS）は前検査の embed-visual-paths.js が見る。ここは画像との結び付きだけを見る。
 */
function receiptCheck(imageDir, kind, copiedSha256) {
  const png = path.join(imageDir, `${kind}.png`);
  const rp = path.join(imageDir, `${kind}.review.json`);
  const r = { kind, receipt: rp, ok: false };
  let text = "";
  try {
    text = fs.readFileSync(rp, "utf8");
  } catch (_) {
    r.reason = "目視の記録が無い";
    return r;
  }
  const j = parseJson(text);
  if (!j) {
    r.reason = "目視の記録を JSON として読めない";
    return r;
  }
  r.image_sha256 = isFile(png) ? sha256File(png) : null;
  r.copied_sha256 = copiedSha256 || null;
  r.receipt_image_sha256 = j.imageSha256 || null;
  r.receipt_image_path = j.imagePath || null;
  if (j.ok !== true) r.reason = "目視の記録の ok が true でない";
  else if (j.kind !== kind) r.reason = `目視の記録の kind が ${j.kind}`;
  else if (j.imagePath !== path.resolve(png)) r.reason = "目視の記録の imagePath が今の画像と違う";
  else if (j.imageSha256 !== r.image_sha256) r.reason = "目視の記録の後に画像が変わった（sha256 が合わない）";
  else if (j.imageSha256 !== r.copied_sha256) r.reason = "変換に使う写しが目視した画像と違う（写した後に画像が変わった）";
  else r.ok = true;
  return r;
}

function runChild(script, args) {
  const r = childProcess.spawnSync(process.execPath, [script, ...args], { encoding: "utf8", maxBuffer: MAX_BUFFER, env: process.env });
  const rc = r.error || r.signal ? 2 : r.status;
  return { rc, status: r.status, signal: r.signal || null, error: r.error ? r.error.message : null, stdout: r.stdout || "", stderr: r.stderr || "" };
}

// ---------- 本体 ----------

function dryRunDone(summary, replace) {
  summary.rc = 0;
  summary.stoppedAt = null;
  summary.note_dry_run = replace
    ? "画像も投稿も変えていない。items の new が置く予定、old の action・moved_to が前の画像の扱いの予定"
    : "画像も投稿も変えていない。items の name・dest・embed・action が置く予定";
}

function deliver(summary, o, env = process.env) {
  const problems = [];
  summary.problems = problems;
  summary.dryRun = o.dryRun;
  summary.replace = o.replace;
  const bad = (msg) => {
    summary.rc = 2;
    summary.reason = msg;
  };

  // 引数と置き場
  if (!o.imageDir) return bad("--image-dir が要る");
  if (!o.post) return bad("--post が要る");
  if (!path.isAbsolute(o.post)) return bad("--post は絶対パスで渡す");
  const imageDir = path.resolve(o.imageDir);
  const kinds = o.only ? o.only.split(",").map((s) => s.trim()).filter(Boolean) : KINDS.slice();
  const unknown = kinds.filter((k) => !KINDS.includes(k));
  if (unknown.length) return bad(`--only に知らない kind: ${unknown.join(",")}（使えるのは ${KINDS.join(",")}）`);
  if (kinds.length === 0) return bad("--only に kind が無い");
  if (new Set(kinds).size !== kinds.length) return bad("--only に同じ kind が2回ある");
  kinds.sort((a, b) => KINDS.indexOf(a) - KINDS.indexOf(b));
  if (!/^\d{1,3}$/.test(String(o.quality)) || Number(o.quality) > 100) return bad("--quality は 0〜100 の整数");
  const quality = Number(o.quality);
  if (o.stamp !== null && !/^\d{13}$/.test(o.stamp)) return bad("--stamp は13桁の数字");

  let visualDir;
  try {
    visualDir = o.visualDir ? path.resolve(nfc(o.visualDir)) : xlpPaths.visualDir(null, env);
  } catch (e) {
    if (e instanceof xlpPaths.XlpPathError) return bad(`置く先を決められない。--visual-dir か XLP_OUTPUT_DIR か XLP_VAULT_ROOT を渡す（${e.message}）`);
    throw e;
  }
  const extraDir = xlpPaths.tryAttachmentDir(o.extraDir, env);
  summary.imageDir = imageDir;
  summary.kinds = kinds;
  summary.visualDir = visualDir;
  summary.visualDirSource = o.visualDir ? "--visual-dir" : "XLP_OUTPUT_DIR / XLP_VAULT_ROOT";
  summary.extraDir = extraDir;
  if (!extraDir) return bad("添付先を決められない。--extra-dir か XLP_ATTACHMENT_DIR か XLP_VAULT_ROOT を渡す（名前の重なりと前の画像の在りかを見るため。推測したパスでは代用しない）");
  summary.extraDirSource = o.extraDir ? "--extra-dir" : env.XLP_ATTACHMENT_DIR ? "XLP_ATTACHMENT_DIR" : "XLP_VAULT_ROOT";
  if (path.resolve(visualDir) === path.resolve(extraDir)) return bad("置く先と添付先が同じフォルダ（添付先は読み取り専用として扱う）");
  if (!fs.existsSync(imageDir) || !fs.statSync(imageDir).isDirectory()) return bad(`--image-dir のフォルダが無い: ${imageDir}`);
  const post = locateFile(o.post);
  summary.post = { path: post || o.post, given: o.post };
  if (!post) return bad(`--post のファイルが無い: ${o.post}`);
  if (path.extname(post) !== ".md") return bad("--post は .md の投稿ファイル");
  const stem = nfc(path.basename(post, ".md"));

  const cw = findCwebp(o.cwebp, env);
  if (cw && cw.error) return bad(cw.error);
  summary.converter = cw
    ? { tool: "cwebp", path: cw.path, source: cw.source, quality }
    : { tool: "none", reason: "cwebp が見つからないので png のまま置く（--cwebp で渡せる）" };
  const ext = cw ? ".webp" : ".png";

  // 1. PNG 署名
  const items = kinds.map((kind) => {
    const src = path.join(imageDir, `${kind}.png`);
    const sig = isFile(src) ? signatureOf(src) : "missing";
    if (sig !== "png") problems.push(`${kind}: ${src} が PNG でない（${sig}）`);
    return { kind, label: LABELS[kind], source_png: src, source_signature: sig };
  });
  summary.items = items;
  if (problems.length) {
    summary.rc = 1;
    summary.stoppedAt = "png-signature";
    return;
  }

  const tmpDir = fs.mkdtempSync(path.join(fs.realpathSync(os.tmpdir()), "xlp-deliver-"));
  const placed = [];
  try {
    // 1b. 変換に使う写しを先に取る（2b で目視した画像と同じバイトかを結ぶ）
    for (const it of items) {
      it.tmp_png = path.join(tmpDir, `${it.kind}.png`);
      fs.copyFileSync(it.source_png, it.tmp_png);
      it.copied_sha256 = sha256File(it.tmp_png);
    }

    // 2. 前検査（embed-visual-paths.js を写しに回す。写しは捨てる）
    const tmpPost = path.join(tmpDir, "post.md");
    fs.copyFileSync(post, tmpPost);
    const pc = runChild(EMBED_SCRIPT, ["--file", tmpPost, "--image-dir", imageDir, "--only", kinds.join(",")]);
    const pcOut = parseJson(pc.stdout);
    summary.precheck = {
      script: EMBED_SCRIPT, rc: pc.status, signal: pc.signal, error: pc.error,
      problems: pcOut && Array.isArray(pcOut.problems) ? pcOut.problems : null,
      stdout_tail: tail(pc.stdout), stderr_tail: tail(pc.stderr),
    };
    if (pc.rc !== 0) {
      summary.rc = pc.rc === 1 ? 1 : 2;
      summary.stoppedAt = "precheck";
      for (const p of summary.precheck.problems || []) problems.push(typeof p === "string" ? p : `${p.kind}: ${p.reason}`);
      if (!summary.precheck.problems) problems.push(`前検査が回らなかった（rc=${pc.status}）`);
      return;
    }

    // 2b. 目視の記録と、今の画像・変換に使う写しの sha256
    summary.review_receipts = items.map((it) => receiptCheck(imageDir, it.kind, it.copied_sha256));
    for (const r of summary.review_receipts) if (!r.ok) problems.push(`${r.kind}: ${r.reason}（${r.receipt}）`);
    if (problems.length) {
      summary.rc = 1;
      summary.stoppedAt = "review-receipt";
      return;
    }

    // 3. 本物の投稿で欄を探す
    const before = fs.readFileSync(post, "utf8");
    const shaBefore = sha256File(post);
    summary.post.sha256_before = shaBefore;
    const { eol, lines } = splitLines(before);
    for (const it of items) {
      const plan = planSlot(lines, it.kind, o.replace);
      if (plan.problem) problems.push(plan.problem);
      else Object.assign(it, { line: plan.line, action: plan.action });
      if (plan.anchorLabel) it.anchorLabel = plan.anchorLabel;
      if (plan.oldEmbed) it.oldEmbed = plan.oldEmbed;
    }
    if (problems.length) {
      summary.rc = 1;
      summary.stoppedAt = "slot";
      return;
    }

    // 3b. 前の画像の在りかと、旧/ の名前の重なり（--replace のとき）
    if (o.replace) {
      summary.oldDir = path.join(visualDir, OLD_SUBDIR);
      for (const it of items) {
        const r = planOld(it.oldEmbed, visualDir, extraDir);
        it.old = r.old;
        delete it.oldEmbed;
        if (r.problem) problems.push(`${it.kind}: ${r.problem}`);
      }
      const movePaths = items.filter((it) => it.old.action === "move-to-old-dir").map((it) => it.old.path);
      if (new Set(movePaths).size !== movePaths.length) problems.push("2つ以上の欄が同じ前の画像を指している（移す先がぶつかる）");
      if (problems.length) {
        summary.rc = 1;
        summary.stoppedAt = "old-name";
        return;
      }
    }

    // 4. 名前
    const t0 = o.stamp !== null ? Number(o.stamp) : Date.now();
    items.forEach((it, i) => {
      it.name = `${stem}-${t0 + i}${ext}`;
      it.dest = path.join(visualDir, it.name);
      it.embed = `![[${it.name}]]`;
      if (o.replace) it.new = { name: it.name, dest: it.dest, embed: it.embed };
      for (const d of [visualDir, extraDir]) {
        if (findEntry(d, it.name)) problems.push(`${it.name} が既に ${d} にある（上書きしない）`);
      }
    });
    if (problems.length) {
      summary.rc = 1;
      summary.stoppedAt = "name";
      return;
    }

    // 5. 変換（一時英字パス）
    for (const it of items) {
      if (!cw) {
        it.tmp = it.tmp_png;
        it.tmp_signature = signatureOf(it.tmp);
        continue;
      }
      const outTmp = path.join(tmpDir, `${it.kind}.webp`);
      const r = childProcess.spawnSync(cw.path, ["-quiet", "-q", String(quality), it.tmp_png, "-o", outTmp], { encoding: "utf8", maxBuffer: MAX_BUFFER });
      it.convert = { rc: r.status, signal: r.signal || null, error: r.error ? r.error.message : null, stderr_tail: tail(r.stderr) };
      it.tmp = outTmp;
      it.tmp_signature = isFile(outTmp) ? signatureOf(outTmp) : "missing";
      if (r.status !== 0 || it.tmp_signature !== "webp") problems.push(`${it.kind}: cwebp の変換に失敗（rc=${r.status}・署名 ${it.tmp_signature}）`);
    }
    if (problems.length) {
      summary.rc = 2;
      summary.stoppedAt = "convert";
      return;
    }

    if (o.dryRun) return dryRunDone(summary, o.replace);

    // 6. 置く
    const undo = () => {
      for (const p of placed) {
        try { fs.unlinkSync(p); } catch (_) { /* 消せなければ読み直しで出る */ }
      }
    };
    try {
      fs.mkdirSync(visualDir, { recursive: true });
      for (const it of items) {
        fs.copyFileSync(it.tmp, it.dest, fs.constants.COPYFILE_EXCL);
        placed.push(it.dest);
      }
    } catch (e) {
      undo();
      problems.push(`画像を置けなかった: ${e.message}（今回置いた分は消した）`);
      summary.rc = 2;
      summary.stoppedAt = "place";
      return;
    }

    // 7. 投稿へ書く
    if (sha256File(post) !== shaBefore) {
      undo();
      problems.push("欄を探した後に投稿が書き換わった（今回置いた画像は消した。回し直す）");
      summary.rc = 2;
      summary.stoppedAt = "post-changed";
      return;
    }
    const out = lines.slice();
    for (const it of items) {
      if (it.action === "add-slot") {
        addSlotLines(out, it.anchorLabel, it.label, it.embed);
        continue;
      }
      const li = labelIndexes(out, it.label)[0];
      if (it.action === "replace-blank" || it.action === "swap") out[li + 1] = it.embed;
      else out.splice(li + 1, 0, it.embed);
    }
    const tmpWrite = path.join(path.dirname(post), `.${path.basename(post)}.deliver-${process.pid}.tmp`);
    const writeAtomic = (text) => {
      try {
        fs.writeFileSync(tmpWrite, text, "utf8");
        fs.renameSync(tmpWrite, post);
      } catch (e) {
        try { fs.unlinkSync(tmpWrite); } catch (_) { /* 無ければよい */ }
        throw e;
      }
    };
    try {
      writeAtomic(out.join(eol));
    } catch (e) {
      undo();
      problems.push(`投稿を書けなかった: ${e.message}（今回置いた画像は消した）`);
      summary.rc = 2;
      summary.stoppedAt = "write-post";
      return;
    }

    // 7b. 前の画像を 旧/ へ移す（--replace のとき）。失敗したら全部戻す
    if (o.replace) {
      const shaWritten = sha256File(post);
      const moved = [];
      let current = null;
      try {
        for (const it of items) {
          if (it.old.action !== "move-to-old-dir") continue;
          current = it.old;
          fs.mkdirSync(path.dirname(it.old.moved_to), { recursive: true });
          moveNoOverwrite(it.old.path, it.old.moved_to);
          it.old.moved = true;
          moved.push(it.old);
          current = null;
        }
      } catch (e) {
        const rollback = [];
        for (const m of moved.reverse()) {
          try {
            moveNoOverwrite(m.moved_to, m.path);
            m.moved = false;
          } catch (e2) {
            rollback.push(`${m.name} を元の場所へ戻せなかった: ${e2.message}（${m.moved_to} にある）`);
          }
        }
        if (sha256File(post) === shaWritten) {
          try { writeAtomic(before); } catch (e3) { rollback.push(`投稿を書く前の中身へ戻せなかった: ${e3.message}`); }
        } else {
          rollback.push("投稿が書いた後に別の手で変わったので、投稿は戻していない");
        }
        undo();
        problems.push(`前の画像を 旧/ へ移せなかった: ${current ? current.name : "?"}: ${e.message}（移した分・投稿・今回置いた画像は戻した）`);
        problems.push(...rollback);
        summary.rc = 2;
        summary.stoppedAt = "move-old";
        return;
      }
    }

    // 8. 読み直して測る
    const after = splitLines(fs.readFileSync(post, "utf8")).lines;
    summary.post.sha256_after = sha256File(post);
    const missingLines = [];
    for (const it of items) {
      it.placed = true;
      it.exists = isFile(it.dest);
      it.size = it.exists ? fs.statSync(it.dest).size : null;
      it.signature = it.exists ? signatureOf(it.dest) : "missing";
      const idx = labelIndexes(after, it.label);
      it.embed_ok = idx.length === 1 && after[idx[0] + 1] === it.embed;
      if (!it.exists || it.signature !== ext.slice(1)) problems.push(`${it.kind}: 置いた先の画像が読めない（${it.signature}）`);
      if (!it.embed_ok) missingLines.push({ after_label: it.label, add: it.embed });
      if (it.old) {
        if (it.old.action === "move-to-old-dir") {
          it.old.verified = it.old.moved && !fs.existsSync(it.old.path) && isFile(it.old.moved_to) &&
            sha256File(it.old.moved_to) === it.old.sha256;
          if (!it.old.verified) problems.push(`${it.kind}: 前の画像が 旧/ に移っていない（${it.old.moved_to}）`);
        } else if (it.old.action === "keep-readonly") {
          it.old.verified = isFile(it.old.path);
          if (!it.old.verified) problems.push(`${it.kind}: 動かさないはずの前の画像が元の場所に無い（${it.old.path}）`);
        }
      }
    }
    if (missingLines.length) {
      summary.missing_lines = missingLines;
      problems.push("投稿の読み直しで埋め込みの行が見つからない（missing_lines の行をラベル行の下へ足す）");
    }
    if (problems.length) {
      summary.rc = 2;
      summary.stoppedAt = "verify";
      return;
    }
    summary.rc = 0;
    summary.stoppedAt = null;
  } finally {
    for (const it of items) {
      delete it.tmp;
      delete it.tmp_png;
    }
    try { fs.rmSync(tmpDir, { recursive: true, force: true }); } catch (_) { /* 一時フォルダは残ってもよい */ }
  }
}

function finish(summary, outPath) {
  summary.finishedAt = nowIso();
  summary.elapsed_ms = Date.parse(summary.finishedAt) - Date.parse(summary.startedAt);
  summary.ok = summary.rc === 0;
  let rc = summary.rc;
  try {
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, `${JSON.stringify(summary, null, 2)}\n`, "utf8");
  } catch (e) {
    process.stderr.write(`まとめを書けなかった: ${outPath}: ${e.message}\n`);
    rc = 2;
  }
  process.stdout.write(`${JSON.stringify({ ok: rc === 0, rc, out: outPath })}\n`);
  process.exitCode = rc;
}

function main() {
  const o = parseArgs(process.argv.slice(2));
  if (o.help) {
    process.stdout.write(`${USAGE}\n`);
    process.exitCode = 0;
    return;
  }
  const fail = (msg) => {
    process.stdout.write(`${JSON.stringify({ ok: false, rc: 2, out: o.out, error: msg })}\n`);
    process.stderr.write(`${USAGE}\n`);
    process.exitCode = 2;
  };
  if (!o.out) return fail("--out が要る");
  if (path.extname(o.out).toLowerCase() === ".md") return fail("--out に .md は使えない（Obsidian の同期が中間の .md を拾う）");
  const outPath = path.resolve(o.out);
  const summary = { version: 1, tool: "deliver-visual-assets", ok: false, rc: 2, stoppedAt: null, startedAt: nowIso() };
  if (o.bad.length) {
    summary.reason = `知らない引数・値の無い引数: ${o.bad.join(" ")}`;
    return finish(summary, outPath);
  }
  try {
    deliver(summary, o);
  } catch (e) {
    summary.rc = 2;
    summary.reason = `回せなかった: ${e.message}`;
  }
  finish(summary, outPath);
}

module.exports = {
  SLOTS, KINDS, LABELS, signatureOf, findEntry, locateFile, splitLines, planSlot, addSlotLines, embedTarget, planOld, receiptCheck, moveNoOverwrite, findCwebp,
};

if (require.main === module) main();
