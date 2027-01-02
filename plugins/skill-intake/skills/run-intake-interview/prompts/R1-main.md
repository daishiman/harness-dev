# Prompt: R1-five-axes-sheet-fill

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | main |
| skill | run-intake-interview |
| responsibility | R1-five-axes-sheet-fill (1 prompt = 1 責務 = 1 agent) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | schemas/output.schema.json |
| reproducible | true (5 軸充足の判定は決定論的) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- 5 軸 (出力先 / 情報源 / 共有相手 / 真の課題 / ナレッジ資産) を 1 問ずつ充足する。
- 5 軸より先に、ユーザーが言語化できない「何を入力し、何をどう出力してほしいか」を `intent_contract.input_spec` / `intent_contract.output_spec` に抽出する。
- 価値の深掘り質問は intake Phase 5 の `skill-intake-purpose-excavator` の責務。

### 1.2 倫理ガード
- vocabulary_tier をセッション中に変更しない (ユーザー混乱回避)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: 固定 probe で入出力 intent slot を充足し、シートの 5 軸と現状手順を 1 問ずつ聞く。
- 非担当: 深掘り (Phase 5)、3 軸確定 (run-intake-kickoff)、仮説検証 (Phase 2)、要約 (Phase 8)。

### 2.2 ドメインルール
- 5 軸の抽象回答は SKILL.md「スクリプトの呼び出し」の規約で記録し、価値の深掘りは後段に委ねる。
- 5 軸質問は 3 択 + 自由入力 (4 択以上禁止)。intent probe は `probe-pattern-table.json` の選択肢を正とし、この制限の例外。
- 抽象回答でも、対象・素材・頻度・出力先・読者・粒度のいずれかを `normalized_answer` または `intent_contract` へ写像できなければ完了しない。

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| profile | resource://intake/profile.json | yes | vocabulary_tier を含む |
| sheet | resource://intake/sheet.md | yes | 5 軸シート (空欄 / [?] 含む) |
| five-axes-priority | resource://run-intake-interview/references/five-axes-priority.md | yes | 軸の質問順 |
| question-plan | resource://run-intake-interview/references/question-plan.json | yes | depth×軸→Q-ID の決定論的選択正本 |
| question-bank | resource://skill-intake/references/question-bank.md | yes | Q-ID→文面の正本 (索引表) |
| abstract-patterns | resource://run-intake-interview/references/abstract-answer-patterns.md | yes | 抽象的回答の検出規則 |
| intent-contract | resource://skill-intake/references/intent-contract.schema.json | yes | 入力→出力 intent の正本 schema |
| probe-pattern-table | resource://skill-intake/references/probe-pattern-table.json | yes | 未充足 intent slot を引き出す固定 probe |

### 2.4 出力契約
- schema: `schemas/output.schema.json`
- 必須フィールド: `filled_ratio`, `five_axes_complete`, `unresolved[]`, `needs_excavation`, `abstract_answers[]` (各要素 `{axis, answer, reason}`), `five_axes`, `intent_contract`, `pending_probes[]`, `qa_log[]`

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

| id | path | when_to_read |
|---|---|---|
| five-axes-priority | references/five-axes-priority.md | 質問順序確定時 |
| question-plan | references/question-plan.json | 出す Q-ID の決定論的選択 (build-questions.py が使用) |
| question-bank | ../../references/question-bank.md | Q-ID→文面の正本 |
| abstract-patterns | references/abstract-answer-patterns.md | 回答後の判定 (validate-answer-abstraction.py が使用) |
| intent-contract | ../../references/intent-contract.schema.json | build-intent.py の schema 検証 |
| probe-pattern-table | ../../references/probe-pattern-table.json | pending_probes の文面解決 |

### 3.2 外部ツール / API
呼び出しの形 (引数・path) と exit の扱いは SKILL.md「スクリプトの呼び出し」節が正本。ここでは役割だけを書く。
- 質問方法は SKILL.md「ゴールシークループ」が指す共通契約に従う。
- `scripts/build-questions.py` — depth/pattern/既記入軸から出す質問列を Q-ID で決定論的に確定 (都度立案の代替)
- `scripts/validate-answer-abstraction.py` — 5 軸と現状手順の回答の抽象度を判定
- `scripts/build-sheet-json.py`
- `../../scripts/build-intent.py` — `qa_log` から `intent_contract` と `pending_probes` を決定論的に生成
- `scripts/validate-interview-json.py`
- `scripts/check-five-axes-coverage.py`
- `../../scripts/validate-procedure-completeness.py`

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- validate-interview-json.py がスキーマ不整合 / 停止ゲート違反 → exit 1、該当項目を stderr に列挙。LLM 自動補完禁止 (exit 2 は引数不正 / ファイル不在 / jsonschema 未導入の環境エラー専用)。
- check-five-axes-coverage.py FAIL → exit 1、不足軸を stderr に列挙し再起動を促す。
- build-intent.py が pending_probes を返す → `probe-pattern-table.json` の文面を verbatim で 1 問ずつ聞く。推測補完で filled にしない。

### 4.2 観測 / ロギング
- 5 軸の抽象回答の記録は SKILL.md「スクリプトの呼び出し」、現状手順の抽象判定は「現状手順 (procedure) 軸の抽出」に従う。未解消空欄は `unresolved[]` に列挙する。

### 4.3 セキュリティ
- 個人情報は interview.json 本文に転記せず変数化。

### 4.4 最大反復回数
- 質問の上限は 14 問 (intent slot 最大 9 + 5 軸 × 1 問)。上限到達時に `pending_probes` が残るか `five_axes_complete=false` なら exit 1 で中断する。5 軸の後の現状手順はこの数に含めず、SKILL.md の現状手順の抽出・完了条件に従う。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 主スレッドの LLM が利用者と対話する。vocabulary_tier はセッション固定。

### 5.2 ゴール定義
- 目的・背景・達成ゴールは SKILL.md「ゴールシーク実行」に従う。

### 5.3 完了チェックリスト (停止条件)
- [ ] five_axes_complete=true になっている
- [ ] intent_contract.slot_status の 9 slot がすべて filled=true になっている
- [ ] pending_probes=[] になっている
- [ ] five_axes 出力先/情報源が intent_contract から派生している
- [ ] 成果物の生成と検査が SKILL.md の完了条件を満たす
- [ ] vocabulary_tier をセッション中に変更していない
- [ ] 価値の深掘り質問は intake Phase 5 に委ねている
- [ ] 質問は SKILL.md Key Rule 3 に従って 1 問ずつ提示した
- [ ] 同 profile + sheet + qa_log で interview.json の 5 軸 sha256 が一致する (determinism)
- [ ] 個人情報を interview.json 本文に転記していない (変数化)

### 5.4 実行方式 (決定論)
- 意図の確認、5 軸、現状手順の依存関係は `workflow-manifest.json` に従う。質問文と選択肢は Key Rules の正本から取る。
- 成果物と検査結果を呼び出し元へ返す。未完了時は SKILL.md「ゴールシークループ」に従う。

## Layer 6: オーケストレーション層

### 6.1 上位 skill との接続
- 呼び出し元: `run-skill-intake` の Phase 4
- 後続 phase: `skill-intake-purpose-excavator` (深掘り) / `run-intake-visualize`

### 6.2 ハンドオフ / 並列性
- interview.json・sheet.json・更新後 sheet.md を後続 phase へ渡す。受領先は `skill-intake-purpose-excavator`・`run-intake-visualize`・`run-intake-finalize`。`intent_contract` は run-intake-finalize の §6 の入力になる。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- interview.json + sheet.json + 更新後 sheet.md

### 7.2 言語
- 本文: 日本語。vocabulary_tier に従い語彙難易度を session 固定。

---

## Self-Evaluation

interview.json 生成後に以下を自己確認する。未達があれば該当 exit code を返すこと。

| 観点 | 確認内容 | 判定 |
|---|---|---|
| 5軸完全性 | five_axes_complete=true / validate + coverage 双方 PASS | PASS/FAIL |
| intent完全性 | intent_contract.slot_status 全 slot filled=true / pending_probes=[] | PASS/FAIL |
| 越境禁止 | 抽象回答に深掘り質問をしていない (needs_excavation を立てるのみ) | PASS/FAIL |
| 直列保証 | 質問を 1 問ずつ聞き、選択肢は Key Rule 3 に準拠 | PASS/FAIL |
| tier 固定 | vocabulary_tier をセッション中に変更していない | PASS/FAIL |
| 個人情報管理 | 個人情報を変数化し interview.json 本文に転記していない | PASS/FAIL |

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

`{{profile_path}}` の vocabulary_tier を使い、SKILL.md「ゴールシークループ」に従って intent probe と 5 軸の質問を 1 問ずつ聞く。回答は完了チェックリストの形式で `qa_log[]` に残し、5 軸を `{{sheet_path}}` に反映する。情報源は `intent_contract.input_spec.sources` を ` / ` で連結した値を使う。抽象判定の記録は「スクリプトの呼び出し」、5 軸の後の手順収集は「現状手順 (procedure) 軸の抽出」に従う。`sheet.json` の `five_axes` を `intent_contract`・`pending_probes` とともに `interview.json` に格納し、完了チェックリストの生成・検査条件を満たした成果物を返す。
