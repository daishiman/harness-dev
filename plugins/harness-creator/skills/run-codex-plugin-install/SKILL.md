---
name: run-codex-plugin-install
description: Claude Code・Codex・Grok・Antigravity へローカル clone から指定 plugin・全件・bundle を導入したいとき、または Codex へマージ済み Git ref から単独導入したいときに、導入と receipt の検証へ使う。
disable-model-invocation: true
user-invocable: true
argument-hint: "--source <local-root> (--all|--plugin <name>|--bundle <name>) [--platform <claude,codex,grok,antigravityから選択>] [--agy <path>] [--trust-grok] | <plugin-name> --source <local-root|owner/repo> [--ref <git-ref>]"
allowed-tools:
  - Read
  - Bash(python3 *)
  - Agent
kind: run
combinators: [with-goal-seek, with-feedback-contract]
prefix: run
effect: external-mutation
external_mutation_guard: {runtime_ref: "plugin:skill-governance-adapters/scripts/build-external-mutation-guard.py", flow: "preview-confirm-authorize-execute-v1"}
owner: team-platform
since: 2026-08-20
version: 0.2.0
source: https://developers.openai.com/plugins/build/plugins
source-tier: external-spec
last-audited: 2026-08-20
audit-trigger: on-doc-change
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: localとGit sourceのmarketplace登録・install・receipt検証が、失敗時に誤った成功を返さないこと
      verify_by: test
    - id: OUT1
      loop_scope: outer
      text: previewで承認した製品で、明示したpluginとそのdependency_closureだけがinstalledと確認され (Antigravity以外はenabledも確認)、hook trustとAntigravityの有効化はユーザー判断のまま保持されること
      verify_by: test
    - id: OUT2
      loop_scope: outer
      text: 実セッションでpreview・ユーザー確認・authorize・executeの順序を保ち (ユーザー確認は親会話で取る)、承認した対象plugin集合 (指定pluginとそのdependency_closure) のinstall結果だけをhandoffで返すこと
      verify_by: live-trial
responsibility_refs:
  - prompts/R1-install.md
manifest: workflow-manifest.json
goal_seek:
  activation_state: semantic_evaluator_started
  engine: inline
  max_loops: 3
  fork: inline
runtime_root_policy: host-skill-path
artifact_delivery: artifact-delivery-v1
completeness_exempt:
  - "schemas: CLI の検証出力と引き渡し項目はワークフローで定義しており、このスキル独自の JSON Schema は持たない。"
---

# run-codex-plugin-install

## Runtime root contract

`runtime_root_policy: host-skill-path` の製品別root解決、cwd推測禁止、prompt継承は
[ref-cross-platform-runtime の共有正本](../ref-cross-platform-runtime/references/runtime-portability.md#product別-plugin-root-契約)
をそのまま適用する。installerに渡すrepository rootはplugin runtime rootと混同せず明示入力にする。

## Purpose & Output Contract

明示されたlocal/Git sourceとplugin scopeを入力に、marketplace登録・install・CLI実測を一連で実行し、検証済みreceiptを出力する。成功出力は `status=installed`、`verified=true`、製品ごとの導入状態の実測、runtime identity、`hook_trust=user-review-required` を含む。

installの範囲 (対象plugin集合) は、指定したpluginと、その依存closure (`dependency_closure`) である。closureは各pluginの `references/package-contract.json` の `depends_on` を同じmarketplace/sourceの中でたどって求め、どちらのhelperもこの集合を依存の順 (`install_order`) で入れる。`--all` は catalog の全 plugin、`--bundle` は `.claude-plugin/bundles.json` のメンバーを指定する。

ユーザーが install を明示依頼した場合だけ、Claude Codeのuser scope、Codexの
user-global marketplace/cache/config、Grok の `${GROK_HOME:-~/.grok}`、Antigravity の `<--antigravity-home または ~>/.gemini/config/plugins` を変更する。Antigravity は導入に使う配布物を `<repo>/.build/antigravity/` に生成する。

Claude Code・Codex・Antigravity の hook の信頼はユーザーが決める。receipt には `hook_trust=user-review-required` が残る。Antigravity の有効化と信頼は `activation.enabled` と `activation.trust` に `pending_user_gate` として残る。Grokは信頼したpluginしか入れないので、ユーザーが対象plugin集合のhooks・MCP server・skillを見て信頼すると答えたときだけ、その答えを`--trust-grok`で伝える (聞く時点は下の「入力」)。receiptでGrokの各pluginの`activation.trust`が`verified`になるのは、この答えを受けて入れたからである。

**禁則**: installの明示依頼が無いままuser-global状態を変更すること、previewで承認した対象plugin集合 (指定pluginとその`dependency_closure`) と製品の外へinstall/disableすること、ユーザーの答えなしに信頼を与えること (Claude Code・Codex・Antigravity のフックの承認、`--trust-grok` の付与)、未検証のinstallを成功として返すことは禁止する。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物またはremote mutation previewをmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方またはpreview receiptを提示してからaccept-as-is/diagnoseを記録する。accept-as-isはmutationを実行せずhandoff完了とし、後続sectionを実行しない。

本skillのaccept-as-isが返すのはinstall前のpreview (対象plugin集合として指定pluginと`dependency_closure`の全名・source/ref・入れる製品・製品ごとに変わるuser-global状態) だけで、user-global状態は変えず「preview only・未install」としてhandoffする。PATHにGrokがあってユーザーの信頼の答えがまだ無ければ、Grokは信頼すると答えたときだけ入ることを書く。local sourceのclosureはcatalogと`package-contract.json`を、入れる製品は下の「入力」の`--platform`の決め方で、どちらも読むだけでinstall前に求める。Git sourceのclosureはmarketplace登録の後にしか決まらないので、previewには指定pluginと「closure未確定 (marketplace登録の後に2段めのpreviewで確定)」を書く。diagnoseを記録した場合だけ下の`## ゴールシーク実行`のinstall workflowへ進み、実際のinstallは下のcanonical receipt flowを通る。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionおよびexternal mutation safety wrapperはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。actual mutationはcanonical preview→hook-confirm→authorize→execute wrapperだけを通し、release/exhaustiveは別の明示eventを必要とする。

下のflowの `<TARGET_SCOPE>` には対象plugin集合の全名・source/ref・入れる製品を、`<SIDE_EFFECT_SUMMARY>` には製品ごとに変わるuser-global状態を書き、承認する範囲を実際の副作用と同じにする。Claude Code・Codexはmarketplace登録と各pluginのinstallで変わるmarketplace/cache/config、Grokは`${GROK_HOME:-~/.grok}`への導入、`grok plugin install --trust`による信頼、中身が変わったpluginを入れ直す前の`grok plugin uninstall <name> --keep-data`である。Antigravity は `<repo>/.build/antigravity/` への生成と `<--antigravity-home または ~>/.gemini/config/plugins` への導入が対象になる。隔離先の旗を指定したときは、解決した実際のパスを preview に示す ([local clone route](references/install-routes.md#local-clone-route-scriptsinstall-local-pluginspy))。Git sourceはrefをcommit SHAに固定し、このflowを2段で通す。1段めはmarketplace登録だけでpluginを入れず、登録したsnapshotからclosureを求める。2段めでは、対象plugin集合を名前ごとの `--approved-plugin` としてargvに入れたhelperを承認する。単一local routeでも同じ引数を渡す。helperは `plugin add` の前に、Git sourceならsnapshotの実際のcommitが固定したSHAと同じこと、どちらのsourceでも入れる集合が承認した集合と同じことを確かめ、違えば1件も入れずに止まる。実行の後はreceiptの `resolved_revision` (Git source) と `install_order` が承認した値と同じことを確かめ直す。手順は [install routeごとの詳細](references/install-routes.md#installの範囲-対象plugin集合) にある。

<!-- external-mutation-guard-cli:v1 -->
### Canonical external mutation receipt flow (mandatory)

Never execute the external mutation argv directly. Replace every angle-bracket placeholder
with the reviewed value from this run; the central CLI fails closed on missing/invalid values.

Resolve the guard plugin root once, before `preview`. An installed plugin cannot reach a sibling
plugin as `<plugin root>/..`, so never guess that path:

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-plugin-root.py" skill-governance-adapters
```

Use the printed absolute path as `<GUARD_PLUGIN_ROOT>` in `preview`, `authorize` and `execute`
(other Bash is blocked while the confirmation is pending, so do not resolve it again).
If the resolver exits non-zero, stop without any external mutation and tell the user to install
the `skill-governance-adapters` plugin.

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" preview --project-root "$PWD" --entrypoint-ref "plugin:<PLUGIN_NAME>/skills/<SKILL_NAME>/SKILL.md" --target-scope "<TARGET_SCOPE>" --diff-summary "<DIFF_SUMMARY>" --side-effect-summary "<SIDE_EFFECT_SUMMARY>" --command-json '<MUTATION_ARGV_JSON>'
```

Present that official preview output to the user. Only the exact user reply printed by `preview`
may trigger the registered `hook-confirm` producer. Then use the two returned receipt paths:

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" authorize --project-root "$PWD" --preview-receipt "<PREVIEW_RECEIPT_PATH>" --confirmation-receipt "<CONFIRMATION_RECEIPT_PATH>"
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" execute --project-root "$PWD" --authorization-receipt "<AUTHORIZATION_RECEIPT_PATH>" --command-json '<MUTATION_ARGV_JSON>'
```

Do not use an auto-approval flag or invoke the mutation command outside this receipt flow.
<!-- /external-mutation-guard-cli:v1 -->

## 入力

route は引数で決まる。`--all`・`--plugin`・`--bundle` のどれかがあればlocal clone route、位置引数の`plugin-name`があれば単一local/Git routeとする。

local clone route (`install-local-plugins.py`):

- `source`: harness repository rootの絶対path。`--repo-root <source>` として渡す
- 対象は `--all`・`--plugin <name>` (複数指定可)・`--bundle <name>` の 1 種類を選ぶ (Gotcha 3)。bundle は `.claude-plugin/bundles.json` で照合し、依存を含む全名を preview に出す。
- `--platform` は `claude,codex,grok,antigravity` から選ぶ。ユーザーが指定した製品を優先し、省略時は CLI が見つかった製品を選ぶ。preview の前に CLI の有無と下の Grok の信頼の答えを確認する。CLI が無い製品が指定された場合は、その製品を外すか CLI を用意するかをユーザーに選んでもらい、外した製品と理由を handoff に記録する。
- preview 前の PATH の確認には helper と同じく `~/.local/bin` と `~/.volta/bin` を先に調べる。`python3 -c 'import os, shutil; p = os.pathsep.join([os.path.expanduser("~/.local/bin"), os.path.expanduser("~/.volta/bin"), os.environ.get("PATH", "")]); print([product for product, cli in (("claude", "claude"), ("codex", "codex"), ("grok", "grok"), ("antigravity", "agy")) if shutil.which(cli, path=p)])'`。利用者が Antigravity の `--agy <絶対パス>` を指定した場合は、実行可能なファイルであることを preview の前に確かめ、導入と `--check` に同じパスを渡す。`--agy` の実行可能性を確認できたら、`antigravity` を `--platform` の一覧に入れる。
- 隔離導入では製品に対応する `--claude-config-dir <dir>`、`--codex-home <dir>`、`--grok-home <dir>`、`--antigravity-home <dir>` に絶対パスを渡す。Antigravity は専用の環境変数がないため、観測した挙動に基づき agy を呼ぶときだけ `HOME` を変更する。agy が `--antigravity-home` の外に導入したと分かれば exit 3 で止まる。導入後の一覧取得で初めて分かる場合がある。
- preview と実行の対象をそろえるため、承認する argv と `--check` には製品一覧を明示する。helper は Claude Code・Codex・Grok・Antigravity の順で導入する。実行時に CLI が見つからなくなった場合は exit 3 になり、先に完了した製品の導入は残る。
- `--trust-grok`: 一覧にgrokが入るとき、previewの前に対象plugin集合 (依存closureを含む) の各pluginの`hooks/hooks.json`・`.mcp.json`・`skills/`を示し、Grokで信頼するかをユーザーに聞く。previewの確認とは別の問いで、信頼すると答えたときだけargvに付ける。起動の引数に最初から`--trust-grok`が付いていても答えとはみなさず、同じく中身を示して確かめる。信頼しない・答えが無いときはgrokを`--platform`から外し (例: `claude,codex`)、Grokに入れなかったことをユーザーが選んだ結果としてhandoffに書く。grokを並べたまま`--trust-grok`を付けないと、Grok は `pending_user_gate`、他の製品には導入されることがあり、全体は exit 1 になる
- このrouteは`plugin-name`も`ref`も求めない

単一local/Git route (`install-codex-plugin.py`):

- `plugin-name`: marketplaceに掲載済みのplugin identity
- `source`: repository rootの絶対/相対path、またはGit source (`owner/repo` 等)
- `ref`: Git sourceだけで指定可能。PR merge後のbranch/tag/SHA。最初のmutationの前にcommit SHAへ固定する

## ゴールシーク実行

### ゴール (Goal)

ユーザーが明示したpluginとその`dependency_closure` (previewで承認した対象plugin集合) だけが指定sourceからinstalledと検証され、runtime identityとhook trust境界を含むreceiptが後続へ渡せる状態になっている。

### 目的・背景 (Why)

CLIのexit 0だけではinstall実体、enabled状態、version/source/runtimeの一致は証明できない。操作と実測を分け、ユーザー指定scopeとtrust決定権を保ったまま収束させる。

### 完了チェックリスト (Checklist)

- [ ] local/Gitのsource種別とplugin名が明示入力と一致し、Git sourceはreceiptの `resolved_revision` (snapshotの実際のcommit。引数を写した `ref` ではない) が固定したcommit SHAと同じで、receiptの `install_order` がpreviewで承認した対象plugin集合と同じである。local clone routeはreceiptの `platforms` の製品がpreviewで承認した `--platform` と同じである
- [ ] 単一local/Git routeではreceiptのtop-levelに `status/plugin_id/verified/enabled/runtime_path` がある。local clone routeでは `status` と `verified` をtop-levelで、`plugin_id`・`verified=true`・`runtime_path` は `plugins[]` の各要素で確認する。Antigravity以外は `enabled=true` の実測、Antigravityは `activation.enabled=pending_user_gate` を確認する
- [ ] `status=installed` かつ `verified=true` を製品の list 出力が支持する。Antigravity では名前・版・導入先 digest が一致し、`native_validation.status=pass` である
- [ ] 同名多重activationが無い: receiptの各plugin (単一local/Git routeは`artifacts[]`、local clone routeは`plugins[]`) の`activation_collisions`に、`enabled=true`の候補が2つ以上無い。照合で同名の有効な候補が複数あれば、hook digest にかかわらずここで止める
- [ ] Git sourceは`revision_evidence.rechecked_after_plugin_add=true`で、`revision_evidence.git_head`があれば`git_dirty=false`である (`git_dirty=null`はgitが未commitの変更の有無を答えられなかった状態で、helperは止まらないので成功にしない)
- [ ] plugin名・version・source・runtime identityが一致する
- [ ] runtime pathがabsoluteかつ実在し、選択routeの検証が通る。local clone routeはinstallと同じ対象指定と `--platform`、指定があれば `--agy` と隔離先の旗に `--repo-root <source> --check` を付けてrepository外cwdで実行しexit 0・`status=verified`、単一local/Git routeは `codex plugin list --json` が対象pluginのinstalled/enabledを示す
- [ ] Claude Code・Codex・Antigravity のフックの信頼が `user-review-required` として残り、Grok へ入れたときは `--trust-grok` がユーザーの信頼すると答えた返事に基づく

### ゴールシークループ

`workflow-manifest.json` の依存とR1 promptを読み、未充足のチェックを1つ選ぶ。preflight・(Git sourceだけ) marketplace登録・install・receipt検証の候補から現状に必要な最小操作を都度立案・実行し、検証結果でチェックを更新する。全項目充足まで反復し、3周で未達なら残項目を `open_issues` に記録して成功扱いせず停止する。

### ゴールシーク配線

反復は既定で親 context の中で回す。周回の試行錯誤が重く独立した context が要るときだけ SubAgent に分ける (判断基準は `../run-skill-feedback/references/goal-seek-paradigm.md` の frontmatter `goal_seek:` の項)。ユーザー確認は親会話で取る。goal-specは `eval-log/run-codex-plugin-install-goal-spec.json` とし、iteration=0で「ゴール (Goal)」の文に今回のroute・source・ref・plugin scopeを埋めた文を `original_goal` として、完了チェックリストと一緒に書く。共有の `eval-log/goal-spec.json` はほかのskillのゴールが入りうるので読まない。周回状態は `eval-log/run-codex-plugin-install-progress.json` (`original_goal_hash` に `original_goal` のSHA-256を固定)、アンカーは `eval-log/run-codex-plugin-install-intermediate.jsonl` に追記し、`original_goal` を不変として次周の `merged_directive_for_next` に合流させる (周回ごとに目標を言い直すと、元の依頼から少しずつ離れていくため)。

### ゴールシーク検証

アンカーの機械検査は [goal-seek正本](../run-skill-feedback/references/goal-seek-paradigm.md#中間成果物ドリフト圧縮アンカー) を適用する。各行の `required_keys`、progressの `original_goal_hash`、`hashlib.sha256` による不変アンカー照合が通らなければ完了にしない。

## 検証

- local clone routeは、installと同じ対象指定 (`--all`・`--plugin`・`--bundle` のいずれか) と `--platform`、指定があれば `--agy` と隔離先の旗に `--repo-root <source> --check` を付けた `install-local-plugins.py` をrepository外cwdから実行し、exit 0かつ `status=verified` を確認する
- 単一local/Git routeはreceiptの `status=installed` / `verified=true` / identityと `codex plugin list --json` の実測を照合する (このrouteのhelperに `--check` は無い)
- 非0・非JSON・同名多重activation (各pluginの`activation_collisions`に`enabled=true`の候補が2つ以上。helperが`verified=true`を返していても)・依存cache version不一致はPASSに変換しない
- routeごとのstatus・exit code・receipt fieldは [install routeごとの詳細](references/install-routes.md) を正とする

## Claude Code / Codex / Grok / Antigravity へ local clone からの導入

`--repo-root` に入力の`source` (harness repository rootの絶対path) を渡せば、どのcwdからでも実行できる。
登録するmarketplace rootと依存closureの扱いは [install routeごとの詳細](references/install-routes.md) にある。

```bash
python3 "$PLUGIN_ROOT/scripts/install-local-plugins.py" --all --platform <入力で決めた一覧> [--agy <path>] [隔離先の旗] [--trust-grok] --repo-root /absolute/path/to/harness
```

別cwdからの照合では、installと同じ対象指定と `--platform`、指定があれば `--agy` と隔離先の旗を渡し、`--check` を足す。

```bash
cd /tmp
python3 "$PLUGIN_ROOT/scripts/install-local-plugins.py" --all --check --platform <installと同じ一覧> [--agy <path>] [隔離先の旗] --repo-root /absolute/path/to/harness
```

指定した plugin には `--plugin <name>`、bundle には `--bundle <name>` を `--all` の代わりに使う。

## Codex単独のlocal / Git実行

local repository:

```bash
python3 "$PLUGIN_ROOT/scripts/install-codex-plugin.py" \
  --source /absolute/path/to/repository \
  --plugin <plugin-name> \
  --approved-plugin <承認した名前> [--approved-plugin <承認した名前> ...]
```

merge済みGit ref (2段めのhelper。refはcommit SHAに固定した値):

```bash
python3 "$PLUGIN_ROOT/scripts/install-codex-plugin.py" \
  --source owner/repo \
  --ref <commit-sha> \
  --plugin <plugin-name> \
  --approved-plugin <承認した名前> [--approved-plugin <承認した名前> ...]
```

`--approved-plugin` には、previewで承認した対象plugin集合 (指定pluginと`dependency_closure`) の全名を1つずつ渡す。このhelperに`--check`は無い。marketplace名の取り方、Git snapshotのupgrade、Git sourceの2段の承認、receipt fieldは
[install routeごとの詳細](references/install-routes.md) にある。

## 完了条件

- receiptのtop-levelで `status=installed` と `verified=true` を確認する。単一local/Git routeは `plugin_id`・`enabled=true`・`runtime_path` もtop-levelで確認する
- local clone routeは `plugins[]` の各要素の `plugin_id`・`verified=true`・`runtime_path` を確認する。IDはClaude Code・Codexが `<plugin>@<marketplace>`、Grok・Antigravityが `<plugin>` (`marketplace=null`)
- Antigravity は `package` と `native_validation` を照合し、`activation.enabled=pending_user_gate` を引き継ぐ。他の製品では `enabled=true` の実測を記録する
- local clone からの導入では両catalogのplugin集合一致、全cache pathの絶対path・実在を確認
- local clone routeでは、installと同じ対象指定と `--platform`、指定があれば `--agy` と隔離先の旗に `--repo-root <source> --check` を付けてrepository外cwdで実行し `status=verified`
- 単一local/Git routeでは`--check`を使わず、`codex plugin list --json`が対象pluginのinstalled/enabledを示す
- 各pluginの`activation_collisions`に`enabled=true`の候補が2つ以上無い。Git sourceは`resolved_revision`が固定したSHAと同じ
- Claude Code・Codex・Antigravity の hook trust は `user-review-required` として引き継ぐ
- Claude Code・Codex・Antigravity はユーザーが現在のフックを確認して信頼と有効化を判断し、その後で新しいセッションを開く。Grok は導入時の信頼を使い、新しいセッションでスキルを確認する
- 入れなかった製品 (CLIが無い・ユーザーがGrokを信頼しない) と理由をhandoffに記録

## 失敗時

- `agy` だけが使える環境では `--platform antigravity` で導入する。使える CLI が無い場合や Grok だけでユーザーが信頼しない場合は、選択できる製品が無い理由を伝える。
- `--antigravity-home` の外への導入を示す error で exit 3 になったら、error に出た plugin 名と導入先のパス、および `progress.completed_plugin_commands` に残った plugin 名をユーザーに伝える。削除するかはユーザーが決める。
- 照合で対象が一覧に無いと (Claude Code はユーザースコープで照合)、exit 3 (`status=invalid`) になる (error は `Claude user-scope verification failed`、`Codex user-global verification failed`、`Grok user verification failed`、`Antigravity user verification failed` のいずれか)。Claude Code・Codex で対象が無効な場合や、Codex・Grok で導入済みの状態でない場合にも、各製品の同じ error が出る。Antigravity のこの error は一覧に対象名が無いことを示す。
  Claude Code・Codex の `--check` で marketplace が未登録なら、対象の照合前に exit 3 (`status=invalid`) になる (`Claude marketplace is not registered` または `Codex marketplace is not registered`)。plugin 一覧を確かめず未導入として扱う。
  `--check` で `verification failed` が出たら、同じ導入先でその製品の一覧から対象の有無と状態をユーザーに確かめてもらう (Claude Code はユーザースコープの項目だけを見る)。その範囲に対象が無ければ未導入とする。対象があり、無効な場合や導入済みの状態でない場合はユーザーに直してもらう。
  未導入の場合は `--check` を外し、「Post-choice selected improvement execution」の preview から承認を取り直して「Claude Code / Codex / Grok / Antigravity へ local clone からの導入」の手順で導入する。
  導入後の照合で出た場合は、コマンドが完了していても対象の導入は確認できていない。error に出た対象、`progress.completed_plugin_commands` に残った plugin 名、その製品の導入先 (隔離先を指定した場合はそのパス) を伝え、一覧と導入状態をユーザーに確認してもらう。この欄に載るのは、その製品で導入コマンドが完了した plugin 名である。
- Claude Code に別の marketplace から同名 plugin が入っている場合は、全製品の導入が始まる前に `pending_user_gate` が返る。`conflicting_plugin_ids` と `next_action` を伝え、解消は利用者の判断に委ねる。
- local marketplaceに対象entryがなければglobal状態を変更する前に停止
- local sourceへ`--ref`を指定したら停止
- Git sourceのrefをcommit SHAに固定できない、または同じsourceが別のrefで登録済みなら、mutationの前に停止してユーザーに確かめる
- Git sourceで1段めのmarketplace登録の後、2段めのhelperの前に止まった (snapshotのrevisionが固定したSHAでない・closureが求まらない・ユーザーが2段めを承認しない) ら、pluginは1件も入っていないが登録は残る。そのこととsnapshotのrevisionを伝え、登録を残すかはユーザーが決める
- helperがexit 3を返したら、receiptの`added_plugins` (`plugin add`のJSONを読めたplugin id) と`failed_plugin`を見る。どちらも空なら、helperは`plugin add`を1件も出していない (「snapshotが固定したcommitに無い」「gitが答えられたcheckoutに未commitの変更がある」「入れる集合が承認した集合と違う」はどれも`plugin add`の前に止まる)。`added_plugins`のpluginは入ったまま残る。`failed_plugin`のpluginが入ったかはhelperには分からないので、`codex plugin list --json`で確かめてから、名前と`phase`・`error`をユーザーに伝える。Git sourceで2段めのhelperがupgradeを出していれば、snapshotが別のcommitへ動いたまま残ることがある。receiptにupgradeの印は無いので、`resolved_revision` (読めていれば) と固定したSHAの差を伝え、登録を残すかはユーザーが決める
- 同名多重activationがあれば成功にせず、同名のpluginの`plugin_id`・`marketplace`・`enabled`の一覧をユーザーに伝える。どれを無効にするかはユーザーが決める
- Git sourceで`revision_evidence.git_head`があるのに`git_dirty`が`null`なら、未commitの変更を確かめられていないので成功にせず、そのことを伝える。`git_head`も`null` (snapshot rootがcheckoutでない、またはgitを使えない) なら、commitはinstall metadataの`revision`だけで確かめ、未commitの変更は確かめていないことを報告に書く
- receiptの`install_order`か`resolved_revision`が承認した値と違えば成功にせず、承認していないpluginの名前をユーザーに伝える (uninstallはユーザーが決める)
- marketplace add/install/listのいずれかが非0または非JSONならexit 3
- 信頼を代行しない (Purpose & Output Contractの信頼の境界)

## Gotchas

1. **`--repo-root`を省略しない**: `install-local-plugins.py`の既定rootはscriptの位置から導く (`Path(__file__).resolve().parents[3]`)。install済みpluginのcache (`<cache>/<marketplace>/<plugin>/<version>/scripts/`) から起動すると `<cache>/<marketplace>` を指し、`cannot read marketplace JSON` でexit 3になる。相対pathはcwd基準で解決され、`--check`はrepository外cwdで回すので、絶対pathを渡す。
2. **`--check`はlocal clone routeにしか無い**: `install-codex-plugin.py`の引数は`--source`/`--ref`/`--plugin`/`--approved-plugin`/`--codex-home`だけである。単一local/Git routeはreceiptと`codex plugin list --json`の照合で検証する。
3. **対象の選択は省略できない**: `install-local-plugins.py`は`--all`・`--plugin`・`--bundle` のうち 1 種類を要し、無指定でも併用でもexit 3になる。
4. **exit 1は成功ではない**: `pending_user_gate`はCLI実測が成功条件に届いていない。`stale_runtime`はversionが同じままsourceが変わり、導入先に古いcopyが残った状態である。Claude Code・Codexはrepository rootの`scripts/build-plugin-release.py`でversionを上げてから入れ直す。Grok は同じ版で入れ直せる。変わった中身を示して信頼の答えを取り直し、信頼すると答えたときだけ `--trust-grok` を付けて入れ直す (上の「入力」)。Antigravity で版または digest が一致しないときは exit 1 (`stale_runtime`) になる。導入先を確認し、更新が必要なら版を上げて `--platform antigravity` で入れ直す。一覧に名前が無いときは exit 3 (`invalid`) になる。
5. **Claude Code・Codexではinstallだけではhookは信頼されない**: receiptの`next_action`どおり、current hookのcommand/eventをユーザーが確かめてtrustした後、新しいClaude Code session / Codex threadで確かめる。Grokは入れたときに信頼を受けているので、新しいGrok sessionで確かめる。Codexでは、pluginを有効にしてinstallすると、そのpluginのhookはproject層のrouter (`.codex/hooks.json`が呼ぶ`$PLUGIN_ROOT/scripts/hook-router.py`) が飛ばし、plugin配下のhooks.jsonが代わりに動く (二重に動かさないため)。plugin配下のhookはtrustするまで動かないので、trustが済むまでそのpluginのhookはどちらの経路でも動かない。
6. **subagentはplugin installでは入らない**: skillの`agents/openai.yaml`はplugin dirと一緒に入るが、Codexのpluginはcustom agentを運べない。Codexでsubagentを使うには、repository rootで `python3 "$PLUGIN_ROOT/scripts/sync-codex-agents.py" --repo-root <repository> --plugin <plugin-name> --apply` を流し、同じ引数の`--check`がexit 0になることを確かめる。Codexはtrusted projectのときだけ`.codex/agents/`を読む。
