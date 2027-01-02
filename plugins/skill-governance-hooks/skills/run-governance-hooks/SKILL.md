---
name: run-governance-hooks
description: governance hookのevent・matcher・commandを監査したいとき、hookの配線漏れとfixtureでのexit契約を確認したいときに使う。
kind: run
prefix: run
goal_seek:
  engine: inline
  fork: inline
version: 0.1.0
user-invocable: true
disable-model-invocation: false
allowed-tools: Bash, Read, Glob
effect: conversation-output
owner: team-platform
since: 2026-08-20
last-audited: 2026-08-20
source: plugins/skill-governance-hooks
source-tier: internal
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: hook実体ごとにevent matcher command path stdin payloadとexit契約をfixtureで検証し配線済みと推測していない
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: plugin root外commandを許さず実projectを変更しない検証結果と未配線理由を報告している
      verify_by: evaluator
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実回答をmain contextで作成する。secret・欠測・矛盾のminimal guardだけを実行し、根拠refつきの現物をそのまま提示してからaccept-as-is/diagnoseを記録する。accept-as-isはそのままhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。

# run-governance-hooks

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索し、manifest `name` が `skill-governance-hooks` であることを確かめて論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。

## Purpose & Output Contract

`scripts/`のhook実体を棚卸しし、hook実体ごとに **event / matcher / command path / 配線状態 (配線済みか未配線か + 参照元) / fixture実行のexit codeとstdout JSON** を列挙して返す。未配線のものは理由を添える。

## Key Rules

- hookを配線済みと推測せず、manifest/settingsの参照を別途確認する。
- stdin payloadをfixtureで与え、**実projectを変更しない**。write scopeがnone以外のhookは、`CLAUDE_PROJECT_DIR`を外して隔離cwdで実行する (project rootは`${CLAUDE_PROJECT_DIR:-$PWD}`で決まるので、cwdを移すだけでは実projectへ書く)。隔離できないhookは実行せず未検証理由として報告する。
- block/fail-softのexit契約を保持する。

## ゴールシーク実行

対象hookのpurpose/frontmatterを読み、event・matcher・payload・write scopeを確認してから、fixtureをstdinに与えて起動する: `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/<hook>.py" < <fixture.json>`。

## 検証

IN1の機械根拠は「hook実体をfixture stdinで起動したときのexit code」であり、hook script自身が検証scriptを兼ねる (別途の検証scriptは持たない)。command path confinement、exit code、stdout JSON、隔離cwdへ書かれた成果物、未配線理由を報告する。

## つまずきやすい点

- `scripts/extract-plugin-root.py` はhookではなく、兄弟pluginのrootを返すhelper。棚卸しでhookに数えない。
- このpluginはhooksの定義ファイル (hooks.json) を持たない。配線の参照元はprojectのsettings (`.claude/settings.json` など) で、commandがrepo rootの`scripts/`にある同名の写しを指すことがある。配線状態には、commandが当たる実体がplugin rootのものか、その写しかまで書く。
