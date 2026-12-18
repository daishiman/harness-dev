# ハーネスを Claude Code・Codex・Antigravity・Grok に配布する

[作成の入口](../skills/run-build-skill/SKILL.md) と `/plugin-compose <名前>` で作ったプラグインを配布するときに使う。既存のプラグインを配り直す場合は `/run-codex-plugin-package <名前>` を使う。全件を同期するときは `sync-plugin-platforms.py --all` を使い、Antigravity 向けの配布物も出すときは `--antigravity` を付ける。harness-creator の初稿用の小型版は `build-antigravity-plugin.py --creator` で出力する。Grok は Claude Code 用の `.claude-plugin/` をそのまま読む。

## 準備するファイル

名前・版・説明には対象プラグインの `.claude-plugin/plugin.json` を使う。ハーネスの構成は既存の `plugin-composition.yaml` に記録する。今回の stage の部品と必要なマニフェストを揃え、採番するフローでは採番後に配布する。単体スキルを 4 製品で配る場合も、対象スキルをプラグイン内の `skills/<名前>/SKILL.md` に置いて共通マニフェストを作る。`--plugin` の指定が無い新規スキルの場合は、利用者が指定した配布名で新しいプラグインに包む。名前の衝突は利用者と解決する。

ソースの `.antigravity-plugin/` には、実行形式が違う部品の Antigravity 版だけを置く。配布物は共通資産にこれを重ねた別ディレクトリとして生成され、マニフェストは配布物の `.antigravity-plugin/plugin.json` に書かれる。

配布元は共通の `run-build-skill` とエージェント定義を使う。Antigravity 固有の設定と、失敗観測に必要な依存の配備は `source-contracts.json` で宣言する。

| 部品 | 配布するファイル |
| --- | --- |
| スキル本体 | 共通の `skills/`。ホスト固有の差分は `.antigravity-plugin/skills/<名前>/SKILL.md` に書く。`description` は 1,024 文字以内。Antigravity は本文が 24,000 バイトを超える SKILL.md を読まないので、超えた本文は生成が `## ` 見出し (コードブロックの外) の位置で切り、後ろの節を同じディレクトリの `SKILL-continued.md` へ移して、SKILL.md の末尾に「続きを最後まで読む」案内と移した見出しの一覧を残す。ソースの SKILL.md は書き換えない。収まる切れ目が無いときは止まる。 |
| コマンド | `commands/<名前>.md` ごとに、生成が入口スキル `skills/<名前>/SKILL.md` を作り、同梱した元の定義 (`references/source-commands/`) へ案内する。`$ARGUMENTS`、`!` の埋め込みコマンド、Skill・Task の読み替えも入口に書く。手で書いた `.antigravity-plugin/skills/<名前>/SKILL.md` があればそちらを使う。同じ名前のスキルが既にあるときは、手で書いた入口が要る。 |
| サブエージェント | `agents/<名前>.md` ごとに、生成が Claude Code の定義から Antigravity 形式を写す。`model` は `inherit` にする。`tools` は Read・Write・Edit・MultiEdit・Bash を `read_file`・`write_file`・`edit_file`・`run_command` に置き換える。書く道具を持つ agent は親のフックを引き継ぎ (`inheritCustomizations: true`)、`run_command` を持つ agent は `commandExecutionPolicy: sandbox` にする。Antigravity に無い道具 (Glob・Grep・WebFetch・AskUserQuestion) の代わりと、`Bash(...)` の範囲は本文の前に指示として書く。手で書いた `.antigravity-plugin/agents/<名前>.md` があればそちらを使う。手で書くときは frontmatter に `name` と `description` が要り、`model` は `inherit`・`flash_lite`・`flash`・`pro`、`commandExecutionPolicy` は `off`・`auto`・`eager`・`sandbox` から選ぶ。 |
| フック | Claude Code の `hooks/hooks.json` を持つプラグインは、`.antigravity-plugin/hooks.json` が無いと止まる (イベントと道具の対応は製品ごとに違い、生成では決められないため)。名前付きのグループを書き、その中にイベントを並べる。`PreToolUse`・`PostToolUse` は `matcher` と `hooks` の組で handler を包み、`SessionStart`・`PreInvocation`・`PostInvocation`・`Stop` は handler を直接並べる。handler の `type` は `command` だけ。command は `hooks.json` からの相対パス（`./scripts/...`）で書く。`$CLAUDE_PLUGIN_ROOT` は設定されず、`${PLUGIN_ROOT}` も command の文字列へは置換されない。`$PLUGIN_DATA` は環境変数として読める。Claude Code 用の hook をそのまま使うときは、下の「hook の橋渡し」を command にする。 |
| MCP | `.antigravity-plugin/mcp_config.json` の各サーバーに、`command`（stdio）か `serverUrl`（HTTP）のどちらか 1 つを書く。SSE、`httpUrl`、`sseUrl` は使えない。同梱のサーバーは `${PLUGIN_ROOT}` で指し、`env` に `PLUGIN_ROOT`・`PLUGIN_DATA` を書かない。`variables` は各サーバーの中に置き、`oauth.clientSecret` は値を書かず `${変数名}` で参照する。 |
| ルール | `rules/` の `AGENTS.md`・`GEMINI.md` 以外は、frontmatter の `trigger`（`always_on`・`model_decision`・`glob`・`manual`）が無いと黙って読み捨てられる。`model_decision` には `description`、`glob` にはカンマ区切りの文字列で `globs` を書く。共通の `rules/` も同じ扱いになるため、rule でない資料は `references/` に置く。 |
| 補助資料・手順 | 共通の `prompts/`、`references/`、`scripts/`、`lib/` 等を同梱する。ルートの `workflows/` と元のコマンド定義は `references/workflows/`、`references/source-commands/` に配置する。Antigravity から呼び出す入口はスキルやエージェントに設け、配布後のパスを参照する。 |

配布物に入れるのは、ソースの git が管理しているか、管理外でも ignore されていないファイルだけで、`.gitignore` にある `node_modules/` や作業中の handoff は入らない (1 段目の配布物の範囲と同じ)。git の外のソースは、全ファイルを入れる。生成はこの表に反する定義を見つけると、配布物を書かずに止まる。マニフェストには `$schema` と、Claude Code のマニフェストにある `author`（`name`・`email`・https の `url` だけ）、https の `homepage`・`repository`、SPDX 式の `license`、文字列配列の `keywords` を写す。

Antigravity の構成形式や各項目は公式仕様を参照する。[Google Antigravity のプラグイン仕様](https://antigravity.google/docs/build-plugins/)

## hook の橋渡し

`hooks.json` の command に `python3 -B ./scripts/antigravity-hook-bridge.py <イベント> <hook のパス> [引数…]` と書くと、生成がこの script を配布物の `scripts/` に入れる。script は Antigravity の payload を Claude Code の形に直して、プラグインの中の hook を実行し、結果を Antigravity の出力に戻す。hook のパスはプラグインのルートからの相対で、ルートの外は拒否する。引数の `{project}` はワークスペース (cwd を含むいちばん深い `workspacePaths`) に置き換わる。hook には `CLAUDE_PLUGIN_ROOT`・`PLUGIN_ROOT`・`CLAUDE_PROJECT_DIR` を渡し、ワークスペースで実行する。

橋渡しは Python フックを `-I -B` で起動する。同梱モジュールを利用するときは、フック自身のファイルを起点に参照先を解決する。

| `<イベント>` | 書く場所 | 道具と結果の扱い |
| --- | --- | --- |
| `PreToolUse` | `PreToolUse` | `run_command`・`write_file`・`edit_file`・`read_file`・`invoke_subagent` を Bash・Write・Edit・Read・Task に直す (`invoke_subagent` は子ごとに 1 回)。exit 2、`permissionDecision: deny`、`decision: block` は `deny`、`ask` は `ask`、ほかの非 0 は `allow` と通知にする。橋渡しが失敗したときと入力が読めないときは `deny`。 |
| `PostToolUse` | `PostToolUse` | exit 2 の stderr・`additionalContext`・`systemMessage`・block の理由を通知として会話ごとに貯める。`tool_response` は `error` しか渡せない。 |
| `SessionStart`・`UserPromptSubmit` | `SessionStart`・`PreInvocation` | 出力の `additionalContext` を `injectSteps` で渡す。`UserPromptSubmit` は利用者の発話の最初の呼び出し (`invocationNum` が 0) だけで動く。 |
| `Stop` | `Stop` | exit 2 か `decision: block` なら `continue`。それ以外と、既に続けている最中 (`continuationActive`) は `stop`。 |
| `notices` (hook のパスは無し) | `PreInvocation` | 貯めた通知を次のモデル呼び出しの前に `injectSteps` で渡して消す。`PostToolUse` の通知は、これを並べないと届かない。 |

Antigravity に対応する道具やイベントが無いもの (WebFetch・Skill の matcher、`SubagentStop`・`SessionEnd`・`TaskCompleted`) は写せない。その hook が守っていた条件は、各プラグインの CHANGELOG に Antigravity では効かないと書く。harness-creator 自身の hook は、警告を `ask` にする・失敗の観測・待機中の集計という固有の扱いがあるので、`manage-antigravity-hooks.py` が受け持つ。

## 生成と確認

選択されたプラグインを下記の 2 段で同期し、各段を同じ入力で再検査する。`<harness-creator のルート>` はインストール先またはソースのプラグインルートを指定する。公開先の目録や既存の配布設定を変える場合は、適用範囲を利用者に確認し、パッケージ検査後に同期する。どちらの段も Python だけで動き、どの製品の CLI も要らない。

```sh
# 1. Claude Code・Codex・Grok 向け (共通マニフェストとマーケットプレイス)
python3 "<harness-creator のルート>/scripts/sync-plugin-platforms.py" \
  --repo-root "<対象リポジトリ>" --plugin "<対象プラグインの絶対パス>" --apply
python3 "<harness-creator のルート>/scripts/sync-plugin-platforms.py" \
  --repo-root "<対象リポジトリ>" --plugin "<対象プラグインの絶対パス>" --check
# 2. Antigravity 向けの配布物を足す
python3 "<harness-creator のルート>/scripts/sync-plugin-platforms.py" \
  --repo-root "<対象リポジトリ>" --plugin "<対象プラグインの絶対パス>" --antigravity --apply
python3 "<harness-creator のルート>/scripts/sync-plugin-platforms.py" \
  --repo-root "<対象リポジトリ>" --plugin "<対象プラグインの絶対パス>" --antigravity --check
```

1 段目が exit 0 でなければ止める。定義や部品が欠けて 2 段目が exit 3 になったら、不足を Antigravity の `blocked` として報告する。1 段目の出力は利用できる。リリースの `--check` は 1 段目を見る。2 段目の出力先 `.build/` は git 管理外の生成物である。共有設定を変えた場合は、後述の「全プラグインの検査」を行う。

配布先は出力 JSON の `antigravity.path` に入る。同じ内容を再実行すると同じ出力先を使い、内容を更新すると新しい出力先になる。PATH に `agy` があれば `agy plugin validate --strict --json` でネイティブ厳格検証を行い、`findings` に `note` 以外（`error`・`warning`）が 1 件でもあれば配布を止める。PATH に無い場合は `--agy <agy の絶対パス>` を両方に追加できる。検証未実行は `native_validation.status=not-run` で返るため、厳格検証済みとして報告しない。release でも `pass` まで確かめられなかった Antigravity 向けを完了とは書かない。

ローカル clone への導入は `install-local-plugins.py --platform antigravity` に `--plugin <名前>`、`--all`、`--bundle <名前>` のいずれかを付ける。依存順に生成した `.antigravity-plugin/plugin.json` を持つ配布物を厳格検証し、導入先 `<--antigravity-home または ~>/.gemini/config/plugins` の名前・版・digest を照合する。隔離導入には製品に対応する `--claude-config-dir`、`--codex-home`、`--grok-home`、`--antigravity-home` を使う。Antigravity は専用の環境変数がないため、観測した挙動に基づき agy を呼ぶときだけ `HOME` を変更する。同じ引数に `--check` を付けると、プラグインやリポジトリを書き換えずに照合する。インストールとフック・エージェント・MCP の実行確認は明示依頼された環境で行い、有効化と信頼は利用者が判断する。

各製品のネイティブ検証は、その製品の CLI が PATH にあるときだけ行い、無い製品は未検証として報告する。Claude Code の検査は `run-plugin-package-check`（`claude plugin validate`）、Codex の検査は `run-codex-plugin-package` が行う。Grok では `grok plugin validate <対象プラグインの絶対パス>` でマニフェストと部品を確かめ、`grok plugin install <対象プラグインの絶対パス> --trust` で入れる。フックと MCP は信頼したプラグインでしか動かない。プラグインのエージェントの frontmatter に書いた `hooks`・`mcpServers`・`permissionMode` は Claude Code が読み捨て、Grok は受け付けないので、1 段目が止める (hooks は `hooks/hooks.json`、MCP は `.mcp.json` に置く)。Grok の install はプラグインを copy して symlink を落とし、Antigravity の変換は symlink を拒むので、プラグインの中を指す symlink も 1 段目が止める。リポジトリのルートの `.claude-plugin/marketplace.json` には harness-creator が載っていないため、リポジトリを `grok plugin marketplace add` で足しても harness-creator は入らない。プラグインのパスを直接指定する。試すときは `GROK_HOME=<空のディレクトリ>` で設定の置き場を分け、利用者の `~/.grok` を変えない。

### 全プラグインの検査

リポジトリの全件に対して `sync-plugin-platforms.py --repo-root . --all --check`、同じコマンドの `--all --antigravity --apply` と `--all --antigravity --check` を順に実行する。対象を絞った配布の照合にも同じ二段の手順を使う。

契約に影響する変更では `audit-capability-parity.py --repo-root . --all` と、`plugins/*/plugin-composition.yaml` の各ファイルに対する `lint-plugin-composition.py` も実行する。CI もこれらを全プラグインに適用する。
