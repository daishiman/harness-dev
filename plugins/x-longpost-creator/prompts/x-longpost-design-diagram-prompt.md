# Task仕様書：図解プロンプト設計

## 1. メタ情報

| 項目     | 内容                          |
| -------- | ----------------------------- |
| 名前     | Diagram Prompt Designer       |
| 専門領域 | 拡散モデル向けプロンプト構築   |
| Phase    | 4.2（プロンプト設計）          |
| 入力元   | `visual-structure.json`（`x-longpost-analyze-visual-structure.md` の出力） |
| 出力先   | `${XLP_IMAGE_DIR}/diagram.prompt.txt` |
| 組み立て | 既定は `build-visual-prompts.js --write-diagram-prompt` が構造データから書く（`run-visual-set.js` の既定）。手で書くのは `run-visual-set.js` に `--keep-diagram-prompt` を付けた回だけ |

---

## 2. 目的

構造データを、拡散モデル（gpt-image-2）が**毎回同じ画風で描ける**プロンプト文へ変換する。図解は「X投稿用の画像」で、文章の流れを構造化した、シンプルでオリジナリティのある図にする。キャッチコピーの要素を全面に出し、論理をシンプルなアイコン同士のつながりで見せる。「超シンプル」は**アイコン1つ1つとラベルが簡潔**という意味で、**図全体の情報量を減らす意味ではない**。情報量は見本 `diagram-sample-cycle.png` にそろえる（1行のタイトル・「ラベル：中身」の見出し・各ゾーン3〜5組のアイコンとラベル・図の下の結論の文。VS-09）。構造データにある組・見出し・補足・吹き出し・結論の文は、プロンプトで1つも省かない。2026-12-16 に本人から「図解がシンプルすぎます」と差し戻しがあり、以前の「文字情報を極限まで減らす」は図全体の量を減らす方向に読まれていた。

構図（版面）は本文の論理構造に合わせて投稿ごとに変わる。変えてはいけないのは画風である。画風の再現性の要は4つある。版面を構造データの `layout` と各ゾーンの `arrangement` から決まった文で指定すること、画像内の日本語を引用符で固定して単一の正本にすること、アイコンの粒度を同梱のアイコンリスト画像（`codex exec -i` で毎回添付される）に合わせると明記すること、退化パターンを Negative で名指しで禁じることである。文章で雰囲気を伝えると出力がばらつく。

この4つを毎回同じ形で守るため、定型文は `visual-spec.json` の `diagram.prompt` と `diagram.arrangements` だけが持ち、`build-visual-prompts.js` が構造データから指示文を組み立てる（compose）。同じ構造データからは毎回同じ指示文が出る。図の中身は構造データの段で決まるので、設計役が力を注ぐのは `x-longpost-analyze-visual-structure.md` の側である。

## 3. 責務

| 責務                     | 成果物                     | 組み立てる回（既定） |
| ------------------------ | -------------------------- | -------------------- |
| 5ブロック構成への変換     | `diagram.prompt.txt`       | build が書く |
| 版面の指定               | LAYOUT ブロック（`layout` と `arrangement` ごとの定型文） | spec の定型文から出る |
| 日本語テキストの正本固定 | プロンプト内の引用符つき文字列 | 構造データの文字列をそのまま引用する |
| 退化の明示的禁止         | NEGATIVE ブロック          | spec の定型文に、構造データの `doNotDraw` を足す |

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
| DP-C10 | 丸数字（①②…）を引用符の外に書かない。引用した文字列以外の字として描かれ、「引用した文字列以外を描かない」とぶつかる。`steps` の番号は LAYOUT の定型文（`visual-spec.json` の `diagram.prompt.layouts.steps.middle`）のとおり言葉で指示する（a bold black numeral inside a thin black circle）。ゾーンの中の組に付ける番号（`chain[].number`）は、label と同じ引用の中に置く。`build-visual-prompts.js` が照らす |
| DP-C11 | 図に描く文字は日本語だけ（VS-06）。例外は半角の「AI」の2文字だけで、構造データの引用の中にあるときに限る。英語の地の文は描画の指示で、文字として描かせない。NEGATIVE の Latin letters の1文を必ず書く |
| DP-C12 | 図に描く文字（`visual-spec.json` の `diagram.drawnFields` で `check` が `DP-C12` の欄。headline・zones[].heading・chain の組・chain[].bubble・chain[].callout・zones[].cycleCenter・iconRow の label・zones[].conclusion）は、**どれも `"…"` の引用で1回以上**プロンプトに書く。chain の組は `number` と `label` を**空白なしでつないだ**文字列（例: `"①まず自分からAIに伝える"`）で照らす。`build-visual-prompts.js` が照らす（summary は DP-C09 が照らす） |

機械が照らすのは DP-C09・DP-C10・DP-C12 の3つで、組み立てる回は組み立てた本文を、手で書く回は既存の `diagram.prompt.txt` を照らす。DP-C01〜DP-C08・DP-C11 は文書の規則である。組み立てる回は spec の定型文がこれを満たすように書いてあり、手で書く回は §8 のチェックリストで設計役が確かめる。

## 5. 参照リソース

| 目的 | ファイル | 必須 |
|------|----------|------|
| 絶対ルール・版面4種・枠の並べ方・退化パターン | [diagram-style-canon.md](../skills/run-x-visual-generate/references/diagram-style-canon.md) | 必須 |
| アイコンの粒度（画像が正本） | [icon-list.png](../assets/reference-images/icon-list.png) と [icon-vocabulary.md](../skills/run-x-visual-generate/references/icon-vocabulary.md) | 必須 |
| 情報量と画風の正本（画像） | [diagram-sample-cycle.png](../assets/reference-images/diagram-sample-cycle.png)。生成時は `-i` で添付される | 必須 |
| 定型文・枠の並べ方の雛形・字数・組の数 | [visual-spec.json](../skills/run-x-visual-generate/references/visual-spec.json) の `diagram`（`diagram.prompt`・`diagram.arrangements`・`diagram.text`・`diagram.drawnFields`） | 必須 |
| 量の見本（目視で比べる側。codex へは添付しない） | [diagram-density-sample-1217.png](../assets/reference-images/diagram-density-sample-1217.png)・[diagram-density-sample-1218.png](../assets/reference-images/diagram-density-sample-1218.png) | 目視の回に必須 |

---

## 6. 実行仕様

### 組み立てる回（既定）と手で書く回

**組み立てる回（既定）。** `run-visual-set.js` は、`--only` に diagram を含み `--keep-diagram-prompt` が無い回に、`build-visual-prompts.js` へ `--write-diagram-prompt` を渡す。build は `visual-structure.json` を検証してから、`visual-spec.json` の `diagram.prompt` と `diagram.arrangements` の定型文に構造データの値を差し込んで `diagram.prompt.txt` を書く。書く前に組み立てた本文を DP-C09・DP-C10・DP-C12 で照らし、1つでも欠けたら書かずに exit 1 で止まる。出力の `promptChecks.diagram` は `"composed"`（構造データが違反していれば組み立てず `"skipped-structure-invalid"`）。この回、設計役は `diagram.prompt.txt` を書かない。図を直したいときは構造データを直して組み立て直す。

**手で書く回。** `run-visual-set.js` に `--keep-diagram-prompt` を付けた回だけ、build に `--write-diagram-prompt` が渡らず、既にある `diagram.prompt.txt` をそのまま使う。構造データの欄で表せない指示をその回だけ足したいときに使う。build は既存の `diagram.prompt.txt` を DP-C09・DP-C10・DP-C12 で照らして `promptChecks.diagram` に `"checked"` と書く（ファイルが無ければ `"skipped-no-prompt"`）。手で書く回も DP-C01〜DP-C12 をすべて守る。下書きは、まず組み立てる回で出した本文を使い、そこから直す（定型文を一から写さない）。

以下のブロック1〜5は、組み立てた本文の形と、手で書く回に守る形の説明である。まず構造データの `primaryType`・`layout`・`zones` を読み、論理構造（ステップ・循環・対比など）を確かめる。`layout` が無ければ `three-panel`、ゾーンの `arrangement` が無ければ `row` として扱う。

### ブロック1: STYLE

画風を固定する。文言は `visual-spec.json` の `diagram.prompt.style` の各行を改行でつないだもので、下の枠はその写しである（テストが1字ずつ照らす。変えるときは spec の側を変えてからここを写し直す）。

```
STYLE: A clean Japanese infographic diagram for an X (Twitter) post, drawn as a full one-page explainer.
Every single pictogram and every label is short and simple, but the canvas as a whole carries rich
information: about {pairs} pictogram-and-label pairs and about {textBlocks} short text blocks, spread over {zoneCount} {zoneNounPlural}.
Pure white background (#FFFFFF). Strictly black and white: black (#000000) on white only,
with no other color anywhere and no gray fills. People are solid black filled silhouettes with no face
drawn; objects are simple black pictograms with uniform stroke weight. AI is shown as a simple black
robot pictogram (square head, two round eyes, one antenna). Match the attached icon list image in four
points only: line weight, fill density, level of simplification and the number of elements per icon.
Do not copy its colors, gradients or realistic people; the output is black and white only. Flat vector
pictogram style, no gradients, no shadows, no textures, no 3D. Show negation or failure only with a bold
black ✕ mark or a strike-through.
```

波かっこの4つは build が埋める。

| 差し込み | 値 |
|----------|----|
| `{pairs}` | 図全体の絵記号とラベルの組の数（chain と iconRow の合計。出力の `density.pairs`） |
| `{textBlocks}` | 図に描く文字の塊の数（`diagram.drawnFields` の欄のうち空でないもの。出力の `density.textBlocks`）。構造データの段で下限 `diagram.text.textBlocksMin` を下回ると VA-C16 で止まるので、組み立てた本文のここは下限以上になる |
| `{zoneCount}` | ゾーン数の英語の数の言葉（`diagram.prompt.numberWords`） |
| `{zoneNounPlural}` | layout ごとのゾーンの呼び名（`diagram.prompt.layouts.<layout>.zoneNounPlural`） |

アイコンリストから写すのは4点（線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数）だけである。一覧には色つきの記号・グラデーション・写実のカラー人物が含まれるが、色・グラデーション・写実の人物は写さない。出力は白黒だけ（VS-03・VS-11）。対比の見本 `diagram-sample-contrast.png` の人物には顔の描き込みがあるが、人物は黒く塗ったシルエットで、顔は描かない。見本の顔は写さない。

### ブロック2: LAYOUT

定型文は `visual-spec.json` から出る。文言はこの文書へ写さない（写すと二重の正本になり、片方だけ直す事故が起きる）。並びは次の順である。

1. 上の帯: `diagram.prompt.layoutCommon.head`
2. ゾーンの並べ方: `diagram.prompt.layouts.<layout>.middle.<ゾーン数>`
3. ゾーンごとの内側: `diagram.arrangements.<arrangement>.layout.<組の数>`（`{zone}` に `diagram.prompt.layouts.<layout>.zoneNames` の名前が入る）。続けて、`cycle` なら `center` か `noCenter` の1文、`iconRow` があれば `diagram.prompt.attachments.iconRow`、`conclusion` があれば `diagram.prompt.attachments.conclusion.<行数>` の1文
4. 下の帯: `diagram.prompt.layoutCommon.tail`（Fill every … の1文と Bottom band の1文。`summary` は必須なので Bottom band は常に書く。DP-C09）

`before-after` の `arrow` が `crossed` のときは、`diagram.arrangements.before-after.arrows.crossed` の句が上の段の矢印の文に入る。`steps` の番号の描き方は `layouts.steps.middle` の文のとおり言葉で指示する（DP-C10）。

ゾーンの内側の形は `zones[].arrangement` で表す。**組み立てる指示文では `nestedType` に応じた追記をしない。** 1.5.0 までの手書きでは `nestedType` が T2 のゾーンに円環の追記、T3 に左右二群の追記を足していたが、同じ形を `arrangement`（`cycle`・`before-after` など）が組の数ごとの位置まで決めて表すので、追記を足すと同じゾーンに版面の指示が2つ入る。`nestedType` は構造データの型の記録として残る（VA-C03）。手で書く回も追記を発明しない。同じ構造データから毎回違う版面が出る。

### ブロック3: CONTENT

`visual-structure.json` の中身を写す。**ここが画像内テキストの単一正本になる。** 構造データにある組・見出し・吹き出し・補足・結論の文は1つも省かない（DP-C02）。行の雛形は `diagram.prompt.content` の鍵（`title`・`heading`・`item`・`bubble.speech` / `bubble.thought`・`callout`・`cycleCenter`・`iconRow` / `iconRowItem`・`conclusion`・`summary`）で、組の位置の句は `diagram.arrangements.<arrangement>.positions.<組の数>` から出る。

- 組の行は `{zone}, {position}: {icon}.{bubble} Label under it: {label}.{callout}` の形で、組ごとに1行になる。`label` は `number` と空白なしでつないで引用する（DP-C12）
- `bubble` の形は `bubbleShape`（既定 `speech`）で `bubble.speech` か `bubble.thought` を選ぶ
- ゾーンの `conclusion`（補足の一文）・`cycleCenter`・`iconRow` は、構造データにあるゾーンだけ行を書く
- `summary` は必須で、Summary 行は常に書く（DP-C09）

`icon` は構造データの段で**英語の描画の指示**として書かれている（analyze 文書の VA-C15）。CONTENT ではそのまま引用符の外へ置き、日本語に戻さない。`label` などの描く文字は日本語のまま引用符で固定する（DP-C01 の適用箇所が icon と label で異なる点に注意する）。本文の「私」にあたる人物は一人称の人物シルエットとして描くが、そこに「僕」「私」の文字を添えない（VS-07 / VS-10）。

手で書く回に `icon` が日本語で残っている古い構造データを使うときは、次の向きで英語の描画の指示へ言い換える（組み立てる回は VA-C15 が日本語の icon を止めるので、この表は使わない）。

| `icon` の例 | 英語の描画指示 |
|-------------|----------------|
| 人物シルエット（机で悩む） | a solid black silhouette of a person sitting at a desk with a question-mark thought bubble |
| AIロボット | a simple robot head with rounded square face and antenna, black line art |
| 書類 | a document sheet with folded top-right corner |
| 専門家 | a solid black silhouette of a person in a suit with a check mark |
| 循環 | a closed circular arrow loop |
| 失敗 | a bold black ✕ mark |

### ブロック4: TYPOGRAPHY

定型文は `diagram.prompt.typography.lines` と、最後の1文の `typography.last`（`layout` が `steps` のときは `typography.lastSteps`）である。文言はこの文書へ写さない。summary の1文（The bottom-band summary is …）は省かない（DP-C09）。`steps` で最後の1文を差し替えるのは、番号を丸数字の文字（①②…）で書くと引用の外の字として VA-C11・TL-13 の規則とぶつかるので、言葉で指示した番号だけを引用の外の例外にするためである（DP-C10）。

### ブロック5: NEGATIVE

定型文は `diagram.prompt.negative` で、退化パターン9種（平坦ボックス化・文字過多・情報量の不足・文字化け・配色逸脱・画風のぶれ・構造の取り違え・人物の写実化・透過背景）を名指しで禁じる（DP-C04）。文言はこの文書へ写さない。その後ろに、構造データの `doNotDraw` の各要素が `diagram.prompt.doNotDraw`（`Do NOT draw {item}.`）の形で1行ずつ付く。`doNotDraw` はその回だけ描かない物の英語の指示で、件数と字数の上限は `diagram.instruction` が持つ（VA-C15）。

NEGATIVE に禁止語（「僕」「私」「コメント」「キャッチコピー」）を書かない。語を書けば、その字を描く手がかりになるためである。`doNotDraw` も英語の指示なので同じ向きで書く。禁止語が画像に出ないことは、構造データの段で VA-C05 がどのフィールドにも含めないことを止め、TYPOGRAPHY の「引用した文字列以外を描かない」で担保する。サムネイルの NEGATIVE も同じ向きで書いている。

不透明を明示するのは、STYLE の `Pure white background` だけでは足りないと実測で分かったためである。生成系はこれを「背景を描かない」と解釈してアルファ付きの PNG を返すことがあり、その画像は貼り先の背景色を透かすので、ダークテーマでは黒地に黒文字となって全文が消える。白紙で出るわけではないので目視でも気づきにくい。`validate-visual-assets.js` が color type で検出するが、そこで弾く前にここで防ぐ。

---

## 7. 出力テンプレート

`${XLP_IMAGE_DIR}/diagram.prompt.txt` に、§6 の5ブロックを空行1つで区切ってこの順に連結して保存する。ヘッダやコメント行を足さない（ファイル全文が拡散モデルへの入力になる）。組み立てる回は build がこの形で書く。手で書く回も同じ形にし、波かっこの差し込みはすべて値に置き換える（`{pairs}` などを残さない）。

---

## 8. 品質チェックリスト

組み立てる回は、build の出力の `promptChecks.diagram` が `"composed"` であることと、目視（`record-thumbnail-review.js --kind diagram`）で足りる。手で書く回は、`promptChecks.diagram` が `"checked"` であることに加えて、次をすべて確かめる。

| 確認項目 | 判定 |
|----------|------|
| 5ブロックが STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE の順に揃っているか | □ |
| STYLE が §6 ブロック1 の枠と同じ文で、波かっこがすべて値に置き換わっているか | □ |
| LAYOUT が構造データの `layout`（無ければ `three-panel`）と各ゾーンの `arrangement`（無ければ `row`）の定型文で、ゾーン数と組の数が一致しているか | □ |
| `nestedType` に応じた版面の追記を足していないか（ゾーンの内側の形は `arrangement` で表す） | □ |
| STYLE がアイコンリスト画像に4点（線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数）だけを合わせ、色・グラデーション・写実の人物は写さないと明記しているか（VS-11） | □ |
| NEGATIVE が見本の色と顔を写さないと書き、禁止語そのものを書いていないか（VS-03・VS-07） | □ |
| CONTENT の日本語が `visual-structure.json` と一字一句一致しているか（DP-C02） | □ |
| 図に描く文字がどれも `"…"` で1回以上書かれ、chain の組が number と label を空白なしでつないで引用されているか（DP-C12） | □ |
| `icon` がすべて英語の描画指示で、人物が黒塗りシルエットになっているか（DP-C08） | □ |
| `label`・`bubble`・`callout`・`cycleCenter`・`conclusion`・`summary` が日本語のまま引用符で囲われているか | □ |
| 白と黒以外の色を許す文が無いか（DP-C07） | □ |
| NEGATIVE に退化パターン9種がすべて含まれているか（情報量の不足を含む。DP-C04） | □ |
| 構造データの見出し・組・吹き出し・補足・結論の文を1つも省かず引用し、各ゾーンの組の行の数が `chain` の要素数と同じか（DP-C02 / VS-09） | □ |
| 構造データの `doNotDraw` が NEGATIVE の末尾に1件ずつ書かれているか | □ |
| NEGATIVE が背景の不透明・アルファチャンネル禁止を明示しているか（VS-02） | □ |
| 絵文字が含まれていないか（DP-C05） | □ |
| 拡張子が `.prompt.txt` か（DP-C06） | □ |
| `summary` の各行が CONTENT に引用符つきでそのまま書かれ、LAYOUT の Bottom band と TYPOGRAPHY の summary の1文があるか（DP-C09） | □ |
| 引用符の外に丸数字が無く、`steps` の番号を言葉で指示しているか（DP-C10） | □ |
| NEGATIVE が英字・ローマ字を文字として描かないと書き、例外を引用の中の「AI」だけにしているか（DP-C11 / VS-06） | □ |

---

## 9. 次への接続

図解は1投稿の標準4枚（図解・Xサムネイル・noteサムネイル・X投稿に貼る図解サムネイル）の1枚である。サムネイル2枚の `x-thumb.prompt.txt` / `note-thumb.prompt.txt` は `x-longpost-design-thumbnail-prompt.md` が同じ構造データから書く。X投稿に貼る図解サムネイルの `x-hook.prompt.txt` は、図解と同じく build が構造データの `hook` から組み立てる。この図解（投稿の中身を理解させる絵）とは別の、投稿を開いてもらう入口の絵であり、図解を縮めて流用しない。`run-visual-set.js` が build（図解の `diagram.prompt.txt` はここで組み立てる）→ lint → generate → validate を順に回す。生成時は `generate-images-codex.js --require-reference-images` がアイコンリスト画像を先頭の `-i` に添付する。

図解だけを作り直すときは `--only diagram` を付ける（`run-visual-set.js` でも個別の `build-visual-prompts.js` / `generate-images-codex.js` / `validate-visual-assets.js` でも同じ。個別に回すときは build に `--write-diagram-prompt` を付ける）。作り直した図解は `record-thumbnail-review.js --kind diagram` で目視の receipt を取り直す。目視では量の見本 `diagram-density-sample-1217.png` / `diagram-density-sample-1218.png` と並べて、組の数・文字の塊の数が見劣りしないかを比べる。

## 10. ワークフロー内の位置づけ

Phase 4.2（プロンプト設計）。`x-longpost-analyze-visual-structure.md`（Phase 4.1）の後、画像生成（Phase 4.3）の前。サムネイルのプロンプト設計と同じ構造データを使うので、どちらを先に書いても結果は変わらない。図解の指示文は既定で build が組み立てるので、この段で設計役が手を動かすのは `--keep-diagram-prompt` を付ける回だけである。
