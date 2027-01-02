---
name: run-intake-kickoff
description: intake セッション起動直後にパターン・深度・痛点 3 軸を確定したいとき、run-skill-intake から phase 1 として呼ばれて kickoff.json を生成したいときに使う。
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
  - AskUserQuestion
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
version: 0.1.0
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
      text: 生成された output/<hint>/kickoff.json が schemas/output.schema.json 準拠かつ scripts/validate-kickoff-json.py exit 0 で、pattern/depth/skill_name_hint/pain_ranking の4項目と qa_log[] を充足する
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: skill_name_hint が pain の動詞+目的語から作った kebab-case (^[a-z0-9]+(-[a-z0-9]+)*$) で、形式を scripts/validate-kickoff-json.py が検査して違反は exit 1 になる。社名・個人名は形式では判定できないため、生成時に Key Rule 5 で除く
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: 本スキルが「セッション起動・3軸(pattern/depth/pain)確定・kickoff.json emit」に責務を絞り、5軸シート充足・深掘り(Phase5)・可視化・mode判定へ逸脱せず、AskUserQuestion を完全直列で発行する設計になっている
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# run-intake-kickoff

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

intake の Phase 1 (呼び出し元は `run-skill-intake`)。初期発話から 3 軸 (pattern A-E / depth / pain ranking) を AskUserQuestion で確定し、後続 phase の起点になる `kickoff.json` を作る。5 軸シート (`run-intake-interview`)・深掘り (Phase 5)・可視化 (`run-intake-visualize`)・mode 判定 (`run-intake-next-action`) は行わない。

- 入力: 初期発話 (自由記述。orchestrator から渡される)。
- 出力: `output/<hint>/kickoff.json` (`schemas/output.schema.json` 準拠。形は「出力 JSON 形式」)。
- 完了: 「完了チェックリスト」がすべて満たされ、`validate-kickoff-json.py` が exit 0。

## Key Rules

1. 3 軸だけを確定する: pattern / depth / pain ranking。仮説検証 (assumption-challenger)・6 軸プロファイル (user-profiler)・5 軸シート (`run-intake-interview`)・深掘り (Phase 5) には踏み込まない。「真の課題は?」のような深掘りをここで聞くと、後の phase と同じ問いが重なり同意ループを招く。
2. AskUserQuestion は 1 問ずつ: Q1 (pattern) → Q2 (depth) → Q3-N (pain) の順。束ねると認知負荷が上がり、回答の質が落ちる。
3. 語彙は beginner 既定: 初対面のため平易語を使う (`vocabulary_tier` の確定は後続 phase の責務)。
4. 口語→技術用語の軽い整形はしてよい: 「定型作業」→「ルーチンタスク」など。本旨の改変・要約はせず、生回答を `qa_log[]` に残す。
5. skill_name_hint に固有名詞を書かない: 社名・個人名は後続成果物全体に広がるので、variable_abstraction (`prompts/R1-main.md` 4.3) で抽象化する。kebab-case の形式は validator が見るが、固有名詞かどうかは形式では判定できない。
6. pattern E (不明) は正当な選択肢: 確定できないときは E で進め、Phase 8 Gate A で再判定する。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。

## 出力 JSON 形式

```json
{
  "pattern": "A|B|C|D|E",
  "depth": "quick|standard|detailed",
  "skill_name_hint": "<kebab-case>",
  "pain_ranking": [{"task": "...", "frequency_per_week": 3, "minutes_per_run": 30}],
  "initial_utterance": "...",
  "timestamp": "ISO8601",
  "qa_log": [{"question": "...", "answer": "..."}]
}
```


`pain_ranking` は 1〜3 件、`qa_log` は 1 件以上。制約の正本は `schemas/output.schema.json`。

## ゴールシーク実行

### ゴール (Goal)

初期発話を起点に `output/<hint>/kickoff.json` が `schemas/output.schema.json` 準拠で生成され、`validate-kickoff-json.py` exit 0、4 項目 (`pattern` / `depth` / `skill_name_hint` / `pain_ranking`) すべて充足、`qa_log[]` に Q&A 時系列を保存した状態。

### 目的・背景 (Why)

3 軸が曖昧なまま後続 phase に進むと、interview の質問数が爆発し、profile / 5 軸シート / 可視化が手戻りする。固定手順では初期発話の粒度・ユーザーの語彙差・痛点列挙数に脆く、未充足軸を都度埋めるゴールシークが必要。本スキルは制御フェーズの第一歩として「最小 3 軸の合意」を機械検証可能な形で固定する。

### 完了チェックリスト (Checklist)

- [ ] 初期発話を改変・要約せず受領し、整形後文も本旨保持
- [ ] Q1 で `pattern` ∈ {A, B, C, D, E} を 1 つ選択 (E 許容、`references/pattern-catalog.md` 提示後)
- [ ] Q2 で `depth` ∈ {quick, standard, detailed} を確定 (`references/depth-criteria.md` 提示後)
- [ ] Q3-N で `pain_ranking[]` を 1〜3 件、各要素に `task` / `frequency_per_week` / `minutes_per_run` を充足 (`references/pain-ranking-template.md` 準拠)
- [ ] `skill_name_hint` を pain の動詞 + 目的語から kebab-case で生成 (固有名詞なし)
- [ ] AskUserQuestion を並列発行していない (完全直列)
- [ ] `python3 "$PLUGIN_ROOT/skills/run-intake-kickoff/scripts/validate-kickoff-json.py" output/<hint>/kickoff.json` が exit 0 (`PLUGIN_ROOT` は Runtime root contract のとおり解決する。exit 1=schema 違反で stderr に全項目、2=引数・ファイル・JSON の誤り)
- [ ] `qa_log[]` に質問・回答ペアが時系列で保存され、ユーザー回答は生のまま
- [ ] 本スキルの責務外 (5 軸シート充足・深掘り・mode 判定) に踏み込んでいない

### ゴールシークループ

資源の条件: 律速は利用者の回答で、急ぐか使い切るかは急ぐ側 (3 軸を最小の問いで合意し、詳しい聞き取りは後続 phase に回す)。上限は 10 問 (`prompts/R1-main.md` 4.4)。避けたい止まり方は、pattern を決めきれずに止まること。そのときは E で進む。

固定手順ではなく、上記チェックリストを停止条件とし、主スレッドで次を反復する。未充足軸を特定 → 次に出す AskUserQuestion (3 択 + 自由入力) を立案 → 回答取得 → `qa_log[]` 追記 → checklist 自己評価。`workflow-manifest.json` の phase 順 P1-pattern → P2-depth → P3-pain → P4-emit に従い、各 phase の `fatal_exit_codes` を検出したら止めて未充足項目を stderr に列挙する。

## Gotchas

1. validator の FAIL を自分で埋めない: FAIL のときは stderr の不足項目を利用者に示し、LLM の判断で値を足さない。
2. 痛点が 4 件以上挙がったら上位 3 件に絞る: schema の `maxItems=3` で validator が落とす。絞り方は `references/pain-ranking-template.md`。

## Additional Resources

- `workflow-manifest.json` — P1-P4 phase 定義・dependsOn・entryHook/exitHook・fatal_exit_codes
- `prompts/R1-main.md` — R1-pattern-depth-pain-confirm 7 層プロンプト (Layer 1-7)
- `schemas/output.schema.json` — kickoff.json 正本スキーマ
- `references/pattern-catalog.md` — pattern A-E の選択肢と判定基準
- `references/depth-criteria.md` — quick / standard / detailed の判断基準
- `references/pain-ranking-template.md` — 痛点構造化フォーマット
- `references/resource-map.yaml` — machine-readable リソース一覧
- `scripts/validate-kickoff-json.py` — kickoff.json を schema の制約で検証する (exit 0 / 1 / 2)
- 後続 phase: `run-intake-interview` (5 軸シート), `run-intake-visualize`, `run-intake-next-action`, `run-intake-finalize`
