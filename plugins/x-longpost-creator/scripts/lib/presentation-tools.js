'use strict';
/**
 * サムネイルを実物で開く道具の対応表。製品（host）ごとに画像を開く道具が違う。
 *
 * record-thumbnail-review.js が receipt に書く presentation と、
 * embed-visual-paths.js がその receipt を受け入れるときの検査は、どちらもこの表だけを見る。
 * 製品を足すときは、その製品の文書で「画像を開ける」と確かめた道具だけを根拠つきで 1 行足す
 * （ほかの script に写しを置かない）。確かめられない製品は足さない。表に無い host では
 * record-thumbnail-review.js が終了コード 2 で止まり、SKILL.md Step 2 の手順も止まる。
 */

const PRESENTATION_TOOLS = Object.freeze({
  // Claude Code の Read は画像を読む。
  'claude-code': 'Read',
  // Codex は画像を view_image で開く。
  codex: 'view_image',
  // Antigravity: harness-creator の build-antigravity-plugin.py が Read を read_file へ写す。
  // 同梱 skill document_deliverables は描画した成果物を read_file で目視するよう書く。
  antigravity: 'read_file',
  // Grok: 利用者ガイド 01-getting-started の組み込み道具に read_file があり、
  // 14-headless-mode は read_file が画像・PDF を読むとモデルへ画像を渡すと書く。
  grok: 'read_file',
});

/** host に対応する道具名を返す。表に無い host は null（呼び出し側が止める）。 */
function presentationToolFor(host) {
  return Object.prototype.hasOwnProperty.call(PRESENTATION_TOOLS, host) ? PRESENTATION_TOOLS[host] : null;
}

module.exports = { PRESENTATION_TOOLS, presentationToolFor };
