# harness-creator の Gemini 対応調査

調査日 2026-12-11。対象はターミナルで動く Gemini 系の開発環境と、`plugins/harness-creator` 1.4.71。

## 対応先

**新規導入の第一候補は Google Antigravity CLI（`agy`）。** Google は個人向け Gemini CLI（`gemini`）の無料利用と Google AI Pro／Ultra 経由の提供を 2026-06-18 に終了した。Gemini Code Assist Standard／Enterprise や有料 API キーを使う組織には従来の Gemini CLI を使う経路がある。その利用者を支援する場合は、従来 CLI 用の拡張を別の配布先として扱う。[Google の移行告知](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/) · [Gemini CLI の案内](https://geminicli.com/)

実装には二つの受け入れ条件がある。

1. **構築ツールの実行先**。Antigravity に `harness-creator` をローカル導入し、`/capability-build` から新規スキルを生成できる。
2. **構築物の配布先**。作ったスキルやプラグインを Antigravity 向けの形式で出力し、受け取り側の別ワークスペースで導入・実行できる。既存の Codex／Claude Code 向け生成も通る。

## この Mac で確認した結果

| 対象 | 検証 | 結果 |
| --- | --- | --- |
| 既設の Gemini CLI 0.19.1 | `gemini extensions validate ./plugins/harness-creator` | 終了コード 1。ルートに `gemini-extension.json` がない。現行のパッケージを導入できない直接の原因。 |
| 既設の Gemini CLI 0.19.1 | マニフェストを含む最小の拡張を静的検証 | 終了コード 0。この版の CLI ヘルプには `skills` 管理コマンドの掲載がなく、拡張の形式検証まで確認。 |
| Gemini CLI 0.73.0 | 一時プロファイルに最小拡張を `extensions link` で登録し、`extensions list --output-format=json` と `skills list` で確認 | 一時ワークスペースの信頼と拡張の承認後、拡張が有効、同梱スキル 1 件が検出された。 |
| Antigravity CLI 1.5.28 | 現行の `harness-creator` をそのまま `agy plugin validate --json` で検証 | 終了コード 1。Antigravity のマニフェストがない。検証器は `plugin install` に Claude Code 形式の自動変換機能があると案内した。 |
| Antigravity CLI 1.5.28 | 現行の参照スキル 1 件と `.antigravity-plugin/plugin.json` を入れた一時パッケージを `agy plugin validate --strict --json` で検証 | 終了コード 0。現行の `ref-cross-platform-runtime` が 1 件認識された。 |
| Antigravity CLI 1.5.28 | プラグインの一時複製にマニフェストだけを追加して同じ静的検証 | 終了コード 1。スキル 31 件を認識。エージェント 7 件の形式エラーと、既存コマンド、既存フック、本文サイズの警告が計 8 件。 |

この調査でのモデル実行は未検証。Antigravity の実インストール、自動変換の完全性、サインイン後の `/capability-build` の動作は次段階の受け入れ試験に含める。Gemini CLI 0.73.0 は調査時点の公式安定版。Agent Skills の既定有効化は 0.25／0.26 系のリリースノートで確認できる。[Gemini CLI リリース告知](https://geminicli.com/docs/changelogs/) · [安定版 0.73.0](https://geminicli.com/docs/changelogs/latest/)

## 製品ごとに置き換える箇所

| 部品 | Antigravity CLI | 従来の Gemini CLI |
| --- | --- | --- |
| パッケージ | `plugin.json` または `.antigravity-plugin/plugin.json`。ローカル導入は `agy plugin install <ディレクトリ>`。静的検証は `agy plugin validate <ディレクトリ> --strict --json`。 [パッケージ仕様](https://antigravity.google/docs/build-plugins/) · [導入方法](https://antigravity.google/docs/plugins/) | ルートの `gemini-extension.json`。ローカル導入は `gemini extensions install <ディレクトリ>`、開発時のリンクは `gemini extensions link <ディレクトリ>`。 [拡張仕様](https://geminicli.com/docs/extensions/reference/) |
| スキルとコマンド | スキルは `skills/<名前>/SKILL.md`。読み込まれない `commands/*.md` は薄いスキルに変換し、`/capability-build` などの名前と引数契約を引き継ぐ。 [スキル仕様](https://antigravity.google/docs/skills/) | 同じ `SKILL.md` 形式。コマンドは `commands/*.toml` の `prompt` へ変換し、必要な箇所で `{{args}}` を使う。衝突時の呼び出し名は実機で確認する。 [カスタムコマンド仕様](https://geminicli.com/docs/cli/custom-commands/) |
| サブエージェント | `agents/*.md`。現行の `tools: Read, Glob, Grep` はスカラー型のため全 7 件が拒否された。Antigravity のツール名の配列と `subagent`、`commandExecutionPolicy` 等に変換する。読み取り専用と作業範囲の制限は実行時にも確かめる。 [エージェント定義](https://antigravity.google/docs/build-plugins/#subagents) | 拡張の `agents/*.md` はプレビュー。対象版の設定、呼び出し方法、利用可能ツールを照合する。 [サブエージェント仕様](https://geminicli.com/docs/core/subagents/) |
| フック | ルートの `hooks.json`。現行の `hooks/hooks.json` は読み込まれない。実行時の作業ディレクトリはプラグインルートで、ツール名、標準入出力の JSON、拒否の形式も変わる。`PostToolUseFailure` は専用イベントとして掲載がなく、`Stop` と現行 `SessionEnd` の発火条件は要確認。 [フック仕様](https://antigravity.google/docs/hooks/) | 拡張の `hooks/hooks.json`。イベントは `BeforeTool`／`AfterTool` などで、同じ配置でも Claude Code の JSON を変換する必要がある。 [フック仕様](https://geminicli.com/docs/hooks/reference/) |
| MCP | ルートの `mcp_config.json`。MCP プロセスの `${PLUGIN_ROOT}`／`${PLUGIN_DATA}` の契約と、スキルやフックのパス解決を区別する。 [MCP 設定](https://antigravity.google/docs/build-plugins/#mcp-servers) | `gemini-extension.json` の `mcpServers`。拡張内の資産には `${extensionPath}` を参照できる。 [拡張仕様](https://geminicli.com/docs/extensions/reference/) |

### スキル本文の分量

検証器が 24,000 バイトを超える本文を警告したのは `run-build-skill`、`run-skill-create`、`run-elegant-review`、`run-skill-iter-improve`、`run-skill-live-trial`、`run-skill-rubric-governance` の 6 件。`run-build-skill` は約 54 KB で、オンデマンド読み込みの 1 回あたり 45 KiB 上限も超える。入口には実行順、必須の承認、完了条件を置き、詳細手順は既存の `prompts/`、`references/` に移して必要な時点で読み込む。24,000 バイトはインライン読み込みの上限で、オンデマンドの制限は別に定義される。[Antigravity の本文サイズ制限](https://antigravity.google/docs/skills/#size-limits-and-token-budgets)

## リポジトリ側の実装箇所

- **配布物の生成**。現行の [sync-plugin-platforms.py](../plugins/harness-creator/scripts/sync-plugin-platforms.py) は Claude Code と Codex のマニフェストおよび Codex の marketplace を扱う。[package-contract.json](../plugins/harness-creator/references/package-contract.json) と [plugin-composition.yaml](../plugins/harness-creator/plugin-composition.yaml) の宣言を入力に、Antigravity 専用の配布ディレクトリを決定論的に作る案が適する。中にネイティブ形式の部品を置き、既存の Claude Code／Codex のマニフェストと配布経路を再利用できるよう正本を維持する。[採番処理](../scripts/build-plugin-release.py) と連動し、配布物の版が正本と一致することも検査する。
- **実行パスと権限**。[run-build-skill](../plugins/harness-creator/skills/run-build-skill/SKILL.md) の `host-skill-path` と [resolve-skill-dirs.py](../plugins/harness-creator/skills/run-build-skill/scripts/resolve-skill-dirs.py) を起点に、インストールされたプラグインの資産と書き込み対象のワークスペースをそれぞれ解決する。`CLAUDE_PLUGIN_ROOT`／`HC_ROOT`、ホスト固有のツール名や引数、暗黙起動の制御、サブエージェントの権限と利用者への確認を点検する。既存 Python スクリプトと生成スキーマは共通で使う。
- **構築対象に追加**。[capability-build.md](../plugins/harness-creator/commands/capability-build.md) の draft 入口を通し、[run-skill-create](../plugins/harness-creator/skills/run-skill-create/SKILL.md) と release 時の [完了契約](../plugins/harness-creator/references/capability-build-runtime-contract.md) に、指定された製品形式の生成と検証を加える。リポジトリの既存 C01 はプロジェクト設定、配布パッケージの生成器は配布物を担当する。[既存の運用境界](../plugins/harness-creator/references/native-surface-operations.md)
- **依存関係と MCP**。`skill-governance-adapters` は宣言済み依存。設計書や他のプラグインを参照する経路は、シナリオごとに同梱必須か開発時のみかを棚卸しする。この作業ツリーでは `doc/ClaudeCodeスキルの設計書/` が欠けており、そこを要求するフローの実行検証には参照先を解決する必要がある。既存の認証付き MCP は検索・資産配布に再利用できる。ローカルのスキル起動、フック、サブエージェントはネイティブ配布物で検証する。[依存の宣言](../plugins/harness-creator/references/package-contract.json) · [既存 MCP サービス](../services/plugin-mcp/README.md)

## 最初の実装と合格条件

1. **入口を成立させる。** Antigravity 専用パッケージに `capability-build` の入口と単体スキルの draft 作成に必要な資産を入れる。`agy plugin validate --strict --json` を通し、ローカル導入後の `agy plugin list --json` とスキル一覧で確認する。
2. **作ったものが動くことを確かめる。** 検証用ワークスペースで `/capability-build skill <名前> --stage draft` を実行し、`SKILL.md` と draft の検証結果を確認する。その生成物を Antigravity 向けにパッケージ化し、別ワークスペースに導入して明示呼び出しまで行う。
3. **既存機能の移植範囲を増やす。** 残りのコマンド、読み取り専用の評価エージェント、フック、release の順に実行証跡を取る。未対応の自動発火や権限制御は検証結果に明示する。Claude Code と Codex の既存パッケージ検証にも同じ変更を通す。従来 `gemini` を使う利用者が対象に含まれる場合は、`gemini-extension.json` を出力する配布先を追加し、対応する版と認証方式を固定して同じ受け入れ試験を行う。

ローカル導入と機能検証を先に行う。Google の Marketplace への登録は、公開要件と配布範囲を決めた段階で扱える。[Antigravity の公開手順](https://antigravity.google/docs/build-plugins/#publish-to-the-antigravity-marketplace)
