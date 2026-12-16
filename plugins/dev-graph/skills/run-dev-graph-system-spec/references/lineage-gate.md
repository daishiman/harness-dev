# 取込時の出典検証と再取込

開始時の C24 receipt の `repo_root` を `DEV_GRAPH_ROOT`、`local_state_paths.graph` を `GRAPH_PATH` に設定する。[Runtime root contract](../SKILL.md#runtime-root-contract) で解決した `PLUGIN_ROOT` を使う。

`python3 -B "$PLUGIN_ROOT/scripts/validate-source-lineage.py" --repo-root "$DEV_GRAPH_ROOT" --graph "$GRAPH_PATH"` を R0 と R3 で実行する。両方でグラフ全体を検査する。system-spec-harness 由来のノードは repo 内の通常ファイルと SHA-256 が一致する必要がある。

- exit 0 で `checked` が 1 以上なら取込済みノードを確認して再開する。`checked` が 0 の場合は、`--resume` があれば preflight の結果を返し、指定がなければ新規に進む。
- exit 1 で違反が `lineage_digest_mismatch` だけなら、同じ取込元を新しい内容で再評価する候補を提示する。選択前はグラフを変更しない。
- その他の違反または exit 2 では、診断を提示して停止する。取込元の復元が必要な場合は元のパスを報告する。

## 改訂した章を再取込する

1. 利用者が再取込を選んだら R1 と R2 を通し、現在の仕様の完全性を独立した文脈で評価する。評価結果の `artifact_snapshot` に含まれるファイルすべてを固定する。
2. C02 の `build-graph-node.py reimport-spec` を dry-run で呼ぶ。入力は `reimports` 配列。各行に `graph_node_id`、既存ノードの `expected_source_digest`、R1 で検証した生成元の `source_version`、今回の評価と照合値を持つ `confirmation_evidence`、必要な本文差分を `set_sections` として渡す。違反のあるノードをすべて同じバッチに含める。
3. プレビューで示した `graph_revision_before` を `expected_graph_revision` に指定し、C02 の通常の書込経路で適用する。同じ ID、配置パス、依存関係を保ち、評価・出典・本文をひとつの transaction で更新する。C02 の receipt に新旧の出典と新しい評価を記録する。
4. R3 でグラフ全体の出典検証をやり直し、exit 0 のときに取込を完了とする。
