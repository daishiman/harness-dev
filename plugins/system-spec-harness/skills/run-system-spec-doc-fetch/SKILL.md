---
name: run-system-spec-doc-fetch
description: 取得するのは対象技術の最新公式情報とその出典。ヒアリング中に裏取りを求められたとき、または spec-compile 前に未取得の参照が見つかったときに使う。
disable-model-invocation: false
user-invocable: true
kind: run
prefix: run
effect: local-artifact
owner: team-platform
since: 2026-07-11
version: 0.1.0
source: plugin-plans/system-spec-harness/component-inventory.json
source-tier: internal
last-audited: 2026-07-11
audit-trigger: official-update
allowed-tools:
  - WebSearch
  - WebFetch
  - Read
  - Write
  - Bash(python3 *)
responsibility_refs:
  - prompts/R1-identify.md
  - prompts/R2-fetch.md
  - prompts/R3-record.md
  - prompts/R4-audit-doc-freshness.md
schema_refs:
  - ../../schemas/fetched-references.schema.json
responsibilities:
  - id: R1-identify
    name: identify
    prompt_required: true
  - id: R2-fetch
    name: fetch
    prompt_required: true
  - id: R3-record
    name: record
    prompt_required: true
  - id: R4-audit-doc-freshness
    name: audit-doc-freshness
    prompt_required: true
combinators:
  - with-goal-seek
  - with-feedback-contract
goal_seek:
  activation_state: semantic_evaluator_started
  engine: inline
  fork: subagent
  max_loops: 5
completeness_exempt:
  - "manifest: official-source discovery is an inline goal-seek loop selected from unmet targets; the SKILL body is the runtime SSOT."
feedback_contract: # C02 の評価基準の正本。実行時の出力契約と完了条件はこの SKILL.md の本文を参照する
  activation_state: semantic_evaluator_started
  max_iterations: 5
  criteria:
    - id: IN1
      loop_scope: inner
      text: validate-source-citation.py で対象 target_id と fetched-references.json が全件対応し retrieved_at/source_url/official_publisher/official_host/(version または last_updated)/latest_checked_at/evidence_ref/evidence_sha256 を持ち、公式host・時刻・repo内取得証跡digestが一致することを検証し欠落0件。
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: 対象ツール/インフラ/フレームワークごとに C08 が公式サイト上の現行版を再確認し version/更新日・確認時刻・参照元が記録されていることを受入テストが確認する。
      verify_by: test
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。


# run-system-spec-doc-fetch

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code 以外では、ホストが示したこの `SKILL.md` のabsolute path から上へたどる。`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかに `plugin.json` を持つ最も近い祖先を選び、plugin manifest の `name` が `system-spec-harness` であることを確かめる。
- plugin root は `cwd` から推測せず、literal placeholder をシェルに渡さない。各shell invocation で解決済みの絶対パスを `PLUGIN_ROOT` に設定する。コマンドは `${SSH_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}` を使う。`SSH_ROOT` を指定するときも同じプラグインの絶対パスを渡す。
- `prompts/` 配下はこのowner Skill契約を継承する。
- project root は `"${CLAUDE_PROJECT_DIR:-$PWD}"`。`CLAUDE_PROJECT_DIR` が空の場合は、プロジェクトのルートを作業ディレクトリにする。
- worker の起動は harness-creator の ref-cross-platform-runtime にある runtime-portability.md「product別 plugin root 契約」の「worker の起動」に従う。単独インストールで正本が読めない場合は、ホストの起動手段で同梱の C08 を独立コンテキストで起動し、起動できなければ OUT1 を未確認として返す。

> システム仕様ヒアリングで使う予定の外部技術について、**最新公式ドキュメントの出典記録** `fetched-references.json` を都度取得して組み立てる run skill。起動経路は (a) `spec-compile` (C10) 前の未取得参照検出、(b) `run-system-spec-elicit` (C01) R2 ヒアリング中の裏取り要求の 2 系統。責務の正本は `prompts/R1-identify.md` / `R2-fetch.md` / `R3-record.md` / `R4-audit-doc-freshness.md`。

## Purpose & Output Contract

**入力**: C01 の `spec-state.json` にある `targets[]`、`decisions[].options[].evidence_refs` の候補、`knowledge_candidates[]`。取得対象一覧の正本とファイルの置き場は [spec-state-contract.md](../run-system-spec-elicit/references/spec-state-contract.md) に従う。
**出力**: `system-spec/fetched-references.json`。知識候補の出典は `source_refs[]` として C01 に渡す。

**禁則の要約**（詳細は Key Rules）。ホストが提供する Web 検索・URL 取得の道具で公式一次資料を取得する（MCP 対象外）。未取得は理由付きで残し、取得済みの素材から `scripts/build-fetched-references.py` で組み立てる。

意思決定候補の価格/無料枠/制約は変動するため、R5の推奨前に通常の鮮度契約（公式publisher/host、versionまたは更新日、retrieved/latest_checked_at、取得証跡 digest）で再確認する。
**完了条件**: 下記「完了チェックリスト」を全充足 (IN1 = `validate-source-citation.py` exit0)。

**上流指針 (doctrine anchor)**。`../ref-system-design-knowledge/references/doctrine-anchor-registry.json` が関心領域ごとに示す指針に沿った公式一次資料を優先する。取得した参照は C14 の知識グラフの位相順 (上位概念→下位概念) で後続 (C01/C03) に渡す。

出力の形は `../../schemas/fetched-references.schema.json`、IN1 の検査規則は `prompts/R3-record.md` の Layer 2 を参照する。

## Key Rules

1. **公式一次情報のみ**: 参照は公式 publisher/host に限る。ブログ/まとめ/ミラーは採らない (R2 の判定基準 = `references/official-source-catalog.md`)。
2. **捏造しない**: 取得できた素材だけを記録する。未取得は「取得済み」と偽らず理由付きで残す (fail-visible)。
3. **恒久キャッシュ禁止**: `fetched-references.json` は都度生成。ミラーリングや永続キャッシュはしない。
4. **決定論組み立て**: 記録は `scripts/build-fetched-references.py` で正規化し、`validate-source-citation.py` (IN1) で機械検証する。手書き JSON で緑化しない。
5. **時刻は実取得値**: `retrieved_at`/`latest_checked_at` は R2 が控えた実時刻をそのまま用いる (壁時計上書きなし = 再現性)。
6. **鮮度判定は分離**: 現行最新版かの意味判定は本 skill でなく C08 (`system-spec-doc-freshness-auditor`, OUT1) の担当。本 skill は形式・全件・host・時刻・取得証跡一致まで。frontmatter の `R4-audit-doc-freshness` は C08 が読む責務 prompt で、この skill の context では実行しない。
7. **取得経路**。ホストが提供する Web 検索・URL 取得の道具を使う。MCP 連携は `open_issues` の GAP-MCP-DOCFETCH で保留。道具が使えない場合の扱いは `prompts/R2-fetch.md` を参照する。
8. **言語**: 本文は日本語、`target_id`/URL/version/JSON キーは英語のまま。
9. **Knowledge qualification担当**: C02は`discovered` candidateごとに公式/一次HTTPS資料を取得し、実確認時刻付き`source_refs[]`を作る。C01の単一writer `set-knowledge-candidate` を通してのみ `qualified` へ進める。C02はdeep card作成やcurated昇格を代行しない。

## ゴールシーク実行

> 本 skill は固定手順ではなく、下記ゴールへ向けて完了チェックリストの未達項目を埋める手順を都度生成して反復する。局面カタログは順序固定でなく、未達に応じて選ぶメニュー。反復上限 = `feedback_contract.max_iterations` (5)。

### ゴール (Goal)

対象カテゴリで使う予定のツール/インフラ/フレームワークの最新公式ドキュメントが取得され、`target_id` 全件対応・公式 publisher/host・version または更新日・取得/確認時刻・参照元・内容 digest を保持した `fetched-references.json` が、現行版を再照合できる状態で確定している。

### 目的・背景 (Why)

設計判断が古い情報に基づくと仕様全体が陳腐化する。最新の公式情報を都度取得し出典を追跡可能にすることで、後続の `spec-compile` が各章に確かな一次資料ポインタを添えられる。

### 完了チェックリスト (停止条件)

- [ ] 共有記録の対象が `spec-state.json` の `targets[]` に確定している。未登録の外部技術は C01 に返し、対象が確定するまで共有記録の引き渡しを保留する
- [ ] R2 が各対象の公式 host を特定し、非公式ソースで穴埋めしていない (未取得は理由付きで明示)
- [ ] 各記録に `system-spec/retrieval-evidence/<target_id>.json` の取得証跡があり、版番号の根拠を `prompts/R3-record.md` の規則で追える
- [ ] IN1: 下記「検証コマンド」の `validate-source-citation.py` が exit0 (必須フィールド・全件対応・host・時刻・証跡 digest・版の接地をまとめて検査する)
- [ ] `knowledge_candidates[]` のdiscovered対象は、公式/一次HTTPS `source_refs[]` と実`checked_at`を得たものだけがqualifiedになっている

### ゴールシークループ

IN1 で再取得できる不足が見つかったときは、該当対象を R2 へ差し戻す。利用できる取得手段が無い場合や反復上限に達した場合は、未取得の対象と理由を `open_issues` に記録して呼出元 (C10 / C01 / ユーザー) に返す。

## 局面カタログ (順序は都度判断)

- **取得対象特定 (R1)**。`targets[]` と照合し、未登録の技術を C01 に返す。詳細は `prompts/R1-identify.md`。
- **知識候補の出典確認 (R1/R2)**。`discovered` の候補は R1 が指定する `source_refs[]` の経路で扱う。
- **公式ドキュメント取得 (R2)**。公式一次資料から現行版・要点・更新日を確認する。詳細は `prompts/R2-fetch.md` と `references/official-source-catalog.md`。
- **記録・検証 (R3)**。次のコマンドで共有記録を組み立て、IN1 を検査する。素材の契約は `prompts/R3-record.md`。

## 検証コマンド

```bash
# R3 の組み立てが成功したら IN1 で検査する
python3 "${SSH_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/skills/run-system-spec-doc-fetch/scripts/build-fetched-references.py" \
  assemble --records "${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/records.json" \
  --targets "${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/spec-state.json" \
  --out "${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/fetched-references.json" &&
python3 "${SSH_ROOT:-${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}}/scripts/validate-source-citation.py" \
  --targets "${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/spec-state.json" \
  --references "${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/fetched-references.json" \
  --repo-root "${CLAUDE_PROJECT_DIR:-$PWD}"
```

## Gotchas

1. 公式 host を一意に特定できない対象は「未取得 (要確認)」に倒す。非公式で埋めない。
2. `source_url` は `official_host` 配下のページにする (host が違うと IN1 で落ちる)。
3. version が数値化されない技術はページ最終更新日を `last_updated` に記録する (version と両欠落は FAIL)。
4. 同一技術が複数カテゴリに跨っても `target_id` は 1 件に束ねる (重複は FAIL)。
5. ヒアリング中の裏取りでは、利用者の指定分を先に調べてよい。共有記録の引き渡しには `targets[]` の全件対応が必要になる。
6. `version` を更新したら同じ turn で `summary` 先頭領域の版番号も書き換える。末尾に再照合段落だけ足すと `version` は新しいのに散文は旧版を主張する「版ドリフト」になる。過去の照合は履歴マーカー以降へ置く (書式とマーカーの一覧の正本 = `prompts/R3-record.md` Layer 2、機械検査 = assembler の `prose_version_drift()`)。

## Additional Resources

- `prompts/R1-identify.md` / `prompts/R2-fetch.md` / `prompts/R3-record.md` / `prompts/R4-audit-doc-freshness.md` — 責務 SSOT (7 層)。R4 は OUT1 (公式サイト再照合) を独立 context で担い、起動アダプタ `../../agents/system-spec-doc-freshness-auditor.md` (C08) との差分は prompt 側を優先する
- `scripts/build-fetched-references.py` — record 素材を契約形状へ正規化・全件突合する決定論 assembler
- `references/official-source-catalog.md` — 公式 host 判定の指針と代表例
- `references/resource-map.yaml` — Progressive Disclosure 索引
- `../../scripts/validate-source-citation.py` — IN1 検証ゲート (plugin-root 共有 script)
- consumer: `spec-compile` (C10) / `run-system-spec-elicit` (C01) / `system-spec-doc-freshness-auditor` (C08 = OUT1)
