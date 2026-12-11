---
name: plugin-compose
description: 利用者がプラグインのスキル、エージェント、フック、コマンドを棚卸しし、構成と依存関係を生成・更新したいときに使う。
---

# /plugin-compose

`<plugin-name> [--antigravity]` を受け取る。`plugins/<plugin-name>/` の実在する部品から `plugin-composition.yaml` の差分を作り、依存関係を循環検査する。スキル内部のプロンプト、スクリプト、ワークフローは親スキルに含める。構成の変更を利用者が依頼していることを確認して保存する。

`plugin-plans/<plugin-name>/component-inventory.json` があれば、同梱の `scripts/validate-plan-coverage.py` で計画と実体を照合する。欠落や循環があれば生成を止める。計画が無い場合は計画照合が対象外だったと報告する。`--antigravity` 指定時は、[4 製品向けの配布手順](../../references/antigravity-packaging.md) で同期と再検査を行う。
