---
name: run-build-skill
description: "Capability 7 kind を新規作成・更新するとき、CapabilityManifest と plugin-composition.yaml を整備するときに使う。"
---

# run-build-skill

スキル・コマンド・エージェント・フックの初稿や改訂を組み立てる。入力と出力範囲を確定し、workflow-manifest.json の分岐・承認条件に従う。短い新規作成は /capability-build の初稿経路を使える。

1. ホストが表示したこの SKILL.md の絶対パスを基準に、隣の [共有契約](shared-skill-contract.md) と [Antigravity での実行](../../references/antigravity-runtime.md) を読む。
2. 共有契約の入出力・検査・停止条件を適用し、ホスト操作は実行ガイドの対応に従う。検査スクリプトは導入済みプラグインの絶対パスで起動し、出力は利用者のワークスペースに置く。
3. 未完了のゲートと実際の証跡のパスを報告する。
