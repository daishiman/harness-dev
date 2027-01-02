# エージェントへ渡すルートの契約

この表が、プラグイン内で3つのルートを決める正本。親スキルは解決した値を各 Task の入力へ渡し、自分で eval-log のパスを作るときも同じ `project_root` を起点にする。サブエージェントは cwd や未設定の環境変数から推測しない。

| 入力 | 出所 | 検証・用途 |
|---|---|---|
| `plugin_root` | 親スキルの SKILL.md にある「実行時のルートの決め方」で決まるプラグインのルート。親は `python3 "<SKILL.md のディレクトリ>/../../scripts/extract-plugin-root.py" ubm-goal-setting` を1回走らせ、出力された絶対パスを使う（このスクリプトは自身の配置から同節のルートを最初の候補にし、定義ファイルの `name` が一致すればそのパスを返す） | 必須。script が `.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のどれかの `plugin.json` の `name` を確かめ、見つからなければ終了コード 1 で止まる。得た値を `PLUGIN_ROOT` に設定する |
| `project_root` | 親が最初に `${CLAUDE_PROJECT_DIR:-$PWD}` を1回解決した絶対パス（`CLAUDE_PROJECT_DIR` は hook にだけ渡す製品と設定しない製品があり、skill のシェルでは空のことがある） | eval-log を読み書きするときに必須。絶対パスを確かめ `PROJECT_ROOT` に設定する。plugin_root と混同しない |
| `vault_root` | 親が `UBM_VAULT_ROOT` を絶対パスとして検証した結果 | vault を読む/書く Task で必須。未接続なら親がその Task を実行せず、知識だけの対話へ縮退する。空文字から `/05_Project` 等を作らない |

値が不在・相対パス・宣言した対象範囲と不一致なら、外部の Read/Write/Bash の前に停止する。本文の `$PLUGIN_ROOT`・`$PROJECT_ROOT`・`$UBM_VAULT_ROOT` はこの検証済みの値を表す。Read/Write/Glob の引数には親または Task が展開した絶対パスを使い、シェル変数の文字列を直接渡さない。Bash を呼ぶたびにそのシェルへ検証済みの値を設定する。

移行中に `CLAUDE_PLUGIN_ROOT` を使う呼び出し元があれば、親が `PLUGIN_ROOT` と同じ値を渡す。エージェントは旧変数への依存を持たず `PLUGIN_ROOT` を使う。シンボリックリンク経由の書き込みは各書き手の対象範囲検証で停止する。
