---
name: run-skill-live-trial
description: "対象skillを本物のClaudeまたはCodexの新規セッションで実走させて受け入れ確認したいとき、実行基盤ごとの呼出し・対話gate・goal達成を原ログと独立評価で検証したいときに起動する。"
---

# run-skill-live-trial

被験スキルの起動・完走・適合を独立に検証する。Claude Code と Codex の試験は共有契約にあるネイティブ CLI のハーネスを使用する。Antigravity 自身の試験で別ホスト向けの証跡を生成しない。

1. ホストが表示したこの SKILL.md の絶対パスを基準に、隣の [共有契約](shared-skill-contract.md) と [Antigravity での実行](../../references/antigravity-runtime.md) を読む。
2. 共有契約の入出力・検査・停止条件を適用し、ホスト操作は実行ガイドの対応に従う。検査スクリプトは導入済みプラグインの絶対パスで起動し、出力は利用者のワークスペースに置く。
3. 未完了のゲートと実際の証跡のパスを報告する。
