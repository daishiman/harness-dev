---
name: skill-improve
description: 利用者が既存のスキルやハーネスを改善したいと明示したときに、先に分析を行い、選択した所見だけを修正する。
---

# /skill-improve

対象パスを確認し、[capability-review](../capability-review/SKILL.md) の読み取り専用分析を実施する。所見を ID・重要度・該当箇所・修正案で提示し、どれを適用するか利用者の選択を得る。

選択された ID と許可されたファイルだけを、上限3周で単一の `elegant-improvement-executor` へ渡す。見送り・空配列のときは分析結果を返す。親が差分、検証結果、未解決の所見を確認する。git やサービスへの公開は別の利用者指示に従う。
