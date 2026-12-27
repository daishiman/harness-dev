#!/usr/bin/env node
/**
 * generate-images-codex.js - Codex Image2 による図解・サムネイル生成
 *
 * codex exec で画像を生成し、生成されたままの画像を {kind}.raw.png として残したうえで、
 * meta.generation.size の寸法に直した {kind}.png を書く。meta.json の source は
 * 実生成系（codex-image2）へ更新する。
 *
 * 注意: codex exec は課金が発生する（1枚あたり概ね 1-2 分）。--dry-run で
 * 組み立てたコマンドを目視してから本実行できる。
 *
 * 出自: slide-report-generator の同名スクリプトから 2026-08-31 に回収ロジックを移植。
 * 本 plugin 固有の差分は kind ごとの画風指示と meta 契約。upstream の回収方式や
 * Codex の session/image 保存契約が変わったときは再 audit する。
 *
 * 画風の伝え方は2経路ある。
 *   (a) 文章 - prompt.txt（画像内テキストと版面の正本）と、本スクリプトが組む起動指示文。
 *       指示文は kind ごとに分岐する。図解は visual-spec.json の palettes.diagram（白黒のみ）、
 *       サムネイルは meta.json の palette（build-visual-prompts.js が構造データの
 *       thumbnails.palette から写した投稿ごとの配色）を使う。共通の固定文にすると、
 *       図解の「純白・白黒」がサムネイルの配色を上書きしてしまう。X投稿に貼る図解サムネイル
 *       （x-hook）はサムネイルと同じ配色を使うが、象徴物を持たない平らな札の図なので、
 *       見た目の文と仕上げの文を別に持つ（visual-spec.json の kinds.x-hook.family が "hook"）。
 *   (b) 絵 - assets/reference-images/ の見本を codex exec -i で添付する。図解にはアイコン
 *       リスト（icon-list.png）を毎回添付する。画像からそろえるのは線の太さ・塗りの密度・
 *       簡略度・要素の数の4点だけで、色と人物の描き方は diagram-style-canon.md が決める
 *       （一覧には色つきの記号やカラーの人物も入っているため）。4点は数値へ落とすと窮屈に
 *       なるので、絵で渡すほうが正確に伝わる。見本は複製の対象ではないので、構図・文言・
 *       個々のアイコン・サムネイルの配色の複製は指示文で禁じる。
 *
 * 事故対策:
 *   [事故1] codex の内蔵 image_gen は $CODEX_HOME/generated_images/<session-id>/ へ保存し、
 *           指定パスへは書かない。
 *           対策: codex に保存を任せず、session dir から自前で回収する。
 *   [事故2] codex が画像生成に失敗すると、説明テキストを .png 拡張子で書くことがある。
 *           対策: 先頭4バイトの PNG署名（89 50 4E 47）で本物だけを通す。
 *   [事故3] codex は指示しないと PIL/matplotlib 等のコード描画へ退化し、
 *           単色角丸ボックスにテキストを詰めた平坦図を返す。
 *           対策: 指示文で imagegen を明示強制し、コード描画を名指しで禁じる。
 *   [事故4] codex exec の出力をプロセス内でキャプチャすると session-id が取れず回収に失敗する。
 *           対策: shell を介さず executable + argv で起動し、stdout/stderr は同じログ fd、
 *           stdin は ignore に接続する。
 *   [事故5] codex exec の -i は値を複数取るので、-i の後ろに置いた指示文まで画像パスとして
 *           取り込まれる。プロンプトが空になり status 1 で落ちる（codex-cli 0.177.4、2026-12-16 実測）。
 *           対策: 指示文を exec の直後に置き、-i <見本> はその後ろへ並べる（codexArgv）。
 *   [事故6] cwd が git 管理外だと codex exec は「Not inside a trusted directory」で止まる。
 *           対策: 一時の作業フォルダの中に空の git フォルダを作り、そこを cwd にする。codex に
 *           フラグは足さない。ボルトや harness は cwd にしない。
 *   [事故7] codex exec の sandbox では保存先が読み取り専用になり、codex は寸法を直した画像を
 *           保存できない。生成されたままの寸法（1671x941 など）が残り、validate --strict で落ちる。
 *           対策: 回収した画像を {kind}.raw.png として残し、このスクリプトが決まった手順で
 *           規定の寸法へ直す（normalizeToSize）。縦横比のずれが visual-spec.json の
 *           ratioTolerance を超えるときは直さずに FAIL にする。sips は日本語のパスで
 *           "No such file" になるので、英字の一時パスへ写してから回す。
 *
 * 手で codex exec を回して作った PNG は --from-png で取り込む。codex は呼ばず、
 * 上の [事故7] と同じ手順（raw を残す → 比率の検査 → 寸法を直す → meta の source と
 * provenance を記録）だけを通す。--only で種別を1つに絞って使う。
 *
 * 実行ファイルは XLP_CODEX_BIN（既定: codex）で指定する。shell alias は解決しない。
 * 課金ループへ入る前に実在・実行可能性を検査し、失敗時は一度も retry せず exit 2。
 * --check-codex はその検査と `codex login status` だけを行い、画像は作らない（課金なし）。
 * どの製品から呼んでも画像生成は codex exec を通るので、Step 1 の前にこれで止める。
 *
 * 使用例:
 *   node scripts/generate-images-codex.js --check-codex
 *   node scripts/generate-images-codex.js --image-dir /path/to/images --dry-run
 *   node scripts/generate-images-codex.js --image-dir /path/to/images
 *   node scripts/generate-images-codex.js --image-dir /path/to/images --only diagram
 *   node scripts/generate-images-codex.js --image-dir /path/to/images --only note-thumb --from-png /path/to/manual.png
 *
 * 終了コード: 0 = 全件成功（dry-run・--check-codex の合格を含む） / 1 = 1件以上失敗 /
 *             2 = 引数・入出力エラー、codex が無いかログインしていない
 */

const fs = require("fs");
const crypto = require("crypto");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const VISUAL_SPEC = require("../skills/run-x-visual-generate/references/visual-spec.json");
const { resolveForKind } = require("./lib/reference-images.js");

const PNG_SIGNATURE = [0x89, 0x50, 0x4e, 0x47];
const MAX_RETRIES = 3;
const KINDS = Object.keys(VISUAL_SPEC.kinds);
// 1投稿の標準成果物は図解1枚・サムネイル2枚と、X投稿に貼る図解サムネイル1枚の4枚
// （3枚は 2026-12-16、4枚目は 1.9.0 の 2026-12-27）。
const STANDARD_KINDS = VISUAL_SPEC.standardKinds;

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === "--image-dir") args.imageDir = argv[++i];
    else if (argv[i] === "--only") args.only = argv[++i];
    else if (argv[i] === "--dry-run") args.dryRun = true;
    else if (argv[i] === "--source") args.source = argv[++i];
    else if (argv[i] === "--require-reference-images") args.requireReferences = true;
    else if (argv[i] === "--check-codex") args.checkCodex = true;
    // 値を書き忘れた --from-png を「指定なし」と読むと codex の実生成（課金）へ進むので、
    // 空文字にして署名の検査で exit 2 にする。
    else if (argv[i] === "--from-png") args.fromPng = argv[++i] ?? "";
  }
  return args;
}

/**
 * 英字だけの一時フォルダの親を返す。sips などの外部ツールは日本語のパスで "No such file" に
 * なることがある（NFC/NFD の不一致）。TMPDIR が日本語を含む環境では /tmp へ逃がす。
 */
function asciiTempBase() {
  const base = os.tmpdir();
  if (/^[\x20-\x7e]+$/.test(base) || process.platform === "win32") return base;
  return "/tmp";
}

// PNG の IHDR から寸法を読む。署名が無ければ null。
function readPngSize(filePath) {
  if (!isPngFile(filePath)) return null;
  let fd;
  try {
    fd = fs.openSync(filePath, "r");
    const buf = Buffer.alloc(24);
    if (fs.readSync(fd, buf, 0, 24, 0) < 24) return null;
    if (buf.toString("ascii", 12, 16) !== "IHDR") return null;
    return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
  } catch {
    return null;
  } finally {
    if (fd !== undefined) {
      try { fs.closeSync(fd); } catch { /* noop */ }
    }
  }
}

// $CODEX_HOME を解決する（未設定時は ~/.codex）。image_gen の出力先の基点。
function codexHome() {
  return process.env.CODEX_HOME && process.env.CODEX_HOME.trim()
    ? process.env.CODEX_HOME.trim()
    : path.join(os.homedir(), ".codex");
}

// 先頭4バイトが PNG署名かを確認する（事故2対策）。
function isPngFile(filePath) {
  if (!fs.existsSync(filePath)) return false;
  let fd;
  try {
    fd = fs.openSync(filePath, "r");
    const buf = Buffer.alloc(4);
    if (fs.readSync(fd, buf, 0, 4, 0) < 4) return false;
    return PNG_SIGNATURE.every((b, i) => buf[i] === b);
  } catch {
    return false;
  } finally {
    if (fd !== undefined) {
      try { fs.closeSync(fd); } catch { /* noop */ }
    }
  }
}

/**
 * kind の見た目を数文で述べる。
 *
 * ここを共通の固定文にしてはいけない。図解（純白・白黒）とサムネイル（投稿ごとの配色）で
 * 見た目が違う以上、起動指示文が片方を名指しすると、prompt.txt が正しく書かれていても
 * 指示文がそれを上書きしてしまう。図解の色は visual-spec.json、サムネイルの色は meta.json の
 * palette（構造データの写し）だけが持つ。
 */
function describeAppearance(kind, meta = {}) {
  const spec = VISUAL_SPEC.kinds[kind];
  if (spec.palette === "diagram") {
    const palette = VISUAL_SPEC.palettes.diagram;
    const layout = VISUAL_SPEC.diagram.layouts[meta.layout || VISUAL_SPEC.diagram.defaultLayout];
    return [
      `The result must be a flat, minimal Japanese infographic for an X post,`,
      `strictly black-and-white: ${palette.text} on a solid opaque background of exactly ${palette.background}.`,
      `No other color at all, including red: show negation or failure with a black ✕ mark or a strike-through.`,
      `Every person is a solid black filled silhouette with no face drawn, even where an attached reference image shows faces.`,
      // VS-06: 図解の文字は日本語だけ。例外は半角の「AI」の2文字だけで（visual-spec.json の
      // diagram.text.latinAllowlist・build-visual-prompts の本文と同じ）、カナ（エーアイ）に開かせない。
      // プロンプト内の英語（アイコンの描画指示など）は字として描かせない。
      `All text in the image is Japanese, with one exception: wherever a quoted string contains the two capital Latin letters AI, draw them exactly as the letters A and I and never spell them out phonetically in kana; render no other Latin letters or romaji; English words in the prompt file are drawing instructions only and must not appear as text.`,
      `Build it from simple pictograms connected by bold arrows, laid out to follow the logical structure of the post`,
      layout ? `(layout: ${meta.layout || VISUAL_SPEC.diagram.defaultLayout}).` : `.`,
    ].join(" ");
  }
  const palette = meta.palette || {};
  if (spec.family === "hook") {
    // X投稿に貼る図解サムネイル（x-hook）は札と矢印だけの平らな図で、主役の象徴物を持たない。
    // サムネイルの文（象徴物の色・support の面）を流用すると、無い物を描かせることになる。
    // アクセント色は強調の語と大きな「？」の2か所だけ（HK-04）。強調の語が無い回は「？」だけにする。
    const emphasis = !(meta.hook && meta.hook.emphasis === false);
    return [
      `The result must be a simple, high-contrast Japanese diagram thumbnail that makes people want to open the post,`,
      `on a solid opaque background of exactly ${palette.background} (never pure white).`,
      `The lettering, card outlines, arrows and pictograms are ${palette.text};`,
      emphasis
        ? `only the emphasized keyword and the one large question mark are ${palette.accent}.`
        : `only the one large question mark is ${palette.accent}.`,
      `No other color dominates.`,
      `Do not draw any human figure, silhouette or photograph of a person.`,
    ].join(" ");
  }
  const lines = [
    `The result must be a bold, high-contrast Japanese thumbnail that makes people want to read the post,`,
    `on a solid opaque background of exactly ${palette.background} (never pure white).`,
    `The lettering is ${palette.text}; the emphasized keyword and the main color of the one main symbolic object are ${palette.accent}.`,
  ];
  if (palette.support) {
    lines.push(`${palette.support} may appear only as one plane behind the symbolic object.`);
  }
  lines.push(
    `No other color dominates.`,
    `Do not draw any human figure, silhouette or photograph of a person.`
  );
  return lines.join(" ");
}

/**
 * codex exec へ渡す単一指示を組み立てる。
 *
 * prompt.txt を画像内テキストの単一正本に据え、この指示文と衝突したら prompt.txt を
 * 優先させる。prompt.txt が引用符で指定した日本語ラベルは意図したテキストであり、
 * 禁じるのは崩れた字・意図しない追加テキストだけである（この区別を書かないと、
 * モデルが「テキストを描くな」と解釈して版面ごと壊す）。
 *
 * 事故3対策: imagegen の明示強制とコード描画の名指し禁止を必ず含める。
 * 図解は質感・陰影・立体を禁じ（slide-report-generator が求めるマンガ風アイソメ絵とは
 * 逆方向のため）、サムネイルは象徴物にだけ許す。文字は kind によらず平らに描く。
 * 配色は kind ごとに違うので describeAppearance に委ねる。
 */
function buildCodexInstruction(promptPath, size, kind, referenceCount = 0, meta = {}) {
  const isHook = VISUAL_SPEC.kinds[kind].family === "hook";
  const isThumb = VISUAL_SPEC.kinds[kind].palette === "thumbnail" && !isHook;
  // サムネイルは主役の象徴物1つ（と添える小物2つまで）に質感・奥行きを許す（2026-12-16 の実物の画風）。
  // 文字は平らに保つ。X投稿に貼る図解サムネイルは文字も絵記号も平らにする（HK-06。x-thumb と違う点）。
  const finishRule = isHook
    ? `Keep all lettering and every pictogram completely flat: no outline effect, gradient, glow, texture, depth or shadow.`
    : isThumb
    ? `Keep all lettering completely flat with no outline, gradient or glow. The one main symbolic object and its at most two small props may have material texture, depth and a soft shadow; no stock photos and no photographs of people.`
    : `Do NOT add gradients, shadows, 3D depth, photographic texture or decorative color.`;
  const lines = [
    `Read the file ${promptPath} in full.`,
    `Render it using your built-in text-to-image image generation tool (a diffusion imagegen model such as gpt-image).`,
    `This is mandatory: do NOT draw the image programmatically with PIL/Pillow/matplotlib/cairo/numpy/SVG or any code-based drawing.`,
    describeAppearance(kind, meta),
    finishRule,
    // [事故7] codex の sandbox では保存先が読み取り専用なので、寸法直しと保存は頼まない。
    // 比率だけを合わせてもらい、寸法はこのスクリプトが normalizeToSize で直す。
    `Compose it for a final size of exactly ${size} (aspect ratio ${VISUAL_SPEC.kinds[kind].ratio.label}) and generate the image at that aspect ratio.`,
    `Do not resize, convert or save the image to any path yourself: the caller collects the generated image and resizes it.`,
    `The prompt file is the single source of truth for in-image text: render the quoted Japanese strings it specifies crisply and undistorted;`,
    `only garbled, distorted, or unintended extra text is forbidden, not the intentional quoted labels.`,
    `Honor every constraint in the NEGATIVE block of the prompt file.`,
  ];
  if (referenceCount > 0) {
    // 見本は粒度の参照であって複製の対象ではない。ここを書かないと、どの投稿でも
    // 見本と同じ構図・同じ文字の絵が出てきて、本文の構造を表す図解にならなくなる。
    // 図解のアイコンリストは利用者が渡した一覧そのもので、色つきの記号・グラデーション・
    // 写実のカラー人物を含む。写す範囲を4点に限り、色と人物と顔は写さないと書く（VS-03・VS-11）。
    // 図解の見本（diagram-sample-cycle.png）は情報量の正本でもある（VS-09。2026-12-16 の
    // 差し戻し「図解がシンプルすぎます」）。量だけを合わせ、引用した文字と並べたアイコンを省かせない。
    // X投稿に貼る図解サムネイルに添える見本は X サムネイルの見本で、構図（左のコピーと右の象徴物）が
    // まったく違う。写してよいのは文字の太さとコントラストだけで、構図・文言・象徴物・質感・比率は写さず、
    // 配色は見本から取らずに thumbnails.palette の色（この指示文と prompt.txt に書いた hex）だけを使うと書く
    // （x-hook-style-canon.md §3）。X サムネイルの文（symbolic object・material texture）は使わない。
    lines.push(
      `${referenceCount} reference image(s) are attached.`,
      isHook
        ? `Use them ONLY as a guide to lettering weight and contrast.`
        : isThumb
        ? `Use them ONLY as a guide to lettering weight, contrast and how one large main symbolic object is staged.`
        : `Use them ONLY as a guide to four things: line weight, fill density, level of simplification and the number of elements per icon; draw every pictogram at the same granularity as the attached icon list. Also match the attached diagram samples in the amount of information: draw every quoted string and every listed pictogram, and do NOT simplify the diagram by omitting any of them.`,
      isHook
        ? `Do NOT copy their composition, their text, their large pictured object, its texture or their aspect ratio: the content must come from the prompt file alone. Do NOT take any color from them: use only the hex colors written in this instruction and in the prompt file.`
        : isThumb
        ? `Do NOT copy their composition, their text, their specific objects or their colors: the content and palette must come from the prompt file alone.`
        : `Do NOT copy their composition, their text, or their specific icons: the content must come from the prompt file alone. Do NOT copy their colors, gradients, realistic or colored human figures, or drawn faces: the output is black and white only.`
    );
  }
  lines.push(`Output only the PNG file.`);
  return lines.join(" ");
}

function isExecutableFile(candidate) {
  try {
    fs.accessSync(candidate, fs.constants.X_OK);
    return fs.statSync(candidate).isFile();
  } catch {
    return false;
  }
}

/**
 * shell alias に依存せず実行ファイルを解決する。
 * パスを含む指定はその1件だけ、コマンド名は PATH の各ディレクトリだけを調べる。
 */
function resolveCodexExecutable(configured) {
  const requested = String(configured || "").trim();
  if (requested === "") return null;
  if (requested.includes("/") || requested.includes("\\")) {
    const candidate = path.resolve(requested);
    return isExecutableFile(candidate) ? candidate : null;
  }
  for (const directory of String(process.env.PATH || "").split(path.delimiter)) {
    const candidate = path.resolve(directory || ".", requested);
    if (isExecutableFile(candidate)) return candidate;
  }
  return null;
}

/**
 * codex exec の argv を組む。順番は exec → 指示文 → -i <見本> の繰り返し。
 *
 * [事故5] -i は値を複数取るので、指示文を -i の後ろに置くと指示文まで画像パスとして
 * 取り込まれ、プロンプトが空になる。指示文は必ず exec の直後に置く。
 */
function codexArgv(instruction, referenceImages) {
  const argv = ["exec", instruction];
  for (const image of referenceImages) argv.push("-i", image);
  return argv;
}

function codexInvocation(executable, instruction, logPath, referenceImages = [], cwd = "<tmp>/codex-workspace") {
  return {
    executable,
    argv: codexArgv(instruction, referenceImages),
    cwd,
    stdio: { stdin: "ignore", stdout: logPath, stderr: logPath },
  };
}

/**
 * [事故6] codex exec を起動する cwd を作る。作業フォルダの中に空の git フォルダを作り、
 * codex の「信頼できる場所か」の検査を通す。codex にフラグは足さない。
 */
function prepareCodexWorkspace(workDir) {
  const workspace = path.join(workDir, "codex-workspace");
  fs.mkdirSync(workspace, { recursive: true });
  const init = spawnSync("git", ["init", "-q", workspace], { shell: false, stdio: "ignore" });
  if (init.error || init.status !== 0) {
    const error = new Error(`codex の作業フォルダを git init できません: ${init.error ? init.error.message : `status ${init.status}`}`);
    error.code = "CODEX_WORKSPACE_UNAVAILABLE";
    throw error;
  }
  return workspace;
}

// 生成プロセスの次に、実行ホストが同じ画像実体を開くための引き継ぎ。
// パスを出しただけでは目視にならないため、呼び出し側は対応 tool を実行する。
function presentationHandoff(pngPath) {
  const absolutePath = path.resolve(pngPath);
  return {
    absolutePath,
    claudeCode: { tool: "Read", path: absolutePath },
    codex: { tool: "view_image", path: absolutePath },
  };
}

// 事故4対策: shell を介さず argv 実行し、出力はログ fd、stdin は ignore に接続する。
function runCodex(executable, instruction, logPath, referenceImages, cwd) {
  let logFd;
  try {
    logFd = fs.openSync(logPath, "w");
    return spawnSync(executable, codexArgv(instruction, referenceImages), {
      cwd,
      shell: false,
      stdio: ["ignore", logFd, logFd],
    });
  } finally {
    if (logFd !== undefined) {
      try { fs.closeSync(logFd); } catch { /* noop */ }
    }
  }
}

function inspectExecutor(executable) {
  const result = spawnSync(executable, ["--version"], {
    shell: false,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });
  const version = `${result.stdout || ""}${result.stderr || ""}`.trim().split(/\r?\n/)[0] || null;
  return {
    path: path.resolve(executable),
    version,
    versionAvailable: result.status === 0 && Boolean(version),
  };
}

function sha256File(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

// codex exec のログから session id を抽出する（事故4対策の核心）。
function extractSessionId(logPath) {
  if (!fs.existsSync(logPath)) return null;
  let text;
  try { text = fs.readFileSync(logPath, "utf8"); } catch { return null; }
  const m = text.match(/session\s*id[:=]?\s*([0-9a-fA-F-]{8,})/i);
  return m ? m[1] : null;
}

// session dir 内で PNG署名を持つファイルを新しい順に1件返す（事故1+2対策）。
function findFreshPngInSession(sessionDir) {
  if (!fs.existsSync(sessionDir)) return null;
  let entries;
  try { entries = fs.readdirSync(sessionDir); } catch { return null; }
  const candidates = entries
    .map((name) => path.join(sessionDir, name))
    .filter((p) => {
      try { return fs.statSync(p).isFile(); } catch { return false; }
    })
    .filter(isPngFile)
    .sort((a, b) => {
      try { return fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs; } catch { return 0; }
    });
  return candidates.length > 0 ? candidates[0] : null;
}

/**
 * 1件分の生成と回収。成功時は { rawPath, sessionId }、失敗時は null を返す。
 *   (a) 一時ログへリダイレクトし、作業フォルダの中の空の git フォルダを cwd にして codex exec
 *   (b) ログから session id を抽出して session dir を特定
 *   (c) session dir から PNG署名つきファイルを新しい順に1件回収
 *   (d) rawPath（{kind}.raw.png）へコピーして再度署名確認。寸法はここでは直さない
 *   (e) 有効な PNG が取れなければ最大3回までリトライ
 */
function generateAndRecover(kind, instruction, rawPath, codexExecutable, referenceImages = []) {
  const genImagesBase = path.join(codexHome(), "generated_images");
  const logDir = fs.mkdtempSync(path.join(asciiTempBase(), "xlp-img-"));
  try {
    const workspace = prepareCodexWorkspace(logDir);
    for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
      const logPath = path.join(logDir, `${kind}.attempt${attempt}.log`);
      console.log(`  [RUN ${attempt}/${MAX_RETRIES}] ${kind}`);
      const invocation = runCodex(codexExecutable, instruction, logPath, referenceImages, workspace);
      if (invocation.error) {
        const error = new Error(`codex 実行ファイルを起動できません: ${invocation.error.message}`);
        error.code = "CODEX_EXEC_UNAVAILABLE";
        throw error;
      }
      if (invocation.status !== 0) {
        // 非ゼロ終了でも session dir に PNG が残ることがあるので回収は試みる。
        console.error(`  [WARN] codex exec exited non-zero (attempt ${attempt}, status ${invocation.status})`);
      }

      const sessionId = extractSessionId(logPath);
      if (!sessionId) {
        console.error(`  [WARN] session id をログから抽出できません (attempt ${attempt})`);
        continue;
      }

      const srcPng = findFreshPngInSession(path.join(genImagesBase, sessionId));
      if (!srcPng) {
        console.error(`  [WARN] PNG署名を持つファイルが session ${sessionId} にありません (attempt ${attempt})。テキストを .png として書いた可能性があるため再試行します`);
        continue;
      }

      try {
        fs.copyFileSync(srcPng, rawPath);
      } catch (err) {
        console.error(`  [WARN] コピー失敗 (attempt ${attempt}): ${err.message}`);
        continue;
      }
      if (!isPngFile(rawPath)) {
        console.error(`  [WARN] コピー後のファイルが PNG ではありません (attempt ${attempt})`);
        continue;
      }

      console.log(`  [PNG ] ${path.basename(srcPng)} (session ${sessionId}) -> ${path.basename(rawPath)} (${fs.statSync(rawPath).size} bytes)`);
      return { rawPath, sessionId };
    }
    console.error(`  [FAIL] ${kind}: ${MAX_RETRIES} 回試行しても有効な PNG を取得できませんでした`);
    return null;
  } finally {
    try { fs.rmSync(logDir, { recursive: true, force: true }); } catch { /* noop */ }
  }
}

/**
 * [事故7] 回収した raw の PNG を規定の寸法へ直して pngPath に書く。手順は決まっている。
 *   1. raw の寸法を IHDR から読む
 *   2. 縦横比のずれが visual-spec.json の ratioTolerance を超えるなら、直さずに FAIL
 *      （引き伸ばすと版面が歪むので、生成し直すべき絵である）
 *   3. 寸法が規定どおりならそのまま写す
 *   4. そうでなければ英字の一時パスへ写して sips -z で直し、寸法を読み直してから写す
 * raw は消さない。直す前の実体として、再現と切り分けに使う。
 */
function normalizeToSize(rawPath, pngPath, width, height) {
  const raw = readPngSize(rawPath);
  if (!raw) return { ok: false, reason: "raw-not-png" };
  const targetRatio = width / height;
  const drift = Math.abs(raw.width / raw.height - targetRatio) / targetRatio;
  const facts = {
    raw,
    target: { width, height },
    ratioDrift: Number(drift.toFixed(4)),
    ratioTolerance: VISUAL_SPEC.ratioTolerance,
  };
  if (drift > VISUAL_SPEC.ratioTolerance) {
    return { ok: false, reason: "ratio-out-of-tolerance", ...facts };
  }
  if (raw.width === width && raw.height === height) {
    fs.copyFileSync(rawPath, pngPath);
    return { ok: true, method: "copy", ...facts };
  }
  const work = fs.mkdtempSync(path.join(asciiTempBase(), "xlp-resize-"));
  try {
    const input = path.join(work, "in.png");
    const output = path.join(work, "out.png");
    fs.copyFileSync(rawPath, input);
    const resized = spawnSync(
      "sips",
      ["-s", "format", "png", "-z", String(height), String(width), input, "--out", output],
      { shell: false, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }
    );
    if (resized.error || resized.status !== 0) {
      const detail = resized.error
        ? resized.error.message
        : (String(resized.stderr || "").trim().split(/\r?\n/).pop() || `status ${resized.status}`);
      return { ok: false, reason: "resize-failed", detail, ...facts };
    }
    const out = readPngSize(output);
    if (!out || out.width !== width || out.height !== height) {
      return { ok: false, reason: "resize-wrong-size", detail: out ? `${out.width}x${out.height}` : "not-png", ...facts };
    }
    fs.copyFileSync(output, pngPath);
    return { ok: true, method: "sips -z", ...facts };
  } finally {
    try { fs.rmSync(work, { recursive: true, force: true }); } catch { /* noop */ }
  }
}

function updateMetaSource(metaPath, sourceName, references, provenance) {
  if (!fs.existsSync(metaPath)) return false;
  let meta;
  try { meta = JSON.parse(fs.readFileSync(metaPath, "utf8")); } catch { return false; }
  meta.source = sourceName;
  // 再現性の記録。どの見本を実際に添付して出た絵なのかが後から辿れないと、
  // 同じプロンプトで違う絵が出た理由を切り分けられない。--from-png で取り込んだ絵は
  // 何を添付したかをこのスクリプトが知らないので、attached を null にする。
  meta.referenceImages = {
    declared: references.declared,
    attached: references.attached === null ? null : references.attached.map((p) => path.basename(p)),
    missing: references.missing,
  };
  meta.seed = null;
  meta.provenance = {
    mode: "stochastic",
    origin: provenance.origin,
    seed: { supported: false, value: null },
    sessionId: provenance.sessionId,
    executor: provenance.executor,
    normalize: {
      method: provenance.normalized.method,
      raw: {
        file: path.basename(provenance.rawPath),
        width: provenance.normalized.raw.width,
        height: provenance.normalized.raw.height,
        sha256: sha256File(provenance.rawPath),
      },
      ratioDrift: provenance.normalized.ratioDrift,
      ratioTolerance: provenance.normalized.ratioTolerance,
    },
    sha256: {
      prompt: sha256File(provenance.promptPath),
      structure: sha256File(provenance.structurePath),
      references: references.attached === null ? null : references.attached.map((referencePath) => ({
        file: path.basename(referencePath),
        sha256: sha256File(referencePath),
      })),
      png: sha256File(provenance.pngPath),
    },
  };
  fs.writeFileSync(metaPath, `${JSON.stringify(meta, null, 2)}\n`, "utf8");
  return true;
}

/**
 * XLP_CODEX_BIN（既定: codex）を解決する。見つからなければ課金の前に exit 2。
 * 本処理と --check-codex が同じ検査を使う。
 */
function requireCodexExecutable() {
  const configuredCodex = process.env.XLP_CODEX_BIN || "codex";
  const codexExecutable = resolveCodexExecutable(configuredCodex);
  if (!codexExecutable) {
    console.error(JSON.stringify({
      ok: false,
      error: "codex-not-found",
      executable: configuredCodex,
      hint: "codex CLI を導入して PATH に追加するか、XLP_CODEX_BIN に実行可能ファイルを指定してください",
    }, null, 2));
    process.exit(2);
  }
  return codexExecutable;
}

/** 画像を作らずに、codex の実在とログインだけを確かめる。出力にアカウント情報は載せない。 */
function checkCodex() {
  const executable = requireCodexExecutable();
  const login = spawnSync(executable, ["login", "status"], { stdio: "ignore", timeout: 30000 });
  if (login.status !== 0) {
    console.error(JSON.stringify({
      ok: false,
      error: "codex-not-logged-in",
      executable,
      hint: "codex login を実行してから、もう一度 --check-codex を走らせてください",
    }, null, 2));
    process.exit(2);
  }
  console.log(JSON.stringify({ ok: true, executable }, null, 2));
  process.exit(0);
}

function main() {
  const args = parseArgs(process.argv);
  if (args.checkCodex) checkCodex();
  if (!args.imageDir) {
    console.error(JSON.stringify({ error: "--image-dir <dir> を指定してください" }));
    process.exit(2);
  }
  if (!fs.existsSync(args.imageDir)) {
    console.error(JSON.stringify({ error: `画像ディレクトリが見つかりません: ${args.imageDir}` }));
    process.exit(2);
  }
  args.imageDir = path.resolve(args.imageDir);

  const targets = args.only
    ? String(args.only).split(",").map((s) => s.trim()).filter(Boolean)
    : STANDARD_KINDS;
  for (const kind of targets) {
    if (!KINDS.includes(kind)) {
      console.error(JSON.stringify({ error: `未知の種別: ${kind}（有効: ${KINDS.join(", ")}）` }));
      process.exit(2);
    }
  }

  // --from-png は手で作った1枚を取り込む口なので、種別を1つに絞らせる。
  if (args.fromPng !== undefined) {
    if (!args.only || targets.length !== 1) {
      console.error(JSON.stringify({ error: "--from-png は --only で種別を1つに絞って使ってください" }));
      process.exit(2);
    }
    if (!isPngFile(String(args.fromPng))) {
      console.error(JSON.stringify({ error: `--from-png の PNG が見つからないか、PNG署名がありません: ${args.fromPng}` }));
      process.exit(2);
    }
    args.fromPng = path.resolve(String(args.fromPng));
  }

  // --dry-run も明示された実行ファイルの契約を検査する。ただし実行はしない。
  // 実行不能なら課金 retry ループへ一度も入らず、呼び出し環境エラーとして exit 2。
  // --from-png は codex を呼ばないので検査しない。
  const codexExecutable = args.fromPng ? null : requireCodexExecutable();

  // meta.source には実際に生成したバックエンドの実体名を記録する。
  // codex は呼び出し起点であって画像生成器ではないため、plain "codex" は使わない。
  // 手で codex exec を回した絵も同じ生成系なので、--from-png の既定も同じ名前にする。
  const sourceName = args.source ? String(args.source) : "codex-image2";
  const executor = codexExecutable ? inspectExecutor(codexExecutable) : null;
  const results = [];
  let failed = 0;

  for (const kind of targets) {
    const promptPath = path.join(args.imageDir, `${kind}.prompt.txt`);
    const metaPath = path.join(args.imageDir, `${kind}.meta.json`);
    const pngPath = path.join(args.imageDir, `${kind}.png`);
    const rawPath = path.join(args.imageDir, `${kind}.raw.png`);

    if (!fs.existsSync(promptPath)) {
      console.error(`FAIL: ${promptPath} がありません（プロンプト設計を先に済ませてください）`);
      failed++;
      results.push({ kind, ok: false, reason: "prompt-missing" });
      continue;
    }
    if (!fs.existsSync(metaPath)) {
      console.error(`FAIL: ${metaPath} がありません（build-visual-prompts.js を先に実行してください）`);
      failed++;
      results.push({ kind, ok: false, reason: "meta-missing" });
      continue;
    }

    let size;
    let meta;
    try {
      meta = JSON.parse(fs.readFileSync(metaPath, "utf8"));
      size = meta.generation && meta.generation.size;
    } catch (err) {
      console.error(`FAIL: ${metaPath} を解析できません: ${err.message}`);
      failed++;
      results.push({ kind, ok: false, reason: "meta-unparsable" });
      continue;
    }
    if (!/^\d+x\d+$/.test(String(size))) {
      console.error(`FAIL: ${metaPath} の generation.size が不正です: ${size}`);
      failed++;
      results.push({ kind, ok: false, reason: "bad-size" });
      continue;
    }

    // サムネイルの配色は投稿ごとに選ぶ。meta に写しが無いと起動指示文の色が決まらないので、
    // 課金へ入る前に止める（build-visual-prompts.js を最新の構造データで回し直せば直る）。
    if (VISUAL_SPEC.kinds[kind].palette === "thumbnail" && !(meta.palette && meta.palette.background)) {
      console.error(`FAIL: ${metaPath} に palette がありません（build-visual-prompts.js を thumbnails.palette 付きの構造データで回し直してください）`);
      failed++;
      results.push({ kind, ok: false, reason: "palette-missing" });
      continue;
    }

    // 画風の見本画像。無くても生成は動く（正本は文章の canon）が、宣言と実体の差は
    // 必ず記録へ残す。--require-reference-images を付けたときだけ FAIL へ昇格する。
    const references = resolveForKind(kind, KINDS);
    if (!references.ok) {
      console.error(`FAIL: ${kind}: 見本画像の宣言が不正です: ${references.error}`);
      failed++;
      results.push({ kind, ok: false, reason: "reference-manifest-invalid", detail: references.error });
      continue;
    }
    if (references.missing.length > 0) {
      const label = args.requireReferences ? "FAIL" : "WARN";
      console.error(`  [${label}] ${kind}: 宣言された見本画像の実体がありません: ${references.missing.join(", ")}`);
      if (args.requireReferences) {
        failed++;
        results.push({ kind, ok: false, reason: "reference-images-missing", missing: references.missing });
        continue;
      }
    }

    const [width, height] = String(size).split("x").map(Number);

    if (args.fromPng) {
      if (args.dryRun) {
        console.log(`[DRY  ] ${kind} (${size}) from-png ${args.fromPng}`);
        results.push({ kind, ok: true, dryRun: true, fromPng: args.fromPng, rawPath, pngPath });
        continue;
      }
      if (path.resolve(args.fromPng) !== path.resolve(rawPath)) fs.copyFileSync(args.fromPng, rawPath);
    }

    const instruction = buildCodexInstruction(promptPath, size, kind, references.attached.length, meta);

    if (args.dryRun) {
      console.log(`[DRY  ] ${kind} (${size}) references=${references.attached.length}/${references.declared}`);
      const invocation = codexInvocation(
        codexExecutable,
        instruction,
        `<tmp>/${kind}.attempt1.log`,
        references.attached
      );
      console.log(JSON.stringify(invocation));
      results.push({ kind, ok: true, dryRun: true, invocation, referenceImages: references, rawPath, pngPath });
      continue;
    }

    let produced;
    if (args.fromPng) {
      console.log(`[FROM ] ${kind} (${size}) ${args.fromPng} -> ${path.basename(rawPath)}`);
      produced = { rawPath, sessionId: null };
    } else {
      console.log(`[GEN  ] ${kind} (${size})`);
      try {
        produced = generateAndRecover(kind, instruction, rawPath, codexExecutable, references.attached);
      } catch (err) {
        if (err.code === "CODEX_EXEC_UNAVAILABLE") {
          console.error(JSON.stringify({ ok: false, error: "codex-not-executable", message: err.message }));
          process.exit(2);
        }
        if (err.code === "CODEX_WORKSPACE_UNAVAILABLE") {
          console.error(JSON.stringify({ ok: false, error: "codex-workspace-unavailable", message: err.message }));
          process.exit(2);
        }
        throw err;
      }
    }
    if (produced) {
      const normalized = normalizeToSize(produced.rawPath, pngPath, width, height);
      if (!normalized.ok) {
        console.error(`  [FAIL] ${kind}: 規定の寸法 ${size} に直せません (${normalized.reason}${normalized.detail ? `: ${normalized.detail}` : ""})。raw は ${produced.rawPath} に残しています`);
        failed++;
        results.push({ kind, ok: false, reason: normalized.reason, normalize: normalized, raw: path.resolve(produced.rawPath) });
        continue;
      }
      console.log(`  [SIZE ] ${normalized.raw.width}x${normalized.raw.height} -> ${size} (${normalized.method}, ratio drift ${normalized.ratioDrift})`);
      const structurePath = path.join(args.imageDir, "visual-structure.json");
      if (!fs.existsSync(structurePath)) {
        console.error(`FAIL: ${structurePath} がありません（provenance を記録できません）`);
        failed++;
        results.push({ kind, ok: false, reason: "structure-missing" });
        continue;
      }
      updateMetaSource(metaPath, sourceName, args.fromPng ? { ...references, attached: null } : references, {
        origin: args.fromPng ? "from-png" : "codex-exec",
        sessionId: produced.sessionId,
        executor,
        promptPath,
        structurePath,
        rawPath: produced.rawPath,
        normalized,
        pngPath,
      });
      results.push({
        kind,
        ok: true,
        png: path.resolve(pngPath),
        raw: path.resolve(produced.rawPath),
        normalize: normalized,
        presentation: presentationHandoff(pngPath),
        referenceImages: references,
      });
    } else {
      failed++;
      results.push({ kind, ok: false, reason: "generation-failed" });
    }
  }

  console.log(JSON.stringify({ ok: failed === 0, dryRun: Boolean(args.dryRun), results }, null, 2));
  process.exit(failed === 0 ? 0 : 1);
}

main();
