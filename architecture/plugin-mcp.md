---
graph_node_id: "arch-plugin-mcp"
artifact_kind: "architecture"
artifact_subtypes: ["frontend", "backend", "infrastructure", "data", "security"]
title: "plugin-mcp の1 Worker 構成 (MCP・OAuth・管理 UI・D1/KV)"
project_id: "plugin-mcp"
domain: "plugin-distribution"
status: "draft"
priority: null
start_date: null
target_date: null
iteration: null
owners: ["harness-maintainers"]
tags: ["plugin-mcp", "cloudflare-workers", "remote-mcp"]
file_path: "architecture/plugin-mcp.md"
template_id: "architecture"
template_version: "1.0.0"
confirmation_status: "draft"
evaluation_status: "pending"
confirmation_evidence: {"evaluated_digest": null, "evaluator": null, "evidence_ref": null}
source_lineage: {"imported_at": null, "origin_kind": "manual", "source_digest": null, "source_path": null, "source_plugin": null, "source_version": null}
created_at: "2026-11-25T14:58:21.221096Z"
updated_at: "2026-11-25T14:58:21.221096Z"
depends_on: []
related_nodes: ["spec-plugin-mcp"]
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
classification_reason: "確定した system-spec (plugin-mcp、Round P4 まで) から、MCP の経路の実装を記録する architecture。"
classification_candidates: [{"artifact_kind": "architecture", "candidate_path": "architecture/plugin-mcp.md", "confidence": 0.97}, {"artifact_kind": "document", "candidate_path": "docs/plugin-mcp.md", "confidence": 0.03}]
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

# Architecture overview

1つの Cloudflare Worker に、プラグインごとの /<plugin>/mcp、OAuth の認可サーバ、管理 UI の静的配信、Hono の管理 API を path で同居させる。権限の正本は D1、OAuth の grant は KV に置く。

## Context and drivers

指定の利用者だけに MCP を出し、取消を次の呼び出しから効かせる (G2)。管理 UI で権限を運用する (G3)。Cloudflare の無料枠に収める (C2)。プラグインを量産しても雛形が変わらない (G4)。

## Goals and non-goals

目標は3点確認の規則を1か所で守ること、無料枠の上限を非機能要件として守ること。非目標はプラグインの配布、hook や手元のファイル・git を扱う script の MCP 化、有料プランの前提。

## System context and boundaries

trust boundary は、利用者の端末と Worker、Worker と D1・KV、GitHub Actions と Cloudflare の3つ。Google は管理 UI と MCP のログインの IdP。Claude Code・Codex・Claude アプリが MCP の client。

## Container and component view

- 入口: /<plugin>/mcp は薄い adapter (stateless の createMcpHandler)。
- OAuth: OAuthAuthorizationServer は1つ、OAuthResourceServer はプラグインごと。
- use case: check-and-audit (3点確認と監査) を MCP と管理 API の両方から呼ぶ。
- 管理: Hono の /api/* と Better Auth。
- 静的: Vite+React の SPA を assets-first で配る。run_worker_first は /api/*・/<plugin>/mcp・OAuth の path だけ。
- Cron: 90日の削除・usage_daily・7割の警告。
- bundles: build-bundles が プラグイン本文を同梱し、一覧 JSON を作る。

## Cross-cutting contracts

3点確認と監査は不変条件4つを守る D1 への往復1回 (1文か、同じ batch の中の INSERT と SELECT)。失敗したら拒否する。token の更新は tokenExchangeCallback で E6・E10・E8 を1クエリで確かめる。応答の大きさは get_reference に回すのが通常で、maxResultSizeChars は予備。

## Subtype architecture

合成対象の subtype と該当テンプレート:

- Frontend: 合成済み (`architecture-frontend.md`)
- Backend: 合成済み (`architecture-backend.md`)
- Infrastructure: 合成済み (`architecture-infrastructure.md`)
- Data: 合成済み (`architecture-data.md`)
- Security: 合成済み (`architecture-security.md`)

### Frontend architecture

#### Rendering and application pattern

Vite+React の SPA を Worker の static assets から配る。Next.js+OpenNext は無料枠を MCP と分け合うので採らない。

#### Routes, screens and navigation

最上位の束は「権限」。権限・利用者・プラグイン・稼働状況・監査ログの画面を持つ。

#### Component and design-system boundaries

権限の画面は、PC では格子の表、狭い画面では一覧から詳細の2つの表示を持つ。

#### State and data flow

画面は判定を持たず、業務の値は API が導く。一括操作は API で1つの batch にする。

#### Backend integration

同じ Worker の Hono の /api/* から取る。認証は Better Auth の session cookie。

#### Performance and observability

静的ファイルは assets-first。稼働状況は usage_daily だけを読む。LCP は測ってから見直す目安。

#### Frontend verification

格子と一覧の両方の表示で6操作を終えられることを確かめる。狭い画面で全機能が残ることを確かめる。

### Backend architecture

#### Runtime and architecture pattern

Workers の1 Worker。MCP は stateless の createMcpHandler、管理は Hono。use case 中心で、3点確認を1つの use case にまとめる。

#### Domain and module boundaries

oauth・mcp・domain (check-and-audit)・api・cron・bundles に分ける。Better Auth の表は library に任せる。

#### API and service contracts

tool は get_skill と get_reference などの固定の群。prompts・resources・instructions も出す。batch の JSON-RPC は拒否する。応答が収まらない分は get_reference に回す。

#### Data and transaction behavior

3点確認と監査は不変条件4つを守る D1 への往復1回。一括操作は batch() で全部戻す。

#### Async processing

Cron が1日1回、削除・集計・警告を行う。notification は D1 に触れない。

#### Security and resilience

確認か監査が失敗したら拒否する (fail closed)。回数の制限は ratelimit binding で行う。

#### Operations and verification

1呼び出しの固定費を測り、script に使える予算 (8ms − 固定費) を決める。パリティ試験で TS 版を確かめる。

### Infrastructure architecture

#### Environments and topology

dev と production の2環境。1 Worker に /<plugin>/mcp・管理 UI・API・OAuth を同居させる。

#### Compute and storage

Workers Free (CPU 10ms・128MB)、D1 (権限と監査)、KV (OAuth grant)、static assets、Cron Trigger。

#### IaC and delivery

wrangler.jsonc を正本にし、GitHub Actions から deploy する。D1 は migration を先に当てる。

#### Secrets and access

Google の client secret と暗号鍵は wrangler secret に置き、repo やログに出さない。

#### Reliability and recovery

deploy の失敗は rollback で戻す。D1 は Time Travel で戻せる。KV の上限に達した日の新しい認可の拒否は T8 の受け入れた残る危険。

#### Infrastructure verification

無料枠の7割での警告と、usage_daily の値が見積り (呼び出し数×5 など) と合うことを確かめる。

### Data architecture

#### Data domains and ownership

権限の正本は D1 の1か所。Better Auth の表 (E1〜E5) は library が持つ。KV は grant と token だけ。

#### Logical and physical model

E7 許可リスト、E8 公開状態、E10 利用者×プラグインの権限、E12 監査ログ、usage_daily。

#### Access and consistency

権限 (E10) を整合性の単位にする。取消は D1 で即時に効く。KV は結果整合なので権限の正本にしない。

#### Lifecycle and governance

監査ログは90日で消す。行の書き換えは設けず、管理者だけが行を消せる。

#### Migration and recovery

migration で表を作り seed で初期値を入れる。誤操作は Time Travel で戻す。

#### Data verification

D1 の書込みは監査の行数×2と消した行数、読み取りは呼び出し数×5、KV の書込みは token の交換と /register の回数から見積もり、usage_daily と照らす。

### Security architecture

#### Assets, actors and threat model

脅威は T1〜T4・T6〜T11・T13 の11件。T13 (契約が切れた人が public な repo から入れて使い続ける) は受け入れたリスク。

#### Identity and authorization

Google ログイン + 許可リスト (deny by default)。OAuth 2.1 の token 検証と呼び出しごとの3点確認の2層。

#### Data and secret protection

grant の props は token で包んだ鍵で暗号化される。secret は wrangler secret に置く。

#### Application and supply-chain controls

audience を検証し、resource はプラグインごとに分ける。batch の JSON-RPC を拒否する。

#### Detection and response

監査ログ・Workers Logs・Workers Issues で気付き、管理 UI で利用者を止めるか権限を取り消す。

#### Security verification

権限の無い人・取り消した人・止めた人・非公開のプラグインの拒否試験 (成功0件)。権限だけを取り消した人の token の更新の拒否試験。

## Architecture decisions

dec-mcp-auth は workers-oauth-provider (opt-b)。dec-worker-topology は1 Worker を path で分ける (opt-b)。dec-permission-store は D1 (opt-a)。dec-mcp-capabilities は固定の tool 群 (opt-a)。dec-script-runtime は script を Worker で動かす (opt-a、TS 版とパリティ試験)。dec-plugin-distribution は配布の権限を MCP の認可と同じデータで扱う (opt-b)。

## Delivery, migration and rollback

wrangler で deploy し、D1 は migration を先に当てる。失敗したら wrangler rollback で前の版へ戻す。harness-creator を最初に載せ、他のプラグインへ展開する。

## Risks and verification

1つの不具合や deploy の失敗が全プラグインに及ぶ。CPU とメモリを共有する。KV の書込みの上限で新しい認可が止まる日がある (T8)。拒否の試験・パリティ試験・固定費の計測で確かめる。

