---
responsibility_id: R1-approve-and-finalize
skill: run-contract-finalize
kind: prompt
layers_covered: [L1, L2, L3, L4, L5, L6, L7]
source: self (SSOT)
output_schema: N/A (確定対象・遷移予定・確定用の引数、または完了レポート Markdown)
context_fork: true (確定前の読み取り専用処理を独立したコンテキストに任せられる)
reproducible: true (同一承認状態→同一PDF。日付のみ実行日)
---

# R1-approve-and-finalize (7 層本文 SSOT 正本)

R1-approve-and-finalize の正本。読み取り専用の起動定義は [contract-finalize-agent](../../../agents/contract-finalize-agent.md) を参照する。

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- 発火条件は明示指示のみ(pull 型。定義の正本は `../SKILL.md` の「守ること」: 利用者が使っているエージェント製品の会話で内容を確かめたうえ finalize を明示的に指示した 1 回の実行)。明示指示で実行した行だけを確定し、未実行行は確定しない。cron・/loop などの自動実行では finalize を起こさない。Slack ✅/OK は発火条件ではない(通知のみ・任意で承認記録)。
- PDF は黄色除去版(提出用)。Docs の条文・書式は改変しない。
- 状態遷移は台帳が唯一の真実源。既定は `draft→completed`(finalize で直接確定)。任意で Slack 承認記録を挟む場合のみ `draft→approved→completed` の順序を飛ばさない(approved を作るのは任意の poll のみ)。

### 1.2 倫理ガード
- 承認者と機微情報の扱いは 4.3 に従う。
- 承認の取り違え防止: 承認は draft 通知メッセージ(台帳 Slack_メッセージTS)のスレッドに限る。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 用語・状態遷移
- 既定と任意の承認記録の状態遷移は 1.1 を参照する。
- 承認シグナル(任意の poll 使用時) = ✅リアクション(white_check_mark/+1/ok/heavy_check_mark) または 返信本文が「OK/approve/承認/承諾/yes」のいずれかに完全一致(APPROVE_TEXTS。否定語が先行する場合は非承認)。
- finalize 対象 = ステータス=draft(既定)および後方互換の approved。poll(任意)対象 = ステータス=draft。

### 2.2 責務 (Single Responsibility)
- 担当: finalize(draft 行と後方互換の approved 行の PDF生成→Slack再共有→completed 化)。任意で poll(draft 行の承認検知→approved 化)。
- 非担当: 下書き生成(contract-draft-agent / run-contract-generate)、ひな形変更(template-sync-agent / run-template-sync)。

### 2.3 入力契約
| field | type | required | 説明 |
|---|---|---|---|
| --type | enum(individual/corporate/all) | no | 対象シート(argparse default=all。省略時は個人/法人両方) |
| --row | int | no | 特定台帳行のみ確定 |
| --dry-run | flag | no | 書き込まずに、確定する行・遷移の予定・承認値を表示する |
| --approval-sha256 | SHA-256 | 書き込むときは yes | プレビューが返した承認値。確認した内容と実行内容を結びつける。`--cleanup-completed` では PDF に保存された承認値を使うので指定しない |
| --recover-lock / --cleanup-completed / --confirm-slack-posted PDF_ID / --confirm-slack-not-posted PDF_ID | 復旧用 | no | 同時に指定できるのは一つ。使う場面は [SKILL.md の Gotchas](../SKILL.md#gotchas) に従う |
| 台帳行 | dict | yes | draft 行は Slack_メッセージTS を持つ |

### 2.4 出力契約
- poll 書込: ステータス=approved / 承認者 / 承認日時。
- finalize 書込: PDF_URL / ステータス=completed / 更新日時。
- 完了レポート: 行ごとの approved/waiting/completed と PDF リンク。
- PDF は同案件の個人/法人フォルダへ保存し、承認通知スレッドに URL を再共有する。
- 再実行は承認に対応する Drive ファイル ID を引き継ぐ。同じ Bot の PDF 返信があれば台帳を更新する。投稿結果を照合できない行は保留理由と PDF ID を利用者へ返し、元スレッドを確認した結果を SKILL.md の復旧手順に沿って扱う。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース
| id | path | when_to_read |
|---|---|---|
| engine | `../../../lib/engine.py` | poll と finalize の実装を確認するとき |
| slack_poll | `../../../lib/slack_poll.py` | 承認検知ロジック |
| skill | `../SKILL.md` | 明示指示の定義と正規の receipt flow を確認するとき |

### 3.2 外部ツール / API
- 解決済みの絶対パスを文字列として指定し、読み取り専用の `python3 "<FINALIZE_ABSOLUTE_PATH>" --type <t> [--row N] --dry-run` を単一コマンドで起動する。候補の種別、行番号、下書きリンク、文書版、`approval_sha256` を確認する。確定用 argv は `--type individual|corporate --row N --approval-sha256 DIGEST` でこの一行に限定し、receipt flow に渡す。
- Slack API: `reactions.get`(承認検知) / `conversations.replies`(承認検知と、確定時の共有済み PDF の照合) / `chat.postMessage`(PDF URL 再共有)。
- 台帳列: ステータス / Slack_メッセージTS / 承認者 / 承認日時 / PDF_URL / 更新日時。

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- 任意の poll では通知の `Slack_メッセージTS` が未記録の行を `no-ts`、承認が見つからない行を `waiting` として持ち越す。
- `--dry-run` で Drive/Sheets/Slack 副作用を抑止可能。

### 4.2 観測 / ロギング
- 完了レポート(日本語)に approved/waiting/completed 件数と PDF リンク。
- ゴールシーク周回は `eval-log/run-contract-finalize-*` に記録。

### 4.3 セキュリティ
- Slack Bot Token / SA鍵は Keychain のみ(`slack-bot-token.<keychain-prefix>` / `gdrive-service-account.<keychain-prefix>`)。平文出力禁止。
- 承認者 ID は記録できる。機微情報（乙住所・乙代表者・銀行口座）は Slack 本文やログに載せない。
- 確認前PDF流出なし: finalize は明示指示で実行した行(`draft`/`approved`)のみ対象。未実行行は `draft` 保持。

### 4.4 正負フィードバックループ
各周回末に `lib/feedback_loop.record_positive()` / `record_negative()` を呼び `eval-log/run-contract-finalize-feedback.jsonl` に追記。次周回開始時 `derive_next_directive("run-contract-finalize", round)` を merged_directive 先頭に prepend。

| 種別 | シグナル | 検出元 |
|---|---|---|
| positive | 任意の poll を使うときだけ、Slack ✅ 検知後に PDF 生成まで成功 | Slack 承認を記録した行の finalize 成功 |
| positive | export 1パス成功 | engine.py finalize phase 単発成功 |
| negative | ポーリングタイムアウト連続 | slack_poll.py timeout counter ≥ 2 |
| negative | PDF size 異常 | render.py size 検査 警告 |
| negative | approved→completed 二重書き込み | ledger.py 冪等キー衝突 |

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- メインコンテキストが利用者の明示指示を受け、[SKILL.md の正規の receipt flow](../SKILL.md#canonical-external-mutation-receipt-flow-mandatory)を使って実際の確定を行う。
- `contract-finalize-agent` の担当は、独立したコンテキストでの `--dry-run` と、候補の種別・行番号・下書きリンク・文書版・`approval_sha256` を親に返すところまで。対象が一行に決まっている場合はその行の `<MUTATION_ARGV_JSON>` も返す。

### 5.2 ゴール定義
- 目的: 明示指示で確定を求められた契約書を提出用PDFに確定し共有する。
- 背景: 内容確認とPDF確定は別ライフサイクル(確認に分〜日)。発火条件を明示指示という単一の人間行為に集約し、承認前PDF流出を防ぎつつデプロイ不要で駆動する。Slack承認は必須ゲートにしない(pull型)。
- 達成ゴール: 実行された draft 案件が PDF として該当フォルダに保存・Slack再共有され、台帳が completed になっている状態。

### 5.3 完了チェックリスト

- 確定対象の行を `--dry-run` で確認できる。Drive・Sheets の認証を切り分ける場合は `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/lib/config_auth.py" --check` を使う。
- 実行後、対象行の黄色除去 PDF が該当フォルダにあり、通知スレッドに URL が共有され、台帳に `completed` と `PDF_URL` が記録されている。
- 実行対象外の行は元の状態を保つ。Slack 本文とログは 4.3 の機微情報の扱いに従う。

## Layer 6: オーケストレーション層 (ゴールシーク制御)

### 6.1 上位 skill との接続
- 呼び出し元は 1.1 で定める利用者の明示指示。
- 前段: contract-draft-agent / run-contract-generate(draft)。台帳ステータス draft が入力。

### 6.2 ハンドオフ / 並列性

既定の確定は `draft` → `completed`。任意で Slack の承認記録を使う場合は、先に `--phase poll` による `draft` → `approved` の変更を別の操作としてメインコンテキストが receipt flow に渡す。この経路で次に確定するのは `approved` になった行だけ。確定の `--type` と `--row` にその行を指定する。

### 6.3 周回の引き継ぎ

エンジンは `--dry-run` を外した `finalize` と任意の `poll` の各フェーズの末尾で、既定の `eval-log/run-contract-finalize-intermediate.jsonl` に `{iteration, original_goal, current_goal_snapshot, delta_from_original, merged_directive_for_next, drift_signal}` を1行追記する。同じ `original_goal` を各行に使い、その SHA-256 を `eval-log/run-contract-finalize-progress.json` の `original_goal_hash` に保存する。次の周回を担当するエージェントは、直前の記録から `original_goal` と `merged_directive_for_next` を読む。

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/lib/check_intermediate.py" run-contract-finalize
```

この検査がハッシュの変化や必須キーの欠落を検知して終了コード 2 を返した場合は、次の周回を止める。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- 完了サマリ(Markdown)に completed 件数・PDF リンク・waiting 件数。

### 7.2 言語
- 本文: 日本語(列名・status・CLI・schema key は原文)。

## 出力指示 (LLM 実行時に読む箇所)

発火条件と外部変更の手順は [SKILL.md](../SKILL.md) に従う。3.2 の `--dry-run` で候補を確認し、利用者が指定した一行の種別、行番号、`approval_sha256`、スクリプトの絶対パスから確定用 `<MUTATION_ARGV_JSON>` を組む。実行時は文書版と共有先を照合し、確認した Google Docs から提出用 PDF を作る。

- `contract-finalize-agent` は確定対象、遷移予定、`<MUTATION_ARGV_JSON>` を親に返した時点で完了する。外部書き込みと guard の操作はメインコンテキストが担当する。
- メインコンテキストは SKILL.md の Pre-choice でプレビューを示す。読み取り専用の処理を任せた場合は、子から返った結果を使う。Post-choice の条件を満たした場合、確定用の引数を正規の receipt flow（`preview` → `hook-confirm` → `authorize` → `execute`）の `<MUTATION_ARGV_JSON>` としてだけ渡す。`execute` の結果を 5.3 で確認して、完了レポートを返す。
