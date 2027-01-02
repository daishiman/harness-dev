---
name: run-contract-finalize
description: 業務委託契約書の下書きを確認後に提出用PDFを生成して確定したいとき、ユーザーの明示指示でdraftをcompletedへ遷移したいときに使う。
disable-model-invocation: true
user-invocable: true
allowed-tools: [Read, Bash(python3 *)]
kind: run
version: 0.3.0
goal_seek:
  engine: inline
  fork: inline
owner: harness maintainers
since: 2026-05-30
role_suffix: generator
hierarchy_level: L1
rubric_refs:
  - "../../lib/slack_poll.py"
  - "../../lib/render.py"
responsibility_refs: [prompts/R1-approve-and-finalize.md, ../../agents/contract-finalize-agent.md, scripts/finalize.py]
prompt_ssot: prompts/R1-approve-and-finalize.md
effect: external-mutation
external_mutation_guard: {runtime_ref: "plugin:skill-governance-adapters/scripts/build-external-mutation-guard.py", flow: "preview-confirm-authorize-execute-v1"}
source: output/contract-generator-v2/(slack-2phase-design.md, refactor-plan.md)
source-tier: internal
last-audited: 2026-05-30
audit-trigger: on-change
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: 明示指示(本文「守ること」の定義)で finalize を実行した draft 行のみ completed 化され PDF_URL が書き戻る一方、未実行の draft 行は draft のまま保持される(pull型の誤確定なし)ことを --dry-run と台帳観測で機械検証できる。
      verify_by: lint
    - id: IN2
      loop_scope: inner
      text: 生成PDFが法務承認済書式を保ち黄色除去のみ(条文非改変)で、台帳ステータス遷移が冪等(completed 二重書き込みを起こさない)であることを finalize 単発実行で検証できる。
      verify_by: test
    - id: OUT1
      loop_scope: outer
      text: 「発火条件は明示指示のみ・Slack✅/OK は発火条件でない(pull型)・自動実行で確定しない」という中核ゲート設計が SKILL.md/prompt SSOT/agent アダプタ/scripts まで一貫し、確認と確定のライフサイクル分離というユーザ目的を常駐デプロイ不要・再入可能な形で最適反映している。
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# run-contract-finalize

## Purpose & Output Contract
`run-contract-generate` が作った台帳の `draft` 行と後方互換の `approved` 行を確定する。黄色を除いた提出用 PDF を個人・法人別のフォルダへ保存し、Slack の通知スレッドに再共有して、台帳に `PDF_URL` と `completed` を記録する。

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ最も近い祖先を探す。manifest の `name` が `contract-generator` であることを確認し、論理 `PLUGIN_ROOT` とする。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- 作業の project root は `${CLAUDE_PROJECT_DIR:-$PWD}` で決める。確認フックが参照するセッションの `cwd` と receipt flow の `$PWD` がそろうよう、同じプロジェクトのルートで guard を使う。
- `prompts/` 配下はこのowner Skill契約を継承する。
- 読み取り専用の処理を独立したコンテキストに任せる場合は、明示指示を受けた親の会話から [contract-finalize-agent](../../agents/contract-finalize-agent.md) を起動できる。plugin 経由の名前は `contract-generator:contract-finalize-agent`、Codex の TOML 名は `contract_finalize_agent`。担当範囲と返却項目は [R1 の 5.1](prompts/R1-approve-and-finalize.md#51-担当-agent) に従う。実際の確定はメインコンテキストだけが Post-choice の receipt flow を通して行う。

## 守ること
- 確定の発火条件(人のゲート)は「明示指示」だけ: 利用者が、使っているエージェント製品(Claude Code・Codex・Antigravity・Grok のどれか)の会話で内容を確かめたうえ finalize を明示的に指示した 1 回の実行。本文の「明示指示」はこの定義を指す。Slack の ✅/OK は発火条件ではない(通知と任意の承認記録だけ)。
- cron・/loop などの自動実行で finalize を起こさない。finalize は `draft` 行も確定するので、自動実行は利用者が見ていない下書きまでPDFにしてSlackへ再共有し `completed` にする。外部変更の guard(preview→確認→authorize→execute)も通らない。
- PDFは法務承認済書式を維持(黄色除去のみ)。条文は改変しない。
- Service Account 鍵（Drive・Sheets）と Slack Bot Token は Keychain に保存し、平文で出力しない。[セットアップ](../../README.md)を参照。機微情報の扱いは [R1 の 4.3](prompts/R1-approve-and-finalize.md#43-セキュリティ) に従う。
- 状態は台帳(単一真実源)で引き継ぐ。スキル間結合は台帳ステータス列のみ。
- 任意の poll を使う場合の承認検知は台帳 `Slack_メッセージTS` を突合キーに `reactions.get`/`conversations.replies` を読む。`conversations.replies` は、確定時に元スレッドの共有済み PDF を照合するときにも読む。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物またはremote mutation previewをmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方またはpreview receiptを提示してからaccept-as-is/diagnoseを記録する。accept-as-isはmutationを実行せずhandoff完了とし、後続sectionを実行しない。

外部変更のプレビューには [R1 の 3.2](prompts/R1-approve-and-finalize.md#32-外部ツール--api) の `--dry-run` を使い、確定する行と遷移の予定を示す。guard の `preview` は pending を作るので Post-choice で実行する。

## Gotchas

- 確定は一回の承認につき個人または法人の一行だけを対象にする。台帳を一覧表示した場合も、選んだ行の下書きリンク、文書版、プレビューの SHA-256 を確定用の引数に含める。文書版や共有先が変わった場合は新しいプレビューを確認する。
- 台帳に承認対象の Drive ファイル ID を予約してから PDF を発行する。再実行では同じ ID を使う。元の通知スレッドに同じ Bot が同じ PDF を共有済みなら、台帳更新から再開する。Slack が送信を拒否したときは、原因を解消して同じ行の確定をやり直す。
- Slack の投稿結果が不明な場合は、再実行で元スレッドの返信を照合する。投稿が確認できれば台帳の更新を続ける。返信が見つからない、または一覧を取得できない場合は「確認が必要」として結果とログに残す。通知と同じ Bot、同じスレッド、同じ PDF ID を利用者が確認するまで再送を保留する。
- Slack トークンを取得できなければ、未投稿の状態で停止する。認証設定を直してから同じ行と承認値で再実行する。
- 元の実行が止まったことを確かめ、利用者が元スレッドの同じ PDF の共有を確認したら、同じ種別・行・承認値に `--confirm-slack-posted <PDF_ID>` を添え、承認を receipt flow に通して台帳更新を再開する。元スレッドにその PDF が投稿されていないことを利用者が確かめた場合は、同じ方法で `--confirm-slack-not-posted <PDF_ID>` を渡し、次の通常の確定で同じ PDF を共有する。スレッドを確認できない間は保留を続ける。
- 台帳への完了記録が確定した後に PDF ID の予約を削除する。共有済み PDF の予約だけが残った場合は、同じ種別・行を指定した `--cleanup-completed` を receipt flow に通す。PDF の共有証跡と予約のファイル ID が一致するときに掃除できる。プレビューで「旧版で完了」と表示されたら、台帳リンクと保存先を照合済みの提出用 PDF を利用者に渡して終了する。PDF に承認値が保存されていればプレビューに表示する。共有証跡がない旧版 PDF の予約は保留する。
- 確定中は台帳の行メタデータで同じ下書きの確定を一件に絞り、その行への書き戻しに使う。中断後は一行を指定して `finalize.py --type <種別> --row <行> --recover-lock --dry-run` を実行する。`active` が返ったら解除せず、確定の開始から 1 時間たった後に再確認する。`recoverable` が返り、元の実行が止まっていることと PDF・通知スレッドの状態を確認したら、表示された `--approval-sha256` と同じ行を指定して解除を receipt flow に通す。解除操作は PDF 発行も Slack 送信も行わない。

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

- resolver が返した `<GUARD_PLUGIN_ROOT>` の absolute path を、`preview` の前に利用者へ示す(どの copy の guard を使うかを見えるようにする)。
- guard の pending は、completion か cancellation の receipt が付くか、`preview` から 900 秒が過ぎるまで残り、その間は receipt flow 以外の Bash が止まる。`execute` が 0 以外で終わったときや、利用者が確認しないで終えるときも残る。閉じるには guard の `cancel`(`--project-root "$PWD" --preview-receipt "<PREVIEW_RECEIPT_PATH>"`)を使う。止められたときの deny 文に、そのまま使えるコマンドが出る。 利用中の製品で確認 receipt が発行されない場合は、確定を保留し利用者に伝える。

## 境界

PDF 確定と共有を担当する。下書き生成は [run-contract-generate](../run-contract-generate/SKILL.md)、ひな形変更は [run-template-sync](../run-template-sync/SKILL.md) を使う。任意の poll を使う場合は [R1 の 6.2](prompts/R1-approve-and-finalize.md#62-ハンドオフ--並列性) に従う。

## ゴールシーク実行

[ゴールシークの考え方](../run-skill-feedback/references/goal-seek-paradigm.md)に沿い、[R1 の「出力指示」](prompts/R1-approve-and-finalize.md#出力指示-llm-実行時に読む箇所)を使う。

- 達成ゴールと完了条件は R1 の 5.2・5.3 を参照する。
- 正負シグナルは [R1 の 4.4](prompts/R1-approve-and-finalize.md#44-正負フィードバックループ)を参照する。

### ゴールシーク配線

当初のゴールと残りの対応を次の実行へ引き継ぐため、エンジンは `--dry-run` を外した `finalize` と任意の `poll` のフェーズ末尾で、既定の `eval-log/run-contract-finalize-intermediate.jsonl` に1行追記する。1行には周回番号、当初のゴール (`original_goal`)、進捗、差分、次に取る対応 (`merged_directive_for_next`)、ゴールからのずれを示す判定が入る。

確定を再実行するときは、利用者の明示指示を受け、[R1 の 6.3](prompts/R1-approve-and-finalize.md#63-周回の引き継ぎ) の整合検査を通った直前の記録から `original_goal` と `merged_directive_for_next` を読む。確定は正規の receipt flow を通す。

## 検証

実行した行の PDF と台帳への書き戻しを R1 の 5.3 で確認する。未実行の行の扱いは IN1 に従う。

## セキュリティと権限
[秘密情報を保護するフック](../../hooks/hook-guard-secret.py)は認証情報の平文出力・誤削除を防ぐ。Claude Code では任意で [追加の権限設定](../run-contract-generate/references/settings-hardening.json)の `permissions.deny` をプロジェクトの `.claude/settings.json` にマージできる。
