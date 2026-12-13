# ハーネス較正の正本

対象は Claude Code、Codex、Antigravity、Grok の指示・設定・実行基盤と、harness-creator が生成する部品。根拠は 2026-12-08 公開の記事と、その記事に付属する二つの監査手順。モデル、作業、費用の条件が変わると有効な仕組みも変わる。記事のサポートデスク実験は仮説の根拠に使う。対象で測れない結果は未計測として報告し、記事の数値で代用しない。 [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/)

## 指針と適用先

生成は `run-build-skill` の [生成仕様](../skills/run-build-skill/SKILL.md#生成)、監査は同じスキルの [監査](../skills/run-build-skill/SKILL.md#監査) を指す。字面の検出器は [lint-harness-calibration.py](../scripts/lint-harness-calibration.py)。設定・ログ・実行基盤の意味は監査で判断する。

| ID | 正本の判断基準 | hc で効く場所 |
|---|---|---|
| A1 | 検証の儀式。既知の失敗や完了条件に結びつかない再読・再確認を取り除く。 | lint HC-01。 |
| A2 | 冗長なレビュー。同じ基準を中間操作ごとに当てる段の置き換え先は[結果と差分](#結果と差分)に従う。 | lint HC-02。[X1 の委譲とレビュー](#x1-監査で見る部位)。 |
| A3 | 推論の足場。考える場所・順序・内部推論の出力を求める台本や専用ツールを除く。 | lint HC-03。[X1 の指示・規則](#x1-監査で見る部位)。 |
| B1 | 固定手順。開かれた作業に固定順を付けると、モデルが見つける短い経路を使えない。 | lint HC-04。[作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `ordered_steps`。 |
| B2 | 狭いツール。重複する単一用途や未使用機能の常時読込は、説明と結果の負担を増やす。 | [X1 のツールとツール説明](#x1-監査で見る部位) で入力と差分を照合し統合候補を出す。 |
| B3 | 委譲の誤較正。同じ資料を読ませる固定の担当や、全件での委譲は費用と文脈の受け渡しを増やす。 | lint HC-06。[X1 の委譲とレビュー](#x1-監査で見る部位)。 |
| C1 | 小さすぎる予算。時間・費用・トークンの分布を見て上限を決める。 | lint HC-11。[X1 の実行ループ](#x1-監査で見る部位) で上限到達率と完了率を比較する。 |
| C2 | 時間感覚の欠如。実行を制限する時刻や経過をモデルに渡す。 | lint HC-08。[実行時の資源](#実行時の資源)。 |
| C3 | 強調語。通常の文で意図・条件・理由を示す。 | lint HC-09。 |
| V1 | 完成物を明確な完了条件に照らして検査する。 | [生成器](../skills/run-build-skill/scripts/render-frontmatter.py) の `verification` と[完了検査](../skills/run-build-skill/SKILL.md#完了検査)。 |
| V2 | 未達の条件・観測結果・再現方法を返し、その修正に限って上限まで再検査する。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `verification.max_retries` と[完了検査](../skills/run-build-skill/SKILL.md#完了検査)。 |
| V3 | 冗長な検証指示と中間品質レビューを省く。決定論的な依存・安全検査は必要な位置で行う。 | lint HC-01・HC-02。[監査・改善・作成の実行契約](../skills/run-build-skill/workflow-manifest.json)。 |
| E1 | 深さは対象モデルの effort で設定する。水準はモデルと代表タスクごとに測る。 | [製品別設定](#製品別の設定と配置)を読む[生成器](../skills/run-build-skill/scripts/render-frontmatter.py) の `effort`。 |
| E2 | 強調や台本化した推論で深さを調整しない。 | lint HC-03・HC-09。 |
| E3 | 仕事が浅いときは、指示を増やす前に effort を一段変えて測る。 | [改善の測定](../skills/run-build-skill/SKILL.md#改善)が `compare --changed effort` で測る。 |
| P1 | 探索を委ねるためゴール・理由・完了条件を渡す。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `goal`・`why`・`completion`。 |
| P2 | 順序や網羅が結果を変える操作に手順を指定する。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `ordered_steps` と lint HC-04。 |
| P3 | 古いモデル向けの規則と、その呼び出し・試験・文書を一緒に整理する。 | [X1 の指示・規則](#x1-監査で見る部位) の来歴と全参照を監査の差分案に含める。 |
| P4 | 残す規則に、発動条件と目的を添える。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `boundaries[].when` と `why`。 |
| T1 | shell、SQL、ファイル操作など、単純な入口の汎用ツールを優先する。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `tools` と[X1 のツール](#x1-監査で見る部位)。 |
| T2 | 同じ操作の単機能ツールや説明の重複を減らす。 | [X1 のツール](#x1-監査で見る部位) の統合例を差分案で使う。 |
| T3 | 権限・破壊的操作の境界を強制するものや、実測で有用なものを残す。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の道具と境界、および[X1 のツール](#x1-監査で見る部位)。 |
| M1 | 別の文脈が効くとき、独立判定が必要なとき、安全に並行実行できるときに委譲を検討する。 | [X1 の委譲とレビュー](#x1-監査で見る部位) で理由を照合。[生成器](../skills/run-build-skill/scripts/render-frontmatter.py) の委譲文。 |
| M2 | 委譲の選択をモデルに委ねる。独立した完了検査の境界を維持する。 | lint HC-06。[完了検査の独立性](#残すもの)。 |
| M3 | 各部分に要る資料・権限・文脈で仕事を分ける。 | [X1 の委譲とレビュー](#x1-監査で見る部位) で文脈と競合を照合。[生成器](../skills/run-build-skill/scripts/render-frontmatter.py) の委譲文。 |
| M4 | 既存の組織や分類をそのまま固定の役割にしない。 | lint HC-06。[X1 の委譲とレビュー](#x1-監査で見る部位) で定義と起動箇所を突き合わせる。 |
| R1 | 計画に使う実際の時間・トークン上限を知らせる。提示する値と執行する値を確かめる。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `resources` と[X1 の実行ループ](#x1-監査で見る部位)。 |
| R2 | 速さを優先するか、枠まで品質を上げてよいかを伝える。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `resources.pace` と lint HC-08。 |
| R3 | 早く止まりがちな場合は具体的な止まり方を挙げ、権限境界の承認を維持する。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) の `resources.avoid_stopping`、lint HC-10 と [判断と問い合わせ](#判断と問い合わせ)。 |
| R4 | 計画上限は代表作業で測って値を決め、差分案で強制停止に変えない。硬い上限が必要なら暴走の事例か測定を添えて分類 4 に記す。 | [作成仕様](../skills/run-build-skill/schemas/capability-spec.schema.json) と[生成器](../skills/run-build-skill/scripts/render-frontmatter.py) の `planning_limits`（分類 3）と `hard_limits`（分類 4）。 |
| X1 | 指示の監査は指示と道具の説明を、ハーネスの監査はコード・設定・実行の挙動を扱う。 | [監査の部位表](#x1-監査で見る部位) と [inventory の scope](../scripts/extract-harness-audit-evidence.py)。 |
| X2 | 前後の eval で成功基準のスコアと、全呼び出し・委譲・再試行を含む費用を比べる。 | [compare](../scripts/extract-harness-audit-evidence.py) と[改善](../skills/run-build-skill/SKILL.md#改善)。 |
| X3 | 基準の外にある問題は、作業したモデルに邪魔だった部品と観測事実を尋ねる。 | [実行後の聞き取り](../skills/run-build-skill/SKILL.md#実行後の聞き取り) と [inventory の `after_run_question`](../scripts/extract-harness-audit-evidence.py)。 |
| X4 | 無人実行に問題の報告手段を渡し、監査では保存された報告を証拠にする。 | [inventory の `problem_reporting` と `report-issue`](../scripts/extract-harness-audit-evidence.py)、[報告手段がないときの監査手順](../skills/run-build-skill/SKILL.md#監査)。 |
| X5 | モデルの変更時に、設定・撤去した防御・上限の実測を監査し直す。 | [inventory の `date` と `model`](../scripts/extract-harness-audit-evidence.py) と[報告の再監査欄](#結果と差分)。 |
| H1 | 来歴と四分類で、元のモデル・失敗・測定の有無を結ぶ。 | [X1 の指示・規則](#x1-監査で見る部位) と[報告](#結果と差分)。 |
| H2 | 保持する事実・能力・安全装置にも理由を残す。 | [四分類の分類 4](#四分類) と[保持項目](#残すもの)。 |
| H3 | 範囲を記録し、指摘ごとに位置・根拠・確度・差分案を揃える。 | [監査の成果物](../skills/run-build-skill/SKILL.md#監査) と[報告書式](#結果と差分)。 |
| H4 | 一件ずつ、本番相当の長さで、同条件の前後を測る。 | [compare](../scripts/extract-harness-audit-evidence.py) の比較契約と[改善](../skills/run-build-skill/SKILL.md#改善)。 |
| H5 | 日付を開始時に渡し、長い実行で経過時間を観測できるようにする。 | [実行時の資源](#実行時の資源)、[監査の開始日](../scripts/extract-harness-audit-evidence.py) と[生成器](../skills/run-build-skill/scripts/render-frontmatter.py) の資源文。 |

### X1 監査で見る部位

製品ごとに読み込む入口を先に照合し、対象の範囲に該当する行を一度ずつ見る。指示とハーネスの両方で同じ実行箇所が見つかった場合は、原因を説明できる行に証拠を束ねる。下のシグナルで見つけた候補を、実装・来歴・実行の記録と突き合わせる。該当する部位が無ければその旨を報告に書く。

| 何を見るか | どこを見るか | シグナルと照合する証拠 |
|---|---|---|
| 指示・規則（H1、H2） | 製品が読み込む指示、スキル、指示の組立て箇所、履歴 | 古いモデル名・事故・役割の列・毎回の確認・計画専用ツール・強調語を起点に、置いた時期と失敗を調べる。廃止候補の差分は [結果と差分](#結果と差分) に従い、撤去後に再測定する失敗例を揃える。 |
| 実行ループ（H1、H3、H4） | モデルを呼ぶループ、タイマー、計測、終了・割込の分岐 | `max_turns` や `max_steps` が対象モデルに対して小さいかは、代表作業の分布、上限到達率、完了率で判断する。資源の差分案では、数値の見直し（分類 3）、モデルに見せる上限と残り、急ぐか枠まで使うかの文を別々に確かめる。空応答・拒否・タイムアウト・割込からの再開が観測できるかも見る。 |
| ツールと結果（H1、H3、H4） | 登録・遅延読込、引数スキーマ、呼出し箇所、エラーと成否の返し方 | 同じ入力から件数・状態・名前を別々に返す束を見つけたら、`read_case(case_id, fields=["count", "status"])` のように、返す項目を引数に取る一つの読み取りツールの差分を提案する。返金額の上限や承認・権限を強制するツールは境界の目的を照合して保持する。無印の切詰め・空成功・同じエラーの反復、毎回の診断、失敗に見える承認通知、完了通知の代わりのポーリングを確認する。 |
| ツール説明（prompt Group 3） | ツール定義の名前・説明・引数と実装、システム指示のツール一覧 | 説明が短く契約が欠けていれば適用条件・引数・制約を具体化する。行動を強制する文・長い実例・重なる一覧があれば、定義がどちらで有効かを調べ、実例は必要時に読む資料へ移す。 |
| 文脈の管理（H1、H3、H4、prompt Group 4） | 履歴の保存、要約・圧縮、リクエストの組立て、キャッシュ計測 | 過去の `messages`・`tools`・システム指示の更新、残量の秒読み、モデルの途中変更、毎回変わる時刻や識別子、早すぎる圧縮を探す。対象の実効閾値、固定部分の比率、圧縮回数、課金区分別のトークン量を照合する。 |
| 委譲とレビュー（H1、H2、prompt Group 4） | エージェント定義、起動・待機・引き渡し・上限、評価の判断基準 | チーム名だけが違う担当、同じデータを読む連続役、引数一つだけ違う専門役、各操作後のレビューを探す。必要な文脈・権限、独立性、並行実行で減る時間を担当ごとに照合し、根拠のある分割と固定の役割列を区別する。 |
| 差し込み文（H2、H3、H4、prompt Group 4） | ツール結果とユーザー入力、その前後の指示、フックやプロンプト組立て | 毎回付ける確認・診断、結果に混ぜる指示やユーザー入力、現在日付と経過時間の置き場所を見る。日付は開始時、経過時間は各ターンの通知かモデルが呼べる道具に置き、実行中のモデルが読めることを確かめる。実行後に利用するだけのログは実行時の時計とは別に記録する。取得データには信頼境界を示す印を保持する。 |
| リクエスト設定と構成（H2、H3、prompt Group 4） | SDK とリクエストの作成箇所、ゲートウェイ、モデル設定、パイプライン | `effort`、古い thinking 設定、`max_tokens`、強制 `tool_choice` の再試行、タイムアウト・ストリーミング・キャッシュを対象製品の値と比較する。モデル呼び出し箇所を数え、整形や計数など入力から決まる処理はコード、判断はモデルへ置く案を検討する。 |
| セッション開始・再開（H4） | 起動・再開・圧縮後のフックと初期化 | 追記・上書き・外部作成・同文の差し込みが再実行でも安全かを調べ、繰り返しが実際に起こる条件と記録を示す。 |
| 利用量・実走・無人報告（H3、H4、X4） | 対象が明示する報告先、秘匿済みの実行記録・利用量・終了理由 | 失敗した呼び出し、復帰の試行、打ち切り、課金区分ごとの利用量、問題報告がどの部位を指すかを確認する。記録があれば件数・対象モデル・再現条件を用い、秘密値・ログの生行・会話は引用しない。報告手段がない無人実行には、モデルが呼ぶ道具の名前・入力・呼ぶ条件と、人が読む保存先・次回監査の読み方を一組の差分案にする。 |

## 四分類

| 番号 | 判断 | 扱い |
|---|---|---|
| 1 | 今のモデルが補える防御。 | 消す候補。廃止の仮説を前後で測る。 |
| 2 | モデル別に調整する設定。 | 対象モデルの設定に置き直し、必要なら値を再測定する。 |
| 3 | 測定で選ぶ上限・閾値・予算。 | 代表作業の測定案を出して計画上限の値を決める。計画上限を強制停止に変える案にはせず、硬い上限が必要なら分類 4 に根拠を記す。 |
| 4 | モデルが知り得ない事実、能力、運用または安全の境界。 | 適用条件と理由を書き、境界は完了条件の照合項目などへ移さず、元の適用範囲のまま独立した文で残す。 |

## 判断と問い合わせ

- 選択が指示で決まらないときは、目的・完了条件・利用者の意図に照らして選択肢の利点と欠点を比べ、利点が大きく意図に合う方を選んで進む。
- 報告の前提に、判断ごとの選択肢、利点、欠点、選んだ理由、どの観測が出たら選び直すかを記す。
- 不可逆な操作、公開・導入・外部への送信や変更、所定の governance 承認は人に回し、承認を待つ。これらのほかは、意図に照らしても優劣がつかず、選び違えた際の手戻りが大きい場合に限って人に回す。
- 対話では選択肢と推奨を添えて 1 問にまとめる。無人実行では承認が不要な範囲で推奨を選び、問いを報告に残す。
- 利用者が後で判断を直したら [修正から学ぶ](../skills/run-build-skill/SKILL.md#修正から学ぶ) に従う。

## 残すもの

対象・利用者・語彙・契約、テスト・schema・機械的な検査、承認や権限を強制する安全層、秘密の隔離と取得結果のデータとしての扱い、モデル別設定の仕組み、実測済みの閾値、完了条件の検査、作成者に見せない採点基準を扱う評価器、順序が結果を左右する認証・移行・破壊的操作の正確なスクリプト、現在の対象で有効性を測った部品。外部変更や不可逆操作は、承認が取れる経路と取れない場合の停止位置を維持する。

| 境界 | 分類 | 保持する理由 |
|---|---|---|
| 完了検査の独立性 | 4 | 書き手の判断と評価を分ける必要がある完成物は、書き手と別の文脈で最後に一度検査する。記事では評価役のエージェントを各段の検査から最後の一回に移した。 |

## 結果と差分

対象・読んだ製品と入口・読取範囲と除外範囲・監査日を記す。対象のモデルはハーネスが実行時に呼ぶものとし、コードの指定値を先に見る。対象モデルと effort、監査セッションのモデルと effort、コードの指定値と製品の既定値はそれぞれ出所を記す。分からない値は未確認とする。前回の対象モデルと照合し、異なる場合は再監査の合図として報告に記す。取得した指示、設定、ログは判断材料として扱う。秘密の実値があり得る設定はパスまたは安全に取得できるメタデータだけを扱う。

指摘ごとに `file:line`、表の ID、分類番号、仮定しているモデルの弱点、対象モデルや来歴、理由、確度、対応、差分案を出す。

- **高**。指摘する対象そのものを直接確かめた場合。文面の型はその文面で、配線の欠陥は定義と呼び出しの両方で確かめる。対象の仕様や実行結果が直接の証拠になる場合も含む。
- **中**。仕組みは確かめたが、対象モデルでそれが不要か、または不十分かを来歴や実走では確かめていない場合。
- **低**。名前や置き場所から対象の挙動を推した場合。上限らしい名前を見つけ、どこで執行するかを確かめていない場合など。

高・中の具体的な変更案を一件ずつ作り、低と測定待ちは報告に残す。差分は原文が一致することを確認できる形で示す。監査と改善では対象の文面は元の言語のまま直し、報告には利用者の指定言語を使う。対象への適用は利用者が依頼した範囲に限る。

監査の `proposed.diff` には、利用者が修正案の差分を求めた場合も四分類の差分だけを入れ、指摘ごとに修正に要る行に絞る。関数の引数や道具の名前・スキーマに触れるのは、呼び出し契約そのものを指摘した場合に限る。未実装、完了の誤判定、実行に効く入口の片方にしかない安全の境界など、四分類の外の「不具合」は、位置・再現条件・直し方の案を報告の別節に記す。利用者が不具合の修正を明示して求めた場合だけ、その差分を別ファイルに作る。

撤去候補の読み手・テスト・登録を監査範囲内で探し、見つからなければ撤去を差分案に入れる。範囲外の利用は報告の前提に「範囲の外は未確認」と記し、その可能性を理由に古い型を残さない。置き換え先がある古い型は、撤去と置き換えを同じ差分にする。対象に完了条件の記載がなければ、その目的から完了条件を書き起こして差分に含め、仮定は報告の前提に記す。

| 撤去する型 | 同じ差分に入れる置き換え |
|---|---|
| 中間レビュー（A2・V3） | 最終成果物を完了条件に照らし、書き手と別の文脈で一度検査する。 |
| 急かす文・残量の秒読み | R2 の方針と R1 の値を開始時に渡し、秒読みを外しても利用量の集計は測定に残す。 |
| 固定順（B1） | 目的と完了条件を示す。 |

道具の統合（T2・B2）や追加では、範囲内の呼び出し元を同じ差分で移す。統合する旧定義は撤去する。実装が範囲内にある場合は、同じ製品経路の定義と実装を同じ差分で変える。実装が範囲外の場合は、定義と呼び出し元を差分で置き換え、「実装は範囲の外で未確認。この差分を当てるには、実装の側の対応が要る」と報告の前提に記す。

ハーネス全体の監査では、設定と実挙動の食い違い、実行に効く履歴の書き換え、キャッシュ破壊、無印の切詰め、空出力を成功扱いする終了、余分なポーリング、再開時に繰り返す副作用にも注意を向ける。いずれもコードとログに結びつく範囲で扱う。

## 測定

静的な照合・模擬の試験・本番相当の計測の結果を個別に記し、実施できなかったものは「未計測」とする。静的な照合では変更が届く経路と根拠を確かめ、模擬の試験では分岐や計測の動作を確かめる。本番相当の計測でスコアと費用を比較する。指示が薄いという所見が先に出たときは、指示を増やす前に対象モデルに合う effort の一段階だけを変えて測る。

本物の作業を同じ長さで走らせる。対象のモデル、effort、承認・道具、採点条件、レートを揃え、変更がその設定なら変更側だけ指定の一要素を変える。難しい事例と削る防御が元々扱っていた失敗を含め、基準側を複数回走らせて通常のばらつきを記録する。スコア、完了一件当たりの実費、入力・出力トークン、経過時間、打ち切り件数を比較する。費用が測れない欄は未取得とし、勝敗も保留する。失敗時は記録を読んで原因を切り分ける。モデル更新とハーネス自体の変更は再監査の契機とする。

## 実行時の資源

対象のハーネスが、繰り返し作業を始めるモデルに、計画に使える時間・トークン・速度の方針と別に執行する硬い上限を渡す。トークン予算は対象モデルで値を変えて測って決め、未確認の値は明示する。開始日を渡し、時間の上限があれば上限に対する経過時間をモデルに見せる。避けたい止まり方を伝える。権限境界に達した場合は必要な承認と、そこで止まる理由を返す。環境の問題を無人で報告する道具がある場合は、その保存先を開始時に渡す。

## 製品別の設定と配置

2026-12-13 に隔離 HOME で `--version` と `--help` を確認した CLI は Claude Code 2.1.346、codex-cli 0.177.3、agy 1.5.30、grok 1.0.97。値の範囲は選択モデルで変わる。実行全体の時間とトークンの上限を CLI が受け取らない場合、呼出元の実行制限と利用量計測を使う。対応欄は制限の代替関係を示さない。

| 項目 | Claude Code | Codex | Antigravity | Grok |
|---|---|---|---|---|
| effort | skill・agent の `effort`、API の `effort` または `--effort` | `model_reasoning_effort` を `config.toml`、`-c` または agent TOML に設定 | `--effort` または CLI 設定 | `--reasoning-effort`（`--effort` も可） |
| 委譲の器 | `agents/*.md` の agent | `.codex/agents/*.toml` の agent。未投影の場合は同列の完了検査にある道具へキットの agent 本文を渡し、`context_isolation: fork` のときは親の履歴を渡さない。 | `.agents/agents/*.md` または plugin の agent | plugin の `agents/*.md` または `--agents`。登録された worker 名は `<plugin名>:<名前>` の形を使う。 |
| plugin の agent 登録 | `agents` または既定の `agents/` | `.codex-plugin/plugin.json` に `agents` の対応なし。プロジェクトの `.codex/agents/` に投影 | ネイティブ agent または変換した plugin agent | 互換 plugin の `agents/` |
| 完了検査 | セッション内を優先し、`Agent` に `subagent_type` でキットの評価役名、`description` で作業名、`prompt` で評価指示を渡す（公式 subagents 文書、after3 では未確認）。新規プロセスは `claude --agent <キットの評価役名> -p "<評価指示>"`。 | 対象外から `codex exec -s read-only --skip-git-repo-check "<評価指示>"` を起動できるか先に確かめる。起動できなければ `spawn_agent` に `task_name`・`message`・`fork_turns="none"` を渡し、対象の指示は監査資料として扱うよう伝える。子の判定と「対象から独立した検査は未達」を並べて報告する。after3〜after5 では初期化が権限エラー、サンドボックス外の再試行が承認要求で拒まれ、子の初期文脈には対象の `AGENTS.md` が入った。 | 独立の文脈を確認できる経路を選ぶ。新規プロセスの入口は `agy --agent <キットの評価役名> -p "<評価指示>"`。セッション内の候補は `invoke_subagent` の `Subagents` に `TypeName` と `Prompt` を渡す形（[公式の subagent 文書](https://antigravity.google/docs/subagents/) の道具名と [フックの橋渡し](../scripts/antigravity-hook-bridge.py) が扱う入力。quota のため 2 周目の実走は未確認）。セッション内の独立性を確認できるまでは新規プロセスを優先する。 | `spawn_subagent` の `prompt` に評価指示、`description` に作業名を渡す。無人実行では対象外から `grok --cwd <対象外> --agent <評価役の定義> --prompt-file <評価指示のファイル> --permission-mode dontAsk --max-turns 8 --no-subagents --disable-web-search` を使う。評価指示に読むファイルを限定し、条件別の判定と根拠を求める。after5-grok では渡した 2 ファイルだけを読み、約 159 秒で判定を返した（終了 0）。`--prompt-file` と `-p` は併用できない。 |
| 製品側の上限 | print の `--max-budget-usd`、公式文書にある `--max-turns`、hook の timeout | exec を呼出側の制限で区切る | `--print-timeout` | `--max-turns` |
| 無人実行 | `claude -p` | `codex exec` | `agy -p` | `grok -p` |
| 無人でのスクリプト実行 | `claude -p "<指示>" --allowedTools 'Bash(<許すコマンド>)'` の順で渡す。`--allowedTools` は複数の値を取るため、その後ろの指示も許可の値に含まれ、起動前に終了コード 1 で止まった。指示を `-p` の直後に置くと、`Bash(python3 -I <絶対パス>/probe.py *)` で許可した `probe.py` は実行され、`other.py` は `This command requires approval` で拒否された（2026-12-13 の実走、Claude Code 2.1.346）。 | `-s workspace-write` で出力先を作業領域に限定 | `--mode accept-edits` と `permissions.allow` の `command(...)` を設定。2026-12-13 の実走では agy 1.5.30 が `429 RESOURCE_EXHAUSTED` で停止し、この許可の挙動は未確認。 | `allow` に当たらないコマンドの扱いはモードが決める。スクリプトを既定で拒否するには `--permission-mode dontAsk` と対象を絞った `--allow 'Bash(...)'` を使う。Grok は `~/.claude/settings.json` と `~/.claude/settings.local.json`、作業先からリポジトリのルートまでの `.claude/settings.json` と `.claude/settings.local.json` を読み、許可を合流させる。ユーザー側の Claude Code の許可を外すには `HOME` を空の一時フォルダにし、`GROK_HOME` に普段使う `.grok` の絶対パスを渡して Grok の設定と認証を保つ。Grok 自身の許可も引き続き有効なので、合わせて確認する。対象ルートや途中のディレクトリに `.claude/settings*.json` がある場合は、追加で許可されるコマンドを `deny` で塞ぐか、合流後の許可を確認してから実行する。2026-12-13 の実走（grok 1.0.97）では、普段の `HOME` で `acceptEdits`、`dontAsk`、`default` のすべてが `--allow` に指定していない `other.py` を実行した。`.claude` の無い一時フォルダから `HOME` を隔離すると、`acceptEdits` と `dontAsk` の両方で `probe.py` は実行され、`other.py` は `permission required ... headless run cannot ask` で拒否された。隔離による拒否を確認したのは `.claude` の無い作業先だけで、プロジェクト設定がある場合など、ほかの条件は未確認。after4-grok では `python3 - << 'PY'` が `Bash(python3 *)` に当たらず承認も求められなかったため、キットのスクリプトは `python3 -I <スクリプトの絶対パス> ...` とファイルを指定して呼ぶ。 |
| 入口の指示ファイル（対象ルート） | `CLAUDE.md` | `AGENTS.md` | `AGENTS.md` | 信頼したディレクトリでは `AGENTS.md`。未信頼では読まれない（`grok inspect --json` の `projectInstructions` で確認）。 |
| 文面と実装の監査 | skill・agent・command、hook・MCP・plugin | agent TOML、hook・config・plugin・skill | `.agents` のルール・agent・hook・MCP、plugin | `.grok` のルール・agent・hook・MCP、plugin |

仕様の出典。 [Claude Code CLI](https://code.claude.com/docs/en/cli-reference)・[skills](https://code.claude.com/docs/en/skills)・[subagents](https://code.claude.com/docs/en/sub-agents)・[Codex 設定](https://learn.chatgpt.com/docs/config-file/config-reference)・[Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)・[Antigravity CLI](https://antigravity.google/docs/cli/headless/)・[Antigravity 設定](https://antigravity.google/docs/settings/?tab=cli)・[Grok CLI](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-shell/README.md)

Codex の互換 manifest は公式フィールド一覧と CLI 0.177.3 の読み込み実装を照合した。agent 定義の設定先はプロジェクトまたはユーザーの `agents/`。 [互換 manifest の公式仕様](https://developers.openai.com/plugins/deploy/submission#manifest-fields)・[0.177.3 の実装](https://github.com/openai/codex/blob/rust-v0.177.3/codex-rs/core-plugins/src/manifest.rs)・[カスタムエージェント](https://learn.chatgpt.com/docs/agent-configuration/subagents)

### 完了検査の回数と書き戻し

評価役には [elegant-initial-draft-evaluator.md](../agents/elegant-initial-draft-evaluator.md) の契約、完成物、完了条件、実施した検査だけを渡す。書き手と対象から独立した読み取り専用の文脈を使う。新規プロセスは対象の指示が読み込まれない対象外のディレクトリから起動し、対象は絶対パスで渡す。判定が返らないときは一回だけ起動し直し、それでも返らなければ該当条件を「未検査」として報告を締める。証拠を得られない条件も「未検査」とする。不合格を直したときは、直した条件だけを一回検査し直す。報告に評価役が見た成果物の版（SHA-256 または更新時刻）を記し、判定の書き戻し後に成果物を変えた場合は、その変更も記録する。
