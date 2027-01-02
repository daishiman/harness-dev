---
name: assign-notion-fidelity-evaluator
description: Notion ページを描画した後、公開する直前に粒度を検証したいとき、info-collector-agent ページと同等の section 充足度を section_canonical_map 基準で機械検証したいときに使う。
allowed-tools:
  - Read
  - Bash(python3 *)
  - Grep
  - Glob
kind: assign
pair: run-notion-intake-publish
user-invocable: false
context: fork
effect: conversation-output
source: plugins/skill-intake
source-tier: internal
last-audited: 2026-05-24
audit-trigger: template-change
hierarchy_level: L1
# 以前の rubric_refs: [ref-output-routing] は外した。ref-output-routing は出力先 adapter を選ぶ契約で
# rubric.json を持たず、出力先が固定のローカルファイルのこの skill とは関係が無い (harness-aor)
completeness_exempt:
  - "rubric: 採点は rubric.json の観点別採点ではなく、重みを references/granularity-rubric.md、閾値を references/fidelity-check-rules.md に置き、scripts/validate-notion-fidelity.py が決定論で算出する (harness-aor)"
role_suffix: evaluator
owner: team-platform
since: 2026-05-22
version: 0.1.0
responsibility_refs:
  - prompts/R1.md
  - prompts/R2.md
  - prompts/R3.md
schema_refs:
  - schemas/output.schema.json
manifest: workflow-manifest.json
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: validate-notion-fidelity.py が granularity_score を char_bounds 30%(section_text_length 計測値・json.dumps 長でない)+ required_fields 充足 40% + viz_slots(mandatory=true のみ)30% で算出し、overall_score を fidelity-check-rules.md の閾値 pass≥0.85/warn≥0.70/fail<0.70 で verdict 判定して exit 0/1/2 を返す決定論が test/script で機械検証できる
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: 生成される output/<hint>/fidelity-report.json が schemas/output.schema.json に適合し sections[].present/granularity_score/missing_slots/excess_slots と overall_score/verdict を保持し、verdict=fail(exit 2)でも fidelity-report.json/.md を空でなく書き出す(fail-fast ≠ silent-fail)
      verify_by: lint
    - id: OUT1
      loop_scope: outer
      text: 本スキルが構造粒度の fidelity 検証に責務を単一化し、canonical を section_canonical_map.json からの派生スナップショット(手書き禁止)のみで参照、intake 内容妥当性・スキーマ存在検査・Notion API 経由公開へ越境せず JSON 構造比較のみ(認証情報不保持)を貫く設計になっている
      verify_by: elegant-review
runtime_root_policy: host-skill-path
---

# assign-notion-fidelity-evaluator

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

公開しようとする intake が `info-collector-agent` ページ (Notion page_id=35195d6503b781788e31f59b4e05e705) と同じ section 粒度を保っているかを、`references/canonical-page-snapshot.json` との JSON 構造比較で決定論的に判定する fidelity ガード。Notion API は呼ばない。

- 呼び出し元: 公開 pipeline (`scripts/intake_publish_pipeline.py`。`run-notion-intake-publish` が起動する)。render の後・quality_gate の前に `validate-notion-fidelity.py <入力> --out-dir output/<hint> --blocks output/<hint>/notion-blocks.json` を走らせ、exit 0 (pass) 以外は warn も含めて exit 2 で止め、Notion への変更へ進ませない。
- 入力: 次のどれかの JSON と、`references/canonical-page-snapshot.json` (plugin root の `references/section_canonical_map.json` からの派生物)。

  | 入力 | 判定の中身 |
  |---|---|
  | `publication` を持つ `output/<hint>/intake.json` (Phase 9 の公開写し) | 粒度は採点しない。本文・図・`--blocks` が Phase 9 の内容と一致するかだけを見る |
  | `legacy_publication` を持つ `output/<hint>/intake.json` (旧形式の公開写し) | 中の `legacy_context` を 12 section で採点し、本文と `--blocks` の一致も見る |
  | `output/<hint>/context.json` (公開写しを持たない intake) | 12 section で採点する |

- 出力: `fidelity-report.json` (`sections[]`、`overall_score`、`verdict ∈ {pass, warn, fail}`。`sections[]` は採点したとき 12 件、`publication` の照合では `phase9_publication` の 1 件) と、人が読む `fidelity-report.md`。出力先の既定は入力 JSON と同じ directory。
- exit: pass=0 / warn=1 / fail=2 / 引数の誤りや入力の不在=64。fail でも JSON と MD を書き出す (fail-fast ≠ silent-fail)。例外は同梱スキーマの不備による exit 2 で、stderr に「同梱スキーマの不備」を出し、report は書かない (前回の report が残っていても今回の結果ではない)。

## Key Rules

1. 責務は構造粒度の比較だけ。intake の内容の妥当性は `run-skill-intake` (finalize の quality_gate)、schema 検査は `intake.schema.json`、Notion への書き込みは公開 pipeline の `publish_notion_page.py` が受け持つ。
2. canonical の正本は plugin root の `references/section_canonical_map.json`。本 skill の snapshot はその派生物なので手で書かない。正本を変えたら「保守作業」の手順で作り直す。
3. Notion API を呼ばず、認証情報を扱わない。
4. 判定は `scripts/validate-notion-fidelity.py` が決定論で行う。重み (char_bounds 30% / required_fields 40% / viz_slots 30%) は `references/granularity-rubric.md`、閾値 (pass≥0.85 / warn≥0.70 / fail<0.70) と呼び出し元の扱いは `references/fidelity-check-rules.md` を正本とする。
5. viz_slots は `mandatory=true` のものだけで減点する。`mandatory=false` の欠落は warnings に残すだけ。
6. char_bounds は `section_text_length()` が数える本文相当の文字数で比べる (json.dumps の長さではない)。

## ゴールシーク実行

### ゴール (Goal)

入力の intake JSON について `fidelity-report.json` と `fidelity-report.md` が書き出され、verdict と exit code が閾値どおりに決まり、呼び出し元がその exit code だけで公開の可否を決められる状態。

### 目的・背景 (Why)

公開後の人のレビューで「section が欠けている」「粒度が粗い」と分かると、intake の作り直しと再公開の手戻りが出る。Notion の認証を使わず JSON 構造だけで決定論的に比べれば、公開の前に安く止められ、canonical を変えたときの追従漏れも同じ仕組みで見つかる。

### 完了チェックリスト (Checklist)

- [ ] `validate-notion-fidelity.py` が exit 0/1/2 のどれかで終わり (同梱スキーマの不備を除く)、出力先に `fidelity-report.json` と `fidelity-report.md` がある (fail でも両方ある)
- [ ] `fidelity-report.json` が `schemas/output.schema.json` に合う
- [ ] verdict が `references/fidelity-check-rules.md` の閾値と合い、exit code と 1 対 1 に対応する
- [ ] `section_canonical_map.json` を変えたときは snapshot を作り直してある
- [ ] Notion API と認証情報に触れていない

### ゴールシークループ

- 未達は section 単位で見る。overall_score が足りないときは `fidelity-report.md` で score の低い section を確かめ、intake 側 (`/intake-revise` か、該当 phase のやり直し) で埋めてから公開をやり直す。本 skill は intake JSON を書き換えない。
- score が高いのに fail のときは `forced_fail` を見る。`absence_behavior=block` の section が丸ごと無いと、score に関係なく fail になる。
- 資源の条件: 律速は intake 側の埋め直し (利用者との対話) で、本 skill の判定は 1 回数秒で終わる。急ぐか使い切るかは呼び出し元の公開側が決め、本 skill のやり直しの上限は 3 回 (`max_iterations`)。避けたい止まり方は、score の低い section を示さずに fail だけを返すこと。上限で pass しないときは、score の低い section と report の path を利用者に示して止める。

### 実行コマンド (要点)

```bash
# 手で確かめるとき。公開 pipeline は同じ引数で自動的に走らせる。
# 公開写しを持たない intake では、intake.json を context.json に替える。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/assign-notion-fidelity-evaluator/scripts/validate-notion-fidelity.py" \
  "output/<hint>/intake.json" --out-dir "output/<hint>" --blocks "output/<hint>/notion-blocks.json"
# exit 0 = pass / 1 = warn / 2 = fail または同梱スキーマの不備 / 64 = 引数の誤りや入力の不在

# score だけを見るとき (canonical を変えた後の追従確認など)。公開写しの intake.json には使えない。
# 入力が無くても 0.0 を出して exit 0 になるので、先に context.json があることを確かめる。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/assign-notion-fidelity-evaluator/scripts/extract-granularity-score.py" \
  "output/<hint>/context.json"
```

### 保守作業: snapshot の作り直し

`section_canonical_map.json` を変えた plugin の開発 repo で 1 回走らせる。公開の実行時には走らせない。`--source` と `--out` は省く (script が自分の位置から plugin 内の正本と snapshot を解決し、`derived_from.path` を plugin root 相対で記録する)。

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/assign-notion-fidelity-evaluator/scripts/extract-canonical-snapshot.py"
```

## Gotchas

1. script 単体の exit 1 (warn) を「公開してよい」と読まない。公開 pipeline は exit 0 以外をすべて止める。
2. pipeline は `--out-dir output/<hint>` を渡すので、report は intake.json の隣に置かれる。手で別の出力先を指定すると、pipeline が残した report と見比べられなくなる。
3. snapshot を手で直すと、正本との差が見えないまま判定だけが変わる。作り直しは `extract-canonical-snapshot.py` だけで行う。

## Additional Resources (Progressive Disclosure)

| 用途 | パス | when_to_read |
|---|---|---|
| 責務別 prompt (R1: canonical-snapshot-extraction) | `prompts/R1.md` | 正本から snapshot を作る規則を確かめるとき |
| 責務別 prompt (R2: fidelity-check) | `prompts/R2.md` | section の粒度比較と verdict 判定の規則を確かめるとき |
| 責務別 prompt (R3: delta-report) | `prompts/R3.md` | `fidelity-report.md` の形と stderr の文面を確かめるとき |
| 正本構造マップ | `references/canonical-page-snapshot.json` | 各 section の required_fields / char_bounds / viz_slots を見るとき |
| スコア算出ルール | `references/granularity-rubric.md` | 0-100 score の重み付けを確かめるとき |
| verdict 閾値 | `references/fidelity-check-rules.md` | pass/warn/fail の境界と呼び出し元の扱いを確かめるとき |
| 量産規約 | `references/abstraction-contract.md` | `canonical_page_id` や閾値のテンプレ変数を差し替えるとき |
| 読み順マップ | `references/resource-map.yaml` | references 全体の読み順を確かめるとき |
| 機械可読フロー定義 | `workflow-manifest.json` | Step/Gate/Phase の entryHook/exitHook/dependsOn を確かめるとき |
| 出力スキーマ | `schemas/output.schema.json` | `fidelity-report.json` の必須キーを確かめるとき |

### 関連スキル

- `run-skill-intake` — canonical の正本 `references/section_canonical_map.json` を持つ
- `run-notion-intake-publish` — 公開 pipeline を起動する。pipeline が render の後に本 skill の `validate-notion-fidelity.py` を走らせる
