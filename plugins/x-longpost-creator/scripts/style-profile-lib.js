/**
 * style-profile-lib.js — 本人の文体（語尾・言い回し）を投稿ファイルから測る共通部品
 *
 * extract-recent-style.js（直近の投稿から文体プロファイルを作る）と
 * check-recent-style.js（下書きをプロファイルと照らす）の両方が使う。
 * 文の切り方・語尾の分類・言い回しの数え方・判定の決め方を1か所に置き、両者で数え方がずれないようにする。
 * プロファイルの計算は buildProfile にあり、extract は書き出すだけ、check は --profile が無ければその場で呼ぶ。
 * フェンスの取り出し（fenceBlocks）・節の切り方（sections）・見出しの判定（aHeadingOf / bHeadingTexts 等）・
 * 見出しの言葉（NG_ROLE_HEADINGS / findJargon）・改行と塊の測り方（blockMetrics）・引数（opt）は
 * format-blocks.js・verify-longpost.js・validate-headings.js も使う（作る側と確かめる側で判定をずらさないため）。
 *
 * 対象ファイルの構造（output-template.md）:
 *   # 投稿文（短文） → ## 投稿N｜… → ``` 本文 ```
 *   # 投稿文（長文） → ## Aパターン（文脈改行型） → ``` 本文 ```
 *   ## 文字起こし（本人が話した生の声。比較用）
 */
const fs = require('fs');
const path = require('path');
const xlp = require('./lib/xlp-paths');
const DEBATE = require('./lib/debate-rules');

const FILE_RE = /^X長文投稿-prompt作成 - (\d{4}-\d{2}-\d{2})_.*\.md$/;

// 長文の見出し・箇条書き・URL・区切り線は文ではないので外す。
// 【】だけの行（長文Bの見出し・告知の題名）も文ではない。残すと次の行とつながり、長文Aの文と照らせなくなる
const SKIP_LINE = /^(#|・|-\s|\*|→|[①-⑩]|https?:|=+$|-{3,}$|```|【[^】]*】$)/;

const todayJst = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);

/** 暦にある日付か（YYYY-MM-DD で、月が01〜12、日がその月にある。うるう年も見る） */
function isCalendarDate(d) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d || '');
  if (!m) return false;
  const y = +m[1];
  const mo = +m[2];
  const da = +m[3];
  if (mo < 1 || mo > 12 || da < 1) return false;
  const leap = (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
  return da <= [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1];
}

/**
 * 予約分か。ファイル名の日付が暦に無いもの（例 2026-99-99。投稿日を決めずに置いた回）を予約分とし、
 * 「直近N本」「最新日付」「次の日付」の計算から外す。0000-00-00（ネタ一覧）はこれまでどおり扱い、予約分に数えない
 */
const isReservedDate = (d) => /^\d{4}-\d{2}-\d{2}$/.test(d || '') && d !== '0000-00-00' && !isCalendarDate(d);

// 古い投稿を移しておくサブフォルダ（<出力先>/旧/）
const OLD_DIR = '旧';

/**
 * dir の直下と dir/旧/（あれば）の名前を並べる。直下を readdir の順のまま先に置き、旧/ は直下に無い名前だけを後ろに足す
 * （同じ名前なら直下を使う）。旧/ が無ければ直下だけ。名前は NFC で照合する。戻り値: [{ name, file }]
 */
function postDirEntries(dir) {
  const top = fs.readdirSync(dir).map((f) => ({ name: f.normalize('NFC'), file: path.join(dir, f) }));
  const old = top.find((x) => x.name === OLD_DIR && fs.statSync(x.file).isDirectory());
  if (!old) return top;
  const seen = new Set(top.map((x) => x.name));
  const rest = fs.readdirSync(old.file).map((f) => ({ name: f.normalize('NFC'), file: path.join(old.file, f) }));
  return top.concat(rest.filter((x) => !seen.has(x.name)));
}

/** 出力先（lib/xlp-paths.js の outputDir）の投稿ファイルを日付つきで列挙する（直下と 旧/。NFC で照合） */
function listPostFiles(dir) {
  return postDirEntries(dir)
    .map((x) => ({ file: x.file, name: x.name, m: x.name.match(FILE_RE) }))
    .filter((x) => x.m)
    .map((x) => ({ file: x.file, name: x.name, date: x.m[1], mtime: fs.statSync(x.file).mtimeMs }));
}

/** 節の見出し行（`# `・`## `）か。sections の切れ目と fenceBlocks の endsWithSectionHead が同じ形を見る */
const isSectionHead = (line) => /^#{1,2} /.test(line);

/**
 * コードフェンスの外にある `# `・`## ` 見出しでセクションを切る。
 * フェンスの行は fenceBlocks と同じく前後の空白を除いてから ``` で始まるかを見る。
 * get(pred, level, missing): 見出しが無いときは missing（既定は空文字）を返す
 */
function sections(text) {
  const lines = text.split('\n');
  const heads = [];
  let inFence = false;
  lines.forEach((l, i) => {
    if (l.trim().startsWith('```')) { inFence = !inFence; return; }
    if (!inFence && isSectionHead(l)) heads.push({ level: l.indexOf(' '), name: l.replace(/^#+ /, '').trim(), line: i });
  });
  const get = (pred, level, missing = '') => {
    const idx = heads.findIndex((h) => h.level === level && pred(h.name));
    if (idx < 0) return missing;
    const next = heads.slice(idx + 1).find((h) => h.level <= level);
    return lines.slice(heads[idx].line + 1, next ? next.line : lines.length).join('\n');
  };
  return { get };
}

/**
 * コードフェンスを行単位で取り出す（format-blocks.js の firstBlockAfter もこれを通す）。
 * ``` だけの行で開いて閉じる。言語付き（```json 等）は kind に言語名を入れて返し、body は空文字にする
 * （中身を本文の対象にしない）。空のフェンスは body が空文字。
 * 正規表現 /```\n([\s\S]*?)\n```/ は空のフェンスの次の ```json を掴むので使わない（2026-10-04 の事故）。
 * 戻り値: [{ kind: ''|'<言語>', body, open, close, unclosed }]（open/close は行番号）
 *
 * 閉じていないフェンスの扱い:
 *   - 後ろに ``` だけの行が1つも無いフェンスは返さず、そこで止める
 *   - 次の2つの形は unclosed: true にする。置き換えると後ろの節まで消すか、次の節の見出しを本文に取り込むので、
 *     書き換える側（format-blocks.js の firstBlockAfter）と本文を取り出す側（firstFenceBody）はこの印で止める
 *     (a) 中にフェンスの開き行を含む塊。閉じ忘れたフェンスが、後ろの ```json などの閉じまでを飲み込んだ形
 *         （中の ```json 行は本文扱い）。長文B の閉じ忘れはこちらになる
 *     (b) 言語なしの塊で、最後の非空行が節の見出し行のもの（endsWithSectionHead）。閉じ忘れたフェンスが次の節の
 *         見出しを飲み込み、その節の開きの ``` で閉じたと読まれた形。長文A の閉じ忘れはこちらになる
 *         （`## Bパターン（短文改行型）` を飲み込み、長文B の開きで閉じる）。言語付きの塊は見ない
 *         （メモに貼った ```markdown が見出しで終わる投稿がある）
 */
function fenceBlocks(text) {
  const lines = text.split('\n');
  const out = [];
  for (let k = 0; k < lines.length; k++) {
    const s = lines[k].trim();
    if (!s.startsWith('```')) continue;
    const kind = s.slice(3).trim();
    let close = -1;
    for (let j = k + 1; j < lines.length; j++) if (lines[j].trim() === '```') { close = j; break; }
    if (close < 0) break;
    const inner = lines.slice(k + 1, close);
    const unclosed = inner.some((l) => l.trim().startsWith('```')) || (!kind && endsWithSectionHead(inner));
    out.push({ kind, body: kind ? '' : inner.join('\n'), open: k, close, unclosed });
    k = close;
  }
  return out;
}

/**
 * 塊の中の行（inner）の最後の非空行が節の見出し行か（fenceBlocks の unclosed の (b)）。
 * 本文の塊は見出しで終わらない（2026-10-19 測定: 投稿571本の言語なしの塊2151個で0個。言語付きは2個が当たるので外す）。
 * 短文の閉じ忘れは、次の投稿の見出しとフェンスの間に `**テーマ**:` の行がある投稿では最後の非空行がその行になり、
 * 閉じ忘れた塊そのものは拾えない。ただし後ろの開きと閉じが1つずつずれ、ずれた先の塊が `## Aパターン（文脈改行型）` を
 * 飲み込んでここに当たるので、閉じ忘れが1つなら unclosed が立つ。2つ重なるとずれが元に戻り、どこにも立たない
 * （2026-10-19 に整った投稿で測定: 1つは9通りすべてで立ち、2つは36通りすべてで立たない。2つのときは verify-longpost.js の S2 などが止める）
 */
function endsWithSectionHead(inner) {
  for (let i = inner.length - 1; i >= 0; i--) if (inner[i].trim()) return isSectionHead(inner[i]);
  return false;
}

// --- 見出し（長文A の `# `・`## ` と、長文B の `【…】` だけの行）----------------
// 長文B は format-blocks.js の buildB が長文A から作る（`# タイトル` → タイトル行、`## 見出し` → `【見出し】`、本文はそのまま）。
// 作る側（buildB）と確かめる側（verify-longpost.js の L6・validate-headings.js の F6）が同じ判定を使うよう、ここに1つだけ置く
const A_HEADING_RE = /^(#{1,6})\s+(.*\S)\s*$/;
const B_HEADING_RE = /^【[^【】]+】$/u;

/** 長文A の見出し行なら { level, text }、見出しでなければ null */
function aHeadingOf(line) {
  const m = String(line).match(A_HEADING_RE);
  return m ? { level: m[1].length, text: m[2] } : null;
}

/** 見出し2の文言から長文B の見出し行を作る */
const toBHeading = (text) => '【' + text + '】';

/** 長文B の見出しの形（`【…】` だけの行）か。NFC にして前後の空白を除いてから見る */
const isBHeadingLine = (line) => B_HEADING_RE.test(String(line).normalize('NFC').trim());

/** `【…】` だけの行から `【】` を外した文言（NFC・前後の空白なし） */
const bHeadingText = (line) => String(line).normalize('NFC').trim().slice(1, -1).trim();

/** 長文A の見出し2の文言（NFC）を上から順に */
const aH2Texts = (a) => String(a).split('\n').map(aHeadingOf)
  .filter((h) => h && h.level === 2).map((h) => h.text.normalize('NFC').trim());

/**
 * 長文B の見出しの文言（NFC）を上から順に。先頭の非空行（タイトル行）は見ない。
 * 長文A で見出しでない行（本文）にある `【…】` だけの行は、buildB がそのまま B へ写すので、B でも見出しとして数えない
 * （告知の題名など。数えると A/B の見出しが一致しないと誤って判定する）。
 * B の `【…】` 行を A の見出し2・`【…】` の本文行と文言で照らし、A の上から順に当てる。A の本文行に当たった行だけを外す。
 * A に当たらない行は見出しとして残すので、B だけにある見出し・文言の違う見出しは不一致のまま残る
 */
function bHeadingTexts(b, a) {
  const pool = String(a).split('\n').flatMap((l) => {
    const h = aHeadingOf(l);
    if (h) return h.level === 2 ? [{ text: h.text.normalize('NFC').trim(), body: false }] : [];
    return isBHeadingLine(l) ? [{ text: bHeadingText(l), body: true }] : [];
  });
  const lines = String(b).split('\n');
  const first = lines.findIndex((l) => l.trim() !== '');
  return (first < 0 ? [] : lines.slice(first + 1)).filter(isBHeadingLine).map(bHeadingText).filter((t) => {
    const i = pool.findIndex((p) => p.text === t);
    return i < 0 || !pool.splice(i, 1)[0].body;
  });
}

// --- 見出しの言葉（validate-headings.js の H10・H11）------------------------------
// 構成の役割名そのものの見出し。validate-headings.js にあった8語（skills/run-x-longpost-create/references/heading-title-guide.md の NG 役割名）と
// skills/run-x-longpost-create/references/heading-structure-rules.md の H10 の行の8語の和集合。推測で足さない。
// 比べ方は完全一致（前後の空白と【】を除いてから）。比べる側（validate-headings.js の H10）で揃える
const NG_ROLE_HEADINGS = Object.freeze([
  '問いかけ', '理想の状態', '現状の問題', '原因分析', 'このままだと', '最悪の未来', '解決策', 'まとめ',
  '導入', '背景', '課題', '結論', '考察', '補足',
]);

// 予備知識が要る語。出所はボルト版の youtube-copy-skill（${XLP_VAULT_ROOT}/.codex/skills/youtube-copy-skill/scripts/validate-copy.cjs。
// このプラグインには入っていない）の JARGON_TERMS と findJargon を写したもの
// （require はしない。2026-10-12 本人の指示: AIに詳しくない人が、説明なしで自分の場面だと思える言葉だけを使う）。
// 向こうの level（error / warn）は持たない。X の見出しでは全部を警告にする。hint は向こうの plain（言い換えの例）。
// 一覧にある語と「〇〇力」の形だけを拾う。一覧に無い専門用語・業界語・言い回しは拾えないので、人が確かめる
const JARGON_TERMS = Object.freeze([
  { term: 'プロンプト', hint: 'AIへの頼み方' },
  { term: 'ハルシネーション', hint: 'AIのもっともらしい間違い' },
  { term: 'エージェント', hint: 'AIに任せる仕組み' },
  { term: 'LLM', hint: 'AI' },
  { term: 'API', hint: 'つなぐ仕組み' },
  { term: 'MCP', hint: 'AIと道具をつなぐ仕組み' },
  { term: 'RAG', hint: '手元の資料を読ませる' },
  { term: 'トークン', hint: '文字の量' },
  { term: 'コンテキスト', hint: '前提・事情' },
  { term: 'ファインチューニング', hint: '追加で学ばせる' },
  { term: 'マルチモーダル', hint: '画像や音声も読める' },
  { term: '壁打ち', hint: '相談相手にする' },
  { term: 'ナレッジ', hint: '仕事のコツ' },
  { term: 'ノウハウ', hint: 'やり方' },
  { term: 'リスキリング', hint: '学び直し' },
  { term: 'DX', hint: '仕事のやり方を変える' },
  { term: 'KPI', hint: '目標の数字' },
  { term: 'PDCA', hint: 'やって直すくり返し' },
  { term: 'ワークフロー', hint: '仕事の流れ' },
  { term: '言語化', hint: '言葉にする' },
  { term: 'Claude Code', hint: '何をする道具かを添える' },
  { term: 'Codex', hint: '何をする道具かを添える' },
].map(Object.freeze));
const JARGON_FORCE_PATTERN = /[\p{Script=Han}]{2,}力(?![\p{Script=Han}])/gu; // 質問力・言語化力など（努力・協力は漢字1字＋力なので拾わない）
// 末尾2字がふだんの言葉の「〇〇力」は拾わない（音声入力・文章出力・全員協力は場面がそのまま浮かぶ）
const PLAIN_FORCE_WORDS = Object.freeze(new Set(['入力', '出力', '協力', '努力', '魅力', '能力', '実力', '全力', '体力', '気力', '視力', '学力', '迫力', '労力', '人力', '余力', '活力', '自力', '電力', '圧力', '重力', '権力', '戦力', '有力', '強力', '主力', '無力', '効力', '握力', '引力', '動力', '馬力', '尽力', '総力', '暴力']));

/**
 * 予備知識が要る語を [{ term, hint }] で返す（当たらなければ空の配列）。
 * 英字の語は前後が英字でないときだけ当てる（RAPID の API は拾わない）。全角英字は NFKC で半角にそろえる
 */
function findJargon(text) {
  const t = String(text ?? '').normalize('NFKC');
  const found = [];
  for (const j of JARGON_TERMS) {
    const hit = /^[A-Za-z ]+$/.test(j.term)
      ? new RegExp(`(?<![A-Za-z])${j.term.replace(/ /g, '\\s*')}(?![A-Za-z])`, 'i').test(t)
      : t.includes(j.term);
    if (hit) found.push({ term: j.term, hint: j.hint });
  }
  for (const m of t.matchAll(JARGON_FORCE_PATTERN)) {
    if (PLAIN_FORCE_WORDS.has(m[0].slice(-2))) continue;
    found.push({ term: m[0], hint: '何ができるようになるかを、行動で書く' });
  }
  return found;
}

/**
 * 節の最初のフェンスの本文。最初のフェンスが言語付きか、閉じ忘れで後ろの節を飲み込んだ塊（unclosed）なら空文字（fail-closed）。
 * 飲み込んだ塊を返すと、題名・文字起こし・```json が本文に混ざり、台帳と文体の検査が誤った結果を出す。
 * format-blocks.js の firstBlockAfter と同じところで止める
 */
const firstFenceBody = (block) => {
  const b = fenceBlocks(block)[0];
  return b && !b.kind && !b.unclosed ? b.body : '';
};

/**
 * 改行と塊の測り方。format-blocks.js の報告と verify-longpost.js の BR 判定が同じものを使う。
 * 空行で塊に分け、`#`・`【` で始まる塊（見出し）は数えない。字数は行の長さそのもの（空白も数える。len とは別）。
 * 戻り値: { paras, lines, perPara, avg, max, multi }（multi は「。」が2つ以上ある行の数）。行が無ければすべて 0
 * skipTitle: 先頭の非空行（長文Bのタイトル行）を multi だけから外す。paras・lines・perPara・avg・max は変えない
 */
const blockParas = (s) => s.split(/\n\s*\n/).filter((p) => p.trim() && !/^[#【]/.test(p.trim()));
/** blockMetrics が数える行（見出しの塊を除いた、空でない行）。verify-longpost.js の BR7 も同じ行を1行ずつ見る */
const blockLines = (s) => blockParas(s).flatMap((p) => p.split('\n')).filter((l) => l.trim());
function blockMetrics(s, { skipTitle = false } = {}) {
  const paras = blockParas(s);
  const ls = blockLines(s);
  if (!ls.length) return { paras: 0, lines: 0, perPara: 0, avg: 0, max: 0, multi: 0 };
  const w = ls.map((l) => l.length);
  // 先頭の非空行が見出しの塊でなければ、最初の塊の1行目（ls[0]）がその行になる
  const first = s.split('\n').find((l) => l.trim());
  const skip = skipTitle && !/^[#【]/.test(first.trim()) ? 1 : 0;
  return {
    paras: paras.length,
    lines: ls.length,
    perPara: ls.length / paras.length,
    avg: w.reduce((a, b) => a + b, 0) / ls.length,
    max: Math.max(...w),
    multi: ls.slice(skip).filter((l) => (l.match(/。/g) || []).length >= 2).length,
  };
}

/**
 * 文字起こし欄から本人の声だけを取り出す。
 * 欄は `"""` で囲んだ話し言葉の後ろに、AI への指示文（「〜作成してください」等）が毎回付く。
 * 指示文を混ぜると「ください」「OKです」が本人の語尾として数えられるので、囲みの内側だけを使う。
 * 時刻（00:03）と言いよどみ（ええと・えっと等）も外す。
 */
function voiceOf(transcriptSection) {
  const m = transcriptSection.match(/"""\s*\n([\s\S]*?)\n\s*"""/);
  const body = m ? m[1] : transcriptSection.split(/\n-{3,}\n/)[0];
  return body
    .replace(/\d{1,2}:\d{2}/g, '')
    .replace(/(ええと|えっと|ええ|えー|あのー)/g, '')
    .replace(/[ \t]+/g, ' ');
}

/**
 * 本人の声を文（または発話のひと区切り）に分ける。
 * 文字起こしには、句点で区切られた1段落の回と、時刻ごとに1行ずつで句点の無い回がある。
 * 行で区切ったうえで句点でも区切り、句点で終わらない切れ端も1単位として残す。4字未満は捨てる。
 */
function voiceSentences(voice) {
  return voice.split(/\n+/)
    .flatMap((l) => l.split(/(?<=[。！？!?])/))
    .map((u) => u.trim().replace(/^[、,。\s]+/, '').replace(/、{2,}/g, '、'))
    .filter((u) => len(u) >= 4);
}

/**
 * 投稿ファイル1本から、長文A・長文B・短文・文字起こし（本人の声）・賛否短文の本文を取り出す。
 * debate は `# 投稿文（賛否・問いかけ）` の節の問い1〜5 の本文（lib/debate-rules.js の parseDebate。空のものは入れない）。
 * 節が無い投稿（1.10.0 より前）は []。shorts（投稿1〜9）には入れない
 */
function extractParts(text) {
  const s = sections(text);
  const longA = firstFenceBody(s.get((n) => n.startsWith('Aパターン'), 2));
  const longB = firstFenceBody(s.get((n) => n.startsWith('Bパターン'), 2));
  const shortSec = s.get((n) => n.startsWith('投稿文（短文）'), 1);
  const shorts = shortSec.split(/\n## 投稿/).slice(1).map(firstFenceBody).filter(Boolean);
  const transcript = voiceOf(s.get((n) => n.startsWith('文字起こし'), 2));
  const title = s.get((n) => n === 'タイトル', 1).trim();
  const catchcopy = s.get((n) => n === 'キャッチコピー', 1).trim();
  const debSec = s.get((n) => n === DEBATE.DEBATE_NAME, 1, null);
  const debate = debSec === null ? [] : DEBATE.parseDebate(debSec).items.map((it) => it.body).filter((b) => b.trim());
  return { longA, longB, shorts, transcript, title, catchcopy, debate };
}

/**
 * 段落（空行で区切った塊）ごとに行をつなぎ、かぎかっこの内側では切らずに文へ分ける。
 * 句点の無い最後の文も1文として返す（「〜ません」で終わる最後の行を見落とさないため）。
 * 戻り値: 段落ごとの文の配列 [[文, …], …]（文の無い段落は入れない）
 */
function splitParagraphs(block) {
  const out = [];
  for (const para of block.split(/\n\s*\n/)) {
    const joined = para.split('\n').map((l) => l.trim()).filter((l) => l && !SKIP_LINE.test(l)).join('');
    const sents = [];
    let cur = '';
    let depth = 0;
    const chars = [...joined];
    for (let i = 0; i < chars.length; i++) {
      const c = chars[i];
      cur += c;
      if ('「『（('.includes(c)) depth++;
      if ('」』）)'.includes(c)) depth = Math.max(0, depth - 1);
      if (depth === 0 && '。！？!?'.includes(c)) {
        while (i + 1 < chars.length && '。！？!?'.includes(chars[i + 1])) cur += chars[++i];
        if (cur.trim()) sents.push(cur.trim());
        cur = '';
      }
    }
    if (cur.trim()) sents.push(cur.trim());
    if (sents.length) out.push(sents);
  }
  return out;
}

/** 文の一覧（段落の区切りを持たない版） */
const splitSentences = (block) => splitParagraphs(block).flat();

const len = (s) => [...s.replace(/\s/g, '')].length;
const stripEnd = (s) => s.replace(/[」』）)]+$/, '');

// 語尾の分類。上から順に当て、最初に当たったものにする（具体的なものを先に置く）
const BUCKETS = [
  ['ですよね', /(です|でした|んです)よね[。！!]$/],
  ['ますよね', /(ます|ました|ません)よね[。！!]$/],
  ['よね（その他）', /よね[。！!]$/],
  ['ね', /ね[。！!]$/],
  ['疑問', /[？?]$|か。$/],
  ['思考（と思います等）', /(と|なと|かなと|ように)(思います|思っています|思いました|思っていました|感じます|感じています|感じました|考えています|考えました)。$|気がしています。$/],
  // 「〜たみたいです」（様子）は願望ではない。「〜てみたいです」「〜でみたいです」は願望
  ['たいです', /(?<!(?<![てで])み)たいです。$/],
  ['つもりです', /つもりです。$/],
  ['かもしれません', /かもしれません。$/],
  ['ませんでした', /ませんでした。$/],
  ['なかったです', /なかったです。$/],
  ['ないです', /ないです。$/],
  ['ません', /ません。$/],
  ['ました', /ました。$/],
  ['でした', /でした。$/],
  ['んです', /んです。$/],
  ['のです', /のです。$/],
  ['でしょう', /でしょう。$/],
  ['です', /です。$/],
  ['ます', /ます。$/],
  ['常体・体言止め・その他', /[\s\S]/],
];
const classify = (s) => BUCKETS.find(([, re]) => re.test(stripEnd(s)))[0];

// 同じ意味で言い方が2通りあるもの。a と b のどちらを本人が使うかを数える。
// 検査では1文に1件だけ報告するので、狭い言い方を先に、広い言い方（neg_all）を最後に置く。
const PAIRS = [
  { id: 'tai_neg', label: '願望の否定', a: ['たく(は)ないです', /たく[はも]?ないです/g], b: ['たく(は)ありません', /たく[はも]?ありません(?!でした)/g] },
  { id: 'wake_neg', label: '部分の否定', a: ['わけではないです', /わけ(?:では|じゃ)ないです/g], b: ['わけではありません', /わけ(?:では|じゃ)ありません(?!でした)/g] },
  { id: 'dewa_neg', label: '名詞・形容動詞の否定', a: ['ではないです／じゃないです', /(?:では|じゃ)[はも]?ないです/g], b: ['ではありません／じゃありません', /(?:では|じゃ)[はも]?ありません(?!でした)/g] },
  { id: 'kamo', label: '推量', a: ['かもしれないです', /かもしれないです/g], b: ['かもしれません', /かもしれません/g] },
  { id: 'past_neg', label: '過去の否定', a: ['なかったです', /なかったです/g], b: ['ませんでした', /ませんでした/g] },
  // 「ませんから」は理由の言い方で問いではない。q_nai が取ると「ら。」が続いて文の途中に見え、文末の「〜ませんから。」を見逃す
  { id: 'q_nai', label: '問いかけ', a: ['〜ないですか', /ないですか/g], b: ['〜ませんか／〜でしょうか', /ませんか(?!ら)|でしょうか/g] },
  { id: 'te_neg', label: '「〜ている」の否定', a: ['〜ていないです', /て(?:い)?ないです/g], b: ['〜ていません', /て(?:い)?ません(?!でした)/g] },
  { id: 'aru_neg', label: '「ある」の否定', a: ['(が|は|も)ないです', /[がはも]ないです/g], b: ['(が|は|も)ありません', /[がはも]ありません(?!でした)/g] },
  { id: 'neg_all', label: '否定全体', a: ['〜ないです', /ないです/g], b: ['〜ません', /ません(?!でした)/g] },
];

// 決まった言い方の「ません」は否定の言い換えの対象にしない（本人の指示 2026-10-19: すいません も同じ扱い）
const EXEMPT_RE = /すみません|すいません|申し訳(?:ござい|あり)ません|構いません|かまいません/g;
const unexempt = (text) => text.replace(EXEMPT_RE, (m) => '＿'.repeat([...m].length));

// 文末の「〜ません」のあとに続いてよいもの（終助詞・句読点・閉じかっこ）。これ以外が続けば文の途中。
// 本人の指示（2026-10-19）で、文の途中の「〜ませんが、」「〜ませんし、」「〜ませんけど、」「〜ませんので」は直さない。
// ⋯・…（続けて何個でも）は文の終わりとして扱う。splitParagraphs は⋯で区切らないので「〜ません⋯次の文」が1文になる
const END_TAIL = /^(?:か|よね|よ|ね|かね|から)?(?:[…⋯]+|[。．！？!?…⋯]*[」』）)]*\s*$)/;
const isSentenceEnd = (text, end) => END_TAIL.test(text.slice(end));

// 単独で数える言い回し（使っているか・使っていないか）
const SINGLES = [
  { id: 'desu_yone', label: 'ですよね', re: /(?:です|でした|んです)よね/g },
  { id: 'masu_yone', label: 'ますよね', re: /(?:ます|ました|ません)よね/g },
  { id: 'yone_all', label: 'よね（全体）', re: /よね/g },
  { id: 'nodesu', label: '〜のです／なのです', re: /(?:[^ん]の|なの)です[。、]/g },
  { id: 'ndesu', label: '〜んです', re: /んです/g },
  { id: 'deshouka', label: 'でしょうか', re: /でしょうか/g },
  { id: 'koto_dekiru', label: 'ことができます', re: /ことができ(?:ます|ました|ません)/g },
  { id: 'kana_to_omou', label: 'かなと思っています等', re: /かなと(?:思|感じ)/g },
  { id: 'tsumori', label: 'つもりです', re: /つもりです/g },
  { id: 'question_mark', label: '疑問符', re: /[？?]/g },
];

const count = (text, re) => (text.match(re) || []).length;

/** 文の配列から語尾の分布を作る */
function bucketStats(sents) {
  const n = sents.length;
  const b = {};
  for (const s of sents) b[classify(s)] = (b[classify(s)] || 0) + 1;
  const buckets = {};
  for (const [k] of BUCKETS) if (b[k]) buckets[k] = { n: b[k], ratio: +(b[k] / n).toFixed(3) };
  const avg = n ? +(sents.reduce((a, s) => a + len(s), 0) / n).toFixed(1) : 0;
  return { sentences: n, avg_len: avg, buckets };
}

/** 正規表現の素朴な当たり数（組の重なりを分けない）。観察用。判定には spanCounts を使う */
function watchCounts(rawText) {
  const text = unexempt(rawText);
  const w = {};
  for (const p of PAIRS) w[p.id] = { a: count(text, p.a[1]), b: count(text, p.b[1]) };
  for (const s of SINGLES) w[s.id] = count(text, s.re);
  return w;
}

// 文頭の接続語・言い出しの語（読点の前が短いもの）
function openers(sents) {
  const t = {};
  for (const s of sents) {
    const m = s.match(/^([^、。「」]{1,6})、/);
    if (m) t[m[1]] = (t[m[1]] || 0) + 1;
  }
  return Object.entries(t).sort((a, b) => b[1] - a[1]).filter(([, n]) => n >= 2).slice(0, 15).map(([word, n]) => ({ word, n }));
}

// 文末の4字（句点の前）。分類に無い癖を拾うための生の集計
function tails(sents) {
  const t = {};
  for (const s of sents) {
    const k = [...stripEnd(s).replace(/[。！？!?]+$/, '')].slice(-4).join('');
    t[k] = (t[k] || 0) + 1;
  }
  return Object.entries(t).sort((a, b) => b[1] - a[1]).slice(0, 25).map(([tail, n]) => ({ tail, n }));
}

/**
 * 1文の中で、言い方の組（PAIRS）に当たった箇所を、いちばん狭い組に1回ずつ割り当てる。
 * 「かもしれません」は kamo に入り、同じ「ません」を neg_all が二重に数えない。
 * claims(pairId) が false の組（判定の無い組）は箇所を取らず、広い組へ回す。
 * 戻り値: [{ id, side: 'a'|'b', text, index, end }]
 */
function pairSpans(text, claims = () => true) {
  const taken = [];
  const out = [];
  for (const p of PAIRS) {
    if (!claims(p.id)) continue;
    for (const side of ['a', 'b']) {
      for (const m of text.matchAll(new RegExp(p[side][1].source, 'g'))) {
        const s = m.index;
        const e = s + m[0].length;
        if (taken.some(([ts, te]) => s < te && ts < e)) continue;
        out.push({ id: p.id, side, text: m[0], index: s, end: e });
      }
    }
    for (const o of out) if (o.id === p.id) taken.push([o.index, o.end]);
  }
  return out;
}

/** 言い方の組ごとの件数を、検査と同じ割り当て（pairSpans・いちばん狭い組に1回）で数える */
function spanCounts(rawText) {
  const w = Object.fromEntries(PAIRS.map((p) => [p.id, { a: 0, b: 0 }]));
  for (const sp of pairSpans(unexempt(rawText))) w[sp.id][sp.side]++;
  return w;
}

/** 判定の根拠から検査の強さを決める。本人の指示・本人の声 = FAIL、投稿本文だけ = WARN、根拠なし = null */
const levelOf = (basis) => (['confirmed', 'voice_recent', 'voice_wide'].includes(basis) ? 'FAIL' : basis === 'posted_recent' ? 'WARN' : null);

/** かぎかっこの中（人の言葉・引用）を同じ長さの記号で伏せる。語尾の検査を引用に当てないため */
const maskQuotes = (text) => text.replace(/「[^「」]*」|『[^『』]*』/g, (m) => '＿'.repeat([...m].length));

// 語尾以外の表現。声と投稿本文の差（書き手へ渡す）と、check の E・K に使う
const CONNECTIVES = ['ただ', 'でも', 'なので', 'だから', 'しかし', 'そして', 'つまり', 'さらに', 'また', 'ですが', 'それでも', 'とはいえ', '一方で', '実は', 'ちなみに', 'それに', 'すると', 'そこで'];
// 文頭の接続語は「、」の有無を問わずに数える。声（文字起こし）は読点がほとんど打たれず、「、」を条件にすると声の側だけ少なく出るため。
// 「、」が無いと別の意味になる語（また=再び・それに=対して・そこで=その場所で）は、「、」が続くときだけ数える。
// 「ただの・ただし・ただいま」「でもいい」「だからこそ」「するとき」は数えない
const CONNECTIVES_COMMA = ['また', 'それに', 'そこで'];
const CONNECTIVE_NOT = { ただ: '(?!の|し|いま)', でも: '(?!いい)', だから: '(?!こそ)', すると: '(?!き)' };
const CONNECTIVE_RE = new RegExp(`^(${CONNECTIVES.map((w) => w + (CONNECTIVES_COMMA.includes(w) ? '(?=、)' : CONNECTIVE_NOT[w] || '')).join('|')})`);
/** 接続語の見出し。「、」が続くときだけ数える語は「語、」と書く */
const connectiveLabel = (w) => `「${w}${CONNECTIVES_COMMA.includes(w) ? '、' : ''}」`;
// い抜き（〜て(い)ます・〜て(い)る）の数え方はこの1か所（features と声の締め方の型が使う）。
// て形の「て・で」の前が、っ・い・し・い段え段の平仮名（考えて・決めて・できて）か、1字の動詞（見て・出て）のときだけ。
// 「立てます」「捨てます」のように語幹が「て」で終わる動詞（前が あ段・う段）は数えない
const IKENUKI_STEM = '(?:[っいしきぎじちにひびみりえけげせぜてでねべめれ]て|[見来出寝着居似煮得経]て|[んい]で)';
const ikenukiRe = (ends, { flags = '', atEnd = false } = {}) => new RegExp(`${IKENUKI_STEM}(?:${ends})${atEnd ? '$' : ''}`, flags);
const FEATURE_RE = {
  ikenuki: ikenukiRe('ます|ました|ません|る|た', { flags: 'g' }),
  kedo: /けど/g,
  emphasis: /本当に|ほんとに|ほんまに|ホンマに|めっちゃ|めちゃくちゃ|めちゃめちゃ/g,
  address: /みなさん|皆さん/g,
  exclaim: /[！!]/g,
  ellipsis: /[⋯…]/g,
};
const bareEnd = (s) => stripEnd(s).replace(/[。！？!?…⋯]+$/, '');
const isQuestion = (s) => /[？?][」』）)]*$/.test(s) || /か$/.test(bareEnd(s));
// 常体の言い切り（〜する。〜した。〜だ。〜ない。）。丁寧体・終助詞（ね・よ）・体言止めは入れない
const isPlain = (s) => {
  const t = bareEnd(s);
  return /(?:[うくすつぬむぶぐる]|た|だ|ない|なかった|い)$/.test(t) && !/(?:です|ます|でした|ました|ません|ください)$/.test(t);
};

/** 文の配列から、語尾以外の表現の件数と 100文あたりの値を測る */
function features(sents) {
  const n = sents.length;
  const text = sents.join('\n');
  const connectives = {};
  for (const s of sents) {
    const m = s.match(CONNECTIVE_RE);
    if (m) connectives[m[1]] = (connectives[m[1]] || 0) + 1;
  }
  const counts = {
    connectives,
    ikenuki: count(text, FEATURE_RE.ikenuki),
    kedo: count(text, FEATURE_RE.kedo),
    emphasis: count(text, FEATURE_RE.emphasis),
    question: sents.filter(isQuestion).length,
    address: count(text, FEATURE_RE.address),
    exclaim: count(text, FEATURE_RE.exclaim),
    ellipsis: count(text, FEATURE_RE.ellipsis),
    plain: sents.filter(isPlain).length,
  };
  const per = (k) => (n ? +((k * 100) / n).toFixed(1) : 0);
  const per100 = Object.fromEntries(Object.entries(counts).map(([k, v]) => [k, typeof v === 'number' ? per(v) : Object.fromEntries(Object.entries(v).map(([w, c]) => [w, per(c)]))]));
  return { units: n, counts, per100 };
}

/** 引数 --name の値。値が無い・次が --始まりなら def */
const opt = (args, name, def) => {
  const i = args.indexOf('--' + name);
  return i >= 0 && args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : def;
};

/**
 * 引数を名前の一覧と照らす。知らない引数・値の欠けた引数・余分な語を誤りとして返す（呼び出し側で rc=2）。
 * valued: 値を取る名前、flags: 値を取らない名前（--no-collect など）
 */
function argErrors(args, valued, flags = []) {
  const errs = [];
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (!a.startsWith('--')) { errs.push(`余分な引数: ${a}`); continue; }
    const name = a.slice(2);
    if (flags.includes(name)) continue;
    if (!valued.includes(name)) { errs.push(`知らない引数: ${a}`); continue; }
    if (!args[i + 1] || args[i + 1].startsWith('--')) { errs.push(`値が無い: ${a}`); continue; }
    i++;
  }
  return errs;
}

/** 引数で渡したファイルを読めるか。読めれば ''、読めなければ理由の文（呼び出し側で rc=2）。無いとき・在るがファイルでないとき・ファイルだが読む権限が無いときで文を分ける */
function fileError(p) {
  let st;
  try { st = fs.statSync(p); } catch (e) { return (e.code === 'ENOENT' || e.code === 'ENOTDIR' ? 'ファイルが無い: ' : `読めない（${e.code || e.message}）: `) + p; }
  if (!st.isFile()) return `${st.isDirectory() ? 'ディレクトリなので' : 'ファイルでないので'}読めない: ${p}`;
  // stat はファイルの読む権限を見ないので、権限が無いファイルはここで拾う（拾わないと読む所で「想定外のエラー」とスタックになる）
  try { fs.accessSync(p, fs.constants.R_OK); } catch (e) { return `読めない（${e.code || e.message}）: ${p}`; }
  return '';
}


/** 失敗の種類を code に持たせた Error。呼び出し側が終了コードに変える（NO_TARGET=1 / BAD_ARG=2） */
const fail = (code, message) => Object.assign(new Error(message), { code });

/**
 * 出力先の既定（dir を渡さないとき）。lib/xlp-paths.js の outputDir（XLP_OUTPUT_DIR → ${XLP_VAULT_ROOT}/05_Project/X）で解く。
 * 決まらないときは推測した既定値で代用せず、BAD_ARG（設定の誤り。CLI の rc=2）にする
 */
function defaultDir() {
  try {
    return xlp.outputDir();
  } catch (e) {
    if (e instanceof xlp.XlpPathError) throw fail('BAD_ARG', e.message);
    throw e;
  }
}

/** 本人の指示ファイルを読む。無い・壊れているときも落とさず、check が C0 にできる形で返す */
function readRules(rulesPath) {
  if (!fs.existsSync(rulesPath)) return { exists: false, rules: [] };
  try {
    return { exists: true, rules: JSON.parse(fs.readFileSync(rulesPath, 'utf8')).rules || [] };
  } catch (e) {
    return { exists: true, rules: [], error: e.message };
  }
}

/** style-ledger.js（台帳）を読む。モジュールが無い・壊れているときは status で返し、呼び出し側を落とさない */
function loadLedgerModule() {
  try {
    return { mod: require('./style-ledger'), status: 'ok' };
  } catch (e) {
    return { mod: null, status: e.code === 'MODULE_NOT_FOUND' && /style-ledger/.test(e.message) ? 'no_module' : 'error', error: e.message };
  }
}

/** 文が避ける言い方を含まないか。かぎかっこの中と決まり文句は見ない */
const makeClean = (avoidRes) => (s) => !avoidRes.some((re) => re.test(unexempt(maskQuotes(s))));

/**
 * 本人の指示・本人の声・直近の投稿から、文体プロファイルを作る（extract-recent-style.js が書き出すもの）。
 * opts: { dir, until, from, days=3, voiceDays=30, excludeDates=[], rulesPath, ledgerPath }
 * 失敗は code 付きの Error（NO_TARGET / BAD_ARG）で返す
 */
function buildProfile(opts = {}) {
  const DIR = opts.dir || defaultDir();
  const UNTIL = opts.until || todayJst();
  const FROM = opts.from;
  const DAYS = opts.days === undefined ? 3 : +opts.days;
  const VOICE_DAYS = opts.voiceDays === undefined ? 30 : +opts.voiceDays;
  const EXCLUDE = opts.excludeDates || [];
  // 本人の指示: <出力先>/_style/style-rules-confirmed.json があればそれ、無ければ同梱の assets/style-rules-confirmed.json
  const RULES = opts.rulesPath || xlp.styleRulesPath(DIR);
  const LEDGER = opts.ledgerPath || path.join(xlp.styleDir(DIR), 'ledger.json');

  if (!fs.existsSync(DIR)) throw fail('NO_TARGET', 'dir not found: ' + DIR);
  if (!(DAYS > 0) || !(VOICE_DAYS > 0)) throw fail('BAD_ARG', '--days / --voice-days must be positive');

  const rulesFile = readRules(RULES);
  const confirmed = rulesFile.rules;
  const shiftDate = (d, n) => new Date(Date.parse(d + 'T00:00:00Z') + n * 86400e3).toISOString().slice(0, 10);

  // 予約分（暦に無い日付）は投稿日がまだ決まっていないので、直近の数え方と日付の計算に入れない。
  // --exclude-date で外した日付は「外した」と書かない（これまでの出力と同じにするため）
  const listed = listPostFiles(DIR);
  const reservedOut = listed.filter((x) => isReservedDate(x.date) && !EXCLUDE.includes(x.date)).map((x) => ({ date: x.date, file: x.name }));
  const all = listed.filter((x) => !isReservedDate(x.date))
    .map((x) => ({ ...x, parts: extractParts(fs.readFileSync(x.file, 'utf8')) }))
    .map((x) => ({ ...x, voice: voiceSentences(x.parts.transcript), long: splitSentences(x.parts.longA).filter((s) => !s.startsWith('#')) }));

  // 同じ日付が複数あるときは新しく書かれたほうを使う
  const latestByDate = (list) => {
    const m = new Map();
    for (const x of list) if (!m.has(x.date) || m.get(x.date).mtime < x.mtime) m.set(x.date, x);
    return [...m.values()].sort((a, b) => (a.date < b.date ? 1 : -1));
  };

  // 投稿本文: 投稿日が UNTIL 以前・除外日以外で、長文Aに文があるもの（新しい順）
  const postedPool = latestByDate(all.filter((x) => x.date <= UNTIL && !EXCLUDE.includes(x.date) && (!FROM || x.date >= FROM) && x.long.length > 0));
  const posted = (FROM ? postedPool : postedPool.slice(0, DAYS)).slice().reverse();

  // 本人の声: 文字起こしは本人が話した言葉なので、投稿日が先のファイルも使う。
  // 除外日（いま作っているファイル）の声は、その回の材料なので型の学習には入れない（例文の写しを検査で見分けるため）
  const voicePool = latestByDate(all.filter((x) => x.voice.length >= 5 && !EXCLUDE.includes(x.date) && (!FROM || (x.date >= FROM && x.date <= UNTIL))));
  const voiceLatest = voicePool.length ? voicePool[0].date : UNTIL;
  const voiceRecent = (FROM ? voicePool : voicePool.slice(0, DAYS)).slice().reverse();
  const voiceWide = (FROM ? voicePool : voicePool.filter((x) => x.date > shiftDate(voiceLatest, -VOICE_DAYS))).slice().reverse();

  if (!posted.length && !voiceRecent.length) throw fail('NO_TARGET', 'no post files matched');

  // 話し言葉の冗長（「〜なと言う風に思っています」）は「〜なと思っています」に詰めて見せる
  const tidyVoice = (s) => s.replace(/(?:と|っ)?て?(?:いう|言う|ゆう)(?:風|ふう)う?に/g, 'と').replace(/^(?:で|まあ|で、|あ|え)、?/, '');

  const textOf = (list, pick) => list.map(pick).join('\n');
  const voiceText3 = textOf(voiceRecent, (x) => maskQuotes(x.voice.join('\n')));
  const voiceText30 = textOf(voiceWide, (x) => maskQuotes(x.voice.join('\n')));
  const postedText = textOf(posted, (x) => maskQuotes(x.parts.longA + '\n' + x.parts.shorts.join('\n')));
  // 判定は検査と同じ割り当て（spanCounts）で数える。素朴な当たり数は raw として残す
  const sVoice3 = spanCounts(voiceText3);
  const sVoice30 = spanCounts(voiceText30);
  const sPosted = spanCounts(postedText);
  const wVoice3 = watchCounts(voiceText3);
  const wVoice30 = watchCounts(voiceText30);
  const wPosted = watchCounts(postedText);

  // 一方が9割以上で、合わせて3件以上あれば決める
  const decide = (c) => {
    const n = c.a + c.b;
    if (n < 3) return null;
    const r = c.a / n;
    return r >= 0.9 ? 'use_a' : r <= 0.1 ? 'use_b' : 'both';
  };

  // 判定の順: 本人の指示 → 声の直近 → 声の広い窓 → 声で both なら both → 声が2段とも3件未満のときだけ投稿本文（WARN）
  const pairs = PAIRS.map((p) => {
    const v3 = sVoice3[p.id];
    const v30 = sVoice30[p.id];
    const po = sPosted[p.id];
    const d3 = decide(v3);
    const d30 = decide(v30);
    const rule = confirmed.find((r) => r.pair === p.id);
    let verdict = 'none';
    let basis = 'none';
    if (rule) { verdict = rule.use === 'b' ? 'use_b' : 'use_a'; basis = 'confirmed'; }
    else if (d3 && d3 !== 'both') { verdict = d3; basis = 'voice_recent'; }
    else if (d30 && d30 !== 'both') { verdict = d30; basis = 'voice_wide'; }
    else if (d3 === 'both' || d30 === 'both') { verdict = 'both'; basis = d3 === 'both' ? 'voice_recent' : 'voice_wide'; }
    else if (decide(po)) { verdict = decide(po); basis = 'posted_recent'; }
    const avoid = verdict === 'use_a' ? p.b[0] : verdict === 'use_b' ? p.a[0] : null;
    const use = verdict === 'use_a' ? p.a[0] : verdict === 'use_b' ? p.b[0] : null;
    const level = avoid ? levelOf(basis) : null;
    return {
      id: p.id, label: p.label, a: p.a[0], b: p.b[0], voice_recent: v3, voice_wide: v30, posted_recent: po, verdict, basis, use, avoid, level,
      raw: { voice_recent: wVoice3[p.id], voice_wide: wVoice30[p.id], posted_recent: wPosted[p.id] },
    };
  });

  // よね: 本人の指示で「ですよね」系は使わない。それ以外のよねは声の割合を見る
  const voiceSents30 = voiceWide.flatMap((x) => x.voice);
  const yone = {
    voice_wide: wVoice30.yone_all,
    voice_wide_units: voiceSents30.length,
    posted_recent: wPosted.yone_all,
    note: 'ですよね・んですよね は本人の指示で0件。ますよね等も本人の声ではほぼ出ないので使わない',
  };

  // 本人の声でよく出る締め方。末尾の文字を切り出すと「ってます」「がとうございました」のような
  // 切れ端になって読めないので、締め方の型に当てて数える（上から順に最初に当たった型で1回）
  const voiceTails = {};
  for (const x of voiceWide) {
    for (const raw of x.voice) {
      const s = tidyVoice(raw).replace(/[。！!]+$/, '');
      const hit = TAIL_TYPES.find(([, re]) => re.test(s));
      if (hit) voiceTails[hit[0]] = (voiceTails[hit[0]] || 0) + 1;
    }
  }
  const voiceTailTop = Object.entries(voiceTails).sort((a, b) => b[1] - a[1]).filter(([, n]) => n >= 2).map(([tail, n]) => ({ tail, n }));

  // 避ける言い方: 本人の指示（pattern のあるものだけ）と、判定で避けると決まった側
  const avoidRes = [
    ...confirmed.filter((r) => r.pattern).map((r) => new RegExp(r.pattern)),
    ...pairs.filter((p) => p.avoid).map((p) => new RegExp(PAIRS.find((x) => x.id === p.id)[p.verdict === 'use_a' ? 'b' : 'a'][1].source)),
  ];
  const clean = makeClean(avoidRes);

  // 本人の声の例文: 本人らしい締め方を含み、言いよどみ・つなぎ言葉の少ないものを、新しい日付から選ぶ。
  // 書き写す材料ではなく、語尾の手ざわりを合わせるための見本
  // 前半ほど言いよどみ・言い直しが多いので、締めを含む後ろの句（読点の切れ目）だけを見本にする
  const lastClause = (s) => {
    const cl = s.split('、');
    let out = cl.pop();
    while (cl.length && len(out) < 12) out = cl.pop() + '、' + out;
    return out.trim();
  };
  // 直近3日の声は、新しい日付から順に1日1文ずつ回して取る（1巡目）。2巡目は、その日にまだ使っていない締め方で1文ずつ足す。
  // どちらの巡でも、全体でまだ少ない締め方を先に選ぶ（同じ数なら SIGNATURES の順・声の中で前の文）。
  // 回した文は書き手へ渡す材料にそのまま入るよう、材料の字数（40字以内）と避ける言い方も先に見る。
  // そのあとに30日の窓（回した日を除く）から、締め方ごとに2文までになるよう新しい日付の順に足す（team-lead 2026-10-19 4巡目）
  const recentDates = new Set(voiceRecent.map((x) => x.date));
  const clauses = (x) => x.voice.map((raw) => lastClause(tidyVoice(raw).replace(/[。！!]+$/, ''))).filter((s) => !NOISY.test(s) && len(s) >= 12 && len(s) <= 50);
  const voiceSamples = [];
  const taken = (date, text) => voiceSamples.some((v) => v.date === date && v.text === text);
  const many = (label) => voiceSamples.filter((v) => v.ending === label).length;
  const rotation = voiceRecent.slice(-DAYS).reverse();
  for (const round of [1, 2]) {
    for (const x of rotation) {
      const mine = new Set(voiceSamples.filter((v) => v.date === x.date).map((v) => v.ending));
      const pick = clauses(x).flatMap((s, at) => SIGNATURES.filter(([, re]) => re.test(s)).map(([label]) => ({ label, text: s + '。', at })))
        .filter((c) => !mine.has(c.label) && len(c.text) <= 40 && clean(c.text) && !taken(x.date, c.text))
        .sort((a, b) => many(a.label) - many(b.label) || SIG_ORDER[a.label] - SIG_ORDER[b.label] || a.at - b.at)[0];
      if (pick) voiceSamples.push({ date: x.date, ending: pick.label, text: pick.text, recent: recentDates.has(x.date), round });
    }
  }
  const rotated = new Set(rotation.map((x) => x.date));
  const wideOrder = voiceWide.filter((x) => !rotated.has(x.date)).reverse();
  for (const [label, re] of SIGNATURES) {
    let picked = voiceSamples.filter((v) => v.ending === label).length;
    for (const x of wideOrder) {
      if (picked >= 2) break;
      const hit = clauses(x).find((s) => re.test(s) && !taken(x.date, s + '。'));
      if (hit) { voiceSamples.push({ date: x.date, ending: label, text: hit + '。', recent: recentDates.has(x.date) }); picked++; }
    }
  }

  // 投稿本文の例文は、避ける言い方を含まないものだけを残す（check の X で写しを見分けるため。書き手には渡さない）
  const longSents = posted.flatMap((x) => x.long.map((s) => ({ s, date: x.date })));
  const shortSents = posted.flatMap((x) => x.parts.shorts.flatMap((b) => splitSentences(b)).map((s) => ({ s, date: x.date })));
  const samples = {};
  for (const o of [...longSents, ...shortSents]) {
    if (!clean(o.s) || len(o.s) > 80) continue;
    const k = classify(o.s);
    samples[k] = samples[k] || [];
    if (samples[k].length < 3 && !samples[k].some((x) => x.date === o.date)) samples[k].push(o);
  }
  for (const k of Object.keys(samples)) samples[k] = samples[k].map((o) => `${o.s}（${o.date}）`);

  const frames = posted.map((x) => ({ date: x.date, opening: x.long.slice(0, 2).filter(clean), closing: x.long.slice(-3).filter(clean) }));
  const postedSents = [...longSents, ...shortSents].map((o) => o.s);
  const withStop = (s) => (/[。！？!?]$/.test(s) ? s : s + '。');

  // 投稿本文の語尾の割合・文頭語・平均字数は検査と比較にだけ使う（書き手には渡さない。本人の指示 Q4）
  const stats = {
    posted: {
      long_a: bucketStats(longSents.map((o) => o.s)),
      short: bucketStats(shortSents.map((o) => o.s)),
      openers: openers(postedSents),
      tails: tails(longSents.map((o) => o.s)),
    },
    voice: {
      wide: bucketStats(voiceSents30.map(withStop)),
      openers: openers(voiceSents30),
      tails: voiceTailTop,
    },
    features: {
      voice_recent: features(voiceRecent.flatMap((x) => x.voice)),
      voice_wide: features(voiceSents30),
      posted: features(postedSents),
    },
  };

  // 台帳（本人の手直し）。style-ledger.js が無い・壊れているときは status に残して先へ進む
  const lm = loadLedgerModule();
  const ledger = { path: LEDGER, status: lm.status, total: 0, brief: [], inferred: [] };
  if (lm.error) ledger.error = lm.error;
  // 書き手へ渡す対を組数ごとに選んでおく（語尾以外を半分以上にする並びは台帳側が組数ごとに作るので、12組を切り詰めない）
  const briefBy = {};
  if (lm.mod) {
    try {
      const lg = lm.mod.loadLedger(LEDGER);
      ledger.status = fs.existsSync(LEDGER) ? 'ok' : 'no_file';
      ledger.total = (lg.pairs || []).length;
      // 本人の指示は --rules で渡したものを使う（渡さないと台帳側が assets の指示を読むため）。
      // 字数は buildWriterBrief が材料全体で収めるので、台帳側では長い対を外さない
      for (const n of BRIEF_PAIR_COUNTS) briefBy[n] = lm.mod.briefPairs(lg, { max: n, rules: confirmed, maxChars: BRIEF_MAX_CHARS, maxLine: BRIEF_MAX_CHARS }) || [];
      // 書き方が変わっていないので渡さなかった対の数（台帳からは消さない。確かめ用の行に出す）
      if (typeof lm.mod.briefWithheld === 'function') ledger.withheld = lm.mod.briefWithheld(lg, { rules: confirmed });
      // 本人も使う形（L に使わない向き）は、check の L と同じ声の窓で測る
      ledger.inferred = lm.mod.inferredDirections(lg, { rules: confirmed, voice: voiceSents30.map(withStop) }) || [];
      // 本人が手直しで足した表現か（差の節の「増やす」に使う）。AI の文と本人の文を、語尾以外の表現で数える
      const style = (lg.pairs || []).filter((p) => p.kind === 'style' && !p.ignore);
      const sentsOf = (key) => style.flatMap((p) => (p[key] ? splitSentences(p[key]) : []));
      ledger.features = { pairs: style.length, before: features(sentsOf('before')), after: features(sentsOf('after')) };
    } catch (e) {
      ledger.status = 'error';
      ledger.error = e.message;
    }
  }

  const format = lm.mod && typeof lm.mod.formatPair === 'function' ? lm.mod.formatPair : null;
  const elide = lm.mod && lm.mod.ELIDE;
  const ctx = { confirmed, pairs, ledger, briefBy, format, elide, voiceSamples, clean, stats, voiceRecent, voiceWide, posted, VOICE_DAYS };
  const { lines: writerBrief, brief, used } = buildWriterBrief(ctx);
  // brief は書き手へ実際に渡した対（縮める前の全文）。候補の組数は brief_used.candidates
  ledger.brief = brief;
  ledger.brief_used = used;

  return {
    schema: 'x-longpost-style-profile/3',
    generated_at: new Date().toISOString(),
    generated_on_jst: todayJst(),
    mode: FROM ? `range:${FROM}..${UNTIL}` : `days:${DAYS}`,
    until: UNTIL,
    excluded_dates: EXCLUDE,
    // 予約分を外したときだけ置く（正しい日付だけのときは出力を変えない）
    ...(reservedOut.length ? { reserved_excluded: reservedOut } : {}),
    priority: ['confirmed（本人の指示）', 'ledger（本人の手直し。2日以上の向きは WARN）', 'voice（本人の声・文字起こし）', 'posted（直近の投稿本文。比べるためだけに使う）'],
    sources: {
      voice_recent: voiceRecent.map((x) => ({ date: x.date, units: x.voice.length })),
      voice_wide: voiceWide.map((x) => x.date),
      posted: posted.map((x) => ({ date: x.date, file: x.name, long_a_sentences: x.long.length })),
      rules: { path: RULES, exists: rulesFile.exists, count: confirmed.length, error: rulesFile.error || null },
    },
    writer_brief: writerBrief,
    confirmed_rules: confirmed,
    pairs,
    yone,
    singles: {
      voice_recent: Object.fromEntries(SINGLES.map((s) => [s.id, wVoice3[s.id]])),
      voice_wide: Object.fromEntries(SINGLES.map((s) => [s.id, wVoice30[s.id]])),
      posted_recent: Object.fromEntries(SINGLES.map((s) => [s.id, wPosted[s.id]])),
    },
    stats,
    ledger,
    voice: { tails: voiceTailTop, samples: voiceSamples, note: '言いよどみ・時刻を除き、「〜と言う風に」は「〜と」に詰めた。誤変換は原文のまま' },
    posted: { samples, frames, note: '検査（check の X）で写しを見分けるためだけに使う。書き手には渡さない' },
  };
}

const BRIEF_MAX_CHARS = 1500;
const BRIEF_MAX_LINES = 40;
// 直し方の対の組数。台帳の briefPairs が組数ごとに選ぶ（指示で済んでいる語尾の対は後ろに並ぶので、組数を減らすと先に外れる）
const BRIEF_PAIR_COUNTS = [12, 10, 8, 6, 4];
// 1500字か40行を超えたときに削る順（team-lead 2026-10-19 3巡目）。最初に収まった形を使う。
// 守る順は 差の項目（全件）→ 声の見本 4文 → 直し方の組数 → 声の見本の5・6文目 → 直した所の前後に残す字数 → 型1。
// v4 では対を残すために声の見本が2文・差が5件から1件に削られ、残した対の多くが真似る向きの無い対だった
// ① [対の組数, 声の見本の文数] を BRIEF_SIZES の順に試し、それぞれで残す字数を 0（縮めない）→ 24 → 20 → 16 → 12 と下げる。
//    残す字数ごとに、型1 を入れた形 → 外した形の順に試す。組が減って字数が空いた分は、縮めずに読める行に回る
// ② ①で入らなければ、残す字数を 10 → 8 にして①の順をやり直す（直した所の前が切れて何を直したか読めない行は最後の手段）
// ③ それでも入らなければ、いちばん小さい形で、差の項目を差の小さいものから1つずつ外す。対は4組・声の見本は4文を下回らない
// どれでも収まらなければ最後の形を上限を超えたまま返し、used.over に超えた字数・行数を残す（黙って切らない）
const BRIEF_KEEPS = [0, 24, 20, 16, 12];
const BRIEF_KEEPS_LAST = [10, 8];
const BRIEF_SIZES = [[12, 6], [12, 4], [10, 6], [10, 4], [8, 6], [8, 4], [6, 6], [6, 4], [4, 6], [4, 4]];
// 材料の2行目に必ず置く、語尾と言い回しの正本を指す行（1行目の【書き手へ渡す材料】は SKILL が目印にしているので動かさない）。
// 削る順のどの形にも入るので、上の上限はこの行を含めて数える（team-lead 2026-10-19 4巡目）
const GENOME_LINE = '語尾と言い回しの正本: references/style-genome.md「書き言葉の型」';

/**
 * 書き手へ渡す材料（writer_brief）を組み立てる。節の順は取り決め 3-4 のとおり。
 * 投稿本文から測った語尾の割合・文頭語・平均字数は入れない（stats にだけ置く）。
 * 戻り値は { lines, brief, used }。lines は書き手へ渡す行。brief は直し方として実際に渡した台帳の対（縮める前の全文。組数は used.pairs）。
 * used は使った形 { pairs, candidates, withheld, voice, voice_recent, voice_rule, keep, diff, diff_dropped, type1, lines, chars, fitted, over? }
 */
function buildWriterBrief(ctx) {
  const { confirmed, pairs, ledger, briefBy = {}, format, elide, voiceSamples, clean, stats, voiceRecent = [], voiceWide, posted = [], VOICE_DAYS } = ctx;
  const vw = stats.features.voice_wide;
  const po = stats.features.posted;
  const fmt = (n) => (Number.isInteger(n) ? n.toFixed(1) : String(n));
  // 「減らす」は声と投稿の差だけで決める。「増やす」は差に加えて、本人が手直しで足した表現（台帳で本人の文の件数が AI の文より多い）だけ。
  // 声に多いだけで足すと、本人が書き言葉では使わない話し言葉まで増えるため（team-lead 2026-10-19）
  const lf = ledger && ledger.features;
  const added = (get) => !!(lf && get) && get(lf.after.counts) > get(lf.before.counts);
  const direction = (v, p, get) => (p >= 2 * v && p - v >= 0.5 ? '減らす' : v >= 2 * p && v - p >= 0.5 && added(get) ? '増やす' : 'そのまま');
  const diffItem = (x) => `${x.label} ${fmt(x.v)} / ${fmt(x.p)}（${direction(x.v, x.p, x.get)}）`;
  // 差の節に出す項目。向きが「そのまま」の項目は出さない。差の大きい順に並べ、収まらないときは差の小さい側から外す。
  // い抜きは話し言葉の形なので差に出さず、型1 の正本に任せる
  const diffs = [
    ...CONNECTIVES.map((w) => ({ conn: true, label: connectiveLabel(w), v: vw.per100.connectives[w] || 0, p: po.per100.connectives[w] || 0, get: (c) => c.connectives[w] || 0 })),
    { label: '〜けど', v: vw.per100.kedo, p: po.per100.kedo, get: (c) => c.kedo },
    { label: '強調語（本当に・めっちゃ）', v: vw.per100.emphasis, p: po.per100.emphasis, get: (c) => c.emphasis },
    { label: '問いかけ', v: vw.per100.question, p: po.per100.question, get: (c) => c.question },
    { label: '呼びかけ（みなさん）', v: vw.per100.address, p: po.per100.address, get: (c) => c.address },
  ].filter((x) => direction(x.v, x.p, x.get) !== 'そのまま')
    .sort((a, b) => Math.abs(b.p - b.v) - Math.abs(a.p - a.v));

  const voicePairs = pairs.filter((p) => p.avoid && p.basis !== 'confirmed' && p.level === 'FAIL');
  // 声の見本は、直近3日を回して取った文を取った順（1巡目 → 2巡目）のまま先に並べ、足りない分を30日の窓から足す。
  // 窓の側は直近の声を先にし、締め方ごとに1文目 → 2文目の順にして、同じ締め方で埋まらないようにする（締め方どうしの順は SIGNATURES のまま）
  const shown = voiceSamples.filter((v) => len(v.text) <= 40 && clean(v.text));
  const nth = {};
  const voicePool = [
    ...shown.filter((v) => v.round),
    ...shown.filter((v) => !v.round)
      .map((v) => ({ v, rank: (nth[`${!!v.recent}:${v.ending}`] = (nth[`${!!v.recent}:${v.ending}`] || 0) + 1) }))
      .sort((a, b) => (b.v.recent ? 1 : 0) - (a.v.recent ? 1 : 0) || a.rank - b.rank)
      .map((x) => x.v),
  ];
  // 冒頭の行に出す、読んだ直近の回の日付。年が前と同じなら月日だけ（2026-10-17・10-18・10-19）。5本以上は最初と最後と本数
  const dateList = (ds) => {
    if (!ds.length) return 'なし';
    if (ds.length > 4) return `${ds[0]}〜${ds[ds.length - 1]} ${ds.length}本`;
    return ds.map((d, i) => (i && d.slice(0, 4) === ds[i - 1].slice(0, 4) ? d.slice(5) : d)).join('・');
  };
  const readDays = `直近の回は 投稿 ${dateList(posted.map((x) => x.date))}／声 ${dateList(voiceRecent.map((x) => x.date))}`;
  // keep が 0 なら縮めない。縮めるのは台帳の formatPair だけ（直した所の前後 keep 字の近くの切れ目で切り、印は台帳の ELIDE）。
  // 台帳が読めないときは渡す対も無いので、縮めずに並べるだけにする
  const pairLine = (p, keep) => (format ? format(p, keep || Infinity) : `AI: ${p.before} → 本人: ${p.after || '（消した）'}`);
  const make = (maxPairs, maxVoice, keep, drop, type1) => {
    const L = [];
    const usePairs = briefBy[maxPairs] || [];
    const useVoice = voicePool.slice(0, maxVoice);
    L.push(`【書き手へ渡す材料】本人の指示 ${confirmed.length}件・本人の手直し ${usePairs.length}組・本人の声 直近${VOICE_DAYS}日 ${voiceWide.length}本から作った。${readDays}（投稿本文は比べるためだけに使い、真似ない）`);
    // 型1 が字数の上限で外れても正本へたどれるよう、正本を指す行は型1 と別に必ず置く（削る順の対象にしない）
    L.push(GENOME_LINE);
    L.push('【本人の指示】必ず守る');
    confirmed.forEach((r, i) => L.push(`指${i + 1} ${r.message}。${r.instead}`));
    const lines = usePairs.map((p) => pairLine(p, keep));
    L.push(`【本人の直し方】AI の文を本人がこう直した。同じ向きで書く${elide && lines.some((l) => l.includes(elide)) ? `（「${elide}」は直していない所を省いた印）` : ''}`);
    if (usePairs.length) lines.forEach((l, i) => L.push(`直${i + 1} ${l}`));
    else L.push(`（${ledger.status === 'error' ? '台帳が読めない' : ledger.status === 'ok' ? '台帳に渡せる手直しがまだ無い' : '台帳がまだ無い'}。本人の指示と本人の声を根拠にする）`);
    // 声で決まった言い方は、見本の文数と別に必ず出す（見本も決まった言い方も無ければ節ごと出さない）
    if (voicePairs.length || useVoice.length) L.push('【本人の声】語尾の手ざわりを合わせる見本（書き写さない）');
    let n = 1;
    if (voicePairs.length) L.push(`声${n++} 声で決まった言い方: ` + voicePairs.map((p) => `${p.label}は「${p.use}」`).join('・'));
    useVoice.forEach((v) => L.push(`声${n++} ${v.text}（${v.date}）`));
    // 見出しは項目を全部外したときも残す
    L.push(`【声と直近の投稿の差】100文あたり 声 / 投稿（声は直近${VOICE_DAYS}日 ${vw.units}区切り・投稿は直近${po.units}文）${drop ? `。差の小さい ${drop}件は字数の上限で省いた` : ''}`);
    const shownDiffs = diffs.slice(0, diffs.length - drop);
    const conn = shownDiffs.filter((x) => x.conn);
    let d = 1;
    if (conn.length) L.push(`差${d++} 文頭の接続語: ${conn.map(diffItem).join('・')}`);
    shownDiffs.filter((x) => !x.conn).forEach((x) => L.push(`差${d++} ${diffItem(x)}`));
    if (!diffs.length) L.push('（向きを変えるほどの差は無い）');
    L.push('【書き言葉の型】');
    let t = 1;
    // 型1 は名前だけを並べ、中身は正本の表に任せる（字数が足りないときは外す）
    if (type1) L.push(`型${t++} ！・⋯・常体の言い切り・い抜き・改行・心の声は references/style-genome.md「書き言葉の型」に従う（直近3本では動かさない）`);
    L.push(`型${t++} 数字・場所・金額は文字起こしにあるものだけ書く`);
    L.push('書く前に、上の材料を根拠に『今回守る本人の書き方』を5〜8行、各行に根拠の番号を添えて書き出してから書く');
    return { L, list: usePairs, voice: useVoice.length, voiceRecent: useVoice.filter((v) => v.recent).length };
  };
  const size = (L) => L.reduce((a, l) => a + [...l].length, 0);
  const fits = (L) => size(L) <= BRIEF_MAX_CHARS && L.length <= BRIEF_MAX_LINES;
  const candidates = (briefBy[BRIEF_PAIR_COUNTS[0]] || []).length;
  const withheld = (ledger && ledger.withheld) || null;
  const result = (r, keep, drop, type1, fitted) => {
    const chars = size(r.L);
    const used = {
      pairs: r.list.length, candidates, withheld, voice: r.voice, voice_recent: r.voiceRecent, voice_rule: voicePairs.length > 0,
      keep, diff: diffs.length - drop, diff_dropped: drop, type1, lines: r.L.length, chars, fitted,
    };
    if (!fitted) used.over = { chars: Math.max(0, chars - BRIEF_MAX_CHARS), lines: Math.max(0, r.L.length - BRIEF_MAX_LINES) };
    return { lines: r.L, brief: r.list, used };
  };
  // ①② 差は全件のまま、[組数, 声の見本] → 残す字数 → 型1 の順に試す
  for (const keeps of [BRIEF_KEEPS, BRIEF_KEEPS_LAST]) {
    for (const [mp, mv] of BRIEF_SIZES) {
      for (const keep of keeps) {
        for (const type1 of [true, false]) {
          const r = make(mp, mv, keep, 0, type1);
          if (fits(r.L)) return result(r, keep, 0, type1, true);
        }
      }
    }
  }
  // ③ いちばん小さい形で、差の項目を差の小さいものから外す
  const [mp, mv] = BRIEF_SIZES[BRIEF_SIZES.length - 1];
  const keep = BRIEF_KEEPS_LAST[BRIEF_KEEPS_LAST.length - 1];
  for (let drop = 1; drop <= diffs.length; drop++) {
    const r = make(mp, mv, keep, drop, false);
    if (fits(r.L)) return result(r, keep, drop, false, true);
  }
  // どの形でも収まらないときは、いちばん小さい形を上限を超えたまま返す（行を途中で切ると直した所が消えるため切らない）
  return result(make(mp, mv, keep, diffs.length, false), keep, diffs.length, false, false);
}

// 本人の声でよく出る締め方の型（上から順に最初に当たった型で1回数える）
const TAIL_TYPES = [
  ['〜したいなと思っています', /たいな[ぁあ]?と思って(?:い)?ます$/],
  ['〜かなと思っています', /かな[ぁあ]?と思って(?:い)?ます$/],
  ['〜と思っています', /と思って(?:い)?ます$/],
  ['〜と思います', /と思い(?:ます|ました)$/],
  ['〜ようにしています', /ように(?:して|なって)(?:い)?ます$/],
  ['〜ところがあります', /ところがあり(?:ます|ました)$/],
  ['〜たりします', /たり(?:します|しました|してます)$/],
  ['〜かもしれないです', /かもしれないです$/],
  ['〜ないです／なかったです', /(?:ない|なかった)です$/],
  ['〜ありがたいです', /ありがたいです$/],
  ['〜みたいです', /みたいです$/],
  ['〜てます／てました（い抜き）', ikenukiRe('ます|ました', { atEnd: true })],
  ['〜ています／ていました', /てい(?:ます|ました)$/],
  ['〜いです（嬉しいです等）', /いです$/],
  ['〜ました', /ました$/],
  ['〜でした', /でした$/],
  ['〜ます', /ます$/],
  ['〜です', /です$/],
];

// 声の見本に選ぶ締め方
const SIGNATURES = [
  ['ないです', /(?:ない|なかった)です$/],
  ['かもしれないです', /かもしれないです/],
  ['〜たいなと思っています', /たいな[ぁあ]?と思っています$/],
  ['〜かなと思っています', /かな[ぁあ]?と思って(?:い)?ます$/],
  ['ありがたいです', /ありがたいです$/],
  ['〜ようにしています', /ようにしています$/],
  ['〜ところがあります', /ところがあり(?:ます|ました)$/],
  ['〜たりします', /たりします$/],
];
const SIG_ORDER = Object.fromEntries(SIGNATURES.map(([label], i) => [label, i]));
// 「ここがあ目的に」のような、助詞の直後に言いよどみの「あ」「え」が残った誤変換も外す
const NOISY = /っていう|って言う|というような|そのような|ような感じ|なんか|まあ|じゃろ|ですです|(?:^|[、\s])え(?:[、\s]|$)|[がをにはでと][あえ](?=[一-龥])|あの|うーん|(.{3,})\1/;

module.exports = {
  FILE_RE, BUCKETS, PAIRS, SINGLES, CONNECTIVES, CONNECTIVE_RE, connectiveLabel, FEATURE_RE,
  todayJst, isCalendarDate, isReservedDate, OLD_DIR, postDirEntries, listPostFiles, extractParts, splitSentences, splitParagraphs, voiceSentences, classify,
  bucketStats, watchCounts, spanCounts, openers, tails, len, count, maskQuotes, unexempt, pairSpans,
  isSentenceEnd, levelOf, features, isPlain, isQuestion,
  opt, argErrors, fileError, sections, fenceBlocks, readRules, loadLedgerModule, makeClean, buildProfile, defaultDir,
  aHeadingOf, toBHeading, isBHeadingLine, bHeadingText, aH2Texts, bHeadingTexts, blockMetrics, blockLines,
  SKIP_LINE, NG_ROLE_HEADINGS, JARGON_TERMS, findJargon,
};
