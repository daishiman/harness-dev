# harness-creator 完全解剖 — 何をどう構築し、何が出来上がるのか

> 対象: `plugins/harness-creator/`（version 1.4.104 / skills 22 + agents 2 + commands 4）
> 目的: (A) ハーネスをどう構築しているか (B) 出来上がったハーネスがどんな要素で構成されるか — を漏れなく抽出する
> 位置づけ: 本書は**解説文書**であり正本ではない。正本は各章末の「正本」欄に示すファイル。
> 配置理由: plugin 配下は `lint-ssot-duplication.py` が正本の再掲を violation 判定するため、解説は `doc/` 配下に置く。

---

## 第0部 用語 — 「ハーネス」とは何か

このリポジトリで **ハーネス (harness)** とは、次の 2 つを束ねた構築物の総体を指す。

1. **Capability**（能力の実体）… Skill / Agent / Hook / Command / Plugin-Composition / Prompt / Workflow の 7 種
2. **評価・統治機構**（能力を腐らせない仕組み）… rubric / verdict / lint / feedback loop / knowledge loop / governance

つまり「動くもの」だけでは harness ではない。**動くもの + それが正しいことを機械が証明し続ける仕組み** が harness。

harness-creator はその harness を作る **メタハーネス**であり、自分自身も上記の規約に従っている（dogfooding）。
2026-07-02 に `skill-creator` → `harness-creator` へ改名されたのは、「スキルを作る道具」から「ハーネスを作る道具」へ対象が拡大したため。

---

# 第1部 入口 — 何を作りたいときにどれを叩くか

| 作業 | 入口 | 主な産物 |
|---|---|---|
| 構想からプラグインを計画する | `/plugin-dev-plan <構想>` | 仕様、部品一覧、handoff |
| 指示やハーネスを監査する | `/harness-creator:capability-build audit <対象>` | 報告、差分案、測定案 |
| 合意した変更を試す | `/harness-creator:capability-build improve <対象>` | 差分と前後の観測 |
| スキルなどの部品を作成する | `/harness-creator:capability-build create <kind> <名前>` | 作成した部品、起動方法、完了検査 |
| 既存計画から作成する | `/harness-creator:capability-build --handoff <handoff>` | 作成物と依存・受入証拠 |
| 配布のパッケージを調べる | `run-plugin-package-check` | 該当する PKG 検査結果 |

各製品からの起動と対象への書込条件は [作成・改善・監査の入口](../../plugins/harness-creator/skills/run-build-skill/SKILL.md) を参照する。

---

# 第2部 どうやって構築しているか（構築メカニズム）

## 2.1 全体像 — 4 層構造

```
[計画層]  plugin-dev-planner  … 構想 → 13 phase + routes[] + task-graph
    │  E1 境界
[実行層]  capability-build    … task-graph を並列 dispatch する dispatcher
    │  E2 境界
[生成層]  run-build-skill     … 1 Capability の実体を生成する唯一のエンジン
    │
[検証層]  lint群 / assign-* evaluator / elegant-review / PKG gate / governance
```

## 2.2 パイプライン境界 E1〜E4

| 境界 | producer → consumer | 渡すもの | gate |
|---|---|---|---|
| **E1** | intake → plan | `intake.json`（goal-spec へ反映） | `check-intake-consumption.py`（PB-C04） |
| **E2** | plan → build | handoff（routes[] + task_graph_ref） | `check-route-component-parity.py`（PB-C08） |
| **E3** | 改善 → plan | improvement-handoff | `check-provenance-chain.py`（PB-C05）と `enforce-provenance-chain` hook（PB-C11）。意味の整合は improvement-reviewer が見る（PB-C10） |
| **E4** | build 中の発見 → planner | discovered-task inbox | `record-task-graph-knowledge.py` の完了ゲート（TG-C08）。受け取り側は `accept-discovered-task.py --inbox` |

**識別子 namespace**（裸の `Cxx` は禁止）

| prefix | 意味 | 例 |
|---|---|---|
| `PB-Cxx` | パイプライン契約 | PB-C01〜C11 |
| `TG-Cxx` | task-graph 実行 | TG-C01〜C10 |
| `ENG-Cxx` | 生成 harness へ同梱される engine | ENG-C01/C02/C06/C07/C08 |
| `route Cxx` | plan ローカル | route 内でのみ有効 |

正本: `plugins/harness-creator/references/pipeline-boundary-contract.md`

## 2.3 task-graph route モード — 2 重ループ

`/capability-build --handoff <handoff>` の既定モード。**node は 13 phase の §5 チェックリスト項目の決定論射影**であり、routes[] と同粒度ではない。`entity_ref == route.component_id` で node → route を決定論 join する。

### 内ループ（build-execution）

| 手順 | 実体 | 契約 |
|---|---|---|
| 0 | `manage-build-lease.py --lock-action acquire` | TG-C07。lock TTL 7200s |
| 0 | `derive-route-build-obligations.py` → `plan-verification-obligations.py` | 証明義務の導出 |
| 1 | `dispatch-ready-set.py` | TG-C01。`ready_batch` / `conflicts` / `blocked` / `graph_hash_pin` |
| 2 | `--max-workers`（既定2）以内で dispatch | `file_ownership` を worker に渡す |
| 3 | `sync-task-state.py` | TG-C02。**dispatcher 自身のみ**が直列呼出（単一 writer）。heartbeat は lock TTL の 1/3 以下 |
| 4 | ローリング発火 | **barrier 禁止**。done の write-back そのものが次 dispatch の発火条件 |
| 5 | `summarize-task-progress.py` (TG-C05) → `completion-evidence.json` → `build-summary.json` → **TG-C09 `project-task-status.py`** → lock release | TG-C09 は非スキップ必須 |

**TG-C09 が必須な理由**: `task-execution-report.html` は build 完了の必須成果物。これを生成せずに completed を宣言してはならない。レポートは「why & value（なぜ作ったか・何の価値か）」セクションの携帯が必須。

### 外ループ（spec-improvement）

結合点は 2 つだけ。

- **結合点1 = 完了ゲート TG-C08**: `record-task-graph-knowledge.py`。`completion_gate: blocked` なら `handback_command` と `next_steps[]` を提示して止まる。
- **結合点2 = graph_hash の provenance-gated repin**: 承認済み discovered-task に由来する hash 以外での re-pin は拒否される（`--repin-graph-hash` は `--authorized-hash` 併用が必須）。

### actor 責務の分離（設計の中核）

> **活性（前に進める）は AI orchestrator、安全と決定性は決定論 script、不可逆な仕様変更の承認は人間。**

この 3 分割が harness-creator 全体の背骨。AI に判断させる箇所は極小化されており、たとえば stall→emit で **AI 判断が必要な引数は `--node-title` と `--reason` の 2 つだけ**、残りは TG-C05 の構造化フィールドから機械導出される。

### 片方向 writer の逆説

harness 側が task-graph を直接書かないのは 4 つの理由による: ①canonical serializer の二重化 ②structural な二段受理のバイパス ③provenance の断裂 ④同時書込 race。

正本: `plugins/harness-creator/commands/capability-build.md`

## 2.4 作成仕様と生成器

`render-frontmatter.py --spec` が [capability spec](../../plugins/harness-creator/skills/run-build-skill/schemas/capability-spec.schema.json) を読み、種別に応じた構造を作る。既存の brief は `--convert-brief` で同じ入力形式に変換する。利用者の完了条件に固有のコードやデータが必要なら、仕様とともに出力を補う。検査の入口は §4.1。

## 2.5 ゴールシーク・パラダイム（構築思想の中核）

harness-creator は生成物に **固定手順を書かせない**。代わりに 4 ブロック構造を強制する。

| ブロック | 内容 |
|---|---|
| **Goal** | 到達状態を状態記述で書く（動作の列挙ではない） |
| **Why** | なぜその状態が必要か |
| **Checklist** | 完了チェックリスト（CL-1〜CL-n） |
| **Loop** | ゴールシークループ 6 ステップ |

**ゴールシークループ 6 ステップ**
1. 現状評価 → 2. 手順生成 → 3. 実行 → 4. 検証 → 5. **中間成果物スナップショット（Anchor Step）** → 6. 反復/差し戻し（既定 5 周）

**適用マトリクス**

| sub-role | 適用 |
|---|---|
| `run-*` / `wrap-*` / `delegate-*` | 必須 + default-ON |
| orchestrator / agent / agent-team / hook-integrated | 必須相当 |
| `assign-*` | 構造のみ（loop は配線しない＝採点者は反復しない） |
| `ref-*` | 対象外（静的参照） |

**執行**: `with-goal-seek` combinator が default-ON、`lint-goal-seek.py` が固定 `### Step N:` の羅列を violation として検出する。

### ドリフト圧縮アンカー（Step 5 の実体）

各周回の末尾に `eval-log/<skill>-intermediate.jsonl` へ 5 要素を追記する。

| フィールド | 意味 |
|---|---|
| `original_goal` | 不変。SHA-256 で pin される |
| `current_goal_snapshot` | 今この周回で追っているゴール |
| `delta_from_original` | 原ゴールからのズレ |
| `merged_directive_for_next` | 次周回への統合指示 |
| `drift_signal` | 6 種の enum |

これは長い反復で起きる「集約化ドリフト（ゴールがじわじわ抽象化・矮小化する現象）」を可視化し、押し戻すための機構。

### 達成判定（GOAL VERIFICATION）

fresh agent 1 体が `original_goal` に対し **PASS | FAIL + blocker 列挙のみ**を返す。**点数の出力は禁止**（点数を出すと点数を最適化する Goodhart 化が起きるため）。

### コンテキスト配置（必要時のみ分離）

既定は親セッション内の `inline`。独立 context が必要な場合だけ SubAgent、独立した並列所有権がある場合だけ Agent Team を明示する。意味評価は生成 context から分離し sycophancy（自分の生成物を自分で甘く評価する）を防ぐが、軽い決定論ループまで常時 fork しない。

### goal_seek.engine

既存スキルが周回を宣言する場合は、実行と記録を [ゴールシークの資料](../../plugins/harness-creator/skills/run-skill-feedback/references/goal-seek-paradigm.md) に照らす。`task-graph` は実際の依存グラフがある場合に使う。

## 2.6 sub-role prefix — ディレクトリ名が設計規約になっている

| prefix | 責務 | 書込 |
|---|---|---|
| `run-*` | オーケストレーション | 可 |
| `assign-*` | 採点・検査 | **read-only** |
| `ref-*` | 静的参照（leaf） | 不可 |
| `delegate-*` | 外部委譲 | — |
| `wrap-*` | 安全ラッパ | — |
| `lookup-*` / `dispatch-*` | 将来予約 | — |

**依存方向は `run-* → assign-* → ref-*` の一方向のみ**。逆流は lint が検出する。22 個の skill 名を見るだけで責務が判別できるのはこの規約の効果。

正本: `plugins/harness-creator/skills/ref-skill-naming-convention/references/prefix-axis-matrix.md`

## 2.7 単体スキルの作成

単体スキルも他の種別と同じ [作成の入口](../../plugins/harness-creator/skills/run-build-skill/SKILL.md#生成) を使う。既存の登録や公開先への変更が必要な場合は、操作範囲を確認してから反映する。

## 2.8 profile × stage の直交 2 軸

| 軸 | 値 | 意味 |
|---|---|---|
| **profile** | `incremental` / `build-only` / `exhaustive` | **証明の深さ** |
| **stage** | `draft` / `release` | **どこまで作るか** |

この 2 軸は直交しており、「draft だから検証を省く」も「exhaustive だから release」も成立しない。

## 2.9 verification obligation DAG

claim を `deterministic` / `semantic` / `observational` / `audit` の 4 種に compile し、fingerprint に束縛された PASS receipt で再利用する。

旧来の「routes × agents × methods × iterations」型のコストモデル（検証コストが組合せ爆発する）は明示的に否定されている。同じ fingerprint なら証明を使い回す設計。

## 2.10 ナレッジループ Loop A / Loop B

| ループ | 対象 | consult タイミング |
|---|---|---|
| **Loop A** | 生成された harness 側 | runtime consult |
| **Loop B** | harness-creator 自身 | build-time consult（Step 1 で `search_knowledge.py`） |

Loop B が dogfooding の実体。過去 build で得た知見が次の build の入力になる。

**curated seed と runtime state の責務分離**: `knowledge/` に展開されるのは immutable な curated seed だけで、運用中に観測した外部知能（observe / 重複統合 / 再利用 / 昇格）の実装正本は配布可能な `skill-governance-adapters` plugin 側にある（engine / adapter / caller / schema / contract 各 1 件）。harness-creator が持つ `skills/run-build-skill/scripts/build-external-intelligence.py` と `build-external-intelligence-runtime.py` は、`scripts/plugin_resources.py` の `forward_external_intelligence(provider="skill-governance-adapters")` を呼ぶだけの**薄い互換転送シム**であり、runtime state は plugin package の外に置く。`lessons-learned/` や `knowledge/` へ hook が直接追記することは禁止。

正本: `plugins/harness-creator/plugin-composition.yaml` の `contract.invariant`（knowledge-loop 責務分離の項）

---

# 第3部 出来上がったハーネスは何で構成されるか（産物の要素）

## 3.1 Capability 7 kind

| kind | 実体 | 必須追加フィールド |
|---|---|---|
| **skill** | `skills/<name>/SKILL.md` + 付帯資産 | （commonCore のみ） |
| **agent** | `agents/<name>.md` | `tools`, `context_isolation`（fork / inherit。`assign-*` は fork）。公式の `isolation` は `worktree` だけを取り、`context_isolation` と併記できる |
| **hook** | `hooks/hooks.json` の定義 + script（Claude=標準自動検出 / Codex=そこから生成した `hooks/codex-hooks.json` を manifest で明示参照） | `event`（schema enum 10 種）, `command`（+ `exit_code_policy`, `side_effect_scope`） |
| **command** | `commands/<name>.md` | `argument-hint`, `allowed-tools`（entrypoint は薄いラッパであること） |
| **plugin-composition** | `plugin-composition.yaml` | `capabilities` |
| **prompt** | `prompts/R<n>-<role>.md` | `layers`（minItems=maxItems=7 の 7 層構造） |
| **workflow** | `workflow-manifest.json` | `phases` |

## 3.2 CapabilityManifest（統一宣言スキーマ）

`allOf: [commonCore, oneOf[kindSkill | kindAgent | kindHook | kindCommand | kindPluginComposition | kindPrompt | kindWorkflow]]`

**commonCore.required** = `name` / `description` / `kind` / `version` / `owner`

**commonCore.optional** =
`tags` / `since` / `last-audited` / `audit-trigger` / `contract{intent, interface, invariant}` / `rubric_refs` / `responsibility_refs` / `knowledge_loop` / `feedback_contract`

正本: `plugins/harness-creator/skills/run-build-skill/references/capability-manifest.schema.json`

## 3.3 skill の frontmatter に実際に並ぶもの

実例（`run-plugin-package-check`）で見ると、生成された skill は以下を持つ。

```yaml
name / description / disable-model-invocation / user-invocable
argument-hint / arguments / allowed-tools / model
kind / prefix / effect
goal_seek:           # ゴールシークの実行方式
owner / since / version
source / source-tier / last-audited / audit-trigger
pair:                # 対になる assign-* evaluator
manifest:            # workflow-manifest.json
responsibility_refs: # prompts/R1-*.md, R2-*.md …
reference_refs:      # 本文から外へ出した references/
schema_refs:         # 入出力スキーマ
script_refs:         # 同梱 script 一覧
feedback_contract:   # ↓ 次節
artifact_delivery: artifact-delivery-v1   # 成果物の渡し方 (契約 id の参照)
```

`artifact_delivery` は契約 id を 1 行書くだけで、状態機械は写さない。状態機械の正本は `scripts/lint-entrypoint-artifact-first.py` の定数と `references/artifact-delivery-policy.json` の 2 か所にあり、両者が食い違うと lint が止まる。解決済みの中身は `python3 scripts/lint-entrypoint-artifact-first.py --print-contract` で見られる。以前は 105 本の SKILL.md と 61 本の workflow-manifest.json が同じ状態機械を丸ごと写していた。写しは正本と完全一致しか許されず持ち主ごとの情報が無かったので、参照に置き換えた。

この実例は `rubric_refs` を持たない。`rubric_refs` は採点軸を参照する skill（`run-contract-generate` など）だけが書く任意項目である（§3.2 の commonCore.optional）。

## 3.4 feedback_contract（自己評価契約）

各 skill が「自分が正しく動いた」と主張する条件を機械可読で宣言する。

```yaml
feedback_contract:
  max_iterations: 3
  criteria:
    - id: IN1              # pattern ^(IN|OUT|C)[0-9]+$
      loop_scope: inner    # inner = lint/script、outer = evaluator/elegant-review
      text: <達成条件を1文で>
      verify_by: script    # lint | test | script | evaluator | elegant-review | live-trial | human
      derived_from: [CL-1] # 完了チェックリストのどの項目由来か
```

- **inner ループ** = lint / script で機械判定できるもの
- **outer ループ** = evaluator / elegant-review が意味判定するもの
- `derived_from` により「チェックリスト項目 → 評価基準」の追跡が切れないことが保証される

正本（判定ロジック）: repo-root `scripts/feedback_contract_ssot.py`

## 3.5 SKILL.md に置く情報

目的、理由、完了条件、承認と安全の境界を保つ。順序が成果の正しさに効く場合は、操作を始める条件と理由を書く。生成される文章は [共通テンプレート](../../plugins/harness-creator/skills/run-build-skill/templates/capability.md) と対象の作成仕様で確認する。

## 3.6 skill ディレクトリの構成資産

```
skills/<name>/
├── SKILL.md                  # 本体（300行以下）
├── prompts/                  # R1-*.md, R2-*.md … 責務プロンプト（7層構造）
├── references/               # 静的参照。本文から溢れた仕様
├── schemas/                  # 入出力 JSON Schema
├── scripts/                  # Python 標準ライブラリのみ（.sh/.js 新規禁止）
│                             # Step 10 時はここへ 5 本が入る（search_knowledge /
│                             # build_index / record_usage / add_entry +
│                             # build-external-intelligence.py）
├── templates/                # 生成物の雛形
├── knowledge/                # ナレッジループの curated seed（knowledge を指定したときだけ。Step 10 で注入）
│                             # templates/knowledge-skeleton/<pattern>/ を展開
│                             # （index-search 型 or router-registry 型のいずれか）
└── workflow-manifest.json    # phase 定義（workflow kind のとき）
```

knowledge を指定したときは、`knowledge/` に選んだパターンの seed（index-search なら `knowledge-index.json` と `knowledge-{{category}}.json`、router-registry なら `registry.json`・`schema.json`・`router.json`）を展開し、`search_knowledge.py`・`build_index.py`・`record_usage.py`・`add_entry.py`・`build-external-intelligence.py` の 5 本を `knowledge/` ではなく `scripts/` へコピーする（[ナレッジループの契約](../../plugins/harness-creator/skills/ref-knowledge-loop/SKILL.md)）。

## 3.7 実行資産を配備する条件

実際の依存グラフを消費するスキルでは `sync-runtime-assets.py --task-graph <skill-dir>` で対応する資産を配備する。フィードバック機構を単独で届けるプラグインでは、配布用の `run-skill-feedback` を明示して同期する。

## 3.8 生成の正本

作成時は [capability spec](../../plugins/harness-creator/skills/run-build-skill/schemas/capability-spec.schema.json) と [共通テンプレート](../../plugins/harness-creator/skills/run-build-skill/templates/capability.md) を使う。保存済み成果物や実行履歴を検査するときは、その成果物のスキーマを参照する。

## 3.9 plugin-composition.yaml（ハーネス総体の宣言）

```yaml
name / description / kind: plugin-composition / version / owner
distribution: codex-marketplace

contract:
  intent:      <このハーネスは何のために存在するか>
  interface:   { inputs: [...], outputs: [...] }
  invariant:   # harness-creator 実測 15 個。1 項目 = 1 文字列で、文末に enforcement 注記を埋める
    - "<守るべきこと> (enforcement: <機械執行する script 名> または manual。manual 維持の理由: <意図的残置の理由>)"

capabilities:   # {kind, ref, tier} の列挙
  # harness-creator 実測: skill 31 / agent 7 / command 6 / script 16 / hook 6（計 66）
  # tier: core | ref | extension

dependencies:   # {from, to, type} の DAG
  # type: calls / reads / extends / evaluates / emits / writes / delegates / deploys
  # lint が循環を検出する

eval_sinks:     # 評価結果の出力先
governance:
  rubric_refs / changelog / roadmap
  merge_strategy: deep-merge
  conflict_policy: most-specific-wins
observability:
  hooks / metrics / lessons_path
```

**`invariant[]` の各項目に enforcement 注記が必須**なのが特徴（別キーではなく同じ文字列の末尾に `(enforcement: ...)` として埋める）。「守るべきこと」を書いたら「誰が守らせるか」を同時に書かせる。manual の場合は意図的に人間に残した理由の明記が要る。

正本: `plugins/harness-creator/plugin-composition.yaml`（リファレンス実装）

## 3.10 hook 配線（hooks/hooks.json と、そこから作る hooks/codex-hooks.json）

harness-creator の現行の plugin hook は **4 イベント / 6 コマンド**（PreToolUse / PostToolUse /
PostToolUseFailure / SessionEnd）。正本
`hooks/hooks.json` が唯一の配線元で、各コマンドは公開面 `hooks/<capability>.py` を起動し、
実体は対応する `skills/*/scripts/` の実装へ委譲する（`plugin-composition.yaml` の
`hook:` capability と 1 対 1）。コマンドは dual-root 形
`${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` で、どちらの product でも install 先に依存しない。

- Claude は標準自動検出で `hooks/hooks.json` を読むため、`.claude-plugin/plugin.json` に
  `hooks` pointer を重ねない（二重発火防止）。
- Codex manifest は `./hooks/codex-hooks.json` を明示参照する。これは `scripts/build-hook-registry.py` が
  `hooks/hooks.json` と `native-surfaces.toml` の `codex_matcher` から作る生成物で、手で直さない。
  Codex に無いイベント（PostToolUseFailure）は写さず、shell の観測は `Bash|apply_patch` に発火する。
- project 設定へ plugin hook を再投影しない。配信カーディナリティは plugin ごとに 1 とする。

## 3.11 eval-log 証跡群（作られたものの「証明書」）

| ファイル | 内容 |
|---|---|
| `skill-build-trace.json` | 再現性トレース + RTM(`requirement_coverage[]`) + `prompt_provenance` |
| `<skill>-build-plan.json` | Step 1 で決定論導出された build 計画 |
| `<skill>-intermediate.jsonl` | ドリフト圧縮アンカー（周回ごと append） |
| `<plugin>/pkg-<id>/<date>-<run>.json` | 各 PKG gate の個別ログ |
| `<plugin>/pkg-summary/<date>-<run>.json` | PKG 集約（run-report.schema.json 準拠） |
| `**/content-review/*-verdict.json` | elegance / rubric verdict |
| `**/*-score.jsonl` | 採点レコード（**実評価の正本**） |
| `route-*.json` / `plan-P*.json` | route / plan 単位の成果 |
| `completion-evidence.json` | 完了証拠。evidence[] は**裸の実在パスのみ**（注釈を付けると invalid） |
| `build-summary.json` | build 集約 |
| `task-execution-report.html` | TG-C09 の必須成果物。why & value セクション携帯必須 |

> `EVALS.json` の `evaluations[]` は **DEPRECATED**。実評価レコードの正本は `eval-log/**/*-score.jsonl` と `eval-log/**/content-review/*-verdict.json`。

## 3.12 配布まわり

| 項目 | Claude | Codex |
|---|---|---|
| manifest | `.claude-plugin/plugin.json` | `.codex-plugin/plugin.json` |
| marketplace | `.claude-plugin/marketplace.json` | `.agents/plugins/marketplace.json` |
| `distributable` | **false**（公開 marketplace 非配布） | **true**（単独 install 可） |
| root 変数 | `${CLAUDE_PLUGIN_ROOT}` | `${PLUGIN_ROOT}` — dual-root 形で両対応 |

`native-surfaces.toml` は `[activation]` / `[codex]` / `[discovery]` / `[[hooks]]` を持ち、
`activation_requires = ["user-install", "user-enable", "user-hook-trust"]` を宣言する。

**native surface projection (C01)**: `sync-native-surfaces.py` が唯一の desired-set owner。install / trust は `pending_user_gate` として分離される（＝ツールが勝手にユーザー環境へ有効化しない）。

`package-contract.json`: `package_mode: bundle` / `entry_points` / `requirements.external_clis`。live-trialは選択したruntimeのCLIだけを要求する。既定Claudeはtmux、明示選択のCodexはnative CLIを使い、原ログ・閉包・実user turnをruntime別に検証する。両方のCLIを同時に必須とはしない。未確認のhookや起動停止は合格へ読み替えない。

---

# 第4部 品質を保証する機構

## 4.1 生成物の検査

`extract-harness-audit-evidence.py check-generated <出力先> --spec <spec.json>` は、仕様と現物の一致、較正 lint、対象に該当する検査を一度に返す。どの検査を使うかは [lint-matrix](../../plugins/harness-creator/references/lint-matrix.json) が持ち、`lint-matrix-sync.py` が CI の配線と照合する。

## 4.2 設計 rubric（41 rule / threshold 80 / L0）

`rubric_id: skill-design`, `rubric_version: 1.6.0`, `threshold: 80`, `max_skill_md_lines: 300`, `trigger_count_min/max: 2/3`。

各 rule は `applies_to_kinds` でどの kind に適用するかを宣言する（`*` = 全 kind 共通核）。FM・NM と、BD・PD の大半は `skill` だけに適用する。`*` は BD-003・PD-001・RG-001・KL-* だけ。

1.4.0〜1.5.0 で、日本語の見出しを英語と同じ正規形として認めた。日本語は行全体の一致で照合する（英語は従来の部分一致）。

| 群 | 適用 | rule |
|---|---|---|
| **FM**（frontmatter） | skill | FM-001 name 正規表現(high) / FM-002 trigger phrase 有(medium) / FM-003 trigger 2〜3個(medium) / FM-004 description に内部動作の動詞を書かない(medium) / FM-005 動詞始まり(low) |
| **BD**（body） | skill（BD-003 のみ `*`） | BD-001 `## Purpose & Output Contract` か `## 目的と出力契約`(high) / BD-002 `## Gotchas` か `## つまずきやすい点`(medium) / BD-003 本文 ≤300 行(high) / BD-004 description の発動条件が本文に対応(medium) |
| **NM**（naming） | skill | NM-001 ディレクトリ名==name(high) / NM-002 命名 lint 通過 / NM-003 tree lint 通過 |
| **PD** | PD-001 は `*`、PD-002 は skill | PD-001 本文 ≤100 行 or references 有 / PD-002 冒頭 30 行に目的の見出し（`## Purpose`・`## Output Contract`・`## 目的と出力契約`）**と**禁則（`MUST`・`NEVER`・`禁止`・`必ず`・`Key Rule`、または見出し行 `## 守ること`）の両方 |
| **RG** | `*` | RG-001 出力 JSON に `rubric_hash`(rubric 自身の sha256) |
| **AG**（agent） | agent | AG-001 tools 明示 allowlist(high) / AG-002 `## Isolation` or `## Context Boundary`(high) / AG-003 phase 一意 id / AG-004 `## Handoff` or `## Output Contract` |
| **HK**（hook） | hook | HK-001 event が 10 種（PreToolUse / PostToolUse / PostToolUseFailure / UserPromptSubmit / Stop / SubagentStop / Notification / SessionStart / SessionEnd / PreCompact）のいずれか(high) / HK-002 matcher が具体的（**ワイルドカード禁止**, high） / HK-003 timeout 有界（無限待ち禁止） / HK-004 副作用の文書化 |
| **CM**（command） | command | CM-001 argument-hint / CM-002 allowed-tools が最小 allowlist（ワイルドカード・欠落禁止, high） / CM-003 実在する entrypoint skill を参照(high) |
| **PC**（composition） | plugin-composition | PC-001 capabilities[] 列挙(high) / PC-002 **依存が DAG（循環禁止）**(high) / PC-003 rubric 参照が解決可能 / PC-004 hook が実在 event に配線 |
| **PR**（prompt） | prompt | PR-001 **ちょうど 7 層**(high) / PR-002 `## Self-Evaluation` / PR-003 `## Output Format` 明示(high) |
| **WF**（workflow） | workflow | WF-001 phase が順序付き(high) / WF-002 各遷移に PASS/FAIL gate 条件(high) / WF-003 `max_iterations` 等の安全弁 |
| **KL**（knowledge-loop） | `*`（ゲート付き） | KL-001〜005。knowledge/ 不在なら**無条件 PASS**（誤減点防止） |

`severity_weights` は high / medium / low の 3 段。`merge_strategy: deep-merge` / `conflict_policy: most-specific-wins`。

正本: `plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json`

## 4.3 PKG-001〜017（package 契約 gate）

phase で段階が分かれる。**`--phase all` を明示しないと 010〜015 が黙って未検査になる**。

| PKG | 内容 | 適用 mode | phase |
|---|---|---|---|
| 001 | `claude plugin validate --strict` 通過 | bundle | 0 |
| 002 | `plugin.json` frontmatter 完備 | bundle, skill-only | 0 |
| 003 | package 単位の名前空間衝突検査 | bundle | 0 |
| 004 | SKILL.md frontmatter 完備 | bundle, skill-only | 0 |
| 005 | Agent definition 整合 | bundle | 0 |
| 006 | Hook registration 整合 | bundle | 0 |
| 007 | script 存在 + 実行可能 | bundle | 0 |
| 008 | settings 断片 lint | bundle | 0 |
| 009 | **外部参照ゼロ** | bundle | 0 |
| 010 | install smoke | bundle | 1 |
| 011 | uninstall 完全性 | bundle | 2 |
| 012 | upgrade 冪等性 | bundle | 2 |
| 013a | tool permissions scope | bundle | 2 |
| 013b | filesystem permissions scope | bundle | 2 |
| 013c | network permissions scope | bundle | 2 |
| 013d | MCP/external permissions scope | bundle | 2 |
| 014 | runtime contract 検証 | bundle | 2 |
| 015 | rubric 違反率しきい値 | bundle | 2 |
| 016 / 017 | 予約（未確定。参照すると warn） | — | — |

**規約**
- **PKG-013 は単独存在しない**。必ず 013a/b/c/d の 4 sub-check に展開する
- `skill-only` mode では PKG-002/004 のみ適用、他は skip ではなく **`not_applicable`**
- PKG-002〜008 / 014 は `assign-plugin-package-evaluator` へ `context: fork` で委譲（判定者の分離）
- 1 件でも `fail` なら exit 1 で下流パイプラインを止める
- `verdict.fail > 0` のとき `pkg_check_failed` を `.claude/logs/` へ 1 run 1 行だけ emit

正本: `plugins/harness-creator/skills/ref-pkg-contract/SKILL.md`

## 4.4 独立した完了検査

成果物を作った文脈から独立した読み取り専用の文脈で、利用者の完了条件との一致を見る。未達の条件と具体的な証拠を返す。条件を修正した後は、その条件だけを指定上限の範囲で再検査する。[評価役の契約](../../plugins/harness-creator/agents/elegant-initial-draft-evaluator.md)

## 4.5 二層分離 — 機械層と意味層

| 層 | 担当 | 判定形式 |
|---|---|---|
| **機械層** | PB-C04 / C05 / C08 / C11 | exit code |
| **意味層** | PB-C10 | fork した agent の verdict |

機械で決まることは機械で決め、意味の判断だけを AI に渡す。この分離が「AI が自分に甘い判定を出す」経路を構造的に潰している。

---

# 第5部 設計思想のまとめ（なぜこうなっているか）

1. **正本を 1 つに固定する（SSOT）** — `lint-matrix.json` が lint の、`rubric.json` が採点の、`capability-manifest.schema.json` が宣言形式の唯一の正本。再掲は lint 違反。
2. **評価者と生成者を分離する** — 生成本体は自分を採点しない。`assign-*` は read-only。評価は必ず `context: fork`。
3. **点数を最終判定に使わない** — GOAL VERIFICATION は PASS/FAIL + blocker のみ。点数を出すと点数が最適化される。
4. **手順ではなく状態を書かせる** — 固定 Step の羅列は `lint-goal-seek.py` が violation にする。ゴール + チェックリスト + ループ。
5. **ドリフトを可視化して押し戻す** — `original_goal` を SHA-256 で pin し、周回ごとに delta を記録する。
6. **活性は AI、安全と決定性は script、不可逆な承認は人間** — 3 者の責務分離。
7. **単一 writer** — task-state の書込は dispatcher のみ。race を設計で消す。
8. **barrier を置かない** — done の write-back が次 dispatch の発火条件（ローリング発火）。
9. **fail-closed** — evidence が実在しなければ blocked。tmux 不在なら BLOCKED。lint fail なら exit 1。
10. **自分自身に適用する（dogfooding）** — harness-creator の `plugin-composition.yaml` が生成物のリファレンス実装であり、Loop B で自分の build 知見を次の build に食わせる。

---

## 付録: 主要正本ファイル一覧

| 主題 | 正本 |
|---|---|
| 入口と標準フロー | `plugins/harness-creator/README.md` |
| 生成エンジン | `skills/run-build-skill/SKILL.md` |
| 作成 | `skills/run-build-skill/SKILL.md#生成` |
| task-graph dispatcher | `commands/capability-build.md` |
| パイプライン境界 | `references/pipeline-boundary-contract.md` |
| ゴールシーク | `skills/run-skill-feedback/references/goal-seek-paradigm.md` |
| 宣言スキーマ | `skills/run-build-skill/references/capability-manifest.schema.json` |
| sub-role 規約 | `skills/ref-skill-naming-convention/references/prefix-axis-matrix.md` |
| lint 集合 | `references/lint-matrix.json` |
| 設計 rubric | `skills/ref-skill-design-rubric/references/rubric.json` |
| PKG 契約 | `skills/ref-pkg-contract/SKILL.md` |
| 監査 | `skills/run-build-skill/SKILL.md#監査` |
| ハーネス総体宣言 | `plugins/harness-creator/plugin-composition.yaml` |
| feedback_contract 判定 | repo-root `scripts/feedback_contract_ssot.py` |
| package 契約 | `references/package-contract.json` / `native-surfaces.toml` |
