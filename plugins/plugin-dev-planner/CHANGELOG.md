# CHANGELOG

## [Unreleased]

## 0.1.50 — 2027-01-02

- 共通仕様書 `harness-coverage-spec.md` に点数の尺度とレビュー待ちの余裕の説明が加わったので、引用する反映表の2行 (C1・G6) を見直し、固定した sha256 を更新した。2行の内容は変わらない。
- 仕様反映表の `run-meeting-notes-summarize` の説明を、決定事項と宿題を表にまとめる (元のメモは変更しない) 実際の動作に合わせた。

## 0.1.49 — 2027-01-02

- 仕様反映表の harness-creator スキル一覧に `run-meeting-notes-summarize` を足し、本数を 23 に直した。R3 の出力指示で、plugin-plan のときだけ出す成果物の番号が 4 (常に必須の task-graph.json) になっていたのを 5 (envelope-draft/plugin.json) に直した。

- 固定フェーズ形式でも受理済みの追加タスクを正準グラフの再生成に含める。利用者の完了条件の被覆検査を検証手順に組み込んだ。

- 計画用の必須条件を、スキーマ共通の4項目と通常分岐の10項目に分けて検証した。移行入力には移行分岐の要件を当てる。

## 0.1.48 — 2026-12-16

- harness-creator の skill-brief.schema.json に、assign- 以外の skill は pair を持たないという規則が加わった。これに合わせて上流の pin (sha256 と確認日) を更新し、仕様反映表の E1 行にその規則を書き足した。

- skill component が skill-brief へそのまま写せること (run-plugin-dev-plan の OUT2) を、plan の時点で確かめるようにした。evaluator が走らせる check-build-handoff.py が、各 skill component を render-skill-brief.py と同じ射影にかけ、実 schema と照らす。render-skill-brief.py は、plan 側の適用述語 `features` を brief へ写さなくなった。照合は required と余剰キーだけでなく、値の型・件数・長さ・pattern と、allOf の各節が課す条件 (prefix→kind の const、`$defs` を指す節が禁じる `pair` など) まで評価する。run-build-skill の brief 変換が拒む skill_name の接頭辞と kind の不一致も plan の時点で拒み、評価しない語彙が schema に現れたら違反にする。E1 行の「全 prefix→kind 必須」は「prefix 指定時は kind=prefix」に直し、移行だけの条件は schema が正本だと書いた。

- skill component の feedback_contract の criterion が、L4 の完了条件へ届くようにした。skill-brief schema は feedback_contract を持たないので、render-skill-brief.py が各 criterion の文言を brief の checklist 末尾へ足し (run-build-skill の --convert-brief がそれを completion に入れる)、check-build-handoff.py が全 criterion が checklist に載ったかを照らす。loop_scope・verify_by・max_iterations は inventory に残ると文書に書き、L4 が criteria-test を実行するとしていた記述を直した。あわせて run-plugin-dev-plan の description を、計画を立てる場面と build 中の discovered-task を還流する場面の 2 つに分け、後者の手順 (局面「外ループ帰路の受理 (E4)」と検証の DISCOVERED_INBOX 節) を足した。

- run-plugin-dev-plan の verdict は、この変更の後の全体を独立 reviewer がもう一度レビューした結果 (elegance・rubric とも PASS、指摘は low のみ) で作り直した。

## 0.1.47 — 2026-12-15

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.46 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.45 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.44 — 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 0.1.43 — 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 0.1.42 — 2026-12-13

- 7 層プロンプトを run-build-skill の生成から利用する経路を明記した。
- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 0.1.41 — 2026-12-13

- ゴールシーク契約の参照先を同梱文書へ統一した。
- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 0.1.40 — 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。
- 作成仕様へ渡す brief の参照を、作成の単一入口に合わせた。

## 0.1.39 — 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 0.1.38 — 2026-12-12

### Added

- P13 は Antigravity 向けの隔離導入に `--antigravity-home <tmp-agy-home>` を指定する。隔離対象の製品をカンマ区切りで明示し、Antigravity だけを選んだ計画にも照合手順を生成する。

### Fixed

- 隔離導入の検査メッセージとサンプル計画のリリース条項・タスクグラフを4製品の導入手順にそろえた。

## 0.1.37 — 2026-12-12

### Changed

- P13 の実環境導入は Antigravity を含む 4 製品を共通 installer の receipt で確認する。`--platform installed` は全製品を対象にした場合に使う。
- 隔離導入では一時ディレクトリへ導入できる対象製品を明示する。Antigravity のみが対象の計画には、隔離導入が対象外となる理由を記載する。

### Fixed

- installer が受け付ける製品との照合テストを 4 製品の定義に合わせ、サンプル計画のリリース条項とタスクグラフを更新した。
