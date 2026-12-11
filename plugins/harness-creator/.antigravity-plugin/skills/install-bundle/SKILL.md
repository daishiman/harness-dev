---
name: install-bundle
description: 利用者が名前を指定してハーネスのバンドルを導入したいときに、依存と導入先を確認し、ローカル配布物を導入する。
---

# /install-bundle

リポジトリの `.claude-plugin/bundles.json` から指定名を特定し、各プラグインのマニフェストを読んで依存を先に並べる。名前、導入先のホスト、構成されるプラグインを確定する。

- Antigravity では、すべての対象に [Antigravity 用配布物](../../references/antigravity-packaging.md) が揃うことを確認する。`agy plugin validate --strict --json <path>` で全件を事前検証する。欠落時は未対応のプラグイン名を示す。
- 利用者が Antigravity への導入を明示した場合は、依存順に `agy plugin install <path>` を実行し、`agy plugin list --json` で有効な名前と版を照合する。既存の導入物の置き換えは利用者の指示を確認する。部分失敗時は成功分を記録し、未実行分と失敗箇所を返す。
- Claude Code / Codex のバンドルの場合は、対象リポジトリの [同梱導入ツール](../../scripts/install-local-plugins.py) の CLI を使い、製品・スコープ・依存先を確認して導入する。
