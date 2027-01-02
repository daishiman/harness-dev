---
name: run-intake-option-catalog
aliases:
  - ref-intake-option-catalog
description: 外部連携カタログを参照して候補を選択肢化したいとき、purpose.json を基に options.json を生成したいときに使う。
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
  - AskUserQuestion
kind: run
prefix: run
goal_seek:
  engine: inline
  fork: inline
user-invocable: true
disable-model-invocation: false
effect: local-artifact
source: plugins/skill-intake
source-tier: internal
last-audited: 2026-05-24
audit-trigger: monthly
hierarchy_level: L1
rubric_refs: []
owner: team-platform
since: 2026-05-22
version: 0.1.0
responsibility_refs:
  - prompts/R1-search-summarize.md
schema_refs:
  - schemas/output.schema.json
manifest: references/resource-map.yaml
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: "生成された output/<hint>/options.json が schemas/output.schema.json 準拠で scripts/validate-options-json.py が exit 0 になる (selected_integrations と rejected の 2 配列、selected の各要素に id・name・tier ∈ {required, optional}、rejected の各要素に空白だけでない reason)。違反は exit 1。"
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: "selected_integrations と rejected の全 id が plugin 共有 references/integration-catalog.md の「サービス一覧」の id 列にあり、同じ id が 2 回出てこないことを scripts/validate-options-json.py が照合し、カタログ外の id は exit 1 になる。"
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: "スキル全体がユーザ目的(purpose.json の verb_object に親和する連携を読み取り専用カタログから過不足なく引き当て、tier=required を漏れなく確定させ後続 phase の責務分離を崩さない)を最適に反映し、カタログ参照と options.json 生成のみへ責務が最小化されていること。"
      verify_by: elegant-review
    - id: OUT2
      loop_scope: outer
      text: "対話可能な実行環境で purpose.json とカタログから導出した候補を AskUserQuestion で1問ずつ直列提示し、実ユーザーの selected / rejected 回答と却下 reason を取得して options.json へ反映できることを live trial 証拠で確認する。"
      verify_by: live-trial
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# run-intake-option-catalog

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

intake の Phase 6 (呼び出し元は `run-skill-intake`)。`purpose.json` の `true_purpose.verb_object` を起点に、plugin 共有の連携カタログ (Slack・Notion・Gmail・Google Drive など 13 件) から候補を引き、利用者の選択を経て `options.json` を作る。カタログは読むだけで、書くのは `options.json` だけ。連携の実行・認証・公開は後続の phase が受け持つ。

- 入力: `purpose.json`、カタログ (場所は `references/integration-catalog-pointer.md`)。
- 出力: `output/<hint>/options.json` (`schemas/output.schema.json` 準拠。形は「出力 JSON 形式」)。
- 完了: tier=required の候補がすべて selected か reason 付きの rejected で確定し、利用者が選択肢の確認に答え、`validate-options-json.py` が exit 0。

## Key Rules

1. 候補はカタログの「サービス一覧」の `id` 列から取る: カタログ外の連携を足さず、カタログも書き換えない。要る連携がカタログに無いときは options.json に書かず、skill 拡張の要望として呼び出し元へ返す。
2. 各候補に tier を付ける: `required` か `optional`。判定は `references/tier-criteria.md`。
3. 除外には reason を残す: tier=required も利用者が明示すれば除外してよい。そのときも reason を空にせず、要素に `tier: "required"` を書いて下流の判断材料にする。
4. AskUserQuestion は 1 問ずつ: 束ねると、どの候補への答えかが曖昧になる。
5. plugin 規模の入力は明示されたときだけ書く: ヒアリングで hook・command など複数の部品の構想が出たときだけ `plugin_scale` と `component_requests[]` を転記する。無指定は plugin 規模でないとみなされる。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。

## 出力 JSON 形式

```json
{
  "selected_integrations": [{"id": "notion", "name": "Notion", "tier": "required"}],
  "rejected": [{"id": "slack", "reason": "完了の通知は要らない"}]
}
```

- `id` はカタログの `id` 列の値、`name` はその行の「サービス」列の表示名。
- `rejected[]` の要素には `name` と `tier` も書ける。
- 任意: `plugin_scale` (boolean) と `component_requests[]` (string[]。skill・hook・command・agent・mcp など)。`run-intake-next-action` の `decide-mode.py` が mode P の判定に読む。
- 制約の正本は `schemas/output.schema.json`。

## スクリプトの呼び出し

```bash
python3 "$PLUGIN_ROOT/skills/run-intake-option-catalog/scripts/validate-options-json.py" output/<hint>/options.json
```

`PLUGIN_ROOT` は Runtime root contract のとおり解決する。

| exit | 意味 | 次の動き |
|---|---|---|
| 0 | schema・カタログの id・重複のどれにも違反しない | 完了チェックリストの残りを確かめる |
| 1 | 違反 (stderr に `FAIL:` を全項目) | 形の違反は直して再実行する。カタログ外の id は Key Rule 1 のとおり要望として返す |
| 2 | 引数・ファイル・JSON の誤り、またはカタログが読めない | 止めて呼び出し元へ返す |

## ゴールシーク実行

### ゴール (Goal)

purpose.json の verb_object に対し、tier=required の候補がすべて確定し、除外には reason が残った `options.json` が `output/<hint>/` にあり、`validate-options-json.py` が exit 0 の状態。

### 目的・背景 (Why)

Phase 6 で連携の選択が漏れると、後続 phase (可視化・mode 判定・実装計画) が options.json を当てにできなくなる。tier=required の扱いを確定させておくと、後段の実装 skill と評価 skill の責務分離が崩れない。

### 完了チェックリスト (Checklist)

- [ ] `purpose.json` の `true_purpose.verb_object` と `time_freed_intent` を読んだ
- [ ] カタログを読み、verb_object に合う候補を `id` 列から列挙した
- [ ] 各候補に `tier`・`id`・`name` を付け、tier=required の漏れが無い
- [ ] AskUserQuestion で候補を示し、selected / rejected の判断を得た
- [ ] rejected の全項目に空でない `reason` がある (tier=required の除外も同じ)
- [ ] plugin 規模の構想が明示されたときだけ `plugin_scale`・`component_requests[]` を書いた
- [ ] `validate-options-json.py` が exit 0

### ゴールシークループ

資源の条件: 律速は利用者の回答で、急ぐか使い切るかは急ぐ側 (候補は 1 問でまとめて示し、除外の reason を聞く問いだけを足す)。上限は 5 問 (`prompts/R1-search-summarize.md` 4.4)。避けたい止まり方は、tier=required の候補が未確定のまま上限に達すること。そのときは未確定の候補を添えて呼び出し元へ返す。

固定手順ではなく、上記チェックリストを停止条件とし、主スレッドで次を反復する。未充足項目を特定 → 候補の引き直し・追加の質問・reason の収集のどれかを選んで実行 → checklist で自己評価。

## Gotchas

1. カタログ外の id を似た id に書き換えて通さない: validator がカタログ外で exit 1 を返したとき、たとえば Linear の要望を `github` に置き換えると、利用者の求めと違う連携が後続へ流れる。要望として返す。
2. サービス名を id にしない: `Google Drive` は `name`、id は `google-drive`。表示名を id に書くと pattern 違反で exit 1 になる。

## Additional Resources

- `prompts/R1-search-summarize.md` — R1-catalog-lookup-and-options-emit 7 層プロンプト (Layer 1-7)
- `schemas/output.schema.json` — options.json 正本スキーマ
- `scripts/validate-options-json.py` — options.json を schema とカタログの id 列で検証する (exit 0 / 1 / 2)
- `references/integration-catalog-pointer.md` — plugin 共有 `references/integration-catalog.md` の場所
- `references/tier-criteria.md` — required / optional の判定基準
- `references/resource-map.yaml` — machine-readable リソース一覧
