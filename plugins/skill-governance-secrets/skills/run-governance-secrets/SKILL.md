---
name: run-governance-secrets
description: governance secret helperの利用可否を確認したいとき、key名とbackendを値を露出せず監査したいときに使う。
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
source: plugins/skill-governance-secrets
source-tier: internal
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: 実在helperの入口をheaderかhelpで確認してsecretの存在確認を値取得から分離しstdout stderr logへ値を出していない
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: key backend present value_exposed falseだけを報告し登録 更新 削除はユーザー承認後に限定している
      verify_by: evaluator
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実回答をmain contextで作成する。secret・欠測・矛盾のminimal guardだけを実行し、根拠refつきの現物をそのまま提示してからaccept-as-is/diagnoseを記録する。accept-as-isはそのままhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。

# run-governance-secrets

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索し、manifest `name` が `skill-governance-secrets` であることを確かめて論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。

## Purpose & Output Contract

`scripts/secrets/`のhelperを使い、secretの存在・backend・remediationだけを返す。

## Key Rules

- secret値をstdout/stderr、log、成果物へ出さない。
- key名とbackendを明示し、存在確認を値取得から分離する。
- 登録・更新・削除はユーザー承認後のみ行う。

## ゴールシーク実行

対象key/backend/helperを確定し、helperの入口を`scripts/secrets/README.md`とscript先頭のheaderで確かめる。値を返さずに存在だけを答える入口があるときだけ、それで存在を確かめる。その入口が無いときは、値を返す関数を呼んで存在を確かめることはせず、presentを`unverified`として理由を添える。不在なら値を尋ねず安全な登録手順を提示する。

## 検証

`key | backend | present (true / false / unverified と理由) | value_exposed=false`だけを報告する。

## つまずきやすい点

- repo rootの`scripts/secrets/`にも同名のhelperがあり、中身はplugin側と違う。cwdからの相対pathで呼ぶと別の版に当たるので、解決した`PLUGIN_ROOT`から呼ぶ。
