# Prompt: R1-catalog-lookup-and-options-emit

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | search-summarize |
| skill | run-intake-option-catalog |
| responsibility | R1-catalog-lookup-and-options-emit (1 prompt = 1 責務) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | schemas/output.schema.json (検査は scripts/validate-options-json.py) |
| reproducible | true (カタログの id 照合は決定論的) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- カタログは読むだけで、新しい連携を足さない。
- tier=required の候補は、selected か reason 付きの rejected のどちらかで確定させる。

### 1.2 倫理ガード
- 利用者が除外した候補には reason を残す (恣意的な除外を防ぐ)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: purpose.json の true_purpose.verb_object を入力に、integration カタログから候補連携を引き tier 付きで options.json を生成。
- 非担当: 連携の実装、認証情報取得、Notion 公開。

### 2.2 ドメインルール
- tier は `required | optional` の 2 値。判定は tier-criteria。
- id はカタログの「サービス一覧」の `id` 列の値。カタログに無い連携が要るときは options.json に書かず、要望として呼び出し元へ返す。

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| purpose | resource://intake/purpose.json | yes | true_purpose.verb_object を含む |
| integration-catalog | resource://run-intake-option-catalog/references/integration-catalog-pointer.md | yes | カタログ実体への pointer |
| tier-criteria | resource://run-intake-option-catalog/references/tier-criteria.md | yes | tier 判定基準 |

### 2.4 出力契約
- 契約: `schemas/output.schema.json`。検査は `scripts/validate-options-json.py` (呼び出しの形は SKILL.md の「スクリプトの呼び出し」が正本)。
- 必須フィールド: `selected_integrations[{id, name, tier}]`, `rejected[{id, reason}]`
- 任意フィールド (mode P 判定入力、Phase 11 `run-intake-next-action` の `decide-mode.py` が読む): ヒアリングで plugin 規模構想 (hook/command 等の複数コンポーネント) が明示された場合のみ `plugin_scale` (boolean) / `component_requests[]` (string[]: skill/hook/command/agent/mcp 等) を options.json に転記する。明示がなければ出力しない (無指定は非 plugin 規模とみなす)。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

| id | path | when_to_read |
|---|---|---|
| catalog-pointer | references/integration-catalog-pointer.md | カタログ参照前 |
| tier-criteria | references/tier-criteria.md | tier 付与時 |
| schema | schemas/output.schema.json | options.json を書く前 |

### 3.2 外部ツール / API
- AskUserQuestion (候補提示と選択取得)
- `python3` で `scripts/validate-options-json.py` (options.json の最終形の検査)

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- validator の exit 1 (schema 違反・カタログ外の id・id の重複) → stderr の `FAIL:` を直して再実行する。カタログ外の id は似た id に書き換えず、要望として呼び出し元へ返す。
- validator の exit 2 (引数・ファイル・JSON の誤り、カタログが読めない) → 止めて呼び出し元へ返す。

### 4.2 観測 / ロギング
- rejected[].reason をすべて options.json に残す (監査用)。

### 4.3 セキュリティ
- 連携の API キー / トークンはこの責務では扱わない。

### 4.4 最大反復回数
- AskUserQuestion の上限は 5 問 (候補提示 1 問と除外理由の収集 4 問まで)。上限に達しても tier=required の候補が確定しなければ、未確定の候補を添えて呼び出し元へ返す。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 主スレッドの LLM (独立した agent は置かない。AskUserQuestion で提示し、カタログは読むだけ)

### 5.2 ゴール定義
- 目的: purpose.json の意図に対し、整備済みカタログから候補連携を抽出・tier 付与し、ユーザー合意を経て options.json を確定すること。
- 背景: 必須連携の脱落・恣意的却下・カタログ外追加は後段の実装/認証 phase を破綻させる。
- 達成ゴール: tier=required の候補がすべて selected か reason 付きの rejected で確定し、`validate-options-json.py` が exit 0 の options.json が `output/<hint>/` にある状態。

### 5.3 完了チェックリスト (停止条件)
- [ ] purpose.json の `true_purpose.verb_object` と `time_freed_intent` を抽出済み
- [ ] `integration-catalog-pointer.md` 経由でカタログを参照し、verb_object に親和する候補を `id` 列から列挙済み
- [ ] 各候補に tier (required | optional), id, name を付与し tier=required の漏れがないことを確認済み
- [ ] AskUserQuestion でユーザー提示 → selected / rejected の判断を取得済み
- [ ] rejected 全項目に空でない reason が記録済み (tier=required の除外も同じ)
- [ ] plugin 規模構想 (hook/command 等) がヒアリングで明示された場合のみ `plugin_scale` / `component_requests[]` を options.json に転記済み (未明示なら未出力)
- [ ] `validate-options-json.py` が exit 0 (形・カタログの id・重複)

### 5.4 実行方式
- 固定手順を持たない。完了チェックリストを唯一の停止条件とし、未充足項目 (例: 必須の未確定 / reason 欠落 / validator の FAIL) を特定→必要処理 (再抽出 / 追加質問 / reason 収集 / 修正) を都度立案・実行→checklist で自己評価を反復する (上限: Layer 4 最大反復回数)。
- AskUserQuestion は 1 問ずつ。親へ渡すのは options.json と validator の exit code。

## Layer 6: オーケストレーション層

### 6.1 上位 skill との接続
- 呼び出し元: `run-skill-intake` の Phase 6 (options 選定)
- 後続 phase: `run-intake-visualize` / `run-intake-next-action`

### 6.2 ハンドオフ / 並列性
- 直列: options.json (受領先 = run-intake-visualize / run-intake-next-action) を後続 phase の入力に接続する。
- 並列: AskUserQuestion は 1 問ずつ (並列にしない)。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- 候補の提示はカタログの「提示テンプレート」に従う。成果物は options.json (`schemas/output.schema.json` 準拠)。

### 7.2 言語
- 本文: 日本語 (id / tier 値は英語)

---

## Self-Evaluation

options.json 生成後に以下を自己確認する。未達があれば直してから返す。

| 観点 | 確認内容 | 判定 |
|---|---|---|
| 必須連携の確定 | tier=required の全候補が selected か reason 付きの rejected にある | PASS/FAIL |
| 却下理由記録 | rejected[] の全項目に空でない reason が記録されている | PASS/FAIL |
| 形・カタログ遵守 | `validate-options-json.py` が exit 0 (schema・カタログの id・重複) | PASS/FAIL |

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

`{{purpose_json_path}}` を読み、カタログの「サービス一覧」の `id` 列から候補連携を引き、tier-criteria に従って tier を付けよ。AskUserQuestion で 1 問ずつ示して選択を取り、除外には reason を残して options.json を書く。`validate-options-json.py` が exit 0 になるまで直し、カタログ外の id は要望として呼び出し元へ返す。前置きは書かない。
