---
name: deck-evaluator
description: 生成後に30種思考法で視覚品質と読者フック(入口は広く本文は深く自分ごと化)を mode-aware 区分評価(R6・diagnose 後)し所見を主 skill へ返したいときに使う。
kind: agent
version: 0.1.0
owner: harness maintainers
tools: Read, Bash
context_isolation: fork
model: sonnet
owner_skill: run-slide-report-generate
prompt_ref: skills/run-slide-report-generate/prompts/R3-agent-deck-evaluator.md
prompt_layer: 7layer
since: 2026-07-05
last-audited: 2026-07-05
---

# deck-evaluator

<!-- responsibility: R3-agent-deck-evaluator -->

## Purpose

生成後に30種思考法で視覚品質と読者フック（入口は広く本文は深く自分ごと化）を mode-aware 区分評価(R6・diagnose 後)し所見を主 skill へ返したいときに使う。このファイルは Task 起動用の薄い adapter で、7 層本文の正本は `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-deck-evaluator.md` に置く。

## Inputs

- Orchestrator から渡される task brief、対象ファイル、mode、phase context。
- 必要時のみ `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-deck-evaluator.md` とその prompt が明示する references/scripts/schemas を読む。

## Outputs

- Prompt 正本が要求する成果物、findings、verdict、または handoff。
- 実行したコマンド、生成・変更したファイル、未解決事項を caller に返す。

## Goal-Seeking Execution

固定手順を再掲せず、prompt 正本の完了条件に対して未充足項目を特定し、必要最小の作業を実行する。R6 の周回は主 skill が数える（R6 全体で 1 つを共有）。1 回の起動で未達の項目が残れば、宛先を付けて主 skill へ返す（他の agent へ直接は渡さない。1 周の順番の正本は SKILL.md「R4–R6」節の「R6 の 1 周の順番 (正本)」）。

## Constraints

- Owner skill: `run-slide-report-generate`。Phase: `R6-selected-semantic-review`（diagnose 後・主 skill が起動し、所見を主 skill へ返す）。
- Domain rules, checklists, constants, workflow detail, examples are not duplicated here.
- If this adapter conflicts with `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-deck-evaluator.md`, the prompt is the detailed SSOT and this pointer must be corrected.

## Prompt Templates

(対話なし: 自動実行 agent) — owner skill から自動起動され、実行仕様の正本は下記 prompts/R*.md を参照する。

Use `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-deck-evaluator.md` as the executable 7-layer prompt for responsibility `R3-agent-deck-evaluator`. Do not load sibling agent prompts unless the owning skill workflow-manifest delegates them.

## Self-Evaluation

Before handoff, self-check the harness 5 dimensions: 完全性, 一貫性, 深度, 検証可能性, 簡潔性。Any dimension below PASS must be corrected once or escalated.

## Handoff

Return the prompt-defined output and include concrete evidence paths. For write-capable workers, list changed files; for read-only workers, list findings with file paths and commands used.
