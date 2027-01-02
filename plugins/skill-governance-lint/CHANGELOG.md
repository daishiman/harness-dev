# 変更履歴

## [Unreleased]

- validate-frontmatter.py: `kind: agent` の context の分け方を、repo 独自の `context_isolation` (`fork` | `inherit`) で検査するようにした。Claude Code の公式の `isolation` は `worktree` だけを値に持つので、同じ key に `fork` / `inherit` を入れると公式の意味とぶつかる。
  - 旧表記の `isolation: fork|inherit` だけを持つ agent は、改名先 (`context_isolation: <値>`) を示す `warn:` を出して通す (exit 0)。ほかの plugin の agent は、この warn を見て順に移す。
  - 旧表記と `context_isolation` の併記、不正な値、どちらも無い場合は error にする。公式の `isolation: worktree` は `context_isolation` と併記できる。
  - 正本は harness-creator の `capability-manifest.schema.json#/definitions/kindAgent`。`KIND_SPECIFIC_REQUIRED` から agent の `isolation` を外した。

## 0.1.40 — 2026-12-13

- ルーブリックの同期検査で誤って古いパスを参照する問題を修正した。
- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 0.1.39 — 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 0.1.38 — 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 0.1.37 — 2026-12-13

- 派生 rubric の同期検査の説明を run-build-skill の配置へ合わせた。
- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 0.1.36 — 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。
- 既存の検査集合を対象に応じて選ぶ生成物検査に配線した。

## 0.1.35 — 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 0.1.34 — 2026-12-12

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **`scripts/lint-template-variables.py` を消した**: 起動する経路が無く、test は tmp_path の上でだけ動く試作だった。
- **`scripts/lint-manifest-contents.py`**: hook の設定例に求める hook を、消した `FileChanged`・`TaskCreated` から、残っている PreToolUse の `hook-guard-rubric.py` に替えた。
- **`scripts/lint-skill-dep-step7.py`**: docstring の設計書の path を `installers/doc/` の下に直した。

- lint-plugin-composition.py: `hooks.json` が `PLUGIN_ROOT` の path で直接呼ぶ `hooks/` の外の script も hook の入口として数える (`WIRED_HOOK_SCRIPT_RE`)。`skill-governance-adapters` の guard のように `scripts/` に置いたまま配線した入口を、未配線と誤って報告していた。
- lint-external-refs.py: `installers/` を path の root の語に加えた。設計書が `doc/` から `installers/doc/` へ移ったあと、`installers/doc/...` は `doc/` の途中の segment として読み飛ばされ、宣言の無い参照も repo に無い参照も素通りしていた。
- lint-script-frontmatter.py: 移行待ちとして検査を外していた `PENDING_FILES` を消した。対象の script はすべて frontmatter を持つので、例外の一覧は要らなくなった。
- lint-external-refs.py: repo の `scripts/` に残っていた古い写し (102 行) を消し、この plugin の版を唯一の正本にした。`skill-governance-config` の `governance-policy.json` の `linked_lints` もこちらを指す。

## 0.1.33 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.34 までの変更は 0.1.34 の節にまとめて書いた。

## 0.1.32 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.34 までの変更は 0.1.34 の節にまとめて書いた。

## 0.1.31 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.34 までの変更は 0.1.34 の節にまとめて書いた。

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
