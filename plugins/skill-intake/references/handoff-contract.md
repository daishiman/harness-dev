---
name: handoff-contract
description: intake.json の正本参照、下流への recommendation-only handoff、将来の決定論射影に使う論理マッピング
type: reference
---

# ハンドオフ契約 JSON Schema

最終出力 `intake.json` の契約。**スキーマ正本は `references/intake.schema.json` (schema_version 2.0.0, `sections` 12 章構造)** であり、本ファイルは配置規約と下流への推奨境界を定める。現行 `run-build-skill` は `--intake-json` を受け取らず、`intake.json` の12章を `skill-brief.json` へ直接射影する runtime も持たない。したがって mode A-E は `next-action.json` と構想要約・公開済み Notion URLを提示して停止し、ユーザーが別アクションとして `run-build-skill` の作成 を開始する **recommendation-only-v1** が実行契約である。以下の表は将来 converter を追加するときの論理マッピングであり、現行 runtime の自動消費を主張しない。

## ファイル配置

```
output/<skill-name-hint>/
├── intake.md            # 人間用・正本
├── intake.json          # harness-creator / plugin-dev-planner 用・副本（references/intake.schema.json 準拠）
├── notion-url.txt       # 公開後の Notion URL
├── notion-blocks.json   # dry-run 用 Notion ブロック JSON
└── self-update.json     # question-bank への追記候補
```

Slack ログは本スキルのスコープ外（差別化済み）。

## JSON Schema (正本参照)

intake.json の正規スキーマは **`references/intake.schema.json` (schema_version 2.0.0, `sections` 12 章構造) を唯一の正本**とする。本ファイルへのスキーマ複製 (インライン写し) は禁止する (cross-boundary 複製禁止 invariant)。実形状の例は `fixtures/example-team-onboarding/intake.json` / `fixtures/example-data-quality-survey/intake.json` を参照する。

- ルート必須: `schema_version` (const `"2.0.0"`) / `source_of_truth` / `sections` / `notion_target`
- `sections` は `0_executive_summary` 〜 `11_artifact_index` の 12 キー必須 (`additionalProperties: false`)
- 旧 v1 (schema_version 1.0.0, flat 構造: `purpose.*` / `five_axes.*` / `recommended_next.*` 直下) は廃止済み。v1 パスの残置参照を見つけたら本ファイルでなく正本 schema (v2 `sections.*`) へ追従させること
- `sections.0_executive_summary.workflow_pattern` (スキル種別軸) の値ラベル正本は `notion-db-schema.json#/properties/ワークフロー` を参照する。この A-E は mode 軸 (run-intake-next-action の引き渡しモード A-E/P) およびパターン軸 (ライフサイクル A-E) とは独立した分類である。二重定義防止のためラベルは本ファイルへベタ書きせず正本を単一真実源とする

## バリデーション

- `scripts/validate_intake_schema.py` が `references/intake.schema.json` 準拠を検証 (pre-publish hook 兼用。cross-field rule `handoff_mode_consistency` = §0 `handoff_mode` と §9 `recommended_next.mode` の一致検証と、`excavation_skip_matches_interview` = §3 の skip の印と同じディレクトリの `interview.json` の `needs_excavation=false` の一致検証と、`excavation_techniques_match_purpose` = §3 の `techniques_used` と同じディレクトリの `purpose.json` の `techniques_used` の全要素 (順序も含む) の照合を含む)
- `scripts/validate_intake.py` が 5 軸 + user_profile の必須キー存在を検証 (v1 flat / v2 双方を正規化して受理する後方互換レイヤー)
- 必須欠落 → ヒアリング差し戻し
- `sections.8_open_questions.blocking_count` は 0 必須 (blocking 残存のまま handoff へ進めない)
- `sections.6_five_axes_summary.axes[]` は 5 軸 (knowledge_asset 含む) 全件必須
- `scripts/validate-procedure-completeness.py` が `sections.6_five_axes_summary.procedure` (現状手順) の mode 別完全性 (detailed の `steps[]` / overview_fallback の `difficulty_flag`+`overview`) と、as-is フィールド (`procedure.*` / 真の課題 content) への to-be 語彙非混入 (contamination check) を検証する。結果は `validation.procedure_completeness` に格納
- `scripts/quality_gate.py --require-procedure` が true_purpose (本質的課題) と procedure (現状手順) の両方非空を強制し、いずれか欠落・to-be 混入のまま handoff へ進めない (procedure 拡張 intake のみ発火。procedure 導入前の旧 intake は migration_warn で通す後方互換)

### P5 を SKIP した経路の §3 (`sections.3_purpose_excavator`)

`interview.json.needs_excavation=false` で P5 を SKIP したときは、`run-skill-intake/scripts/build-skipped-purpose.py` が作る purpose.json を §3 へ写す。深掘りした経路と同じ写し方で、値を補わない。

| §3 のフィールド | purpose.json からの写し方 |
|---|---|
| `techniques_used` | `techniques_used` をそのまま写す。SKIP 経路では印 `["skip:needs_excavation=false"]` の1要素だけ (技法名を足さない。印と技法の混在は schema が拒否する) |
| `rounds` | `rounds[]` の件数 (どちらの経路も同じ。SKIP 経路は interview.json の qa_log の写しなので 1 以上) |
| `agreement_loop_detected` | `agreement_loop_detected` (SKIP 経路は常に false) |
| `true_purpose` / `underlying_motivation` | `true_purpose.verb_object` / `true_purpose.underlying_motivation` |
| `differentiation` / `output_priority` / `tacit_locus` | 深掘りした経路と同じく P9 の finalize (`prompts.purpose`) が埋める |

`validate_intake_schema.py` は印を見ると同じディレクトリの `interview.json` を読み、`needs_excavation` が `false` でなければ違反にする (interview.json が無い・読めないときも違反)。P10 の公開前 hook も同じ validator を通るので、印だけを写して深掘りを省いた intake.json は公開できない。印に限らず、§3 の `techniques_used` は同じディレクトリの `purpose.json` と全要素 (順序も含む) で照合する (`excavation_techniques_match_purpose`)。技法の追加・脱落・入れ替えも違反になる。

## harness-creator 論理マッピング (現行 runtime では未自動射影)

現行の機械境界は `run-intake-next-action` が mode A-E と互換用の `harness_creator_handoff_phase` を確定するところまでである。別途起動された `run-build-skill` は作成仕様を使う。Notion の公開証跡を検査する条件と `validate-intake-publish-ready.py` の呼び出しは 構築の実行契約の「振る舞い」（リポジトリの `plugins/harness-creator/references/capability-build-runtime-contract.md#振る舞い`） を参照する。`intake.json` 内容の自動転記、Step skip、SubAgent 9セクション量産は現行実装では保証しない。以下は converter 導入時の設計入力に限定する。

### 軸 A: SubAgent 9 セクション正本 (agent-template.md) ← intake.json 派生元

`plugins/harness-creator/skills/run-build-skill/references/agent-template.md` で定義される SubAgent ファイルの 9 セクション固定構造に、intake.json の各フィールドがどう投入されるか。

| # | SubAgent セクション | intake.json 主派生元 (v2 sections パス) | 役割 (Layer 対応) |
|---|---|---|---|
| 1 | Frontmatter (name/description/tools/model) | `skill_name_hint` + `sections.9_handoff_contract.recommended_next.mode` + `sections.6_five_axes_summary` から `pair`/`kind` 推定 | エージェント識別と最小権限宣言 |
| 2 | Purpose | `sections.3_purpose_excavator.true_purpose` + `.underlying_motivation` | Layer 1 不変定義 (役割の正本) |
| 3 | Inputs | `sections.4_option_presenter.decision_tables[].options[adopted=true]` + `sections.4_option_presenter.connectors` | Layer 2 ドメイン定義 (前提・参照リソース) |
| 4 | Outputs | `sections.9_handoff_contract.recommended_next.skip_to_phase` + `sections.11_artifact_index.base_path` 規約 | Layer 6 出力契約 (成果物パス + JSON 雛形) |
| 5 | Steps | `sections.3_purpose_excavator.output_priority` の段階分解 + `sections.7_design_decisions.adoptions` + **`sections.6_five_axes_summary.procedure` (現状手順 as-is)** | Layer 5/6 実行仕様 (思考プロセス番号付き)。procedure の `steps[]` (action/input/output/tool/frequency) を build 時の手順雛形として参照し、手順推測による手戻りを排除する。to-be (最適化・理想手順) の設計は build 側の責務 |
| 6 | Constraints | `sections.2_user_profile.dimensions[dim=constraints]` + `sections.8_open_questions.questions[blocking=true]` | Layer 4 ガードレール (禁止事項) |
| 7 | Prompt Templates | `sections.2_user_profile.vocabulary_tier` で語彙難易度決定 + `responsibilities[]` anchor | Layer 7 実発話例 (responsibility ごとに Round 配置) |
| 8 | Self-Evaluation | `sections.6_five_axes_summary.axes[].depth` + `sections.0_executive_summary.value_realized_score` | Layer 5.3 完了チェックリストで重く見る項目 (軸の深さと価値実現) |
| 9 | Handoff | `sections.9_handoff_contract.recommended_next.mode` + 次 agent の接続情報 | 次 agent と引き継ぎデータ |

**lint Tier 2 (未発効・将来予定)**: intake.json の `responsibilities[]` (契約未追加) → SubAgent.md の `<!-- responsibility: <R-id> -->` anchor 集合一致 (kind ∈ {run, assign} 対象)。`responsibilities[]` が正本 schema (`references/intake.schema.json`) へ追加された時点で発効する。現時点では必須ではない。

### 軸 B: intake §0〜§11 の利用先

将来の converter は run-build-skill の生成モード（リポジトリの `plugins/harness-creator/skills/run-build-skill/SKILL.md#生成`） の作成仕様へ写像する。既存計画を渡す場合は 構築の実行契約（リポジトリの `plugins/harness-creator/references/capability-build-runtime-contract.md`） を参照する。

| intake の節 | 射影先または利用先 |
|---|---|
| §0 executive_summary、§9 handoff_contract | 引き渡しの判断材料 |
| §1 assumption_challenger、§3 purpose_excavator、§6 five_axes_summary | 生成仕様の目的・背景・完了条件の候補 |
| §2 user_profile | 生成する指示の語彙の判断材料 |
| §4 option_presenter、§7 design_decisions | 採用した入出力・接続先・種別の判断材料 |
| §5 visualizer、§11 artifact_index | 同梱資産の候補と出典 |
| §8 open_questions | 現物を作る前に解消する未決事項 |
| §10 self_updater | intake 側の改善履歴 |

軸 A は成果物の構造を検討する参照資料とする。converter を実装するときは、この写像と実体の一致を機械テストで確かめる。

## plugin-dev-planner 分岐 (mode P)

`run-intake-next-action` が `mode=P` (plugin 規模構想) を確定した場合、引き渡し先は `run-build-skill` でなく **`plugins/plugin-dev-planner/skills/run-plugin-dev-plan` の R1 (elicit-goal)** になる (`next-action.json.handoff_target="plugin-dev-planner"`)。利用者向けの次アクションは `/plugin-dev-plan "<構想要約>" --intake-json output/<hint>/intake.json --next-action-json output/<hint>/next-action.json` とし、intake.json と next-action.json の以下の § を R1 の材料として渡す:

| intake.json §x (v2 sections パス) | R1 (goal-spec) への写像 |
|---|---|
| `sections.0_executive_summary` (true_purpose_oneliner / pattern / handoff_mode) | `purpose` / `background` の推定材料 |
| `sections.3_purpose_excavator` (true_purpose / underlying_motivation / output_priority) | `goal` (観測可能な完了形 1 文) と `checklist` の導出材料 |
| `next-action.json.split_candidates[]` (mode P 判定時の複数コンポーネント/skill 候補) | `--next-action-json` 経由でコンポーネント分解 (R2) へ渡す初期候補 |

受け側契約の正本は `plugins/plugin-dev-planner/skills/run-plugin-dev-plan/references/io-contract.md` §9 (intake.json は**任意の構造化入力**であり必須ではない)。harness-creator 分岐 (mode A-D) と同じく、intake 側は推奨を出して停止し `run-plugin-dev-plan` を起動しない。

## 作成仕様との境界

既存計画が出す `skill-brief.json` と本 `intake.json` は別スキーマ。作成では前者を capability spec へ変換できる。

## 実行順と成果物の依存関係

実行順と担当の正本は [`workflow-manifest.json`](../skills/run-skill-intake/workflow-manifest.json)。各段の入出力は [`workflow-sequence.md`](../skills/run-skill-intake/references/workflow-sequence.md) を参照する。
