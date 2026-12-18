# Abstraction Contract — run-notion-intake-publish

本 skill は **Notion** 専用の公開 / 再公開 wrapper (初回は create、再公開は update 専用) だが、
別 sink (Confluence / DocBase / Backlog Wiki 等) に量産流用できるよう、以下の変数を
差し替え点として定義する。

| 変数 | 既定値 | 用途 |
|---|---|---|
| `sink_pipeline_script` | `$PLUGIN_ROOT/scripts/intake_publish_pipeline.py` | verify_assets → render → fidelity_guard → quality_gate → publish の単一発火点 |
| `verify_schema_script` | `$PLUGIN_ROOT/scripts/verify_notion_schema.py` | 公開先 DB / space のスキーマ整合検査 (SKILL.md の接続検査) |
| `verify_assets_script` | `$PLUGIN_ROOT/scripts/verify_notion_assets.py` | All-or-Nothing アセット検査 (pipeline の最初の段 verify_assets が呼ぶ) |
| `secret_keychain_label` | `notion-api-key.<keychain-prefix>` (account は `<keychain-prefix>`) | Keychain の service 名 (sink ごとに 1 つ)。環境変数 `INTAKE_KEYCHAIN_SERVICE`・`INTAKE_KEYCHAIN_ACCOUNT` か、`.notion-config.json` の `keychain_service`・`keychain_account` で上書きできる (環境変数が先。`scripts/keychain_get_secret.py`) |
| `manifest_filename` | `notion-manifest.json` | sink 別アセット manifest 名 |
| `intake_filename` | `intake.json` | `run-skill-intake` が作る正本ファイル名 (固定)。quality_gate と publish の入力。公開写し (`publication` か `legacy_publication` を持つ) なら render と fidelity の入力も兼ねる |
| `context_filename` | `context.json` | Phase 9 が組み立てる render と fidelity の入力 (intake.json の隣に置く)。intake.json が公開写しなら読まない |
| `output_dir_pattern` | `output/<hint>/` | 入出力ルート (hint = skill-name slug) |
| `on_schema_conflict` | `skip-warn` | DB スキーマ差分時の挙動 ∈ {`skip-warn` (既定。差分を `eval-log/notion-conflicts.json` に書いて exit 0), `fail-stop` (blocking な差分で exit 1), `overwrite` (今は skip-warn と同じ動作で、DB は書き換えない)} |

## 流用時のチェックリスト

1. `sink_pipeline_script` 側で render/quality/publish を 1 プロセスに束ねたか
   (本 skill は責務を分割しない契約のため、複数 script 呼びは禁止)。
2. Secret は環境変数で渡さず Keychain helper 経由で取るか。
3. `verify_*_script` が exit !=0 で publish の前に止まるか。
4. `manifest_filename` 等を output_contract に書いたか。
