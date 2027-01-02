---
name: run-governance-lint
description: skill・agent・pluginのgovernance lintを選択したいとき、rubricを含む検査をfail-closedで実行したいときに使う。
kind: run
prefix: run
goal_seek:
  engine: inline
  fork: inline
version: 0.1.0
user-invocable: true
disable-model-invocation: false
allowed-tools: Bash(python3 *), Read, Glob
effect: conversation-output
owner: team-platform
since: 2026-08-20
last-audited: 2026-08-20
source: plugins/skill-governance-lint
source-tier: internal
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: artifact kindに適用可能なlintとvalidatorを実在entrypointから選び各helpまたはscript headerの引数とexit codeを独立に確認している
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: 必要lintの未実行を理由付きで残し非0findingを自動修正または成功へ畳まず表形式で報告している
      verify_by: evaluator
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実回答をmain contextで作成する。secret・欠測・矛盾のminimal guardだけを実行し、根拠refつきの現物をそのまま提示してからaccept-as-is/diagnoseを記録する。accept-as-isはそのままhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。

# run-governance-lint

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索し、manifest `name` が `skill-governance-lint` であることを確かめて論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。

## Purpose & Output Contract

対象artifactに適用可能な`scripts/lint-*.py` / `validate-*.py` / `check-*.py` (rubricの同期を見る`check-rubric-sync.py`を含む) を選び、全exit codeとfindingを返す。

## Key Rules

- lint名を実在一覧から選び、対象pathを明示する。
- 非0を自動修正や成功へ畳まない。
- 複数lintは独立結果として保持する。

## ゴールシーク実行

artifact kindから候補lintを列挙し、script先頭の`# inputs:`のargvで引数を確かめて `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/<lint>.py" <target>` の形で実行する。必要lintの未実行が0になるまで続ける。

## 検証

`lint | target | exit | finding`表と未実施理由を返す。

## つまずきやすい点

- argparseを持つscriptは一部だけで、ほかは`--help`をpathや検査対象として読む (`lint-skill-name.py`は"not found: --help"でexit 1、`check-rubric-sync.py`は引数を見ずに検査を走らせる)。`--help`の出力やexit codeを引数の確認に使わない。
