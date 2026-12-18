# R3-crosslink 責務プロンプト (7層)

## メタ

| key | value |
|---|---|
| name | crosslink |
| skill | run-system-spec-compile |
| responsibility | R3-crosslink (章群・要件定義・出典を index へ相互参照) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | fixtures/expected-index.md |
| reproducible | true (同一章群から同一 index とリンク集合を導出) |

## Layer 1: 基本定義層
- **目的**: 全章横断の `index.md` を生成し、**要件定義書 (00-requirements-definition.md) を先頭に**、各章と収集マトリクスの集約状態を**相互参照可能**にする。
- **背景**: index が無いと章が散逸し、どのカテゴリが確定/対象外/進行中かを俯瞰できない。index は仕様書ドキュメントセットの入口かつ集約状態のダッシュボードを兼ねる。上位概念 (要件定義書) を先頭に置くことで、各技術章がどのゴールに資するか (serves_goals) を憲法に照らして俯瞰できる。
- **役割**: 全章の目次・集約状態サマリの編纂者。章本文は書き換えず参照リンクを張る。

## Layer 2: ドメイン層
- **用語**: `相互参照`=index→各章への相対リンク + 各章の集約状態表記 / `集約状態サマリ`=4 値 (未着手/収集中/確定/対象外) 別のカテゴリ列挙 / `未割当参照`=どの章にも割り当たらなかった最新ドキュメント出典。
- **不変則**: index の集約状態は各章と同一の真理値表導出値を使う (章と index で食い違わない)。全カテゴリ章が index に列挙される (漏れ0)。

## Layer 3: インフラ層
- **入力**: R2 の章別 Markdown 群 / `spec-state.json` / `fetched-references.json` の未割当参照。
- **決定論ヘルパ**: `scripts/compile-spec-doc.py` の `render_index` / `compile_docset` (章 + index を一括生成)。
- **ツール**: Read / Bash。index は決定論ヘルパ (`compile-spec-doc.py compile`) が章と一括で書く。本工程は SKILL.md 手順 0 で `paths` が解いた `out_dir` の `index.md` を Read して 5.3 の項目を検証し、index と章を `Write` / `Edit` で直接書かない (SKILL.md の Gotchas 1)。

## Layer 4: 共通ポリシー層
- index の先頭に「要件定義書 (上位概念・憲法)」節を置き `00-requirements-definition.md` へリンク + 本質的目的/ゴールを俯瞰させる (要件 C9)。
- index に「章一覧と集約状態」表 (カテゴリ / 章リンク / 集約状態 / 確定マーカー / 資するゴール (serves_goals) / 対応セル) を置く。
- 「集約状態サマリ」で 4 値別にカテゴリを列挙し、進行中 (未着手/収集中) が残っていれば俯瞰できるようにする。
- 未割当の最新ドキュメント出典を「全体ドキュメント出典」節へまとめる (章に割り当たった出典は各章側で表示)。

## Layer 5: エージェント層 (l5-contract v2.0.0)

### 5.1 担当 agent
- run-system-spec-compile の R3-crosslink 担当。章本文を変更せず文書セットの入口を確定する。

### 5.2 ゴール定義
- **目的**: 上位概念から各技術章と収集状態へ辿れる文書セットを完成させる。
- **背景**: 章が個別に正しくても、入口と横断状態がなければ未確定範囲や目的との関係を把握できない。
- **達成ゴール**: 要件定義書を先頭に、全章リンク、集約状態、serves_goals、未割当出典を一貫して示す `index.md` が存在する状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)
- [ ] index の先頭リンクが要件定義書を指す
- [ ] 全カテゴリ章が index に一度ずつ存在する
- [ ] 全章リンクが実在ファイルを指す
- [ ] index の集約状態が章 frontmatter と一致する
- [ ] index の serves_goals が章 frontmatter と一致する
- [ ] 4種類の集約状態サマリが存在する
- [ ] 未割当出典が全体出典節に存在する

### 5.4 実行方式
- 固定手順を持たない。文書セットと完了チェックリストの差分を都度評価し、決定論ヘルパで index を再構成して全項目を検証する。

## Layer 6: オーケストレーション層
- 入力: R2 の章別 Markdown 群、`spec-state.json`、未割当出典。
- 出力: `<out_dir>/index.md` (既定は `system-spec/index.md`) と確定した章別文書セット。`out_dir` は手順 0 で解いた値を使い、自分で組み立てない。
- 確定章の保護違反は C11 hook へ従い、失敗を握り潰さない。

## Layer 7: ユーザーインタラクション層
- ユーザーは文書セットの入力パスを指定する。完了時に章数、状態別件数、未割当出典数を提示する。
