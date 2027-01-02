# Prompt: R1-deterministic-render-and-validate

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | main |
| skill | run-intake-finalize |
| responsibility | R1-deterministic-render-and-validate (1 prompt = 1 責務 = 1 agent) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | schemas/output.schema.json |
| reproducible | partial (context.json の経路で組み立て直すときは組み立て表の prompt を使う。render から先はどちらの経路も LLM 推論を呼ばない決定論処理) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- LLM を使うのは context.json の経路で組み立て直すときだけ (phase 成果物の経路は組み立てを持たない)。[組み立て表](../../../references/intake-final-source-map.yaml) が `prompt_id` を持つ entry の形を写すときと、`source_route: prompt` の entry を作るときに限り、その entry の `output_file` と `inputs` だけを読む。
- render から先は LLM 推論を呼ばずに Jinja2 / script のみで決定論的に完了させる。
- 検証 FAIL 時は [検証の流れ](../references/validation-flow.md) に従い、`retry_phase` を付けて呼び出し元へ返す。

### 1.2 倫理ガード
- 不足成果物を推測補完しない (欠落は FAIL として返す)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: Phase 1-8 の成果物から intake.md / intake.json を作り、quality_gate と cross_check を通す。経路は `output/<hint>/context.json` の有無で決まる。新しく実行するときは phase 成果物の経路が既定で、context.json の経路は同じ `output/<hint>/` に正本の context.json が既にある (以前の Phase 9 か run-intake-revise の昇格が残した) ときだけ使う。context.json の経路は正本の context.json を template で render して intake.md を、build-intake-json.py で v2 の intake.json を作る (組み立て表の通りにまとめ直すのは利用者が明示したときだけ)。phase 成果物の経路 (context.json を置かない) は各成果物を生成元のスキーマで検査して render し、convert_md_to_json.py で公開写し (`publication`) を持つ intake.json を作る。
- 非担当: ヒアリング、Notion 公開、図解生成。

### 2.2 ドメインルール
- context.json の経路の intake.json の中身は [v2 契約](../../../references/intake.schema.json) に従う。どちらの経路でも Phase 9 確定後の形は schemas/output.schema.json に従う。
- 実行順序は [検証の流れ](../references/validation-flow.md) に従う。

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| all-phase-outputs | resource://intake | yes | Phase 1-8 の各 JSON (kickoff・assumption・profile・interview・purpose・options・visuals・summary)、承認済み summary.md、各節の図解 PNG。どちらの経路も、呼び出し元が Phase 1 より前に置く intake-request.json の `notion_target` (無ければ Notion の指定なし) と、あれば前回の intake.json を使う (build と convert が notion_target を照らす)。context.json の経路はさらに正本の context.json |
| source-map | resource://skill-intake/references/intake-final-source-map.yaml | no | context.json の項目ごとの producer・phase・写し方 (context.json の経路で組み立て直すときは必須) |
| final-prompts | resource://skill-intake/references/intake-final-prompts.yaml | no | 形の違う項目を context へ写す prompt (context.json の経路で組み立て直すときは必須) |
| template-pointer | resource://run-intake-finalize/references/template-pointer.md | yes | Jinja2 template の場所 (context.json の描画に使う) |
| validation-flow | resource://run-intake-finalize/references/validation-flow.md | yes | 検証順序と差し戻し先 (retry_phase) の正本 |

### 2.4 出力契約
- schema: `schemas/output.schema.json`
- 書き出すのは `intake.md` / `intake.json`。context.json の経路では `output/<hint>/context.json` も残る (`intake-final-schema.json` の形。Phase 10 の Notion ブロックの入力)。phase 成果物の経路では、render が書く公開候補 `intake-publication.json` (intake.json の `publication` になり、Phase 10 の Notion ブロックの入力) と `notion-manifest.json` も残る。
- 呼び出し元への返却は `intake.md` と `intake.json` のパス、`validation` の概要、終了コード。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

path はこの skill の dir から見た相対 path。

| id | path | when_to_read |
|---|---|---|
| source-map | ../../references/intake-final-source-map.yaml | context.json を組み立て直すとき |
| final-prompts | ../../references/intake-final-prompts.yaml | 組み立て表が prompt_id を指すとき |
| template-pointer | references/template-pointer.md | context.json の render 前 |
| validation-flow | references/validation-flow.md | 検証順序と差し戻し先を確かめるとき |
| intake-schema | ../../references/intake.schema.json | intake.json の中身 (v2 契約) を確かめるとき |

### 3.2 外部ツール / API
- `render-intake-final.py` (`output/<hint>/context.json` があればそれだけを読む Jinja2 render。schema に合わない、または `notion_target` が前回の intake.json と違うときは何も書かずに exit 1。通れば intake-final.md だけを書く (公開候補は書かない)。無ければフェーズ成果物を描画して intake-final.md・公開候補 intake-publication.json・notion-manifest.json を書き、欠けは stderr の `retry_phase=Pn`)
- `build-intake-json.py` (context.json の経路。context.json・interview.json・purpose.json・summary.json と、あれば intake-request.json・前回の intake.json から v2 の intake.json を写す。validation は PENDING。写せないときは何も書かずに exit 1 で、stderr の `[Pn]` が retry_phase)
- `convert_md_to_json.py` (phase 成果物の経路。intake.md → intake.json 変換で、公開候補を `publication` として埋め込み、intake-request.json から組み立て表の規則で `notion_target` を導いて原子的に書く。validation は PENDING。隣に context.json がある・公開候補が intake.md と合わない・旧形式の公開候補・notion_target を導けないときは何も書かずに exit 2 で、stderr の `retry_phase=Pn`)
- `record-finalize-gates.py` (決定論の検査と validation の書き戻し。v2 でも `publication` を持つ公開写しでもない intake.json (`legacy_publication` だけの旧形式を含む) と、隣に context.json がある公開写しは exit 2 で拒む。公開写しの `publication.markdown_sha256` が intake.md と合わないとき、または `publication` が今の phase 成果物から組み直した公開候補と違うときは render を FAIL にする)

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- 組み立て直すときに組み立て表の `output_file` が無い → 推測で埋めない。既存の context.json を書き換えず、その entry の `phase` を retry_phase にして failures[] (where=collect) で返す。
- render の入力検査が失敗したら intake.json の生成へ進まず、where=render と retry_phase を返す。phase 成果物の経路は stderr の `retry_phase=Pn`、context.json の経路は references/validation-flow.md の表に従う。描画または公開候補の再組み立てが「同梱スキーマの不備」で exit 2 になった場合は、その診断を返して停止し、配布物の確認を案内する。
- build 失敗 (build-intake-json.py が exit 1) → intake.json は書かれていない。gates を走らせず、failures[] に where=build と stderr の `[Pn]` を retry_phase として入れて返す。
- convert 失敗 (convert_md_to_json.py が exit 2) → intake.json は書き換えられていない。gates を走らせず、failures[] に where=convert と stderr の `retry_phase=Pn` を入れて返す。
- record-finalize-gates.py が exit 1 → intake.json の validation.failures[].retry_phase が埋まっている。そのまま親へ返す。
- 差し戻し先は references/validation-flow.md の表に従う。

### 4.2 観測 / ロギング
- intake.json の `validation` field への書き戻しは record-finalize-gates.py が行う。

### 4.3 セキュリティ
- 個人情報・社外秘の漏出検査は quality_gate に委譲 (本責務は検証実行のみ)。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 担当 agent は置かない。本 skill を読んだ主スレッドが、context.json の経路では正本の context.json (利用者が明示したときだけ組み立て直す) で render・build・検証の script を、phase 成果物の経路では render・convert・検証の script を順に呼ぶ (render から先は LLM 推論なし)。

### 5.2 ゴール定義
- 目的・背景・達成ゴールの正本は [SKILL.md のゴールシーク実行](../SKILL.md#ゴールシーク実行) の Goal と Why で、ここでは繰り返さない。
- R1 だけの差分: 主スレッドは Goal に届いたかを 5.3 のチェックリストで確かめる。届かないときは欠けを推測で埋めず、retry_phase を付けて呼び出し元へ返す。

### 5.3 完了チェックリスト (停止条件)
- [ ] context.json の経路では正本の `output/<hint>/context.json` を入力にした (組み立て直したときは退避を取ってから置き換えた)。phase 成果物の経路では各 JSON・承認済み summary.md・図解 PNG がそろっている (どちらも欠けは推測で埋めず FAIL で返した)
- [ ] render から先は LLM 推論を呼ばずに Jinja2 / script のみで完了している
- [ ] 成功時は `record-finalize-gates.py` が出力スキーマ適合を確認し、終了コード 0 を返した
- [ ] render・build (phase 成果物の経路は render・convert) が 0 で終わった後に record-finalize-gates.py を 1 回走らせた (順序入替禁止)
- [ ] FAIL 時に failures[] の各項目に retry_phase が明示されている
- [ ] 同一の入力 (context.json か Phase 1-8 の成果物) から intake.md / intake.json が bit-identical (determinism)
- [ ] 不足成果物を推測補完していない (欠落は FAIL として返している)
- [ ] `intake.json.validation` の `render` / `quality_gate` / `cross_check` が PASS か FAIL になっている (PENDING が残っていない)

### 5.4 実行方式
- 1 試行中の起動回数は [SKILL.md の Gotchas](../SKILL.md#gotchas) に従う。検査結果を呼び出し元へ返す。

## Layer 6: オーケストレーション層

### 6.1 上位 skill との接続
- 呼び出し元: `run-skill-intake` の Phase 9 (render)
- 後続 phase: `run-notion-intake-publish` (Notion 公開)

### 6.2 ハンドオフ / 並列性
- 終了コード 0 の場合に intake.md / intake.json を後続 (run-notion-intake-publish) の入力に渡す。
- 並列: 並列起動禁止 (検証順序を保ち、build・convert・record-finalize-gates.py が intake.json を原子的に書く前提を崩さないため)。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- intake.md (人間可読) + intake.json (機械可読)

### 7.2 言語
- 本文: 日本語 (schema key は英語)

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

render または公開候補の再組み立てで「同梱スキーマの不備」の exit 2 が出たら、診断と配布物の確認を案内して停止せよ。以下の `retry_phase` は入力不備に適用する。

Phase 1-8 の全成果物を確認せよ。経路は次の条件で選べ: `output/<hint>/` に正本の context.json が既にあれば context.json の経路、無ければ phase 成果物の経路 (新しく実行するときの既定)。context.json を新しく組み立てて経路を切り替えてはならない。context.json の経路では既存の context.json をそのまま使え。組み立て直すのは利用者が明示したときだけで、そのときは先に context.json を `backup-reassemble-<UTC 時刻>/` へ写し、[組み立て表](../../../references/intake-final-source-map.yaml) の上から順にすべての entry がそろってから置き換えよ。`output_file` が無い entry があれば推測で埋めず、既存の context.json を書き換えずに、その entry の `phase` を retry_phase にして返せ。続けて `render-intake-final.py output/<hint>` で intake-final.md だけを生成し intake.md へ写した後、`build-intake-json.py output/<hint>/` で intake.json を書け。build が exit 1 なら gates を走らせず、stderr の `[Pn]` を retry_phase にして返せ。phase 成果物の経路 (context.json を置かない) では、`render-intake-final.py output/<hint>` で intake-final.md と intake-publication.json を生成し (失敗したら stderr の `retry_phase=Pn` を返せ)、intake-final.md を intake.md にコピー後 `convert_md_to_json.py output/<hint>/intake.md output/<hint>/intake.json` で intake.json に変換せよ。convert が exit 2 なら gates を走らせず、stderr の `retry_phase=Pn` を返せ。build か convert が 0 で終わったときだけ、続けて `record-finalize-gates.py output/<hint>/` を実行せよ。validation の書き戻しと failures[].retry_phase はこの script が行う。親へは intake.md/json パス・validation サマリ・exit code を返す。
