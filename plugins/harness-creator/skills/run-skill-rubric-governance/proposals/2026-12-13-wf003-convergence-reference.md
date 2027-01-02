---
date: 2026-12-13
kind: rubric-update-proposal
status: draft
proposal_id: PROP-2026-12-13-WF003-CONVERGENCE-REFERENCE
rubric_id: skill-design
rubric_layer: L0 (ref-skill-design-rubric/references/rubric.json) と派生 rubric の版・hash の同期
current_version: 1.6.0
proposed_version: 1.6.1
bump: patch
sunset_days: 0
trigger: WF-003 の rationale が廃止された run-elegant-review を参照している。
---

# rubric 更新提案 WF-003 の収束ポリシー参照

## なぜ変えるのか

WF-003 は周回または再入を持つワークフローに反復上限を求める。rationale から、現行の上限を定めるファイルをたどれるようにする。

## 変更

| rule | 現行の参照 | 変更後の参照 |
|---|---|---|
| WF-003 | convergence-policy (run-elegant-review) | run-build-skill/references/convergence-policy.json |

変更は rationale の参照先のみ。検査式、適用範囲、severity、採点結果は現行のものを維持する。発効時は通常の同期手順で、派生 rubric の版と hash を発効済みの L0 に合わせる。

## 影響評価

判定の入力と条件は同一。この文言修正は通常の patch として、同じ `rubric_id: skill-design` の別の提案が猶予中なら、その提案の `closed` が台帳に載るまで発効を待つ。待機中はその提案の発効時の `grace` 行にある終了日を参照する。WF-003 の `approved` 行の `grace_period` には 0 日とだけ書き、発効の commit で `closed` を追記する。発効できる時点の現行版から patch を採番し、承認者が差分を確認して、変更が rationale の参照先に限られることを確かめる。

## 承認

`references/governance-board.md` の patch の議決ルールと `references/version-rules.md` の猶予の扱いに従う。

| 役割 | 担当 | 状態 |
|---|---|---|
| proposer | Codex 実装セッション | 下書きを記録 |
| reviewer | 未定 | 未着手 |
| approver | 未定 | 未着手 |
| tooling | `check-rubric-sync.py` | 発効時に実行 |
