# Prompt: R3-sync

> tracker_binding=githubだけをC12経由でIssue/Projects更新し、tracker_binding=beadsはC28でstatus・depends_on edge exact-setを突合する。Beads GitHub mirrorはbd github sync --push-onlyだけを使いC12 mutationを禁止する

## Layer 1: 基本定義層

- `responsibility_id`: `R3-sync`
- `skill`: `run-dev-graph-sync`
- 不変目的: tracker_binding=githubだけをC12経由でIssue/Projects更新し、tracker_binding=beadsはC28でstatus・depends_on edge exact-setを突合する。Beads GitHub mirrorはbd github sync --push-onlyだけを使いC12 mutationを禁止する
- 成功条件は Layer 2 の受入条件と Layer 5 の二値 checklist の同時充足とする。

## Layer 2: ドメイン層

### 入力契約

- 3-way plan、tracker_binding、C28 parity receipt、C12 adapter。

### 出力契約

- binding別imports/exports/linkages/parity/pending retryを持つsync report。

### 責務境界

- beadsはC28/push-only、githubはC12のみでauthorityを混在させない。

### 受入条件

- beads status/depends_on exact-set parity confirmed、github linkage記録、二回目changes=0かつ両GitHub計画のconverged=trueになる。完了判定の正本はSKILL.mdのProtocol 1に従う。

## Layer 3: インフラ層

- 使用資産: bd-bridge と gh-bridge。Issue と Projects field の export は各計画の `bridge_args` で gh-bridge (`issue-update`/`issue-close`/`project-item-edit`)、import は計画の `update_input` を run-dev-graph-node の `update` で反映する。C14 の `linkage_proposal` と各計画の `link_input` は `link-github` で記録する。Issue の import があれば反映して再計画し、再計画に残る `link_input` は export や未解決行があっても記録する。Projects field の `link_input` は export/import の無い周に記録する。beads は `bd-bridge.py --op create` の receipt の `feature_epic.id`・`parity[]` を run-dev-graph-node の `link-beads` で記録し、package member の文書は `register-package.py materialize` で揃え、2回目の create には記録した `bd_issue_id` を manifest に入れる。confirmations と conflicts (`unsupported-export` を含む) は外部へ書き込まず R6 へ渡す。最新の graph revision で Issue の計画を作り、Projects の計画の `--issue-plan` に渡す。`held` の import は Issue 側が片付くまで反映しない。
- path は caller repository context または skill-relative reference から解決し、環境固有の絶対 path を成果物へ保存しない。

## Layer 4: 共通ポリシー層

- 共通の内容は `../../references/prompt-common-layers.md` (skill root 起点) の「Layer 4」に従う。

## Layer 5: エージェント層 (l5-contract v2.0.0)

- 共通の内容 (5.1 の fork 方針、5.2 の背景、5.3 の共通項目、5.4 実行方式) は `../../references/prompt-common-layers.md` の「Layer 5」に従う。5.3 は共通項目と下の項目がすべて YES のときに到達とする。

### 5.1 担当 agent

- `run-dev-graph-sync/R3-sync`

### 5.2 ゴール定義

- 目的: tracker_binding=githubだけをC12経由でIssue/Projects更新し、tracker_binding=beadsはC28でstatus・depends_on edge exact-setを突合する。Beads GitHub mirrorはbd github sync --push-onlyだけを使いC12 mutationを禁止する
- 達成ゴール: binding別imports/exports/linkages/parity/pending retryを持つsync reportが生成され、受入条件を満たした状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)

- [ ] beads status/depends_on exact-set parity confirmed、github linkage記録、二回目changes=0かつ両GitHub計画のconverged=trueになる

## Layer 6: オーケストレーション層

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 6」に従う。
- 通常の Projects field 更新で一部失敗した場合は、成功・失敗・応答不明の操作を別々に記録する。現在の Issue と Projects の値を再取得し、現在の graph revision から新しい plan を生成して、残った操作だけを適用する。応答前に適用済みの変更は新しい plan では再発行されない。
- `--retry-from` は C14 の初期投影 receipt の再試行に使う。通常の既存項目の更新失敗からは上記の再観測と再計画で復帰する。

## Layer 7: UserInput

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 7」に従う。

## 出力指示

Layer 2 の入力・出力・責務境界・受入条件を正本としてこの単一責務だけを実行し、思考過程を出力せず、artifact/receipt、検証結果、未達 blocker だけを返す。
