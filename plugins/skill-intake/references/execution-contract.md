---
name: execution-contract
description: scripts/*.py 実行の正本契約。Claude Code / Codex / 手動 CLI / Bash hook の 4 経路で同一スクリプトが動くための前提・引数・終了コード規約。
type: reference
---

# 実行環境契約 (Execution Contract)

同梱スクリプトは `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/<name>.py" ...` の形で呼び出す。SubAgent も呼び出し元スキルの Runtime root contract に従って plugin root を解決する。

## 前提条件

| 項目 | 要件 |
|---|---|
| Python 3 | macOS 標準 `/usr/bin/python3` (3.9 以上) で動作 |
| OS | macOS (Keychain 経由のため; 他 OS は `keychain_get_secret.py` 差し替え必須) |
| cwd | 成果物の相対パスは project root (`${CLAUDE_PROJECT_DIR:-$PWD}`) 基準。スクリプトは解決済みの plugin root から呼び出す |
| 依存 | Python 3.9 以上 + `jsonschema` / `jinja2` |
| トークン | macOS Keychain (service=`notion-api-key.<keychain-prefix>`, account=`<keychain-prefix>`) のみ。`.env` / 環境変数経由禁止 |

## 実行経路マトリクス

| 経路 | 起動方法 | コマンド例 |
|---|---|---|
| Claude Code (Bash ツール) | agent の `allowed-tools: Bash` から | `python3 "$CLAUDE_PLUGIN_ROOT/scripts/quality_gate.py" output/foo/intake.json` |
| Claude Code (`!` プレフィックス) | ユーザーがチャット欄に `!` を付ける | `!python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/keychain_get_secret.py" --check` |
| Codex | shell ツール | `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify_notion_schema.py"` |
| 手動 CLI | ターミナル直叩き (shebang あり) | `./plugins/skill-intake/scripts/cross_check.py intake.json intake.md` |
| Bash hook (`PreToolUse`) | `hooks/hooks.json` で配線 | `hooks/pre-publish-secret-scrub.sh` が `output/` を走査 |

## 質問ツールの読み替え

Claude Code では `AskUserQuestion` で 1 問ずつ聞く。このツールが無い Codex・Antigravity・Grok では、同じ問いと選択肢を会話で 1 問ずつ提示する。Antigravity では `ask_question` も使える。回答を待ってから進む。利用者が答えられない無人実行では、回答や承認を補わず、未完了の項目を呼び出し元に返す。読み替えの根拠は harness-creator の `references/antigravity-runtime.md` の `AskUserQuestion` 行。

## 引数規約

新スクリプト群は**positional args 優先**で、フラグは長形式 (`--name value`)。旧 `--in / --out / --agent / --token-env` は使わない。

| パターン | 例 |
|---|---|
| 単一入力ファイル | `python3 validate_intake.py output/<hint>/intake.json` |
| 入力2つ (md + json 整合) | `python3 cross_check.py output/<hint>/intake.json output/<hint>/intake.md` |
| フラグ + 値 | `python3 verify_notion_schema.py --database-id 11111111... --on-conflict skip-warn` |
| dry-run 切替 | `--dry-run` (副作用なし) |
| 安全確認 | `keychain_get_secret.py --check` (本体非表示) / `--print-unsafe` (本体出力、共有端末禁止) |

## 終了コード規約

| code | 意味 |
|---|---|
| 0 | OK / PASS |
| 1 | FAIL (lint/検証で不整合検出、Notion との通信失敗、応答が UTF-8 で読めない場合、HTTP 401 以外の API エラー) |
| 2 | INPUT_ERROR (引数不足、ファイル不在、未知のフラグ、Notion の設定ファイルの不備、資格情報を解決するテナント設定の不備) |
| 3 | DEPENDENCY_ERROR (mmdc 等の外部ツール不在で hard-fail させたいケース) |
| 44 | KEYCHAIN_ERROR (macOS Keychain 取得失敗 / 空 / 非 macOS、または Notion API がトークンを拒否した HTTP 401) |

orchestrator は exit≠0 を全て **次フェーズ中止**として扱う。44 は専用扱いで `references/keychain-setup.md` を案内して停止する。
Notion の資格情報の設定で 2 が返ったときは、標準エラーに出た項目を手がかりに、選択したテナントと `keychain_prefix` などの資格情報の設定を確認する。
Notion の設定ファイルを読み込めない場合も 2 を返す。DB の作成と同期は `--dry-run` でも同じ終了コードを使う。
`render_to_image.py` / `render_to_svg.py` は Mermaid (.mmd) 経路で mmdc 不在時 exit 3 (`ok:false, reason=DEPENDENCY_ERROR`) が既定で、明示 `--allow-placeholder` (CI/テスト専用) 指定時のみ placeholder 生成で exit 0 とする。`render_to_image.py` の静的 SVG (.svg) 経路は mmdc 非依存 (同梱 PNG `assets/cvis-*.png` コピー → cairosvg fallback) で、両手段不可の場合のみ exit 3 (`reason=DEPENDENCY_ERROR`) とする。

## 出力規約

- 機械可読系 (`validate_intake.py` / `quality_gate.py` / `verify_notion_schema.py` 等) は **JSON を stdout 単独行** で出力。診断ログは stderr へ。
- ファイル副作用ありの script (`prepare_notion_assets.py` / `create_notion_database.py`) は処理サマリを stdout、生成パスを完全絶対パスで報告。
- `publish_notion_page.py` のみ Notion REST `POST /v1/pages` を発火する。それ以外の script は副作用なし or ローカル書き込みのみ。

## hook 連携

`hooks/hooks.json` の `hooks.PreToolUse` (matcher=Bash) で `hooks/pre-publish-secret-scrub.sh` が配線される。
これにより `output/` 以下に `ntn_*` / `secret_*` / `Bearer ...` パターンを含むファイルがあると Notion 公開 Bash 実行直前に exit 2 でブロックされる。

## 互換性メモ

- 旧 `doc/skill-intake-interviewer/scripts/` の `--in / --out / --agent` 引数は廃止。移行時は positional 形式に書き換える。
- `compose_slack_message.py` は意図的に未移植 (Slack はスコープ外)。
- `render_notion_page.py` は blocks JSON 生成のみで API 発火は **`publish_notion_page.py`** が単独責務。
