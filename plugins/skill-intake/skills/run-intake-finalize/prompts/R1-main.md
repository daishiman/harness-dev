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
| reproducible | true (LLM 推論を呼ばない決定論処理) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- LLM 推論を呼ばずに Jinja2 / script のみで決定論的に完了させる。
- 検証 FAIL 時は [検証の流れ](../references/validation-flow.md) に従い、`retry_phase` を付けて呼び出し元へ返す。

### 1.2 倫理ガード
- 不足成果物を推測補完しない (欠落は FAIL として返す)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: Phase 1-8 の成果物を各生成元のスキーマで検査して render し、quality_gate と cross_check を通して intake.md / intake.json を生成。
- 非担当: ヒアリング、Notion 公開、図解生成。

### 2.2 ドメインルール
- intake.json は schemas/output.schema.json に適合させる。
- 実行順序は [検証の流れ](../references/validation-flow.md) に従う。

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| all-phase-outputs | resource://intake | yes | Phase 1-8 の各 JSON と承認済み summary.md |
| template-pointer | resource://run-intake-finalize/references/template-pointer.md | yes | 旧 context を再描画する Jinja2 template の場所 |
| validation-flow | resource://run-intake-finalize/references/validation-flow.md | yes | 検証順序と差し戻し先 (retry_phase) の正本 |

### 2.4 出力契約
- schema: `schemas/output.schema.json`
- 呼び出し元への返却は `intake.md` と `intake.json` のパス、`validation` の概要、終了コード。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

| id | path | when_to_read |
|---|---|---|
| template-pointer | references/template-pointer.md | 既存 context.json の再描画前 |
| validation-flow | references/validation-flow.md | 検証順序と差し戻し先を確かめるとき |

### 3.2 外部ツール / API
- `render-intake-final.py` (フェーズ成果物を描画。旧 context に限り Jinja2 で再描画)
- `convert_md_to_json.py` (intake.md → intake.json 変換。validation は PENDING)
- `record-finalize-gates.py` (決定論の検査と validation の書き戻し)

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- render 失敗 (render-intake-final.py が非 0) → intake.json は作らない。呼び出し元へ返す failures[] に where=render と retry_phase を入れる。
- record-finalize-gates.py が exit 1 → intake.json の validation.failures[].retry_phase が埋まっている。そのまま親へ返す。
- 差し戻し先は references/validation-flow.md の表に従う。

### 4.2 観測 / ロギング
- intake.json の `validation` field への書き戻しは record-finalize-gates.py が行う。

### 4.3 セキュリティ
- 個人情報・社外秘の漏出検査は quality_gate に委譲 (本責務は検証実行のみ)。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 担当 agent は置かない。本 skill を読んだ主スレッドが render・convert・検証の script を順に呼ぶ (LLM 推論なし)。

### 5.2 ゴール定義
- 目的: Phase 1-8 の全成果物を決定論的に統合し、人間可読 intake.md と機械可読 intake.json を bit-identical な再現性で生成すること。
- 背景: LLM 推論を含むと再実行で差分が出て、後段の Notion 公開・diff 監査が破綻する。検証の順序が変わると、procedure の写し込み前に quality_gate が走るなどして偽陽性/偽陰性が混入する。
- 達成ゴール: schemas/output.schema.json 準拠の intake.md / intake.json が生成され、quality_gate と cross_check が PASS、または FAIL 時に failures[].retry_phase が埋まり validation サマリが intake.json に書き戻されている状態。

### 5.3 完了チェックリスト (停止条件)
- [ ] LLM 推論を呼ばずに Jinja2 / script のみで完了している
- [ ] 成功時は `record-finalize-gates.py` が出力スキーマ適合を確認し、終了コード 0 を返した
- [ ] render・convert の後に record-finalize-gates.py を 1 回走らせた (順序入替禁止)
- [ ] FAIL 時に failures[] の各項目に retry_phase が明示されている
- [ ] 同一 Phase 1-8 入力で intake.md / intake.json が bit-identical (determinism)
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
- 並列: 並列起動禁止 (検証順序維持と atomic write 保証のため)。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- intake.md (人間可読) + intake.json (機械可読)

### 7.2 言語
- 本文: 日本語 (schema key は英語)

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

Phase 1-8 の全成果物を確認し、`render-intake-final.py` で intake-final.md と intake-publication.json を生成し、intake-final.md を intake.md にコピー後 `convert_md_to_json.py` で intake.json に変換し、続けて `record-finalize-gates.py output/<hint>/` を実行せよ。validation の書き戻しと failures[].retry_phase はこの script が行う。親へは intake.md/json パス・validation サマリ・exit code を返す。
