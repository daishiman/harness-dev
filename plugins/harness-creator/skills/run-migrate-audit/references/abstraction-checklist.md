# 抽象化チェックリスト

候補名の決め方は SKILL.md の Key Rule 3 を参照する。変数は監査 JSON の `rationale` で提案し、生成物では本文の手順、参照文書、または専用のテンプレートに置く。

たとえば `{{PROJECT_ROOT}}` は `templates/deploy.md` に置き、brief の `goal` には「利用者が指定したプロジェクトルートで配備結果を検証できる」と書く。`description` に入る起動条件や frontmatter に転記される brief の他の値も、未展開の二重波括弧を含まない文で書く。上記のテンプレートと生成した `skills/*/SKILL.md` を分けて置けば、SKILL.md の frontmatter 検査を通せる。

## 変数で受け取る項目

| 元 | 変数化後 |
|----|----------|
| 特定プロジェクト名 (`harness`, `my-app`) | `{{PROJECT_ROOT}}` |
| 特定 kit ディレクトリ (`creator-kit/`) | `{{KIT_ROOT}}` |
| 特定組織 owner (`team-skills`) | `{{owner}}` |
| 特定ドメイン語 (`スキル`, `記事`, `画像`) | `{{domain_term}}` |
| 特定日付 | `{{date}}` (ISO YYYY-MM-DD) |
| 特定 URL ドメイン | `{{source_url}}` |

## 変数化してはいけないもの

- Claude Code 公式の予約語 (`disable-model-invocation`, `allowed-tools`, `Task`, `Hook` 名)
- 標準 CLI 名 (`git`, `python3`, `security`)
- doc/22 で固定された OS 名 (`mac`, `linux`, `windows`, `unknown`)
- source-tier の列挙値 (`article-text`, `code-verified` 等)

## 検証
`plugins/skill-governance-lint/scripts/lint-path-canonical.py` がハードコード検出を行う。
変数化が必要な箇所が見つかれば exit 1。
