# skill-intake / hooks

## 一覧

| ファイル | 種別 | 目的 |
|---|---|---|
| `pre-publish-secret-scrub.sh` | PreToolUse hook | Notion 公開前に `output/` 配下に Notion PAT / Internal Integration Secret / 汎用 Bearer / `.env` 形式キーが混入していないかを走査。検知で exit 2 → Claude Code が公開をブロック。 |
| `pre-publish-schema-validate.py` | PreToolUse(Bash) hook | Notion 公開コマンド (`intake_publish_pipeline.py` / `publish_notion_page.py` / `render_notion_page.py`) の起動を捕捉し (外部変更 guard の preview・execute に渡す `--command-json '<JSON argv>'` も含む)、JSON argv の `--intake` を先に読み、無ければ空白区切りの `--intake[-file]` / 絶対パス / `output/<hint>/` / `fixtures/<...>/` から `intake.json` パスを抽出して `scripts/validate_intake_schema.py` 経由で `references/intake.schema.json` (required / enum / cross-field rules) に**実際に適合するか検証**する。schema FAIL は exit 2 でハーネスが公開をブロック。`--intake` を宣言しているのにパス抽出不能 / ファイル不在の場合も exit 2 (fail-closed: schema 検証を黙って素通りさせない)。JSON argv の `--intake` の値が展開前の変数 (`$` やバッククォート) のときも exit 2。JSON argv の `--intake` が intake.json 以外を指すとき、検証せず exit 0 で通すのは改訂候補 `context-revision-<rev>.json` に `--intake-sha256 <64 桁の 16 進>` が付いているときだけで、stderr に注記を出す (承認した bytes との照合は公開処理が行う)。それ以外のファイル名は exit 2。`--intake` を取らない経路 (`render --ctx` 等) と検証対象外コマンドは exit 0 で pass-through。validator / schema 不在は exit 3 (環境不備)。Python stdlib のみで bash 委譲しない。 |
| `../scripts/post_publish_notify.py` | publish pipeline 専用 post-step（`intake_publish_pipeline.py` が直接呼ぶ。hook ではない） | `intake_publish_pipeline.py` が出力した成功 receipt (`status=published`, `exit_code=0`, `publish_event_id`) と hint を検証し、Slack incoming webhook へ最小ペイロードを送信。event ごとの atomic claim で重複送信を防止する。汎用 PostToolUse(Bash) には配線しない。Webhook 未登録時は silent skip。 |
| `../scripts/post-keychain-add.sh` | 手動実行 | Keychain 登録直後に `security find-generic-password` で取得可否を検証。本体は表示せず長さと prefix のみ出力。自動 hook ではないため `scripts/` に置く。 |

## 配線方法

### 1. PreToolUse hook (Bash 経由の Notion 公開を保護)

`~/.claude/settings.json` (グローバル) または `.claude/settings.json` (project) に追記:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "$CLAUDE_PLUGIN_ROOT/hooks/pre-publish-secret-scrub.sh"
          },
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PLUGIN_ROOT/hooks/pre-publish-schema-validate.py\""
          }
        ]
      }
    ]
  }
}
```

`$CLAUDE_PLUGIN_ROOT` は **個別 plugin の installed root** (`<...>/plugins/skill-intake/`) を指す (Claude Code 公式仕様)。よって hook command は `$CLAUDE_PLUGIN_ROOT/hooks/<file>` の形で記述する (リポジトリルートからの相対ではない)。worktree や直接編集中は絶対パスに置換しても良い。

### 2. 実行権限

```bash
chmod +x plugins/skill-intake/hooks/*.sh
```

### 3. 手動検証

`PLUGIN_ROOT` に skill-intake をインストールしたディレクトリの絶対パスを設定します。

```bash
PLUGIN_ROOT="/絶対パス/skill-intake"
bash "$PLUGIN_ROOT/scripts/post-keychain-add.sh"
# → OK: トークン取得成功 (長さ=64, prefix=ntn_...)
```

### 4. publish success post-step (Slack 通知)

Slack 通知は `scripts/intake_publish_pipeline.py` が publish 成功 receipt を書いた直後に
`scripts/post_publish_notify.py --receipt <notion-log.json> --hint <hint>` を1回呼ぶ。
PostToolUse / Bash matcher へ手動追加してはいけない。それをすると無関係な Bash で
Keychain 取得や通信が起きうるため、`hooks.json` は意図的に通知を配線しない。

#### Slack Webhook の Keychain 登録 (初回セットアップのみ)

通常運用では `Bash(security add-generic-password:*)` は permissions.deny で禁止する。
**初回セットアップ時のみ**、ユーザーが手元のターミナルで以下を実行する (Claude 経由ではなく直接):

```bash
security add-generic-password \
  -s slack-incoming-webhook \
  -a <keychain-prefix> \
  -w 'https://hooks.slack.com/services/XXX/YYY/ZZZ' \
  -U
```

登録後は §3 で設定した `PLUGIN_ROOT` を使い、`<keychain-prefix>` を登録時の account 名に置き換えて確認します。

```bash
python3 "$PLUGIN_ROOT/scripts/keychain_get_secret.py" \
  --service slack-incoming-webhook --account "<keychain-prefix>" --check
```

#### no-op 条件

`scripts/post_publish_notify.py` は次の場合に何もせず exit 0 する (公開フローを止めない):

- success receipt が不在 / 不正 / publish 失敗を示す
- 同じ `publish_event_id` を通知済みまたは配信試行済み
- Slack Webhook が Keychain 未登録
- Webhook 取得失敗 / HTTPS 送信失敗 / Slack 応答が non-200

つまり Slack 連携は **opt-in**。設定しなければ skill-intake は従来通り Notion 公開だけで完結する。

## 配線が必要ない場合

- **個人開発でリポジトリにシークレットを書く心配がない**: pre-publish-secret-scrub.sh は無効化可。ただしチーム共有リポジトリでは必ず有効化推奨。
- **macOS 以外**: scripts/post-keychain-add.sh は macOS 専用。Linux/Windows では Keychain helper を別実装に差し替える必要あり。

## トラブルシューティング

| 症状 | 原因 | 対処 |
|---|---|---|
| `security: command not found` | macOS 以外 | Linux なら `pass` / `gnome-keyring`、Windows なら `cmdkey` を使う helper に差し替え |
| `FAIL: Keychain にトークンが登録されていません` | service/account 名違い、または未登録 | `references/keychain-setup.md` の登録コマンドを再実行 |
| PreToolUse hook が発火しない | settings.json のパス誤り、または matcher 不一致 | `claude --debug` で hook 発火ログを確認 |
