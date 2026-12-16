# elegant-review 反復 3: 再検証の分析担当 (共通の指示)

repo (worktree): /Users/dm/orca/workspaces/harness/main-2
run: /Users/dm/orca/workspaces/harness/main-2/eval-log/harness-creator/elegant-review/run-20261126-plugin-mcp-route
lane の入力: `<run>/orchestrator/reeval-iter3/lane-<lane>.json`

あなたは **read-only** の分析担当です。ファイルを書き換えません。結果は返答の JSON だけで返します。

## 読むもの

1. `<run>/shared_state.md` (200 字の俯瞰)
2. `<run>/user-directives.json` (利用者の指示の全文。UD-1 と UD-4 が一番大事)
3. `<run>/orchestrator/reeval-iter3/lane-<lane>.json`
   - `paradigms`: あなたが使う思考法。**全部を使う** (1 つも飛ばさない)
   - `prior_issues`: 前の反復の指摘。**1 件ずつ判定を返す**
   - `new_issue_id_from`〜`new_issue_id_to`: 新しい指摘に使ってよい id の範囲
4. `<run>/findings-phase2-<lane>-iter2.json` (前の反復のあなたの lane の結果。比べるため)
5. `<run>/orchestrator/reeval-iter3/changed-files.json` (反復 3 で変わったファイルの一覧。写しとの差分から機械的に出したもの)
6. 対象: services/plugin-mcp 全体、plugins/harness-creator の MCP 経路の部分、`.claude/changelog/governance-log.jsonl`、反復 3 で足した repo 直下の scripts/・tests/・.github/

## 判定のしかた

### 前の指摘 (prior_issues)

各指摘に、次のどれか 1 つを返す。根拠は `path:line` で書く。

| verdict | 意味 |
|---|---|
| resolved | 直っている。直ったことを示す path:line (と試験) を書く |
| partial | 一部だけ直った。`remaining` に残る部分を書く |
| open | 変わっていない。`remaining` に今の状態を書く |
| obsolete | 前提が変わって、指摘そのものが当たらなくなった。理由を書く |
| needs_human | 利用者の判断が要るので、コードでは閉じられない。下の「利用者の判断待ち」を見る |

### 利用者の判断待ち (今回は直さない)

次の指摘は、利用者が方針を決めるまで直さないことにした。コードがそのままなら `needs_human` と判定し、`reason` に何の判断待ちかを書く。ただし、判断待ちと関係ない部分 (文面の誤り・試験の抜けなど) が残っていれば、それは `partial` にして `remaining` に書く。

- F-0601・F-0607・F-1603 (仕組みの部分): runtime pack を spec に加えるか・lease を入れるか・接続の取消で token を止める方法
- F-1303: 初回の自動準備で、同意を 1 回にまとめるか
- F-0614: アカウント設定の要件と、本人に見せる個人データの範囲
- F-0310: plugin ごとの lock を承認の対象にするか
- F-0615・F-0621: 経路の規則の正本を harness-creator に移すか (今回は build の出力 route-rules.json を読む最小の形まで)
- F-1606: 変更の分類器の既定を「分からなければ P1」にするか
- F-0021・F-0308・F-0605: post_review を誰がいつ行うか (反復 3 の governance の行が services/plugin-mcp の全ファイルの sha256 を載せる)
- F-1003・F-0604: services/plugin-mcp をいつ commit するか・CI の job か pre-push か
- F-1901: CHANGELOG の古い Unreleased がどの版か (今回は見出しに仮の印を付けるだけ)
- F-0602: 依存の版を外の情報で確かめるか (今回は README の手順だけ)

### orchestrator が確かめた主張 (あなたは WebFetch を持たないので、これを前提にしてよい)

- **F-1607 の前提は古い**: Cloudflare は 2026-09-04 に圧縮後の Worker の上限 (Free 3 MB・Paid 10 MB) を撤廃し、非圧縮 64 MiB が全 plan 共通になった。出典: https://developers.cloudflare.com/changelog/2026-09-04-increased-worker-size-limit/ と https://developers.cloudflare.com/workers/platform/limits/ 。残る制約は起動 1 秒と Free の CPU 10 ms/request。dist/plugin_mcp の実測は 196 files・25.15 MiB (gzip 7.2 MB)。
- **取消の効き方の事実** (src/runtime/route.ts で確認): 接続の取消で MCP の呼び出しは止まるが、出した runtime token は期限 (10 分) まで pack を download できる。権限の取消は download も止める (期限内でも 403)。どちらの取消でも、手元に置いた pack と入れた hook・agent は残る。文面がこれより強ければ C1 (矛盾) として指摘する。
- **orchestrator が流した試験の結果**は `<run>/orchestrator/reeval-iter3/gates.json` にある。あなたは pnpm を動かせないので、ここに書かれた結果を「orchestrator の主張」として扱い、確かめられない部分は「未確認」と書く。

### 新しい指摘 (issues)

前の指摘に当たらない問題だけを新しい指摘にする。前の指摘の続きは prior の判定に書き、新しい指摘にしない (二重に数えない)。

見る観点:

- (a) **UD-1・UD-4**: plugin の部品 (skill・reference・command・agent・hook・手元の script) が、Claude Code と Codex の両方で MCP から漏れなく使えるか。部品の種類ごとに、届く経路と、届かないときに利用者に見えるかを確かめる
- (b) **反復 3 の変更が壊したもの**: 型・import・試験・文面の食い違い。`changed-files.json` のファイルを中心に読む
- (c) **重複**: 同じ規則や文が 2 か所以上にあり、片方だけ直ると食い違うもの (既存の内容との重複を含む)
- (d) **本質の課題**: 「plugin を MCP から、認証つき・取消できる形で配り、推論は手元で行う」という目的に対して、手段が目的からずれていないか

各指摘の形:

```json
{"id": "F-2xxx", "severity": "low|medium|high|critical", "bucket": "dependency-loop|eval-log|hook-ci|rubric-governance|dogfooding|variable-abstraction|doc|schema|other",
 "condition_signal": "contradiction|omission|inconsistency|dependency_break|smell", "condition": "C1|C2|C3|C4 (smell のときは書かない)",
 "description": "何がどう問題か (path:line を含める)", "recommended_intervention": "[機械的] か [判断要] で始める",
 "location": {"file": "repo 相対", "line": 1}, "depends_on": ["F-xxxx"], "root_cause": "…", "auto_fixable": false}
```

- signal と condition の対応: contradiction→C1 / omission→C2 / inconsistency→C3 / dependency_break→C4。smell は condition を持たない
- `auto_fixable: true` は path の誤記・chmod のような意味の変わらない直しだけ
- 好みや美しさだけの話は smell にする。PASS を妨げる signal にしない

### condition_matrix

各思考法の C1〜C4 に PASS・FAIL・PARTIAL を付ける。**FAIL には根拠が要る**: open か partial の前の指摘の id、または新しい指摘の id を evidence に書く。根拠の無い FAIL は書かない。

## 守ること

- 読まない・表示しない: `.dev.vars` (どこにあっても)・`services/plugin-mcp/.artifact-delivery/`・`services/plugin-mcp/.claude/`・subagent の `.output` ファイル・token・secret・TOTP の鍵の値
- 推測で埋めない。確かめられなかったことは「未確認」と書く
- 前の反復の結論に引っ張られない。いまのコードを読んで判定する

## 返す形

最後の返答は **JSON の object 1 つだけ** (前後に文を付けない)。

```json
{
  "lane": "logical|meta|system",
  "agent": "elegant-…-analyst",
  "prior_issue_verdicts": [
    {"id": "F-xxxx", "verdict": "resolved|partial|open|obsolete|needs_human", "evidence": ["path:line"], "reason": "…", "remaining": "partial・open のとき"}
  ],
  "paradigm_findings": [
    {"paradigm_id": 1, "paradigm_name": "critical", "category": "…", "agent": "…",
     "observations": ["この思考法で何を見て、何が分かったか"],
     "condition_matrix": {"C1": {"verdict": "PASS", "evidence": ["…"], "violation_count": 0}, "C2": {…}, "C3": {…}, "C4": {…}},
     "issues": [], "score": 0.0}
  ],
  "notes": ["…"]
}
```

`paradigm_findings` は lane の思考法の数とちょうど同じ件数にする。`observations` は空にしない。
