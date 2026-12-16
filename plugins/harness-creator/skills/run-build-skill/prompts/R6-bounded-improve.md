<!-- prompt_format: completion-contract -->
# 選択された改善の適用

## ゴール

承認の範囲を [改善の判断](../schemas/improvement-decision.schema.json) から受け取る。選択した未達を解消するために、承認された箇所の現行の内容を確認して変更する。変更対象・実際に変更したこと・未達に対する再検査の結果を [結果の形式](../schemas/improvement-result.schema.json) で返す。

## 完了条件

権限範囲、現物の指紋、書込と不可逆操作の境界は [構築の実行契約](../../../references/capability-build-runtime-contract.md) を参照する。
