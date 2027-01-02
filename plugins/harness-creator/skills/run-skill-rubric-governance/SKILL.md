---
name: run-skill-rubric-governance
description: rubric変更を提案するとき、rubric改正を施行するときに使う。
disable-model-invocation: false
user-invocable: true
allowed-tools: [Read, Write, Edit, Bash(python3 *), Bash(git *)]
kind: run
combinators: [with-goal-seek, with-feedback-contract]
prefix: run
goal_seek:
  activation_state: semantic_evaluator_started
  max_loops: 5
  engine: inline
  fork: inline
owner: team-platform
since: 2026-05-17
version: 0.1.0
effect: local-artifact
reference_refs:
  - ref-domain-rubric-template
# auto-backfilled by backfill-source-tier.py (doc/21)
source: installers/doc/ClaudeCodeスキルの設計書/
source-tier: internal
last-audited: 2026-05-19
audit-trigger: quarterly
responsibility_refs:
  - prompts/R1-govern.md
completeness_exempt:
  - "schemas: 出力に含まれる記録の形式は references/governance-board.md に定める。このスキル独自の JSON Schema は持たない。"
manifest: workflow-manifest.json
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: rubric.json 改正後に compute-rubric-hash.py で rubric_hash を再計算し check-rubric-sync.py が exit 0(RUBRIC_DRIFT なし)で 派生の rubric_version・upstream_version_pin・正本ファイルの SHA-256 の一致を確認している
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: 提案の向き(add は厳格化 remove は緩和 modify は change.direction で宣言)を入れて diff-rubric-impact.py を流し 厳格化は合否変動率に関わらず required_bump を major とし 合否変動率が 30% 超なら猶予と board 招集の根拠に記録し 緩和は would_flip 0 で required_bump を提案の bump と minor の大きい方とし semver 規約(major厳格化 minor緩和 patch文言のみ)に整合した rubric_version へ更新している
      verify_by: lint
    - id: OUT1
      loop_scope: outer
      text: 承認ボードが第三者レビュアの所見と必要な議決数に基づいて発効を承認する。提案者と承認者の兼任は governance-board の solo_operator_mode.enabled と3条件を満たす場合に限る。Tooling は board の規定で兼任できる
      verify_by: evaluator
    - id: OUT2
      loop_scope: outer
      text: 承認後に発効し 猶予を置く場合は終了日を記録し 同じ proposal_id の2回目の commit で目標の状態を適用して台帳に closed を追記している
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
---

## Pre-choice usable artifact execution

正式な workflow の起動に先立ち、表示用の改正提案と決定論の影響評価を main context で用意し、既存の議決があればその状態を記す。現物 path・digest・開き方を提示してから accept-as-is/diagnose を記録する。accept-as-is はレビュー用提案の引き渡しで終了する。rubric の発効はボード承認を経た別の操作である。

## Post-choice selected improvement execution

提出した提案の診断は diagnose が記録されて `semantic_evaluator_started` へ遷移した後に行う。発効は診断後もボード承認と CI の承認・cooldown 条件を満たしてから実行する。release/exhaustive には別の明示 event が必要。


# run-skill-rubric-governance

## Purpose & Output Contract

`ref-skill-design-rubric/references/rubric.json` の改正 Runbook（27章）。
提案、影響評価、ボード承認を経て発効する。猶予を置く場合は、実際の発効から所定の日数が経過した後に同じ提案で最終状態を適用する。

**入力**: `templates/proposal.json` を埋めた改正提案ファイル
**初回出力**は改正提案、影響評価、承認状況。**発効時の出力**は rubric.json の発効の commit、猶予を置いた場合は終了時の commit、および発効の台帳（`log/governance-log.jsonl`）の追記。CI に governance gate がある repository では、各 commit の現物に対応する承認を `.claude/changelog/governance-log.jsonl` に追記する。形式は `references/governance-board.md` の「ログ形式」と「CI の governance gate の行」を参照する。

## Key Rules

1. **直接編集禁止**: rubric.json は本Runbook経由でのみ更新。
2. **semver**: minor=緩和（しきい値↓、ルール削除）、major=厳格化（ルール追加、weight↑）、patch=文言のみ。
   - **緩和**とは、合格とする値の集合を広げるだけで、今まで合格したものがすべて合格のままである変更をいう。そうでない変更は厳格化として扱う。文言だけの patch は判定を変えないので、緩和にも厳格化にも数えない。`diff-rubric-impact.py` は文言だけかを見分けず緩和の `required_bump` を最低 minor とするので、文言だけであることは承認者が rubric.json の差分で確かめる。
   - 提案は向きを宣言する。`change.type` が `add` なら厳格化、`remove` なら緩和。`modify` は `change.direction` に `relax`（緩和）か `tighten`（厳格化）を書く。
   - `diff-rubric-impact.py` は宣言を信じて見積もり、変更が緩和の定義を満たすかは確かめない。その判断の責任は提案者と承認者にある（`references/governance-board.md`）。
3. **猶予期間**。major は最低14日、minor は7日、patch は0日。緩和の minor を 0 日にする条件と記録先は [version-rules.md の minor](references/version-rules.md#minor緩和)、各段階の反映内容は [発効と猶予の終了](references/version-rules.md#発効と猶予の終了) に従う。
4. **影響評価必須**: `scripts/diff-rubric-impact.py` で過去 eval-log の合否変動率を測る（読むのは score ログ `eval-log/<plugin>/<date>-score.jsonl` で、`$SKILL_DIR/log/` ではない）。
5. **承認ボード**: 提案者 / 第三者レビュア / 承認者 / tooling役 の4ロール（`references/governance-board.md`）。

## ゴールシーク実行

### ゴール (Goal)

影響評価とボード承認を経た改正が、正しい semver と承認済みの最終状態で適用されている。猶予を置いた場合は終了時の commit まで検証し、台帳に同じ提案の `status: "closed"` を追記している。

### 目的・背景 (Why)

rubric は全 Skill 採点の SSOT であり、直接編集や手順抜けは採点基盤を破壊する。固定手順では提案種別（add/modify/remove）や bootstrap 有無に応じた分岐に脆いため、到達状態（発効＋検証通過＋log closed）をゴールとし、未達項目を都度埋める。

### 完了チェックリスト (Checklist)

- [ ] `resolve-skill-dirs.py` で SKILL_DIR が解決され `eval-log/skill-dirs.json` 出力済み
- [ ] `templates/proposal.json` に `change.type`（`modify` は `change.direction` も）、`bump`、`rationale`、`sunset_days` を記入した。rule の変更は `rule_id` を記入し、`threshold` の変更は [発効と猶予の終了](references/version-rules.md#発効と猶予の終了) の提案形式に従って `rule_id` と `change.severity` を省いた。
- [ ] 時系列違反率 (`lint-rubric-violation.py --log-dir eval-log --n 3 --threshold 0.20`) を評価し `trigger.json` 出力済み（score ログのレコード数が `--bootstrap-threshold`（既定 20）未満なら exit 3=pending を許容する（board 招集の判定は保留）。bootstrap と兼任の承認は別の扱いで、兼任の条件は下の承認の項目に書く）
- [ ] 差分影響評価 (`diff-rubric-impact.py --logs eval-log`) を実施した。rule の変更はルール別違反集計 (`$SKILL_DIR/scripts/lint-rubric-violation.py --logs eval-log --rule $RULE_ID`) も実施し、`threshold` の変更は [発効と猶予の終了](references/version-rules.md#発効と猶予の終了) に従って新旧の合格点で影響を確かめた。
- [ ] bump が `diff-rubric-impact.py` の `required_bump` 以上である。厳格化の見積もり（`impact_model: worst_case_tightening`）では、`required_bump` は合否変動率に関わらず major（Key Rule 2）。合否変動率が 30% を超えたか（`exceeds_flip_rate_limit`）は bump を決めず、猶予期間と board 招集の根拠として台帳の行に記録する。緩和の見積もり（`relaxation_no_new_failures`）では would_flip が 0 で、`required_bump` は提案の bump と minor の大きい方（閾値や severity を変えるなら最低 minor）。下回ってよいのは文言だけの patch と緊急パッチ（`emergency: true`）だけで、承認者が rubric.json の差分で確かめる。`direction_source: assumed` は `modify` に `direction` が無く厳格化とみなした値なので、緩和の提案なら `direction` を書いて流し直す
- [ ] 承認時の `approved` 行の `grace_period` に日数だけを記録した。猶予を置く場合は、発効の commit に入れる `grace` 行の `grace_period` に、実際の発効から数えた終了日を記録した。判定を変える modify は `grace_check_profile` で改正後の違反を low の `grace_warnings` に出し、旧判定と severity を保った。severity だけの変更と `threshold` の変更は旧い値で採点し、作者に影響見積もりと終了日を知らせた。add は `grace_warning_only: true` で同じ警告欄に出し、採点対象と未採点の件数を保った。
- [ ] 発効前に台帳で同じ `rubric_id` の `grace` に対応する `closed` を確かめた。未終了なら猶予 0 日の patch も発効を待つ。緊急パッチはこの待ちを省ける。CI の承認と cooldown は下の gate 項目に従う。発効の commit で `rubric_version` を semver で bump し、猶予終了の commit では `rubric_version` を書き換えず、その時点の版を保った。
- [ ] `compute-rubric-hash.py --rubric plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json` で `rubric.normalized.json` と `rubric_hash` を再計算済み（27章§8.2。L0 の rubric.json に rubric_hash を書き込むので、ファイルの sha256 が変わる）
- [ ] その後で `run-build-skill/references/rubric.json` を deep-merge 同期し、`rubric_version` と `upstream_version_pin` を L0 の `rubric_version` に、`rubric_hash` を L0 のファイルの sha256 にそろえ済み（先に同期すると、上の書き込みで RUBRIC_DRIFT になる。`check-rubric-sync.py` で版・pin・SHA-256 を確かめる。手順の正本は `references/version-rules.md`「同期義務」）
- [ ] `python3 plugins/skill-governance-lint/scripts/check-rubric-sync.py`（引数なし）が exit 0（`RUBRIC_DRIFT:` でない）であることを確認済み
- [ ] 改正対象の採点コードを `git grep -n '"<rule_id>"' -- 'plugins/*.py'` で確かめる。modify で判定を変える場合と add で機械判定する場合は、発効の commit で改正後の判定と文言を実装する。猶予中は rule の `grace_check_profile` または `grace_warning_only: true` で警告に使い、設定を外す終了の commit から通常の採点に使う。判定を人に委ねる add は [発効と猶予の終了](references/version-rules.md#発効と猶予の終了) に従って登録し、`pending_human` をテストする。猶予が 0 日なら発効の commit で最終状態にそろえる。script の test（`tests/scripts-plugins/` の下）で、猶予中の点数・合否・採点対象数の維持、警告、終了後の採点を確かめた。`check-rubric-sync.py` は L0 と assign 側の rubric.json の同期を検査する。
- [ ] 台帳（`log/governance-log.jsonl`）に承認の行を `status: "approved"` で追記済み。その行の `approvers`・`reviewers` の人数が bump に応じた `references/governance-board.md`「議決ルール」を満たす（major は Approver 2 名以上なので、1 名のまま major を承認しない）。`solo_operator_mode.enabled` が trueなあいだは major を承認しない（下書きは置いてよい。同じ文書の「solo_operator_mode 有効中の制約」）。提案者と承認者を兼任したときだけ、`governance-params.json` の `solo_operator_mode` が true で 3 条件をすべて満たすことを確かめ、その行に `solo_operator: true` と 3 条件の evidence を書いた（`references/governance-board.md`「solo_operator_mode」）
- [ ] 出力契約に従って各 commit の rubric.json と派生 rubric.json、追従させた採点コードと test、対応する台帳の追記を同じ commit に入れた。CI の gate がある場合、commit ごとに `governance-board.md`「CI の governance gate の行」の承認と cooldown を確かめ、現物の `target_sha256` を持つ行を追記した。
- [ ] 猶予が 0 日なら発効の commit に `closed` の行がある。猶予を置いた場合は `grace` 行の終了日を迎え、実際の発効から所定の日数が経過したら、現時点の rubric と採点コードに承認済みの最終差分を適用し、緊急パッチの修正を保った。同じ `rubric_id` と `proposal_id` の `closed` を追記した。緊急パッチは [事後レビューの手順](references/version-rules.md#例外-緊急パッチ) に従って `reviewed` を追記した。猶予中の提案と同じ rule を直した場合は、その提案の終了時の `closed` 行にも修正の引き継ぎを記録した。終了の commit についても「同期義務」と上の gate 項目を満たした。終了後に対象 Skill を再採点し、score ログに残した（版が変わらないので `re-evaluate-on-rubric-bump.py` は対象を出さない）。

### ゴールシークループ

承認・猶予・発効の条件を満たす時点までを現在の実行範囲とし、長い検査では開始時刻からの経過を見る。時間やトークンの上限では検査済みの証拠と未達を返し、承認待ちや猶予中は未完了の状態で、提案 ID と次に再開できる条件を返す。[実行時の資源](../../references/harness-calibration-canon.md#実行時の資源) に沿って実行する。

正本 `../run-skill-feedback/references/goal-seek-paradigm.md` の 6 ステップ（現状評価→手順生成→実行→検証→Anchor Step→反復/差し戻し）に従う。本スキル固有差分:

- 対象ファイル: `ref-skill-design-rubric/references/rubric.json`（直接編集禁止・本 Runbook 経由のみ）、`templates/proposal.json`、発効の台帳（`log/governance-log.jsonl`。形は `references/governance-board.md`「ログ形式」）
- 固定パス/閾値: 違反率閾値 0.20 / 連続 3 release、厳格化は常に major で、合否変動率 30% 超なら猶予と board 招集の根拠にする（緩和は would_flip 0）、bootstrap 最小件数 20、猶予 major14/minor7/patch0 日（would_flip 0 で承認者が緩和の根拠を確かめた minor は 0 日）
- 検証は 4 つの script（時系列の招集判定の `plugins/skill-governance-lint/scripts/lint-rubric-violation.py`、rule 別の件数の `$SKILL_DIR/scripts/lint-rubric-violation.py`（同じ名前だが別の script）、`diff-rubric-impact.py`、`check-rubric-sync.py`）の exit と出力へ寄せ、決定論的に `[x]` 判定する。同じ名前の 2 本は exit の意味が違う。時系列の方は 0=招集不要 / 2=招集が要る / 3=bootstrap 中で招集の判定を保留 / 1=`trigger.json` を書けない で、止めるのは 1 だけ。rule 別の方は 0=成功 / 2=usage の誤りか score を持つレコードが 0 件 で、2 で止める。`workflow-manifest.json` の `fatal_exit_codes` は、manifest の resource にあるこの skill の script（rule 別の `lint-rubric-violation.py` と `diff-rubric-impact.py`）の exit で、時系列の方には当てない
- 規定周回を超えても未達なら残項目を承認ボード（`references/governance-board.md` の 4 ロール）へ差し戻す

### 局面カタログ (順序は都度判断)

- 出力先解決: `python3 plugins/harness-creator/skills/run-build-skill/scripts/resolve-skill-dirs.py --skill-dir-name run-skill-rubric-governance > eval-log/skill-dirs.json`
- 提案を探す: 手書きの改正提案は `$SKILL_DIR/proposals/` に置く。自動で集まる観測差分のドラフト（`kind: rubric-anomaly-delta`）は、SessionEnd hook（`scripts/aggregate-evals.py`）が plugin の外の state に書く。入力源・異常の基準・書き込み先・書かずに終える条件は、script 冒頭のコメントと docstring を正本にする。ドラフトは改正案ではない。New と Changed を見て、改正するなら `templates/proposal.json` で起票する。手書きの md（`kind: rubric-update-proposal`）で改正するときも、その内容で `templates/proposal.json` を埋めてから `diff-rubric-impact.py` に渡す（script は JSON しか読まない）。md の status の意味は `references/version-rules.md`「提案 md の status」。両方の置き場を一度に見るには `python3 "$SKILL_DIR/scripts/aggregate-evals.py" --list-proposals`（JSON。`generated: true` が自動ドラフト。見た置き場は出力の `dirs` で確かめる）
- 影響評価コマンド群:
  ```bash
  python3 plugins/skill-governance-lint/scripts/lint-rubric-violation.py --log-dir eval-log --n 3 --threshold 0.20 --out eval-log/trigger.json
  python3 "$SKILL_DIR/scripts/lint-rubric-violation.py" --logs eval-log --rule "$RULE_ID"
  python3 "$SKILL_DIR/scripts/diff-rubric-impact.py" --proposal proposal.json --logs eval-log
  ```
  `--logs` には score ログのある場所を渡す。2 つの script は配下の `*-score.jsonl` を再帰で読み（plugin を絞るなら `eval-log/<plugin>`）、`$SKILL_DIR/log` のこのスキルの記録は読まない。
  `diff-rubric-impact.py` は提案の向き（Key Rule 2）で見積もりの模型を選び、出力の `impact_model` に出す。厳格化（`add`、`modify` と `tighten`）は、改正した rule が全レコードで新たに発火する最悪の場合として severity の重みを score に足し、合格から不合格に変わるレコードを数える（`worst_case_tightening`）。緩和（`remove`、`modify` と `relax`）は、合格から不合格に変わるレコードが定義上 0 件なので `would_flip` は 0（`relaxation_no_new_failures`）。`modify` に `direction` が無いとき（`change.type` も `direction` も無いときも同じ）は、黙って緩和にはせず厳格化とみなして見積もり、`direction_source: assumed` と stderr の警告で知らせる。`required_bump` は、厳格化なら合否変動率に関わらず `major`（Key Rule 2）、緩和なら提案の bump と `minor` の大きい方（patch の緩和は minor に上げる）。提案の bump が `required_bump` に届かないときは stderr に警告を出す。合否変動率が `flip_rate_limit`（0.30）を超えたかは `exceeds_flip_rate_limit` に出す。`change.type` や `change.direction` の値が不正なとき、`add`・`remove` と食い違う `direction` を書いたとき、bump が無いか `major`・`minor`・`patch` 以外のときは exit 2。
- 発効と猶予終了は完了チェックリストに従う。このリポジトリの Claude Code は `.claude/settings.json` の PreToolUse でリポジトリ側の `${CLAUDE_PROJECT_DIR}/scripts/hook-guard-rubric.py` を呼ぶため、利用者はボード承認を記録した後に `ALLOW_RUBRIC_EDIT=1` を設定して Claude Code を起動し、そのセッションで承認済みの L0 と派生 rubric の差分を適用する。
- 巻き戻しの計画（違反率が悪化したときだけ。完了条件ではない）: 下の「巻き戻し」を参照

### 巻き戻し（違反率が悪化したときだけ）

1 release 後に違反率が悪化したら、`rollback-to-stable.py` で巻き戻しの計画を出す（27章§9）。この script は計画を出すだけで、書き込まない。同じ `rubric_id` の発効は、緊急パッチを除き、前の猶予の `closed` を記録してから進める。巻き戻しと違反率の基準は、対象版が現行で、同じ `rubric_id` の猶予がすべて終了した時点の `closed` を入れた commit とする。猶予中に緊急パッチを入れた場合、猶予終了の commit がパッチ後の版の基準になる。その前に最終状態を迎えなかった版は巻き戻し候補から外す。

- **選ぶ版**: `--rubric` と同じ `rubric_id` の節で、rubric_version（現行版）より古い正式版のうち、`violation_rate_avg` が `freeze.violation_rate_ceiling` 以下で、日付が最も新しいもの。rubric-versions.md には別の rubric の版も並ぶので、`rubric_id` の行が無い節は、どの rubric の版か確かめられず候補にしない（安全側。27章§8.3 のひな形は各節に `- rubric_id: <id> / hash: ...` を書く）。プレリリース、暦に無い日付の版、同じ版の見出しが2つある版（1.3 と 1.3.0 は同じ版）も候補にしない。`--rubric` の rubric.json が無いと exit 2。
- **前提**: 計画は `--versions-md` に渡した版の一覧（27章§8.3 の形。下のコマンドでは `eval-log/rubric-versions.md`）を読むが、発効の手順はこのファイルを書かない。候補にする版の節は、巻き戻しを考える時点で手で書く。ファイルが無いまま流すと `versions-md not found` で exit 1 になる。`ref-skill-design-rubric/references/CHANGELOG.md` は版の見出しを読めるが、`rubric_id`・`hash:`・`violation_rate_avg` の行が無く、渡しても全部の版が候補から外れて exit 1 になるので代わりにならない。節は 27章§8.3 のひな形（`## <版> (YYYY-MM-DD)` と `- rubric_id: <id> / hash: sha256:<hex>`。hash は、その版の基準となる commit の L0 に `compute-rubric-hash.py --dry-run` を流した正規化 JSON の hash で、ファイルの sha256 ではない。`sha256:` を付けないと計画が hash を読めない）に、`- violation_rate_avg: <0〜1>` の行を足す。ひな形にこの行は無く、計算して書く仕組みも無い（出し方は下）。skill-governance-lint の `lint-rubric-violation.py` が出すのは release ごと・rule ごとの違反率で、版ごとの値は出さない。
- **violation_rate_avg の出し方**（L0 の版ごと）:
  1. その版で採点した score ログを集める。`eval-log/*/*-score.jsonl` のうち、`rubric.rubric_hash` が「その版の基準となる commit の L0 rubric.json のファイル sha256」（`python3 -c "import hashlib,subprocess,sys; print('sha256:' + hashlib.sha256(subprocess.run(['git','show',sys.argv[1]],capture_output=True,check=True).stdout).hexdigest())" <commit>:<L0 のパス>`）と同じ行。`rubric.rubric_version` では絞らない。これは合成後の rubric の版で、most-specific-wins により assign 側（L2）の版が出るので、L0 の版と対応しない。rubric-versions.md の `hash:` は正規化 JSON の hash なので、これとも照合できない。基準となる commit が repo に無い版は値を出せないので、行を書かない。
  2. レコードごとの違反率は「findings に出た `rubric_item_id` の異なり数 ÷ そのレコードの `coverage.applicable_rules`」。分母は評価器がその kind に当てた rule の数で、L0 の rule 数ではない（kind=skill では 24。L0 の 41 rule のうち 21 は skill に当たらず、assign 側の 4 rule が加わる）。`coverage` の無いレコードは数えず、外した件数を節に注記する（`composition_hash` は rubric の絶対パスも hash に含むので、置き場所が違うと同じ rubric でも値が変わり、合成を再現して分母を出すことはできない）。
  3. `violation_rate_avg` はレコードの違反率の平均。全レコードの `coverage.applicable_rules` が等しいときだけ、rule ごとの違反率の平均と同じ値になる（kind や assign 側の rubric が違うレコードが混ざると一致しない）。
  4. ceiling とは平均だけでなく最大でも比べる。rule ごとの違反率（その rule が findings に出たレコード数 ÷ レコード数）の最大が ceiling を超える版には、平均が ceiling 以下でも `violation_rate_avg` の行を書かない。`rollback-to-stable.py` は平均しか比べず、値の行が無い版は候補にしないので、この除外は値を書く段で行う。平均だけで比べると、毎回違反する rule が 1 つあっても 1/24 ≈ 0.042 で ceiling 0.05 を下回ってしまう。
- **27章§9 の表との違い**: 27章§9 の表は「自動 rollback・PostToolUse」とするが、`rollback-to-stable.py` を呼ぶ hook が無ければ、巻き戻しは本 skill から手で流す。`rollback-to-stable.py` は `freeze.consecutive_runs`（連続 run 数）を確かめないので、安定版の凍結はこの値では判定されない。
- **rubric を編集すると hook が手順を返す**: plugin の `hooks/hooks.json` と `hooks/codex-hooks.json` の PostToolUse が `diff-rubric-impact.py` を引数なしで呼ぶ（hook mode）。`rubric.json` か `*rubric-template.json` を編集したときだけ、影響評価の手順をモデルへ返す。hook は見積もりそのものは走らせない（`--proposal` と `--logs` が要る）ので、影響評価は局面カタログのコマンドで回す。
- **計画の後**: 承認を得てから、計画の `steps` に従う。対象の版の基準となる commit の L0 rubric.json と、assign 側の派生 rubric.json（`run-build-skill/references/rubric.json`）を一組で戻す。採点コードの判定がその版と異なる場合は判定と関連テストも合わせる（版の名前だけを書き換えない。片方だけ戻すと `check-rubric-sync.py` が RUBRIC_DRIFT になる。ref-skill-design-rubric に templates/ は無い）。steps の 2 つ目は、戻した L0 に `compute-rubric-hash.py --dry-run --rubric <L0>` を流し（書き込まない）、出た hash を計画の `target_hash`（rubric-versions.md に記録した hash）と照合する。`--dry-run` を外すと L0 に rubric_hash を書き込んでファイルの sha256 が変わり、一組で戻した assign 側と合わず RUBRIC_DRIFT になる（rubric_hash を持たない版を戻したとき）。書き込んで再計算するなら、発効の手順と同じく assign 側の `rubric_hash` を L0 の新しいファイル sha256 にそろえてから `check-rubric-sync.py` を流す。

```bash
python3 plugins/skill-governance-automation/scripts/rollback-to-stable.py \
  --rubric plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json \
  --versions-md eval-log/rubric-versions.md
```

`--params` の既定は repo root の `<リポジトリ>/references/governance-params.json`（27章§11 の置き場所。作業ディレクトリ基準）。このファイルは `.gitignore` の対象で repo には無く、使う作業環境ごとに同じディレクトリの `<リポジトリ>/references/governance-params.json.example`（freeze 10 / 0.05）を写して作る。無いまま `--params` を省くと、警告を出して既定の ceiling 0.05 を使う（`params_source: "default"`）。repo にはほかに 2 つある。`plugins/skill-governance-config/config/governance-params.json.example` は freeze の値は同じだが、`solo_operator_mode.enabled` の既定が false で `bootstrap_mode` を持つ。`plugins/prompt-creator/skills/run-prompt-create/references/governance-params.json` は run-prompt-create の自動承認用の実ファイルで、`freeze` を持たないので ceiling の出どころにしない。

## Gotchas

- **patchで内容変更は禁則**: 文言のみ。閾値や severity 変更は最低 minor。`diff-rubric-impact.py` も緩和の `required_bump` を最低 minor にする。
- **assign 側 override をrebaseし忘れる事故**: deep-merge の most-specific-wins が壊れる（29章）。
- **score ログがない**: `--logs` の配下に score を持つレコード（`*-score.jsonl`）が 1 件も無いと、`diff-rubric-impact.py` と `$SKILL_DIR/scripts/lint-rubric-violation.py` は結果を出さずに exit 2 で止まる（`--logs "$SKILL_DIR/log"` のようにこのスキルの記録を渡したときも同じ）。score の無いレコードは数えず、件数を出力の `skipped_no_score` に出す。
- **緊急パッチ**。省ける待ちは同じ `rubric_id` の猶予終了待ちだけ。CI の承認・cooldown と事後レビューの記録は [緊急パッチの手順](references/version-rules.md#例外-緊急パッチ) に従う。
- **時系列違反率は release を区別しないと発火しない**: `plugins/skill-governance-lint/scripts/lint-rubric-violation.py` は、`passed` を持たない finding を違反として数え、「違反したレコードの数 ÷ その release のレコードの数」を rule ごとに出す。ただし score ログの全レコードが同じ `release`（既定の `"local"` など）だと、連続 N release の条件を満たせず、breached は空のままになる。`write-eval-log.py` は入力 JSON の `release` を使い、無ければ環境変数 `RELEASE_VERSION`、それも無ければ `"local"` を入れる。版や日付で区別するには、評価 JSON に `"release": "<版>"` を入れて `python3 plugins/skill-governance-automation/scripts/write-eval-log.py --input <評価 JSON>` で記録する（環境変数を前に付ける形は先頭が python3 でなく、この Skill の allowed-tools の外なので使わない。`--list-proposals` が環境変数なしで project の state を読むのも同じ理由）。release を区別して記録していないあいだは、招集の判断は score ログの findings を直接見て行う。

## Additional Resources

- `templates/proposal.json` — 改正提案テンプレ（SessionEnd hook の観測差分ドラフトから起票するときもこれを使う）
- `plugins/skill-governance-lint/scripts/lint-rubric-violation.py` — **時系列違反率検出（連続 N×閾値超 → trigger.json）正本（27章§3.2）**
- `$SKILL_DIR/scripts/lint-rubric-violation.py` — ルール別違反集計（`--logs` 配下の score ログの findings を rule ごとに数える。release は区別しない）
- `$SKILL_DIR/scripts/diff-rubric-impact.py` — 差分影響評価
- `plugins/skill-governance-automation/scripts/compute-rubric-hash.py` — rubric_hash 再計算（27章§8.2）
- `plugins/skill-governance-lint/scripts/check-rubric-sync.py` — L0 と assign 側の派生 rubric.json の版ずれ検出（引数なし。常に `rubric_version` を照合し、派生が厳密モードなら `upstream_version_pin` と L0 ファイルの SHA-256 も照合する。旧派生に pin があれば版との一致を確認し、ずれは exit 1 と `RUBRIC_DRIFT:`）
- `plugins/skill-governance-automation/scripts/notify-if-governance-trigger.py` — 招集通知（27章§3.4）。どの hooks.json にも登録しておらず、手で呼ぶ。exit は 0（未知の引数だけ 2）
- `plugins/skill-governance-automation/scripts/rollback-to-stable.py` — 現行版より古く violation_rate_avg が ceiling 以下の最新の版への巻き戻し計画（書き込みはしない。27章§9）
- `plugins/skill-governance-automation/scripts/doc-to-skill-adapter.py` — 設計書を Skill artifact 化して自己採点する起動装置（26章）
- `references/governance-board.md` — ボード構成
- `references/version-rules.md` — semver規約
- 27章: `{{PROJECT_ROOT}}/installers/doc/ClaudeCodeスキルの設計書/27-rubric-governance-runbook.md`
- 26章: `{{PROJECT_ROOT}}/installers/doc/ClaudeCodeスキルの設計書/26-meta-skill-dogfooding.md`
- 28章: `{{PROJECT_ROOT}}/installers/doc/ClaudeCodeスキルの設計書/28-script-execution-model.md`
- `plugins/harness-creator/skills/run-build-skill/scripts/resolve-skill-dirs.py` — SKILL_DIR 解決スクリプト
