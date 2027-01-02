'use strict';
/**
 * x-longpost-creator の置き場を env だけで解く共通の口。
 *
 * plugin 本体には実パスを書かない。決まらないときは推測で代用せず XlpPathError を投げる
 * （呼び出し側が終了コード 1 にする。fail-closed）。値の正本は
 * skills/run-x-longpost-create/references/output-config.json。
 *
 * 出力先の順番: 引数（--output-dir など） → XLP_OUTPUT_DIR → ${XLP_VAULT_ROOT}/05_Project/X → 止める
 * 出力先の下: _style/（AIの初校と手直しの台帳）・_reach/（届け方の学び）・_visual/（deliver-visual-assets.js が納品した画像）
 * 添付先: 引数（--extra-dir など） → XLP_ATTACHMENT_DIR → output-config.json の paths.obsidianAttachmentDir（XLP_VAULT_ROOT で解く） → null
 * 00ネタ: 引数（--neta-file） → XLP_NETA_FILE → output-config.json の paths.netaFile（XLP_VAULT_ROOT で解く） → 止める
 * 本人の指示: ${出力先}/_style/style-rules-confirmed.json があればそれ、無ければ同梱の assets/style-rules-confirmed.json
 * 案内のリンク: ${出力先}/_style/crosslinks.json があればそれ、無ければ同梱の assets/crosslinks.json（使わない初期値）
 * ボルトの判定: XLP_VAULT_ROOT の下、または上のどこかに .obsidian があるフォルダ
 *
 * CLI: node xlp-paths.js --print [--output-dir <dir>] [--neta-file <path>]
 *   解いた結果を JSON で出す。0=出力先が決まった / 1=決まらない / 2=引数の誤り
 */
const fs = require('fs');
const path = require('path');

const PLUGIN_ROOT = path.resolve(__dirname, '..', '..');
const CONFIG_PATH = path.join(PLUGIN_ROOT, 'skills', 'run-x-longpost-create', 'references', 'output-config.json');
const BUNDLED_STYLE_RULES = path.join(PLUGIN_ROOT, 'assets', 'style-rules-confirmed.json');
const BUNDLED_CROSSLINKS = path.join(PLUGIN_ROOT, 'assets', 'crosslinks.json');
const VAULT_TOKEN = '${XLP_VAULT_ROOT}';

const HINT = [
  '出力先ディレクトリを解決できません。次のどれかを設定してください:',
  '  XLP_OUTPUT_DIR   出力ディレクトリを直接指定',
  '  XLP_VAULT_ROOT   vault ルート（出力先は <root>/05_Project/X）',
  'または --output-dir <path> で直接指定してください（推測した既定値へは書きません）。',
].join('\n');

class XlpPathError extends Error {
  constructor(message) {
    super(message);
    this.name = 'XlpPathError';
    this.exitCode = 1;
  }
}

let cachedConfig = null;
function config() {
  if (cachedConfig === null) {
    cachedConfig = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));
  }
  return cachedConfig;
}

function nfc(p) {
  return String(p).normalize('NFC');
}

/** 空・未設定は null。相対で渡されたら cwd から解く */
function envPath(name, env = process.env) {
  const v = env[name];
  if (v === undefined || v === null || String(v).trim() === '') return null;
  return path.resolve(nfc(String(v).trim()));
}

function vaultRoot(env = process.env) {
  return envPath('XLP_VAULT_ROOT', env);
}

function requireVaultRoot(purpose, env = process.env) {
  const v = vaultRoot(env);
  if (!v) {
    throw new XlpPathError(`XLP_VAULT_ROOT が未設定のため ${purpose} の場所を決められません（推測したパスでは代用しません）。`);
  }
  return v;
}

/** output-config.json の paths.<key> を XLP_VAULT_ROOT で解く。未設定なら null */
function configPath(key, env = process.env) {
  const raw = (config().paths || {})[key];
  if (typeof raw !== 'string') throw new Error(`output-config.json に paths.${key} がありません`);
  if (!raw.startsWith(VAULT_TOKEN)) return path.resolve(nfc(raw));
  const v = vaultRoot(env);
  if (!v) return null;
  return path.join(v, nfc(raw.slice(VAULT_TOKEN.length)));
}

function outputDir(explicit, env = process.env) {
  if (explicit) return path.resolve(nfc(explicit));
  const o = envPath('XLP_OUTPUT_DIR', env);
  if (o) return o;
  const fromVault = configPath('outputDir', env);
  if (fromVault) return fromVault;
  throw new XlpPathError(HINT);
}

/** outputDir と同じ順番で解き、決まらなければ null（読むだけの用途で止めたくないとき） */
function tryOutputDir(explicit, env = process.env) {
  try {
    return outputDir(explicit, env);
  } catch (e) {
    if (e instanceof XlpPathError) return null;
    throw e;
  }
}

function styleDir(explicit, env = process.env) {
  return path.join(outputDir(explicit, env), '_style');
}

function reachDir(explicit, env = process.env) {
  return path.join(outputDir(explicit, env), '_reach');
}

function visualDir(explicit, env = process.env) {
  return path.join(outputDir(explicit, env), '_visual');
}

/** Obsidian の添付先（読み取り専用の扱い）。決まらなければ null。止めるかどうかは呼び出し側が決める */
function tryAttachmentDir(explicit, env = process.env) {
  if (explicit) return path.resolve(nfc(explicit));
  const a = envPath('XLP_ATTACHMENT_DIR', env);
  if (a) return a;
  return configPath('obsidianAttachmentDir', env);
}

function netaFile(explicit, env = process.env) {
  if (explicit) return path.resolve(nfc(explicit));
  const n = envPath('XLP_NETA_FILE', env);
  if (n) return n;
  const fromVault = configPath('netaFile', env);
  if (fromVault) return fromVault;
  throw new XlpPathError('00ネタのファイルを決められません。--neta-file か XLP_NETA_FILE か XLP_VAULT_ROOT を設定してください。');
}

/** 出力先の _style/ に name があればそちら、無ければ同梱品（2つを混ぜない） */
function styleFileOr(name, bundled, explicitOutputDir, env) {
  const d = tryOutputDir(explicitOutputDir, env);
  if (d) {
    const p = path.join(d, '_style', name);
    if (fs.existsSync(p)) return p;
  }
  return bundled;
}

/** 本人の指示。出力先の _style/ にあればそちら、無ければ同梱品 */
function styleRulesPath(explicitOutputDir, env = process.env) {
  return styleFileOr('style-rules-confirmed.json', BUNDLED_STYLE_RULES, explicitOutputDir, env);
}

/** 動画と問い合わせ先への案内の設定。出力先の _style/ にあればそちら、無ければ同梱品 */
function crosslinksPath(explicitOutputDir, env = process.env) {
  return styleFileOr('crosslinks.json', BUNDLED_CROSSLINKS, explicitOutputDir, env);
}

function realOrResolved(p) {
  const abs = path.resolve(nfc(p));
  try {
    return nfc(fs.realpathSync.native(abs));
  } catch (_) {
    return abs;
  }
}

function isInside(child, parent) {
  const rel = path.relative(realOrResolved(parent), realOrResolved(child));
  return rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel));
}

/**
 * dir がボルトの中ならボルトの根を返す。XLP_VAULT_ROOT の下か、上のどこかに .obsidian がある所。
 * 作業ファイル（.md）を置くフォルダの確認に使う（ボルトの同期が中間の .md を拾うため）。
 */
function findVaultRoot(dir, env = process.env) {
  const v = vaultRoot(env);
  if (v && isInside(dir, v)) return v;
  let d = realOrResolved(dir);
  for (;;) {
    if (fs.existsSync(path.join(d, '.obsidian'))) return d;
    const up = path.dirname(d);
    if (up === d) return null;
    d = up;
  }
}

function describe(opts = {}, env = process.env) {
  const out = {
    pluginRoot: PLUGIN_ROOT,
    vaultRoot: vaultRoot(env),
    outputDir: tryOutputDir(opts.outputDir, env),
  };
  out.styleDir = out.outputDir ? path.join(out.outputDir, '_style') : null;
  out.reachDir = out.outputDir ? path.join(out.outputDir, '_reach') : null;
  try {
    out.netaFile = netaFile(opts.netaFile, env);
  } catch (e) {
    if (!(e instanceof XlpPathError)) throw e;
    out.netaFile = null;
  }
  out.styleRules = styleRulesPath(opts.outputDir, env);
  out.styleRulesBundled = out.styleRules === BUNDLED_STYLE_RULES;
  out.crosslinks = crosslinksPath(opts.outputDir, env);
  out.crosslinksBundled = out.crosslinks === BUNDLED_CROSSLINKS;
  return out;
}

module.exports = {
  PLUGIN_ROOT,
  CONFIG_PATH,
  BUNDLED_STYLE_RULES,
  BUNDLED_CROSSLINKS,
  XlpPathError,
  vaultRoot,
  requireVaultRoot,
  configPath,
  outputDir,
  tryOutputDir,
  styleDir,
  reachDir,
  visualDir,
  tryAttachmentDir,
  netaFile,
  styleRulesPath,
  crosslinksPath,
  findVaultRoot,
  isInside,
  describe,
};

if (require.main === module) {
  const argv = process.argv.slice(2);
  const opts = {};
  let print = false;
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--print') print = true;
    else if (a === '--output-dir' && argv[i + 1]) opts.outputDir = argv[++i];
    else if (a === '--neta-file' && argv[i + 1]) opts.netaFile = argv[++i];
    else if (a === '-h' || a === '--help') {
      process.stdout.write('Usage: node xlp-paths.js --print [--output-dir <dir>] [--neta-file <path>]\n');
      process.exit(0);
    } else {
      process.stderr.write(`未知の引数: ${a}\n`);
      process.exit(2);
    }
  }
  if (!print) {
    process.stderr.write('--print を付けてください\n');
    process.exit(2);
  }
  const d = describe(opts);
  process.stdout.write(JSON.stringify(d, null, 2) + '\n');
  if (!d.outputDir) {
    process.stderr.write(HINT + '\n');
    process.exit(1);
  }
  process.exit(0);
}
