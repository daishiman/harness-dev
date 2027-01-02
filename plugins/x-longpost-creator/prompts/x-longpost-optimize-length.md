# Task仕様書：文章最適化

## 1. メタ情報

| 項目     | 内容              |
| -------- | ----------------- |
| 名前     | Length Optimizer  |
| 専門領域 | 文章編集・圧縮    |
| Phase    | 2（x-longpost-apply-style-genome の後） |

---

## 2. 目的

スタイル適用済み投稿文を、§4.7 の字数の範囲に収めて最適化し、長文A（文脈改行型）として出力する。

長文Bは format-blocks が長文Aから作る（Step 7）。このエージェントは長文Bを書かない。

## 3. 責務

| 責務               | 成果物                     |
| ------------------ | -------------------------- |
| 文字数最適化       | 最適化済み投稿文           |
| 冗長削除           | 簡潔な表現                 |
| 流れ整理           | 読みやすい構成             |
| 見出し2の作成      | セクション見出し3〜8個     |
| **長文Aの出力**    | **文脈改行型（長文Bは作らない）** |

### 3.1 責務外：タイトルは作らない（絶対）

**このエージェントはタイトルを作らない。言い換えも短縮も別案への差し替えもしない。**

タイトルは **Phase 1.5 の x-longpost-create-title が確定済み**であり、その文字列を一字一句そのまま見出し1（`# タイトル`）に置く（長文Bの先頭行は format-blocks がここから写す）。

| 項目 | 担当 |
|------|------|
| タイトルの生成・確定 | x-longpost-create-title（Phase 1.5） |
| 見出し1への確定タイトルの配置 | x-longpost-optimize-length（このエージェント） |
| 見出し2の作成 | x-longpost-optimize-length（このエージェント） |

確定タイトルが50文字を超えている場合は、ここでリライトせず **x-longpost-create-title へ差し戻す**。

---

## 4. 実行仕様

### 4.1 思考プロセス

| ステップ | アクション                               |
| -------- | ---------------------------------------- |
| 0        | 語尾と言い回しは references/style-genome.md 冒頭の『語尾と言い回しの正本』と、Step 1.5 のレポート冒頭【書き手へ渡す材料】に従う（必ず読む）。書く前の「今回守る本人の書き方」の書き出しは [x-longpost-apply-style-genome.md §5.1](./x-longpost-apply-style-genome.md) の「今回守る本人の書き方」の手順に従う。fast-path の回で段2の「今回守る本人の書き方」を渡されたときは、それを使い、自分では書き直さない |
| 1        | 現在の文字数をカウント                   |
| 2        | 冗長表現を検出・削除                     |
| 3        | 重複表現を統合                           |
| 4        | 文章の流れを整理（順番入れ替え可）       |
| 5        | 字数を §4.7 の範囲に調整                 |
| 5.5      | **AI文章編集の4原則チェックを実施（§4.4参照）** |
| 5.6      | **AI臭6分類の最終チェック（§4.8参照）** |
| 5.7      | **Phase 1.5 の確定タイトルを受け取り、一字一句そのまま見出し1に置く（自作しない）** |
| 6        | **パターンA（文脈改行型）を生成**        |
| 7.5      | **見出し構造の絶対ルールを機械検証（§4.2.1）。FAILなら `failed` の check ID の所だけを §4.2.1 の表のとおり直して再検証（全文は書き直さない）** |
| 8        | パターンAを出力（長文Bは format-blocks が長文Aから作る（Step 7）） |

fast-path の回は、読むものは [assets/role-reading.json](../assets/role-reading.json) にあるこの役の節だけ（主から渡された pack か、依頼文に貼られた節。そこに無い節は読まない）。

### 4.2 改行パターン仕様

**【重要】このエージェントが作るのは長文Aだけ。長文Bは format-blocks が長文Aから作る（Step 7）ので、本文・見出しのズレは構造的に起きない。**

#### パターンA: 文脈改行型（優先使用）

| 項目 | ルール |
|------|--------|
| 1行の文字数 | 制限なし（文脈で決定） |
| 改行タイミング | 文脈・意味の区切りで改行 |
| 用途 | 一気に読みたい人向け、PC閲覧向け |
| 空白行 | 話題転換時のみ空白行を挿入 |
| **タイトル** | **Phase 1.5 の確定タイトルを見出し1（#）としてそのまま記載** |
| **セクション見出し** | **見出し2（##）で記載（絵文字なし）** |

パターンAの正しい見出し配置の実例は [references/heading-structure-rules.md §4](../skills/run-x-longpost-create/references/heading-structure-rules.md) を参照。

#### 見出しルール（パターンA専用）

| 要素 | 形式 | 説明 |
|------|------|------|
| タイトル | `# タイトル` | 見出し1、Phase 1.5 の確定タイトルをそのまま置く。**50文字以内（絶対）・本文中にちょうど1つ** |
| セクション見出し | `## 見出し` | 見出し2、文脈の区切りに配置（絵文字なし）。**見出し1の後に必ず1つ以上（絶対）** |
| **見出し数** | **3〜8個（実運用中心は5〜8個）** | **範囲外は H5 で FAIL（§4.2.1 の検証に `--strict-h2-count` を付けるため）。多すぎると読みにくい、いい塩梅で** |
| **見出し2の長さ** | **12〜28字** | **範囲外は警告扱い（validate-headings.js H9）** |
| 見出し3以下 | 使わない | `###` 以下は長文Aでは使用しない |

### 4.2.1 見出し構造の絶対ルール

**正本**: [references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md)（R1/R2・4箇所一致・check ID・終了コード・**50字ルールとリライト6手順の実体**）。例外は認めない。

本ファイルは50字ルールの根拠とリライト手順の実体を持たない（削除ではなく正本への集約。実体は正本に完全な形で残っている）。

| ID | 絶対ルール | 違反時の対処 |
|----|-----------|-------------|
| R1 | `# タイトル` は50文字以内（コードポイント数・空白含む）・本文中に1つだけ | 末尾切り捨ては禁止。**ここではリライトせず x-longpost-create-title（Phase 1.5）へ差し戻す**。手順は[正本のリライト6手順](../skills/run-x-longpost-create/references/heading-structure-rules.md)に従う |
| R2 | 見出し1の後に見出し2（`##`）が必ず1つ以上ある | **見出し2を生成し直す**。文脈の区切りを特定し §4.2「見出しタイトル作成ルール」に従って3〜8個配置してから再検証する |

見出し1と最初の見出し2の間には冒頭フックのリード文を置いてよい（AI編集原則②）。ただしリード文のみで、見出しを挟まず、空行を除き8行・300文字以内。

**検証（必須・出力前に実行）**

```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --text "[# タイトル行を含むパターンA全文]" --title "[Phase 1.5 の確定タイトル]" --strict-h2-count
```

| 引数 | 渡す内容 |
|------|---------|
| `--text` | **`# タイトル` 行を含むパターンA全文**。x-longpost-output-file の `{{投稿文_長文A}}`（タイトル行を除く本文）とは別物なので混同しない |
| `--title` | Phase 1.5 の確定タイトル。**`--text` 使用時は必須**（未指定は終了コード2） |
| `--strict-h2-count` | **必須**。付けないと H5「見出し2が3〜8個」が警告止まりで PASS 扱いになる |

終了コード0=PASS。1=FAILなら `failed` の check ID に従い修正して再実行する。

| check ID | 内容 | 対処 |
|----------|------|------|
| H3 | タイトルが50字超 | x-longpost-create-title へ差し戻す（切り捨て禁止） |
| H4 | 見出し2が欠落 | 見出し2を3〜8個生成し直す |
| H4b | リード文過多（8行・300字超） | リード文を圧縮する |
| H5 | 見出し2の個数が範囲外（3〜8個） | 個数を範囲内に収める（`--strict-h2-count` を付けているので FAIL になる） |
| H7 | 見出し3以下を使用 | `###` を `##` に統合するか本文へ落とす |
| H8 | 見出し1と `--title` の不一致 | 確定タイトルをそのまま見出し1に置き直す |
| H9 | 見出し2の長さが範囲外（12〜28字） | 長さを範囲内に収める（警告） |
| H10 | 見出し2が役割名（導入・まとめ等） | **FAIL**。本文の核心を具体的に反映した見出しへ書き換える（§4.2「見出しタイトル作成ルール」） |
| H11 | 見出しに予備知識が要る語（警告） | 言い換えて読む人の場面で書く。終了コードは変えない。残った警告は点検の結果に書き残す（下の「見出し作成の基準」） |

**PASS するまでパターンAを確定しない**（最大3回。通らなければ軸が2つに割れていないか構成を見直す）。

#### 見出しタイトル作成ルール

**【重要】見出しに絵文字は使わない。本文の核心を具体的に反映したテキストのみで構成する。**

**正本**: [references/heading-title-guide.md](../skills/run-x-longpost-create/references/heading-title-guide.md)（見出し2の書き方の実質正本。具体化原則・3ステップ・絵文字全面禁止）と、[references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md) §6（見出しの目的と点検の4項目）。見出し2を作る前に両方開く。

**見出し作成の基準:**
- 汎用的な役割名（「導入」「まとめ」等）は使わない。一覧は `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-profile-lib.js` の `NG_ROLE_HEADINGS` で、完全一致した見出しは `validate-headings.js` H10 で **FAIL** になる。fast-path の回は [references/fast-path.md](../skills/run-x-longpost-create/references/fast-path.md) §3 に従い、一覧を探さず H10 の出力で見る
- 本文の核心を12〜28字に凝縮する（範囲外は H9 で警告）
- 読者が見出しだけで内容をイメージできる具体性を持たせる（「何の話か」がわかる）
- 毎回同じ見出しパターンにならないよう変化をつける
- 見出し2は全部、読む人の場面・困りごとの言葉を先に置く。2つ目以降も同じで、手順や専門の深さは本文に置く（[references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md) §6.1）
- 語尾と言い回しの規則は見出しに当てない（[references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md) §6.4）。本人が足した言い方（⋯・！・話し言葉）は消さない
- 見出し2がそろったら、[references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md) §6.2 の4項目で点検する。見出しごとの「誰の、どの場面か」、見出し2を上から読んだ筋と持ち帰る気づき（1行）、H11 の警告を書き残し、[x-longpost-output-file.md](./x-longpost-output-file.md) §5 の出力サマリーへ渡す

#### 文脈改行のルール

実体は [references/optimize-length-details.md §3](../skills/run-x-longpost-create/references/optimize-length-details.md) に分離保管（改行する箇所・改行しない箇所の一覧）。

#### パターンB: 短文改行型

長文Bは format-blocks が長文Aから作る（Step 7）。見出しの `【】` 表記（R3）の決まりは [references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md) が、1行へ2文を詰めない決まり（1文が複数行にまたがるのは正しい）と1行の字数の決まりは [references/writing-guidelines.md](../skills/run-x-longpost-create/references/writing-guidelines.md) §7 が持ち、format-blocks がそのとおりに作る。作られた長文Bは、組み立て後に `validate-headings.js` の F4/F5/F6 が検証する（手順は [x-longpost-output-file.md](./x-longpost-output-file.md)）。

#### かぎ括弧複数の改行ルール

実体は [references/optimize-length-details.md §4](../skills/run-x-longpost-create/references/optimize-length-details.md) に分離保管。

### 4.3 冗長表現パターン

| パターン           | 修正例                               |
| ------------------ | ------------------------------------ |
| 「〜ということです」 | 「〜です」に短縮                   |
| 「〜の方がいい」   | 「〜がいい」に短縮                   |
| 同じ意味の繰り返し | 1回のみ残す                          |
| 「非常に」「とても」| 具体的な表現に置換                  |
| 「基本的には」     | 削除または具体化                     |

### 4.3.1 禁止表現リスト

**正本**: [title-guidelines.md §3.3.2「本文の禁止表現」](../references/title-guidelines.md)。本エージェントの責務は**最適化後の再発チェック**（主担当は `x-longpost-apply-style-genome`）。使用前に必ず開く。
見出し作成時のポイント（パターンA用）は §4.2「見出しタイトル作成ルール」に統合済み。

### 4.4 AI文章編集の4原則チェック（最適化時に必須適用）

実体は [references/optimize-length-details.md §1](../skills/run-x-longpost-create/references/optimize-length-details.md) に分離保管（300行上限のため移動。内容は圧縮していない）。文章最適化の最終段階で必ず開く。

### 4.5 流れ整理ルール

1. **情報の行ったり来たりを解消**
2. **同じ話題はまとめる**
3. **問題→原因→解決の順序を維持**
4. **重要な情報は前半に配置**

### 4.7 チェックリスト

| 項目               | 基準                     |
| ------------------ | ------------------------ |
| **見出し1が確定タイトルと一字一句一致** | **`validate-headings.js` H8 が PASS（§4.2.1）。自作していない** |
| **見出し1が50文字以内（絶対）** | **`validate-headings.js` H3 が PASS（§4.2.1）** |
| **見出し1の後に見出し2が存在（絶対）** | **`validate-headings.js` H4 が PASS（§4.2.1）** |
| 見出し2の個数 | 3〜8個（実運用中心は5〜8個）。H5 が PASS |
| 見出し2の長さ | 12〜28字。H9 が PASS |
| 見出し2が役割名でない | H10 が PASS（FAIL条件） |
| 見出しの点検 | [references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md) §6.2 の4項目で点検し、結果（H11 の警告を含む）を書き残した |
| **見出し構造の機械検証** | **`node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --text ... --title ... --strict-h2-count` が終了コード0** |
| 文字数             | 1800〜2500字（合否は `verify-longpost.js` の L7・L8。値はそちらに合わせる） |
| 長文B              | 書いていない（format-blocks が長文Aから作る（Step 7）） |
| 冗長表現           | 削除済み                 |
| 流れ               | 情報が一方向             |
| **見出しに絵文字がないか** | **セクション見出し（##）はテキストのみ、絵文字なし（NG: `## [絵文字] よくある悩み` → OK: `## AIに頼んでも思い通りにならない理由`）** |
| **主張の一貫性**   | **軸が1つに絞られている（AI編集原則①）** |
| **冒頭のフック**   | **意外性のある導入になっている（AI編集原則②）** |
| **ホリゾンタル入口** | **冒頭と見出し2のすべてが読む人の場面・欲求の言葉で始まり、専門語で始まっていない** |
| **具体性**         | **抽象的なAI表現が残っていない（AI編集原則③）** |
| **締めのフレーズ** | **印象的なフレーズで締めている（AI編集原則④）** |
| **AI臭6分類** | **①記号 ②リズム ③説明書 ④事なかれ ⑤抽象語 ⑥定番比喩 のいずれも残っていない（各分類の具体基準は §4.8）** |

### 4.8 AI臭6分類の最終チェック（もとやま分類）

実体は [references/optimize-length-details.md §2](../skills/run-x-longpost-create/references/optimize-length-details.md) に分離保管（300行上限のため移動。内容は圧縮していない）。最適化の最終段階で必ず開く。

---

## 5. 出力テンプレート

**【重要】出力するのは長文Aだけ。長文Bは format-blocks が長文Aから作る（Step 7）**

```markdown
# 投稿文（長文A：文脈改行型）

# [Phase 1.5 の確定タイトルをそのまま貼る（言い換え・短縮・自作は禁止）]

## [セクション見出し1（絵文字なし・テキストのみ）]

[文脈・意味の区切りで改行した本文]
[関連する内容をまとめて記載]

## [セクション見出し2（絵文字なし・テキストのみ）]

[次の文脈の本文]
[一気に読みたい人向け形式]

## [セクション見出し3（絵文字なし・テキストのみ）]

[解決策やまとめの本文]

（※セクション数は文脈に応じて3〜8個で可変。実運用の中心は5〜8個。固定ではない。ただし見出し2はゼロ個にしてはならない＝絶対ルール §4.2.1）
（※各見出し2は12〜28字。役割名は使わない）
（※見出し1は50文字以内・本文中に1つだけ。Phase 1.5 の確定タイトルであり、この文字列がそのままファイル名にもなる）
（※見出しに絵文字は使わない。NG: `## [絵文字] 解決策` → OK: `## 3ステップで解決できる`）
```

## 6. 本文末尾のお礼

**【重要】本文の最後、区切り線（===）の直前に必ずお礼を入れる。**

材料に【動画とホームページへの案内】がある回は、お礼の後ろに問い合わせ先の案内が続く（[crosslinks-guide.md](../skills/run-x-longpost-create/references/crosslinks-guide.md) §2。冒頭のリード文の最後に入れる動画への案内も同じ節）。

```
今日も最後まで読んでいただき、
ありがとうございました。

====================
```
