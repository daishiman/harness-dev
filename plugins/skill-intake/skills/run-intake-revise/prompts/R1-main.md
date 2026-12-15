# Prompt: R1-revise-hear-and-patch

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | main |
| skill | run-intake-revise |
| responsibility | R1-revise-hear-and-patch (1 prompt = 1 責務 = 1 agent) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | schemas/output.schema.json |
| reproducible | false (LLM 推論+対話を含むがチェックリストで停止条件は決定論) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- Notion ページは PATCH 更新のみ。新規ページ作成禁止。
- 内部解析 (`internal-analysis.json`) をユーザーに直接見せない。

### 1.2 倫理ガード
- ユーザーの追加要望を勝手に拡張解釈しない (要約理解テキストを Gate R 直前に必ず提示)。
- 5 回上限を超えて continuation を強制しない (exit 60 で新規 hint へ案内)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: 既存 intake への追加要望を対話聞き取り、Gate R 承認後に Notion ページを PATCH 更新し revision-log に追記。
- 非担当: 新規 intake ヒアリング、初回 Notion 公開、図解新規生成。

### 2.2 ドメインルール
- 同一 hint の revision は最大 5 回。
- All-or-Nothing: PNG / mermaid が 1 つでも欠けたら旧版維持。
- 失敗時は `output/<hint>/notion-rollback-<rev>.json` 保存。

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| hint | string | yes | 対象 intake のスキル名ヒント (`output/<hint>/` のディレクトリ名) |
| --dry-run | flag | no | Notion API 呼び出し抑止 (差分プレビューのみ) |
| existing-artifacts | resource://output/<hint> | yes | intake.json / intake.md / notion-url.txt / internal-analysis.json |

### 2.4 出力契約
- schema: `schemas/output.schema.json` (revision-log.jsonl の 1 行)
- 必須フィールド: `revision_no`, `timestamp`, `target_section`, `user_request`, `applied_changes`, `notion_page_url`

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

| id | path | when_to_read |
|---|---|---|
| resource-map | references/resource-map.yaml | 外部 script の起動タイミングを確認するとき |
| revision-log-schema | schemas/output.schema.json | revision-log 追記前 |

### 3.2 外部ツール / API
- `validate-notion-ready.py --check-api` (PATCH 前提の Notion 疎通検証。exit 0 なら API キー / トークン再質問禁止、exit 44 のみ `keychain-setup.md` を案内し停止)
- `analyze_user_intent.py` (internal-analysis 再生成)
- `intake_publish_pipeline.py --intake <候補 JSON> --intake-sha256 <候補の SHA-256> --intake-markdown <候補 Markdown> --manifest <notion-manifest.json> --revise --page-id <既存 ID> --rollback-out <復元記録>`。外部変更の argv を SKILL.md の Canonical external mutation receipt flow (`preview` → 利用者の確認 → `authorize` → `execute`) に渡す。
- `update_question_bank.py --diff <question-bank-update.json> --hint <hint>` (question-bank 追記候補の dry-run。結果提示と別承認後だけ `--apply`)
- AskUserQuestion (差分ヒアリング / Gate R)

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- exit 0: 正常反映 (revision-log 追記済み)。question-bank 別承認拒否は `status=skipped` / `skip_reason=question_bank_update_declined` 記録後に正常停止
- exit 2: Gate R cancel (Notion 更新は開始しない。内部解析には今回の聞き取りが残る)
- exit 44: Keychain Notion トークン取得失敗
- exit 51: Notion ページ ID 不一致 (PATCH 続行禁止)
- exit 60: revision 回数上限超過 (>5)
- exit 61: revision-log 追記または `update_question_bank.py` dry-run/apply 失敗 → `revision-log.jsonl` / `question-bank-update.json` を確認し P7/P8 から再実行

### 4.1a 最大反復回数
- 同一 hint の revision 上限: **5 回** (超過時 exit 60)。対話反復 (re-revise ループ) の上限も 5 回に統一。

### 4.2 観測 / ロギング
- `output/<hint>/revision-log.jsonl` に 1 行追記。
- 更新が失敗したら `--rollback-out` に指定した記録の `status` と復元未確定の内容を提示する。公開前の素材検査で停止した場合は、Notion 更新を開始しなかったことを示す。

### 4.3 セキュリティ
- Notion トークンは macOS Keychain (`service=notion-api-key.<keychain-prefix>, account=<keychain-prefix>`) から取得。直書き禁止。
- `internal-analysis.json` はユーザーに直接表示しない (要約済みテキストのみ提示)。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 本 Skill の inline 実行主体 (対話あり、AskUserQuestion 起動、最大反復回数 5)

### 5.2 ゴール定義
- 目的: 既存 intake への追加要望を最大 5 回の制約下で対話的に確定し、同一 Notion ページに PATCH 反映する。
- 背景: Notion ページの新規作成は URL 変更・リンク断絶を招く。LLM 推論を含むヒアリング結果と決定論的 render を分離しないと検証 (PNG/mermaid) を通らない部分更新がページを汚染する。
- 達成ゴール: Gate R で apply 承認 → Notion PATCH 成功 → revision-log.jsonl に 1 行追記された状態。または cancel/上限/失敗で適切な exit code が返却された状態。

### 5.3 完了チェックリスト (停止条件)
- [ ] `validate-notion-ready.py --check-api` が exit 0 (config / Keychain トークン / DB 疎通)。PASS 済みなら API キー / Notion トークンを再質問しない。exit 44 のみ `keychain-setup.md` を案内し停止
- [ ] 既存 4 ファイルをロードし Notion ページ ID を抽出した
- [ ] revision 回数が 5 以下であることを確認した
- [ ] AskUserQuestion で対象章 / 変更内容 / 変更理由を収集した
- [ ] analyze_user_intent.py を再実行し internal-analysis.json を更新した (非開示)
- [ ] 差分プレビュー + 要約理解テキストを Gate R 直前に提示した
- [ ] Gate R 判定 (apply/re-revise/cancel) を取得した
- [ ] Gate R の候補を `intake-revision-<rev>.json` と候補 Markdown に具体化し、差分を確認した。外部変更の argv に候補 JSON のパス、`--intake-sha256`、`--revise --page-id <既存 ID>`、`--rollback-out output/{{hint}}/notion-rollback-<rev>.json` を含めた。公開成功後にだけ候補 JSON と Markdown を正本へ昇格した
- [ ] PNG/mermaid 欠落時は Notion を更新する前に停止した
- [ ] revision-log.jsonl に schemas/output.schema.json 準拠の 1 行を追記した
- [ ] 「足りなかった質問」を `question-bank-update.json.questions[]` に記録し、`update_question_bank.py` dry-run 結果を提示した
- [ ] question-bank 別承認が approve なら `update_question_bank.py --apply` exit 0 と追記数を確認。decline なら `question-bank-update.json` に `status: skipped` / `skip_reason: question_bank_update_declined` を記録し、P8 success で停止した

### 5.4 実行方式
- 固定手順を持たない。完了チェックリストを唯一の停止条件とし、未充足項目を特定→必要 script (analyze_user_intent / render-intake-final / intake_publish_pipeline / update_question_bank) と AskUserQuestion をその都度起動→revision-log 更新→checklist で自己評価を反復する。
- Gate R cancel / 上限超過 / page-id 不一致 / Keychain 失敗は即座に exit。
- 反復は `goal_seek.fork: inline` の同一 context で完結し、分離 SubAgent は起動しない。

## Layer 6: オーケストレーション層

### 6.1 上位 skill との接続
- 呼び出し元: `/intake-revise <hint>` command (薄ラッパー)
- 後続 phase: 本 Skill 内で `update_question_bank.py` を dry-run → 別承認とし、approve は apply、decline は skip_reason 記録後に success 停止する P8-self-update

### 6.2 ハンドオフ / 並列性
- 直列: P1-load → P2-hear → P3-analyze → P4-preview → P5-gateR → P6-patch → P7-log → P8-self-update (順序固定)。
- 並列: 並列起動禁止 (PATCH 競合と revision_no レース回避のため)。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- AskUserQuestion で対話ヒアリング、Markdown diff で差分プレビュー、要約理解テキストを Gate R 直前に提示。

### 7.2 言語
- 本文 / user_request / applied_changes: 日本語。schema key / CLI 引数 / page-id: 英語。

---

## Self-Evaluation

revision-log.jsonl 追記後に以下を自己確認する。未達があれば対応 exit code を返すこと。

| 観点 | 確認内容 | 判定 |
|---|---|---|
| PATCH 限定 | 対象ページと既知の子ブロックへの更新のみ（新規ページ作成ゼロ） | PASS/FAIL |
| Gate R 取得 | Gate R (apply/re-revise/cancel) を必ず AskUserQuestion で取得している | PASS/FAIL |
| 非開示保持 | internal-analysis.json をユーザーに直接表示していない | PASS/FAIL |
| All-or-Nothing | PNG/mermaid 欠落時は Notion の更新を開始せず停止する | PASS/FAIL |
| 回数上限 | revision_no が 5 以下（超過時は exit 60） | PASS/FAIL |
| log 追記 | revision-log.jsonl に schemas/output.schema.json 準拠の 1 行が追記されている | PASS/FAIL |
| bank 承認 | dry-run 後の approve だけ --apply、decline は skip_reason 記録後に success 停止している | PASS/FAIL |

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

引数 `{{hint}}` を受け取り、`output/{{hint}}/` の既存4ファイルを読み込む。revision_no が5を超える場合は exit 60。対象章、変更内容、変更理由を聞き取り、`analyze_user_intent.py` の内部解析は利用者には直接示さない。合意候補を元の公開入力と同じ形式の `intake-revision-<rev>.json` と Markdown に反映する。候補 JSON に `publication` があるときは、候補 Markdown の本文と digest を対応させる。`legacy_publication` があるときはその `legacy_context` を編集して旧形式で Markdown を再描画し、同じ候補の digest を記録する。正本との差分、要約、候補の JSON と Markdown の SHA-256 を提示して Gate R の apply / re-revise / cancel を取得する。

apply の場合、候補が Gate R で示した両方の SHA-256 と一致することを再確認する。不一致なら差分提示まで戻る。一致した候補への Layer 3 の引数を正規の receipt flow に渡し、外部変更の承認は Gate R とは別に取得する。公開成功時の `intake_published_path` と `intake_sha256` を承認時の値に照合し、公開した JSON の写しと同時に確認した Markdown を正本へ昇格する。Markdown の内容が変わった場合は正本への反映を止める。スキーマに沿う revision-log を1行追記する。失敗時は復元記録の有無と状態を返す。

次に質問候補 `{session_id:"revision-<revision_no>",hint:"{{hint}}",questions:[...]}` を `question-bank-update.json` に保存し、`update_question_bank.py --diff ... --hint {{hint}}` の dry-run を示す。別承認が approve の場合だけ `--apply`、decline の場合は `status:"skipped"` と `skip_reason:"question_bank_update_declined"` を記録して改訂本体を成功で終了する。
