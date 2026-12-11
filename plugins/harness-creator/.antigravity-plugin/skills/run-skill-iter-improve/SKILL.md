---
name: run-skill-iter-improve
description: "既存skillの品質を実走eval駆動で反復改善したいとき、run-skill-live-trialの受け入れFAILやgoal-proxy乖離を改善に引き継ぐときに、PASS詐欺・context汚染・評価縮退を構造的に防ぐeval帰属改善ループとして起動する。"
---

# run-skill-iter-improve

実走の証跡と検証結果から改善対象を選び、入力の上限内で一件ずつ改善する。ホスト依存の記録は実走環境を明示し、別形式の記録を Claude Code や Codex の検証済み証跡として扱わない。

1. ホストが表示したこの SKILL.md の絶対パスを基準に、隣の [共有契約](shared-skill-contract.md) と [Antigravity での実行](../../references/antigravity-runtime.md) を読む。
2. 共有契約の入出力・検査・停止条件を適用し、ホスト操作は実行ガイドの対応に従う。検査スクリプトは導入済みプラグインの絶対パスで起動し、出力は利用者のワークスペースに置く。
3. 未完了のゲートと実際の証跡のパスを報告する。
