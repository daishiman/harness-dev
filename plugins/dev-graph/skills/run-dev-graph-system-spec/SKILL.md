---
name: run-dev-graph-system-spec
description: system-spec-harness の正規フローで仕様を生成したいとき、確定した仕様・architecture を source lineage 付きで dev-graph に取り込みたいときに使う。
version: 0.1.0
owner: harness maintainers
source: plugin-plans/dev-graph/component-inventory.json#C19
kind: run
effect: local-artifact
prefix: run
hierarchy: L1
user-invocable: true
argument-hint: "[--repo-root PATH] [--resume]"
allowed-tools: [Read, Bash, Skill, Agent, AskUserQuestion]
runtime_root_policy: host-skill-path
script_refs: [scripts/build-evaluation-context.py, scripts/validate-goal-seek-round.py, ../../scripts/_common.py, ../../scripts/extract-plugin-root.py, ../../scripts/resolve-repo-context.py, ../../scripts/validate-graph-schema.py, ../../scripts/validate-source-lineage.py]
schema_refs: [../../schemas/graph-node.schema.json]
reference_refs: [../../references/prompt-common-layers.md, references/lineage-gate.md]
responsibility_refs:
  - prompts/R0-context.md
  - prompts/R1-preflight.md
  - prompts/R2-delegate.md
  - prompts/R3-import.md
responsibilities:
  - id: R0-context
    name: context
    prompt_required: true
    summary: "C24で呼出しrepoのsystem_spec rootを解決し、symlink元や別repoのsystem-specを読まないcontainmentを検証する"
  - id: R1-preflight
    name: preflight
    prompt_required: true
    summary: "system-spec-harness の版が composition の依存範囲にあり、必須の4つの入口を持つことを確認し、不一致/未導入ならfallbackせず診断付きfail-closedにする"
  - id: R2-delegate
    name: delegate
    prompt_required: true
    summary: "run-system-spec-elicit→必要時run-system-spec-doc-fetch→run-system-spec-compile→assign-system-spec-completeness-evaluatorを引用実行する"
  - id: R3-import
    name: import
    prompt_required: true
    summary: "確定system-spec章をC02経由で登録しsource_lineage(origin_kind/plugin/path/version/digest/imported_at)、confirmation=confirmed、evaluator evidenceを保持する"
combinators:
  - with-goal-seek
  - with-feedback-contract
goal_seek:
  activation_state: semantic_evaluator_started
  engine: inline
  fork: subagent
  max_loops: 5
completeness_exempt:
  - "manifest: goal_seek.engine=inline が未達 checklist から実行局面を都度選ぶため、固定 phase の workflow-manifest.json は適用外。停止条件と配線は本文 ## ゴールシーク実行を正本とする。"
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: "system-spec-harnessのcoverage/source citation gateとdev-graph schema gateがすべてexit0になる"
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: "仕様書/architecture要求がsystem-spec-harness成果物をsource lineage付きで引用し、同等ヒアリング/compileロジックがdev-graph内に複製されていないことを受入テストが確認する"
      verify_by: live-trial
artifact_delivery: artifact-delivery-v1
---

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持ち、その `name` が `dev-graph` である祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。
- 本文と prompts が挙げる `../../scripts/<name>` と plugin 直下の script 名は `"$PLUGIN_ROOT/scripts/<name>"`、skill 同梱の `scripts/<name>` は `"$PLUGIN_ROOT/skills/run-dev-graph-system-spec/scripts/<name>"` で起動する。
- R1 の最初に、C24 receipt の caller repo を作業ディレクトリとして `python3 "$PLUGIN_ROOT/scripts/extract-plugin-root.py" system-spec-harness --from "$PLUGIN_ROOT"` を実行する。exit 0 の標準出力を `SYSTEM_SPEC_ROOT` に設定し、非 0 なら診断を示して停止する。ホストが elicit の `SKILL.md` の絶対パスを事前に示す場合は、そこから見て plugin manifest を持つ最も近い祖先と一致することも確認する。
- 版の範囲を書いた composition は `$PLUGIN_ROOT/plugin-composition.yaml` から読む。Antigravity の配布物では、build がこのファイルを plugin の references の下へ source-plugin-composition.yaml の名前で移すので、そちらを読む。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。


# run-dev-graph-system-spec

## Purpose & Output Contract

- 入力: C24 で caller repo 内に固定した `<repo-root>/system-spec` (system-spec-harness の compile が既定で書く場所)、system-spec-harness manifest/entry points、任意の resume state。
- 出力: confirmed specification/architecture node、C02 import report、version/digest/imported_at を含む source lineage。
- 完了条件: system-spec-harness の required 4 entry points、coverage/source-citation/evaluator gate が PASS し、dev-graph 内の同等生成ロジック複製が0である。
- 選択前の最小成果物: caller root・入力のpath/digest・依存版/4 entry points・lineageの検査結果を示す実際のpreflight report。R0/R1 で取込元を確認でき、lineage gate が通過するか再取込候補を特定できたときに提示し、深さを記録する。確定nodeは評価後の最終成果物であり、この時点では作らない。

仕様生成ロジックを dev-graph に複製することは禁止する (正本は system-spec-harness)。本 skill は system-spec-harness を起動し、確定成果物の検証と C02 取込だけを担う。

1. C24 で caller repo の仕様ディレクトリ (receipt の `content_roots.system_spec`) を解決し、plugin source/別 repo の content を拒否する。C24 は content root の途中の symlink も拒む。`<repo-root>/system-spec` が project の中の別の dir を指す symlink のとき、system-spec-harness の compile と C05 はその先の実パスで通るが、C24 は `content root path must not traverse a symlink: content_roots.system_spec=<repo-root>/system-spec` で止まる。取り込むには `<repo-root>/system-spec` を symlink でない dir にしてから compile する。利用者が `--repo-root PATH` を指定したら C24 に同じ引数を渡す。`--resume` は取込済みノードを前提に lineage を照合し、対象がない場合は preflight の結果を返す。
2. R1 で Runtime root contract に従って `SYSTEM_SPEC_ROOT` を解決し、[R1 の受入条件](prompts/R1-preflight.md#受入条件)で依存の版と 4 つの入口を検査する。開始時の receipt を `scripts/build-evaluation-context.py --context-receipt "$CONTEXT_RECEIPT" --preflight` に渡し、C24 の `content_roots.system_spec` が `<repo-root>/system-spec` (委譲先の compile が既定で書く場所) と一致することを、elicit より前に確かめる。一致しなければ `the delegated system-spec workflows require <repo-root>/system-spec` で止まる。そのため、`.dev-graph/config.json` で `content_roots.system_spec` を別の場所にした repo は扱えず、`/spec-compile --out-dir` で別の場所に書いた docset も取り込まない (取り込むのは `<repo-root>/system-spec` だけ)。R2 へは PASS の結果、検証済みの root、`source-info` が返す `source_version` と `entry_points` を渡す。
3. Skill 呼出しで elicit → 必要時 doc-fetch → compile → completeness evaluator を順に委譲する。開始時の C24 receipt を JSON ファイルで保存して R2 へ渡す。委譲先の Bash は呼出しごとに receipt の `repo_root` を `CLAUDE_PROJECT_DIR` に export し、その固定 root へ移ってから書込む。evaluator には `scripts/build-evaluation-context.py` が receipt を再検証して出力した絶対パスの args を渡す。Skill の読込や fork で cwd が変わっても評価対象を変えない (R2)。
4. confirmed 章と evaluator PASS だけを C02 に渡し、`source_lineage`、confirmation evidence、readiness を specification/architecture node に保存する。取込の `source_version` に R1 が取得した版を指定する。

出力は import report (`<repo-root>/system-spec/index.md`, imported node ids, lineage, confirmation_status, readiness)。feature は `architecture_refs` で参照し、内容を複製しない。1 feature→13 task は system-dev-planner の責務であり本 skill は扱わない。

## Resume と lineage gate

R0 で全取込元を照合し、R1 と R3 では [lineage gate](references/lineage-gate.md) に R1 が取得した現行版も渡す。digest または生成元の版が変わった章は preflight で提示し、利用者が再取込を選んだら新しい評価を経て同じノード ID を C02 で更新する。最終的な PASS は全取込元の照合後に確定する。

## ゴールシーク実行

### ゴール (Goal)

仕様書・アーキテクチャをsystem-spec-harnessの正規フローで構築し、出典・確定状態・上位目的traceを保ったままdev-graphのspecification/architectureノードへ取り込んだ状態になっている

### 目的・背景 (Why)

system-spec-harnessが既に持つヒアリング、カテゴリ×platform matrix、公式出典、確定章保護、独立完成度評価を複製せず引用し、dev-graphはグラフ登録とlineage維持だけを担うため。本skillが取り込むarchitecture/specificationノードはfeature.architecture_refsから参照されfeatureのアーキテクチャ文脈を成す (複製せずlineage参照のみ・MM-12)

### 完了チェックリスト

- [ ] system_spec content root が caller repo 内で repository_id/common-dir と一致する
- [ ] system-spec-harness が composition の version の範囲と required 4 entry points を満たす
- [ ] elicit/条件付き doc-fetch/compile/evaluator が system-spec-harness Skill 経由だけで実行される
- [ ] coverage/source-citation/evaluator gate が全て PASS である
- [ ] C02 登録 node の source_lineage/confirmation/evaluator evidence/readiness が欠落0である
- [ ] dev-graph 内に同等 elicitation/compile logic の複製が0件である

### ゴールシークループ

frontmatter の `goal_seek.engine: inline` / `fork: subagent` / `max_loops: 5` を実行契約とする。固定手順は使わず、未達 checklist と担当 `prompts/*.md` からその周回の操作を都度生成する。各周回で inner criterion を検証し、完了後は outer criterion の live trial/content review を最大 `feedback_contract.max_iterations=3` 周で評価する。

### ゴールシーク配線

- 開始時に C24 `resolve-repo-context.py --mode write` の JSON receipt を得て、`repo_root` が `content_roots.repository` の realpath と一致する場合だけ `DEV_GRAPH_ROOT=<receipt.repo_root>` に固定する。cwd から再解決しない。shell 変数は Bash の呼出しをまたいで残らないので、後の呼出しでは、開始時の receipt の `repo_root` の値をそのまま書いて代入する (`pwd` や C24 の再実行から作らない)。
- 実行ごとに `$DEV_GRAPH_ROOT/eval-log/run-dev-graph-system-spec/` 直下に一意のディレクトリを作り、絶対パスを `C19_RUN_DIR` に固定する。再開時は対象の実行ディレクトリを再利用する。元のゴールを `$C19_RUN_DIR/goal-spec.json` へ、各 checklist の status/evidence を `$C19_RUN_DIR/progress.json` へ記録する。
- 親が正規Skillの呼出しとwriter操作を調整し、責務ごとのchecklistを閉じる前に `prompts/<R-id>.md` を全文渡した独立 `Agent` でreceipt・実成果・受入条件を検証する。R0/R1/R2/R3それぞれの検証結果を必要とし、親の自己申告だけで閉じない。Agentが本処理を担当する場合も同じ正規経路と境界を守る。ユーザー判断が必要な境界だけ `AskUserQuestion` を使う。
- 上記3つの C19 集約ログは親 context が単独で更新する。責務 Agent には固定 C24 receipt・元の goal/hash・直前の次指示・担当 prompt を渡し、artifact/receipt と checklist の結果を返させる。Agent 自身の周回記録は `$C19_RUN_DIR/<R-id>/` に分け、集約 intermediate に別形状の行を混ぜない。親は各結果を6必須キーの周回記録へ統合して検証する。
- 各周回末に `$C19_RUN_DIR/intermediate.jsonl` へ `original_goal`、`original_goal_hash`、`current_goal_snapshot`、`delta_from_original`、`merged_directive_for_next`、`drift_signal` を append-only で記録する。次周回は直前の `merged_directive_for_next` を必須入力にする。
- 周回は親が未達checklistに対する操作と検証をまとめた区間で、責務名やSkill呼出しが変わるたびに増やすものではない。次周回の新規操作を開始する前に直前の `merged_directive_for_next` を入力する。同一周回内の既に開始した操作とread-only検証は並行できる。
- progress.json の `checklist` には、完了チェックリストの各項目を順に `{item, status, evidence}` で書く。`item` はチェックリストと同じ文言とする。`not_achieved` の `evidence` には残る作業を文字列で書き、`achieved` には下表の実走記録を渡す。`feedback_criteria` は `{id, status}` の配列で、IN1 と OUT1 を1回ずつ書く。IN1 は `PASS` または `not_achieved` とする。OUT1 はこの実行の後に live trial が判定するため `external_pending` とする。
- 5周到達時に未達が残れば完了扱いせず、progress と blocker を親へ handoff する。全 checklist が `achieved` で、IN1 が PASS のときだけ完了する。

| 完了条件の順 | `evidence` | 照合する記録 |
|---|---|---|
| 1 | `{kind: "context", sha256}` | 開始時の C24 receipt の SHA-256。 |
| 2 | `{kind: "source", source_version, entry_points}` | R1 が `source-info` から受け取った二項目。 |
| 3 | `{kind: "delegation", path, sha256}` | 呼出し順の `calls[]` を持つ JSON。`calls[]` の各行は `{skill, path, sha256}` で、呼出しごとの記録は `{skill, status: "completed", invocation_id}` を持つ。ホストの起動記録と完了結果から必要項目を写す。doc-fetch を起動した場合に限りその行を含める。 |
| 4 | `{kind: "gates", round}` | 三つのゲート結果と取込に使った独立評価を検証した周回番号。 |
| 5 | `{kind: "imports", receipt_paths}` | 当該 schema ゲートが受け取った C02 の `import_receipts`。 |
| 6 | `{kind: "implementation-audit", path, sha256}` | 検査者が申告した `{reviewer, scope: "dev-graph/elicitation-and-compile", duplicate_count}` を持つ JSON。 |

上表の `path` は `C19_RUN_DIR` からの相対パス、`sha256` はそのファイルのバイト列に対する値とする。呼出しの ID を取れないときや独立検証が未実施のときは、その条件を未達として残す。呼出しと実装レビューについて、`check-records` の `assurance: record_consistency_only` は自己申告の JSON と `progress.json` の整合を表す。実際の呼出しとレビューの独立性を確かめるには OUT1 の別実行が必要であり、OUT1 が外部実行待ちでも記録検査は完了できる。

### ゴールシーク検証

各周回で開始時の C24 receipt の絶対パスを `CONTEXT_RECEIPT`、次に追記する intermediate の周回番号を `ROUND` に設定し、R1 で確定した `SYSTEM_SPEC_ROOT` を使う。

1. `python3 -B "$PLUGIN_ROOT/skills/run-dev-graph-system-spec/scripts/validate-goal-seek-round.py" run-gates --context-receipt "$CONTEXT_RECEIPT" --system-spec-root "$SYSTEM_SPEC_ROOT" --round "$ROUND"` で coverage・citation・schema を実行する。終了コードが非 0 のゲートがあっても残りを実行する。R3 で取込後は C02 が保存した取込 receipt の絶対パスを `--import-receipt` に渡す。複数の receipt はこの引数を繰り返す。receipt に含まれる全ノードの本文の準備状態と、グラフ全体の構造を確認する。
2. `run-gates` が exit 1 を返した場合も、標準出力の JSON 配列をそのまま progress.json の `gate_runs` へ追記する。各行の `source_version` は実行時点の生成元の版を表す。取込後の schema 行には、実際に渡した取込 receipt のパス `import_receipts` と検査対象の `ready_node_ids` が入る。その周回の 3 ゲートがすべて exit 0 のときだけ IN1 を PASS にする。未実施・非 0・実施待ちは `not_achieved` とし、残るゲートと次の操作を記録する。R3 の結果は実行した周回にだけ反映する。
3. 記録後に `python3 -B "$PLUGIN_ROOT/skills/run-dev-graph-system-spec/scripts/validate-goal-seek-round.py" check-records --context-receipt "$CONTEXT_RECEIPT" --system-spec-root "$SYSTEM_SPEC_ROOT" --run-dir "$C19_RUN_DIR"` を実行する。検査器は `required_keys` と `hashlib.sha256` で元ゴールの記録を照合し、チェックリスト、評価条件、当該周回のゲート結果を確認する。全項目を達成として閉じる場合は、schema 行と C02 の取込 receipt が検査対象ノードについて一致することを確認し、現行入力で3ゲートを再実行する。C02 は現在のノード状態、全章の lineage と運用中の章の生成元の版、対象ノードの評価 report と評価時の入力 digest を検査する。

## Criteria acceptance

- `criteria:IN1`: system-spec-harnessのcoverage/source citation gateとdev-graph schema gateが全てexit0である。
- `criteria:OUT1`: 確定成果物をsource lineage付きで引用し、同等のelicitation/compileロジックは複製0件、登録はC02経由だけにする。

## Gotchas

- system-spec-harness 不在や version/entry-point 不一致時に、簡易 fallback を dev-graph 内へ実装しない。
- plugin source 側や別 repo の仕様ディレクトリを読まず、C24 receipt の caller repo だけを content authority にする。
- evaluator PASS と confirmed の両方が揃わない章を C02 へ登録しない。evaluator の report が PASS になる前に、取込の入力を書いたり C02 の Skill を起動したりもしない (R3)。
- evaluator の起動前に、[R2 の出力契約](prompts/R2-delegate.md#出力契約)に従って `"$PLUGIN_ROOT/skills/run-dev-graph-system-spec/scripts/build-evaluation-context.py"` で評価先を検証する。exit 0 の JSON の `skill_args` をそのまま Skill に渡す。
- evaluator の `--spec-dir`・`--output` と report の `spec_dir` は、helper が得た絶対パスに揃える。これは当該実走の評価先を固定するローカル証跡であり、移動して再利用しない。C02 の `evidence_ref` と source lineage は repo 相対のまま保つ。report の評価先が取込元と違えば手で書き換えず、R2 の検証を通した新しい評価を1回だけ行う。それでも違えば FAIL。dry-run にも確定と同じ payload (`confirmation_evidence` を含む) を渡す (R2・R3)。
- 委譲先の SKILL.md と責務 prompt は、出力を作る前に全文を読む。一部の Layer だけを読んで委譲先の出力を作らない (R2)。
- feature に仕様本文を複製せず、`architecture_refs` と source lineage で参照する。
