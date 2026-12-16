---
name: intake-status
description: 進行中ヒアリングの状況を表示 — 各 phase の完了状況・残り 5 軸・図解枚数を一覧化
argument-hint: "[<skill-name-hint>]"
---

# /intake-status

`output/<hint>/` ディレクトリを走査して、ヒアリングのどの phase まで進んでいるかを表で表示する。引数省略時は `output/` 直下を全件サマリ。

## 振る舞い

1. `run-intake-status` skill を `$ARGUMENTS` (hint。省略可) で実行する。
2. 列と証拠の対応は skill の Key Rule 1 が正本。要点: 5 軸は `interview.json` で数え、notion は `notion-log.json` の `status` が `published` で `notion-url.txt` に URL があるときだけ `✓` (失敗は `failed (<stage>)`、ログが無ければ `未公開`)。
3. ファイルは作らず、直さない。

## 出力例

```
| hint                | phase | kickoff | profile | 5 axes | visuals | notion          |
|---------------------|-------|---------|---------|--------|---------|-----------------|
| google-forms-gen    | P11   | ✓       | ✓       | 5/5    | 12+8    | ✓               |
| daily-report-gen    | P4    | ✓       | ✓       | 4/5    | 0+0     | 未公開          |
| weekly-digest       | P9    | ✓       | ✓       | 5/5    | 10+6    | failed (render) |
```
