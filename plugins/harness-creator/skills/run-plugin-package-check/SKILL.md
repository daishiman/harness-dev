---
name: run-plugin-package-check
description: plugin package を出荷前に検査したいとき、PKG-001〜015 gate を一括実行したいときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "<plugin-name> [--phase 0|1|2|all] [--pkg PKG-NNN,...] [--dry-run]"
arguments: [plugin, phase, pkg, dry-run]
allowed-tools:
  - Read
  - Write
  - Glob
  - Grep
  - Bash(python3 *)
  - Bash(bash *)
  - Bash(claude plugin validate *)
  - Skill
model: sonnet
kind: run
combinators: [with-goal-seek, with-feedback-contract]
prefix: run
effect: local-artifact
goal_seek:
  activation_state: semantic_evaluator_started
  max_loops: 5
  engine: inline
  fork: inline
owner: team-platform
since: 2026-05-23
version: 0.1.0
source: installers/doc/ClaudeCodeスキルの設計書/36-plugin-package-harness-contract.md
source-tier: internal
last-audited: 2026-05-23
audit-trigger: quarterly
pair: assign-plugin-package-evaluator
manifest: workflow-manifest.json
responsibility_refs:
  - prompts/R1-orchestrate.md
  - prompts/R2-gate-decide.md
reference_refs:
  - ref-pkg-contract
schema_refs:
  - schemas/run-report.schema.json
  - ../ref-pkg-contract/schemas/package-contract.schema.json
script_refs:
  - ../../scripts/plugin_resources.py
  - ../../scripts/extract-plugin-root.py
  - scripts/run-plugin-validate-strict.sh
  - scripts/smoke-plugin-install.sh
  - scripts/smoke-plugin-uninstall.sh
  - scripts/smoke-plugin-upgrade.sh
  - scripts/sandbox-plugin-lifecycle.py
  - scripts/validate-plugin-permissions.py
  - scripts/lint-pkg-009.py
  - scripts/run-pkg-015.py
  - scripts/aggregate-pkg-findings.py
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: phase に対応する PKG gate を全件評価し pass か not_applicable で確定させ fail が1件でもあれば exit 1 で停止する
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: pkg-summary を 27章 §3.1 規約パスへ append-only 保存し run-report スキーマを通過させ verdict.fail>0 のとき pkg_check_failed を1 run 1行だけ emit する
      verify_by: lint
    - id: OUT1
      loop_scope: outer
      text: PKG 定義は ref-pkg-contract に従い、集約には機械検査と独立した評価者の判定を反映する。
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。


# run-plugin-package-check

## Purpose & Output Contract

36章 Plugin Package Harness Contract の PKG-001〜015 gate を **plugin 単位で一括実行する orchestrator**（PKG-016/017 は `ref-pkg-contract` の予約 ID で、判定の対象外）。公開や配布の対象になったパッケージに当て、公開の前提を確かめる。

**入力**:
```yaml
plugin: "harness-creator"                       # 必須
phase: 0                                       # {0, 1, 2, all}。既定 0。⚠️出荷前検査は必ず --phase all を明示。省略時(=0)は PKG-001〜009 のみ走り 010〜015 が黙って未検査=subset PASS が緑に見える false green。0/1/2 は反復途中の部分検査用
pkg: null                                      # 個別 PKG ID 指定（例: "PKG-010,PKG-013a"）。null なら phase 全件
dry_run: false                                 # true なら scripts を呼ばず計画のみ表示
output_dir: "eval-log/<plugin>/"               # 既定値、27章 §3.1 規約
```

**出力**:
- `eval-log/<plugin>/pkg-<id>/<YYYY-MM-DD>-<run>.json`（各 PKG ID の個別ログ、27章 §3.1）
- `eval-log/<plugin>/pkg-summary/<YYYY-MM-DD>-<run>.json`（`schemas/run-report.schema.json` 準拠）
- stdout に verdict サマリ markdown
- 35章 `pkg_check_failed` failure_mode への observable 配線（fail 時のみ）

**完了条件**:
- Phase 0 = PKG-001〜009 全 pass / not_applicable
- Phase 1 = + PKG-010 pass
- Phase 2 = + PKG-011〜015 pass
- 1 件でも `fail` なら exit 1。公開に必要な検査が失敗した場合は公開を止める
- `skip`（claude CLI が無い環境の PKG-001 だけ）は fail に数えず exit 1 にしないが、pass にも数えない。phase の判定は PASS にしてよいが、PKG-001 は未検証の gate として R2 判定の `exemptions[]` に理由を出し、報告にも書く

## Key Rules

1. **PKG ID 定義は ref-pkg-contract 経由**: 本 skill で再定義しない
2. PKG-002〜008 / PKG-014 は `../assign-plugin-package-evaluator/scripts/validate-plugin-package.py` で実行する
3. **PKG-001/009/010〜013/015 は本 skill が直接実装**: 各 scripts を sub-process で実行
4. **`package_mode: skill-only` plugin に対する適用範囲**: PKG-002/004 のみ実行、それ以外は `not_applicable`
5. **eval-log パス独自定義禁止**: 27章 §3.1 の配置を使用
6. **35章 observable 配線**: `verdict.fail > 0` のとき `pkg_check_failed` を `.claude/logs/` に 1 行 append（schema は 35章 §observables）
7. **`dry_run=true` でも計画 JSON は出力**: 副作用なし、stdout に実行予定 PKG ID 列挙
8. **PKG-013 は単独実行不可**: 013a/b/c/d 4 件に展開

## ゴールシーク実行

固定手順は書かず、ゴール+チェックリストへ向け都度手順を生成・反復する。正本: `../run-skill-feedback/references/goal-seek-paradigm.md`。

### ゴール (Goal)

対象 plugin の指定 phase に属する全 PKG gate が `pass` / `not_applicable` で確定し（PKG-001 の `skip` は完了条件のとおり未検証として明記する）、`schemas/run-report.schema.json` 準拠の pkg-summary JSON と verdict markdown が `eval-log/<plugin>/` 配下に保存された状態になっている。

### 目的・背景 (Why)

25章 §runbook Step 5（契約適合）として出荷前に PKG-001〜015 を機械検査し、規範採点や elegance lint と直交した「契約準拠」を保証するため。fail を残したまま下流パイプラインへ流すと不整合 package が出荷される。

### 完了チェックリスト (Checklist)

- [ ] phase に対応する PKG gate を全件評価した（Phase0=001〜009 / Phase1=+010 / Phase2=+011〜015）
- [ ] PKG-002〜008・014 の機械検査の記録と、対象となる PKG-003・006・008 の最終判定または未検査の理由が同じ run の集約に入っている
- [ ] PKG-013 を 013a〜d の 4 件へ展開して集約した
- [ ] 各 PKG ログを `eval-log/<plugin>/pkg-<id>/<date>-<run>.json`（27章 §3.1）へ append-only 保存した
- [ ] pkg-summary JSON が `schemas/run-report.schema.json` を通過する
- [ ] `verdict.fail > 0` のとき `pkg_check_failed` を `.claude/logs/` に 1 行だけ emit した
- [ ] fail が 1 件でもあれば exit 1、fail が無ければ exit 0（未検査の理由は報告に記す。公開可否は R2 で判定する）

### ゴールシークループ

開始時刻と長い検査の経過時間は stdout の報告に記す。周回上限または呼出元の上限に達したら、未達の検査名と停止理由も同じ報告に記す。[実行時の資源](../../references/harness-calibration-canon.md#実行時の資源) に沿って実行する。

正本 6 ステップ（現状評価→手順生成→実行→検証→Anchor Step→反復、既定 5 周）に従う。未達チェック項目を埋める最短手順をその場で生成する。下記「局面カタログ」は順序固定ではなく、その周回で未達な gate に応じて都度選ぶ。

## 局面カタログ（順序は都度判断）

```
[input-validation] 入力検証 + package_mode 読込
   │
   ▼
[pkg-001] PKG-001 公式 CLI strict validate
   │     scripts/run-plugin-validate-strict.sh
   ▼
[pkg-002-008] PKG-002〜008 静的検査
   │     workflow-manifest.json の pkg-002-008 にある Python コマンド
   │     → eval-log/<name>/pkg-batch/<date>-<run>.json（PKG ID ごとの pkg_checks を 1 ファイルに束ねる）
   ▼
[pkg-009] PKG-009 外部参照ゼロ
   │     scripts/lint-pkg-009.py --skills-dir plugins/<name>/skills --fail-on-external
   │     → eval-log/<name>/pkg-009/<date>-<run>.json（pkg_id・status を持つ PKG-009 result JSON）
   ▼ (phase >= 1)
[pkg-010] PKG-010 install smoke
   │     scripts/smoke-plugin-install.sh
   ▼ (phase >= 2)
[pkg-011 / pkg-012] PKG-011〜012 smoke
   │     smoke-plugin-uninstall.sh / smoke-plugin-upgrade.sh
   ▼
[pkg-013] PKG-013a〜d permission scope
   │     scripts/validate-plugin-permissions.py --plugin <name> --check 013a,013b,013c,013d
   ▼
[pkg-014] PKG-014 runtime contract
   │     workflow-manifest.json の pkg-014 にある Python コマンド
   ▼
[pkg-015] PKG-015 rubric 違反率
   │     scripts/run-pkg-015.py --plugin <name> --log-dir eval-log/<name> --out eval-log/<name>/pkg-015/<date>-<run>.json
   │     (履歴 bootstrap 中は明示 not_applicable、違反率が閾値を超えた breach 時は fail、それ以外は pass へ正規化)
   ▼
[完了検査] 対象となる PKG-003・006・008 の意味判定を評価者へまとめて渡す
   ▼
[aggregate] findings 集約 + observable 配線
   │     scripts/aggregate-pkg-findings.py --plugin <name> --run <date>-<run> --phase <phase> [--pkg <PKG ID,...>]
   │       --out eval-log/<name>/pkg-summary/<date>-<run>.json
   │     (この run の pkg-batch/ と pkg-<id>/ のログだけを PKG ID ごとに束ねる。別の run のログは新しくても読まない。
   │      phase の required_pkg のうちこの run のログが無い ID と、status を読めないログは fail と数える)
   ▼
[report] run-report.json 生成 + verdict markdown 出力
```

局面のラベルは `workflow-manifest.json` の `phases[].id`（完了検査と `[report]` はオーケストレーターが扱う）。各局面がどの phase で走るかは同じ entry の `phase_gate` を参照。

## 評価者による完了検査

機械検査が揃ったら、対象となる PKG-003・006・008 を [assign-plugin-package-evaluator](../assign-plugin-package-evaluator/SKILL.md) にまとめて渡し、独立した読み取り専用の文脈で最後に 1 回、契約への適合を確かめる。製品別の起動は [正本の「完了検査」行](../../references/harness-calibration-canon.md#製品別の設定と配置) に従う。

意味判定が必要な ID の script の pass は、その ID の最終 pass として扱わない。機械検査で pass した ID について、評価結果を同じ run の各 `pkg-<id>/` のログに記す。判定が得られない ID は「未検査」として `status: skip` と理由を記録し、公開判定では未検査の gate として扱う。機械検査で出た fail は集約に残す。

## Gotchas

1. **PKG-001 の公式 CLI が未配備の環境**: `claude plugin validate` コマンド未インストール時は `status: skip` + `skip_reason="claude CLI not found in PATH"`（`scripts/run-plugin-validate-strict.sh` の出力そのまま） を残し exit 1 にしない（環境依存差を吸収）。skip は通過ではないので、Grok だけの環境では [配布手順](../../references/antigravity-packaging.md) の `grok plugin validate` の結果を PKG-001 の代わりの証跡として添える
2. **PKG-010 install smoke の sandboxing**: local marketplace install は実環境に副作用。`--dry-run` または専用 sandbox dir を必須化（実装スクリプト側で隔離）
3. **PKG-013 sub-check の合算**: 1 件でも fail なら PKG-013 全体を fail として集約。サマリ表記は `PKG-013(a:pass, b:fail, c:pass, d:pass)`
4. **35章 observable 配線の二重発火禁止**: 1 run につき 1 line。複数 PKG fail でも `pkg_check_failed` event は集約して 1 件
5. **`eval-log/<plugin>/` の append-only**: 過去ログを上書き禁止（27章 §10 アンチパターン #6 準用）
6. **兄弟 plugin `skill-governance-lint` が未導入の環境**: PKG-009 (`lint-pkg-009.py`)、PKG-010 (`sandbox-plugin-lifecycle.py`)、PKG-015 (`run-pkg-015.py`) は同梱 resolver で兄弟 plugin を探し、見つからなければ推測 path で lint を呼ばずに止まる。3 つとも停止理由を `status: fail` のログに残すので、skill-governance-lint を install してから再実行する

## Additional Resources

- `prompts/R1-orchestrate.md` — 局面カタログの制御プロンプト（R1）
- `prompts/R2-gate-decide.md` — phase 別完了判定（R2）
- `schemas/run-report.schema.json` — run 全体集約 JSON
- `scripts/run-plugin-validate-strict.sh` — PKG-001 公式 CLI ラッパー
- `scripts/smoke-plugin-install.sh` — PKG-010 install smoke
- `scripts/smoke-plugin-uninstall.sh` — PKG-011
- `scripts/smoke-plugin-upgrade.sh` — PKG-012
- `scripts/sandbox-plugin-lifecycle.py` — PKG-010〜012 を一時 Claude home で実行する決定論 lifecycle harness
- `scripts/validate-plugin-permissions.py` — PKG-013a〜d
- `scripts/lint-pkg-009.py` — skill-governance-lint の外部参照 lint を resolver 経由で起動 (PKG-009)
- `scripts/run-pkg-015.py` — rubric lint の bootstrap/breach を PKG status へ正規化
- `scripts/aggregate-pkg-findings.py` — `[aggregate]` 局面の集約
- 評価者による判定の契約は [評価者による完了検査](#評価者による完了検査) を参照する。
- 参照 skill: `ref-pkg-contract`
- 設計書: 36章（正本）、27章 §3.1/§4.1、34章 Phase 0/1/2、35章 observables、34a §4
