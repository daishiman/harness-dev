---
name: run-intake-revise
description: 公開済みのヒアリング結果への追加要望を聞くときや、Gate R と外部変更の承認を経て改訂を同じ Notion ページに反映する場合に使う。
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash(python3 *)
  - AskUserQuestion
kind: run
goal_seek:
  engine: inline
  fork: inline
user-invocable: true
disable-model-invocation: false
effect: external-mutation  # Notion ページ PATCH = 外部変更 (run-notion-intake-publish と同値)
external_mutation_guard: {runtime_ref: "plugin:skill-governance-adapters/scripts/build-external-mutation-guard.py", flow: "preview-confirm-authorize-execute-v1"}
source: plugins/skill-intake
source-tier: internal
last-audited: 2026-12-15
audit-trigger: monthly
hierarchy_level: L1
rubric_refs: []
role_suffix: null
owner: team-platform
since: 2026-05-24
version: 0.1.0
responsibility_refs:
  - prompts/R1-main.md
schema_refs:
  - schemas/output.schema.json
manifest: workflow-manifest.json
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: apply 確定時に output/<hint>/revision-log.jsonl へ追記される 1 行が schemas/output.schema.json 準拠で revision_no/timestamp/target_section/user_request/applied_changes/notion_page_url を充足し、user_request と applied_changes が日本語・schema key/page-id が英語である
      verify_by: lint
    - id: IN2
      loop_scope: inner
      text: revision 上限 / page-id 不一致 / Keychain 失敗 / cancel / revision-log 追記または question-bank 更新失敗を exit code 60/51/44/2/61 で識別できる。Notion 更新途中の失敗では旧ブロックとプロパティの復元を検証し、復元結果を output/<hint>/notion-rollback-<rev>.json に記録する。
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: 本スキルが同一 Notion ページへの PATCH 上書き(新規ページ非作成=URL/リンク保全)に責務を絞り、PNG/mermaid 全揃いの All-or-Nothing と internal-analysis.json 非開示を守りつつ、新規 intake 生成・publish へ逸脱しない設計になっている
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物またはremote mutation previewをmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方またはpreview receiptを提示してからaccept-as-is/diagnoseを記録する。accept-as-isはmutationを実行せずhandoff完了とし、後続sectionを実行しない。

本 skill のこの段階の preview は読み取り専用の下見で、Purpose & Output Contract の「入力」が読めるか、revision の残り回数 (5 から `revision-log.jsonl` の行数を引いた数)、対象 page_id (`notion-url.txt` から抜き出した値と `notion-publish-result.json` の照合結果)、「正規の外部変更 argv」節のテンプレートに入る予定の値を示す。中央 guard の `preview` と `validate-notion-ready.py --check-api` はここでは呼ばず、Notion へ通信しない。accept-as-is は Notion を更新せず、聞き取り・候補・revision-log も作らない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionおよびexternal mutation safety wrapperはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。actual mutationはcanonical preview→hook-confirm→authorize→execute wrapperだけを通し、release/exhaustiveは別の明示eventを必要とする。

<!-- external-mutation-guard-cli:v1 -->
### Canonical external mutation receipt flow (mandatory)

Never execute the external mutation argv directly. Replace every angle-bracket placeholder
with the reviewed value from this run; the central CLI fails closed on missing/invalid values.

Resolve the guard plugin root once, before `preview`. An installed plugin cannot reach a sibling
plugin as `<plugin root>/..`, so never guess that path:

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-plugin-root.py" skill-governance-adapters
```

Use the printed absolute path as `<GUARD_PLUGIN_ROOT>` in `preview`, `authorize` and `execute`
(other Bash is blocked while the confirmation is pending, so do not resolve it again).
If the resolver exits non-zero, stop without any external mutation and tell the user to install
the `skill-governance-adapters` plugin.

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" preview --project-root "$PWD" --entrypoint-ref "plugin:<PLUGIN_NAME>/skills/<SKILL_NAME>/SKILL.md" --target-scope "<TARGET_SCOPE>" --diff-summary "<DIFF_SUMMARY>" --side-effect-summary "<SIDE_EFFECT_SUMMARY>" --command-json '<MUTATION_ARGV_JSON>'
```

Present that official preview output to the user. Only the exact user reply printed by `preview`
may trigger the registered `hook-confirm` producer. Then use the two returned receipt paths:

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" authorize --project-root "$PWD" --preview-receipt "<PREVIEW_RECEIPT_PATH>" --confirmation-receipt "<CONFIRMATION_RECEIPT_PATH>"
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" execute --project-root "$PWD" --authorization-receipt "<AUTHORIZATION_RECEIPT_PATH>" --command-json '<MUTATION_ARGV_JSON>'
```

Do not use an auto-approval flag or invoke the mutation command outside this receipt flow.
<!-- /external-mutation-guard-cli:v1 -->


# run-intake-revise

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。
- 外部変更の確認フックに対応する Claude Code または Codex で公開へ進む。

## Purpose & Output Contract

公開済みの intake (`output/<hint>/` の正本と Notion ページ) への追加要望をチャットで聞き取り、Gate R と外部変更の承認を得て **同じ Notion ページを更新** する。初回公開前の修復 (`notion-url.txt` が無い状態) と図の作り直し (`run-intake-visualize` の担当) は扱わない。

**入力** (すべて `output/<hint>/`):
- 正本: `context.json` (run-intake-finalize が組み立てた render の唯一の入力)、`intake-final.md`、`intake.md`、`intake.json` (render が `notion_target` を照合する)。`context.json` が無く `intake.json` が公開写し (`publication` か `legacy_publication` を持つ。run-intake-finalize の phase 成果物の経路の出力) の正本は `references/publication-copy-revision.md` の読み替えで扱う
- 公開記録: `notion-url.txt` (page_id の出どころ)、`notion-publish-result.json` (あれば page_id を照合する)
- 素材: `notion-manifest.json` と、そこに載った PNG / mermaid (`visuals/`)
- `internal-analysis.json` (利用者に見せない)、`revision-log.jsonl` (あれば)
- 利用者の追加要望 (AskUserQuestion で集める)

公開処理は `--intake` に渡したファイルの置き場所を出力先にするため、改訂候補は必ず `output/<hint>/` に置く。

**出力** (すべて `output/<hint>/`):
- `revision-request-<rev>.json`: 対象章・要望・理由 (`target_section` / `user_request` / `reason`)。Gate R の apply で `approved_sha256` (候補 JSON) と `approved_markdown_sha256` (候補 Markdown) を足す。`analyze_user_intent.py` は聞き取りを読まないため、聞き取りはこのファイルにだけ残る
- 改訂候補: `context-revision-<rev>.json` (正本 `context.json` の写しに、合意した変更と、それに合わせて作り直した派生項目 (Key Rule 9) だけを入れたもの) と `intake-revision-<rev>.md` (候補を render した Markdown)。公開写しの正本では `intake-revision-<rev>.json` と `intake-revision-<rev>.md`
- 更新された Notion ページ (同じ page_id。子ブロックを入れ替え、プロパティを更新する)
- `notion-rollback-<rev>.json`: 更新を試みたときに書く。成功しても `committed` で残る
- `intake-published-<sha256>.json`: 公開に成功した候補の写し (公開処理が書く)
- `backup-<rev>/` (昇格前の正本 4 ファイル。公開写しの正本では 3 ファイル) と、昇格した正本 `context.json` / `intake-final.md` / `intake.md` / `intake.json`。昇格は `notion-log.json` の `intake_sha256` を新しい `intake.json` の SHA-256 に結び直す
- `revision-log.jsonl` への 1 行追記 (`schemas/output.schema.json` 準拠)
- `question-bank-update.json` と `update_question_bank.py` の dry-run / apply 結果
- 公開処理がほかに書くもの: `notion-log.json`、`notion-blocks.json`、`notion-publish-result.json`、`notion-url.txt`、`fidelity-report.md`

**完了条件**: Gate R の apply → 外部変更の承認 → 同じページの更新成功 → 正本への昇格 → revision-log 追記 → question-bank の dry-run と別承認。approve なら `--apply` exit 0、decline なら `question-bank-update.json` に `status: skipped` / `skip_reason: question_bank_update_declined` を記録して止める。どちらも改訂本体は成功 (exit 0) とし、Notion の URL (`notion-url.txt`、無ければ `notion-log.json` の `url`) と revision_no を返す。中断と失敗は「エラー処理」の終了コードで返す。

## Key Rules

1. **回数**: revision_no は `revision-log.jsonl` の行数 + 1 で、追記された行だけを数える。re-revise・cancel・dry-run・失敗や復元で終わった試行・昇格のやり直しは同じ `<rev>` を使う。revision_no が 5 を超えたら exit 60 で新規 `/intake` を案内する。
2. **re-revise の上限**: 1 つの revision の中で re-revise は 5 回まで。5 回目の後の Gate R は apply / cancel だけを示す。
3. **All-or-Nothing**: PNG / mermaid が 1 つでも欠けたら Notion を更新せず旧版を保つ。P4 で `verify_notion_assets.py` を実行し、公開処理の中でも同じ検査が走る。
4. **同じページの更新**: 新しいブロックをすべて追加 → プロパティを更新 → 旧ブロックを退避 → ページの子ブロックの並びと数が新しいブロックの ID と一致することを確かめて `committed` にする。途中で失敗したら追加したブロックを消し、旧ブロックと旧プロパティを戻して照合し、結果 (`restored` / `needs_recovery`) を復元記録に書く。
5. **承認した bytes だけを公開する**: Gate R で示した候補 JSON の SHA-256 を「正規の外部変更 argv」に入れる。公開処理は SHA-256 が合わない入力を拒む。正本は公開に成功して証跡を照合できたときだけ書き換える。
6. **内部解析は見せない**: `internal-analysis.json` をそのまま見せない。Gate R の直前に「あなたの追加要望をこう理解しました」という要約だけを示す。
7. **日本語成果物**: 本文・revision-log の `user_request` / `applied_changes` は日本語、schema key / CLI 引数 / page_id は英語。
8. **question-bank は別承認**: 新しい質問候補を `question-bank-update.json` の `questions[]` に書き、`update_question_bank.py` をまず dry-run する。承認されたときだけ `--apply`。拒否なら同じ JSON に `status: skipped` / `skip_reason: question_bank_update_declined` を足して P8 を成功で止め、Notion の更新と revision-log を戻さない。
9. **派生項目は作り直す**: 候補に入れるのは、合意した変更と、その変更から決まる派生項目だけ。派生項目は `../../references/intake-final-source-map.yaml` の規則で作り直す。`executive_summary.true_purpose` (`purpose.true_purpose` と同じ値)・`executive_summary.handoff_mode`・`executive_summary.design_choices`・`meta.vocabulary_tier`・`meta.status` (`summary.json` の approved から決まる値)・`meta.value_realized_score`・`notion_db_properties` がこれに当たる。§0 (`executive_summary`) は派生なので直接は変えない。`notion_target`・`meta.generated_at`・`artifacts` は変えない。派生して変わった項目は、P4 の差分で合意した変更と分けて示す。`design_choices` は書き方が自由で機械では照らさないので、採用した選択肢を変えたら作り直し、前後の値を示す。公開写しの経路は `references/publication-copy-revision.md` の「候補 (P4)」と「§0 の読み替え」で読み替える。

## 正規の外部変更 argv

外部変更の argv はこのテンプレート 1 つだけとし、`prompts/R1-main.md` などはここを参照する。公開写しの正本では `references/publication-copy-revision.md` の読み替えだけを加える。`<PLUGIN_ROOT>` は Runtime root contract で解決した absolute path、`<sha256>` は Gate R で示した `context-revision-<rev>.json` の SHA-256、`<page_id>` は P1 で照合した値に置き換える。

```bash
MUTATION_ARGV_JSON='["python3","<PLUGIN_ROOT>/scripts/intake_publish_pipeline.py","--intake","output/<hint>/context-revision-<rev>.json","--intake-sha256","<sha256>","--manifest","output/<hint>/notion-manifest.json","--revise","--page-id","<page_id>","--rollback-out","output/<hint>/notion-rollback-<rev>.json"]'
```

- `--intake` は改訂候補を指す。`--intake-sha256` と bytes が合わなければ公開処理は exit 2 で止まり、Notion を更新しない。
- `--revise` と `--page-id` で新しいページを作らせない。`--rollback-out` は revision ごとの復元記録を指す。
- 公開処理自身の `--dry-run` と `--skip-assets` は使わない。
- この argv は Canonical external mutation receipt flow の `--command-json` にだけ渡す。`<TARGET_SCOPE>` は対象ページの URL、`<DIFF_SUMMARY>` は Gate R の要約、`<SIDE_EFFECT_SUMMARY>` は「同じ Notion ページの子ブロックとプロパティを入れ替える」とする。

## 公開成功後の昇格

公開処理 (guard の `execute`) が 0 で終わったら、`record-promotion.py` で候補を正本にする。正本の書き換えはここでだけ行う。どちらの経路でも同じコマンドを使い、経路は script が正本から決める。

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-intake-revise/scripts/record-promotion.py" output/<hint> --rev <rev>
```

script は次の順に行う。正本に触れるのは 5 だけで、1〜4 で止まれば正本は変わらない。

1. 公開の証跡を照らす。`revision-request-<rev>.json` に Gate R の承認値 (`approved_sha256`・`approved_markdown_sha256`) があり、公開処理が書いた `intake-published-<approved_sha256>.json` (標準出力の `intake_published_path`) の SHA-256 が `approved_sha256` と同じで、`notion-log.json` と `notion-publish-result.json` の `published_input_sha256` も同じ値 (最後の公開がこの候補) であること。`revision-log.jsonl` に `<rev>` の行がある改訂は昇格し直さない。
2. 一時ディレクトリで正本を作り直す。context の経路では、公開した写しを `context.json` にして、run-intake-finalize と同じ再生成 (render → `intake.md` へ写す → `build-intake-json.py --revision` → `record-finalize-gates.py`) を通す。`--revision` は Gate R で承認した context を正本として写し、目的文 (`true_purpose`・`underlying_motivation`) と Phase 5 の `purpose.json` との照合と、今の `question-bank.md` での重複の数え直しだけを外す (目的文は改訂で言い直せるうえ、元の run が bank へ apply した後は重複の数が変わるため)。§3 の `techniques_used` は P5 で使った技法の履歴なので改訂では変えず、`purpose.json` と違えば P5 へ戻して止まる (技法を変えたいときは、この skill の範囲外として P5 のやり直しを案内する)。v2 schema と cross-field rule の検査は Phase 9 と同じ。公開写しの経路は `references/publication-copy-revision.md` の「昇格」で読み替える。
3. 新しい `intake-final.md` の SHA-256 が `approved_markdown_sha256` (Gate R で示した `intake-revision-<rev>.md` の値) と同じことを確かめる。
4. `backup-<rev>/` が無ければ、昇格前の正本 4 ファイル (`context.json` / `intake-final.md` / `intake.md` / `intake.json`。公開写しの正本では 3 ファイル) を写して作る。あれば上書きしない。その `<rev>` で最初に昇格を試みたときの正本を残すため。
5. 作り直した正本と、`intake_sha256` を新しい `intake.json` の SHA-256 に結び直した `notion-log.json` を、まとめて置き換える。`intake.json` と `notion-log.json` を最後に置き換えるので、途中で止まっても run-intake-next-action の照合は公開済みとみなさない。置き換えの途中で落ちたら、置き換えた分を元の bytes に戻す。

| exit | 正本 | 次の行動 |
|---|---|---|
| 0 | 昇格した | P7 へ進む |
| 1 | この実行の前のまま (1〜4 で止まった、または 5 の途中で落ちて戻した) | stderr の理由を示して exit 63 |
| 2 | この実行の前のまま (入力が無い・経路が決まらない) | exit 63 |
| 3 | 一部だけ置き換わり、戻し切れなかった (stderr に残ったファイル) | exit 63。原因 (書き込み権限・空き容量など) を直して同じコマンドをやり直す |

Notion は承認した内容に更新済みなので、やり直しでは公開しない。やり直しは同じコマンドでよい。作り直しは公開した写しから行い、正本の今の状態に左右されないので、途中で止まった後でも、昇格が済んだ後でも同じ結果になる。ただし 1 の照合で止まった exit 1 (stderr が「承認した候補の公開を記録していない」。`published_input_sha256` を記録する前の版の公開処理が書いた証跡もこれに当たる) は、証跡を書くのが公開処理だけなので、同じコマンドをやり直しても通らない。同じ候補で P4 から再開し、P6 の receipt flow をもう一度通して公開の証跡を取り直してから昇格する。

(context の経路) P4 の `validate-promotion.py` が同じ候補で同じ再生成 (同じコード) をすでに通しているので、2・3 で落ちる原因は、P4 の後に `output/<hint>/` の入力 (`interview.json`・`summary.json`・`intake-request.json` など) が変わったか、環境の失敗 (書き込み権限や空き容量) のどちらかになる。原因を直して同じコマンドをやり直し、P7 へ進む。公開写しの経路で止まる原因は `references/publication-copy-revision.md` の「昇格」に書く。

原因を直しても 2・3 が候補の内容のせいで通らないとき (context の経路の exit 1) は、次の出口を使う。このとき Notion は承認した候補、正本は昇格前のままで、revision-log に行は無い。

1. `notion-rollback-<rev>.json` を `notion-rollback-<rev>.superseded.json` へ移す。P1 が「前回の中断からの再開」に入らないようにするため。
2. 同じ `<rev>` で P2 からやり直す。直した候補を P4 の予行に通し、Gate R と receipt flow を経て、同じページをもう一度更新する。公開処理が拒むのは `in_progress` / `needs_recovery` の記録だけなので、移した記録は妨げにならない。

## 復元記録の扱い

`notion-rollback-<rev>.json` は公開処理が Notion の更新を試みたときに書く。`/intake-publish` は同じページの更新を `notion-rollback.json` に書く。P1 ではそれと他の rev の記録も見る (名前が `.resolved.json`・`.superseded.json` で終わる記録は除く)。`in_progress` / `needs_recovery` があれば、どの記録でも下の表のとおり手作業の復元を案内して exit 62 にする。`status` ごとに次のように扱う。

| status | 意味 | 次の行動 |
|---|---|---|
| `unchanged` | 更新前の読み取りで止まり、ページは変わっていない | そのまま再試行してよい |
| `restored` | 途中で失敗したが、旧ブロックと旧プロパティへ戻したことを照合済み | 再試行してよい |
| `committed` | 新しいブロックへの入れ替えと照合が済んだ | 公開処理が 0 なら昇格して P7 へ。0 以外 (結果の書き込み失敗など) なら Notion は候補の内容なので、同じ候補を receipt flow にもう一度通して公開証跡を得る |
| `in_progress` / `needs_recovery` | 更新が中断した、または戻し切れなかった | 自動で再試行しない (公開処理は「未解決の復元記録があります」で exit 1 になる)。`original_block_ids` / `original_properties` / `added_block_ids` / `attempted_archives` / `remaining_block_ids` / `errors` を示し、利用者が Notion 上で (ページの履歴か記録の ID を使って) 戻す。利用者が戻したと答えたら、記録を名前が `.resolved.json` で終わるファイル (例 `notion-rollback-<rev>.resolved.json`) へ移してから再試行する。`/intake-publish` はそれ以外の名前の記録を未解決として数える |
| 記録なし | 公開処理が Notion を更新する前に止まった | Notion は変わっていない |

### 前回の中断からの再開

P1 で `notion-rollback-<rev>.json` が `committed` のまま残り、revision-log に `<rev>` の行が無いなら、前回は公開まで進んで記録の前に止まっている。`revision-request-<rev>.json` の `approved_sha256` を使って再開する。

- `intake-published-<approved_sha256>.json` がある: 「公開成功後の昇格」のコマンドを実行する。昇格が済んでいても同じ結果になるので、正本の状態を見て途中から始める必要はない。0 なら P7 へ進む。1 の照合で止まったら (更新前の版で止まった公開の証跡など)、同じ節の「ただし」のとおり公開し直す。
- 無い: 公開処理が Notion の入れ替えの後に 0 以外で終わった。Notion は候補の内容なので、同じ候補で P4 から再開し、P6 の receipt flow をもう一度通す。

## 下流の終了コードの扱い

本 skill が返す終了コードは「エラー処理」の表のものだけ。下流の script の終了コードは次のように読み替える。exit 2 は利用者の中断を表す本 skill だけの値で、下流の 2 をそのまま返さない。

| 下流 | 下流の終了コード | 本 skill の扱い |
|---|---|---|
| `validate-notion-ready.py --check-api` | 44 | exit 44 |
| `validate-notion-ready.py --check-api` | 1 / 2 / 3 (DB 取得失敗・設定や DB 指定の欠け・mmdc 不在) | exit 62 |
| `analyze_user_intent.py`・候補の `render-intake-final.py`・`validate-promotion.py`・`build-publication-revision.py`・`verify_notion_assets.py` | 0 以外 | exit 62 (Notion は変わっていない) |
| 公開処理 (guard の `execute` 経由) | 44 / 51 / 52 | 同じ値で返す。44 は更新の途中でも起こるので復元記録を確かめる |
| 公開処理 | 2 で、今回の execute が書き直した `notion-log.json` の `stage` が `fidelity_guard` (入力の SHA-256 の不一致などで止まったときは log を書かないので、execute の前に控えた更新時刻から変わっていない log は読まない) | `fidelity-report.md` を示して P2 へ戻る (re-revise として数え、revision_no は進めない)。利用者が続けないなら exit 62 |
| 公開処理 | それ以外の 0 以外 | exit 62。復元記録を「復元記録の扱い」に沿って読む |
| `record-promotion.py` (昇格) | 1 / 2 / 3 | exit 63 (正本の状態は「公開成功後の昇格」の表) |

execute が 0 以外で終わったとき、外部変更の確認が得られなかったとき、利用者が中断したときは、先に Gotchas 6 の guard cancel を行う。

## dry-run (`--dry-run`)

`--dry-run` は差分を見るだけの実行で、Notion へ通信しない。

- `validate-notion-ready.py` は実行しない。P1 のローカルの検査 (入力・page_id の照合・回数・残った復元記録) は行う。
- P2〜P4 (聞き取り、`analyze_user_intent.py`、候補 JSON と Markdown、予行 (context の経路は `validate-promotion.py`、公開写しは `build-publication-revision.py`。`legacy_publication` は旧形式で描き直した Markdown と `--legacy-context` を渡す)、`verify_notion_assets.py`) を行い、差分・要約・SHA-256 を示す。
- Gate R・receipt flow・公開処理は使わない (公開処理自身の `--dry-run` も使わない)。revision-log 追記・昇格・question-bank の apply も行わず、revision_no を進めない。
- 候補ファイルは残り、次の実行で作り直す。終了コードは 0、利用者の中断なら 2。

## ゴールシーク実行

### Goal
既存 intake への追加要望を回数の上限の中で確定し、Gate R と外部変更の承認を得て同じ Notion ページに反映し、正本を公開した内容へ昇格して revision-log.jsonl に 1 行追記した状態。途中で止まった場合は、復元記録の状態と終了コードを返した状態。

### Why
Notion ページを作り直すと URL が変わりリンクが切れるため、同じページを更新する。聞き取り (LLM 推論) と決定論の render を分け、承認した bytes を SHA-256 で公開処理まで運ばないと、利用者が見た差分と違う内容や、素材の欠けた内容がページに載る。

### 完了チェックリスト (停止条件)

phase の順序は `workflow-manifest.json` の `dependsOn` (P1→P8) に従い、phase の中で何をするかはこのチェックリストの未充足項目から決める。P2 へ戻るのは re-revise と fidelity guard による停止だけ。

- [ ] P1: 「入力」がそろっている。`context.json` も公開写しの `intake.json` も無ければ run-intake-finalize を先に実行するよう案内して exit 62、`notion-url.txt` が無ければ初回公開前で対象外なので exit 51
- [ ] P1: `notion-url.txt` から page_id (ハイフンを除いた 32 桁の 16 進) を取り出し、`notion-publish-result.json` があればその `page_id` と照合した。違えば exit 51
- [ ] P1: revision_no (`revision-log.jsonl` の行数 + 1) が 5 以下。超えたら exit 60
- [ ] P1: 復元記録 (`notion-rollback-<rev>.json`・他の rev の記録・`/intake-publish` の `notion-rollback.json`) が残っていれば「復元記録の扱い」に従った (`in_progress` / `needs_recovery` は手作業の復元を案内して exit 62、`committed` は「前回の中断からの再開」へ)
- [ ] P1: `validate-notion-ready.py --check-api` が exit 0 (dry-run では実行しない)。PASS 済みなら API キーを再質問しない
- [ ] P2: AskUserQuestion で対象章 (§1〜§11。§0 は対象章にせず、公開写しの経路では reference の §0 の読み替えに従う) / 変更内容 / 変更理由を集め、`revision-request-<rev>.json` に書いた
- [ ] P3: `analyze_user_intent.py` を実行し `internal-analysis.json` を作り直した (見せない)
- [ ] P4 (context の経路): `context.json` の写しに、合意した変更と作り直した派生項目 (Key Rule 9) を入れた `context-revision-<rev>.json` を作り、候補の `render-intake-final.py` が 0 で終わった
- [ ] P4 (公開写しの経路): `references/publication-copy-revision.md` の候補の手順で合意した変更を入れ (`legacy_publication` は `legacy_context` を直して `render-intake-final.py --context` で描き直し)、`build-publication-revision.py` (候補 JSON の作り直しと fidelity guard の予行。旧形式は `--legacy-context` 付き) が 0 で終わった。0 以外なら Notion を更新せず exit 62
- [ ] P4 (context の経路): `validate-promotion.py` (昇格の予行) が 0。一時ディレクトリで「公開成功後の昇格」の 2 と同じ再生成 (同じコード。render → `intake.md` へ写す → `build-intake-json.py --revision` → `record-finalize-gates.py`) を通し、render した `intake-final.md` の SHA-256 が候補 Markdown と同じことを確かめる。0 以外なら Notion を更新せず exit 62
- [ ] P4: `verify_notion_assets.py` が 0 (PNG / mermaid がすべてある)。0 以外なら Notion を更新せず exit 62
- [ ] P4: 対象章の差分 (context の経路は context の差分と `intake-final.md` との Markdown の差分、公開写しの経路は `references/publication-copy-revision.md` の Gate R の項。どちらも派生した変更は分けて)、要約した理解、候補 JSON と Markdown の SHA-256 を示した
- [ ] P5: Gate R で `apply` / `re-revise` / `cancel` を得た (re-revise は 5 回まで)。apply なら `approved_sha256` と `approved_markdown_sha256` を `revision-request-<rev>.json` に書いた
- [ ] P6: 「正規の外部変更 argv」を作り、receipt flow (preview → 利用者の確認 → authorize → execute) だけで実行した。確認が得られない・中断・execute が 0 以外のときは guard cancel を行った
- [ ] P6: 公開処理が 0 で終わり、`record-promotion.py` (「公開成功後の昇格」) が 0 で終わった (公開写しの経路は再生成せず、`record-finalize-gates.py` を通さない。`references/publication-copy-revision.md` の昇格)
- [ ] P7: `revision-log.jsonl` に `{revision_no, timestamp, target_section, user_request, applied_changes, notion_page_url}` を 1 行追記した
- [ ] P8: 「足りなかった質問」を `question-bank-update.json` の `questions[]` に書き、`update_question_bank.py` の dry-run 結果を示した
- [ ] P8: 別承認が approve なら `update_question_bank.py --apply` exit 0 と追記数を確かめた。decline なら `status: skipped` / `skip_reason: question_bank_update_declined` を書き、P8 を成功で止めた
- [ ] 全体: `internal-analysis.json` をそのまま見せていない
- [ ] 全体: Notion の URL と revision_no を返した

### 参考: 主要 script 起動例

```bash
# P1: Notion の疎通 (dry-run では実行しない)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-notion-ready.py" --check-api

# P3: 内部解析の再実行 (聞き取りは読まない)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/analyze_user_intent.py" output/<hint>

# P4: 改訂候補の Markdown (正本は書き換えない)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/render-intake-final.py" output/<hint> --context output/<hint>/context-revision-<rev>.json --out output/<hint>/intake-revision-<rev>.md

# P4: 昇格の予行 (一時ディレクトリで昇格と同じ再生成を通す。output/<hint> は書き換えない)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-intake-revise/scripts/validate-promotion.py" output/<hint> --context output/<hint>/context-revision-<rev>.json --markdown output/<hint>/intake-revision-<rev>.md

# P4 (公開写しの経路): 候補 JSON を候補 Markdown から作り直し、fidelity guard と同じ照合を予行する (validate-promotion.py の代わり。旧形式は --legacy-context <直した legacy_context> を足す)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-intake-revise/scripts/build-publication-revision.py" output/<hint> --markdown output/<hint>/intake-revision-<rev>.md --out output/<hint>/intake-revision-<rev>.json

# P4: PNG / mermaid の All-or-Nothing 検査
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify_notion_assets.py" output/<hint>/notion-manifest.json

# P4: Gate R で示す SHA-256 (公開写しの経路では context-revision-<rev>.json を intake-revision-<rev>.json に読み替える)
python3 -c 'import hashlib,sys; [print(hashlib.sha256(open(p,"rb").read()).hexdigest(), p) for p in sys.argv[1:]]' output/<hint>/context-revision-<rev>.json output/<hint>/intake-revision-<rev>.md

# P6: 公開成功後の昇格 (公開処理が 0 で終わった後だけ。どちらの経路も同じ。やり直しも同じコマンド)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-intake-revise/scripts/record-promotion.py" output/<hint> --rev <rev>

# P8: question-bank 追記候補の機械プレビュー (questions=[] でも実行)
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/update_question_bank.py" --diff output/<hint>/question-bank-update.json --hint <hint>

# 上の dry-run 結果を示し、question-bank 変更を別承認された場合だけ実行
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/update_question_bank.py" --diff output/<hint>/question-bank-update.json --hint <hint> --apply

# 別承認を拒否したら --apply せず、question-bank-update.json へ {"status":"skipped","skip_reason":"question_bank_update_declined"} を追記して exit 0 で停止
```

Step/Gate の機械可読定義は `workflow-manifest.json` (P1-load / P2-hear / P3-analyze / P4-preview / P5-gateR / P6-patch / P7-log / P8-self-update) を参照。

## Gotchas

1. **page_id の不一致と別 DB は止める**: `notion-url.txt` と `notion-publish-result.json` の page_id が違う、または公開処理が `--page-id` と公開記録の食い違いを見つけたら exit 51。対象ページが別の DB にあれば公開処理は Notion を更新せず 52 で止まるので、exit 52 で返す。どちらも新しいページを作って続けない。
2. **Keychain / API キーは再質問しない**: 更新の前に `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-notion-ready.py" --check-api` を 1 度だけ実行する。exit 0 なら API キー / Notion トークンは確認済みとし、利用者へ再入力を求めない。exit 44 (`service=notion-api-key.<keychain-prefix>, account=<keychain-prefix>` 未登録、または 401) のときだけ `../../references/keychain-setup.md` を案内して止める。
3. **回数はリセットしない**: revision_no は追記された行だけで決まる。5 を超えたら exit 60 で新しい hint へ移る。
4. **cancel で残るもの**: 聞き取りの中断・Gate R の cancel・外部変更の確認を断ることは exit 2 で、Notion は更新しない。書き終えた聞き取りは `revision-request-<rev>.json` に、候補は `context-revision-<rev>.json` / `intake-revision-<rev>.md` に残る (`internal-analysis.json` は聞き取りを読まない)。次の実行は同じ `<rev>` で作り直す。
5. **fidelity guard で止まったら**: 公開処理が `fidelity_guard` で 2 を返したら `output/<hint>/fidelity-report.md` を示して P2 へ戻る。初回公開前の修復は本 skill の範囲外。
6. **guard の preview を残さない**: preview の後に確認が得られない、利用者が中断した、または execute が 0 以外で終わったら、次を実行して待機中の preview を取り消す。取り消さないと preview が残り、900 秒のあいだ receipt flow 以外の Bash が止まる。

   ```bash
   python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" cancel --project-root "$PWD" --preview-receipt "<PREVIEW_RECEIPT_PATH>"
   ```

7. **question-bank の暗黙更新禁止**: Gate R は Notion 更新の承認であり、question-bank 更新の承認を兼ねない。dry-run と別承認なしに `--apply` を実行しない。別承認を拒否しても改訂本体を失敗にも巻き戻しにもしない。

## Additional Resources

- `workflow-manifest.json` — Phase (P1-P8) / Gate (C1-C8) / 終了コード / resource の機械可読定義
- `schemas/output.schema.json` — revision-log.jsonl の 1 行スキーマ
- `prompts/R1-main.md` — R1 責務プロンプト (7 層 Markdown、聞き取りと更新の制御)
- `references/resource-map.yaml` — 使う script と読む時期 (machine-readable)
- `../../references/keychain-setup.md` — exit 44 のときの Keychain 登録手順
- `../../scripts/update_question_bank.py` — question-bank 追記候補の dry-run / 明示承認後 apply
- `references/publication-copy-revision.md` — `context.json` が無い公開写しの正本を改訂するときの読み替えの正本 (候補の作り直しと予行・§0・Gate R・argv の `--intake-markdown`・再生成しない昇格)
- `scripts/validate-promotion.py` — P4 の昇格の予行 (一時ディレクトリで再生成を通し、候補 Markdown の SHA-256 と照らす)
- `scripts/record-promotion.py` — P6 の公開成功後の昇格 (公開の証跡を照らし、一時ディレクトリで正本を作り直して、すべて通ったときだけ正本と `notion-log.json` の `intake_sha256` をまとめて置き換える)
- `scripts/build-publication-revision.py` — 公開写しの経路の P4 (候補 Markdown から候補 JSON を作り直し、公開前の契約と fidelity guard の照合を予行する)
- `../run-intake-finalize/SKILL.md` — 昇格で使う再生成 (render → `intake.md` へ写す → `build-intake-json.py --revision` → `record-finalize-gates.py`) の正本

## エラー処理 (exit code)

`revision-log` 追記失敗と question-bank dry-run/apply 失敗はどちらも **exit 61** とし、P7/P8 から再開する。

| exit | 意味 | phase | 対処 |
|---|---|---|---|
| 0 | 反映済み | P8 | Notion の URL と revision_no を返す。question-bank の別承認拒否も skip_reason を記録すれば正常終了 |
| 2 | 利用者の中断 (聞き取りの中断・Gate R の cancel・外部変更の確認を断る)。本 skill だけが返し、下流の 2 は読み替える | P2 / P5 / P6 | Notion は更新しない。preview の後なら guard cancel を行う |
| 44 | Keychain の Notion トークン取得失敗、または 401 | P1 / P6 | `../../references/keychain-setup.md` を案内する。P6 なら復元記録を確かめる |
| 51 | 対象ページを決められない、または page_id の不一致 | P1 / P6 | 新しい hint で `/intake` を案内する |
| 52 | 対象ページが別の DB にある (Notion は更新していない) | P6 | 公開記録と設定の DB を確かめる |
| 60 | revision 回数上限超過 (>5) | P1 | 新しい hint へ移る |
| 61 | revision-log 追記または `update_question_bank.py` dry-run/apply の失敗 | P7 / P8 | `revision-log.jsonl` と `question-bank-update.json` を確かめ、直した後に P7/P8 から再実行する |
| 62 | 前提の欠け・下流の失敗 | P1 / P3 / P4 / P6 | 「下流の終了コードの扱い」と復元記録を確かめる |
| 63 | 公開後の昇格の失敗 (`record-promotion.py` が 0 以外。正本の状態は「公開成功後の昇格」の表) | P6 | 公開はせず、原因を直して `record-promotion.py` だけをやり直し、P7 へ進む。公開の証跡の照合で止まったときだけは「公開成功後の昇格」のとおり公開し直す |
