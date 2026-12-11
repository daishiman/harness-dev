---
name: run-skill-create
description: "実行して新規Skillを端から端まで作りたいとき、複数Gateを通した品質保証付きフローを起動したいときに使う。"
---

# run-skill-create

要件・Notion 指定の証跡・構築範囲・レビューの承認を確認し、workflow-manifest.json のゲート順で進める。--antigravity が指定された場合はパッケージ検査の後に配布を検証する。

1. ホストが表示したこの SKILL.md の絶対パスを基準に、隣の [共有契約](shared-skill-contract.md) と [Antigravity での実行](../../references/antigravity-runtime.md) を読む。
2. 共有契約の入出力・検査・停止条件を適用し、ホスト操作は実行ガイドの対応に従う。検査スクリプトは導入済みプラグインの絶対パスで起動し、出力は利用者のワークスペースに置く。
3. 未完了のゲートと実際の証跡のパスを報告する。
