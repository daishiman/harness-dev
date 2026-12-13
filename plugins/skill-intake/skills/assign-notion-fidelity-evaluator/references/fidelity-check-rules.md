# fidelity-check-rules

`overall_score` を閾値で `verdict` に変換し、exit code を確定する。

## 閾値

| verdict | 条件 | exit code | 公開 pipeline の扱い |
|---|---|---|---|
| `pass` | `overall_score >= fidelity_threshold_pass` (既定 0.85) | 0 | quality_gate へ進む |
| `warn` | `fidelity_threshold_warn <= overall_score < fidelity_threshold_pass` (既定 0.70) | 1 | 止める (pipeline は exit 2) |
| `fail` | `overall_score < fidelity_threshold_warn` | 2 | 止める (pipeline は exit 2) |

公開 pipeline (`scripts/intake_publish_pipeline.py`) は render の後に本 script を走らせ、exit 0 以外はすべて `notion-log.json` に `fidelity_guard` として記録して exit 2 で止める。warn の exit 1 を公開してよい合図として扱う呼び出し元は無い。

閾値は `--pass-threshold` / `--warn-threshold` CLI 引数で上書きできる (量産時の差し替え)。

## 止まった後

- warn・fail のどちらでも `fidelity-report.{json,md}` を出力先 (既定は入力 JSON と同じ directory) に書き出す。
- score の低い section を intake 側 (`/intake-revise` か、該当 phase のやり直し) で埋めてから公開をやり直す。
- 同じ hint で warn が続き、intake を埋めても上がらないときは、canonical (`section_canonical_map.json`) の変更に snapshot が追従していないかを疑い、snapshot を作り直す。

## 必須セクション欠落の即時 fail

`section_canonical_map.json` 上で `absence_behavior=block` のセクションが入力 JSON から完全に欠けている場合、overall_score に関係なく `verdict=fail` にする (12 section のうち 10 件が block)。
