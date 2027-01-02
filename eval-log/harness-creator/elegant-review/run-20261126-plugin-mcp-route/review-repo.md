# run-elegant-review の報告 (scope: repo)

- run: `run-20261126-plugin-mcp-route`
- 対象: services/plugin-mcp 全体、plugins/harness-creator の MCP 経路の変更、`.claude/changelog/governance-log.jsonl` の追記
- 結果: **incomplete** (人の確認が要る)。4 条件はどれも FAIL のまま
- 止まった理由: **converged_with_failures** (改善の幅が小さくなったが、FAIL が残った)。安全弁 (max_iterations_reached) は発火していない

## 1. 結論

- 3 回目の評価で、指摘は 66 件 → 40 件 → 37 件と減り、total_score は 0.45 → 0.605 → 0.66 と上がった。
- 反復 2 → 3 の変化は小さい (Δneg 0.067・Δpos 0.055。どちらも 0.10 より小さい)。このため、ループをここで止めた。
- 残る 37 件のうち 18 件は、利用者の判断がないと直せない。内訳は needs_human の印つきが 15 件、決め方が分かれる新しい指摘が 3 件である。自動で直せる (auto_fixable) のは 3 件だけ。

## 2. 止まった理由と Δ

| 反復 | 指摘 (全体) | 条件つきの指摘 (smell を除く) | total_score |
|---|---|---|---|
| 1 | 66 | 56 | 0.45 |
| 2 | 40 | 30 | 0.605 |
| 3 | 37 | 32 | 0.66 |

| 区間 | Δneg | Δpos | 判定 |
|---|---|---|---|
| 1 → 2 | 0.464 (減った) | 0.155 | 続ける |
| 2 → 3 | 0.067 (増えた) | 0.055 | 止まる (converged_with_failures) |

- Δneg = |今の条件つき指摘の数 − 前の数| ÷ 前の数。Δpos = |今の total_score − 前の値|。
- **この式は `references/convergence-policy.json` に書かれていない。** orchestrator が決めた式で、`orchestrator/reeval-iter3/convergence.json` に記録した。式が妥当かは人が確かめる必要がある。
- 発散 (Δneg が 2 回続けて増える) にはあたらない。Δneg が増えたのは 2 → 3 の 1 回だけである。
- **正味の件数は 30 → 32 だが、中身は 2/3 が入れ替わった。**
  - 条件つきの指摘では、9 件が消え、11 件が新しく出て、21 件が残った。入れ替わりの率は (9 + 11) ÷ 30 = 0.667 である。
  - smell を含めると、15 件が消え、12 件が新しく出た。
  - Δneg は正味の件数しか見ないので、この入れ替わりを捉えない。ループが止まったのは、改善を出し尽くしたからではなく、指摘の場所が移ったからかもしれない。
- **policy の負のフィードバックの閾値に照らすと、次のとおりである** (`convergence.json` の supplement)。
  - all_conditions_score_min 0.85: 判定できない。findings.json は条件ごとの score を持たない (total_score は 0.66)。
  - delta_findings_count_max_ratio 0.20: 正味 (0.067) では満たすが、入れ替わり (0.667) では満たさない。policy はどちらで数えるかを決めていない。
  - no_regression: **満たさない**。C2 が 11 件から 15 件に増えた。B7 は「直した hunk が 4 条件を悪くしたか」で判定するので、新しく見つかった指摘が増えても発火しない。
- **Δpos も policy の意味とずれている。**
  - policy の正のフィードバックは「良い点を `references/amplified-patterns.json` に入れ、横展開する」ことで、閾値は新しいパターンの数 (1 周 1 件まで) である。
  - meta レーンは、良い点の候補を反復ごとに出した (反復 1 で 9 件、2 で 5 件、3 で 9 件)。けれども、置き場には 1 件も入れていない (今も P001〜P006 の 6 件)。
  - 新しいパターンの数で Δpos を数えると、どの反復も 0 になり、閾値を自然に下回る。何も入れずに止まるのは、policy の anti_patterns にある「負フィードバックのみ運用」に近い。
- iteration_count は 2 で、上限 3 に届いていない。前の報告で「安全弁で止まった」と書いたのは誤りで、ここで訂正する。

## 3. 4 条件

| 条件 | 判定 | 件数 | 反復 2 の件数 |
|---|---|---|---|
| C1 矛盾なし | FAIL | 2 | 2 |
| C2 漏れなし | FAIL | 15 | 11 |
| C3 整合性あり | FAIL | 7 | 8 |
| C4 依存関係整合 | FAIL | 8 | 9 |
| smell (警告。合否に効かない) | — | 5 | 10 |

- C2 が 11 件から 15 件に増えたのは、反復 3 で新しく見つかった 12 件のうち 7 件が C2 だったからである。前の指摘のうち 15 件 (resolved 14・obsolete 1) は解けた。
- 30 種の思考法は全部使った (used 30・skipped 0)。

## 4. 残っている指摘

### 4.1 利用者の判断が要るもの (18 件 = needs_human 15 件 + 決め方が分かれる新しい指摘 3 件)

| id | 条件 | 重さ | 何を決めるか |
|---|---|---|---|
| F-0601 | C1 | critical | 手元に置く pack の既定 (`{ mode: pack }`) を spec-state の決定に合わせるか |
| F-0615 | C3 | critical | validate-mcp-route.py に残る ROUTE_TABLE の写しを、正本から読む形へ移すか |
| F-0308 | C2 | high | governance-log 58 行目の rollback の文 (「85 ファイルが未追跡」) をどう扱うか |
| F-0310 | C2 | high | route-lock (今は無い) を作るか、文から外すか |
| F-0605 | C2 | high | post_review を誰が・いつまでに行い・どこに書くか |
| F-0607 | C2 | high | runtime の lease (同時実行の排他) を入れるか |
| F-1606 | C3 | high | guard-change-category.py の分類器の既定を変えるか |
| F-0602 | C4 | high | deploy の 1 本の script の順と、止める条件 |
| F-0604 | C4 | high | run-skill-create の workflow-manifest に CI の job を結ぶか |
| F-0614 | C4 | high | 本人に見せる個人情報 (IP・UA) の範囲を spec に足すか |
| F-0621 | C4 | high | services と harness-creator の両向きの依存をどちらへ寄せるか |
| F-1003 | C4 | high | CI の job mcp-route-catalog に実行の条件 (hashFiles など) を付けるか |
| F-0021 | C2 | medium | post_review 未実施の印をどこで消すか (F-0605 と同じ決定で解ける) |
| F-1303 | C2 | medium | Claude Code 側に Codex の trust と同じ gate があるかの確認 |
| F-1901 | C3 | low | CHANGELOG の古い節「(旧・版未定)」をどの版へ入れるか |
| F-2901 | C2 | medium | B7 の写しを git の外のファイルにも広げるか (反復 3 の文は B7 で戻した) |
| F-2902 | smell | low | harness-creator の版を 1.4.71 から上げるか (build-plugin-release --check が版の上げ忘れを 1 件出す) |
| F-2004 | C2 | medium | 解けない参照 79 件を MCP の応答と管理画面に出すか、build を止めるか |

F-2901・F-2902・F-2004 は反復 3 で新しく見つかった指摘で、needs_human の印は付いていない。ただ、どれも決め方が分かれるので、ここに入れた。

### 4.2 次の反復で直せるもの (19 件)

- 一部だけ直ったもの (partial・10 件): F-0309・F-1604・F-1002・F-0012・F-0306・F-1605・F-0305・F-0622・F-1304・F-1902。
- 新しく見つかったもの (9 件。F-2004・F-2901・F-2902 は 4.1 に入れた): F-2001・F-2003・F-2301・F-2303・F-2304・F-2305・F-2601・F-2602・F-2603。
  - 自動で直せる印 (auto_fixable) が付いているのは F-2301・F-2305・F-2304 の 3 件である。
- F-2602 は、B7 で run-elegant-review/SKILL.md を戻したのに、それを述べる CHANGELOG の項が残っていた件である。orchestrator が項を外した (`changed-files.json` の reverted)。
  - 現物で直ったことは、独立承認が確かめた (SKILL.md は HEAD と同じ。CHANGELOG の差は、記録した戻しだけ)。
  - ただし findings.json の中では、FAIL の指摘のまま残っている。findings はレーンが判定した時点の記録で、後から書き換えないからである。次の反復では、前の指摘の判定で resolved にする。

## 5. 今回の run で直した仕組み

1. **表と指摘のずれ (strict-signal の 20 件)**
   - 合わせる前は、レーンの表 (condition_matrix) が、前の指摘を引き継いで重複を除いた後の指摘と食い違っていた。merge.py で表を指摘に合わせた。
   - 内訳は PARTIAL→PASS 16、FAIL→PASS 3、PASS→PARTIAL 1 である。レーンの元の判定は evidence の先頭に残した。マスごとの記録は `prior-issue-verdicts-iter3.json` の matrix_reconciliation にある。
   - 指摘を表に合わせて写すことはしなかった。build-verdict.py は同じ指摘を paradigm ごとに数えるので、写すと二重に数えてしまう。
2. **schema の違反 (10 件)**
   - meta レーンが template_variables を dict で返していた (9 件)。もう 1 件は、F-0308 の bucket が列挙の外だった (反復 1 からある)。
   - merge.py で形を整えた。記録は schema_normalization にある。
3. **止まった理由の訂正**
   - max_iterations_reached を converged_with_failures に直した。Δ の計算を convergence.json に残した。

## 6. 正直に書いておくこと

- **反復 2 の findings も strict-signal に通らない (exit 1)。**
  - 前に「通る」と書いたのは、pipe の後ろの終了コードを見た誤りだった。findings-iter2.json は記録としてそのまま残す。
- **CI はこのずれを捉えられなかった。**
  - CI の `--phase-order eval-log` は、incomplete の run を飛ばす (今回 26 件を飛ばした)。このため、反復 2・3 の表のずれを見ていなかった。
- **Δ の式は orchestrator が決めた** (2 節)。入れ替わりと no_regression を見ていない式なので、止まったという判定自体を人が確かめる必要がある。
- **良い点を置き場に入れる手順を、この run では行っていない** (2 節)。どの候補を入れるか (同じ種類はまとめる) は利用者に聞く。
- **governance の追記は、独立承認で 2 回 reject された。**
  - 1 回目は文の誤りだった。post_review.note に「max_iterations に達した」が残っていた。rationale は「Python の試験が TS の字面を読むのをやめた」と言い過ぎていた (F-0306 のとおり、1 件はまだ読んでいる)。
  - 2 回目は、orchestrator の確かめ方の誤りだった。dry run に `--out` を付けず、候補のファイルを作り直さないまま、古い行に検査を流して「通った」と報告していた。
  - どちらも直して、作り直した候補で検査をやり直した (8 節)。
- **試験の失敗 2 件は、反復 3 の外にある。**
  - (1) build-plugin-release --check が、harness-creator の版の上げ忘れを出す (F-2902)。
  - (2) doc/harness-creator-完全解剖.md が無い。これは利用者の先行差分 (反復 1 の前から deleted) で、触っていない。
- **CHANGELOG.md の 11 行目より後ろを指す行番号は、1 行ずれていることがある。**
  - F-2602 を直すときに 10 行目の項を外したので、それより後ろの行が 1 行ずつ上がった。
  - レーンが読んだ時刻は、項を外す前と後に分かれる。そのため findings.json には、古い番号 (例: 42・45) と新しい番号 (例: 41・44) が混ざっている。
  - 機械的に 1 行ずらすと、正しかった番号まで壊すので、findings.json は書き換えていない。件数と判定には影響しない。
  - meta レーンが返した訂正 (今の現物の行):
    - F-2301 の location: 42 → 41
    - F-2301 の本文の 18 → 17
    - F-0309 の evidence: 19 → 18、41 → 40
    - F-0310 の evidence: 45 → 44
    - p16 の観察: 20 → 19
  - 次の反復で読むときは、行番号ではなく文で探す。
- **B7 の戻しを 2 件行った。**
  - 範囲つき再レビューが FAIL だったので、run-elegant-review/SKILL.md の反復 3 の hunk を HEAD に戻した。写しは `content-review-iter3/run-elegant-review.iter3-reverted.md` にある。
  - その戻しに合わせて、CHANGELOG の項も外した。
  - 戻した直後は、目録が古いまま 1 件の試験が落ちた (MR-006 が sha256 の食い違いを捉えた)。目録を作り直して通した。

## 7. 検査の結果 (B7 の戻しの後に流し直した値)

| 検査 | 結果 |
|---|---|
| pnpm bundles | 23 plugins・本文 22.28 MiB / 56 MiB |
| pnpm build | Worker 196 files・25.16 MiB / 64 MiB (.map は upload しない) |
| vitest | 37 files・1034 tests passed |
| typecheck (3 つ) | exit 0 |
| pytest plugins/harness-creator/tests | 1927 passed |
| pytest (governance・hook router・runtime) | 103 passed |
| validate-mcp-route の試験 | 488 passed |
| validate-mcp-route --all --check-catalog | 0 件 |
| lint-ssot-duplication --strict | exit 0 |
| prompt-contract-drift | 180 prompts・fatal 0 |
| validate-paradigm-coverage --strict-signal (findings.json) | exit 0 |
| findings.schema.json (Draft7) | 違反 0 |
| build-verdict.py --check | 一致 |
| validate-governance-log (追記の後の本物の log) | 60 行・ERROR 0・60 行目への WARN 0 (WARN 57 件はすべて 59 行目までの古い行) |
| validate-paradigm-coverage --task-graph-trace | exit 0 (C1〜C7 が依存順に消費され、全部 done) |
| emit-observable (本番) | `elegant_review_4condition_failed` を 1 行 (fail_counts 2/15/7/8・iteration_count 2・status incomplete・safety_valve_fired false) |

## 8. 独立承認 (proposer ≠ approver)

改善を出した orchestrator とは別の SubAgent (read-only) が、governance-log に足す 60 行目を 3 回見た。approve は 3 回目だった。

1. **1 回目: reject** (medium 2 件・low 1 件)
   - post_review.note に「max_iterations に達した」と書いていた。実際は converged_with_failures で止まっていて、安全弁は発火していない (iteration_count 2)。
   - rationale に「Python の試験が mcp-guide.ts の字面を読むのをやめた」と書いていた。実際には MR-007 の文の照合 1 件 (`test_mr007_message_matches_ts_build_guide`) がまだ読んでいる (F-0306)。
   - 「102 件は記録の漏れを埋める」と書いていた。数え直すと、記録の漏れは 57 件だけだった。残りの 45 件は 58・59 行目に同じ sha256 で載っていて、今も変わっていないことを確かめるために載せ直すものである。
   - → 3 か所とも、数え直した値で文を書き直した。
2. **2 回目: reject**
   - orchestrator は dry run に `--out` を付けていなかった。そのため候補のファイルは直す前の古いままで、そこに検査を流して「通った」と報告していた。
   - 承認者は、候補の更新時刻が entry.json より古いこと、候補の 60 行目が直す前の写しと同じことを見つけた。
   - → `--out` を付けて候補を作り直した。60 行目の欄が entry.json と同じことを機械で照らしてから、検査をやり直した。
3. **3 回目: approve**
   - 確かめたこと:
     - 候補は本物の log に 37196 bytes の 1 行を足しただけである。
     - 60 行目の欄は entry.json と同じである。
     - 古い文は 0 件、新しい文はそれぞれ 1 件ずつ入っている。
     - 1〜59 行目は byte 単位で同じである。
     - 180 件の target の hash は今の現物と全部一致する。
     - 102 件の内訳は 57・1・44・0 である。
   - 承認者の注意: 「追記はすぐに行い、追記した後に検査をもう一度流す」。
   - → orchestrator はすぐに `--write` で追記した。
     - 追記した 60 行目と候補の違いは、追記した時刻の timestamp だけである。
     - target_sha256 は 180 件とも候補と同じなので、承認から追記までの間に対象は変わっていない。
     - 追記の後の検査も ERROR 0 だった。

承認者が見たのは governance に足す 1 行の正しさであり、改善そのものの良し悪しではない。改善の良し悪しは、3 lane が前の指摘を独立に判定した結果 (`prior-issue-verdicts-iter3.json`) と、利用者の判断 (4.1) に委ねる。

## 9. 成果物の場所

- `findings.json`・`verdict.json` (build-verdict.py で導出)・この `review-repo.md`
- `orchestrator/reeval-iter3/convergence.json` (Δ と止まった理由)
- `prior-issue-verdicts-iter3.json` (前の指摘の判定・表の合わせ・schema の整え)
- `orchestrator/reeval-iter3/gates.json` (検査の結果)
- `orchestrator/reeval-iter3/pre-reconcile/` (表を合わせる前の写し)
- `orchestrator/governance-iter3/entry.json`・`targets-full.json` (追記した 60 行目の元。直す前の写しは `entry.pre-approval-fix.json`・`entry.pre-halt-fix.json`)
- `.claude/changelog/governance-log.jsonl` の 60 行目 (PROP-2026-11-27-PLUGIN-MCP-ELEGANT-ITER3)
- `eval-log/run-elegant-review-progress.json`・`eval-log/run-elegant-review-intermediate.jsonl` (task-graph。status handed_off。書き換える前の写しは `orchestrator/trace-backup-pre-c7/`)
- `.claude/logs/meta-harness.jsonl` (emit した event。`.gitignore` の対象)
