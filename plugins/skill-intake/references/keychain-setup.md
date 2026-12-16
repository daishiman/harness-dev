---
name: keychain-setup
description: macOS Keychain への Notion トークン登録手順 (PAT / Internal Integration 両対応)
type: reference
---

# macOS Keychain への Notion トークン登録手順

確認スクリプトを実行する端末で、`PLUGIN_ROOT` に skill-intake をインストールしたディレクトリの絶対パスを設定します。

```bash
PLUGIN_ROOT="/絶対パス/skill-intake"
```

## 1. Notion トークンの種類

| 方式 | プレフィックス | 取得場所 | チーム共有 |
|---|---|---|---|
| **Personal Access Token (PAT)** | `ntn_` | `https://www.notion.so/profile/integrations` または `https://www.notion.so/developers/tokens` | 推奨されない (発行者個人権限・監査ログ汚染リスク) |
| **Internal Integration Secret** | `secret_` | `https://www.notion.so/my-integrations` (ワークスペース管理者のみ作成可) | ワークスペース内チーム共有が公式想定 |

選択判断:
- 個人試験運用 → PAT で十分
- チーム本番運用 → Internal Integration を管理者に依頼 (推奨)
- どちらも入手できない場合 → サービスアカウント (Bot 用 Notion アカウント) を作って PAT 発行

## 2. PAT 取得手順 (個人用)

1. Notion にログイン → 右上アバター → `Settings` → 左サイドバー `Connections` の下にスクロール → `Developer integrations` の **`個人用アクセストークン (Personal Access Tokens)`** を開く
2. `+ 新しいアクセストークン` をクリック
3. 名前: 任意 (例: `xl-ClaudeCode-Skill-Interview`)
4. ワークスペース: ドロップダウンから選択 (アクセス権のあるワークスペースのみ表示)
5. `作成` をクリックして表示された `ntn_xxxxxxxx...` をコピー (この画面を閉じると再表示不可)

## 3. Internal Integration 取得手順 (チーム用)

1. `https://www.notion.so/my-integrations` を開く (ワークスペース管理者でないと「インストール可能なワークスペースがありません」と表示される)
2. `+ 新規統合` → 名前: `skill-intake` / タイプ: `内部` / ワークスペース: 対象
3. 機能 (Capabilities) で **`コンテンツの読み取り` / `コンテンツの更新` / `コンテンツの挿入`** にチェック (ユーザー情報やメールは不要なら外す)
4. `送信` → 表示された `Internal Integration Secret (secret_xxxxxxxx...)` をコピー
5. 対象 Notion DB (環境変数 `INTAKE_NOTION_DATABASE_ID` で指定) を開き、右上 `⋯` → `接続` → 作った integration を追加

## 4. macOS Keychain への登録

### 4.0 トークンの入力先

コマンド引数やチャットにトークンを含めると履歴や実行ログに残るため、利用者自身のローカル端末で Keychain の非表示プロンプトに入力します。AI アシスタントと共有するのは登録・確認の結果だけです。

以下の例では、`keychain_prefix` を利用環境の接頭辞に置き換えます。リポジトリ設定や §6 で service 名または account 名を指定している場合は、登録にも同じ名前を使います。

```bash
keychain_prefix="利用環境の接頭辞"
keychain_service="notion-api-key.$keychain_prefix"
keychain_account="$keychain_prefix"
```

### 4.1 既存登録の確認 (任意)

```bash
/usr/bin/security find-generic-password -s "$keychain_service" -a "$keychain_account" >/dev/null 2>&1 \
  && echo "既存あり (更新になります)" \
  || echo "未登録 (新規登録します)"
```

### 4.2 Keychain のアクセス設定を選んで登録

| 設定 | 読み取り時の挙動と選ぶ目安 |
|---|---|
| `-T /usr/bin/security`（既定） | skill-intake が使う `/usr/bin/security` に項目の読み取りを許可します。Keychain がロック解除されていれば、この項目の読み取りごとに承認する必要がないため、定常運用や自動実行に向きます。同じユーザー権限でこのコマンドを呼べる処理にも、この許可が適用されます。 |
| `-T ''` | 項目を事前に許可するアプリを登録しません。読み取りごとに利用者が「許可」を選ぶ、より厳格な運用です。共有アカウントの端末などで、トークンへのアクセスをその都度判断したい場合に選びます。 |

下の例は既定の設定です。都度承認する場合は `-T /usr/bin/security` を `-T ''` に置き換えます。`-w` を引数なしで末尾に置くと、トークンの入力を求める非表示プロンプトが開きます。

```bash
/usr/bin/security add-generic-password \
  -s "$keychain_service" \
  -a "$keychain_account" \
  -T /usr/bin/security \
  -U \
  -w
```

`-U` は既存項目のトークンを更新します。すでに登録した項目のアクセス設定を切り替える場合は、再入力できるトークンを用意し、対象の service 名と account 名を確認します。項目を削除して再登録することを利用者が選んだ場合だけ、ローカル端末で次を実行してから、選んだ `-T` で登録します。

```bash
/usr/bin/security delete-generic-password -s "$keychain_service" -a "$keychain_account"
```

## 5. 動作確認

登録した項目を指定し、トークン本体を表示せずに確認します。成功すると `OK` が出ます。

```bash
python3 "$PLUGIN_ROOT/scripts/keychain_get_secret.py" \
  --service "$keychain_service" --account "$keychain_account" --check
```

Notion 側のデータベース設定と Mermaid CLI（`mmdc`）の準備ができたら、skill-intake の実行時と同じ設定で公開先にアクセスできるかを確認します。検査はデータベースの読み取りを行い、成功時に `api=ok` を表示します。

```bash
python3 "$PLUGIN_ROOT/scripts/validate-notion-ready.py" --check-api
```

| エラー | 意味 | 対処 |
|---|---|---|
| `The specified item could not be found` | Keychain 未登録 | 手順 4 をやり直す |
| HTTP 401 `API token is invalid` | トークン期限切れ・取り消し済み | Notion 側で新規発行 → Keychain 再登録 |
| HTTP 403 `Access denied` | PAT/Integration が対象 DB に未接続 | Notion DB の `⋯` → `接続` で integration 追加 (PAT は発行者がアクセスできる DB 限定) |
| HTTP 404 | DB ID 誤り | `INTAKE_NOTION_DATABASE_ID` を再確認 |

## 6. 環境変数で上書きしたい場合

既定値 (`service=notion-api-key.<keychain-prefix>`, `account=<keychain-prefix>`) と異なる Keychain entry を使いたいとき (例: staging 環境専用 entry、bot アカウント運用) は環境変数で上書きする。以下は **既定とは別の値を指定する例** であり、初回セットアップでこの値をそのまま使う必要はない。

```bash
# 例: staging 用 service + bot アカウント運用に切り替える
export INTAKE_KEYCHAIN_SERVICE=notion-api-key-staging
export INTAKE_KEYCHAIN_ACCOUNT=skill-intake-bot
export INTAKE_NOTION_DATABASE_ID=ffffffffffffffffffffffffffffffff
```

`$PLUGIN_ROOT/scripts/keychain_get_secret.py` は Keychain の service 名と account 名の上書きを参照します。`INTAKE_NOTION_DATABASE_ID` は Notion 接続先の上書きに使います。

## 7. ローテーション

3〜6 か月ごとの更新では、Notion で新しいトークンを発行し、§4.2 の登録コマンドで Keychain 項目を更新します。§5 で新しいトークンの動作を確認してから、利用者が Notion 側で旧トークンを取り消します。

## 8. トラブル: 「インストール可能なワークスペースがありません」

`my-integrations` ページで Integration 新規作成時にこのメッセージが出る場合:

- **原因**: ログイン中アカウントが管理者ロールを持つワークスペースが無い
- **対処A**: Notion 左上の workspace switcher で `+ ワークスペースを作成` → 個人 (Free) ワークスペースを作る → そこで integration 作成
- **対処B**: 管理者に Integration 作成と Connections 追加を依頼
- **対処C**: PAT (個人用アクセストークン) なら一般メンバーアカウントでも発行可能。手順 2 を参照

## 9. macOS 以外

現在の `$PLUGIN_ROOT/scripts/keychain_get_secret.py` は macOS に対応しています。別の OS で使うには、その OS の資格情報ストアに対応する実装が必要です。
