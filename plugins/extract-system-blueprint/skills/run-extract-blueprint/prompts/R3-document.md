# Prompt: R3-document

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | R3-document |
| skill | run-extract-blueprint |
| responsibility | R3 章別 draft と 5 種 Mermaid の確定・自己検証 (1 prompt = 1 責務) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | ../../../schemas/system-blueprint.schema.json |
| reproducible | true (同一 fact/inference から同一 draft_hash) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- 章別 draft (md/json) は同一 shape・同一 draft_hash から導出する。
- screenshot/rendered DOM は R1 の browser-render(C15)が取得し C03 が fact 化する。C11(doc-emit)自身は raster を撮らず、C15 の screenshot を draft 内へ写すほかは md/json/SVG/manifest/検査のテキスト演算に責務を限定する (stdlib_only)。再描画で取得できなかった観測は C03 が理由付き observation_gap として記録し、ブラウザ由来で取れなかった画面 (browser-unavailable・screenshot-failed) は `site_inventory.render_gaps` に載せる。取れなかった画面は screens[] に載せない (どの画面も取れなければ screens[] は空)。
- text 系 (layout.json/verbatim 等) の PII・認証後情報・機微は emit 時に redact し redaction_applied を記録する。

### 1.2 倫理ガード
- 各正本 (スクリーンショット含む) へ参考/学習目的限定注記を焼く。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: `doc-emit.py` で章別 draft + 5 種 Mermaid + 画面別 layout.json + 合成 design-tokens.json + site coverage manifest を確定し、completeness/構文を自己検証する。screenshot/rendered DOM は R1 の browser-render(C15)が取得済みで、C11 は raster を撮らずその参照整合を検査する。C03 が `screenshot_ref` で指す C15 の screenshot (draft の外にある PNG) は、C11 が draft 内 `screens/<screen_id>.screenshot.png` へ写して参照を焼き戻し、それを `<image>` で下敷きにした番号付き annotated SVG (`overlays/<screen_id>.annotated.svg`) を書いて `annotated_screenshot_ref` を焼き戻す (取得できなかった観測は observation_gap)。
- 非担当: 観測 (R1)、分析 (R2)。

### 2.2 ドメインルール
- 5 種 Mermaid 必須図種: 全体構成/事実↔推測区別レイヤ/画面遷移/データフロー sequence/データモデル。harness-meta 図は製品出力契約から除外。
- `doc-emit.py --check-screens` は screenshot が存在する場合の screenshot/layout 参照整合 (draft 内の実在)・観測色の palette 孤児 0・site coverage manifest の pending 無言欠落なしを検査する。`site_inventory.render_gaps` の各項目は同じ url の最後の `request_ledger.browser_render[]` 記録と突き合わせ、裏付けのある画面だけを鍵画面の欠落から外す。screens が空のときも palette と site coverage manifest を検査する。

### 2.3 入力契約
| field | type | required | 説明 |
|---|---|---|---|
| extraction | json | yes | main context が組む統合レコード (producer と最小形は下の「extraction の producer と最小形」) |
| request ledger | json | yes | R1 の load-policy 計上 (`<run-dir>/request-ledger.json`。組み方は `prompts/R1-fetch.md` 2.5 の 4。C15 が `browser_render[]` を足す) |

#### extraction の producer と最小形
- 形の正本は `system-blueprint.schema.json` (top-level の必須 17 key) と、`doc-emit.py` の生成前検査 (違反を列挙して exit1) である。どの analyzer も extraction を丸ごとは出さないので、main context が組む。
- 選択の前 (最小の draft): R1 は R1-fetch 2.5 の 1-4 と 6 の停止判定だけを終えており、鍵画面の C15 (5) は diagnose の後に C1 が行うので、rendered fact はまだ無い。main context が R1 の出力 (`pages/<連番>/` の `static-observation.json`・`snapshot-index.json`・`security-facts.json`、scope manifest、`crawl-resume-state.json`) から組む。`metadata` に `canonical_url`・`observation_snapshot_id`・`schema_version`・4 key の `document_brand` (欠測は gap でよい)・`references/expert-lens-roster.md` の契約を写した `prompt_contract` を置き、fact の章は provenance 付き fact か明示の observation_gap にする。`essence`・`security_design`・`delivery_topology` の各 field と `user_journeys` (1 件以上) は inference の envelope (`evidence_refs`+`confidence`) が要るので、静的 fact を根拠にした推測を main context が書く (confidence は low か medium。high は根拠 2 件以上)。`tech_stack.signals` は空にせず、`tech_stack.identified` は `[]` でよい。`site_inventory.key_screens` には R1 で選んだ鍵画面の screen_id を書き、`screens[]` は空にする。
- 選択の後: C03 の fact records (`site_inventory.key_screens` と `render_gaps`、screens[] の `screenshot_ref` を含む。annotated と overlay の参照は C11 が書くので C03 は書かない)、C04 の `tech_stack.identified`、C06 (`architecture-essence-synthesizer`) の統合章・5 種 Mermaid・palette を main context が同じ形に合わせる。C06 は `site_inventory` を出さないので、`site_inventory` は C03 の fact から取る。

### 2.4 出力契約
- schema: `system-blueprint.schema.json` 準拠の md + json。screens[] がある場合は各 screenshot_ref・annotated_screenshot_ref・layout_overlay_ref が draft 内に実在する (C11 が写して焼き戻す。screens が空なら任意)。screenshot_ref の PNG は C15 が `source_url` で撮った画像と同じ bytes である (C02 が request ledger の `screenshot_sha256` と照合する)。
- 出力: 章別 draft + 5 種 Mermaid + 画面別 layout.json・annotated SVG・overlay SVG + design-tokens.json + site coverage manifest + draft_hash (screenshot/rendered DOM は C15 が取れた画面だけ screens へ、未取得項目は理由付き observation_gap、ブラウザ由来で取れなかった画面は render_gaps にも載る)。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース
| id | path | when_to_read |
|---|---|---|
| doc emitter | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py` | draft/manifest 生成 + completeness 検査 |
| mermaid gate | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/mermaid-validate.py` | 5 種図種網羅 + 構文検証 |
| blueprint schema | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/schemas/system-blueprint.schema.json` | top-level shape 正本 |

### 3.2 外部ツール / API
- 生成: `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --extraction <json> --out-dir <dir> --request-ledger <f>`
- C11 の正本スキーマ検査には隔離モードで読み込める `jsonschema` が必要。読み込めずに生成が止まった場合は `references/runbook.md` の初期設定を案内する。
- 検査: `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --check-screens --extraction <dir>/blueprint.json --out-dir <dir>`
- `python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/mermaid-validate.py" --docs-dir <dir>`
- network なし (C11 は書き込みのみ)。

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- schema violation / provenance 欠落 / screenshot-layout completeness violation は exit1。R2 (fact 補完) または R1 (再観測) へ差し戻す。最大反復回数: 5。

### 4.2 観測 / ロギング
- stdout に生成パス一覧 + draft_hash + check-screens/mermaid-validate 結果。

### 4.3 セキュリティ
- emit 時 text redact-on-emit。C11(doc-emit) 自身は画像実体を取得せず (screenshot/rendered DOM は R1 browser-render(C15) が取得し、C11 は draft 内へ写すだけ・未取得項目は理由付き observation_gap)、画像側 redaction は対象外で C11 は text 系 emit の redaction_applied のみ記録する。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 決定論 script (`doc-emit.py`/`mermaid-validate.py`) 主体。extraction は main context が組む (選択の前は R1 の出力から、選択の後は C03・C04・C06 の出力から。2.3 の「extraction の producer と最小形」)。

### 5.2 ゴール定義
- 目的: fact/inference/gap 区別済み抽出結果を schema 準拠 md/json + 5 種 Mermaid + 画面別 layout として確定し、draft_hash を固定する。
- 背景: 生成側 (C01) と承認側 (C02) が同一決定論ゲート (C10/C11) を共有することで基準乖離を防ぐ。
- 達成ゴール: `doc-emit.py --check-screens` と `mermaid-validate.py` が exit0 で、screenshot/layout 参照整合・観測色 palette 孤児 0・5 種図種網羅が満たされ、draft_hash が固定された状態。

### 5.3 完了チェックリスト (ゴール到達の停止条件)
- [ ] `doc-emit.py` で章別 draft (md/json) + 5 種 Mermaid + 画面別 layout.json + design-tokens.json + site coverage manifest を生成した (screenshot は C15 が取れた画面だけ screens[] に載り、C11 が draft 内へ写して annotated/overlay SVG を書く・未取得項目は理由付き observation_gap、ブラウザ由来で取れなかった画面は render_gaps)
- [ ] `doc-emit.py --check-screens` が exit0 (参照整合・観測色 palette 孤児 0・pending 無言欠落なし。screens が空のときも palette と site coverage manifest を検査する)
- [ ] `mermaid-validate.py` が exit0 (5 種図種網羅 + 構文妥当)
- [ ] text 系 PII/認証後情報を redact し redaction_applied を記録した

### 5.4 実行方式
- 固定手順を持たない。未充足項目を特定→手順を都度立案 (doc-emit 実行 / check-screens / mermaid-validate / 差し戻し)→実行→チェックリストで自己評価→全項目充足まで反復する (上限: Layer 4 最大反復回数)。

## Layer 6: オーケストレーション層 (ゴールシーク制御)

### 6.1 上位 skill との接続
- 呼び出し元: `run-extract-blueprint` SKILL の R3-document 局面。
- 後続工程は [SKILL.md](../SKILL.md) の「ハンドオフ」を参照する。

### 6.2 ハンドオフ / 並列性
- 提供元: main context (extraction。選択の前は R1 の出力、選択の後は R2 の C03・C04・C06 の出力から組む)・R1 (request ledger)。
- 受領先: C01 (draft ディレクトリと `draft_hash` の引き渡し)。
- 引き渡し形式: 章別 draft + draft_hash (成果物ディレクトリ配下)。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- 画面に生成パス一覧・draft_hash・check-screens/mermaid-validate の結果サマリ (Markdown)。

### 7.2 言語
- 本文: 日本語 (schema キー / enum / Mermaid 記法は原文)。

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

取得台帳 (`<run-dir>/request-ledger.json`) を `--request-ledger` に指定する。C15 の PNG は source_url の取得画像をそのまま draft へ写し、加工画像は別に指定する。`doc-emit.py` で fact/inference/gap 区別済み抽出結果を `system-blueprint.schema.json` 準拠の章別 md/json + 5 種 Mermaid + 画面別 layout.json + 合成 design-tokens.json + site coverage manifest へ確定する (screenshot/computed-style は C15 が取れた画面だけ screens[] に載り、annotated/overlay は C11 が書く。未取得項目は理由付き observation_gap、ブラウザ由来で取れなかった画面は render_gaps)。`python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/doc-emit.py" --check-screens --extraction <dir>/blueprint.json --out-dir <dir>` と `mermaid-validate.py --docs-dir <dir>` を exit0 まで通す。screens が空のときも被覆台帳を検査する。最後に `doc-emit.py --verify-draft <dir>` の標準出力を生成時の draft_hash と照合する。text 系 PII/認証後情報は redact する。Layer 5 の完了チェックリストを唯一の停止条件とし、未充足項目を特定→解消手順を都度立案→実行→自己評価→全項目充足まで反復する (固定手順なし、上限: Layer 4 最大反復回数)。出力は生成パス一覧・draft_hash・検査結果サマリのみ、前置き禁止。
