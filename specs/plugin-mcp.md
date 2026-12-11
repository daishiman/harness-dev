---
graph_node_id: "spec-plugin-mcp"
artifact_kind: "specification"
artifact_subtypes: []
title: "プラグインを指定の利用者だけに remote MCP で届ける仕様"
project_id: "plugin-mcp"
domain: "plugin-distribution"
status: "draft"
priority: null
start_date: null
target_date: null
iteration: null
owners: ["harness-maintainers"]
tags: ["plugin-mcp", "cloudflare-workers", "remote-mcp"]
file_path: "specs/plugin-mcp.md"
template_id: "specification"
template_version: "1.0.0"
confirmation_status: "draft"
evaluation_status: "pending"
confirmation_evidence: {"evaluated_digest": null, "evaluator": null, "evidence_ref": null}
source_lineage: {"imported_at": null, "origin_kind": "manual", "source_digest": null, "source_path": null, "source_plugin": null, "source_version": null}
created_at: "2026-11-25T14:58:21.221096Z"
updated_at: "2026-11-25T14:58:21.221096Z"
depends_on: []
related_nodes: ["arch-plugin-mcp", "feature-plugin-mcp"]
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
classification_reason: "確定した system-spec (plugin-mcp、Round P4 まで) から、MCP の経路の実装を記録する specification。"
classification_candidates: [{"artifact_kind": "specification", "candidate_path": "specs/plugin-mcp.md", "confidence": 0.97}, {"artifact_kind": "document", "candidate_path": "docs/plugin-mcp.md", "confidence": 0.03}]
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

# 目的と成功状態

同じ repo のプラグインを、MCP の経路 (Cloudflare Workers の remote MCP) で、ログインした指定の利用者だけに Claude Code と Codex から使わせる。成功状態は、権限のある人が両クライアントで導入して tool を呼べ (S1)、権限の無い人と取り消した人が接続と呼び出しを拒否され (S2)、管理 UI だけで利用者・権限・公開の6操作を終えられる (O4) こと。

## スコープ

対象は services/plugin-mcp/ の1 Worker (/<plugin>/mcp・管理 UI・Hono API・OAuth)、D1 の権限と監査、KV の OAuth grant、Cron の集計、プラグイン本文の同梱、script の TypeScript 版。対象外は各プラグインの機能の変更、不特定多数への公開・販売、有料プラン前提の構成、hook と手元のファイル・git を扱う script の MCP 提供、プラグインの経路 (GitHub marketplace) の利用制限。

## 用語と主体

運用者 (SH1) が管理 UI で権限を与える。指定利用者 (SH2) は MCP の経路で使い、指定外の人 (SH3) は拒否される。E6 は利用者の status、E7 は許可リスト、E8 はプラグインの公開状態、E10 は利用者×プラグインの権限、E12 は監査ログ、E14 は KV の OAuth grant。「公開」は D1 上の公開状態の切替だけを指す。

## ユースケースとユーザーフロー

利用者は /<plugin>/mcp を Claude Code / Codex に登録し、OAuth (PRM → 認可 → Google ログイン → 許可リスト照合) を経て token を得る。以後の各呼び出しで3点確認と監査を受け、get_skill・get_reference などの tool と prompts・resources を使う。運用者は管理 UI の権限の格子で付与・取消し、公開を切り替え、usage_daily で稼働を見る。

## 機能要件

- プラグインごとの MCP server を1 Worker の path で分ける (dec-worker-topology)。
- 認可サーバは1つ、ResourceServer はプラグインごと。PRM を公開し、audience を検証する (dec-mcp-auth)。
- 呼び出しごとに E6 が active・E10 が有効・E8 が公開中を、不変条件4つを守る D1 への往復1回で確かめて監査を書く。
- token の更新では tokenExchangeCallback で E6・E10・E8 を D1 の1クエリで確かめ、どれかが偽なら invalid_grant で grant ごと消す。
- MCP は stateless の createMcpHandler で tools・prompts・resources・instructions を出す (dec-mcp-capabilities)。batch の要求は拒否し、notification は D1 に触れない。
- 管理 UI (Vite+React SPA) と Hono API、Better Auth + TOTP (dev だけ password login)。
- Cron で監査ログの90日削除、usage_daily の集計、無料枠の7割での警告。
- script は TypeScript 版を Worker で動かし、パリティ試験で元と同じ結果を確かめる (dec-script-runtime)。

## 非機能要件

Workers Free の範囲 (CPU 10ms・メモリ128MB・非圧縮64MiB・global scope 1秒以内) を全プラグインで分け合う。1呼び出しの予算は固定費込みで8ms。KV の書込みは1日1,000回の7割 (700回) を予算にし、新しい認可は1日あたり約160件 (約10人分) までとして導入を数日に分ける。D1 の読み取りは呼び出し数×5行で見積もる。

## UI・状態遷移

管理 UI の最上位の束は「権限」。PC では利用者×プラグインの格子の表、狭い画面では一覧から詳細へ進む。小さな画面でも全機能を残す。利用者の status は active / suspended、権限は有効 / 取消、プラグインは公開 / 非公開を切り替える。画面は判定を持たず、値は API が導く。

## ビジネスルールと検証

3点確認のどれかが偽、または確認と監査の往復が失敗したら拒否する (fail closed)。呼び出しの中で書く行は2行以下。一括操作は D1 の batch() で全部戻す。監査ログは書き換えず、管理者だけが行を消せる。応答の大きさが収まらない分は、通常は get_reference に回し、maxResultSizeChars の宣言は予備の手段とする。

## API契約

MCP: POST /<plugin>/mcp (JSON-RPC。batch は拒否)。OAuth: /.well-known/oauth-authorization-server、/.well-known/oauth-protected-resource/<plugin>/mcp、/authorize、/token、/register。管理: /api/* (Hono。利用者・権限・公開・usage の CRUD)。詳細は arch-plugin-mcp の backend と security。

## データモデル

D1 に Better Auth の表 (E1〜E5)、許可リスト (E7)、プラグインの公開状態 (E8)、権限 (E10、利用者×プラグイン)、監査ログ (E12、event の種別で token の交換と /register も区別)、usage_daily を置く。KV には workers-oauth-provider の grant と token (E14) だけを置く。

## 認証・認可

管理 UI は Better Auth の Google ログイン (hd は設定せず、email_verified と許可リストで deny by default) と TOTP。MCP は workers-oauth-provider の OAuth 2.1。access token の検証と、呼び出しごとの3点確認の2層で止める。

## エラー・例外・回復

3点確認の失敗は JSON-RPC のエラーで拒否し、監査に残す。D1 の往復が失敗したら拒否する。KV の上限に達した日の新しい認可の拒否は T8 の受け入れた残る危険とする。deploy の失敗は wrangler の rollback で前の版に戻す。

## イベント・非同期処理

Cron が1日1回、監査ログの90日を過ぎた行を消し、前日の usage_daily を集計し、無料枠の7割を超えたら警告を出す。MCP の notification は D1 に触れない。event 駆動の連携は採らない。

## 可観測性

Workers Logs (保持3日)、Workers Issues の自動通知 (open beta)、管理 UI の usage_daily の3つで気付く。tool の実行の失敗と回数の制限で止めた呼び出しは監査ログに無いので Workers Logs で見る。

## 互換性・移行・リリース

harness-creator から始めて他のプラグインへ展開する。D1 は migration で表を作り、seed で初期の許可リストと公開状態を入れる。プラグインの経路 (GitHub marketplace) は変えない。

## テストと受入条件

権限の無い人・取り消した人・止めた人・非公開のプラグインについて、接続と呼び出しが拒否される試験 (O2 は0件)。1つのプラグインの権限だけを取り消した人の token の更新が拒否される試験。script の TS 版のパリティ試験。Claude Code と Codex の両方で導入して tool を呼べる確認。

## 未決事項

client の登録を1クライアントで1回とみなす前提 (agent-inference)、tokenExchangeCallback の挙動、1呼び出しの固定費は実装の試験で確かめる。P が10を超える見込みになったら、束ねた入口を利用者に問い直す。

