---
name: ref-knowledge-loop
description: 生成スキルに knowledge/ を追加するとき読む。ナレッジ蓄積・検索・フィードバックループの設計を参照するとき読む。
disable-model-invocation: false
user-invocable: false
kind: ref
prefix: ref
effect: none
owner: team-platform
version: 0.3.0
since: 2026-05-24
source: plugins/harness-creator/skills/run-build-skill/schemas/knowledge-loop.schema.json
source-tier: internal
last-audited: 2026-11-15
audit-trigger: source-update
allowed-tools: [Read, Grep]
responsibility_refs:
  - prompts/R1-search-summarize.md
completeness_exempt:
  - "manifest: 参照結果を本文と参照資料から返す単一の処理で、ワークフローのフェーズを持たない。"
  - "schemas: 資料の参照箇所と回答を文章で返すため、検証対象となる構造化成果物を持たない。"
---

# ref-knowledge-loop

## Purpose & Output Contract

生成スキルに `knowledge/` を追加する際の設計参照。構築編 (パターン選択・構造・フィールド・品質ルーブリック) と運用編 (検索・ライフサイクル・フィードバック)、runtime 編 2 本 (外部知能の境界と通常 runtime の契約) の 4 リファレンスを提供し、Loop A (生成物側) と Loop B (メタ側) を同一機構 SSOT で配線する。

正本はこの skill の外にある。形は `run-build-skill/schemas/knowledge-loop.schema.json`、検査は `run-build-skill/scripts/lint-knowledge-loop.py` (KL-001〜009)、雛形は `run-build-skill/templates/knowledge-skeleton/`、runtime engine は `skill-governance-adapters` の `build-external-intelligence-runtime.py`。

**入力**: なし (Read-only 参照型)
**出力**: 構築・検索ライフサイクル・外部知能境界の該当節と、生成スキルへ展開する 5 スクリプトのパス

## Key Rules

1. **正本に従う**: この skill の文書が上の正本 (schema・lint・雛形・runtime engine) と食い違ったら、正本に従う。
2. **runtime 観測は package の外に置く**: installed package 内へ書かず、project/user state に保存する。決定論 (検証・重複判定・状態遷移) と内容判断 (AI/人) を分ける。詳細は `references/external-intelligence.md`。
3. **engine を skill ごとに複製しない**: 各 plugin projection は中央の adapter/engine への pointer だけを持つ。
4. **knowledge/ は条件を満たすときだけ作る**: 下の「knowledge/ を追加する5条件」を 1 つ以上満たす場合に限る。満たさなければ references/ の静的ファイルで足りる。

## 参照内容

4つのリファレンスで構成される。

| リファレンス | 内容 |
|---|---|
| `references/knowledge-construction.md` | 構築編: パターン選択・構造・フィールド・品質ルーブリック (§0-6) |
| `references/knowledge-search-lifecycle.md` | 運用編: curated seed の検索・ライフサイクル・検索品質 (§7-12) |
| `references/external-intelligence.md` | runtime 編: package 外 state・重複統合・独立証拠・再利用検証・昇格境界 |
| `references/external-intelligence-runtime-contract.md` | 通常runtime編: Claude Code/Codex共通request/state/output・有界検索・fail-soft・中央pointer |

リソース索引 → `references/resource-map.yaml`

### 同梱スクリプト (雛形 → 生成スキルへ展開)

生成スキルの `scripts/` には 5 本を同梱し、修正から学ぶ場合は 1 本追加する。基本の 5 本のうち lint が実在を確かめるのは 4 本。 `search_knowledge.py` (KL-003, error)・`record_usage.py` (KL-004, error)・`add_entry.py` (KL-006, warn)・`build-external-intelligence.py` (KL-008。`contract_version: 1` のとき正本との SHA-256 一致まで)。`build_index.py` を確かめる KL は無い:

- `search_knowledge.py`: Stage1+Stage2 検索
- `build_index.py`: インデックス整合性検証・自動修正
- `record_usage.py`: curated seed の検索品質記録・分析
- `add_entry.py`: version-control review 済みの著作知見、または promoted runtime 知見を curated seed へ取り込む明示工程
- `build-external-intelligence.py`: package 外 runtime state の観測・重複統合・再利用検証・明示昇格（Codex/Claude 共通）

- `record-revision.py`（`revision_learning: true` の場合）: 成果物の写しと差分。KL-009 が正本との SHA-256 一致を確かめる。

通常artifact生成は配布可能な `skill-governance-adapters` 内の中央 `build-external-intelligence-runtime.py` を使う。Harness Creator の同名 engine/adapter は後方互換用の薄い転送だけで、長い実装を持たない。

### パターン選択フロー

```
Q1: ナレッジは継続的に追加されるか？
  Yes → Q2: ソース素材が外部ファイルにあるか？
    Yes → Router-Registry型（router.json / registry.json）
    No  → Index-Search型（knowledge-index.json）
  No  → Q3: ペルソナを再現するか？
    Yes → Index-Search型 + style-genome
    No  → references/ 静的ファイルで十分（knowledge/ 不要）
```

### knowledge/ を追加する5条件

1. 外部素材依存: 議事録・動画・教材等を参照して回答する
2. ペルソナ再現: 特定人物の語り口・思想を再現する
3. 知識量: カテゴリ別に分類された知識が10件以上ある
4. 継続的蓄積: 新しい素材が追加されるたびにナレッジが増える
5. 精度優先検索: キーワード・カテゴリ・IDで的確に検索したい

利用者が出力を何度も直し、その直しの型が繰り返す場合は `with_knowledge.revision_learning` を有効にする。

## Gotchas

- **生成したスキルの同梱数**。standalone の curated seed を持つスキルでは 5 本、修正から学ぶ配線も付ける場合は 6 本。プラグインが共有 runtime を使う場合は中央の adapter を参照する。
- **`build_index.py` は lint で守られない**: 上のとおり存在を確かめる KL が無く、欠けても lint は通る。entry を足した後の整合性は `build_index.py --stats` で確かめる (`references/knowledge-construction.md`)。
- **`build-external-intelligence.py` を生成先で手直ししない**: `contract_version: 1` では KL-008 が正本との SHA-256 一致を求めるので、手直しすると lint が落ちる。直すのは正本の engine。

## Boundary

- このスキルは参照専用。knowledge/ を実際に生成するのは `run-build-skill` の責務。
- 200エントリ超の大規模ナレッジはこのガイドの適用範囲外（外部検索エンジン推奨）。
- テンプレート雛形 → `run-build-skill/templates/knowledge-skeleton/`
- lint スクリプト → `run-build-skill/scripts/lint-knowledge-loop.py`
