# 再開時と取込後の lineage gate

開始時の C24 receipt の `repo_root` を `DEV_GRAPH_ROOT`、`local_state_paths.graph` を `GRAPH_PATH` に設定する。[Runtime root contract](../SKILL.md#runtime-root-contract) で解決した `PLUGIN_ROOT` を使い、`python3 -B "$PLUGIN_ROOT/scripts/validate-source-lineage.py" --repo-root "$DEV_GRAPH_ROOT" --graph "$GRAPH_PATH"` を実行する。R0 の再開時は全ノードを対象にし、R3 の取込後は登録したノード ID ごとに `--node-id` を付ける。

検査対象は `origin_kind=system-spec-harness` のノード。repo 内の通常ファイルとして `source_path` が実在し、元ファイルの SHA-256 が `source_digest` と一致するかを読み取り専用で確かめる。JSON は `status`、`checked`、`checked_node_ids`、`violations[]` を返す。C02 の `build-graph-node.py add` も同じ検査を登録前に通し、解決できない lineage を `source_lineage_unverified` で拒否する。

- **exit 0** は通過。R0 では `checked=0` なら新規作成に進み、`checked>=1` なら取込済みノードを保持して再開する。R3 では取込後の検査結果を report の証跡に使う。
- **exit 1** は lineage 違反、**exit 2** は引数または入力のエラー。診断 JSON の `violations[]` の `node`・`code`・`detail`、または `error` を提示して停止する。取込元の付け替えや digest の書換えによる回避は禁止する。
- R0 で停止した場合、`artifact_delivery` は `artifact_created` に留まる。`minimum_guard_pass` を発火せず、`artifact_presented` や `user_choice_recorded` に進まず、semantic evaluator と独立エージェントの起動も止める。利用者が取込元を戻すか再取込を選んだ後に R0 からやり直す。
- R3 で停止した場合は取込 report を未完了として扱う。
