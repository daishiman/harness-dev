# elegant-review 反復 3: 改善の担当 (共通の指示)

repo (worktree): /Users/dm/orca/workspaces/harness/main-2
run: /Users/dm/orca/workspaces/harness/main-2/eval-log/harness-creator/elegant-review/run-20261126-plugin-mcp-route

## 何をするか

反復 2 の再検証で残った指摘 (`<run>/findings.json`、40 件) のうち、あなたの担当分を直す。
担当の lane・書いてよい範囲 (write_scope)・指摘の id は、呼び出しの文と `<run>/iter3-plan.json` の executors に書いてある。

1. 担当の指摘を `<run>/findings.json` で 1 件ずつ読む (description・recommended_intervention・location・depends_on)。
   description が「(反復 2: …)」で始まるものは、前の反復で一部だけ直ったもので、残っている部分が書いてある。
2. いまのコードを読み、指摘がいまも当たるかを確かめてから直す。当たらなければ直さずに報告する。
3. `<run>/iter3-plan.json` の contracts (担当どうしの約束) を守る。約束を変えたくなったら、変えずに報告に書く。
4. 直したら試験を足す。試験が無い直しは、いつか元に戻っても気づけない。

## 一番大事なこと (利用者の指示)

- UD-1「プラグインの内容をMCPから全て漏れなく実行できるかってところが、整っているかってところが大事です。」
- UD-4「codexも同様ですよ」。Claude Code と Codex の両方で効くかを見る。
- 利用者の指示の全文は `<run>/user-directives.json`。

## 守ること

- **write_scope の外には書かない**。範囲の外を直す必要があれば、直さずに報告の needs_from_others に書く。
- ファイルを消さない (`rm` を使わない)。要らなくなったファイルは、消さずに報告の to_remove に書く (orchestrator が移す)。
- 次のものは読まない・表示しない・写さない:
  - `.dev.vars` (どこにあっても)
  - `services/plugin-mcp/.artifact-delivery/` (鍵 `.guard-key-local` がある)
  - `services/plugin-mcp/.claude/`
  - subagent の `.output` ファイル
  - token・secret・TOTP の鍵の値
- 次のものは変えない:
  - `.claude-plugin/marketplace.json`
  - `tasks/`・`architecture/`・`specs/`・`system-spec/`・`marketplaces/`・`.dev-graph/state/graph.json`
  - `plugins/` の中の harness-creator 以外
  - `doc/ClaudeCodeスキルの設計書/`
  - `.claude/changelog/governance-log.jsonl` (orchestrator だけが追記する)
  - kit の CSS (`catalog-default.css`・`hiraga-color-system.css`)。上書きは `web/index.css` に書く
- git の commit・push・stash・checkout・reset はしない。
- Python は `python3 -I` で動かす。pytest は `python3 -I -m pytest <path> -q` で動かしてよい。
- pnpm (typecheck・vitest・build) はあなたの道具では動かせない。TS の試験は書くだけにし、orchestrator が後でまとめて流す。型が通るかは、周りのコードと import をよく読んで確かめる。
- 手元に入れる部品 (hook・agent) の書き先は、利用者の project の中だけ。`~/.claude`・`~/.codex` の中には書かない。
- 推測で埋めない。確かめられなかったことは「未確認」と書く。

## 書き方

- 文書・コメント・画面の文は、周りの文と同じ調子で書く (短い文、中学生にも読める言葉、主語と述語をはっきり)。
- 同じ規則や文を 2 か所に書かない。片方だけ直ると食い違うので、正本を 1 か所に決めてそこから引く。
- 振る舞いより強いことを文に書かない (例: 取り消しで止まらないものを「止まる」と書かない)。

## 返す形

最後の返答は **JSON の object 1 つだけ** にする (前後に文を付けない)。

```json
{
  "lane": "A|B|C|D",
  "issues": [
    {"id": "F-xxxx", "status": "fixed|partial|not_fixed|not_applicable", "what": "何をどう直したか (1〜3 文)", "evidence": ["path:line"], "remaining": "partial・not_fixed のとき、何が残るか"}
  ],
  "changed_files": ["repo 相対の path (足したものも含む)"],
  "tests_added": ["path::試験の名前"],
  "tests_run": [{"cmd": "python3 -I -m pytest ...", "result": "pass|fail と件数"}],
  "contract_changes": ["約束 (iter3-plan.json contracts) に関わる形の変化。無ければ空"],
  "needs_from_others": ["範囲の外で直す必要があるもの"],
  "to_remove": ["消したいファイル"],
  "notes": ["…"]
}
```
