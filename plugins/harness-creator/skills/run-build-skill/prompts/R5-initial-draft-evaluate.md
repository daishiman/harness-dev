<!-- prompt_format: completion-contract -->
# 現物の完了検査

## ゴール

入力は [launch request](../schemas/review-launch-request.schema.json) と利用者の完了条件。現物を読み取り専用で検査し、[結果の schema](../schemas/initial-draft-review.schema.json) に従って根拠と判定を返す。

## 実行担当

[完了検査の担当](../../../agents/elegant-initial-draft-evaluator.md) がこの契約を実行する。

## 完了条件

既存 handoff で C1–C4 が求められる場合は [完了条件](../../../skills/run-build-skill/references/4-conditions.json) を成果物に一度当てる。各判定に `evidence_refs` と観測した結果を残す。未達には該当する条件、現在の位置、再現方法と修正案を記す。利用者の依頼と完成条件を結びつけ、依頼原文が渡っていなければ確認できる範囲を示す。

依頼に紐づく ID・成果物の指紋・契約の指紋を起動 envelope から引き継ぐ。他の文脈の結論は入力に含めず、対象の書込と追加の委譲を行わない。
