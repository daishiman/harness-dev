---
name: capability-review
description: 利用者が既存スキル、エージェント、フック、コマンド、ハーネスの分析を明示したときに、対象を編集せず矛盾・漏れ・整合・依存を点検する。
---

# /capability-review

`<target-path> [skill|plugin|repo]` を受け取る。存在するパスから対象種類を決め、範囲の省略時は `skill` とする。対象が不明なら確認する。

[run-elegant-review](../run-elegant-review/SKILL.md) の分析手順を `dry_run=true` と `selected_finding_ids=[]` で実行する。親がレビュー範囲と対象の絶対パスを決め、各担当へ渡す。レビュー対象への書き込みを許可せず、所見と4条件の結果を集約する。所見・検証証跡はワークスペースの `eval-log/` に記録できる。編集に進む場合は利用者が `/skill-improve` で所見を選ぶ。
