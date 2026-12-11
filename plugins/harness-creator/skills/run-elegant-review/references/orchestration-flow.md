# Orchestration Flow: Phase1 → Phase2 → Phase3

```
[target_type, target_path]
        │
        ▼
┌─────────────────────────────────┐
│ Phase 1: 思考リセット俯瞰        │
│ Agent 1 elegant-reset-observer  │
│ → raw_observations.json         │
└─────────────────────────────────┘
        │
        ├──────────┬──────────┐  (並列起動)
        ▼          ▼          ▼
┌──────────┐ ┌──────────┐ ┌──────────┐
│ Agent 2  │ │ Agent 3  │ │ Agent 4  │
│ 論理+構造│ │ メタ+発想│ │ Sys+戦略 │
│ 9思考法  │ │ 9思考法  │ │ 12思考法 │
└──────────┘ └──────────┘ └──────────┘
        │          │          │
        └──────────┴──────────┘
                   ▼
        orchestrator single-writer materialize → findings.json 集約
        scripts/validate-paradigm-coverage.py <log_dir>/findings.json (used=exactly 30 unique / skipped=[])
                   │
                   ▼
        scripts/build-paradigm-scorecard.py
                   │
                   ▼
┌─────────────────────────────────┐
│ Phase 3: 改善実行                │
│ Agent 5 elegant-improvement-... │
│  - findings重大度順              │
│  - C1〜C4 FAIL 項目にパッチ      │
│  - 1 worker が DAG 順に直列適用  │
│  - 4条件 PASS or loop<=3 で復帰  │
└─────────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │ ALL PASS?           │
        ├── yes → 完了        │
        └── no  → Phase2 再実行│
                              (max 3 loops, 超過時 escalate)
```

## Self-Application Audit（MD-004）

Phase 3 完了時、`references/amplified-patterns.json` の各パターンをレビュー実施側 plugin（本 skill を含む実行主体）自身へ照合し、同型の穴があれば finding として残す。レビューで他者に課した修正パターンは、自己にも同基準で適用チェックする（自己適用の非対称を許さない）。検出した自己側の穴は通常の findings と同じ schema・severity 変換で記録し、スコープ外なら `residual_risks[]` へ引き継ぐ。

## 改善の受入条件 (機械検査のチェックリスト化)

機械検査 (lint / script) をチェックリスト項目として追記する改善を Phase 3 で適用する際は、当該スクリプトの dry-run 実行 (exit code 確認) を受入条件に含める。チェックリスト追記だけの表層改善では検査実体の故障が見逃される (前例: check-rubric-sync 2026-05-24 — チェックリストに載せた script 自体が壊れたまま残存した)。

## ループ制御
- 4 条件の改善→再評価は `max_iterations = 3`。数値正本は `convergence-policy.json#/loop_bounds/content_review_outer_reeval`
- 各反復で Agent5 のパッチを適用後、Phase2 を再実行
- 3 反復でも 4 条件未達なら `escalate-to-human` イベント発火
- frontmatter の `goal_seek.max_loops` は checklist item 消費予算であり、本 `max_iterations` とは別契約

## ファイル受け渡し
- Phase1 SubAgent payload → orchestrator が `<log_dir>/raw_observations.json` + `<log_dir>/shared_state.md` へ materialize
- Phase2 SubAgent payload (9/9/12) → orchestrator が `<log_dir>/findings-phase2-{logical,meta,system}.json` へ materialize
- 集約: orchestrator が `<log_dir>/findings.json` を生成
- 改善: orchestrator が Agent5 を 1 worker だけ起動し、Agent5 は依存 DAG の順に単独直列で適用する（分割・fan-out・再帰起動をしない）
- 最終: 同じ `<log_dir>` に `findings.json` 最終版・`verdict.json`（`scripts/build-verdict.py` で導出）・`review-<scope_mode>.md`

## 成果物の置き場所

`<log_dir>` は `eval-log/<plugin>/<skill>/elegant-review/<run-id>/` で、`scope_mode=repo` のときは `<skill>` を省く（正本は SKILL.md の「出力」と `workflow-manifest.json` の `log_dir`）。`dry_run=true` でも同じ場所に保存する。R1 と `elegant-reset-observer` の入力 `{{review_workspace}}` は、この `<log_dir>` を指す。OS の一時領域には置かない。CI の `--phase-order eval-log` が、この run ディレクトリにある Phase 1→2→3 の成果物を検査するため。
