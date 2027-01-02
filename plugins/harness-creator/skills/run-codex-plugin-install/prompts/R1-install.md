# Prompt: R1-install

> `run-codex-plugin-install` のinstall責務を7層で実行する。順序と完了信号の正本は `workflow-manifest.json`。

## メタ

| key | value |
|---|---|
| name | install |
| skill | run-codex-plugin-install |
| responsibility | R1 (source確定・install・receipt検証・引渡し) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| workflow | ../workflow-manifest.json |
| reproducible | true |

## Layer 1: 基本定義層

- 最上位目的: 明示されたpluginとその`dependency_closure` (previewで承認した対象plugin集合) だけを目的のsourceからinstallし、runtime実体をreceiptで証明する。
- 成功基準: `status=installed`、`verified=true`、runtime path実在、plugin/version/source identity一致。
- 不変条件: 信頼はユーザーが決める。境界はSKILL.mdのPurpose & Output Contractを正とする (Claude Code・Codex・Antigravity の hook trust は `user-review-required` として引き継ぐ、Grokは信頼すると答えたときだけ`--trust-grok`)。
- スコープ外は、導入に伴う Antigravity 用配布物の準備を除く package 生成、ならびに承認した plugin と製品の範囲外への導入や無効化。

## Layer 2: ドメイン定義層

- `local source`: repository root。`--ref`との併用は拒否する。
- `Git source`: `owner/repo`等。merge済みbranch/tag/SHAの `ref`を受け付ける。
- `対象plugin集合`: 指定pluginと、各pluginの `references/package-contract.json` の `depends_on` を同じmarketplace/sourceの中でたどった `dependency_closure`。指定には 1 件・全件・bundle があり、bundle は `.claude-plugin/bundles.json` で展開する。previewとguardの `<TARGET_SCOPE>` に全名を出し、実行の後にreceiptの `install_order` と照合する。
- `入れる製品`: local clone routeで`--platform`に並べる`claude`・`codex`・`grok`・`antigravity` の一覧。ユーザーが挙げた製品 (挙げないときはPATHにあるCLI) とGrokへの信頼の答えからpreviewの前に決め (決め方の正本はSKILL.mdの「入力」)、installと`--check`に同じ一覧を渡し、receiptの`platforms`と照合する。
- `plugin_id`: CLI receiptが返す値。Claude Code・Codexは`<plugin>@<marketplace>`、Grok・Antigravity は `<plugin>` (`marketplace`は`null`)。入力名から推測しない。
- `verified`: CLI listとruntime pathの実測が一致した状態。exit 0だけで代用しない。

## Layer 3: インフラストラクチャ定義層

- runtime root: `../../ref-cross-platform-runtime/references/runtime-portability.md#product別-plugin-root-契約`。
- local clone route: `${PLUGIN_ROOT}/scripts/install-local-plugins.py (--all|--plugin <name>|--bundle <name>) --platform <入れる製品> [--agy <絶対パス>] [--trust-grok] --repo-root <source>` (製品と信頼条件は SKILL.md の「入力」参照)。`--repo-root`を省くとinstall cache内の既定rootを読みexit 3になる。
- 単一local/Git: `${PLUGIN_ROOT}/scripts/install-codex-plugin.py`。`--check`は無い。承認した対象plugin集合を名前ごとの`--approved-plugin`で渡し、helperが`plugin add`の前に照合する。Git sourceはrefをcommit SHAに固定し、marketplace登録だけの1段めとhelperの2段めにguardを分ける。helperはsnapshotの実際のcommitが固定したSHAと違うか、gitが答えられたcheckoutに未commitの変更があれば、`plugin add`を1件も出さずに止まる。gitが答えられないとき (`revision_evidence.git_dirty=null`) は止まらないので、Layer 5.3で見る。
- 検証: local clone routeはinstallと同じ対象・製品・`--agy`・隔離先の引数に`--repo-root <source> --check`を付けてrepository外cwdで実行する。単一local/Gitは`codex plugin list --json`とinstallerの永続receiptを照合する。
- routeごとのstatus・exit code・receipt field: `../references/install-routes.md`。

## Layer 4: 共通ポリシー層

- 非0、非JSON、identity不一致、runtime path不在はfail-closed。
- 同名複数activation (各pluginの`activation_collisions`に`enabled=true`の候補が2つ以上)、hook digest重複、version/source/runtime不一致はverifiedとしない。Claude Code の別 marketplace との競合は導入前に停止し、`conflicting_plugin_ids` を利用者に伝える。照合で同名の有効な候補が複数あれば、hook digest にかかわらず止める。
- 信頼はユーザーだけが決める。Claude Code・Codex・Antigravity のフックの信頼は利用者に引き継ぐ。Antigravity は `activation.trust=pending_user_gate` と有効化の保留を伝える。Grok には信頼すると答えたときに `--trust-grok` を渡す。
- secret、credential、user-global config全文をreceiptや応答に出力しない。

## Layer 5: エージェント定義層

### 5.1 担当 agent

- `run-codex-plugin-install` (既定は親 context で実行。独立した context が要るときだけ SubAgent)

### 5.2 ゴール定義

- 目的: 指定pluginとその`dependency_closure`だけを対象sourceからinstallし、実体をreceiptで証明する。
- 背景: CLI exit 0だけではruntime identityとtrust境界が証明できない。
- 達成ゴール: 指定pluginとその`dependency_closure`だけがinstalledかつverifiedと確認され、下流が判定可能なreceiptを得た状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)

  - [ ] source種別・plugin scopeが明示入力に一致し、Git sourceはreceiptの `resolved_revision` (snapshotの実際のcommit。引数を写した`ref`ではない) が固定したcommit SHAと同じで、receiptの `install_order` がpreviewで承認した対象plugin集合と同じである。local clone routeはreceiptの `platforms` の製品がpreviewで承認した `--platform` と同じである。
  - [ ] 単一local/Git routeはreceiptのtop-levelに `status/plugin_id/verified/enabled/runtime_path` がある。local clone routeは `status` と `verified` をtop-levelで、`plugin_id`・`verified=true`・`runtime_path` は `plugins[]` の各要素で確認する。Antigravity以外は `enabled=true` の実測、Antigravityは `activation.enabled=pending_user_gate` を確認する。
  - [ ] `status=installed` かつ `verified=true` を CLI の実測で確かめた。Antigravity は名前・版・digest の一致と `native_validation.status=pass` を確認する。
  - [ ] 同名多重activationが無い: receiptの各plugin (単一local/Gitは`artifacts[]`、local clone routeは`plugins[]`) の`activation_collisions`に、`enabled=true`の候補が2つ以上無い。
  - [ ] Git sourceは`revision_evidence.rechecked_after_plugin_add=true`で、`revision_evidence.git_head`があれば`git_dirty=false`である (`git_dirty=null`は成功にしない)。
  - [ ] plugin名・version・source・runtime identityが一致する。
  - [ ] runtime pathがabsoluteかつ実在し、選択routeの検証が通る。local clone routeはinstallと同じ対象・製品・`--agy`・隔離先の引数に`--repo-root <source> --check`を付けてrepository外cwdで実行しexit 0・`status=verified`、単一local/Gitは`codex plugin list --json`が対象pluginのinstalled/enabledを示す。
  - [ ] Claude Code・Codex・Antigravity のフックの信頼が `user-review-required` として残り、Grokへ入れたときは`--trust-grok`がユーザーの信頼すると答えた返事に基づく。

### 5.4 実行方式

- 固定手順を持たない。現状評価 → 未達項目の手順を都度立案 → 実行 → 検証 → 中間成果物アンカー記録 → 全項目充足まで反復する。
- 最大3周で未達なら `open_issues` に残し、successへ変換しない。

## Layer 6: オーケストレーション層

- `workflow-manifest.json` の `preflight -> register-marketplace -> install -> verify -> handoff` 依存に従う。`register-marketplace` はGit sourceの1段めのguardだけで、local sourceは非該当として通る。preflightはuser-global状態を変えない。
- ループは既定で親 context の中で回し、ユーザー確認は親会話で取る。SubAgent に分けたときは、親にreceipt・検証結果・未解決だけを返す。
- Antigravity の導入に使う配布物は共通の導入ツールが準備する。配布用パッケージの作成依頼は `run-codex-plugin-package` に渡す。

## Layer 7: ユーザーインタラクション層

- 成功時: plugin_id、source/ref、導入・有効化の照合結果、runtime path、入れた製品と入れなかった製品 (CLIが無い・ユーザーがGrokを信頼しない、の理由つき)、hook trustの次行動を簡潔に返す。Git sourceで`revision_evidence.git_head`が`null`なら、commitはinstall metadataだけで確かめ、未commitの変更は確かめていないことを添える。
- 失敗時は、local clone route なら `progress` と `conflicting_plugin_ids`、単一local/Git route なら `phase`・`added_plugins`・`failed_plugin` を確認し、CLI の終了コード、中断点、成功済みの操作、競合、再実行の条件を伝える。未検証をsuccessと表現しない。

## Output Contract

`workflow-manifest.json` とLayer 5のチェックを停止条件とし、固定化した手順ではなく未達項目に応じた最小操作を選ぶ。最終応答にreceiptの必須fieldと信頼の境界を含める。
