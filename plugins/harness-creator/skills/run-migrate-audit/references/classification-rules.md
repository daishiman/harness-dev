# Step 1 棚卸し 8 区分判定ルール

doc/ClaudeCodeスキルの設計書/20-migration-path.md §「Step 1. 棚卸し」表の機械判定版。

表 9 行のうち 8 行を区分にする。9 行目の「外部プロトコル/接続面 → MCP / plugin / app connector」は
Skill へ分解しないので区分を立てない。該当 section は下の表で最も近い区分 (多くは ref) に入れ、
`rationale` の先頭を `connector-candidate:` にする。

| 区分 | キーワード/パターン | 移行先プレフィクス |
|------|--------------------|--------------------|
| always-on | 「常に」「必ず」「全タスクで」「short rules」 | CLAUDE.md に残す。強調語は外し、いつ当てはまるかとなぜかの文に書き直す。今のモデルに要らない規則は `rationale` の先頭を `obsolete-candidate:` にして削除を提案する（[較正の正本](../../../references/harness-calibration-canon.md) の HC-04・HC-09） |
| ref | 「リファレンス」「仕様」「用語集」「規約」 | `ref-*` |
| run | 「手順」「ワークフロー」「Step 1..N」 | `run-*` |
| wrap | 「Python adapter」「実行前検査」「外部CLI任意ラッパ」 | `wrap-*` |
| assign | 「評価する」「採点」「rubric」「fork で起動」 | `assign-*` |
| delegate | 「外部 LLM に委譲」「Codex」「Gemini」 | `delegate-*` |
| hook | 「禁則」「禁止」「block」「pre-commit」「決定論」 | settings.json hooks |
| docs | 「議事録」「経緯」「人間向け記録」 | `docs/` |

優先順位: hook > wrap > assign > delegate > run > ref > docs > always-on
（決定論で守れるものから昇格させる原則）

## 抽象化ルール
- ドメイン固有名詞 (`{{domain_term}}`) は `{{var}}` 化
- プロジェクトパス (`harness/`, `creator-kit/`) は `{{PROJECT_ROOT}}` / `{{KIT_ROOT}}`
- 組織名・人名は `{{owner}}` / `{{team}}`
