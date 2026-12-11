---
graph_node_id: "task-plugin-mcp-t02-d1-schema"
artifact_kind: "task"
artifact_subtypes: []
title: "plugin-mcp T02: D1 の migration と seed"
project_id: "plugin-mcp"
domain: "plugin-distribution"
status: "draft"
priority: null
start_date: null
target_date: null
iteration: null
owners: ["harness-maintainers"]
tags: ["plugin-mcp", "cloudflare-workers", "remote-mcp"]
file_path: "tasks/plugin-mcp-t02-d1-schema.md"
template_id: "task"
template_version: "1.0.0"
confirmation_status: "draft"
evaluation_status: "pending"
confirmation_evidence: {"evaluated_digest": null, "evaluator": null, "evidence_ref": null}
source_lineage: {"imported_at": null, "origin_kind": "manual", "source_digest": null, "source_path": null, "source_plugin": null, "source_version": null}
created_at: "2026-11-25T14:58:21.221096Z"
updated_at: "2026-11-25T14:58:21.221096Z"
depends_on: ["spec-plugin-mcp", "arch-plugin-mcp", "task-plugin-mcp-t01-scaffold"]
related_nodes: ["feature-plugin-mcp", "doc-plugin-mcp"]
resource_scope: ["services/plugin-mcp/migrations/", "services/plugin-mcp/seed/"]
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
classification_reason: "確定した system-spec (plugin-mcp、Round P4 まで) から、MCP の経路の実装を記録する task。"
classification_candidates: [{"artifact_kind": "task", "candidate_path": "tasks/plugin-mcp-t02-d1-schema.md", "confidence": 0.97}, {"artifact_kind": "document", "candidate_path": "docs/plugin-mcp-t02-d1-schema.md", "confidence": 0.03}]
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

権限の正本となる D1 の表を作る。

## 背景

feature-plugin-mcp の実装を、services/plugin-mcp/ で T01〜T10 に分けて進める。この task はその T02。

## 入力と前提条件

system-spec/ (00-requirements-definition.md と各章。正本は system-spec/spec-state.json、Round P4 まで反映)。先行 task: T01 (tasks/plugin-mcp-t01-scaffold.md)。

## 出力と成果物

services/plugin-mcp/migrations/、services/plugin-mcp/seed/ と、その試験。

## 依存関係

spec-plugin-mcp、arch-plugin-mcp、T01 (tasks/plugin-mcp-t01-scaffold.md) に依存する。

## 実装対象

Better Auth の表 (E1〜E5)、許可リスト (E7)、公開状態 (E8)、権限 (E10)、監査ログ (E12。event の種別を持つ)、usage_daily と索引の migration を書き、初期の許可リストと公開状態の seed を用意する。

## Write scope と競合制約

書くのは resource_scope (services/plugin-mcp/migrations/、services/plugin-mcp/seed/) だけ。plugins/ と .claude-plugin/marketplace.json は変えない。他の task の範囲は戻さない。

## GitHub publication

tracker_binding は none。confirmed・pass の後に bind-github で切り替えるまで、GitHub の issue にはしない。秘密を PR やログに出さない。

## 実行手順

1. 先行 task の成果を確かめる。2. 試験を先に書く。3. 実装する。4. 型検査と vitest を流す。5. 結果を検証方法の記録に残す。

## 受入条件

migration が空の D1 に当たり、seed の後に3点確認の SELECT が索引を使う。

## 検証方法

services/plugin-mcp/ で型検査と vitest を流し、受入条件の各項目を試験で確かめる。拒否の試験は成功0件であることを数える。

## リスクとロールバック

1 Worker なので不具合が全プラグインに及ぶ。deploy の前に dev で確かめ、失敗したら wrangler rollback と D1 の Time Travel で戻す。

## Handoff

completion policy は manual。node は draft・pending のままで、実装と試験の証跡がそろうまで done にしない。

