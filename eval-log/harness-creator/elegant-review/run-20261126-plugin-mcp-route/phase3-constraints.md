# Phase 3 の全 executor に共通の制約

run: `eval-log/harness-creator/elegant-review/run-20261126-plugin-mcp-route/`
指摘の本文: `python3 -I /private/tmp/claude-501/-Users-dm-orca-workspaces-harness-main-2/01d74e4d-369b-49bb-a5a8-4159e10b0dd2/scratchpad/show-issues.py F-0601 F-0616 ...`
利用者の指示の逐語: 同じ run の `user-directives.json` (UD-1〜UD-4)

## 何のための改善か

plugins/ の 23 plugin を、1 つの Cloudflare Free の Worker (services/plugin-mcp) から、権限付きで取り消せる MCP として届ける。推論は利用者の手元。GitHub の公開 marketplace の経路は残す。harness-creator が plugin を作るとき、MCP の経路も自動で作る (G4)。

- UD-1 (最優先): 「プラグインの内容をMCPから全て漏れなく実行できるかってところが、整っているかってところが大事です。」
- UD-2: アカウントの設定・管理、サイドバーの開閉、ヘッダーの整理。
- UD-3: 初回に prepare_runtime を実質自動で走らせ、plugin の機能を MCP で使い切れるようにする。
- UD-4: 「codexも同様ですよ」。Codex でも subagent・hook・自動の準備を Claude Code と同じ水準にする。

## 書いてよい範囲

- 自分に割り当てられた write scope の中だけを編集する。範囲の外を直したくなったら、編集せずに報告の `cross_scope_requests` に書く。
- 他の executor が並行して同じ worktree を編集している。割り当て外のファイルの変化は他の担当のもので、戻したり上書きしたりしない。

## 変えてはいけないもの

- `.claude-plugin/marketplace.json`、`tasks/`・`architecture/`・`specs/`・`system-spec/`・`marketplaces/` の文書、`.dev-graph/state/graph.json`。
- `plugins/` は harness-creator 以外を読むだけ。`plugins/system-spec-harness` と `doc/ClaudeCodeスキルの設計書/` は利用者の未コミットの変更があるので触らない。
- `system-spec/spec-state.json` は直接編集しない (writer 経由でも、この Phase 3 では変えない)。
- kit の CSS (`services/plugin-mcp/src/styles/catalog-default.css`・`hiraga-color-system.css`) は変えない。上書きは `web/index.css` に書く。
- `~/.claude/skills`・`~/.codex` (利用者の config.toml・hooks.json・agents) は読むだけ。runtime の install は project の範囲だけを対象にする。
- `.claude/changelog/governance-log.jsonl` は orchestrator だけが追記する。executor は触らない。
- build-plugin-release.py など marketplace を書き換える script は動かさない。

## git と shell

- git commit・push・PR・Dolt の同期をしない。`git stash` を使わない。既存の未コミットの変更を保つ。
- `rm` を含む Bash を使わない。不要なファイルは scratchpad (`/private/tmp/claude-501/-Users-dm-orca-workspaces-harness-main-2/01d74e4d-369b-49bb-a5a8-4159e10b0dd2/scratchpad`) へ `mv` する。
- 絶対 path か subshell を使い、repo の外へ cd しない。PATH の先頭に `/opt/homebrew/opt/node@22/bin:/Users/dm/Library/pnpm` を置く。shell は zsh (PIPESTATUS は無い)。
- download したファイルを信用しない。Python は `-I` で動かす。curl は GET だけ。
- D1 の seed・migration は `--local` だけ。
- `pnpm bundles` (と、それを先に呼ぶ `pnpm test`・`pnpm typecheck`・`pnpm build`) は `build/bundles/` を作り直す。並行して他の担当が走らせると競合するので、**`pnpm bundles` を走らせてよいのは E-catalog だけ**。他の担当は `pnpm exec vitest run <path>` と `pnpm exec tsc -p <tsconfig>` を直接呼ぶ。
- dev server は orchestrator が background で動かしている (vite dev, port 5173)。止めたり二重に起動したりしない。

## 秘密と個人情報

- Client ID/Secret、BETTER_AUTH_SECRET、CONTINUATION_SECRET を、出力・コマンド引数・Git・log・wrangler.jsonc に出さない。`.dev.vars` (dist/ の下のものを含む) の値を表示しない。
- ctx.auth.token、access token、runtime token を log に出さない。test の出力に Bearer の値が出るなら `grep -v "Bearer ey"` で隠す。
- TOTP の鍵や 6 桁の code を表示しない。
- 利用者のメールアドレスなどの個人情報を外へ送らない。seed の account は local だけ (admin・member・newbie・nogrant・suspended @example.com)。
- 「田中」と denylist の語 (例: 「練馬区 一棟マンション」) を使わない。

## 書き方

- 成果物の文章 (コメント・文書・画面の文言) は日本語。identifier は英語のまま。
- 画面の文字を持つ要素には `data-aidd-copy` を付ける (jp-web-design の kit の規則)。
- 判断が分かれる改善 (仕様の決定・方針の変更・大きな構造の移行) は実装せず、報告の `proposals` に選択肢と推奨を書く。割り当ての「判断の項目」は提案に留める。
- 写しを増やさない。同じ値・同じ文を 2 か所に書きたくなったら、1 か所を正本にして他から参照する。

## 報告の形 (最後の message に 1 つの ```json の塊で)

```json
{
  "executor": "E-xxx",
  "resolved": [{"id": "F-0000", "how": "何をどう直したか (1-2 文)", "evidence": ["path:line"]}],
  "partially_resolved": [{"id": "F-0000", "done": "...", "remaining": "..."}],
  "proposals": [{"id": "F-0000", "options": ["..."], "recommendation": "...", "why_not_applied": "..."}],
  "changed_files": ["repo 相対 path"],
  "tests": [{"command": "...", "result": "exit 0 / N passed"}],
  "cross_scope_requests": [{"file": "...", "request": "..."}],
  "notes": ["後続の担当が知るべきこと (新しい field の名前と形など)"]
}
```
