---
name: marketplace-register
description: 利用者がローカルまたは Git 配布のプラグインを、使っている製品に登録する方法を確認したいときに使う。
---

# /marketplace-register

希望する製品と配布元を確かめる。Antigravity では、ローカルの配布物を `agy plugin validate --strict --json <path>` で確認し、`agy plugin install <path>` と `agy plugin list --json` を案内する。リポジトリから共有する場合は、バージョンの決まった Antigravity 配布ディレクトリを指す。手順の案内を求める依頼で登録・公開を実行しない。

Claude Code / Codex の場合は、[ネイティブ設定の運用手順](../../references/native-surface-operations.md) と対象リポジトリのカタログを読み、正確な marketplace 名とプラグイン名を確認して案内する。有効化や trust の操作は製品ごとの確認に従う。
