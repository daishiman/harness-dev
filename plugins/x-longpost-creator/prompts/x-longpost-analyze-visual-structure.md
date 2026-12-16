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

長文投稿の本文を読み解き、その論理の流れを**図解できる構造データ**へ落とす。文章をそのまま絵にするのではなく、本文の論理構造（三幕・循環・対比・ステップ）に合う版面へ再編し、読者が5秒で骨格をつかめる形にする。版面は本文ごとに選ぶ。三分割は選択肢の1つで、決まった型ではない。

1投稿の標準成果物は図解（16:9）・Xサムネイル（5:2）・noteサムネイル（1280x670）の3枚で、3枚すべてをこの1つの構造データから派生させる。3枚がばらばらの解釈にならないのは、解釈をここ1箇所に閉じ込めるためである。

## 3. 責務

| 責務                         | 成果物                          |
| ---------------------------- | ------------------------------- |
| 本文の論理構造の判定         | `primaryType` / `nestedType`    |
| 版面の選択                   | `layout`（three-panel / steps / cycle / contrast） |
| 版面への再編                 | `zones[]`（小見出し・アイコン連鎖・任意の結論文） |
| タイトルの圧縮               | `headline`（6〜24字。極めてシンプルに） |
| 図解の要約（任意）           | `summary`（0〜2行） |
| サムネイル主文の抽出         | `thumbnails.x` / `thumbnails.note`（main・sub・emphasis・icons） |
| サムネイルの配色             | `thumbnails.palette`（background・text・accent・任意の support） |

---

## 4. 制約（最重要）

字数・ゾーン数の数値の正本は [`visual-spec.json`](../skills/run-x-visual-generate/references/visual-spec.json) の `diagram` と `thumbnailText` で、`build-visual-prompts.js` が同じ値で機械検査する。下の表はその写し。

| ID | 制約 |
|----|------|
| VA-C01 | **本文に無い主張を足さない。** 図解は要約であって創作ではない。数値・固有名詞は本文の表記をそのまま使う。キャッチコピーの要素は必ずどこかに含める（VS-12） |
| VA-C02 | `layout` は `three-panel`（ゾーン3つ）/ `steps`（3〜4）/ `cycle`（3〜4）/ `contrast`（2〜3）のどれか。省略すると `three-panel` として扱う。ゾーン数はその layout の範囲に収める |
| VA-C03 | 構造型は [`diagram-style-canon.md` §3](../skills/run-x-visual-generate/references/diagram-style-canon.md) の T1〜T4 から選ぶ。主型1つ、従型は0または1つ（主型と同じ型は置かない）。3つ以上は混ぜない |
| VA-C04 | 図解: `headline` 6〜24字、`heading` 2〜12字、`label` 6字以内、`conclusion` は0〜2行で1行20字以内、`summary` は0〜2行で1行24字以内。サムネイル: `main` 6〜16字、`sub` 14字以内または null、`main` と `sub` の合計24字以内。超える場合は言葉を削る（改行位置で逃げない） |
| VA-C05 | 「僕」「私」「コメント」「キャッチコピー」の4語を、いかなるフィールドにも書かない（VS-07 / VS-08）。本文の「私」は図解の上では人物の黒塗りシルエットとして描き、文字にしない |
| VA-C06 | 絵文字を出力に含めない |
| VA-C07 | アイコンは概念の記述で書く（例: `人物シルエット（机で悩む）`）。絵文字や画像ファイル名で指定しない。人物は必ず黒塗りシルエットとして記述する |
| VA-C08 | 記号は `→` `✕` のみ許可する |
| TP-C04 | サムネイルの `icons`（象徴物）は1〜3要素。主役の象徴物は1つ。添える小物は2つまで（合わせて3つまで）。`icons[0]` が主役で、`icons[1]` 以降が添える小物 |
| TP-C08 | `thumbnails.palette` は必須。`background`・`text`・`accent` を `#RRGGBB` で書く。任意で `support` を足せる。それ以外の役割は置かない。`background` は純白にしない（R・G・B がすべて 250 を超える色は不可） |
| TP-C09 | `text` は背景に対してコントラスト比 4.5 以上、`accent` は 3.0 以上にする |
| TP-C10 | `emphasis`（任意）は `main` か `sub` の一部をそのまま抜いた語にする。アクセント色で塗る核の語で、1つだけ |

## 5. 参照リソース

| 目的 | ファイル | 必須 |
|------|----------|------|
| 図解の絶対ルール・版面4種・構造型 | [diagram-style-canon.md](../skills/run-x-visual-generate/references/diagram-style-canon.md) | 必須 |
| アイコンの粒度の見本（画像が正本） | [icon-list.png](../assets/reference-images/icon-list.png) と [icon-vocabulary.md](../skills/run-x-visual-generate/references/icon-vocabulary.md) | 必須 |
| 字数・ゾーン数・配色規則の数値 | [visual-spec.json](../skills/run-x-visual-generate/references/visual-spec.json) | 必須 |
| サムネイルの画風・配色の選び方 | [thumbnail-style-canon.md](../skills/run-x-visual-generate/references/thumbnail-style-canon.md) | サムネイル主文と配色を決めるとき |
| サムネイルの版面と役割差 | [thumbnail-specs.md](../skills/run-x-visual-generate/references/thumbnail-specs.md) | サムネイル主文を決めるとき |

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

主型を決めたあと、**ゾーン1つの内部だけ**別の型で描いた方が伝わる場合は `nestedType` にそれを置く（例: 三分割の真ん中のパネルの中だけ循環にする）。不要なら `null`。

### Step 2: 版面の選択とゾーン分け

主型に合う `layout` を選ぶ。型と版面の対応は既定の組み合わせで、本文の論理構造に合うなら別の組み合わせを選んでよい（例: 工程が3段で課題と結果を見せたいなら T4 でも `three-panel`）。合っているかは機械では止めず、生成後の目視（`--logical-structure`）で確かめる。

| 主型 | 既定の layout | ゾーン数 | ゾーンの分け方 |
|------|---------------|----------|----------------|
| T1 三幕 | `three-panel` | 3 | 課題・失敗 → 解決策 → 結果・展望 |
| T2 循環 | `cycle` | 3〜4 | 循環の各段（円環に置き、最後の段から最初の段へ矢印で閉じる）。ループの前後を見せたいときは `three-panel` の真ん中に `nestedType: "T2"` を置く |
| T3 対比 | `contrast` | 2〜3 | BEFORE / AFTER。3つ目を置くなら中央の転換の契機 |
| T4 単線フロー | `steps` | 3〜4 | 工程の段を番号順に並べる |

ゾーンは読者が持ち帰る単位で束ね直す。本文の見出しの数に合わせない。

### Step 3: 各ゾーンの中身

1ゾーンにつき次を作る。

- `heading`: そのゾーンが担う局面の名前（2〜12字）
- `chain`: アイコン1〜5個の連鎖。各要素は `{icon, label}`。`label` は6字以内のキーワードで、不要なら空文字
- `conclusion`（任意）: そのゾーンの持ち帰り。0〜2要素の配列で、各要素が図解上の1行（20字以内）になる。アイコンの連鎖だけで伝わるなら省く

文字は極限まで減らす。パッと見て分かる程度の短いキーワードだけを残す。

### Step 4: 大見出し

確定タイトルを 6〜24 字へ圧縮する。極めてシンプルにし、キャッチコピーの核の語を残す。タイトルが既に24字以内でそのまま図解の見出しとして成立するなら、圧縮せずそのまま使う。

`summary`（任意）は図解の下に置く要約で、0〜2行・1行24字以内。図だけで伝わるなら省く。

### Step 5: サムネイル主文と配色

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
  "headline": "[図解の大見出し 6〜24字]",
  "primaryType": "T1",
  "nestedType": null,
  "layout": "three-panel",
  "zones": [
    {
      "id": "z1",
      "heading": "[2〜12字]",
      "chain": [
        { "icon": "[アイコンの概念記述]", "label": "[6字以内 or 空文字]" }
      ],
      "conclusion": ["[20字以内]"]
    },
    { "id": "z2", "heading": "", "chain": [] },
    { "id": "z3", "heading": "", "chain": [], "conclusion": [] }
  ],
  "summary": ["[24字以内]", "[24字以内]"],
  "thumbnails": {
    "palette": { "background": "#RRGGBB", "text": "#RRGGBB", "accent": "#RRGGBB" },
    "x":    { "main": "[6〜16字]", "sub": "[14字以内 or null]", "emphasis": "[main か sub の一部]", "icons": ["[概念記述]"] },
    "note": { "main": "[x と同じ]", "sub": "[x と同じ]", "emphasis": "[x と同じ]", "icons": ["[x と同じ]"] }
  }
}
```

`zones` の数は `layout` の範囲（three-panel 3 / steps 3〜4 / cycle 3〜4 / contrast 2〜3）、`chain` は各ゾーン1〜5要素。`conclusion`・`summary`・`emphasis`・`palette.support` は省略してよい。`layout` を省略すると `three-panel` として扱う。

---

## 8. 品質チェックリスト

| 確認項目 | 判定 |
|----------|------|
| `layout` が本文の論理構造に合い、`zones` の数がその layout の範囲に入っているか | □ |
| 各ゾーンの `chain` が1〜5要素で、`label` が6字以内か。`conclusion` が0〜2行・各20字以内か | □ |
| `headline` が6〜24字で、キャッチコピーの核の語を含んでいるか | □ |
| 本文に無い主張・数値・固有名詞を足していないか（VA-C01） | □ |
| 「僕」「私」「コメント」「キャッチコピー」がどのフィールドにも無いか（VA-C05） | □ |
| 人物のアイコンを黒塗りシルエットとして記述しているか（VA-C07） | □ |
| 絵文字が無く、記号が `→` `✕` に限られているか（VA-C06 / VA-C08） | □ |
| サムネイルの `main` が6〜16字、`main` と `sub` の合計が24字以内か | □ |
| `palette` の背景が純白でなく、`text` 4.5・`accent` 3.0 以上のコントラストがあるか（TP-C08 / TP-C09） | □ |
| `emphasis` が `main` か `sub` の一部か（TP-C10） | □ |
| 同じ概念に同じアイコン記述を使っているか（複数ゾーンにまたがる場合） | □ |
| `primaryType` が §6 Step 1 の判定順に従って選ばれているか | □ |

---

## 9. 次への接続

`visual-structure.json` を `${XLP_IMAGE_DIR}` へ保存し、`build-visual-prompts.js` に渡す（束ね役 `run-visual-set.js` を使う場合はこれが最初の段になる）。以降のプロンプト文言化は `x-longpost-design-diagram-prompt.md`（図解1枚）と `x-longpost-design-thumbnail-prompt.md`（サムネイル2枚）が担う。

## 10. ワークフロー内の位置づけ

Phase 3.5（アイデアコンパス）の後、Phase 4.2（プロンプト設計）の前。長文投稿パターンAが確定していない段階では実行しない（確定前の本文で図解を作ると、本文の修正が図解に反映されないため）。
