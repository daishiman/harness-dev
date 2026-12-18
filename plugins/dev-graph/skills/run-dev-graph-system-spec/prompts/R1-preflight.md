# Prompt: R1-preflight

> system-spec-harness の版が composition の依存範囲にあり、必須の4つの入口を持つことを確認し、不一致/未導入ならfallbackせず診断付きfail-closedにする

## Layer 1: 基本定義層

- `responsibility_id`: `R1-preflight`
- `skill`: `run-dev-graph-system-spec`
- 不変目的: system-spec-harness の版が composition の依存範囲にあり、必須の4つの入口を持つことを確認し、不一致/未導入ならfallbackせず診断付きfail-closedにする
- 成功条件は Layer 2 の受入条件と Layer 5 の二値 checklist の同時充足とする。

## Layer 2: ドメイン層

### 入力契約

- 開始時に保存した C24 receipt の絶対パス `CONTEXT_RECEIPT` と dev-graph の plugin root。最初に [Runtime root contract](../SKILL.md#runtime-root-contract) の resolver で `SYSTEM_SPEC_ROOT` を解決する。resolver が成功した場合だけ依存先の manifest と entry points を読む。
- 版の範囲は dev-graph の composition の `external_dependencies.system-spec-harness.version` を正本にする。

### 出力契約

- 検証済み `SYSTEM_SPEC_ROOT`、`source_version`、`entry_points`、委譲先が書く仕様ディレクトリの検査結果。

### 責務境界

- 依存先が不在、版が範囲外、または必須の入口が不足する場合は、診断を示して停止する。fallback や複製による回避と外部 plugin の変更は禁止する。

### 受入条件

- manifest の `name` が `system-spec-harness` で、`version` が composition の範囲に入る。entry points は `$SYSTEM_SPEC_ROOT/references/package-contract.json#entry_points.skills` で確認し、`run-system-spec-elicit`、`run-system-spec-doc-fetch`、`run-system-spec-compile`、`assign-system-spec-completeness-evaluator` が実在する場合に通過とする。
- `python3 -I "$PLUGIN_ROOT/skills/run-dev-graph-system-spec/scripts/validate-goal-seek-round.py" source-info --context-receipt "$CONTEXT_RECEIPT" --system-spec-root "$SYSTEM_SPEC_ROOT"` の出力を生成契約と入口の証跡に使う。ここで読み取ったコンパイル契約の `source_version` を照合と取込に渡す。
- 既存グラフは [lineage gate](../references/lineage-gate.md) を `--source-version` 付きで再実行する。本文が同じでも生成元の版が変わったノードは `reimport_node_ids` に従って再評価・再取込を案内する。
- elicit の前に `python3 -B "$PLUGIN_ROOT/skills/run-dev-graph-system-spec/scripts/build-evaluation-context.py" --context-receipt "$CONTEXT_RECEIPT" --preflight` を実行する。委譲先が書く仕様ディレクトリと C24 が固定した取込元が一致し、exit 0 であることを確認する。

## Layer 3: インフラ層

- 使用資産: `"$PLUGIN_ROOT/scripts/extract-plugin-root.py"`、`scripts/build-evaluation-context.py`、manifest、package contract。
- path は caller repository context または skill-relative reference から解決し、環境固有の絶対 path を成果物へ保存しない。

## Layer 4: 共通ポリシー層

- 共通の内容は `../../references/prompt-common-layers.md` (skill root 起点) の「Layer 4」に従う。

## Layer 5: エージェント層 (l5-contract v2.0.0)

- 共通の内容 (5.1 の fork 方針、5.2 の背景、5.3 の共通項目、5.4 実行方式) は `../../references/prompt-common-layers.md` の「Layer 5」に従う。5.3 は共通項目と下の項目がすべて YES のときに到達とする。

### 5.1 担当 agent

- `run-dev-graph-system-spec/R1-preflight`

### 5.2 ゴール定義

- 目的: system-spec-harness の版が composition の依存範囲にあり、必須の4つの入口を持つことを確認し、不一致/未導入ならfallbackせず診断付きfail-closedにする
- 達成ゴール: version rangeとrequired 4 entry pointのavailability receiptが生成され、受入条件を満たした状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)

- [ ] version が composition の範囲に入り、かつ elicit/doc-fetch/compile/evaluator 実在になる
- [ ] C24 receipt に対する preflight が exit 0 になり、委譲先の書込先と取込元が一致している

## Layer 6: オーケストレーション層

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 6」に従う。
- PASSだけR2へ渡す。

## Layer 7: UserInput

- 共通の内容は `../../references/prompt-common-layers.md` の「Layer 7」に従う。

## 出力指示

Layer 2 の入力・出力・責務境界・受入条件を正本としてこの単一責務だけを実行し、思考過程を出力せず、artifact/receipt、検証結果、未達 blocker だけを返す。

