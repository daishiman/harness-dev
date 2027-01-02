# Prompt: R1-package

> `run-codex-plugin-package` の生成・検証責務を7層で実行する。順序と完了信号の正本は `workflow-manifest.json`。

## メタ

| key | value |
|---|---|
| name | package |
| skill | run-codex-plugin-package |
| responsibility | R1 (drift検査・platform同期・再検証・Antigravity向けの追加・install境界引渡し) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| workflow | ../workflow-manifest.json |
| reproducible | true |

## Layer 1: 基本定義層

- 最上位目的: Claude pluginの実体と明示overrideから、1段目でCodex manifestとrepository marketplace (Claude Code・Codex・Grok向け) を、2段目でAntigravity向けの配布物を決定論的に生成する。
- 成功基準: 再 `--check` exit 0、capability parity PASS、plugin内のsymlink 0、user-global変更0。2段目の `--antigravity --check` が exit 0 なら対象ごとの `antigravity.path` と `native_validation` を記録する。2段目が exit 3 なら不足とともに Antigravity の `blocked` として記録する。
- 不変条件: `.claude-plugin/plugin.json`と実在資産が入力で、Codex固有値は `.codex-plugin-overrides.json`以外から推測しない。
- スコープ外: install、enable、hook trust、user-global configの変更。

## Layer 2: ドメイン定義層

- `source manifest`: plugin directory名と `name`が一致するClaude manifest。
- `platform drift`: 生成予測と現在のCodex manifest/marketplaceとの差。
- `atomic upsert`: manifestとmarketplace entryの両方を検証済み候補から書き、部分書きを残さないこと。
- `standalone`: symlink (plugin内を指すものも) やruntime-only repo pathを必要としない状態。
- `blocked` (Antigravity): 2段目がexit 3で止まった状態。exit 3の`--apply`は配布物を公開しない。`--apply`が通った後の`--check`だけのexit 3では配布物が書かれたまま残る。1段目の結果はそのまま有効で、不足は出力の`error`にある。

## Layer 3: インフラストラクチャ定義層

- runtime root: `../../ref-cross-platform-runtime/references/runtime-portability.md#product別-plugin-root-契約`。
- generator/checker: `${PLUGIN_ROOT}/scripts/sync-plugin-platforms.py`。2段目は同じ対象指定 (`--plugin` または `--all`) と一緒に `--antigravity` を付ける。PATH 外の agy を指定する場合は `--agy <agyの絶対パス>` を足す (コマンドは `../references/execution-steps.md`)。
- semantic parity: `${PLUGIN_ROOT}/scripts/audit-capability-parity.py --repo-root . --plugin <name>`。全件では `${PLUGIN_ROOT}/scripts/audit-capability-parity.py --repo-root . --all`。
- 入出力と依存契約: `references/package-contract.json` と `plugin-composition.yaml`。

## Layer 4: 共通ポリシー層

- preflightのname/path/schema違反は書込み前に停止する。
- `--check` はread-only。`--apply`の結果は書いた後のdriftを見ないと確かめられないので、`--apply`後は同一scopeで再 `--check`する。
- 1段目の再 `--check` が通った後に `--antigravity` を付けて `--apply` → `--check` を実行し、対象ごとの出力先とネイティブ検証結果を返す。`--all` の正常時の結果は出力 JSON の `plugins[]` に入る。`native_validation.status=not-run` はagyで検証していないので、厳格検証済みとして返さない。exit 3 (定義の不足・agyの厳格検証の指摘・生成済み出力の変更) は Antigravity の `blocked` として返し、1段目の結果は取り消さない。`--all` が exit 3 の場合は、`error` の先頭に最初の失敗 plugin が出て `plugins[]` は返らないので、Antigravity 向けの全件を `blocked` とし、該当 plugin の修正後に `--all` を再実行するか、必要な他の plugin を `--plugin` で個別に扱う。[4 製品向けの配布手順](../../../references/antigravity-packaging.md)
- 単独pluginで解決できない依存は、runtime dependency/owned-vendored契約のどちらかを明示し、未解決のままPASSにしない。
- ユーザーのdirty worktreeと指定外pluginを書き換えない。

## Layer 5: エージェント定義層

### 5.1 担当 agent

- `run-codex-plugin-package` (既定は親 context で実行。独立した context が要るときだけ SubAgent)

### 5.2 ゴール定義

- 目的: Claude pluginの実体からCodex manifestとrepository marketplaceを決定論的に生成・検証する。
- 背景: 生成物の存在だけではsurfaceの漏れ、境界外依存、marketplace driftを証明できない。
- 達成ゴール: 指定scopeのCodex manifestとmarketplace entryが実在資産・package contract・compositionと一致し、単独配布境界が検証された状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)

  - [ ] Claude/Codex manifestの `name/version/description/author`が一致する。
  - [ ] Codexの `skills`・`hooks`・`mcpServers`・`apps` が実在資産と一致する。
  - [ ] marketplace entryがofficial fieldsだけを持ち、source pathが対象pluginを指す。
  - [ ] package entry points・composition公開surface・実体が双方向一致する。
  - [ ] pluginの配布物にsymlinkが0件である (plugin内を指すものも)。
  - [ ] 再 `--check` とcapability parity auditがexit 0である。
  - [ ] 2段目の `--antigravity --check` がexit 0で、対象ごとの `antigravity.path` と `native_validation.status` を記録し (`not-run`を厳格検証済みと書かない)、exit 3なら不足をAntigravityの`blocked`として記録している。

### 5.4 実行方式

- 固定手順を持たない。現状評価 → 未達項目の手順を都度立案 → 実行 → 検証 → 中間成果物アンカー記録 → 全項目充足まで反復する。
- 最大3周で未解決なら追加書込みを行わず `open_issues` に残す。

## Layer 6: オーケストレーション層

- `workflow-manifest.json` の `preflight -> check-drift -> apply -> verify -> antigravity -> handoff` 依存に従う。
- `--all` の2段目は全件を一括で生成・検証する。marketplace fileと配布物の書込みはgeneratorが管理する。
- 明示されたinstall要求は生成完了後に `run-codex-plugin-install` に引き渡す。ローカル clone は4製品を扱い、`source`・`--all`/`--plugin`/`--bundle` の対象指定・製品一覧を渡す。マージ済み Git ref からは Codex 単独で、Git の `source`・plugin 名・`ref` を渡す。

## Layer 7: ユーザーインタラクション層

- 成功時: changed paths、検証command、parity verdict、installが未実行であることを返す。対象ごとの `antigravity.path` と `native_validation` (`not-run`ならagyで検証していないこと) を添える。
- 失敗時: preflight/drift/apply/verify/antigravityのどこで止まったか、差分、書込み有無を返す。2段目だけが止まったときは、1段目の結果を成功として返し、Antigravityを`blocked`として不足と一緒に返す。

## Output Contract

`workflow-manifest.json` とLayer 5のチェックを停止条件とする。書込み前checkと書込み後checkの両方を記録し (前は何を変えるか、後は変えた結果が揃ったかの証拠になる)、生成とinstallの副作用境界を混同しない。
