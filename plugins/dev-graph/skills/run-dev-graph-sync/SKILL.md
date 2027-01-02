---
name: run-dev-graph-sync
description: tracker_binding に従い dev-graph と Beads の同期を実行したいとき、GitHub Issues/Projects/PR lifecycle を冪等収束したいときに使う。
version: 0.1.0
owner: harness maintainers
source: plugin-plans/dev-graph/component-inventory.json#C03
kind: run
effect: external-mutation
runtime_root_policy: host-skill-path
external_mutation_guard: {runtime_ref: "plugin:skill-governance-adapters/scripts/build-external-mutation-guard.py", flow: "preview-confirm-authorize-execute-v1"}
prefix: run
hierarchy: L1
user-invocable: true
argument-hint: "[--repo-root PATH] [--dry-run] [--decisions PATH] [--retry-from PATH] [--reconcile-lifecycle]"
allowed-tools: [Read, Write, Edit, Bash, AskUserQuestion, Skill, Agent]
script_refs: [../../scripts/_common.py, ../../scripts/resolve-repo-context.py, ../../scripts/validate-graph-schema.py, ../../scripts/gh-bridge.py, ../../scripts/bd-bridge.py, ../../scripts/reconcile-github-lifecycle.py, ../../scripts/diff-github-issues.py, ../../scripts/diff-github-project-fields.py, ../../scripts/manage-worktree-lease.py, ../../scripts/build-parity-manifest.py, ../../scripts/lint-open-residue.py, ../../scripts/build-github-projection.py]
schema_refs: [../../schemas/graph-node.schema.json, ../../schemas/repo-config.schema.json]
reference_refs: [../../references/execution-tracker-contract.md, ../../references/github-lifecycle-contract.md, ../../references/prompt-common-layers.md]
responsibility_refs:
  - prompts/R1-elicit.md
  - prompts/R2-plan.md
  - prompts/R3-sync.md
  - prompts/R4-tombstone.md
  - prompts/R5-dryrun.md
  - prompts/R6-confirm.md
  - prompts/R7-lifecycle.md
  - prompts/R8-scheduled.md
responsibilities:
  - id: R1-elicit
    name: elicit
    prompt_required: true
    summary: "repo-local configのissue repository、複数Projects target alias/owner/project number、default/auto-add policy、field name/type/option mappingを読み、GitHub node IDは実行時解決する"
  - id: R2-plan
    name: plan
    prompt_required: true
    summary: "Issue と Projects の項目ごとの前回一致値を基準に同期計画を作る。Status はローカルから Projects に反映し、完了は PR のマージ証跡で判定する"
  - id: R3-sync
    name: sync
    prompt_required: true
    summary: "tracker_binding=githubだけをC12経由でIssue/Projects更新し、tracker_binding=beadsはC28でstatus・depends_on edge exact-setを突合する。Beads GitHub mirrorはbd github sync --push-onlyだけを使いC12 mutationを禁止する"
  - id: R4-tombstone
    name: tombstone
    prompt_required: true
    summary: "diff-github-issues.py の計画から GitHub Issue の close/delete の判定結果を受け取り、C02 の update でローカルグラフノードを保持したまま tombstone/status 遷移を反映する"
  - id: R5-dryrun
    name: dryrun
    prompt_required: true
    summary: "--dry-run時はIssue作成/更新/close、Project item-add/item-editを一切実行せず、project alias・field別の反映予定差分だけを提示する"
  - id: R6-confirm
    name: confirm
    prompt_required: true
    summary: "項目の競合を比較時の値とともに利用者へ示し、再同期でその値に対する確認結果を適用してから手動確認フラグを解消する"
  - id: R7-lifecycle
    name: lifecycle
    prompt_required: true
    summary: "C26でlinked PRのmerged/default-branch/closing-reference evidenceとC27 pending worktree eventをreconcileし、cleanなdefault branch worktreeだけでtask status/completion_evidence/execution_contextsをatomic更新する"
  - id: R8-scheduled
    name: scheduled
    prompt_required: true
    summary: "configのinterval/owner/entry_pointとlast-reconciled時刻を読み、owner=claude_session_startならC25 SessionStart、owner=host_schedulerなら明示host invocationから同じC26 entry pointを冪等起動する"
combinators:
  - with-goal-seek
  - with-feedback-contract
goal_seek:
  activation_state: semantic_evaluator_started
  engine: inline
  fork: subagent
  max_loops: 5
completeness_exempt:
  - "manifest: goal_seek.engine=inline が未達 checklist から実行局面を都度選ぶため、固定 phase の workflow-manifest.json は適用外。停止条件と配線は本文 ## ゴールシーク実行を正本とする。"
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: "validate-graph-schema.py と gh-bridge.py で同期ペイロードを送信前検証し取込/反映の必須キー欠落が 0 件"
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: "同一状態を二回同期し 2 回目のGitHubからの取込/ローカルからの反映が 0 件で、両GitHub計画の converged が true になることを受入テストが確認する"
      verify_by: live-trial
    - id: OUT2
      loop_scope: outer
      text: "Issue は項目ごとの前回一致値から片側変更を反映し、双方変更は前回値と現値に結びついた手動確認が必要になる。前回一致値がない項目は updated_at が新しい側を採用し、同時刻は GitHub 値を表示して手動確認を待つ。前回一致値がない closed の task を GitHub が `REOPENED` と返したときは例外とし、時刻によらずローカル値を表示して手動確認を待つ。これらを受入テストが確認する"
      verify_by: test
    - id: OUT3
      loop_scope: outer
      text: "GitHub Issue が close/delete された場合、次回同期でローカルノードが物理削除されず tombstone/status 遷移 (open→closed 等) として双方向伝播されることを受入テストが確認する"
      verify_by: test
    - id: OUT4
      loop_scope: outer
      text: "--dry-run 指定時に GitHub 側への書込みが 0 件のまま反映予定差分のみがプレビューされることを受入テストが確認する (暴発防止)"
      verify_by: test
    - id: OUT5
      loop_scope: outer
      text: "手動確認フラグが立ったノードについて、確認結果を反映した後の再同期でフラグが解消されることを受入テストが確認する"
      verify_by: test
    - id: OUT6
      loop_scope: outer
      text: "同一Issue contentを同一Projectへ二回同期してもProject itemが重複せずitem_idが安定し、複数Project targetにはaliasごとに1 itemだけがlinkされる"
      verify_by: test
    - id: OUT7
      loop_scope: outer
      text: "Projects fieldのlocal/remote双方変更を3-way fixtureで検出して自動上書き0件・manual conflict 1件となり、片側変更だけはmappingどおり同期されsnapshotが更新される"
      verify_by: test
    - id: OUT8
      loop_scope: outer
      text: "permission/rate-limit/field削除/option rename/pagination/途中失敗fixtureでローカルtask promotionを維持し、初期投影の未完了writeをpending_retryに残し、通常同期は再観測・再計画で残りだけ再実行できる"
      verify_by: test
    - id: OUT9
      loop_scope: outer
      text: "PR closed未mergeではdone 0件、default branchへmergedかつpolicy充足時だけdoneとなり、feature worktreeではpending event、clean default worktreeでのみdurable task spec/graphが更新される"
      verify_by: test
artifact_delivery: artifact-delivery-v1
---

# run-dev-graph-sync

## Purpose & Output Contract

- 入力: C24/C11 検証済み local graph/config、last-synced snapshot、binding 別 remote state、任意の dry-run/confirmation。
- 出力: 3-way imports/exports/conflicts/tombstones/pending-retry plan、binding 別 linkage、更新済み snapshot receipt。
- 完了条件: binding ごとの mutation authority が一意で、同一状態の2回目 changes=0。GitHub の両計画は `converged=true` を確認する。done は default-branch merge evidence 満足時にだけ反映される。

local graph が正本。`tracker_binding=beads` は C28 の status/depends_on exact-set parity と push-only viewer mirror、`github` は C12 の Issue/Projects、`none` は external write なし。authority の混在は禁止で、検出したら拒否する。

C28 の永続 parity manifest は sync では作らない (`ready --graph` は同じ builder をメモリ内で使う)。manifest の作り直しは C16 (`run-dev-graph-schedule`) の手順が担い、C16 の `schedule-graph.py` が報告する stale もその手順で解く。C28 が `parity_manifest_missing` を報告した node は、作り直しても `beads_linkage` が無ければ manifest に入らない (manifest の receipt の `unlinked` に `reason: beads_linkage_absent` で残る)。そのときは C02 `build-graph-node.py link-beads` で linkage を `--dry-run` の後に直し、それから C16 の手順で作り直す。parity manifest を手書きせず、`source_graph_digest` だけを現在値へ書き換えない (execution-tracker-contract §10)。

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持ち、その `name` が `dev-graph` である祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。
- worker の起動は host-skill-path の読み替えに従う: Claude Code は `Agent` に name を、Grok は `spawn_subagent` に `<plugin名>:<name>` を渡し、Antigravity は同名 subagent を `invoke_subagent` で呼ぶ。Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` に解決済み root の `agents/<name>.md` 本文を渡す (`context_isolation: fork` の agent には `fork_turns="none"`)。どれも子の完了を待って最終応答を受け取る。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物またはremote mutation previewをmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方またはpreview receiptを提示してからaccept-as-is/diagnoseを記録する。accept-as-isはmutationを実行せずhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionおよびexternal mutation safety wrapperはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。actual mutationはcanonical preview→hook-confirm→authorize→execute wrapperだけを通し、release/exhaustiveは別の明示eventを必要とする。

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

## Protocol

1. schema と repo config を検証し、last-synced snapshot を base に 3-way plan を作る。GitHub 計画の `changes=0` は書込み予定がないことだけを示す。同期の完了は両計画の `converged=true` と snapshot の記録で判定し、`unresolved_count` が残る場合は計画の `next` に従って確認・競合解決・再取得を行う。
2. beads は `bd-bridge.py` だけを使う。GitHub mutation を併用しない。github は `gh-bridge.py --dry-run` preview 後だけ apply する。
   - beads の起票は `bd-bridge.py --op create --projection-manifest <path> --graph "$DEV_GRAPH_GRAPH" --repo-root "$DEV_GRAPH_ROOT"` で行い、`--dry-run` の preview の後に外部 mutation の guard を通して apply する。receipt の `feature_epic.id` と `parity[].{graph_node_id, bd_issue_id}` は、C02 `build-graph-node.py link-beads` (`--dry-run` の後に apply) で graph の `beads_linkage` に記録する。package member の linkage は graph だけに入るので、member の文書は `register-package.py materialize` で揃える。
   - 2回目の create は、manifest の feature と children の全件に記録した `bd_issue_id` を入れて流す (全件か0件のどちらかで、一部だけは拒否される)。manifest の linkage が外部の検索より優先されるので、起票直後で検索の index が古くても二重に起票しない。起票0件と `parity[]` の `edge_parity` で冪等を確かめる。
   - `bd-bridge.py --op ready --graph "$DEV_GRAPH_GRAPH" --repo-root "$DEV_GRAPH_ROOT"` で、正準の `build-parity-manifest.py` がメモリ内でlinkageから組み立てたprovenance付きの期待値と bd の status・`blocks` の parity が confirmed (`conflicts` が0件) であることを確かめる。`unmapped` は bd ready の候補のうち graph の linkage に無い issue で、Beads の DB を graph の外の作業と共有していれば出るので、0件を条件にしない (graph の node が `unmapped` に出ていないことを確かめる)。bd ready の候補は開いた blocker の無い issue だけなので、依存の鎖の後ろの node の parity は create の receipt の `parity[]` で確かめる。
   - ready の parity が対象に含めない閉じた issue や graph 外の参照は、読み取り専用の棚卸しで拾う。`lint-open-residue.py --repo-root "$DEV_GRAPH_ROOT" --graph "$DEV_GRAPH_GRAPH"` は graph・md・bd の status と `completion_evidence` の食い違いを返す。exit 2 のときは JSON の `violation_count` と `beads_axis` から、違反と Beads の読取不能をそれぞれ報告する。`bd-bridge.py --op orphan-audit --scan-refs --repo-root "$DEV_GRAPH_ROOT"` は repo config の `local_state.graph` と Beads を突合し、消えた node を指す issue を返す。`--scan-refs` により、ほかの ref にだけある node を `merge_pending` に分ける。検出事項の処分は利用者が決める。
3. Issue と Project field は項目ごとの前回一致値を基準にする。Issue の基準がない項目は updated_at で比較する (`REOPENED` の例外は下の Issue の計画を参照)。Status は local→Project 一方向で、remote Status を done authority にしない。exact-13 package member は内容を system-dev-planner が持ち C02 `update` が拒否するので、Issue も Project field も local 側を採り import しない。
   - Issue の計画は `diff-github-issues.py` が title と state の `issue_linkage.field_snapshot` を基準に作る。片側だけの変更を伝播し、双方の変更は基準値と現在値に束縛した決定を `--decisions` で受ける。初回同期で基準が無い項目は既存の時刻比較を使う。前回一致値がない closed の task を GitHub が `REOPENED` と返したときは例外とし、時刻によらずローカル値を表示して手動確認を待つ。両側で一致した項目は、ほかの未解決行があっても `link_input` を C02 `link-github` で記録する。取込がある場合は C02 `update` を先に行って再計画する。記録後に最新 revision の Issue 計画を Projects 側に渡す。GitHub が `REOPENED` と返した closed の task は、項目の比較で GitHub 側を採用したときに active に戻す。done・tombstoned の reopen は競合に残す。PR マージが必要なノードで `COMPLETED` の Issue close を取込む前に、C26 の PR 証跡を確認する。双方 closed で理由が `COMPLETED` に変わった場合も含む。
   - 読めない Issue は同じ計画が gh の失敗文で分ける。削除 (linked number が解決しない・HTTP 410) は `kind: remote-deleted` の import (C02 `update` の status=tombstoned) になり、当てた後の計画では `deleted_issues` (解決済み) に移って missing を残さず収束する。一時的な失敗 (rate limit・HTTP 429/5xx・timeout) は `missing_issues` の `action: retry`、権限・repository・HTTP 404 など削除と言い切れない失敗は `action: investigate` に残し、どちらも tombstone にしない。package member の削除は C02 が拒否するので `remote-deleted` の conflict (local-authority) に残す。
   - Projects field の計画は `diff-github-project-fields.py` (read-only) が `github_project_linkages[].field_snapshot` を base に作る。双方変更は自動上書きせず manual conflict。export は計画の `bridge_args` (型ごとの値か値を消す `--clear`) で gh-bridge `project-item-edit`、import は C02 `update` で反映し、計画し直して両側一致を観測した値だけを C02 `link-github` で snapshot に記録する。manual conflict は R6 の decision (conflict 行の base/local/remote を写したもの) を `--decisions` に渡したときだけ export/import に変わる。field の option や iteration に無い名前は書けないので `unsupported-export` の conflict に残る。その `cause` が manual 由来 (no-base/both-changed と decided-*) なら remote を採る decision (import) で、local-only/local-authority なら Project field に option/iteration を足す (次の計画で export になる) か local を戻すと解消する。
   - 順序は Issue が先。Projects の import も C02 `update` なので node の updated_at を進め、Issue の新旧比較を傾ける。Issue の計画を反映して計画し直し、その計画を `diff-github-project-fields.py --issue-plan` に渡す。Issue 側の差分、未保存の同期基準、確認フラグ、競合、取得失敗が残る node への Projects import は `held` に保留され、Issue 側が片付いた次の計画で import になる。`--issue-plan` が無ければ Issue linkage を持つ node の import はすべて保留、別の graph_revision で作った Issue の計画は拒否される。
4. close/delete は node 物理削除でなく tombstone/status transition。どちらも `diff-github-issues.py` の計画 (反映対象の close は status=closed、削除は status=tombstoned) を C02 `update` に渡して反映し、LLM が削除かどうかを判定しない。初期投影で一部の Project への反映が失敗した場合も local promotion を維持し、その alias を `pending_retry` にする。通常のフィールド反映で一部が失敗した場合は、各操作の適用・失敗・応答不明を記録し、Issue と Projects の現値を再取得してから残りだけを計画する。
   - `--retry-from` は C14 が書いた repo 内の投影レポートを指定する。 `build-github-projection.py --repo-root "$DEV_GRAPH_ROOT" --retry-from "$RETRY_REPORT" --dry-run` で失敗した node と alias の再実行を提示し、承認後は上記の mutation wrapper で実行する。書込み済み item は現在値を読み、目的値と異なる初期化フィールドだけを更新する。新しいレポートの linkage を C02 に記録し、未解決の行は次回の `--retry-from` に渡す。
5. `--reconcile-lifecycle` は C26 の `reconcile-github-lifecycle.py --mode drain-pending --repo-root "$DEV_GRAPH_ROOT"` で保留イベントと transaction を読み、各候補の graph node・repo・PR を束縛して `--mode check` または `--dry-run` で確認する。default branch の clean worktree で条件が揃い、実行を承認されたものを `--mode reconcile` に渡す。未merge、証跡不足、feature worktree の候補は保留する。

同一 state の二回目は changes=0。`--dry-run` は外部 write 0。report は imports/exports/conflicts/tombstones/pending_retry/project snapshots を返す。

## ゴールシーク実行

### ゴール (Goal)

tracker_binding別のauthorityに従いローカルtask graphとBeadsまたはGitHub Issues/PRを同期し、Projects Statusはローカルから一方向投影、merged evidenceとworktree eventはdefault branch側task仕様へ収束した状態になっている

### 目的・背景 (Why)

二重管理を防ぐため、task nodeをローカル正本、Beads/GitHubをbinding別の実行projectionとする。tracker_binding=beadsではC28経由でstatusだけでなくdepends_on edge集合もparity突合し、GitHub mirrorはbd github sync --push-onlyのviewer専用とする。tracker_binding=githubではC12がIssue/Projectsを管理するが、Projects Statusの逆流でPR merge authorityを迂回させない

### 完了チェックリスト

- [ ] 全 Issue/Project 差分が計画で片側変更・双方変更・取得不能などに分類され、比較に使った値を確認できる
- [ ] task ごとの mutation authority が beads/C28、github/C12、none の一経路だけである
- [ ] `tracker_binding=beads` の同期では、Protocol 2 の棚卸しの両方の JSON がそろい、`beads_axis: "resolved"` と `scanned_refs: true` が確認できる。両結果を利用者に示し、処分が必要な指摘への回答を progress に記録した
- [ ] `--dry-run` の local/Beads/GitHub/Projects write count が0である
- [ ] 双方変更は manual conflict、片側変更は mapping どおりの反映 receipt を持つ
- [ ] close/delete は graph_node_id を保持した tombstone/status transition になり、削除の tombstone を当てた後の再計画に missing_issues が残らない
- [ ] default-branch merge evidence を満たす場合だけ done となり、dirty/feature worktree event は pending に残る
- [ ] 同一状態の二回目 sync の imports/exports/Project item add が0件である

### ゴールシークループ

frontmatter の `goal_seek.engine: inline` / `fork: subagent` / `max_loops: 5` を実行契約とする。固定手順は使わず、未達 checklist と担当 `prompts/*.md` からその周回の操作を都度生成する。各周回で inner criterion を検証し、完了後は outer criterion の live trial/content review を最大 `feedback_contract.max_iterations=3` 周で評価する。

`engine: inline` では main context が未達 checklist の選択・停止判定・intermediate の記録を担う。`fork: subagent` では、下の配線で委譲する responsibility と独立検証を、Runtime root contract に従って分離 context で実行する。

### ゴールシーク配線

- 開始時に C24 `resolve-repo-context.py --mode write` の JSON receipt を得て、`repo_root` が `content_roots.repository` の realpath と一致する場合だけ `DEV_GRAPH_ROOT=<receipt.repo_root>`・`DEV_GRAPH_GRAPH=<receipt.local_state_paths.graph>` に固定する。cwd から再解決しない。
- 元のゴールを `$DEV_GRAPH_ROOT/eval-log/run-dev-graph-sync-goal-spec.json` へ、各 checklist の status/evidence を `$DEV_GRAPH_ROOT/eval-log/run-dev-graph-sync-progress.json` へ記録する。
- 未達 responsibility を担当する `prompts/<R-id>.md` を読み、分離 context に fork する。Beads 同期の差分処理後、独立 verifier の起動前に main context が Protocol 2 の棚卸しを担い、完了チェックリストに沿って結果の提示と処分回答の記録を行う。利用者に尋ねるのは判断が必要な境界に限る。
- 必須の独立 verifier は `dev-graph-sync-conflict-verifier` (`../../agents/dev-graph-sync-conflict-verifier.md`。plugin 経由の名前は `dev-graph:dev-graph-sync-conflict-verifier`、Codex の TOML の name は `dev_graph_sync_conflict_verifier`) である。各周回の sync plan/receipt、last-synced snapshot、local graph、linkage ledger と、Beads 同期では Protocol 2 の棚卸しの両方の JSON 出力を read-only の fork context に渡す。producer の推論や期待 verdict は渡さない。authority・3-way conflict・冪等性・tombstone/pending retry・edge parity の verdict が PASS でない周回は完了扱いにしない。
- 各周回末に `$DEV_GRAPH_ROOT/eval-log/run-dev-graph-sync-intermediate.jsonl` へ `original_goal`、`original_goal_hash`、`current_goal_snapshot`、`delta_from_original`、`merged_directive_for_next`、`drift_signal` を append-only で記録する。次周回は直前の `merged_directive_for_next` を必須入力にする。
- 5周到達時に未達が残れば完了扱いせず、progress と blocker を親へ handoff する。内ループは、全 checklist と inner criterion (`IN1`) が PASS のときだけ完了する。skill の完了は、そのうえで外ループの outer criterion (`OUT1`-`OUT9`) と content-review も PASS になったときとする。

### ゴールシーク検証

各周回後に次の検査を実行し、中間成果物の欠落・goal drift・hash 不一致を fail-closed にする。

```bash
python3 - "$DEV_GRAPH_ROOT/eval-log/run-dev-graph-sync-goal-spec.json" "$DEV_GRAPH_ROOT/eval-log/run-dev-graph-sync-intermediate.jsonl" <<'PY'
import hashlib, json, sys
goal = json.load(open(sys.argv[1], encoding='utf-8'))
rows = [json.loads(line) for line in open(sys.argv[2], encoding='utf-8') if line.strip()]
required_keys = {'original_goal','original_goal_hash','current_goal_snapshot','delta_from_original','merged_directive_for_next','drift_signal'}
expected = hashlib.sha256(goal['original_goal'].encode('utf-8')).hexdigest()
assert rows, 'intermediate.jsonl is empty'
for row in rows:
    assert required_keys <= row.keys(), required_keys - row.keys()
    assert row['original_goal'] == goal['original_goal']
    assert row['original_goal_hash'] == expected
PY
```

## Criteria acceptance

- `criteria:IN1`: `validate-graph-schema.py` と `gh-bridge.py` の送信前検証で必須キー欠落が0件である。
- `criteria:OUT1`: 同一状態を二回同期し、2回目のimports/exportsは`changes=0`、両GitHub計画は`converged=true`になる。
- `criteria:OUT2`: Issue の項目ごとの前回一致値で片側変更を反映し、双方変更は前回一致値と両側の現在値に結びついた手動確認に残す。前回一致値がない項目は `updated_at` が新しい側を採用する。同時刻は GitHub 値を表示して手動確認を待つ。前回一致値がない closed の task を GitHub が `REOPENED` と返したときは例外とし、時刻によらずローカル値を表示して手動確認を待つ。
- `criteria:OUT3`: close/deleteは物理削除せず`tombstone/status`遷移として反映する。削除は`diff-github-issues.py`がC02 `update`のstatus=tombstoned計画にし、当てた後の再計画は`missing_issues`0件で`converged=true`になる。rate limitや5xxは`retry`に残してtombstoneにしない。
- `criteria:OUT4`: `--dry-run`ではGitHub/Beadsを含む外部write 0件である。
- `criteria:OUT5`: 手動確認フラグは確認結果を適用した再同期で解消する。
- `criteria:OUT6`: Project itemは重複0件でitem IDが安定し、aliasごとに1 itemだけを保持する。
- `criteria:OUT7`: Project fieldの双方変更は3-way snapshotでmanual conflict、片側変更だけを同期してsnapshotを更新する。
- `criteria:OUT8`: permission、rate-limit、field削除、option rename、pagination、途中失敗でもlocal task promotionを維持し、初期投影は未完了操作を `pending_retry` に残し、通常同期は現値の再観測と再計画で未反映操作だけを再実行する。
- `criteria:OUT9`: PR closed未mergeはdoneにせず、default branch mergeだけを採用し、feature worktreeではpending eventへ送る。durable task spec/graph更新はclean default worktreeだけで行う。

## Gotchas

- `beads/github/none` の mutation authority を同一 node で混ぜない。Beads の GitHub mirror は push-only viewer に限定する。
- Project Status の remote 変更を local done authority として逆流させない。
- close/delete を物理削除に変換せず、`tombstone/status` transition として保存する。
- `--dry-run` では local/Beads/GitHub/Projects write をすべて0にする。
- 部分的な remote 失敗でも local promotion を維持する。初期投影は `pending_retry` を再試行し、通常同期は新しい plan を作る。
