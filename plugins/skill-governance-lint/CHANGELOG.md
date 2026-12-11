# 変更履歴

## [Unreleased]

- validate-frontmatter.py: `kind: agent` の context の分け方を、repo 独自の `context_isolation` (`fork` | `inherit`) で検査するようにした。Claude Code の公式の `isolation` は `worktree` だけを値に持つので、同じ key に `fork` / `inherit` を入れると公式の意味とぶつかる。
  - 旧表記の `isolation: fork|inherit` だけを持つ agent は、改名先 (`context_isolation: <値>`) を示す `warn:` を出して通す (exit 0)。ほかの plugin の agent は、この warn を見て順に移す。
  - 旧表記と `context_isolation` の併記、不正な値、どちらも無い場合は error にする。公式の `isolation: worktree` は `context_isolation` と併記できる。
  - 正本は harness-creator の `capability-manifest.schema.json#/definitions/kindAgent`。`KIND_SPECIFIC_REQUIRED` から agent の `isolation` を外した。

## 0.1.30 — 2026-12-11

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.29 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.28 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.27 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.26 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.25 — 2026-11-14

- lint-skill-description.py に `--skill DIR|SKILL.md` を足した。run-build-skill Step 4 は生成した skill だけを検査し、同じ plugin の既存 skill の違反で新規 build が止まらなくなる。指定した path に SKILL.md が無ければ違反として返す。
- lint-plugin-composition.py の docstring の例示を、削除済みの名前から現存する名前に替えた。
- lint-script-frontmatter.py から、削除済み script への参照を外した。

## 0.1.24 — 2026-11-02

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.23 — 2026-11-02

- JSON形式のplugin-composition.yamlも既存の部品・依存・公開面・版の検査へ接続する。JSON破損・型不正は拒否する。
- 元作業ツリーの旧採番メモはdocs/branch-publicationのsource snapshotへ保持する。
