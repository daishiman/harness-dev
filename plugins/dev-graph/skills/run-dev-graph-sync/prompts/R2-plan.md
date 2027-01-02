# Prompt: R2-plan

> Issue と Projects の項目ごとの前回一致値を基準に同期計画を作る。Status はローカルから Projects に反映し、完了は PR のマージ証跡で判定する

## Layer 1: 基本定義層

- `responsibility_id`: `R2-plan`
- `skill`: `run-dev-graph-sync`
- 不変目的: Issue と Projects の項目ごとの前回一致値を基準に同期計画を作る。Status はローカルから Projects に反映し、完了は PR のマージ証跡で判定する
- 成功条件は Layer 2 の受入条件と Layer 5 の二値 checklist の同時充足とする。

## Layer 2: ドメイン層

### 入力契約

- local graph、remote snapshots、last-synced base、field value updatedAt。

### 出力契約

- local-only/remote-only/both/unchanged、manual conflict、retryを持つ3-way plan。

### 責務境界

- 書込まずremote Project Statusをcompletion authorityにせず削除/renameを落とさない。

### 受入条件

- 全差分が一分類を持ち双方変更write 0、片側変更の向きが明示される。

## Layer 3: インフラ層

- 使用資産: Readとgh-bridge dry-run。Issue は `diff-github-issues.py` が `issue_linkage.field_snapshot` に対する片側変更を exports/imports に、双方変更を confirmations に分類する。前回の状態がなければ updated_at で比較し、`REOPENED` が付いた closed task は例外として確認に回す。確認ではローカルの中止を表示し、明示的に remote を選んだときに active に戻す。同時刻は書込みを待つ。削除された Issue は status=tombstoned の import に、一時的な失敗は `missing_issues` の retry に残す。Projects field は `diff-github-project-fields.py` (read-only) が `field_snapshot` を base に exports/imports/conflicts/link_input を返し、`--issue-plan` と同じ graph_revision で Issue の計画に行が残る node への import は `held` に回す。option/iteration に無い値、done・tombstoned の reopen、マージ証跡が必要なノードの新たな `COMPLETED` close は conflict に残す。双方 closed の場合も、前回の理由が `COMPLETED` 以外か未記録なら、`COMPLETED` はマージ証跡を待つ。`DUPLICATE` は重複による閉鎖として記録し、タスクの完了根拠には使わない。
- path は caller repository context または skill-relative reference から解決し、環境固有の絶対 path を成果物へ保存しない。

## Layer 4: 共通ポリシー層

- 共通の内容は `../../references/prompt-common-layers.md` (skill root 起点) の「Layer 4」に従う。

- 同じローカルフィールドを複数 Projects が参照するとき、どこかの候補を取込む周回は対応する export を保留する。値を読めなかった双方向項目がある場合も対応するフィールドを保留し、別のノード・フィールドは処理できる。取込後は新しいローカル値で再計画する。

## Layer 5: エージェント層 (l5-contract v2.0.0)

- 共通の内容 (5.1 の fork 方針、5.2 の背景、5.3 の共通項目、5.4 実行方式) は `../../references/prompt-common-layers.md` の「Layer 5」に従う。5.3 は共通項目と下の項目がすべて YES のときに到達とする。

### 5.1 担当 agent

- `run-dev-graph-sync/R2-plan`

### 5.2 ゴール定義

- 目的: Issue と Projects の項目ごとの前回一致値を基準に同期計画を作る。Status はローカルから Projects に反映し、完了は PR のマージ証跡で判定する
- 達成ゴール: local-only/remote-only/both/unchanged、manual conflict、retryを持つ3-way planが生成され、受入条件を満たした状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)

- [ ] 全差分が一分類を持ち双方変更write 0、片側変更の向きが明示される

## Layer 6: オーケストレーション層

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 6」に従う。
- R3/R4/R5/R6 は担当操作を計画したときの graph revision と比較値を参照する。適用で graph revision が進んだら再計画し、その revision の Issue 計画を Projects の `--issue-plan` に渡す。

## Layer 7: UserInput

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 7」に従う。

## 出力指示

Layer 2 の入力・出力・責務境界・受入条件を正本としてこの単一責務だけを実行し、思考過程を出力せず、artifact/receipt、検証結果、未達 blocker だけを返す。

