# knowledge-skeleton テンプレート

生成スキルにレビュー済みの curated seed (`knowledge/`) を追加する際に使用する雛形。runtime 観測は `build-external-intelligence.py` が package 外へ保存する。

## パターン別使い分け

| パターン | 適用場面 | 使うファイル |
|---------|---------|------------|
| Index-Search型 | ペルソナ再現・固定ナレッジ・テーマ別分類 | `index-search/` 配下 + `scripts/` |
| Router-Registry型 | 継続的な知識同期・外部ファイルからの随時抽出 | `router-registry/` 配下 + `scripts/` |

詳細な選択フロー → `ref-knowledge-loop` スキルの SKILL.md を参照。

## 配置するファイルの索引

### Index-Search型

```
{skill}/knowledge/
├── knowledge-index.json          ← index-search/knowledge/knowledge-index.json を元に生成
└── knowledge-{category}.json     ← index-search/knowledge/knowledge-{{category}}.json を元に生成
{skill}/scripts/
├── search_knowledge.py           ← scripts/search_knowledge.py をコピー
├── build_index.py                ← scripts/build_index.py をコピー
├── record_usage.py               ← scripts/record_usage.py をコピー (§12 活用ログ・分析)
├── add_entry.py                  ← scripts/add_entry.py をコピー (promoted 知見の seed 取り込み)
└── build-external-intelligence.py      ← skill-governance-adapters の正本をコピー (runtime state は package 外)
```

### Router-Registry型

```
{skill}/knowledge/
├── router.json                   ← router-registry/knowledge/router.json を元に生成
├── schema.json                   ← router-registry/knowledge/schema.json をコピー
├── registry.json                 ← router-registry/knowledge/registry.json をコピー
└── {category}-{subtopic}.json    ← 手動作成
{skill}/scripts/
├── search_knowledge.py           ← scripts/search_knowledge.py をコピー
├── build_index.py                ← scripts/build_index.py をコピー
├── record_usage.py               ← scripts/record_usage.py をコピー (§12 活用ログ・分析)
├── add_entry.py                  ← scripts/add_entry.py をコピー (promoted 知見の seed 取り込み)
└── build-external-intelligence.py      ← skill-governance-adapters の正本をコピー (runtime state は package 外)
```

`with_knowledge.revision_learning: true` の場合は [修正から学ぶ節](revision-learning.md) を SKILL.md に加え、harness-creator の `scripts/record-revision.py` をバイト一致で同梱する。既定の節と `localization.revision_learning` の `{{skill_name}}` は生成するスキル名に置き換わる。生成された空の索引には、検査前にレビュー済みの初期知見を用意する。

## 変数の置換ルール

`{{...}}` 変数は生成スキルのコンテキストに応じて実際の値に置換する。

| 変数 | 説明 |
|------|------|
| `{{CATEGORY_ID}}` | カテゴリの英語ID (例: mindset, cases)。ファイル名 `knowledge-{{category}}.json` の `{{category}}` も同じ値に置換する |
| `{{CATEGORY_LABEL}}` | カテゴリの日本語名 |
| `{{CATEGORY_DESCRIPTION}}` / `{{SOURCE_NOTE}}` | カテゴリの説明と、素材の出所の注記 |
| `{{OUTPUT_DIR}}` | 成果物出力先ディレクトリパス |
| `{{YYYY-MM-DD}}` | 作成日 |
| `{{TITLE_n}}` `{{INTENT_n}}` `{{BACKGROUND_n}}` `{{MESSAGE_n}}` `{{HOW_TO_USE_n}}` | n 番目のエントリの本文 (雛形は n=1〜3 の例示。エントリ数は素材に合わせて増減する) |
| `{{SOURCE_FILE_n}}` `{{SOURCE_TYPE_n}}` `{{DATE_n}}` `{{SECTION_n}}` | n 番目のエントリの出典 (ファイルパス・種別・日付・節) |
| `{{KWn}}` `{{GLOBAL_KWn}}` `{{KEYWORD}}` `{{TAGn}}` | 検索語 (エントリの keywords・カテゴリの keywords_global・index の global_keywords の見出し・router の tags) |
| `{{TERM}}` / `{{SYNONYMn}}` | index の synonyms の見出し語と同義語 |
| `{{SUBTOPIC}}` / `{{SUBTOPIC_DESCRIPTION}}` | Router-Registry型のサブトピック ID (ファイル名 `{{CATEGORY_ID}}-{{SUBTOPIC}}.json`) と説明 |
| `{{PHASE_KEY}}` / `{{ISSUE_KEYWORD}}` | router の `quick_lookup.by_phase` / `by_issue` の見出し |

## lint

```
python3 run-build-skill/scripts/lint-knowledge-loop.py {skill_dir}
python3 run-build-skill/scripts/lint-knowledge-loop.py {skill_dir} --strict
```

`knowledge/usage-log.jsonl` は curated seed の検索品質だけを測る。未検証の観測・類似統合・再利用・昇格を別実装へ二重記録せず、`build-external-intelligence.py` の event log を唯一の正本にする。
