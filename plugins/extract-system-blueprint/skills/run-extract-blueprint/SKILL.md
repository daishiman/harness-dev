---
name: run-extract-blueprint
description: 参考システムのURL1件から、フロント表層の事実とバックエンド/設計意図の根拠つき推測を明示区別した章別ブループリントを外部公開せずローカルに生成したいとき、生成物の忠実性を独立verdictで品質評価したいときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "<url> [--crawl-mode single|full_site] [--resume]"
arguments: [url, crawl_mode, resume]
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
  - Agent
  - Skill
kind: run
prefix: run
effect: external-mutation
external_mutation_guard: {runtime_ref: "plugin:skill-governance-adapters/scripts/build-external-mutation-guard.py", flow: "preview-confirm-authorize-execute-v1"}
owner: harness maintainers
since: 2026-07-11
version: 0.2.0
output_language: ja
mcp_tools: []
external_systems: [対象システムの公開URL]
deterministic_checks: [authz-classify.py, fetch-snapshot.py, mermaid-validate.py, doc-emit.py]
responsibility_refs:
  - prompts/R1-fetch.md
  - prompts/R2-analyze.md
  - prompts/R3-document.md
schema_refs:
  - ../../schemas/fact-inference-confidence.schema.json
  - ../../schemas/system-blueprint.schema.json
  - ../../schemas/goal-seek-loop.schema.json
script_refs:
  - scripts/extract-ready-set-from-checklist.py
  - scripts/build-self-reflection-entry.py
  - scripts/extract-capability-dependency-graph.py
  - scripts/build-capability-graph-knowledge-entry.py
manifest: workflow-manifest.json
goal_seek:
  activation_state: semantic_evaluator_started
  engine: task-graph
  engine_profile: checklist-graph
  full_task_spec_graph: false
  fork: agent-team
  spec: eval-log/goal-spec.json
  progress: eval-log/run-extract-blueprint-progress.json
  intermediate: eval-log/run-extract-blueprint-intermediate.jsonl
  max_loops: 5
feedback_contract: # per-skill 評価基準。content-review verdict の criteria_evaluated と突合
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: authz/fetch/mermaid/doc の決定論チェックが exit0 になり、重要 fact 欠落 0、未観測の無断 inference 化 0、request budget 超過 0、対象 origin 並列数 1 を確認する
      verify_by: script
      derived_from: [CL-1, CL-2, CL-3, CL-6, CL-9]
    - id: OUT1
      loop_scope: outer
      text: 生成物でバックエンド機構・設計意図が根拠+確度つき推測として事実と明示区別され、AI へ渡した際に追加のヒアリングなしで自社版スカフォールドの雛形生成に着手できる粒度であることを受入テストが確認する (EVALS reconstruction-rehearsal)
      verify_by: test
      derived_from: [CL-3, CL-4, CL-5]
    - id: OUT2
      loop_scope: outer
      text: Claude Code で利用者が diagnose を選んだ後、C03 → C04・C05・C13（並列） → C06 の順に 5 体の analyzer が Agent で起動され、fact と inference を分離した draft のディレクトリの絶対パスと固定済みの draft_hash が C02 への引き渡し用に呼び出し側へ返ることを確認する。
      verify_by: live-trial
      derived_from: [CL-3, CL-6]
source: installers/doc/ClaudeCodeスキルの設計書/
source-tier: internal
last-audited: 2026-07-11
audit-trigger: quarterly
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# run-extract-blueprint

> extract-system-blueprint plugin の抽出本体 (L1 skill)。plugin-root 共有 script (`scripts/authz-classify.py`=C12 / `fetch-snapshot.py`=C09 / `browser-render.py`=C15 / `doc-emit.py`=C11 / `mermaid-validate.py`=C10)・analyzer sub-agent 5 体 (C03/C04/C05/C13/C06)・fail-closed hook (`hooks/pre-fetch-authz-guard.py`=C08) を配線する。パス解決は Runtime root contract の `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` 起点、成果物は明示した project root 配下。

## Purpose & Output Contract

対象 URL 1 件から、利用者の選択前に main context が認可済みの最小 snapshot (C12 の crawl_profile が今 run に割り当てた in_scope 画面。既定 single は入口周辺) を根拠に fact/inference を分けた blueprint draft (md+json) を生成・検査・提示する。analyzer の起動、Mermaid の拡充、有界修正は `diagnose` の選択後に行う。独立品質評価の引き渡しは「ハンドオフ」を参照する。外部公開はしない。

**入力**: `url` (対象 URL 1 件), `--crawl-mode single|full_site` (既定 single), `--resume` (前 run の C09 が書いた `<前 run-dir>/crawl-resume-state.json` から crawl を続ける新しい run。request budget の既消費分はこの file で引き継ぎ、goal-seek の intermediate と progress は引き継がない。「局面: 認可 preflight と取得 (R1-fetch)」と「ゴールシーク配線」参照)
**出力**:
- ローカル章別 blueprint (`system-blueprint.schema.json` 準拠の md + json)・5 種 Mermaid 図・画面別 layout.json / layout-overlay.svg・合成 design-tokens.json・site coverage manifest・request ledger
- 完了レポート (日本語本文、パラメーター名・JSON キー・enum は原文)

**usable handoff 条件**は、認可・最小 fetch/doc guard が exit 0 となり、md/json の実ファイルの path と digest を提示したこと。`accept-as-is` なら C02・analyzer の起動と反復は 0 回で完了する。**選択後の改善完了条件**は、5 種の Mermaid 図と fact/inference 分離を拡充し、C02 への引き渡し用に draft ディレクトリと固定済みの `draft_hash` を呼び出し側へ返すこと。

**禁則**: 認証必須領域への無断到達・実侵入・認可外スクレイピングをしない。全 origin 並列 1・最小間隔・request budget・Retry-After・停止条件を緩めない (引上げはユーザー承認対象)。対象 origin へ通信するのは C12 の robots preflight と C09 だけで、WebFetch では取らない (request ledger に計上されず最小間隔も掛からないので、C08 が run 中の WebFetch を遮断する)。並列 1 と request budget が数えるのはこの 2 つの request で、これは 1 つずつ始める。C15 は C09 が保存した HTML を `file://` でオフライン再描画し、名前解決と proxy を塞ぐので、対象 origin にも第三者 origin にも通信しない。

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。
- worker の起動は host-skill-path の読み替えに従う: Claude Code は `Agent` に name を、Grok は `spawn_subagent` に `<plugin名>:<name>` を渡し、Antigravity は同名 subagent を `invoke_subagent` で呼ぶ。Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` に解決済み root の `agents/<name>.md` 本文を渡す (`context_isolation: fork` の agent には `fork_turns="none"`)。どれも子の完了を待って最終応答を受け取る。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物またはremote mutation previewをmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方またはpreview receiptを提示してからaccept-as-is/diagnoseを記録する。accept-as-isはmutationを実行せずhandoff完了とし、後続sectionを実行しない。

本 skill では、「局面: 認可 preflight と取得 (R1-fetch)」の `.esb-authz` 退避・C12 bootstrap・C09 snapshot (crawl_profile の今 run 分。`prompts/R1-fetch.md` 2.5 の 1-4・6 だけで、5 の鍵画面の C15 は diagnose の後に C1 が行う) と、「局面: 文書化と自己検証 (R3-document)」の `doc-emit.py` 生成・`--check-screens` で最小の draft (md+json) を作り、その path と digest を提示する。analyzer・C02・Mermaid の拡充は含めない。`doc-emit.py` に渡す extraction は main context が R1 の出力から組む (producer と最小形は `prompts/R3-document.md`)。`accept-as-is` を記録したら、`prompts/R1-fetch.md` 2.5 の退避の python3 で `.esb-authz` を退避して終える (残すと hook がアクティブのままになり、ほかの origin への fetch を遮断する)。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionおよびexternal mutation safety wrapperはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。actual mutationはcanonical preview→hook-confirm→authorize→execute wrapperだけを通し、release/exhaustiveは別の明示eventを必要とする。

前段落の「以下」には、Pre-choice で使った R1-fetch・R3-document の手順は含めない。diagnose 後、R1 は取得し直さず C1 の照合から続け、R3 は analyzer の拡充を入れて C3 で作り直す。本 skill が外部へ及ぼす操作は、C12 が allow し C08 が enforce する対象 origin への読み取り取得だけで、対象システムの状態を変える操作と外部公開は持たない。下の receipt flow はそれ以外の外部操作を加える場合の経路で、R1 の取得は C12/C08 で守る。

<!-- external-mutation-guard-cli:v1 -->
### Canonical external mutation receipt flow (mandatory)

Never execute the external mutation argv directly. Replace every angle-bracket placeholder
with the reviewed value from this run; the central CLI fails closed on missing/invalid values.

Resolve the guard plugin root once, before `preview`. An installed plugin cannot reach a sibling
plugin as `<plugin root>/..`, so never guess that path:

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-plugin-root.py" skill-governance-adapters
```

Use the printed absolute path as `<GUARD_PLUGIN_ROOT>` in `preview`, `authorize` and `execute`
(other Bash is blocked while the confirmation is pending, so do not resolve it again).
If the resolver exits non-zero, stop without any external mutation and tell the user to install
the `skill-governance-adapters` plugin.

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" preview --project-root "$PWD" --entrypoint-ref "plugin:<PLUGIN_NAME>/skills/<SKILL_NAME>/SKILL.md" --target-scope "<TARGET_SCOPE>" --diff-summary "<DIFF_SUMMARY>" --side-effect-summary "<SIDE_EFFECT_SUMMARY>" --command-json '<MUTATION_ARGV_JSON>'
```

Present that official preview output to the user. Only the exact user reply printed by `preview`
may trigger the registered `hook-confirm` producer. Then use the two returned receipt paths:

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" authorize --project-root "$PWD" --preview-receipt "<PREVIEW_RECEIPT_PATH>" --confirmation-receipt "<CONFIRMATION_RECEIPT_PATH>"
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" execute --project-root "$PWD" --authorization-receipt "<AUTHORIZATION_RECEIPT_PATH>" --command-json '<MUTATION_ARGV_JSON>'
```

Do not use an auto-approval flag or invoke the mutation command outside this receipt flow.
<!-- /external-mutation-guard-cli:v1 -->

## データ契約と責務分割

- **fact / inference / observation_gap 三値分離** (`${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/schemas/fact-inference-confidence.schema.json`): fact は provenance (source_url/locator/captured_at/method/snapshot_id) 必須・レンズ解釈を含めない。inference は claim + evidence_refs(≥1) + confidence{level,rationale} 必須。observation_gap は not_observed|blocked + reason + budget_state で inference に昇格させない。top-level blueprint shape は `system-blueprint.schema.json` (screens[]/design_tokens/tech_stack/essence 等) を正本とする。
- **責務 (詳細は `prompts/R1-R3`)**:
  - **R1-fetch** (`prompts/R1-fetch.md`): C12 で AuthzEvidence/request budget/crawl_profile を確定し、C09 の URL discovery → C12 の scope 分類 (in_scope/excluded+reason) で system 関連 URL 台帳を作り、C08 の fail-closed 境界内で C09 静的 HTTP snapshot を全 in-scope 画面へ取得し、加えて C15 (`browser-render.py`・MCP 非依存 headless Chrome via Bash) で C09 の snapshot をオフライン再描画して rendered DOM/screenshot の取得を試み、結果を `<run-dir>/render/<screen_id>/render-result.json` に残す (exit 1 は認可外で取得をやめて run を終え、描けない exit 3 は止めずに続ける。再描画不可や外部資源依存の観測は C03 が理由付き gap にする)。request budget は C09 が書く `<run-dir>/crawl-resume-state.json` で引き継ぎ、同一 run の discovery 後は同じ予算と `--continue-run --scope-manifest-in` を使う。`--resume` は前 run の `crawl-resume-state.json` を C12 (`--start-run`) と C09 の `--coverage-manifest-in` へ再投入する (C11 の `site-coverage-manifest.json` は request ledger を持たないので C12 へ渡さない)。手順は `prompts/R1-fetch.md` の 2.5。
  - **R2-analyze (post-choice only)** (`prompts/R2-analyze.md`): diagnose選択後だけC03→C04/C05/C13→C06を独立 context の worker へ委譲する。提示前とaccept-as-isでは起動しない。各analyzerは提示済みdraft digestを入力にfact/inferenceを分離して拡充する。
  - **R3-document** (`prompts/R3-document.md`): C11 (`doc-emit.py`) で章別ローカル draft (md/json) と 5 種 Mermaid・画面別 layout.json/overlay を確定し、`doc-emit.py --check-screens` で layout completeness を、`mermaid-validate.py` (C10) で図種網羅を自己検証する。`--extraction` の JSON は main context が組む (producer と最小形は `prompts/R3-document.md`)。`python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --extraction <json> --out-dir <dir> --request-ledger <f>` で生成し、出力済みの draft を `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --check-screens --extraction <dir>/blueprint.json --out-dir <dir>` で検査する。screenshot は C15 が撮った file を C03 が screens[] の `screenshot_ref` で指し、C11 がそれを draft 内 `screens/` へ写して、下敷きにした番号付き annotated SVG (`annotated_screenshot_ref`) と overlay を書く。再描画できない観測は C03 が `observation_gap` として記録し、ブラウザ由来で取れなかった画面 (browser-unavailable・screenshot-failed) は `site_inventory.render_gaps` にも載せる。

## ゴールシーク実行

> 本 skill は固定手順ではなく、下記ゴールへ向けて完了チェックリストの未達項目を埋める手順を都度生成して反復する。正本は harness-creator plugin の `plugins/harness-creator/skills/run-skill-feedback/references/goal-seek-paradigm.md` (出典表記)。本 plugin はその byte 一致の写しを `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-skill-feedback/references/goal-seek-paradigm.md` に同梱しており、実行時はこの写しを読む。

### ゴール (Goal)

対象 URL 1 件について、フロント表層の事実とバックエンド/設計意図の根拠つき推測を明示区別した章別ドキュメント群 (md + json + 事実推測区別図を含む 5 種 Mermaid + 主要画面の layout.json / 注釈 overlay / verbatim content fact / essence 章) をローカルに生成し、固定した `draft_hash` とともに引き渡す。

### 目的・背景 (Why)

URL をブラウザ目視 + F12 確認する手作業 3 ステップ (週 2.5 回 × 平均 90 分) を排し、URL 解析結果から自社実装の雛形・設計ドキュメントを即生成して自社構築の着手を速くするため。事実と推測を構造分離することで、AI へ渡した際に追加ヒアリングなしで自社版スカフォールドへ着手できる粒度を担保する。

### 完了チェックリスト (Checklist)

- [ ] C12 が AuthzEvidence/request budget/crawl_profile を発行し (`allow`)、C08 の fail-closed 境界内で C09 静的 HTTP snapshot を全 in-scope 画面へ取得し、C15 browser-render で C09 snapshot のオフライン再描画による rendered DOM/screenshot の取得を試み、各鍵画面の結果を `<run-dir>/render/<screen_id>/render-result.json` に残した (MCP 非依存・対象 origin 並列 1・budget 超過 0・exit 1 は認可外だけで停止・exit 3 (browser-unavailable と cause、または snapshot-unavailable) は残して続行・exit 0/3 の試みを `browser_render[]` に記録 (exit 1/2 は台帳に追記しない)・再描画不可や外部資源依存の観測は理由付き gap) <!-- CL-1 -->
- [ ] フロント表層の fact (UI 要素/観測通信/verbatim content/tech_signals/機能/CWV/security/compliance/site_inventory・および browser-render 取得時は JS 後 DOM/screenshot/computed style) が provenance 付きで採取され、オフライン再描画で得られない観測は `observation_gap` と理由を記録し (照合できる snapshot が無い snapshot-unavailable・外部資源を再生しない external-assets-not-replayed を含む)、ブラウザ由来で取れなかった画面だけ `site_inventory.render_gaps` に載り (exit 3 は reason=browser-unavailable と cause=binary-not-found・launch-failed・timeout、exit 0 で screenshot が無いものは reason=screenshot-failed。C03 が `render-result.json` を読んで決める)、未取得 field が無言欠落でなく `not_observed`+reason である <!-- CL-2 -->
- [ ] バックエンド機構・設計意図・named 同定・UIUX 根拠・content-intent が evidence_refs+confidence 付き inference として fact と明示区別され、essence 章 (本質的問題(JTBD)/読者/価値提案/キーメッセージ/トーン/positioning) が統合された <!-- CL-3 -->
- [ ] 各 analyzer の実プロンプトに著名エンジニア名付き原則レンズ見出し・cross-lens conflicts・neutral synthesis があり、レンズ由来主張も evidence_refs+confidence 必須で fact へ混入していない <!-- CL-4 -->
- [ ] 5 種 Mermaid 図 (全体構成/事実↔推測レイヤ/画面遷移/データフロー sequence/データモデル) が生成され `mermaid-validate.py` が exit0 <!-- CL-5 -->
- [ ] `doc-emit.py --check-screens` が exit0 (layout 参照整合・C11 が draft 内へ写した screenshot と annotated SVG の実在・`site_inventory.render_gaps` と `browser_render[]` の突き合わせ・観測色の palette 孤児 0・site coverage manifest の pending 無言欠落なし) で、draft_hash が固定された <!-- CL-6 -->
- [ ] 対象 origin への load-policy (request ledger に載る C12 の robots preflight と C09 の request の並列 1・最小間隔・request budget・Retry-After・停止条件) を全周で満たし、full_site でも瞬間負荷レバーを緩めていない。C15 は C09 の snapshot を名前解決と proxy を塞いだ `file://` で再描画し、対象にも第三者にも通信しない <!-- CL-9 -->

### ゴールシークループ

同梱の goal-seek-paradigm.md の 6 ステップ (現状評価/手順生成/実行/検証/Anchor Step/反復) に従う。本 skill 固有の差分:

- **現状評価**の単位は上記チェックリスト。未達項目を `## 局面カタログ (順序は都度判断)` から選んで埋める (順序固定禁止)。
- **検証**は決定論チェック (authz/fetch/mermaid/doc の exit0) を優先し、LLM 判断より機械層を先に通す。
- **差し戻し**は、決定論チェックが失敗したとき、原因の局面の item (C1-C3) と、それに `depends_on` で続く item の `status` を `pending` に戻し、失敗したチェックと理由をその周回の intermediate 行の `merged_directive_for_next` に書く。次周回は ready 集合の最小 id を選ぶ規則のまま、その item から処理し直す (全体で `max_loops=5` 周まで)。超過・drift 停滞は `open_issues` へ残し上位 orchestrator へ差し戻す。`--check-screens` が鍵画面の未捕捉で落ち、その画面の `render/<screen_id>/render-result.json` が reason=snapshot-unavailable のときは、原因の局面を C1 とする。C1 は `prompts/R1-fetch.md` 2.5 の 5 に従い、本文のある dir の `snapshot-index.json` を渡して C15 をやり直すか、2.2 の規則で鍵画面を選び直して `site_inventory.key_screens` を直す。どちらでも描けないときは周回を重ねず、その画面を `open_issues` に残して止まる。
- **重い周回は選択後だけ分離 context**: diagnose選択後のみanalyzerを独立 context の worker として起動する。accept-as-isでは0回。親へは最終成果物pathと要約だけを返す。

### ゴールシーク配線

- goal_seek.spec は **project root (`${CLAUDE_PROJECT_DIR:-$PWD}`) 直下**の `eval-log/goal-spec.json` で、最初の周回の前に 1 回だけ読む。この path はプロジェクトで共有され、ほかの依頼のゴールも書かれる (`run-blueprint-apply` は読まない)。そのため `goal` か `purpose` の文中の url のどれかが今回の `url` と一致するときだけ、本 run のゴール正本とする (比べる前に両方を、scheme と host を小文字にし、`#` 以降と path 末尾の `/` を除いた形にそろえる。query は残す)。正本にしたときは `goal` を `original_goal` に転記し、progress の `spec_ref` にその path を書き、`constraints` と `forbidden_loosening` を周回の制約に足す。足すだけで、上の禁則・Key Rules・完了チェックリストのどれも緩める根拠にはしない。完了チェックリストは上記のもののままで、goal-spec の checklist で置き換えない。ファイルが無いか今回の `url` と一致しないときは上記ゴール文の原文を `original_goal` にし、`spec_ref` を `inferred` にする。JSON として読めないとき、または正本にする file の `goal` が空でない文字列でないときは、周回を始めずに報告して止まり、file を直すか退けてから run をやり直すよう利用者に伝える。
- 周回状態と中間成果物は **project root (`${CLAUDE_PROJECT_DIR:-$PWD}`) 直下**の `eval-log/run-extract-blueprint-intermediate.jsonl` へ追記する (下の `ESB_RUNTIME_ROOT` から組んだ絶対 path で書く)。この file と `eval-log/run-extract-blueprint-progress.json` には 1 つの run の周回だけを置く (1 file = 1 run)。`--resume` の run も前 run の crawl を続ける新しい run なので、同じに扱う。上の goal_seek.spec の箇条で `original_goal` を決めたあと、最初の周回の前に、下の処理で既存の 2 つの file を `eval-log/run-extract-blueprint-archive/<UTC の YYYYMMDDTHHMMSSZ>/` へ移してから書き始める。この処理は移す先の dir を新しく作れたときだけ移すので、既存の file を上書きしない。exit 0 でないとき (移す先の dir が既にあるときを含む) は周回を始めずに報告して止まる (時刻が変わってからやり直せば別の dir になる)。周回は diagnose 選択後だけ始まるので、accept-as-is (周回 0 回) の run はどちらの file にも触れない。移した file は監査のために残し、本 skill は消さない (不要になったら利用者が dir ごと消す)。移したあとの progress は下の箇条のとおり `workflow-manifest.json` から射影し直し、`iteration` を 0 から数え直し、`original_goal_hash` を今回の `original_goal` の sha256 にする。各周回末に 1 行を追記し、行は `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/schemas/goal-seek-loop.schema.json` の `intermediate_artifacts[]` のキー (`iteration` を 0 から 1 ずつ増やす、不変アンカー `original_goal` (上の goal_seek.spec の箇条で決めたもの)、`current_goal_snapshot`、`delta_from_original`、次周回の必須入力 `merged_directive_for_next`、`drift_signal`) を持つ。直前の `merged_directive_for_next` を次周回 Step2 の必須入力とする (集約化ドリフト圧縮)。周回サマリは同じ schema 準拠の `eval-log/run-extract-blueprint-progress.json` に残し、その `iteration` は最後に追記した行の `iteration` とそろえる。

```bash
ESB_RUNTIME_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
python3 -I - "$ESB_RUNTIME_ROOT/eval-log" <<'PY'
import os, sys, time

log_dir = sys.argv[1]
names = ("run-extract-blueprint-intermediate.jsonl", "run-extract-blueprint-progress.json")
present = [name for name in names if os.path.lexists(os.path.join(log_dir, name))]
if not present:
    raise SystemExit(0)
archive_root = os.path.join(log_dir, "run-extract-blueprint-archive")
os.makedirs(archive_root, exist_ok=True)
dest = os.path.join(archive_root, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
try:
    os.mkdir(dest)  # 既にあれば失敗させ、既存の archive を上書きしない
except FileExistsError:
    raise SystemExit(f"archive dir already exists; not starting loops: {dest}")
for name in present:
    os.rename(os.path.join(log_dir, name), os.path.join(dest, name))
print(f"archived {len(present)} file(s) to {dest}")
PY
```

- `workflow-manifest.json` の R1-fetch → R2-analyze → R3-document を progress checklist へ射影し、`dependsOn` を `depends_on` として保つ。pre-choice 実行済みの R1 は取得し直さず、post-choice の graph は C1 (照合と、未取得画面・鍵画面の C15 の補完) から再開する。
- progress checklist の決定論的ID写像は `C1=R1-fetch evidence再検証 (depends_on=[])`、`C2=R2-analyze (depends_on=[C1])`、`C3=R3-document (depends_on=[C2])` とする。C1はpost-choice最初のtask-graph周回で選択され、提示済みdraftのdigestと、pre-choiceで残した `${CLAUDE_PROJECT_DIR:-$PWD}/.esb-authz` の `authz.json`・`budget.json`、scope manifest、`<run-dir>/crawl-resume-state.json` の `request_ledger` (C12 の preflight と C09 の消費の累計) を照合してdoneにするため、選択証跡なきdoneを作らない。pre-choiceで取得済みの画面は再取得しない。scope manifest の今 run 分 (`resume.this_run`) に snapshot の無い画面か、extraction の `site_inventory.key_screens` に選んだ鍵画面のうち C15 を試していないものがあるときだけ、C1 はその画面を `prompts/R1-fetch.md` 2.5 の取得の連鎖 (C09 は同じ budget と `--continue-run`、C15 は 5) で取得してから done にする。C15 は `--result-out <run-dir>/render/<screen_id>/render-result.json` を付けて呼び、C2 の C03 はこの file を読むだけで C15 を起動しない (AuthzEvidence が TTL 切れなら C08 が取得を遮断するので、取得せず `.esb-authz` を退避して報告し止まる。C15 が exit 1 (認可外) を返したときも C1 を done にせず同じく止まり、C2 へ進まない。次の run は `--resume` で続ける)。C1/C2/C3はそれぞれ `CL-1/CL-9`、`CL-2/CL-3/CL-4`、`CL-5/CL-6` をgateし、`max_loops=5` は3 item+最大2件のself-reflect余裕を持つ。
- 各周回冒頭で `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-extract-blueprint/scripts/extract-ready-set-from-checklist.py" "${CLAUDE_PROJECT_DIR:-$PWD}/eval-log/run-extract-blueprint-progress.json"` を実行し、ready 集合の最小 id だけを選ぶ。R2 では `frontend-surface-analyzer` による fact (C03) を先行させ、完了後に backend / UIUX / content (C04/C05/C13) の 3 分析を独立 context の worker として並列に起動する。各自は C03 fact を読み、個別 artifact のみを write scope とする。`architecture-essence-synthesizer` (C06) の fan-in 完了後に R2 を done にする。
- 未網羅タスクを発見した場合だけ `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-extract-blueprint/scripts/build-self-reflection-entry.py" "${CLAUDE_PROJECT_DIR:-$PWD}/eval-log/run-extract-blueprint-progress.json" --id <新id> --text <達成条件> --depends-on <id,...>` で新しい sink item を checklist へ追記する。未知 `depends_on` と cycle は exit 1 で拒否し、追記 item が done になるまで self-reflect 完了 gate を閉じる。
- 各周回に intermediate.jsonl へ追記する 1 行 (上の配線の箇条) に、`ready_set` と `selected_item` も持たせる。`selected_item` は `ready_set` 最小 id と一致し、全依存が過去に done であることを検証する。トレース不在を依存順消費の成功に畳まない。
- 着手前に `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-extract-blueprint/scripts/extract-capability-dependency-graph.py" "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}" > "${CLAUDE_PROJECT_DIR:-$PWD}/eval-log/run-extract-blueprint-dependency-graph.json"` で Skill / SubAgent / script の参照を確認し (graph JSON は exit 1 のときも標準出力に出る)、dangling があれば停止する。再利用価値のある依存判断だけを `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-extract-blueprint/scripts/build-capability-graph-knowledge-entry.py" "${CLAUDE_PROJECT_DIR:-$PWD}/eval-log/run-extract-blueprint-dependency-graph.json" --target-knowledge-dir "${CLAUDE_PROJECT_DIR:-$PWD}/eval-log/run-extract-blueprint-knowledge"` で dependency graph knowledge へ記録する (plugin root の下には書かない)。

### ゴールシーク検証（task-graph consumption）

`engine: task-graph` の完了判定前に、progress checklistとintermediate traceから依存順消費を機械検査する。`ESB_RUNTIME_ROOT` は上記配線と同じ project root の absolute path にする。配線の箇条で2つのfileをrunごとに切り替えているので、この検査が読むのは今回のrunのtraceだけである。intermediate不在、unknown依存、cycle、ready最小ID以外の選択、依存未選択、選択証跡なきdone、未完了itemを残したcompletedはfail-closedにする。

```bash
ESB_RUNTIME_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
python3 -I - "$ESB_RUNTIME_ROOT/eval-log/run-extract-blueprint-progress.json" "$ESB_RUNTIME_ROOT/eval-log/run-extract-blueprint-intermediate.jsonl" <<'PY'
import json, os, re, sys

progress_path, intermediate_path = sys.argv[1:]
progress = json.load(open(progress_path, encoding="utf-8"))
if progress.get("engine") != "task-graph":
    raise SystemExit("progress.engine must be task-graph")
checklist = progress.get("checklist", [])
ids = {item.get("id") for item in checklist}
deps_of = {item.get("id"): list(item.get("depends_on") or []) for item in checklist}
for item_id, dependencies in deps_of.items():
    for dependency in dependencies:
        assert dependency in ids, f"{item_id}: unknown depends_on={dependency}"

WHITE, GREY, BLACK = 0, 1, 2
colors = {item_id: WHITE for item_id in ids}
for start in ids:
    if colors[start] != WHITE:
        continue
    colors[start] = GREY
    stack = [(start, iter(deps_of[start]))]
    while stack:
        item_id, pending = stack[-1]
        dependency = next(pending, None)
        if dependency is None:
            colors[item_id] = BLACK
            stack.pop()
        elif colors[dependency] == GREY:
            raise AssertionError(f"depends_on cycle: {item_id}->{dependency}")
        elif colors[dependency] == WHITE:
            colors[dependency] = GREY
            stack.append((dependency, iter(deps_of[dependency])))

assert os.path.exists(intermediate_path), "task-graph intermediate trace is missing"
rows = [json.loads(line) for line in open(intermediate_path, encoding="utf-8") if line.strip()]
traced = [row for row in rows if "ready_set" in row and "selected_item" in row]
assert traced, "ready_set/selected_item trace is missing"
numeric = re.compile(r"^C(\d+)$")
def sort_key(item_id):
    match = numeric.match(item_id)
    return (0, int(match.group(1)), item_id) if match else (1, 0, item_id)

selected = []
items = {item["id"]: item for item in checklist}
for index, row in enumerate(traced):
    ready, selected_item = row["ready_set"], row["selected_item"]
    if not selected_item:
        continue
    assert ready, f"iteration {index}: selected_item with empty ready_set"
    assert selected_item == sorted(ready, key=sort_key)[0], f"iteration {index}: not minimum ready id"
    assert selected_item in items, f"iteration {index}: unknown selected_item={selected_item}"
    assert all(dependency in selected for dependency in deps_of[selected_item]), (
        f"iteration {index}: dependency not previously selected for {selected_item}"
    )
    available = items[selected_item].get("available_from_iteration", 0)
    assert row.get("iteration", index) >= available, (
        f"iteration {index}: {selected_item} selected before available_from_iteration={available}"
    )
    selected.append(selected_item)

selected_set = set(selected)
untraced_done = [item["id"] for item in checklist if item.get("status") == "done" and item["id"] not in selected_set]
assert not untraced_done, f"done item without selected trace: {untraced_done}"
unfinished = [item["id"] for item in checklist if item.get("status") in ("pending", "blocked")]
if progress.get("status") == "completed":
    assert not unfinished, f"completed with unfinished items: {unfinished}"
max_loops = progress.get("max_loops")
if isinstance(max_loops, int) and len(checklist) > max_loops:
    raise AssertionError(f"checklist size {len(checklist)} exceeds max_loops {max_loops}")
print(f"task-graph consumption OK: {len(traced)} traced iterations")
PY
```

### ゴールシーク検証（goal anchor）

各周回末の追記を済ませてから、progress と中間成果物 JSONL の整合を共通 validator で機械検証する。全行に `required_keys` (正本は validator の `REQUIRED_KEYS`) があり、`iteration` が連番で progress の `iteration` と一致し、`original_goal` が空でなく全行で不変で、progress の `original_goal_hash` が `hashlib.sha256(original_goal)` と一致することを確かめる (ゴール改竄検出)。exit 0 以外なら周回を止めて差し戻す (1=契約違反。progress か intermediate が無いときも含む / 2=引数の誤りか JSON を読めない)。hash を取り直して通さない。

```bash
ESB_RUNTIME_ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-inline-goal-seek-anchor.py" \
  "$ESB_RUNTIME_ROOT/eval-log/run-extract-blueprint-progress.json" \
  "$ESB_RUNTIME_ROOT/eval-log/run-extract-blueprint-intermediate.jsonl"
```

validator `../../scripts/validate-inline-goal-seek-anchor.py` は harness-creator の goal-seek-runtime 正本を byte 一致で写したもので、渡された path をそのまま開く。追記先と食い違わないよう、上の依存順消費の検査と同じ絶対 path を渡す。

## 局面カタログ (順序は都度判断)

下記は固定順序ではなく、ゴールシークループが未達チェックリスト項目に応じて選ぶ局面群。各局面の詳細手順・入出力契約は `prompts/R1-R3` を正本とする。

### 局面: 認可 preflight と取得 (R1-fetch)

bootstrap の前に、URL を含まない別の Bash 呼び出しで、前 run が残した `.esb-authz` を `.esb-authz.<UTC の YYYYMMDDTHHMMSSZ>` へ退避する (`prompts/R1-fetch.md` 2.5 の退避の python3。`--resume` の run も同じ)。`.esb-authz` が残っていると hook は run の初めからアクティブになり、C12 bootstrap の呼び出し自身が、別 origin の evidence 不在・TTL (24 時間) 切れ・前 run の deny のどれかで exit 2 になる。退避先の名前は hook が探す `.esb-authz` に当たらないので hook は非アクティブに戻る。budget の既消費分は C09 が書く `<run-dir>/crawl-resume-state.json` の request ledger から C12 が導くので、退避しても戻らない。移した dir は監査のために残す。exit 0 でないとき (退避先が既にあるときを含む) は bootstrap に進まずに報告して止まる。

退避のあとの bootstrap は `Bash(python3 *)` で許可された**単一 Python 呼び**が正本: `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/authz-classify.py" --url <url> --evidence-out <authz-dir>/authz.json --budget-out <authz-dir>/budget.json [--crawl-mode full_site]` (`--resume` では `--start-run --coverage-manifest-in ... --discovered-urls ...` を足す)。`<authz-dir>` は hook が探す `${CLAUDE_PROJECT_DIR:-$PWD}/.esb-authz` に固定する (ほかの dir に書くと hook は evidence を見つけず、`.esb-authz` も無ければ非アクティブのまま enforce しない)。`authz-classify.py` 自身が出力親dirを作成して C12 authz とbudgetを同一処理で発行し、allow/deny/unknown と budget/crawl_profile を確定する (unknown は deny)。C08 hook は `.esb-authz` が無い (かつ下の env が無い) 間は非アクティブで全 tool call を素通しするので bootstrap も通り、完了時にはdir+evidenceが揃うため、以後の全tool callがenforceされる (evidence不在窓なし)。`ESB_RUN=1` は hook が別プロセスでspawnされるため Bashセッション内exportでは継承されない。セッション起動時 env に `ESB_RUN=1` か `ESB_AUTHZ_DIR` を置くと、hook は dir の有無によらず初めからアクティブになり、bootstrap はその origin の有効な evidence が既にあるときしか通らないので、新しい run ではどちらも置かない。全 fetch は C08 hook の fail-closed 境界内で走る。

allow のとき `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/fetch-snapshot.py" --url <url> --out-dir <dir> --authz-evidence <authz-dir>/authz.json --request-budget <authz-dir>/budget.json [--discover-urls --discovered-urls-out ...] --coverage-manifest-out <run-dir>/crawl-resume-state.json` で snapshot + discovery。分類済み対象を同じ run で取得する引数 (同じ budget と `--continue-run --scope-manifest-in`)・鍵画面の C15・停止・run の ledger と `--resume` は `prompts/R1-fetch.md` の 2.5 を正本とする。

### 局面: 分析への fan-out (R2-analyze)

`frontend-surface-analyzer` を独立 context の worker として先行起動し fact records を得てから、`backend-inference-analyzer` / `uiux-rationale-analyzer` / `content-intent-analyzer` を C03 出力起点の直交レーンとして起動し、最後に `architecture-essence-synthesizer` へ fan-in する。各 analyzer は fact/inference を分離 JSON として成果物ディレクトリへ Write で書き出す (応答長起因の無言欠落を排除)。C03 は追加 network を起こさず、R1 の保存物と C1 が残した `<run-dir>/render/<screen_id>/render-result.json` を読む。

### 局面: 文書化と自己検証 (R3-document)

`python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --extraction <json> --out-dir <dir> --request-ledger <f>` で章別 draft + Mermaid + layout を生成し、`python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --check-screens --extraction <dir>/blueprint.json --out-dir <dir>` と `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/mermaid-validate.py" --docs-dir <dir>` で自己検証。draft_hash を固定する。

`--extraction` の JSON はどの analyzer も丸ごとは出さないので main context が組む。選択の前 (最小の draft) と選択の後の組み方は `prompts/R3-document.md` の「extraction の producer と最小形」を正本とする。

## Key Rules

1. **fact ≠ inference ≠ gap**: 観測は provenance 付き fact、推測は evidence_refs+confidence 付き inference、未観測は observation_gap。gap を無言欠落や inference へ昇格させない。
2. **proposer ≠ approver** を保つため、独立品質評価は「ハンドオフ」に従って C02 の verdict で判定する。
3. **低負荷不変**: 対象 origin 並列 1・最小間隔・request/byte budget・Retry-After・stop 条件は single/full_site 両モードで不変。full_site は per-run 有界 + multi-run resume で全 URL へ到達する。並列 1 と request budget が数えるのは request ledger に載る C12 の robots preflight と C09 の request で、これは 1 つずつ始める。C15 は通信しない (Key Rule 4)。
4. **認可外へ egress しない**: C12 が allow した AuthzEvidence 範囲外・認証必須領域へフェッチしない (C08 が fail-closed 遮断)。対象 origin へ通信するのは C12 の robots preflight と C09 だけで、run 中の WebFetch は C08 が origin に関わらず遮断する。C15 は C09 の snapshot を digest で照合して `file://` で開き、全 host の名前解決を止め (`--host-resolver-rules`)、proxy を到達しない loopback に向ける (`--proxy-server`) ので、対象 origin にも第三者 origin にも届かない。外部 CSS/JS/API を再生しないので、それに依存する観測は gap にする。
5. **共有決定論ゲートの SSOT**: `mermaid-validate.py` (C10) / `doc-emit.py --check-screens` (C11) は C01 の自己検証と C02 の独立評価で同一ロジックを共有する。
6. **参考/学習目的注記**: 各正本へ参考/学習目的限定注記を焼く (C11 が担保)。

## ハンドオフ

- `diagnose` 後、C01 は draft ディレクトリの絶対 path と `sink-status.json` に固定した `draft_hash` を返す。extract-blueprint コマンドの Step2 が C02 を起動し、C02 FAIL・receipt 不在・hash 不一致の扱いは Step3 が担う。コマンドの正本はプラグインルートの `commands/extract-blueprint.md`（Antigravity の配布物では、build がコマンドの定義を plugin の references の下の source-commands へ移す）。
- `/run-extract-blueprint` を直接起動して `diagnose` を選んだ場合は、[C02 の Runtime root contract](../assign-blueprint-fidelity-evaluator/SKILL.md#runtime-root-contract) に従って独立 context で C02 を起動し、同じ Step3 で判定する。
- **`.esb-authz` の後始末**: `draft_hash` を返したら (diagnose)、`prompts/R1-fetch.md` 2.5 の退避の python3 で `.esb-authz` を退避する。残すと hook がアクティブのままになり、この run と関係のない origin への fetch まで遮断する。diagnose の後に C1 が取得を続けるときは、C1 が終わってから退避する。取得が止まって run を終えるとき (C12 の deny/unknown・C08 の遮断・TTL 切れ・C1 の失敗) も、報告の前に同じく退避する。
- **下流適用**: C02 PASS (ローカル品質評価) 済 blueprint は `run-blueprint-apply` (C14) が自社適用 recommendations の入力に使う。

## Gotchas

C15 が記録するのは C09 で取得済みの HTML のオフライン再描画結果である。外部リソースに依存する表示や挙動を観測済みとして扱わない。

- **`export ESB_RUN=1` は hook に届かない**: PreToolUse hook はハーネスが別プロセスで spawn するため Bash セッション内 export を継承しない。C08 run-scoping のアクティブ化は `.esb-authz` ディレクトリの検出が正 (R1-fetch 局面で前 run の `.esb-authz` を退避したあと、bootstrap の `authz-classify.py` 単一 Python 呼びが親dirごと作成する)。`ESB_AUTHZ_DIR` と `ESB_RUN` は新しい run では置かない。`ESB_RUN=1` はセッション起動時 env としてのみ有効で、置くと新しい run の bootstrap が遮断されるので置かない (R1-fetch 局面)。
- **`.esb-authz` を手作業で先行作成しない**: 空dirだけがあるとhookがアクティブ化し、evidence producerであるC12をevidence不在として遮断しうる。bootstrapは親dirを原子的に用意する `authz-classify.py` の単一Python呼びで行う。前 run の `.esb-authz` も同じ理由で bootstrap を遮断しうるので、bootstrap の前に `prompts/R1-fetch.md` 2.5 の python3 で退避する。
- **MCP を使わない (browser 観測は progressive enhancement)**: 本 skill は外部 MCP 接続を持たず、C09 静的 HTTP snapshot を baseline 観測とする (WebFetch は使わない)。JS 実行後 DOM・画面遷移・screenshot・computed style は C1 が C15 `browser-render.py` (MCP 非依存のローカル headless Chrome via Bash) で取得を試みて `<run-dir>/render/<screen_id>/render-result.json` に残し、ブラウザや snapshot が利用できない場合と外部資源に依存する場合は、C03 が理由付きでこれらを `observation_gap` (blocked) として記録する。ブラウザ由来で取れなかった画面 (exit 3=browser-unavailable と cause、exit 0 で screenshot が無い screenshot-failed) は `site_inventory.render_gaps` にも載せる (無言欠落禁止・inference へ昇格させない)。
- **budget は coverage manifest で引き継ぐ (out-dir ではない)**: C09 は渡された budget の `remaining` から数え (`--continue-run` では `current_run` の残量から)、out-dir の ledger を書く。既消費分が次の C12 に引き継がれるのは、C09 が書いた `<run-dir>/crawl-resume-state.json` を C12 の `--coverage-manifest-in` へ渡したときだけで、渡さずに C12 を呼ぶと budget は新規に始まる。C11 の `site-coverage-manifest.json` は request ledger を持たないので代わりにならない。`--resume` の bootstrap は C12 に `--start-run` を付けて今 run の起点 (`run_start_ledger`) を固定する (full_site の per_run は起点からの消費で数え、single は origin の累計で数える)。瞬間負荷レバー (並列 1・最小間隔・Retry-After・停止条件) は常に不変。
- **verdict receipt のディレクトリは絶対 path で渡す**。判定側は `ESB_VERDICT_DIR` (未設定なら判定側の作業ディレクトリの `.esb-verdict` を絶対 path にしたもの。コマンドの Step2 と同じ) を `--verdict-dir` で C02 に渡す。C02 はその絶対 path にだけ receipt を書き、判定側は同じディレクトリを読む (C02 の cwd で相対 path を解決させない)。receipt が無いときの扱い (再評価は 1 回まで) はコマンドの Step3 に従う。

## Additional Resources

- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/` — `authz-classify.py` (C12) / `fetch-snapshot.py` (C09) / `browser-render.py` (C15) / `doc-emit.py` (C11) / `mermaid-validate.py` (C10) / `validate-inline-goal-seek-anchor.py` (goal anchor 検証) / `extract-plugin-root.py` (兄弟 plugin root の解決)
- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/agents/` — `frontend-surface-analyzer` (C03) / `backend-inference-analyzer` (C04) / `uiux-rationale-analyzer` (C05) / `content-intent-analyzer` (C13) / `architecture-essence-synthesizer` (C06)
- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/hooks/pre-fetch-authz-guard.py` (C08) — fetch-authz 単一述語の fail-closed hook (matcher=`Bash|WebFetch`)
- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/schemas/` — `fact-inference-confidence.schema.json` / `system-blueprint.schema.json` (横断データ契約)
- `prompts/R1-fetch.md`〜`R3-document.md` — 責務プロンプト (7 層)
