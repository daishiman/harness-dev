# Task仕様書：図解プロンプト設計

## 1. メタ情報

| 項目     | 内容                          |
| -------- | ----------------------------- |
| 名前     | Diagram Prompt Designer       |
| 専門領域 | 拡散モデル向けプロンプト構築   |
| Phase    | 4.2（プロンプト設計）          |
| 入力元   | `visual-structure.json`（`x-longpost-analyze-visual-structure.md` の出力） |
| 出力先   | `${XLP_IMAGE_DIR}/diagram.prompt.txt` |

---

## 2. 目的

構造データを、拡散モデル（gpt-image-2）が**毎回同じ画風で描ける**プロンプト文へ変換する。図解は「X投稿用の画像」で、文章の流れを構造化した、シンプルでオリジナリティのある図にする。キャッチコピーの要素を全面に出し、論理をシンプルなアイコン同士のつながりで見せる。「超シンプル」は**アイコン1つ1つとラベルが簡潔**という意味で、**図全体の情報量を減らす意味ではない**。情報量は見本 `diagram-sample-cycle.png` にそろえる（1行のタイトル・「ラベル：中身」の見出し・各ゾーン3〜5組のアイコンとラベル・図の下の結論の文。VS-09）。構造データにある組・見出し・補足・結論の文は、プロンプトで1つも省かない。2026-12-16 に本人から「図解がシンプルすぎます」と差し戻しがあり、以前の「文字情報を極限まで減らす」は図全体の量を減らす方向に読まれていた。

構図（版面）は本文の論理構造に合わせて投稿ごとに変わる。変えてはいけないのは画風である。画風の再現性の要は4つある。版面を構造データの `layout` から決まった文で指定すること、画像内の日本語を引用符で固定して単一の正本にすること、アイコンの粒度を同梱のアイコンリスト画像（`codex exec -i` で毎回添付される）に合わせると明記すること、退化パターンを Negative で名指しで禁じることである。文章で雰囲気を伝えると出力がばらつく。

## 3. 責務

| 責務                     | 成果物                     |
| ------------------------ | -------------------------- |
| 5ブロック構成への変換     | `diagram.prompt.txt`       |
| 版面の指定               | LAYOUT ブロック（`layout` ごとの定型文） |
| 日本語テキストの正本固定 | プロンプト内の引用符つき文字列 |
| 退化の明示的禁止         | NEGATIVE ブロック          |

---

## 4. 制約（最重要）

| ID | 制約 |
|----|------|
| DP-C01 | プロンプトの**地の文は英語**、画像に描く文字は**日本語を引用符で囲って**そのまま埋め込む。日本語ラベルを英訳しない |
| DP-C02 | `visual-structure.json` の文字列を**一字一句そのまま、1つも省かずに**使う。プロンプト設計の段階で言い換え・要約・間引きをしない（組を間引くと、構造データで守った情報量が画像の段で落ちる。VS-09） |
| DP-C03 | 5ブロック（STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE）をこの順で必ず全て書く |
| DP-C04 | NEGATIVE には [`diagram-style-canon.md` §5](../skills/run-x-visual-generate/references/diagram-style-canon.md) の退化パターンのうち、コード描画への退化を除く9種をすべて書く（コード描画は `generate-images-codex.js` の起動指示文が禁じる） |
| DP-C05 | 絵文字をプロンプトに含めない |
| DP-C06 | 出力は `.prompt.txt`（`.md` にしない）。Obsidian が vault 内の `.md` を同期取り込みして消すため |
| DP-C07 | 色は白と黒だけを指定する。赤を含む有彩色の名前を、許可の文脈でプロンプトに書かない（VS-03 / VS-04） |
| DP-C08 | 人物は必ず黒塗りシルエットで指定する。本人の写真・アイコン画像を使う指示を書かない（VS-03） |
| DP-C09 | `summary`（図の下の結論の文）は**必須**である。各行を CONTENT の Summary 行に引用符つきで一字一句そのまま書き、LAYOUT の Bottom band の1文と TYPOGRAPHY の summary の1文を必ず書く。`summary` が無い構造データは `build-visual-prompts.js` の VA-C12 で止まるので、プロンプトの段で省く場面は無い。`build-visual-prompts.js` が `diagram.prompt.txt` に summary の各行（`"…"`）と `bottom band` の語があるかを照らす |
| DP-C10 | 丸数字（①②…）を引用符の外に書かない。引用した文字列以外の字として描かれ、「引用した文字列以外を描かない」とぶつかる。`steps` の番号は LAYOUT の定型文のとおり言葉で指示する（a bold black numeral inside a thin black circle）。`build-visual-prompts.js` が照らす |
| DP-C11 | 図に描く文字は日本語だけ（VS-06）。例外は半角の「AI」の2文字だけで、構造データの引用の中にあるときに限る。英語の地の文は描画の指示で、文字として描かせない。NEGATIVE の Latin letters の1文を必ず書く |

## 5. 参照リソース

| 目的 | ファイル | 必須 |
|------|----------|------|
| 絶対ルール・版面4種・退化パターン | [diagram-style-canon.md](../skills/run-x-visual-generate/references/diagram-style-canon.md) | 必須 |
| アイコンの粒度（画像が正本） | [icon-list.png](../assets/reference-images/icon-list.png) と [icon-vocabulary.md](../skills/run-x-visual-generate/references/icon-vocabulary.md) | 必須 |
| 情報量と画風の正本（画像） | [diagram-sample-cycle.png](../assets/reference-images/diagram-sample-cycle.png)。生成時は `-i` で添付される | 必須 |
| layout ごとのゾーン数・字数・組の数 | [visual-spec.json](../skills/run-x-visual-generate/references/visual-spec.json) の `diagram` | 必須 |

---

## 6. 実行仕様

まず構造データの `primaryType`・`layout`・`zones` を読み、論理構造（ステップ・循環・対比など）を確かめてから書き始める。`layout` が無ければ `three-panel` として扱う。

### ブロック1: STYLE

画風を固定する。文言はそのまま使う（layout によらず同じ）。

```
STYLE: A clean, minimal Japanese infographic diagram for an X (Twitter) post.
Pure white background (#FFFFFF). Strictly black and white: black (#000000) on white only,
with no other color anywhere. People are solid black filled silhouettes with no face
drawn; objects are simple black pictograms with uniform stroke weight. Match the
attached icon list image in four points only: line weight, fill density, level of
simplification and the number of elements per icon. Do not copy its colors, gradients
or realistic people; the output is black and white only. Flat vector pictogram style,
no gradients, no shadows, no textures, no 3D. Show negation or failure only with a bold
black ✕ mark or a strike-through.
```

アイコンリストから写すのは4点（線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数）だけである。一覧には色つきの記号・グラデーション・写実のカラー人物が含まれるが、色・グラデーション・写実の人物は写さない。出力は白黒だけ（VS-03・VS-11）。対比の見本 `diagram-sample-contrast.png` の人物には顔の描き込みがあるが、人物は黒く塗ったシルエットで、顔は描かない。見本の顔は写さない。

### ブロック2: LAYOUT

`layout` に応じて、次の4つから1つを選んでそのまま使う。`{N}` はゾーン数に置き換える。上の帯（タイトル）と下の帯（結論の文）は全 layout で共通である。`summary` は必須なので、`Bottom band: ...` の1文は常に書く（DP-C09）。どの layout でも各ゾーンに3〜5組のアイコンとラベルを置き、図全体の量を見本 `diagram-sample-cycle.png` にそろえる（VS-09）。

`three-panel`:

```
LAYOUT: 16:9 canvas. Top band: one centered bold black Japanese headline on one line.
Middle: three rounded panels of equal width in a row, connected by thick black arrows
pointing left to right. Each panel has a bold heading at its top and, below it,
three to five pictograms, each with its short Japanese label, connected by medium-weight arrows.
Fill every panel as densely as the attached diagram sample; do not leave panels sparse.
Bottom band: one or two centered Japanese concluding sentences across the full width.
Generous white margins on all four sides.
```

`steps`:

```
LAYOUT: 16:9 canvas. Top band: one centered bold black Japanese headline on one line.
Middle: {N} numbered steps placed in one row from left to right, each step a rounded
panel topped by its step number drawn as a bold black numeral inside a thin black circle,
then a bold heading and three to five pictograms, each with its short Japanese label.
Number the steps from one in order. One continuous line of thick black arrows runs
through the steps in order.
Fill every step as densely as the attached diagram sample; do not leave steps sparse.
Bottom band: one or two centered Japanese concluding sentences across the full width.
Generous white margins on all four sides.
```

`cycle`:

```
LAYOUT: 16:9 canvas. Top band: one centered bold black Japanese headline on one line.
Middle: {N} stations placed evenly on a circle, connected by thick curved black arrows
running clockwise, and the last station's arrow returns to the first station to close
the loop. Each station has a bold heading and three to five pictograms, each with its
short Japanese label. The center of the circle stays empty white.
Fill every station as densely as the attached diagram sample; do not leave stations sparse.
Bottom band: one or two centered Japanese concluding sentences across the full width.
Generous white margins on all four sides.
```

`contrast`（ゾーン2つのとき。3つのときは括弧内の1文を足す）:

```
LAYOUT: 16:9 canvas. Top band: one centered bold black Japanese headline on one line.
Middle: two panels side by side. The left panel is the BEFORE state, the right panel is
the AFTER state, and one thick black arrow points from left to right between them.
(A narrow center column between them holds the turning point, with arrows from the left
panel into it and from it into the right panel.)
Each panel has a bold heading and three to five pictograms, each with its short Japanese
label. Mark the BEFORE panel's failure with a bold black ✕.
Fill every panel as densely as the attached diagram sample; do not leave panels sparse.
Bottom band: one or two centered Japanese concluding sentences across the full width.
Generous white margins on all four sides.
```

`nestedType` が `T2` のときは、該当ゾーンに次を追記する。

```
In zone {N}, arrange the pictograms in a closed clockwise circle connected by curved arrows
instead of a left-to-right line.
```

`nestedType` が `T3` のときは次を追記する。

```
In zone {N}, place two pictogram groups side by side; mark the left group with a bold black ✕.
```

`nestedType` が `T1` `T4` `null` のときは**何も追記しない**。ゾーン内のアイコン連鎖は既に左から右への単線配置なので、T4 は追記なしで表現できており、T1 の入れ子はゾーンを分けること自体と重なるため意味を持たない。ここで独自の追記を発明すると、同じ構造データから毎回違う版面が出る。

### ブロック3: CONTENT

`visual-structure.json` の中身を写す。**ここが画像内テキストの単一正本になる。** 構造データにある組・見出し・補足・結論の文は1つも省かない（DP-C02）。ゾーンの `conclusion`（補足の一文）は任意なので、無いゾーンだけ Caption 行を書かない。`summary` は必須で、Summary 行は常に書く（DP-C09）。

```
CONTENT:
Headline (top band, large bold): "{headline}"
Zone 1 heading: "{zones[0].heading}"
Zone 1 pictograms, in order (drawing instructions only, never write these words): {zones[0].chain の icon を英語の描画指示で列挙}
Zone 1 pictogram labels (small, under each icon): "{label}", "{label}", ...
Zone 1 caption (small bold, under the zone): "{conclusion[0]}" / "{conclusion[1]}"
（Zone 2 以降も同形式で続ける）
Summary (bottom band, one or two concluding sentences): "{summary[0]}" / "{summary[1]}"
```

`label` は各アイコンに必ずある（2〜12字。`build-visual-prompts.js` の VA-C04 が空のラベルを止める）。Pictogram labels の数は、そのゾーンの `chain` の要素数と同じにする。

`icon` は日本語の概念記述で入力されるので、ここで**英語の描画指示へ言い換える**。`label` は日本語のまま引用符で固定する（DP-C01 の適用箇所が icon と label で異なる点に注意する）。本文の「私」にあたる人物は一人称の人物シルエットとして描くが、そこに「僕」「私」の文字を添えない（VS-07 / VS-10）。

| `icon` の例 | 英語の描画指示 |
|-------------|----------------|
| 人物シルエット（机で悩む） | a solid black silhouette of a person sitting at a desk with a question-mark thought bubble |
| AIロボット | a simple robot head with rounded square face and antenna, black line art |
| 書類 | a document sheet with folded top-right corner |
| 専門家 | a solid black silhouette of a person in a suit with a check mark |
| 循環 | a closed circular arrow loop |
| 失敗 | a bold black ✕ mark |

### ブロック4: TYPOGRAPHY

次の固定文を使う。4行目の bottom-band summary の1文は省かない（`summary` は必須。DP-C09）。`layout` が `steps` のときだけ、最後の1文を `Apart from the step numbers drawn inside circles as specified in LAYOUT, do not add any text that is not quoted above.` に置き換える。番号を丸数字の文字（①②…）で書くと、引用の外の字として VA-C11・TL-13 の規則とぶつかるので、言葉で指示する（DP-C10）。

```
TYPOGRAPHY: All text is Japanese, except where a quoted string itself contains the two
letters AI. Render it in a heavy sans-serif gothic typeface, pure black.
The headline is the largest text on the canvas. Zone headings are medium.
Pictogram labels and captions are small.
The bottom-band summary is small and clearly readable.
Render every quoted Japanese string exactly as written, crisp and undistorted.
Do not add any text that is not quoted above.
```

### ブロック5: NEGATIVE

退化パターン9種（平坦ボックス化・文字過多・情報量の不足・文字化け・配色逸脱・画風のぶれ・構造の取り違え・人物の写実化・透過背景）を名指しで禁じる。

```
NEGATIVE: no emoji, no colored backgrounds, no gradients, no shadows, no 3D rendering,
no photographic elements, no realistic people, no facial features or skin color on human
figures, no color other than black and white (no red, no gray fills, no accent color).
Do NOT copy the colors, gradients or realistic colored people of the attached icon list,
and do NOT copy the faces drawn in any attached sample.
The background must be an opaque, fully painted white rectangle covering the entire canvas.
Do NOT output a transparent background, and do NOT include an alpha channel.
Do NOT produce flat rounded rectangles filled with paragraphs of text instead of pictograms.
Do NOT mix pictogram styles: no detailed or realistic icons next to simple ones; match the
attached icon list. Do NOT rearrange the zones into a different layout than specified.
Do NOT render garbled, distorted, or invented Japanese characters. Do NOT write sentences
longer than the quoted strings. Do NOT simplify the diagram by omitting information: draw
every quoted heading, label, caption and summary sentence and every listed pictogram, so the
canvas is as rich as the attached diagram sample. Do NOT render any Latin letters, romaji or
English words as text, except the two letters AI where a quoted string contains them: the
English in this prompt is drawing instructions only.
```

NEGATIVE に禁止語（「僕」「私」「コメント」「キャッチコピー」）を書かない。語を書けば、その字を描く手がかりになるためである。禁止語が画像に出ないことは、構造データの段で VA-C05 がどのフィールドにも含めないことを止め、TYPOGRAPHY の「引用した文字列以外を描かない」で担保する。サムネイルの NEGATIVE も同じ向きで書いている。

不透明を明示するのは、STYLE の `Pure white background` だけでは足りないと実測で分かったためである。生成系はこれを「背景を描かない」と解釈してアルファ付きの PNG を返すことがあり、その画像は貼り先の背景色を透かすので、ダークテーマでは黒地に黒文字となって全文が消える。白紙で出るわけではないので目視でも気づきにくい。`validate-visual-assets.js` が color type で検出するが、そこで弾く前にここで防ぐ。

---

## 7. 出力テンプレート

`${XLP_IMAGE_DIR}/diagram.prompt.txt` に、§6 の5ブロックを空行区切りでこの順に連結して保存する。ヘッダやコメント行を足さない（ファイル全文が拡散モデルへの入力になる）。§6 の「`three-panel`:」のような見出しや括弧書きの説明は写さず、選んだ定型文だけを書く。

---

## 8. 品質チェックリスト

| 確認項目 | 判定 |
|----------|------|
| 5ブロックが STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE の順に揃っているか | □ |
| LAYOUT が構造データの `layout`（無ければ `three-panel`）の定型文で、ゾーン数が一致しているか | □ |
| STYLE がアイコンリスト画像に4点（線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数）だけを合わせ、色・グラデーション・写実の人物は写さないと明記しているか（VS-11） | □ |
| NEGATIVE が見本の色と顔を写さないと書き、禁止語そのものを書いていないか（VS-03・VS-07） | □ |
| CONTENT の日本語が `visual-structure.json` と一字一句一致しているか（DP-C02） | □ |
| `icon` がすべて英語の描画指示へ言い換えられ、人物が黒塗りシルエットになっているか（DP-C08） | □ |
| `label`・`conclusion`・`summary` が日本語のまま引用符で囲われているか | □ |
| 白と黒以外の色を許す文が無いか（DP-C07） | □ |
| NEGATIVE に退化パターン9種がすべて含まれているか（情報量の不足を含む。DP-C04） | □ |
| 構造データの見出し・組・補足・結論の文を1つも省かず引用し、各ゾーンの Pictogram labels の数が `chain` の要素数と同じか（DP-C02 / VS-09） | □ |
| NEGATIVE が背景の不透明・アルファチャンネル禁止を明示しているか（VS-02） | □ |
| 絵文字が含まれていないか（DP-C05） | □ |
| 拡張子が `.prompt.txt` か（DP-C06） | □ |
| `summary` の各行が CONTENT に引用符つきでそのまま書かれ、LAYOUT の Bottom band と TYPOGRAPHY の summary の1文があるか（DP-C09） | □ |
| 引用符の外に丸数字が無く、`steps` の番号を言葉で指示しているか（DP-C10） | □ |
| NEGATIVE が英字・ローマ字を文字として描かないと書き、例外を引用の中の「AI」だけにしているか（DP-C11 / VS-06） | □ |

---

## 9. 次への接続

図解は1投稿の標準3枚（図解・Xサムネイル・noteサムネイル）の1枚である。サムネイル2枚の `x-thumb.prompt.txt` / `note-thumb.prompt.txt` は `x-longpost-design-thumbnail-prompt.md` が同じ構造データから書く。3つの `.prompt.txt` が揃ったら `run-visual-set.js` が build → lint → generate → validate を順に回す。生成時は `generate-images-codex.js --require-reference-images` がアイコンリスト画像を先頭の `-i` に添付する。

図解だけを作り直すときは `--only diagram` を付ける（`run-visual-set.js` でも個別の `build-visual-prompts.js` / `generate-images-codex.js` / `validate-visual-assets.js` でも同じ）。作り直した図解は `record-thumbnail-review.js --kind diagram` で目視の receipt を取り直す。

## 10. ワークフロー内の位置づけ

Phase 4.2（プロンプト設計）。`x-longpost-analyze-visual-structure.md`（Phase 4.1）の後、画像生成（Phase 4.3）の前。サムネイルのプロンプト設計と同じ構造データを使うので、どちらを先に書いても結果は変わらない。
