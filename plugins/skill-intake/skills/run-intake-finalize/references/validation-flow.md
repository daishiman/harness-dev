# Validation Flow (Phase 9)

render と convert の後、`../scripts/record-finalize-gates.py` が次を処理する。

1. `interview.json` の `procedure` を `sections.6_five_axes_summary.procedure` へ、`purpose.json` の `true_purpose` を `sections.3_purpose_excavator` へ写す。
2. `validate-procedure-completeness.py --interview` の結果を `validation.procedure_completeness` に記録する。現状手順の補完は行わず、`quality_gate.py --require-procedure` が現状手順と本質的課題の欠落や to-be 混入を判定する。
3. `cross_check.py` で `intake.md` と `intake.json` の 5 軸を照合し、確定した結果を含む JSON を [出力スキーマ](../schemas/output.schema.json) で検査する。スキーマ不適合は `validation.render` を FAIL にし、`validation.failures[]` に理由を記録して終了コード 1 を返す。

## 差し戻し先 (retry_phase の正本)

`retry_phase` の `P3`・`P4`・`P5`・`P9` は intake 全体のフェーズ番号。対応する [呼び出し元のマニフェスト](../../run-skill-intake/workflow-manifest.json) の ID は `P3-profile`・`P4-interview`・`P5-excavation`・`P9-finalize`。

Phase 9 は当該試行を停止し、`validation.failures[].retry_phase` に復旧先を記録して FAIL を返す。render の失敗で JSON を作れなかった場合は、失敗情報を呼び出し元へ直接返す。ヒアリング全体の進め方は呼び出し元が [失敗からの再開](../../run-skill-intake/SKILL.md#ゴールシークループ) に従って決める。

| where | 失敗の中身 | retry_phase |
|--|--|--|
| render | render-intake-final.py が非 0 (intake.json は作らない) | 入力が欠けた phase (output/<hint>/ 直下の per-phase JSON を見て決める) |
| input | interview.json が無い・読めない | P4 |
| input | purpose.json が無い・読めない | P5 |
| quality_gate.procedure_gate | missing_procedure / missing_procedure_validation / to_be_contamination_detected | P4 |
| quality_gate.procedure_gate | missing_purpose | P5 |
| quality_gate (5 軸) | 出力先・情報源・共有相手・ナレッジ資産が欠落か未記入 | P4 |
| quality_gate (5 軸) | 真の課題が欠落か未記入 | P5 |
| quality_gate | user_profile の欠落 | P3 |
| quality_gate | intent_contract・detect_contradictions | P4 |
| quality_gate | そのほか | P9 |
| cross_check | md と json の 5 軸が合わない | P9 |
| output_schema | 出力スキーマへの不適合または検査不能 | P9 |
