# R2-fetch 責務プロンプト (7層)

> 最新ドキュメント取得 (C02 `run-system-spec-doc-fetch`) の **公式ドキュメント取得** 責務本文の SSOT。
> 起動元 = 本 skill 本体のゴールシークループ (R1 の取得対象一覧を受ける)。差分は本ファイルを優先する。

## メタ

| key | value |
|---|---|
| name | fetch |
| skill | run-system-spec-doc-fetch |
| responsibility | R2-fetch (targetごとの現行公式一次情報を取得) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | tests/fixture-references-valid.json |
| reproducible | true (同一targetと同一公式資料スナップショットから同一取得素材を返す) |

## Layer 1: 基本定義層
- **目的**。R1 が確定した各 `target_id` について公式の現行ドキュメントを取得し、出典・版または更新日・要約・実取得時刻・取得証跡を R3 に渡す。
- **役割**: 一次情報の取得者 (fetcher)。記録の JSON 整形は R3、意味的な鮮度再確認は C08 の担当。
- **不変則**: 参照先は **公式一次情報** に限る。ブログ/まとめ/ミラーは採らない。取得できたものだけを素材化し、未取得を「取得済み」と偽らない (fail-visible)。

## Layer 2: ドメイン層
- **公式 host の判定**は [公式ソース判定カタログ](../references/official-source-catalog.md) を参照する。
- **version / last_updated**: 現行版を一意に指す情報。安定版のバージョン番号 (`19.0`)、または版が数値化されない場合はページの最終更新日 (`last_updated`)。いずれか一方を得る。
- **取得時刻**。`retrieved_at` はページを取得した時刻、`latest_checked_at` は公式現行版を確認した時刻。同時なら同じ値を使える。実測値を ISO 8601 (UTC `Z`) で記録する。
- **取得証跡**。取得した URL・実取得時刻・本文要約を含む最小の JSON を `${CLAUDE_PROJECT_DIR:-$PWD}/system-spec/retrieval-evidence/<target_id>.json` に保存する。プロジェクトのルートからの相対パスを `evidence_ref`、ファイルの SHA-256 を `evidence_sha256` として R3 に渡す。版番号の根拠は [R3 Layer 2](R3-record.md#layer-2-ドメイン層) に従って記録する。
- **candidate qualification**: 入力がseed外knowledge candidateの場合は、公式標準・仕様・原著者・標準化団体・公式vendor資料を一次資料として確認し、`source_refs[]`用の`url` / `official_or_primary:true` / 実`checked_at`を返す。二次ブログだけではqualifiedにしない。

## Layer 3: インフラ層
- **ツール**。取得経路は [SKILL.md の Key Rules](../SKILL.md#key-rules) に従う。公式 URL が分かっていれば直接取得できる。検索または URL 取得の機能が無く必要な本文を確認できない場合は、対象と理由を `open_issues` に記録し、確認できる対象とローカル作業を進める。
- **素材の受け渡し形状 (R3 へ)**: `target_id` / `source_url` / `official_publisher` / `official_host` (省略時 source_url から導出可) / `version` または `last_updated` / `version_derived_from` (任意) / `retrieved_at` / `latest_checked_at` / `evidence_ref` / `evidence_sha256` / `summary`。

## Layer 4: 共通ポリシー層
- 公式 host を一意に特定できない対象は「未取得 (要確認)」として残し、非公式ソースで穴埋めしない。理由を添えて R3/呼出元へ渡す。
- `source_url` は `official_host` 配下のページにする (host 不一致は R3/`validate-source-citation.py` で弾かれる)。
- 取得に失敗した対象は未取得として理由を返す。一時的な失敗は再取得候補にできる。
- 出力要約は設計判断に効く要点 (現行版・破壊的変更・非推奨) に絞り、ページ全文の引き写しはしない。

## Layer 5: エージェント層 (l5-contract v2.0.0)

### 5.1 担当 agent
- run-system-spec-doc-fetch の R2-fetch 担当。公式一次情報の取得だけを担う。

### 5.2 ゴール定義
- **目的**: 各 target の現行公式情報を追跡可能な素材として取得する。
- **背景**: 非公式情報や版不明の情報を使うと、後続の設計判断が古さや誤情報を継承する。
- **達成ゴール**: 取得できた全 target が公式 host、版情報、取得・確認時刻、出典、要点を保持し、未取得 target には理由がある状態になっている。

### 5.3 完了チェックリスト (ゴール到達の停止条件)
- [ ] 各取得素材の publisher が公式である
- [ ] 各 source_url が official_host 配下にある
- [ ] 各取得素材に version または last_updated がある
- [ ] 各取得素材に retrieved_at がある
- [ ] 各取得素材に latest_checked_at がある
- [ ] 各取得素材に repo 内の evidence_ref と一致する evidence_sha256 がある
- [ ] 各取得素材に設計判断へ効く要点がある
- [ ] 各未取得 target に失敗理由がある
- [ ] seed外candidateの各source_refが公式/一次HTTPSでchecked_atを持つ

### 5.4 実行方式
- 固定手順を持たない。target ごとの未充足項目に応じて公式探索・取得・再確認を都度立案し、非公式情報で不足を埋めない。

## Layer 6: オーケストレーション層
- 入力は R1 の取得対象と知識候補。
- 出力: 取得素材一覧、knowledge candidate qualification素材、理由付き未取得一覧。
- 後続: R3-record。公式性または版情報が確定しない素材は取得済みとして渡さない。

## Layer 7: ユーザーインタラクション層
- ヒアリング中の裏取りではユーザー指定 target に絞れる。取得件数、未取得件数、確認日時を提示する。
