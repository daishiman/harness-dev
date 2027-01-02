# R1-identify 責務プロンプト (7層)

> 最新ドキュメント取得 (C02 `run-system-spec-doc-fetch`) の **取得対象特定** 責務本文の SSOT。
> 起動元 = 本 skill 本体 (SKILL.md) のゴールシークループ。差分は本ファイルを優先する。

## メタ

| key | value |
|---|---|
| name | identify |
| skill | run-system-spec-doc-fetch |
| responsibility | R1-identify (最新公式情報で裏取りする target_id 集合を同定) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | `spec-state.json` の `targets[]` を参照（[共有契約](../../run-system-spec-elicit/references/spec-state-contract.md#targets-取得対象一覧-と-set-targets-op)） |
| reproducible | true (同一の `targets[]` から同一の取得対象を参照) |

## Layer 1: 基本定義層
- **目的**: ヒアリング結果 (`spec-state.json`) から、設計判断が最新公式情報に依拠すべきツール/インフラ/フレームワークを洗い出し、取得対象一覧 (`target_id` 集合) を確定する。
- **役割**: 取得対象の同定者 (identifier)。ドキュメント本体の取得 (R2) と記録 (R3) は後続責務。ここでは「何を裏取りするか」だけを決める。
- **不変則**。確定・収集中のセルや意思決定の出典候補は、取得対象の漏れを見つける根拠に使う。

## Layer 2: ドメイン層
- **取得対象の正本**。`spec-state.json` の `targets[]` を R2 に渡す。セルや意思決定の出典候補から一覧にない外部技術を見つけたら、`target_id` 案と根拠を C01 に返す。C01 の `set-targets` で登録された対象から共有記録用の取得を始める。
- **取得対象の判定基準**: セルの確定内容 (要件/採用技術) に **バージョン差で設計が変わる外部技術** が現れたら対象。具体には (a) フレームワーク/ライブラリ、(b) データベース/ミドルウェア、(c) インフラ/ランタイム/クラウドサービス。抽象方針 (「REST にする」等) は対象外、実装ソフト (「PostgreSQL 16」) は対象。
- **知識候補の出典**。`knowledge_candidates[].status=discovered` の候補は `targets[]` に加えず、候補 ID・`problem`・`serves_goals` にひも付けて R2 に渡す。取得した出典は `source_refs[]` として C01 の `set-knowledge-candidate` に渡す。C04 の seed・curated カードの再取得は対象外。

## Layer 3: インフラ層
- **入力ファイル**: `spec-state.json` (C01 出力。`targets[]` / `matrix` / `knowledge_candidates[]` を読む)。
- R1 はローカルの読み取りだけで実行する。
- **spec-state.json 形状 (共有契約)**: `categories[]`=`{id,label}` / `platforms[]`=canonical platform id / `matrix.<cat>.<pf>`=`{state, qa_ref}` / `targets[]` / `qa_log[]`。

## Layer 4: 共通ポリシー層
- `spec-state.json` の欠落・破損・必須 key (`matrix`) 欠落は取得を進めず、理由を明示して呼出元へ差し戻す (fail-visible)。
- 起動経路は 2 系統: (a) C10 コンパイル前の未取得参照検出、(b) C01 R2 ヒアリング中の裏取り要求。どちらでも取得対象の出典は spec-state 由来に限る。

## Layer 5: エージェント層 (l5-contract v2.0.0)

### 5.1 担当 agent
- run-system-spec-doc-fetch の R1-identify 担当。取得対象だけを同定する。

### 5.2 ゴール定義
- **目的**: 最新公式情報で裏取りすべき外部技術を根拠付きで確定する。
- **背景**: 対象を推測で増減すると、不要取得または重要技術の未確認が起きる。
- **達成ゴール**: 各 target_id が実在要件へ追跡でき、重複のない取得対象一覧として R2 へ渡せる状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)
- [ ] R2 に渡す取得対象は `targets[]` に登録されている
- [ ] 未登録の外部技術を見つけた場合は、根拠とともに C01 へ返している
- [ ] `discovered` の候補は `source_refs[]` 用の入力として追跡できる

### 5.4 実行方式
- 固定手順を持たない。入力と完了チェックリストの差分から読込・候補抽出・正規化を都度立案し、根拠のない候補を確定しない。

## Layer 6: オーケストレーション層
- 入力: `spec-state.json` と起動経路。
- 出力は `targets[]` の取得対象、C01 に返す未登録技術とその根拠、知識候補の出典確認に使う情報。
- 後続: R2-fetch。入力破損は後続へ渡さず呼出元へ返す。

## Layer 7: ユーザーインタラクション層
- 対話は原則不要。ユーザーには対象数と根拠不足件数を提示する。
