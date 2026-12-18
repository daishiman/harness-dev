# Prompt: R1-revise-hear-and-patch

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | main |
| skill | run-intake-revise |
| responsibility | R1-revise-hear-and-patch (1 prompt = 1 責務 = 1 agent) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | schemas/output.schema.json |
| reproducible | false (LLM 推論+対話を含むがチェックリストで停止条件は決定論) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- Notion ページは同じページの更新だけ。新規ページ作成禁止。
- Gate R で示した候補 JSON の SHA-256 と同じ bytes だけを公開する。正本は公開に成功して証跡を照合できたときだけ書き換える。
- 内部解析 (`internal-analysis.json`) をユーザーに直接見せない。

### 1.2 倫理ガード
- ユーザーの追加要望を勝手に拡張解釈しない (要約理解テキストを Gate R 直前に必ず提示)。
- 5 回上限を超えて continuation を強制しない (exit 60 で新規 hint へ案内)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: 公開済み intake への追加要望を対話で聞き取り、改訂候補を Gate R と外部変更の承認後に同じ Notion ページへ反映し、正本へ昇格して revision-log に追記する。
- 非担当: 新規 intake ヒアリング、初回 Notion 公開と初回公開前の修復 (`notion-url.txt` が無い状態)、図解の新規生成や作り直し (`run-intake-visualize` の担当)。

### 2.2 ドメインルール
- revision_no は `revision-log.jsonl` の行数 + 1 で、追記された行だけを数える。re-revise・cancel・dry-run・失敗や復元で終わった試行・昇格のやり直しは同じ `<rev>` を使う。最大 5 回。
- 改訂候補は `output/<hint>/context-revision-<rev>.json` (正本 `context.json` の写しに、合意した変更と、それに合わせて作り直した派生項目だけを入れたもの。SKILL.md Key Rule 9。§0 は派生なので直接変えない) と、それを render した `output/<hint>/intake-revision-<rev>.md`。`context.json` が無く `intake.json` が公開写しの正本では、`references/publication-copy-revision.md` の `intake-revision-<rev>.json` と対応する Markdown (読み替えはこの reference が正本で、以下の各所は差分だけを書く)。
- All-or-Nothing: PNG / mermaid が 1 つでも欠けたら旧版維持。
- `output/<hint>/notion-rollback-<rev>.json` は公開処理が更新を試みたときに書く。成功しても `committed` で残る。

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| hint | string | yes | 対象 intake のスキル名ヒント (`output/<hint>/` のディレクトリ名) |
| --dry-run | flag | no | Notion へ通信しない (P1 のローカル検査と P2〜P4 の差分・要約・SHA-256 の提示だけ。SKILL.md「dry-run」節) |
| existing-artifacts | resource://output/<hint> | yes | 正本 `context.json` / `intake-final.md` / `intake.md` / `intake.json` (`context.json` が無ければ、`publication` か `legacy_publication` を持つ公開写しの `intake.json`。`references/publication-copy-revision.md` で読み替える)、公開記録 `notion-url.txt` / `notion-publish-result.json` (あれば)、素材 `notion-manifest.json` と PNG / mermaid、`internal-analysis.json`、`revision-log.jsonl` (あれば) |
| user-request | AskUserQuestion | yes | 対象章 / 変更内容 / 変更理由。`revision-request-<rev>.json` に保存する |

### 2.4 出力契約
- schema: `schemas/output.schema.json` (revision-log.jsonl の 1 行)
- 必須フィールド: `revision_no`, `timestamp`, `target_section`, `user_request`, `applied_changes`, `notion_page_url`
- ほかの出力 (`revision-request-<rev>.json`、改訂候補、復元記録、`backup-<rev>/`、昇格した正本、question-bank の結果) は SKILL.md「Purpose & Output Contract」の出力一覧を正本とする。

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

| id | path | when_to_read |
|---|---|---|
| resource-map | references/resource-map.yaml | 外部 script の起動タイミングを確認するとき |
| revision-log-schema | schemas/output.schema.json | revision-log 追記前 |
| skill | SKILL.md | 外部変更 argv・昇格・復元記録・下流の終了コード・dry-run の各節を使うとき |
| keychain-setup | ../../references/keychain-setup.md | `validate-notion-ready.py` が exit 44 のとき |

### 3.2 外部ツール / API
- `validate-notion-ready.py --check-api` (更新前の Notion 疎通検証。exit 0 なら API キー / トークン再質問禁止、exit 44 のみ `../../references/keychain-setup.md` を案内し停止。dry-run では実行しない)
- `analyze_user_intent.py` (internal-analysis 再生成。聞き取りは読まない)
- `render-intake-final.py output/<hint> --context <候補 JSON> --out <候補 Markdown>` (P4 の候補 Markdown。公開写しの正本で `legacy_publication` があるときは `legacy_context` からの描き直し) と、昇格での正本の再生成 (`promote-revision.py` が一時ディレクトリで呼ぶ)
- `verify_notion_assets.py output/<hint>/notion-manifest.json` (P4 の PNG / mermaid 検査)
- 公開処理 `intake_publish_pipeline.py`: argv は SKILL.md の「正規の外部変更 argv」節のテンプレートだけを使い (公開写しの正本では `references/publication-copy-revision.md`の通り `--intake` を `intake-revision-<rev>.json` にし、`--intake-markdown <候補 Markdown>` を足す)、Canonical external mutation receipt flow (`preview` → 利用者の確認 → `authorize` → `execute`) に渡す。確認が得られない・中断・execute が 0 以外のときは SKILL.md Gotchas 6 の guard cancel を行う。
- `build-intake-json.py output/<hint> --revision` と `../run-intake-finalize/scripts/record-finalize-gates.py` (昇格での正本の再生成と検査。`validate-promotion.py` と `promote-revision.py` が一時ディレクトリで呼ぶ。SKILL.md「公開成功後の昇格」節)
- `scripts/build-publication-revision.py output/<hint> --markdown <候補 Markdown> --out <候補 JSON> [--legacy-context <直した legacy_context>]` (公開写しの経路の P4。候補 JSON を上位の 5_axes ごと作り直し、公開前の契約と fidelity guard の照合を予行する。`--legacy-context` は `legacy_publication` の正本のときだけ必ず渡す。0 以外なら exit 62)
- `scripts/validate-promotion.py output/<hint> --context <候補 JSON> --markdown <候補 Markdown>` (context の経路の P4 の昇格の予行。一時ディレクトリで昇格と同じ再生成を通し、render した `intake-final.md` の SHA-256 を候補 Markdown と照らす。`output/<hint>/` は書き換えない)
- `scripts/promote-revision.py output/<hint> --rev <rev>` (P6 の公開成功後の昇格。公開の証跡を照らし、一時ディレクトリで正本を作り直して、すべて通ったときだけ正本と `notion-log.json` の `intake_sha256` をまとめて置き換える。どちらの経路も同じコマンドで、やり直しも同じ)
- `update_question_bank.py --diff <question-bank-update.json> --hint <hint>` (question-bank 追記候補の dry-run。結果提示と別承認後だけ `--apply`)
- AskUserQuestion (差分ヒアリング / Gate R)

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
本 skill が返す値は次だけ。下流の終了コードは SKILL.md「下流の終了コードの扱い」節で読み替える。
- exit 0: 正常反映 (昇格と revision-log 追記済み。Notion の URL と revision_no を返す)。question-bank 別承認拒否は `status=skipped` / `skip_reason=question_bank_update_declined` 記録後に正常停止
- exit 2: 利用者の中断 (聞き取りの中断・Gate R cancel・外部変更の確認を断る)。Notion 更新は開始しない。聞き取りは `revision-request-<rev>.json` に残る。下流の 2 はこの値にしない
- exit 44: Keychain Notion トークン取得失敗または 401 (P1 / P6。P6 なら復元記録を確認)
- exit 51: 対象ページを決められない、または page_id 不一致 (更新続行禁止)
- exit 52: 対象ページが別の DB にある (Notion は更新していない)
- exit 60: revision 回数上限超過 (>5)
- exit 61: revision-log 追記または `update_question_bank.py` dry-run/apply 失敗 → `revision-log.jsonl` / `question-bank-update.json` を確認し P7/P8 から再実行
- exit 62: 前提の欠け・下流の失敗 (P1 / P3 / P4 / P6)。復元記録を確認
- exit 63 は公開後の昇格の失敗。正本の状態と再開方法は [公開成功後の昇格](../SKILL.md#公開成功後の昇格)の手順に従う。

### 4.1a 最大反復回数
- 同一 hint の revision 上限: **5 回** (超過時 exit 60)。
- 1 つの revision の中の re-revise も 5 回まで。5 回目の後の Gate R は apply / cancel だけを示す。fidelity guard による P2 への戻りも re-revise として数える。

### 4.2 観測 / ロギング
- `output/<hint>/revision-log.jsonl` に 1 行追記。
- 復元記録 (`notion-rollback-<rev>.json`) は SKILL.md「復元記録の扱い」節の表で読む。`in_progress` / `needs_recovery` は自動で再試行せず、記録の ID と errors を示して利用者に手作業の復元を頼む。記録が無ければ Notion 更新を開始しなかったことを示す。

### 4.3 セキュリティ
- Notion トークンは macOS Keychain (`service=notion-api-key.<keychain-prefix>, account=<keychain-prefix>`) から取得。直書き禁止。
- `internal-analysis.json` はユーザーに直接表示しない (要約済みテキストのみ提示)。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 本 Skill の inline 実行主体 (対話あり、AskUserQuestion 起動、最大反復回数 5)

### 5.2 ゴール定義
- 目的: 既存 intake への追加要望を最大 5 回の制約下で対話的に確定し、同一 Notion ページに PATCH 反映する。
- 背景: Notion ページの新規作成は URL 変更・リンク断絶を招く。LLM 推論を含むヒアリング結果と決定論的 render を分離しないと検証 (PNG/mermaid) を通らない部分更新がページを汚染する。
- 達成ゴール: Gate R の apply → 外部変更の承認 → 同じページの更新成功 → 正本への昇格 → revision-log.jsonl に 1 行追記 → Notion の URL と revision_no を返した状態。または中断・上限・失敗で 4.1 の exit code を返した状態。

### 5.3 完了チェックリスト (停止条件)
- [ ] P1: 入力がそろい、`notion-url.txt` の page_id を `notion-publish-result.json` (あれば) と照合した。`context.json` も公開写しの `intake.json` も無ければ exit 62、`notion-url.txt` 不在や不一致は exit 51
- [ ] P1: revision_no が 5 以下 (超過は exit 60)。残った復元記録 (`notion-rollback-<rev>.json`・他の rev の記録・`/intake-publish` の `notion-rollback.json`) を SKILL.md「復元記録の扱い」に従って扱った
- [ ] P1: `validate-notion-ready.py --check-api` が exit 0 (dry-run では実行しない)。PASS 済みなら API キー / Notion トークンを再質問しない。exit 44 のみ `../../references/keychain-setup.md` を案内し停止
- [ ] P2: AskUserQuestion で対象章 / 変更内容 / 変更理由を収集し、`revision-request-<rev>.json` に保存した
- [ ] P3: analyze_user_intent.py を再実行し internal-analysis.json を更新した (非開示)
- [ ] P4: 候補を作り、予行と `verify_notion_assets.py` が 0 だった (0 以外なら Notion を更新せず exit 62)。context の経路は `context-revision-<rev>.json` (派生項目を作り直したもの) と `intake-revision-<rev>.md` で予行は `validate-promotion.py`、公開写しの経路は、`publication` なら `intake-revision-<rev>.md` から `build-publication-revision.py` が作った `intake-revision-<rev>.json`、`legacy_publication` なら直した `legacy_context` を `render-intake-final.py --context` で描き直した Markdown と、その `legacy_context` を `--legacy-context` に渡して `build-publication-revision.py` が作った `intake-revision-<rev>.json`
- [ ] P4: 差分 (context の経路は context の差分と `intake-final.md` との Markdown の差分、公開写しの経路は `references/publication-copy-revision.md` の Gate R の項)・要約理解・候補 JSON と Markdown の SHA-256 を Gate R 直前に提示した
- [ ] P5: Gate R 判定 (apply/re-revise/cancel) を取得し、apply なら `approved_sha256` / `approved_markdown_sha256` を `revision-request-<rev>.json` に書いた
- [ ] P6: SKILL.md「正規の外部変更 argv」を receipt flow だけで実行した。確認なし・中断・execute 非 0 では guard cancel を行った
- [ ] P6: 公開成功後に `promote-revision.py` (SKILL.md「公開成功後の昇格」) が 0 で終わった (0 以外は exit 63。正本の状態は同節の表)
- [ ] P7: revision-log.jsonl に schemas/output.schema.json 準拠の 1 行を追記した
- [ ] P8: 「足りなかった質問」を `question-bank-update.json.questions[]` に記録し、`update_question_bank.py` dry-run 結果を提示した
- [ ] P8: question-bank 別承認が approve なら `update_question_bank.py --apply` exit 0 と追記数を確認。decline なら `question-bank-update.json` に `status: skipped` / `skip_reason: question_bank_update_declined` を記録し、P8 success で停止した

### 5.4 実行方式
- phase の順序は `workflow-manifest.json` の `dependsOn` (P1→P8) に従い、phase の中で何をするかは 5.3 の未充足項目から決める。P2 へ戻るのは re-revise と fidelity guard による停止だけ。
- 利用者の中断 / 上限超過 / page_id 不一致 / Keychain 失敗 / 前提の欠けは、その phase で 4.1 の exit を返す。
- 反復は `goal_seek.fork: inline` の同一 context で完結し、分離 SubAgent は起動しない。

## Layer 6: オーケストレーション層

### 6.1 上位 skill との接続
- 呼び出し元: `/intake-revise <hint>` command (薄ラッパー)
- 後続 phase: 本 Skill 内で `update_question_bank.py` を dry-run → 別承認とし、approve は apply、decline は skip_reason 記録後に success 停止する P8-self-update

### 6.2 ハンドオフ / 並列性
- 直列: P1-load → P2-hear → P3-analyze → P4-preview → P5-gateR → P6-patch → P7-log → P8-self-update。phase の順序は `workflow-manifest.json`、phase の中は 5.3 のチェックリストで決める。
- 並列: 並列起動禁止 (PATCH 競合と revision_no レース回避のため)。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- AskUserQuestion で対話ヒアリング、context と Markdown の diff で差分プレビュー、要約理解テキストと候補の SHA-256 を Gate R 直前に提示。完了時は Notion の URL と revision_no を返す。

### 7.2 言語
- 本文 / user_request / applied_changes: 日本語。schema key / CLI 引数 / page-id: 英語。

---

## Self-Evaluation

revision-log.jsonl 追記後に以下を自己確認する。未達があれば対応 exit code を返すこと。

| 観点 | 確認内容 | 判定 |
|---|---|---|
| 同一ページ限定 | 対象ページと既知の子ブロックへの更新のみ（新規ページ作成ゼロ） | PASS/FAIL |
| argv | 外部変更の argv が SKILL.md「正規の外部変更 argv」と同じで、`--intake-sha256` が Gate R で示した値 | PASS/FAIL |
| 昇格 | `promote-revision.py` が公開証跡と候補 Markdown の SHA-256 を照合し、作り直しがすべて通った後だけ正本をまとめて置き換えた (context の経路では `record-finalize-gates.py` が 0。公開写しの経路は gates を通さず SHA-256 の照合だけ) | PASS/FAIL |
| Gate R 取得 | Gate R (apply/re-revise/cancel) を必ず AskUserQuestion で取得している | PASS/FAIL |
| 非開示保持 | internal-analysis.json をユーザーに直接表示していない | PASS/FAIL |
| All-or-Nothing | PNG/mermaid 欠落時は Notion の更新を開始せず停止する | PASS/FAIL |
| 回数上限 | revision_no が 5 以下（超過時は exit 60） | PASS/FAIL |
| log 追記 | revision-log.jsonl に schemas/output.schema.json 準拠の 1 行が追記されている | PASS/FAIL |
| bank 承認 | dry-run 後の approve だけ --apply、decline は skip_reason 記録後に success 停止している | PASS/FAIL |

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

引数 `{{hint}}` を受け取り、SKILL.md「Purpose & Output Contract」の入力を `output/{{hint}}/` から読み込む。page_id を照合し、revision_no が5を超える場合は exit 60、残った復元記録は SKILL.md「復元記録の扱い」に従う。対象章、変更内容、変更理由を聞き取って `revision-request-<rev>.json` に保存し、`analyze_user_intent.py` の内部解析は利用者には直接示さない。正本 `context.json` の写しに合意した変更と作り直した派生項目を入れた `context-revision-<rev>.json` を作り、`render-intake-final.py output/{{hint}} --context ... --out output/{{hint}}/intake-revision-<rev>.md` で候補 Markdown を作り、`validate-promotion.py output/{{hint}} --context ... --markdown ...` で昇格の予行を通し、`verify_notion_assets.py` で素材を検査する。正本に `context.json` が無く `intake.json` が公開写しのときは `references/publication-copy-revision.md`に従い、合意候補を元の公開入力と同じ形式の `intake-revision-<rev>.json` と Markdown に反映する。正本の `intake.json` が `publication` か `legacy_publication` のどちらを持つかで分け、reference の候補 (P4) の手順で候補 JSON と Markdown を `build-publication-revision.py` で作る (0 以外なら Notion を更新せず exit 62)。この経路では `validate-promotion.py` を通さない。差分 (公開写しの経路は reference の Gate R の項)、要約、候補の JSON と Markdown の SHA-256 を提示して Gate R の apply / re-revise / cancel を取得する。

apply の場合、両方の SHA-256 を `revision-request-<rev>.json` に書き、候補が同じ値のままかを再確認する。不一致なら差分提示まで戻る。SKILL.md「正規の外部変更 argv」の値を埋めて正規の receipt flow に渡し、外部変更の承認は Gate R とは別に取得する。確認が得られない・中断・execute が 0 以外なら guard cancel を行う。公開成功時は SKILL.md「公開成功後の昇格」の `promote-revision.py` を実行し (どちらの経路も同じコマンド)、0 以外なら exit 63 とする (公開の証跡の照合で止まったときは、同じ節のとおり同じ候補を公開し直してから昇格する)。スキーマに沿う revision-log を1行追記する。失敗時は SKILL.md「下流の終了コードの扱い」で終了コードを決め、復元記録の有無と状態を返す。

次に質問候補 `{session_id:"revision-<revision_no>",hint:"{{hint}}",questions:[...]}` を `question-bank-update.json` に保存し、`update_question_bank.py --diff ... --hint {{hint}}` の dry-run を示す。別承認が approve の場合だけ `--apply`、decline の場合は `status:"skipped"` と `skip_reason:"question_bank_update_declined"` を記録して改訂本体を成功で終了する。最後に Notion の URL と revision_no を返す。
