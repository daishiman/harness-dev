# ハーネスを Claude Code・Codex・Antigravity・Grok に配布する

`/capability-build ... --antigravity`、`/plugin-compose <名前> --antigravity`、`/run-skill-create ... --antigravity` は、構築したプラグインを同じ配布同期へ渡す。既存のプラグインを配布する場合は `/run-codex-plugin-package <名前> --antigravity` を使う。harness-creator 自身の本体パッケージは `build-antigravity-plugin.py --plugin plugins/harness-creator`、初稿用の小型版は同じスクリプトの `--creator` で出力する。Grok は Claude Code 用の `.claude-plugin/` をそのまま読むので、Grok 専用の出力は作らない。

## 準備するファイル

名前・版・説明には対象プラグインの `.claude-plugin/plugin.json` を使う。ハーネスの構成は既存の `plugin-composition.yaml` に記録する。今回の stage の部品と必要なマニフェストを揃え、採番するフローでは採番後に配布する。単体スキルを 4 製品で配る場合も、対象スキルをプラグイン内の `skills/<名前>/SKILL.md` に置いて共通マニフェストを作る。`--plugin` の指定が無い新規スキルの場合は、利用者が指定した配布名で新しいプラグインに包む。名前の衝突は利用者と解決する。

ソースの `.antigravity-plugin/` には、実行形式が違う部品の Antigravity 版だけを置く。配布物は共通資産にこれを重ねた別ディレクトリとして生成され、マニフェストは配布物の `.antigravity-plugin/plugin.json` に書かれる。

`harness-creator` の `source-contracts.json` は、ネイティブ入口から参照する共有スキル本文と、ネイティブエージェントに付ける共有契約を指定する。長い本文は同じスキルディレクトリの `shared-skill-contract.md` に写す。ローカルの失敗観測に必要な依存プラグインの Python エンジンは同梱し、他ホストのインストール先に依存しない。

| 部品 | 配布するファイル |
| --- | --- |
| スキル本体 | 共通の `skills/`。ホスト固有の差分は `.antigravity-plugin/skills/<名前>/SKILL.md` に書く。本文は 24,000 バイト以内、`description` は 1,024 文字以内。 |
| コマンド | 各 `commands/<名前>.md` に対応する Antigravity 用スキルを `.antigravity-plugin/skills/<名前>/SKILL.md` に置く。共通の手順は `prompts/` や `references/` から参照できる。 |
| サブエージェント | 既存の `agents/<名前>.md`（または `agents/<名前>/agent.md`）と同じ位置に、Antigravity 形式を `.antigravity-plugin/agents/` の下に置く。frontmatter に `name` と `description` が要る。`model` は `inherit`・`flash_lite`・`flash`・`pro`、`commandExecutionPolicy` は `off`・`auto`・`eager`・`sandbox` から選ぶ。 |
| フック | `.antigravity-plugin/hooks.json` に名前付きのグループを書き、その中にイベントを並べる。`PreToolUse`・`PostToolUse` は `matcher` と `hooks` の組で handler を包み、`SessionStart`・`PreInvocation`・`PostInvocation`・`Stop` は handler を直接並べる。handler の `type` は `command` だけ。command は `hooks.json` からの相対パス（`./scripts/...`）で書く。`$CLAUDE_PLUGIN_ROOT` は設定されず、`${PLUGIN_ROOT}` も command の文字列へは置換されない。`$PLUGIN_DATA` は環境変数として読める。 |
| MCP | `.antigravity-plugin/mcp_config.json` の各サーバーに、`command`（stdio）か `serverUrl`（HTTP）のどちらか 1 つを書く。SSE、`httpUrl`、`sseUrl` は使えない。同梱のサーバーは `${PLUGIN_ROOT}` で指し、`env` に `PLUGIN_ROOT`・`PLUGIN_DATA` を書かない。`variables` は各サーバーの中に置き、`oauth.clientSecret` は値を書かず `${変数名}` で参照する。 |
| ルール | `rules/` の `AGENTS.md`・`GEMINI.md` 以外は、frontmatter の `trigger`（`always_on`・`model_decision`・`glob`・`manual`）が無いと黙って読み捨てられる。`model_decision` には `description`、`glob` にはカンマ区切りの文字列で `globs` を書く。共通の `rules/` も同じ扱いになるため、rule でない資料は `references/` に置く。 |
| 補助資料・手順 | 共通の `prompts/`、`references/`、`scripts/` 等を同梱する。ルートの `workflows/` と元のコマンド定義は `references/workflows/`、`references/source-commands/` に配置する。Antigravity から呼び出す入口はスキルやエージェントに設け、配布後のパスを参照する。 |

生成はこの表に反する定義を見つけると、配布物を書かずに止まる。マニフェストには `$schema` と、Claude Code のマニフェストにある `author`（`name`・`email`・https の `url` だけ）、https の `homepage`・`repository`、SPDX 式の `license`、文字列配列の `keywords` を写す。

Antigravity の構成形式や各項目は公式仕様を参照する。[Google Antigravity のプラグイン仕様](https://antigravity.google/docs/build-plugins/)

## 生成と確認

選択されたプラグインを、下記の CLI で一度同期し、同じ入力で再検査する。`<harness-creator のルート>` はインストール先またはソースのプラグインルートを指定する。`run-skill-create` では Gate 2 の承認と適用対象のパッケージ検査が済んでから同期する。

```sh
python3 "<harness-creator のルート>/scripts/sync-plugin-platforms.py" \
  --repo-root "<対象リポジトリ>" --plugin "<対象プラグインの絶対パス>" --antigravity --apply
python3 "<harness-creator のルート>/scripts/sync-plugin-platforms.py" \
  --repo-root "<対象リポジトリ>" --plugin "<対象プラグインの絶対パス>" --antigravity --check
```

配布先は出力 JSON の `antigravity.path` に入る。同じ内容を再実行すると同じ出力先を使い、内容を更新すると新しい出力先になる。PATH に `agy` があれば `agy plugin validate --strict --json` でネイティブ厳格検証を行い、`findings` に `note` 以外（`error`・`warning`）が 1 件でもあれば配布を止める。PATH に無い場合は `--agy <agy の絶対パス>` を両方に追加できる。検証未実行は `native_validation.status=not-run` で返るため、厳格検証済みとして報告しない。release で Antigravity 出力を要求された場合は `pass` まで確かめる。

配布物と `agy plugin install <antigravity.path>` を案内する。ソースのプラグインディレクトリは Antigravity 用の部品を重ねる前の状態で、`portable_manifest=true` のものはルートに Codex 用の `plugin.json` も持つ。Antigravity はこのルートの `plugin.json` を自分のマニフェストとして読むため、導入の対象は必ず生成物の `antigravity.path` にする。依存プラグインがある場合は各依存も対象環境で使えるかを確認する。インストールと、フック・エージェント・MCP の実行確認は明示依頼された環境で行う。

Claude Code の検査は `run-plugin-package-check`（`claude plugin validate`）、Codex の検査は `run-codex-plugin-package` が行う。Grok では `grok plugin validate <対象プラグインの絶対パス>` でマニフェストと部品を確かめ、`grok plugin install <対象プラグインの絶対パス> --trust` で入れる。フックと MCP は信頼したプラグインでしか動かない。Grok のプラグインのエージェントは frontmatter に `mcpServers` と `hooks` を書けず、`permissionMode: bypassPermissions` も使えないので、これらに頼る部品は Grok で動くか確かめる。リポジトリのルートの `.claude-plugin/marketplace.json` には harness-creator が載っていないため、リポジトリを `grok plugin marketplace add` で足しても harness-creator は入らない。プラグインのパスを直接指定する。試すときは `GROK_HOME=<空のディレクトリ>` で設定の置き場を分け、利用者の `~/.grok` を変えない。
