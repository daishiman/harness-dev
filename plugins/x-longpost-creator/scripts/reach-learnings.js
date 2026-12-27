#!/usr/bin/env node
/**
 * reach-learnings.js — 届け方の学び（書き出し・段の並び・終わり方と表示の関係）を測り、書き手へ渡す
 *
 * 分析の data/（CSV と原稿の写し）から、投稿から3日以上たった投稿だけを使い、表示を「前後7日に出した
 * 同じ種類（長文/短文）の投稿の表示の中央値」で割った値（相対表示）で、形ごとに当たる・当たらないを比べる。
 * 言葉の中身は測らない。測るのは、書き出し・段の並び・終わり方の形だけ。
 * 本人の方針から試す形（読む人の場面から入る・一歩で終える など）は、過去の数に関わらず「試し中」にして
 * 次の分析で確かめる。方針とぶつかる向きの学び（入口に専門語 など）は「当てない」にして理由を残す。
 * 同じ形を続けない（本人の指示 2026-10-31）: 入り方の形（問いかけ・かぎかっこ・数字・言い切り など）・1行目の最初の言葉・
 * 締めの形（一歩の誘い・思い・願い・決意 など）を投稿ごとに付け、直前の投稿と同じかを学び（S-V-01〜03・L-V-01〜04）として測る。
 * brief は直近の投稿ファイルの形を数えて次に変える所を渡し、variety は書いた下書きで直前と重なる所を WARN で返す。
 * 自分の表現: 効いた学びを、効いた後に出した投稿だけで比べ直し、そこでも効いていて本人が1本も戻していなければ
 * 「自分の表現」にする。効いた後に伸びなければ試し中に戻す。
 *
 * 置き場（.md にしない。出力先がボルトの中だと同期で消えるため）:
 *   <出力先>/_reach/learnings.json          学びの正本（promote が書く。brief と record が読む）
 *   <出力先>/_reach/applied/<投稿日>.json    当てた・外した記録（record が書く。次の measure が読む）
 *   <分析フォルダ>/data/reach-learnings.json     その日の測定結果（measure が書く。レポートが読む）
 *   <出力先> は lib/xlp-paths.js の outputDir（${XLP_OUTPUT_DIR}、未設定なら ${XLP_VAULT_ROOT}/05_Project/X）。
 *   --dir も --state も無く出力先が決まらないときは、推測した場所へ書かず 2 で止める
 *
 * 使い方:
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js measure --data <分析>/data --out <分析>/data/reach-learnings.json [--report <結果.txt>]
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js promote --from <分析>/data/reach-learnings.json     本番のレポートを置いた後
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js brief [--scope 長文|短文|all] [--out <brief.txt>]    投稿を作る前（skills/run-x-longpost-create/SKILL.md Step 1.6）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js variety --file <下書き.md> [--out <結果.txt>] [--date YYYY-MM-DD]
 *                                                                                      下書きを書いた後（直前と重なる所を見る）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js record --file <置いた投稿.md> --applied <ID,ID> [--skipped "<ID>:<理由>;…"]
 *                                                                                      置いた後（style-ledger.js snapshot の後）
 *   node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js selftest
 *   場所を変える: --dir <投稿の置き場（既定は lib/xlp-paths.js の outputDir）> --state <learnings.json> --applied-dir <applied/>
 *   日付を固定する（試すとき）: --today YYYY-MM-DD
 *
 * 終了コード: 0 = 成功 / 1 = 対象が無い / 2 = 引数の誤り・出力先が決まらない・入力が壊れている・記録の漏れ / 3 = 想定外の失敗
 */
const fs = require('fs');
const os = require('os');
const path = require('path');

// style-ledger.js と同じく、lib は使うときに読む
const lib = () => require('./style-profile-lib');

const SCHEMA = 'x-reach-learnings/1';
const APPLIED_SCHEMA = 'x-reach-applied/1';
// 出力先は lib/xlp-paths.js の outputDir で、使うときだけ解く。決まらないときは lib の defaultDir が BAD_ARG（2）で止める
// _reach/ は lib/xlp-paths.js の reachDir（<出力先>/_reach）で組み立てる
const xlp = require('./lib/xlp-paths');
const defaultDir = () => lib().defaultDir();
const reachPaths = (base) => ({ state: path.join(xlp.reachDir(base), 'learnings.json'), applied: path.join(xlp.reachDir(base), 'applied') });

const SETTLE_DAYS = 3; // 3日たつと1日の伸びは1%未満（2026-10-31 の CSV で実測: 3〜5日 0.9%/日・5〜8日 0.7%/日）
const NEIGHBOR_DAYS = 7;
const MIN_NEIGHBORS = 3;
const MIN_SIDE = 10; // 当たる・当たらないのどちらかがこれ未満なら「少ない」
const MIN_CHECK = 8; // 効いたかを決めるのに要る、試し始めた後の投稿の数（各側）
const WORKED = 1.05;
const MISSED = 1.0;
const SMALL = 1.05; // 差が5%未満なら「揺れ」
const REVERT_LIMIT = 3;
const SETTLE_WARN = 0.02;
const OWN = '自分の表現';
const STATUSES = ['試し中', '効いた', OWN, '外した', '当てない', '記録のみ'];
const STRENGTHS = ['確か', '傾向', '揺れ', '少ない'];
const ACTIVE = ['試し中', '効いた', OWN];
const POLICY_DATE = '2026-10-31';
const RECENT_DAYS = 14; // measure: 直近に出した形を数える日数
const RECENT_FILES = 3; // brief: 直近の形を数える投稿ファイルの本数
const HEAD_BACK = 3; // 1行目の最初の言葉を比べる、直前の同じ種類の投稿の本数
// variety: 1ファイルの短文で、同じ形がこの本数を超えたら WARN（言い切りは他に当たらない形なので数えない）
const OPEN_MAX = 3;
const END_MAX = 3;
const HEAD_MAX = 2; // 同じ最初の言葉
const TAIL_MAX = 2; // 同じ締めの言い回し（最後の5字）

const fail = (code, message) => Object.assign(new Error(message), { code });
const todayJst = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
const stampJst = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 16).replace('T', ' ');
const round = (v, d = 3) => (v == null || !Number.isFinite(v) ? null : Math.round(v * 10 ** d) / 10 ** d);

/** 一時ファイルに書いてから rename する（書きかけを残さない）。読み返して同じかを確かめる */
function writeJsonAtomic(file, obj) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const body = JSON.stringify(obj, null, 2) + '\n';
  const tmp = `${file}.tmp-${process.pid}`;
  fs.writeFileSync(tmp, body);
  fs.renameSync(tmp, file);
  if (fs.readFileSync(file, 'utf8') !== body) throw fail('WRITE', '書いた内容を読み返せない: ' + file);
}

function readJson(file, what) {
  if (!fs.existsSync(file)) throw fail('BAD_ARG', `${what}が無い: ${file}`);
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (e) {
    throw fail('BAD_ARG', `${what}が JSON として読めない: ${file}`);
  }
}

// ---------------------------------------------------------------- 読み込み（分析の analysis.mjs と同じ除外）

function parseCsv(text) {
  const rows = [];
  let row = [];
  let f = '';
  let q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"') {
        if (text[i + 1] === '"') { f += '"'; i++; } else q = false;
      } else f += c;
    } else if (c === '"') q = true;
    else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n') { row.push(f); rows.push(row); row = []; f = ''; }
    else if (c !== '\r') f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  const head = (rows.shift() || []).map((h) => h.replace(/^﻿/, ''));
  return rows.filter((r) => r.length > 1).map((r) => Object.fromEntries(head.map((k, i) => [k, r[i]])));
}

const num = (v) => +String(v || 0).replace(/,/g, '');
// X の投稿 ID は上位ビットに投稿時刻（ミリ秒）を持つ。日本時間に直して返す
const jstOfId = (id) => new Date(Number((BigInt(id) >> 22n) + 1288834974657n) + 9 * 3600e3);
const squash = (s) => String(s).replace(/\s/g, '');
const median = (a) => {
  const s = [...a].sort((x, y) => x - y);
  const n = s.length;
  return n ? (n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2) : NaN;
};

/**
 * data/ から投稿を読む。除外: リポスト・@を含む・引用・他アカウントへの返信・自分の投稿への返信。
 * 短文は原稿の投稿1〜9のうち CSV の本文で始まる全文、長文は原稿の長文Aと記事の題名で形を見る。
 */
function loadPosts(dataDir) {
  const need = ['content.csv', 'coding.json', 'x_meta.json', 'longposts.json', 'manuscripts.json'];
  const lost = need.filter((f) => !fs.existsSync(path.join(dataDir, f)));
  if (lost.length) throw fail('BAD_ARG', `data に無いファイル: ${lost.join(', ')}（${dataDir}）`);
  const J = (f) => readJson(path.join(dataDir, f), f);
  const rows = parseCsv(fs.readFileSync(path.join(dataDir, 'content.csv'), 'utf8'));
  if (!rows.length || !('ポストID' in rows[0]) || !('インプレッション数' in rows[0])) throw fail('BAD_ARG', 'content.csv に ポストID・インプレッション数 の列が無い');
  const coding = new Map((J('coding.json').rows || []).map((r) => [r.id, r]));
  const meta = new Map((J('x_meta.json').rows || []).map((r) => [r.id, r]));
  const lpById = new Map((J('longposts.json').posts || []).map((p) => [p.id, p]));
  const files = new Map((J('manuscripts.json').files || []).map((f) => [f.file, f]));
  const excluded = { repost: 0, mention: 0, quote: 0, reply_other: 0, reply_self: 0, unmatched: 0 };
  const posts = [];
  let maxT = 0;
  for (const r of rows) {
    const t = r['ポスト本文'] || '';
    const id = r['ポストID'];
    if (!/^\d+$/.test(id || '')) continue;
    const at = jstOfId(id).getTime();
    maxT = Math.max(maxT, at);
    const c = coding.get(id) || {};
    const m = meta.get(id) || {};
    if (/^RT @/.test(t)) { excluded.repost++; continue; }
    if (/@\w/.test(t)) { excluded.mention++; continue; }
    if (m.quote) { excluded.quote++; continue; }
    if (m.reply === 'other') { excluded.reply_other++; continue; }
    if (m.reply === 'self') { excluded.reply_self++; continue; }
    const body = t.replace(/https?:\/\/\S+/g, '').trim();
    const lp = c.kind === 'long' ? lpById.get(id) : null;
    const cls = lp && lp.A ? '長文' : c.kind === 'short' ? '短文' : null;
    let text = null;
    if (cls === '短文') {
      const shorts = (files.get(c.file) || {}).shorts || [];
      const hit = body ? shorts.find((s) => squash(s.text).startsWith(squash(body))) : null;
      text = hit ? hit.text : null;
    } else if (cls === '長文') text = lp.A;
    if (!cls || !text) { excluded.unmatched++; continue; }
    posts.push({
      id, at, date: new Date(at).toISOString().slice(0, 10), cls, imp: num(r['インプレッション数']),
      text, title: cls === '長文' ? lp.title || lp.article_title || '' : '', file: c.file || (lp && lp.file) || null,
    });
  }
  // 直前に出した同じ種類の投稿の形と、直前の数本の最初の言葉（S-V-01〜03・L-V-01〜04 が比べる）
  posts.sort((a, b) => a.at - b.at);
  const seen = { 短文: [], 長文: [] };
  for (const p of posts) {
    linkPrev(p, seen[p.cls]);
    seen[p.cls].push(p);
  }
  return { rows, posts, excluded, maxT };
}

/** 3日以上たった投稿に相対表示（前後7日の同じ種類の表示の中央値で割った値）を付ける */
function attachRel(posts, maxT) {
  const settled = posts.filter((p) => (maxT - p.at) / 86400e3 >= SETTLE_DAYS);
  const out = [];
  for (const p of settled) {
    const nb = settled.filter((q) => q.cls === p.cls && Math.abs(q.at - p.at) <= NEIGHBOR_DAYS * 86400e3).map((q) => q.imp);
    const m = median(nb);
    if (nb.length < MIN_NEIGHBORS || !(m > 0)) continue;
    out.push({ ...p, rel: p.imp / m });
  }
  return { settled: out, young: posts.length - settled.length, fewNeighbors: settled.length - out.length };
}

/** 前回の CSV と比べて、経過日数ごとの1日の伸びを出す（3日以上たった投稿が伸び続けていないかの確かめ） */
function settleCheck(rows, prevRows, maxT) {
  if (!prevRows) return null;
  const prevImp = new Map(prevRows.map((r) => [r['ポストID'], num(r['インプレッション数'])]));
  let prevMax = 0;
  for (const r of prevRows) if (/^\d+$/.test(r['ポストID'] || '')) prevMax = Math.max(prevMax, jstOfId(r['ポストID']).getTime());
  const gap = Math.max(1, Math.round((maxT - prevMax) / 86400e3));
  const bins = [[0, 1], [1, 2], [2, 3], [3, 5], [5, 8], [8, 15], [15, 9999]];
  const both = rows.filter((r) => prevImp.has(r['ポストID']) && /^\d+$/.test(r['ポストID'] || ''))
    .map((r) => ({ age: (prevMax - jstOfId(r['ポストID']).getTime()) / 86400e3, cur: num(r['インプレッション数']), pv: prevImp.get(r['ポストID']) }));
  const out = bins.map(([a, b]) => {
    const g = both.filter((x) => x.age >= a && x.age < b);
    const inc = g.reduce((s, x) => s + x.cur - x.pv, 0);
    const base = g.reduce((s, x) => s + x.pv, 0);
    return { from: a, to: b === 9999 ? null : b, n: g.length, per_day: base ? round(inc / base / gap, 4) : null };
  });
  const late = both.filter((x) => x.age >= SETTLE_DAYS);
  const lateBase = late.reduce((s, x) => s + x.pv, 0);
  const lateGrowth = lateBase ? late.reduce((s, x) => s + x.cur - x.pv, 0) / lateBase / gap : null;
  return { gap_days: gap, bins: out, late_per_day: round(lateGrowth, 4), ok: lateGrowth == null ? null : lateGrowth <= SETTLE_WARN };
}

// ---------------------------------------------------------------- 形の判定（言葉の中身は見ない）

const JARGON = /Claude ?Code|プロンプト|スキル|サブエージェント|MCP|Codex|ハーネス|エージェント|GPT|LLM|API|JSON|プラグイン|コンテキスト|フック|Skill/;
const QUESTION = /[？?]|ませんか|ですか|でしょうか|ないですか/;
const SPEAKER = /^(僕|私|今日|昨日|先日|今週|最近|この前|今朝|午前|先週|今年|今月)/;
const REPORT = /しました|してきました|決まり|なりました|始めました/;
// 読む人の日常の場面に出やすい言葉（粗い目印。文脈は見ていない）
const SCENE = /のに|とき|時に|たら|つい|毎回|いつも|気づいたら|気がつくと|ばかり|結局|なかなか|どうしても|ありませんか|ないですか|ことある|がち/;
const STEP = /てみてください|てみて|しませんか|ましょう|からでいい|だけでいい|から始め|てください/;
const MUTTER = /(な|なぁ|かな|ないとな|なと|こう|たい|よう)[。！]?$/;
// 長文の末尾に毎回付く挨拶・告知の段（本文の締めはその前の段で見る）
const GREETING = /ありがとうございました|よろしくお願いします|また明日も投稿します/;
const NOTICE = /YouTube|チャンネル登録|勉強会|イベント|交流会|プロフィール|固定(の)?(投稿|ポスト)|概要欄|遊びに来|足を運|ご連絡ください|お知らせ|^【.+】$/;

// ハッシュタグ・区切り線・URL だけの行は形に数えない
const linesOf = (t) => String(t || '').split('\n').map((l) => l.trim()).filter((l) => l && !/^#\S/.test(l) && !/^[=＝-]{4,}$/.test(l) && !/^https?:\/\/\S+$/.test(l));
const parasOf = (t) => String(t || '').split(/\n\s*\n/).map((x) => linesOf(x).join('\n')).filter(Boolean);
const first = (p) => linesOf(p.text)[0] || '';
const firstTwo = (p) => linesOf(p.text).slice(0, 2).join('');
const last = (p) => linesOf(p.text).at(-1) || '';
// 告知の始まりの段（「最後に、イベントのお知らせです」「ちょっと告知です」）。告知が何段も続き、途中の段に告知の語が無くても、ここから後ろを外す
// お知らせの言い方が無い告知（「12月6日に、明石で開く交流会のためです。」）は、日付と会の名前がある行が「開きます・開催します・〜です」で終わるときに拾う。
// 「12月6日に交流会を開きたくて、準備を進めています。」のように本文で会に触れるだけの行は、終わり方が違うので拾わない（2026-10-31 に長文195本で比べ、外れは0件）
const NOTICE_OPEN = /告知です|告知させて|お知らせです|お知らせさせて|^(?=.*\d+月\d+日)(?=.*(交流会|勉強会|イベント)).*(開きます|開催します|させていただきます|のためです|(交流会|勉強会|イベント)です)[。！!]?$/m;
// 長文の一番最後に置く問い合わせ先の案内（案内文の後ろに URL だけの行が続く段。skills/run-x-longpost-create/references/crosslinks-guide.md）。
// 語だけでは外さない（本文の締めが「ご相談」に触れることがあるため）。URL だけの行で終わることも条件にする
const CONTACT = /お問い合わせ|ご相談|ご質問|ホームページ/;
const contactParas = (t) => new Set(String(t || '').split(/\n\s*\n/)
  .filter((x) => CONTACT.test(x) && /^https?:\/\/\S+$/.test(x.trim().split('\n').at(-1).trim()))
  .map((x) => linesOf(x).join('\n')));
// 長文: 告知の始まりの段から後ろを外し、末尾から挨拶・告知・問い合わせ先の案内の段を外した後の最後の行。全部外れたら元の最後の行
const bodyLast = (p) => {
  const paras = parasOf(p.text);
  const open = paras.findLastIndex((x, i) => i > 0 && NOTICE_OPEN.test(x));
  if (open > 0) paras.length = open;
  const contact = contactParas(p.text);
  while (paras.length > 1 && (GREETING.test(paras.at(-1)) || NOTICE.test(paras.at(-1)) || contact.has(paras.at(-1)))) paras.pop();
  return linesOf(paras.at(-1)).at(-1) || last(p);
};
// 投稿9の一番最後に置く動画への案内（案内文の後ろに youtu.be / youtube.com の URL だけの行が続く段。正本は上と同じ）も、締めとして読まない。
// 読むと「動画でも話しています」の形が、次のファイルの投稿1の締めと毎回比べられる。案内の段しか無ければ元の最後の行
const VIDEO_URL_LINE = /^https?:\/\/(?:www\.|m\.)?(?:youtu\.be|youtube\.com)\/\S+$/;
// 短文の段の並び（S-F-01・S-F-02）と最後の段の行数（S-E-04）も、この案内を外した段で数える
const postParas = (p) => {
  const paras = String(p.text || '').trim().split(/\n\s*\n/);
  if (paras.length > 1 && VIDEO_URL_LINE.test(paras.at(-1).trim().split('\n').at(-1).trim())) paras.pop();
  const rest = parasOf(paras.join('\n\n'));
  return rest.length ? rest : parasOf(p.text);
};
const postLast = (p) => linesOf(postParas(p).at(-1)).at(-1) || last(p);
const isScene = (s, head) => SCENE.test(s) && !JARGON.test(s) && !SPEAKER.test(head) && !REPORT.test(head);
const NUMBER = /\d|[一二三四五六七八九十]+(つ|個|回|年|日|人|時間|分|割|倍|件|本|週)/;

// 入り方の形。1つの投稿に1つだけ、上から先に当たった形を付ける。
// 読む人の場面から入るのは方針（S-O-10・L-O-03）で、ここで分けるのはその場面への入り方
const OPEN_FORMS = ['専門語', '問いかけ', 'かぎかっこ', '数字', '報告', '話し手の出来事', '言い切り'];
const TITLE_FORMS = ['専門語', '問い', 'かぎかっこ', '数字', '僕', '言い切り'];
// 入口は読む人の場面（方針）なので、次に入れ替える形の候補にしない
const NOT_ROTATE = ['専門語', '報告', '話し手の出来事'];
const openForm = (p) => {
  const h = first(p);
  if (JARGON.test(firstTwo(p))) return '専門語';
  if (QUESTION.test(h)) return '問いかけ';
  if (/「/.test(h)) return 'かぎかっこ';
  if (NUMBER.test(h)) return '数字';
  if (REPORT.test(h)) return '報告';
  if (SPEAKER.test(h)) return '話し手の出来事';
  return '言い切り';
};
const titleForm = (p) => {
  const t = String(p.title || '');
  if (JARGON.test(t)) return '専門語';
  if (/なぜ|どうして|どうすれば|[？?]|のか/.test(t)) return '問い';
  if (/「/.test(t)) return 'かぎかっこ';
  if (NUMBER.test(t)) return '数字';
  if (/僕/.test(t)) return '僕';
  return '言い切り';
};

// 1行目の最初の言葉: 先頭のかっこを外し、最初の助詞・句読点の手前まで（6字まで。ひらがなで始まるときは2字から）。
// 「今、」「今は」→「今」、「AIとの」→「AI」。語の区切りは見ていない粗い目印で、片方がもう片方の頭と同じなら同じと見る（「今」と「今日」も同じ）
const HEAD_END = '(?=から|まで|って|[はがもでにをとのへや、。，．！!？?\\s」』）)】]|$)';
const HEAD_RE = [new RegExp(`^(.+?)${HEAD_END}`, 'u'), new RegExp(`^(.{2,}?)${HEAD_END}`, 'u')];
const headOf = (line) => {
  const s = String(line || '').replace(/^[「『（(【\s]+/, '');
  const m = s.match(HEAD_RE[/^[ぁ-ゖ]/.test(s) ? 1 : 0]);
  return [...(m ? m[1] : s)].slice(0, 6).join('');
};
const sameHead = (a, b) => !!a && !!b && (a.startsWith(b) || b.startsWith(a));

// 締めの形。1つの投稿に1つだけ、上から先に当たった形を付ける（短文は最後の行、長文は挨拶・告知の段の前の行）。
// 文末の言い方だけを見る粗い目印（「〜したいと思います」は願い、「〜と思っています」は思い。「ありがたいです」は願いでなく実感）
const END_RULES = [
  ['問いかけ', QUESTION],
  ['案内', /共有させて|コメント欄|教えて(ください|いただ)|お待ちして|ご連絡/],
  ['一歩の誘い', STEP],
  ['独り言', MUTTER],
  ['願い', /(?<!が|めで)たい(です|と思|なと思)/],
  ['思い', /と思(い|っ)/],
  ['実感', /気づ|気付|分かりました|わかりました|できました|感じ(て|ま)|ありがたい|良かった|よかった/],
  ['報告', /ました[。！!]?$/],
  ['決意', /(て|で)いきます|します[。！!]?$|やります|進めます|行きます|ます[！!]$/],
  ['今の様子', /(て|で)い?ます[。]?$|あります[。]?$/],
];
const END_FORMS = [...new Set(END_RULES.map(([f]) => f)), '言い切り'];
// 次に入れ替える締めの候補にしない形（案内は告知の段の決まり、問いかけ・独り言は本人の声と材料で決まる: S-E-01・S-E-03）
const END_NOT_ROTATE = ['案内', '問いかけ', '独り言'];
const endForm = (s) => (END_RULES.find(([, re]) => re.test(s)) || ['言い切り'])[0];
const endLine = (p) => (p.cls === '長文' ? bodyLast(p) : postLast(p));
// 一歩の誘いは言い回し（てみてください・からでいい など）まで見る。一歩で終える決まり（S-E-02・L-E-01）があるので、形だけでは回せない
const endKey = (p) => {
  const s = endLine(p);
  const f = endForm(s);
  const m = f === '一歩の誘い' ? s.match(STEP) : null;
  return m ? `${f}（${m[0]}）` : f;
};
// 締めの言い回し: 句読点を除いた最後の5字（「ていきます」「きたいです」など）
const tailOf = (s) => [...squash(s).replace(/[。、，．！!？?…」』）)]+$/, '')].slice(-5).join('');

const formsOf = (p) => ({
  open: openForm(p), title: p.cls === '長文' ? titleForm(p) : null,
  head: headOf(first(p)), end: endForm(endLine(p)), end_key: endKey(p), tail: tailOf(endLine(p)),
});
/** 直前の同じ種類の投稿（古い順の before）から、prev（直前の形）と recentHeads（直前 HEAD_BACK 本の最初の言葉）を付ける */
const linkPrev = (p, before) => {
  p.prev = before.length ? formsOf(before.at(-1)) : null;
  p.recentHeads = before.slice(-HEAD_BACK).map((q) => headOf(first(q)));
};
const headHit = (p) => !!p.recentHeads && p.recentHeads.some((h) => sameHead(h, headOf(first(p))));

const LINE_RULE = '1行の長さは改行の決まり（投稿1〜8は1行15〜17字前後・BR6/BR7）で決まる。学びで1行の長さを動かさない';
const JARGON_RULE = `入口は AI に詳しくない人にも分かる言葉で、という方針（${POLICY_DATE}）と逆向き。表示が多いのは AI に関心のある人に見られているからかもしれず、CSV からは誰が見たかは分からない`;
const SOURCE_NOTE = '（文字起こしにあるものだけ）';

/**
 * 形の一覧。id は変えない（正本の履歴と当てた記録がこの id でつながる）。
 * fixed: 本人の方針から試す形（向きを固定して試し中にする）。policy.against: この向きになったら「当てない」
 * among: 比べる投稿をこの条件に当たるものに絞る（専門語を含む投稿だけ、など）
 */
const CATALOG = [
  { id: 'S-O-01', scope: '短文', where: '書き出し', label: '1行目が15字以下', test: (p) => squash(first(p)).length <= 15,
    rule: { yes: '1行目を15字以下で切る', no: '1行目を16字以上にする' }, policy: { against: 'any', reason: LINE_RULE } },
  { id: 'S-O-02', scope: '短文', where: '書き出し', label: '1行目が26字以上', test: (p) => squash(first(p)).length >= 26,
    rule: { yes: '1行目を26字以上にする', no: '1行目を25字以下にする' }, policy: { against: 'any', reason: LINE_RULE } },
  { id: 'S-O-03', scope: '短文', where: '書き出し', label: '1行目が話し手の出来事から（僕・今日・最近 など）', test: (p) => SPEAKER.test(first(p)),
    rule: { yes: '1行目を話し手の出来事から始める', no: '1行目を話し手の出来事から始めず、読む人の場面から始める' } },
  { id: 'S-O-04', scope: '短文', where: '書き出し', label: '1行目が問いかけ', test: (p) => QUESTION.test(first(p)),
    rule: { yes: '1行目を読む人への問いかけにする' + SOURCE_NOTE, no: '1行目を問いかけにしない' } },
  { id: 'S-O-05', scope: '短文', where: '書き出し', label: '1行目に専門語', test: (p) => JARGON.test(first(p)),
    rule: { yes: '1行目に専門語を置く', no: '1行目に専門語を置かない' }, policy: { against: 'yes', reason: JARGON_RULE } },
  { id: 'S-O-06', scope: '短文', where: '書き出し', label: '1〜2行目に専門語', test: (p) => JARGON.test(firstTwo(p)),
    rule: { yes: '1〜2行目に専門語を置く', no: '1〜2行目に専門語を置かない' }, policy: { against: 'yes', reason: JARGON_RULE } },
  { id: 'S-O-07', scope: '短文', where: '書き出し', label: '1行目にかぎかっこ（人が口にした言葉）', test: (p) => /「/.test(first(p)),
    rule: { yes: '1行目に、人が口にした言葉をかぎかっこで置く' + SOURCE_NOTE, no: '1行目にかぎかっこを置かない' } },
  { id: 'S-O-08', scope: '短文', where: '書き出し', label: '1行目に数字', test: (p) => NUMBER.test(first(p)),
    rule: { yes: '1行目に数字を置く' + SOURCE_NOTE, no: '1行目に数字を置かない' } },
  { id: 'S-O-09', scope: '短文', where: '書き出し', label: '1行目が報告（しました・決まりました など）', test: (p) => REPORT.test(first(p)),
    rule: { yes: '1行目を出来事の報告にする', no: '1行目を報告で始めず、読む人の場面から始める' } },
  { id: 'S-O-10', scope: '短文', where: '書き出し', label: '1〜2行目が読む人の日常の場面（場面の言葉があり、専門語と話し手の報告が無い）',
    test: (p) => isScene(firstTwo(p), first(p)), fixed: 'yes',
    rule: { yes: '1〜2行目を、AI に詳しくない人も「私のこと？」と思う日常の場面にする。場面は文字起こしにある話から選び、言葉は足さない' } },
  { id: 'S-F-01', scope: '短文', where: '段の並び', label: '段（空行で区切った塊）が4つ以下', test: (p) => postParas(p).length <= 4,
    rule: { yes: '段を4つ以下にまとめる（言葉は変えず、空行の位置だけ変える）', no: '段を5つ以上に分ける（言葉は変えず、空行の位置だけ変える）' } },
  { id: 'S-F-02', scope: '短文', where: '段の並び', label: '段が6つ以上', test: (p) => postParas(p).length >= 6,
    rule: { yes: '段を6つ以上に分ける（言葉は変えず、空行の位置だけ変える）', no: '段を5つ以下にまとめる（言葉は変えず、空行の位置だけ変える）' } },
  { id: 'S-F-03', scope: '短文', where: '段の並び', label: '箇条（①・）がある', test: (p) => /^[①-⑩・]/m.test(p.text),
    rule: { yes: '並ぶ話は ①② や ・ で並べる', no: '箇条にせず、文でつなぐ' } },
  { id: 'S-F-04', scope: '短文', where: '段の並び', label: '1段目が1行だけ', test: (p) => linesOf(parasOf(p.text)[0]).length === 1,
    rule: { yes: '1段目を1行だけにして、空行で次の段へ送る', no: '1段目を2行以上にする' } },
  { id: 'S-F-05', scope: '短文', where: '段の並び', label: '専門語が1段目に無く、2段目より後にある（専門語を含む投稿の中で比べる）',
    among: (p) => JARGON.test(p.text), test: (p) => !JARGON.test(parasOf(p.text)[0] || ''), fixed: 'yes',
    rule: { yes: '専門の言葉が要る投稿は、1段目に出さず2段目より後に出す（1段目は読む人の場面にする）' } },
  { id: 'S-E-01', scope: '短文', where: '終わり方', label: '最後の行が問いかけ', test: (p) => QUESTION.test(postLast(p)),
    rule: { yes: '最後を読む人への問いかけで終える' + SOURCE_NOTE, no: '最後を問いかけで終えない' } },
  { id: 'S-E-02', scope: '短文', where: '終わり方', label: '最後の行が読む人の一歩（〜してみてください・〜からでいい など）', test: (p) => STEP.test(postLast(p)), fixed: 'yes',
    rule: { yes: '最後の段で、時間が取れず困っている事業者が今日できる小さな一歩を1つ渡す。一歩は文字起こしで話したことから取り、型の決まりとぶつかる投稿には当てない' } },
  { id: 'S-E-03', scope: '短文', where: '終わり方', label: '最後の行が独り言（〜かな・〜ないとな など）', test: (p) => MUTTER.test(postLast(p)),
    rule: { yes: '最後を独り言で終える', no: '最後を独り言で終えない' },
    policy: { against: 'any', reason: '独り言で終えるかは本人の声（references/short-post-voice.md）で決まる。学びで動かさない' } },
  { id: 'S-E-04', scope: '短文', where: '終わり方', label: '最後の段が1行だけ', test: (p) => linesOf(postParas(p).at(-1)).length === 1,
    rule: { yes: '最後の段を1行だけにする', no: '最後の段を2行以上にする' } },
  // 同じ形を続けない（本人の指示 2026-10-31）。直前の投稿が無いものは比べない
  { id: 'S-V-01', scope: '短文', where: '書き出し', label: '書き出しの形（問いかけ・かぎかっこ・数字・報告・話し手の出来事・言い切り）が直前の短文と同じ',
    among: (p) => !!p.prev, test: (p) => !!p.prev && openForm(p) === p.prev.open, fixed: 'no',
    rule: { no: '書き出しの形を、直前の投稿（投稿1は前のファイルの最後の投稿）と変える。場面から入るのは変えず、入り方（問いかけ・人が口にした言葉・数字・言い切り）だけ変える。材料は文字起こしにあるものだけ' } },
  { id: 'S-V-02', scope: '短文', where: '終わり方', label: '締めの形（一歩の誘い・思い・願い・決意・実感・言い切り など）が直前の短文と同じ',
    among: (p) => !!p.prev, test: (p) => !!p.prev && endKey(p) === p.prev.end_key, fixed: 'no',
    rule: { no: '締めの言い方を、直前の投稿（投稿1は前のファイルの最後の投稿）と変える。何を話して締めるかは変えず、言い方（思い・願い・決意・実感・言い切り など）だけ変える。一歩で締めるなら、一歩の言い方を直前と変える。言葉は文字起こしから取る' } },
  { id: 'S-V-03', scope: '短文', where: '書き出し', label: `1行目の最初の言葉（今・AI・人の名前 など）が直前${HEAD_BACK}本の短文のどれかと同じ`,
    among: (p) => !!p.recentHeads && p.recentHeads.length > 0, test: headHit, fixed: 'no',
    rule: { no: `1行目の最初の言葉を、直前の${HEAD_BACK}本と変える（「今、」「AIに」で続けて始めない）。場面と中身は変えず、文字起こしにある別の言葉（時・人・場所・数・したこと）から入る。投稿1〜8は今の事実から入る決まりのまま、毎回「今」と言わずに今のことを書く` } },
  { id: 'L-T-01', scope: '長文', where: '書き出し', label: '題名が46字以上', test: (p) => [...squash(p.title)].length >= 46,
    rule: { yes: '題名を46字以上にする（上限50字）', no: '題名を45字以内に収める（決まりの推奨35〜48字のうち短い側）' } },
  { id: 'L-T-02', scope: '長文', where: '書き出し', label: '題名が34字以下', test: (p) => [...squash(p.title)].length <= 34,
    rule: { yes: '題名を34字以下にする', no: '題名を35字以上にする' },
    policy: { against: 'yes', reason: '題名の推奨は35〜48字（references/title-guidelines.md §3.4）。それより短くする学びは題名の決まりとぶつかる' } },
  { id: 'L-T-03', scope: '長文', where: '書き出し', label: '題名に専門語', test: (p) => JARGON.test(p.title),
    rule: { yes: '題名に専門語を置く', no: '題名に専門語を置かない' }, policy: { against: 'yes', reason: JARGON_RULE } },
  { id: 'L-T-04', scope: '長文', where: '書き出し', label: '題名が問いの形（なぜ・どうすれば・〜のか）', test: (p) => /なぜ|どうして|どうすれば|[？?]|のか/.test(p.title),
    rule: { yes: '題名を問いの形にする', no: '題名を問いの形にしない' } },
  { id: 'L-T-05', scope: '長文', where: '書き出し', label: '題名に「僕」', test: (p) => /僕/.test(p.title),
    rule: { yes: '題名に話し手（僕）を入れる', no: '題名に僕を入れない' } },
  { id: 'L-T-06', scope: '長文', where: '書き出し', label: '題名の前半（32字まで）が読む人の日常の場面', test: (p) => isScene([...p.title].slice(0, 32).join(''), p.title), fixed: 'yes',
    rule: { yes: '題名の前半（26〜32字）を、AI に詳しくない人も自分の場面と思える言葉にする。言葉は文字起こしから取る' } },
  { id: 'L-O-01', scope: '長文', where: '書き出し', label: '本文の1行目が問いかけ', test: (p) => QUESTION.test(first(p)),
    rule: { yes: '本文の1行目を読む人への問いかけにする' + SOURCE_NOTE, no: '本文の1行目を問いかけにしない' } },
  { id: 'L-O-02', scope: '長文', where: '書き出し', label: '本文の1行目が話し手の出来事から', test: (p) => SPEAKER.test(first(p)),
    rule: { yes: '本文の1行目を話し手の出来事から始める', no: '本文の1行目を話し手の出来事から始めず、読む人の場面から始める' } },
  { id: 'L-O-03', scope: '長文', where: '書き出し', label: '本文の最初の1〜2行が読む人の日常の場面', test: (p) => isScene(firstTwo(p), first(p)), fixed: 'yes',
    rule: { yes: '本文の最初の1〜2行を、AI に詳しくない人も「私のこと？」と思う日常の場面にする。場面は文字起こしにある話から選ぶ' } },
  { id: 'L-O-04', scope: '長文', where: '書き出し', label: '本文の最初の1〜2行に専門語', test: (p) => JARGON.test(firstTwo(p)),
    rule: { yes: '本文の最初の1〜2行に専門語を置く', no: '本文の最初の1〜2行に専門語を置かない' }, policy: { against: 'yes', reason: JARGON_RULE } },
  { id: 'L-E-01', scope: '長文', where: '終わり方', label: '本文の締め（挨拶・告知の段の前）が読む人の一歩', test: (p) => STEP.test(bodyLast(p)), fixed: 'yes',
    rule: { yes: '本文の最後の段で、時間が取れず困っている事業者が今日できる小さな一歩を1つ渡す。一歩は文字起こしで話したことから取る' } },
  { id: 'L-V-01', scope: '長文', where: '書き出し', label: '題名の形（問い・かぎかっこ・数字・僕・言い切り）が直前の長文と同じ',
    among: (p) => !!p.prev, test: (p) => !!p.prev && titleForm(p) === p.prev.title, fixed: 'no',
    rule: { no: '題名の形を、直前の長文と変える。前半を読む人の場面にするのは変えない。言葉は文字起こしから取る' } },
  { id: 'L-V-02', scope: '長文', where: '書き出し', label: '本文の書き出しの形が直前の長文と同じ',
    among: (p) => !!p.prev, test: (p) => !!p.prev && openForm(p) === p.prev.open, fixed: 'no',
    rule: { no: '本文の書き出しの形を、直前の長文と変える。場面から入るのは変えず、入り方だけ変える。材料は文字起こしにあるものだけ' } },
  { id: 'L-V-03', scope: '長文', where: '終わり方', label: '本文の締め（挨拶・告知の段の前）の形が直前の長文と同じ',
    among: (p) => !!p.prev, test: (p) => !!p.prev && endKey(p) === p.prev.end_key, fixed: 'no',
    rule: { no: '本文の締めの言い方を、直前の長文と変える。最後に一歩を渡すのは変えず（L-E-01）、一歩の言い方（〜してみてください・〜からでいい・〜だけでいい など）を直前と変える。言葉は文字起こしから取る' } },
  { id: 'L-V-04', scope: '長文', where: '書き出し', label: `本文1行目の最初の言葉が直前${HEAD_BACK}本の長文のどれかと同じ`,
    among: (p) => !!p.recentHeads && p.recentHeads.length > 0, test: headHit, fixed: 'no',
    rule: { no: `本文1行目の最初の言葉を、直前の${HEAD_BACK}本の長文と変える。場面から入るのは変えず、文字起こしにある別の言葉から入る` } },
];
const CATALOG_BY_ID = new Map(CATALOG.map((c) => [c.id, c]));

// ---------------------------------------------------------------- 比べ方

function erf(x) {
  const t = 1 / (1 + 0.3275911 * x);
  return 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
}

/** Mann-Whitney の U（正規近似）による両側の p と AUC */
function mannWhitney(a, b) {
  const all = [...a.map((v) => [v, 0]), ...b.map((v) => [v, 1])].sort((x, y) => x[0] - y[0]);
  const rank = new Array(all.length);
  for (let i = 0; i < all.length;) {
    let j = i;
    while (j + 1 < all.length && all[j + 1][0] === all[i][0]) j++;
    for (let k = i; k <= j; k++) rank[k] = (i + j) / 2 + 1;
    i = j + 1;
  }
  let r1 = 0;
  all.forEach((x, i) => { if (!x[1]) r1 += rank[i]; });
  const n1 = a.length;
  const n2 = b.length;
  const U = r1 - (n1 * (n1 + 1)) / 2;
  const sd = Math.sqrt((n1 * n2 * (n1 + n2 + 1)) / 12);
  const z = sd ? (U - (n1 * n2) / 2) / sd : 0;
  return { p: 2 * (1 - 0.5 * (1 + erf(Math.abs(z) / Math.SQRT2))), auc: U / (n1 * n2) };
}

const relMedian = (ps) => median(ps.map((p) => p.rel));

/** 当たる・当たらないで相対表示を比べる。halfCut で前半・後半に分けて向きがそろうかも見る */
function evidenceOf(item, posts, halfCut) {
  const pool = posts.filter((p) => p.cls === item.scope && (!item.among || item.among(p)));
  const yes = pool.filter((p) => item.test(p));
  const no = pool.filter((p) => !item.test(p));
  const ev = { n_yes: yes.length, n_no: no.length, rel_yes: null, rel_no: null, ratio: null, p: null, auc: null, halves: [],
    basis: `投稿から${SETTLE_DAYS}日以上たった${item.scope}${item.among ? '（条件に当たる投稿の中）' : ''} ${pool.length}本・前後${NEIGHBOR_DAYS}日の同じ種類の中央値で割った相対表示` };
  if (yes.length < 3 || no.length < 3) return ev;
  const mw = mannWhitney(yes.map((p) => p.rel), no.map((p) => p.rel));
  ev.rel_yes = round(relMedian(yes));
  ev.rel_no = round(relMedian(no));
  ev.ratio = round(relMedian(yes) / relMedian(no));
  ev.p = round(mw.p, 4);
  ev.auc = round(mw.auc);
  for (const [label, inHalf] of [[`前半（〜${prevDay(halfCut)}）`, (p) => p.date < halfCut], [`後半（${halfCut}〜）`, (p) => p.date >= halfCut]]) {
    const y = yes.filter(inHalf);
    const n = no.filter(inHalf);
    ev.halves.push({ label, n_yes: y.length, n_no: n.length, ratio: y.length >= 3 && n.length >= 3 ? round(relMedian(y) / relMedian(n)) : null });
  }
  return ev;
}

function prevDay(date) {
  return new Date(Date.parse(date + 'T00:00:00Z') - 86400e3).toISOString().slice(0, 10);
}

/** 強さ: 少ない（どちらかが10本未満）/ 揺れ（向きがそろわない・p≥0.2・差5%未満）/ 確か / 傾向 */
function strengthOf(ev) {
  if (ev.ratio == null || ev.n_yes < MIN_SIDE || ev.n_no < MIN_SIDE) return '少ない';
  const comparable = ev.halves.filter((h) => h.ratio != null);
  const sameDir = comparable.every((h) => h.ratio !== 1 && (h.ratio > 1) === (ev.ratio > 1));
  if (!sameDir || ev.p >= 0.2 || Math.abs(Math.log(ev.ratio)) < Math.log(SMALL)) return '揺れ';
  const bigHalves = ev.halves.length === 2 && ev.halves.every((h) => h.n_yes >= MIN_SIDE && h.n_no >= MIN_SIDE);
  return ev.p < 0.05 && bigHalves ? '確か' : '傾向';
}

/** 試し始めた日より後に出した投稿で、寄せる側とその逆を比べる */
function checkAfter(item, posts, since, favored) {
  const pool = posts.filter((p) => p.cls === item.scope && p.date > since && (!item.among || item.among(p)));
  const on = pool.filter((p) => item.test(p) === (favored === 'yes'));
  const off = pool.filter((p) => item.test(p) !== (favored === 'yes'));
  const res = { since, n_on: on.length, n_off: off.length, rel_on: null, rel_off: null, ratio: null, verdict: 'まだ数が足りない' };
  if (on.length && off.length) {
    res.rel_on = round(relMedian(on));
    res.rel_off = round(relMedian(off));
    res.ratio = round(relMedian(on) / relMedian(off));
  }
  if (on.length < MIN_CHECK || off.length < MIN_CHECK) return res;
  res.verdict = res.ratio >= WORKED ? '効いた' : res.ratio <= MISSED ? '外した' : '差が小さい（続けて見る）';
  return res;
}

// ---------------------------------------------------------------- 当てた記録

/**
 * 投稿ファイル1本から、形を見る単位（短文の各投稿・長文A）を取り出す。
 * prevFiles（前の投稿ファイル。古い順の配列か1本）を渡すと、直前の投稿の形を prev に、直前の数本の最初の言葉を
 * recentHeads に入れる（投稿1と長文は前のファイルの最後の短文・長文、投稿2以降は1つ前の投稿）
 */
function unitsOfFile(file, prevFiles) {
  const parts = lib().extractParts(fs.readFileSync(file, 'utf8'));
  const units = parts.shorts.map((text, i) => ({ part: 'short', n: i + 1, cls: '短文', text, title: '' }));
  if (parts.longA) {
    // 長文Aの1行目の「# 題名」は題名として扱い、本文の書き出しは次の行から見る（measure が読む longposts.json の A に題名の行は無い）
    const head = parts.longA.match(/^\s*#[ \t]+([^\n]+)\n?/);
    const text = head ? parts.longA.slice(head[0].length) : parts.longA;
    const title = head ? head[1].trim() : parts.title.split('\n')[0].replace(/^\s*[-・]\s*/, '').trim();
    units.push({ part: 'long', n: null, cls: '長文', text, title });
  }
  const before = { 短文: [], 長文: [] };
  for (const f of [].concat(prevFiles || []).filter(Boolean)) for (const u of unitsOfFile(f)) before[u.cls].push(u);
  for (const u of units) {
    linkPrev(u, before[u.cls]);
    before[u.cls].push(u);
  }
  return units;
}

const sortedPostFiles = (dir) => lib().listPostFiles(dir).sort((a, b) => a.date.localeCompare(b.date) || a.mtime - b.mtime);

/** 予約分（ファイル名の日付が暦に無い回。例 2026-99-99）か。直近の数え方と「前のファイル」に入れない。0000-00-00 は数えない */
const isReserved = (x) => lib().isReservedDate(x.date);

/** dir の投稿ファイルのうち、date より前の新しい n 本（古い順。無ければ空。予約分は入れない） */
function prevPostFiles(dir, date, n = HEAD_BACK) {
  if (!dir || !fs.existsSync(dir)) return [];
  return sortedPostFiles(dir).filter((x) => x.date < date && !isReserved(x)).slice(-n).map((x) => x.file);
}
/** prevPostFiles が外した予約分（date より前に並ぶもの）の名前。無ければ空 */
function reservedBefore(dir, date) {
  if (!dir || !fs.existsSync(dir)) return [];
  return sortedPostFiles(dir).filter((x) => x.date < date && isReserved(x)).map((x) => x.name);
}
/** dir の投稿ファイルのうち、date より前でいちばん新しいもの（無ければ null） */
const prevPostFile = (dir, date) => prevPostFiles(dir, date, 1)[0] || null;

/** 投稿1本の形（brief・variety が数える）。first は1行目そのもの（長文と投稿9の書き出しが同じかを見る） */
const formRow = (date, u) => ({ date, part: u.part, n: u.n, ...formsOf(u), first: squash(first(u)) });

/**
 * 直近の投稿ファイル RECENT_FILES 本から、短文と長文の形（入り方・最初の言葉・締め）を古い順に並べる（brief が読む）。
 * 予約分は数えず、外したときだけ reserved（ファイル名）を足す
 */
function recentForms(dir) {
  if (!dir || !fs.existsSync(dir)) return null;
  const sorted = sortedPostFiles(dir);
  const files = sorted.filter((x) => !isReserved(x)).slice(-RECENT_FILES);
  if (!files.length) return null;
  const shorts = [];
  const longs = [];
  for (const f of files) {
    for (const u of unitsOfFile(f.file)) (u.cls === '短文' ? shorts : longs).push(formRow(f.date, u));
  }
  const reserved = sorted.filter(isReserved).map((x) => x.name);
  return { files: files.map((f) => f.date), shorts, longs, ...(reserved.length ? { reserved } : {}) };
}

/** 当てた記録を読み、学びごとに「当てた・外した・本人が戻した」を数える */
function readApplied(appliedDir, postDir) {
  const tally = new Map();
  const add = (id) => {
    if (!tally.has(id)) tally.set(id, { applied: 0, skipped: 0, reverted: 0, checked: 0 });
    return tally.get(id);
  };
  const summary = { records: 0, broken: 0, missing_files: 0 };
  if (!appliedDir || !fs.existsSync(appliedDir)) return { tally, summary };
  let byName = null;
  for (const f of fs.readdirSync(appliedDir).filter((x) => x.endsWith('.json')).sort()) {
    let rec;
    try {
      rec = JSON.parse(fs.readFileSync(path.join(appliedDir, f), 'utf8'));
    } catch (e) {
      summary.broken++;
      continue;
    }
    if (rec.schema !== APPLIED_SCHEMA) { summary.broken++; continue; }
    summary.records++;
    (rec.applied || []).forEach((id) => add(id).applied++);
    (rec.skipped || []).forEach((s) => add(s.id).skipped++);
    if (!byName) byName = new Map(fs.existsSync(postDir) ? lib().listPostFiles(postDir).map((x) => [x.name, x.file]) : []);
    const file = byName.get(String(rec.file || '').normalize('NFC'));
    if (!file) { summary.missing_files++; continue; }
    const now = unitsOfFile(file, prevPostFiles(postDir, rec.date));
    const favoredOf = new Map((rec.learnings || []).map((l) => [l.id, l.favored]));
    for (const d of rec.detections || []) {
      const u = now.find((x) => x.part === d.part && x.n === d.n);
      for (const id of rec.applied || []) {
        const item = CATALOG_BY_ID.get(id);
        if (!item || !d.on || d.on[id] !== true || item.scope !== (d.part === 'long' ? '長文' : '短文')) continue;
        if (u && item.among && !item.among(u)) continue;
        const t = add(id);
        t.checked++;
        if (!u || item.test(u) !== (favoredOf.get(id) === 'yes')) t.reverted++;
      }
    }
  }
  return { tally, summary };
}

// ---------------------------------------------------------------- 状態の決め方

function decide(item, ev, prev, ctx) {
  const strength = strengthOf(ev);
  const continuing = prev && ACTIVE.includes(prev.status);
  const favored = item.fixed || (continuing && prev.favored) || (ev.ratio == null ? null : ev.ratio >= 1 ? 'yes' : 'no');
  const blocked = item.policy && (item.policy.against === 'any' || (favored && item.policy.against === favored));
  const t = ctx.tally.get(item.id) || { applied: 0, skipped: 0, reverted: 0, checked: 0 };
  let status;
  let reason = null;
  let since = continuing ? prev.since : null;
  let check = null;
  let note = prev ? '' : '初回の測定';
  // 効いた・自分の表現は、効いた日（worked_since）より後に出した投稿だけで比べ直す
  const worked = continuing && (prev.status === '効いた' || prev.status === OWN);
  let workedSince = worked ? prev.worked_since || prev.since : null;
  const recheck = worked ? checkAfter(item, ctx.posts, workedSince, favored) : null;
  if (blocked) {
    status = '当てない';
    reason = item.policy.reason;
    since = null;
  } else if (prev && prev.status === '当てない' && prev.reason_kind === 'reverted') {
    status = '当てない';
    reason = prev.reason;
  } else if (prev && prev.status === '外した') {
    status = '外した';
    reason = prev.reason;
    check = prev.check || null;
  } else if (continuing) {
    status = prev.status;
    check = checkAfter(item, ctx.posts, since, favored);
    if (t.reverted >= REVERT_LIMIT) {
      status = '当てない';
      reason = `本人が直して当たらなくなった投稿が${t.reverted}本（本人の声を優先）`;
      since = null;
      workedSince = null;
      note = '本人が戻した';
    } else if (worked) {
      if (recheck.verdict === '効いた' && t.reverted === 0) {
        status = OWN;
        note = prev.status === OWN ? `効いた後も ${recheck.ratio}倍` : `効いた後の投稿でも ${recheck.ratio}倍。本人が戻した投稿も無いので自分の表現にした`;
      } else if (recheck.verdict === '外した') {
        status = '試し中';
        since = ctx.today;
        workedSince = null;
        note = `効いた後の投稿では伸びていない（${recheck.ratio}倍）。試し中に戻した`;
      } else if (recheck.verdict === '効いた') {
        // 自分の表現になった後の戻しは、自分の表現のまま数える（REVERT_LIMIT 本で当てない）
        note = prev.status === OWN ? `効いた後も ${recheck.ratio}倍。本人が戻した投稿が${t.reverted}本（${REVERT_LIMIT}本で当てない）` : `効いた後も ${recheck.ratio}倍。本人が戻した投稿が${t.reverted}本あるので自分の表現にはしない`;
      } else note = `効いた後の比べ: ${recheck.verdict}`;
    } else if (check.verdict === '効いた') {
      status = '効いた';
      workedSince = ctx.today;
      note = `試し始めた後で ${check.ratio}倍`;
    } else if (check.verdict === '外した') {
      if (item.fixed) {
        note = '表示は伸びていない。方針から試す形なので、続けるかは本人が決める';
      } else {
        status = '外した';
        reason = `試し始めた後の投稿で、寄せた側の相対表示が逆側の${check.ratio}倍（伸びなかった）`;
        note = '外した';
      }
    } else note = check.verdict;
  } else if (item.fixed || strength === '確か' || strength === '傾向') {
    status = '試し中';
    since = ctx.today;
    note = note || '試し始めた';
  } else {
    status = '記録のみ';
    reason = strength === '少ない' ? `当たる・当たらないのどちらかが${MIN_SIDE}本未満` : '前半と後半で向きがそろわない、差が小さい、または p が0.2以上';
  }
  const rule = (favored && item.rule[favored]) || item.rule.yes || item.label;
  const history = (prev && Array.isArray(prev.history) ? prev.history.filter((h) => h.date !== ctx.today) : []);
  history.push({ date: ctx.today, strength, status, ratio: ev.ratio, note: note || null });
  return {
    id: item.id, scope: item.scope, where: item.where, label: item.label, rule, favored,
    basis: item.fixed ? '方針' : 'データ', evidence: ev, strength, status, reason,
    reason_kind: reason ? (blocked ? 'policy' : status === '当てない' ? 'reverted' : status === '外した' ? 'missed' : 'record') : null,
    since: ACTIVE.includes(status) ? since : null, check,
    worked_since: status === '効いた' || status === OWN ? workedSince : null, recheck,
    records: { applied: t.applied, skipped: t.skipped, checked: t.checked, reverted: t.reverted },
    history,
  };
}

function validateState(s, where) {
  if (!s || s.schema !== SCHEMA) throw fail('BAD_ARG', `${where} の schema が ${SCHEMA} でない`);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s.measured || '')) throw fail('BAD_ARG', `${where} の measured が YYYY-MM-DD でない`);
  if (!Array.isArray(s.learnings)) throw fail('BAD_ARG', `${where} に learnings が無い`);
  const seen = new Set();
  for (const l of s.learnings) {
    if (!l.id || seen.has(l.id)) throw fail('BAD_ARG', `${where} の id が空か重複: ${l.id}`);
    seen.add(l.id);
    if (!['短文', '長文'].includes(l.scope) || !['書き出し', '段の並び', '終わり方'].includes(l.where)) throw fail('BAD_ARG', `${where} の ${l.id} の scope か where が違う`);
    if (!STATUSES.includes(l.status) || !STRENGTHS.includes(l.strength)) throw fail('BAD_ARG', `${where} の ${l.id} の status か strength が違う`);
    if (!l.rule) throw fail('BAD_ARG', `${where} の ${l.id} に rule が無い`);
  }
  return s;
}

/**
 * 入り方の形ごとの本数と相対表示（3日以上たった投稿）と、データの最後の RECENT_DAYS 日に出した本数。
 * recent_repeat は直近の投稿のうち、直前の同じ種類の投稿と同じ形だった本数（same）と、直前がある本数（pairs）
 */
function formStats(settled, posts, dataUntil) {
  const from = new Date(Date.parse(dataUntil + 'T00:00:00Z') - (RECENT_DAYS - 1) * 86400e3).toISOString().slice(0, 10);
  const kinds = [
    { key: 'short_open', label: '短文の書き出しの形', cls: '短文', of: openForm, prevOf: (q) => q.open, forms: OPEN_FORMS },
    { key: 'long_open', label: '長文の本文の書き出しの形', cls: '長文', of: openForm, prevOf: (q) => q.open, forms: OPEN_FORMS },
    { key: 'long_title', label: '長文の題名の形', cls: '長文', of: titleForm, prevOf: (q) => q.title, forms: TITLE_FORMS },
    { key: 'short_end', label: '短文の締めの形', cls: '短文', of: (p) => endForm(endLine(p)), prevOf: (q) => q.end, forms: END_FORMS },
    { key: 'long_end', label: '長文の本文の締めの形', cls: '長文', of: (p) => endForm(endLine(p)), prevOf: (q) => q.end, forms: END_FORMS },
  ];
  return kinds.map((k) => {
    const old = settled.filter((p) => p.cls === k.cls);
    const recent = posts.filter((p) => p.cls === k.cls && p.date >= from);
    const paired = recent.filter((p) => p.prev);
    return {
      key: k.key, label: k.label, recent_from: from, recent_n: recent.length,
      recent_repeat: { same: paired.filter((p) => k.of(p) === k.prevOf(p.prev)).length, pairs: paired.length },
      forms: k.forms.map((form) => {
        const ps = old.filter((p) => k.of(p) === form);
        return { form, n: ps.length, rel: ps.length >= 3 ? round(relMedian(ps)) : null, recent: recent.filter((p) => k.of(p) === form).length };
      }),
    };
  });
}

function measure(o) {
  const today = o.today || todayJst();
  const dir = o.dir || defaultDir();
  const statePath = o.state || reachPaths(dir).state;
  const appliedDir = o['applied-dir'] || reachPaths(dir).applied;
  const { rows, posts, excluded, maxT } = loadPosts(o.data);
  const { settled, young, fewNeighbors } = attachRel(posts, maxT);
  if (!settled.length) throw fail('NO_TARGET', `投稿から${SETTLE_DAYS}日以上たった長文・短文が無い`);
  const dates = settled.map((p) => p.date).sort();
  const halfCut = dates[Math.floor(dates.length / 2)];
  const prevCsv = path.join(o.data, 'prev_content.csv');
  const settle = settleCheck(rows, fs.existsSync(prevCsv) ? parseCsv(fs.readFileSync(prevCsv, 'utf8')) : null, maxT);
  const prevState = fs.existsSync(statePath) ? validateState(readJson(statePath, '学びの正本'), statePath) : null;
  const prevById = new Map(prevState ? prevState.learnings.map((l) => [l.id, l]) : []);
  const { tally, summary } = readApplied(appliedDir, dir);
  const ctx = { posts: settled, today, tally };
  const learnings = CATALOG.map((item) => decide(item, evidenceOf(item, settled, halfCut), prevById.get(item.id), ctx));
  const kept = prevState ? prevState.learnings.filter((l) => !CATALOG_BY_ID.has(l.id)) : [];
  const notes = [
    '表示が増えても、届けたい相手（時間が取れず困っている事業者）に届いたかは CSV では分からない',
    '形の判定は正規表現と字数で行い、文脈までは見ていない',
    '学びは伸びる保証ではなく、試して確かめるための仮の決まり',
    `入り方の形は1投稿に1つ、${OPEN_FORMS.join('→')}（題名は ${TITLE_FORMS.join('→')}）の順で先に当たった形を付ける`,
    `締めの形は1投稿に1つ、${END_FORMS.join('→')} の順で先に当たった形を付ける（文末の言い方だけを見る。一歩の誘いは言い回しまで分ける）`,
    '1行目の最初の言葉は、最初の助詞・句読点の手前まで（6字まで）を取る粗い目印で、語の区切りは見ていない。「今」と「今日」のように片方が頭なら同じと見る',
  ];
  const dataUntil = new Date(maxT).toISOString().slice(0, 10);
  if (settle && settle.ok === false) notes.push(`投稿から${SETTLE_DAYS}日以上たった投稿が、まだ1日に${(settle.late_per_day * 100).toFixed(1)}%伸びている（${SETTLE_WARN * 100}%を超えた）。経過日数のそろえ方を見直す`);
  const out = {
    schema: SCHEMA, measured: today, data_until: dataUntil, data_dir: o.data,
    generated_at: stampJst(), state_from: prevState ? { path: statePath, measured: prevState.measured } : null,
    method: { settle_days: SETTLE_DAYS, neighbor_days: NEIGHBOR_DAYS, min_neighbors: MIN_NEIGHBORS, half_cut: halfCut, min_side: MIN_SIDE,
      min_check: MIN_CHECK, worked: WORKED, missed: MISSED, small: SMALL, revert_limit: REVERT_LIMIT },
    counts: { rows: rows.length, excluded, posts: posts.length, young, few_neighbors: fewNeighbors,
      short: settled.filter((p) => p.cls === '短文').length, long: settled.filter((p) => p.cls === '長文').length },
    settle, applied: summary, learnings: learnings.concat(kept), forms: formStats(settled, posts, dataUntil), notes,
  };
  writeJsonAtomic(o.out, out);
  if (o.report) {
    fs.mkdirSync(path.dirname(o.report), { recursive: true });
    fs.writeFileSync(o.report, reportText(out));
  }
  const by = (s) => out.learnings.filter((l) => l.status === s).length;
  return { rc: 0, result: { out: o.out, measured: today, short: out.counts.short, long: out.counts.long, own: by(OWN), trying: by('試し中'), worked: by('効いた'), missed: by('外した'), blocked: by('当てない'), record_only: by('記録のみ') } };
}

function evidenceLine(l) {
  const e = l.evidence || {};
  if (e.ratio == null) return `当たる${e.n_yes}本・当たらない${e.n_no}本（比べられる数が無い）`;
  const fav = l.favored === 'no' ? [e.rel_no, e.rel_yes, e.n_no, e.n_yes] : [e.rel_yes, e.rel_no, e.n_yes, e.n_no];
  const r = fav[1] ? round(fav[0] / fav[1], 2) : null;
  return `寄せる側 ${fav[2]}本の相対表示 ${fav[0]}・逆側 ${fav[3]}本 ${fav[1]}（${r}倍・p=${e.p}）`;
}

function reportText(out) {
  const L = [`届け方の学び 測定 ${out.measured}（データ 〜${out.data_until}）`, `短文 ${out.counts.short}本・長文 ${out.counts.long}本（投稿から${out.method.settle_days}日以上・自分への返信を除く）`];
  if (out.settle) L.push(`伸びの止まり方: ${out.method.settle_days}日以上たった投稿の1日の伸び ${(out.settle.late_per_day * 100).toFixed(2)}%（${out.settle.ok ? 'そろえてよい' : '見直す'}）`);
  for (const l of out.learnings) {
    L.push(`${l.id} [${l.scope}・${l.where}・${l.basis}・${l.strength}・${l.status}] ${l.label}`);
    L.push(`  寄せる向き: ${l.rule}`);
    L.push(`  根拠: ${evidenceLine(l)} / 前後半 ${(l.evidence.halves || []).map((h) => `${h.label} ${h.ratio ?? '-'}(${h.n_yes}/${h.n_no})`).join(' ')}`);
    if (l.check) L.push(`  試し始めた後: ${l.check.verdict}（寄せた側${l.check.n_on}本・逆側${l.check.n_off}本・${l.check.ratio ?? '-'}倍）`);
    if (l.recheck) L.push(`  効いた後（${l.recheck.since}より後）: ${l.recheck.verdict}（寄せた側${l.recheck.n_on}本・逆側${l.recheck.n_off}本・${l.recheck.ratio ?? '-'}倍）`);
    if (l.reason) L.push(`  理由: ${l.reason}`);
  }
  for (const k of out.forms || []) {
    const used = k.forms.filter((f) => f.n || f.recent);
    L.push(`${k.label}: ${used.map((f) => `${f.form} ${f.n}本${f.rel == null ? '' : `（${f.rel}）`}・直近${f.recent}`).join(' / ')}　直近${k.recent_n}本のうち直前と同じ形 ${k.recent_repeat.same}/${k.recent_repeat.pairs}`);
  }
  out.notes.forEach((n) => L.push('限界: ' + n));
  return L.join('\n') + '\n';
}

// ---------------------------------------------------------------- promote / brief / record

function promote(o) {
  if (!o.from) throw fail('BAD_ARG', 'promote には --from が要る');
  const statePath = o.state || reachPaths(o.dir || defaultDir()).state;
  const next = validateState(readJson(o.from, '測定結果'), o.from);
  let replaced = null;
  if (fs.existsSync(statePath)) {
    const cur = validateState(readJson(statePath, '学びの正本'), statePath);
    if (next.measured < cur.measured) throw fail('BAD_ARG', `測定日 ${next.measured} が正本の ${cur.measured} より古い`);
    const lost = cur.learnings.filter((l) => !next.learnings.some((n) => n.id === l.id)).map((l) => l.id);
    if (lost.length) throw fail('BAD_ARG', `正本にある学びが測定結果に無い: ${lost.join(', ')}`);
    replaced = cur.measured;
  }
  writeJsonAtomic(statePath, next);
  return { rc: 0, result: { state: statePath, measured: next.measured, replaced } };
}

/** 前回の測定から状態が変わった学び（同じ日に測り直した分は history に残らないので、新しく測り始めた学びだけが出る） */
function changeLines(state, pick) {
  const L = [];
  for (const l of state.learnings.filter(pick)) {
    const h = Array.isArray(l.history) ? l.history : [];
    const cur = h.at(-1);
    const before = h.at(-2);
    if (before && cur && before.status !== cur.status) L.push(`- ${l.id}: ${before.status} → ${cur.status}${cur.note ? `（${cur.note}）` : ''}`);
    else if (state.state_from && cur && cur.note === '初回の測定') L.push(`- ${l.id}: 新しく測り始めた（${l.status}）${l.label}`);
  }
  return L;
}

const countForms = (xs, key) => {
  const c = new Map();
  for (const x of xs) c.set(x[key], (c.get(x[key]) || 0) + 1);
  return [...c].sort((a, b) => b[1] - a[1]);
};

const VARIETY_IDS = ['S-V-01', 'S-V-02', 'S-V-03', 'L-V-01', 'L-V-02', 'L-V-03', 'L-V-04'];
// 最初の言葉を、片方が頭なら同じと見てまとめて数える（短い言葉を代表にする）
const countHeads = (heads) => {
  const groups = [];
  for (const h of [...heads].filter(Boolean).sort((a, b) => a.length - b.length)) {
    const g = groups.find((x) => sameHead(x[0], h));
    if (g) g[1]++;
    else groups.push([h, 1]);
  }
  return groups.sort((a, b) => b[1] - a[1]);
};

/** 直近の投稿ファイルの入り方・最初の言葉・締めの形と、次に変える所（S-V-01〜03・L-V-01〜04 が当てる学びのときだけ決まりを出す） */
function varietyLines(state, recent, scope) {
  const on = (id) => state.learnings.some((l) => l.id === id && ACTIVE.includes(l.status));
  const spare = (key, used, skip) => {
    const k = (state.forms || []).find((f) => f.key === key);
    if (!k) return '';
    const xs = k.forms.filter((f) => f.n >= MIN_SIDE && f.rel != null && f.rel >= 1 && !skip.includes(f.form) && !used.has(f.form));
    return xs.length ? xs.map((f) => `${f.form}（過去${f.n}本・相対表示${f.rel}）`).join('・') : '';
  };
  const pct = (n, all) => Math.round((n / all) * 100);
  const L = [];
  if (!recent) return ['- 投稿ファイルが無いので、直近の形は数えていない'];
  L.push(`- 数えたファイル: ${recent.files.join('・')}（新しい${RECENT_FILES}本）`);
  for (const name of recent.reserved || []) L.push(`- 予約分を外した: ${name}`);
  if (scope !== '長文' && recent.shorts.length) {
    const S = recent.shorts;
    const adj = (key) => S.filter((x, i) => i > 0 && x[key] === S[i - 1][key]).length;
    const c = countForms(S, 'open');
    const e = countForms(S, 'end');
    const h = countHeads(S.map((x) => x.head));
    L.push(`- 短文の書き出し（${S.length}本）: ${c.map(([f, n]) => `${f} ${n}`).join('・')}。隣り合う投稿で同じ形 ${adj('open')}/${S.length - 1}`);
    L.push(`- 短文の締め（${S.length}本）: ${e.map(([f, n]) => `${f} ${n}`).join('・')}。隣り合う投稿で同じ締め ${adj('end_key')}/${S.length - 1}`);
    L.push(`- 短文の1行目の最初の言葉: ${h.filter(([, n]) => n >= 2).map(([w, n]) => `「${w}」${n}`).join('・') || '（2本以上重なった言葉は無し）'}`);
    const lastS = S.at(-1);
    if (on('S-V-01')) {
      L.push(`- 次のファイルの短文: 隣り合う投稿で同じ書き出しの形にしない（言い切りは他の形に当たらない残りなので、続いても数えない）。投稿1は、前のファイルの最後の投稿（${lastS.open}）と別の形から入る（S-V-01）`);
      const top = c.find(([f]) => f !== '言い切り');
      if (top && top[1] * 3 >= S.length) L.push(`- 続いている形: ${top[0]}（${pct(top[1], S.length)}%）。次のファイルでは${top[0]}を${OPEN_MAX}本までにする`);
    }
    if (on('S-V-02')) {
      L.push(`- 次のファイルの短文: 隣り合う投稿で締めの言い方を同じにしない。投稿1は、前のファイルの最後の投稿（${lastS.end_key}・〜${lastS.tail}）と別の言い方で締める（S-V-02）`);
      const [topE, topEN] = e[0];
      if (topEN * 3 >= S.length) L.push(`- 続いている締め: ${topE}（${pct(topEN, S.length)}%）。次のファイルでは${topE}を${END_MAX}本までにする`);
    }
    if (on('S-V-03')) {
      const avoid = [...new Set(S.slice(-HEAD_BACK).map((x) => x.head).filter(Boolean))];
      const often = h.filter(([, n]) => n * 4 >= S.length).map(([w]) => `「${w}」`);
      L.push(`- 次のファイルの投稿1: 1行目を「${avoid.join('」「')}」以外の言葉から入る。投稿2より後も、直前${HEAD_BACK}本と同じ言葉で始めない（S-V-03）${often.length ? `。直近でよく使った言葉: ${often.join('・')}` : ''}`);
    }
    L.push(`- 1ファイルの短文で、同じ書き出しの形（言い切りを除く）・同じ締めの形はそれぞれ${OPEN_MAX}本まで、同じ最初の言葉・同じ締めの言い回し（最後の5字）は${HEAD_MAX}本まで。書いた後に variety で確かめる`);
    const s = spare('short_open', new Set(c.map(([f]) => f)), NOT_ROTATE);
    if (s) L.push(`- 直近で使っていない手持ちの形（短文の書き出し）: ${s}。文字起こしに材料があるときだけ使う`);
    const se = spare('short_end', new Set(e.filter(([, n]) => n >= 2).map(([f]) => f)), END_NOT_ROTATE);
    if (se) L.push(`- 直近で少ない手持ちの締め（短文）: ${se}。その回に話したことで締められるときだけ使う`);
  }
  if (scope !== '短文' && recent.longs.length) {
    const G = recent.longs;
    const lastL = G.at(-1);
    L.push(`- 長文（${G.length}本）: 題名 ${G.map((x) => x.title).join(' → ')}／本文の書き出し ${G.map((x) => x.open).join(' → ')}／本文の締め ${G.map((x) => x.end_key).join(' → ')}／最初の言葉 ${G.map((x) => `「${x.head}」`).join(' → ')}`);
    const two = G.slice(-2);
    if (two.length === 2 && two[0].title === two[1].title) L.push(`- 続いている形: 題名の${lastL.title}が2本続いている`);
    if (two.length === 2 && two[0].open === two[1].open) L.push(`- 続いている形: 本文の書き出しの${lastL.open}が2本続いている`);
    if (two.length === 2 && two[0].end_key === two[1].end_key) L.push(`- 続いている形: 本文の締めの${lastL.end_key}が2本続いている`);
    const rules = [];
    if (on('L-V-01')) rules.push(`題名を「${lastL.title}」以外の形に（L-V-01）`);
    if (on('L-V-02')) rules.push(`本文の書き出しを「${lastL.open}」以外の形に（L-V-02）`);
    if (on('L-V-03')) rules.push(`本文の締めを「${lastL.end_key}」以外の言い方に（L-V-03）`);
    if (on('L-V-04')) rules.push(`本文1行目を「${[...new Set(G.slice(-HEAD_BACK).map((x) => x.head).filter(Boolean))].join('」「')}」以外の言葉から入るように（L-V-04）`);
    if (rules.length) L.push(`- 次の長文: ${rules.join('、')}する`);
    const t = spare('long_title', new Set(G.map((x) => x.title)), NOT_ROTATE);
    if (t) L.push(`- 直近で使っていない手持ちの形（長文の題名）: ${t}。文字起こしに材料があるときだけ使う`);
  }
  const off = VARIETY_IDS.filter((id) => !on(id));
  if (off.length === VARIETY_IDS.length) L.push(`- 形を変える学び（${VARIETY_IDS.join('・')}）は今は当てない（理由は下の一覧）`);
  else if (off.length) L.push(`- 形を変える学びのうち ${off.join('・')} は今は当てない`);
  return L;
}

function briefText(state, statePath, scope, recent) {
  const pick = (l) => scope === 'all' || l.scope === scope;
  const own = state.learnings.filter((l) => pick(l) && l.status === OWN);
  const active = state.learnings.filter((l) => pick(l) && ACTIVE.includes(l.status) && l.status !== OWN);
  const off = state.learnings.filter((l) => pick(l) && ['当てない', '外した'].includes(l.status));
  const recordOnly = state.learnings.filter((l) => pick(l) && l.status === '記録のみ').length;
  const line = (l) => {
    const why = l.basis === '方針' ? `方針（本人の指示 ${POLICY_DATE}）。過去は ${evidenceLine(l)}` : evidenceLine(l);
    return `- ${l.id}［${l.scope}・${l.where}・${l.basis === '方針' ? '方針' : l.strength}・${l.status}］${l.rule}　根拠: ${why}`;
  };
  const changes = changeLines(state, pick);
  const L = [
    `【届け方の学び】（正本: ${statePath}・測定 ${state.measured}・データ 〜${state.data_until || '-'}）`,
    '当てる場所は 書き出し（短文は1〜2行目、長文は題名と本文の最初の1〜2行）・段の並び・終わり方 だけ。言葉は文字起こしと本人の声から取り、学びのために言葉を足さない・替えない。',
    '優先: 文字起こしの中身 > 本人の声（確定した決まり・語尾と言い回しの正本・手直しの台帳・改行の決まり）> この学び。ぶつかったら学びを外し、理由を残す。',
    '入口は、AI に詳しくない人も「私のこと？」と思う日常の場面に。中身と一歩は、時間が取れず困っている事業者に向ける。',
    `前回の測定（${state.state_from ? state.state_from.measured : '無し'}）から変わったこと`,
    ...(changes.length ? changes : ['- （無し）']),
    '自分の表現（試して効き、効いた後の投稿でも続いて効いている形。本人が戻していない。毎回当てる）',
    ...(own.length ? own.map(line) : ['- （まだ無し。試し中の形が効いて、効いた後も続けば、ここに入る）']),
    '当てる（試し中・効いた）',
    ...(active.length ? active.map(line) : ['- （無し）']),
    '前回までと変える所（毎回同じと思わせない。場面から入る・一歩で締めるのは変えず、入り方・1行目の最初の言葉・締めの言い方を変える。材料は文字起こしから）',
    ...varietyLines(state, recent, scope),
  ];
  L.push('当てない・外した（参考。当てない）');
  if (!off.length) L.push('- （無し）');
  for (const l of off) L.push(`- ${l.id}［${l.scope}・${l.where}・${l.status}］${l.label}　理由: ${l.reason || '-'}`);
  L.push(`記録のみ ${recordOnly}件（数が少ない・向きがそろわない。渡さない）`);
  L.push('書いた後・置く前: node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js variety --file <下書き.md> --out <結果.txt>（前のファイルと、ファイルの中で重なる所を WARN で返す。止めはしない。直すのは入り方・最初の言葉・締めの言い方だけ）');
  L.push('置いた後: node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js record --file <置いた投稿.md> --applied <ID,…> --skipped "<ID>:<理由>;…"（上の「自分の表現」と「当てる」の ID は全部どちらかに入れる）');
  L.push('学びは伸びる保証ではない。表示の数からは、誰に届いたかは分からない。');
  return L.join('\n') + '\n';
}

function brief(o) {
  const statePath = o.state || reachPaths(o.dir || defaultDir()).state;
  const scope = o.scope || 'all';
  if (!['短文', '長文', 'all'].includes(scope)) throw fail('BAD_ARG', '--scope は 短文・長文・all のどれか');
  if (!fs.existsSync(statePath)) throw fail('NO_TARGET', `学びの正本が無い: ${statePath}（学び無しで作り、そう報告する）`);
  const state = validateState(readJson(statePath, '学びの正本'), statePath);
  const recent = recentForms(o.dir || defaultDir());
  const text = briefText(state, statePath, scope, recent);
  if (o.out) {
    fs.mkdirSync(path.dirname(o.out), { recursive: true });
    fs.writeFileSync(o.out, text);
  } else process.stdout.write(text);
  const active = state.learnings.filter((l) => (scope === 'all' || l.scope === scope) && ACTIVE.includes(l.status)).map((l) => l.id);
  const reserved = recent && recent.reserved ? { reserved_excluded: recent.reserved } : {};
  return { rc: 0, result: { state: statePath, measured: state.measured, active, out: o.out || null, ...reserved }, quiet: !o.out };
}

function parseIdList(s) {
  return String(s || '').split(/[,、\s]+/).map((x) => x.trim()).filter(Boolean);
}

function parseSkipped(s) {
  return String(s || '').split(/[;；]/).map((x) => x.trim()).filter(Boolean).map((x) => {
    const m = x.match(/^([A-Z]-[A-Z]-\d{2})\s*[:：]\s*(.+)$/);
    if (!m) throw fail('BAD_ARG', `--skipped は "<ID>:<理由>" を ; でつなぐ: ${x}`);
    return { id: m[1], reason: m[2].trim() };
  });
}

function record(o) {
  if (!o.file) throw fail('BAD_ARG', 'record には --file が要る');
  if (!fs.existsSync(o.file)) throw fail('BAD_ARG', `投稿ファイルが無い: ${o.file}`);
  const dir = o.dir || defaultDir();
  const statePath = o.state || reachPaths(dir).state;
  if (!fs.existsSync(statePath)) throw fail('NO_TARGET', `学びの正本が無い: ${statePath}`);
  const state = validateState(readJson(statePath, '学びの正本'), statePath);
  const name = path.basename(o.file).normalize('NFC');
  const m = name.match(lib().FILE_RE);
  if (!m) throw fail('BAD_ARG', `投稿ファイルの名前が X長文投稿-prompt作成 - YYYY-MM-DD_….md でない: ${name}`);
  const units = unitsOfFile(o.file, prevPostFiles(dir, m[1]));
  const scopes = new Set(units.map((u) => u.cls));
  const byId = new Map(state.learnings.map((l) => [l.id, l]));
  const applied = parseIdList(o.applied);
  const skipped = parseSkipped(o.skipped);
  const all = applied.concat(skipped.map((s) => s.id));
  const problems = [];
  const dup = all.filter((id, i) => all.indexOf(id) !== i);
  if (dup.length) problems.push('二重: ' + [...new Set(dup)].join(', '));
  const unknown = all.filter((id) => !byId.has(id));
  if (unknown.length) problems.push('正本に無い ID: ' + unknown.join(', '));
  const inactive = applied.filter((id) => byId.has(id) && !ACTIVE.includes(byId.get(id).status));
  if (inactive.length) problems.push('当てる学びでない ID を applied に入れた: ' + inactive.join(', '));
  const required = state.learnings.filter((l) => ACTIVE.includes(l.status) && scopes.has(l.scope)).map((l) => l.id);
  const missing = required.filter((id) => !all.includes(id));
  if (missing.length) problems.push('当てたか外したかが無い ID: ' + missing.join(', '));
  if (problems.length) throw fail('BAD_ARG', '記録できない（' + problems.join(' / ') + '）');
  const active = state.learnings.filter((l) => ACTIVE.includes(l.status) && scopes.has(l.scope));
  const detections = units.map((u) => {
    const on = {};
    for (const l of active.filter((x) => x.scope === u.cls)) {
      const item = CATALOG_BY_ID.get(l.id);
      // 直前の投稿が無い投稿など、比べる条件に当たらないものは見ない
      if (item && (!item.among || item.among(u))) on[l.id] = item.test(u) === (l.favored === 'yes');
    }
    return { part: u.part, n: u.n, on, forms: formsOf(u) };
  });
  const outPath = path.join(o['applied-dir'] || reachPaths(dir).applied, `${m[1]}.json`);
  const overwritten = fs.existsSync(outPath);
  // 置いた時点で直前と重なっていた所（止めない。次の measure は読まず、人が後で見返すため）
  const vw = varietyWarnings(units);
  const rec = {
    schema: APPLIED_SCHEMA, date: m[1], file: name, recorded_at: stampJst(), learnings_measured: state.measured,
    learnings: active.map((l) => ({ id: l.id, favored: l.favored, status: l.status })),
    applied, skipped, detections, variety: vw,
  };
  writeJsonAtomic(outPath, rec);
  return { rc: 0, result: { out: outPath, date: m[1], applied: applied.length, skipped: skipped.length, units: units.length, overwritten, variety_warn: warnsOf(vw).length } };
}

// ---------------------------------------------------------------- variety（下書きが直前と重なる所。止めずに WARN で返す）

/**
 * 形を見る単位（unitsOfFile の結果）から、毎回同じに見える所を拾う。言葉の中身は見ず、形・最初の言葉・締めの言い回しだけ見る。
 * 書き出しの形の「言い切り」は他の形に当たらない残りなので、隣り合っても・多くても数えない。
 */
function varietyWarnings(units) {
  const W = [];
  const add = (where, id, text, level = 'warn') => W.push({ level, where, id: id || null, text });
  const name = (u) => (u.cls === '長文' ? '長文A' : `投稿${u.n}`);
  const before = (u) => (u.cls === '長文' ? '直前の長文' : u.n === 1 ? '前のファイルの最後の投稿' : `投稿${u.n - 1}`);
  const shorts = units.filter((u) => u.cls === '短文');
  const k = new Map(units.map((u) => [u, formsOf(u)]));
  for (const u of units) {
    const f = k.get(u);
    const S = u.cls === '短文';
    if (headHit(u)) add(name(u), S ? 'S-V-03' : 'L-V-04', `1行目の最初の言葉「${f.head}」が、直前の${u.recentHeads.length}本（${u.recentHeads.join('・')}）と重なる`);
    if (!u.prev) continue;
    if (f.open === u.prev.open && f.open !== '言い切り') add(name(u), S ? 'S-V-01' : 'L-V-02', `書き出しの形（${f.open}）が${before(u)}と同じ`);
    if (f.end_key === u.prev.end_key) add(name(u), S ? 'S-V-02' : 'L-V-03', `締めの形（${f.end_key}）が${before(u)}と同じ`);
    else if (f.tail && f.tail === u.prev.tail) add(name(u), null, `締めの言い回し（〜${f.tail}）が${before(u)}と同じ`);
    if (!S && f.title === u.prev.title) add(name(u), 'L-V-01', `題名の形（${f.title}）が${before(u)}と同じ`);
  }
  const over = (label, key, max, skip = []) => {
    const c = countForms(shorts.map((u) => k.get(u)), key).filter(([v, n]) => v && !skip.includes(v) && n > max);
    for (const [v, n] of c) add('このファイルの短文', null, `${label}「${v}」が${shorts.length}本中${n}本（${max}本まで）`);
  };
  over('書き出しの形', 'open', OPEN_MAX, ['言い切り']);
  over('締めの形', 'end', END_MAX);
  over('締めの言い回し', 'tail', TAIL_MAX);
  // 最初の言葉は「今」と「今日」のように片方が頭なら同じと見て、まとめて数える
  for (const [h, n] of countHeads(shorts.map((u) => k.get(u).head))) {
    if (n > HEAD_MAX) add('このファイルの短文', null, `1行目の最初の言葉「${h}」が${shorts.length}本中${n}本（${HEAD_MAX}本まで）`);
  }
  // 投稿9は長文Aの要約なので中身が重なるのは決まりどおり。1行目まで同じときだけ、注意として出す（WARN に数えない）
  const long = units.find((u) => u.cls === '長文');
  const s9 = shorts.find((u) => u.n === 9);
  if (long && s9 && squash(first(long)) && squash(first(long)) === squash(first(s9))) add('投稿9', null, '1行目が長文Aの本文1行目と同じ。同じ日に両方を見る人には同じ入り方に見える。要約の中身は変えず、入り方を変えてもよい', 'note');
  return W;
}
const warnsOf = (W) => W.filter((w) => w.level === 'warn');

function varietyText(file, prevFiles, units, W, reserved = []) {
  const L = [`【前回までと重なる所】${path.basename(file)}`];
  L.push(`- 比べた前のファイル: ${prevFiles.length ? prevFiles.map((f) => path.basename(f).normalize('NFC').replace(/^X長文投稿-prompt作成 - /, '').slice(0, 24)).join('・') : '無し（このファイルの中だけ比べた）'}`);
  for (const name of reserved) L.push(`- 予約分を外した: ${name}`);
  for (const u of units) {
    const f = formsOf(u);
    L.push(`- ${u.cls === '長文' ? '長文A' : `投稿${u.n}`}: 最初の言葉「${f.head}」・書き出し ${f.open}${f.title ? `・題名 ${f.title}` : ''}・締め ${f.end_key}（〜${f.tail}）`);
  }
  const warns = warnsOf(W);
  L.push(`WARN ${warns.length}件`);
  for (const w of warns) L.push(`- WARN ${w.where}: ${w.text}${w.id ? `（${w.id}）` : ''}`);
  for (const w of W.filter((x) => x.level === 'note')) L.push(`- 注意 ${w.where}: ${w.text}`);
  L.push('直すときは、中身と言葉の出どころ（文字起こし）は変えず、入り方・最初の言葉・締めの言い方だけ変える。文字起こしに別の入り方の材料が無いときは直さず、record の前にそう書き残す。');
  L.push('判定は字面の粗い目印で、文脈は見ていない。WARN が0でも、読んで同じに見えないかは人が確かめる。');
  return L.join('\n') + '\n';
}

function variety(o) {
  if (!o.file) throw fail('BAD_ARG', 'variety には --file が要る');
  if (!fs.existsSync(o.file)) throw fail('BAD_ARG', `下書きが無い: ${o.file}`);
  const date = o.date || (path.basename(o.file).normalize('NFC').match(/(\d{4}-\d{2}-\d{2})_/) || [])[1];
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date || '')) throw fail('BAD_ARG', '投稿日が分からない。ファイル名に YYYY-MM-DD_ を入れるか --date で渡す');
  const prevFiles = prevPostFiles(o.dir || defaultDir(), date);
  const reserved = reservedBefore(o.dir || defaultDir(), date);
  const units = unitsOfFile(o.file, prevFiles);
  if (!units.length) throw fail('NO_TARGET', `投稿が見つからない: ${o.file}`);
  const W = varietyWarnings(units);
  const text = varietyText(o.file, prevFiles, units, W, reserved);
  if (o.out) {
    fs.mkdirSync(path.dirname(o.out), { recursive: true });
    fs.writeFileSync(o.out, text);
  } else process.stdout.write(text);
  return { rc: 0, result: { file: o.file, date, prev_files: prevFiles.length, units: units.length, warn: warnsOf(W).length, note: W.length - warnsOf(W).length, out: o.out || null, ...(reserved.length ? { reserved_excluded: reserved } : {}) }, quiet: !o.out };
}

// ---------------------------------------------------------------- selftest（作り物のデータで判定と状態の移り方を確かめる）

function selftest() {
  const results = [];
  const ok = (name, cond) => results.push({ name, pass: !!cond });
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'reach-selftest-'));
  const idOf = (ms) => String((BigInt(ms - 9 * 3600e3) - 1288834974657n) << 22n);
  const day = (d) => Date.parse(d + 'T09:00:00Z');
  try {
    ok('CSV: かぎかっこ内の改行と "" を読む', parseCsv('a,b\n"x\n""y""",2\n')[0].a === 'x\n"y"');
    const t0 = day('2026-09-01');
    ok('投稿 ID から日本時間に戻る', jstOfId(idOf(t0)).getTime() === t0);
    const ev0 = (o) => ({ n_yes: 40, n_no: 40, ratio: 1.2, p: 0.01, halves: [{ n_yes: 20, n_no: 20, ratio: 1.2 }, { n_yes: 20, n_no: 20, ratio: 1.1 }], ...o });
    ok('強さ: 確か', strengthOf(ev0()) === '確か');
    ok('強さ: 傾向（後半が10本未満）', strengthOf(ev0({ halves: [{ n_yes: 30, n_no: 20, ratio: 1.2 }, { n_yes: 5, n_no: 20, ratio: 1.3 }] })) === '傾向');
    ok('強さ: 揺れ（前後半で向きが逆）', strengthOf(ev0({ halves: [{ n_yes: 20, n_no: 20, ratio: 1.2 }, { n_yes: 20, n_no: 20, ratio: 0.9 }] })) === '揺れ');
    ok('強さ: 揺れ（差5%未満）', strengthOf(ev0({ ratio: 0.96 })) === '揺れ');
    ok('強さ: 少ない', strengthOf(ev0({ n_yes: 9 })) === '少ない');
    const C = (id) => CATALOG.find((c) => c.id === id);
    ok('形: 「〜かなと。」は独り言で終わる', C('S-E-03').test({ text: 'まずは1つだけ。\n試してみるかなと。' }));
    const lp = { text: '書き出し。\n\n今日の1つだけ、試してみてください。\n\nYouTubeでも毎日発信しています。\nhttps://example.com/x\n\n今日も最後まで読んでいただき、ありがとうございました。\n\n====================' };
    ok('形: 長文の締めは挨拶・告知・区切り線の前の段で見る', C('L-E-01').test(lp) && !C('L-E-01').test({ text: '書き出し。\n\n今日も最後まで読んでいただき、ありがとうございました。' }));
    ok('形: URL と区切り線の行は1行目に数えない', first({ text: 'https://example.com/x\n====================\n本文の1行目' }) === '本文の1行目');
    const OF = (s) => openForm({ text: s });
    ok('入り方: 専門語・問いかけ・かぎかっこ・数字・報告・話し手の出来事・言い切り',
      OF('プロンプトを書くとき') === '専門語' && OF('こんなこと、ありませんか？') === '問いかけ' && OF('「あとでやろう」が口ぐせ。') === 'かぎかっこ'
      && OF('3つだけ決めておく。') === '数字' && OF('勉強会の日程が決まりました。') === '報告' && OF('昨日、お客さんと話していて。') === '話し手の出来事'
      && OF('つい後回しにしてしまう。') === '言い切り');
    const TF = (s) => titleForm({ title: s });
    ok('題名の形: 問い・僕・専門語', TF('なぜAIに頼むと遠回りになるのか') === '問い' && TF('僕が毎朝やっている段取り') === '僕' && TF('エージェントに任せる前に') === '専門語');

    // 作り物の data/: 短文を毎日4本。段が4つ以下の投稿は表示が少なく、場面から入る投稿は 10/10 以降に表示が多い
    const data = path.join(tmp, 'data');
    fs.mkdirSync(data);
    const csv = ['ポストID,日付,ポスト本文,インプレッション数'];
    const coding = [];
    const meta = [];
    const shorts = [];
    let k = 0;
    for (let d = 0; d < 80; d++) {
      const date = new Date(day('2026-08-10') + d * 86400e3).toISOString().slice(0, 10);
      for (let j = 0; j < 4; j++) {
        const id = idOf(day(date) + j * 3600e3);
        const few = j % 2 === 0;
        const scene = j < 2;
        const head = scene ? 'つい後回しにしてしまうのに' : '僕は今日も記録を見直しました';
        const text = [head + '、\nそのままになっている。', '二段目の話です。', '三段目の話です。', few ? '' : '四段目の話です。', few ? '' : '五段目です。', 'まずは一つからでいい。']
          .filter(Boolean).join('\n\n');
        let imp = 100 * (few ? 0.8 : 1.0) * (1 + (k++ % 5) / 50);
        if (scene && date > '2026-10-10') imp *= 1.3;
        csv.push(`${id},${date},"${text.replace(/"/g, '""')}",${Math.round(imp)}`);
        coding.push({ id, kind: 'short', file: 'f.md' });
        meta.push({ id, reply: null, quote: false });
        shorts.push({ n: j + 1, type: 't', text });
      }
    }
    const extra = [['RT @someone: x', null], ['@someone こんにちは', null], ['引用です', 'quote'], ['返信です', 'other'], ['自分への返信', 'self']];
    extra.forEach(([text, kind], i) => {
      const id = idOf(day('2026-09-15') + (i + 10) * 3600e3);
      csv.push(`${id},2026-09-15,"${text}",999`);
      coding.push({ id, kind: 'short', file: 'f.md' });
      meta.push({ id, reply: kind === 'other' || kind === 'self' ? kind : null, quote: kind === 'quote' });
    });
    fs.writeFileSync(path.join(data, 'content.csv'), csv.join('\n') + '\n');
    fs.writeFileSync(path.join(data, 'coding.json'), JSON.stringify({ rows: coding }));
    fs.writeFileSync(path.join(data, 'x_meta.json'), JSON.stringify({ rows: meta }));
    fs.writeFileSync(path.join(data, 'longposts.json'), JSON.stringify({ posts: [] }));
    fs.writeFileSync(path.join(data, 'manuscripts.json'), JSON.stringify({ files: [{ file: 'f.md', shorts }] }));
    const loaded = loadPosts(data);
    const ex = loaded.excluded;
    ok('除外: リポスト・@・引用・他への返信・自分への返信を1本ずつ', ex.repost === 1 && ex.mention === 1 && ex.quote === 1 && ex.reply_other === 1 && ex.reply_self === 1);
    // 1日の4本は 言い切り・言い切り・報告・報告 の順。直前の投稿の形が prev に入る
    const P = loaded.posts;
    ok('直前の投稿: 最初は無し・2本目は言い切り・4本目は報告', P[0].prev === null && P[1].prev.open === '言い切り' && P[3].prev.open === '報告');

    // 初回: S-F-01 はデータから「段を5つ以上に」の向きで試し中、S-O-10 は方針で試し中、S-O-06 は当てない
    const xdir = path.join(tmp, 'X');
    fs.mkdirSync(xdir);
    const state = path.join(xdir, '_reach', 'learnings.json');
    const out1 = path.join(tmp, 'm1.json');
    measure({ data, out: out1, dir: xdir, state, today: '2026-09-30' });
    const m1 = readJson(out1, 'm1');
    const L1 = new Map(m1.learnings.map((l) => [l.id, l]));
    ok('初回: S-F-01 は試し中・寄せる向きは「段を5つ以上」', L1.get('S-F-01').status === '試し中' && L1.get('S-F-01').favored === 'no' && L1.get('S-F-01').since === '2026-09-30');
    ok('初回: 方針の S-O-10 は試し中', L1.get('S-O-10').status === '試し中' && L1.get('S-O-10').basis === '方針');
    ok('初回: 1行の長さの S-O-01 は当てない', L1.get('S-O-01').status === '当てない');
    ok('初回: 同じ形を続けない S-V-01 は方針で試し中', L1.get('S-V-01').status === '試し中' && L1.get('S-V-01').favored === 'no' && L1.get('S-V-01').basis === '方針');
    const so = m1.forms.find((f) => f.key === 'short_open');
    ok('形の数: 短文の書き出しに言い切りと報告がある', so && so.forms.find((f) => f.form === '言い切り').n > 0 && so.forms.find((f) => f.form === '報告').n > 0);
    promote({ from: out1, state });
    ok('promote: 正本ができる', fs.existsSync(state));

    // brief と record
    const b = briefText(readJson(state, 's'), state, 'all');
    ok('brief: 試し中の ID が「当てる」に出る', /S-F-01［/.test(b.split('当てない・外した')[0]) && /S-O-10［/.test(b));
    ok('brief: 当てない学びは「当てる」に出ない', !/S-O-01［/.test(b.split('当てない・外した')[0]));
    const post = path.join(xdir, 'X長文投稿-prompt作成 - 2026-10-01_テスト.md');
    const shortBlock = (n, body) => `## 投稿${n}｜テスト型\n\n\`\`\`\n${body}\n\`\`\`\n`;
    const sceneBody = 'つい後回しにしてしまうのに、\nそのままになっている。\n\n二段目。\n\n三段目。\n\n四段目。\n\n五段目。';
    const plainBody = '僕は今日も記録を見直しました。\n\n二段目。\n\n三段目。\n\n四段目。\n\n五段目。';
    fs.writeFileSync(post, `# タイトル\nテスト\n\n# 投稿文（短文）\n\n${[1, 2, 3].map((n) => shortBlock(n, sceneBody)).join('\n')}`);
    const active1 = readJson(state, 's').learnings.filter((l) => ACTIVE.includes(l.status) && l.scope === '短文').map((l) => l.id);
    let rc2 = null;
    try { record({ file: post, dir: xdir, applied: 'S-O-10' }); } catch (e) { rc2 = e.code; }
    ok('record: 当てたか外したかが無い ID があると止まる', rc2 === 'BAD_ARG');
    const rest = active1.filter((id) => id !== 'S-O-10');
    record({ file: post, dir: xdir, applied: 'S-O-10', skipped: rest.map((id) => `${id}:テストで外す`).join(';') });
    const recFile = path.join(xdir, '_reach', 'applied', '2026-10-01.json');
    const rec = readJson(recFile, 'rec');
    ok('record: 置いた時点で場面から入っていると残る', rec.detections.length === 3 && rec.detections.every((d) => d.on['S-O-10'] === true));
    ok('record: 前のファイルが無い投稿1は形を比べず、投稿2は直前と同じ形なので当たっていない',
      !('S-V-01' in rec.detections[0].on) && rec.detections[1].on['S-V-01'] === false && rec.detections[1].forms.open === '言い切り');
    const b1 = briefText(readJson(state, 's'), state, 'all', recentForms(xdir));
    ok('brief: 直近の形と変える所が出る', /前回までと変える所/.test(b1) && /言い切り 3/.test(b1) && /S-V-01）/.test(b1));

    // 本人が3本とも書き出しを直した → 次の measure で S-O-10 は当てない
    fs.writeFileSync(post, `# タイトル\nテスト\n\n# 投稿文（短文）\n\n${[1, 2, 3].map((n) => shortBlock(n, plainBody)).join('\n')}`);
    const out2 = path.join(tmp, 'm2.json');
    measure({ data, out: out2, dir: xdir, state, today: '2026-10-31' });
    const L2 = new Map(readJson(out2, 'm2').learnings.map((l) => [l.id, l]));
    ok('本人が戻した学びは当てない', L2.get('S-O-10').status === '当てない' && L2.get('S-O-10').records.reverted === 3);
    ok('試し始めた後の比べ: S-F-01 は効いた', L2.get('S-F-01').status === '効いた' && L2.get('S-F-01').check.ratio >= WORKED);

    // 方針の項目は伸びなくても自動では外さない / データの項目は伸びなければ外す
    const prevFixed = { ...L1.get('S-E-02'), status: '試し中', since: '2026-09-30' };
    const flat = { tally: new Map(), posts: attachRel(loaded.posts, loaded.maxT).settled, today: '2026-10-31' };
    const itemStep = CATALOG_BY_ID.get('S-E-02');
    const fakeMiss = { ...itemStep, test: (p) => p.imp < 100 };
    const d1 = decide(fakeMiss, evidenceOf(fakeMiss, flat.posts, '2026-09-20'), prevFixed, flat);
    ok('方針の項目は伸びなくても試し中のまま', d1.status === '試し中' && /本人が決める/.test(d1.history.at(-1).note));
    const fakeData = { ...CATALOG_BY_ID.get('S-F-04'), test: (p) => p.imp < 100 };
    const d2 = decide(fakeData, evidenceOf(fakeData, flat.posts, '2026-09-20'), { ...L1.get('S-F-04'), status: '試し中', favored: 'yes', since: '2026-09-30' }, flat);
    ok('データの項目は伸びなければ外した', d2.status === '外した');

    // 効いた後も効き、本人が戻していない → 自分の表現。戻した投稿があれば効いたのまま。効いた後に伸びなければ試し中へ
    const itemScene = CATALOG_BY_ID.get('S-O-10');
    const prevWorked = { ...L1.get('S-O-10'), status: '効いた', since: '2026-09-30', worked_since: '2026-10-10', favored: 'yes' };
    const evScene = evidenceOf(itemScene, flat.posts, '2026-09-20');
    const d3 = decide(itemScene, evScene, prevWorked, flat);
    ok('効いた後も効いた形は自分の表現', d3.status === OWN && d3.worked_since === '2026-10-10' && d3.recheck.verdict === '効いた');
    const withRevert = { ...flat, tally: new Map([['S-O-10', { applied: 1, skipped: 0, reverted: 1, checked: 1 }]]) };
    const d4 = decide(itemScene, evScene, prevWorked, withRevert);
    ok('本人が戻した投稿があれば効いたのまま', d4.status === '効いた' && /自分の表現にはしない/.test(d4.history.at(-1).note));
    const d6 = decide(itemScene, evScene, { ...prevWorked, status: OWN }, withRevert);
    ok('自分の表現の後に戻した投稿が1本なら自分の表現のまま、記録もそう書く', d6.status === OWN && !/自分の表現にはしない/.test(d6.history.at(-1).note) && /3本で当てない/.test(d6.history.at(-1).note));
    const fakeOwn = { ...itemScene, test: (p) => p.imp < 100 };
    const d5 = decide(fakeOwn, evidenceOf(fakeOwn, flat.posts, '2026-09-20'), { ...prevWorked, status: OWN }, flat);
    ok('自分の表現でも効いた後に伸びなければ試し中に戻す', d5.status === '試し中' && d5.since === '2026-10-31' && d5.worked_since === null);

    // promote: 古い測定は正本を上書きしない
    promote({ from: out2, state });
    const S2 = readJson(state, 's2');
    const b2 = briefText(S2, state, 'all', recentForms(xdir));
    ok('brief: 前回から変わった学びが出る', /S-F-01: 試し中 → 効いた/.test(b2) && /S-O-10: 試し中 → 当てない/.test(b2));
    ok('効いた日が残る', S2.learnings.find((l) => l.id === 'S-F-01').worked_since === '2026-10-31');
    const post2 = path.join(xdir, 'X長文投稿-prompt作成 - 2026-10-02_テスト.md');
    fs.writeFileSync(post2, `# タイトル\nテスト\n\n# 投稿文（短文）\n\n${[1, 2].map((n) => shortBlock(n, sceneBody)).join('\n')}`);
    ok('投稿1は前のファイルの最後の投稿と比べる', unitsOfFile(post2, prevPostFile(xdir, '2026-10-02'))[0].prev.open === '報告');
    // 長文A の1行目の「# 題名」は題名の形で見て、本文の書き出しの形には数えない
    const post3 = path.join(tmp, 'X長文投稿-prompt作成 - 2026-10-03_テスト.md');
    fs.writeFileSync(post3, `# タイトル\n- 下書きの題名\n\n## Aパターン（テスト）\n\n\`\`\`\n# 「頼まれた」と思っていた題名\n\n毎朝、メールの返事に30分かかっていました。\n\n二段目。\n\`\`\`\n`);
    const lu = unitsOfFile(post3).find((u) => u.cls === '長文');
    ok('長文: 題名の行は本文の書き出しに数えない', !!lu && lu.title === '「頼まれた」と思っていた題名' && formsOf(lu).title === 'かぎかっこ' && formsOf(lu).open === '数字');
    ok('brief: 自分の表現の ID も record に入れると書く', /「自分の表現」と「当てる」の ID/.test(b2));
    let rcOld = null;
    try { promote({ from: out1, state }); } catch (e) { rcOld = e.code; }
    ok('promote: 古い測定は止まる', rcOld === 'BAD_ARG');
    let rcNone = null;
    try { brief({ state: path.join(tmp, 'none.json') }); } catch (e) { rcNone = e.code; }
    ok('brief: 正本が無いと「対象が無い」', rcNone === 'NO_TARGET');

    // 毎回同じに見える所（variety）: 最初の言葉・締めの形と言い回し・長文の締めの行
    ok('最初の言葉: 最初の助詞・句読点の手前まで。ひらがなは2字から。片方が頭なら同じ',
      headOf('今、手が止まる') === '今' && headOf('AIとの付き合い方') === 'AI' && headOf('まだ自分自身の') === 'まだ自分自身' && sameHead('今', '今日') && !sameHead('今', '朝'));
    const ends = [['試してみるかなと。', '独り言'], ['もっと続けていきたいです。', '願い'], ['来ていただけるとありがたいです。', '実感'], ['大事だと思っています。', '思い'],
      ['これを続けていきます。', '決意'], ['いま作っています。', '今の様子'], ['勉強会の形を変えました。', '報告'], ['コメント欄で教えてください。', '案内'],
      ['ありませんか？', '問いかけ'], ['仕上がりは、入口で決まる。', '言い切り']];
    const endMiss = ends.filter(([s, f]) => endForm(s) !== f).map(([s]) => `${s}→${endForm(s)}`);
    ok(`締めの形: 文末の言い方で分ける（ありがたいは実感）${endMiss.length ? ` 外れ: ${endMiss.join('・')}` : ''}`, !endMiss.length);
    ok('締めの言い方: 一歩の誘いは言い回しまで見る・言い回しは最後の5字', endKey({ text: '二段目。\n\nまずは一つからでいい。' }) === '一歩の誘い（からでいい）' && tailOf('これを続けていきます。') === 'ていきます');
    const notice = { cls: '長文', text: '書き出し。\n\n本文の締めの行です。\n\n最後に、イベントのお知らせです。\n\n前半は3人が話す会です。\n\nぜひ遊びに来てください。\n\n今日も最後まで読んでいただき、ありがとうございました。' };
    ok('長文の締め: 告知の始まりの段から後ろは見ない（告知の語が無い段も）', bodyLast(notice) === '本文の締めの行です。');
    const dated = { cls: '長文', text: '書き出し。\n\n今、12月6日に交流会を開きたくて、準備を進めています。\n\nここから、もっと集中していきたいです。\n\nここまでの話は、何のためか。\n12月6日に、明石で開く交流会のためです。\n\n会を企画しています。\n来ていただけるとありがたいです。\n\n今日も最後まで読んでいただき、ありがとうございました。' };
    const mention = { cls: '長文', text: '書き出し。\n\n今、12月6日に交流会を開きたくて、準備を進めています。\n\nここから、もっと集中していきたいです。\n\n今日も最後まで読んでいただき、ありがとうございました。' };
    ok('長文の締め: お知らせの言い方が無い告知は日付と会の名前の行で拾い、本文で会に触れるだけの行では切らない', bodyLast(dated) === 'ここから、もっと集中していきたいです。' && bodyLast(mention) === 'ここから、もっと集中していきたいです。');
    const tail = '\n\n今日も最後まで読んでいただき、\nありがとうございました。';
    const contacted = { cls: '長文', text: `書き出し。\n\n本文の締めの行です。${tail}\n\nこの話のご質問は、\nホームページからお送りください。\nhttps://example.com/contact/` };
    const talked = { cls: '長文', text: `書き出し。\n\nこういうご相談を、今も受けています。${tail}` };
    ok('長文の締め: 末尾の問い合わせ先の案内（最後が URL だけの行の段）は見ない。URL の無い、ご相談に触れる本文の締めは残す',
      bodyLast(contacted) === '本文の締めの行です。' && bodyLast(talked) === 'こういうご相談を、今も受けています。');
    const v9 = (url) => ({ cls: '短文', text: `書き出し。\n\n要約の締めです。\n\nこの話は、動画でも話しています。\n${url}` });
    ok('短文の締め: 末尾の動画への案内の段は見ない。動画でない URL の段（申し込み先など）はこれまでどおり読む',
      endLine(v9('https://youtu.be/abc?openExternalBrowser=1')) === '要約の締めです。' && endLine(v9('https://example.com/event')) === 'この話は、動画でも話しています。');
    const guided = (body) => ['', '\n\nこの話は、動画でも話しています。\nhttps://youtu.be/abc?openExternalBrowser=1'].map((g) => ['S-F-01', 'S-F-02', 'S-E-04'].map((id) => CATALOG.find((c) => c.id === id).test({ cls: '短文', text: body + g })).join());
    const same4 = [guided('一。\n\n二。\n\n三。\n\n締めの1行目。\n締めの2行目。'), guided('一。\n\n二。\n\n三。\n\n四。\n\n締め。')];
    ok('短文の段の数と最後の段の行数: 末尾の動画への案内があっても無くても同じ', same4.every(([a, b]) => a === b) && same4[0][0] === 'true,false,false' && same4[1][0] === 'false,false,true');
    const mk = (firsts, lasts) => firsts.map((h, i) => ({ part: 'short', cls: '短文', n: i + 1, text: `${h}\n\n二段目。\n\n${lasts[i]}`, title: '', prev: null, recentHeads: [] }));
    const resolve = ['これを続けていきます。', '少しずつ進めます。', '明日もやります。', 'このまま行きます。'];
    const w1 = warnsOf(varietyWarnings(mk(['1つ目。', '2つ目。', '3つ目。', '4つ目。'], resolve)));
    ok('1ファイルの上限: 同じ書き出しの形・同じ締めの形は3本まで', w1.length === 2 && w1.some((w) => /書き出しの形「数字」が4本中4本/.test(w.text)) && w1.some((w) => /締めの形「決意」が4本中4本/.test(w.text)));
    const w2 = warnsOf(varietyWarnings(mk(['りんご。', 'みかん。', 'ぶどう。', 'もも。'], resolve)));
    ok('1ファイルの上限: 書き出しの言い切りは数えない', w2.length === 1 && /締めの形「決意」/.test(w2[0].text));

    // 前の2本（10-01 は僕…・10-02 はつい後回し…）の後に置く 10-04。投稿2・3 は「今」「今日」で始まり決意で締める、投稿5 は投稿4 と同じ一歩で締める
    const post4 = path.join(xdir, 'X長文投稿-prompt作成 - 2026-10-04_テスト.md');
    const bodies4 = [
      '今、手が止まっている。\n\n二段目。\n\nこれを続けていきます。',
      '今日も同じ所で止まる。\n\n二段目。\n\n少しずつ進めていきます。',
      '今は、まだ途中です。\n\n二段目。\n\nこのまま続けていきます。',
      '「あとで」が口ぐせ。\n\n二段目。\n\nまずは一つからでいい。',
      '3つだけ決めておく。\n\n二段目。\n\nまずは一つからでいい。',
      '朝は、メールから見ている。\n\n二段目。\n\n少し楽になりました。',
      '机の上が、片づかない。\n\n二段目。\n\nそれに気づきました。',
      'メモを残しても、見返さない。\n\n二段目。\n\nこれでいいのかな。',
      '仕上がりは、入口で決まる。\n\n二段目。\n\n大事だと思っています。',
    ];
    fs.writeFileSync(post4, `# タイトル\n- 題名\n\n## Aパターン（テスト）\n\n\`\`\`\n# 入口で決まる仕上がり\n\n仕上がりは、入口で決まる。\n\n二段目。\n\nそう感じています。\n\`\`\`\n\n# 投稿文（短文）\n\n${bodies4.map((b, i) => shortBlock(i + 1, b)).join('\n')}`);
    const prev4 = prevPostFiles(xdir, '2026-10-04');
    ok('variety: 比べる前のファイルは日付より前の分だけ', prev4.length === 2);
    const W4 = varietyWarnings(unitsOfFile(post4, prev4));
    const ids4 = warnsOf(W4).map((w) => `${w.where}:${w.id || '-'}`).join(' ');
    ok(`variety: 直前と同じ最初の言葉・締めの形と、1ファイルの上限を拾う（${ids4}）`, ids4 === '投稿2:S-V-03 投稿2:S-V-02 投稿3:S-V-03 投稿3:S-V-02 投稿5:S-V-02 このファイルの短文:- このファイルの短文:-');
    ok('variety: 締めの言い回し「ていきます」と最初の言葉「今」（今日も含む）は3本で拾い、投稿9は注意だけ',
      W4.some((w) => /締めの言い回し「ていきます」が9本中3本/.test(w.text)) && W4.some((w) => /最初の言葉「今」が9本中3本/.test(w.text))
      && W4.filter((w) => w.level === 'note').map((w) => w.where).join() === '投稿9');
    const vOut = path.join(tmp, 'v4.txt');
    const v4 = variety({ file: post4, dir: xdir, out: vOut });
    ok('variety: 止めずに rc 0 で WARN と注意の数を返し、結果を書く', v4.rc === 0 && v4.result.warn === 7 && v4.result.note === 1 && v4.result.prev_files === 2 && /WARN 7件/.test(fs.readFileSync(vOut, 'utf8')));
    const nodate = path.join(tmp, '下書き.md');
    fs.writeFileSync(nodate, fs.readFileSync(post4, 'utf8'));
    let rcNoDate = null;
    try { variety({ file: nodate, dir: xdir }); } catch (e) { rcNoDate = e.code; }
    ok('variety: 投稿日が分からないと止まる', rcNoDate === 'BAD_ARG');
    const need4 = readJson(state, 's4').learnings.filter((l) => ACTIVE.includes(l.status) && ['短文', '長文'].includes(l.scope)).map((l) => l.id);
    const r4 = record({ file: post4, dir: xdir, skipped: need4.map((id) => `${id}:テストで外す`).join(';') });
    ok('record: 置いた時点の重なりを残す', r4.result.variety_warn === 7 && readJson(r4.result.out, 'rec4').variety.length === 8);
    ok('brief: 短文の締めの数と、書いた後に variety で確かめる手順が出る', /短文の締め（/.test(b1) && /S-V-02）/.test(b1) && /書いた後・置く前/.test(b1));

    // 予約分（ファイル名の日付が暦に無い回。例 2026-99-99）は直近3本と前のファイルに入れず、外したと残す。正しい日付だけなら何も足さない
    const isR = lib().isReservedDate;
    ok('予約分: 暦に無い日付だけ（0000-00-00・うるう日・正しい日付は数えない）',
      isR('2026-99-99') && isR('2026-02-30') && isR('2026-13-01') && isR('2027-02-29') && !isR('0000-00-00') && !isR('2028-02-29') && !isR('2026-11-24'));
    const rf0 = recentForms(xdir);
    ok('予約分: 正しい日付だけなら reserved も reserved_excluded も足さない', !('reserved' in rf0) && !('reserved_excluded' in v4.result) && !/予約分/.test(b1));
    const reservedPost = path.join(xdir, 'X長文投稿-prompt作成 - 2026-99-99_予約.md');
    fs.writeFileSync(reservedPost, fs.readFileSync(post4, 'utf8'));
    const rf1 = recentForms(xdir);
    ok('予約分: brief の直近3本に入れず、外したと書く', rf1.files.join() === rf0.files.join() && (rf1.reserved || []).join() === path.basename(reservedPost)
      && /- 予約分を外した: X長文投稿-prompt作成 - 2026-99-99_予約\.md/.test(briefText(readJson(state, 's5'), state, 'all', rf1)));
    const v5Out = path.join(tmp, 'v5.txt');
    const v5 = variety({ file: post4, dir: xdir, date: '2027-01-01', out: v5Out });
    ok('予約分: 年が変わっても前のファイルに入れず、variety は外したと書く', v5.result.prev_files === 3 && prevPostFiles(xdir, '2027-01-01').every((f) => !/99-99/.test(f))
      && (v5.result.reserved_excluded || []).join() === path.basename(reservedPost) && /予約分を外した: /.test(fs.readFileSync(v5Out, 'utf8')));
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
  const failed = results.filter((r) => !r.pass);
  return { rc: failed.length ? 1 : 0, result: { passed: results.length - failed.length, total: results.length, failed: failed.map((r) => r.name) } };
}

// ---------------------------------------------------------------- 入口

const USAGE = [
  '使い方:',
  '  node reach-learnings.js measure --data <分析>/data --out <json> [--report <txt>] [--state <json>] [--applied-dir <dir>] [--dir <X>] [--today YYYY-MM-DD]',
  '  node reach-learnings.js promote --from <json> [--state <json>] [--dir <X>]',
  '  node reach-learnings.js brief [--scope 長文|短文|all] [--out <txt>] [--state <json>] [--dir <X>]（--dir の新しい投稿ファイル3本の書き出しの形も数える）',
  '  node reach-learnings.js record --file <投稿.md> [--applied <ID,ID>] [--skipped "<ID>:<理由>;…"] [--state <json>] [--applied-dir <dir>] [--dir <X>]',
  '  node reach-learnings.js variety --file <下書き.md> [--out <txt>] [--date YYYY-MM-DD] [--dir <X>]（--dir の前の投稿ファイル3本と比べる。WARN は止めず終了コード0）',
  '  node reach-learnings.js selftest',
].join('\n') + '\n';
// 知らない引数は止める（打ち間違いで本物の正本に書かないため）
const OPTIONS = {
  measure: ['data', 'out', 'report', 'state', 'applied-dir', 'dir', 'today'],
  promote: ['from', 'state', 'dir'],
  brief: ['scope', 'out', 'state', 'dir'],
  record: ['file', 'applied', 'skipped', 'state', 'applied-dir', 'dir'],
  variety: ['file', 'out', 'date', 'dir'],
  selftest: [],
};
const PLAIN = ['today', 'scope', 'applied', 'skipped', 'date'];

function parseArgs(argv) {
  const [cmd, ...rest] = argv;
  if (!OPTIONS[cmd]) throw fail('BAD_ARG', cmd ? '知らないサブコマンド: ' + cmd : 'サブコマンドが無い');
  const o = {};
  for (let i = 0; i < rest.length; i += 2) {
    const name = rest[i].startsWith('--') ? rest[i].slice(2) : '';
    if (!OPTIONS[cmd].includes(name)) throw fail('BAD_ARG', `${cmd} に使えない引数: ${rest[i]}`);
    if (rest[i + 1] === undefined || rest[i + 1].startsWith('--')) throw fail('BAD_ARG', `--${name} の値が無い`);
    o[name] = PLAIN.includes(name) || path.isAbsolute(rest[i + 1]) ? rest[i + 1] : path.resolve(rest[i + 1]);
  }
  if (o.today && !/^\d{4}-\d{2}-\d{2}$/.test(o.today)) throw fail('BAD_ARG', '--today は YYYY-MM-DD');
  return { cmd, o };
}

function main(argv) {
  const { cmd, o } = parseArgs(argv);
  if (cmd === 'measure') {
    if (!o.data || !o.out) throw fail('BAD_ARG', 'measure には --data と --out が要る');
    return measure(o);
  }
  if (cmd === 'promote') return promote(o);
  if (cmd === 'brief') return brief(o);
  if (cmd === 'record') return record(o);
  if (cmd === 'variety') return variety(o);
  return selftest();
}

module.exports = {
  SCHEMA, APPLIED_SCHEMA, CATALOG, parseCsv, jstOfId, loadPosts, attachRel, settleCheck, evidenceOf, strengthOf, checkAfter,
  decide, validateState, measure, promote, briefText, brief, record, unitsOfFile, readApplied, selftest,
  OWN, openForm, titleForm, formsOf, recentForms, prevPostFile, prevPostFiles, formStats,
  headOf, endForm, endKey, tailOf, varietyWarnings, variety, END_FORMS,
};

if (require.main === module) {
  try {
    const r = main(process.argv.slice(2));
    if (!r.quiet) process.stdout.write(JSON.stringify(r.result) + '\n');
    process.exitCode = r.rc;
  } catch (e) {
    const known = e.code === 'NO_TARGET' || e.code === 'BAD_ARG';
    process.stderr.write(`reach-learnings: ${known ? e.message : e.stack}\n${e.code === 'BAD_ARG' ? USAGE : ''}`);
    process.exitCode = e.code === 'NO_TARGET' ? 1 : e.code === 'BAD_ARG' ? 2 : 3;
  }
}
