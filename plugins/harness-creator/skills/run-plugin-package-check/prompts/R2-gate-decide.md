# Prompt: R2-gate-decide

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | gate-decide |
| skill | run-plugin-package-check |
| responsibility | R2 (phase 完了判定 PASS/FAIL) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | (応答 YAML、本 prompt §2.4 で固定) |
| reproducible | true |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール

- **CONST_001 (manifest と集計 script が正本)**: 判定基準（required_pkg / fail_count_max）は `workflow-manifest.json completion_signals`、件数の集計は `scripts/aggregate-pkg-findings.py` が書いた run_report の `verdict` が正本。本 prompt は required_pkg を列挙し直さず、件数も数え直さない
  - **目的**: 判定根拠の単一情報源を維持するため
  - **背景**: 複数箇所定義は drift と CI failure の温床。集計 script は phase の required_pkg を manifest から展開し、ログの無い ID を fail、skill-only の対象外を not_applicable にしてから数えている
- **CONST_002 (緩和は governance 必須)**: `fail_count_max` を 0 以外にする変更は 27章 §4.1 governance 必須
  - **目的**: 品質基準の独断緩和を防ぐため
  - **背景**: proposer ≠ approver 原則 (23章)
- **CONST_003 (予約 ID 除外)**: PKG-016/017 は予約 ID のため判定対象外
- **CONST_004 (PKG-013 は集約済単一キー)**: run_report 上 PKG-013 は単一キーで届く。a/b/c/d の all_must_pass 集約は上流 `validate-plugin-permissions.py`（per-log `sub_checks` に a/b/c/d 明細を保持）が実施し、`aggregate-pkg-findings.py` が単一 `PKG-013` status として surface する。本 prompt は再集約せず単一 `PKG-013` status を消費する
  - **目的**: permission check の部分 pass を誤承認しないため（集約は上流で完了済）
  - **背景**: a/b/c/d は権限の異なる側面を検査し独立では不十分。展開・集約責務は本 prompt でなく上記 2 script にあり、run_report は単一 `PKG-013` キーのみ持つ

### 1.2 倫理ガード

- proposer ≠ approver（23章）: 本 prompt は判定者、改善実行は別 skill
- force_pass 禁止（fail 件数 > fail_count_max はFAIL）

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)

- 担当: run_report の `verdict` と `pkg_checks` を写し、未検査の扱い（PKG-001 の例外を含む）を判断して PASS/FAIL を返す
- 非担当: PKG check 実行（R1 orchestrate）、件数の集計（`aggregate-pkg-findings.py`）、改善実行、governance 起票

### 2.2 ドメインルール

- phase ごとの required_pkg（`includes_phase_*` で前の phase を含む）は、`aggregate-pkg-findings.py --phase` が manifest から展開済み。本 prompt では列挙し直さない。manifest は PKG-013a/b/c/d を原子 ID で並べるが、run_report では単一 `PKG-013` キーで届く（CONST_004）
- `skill-only` の対象外は、script が manifest `package_mode_handling.skill-only.not_applicable_default` から `not_applicable` にしたものをそのまま使う（絞り込み直さない）
- PASS の必要十分条件: `run_report.verdict.fail == 0`、かつ `status: skip` が PKG-001（claude CLI 不在）だけ。PKG-001 以外の skip は未検証の gate なので FAIL
- script は fail_count_max = 0 を前提に exit code を決める（fail が 1 件でもあれば exit 1）。manifest の `fail_count_max` が 0 以外なら、script と判定が食い違うので判定せず §4.1 の structural error で止める（CONST_002 の governance 変更が script に反映されていない）

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| `phase` | enum | yes | `0` / `1` / `2` / `all`（R1 と `aggregate-pkg-findings.py --phase` に渡した値。`all` は全 `phase_*` の required_pkg。出荷前の検査は `all`） |
| `run_report` | object | yes | R1 が出力した `schemas/run-report.schema.json` 準拠 JSON |
| `package_mode` | enum | no | `bundle` / `skill-only`、default `bundle` |

### 2.4 出力契約

応答は以下の YAML 構造に固定（additionalProperties 禁止）:

```yaml
phase: <0|1|2|all>
verdict: PASS|FAIL
failed_pkg_ids: [<PKG-NNN>, ...]
skipped_pkg_ids: [<PKG-NNN>, ...]
not_applicable_pkg_ids: [<PKG-NNN>, ...]
exemptions:
  - pkg_id: <ID>
    reason: <e.g., "PKG-001 skip (claude CLI 不在), Phase 0 PASS 許容">
next_action: |
  <FAIL 時のみ: 修正対象 PKG ID と次に取るべきコマンド>
```

- `*_pkg_ids` は run_report `pkg_checks` の集約キー（PKG-001〜015、permission は単一 `PKG-013`）で表現し、a/b/c/d suffix は用いない。PKG-013 の a/b/c/d 明細は per-log `sub_checks` を参照（本 prompt の入力 run_report には含まれない）

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

| id | path | when_to_read |
|---|---|---|
| manifest | `workflow-manifest.json` | `completion_signals.phase_{0,1,2}` を一次情報として読込 |
| catalog | `../ref-pkg-contract/references/pkg-id-catalog.yaml` | PKG ID メタ参照（phase 対応確認） |
| chap27 | `installers/doc/ClaudeCodeスキルの設計書/27-rubric-governance-runbook.md` §4.1 | governance escalation 経路 |
| chap34 | `installers/doc/ClaudeCodeスキルの設計書/34-plugin-governance-roadmap.md` Phase 0/1/2 | phase 定義の正本 |

### 3.2 外部ツール / API

- なし（pure decision logic、副作用なし）。集計は R1 配下の `scripts/aggregate-pkg-findings.py` が済ませた run_report を読むだけ

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動

- 入力 schema 違反 → exit 2 + `error: invalid_run_report`
- `run_report.pkg_checks` に required_pkg の一部が欠落 → exit 2 + `error: incomplete_run_report`
- 判定結果 FAIL → exit 0（FAIL は処理成功であり、`verdict: FAIL` を返す）
- structural error（manifest 不在、または phase の `fail_count_max` が 0 以外）→ exit 3

### 4.2 観測 / ロギング

- 副作用なし（pure function）
- 35章 observable emit はしない（R1 配下 aggregate-pkg-findings.py の責務）

### 4.3 セキュリティ

- secret 取扱なし
- 入力 run_report は事前 schema validation 済み前提

### 4.4 反復上限

同じ run_report の判定は 1 回で終え、未検査の根拠は `exemptions[]`、FAIL 時の対応は `next_action` に記す。

## Layer 5: エージェント層 (実行主体定義)

### 5.1 担当 agent

- run-plugin-package-check skill 直接呼出（context-fork 不要、pure decision）

### 5.2 ゴール定義

- **目的**: 集計済みの run_report から、PASS/FAIL の客観判定 YAML を返す
- **背景**: 判定基準は workflow-manifest.json、件数は aggregate-pkg-findings.py が単一情報源。数え直すと drift を生むため、本 prompt は転記と skip 例外の判断だけを担う pure decision
- **達成ゴール**: §2.4 YAML 構造体が manifest の completion_signals に整合し、`verdict` / `failed_pkg_ids` / `exemptions` / FAIL 時の `next_action` が矛盾なく確定した状態

### 5.3 完了チェックリスト (ゴール到達の唯一の停止条件)

- [ ] 判定基準を本 prompt 内で再定義せず、件数は `run_report.verdict` を数え直さずに使った
- [ ] manifest の `completion_signals.phase_{phase}.fail_count_max`（includes_phase_* で含む phase も。`phase=all` のときは全 `phase_*`）が 0 であることを確かめた
- [ ] `package_mode=skill-only` の対象外は run_report の `not_applicable` をそのまま使った
- [ ] PKG-013 は集約済単一キーとして status を参照し（a/b/c/d 全 pass は上流 `validate-plugin-permissions.py` が status に反映済）、manifest の PKG-013a/b/c/d 要求を run_report の単一 `PKG-013` キーへ対応づけて判定した
- [ ] PKG-001 が `status: skip` + `skip_reason` に `"claude CLI not found in PATH"` (claude CLI 不在。`run-plugin-validate-strict.sh` の出力値が正本) を持つとき `exemptions[]` に明示（PKG-001 は phase 0 の gate なので、phase 0 を含む 1 / 2 / `all` でも同じ）
- [ ] `run_report.verdict.fail == 0` かつ skip が PKG-001 だけのとき `verdict: PASS`（`failed_pkg_ids` は `pkg_checks` の `status: fail` と同じ集合）
- [ ] FAIL 時 `next_action` が空でなく、修正対象 PKG ID と次に取るべきコマンドを含む
- [ ] `verdict` が `PASS` / `FAIL` のいずれか（force_pass 禁止）
- [ ] 副作用なし（pure function を維持）

### 5.4 実行方式 (固定手順を持たないゴールシークループ)

- 方針: 固定手順を列挙しない。§5.2 ゴール定義と §5.3 完了チェックリストを唯一の指針とし、入力 `phase` / `run_report` / `package_mode` の組合せに応じて必要な照合手順を都度設計する
- ループ:
  1. §5.3 の未充足項目を特定する
  2. 未充足を解消する手順を立案（入力 schema 検証 / manifest の fail_count_max 確認 / run_report.verdict の転記 / PKG-001 例外抽出 / next_action 生成 等から必要なものを選択）
  3. 立案手順を実行し §2.4 YAML 構造体を更新
  4. §4.4 に従って判定を締め、§2.4 のキーで返す。
- 逸脱時: required_pkg 欠落 / structural error は §4.1 に従い exit 2 / 3 で停止

## Layer 6: オーケストレーション層

### 6.1 上位 skill との接続

- 呼び出し元: `run-plugin-package-check/R1 orchestrate` (verdict 出力の直前判定)、CI/CD pipeline
- 後続 phase: PASS なら次 phase Step、FAIL なら呼出元が改善経路（governance または run-build-skill の改善）を選択

### 6.2 並列性

- 完全並列可（pure function / no side effect / 同入力→同出力）

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式

- 機械可読 YAML（§2.4 構造体）
- 上位 skill が markdown レポートに整形する想定

### 7.2 言語

- 本文: 日本語、`verdict` enum / PKG ID / key は英語

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

入力 `{{phase}}` / `{{run_report}}` / `{{package_mode}}` を受け、Layer 5.2 ゴール定義と §5.3 完了チェックリストを停止条件とし、§5.4 ゴールシークループに従い照合手順を動的生成・実行する。最終的に Layer 2.4 の YAML 構造体のみを stdout に出力する。前置き・後書き・思考過程出力は禁止。exit code は §4.1 に従う。
