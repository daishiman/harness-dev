# 変更履歴

## [Unreleased]

- Python ヘッダー検査は、行内コードや差分、フックの起動を共通の規則で読み、未知の前置きに続くスクリプトのパスも未解決として報告します。相対パスは近い基準から調べ、Git が無視する起動先も検出します。
- Python ヘッダー検査は、同じ行に複数の起動があっても原文の位置ごとに確認し、引用付きのパスや静的な `eval` も調べます。検査するファイルは、追跡済みのファイルと、Git が無視しない未追跡のファイルです。
- 全角の約物や差分記号、`timeout` などの前置きに続く Python の起動も調べ、実行場所が不明な相対パスは同じプラグイン内で一致する候補をすべて検査します。未解決や公式文書の写しに分類した候補について、台帳からの追加・削除と件数の変化を CI で知らせます。
- Python ヘッダー検査はフックやプロンプトのコマンド置換、前置き付きの起動、起動先からたどれる import も検査します。静的に追えない起動と再探索の件数が分かり、第三者の同梱ファイルを直接起動すると理由が表示されます。
- Python ヘッダー検査は、注釈や引用符の中、外部コマンドの引数、JSON・YAML の例に書かれた起動も、参照先があれば検査します。文書の中の相対パスは文書の dir から順に解き、行内コードはパスの形に引数が続くものを起動として扱います。未解決の一覧は 100 行までにして、残りを理由ごとの件数で表示します。
- CI の Python ヘッダー検査はフックやサーバーなどの起動設定をたどります。設定が指すファイルの欠落と、実行時まで特定できない起動を分けて表示し、第三者の同梱ファイルは台帳の SHA-256 と照合します。
- CI がプラグイン配下を探索し、補助モジュールや雛形の Python にもヘッダー検査を適用します。退役フックの検査器を読み込めないときは、ヘッダー違反と別の終了コードで原因を表示します。
- CI で現役のプラグインスクリプトと Python フックを自動で見つけ、メタデータの欠落を検出します。退役規約に合うフックはヘッダーなしで保持できます。
- CI のヘッダー検査は、テスト用・同梱用のディレクトリにある Python でも、退役フックの転送先、フック設定、スキルやエージェントの文書から起動されるものは検査します。同梱用ディレクトリに置けるのは登録済みの写しと、台帳で宣言した第三者のものだけです。検査件数が 0 件のときや、検査器をリポジトリの外から起動したときは、理由を出して終了コード 2 を返します。
- 検査台帳の同期検査は、CI の除外ディレクトリが検査器の認める名前に限られているか、宣言した第三者の同梱物が実在するか、対象外のファイル名を台帳に書き写していないかを確かめます。

- 構成検査では、退役日と処理が退役規約に合うフックだけを現役の公開一覧から外します。
- 構成検査では退役フックを現役の公開一覧から外します。現役フックの宣言漏れは引き続き検出します。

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
