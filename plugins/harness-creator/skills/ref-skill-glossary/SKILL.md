---
name: ref-skill-glossary
description: 未知の用語に遭遇したとき、用語統一を確認するときに読む。
disable-model-invocation: false
user-invocable: false
allowed-tools: [Read]
kind: ref
prefix: ref
effect: none
owner: team-platform
since: 2026-05-18
version: 0.1.0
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

# ref-skill-glossary

## Purpose & Output Contract

Skill設計に登場する用語の正本辞書。Read専用、評価・生成は行わない。

**入力**: 不明な用語（例: "Goodhart", "deep-merge", "rubric_refs"）
**出力**: `references/terms.md` 内の該当エントリ。各エントリは「定義 / 文脈 / 関連条文」。

**禁則**: 用語の新規追加は PR レビュー経由。本SKILLは検索インデックスのみを提供。

## Key Rules

1. **正本は references/terms.md**: SKILL.md 本文は索引と発動条件に限る。
2. **disable-model-invocation: false**: 自動ロードは許す。読んだあとも手順は実行せず、定義を引くだけに使う。
3. **kind: ref**: 評価器でも生成器でもない、純粋資料層（prefix の分類は06章）。

## Steps

1. 不明用語を確認。
2. `references/terms.md` を Grep で検索（例: `grep -n "^## Goodhart" references/terms.md`）。
3. ヒットした定義ブロックを Read で抜粋。

## Gotchas

- **辞書の肥大化**: 用語数 > 40 になったら章ごとに `references/terms-*.md` に分割。
- **正本の二重化禁止**: ルール本体（rubric.json）の定義は再掲しない。リンクのみ。
- **言語**: 用語は英語キーで保存、説明文は日本語可。

## Additional Resources

- `references/terms.md` — 用語集本体
- upstream: `ref-skill-design-rubric/rubric.json`（ルール定義の正本）
