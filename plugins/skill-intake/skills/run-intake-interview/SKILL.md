---
name: run-intake-interview
description: ユーザーが言語化できない「何を入力し、何をどう出力してほしいか」を深掘って intent_contract と 5 軸ヒアリングシートを再現性高く埋めたいとき、run-skill-intake から phase 4 として呼ばれて sheet.md/sheet.json/interview.json を生成したいときに使う。
allowed-tools:
  - Read
  - Write
  - Edit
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
      text: 5 軸シートと入力→出力 intent_contract 充足の停止条件が機械検証可能である——five_axes_complete=true、intent_contract.slot_status 全 slot filled=true、pending_probes=[]、validate-interview-json.py(interview.json の schema 準拠)と check-five-axes-coverage.py(sheet.md の 5 軸 coverage)双方が exit 0 で揃って初めて完了とみなされ、空欄や [?] や未充足 intent slot が PASS をすり抜けないこと。
      verify_by: lint
    - id: IN2
      loop_scope: inner
      text: 抽象回答と個人情報の扱いが機構で担保される——5 軸で abstract-answer-patterns.md に該当する回答は abstract_answers[] に {axis,answer,reason} で印付けし needs_excavation=true を立てて最終確定せず Phase 5 に委ね、ヒアリング中に把握した社名・個人名を {{var_*}} へ変数化し、既知の綴りと法人格のパターンが interview.json に残っていないことを script で検査できること。
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: スキル全体が「ユーザーが言語化できない入力仕様/出力仕様の抽出・5 軸シート充足・現状手順(procedure)抽出・抽象フラグ付け・interview.json emit」というユーザ目的を過不足なく反映し、価値深掘り(Phase 5)・仮説検証(Phase 2)・要約(Phase 8)・3 軸確定(run-intake-kickoff)へ越境せず、to-be 設計(手順の最適化・理想化)を後段 build へ委ね、vocabulary_tier 固定と質問の 1 問直列・intent probe 優先といった責務境界が目的に対し最適であること。
      verify_by: elegant-review
    - id: IN3
      loop_scope: inner
      text: 5 軸ヒアリング完了後に抽出した現状手順(procedure)が、mode=detailed のとき steps[] 各要素の action/input/output/tool/frequency を非空で持ち、mode=overview_fallback のとき difficulty_flag=true かつ overview(step_count_estimate/participants/frequency)が非空であることを ../../scripts/validate-procedure-completeness.py が検証し exit0 になる (goal-spec C1/C2)。
      verify_by: script
    - id: IN4
      loop_scope: inner
      text: handoff 対象の as-is フィールド(procedure.* と five_axes.rows[name=真の課題].content)に to-be 語彙(べきである/理想は/最適化/より良い方法/一般的には 等)が混入していないことを ../../scripts/validate-procedure-completeness.py の contamination check が検証し exit0 になる (goal-spec C7)。
      verify_by: script
    - id: OUT2
      loop_scope: outer
      text: procedure 軸で 2 連続の抽象判定/未回答(validate-answer-abstraction.py --axis procedure が exit3)となったとき常に overview_fallback へ切り替わり停止せず継続する決定論分岐であり、同一回答パターンに対し常に同じ経路が選ばれることを受入テストが確認する (goal-spec C2/C6)。
      verify_by: test
    - id: OUT3
      loop_scope: outer
      text: 『解決したい課題・問題』『現状の流れ・仕組み』『実行したいこと』が固有名詞・実例・頻度・関与者などの相手固有の具体性で記録され、一般論・平均的回答への置換や to-be 提案の混入が無いことを独立レビューが確認する (goal-spec C8)。
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# run-intake-interview

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

intake の Phase 4 (呼び出し元は `run-skill-intake`)。「何を入力し、何をどう出力してほしいか」を `intent_contract.input_spec` / `intent_contract.output_spec` に抽出し、`sheet.md` の空欄と `[?]` を 5 軸の順に対話で埋め、現状手順 (procedure) を聞き取って `interview.json` を出す。価値深掘りは Phase 5 の `skill-intake-purpose-excavator` が担当する。

- 入力: `output/<hint>/profile.json` (`vocabulary_tier`)・`output/<hint>/sheet.md` (空欄と `[?]` を含む 5 軸シート)・`output/<hint>/kickoff.json` (`depth`・`pattern`)。
- 出力: `output/<hint>/` の `sheet.md` (5 軸の後に「現状手順 (procedure)」節を足す)・`sheet.json` (`intake-final-schema.json#/properties/five_axes` 互換)・`interview.json` (`schemas/output.schema.json` 準拠)。
- 完了条件は「完了チェックリスト」に従う。

## Key Rules

1. 入力→出力 intent を最優先: 出力先・情報源は推測で埋めず、`intent_contract.output_spec.sink`・`intent_contract.input_spec.sources` から派生させる。
2. 5 軸シートの充足まで: 価値深掘り・仮説検証・要約・3 軸確定に踏み込まない。それぞれ Phase 5・2・8・`run-intake-kickoff` の責務。
3. 質問は 1 問ずつ出し、回答を待つ。5 軸質問は `build-questions.py` が返す固定 3 択 + 自由入力を使う。intent probe は `probe-pattern-table.json` の選択肢数を正とする。
4. vocabulary_tier を固定: `profile.json` の tier (novice|intermediate|expert) をセッション中に変えない。質問文は `build-questions.py`・`probe-pattern-table.json` が返した文面を正本とし、言い換えは `../../references/vocabulary-tiers.md` の固定対応表の範囲に限る。
5. 抽象回答は intent slot へ最低限写像: 「いい感じ」「効率化」だけで終えず、対象・素材・頻度・出力先・読者・粒度のどれかを `normalized_answer` か `intent_contract` に写す。写せなければ `pending_probes` に戻し、価値深掘りは Phase 5 に委ねる。
6. 5 軸の順序は固定: 出力先 → 情報源 → 共有相手 → 真の課題 → ナレッジ資産。出力先・情報源は intent_contract からの派生を優先する。
7. 個人情報は変数化: 社名・個人名を `interview.json` 本文に書かず、`{{var_*}}` にする。
8. 現状手順 (procedure) は 5 軸の後: 「現状手順 (procedure) 軸の抽出」節に従う。procedure は 6 本目の軸で、5 軸の順序・スキップ条件は変えない。
9. as-is に忠実・to-be を混ぜない: 手順・課題・流れは相手が述べた事実を固有名詞・実例・頻度・関与者で記録し、一般化・要約・改善提案・最適化を混ぜない。利用者が自分から述べた改善案も、handoff 対象の as-is フィールド (`procedure.*`・真の課題 content) に書かず、別フィールドへも退避しない。手順の最適化は後段 build の責務。語彙集は `references/to-be-vocabulary-patterns.md`、混入の検出は `validate-procedure-completeness.py` (goal-spec C7/C8)。

## Pre-choice usable artifact execution

「ゴールシーク実行」の停止条件に沿ってヒアリングと完了検査を行い、最小の実成果物を main context で作成する。現物 path・digest・開き方を提示してから accept-as-is/diagnose を記録する。accept-as-is は提示した成果物の引き渡しで終了する。

## Post-choice selected improvement execution

提出済みの成果物に対する独立評価と、その所見に基づく改善は diagnose が記録されて `semantic_evaluator_started` へ遷移した場合に実行する。release/exhaustive には別の明示 event が必要。

## スクリプトの呼び出し

各 shell で `PLUGIN_ROOT` を Runtime root contract のとおり解決し、cwd は `${CLAUDE_PROJECT_DIR:-$PWD}` とする。`<hint>`・`<depth>`・`<pattern>`・`<回答>`・`<axis>` は実際の値に置き換える。`<depth>`・`<pattern>` は `kickoff.json` の値を使う。`<axis>` は 5 軸なら `build-questions.py` の `questions[].axis` (`output`・`source`・`share`・`true-pain`・`knowledge-asset`) を渡し、現状手順の判定には `procedure` を渡す。

```bash
S="$PLUGIN_ROOT/skills/run-intake-interview"
H="output/<hint>"
# intent: interview.json の qa_log から intent_contract と pending_probes を作る (interview.json が無ければ {"qa_log": []} で作ってから走らせる)
python3 "$PLUGIN_ROOT/scripts/build-intent.py" "$H/interview.json" --table "$PLUGIN_ROOT/references/probe-pattern-table.json" --schema "$PLUGIN_ROOT/references/intent-contract.schema.json"
# 5 軸の質問列
python3 "$S/scripts/build-questions.py" --plan "$S/references/question-plan.json" --bank "$PLUGIN_ROOT/references/question-bank.md" --depth "<depth>" --pattern "<pattern>" --sheet "$H/sheet.md"
# 回答ごとの抽象判定
python3 "$S/scripts/validate-answer-abstraction.py" --patterns "$S/references/abstract-answer-patterns.md" --answer "<回答>" --axis "<axis>"
# 出力の生成と検査
python3 "$S/scripts/build-sheet-json.py" "$H/sheet.md" --depth "<depth>" --out "$H/sheet.json"
# 標準入力から非公開の社名・個人名リストを JSON 配列で渡す
python3 "$S/scripts/validate-interview-json.py" "$H/interview.json" --known-names-stdin
python3 "$S/scripts/check-five-axes-coverage.py" "$H/sheet.md"
python3 "$PLUGIN_ROOT/scripts/validate-procedure-completeness.py" --interview "$H/interview.json"
```

質問への回答を記録する前に社名・個人名を変数化する。会話で把握した氏名・社名と表記違いを `--known-names-stdin` の標準入力に JSON 文字列配列で渡す。該当が無い場合は `[]` を渡す。照合用の値は成果物・コマンド引数・診断ログへ書き出さない。機械検査の範囲は受け取った名前と法人格のパターン。

| script | exit と扱い |
|---|---|
| `build-intent.py` | 0=9 slot 充足 / 1=途中経過として `pending_probes` が残る (その順に probe を聞く) / 2=入力か schema の誤り。stdout の `intent_contract`・`pending_probes` を `interview.json` に写す |
| `build-questions.py` | 0=stdout の `questions[]` を `order` 順に聞く / 1=Q-ID が question-bank に無い / 2=入力の誤り |
| `validate-answer-abstraction.py` | 0=具体 / 3=抽象の正常な判定。5 軸の exit 3 は質問と同じ英語キーの `axis` で `{axis, answer, reason}` を `abstract_answers[]` に足し、`needs_excavation=true` とする。手順の exit 3 は「現状手順 (procedure) 軸の抽出」の切替判定に使う |
| `build-sheet-json.py` | 0=生成成功 / 1=シートを読み込めない (ファイル不在を含む)、または内容の不足・不正 / 2=コマンド引数の誤り |
| `validate-interview-json.py`・`check-five-axes-coverage.py`・`validate-procedure-completeness.py` | 0=PASS / 1=検査違反 (不足や不整合を利用者に示す) / 2=呼び出しまたは読み込みの誤り |

## ゴールシーク実行

### ゴール (Goal)

`intent_contract` に入出力仕様が揃い、5 軸と現状手順を記録した `sheet.md`・`sheet.json`・`interview.json` が完了チェックリストを満たす状態。

### 目的・背景 (Why)

5 軸シートが空欄のまま後続 phase (Phase 5 深掘り / `run-intake-visualize` / `run-intake-finalize`) に進むと、深掘り対象の特定と可視化の判断材料を欠き、再ヒアリングで手戻りする。固定手順では `profile.vocabulary_tier` 差・空欄分布・抽象回答頻度に脆く、未充足軸を都度埋めるゴールシークが必要。本スキルはあくまで「シート充足の機械検証可能化」に限定し、深掘り判断は `needs_excavation` フラグで Phase 5 に委ねる。

### 完了チェックリスト (Checklist)

- [ ] `profile.json` を読み `vocabulary_tier` をセッション開始時に確定し、以降変更していない
- [ ] `sheet.md` の空欄および `[?]` を 5 軸別に走査し未回答リストを生成済み
- [ ] `build-intent.py` を実行し、未充足 slot があれば `pending_probes[]` の順に `probe-pattern-table.json` の文面を verbatim で 1 問ずつ聞いた
- [ ] `intent_contract.input_spec` / `intent_contract.output_spec` の 9 slot がすべて filled=true で、`pending_probes=[]`
- [ ] `five_axes.rows[name=出力先]` は `intent_contract.output_spec.sink`、`five_axes.rows[name=情報源]` は `intent_contract.input_spec.sources` から派生済み
- [ ] 5 軸優先順位 (出力先 → 情報源 → 共有相手 → 真の課題 → ナレッジ資産) で各軸を順に処理
- [ ] 各軸の質問は `build-questions.py` で Q-ID と順序を確定し、`references/question-bank-pointer.md` 経由で文面を解決済み
- [ ] Key Rule 3 に従い、各質問の回答を待ってから次の問いを出した
- [ ] 回答を `sheet.md` に Edit で反映し、`[?]` を解消済み
- [ ] 5 軸の抽象回答を「スクリプトの呼び出し」節の規約で記録した
- [ ] 各質問/回答を `qa_log[]` に 5軸質問は `{qid, axis, question_text, selected_option, raw_answer, normalized_answer}`、intent probe は `{probe_id, target_slot, question_text, selected_option, raw_answer, normalized_answer}` で記録済み
- [ ] 5 軸すべて非空となり `five_axes_complete=true`、`unresolved=[]`
- [ ] `interview.json` が `schemas/output.schema.json` 準拠 (`filled_ratio` / `five_axes_complete` / `unresolved` / `needs_excavation` / `abstract_answers` / `five_axes` / `intent_contract` / `pending_probes` / `qa_log` 全充足)
- [ ] `build-sheet-json.py` で `sheet.json` を生成し、`validate-interview-json.py`・`check-five-axes-coverage.py`・`validate-procedure-completeness.py` で検査した。4 本とも exit 0
- [ ] 個人情報を `interview.json` 本文に直書きせず変数化済み
- [ ] 5 軸完了後に現状手順(procedure)を抽出済み: mode=detailed は `steps[]` 各要素の action/input/output/tool/frequency 非空、mode=overview_fallback は difficulty_flag=true + overview(step_count_estimate/participants/frequency)非空
- [ ] procedure 軸で 2 連続の抽象/未回答 (`validate-answer-abstraction.py --axis procedure` exit3) を検出したら overview_fallback へ切り替え、停止せず継続した
- [ ] handoff 対象 as-is フィールド (`procedure.*` / 真の課題 content) に to-be 語彙 (べきである/理想は/最適化 等) を混入させていない
- [ ] 責務外 (深掘り再質問・仮説検証・要約・3 軸確定・to-be 設計/手順最適化) に踏み込んでいない

### ゴールシークループ

資源の条件: 律速は利用者の回答で、9 slot と 5 軸が埋まるまで上限の 14 問を使える (`prompts/R1-main.md` 4.4)。質問は [質問ツールの読み替え](../../references/execution-contract.md#質問ツールの読み替え) に従う。無人実行で必要な回答が得られないときは未解消項目を `unresolved[]` に残す。この結果は `validate-interview-json.py` で FAIL になり、未完了として呼び出し元へ返す。

主スレッドで完了チェックリストを停止条件に、`workflow-manifest.json` の依存順に進める。5 軸の後に「現状手順 (procedure) 軸の抽出」を行い、成果物を生成して検査する。各 phase の `fatal_exit_codes` に該当するときは、未充足の slot や軸を stderr に示して返す。

## 現状手順 (procedure) 軸の抽出

5 軸ヒアリング完了後に、`references/question-plan.json` の `procedure_axis` を参照して 6 本目の as-is procedure 軸を起動する (goal-spec C1/C2/C6/C7/C8)。

1. detailed 経路 (既定): `procedure_axis.detailed_questions` を使い、ユーザーが実際に行っている手順を 1 ステップずつ順番に聞き取り、各ステップの `action`/`input`/`output`/`tool`/`frequency` を固有名詞・実例で埋める。回答ごとに `validate-answer-abstraction.py` を `--axis procedure` で走らせる。
2. overview_fallback 経路 (決定論切替): `--axis procedure` の判定には、2 問目から直前の procedure 回答を `--previous-procedure-answer` で渡す (未回答なら空文字)。前回と今回の両方が exit 3 相当のときに script が `procedure_mode=overview_fallback` を返す。`abstract_answers[]` と `needs_excavation` は 5 軸の判定結果を保持する。`procedure_mode=overview_fallback` を受け取ったら `procedure_axis.overview_fallback_questions` へ切り替え、`difficulty_flag=true` を立てて `overview` (`step_count_estimate`/`participants`/`frequency`) を聞き取る。
3. interview.json への格納: 収集した手順を `interview.json.procedure` に格納する (mode=detailed の `steps[]`、または mode=overview_fallback の `difficulty_flag`+`overview`)。`sheet.md` には「## 現状手順 (procedure)」節を追記し、同じ procedure ブロックを ```json フェンスで埋め込む (`build-sheet-json.py` が `sheet.json.procedure` へ additive に転記する)。
4. as-is 忠実性 (平均回帰の防止): 抽象的・一般論的な回答が来ても正規化・要約せず、「具体的にはどのツール/頻度/関与者か」と追加質問で具体化を促す。ユーザーが自発的に述べた改善提案・理想手順 (to-be) は `procedure.*` や真の課題 content へ記録しない。to-be 語彙の混入は `validate-procedure-completeness.py` の contamination check (`references/to-be-vocabulary-patterns.md` 参照) が検出し、検出時は Phase 9 (`run-intake-finalize`) が Phase 4 へ差し戻す。
5. 完全性と to-be 語彙の検査は「完了チェックリスト」に従う。

## Gotchas

1. 5 軸の抽象回答は印を付けて次の軸へ進む。価値の深掘りは Phase 5 の `skill-intake-purpose-excavator` に委ねる。
2. 抽象語だけでは intent slot を充足として扱わない。対象・素材などに写せない場合は Key Rule 5 に従って聞き取りを続ける。
3. kickoff との重複質問をしない: pattern / depth / pain は `run-intake-kickoff` で確定済。本 phase で再質問するとユーザーに同意ループを誘発する。
4. validate スクリプトの FAIL を自分で埋めない: FAIL 時は不足項目をユーザーに示し、LLM 判断で勝手に埋めない。

## Additional Resources

- `workflow-manifest.json` — phase の依存関係、検査、停止条件の機械可読定義
- `prompts/R1-main.md` — R1-five-axes-sheet-fill 7 層プロンプト (Layer 1-7)
- `schemas/output.schema.json` — `interview.json` 正本スキーマ (`filled_ratio` / `five_axes_complete` / `unresolved` / `needs_excavation` / `abstract_answers`)
- `references/five-axes-priority.md` — 5 軸の処理順序とスキップ条件
- `references/abstract-answer-patterns.md` — `needs_excavation` を立てる判定基準
- `../../references/intent-contract.schema.json` — 入力→出力 intent の正本 schema
- `../../references/probe-pattern-table.json` — intent slot 未充足時に聞く固定 probe
- `references/question-bank-pointer.md` — 旧 aggregator `../../references/question-bank.md` への参照ガイド
- `references/resource-map.yaml` — machine-readable リソース一覧
- `references/question-plan.json#procedure_axis` — 現状手順(procedure)軸の質問列と overview_fallback 閾値の正本
- `references/to-be-vocabulary-patterns.md` — as-is/to-be 分離の語彙正本 (contamination 判定)
- 前後 phase: `run-intake-kickoff` (3 軸 pattern/depth/pain)、`../../agents/skill-intake-purpose-excavator.md` (Phase 5 深掘り)、`run-intake-visualize`、`run-intake-finalize`
