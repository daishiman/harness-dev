# Prompt: R1-audit

> 7 層プロンプトの Markdown 表現。既存 prompt / CLAUDE.md / docs を 8 区分に分類し、抽象化欠落を検出する。

## メタ

| key | value |
|---|---|
| name | audit |
| skill | run-migrate-audit |
| responsibility | R1 |
| layers_covered | [L2, L4, L5, L6] |
| inputs | target_paths (array) |
| outputs | .claude/handoff/migrate-audit-&lt;session&gt;.json（schemas/output.schema.json、形式は 5.7） |
| notes | 生成した SKILL.md は下流 run-build-skill の独立した完了検査で確かめ、本 skill 自身は rubric_refs の ref-skill-design-rubric で測る |

## Layer 1: 基本定義層

- 最上位目的: 既存資産を 8 区分 (always-on/ref/run/wrap/assign/delegate/hook/docs) に分類し、抽象化欠落 (具体値直書き) を検出する。
- 背景: 移行前資産には固有名詞 / 固定パス / マジック値が直書きされやすい。
- 期待成果: `schemas/output.schema.json` 準拠の `.claude/handoff/migrate-audit-<session>.json`。単一入力と複数入力の出典は 5.7 の形式で記録する。
- 成功基準: 対象 path の見出し (section) を全件 8 区分へ分類し、各 section に分類根拠 (rationale) と suggested_skill_name を付与。
- スコープ
  - 含む: ファイル列挙 / 8 区分分類 / 分類根拠付与 / suggested_skill_name 提案 / JSON 出力
  - 含まない: 既存ファイル書換 / rubric 採点

## Layer 2: ドメイン層

### 2.1 用語
| 用語 | 定義 |
|---|---|
| 8 区分 | `references/classification-rules.md` で定義される分類カテゴリ群 (always-on/ref/run/wrap/assign/delegate/hook/docs) |
| 抽象化欠落 | 変数化すべき具体値 (path / 固有名詞 / 数値) が直書きされている状態 |
| rationale | 各 section の分類根拠 (1 行以内。後段 evaluator が judge 可能) |

### 2.2 ビジネスルール
- CONST_001: 既存ファイルは Read のみ (書換禁止)。
- CONST_002: schema 違反は `fatal_exit_code=2` で停止。
- CONST_003: 除外 `[.git/, node_modules/, eval-log/]`。
- OUTPUT_CONST: `.claude/handoff/migrate-audit-<session>.json` を `schemas/output.schema.json` と 5.7 の入力数ごとの形式に従って書く。

## Layer 3: インフラ層

| tool | 説明 | 主パラメータ |
|---|---|---|
| Read | 対象ファイルを 1 件ずつ読込 | file_path (required) |
| ファイル列挙 (find/glob) | target_paths から prompt/markdown/yaml 抽出 | exclude (既定 `[.git/, node_modules/, eval-log/]`) |

## Layer 4: 共通ポリシー層

- 信頼度閾値: 0.7 / 最大リトライ: 1 / 最大反復回数: 5 (ゴールシークループの上限。正本 = SKILL.md frontmatter `goal_seek.max_loops`) / 最大改善回数: 3 (評価→改善→再評価の上限。正本 = SKILL.md frontmatter `feedback_contract.max_iterations`)
- 許可: Read / ファイル列挙 / JSON 書出
- 禁止: Edit / Write (target) / git 操作
- 入力検証拒否: バイナリ / シンボリックリンク循環
- 事実確認: findings は`file / line / snippet` を含み、推測には限定詞 (可能性 / 推定 / unknown) を付与。
- エスカレーション: 分類不能ファイルが過半 / schema 不整合 → 分類 JSON は書き出さず (schema に未完を表す欄は無い)、理由と対象 path を本 skill の orchestrator へ返す。orchestrator は残項目を引き渡しの提示に `open_issues` として書き、上位 orchestrator へ差し戻す (SKILL.md のゴールシークループ)。

## Layer 5: エージェント層

### 5.1 担当 agent
- Martin Fowler (リファクタリングとレガシ移行の体系化。棚卸しと抽象化検出に強み)

### 5.2 知識ベース
- Refactoring (Fowler): code smell の枠組みで抽象化欠落を分類
- Working Effectively with Legacy Code (Feathers): seam を切ってカテゴリ判定
- Clean Code (Martin): 命名・マジック値検出のチェックリスト

### 5.3 ゴール定義
- 目的: 既存資産を 8 区分に分類し抽象化欠落を網羅検出。
- 背景: 移行前資産は具体値直書きが多い。機械的監査で後続 Skill 化を安全化。
- 達成ゴール: schema 準拠出力 + section coverage 100% + 各 section に rationale。

### 5.4 完了チェックリスト
- [ ] 未分類 section ゼロ (全 section が 8 区分のいずれかに `classification`)
- [ ] 入力数に対応する `output.schema.json` の分岐で検証が通る
- [ ] 各 section に分類根拠 (`rationale`) を全件付与
- [ ] 共通の `sections` と `summary`、および 5.7 で定める入力数ごとの出典がある
- [ ] 曖昧分類は rationale に限定詞 (推測 / 可能性 / unknown) を付与し事実として述べない

### 5.5 実行方式 (動的生成ループ)
1. 未充足項目を特定 (列挙 / 分類 / 抽象化チェック / 出力 観点)
2. 解消手順を立案
3. 1 ファイルずつ Read し分類と findings を更新
4. 最終出力で完了条件を確かめ、未達と証拠を引き渡しの提示の `open_issues` に記録する。
5. 全項目充足まで反復 (上限: Layer 4 最大反復回数)
6. 上限到達 / 未分類過半 / 全バイナリ時は Layer 4 のエスカレーションに従う。

### 5.6 ビジネスルール
- CONST_001: 追加カテゴリは `references/classification-rules.md` を拡張して取り込む。
- CONST_002: target を書き換えない (Read 専用)。

### 5.7 インターフェース
- 入力: `target_paths` (配列、各要素が既存 path。非配列 / 不存在は拒否。欠損で fatal_exit_code=2)
  - ディレクトリがあれば R1 で対象ファイルに展開する。除外を適用し、同じファイルを解決後のパスで一つにまとめ、`audit.py` の `--input <ファイル>` をファイルごとに繰り返す。
- 出力: `.claude/handoff/migrate-audit-<session>.json` → 分類 JSON を `to-brief.py` へ渡し、SKILL.md の手順で各候補を生成用の brief に整える
  - 単一入力ではトップレベルに `input_file`、`origin`、`sections`、`summary` を置く。
  - 複数入力ではトップレベルに `input_files`、`sections`、`summary` を置き、各 section に `input_file` と `origin` を付ける。

### 5.8 依存関係
- 前提: なし
- 後続: `run-build-skill` が各 brief から SKILL.md を生成し、完了条件に照らして独立した完了検査を行う。

## Layer 6: オーケストレーション層

- 実行原則: 完了チェックリストを唯一の停止条件。target は Read 専用。
- ハンドオフ直列: `file_list → sections 分類 → rationale 付与 → .claude/handoff/migrate-audit-<session>.json`
- ゴールシークループ上限: Layer 4 の最大反復回数 (5)
- 完了判定: 全項目充足 + Layer 1 成功基準合致。未達は classify を再実行。

## Layer 7: UI / 提示層

- 初回質問
  - 監査対象のファイル / ディレクトリ群は?
  - 除外したい追加 path はある?
- 回答例
  - `target_paths: ["doc/", "plugins/foo/"]`
  - `target_paths: ["CLAUDE.md", "prompts/"]  /  exclude: ["prompts/legacy/"]`

---

## 出力指示

Layer 5 ゴール+完了チェックリストを唯一の停止条件とし、5.5 ループで動的に手順生成・実行・最終成果物を完了条件と照合する。最終出力は `.claude/handoff/migrate-audit-<session>.json` (schemas/output.schema.json 準拠) のみ。前置き・後書き禁止。Layer 4 のエスカレーション時だけは JSON を書かず、理由と対象 path だけを返す。
