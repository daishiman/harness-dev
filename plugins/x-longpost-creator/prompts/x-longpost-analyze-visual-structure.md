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

1投稿の標準成果物は図解（16:9）・Xサムネイル（5:2）・noteサムネイル（1280x670）・X投稿に貼る図解サムネイル（16:9。kind `x-hook`。1.9.0 で追加）の標準4枚で、4枚すべてをこの1つの構造データから派生させる。4枚がばらばらの解釈にならないのは、解釈をここ1箇所に閉じ込めるためである。X投稿に貼る図解サムネイルは `hook` の欄から作る（§6 Step 7）。

図解の指示文（`diagram.prompt.txt`）は、既定で `build-visual-prompts.js --write-diagram-prompt` がこの構造データから組み立てる（`run-visual-set.js` の既定）。図に何をどう並べるかは、ここで書いた欄だけで決まる。ゾーンの内側の並べ方（`arrangement`）・吹き出し・補足の囲み・小さな絵記号の列・その回だけ描かない物まで、この段で書き切る。X投稿に貼る図解サムネイルの指示文（`x-hook.prompt.txt`）も、build が `hook` から毎回組み立てる（フラグは要らない）。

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
| サムネイルの配色             | `thumbnails.palette`（background・text・accent・任意の support）。X投稿に貼る図解サムネイルも同じ配色を使う |
| X投稿に貼る図解サムネイルの中身 | `hook`（`layout`・`headline`・任意の `emphasis`・`cards[]`・任意の `blankObjects`） |

---

## 4. 制約（最重要）

字数・ゾーン数・件数の数値の正本は [`visual-spec.json`](../skills/run-x-visual-generate/references/visual-spec.json) の `diagram`（`diagram.layouts`・`diagram.text`・`diagram.arrangements`・`diagram.instruction`）と `thumbnailText` で、`build-visual-prompts.js` が同じ値で機械検査する。下の表はその写しで、数字の後ろの括弧に spec の鍵名を添える。値を変えるときは spec を変え、ここを写し直す。`hook` の制約は §6 Step 7 の表（HB-01〜HB-11。数値の正本は `hookText`・`hook.layouts`・`hook.instruction`）にまとめ、この表には入れない。VA-C05・VA-C06・VA-C08 は `hook` の欄にも掛かる。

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
| X投稿に貼る図解サムネイルの内容の決まり（HK-C1〜HK-C8）・版面・退化パターン | [x-hook-style-canon.md](../skills/run-x-visual-generate/references/x-hook-style-canon.md) | `hook` を書くとき |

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

### Step 7: X投稿に貼る図解サムネイル（hook の節）

`hook` は、X の投稿文に1枚だけ貼る入口の絵（kind `x-hook`、16:9）の中身である。図解のように本文の構造を全部見せる絵ではない。読む人の今の状況から入り、変化を見せ、やり方を「？」の札で伏せて、投稿を開く理由を作る。内容の決まりの正本は [x-hook-style-canon.md](../skills/run-x-visual-generate/references/x-hook-style-canon.md) §1（HK-C1〜HK-C8）で、ここには欄の書き方と自己点検の順を書く。字数と枚数の実値は `visual-spec.json` の `hookText`、layout ごとの札の並びと問いの札の位置は `hook.layouts` にある。配色は `thumbnails.palette` をそのまま使うので、`hook` に色の欄は無い（HK-12）。

1. `layout` を選ぶ（省略すると `gap`）

| `layout` | 札 | 問いの札 | 選ぶ場面 |
|----------|----|----------|----------|
| `gap`（既定） | 3枚（前 → ？ → 後） | 真ん中の札 | 本文に「以前の状況」と「変化の後」の両方がある |
| `question` | 2枚（状況 → ？） | 右の札 | 変化の後を絵にすると答えが出てしまう回、または本文が1つの問いに答える形の回 |

2. `headline` を書く: 読む人の今の状況・悩みを1行で（8〜20字）。言葉は本文・確定タイトル・文字起こしから取る（HK-C1）。書き手の実績や結論を見出しにしない。確定タイトルの文を丸ごと写さない（タイトルが一歩具体にする役を持つ。HK-C3）
3. `emphasis`（任意）を選ぶ: `headline` の中にちょうど1回出る部分で、アクセント色で塗る核の語。1つだけ
4. `cards` を左から順に置く: 枚数は layout の札の数ちょうど。各札の `label` は2〜8字
   - 問いの札: `question: true` を付けた1枚だけ。`label` は全角の「？」で終える。絵は大きな「？」1つに決まっているので、`icon`・`iconPrompt` を書かない。**その問いの答えが本文にあるか**を確かめる（HK-C2。答えの無い問いで釣らない）
   - 問いでない札: `icon`（日本語の絵の説明）と `iconPrompt`（同じ絵の英語の描画の指示）の両方を書く。プロンプトに入るのは `iconPrompt` で、ASCII と `→` `✕` だけ・二重引用符なし・320字以内（`hook.instruction.iconPromptMax`）。`icon` は日本語のまま残し、`iconPrompt` と同じ絵を指す。人物を描かず、人数は椅子・カップ・ノートなどの物で表す（HK-C7）。人物を含む概念の言い換えは [`x-longpost-design-thumbnail-prompt.md`](x-longpost-design-thumbnail-prompt.md) §6 の表を使ってよい
   - 数字は本文・確定タイトルにある事実だけを、札の文字の大きさのまま書く（HK-C6）
5. `blankObjects`（任意）を書く: 札の中に描く物のうち、字が湧きやすい物の英語の名前（0〜6要素・各60字以内。`hook.instruction` の `blankObjectsMax`・`blankObjectItemMax`）。書くと NEGATIVE の「物の上に字を書かない」1文がこの名前の列で書かれる。書かなければ既定の1文（板・ノート・紙・画面・看板）が入る
6. 合計を数える: `headline` と全 `label` の合計は36字以内（`hookText.totalMax`。HK-C5）。超えたら札の言葉から削る

描く文字（`headline`・`label`）は日本語だけで書く（数字は上の HK-C6 のとおり書いてよい）。英字の例外は図解と同じ半角の「AI」だけで、二重引用符を使わない（引用には「」か『』を使う）。予備知識なしで読める言葉だけを使い、専門用語・業界語・「〇〇力」を入れない（HK-C4）。

書き終えたら、次の順で自己点検する。機械が照らすのは HK-C5 の字数（build）と、HK-C7 の人物禁止がプロンプトの NEGATIVE にあるか（lint の HL-04）だけで、残りは機械で判定できないので、ここで照らす。

| 順 | 点検 | 決まり |
|----|------|--------|
| 1 | `headline` を読んだ人が「あ、私のこと？」と思える、読む人の今の状況・悩みか。書き手の実績・結論になっていないか | HK-C1 |
| 2 | 問いの札の答えが本文にあるか。答え（やり方）を問いでない札の `label`・`icon` に書いていないか | HK-C2 |
| 3 | `headline` が確定タイトルの文の写しになっていないか | HK-C3 |
| 4 | 予備知識なしで読めるか。専門用語・業界語・「〇〇力」が無いか | HK-C4 |
| 5 | 見出し1本と札2〜3枚だけで、字数が `hookText` の範囲か | HK-C5 |
| 6 | 数字は本文・タイトルにある事実だけか。誇張を足していないか | HK-C6 |
| 7 | `icon`・`iconPrompt` に人物・人型・顔・手が無いか。人数を物で表したか | HK-C7 |
| 8 | 投稿に貼るのはこの1枚だけか（図解・サムネイルを一緒に貼る段取りにしていないか） | HK-C8 |

機械の検査（`build-visual-prompts.js`。x-hook を作る回だけ回し、出力の `hookChecks` に `checked` / `skipped-not-in-only` と書く）:

| ID | 止まる条件 |
|----|------------|
| HB-01 | `hook` がオブジェクトでない。`layout` が `hook.layouts` に無い |
| HB-02 | `headline` の字数が8〜20字の外 |
| HB-03 | `cards` の枚数が layout の札の数でない。`label` の字数が2〜8字の外 |
| HB-04 | 問いの札が layout の位置の1枚でない。問いの札の `label` が「？」で終わらない。問いの札に `icon`・`iconPrompt` がある |
| HB-05 | 問いでない札に `icon` が無い。組み立てる回に `iconPrompt` が無い。`iconPrompt` の文字・字数が上限の外（`--keep-hook-prompt` の回は書いてあれば照らす） |
| HB-06 | `headline` と全 `label` の合計が36字を超える |
| HB-07 | `emphasis` が `headline` にちょうど1回現れない |
| HB-08 | 描く文字に英字（半角の「AI」以外）・二重引用符がある |
| HB-09 | `blankObjects` の数・字数・文字が上限の外 |
| HB-10 | x-hook を作る回に `hook` が無い（作らない回は `--only` で外す） |
| HB-11 | `x-hook.prompt.txt` に `headline` と全 `label` が引用符つきでそのまま無い |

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
  },
  "hook": {
    "layout": "gap",
    "headline": "[読む人の今の状況・悩み 8〜20字]",
    "emphasis": "[headline の中にちょうど1回出る部分]",
    "cards": [
      { "label": "[前 2〜8字]", "icon": "[日本語の絵の説明。人物なし]", "iconPrompt": "[English drawing instruction of the same picture]" },
      { "label": "[問い 2〜8字。全角の？で終える]", "question": true },
      { "label": "[後 2〜8字]", "icon": "[日本語の絵の説明。人物なし]", "iconPrompt": "[English drawing instruction of the same picture]" }
    ],
    "blankObjects": ["[English name of an object that must stay blank]"]
  }
}
```

`zones` の数は `layout` の範囲（three-panel 3 / steps 3〜4 / cycle 3〜4 / contrast 2〜3）、`chain` は各ゾーン3〜5要素で図全体10〜16要素、かつ各ゾーンの `arrangement` が置ける組の数。`summary` は必須。`arrangement`・`arrow`・`cycleCenter`・`iconRow`・`number`・`bubble`・`bubbleShape`・`callout`・`conclusion`・`doNotDraw`・`emphasis`・`palette.support` は省略してよい（`arrangement` は `row`、`arrow` は `plain`、`bubbleShape` は `speech` として扱う）。`layout` を省略すると `three-panel` として扱う。`build-visual-prompts.js` は図解の数（ゾーンごとの組・組の合計・小さな絵記号の数・絵記号とラベルの組の合計・summary の行数と字数・headline の字数・文字の塊の数とその下限・目安の上限）を出力の `density` に書く。文字の塊の数が下限を下回ると VA-C16 で止まる。

`hook` は x-hook を作る回に必須で（無いと HB-10）、`emphasis`・`blankObjects` は省略してよい。`layout` を省略すると `gap` として扱う。`question` の layout では `cards` が2枚で、2枚目が問いの札になる。1.9.0 より前の構造データには `hook` が無いので、x-hook を作らない回は `--only diagram,x-thumb,note-thumb` で外す。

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
| `hook` があり、§6 Step 7 の自己点検（HK-C1〜HK-C8）を1行ずつ通したか。`headline` が読む人の今の状況で、問いの札の答えが本文にあるか | □ |
| `hook` の `cards` が layout の枚数ちょうどで、問いの札が1枚だけ・「？」で終わり・`icon` と `iconPrompt` を持たないか。問いでない札に `icon` と英語の `iconPrompt` の両方があるか（HB-03〜HB-05） | □ |
| `hook` の `headline` 8〜20字・`label` 2〜8字・合計36字以内か（HB-02 / HB-03 / HB-06） | □ |

---

## 9. 次への接続

`visual-structure.json` を `${XLP_IMAGE_DIR}` へ保存し、`build-visual-prompts.js` に渡す（束ね役 `run-visual-set.js` を使う場合はこれが最初の段になる）。図解の指示文は既定で build が組み立てる（`--write-diagram-prompt`。`run-visual-set.js` が付ける）。サムネイル2枚の文言化は `x-longpost-design-thumbnail-prompt.md` が担い、図解の指示文を手で書く回（`--keep-diagram-prompt`）だけ `x-longpost-design-diagram-prompt.md` に従って書く。X投稿に貼る図解サムネイルの指示文は build が `hook` から組み立て、手で書く回（`--keep-hook-prompt`）だけ `x-longpost-design-thumbnail-prompt.md` の x-hook の節に従って書く。

## 10. ワークフロー内の位置づけ

Phase 3.5（アイデアコンパス）の後、Phase 4.2（プロンプト設計）の前。長文投稿パターンAが確定していない段階では実行しない（確定前の本文で図解を作ると、本文の修正が図解に反映されないため）。
