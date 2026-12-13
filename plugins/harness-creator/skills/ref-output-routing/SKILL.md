---
name: ref-output-routing
description: 管理して成果物の出力先を切り替えたいとき、新しい出力先アダプタを追加したいときに使う。
disable-model-invocation: false
argument-hint: "<task_kind>"
arguments: [task_kind]
allowed-tools:
  - Read
  - Bash(python3 *)
kind: ref
prefix: ref
effect: none
owner: team-platform
since: 2026-05-18
version: 0.1.0
# context-budget: routing解決のみ。具体的なAPI実装はadapterスクリプトに完全委譲。
# auto-backfilled by backfill-source-tier.py (doc/21)
source: installers/doc/ClaudeCodeスキルの設計書/
source-tier: internal
last-audited: 2026-05-19
audit-trigger: quarterly
responsibility_refs: [prompts/R1-search-summarize.md]
completeness_exempt:
  - "manifest: 参照結果を本文と参照資料から返す単一の処理で、ワークフローのフェーズを持たない。"
  - "schemas: 資料の参照箇所と回答を文章で返すため、検証対象となる構造化成果物を持たない。"
---

# ref-output-routing

## Purpose & Output Contract

**タスクロジックと出力先を直交分離する。** workflow skill は本スキルに `task_kind` を渡すだけで、出力先 (Notion DB / Sheets / Local / HTTP / Slack 等) を意識しない。新出力先の追加は adapter 追加のみで完結する (Open/Closed原則)。

**入力**: `task_kind` (例: task-spec, meeting-minutes, audit-log)
**出力**: 
```json
{
  "adapter": "notion|sheets|local|http|slack",
  "params": {...},
  "fallback": "local",
  "multi": false
}
```
**完了条件**: `output-routing.json` から該当route解決 → adapter名とparams返却 → workflow側が `dispatch.py` 経由でadapterを起動。

## Key Rules

1. 外部 API に送る場合は、秘密値がモデルの文脈と実行ログに残らないよう adapter の subprocess 内で取得して使う。
2. **output-routing.json にはIDのみ**: database_id, spreadsheet_id 等の非機密IDは記載可。トークン/secret は `keychain:{{SECRET_NAMESPACE}}/<account>` 形式で参照のみ記載。`env:` / `file:` は使わない。
3. **adapter追加はJSON登録のみ**: コード変更なしで `adapter-registry.json` に登録すれば `output-routing.json` で使える (Open/Closed)。
4. **multi-sink対応**: `adapters: [notion, local]` で複数同時出力可能。
5. **fallback必須**: 各routeに `fallback: local` 推奨。外部API障害時にローカル退避でwork継続。
6. **`{{...}}` は置き換えてから使う**: 本文の `{{SECRET_NAMESPACE}}` / `{{SECRET_PREFIX}}` / `{{OUTPUT_ROUTE}}` は template 変数で、自動では展開されない（定義は `plugins/skill-governance-config/config/template-variable-registry.json`）。コマンドや設定に書くときは利用者の環境の値に置き換え、置き換えないまま実行しない。

## Sink Contract (全adapter共通)

### 入力payload (workflow → adapter)
```json
{
  "schema_version": "1.0",
  "kind": "<task_kind>",
  "title": "<string>",
  "body": "<markdown>",
  "metadata": {
    "tags": [],
    "timestamp": "ISO8601",
    "source_skill": "<skill_name>"
  },
  "attachments": []
}
```

### 出力result (adapter → workflow)
```json
{
  "status": "success|failure",
  "adapter": "<name>",
  "location": "<URL or path>",
  "external_id": "<opaque ID>",
  "errors": []
}
```

## 設定ファイル (3点)

1. `.claude/config/output-routing.json` — task_kind → adapter マッピング正本
2. `.claude/config/adapter-registry.json` — 利用可能adapter宣言
3. macOS Keychain — API キー等の保管先。作業ツリーへの平文保存を避け、履歴やバックアップへの流出を防ぐ。

## 使い方 (workflow側)

対象の構成と adapter の使い方は `skill-governance-adapters` の `run-governance-adapters` を参照する。`dispatch.py` が登録済みの経路を自分で解決する。送信内容や送信先を確かめるときは `--dry-run` を付ける。外部送信は対象と送信内容の承認を得た範囲で行う。

```bash
python3 "<skill-governance-adapters のルート>/scripts/adapters/dispatch.py" \
  --kind task-spec --payload payload.json --dry-run
```

設定にない連携を追加する場合は [Sink Contract](references/sink-contract.md) に従う実装を登録し、経路の設定を更新する。秘密情報の登録手順は `skill-governance-secrets` の README の導入手順を参照する。

## Gotchas

1. **API keyをroutingに直書きしない**: `params: { token: "sk-..." }` は禁止。`params: { token_ref: "keychain:{{SECRET_NAMESPACE}}/<account>" }` で参照のみ。
2. **output-routing.jsonのコミット**: 非機密ID (database_id等) はコミット可だがレビュー必須。tokenが紛れていないか lint で検証。
3. **fallback先のpath**: ローカルフォールバックの保存先は `eval-log/` 等のrepo内に固定。外部書き出しは禁止。
4. **adapter内部のstdout汚染禁止**: adapter は最終JSON以外を stdout に出さない。debug は stderr へ。Claude が adapter出力を読むためstdoutにkey/secretが混入すると context漏洩。
5. **Sheets/HTTP のスキーマ互換**: 同じpayloadを異なるadapterで処理できるか lint で確認 (`schema_version` 不一致を検出)。

## Additional Resources

- `references/sink-contract.md` — Sink Contract詳細仕様
- `references/security-model.md` — APIキー管理モデル (Keychain中心)
- `.claude/config/output-routing.json.example` — routing雛形
- `.claude/config/adapter-registry.json` — adapter宣言正本
- `plugins/skill-governance-adapters/scripts/adapters/` — adapter の実装
- `plugins/skill-governance-secrets/scripts/secrets/README.md` — Keychain の導入手順
