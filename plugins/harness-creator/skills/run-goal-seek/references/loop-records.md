# run-goal-seek の周回記録

1 回の起動が `eval-log/` に残す 3 つの記録の形と書き方。SKILL.md の「検証」節の bash がこの形を機械検査する。検査の正本は SKILL.md 側にあり (lint-goal-seek の self-test が render-combinators・with-goal-seek.patch と照合する)、ここを直したら検査も合わせる。

## 起動の始め

前回の起動が残した `goal-seek-progress.json` と `run-goal-seek-intermediate.jsonl` があれば、iteration 0 の前に `eval-log/archive/<UTC 日時>/` へ移す。intermediate は追記専用なので、残すと行数照合 (行数 = `progress.iteration` + 1) が落ちる。

## goal-seek-progress.json

形の正本は `../run-build-skill/schemas/goal-seek-loop.schema.json`。本 skill が必ず書く項目は次のとおり。

| 項目 | 書くとき | 中身 |
|---|---|---|
| `iteration` | 毎周回 | 終えた周回の番号 (0 始まり) |
| `fork_context` | 周回を始める前に 1 回 | 守ること 6 で選んだ配置 (`inline` / `subagent`) |
| `original_goal_hash` | iteration 0 | `original_goal` の SHA-256 (hex 64 桁)。以降は変えない |
| `checklist` | 毎周回 | goal-spec の各項目の状態 (`pending` / `done` / `blocked`) |
| `open_issues` | 止めるとき | 未達の項目と理由。checklist に未達が残るまま止めるなら必須 |
| `status` | 毎周回 | `in_progress` / `completed` / `handed_off` |

## run-goal-seek-intermediate.jsonl

各周回末 (Anchor Step) に 1 行を追記する。次周回の手順生成 (Step 2) は直前の行の `merged_directive_for_next` と `original_goal` を必須入力として読む。

| キー | 中身 |
|---|---|
| `iteration` | その周回の番号 |
| `original_goal` | iteration 0 で決めたゴールの文。全行で同じ文字列 |
| `current_goal_snapshot` | 周回末に見えているゴールの状態 |
| `delta_from_original` | `original_goal` からのずれ |
| `merged_directive_for_next` | 次周回への指示。`original_goal` を合流させて書く |
| `drift_signal` | `initial` / `aligned` / `compressing` / `stagnant` / `widening` / `oscillating` のどれか |

`stagnant` / `widening` / `oscillating` が 2 周続いたら、残項目と差分を `open_issues` に書いて止める (SKILL.md の「ゴールシークループ」)。

## handoff-goal-seek.json

完了時か止めたときに 1 つ書く。成果物のパスと、達成した checklist の項目を持つ。`handoff_targets` があれば、渡す前に各 skill の入力契約を満たしているか確かめる。
