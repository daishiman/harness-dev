---
graph_node_id: "doc-plugin-mcp"
artifact_kind: "document"
artifact_subtypes: []
title: "plugin-mcp の実装の手引き"
project_id: "plugin-mcp"
domain: "plugin-distribution"
status: "draft"
priority: null
start_date: null
target_date: null
iteration: null
owners: ["harness-maintainers"]
tags: ["plugin-mcp", "cloudflare-workers", "remote-mcp"]
file_path: "docs/plugin-mcp.md"
template_id: "document"
template_version: "1.0.0"
confirmation_status: "draft"
evaluation_status: "pending"
confirmation_evidence: {"evaluated_digest": null, "evaluator": null, "evidence_ref": null}
source_lineage: {"imported_at": null, "origin_kind": "manual", "source_digest": null, "source_path": null, "source_plugin": null, "source_version": null}
created_at: "2026-11-25T14:58:21.221096Z"
updated_at: "2026-11-25T14:58:21.221096Z"
depends_on: []
related_nodes: ["spec-plugin-mcp", "arch-plugin-mcp", "feature-plugin-mcp"]
resource_scope: []
purpose: null
goal: null
scope_in: []
scope_out: []
acceptance: []
architecture_refs: []
parent_feature: null
feature_package_id: null
phase_ref: null
classification_confidence: 0.97
classification_reason: "確定した system-spec (plugin-mcp、Round P4 まで) から、MCP の経路の実装を記録する document。"
classification_candidates: [{"artifact_kind": "document", "candidate_path": "docs/plugin-mcp.md", "confidence": 0.97}, {"artifact_kind": "task", "candidate_path": "tasks/plugin-mcp.md", "confidence": 0.03}]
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

plugin-mcp の仕様・構成・task の対応と、実装と運用で守る規則を1か所にまとめる。

## 対象読者

services/plugin-mcp/ を実装する人と、管理 UI で権限と公開を運用する人 (SH1)。

## 要約

1 Worker に MCP・OAuth・管理 UI を置き、権限の正本を D1 にする。呼び出しごとに3点確認と監査を往復1回で行い、取消を次の呼び出しから効かせる。実装は T01〜T10 に分ける。

## 本文

- 仕様: system-spec/ (00-requirements-definition.md と各章。正本は system-spec/spec-state.json、Round P4 まで反映)。
- task の流れ: T01 土台 → T02 D1 → (T03 bundles・T04 OAuth・T05 確認と監査) → T06 MCP・T07 管理 API → T08 管理画面・T09 Cron → T10 continuation token と script の TS 版。
- 守る規則: 3点確認と監査は不変条件4つを守る往復1回。token の更新は E6・E10・E8 を1クエリで確かめる。新しい認可は1日あたり約160件まで。応答は get_reference に回すのが通常。script を分けても予算を超えるものは G4 の一覧へ。

## 決定事項

dec-mcp-auth (workers-oauth-provider)、dec-worker-topology (1 Worker を path で分ける)、dec-permission-store (D1)、dec-mcp-capabilities (固定の tool 群)、dec-script-runtime (Worker で動かす)、dec-plugin-distribution (同じ権限データ)。

## 運用・更新方法

仕様を変えるときは system-spec の writer で spec-state.json を変えて compile し、この文書と arch の node を update する。usage_daily の警告が出たら、新しい認可の導入を翌日以降に回す。

## 関連資料

system-spec/00-requirements-definition.md、auth.md、backend.md、database.md、infrastructure.md、security.md、frontend.md、ui-ux.md、maintenance-ops.md。node: spec-plugin-mcp, arch-plugin-mcp, feature-plugin-mcp。

## 変更履歴

2026-11-25: system-spec の Round P4 までの確定内容から、spec・arch・feature・doc と task T01〜T10 を C02 add で新規登録。

