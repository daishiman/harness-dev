---
date: 2026-12-11
kind: rubric-update-proposal
status: draft
proposal_id: PROP-2026-12-11-PD002-EMPHASIS-WORDS
rubric_id: skill-design
rubric_layer: L0 (ref-skill-design-rubric/references/rubric.json) と、機械判定の assign-skill-design-evaluator/scripts/render-findings-score.py
current_version: 1.6.0
proposed_version: 2.0.0
bump: major
sunset_days: 14
trigger: 較正の正本 (references/harness-calibration-canon.md) の HC-09。PD-002 が強調語 1 語を禁則の記述として数え、強調語を消した skill を減点する
---

# rubric 更新提案: PD-002 の禁則の語から強調語 (MUST・NEVER・必ず) を外す

## なぜ変えるのか

PD-002 は、本文冒頭 30 行に目的の見出しと禁則があるかを見る。
禁則の判定は、`MUST`・`NEVER`・`禁止`・`禁則`・`必ず`・`Key Rule` のどれかを含むか、`## 守ること` の見出し行があるかで行う (`render-findings-score.py` の PD-002 分岐)。

このうち `MUST`・`NEVER`・`必ず` は、較正の正本が HC-09 (強調語) として消すか条件と理由の文にするよう求める語である。
今の PD-002 では、`必ず` を 1 語消すだけで 10 点下がる skill がある。正本に沿って直すと採点が下がるので、改善ループ (`run-skill-iter-improve`) がその変更を戻してしまう。
`run-elegant-review` の C3 (上位仕様との整合) も rubric との差分を critical として扱うので、同じ食い違いが critical の所見になる。

`禁止`・`禁則`・`Key Rule`・`## 守ること` は、何をしてはいけないかをそのまま名指す語で、強調語ではない。これらは残す。

## 変更

| rule | 今の check の禁則の語 | 変えた後 |
|---|---|---|
| PD-002 | 'MUST', 'NEVER', '禁止', '禁則', '必ず', 'Key Rule', または `## 守ること` の見出し行 | '禁止', '禁則', 'Key Rule', または `## 守ること` の見出し行 |

- 目的の見出しの条件、走査幅 (30 行)、severity (medium)、weight (0.6) は変えない。
- 発効と同時に `render-findings-score.py` の PD-002 分岐の語の組と失敗の文言を揃える。rubric と採点コードを別々に変えると、`check-rubric-sync.py` が食い違いを出す。
- rationale に「強調語は禁則の記述と数えない (較正の正本 HC-09)」を足す。

## 影響評価

repo の `plugins/*/skills/*/SKILL.md` 133 本を、今の条件と変えた後の条件で判定し直した (2026-12-11、作業用の数え上げ。目的の見出しの条件は数えていない)。

- 今の禁則の条件を満たすもの: 105 本。変えた後: 93 本。
- 合格から不合格へ変わるもの: 12 本。原因の語は `必ず` が 11 本、`NEVER` が 1 本。
  - flyer-studio の 6 本 (`assign-flyer-analysis-evaluator`・`assign-flyer-evaluator`・`run-analyze-flyer`・`run-create-flyer`・`run-intake-flyer`・`run-learn-flyer`)
  - `guide-doc-generator/run-handout-extract`、`harness-creator/run-plugin-package-check`、`plugin-dev-planner/run-plugin-dev-plan`、`skill-governance-automation/run-governance-automation`、`skill-intake/run-intake-next-action`、`slide-report-generator/ref-diagram-system`
- 不合格から合格へ変わるものは無い。
- 12 本は、冒頭の禁則を `## 守ること` の見出しの下に、いつ当てはまるかとなぜかを添えた文で書き直せば合格に戻る。猶予期間の中でこの書き直しを済ませる。

比べた案: 禁則を見出し行 (`## 守ること`・`## Key Rules`・`## 禁則`) だけにする案は、105 本のうち 71 本が不合格になる。`禁止`・`禁則` を本文で使う正当な書き方まで落とすので採らない。

`diff-rubric-impact.py` の `would_flip` は、承認の前に score ログで測り直す。上の数え上げは SKILL.md の文面だけを見たもので、score ログの判定とは別である。

## semver 判定

**major (1.6.0 → 2.0.0)、猶予期間 14 日**とする。今まで合格した skill のうち 12 本が不合格になる厳格化なので、`references/version-rules.md` の major に当たる (`change.type: modify`、`change.direction: tighten`)。

## 残り (この提案に混ぜないもの)

同じ正本から見て食い違う rule が、ほかに 5 つある。1 つずつ影響を測ってから、別の提案にする。

| rule | 食い違い | 向き |
|---|---|---|
| BD-004 | 発動条件が body の Steps / Procedure 節に対応する手順として現れることを求める。`lint-goal-seek.py` が固定 Step を禁じるので、ゴールと完了チェックリストへの対応で見るべき (HC-04) | 緩和 |
| WF-001 | phase に Phase 1..N の番号を求める。順序に意味があるときだけに絞るべき (HC-04) | 緩和 |
| WF-003 | 反復の上限の宣言を求めるが、値の根拠を求めない (HC-07) | 厳格化 |
| PR-001 | ちょうど 7 層の構成を求める (HC-04) | 要検討 |
| PR-002 | 自己採点の節を必須にする (HC-01)。完了条件の検査がほかに無いときだけに絞るべき | 緩和 |

## reviewers

| 役割 | 担当 | 状態 |
|---|---|---|
| proposer | Claude セッション 90772597 | 起票 (draft) |
| third_party | 未定 | 未着手 |
| approver | 利用者 | 未着手 |
| tooling | `diff-rubric-impact.py` | 未実行 |
