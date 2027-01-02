---
name: goal-seek-paradigm
description: harness-creator が生成する実行系 Capability の「固定手順を書かず、ゴール+チェックリストへ向かって都度手順を生成・反復する」中核パラダイムの正本定義。
kind: reference
owner: team-platform
since: 2026-05-24
source-tier: internal
---

# ゴールシーク・パラダイム（正本）

> 利用者の作業に周回が必要な場合は、達成手順を固定で列挙しない。ユーザーへ追加ヒアリングするのではなく、AI が既存コンテキストを仮想ヒアリング結果として扱い、**最適ゴール + 目的・背景 + 完了チェックリスト** を推定する。そのうえで、チェックリストが全充足するまで「手順を都度生成して実行する」ループを回す。`assign-*` は評価系のため Goal/Checklist 形は使うが、runtime loop は配線せず一度の採点で完結する。

## なぜ固定手順を書かないか

- 固定手順は実行時の文脈（入力・環境・中間結果）を無視するため、ゴールに対して脆い。前提が崩れると手順全体が破綻する。
- ゴールとチェックリストは**到達点**を定義するので文脈に強い。手順は「いまの未達項目を埋める最短経路」としてその都度導出するのが頑健。
- これにより、生成された各 Skill / Agent / Plugin は固有タスクに対して**自律的にステップを踏んでゴールを達成**できる。
- ヒアリング前提にするとユーザー負担が増える。曖昧さは AI が最尤仮説で補い、仮定・未確定事項を成果物に残して検証ループで潰す。

## ゴール推定（ユーザー質問なし）

`goal-spec` や `{{goal}}` が未確定でも、原則としてユーザーへ質問しない。AI は次の順に情報を読み、仮想ヒアリング済みとして最適ゴールを選ぶ:

1. ユーザーの直近依頼、明示制約、禁止事項
2. 会話履歴に含まれる目的・背景・成功条件
3. 対象ファイル、関連 manifest/schema/reference、直近 diff
4. 配線節が定める既存の `eval-log/<skill>-goal-spec.json`、handoff、eval-log があればその未達項目

候補ゴールが複数ある場合は、(a) ユーザー負担最小、(b) 観測可能性、(c) 既存制約との整合、(d) 完了チェックリスト化しやすさ、の順で 1 件に絞る。根拠が弱い判断は `constraints` に仮定として残し、実行を止めるほどの不明点だけ `open_questions` または `open_issues` に記録する。

## 4 ブロック構造（実行系の `## ゴールシーク実行` 配下）

| ブロック | 役割 | 書き方 |
|---|---|---|
| **ゴール (Goal)** | 達成すべき最終状態を 1 文 | 「〜が〜の状態になっている」完了形・観測可能 |
| **目的・背景 (Why)** | なぜそのゴールか（判断のよりどころ） | 1〜3 文。手順生成時の優先順位の根拠になる |
| **完了チェックリスト (Checklist)** | ゴール達成の受入基準 | `- [ ]` 形式の**検証可能**な項目。各項目は YES/NO で判定できること |
| **ゴールシークループ (Loop)** | 反復の規約 | 下記 6 ステップ固定 (現状評価/手順生成/実行/検証/Anchor Step/反復)。これは手順ではなく**メタ手順**＝反復の枠組み |

## 適用マトリクス

| Capability | Goal/Checklist 構造 | runtime loop wiring | 扱い |
|---|---:|---:|---|
| 周回を宣言した `run` / `wrap` / `delegate` | 完了条件を記す | 周回の記録を持つ | 既存の `goal_seek:` と progress/intermediate を照合する |
| エージェント・フックを持つ構成 | 担当範囲と完了条件を記す | 周回が必要なときに記述 | フックや委譲の境界は対象の仕様から読む |
| `assign-*` evaluator | 必須 | 対象外 | 採点網羅性を checklist で担保し、一度の read-only 採点で終了 |
| `ref-*` | 対象外 | 対象外 | 参照用。手順なし |

## ゴールシークループ（メタ手順・固定）

1. **現状評価**: チェックリストの未達 `[ ]` 項目を列挙する。全て `[x]` なら完了。
2. **手順生成**: 未達項目を満たすための手順を、その時点の文脈から**その場で立てる**（事前固定しない）。不足情報はユーザーへ聞かず、仮定を明示して進める。
3. **実行**: 立てた手順を実行する。
4. **検証**: チェックリストを再評価し、満たした項目を `[x]` に更新する。決定論的に検査できる項目は `## 検証` の script/lint へ寄せる。
5. **中間成果物スナップショット (必須・Anchor Step)**: 周回末に「中間成果物」を `eval-log/<skill>-intermediate.jsonl` へ追記する (詳細は下節「中間成果物」)。`original_goal`/`current_goal_snapshot`/`delta_from_original`/`merged_directive_for_next`/`drift_signal` を含める。Step 2 はこの直前周回の `merged_directive_for_next` と `original_goal` を**必須入力**として読む。
6. **反復 / 差し戻し**: 全 `[x]` まで 1→5 を繰り返す。規定周回（既定 5 周）を超えても未達、または `drift_signal` が `stagnant`/`widening`/`oscillating` で 2 周連続停滞した場合は、残項目と差分を `open_issues` として記録し人間 or 上位 orchestrator に差し戻す。

> ループ自体は固定で良い（これは「どう反復するか」の枠であり、「何をするか」の手順ではない）。固定してはいけないのは Step 2 の**中身**。

## コンテキスト配置（必要性で選択）

既定は `inline`。ゴールシークの契約と周回上限は保ちつつ、軽い実行では不要な委譲往復を作らない。`needs_independent_context: true` 、複数の独立ゴール、またはユーザーの明示指定がある場合だけ fork する:

- **SubAgent**: 独立 context が必要な 1 ゴールだけを委譲し、親には最終成果物パスとハンドオフ要約だけを返す。
- **Agent Team**: 並列度が要る／複数の独立ゴールを同時に回す場合は Team に分離する。各 teammate が 1 ゴールを担当し、親は集約結果のみ受け取る。

| 守ること | 理由 |
|---|---|
| 軽い単一ゴールは inline | 委譲の制御往復と重複 context を増やさない |
| 独立 context が必要な場合だけ fork | 重い中間試行による親 context 汚染を防ぐ |
| fork 時は最終成果物 + `handoff-*.json` 要約のみ返す | 親は結論だけ保持する |

> 追加の実行文脈は、分離が必要な周回を扱う場合に選ぶ。

## 周回の記録を検査する

既存スキルに `goal_seek:` がある場合は、その宣言に沿って記録を照合する。task-graph の実行資産を置く場合は、harness-creator の `skills/run-build-skill/scripts/sync-runtime-assets.py --task-graph <skill-dir>` で対象と範囲を指定する。

- リポジトリの `lint-goal-seek.py` は既存の ratchet を適用する。配線を持たないスキルは `### ゴールシーク配線を持たない理由` に観測可能な理由を記す。同じスキルで配線と例外を両立させない。
- **frontmatter `goal_seek:`**: `engine` と `fork` の 2 軸はどちらも既定 `inline`。Goal・Checklist・周回上限は維持し、task-graph / subagent / agent-team は brief で必要性が明示された場合だけ選ぶ。`needs_independent_context: true` の無指定 fork は `subagent` へ決定論導出する。加えて `max_loops`（既定5）を持つ。goal-spec・progress・intermediate の path は下の `### ゴールシーク配線` の本文に書き、frontmatter には同じ値を重ねない。例外は本文が `goal_seek.<key>` の名前で値を読ませる skill（例: frontmatter の progress / intermediate を展開させる skill）で、その key だけを残す。
- **`### ゴールシーク配線` サブセクション**: goal-spec のロード、周回 progress JSON 記録、コンテキスト分離、打ち切り規約を本文に明記する。
- **周回状態の契約**: 各周回の状態は harness-creator の `skills/run-build-skill/schemas/goal-seek-loop.schema.json` 準拠の `eval-log/<skill>-progress.json`（`iteration` / 各 checklist 項目 `{id,text,status}` / `open_issues` / `status`）に記録する。観測可能性をこの JSON で担保する。
- **lint 強制**: `lint-goal-seek.py` が Goal/Checklist と配線を、repo 横断の `plugins/harness-creator/scripts/lint-skill-runtime-profiles.py` が全 loop Skill の engine/fork、workflow 依存、委譲先、Task Graph 資産を検査する。後者は「対象データがDAG」と「Skill自身がruntime DAG」を分け、後者に実在する `depends_on` と消費証跡がある場合だけ Task Graph を認める。両方とも CI で fail-closed 実行する。

> 散文で意図を示し、schema と lint で周回の記録を検査する。ループ Step 2 で何をするかは AI が状況に応じて選ぶ。

## 中間成果物（ドリフト圧縮アンカー）

固定手順を持たないループは、放置すると AI が確率的に最尤＝**一般的に集約化された解**へ流れ、初期ユーザーゴール（具体寄りの要望）からドリフトする。これを防ぐため、各周回の末で「中間成果物」をスナップショットし、次周回の入力に混ぜる。これがアンカーとなり、初期ゴールから離れた瞬間に踏み直せる。

### 中間成果物の役割
- **アンカー**: 「最初にユーザーが求めたゴール」を不変保持し、毎周回そこへ視線を戻す。
- **差分検知**: 今周回の手順生成が向かっている「現在ゴール」と「初期ゴール」の差分を観測可能にする。
- **掛け合わせ入力**: 次周回の Step 2（手順生成）には *初期ゴール × 現在ゴール × 差分要約* を入力として与え、AI に単独で再導出させない (再導出すると初期ゴールから離れるため)。

### 周回ごとに残す 5 要素 (+ drift_signal)
| キー | 内容 | Writer | Timing | Source |
|---|---|---|---|---|
| `original_goal` | 初期に確定した（or 推定した）ユーザーゴール。**全周回で不変**。SHA-256 を `progress.original_goal_hash` に固定し毎周回照合する。 | iteration=0 で確定 | 初回 Anchor Step | `eval-log/<skill>-goal-spec.json` の `goal` |
| `current_goal_snapshot` | 今周回で AI が向かっている到達点を 1 文で明示。 | ループ実行 SubAgent | Anchor Step (Step 4 検証後) | Step 2 で立てた手順の意図 |
| `delta_from_original` | `original_goal` と `current_goal_snapshot` の差分（抽象化しすぎ／論点ズレ／粒度ズレを言語化）。差分なしなら空文字。 | ループ実行 SubAgent | Anchor Step | 両ゴールの自然言語比較 |
| `merged_directive_for_next` | 差分を埋めるため次周回 Step 2 に渡す指示。「`original_goal` の具体性を保ったまま `delta` を圧縮せよ」型。 | ループ実行 SubAgent | Anchor Step | delta + original_goal |
| `drift_signal` | `initial`/`aligned`/`compressing`/`stagnant`/`widening`/`oscillating` の 6 enum。schema 必須。 | ループ実行 SubAgent (自己評価) | Anchor Step (Step 5 反復判定前) | 前周回 delta との比較 |

### 最小サンプル (intermediate.jsonl の 2 行)

```jsonl
{"iteration":0,"original_goal":"ユーザーAが特定ファイルXのバグYを修正したコミットを得る","current_goal_snapshot":"file Xの当該関数の null チェック追加","delta_from_original":"","merged_directive_for_next":"original_goal の具体性 (ユーザーA・X・Y) を全て保ったまま手順を立てよ","drift_signal":"initial"}
{"iteration":1,"original_goal":"ユーザーAが特定ファイルXのバグYを修正したコミットを得る","current_goal_snapshot":"汎用的な null 安全パターンの導入","delta_from_original":"X→汎用化 / Y→null安全パターン全般。具体性が薄れ集約化ドリフトが発生","merged_directive_for_next":"file X 限定・バグ Y のみを対象に絞り、汎用化提案は別 issue へ分離せよ","drift_signal":"widening"}
```

### iteration=0 (初期化規定)

1 周目は前周回が存在しないため特例:
- `original_goal`: `eval-log/<skill>-goal-spec.json` の `goal` をそのまま転記する。最初に確定した到達状態を `goal` に保存し、AI が推定した場合は同ファイルの `constraints` に「inferred」を記録する。
- `current_goal_snapshot`: Step 2 で立てた初回手順の意図を 1 文化。
- `delta_from_original`: 空文字 (比較対象が無いため)。
- `merged_directive_for_next`: 「`original_goal` の具体性を全て保ったまま手順を立てよ」固定文。
- `drift_signal`: `initial` 固定 (前周回比較不能を明示)。
- `original_goal_hash`: SHA-256(`original_goal`) を `progress.json` トップに 1 度だけ書き、以降全周回で照合。改竄検知時は `open_issues` に `anchor_mutation` を記録して停止。

### 配線契約

入力は harness-creator の `skills/run-build-skill/schemas/goal-spec.schema.json` に従う。初回に次の形で `eval-log/<skill>-goal-spec.json` を保存する。

```json
{
  "purpose": "現場の指摘を改善の判断に使えるようにする。",
  "background": "利用者からスキルの挙動について指摘を受け取った。",
  "goal": "利用者の指摘と確認できた根拠が、改善依頼として記録されている。",
  "checklist": [
    {"id": "C1", "criterion": "改善依頼の登録 ID が発行されている。", "done": false}
  ]
}
```

- 各周回末に `eval-log/<skill>-intermediate.jsonl` へ 1 行追記（append-only ログ）。schema は harness-creator の `skills/run-build-skill/schemas/goal-seek-loop.schema.json` の `intermediate_artifacts[]`。
- 次周回 Step 2 の手順生成プロンプトは、直前の `merged_directive_for_next` と `original_goal` を**必須入力**として読み込む。読まずに新手順を立てるのは違反。
- `delta_from_original` が 2 周連続で縮まらない、または `original_goal` から逸れる方向に拡大した場合、Step 5（反復/差し戻し）でアプローチを切り替える。

### 集約化ドリフトの典型
- 「具体名 X を扱う」が「汎用パターン Y を扱う」へ抽象化されて初期意図が消える。
- ユーザー固有の制約・例外がループ内で「一般化されて」削ぎ落とされる。
- チェックリスト項目が無意識に緩和される（達成しやすい言葉に書き換わる）。

中間成果物がアンカーになる限り、上記の集約化は周回ごとに `delta_from_original` として可視化され、`merged_directive_for_next` で押し戻される。

## 達成判定 (GOAL VERIFICATION)

`drift_signal` (軌道監視) とは別軸の**達成判定**。収束停止 (全 `[x]` 宣言・ループ終了) の前に、fresh agent 1 体 — 改善履歴・score を共有しない別個体 (score 急変の独立判定 agent とも別個体) — が `original_goal` (正本 `eval-log/<skill>-goal-spec.json` の `goal`) に対し **PASS | FAIL + blocker 列挙のみ**を返す。点数出力は禁止 (score が proxy 化し Goodhart 罠へ戻るため)。

- blocker が 1 件でも残存すれば FAIL。score gate 通過でも FAIL なら **PASS 詐欺疑い**として blocker を次周回の対象に積む。
- goal アンカーの正本は `eval-log/<skill>-goal-spec.json` の `goal`。別系の goal 宣言 (`--goal` 等) は、この正本の読取または初期化に使う。

## チェックリストの良し悪し

- **良い**: 「`eval-log/result.json` が schema 検証を通過する」「テストが全て green」「成果物が後続 skill の入力契約を満たす」— 観測可能・二値判定。
- **悪い**: 「丁寧に実装する」「品質を高める」— 判定不能。手順を埋め込んだだけの項目（「Edit で X を書く」）も不可（それは Step 2 で都度生成する手順）。

## ハンドオフ（成果物の受け渡し）

ゴール達成後、成果物を後続 Capability へ渡す。

- **汎用ハンドオフ**: 受け渡し先の入力契約の schema に従い、`eval-log/handoff-<skill>.json` へ成果物パスと達成チェックリストを出力する。
- **主要連携の明示**: 受け渡し先が確定している場合は `## ハンドオフ` 節に `次工程: <skill 名>` と入力契約を明記する。

## ref-* は対象外

`ref-*`（知識参照・read-only）は実行しないため、ゴールシーク対象外。`## 手順` は「参照用。手順なし。」のままとする。

## 評価系 (assign-*-evaluator) の扱い

evaluator は一度の採点で完結する read-only 工程。ループは回さないが、**採点の網羅性をチェックリスト**で担保する（全 rubric 項目を評価したか / findings にエビデンスがあるか / score が算出済みか）。

> **P8 整合**: 評価器（`assign-*`）は read-only 単発で**ループしない**。評価→改善の**ループ**は `feedback_contract` / content-review が回す（評価器自身ではない）。内/外ループの説明は [harness-creator 正本のループ分類](https://github.com/daishiman/harness-dev/blob/main/plugins/harness-creator/skills/run-build-skill/references/content-review-protocol.md#ループ分類) を参照。

有界反復の根拠は harness-creator の `skills/run-build-skill/references/convergence-policy.json` の `loop_bounds`。配布先では各実行の設定を読む。本ファイルの goal-seek `max_loops` 既定 5 は `loop_bounds.goal_seek_inner`（手順反復＝AI が文脈から手順を都度導出する内ループの上限）であり、content-review の inner 評価→改善 **再評価** 上限 3（`inner_loop.max_iterations`）とは**別ループ**（同名 'inner' の 3 と 5 を混同しない）。ここでは参照のみ（重複宣言しない）。

内ループ × 正フィードバック（従来の空白セル）= 小機能単位で見つけた良手順パターンは、生成スキルの `knowledge/`（Loop A, [[ref-knowledge-loop]]）へ蓄積・横展開する。

## engine 変種 (task-graph): 依存順駆動 + self-reflect

`goal_seek.engine: task-graph` を brief で明示したときだけ使う engine 変種。checklist の `depends_on`（additive・`goal-seek-loop.schema.json`）を依存充足順に消費し、実行中に発見した新規タスクを self-reflect で checklist 末尾へ追記する。無指定の生成物へは同梱しない。

### 単一truth設計（別状態ファイルを新設しない・H3）
task-graph 変種は **別状態ファイル（task-graph.json 相当）を一切新設せず**、既存の `eval-log/<skill>-progress.json` の checklist と `intermediate.jsonl` のみを唯一の真実源とする。

- **ready 集合の算出**: 各周回冒頭で `scripts/extract-ready-set-from-checklist.py <progress.json>` が `depends_on` 全充足かつ `status==pending` の item を id 昇順（`^C[0-9]+$` は数値昇順）で `{"ready":[...]}` として返す。base ループ Step1「未達 `[ ]` を任意特定」を **task-graph 変種に限り**「ready 集合の**最小 id item のみ**を拘束的に選択・実行」へ上書き置換する（`inline` は従来どおり任意選択）。これにより依存順序保証が「助言」でなく「拘束」になる。
- **self-reflect 追記**: 発見した新規タスクは `scripts/build-self-reflection-entry.py <progress.json> --id <新id> --text <達成条件> --depends-on <...>` で checklist 末尾へ追記する。追記 item は done-judge が毎回スキャンする**同じ checklist 配列**の一部になるため「発見したが完了判定に反映されない」非統合が構造的に発生しない。追記は既存 item を一切書き換えず（新規シンク）、id 重複・未知 depends_on・追記後サイクルを fail-closed 検査する。
- **consumption verifier**: 各周回末に `intermediate.jsonl` へ `ready_set`（算出時点の ready）と `selected_item`（実際に選択した id）を additive 追記し、ループ完了時に「毎周回 `selected_item` が `ready_set` の最小 id と一致＝依存順消費」と「self-reflect 追記 item が `status==done` まで全体 done 判定を gate」を機械検査する（この資料の中間成果物アンカー検査と同型）。
- **done 記述＝発火条件**: item 完了は progress.json の該当 item への `status: done` 記述で確定し、その記述自体が次周回 ready 再計算の入力＝次 item の発火条件になる（完了記述→ready 再計算→次 item 発火の連鎖）。
- **max_loops の bound 連動**: 1 周回 1 item 消費×消費完全性の拘束下では done 化 item 数 ≤ max_loops。よって `goal_seek.max_loops` は checklist item 数＋self-reflect 追記余裕以上（目安: item 数×1.5）に設定する。不足は completed を構造的に不能にするため、consumption verifier が bound 不足を早期診断し、max_loops 到達時は handed_off で上位が bound を引き上げて再入する。

### write_scope 並列衝突機構は不要（H1）
本 engine 変種は生成ハーネス内の**単一 self-writer プロセスが逐次一つずつ** checklist を処理するため、同時に複数 writer が同一資源を奪い合う状況が構造的に発生しない。ゆえに `extract-ready-set-from-checklist.py` は write_scope フィールド・tie-break・conflicts 機構を**持たない**。

### 既存 compute-ready-set.py の正しい再framing（H2・バグではない）
`plugins/plugin-dev-planner/skills/run-plugin-dev-plan/scripts/compute-ready-set.py` の write_scope tie-break（同一 write_scope の ready 候補を id 昇順で 1 件のみ許可し残りを deferred/conflicts へ回す・docstring L16-27、実装 L90-109）は「全除外バグ」ではなく、**複数 candidate が同時に ready になり得る並列/多ノード dispatch モデルを前提とした意図的な fail-closed 回避設計**である。build-pipeline task-graph（producer/consumer 分離・並列 dispatch）ではこの tie-break が正しく機能する。本 engine:task-graph 変種は逐次単一 self-writer ゆえこの前提が構造的に成立せず、同型 tie-break を**複製しない**（H1 と同根）。両者は別概念であり本変種は build-pipeline task-graph を一切改変しない。

### cross-surface dependency graph knowledge（H6）
実行順序の状態源（checklist）とは別レイヤの派生 knowledge として、`scripts/extract-capability-dependency-graph.py` が生成 harness の skill/command/agent/hook/script surface 間依存を抽出（nodes/edges/gaps・未知参照/循環/空 graph は fail-closed）し、`scripts/build-capability-graph-knowledge-entry.py` が Loop A（生成 harness）/Loop B（harness-creator）へ `source_ref` 付き entry を append/merge 記録する。各 surface は着手前にこの knowledge を consult し、依存先が未完成/dangling の surface を先に着手しない。この graph は「どの surface がどの前提知識・成果物に依存するか」の派生情報であり、別 `task-graph.json` 状態を新設しないため単一truth原則と矛盾しない。
