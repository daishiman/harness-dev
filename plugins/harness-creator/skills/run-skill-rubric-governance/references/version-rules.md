# Rubric Semver

`rubric_version: MAJOR.MINOR.PATCH`

## major（厳格化）

- 新規ルール追加
- severity 引き上げ（low→medium, medium→high）
- threshold 引き上げ
- check 式の対象拡大

**猶予期間**: 14日以上。Approver 2名以上。

## minor（緩和）

- 既存ルール削除
- severity 引き下げ
- threshold 引き下げ
- check 式の対象縮小

判定を変える緩和は最低 minor。`diff-rubric-impact.py` の `required_bump` も、緩和なら提案の bump と minor の大きい方にする（patch の緩和は minor に上げる）。

**猶予期間**: 7日。Approver 1名 + Reviewer 1名。

**猶予期間を 0 日にできる場合**: 次の 3 つをすべて満たす緩和の minor は、猶予期間を 0 日にできる。どれかを満たさなければ 7 日を守る。

1. 向きを緩和と宣言している（`change.type: remove`、または `modify` で `change.direction: relax`）。
2. `diff-rubric-impact.py` の `would_flip` が 0 である（score を持つレコードが無く exit 2 で止まったときは満たさない）。
3. 承認者が緩和の根拠を確かめた（今まで合格したものがすべて合格のままである理由。`governance-board.md`「緩和と厳格化」）。

0 日にしたときは、発効の commit に入れる `closed` 行の `grace_period` に、`would_flip` が 0 であることと Approver が確かめた緩和の根拠を書く（[ログ形式](governance-board.md#ログ形式-loggovernance-logjsonl)）。猶予期間は、改正で落ちる Skill の作者に直す時間を残すためのもので、落ちる Skill が無ければ置かない（23章「改正の段階」3 の、影響を受ける Skill が 0 なら猶予期間を置かないのと同じ）。

## patch（文言のみ）

- rationale の言い回し
- typo修正
- コメント追加

判定を変えないので、緩和にも厳格化にも数えない。`diff-rubric-impact.py` は文言だけかを見分けないので、patch の提案を流すと `required_bump` が minor 以上になり、届かない警告が出る。文言だけであることは承認者が rubric.json の差分で確かめ、確かめたら patch で通す。

**猶予期間**: 0 日。

## 例外: 緊急パッチ

high severity のルールの **明らかな誤検出** は、同じ `rubric_id` の猶予終了を待たずに修正できる。ここで「即時」とは、この待ちを省くことを指す。現行版から patch を採番し、patch の議決と [CI の governance gate](governance-board.md#ci-の-governance-gate-の行claudechangeloggovernance-logjsonl) の承認・cooldown を満たして発効する。cooldown の例外はリンク先の条件に従う。
誤検出の固定は判定を変える緩和なので `required_bump` は minor になるが、この例外に限って下回る patch で出してよい。
発効時の台帳の行に `emergency: true` を記録し、48 時間以内に Reviewer が事後レビューする。結果は緊急パッチと同じ `proposal_id` の `status: "reviewed"` 行に追記する。発効時の行から [必須キー](governance-board.md#ログ形式-loggovernance-logjsonl) の値を写し、`reviewers` に事後レビューを担当した Reviewer を記載する。`rationale` に可否と根拠を書き、否なら次の手順で起票した提案の ID も書く。

- 修正前の判定が正しかった場合は、緊急パッチの差分を戻す提案を通常の手順で出す。戻す差分の向きを宣言し、`diff-rubric-impact.py` の `required_bump` に従う。
- 誤検出の修正が必要で、誤検出が「明らか」とは言えなかった場合は、同じ差分を通常の minor として出し直し、minor の議決ルールで承認を取り直す。

猶予中の提案と同じ rule を直した場合は、その提案の最終状態（たとえば `grace_check_profile` で指定する改正後の判定）にも同じ誤検出があるか確かめる。残っていれば、終了までに同じ修正を最終差分に加え、猶予中の提案と同じ議決ルールで差分を再承認する。その提案の終了の `closed` 行の `rationale` には、緊急パッチの提案 ID、対象 rule、最終状態で修正を保つ方法を記録する。

## 発効と猶予の終了

承認ボードの承認後、発効の commit から猶予を始める（`workflow-manifest.json` の `review → enact → grace → finalize`）。tooling 役が両方の commit を担当する。猶予が 0 日なら、発効の commit で承認済みの最終状態を適用し、台帳に `closed` を追記する。

1. **発効**。編集前に台帳を見て、同じ `rubric_id` に `status: "grace"` の後で同じ `proposal_id` の `closed` がまだ無い提案があれば、その提案の終了まで別の提案の発効を待つ。猶予 0 日の patch も待つ。例外は上の「緊急パッチ」に従う。発効できるときは提案で決めた semver に bump する。
   - 承認時の `approved` 行の `grace_period` には日数だけを書く。猶予を置く発効の commit で、同じ `rubric_id` と `proposal_id` を持つ `grace` 行を追記する。その `grace_period` に日数、実際の発効（`applied_at`）からその日数を数えた終了日（ISO 8601）、警告を出す rule があればその ID を書く。
   - 判定を変える `modify` は旧ルール・判定・severity を保ち、`grace_check_profile` に改正後の判定を指定する。severity だけを変える `modify` と rubric 全体の `threshold` の変更では `grace_check_profile` を置かず、猶予中は旧い値で採点する。作者には、承認された新旧の値、`diff-rubric-impact.py` の影響見積もり、`grace` 行の終了日を知らせる。
   - `add` は新ルールに `grace_warning_only: true` を付け、点数・合否・適用数・未採点数の集計から外す。`remove` は旧ルールと severity を保つ。警告は low の `grace_warnings` に出す。`add` に機械判定があればその違反を警告し、判定を人に委ねる場合は新ルールの確認を促す警告を出す。
2. **猶予の終了**。`grace` 行の終了日を迎え、実際の発効から所定の日数が経過したら、同じ `proposal_id` で 2 回目の commit を作る。現時点の rubric と採点コードに承認済みの最終差分を適用して、緊急パッチの修正を保つ。`rubric_version` は書き換えず、その時点の版を保つ。
   - 判定を変える `modify` は `grace_check_profile` を外し、承認済みのルール・判定・severity に切り替える。severity だけの `modify` と `threshold` の変更は承認済みの新しい値に切り替える。
   - `add` は `grace_warning_only` を外し、承認済みの severity を使う。判定を人に委ねる場合は、終了の commit で BD-004 と同様に rule ID と人の判定が必要な理由を [render-findings-score.py](../../run-build-skill/scripts/render-findings-score.py) の `LLM_JUDGE_RULES` に登録する。起案した判定条件を `check`、その根拠を `rationale` に書き、rubric verdict を出すときは `--write-rubric-verdict` と `--judgments` を組にして判定を受ける。登録した rule ID と理由が採点結果の `pending_human` に出ることをテストで確かめる。`remove` は対象ルールを削除する。
   - 台帳に同じ `rubric_id` と `proposal_id` の `closed` 行を追記する。終了の commit の後に対象 Skill を再採点し、score ログに残す（版が変わらないので `re-evaluate-on-rubric-bump.py` は対象を出さない）。

`threshold` を変える提案は `change.type: modify` と変更の向きを宣言し、`notes` に新旧の合格点を書く。`rule_id` と `change.severity` は省く。`diff-rubric-impact.py --threshold` には現行の合格点を渡す。厳格化では `severity_source: assumed` と最悪の場合の見積もりが出る。その出力を使い、採点ログの点数を新旧の合格点と比べて影響を補足する。

判定を変える `modify` と機械判定する `add` に猶予を置くときは、発効の commit で改正後の判定と文言を warning 用に実装し、旧判定と同じ採点結果が得られることをテストする。猶予中は対象 Skill を再採点し、`grace_warnings` に出た Skill と rule ID を記録する。終了の commit で改正後の判定を通常の採点に使い、警告との並行実行を外す。猶予が 0 日なら発効の commit で採点コードも最終状態にそろえる。

rubric を変更する各 commit で「同期義務」を実施する。CI に governance gate がある場合は `governance-board.md` の手順に従い、各 commit の L0 と派生の現物を測り、その `target_sha256` を持つ同じ `proposal_id` の承認行を追記する。承認・cooldown は発効と猶予終了の両方の commit に適用する。猶予終了の commit も、同じパスに緊急パッチを入れてから 3 日が経っていなければ、gate の例外条件を満たす場合を除き cooldown が明けるまで待つ。

## 提案 md の status

提案 md の front matter の `status` は、次のどれかにする。手書きと自動ドラフトの置き場は `aggregate-evals.py --list-proposals` で一覧できる。書き込み先の契約は [集計スクリプト](../scripts/aggregate-evals.py) を参照する。

| status | 意味 |
|---|---|
| `draft` | 審査の前で、rubric にまだ反映していない。front matter の `kind` で 2 つに分かれる。`kind: rubric-anomaly-delta` は `aggregate-evals.py` の自動ドラフト（異常の観測差分）で、改正案ではないので、改正するときは `templates/proposal.json` で別に起票する。`kind: rubric-update-proposal` は手書きの改正案で、影響評価への回し方は SKILL.md の局面カタログ「提案を探す」 |
| `pending` | レビュー中、または発効後の猶予中。承認や終了の記録を揃える途中 |
| `applied` | 承認済みの最終状態を反映し、台帳を `closed` にした。CI に governance gate がある場合は、最終の現物に対応する承認行もある |
| `rejected` | 承認されなかった。rubric に反映していたら、提案の「戻し方」で元に戻す |

## 同期義務

`ref-skill-design-rubric/references/rubric.json` 更新時:
1. `compute-rubric-hash.py` で L0 の `rubric_hash` を再計算する（L0 に書き込むので、ファイルの sha256 が変わる）
2. その後で `run-build-skill/references/rubric.json` を同期する。`rubric_version` と `upstream_version_pin` を L0 の `rubric_version` と一致させ（deep-merge upstream-source-of-truth）、`rubric_hash` を L0 のファイルの sha256 にそろえる（先に同期すると、1 の書き込みで RUBRIC_DRIFT になる）
3. `plugins/skill-governance-lint/scripts/check-rubric-sync.py` が exit 0 であることを確かめる（`rubric_version` と、厳密モードで `upstream_version_pin` および L0 ファイルの SHA-256 が一致することを機械検証する）
