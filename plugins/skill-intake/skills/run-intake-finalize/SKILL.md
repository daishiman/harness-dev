---
name: run-intake-finalize
description: intake の全 JSON を集約して intake.md と intake.json を生成したいとき、quality_gate と cross_check の結果を intake.json へ書き戻したいときに使う。
allowed-tools:
  - Read
  - Write
  - Bash
kind: run
goal_seek:
  engine: inline
  fork: inline
user-invocable: true
effect: local-artifact
source: plugins/skill-intake
source-tier: internal
last-audited: 2026-05-24
audit-trigger: monthly
hierarchy_level: L1
rubric_refs: []
role_suffix: null
owner: team-platform
since: 2026-05-22
version: 0.1.1
responsibility_refs:
  - prompts/R1-main.md
schema_refs:
  - schemas/output.schema.json
manifest: workflow-manifest.json
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: scripts/record-finalize-gates.py は全検査に合格し、intake.json が schemas/output.schema.json に適合するときに終了コード 0 を返す。intake.json の validation.render/quality_gate/cross_check に検査結果を、validation.failures[] に失敗理由と復旧先の retry_phase を記録する。
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: 同一 Phase 1-8 入力に対し render-intake-final.py → convert_md_to_json.py 経路が LLM 推論を混入させず intake.md/intake.json を bit-identical(sha256 一致)に再生成し、欠落成果物を推測補完せず FAIL 返却する決定論を保つ
      verify_by: lint
    - id: OUT1
      loop_scope: outer
      text: 本スキルが Phase 9(全成果物統合と最終 intake 生成)に責務を絞り、render→quality_gate→cross_check の直列順序固定・単一発火点・atomic write を維持して Notion 公開や next-action 生成へ越境しない設計になっている
      verify_by: elegant-review
    - id: IN3
      loop_scope: inner
      text: intake.json への写し込みと検査は references/validation-flow.md に従う。procedure (現状手順) か true_purpose (本質的課題) が欠落するか、as-is フィールドへの to-be 語彙混入があれば、Phase 9 は復旧先を retry_phase に記録して呼び出し元へ FAIL を返す。
      verify_by: script
    - id: OUT2
      loop_scope: outer
      text: procedure または true_purpose を欠落させた入力で record-finalize-gates.py が終了コード 1 を返し、intake.json の validation.quality_gate に FAIL を記録することを ../../tests/test_finalize_gates.py が確認する。
      verify_by: test
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。


# run-intake-finalize

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

Phase 9 担当。Phase 1-8 の成果物を統合し、`intake.md` (人間向け) と `intake.json` (harness-creator 入力) を LLM を呼ばずに作る。harness-creator 引き渡し用の `next-action.json` は Notion 公開後の Phase 11 で作る。

- **入力**: Phase 1-8 の全成果物 (interview.json・purpose.json を含む) + `intake-final-template.md.tmpl` + `intake-final-schema.json`
- **出力**: `output/<hint>/intake.md` と `output/<hint>/intake.json` (`schemas/output.schema.json` 準拠。`validation` は必須で、`sections.6_five_axes_summary.procedure` と `validation.procedure_completeness` を含む)
- **完了条件**は `scripts/record-finalize-gates.py` の終了コード 0。検査内容と失敗時の返却値は [検証の流れ](references/validation-flow.md) に従う。

## Key Rules

1. **LLM は呼ばない**: render は Jinja2、検証は決定論 script だけ。
2. **schema/template の正本**: 旧 aggregator references を参照する (`references/template-pointer.md`)。Phase C で物理移管予定。
3. **失敗時の引き継ぎ**は [検証の流れ](references/validation-flow.md) に従う。
4. **検証順序**は render → convert → `record-finalize-gates.py`。変換後の JSON を検査し、最後に結果を原子的に書き戻す。
5. **日本語成果物**: 本文・validation reason は日本語、schema key / CLI 引数 / path は英語。

## ゴールシーク実行

### Goal
Phase 1-8 の全成果物を決定論的に統合し、`schemas/output.schema.json` 準拠の `intake.md` / `intake.json` を bit-identical な再現性で生成し、`validation.render` / `validation.quality_gate` / `validation.cross_check` が全 PASS、または FAIL 時に `failures[].retry_phase` が埋まった validation が intake.json に書き戻されている状態。

### Why
LLM 推論を混入させると同入力で差分が出て、後段 (`run-notion-intake-publish` 公開・diff 監査) が破綻する。検証の順序が変わると、procedure の写し込み前に quality_gate が走るなどして偽陽性・偽陰性が混入する。

### 完了チェックリスト (停止条件)
- [ ] Phase 1-8 の成果物 (JSON / sheet.md / visuals.json) がそろっている。欠けは推測で補わず FAIL として返している
- [ ] LLM 推論を呼ばず、Jinja2 と script だけで済ませた
- [ ] render・convert の後に `record-finalize-gates.py` を 1 回走らせ、`intake.json.validation` の render / quality_gate / cross_check が PASS か FAIL になっている (PENDING が残っていない)
- [ ] FAIL 時に `validation.failures[]` の各項目に `where` / `reason` / `retry_phase` がある
- [ ] `record-finalize-gates.py` が書き戻し前に `schemas/output.schema.json` で検査し、適合を含む全条件を満たした場合だけ終了コード 0 を返している
- [ ] 同一 Phase 1-8 入力で `intake.md` / `intake.json` が bit-identical

### 参考: 主要 script 起動例

```bash
# render: output/<hint>/context.json があれば読み、無い場合は直下の per-phase JSON を集約する。
# Phase 1 の intake.json に notion_target がある場合は同じ値を使う。
# Jinja2 で intake-final.md を生成する (引数は output_dir 1 つ)。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/render-intake-final.py" output/<hint>/
cp output/<hint>/intake-final.md output/<hint>/intake.md

# intake.md → intake.json (既存の notion_target を保持し、validation は PENDING)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/convert_md_to_json.py" \
  output/<hint>/intake.md output/<hint>/intake.json

# ゲート実行後に schemas/output.schema.json で検査し、validation を書き戻す。
# 終了コード 0=PASS、1=検査 FAIL、2=使い方の誤りまたは検査対象が無い・読めない。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-intake-finalize/scripts/record-finalize-gates.py" output/<hint>/
```

Step/Gate の機械可読定義は `workflow-manifest.json` (P1-collect / P2-render / P3-quality-gate / P4-cross-check) を参照。

## Gotchas

1. **template / schema は移管前**: 旧 aggregator references パスを直書きしている。Phase C で本 references 配下へ移管後にパス書き換える。
2. **試行ごとの起動**。1 回の Phase 9 の試行につき、render と `record-finalize-gates.py` をそれぞれ 1 回起動する。Phase 9 の quality_gate と cross_check の起動元は `record-finalize-gates.py` に限る。
3. **convert 直後の intake.json は未検査**: validation が PENDING のままなので schema に通らない。`record-finalize-gates.py` を走らせる前の intake.json を後段へ渡さない。
4. **欠落の推測補完禁止**: Phase 1-8 成果物に欠けがある場合は FAIL として `retry_phase` を埋めて返す (補完しない)。

## Additional Resources

- `workflow-manifest.json` — このスキル内の工程 (P1-P4)・ゲート (C1-C4)・リソースの機械可読定義
- `schemas/output.schema.json` — intake.json 出力契約 (validation field 必須)
- `prompts/R1-main.md` — R1 責務プロンプト (7 層 Markdown、決定論実行指示)
- `references/template-pointer.md` — Jinja2 テンプレ / schema の正本パス案内
- `references/validation-flow.md` — 検証の順序と差し戻し先の表 (retry_phase の正本)
- `scripts/record-finalize-gates.py` — 写し込み、ゲート実行、出力スキーマ検査、validation の書き戻し
- `../../scripts/validate-procedure-completeness.py` — 現状手順の完全性と as-is フィールドへの to-be 混入を検査 (skill-intake 更新計画の部品 ID C02)
- `../../scripts/quality_gate.py` — `--require-procedure` で本質的課題と現状手順の両方を検査 (同計画の部品 ID C04)
- `references/resource-map.yaml` — リソース一覧 (machine-readable)
