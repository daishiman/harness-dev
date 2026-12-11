---
name: run-elegant-review
description: 新規/更新Skillの設計eleganceを多角的思考法と4条件で検証したいとき、量産パッケージの品質ゲートとして使いたいときに起動する。
disable-model-invocation: false
user-invocable: true
argument-hint: "<target-type> <target-path> [--scope skill|plugin|repo] [--dry-run]"
arguments: [target_type, target_path, scope_mode, dry_run]
allowed-tools:
  - Read
  - Write
  - Edit
  - Grep
  - Glob
  - Bash(python3 *)
  - Bash(git diff *)
  - Skill
  - Agent
kind: run
combinators: [with-goal-seek, with-feedback-contract]
prefix: run
effect: local-artifact
goal_seek:
  activation_state: semantic_evaluator_started
  engine: task-graph
  engine_profile: checklist-graph
  full_task_spec_graph: false
  max_loops: 12
  fork: agent-team
owner: team-platform
since: 2026-05-18
version: 0.1.0  # version=配布 semver / spec_version=仕様世代タグ (定義は workflow-manifest.json _comment 参照)
manifest: workflow-manifest.json
spec_version: "2.0"
responsibility_refs:
  - prompts/R1-phase1-reset.md
  - prompts/R2-phase2-parallel.md
  - prompts/R3-phase3-execute.md
subagent_refs:
  - elegant-reset-observer
  - elegant-logical-structural-analyst
  - elegant-meta-divergent-analyst
  - elegant-system-strategic-analyst
  - elegant-improvement-executor
schema_refs:
  - schemas/finding.schema.json       # 単数 finding (機械観測 signal: contradiction/omission/inconsistency/dependency_break/smell)
  - schemas/findings.schema.json      # 集約 wrapper (paradigm_findings[] + variable_abstraction + four_conditions)。issues.severity は運用ラベル low/medium/high/critical で finding.schema.json と責務分割 (G2)
  - schemas/phase-output.schema.json
  - schemas/verdict.schema.json
rubric_refs:
  - ref-skill-design-rubric
  - references/4-conditions.json        # 4 条件の唯一正本
reference_refs:
  - references/30-paradigms-full.md
  - references/thought-methods.yaml
  - references/agent-roles.md
  - references/orchestration-flow.md
  - references/convergence-policy.json
  - references/amplified-patterns.json
  - references/variable-template-contract.md
  - references/observable-emit-examples.md
  - ../run-build-skill/references/verification-obligation-protocol.md
script_refs:
  - scripts/build-paradigm-scorecard.py
  - scripts/validate-paradigm-coverage.py
  - scripts/emit-observable.py
  - ../run-build-skill/templates/task-graph-engine/scripts/extract-ready-set-from-checklist.py
  - ../run-build-skill/templates/task-graph-engine/scripts/build-self-reflection-entry.py
  - ../run-build-skill/templates/task-graph-engine/scripts/extract-capability-dependency-graph.py
  - ../run-build-skill/templates/task-graph-engine/scripts/build-capability-graph-knowledge-entry.py
  - scripts/build-verdict.py
  - scripts/build-review-report.py
  - scripts/validate_phase_order.py
  - scripts/sync-content-review-sha.py
merge_strategy: deep-merge
conflict_policy: most-specific-wins
source: doc/ClaudeCodeスキルの設計書/09-evaluation-orchestration.md
source_refs:
  - doc/ClaudeCodeスキルの設計書/09-evaluation-orchestration.md
  - doc/ClaudeCodeスキルの設計書/17-agent-teams-reference.md
  - doc/ClaudeCodeスキルの設計書/25-meta-skill-runbook.md
  - doc/ClaudeCodeスキルの設計書/26-meta-skill-dogfooding.md
  - doc/ClaudeCodeスキルの設計書/30-paradigm-analogy-map.md
  - doc/ClaudeCodeスキルの設計書/35-meta-harness-feedback-loop.md
  - doc/ClaudeCodeスキルの設計書/36-plugin-package-harness-contract.md
source-tier: internal
last-audited: 2026-05-23
audit-trigger: quarterly
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: 1周回内で30思考法すべてを対象に当て used が正本30名称と一意一致、skipped_with_reason が空である。効く所見が無い思考法は issues を空にし observations に所見なしの根拠を書く
      verify_by: script
      derived_from: [CL-2]
    - id: IN2
      loop_scope: inner
      text: 各 SubAgent が出力する findings.json が集約スキーマを通過し issues[].severity が優先度列挙、condition_signal が4条件 signal 列挙に収まる
      verify_by: lint
      derived_from: [CL-7]
    - id: OUT1
      loop_scope: outer
      text: 矛盾なし 漏れなし 整合性あり 依存関係整合の4条件が全 PASS かつ未達時は force_pass せず human_review へ差し戻す
      verify_by: elegant-review
      derived_from: [CL-3, CL-4, CL-5, CL-6, CL-9]
    - id: OUT2
      loop_scope: outer
      text: 改善案の承認を同一 context が行わず別 SubAgent または人間が独立採点する proposer 非イコール approver を満たす
      verify_by: evaluator
      derived_from: [CL-8]
artifact_delivery: artifact-delivery-v1
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。


# run-elegant-review (v2)

> **Reading Order**: (1) Purpose & Output Contract → (2) ゴールシーク実行 → (3) 入出力契約 (役割直交・入力・出力・完了条件) → (4) 30 思考法カタログ → (5) 検証 4 条件 → (6) 実行フロー (Phase 1→2→3) → (7) Gotchas。初見は (1)(2)(5) で全体像が掴める。

## Purpose & Output Contract

新規/更新 Skill・rubric 改訂・アーキテクチャ提案・量産 plugin package を 30 思考法で検証し 4 条件を全 PASS まで改善する（詳細はゴールシーク実行節）。**v2 位置づけ**: 25 章 §runbook の **Step 5.5**（PKG check と assign-skill-design-evaluator の中間）= 「**設計 elegance lint**」。契約適合・規範採点と責務直交。

**出力契約**: `eval-log/<plugin>/<skill>/elegant-review/<run-id>/` に `findings.json`（`schemas/findings.schema.json`）・`verdict.json`（`scripts/build-verdict.py` で `findings.json` から導出）・`review-<scope_mode>.md` を残す（詳細は入出力契約節）。

**禁則**: Phase 1/2 は read-only / 自己承認禁止（proposer ≠ approver）/ 再評価の上限 (`max_iterations`) 到達時の force_pass 禁止 / `verdict.json` の手書き禁止 / `commit_authorized=true` の明示なしに commit しない。

## ゴールシーク実行

固定手順は書かず、ゴール+チェックリストへ向け都度手順を生成・反復する。正本: `../run-build-skill/references/goal-seek-paradigm.md`。

### ゴール (Goal)

対象（Skill / rubric 改訂 / アーキテクチャ提案 / plugin package）が 30 思考法で多角的に検証され、4 条件（矛盾なし / 漏れなし / 整合性あり / 依存関係整合）が全て PASS、または 再評価の上限 (`max_iterations`) 到達で `status: incomplete` + human_review 必須として findings.json / verdict / レポートが eval-log に保存された状態になっている。

### 目的・背景 (Why)

25章 §runbook Step 5.5（設計 elegance lint）として、契約適合（PKG check）・規範採点（rubric evaluator）と直交する「設計の elegance」を保証するため。固定手順では実行時文脈に脆く、未達条件に応じた手順生成が頑健。

### 完了チェックリスト (Checklist)

- [ ] Phase 1 思考リセットを経由し `shared_state.md`（200字以内）を生成した <!-- CL-1 exempt: 工程順序項目。validate-paradigm-coverage.py --phase-order が機械検査 -->
- [ ] `thought_method_coverage.used` が正本30名称と一意一致し、`skipped_with_reason == []`（省略禁止） <!-- CL-2 -->
- [ ] `fail_counts.contradiction == 0`（矛盾なし） <!-- CL-3 -->
- [ ] `fail_counts.omission == 0`（漏れなし） <!-- CL-4 -->
- [ ] `fail_counts.inconsistency == 0`（整合性あり） <!-- CL-5 -->
- [ ] `fail_counts.dependency_break == 0`（依存関係整合） <!-- CL-6 -->
- [ ] `findings.json` が `schemas/findings.schema.json` を通過する <!-- CL-7 -->
- [ ] proposer ≠ approver を満たす（自己承認禁止、別 SubAgent or 人間が承認） <!-- CL-8 -->
- [ ] 4 条件が PASS しないまま再評価の上限 (`content_review_outer_reeval.max_iterations`) に達したときは `status: incomplete` + force_pass 禁止で human_review へ差し戻した <!-- CL-9 -->

### ゴールシークループ

正本 6 ステップ（現状評価→手順生成→実行→検証→Anchor Step→反復）に従う。周回の上限は下の「ゴールシーク配線（task-graph 変種）」節に従う。固有差分: ループ本体は Phase 1→2→3 を回し、各 Phase の担当 SubAgent を context fork で起動する（親へは最終成果物 + handoff のみ返す。Phase 3 の executor は 1 worker の直列）。Phase 1/2 は read-only、write は Phase 3 限定。判定は `scripts/validate-paradigm-coverage.py` で機械実行。下記 Phase 群は順序固定の手順ではなく、未達条件を埋める局面カタログとして都度選ぶ。

### ゴールシーク配線（task-graph 変種）

`semantic_evaluator_started` 後だけ task-graph を使う。`workflow-manifest.json` の `phase1-reset → phase2-parallel → phase3-execute` と最終検証を `eval-log/run-elegant-review-progress.json` の checklist へ射影し、`dependsOn` を `depends_on` として保つ。別の task-graph 状態は作らない。

`goal_seek.max_loops=12` は 1 周回 1 checklist item の消費上限であり、実行回数の規定値ではない。4 条件の改善→再評価は `references/convergence-policy.json` の `content_review_outer_reeval.max_iterations=3` を正本とし、PASS 時は残りの task-graph 予算を消費せず終了する。

engine の 4 script は同じ plugin の正本 `../run-build-skill/templates/task-graph-engine/scripts/` を skill 相対で呼び、この skill の `scripts/` に写しを置かない。

- 各周回冒頭で `../run-build-skill/templates/task-graph-engine/scripts/extract-ready-set-from-checklist.py eval-log/run-elegant-review-progress.json` を実行し、ready 集合の最小 id だけを選ぶ。Phase 2 選択後に 3 分析者を Agent Team へ read-only で fan-out し、3 成果の fan-in 後に done にする。Phase 3 のみ write ownership を持つ。
- 4 条件 FAIL で反復できる場合だけ `../run-build-skill/templates/task-graph-engine/scripts/build-self-reflection-entry.py` で次反復の分析 / 改善 / 検証を直前検証依存の sink として追記する。未知 `depends_on` と cycle は exit 1 で拒否し、追記 item が done になるまで self-reflect 完了 gate を閉じる。
- 各周回の `eval-log/run-elegant-review-intermediate.jsonl` に `ready_set` / `selected_item` / `original_goal` / `merged_directive_for_next` を追記する。`selected_item` は `ready_set` の最小 id と一致し、全依存が過去周回で done であることを検証する。トレース不在は依存順消費違反として fail-closed にする。
- アンカー検証は `required_keys` と `original_goal_hash` を読み、`hashlib.sha256` で不変を確認する。着手前に `../run-build-skill/templates/task-graph-engine/scripts/extract-capability-dependency-graph.py` で参照切れを検査し、再利用価値のある依存判断だけを `../run-build-skill/templates/task-graph-engine/scripts/build-capability-graph-knowledge-entry.py` で dependency graph knowledge へ記録する。

各周回の記録後と完了宣言前に次を実行する。この mode が progress / intermediate 不在、ready 集合の再計算不一致、最小 id 以外の選択、未 done 依存の先行、dangling / cycle、done 証跡漏れ、completed 時の未完了残存、`max_loops` bound 不足を exit 1 にする。

```bash
python3 scripts/validate-paradigm-coverage.py --task-graph-trace \
  eval-log/run-elegant-review-progress.json \
  eval-log/run-elegant-review-intermediate.jsonl
```

---

## 入出力契約

### 役割直交（Step 5 / 5.5 / 6）

| Step | 役割 | 担当 skill |
|---|---|---|
| 5 | **契約適合**: PKG-001〜015 機械検査 | `run-plugin-package-check` |
| 5.5 | **設計 elegance**: 30 思考法 × 4 条件 lint | **本 skill** |
| 6 | **規範採点**: rubric 適合度 | `assign-skill-design-evaluator` |

dedup matrix と衝突時優先順位 (契約 > elegance > rubric) は `plugins/harness-creator/references/orchestrate-gate-pattern.md` に外出し (G9 resource-map 経由 lazy load)。

### 入力（v2 必須化）

```yaml
target:
  plugin: "harness-creator"                # plugin 名（kebab-case）
  skill: "run-skill-rename"              # skill 名（kebab-case）
  scope_mode: "skill"                    # {skill, plugin, repo} 閉列挙
context:
  build_log: "eval-log/.../build-XXX.json"   # run-build-skill 直後の生成ログ
  related_skills: []                      # 横断検証する関連 skill
options:
  dry_run: false                          # true なら write を禁止
  commit_authorized: false                # true を明示した時だけ git commit 可。既定は patch まで
```

`target.plugin` / `target.skill` / `target.scope_mode` は全て必須。`target_path` だけの後方互換呼出も `argument-hint` 経由で受理するが、内部で `target` 構造体に正規化する。改善→再評価の上限は入力で変えない（正本は `references/convergence-policy.json` の `loop_bounds.content_review_outer_reeval`）。

### 出力（v2 schema 固定）

- `findings.json` — `schemas/findings.schema.json` 準拠の集約 object。各 `paradigm_findings[]` が 30 思考法のいずれかに対応
- `thought_method_coverage` — `{used: [], skipped_with_reason: [], total: 30}`
- `verdict` — `{矛盾なし: PASS|FAIL, 漏れなし: PASS|FAIL, 整合性あり: PASS|FAIL, 依存関係整合: PASS|FAIL}`
- `review-<scope_mode>.md` — 人間可読レポート
- `eval-log/<plugin>/<skill>/elegant-review/<run-id>/` — 27 章 §3.1 規約準拠の保存先。`<plugin>` / `<skill>` は**実行主体ではなくレビュー対象**を指す。`scope_mode=repo` は対象が単一 skill に定まらないため **`<skill>` セグメントを省略**し `eval-log/<plugin>/elegant-review/<run-id>/` とする（`verdict.json` の `skill` には代表 skill を記録する）。`<plugin>` は finding 数が最多の plugin を代表として選ぶ
- 改善結果 — `auto_fixable=true` は選択済み改善として最小パッチを適用し、`auto_fixable=false` は提案に留める。git commit は `commit_authorized=true` の明示時だけ、PR はユーザーが明示依頼した場合だけ後続工程で行う

### 完了条件（4 条件 → 観測 signal）

各条件の PASS signal は上記ゴールシーク Checklist（`fail_counts.<signal> == 0`）と下記「検証 4 条件」テーブルを正本とする。`issues[].severity` は low/medium/high/critical の優先度、`condition_signal` は contradiction/omission/inconsistency/dependency_break/smell の機械観測 signal として分離する。`smell` は警告枠（PASS を妨げない）。`condition`（C1-C4 の 4 値）と `condition_signal`（smell を含む 5 値）は濃度が一致しないため、**`condition_signal=smell` の issue は `condition` を持たない**（schema 上も required から外してある）。smell 以外は `contradiction→C1 / omission→C2 / inconsistency→C3 / dependency_break→C4` の対応を守る。判定は `scripts/validate-paradigm-coverage.py` と `verdict.json` で機械実行する。`verdict.json` は手書きせず `python3 scripts/build-verdict.py --findings <log_dir>/findings.json --verdict <log_dir>/verdict.json` で `findings.json` から導出する。`verdict.status` は `findings.run_status` の転記で、orchestrator が導出前に `references/convergence-policy.json` の `halt_conditions` で発火した条件の `status` (converged→`complete` / diverged→`human_escalate` / max_iterations_reached→`incomplete`) を写す（executor の `convergence_status` からは complete→`complete`、diverging・human_escalate→`human_escalate`、in_progress・incomplete→`incomplete`）。4 条件に FAIL が残るのに `run_status=complete` なら `build-verdict.py` は書かずに exit 2 で止まる。drift の検出は CI の `--phase-order eval-log` が `build-verdict.py` の `derive()` を再利用して行う（`build-verdict.py --check` は手元確認用）。

対応検査の遡及免除には**終了条件がある**: run ディレクトリ名 `run-YYYYMMDD-*` の日付が `STRICT_SIGNAL_FROM`（値は `scripts/validate_phase_order.py` の定数が正本）以降なら error、それより前および日付を読めない run は WARN 止まり。`--strict-signal` を明示すれば、単一ファイル mode（Phase 3 完了判定の `--strict-signal <log_dir>/findings.json`）と `--phase-order` のどちらでも日付に関わらず error になる。CI（`--phase-order eval-log`）はこの日付境界で自動的に新規 run だけを縛るため旗を付けない。**終了条件のない免除は検査を恒久的に骨抜きにする**ため、tolerant 契約を足すときは必ず解除条件を同時に定めること。

---

## 30 思考法カタログ（v2 配分均衡化）

`references/thought-methods.yaml` を機械可読正本とする。本文は早見表のみ。

| カテゴリ | 配分 | 思考法 | 担当 SubAgent |
|---|---|---|---|
| 論理分析系 (5) | A2 | 批判的 / 演繹 / 帰納 / アブダクション / 垂直 | `elegant-logical-structural-analyst` |
| 構造分解系 (4) | A2 | 要素分解 / MECE / 2 軸 / プロセス | 同上 |
| メタ抽象系 (3) | A3 | メタ / 抽象化 / ダブル・ループ | `elegant-meta-divergent-analyst` |
| 発想拡張系 (6) | A3 | ブレインストーミング / 水平 / 逆説 / 類推 / if / 素人 | 同上 |
| システム系 (3) | A4 | システム / 因果関係 / 因果ループ | `elegant-system-strategic-analyst` |
| 戦略価値系 (4) | A4 | トレードオン / プラスサム / 価値提案 / 戦略的 | 同上 |
| 問題解決系 (5) | A4 | why / 改善 / 仮説 / 論点 / KJ 法 | 同上 |

**配分**: A2=論理5+構造4=9 / A3=メタ3+発想6=9 / A4=system3+戦略4+problem5=12。why 思考は `G-problem` として A4 が担当する。

CONST_002（30 種全使用）は緩和しない。全30種を対象に当て、`used` は30件一意、`skipped_with_reason` は空でなければならない。当てたうえで効く所見が無い思考法も `paradigm_findings[]` の 1 件として出し、`issues: []` にして、`observations` に「所見なし」とその根拠（どこを見て、なぜ効かなかったか）を書く。この形は schema と `validate-paradigm-coverage.py` を通る。所見なしは skip（当てなかった）とは別物である。件数を埋めるために issue を作らない。

---

## 検証 4 条件

| # | 条件 | condition_signal | 検査手法 |
|---|------|---|------|
| C1 | 矛盾なし (Consistency) | `contradiction` | claim graph で contradiction edge 検出 |
| C2 | 漏れなし (Completeness) | `omission` | required-element checklist 全件 PASS |
| C3 | 整合性あり (Coherence) | `inconsistency` | rubric_refs / 上位仕様との diff violation=0 |
| C4 | 依存関係整合 (Dependency) | `dependency_break` | DAG topological sort 成立 |

警告枠: `smell`（PASS を妨げない、改善示唆）。

---

## 実行フロー（v2 各フェーズ 4 項目明示）

`workflow-manifest.json` が正本。各フェーズは **入力 / 出力 / 完了判定 signal / 失敗時アクション** の 4 項目を必ず明示（D5）。

### Phase 1: 思考リセット（必須経由、スキップ不可 C3）

- **担当**: `elegant-reset-observer`（SubAgent 分離で context fork 強制、A2）
- **入力**: `target` 構造体
- **3 ステップ操作**（A2 実行可能化）:
  1. 先行 context 要約 → `shared_state.md` に 200 字以内で保存
  2. 明示破棄宣言 → SubAgent 内で「親 context を以降参照しない」宣言を発話
  3. 対象再読込 → `target.plugin` / `target.skill` の全関連ファイルを fresh で Read
- **出力**: SubAgent は `raw_observations` JSON payload と `shared_state` 本文を返す。orchestrator が run directory の `raw_observations.json` / `shared_state.md` へ atomic materialize する（single-writer）
- **完了判定 signal**: `shared_state.md` 存在 + 全関連ファイル列挙完了
- **失敗時アクション**: abort（リセット失敗は致命的）

### Phase 2: 並列多角的分析（3 SubAgent ファンアウト）

- **担当**: `elegant-logical-structural-analyst` + `elegant-meta-divergent-analyst` + `elegant-system-strategic-analyst`（並列）
- **入力**: `shared_state.md` + 担当思考法サブセット
- **出力**: 各 SubAgent は 9 / 9 / 12 件の JSON payload を返す。orchestrator が同一 run directory の `findings-phase2-{logical,meta,system}.json` へ atomic materialize し、`findings.json` を集約する（single-writer）
- **完了判定 signal**: 3 SubAgent 完了 + `thought_method_coverage.used` が30件一意で正本と一致 + `skipped_with_reason == []`
- **失敗時アクション**: 1 SubAgent でも失敗・欠落なら Phase 3 へ進まず、最大3反復内で該当 lane を再実行

### Phase 3: 改善実行（ファンイン）

- **担当**: `elegant-improvement-executor`（必要時 `delegate-codex-skill-review` へ委譲、B5）
- **入力**: Phase 2 全 SubAgent の findings 集約と `selected_finding_ids`。orchestrator は `dry_run=false` のときだけ `auto_fixable=true` の issue の `id`（旧形式は `finding_id`）を渡す。`id` と `auto_fixable` は Phase 2 の分析者が付ける（`prompts/R2-phase2-parallel.md` の 2.4）。ID が未確定の issue と、`auto_fixable` の無い issue（false と読む）は提案に留める。`dry_run=true` のときは空配列を渡す
- **操作**: 依存 DAG 生成（B3, `paradigm_findings[].issues[].location + depends_on` から自動構築）→ 優先順位決定（`issues[].severity`: critical > high > medium > low）→ orchestrator が executor を 1 worker だけ起動し、executor は依存 DAG の順に単独直列で適用する（分割・fan-out・再帰起動をしない。正本は `agents/elegant-improvement-executor.md` の「6.2 並列性」）→ `dry_run=false` かつ `auto_fixable=true` のみ最小パッチ適用 / それ以外は提案のみ → 4 条件再検証（上限は `references/convergence-policy.json` の `content_review_outer_reeval.max_iterations`）。run成果物の materialize は orchestrator だけが行い、git commit は `commit_authorized=true` の明示時だけ行う
- **出力**: `schemas/findings.schema.json` 準拠の `findings.json` 最終版 + `review-<scope_mode>.md`
- **完了判定 signal**: 4 条件 PASS（contradiction/omission/inconsistency/dependency_break 全て 0 件）
- **失敗時アクション**:
  - 再評価の上限 (`content_review_outer_reeval.max_iterations`) 到達 → `status: incomplete`、`human_review` 必須、force_pass 禁止
  - 改善後に 4 条件悪化 → 当該反復で適用した hunk だけを戻し、先行するユーザー差分には触れない（B7）

### Codex 委譲判定基準（B5）

次のいずれかで `delegate-codex-skill-review` SubAgent へ委譲（**Phase 3 限定**、Phase 1/2 中は禁止＝context 再汚染 C2）: 変更行数 > 50 / テスト変更含む（`tests/` `*_test.py` `*.spec.*`）/ 複数ファイル横断（`paradigm_findings[].issues[].location` の unique file 数 > 3）。Codex CLI が無い環境 (`delegate-codex-skill-review` の `check-codex-installed.py` が exit 2) では委譲せず `elegant-improvement-executor` だけで Phase 3 を進め、委譲を見送ったことを `open_issues` に残す。

---

## 副作用境界 / ロールバック（B7）

- **Phase 1 / Phase 2 は read-only**: 対象を編集しない
- **Phase 3 のみ対象 write 可**: `dry_run=false` の場合に限り、集約済み findings に紐づく最小パッチを適用する。改善前に `git diff --binary` の出力を `eval-log/<plugin>/<skill>/elegant-review/<run-id>/pre-phase3.patch` として記録する
- **改善後に 4 条件悪化を検出**: `pre-phase3.patch` を根拠に当該反復の changed hunk だけを逆適用する。git revert / stash / reset は使わず、既存ユーザー dirty state を不変に保つ。commit 済みの場合も自動 `git revert` はせず orchestrator へ rollback 案を返す
- **`dry_run=true`**: 対象ファイルの Edit / Write と commit / PR を禁止し、評価成果の eval-log への保存だけを許可する

## proposer ≠ approver（C4、23 章準拠）

本 skill の改善内容を「同じ context」が承認することを禁止。承認経路は次のいずれか：
- 別 SubAgent の `assign-skill-design-evaluator` による独立採点
- `governance-params.json: solo_operator_mode=false` の場合は人間レビュー必須
- `solo_operator_mode=true` でも自己承認は不可（必ず別 SubAgent context）

## 35 章 observable 配線（B8）

**trigger**: 4 条件のいずれかが FAIL、または `safety_valve_fired=true` の場合に emit (workflow-manifest.json `observable.trigger` と論理同一)。`scripts/emit-observable.py` が `.claude/logs/meta-harness.jsonl` に `elegant_review_4condition_failed` event を 1 行 append する。emit 呼出は `phases[phase3-execute].steps.step6` (always 実行) に一本化済 (G3, append-only jsonl 重複防止)。

emit event の具体例 (4 条件 FAIL / safety_valve_fired=true 双方) は `references/observable-emit-examples.md` を参照。`examples/safety-valve-fired-verdict.json` を `emit-observable.py --dry-run` に与えれば生成 event を確認できる。

35 章 `pkg_check_failed` と並走し、collect → classify → improve の閉ループを成立させる。

---

## 収束ループ設計（解像度 3 層 + 両輪フィードバック + 安全弁）

詳細は `references/convergence-policy.json` 参照。

| 層 | 出力 | 用途 |
|---|---|---|
| L1 | C1-C4 の PASS/FAIL (4bit) | 最終判定 |
| L2 | 各 C 条件・各思考法のスコア (0.0-1.0) | 周回内精緻評価 |
| L3 | 周回間 Δベクトル（正/負両方向） | 収束兆候検出 |

### 両輪フィードバック

- **負のフィードバック (Detector)**: C1-C4 違反検出 → 修正パッチ
- **正のフィードバック (Amplifier)**: 良パターン → `amplified-patterns.json` に蓄積 → 横展開

### 停止条件

1. **収束完了** (`Δneg < 0.10 AND Δpos < 0.10` かつ 4 条件 PASS): `status: complete`
2. **停滞** (`Δneg < 0.10 AND Δpos < 0.10` だが 4 条件に FAIL が残る): `status: incomplete`・force_pass 禁止・`human_review` 必須
3. **発散** (`Δneg 2周連続増加`): `status: human_escalate`
4. **安全弁発火** (policy の `halt_conditions.max_iterations_reached`: `iteration_count >= max_iterations`): `status: incomplete`・force_pass 禁止・`human_review` 必須

---

## Gotchas

1. **30 思考法すべて省略禁止**: `scripts/validate-paradigm-coverage.py` が `used` の30件一意・正本一致と `skipped_with_reason == []` を機械検証。欠落・重複・skip で exit 1。所見なし（`issues: []`）は欠落ではない（記録の形は「30 思考法カタログ」の CONST_002 の段落）
2. **`condition` と `condition_signal` の二重帳簿を作らない**: smell に C1 等の便宜値を入れると `fail_counts` と `issues[].condition` の集計が恒常的にずれる。smell は `condition` を省略する。Phase 3 完了判定は `python3 scripts/validate-paradigm-coverage.py --strict-signal <log_dir>/findings.json` で実行し、便宜値を error にする
3. **Phase 1 必須経由（C3）**: スキップ不可。リセット未経由のレビューは C2/C3 が偽陽性 PASS する
4. **Goodhart の罠**: score 最大化のために本質を歪めない
5. **Phase 2 並列前提**: 3 SubAgent は互いの中間結果を参照しない（独立性確保、SubAgent context 分離で強制）
6. **proposer ≠ approver（C4、23 章）**: 自己承認禁止
7. **Codex 委譲は Phase 3 限定（C2）**: Phase 1/2 で委譲すると context 再汚染
8. **`auto_fixable` 安易フラグ禁止**: 単純な path 修正・chmod 等のみ true。意味変更を伴う修正は必ず false
9. **`shared_state.md` は 200 字制限**: Phase 1 → 2 ファンアウト時に context 肥大を防ぐ
10. **PKG check 結果との衝突**: PKG-006（hook 整合）と本 skill の dependency_break が同一 finding を出す可能性。location が同じなら PKG check 側を優先（契約 > elegance）
11. **safety_valve_fired を成功扱いにしない**: 再評価の上限 (`max_iterations`) 到達は failure。35 章 observable が必ず emit される

---

## Additional Resources

- 正本一覧は frontmatter (`reference_refs` / `schema_refs` / `script_refs` / `source_refs`) と `references/resource-map.yaml` (schemas / scripts / examples / related_skills / source_docs § ポインタ含む read_when 付き索引) を参照。
- 30 思考法の 1-2 行適用テンプレは `references/thought-methods.yaml` に外部化 (D2、本文再掲せず SubAgent 起動時に該当カテゴリを引用渡し)。
