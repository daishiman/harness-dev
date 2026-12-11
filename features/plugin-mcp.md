---
graph_node_id: "feature-plugin-mcp"
artifact_kind: "feature"
artifact_subtypes: []
title: "プラグインの MCP の経路 (指定利用者だけの remote MCP)"
project_id: "plugin-mcp"
domain: "plugin-distribution"
status: "draft"
priority: null
start_date: null
target_date: null
iteration: null
owners: ["harness-maintainers"]
tags: ["plugin-mcp", "cloudflare-workers", "remote-mcp"]
file_path: "features/plugin-mcp.md"
template_id: "feature"
template_version: "1.0.0"
confirmation_status: "draft"
evaluation_status: "pending"
confirmation_evidence: {"evaluated_digest": null, "evaluator": null, "evidence_ref": null}
source_lineage: {"imported_at": null, "origin_kind": "manual", "source_digest": null, "source_path": null, "source_plugin": null, "source_version": null}
created_at: "2026-11-25T14:58:21.221096Z"
updated_at: "2026-11-25T14:58:21.221096Z"
depends_on: []
related_nodes: ["spec-plugin-mcp", "doc-plugin-mcp"]
resource_scope: []
purpose: "同じ repo のプラグインを、MCP の経路でログインした指定の利用者だけに Claude Code と Codex から使わせ、取消を次の呼び出しから効かせる"
goal: "harness-creator の MCP が1 Worker に載り、権限のある人は両クライアントで tool を呼べ、権限の無い人・取り消した人は拒否され、運用者は管理 UI だけで6操作を終えられる"
scope_in: ["services/plugin-mcp の1 Worker (MCP・OAuth・管理 API・管理 UI)", "D1 の権限と監査・KV の OAuth grant", "呼び出しごとの3点確認と監査", "Cron の削除・集計・警告", "script の TypeScript 版とパリティ試験"]
scope_out: ["各プラグインの機能の変更", "不特定多数への公開・販売", "有料プラン前提の構成", "hook と手元のファイル・git を扱う script の MCP 提供", "プラグインの経路 (GitHub marketplace) の利用制限"]
acceptance: ["権限のある人が Claude Code と Codex の両方で導入して tool を呼べる", "権限の無い人・取り消した人・止めた人・非公開のプラグインへの接続と呼び出しが拒否される (成功0件)", "1つのプラグインの権限だけを取り消した人の token の更新が拒否される", "管理 UI だけで利用者の追加・削除、権限の付与・取消、公開・非公開の6操作を終えられる", "script の TS 版がパリティ試験で元と同じ結果を返す", "KV と D1 の使用量が無料枠の7割以内に収まり、超えたら警告が出る"]
architecture_refs: ["arch-plugin-mcp"]
parent_feature: null
feature_package_id: null
phase_ref: null
classification_confidence: 1.0
classification_reason: "declared by the C14 macro contract (run-dev-graph-decompose)"
classification_candidates: [{"artifact_kind": "feature", "candidate_path": "features/plugin-mcp.md", "confidence": 1.0}]
tracker_binding: "none"
beads_linkage: null
github_publication: {"labels": [], "milestone": null, "mode": "local_only", "project_aliases": []}
issue_linkage: null
github_project_linkages: []
pull_request_linkages: []
execution_contexts: []
completion_evidence: {"completed_at": null, "evidence_refs": [], "policy": "manual", "reconciled_at": null, "source": null, "status": "not_applicable"}
implementation_readiness: {"checked_at": "2026-11-25T14:58:21.221096Z", "missing_sections": [], "status": "complete"}
---

# 目的

同じ repo のプラグインを、MCP の経路でログインした指定の利用者だけに Claude Code と Codex から使わせ、取消を次の呼び出しから効かせる

## 到達状態

harness-creator の MCP が1 Worker に載り、権限のある人は両クライアントで tool を呼べ、権限の無い人・取り消した人は拒否され、運用者は管理 UI だけで6操作を終えられる

## スコープ

- スコープ内: services/plugin-mcp の1 Worker (MCP・OAuth・管理 API・管理 UI)
- スコープ内: D1 の権限と監査・KV の OAuth grant
- スコープ内: 呼び出しごとの3点確認と監査
- スコープ内: Cron の削除・集計・警告
- スコープ内: script の TypeScript 版とパリティ試験
- スコープ外: 各プラグインの機能の変更
- スコープ外: 不特定多数への公開・販売
- スコープ外: 有料プラン前提の構成
- スコープ外: hook と手元のファイル・git を扱う script の MCP 提供
- スコープ外: プラグインの経路 (GitHub marketplace) の利用制限

## 受入

- [ ] 権限のある人が Claude Code と Codex の両方で導入して tool を呼べる
- [ ] 権限の無い人・取り消した人・止めた人・非公開のプラグインへの接続と呼び出しが拒否される (成功0件)
- [ ] 1つのプラグインの権限だけを取り消した人の token の更新が拒否される
- [ ] 管理 UI だけで利用者の追加・削除、権限の付与・取消、公開・非公開の6操作を終えられる
- [ ] script の TS 版がパリティ試験で元と同じ結果を返す
- [ ] KV と D1 の使用量が無料枠の7割以内に収まり、超えたら警告が出る

## アーキテクチャ参照

- `arch-plugin-mcp`

## 機能間依存

- 先行 feature なし (`depends_on` は空)

## Handoff

実装は services/plugin-mcp/ で行い、T01〜T10 の task node (tasks/plugin-mcp-t01-scaffold.md 〜 tasks/plugin-mcp-t10-continuation-parity.md) で追跡する。tracker_binding は none。completion policy は manual で、node の登録や draft PR の作成だけで done にしない。仕様の正本は system-spec/spec-state.json。

