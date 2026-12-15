# Governance Board

rubric改正の4ロール（27章）。

| ロール | 責務 | 兼任不可 |
|---|---|---|
| **Proposer** | 改正提案者。proposal.json を書く | Approver と兼任不可 |
| **Third-party Reviewer** | 中立レビュー。動機・代替案を確認 | Proposer 兼任不可 |
| **Approver** | 最終承認。発効の台帳（下の「ログ形式」）に行を追記 | Proposer 兼任不可 |
| **Tooling** | scripts/ 更新・assign側rubric.json 同期 | 誰でも可 |

## 議決ルール

- 全会一致が原則
- major bump は Approver 2名以上
- minor/patch は Approver 1名 + Reviewer 1名

## 緩和と厳格化（影響評価の向き）

**緩和**とは、合格とする値の集合を広げるだけで、今まで合格したものがすべて合格のままである変更をいう。そうでない変更は厳格化として扱う（`references/version-rules.md` の minor と major）。

- 提案は向きを宣言する。`change.type` が `add` なら厳格化、`remove` なら緩和。`modify` は `change.direction` に `relax` か `tighten` を書く。
- `diff-rubric-impact.py` は宣言を信じて見積もる。緩和なら合格から不合格に変わるレコードは定義上 0 件なので `would_flip` は 0（`impact_model: relaxation_no_new_failures`）。厳格化なら改正した rule が全レコードで新たに発火する最悪の場合で数える（`worst_case_tightening`）。`modify` に `direction` が無いと厳格化とみなし、`direction_source: assumed` と出す。
- 道具は、変更が緩和の定義を満たすかを確かめない。その判断の責任は Proposer と Approver にある。Proposer は緩和と宣言した根拠（rule の削除で点が上がるだけ、check が今の判定の superset になる、など）を提案に書く。Approver はその根拠を確かめてから承認し、満たさなければ `tighten` に直させて流し直させる。
- 緩和の minor で `would_flip` が 0 であり、Approver が根拠を確かめたものは、猶予期間を 0 日にできる。Approver はその理由を台帳の行の `grace_period` に書く（`references/version-rules.md` の minor）。
- `required_bump` は、厳格化なら合否変動率に関わらず major。緩和なら提案の bump と minor の大きい方（閾値や severity を変えるなら最低 minor）。提案の bump が届かないときは stderr に警告が出る。下回ってよいのは文言だけの patch と緊急パッチ（`emergency: true`）だけで、Approver が rubric.json の差分で確かめる。bump が無いか major・minor・patch 以外なら exit 2 で止まる。合否変動率が 30% を超えたか（`exceeds_flip_rate_limit`）は bump を決めず、猶予期間と board 招集の根拠にする。

## 緊急パッチ例外

high severity の **明らかな誤検出の修正** に限り、同じ `rubric_id` の発効を直列にする規則の例外として、猶予中でも patch で即時に発効できる。patch の議決と CI の governance gate の承認・cooldown に従う。
発効時の台帳の行に `emergency: true` を付ける。48 時間以内の Reviewer の事後レビューでは、猶予中の提案と同じ rule を直した場合、その最終状態にも誤検出が残るかを確かめる。残っていれば、元の提案と同じ議決ルールで修正を含む最終差分を承認する。記録と適用は `version-rules.md` の「例外: 緊急パッチ」に従う。

## ログ形式 (`log/governance-log.jsonl`)

発効の台帳 `log/governance-log.jsonl` に、承認、猶予を置く発効、最終反映をそれぞれ 1 行ずつ追記する。既存の行は書き換えない。schema は無く、形はこの節が正本。

台帳の行の例:

```json
{"proposal_id":"PROP-2026-05-17-001","bump":"minor","applied_at":"2026-05-17T10:00:00Z","approvers":["alice"],"reviewers":["bob"],"flip_rate":0.04}
```

台帳の新しい行の必須キーは `proposal_id`・`bump`・`applied_at`・`approvers`・`reviewers`。次のキーは、書くときに決まった意味で使う。

| キー | 意味 |
|---|---|
| `flip_rate` | `diff-rubric-impact.py` の合否変動率 |
| `grace_period` | 猶予期間を文字列で記録する。`approved` 行は日数だけ。`grace` 行は日数、実際の発効日から数えた終了日（ISO 8601）、警告を出す rule があればその ID を書く。緩和の minor で 0 日とした理由は発効時の `closed` 行に書く。 |
| `rubric_id` | 改正対象の rubric の ID。新しい `approved`・`grace`・`closed` 行に記録し、同じ rubric の進行中の猶予を調べる。 |
| `emergency` | 緊急パッチなら `true`（上の「緊急パッチ例外」） |
| `solo_operator` | 兼任で承認したなら `true`。下の 3 条件の evidence も同じ行に書く |
| `status` | 承認の行は `approved`、猶予を置く発効の commit に入れる行は `grace`、最終状態を反映した commit に入れる行は `closed` |
| `rubric_version_before` / `rubric_version_after` | 発効の前と後の rubric の版 |
| `rationale` | 改正の理由。猶予中に同じ rule の緊急パッチがあれば、猶予終了の `closed` 行にその提案 ID・対象 rule・最終状態で修正を保つ方法も書く。 |

既存の行には、必須キーの一部を欠くものや、ほかのキー（`approval_basis`・`target_sha256` など）を持つものがある。読むときは、上の必須キーと表のキーだけを当てにする。

### CI の governance gate の行（`.claude/changelog/governance-log.jsonl`）

CI に governance gate（`scripts/guard-change-category.py`）を置いた repository では、gate が rubric.json の変更を `P1_structural` に分類し、この台帳とは別のファイル `.claude/changelog/governance-log.jsonl` の承認の行と照合する。上の台帳の形の行は、gate は承認と数えない。gate の無い repository では、この節は当てはまらない。

承認と数える条件の正本は guard の docstring の「承認」と「cooldown」、必須キー（`timestamp` を含む）の正本は `plugins/skill-governance-config/config/governance-policy.json` の `change_log.required_fields` で、ここには写さない。必須キーは CI の `scripts/validate-governance-log.py` が新しい行に求める。発効と猶予終了の commit で確認する点は以下のとおり。

- `status: "approved"`・`category: "P1_structural"` で、`approver` に auto・pending を含まない名前（文字列か配列）を書く。
- `target_path` に L0 と assign 側の 2 本の rubric.json を入れ、`target_sha256` に path ごとの、commit する現物の sha256 を書く。`rubric_hash` の書き込みと派生の同期の後で測る（CI は `--proposal-id` を付けずに流すので、この一致が無い行は承認と数えない）。
- P1 には同じ path の以前の変更から 3 日の cooldown がある（日数の正本は policy の `cooldown_rules`）。cooldown を飛ばせるのは、承認済みで `incident_fix: true` の行だけ。
- 既存の行は書き換えない（gate は merge-base からの追記だけを認める）。

承認者の人数は、gate の条件（P1 は 1 名）ではなく上の「議決ルール」で決める。gate を通っても、議決ルールを満たさない発効はしない。

## solo_operator_mode（A1/C1, CD-009 パッチ）

1人運用環境では Proposer と Approver の兼任が構造上不可避になる。`governance-params.json` の `solo_operator_mode.enabled: true` を設定し、下記3条件をすべて満たす場合に限り自己承認を許可する。

参照する `governance-params.json` は repo root の `references/governance-params.json`（27章§11）。`.gitignore` の対象で repo には無く、使う作業環境ごとに同じディレクトリの `references/governance-params.json.example` を写して作る。ほかの 2 つ（`plugins/skill-governance-config/config/governance-params.json.example` と、`freeze` を持たない prompt-creator の実ファイル）との違いは SKILL.md「巻き戻し」の末尾に書いた。

| 条件 | 確認方法 |
|---|---|
| 1. 安定版凍結済み | freeze 条件（`governance-params.json` の `freeze`）を満たすことを人が確かめ、evidence に書く（`lint-rubric-violation.py` に freeze を判定する機能は無い）。台帳は run ごとの違反率を持たず、巻き戻しのときに手で書く rubric-versions.md も版ごとに `violation_rate_avg` を1つ持つだけなので、`freeze.consecutive_runs`（連続 run 数）は今の記録からは数えられない。数えるときは、score ログ（`eval-log/*/*-score.jsonl`）をその版の行（SKILL.md「巻き戻し」のとおり `rubric.rubric_hash` で絞る）にして時刻順に並べ、直近の `consecutive_runs` 件について、rule ごとの違反率（その rule が findings に出たレコード数 ÷ 件数）の最大と、各レコードの違反率（分母は `coverage.applicable_rules`）の平均を evidence に書く。満たすのは最大が `violation_rate_ceiling` 以下のとき（平均だけでは比べない。毎回違反する rule が 1 つあっても平均は 1/24 ≈ 0.042 で 0.05 を下回るため） |
| 2. would_flip=0 | `diff-rubric-impact.py --logs eval-log` 出力の `would_flip == 0`（合格から不合格に変わるレコードが無い）。score を持つレコードが 0 件なら script は exit 2 で止まり、この条件は満たしたことにならない。緩和の宣言（`remove`、`modify` と `relax`）では定義上 0 になるので、宣言が緩和の定義を満たす根拠を evidence に書く（上の「緩和と厳格化」）。兼任で Approver が根拠を独立に確かめられないので、条件 3 の LLM-reviewer に根拠も確かめさせる |
| 3. LLM-reviewer pass | 提案者とは別の context の LLM reviewer（SubAgent）が、影響評価の出力と条件 2 の緩和の根拠を確かめ、問題なしと判定した。その所見を evidence に書く |

solo_operator_mode 有効中の制約:
- major は承認しない (minor/patch のみ。下書きは置いてよいが、発効させない)。厳格化は major なので、solo では緩和（minor）と文言だけの patch しか承認できない
- 台帳の行に `solo_operator: true` と3条件 evidence を記録
- 兼任なしの reviewer が確保できた時点で `solo_operator_mode.enabled: false` に戻すことを推奨

**運用注記 (固定 TODO(human) ではなく機械検出可能な復帰条件)**: 組織メンバーが追加されたら `solo_operator_mode.enabled` を `false` に戻し通常の4ロールへ復帰する (自己承認許可を撤回)。復帰要否は `governance-params.json` のメンバー数変化を契機に判定できるため、人間の記憶に依存させず lint/通知で発火させる。
