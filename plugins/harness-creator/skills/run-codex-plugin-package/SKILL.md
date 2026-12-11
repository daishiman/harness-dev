---
name: run-codex-plugin-package
description: Claude Code 用に作った新規または既存 plugin を Codex からも install できるようにしたいとき、.codex-plugin/plugin.json と .agents/plugins/marketplace.json を同期・検査するときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "<plugin-name> [--marketplace-name <name>] [--antigravity] または --all"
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

Claude plugin実体、明示override、package contract、compositionを入力に、Codex manifestとrepository marketplace entryを不可分にupsertする。成功出力は実在surfaceとの双方向一致、plugin境界、再check、capability parityを証明する検証証拠を含む。user-global install/enable/hook trustは変更せず、検証済みpackageを `run-codex-plugin-install` へ引き渡す。新規作成と既存改善は状態から自動判定し、同じ generator を使う。

## ゴールシーク実行

### ゴール (Goal)

指定されたplugin scopeのCodex manifestとrepository marketplace entryが実在資産・package contract・compositionと一致し、単独配布境界と再checkがexit 0で証明されている。

### 目的・背景 (Why)

生成物の存在だけでは、実在surfaceの漏れ・plugin境界外依存・marketplace driftを見逃す。書込み前差分と書込み後検証を分け、installとは異なるlocal-artifact境界で収束させる。

### 完了チェックリスト (Checklist)

- [ ] Claude/Codex manifestの `name`・`version`・`description`・`author` が一致する
- [ ] Codexの `skills`・`hooks`・`mcpServers`・`apps` が実在資産と双方向一致する
- [ ] marketplace entryがofficial fieldsだけを持ち、sourceが対象pluginを指す
- [ ] package entry points・composition公開surface・実体が双方向一致する
- [ ] plugin root外を指すsymlinkが0件である
- [ ] 生成後の `sync-plugin-platforms.py --check` とcapability parity auditがexit 0である
- [ ] user-global install/enable/hook trust状態が変更されていない

### ゴールシークループ

`workflow-manifest.json` の依存とR1 promptを読み、未充足のチェックを1つ選ぶ。preflight・drift check・apply・verifyから、現状に必要な最小操作を都度立案・実行して再評価する。全項目充足まで反復し、3周で未達なら追加書込みを行わず `open_issues` に残して停止する。

### ゴールシーク配線

反復は既定で親 context の中で回す。周回の試行錯誤が重く独立した context が要るときだけ SubAgent に分ける (判断基準は `../run-build-skill/references/goal-seek-paradigm.md` の frontmatter `goal_seek:` の項)。ユーザー確認は親会話で取る。goal-specは `eval-log/run-codex-plugin-package-goal-spec.json` とし、iteration=0で「ゴール (Goal)」の文に今回の対象pluginと出力先を埋めた文を `original_goal` として、完了チェックリストと一緒に書く。共有の `eval-log/goal-spec.json` はほかのskillのゴールが入りうるので読まない。周回状態は `eval-log/run-codex-plugin-package-progress.json`、アンカーは `eval-log/run-codex-plugin-package-intermediate.jsonl` に追記し、`original_goal` を不変として次周の `merged_directive_for_next` に必ず合流させる。

### ゴールシーク検証

アンカーの機械検査は [goal-seek正本](../run-build-skill/references/goal-seek-paradigm.md#中間成果物ドリフト圧縮アンカー) を適用する。各行の `required_keys`、progressの `original_goal_hash`、`hashlib.sha256` による不変アンカー照合が通らなければ完了にしない。

## 検証

- 対象scopeで `sync-plugin-platforms.py --check` を再実行する
- `audit-capability-parity.py --plugin <name>` で実体・entry points・composition・semantic routeを照合する
- `git diff --check` と `git status --short` で部分書き・指定外変更がないことを確認する

## 入力と出力

- 入力: repo root 直下の `plugins/<plugin-name>/.claude-plugin/plugin.json`
- 任意入力: `plugins/<plugin-name>/.codex-plugin-overrides.json`
- 入力: `plugins/<plugin-name>/references/package-contract.json` (capability parity audit の必須入力。無ければ `package_contract_missing` で完了にしない)
- 入力: `plugins/<plugin-name>/plugin-composition.yaml` (capability parity audit の必須入力)
- 出力: `plugins/<plugin-name>/.codex-plugin/plugin.json`
- 任意出力: `plugins/<plugin-name>/plugin.json` (override に `"portable_manifest": true` を書いた plugin だけ。Codex が `.codex-plugin/plugin.json` より先に読む root manifest で、識別情報を top-level に、hooks・interface・apps を `extensions.com.openai` に置く。[生成の条件と止まる条件](../../references/native-surface-operations.md#44-codex-の-root-manifest-pluginjson-と互換の控え))
- 出力: `.agents/plugins/marketplace.json` の対応 entry
- 非対象: user global config、plugin trust、plugin install 状態、`.claude/` projection

## 実行手順

`--check` (無書込) → `--apply` → 再 `--check` の順に `scripts/sync-plugin-platforms.py` を回す。`--plugin plugins/<name>` で 1 つ、`--all` で Claude manifest を持つ全 plugin を扱う。コマンドと preflight の確認項目は `references/execution-steps.md`。

単体指定に `--antigravity` があれば、すべての同期コマンドに同じフラグを渡す。現物を初めて提示するときから `antigravity.path` と `native_validation` を含める。[4 製品向けの配布手順](../../references/antigravity-packaging.md)

## install 境界

package生成は user-global 状態を変更しない。ユーザーが install を明示依頼した場合だけ
`run-codex-plugin-install` に委譲する。local/Git sourceの登録、Git snapshot更新、install、
`codex plugin list --json` によるreceipt確認は、委譲先が preview・ユーザー確認・authorize・
execute の順で行う。本skillから install script を直接呼ばない (Git refの決め方も委譲先が持つ)。

hook trust はinstallerも代行しない。current command/eventを `/hooks` またはPlugins画面で
確認してユーザーがtrustし、新規threadで確認する。

## Gotchas

- **入力が揃わないまま書かない**: Claude manifest が無い、`name` が directory 名と違う、plugin が `plugins/` の外にある、のどれかなら書き込まずに止まる。
- **`--check` で直したつもりにならない**: `--check` は常に無書込。drift を報告するだけなので、直すには `--apply` を回してから再 `--check` する。
- **`--all --apply` は消えた plugin の entry も消す**: 削除済み plugin の repo-local marketplace entry も除去される。残したい entry があるなら先に `--check` の差分を見る。
- **root `plugin.json` を手で直さない**: root に `extensions.com.openai` があると、Codex は `.codex-plugin/plugin.json` の hooks・interface を読まない (2 つは merge されない)。片方だけを手で直すと、Codex に効く設定と控えが食い違う。直すときは `.codex-plugin-overrides.json` を変えて `--apply` する。opt-in していない plugin に手書きの `plugin.json` があると generator は止まる。
- **plugin root の外を指す symlink を残さない**: Codex は各 plugin を単独の cache に写すので、外を指す link は install 先で切れる。
- **Claude 固有の surface を推測で置かない**: Codex が公式に対応しない surface は manifest に足さない。install / enable / hook trust も代行しない (上の「install 境界」の節)。
