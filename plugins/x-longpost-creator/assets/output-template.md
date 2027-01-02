# X長文投稿 出力テンプレート

生成ファイルの雛形。実運用ファイル（出力先の直近の生成ファイル群）の標準形と一致させている。

- 骨格の正本はこのファイル。ボルト側の `02_Configs/Templates/X長文投稿.md` は本人の Obsidian 用（読み取り専用。plugin には同梱していない）で、A/B の節が無いため Step 7 の展開と format-blocks が通らない
- frontmatter の `excalidraw-open-md: true` と末尾の `# Excalidraw Data` の塊（空の図面）は、2026-09-19〜10-19 の投稿31本のうち30本にある形（2026-10-19 測定）。末尾の構成指示文（23/31本）は本人が AI に渡していた指示なので入れない。図解・サムネイル欄の `![[…]]` は投稿ごとに違うので入れない
- 画像の欄は図解・Xサムネイル・noteサムネイル・X投稿に貼る図解サムネイルの4つ（4つ目は 1.9.0 の 2026-12-27 に足した。それより前の投稿には無く、scripts/deliver-visual-assets.js と scripts/embed-visual-paths.js が noteサムネイルの欄の後ろへ欄ごと足す）。ラベル行の文字は skills/run-x-visual-generate/references/visual-spec.json の比率・寸法から組んだものと一字一句同じにする
- TEMPLATE-START から TEMPLATE-END の2つのコメントマーカーの間だけが expand-template.js の展開対象（マーカー文字列はこの説明文には書かない。本体側の1組だけに置く）
- 変数一覧・配置ルールは prompts/x-longpost-output-file.md §4.5 を参照
- 展開時に中身の無い変数（{{IdeaCompass}}・{{文字起こし}} 等）には空文字を渡し、プレースホルダーを生成ファイルに残さない。{{ハッシュタグ}} は空にせず10個を渡す（作り方は prompts/x-longpost-output-file.md §4.4）
- スレッド分割を生成した場合のみ、`# 投稿文（長文）` の後に `# 投稿文（分割）` セクションを追記する（雛形には含めない。prompts/x-longpost-split-thread.md は任意で、本人が求めた回だけ Step 7 で足す。手順は skills/run-x-longpost-create/references/steps.md の Step 7）
- 長文投稿と8投稿を同時作成する場合、`{{投稿文_短文}}` には投稿1〜8に加えて `## 投稿9｜要約型`（長文投稿パターンAを400〜499文字で要約したもの）を含める（prompts/x-longpost-create-multi-posts.md §5.3.5参照）
- `{{投稿文_賛否}}` には作業フォルダの debate.txt（賛否・問いかけ短文 問い1〜5）をそのまま渡す。長文だけの回も渡す。形と型の正本は references/debate-post-formats.md
  - 置き場所は `# 投稿文（長文）` の後・`# タイトル` の前（`# 投稿文（分割）` を足す回は、その後ろ）。`# 投稿文（短文）` と `# 投稿文（長文）` の間に置くと、投稿9を足す assemble.js と、短文の節を長文の見出しまでで切る format-blocks.js が、問い1〜5 を投稿の一部として読むため。この位置なら、節を次の `# ` で切る読み手（verify-longpost.js・check-recent-style.js・apply-review.js ほか）は今のまま読める
  - 1.10.0 より前に作ったファイルにはこの節が無い。検査は節が無いファイルを `対象外` として読む（verify-longpost.js の Q0）
- 旧構成（`output-template-legacy.md`）は plugin へ移植していない。本ファイルが唯一の雛形である
- `{{投稿文_長文B}}` には空文字を渡す。展開の後に scripts/format-blocks.js が `## Bパターン（短文改行型）` のフェンスの中身を丸ごと長文Aから作り直す（作り方は skills/run-x-longpost-create/references/writing-guidelines.md §7）。雛形の B 側の `{{タイトル}}` 行もこのとき置き換わる。Aパターンの見出し2は B で `【見出し文言】` の単独1行になる（R3）。`【】` は手で書かない。検証は validate-headings.js --file の F4・F5・F6 と verify-longpost.js の L6（F4・F6 と L6 は同じ数え方でBの見出しを数える。skills/run-x-longpost-create/references/heading-structure-rules.md §3.3）

<!-- TEMPLATE-START -->
---
excalidraw-plugin: parsed
excalidraw-open-md: true
tags:
notetoolbar: srs
---
図解


Xサムネイル（5:2）


noteサムネイル（1280×670px）


X投稿に貼る図解サムネイル（16:9）


# Idea Compass

{{IdeaCompass}}

# Next Action

- [ ] Idea Compass
- [ ] Text Summary
- [ ] 図解
- [ ] Card化

# ハッシュタグ

{{ハッシュタグ}}

# 投稿文（短文）

{{投稿文_短文}}

# 投稿文（長文）

## Aパターン（文脈改行型）

```
# {{タイトル}}

{{投稿文_長文A}}
```

## Bパターン（短文改行型）

```
{{タイトル}}

{{投稿文_長文B}}
```

# 投稿文（賛否・問いかけ）

{{投稿文_賛否}}

# タイトル

- {{タイトル}}

# キャッチコピー

- {{キャッチコピー}}

# メモ（下記の内容を漏れなく長文投稿に変換して）

## 構造化

"""
{{メモ}}
"""

## 文字起こし

"""
{{文字起こし}}
"""

---

# Excalidraw Data

## Text Elements
%%
## Drawing
```json
{"type":"excalidraw","version":2,"source":"https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.26.4","elements":[],"appState":{"gridSize":null,"viewBackgroundColor":"#ffffff"}}
```
%%
<!-- TEMPLATE-END -->
