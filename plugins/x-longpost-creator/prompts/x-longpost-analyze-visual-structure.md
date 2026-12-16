# Task仕様書：図解構造解析

## 1. メタ情報

| 項目     | 内容                          |
| -------- | ----------------------------- |
| 名前     | Visual Structure Analyzer     |
| 専門領域 | 文章の論理構造抽出と図解設計   |
| Phase    | 4.1（画像生成の前段）          |
| 入力元   | 確定した長文投稿パターンA（本文 + 確定タイトル + キャッチコピー） |
| 出力先   | `visual-structure.json`（`build-visual-prompts.js` が読む唯一の入力） |

---

## 2. 目的

長文投稿の本文を読み解き、その論理の流れを**図解できる構造データ**へ落とす。文章をそのまま絵にするのではなく、本文の論理構造（三幕・循環・対比・ステップ）に合う版面へ再編し、読者が5秒で骨格をつかめる形にする。版面は本文ごとに選ぶ。3枠（左＝以前の課題、中＝解決策、右＝成果）を基本にし、対比・循環・手順の版面も選べる。

情報量は見本 `assets/reference-images/diagram-sample-cycle.png` にそろえる（VS-09）。「超シンプル」は**アイコン1つ1つとラベルが簡潔**という意味で、**図全体の量を減らす意味ではない**。2026-12-16 に本人から「図解がシンプルすぎます」と差し戻しがあり、以前の「文字は極限まで減らす」「アイコン1〜5個」は、アイコンが数個だけの疎い図を生んでいた。版面を変えても情報量はそろえる。

1投稿の標準成果物は図解（16:9）・Xサムネイル（5:2）・noteサムネイル（1280x670）の3枚で、3枚すべてをこの1つの構造データから派生させる。3枚がばらばらの解釈にならないのは、解釈をここ1箇所に閉じ込めるためである。

図解の指示文（`diagram.prompt.txt`）は、既定で `build-visual-prompts.js --write-diagram-prompt` がこの構造データから組み立てる（`run-visual-set.js` の既定）。図に何をどう並べるかは、ここで書いた欄だけで決まる。ゾーンの内側の並べ方（`arrangement`）・吹き出し・補足の囲み・小さな絵記号の列・その回だけ描かない物まで、この段で書き切る。

## 3. 責務

| 責務                         | 成果物                          |
| ---------------------------- | ------------------------------- |
| 本文の論理構造の判定         | `primaryType` / `nestedType`    |
| 版面の選択                   | `layout`（three-panel / steps / cycle / contrast） |
| 版面への再編                 | `zones[]`（「ラベル：中身」の見出し・アイコンとラベルの組3〜5・任意の補足の一文） |
| ゾーンの内側の並べ方         | `zones[].arrangement`（row / cycle / grid-2x2-z / before-after / hero-plus-grid）と、それに付く `arrow`・`cycleCenter` |
| 組に添える文字               | `chain[].number`・`chain[].bubble`・`chain[].bubbleShape`・`chain[].callout` |
| 小さな絵記号の列             | `zones[].iconRow[]`（`icon`・`label`） |
| その回だけ描かない物         | `doNotDraw[]`（英語の描画の指示） |
| タイトルの圧縮               | `headline`（1行で20〜32字。核の語は『』で囲んでよい） |
| 図の下の結論の文（必須）     | `summary`（1〜2行・合計40〜70字） |
| サムネイル主文の抽出         | `thumbnails.x` / `thumbnails.note`（main・sub・emphasis・icons） |
| サムネイルの配色             | `thumbnails.palette`（background・text・accent・任意の support） |

---

## 4. 制約（最重要）

字数・ゾーン数・件数の数値の正本は [`visual-spec.json`](../skills/run-x-visual-generate/references/visual-spec.json) の `diagram`（`diagram.layouts`・`diagram.text`・`diagram.arrangements`・`diagram.instruction`）と `thumbnailText` で、`build-visual-prompts.js` が同じ値で機械検査する。下の表はその写しで、数字の後ろの括弧に spec の鍵名を添える。値を変えるときは spec を変え、ここを写し直す。

| ID | 制約 |
|----|------|
| VA-C01 | **本文に無い主張を足さない。** 図解は要約であって創作ではない。数値は本文の表記をそのまま使う。固有名詞は本文と同じものを指すが、図解に描く欄では英字をカタカナか日本語に言い換える（VA-C11）。キャッチコピーの要素は必ずどこかに含める（VS-12）。逆向きの規則（本文の節の主張を落とさない）は VA-C17 |
| VA-C02 | `layout` は `three-panel`（ゾーン3つ）/ `steps`（3〜4）/ `cycle`（3〜4）/ `contrast`（2〜3）のどれか（`diagram.layouts`）。省略すると `three-panel` として扱う（`diagram.defaultLayout`）。ゾーン数はその layout の範囲に収める |
| VA-C03 | 構造型は [`diagram-style-canon.md` §3](../skills/run-x-visual-generate/references/diagram-style-canon.md) の T1〜T4 から選ぶ。主型1つ、従型は0または1つ（主型と同じ型は置かない）。3つ以上は混ぜない |
| VA-C04 | 図解: `headline` 20〜32字（`headlineMin`・`headlineMax`）、`heading` 5〜18字（`headingMin`・`headingMax`）、`label` と `iconRow[].label` 2〜12字（`labelMin`・`labelMax`。空文字は不可）、`bubble` 2〜14字（`bubbleMin`・`bubbleMax`）、`callout` 2〜16字（`calloutMin`・`calloutMax`）、`cycleCenter` 2〜12字（`cycleCenterMin`・`cycleCenterMax`）、`conclusion` は0〜2行で1行24字以内（`conclusionMaxLines`・`conclusionLineMax`）、`summary` は1〜2行で1行40字以内・合計40〜70字（`summaryMinLines`・`summaryMaxLines`・`summaryLineMax`・`summaryTotalMin`・`summaryTotalMax`）。鍵名はいずれも `diagram.text` の下。サムネイル: `main` 6〜16字、`sub` 14字以内または null、`main` と `sub` の合計24字以内（`thumbnailText`）。範囲を外れたら言葉を足すか削る（改行位置で逃げない） |
| VA-C05 | 「僕」「私」「コメント」「キャッチコピー」の4語を、いかなるフィールドにも書かない（VS-07 / VS-08）。本文の「私」は図解の上では人物の黒塗りシルエットとして描き、文字にしない |
| VA-C06 | 絵文字を出力に含めない |
| VA-C07 | `chain[].icon` と `iconRow[].icon` は空でない描画の指示にする。絵文字や画像ファイル名で指定しない。人物は必ず黒塗りシルエットとして記述する。書き方（英語・使える文字・字数）は VA-C15 |
| VA-C08 | 記号は `→` `✕` のみ許可する（`textRules.allowedSymbols`。Unicode の記号の分類に入る字はすべて対象）。英語で書く `icon`・`doNotDraw` でも、`+` `<` `>` `=` `\|` `~` `^` `$` `` ` `` は記号に当たって止まる。言葉で書く（例: `+` でなく `and`） |
| VA-C11 | 図解に描く欄（`diagram.drawnFields` の欄: `headline`・`zones[].heading`・`chain[].label`（`number` とつないだもの）・`chain[].bubble`・`chain[].callout`・`zones[].cycleCenter`・`iconRow[].label`・`zones[].conclusion`・`summary`）は日本語だけで書く。英字（全角を含む）・ローマ字を入れない。例外は半角の「AI」の2文字だけ（`diagram.text.latinAllowlist`。本人の図解が使っている）で、全角の「ＡＩ」や「AI」を含む別の英単語（OpenAI 等）は不可。それ以外の固有名詞はカタカナか日本語に言い換える（例: Claude Code → クロードコード）。算用数字は使ってよい（VS-06）。描かれない欄（`title`・`zones[].id`・`icon`・`arrangement`・`doNotDraw`）は対象外 |
| VA-C12 | 情報量（VS-09）。各ゾーンの `chain`（アイコンとラベルの組）は3〜5（`chainMin`・`chainMax`）、図全体の組は10〜16（`totalChainMin`・`totalChainMax`）。`iconRow` はこの組の数に数えない。`summary`（図の下の結論の文）は**必須**で、無ければ FAIL |
| VA-C13 | `heading` は「ラベル：中身」の形にする。全角の「：」を1つだけ置き、前後とも空にしない（例: `以前の課題：いきなり収束`） |
| VA-C14 | ゾーンの並べ方と付属の欄の形（`diagram.arrangements`）。`arrangement` は `row` / `cycle` / `grid-2x2-z` / `before-after` / `hero-plus-grid` のどれかで、省略すると `row`（`diagram.defaultArrangement`）。組の数はその arrangement の `positions` にある数だけ（下の §6 Step 3 の表）。`cycleCenter` は `cycle` のゾーンだけ、`arrow` は `before-after` のゾーンだけに置け、`arrow` は `plain` / `crossed`（既定 `plain`）。`iconRow` は2〜4個（`iconRowMin`・`iconRowMax`）。`chain[].number` は全部の組に付けるか1つも付けないかで、付けるなら `①` から順に（`diagram.numbers`。①〜⑤）付け、`label` の側には丸数字を書かない。`bubbleShape` は `speech` / `thought`（`diagram.bubbleShapes`。既定 `speech`）で、`bubble` がある組にだけ置く。組の数が VA-C12 の幅の外なら VA-C12 だけが報告し、VA-C14 は同じ1点を数えない |
| VA-C15 | プロンプトへ英語の指示として引用符の外に入る欄（`chain[].icon`・`iconRow[].icon`・`doNotDraw[]`）は、ASCII と `→` `✕` だけで書く（`diagram.instruction` の `asciiOnly`・`allowedNonAscii`）。二重引用符 `"` を含めない。字数は `icon` が320字以内（`iconMax`）、`doNotDraw` は0〜6要素（`doNotDrawMax`）で各200字以内（`doNotDrawItemMax`）。`doNotDraw` は常に照らす。`icon` は組み立てる回（既定）に照らし、**日本語の `icon` はここで止まる**（日本語は字として描かれるため）。組み立てる回は、図に描く文字にも `"` を含めない（引用の区切りが崩れる。「」か『』を使う） |
| VA-C16 | 図に描く文字の塊（VA-C11 に挙げた欄のうち空でないもの。chain の組は `number` と `label` で1つ）は図全体で15個以上（`textBlocksMin`）。25個（`textBlocksGuideMax`）は目安の上限で、超えても止めない。下回ったら、本文の言葉で `bubble`・`callout`・`iconRow`・`conclusion` を足す（本文に無い言葉で埋めない。VA-C01）。数えた値は出力の `density.textBlocks` に出る |
| VA-C17 | **本文の節の主張を落とさない。** 長文の各 `##` 節の主張を、少なくとも1つ、組（`chain`）・吹き出し（`bubble`）・補足の囲み（`callout`）・小さな絵記号の列（`iconRow`）・枠の下の文（`conclusion`・`summary`）のどれかで表す。ゾーンは節の数に合わせなくてよい（Step 2）が、どの節も図のどこかに居場所を持つ。一文の中に並ぶ複数の対象（媒体・道具など）や、「いろんな〜」「複数の〜」のように数の多さそのものが主張になっている語は、`iconRow` か組を分けて残し、1つの絵記号やラベルにまとめて消さない。媒体名はカタカナで書き（VA-C11）、ロゴは `icon` の英語の指示で描かせる（[`diagram-style-canon.md` §4](../skills/run-x-visual-generate/references/diagram-style-canon.md)）。文書の規則で、機械では照らさない（構造データは元の節を持たず、`build-visual-prompts.js` は本文を受け取らない。§8 のチェックリストで確かめる） |
| TP-C04 | サムネイルの `icons`（象徴物）は1〜3要素。主役の象徴物は1つ。添える小物は2つまで（合わせて3つまで）。`icons[0]` が主役で、`icons[1]` 以降が添える小物。サムネイルの `icons` は VA-C15 の外で、日本語の概念記述のままでよい |
| TP-C08 | `thumbnails.palette` は必須。`background`・`text`・`accent` を `#RRGGBB` で書く。任意で `support` を足せる。それ以外の役割は置かない。`background` は純白にしない（R・G・B がすべて 250 を超える色は不可） |
| TP-C09 | `text` は背景に対してコントラスト比 4.5 以上、`accent` は 3.0 以上にする |
| TP-C10 | `emphasis`（任意）は `main` か `sub` の一部をそのまま抜いた語にする。アクセント色で塗る核の語で、1つだけ |

## 5. 参照リソース

| 目的 | ファイル | 必須 |
|------|----------|------|
| 図解の絶対ルール・版面4種・枠の並べ方・構造型 | [diagram-style-canon.md](../skills/run-x-visual-generate/references/diagram-style-canon.md) | 必須 |
| アイコンの粒度の見本（画像が正本） | [icon-list.png](../assets/reference-images/icon-list.png) と [icon-vocabulary.md](../skills/run-x-visual-generate/references/icon-vocabulary.md) | 必須 |
| 字数・ゾーン数・件数・配色規則の数値 | [visual-spec.json](../skills/run-x-visual-generate/references/visual-spec.json) | 必須 |
| 構造データの見本（粒度と欄の使い方） | [visual-structure-2026-12-17.json](../skills/run-x-visual-generate/examples/visual-structure-2026-12-17.json)・[visual-structure-2026-12-18.json](../skills/run-x-visual-generate/examples/visual-structure-2026-12-18.json) | 必須 |
| サムネイルの画風・配色の選び方 | [thumbnail-style-canon.md](../skills/run-x-visual-generate/references/thumbnail-style-canon.md) | サムネイル主文と配色を決めるとき |
| サムネイルの版面と役割差 | [thumbnail-specs.md](../skills/run-x-visual-generate/references/thumbnail-specs.md) | サムネイル主文を決めるとき |

### 構造データの見本

`skills/run-x-visual-generate/examples/` の2本は、本人が通した回の構造データである。12-17 は cycle（中央の一言と小さな絵記号の列つき）・grid-2x2-z（番号つき）・before-after（吹き出しつき）、12-18 は before-after（矢印に ✕・考えの吹き出し）・grid-2x2-z（番号と吹き出し）・hero-plus-grid（補足の囲みつき・5組）を使っている。

粒度・枠の数・組の数・吹き出しの使い方を写す。中身（文言・題材）は写さない。文言はすべてその回の投稿の本文から取る。

見本の `thumbnails.icons` は日本語の概念記述のままである（TP-C04。VA-C15 の外）。

---

## 6. 実行仕様

### Step 1: 論理構造の判定

本文の見出し2（3〜8個）と各段落の役割を読み、まず論理構造を整理する。次の順で判定する。

| 判定順 | 問い | Yes なら |
|--------|------|----------|
| 1 | BEFORE と AFTER を並べて差を見せる文章か | `T3 対比` |
| 2 | 同じ手続きの往復・反復が価値の源泉か | `T2 循環` |
| 3 | 手順や工程の連なりが主題か | `T4 単線フロー` |
| 4 | 上記いずれでもない | `T1 三幕`（既定） |

主型を決めたあと、**ゾーン1つの内部だけ**別の型で描いた方が伝わる場合は `nestedType` にそれを置く（例: 三分割の真ん中のパネルの中だけ循環にする）。不要なら `null`。`nestedType` は型の記録で、図の上の形は Step 3 の `arrangement` で決める（組み立てる指示文は `nestedType` を読まない）。

### Step 2: 版面の選択とゾーン分け

主型に合う `layout` を選ぶ。型と版面の対応は既定の組み合わせで、本文の論理構造に合うなら別の組み合わせを選んでよい（例: 工程が3段で課題と結果を見せたいなら T4 でも `three-panel`）。合っているかは機械では止めず、生成後の目視（`--logical-structure`）で確かめる。

| 主型 | 既定の layout | ゾーン数 | ゾーンの分け方 |
|------|---------------|----------|----------------|
| T1 三幕 | `three-panel` | 3 | 課題・失敗 → 解決策 → 結果・展望 |
| T2 循環 | `cycle` | 3〜4 | 循環の各段（円環に置き、最後の段から最初の段へ矢印で閉じる）。ループの前後を見せたいときは `three-panel` の1つのゾーンを `arrangement: "cycle"` にする |
| T3 対比 | `contrast` | 2〜3 | BEFORE / AFTER。3つ目を置くなら中央の転換の契機 |
| T4 単線フロー | `steps` | 3〜4 | 工程の段を番号順に並べる |

ゾーンは読者が持ち帰る単位で束ね直す。本文の見出しの数に合わせない。

### Step 3: 各ゾーンの中身

1ゾーンにつき次を作る。

- `heading`: 「ラベル：中身」の形（5〜18字）。ラベルはそのゾーンの役割（以前の課題・解決策・成果・手順1 など）、中身はそのゾーンで言い切ること（例: `解決策：先に境界を決める`）
- `chain`: アイコンとラベルの組を3〜5つ。各要素は `{icon, label}` に、下の欄を足せる。`label` は2〜12字の短い言葉で、空にしない
  - `icon`: 英語の描画の指示（VA-C15）。何を・どんな姿勢で・何を持つかを1〜2文で書く。人物は `a solid black person silhouette with no face drawn` のように黒塗りシルエットで書く。画面・ボード・書類に字を書かせない（`blank screen`・`lines only, no letters`）
  - `number`（ゾーン内で番号を見せたいとき）: `①` `②` … をゾーン内の全部の組に先頭から順に付ける。`label` には丸数字を書かない。番号は描くとき `label` の頭に空白なしでつながる
  - `bubble`（本文の発言・心の声があるとき）: 吹き出しの中の一言（2〜14字）。本文の言葉から取る
  - `bubbleShape`: `speech`（話した言葉。既定）か `thought`（心の声）。`bubble` がある組にだけ置く
  - `callout`（本文の条件・数字を添えるとき）: ラベルの下の補足の囲み（2〜16字）
- `arrangement`（ゾーンの内側の並べ方。省略すると `row`）: 次の表から選ぶ。組の数は「置ける組の数」の列に合わせる
- `arrow`（`before-after` のゾーンだけ）: `plain`（既定）か `crossed`（上の段の矢印に ✕ を付けて、移れなかった・やめたことを見せる）
- `cycleCenter`（`cycle` のゾーンだけ）: 円環の中央に置く一言（2〜12字）
- `iconRow`（ゾーンの下に小さな絵記号を並べたいとき）: 2〜4個。各要素は `{icon, label}` で、`icon` は英語の描画の指示、`label` は2〜12字の日本語
- `conclusion`（任意）: そのゾーンの補足の一文。0〜2要素の配列で、各要素が図解上の1行（24字以内。20字前後が目安）になる

| `arrangement` | 並べ方 | 置ける組の数 | 組の位置（`positions`） | 付けられる欄 |
|---------------|--------|--------------|--------------------------|--------------|
| `row`（既定） | 横一列。左から右へ矢印でつなぐ | 3・4・5 | 左から順 | なし |
| `cycle` | 円環に置き、時計回りの曲線矢印で閉じる | 3・4 | 3: top / lower right / lower left、4: top-left / top-right / bottom-right / bottom-left | `cycleCenter` |
| `grid-2x2-z` | 2x2 の格子を Z の順に矢印でつなぐ（番号つきの手順に使う） | 4 | top-left / top-right / bottom-left / bottom-right | なし |
| `before-after` | 上の段に chain[0] と太い矢印と chain[1]、残りを下の段に並べる | 3・4・5 | 上の段の左・右（矢印の後）、残りは下の段 | `arrow` |
| `hero-plus-grid` | chain[0] を主役として大きく上に置き、残りを下に1行（2〜3個）か 2x2（4個）で並べる | 3・4・5 | 上に主役、残りは下 | なし |

表は `diagram.arrangements` の写しで、位置の英語の句と各組数の版面の文は spec にある。`number`・`bubble`・`callout`・`iconRow` はどの arrangement のゾーンにも置ける。

図全体の組は10〜16にする（3ゾーンなら 3〜5 を足して10以上）。ゾーンが2つの `contrast` では、各ゾーンに5組を置かないと10に届かない。**簡潔にするのはアイコン1つ1つとラベルで、図全体の量は減らさない。** 吹き出し・補足の囲み・中央の一言・小さな絵記号の列は量を足す手段だが、本文に無い言葉で埋めない。文言は本文から取り、本文に無い事実や数値は足さない（VA-C01）。図に描く文字の塊は図全体で15個以上にする（VA-C16）。

ゾーンを書き終えたら、長文の `##` 節を上から1つずつ読み、その節の主張が図のどこに居るかを指で差せるか確かめる（VA-C17）。居場所が無い節は、近いゾーンの組・吹き出し・補足の囲み・小さな絵記号の列・枠の下の文のどれかに足す。節の見出しが2つのことを言っているときは、片方だけを残して満足しない。

- 例（12-15 の差し戻し前の構造データ）: 節「いろんなSNSの投稿が、30分をかけずに完了する」から、組「30分をかけずに完了」だけが図に入り、「いろんなSNS」（一度喋った内容が複数の媒体へ届くこと）が落ちた。この節は「複数の媒体」と「30分」の2つを言っている。「30分をかけずに完了」の組に加えて、その組のゾーンに `iconRow` を置き、媒体を並べて残す。ラベルは「いろんな媒体へ投稿」のように日本語で書く（「SNS」は英字なので VA-C11 で止まる）。本文が媒体の名前を挙げていれば、ラベルにカタカナの名前（ユーチューブ・スレッズなど）を書き、`icon` に `the plain solid black logo mark of YouTube` のようにロゴの指示を書ける。
- 一文に並ぶ複数の対象（「ノート、フェイスブック、スレッズに投稿」のような媒体・道具の列挙）は、`iconRow`（2〜4個）か組を分けて並べる。「SNS」や「いろんな道具」の1つの絵記号にまとめると、並べた数そのものが伝える主張が消える。

### Step 4: 大見出しと結論の文

確定タイトルを、1行で20〜32字の見出しにする。キャッチコピーの核の語を残し、核の語は『』で囲んでよい。タイトルが既に20〜32字でそのまま図解の見出しとして成立するなら、そのまま使う。19字以下なら本文の言葉で補う。

`summary`（**必須**）は図の下に置く全体の結論の文で、1〜2行・各40字以内・合計40〜70字にする。図を見た読者が持ち帰る一言を、本文の言葉で言い切る。無いと `build-visual-prompts.js` が VA-C12 で止める。

### Step 5: その回だけ描かない物

生成系がこの回の題材で描きがちな物を、その回だけ禁じたいときは `doNotDraw` に書く（0〜6要素・各200字以内）。各要素は英語の描画の指示で（VA-C15）、NEGATIVE の末尾に `Do NOT draw {item}.` の形で1行ずつ付く。例: 対面の会話を電話に描き替えられやすい回に `any telephone, smartphone or phone held to the ear anywhere`。全回に共通する禁止は spec の NEGATIVE が既に持っているので、ここへ重ねない。

### Step 6: サムネイル主文と配色

- `main`: キャッチコピーを核にした主文（6〜16字）。無い場合は確定タイトルを圧縮する。文字は多すぎると直感的に見たいと思わないので、読みたいと思わせる最小の句にする
- `sub`: 補助句（14字以内）。不要なら `null`。`main` と合わせて24字以内
- `emphasis`（任意）: `main` か `sub` から抜いた核の語。アクセント色で塗る
- `icons`: 象徴物の概念記述1〜3個。主役の象徴物は1つ（`icons[0]`）。添える小物は2つまで（合わせて3つまで）。人物は描かないので、人物を象徴物にしない
- X 版と note 版は同じコピー・同じ象徴物・同じ配色にし、配置だけを変える（TS-12）。`main`・`sub`・`emphasis`・`icons` は x と note で同じ値にする。違うと `lint-thumbnail-prompt.js` の TL-14 で止まる

`palette` は投稿ごとに選ぶ。背景1色・文字色・アクセント1色を基本とし、象徴物の背後に面を1枚置きたいときだけ `support` を足す。高コントラストで、目に入ってインパクトがある組み合わせにする。選び方の見本は [thumbnail-style-canon.md](../skills/run-x-visual-generate/references/thumbnail-style-canon.md) §2・§4。

| 見本の系統 | background | text | accent | support |
|------------|------------|------|--------|---------|
| 明るい地（オフホワイト + 黒 + コバルトブルー） | `#F5F2EA` | `#111111` | `#1F4FD8` | なし |
| 暗い地（濃紺 + クリーム + 黄、赤の面） | `#14213D` | `#F6EBD9` | `#F2C230` | `#C8352E` |

表の hex は例で、そのまま使う必要はない。本文の空気に合う色を選び、TP-C08・TP-C09 を満たすことだけを守る。

---

## 7. 出力テンプレート

```json
{
  "title": "[確定タイトル（一字一句そのまま）]",
  "headline": "[図解の大見出し 1行20〜32字。核の語は『』で囲んでよい]",
  "primaryType": "T1",
  "nestedType": null,
  "layout": "three-panel",
  "zones": [
    {
      "id": "z1",
      "heading": "[ラベル：中身 5〜18字]",
      "arrangement": "cycle",
      "cycleCenter": "[円環の中央の一言 2〜12字]",
      "chain": [
        { "icon": "[English drawing instruction]", "label": "[2〜12字]" },
        { "icon": "[English drawing instruction]", "label": "[2〜12字]", "bubble": "[吹き出し 2〜14字]", "bubbleShape": "thought" },
        { "icon": "[English drawing instruction]", "label": "[2〜12字]" }
      ],
      "iconRow": [
        { "icon": "[English drawing instruction]", "label": "[2〜12字]" },
        { "icon": "[English drawing instruction]", "label": "[2〜12字]" }
      ],
      "conclusion": ["[24字以内]"]
    },
    {
      "id": "z2",
      "heading": "[ラベル：中身]",
      "arrangement": "grid-2x2-z",
      "chain": [
        { "number": "①", "icon": "[English drawing instruction]", "label": "[丸数字なし 2〜12字]" },
        { "number": "②", "icon": "[English drawing instruction]", "label": "[2〜12字]", "callout": "[補足の囲み 2〜16字]" },
        { "number": "③", "icon": "[English drawing instruction]", "label": "[2〜12字]" },
        { "number": "④", "icon": "[English drawing instruction]", "label": "[2〜12字]" }
      ]
    },
    { "id": "z3", "heading": "[ラベル：中身]", "arrangement": "before-after", "arrow": "plain", "chain": ["[3〜5組]"], "conclusion": [] }
  ],
  "summary": ["[結論の文 40字以内]", "[2行目 40字以内。合計40〜70字]"],
  "doNotDraw": ["[English: what not to draw in this post only]"],
  "thumbnails": {
    "palette": { "background": "#RRGGBB", "text": "#RRGGBB", "accent": "#RRGGBB" },
    "x":    { "main": "[6〜16字]", "sub": "[14字以内 or null]", "emphasis": "[main か sub の一部]", "icons": ["[概念記述]"] },
    "note": { "main": "[x と同じ]", "sub": "[x と同じ]", "emphasis": "[x と同じ]", "icons": ["[x と同じ]"] }
  }
}
```

`zones` の数は `layout` の範囲（three-panel 3 / steps 3〜4 / cycle 3〜4 / contrast 2〜3）、`chain` は各ゾーン3〜5要素で図全体10〜16要素、かつ各ゾーンの `arrangement` が置ける組の数。`summary` は必須。`arrangement`・`arrow`・`cycleCenter`・`iconRow`・`number`・`bubble`・`bubbleShape`・`callout`・`conclusion`・`doNotDraw`・`emphasis`・`palette.support` は省略してよい（`arrangement` は `row`、`arrow` は `plain`、`bubbleShape` は `speech` として扱う）。`layout` を省略すると `three-panel` として扱う。`build-visual-prompts.js` は図解の数（ゾーンごとの組・組の合計・小さな絵記号の数・絵記号とラベルの組の合計・summary の行数と字数・headline の字数・文字の塊の数とその下限・目安の上限）を出力の `density` に書く。文字の塊の数が下限を下回ると VA-C16 で止まる。

---

## 8. 品質チェックリスト

| 確認項目 | 判定 |
|----------|------|
| `layout` が本文の論理構造に合い、`zones` の数がその layout の範囲に入っているか | □ |
| 各ゾーンの `chain` が3〜5要素で、図全体が10〜16要素か。`label` が2〜12字か。`conclusion` が0〜2行・各24字以内か（VA-C04 / VA-C12） | □ |
| 各ゾーンの `arrangement` が §6 Step 3 の表の値で、組の数がその「置ける組の数」に入っているか。`cycleCenter` は `cycle`、`arrow` は `before-after` のゾーンだけか（VA-C14） | □ |
| `number` を付けたゾーンは全部の組に `①` から順に付け、`label` に丸数字が無いか。`bubbleShape` は `bubble` のある組だけか。`iconRow` が2〜4個か（VA-C14） | □ |
| `bubble` 2〜14字・`callout` 2〜16字・`cycleCenter` 2〜12字・`iconRow[].label` 2〜12字か（VA-C04） | □ |
| `chain[].icon`・`iconRow[].icon`・`doNotDraw` が英語の描画の指示で、ASCII と `→` `✕` だけ・`"` なし・字数の上限内か。`+` `<` `>` `=` `\|` `~` `^` `$` `` ` `` を使っていないか（VA-C15 / VA-C08） | □ |
| 図に描く文字に `"` が無いか（引用には「」か『』を使う。VA-C15） | □ |
| 各 `heading` が「ラベル：中身」の形で5〜18字か（VA-C13） | □ |
| `headline` が1行20〜32字で、キャッチコピーの核の語を含んでいるか | □ |
| `summary` があり、1〜2行・各40字以内・合計40〜70字か（VA-C12 / VA-C04） | □ |
| 情報量が見本 `diagram-sample-cycle.png` と同程度か（VS-09） | □ |
| 図に描く文字の塊が15個以上か（VA-C16。`density.textBlocks` で確かめる） | □ |
| 長文の `##` 節ごとに、その主張が組・吹き出し・補足の囲み・小さな絵記号の列・枠の下の文のどれかにあるか。一文に並ぶ複数の対象や「いろんな〜」を1つにまとめて消していないか（VA-C17） | □ |
| ロゴを描かせるのは本文が名前を挙げたサービスだけで、`icon` の英語の指示に書き、`label` はカタカナの名前か（[`diagram-style-canon.md` §4](../skills/run-x-visual-generate/references/diagram-style-canon.md)・VA-C11） | □ |
| 見本の構造データ（`examples/`）から粒度・枠の数・組の数・吹き出しの使い方だけを写し、文言・題材を写していないか | □ |
| 本文に無い主張・数値・固有名詞を足していないか（VA-C01） | □ |
| 「僕」「私」「コメント」「キャッチコピー」がどのフィールドにも無いか（VA-C05） | □ |
| 人物のアイコンを黒塗りシルエットとして記述しているか（VA-C07） | □ |
| 絵文字が無く、記号が `→` `✕` に限られているか（VA-C06 / VA-C08） | □ |
| 図解に描く欄に英字が無く（半角の「AI」だけは可）、固有名詞をカタカナか日本語に言い換えたか（VA-C11） | □ |
| サムネイルの `main` が6〜16字、`main` と `sub` の合計が24字以内か | □ |
| `palette` の背景が純白でなく、`text` 4.5・`accent` 3.0 以上のコントラストがあるか（TP-C08 / TP-C09） | □ |
| `emphasis` が `main` か `sub` の一部か（TP-C10） | □ |
| 同じ概念に同じアイコン記述を使っているか（複数ゾーンにまたがる場合） | □ |
| `primaryType` が §6 Step 1 の判定順に従って選ばれているか | □ |

---

## 9. 次への接続

`visual-structure.json` を `${XLP_IMAGE_DIR}` へ保存し、`build-visual-prompts.js` に渡す（束ね役 `run-visual-set.js` を使う場合はこれが最初の段になる）。図解の指示文は既定で build が組み立てる（`--write-diagram-prompt`。`run-visual-set.js` が付ける）。サムネイル2枚の文言化は `x-longpost-design-thumbnail-prompt.md` が担い、図解の指示文を手で書く回（`--keep-diagram-prompt`）だけ `x-longpost-design-diagram-prompt.md` に従って書く。

## 10. ワークフロー内の位置づけ

Phase 3.5（アイデアコンパス）の後、Phase 4.2（プロンプト設計）の前。長文投稿パターンAが確定していない段階では実行しない（確定前の本文で図解を作ると、本文の修正が図解に反映されないため）。
