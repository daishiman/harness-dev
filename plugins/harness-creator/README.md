# Harness Creator

Claude Code・Codex・Antigravity・Grok で、指示と実行基盤を監査し、実測に基づいて改善し、ハーネスを作成するプラグイン。スキル、エージェント、フック、コマンド、MCP、プラグイン、プロンプト、ワークフローを扱う。

[run-build-skill の起動方法](skills/run-build-skill/SKILL.md#製品から呼び出す) から、監査・改善・作成を選ぶ。判断基準は [ハーネス較正の正本](references/harness-calibration-canon.md)。

## ローカル導入と配布

対象製品の CLI と Python 3.10 以上を使う。クローンからの同一製品への導入と照合の例を、[配布手順](references/antigravity-packaging.md) に置いている。製品ごとのフックの配達経路は [ローカル配布と有効化の手順](references/native-surface-operations.md) に従う。プラグインやフックの有効化と信頼は、利用者が対象を確認して決める。

配布を頼まれた場合は、共通資産から製品別のマニフェストとパッケージを作る。認証付き MCP へ載せる場合は [MCP の配布規約](skills/ref-pkg-contract/SKILL.md#mcp-の経路mcp_distribution) を参照する。

Claude Code の目録での識別子は `harness-creator@skills`、Codex は `harness-creator@harness-dev`。クローンなしでの Codex 導入は [install-codex-plugin.py](scripts/install-codex-plugin.py) （引数は `--source daishiman/harness-dev --plugin harness-creator`）を参照する。

## harness-creator の開発と配布

構築・配布・評価基準の改訂・改善要望の受け渡しは [開発と配布の手順一覧](references/pipeline-command-reference.md) を参照する。

公開への反映は [変更履歴](CHANGELOG.md) と、対象リポジトリの承認記録で追跡する。
