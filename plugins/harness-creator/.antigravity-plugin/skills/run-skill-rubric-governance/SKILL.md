---
name: run-skill-rubric-governance
description: "rubric変更を提案するとき、rubric改正を施行するときに使う。"
---

# run-skill-rubric-governance

ルーブリックの影響、改訂案、版、発効台帳の照合を行う。変更の前に根拠と差分を提示し、発効条件が満たされた場合にだけ反映する。

1. ホストが表示したこの SKILL.md の絶対パスを基準に、隣の [共有契約](shared-skill-contract.md) と [Antigravity での実行](../../references/antigravity-runtime.md) を読む。
2. 共有契約の入出力・検査・停止条件を適用し、ホスト操作は実行ガイドの対応に従う。検査スクリプトは導入済みプラグインの絶対パスで起動し、出力は利用者のワークスペースに置く。
3. 未完了のゲートと実際の証跡のパスを報告する。
