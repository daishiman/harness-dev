# Changelog

## 0.10.1 - 2027-01-02

### Changed

- 0.10.0（北原さんの教材2本・目標のHTML表示）と 0.9.18（目的を先に確かめる・期報は3つの数字・ズレは理由を見て直す）を1つの版にまとめた。ナレッジは合計 1071 件（0.10.0 の 1064 件と 0.9.18 の 7 件。番号の重なりと削除は無い）。

### Fixed

- 週報の手本の「体験診断」を、相手の返事に左右されない「日程を打診する」の書き方にそろえ、行動目標の動詞の決まりとテストの対象に「設定する」を加えた。
- 対話で確かめた目的を `goal_purpose`（フィールド #39）として整形まで渡し、次の回は前回・上位の目標から読むようにした。受け渡す欄が無く、同じことを聞き直す余地があった。
- ナレッジ7件の出所の種別を `teaching-material` に直し、検知の対象と参照の表に `LINE/`（北原さんの全体メッセージ）を加えた。
- 利用者自身の記録（`引き継ぎ/`・`提出用月報/` など）、報告と返信が混ざる `北原さんへの報告/`、二次まとめ・検証記録の置き場を、ナレッジの検知から除いた。原本と利用者の記録が混ざる置き場（`アカデミー/`・`合宿/` など）は、取り込む前に利用者がファイルを選ぶようにした。個人の記録がナレッジへ混ざる余地があった。
- 月報フィードバックの置き場を実物の `動画教材/月報フィードバック/` に合わせ、目標設定のたびに読むようにした。以前のパスでは見つからず、種別も教材と判定されていた。

## 0.10.0 - 2027-01-02

### Added — 北原さんの教材とナレッジ

- 北原さん作成のPDF教材2本（発信と活動連動 2027 / 起業初期の行動版）の全文を `knowledge/sources/教材/` に書き起こし、51件のナレッジとして追加した（合計 1057 件）。
- **`skills/run-ubm-goal-setting/references/activity-link-goal-frame.md`**: 2本の教えを月報・週報の目標と助言へ落とす参照フレーム。起業初期か今のお客様がいるかで使う教えを分ける。公式21ブロックの見出しと週報の質問数は変えない。
- 相談の思考フレームに GF-11〜GF-13（誰のための発信・活動か／次の場への接続／数字で割って止まっている所を見る）を追加した。
- `tests/test_teaching_material_coverage.py`（教材の全項目がナレッジにあること）と `tests/test_activity_link_frame_wiring.py`（フレームが各手順から読まれ、参照先の ID が実在すること）を追加した。
- 北原さんの「日々の改善が、人と組織を成長させます」の原文とナレッジ7件・根拠付き関係2件を追加（合計1,064件）。検証用HTMLや一時同期フォルダを教材の自動検知から除外。

### Added — 目標の構造化HTML表示

- 保存済みの選定を次回へ自動で引き継ぎ、原文改訂・競合・対象外の履歴変更を停止。生成に使ったvisual-plan.jsonを保存対象へ列挙する。
- 数字の符号・桁・単位・限定条件と期限の途中切断を拒否し、区分見出しへの非表示図解を防ぐ。明記されたH2の両セクション共通も両表示用途へ反映。
- 原文からAIが選ぶ主目標・重要数字・期限の冒頭摘要を追加。原文値と単位・表示用途を検査し、確認中や旧指標を数値の再決定なしで表示。
- 今回の目標のHTML生成でAI選定の図解プランを必須化。対象の全表示用途の摘要と図解判断（省く理由を含む）を検査し、履歴だけの変換は`--history-only`で区別。期日を同じ項目に拘束し、確認中の値を目標・実行案にする指定を拒否。
- 手順・日程・構成を本文中のHTML/SVG図解へ追加する生成器を分離。図解の全ノードを原文引用へ拘束し、本文とチェック状態を保全。
- 長い前提を原文の話題別索引・開閉カードに分け、4層の期間・現在地・根拠引用を図示。Claude Code等の親が作る表示プランに原文SHA・全行被覆・Markdown境界・引用実在の検査を追加。
- 上位目標の参照は全幅の1件表示タブへ集約。ヘッダーは切替と1行の原文指標だけに抑え、本文側と同期し、長文でヘッダーを拡張しない。
- 内容の対応を上位原文ノード→矢印→下位原文ノードの縦図で表示。記載確認は実線、未確認・期間外は破線とし、本文で必要なときに開く。
- 管理専用の上位目標を提出表示へ引用しない。期間外の関係は要確認とし、HTMLが原文と表示プランからの生成結果に一致することも検査。
- 4層のMarkdown正本を保持し、期間別HTML・履歴インデックス・相対リンクを生成する共通レンダラーを追加。
- 和文箇条書きの段落連結を解消し、期日、固定目次、提出/管理切替、検索とスマートフォン表示を整備。
- 原文保持・ID一意・リンク先の実在を検査し、HTMLを既存の承認付き保存へ追加。
- 対応期間への移動、期間の明示と確定操作、常時使えるSP目次、今日を含む記録、本文18pxを整備。
- 金額のコンマ表示と常時角丸ブロックを追加。時刻・URLの誤分割、番号付き手順と共通節の区分を修正。
- 20独立CLI評価は修正前の入力に対する結果として保持。
- ブラウザ標準印刷とボタン印刷を共通化し、現在viewの全文展開と印刷後の状態復帰、A4の改ページ・白黒・ナビ除外を追加。
- 初回フォルダ未作成に対応し、原文ハッシュmetaと共通資産の照合・拒否テストを追加。
- 期間・表示用途・章タブをヘッダーへ固定。実測高に合わせたジャンプ位置、句点ごとの表示改行、見出しのサイズ/配色差を追加。Markdown本文の生成にも句点改行を指定。

### Fixed

- `extract-goal-visuals.py` も、markdown-it-py が無い環境では `requirements-html.txt` を案内して終了コード2で止まる（先に走るのに案内が無かった）。
- 新しく足したナレッジ58件のうち37件の背景などから、原文に無い断定と数値を外した（数値は引用と詳細に残す）。
- 差分検知が vault の `教材/` を `teaching-material` に分類する。全件の作り直し（Rule F の `full`）は一括で空にせず、検知したソースだけを作り直し、検知に出ない登録行は残す（手順どおり動かすと、同梱教材や直接貼り付けのナレッジが消えていた）。
- 既存の目標の見直し（goal-reviewer）が、月報・週報のときに発信と活動の連動フレームの差し戻し条件を読む。
- 相談（run-ubm-consult）: 段階の見分け・保存の同意・解決策の根拠の条件を1か所にまとめ、`validate-consult-session.py` 0.6.0 が根拠の発話IDの重複と空を拒否する。
- 目標設定（run-ubm-goal-setting）: 各 Phase の完了条件と手順・データ契約の食い違いを直し、`tests/test_goal_setting_phase_contract.py` で固定した。
- 目標設定: 前回の未達を挽回しないと決めたときの書き方を「今回は挽回しない（理由：…）」の1行にそろえ、`validate-goal-output.py` が理由の空欄と期日の混入を止める。
- 相談: 途中で止めた記録にも所有感の確認を求め、使わなかったナレッジには「候補不採用：理由」を残す。未収束の記録の次の一歩は、目標設定の行動候補にせず、未解決の論点として情報収集のサマリーに載せる。
- ナレッジ同期: 更新で ID が変わったときの関係の付け替え（`id_replacements`）、見送ったソースの報告、`youtube-registry.json` の検査対象からの除外を追加した。
- ナレッジ同期（run-ubm-knowledge-sync）: 更新（U-1〜U-4）と分割（S-0〜S-4）の手順を定め直し、登録簿を最後に保存する順にした。採番は削除済みIDも含む最大値の次を使う。分割の保存が途中で止まった残りは、次の回の最初に見つけて先に復旧する。`tests/test_knowledge_update_contract.py` で固定した。
- `detect-knowledge-updates.py` 0.3.0 は、登録済みなのに見つからないソースを `MISSING|パス` で知らせる（終了コードと NEW・MODIFIED の形は同じ）。`check-knowledge-split.py` 0.2.1 は生成ファイル2つを分割の対象から外す。
- 目標設定: 種別を引数で渡しても目標期間を必ず確かめる。期報の期間を「暦月」と書いていた1か所を最終月曜起点にそろえ、既存目標の見直しが選択と集中のフレームも読む。

### Changed

- 目標設定の R2・R3・R4 が、差分分析・目標設定・行動計画の場面で上のフレームを読むようにした。

## 0.9.18 - 2027-01-02

### Added

- 北原さんの「ズレを見ない人は、1年後も同じ場所にいます」(2027-01-02) からナレッジを 7 件追加した（PR-466〜468・AG-268〜270・MS-159。合計 1013 件）。原則DBには、引用として PR-466・PR-467・AG-268・AG-269・MS-159 を、「全フェーズ共通」の早見表に PR-466・AG-268・AG-269・MS-159 を載せた。

### Changed

- 前回との差を聞くとき、ズレそのものは責めず、理由を聞いて次の行動を直す言い方にした。
- 売上目標を決める前に、誰のため・なんのためを確かめる手順を足した（上位の目標に書いてあれば見せて確かめるだけ）。
- 期報は「いくら売るのか」「何件、成約するのか」「毎日、何をするのか」の3つで決めると明記した。

## 0.9.17 - 2026-12-15

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.9.16 - 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 0.9.15 - 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 0.9.14 - 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 0.9.13 - 2026-12-13

- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 0.9.12 - 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## 0.9.11 - 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 0.9.10 - 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- **`extract-plugin-root.py`**: 共有のルート契約を 6 スキルの実行時ルートの説明とそろえ、同梱スクリプトが定義ファイルの `name` を照合してプラグインのルートを返すことを明記した。

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。agent を起動する skill には、起動口の読み替え (Claude Code は `Agent` に name、Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` へ `agents/<name>.md` の本文、Antigravity は同名 subagent を `invoke_subagent`、Grok は `spawn_subagent` に `<plugin名>:<name>`) と、子の完了を待ってから結果を受け取ることを 1 行で書いた。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。
- **`hooks/hooks.json`**: `ubm-write-path-guard` の timeout をミリ秒の 10000 から秒の 10 に直した。
- **README**: 4 製品への入れ方と製品の違いの表を写さず、repo の README「Part 1: 導入」と harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` を指す形にした。

### Added (2026-12-11 Antigravity から hook を呼ぶ)

- **Antigravity の hook**: `.antigravity-plugin/hooks.json` を足し、Claude Code 用の hook を harness-creator の `antigravity-hook-bridge.py` 経由で Antigravity からも呼ぶようにした。書き込み先の guard を write_file・edit_file に当てる。

- agents 9 本の frontmatter で文脈の分け方を書くキーを `isolation: fork|inherit` から `context_isolation: fork|inherit` へ移した。Claude Code の公式の `isolation` は `worktree` だけを取るので、旧キーのままだと公式の意味とぶつかる。skill-governance-lint の validate-frontmatter は旧キーを warn、両方あると error にする。 run-ubm-youtube-ingest の R2・R3 prompt も同じキー名で指すようにした。

## 0.9.9 - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.9.10 までの変更は 0.9.10 の節にまとめて書いた。

## 0.9.8 - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.9.10 までの変更は 0.9.10 の節にまとめて書いた。

## 0.9.7 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.9.6 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.9.5 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.9.4 - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.9.3 - 2026-11-03

- **基準値の問い返し**: 動画 HhepN-yxgsc の取り込み（MS-151〜153・PR-438〜444・AG-234〜240・CP-105）に合わせ、挑戦宣言の「2. 目標」と1年の目標の確定（R3 ターン3E-1年 の問6・問7）で、数字を前回より下げる答えや「届きそうな数」の答えに、3〜5年後の規模から割り戻す問いを確定前に1回返す。値はユーザーが決め、北原さんの言葉は PR-439・AG-234・MS-152 から引用1文まで。
- 年間→3ヶ月→1ヶ月→1週間の直属上位との対応を既存の四層連携規則へ集約。各層内は売上→成果→行動から逆算し、最終到達点と期間ごとの実行値を区別する。
- 月間・週間は前回目標と実績差分に基づく軌道修正を許容。上位の最終到達点や過去目標・実績を自動変更せず、変更理由と上位達成への影響を管理用に短く記録する。
- 四層照合は月別4内訳の見直し記録と実際の上位配分・月の実行値・週の月額参照を検査し、同値一致と調整確認を区別。年間到達点・期全体の同値継承や記録のない不一致は従来どおり厳格に検査する。
- **共通部品A〜G**: `references/output-formats.md` の冒頭に、全層共通の正本として A 行動行・B 成果目標と売上貢献の根拠・C 設計順序と4層・D 前回ブロック・E 軌道修正記録・F 層別差分表・G 原理原則の基準を置いた。契約・手順・手本の再掲は、共通部品への1行参照に置き換えた。「正本が勝つ」の宣言は `output-formats.md` の冒頭1か所だけに置く。
- **月報の提出用＝管理用の射影**: 提出用は管理用と同じ項目名・件数・単位・期日を持ち、チェックボックス・グループ見出し・`→ 売上貢献：` の行・本文中の個人名だけを外す。人数・件数への合算はやめた。照合の鍵を保つため、全層で項目名（「：」より前）とグループ見出しに個人名を入れない（例 `### → 提案の受諾：Bさんの受諾（100000円）`）。
- **週の正本と日付索引**: 週報で済／未済を付けるのは【今週の行動目標（行動管理・優先順位付き）】の行だけ。【今週の大きな到達ライン】と月報の【今月の日別タスク】は日付索引 `- {M/D（曜）}：{項目名}、{項目名}` にし、その日のやらないことは行末の `｜やらない：{内容}` に書く。週報の【プロジェクト別タスク】は出力しない（方式1／方式2 の区別は廃止）。月報の【プロジェクト別タスク】は `### {案件名}`＋`- 先方担当者: {名前}`＋`- [ ] {項目名}：{何をする}　期日{トークン}` にし、`[期日] [提出先・宛先]` の書式は廃止した。
- **挽回＝対応行**: 前回ブロックの「未達を挽回するための行動」は4層とも `- {前回の項目名}：{起点}→{到達点}（今回の行動目標「{今回の項目名}」で実行）` の1形。未達が無ければ `- なし`、初回は `- 初回（前回正本なし）`。
- **期日の FAIL 化**: 今回の期間の行動目標の行は、行末を `期日`＋トークンで終える。トークンは `M/D`・`YYYY-MM-DD`・`{曜}曜`・`毎日`・`毎朝`・`毎週`・`今週`（週報だけ）。`毎月`・`今月中` は FAIL。前回ブロックの転記行・習慣目標・振り返りには掛けない。
- **行動の配列を1つに（`references/data-contract.md`）**: `action_daily`（#14）と `action_period`（#15）を #14 `actions`（`{item_name, what, deadline_token, outcome_group}` の配列）へ統合し、#15 は欠番にした。#37 `prev_not_doing_check`（週報・月報の Step 1。週報＝前週の日付索引の `｜やらない：`、月報＝前月の【今月やらないこと】を守れたか）と #38 `principles`（月報のみ・Step 4。共通部品G の行動の動きから今月特に守るものを1〜2行、引用ではなく当てはめで書く。月報の【北原さんの原則（今月特に守ること）】の生成元）を足し、全37フィールド（#1-38、#15 は欠番）になった。
- **中間成果の第3の形**: 貢献0の括弧は `0（{同じ文書の直接成果の項目名}を支える）`・`0（{M}月の{直接成果の項目名}を支える）`・`0（{M}月計上・{根拠}）` の3形だけ。グループ見出しの0円は `（0円）` だけ。
- **前回ブロック**: 前回の正本が無い欄は省かず `- 初回（前回正本なし）` の1行を置く。週報の必須見出しに前週ブロック12見出しを加え、目標欄に項目があるのに実績・差分の欄が無ければ FAIL。【今週の見直し記録】と月報の冒頭の【確認された情報】の `行動の見直し：` 行は書式を検査する。実績に ○/△/× を書かず、未確定は「確認中」と書く。
- **`validate-goal-output.py` 0.4.0**: 行末の期日トークン・貢献0の括弧3形・前回ブロックの初回マーカーと挽回の対応行・行動の見直し記録・日付索引・週報の前週ブロックを検査する。
- **`validate-cross-level.py` 0.4.0**: 軌道修正記録の分割規則を `validate-goal-output.py` と共用する。`--no-yearly` のとき、`--quarterly` と同じフォルダに期報の期間を含む1年目標があれば WARN を出す（rc は変えない）。`--yearly` の機械強制の説明は `references/validation-gates.md` の「IN3 の1年層の引数」を正本にした。
- **手本と資産**: `assets/golden-sample-weekly.md` を上の規則で書き直した（日付索引・対応行・項目名に個人名なし・形1と形2の貢献0）。`assets/interview-quick-templates.md` から週報のプロジェクト別タスクのターンと、期報のプロジェクトの問いを外した。`assets/action-goals-best-practices.md` の例を新しい書式にそろえた。golden の振り返りから行動目標・成果目標の行を写したチェック行を外し（済／未済は行動目標の行だけ）、形2の手本を当週の外の月（`0（8月の提案の受諾を支える）`）にした。
- **版履歴の置き場所**: `references/version-history.md` は凍結し、以後の版履歴は本ファイルに書く。`data-contract.md` の末尾にあった文書版の履歴は、本ファイル末尾の節へ移した。
- **原理原則を全層の大前提に（共通部品G）**: 北原さんの全体メッセージ「成果を出す人の原理原則」（2026-11-03 共有）を、1年・期報・月報・週報の目標設計の基準にした。売上＝挑戦が経済を循環させた結果、成果＝挑戦への YES（同じ人と連続し周りへ広げる）、行動＝見せる・徳が積まれる挑戦を組む・本気で誘う・可愛がる（直下を導く）・可愛がられる、1年・期報＝個から集へ・川上と大義、と写像する。R3・R4 の逆算と goal-reviewer の6 関係構築軸・coordinator の評価基準・thinking-guide 5-C から1行で参照する。出力の見出しと行動行の書式は変えない。同じ文書で項目名が重なるときは、案件・内容の語か人名以外の区別語の括弧で分け、1行へ合算しない（共通部品A）。goal-reviewer の報告テンプレートの項目11を、本体と同じ「実績から行動を見直しているか」にそろえた。
- **#37 は週報・月報（確定事項K の改訂）**: #37 の対象層の記述をすべて「週報・月報」にそろえ、週報のターン1と月報のターン2（`assets/interview-quick-templates.md`）に #37 を集める問いを1つずつ足した。月報・期報の【前回のやらないことが守れたかチェック】は今回の案の重複確認で #37 と意味が違うため、「やらないことの重複チェック」に改名した。
- **月報の軌道修正の記録先**: 冒頭の【確認された情報】（提出用・管理用の両群の前に1回だけ置く共通ヘッダー。公式21ブロックの外）。置き場所は変えず、呼び方をこの名前にそろえた。
- **金額を追い、成果・行動はその手段**: 根本で追うのは売上（金額）。成果目標はその売上につながる YES を人数・件数で、行動目標はその成果につながる動きを回数・件数で置く（売上→成果→行動の逆算。共通部品C）。人数・回数を売上の代わりに置く書き方や、売上を目標から外すと読める書き方を改めた。北原さんの言葉（「売上目標は追わない。人との関係を育むことが一番大事」ほか）は引用本文を変えず、目標への当てはめは共通部品G の1か所に置く。週報の【今週の最重要数字】は今週の売上の数字と、その売上につながる核心成果の人数・件数。1年の【今年の最重要数字】は売上（月間売上到達点）と継続コンサル人数を対で置き、月報の【今月の最重要数字】は当月の売上目標の金額（`今月の売上目標：{金額}` の1行）と、その売上につながる人数・回数・件数で書く（確定事項Q。週報・月報・1年は「売上＋人数」の対にそろい、期報は最重要数字を置くときに同じ形にする）。
- **共通部品G の運用**: 【関係構築チェック】などの旧基準の3項目を、R5・面接テンプレートの【関係構築チェック】・thinking-guide・SKILL・R3・coordinator で G への1行参照に置き換え、coordinator の評価優先度は G を最上位にした。成果目標は前回 YES をくれた人から先に聞き（R3 の入力に #8・#9 を足す）、goal-reviewer の項目6は `### → （土台）` の行を除いて判定する。原則DB（`skills/run-ubm-knowledge-sync/assets/kitahara-principles-db.md`）は引用本文を変えず、適用行だけを G・A への参照と A に従う行の例に直した。
- **運用の明確化**: 北原さんの原則引用は、ターンテンプレートに固定した引用のほかに1対話あたり1〜2回まで。月報の日付索引は共通部品F の1行で決める（旧詳細版＝作る／簡潔版＝作らない）。差分0は `±0` と書く。期報の聞き取りから「北原さんの原則でこの3ヶ月の判断の軸に置くものは？」を外した（#38 は月報のみで、期報・1年は月報の見出しを継承しても【北原さんの原則（今月特に守ること）】と【前回のやらないことが守れたか】を出力しないと読み替え規則に明記したため）。`references/data-contract.md` の §4.5 は、月報・期報の必須見出しの件数と逐語一覧の正本を示す形にそろえた。
- **前回 YES をくれた人から聞く（名前は対話の材料）**: 前回の成果実績（#9）の要素は `項目名：実績数値・完了日` のままで、YES をくれた相手の名前は書かない。名前は R1 ターン1A の問2 と iqt の週報ターン1・月報ターン2・期報ターン2 で対話で確かめ（分からない分は「確認中」）、Step 3 の候補に使う。連続の判定は前回の成果目標の本文にある相手から読む。初回は R3 ターン3C-2 と iqt の成果の問いで既存の取引先・紹介元・可愛がってくれている人を確かめて候補にする。1年だけが初回（前年の1年目標は無いが期報・月報はある）のときは、R1 7.1 でターン1E へ進み、直近の期報・月報の成果目標の本文にある相手から読む。G に初回・1年だけが初回・確認中の扱いと、連続の判定の結果の文（当てはまるものを併記）を置き、goal-reviewer の項目6・報告テンプレート・R5 ターン5A は G に従う（文書だけを読むレビューは、前回の成果目標の本文に相手の名前が無い項目を確認中として扱う）。iqt の週報ターン1は、成果（項目ごと・名前）と行動の実行状況を別の問いに分けた。
- **層間一致検査（`--peer`）は金額2値だけ**: 各層の最重要数字は「その層の売上とその内訳」で層ごとに値が違うのが正しいため、`validate-goal-output.py --peer` の比較から外し、`SKIP` 行で理由を印字する（`WEEKLY_EXEMPT_ANCHORS` は廃止）。比べるのは今期の売上目標と累計売上実績の2値。1年の到達点の継承は `validate-cross-level.py` が rc を持って照合する。
- **フィールドの閉包を機械で確かめる**: `data-contract.md` §3.1 の表に「集める問い」「出力する層」の2列を足し、`tests/test_field_closure.py` で、全フィールドに問いと出力層があること・週報と月報のテンプレート変数が出力層と合うこと・#37（週報・月報）と #38（月報）の見出しを期報と1年が出さないこと・参照するターン見出しが実在すること・旧基準の言い換え（類型3種。発話テンプレートの `>` 行も含む）が残っていないことを検査する。期報・1年だけの節の値（事業の柱など7つ）と売上・成果の挽回はこの表に行を持たず、検査の範囲外であることを §3.1 に明記した。
- **最重要数字の売上の行を照合する**: 月報の【今月の最重要数字】の `今月の売上目標：{金額}` の1行に続き、期報の【今期の最重要数字】（任意）も同じ形で `今期の売上目標：{金額}` の1行と、その売上に至る人数・回数・件数を置く（人数・回数・件数の基準は【今期の売上以外の成果目標】で合意した今期の成果。到達点2件の注記は【今期の売上以外の成果目標】のまま）。`validate-goal-output.py` は、節を置いた月報・期報でこの行が【今(月|期)の売上目標】と同じ値かを照合し、行が無いか値が違えば FAIL にする（月報で節そのものが無いときは WARN）。共通部品F に最重要数字の行を足し、`data-contract.md` の層別表の最重要数字の行は共通部品F の行への参照にした。1年目標が初回のときの現在地（R2）は、最重要数字（目標の値）を足さず、売上実績と成果の実績から作る。
- **1ターン3問まで（回の分割）**: 1ターンに4問以上あったターン（R1 ターン1A〜1E、R3 ターン3E・3E-1年、iqt の週報ターン1・月報ターン2・期報ターン2）は、見出しを変えずに本文を「（1回目）」「（2回目）」に分け、回ごとに答えを待つ。問いの番号は回をまたいで通しにし、「ターン1A の問2」などの参照を保つ。数え方の正本は coordinator の CONST_001（番号付きの問いに、そのあとに置く「？」で終わる確認を足して数え、番号付きの問いの前に置く導入の1文は数えない。番号付きの問いが無い回は「？」で終わる行を数える。注記・矢印・箇条書きの行は数えない）。確認の行を足すと4問になる iqt の期報ターン6 も、確認を2回目に移した。R5 ターン5C（合宿データなしの代替チェック）は10項目を1度に尋ねる形だったので、項目は親が下書きに当てて確かめ、当てはまらない項目だけを1回3問まで尋ねる形にした。R1 ターン1C の問5（初回の候補）は R3 ターン3C-2 へ移した。`tests/` に回ごとの問いの数を検査するテストを足した（選択肢の列挙である R2 ターン2C は対象外）。
- **現在地は直近の月商（R2）**: 挑戦宣言の到達点（月間売上）と比べる現在地の売上は、直近の月報の前回ブロックにある前月の売上実績（直近の月商）にそろえた。今年の累計売上実績は R1 ターン1E で確かめた1つの値（`period_sales_cumulative`）を参考に添えるだけで、期報・月報の累計は足し上げない（同じ期の期報と月報は同じ今期の累計を持つため）。「積み上げ」の呼び方は R2・R3・coordinator・data-contract から外した。info-collector の `yearly` の取得範囲に直近の月報1件を足し、構造化サマリーに「1年層の現在地と成果の候補」の節（直近の月商と、1年だけが初回のときの直近の期報・月報の成果目標の本文。どれも出所付き、取れなければ [要ヒアリング]）を置いた（手順は steps の Step 1-7）。R2（入力契約 2.3 の「直近の月商」）と R3（2.4）はこの節から読む。「直近の期報・月報」は期報の直近1件と月報の直近1件（期間の開始日で選び、`archive/` は見ない。提出用と管理用を持つ文書は、個人名を残す管理用の節から読む）と G に定め、goal-reviewer の Step 1 と info-collector はこれに従う。
- **対話の材料**: 前回 YES をくれた相手の名前は interview_data のフィールドを持たない対話の材料として、R1 → R3 ターン3C-2 へ受け渡す（R1 の備考と 6.1、R3 の入力契約 2.4）。出力はしない。
- **添える1文の統一**: 北原さんの「売上目標は追わない」の引用に添える発話を、G・R3 ターン3C-1・iqt の週報ターン3 で「この言葉は、売上（目的）に至る手段として、人との関係と人数・回数を日々管理する、という意味です」の1文にそろえた。成果の問いは、前回 YES をくれた人と応援・紹介をくれている人（可愛がってくれた人）から挙げ、そのあと新規の人を足す順にそろえた。
- **最重要数字の売上の行の記号**: `validate-goal-output.py` は `- 今月の売上目標：600000`・`- [ ] 今月の売上目標：600000` のように行頭に記号のある売上の行も読む（`validate-cross-level.py` の行頭記号の扱いと同じ）。
- **ナレッジDBの状況列**: `kitahara-principles-db.md` の状況列3件を「売上の数字だけを追い、その売上に至る相手・人数が置かれていない」の形に直した（引用の列は変えていない）。
- **据え置き**: 月報の簡潔版は既定にしない。無指定は旧詳細版（【プロジェクト別タスク】必須）のまま。

## 0.9.2 - 2026-11-03

- 月間・3ヶ月・年間の設計を、売上→必要な成果→必要な行動へ統一。行動本文は「何をする＋期日」とし、既存の競合する詳細注記・固定件数・単発売上除外の規則を置換。
- 前回の確定目標を正本に、成果・行動の項目を保って実績・差分・挽回行動を作る。面談・再面談・紹介等の中間成果は、支える直接成果を示して売上を重複計上しない。
- 検証で前期間の項目脱落と、月報の提出用・管理用の数量・単位・期日ずれを検出。長期3層の件数上限を推奨へ変更し、売上検算・紐付け・文字数検査は維持。
- `monthly_action_style: concise` の月報ではプロジェクト別タスクを任意とする。既存形式の比較不能箇所は未照合を明示し、案件の具体値は固定しない。

## 0.9.1 - 2026-11-02

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.9.0 - 2026-10-30

日次ジャーナルの末尾のチェックシートを、利用者が 2026-10-30 に更新した `02_Configs/Templates/Daily.md` の3シートへ差し替えた。旧形式の見出しは保存前の検査で止まるので、patch でなく minor を上げた。

- **チェックシートの正本（`references/principle-checklist.md`）**: 末尾のブロックを `# チェックシート` 1つにまとめ、その下に `# ① 事業フェーズチェックシート（UBM）`（0→1 / 1→10 / 10→100 の各フェーズとテスト）・`# ② 人生資金チェックシート`（①②の金額欄、③の固定費、④の節約の表、⑤、振り返りチェック）・`# ③ チェックシート（UBM）`（◇の設問）を置いた。シートの間の `---` と、③の中の `-------`・「必要に応じて↓」・注記はそのまま残す。出典の「振り返りチェック」の見出しに付いていた電球の絵文字は、出力に絵文字を使わない決まりに合わせて外した。
- **`build-journal-context` 0.7.0**: `checklists`（`block` と、シートごとの `source`）を返す。`source` は `previous_journal`（前回の同じシートを継承）/ `migrated_from_legacy`（前回が旧形式）/ `template`（材料が無い）のどれか。旧形式からは、チェック行の文言（空白を除く）が同じ項目の `[x]` だけを①③へ移し、移した件数を `warnings` に出す。同じ文言が何度か出るときは出てきた順に対応させる。文言が変わった項目は未チェックで始まる。テンプレートのフェンスが欠けていたり壊れていたりすれば exit 2。
- **`validate-journal-output` 0.6.0**: `REQUIRED_OUTLINE` に `# チェックシート` と①②③の見出しを足した（S01）。旧形式の `# フェーズ別 課題チェックシート` / `# 原理原則 チェックシート` が残っていると S02。①は P01（フェーズ・テストの見出しの欠け）・P02（チェック行が無い）、②は M01（見出しの欠け）・M02（チェック行が無い）・M03（④の表が無い）、③は K01（設問の見出しの欠け）・K02（チェック行が無い）で検査する。
- **見本と文書**: `assets/golden-sample.md` を新しい3シートにした。`SKILL.md`・`references/output-format.md`・`references/interview-map.md`・`references/resource-map.yaml`・`README.md` の旧名（フェーズ別課題チェックシート・原理原則チェックシート）を①②③に書き換えた。`journal-composer` 0.2.0 は `checklists.block` を受け取り、そのまま貼る（変えてよいのは対話で変化が分かったチェック状態と②の金額欄・④の表の中身だけ）。
- **tests**: `test_validate_journal_output.py` と `test_build_journal_context.py` を新しい3シートに合わせ、旧形式からの移し方（同じ文言だけ移る・順に対応する・件数が warnings に出る）と S02・P・M・K の各コードを固定した。検査を外す変異16件は、すべてテストが rc=1 で止めた。
- **同じ版に入った別の変更**: `hooks/ubm-write-path-guard.py` の `ALLOWED_PREFIXES` に `.codex/skills/` を足した（利用者の明示の指示 2026-10-21。`.codex/` のうち skills/ だけで、ほかは保護のまま）。2026-10-21 から未リリースのまま作業ツリーにあった。

## 0.8.3 - 2026-10-30

- `validate-consult-session.py` 0.5.0: transcript の turn id の重複を拒否する。provenance (発言の出所) の照合は id の集合で行うため、同じ id の別の turn があると、利用者の発言でない turn が利用者由来として通る余地があった。テストを 1 件足した。
- `run-skill-feedback`: 必須項目を「要望タイトル・要望種別・やってほしいこと」の 3 つに絞った。背景・優先度・重要度・関連 URL は任意で、利用者が示した値だけを保持する (優先度と重要度は未指定なら中)。対象スキル名は同定の確定値から自動で設定し、対象プラグインを確定できないときは「不明」で投入せず、ヒアリングへ戻る。

## 0.8.2 - 2026-10-12

- 版番号だけを上げた。中身は 0.8.1 と同じ。利用者の手元の local marketplace には、0.8.1 の版番号のまま中身の違うもの（PR #85 の途中の作業ツリー）が入っていた。同じ版番号で中身が2通りあると、どちらが入っているかを版で見分けられないので、区別のために上げた。

## 0.8.1 - 2026-10-10

0.8.0 の節に書いていない変更をまとめる（0.7.1 は節を持たない）。4層の目標設定の引数の契約は変えていない。挑戦宣言の検査を強め、script 4本を改名し、0.8.0 で1年層を通し漏れていた箇所を埋めた。

- **挑戦宣言の検査（`validate-challenge-output`、M01）**: 費用ゼロと書いていても、金額付きでかかる費用があれば費用ゼロの根拠に数えない（「講師料が30万円かかる」、動詞の無い「講師料は30万円」、払う人を書かない支払いを含む）。参加者から入る収入、「本来なら」「去年は」の仮の額、「かかるはずだった」も数えない。ラベルの問いの文言と、お金の語を含む問いの形の節は答えに数えない。否定形・条件形・可能形の「回収」と、「回収済みではない」「回収済みになる予定」は回収済みに数えない。「確定」は同じ文にお金の語があるときだけ数える。金額の桁に上限を置いて OverflowError を防ぎ、後読みで二乗の探索を避けた。F02 と R01 で重複を検出する。`challenge-format.md` の表もそろえた。
- **挑戦宣言の対話**: `challenge-advisor` は Read・Grep・Glob だけを使い、選んだ候補の `source_ref` の実ファイルを Read して原文を確かめる。`agent-root-contract.md` は親の plugin_root の下を読む。`commands/ubm-challenge.md` に `## 実行` と `## 引数` を足し、「現状で試す」は空の下書きを見せるだけで vault に書かないこと、軽微・標準・詳細は承認を得てから保存することを書いた。`run-ubm-challenge` は `UBM_VAULT_ROOT` を python3 で確かめる。
- **ほかの入口のコマンド**: 対話の進め方をコマンドに写さず、skill を正本として指すようにした（`ubm-goal-setting`・`ubm-journal`）。`/ubm-consult` は引数が空でも自分で質問せず、そのまま skill を起動する。`/ubm-journal` は、同じ日のジャーナルがあれば作り直しになり番号を保つことを書いた。`/ubm-knowledge-sync` と `/ubm-youtube-ingest` に使い分けと、`--sync` はスキル経由で親の承認を得てから1回きりの実行を呼ぶこと（無人のスケジューラの設定はしない）を書いた。
- **script 4本の改名**: `evaluate-design-rubric.py` → `validate-design-rubric.py`、`publish-staged-files.py` → `guard-staged-publication.py`、`record-knowledge-usage.py` → `build-knowledge-usage-log.py`、`search-knowledge.py` → `extract-knowledge-matches.py`。参照と tests も追従した。
- **script の修正**（名前は改名後のもの）:
  - `validate-design-rubric` 0.2.0: exit を 0 / 1 / 2 に絞り、stderr の印で区別する。
  - `guard-staged-publication`: macOS の大文字・小文字と NFC/NFD を同じ名前とみなす。打ち間違えた root を mkdir しない。置き換え先の permission を保ち、新しいファイルは umask に従う mode にする。test 4本。
  - `build-knowledge-usage-log` 0.2.0: search_id を fingerprint と照合する。O_NOFOLLOW で開き、symlink などは exit 2。
  - `extract-knowledge-matches` 0.2.1: 検索語は NFKC 正規化後 2〜120 文字。型の違う entry 1件で止めない。エラーに `file#entries[id=...].field` の場所を出す。読めない JSON のエラーにファイル名を出す（0.2.1、test 4本）。
  - `validate-consult-session` 0.4.0: ISO 8601 を検査する。id の無い user turn を参照先にしない。真偽は型で判定する。`--gc` の失敗は exit 2。
  - `validate-knowledge-graph` 0.2.0: 辺ストアの形を検査する。重複は最初の1本を残す。明示スタックでたどる。一時ファイルから rename する。
  - `build-journal-context` 0.6.0: 日付見出しの表記ゆれに対応し、時刻の範囲を日付見出しと取り違えない。破損は exit 2。
  - `validate-journal-output` 0.5.1: `daily-habits.json` の欠落・破損は exit 2。字下げしたフェンスも検査する。
  - `detect-knowledge-updates` 0.2.1: registry の破損は traceback ではなく exit 1。`--help` は 0。
  - `run-youtube-sync-oneshot` 0.2.0: 登録簿の形を検査する（RegistryError は exit 1）。取得元のエラーで止めたときは理由を `stopped_reason` に残して exit 0。fixture は lease を取る前に用意する。`--url` は `--mode url` のときだけ受け、そのときは必須。
  - `youtube_provider` 0.2.0: fixture の不備を ProviderError にする。
  - `normalized_source_path`: YAML の行末コメントを衝突と読まない。
  - `validate-goal-output` 0.3.3: 両端の `|` を省いた GFM の表と、BOM（utf-8-sig）を受ける（0.3.2、test 3本）。`#` で始まる表のセルを見出しと取り違えない（0.3.3、test 2本）。
  - `validate-cross-level`: docstring の除外節に「来年」「前年」を足した（説明文だけで、判定は変えていない）。
- **source.type の値を schema の enum にそろえた**: エントリのテンプレートの source.type を検知のラベル（youtube / camp / teaching-material / monthly-feedback / seminar / event / other）にし、enum に無い `material`・`monthly-fb` を消した。新しい `validate-knowledge-entry-source` 0.1.1 が、格納したエントリの source が file と type を持つ単一の object で、type が schema.json の enum に入るかを検査する。外れたら knowledge-extractor は router・sync-log・registry を書かずに止まる。読めないファイルは契約の外れと別の見出しで数え、source が無いエントリは『source が無い』と出す。`--knowledge-dir` は絶対パスだけを受け、空文字と相対パスは exit 2（KNOWLEDGE_DIR の未設定で正式先を検査しないため）。test を18本足した（検知のラベルとテンプレートの値が enum に入ることも固定）。run-ubm-knowledge-sync の SKILL.md の script_refs に足した。
- **knowledge-extractor の手順**: 入力の mode を STATUS より優先する（`--all` の full は STATUS から導けない）。重複のとき source を配列にせず、件数をサマリーに書く。Rule A・E の例を実在するファイル名と growth_rules の命名にした。Layer 7 のコマンドから `!` を外した。呼び出し元に `run-ubm-youtube-ingest` の R3-extract-graph を書き足した。格納の確定の終了コード 2（引数の誤り）は直さずに親へ返す。
- **info-collector**: 1年層の到達点を挑戦宣言の `●目標` からも取り、`null` は1年目標も挑戦宣言も無いときだけにした。日付を読めないファイルを更新日時で並べ直さない。
- **knowledge-relation-extractor**: `reproducible` を `false` にした。走査サマリの形（`knowledge_used_ids`・`search_requests` を含む。例はプレースホルダ）を出力の契約に書いた。router の categories.files が列挙するファイルだけを読む。`## Context Boundary (AG-002)` と `## Handoff` を足した。
- **実行の権限と終了コードの記録**: 6つの SKILL.md の allowed-tools を `Bash(python3 *)` にした。rc は Bash ツールの終了コードをそのまま記録し、リダイレクト・`; rc=$?`・echo・パイプを付けない（`validation-gates.md`・workflow-manifest・SKILL.md・`output-formats.md`）。`/usr/bin/python3` を `python3` にした。
- **1年層の漏れ**: 1年層の初回は Step 2 を飛ばさない規則を、0.8.0 で入れ漏れていた `phase3-coordinator` の遷移表、R2 の分岐表、R3 の root_cause / bottleneck の契約、`data-contract.md` のエラー処理表に入れた。`phase3-coordinator` に `## Context Boundary (AG-002)` と `## Handoff` を足し（前提が欠けたら止まる）、代表ターンの期間語を `{今週/今月/今期/今年}` にした。`info-collector` は yearly の継承文脈も現在の期報から取る。`assets/execution-prompts.md` は対象ファイルを vault_root の `05_Project/UBM/目標設定/` から Glob で探す（`archive/` は除く）。
- **月報と期報の書式**: `output-formats.md` の月報に【今月の最重要数字】（管理用）を足し、月報と期報に「1年目標がある期の到達点の注記」の書き方を足した。`output-formatter` の手順5に、注記行は `（` で始めることを書いた。
- **保存の経路**: normalizer と composer は一時下書きを親へ返す。journal は old_sha256 を対話の前に一度だけ取り、正式な保存は guard の execute だけで行う。consult の一時ディレクトリは `shutil.rmtree` で消す（rm は使わない）。knowledge-sync の file_hash は detect の出力の MD5 をそのまま使う。`goal-seek-anchor-contract` は `{resolved_progress_path}` を使う。RUNBOOK に `stopped_reason` の `provider_error`（要人間確認）と、`validate-knowledge-graph.py` に読めない入力を渡したときの扱いを足した。
- **宣言**: `plugin-composition.yaml` に `evaluate-design-rubric.py`（いまの `validate-design-rubric.py`）への calls 辺を skill 6本ぶん足し、`skill-governance-config` の外部依存に `required_entry_points: [run-governance-config]` を足した。`package-contract.json` の depends_on に `skill-governance-config` を足し、skill ごとの依存を `skill_dependencies` に書いた。`run-ubm-challenge` と `run-ubm-knowledge-sync` に resource-map を新設し、youtube-ingest のものと合わせて設計書06 第13条の形（`resources:` の下に file・topic・read_when）にした。youtube-ingest には `normalized-source-schema.md` を足した。
- **共通部品の追従**: `scripts/extract-plugin-root.py` と `skills/run-skill-feedback/scripts/validate-inline-goal-seek-anchor.py` を正本に合わせた。`artifact-delivery.json` の guard runtime 固定値（`runner_sha256`）を、いまの guard runtime に合わせた。

## 0.8.0 - 2026-10-10

目標設定を三層（期報・月報・週報）から4層（1年 → 3ヶ月 → 1ヶ月 → 1週間）へ広げ、1年層（`yearly`）を入口・手順・エージェントに通した。検査スクリプトは先に `yearly` を受ける形になっていたので、今回は**入口と手順の側をその契約に合わせた**（引数の契約は変えていない。独立レビューで見つかった検査の誤りだけを直し、`validate-goal-output.py` を 0.3.1、`validate-cross-level.py` を 0.2.0 にした。節の末尾の「独立レビュー（j 回目）の指摘の修正」を参照）。

- **入口の引数**: `commands/ubm-goal-setting.md` の `argument-hint` を `[yearly|weekly|monthly|quarterly]` にし、`## 実行` と `## 引数` に `yearly`（1年目標）を足した。既存の `weekly` / `monthly` / `quarterly` の意味は変えていない。`bimonthly` は `quarterly` の後方互換の別名のまま。4層の降ろし方と検証の引数は `run-ubm-goal-setting` の SKILL.md を正本とする、と書き添えた。
- **SKILL.md に `## 対象種別（4層）`**: 層・`--type` の値・期間語・サマリー見出し・ファイル名の対応を1つの表に置いた。1年層のファイル名は `UBM - 4-年報（１年） - {期間}.md`、サマリー見出しは `## 【1年の目標】{期間}`、接頭辞の許容は `UBM - [1-4]-`。**1年層の期間だけ暦の1年で切る**（下位3層は月の最終月曜日起点。実物のファイルは 2026-10-01〜2027-09-30）。**1年層の正本は挑戦宣言**（`05_Project/UBM/挑戦宣言/`）で、月報・期報のロールアップで作らず到達点から組み立てる（下位層が1年層から割る側）。運用規則「常に2027年10月まで反映させる」を明記した。
- **検査の引数契約**: `validate-goal-output.py`（script version 0.3.0）は `--type weekly|monthly|quarterly|yearly` を受け、`yearly` では期間語を「今年 / 前年」に置き換えた期報と同じ骨格を検査する（`【今年の最重要数字】` は期報と違い必須）。`validate-goal-linkage.py` は種別の引数を持たない。`validate-cross-level.py` は `LEVELS = ("yearly", "quarterly", "monthly", "weekly")` の4層で `--yearly PATH` を受ける。**1年層のアンカー（`月間売上到達点` / `継続コンサル人数`。`requires_level="yearly"`）は `--yearly` を渡したときだけ照合し、渡さない呼び出しでは `[未照合]` として件数つきで列挙されたまま rc=0 になりうる。** 1年目標が存在する期では `--yearly` を必ず渡し、省いた場合は `[未照合]` の件数をそのまま報告に載せる契約を SKILL.md・`output-formatter`・`goal-reviewer` に書いた。SKILL.md の Phase5 の検証コマンドは `--type yearly` を含む種別別の形にし、パスは `$PLUGIN_ROOT/skills/run-ubm-goal-setting/scripts/` で書いた。
- **対話の手順**: `assets/execution-prompts.md` の Phase 0 の選択肢に「1年目標（4層の最上位・正本は挑戦宣言）」を足し、既存の「既存目標の見直し・改善」を最後の項目へ繰り下げた（`goal-reviewer` の起動条件の参照も番号なしの表現に直した）。Phase 4 の並列 Read に1年時の対象（挑戦宣言・既存の1年目標）を足し、1年層の対話では【今年の最重要数字】に到達点を置いて下位へ割る、直す向きは上から下、と書き添えた。
- **責務プロンプト R1-R5**: R1 は新項目確認を3分岐から4分岐にし、1年用の**ターン1E**（今年の累計売上実績・事業パートナー数・グリッドパートナー数・前回アカデミー＋挑戦宣言の到達点の変更確認）を足した。R2 は論点思考の対象期間を「今週 / 今月 / 今期 / 今年」に広げた。R3 は目標文脈確認を4分岐にし、**ターン3E-1年**と出力契約2件（`yearly_monthly_sales_goal` / `yearly_continuous_consult_count`）を足した。R4 はプロジェクト別タスクを1年でも出力しない方針を明記した。R5 に「層の整合チェック（4層・1年目標が存在する期だけ適用）」を足した（到達点からの割り算・アンカーの同値・直す向き・1年でタスクを置いていないか）。
- **エージェント3本**（いずれも version 0.2.0）: `output-formatter` にファイル命名表の `yearly` 行・「`yearly`（1年・4層の最上位）の扱い」・`goal_type` の列挙・品質チェックリストの「1年（`yearly`）の不変条件」（以降の項目番号を繰り下げ）・`peer_paths` の yearly・Step 1 の並列 Read を足した。`info-collector` に取得スコープ表の `yearly` 行・**種別を問わず1年層の到達点を収集する**規則・出力テンプレートの「1年層の到達点」節・`peer_paths` の yearly を足した。`goal-reviewer` に4層の種別判定（サマリー見出しとファイル名の接頭辞）・1年の確認観点・下位層が到達点から割られているかの確認・「検証引数」の節を足した。
- **種別ごとの方針に1年を追加**: プロジェクト別タスクは 週報=任意（既定省略）／月報=必須／期報=禁止／**1年=禁止**（方向を決める層なのでタスクを置かない）。やらないことの独立セクションは月報・期報に加えて**1年も必須**（`## 【今年やらないこと（明確に排除するもの）】`）。
- **Daily.md の扱い**: Phase6 の Daily.md 更新は、1年層の埋め込み行が無い場合に見出しを新設せず「更新対象なし」として記録する（Daily.md の見出しをこのスキルの都合で増やさない）。
- **本文での全角ファイル名の引用**: `（１ヶ月）`・`（３ヶ月）` に `（１年）` を加えて、本文でこれらを含むファイル名を引用しないことを SKILL.md と `output-formatter` に書いた（引用しても rc=1 にはならない。検査はこれらを含む行を丸ごと外すので、同じ行に書いたほかの全角数字も検査されずに通る。それを避けるため）。
- **対話の進行役（`agents/phase3-coordinator.md`）**: ここだけ4層化から漏れており、`1年` も `yearly` も1件も無い状態だった（分母300行で0件）。成功基準と自己採点のターン目安に `1年15-18ターン`、用語集に `4層` と `到達点アンカー2件`、`goal_type` の列挙を4層へ、`target_period` に「1年だけ暦の1年で切る」、やらないことの出力先に `1年＝【今年やらないこと（明確に排除するもの）】`、Step 3 の引き渡しに到達点アンカー2件、Step 4 の完了条件と Step4→Step5 の遷移に `projects`（期報と1年=対象外）と `habit_check`（`weekly` のみ）を足した。`bimonthly` の1件は後方互換の別名であることが同一行で読めるため残置した。
- **ギャップ分析（`prompts/R2-step2-gap-analysis.md`）**: 同じく漏れており、期間語の `今年` 1件以外は1年層の分岐を持っていなかった（分母163行）。差分の対象期間を4分岐（1年=前年／期報=前期／月報=前月／週報=前週）にし、**1年層の初回は前年の1年目標が存在しないため、本 Step をスキップせず比較対象を①直近の期報・月報の積み上げ②挑戦宣言の到達点アンカー2件へ差し替えて実施する**規則と、`ターン2E-1年` / `ターン2F-1年初回` を足した。1年層のギャップは到達点アンカー2件に対する差で見る（人数の差を主、金額の差を結果指標として扱う＝売上を追わない原則）。入力契約に `yearly_monthly_sales_goal` / `yearly_continuous_consult_count` / `period_sales_cumulative` を追加。
- **`data-contract.md` のバリデーション節を4層へ**: §1.0 と到達点アンカーの節は4層化されていたのに、**バリデーションと Step 遷移条件の節が三層のまま残っていた**。(1) Step2→Step3 の「初回は Step 2 スキップ可」に例外を足した（`yearly` で前年の1年目標が無い初回はスキップしない。1年層は新設層なので初回が必ず「前年なし」になり、スキップを許すと到達点との差を一度も見ないまま目標を立てることになる）。(2) `prev_sales_diff`（#7）のバリデーションが `+`/`-` 必須だけを書いており、#7 本体の「初回は `null`」と食い違っていたので **`null` を許す**ことを明記した（理由文を入れるフィールドではない旨も併記）。(3) 必須フィールドと Step4→Step5 の `projects` の種別依存に `1年=非対象`、`habit_check` に「1年・月報・期報は `null` のまま遷移」を足した。
- **SKILL.md の所要時間目安に1年**: 下位3層だけに分が与えられ1年が空いていたので `1年 20〜25分` を入れた。**この値は実測ではなく**、`phase3-coordinator` の 1年15-18ターン（期報12-15ターンの上）に対応させた導出値である旨と、実測が取れたら coordinator のターン数と同時に直すことを本文に書いた。
- **独立レビュー（j 回目）の指摘の修正**:
  - **選択肢の番号**: SKILL.md の Phase0-init の行と `assets/execution-prompts.md` の目標レビューフロー（見出しと起動条件）が、見直しモードを「オプション4」と書いたままだった。4=1年目標（`yearly`）、5=既存目標の見直し（`goal-reviewer`）に直した。
  - **command の「引数なし」**: 選択肢5つと、5が新しい目標を作らない見直しモードで引数では選べないことを書いた。
  - **SKILL.md の description**: 「1年目標・期報・月報・週報の」が発動条件4つと数えられていた（FM-003）。「1年目標から週報までの4層の」にまとめ、発動条件を2つにした。
  - **SKILL.md の照合一覧の名前**: 「三層横断照合」を、`data-contract.md` の実際の見出しどおり「四層横断照合」に直した。
  - **全角ファイル名の引用の理由**: SKILL.md と本節の「検査が rc=1 を返すため」は誤りだった（検査はその行を丸ごと外す）。同じ行のほかの全角数字も素通りする、という本当の理由に直した。
  - **`validate-cross-level.py` 0.2.0**: 月の数字の直前を見ていなかったため、1月の照合で「11月700,000」から値を拾っていた。直前が数字なら当てないようにした。
  - **`validate-cross-level.py` 0.2.0**: UTF-8 で読めないファイルを渡すと traceback で止まっていた。rc=2（入力不正）にした。ヘッダと docstring を4層・10アンカー・`--yearly` に直した。
  - **`validate-goal-output.py` 0.3.1**: 表の区切り行をハイフン3個以上でしか認めず、`|--|` の表では見出し行と区切り行を項目に数えていた（2項目の「やらないこと」が4項目で通る）。GFM どおり1個以上にした。
  - **`data-contract.md` 2.7.1**: §2.1 の表と §3.1 に、1年層の到達点フィールド2つ（`yearly_monthly_sales_goal`・`yearly_continuous_consult_count`）を足した。
  - **`data-contract.md` 2.7.1**: 4層ロールアップ契約が `>` を注記の書き出しに数えていた。`validate-cross-level.py` だけが注記と読み、`validate-goal-output.py` は成果・行動の件数に数える、と直した。下位層の成果の行で到達点のラベルを使い回さない規則も足した。
  - **`phase3-coordinator` の参照元一覧**: 2節を名前で指している `run-ubm-consult` の SKILL.md と、goal-setting の prompts R1〜R3 が抜けていたので足した。
  - **test**: `validate-goal-output.py` に、1年目標が rc=0 で通る形・最重要数字が無い形・プロジェクト別タスクを置いた形・`|--|` の表の test を足した。`validate-cross-level.py` に、`--yearly` の一致・不一致・注記なし・未指定、1月の照合、UTF-8 で読めない入力の test を足した。
  - agents 4本の本文を300行以内にし、長い節を plugin の references/ へ移した（BD-003）。

## 0.7.0 - 2026-10-09

「挑戦宣言と企画」をユーザーへのヒアリングで組み立てる `/ubm-challenge` を足した。AI は欄の値（数字・日付・人・会場）を決めず、切り口・型・北原さんの考え方からの方向だけを示す。

- **新スキル `run-ubm-challenge`**: 聞き手（親コンテキスト）が欄ごとに問いを1つ出す。ユーザーが答えるたびに助言役（`challenge-advisor`）が答えに紐づく北原ナレッジを探し、深掘りの問い（2回まで）か方向の助言を1つ返す。方向の助言は、深掘りを2回しても足りないときに出す（答えが「わからない」・質問返し・「AI が決めて」のときは深掘りより先に出す）。足りたら要約を確かめ、了承で確定する。回数とレンズの件数は助言役の `field` キー（10種）ごとに数える。深さは現状で試す（accept-as-is。下書きのみ）／軽微（light。助言役と北原レンズなし。聞き手が合格条件で判定して深掘りする）／標準（standard）／詳細（detailed）から選ぶ。保存先は `$UBM_VAULT_ROOT/05_Project/UBM/挑戦宣言/`、提出用テキストは同じファイルの `【挑戦宣言と企画】` 以降。
- **決まらない欄の扱い**: 健康・信頼・家族・社内拠点・行うこと・定期報告は保留して先へ進み、組み立ての前に聞き直す。目的・目標・挑戦・お金は保留せず、判断軸を2つ示して1回だけ聞き直し、決まらなければ下書きを保存せずに引き継ぎファイル（handoff）の `open_issues` に残す（保留した欄も、聞き直して決まらなければ同じ）。
- **正本の分担**: 出力（骨格・各欄の合格条件・違反コード）は `references/challenge-format.md`、対話（原則・返し方・欄ごとの問い・戻りゲート・ナレッジ未収録）は `references/question-map.md`、手順は `SKILL.md` の C1-C5。回答パターンは `agents/phase3-coordinator.md` の「品質基準」「ナレッジ活用原則」に従い、question-map は差分だけを持つ。
- **新しい助言役 `challenge-advisor`**（`Read`・`Grep`・`Glob`。書き込まない）: 入力は `field` / `answers`（古い順・生のまま）/ `confirmed` / `depth`（その欄で深掘りした回数。方向は数えない）/ `lens_limit` / `plugin_root`、出力は `missing` / `lens` / `next`（deepen・direction・confirm）/ `gate`（`null` か戻り先）。
- **`validate-challenge-output.py` 0.1.0**: 骨格・日付（フロントマターとの一致）・規模・目標の数値（全角数字も可）・5理由・お金・行うこと5項目・精神論の語・定期報告の頻度・プレースホルダ・ファイル名を検査する。お金は見込み・予定・未確定の額と「回収できれば」「確定次第」などの条件形を回収済みに数えず、「確定」は完了形（確定済み・確定した・確定している等）だけを回収済みと読む。「無料ではない」「無料でない」「かからないわけではなく」のような否定は費用ゼロと読まず、自分で払う費用（自分で払う・私が負担・自腹・自分持ち等）は M01 にする。否定として外すのは「払わず」「自己負担はゼロ」のように直後に付く形だけで（「払わないといけない」のような義務は外さない）、立替えは同じ文の後ろで回収済みなら数えない。精神論の語は「意識する」「努力する」のような終止形も拾う。この検査は語彙に頼る補助で、言い換えの取りこぼしは対話の確認（question-map 4-1・C7）が受け持つ。定期報告は「12月15日に1回」のような日付や「面談の結果を報告」を頻度と読まない。受け入れテスト `tests/test_validate_challenge_output.py` と、question-map・助言役・SKILL・format の契約を突き合わせる `tests/test_challenge_contract.py` を足した。
- **登録**: 新コマンド `/ubm-challenge`。`plugin-composition.yaml`（助言役が phase3-coordinator を読む辺を含む）・`README.md`・`RUNBOOK.md`・`artifact-delivery.json`・`references/package-contract.json`（Codex 側の `codex_alternatives` を含む）・判定基準の一覧（criteria roster）に登録した。あわせて `.claude-plugin/plugin.json` の説明（Codex 側とローカルのカタログにも同期）・`plugin-composition.yaml` の説明と入出力（助言役が challenge-format を読む辺を含む）・`EVALS.json` の `llm_eval`（`run-ubm-journal` も）・`README.md` の冒頭の関係と用途表に挑戦宣言を足し、Codex 側の表示名と既定の依頼文を `.codex-plugin-overrides.json` で日本語にした。
- **ゴールシーク検証**: `run-ubm-challenge` に `### ゴールシーク検証` を足した。初回に `original_goal` の SHA-256 を固定し、C6 の初回提示を `iteration: 1` として記録し、C7 の再検証の後に anchor の検査が終了コード 0 を返すことを完了の条件にする。1回目で了承されても中間ファイルが空にならず、検査が閉じる。
- **knowledge-sync の検知範囲**: `detect-knowledge-updates.py` 0.2.0 が `05_Project/UBM/` の下の `目標設定/` と `挑戦宣言/` を検知の段階で除く（除外の正本はスクリプトの `EXCLUDED_SUBDIRS`。SKILL.md・`references/knowledge-sources.md`・command・`knowledge-extractor` はそれを指す）。これまでは `挑戦宣言/` が除かれず、ユーザー自身の挑戦宣言が北原ナレッジの抽出候補（`NEW|event|…`）として検知されていた。テスト `test_user_records_are_excluded_at_detection` で固定した。
- **見出しの参照切れ**: 下の日本語化で `## Key Rules` を `## 守ること` に改めたことに合わせて、旧い見出し名で指していた参照（consult の R1-R4、youtube-ingest の R1・R2・R4、references 2つ）を直した。あわせて、goal-setting の prompts R1-R4 が対話の共通制約の正本を Layer 4 とだけ書いていた誤り（CONST とプロセス制約は Layer 2、回答パターンは Layer 4 の「品質基準（回答パターン別対応ルール）」）、goal-setting の assets が存在しない見出しを指していた2か所を直した。``SKILL.md `## X` `` の形の参照が実在する見出しを指すかを `tests/test_heading_references.py` で検査する。`agents/phase3-coordinator.md` には、2節が他のスキルから名前で参照されることと、見出しを変えるときに直す場所を書き添えた。
- **同じ事実の書き分けと、参照・入力の抜け**: 同じ事実が何か所にも書かれて食い違っていたものを1か所に寄せ、ほかはそこを指す形にした（数や中身は書き写さない）。
  - goal-setting: 3つの検査スクリプト（`validate-goal-output.py`・`validate-goal-linkage.py`・`validate-cross-level.py`）の回す条件・引数・rc の意味を、`output-formatter` の Step 3 の「決定論ゲート」の表1つにまとめた。`validate-goal-output.py` の rc の意味は、これまでどこにも書かれていなかった。SKILL.md の IN1〜IN3 は引数と rc の意味を書き写さずに表を指し、照合する期アンカーの一覧は `references/data-contract.md` §3.1.3 を指す形にした。Phase5-validate と「つまずきやすい点」は IN1〜IN3 を指す形にし、IN1〜IN3 に無いこと（期報から直す向き・`--peer` の範囲・月報は各1回）だけを残した。`assets/execution-prompts.md` の並列実行の表と図には Step 3.8（相談からの引き継ぎ）が抜けていたので足し、件数は書かずに `info-collector` の Layer 6「実行原則」を指す形にした。`phase3-coordinator` と `knowledge-relation-extractor` で二重だった自己採点（`### 自己評価`・`### 5.5 自己採点`）は `## 自己採点` にまとめ、goal-setting の R5 が旧い「自己評価」を指していた参照も「自己採点」と Layer 4「最大改善回数」に直した。
  - consult: prompts R1-R3 の `output_schema` が存在しない節を指していたので、「分岐別の `outcome`」と「`consult_completed` のスキーマ」の節に直した。グラフを引けないときの扱いは R3 の 4.2 だけに置いた（書き写しの1つは、正本の状態の1つが抜けていた）。R1 の出力契約に、記録の形式と検査スクリプトが目標設定への誘導で必須にしている `referral_confirmed` を足した。`consult_type` は記録せず、R2 への引き継ぎにだけ使うと直した。SKILL.md の出力契約に残っていた相談種別も外し、`references/session-record-format.md` の説明を「セッション記録の形式と置き場の契約」に直した（索引の `references/resource-map.yaml` と R4 の参照表も同じ。OUT1 の4要素は対話の文字起こしから検出するもので、記録の形式ではない）。R1〜R3 の「受け渡し:」は入出力契約の表の古い写しで、R3・R4 が必須にする `relevant_context` と名前がずれ、R4 が必須にする入力も抜けていたので、表を指す形にした。提示するフレームの件数は R3 の「提示形式」1か所に置き（`reflect-only` は1件以上）、R3 のほかの箇所と `consult-frames.md` はそこを指す。
  - youtube-ingest: `youtube-transcript-normalizer` と `knowledge-extractor` に `plugin_root` が渡っていなかった（どちらも、無ければ書き込む前に止まる）。SKILL.md の起動箇所、R2・R3 の出力指示（ループ本体を回すサブエージェントが読む）、normalizer の入力に足した。ゴールシークの配線は goal-setting の「ゴールシーク配線」を名前で指し、ファイル名などの固有の差分と、`fork: subagent` での違い（ループ本体はサブエージェントが回し、ユーザーの返答は親が受ける）だけを書いた。
  - パス: prompts から `../../` で指していたスクリプトとナレッジ（consult の R3、youtube-ingest の R3）は、prompts/ の位置からは解けないので `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/…` にした。goal-setting の `assets/execution-prompts.md` が存在しない「並列実行ポリシー」を指していた2か所も、実在する節に直した。youtube-ingest の IN1 のコマンドが作業ディレクトリから解いていたスクリプトと登録簿も同じ形にし、`knowledge-relation-extractor` がリポジトリからのパスで指していた `knowledge-extractor` の契約は、同じ表のほかの行と同じくプラグインのルートからのパスにした。
- **日本語化**: 利用者の依頼で、プラグインの地の文を日本語にした。意味は変えていない。`run-skill-feedback` は harness-creator の複製なので対象外。
  - **照合される見出しと定型ブロック**: harness に足した日本語の正規形（2つ目の正規形。英語の正規形は変えていない）へ移した。6スキルは `## 選ぶ前の実成果物の作成`・`## 選んだ深さでの改善の実行`・`## 実行時のルートの決め方`・`## 目的と出力契約`・`## つまずきやすい点`、9エージェントは `## プロンプトの型`・`## 自己採点`。外部変更ガードのブロックは `<!-- external-mutation-guard-cli-ja:v1 -->` を `build-artifact-delivery.py --migrate-external-guard` で入れ直した（コマンド行は英語版と同じ）。採点は rubric 1.4.0 で、日本語の見出しを別名として認める（harness-creator の CHANGELOG を参照）。照合されない見出し（`## Key Rules` → `## 守ること` など）も同じ訳語表で訳した。6つの SKILL.md の冒頭の節は、H1 → 導入文 → `## 目的と出力契約` → `## 実行時のルートの決め方` → `## 選ぶ前の実成果物の作成` → `## 選んだ深さでの改善の実行` → `## 全体の流れ` の並びにそろえた（行の中身は変えていない）。
  - **地の文の英語の技術用語**: stdout・drift・lease・fallback などを、訳語表に沿って日本語にした。youtube-ingest の登録簿の `cursor` は「最終実行の記録（`cursor`）」と訳す（増分取得の再開位置ではないため。正本は SKILL.md の「つまずきやすい点」と `references/registry-ledger-schema.md`）。command・RUNBOOK・README で一度「続きの位置」と誤訳していたのを、内容の review で見つけて直した。対象は SKILL.md・prompts・references・assets・agents・RUNBOOK・README・command。RUNBOOK の節名を変えたので、それを指すスクリプトの WARN の文と共通の参照も直した。
  - **英語のまま残したもの**: lint やテストが照合する語（`(対話なし: 自動実行 agent)`・Layer N・`<!-- responsibility: Rn -->`・`dependency graph knowledge`・Anchor Step・メタ表の行名・入出力表のフィールド名）、JSON のキー・CLI の引数・コード上の名前、履歴（version-history と、この CHANGELOG の旧版）。`run-ubm-consult` の `lane` は、SKILL.md・prompts・references・検査スクリプトの説明で「締め方」にそろえた（テストの関数名は残した）。
  - **そろえたもの**: 6つの SKILL.md の訳語（最小の実成果物・外部変更のプレビュー・全体の流れ・内側ループ（IN1）など）と関連資料のラベル、prompts のメタ表の見出し（`| 項目 | 値 |`）。4つの `workflow-manifest.json` の説明文も日本語にした（照合される英語の句は括弧で残した）。訳語の揺れ（検証スクリプト・検査器 → 検査スクリプト、読取専用 → 読み取り専用）を、過去の記録（version-history と、この CHANGELOG の旧版）を除いてそろえた。`.claude-plugin/plugin.json` の説明も日本語にし、Codex 側とローカルのカタログにも同期した。`journal-composer` の地の文の PASS／FAIL を「合格（PASS）」「不合格（FAIL）」にそろえ、`youtube-transcript-normalizer` と `knowledge-relation-extractor` の説明文を日本語にした。
- **elegant-review の継続 run での改善（24件と、ナレッジの品質）**: 30思考法のレビューで出た24件の提案をすべて実装し、その後ナレッジの品質を作り直した。対応表は `eval-log/ubm-goal-setting/_plugin/elegant-review/20261010-context-resolution/proposal-resolution.json`、報告は同じ場所の `REPORT.md`。
  - **配布**: 個人利用のプラグインなので、公開の Claude カタログ（`.claude-plugin/marketplace.json`）と公開 bundle から外し、ローカル clone 用のカタログ（`clone_local_plugins`）だけに載せた。
  - **入口と書き込みの守り**: 6スキルをモデルから呼べるようにし、そのかわりに危険な操作は外部変更ガードの受領書と正規の workflow を必須にした（`lint-skill-dep-step7.py` が command → Skill の配線も検査する）。RUNBOOK・README・`commands/ubm-consult.md` に残っていた「`disable-model-invocation: true` なのでコマンドが唯一の入口」という古い説明も、今の設定に合わせて直した。
  - **9エージェントの形**: 助言役（advisor）と書き込み役（writer）の2つの型で7層にそろえ、本文の手順は残した。CI に9エージェントのプロンプト検査を足した。
  - **契約の単一化**: goal の検証ゲートを `skills/run-ubm-goal-setting/references/validation-gates.md` に、ゴールシークの anchor を `references/goal-seek-anchor-contract.md` に、エージェントのルートの解き方を `references/agent-root-contract.md` に移し、ほかはそこを指す形にした。journal の設問と習慣、consult の締め方、challenge の書き込み許可、knowledge の除外も同じく1か所に寄せた。
  - **consult**: 挑戦宣言への誘導（`redirected_challenge`）を outcome・handoff・schema・prompts・検査スクリプトへ同時に足した。どの分岐でも保存は既定で行わず、記録を望んだときだけ説明して同意を取る。安全の分岐では論点の確認を待たずに支援先を案内する。
  - **挑戦宣言と目標設定のつながり**: goal の情報収集（`info-collector`）が、最新の挑戦宣言を読み取り専用で参照する。ユーザーの記録はナレッジに混ぜない。
  - **YouTube 取り込み**: エージェントの必須入力（`source_out`・`dest_root`・`knowledge_dir`・`target_files`・`mode`・`plugin_root`）を明示し、dry run では書き込み役を起動しない。保存先を動画 ID ごとに分け、他所への symlink の上書きを拒む。
  - **ナレッジ982件**: 全件の背景を、原文に基づく「どんな状況で・なぜ・どんな制約で」に整理した（業種・人数・金額などの事実は作らない）。27件のタグを、カードの中の具体的な悩みの語で補い、核心919件と目的193件を、原意と条件を保ったまま文型にそろえた。短い配列は1行にし、全129ファイルで JSON の値を変えずに最大492行に収めた。UBM 限定の L1 rubric を登録して6つの入口に注入し、KL-002（背景の確認）だけを特化した。
  - **見出しの参照検査**: `tests/test_heading_references.py` が、実在する文書全体・すべての見出しレベル・コメント・ページ内アンカーを検査するようにした。

## 0.6.4 - 2026-10-05

PR #83 の content-review で残った low (相談 5 件、目標設定 13 件) を直した (harness-9pg)。判定の rc 体系と書込みの許可範囲 (hook) は変えていない。

- **相談の 3 ステップ翻訳**: reflect-only や reflection lane の相談では、3 つ目で行動を迫らず再開条件を問う。`SKILL.md` の Key Rules と `references/consult-frames.md` をそろえた。
- **record の検証**: `prompts/R4-cocreate-converge.md` に、検証は保存同意に依らず行う (同意が無いときは `--ephemeral` で検証してから破棄する) と明記した。
- **受け入れテスト**: 再開条件が欠けた reflection の締めの負例を足した。`validate-consult-session.py` の説明は「どちらかの lane の締めがあること」に改めた (record の `closure.type` と締めの lane の一致は検査しないと明記)。
- **composition**: consult → phase3-coordinator の reads edge を足した。
- **層またぎ検査 (IN3) の書き方**: 「期報と月報が揃っている場合 (週報があれば三層)」にそろえ、出力契約に cross-level の rc と引数を足した。適用しないときは `not_applicable` と記録する。
- **`workflow-manifest.json` の検証段**: `&&` でつないでいた 3 本の検査を `commands` 配列に分け、検査器ごとに rc を記録する。
- **書込みの範囲**: Gotchas で、hook の許可範囲 (正本) と本 skill が実際に書く範囲を書き分けた。`（提出）` 付きファイルの archive への移動を境界と external mutation preview の範囲に書いた。
- **scripts**: `validate-goal-output.py` を 0.2.4 に上げ、`validate-goal-linkage.py` に `# /// script` ヘッダを足した。Phase 名の対応表記、テストパス、コメントの古い引数名を直した。
- **install 先での兄弟 plugin の解決**: 外部変更の確認手順を持つ 5 skill (`run-ubm-goal-setting`・`run-ubm-journal`・`run-ubm-knowledge-sync`・`run-ubm-youtube-ingest`・`run-skill-feedback`) で、guard を持つ `skill-governance-adapters` の場所を `<plugin root>/..` から推測せず、新たに同梱した `scripts/extract-plugin-root.py` で解決する。install 先 (`<cache>/<marketplace>/<plugin>/<version>/`) では `..` が隣の plugin に届かないため。見つからないときは外部への変更をせずに止まる。

## 0.6.3 - 2026-10-05

external-mutation guard の runtime が更新されたことに伴う投影の追従版である (PR #80)。本 plugin 固有の機能変更はない。

- `artifact-delivery.json` の guard runtime 固定値 (`runner_sha256`) を更新した。runtime の遮断対象から `gh pr` が外れたため

## 0.6.2 - 2026-10-04

相談 (`/ubm-consult`) の締め方を、ユーザーが選ぶ 2 つの lane に揃えた。あわせて目標設定の層またぎ検査の適用条件を、実際にズレが入りやすい時点に合わせた。

- **相談の収束 lane**: 締めは「行動化 (action: 現状→ゴール→ギャップ→次の一歩)」と「整理・内省 (reflection: 見えてきたこと→まだ決めないこと→再開条件)」のどちらかをユーザーが選ぶ。`SKILL.md` の OUT1・Purpose・R4 表、`prompts/R4-cocreate-converge.md`、`references/consult-frames.md` (GF-01 は action lane の収束枠)、`references/resource-map.yaml`、`workflow-manifest.json`、`README.md` をこの 2 lane の書き方に揃えた。
- **`validate-consult-session.py` 0.3.1**: OUT1 の 4 要素目 `next_step` を「選んだ lane の締め」として判定する。action lane は「次の一歩」と現状/ゴール/ギャップ、reflection lane は「再開条件」と見えてきたこと/まだ決めないことで満たす。受け入れテスト `tests/test_ubm_consult_contract.py` に reflection lane の正例と、片方の語だけでは満たさない負例を足した。
- **R3 の参照パス**: router / schema の置き場を `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` で書き、Codex でも解決できるようにした。
- **vault 書込の許可範囲の説明**: `RUNBOOK.md` と `plugin-composition.yaml` が、guard の正本 (`hooks/ubm-write-path-guard.py` の `ALLOWED_PREFIXES` / `ALLOWED_EXACT`) を名指しし、各 skill が実際に書く範囲はそれより狭いことを書く形にした。guard 自体は変えていない。
- **層またぎ検査 (`validate-cross-level.py`) の適用条件**: 「期報・月報・週報の 3 本が揃ったとき」から「期報と月報が揃ったとき (週報があれば `--weekly` も渡す)」へ改めた。週報がまだ無い月報作成直後が、期報と月報のズレが一番入りやすい時点のため。`SKILL.md` の IN3、Phase5 表、`references/output-formats.md`、`agents/output-formatter.md` の完了条件を揃えた。
- **`run-ubm-goal-setting/workflow-manifest.json`**: 見直しの項目数を 13 項目に、品質チェックは件数を書かず output-formatter のチェックリストを正とする書き方に改めた。月報の提出用セクション (phase4b-submission) を独立した step として足し、validate step は 3 本の検査の rc と引数を記録する形にした (rc=3 は検査ゼロ件なので失敗として扱う)。

## 0.6.1 - 2026-10-04

スクリプト名をリポジトリの命名規約（`lint-script-naming` が許す動詞は build / diff / extract / format / guard / lint / render / validate）に合わせた。判定・rc 体系・引数・出力は変えていない。

- `scripts/verify-goal-linkage.py` → `scripts/validate-goal-linkage.py`
- `scripts/verify-cross-level.py` → `scripts/validate-cross-level.py`
- 受け入れテストも `tests/test_validate_goal_linkage.py` / `tests/test_validate_cross_level.py` へ改名した。
- `SKILL.md`・`agents/output-formatter.md`・`agents/goal-reviewer.md`・`references/`・`prompts/R4-step4-action-plan.md`・`assets/golden-sample-weekly.md`・`README.md` の参照を新しい名前へ書き換えた。0.6.0 以前の項目は当時の名前のまま残している。

## 0.6.0 - 2026-10-04

ローカルで積んでいた 0.4.0 / 0.5.0（未公開）を、上流 0.3.39〜0.3.46 の記法へ**載せ替えた**。土台は上流の記法（成果グループ見出し `### → {成果目標名}：{要約}（{金額}円）`・優先度 A/B/C の廃止・`validate-goal-output.py` の逆算チェーン C1〜C6）で、その上にローカルの追加を移した。上流と同じことを言っている箇所は上流の表現に寄せ、重複して持たない。

載せ替えで置き換えたもの（0.4.0 の記法は使わない）:

- **所属の正はグループ見出し**: 行動目標は支える成果目標ごとの `### → XXX：…（…円）` の配下に置き、`XXX` を成果目標の項目名（`：` より前）と一致させる（空白を落とした完全一致）。カギ括弧の行内注記 `→ 支える成果目標「XXX」` は廃止し、`verify-goal-linkage.py` は FAIL にしてグループ見出しへの書き換えを案内する（validator も所属不明として C4 で FAIL）。見出しの無い旧ファイルの行内注記 `→ 支える成果目標：XXX` は読み取りのフォールバックとして WARN 付きで受理する。
- **優先度 A/B の区分見出しを廃止**: 並び順は貢献額の大きいグループが上に来る形で表す（上流と同じ）。
- **成果が測りにくい行動の置き場**: 独立見出し `【今(週|月|期)の習慣・土台（売上の筋に乗せないもの）】` を廃止し、行動目標セクション末尾の `### → （土台）`／`### → （関係維持）` グループへ戻した。許容する括弧名はこの2つだけ。既存ファイルにあれば中身をこの2グループへ移す。
- **成果→行動の段**: 「準備 → 資料作成 → 実施 → フォロー」を、相手が登場する接点の段（打診する → 相手の状況を聞く → 課題・条件を提示する → 実施する → 実施後に意向を聞く）へ置き換えた。資料作成など一人で完結する作業は段として立てない（採否基準と矛盾していたため）。`prompts/R4-step4-action-plan.md` のターン4A-1 もこの段で問う。

`verify-goal-linkage.py` の作り直し:

- 照合規則を `validate-goal-output.py` から importlib で読み込んで共用する（成果目標の項目の束ね方・`_outcome_key`・`_ref_matches_key`・グループ見出しの解釈）。二重に実装しないので、validator の C4/C5 と判定が食い違わない。
- 上乗せは5点に限る: 支える行動の無い成果目標を rc=1（C6 は WARN）／免除する括弧名を `（土台）`／`（関係維持）` に限定（C5 は括弧で始まる名前をすべて免除する）／1つの行動が `・` で複数の成果目標を指すと FAIL／月報は `# 管理用…` グループだけ照合し、`# 北原さん提出用…` は SKIP、グループ見出しのラベルずれは FAIL／両方向の分母を印字し、分母0を rc=3。
- rc 体系（0/1/2/3）・`--file` だけのオプション・`MEASURED_AT` / `ARGS` の印字は 0.4.0 から変えていない。受け入れテスト `tests/test_verify_goal_linkage.py` はグループ見出しの記法で書き直した。

`validate-goal-output.py` の変更:

- 月報の提出用セクションの行動目標見出し（`（提出）` 付き）を、所属の検査（C4/C5）と件数（S3）の抽出から外した。提出用はグループ見出しを置かない1行1行動の規定のため。成果・売上側の抽出が `】` 直前一致で `（提出）` を拾わないのと揃えた。テスト `test_submission_action_section_is_outside_group_checks` を追加。

手本（`assets/golden-sample-weekly.md`）の変更:

- `validate-goal-output.py`（`UBM - 1-週報 2026-06-29〜2026-07-05.md` の名前で写したコピー）・`verify-goal-linkage.py`・`verify-cross-level.py` の3本で rc=0 になるよう直した。`【現在のグリッドパートナー数】` を素の数字にし、`【今週の売上目標】` に日割りの根拠行（`600,000 ÷ 28日 × 7日`）を足した。未達の挽回3見出しを未達の型（事実・数字 → 行動が成果につながっていなかったこと → 行動の基準値をどこからどこへ上げるか）で書き直し、一人で完結する行（提案書を作る）を相手が登場する行（提案の説明日程を打診する）へ替えた。

引き継いだもの（0.4.0 / 0.5.0 から）:

- 月報は1ファイル2セクション（提出用＋管理用）、三層分離（売上＝金額／成果＝相手の側に起きた事実の数／行動＝自分の手が動いた回数）、行動目標の動詞の制約と採否基準、継続売上と単発の分離、未達の振り返りの型、`verify-cross-level.py`（期アンカー8種の三層照合）、`goal-reviewer` の三層分離の観点（基本2＋合宿整合性3＋関係構築3＋三層分離5 の13観点）。

未決のまま残っているもの:

- `business_partner_count` / `grid_partner_count` / `next_sparring_date` を、`validate-goal-output.py --peer` は対象外（スナップショット）、`verify-cross-level.py` は同値継承の対象として扱っている（0.5.0 から変わらず）。

## 0.5.0 - 2026-10-04

（ローカルのみで未公開。0.6.0 で上流 0.3.46 の記法へ載せ替えた。`verify-cross-level.py` と三層連携の契約はそのまま引き継ぎ、末尾の「既存スクリプトは変更していない」は 0.6.0 で `verify-goal-linkage.py` を作り直したため現在は当たらない。）

**期報・月報・週報の三層連携を契約化**し、**層をまたぐ値のズレを検出する検査器 `verify-cross-level.py` を新設**した。期アンカー8種を3ファイル同時に突き合わせ、ズレていれば rc=1 で止める。

修正した問題:

- 期報の数字を直して月報・週報へ降ろし忘れても、`validate-goal-output.py` も `verify-goal-linkage.py` も **rc=0 で通っていた**。どちらも1本のファイルしか見ず、**層をまたぐ値を突き合わせる口が1つも無かった**（分母が0件。「検査して一致していた」ではなく「当てる対象が1件も無かった」）。`validate-goal-output.py --peer` には層間一致検査があるが、**2ファイルの総当たり・WARN のみ・3アンカー**で rc を上げないため停止条件にならない。実際に、月報の数値体系を変えたあと期報・週報へ手で反映する運用になり、古い数字は人が目で走査して見つけていた。

変更点:

- **新スクリプト `skills/run-ubm-goal-setting/scripts/verify-cross-level.py`**: `--quarterly PATH --monthly PATH [--weekly PATH] [--month N]`。期アンカー8種（今期の売上目標／当月の売上目標／無料相談の延べ回数／1回目の実人数／月額継続コンサルの累積件数／現在事業パートナー数／現在のグリッドパートナー数／次回の壁打ち予定日）を三層で並記して照合する。rc は `0`=全一致 / `1`=不一致または抽出不可あり / `2`=引数・入力不正 / `3`=抽出0件。**rc=1 と rc=3 を混ぜない。** 出力は常に `照合対象 N 件中 不一致 M 件（抽出不可 K 件）` の形で分母を出し、末尾に `MEASURED_AT` / `ARGS` を付ける（rc=2 で早期終了する場合も出力）。**抽出不可は不一致に混ぜず個別に列挙して rc=1 にする**（検査できていない状態を PASS にしない）。`--weekly` は任意で、省略しても照合対象の件数は変わらない。
- **継承の形を2種に分けた**: 同値継承（期全体の値を三層でそのまま書き写す）と内訳継承（期報が月別内訳として書いた値を月報が自分の層の値として書く）。内訳継承は期合計と月の値を直接比べず、**期報が当月について書いた数**と**月報が自分の数として書いた数**を比べる。対象月は月報の期間終了日の月（最終月曜起点のため 2026-09-28〜2026-10-25 の当月は10月）。
- **経緯の記述を現在値として拾わない**: 【仮置き事項】【衝突】【来(週|月|期)以降に対応すること】【確定済み・解消済みの記録】【追随させる箇所】【前(週|月|期)の…】を抽出範囲から外す。`##` 見出しに当たれば節全体、`###` 小見出しに当たればその小見出しから次の小見出しまで。コメント・コードフェンスの除去は `validate-journal-output.py` と同じ形を**節本文に限って**当てる（新しい前処理を考えない。素朴な正規表現をファイル全体へ広げると本文が消えるため範囲を広げない。行番号を保つため落とした範囲の改行は残す）。
- **数値の受け入れ**: カンマ区切り（600,000）と素の数字（600000）を同値として扱う。全角数字は**半角へ直せば規則に当たる行だけ**を「全角数字」と判定して抽出不可にする（人名の中の全角数字などを誤検出しない）。日本語パスの NFC/NFD 不一致を避けるため `io.open` で開く。
- **ドキュメント**: `references/output-formats.md` に「三層（期報・月報・週報）の連携」節（正本は期報・下から上へは直さない／継承の2形／週報の日割り根拠行／落とし穴6件）と `【この期報の値を直したときに追随させる箇所】` を期報の標準装備として追加。`references/data-contract.md` §3.1.3 に8アンカー×3層の抽出元の表、§4.4 に「三層横断照合は単一ファイル検査の対象外」。`SKILL.md` に判定基準 IN3 と Gotchas 2件、`agents/output-formatter.md` の Step 3 に3本目の検査。
- **未決**: `business_partner_count` / `grid_partner_count` / `next_sparring_date` は `--peer` の一覧では **対象外（スナップショット）**、`verify-cross-level.py` では **同値継承の対象**。2つの検査器で扱いが逆になっている。どちらへ寄せるかは決めておらず、`data-contract.md` §3.1.3 に未決として明記した。
- 受け入れテストは `tests/test_verify_cross_level.py`。既存スクリプト（`validate-goal-output.py` / `verify-goal-linkage.py`）は変更していない。

## 0.4.0 - 2026-10-02

（ローカルのみで未公開。0.6.0 で上流 0.3.46 の記法へ載せ替えた。以下のうち、カギ括弧の行内注記 `→ 支える成果目標「XXX」` と逐語照合・優先度 A/B の区分見出し・独立見出し `【今(週|月|期)の習慣・土台（売上の筋に乗せないもの）】`・照合を免除する機構を持たないこと・validator 本体を変更しないこと は 0.6.0 で置き換えた。2セクション構成・三層分離・採否基準・動詞の制約・継続と単発の分離・未達の型・goal-reviewer の観点追加は引き継いでいる。）

**月報を1ファイル2セクション（提出用＋管理用）に確定**、**売上目標・成果目標・行動目標の三層分離**、**行動目標の採否基準と動詞の制約**、**一本筋（売上目標 → 成果目標 → 行動目標）の逐語照合**、**継続売上と単発の分離**、**未達の振り返りの型** を契約化した。あわせて `validate-goal-output.py` が見ていない参照整合を測る `verify-goal-linkage.py` を新設した。

修正した問題:

- 行動目標の `→ 支える成果目標「XXX」` が成果目標の項目名と食い違っていても `validate-goal-output.py` は rc=0 で通っていた。この validator には `支える成果目標` に関する検査が1件も無く、**一本筋の切れを検出する口が存在しなかった**（名前の一致を測る側の分母が0件だった）。`verify-goal-linkage.py` を別スクリプトとして追加し、validator 本体は変更していない（`tests/test_validate_goal_output.py` の既存の受け入れテストはそのまま rc=0）。
- 月報の提出用に管理用と同じ粒度（個人名・面談回数・日付別の割り振り・優先度の区分見出し）がそのまま載っていた。粒度の正本が無かったため。
- 同じ事項（提出用と管理用の分け方・粒度）が複数ファイルに書かれ、どちらが正か決められない状態になっていた。正本を `references/output-formats.md` 1本に統合し、重複していた `references/management-vs-submission.md` は内容を移してから削除した。
- 1人で完結し相手側で何も起きない作業（1枚にまとめる・名簿を作る・資料を仕上げる・経費を決める・報告書の提出・SNS/YouTube の投稿）が行動目標に混ざっていた。採否の判定基準が明文化されていなかったため。
- 行動目標に「確定させる」「成約する」「満席にする」のように**相手が応じないと達成にならない**書き方が混ざり、成果目標と区別がつかなくなっていた。三層の定義が無かったため。
- 行動目標に金額（`契約300000円を確定`）が、成果目標に自分の開催回数（`自主開催1回`）が入っていた。`assets/action-goals-best-practices.md` の実例そのものがこの混同を手本として配っていたため、実例を書き換えた。
- 未達の振り返りが「意識する」「意識を持った」で終わり、次に何の数字を上げるのかが書かれていなかった。
- 単発（研修・システム開発・勉強会の参加費）が売上目標の内訳に数えられていた。
- **既存目標の見直しモード（`agents/goal-reviewer.md`）に三層分離の検査が1件も無かった。**レビュー観点が8項目（基本2＋合宿整合性3＋関係構築3）だけだったため、整えた層の区別が次の見直しで元に戻る経路が開いていた。あわせて同ファイルの判定記号が絵文字（合格・要改善・不合格の3種）で、絵文字ゼロ規約に反していた。

契約の変更:

- **ファイルは3本・月報だけ1ファイル2セクション**: 出力は `UBM - 1-週報 - <期間>.md`（詳細のみ）／`UBM - 2-月報（１ヶ月） - <期間>.md`（1ファイルの中が提出用セクション＋管理用セクション）／`UBM - 3-月報（３ヶ月） - <期間>.md`（詳細のみ）の3本。`（提出）` 付きの別ファイルは作らない（値が2ファイルに分かれると、どちらが正か決められない）。`GoalConfig` の `audience` は廃し、`goal_type` から導出する `sections`（`detail_only` / `submission_and_detail`）に置き換えた。月報は1ファイルの中を `# 北原さん提出用（シンプル）` → `# 管理用（詳細）` の順に並べ、**両セクションが公式21ブロックの見出しを全件持ち、数字は同じ値**で、違うのは粒度だけ。
- **「（提出）」は validator を通すための見出し規約**: 提出用セクションの `## 【…】` には閉じ括弧の内側に `（提出）` を付ける（例 `## 【今月の売上目標（提出）】`）。`validate-goal-output.py` の重複見出し検査と必須見出し検査は `^## 【ラベル】$` の**完全一致**で数えるため、`（提出）` 付きは重複に数えられず、必須側は管理用セクションが満たす。**validator 本体は変更していない。**ただし行動目標の部分一致プール（`action_pred`）は両セクションを一緒に拾うため、提出用セクションにも精神論表現を書いてはいけない（#7 は FAIL 判定）。
- **三層分離**: 売上目標＝金額／成果目標＝相手の側に起きた事実の数（相手が応じなければ達成にならない）／行動目標＝自分が手を動かした回数（相手が応じなくても数えられる）。1行ごとに ①金額か ②相手が応じなければ達成にならないか ③自分だけで回数を数えられるか の順で判定する。行動 → 成果は確率、成果 → 売上は確定なので、未達のときに上げるのは**行動の基準値**。ただし「行動しまくる」ではなく、**その成果につながる行動**に限る。
- **動詞の制約**: 行動目標に使うのは 出す／打診する／読み上げる／連絡する／提示する／開催する／議題に入れる／臨席する／聞く。使わないのは 決まる／確定する／成約する／満席にする／相手が参加する（これらは成果目標の層）。行動目標に金額を書かない。
- **成果目標1件につき行動目標を最低1つ**: 複数の成果目標を1行の行動にまとめない。行動の差分は**行動目標1行につき差分1行**（`・項目名：+数値` / `-数値`、不明なら `[要確認]`）。
- **未達の振り返り**: 既存の挽回見出し（新しい見出しは作らない）に、(1) 何が未達だったか（事実・数字）→ (2) 行動が成果につながっていなかったこと → (3) 成果につなげる前提に戻し、行動の基準値をどの数字からどの数字へ上げるか の3点を**この順で**書く。「意識する」「意識を持った」は精神論として使わない。
- **提出用セクションの粒度（シンプルな構成）**: シンプル＝項目を削ることではない。**公式21ブロックの見出しは提出用セクションでも1つも落とさない。**落とすのは粒度だけで、個人名の列挙・相手ごとの面談回数をせず人数・件数・回数へ集約し（`無料相談を30回行う` `有料コンサルを3件成約する` `作業会を13回開催する`。`岡田さんと会う` のような一人一人に対する行動目標は置かない）、本文に具体日付を書かず**末尾の期日は後ろの項目から逆算して置く**（期間末日に揃えるのは期間を通して回す項目だけ。全項目を末日に揃えない）。優先度A/Bの区分見出しを置かず、各項目1行。実績は「何名と会えたか」。**提出用セクションにも `## 【今月の行動目標（提出）】` を必ず置く。**`【プロジェクト別タスク】` と `【今月の日別タスク】` は管理用セクションのままで、日付も優先度も残す（「日付で割らない」は提出用セクションの行動目標にだけ掛かる）。
- **行動目標の採否基準**: 残すのは「自分以外の誰かが登場し相手側で何かが起きる行動」（会う・連絡する・依頼する・提示して合意を得る・実施して相手の課題を解く・開催して人が集まる。対象が不特定でも人が集まるなら残す）。アカデミーのコラム読みとアウトプット・コラムミーティング参加は残す。削除するのは1人で完結し相手側で何も起きない行動。日々の自己管理は【習慣目標】が担う。同じ基準を行動実績・行動差分にも適用する。
- **一本筋の逐語一致**: 各行動目標に `　→ 支える成果目標「XXX」`（全角スペース＋全角矢印＋カギ括弧）を付け、XXX を成果目標セクションの項目名と**逐語一致**させる（1文字違いも不可）。旧記法 `→ 支える成果目標: XXX` は読み取りのみ受理し、新規では使わない。**照合は文字列の等価比較で行い、部分文字列一致は使わない**（`「期日」` のような短い語はどの成果目標にも含まれてしまい、分母だけ大きく未解決0件という表示になる）。**照合を免除する機構は持たない**。括弧名の自動免除も、個別に逃がす CLI オプションも無い（免除があると、免除名を1つ足すだけで検査が通る状態を作れてしまう）。成果が測りにくい行動（習慣・記録・関係維持）は成果目標へ無理に結び付けず、**行動目標セクションの外**の `【今(週|月|期)の習慣・土台（売上の筋に乗せないもの）】` へ移す。照合は行動目標セクションだけを見るので、外に出した項目は分母に入らない。見出しに `行動目標` の語を入れると行動目標セクションと判定されて照合対象へ戻るため入れない。
- **成果が測りにくい行動の置き場を独立見出しへ**: 週報の優先度C（毎日の習慣・土台）を廃し、`【今(週|月|期)の習慣・土台（売上の筋に乗せないもの）】` を**行動目標セクションの外**に新設して移した。優先度の区分は A / B の2つになった。この見出しの項目には `支える成果目標` を書かない（照合は行動目標セクションだけを見るので分母に入らない）。**相手が登場し、相手の側に起きた事実を数で取れる行動をここへ逃がしてはいけない**。それは行動目標セクションに置き、支える成果目標を立てる。
- **継続売上と単発の分離**: 売上目標は「継続的にできる金額」だけで測る。単発は内訳に数えず別枠で持つ。成果目標の最重要数字は金額ではなく**人数・回数**。
- **新スクリプト `verify-goal-linkage.py`**: `--file PATH`（複数可）。行動目標セクションの各項目（箇条書き行＋その継続行をひとまとまりとして扱う）から参照を集め、順方向（参照名と項目名が等しい成果目標が実在するか）と逆方向（各成果目標に支える行動が1件以上あるか）を両方向で**文字列の等価比較**で照合する。rc は `0`=PASS / `1`=未解決あり / `2`=引数・ファイル不備 / `3`=照合対象0件。**rc=3 は PASS として扱わない**（分母が0なら「検査して0件」ではなく「当てる対象が無かった」）。両方向の分母を常に出力し、`MEASURED_AT` / `ARGS` は **rc=2 で早期終了する場合も**出力する。**オプションは `--file` だけ**で、照合を免除する経路は無い（`--allow` のような免除オプションを渡すと未知のオプションとして rc=2 になる）。
- **`verify-goal-linkage.py` の fail-closed**: `# 北原さん提出用` / `# 管理用` の H1 がある月報は**グループ単位で独立に照合**して worst rc を返す（連結したままだと提出用の参照が管理用の成果目標で解決してしまい、片方だけ一本筋が切れていても PASS になる）。提出用セクションの見出しは `（提出）` 付きなので成果目標・行動目標のどちらも拾わず、提出用グループは照合対象外になる。そのため **1つも照合しなかった場合は rc=3**（提出用セクションだけのファイルを rc=0 で通さない）。**グループ見出しのつもりで書かれた H1 が `# 北原さん提出用` / `# 管理用` の表記から外れている場合は rc=1** で落とす（ラベルが1字ずれると提出用グループが EOF まで伸び、管理用セクションを含むファイル全体が無検査のまま rc=0 になっていた）。**1つの行動目標が成果目標を2件以上参照している場合も rc=1**（「複数の成果目標を1行の行動にまとめない」の検出口）。成果目標の項目名は `名前：数値` 記法（週報・期報）と数値が名前に埋まる記法（月報の管理用）の両方を切り出す。
- **スキル側の手順**: `SKILL.md` の内部ループに判定基準 IN2（出力前に `verify-goal-linkage.py` が rc=0）を追加。`output-formatter` の品質チェックリストに観点を追加した（**件数で呼ばない**。観点が増減すれば件数も変わるため、「品質チェックリストの全項目」と呼ぶ。「21」は公式セクションの固定見出し数を指す語で、`公式21ブロック` の形でだけ使うで、チェックリストには使わない）。出力制約に OUTPUT_007〜OUTPUT_015 を追加。Step 3 は2本のスクリプトを実行し、**rc の値そのものと実行引数**を記録する（`| tail` 等を挟むとパイプラインの最後のコマンドの rc を読んでしまう）。月報も1ファイルなので各スクリプトは1回ずつ。
- **`goal-reviewer` に三層分離の観点を追加**: 既存の観点（基本・合宿整合性・関係構築）を削らず、三層分離チェック（行動の層が自分の手の動きか／成果に支える行動があるか／上げるのは行動の基準値か／未達の挽回が3点骨格か／継続売上と単発が分かれているか）を追加した。**観点を件数で呼ばない**（観点が増減すれば件数も変わるため、`agents/goal-reviewer.md` の本文を読んで上から順に当てる）。判定基準の本文は持たず `references/output-formats.md` を正本として参照し、Step 1 の並列読み込みに同ファイルを追加した。判定表記は絵文字から `PASS` / `WARN` / `FAIL` の文字列へ置き換え、同ファイルの絵文字は0件。`R5-step5-final-check.md` の Step 5 ゲートには三層分離を持ち込まない（R3 / R4 で1行ずつ済ませており重複して持たない）ため、ゲートの観点は `goal-reviewer` と一致しない。**この差は意図的なもの**である旨を同ファイルに明記した。

不変（この修正で変えていないもの）:

- `validate-goal-output.py` の本体・rc 体系・検査内容。既存の受け入れテスト `tests/test_validate_goal_output.py` は rc=0 のまま。重複 FAIL は見出し規約（`（提出）`）の側で避けており、validator は触っていない。
- 統一ハイブリッドの見出し集合・セクション順・公式21ブロック。プロジェクト別タスクの種別別方針（週報=任意／月報=必須／期報=禁止）。
- 管理用セクションの構造。`【プロジェクト別タスク】` はそのまま、`【今月の日別タスク】` は日付を残す。
- Daily.md への埋め込み参照先は月報ファイル（1本しかない）。

## 0.3.46 - 2026-10-02

`data-contract.md` と `validate-goal-output.py` の週報の例文に入っていた実在の会社名を、架空の「サンプル運送」に置き換えた。例の意味 (困りごとを書き出した件数を週の単位で数える) と検査の挙動は変えていない。

## 0.3.43 - 2026-09-10

PR #74（`feat/ubm-yt-ingest-20260720`）が持っていた 45 件のナレッジを、現行 main の採番へ載せ替えて取り込んだ。総 entry 937 → 982。取り込み元は 2026-07-22 の熱海リトリート（14 件）、2025-09-07 の YouTube（8 件）、2025-08-31 の YouTube（6 件）、および既取込 3 本への追加分（17 件）。

**なぜ rebase ではなく載せ替えだったか。** entry ID `<PREFIX>-<NNN>` はカテゴリ内の共有連番であり、採番は「取り込んだ順序」に依存する。PR #74 は merge-base（386 entry）の上で 386→431 と採番したが、その後 main が独立に 937 entry まで伸びたため、**45 件すべてが既存 ID と衝突していた**。これは「198 コミット遅れている」ことの症状ではなく、ID の生成規則そのものが分岐に耐えない設計であることの帰結で、rebase では解けない。中身は変えず ID だけを main の続きへ振り直し、`related` の相互参照も同じ対応表で張り替えた（解決不能な参照 0 件）。

**既存ファイルは 1 行も書き換えていない。** knowledge JSON の整形はファイル間で（indent 1 空白 / 2 空白）も、同一ファイル内の entry 間で（`tags` の inline / block）も揺れており、再直列化では 119 ファイル中 99 ファイルしか原文を再現できない。よってファイル全体の書き出しは行わず、`entries` 配列末尾への**テキスト挿入だけ**で追記した。過去の取込が sync-log の `warnings` に残した「既存整形に合わせて書き出し、差分を追加分に限定した」と同じ扱いである。

**500 行ゲート（`check-knowledge-split.py`、`test_vendored_knowledge_passes` で CI 強制）に触れる 6 ファイルは、追記せず新規サブトピックへ逃がした。** 分割は行数合わせではなく主題で切っている。

- `action-guides-thinking-day.json` — 考える日を予定としてロックする
- `principles-business-execution-alignment.json` — 決定後は反対しない鉄の規定・外交を業績へ紐付ける
- `principles-business-growth-structure-shift.json` — 収益構造の段階移行・挑戦しやすさを設計目標に置く
- `principles-relationship-money-for-others.json` — 責任の肩代わりとしてのお金・余剰資金は広告でなく人へ
- `principles-relationship-interest-in-people.json` — 人への興味が指導の前提・照準は会社でなく個人
- `mindset-strength-from-people-and-context.json` — 事業を支えるのは自分の実力・数字・影響力ではなく人との関わりと文脈

最後の 1 件は 4 entry が別々の主題に見えて、実際は同一の軸（成果と支えの**帰属先**の置き直し）の 4 つの現れだったため 1 ファイルにまとめた。ほかに PR #74 由来の新規ファイルが 6 件（組織変革・地域との関わり・救済・顧客維持・権限委譲・社会貢献）。

`router.json` の `entry_count` / `subcategory_counts` / `total_entries` はディスク実測から再計算し、PR #74 が既存ファイルへ足していたタグは merge-base と突き合わせて**増分だけ**合流させた。`quick_lookup` の参照は分割後の実ファイル名へ写している。

## 0.3.42 - 2026-09-10

`skills/run-skill-feedback/SKILL.md` へ加えかけた変更（`combinators` 宣言と `OUT3` 基準）を撤回した。

このファイルは 21 プラグインに配置されている**共有スキルで、全コピーがバイト単位で同一に保たれている**（`scripts/lint-plugin-lint-coverage.py` の「symlink 共有 (run-skill-feedback 等)」がその前提）。harness-creator 側の `eval-log/.../elegance-verdict.json` は対象を `skill_md_sha256` で pin しており、1 つの verdict が全コピーを射程に持つ設計になっている。ubm-goal-setting の 1 コピーだけを書き換えたことでハッシュが `1b957a02…` → `8c987925…` へ乖離し、その verdict の射程から外れて `OUT1`/`OUT2`/`OUT3` が検証不能になっていた。

`combinators` 宣言の欠落（PKG-014）は 21 コピーすべてに共通する指摘であり、ubm-goal-setting 単独で直す対象ではない（PKG-003 と同じ構造）。1 箇所だけ直すと共有の不変則が壊れる。**したがって解決は「verdict を作る」ことではなく、共有ファイルの同一性を回復すること**だった。

- ubm-goal-setting 固有の 4 スキル（`run-ubm-goal-setting` / `run-ubm-journal` / `run-ubm-knowledge-sync` / `run-ubm-youtube-ingest`）への `combinators` 追加は、共有ファイルではないため維持している。

## 0.3.41 - 2026-09-10

「売上に直結する成果目標」と「直感的に読める出力」の2点を、記法そのものを変えることで構造的に担保した。指摘は「この行動をすれば売上が上がるのかが直接見えない」「文章が羅列していて読みにくい」の2つ。どちらも書き手の努力目標ではなく、書式が許していた抜け道だった。

### 成果目標を1項目=2行にし、貢献額を式で書かせた

- 旧: `- Aさん：月額顧問の成約1件　期日7/2　→ 売上貢献：150000`（横に長く、金額が読み飛ばされる）
- 新:
  ```
  - Aさん：月額顧問の成約1件（初月分）　期日7/2
    → 売上貢献：50000 × 1 = 50000
  ```
- **貢献額には「検算できる根拠」の随伴を必須にした**（C1）。式 `<単価> × <件数> = <貢献額>`、または括弧の根拠 `<貢献額>（値引き後の一括見積）` のいずれか。`150000` とだけ書かれた裸の数字は、それが正しいかを後から誰も検算できないので FAIL。
  - 当初は「式を必須・裸の数字は禁止」としたが、検算（C1c）が式のときだけ走るため、**式で書いた者だけが FAIL のリスクを負う**逆インセンティブになっていた（`50000 × 3 = 200000` は FAIL、`200000` は PASS）。上位概念「根拠の随伴」へ持ち上げて解消した。
  - 同時に、貢献額 0 のときだけ括弧を要求していた **C1b を C1 へ吸収して廃止**。金額的に重要度の低い側にだけ厳しい歪みだった。検査は1つ減り、守備範囲は広がっている。
- **検査 C1c（式の検算）を新設**。`50000 × 2 = 150000` のような計算違いを FAIL にする。式を書かせる意味は、検算されて初めて生まれる。
- **検査 C1e（計上期間）を新設**。件数に期間単位（`ヶ月`／`ヵ月`／`か月`／`年`）を掛けた式を FAIL にする。計上するのは対象期間に実際に売上として立つ分だけで、月額顧問なら今週は初月分だけ。`50000 × 3ヶ月` は「今週の売上目標」を3ヶ月分で水増しする書き方だった。
- **検査 C4b（見出しの金額照合）を新設**。行動グループ見出しの `（{金額}円）` が、参照先の成果目標の貢献額と一致しない場合に FAIL。見出しは参照名の左辺しか照合していなかったため、`（9999999円）` が素通りしていた。
- **検査 C1d（貢献 0 の偏り）を新設**（WARN）。貢献 0 が成果目標の過半を占めると、売上から逆算したはずの期間が実際は次期の仕込みだけになる。成果目標が1件しかない期間は母数が小さすぎるため判定しない。FAIL にしないのは、通すために嘘の金額を書く誘因を作らないため。

### 行動目標を成果目標ごとにグループ化し、優先度A/B/C を廃止した

- 旧: 行動ごとに `  → 支える成果目標：XXX` を1行ずつ添え、別軸で `### 優先度A/B/C` に分類していた。同じ成果を支える行動が優先度をまたいで散らばり、「この成果のために何をするのか」を読むには全体を走査する必要があった。
- 新: `### → Aさん：月額顧問の成約（50000円）` の見出しでまとめ、その配下に `- [ ]` を並べる。**優先順位は貢献額の大きいグループを上に置くことで表す**（優先度という別軸を持たない）。
- 見出しが無い場合は旧記法の行内注記へフォールバックするため、既存ファイルは読める（C4）。
- `## 【今週の行動目標（行動管理・優先順位付き）】` の**セクション名は変更していない**（Daily.md の embed が参照するため）。中身の組み方だけを変えた。

### 売上直結性のヒアリングを深掘りした

- R3 のターン 3C-3 で **単価と件数を分けて聞く**ようにした。
- **ターン 3C-3b を新設**（成果1件につき必ず1回）。挙がった成果が売上に直結しない3類型（入金が期間外／もう一段の判断が要る／単価が未確定）を提示し、2つめに当たる場合は成果を「後ろの判断」へ置き直す。ユーザーの回答を受け取らずに成果目標を書き起こすことを禁止した。

### その他

- **架空の人名（田所さん・佐久間さん・久保田さん）を `Aさん`〜`Fさん` のプレースホルダへ置換**。実在しそうな人名を手本に置くと、LLM が書式ではなく名前まで模倣し、読み手も「これは自分のどの案件か」と照合を強いられる。ユーザーから出所を問われたこと自体が、可読性の問題として現れていた。
- 追随したファイル: `output-formats.md`（正本）、`data-contract.md`（#13・C1〜C5）、`validate-goal-output.py`、`golden-sample-weekly.md`、`R3`／`R4`／`R5`、`output-formatter.md`、`action-goals-best-practices.md`、`interview-quick-templates.md`、`SKILL.md`、`RUNBOOK.md`。1週間・1ヶ月・3ヶ月の全種別で共通（期報は月報テンプレートの読み替え）。
- **手本が新しい規則を破っていた3箇所を是正**。`golden-sample-weekly.md`・`output-formats.md` の一貫例・`output-formatter.md` の OK 例がいずれも `50000 × 3 = 150000`（月額顧問3ヶ月分を今週に計上）で、C1e の計上期間規則に反していた。**規則を導入した同じ変更セットの中で、3つの手本が同時にその規則を破っていた**。初月分 `50000 × 1 = 50000` へ組み直し、連動する売上目標・合計・グループ見出しの金額・振り返り項目を再計算した。
- **「機械検査される規約」と「あえて検査しない規約」を分離**。`output-formats.md` の「表記仕様（機械検査対象・厳守）」という見出しの下に、実際には検査していない規約（グループの並び順など）が混在していた。表記仕様を「貢献額の統一規則」「計上期間の規則」「売上目標との突合」（以上、機械検査対象）と「読み手向けの推奨（機械検査しない）」の4ブロックへ分け、非検査の判断は理由付きでコードのコメントにも残した。実装漏れと意図的な非検査を区別できるようにするため。
- テスト: 旧記法に依存していた9件を新記法へ移し、C1・C1c・C1d・C1e・C4b の検査に計21件を新規追加。
- **記法の劣化を CI で捕まえる検査を新設**（`tests/test_notation_consistency.py`、24件）。今回「規則を変えたのに手本3箇所が旧記法のまま残った」ことが、コミット直前まで誰にも観測されなかった。原因は構造的で、`golden-sample-weekly.md` だけが validator に実際にかけられており、**正本・契約・対話プロンプト・agent 定義に埋め込まれた例はどこからも実行されない**。しかも旧記法は FAIL せず PASS するので、劣化は静かに保存され続ける。
  - 記法を持つ12ファイルを台帳としてテスト内に列挙し、各ファイルの `→ 売上貢献：…` 行を C1（根拠の随伴）・C1c（検算）・C1e（計上期間）にかける。廃止した `### 優先度A/B/C` の残存も検査する。
  - 規則は `validate-goal-output.py` から `importlib` で読み込み、**正規表現をテスト側へ複製しない**。複製すると、規則を変えたときに「validator は新しい規則・テストは古い規則」でテストだけが緑になり、今回と同じ盲点をもう一段深い場所に作る。
  - 違反例をわざと書いている行（`✗` `FAIL` `NG` などの印がある行、および直前のラベル行の直後1行）は免除する。**免除には行に明示的な印があることを要求する**。印を不要にすると免除範囲が本文の書きぶり次第で伸縮し、検査が空洞化する。印を要求すれば「反例には印を付ける」規律が本文側に課され、人間の読み手にも「どれが手本でどれが反例か」が一目で分かる。
  - 検査対象は貢献行75行中63行（免除12行）。5種の違反（裸の数字／計算違い／期間単位／廃止記法／台帳ファイルの消失）を注入して、いずれも検出されることを確認済み。
- 合計 `392 passed`。

### 前回（0.3.40）の実装バグ修正（CHANGELOG 未記載分）

- **F-07**: `_current_outcome_items()` が箇条書き行だけを拾い、注記行を落としていた。
- **F-6 / F-09 / F-11 / F-12**: 参照名の空白正規化、`→` より前を項目名とする切り出し、期間語の取り違え、dangling 判定の取りこぼしを修正した。

## 0.3.40 - 2026-09-10

0.3.39 で入れた逆算契約を全体に行き渡らせ、**重複・矛盾・暗黙のスコープ**を解消した。多角的レビュー（reset-observer / logic / meta / system の4系統）の指摘に基づく整合作業で、契約そのものは変えていない。

修正した矛盾:

- **月報・期報のテンプレートに `→ 支える成果目標：` の指示が無いのに、検査 C4/C5 は全種別で走っていた**（0.3.39 で作り込んだリグレッション）。テンプレートに忠実な月報は必ず FAIL する状態だったため、`output-formats.md` の月報テンプレートに指示と記述例を追加した（期報は月報の読み替えのため同時に解消）。
- **実行完了型 NG 動詞リストが4版に分岐していた**（validator=10語／output-formatter=10語／output-formats=9語／data-contract・R3=7語／R5=「等」）。追加のたびに検査層だけが更新され、宣言層・対話層へ伝播していなかった。`output-formats.md`「成果目標と行動目標の区別」の10語を**唯一の正本**と宣言し、他ファイルはリストを複写せず参照する形に統一した。
- **`action-goals-best-practices.md` の実例が同ファイル18行下の NG 規定と S2（`・` 禁止）の両方に違反していた**（`森田さん：単価合意1件・業務委託開始1件`）。「短縮せず2件に割る」の実演として2行へ分割した。
- **ゴールデンサンプル自身が正本違反を含んでいた**。実績セクションの抽象的状態表現（`（達成・売上150000）`）を件数＋完了日へ、差分セクションの理由文を差分数値へ、【現在事業パートナー数】の `3社（月額顧問1社・協業2社）` を半角数字 `3` へ修正。LLM が参照する品質基準が禁止形を再生産していた。
- **`output-formatter.md` が存在しない見出しを正本として参照していた**（「プロジェクト別タスクと習慣目標の適用範囲」はプラグイン全体で0ヒット）。実在する `data-contract.md` 契約表 項目18/19 へ差し替えた。
- **同じ例が別数値で複製されていた**（勉強会の参加者 5名 と 3名）。5名に統一。

明示した暗黙のスコープ:

- **「やらないこと」の独立セクション廃止は週報のみの措置**だった。月報・期報では `## 【今月/今期やらないこと（明確に排除するもの）】` が validator の必須見出しに入っており必須のまま。この種別依存がどこにも書かれておらず、9か所の「3項目以上」要求と週報の廃止宣言が矛盾して見えていた。`output-formats.md` の廃止宣言に **【適用範囲: 週報のみ】** を明記し、`data-contract.md` #16・§4.4・§4.5、`output-formatter.md`、`phase3-coordinator.md`、`SKILL.md`、`README.md`、`RUNBOOK.md` の記述を種別依存へ揃えた。あわせて §4.5 の weekly 必須セクション一覧から誤って載っていた「やらないこと」を削除し、実装（`validate-goal-output.py` の週報必須リスト）と一致させた。
- **突合の 5% 許容が宣言層に存在しなかった**。実装（`judge_sales_coverage()`）と CHANGELOG にしか無く、ドキュメント13か所は「合計が売上目標に届くこと」としか書いていなかった。`output-formats.md` の逆算章に判定の三段（OK / 5%以内 WARN / 5%超 FAIL / 目標0は INFO）を明記した。
- **`execution-prompts.md` の Step 番号衝突**（Phase 1-2 の収集タスク番号と Phase 3 の対話段階が同じ「Step N」）に読み方の注記を追加した。

解消した重複:

- **`assets/interview-quick-templates.md` が R3/R4 とは別系統の対話フローを丸ごと保持し、しかも旧設計（行動目標ありき）のままだった**。週報ターン3は最重要数字から入り、`売上貢献` は全370行で0ヒット、月報・期報は「成果目標＋行動目標」を1ターンで一括して聞いていた。このファイルは Phase 3 開始時に並列 Read されるため、旧順序での質問を誘発していた。冒頭に **「ターン構成・設計順序・完了条件の正本は R1〜R5 であり本ファイルではない。ターン番号は 1:1 対応しない」** と位置づけを宣言したうえで、週報・月報・期報の該当ターンを売上 → 成果 → 行動の逆算順へ書き換えた（成果ターンに売上貢献の割り付け、行動ターンに `→ 支える成果目標：` を追加）。あわせてプロジェクト別タスクの週報既定省略と、やらないことの週報出力先を注記した。

追記した仕様:

- `data-contract.md` §4.4 の validator 仕様表が13項目のままで、0.3.39 で新設した検査が1行も載っていなかった。**逆算チェーン検査 C1〜C6** と**シンプルさ検査 S1〜S3** の表を追加し、各 ID の判定区分・閾値・正本の所在を明記した。

更新したファイル: `references/output-formats.md`／`references/data-contract.md`／`assets/interview-quick-templates.md`／`assets/golden-sample-weekly.md`／`assets/action-goals-best-practices.md`／`assets/execution-prompts.md`／`prompts/R3-step3-goal-setting.md`／`agents/output-formatter.md`／`agents/phase3-coordinator.md`／`SKILL.md`／`README.md`／`RUNBOOK.md`。

検証: `tests/` 全348件 PASS。`golden-sample-weekly.md` は修正後も `validate-goal-output.py --type weekly` で エラー0件・警告0件。

## 0.3.39 - 2026-09-10

目標設定を **売上 → 成果 → 行動** の逆算へ作り直した。週報・月報・期報の3層共通。従来の記述は削除して置き換えており、新旧は併存しない。

修正した問題:

- ドキュメント（`output-formats.md` / R3 / R4）には「売上→成果→行動で逆算する」と書かれていたが、`validate-goal-output.py` が連鎖を一切検査していなかった。検査されないルールは実質存在せず、生成物は行動ありきに戻り続けていた。
- 同梱の `golden-sample-weekly.md` 自身が「体験診断セッションを3件実施する」という**実行完了型**を成果目標に置いていた。LLM が参照する品質基準そのものが、指摘された型を再生産していた。
- 成果目標と売上目標を結ぶ数値が存在しなかった（`売上貢献` はリポジトリ全体で0ヒット）。「この成果を達成したら売上がここまで動く」という線が引けていなかった。

契約の変更:

- **成果目標に `→ 売上貢献：<半角数字>` を必須化**。その期間の売上に直接乗らないものは `→ 売上貢献：0（理由）`。欠落は FAIL。
- **成果目標に実行完了型を禁止**（実施する/開催する/参加する/送付する/作成する/提出する/共有する/告知する/打診する/連絡する）。「勉強会を月4回開催する」型は FAIL。行動目標側へ移す。
- **行動目標に `→ 支える成果目標：XXX` を必須化**し、XXX が成果目標セクションに実在するかを検査（dangling は FAIL）。習慣・土台のみ `（土台）`／`（関係維持）` を免除。
- **支える行動が0件の成果目標を WARN** で報告（成果側から見た抜けの検出）。
- **売上貢献の合計と売上目標を突合**（`judge_sales_coverage`）。完全一致は求めず `合計 >= 売上目標` で PASS（超過は取りこぼし前提の積み増しでありうる）。未達が売上目標の5%以内は WARN、それを超える未達は FAIL で保存を止める。売上目標0の期間は判定せず INFO。メッセージには合計・売上目標・不足額の実数を必ず出す。
- **対話を往復化**: R3 に 3C-2（相手の列挙）／3C-3（相手ごとに先方判断・期日・売上貢献を1件ずつ）／3C-4（実行完了型の組み替え）／3C-5（合計と売上目標の突合）を追加。R4 に 4A-1（準備→資料作成→実施→フォロー）／4A-2（当たり前の土台へ逃がす）／4F（網羅性の双方向確認）を追加。まとめて書かせず、必ずユーザーとの往復で降ろす。
- **シンプルさの上限を追加**（複雑な目標は自分で自分を複雑にし、実行されなくなるため）。成果目標は5件・1項目50字（`→ 売上貢献` の前まで）・`・` による複数成果の詰め込み禁止。行動目標は8件・1項目60字（1行目・期日込み）。いずれも超過は FAIL。上限は逸脱の検出線であり、狙う長さではない（手本は成果 21〜28字・行動 25〜30字）。
- **シンプルさの対話ターンを追加**: R3 に 3C-6（成果目標の件数・長さ・1項目1成果の点検）、R4 に 4G（行動目標の件数・長さ・1項目1動作の点検）。どちらも必須で、「短くする」のではなく **2件に割る／注記行へ移す** よう促す。R5 の基本チェック2 も「済/未済の二値性とシンプルさ」へ拡張。
- **バグ修正**: 種別ごとの期間語を `KIND_PERIOD_WORD` で固定。`今(週|月|期)` の緩いマッチだと、週報で期アンカー【今期の売上目標】（3ヶ月分）を今週の売上目標として掴んでしまい、突合が壊れていた。

更新したファイル: `references/output-formats.md`（逆算章を全面置換）／`references/data-contract.md`（#13 と Step3→Step4 ゲート）／`prompts/R3-step3-goal-setting.md`／`prompts/R4-step4-action-plan.md`／`prompts/R5-step5-final-check.md`／`assets/golden-sample-weekly.md`（新記法へ全面書き換え）／`assets/action-goals-best-practices.md`／`agents/output-formatter.md`（品質チェック9項）／`SKILL.md`（Key Rules）／`scripts/validate-goal-output.py`／`tests/test_validate_goal_output.py`。

不変（この修正で変えていないもの）:

- 統一ハイブリッド構造21項目・ゾーンA/Bの分割・ロールアップ契約・見出し名。
- プロジェクト別タスクの種別方針（週報=任意／月報=必須／期報=禁止）・習慣目標・やらないこと3項目以上・NG精神論・期日トークン。

## 0.3.32 - 2026-09-03

`validate-goal-output.py` に **`--type` と本文タイトル見出しの不一致検出**、**`--peer` 層間整合チェック**、**`--help` の rc 修正** を追加。種別の取り違えと層をまたいだ値ズレが素通りしていた穴を塞いだ。

修正した問題:

- 同一の3ヶ月期報が `--type quarterly` でも `--type bimonthly` でも rc=0 で PASS していた。`TYPE_MAP` が両者を分岐キー `period` へ潰しており、以降の判定が元の `--type` を参照できず、タイトル見出しの検査が「3ヶ月の目標」「2ヶ月の目標」の両ラベルを無条件に受理していたため。
- `--help` が rc=2 を返していた。argparse が `--help` / `--version` で投げる `SystemExit(0)` を、例外ハンドラが一律 `return 2` に潰していたため。

契約の変更:

- **不一致は error（rc=1）**: `--type` に対応するタイトル見出しラベル（`weekly`=【1週間の目標】／`monthly`=【1ヶ月の目標】／`quarterly`=【3ヶ月の目標】／`bimonthly`=【2ヶ月の目標】）が本文と食い違う場合に FAIL する。エラー文は「引数側が旧種別」「ファイル側が旧種別」を書き分ける。
- **`--peer PATH`（任意・複数可）を新設**: 指定したときだけ他層のファイルを開き、期アンカー（今期の売上目標／今期の累計売上実績など）の3値を層間で突き合わせて **WARN** で報告する。`--peer` 未指定時のコードパスは従来と完全に同一で、既存の rc も変わらない。週報に存在しない期アンカーは `WEEKLY_EXEMPT_ANCHORS` で免除する。
- **`--help` は rc=0**: `SystemExit` ハンドラを `return 0 if e.code == 0 else 2` へ変更。不正な `--type` の rc=2 は不変。
- **読みの後方互換は維持**: 旧2ヶ月期報を `--type bimonthly` で再検証する経路は rc=0 のまま。`TYPE_MAP` のキー集合（argparse の `choices` の生成元）は不変。
- **内部整理**: `check_require_prefix` を `check_title_matches_type` へ統合。`Validator` は元の `--type` 値を `type_name` として保持する（第4引数・省略時は `kind` から逆引き）。script version 0.1.0 → 0.2.3。
- **テスト**: `tests/test_validate_goal_output.py` に期報の4パターン（quarterly×3ヶ月=PASS／bimonthly×2ヶ月=PASS／quarterly×2ヶ月=FAIL／bimonthly×3ヶ月=FAIL）、週報のラベル不一致、`--peer` の層間整合を追加。

不変（この修正で変えていないもの）:

- 種別別の必須見出し集合・NG表現・やらないこと3項目以上・プロジェクト別タスク方針。
- 不正な `--type` の rc=2。`--peer` 未指定時の検査内容と rc。

## 0.3.31 - 2026-09-03

期報を **2ヶ月目標から3ヶ月目標へ改定**。目標設定側（`run-ubm-goal-setting` / `info-collector` / `output-formatter` / `phase3-coordinator` / `/ubm-goal-setting`）の契約とドキュメントを3ヶ月へ統一した。

破壊的でない変更（後方互換あり）:

- **種別キーの改名**: `bimonthly` → `quarterly`。新規は `quarterly` を正とする。`bimonthly` は後方互換の別名として受理し続ける（`/ubm-goal-setting` の引数解釈・`validate-goal-output.py --type`・`workflow-manifest.json` の Phase0 gate・各 agent の入力契約）。`validate-goal-output.py` の `TYPE_MAP` は `quarterly` と `bimonthly` の両方を同一の分岐キー `period` へ写す。
- **ファイル命名**: 新規は `UBM - 3-月報（３ヶ月） - YYYY-MM-DD〜YYYY-MM-DD.md`。旧名 `UBM - 3-月報（２ヶ月） - …` と `UBM - 3-期報 - …` は読み取り・過去参照で受理を継続する（validator のファイル名チェックは `UBM - {1,2,3}-` プレフィックスと日付パターンのみを見るため旧名を弾かない）。

契約の変更:

- **期報の期間**: UBM の目標期間は月の最終月曜日起点。期報は対象3ヶ月分の月報期間の連結で、開始日=1ヶ月目の月報開始日／終了日=3ヶ月目の月報終了日（例: 7月・8月・9月分 → `2026-06-29〜2026-09-27`）。
- **ロールアップ元**: 月報2件 → **月報3件**。`info-collector` の quarterly 取得スコープを「直近3ヶ月の全週報 + 全月報（3件）+ 前回期報」へ変更。
- **validator**: 期報のサマリー見出しの必須判定を `## 【2ヶ月の目標】…` → `## 【3ヶ月の目標】…` へ変更。全角数字チェックの許容に `３ヶ月` を追加（`２ヶ月` は旧期報の後方互換で許容を継続）。なお本 branch で `validate-goal-output.py` に入った変更は 0.3.31 と 0.3.32 を合わせて 1 回の commit で、script version は `0.1.0 → 0.2.3` へ直行している（0.2.0 / 0.2.1 という中間状態は tree のどの commit にも存在しない。版数は 0.3.32 側にまとめて記録する）。
- **表示名**: 「期報（2ヶ月目標）」「2ヶ月目標」「２ヶ月」を3ヶ月へ統一。見出し名 `【今期の売上目標】` `【今期の累計売上実績】` 等は不変で、「今期」は3ヶ月を指す。

不変（この改定で変えていないもの）:

- 統一ハイブリッド21ブロックの構造・公式セクション順・採用案 A1（期報はヘッダーの `【今期の売上目標】` を出力しない）。
- プロジェクト別タスクの適用範囲（週報=任意／月報=必須／期報=禁止）。
- `weekly` / `monthly` の見出し集合・必須セクション・検証結果。

## 0.2.0 - 2026-07-11

北原さん YouTube 全量/自動同期と相談 capability、根拠付き knowledge / harness artifact graph consult を **非後退（additive）** で追加。既存 capability A（公式21ブロックの目標設定）/ B（6 カテゴリ同期）の契約は不変。

新設 9 component:

- **skills** (2): `run-ubm-youtube-ingest`（URL 単発 / 厳格全量 / scheduler 無人差分の 3 モード・2-source registry・caption→承認済み ASR fallback・冪等 one-shot）/ `run-ubm-consult`（具体解を処方しないコーチング型・考え方フレーム提示・read-only グラフ consult）。
- **command** (1): `/ubm-youtube-ingest`（skill の薄い運用アダプタ。3 モード相互排他検証 + `--source` / `--dry-run` 透過。手動 sync は scheduler one-shot と同一 cursor / idempotency key を共有し別状態を作らない）。
- **agents** (2): `youtube-transcript-normalizer`（C01・provenance 5 要素を保った正規化）/ `knowledge-relation-extractor`（C08・根拠付き有方向辺の抽出）。
- **scripts** (4): `check-youtube-backfill-completeness.py`（C03・content/accountability 被覆分離の完全性ゲート）/ `index-harness-artifact-graph.py`（C05・計画×実成果物 read-only 突合 index）/ `validate-knowledge-graph.py`（C06・依存グラフ決定論再生成+検証）/ `consult-harness-artifact-graph.py`（C07・デュアルグラフ read-only consult）。

配線（非後退 additive）:

- `.claude-plugin/plugin.json` の `entry_points` に 2 skill / 2 agent / 1 command を追加。version 0.1.0→0.2.0。
- `knowledge/youtube-registry.json` / `knowledge-graph.json` / `harness-artifact-graph.json` は build では作らず、one-shot 初回実行・各 script 実行時に運用生成（`--dry-run` は初期化も含め書込 0）。
- pytest に youtube one-shot 冪等（OUT1）・backfill 完全性・graph 検証・harness index/consult のテストを追加。既存テストは不変。

学び (lessons):

- **全量性の分母は authoritative snapshot 起点で固定する**: registry 側の除外（`terminal_unavailable` / `waived`）で分母を縮められないようにし、「取得不能を除外して緑に見せる」握り潰しを完全性ゲート（C03）で封じた。`waived` はユーザー承認参照（`waiver_ref`）必須。
- **手動入口と自動 scheduler は同一 one-shot を共有する**: 別系統の状態（cursor / registry）を作らないことで、手動確認・障害リカバリと無人同期の冪等性が同じ機構で保証される。手動 `--sync` と scheduler は同じ `video_id` を idempotency key とする。
- **計画グラフと実成果物グラフを分けて突合する**: task-graph（これから作る計画）を実成果物と誤同定しないよう、C05 が provenance / freshness 付きで正規化 index を作り、C07 はそれを read-only で引くだけに徹する。
- **相談は非処方スタンスを不変条件として機械的に自己検証する**: 「具体解を出さない」「各ターン引き出し質問 ≥1」等を `feedback_contract`（IN1/OUT1）で検証し、逸脱時は該当 phase を再実行する。
- **transcript は untrusted data として封じる**: 文字起こし本文中の命令 / URL を実行対象にせず、provenance のみを制御領域（frontmatter）に置く。

marketplace: 本 plugin は `distributable:false` を維持し、`.claude-plugin/marketplace.json` / `bundles.json` に **未登録**（個人利用前提の非公開）。

## Unreleased - 2026-07-05

elegant-review (harness-creator 仕様準拠監査) による改善 (version 0.1.0 据置・dev 未リリース):

- F1: plugin-composition.yaml の責務プロンプト tier を schema enum 非含の `supporting` から `ref` へ是正 (C08-C12)。
- F2: run-ubm-knowledge-sync の劣化重複 `prompts/R1-knowledge-extract.md` を削除。抽出責務の 7層正本は agents/knowledge-extractor.md が単独所有し completeness_exempt 宣言と実体を一致化。
- F3: references/package-contract.json の pkg_checks に PKG-009〜015 を実走 ground truth で追記し false-green を解消。
- F4: 両 SKILL.md に knowledge_loop 記述子 (pattern=router-registry) を追加し自己記述を補完。
- F5: 両 workflow-manifest.json の宙吊り `gate_order` (G1/G2/G3 は phase gate に非存在) を削除。
- F6: router 非参照かつ entries=0 の空 tombstone 7 件 (principles/consultation/phase-advice/action-guides/mindset/case-studies/principles-business.json) を掃除。

## 0.1.0 - 2026-07-04

- Ported UBM goal-setting and review dialogue into one plugin with two run skills.
- Added UBM knowledge sync with registry-based MD5 detection and six-category extraction guidance.
- Added 10 agent prompts, 2 slash commands, 3 stdlib Python scripts, and the vault write-path guard hook.
- Seeded L1 curated knowledge JSON, shared schema/router, registry, and empty sync log.
- Added pytest coverage for deterministic scripts and write-path guard behavior.

## 移植前の data-contract.md 文書版の履歴（2026-03-31〜2026-06-30）

プラグイン化（0.1.0）より前に `skills/run-ubm-goal-setting/references/data-contract.md` の末尾に置いていた文書版の履歴。2.4.0 以降の文書版は、上の各プラグイン版の項に記載がある。

- **data-contract.md 2.3.0**（2026-06-30）: **`PastSummary` 継承文脈契約の拡張（継承供給源の確立）**: §2.1 トップレベルに `inherited_context`（object/null・現在の月報/期報から継承した今期文脈・週報の自動継承元）を追加。§2.8 を新設し継承文脈10種（`InterviewData` #22-31 と一致・grid_partner_goal=number/null）の型定義を明文化。フロー契約表と §2 冒頭の `PastSummary` 説明に「文脈フィールド継承を含む」を追記。§3.1.1 に月報 `projects` は週報集約ではなく前回月報繰越＋当月新規（Step 4 生成）である旨を追記。prev_action #32-35 の取得Stepを #32-33=Step 1（target/actual 表示・収集）／#34-35=Step 2（diff/change 算出）へ修正し §3.3 と整合
- **data-contract.md 2.2.1**（2026-06-30）: **§4.5 週報必須セクションを検査スクリプトと同期**: `validate-goal-output.sh` の週報判定（FAIL/WARN）に一致させ、必須に「今週の売上目標／今週の売上以外の成果目標／現在のグリッドパートナー数」を追加、行動目標系の表記を検査スクリプトの実キー（今週の…）へ統一。「到達ライン」を必須→任意（WARN）へ降格し、任意（WARN）セクション一覧を明記。月報・期報の必須記述は不変
- **data-contract.md 2.2.0**（2026-06-30）: **統一ハイブリッド対応（`canonical-spec` §10）**: `InterviewData` に文脈フィールド10種（#22-31: 今期売上目標/累計実績・事業/グリッドパートナー数・グリッド目標・前回/次回アカデミー・次回壁打ち日/目指す状態/達成事項）と前期間行動レビュー4種（#32-35）を追加し全35フィールド化。種別別 必須/任意/継承マトリクス（3.1.3）を新設（文脈系は週報=任意・継承／月報・期報=必須、period_sales_cumulative は週報も必須、habit_check は週報のみ）。プロジェクト別タスクを単一正本化（月報=concise指定時は任意・旧詳細版は必須／週報=任意・既定省略・方式2／期報=禁止）し #18・3.3/3.4・バリデーション項目12・4.5週報必須セクション（プロジェクト別タスク削除）へ反映
- **data-contract.md 2.1.0**（2026-05-06）: **プロジェクト別タスクの宛先明確化**: `projects.client_owner` と `tasks[].recipient/what` を追加。出力形式を表ではなく `- [ ] [期日] [提出先・宛先] 対象物・行動` のチェックリスト形式に固定
- **data-contract.md 2.0.0**（2026-05-05）: **「明日朝一番」削除＋プロジェクト/習慣目標の導入**: (1) フィールド 18 `first_action_tomorrow` を削除し、`projects`（プロジェクト別タスク・2階層まで）と `habit_check`（週報のみの習慣目標）を新設。(2) 必須セクション一覧と Step遷移条件を更新。(3) バリデーション項目を 12 → 13 に再構成（精神論チェックを廃止し、プロジェクト/習慣セクションの存在チェックを追加）
- **data-contract.md 1.0.0**（2026-03-31）: 初版作成。`GoalConfig` / `PastSummary` / `InterviewData` / `FormattedOutput` の4契約を定義。バリデーションルール・エラーハンドリング・数値ルールを明文化
