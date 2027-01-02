# 変更履歴

## [Unreleased]

## 0.1.34 - 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 0.1.33 - 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 0.1.32 - 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 0.1.31 - 2026-12-13

- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 0.1.30 - 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## 0.1.29 - 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 0.1.28 - 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- **assign-system-dev-plan-evaluator**: 開発計画の独立評価を `run-system-dev-plan` に紐付け、評価対象への依存関係を Step 7 で検証できるようにした。

### Fixed (2026-12-12 worker の起動の行と本文の食い違い)

- assign-system-dev-plan-evaluator: worker の起動の行に、allowed-tools の `Task` は `Agent` の旧名だと書いた。

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。project root は `${CLAUDE_PROJECT_DIR:-$PWD}` で書き、Claude Code の外でも止まらないようにした。agent を起動する skill には、起動口の読み替え (Claude Code は `Agent` に name、Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` へ `agents/<name>.md` の本文、Antigravity は同名 subagent を `invoke_subagent`、Grok は `spawn_subagent` に `<plugin名>:<name>`) と、子の完了を待ってから結果を受け取ることを 1 行で書いた。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。
- **`hooks/guard-implementation-readiness.py`**: matcher と判定に、`Task` から改名された `Agent` を足した。`hooks.json` の timeout をミリ秒の 10000 から秒の 10 に直した。

### Added (2026-12-11 Antigravity から hook を呼ぶ)

- **Antigravity の hook**: `.antigravity-plugin/hooks.json` を足し、Claude Code 用の hook を harness-creator の `antigravity-hook-bridge.py` 経由で Antigravity からも呼ぶようにした。実装に入る前の readiness の guard を run_command・invoke_subagent に当てる。

- agents 3 本の frontmatter で文脈の分け方を書くキーを `isolation: fork|inherit` から `context_isolation: fork|inherit` へ移した。Claude Code の公式の `isolation` は `worktree` だけを取るので、旧キーのままだと公式の意味とぶつかる。skill-governance-lint の validate-frontmatter は旧キーを warn、両方あると error にする。

## 0.1.27 - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.28 までの変更は 0.1.28 の節にまとめて書いた。

## 0.1.26 - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.28 までの変更は 0.1.28 の節にまとめて書いた。

## 0.1.25 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.24 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.23 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.22 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.21 - 2026-11-03

- 計画実行ロックが無い場合、`plan_roots` がまだ無くても通常の Bash/Task 操作を続けられるようにした。
- リポジトリ識別・保存先・不正な設定値の検査を保持し、ロック探索先を C13 の正規ルートに固定した。
- 計画実行中は完全な設定と readiness を必須にし、設定不足時は別ターミナルからの非破壊初期化を案内する。
