# 取込時の出典検証と再取込

開始時の C24 receipt の `repo_root` を `DEV_GRAPH_ROOT`、`local_state_paths.graph` を `GRAPH_PATH` に設定する。[Runtime root contract](../SKILL.md#runtime-root-contract) で解決した `PLUGIN_ROOT` を使う。

`python3 -B "$PLUGIN_ROOT/scripts/validate-source-lineage.py" --repo-root "$DEV_GRAPH_ROOT" --graph "$GRAPH_PATH"` を R0 で実行し、グラフ全体の取込元のパスと SHA-256 を検査する。生成元が確定したあとと R3 の取込後は、R1 の `source-info` が返した `source_version` を `SOURCE_VERSION` に設定し、同じコマンドに `--source-version "$SOURCE_VERSION"` を加える。運用中の各ノードを章の生成契約の版と比較する。この版はコンパイラ本体と、章へ載せる設計知識の割当・カード本文・表示順・上流指針を決める配布資産から計算する。計算方式の更新前に取り込んだ運用中のノードは、章本文が同じ場合も初回の照合で再取込候補になる。

- exit 0 で `checked` が 1 以上なら取込済みノードを確認して再開する。`checked` が 0 の場合は、`--resume` があれば preflight の結果を返し、指定がなければ新規に進む。
- exit 1 で `reimport_node_ids` が空でなければ、挙がったノードを再評価・再取込の候補として提示する。取込が必要になるのは、SHA-256 または生成元の版が変わったとき。選択前はグラフを変更しない。
- その他の違反または exit 2 では、診断を提示して停止する。取込元の復元が必要な場合は元のパスを報告する。

## 内容または生成元の版が変わった章を再取込する

1. 利用者が再取込を選んだら R1 と R2 を通す。compile が発行した `compile-provenance.json` と現在の仕様の完全性を独立した文脈で評価する。評価結果の `artifact_snapshot` に含まれるファイルすべてを固定する。
2. C02 の `build-graph-node.py reimport-spec` を dry-run で呼ぶ。入力は `reimports` 配列。各行に `graph_node_id`、既存ノードの `expected_source_digest`、R1 で検証した生成契約の `source_version`、評価の `confirmation_evidence`、必要な本文差分を `set_sections` として渡す。C02 は評価時のスナップショットで `compile-provenance.json` のハッシュを確かめ、そこに記録された生成契約の版と章のハッシュを照合する。違反のあるノードをすべて同じバッチに含める。
3. プレビューで示した `graph_revision_before` を `expected_graph_revision` に指定し、C02 の通常の書込経路で適用する。同じ ID、配置パス、依存関係を保ち、評価・出典・本文をひとつの transaction で更新する。C02 の receipt に新旧の出典と新しい評価を記録する。
4. R3 でグラフ全体の出典検証をやり直し、exit 0 のときに取込を完了とする。
