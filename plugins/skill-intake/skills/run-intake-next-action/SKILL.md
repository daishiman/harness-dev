---
name: run-intake-next-action
description: intake の結果から harness-creator か plugin-dev-planner への引き渡しモードを判定して next-action.json を生成したいとき、Notion 公開の完了を確かめてから A/B/C/D/E/P のどれかを決定論的に確定したいときに使う。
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
prefix: run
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
      text: scripts/decide-mode.py が LLM・乱数・時刻を使わずに references/mode-catalog.md の条件で mode を導出し、同じ 4 入力(summary/purpose/options/kickoff)から同じ (mode, reason) を返し、reason に判定条件を文字列で含む。LLM の後処理を加えた最終形の next-action.json が scripts/validate-next-action.py で exit 0 (schemas/output.schema.json・mode-catalog.md の phase・mode=D の分割案) になる
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: decide-mode.py が handoff 確定前に Notion 公開完了 precondition(notion-publish-result.json 存在 + notion-log.json.status=='published' + page_id の一致 + notion-log.json.intake_sha256 と今の intake.json の SHA-256 の一致)を確かめて不成立は exit 2 で停止し(逸脱B封鎖)、--allow-skip は INTAKE_ALLOW_SKIP_PUBLISH_GATE=1 が無ければ exit 2、入力の欠落・parse 不能と未知の kickoff.pattern は exit 3 になる。mode=D で split_candidates が空の最終形は validate-next-action.py が exit 1 にする。tests/scripts-plugins/test_skill_intake__decide_mode.py と plugins/skill-intake/tests/test_next_action_validator.py が確かめる
      verify_by: test
    - id: OUT1
      loop_scope: outer
      text: 本スキルが mode 判定と next-action.json 生成のみに責務を絞り、run-build-skill の作成 等のスキル生成スキルを起動せず(allowed-tools に Skill/Task を持たない)mode/handoff_phase を後続への推奨情報に留め、Notion 公開は実行せず完了を検証するだけ、Phase1 pattern 不一致時のみ対話で 1 問の追認を取る設計になっている
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# run-intake-next-action

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

intake の Phase 11 (呼び出し元は `run-skill-intake`)。Notion 公開の完了を確かめてから、4 つの intake JSON で引き渡しモードを決め、`next-action.json` に推奨として残す。mode A-E は `run-build-skill` 向け (`handoff_target="harness-creator"`)、mode P は `run-plugin-dev-plan` 向けの plugin 規模構想 (`handoff_target="plugin-dev-planner"`)。後続 skill の起動と Notion 公開そのものは行わない。

- 入力: `output/<hint>/` の `summary.json`・`purpose.json`・`options.json`・`kickoff.json` と、同じ directory の `notion-publish-result.json`・`notion-log.json`・`intake.json`。
- 出力: `output/<hint>/next-action.json` (`schemas/output.schema.json` 準拠。形は「出力 JSON 形式」)。
- 完了: 「完了チェックリスト」がすべて満たされ、`validate-next-action.py` が exit 0。
- 完了レポート: 次に実行する 1 コマンドを添える。mode P は `/plugin-dev-plan "<構想要約>" --intake-json output/<hint>/intake.json --next-action-json output/<hint>/next-action.json`、mode A-D は `harness_creator_handoff_phase` に対応する `run-build-skill` の起動案内。mode E は `/run-skill-intake` の P1 から再ヒアリングする案内。handoff 先の skill が環境に無い単独 install では「Notion ページ共有までが完了形。推奨アクションは開発環境 (repo clone) 用」の 1 行を入れる (実行できない推奨を完了形と取り違えさせないため)。

## Key Rules

1. mode は `scripts/decide-mode.py` が決める (条件の正本は `references/mode-catalog.md`)。LLM が mode を変えるのは、Rule 3 の後処理と、Rule 2 の追認で利用者が別の mode を選んだときだけで、そのときは `reason` に理由を書き足す。
2. 追認は不一致のときだけ 1 問。`kickoff.json.pattern` と mode が一致すれば `confirmed_with_user=false` のまま。不一致なら [質問ツールの読み替え](../../references/execution-contract.md#質問ツールの読み替え) に従い、利用者が mode を確認または選択したら `confirmed_with_user=true` とする。mode P は pattern (A-E) の外にあるため追認の対象になる。無人実行で追認が必要なら Rule 3 の後処理を済ませた暫定 mode と `confirmed_with_user=false` を保存し、追認が未完了であることをレポートに明記する。
3. decide-mode.py は `split_candidates` を空で返す。mode=D なら LLM が `purpose.json`・`summary.json` から分割案 (`name`・`responsibility`) を列挙し、挙げられなければ mode=E へ格下げして `reason` に理由を残す。分割案の補完と E への格下げは追認の前に行い、無人実行でも有効な推奨を残す。利用者が分割せずに単一スキルを選んだら、`multi_skill_suspicion=true` のまま A/B/C に確定し直す。mode P の `split_candidates` は planner R2 へ渡す任意の初期候補で、空でも格下げしない。
4. mode を変えたら `harness_creator_handoff_phase` を `references/mode-catalog.md` の右列に合わせる。validator がこの対応を照合する。mode P で渡す § は plugin 共通の `../../references/handoff-contract.md`「plugin-dev-planner 分岐 (mode P)」が正本。
5. `split_candidates[*].responsibility` に個人名・社名・固有プロダクト名を書かない (variable_abstraction)。
6. 推奨を出して止まる: `run-build-skill` の作成・`run-plugin-dev-plan` を起動しない (allowed-tools に Skill・Task が無い)。生成を始めるのは利用者の別の操作。
7. Notion 公開の完了は前提として確かめる: decide-mode.py は `notion-publish-result.json` があり、`notion-log.json.status=="published"` で、page_id が log・result・`intake.json` の `notion_target` と食い違わず、公開した内容が今の `intake.json` と同じとき (`notion-log.json.intake_sha256` が今の `intake.json` の SHA-256 と一致し、`published_input_sha256` が result と log で等しい) だけ進み、それ以外は exit 2 で止まる。digest を持たない以前の公開の記録も止める。そのときと公開後に `intake.json` が変わったときは、`/intake-publish <hint>` で同じページへ公開し直してから進める (記録の形は `../run-notion-intake-publish/references/republish-contract.md` の不変条件 5)。`--allow-skip` は CI・dry-run 用で、環境変数 `INTAKE_ALLOW_SKIP_PUBLISH_GATE=1` が無いと効かない。利用者の intake では使わず、公開を先に済ませる。

## Pre-choice usable artifact execution

Key Rules と「スクリプトの呼び出し」に従い、公開確認・候補の後処理・必要な追認・最終検査を行った next-action.json を main context で作成する。現物 path・digest・開き方を提示してから accept-as-is/diagnose を記録する。accept-as-is は提示した成果物の引き渡しで終了する。

## Post-choice selected improvement execution

提出済みの成果物に対する独立評価と、その所見に基づく改善は diagnose が記録されて `semantic_evaluator_started` へ遷移した場合に実行する。release/exhaustive には別の明示 event が必要。

## 出力 JSON 形式

```json
{
  "mode": "A|B|C|D|E|P",
  "reason": "kickoff.pattern=B を採用",
  "multi_skill_suspicion": false,
  "split_candidates": [{"name": "...", "responsibility": "..."}],
  "confirmed_with_user": false,
  "handoff_target": "harness-creator|plugin-dev-planner",
  "harness_creator_handoff_phase": "Step 1 (elicit)"
}
```

`split_candidates` 以外は必須。制約の正本は `schemas/output.schema.json`。

## スクリプトの呼び出し

`PLUGIN_ROOT` は Runtime root contract のとおり解決し、`H=output/<hint>` とする。decide-mode.py の後に Rule 2・3 の後処理をしてから、validate-next-action.py で最終形を検査する。

```bash
python3 "$PLUGIN_ROOT/skills/run-intake-next-action/scripts/decide-mode.py" \
  --kickoff "$H/kickoff.json" --purpose "$H/purpose.json" \
  --options "$H/options.json" --summary "$H/summary.json" \
  --out "$H/next-action.json"
python3 "$PLUGIN_ROOT/skills/run-intake-next-action/scripts/validate-next-action.py" "$H/next-action.json"
```

| script | exit 0 | その他の exit と扱い |
|---|---|---|
| `decide-mode.py` | `next-action.json` を書き、`mode=<X>` を出す | 2: Notion 公開の前提が無い (stderr の BLOCK 理由を見て公開を先に済ませる。公開後に `intake.json` が変わったときと digest の無い記録は、同じページへ公開し直す)。3: 入力の欠落・parse 不能、または `kickoff.pattern` が A-E・P 以外 |
| `validate-next-action.py` | 最終形が通った | 1: schema・phase の対応・mode=D の分割案の違反 (stderr の `FAIL:` をすべて直す)。2: 引数・ファイル・JSON の誤り |

## ゴールシーク実行

### ゴール (Goal)

Notion 公開の完了を確かめたうえで、4 つの intake JSON から決めた mode・`reason`・`handoff_target`・`confirmed_with_user` を持つ `next-action.json` があり、`validate-next-action.py` が exit 0 の状態。

### 目的・背景 (Why)

mode が曖昧なまま後続の `run-build-skill` に進むと、責務分割 (D) と生成パス (A/B/C) が崩れる。判定を `references/mode-catalog.md` と `scripts/decide-mode.py` に置いて属人化を防ぎ、Phase 1 の暫定 pattern と食い違うときだけ利用者に追認を取って、再現性と利用者の意図の両方を守る。

### 完了チェックリスト (Checklist)

- [ ] `decide-mode.py` が exit 0 (exit 2 なら Notion 公開を先に済ませ、`--allow-skip` で迂回していない)
- [ ] `reason` に判定条件が文字列で入っている
- [ ] Rule 2 に従って `confirmed_with_user` を記録し、必要な追認が未完了ならレポートに明記した
- [ ] mode=D は分割案を列挙したか、mode=E へ格下げした (Rule 3)
- [ ] `split_candidates[*].responsibility` に固有名詞が無い
- [ ] `validate-next-action.py` が exit 0
- [ ] 完了レポートに次の 1 コマンドを添え、単独 install なら完了形の 1 行を入れた

### ゴールシークループ

資源の条件: 判定は script が行う。主スレッドは Rule 2・3 の後処理と最終形の検査を行い、公開の前提と追認の扱いは Key Rules に従う。

`workflow-manifest.json` の `fatal_exit_codes` に該当したら止め、未充足項目を stderr に示して呼び出し元へ返す。`validate-next-action.py` が exit 1 を返した場合は、stderr の `FAIL:` を直して再検査する。追認済みの回答は再利用し、質問を繰り返さない。最初の検査を含めて 3 周で通らなければ止め、残った違反を呼び出し元へ返す。

## Gotchas

1. 判定表に当たる条件が無くても decide-mode.py は止まらない: `kickoff.pattern` をそのまま採り、verb_object が空なら E、連結語 (` と `・`+`) があれば D、plugin 規模の徴候があれば P で上書きする。止まるのは公開前提 (exit 2) と入力の不備 (exit 3) だけ。
2. mode=E が 2 回続いたら、親の `run-skill-intake` に返す。本スキルだけで再ヒアリングを回すと、同じ問いが繰り返される。

## Additional Resources

- `workflow-manifest.json` — `P1-load`・`P2-mode-decide`・`P3-confirm-if-diff`・`P4-emit` の機械可読定義 (`dependsOn`・`exitHook`・`fatal_exit_codes`)
- `prompts/R1-main.md` — R1-deterministic-mode-decision 責務プロンプト (7 層構造。実行するのは主スレッドの LLM)
- `schemas/output.schema.json` — `next-action.json` の出力契約
- `references/mode-catalog.md` — A/B/C/D/E/P と handoff_target・handoff phase の対応表 (正本)
- `references/pattern-recognition-rules-pointer.md` — Phase 1 pattern 突合ルールへの pointer
- `references/resource-map.yaml` — 参照ファイル一覧 (先読み用)
- `scripts/decide-mode.py` — 公開前提の確認と mode の判定
- `scripts/validate-next-action.py` — 最終形の検査 (P4-emit の exitHook)
- 親スキル: `run-skill-intake` (P11 委譲元。phase id は workflow-manifest.json の P11-next-action が正本)
- 後続スキル: `run-build-skill` (mode A-E)・`run-plugin-dev-plan` (mode P)
