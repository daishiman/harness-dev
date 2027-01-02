---
name: run-intake-status
description: intake の進み具合を phase と 5 軸と Notion 公開の状態で、書き込まずに読み取りたいとき、中断した intake を再開する前に欠けた成果物を確かめたいときに使う。
allowed-tools: Read, Glob
kind: run
prefix: run
goal_seek:
  engine: inline
  fork: inline
version: 0.1.0
user-invocable: true
disable-model-invocation: false
argument-hint: "[hint?]"
effect: conversation-output
owner: team-platform
since: 2026-08-20
last-audited: 2026-08-20
source: plugins/skill-intake
source-tier: internal
responsibility_refs:
  - prompts/R1-status.md
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: 対象 output ごとに phase・kickoff・profile・5 軸・visuals・notion の各列を Key Rule 1 の実在証拠から再集計し、1 対象 1 行で報告している。途中の phase の成果物が欠けていれば根拠に挙げている
      verify_by: evaluator
    - id: OUT1
      loop_scope: outer
      text: ファイルを生成または修復せず欠落 parse不能 状態不明を成功記号へ推測変換しないread-only結果になっている
      verify_by: evaluator
artifact_delivery: artifact-delivery-v1
---

# run-intake-status

## Purpose & Output Contract

`output/<hint>/` を読むだけで、intake がどの phase まで進んだかと、kickoff・profile・5 軸・図解・Notion 公開の状態を Markdown 表で返す。ファイルは作らず、直さず、後続の skill も起動しない。

- 入力: 任意の hint。あれば `output/<hint>/` だけ、なければ `output/*/`。
- 出力: `hint | phase | kickoff | profile | 5 axes | visuals | notion` の表と、その下に未完了・error の根拠。
- 完了: 全対象が 1 行ずつ報告され、各セルが実在するファイルまでたどれる。

## Key Rules

1. 各列は次の証拠だけから決める (証拠の無い列を作らない)。
   - `phase`: 成果物があるいちばん後の phase (`P1`〜`P11`)。成果物と phase の対応は `run-skill-intake` の「出力」表 (`../run-skill-intake/SKILL.md`) が正本。P10 は notion 列が `✓` のときだけ済んだとみなす。
   - `kickoff`: `kickoff.json` (P1)。
   - `profile`: `profile.json` (P3。SubAgent `skill-intake-user-profiler` が書く)。
   - `5 axes`: `interview.json` (P4)。`five_axes_complete` が true なら `5/5`、そうでなければ `filled_ratio` × 5 を `n/5` で出す。
   - `visuals`: `visuals/*.svg` と `visuals/*.png` の枚数を `<svg>+<png>` で出す。
   - `notion`: `notion-log.json` の `status` が `"published"` で、かつ `notion-url.txt` に URL があるときだけ `✓`。`status` が `"failed"` なら `failed (<stage>)`、`notion-log.json` が無ければ `未公開`。
2. 欠落は未完了と出し、ファイルを作らない・直さない。
3. JSON を parse できなければ、対象名と原因を出し、成功に畳まない。
4. 機密の読み取り境界 (Layer 4)、hint の安定 sort と後続 skill を起動しない境界 (Layer 6)、`✓` の表示規約 (Layer 7) は `prompts/R1-status.md` が正本。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実回答をmain contextで作成する。secret・欠測・矛盾のminimal guardだけを実行し、根拠refつきの現物をそのまま提示してからaccept-as-is/diagnoseを記録する。accept-as-isはそのままhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。

## ゴールシーク実行

対象を確定し、`prompts/R1-status.md` に従って各証拠を読み、表を返す。途中の phase の成果物が欠けていれば (例: P7 の成果物はあるのに P6 の `options.json` が無い)、欠けた成果物を根拠に挙げる。全対象を 1 行ずつ報告できたら完了する。

## 検証

- 集計値を実ファイル数と照らし直す。
- 状態不明を `✓` に推測で変えない。

## Gotchas

1. `intake.json` は Phase 9 で初めてできる: 進行中の intake には無いので、5 軸は `interview.json` で数える。`intake.json` の有無は phase 列にだけ使う。
2. `notion-url.txt` だけで `✓` にしない: 公開の pipeline は成功したときだけ `notion-url.txt` を書く。再公開が失敗すると、前回の URL が残ったまま `notion-log.json` の `status` が `"failed"` になる。
