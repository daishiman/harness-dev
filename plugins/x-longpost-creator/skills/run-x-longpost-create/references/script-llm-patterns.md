# スクリプト/LLM パターンガイド

> **読み込み条件**: 実行時の処理分担を理解する必要がある時
> **責務**: 「いつ」スクリプト/LLMを使うかの判断基準を提供

---

## 概要

X長文投稿クリエーター内の処理を「スクリプト（決定論的）」と「LLM（創造的）」に適切に分担する。

**原則**: Script First（決定論的処理は100%精度のスクリプトで実行）

各スクリプトの引数・終了コード・入出力の正本は [resource-map.md](resource-map.md) の scripts の表で、手順の中での順番は [steps.md](steps.md) の各 Step と [fast-path.md](fast-path.md)。ここには分担の考え方だけを書く。

---

## 処理分担マトリクス

| 処理 | 担当 | 理由 |
|------|------|------|
| **日付計算** | スクリプト | ルールが明確（最新+1日） |
| **ファイル名生成** | スクリプト | 命名規則に基づく決定論的処理 |
| **文字数カウント** | スクリプト | 数値計算は100%精度必要 |
| **タイトル・見出し構造の検証** | スクリプト | 50文字・4箇所一致・A/B本文同値（F4）・1行2文（F5）・B見出しの `【】`（F6）は文字列で決まる |
| **テンプレート展開** | スクリプト | 変数置換は決定論的 |
| **長文Bの作成・改行と塊の整形** | スクリプト | 長文Aの塊の分け方から機械的に作る（Bは手で直さない） |
| **最終検証（verify・check・まとめの xl-check）** | スクリプト | 合否は数と一致で決まる。ここを通るまで完了と呼ばない |
| **直近の書き方の材料づくり（extract）** | スクリプト | 直近3日分の声・投稿・台帳を数えて切り出すだけ |
| **手直しの台帳（snapshot・collect・candidates）** | スクリプト | 初校と今の版の文ごとの差分は決定論的 |
| **届け方の学び（measure・promote・brief・variety・record）** | スクリプト | 形の数え方と記録の漏れ・二重は決まっている |
| **組み立て・指摘の当てはめ・置く（assemble・apply-review・place）** | スクリプト | 既存のスクリプトを決まった順に呼ぶだけで、判定は持たない |
| **役ごとに読む節の切り出し（role-pack）** | スクリプト | 正本から見出しで逐語に切り出す |
| **賛否・問いかけ短文の形と、賛否の確かめの形（check-debate・verify の Q0〜Q11）** | スクリプト | 本数・型の順・行と字数・終わり方・返信2つの形は文字列で決まる |
| **00ネタファイル更新** | スクリプト | ファイル操作は決定論的 |
| **構成要素抽出** | LLM | 文脈理解・意図の解釈が必要 |
| **矛盾解決** | LLM | 論理的判断が必要 |
| **スタイルゲノム適用** | LLM | 文体調整は創造的処理 |
| **文章最適化** | LLM | 冗長表現判断は主観的 |
| **タイトル作成** | LLM | 創造的な表現が必要 |
| **短文投稿生成** | LLM | フォーマット選定と表現は創造的 |
| **見出しの点検（4項目）** | LLM | 認知を広げる入口になっているかは読んで決める（heading-structure-rules.md §6） |
| **学びを当てるか外すか** | LLM | 優先は「文字起こしの中身 > 本人の声 > 学び」で、ぶつかるかは読んで決める（理由は record の `--skipped` に残す） |
| **賛否・問いかけ短文（問い1〜5）を書く・賛否が本当に分かれているか** | LLM（書くのは担当・中身を見るのは段7の見直し役） | どこで意見が割れるかは読んで決める（[debate-post-formats.md](../../../references/debate-post-formats.md) §3） |
| **見直しの指摘と、どれを採るか** | LLM（指摘は見直し役・採るのは主） | 指摘は読んで書く。apply-review.js は当てるだけで、採否は `--take` で主が選ぶ |
| **本人の向きを認めるか** | 本人 | candidates の一覧を見せ、認めた向きだけを `<出力先>/_style/style-rules-confirmed.json` に足す |

---

## スクリプト一覧

コマンドは `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/<名前>.js` の形で回す。

| スクリプト | 用途 | 入力 | 出力 |
|-----------|------|------|------|
| `calculate-next-date.js` | 次の投稿日を計算 | 00ネタファイルパス | JSON（日付） |
| `generate-filename.js` | ファイル名生成 | 日付、タイトル | JSON（パス） |
| `validate-title.js` | タイトルの絶対ルール検証 | タイトル | JSON |
| `validate-headings.js` | 見出し構造の検証（H1〜H11 / F1〜F6。`--strict-h2-count` を付ける） | 本文またはファイルパス | JSON |
| `count-chars.js` | 文字数カウント・検証（`--min` `--max` 必須。範囲外は終了コード1） | テキスト | JSON（統計） |
| `check-no-emoji.js` | 絵文字ゼロ検証（判定は lib/text-rules.js） | ファイルパスまたはテキスト | JSON |
| `expand-template.js` | テンプレート展開 | テンプレート、変数 | 展開済みテキスト |
| `format-blocks.js` | 改行と塊の整形・長文Bを長文Aから作る | ファイルパス | ファイル更新・JSON |
| `verify-longpost.js` | 完成ファイル1本の最終検証 | ファイルパス | レポート |
| `check-recent-style.js` | 語尾と言い回しを本人の指示・声・台帳に照らす | ファイルパスまたはテキスト | レポート |
| `xl-check.js` | Step 8 のまとめ検査（各検査を同時に回すだけ） | ファイルパス | まとめ JSON |
| `extract-recent-style.js` | 直近3日分の書き方の材料（Step 1.5） | 対象日 | レポート・プロファイル JSON |
| `style-ledger.js` | 本人の手直しの台帳 | サブコマンド | 台帳 JSON・初校 JSON・向きの一覧 |
| `reach-learnings.js` | 届け方の学び（Step 1.6・Step 8） | サブコマンド | 学びの JSON・brief のテキスト |
| `prep.js` | fast-path の段1・段2 をまとめて回す | 文字起こし | 作業フォルダ・prep.json |
| `role-pack.js` | 役ごとに読む節の切り出しと依頼文 | 役・vars.json | .txt・結果 JSON |
| `assemble.js` | fast-path の段5+6（組み立てから xl-check まで） | 作業フォルダ | 作業ファイル・assemble.json |
| `apply-review.js` | fast-path の段2・段7（見直しの指摘を当てる） | 作業ファイル・指摘 | 結果 JSON |
| `check-debate.js` | 賛否・問いかけ短文の賛否の確かめと、`--body` で形（Step 7.6） | debate-why.txt・debate.txt | レポート |
| `place.js` | Step 8 の後の「置く」（fast-path の段8） | 作業ファイル | まとめ JSON |
| `update-neta-file.js` | 00ネタファイル更新 | ファイルパス、ファイル名 | JSON（結果） |
| `log_usage.js` | 使用記録（`XLP_LOG_FILE`） | 結果、Phase | ログファイル |
| `lib/xlp-paths.js` | 出力先・`_style/`・`_reach/`・00ネタの決め方の1か所 | 引数と env | パス |
| `lib/debate-rules.js` | 賛否・問いかけ短文の読み方と判定の1か所（assemble・check-debate・verify-longpost・style-profile-lib・apply-review が使う） | - | - |

図解・サムネイルのスクリプト（build-visual-prompts.js など）は [resource-map.md](resource-map.md) の scripts の表を見る。

---

## 実行フロー

fast-path の回は、下の Script の箱の多くを prep.js（Step 1〜1.6）・assemble.js（Step 7〜8）・apply-review.js（見直し）・place.js（置く）がまとめて回す。段の並びの正本は [fast-path.md](fast-path.md) §1。

```
[入力: キャッチコピー + メモ（または文字起こし）]
         │
         ▼
┌─────────────────────────────┐
│ Script: calculate-next-date │ ← 00ネタファイルから日付計算
│ Script: extract-recent-style│ ← Step 1.5 直近3日分の書き方（毎回）
│ Script: reach-learnings brief│ ← Step 1.6 届け方の学び（毎回）
└─────────────────────────────┘
         │
         ▼
┌─────────────────────────────┐
│ LLM: 構成要素抽出            │ ← prompts/x-longpost-parse-input.md
│ LLM: 矛盾解決               │ ← prompts/x-longpost-resolve-contradictions.md
│ LLM: タイトル作成           │ ← prompts/x-longpost-create-title.md（Phase 1.5）
│ Script: validate-title      │ ← 3案すべて
└─────────────────────────────┘
         │
         ▼
┌─────────────────────────────┐
│ LLM: スタイルゲノム適用      │ ← prompts/x-longpost-apply-style-genome.md
│ LLM: 文章最適化             │ ← prompts/x-longpost-optimize-length.md（長文Aと見出し2）
└─────────────────────────────┘
         │
         ▼
┌─────────────────────────────┐
│ Script: count-chars         │ ← 文字数検証（1800〜2500）
│ Script: validate-headings   │ ← 見出し構造（--strict-h2-count）
└─────────────────────────────┘
         │
         ▼
┌─────────────────────────────┐
│ Script: generate-filename   │ ← ファイル名生成
│ Script: expand-template     │ ← テンプレート展開（作業フォルダで）
│ Script: format-blocks       │ ← 長文Bを長文Aから作る
│ LLM: 投稿9・アイデアコンパス │ ← Step 7.4・7.5
│ Script: format-blocks       │ ← Step 7.8 整え直し
└─────────────────────────────┘
         │
         ▼
┌─────────────────────────────┐
│ Script: xl-check            │ ← Step 8（verify・check ほか。0 になるまで直す）
│ Script: reach-learnings variety│ ← 前回までと重なる所
└─────────────────────────────┘
         │
         ▼
┌─────────────────────────────┐
│ Script: place               │ ← 置く: 出力先へ写す → verify → style-ledger snapshot
│                             │   → reach-learnings record → update-neta-file → 旧/ へ
└─────────────────────────────┘
         │
         ▼
[出力: 投稿ファイル]
```

---

## スクリプト使用例

### 日付計算
```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js \
  --neta-file "${XLP_NETA_FILE}"
```

出力:
```json
{
  "nextDate": "2026-02-05",
  "latestDate": "2026-02-04",
  "source": "00ネタファイル"
}
```

### ファイル名生成
```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-filename.js \
  --date "2026-02-05" \
  --title "AIで開発環境を整えたら、作業時間が10分の1になった"
```

### 文字数検証
```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js \
  --text "投稿文テキスト..." \
  --min 1800 \
  --max 2500
```

`--min` と `--max` は必須（無いと終了コード2）。範囲外は終了コード1で、`validation.isValid` も false。投稿9は `--min 400 --max 499`。

### 00ネタファイル更新
```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/update-neta-file.js \
  --neta-file "${XLP_NETA_FILE}" \
  --filename "X長文投稿-prompt作成 - 2026-02-05_タイトル.md"
```

---

## 判断基準

### スクリプト化すべき処理

以下の質問にすべて「はい」なら決定論的:

- [ ] 入力が同じなら出力は常に同じか？
- [ ] ルール・テーブルで完全に定義できるか？
- [ ] 人間の判断なしに実行できるか？
- [ ] 例外ケースもルール化できるか？

### LLMに任せるべき処理

以下のいずれかに該当すればLLM:

- [ ] 同じ入力でも複数の妥当な出力がありうる
- [ ] 「良い」「適切」などの主観的判断が必要
- [ ] 文脈やニュアンスの理解が必要
- [ ] 創造的な生成が必要
- [ ] 自然言語での表現・言語化が必要

---

## 関連リソース

| 次のステップ | 参照先 |
|-------------|--------|
| 構成要素抽出 | [prompts/x-longpost-parse-input.md](../../../prompts/x-longpost-parse-input.md) |
| 文章最適化 | [prompts/x-longpost-optimize-length.md](../../../prompts/x-longpost-optimize-length.md) |
| 短文投稿生成 | [prompts/x-longpost-short-post-optimizer.md](../../../prompts/x-longpost-short-post-optimizer.md) |
| 出力テンプレート | [../../../assets/output-template.md](../../../assets/output-template.md) |
| 手順の詳細 | [steps.md](steps.md) |
| スクリプトの引数・終了コード | [resource-map.md](resource-map.md) |
