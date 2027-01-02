---
name: run-codex-plugin-package
description: Claude Code 用に作った新規または既存 plugin を Codex と Antigravity からも install できるようにしたいとき、.codex-plugin/plugin.json と .agents/plugins/marketplace.json と Antigravity 向け配布物を同期・検査するときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "<plugin-name> [--marketplace-name <name>] または --all"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash(python3 *)
  - Bash(git diff *)
  - Bash(git status *)
  - Agent
kind: run
combinators: [with-goal-seek, with-feedback-contract]
prefix: run
effect: local-artifact
owner: team-platform
since: 2026-08-20
version: 0.1.0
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
      text: 単一と全pluginのapply→checkが同じ入力で収束し、失敗時はmanifestとmarketplaceを部分書きしないこと
      verify_by: test
    - id: OUT1
      loop_scope: outer
      text: 全Claude pluginが自己完結したCodex manifestと正確なmarketplace entryを持ち、localまたはmerge済みGit refからinstall可能なこと
      verify_by: test
    - id: OUT2
      loop_scope: outer
      text: 実セッションでplatform同期・parity検査・必要時のinstallを承認境界に従って完了し (ユーザー確認は親会話で取る)、成果物と検証receiptだけをhandoffで返すこと
      verify_by: live-trial
responsibility_refs:
  - prompts/R1-package.md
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

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。parse/open・secret・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはそのままhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。

# run-codex-plugin-package

## Runtime root contract

`runtime_root_policy: host-skill-path` の製品別root解決、cwd推測禁止、prompt継承は
[ref-cross-platform-runtime の共有正本](../ref-cross-platform-runtime/references/runtime-portability.md#product別-plugin-root-契約)
をそのまま適用する。生成対象repository rootはplugin runtime rootと混同せず `--repo-root` で明示する。

## Purpose & Output Contract

Claude plugin実体、明示override、package contract、compositionを入力に、配布物を2段で揃える。新規・既存のどちらのpluginも、Claude Code・Codex・Antigravity・Grokの4製品へ配り直す入口はこのskillである ([配布の正本](../../references/antigravity-packaging.md))。

- 1段目 (Claude Code・Codex・Grok向け): Codex manifestとrepository marketplace entryを不可分にupsertする。Grokは`.claude-plugin/`をそのまま読むので、Grok専用の出力は無い。
- 2段目 (Antigravity向け): 1段目の再checkが通った後に、同じ対象指定 (`--plugin` または `--all`) に `--antigravity` を付け、配布物を`.build/antigravity/`へ足す。

成功出力は実在surfaceとの双方向一致、plugin境界、再check、capability parityを証明する検証証拠と、対象ごとの `antigravity.path` と `native_validation` (2段目が止まったときは、Antigravityの`blocked`とその不足) を含む。user-global install/enable/hook trustは変更しない (下の「install 境界」)。新規作成と既存改善は状態から自動判定し、同じ generator を使う。

## ゴールシーク実行

### ゴール (Goal)

指定されたplugin scopeのCodex manifestとrepository marketplace entryが実在資産・package contract・compositionと一致し、単独配布境界と再checkがexit 0で証明されている。Antigravity向けの配布物の出力先とネイティブ検証の結果、または2段目が止まった理由がAntigravityの`blocked`として記録されている。

### 目的・背景 (Why)

生成物の存在だけでは、実在surfaceの漏れ・plugin境界外依存・marketplace driftを見逃す。書込み前差分と書込み後検証を分け、installとは異なるlocal-artifact境界で収束させる。

### 完了チェックリスト (Checklist)

- [ ] Claude/Codex manifestの `name`・`version`・`description`・`author` が一致する
- [ ] Codexの `skills`・`hooks`・`mcpServers`・`apps` が実在資産と双方向一致する
- [ ] marketplace entryがofficial fieldsだけを持ち、sourceが対象pluginを指す
- [ ] package entry points・composition公開surface・実体が双方向一致する
- [ ] pluginの配布物にsymlinkが0件である (plugin内を指すものも。理由はGotchas)
- [ ] 生成後の `sync-plugin-platforms.py --check` とcapability parity auditがexit 0である
- [ ] 2段目の `--antigravity --check` がexit 0で、対象ごとの `antigravity.path` と `native_validation.status` を記録している。`not-run` (agyで検証していない) を厳格検証済みと書かない。2段目がexit 3で止まったら、出力の`error`にある不足をAntigravityの`blocked`として記録し、1段目の結果は取り消さない
- [ ] user-global install/enable/hook trust状態が変更されていない

### ゴールシークループ

開始時刻と経過時間は実行報告に記す。完了に必要な照合を先に行い、呼出元の上限または下記の 3 周の停止条件に達したら、最後に確かめた投影と未達を返す。[実行時の資源](../../references/harness-calibration-canon.md#実行時の資源) に沿って実行する。

`workflow-manifest.json` の依存とR1 promptを読み、未充足のチェックを1つ選ぶ。preflight・check-drift・apply・verify・antigravity (2段目) から、現状に必要な最小操作を都度立案・実行して再評価する。全項目充足まで反復し、3周で未達なら追加書込みを行わず `open_issues` に残して停止する。

### ゴールシーク配線

反復は既定で親 context の中で回す。周回の試行錯誤が重く独立した context が要るときだけ SubAgent に分ける (判断基準は `../run-skill-feedback/references/goal-seek-paradigm.md` の frontmatter `goal_seek:` の項)。ユーザー確認は親会話で取る。goal-specは `eval-log/run-codex-plugin-package-goal-spec.json` とし、iteration=0で「ゴール (Goal)」の文に今回の対象pluginと出力先を埋めた文を `original_goal` として、完了チェックリストと一緒に書く。共有の `eval-log/goal-spec.json` はほかのskillのゴールが入りうるので読まない。周回状態は `eval-log/run-codex-plugin-package-progress.json`、アンカーは `eval-log/run-codex-plugin-package-intermediate.jsonl` に追記し、`original_goal` を不変として次周の `merged_directive_for_next` に合流させる (周回ごとに目標を言い直すと、元の依頼から少しずつ離れていくため)。

### ゴールシーク検証

アンカーの機械検査は [goal-seek正本](../run-skill-feedback/references/goal-seek-paradigm.md#中間成果物ドリフト圧縮アンカー) を適用する。各行の `required_keys`、progressの `original_goal_hash`、`hashlib.sha256` による不変アンカー照合が通らなければ完了にしない。

## 検証

- 対象scopeで `sync-plugin-platforms.py --check` と `--antigravity --check` をそれぞれ再実行する
- `audit-capability-parity.py --repo-root . --plugin <name>` または全件の `audit-capability-parity.py --repo-root . --all` で、実体・entry points・composition・semantic routeを照合する
- `git diff --check` と `git status --short` で部分書き・指定外変更がないことを確認する

## 入力と出力

- 入力: repo root 直下の `plugins/<plugin-name>/.claude-plugin/plugin.json`
- 任意入力: `plugins/<plugin-name>/.codex-plugin-overrides.json`
- 入力: `plugins/<plugin-name>/references/package-contract.json` (capability parity audit の必須入力。無ければ `package_contract_missing` で完了にしない)
- 入力: `plugins/<plugin-name>/plugin-composition.yaml` (capability parity audit の必須入力)
- 出力: `plugins/<plugin-name>/.codex-plugin/plugin.json`
- 任意出力: `plugins/<plugin-name>/plugin.json` (override に `"portable_manifest": true` を書いた plugin だけ。Codex が `.codex-plugin/plugin.json` より先に読む root manifest で、識別情報を top-level に、hooks・interface・apps を `extensions.com.openai` に置く。[生成の条件と止まる条件](../../references/native-surface-operations.md#44-codex-の-root-manifest-pluginjson-と互換の控え))
- 出力: `.agents/plugins/marketplace.json` の対応 entry
- 出力: `.build/antigravity/<plugin-name>/<digest>/` の Antigravity 向け配布物 (生成物で git に載せない)
- 非対象: user global config、plugin trust、plugin install 状態、`.claude/` projection

## 実行手順

`--check` (無書込) → `--apply` → 再 `--check` の順に `scripts/sync-plugin-platforms.py` を回す。`--plugin plugins/<name>` で 1 つ、`--all` で Claude manifest を持つ全 plugin を扱う。コマンドと preflight の確認項目は `references/execution-steps.md`。

上の再 `--check` が通った後に、同じ対象指定に `--antigravity` を付けて `--apply` → `--check` を実行する (2段目)。現物を初めて提示するときから、対象ごとの `antigravity.path` と `native_validation` を含める。`--all` の結果は正常時の出力 JSON の `plugins[]` に入る。2段目の exit 3 は、Antigravity 向けの定義の不足、agy の厳格検証の指摘、生成済み出力の変更のどれかで止まった状態である。exit 3 の `--apply` は配布物を公開せず、`--apply` が通った後に `--check` だけが exit 3 なら配布物は書かれたまま残る。

`--all` の2段目は最初の失敗で全体が exit 3 になる。失敗した plugin 名が `error` の先頭に出て、`plugins[]` は返らず、後続の plugin の生成・検証は実行されない。Antigravity 向けの全件を `blocked` として記録し、該当 plugin を直して `--all` を再実行する。他の plugin の配布物が先に必要なら `--plugin` で個別に実行する。1段目の結果は引き続き利用できる。

## install 境界

package生成は user-global 状態を変更せず、install未実行として引き渡す。ユーザーから導入の明示依頼があれば `run-codex-plugin-install` に委譲する。ローカル clone からの導入は Claude Code・Codex・Grok・Antigravity を扱い、`source` と `--all`・`--plugin`・`--bundle` のいずれかの対象指定、製品一覧を渡す。マージ済み Git ref からの導入は Codex 単独で、Git の `source` と plugin 名・`ref` を渡す。marketplace登録、Git snapshot更新、install、receipt確認、hook trustとGrokへの信頼の扱いは、委譲先が preview・ユーザー確認・authorize・execute の順で行う。本skillから install script を直接呼ばない (Git refの決め方も委譲先が持つ)。

## Gotchas

- **入力が揃わないまま書かない**: Claude manifest が無い、`name` が directory 名と違う、plugin が `plugins/` の外にある、のどれかなら書き込まずに止まる。
- **`--check` で直したつもりにならない**: `--check` は常に無書込。drift を報告するだけなので、直すには `--apply` を回してから再 `--check` する。
- **`--all --apply` は消えた plugin の entry も消す**: 削除済み plugin の repo-local marketplace entry も除去される。残したい entry があるなら先に `--check` の差分を見る。消える entry の名前は `--all --check` の出力に含まれない。apply 後に `git diff .agents/plugins/marketplace.json` で消えた entry を確かめる。
- **root `plugin.json` を手で直さない**: root に `extensions.com.openai` があると、Codex は `.codex-plugin/plugin.json` の hooks・interface を読まない (2 つは merge されない)。片方だけを手で直すと、Codex に効く設定と控えが食い違う。直すときは `.codex-plugin-overrides.json` を変えて `--apply` する。opt-in していない plugin に手書きの `plugin.json` があると generator は止まる。
- **plugin に symlink を置かない (plugin の中を指すものも)**: Codex は各 plugin を単独の cache に写すので外を指す link が切れ、Grok は install で plugin を copy して symlink を落とし、Antigravity の変換は symlink を拒む。そのため 1 段目は配る path にある symlink を見つけると exit 3 で止まる。実体を 1 か所に置き、参照する側をその path へ向ける。gitignore 済みのもの (vendor の `.bin` など) は配らないので数えない。
- **plugin の agent の frontmatter に `hooks`・`mcpServers`・`permissionMode` を書かない**: Claude Code は plugin の agent ではこの 3 つを読み捨て、Grok は `hooks` と `mcpServers` を受け付けないので、1 段目が exit 3 で止まる。hooks は `hooks/hooks.json`、MCP は `.mcp.json` に置く。
- **Claude 固有の surface を推測で置かない**: Codex が公式に対応しない surface は manifest に足さない。install / enable / hook trust も代行しない (上の「install 境界」の節)。
