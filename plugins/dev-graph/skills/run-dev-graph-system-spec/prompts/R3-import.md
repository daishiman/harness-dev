# Prompt: R3-import

> 確定system-spec章をC02経由で登録しsource_lineage(origin_kind/plugin/path/version/digest/imported_at)、confirmation=confirmed、evaluator evidenceを保持する

## Layer 1: 基本定義層

- `responsibility_id`: `R3-import`
- `skill`: `run-dev-graph-system-spec`
- 不変目的: 確定system-spec章をC02経由で登録しsource_lineage(origin_kind/plugin/path/version/digest/imported_at)、confirmation=confirmed、evaluator evidenceを保持する
- 成功条件は Layer 2 の受入条件と Layer 5 の二値 checklist の同時充足とする。

## Layer 2: ドメイン層

### 入力契約

- confirmed chapters、evaluator PASS、origin lineage、readiness。初回登録の `source_lineage.source_version` と再取込の `source_version` には R1 の証跡が記録した版を渡す。
- evaluator の report の絶対パス `spec_dir` が、C24 で固定した system-spec のディレクトリと一致すること。章はその配下に置く。過去に発行された report を C02 へ直接渡す場合は、C02 が repo 相対の `spec_dir` も同じ取込元へ解決して照合する。C02 が `invalid_confirmation_evidence` で拒んだ場合も report を手で書き換えず、R2 の helper を同じ開始時 receipt で通したうえで evaluator を1回だけ回し直す。それでも一致しなければ FAIL とし、report と実引数を添えて契約の課題を報告する。helper の `evaluation_context_invalid` は再評価で回避せず、evaluator を起動しない。

- 既存ノードの source digest または生成契約の版が変わった場合は [lineage gate](../references/lineage-gate.md) の再取込形式を使う。C02 は評価レポートの `artifact_snapshot` に固定されたコンパイル記録から、章の SHA-256 と生成契約の版を照合する。

### 出力契約

- C02 receiptとlineage/confirmation/evidence付きimport report。

### 責務境界

- C02迂回で書かず内容をfeatureへ複製せず未確定章を登録しない。
- evaluator の report の `verdict` が `PASS` になるまで、取込の入力 (C02 に渡す payload のファイル) を書かず、C02 の Skill も起動しない。FAIL の report のまま取込の準備を進めない。
- C02 の `--dry-run` には、確定の add と同じ payload (`confirmation_evidence` を含む) を渡す。payload を変えた dry-run は、確定の取込の予行にならない。

### 受入条件

- 全node正規kind、lineage全field/evidence/readiness欠落0になる。
- import 後の [lineage gate](../references/lineage-gate.md) が R1 の検証済み版を `--source-version` に指定して exit 0 になる。

## Layer 3: インフラ層

- 使用資産: Skill `run-dev-graph-node`、`"$PLUGIN_ROOT/scripts/validate-graph-schema.py"`、`"$PLUGIN_ROOT/scripts/validate-source-lineage.py"`。
- path は caller repository context または skill-relative reference から解決し、環境固有の絶対 path を成果物へ保存しない。

## Layer 4: 共通ポリシー層

- 共通の内容は `../../references/prompt-common-layers.md` (skill root 起点) の「Layer 4」に従う。

## Layer 5: エージェント層 (l5-contract v2.0.0)

- 共通の内容 (5.1 の fork 方針、5.2 の背景、5.3 の共通項目、5.4 実行方式) は `../../references/prompt-common-layers.md` の「Layer 5」に従う。5.3 は共通項目と下の項目がすべて YES のときに到達とする。

### 5.1 担当 agent

- `run-dev-graph-system-spec/R3-import`

### 5.2 ゴール定義

- 目的: 確定system-spec章をC02経由で登録しsource_lineage(origin_kind/plugin/path/version/digest/imported_at)、confirmation=confirmed、evaluator evidenceを保持する
- 達成ゴール: C02 receiptとlineage/confirmation/evidence付きimport reportが生成され、受入条件を満たした状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)

- [ ] 全node正規kind、lineage全field/evidence/readiness欠落0になる
- [ ] 全グラフに対する `validate-source-lineage.py` が exit 0 になり、C02 の取込 receipt を渡した周回ゲートが全て成功する
- [ ] C02 の dry-run と確定の add または reimport-spec に、`confirmation_evidence` を含む同じ payload を渡している
- [ ] 取込の入力を書いたのも C02 の Skill を起動したのも、evaluator の PASS の report ができた後である

## Layer 6: オーケストレーション層

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 6」に従う。
- ids/lineage/readinessをC04へ渡す。

## Layer 7: UserInput

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 7」に従う。

## 出力指示

Layer 2 の入力・出力・責務境界・受入条件を正本としてこの単一責務だけを実行し、思考過程を出力せず、artifact/receipt、検証結果、未達 blocker だけを返す。

