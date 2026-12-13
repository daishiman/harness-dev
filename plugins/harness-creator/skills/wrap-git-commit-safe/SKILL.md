---
name: wrap-git-commit-safe
description: git commit を安全側で実行したいとき、機密ファイルやhook無視を防ぎたいときに使う。
disable-model-invocation: false
user-invocable: true
allowed-tools:
  - Read
  - Bash(git status *)
  - Bash(git diff *)
  - Bash(git add *)
  - Bash(git commit *)
  - Bash(git rev-parse *)
  - Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/pre-commit-secret-scan.py *)
kind: wrap
combinators: [with-goal-seek, with-feedback-contract]
prefix: wrap
effect: local-artifact  # wrap-* は base: run-build-skill の effect を継承
goal_seek:
  activation_state: semantic_evaluator_started
  max_loops: 5
  engine: inline
  fork: inline
base: run-build-skill
owner: team-platform
since: 2026-05-18
version: 0.1.0
# doc/21 source-traceability
source: installers/doc/ClaudeCodeスキルの設計書/06-classification-and-naming.md
source-tier: internal
last-audited: 2026-05-19
audit-trigger: source-update
hierarchy_level: L1
# wrap-* prefix の最小実例。git commit の前後を安全側で被せる（base は effect の継承元）。
schema_refs:
  - schemas/wrap-io.schema.json
script_refs:
  - scripts/pre-commit-secret-scan.py
  - scripts/preflight-git-commit.py
reference_refs:
  - references/resource-map.yaml
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: pre-commit-secret-scan.py が機密ファイル(.env credentials.json *.pem)を add 対象から検出した場合に exit 2 で BLOCK し LLM の文字列マッチに依存しない決定論検査として閉じている
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: git commit に渡す引数の --no-verify -n --no-gpg-sign(省略形を含む)と scan していない作業ツリーの内容を commit に入れる引数(-a -i -o -p とその long option と pathspec)を pre-commit-secret-scan.py が main master を名指しした force push を preflight hook がいずれも exit 2 で決定論的に BLOCK する
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: git commit を自ら実行しその前に決定論検査を置く wrap 責務が allowed-tools と本文で一貫し base(run-build-skill)を effect の継承元に留め L1 階層として L0 共通規約に依存する設計が崩れていない
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
completeness_exempt:
  - "manifest: コミット前の走査と拒否条件をラッパーの本文およびスクリプトに定義し、フェーズを管理しない。"
  - "prompts: コミットの事前検査は本文と決定論的な CLI にまとめており、別のプロンプトを起動しない。"
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物（`git commit` の結果か BLOCK 理由）をmain contextで作成する。この skill の secret・irreversible guard は次の決定論 scan で、LLM の目視では代えない。

1. **空の index**: `git diff --cached --quiet` が exit 0 で、commit 引数に `--allow-empty` が無ければ commit せず `skipped` を返す。
2. **scan**: このあと `git commit` に渡す引数を `--` の後ろにそのまま並べる（下は例）。

   ```bash
   python3 ${CLAUDE_SKILL_DIR}/scripts/pre-commit-secret-scan.py \
     --repo-root "$(git rev-parse --show-toplevel)" \
     -- -m "docs: 誤字を直す"
   ```
   `${CLAUDE_SKILL_DIR}` は Claude Code が本文と allowed-tools の両方で同じ path に置き換える。置き換えない製品（Codex・Grok・Antigravity）では、ホストが示したこの `SKILL.md` の absolute path の dir に読み替え、`cwd` からは推測しない。exit 0 以外では commit しない。status の選び方は Purpose & Output Contract に従う。
3. **commit**: scan に渡したのと同じ引数で `git commit` を自分で実行し、status と commit sha（開き方は `git show <sha>`）か BLOCK 理由を提示してから accept-as-is/diagnose を記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。


# wrap-git-commit-safe

## Purpose & Output Contract

`git commit` を安全側で包み、機密ファイル混入・hook bypass・scan していない内容の commit・main/master への force push を防止する。

**入力**: ステージ済みの変更と commit message（`schemas/wrap-io.schema.json` の input）
**出力**: 安全側で実行された `git commit` の結果、または BLOCK 理由（schema の output.status。scan の exit 2 は findings の種類で `aborted-secret`（`filename:` / `content:`）、`aborted-hook-bypass`（`forbidden flag:`）、`aborted-unscanned-args`（`unscanned arg:`）のどれか。複数あるときはこの順で先のものを返し、findings の文字列を `scan_findings` にそのまま写す。exit 1 と、exit 2 なのに stderr に findings の JSON が無いとき（scan のファイルを開けず python3 が止まったとき）は `aborted-scan-error`。index に変更が無く（`git diff --cached --quiet` が exit 0）`--allow-empty` も無いときは commit せず `skipped`）

**完了条件**: commit 成功または BLOCK 理由が提示されている。

## Key Rules

1. **base 継承**: `base: run-build-skill` は effect の継承元としての宣言で、run-build-skill は commit 手順を持たない。commit は自分で `git commit` を実行し、その前に安全チェックを置く。
2. **hook bypass と未検査の内容の禁止**: `git commit` に渡す引数は message 系（`-m` / `-F` など）と、commit する内容を変えない option に限る。`--no-verify` / `-n` / `--no-gpg-sign`（省略形を含む）と、scan していない作業ツリーの内容を commit に入れる `-a` / `-i` / `-o` / `-p`（とその long option・`--interactive`・`--pathspec-from-file`）・pathspec を検出したら即停止。commit する内容は事前の `git add` で index に置き、scan に渡したのと同じ引数で commit する。
3. **機密ファイル検出**: `.env`, `credentials.json`, `*.pem` を git add 対象に含めない。
4. **force push 禁止**: 本 skill は push しない。main/master を名指しした force push（`--force` / `-f` / `--force-with-lease` / `+main`）は preflight hook が exit 2 で止める。押し先の branch を書かない force push は hook が利用者に確かめる（Codex では通る。下の「preflight (hook)」）。

## ゴールシーク実行

`git commit` を安全側で包む実行系。固定手順ではなく、下記ゴール・チェックリストへ向けて反復する（正本 `run-skill-feedback/references/goal-seek-paradigm.md`）。

### ゴール (Goal)

機密ファイル混入・hook bypass・scan していない内容の commit・main/master への force push のいずれもないことが決定論的に確認されたうえで `git commit` が成功している、または BLOCK 理由が提示されている。

### 目的・背景 (Why)

`git commit` の前に安全検査を置き、LLM の文字列マッチに頼らない決定論検査で危険な commit/push を未然に止めるため。

### 完了チェックリスト (Checklist)

- [ ] `pre-commit-secret-scan.py` が exit 0（ステージ済みの内容に `.env` / `credentials.json` / `*.pem` 等や token が含まれない）
- [ ] commit に渡す引数に `--no-verify` / `-n` / `--no-gpg-sign` と、`-a` / `-i` / `-o` / `-p`（とその long option）・pathspec が含まれない（上の scan で判定）
- [ ] main/master への force push をしていない
- [ ] `git commit` が成功、または上記いずれか不合格時に BLOCK 理由を提示している（index に変更が無ければ commit せず `skipped`）

### ゴールシークループ

時間とトークンは呼出元の上限で扱い、開始時刻と長くかかる検査の経過を確認する。保護条件の照合を終えられない場合は操作を続けず、`status: aborted-scan-error` と確認できなかった項目を `reason` に記す。[実行時の資源](../../references/harness-calibration-canon.md#実行時の資源) に沿って実行する。

正本の 6 ステップ（現状評価→手順生成→実行→検証→Anchor Step→反復/差し戻し）に従う。固有差分は下記局面で未達チェックを埋める。決定論検査は script に寄せ、検査不合格は即 BLOCK（再試行で握り潰さない）。

### 局面カタログ（順序は都度判断）

- **空の index・scan・commit**: Pre-choice の 1〜3 を、index を直したあとに同じ引数でやり直す。
- **機密ファイル検出 (決定論スキャン)**: scan は作業ツリーではなく index（ステージ済みの内容）を読む。そのため、git が commit の直前に作業ツリーの内容を index へ入れる引数（`-a` / `-i` / `-o` / `-p` とその long option・pathspec）も exit 2 で止める。exit 1 は引数か git の失敗で検査できていない。LLM の文字列マッチに依存しない決定論的検査。
- **hook bypass 検出**: 上の scan が `--` の後ろを git commit の引数として読み、`--no-verify` / `-n` / `--no-gpg-sign`（`--no-veri` のような省略形を含む）を exit 2 で止める。`-m` の値と、`-uno` のように同じ引数に付けた値は flag として読まない。
- **preflight (hook)**: `scripts/preflight-git-commit.py` は PreToolUse:Bash hook（`hooks/hooks.json` → `hooks/wrap-git-commit-safe.py`）として自動で走るので、本文からは呼ばない。`.env` / `credentials.json` の直接 add・commit と、main/master を名指しした force push は exit 2 で止める。押し先の branch を書かない force push は main/master かを決められないので、`permissionDecision: ask` で利用者に確かめる（Codex の PreToolUse は ask を受け付けないので、Codex では通る）。ほかのフラグ（`--no-verify` / `--amend` など）には何も出さないので、commit 引数の bypass は上の scan で判定する。

## Gotchas

- **base は commit 手順を持たない**: `base: run-build-skill` は effect の継承元としての宣言で、wrap-* に base を求める lint のために残している。commit 手順を探しに run-build-skill を開かない。
- **scan と commit の引数をそろえる**: scan に渡していない引数を commit に足すと、その引数は検査されていない。`-n` は `--no-verify` と同じ意味。`-a` や pathspec を足すと、scan した index ではなく作業ツリーの内容が commit に入る。
- **L1 階層**: 共通 git 規約 (L0) に依存。プロジェクト固有規約 (L2) はさらに wrap する。

## Additional Resources

- base: `run-build-skill`（effect の継承元。commit 手順は持たない）
- `templates/commit-template.md` — commit message を整形するときに Read
- 設計書: `06-classification-and-naming.md` (wrap-* prefix), `01a-build-flow.md` Step3
