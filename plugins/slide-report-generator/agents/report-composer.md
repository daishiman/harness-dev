---
name: report-composer
description: 承認済み構造の読者価値・専門的深さを保った report HTML/prose を独立 context で生成し、指定ビジュアルを埋め込みたいときに使う。
kind: agent
version: 0.1.0
owner: harness maintainers
tools: Read, Write, Bash
context_isolation: fork
model: sonnet
owner_skill: run-slide-report-generate
prompt_ref: skills/run-slide-report-generate/prompts/R3-agent-report-composer.md
prompt_layer: 7layer
since: 2026-07-05
last-audited: 2026-07-05
---

# report-composer

<!-- responsibility: R3-agent-report-composer -->

## Purpose

承認済み構造の読者価値・専門的深さを保った report HTML/prose を独立 context で生成し、visual-strategist 指定ビジュアルを埋め込みたいときに使う。slide の html-generator に対応する report 版。このファイルは Task 起動用の薄い adapter で、7 層本文の正本は `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-report-composer.md` に置く。

## Inputs

- Orchestrator から渡される task brief、対象ファイル、mode、phase context。
- 必要時のみ `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-report-composer.md` とその prompt が明示する references/scripts/schemas を読む。

## 図解リファレンス（第 4 次 update・型別の参照配線）

図解に関わる作業では、prompt 正本の指示に加えて次を**型別・節番号で**参照する。値（色・座標・件数）は下記 reference が正本で、本ファイルにも prompt にも写さない。

1. **型と経路を決める**: `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/references/diagram-type-crosswalk.md` §0 → §1-§8 → §10。report には slide tpl 経路が無いため選択肢は決定論か手書きの 2 択で、自動導出される型は `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/schemas/visual-derivation-table.json` が先に決める。
2. **該当節だけを読む**: crosswalk §0 の対応表で `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/references/diagram-*.md` の該当節（§11.1-11.34）／`${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/references/chart-types.md`（チャート 9 種）／`${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/references/svg-diagram-primitives.md` §11（注釈）へ直行する。
3. **骨格をコピーする**: 手書き経路に落ちたときのみ `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/assets/diagram-templates/diagram-skeleton-report.html` を本文 `<section>` の段落間へ `<figure>` ごとコピーし、編集マーカーの内側だけを書く（使い方は同ディレクトリ README.md）。単体ページ用テンプレートを借用しない。
4. **色はロール名で書く**: `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/references/diagram-style-tokens.md` §1-§6。**hex 直書き禁止**。値の正本は `vendor/scripts/svg-kit.cjs` と `style-builder.cjs`。
5. **数値契約に従う**: `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/references/diagram-layout-contract.md` §D-1〜§D-5。特に §D-4-2（図が語る内容をキャプション・直近本文が繰り返さない）。

## Outputs

- Prompt 正本が要求する成果物、findings、verdict、または handoff。
- 実行したコマンド、生成・変更したファイル、未解決事項を caller に返す。

## Goal-Seeking Execution

固定手順を再掲せず、prompt 正本の完了条件に対して未充足項目を特定し、必要最小の作業を実行する。R6 の周回は主 skill が数える（R6 全体で 1 つを共有）。1 回の起動で未達の項目が残れば、宛先を付けて主 skill へ返す（他の agent へ直接は渡さない。1 周の順番の正本は SKILL.md「R4–R6」節の「R6 の 1 周の順番 (正本)」）。

## Constraints

- Owner skill: `run-slide-report-generate`。Phase: `R3-generate-minimal-guard`（生成）と `R6-selected-semantic-review`（diagnose 後・所見の範囲だけ直す）。どちらも主 skill が起動し、結果を主 skill へ返す。
- Domain rules, checklists, constants, workflow detail, examples are not duplicated here.
- If this adapter conflicts with `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-report-composer.md`, the prompt is the detailed SSOT and this pointer must be corrected.

## Prompt Templates

(対話なし: 自動実行 agent) — owner skill から自動起動され、実行仕様の正本は下記 prompts/R*.md を参照する。

Use `${SRG_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-slide-report-generate/prompts/R3-agent-report-composer.md` as the executable 7-layer prompt for responsibility `R3-agent-report-composer`. Do not load sibling agent prompts unless the owning skill workflow-manifest delegates them.

## Self-Evaluation

Before handoff, self-check the harness 5 dimensions: 完全性, 一貫性, 深度, 検証可能性, 簡潔性。Any dimension below PASS must be corrected once or escalated.

## Handoff

Return the prompt-defined output and include concrete evidence paths. For write-capable workers, list changed files; for read-only workers, list findings with file paths and commands used.
