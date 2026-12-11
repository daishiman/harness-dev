# ハーネスの初稿と 4 製品向けの配布物

1. 利用者の依頼から、プラグイン名、共通のスキル・プロンプト・手順、各製品で起動する部品を決める。明示された部品を初稿に含め、未確定の外部接続や権限は利用者に確認する。`<ルート>` はこのガイドを含む `<ルート>/skills/capability-build/` の元のプラグインルートとする。
2. 対象ワークスペースの絶対パスを得て、`plugins/<名前>/` を新規作成する。同名ディレクトリがあれば内容を上書きせず、その場所を利用者へ示す。名前は 64 文字以内の kebab-case とする。すべてのファイル操作に絶対パスを使う。
3. 同じディレクトリに `.claude-plugin/plugin.json` と `plugin-composition.yaml` を作る。manifest の必須項目は `name`、`version`、`description`。版の指定がなければ `0.1.0`。composition には同じ名前と版、`kind: plugin-composition`、説明、所有者、および `capabilities` に部品の `kind` とプラグインルート相対の `ref` を記録する。複数のスキルは `skills/<スキル名>/SKILL.md` に作り、実行スキルは `templates/run.md`、参照スキルは `templates/ref.md` を参照する。プロンプトや手順は読み込むスキルから相対参照し、共通資産として保存する。
4. 製品固有の部品を含める場合、共通の内容を参照する薄いホスト別実装を作る。Antigravity 用の上書きや追加は対象プラグインの `.antigravity-plugin/` に保存する。
   - Claude Code の `commands/<名前>.md` に対応する Antigravity の入口は `skills/<名前>/SKILL.md`。実行時のツール指示と入力の解釈を明示する。
   - `agents/*.md` の対応定義は `agents/<名前>.md`（または `agents/<名前>/agent.md`）。frontmatter に `name` と `description` を書き、`model` は `inherit`・`flash_lite`・`flash`・`pro`、`commandExecutionPolicy` は `off`・`auto`・`eager`・`sandbox` から選ぶ。Antigravity が使うツール名の配列を記述し、読み取り専用なら書き込みとシェルを許可しない。
   - `hooks.json` と `mcp_config.json` は Antigravity のネイティブ形式で記述する。フックは名前付きのグループの中にイベントを並べ、`PreToolUse`・`PostToolUse` だけを `matcher` と `hooks` の組で包む。handler は `type: command` だけで、共通の `scripts/` 等に置いたスクリプトを `hooks.json` からの相対パス（`./scripts/...`）で呼ぶ。MCP の各サーバーには `command` か `serverUrl` の一方だけを書き、同梱のサーバーは `${PLUGIN_ROOT}` で指す。接続資格情報は値を埋め込まず `${変数名}` で環境側から解決する。部品ごとの形式は Antigravity の公式仕様に従う。
   - `rules/` に置く文書（`AGENTS.md`・`GEMINI.md` 以外）には frontmatter の `trigger` を書く。無いと Antigravity は黙って読み捨てる。rule でない資料は `references/` に置く。
   - ルートの `workflows/` は Antigravity パッケージの `references/workflows/` に置かれる。利用者に呼び出させる場合は、配布先を参照するスキルを入口にする。
5. インストール済みの `harness-creator` を基点に、次を実行する。プレースホルダは実パスと名前に置き換える。環境に `agy` がある場合は同時にネイティブ厳格検証が行われる。絶対パスで見つかる場合は `--agy <絶対パス>` を両方に指定できる。

   ```sh
   python3 "<ルート>/scripts/sync-plugin-platforms.py" \
     --repo-root "<ワークスペース>" --plugin "<ワークスペース>/plugins/<名前>" --antigravity --apply
   python3 "<ルート>/scripts/sync-plugin-platforms.py" \
     --repo-root "<ワークスペース>" --plugin "<ワークスペース>/plugins/<名前>" --antigravity --check
   ```

6. 両方の終了コードと最終 JSON を読み、共通資産、Claude Code のマニフェスト（Grok もそのまま読む）、Codex のマニフェストと marketplace、`antigravity.path` を提示する。`native_validation.status=not-run` の場合はネイティブ検証が必要であることを明示する。導入の対象は `antigravity.path` の生成物とし、`plugins/<名前>/` を直接導入しない。配布物の場所と試し方を案内して初稿の引き渡しとし、インストールや公開には利用者の明示指示を得る。
