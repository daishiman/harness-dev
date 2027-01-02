---
name: ubm-knowledge-sync
description: ナレッジソースの差分検知→抽出→分割チェックの同期を手動起動したいときに使う。
argument-hint: "[--all] [--since YYYY-MM-DD] [--dry-run]"
allowed-tools: Read, Bash, Skill
disable-model-invocation: false
kind: command
version: 0.1.0
owner: harness-maintainers
---

# UBM ナレッジ同期

UBM ナレッジソース（YouTube 議事録・合宿記録・月報 FB・セミナー等）の新規追加・更新を検知し、内容別 JSON ファイル（6カテゴリ）へ反映する入口コマンド。北原さんの最新の教えを取り込み、目標設定の品質を継続的に向上させる。

北原さんの YouTube 動画を、文字起こしの取得から取り込みたいとき（URL 1本・全量・差分）は `/ubm-youtube-ingest` を使う。そちらは取得と正規化からナレッジの抽出とグラフの検証まで通す。本コマンドは、vault の `05_Project/UBM/` に置いた `.md` の追加・更新を反映するときに使う。

## 実行

`run-ubm-knowledge-sync` スキルを `Skill` ツールで起動し、その指示に従って実行する。

- 利用者自身の記録の置き場と生成物・検証用コピーは、`detect-knowledge-updates.py` が検知の段階で除く。除外の正本は同スクリプトの `EXCLUDED_SUBDIRS` で、このコマンドの側で除く手順は持たない。
- 北原さんの話の記録と利用者の記録が混ざる置き場（`アカデミー/`・`合宿/` など）は、取り込む前にファイルの一覧を見せ、利用者が選んだものだけを取り込む（スキルの「取り込むファイルの選択」）。
- 引数 `$ARGUMENTS` をスキルへ引き渡す。

## 引数

- 引数なし: 未処理ファイルのみ同期（`knowledge/registry.json` の MD5 ハッシュと照合）
- `--all`: 検知した全ファイルの作り直し（`mode:full`。検知に出ない登録行は残す）
- `--since YYYY-MM-DD`: 指定日より後の同一ハッシュも再処理（未登録・ハッシュ変更は日付に関係なく対象）
- `--dry-run`: 検知のみで、ファイルの選択も書き込みも行わない

## 推奨タイミング

`05_Project/UBM/` に新しいファイル（YouTube 議事録・合宿記録・月報 FB・セミナー記録）を追加した後に実行する。YouTube から直接取り込むときは、本コマンドでなく `/ubm-youtube-ingest` を実行する。
