# Task仕様書：サムネイルプロンプト設計

## 1. メタ情報

| 項目     | 内容                          |
| -------- | ----------------------------- |
| 名前     | Thumbnail Prompt Designer     |
| 専門領域 | 拡散モデル向けプロンプト構築（サムネイル2種。X投稿に貼る図解サムネイルを手で書く回は §11） |
| Phase    | 4.2（プロンプト設計）          |
| 入力元   | `visual-structure.json` の `thumbnails` セクション（`palette`・`x`・`note`） |
| 出力先   | `${XLP_IMAGE_DIR}/x-thumb.prompt.txt` と `${XLP_IMAGE_DIR}/note-thumb.prompt.txt` |

---

## 2. 目的

同じ構造データから、**5:2** と **1280x670** の2パターンを両方作る。kind・比率・生成/納品寸法は [`visual-spec.json`](../skills/run-x-visual-generate/references/visual-spec.json) を参照する。

サムネイルは「この文章を読みたい」と思わせる絵である。文字が多すぎると直感的に見たいと思われないので、**2行の極太コピーと象徴物**だけで、目に入った瞬間のインパクトを作る。主役の象徴物は1つ。添える小物は2つまで（合わせて3つまで）。人物の画像は使わない。

図解が「理解させる絵」であるのに対し、サムネイルは「読む前の人の足を止める絵」である。**図解を縮小して流用せず、図解の画風も継承しない。** 画風の正本は [`thumbnail-style-canon.md`](../skills/run-x-visual-generate/references/thumbnail-style-canon.md) であり、図解の `diagram-style-canon.md` とは別系統である。

## 3. 責務

| 責務                     | 成果物                     |
| ------------------------ | -------------------------- |
| X サムネイルのプロンプト | `x-thumb.prompt.txt`       |
| note サムネイルのプロンプト | `note-thumb.prompt.txt` |
| 2枚の画風・配色の一致     | 同一の STYLE / TYPOGRAPHY / NEGATIVE ブロック |

---

## 4. 制約（最重要）

| ID | 制約 |
|----|------|
| TP-C01 | プロンプトの**地の文は英語**、画像に描く文字は**日本語を引用符で囲って**そのまま埋め込む。5ブロック（STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE）をこの順で全て書く。出力は `.prompt.txt`（`.md` にしない） |
| TP-C02 | STYLE / TYPOGRAPHY / NEGATIVE は**2枚のサムネイル間で完全に同一の文字列**を使い、**図解プロンプトからは複写しない**。差し替えるのは LAYOUT と CONTENT だけである（TS-12） |
| TP-C03 | 主文・補助句は `thumbnails.{x,note}.main` / `.sub` を一字一句そのまま使う。x 版と note 版は同じ文字列である（違うと TL-14 が止める）。字数（主文 6〜16字・補助句 14字以内・合計 24字以内）を外れていたら構造解析へ差し戻す（ここで勝手に変えない） |
| TP-C04 | **主役の象徴物は1つ。添える小物は2つまで（合わせて3つまで）。** `icons[0]` が主役、`icons[1]` 以降が添える小物である。矢印つきの連鎖は note 版で1本まで、X 版では作らない（TS-07） |
| TP-C05 | 四辺に 5% 以上の余白と、枠線で囲まない指示を LAYOUT に含める（TS-08） |
| TP-C06 | NEGATIVE に、人物禁止（TS-03）・透過背景とアルファチャンネルの禁止（TS-02）・[`thumbnail-style-canon.md` §3](../skills/run-x-visual-generate/references/thumbnail-style-canon.md) の情報商材的意匠のうち語り口を除く**6分類すべて**を書く |
| TP-C07 | STYLE には構造データの `thumbnails.palette` の**全色を hex 値で**書く（`support` があればそれも）。色名だけで指定しない（生成のたびに色味が動くため） |
| TP-C11 | 核の語（`emphasis`）は引用符で囲まない。引用符で囲むのは主文と補助句の2本だけで、核の語は「」で示す（引用符を3本にすると TL-09 / TL-11 が止める） |

TP-C08〜C10 は構造データ側の番号で、`build-visual-prompts.js` が配色と核の語を課金前に検査する（[x-longpost-analyze-visual-structure.md](x-longpost-analyze-visual-structure.md) の制約表）。

## 5. 参照リソース

| 目的 | ファイル | 必須 |
|------|----------|------|
| 画風・配色の役割・禁止事項の正本 | [thumbnail-style-canon.md](../skills/run-x-visual-generate/references/thumbnail-style-canon.md) | 必須 |
| 寸法・版面 | [thumbnail-specs.md](../skills/run-x-visual-generate/references/thumbnail-specs.md) | 必須 |
| 機械可読値（字数・配色の規則・比率・寸法） | [visual-spec.json](../skills/run-x-visual-generate/references/visual-spec.json) | 必須 |
| 画風の見本（明るい地・暗い地） | `assets/reference-images/thumbnail-sample-x.png`（x 版）・`thumbnail-sample-note.png`（note 版）・`thumbnail-sample-dark.png`（note 版だけ。1280x670 で比率が 5:2 でないため x 版には添付しない） | 任意（生成時に `-i` で自動添付される） |

---

## 6. 実行仕様

`{palette.background}` などの波括弧は構造データの値に置き換える。`{palette.*}` は `thumbnails.palette`、`{main}` `{sub}` `{emphasis}` `{icons}` は kind ごとの `thumbnails.x` / `thumbnails.note` の値である。

### ブロック1: STYLE（2枚で共通・文言をそのまま使う）

```
STYLE: A bold, high-contrast Japanese thumbnail graphic that makes people want to read the post.
The entire canvas is filled with one opaque solid background color {palette.background},
painted edge to edge as a flat rectangle. All lettering is {palette.text}, extra-bold and flat.
The one emphasized keyword is {palette.accent}, and {palette.accent} is also the main color of
the one main symbolic object. No other accent color appears anywhere.
The main symbolic object and its small companions may have texture, depth and gloss;
everything else is flat.
Elements occupy at most 60 percent of the canvas, and the empty background pushes the copy forward.
```

`palette.support` があるときだけ、STYLE の末尾に次の1文を足す（2枚とも同じに足す）。

```
{palette.support} appears only as one flat plane, such as a diagonal panel or a circle, behind the symbolic object.
```

配色を色そのものではなく**役割**で縛る理由は TS-05 にある。背景・文字・アクセントの3役を守り、アクセントを核の語と象徴物の2か所に閉じ込めると、色を投稿ごとに替えても視線の着地点は1つに保たれる。背景を純白にしない理由は TS-02 にある。純白は貼り先の白い UI と地続きになって画像の輪郭が消える。

### ブロック2: LAYOUT（kind ごとに差し替える）

X サムネイル（5:2）:

```
LAYOUT: 5:2 wide canvas. Split into a left text zone (65% width) and a right object zone
(35% width). The left zone holds the main line as one extra-bold Japanese headline of at
most two lines, vertically centered and left aligned, with the smaller sub line under it.
The right zone holds the one main symbolic object, large, with at most two small companions
and no arrows between them. Keep at least 5% empty margin on all four sides.
Do not draw a border frame around the canvas.
```

note サムネイル（1.91:1）:

```
LAYOUT: 1.91:1 wide canvas. Centered vertical stack: the main line as one extra-bold Japanese
headline of at most two lines at the top, the one main symbolic object in the middle with at
most two small companions (at most three shapes in one row, connected by at most one arrow
chain), and the smaller sub line at
the bottom. Everything centered horizontally. Keep at least 5% empty margin on all four sides.
Do not draw a border frame around the canvas.
```

### ブロック3: CONTENT（kind ごとに差し替える）

```
CONTENT:
Main line (very large, extra-bold, up to two lines): "{main}"
Sub line (smaller, under the main line): "{sub}"
Emphasized keyword: color only the characters 「{emphasis}」 in the accent color; every other character stays in the text color.
Symbolic object: {icons[0] を英語の描画指示へ言い換えたもの}
Small companions: {icons[1] 以降を英語の描画指示へ言い換えて列挙}
```

- `sub` が `null` の場合は Sub line の行ごと省く（空文字を渡さない）
- `emphasis` が無い場合は Emphasized keyword の行ごと省く。そのときアクセント色は象徴物にだけ乗る
- `icons` が1つだけなら Small companions の行ごと省く
- 引用符で囲むのは主文と補助句の**2本まで**であり、これが画像内テキストの単一正本になる（TS-11）

### 象徴物の言い換え（人物を使わない語彙）

図解の対応表は人物シルエットを含むため、そのまま使えない（TS-03）。同じ概念を**もの・場**へ置き換える。象徴物は質感・奥行きを持たせてよい（見本の青いガラス板・マイクのように、もの1つを主役として大きく描く）。

| 概念 | 図解での描画（人物あり） | サムネイルでの描画（人物なし） |
|------|--------------------------|--------------------------------|
| 悩む・迷い | 机で悩む人物のシルエット | a large question mark inside a rounded speech bubble |
| 会議・対話 | 向かい合う2人のシルエット | two overlapping speech bubbles |
| 専門家・判断 | スーツの人物とチェック印 | a bold check mark inside a circle |
| 作業・実務 | 作業する人物 | a stack of three horizontal bars |
| 削減・除外 | 人物と黒の ✕ | an empty square with one bar removed from a stack |
| 循環・反復 | 人物を囲む円環 | a closed circular arrow loop |
| 話す・声 | 話す人物 | a realistic studio microphone |
| 重ねる・層 | 書類を重ねる人物 | glossy translucent glass panes fanned out in 3D |

### ブロック4: TYPOGRAPHY（2枚で共通）

```
TYPOGRAPHY: All text is Japanese, rendered in an extra-bold sans-serif gothic typeface.
The main line is the largest element on the canvas, at least twice the size of the sub line.
Only the emphasized keyword changes color; every other character stays in the text color.
Render every quoted Japanese string exactly as written, crisp and undistorted.
Do not add any text that is not quoted above. Do not decorate the letterforms.
```

### ブロック5: NEGATIVE（2枚で共通・6分類すべてを書く）

```
NEGATIVE: no emoji, no human figures, no human silhouettes, no faces, no hands, no people pictograms.
The background must be one opaque, fully painted solid color covering the entire canvas;
do NOT output a transparent background and do NOT include an alpha channel; do NOT replace
the background color with white and do NOT put a gradient on the background.
No outlined text, no gradient text, no text shadow, no 3d text, no italic emphasis.
No neon, no fluorescent colors, no glowing elements, no rainbow colors, no radial gradients,
no second accent color.
No starburst, no explosion marks, no speed lines, no lightning bolt, no crown, no medal.
No huge numbers promising results, no circled numbers, no price figures.
No cluttered composition, no decorative rule, no collage, no more than three arrows.
No stock photo, no photograph of people, no cut-out photo collage.
Do NOT turn the thumbnail into a diagram: no multiple zones, no chains of pictograms.
Do NOT render garbled, distorted, or invented Japanese characters.
```

この列挙は「派手さの禁止」ではなく、**中身ではなく強調記号そのもので注意を引く手法**の禁止である。高彩度の色や暗い地は、TS-05 の役割とコントラストを守る限り使ってよい。インパクトは [`thumbnail-style-canon.md` §2](../skills/run-x-visual-generate/references/thumbnail-style-canon.md) の4手段（コピーを極端に大きく・核の語だけ色を替える・主役の象徴物を1つに絞る・高コントラストと余白）で作る。

NEGATIVE に禁止語（一人称の語・「コメント」「キャッチコピー」）を書かない。語を書けば、その字を描く手がかりになるためであり、TL-10 もプロンプト全文で禁止語を止める。画像に余計な文字が出ないことは TYPOGRAPHY の「引用した文字列以外を描かない」で担保する。図解の NEGATIVE も同じ向きで書いている。

---

## 7. 出力テンプレート

2ファイルそれぞれに、STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE を空行区切りでこの順に連結して保存する。ヘッダやコメント行を足さない（ファイル全文が拡散モデルへの入力になる）。§6 のブロック名の見出しや箇条の説明は写さず、波括弧を置き換えた定型文だけを書く。

---

## 8. 品質チェックリスト

`lint-thumbnail-prompt.js` が下表の TL-** を機械判定する。目視項目は**生成後**の絵に対して行う。

| 確認項目 | 判定器 |
|----------|--------|
| 5ブロックが順に揃っているか | TL-01 |
| STYLE が構造データの palette の全色を hex で書いているか（TP-C07） | TL-02 |
| 図解の STYLE（純白背景・白黒限定・黒塗りシルエット・アイコンリストの指定）が混入していないか（TP-C02） | TL-03 |
| NEGATIVE が人物禁止を書いているか（TS-03） | TL-04 |
| NEGATIVE が情報商材的意匠6分類を書いているか（TP-C06） | TL-05 |
| NEGATIVE が透過背景とアルファチャンネルを禁じているか（TS-02） | TL-06 |
| LAYOUT が 5% 余白と枠線禁止を書いているか（TP-C05） | TL-07 |
| LAYOUT の canvas 比率が kind と一致するか（TS-01） | TL-08 |
| 引用日本語が2本以内・主文 6〜16字・補助句 14字以内・合計 24字以内か（TS-06） | TL-09 |
| 絵文字・禁止語を含まないか（TS-10） | TL-10 |
| 主文・補助句が `visual-structure.json` と一字一句一致するか（TP-C03） | TL-11 |
| 2本の STYLE / TYPOGRAPHY / NEGATIVE が完全一致するか（TP-C02） | TL-12 |
| 引用符の外（地の文）が英語だけか（TP-C01。日本語の否定は TL-04〜TL-06 の語句で拾えないため。核の語を示す「」は、中身が引用した主文・補助句の一部のときだけ地の文に数えない） | TL-13 |
| 構造データの x 版と note 版の主文・補助句・核の語・象徴物が同じ値か（TS-12） | TL-14 |
| 主役の象徴物が1つで添える小物が2つまでか、X 版に矢印連鎖が無いか（TP-C04） | 目視 |
| 生成物に人物・情報商材化・図解化・配色の破綻が無く、高コントラストでインパクトがあるか | 目視（生成後） |

---

## 9. 次への接続

サムネイル2枚は1投稿の標準4枚（図解・Xサムネイル・noteサムネイル・X投稿に貼る図解サムネイル）のうちの2枚である。X投稿に貼る図解サムネイルの `x-hook.prompt.txt` は既定で build が構造データの `hook` から組み立てる（フラグは要らない。手で書く回は §11）。図解の `diagram.prompt.txt` は既定で `build-visual-prompts.js` が同じ構造データから組み立てる（`run-visual-set.js` が build に `--write-diagram-prompt` を渡す）。`x-longpost-design-diagram-prompt.md` で手で書くのは、構造データの欄で表せない指示をその回だけ足すとき（`--keep-diagram-prompt`）に限る。

1. サムネイル2本の `.prompt.txt` を書く（図解と X投稿に貼る図解サムネイルの2本は build が組み立てるので、既定では書かない）
2. `node scripts/run-visual-set.js --image-dir "${XLP_IMAGE_DIR}" --out "${XLP_IMAGE_DIR}/summary.json"` で build → 絵文字（`check-no-emoji.js`）→ lint → generate → validate を順に回す。lint（`lint-thumbnail-prompt.js`）が exit 0 でなければ生成へ進まない
3. サムネイルだけを作り直すときは `--only x-thumb,note-thumb` を付ける（束ね役でも個別の `build-visual-prompts.js` / `generate-images-codex.js` / `validate-visual-assets.js` でも同じ）
4. `thumbnail-style-canon.md` §5 の退化が無いか2枚とも目視する
5. 2枚を製品の画像を開く道具（[`run-x-visual-generate` Step 2](../skills/run-x-visual-generate/SKILL.md) の一覧）で開き、kind ごとの5項目の PASS receipt を `record-thumbnail-review.js` で記録してから embed する

## 10. ワークフロー内の位置づけ

標準の Phase 4.2〜4.4 に属する。accept-as-is は生成済みの4枚を採用する意味であり、サムネイルや図解を作らず終了する意味ではない。

## 11. X投稿に貼る図解サムネイル（x-hook）の指示文を手で書く回

X投稿に貼る図解サムネイル（kind `x-hook`、16:9）は、X の投稿文に貼って「この投稿を見たい」と思わせる入口の絵である。`x-hook.prompt.txt` は既定で `build-visual-prompts.js` が構造データの `hook` と `visual-spec.json` の `hook.prompt` の定型文から組み立てる。この節に従って手で書くのは、構造データの欄で表せない指示をその回だけ足すとき（`--keep-hook-prompt`）に限る。内容と画風の正本は [`x-hook-style-canon.md`](../skills/run-x-visual-generate/references/x-hook-style-canon.md)（HK-C1〜HK-C8・HK-01〜HK-12）、比率と寸法の正本は `visual-spec.json` の `kinds.x-hook` である。

1. 構造データに `hook` を書いてから、`build-visual-prompts.js` を `--only x-hook` で（`--keep-hook-prompt` を付けずに）回し、組み立てた `x-hook.prompt.txt` を下書きにする。一から書かない（5ブロックの順・矢印の本数・NEGATIVE の列挙が build の出力でそろっているため）
2. 下書きに、その回だけの指示を英語で足す。足すのは LAYOUT と CONTENT の中だけで、STYLE・TYPOGRAPHY・NEGATIVE の定型文は消さない
3. `--keep-hook-prompt` を付けて build（束ね役なら `run-visual-set.js`）を回す。build は置いてある本文を書き直さず、見出しと札の文字がすべて引用されているか（HB-11）で照らし、出力の `promptChecks["x-hook"]` が `kept` になる
4. `lint-thumbnail-prompt.js` を `--only x-hook` で回す。下表の HL-** が exit 0 でなければ生成へ進まない

| 項目 | 決まり | 判定器 |
|------|--------|--------|
| 5ブロック | STYLE / LAYOUT / CONTENT / TYPOGRAPHY / NEGATIVE をこの順で全て書く | HL-01 |
| 配色 | `thumbnails.palette` の背景・文字・アクセントの3色を hex で書く。X サムネイル・note サムネイルと同じ配色にする（HK-12） | HL-02 |
| 図解の STYLE の混入 | 純白背景・白黒限定などの図解の指定を持ち込まない | HL-03 |
| 人物禁止 | NEGATIVE に人物の描画禁止を書く（HK-03） | HL-04 |
| 情報商材的意匠 | NEGATIVE に6分類すべての禁止を書く（HK-09。TL-05 と同じ語） | HL-05 |
| 透過背景 | NEGATIVE に透過背景とアルファチャンネルの禁止を書く（HK-02） | HL-06 |
| 余白 | LAYOUT に四辺の余白と枠線で囲まない指示を書く。build の定型文の「6%・左右を上下と同じ幅に」を消さない（HK-08。HL-07 の合格線は 5%） | HL-07 |
| 比率 | LAYOUT の canvas 比率を 16:9 と書く（HK-01） | HL-08 |
| 引用 | 引用符で囲むのは `hook.headline` と各札の `label` だけで、見出し → 札の順に一字一句そのまま書く。核の語（`emphasis`）は「」で示し、引用符で囲まない（HK-11） | HL-09 |
| 文字の規則 | 絵文字・禁止語を書かない（HK-10） | HL-10 |
| 矢印 | `hook.layout` が gap なら2本、question なら1本と LAYOUT に書く（`hook.layouts` の `arrowLimit`。HK-05） | HL-11 |
| support 色 | `thumbnails.palette.support` の hex を書かない（HK-04） | HL-12 |
| 地の文 | 引用符の外（地の文）は英語だけにする（TL-13 と同じ処理） | HL-13 |
| 札の絵 | 問いでない札の絵は `iconPrompt` の英語をそのまま使う。言い換えるときは §6 の「象徴物の言い換え」表を使える。札の中の物の上に字を書かせないため、NEGATIVE の blank の1文に物の名前を並べる（HK-11） | 目視（生成後） |

TS-12 の「同じコピー」（TL-12・TL-14）は x-hook に当てない。文言と絵記号は 5:2 のサムネイルと違ってよく、そろえるのは配色だけである（HK-12）。x-hook だけを作る回（`--only x-hook`）は TL-14 を回さない。生成後の目視は `x-hook-style-canon.md` の §4 の退化と §5 の目視6項目で行い、`record-thumbnail-review.js` に `--kind x-hook` で記録する。
