# skill-intake scripts

本ディレクトリの責務: `run-skill-intake` および sibling skill `run-notion-intake-publish` から呼ばれる**決定論処理を担う Python 3 スクリプト集**。LLM 判断に依存せず、入力に対して常に同じ出力を返すロジックのみを置く (Script First 原則)。macOS 標準 `/usr/bin/python3` で動作する。最終 Markdown レンダリング用の `jinja2` は plugin 配下 `vendor/python` に同梱し、JSON Schema 検証は `scripts/_jsonschema_compat.py` の標準ライブラリ fallback を使う。

実行時の P5 検査は、`phase5-purpose.schema.json` の相対参照をスキーマファイルの場所から解決し、同梱の `references/intake.schema.json` を読む。標準の Draft7Validator を使う場合は、両スキーマをそれぞれの `$id` でローカルのレジストリに登録する。2 ファイルで規則の正本を共有するため、外部参照の解決にはこの登録が必要になる。`tests/test_purpose_schema.py` は登録した Draft7Validator と実行時の判定を照合する。
レジストリを渡さずに標準の Draft7Validator を使うと URI から参照先を取得するために通信することがあるので、実行時は `_jsonschema_compat.py` で同梱ファイルだけを使う。

**配置**: 本ディレクトリ (plugin 直下 `plugins/skill-intake/scripts/`) と個別 skill 配下 (`skills/<name>/scripts/`) の 2 箇所に分かれる。データファイル `notion_limits.json` はスクリプトではない。

## カテゴリ別一覧

### Keychain 系 (1 本)

| スクリプト | サマリ |
|---|---|
| `keychain_get_secret.py` | macOS Keychain から Notion トークンを取得する唯一の経路。exit 44 で未登録を表現。 |

### Notion 系 (9 本)

| スクリプト | サマリ |
|---|---|
| `notion_http.py` | Notion REST API v1 への薄い wrapper。Notion-Version / Authorization を 1 箇所に閉じ込める。 |
| `validate-notion-ready.py` | 固定DB / config / Keychain token / 任意の read-only API 接続を一括確認し、PASS 済みなら API キー再質問を不要にする。 |
| `create_notion_database.py` | `--mode=create\|sync` で DB を作成または既存 DB を期待スキーマへ寄せる。create は `--parent-page` / `.notion-config.json#parent_page` を必須解決し、`--dry-run` で書き込まずに検証できる。設定ファイルの不備は両モードで exit 2、Keychain からトークンを取得できない場合と HTTP 401 は exit 44、通信失敗やその他の API エラーは exit 1。 |
| `verify_notion_schema.py` | 期待スキーマと現状 DB を照合し、過不足を `eval-log/notion-conflicts.json` に出力。設定ファイルや DB ID の不備は exit 2、Keychain の取得失敗と HTTP 401 は exit 44、接続失敗やその他の HTTP エラーは exit 1。 |
| `prepare_notion_assets.py` | `visuals/` を走査し SHA-256 付き `notion-manifest.json` を生成。 |
| `verify_notion_assets.py` | PNG 欠損・空ファイル・hash 不一致を MUST ゲート検証 (All-or-Nothing)。 |
| `render_notion_page.py` | `intake.json` から Notion ブロック JSON (`notion-blocks.json`) を組み立てる。 |
| `publish_notion_page.py` | Notion REST `POST /v1/pages` を実発火し、URL を返す。 |
| `smoke_notion_publish.py` | 検証用 Notion ページへの実接続 publish smoke を安全に準備/実行する。既定は非 mutation、`--execute` 時のみ更新。 |

Notion への接続・公開で使う終了コードと、テナントや Keychain の設定を確認する手順は [実行契約](../references/execution-contract.md#終了コード規約)を参照。

### 品質ゲート系 (11 本)

| スクリプト | サマリ |
|---|---|
| `validate_intake.py` | intake.json のスキーマ検証 (`handoff-contract.md` 準拠)。 |
| `validate_intake_schema.py` | intake-final-context.json (v2) の JSON Schema 検証。 |
| `check_completeness.py` | 5 軸 (出力先・情報源・共有相手・真の課題・ナレッジ資産) 充足判定。 |
| `cross_check.py` | intake.md と intake.json の整合検証。 |
| `detect_contradictions.py` | SubAgent 出力間の矛盾検出。 |
| `extract_open_questions.py` | 未解決質問の抽出。 |
| `quality_gate.py` | validate / completeness / contradictions と blocks の被覆をまとめて PASS/FAIL 判定。 |
| `measure_value_realized.py` | v2 `sections.6_five_axes_summary` と可視化数・未解決質問から正規化スコア (0-1) を post-finalize 計測。 |
| `lint_subagent_seven_layer.py` | SubAgent prompt の 7 層構造遵守を静的検査。 |
| `analyze_user_intent.py` | ユーザ入力から意図カテゴリを推定し question-bank 適用順を決める。 |
| `append_eval_log.py` | 各 phase の評価結果を `eval-log/` に追記 (構造化ログ)。 |

### 図解系 (8 本)

| スクリプト | サマリ |
|---|---|
| `select_diagram_type.py` | セクション種別から最適な図解タイプを選択。 |
| `select_diagrams_per_section.py` | セクションごとの図解配置を 1〜3 図で決定。 |
| `compose_diagram.py` | Mermaid / SVG 構文を生成 (テンプレ展開)。 |
| `validate_mermaid.py` | Mermaid 構文検証 (失敗時は再生成を最大 2 回試行)。 |
| `enforce_visualization_rules.py` | 非エンジニア対応マスト 8 ルール強制。 |
| `optimize_layout.py` | 図解レイアウト最適化 (ノード配置調整)。 |
| `render_to_svg.py` | Mermaid → SVG 変換。 |
| `render_to_image.py` | Mermaid (.mmd) → PNG (mmdc 必須) + 静的 SVG (.svg) → 同梱 PNG (`assets/cvis-*.png`) コピー配置 (不在時 cairosvg fallback、両不可は exit 3)。Notion は SVG ネイティブ表示不可。 |

### 取得・レンダリング系 (6 本)

| スクリプト | サマリ |
|---|---|
| `convert_md_to_json.py` | Phase 9 の phase 成果物の経路 (新しく実行するときの既定) で、intake.md を公開写しの intake.json へ変換する。render が書いた `intake-publication.json` を `publication` として埋め込み、`intake-request.json` から組み立て表の規則で `notion_target` を導いて原子的に書く。隣に context.json がある (context.json の経路は `build-intake-json.py`)・公開候補が intake.md と合わない・旧形式の公開候補・notion_target を導けないときは何も書かずに exit 2 で、stderr に `retry_phase=Pn` を付ける。 |
| `convert_v1_to_v2_context.py` | v1 intake.json を v2 intake-final-context.json へ変換 (後方互換 migration)。repo 保守者専用・配布除外 (`package.exclude`)。 |
| `render_v2_adapter.py` | v2 context を既存 renderer 互換形式へ正規化する adapter。repo 保守者専用・配布除外 (`package.exclude`)。 |
| `render-intake-final.py` | Phase 9 の render。`output/<hint>/context.json` (intake-final-schema.json の形) があれば Jinja2 + JSON Schema 検証で §0〜§11 完全版の intake-final.md だけを書き、schema に合わない・template が context に無い項目を読んだときは何も書かずに exit 1。context.json が無ければ (phase 成果物の経路) 各フェーズの成果物を生成元のスキーマで検査して intake-final.md・公開候補 `intake-publication.json`・`notion-manifest.json` を書き、欠けは stderr の `retry_phase=Pn`。改訂候補は `--context` と `--out` で別ファイルへ書く。 |
| `build-intake-json.py` | Phase 9 の context.json の経路で render の後に、`output/<hint>/context.json` と `interview.json`・`purpose.json`・`summary.json` から v2 の `intake.json` (`references/intake.schema.json`) を写す。validation は 3 つとも PENDING で書き、検査は `record-finalize-gates.py` が行う。写せないときは何も書かずに exit 1 で、stderr の各行に戻し先の `[Pn]` を付ける。run-intake-revise は昇格で `--revision` を付け (承認した context を正本とし、`purpose.json` と今の `question-bank.md` との照合を外す)、P4 では `--context <候補> --check` で書かずに検査だけ行う。引数の誤りは exit 2。 |
| `dry_render_notion.py` | Notion API を叩かず blocks JSON のみ生成する dry-run。 |

### self-update 系 (2 本)

`run-skill-intake` P9 は finalize で `intake.json` を生成した後、`measure_value_realized.py` を実行する。question-bank 候補は新規 producer を追加せず、既存 `update_question_bank.py --derive-from-intake <intake.json> --out <qb-candidates.json>` が `sections.10_self_updater.question_bank_additions` を正規化する。その後 `--diff <qb-candidates.json>` で無書込み preview、別承認後だけ `--apply` する。

| スクリプト | サマリ |
|---|---|
| `update_question_bank.py` | `run-skill-intake` / `run-intake-revise` が inline 起動し、question-bank.md の重複排除・dry-run preview・承認後の適用 (`--apply` / `--rollback <hint>`) を担う。 |
| `m3_deprecation_reverse_index.py` | M3 マイグレーションの非推奨項目を逆引き index 化し、`run-skill-intake` の inline 集約経路で警告。repo 保守者専用・配布除外 (`package.exclude`)。 |

### dogfooding / pipeline 系 (3 本)

| スクリプト | サマリ |
|---|---|
| `intake_publish_pipeline.py` | intake → fidelity guard → publish を結ぶ orchestration (CLI entry)。 |
| `ci_dogfooding_retest.py` | CI 上で fixtures を再走させ regression を検出。 |
| `dogfooding_regression.py` | ローカル dogfooding 結果と baseline を比較し差分を報告。 |

## 依存

- **Python 3.9 以上** (macOS 標準 `/usr/bin/python3` 可)
- **Python package**: `jinja2` は `vendor/python` に同梱済み。通常利用者の手動 `pip install` は不要。
- **Vendor 検査**: `python3 scripts/validate-plugin-vendor.py` が `"ok": true` を返すこと。
- 認証情報は必ず `keychain_get_secret.py` 経由で取得。環境変数・`.env`・コミット履歴に平文を残さない。
