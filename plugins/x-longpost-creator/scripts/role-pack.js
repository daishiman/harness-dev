#!/usr/bin/env node
'use strict';
/**
 * role-pack.js
 *
 * assets/role-reading.json の役ごとの sections に当たる節を、正本のファイルから逐語で
 * 切り出して1本の .txt にまとめる（pack）。§5 の依頼文の雛形を fast-path-roles.md から見出しで
 * 切り出し、穴を埋めて1本の .txt にする（brief）。読む中身は1字も変えない。変わるのは渡し方だけ。
 * どの節を読むかの正本は assets/role-reading.json（fast-path-roles.md §6「役ごとに読むもの」はここを指す）、
 * 雛形の正本は fast-path-roles.md §5（雛形の本文はどこにも写さない）。ボルト版 3.31.0 で §2・§3・§5・§6 を
 * fast-path.md から fast-path-roles.md へ移した（番号と見出しはそのまま。ファイルは role-reading.json の fast_path.file）。
 * このスクリプトは中身の良し悪しを判定しない。
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js pack  --role <役> --out <pack-役.txt> [--formats 1,3,5,7] [--json <結果.json>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js brief --role <役> --vars <vars.json> --out <brief-役.txt>
 *                                   [--formats 1,3,5,7] [--pack <pack-役.txt>] [--json <結果.json>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js list  [--json <結果.json>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js selftest [--json <結果.json>]
 *   共通: --skill-dir <プラグインのフォルダ>（既定は lib/xlp-paths.js の PLUGIN_ROOT = このファイルの1つ上）、
 *         --config <role-reading.json>（既定は <プラグインのフォルダ>/assets/role-reading.json）
 *
 * <役> は role-reading.json の roles の id・label・aliases のどれか:
 *   style memo long-a themes debate posts post9 compass rv-match rv-reader rv2 rv3
 *   （ボルト版 3.31.0 でハッシュタグの役 hashtags を compass にまとめた。debate は 1.10.0 で足した賛否・問いかけ短文の役）
 *
 * pack:
 *   - 節は見出し行から、同じ深さかより浅い次の見出しの直前まで。コードフェンス（``` と ~~~）の
 *     中の # 行と YAML フロントマターは見出しに数えない。見出しは # の数まで含めて全文で照らす（NFC）
 *   - 見出しが無い・2回以上ある（under の中で）ときは 2
 *   - 節ごとに「===== 節 i/n | ファイル | 見出し | 行 | 字数 =====」の区切り行を前に置く。
 *     「=====」で始まる行は role-pack が足したもの。区切りの間は正本から逐語
 *   - 同じ行が2つの指定に当たるときは先の指定で1回だけ出し、後の指定は skipped に書く
 *   - 字数は改行を含むコードポイント数（[...s].length）。区切り行は数えない
 *   - 上限（role-reading.json の limit）を超えても rc は 0。結果 JSON の warn に書く
 *   - 結果 JSON（既定は <out>.result.json）に節・字数・WARN・正本の sha256・測定時刻を書く
 * brief:
 *   - fast-path-roles.md §5 の雛形を見出しで切り出し（その節の ```text のフェンスの中）、<> の穴を
 *     role-reading.json の templates の並びどおりに埋める。穴の数か名前が JSON と違えば 2
 *   - 値は vars.json（{"work": "<作業フォルダの絶対パス>", ...}）から取る。キーは role-reading.json の vars。
 *     既定値のあるキーは {work} などから作る。埋まらない穴が1つでもあれば 2
 *   - trailer_pack の雛形（書き手 5.1・5.2 と 5.7〜5.11）は pack も書く（既定は <work>/pack-<id>.txt）。
 *     雛形に「pack のパス」の穴があればそこに入れ、無ければ雛形の外に pack のパスを1行足す
 *   - 見直し役（5.3〜5.5）は pack の節を「決まりの抜粋」の穴に貼る（pack のファイルは作らない）
 *   - 雛形の無い役は 2。pack を使う
 *   - work_files に "must_exist": true が付いたファイル（見直し役が読む rv-target.txt・rv3-target.txt・rv2-target.txt）が無ければ 2。
 *     "fresh_check": true も付いていて、apply-review.js target の控え〔パス〕.src.json があれば、控えの file と transcript を
 *     今読んで sha256 を比べ、違う・読めなければ 2（作業ファイルが切り出した後に変わった）。控えが無ければ止めず、
 *     warn と標準出力の1行と結果 JSON の fresh_unchecked に「控えが無いので新しさを確かめていない」を出す。
 *     書き手の役の work_files には付けない（置き先がまだ無くても brief は作れる）。本文（雛形を埋めた文）は変えない
 * list:     役ごとの節の数・字数・上限・測った値を出す（--json に全部書く）
 * selftest: 今の正本で全部の役が pack できるか、§5 の雛形が全部見出しで見つかり穴が JSON と合うか、
 *           §2・§6 との突き合わせ、穴の名前と値の出どころが1対1か、合成のファイルでの終了コードを確かめる。
 *           一時ファイルは os.tmpdir() の下だけ
 *
 * 終了コード:
 *   0 = できた（WARN があっても 0。WARN は結果 JSON に書く）
 *   2 = 見出しが無い・2回以上ある、穴が埋まらない、引数がおかしい、ファイルを読めない・書けない、
 *       selftest の検査が1つでも通らない
 *
 * 書かないもの: .md のファイル（--out・--json・--pack に .md は渡せない）、プラグインのフォルダの中のファイル。
 * 置き先のフォルダは作らない（無ければ 2）。書いた後に読み直し、書いた中身と違えば 2。
 */

const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { spawnSync } = require('child_process');
const xlp = require('./lib/xlp-paths');

const USAGE = [
  '使い方:',
  '  node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js pack  --role <役> --out <pack-役.txt> [--formats 1,3,5,7] [--json <結果.json>]',
  '  node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js brief --role <役> --vars <vars.json> --out <brief-役.txt> [--formats ...] [--pack <pack.txt>] [--json <結果.json>]',
  '  node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js list  [--json <結果.json>]',
  '  node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js selftest [--json <結果.json>]',
  '  共通: [--skill-dir <プラグインのフォルダ>] [--config <role-reading.json>]',
  '終了コード: 0 = できた（WARN は結果 JSON に書く） / 2 = 見出しが無い・2回ある、穴が埋まらない、引数がおかしい、読めない・書けない',
  '',
].join('\n');

class PackError extends Error {}
function fail(msg) {
  throw new PackError(msg);
}

const nfc = (s) => String(s).normalize('NFC');
const countChars = (s) => [...s].length;
const HEADING_RE = /^(#{1,6})[ \t]+(.*?)[ \t]*$/;
const HOLE_SRC = '<([^<>\\n]+)>';
const SPEC_KINDS = ['whole', 'heading', 'from', 'row', 'paragraph', 'per_format', 'include_role'];
const HOLE_KINDS = ['var', 'by_role', 'paste', 'path', 'role_name', 'pack'];
const PASTE_KINDS = ['viewpoints', 'excerpt', 'kakikata', 'shinaikoto_kakikata'];

// 失敗したときに結果 JSON を書く先（pack・brief で決まった後だけ入る）
const state = { errorJson: null };

function jstNow() {
  const d = new Date(Date.now() + 9 * 3600 * 1000);
  return d.toISOString().replace(/\.\d{3}Z$/, '+09:00');
}

function seq(a, b) {
  const r = [];
  for (let i = a; i <= b; i++) r.push(i);
  return r;
}

function toRuns(nums) {
  const s = [...nums].sort((x, y) => x - y);
  const runs = [];
  for (const x of s) {
    const last = runs[runs.length - 1];
    if (last && x === last[1] + 1) last[1] = x;
    else runs.push([x, x]);
  }
  return runs;
}

function runsLabel(runs) {
  return runs.map(([a, b]) => (a === b ? `${a}` : `${a}〜${b}`)).join('・');
}

// ---------------------------------------------------------------- 引数

const COMMANDS = {
  pack: { allowed: ['role', 'out', 'json', 'formats', 'skill-dir', 'config'], required: ['role', 'out'] },
  brief: { allowed: ['role', 'vars', 'out', 'json', 'formats', 'pack', 'skill-dir', 'config'], required: ['role', 'vars', 'out'] },
  list: { allowed: ['json', 'skill-dir', 'config'], required: [] },
  selftest: { allowed: ['json', 'skill-dir', 'config'], required: [] },
};

function parseArgs(argv) {
  const res = { cmd: null, opts: {}, bad: [] };
  if (argv.length === 0) {
    res.bad.push('サブコマンドが無い');
    return res;
  }
  const [cmd, ...rest] = argv;
  if (cmd === 'help' || cmd === '--help' || cmd === '-h') {
    res.cmd = 'help';
    return res;
  }
  if (!COMMANDS[cmd]) {
    res.bad.push(`知らないサブコマンド: ${cmd}`);
    return res;
  }
  res.cmd = cmd;
  const spec = COMMANDS[cmd];
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    if (!a.startsWith('--')) {
      res.bad.push(`位置引数は受け付けない: ${a}`);
      continue;
    }
    let key = a.slice(2);
    let val;
    const eq = key.indexOf('=');
    if (eq >= 0) {
      val = key.slice(eq + 1);
      key = key.slice(0, eq);
    } else {
      const nx = rest[i + 1];
      if (nx === undefined || nx.startsWith('--')) {
        res.bad.push(`--${key} に値が無い`);
        continue;
      }
      val = nx;
      i++;
    }
    if (!spec.allowed.includes(key)) {
      res.bad.push(`${cmd} では使えないオプション: --${key}`);
      continue;
    }
    if (Object.prototype.hasOwnProperty.call(res.opts, key)) {
      res.bad.push(`--${key} が2回ある`);
      continue;
    }
    if (val === '') {
      res.bad.push(`--${key} の値が空`);
      continue;
    }
    res.opts[key] = val;
  }
  for (const r of spec.required) {
    if (!Object.prototype.hasOwnProperty.call(res.opts, r)) res.bad.push(`--${r} が要る`);
  }
  return res;
}

// ---------------------------------------------------------------- 設定

function loadConfig(p) {
  let raw;
  try {
    raw = fs.readFileSync(p, 'utf8');
  } catch (e) {
    fail(`設定を読めない: ${p}（${e.code || e.message}）`);
  }
  let cfg;
  try {
    cfg = JSON.parse(raw);
  } catch (e) {
    fail(`設定の JSON が壊れている: ${p}（${e.message}）`);
  }
  validateConfig(cfg);
  return cfg;
}

function validateConfig(cfg) {
  const p = [];
  if (!cfg || typeof cfg !== 'object' || Array.isArray(cfg)) fail('設定が {} の形でない');
  if (!cfg.fast_path || typeof cfg.fast_path.file !== 'string') p.push('fast_path.file が無い');
  const vars = cfg.vars && typeof cfg.vars === 'object' ? cfg.vars : null;
  if (!vars) p.push('vars が {} の形でない');
  const tpls = cfg.templates && typeof cfg.templates === 'object' ? cfg.templates : {};
  for (const [k, t] of Object.entries(tpls)) {
    if (typeof t.heading !== 'string') p.push(`templates.${k}.heading が無い`);
    if (!Array.isArray(t.holes)) {
      p.push(`templates.${k}.holes が配列でない`);
      continue;
    }
    t.holes.forEach((h, i) => {
      const where = `templates.${k}.holes[${i}]（${h.label}）`;
      if (typeof h.label !== 'string' || h.label === '') p.push(`${where} の label が無い`);
      const kinds = HOLE_KINDS.filter((x) => h[x] !== undefined);
      if (kinds.length !== 1) p.push(`${where} の値の出どころが${kinds.length}個（1個にする）`);
      if (h.var !== undefined && vars && !vars[h.var]) p.push(`${where} の var「${h.var}」が vars に無い`);
      if (h.paste !== undefined && !PASTE_KINDS.includes(h.paste)) p.push(`${where} の paste「${h.paste}」を知らない`);
      if (h.pack !== undefined && !t.trailer_pack) p.push(`${where} は pack の穴だが templates.${k} の trailer_pack が true でない（pack を書かない雛形に pack のパスは置けない）`);
    });
    if (t.holes.filter((h) => h.reply).length > 1) p.push(`templates.${k} に reply の穴が2つ以上ある`);
  }
  if (!Array.isArray(cfg.roles) || cfg.roles.length === 0) p.push('roles が空');
  const ids = new Set();
  for (const r of cfg.roles || []) {
    if (typeof r.id !== 'string' || r.id === '') {
      p.push('id の無い役がある');
      continue;
    }
    if (ids.has(r.id)) p.push(`役の id が重なる: ${r.id}`);
    ids.add(r.id);
    if (typeof r.label !== 'string' || r.label === '') p.push(`役 ${r.id} の label が無い`);
    if (r.template != null && !tpls[r.template]) p.push(`役 ${r.id} の template「${r.template}」が templates に無い`);
    if (!Array.isArray(r.sections) || r.sections.length === 0) p.push(`役 ${r.id} の sections が空`);
    (r.sections || []).forEach((s, i) => {
      const where = `役 ${r.id} の sections[${i}]`;
      const kinds = SPEC_KINDS.filter((x) => s[x] !== undefined);
      if (kinds.length !== 1) p.push(`${where} の形が${kinds.length}個（${SPEC_KINDS.join('・')} のどれか1個にする）`);
      if (s.include_role === undefined && typeof s.file !== 'string') p.push(`${where} に file が無い`);
      if (s.from !== undefined && typeof s.to !== 'string') p.push(`${where} の from に to が無い`);
      if (s.row !== undefined && (!s.row || !s.row.in || !s.row.cell)) p.push(`${where} の row に in と cell が要る`);
      if (s.paragraph !== undefined && (!s.paragraph || !s.paragraph.in || !s.paragraph.prefix)) p.push(`${where} の paragraph に in と prefix が要る`);
      if (s.per_format !== undefined && (!s.per_format || !s.per_format.parent_re || !s.per_format.heading || !s.per_format.parent_depth)) {
        p.push(`${where} の per_format に parent_depth・parent_re・heading が要る`);
      }
      if (s.exclude !== undefined && !Array.isArray(s.exclude)) p.push(`${where} の exclude は配列にする`);
    });
    (r.work_files || []).forEach((w, i) => {
      if (!w.var && !w.path) p.push(`役 ${r.id} の work_files[${i}] に var か path が要る`);
      if (w.var && vars && !vars[w.var]) p.push(`役 ${r.id} の work_files[${i}] の var「${w.var}」が vars に無い`);
      for (const k of ['must_exist', 'fresh_check']) {
        if (w[k] !== undefined && typeof w[k] !== 'boolean') p.push(`役 ${r.id} の work_files[${i}] の ${k} は true か false にする`);
      }
    });
    if (r.limit != null && !(Number.isInteger(r.limit) && r.limit > 0)) p.push(`役 ${r.id} の limit は正の整数か null`);
  }
  for (const r of cfg.roles || []) {
    for (const s of r.sections || []) {
      if (s.include_role !== undefined && !ids.has(s.include_role)) p.push(`役 ${r.id} の include_role「${s.include_role}」が roles に無い`);
    }
  }
  if (p.length) fail(`role-reading.json の形がおかしい: ${p.join(' / ')}`);
}

function makeContext(opts) {
  const sk = path.resolve(opts['skill-dir'] || xlp.PLUGIN_ROOT);
  const cfgPath = path.resolve(opts.config || path.join(sk, 'assets', 'role-reading.json'));
  const cfg = loadConfig(cfgPath);
  const cache = new Map();
  return {
    sk,
    cfgPath,
    cfg,
    doc(rel) {
      if (cache.has(rel)) return cache.get(rel);
      const abs = path.resolve(sk, rel);
      if (!abs.startsWith(sk + path.sep)) fail(`プラグインのフォルダの外のファイルは読まない: ${rel}`);
      const d = parseDoc(rel, abs);
      cache.set(rel, d);
      return d;
    },
  };
}

// ---------------------------------------------------------------- 文書と見出し

function parseDoc(rel, abs) {
  let content;
  try {
    content = fs.readFileSync(abs, 'utf8');
  } catch (e) {
    fail(`読めない: ${rel}（${e.code || e.message}）`);
  }
  const finalNl = content.endsWith('\n');
  const lines = content.split('\n');
  if (finalNl) lines.pop();
  const n = lines.length;
  const plain = lines.map((l) => l.replace(/\r$/, ''));
  const skip = new Array(n + 2).fill(false); // 1始まり。フェンスとフロントマターの行
  const headings = [];
  const fences = [];
  let start = 0;
  if (n > 0 && plain[0] === '---') {
    for (let j = 1; j < n; j++) {
      if (plain[j] === '---' || plain[j] === '...') {
        start = j + 1;
        break;
      }
    }
    for (let j = 0; j < start; j++) skip[j + 1] = true;
  }
  let fence = null;
  for (let j = start; j < n; j++) {
    const t = plain[j];
    const ln = j + 1;
    if (fence) {
      skip[ln] = true;
      const m = t.match(/^[ \t]*(`{3,}|~{3,})[ \t]*$/);
      if (m && m[1][0] === fence.ch && m[1].length >= fence.len) {
        fence.close = ln;
        fence = null;
      }
      continue;
    }
    const fm = t.match(/^[ \t]*(`{3,}|~{3,})(.*)$/);
    if (fm && !(fm[1][0] === '`' && fm[2].includes('`'))) {
      fence = { open: ln, close: null, ch: fm[1][0], len: fm[1].length, info: fm[2].trim() };
      fences.push(fence);
      skip[ln] = true;
      continue;
    }
    const hm = t.match(HEADING_RE);
    if (hm) headings.push({ line: ln, depth: hm[1].length, text: hm[2], ntext: nfc(hm[2]) });
  }
  const sha256 = crypto.createHash('sha256').update(content, 'utf8').digest('hex');
  return { rel, abs, content, lines, plain, n, finalNl, skip, headings, fences, sha256, chars: countChars(content) };
}

function runText(doc, a, b) {
  const t = doc.lines.slice(a - 1, b).join('\n');
  return b === doc.n && !doc.finalNl ? t : `${t}\n`;
}

function sectionEnd(doc, h) {
  for (const x of doc.headings) {
    if (x.line > h.line && x.depth <= h.depth) return x.line - 1;
  }
  return doc.n;
}

function parseHeadingSpec(spec) {
  const m = String(spec).match(HEADING_RE);
  if (!m) fail(`見出しは # から書く: ${spec}`);
  return { depth: m[1].length, ntext: nfc(m[2]) };
}

function findHeading(doc, spec, range) {
  const p = parseHeadingSpec(spec);
  const a = range ? range[0] : 1;
  const b = range ? range[1] : doc.n;
  const hits = doc.headings.filter((h) => h.depth === p.depth && h.ntext === p.ntext && h.line >= a && h.line <= b);
  if (hits.length === 0) {
    const near = doc.headings.filter((h) => h.ntext === p.ntext).map((h) => `${'#'.repeat(h.depth)} が ${h.line}行`);
    fail(`見出しが無い: ${doc.rel}「${spec}」${range ? `（${a}〜${b}行の中）` : ''}${near.length ? `。深さ違いの同名: ${near.join('、')}` : ''}`);
  }
  if (hits.length > 1) {
    fail(`見出しが${hits.length}回ある: ${doc.rel}「${spec}」（${hits.map((h) => h.line).join('・')}行）。under で親の節を指定する`);
  }
  return hits[0];
}

function sectionRange(doc, spec, range) {
  const h = findHeading(doc, spec, range);
  return { h, a: h.line, b: sectionEnd(doc, h) };
}

function scopeOf(doc, s) {
  if (!s.under) return null;
  const r = sectionRange(doc, s.under);
  return [r.a, r.b];
}

function splitCells(line) {
  let t = line.trim();
  if (t.startsWith('|')) t = t.slice(1);
  if (t.endsWith('|')) t = t.slice(0, -1);
  return t.split('|').map((c) => c.trim());
}

function isSepRow(line) {
  const cells = splitCells(line);
  return cells.length > 0 && cells.every((c) => /^:?-+:?$/.test(c));
}

// 範囲の中の表（フェンスの外の | で始まる行のまとまりで、2行目が区切り行のもの）
function tablesIn(doc, a, b) {
  const blocks = [];
  let cur = null;
  for (let ln = a; ln <= b; ln++) {
    const t = doc.plain[ln - 1];
    if (!doc.skip[ln] && t.trim().startsWith('|')) {
      if (!cur) {
        cur = [];
        blocks.push(cur);
      }
      cur.push(ln);
    } else cur = null;
  }
  return blocks
    .filter((tb) => tb.length >= 2 && isSepRow(doc.plain[tb[1] - 1]))
    .map((tb) => ({ header: tb[0], sep: tb[1], rows: tb.slice(2) }));
}

function formatParents(doc, pf) {
  let re;
  try {
    re = new RegExp(pf.parent_re);
  } catch (e) {
    fail(`per_format の parent_re が正規表現として読めない: ${pf.parent_re}`);
  }
  const parents = [];
  for (const h of doc.headings) {
    if (h.depth !== pf.parent_depth) continue;
    const m = h.ntext.match(re);
    if (m) parents.push({ h, num: Number(m[1]), name: nfc(m[2] || '') });
  }
  if (parents.length === 0) fail(`型の見出しが無い: ${doc.rel}（${'#'.repeat(pf.parent_depth)} ${pf.parent_re}）`);
  const nums = parents.map((p) => p.num);
  if (new Set(nums).size !== nums.length) fail(`型の番号が重なっている: ${doc.rel}（${nums.join('・')}）`);
  return parents;
}

function parseFormats(str) {
  if (str == null) return null;
  const toks = nfc(String(str))
    .split(/[,、，・\s]+/)
    .map((t) => t.trim())
    .filter(Boolean);
  if (toks.length === 0) fail('formats が空');
  return toks;
}

function selectFormats(parents, toks, doc) {
  if (!toks) {
    fail(`型が決まっていない: ${doc.rel} の「特徴」はテーマ割りで決めた型だけを入れる。--formats（brief では vars の formats でもよい）に番号か型名を渡す（例 1,3,5,7）`);
  }
  const out = [];
  const seen = new Set();
  for (const t of toks) {
    const k = t.normalize('NFKC');
    const m = k.match(/^(?:パターン)?(\d+)$/);
    const hit = m
      ? parents.filter((p) => p.num === Number(m[1]))
      : parents.filter((p) => p.name === nfc(t) || nfc(`パターン${p.num}: ${p.name}`) === nfc(t));
    if (hit.length !== 1) {
      fail(`型が${hit.length === 0 ? '見つからない' : '2つ以上に当たる'}: ${t}（あるのは ${parents.map((p) => `${p.num}:${p.name}`).join('、')}）`);
    }
    if (!seen.has(hit[0].num)) {
      seen.add(hit[0].num);
      out.push(hit[0]);
    }
  }
  return out;
}

// 1つの指定から、節（行番号の並び）を作る。per_format だけは型の数だけ返す
function buildSpec(ctx, s, formatToks) {
  const doc = ctx.doc(s.file);
  const scope = scopeOf(doc, s);
  const under = s.under ? `「${s.under}」の中の` : '';
  if (s.whole) return [{ label: '全文', lines: seq(1, doc.n) }];
  if (s.heading) {
    const r = sectionRange(doc, s.heading, scope);
    let lines = seq(r.a, r.b);
    const ex = [];
    for (const e of s.exclude || []) {
      const er = sectionRange(doc, e, [r.a, r.b]);
      if (er.a === r.a) fail(`exclude が節そのものになっている: ${doc.rel}「${e}」`);
      const drop = new Set(seq(er.a, er.b));
      lines = lines.filter((x) => !drop.has(x));
      ex.push(`「${e}」`);
    }
    return [{ label: `${under}「${s.heading}」${ex.length ? `（${ex.join('')}は除く）` : ''}`, lines }];
  }
  if (s.from) {
    const f = sectionRange(doc, s.from, scope);
    const t = sectionRange(doc, s.to, scope);
    if (t.a < f.a) fail(`to が from より前にある: ${doc.rel}「${s.from}」（${f.a}行）〜「${s.to}」（${t.a}行）`);
    return [{ label: `${under}「${s.from}」〜「${s.to}」の終わり`, lines: seq(f.a, Math.max(f.b, t.b)) }];
  }
  if (s.row) {
    const r = sectionRange(doc, s.row.in, scope);
    const key = nfc(s.row.cell);
    const hits = [];
    for (const tb of tablesIn(doc, r.a, r.b)) {
      for (const ln of tb.rows) {
        if (splitCells(doc.plain[ln - 1]).some((c) => nfc(c) === key)) hits.push({ tb, ln });
      }
    }
    if (hits.length !== 1) {
      fail(`表の行が${hits.length === 0 ? '無い' : `${hits.length}行ある（${hits.map((x) => x.ln).join('・')}行）`}: ${doc.rel}「${s.row.in}」の表で、欄が「${s.row.cell}」の行`);
    }
    const { tb, ln } = hits[0];
    const lines = s.row.with_header ? [tb.header, tb.sep, ln] : [ln];
    return [{ label: `${under}「${s.row.in}」の表の「${s.row.cell}」の行${s.row.with_header ? '（表の見出し行と区切り行を添える）' : ''}`, lines }];
  }
  if (s.paragraph) {
    const r = sectionRange(doc, s.paragraph.in, scope);
    const pre = nfc(s.paragraph.prefix);
    const hits = seq(r.a, r.b).filter((ln) => !doc.skip[ln] && nfc(doc.plain[ln - 1]).startsWith(pre));
    if (hits.length !== 1) {
      fail(`段落が${hits.length === 0 ? '無い' : `${hits.length}か所ある（${hits.join('・')}行）`}: ${doc.rel}「${s.paragraph.in}」の中で「${s.paragraph.prefix}」で始まる行`);
    }
    let e = hits[0];
    while (e + 1 <= r.b && doc.plain[e].trim() !== '' && !HEADING_RE.test(doc.plain[e]) && !doc.skip[e + 1]) e++;
    return [{ label: `${under}「${s.paragraph.in}」の「${s.paragraph.prefix}」で始まる段落`, lines: seq(hits[0], e) }];
  }
  if (s.per_format) {
    const pf = s.per_format;
    const parents = formatParents(doc, pf);
    return selectFormats(parents, formatToks, doc).map((p) => {
      const pr = [p.h.line, sectionEnd(doc, p.h)];
      const r = sectionRange(doc, pf.heading, pr);
      return {
        label: `「${'#'.repeat(p.h.depth)} ${p.h.text}」の「${pf.heading}」`,
        lines: seq(r.a, r.b),
        format: { num: p.num, name: p.name },
      };
    });
  }
  return fail(`節の指定の形が分からない: ${JSON.stringify(s)}`);
}

// ---------------------------------------------------------------- 役と pack

function findRole(cfg, key) {
  const k = nfc(key);
  const hits = cfg.roles.filter((r) => nfc(r.id) === k || nfc(r.label) === k || (r.aliases || []).some((a) => nfc(a) === k));
  if (hits.length !== 1) {
    fail(`役が${hits.length ? '2つ以上に当たる' : '無い'}: ${key}（あるのは ${cfg.roles.map((r) => r.id).join(' ')}）`);
  }
  return hits[0];
}

function roleById(cfg, id) {
  const r = cfg.roles.find((x) => x.id === id);
  if (!r) fail(`役が無い: ${id}`);
  return r;
}

function expandRole(cfg, role, stack = []) {
  if (stack.includes(role.id)) fail(`include_role が循環している: ${[...stack, role.id].join(' → ')}`);
  const out = [];
  for (const s of role.sections) {
    if (s.include_role !== undefined) {
      for (const x of expandRole(cfg, roleById(cfg, s.include_role), [...stack, role.id])) {
        out.push({ spec: x.spec, via: x.via || s.include_role });
      }
    } else out.push({ spec: s, via: null });
  }
  return out;
}

function perFormatSpec(cfg, role) {
  const x = expandRole(cfg, role).find((it) => it.spec.per_format);
  return x ? x.spec : null;
}

function allFormatToks(ctx, role) {
  const s = perFormatSpec(ctx.cfg, role);
  if (!s) return null;
  return formatParents(ctx.doc(s.file), s.per_format).map((p) => String(p.num));
}

function buildPack(ctx, role, formatToks) {
  const items = expandRole(ctx.cfg, role);
  const covered = new Map(); // ファイル → (行 → 節の番号)
  const touched = new Set();
  const sections = [];
  const skipped = [];
  let formatsUsed = null;
  for (const it of items) {
    const s = it.spec;
    const built = buildSpec(ctx, s, formatToks);
    const doc = ctx.doc(s.file);
    touched.add(doc.rel);
    if (s.per_format) formatsUsed = built.map((b) => b.format);
    if (!covered.has(doc.rel)) covered.set(doc.rel, new Map());
    const cov = covered.get(doc.rel);
    for (const b of built) {
      const fresh = b.lines.filter((x) => !cov.has(x));
      if (fresh.length === 0) {
        skipped.push({
          file: doc.rel,
          label: b.label,
          as_written: s.as_written || null,
          via: it.via,
          covered_by: [...new Set(b.lines.map((x) => cov.get(x)))],
        });
        continue;
      }
      const index = sections.length + 1;
      for (const x of fresh) cov.set(x, index);
      const runs = toRuns(fresh);
      const text = runs.map(([a, z]) => runText(doc, a, z)).join('');
      sections.push({
        index,
        file: doc.rel,
        label: b.label,
        runs,
        chars: countChars(text),
        partial: fresh.length !== b.lines.length,
        as_written: s.as_written || null,
        via: it.via,
        format: b.format || null,
        text,
      });
    }
  }
  const sources = [...touched].map((rel) => {
    const d = ctx.doc(rel);
    return { file: rel, sha256: d.sha256, lines: d.n, chars: d.chars };
  });
  return {
    role,
    sections,
    skipped,
    formatsUsed,
    chars_body: sections.reduce((a, s) => a + s.chars, 0),
    sources,
  };
}

function renderSections(pack) {
  const n = pack.sections.length;
  return pack.sections
    .map((s) => {
      const head = `===== 節 ${s.index}/${n} | ${s.file} | ${s.label} | ${runsLabel(s.runs)}行 | ${s.chars}字${s.partial ? ' | 前の節と重なる行を除いた残り' : ''} =====`;
      return `${head}\n${s.text.endsWith('\n') ? s.text : `${s.text}\n`}`;
    })
    .join('');
}

function workFilesLabel(role) {
  return (role.work_files || []).map((w) => `${w.as_written}（${w.var ? `vars の ${w.var}` : w.path}）`);
}

function renderPack(pack) {
  const r = pack.role;
  const limit = r.limit || null;
  const head = [];
  head.push(`===== role-pack: ${r.id}（${r.label}） | ${pack.sections.length}節 | 本文 ${pack.chars_body}字${limit ? ` | 上限 ${limit}字` : ''} =====`);
  head.push(`===== 出典: assets/role-reading.json の役「${r.id}」（${r.label}）の sections =====`);
  head.push('===== 「=====」で始まる行は role-pack が足した区切り。区切りと区切りの間は、正本のファイルから1字も変えずに切り出したもの =====');
  if (pack.formatsUsed) {
    head.push(`===== 型の「特徴」は次の型の分だけ入れた: ${pack.formatsUsed.map((f) => `${f.num}:${f.name}`).join('、')} =====`);
  }
  const wf = workFilesLabel(r);
  if (wf.length) head.push(`===== 入れていない作業フォルダのファイル（実行中にできるもの）: ${wf.join('、')} =====`);
  for (const k of pack.skipped) {
    head.push(`===== 重なるので入れなかった指定: ${k.file} ${k.label}（節 ${k.covered_by.join('・')} に入っている） =====`);
  }
  return `${head.join('\n')}\n${renderSections(pack)}===== role-pack ここまで =====\n`;
}

function packSummary(pack) {
  const r = pack.role;
  const limit = r.limit || null;
  const warn = [];
  if (limit && pack.chars_body > limit) {
    warn.push(`WARN 字数が上限を超えた: 本文 ${pack.chars_body}字 > 上限 ${limit}字（role-reading.json の ${r.id}）`);
  }
  return {
    role: { id: r.id, label: r.label, as_written: r.as_written || null },
    section_count: pack.sections.length,
    sections: pack.sections.map((s) => ({
      index: s.index,
      file: s.file,
      label: s.label,
      lines: runsLabel(s.runs),
      chars: s.chars,
      partial: s.partial,
      as_written: s.as_written,
      via: s.via,
      format: s.format,
    })),
    headings_included: pack.sections.map((s) => `${s.file} ${s.label}${s.partial ? '（重なる行を除いた残り）' : ''}`),
    skipped: pack.skipped,
    chars_body: pack.chars_body,
    limit,
    measured: r.measured == null ? null : r.measured,
    warn,
    formats: pack.formatsUsed,
    work_files_not_included: (r.work_files || []).map((w) => ({ as_written: w.as_written, var: w.var || null, path: w.path || null })),
    sources: pack.sources,
  };
}

// ---------------------------------------------------------------- 書き出し

function checkOutPath(ctx, p, what) {
  const abs = path.resolve(String(p));
  if (/\.md$/i.test(abs)) fail(`${what} に .md は使わない（Obsidian が取り込んで消すため .txt か .json にする）: ${p}`);
  if (abs === ctx.sk || abs.startsWith(ctx.sk + path.sep)) fail(`${what} をプラグインのフォルダの中には書かない: ${p}`);
  const dir = path.dirname(abs);
  let st = null;
  try {
    st = fs.statSync(dir);
  } catch (_) {
    st = null;
  }
  if (!st || !st.isDirectory()) fail(`${what} の置き先のフォルダが無い（作らない）: ${dir}`);
  return abs;
}

function writeVerified(abs, text, what) {
  try {
    fs.writeFileSync(abs, text, 'utf8');
  } catch (e) {
    fail(`${what} を書けない: ${abs}（${e.code || e.message}）`);
  }
  let back;
  try {
    back = fs.readFileSync(abs, 'utf8');
  } catch (e) {
    fail(`${what} を書いた後に読み直せない: ${abs}（${e.code || e.message}）`);
  }
  if (back !== text) fail(`${what} を読み直したら、書いた中身と違う: ${abs}`);
}

function writeJson(abs, obj) {
  writeVerified(abs, `${JSON.stringify(obj, null, 2)}\n`, '結果 JSON');
}

function safeJsonPath(ctx, opts) {
  try {
    const out = opts.out ? path.resolve(opts.out) : null;
    const p = opts.json || (out ? `${out}.result.json` : null);
    return p ? checkOutPath(ctx, p, '--json') : null;
  } catch (_) {
    return null;
  }
}

// ---------------------------------------------------------------- pack

function doPack(ctx, opts) {
  const role = findRole(ctx.cfg, opts.role);
  const outAbs = checkOutPath(ctx, opts.out, '--out');
  const jsonAbs = checkOutPath(ctx, opts.json || `${outAbs}.result.json`, '--json');
  if (jsonAbs === outAbs) fail('--out と --json が同じパス');
  const toks = parseFormats(opts.formats);
  const pack = buildPack(ctx, role, toks);
  const text = renderPack(pack);
  writeVerified(outAbs, text, 'pack');
  const res = { ok: true, rc: 0, command: 'pack', out: outAbs, chars_pack: countChars(text), ...packSummary(pack) };
  if (toks && !pack.formatsUsed) res.warn.push('WARN --formats を渡したが、この役は型の「特徴」を読まないので使わなかった');
  res.config = ctx.cfgPath;
  res.measured_at = jstNow();
  writeJson(jsonAbs, res);
  return { res, jsonAbs };
}

// ---------------------------------------------------------------- brief

function readVars(p) {
  let raw;
  try {
    raw = fs.readFileSync(path.resolve(p), 'utf8');
  } catch (e) {
    fail(`vars を読めない: ${p}（${e.code || e.message}）`);
  }
  let v;
  try {
    v = JSON.parse(raw);
  } catch (e) {
    fail(`vars の JSON が壊れている: ${p}（${e.message}）`);
  }
  if (!v || typeof v !== 'object' || Array.isArray(v)) fail('vars は {"キー": "値"} の形にする');
  return v;
}

function makeResolver(cfg, vars, role) {
  const used = new Set();
  const defaults = {};
  const missing = new Map();
  const bad = [];
  const memo = new Map();
  function get(key, stack = []) {
    if (key === 'role_name') {
      if (!role.short_name) {
        missing.set('role_name', `役 ${role.id} に short_name が無い`);
        return null;
      }
      return role.short_name;
    }
    if (memo.has(key)) return memo.get(key);
    if (stack.includes(key)) fail(`vars の既定値が循環している: ${[...stack, key].join(' → ')}`);
    const def = cfg.vars[key];
    if (!def) fail(`role-reading.json の vars に無いキー: ${key}`);
    let val = null;
    if (Object.prototype.hasOwnProperty.call(vars, key)) {
      const raw = vars[key];
      if (typeof raw !== 'string' && typeof raw !== 'number') bad.push(`${key}: 文字列か数で渡す`);
      else {
        const s = String(raw);
        if (s.trim() === '') bad.push(`${key}: 空`);
        else if (/[\r\n]/.test(s)) bad.push(`${key}: 改行を入れない`);
        else if (new RegExp(HOLE_SRC).test(s)) bad.push(`${key}: <> の穴が残っている（${s}）`);
        else {
          val = s;
          used.add(key);
        }
      }
    } else if (typeof def.default === 'string') {
      val = interp(def.default, [...stack, key]);
      if (val !== null) defaults[key] = val;
    } else missing.set(key, def.what || '');
    memo.set(key, val);
    return val;
  }
  function interp(tmpl, stack = []) {
    let ok = true;
    const s = tmpl.replace(/\{([A-Za-z_]\w*)\}/g, (m, k) => {
      const v = get(k, stack);
      if (v === null) {
        ok = false;
        return m;
      }
      return v;
    });
    return ok ? s : null;
  }
  return { get, interp, used, defaults, missing, bad };
}

function extractTemplate(ctx, key) {
  const tpl = ctx.cfg.templates[key];
  if (!tpl) fail(`雛形が role-reading.json に無い: ${key}`);
  const fp = ctx.doc(ctx.cfg.fast_path.file);
  const r = sectionRange(fp, tpl.heading);
  const fences = fp.fences.filter((f) => f.open > r.a && f.open <= r.b && f.info === 'text');
  if (fences.length !== 1) fail(`雛形のフェンス（\`\`\`text）が${fences.length}個ある: ${fp.rel}「${tpl.heading}」（1個のはず）`);
  const f = fences[0];
  if (!f.close || f.close > r.b) fail(`雛形のフェンスが節の中で閉じていない: ${fp.rel}「${tpl.heading}」（${f.open}行）`);
  const body = [];
  for (let ln = f.open + 1; ln < f.close; ln++) body.push({ ln, text: fp.lines[ln - 1] });
  const holes = [];
  for (const b of body) {
    const re = new RegExp(HOLE_SRC, 'g');
    let m;
    while ((m = re.exec(b.text))) holes.push({ ln: b.ln, start: m.index, end: m.index + m[0].length, label: m[1] });
  }
  const want = tpl.holes.map((h) => nfc(h.label));
  const got = holes.map((h) => nfc(h.label));
  if (want.length !== got.length || want.some((w, i) => w !== got[i])) {
    let i = 0;
    while (i < Math.max(want.length, got.length) && want[i] === got[i]) i++;
    fail(
      `雛形の穴が role-reading.json と合わない: ${fp.rel}「${tpl.heading}」。雛形は${got.length}個・JSON は${want.length}個。` +
        `${i + 1}番目が 雛形「${got[i] === undefined ? '(無い)' : got[i]}」${holes[i] ? `（${holes[i].ln}行）` : ''} / JSON「${want[i] === undefined ? '(無い)' : want[i]}」`,
    );
  }
  return { tpl, fp, heading: r.h, fence: f, body, holes };
}

function reviewParts(ctx) {
  const c = ctx.cfg.fast_path;
  const fp = ctx.doc(c.file);
  const r = sectionRange(fp, c.review_heading);
  const tbs = tablesIn(fp, r.a, r.b).filter((t) => nfc(fp.plain[t.header - 1].trim()) === nfc(c.viewpoint_header));
  if (tbs.length !== 1) fail(`観点の表（${c.viewpoint_header}）が${fp.rel}「${c.review_heading}」に${tbs.length}個ある（1個のはず）`);
  const tb = tbs[0];
  const rows = new Map();
  for (const ln of tb.rows) {
    const m = splitCells(fp.plain[ln - 1])[0].match(/^\(([a-z])\)$/);
    if (!m) fail(`観点の表の行の記号が読めない: ${fp.rel} ${ln}行`);
    if (rows.has(m[1])) fail(`観点 (${m[1]}) が2行ある: ${fp.rel}`);
    rows.set(m[1], { ln, text: fp.lines[ln - 1] });
  }
  const kk = seq(r.a, r.b).filter((ln) => !fp.skip[ln] && fp.lines[ln - 1].startsWith(c.kakikata_prefix));
  if (kk.length !== 1) fail(`「${c.kakikata_prefix}」で始まる行が${fp.rel}「${c.review_heading}」に${kk.length}行ある（1行のはず）`);
  const text = fp.lines.slice(r.a - 1, r.b).join('\n');
  return {
    fp,
    range: r,
    text,
    header: fp.lines[tb.header - 1],
    sep: fp.lines[tb.sep - 1],
    headerLn: tb.header,
    rows,
    kakikata: fp.lines[kk[0] - 1].slice(c.kakikata_prefix.length),
    kakikataLn: kk[0],
  };
}

function shinaikotoLine(ctx) {
  const c = ctx.cfg.fast_path;
  const T = extractTemplate(ctx, c.shinaikoto_template);
  const hits = T.body.filter((b) => b.text.startsWith(c.shinaikoto_prefix));
  if (hits.length !== 1) fail(`雛形 ${c.shinaikoto_template} に「${c.shinaikoto_prefix}」で始まる行が${hits.length}行ある（1行のはず）`);
  return { text: hits[0].text, ln: hits[0].ln };
}

/** fast-path-roles §6 の本文（役ごとに読むものの正本は role-reading.json。§6 はここを指すだけ） */
function readingSection(ctx) {
  const c = ctx.cfg.fast_path;
  const fp = ctx.doc(c.file);
  const r = sectionRange(fp, c.reading_heading);
  return { fp, range: r, text: nfc(fp.lines.slice(r.a - 1, r.b).join('\n')), tables: tablesIn(fp, r.a, r.b) };
}

// apply-review.js target が書く控えの名前（書いたファイルの名前に足す。apply-review.js の TARGET_CONTROL_EXT と同じ）
const TARGET_CONTROL_EXT = '.src.json';
const FRESH_UNCHECKED = '控えが無いので新しさを確かめていない';

/**
 * work_files の must_exist・fresh_check を確かめる（brief だけ。判定はファイルがあるかと sha256 が合うかだけ）。
 *   must_exist:  ファイルが無い・通常のファイルでない → bad
 *   fresh_check: 〔パス〕.src.json があれば、控えの file（と transcript）を今読んで sha256 を比べる。違う・読めない → bad。
 *                控えが無ければ止めず warn と unchecked に入れる。ファイル自体が無い（must_exist なし）ときは見ない
 */
function checkWorkFiles(workFiles) {
  const out = { bad: [], warn: [], unchecked: [], checks: [] };
  const hash = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
  for (const w of workFiles) {
    if (!w.must_exist && !w.fresh_check) continue;
    const abs = path.resolve(String(w.path));
    let st = null;
    try {
      st = fs.statSync(abs);
    } catch (_) {
      // 無い
    }
    const isFile = !!st && st.isFile();
    const c = { as_written: w.as_written, path: abs, must_exist: w.must_exist, fresh_check: w.fresh_check, exists: isFile, fresh: null };
    out.checks.push(c);
    if (!isFile) {
      if (w.must_exist) out.bad.push(`${abs} が無い${st ? '（通常のファイルでない）' : ''}。先に apply-review.js target を回す（rv2-target.txt は apply が書く。apply で当てた指摘が0件の回は apply が消すので、target --zero-round で書く）`);
      continue;
    }
    if (!w.fresh_check) continue;
    const ctl = abs + TARGET_CONTROL_EXT;
    if (!fs.existsSync(ctl)) {
      c.fresh = 'no_control';
      out.unchecked.push(abs);
      out.warn.push(`WARN ${abs}: ${FRESH_UNCHECKED}（${ctl} が無い）`);
      continue;
    }
    const changed = (why) => {
      c.fresh = 'changed';
      out.bad.push(`${abs} を切り出した後に作業ファイルが変わった。apply-review.js target を回し直す（${why}）`);
    };
    let j;
    try {
      j = JSON.parse(fs.readFileSync(ctl, 'utf8'));
    } catch (e) {
      changed(`控えを読めない: ${ctl}（${e.code || e.message}）`);
      continue;
    }
    if (!j || typeof j.file !== 'string' || typeof j.file_sha256 !== 'string') {
      changed(`控えに file か file_sha256 が無い: ${ctl}`);
      continue;
    }
    const pairs = [['file', j.file, j.file_sha256]];
    if (j.transcript !== null && j.transcript !== undefined) pairs.push(['transcript', j.transcript, j.transcript_sha256]);
    let why = null;
    for (const [k, p, want] of pairs) {
      let now;
      try {
        now = hash(p);
      } catch (e) {
        why = `控えの ${k} を読めない: ${p}（${e.code || e.message}）`;
        break;
      }
      if (now !== want) {
        why = `${k} の sha256 が控えと違う: ${p}`;
        break;
      }
    }
    if (why) changed(why);
    else c.fresh = 'ok';
  }
  return out;
}

function doBrief(ctx, opts) {
  const role = findRole(ctx.cfg, opts.role);
  if (!role.template) {
    fail(`この役（${role.id} ${role.label}）には role-reading.json の template が無い（fast-path §5 に雛形が無い）。brief は作らない。pack を使う`);
  }
  const outAbs = checkOutPath(ctx, opts.out, '--out');
  const jsonAbs = checkOutPath(ctx, opts.json || `${outAbs}.result.json`, '--json');
  if (jsonAbs === outAbs) fail('--out と --json が同じパス');
  const vars = readVars(opts.vars);
  const R = makeResolver(ctx.cfg, vars, role);
  const T = extractTemplate(ctx, role.template);
  const warn = [];
  const notes = [];

  const unknownKeys = Object.keys(vars).filter((k) => !ctx.cfg.vars[k]);
  if (unknownKeys.length) warn.push(`WARN vars に role-reading.json に無いキーがある（使わなかった）: ${unknownKeys.join('、')}`);

  // 型（投稿の書き手だけ）
  const needFormats = !!perFormatSpec(ctx.cfg, role);
  let toks = null;
  if (opts.formats) toks = parseFormats(opts.formats);
  else if (needFormats) {
    const v = R.get('formats');
    if (v !== null) toks = parseFormats(v);
  }
  if (opts.formats && !needFormats) notes.push('--formats は使わなかった（この役は型の「特徴」を読まない）');

  const needsPack = !!T.tpl.trailer_pack || T.tpl.holes.some((h) => h.paste === 'excerpt');
  const pack = needsPack && (!needFormats || toks) ? buildPack(ctx, role, toks) : null;
  let RV = null;
  const rv = () => {
    if (!RV) RV = reviewParts(ctx);
    return RV;
  };

  // pack を書く先（trailer_pack の雛形だけ。<pack のパス> の穴と雛形の外の行の両方に使う）
  let packRaw = null;
  if (T.tpl.trailer_pack) {
    const p = opts.pack ? opts.pack : R.interp(`{work}/pack-${role.id}.txt`);
    packRaw = p === null ? null : path.resolve(String(p));
  }

  // 穴の値
  const values = T.tpl.holes.map((h) => {
    if (h.var !== undefined) return { from: `var:${h.var}`, value: R.get(h.var) };
    if (h.pack !== undefined) return { from: 'pack', value: packRaw };
    if (h.path !== undefined) return { from: `path:${h.path}`, value: R.interp(h.path) };
    if (h.role_name !== undefined) return { from: 'role_name', value: R.get('role_name') };
    if (h.by_role !== undefined) {
      if (!Object.prototype.hasOwnProperty.call(h.by_role, role.id)) fail(`雛形 ${role.template} の穴「${h.label}」に役 ${role.id} の値が無い（role-reading.json の by_role）`);
      const v = h.by_role[role.id];
      if (v && typeof v === 'object') {
        if (v.drop_line) return { from: 'by_role', value: '', drop: true };
        fail(`by_role の値が分からない: ${JSON.stringify(v)}`);
      }
      return { from: 'by_role', value: String(v) };
    }
    if (h.paste === 'viewpoints') {
      let letters;
      if (h.rows === 'all') letters = [...rv().rows.keys()].sort();
      else if (Array.isArray(h.rows)) letters = h.rows;
      else if (h.rows_from === 'viewpoint_assignment') {
        const va = (ctx.cfg.fast_path.viewpoint_assignment || {})[role.id];
        if (!va || !Array.isArray(va.rows)) fail(`fast_path.viewpoint_assignment に役 ${role.id} が無い`);
        letters = va.rows;
      } else fail(`雛形 ${role.template} の穴「${h.label}」の rows が分からない`);
      for (const l of letters) if (!rv().rows.has(l)) fail(`観点 (${l}) が fast-path §2 の表に無い`);
      if (h.expect_count && letters.length !== h.expect_count) fail(`観点の行が${letters.length}行（雛形は${h.expect_count}行と書いている）`);
      const text = [rv().header, rv().sep, ...letters.map((l) => rv().rows.get(l).text)].join('\n');
      return { from: `paste:viewpoints(${letters.join('')})`, value: text, pasted: true };
    }
    if (h.paste === 'excerpt') return { from: 'paste:excerpt', value: pack ? renderSections(pack) : null, pasted: true };
    if (h.paste === 'kakikata') return { from: 'paste:kakikata', value: rv().kakikata, pasted: true };
    if (h.paste === 'shinaikoto_kakikata') {
      return { from: 'paste:shinaikoto_kakikata', value: `${shinaikotoLine(ctx).text}${ctx.cfg.fast_path.kakikata_lead}${rv().kakikata}`, pasted: true };
    }
    return fail(`雛形 ${role.template} の穴「${h.label}」の出どころが分からない`);
  });

  // 作業フォルダのファイル
  const workFiles = (role.work_files || []).map((w) => ({
    as_written: w.as_written,
    path: w.var ? R.get(w.var) : R.interp(w.path),
    must_exist: w.must_exist === true,
    fresh_check: w.fresh_check === true,
  }));

  if (R.bad.length) fail(`vars の値がおかしい: ${R.bad.join(' / ')}`);
  if (R.missing.size) {
    fail(`穴を埋める値が無い（vars.json に足す）: ${[...R.missing].map(([k, w]) => `${k}（${w}）`).join('、')}`);
  }

  // 見直し役が読む切り出しがあるか・新しいか（work_files の must_exist・fresh_check。本文は変えない）
  const WC = checkWorkFiles(workFiles);
  if (WC.bad.length) fail(WC.bad.join(' / '));
  warn.push(...WC.warn);

  // 雛形に値を入れる
  const byLine = new Map();
  T.holes.forEach((h, i) => {
    if (!byLine.has(h.ln)) byLine.set(h.ln, []);
    byLine.get(h.ln).push(i);
  });
  const outLines = [];
  const dropped = [];
  const leftovers = [];
  for (const b of T.body) {
    const idxs = byLine.get(b.ln) || [];
    if (idxs.some((i) => values[i].drop)) {
      dropped.push(b.ln);
      continue;
    }
    let s = '';
    let pos = 0;
    const plainParts = [];
    for (const i of idxs) {
      const h = T.holes[i];
      const before = b.text.slice(pos, h.start);
      s += before;
      plainParts.push(before);
      let v = values[i].value;
      if (v.includes('\n')) {
        if (v.endsWith('\n')) v = v.slice(0, -1);
        const rest = b.text.slice(h.end);
        v = `\n${v}${rest.length ? '\n' : ''}`;
      }
      if (!values[i].pasted) plainParts.push(v);
      s += v;
      pos = h.end;
    }
    const tail = b.text.slice(pos);
    s += tail;
    plainParts.push(tail);
    for (const p of plainParts) {
      const m = p.match(new RegExp(HOLE_SRC));
      if (m) leftovers.push(`${b.ln}行 ${m[0]}`);
    }
    outLines.push(s);
  }
  if (leftovers.length) fail(`埋めた後に <> の穴が残っている: ${leftovers.join('、')}`);
  let text = `${outLines.join('\n')}\n`;

  // 雛形の外に足す行
  const trailer = [];
  let packInfo = null;
  if (T.tpl.trailer_pack) {
    const packAbs = checkOutPath(ctx, packRaw, '--pack');
    if (packAbs === outAbs || packAbs === jsonAbs) fail('--pack が --out か --json と同じパス');
    const ptext = renderPack(pack);
    writeVerified(packAbs, ptext, 'pack');
    const pres = { ok: true, rc: 0, command: 'brief（pack）', out: packAbs, chars_pack: countChars(ptext), ...packSummary(pack), config: ctx.cfgPath, measured_at: jstNow() };
    writeJson(`${packAbs}.result.json`, pres);
    warn.push(...pres.warn);
    packInfo = { path: packAbs, result: `${packAbs}.result.json`, section_count: pack.sections.length, chars_body: pack.chars_body, limit: pres.limit, formats: pack.formatsUsed };
    // 雛形の <pack のパス> の穴で本文にパスが入っていれば、雛形の外には足さない（同じパスを2回書かない）
    if (!text.includes(packAbs)) {
      trailer.push(
        `- この役の読むもの（assets/role-reading.json の役「${role.label}」の sections）は、正本のファイルから1字も変えずに切り出して次の1本にまとめてある（${pack.sections.length}節・${pack.chars_body}字。「=====」で始まる行は role-pack が足した区切り）: ${packAbs}`,
      );
    }
  } else if (opts.pack) notes.push('--pack は使わなかった（この雛形は pack のファイルを作らない）');
  for (const w of workFiles) {
    if (!text.includes(w.path)) trailer.push(`- ${w.as_written}: ${w.path}`);
  }
  if (trailer.length) text += `----- ここから下は role-pack が足した行（fast-path §5 の雛形の外） -----\n${trailer.join('\n')}\n`;
  writeVerified(outAbs, text, 'brief');

  if (pack && !packInfo) {
    const ps = packSummary(pack);
    warn.push(...ps.warn);
  }
  const res = {
    ok: true,
    rc: 0,
    command: 'brief',
    role: { id: role.id, label: role.label },
    template: role.template,
    template_heading: T.tpl.heading,
    template_lines: { heading: T.heading.line, fence: `${T.fence.open}〜${T.fence.close}` },
    out: outAbs,
    brief_chars: countChars(text),
    holes: T.holes.map((h, i) => {
      const v = values[i];
      const o = { n: i + 1, line: h.ln, label: h.label, from: v.from };
      if (v.drop) o.dropped_line = true;
      else if (v.pasted) o.pasted_chars = countChars(v.value);
      else o.value = v.value;
      if (T.tpl.holes[i].reply) o.reply = true;
      return o;
    }),
    dropped_lines: dropped,
    vars_used: [...R.used],
    defaults_applied: R.defaults,
    vars_unused: Object.keys(vars).filter((k) => !R.used.has(k)),
    excerpt: pack && !packInfo ? { section_count: pack.sections.length, chars_body: pack.chars_body, headings_included: packSummary(pack).headings_included, skipped: pack.skipped } : null,
    pack: packInfo,
    trailer,
    work_checks: WC.checks,
    fresh_unchecked: WC.unchecked,
    warn,
    notes,
    sources: [{ file: T.fp.rel, sha256: T.fp.sha256 }, ...(pack ? pack.sources : [])],
    config: ctx.cfgPath,
    measured_at: jstNow(),
  };
  writeJson(jsonAbs, res);
  return { res, jsonAbs, text };
}

// ---------------------------------------------------------------- list

function measureRole(ctx, role) {
  const toks = allFormatToks(ctx, role);
  const pack = buildPack(ctx, role, toks);
  let measure = pack.chars_body;
  let sectionsAtLimit = pack.sections.length;
  let formatsForLimit = null;
  if (toks && role.limit_formats) {
    const f = pack.sections.filter((s) => s.format);
    const others = pack.sections.filter((s) => !s.format);
    const top = [...f].sort((a, b) => b.chars - a.chars).slice(0, role.limit_formats);
    measure = others.reduce((a, s) => a + s.chars, 0) + top.reduce((a, s) => a + s.chars, 0);
    sectionsAtLimit = others.length + top.length;
    formatsForLimit = top.map((s) => `${s.format.num}:${s.format.name}（${s.chars}字）`);
  }
  return { pack, measure, sectionsAtLimit, formatsForLimit };
}

function doList(ctx, opts) {
  const jsonAbs = opts.json ? checkOutPath(ctx, opts.json, '--json') : null;
  const rows = [];
  for (const role of ctx.cfg.roles) {
    const m = measureRole(ctx, role);
    const limit = role.limit || null;
    rows.push({
      id: role.id,
      label: role.label,
      template: role.template || null,
      section_count: m.sectionsAtLimit,
      section_count_all_formats: m.formatsForLimit ? m.pack.sections.length : null,
      chars: m.measure,
      chars_all_formats: m.formatsForLimit ? m.pack.chars_body : null,
      formats_for_limit: m.formatsForLimit,
      limit,
      measured: role.measured == null ? null : role.measured,
      over_limit: !!(limit && m.measure > limit),
      changed_since_measured: role.measured != null && role.measured !== m.measure,
      headings: m.pack.sections.map((s) => `${s.file} ${s.label}${s.partial ? '（重なる行を除いた残り）' : ''}`),
      skipped: m.pack.skipped.map((k) => `${k.file} ${k.label}（節 ${k.covered_by.join('・')} に入っている）`),
      work_files: workFilesLabel(role),
    });
  }
  const res = { ok: true, rc: 0, command: 'list', config: ctx.cfgPath, config_measured_at: ctx.cfg.measured_at || null, roles: rows, measured_at: jstNow() };
  if (jsonAbs) writeJson(jsonAbs, res);
  return { res, jsonAbs };
}

// ---------------------------------------------------------------- selftest

function runSynthetic(tmp, checks) {
  const sk = path.join(tmp, 'fake-skill');
  fs.mkdirSync(path.join(sk, 'references'), { recursive: true });
  const F = '```';
  fs.writeFileSync(
    path.join(sk, 'a.md'),
    ['---', 'title: テスト', '# フロントマターの中は見出しにしない', '---', '# A', '## 見出し1', '本文1', `${F}text`, '## フェンス内', F, '## 見出し2', '本文2', '### 子', '子本文', '## 重複', 'x', '## 重複', 'y', ''].join('\n'),
  );
  fs.writeFileSync(path.join(sk, 'b.md'), ['## パターン1: 甲型', '### 特徴', '甲の特徴', '### 例', '甲の例', '## パターン2: 乙型', '### 特徴', '乙の特徴', ''].join('\n'));
  fs.writeFileSync(
    path.join(sk, 'references', 'fast-path-roles.md'),
    [
      '## 5. 依頼文の雛形',
      '### 9.1 正しい雛形', `${F}text`, '読むもの: <パス>', '置き先: <作業フォルダ>/x.txt', F,
      '### 9.2 穴が合わない雛形', `${F}text`, '読むもの: <パス> と <余分>', F,
      '### 9.3 pack の穴のある雛形', `${F}text`, '読むもの: <pack のパス>', '置き先: <作業フォルダ>/y.txt', F,
      '',
    ].join('\n'),
  );
  fs.writeFileSync(path.join(tmp, 'outside.md'), '# 外\n');
  const role = (id, sections, extra = {}) => ({ id, label: id, template: null, sections, work_files: [], limit: null, ...extra });
  const cfg = {
    schema: 'role-reading/1',
    measured_at: null,
    fast_path: { file: 'references/fast-path-roles.md' },
    vars: { work: { what: '作業フォルダ' }, x: { what: 'テストの値' } },
    templates: {
      '9.1': { heading: '### 9.1 正しい雛形', trailer_pack: true, holes: [{ label: 'パス', var: 'x' }, { label: '作業フォルダ', var: 'work' }] },
      '9.2': { heading: '### 9.2 穴が合わない雛形', trailer_pack: false, holes: [{ label: 'パス', var: 'x' }] },
      '9.3': { heading: '### 9.3 pack の穴のある雛形', trailer_pack: true, holes: [{ label: 'pack のパス', pack: true }, { label: '作業フォルダ', var: 'work' }] },
    },
    roles: [
      role('t-fence', [{ file: 'a.md', heading: '## 見出し1' }]),
      role('t-ok', [{ file: 'a.md', heading: '## 見出し2' }]),
      role('t-missing', [{ file: 'a.md', heading: '## 無い' }]),
      role('t-dup', [{ file: 'a.md', heading: '## 重複' }]),
      role('t-fenced-only', [{ file: 'a.md', heading: '## フェンス内' }]),
      role('t-fm', [{ file: 'a.md', heading: '# フロントマターの中は見出しにしない' }]),
      role('t-overlap', [{ file: 'a.md', whole: true }, { file: 'a.md', heading: '## 見出し2' }]),
      role('t-fmt', [{ file: 'b.md', per_format: { parent_depth: 2, parent_re: '^パターン(\\d+): (.+)$', heading: '### 特徴' } }]),
      role('t-brief', [{ file: 'a.md', heading: '## 見出し2' }], { template: '9.1' }),
      role('t-badhole', [{ file: 'a.md', heading: '## 見出し2' }], { template: '9.2' }),
      role('t-brief-pack', [{ file: 'a.md', heading: '## 見出し2' }], { template: '9.3' }),
      role('t-brief-cut', [{ file: 'a.md', heading: '## 見出し2' }], {
        template: '9.1',
        work_files: [{ as_written: '切り出し', path: '{work}/cut.txt', must_exist: true, fresh_check: true }],
      }),
      role('t-outside', [{ file: '../outside.md', whole: true }]),
    ],
  };
  const cfgPath = path.join(tmp, 'fake-config.json');
  fs.writeFileSync(cfgPath, JSON.stringify(cfg, null, 2));
  const work = path.join(tmp, 'fake-work');
  fs.mkdirSync(work);
  const out = (n) => path.join(tmp, `syn-${n}.txt`);
  const varsFile = (n, obj) => {
    const p = path.join(tmp, `syn-vars-${n}.json`);
    fs.writeFileSync(p, JSON.stringify(obj));
    return p;
  };
  const read = (p) => {
    try {
      return fs.readFileSync(p, 'utf8');
    } catch (_) {
      return null;
    }
  };
  const END = '===== role-pack ここまで =====';
  const packPath = path.join(work, 'pack-t-brief.txt');
  const cut = path.join(work, 'cut.txt');
  const cutSrc = path.join(work, 'src.txt');
  const sha = (s) => crypto.createHash('sha256').update(s).digest('hex');
  const cutControl = (body) => fs.writeFileSync(`${cut}${TARGET_CONTROL_EXT}`, JSON.stringify({ tool: 'apply-review target', file: cutSrc, file_sha256: sha(body), transcript: null, transcript_sha256: null }));
  const cases = [
    {
      name: 'フェンスの中の # 行は見出しにしない（節は次の本物の見出しの直前まで）',
      args: ['pack', '--role', 't-fence', '--out', out('fence')],
      rc: 0,
      then: () => (read(out('fence')) || '').includes(`## 見出し1\n本文1\n${F}text\n## フェンス内\n${F}\n${END}`),
    },
    {
      name: '子の見出しは節に含め、同じ深さの次の見出しの直前で止める',
      args: ['pack', '--role', 't-ok', '--out', out('ok')],
      rc: 0,
      then: () => {
        const t = read(out('ok')) || '';
        return t.includes(`## 見出し2\n本文2\n### 子\n子本文\n${END}`) && !t.includes('## 重複');
      },
    },
    { name: '見出しが無い → 2', args: ['pack', '--role', 't-missing', '--out', out('missing')], rc: 2 },
    { name: '見出しが2回ある → 2', args: ['pack', '--role', 't-dup', '--out', out('dup')], rc: 2 },
    { name: 'フェンスの中にしか無い見出し → 2', args: ['pack', '--role', 't-fenced-only', '--out', out('fenced')], rc: 2 },
    { name: 'フロントマターの中の # 行 → 2', args: ['pack', '--role', 't-fm', '--out', out('fm')], rc: 2 },
    {
      name: '全文と節が重なる → 後の指定は入れず skipped に書く',
      args: ['pack', '--role', 't-overlap', '--out', out('overlap')],
      rc: 0,
      then: () => {
        const j = JSON.parse(read(`${out('overlap')}.result.json`) || 'null');
        // 見出し行として出るのは1回だけ（頭の「重なるので入れなかった指定」の行にも見出しの文字は出る）
        return !!j && j.sections.length === 1 && j.skipped.length === 1 && (read(out('overlap')) || '').split('\n## 見出し2\n').length === 2;
      },
    },
    { name: '型の「特徴」で --formats が無い → 2', args: ['pack', '--role', 't-fmt', '--out', out('fmt0')], rc: 2 },
    {
      name: '--formats 2 → 乙型の「特徴」だけ',
      args: ['pack', '--role', 't-fmt', '--out', out('fmt2'), '--formats', '2'],
      rc: 0,
      then: () => {
        const t = read(out('fmt2')) || '';
        return t.includes('### 特徴\n乙の特徴\n') && !t.includes('甲の特徴');
      },
    },
    {
      name: '--formats 乙型（型名）→ 同じ',
      args: ['pack', '--role', 't-fmt', '--out', out('fmtname'), '--formats', '乙型'],
      rc: 0,
      then: () => (read(out('fmtname')) || '').includes('乙の特徴'),
    },
    { name: '無い型 → 2', args: ['pack', '--role', 't-fmt', '--out', out('fmt3'), '--formats', '3'], rc: 2 },
    {
      name: 'brief: 穴を全部埋め、pack を書いて雛形の外にパスを足す',
      args: ['brief', '--role', 't-brief', '--vars', varsFile('ok', { work, x: '/p/x.txt' }), '--out', out('brief')],
      rc: 0,
      then: () => {
        const t = read(out('brief')) || '';
        return t.startsWith(`読むもの: /p/x.txt\n置き先: ${work}/x.txt\n`) && t.includes(packPath) && (read(packPath) || '').includes('## 見出し2');
      },
    },
    {
      name: 'brief: <pack のパス> の穴に pack のパスを入れ、雛形の外には足さない',
      args: ['brief', '--role', 't-brief-pack', '--vars', varsFile('pk', { work }), '--out', out('brief-pack')],
      rc: 0,
      then: () => {
        const t = read(out('brief-pack')) || '';
        const pp = path.join(work, 'pack-t-brief-pack.txt');
        return t.startsWith(`読むもの: ${pp}\n置き先: ${work}/y.txt\n`) && !t.includes('----- ここから下') && (read(pp) || '').includes('## 見出し2');
      },
    },
    { name: 'brief: vars が足りない → 2', args: ['brief', '--role', 't-brief', '--vars', varsFile('lack', { work }), '--out', out('brief-lack')], rc: 2 },
    { name: 'brief: vars の値に <> が残っている → 2', args: ['brief', '--role', 't-brief', '--vars', varsFile('hole', { work, x: '<パス>' }), '--out', out('brief-hole')], rc: 2 },
    { name: 'brief: 雛形の穴が JSON と合わない → 2', args: ['brief', '--role', 't-badhole', '--vars', varsFile('bad', { work, x: '/p' }), '--out', out('brief-bad')], rc: 2 },
    { name: 'brief: 雛形の無い役 → 2', args: ['brief', '--role', 't-ok', '--vars', varsFile('nt', { work, x: '/p' }), '--out', out('brief-nt')], rc: 2 },
    {
      name: 'brief: must_exist の切り出しが無い → 2 で brief を書かない',
      args: ['brief', '--role', 't-brief-cut', '--vars', varsFile('cut', { work, x: '/p/x.txt' }), '--out', out('brief-cut0')],
      rc: 2,
      then: (r) => r.stderr.includes(`${cut} が無い`) && read(out('brief-cut0')) === null,
    },
    {
      name: 'brief: 切り出しはあるが控えが無い → 0 で WARN を出す',
      before: () => {
        fs.writeFileSync(cut, 'ダミーの切り出し\n');
        fs.writeFileSync(cutSrc, '切り出した時の本文\n');
      },
      args: ['brief', '--role', 't-brief-cut', '--vars', varsFile('cut', { work, x: '/p/x.txt' }), '--out', out('brief-cut1')],
      rc: 0,
      then: (r) => {
        const j = JSON.parse(read(`${out('brief-cut1')}.result.json`) || 'null');
        return r.stdout.includes(`WARN ${FRESH_UNCHECKED}: ${cut}`) && !!j && j.fresh_unchecked.includes(cut);
      },
    },
    {
      name: 'brief: 控えが作業ファイルに合う → 0',
      before: () => cutControl('切り出した時の本文\n'),
      args: ['brief', '--role', 't-brief-cut', '--vars', varsFile('cut', { work, x: '/p/x.txt' }), '--out', out('brief-cut2')],
      rc: 0,
      then: (r) => {
        const j = JSON.parse(read(`${out('brief-cut2')}.result.json`) || 'null');
        return !r.stdout.includes(FRESH_UNCHECKED) && !!j && j.work_checks.length === 1 && j.work_checks[0].fresh === 'ok';
      },
    },
    {
      name: 'brief: 切り出した後に作業ファイルが変わった → 2 で brief を書かない',
      before: () => fs.writeFileSync(cutSrc, '直した後の本文\n'),
      args: ['brief', '--role', 't-brief-cut', '--vars', varsFile('cut', { work, x: '/p/x.txt' }), '--out', out('brief-cut3')],
      rc: 2,
      then: (r) => r.stderr.includes('切り出した後に作業ファイルが変わった') && read(out('brief-cut3')) === null,
    },
    { name: '知らないオプション → 2', args: ['pack', '--role', 't-ok', '--out', out('opt'), '--foo', '1'], rc: 2 },
    { name: '--out に .md → 2', args: ['pack', '--role', 't-ok', '--out', path.join(tmp, 'syn-x.md')], rc: 2 },
    { name: '--out がプラグインのフォルダの中 → 2', args: ['pack', '--role', 't-ok', '--out', path.join(sk, 'x.txt')], rc: 2 },
    { name: '--out の置き先のフォルダが無い → 2', args: ['pack', '--role', 't-ok', '--out', path.join(tmp, 'nai', 'x.txt')], rc: 2 },
    { name: 'プラグインのフォルダの外のファイル → 2', args: ['pack', '--role', 't-outside', '--out', out('outside')], rc: 2 },
    { name: '知らない役 → 2', args: ['pack', '--role', 't-nai', '--out', out('nai')], rc: 2 },
  ];
  for (const c of cases) {
    if (c.before) c.before();
    const r = spawnSync(process.execPath, [__filename, ...c.args, '--skill-dir', sk, '--config', cfgPath], { encoding: 'utf8', timeout: 60000 });
    let good = r.status === c.rc;
    let detail = `rc=${r.status}（期待 ${c.rc}）`;
    if (good && c.then) {
      let ok2 = false;
      try {
        ok2 = !!c.then(r);
      } catch (e) {
        detail += ` ${e.message}`;
      }
      if (!ok2) {
        good = false;
        detail += '・中身が期待と違う';
      }
    }
    if (!good && r.stderr) detail += ` stderr: ${r.stderr.trim().slice(0, 300)}`;
    checks.push({ name: `合成: ${c.name}`, ok: good, detail });
  }
}

function doSelftest(ctx, opts) {
  const stamp = jstNow().replace(/[-:T+]/g, '').slice(0, 14);
  const jsonAbs = opts.json ? checkOutPath(ctx, opts.json, '--json') : path.join(os.tmpdir(), `role-pack-selftest-${stamp}-${process.pid}.json`);
  const checks = [];
  const warns = [];
  const tryCheck = (name, fn) => {
    try {
      const d = fn();
      checks.push({ name, ok: true, detail: d === undefined ? null : d });
    } catch (e) {
      checks.push({ name, ok: false, detail: e instanceof PackError ? e.message : String(e && e.stack ? e.stack : e) });
    }
  };
  const cfg = ctx.cfg;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'role-pack-selftest-'));
  try {
    checks.push({ name: '設定の形（role-reading.json）', ok: true, detail: `役 ${cfg.roles.length}・雛形 ${Object.keys(cfg.templates || {}).length}` });

    // 1. どの役も今の正本で pack できる（型の「特徴」は全部の型で）。切り出しは正本の部分文字列
    for (const role of cfg.roles) {
      tryCheck(`pack ${role.id}`, () => {
        const m = measureRole(ctx, role);
        const pack = m.pack;
        if (pack.sections.length === 0) throw new PackError('節が0');
        for (const s of pack.sections) {
          const d = ctx.doc(s.file);
          for (const [a, z] of s.runs) {
            if (!d.content.includes(runText(d, a, z))) throw new PackError(`正本の部分文字列でない: ${s.file} ${a}〜${z}行`);
          }
        }
        const p = path.join(tmp, `pack-${role.id}.txt`);
        writeVerified(p, renderPack(pack), 'pack');
        if (role.limit && m.measure > role.limit) warns.push(`WARN ${role.id} の字数 ${m.measure} が上限 ${role.limit} を超えた`);
        if (role.limit == null) warns.push(`WARN ${role.id} に上限（limit）が無い`);
        if (role.measured != null && role.measured !== m.measure) warns.push(`WARN ${role.id} の字数が測った時（${role.measured}）から変わった: 今 ${m.measure}`);
        return `${m.sectionsAtLimit}節・${m.measure}字${m.formatsForLimit ? `（型の「特徴」は字数の多い${role.limit_formats}型。全部の型では${pack.sections.length}節・${pack.chars_body}字）` : ''}`;
      });
    }

    // 2. §5 の雛形がどれも見出しで1回だけ見つかり、フェンスが1個で、穴が JSON と合う
    for (const key of Object.keys(cfg.templates || {})) {
      tryCheck(`雛形 ${key}`, () => {
        const T = extractTemplate(ctx, key);
        if (T.tpl.holes.filter((h) => h.reply).length !== 1) throw new PackError('返答の穴（reply）が1個でない');
        return `見出し ${T.heading.line}行・フェンス ${T.fence.open}〜${T.fence.close}行・穴 ${T.holes.length}個`;
      });
    }

    // 3. 雛形のある役は、ダミーの vars で brief を作れる。返答のパスが置き先と同じ
    const work = path.join(tmp, 'work');
    fs.mkdirSync(work);
    const dummy = { work, N: '1', M: '4' };
    for (const [k, v] of Object.entries(cfg.vars)) {
      if (dummy[k] === undefined && typeof v.default !== 'string') dummy[k] = `ダミー-${k}`;
    }
    const postsRole = cfg.roles.find((r) => perFormatSpec(cfg, r));
    if (postsRole) dummy.formats = allFormatToks(ctx, postsRole).slice(0, 4).join(',');
    const varsPath = path.join(tmp, 'vars.json');
    fs.writeFileSync(varsPath, JSON.stringify(dummy, null, 2));
    // 見直し役が読む切り出し（work_files の must_exist）を先に置く。fresh_check のものには apply-review.js target と同じ形の控えも置く
    // （控えは apply-review.js の targetControl で作る。書く側と読む側の形がずれたらここで落ちる）
    let AR = null;
    tryCheck('控えの名前が apply-review.js と同じ', () => {
      AR = require(path.join(__dirname, 'apply-review.js'));
      if (AR.TARGET_CONTROL_EXT !== TARGET_CONTROL_EXT) throw new PackError(`apply-review.js は ${AR.TARGET_CONTROL_EXT}・role-pack.js は ${TARGET_CONTROL_EXT}`);
      if (typeof AR.targetControl !== 'function' || AR.targetControlPath('x') !== `x${TARGET_CONTROL_EXT}`) throw new PackError('apply-review.js に targetControl・targetControlPath が無い');
      return TARGET_CONTROL_EXT;
    });
    const writeControl = (target, file, transcript) => {
      if (!AR) throw new PackError('apply-review.js を読めない（控えを作れない）');
      const ctl = AR.targetControl(file, fs.readFileSync(file), transcript || null, transcript ? fs.readFileSync(transcript) : null);
      fs.writeFileSync(AR.targetControlPath(target), `${JSON.stringify(ctl, null, 2)}\n`);
    };
    const placeTargets = (vars, role, src) => {
      const R = makeResolver(cfg, vars, role);
      const made = [];
      for (const w of role.work_files || []) {
        if (w.must_exist !== true && w.fresh_check !== true) continue;
        const p = w.var ? R.get(w.var) : R.interp(w.path);
        if (!p) throw new PackError(`役 ${role.id} の「${w.as_written}」の置き先が vars で決まらない`);
        fs.mkdirSync(path.dirname(p), { recursive: true });
        fs.writeFileSync(p, `ダミーの切り出し（${role.id}）\n`);
        if (w.fresh_check === true) writeControl(p, src.file, src.transcript);
        made.push(p);
      }
      return made;
    };
    const src = { file: path.join(work, 'ダミー作業ファイル.txt'), transcript: null };
    fs.writeFileSync(src.file, '## 長文A\nダミーの本文\n');
    tryCheck('見直し役の切り出しと控えを brief の前に置く', () => {
      const made = new Set();
      for (const role of cfg.roles.filter((r) => r.template)) for (const p of placeTargets(dummy, role, src)) made.add(path.basename(p));
      if (made.size === 0) throw new PackError('must_exist の work_files が1つも無い（rv-target.txt 等に付けているはず）');
      return [...made].join('・');
    });
    for (const role of cfg.roles.filter((r) => r.template)) {
      tryCheck(`brief ${role.id}（雛形 ${role.template}）`, () => {
        const out = path.join(tmp, `brief-${role.id}.txt`);
        const { res, text } = doBrief(ctx, { role: role.id, vars: varsPath, out });
        const reply = res.holes.find((h) => h.reply);
        if (!reply || !reply.value) throw new PackError('返答の穴の値が無い');
        const times = text.split(reply.value).length - 1;
        if (times < 2) throw new PackError(`返答のパス ${reply.value} が brief に${times}回しか無い（置き先と返答で2回以上のはず）`);
        const notFresh = res.work_checks.filter((c) => c.fresh_check && c.fresh !== 'ok');
        if (notFresh.length) throw new PackError(`控えを置いたのに新しさを確かめられていない: ${notFresh.map((c) => `${c.path}=${c.fresh}`).join('、')}`);
        return `${res.brief_chars}字・穴 ${res.holes.length}個${res.pack ? `・pack ${res.pack.section_count}節 ${res.pack.chars_body}字` : ''}${res.excerpt ? `・抜粋 ${res.excerpt.section_count}節 ${res.excerpt.chars_body}字` : ''}${res.dropped_lines.length ? `・落とした行 ${res.dropped_lines.join('・')}` : ''}`;
      });
    }

    // 3b. 見直し役の切り出しがあるか・新しいか（work_files の must_exist・fresh_check）。今の role-reading.json の役で、別の作業フォルダを使う
    {
      const fw = path.join(tmp, 'work-fresh');
      fs.mkdirSync(fw);
      const fvarsPath = path.join(tmp, 'vars-fresh.json');
      fs.writeFileSync(fvarsPath, JSON.stringify({ ...dummy, work: fw }, null, 2));
      const fsrc = { file: path.join(fw, 'ダミー作業ファイル.txt'), transcript: path.join(fw, 'ダミー文字起こし.txt') };
      fs.writeFileSync(fsrc.file, '## 長文A\n切り出した時の本文\n');
      fs.writeFileSync(fsrc.transcript, '00:00 切り出した時の文字起こし\n');
      const rvTarget = path.join(fw, 'rv-target.txt');
      let n = 0;
      const brief = (id) => doBrief(ctx, { role: id, vars: fvarsPath, out: path.join(tmp, `brief-fresh-${(n += 1)}-${id}.txt`) });
      const expectStop = (id, needle) => {
        try {
          brief(id);
        } catch (e) {
          if (e instanceof PackError && e.message.includes(needle)) return `止まった: ${e.message.slice(0, 160)}`;
          throw e;
        }
        throw new PackError(`止まらなかった（「${needle}」で止まるはず）`);
      };
      const checkOf = (res, p) => res.work_checks.find((c) => c.path === path.resolve(p));
      tryCheck('brief rv-match: rv-target.txt が無い → 止まる', () => expectStop('rv-match', `${rvTarget} が無い`));
      tryCheck('brief rv-match: rv-target.txt と控えがあり、控えが作業ファイルに合う → 0', () => {
        fs.writeFileSync(rvTarget, 'ダミーの切り出し\n');
        writeControl(rvTarget, fsrc.file, null);
        const { res } = brief('rv-match');
        const c = checkOf(res, rvTarget);
        if (!c || c.fresh !== 'ok') throw new PackError(`work_checks の rv-target.txt が ok でない: ${JSON.stringify(c)}`);
        if (res.fresh_unchecked.length) throw new PackError(`fresh_unchecked が空でない: ${res.fresh_unchecked.join('、')}`);
        return `fresh=${c.fresh}`;
      });
      tryCheck('brief rv-match: 切り出した後に作業ファイルを書き換えた → 止まる', () => {
        fs.writeFileSync(fsrc.file, '## 長文A\n直した後の本文\n');
        return expectStop('rv-match', '切り出した後に作業ファイルが変わった');
      });
      tryCheck('brief rv-reader: 控えに文字起こしがあり、切り出した後に文字起こしを書き換えた → 止まる', () => {
        writeControl(rvTarget, fsrc.file, fsrc.transcript);
        brief('rv-reader');
        fs.writeFileSync(fsrc.transcript, '00:00 書き換えた文字起こし\n');
        return expectStop('rv-reader', 'transcript の sha256 が控えと違う');
      });
      tryCheck('brief rv-match: 控えが読めない → 止まる', () => {
        fs.writeFileSync(`${rvTarget}${TARGET_CONTROL_EXT}`, '{ 壊れた控え');
        return expectStop('rv-match', '控えを読めない');
      });
      tryCheck('brief rv-match: 控えが無い → 0 で warn と fresh_unchecked に出る', () => {
        fs.rmSync(`${rvTarget}${TARGET_CONTROL_EXT}`);
        const { res } = brief('rv-match');
        const c = checkOf(res, rvTarget);
        if (!c || c.fresh !== 'no_control') throw new PackError(`work_checks の rv-target.txt が no_control でない: ${JSON.stringify(c)}`);
        const w = res.warn.find((x) => x.includes(FRESH_UNCHECKED) && x.includes(path.resolve(rvTarget)));
        if (!w) throw new PackError(`warn に「${FRESH_UNCHECKED}」と ${rvTarget} の行が無い: ${res.warn.join(' / ')}`);
        if (!res.fresh_unchecked.includes(path.resolve(rvTarget))) throw new PackError(`fresh_unchecked に ${rvTarget} が無い`);
        return w;
      });
      tryCheck('brief rv3: rv3-target.txt が無い → 止まる', () => expectStop('rv3', `${path.join(fw, 'rv3-target.txt')} が無い`));
      tryCheck('brief rv2: rv2-transcript.txt が無くても 0（must_exist を付けていない。apply は --transcript を受けた回はいつも書く）', () => {
        fs.writeFileSync(path.join(fw, 'rv2-target.txt'), 'ダミーの切り出し\n');
        const t2t = path.join(fw, 'rv2-transcript.txt');
        if (fs.existsSync(t2t)) fs.rmSync(t2t);
        const { res } = brief('rv2');
        const c = checkOf(res, t2t);
        if (c) throw new PackError(`work_checks に rv2-transcript.txt の行がある: ${JSON.stringify(c)}`);
        return `work_checks ${res.work_checks.length}本・rv2-transcript.txt なし`;
      });
      tryCheck('brief rv2: 2本があれば、控えが作業ファイルに合わなくても 0（fresh_check を付けていない）', () => {
        const t2 = path.join(fw, 'rv2-target.txt');
        fs.writeFileSync(path.join(fw, 'rv2-transcript.txt'), '00:00 ダミー\n');
        fs.writeFileSync(`${t2}${TARGET_CONTROL_EXT}`, `${JSON.stringify({ tool: 'apply-review target', file: fsrc.file, file_sha256: '0'.repeat(64), transcript: null, transcript_sha256: null })}\n`);
        const { res } = brief('rv2');
        const c = checkOf(res, t2);
        if (!c || c.fresh !== null) throw new PackError(`rv2-target.txt の新しさを見ている: ${JSON.stringify(c)}`);
        return `work_checks ${res.work_checks.length}本・fresh=null`;
      });
      tryCheck('brief long-a（書き手の役）: 置き先が無くても 0', () => {
        const { res } = brief('long-a');
        const reply = res.holes.find((h) => h.reply);
        if (!reply || !reply.value) throw new PackError('返答の穴の値が無い');
        if (fs.existsSync(reply.value)) throw new PackError(`置き先 ${reply.value} があるので確かめられない`);
        if (res.work_checks.length) throw new PackError(`書き手の役で work_checks がある: ${res.work_checks.map((c) => c.path).join('、')}`);
        return `置き先 ${path.basename(reply.value)} 無しで ${res.brief_chars}字`;
      });
      tryCheck('role-reading.json の must_exist・fresh_check は true か false だけ', () => {
        const c2 = JSON.parse(JSON.stringify(cfg));
        const r = c2.roles.find((x) => (x.work_files || []).length);
        r.work_files[0].must_exist = 'yes';
        try {
          validateConfig(c2);
        } catch (e) {
          if (e instanceof PackError && e.message.includes('must_exist は true か false')) return `役 ${r.id} の work_files[0] に "yes" を入れると止まる`;
          throw e;
        }
        throw new PackError('must_exist に "yes" を入れても止まらなかった');
      });
    }

    // 4. rv1 の既定値 = 見直し1回目の2役の書くもの
    tryCheck('vars の rv1 の既定値が、見直し1回目の2役の書くものと同じ', () => {
      const t53 = Object.entries(cfg.templates).find(([, t]) => t.holes.some((h) => h.role_name));
      if (!t53) throw new PackError('role_name を使う雛形が無い');
      const replyHole = t53[1].holes.find((h) => h.reply);
      const roles = cfg.roles.filter((r) => r.template === t53[0]);
      const paths = roles.map((r) => makeResolver(cfg, { work }, r).interp(replyHole.path));
      const def = makeResolver(cfg, { work }, roles[0]).get('rv1');
      if (paths.join('・') !== def) throw new PackError(`既定値 ${def} / 書くもの ${paths.join('・')}`);
      return paths.join('・');
    });

    // 5. §2 の観点の表・役への割り当て・指摘の書き方、5.3 のしないこと
    tryCheck('fast-path-roles §2 の観点の表と指摘の書き方', () => {
      const RV = reviewParts(ctx);
      const letters = [...RV.rows.keys()].sort().join('');
      if (letters !== 'abcdefgh') throw new PackError(`観点が ${letters}（abcdefgh のはず）`);
      for (const [id, va] of Object.entries(cfg.fast_path.viewpoint_assignment || {})) {
        if (!RV.text.includes(va.source_phrase)) throw new PackError(`§2 に「${va.source_phrase}」が無い（${id}）`);
        if (va.source_phrase.replace(/^.*?(\(.*\))$/, '$1') !== va.rows.map((l) => `(${l})`).join('')) {
          throw new PackError(`${id} の rows（${va.rows.join('')}）が「${va.source_phrase}」と合わない`);
        }
      }
      return `表 ${RV.headerLn}行・指摘の書き方 ${RV.kakikataLn}行`;
    });
    tryCheck('雛形 5.3 の「しないこと」の行', () => `${shinaikotoLine(ctx).ln}行`);

    // 6. §5 に JSON の知らない雛形が無いか（WARN）
    tryCheck('fast-path-roles §5 の雛形の見出し', () => {
      const fp = ctx.doc(cfg.fast_path.file);
      const r = sectionRange(fp, cfg.fast_path.templates_heading);
      const known = new Set(Object.values(cfg.templates).map((t) => parseHeadingSpec(t.heading).ntext));
      const extra = fp.headings.filter((h) => h.line > r.a && h.line <= r.b && h.depth === 3 && !known.has(h.ntext));
      for (const h of extra) warns.push(`WARN fast-path-roles §5 に role-reading.json の知らない雛形がある: ${h.line}行「${h.text}」`);
      return `${known.size}個`;
    });

    // 7. §6 は role-reading.json を指すだけ。役ごとの読むものの文（as_written）は JSON の中で節と合う（WARN）
    tryCheck('fast-path-roles §6 と role-reading.json', () => {
      const S = readingSection(ctx);
      for (const need of ['assets/role-reading.json', 'role-pack.js list']) {
        if (!S.text.includes(need)) throw new PackError(`${S.fp.rel}「${cfg.fast_path.reading_heading}」に「${need}」が無い（§6 は role-reading.json を指す）`);
      }
      if (S.tables.length) warns.push(`WARN fast-path-roles §6 に表が${S.tables.length}個ある（役ごとに読むものの正本は role-reading.json。表は置かない）`);
      for (const r of cfg.roles) {
        if (!r.as_written) {
          warns.push(`WARN ${r.id} に as_written が無い`);
          continue;
        }
        for (const s of r.sections) {
          if (s.include_role !== undefined || !s.as_written) continue;
          if (!nfc(r.as_written).includes(nfc(s.as_written))) warns.push(`WARN ${r.id} の節の as_written「${s.as_written}」が役の as_written に無い`);
        }
        if (!r.template) warns.push(`WARN ${r.id} に雛形（template）が無い`);
      }
      return `${S.range.a}〜${S.range.b}行`;
    });

    // 8. 穴の名前と値の出どころが1対1（同じ名前は同じ出どころ、同じ出どころは同じ名前）
    tryCheck('穴の名前と値の出どころが1対1', () => {
      const sigOf = (h) => {
        if (h.var !== undefined) return `var:${h.var}`;
        if (h.path !== undefined) return `path:${h.path}`;
        if (h.pack !== undefined) return 'pack';
        if (h.role_name !== undefined) return 'role_name';
        if (h.by_role !== undefined) return `by_role:${JSON.stringify(h.by_role)}`;
        if (h.paste !== undefined) return `paste:${h.paste}:${JSON.stringify(h.rows || h.rows_from || null)}`;
        return '?';
      };
      const l2s = new Map();
      const s2l = new Map();
      const bad = [];
      for (const [k, t] of Object.entries(cfg.templates)) {
        for (const h of t.holes) {
          const sig = sigOf(h);
          const at = `${k}「${h.label}」`;
          if (l2s.has(h.label) && l2s.get(h.label).sig !== sig) bad.push(`名前「${h.label}」の出どころが2つ: ${l2s.get(h.label).at} は ${l2s.get(h.label).sig}・${at} は ${sig}`);
          else if (!l2s.has(h.label)) l2s.set(h.label, { sig, at });
          if (s2l.has(sig) && s2l.get(sig).label !== h.label) bad.push(`出どころ ${sig} に名前が2つ: ${s2l.get(sig).at}・${at}`);
          else if (!s2l.has(sig)) s2l.set(sig, { label: h.label, at });
        }
      }
      if (bad.length) throw new PackError(bad.join(' / '));
      return `名前 ${l2s.size}個`;
    });

    // 9. pack の穴は trailer_pack の雛形にだけ置ける（validateConfig が止める）
    tryCheck('pack の穴は trailer_pack の雛形にだけ置ける', () => {
      const c2 = JSON.parse(JSON.stringify(cfg));
      const k = Object.keys(c2.templates).find((x) => !c2.templates[x].trailer_pack);
      if (!k) throw new PackError('trailer_pack でない雛形が無い（確かめられない）');
      c2.templates[k].holes.push({ label: 'pack のパス', pack: true });
      try {
        validateConfig(c2);
      } catch (e) {
        if (e instanceof PackError && e.message.includes('pack の穴')) return `templates.${k} に足すと止まる`;
        throw e;
      }
      throw new PackError(`templates.${k}（trailer_pack でない）に pack の穴を足しても止まらなかった`);
    });

    // 10. 合成のファイルで終了コードを確かめる
    runSynthetic(tmp, checks);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  const failed = checks.filter((c) => !c.ok);
  const res = {
    ok: failed.length === 0,
    rc: failed.length === 0 ? 0 : 2,
    command: 'selftest',
    total: checks.length,
    failed: failed.length,
    checks,
    warn: warns,
    tmp_removed: !fs.existsSync(tmp),
    config: ctx.cfgPath,
    measured_at: jstNow(),
  };
  writeJson(jsonAbs, res);
  return { res, jsonAbs };
}

// ---------------------------------------------------------------- 入口

function main(argv) {
  const a = parseArgs(argv);
  if (a.cmd === 'help') {
    process.stdout.write(USAGE);
    return 0;
  }
  if (a.bad.length) {
    process.stderr.write(`role-pack: 引数がおかしい: ${a.bad.join(' / ')}\n${USAGE}`);
    return 2;
  }
  const ctx = makeContext(a.opts);
  if (a.cmd === 'pack' || a.cmd === 'brief') state.errorJson = safeJsonPath(ctx, a.opts);
  if (a.cmd === 'pack') {
    const { res, jsonAbs } = doPack(ctx, a.opts);
    process.stdout.write(`role-pack pack: ${res.role.id} ${res.section_count}節 本文 ${res.chars_body}字${res.limit ? `（上限 ${res.limit}字）` : ''} → ${res.out}\n結果: ${jsonAbs}\n`);
    for (const w of res.warn) process.stderr.write(`${w}\n`);
    return 0;
  }
  if (a.cmd === 'brief') {
    const { res, jsonAbs } = doBrief(ctx, a.opts);
    process.stdout.write(`role-pack brief: ${res.role.id}（雛形 ${res.template}） 穴 ${res.holes.length}個 ${res.brief_chars}字 → ${res.out}${res.pack ? `\npack: ${res.pack.path}` : ''}\n結果: ${jsonAbs}\n`);
    if (res.fresh_unchecked.length) process.stdout.write(`WARN ${FRESH_UNCHECKED}: ${res.fresh_unchecked.join('、')}\n`);
    for (const w of res.warn) process.stderr.write(`${w}\n`);
    return 0;
  }
  if (a.cmd === 'list') {
    const { res, jsonAbs } = doList(ctx, a.opts);
    const lines = ['役          雛形  節  字数     上限     測った値'];
    for (const r of res.roles) {
      lines.push(
        `${r.id.padEnd(11)} ${String(r.template || '-').padEnd(5)} ${String(r.section_count).padStart(3)} ${String(r.chars).padStart(7)}  ${String(r.limit || '-').padStart(7)}  ${String(r.measured == null ? '-' : r.measured).padStart(7)}${r.over_limit ? '  WARN 上限超え' : ''}${r.changed_since_measured ? '  測った時から変わった' : ''}`,
      );
    }
    if (jsonAbs) lines.push(`結果: ${jsonAbs}`);
    process.stdout.write(`${lines.join('\n')}\n`);
    return 0;
  }
  if (a.cmd === 'selftest') {
    const { res, jsonAbs } = doSelftest(ctx, a.opts);
    process.stdout.write(`role-pack selftest: ${res.total - res.failed}/${res.total} 通った・WARN ${res.warn.length}件 rc=${res.rc}\n結果: ${jsonAbs}\n`);
    for (const c of res.checks.filter((x) => !x.ok)) process.stderr.write(`NG ${c.name}: ${c.detail}\n`);
    return res.rc;
  }
  return 2;
}

if (require.main === module) {
  let rc;
  try {
    rc = main(process.argv.slice(2));
  } catch (e) {
    const msg = e instanceof PackError ? e.message : `思わぬエラー: ${e && e.stack ? e.stack : e}`;
    process.stderr.write(`role-pack: エラー: ${msg}\n`);
    if (state.errorJson) {
      try {
        fs.writeFileSync(state.errorJson, `${JSON.stringify({ ok: false, rc: 2, error: msg, measured_at: jstNow() }, null, 2)}\n`);
      } catch (_) {
        // 結果 JSON を書けなくても rc=2 は変えない
      }
    }
    rc = 2;
  }
  process.exitCode = rc;
}

module.exports = { parseDoc, findHeading, sectionEnd, buildPack, renderPack };
