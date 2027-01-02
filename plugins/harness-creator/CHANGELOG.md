# CHANGELOG

本ファイルは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に準拠し、`harness-creator` plugin (旧名 `skill-creator`) の変更履歴を記録する。設計書 33 章 `change-governance` に紐付き、SemVer に従う。

## [Unreleased]

- Python ヘッダー検査は、Git で管理するファイルと無視設定の対象外にある新規ファイルを基に、文書や設定からの起動先を共通の規則で照合し、未解決の参照を台帳に記録します。
- 検査台帳から CI の Python ヘッダー検査の範囲と、テスト用・同梱用ディレクトリの除外理由を確認できます。
- 公開フックに、必要な入力、委譲先、書き込み先を明記しました。CI がメタデータの必須項目を検査します。
- CI はプラグインとスキルのスクリプト、Python フックを自動で見つけて検査します。

- 配布検査、能力照合、依存グラフでは、退役日と処理が退役規約に合うフックだけを現役一覧から外します。
- Antigravity が改名前のフックを呼んだときも、現行の処理に転送します。Python フックを利用者の Python 環境から隔離し、配布パッケージに必要なライブラリを同梱します。

- 旧セッションとの互換のために残した退役フックは、配布検査で未登録のまま保持できる。現行のフックに再登録すると検査が失敗する。

- run-build-skill: `validate-intake-publish-ready.py` は、`notion-log.json` の `intake_sha256` が今の `intake.json` の SHA-256 と同じで、result と log の `published_input_sha256` が同じときだけ公開済みと見なす。公開した後に `intake.json` が変わったときや、SHA-256 を記録する前の証跡では止まり、同じページへの公開し直しを案内する。

- 2026-12-14 に main が取得した Claude Code の公式仕様キャッシュと取得履歴を取り込んだ。

- 完了契約形式の本文検査を配置検査と共有し、削除済みのコマンドとスキルへの Claude Code のリンクを整理した。

- 移行済みのプランは現在稼働する後継の実体を検査する。配布契約の参照とエージェント投影のずれも修正した。

- main が 2026-11-30 と 2026-12-07 に取得した Claude Code 公式仕様と取得履歴を取り込み、仕様索引と配布用の指紋を同期した。

## 1.4.111 — 2027-01-02

- 会議メモ (Markdown 1 本) の決定事項と宿題を、根拠の行番号つきの表にまとめる `run-meeting-notes-summarize` を追加した。担当者・期限の欠落は「未定」として要確認に列挙し、根拠の無い項目と既存ファイルへの上書きはスクリプトが止める。根拠は `L12`・`L20-21`・`L3, L5` の形だけを受け付け、要確認が無いときも `(なし)` と明記する。

## 1.4.110 — 2026-12-28

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.4.109 — 2026-12-21

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.4.108 — 2026-12-16

- rubric の緊急パッチに適用する CI の待機条件と、事後レビューの記録・否決時の手順を明確にした。猶予 0 日の理由の記録先、人が判定するルールの登録方法、合格点変更の提案と影響評価の書き方をそろえた。
- 監査の出力先と問題報告のコマンド、監査・作成・改善を無人で実行するときの許可の指定方法を明確にした。
- `assign-` で始まらないスキルの brief に `pair` があると、変換前に `$.pair` を示して止める。
- run-build-skill と run-skill-rubric-governance の content-review の verdict は、上の 3 件の改訂を remote の改訂と統合したあとの全体を独立 reviewer にレビューさせて出し直した (elegance・rubric とも PASS、指摘は low のみ)。

## 1.4.107 — 2026-12-14

- 独立レビューの起動引数とプレースホルダーを検査し、ルーブリック承認手順と配布時の参照先を揃えた。
- main 取り込み後の確定差分に合わせて、ローカル配布の指紋と各ホストのバージョンを同期した。

## 1.4.106 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.4.105 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.4.104 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.4.103 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.4.102 — 2026-12-13

- 同じスキルの成果物の写しが重なる場合は既存の key とパスを表示して拒否する。Codex の作業領域内に写しを保存する手順を追加した。
- 移行 brief を個別に検証して生成仕様へ変換する。評価スキルの相手を `pair` として生成物へ引き継ぐ。
- フィードバックのゴールシーク記録をスキル名付きの goal-spec と `original_goal` に揃えた。
- rubric 改正の発効後に猶予を置き、同じ提案の終了時に最終状態と承認の証跡を記録する手順を定めた。
- 無人実行の手順に Claude Code の指示の位置と Grok の HOME 隔離・許可の合流を反映し、Antigravity の許可の挙動は今回未確認と記録した。
- 移行した ref をモデルから読めるようにし、仮名の brief を構築前に止める。複数入力の出典と名前を同じ移行 session で扱う。
- rubric の猶予中は現行採点を維持して改正後の違反を警告に出す。巻き戻しと違反率の基準を提案の終了記録にそろえた。
- 旧版の入れ子の写しは差分の確認後に退避できる。写しの重なりは大文字小文字を区別せず検出する。
- フィードバックの goal-spec を共有 schema の形にそろえ、実行時に固定ゴールを照合する。外部変更を中止した preview は guard で閉じる。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。
- 移行した run の呼び出し可否を明示し、変換時に違反した欄の JSON パスを表示する。
- rubric ごとに猶予を直列化し、新規 rule の警告を採点と件数から外す。猶予終了後に再採点する。
- 成果物の写しを更新するときに確認済みの差分を照合し、パスの重なりは既存ファイルの実体で判定する。
- rubric の猶予中も緊急パッチを発効できるようにし、猶予終了時は現行版と緊急修正を保つ。終了日を実際の発効から数え、人による判定、severity、合格点の切り替え手順を定めた。
- content-review の digest と配布スキルの指紋から、除外後に中身が残らないディレクトリを外す。ローカルに空のディレクトリが残っていても、別の checkout と同じ値になる。
- 移行 brief の文字列が schema の最小文字数を下回ると、該当する JSON パスを示して変換を止める。
- 成果物のパスが未作成の場合は、大文字小文字の違いを含めて改訂の重複を安全側に判定する既存の挙動をテストで固定した。

## 1.4.101 — 2026-12-13

- 成果物の写しをスキルごとに分け、別の成果物で効果を観測してから知見を検証済みにする。
- 作成前の知見の検索は製品によらず 1 回行い、UserPromptSubmit が注入した候補も合わせて選ぶ。注入文が促す adopt は呼ばず、効果を見てから再利用を記録する。
- handoff が無い依頼の案内と、wrap の base・移行 brief の引き渡しを揃えた。
- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 1.4.100 — 2026-12-13

- 成果物の写しと差分から意図を読み、次の生成に知見を反映する経路と、生成スキルへ同梱できる配線を追加した。
- 実行中の選択と問い合わせの基準、初稿提示から改善範囲を選ぶ handoff の記録、移行 brief の受け渡しを整えた。
- 共有するゴールシークの schema 参照と、配布契約・評価材の参照を実体に合わせた。

## 1.4.99 — 2026-12-13

- `run-codex-plugin-install` に、並行作業で入った 1.4.86 の変更を取り込んだ。goal-seek の正本を `run-skill-feedback` へ移したことに合わせて、そこへのリンク 2 か所を直した。

## 1.4.98 — 2026-12-13

- after5 の完了検査・Grok の入口・予算の観測を較正の正本に反映した。
- 初稿の提示と承認の記録、配布の機械検査と独立判定の手順を現行の契約に合わせた。
- 移行 brief の変換手順、改名の巻き戻し手順、root の回帰検査と coverage 台帳の参照先を更新した。

## 1.4.97 — 2026-12-13

- 正本の「完了検査の回数と書き戻し」を製品表と出典の後ろへ移し、`run-build-skill` から回数の決まりと製品別の起動方法へ個別にリンクした。

## 1.4.96 — 2026-12-13

### ハーネスの較正と単一入口（2 周目の修正 3）

- Codex と Grok の完了検査の観測を反映し、起動し直す回数と評価対象の版を記す手順を正本へまとめた。監査では利用者の時間枠に合わせて報告・差分案・測定案を先に仕上げる。
- 出力先を指定した棚卸しは標準出力に要約を返し、入口・フック・MCP に文書で確認できる読み手を記す。較正 lint の固定予算候補から終了コード名を外した。
- 読み手ごとに異なる安全の境界は監査報告の不具合節で扱う。README の開発・配布案内を手順一覧に集約した。

## 1.4.95 — 2026-12-13

### ハーネスの較正と単一入口（2 周目の修正 2）

- 四製品の完了検査の起動順と引数を製品表に集約した。明示の監査は `modes.audit` から直接始め、成果物が揃ったところで完了検査を起動する。
- 棚卸しに入口の読込候補とフックの参照先を記録し、欠落は不具合候補に出す。固定予算の候補から、上限を示す名前を持たないトークン使用量を外した。
- 確度を指摘対象の直接証拠で判断する。古い型を撤去するときの置き換え、実装が監査範囲の外にある道具の変更、不具合の差分、聞き取りの相手を定めた。

## 1.4.94 — 2026-12-13

### ハーネス監査の修正

- 単一入口に三モードの出力契約と作業境界を戻し、監査報告の見本、未導入のキットの呼び出し方、製品別の完了検査を正本にそろえた。
- 棚卸しは英語の固定順、長い番号付き手順、上限名を持つ整数値、全ツール後のレビューを拾う。Python の予算は定義、参照、執行候補を見分けられるようにした。監査日時に時差を含め、報告が証拠から確度を判断する。
- 差分案を監査範囲内の指摘に絞り、旧ツールの撤去を伴う置き換えを定めた。計画上限の変更は測定案で扱い、較正の外にある不具合は別に報告する。
- セッション終了時の評価集計は、明示された保存先を使う場合を除き、集計元のリポジトリ自身でだけドラフトを書き込む。Antigravity の待機時の集計も同じ条件にそろえた。

## 1.4.93 — 2026-12-12

### ハーネスの較正と単一入口

- 監査・改善・作成を `run-build-skill` の三モードに集約した。Claude Code は `capability-build` から呼び出し、Codex・Antigravity・Grok も自製品の入口だけで同じ作業を進められる。無人実行の権限設定と、未導入のキットを直接読む例も追加した。
- 生成を共通仕様の `--spec` に統一した。既存の brief は先に作成仕様へ変換する。旧テンプレート・固定フェーズ・中間モデルレビューを撤去し、種別に合う機械検査と独立した最後の検査を使う。作成した成果物は四製品のプロジェクトやプラグインの形へ投影する。
- 計画の時間・トークン上限と暴走防止の上限を分け、対象製品の設定名を使って effort を示す。対象文面の元の言語と運用条件を保持し、作成時は指定言語を使う。
- 棚卸しと較正 lint が配置に依存せず指示・コード・設定・報告の手掛かりを拾う。監査可能な部位を正本の一表にまとめ、予算、重複する道具、無人報告について検証できる差分を出す。
- 対象をその場で読み、棚卸しからキット自身と出力先を除外する。監査の証拠・差分案・測定案は指定先に保存する。必要な承認、証拠の指紋、書込の範囲を定める既存の契約を維持する。
- モデルの観測を三モードの終了時に聞き取り、モデル変更時に前の監査と照合する。現役の診断・機械検査を利用する側へ寄せ、撤去した入口の参照を更新した。

## 1.4.86 — 2026-12-12

### Changed

- 導入スキルの「失敗時」で、`--check` の marketplace 未登録は照合前のエラーで未導入と判断し、一覧で対象が見つからない場合と同じ承認・導入手順に進むよう明記した。
- `verification failed` を受けて一覧を確認するとき、Claude Code はユーザースコープの項目で対象の有無と状態を確認するよう明記した。



## 1.4.85 — 2026-12-12

### Changed

- 導入スキルの「失敗時」に、`--check` で marketplace が未登録の場合の扱い、一覧での確認、未導入の場合に承認からやり直す手順を明記した。
- local clone route の終了状態の表で、`invalid` になる照合条件と `pending_user_gate` になる条件を実装に合わせた。

## 1.4.84 — 2026-12-12

### Changed

- 導入スキルの「失敗時」に、4 製品で照合が exit 3 になった場合の対処を追加した。未導入の確認と導入後の確認を分け、Antigravity の隔離先外エラーでは出力された導入先のパスを伝える。
- local clone route の終了状態の表に、照合で対象が一覧に無い場合も `invalid` (exit 3) になることを追記した。
- 導入スキルの「入力」に、Antigravity の隔離で `HOME` を変更する理由と、観測した挙動に基づくことを追記した。

## 1.4.83 — 2026-12-12

### Changed

- 導入スキルの Gotcha 4 で、Antigravity の版・digest の不一致は exit 1 (`stale_runtime`)、一覧に対象がない場合は exit 3 (`invalid`) と明記した。
- 配布スキルのゴールシークループに `antigravity` (2段目) を追加した。`--all --check` の出力には消える entry の名前が含まれないため、`--all --apply` 後に `git diff .agents/plugins/marketplace.json` で消えた entry を確認する手順を追記した。

## 1.4.82 — 2026-12-12

### Fixed

- Antigravity の一覧に対象プラグインが無ければ、`--check` と導入後の照合は exit 3 と `status=invalid` を返す。導入コマンドが完了していれば、そのプラグイン名を receipt に残す。

### Changed

- 導入スキルは、再照合で使う引数と隔離先の絶対パスを明記した。agy が隔離先の外に書いた可能性がある場合は、対象プラグインと既定の導入先を利用者に伝える。
- 配布スキルは、生成前の差分確認に `sync-plugin-platforms.py --check` を使い、生成後に parity audit を行う。全件の手順にも生成前の `--all --check` を加えた。

## 1.4.81 — 2026-12-12

### Added

- `install-local-plugins.py` と bundle 導入で `--antigravity-home <dir>` を指定できる。agy の呼び出しだけに隔離先の `HOME` を渡し、導入先がその外に出ていれば導入結果の照合を exit 3 で止める。

### Changed

- `run-codex-plugin-package` に全件の capability parity 検査と、Antigravity 向けの全件処理が失敗したときの再実行手順を記載した。導入の引き渡しはローカル clone の4製品と Git ref の Codex 単独に対応する。

### Fixed

- `run-codex-plugin-install` は経路ごとの receipt を照合し、Antigravity の有効化の保留を引き継ぐ。bundle と隔離先を含めて導入時の引数で再照合し、Grok の内容が変わった場合は再導入前に信頼を確認し直す。

## 1.4.80 — 2026-12-12

### Changed

- `run-codex-plugin-package` はプラグイン単独と全件の両方で Antigravity 用配布物まで生成・照合する。明示された導入依頼は 4 製品とも `run-codex-plugin-install` に引き渡し、Antigravity のローカル clone への導入には `--platform antigravity` を使う。
- `run-skill-create` と Antigravity の `/marketplace-register` の導入案内を共通の入口にそろえた。

### Fixed

- `run-codex-plugin-install` のローカル clone 手順へのリンクと 4 製品の表記を修正した。
- `install-bundle.sh --check` は導入状態とリポジトリ設定を照合する。設定の適用を省くため、照合だけでリポジトリ設定が変わる問題を解消した。

## 1.4.79 — 2026-12-12

### Changed

- `install-local-plugins.py` で Claude Code・Codex・Grok・Antigravity の導入と照合ができる。対象は `--plugin` で指定した 1 件、`--all` で全件、`--bundle` で名前付きの構成を選べる。
- `sync-plugin-platforms.py --all --antigravity` が、全 plugin の Antigravity 用配布物の生成と照合に対応した。
- `install-bundle.sh` 経由で入る Claude Code の plugin ID は `@skills` から `@harness-local` に変わった。別の目録から選択対象が導入済みの場合は、すべての製品への導入を始める前に競合 ID を表示して停止する。
- `agy` の無い環境では Antigravity の実機導入は未確認。厳格検証、導入、導入先の照合は偽の CLI を使うテストで確認した。

## 1.4.78 — 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- **`lint-harness-calibration.py`**: HC-09 の強調語検出で「解決して」「判決して」などの誤警告を解消し、副詞の「決して」の検出を回帰テストで確認するようにした。
- **run-skill-rubric-governance**: 承認から猶予を経て発効する流れ、削除提案の適用時点、編集 hook で停止した際の再開条件を明記した。CI ゲートがある場合に取得済みの承認を成果物として記録する条件も明記した。
- **`lint-skill-runtime-profiles.py`**: 本文と宣言がそろった `assign-blueprint-fidelity-evaluator`、`run-extract-blueprint`、`run-intake-revise`、`run-notion-intake-publish`、`run-skill-intake` の 5 件を `IMPLICIT_POLICY_BASELINE` から削除し、通常の検査対象に戻した。

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **4 製品の読み替え**: [共有契約](skills/ref-cross-platform-runtime/references/runtime-portability.md) に plugin root と project root の解決方法をまとめた。worker と評価役の起動方法は [正本の製品別対応表](references/harness-calibration-canon.md#製品別の設定と配置) を参照する。
- **`scripts/extract-plugin-root.py` 0.3.0**: `.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。repo の正本と全 plugin の写し 46 本を同じ内容にした (`lint-vendored-ssot`)。test に Antigravity だけの配布物の例を足した。
- **`scripts/notion_config.py` (正本) と写し 24 本**: plugin の名前を `.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` の `plugin.json` のどれからでも読む。これまで Claude Code の manifest だけを読んでいたので、Codex・Antigravity・Grok だけを入れた環境では設定の置き場が skill の dir へ落ちていた。test を足した。
- **自己採点の rubric を消した**: `references/quality-rubric.md` を消した (skill-intake の同名の写しも)。本文自身が「approver の代わりにしない」と書く確認の段で、独立評価と同じ観点を前に 1 度多く見ていた。agent は完了チェックリストを 1 回当てる形に寄せた。
- **run-skill-rubric-governance の記録を台帳 1 本にした**: どの手順も書いていなかったフェーズ別の記録 (`log/<phase>.jsonl`)・`schemas/output.schema.json`・発効のときの `eval-log/rubric-versions.md` への追記の約束を消し、記録は発効の台帳 `log/governance-log.jsonl` だけにした。巻き戻しの計画が読む版の一覧は、巻き戻しを考える時点で手で書くと書いた。`governance-params.json` は repo に無く、`.example` を写して作ると書いた。
- **同じ名前の `lint-rubric-violation.py` 2 本**: 改名はせず (改名は被覆の記録の再レビューが要る)、SKILL.md で path と役割 (skill-governance-lint の時系列の招集判定と、この skill の rule 別の件数) を書き分けた。
- **run-build-skill のひな形**: `agent-team`・`orchestrator` の template は、書くファイルの持ち主を hook で確かめる前提をやめ、ブリーフで teammate ごとに書くファイルを割り振る形にした。`build-steps.md` も合わせた。持ち主を確かめていた repo の hook (`hook-check-file-ownership` ほか、効いていなかった 5 本) は消した。
- **`wrap-git-commit-safe` の preflight (動きが変わる)**: 効いていなかった警告を消した (exit 0 の stdout はモデルに届かず、`decision: warn` は PreToolUse の値に無い)。止める 2 つ (秘密情報の scan と保護ブランチへの force push) は残し、押し先が読めない force push は Claude Code の `permissionDecision: "ask"` で利用者に確かめる。Antigravity の `git_guard` (`scripts/manage-antigravity-hooks.py`) もこの ask を読み、読めない出力は deny にする。Codex の hook は ask を扱わないので、Codex では押し先が読めない force push は確認なしで通る。
- **`scripts/build-hook-registry.py`**: Codex で `$skill` から起動したときの companion の hook が生成から落ちないよう条件を直し、test を足した。
- **`skills/run-elegant-review/scripts/sync-content-review-sha.py`**: `skill_dir_digest` の無い verdict は付け替えを拒むようにした。repo の `scripts/lint-content-review.py` も digest の無い verdict を違反として数える (SKILL.md の外の references や scripts の変更を見逃さないため)。
- **`scripts/antigravity-hook-bridge.py`**: 実行ビットを付けた (`validate-plugin-packages` が止まっていた)。
- **test**: `tests/test_sync_plugin_platforms.py` の hook を持つ plugin の一覧から guide-doc-generator を外した (hook を消したため)。
- **README**: 4 製品への入れ方と製品の違いの表を写さず、repo の README「Part 1: 導入」と harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` を指す形にした。

### Added (2026-12-11 全 plugin の Antigravity 版を組み立てる)

- **build-antigravity-plugin の投影**: `agents/*.md` を Antigravity のカスタムエージェントへ、`commands/*.md` を入口スキルへ、生成が Claude Code の定義から写すようにした。手で書いた `.antigravity-plugin/agents/`・`skills/` があればそちらを使う。これまで agent・command を持つ plugin は手書きの定義が無いと exit 3 で止まり、16 plugin が Antigravity で使えなかった。
- **SKILL.md の 24,000 バイト**: 本文が超えたときは、生成が `## ` 見出しで切って後ろの節を `SKILL-continued.md` へ移し、SKILL.md の末尾に案内を残す。ソースの SKILL.md は書き換えないので、正本は 1 つのまま、内容レビューの sha も変わらない (13 skill が該当)。
- **配布物の範囲**: ソースが git の中にあるときは、git が管理しているか ignore されていないファイルだけを配るようにした (1 段目の `sync-plugin-platforms` と同じ範囲)。`vendor/node_modules` や `.claude/handoff` のような手元だけのファイルが配布物に入り、digest が手元と CI でずれていた。
- **`scripts/antigravity-hook-bridge.py`**: Claude Code 用の hook を Antigravity から呼ぶ汎用の橋渡し。payload と結果を両製品の形に直す。PreToolUse は失敗したときに deny、PostToolUse の通知は会話ごとに貯めて次の呼び出しの前に渡す。`hooks.json` が使うときだけ配布物に入る。12 plugin の `.antigravity-plugin/hooks.json` はこれを使う。テストは `tests/test_antigravity_hook_bridge.py`。
- **creator の小型版**: `--creator` の配布物に `sync-codex-agents.py` と橋渡しを入れた (agent の投影が読み込む)。

### Changed (2026-12-11 Antigravity の CI を全 plugin で止める形にする)

- **governance-check.yml**: Antigravity の段から、宣言の無い plugin の exit 3 を飛ばして summary に書く分岐を外し、全 plugin を `--apply` と `--check` で組み立てる。全 plugin が組み立てられるようになったので、飛ばす経路は不具合を隠すだけになった。
- **`references/antigravity-packaging.md`**: 投影・SKILL の分割・配布物の範囲・hook の橋渡し (対応するイベントと、写せないイベント) を書き、CI の説明を新しい段に合わせた。

### Fixed (2026-12-11 再評価で出た low の指摘と、CI とローカルの差を直す)

- **validate-mcp-route**: plugin の中を歩くときに gitignore 済みのものを外すようにした (`git ls-files --others --ignored --exclude-standard --directory`)。bundle を作る `services/plugin-mcp/scripts/build-bundles.ts` も同じ外し方にした。clean checkout の CI には無いファイルを数えて、ローカルでだけ経路の検査と bundle がずれていた。git の外ではこれまでどおり全部を数える。
- **CI の当て方**: `governance-check.yml` を、どの base への PR でも、どのブランチへの push でも、手動でも走るようにし、比べる base を `origin/${GITHUB_BASE_REF:-main}` にした。Claude Code・Codex・Grok 向けの投影を `sync-plugin-platforms.py` で確かめる段を足し、Antigravity の段は全 plugin を回して、宣言の無い plugin も exit 3 の理由を job summary に書く。`harness-creator-kit-ci.yml` の push に `feat/**` を足した。`references/antigravity-packaging.md` の CI の説明をこれに合わせた。
- **run-codex-plugin-install**: argument-hint から `installed` を外した。helper の既定の `installed` は実行の時点で PATH を見るので、preview の argv から入れる製品が読めない。ユーザーが挙げた製品か PATH にある CLI を preview の前に決めて渡し、挙げた製品の CLI が無ければ preview の前にそう伝える、と入力の節に書いた。
- **run-codex-plugin-package**: `--all` は Antigravity 向けを作らないので、`--all` の handoff に、plugin ごとに `--plugin plugins/<name> --antigravity` の `--apply` と `--check` を回すという次の手を書くようにした。
- **run-migrate-audit**: レビューの局面に、誤分類を直すこと、`obsolete-candidate:` と `connector-candidate:` の印、強調語で縛っている always-on の書き直しの提案、`summary.kept_in_claude_md` を減らすことを並べた。`rationale` の書き方 (audit.py の `matched: ...` / `default fallback` を残し、印を先頭に、書き直しの提案は手がかりの後に、1 行で) を Gotcha に書いた。
- **run-skill-rubric-governance**: `solo_operator_mode` のあいだは major を承認しないが、下書きは置いてよいと書いた。版の同期で `upstream_version_pin` も L0 の `rubric_version` に合わせ、`check-rubric-sync.py` はこれを見ないので手で確かめると書いた。
- **run-build-skill の low 6 件**: orchestrator template の周回上限を `loop_bounds.content_review_inner_reeval` と名指しした (frontmatter に `feedback_contract` が無く、`feedback_contract.max_iterations` を指しても数が引けなかった)。build-steps.md の Gotchas から数の目安を外して Key Rules とそろえ、`native-surface-operations.md` を plugin root への相対リンクにし、存在しない「build 完了契約」§ を「配置先」§ に直した。agent-team template は分け方の記録先を `eval-log/<skill>-progress.json` または利用者への応答と名指しした。render-combinators.py が task-graph のときに注入する文から「必ず」と太字を外した。
- **run-skill-live-trial / run-build-skill**: `goal-seek-loop.schema.json` の `handed_off` を、max_loops 到達だけでなく、実行に要るものが無く周回を始められないときの差し戻しも含む意味にした。live-trial の「未実施の出口」に、progress.json がまだ無いときの作り方を書いた。poll の既定の打切り秒が `convergence-policy.json` の `loop_bounds.trial_acceptance` と揃っていることを `tests/test_live_trial_poll_bounds_match_policy.py` で確かめる。

### Fixed (2026-12-11 ローカルで CI を再現したときだけ落ちる差を消す)

- **lint-ssot-duplication**: `--plugin-dir` で集めたファイルから gitignore 済みのもの (hook が書く `.claude/handoff/` の session handoff など) を `git check-ignore` で外すようにした。clean checkout の CI には無いファイルなので、数えると `scripts/run-ci-checks.sh` でだけ `--strict` が DUP-PASSAGE で落ちていた。git が無いときと repo の外では従来どおり全件を見る。

### Fixed (2026-12-11 内容レビューで FAIL だった skill を直す)

- **wrap-git-commit-safe**: 決定論の scan と commit を Pre-choice 節へ移した。accept-as-is の経路にも `pre-commit-secret-scan.py` を通らない commit が残らず、LLM の目視で guard を済ませる余地を消した。空の index (`git diff --cached --quiet` が exit 0 で `--allow-empty` が無い) は commit せず `skipped` を返す局面も足した。scan の path は repository root からの相対をやめ、本文と allowed-tools の両方を `${CLAUDE_SKILL_DIR}` にそろえた (Claude Code が両方を同じ path に置き換える。Codex・Grok・Antigravity ではこの `SKILL.md` の dir に読み替える)。scan のファイルを開けず python3 が findings の JSON 無しに exit 2 で止まったときは `aborted-scan-error` と書いた。
- **run-skill-create**: Step 4a.7 の Antigravity の結果 (配布先 `antigravity.path`・`native_validation.status`、exit 3 のときの blocked の理由) を完了レポートの `antigravity_distribution` に載せるようにし、出力一覧と CL-13 に置き場所を足した。`not-run` の扱いと `agy plugin install` の案内は配布の正本を参照する。blocked として扱う exit 3 の範囲を定義の不足と `agy` の厳格検証が通らないことの両方に広げて manifest とそろえ、manifest の 4a.7 の comment は Key Rule 6 を正本として指す形に置き換えた。Gate 2 のテンプレートに承認後の 4a.7 の書き込みを出し、`goal_seek.max_loops: 5` が数える周回を Gate の差戻しや `feedback_contract.max_iterations` と分けて書いた。
- **run-elegant-review**: ハーネス較正の正本からの外れは `condition_signal: smell` で出し `condition` を付けないと R2 に値で書き、3 レーンの分類と gate の結果が割れないようにした。Codex CLI が無いときの扱いを `workflow-manifest.json` の `delegate_codex_criteria` に `skip_when`・`fallback` として入れ、SKILL.md の B5 は manifest を正本として参照する形に置き換えた。委譲を見送った記録は `review-<scope_mode>.md` の散文に書き、未達を数える `open_issues` と分けた。
- **run-migrate-audit**: always-on の書き直しと `obsolete-candidate:` の削除は `rationale` で提案するだけで、入力の CLAUDE.md は書き換えないと非責務と分類規則に書いた。`obsolete-candidate:` を付けた section は削除の提案なので `summary.kept_in_claude_md` に数えないと、完了チェックリスト・Gotcha・出力 schema の説明にそろえて書いた (`audit.py` は印を見ずに always-on を全部数えるので、レビューで付けた数だけ引く)。
- **run-skill-rubric-governance**: 提案 md の `draft` を `kind` で 2 つに分け、手書きの改正案 (`kind: rubric-update-proposal`) も `templates/proposal.json` を埋めてから `diff-rubric-impact.py` に渡すと書いた。発効の手順に、改正した rule を直書きしている採点コードとその test を同じ commit で追従させる段を足した (`check-rubric-sync.py` は 2 つの rubric.json しか比べない)。承認の項目に、major は Approver 2 名以上、`solo_operator_mode` が有効なあいだは major を起票しない、を足した。
- **PD-002 改正の下書き (`proposals/2026-12-11-pd002-emphasis-words.md`)**: 「rubric と採点コードを別々に変えると `check-rubric-sync.py` が食い違いを出す」という誤った記述を直し、L2 の版の追従と採点コードの test を足した。reviewers 表に 2 人目の approver の行を「未定・未着手」で足した。承認はまだ誰も記録していない。
- **run-skill-live-trial**: claude・codex のどちらの CLI も無い環境の「未実施の出口」を決めた。verdict を作らず (`environment.runtime` は claude か codex しか取れないため)、進行の JSON の `open_issues` に理由を書いて `handed_off` で終える。task.md に書く上限の秒数を、poll が実際に打ち切る実効値 (`HARD_CAP` と scenario の `max_wall_clock_s` の小さい方) にした。
- **run-codex-plugin-install**: 信頼の境界を Purpose の 1 段落にまとめた。Claude Code・Codex の hook trust はユーザーが確かめるまで残し、Grok はユーザーが信頼すると答えたときだけ `--trust-grok` で入れる。入れる製品は preview の前に決めて `--platform` に並べ、preview と承認する範囲に Grok への導入・信頼・入れ直しの副作用を出す。Grok を信頼しないときは grok を外して成功まで進める。Antigravity だけの環境の案内と、Grok の `stale_runtime` は版を上げずに直ることを足した。
- **run-codex-plugin-package**: 4 製品へ配る入口として、1 段目 (Claude Code・Codex・Grok) と 2 段目 (Antigravity、単体指定だけ) を本文・prompt・手順・workflow で書き分けた。workflow に `antigravity` phase を置き、exit 3 は `blocked` として記録して先へ進む。symlink の規則を「plugin の中を指すものも 0 件」に改め、agent の frontmatter の `hooks`・`mcpServers`・`permissionMode` の Gotcha と、parity audit の `--repo-root` を足した。

### Removed (2026-12-11 使われていない経路と足場を消し、正本を 1 つにする)

- **旧 sync 経路**: repo の `scripts/sync-skills-to-claude.sh` と Makefile の `sync`・`sync-check` を消した。native 投影の正本は C01 の `scripts/sync-native-surfaces.py` (`make native-surfaces`・`make native-surfaces-check`) だけにした。旧 script は project で有効でない plugin にも symlink を作ろうとしていた。pre-commit は旧 sync の代わりに C01 の `--check` を書き込みなしで当てる。
- **文書の手順**: `references/native-surface-operations.md`・`references/capability-build-runtime-contract.md`・`skills/run-build-skill/references/build-steps.md` の symlink 手順を `make native-surfaces` に置き換えた。
- **`scripts/antigravity-hooks.py` を `scripts/manage-antigravity-hooks.py` に改名**: script 名の動詞の規則 (`lint-script-naming`) に合わせた。`.antigravity-plugin/hooks.json` と `source-contracts.json` を新しい名前にした。
- **テスト**: `tests/test_record_task_graph_knowledge.py` に文字列として残っていた、退役済みの symlink・settings ゲートのテスト群を消した。
- **installer の一式**: repo の `installers/install.sh`・`install.ps1`・`uninstall.sh`・`manifest.json`・`migrate-from-project.sh`・`harness-creator-kit/README.md`・`bootstrap/` を消した。macOS では OS の判定 (`mac`) が manifest の `requirements.os` に無いので止まり、配る元の `installers/skills`・`scripts`・`agents`・`config` も無く、どの OS でも動いていなかった。配布は `plugins/<plugin>/` の plugin package と `/plugin install` だけにした。設計書の 22・23・24・25・28・32・33 章、設計書の README、`マルチ企業展開/README.md` を、plugin package を正本とする書き方に置き換えた。`installers/harness-creator-kit/CONVENTIONS.md` は script 規約の写しとして残す (`test_root__lint_script_naming.py` が読む)。
- **`scripts/build-antigravity-plugin.py --skill`**: 単体スキルを Antigravity 向けに包む入口を消した。スキル 1 件でも同名のプラグインにまとめて `--plugin` で出力する。入口は `--creator` と `--plugin` の 2 つになった。
- **設計書の相対リンク**: `doc/` を `installers/doc/` へ移したときに 1 段ずれた相対リンクを、`system-briefing-book-設計ノート.md`・`x-longpost-creator-設計ノート.md`・`notion-schema/README.md` で直した。`参考Skill/` の下は別 project からの写しで、移す前から切れていたので触っていない。

### Fixed (2026-12-11 重いゴールシークの起動条件と、Antigravity 配布の依存 plugin の探し方)

- **`goal_seek.activation_state`**: fork しない、または `max_loops` が 2 以上のゴールシークを持つ entrypoint 11 本に、ループを始める状態を書いた。値は `workflow-manifest.json` の `phase_activation` から決まる (`run-skill-create` は `gate_review_started`、ほかの 10 本は `semantic_evaluator_started`)。`scripts/lint-entrypoint-artifact-first.py` が、成果物を先に渡す entrypoint の重いループにこの key を求めている。
- **`scripts/build-antigravity-plugin.py`**: 依存 plugin `skill-governance-adapters` を `<source>/..` の兄弟 dir から探すのをやめ、同梱の `extract-plugin-root.py` の `resolve()` で探すようにした。install 先の cache では dir 名が version になり、兄弟 dir の名前で探すと見つからなかった。manifest の `name` で照合する。
- **hook の入口の数え方**: `scripts/audit-capability-parity.py` と PKG-006 (`skills/assign-plugin-package-evaluator/scripts/validate-plugin-package.py`) は、`hooks/` 直下の `*.py`・`*.sh` に加えて、`hooks.json` が `PLUGIN_ROOT` の path で直接呼ぶ `hooks/` の外の script も hook の入口として数える。`skill-governance-adapters` は guard を `scripts/` から直接呼ぶ形にして symlink を消した。それ以来、配線された入口を「hooks.json に無い」と誤って報告していた。
- **`scripts/sync-plugin-platforms.py` の symlink 検査**: 見る範囲を配布物 (`git ls-files --cached --others --exclude-standard`。git の外では `.build`・`node_modules` などを除いた全部) に絞った。plugin の木の全部を見ていたので、ignore された `vendor/node_modules/.bin` の symlink で `--all --check` が止まっていた。数え方は `scripts/build-plugin-release.py` の配布物の集合と同じにした。
- **`run-goal-seek`**: 本文の `Skill(run-goal-seek)` を「この skill」に書き換えた。`lint-dependency-direction` が自分への依存 (循環) として数えていた。
- **`run-skill-rubric-governance`**: 設計書 26・27・28 章の path を `installers/doc/` の下に直した。
- **`scripts/lint-harness-calibration.py`**: 実行ビットを付けた。

## 1.4.77 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 1.4.78 までの変更は 1.4.78 の節にまとめて書いた。

## 1.4.76 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 1.4.78 までの変更は 1.4.78 の節にまとめて書いた。

## 1.4.75 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 1.4.78 までの変更は 1.4.78 の節にまとめて書いた。

## 1.4.74 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 1.4.78 までの変更は 1.4.78 の節にまとめて書いた。

## 1.4.73 — 2026-12-11

- リリース生成器による配布版の採番を記録した。

## 1.4.72 — 2026-12-11

- リリース生成器による配布版の採番を記録した。

## 1.4.71 — 2026-11-23

- リリース生成器による配布版の採番を記録した。

## 1.4.70 — 2026-11-16

- リリース生成器による配布版の採番を記録した。

## 1.4.69 — 2026-11-16

- リリース生成器による配布版の採番を記録した。

## 1.4.68 — 2026-11-16

- リリース生成器による配布版の採番を記録した。

## 1.4.67 — 2026-11-16

- リリース生成器による配布版の採番を記録した。

## 1.4.66 — 2026-11-16

- リリース生成器による配布版の採番を記録した。

## 1.4.65 — 2026-11-14

- live-trial verdict の陳腐化 (stale-sha) を既定で「要再実走」の WARN にした。CI では実走できず、hooks や依存 manifest の変更で verdict が一斉に古くなり、手元の再実走ループが十数時間に及んでいたため。schema 不適合・FAIL・降格は従来どおり FAIL。release 前や定期の再取得では `--enforce` か `LIVE_TRIAL_ENFORCE_FRESHNESS=1` で FAIL に戻せる。判断の正本は `live-trial-verdict.py` の `freshness_enforced`。
- run-skill-live-trial の poll の待ち方を、poll を呼ぶ orchestrator の実行環境ごとに決めた (trial の `--runtime` とは別。poll は Claude trial 専用)。Claude Code は背景実行で1回起動して終了通知を待ち、Codex は `write_stdin` の空 poll を長い yield で待つ。短い yield の連打や自作の監視ループで orchestrator が何度も起き、文脈を読み直すのをやめさせる。
- 初稿診断の evaluator に、利用者の初回依頼原文を `intent_anchor` として渡すようにした。brief に `user_request_verbatim` を足し、`build-improvement-gate.py --user-request-file` → launch request → R5 prompt の順に原文を運ぶ。evaluator は当初目的を成果物の自己申告から推測せず、原文の依頼を満たすかを先に判定する。原文なしで claim すると gate が WARN を出す (互換のため止めない)。`user_request_verbatim` は要件の出典なので、RTM (`validate-build-trace.py`) の被覆宣言の対象から外した。
- 構成を簡素化し、既定の流れで使われていない資産 (記録用 md・未使用 schema/script・旧名 eval-log 等 14 件) を削除した。
- 常時発火 hook を 5 本に減らした。出力が表示されない review queue / Stop 通知 (content-review-queue・elegant-review-trigger・check-review-trigger.py)、毎ターン keyword で参照を差し込む ref-task-context-map preload、CI の版数 parity と重複する run-skill-update-notifier (skill ごと)、noop しか記録していない SessionStart auto-sync を削除した。content-review の強制は従来どおり CI / pre-push の lint-content-review。
- run-skill-create の評価を build の初稿診断に一本化した。4b/5/6 を既定から外し、C1-C4 は receipt を転記、P0 lint は build の lint receipt を再利用、`--fast` を削除、governance は rubric 変更時だけ明示起動。
- improvement executor を 1 体に統合した (`selected_finding_ids`/`max_rounds`/`output_contract`)。`/skill-improve` は dry-run→選択→1 worker の 7 手順。
- feedback-deploy (Step 11.5) を content-review の前提から外した。
- content-review の指摘を当てた直後に限り、2 本の verdict の SKILL.md sha を結び直す `sync-content-review-sha.py` を追加した。指摘を当てるたびに全文を再レビューしていたループを断つため。両 verdict が PASS で、記録 sha が編集前の sha と一致し、指定した指摘 id が実在して未使用のときだけ結び直し、`sha_rebinds[]` に記録を残す。それ以外の編集は従来どおり再レビューが要る。`lint-content-review.py` は変えていない。
- run-skill-create 独自の build-trace / findings schema を削除し、build の `skill-build-trace.schema.json` に一本化した (build の lint receipt 再利用は `skill_name` の一致を必須にした)。handoff schema は Gate (1 / 2.5 / 2) の approver を `user` に限り、`solo_operator_auto` を廃止した。`system_auto` は Gate の無い step 通過だけに使える。
- run-elegant-review の findings schema に issue の `id` を足し、`/skill-improve` の選択と executor の `selected_finding_ids` を同じ値で結ぶようにした。
- run-build-skill Step 4 の description lint を、生成した skill だけに絞った (`lint-skill-description.py --skill`)。同じ plugin の既存 skill に違反があっても新規 build は止まらない。
- build の lint receipt を、生成した skill ディレクトリ全体の内容に結び付けた。lint-skill-tree や `validate-build-plan --check` は SKILL.md 以外も見るので、digest も SKILL.md だけでなくディレクトリ全体 (`directory_content_sha256`、`__pycache__` と `.DS_Store` は除く) から取る。build は Step 3.5 で trace の `reproducibility_gates.lint` を `N/A` と書き、Step 4 の lint が全部 exit 0 になってから `PASS` と `lint_target_sha256` に書き換える (lint を走らせる前に PASS を書く自己申告をやめた)。run-skill-create は今の digest と一致するときだけ receipt を再利用し、一致しなければ build へ戻さず、receipt が覆う lint だけをその場で再実行する。その再実行が 1 本でも fail なら止めて利用者に提示する。
- `validate-build-trace.py` が、`lint_target_sha256` が 64 桁の小文字 hex でない trace を拒否するようにした。形の崩れた値は照合を必ず外し、黙って再実行に回ってしまうため。値の無い旧 trace は再利用されないだけなので通す。
- run-skill-create に `--brief-path` で持ち込んだ brief に `user_request_verbatim` が無いとき、Gate 1 でその旨を利用者に示すようにした。
- run-skill-elicit の brief を schema と validator に揃えた。trigger_conditions はちょうど 2 個 (validate-frontmatter と lint-skill-description が 3 個以上を落とすため)。goal / purpose_background / checklist (prefix が run・wrap・assign・delegate のとき) と responsibilities (kind が run・assign のとき) の条件付き必須を本文に書いた。`user_request_verbatim` を要約せずに原文のまま入れ、個人特定情報と secret (token・password・API key) だけ伏字にする。必須フィールド数の記述を 14 に直し、allowed-tools に `Bash(python3 *)` と `Bash(mkdir *)` を足した。
- run-build-skill が、brief の `with_subagent_hint` / `with_hooks` を見て `agent-teams` / `subagent-hook-integration` の category を必ず読むようにした (elicit が立てたフラグの受け手が無かった)。
- run-build-skill の draft では、利用者への提示 (Step 12.45) が feedback-deploy を待って合流し、配備結果を現物と一緒に見せるようにした。content-review は従来どおり配備を待たない。Step 7 の subagent は対象 plugin の `agents/` へ書き、`.claude/agents/` への反映は C01 に任せる。局面カタログの Step 番号と manifest の `step` が別の番号であることを明記した。
- run-skill-create の残りを片付けた。完了レポートに release 検証の続け方 (`--mode=update --stage release`) を 1 行添える。Gate 2.5 (manifest-register) にも handoff を宣言する。handoff の `next_phase` は完了時に null と決めた。参照章のリストを 05/06/07/13/23/25 に揃えた。`### ゴールシーク配線` を持たない理由を本文に書いた。
- content-review verdict schema の `hook_trigger` の例から、廃止した Claude Code hook の経路 (PostToolUse / Stop) を外した。設計書 25 章が削除済みの agent 名を指していたのを直した。
- run-skill-create の完了レポートに `build_stage` と `deferred_to_release` を載せる。create は build に `--stage` を渡さないので build は draft で動き、release 用の検証は後回しになる。その件数と id を隠さない。frontmatter の `pair: assign-skill-design-evaluator` は、create が evaluator を起動しなくなったので外した。
- gate-templates.md の確認項目の数え方を実数 (検証1-5 + Layering Review で 9 項目) に合わせ、拒否の閾値を質問文と同じ「1 つでも NG なら拒否 (当てはまらない項目は理由付き N/A)」に揃えた。出典の無い「3 項目以上」をやめた。
- capability-build-runtime-contract に runtime-evidence-ledger の書き手を明記した。install / enable / trust / new-session / uninstall / PR のような利用者が行う runtime node を保留するときだけ、dispatcher が書く。書かないと TG-C08 が保留を受け付けない。resource-map の consumed_by から、この契約を読まない run-build-skill を外した。
- run-skill-live-trial の Codex poll は、yield の上限値を断定せず「tool 定義が許す範囲で大きく」と書き、値は例示にした (上限は Codex の版で変わる)。
- render-findings-score.py の BD-003 が、frontmatter の閉じ `---` 直後の改行を本文 1 行として数え、300 行ちょうどの本文を 301 行として落としていたのを直した。
- どの step からも呼ばれていなかった `resolve-brief-to-category.py` を削除し、schema・elicit 本文・lint の除外リストからの言及も消した。

## 1.4.64 — 2026-11-09

- リリース生成器による配布版の採番を記録した。

## 1.4.63 — 2026-11-03

- live-trial の STALL は不合格の FAIL のままにし、BLOCKED へ昇格しない手順へ本文を合わせた。
- poll exit 3 の状態破損と token 計測不能を、tmux 不在とは別の原因文として記録する。

## 1.4.62 — 2026-11-03

- live-trial の受入証跡と verdict 検査を、現行の挙動閉包へ合わせた。

## 1.4.61 — 2026-11-02

- Codexの実監査をactor書込外の原ログと台帳へ結び、専用consumerによる再検証へ対応。
- 公開snapshotの内部リンク変換と、原データ・失敗先・実行時計を保持した別公開先への再収集を追加。
- 不要なスキル一覧を試行単位で除外する任意設定を追加。必要なsource・検査・予算・ユーザー設定は維持。

## 1.4.60 — 2026-11-02

- リリース生成器による配布版の採番を記録した。

## 1.4.59 — 2026-11-02

- リリース生成器による配布版の採番を記録した。

## 1.4.58 — 2026-11-02

- リリース生成器による配布版の採番を記録した。

## 1.4.57 — 2026-11-02

- 実カタログの修飾名 `plugin:skill` でCodex nativeを起動し、別namespace・未宣言依存・source対応表の改変を拒否する。controllerの対応表を起動前に固定し、移設後も元pathとsource bytesを照合する。
- 原ログを行単位で読み、子session探索を実走の日付・開始時刻へ限定してmetadataを有限cacheする。過去の全履歴本文を繰り返し読み込んでいた遅延を修正。
- 実測の経過時間を維持したままpoll-stateの共通整数形式へ接続する。初回に正規適用へ至らなかった試行はBLOCKEDとして保持。

## 1.4.56 — 2026-11-02

- 明示選択のCodex native実走を追加。実skill適用・全文Read・親子session・モデル・累積usageを原rolloutから検査し、Claude形式への変換を行わない。
- runtime別の閉包と再利用判定を導入し、既存Claudeの証拠・既定動作を維持。成果物提示後の実user選択と、宣言済み複数operationの実user turnを分けて記録する。
- actorのworkspaceとsource/private証拠を分離し、時間・token予算・独立goal評価・scoped cleanupを共通の受入条件へ接続。未確認のnative hookを必要とする試行は合格にしない。

## 1.4.55 — 2026-11-02

- live trial起動時のClaude CLIを呼出し元で解決した実行可能な絶対pathへ固定し、tmux内で旧CLIへ切り替わる問題を修正。必要なCLIを `--claude-executable` で明示できる。
- 既知の初回確認画面の番号付き/無番号形式を厳密に識別し、選択状態を再確認してから一度だけ進める。未知gate・前面shell・不一致では停止・回収し、診断を保存する。権限・設定の範囲と証跡の受入基準は維持。

## 1.4.54 — 2026-11-02

- JSON形式のplugin-composition.yamlを既存の構造検査へ接続し、破損・型不正を拒否する。最上位の版だけを変更し、整形と入れ子の値を保持する。
- manifest集合に基づく監査とplatform同期の動的照合を保持し、feedback非搭載pluginの免除条件を検証する。


## 以前の未採番記録（2026-11-26〜12-11）

### Changed (2026-12-11 ハーネスの較正の正本を作り、4 製品でも 1 製品だけでも使えるようにする)

「モデルがもう要らない古い足場を外す」という考え方を、harness-creator が作るハーネスと、harness-creator 自身の評価・改善に当てた。Grok を 4 製品目として扱い、利用者が 1 製品しか入れていなくても作成・評価・配布が最後まで進むようにした。

- **較正の正本 `references/harness-calibration-canon.md` (新規)**: 4 つの分類 (外す・製品ごとに設定し直す・測って残す・モデルが知りえない事実と安全の層を残す)、当初の較正規則、6 つの領域の推奨、ループ節の資源の条件、製品別の対応表 (Claude Code・Codex・Antigravity・Grok)、当て方と測り方を 1 か所に置いた。決定論の検査 `scripts/lint-harness-calibration.py` を `references/lint-matrix.json` に `harness-calibration` (build-preflight・ci) として載せ、`run-build-skill` の Step 4 と `harness-creator-kit-ci.yml` から当てる。止めるのは error (HC-01・HC-02・HC-03・HC-06・HC-10、境界の語が近ければ warn) だけで、強調語は warn か keep。アンチパターンを禁じる文と、その無駄を言う譲歩の文は指摘しない。
- **生成テンプレート**: `agent-team` の役割の固定と強調語をやめ、文脈で teammate を分ける形にした。`with-subagent`・`orchestrator`・`hook-skeleton`・`hook-integrated`・`workflow-skeleton` の「必ず」を理由の文に書き換え、重複していた最大反復回数の節を消した。資源の条件は新しい節にせず、ゴールシークループの節に `render-frontmatter.py` の `_generated_resource_policy()` から入れる。
- **Grok を 4 製品目に**: 「3 製品」の記述を置き換えた。Grok の検査と導入 (`grok plugin validate`・`grok plugin install --trust`) と、Grok のプラグインのエージェントの制約は `references/antigravity-packaging.md` を正本にした。`plugin.json` 3 つの description に Grok を入れた。
- **4 製品への配布を既定に (動きが変わる)**: `/capability-build`・`/plugin-compose`・`/run-skill-create`・`/run-codex-plugin-package` から `--antigravity` を消し、指定なしで 4 製品向けに出力するようにした。Antigravity 向けの定義が足りないプラグインは、ほかの 3 製品向けを出力したうえで不足する部品を報告する。スキル 1 件でも同名のプラグインにまとめて同じ手順で配る。
- **導入スクリプト (動きが変わる)**: `scripts/install-local-plugins.py` を Claude Code・Codex・Grok に対応させた。`--platform` の既定は `installed` で、PATH に CLI がある製品だけに入れ、無い製品は `skipped_platforms` に理由と一緒に残す。製品を必須にするときは `claude,codex,grok` の部分集合をカンマで並べる。`both` は廃止し、渡すと exit 3 で止まる。Grok は `grok plugin validate` の後に `grok plugin install <plugin dir> --trust` で入れ、利用者の信頼判断として `--trust-grok` を付けたときだけ書く (無ければ何も書かず `pending_user_gate`)。Grok のローカル導入は copy で `grok plugin update` が効かないため、中身が変わったプラグインは `uninstall --keep-data` してから入れ直す。どの CLI も無いときは Antigravity の配布手順を案内して止まる。`--all` の `--help` を実装 (`--all` か `--plugin` が必須) に合わせた。導入を案内する文書 (`README.md`・`/marketplace-register`・`run-codex-plugin-install` とその route 説明・ルートの README) を同じ表記に置き換えた。
- **Grok と Antigravity で壊れる形を 1 段目で止める (`scripts/sync-plugin-platforms.py`)**: プラグインの中の symlink を、外を指すものに限らずすべて拒むようにした。Grok の install は copy で symlink を落とし、Antigravity の変換は symlink を拒むためである。プラグインのエージェントの frontmatter に `hooks`・`mcpServers`・`permissionMode` を書くことも拒む。Claude Code は plugin の agent ではこの 3 つを読み捨て、Grok は受け付けない。hooks は `hooks/hooks.json`、MCP は `.mcp.json` に置く。
- **CI (`harness-creator-kit-ci.yml`・`governance-check.yml`)**: 2 つの workflow に同じ検査が写してあった 4 段 (script 参照・native surface 投影・全 plugin の能力と composition の契約・lint 被覆) を、全 PR で走る `harness-creator-kit-ci.yml` だけに残した。native surface 投影の検査は、`--check` が何も書かないことを `git status --porcelain` で確かめる。`governance-check.yml` には、`.antigravity-plugin/` を持つプラグインを runner の中で `--antigravity --apply` してから `--check` で同じ digest に戻ることを確かめる段を足した (先に 1 段目を `--check` で通す)。
- **初稿の診断の runtime**: `build-review-launch.py` の `RUNTIME_ADAPTERS` を正本にし、`claude-code`・`codex`・`antigravity`・`grok` のどれか 1 つで起動できるようにした。ゲートの `REVIEW_RUNTIMES` と 2 つのスキーマを揃え、4 か所の一致をテストで確かめる。
- **CLI が無い製品の検査**: 実行できない検査は通ったことにせず、未実施と理由を `open_issues` に残して先へ進む (`references/antigravity-runtime.md`、`run-skill-live-trial`、`run-elegant-review` の Codex 委譲、`skill-improve`)。PKG-001 の skip は通過と見なさず、Grok だけの環境では `grok plugin validate` の結果を代わりの証跡にする。
- **評価と改善の側**: 正本に沿った変更が減点や差し戻しにならないよう、次を置き換えた。`build-steps.md` の Key Rules の数の目安、`quality-rubric.md` の自己採点の「必ず」、`run-skill-iter-improve` の編集の候補 (削除を入れた)、`run-migrate-audit` の always-on の扱い (`obsolete-candidate:`)、`run-skill-elicit` の境界の問い (制約をいつ・なぜと一緒に聞く)、`run-skill-live-trial` の task.md 契約 (予算を実走する model に見せる)、`run-elegant-review` の分析担当の参照資料 (正本を読む。外れは C3 にしない)。
- **rubric の改正提案 (draft)**: `run-skill-rubric-governance/proposals/2026-12-11-pd002-emphasis-words.md`。PD-002 が `MUST`・`NEVER`・`必ず` を禁則の記述と数える点を外す案で、133 本中 12 本が不合格に変わる厳格化 (2.0.0)。発効は承認の後。

### Changed (2026-12-11 agent の context の分け方を `context_isolation` へ移す)

Claude Code の subagent の公式の `isolation` は `worktree` (一時的な git worktree で動かす) だけを値に持つ。この repo が同じ key に `fork` / `inherit` を入れていたため、公式の意味とぶつかっていた。context の分け方は repo 独自の `context_isolation` (`fork` | `inherit`) に移した。

- **移行期間の規則**: `context_isolation` を正本にする。旧表記の `isolation: fork|inherit` だけを持つ agent は、`validate-frontmatter.py` が改名を促す `warn:` を出して通す (exit 0)。schema と `validate-build-trace.py` は旧表記を黙って受け付ける。旧表記と `context_isolation` を併記すると error にする。公式の `isolation: worktree` は `context_isolation` と併記できる。どちらも無いときは missing の error にする。
- **`capability-manifest.schema.json` (kindAgent)**: `context_isolation` を足し、`isolation` の必須を外した。`anyOf` で「`context_isolation` か旧表記のどちらか」を課し、`not` で旧表記との併記を拒む。
- **`build-subagent.py`**: `--context-isolation fork|inherit` (既定は assign-* が fork、ほかは inherit) と `--worktree` を足した。旧 `--isolation` は隠し引数として残し、`fork|inherit` は `--context-isolation`、`worktree` は `--worktree` として扱う。2 つを同時に渡すと argparse が拒む。
- **`validate-build-trace.py`**: agent の検査と self-test の失敗ケース (`agent-missing-context-isolation`) を新しい key に合わせた。
- **agent 7 本** (`agents/elegant-*.md`・`run-build-skill-subagent.md`): frontmatter と本文を `context_isolation: fork` にした。repo の `.codex/agents/*.toml` は `sync-codex-agents.py --apply` で作り直した。
- **雛形と文書**: `templates/agent-skeleton.md`・`templates/workflow-skeleton.md`・`references/build-steps.md`・`sync-codex-agents.py` の docstring を新しい key に合わせた。
- テスト: `tests/scripts-plugins/` の `validate_frontmatter`・`build_subagent`・`validate_build_trace`・`lint_capability_manifest` に、新しい key・旧表記・併記・不正な値のケースを足した。

### Fixed (2026-12-11 Antigravity の公式仕様に合わせる)

- **`scripts/manage-antigravity-hooks.py`** (旧 `antigravity-hooks.py`): Antigravity の Stop hook は出力の `decision` を必須とし、`"continue"` 以外は停止を許す。集計 (`aggregate`) は、成否に関わらず `{"decision": "stop"}` を返すようにした。
- **`.antigravity-plugin/hooks.json`**: matcher を、文書にある tool 名 (`run_command|read_file|write_file|edit_file`) にした。文書に無い `load_skill` を外した。
- **`references/antigravity-runtime.md`**: Stop の振る舞いの説明を、上の実装に合わせた。
- テスト: `tests/test_antigravity_hooks.py` に、Stop の `decision` (6 ケース) と matcher の tool 名の検査を足した。

### Changed (2026-12-11 Codex の公式仕様 (codex-cli 0.172.0) に合わせる)

Codex の公式文書と照らしたずれ 14 件 (G1〜G14) を直した。

- **hook の配り方 (`scripts/hook-router.py`・`scripts/build-hook-registry.py`)**: router は残し、Codex で plugin として有効になっている plugin の hook は router が配らない (`codex_plugin_skips`。Codex と同じ順に config.toml を重ねて判定する)。子 handler の stdout の JSON は 1 つにまとめ、deny と block を優先する (`merge_outputs`)。Codex が受け付けない欄は外す。`SessionEnd`・`Interrupt` では、3 秒の期限を子の handler で分け合う。router の command は git root 基準にした。command が変わったので、Codex の利用者は hook を信頼し直す必要がある。
- **Codex 用の hooks.json (`hooks/codex-hooks.json`、新規)**: Claude と Codex で matcher を分けるため、`native-surfaces.toml` の `codex_matcher` から `build-hook-registry.py` が作る。`.codex-plugin/plugin.json` の `hooks` はこれを指す。shell の観測は Codex で `Bash|apply_patch` に発火する (前は `Bash` が無く、一度も発火しなかった)。
- **`references/codex-hook-map.json`**: Codex のイベントを 14 個にした。timeout の上限は `SessionEnd`・`Interrupt` の 3 秒、`onFailure`・`additionalContextLimit` は許可にした。確かめられない `read_file` の写しを外した。
- **`scripts/hook_payload.py` (新規)**: PostToolUse の hook が、Claude の `tool_input.file_path` と Codex の `apply_patch` の patch 本文の両方から、編集したパスを取る共通部品。`run-build-skill/scripts/lint-capability-manifest.py` はこれを使い、Codex でも検査する。
- **`scripts/sync-plugin-platforms.py`**: hook の `type` に `mcp_tool` を許した。`interface` に `composerIcon`・`logo` が無いときと、`shortDescription` が 30 字を超えるときに警告する。harness-creator の `assets/` に画像を置き、`category` を marketplace と同じ `Development Tools` にした。
- **`scripts/check-native-surface-parity.py`**: 同じ plugin の hook が router と plugin の両方から届く二重配達を、plugin 単位で検出する。
- **自動起動の抑止**: `disable-model-invocation: true` の skill には、Codex 用の `agents/openai.yaml` (`policy.allow_implicit_invocation: false`) を置く。`run-build-skill` の `templates/agents-openai.yaml` と `render-combinators.py` が作り、`scripts/lint-skill-runtime-profiles.py` が欠けを検出する。`run-codex-plugin-install` に置いた。
- **Codex の custom agent (`scripts/sync-codex-agents.py`、新規)**: `agents/*.md` から repo の `.codex/agents/<name>.toml` を作る (`--check`・`--dry-run`・`--apply`)。印の付いたファイルだけを書く。subagent の `tools` と `model` は Codex に写せないので、制限は developer_instructions の文で伝える。
- テストを足した: `tests/test_hook_payload.py`・`test_hook_router_codex.py`・`test_render_combinators_codex_policy.py`・`test_sync_codex_agents.py` (新規)、`test_build_hook_registry.py`・`test_check_native_surface_parity.py`・`test_lint_skill_runtime_profiles.py`・`test_sync_plugin_platforms.py` ほか (追記)。

### Changed (2026-12-11 prompt と harness の監査の所見を直す)

対象モデルを `claude-opus-5-5` として、skills 側 40 件・agents 側 24 件の prompt の所見と、harness の所見を直した。意図して残したものは、監査の報告に理由を書いた。

- **`assign-skill-design-evaluator`**: 評価する rule の系列を本文に並べず、rubric を正本にした。出力契約 (`references/evaluator-contract.md`) を `render-findings-score.py` の実出力に合わせて書き直し、`schemas/evaluator-output.schema.json` で 19 のキーを必須にした。永続化のパイプの `tee /dev/tty` を `tee /dev/stderr` に替えた (端末の無い実行で書き込みに失敗しないように)。
- **`wrap-git-commit-safe`**: commit 手順を持たない `run-build-skill` を wrap すると書いていたのを、自分で `git commit` を実行し、その前に検査を置く形に直した。allowed-tools を本文の検査コマンドに合わせ、`-n` などの省略形の検出を `pre-commit-secret-scan.py` と `preflight-git-commit.py` に足した。
- **`delegate-codex-skill-review`**: codex の呼び出しを `references/codex-connection.md` の形に揃えた。
- **`run-codex-plugin-package`**: 手順を `references/execution-steps.md` (新規) に出し、install は `run-codex-plugin-install` に任せるだけにした。共有の `eval-log/goal-spec.json` を読まないようにした。
- **`run-goal-seek`**: 2 か所で食い違っていた停止条件を揃え、記録の形を `references/loop-records.md` (新規) に出した。
- **`run-build-skill/prompts/R3-template-select.md`**: template は `validate-build-plan.py` の結果を写すだけにし、prompt で選び直さない。
- **7 層 prompt と agent**: Layer 4 に無い上限の参照、存在しないパスやテンプレート、読み取り専用の SubAgent へのファイル更新の指示などを直した。
- **そのほかの skill**: `run-goal-elicit`・`run-migrate-audit`・`run-skill-rename`・`run-skill-rubric-governance`・`run-plugin-package-check`・`run-skill-elicit` などで、allowed-tools の不足、同じ禁止の繰り返し、日付つきの「今の状態」、実在しない置き場所を直した。
- **harness の所見**: PEP 723 の頭書きを script 8 本に足した。`references/lint-matrix.json` の文を直した。
- **`wrap-git-commit-safe` の scan (動きが変わる)**: `pre-commit-secret-scan.py` は index しか読まないのに、git が commit の直前に作業ツリーの内容を index へ入れる引数 (`-a` / `-i` / `-o` / `-p`、`--all` / `--include` / `--only` / `--interactive` / `--patch` / `--pathspec-from-file`、位置引数と `--` の後ろの pathspec) を通していた。これらを `unscanned arg:` として exit 2 で止める。`-uno` のように同じ引数に付けた値は flag として読まず、1 つの引数に複数の問題があればすべて記録する。`preflight-git-commit.py` は `git commit … credentials.json` も拒否する。`schemas/wrap-io.schema.json` の `output.status` に `aborted-unscanned-args` を足した。`preflight-git-commit.py` は `git push origin +feature/x` のように refspec の先頭の `+` で ref ごとに force する push にも警告を出す (main/master を名指しすれば従来どおり exit 2)。schema の `scan_findings` は scan の findings の文字列をそのまま写す文字列の配列にし、`skipped` の条件 (index に変更が無く `--allow-empty` も無い) を書いた。
- **content-review で保留になった 8 本**: C1〜C4 の違反を直した。`run-skill-rename` (完了条件に `validate-frontmatter.py`、実在しない `lint-skill-name.py --name` の削除、`eval-log/rename-verify.json` の出力。`residual_refs` を「`$OUT_BASE/` 配下の SKILL.md の `pair:` / `Skill()` に残る旧名」と定義し、参照元の旧名を置き換える編集を CONST_001 の例外として書いた。5.6 の旧名保持の規則は 2.2 の CONST_001 と ID がぶつかっていたので CONST_004 にし、実在しない `renamed-from` を外して `aliases:` の猶予期間 (第15条) にした。ハンドオフの順を `workflow-manifest.json` の phases に、Layer 4・6 の上限を SKILL.md の `max_iterations: 3` に揃えた)、`run-goal-elicit` (実在しない「Step 4.4」と `open_issues` の出し先)、`run-migrate-audit` (実在しない `## 検証` と、根拠の無い「累積閾値」)、`run-skill-rubric-governance` (検証の参照先と、PostToolUse hook の動き。記録を、フェーズ別の記録 `log/<phase>.jsonl` (schema の対象) と発効の台帳 `log/governance-log.jsonl` (形は `references/governance-board.md`「ログ形式」) の 2 つに分けて呼び分け、台帳の必須キーとキーの表を書いた。発効の行を `status: "closed"` で台帳へ追記して rubric.json と同じ commit に入れること、solo_operator_mode の 3 条件を満たすときだけ兼任できること (条件 3 は別 context の LLM reviewer が確かめる)、hash は compute の後に派生へ同期して `check-rubric-sync.py` で確かめる順序、Layer 4・6 の上限 3、5.6 の CONST の ID の衝突 (CONST_004・CONST_005 に改名) を直した。台帳の既存の行は書き換えていない。repo の `tests/scripts-plugins/test_harness_creator__diff_rubric_impact.py` が Gotcha を見分ける目印も、新しい文言に合わせた)、`delegate-codex-skill-review` (request の形を io-contract の input に合わせ、返さない `verdict: skipped` を消し、rubric を `attachments[]` に入れる。codex 未導入時の扱いを SKILL.md の BLOCK に揃え、どこからも読まれない `options.skip_if_no_codex` を外した。`codex_version` は確かに知っているときだけ書く任意の欄にし、preflight が codex を起動せず PATH だけを見ることと、タイムアウト時に自動で再試行しないことを実装どおりに書いた)、`run-codex-plugin-package` (節の参照と `package-contract.json` の path)、`run-plugin-package-check` (正本と食い違っていた上限 3 回と、`skip_reason` の文字列。`workflow-manifest.json` に無い並列実行の記述を `step` の順と `phase_gate` に直し、R2 の phase に `all` を足した)、`wrap-git-commit-safe` (上の scan に合わせて本文・`references/resource-map.yaml` を直し、force push の警告の範囲を実装どおりに書いた。検査は commit の「前後」ではなく前にだけ置くので、本文をそう直した)。
- **MCP の経路の参照**: 入口の本文が指す path のうち、自分の skill の中と読まれてしまう書き方 6 か所を直した (`<skill>/agents/openai.yaml`、`plugins/<plugin>/…`、`../<skill>/…`、`python3 scripts/…`)。`services/plugin-mcp/scripts/unresolved-refs-baseline.json` の harness-creator の基準を 30 から 29 に下げた (全体は 78 件)。

### Changed (2026-11-27 MCP の経路の事実を 1 か所にまとめる)

- **`skills/ref-pkg-contract/SKILL.md` の「MCP の経路」**: MCP の経路について文書が書く事実の正本にした。pack の中身、`CLAUDE_SKILL_DIR`、部品ごとの MCP の入口と Claude Code・Codex での書き先の表、取り消した後の効き方（接続の取消と権限の取消の違い）をここに書く。`README.md`・`run-skill-create`・`services/plugin-mcp` の文書は、事実を写さずにここを指す。
- 1.4.54 の下に残っていた古い `## [Unreleased]` の見出しに「(旧・版未定)」を付け、この節と見分けられるようにした。どの版のものかは利用者が決める。

### Changed (2026-11-27 MCP の経路の規則と文を、1 つの正本から作る)

- **`services/plugin-mcp/src/mcp/prep-text.ts` の `PREP_TEXT`**: `revokeConnection`・`revokePermission`・`cleanup` を足した。`revoke` は、前の 2 つをつないだ文にした（接続の取消は MCP を止めるが、受け取った download の URL は 10 分の期限まで使える。権限の取消は download も止める）。`cleanup` は、取り消した後も手元に残るものと片付け方の文で、`skills/ref-pkg-contract/SKILL.md` の片付けの手順もこれに合わせた。
- **slug の形と、要るコマンドの一覧**: MCP の URL（`MCP_PATH_RE`）と runtime pack の URL の slug の形を、`services/plugin-mcp/src/api/slug.ts` の `SLUG_PATTERN` 1 つから作るようにした。手元の準備に要るコマンドの一覧は `src/mcp/local.ts` の `needsList` にまとめ、instructions と `prepare_runtime` の応答がどちらもこれを出す。
- **目録と plugin-spec**: 目録に `skippedPlugins`（経路から外したプラグインの slug と reason）を足した。plugin-spec（`src/api/plugin-spec.ts`）の `excluded` の各項に、外した理由の一覧 `reasons` を足した。
- **`services/plugin-mcp/src/route-table.ts`**: 部品の種類ごとの届け方の表の正本にした。build は規則を `build/bundles/route-rules.json` に書き出し、`scripts/validate-mcp-route.py --check-catalog` はそれを読んで自分の写しと照らす（違えば exit 3）。
- **build を止める条件**: 入口の本文が指す path のうち解けないものを `scripts/refs-ratchet.ts` で数え、プラグインごとの基準（`scripts/unresolved-refs-baseline.json`。今は合わせて 79 件）より増えたら止める。減ったら止めずに、基準を下げるよう言う。.md の頭書きを読めないときも止める（`scripts/frontmatter.ts`）。
- **Codex の hook の写し方**: Python の側は `scripts/validate-mcp-route.py` の `codex_hook_of` 1 つにし、`scripts/build-hook-registry.py` はそれを import して使う。これで、matcher の Claude の名前（`Bash`・`Edit`・`Write`・`Agent`）を `references/codex-hook-map.json` の `matcherAliases` のとおり残すようになった。repo の `.codex/hooks.json` と `.codex/hooks/registry.json` を作り直し、`tests/test_hook_router.py` の期待値をこの規則に合わせた（Codex に届く hook は 29 → 30）。
- **`skills/ref-pkg-contract/schemas/package-contract.schema.json`**: `$defs/oneLineText`（`mcp_distribution` の 1 行の文の形）を足した。

### Added (2026-11-27 governance-log の行を機械で確かめる)

- repo 直下に `scripts/validate-governance-log.py` と `tests/test_validate_governance_log.py` を足し、`.github/workflows/governance-check.yml` から呼ぶようにした。60 行目から先の行が policy の `change_log.required_fields` を欠くか、前の行が追記以外の形で変わると止まる。1〜59 行目の欠けは WARN だけにする。

### Added (2026-11-26〜27 認証付き MCP の経路 (G4) を、plugin を作る流れに組み込む)

repo の `services/plugin-mcp`（Cloudflare Worker 1 つ）は、ログインした人だけに plugin を MCP で配る。skill の本文を読ませ、commands を MCP の prompt と `get_command` に、agents を `get_agent(name)` に出し、plugin の木全体（tests と dot file を除く）を 1 つの tar.gz（runtime pack）にまとめて、権限のある利用者にだけ `prepare_runtime` から渡す。これまでは plugin を作ったあとに目録を手で作り直していた。Harness Creator が plugin を作るたびに、MCP の経路も同じ流れで作り直して検査するようにした。経路の事実は `skills/ref-pkg-contract/SKILL.md` の「MCP の経路」を読む。

- **`mcp_distribution`（package-contract の新しいキー）**: `references/package-contract.json` に書く。書かなければ `{"route": "included"}` と読む。`route`・`reason`・`guide`・`local_runtime` の形は `skills/ref-pkg-contract/schemas/package-contract.schema.json` が正本。required は足していないので、既存の contract はそのまま通る。harness-creator 自身の contract には `included` と `{"mode": "pack"}` を明記した。
- **`scripts/validate-mcp-route.py`**: 目録を作る build（`services/plugin-mcp/scripts/build-bundles.ts`）と同じ規則で、載せる前提を確かめる。`services/plugin-mcp` が無い repo では、目録の照合を n/a にする。excluded の plugin は MR-004 の slug と「目録に無い」ことだけを見る。
  - MR-001 contract の `mcp_distribution` の形（guide・local_runtime を含む）。
  - MR-002 manifest の name・description・version。
  - MR-003 SKILL.md の頭書きの name と description。
  - MR-004 名前と置き場所（64 字まで、予約名 `_plugin`・`_agents`・`_commands`、plugin 直下の dir、`_plugin-mcp`、plugin の外を指す symlink）。
  - MR-005 本文になるファイル・agents と commands の .md・`hooks/hooks.json` が UTF-8 で読める。
  - MR-006（`--check-catalog`）生成済みの目録・経路の一覧・runtime pack が、手元から build が作るものと一致する。一致しなければ、目録の作り直しを忘れている。
  - MR-007 guide の例が指す skill が実在し、利用者が呼べる。
  - MR-008 手元で動かす部品（agents・commands・hooks.json）が build の規則で読める。hooks.json は local_runtime が off でも確かめる。
  - warnings に出すもの: guide が無い（skill の説明から作った例が出る）、agent・command の description が無い、Codex に写せない hook がある、local_runtime が off で hook を配らない、MCP の上では動かない script・TS 版を run_script で出す script の件数。
- **写しを同じ表で照合する**: 判定の規則は `services/plugin-mcp/scripts/mcp-route.ts` の実装が正本で、`validate-mcp-route.py` はその写し。両者が共有する例の表 `services/plugin-mcp/scripts/mcp-route-cases.json` を、TS の試験と `tests/test_validate_mcp_route.py` の両方で回す。定数と予約名は Python の試験が TS の字面と突き合わせる。JS と Python で `\s` の範囲が違う字は、すべて禁じた。
- **`references/codex-hook-map.json`（新設）**: Claude Code の hook を Codex の `.codex/hooks.json` へ写す対応表の正本。`build-hook-registry.py` と目録の build がここから読み、Codex で動かない event・tool・field は `codexUnreachable` に出す。
- **run-skill-create の Step 3.57・3.58**: 3.56 の後ろに `mcp-route-sync`（目録を作り直す）と `mcp-route-check`（`validate-mcp-route.py --check-catalog`）を足した。`local-marketplace-register` は 3.58 の後に動く。`services/plugin-mcp` が無い repo では、3.57 は N/A になる。
- **Gate 2.5 と CL-4e**: Gate 2.5 で `mcp_distribution` の値（excluded の理由、guide、local_runtime）を確かめる。目録は `.gitignore` の対象で diff に出ないため、承認するのは contract の値だけになる。完了の checklist の CL-4e は、目録を作り直してから照合が exit 0 になり、WARN を完了レポートに転記すること。
- **composition と CI**: `plugin-composition.yaml` に MCP の経路の invariant・`validate-mcp-route.py` の capability・`run-skill-create` からの依存を足した。`.github/workflows/harness-creator-kit-ci.yml` に、目録を作って照合し TS の試験を回す job `mcp-route-catalog` を足した。

## [Unreleased] (旧・版未定)

### Changed (2026-10-09 rubric 1.5.0 と、cooldown・承認の照合の修正, ubm-goal-setting の elegant-review 継続 run)

下の 1.4.0 の後に、30思考法のレビューで出た24件を直した。対応表は `eval-log/ubm-goal-setting/_plugin/elegant-review/20261010-context-resolution/proposal-resolution.json`。

- **rubric 1.5.0（PROP-2026-10-09-ELEGANT-PD002、minor、incident_fix）**: PD-002 が冒頭30行の禁則として `## 守ること` の行全体の一致も認める。本文の単語「守ること」だけでは通さず、冒頭30行と禁則の両方の条件は変えていない。あわせて、BD-001 と PD-002 を「包含関係（BD-001 ⊂ PD-002）」と書いていた誤った説明を、「直交する2つの検査」に直した。既存の127件で would_regress 0。L2 の pin と hash、2つの governance-log を同期した。
- **検査とガードの修理（ELEGANT-2026-10-09-CHECKER-GUARD-REPAIR、P2）**: `render-findings-score.py` が knowledge カードの分母から派生物（graph・index）を外す。`guard-change-category.py`（repo と skill-governance-automation の2つ）は、P0 を無条件に分類していた誤りを直し、承認は `target_sha256` が現物と一致するものだけを有効にした。`target_path` は文字列でも配列でも同じ規則で照合し、以前の変更の cooldown は残す（例外は承認済みで `incident_fix=true` の記録だけ）。CI の `--bypass-cooldown` は外した。
- **生成側の日本語と2つの型**: `build-subagent.py` が `--language auto|ja|en` と `--role auto|advisor|writer` を取り、助言役と書き込み役の2つの型で7層のエージェントを生成する。`render-combinators.py`・静的テンプレート・Codex の locale 指定も同じ選択に従う。英語の既存の出力は変えていない。言語の選び方と訳さないもの（schema のキー・Layer・responsibility ID・frontmatter のキー）の正本は `skills/run-build-skill/references/ja-contract-policy.md`。
- **入口の配線の検査**: skill-governance-lint の `lint-skill-dep-step7.py` が、command から `Skill` で呼ぶ先がモデルから起動できること（`disable-model-invocation: false`）と、危険な run-* に外部変更ガードの受領書と正規の workflow があることを検査する。
- **parity 監査**: `audit-capability-parity.py` が、英語と日本語の本文それぞれで実行時のルートの必須トークンと、日本語の正本への参照を検査する。

### Added (2026-10-09 日本語の正規形を2つ目の正規形として足す, ubm-goal-setting の日本語化)

照合される見出しと定型ブロックは、これまで英語の1組しかなかった。そのため、SKILL.md やエージェントを日本語で書くと、中身が同じでも lint・採点・生成で落ちていた。英語の正規形は1文字も変えずに、日本語の正規形を2つ目として足した。日本語の文字列は scratchpad の仕様ではなく、照合する各モジュールに置いてある。

- **rubric 1.4.0（PROP-2026-10-09-001）**: BD-001・BD-002・PD-002 が、`## 目的と出力契約`・`## つまずきやすい点` を英語の見出しの別名として認める。日本語の見出しは行全体の一致だけを通し、英語の判定は部分一致のまま変えていない。緩和の superset なので minor・猶予0日（`diff-rubric-impact.py` で would_flip 0）。採点は `render-findings-score.py` の `*_HEADING_JA`、説明は `rubric-rationale.md` と `ref-skill-design-rubric` の評価軸の要約に反映した。L2 の `rubric_hash` は `check-rubric-sync.py` で同期した。
- **外部変更ガードと実行時のルート（repo の `scripts/build-artifact-delivery.py`）**: 日本語のガードブロック `<!-- external-mutation-guard-cli-ja:v1 -->` と、節 `## 実行時のルートの決め方` を足した。どちらの言語を使うかは、SKILL.md の Post-choice の見出しで決まる（`_skill_language`）。日本語のブロックは散文だけを訳し、コマンド行は英語版とバイト単位で同じにしたので、必須コマンドの検査は両方の言語に効く。`--migrate-external-guard` は両方の言語のブロックを取り除き、ファイルの言語の正規形だけを入れ直す。
- **入口の lint（`scripts/lint-entrypoint-artifact-first.py`）**: `## 選ぶ前の実成果物の作成` → `## 選んだ深さでの改善の実行` の組を受け入れる。組の中で言語を混ぜると落とす。
- **parity 監査（`audit-capability-parity.py`）**: 実行時のルートの契約を、日本語のトークンの組（`RUNTIME_ROOT_CONTRACT_TOKENS_JA`）でも照合する。どちらかの組が全部揃えば合格。
- **エージェントの見出し（skill-governance-lint の `lint-agent-prompt-section.py`）**: `## プロンプトの型`・`## 自己採点` を受け入れる。`## 自己採点` は rubric PR-002 がすでに認めていた別名に合わせた。
- **食い違いの防止**: 日本語の正規形は5つのスクリプトと rubric に分かれて置かれている。値がずれると、あるゲートは通るのに別のゲートで落ちる。そのため `tests/scripts-root/test_root__ja_contract_parity.py` で、等しいことと含まれていることを固定した（見出しの一致、節がトークンをすべて含むこと、ガードブロックが ssot lint の生成ブロックとして除外されること、PR-002・BD-001・BD-002・PD-002 の check が採点の定数を含むこと）。
- 日本語の正規形へ移したのは ubm-goal-setting だけ。他の13プラグインは英語のままで、移すかどうかは別に扱う。

### Fixed (2026-10-05 install 先での兄弟 plugin の解決, PR #83)

install 先は `<cache>/<marketplace>/<plugin>/<version>/` なので、`<plugin root>/..` や `Path(__file__).parents[N] / "<sibling>"` では隣の plugin に届かない。repo の `plugins/` でだけ動いていた参照を、install 配置に依存しない形へ直した。

- **実行する参照**: `run-skill-create` の p0-lint と manifest 登録、`run-build-skill` の `GOV_LINT_DIR`、`run-plugin-package-check` の PKG-009/015 は、同梱の `scripts/extract-plugin-root.py` で兄弟の root を解決する。Python 側 (`run-pkg-015.py`、`sandbox-plugin-lifecycle.py`、`lint-knowledge-loop.py`、`build-external-intelligence*.py` の forwarder、`sync-task-state.py`、`inject-task-inputs.py`) も同じ resolver を importlib で読む。見つからないときは、推測したパスへ落ちずに止まるか、既存の未導入時の扱いに任せる。
- **メタデータと引用**: `resource-map.yaml` の兄弟 bundle を `plugin:<name>/<path>` 記法にし、agents と `SKILL.md` の契約正本への言及を出典表記にした。
- **同梱**: `assign-skill-design-evaluator` が起動する rubric 合成器 `compose-rubrics.py` を `scripts/` へ同梱した (正本は skill-governance-automation。`lint-vendored-ssot.py` が byte 一致を検査する)。cwd 起点の repo パスへの fallback は削除した。
- **再発防止**: repo に `scripts/lint-sibling-plugin-paths.py` を足し、CI (`harness-creator-kit-ci.yml`) と `make lint` で、plugin 内の親ディレクトリ起点の兄弟参照を検出する。

### Fixed (2026-10-04 配布経路の完了境界と導入入口の一本化, harness-f11)

- `install-local-plugins.py` の digest から `.DS_Store`・`.claude/handoff/`・通常 directory を除外した。release 側が内容として扱わない差分だけで `stale_runtime` になり、版上げしても解消しない状態から抜け出せなくなっていたため。本体ファイルの差は今までどおり検出する。
- Codex への install も、変更する前に既存の marketplace source を `--check` と同じ手順で確かめるようにした。別の source を指す同名の登録は上書きしない。
- `/marketplace-register` を、両製品へ全 plugin を入れる共通入口 `install-local-plugins.py --all --platform both` に一本化した。旧 `make sync` の案内と、重複して書かれていた配布件数を削除した。

### Fixed (2026-10-04 install receipt の stale runtime 検出)

- `install-local-plugins.py` が copy install の `source_digest` と `runtime_digest` を記録するだけで比べておらず、同じ版番号のまま中身の古いキャッシュが残っていても `verified=true` を返していた。両者が食い違うときは `verification_status=stale_runtime`・`activation.runtime=stale` とし、receipt 全体の `status` と `next_action` で該当 plugin の版上げ (`scripts/build-plugin-release.py`) を指示する。CLI は版が動かない限りキャッシュを取り直さないため、修復手段は版上げだけである。
- digest は Claude CLI がキャッシュ直下に置く `.in_use` / `.orphaned_at` を除外し、ツリー内を指す symlink は字面ではなく着地点で記録する。CLI はコピー時に `Versions/Current/X` のような連鎖を `Versions/<n>/X` へ書き換えるため、字面で比べると忠実なコピーまで stale と誤判定する。

### Changed (2026-08-20 usable-first build)

- 既存の `draft / release` stage を再利用し、`/capability-build` と `run-build-skill` の既定を `draft` に変更。新たなMVP modeは増やさず、まず試せる実体+決定論ゲートで `usable-draft` として引き渡す。
- draft の自動修復を1周に制限。usable draft後だけ単一read-only評価Agentの起動をartifact+contractあたり最大1回認可し、完了時は別runでreceiptを再利用する。評価は30思考法を各1回適用し、所見提示後にユーザーが改善深度を選ぶ。完全監査の3独立Agent、実走、出荷仕上げはrelease/exhaustiveの明示選択後だけ起動する。

### Added (2026-08-20 user-bounded improvement)

- `build-improvement-gate.py` と初回診断/ユーザー選択receipt schemaを追加。usable draft fingerprint・単一context・read-only・canonical 30 method IDの全件をfail-closedで検査する。
- 改善深度を `現状維持 / 軽微 / 標準 / 詳細 / release` に分け、対象findingと反復上限を決定論化。回答前の改善、release自動昇格、exhaustiveの単一確認起動を禁止した。
- 初回診断をskill subtype限定から全7 Capability共通へ移し、複数component harnessも評価context総数1に固定。`build-review-launch.py` がdurable claimを同一lock下でatomic consumeし、Claude Code/Codex共通のread-only fresh-context requestをat-most-once認可する。再生・unsupported runtimeをfail-closedに拒否する。
- `elegant-bounded-improvement-executor` とpost-improvement validatorをdecision後のDAGへ接続。`accept-draft`はexecutor 0、他levelはselected findingとround上限だけを処理し、C1〜C4再検証なしに完了・release/exhaustive昇格しない。

### Added (2026-08-20 external intelligence loop)

- Codex / Claude Code 共通の `build-external-intelligence.py` を追加。runtime state を installed plugin 外の project/user state に保存し、thin index、on-demand detail、exact/near-duplicate 統合、hash-chain 検証を実装。
- observation → candidate → verified → promoted の証拠ゲートを追加。昇格には独立 evidence source 2件、別文脈の helpful reuse、owner 承認者+承認証跡、反証条件、rollback を必須化。曖昧な無人 hook 観測の隔離保存、superseded の終端化、派生 index/detail の利用時検証も追加。
- 両製品の PostToolUse payload を共通 engine へ渡す fail-soft adapter と native hook 配線を追加。

### Changed (2026-08-20 external intelligence loop)

- `knowledge/` / `lessons-learned/` を reviewed curated seed に限定し、旧 hook の package 内 Markdown/索引直接追記を削除。
- with-knowledge 生成契約を5スクリプトへ拡張し、runtime store を package 外へ固定。prompt cache/quota 削減は保証せず、重複統合・helpful reuse・再検索回避を直接 KPI とする。

初稿 2026-05-22。以下の内容は**実装済み・版番号確定待ち** (Keep a Changelog の順序に従い最上部に置く。実体は 1.2.0 改名以前に本文へ取り込み済み)。次回リリース時に版番号を確定して正式リリース節へ昇格する。

### Added

- **incremental verification planner**: `run-skill-live-trial/scripts/plan-live-trials.py` を追加。挙動閉包 SHA と schema-valid PASS/transcript SHA を照合して現行証跡を再利用し、既定の新規 live trial を最大2本・同時2本へ制限。`build-only` は実セッション0、`exhaustive` は明示時のみ全件再実走する。
- **Capability 統一抽象**: `Capability` / `CapabilityManifest` / `CapabilityBundle` の三層モデルを導入し、skill/agent/hook/command/prompt/workflow/plugin-composition を単一語彙で表現可能にした。
- **plugin-composition.yaml**: plugin 間の依存・公開 capability・consume 関係を宣言する composition manifest を新設。
- **target_type 7 種対応 rubric**: `skill` / `agent` / `hook` / `command` / `plugin-composition` / `prompt` / `workflow` の 7 種に対し、共通核 + kind 固有 addendum の rubric を提供。
- **governance/feedback hook 配線**: 7 種すべてに対し governance gate と feedback ループの hook を配線。
- **lessons-learned 自動記録**: review/executor 実行ログから lessons を抽出し自動追記する経路を実装。
- **EVALS → rubric 自動 PR 経路**: EVALS 結果から rubric の改訂 PR を自動生成するパイプラインを追加。
- **依存グラフ生成**: capability 間の依存を DAG として出力する仕組みを追加。
- **dogfooding メトリクス**: 自己適用率・rubric 充足率・lessons 反映率を計測する初期メトリクスを導入。
- **ナレッジループ機構 (knowledge-loop)**: 生成スキルに「知見を蓄積・検索・§12改善し使うほど良くなる」ループを注入する横断 capability を追加。
  - **Loop A (生成物側)**: `run-build-skill --with-knowledge index-search|router-registry` で `knowledge/` 雛形 + 3 段階検索 (Stage1/2=決定論 script、Stage3=AI) + §12 フィードバックループを注入。正本 `ref-knowledge-loop`、雛形 `templates/knowledge-skeleton/`、横断 combinator `with-knowledge.patch`(新 kind を増やさず和空間で全 kind に伝搬)。
  - **Loop B (メタ側)**: `plugins/harness-creator/knowledge/`(build-patterns + lessons-index)を新設し、`run-skill-elicit` が build-time に蓄積知見を検索して設計判断へ反映 (dogfooding)。
  - **SSOT**: Loop A/B は同一スクリプトを共有。検索/記録/index 各スクリプトに `--dir <store>` を追加し複製を排除。`lint-knowledge-loop.py` に `--store-only` モードを追加し共有スクリプト構成 (Loop B) を正当化。
  - **検証**: KL-001..006 (`lint-knowledge-loop.py`)、`knowledge-loop.schema.json`、`skill-brief.schema.json` の `knowledge_loop` / `consult_build_knowledge`、rubric `KL-*` ルール。
  - **日々のブラッシュアップ機構 (elegant-review 反映)**: 生成スキル側でも知見を日々更新・追加できるよう片開きループを両開き化。`add_entry.py`(必須6フィールド検証つき追加=JSON手編集を排除)を雛形に追加し KL-006(warn)で推奨。`record_usage.py --analyze --emit-queue`(要改善エントリの brushup キュー出力)+ `--mark-needs-update`(status 付与) を追加。検出は決定論・内容改善は AI の二層分離を維持。
  - **配置の抽象階層を明示**: Loop A(生成物側=自己完結ユニットゆえ scripts/ を同梱)と Loop B(メタ側=正本を `--dir` 共有・複製しない)は排他でなく抽象階層が異なる旨を `knowledge-construction.md` §0a と `with-knowledge.patch` 脚注で明文化。全集約による死蔵を回避。
  - **再現性の機構化**: `governance-check.yml` に lint-knowledge-loop `--self-test` / 雛形4スクリプト `--self-test` / Loop B `--store-only --strict` を配線。lint↔schema の必須6フィールド二重定義を `--self-test` 内 drift 検出で SSOT 化、lint↔CI 配線忘れも `--self-test` のメタ検査で再発防止。汎用雛形からペルソナ固有語彙(`sakamoto_*`)を除去し汎用フィールド名(`expressions`/`voice`)へ。
  - **量産時の注入を決定論化 (毎回の再現性)**: `render-combinators.py` に `with-knowledge.patch` の semantic handler と `--with-knowledge` フラグを追加。これまで他9 combinator が `apply_semantic_patch` の決定論ハンドラを持つ一方、knowledge-loop 注入だけハンドラ不在で AI 解釈依存(`ComposeError: unknown combinator` 経路)だった穴を塞いだ。注入内容(frontmatter `knowledge_loop` ブロック + `## ナレッジループ` 節)は同梱4スクリプト(`search_knowledge`/`build_index`/`record_usage`/`add_entry`)のみを参照し、harness-creator (旧 skill-creator) 内部(`ref-knowledge-loop`/`templates/`/Loop B/`--dir`)へ一切依存しない=配布スキル自己完結。冪等(再適用しても二重注入なし)。`run-build-skill` Step 10 のコピー対象を3→4スクリプトへ修正し注入本文と一致させ、KL 表記を `KL-001..007` へ揃えた。

### Added (2026-07-07 engine:task-graph 変種 = with-task-graph-goalseek build)

- **run-build-skill 0.3.0 — with-goal-seek の engine:task-graph 変種**: `brief.goal_seek.engine=task-graph` 指定時、checklist の `depends_on` 依存充足順消費 + self-reflect 追記 (発見タスクを単一 truth の checklist へ) の engine 変種を生成物へ焼込む。テンプレ 4 script (ENG-C01 `extract-ready-set-from-checklist.py` / ENG-C02 `build-self-reflection-entry.py` / ENG-C06 `extract-capability-dependency-graph.py` / ENG-C07 `build-capability-graph-knowledge-entry.py`) を `templates/task-graph-engine/scripts/` に新設し Step 10.6 (prose Step・CLI flag 非新設=A2 制約) で生成先へ同梱。`render-combinators.py` へ変種 3 サブセクション (配線/機械検査 consumption verifier/dependency graph knowledge consult) を注入、`lint-goal-seek.py` へ変種 self-test 3 検査 (engine enum / depends_on schema / verifier トークン)、ENG-C08 `lint-capability-graph-knowledge.py` (同梱+consult+source_ref の横断ゲート) を新設。schemas (`build-flags` engine enum / `goal-seek-loop` の `depends_on`・`engine`) を additive 拡張。

### Changed (2026-07-07 30思考法 elegant-review 反映)

- **max_loops×checklist 規模の bound 連動規則**: 1 周回 1 item 消費×消費完全性の拘束下では done 化 item 数 ≤ max_loops のため、engine:task-graph では `max_loops` を checklist item 数×1.5 目安へ設定する規則を配線 prose / `goal-seek-loop.schema.json` / `goal-seek-paradigm.md` へ明文化し、consumption verifier へ bound 不足の早期診断 (WARN) を追加 (checklist>max_loops で completed 構造的不能になる合成欠陥の封鎖)。
- **done 記述=発火条件の明文化**: item 完了の `status: done` 記述そのものが次周回 ready 再計算の入力=次 item の発火条件である連鎖 (完了記述→ready 再計算→次 item 発火) を配線 prose と `goal-seek-paradigm.md` engine 変種節へ明文化。
- **ENG-C08 同梱検査を byte-parity 化**: 存在のみ検査→テンプレ原本との byte 一致検査へ強化 (手改変 script の緑通過を封鎖)。`--self-test` (BUNDLED_SCRIPTS↔SKILL.md Step10.6 列挙 parity + `lint-goal-seek.py` との `_CONCRETE_TASK_GRAPH_ENGINE_RE` 定義 drift 検査) を新設。
- **task-graph トークン検査の scope 限定**: `lint-goal-seek.py` の変種トークン検査を全文 substring から配線セクション scope 限定へ (LS-01b と同型・本文引用による偽陰性経路を封鎖)。
- **内ループ手順 4 をローリング発火 (イベント駆動) へ**: `commands/capability-build.md` の task-graph route モード内ループを「batch 全完了待ちの周回再呼出し」から「done write-back (TG-C02) 完了そのものを発火条件に、in-flight 残を待たず TG-C01 再計算→新規 ready を即時 dispatch」へ明文化 (完了記述→ready 再計算→次 task 発火の連鎖。conflicts/file_ownership 衝突候補の delay 直列化は維持)。
- **route report 層の cycle-dir 対応 (証跡名前空間衝突の恒久解)**: 同一 plugin への複数 plan 並走で `eval-log/<slug>/build/` flat 共有が route report/task-state を相互上書きする衝突に対し、handoff `cycle_id` (resolve_build_dir 既設計) を consumer 側まで貫通 — `build-script-route.py` の inputs_consumed と `validate-route-build-reports.py` の期待パスを flat 規約ハードコードから実 reports_dir 由来 (`report_rel`/`_report_rel_dyn`) へ変更 (flat 既定では従来と同一=後方互換・cycle build で flat 宣言する偽 provenance は fail-closed)。

### Removed (2026-07-07)

- **ENG-C06 の `--strict` 予約 no-op flag**: 既定が最厳格 fail-closed で緩和も強化もしない死表面のため削除 (YAGNI)。

### Fixed (2026-07-07 plan 台帳 write-back)

- **with-task-graph-goalseek plan 台帳の実装追随**: 「単一truち」誤字全域 (plan 9 ファイル+coverage record)・envelope-draft version drift (1.1.0→1.2.0)・C07 write_scope の機構契約→挙動契約化 (add_entry.py 非依存の stdlib 内蔵を正)・C08 同梱検査 2 本→4 本 parity と 3 段 consult 設計の明文化 (goal-spec/inventory/spec)・C06 plugin-composition 走査宣言の実装整合・C01 exit code 記載 (読込不能=2)・coverage record の TESTS 主張をテスト実体 (ファイル名/ケース数) と一致へ修正。
- **with-task-graph-goalseek build 証跡の名前空間分離再建**: 別 plan (plugin-plans/harness-creator) との flat dir 衝突で汚染された本 plan の route report/task-state を、handoff へ `cycle_id: "with-task-graph-goalseek"` を付与して `eval-log/harness-creator/build/with-task-graph-goalseek/` へ再建 (route report 8 本 covered_task_ids 焼込・plan-node-verification 13 本実測生成・346 node を sync-task-state transition (未知 id fail-closed+require-covered) で replay・TG-C01 ready 0/TG-C08 completion_gate ok/validate-route-build-reports --complete valid)。

### Added (2026-07-06 elegant-review 整合改善)

- **run-build-skill/scripts の機能テスト 4 本**: `validate-naming.py` / `set-frontmatter-field.py` / `render-hook-skeleton.py` / `render-settings-proposal.py` へ `tests/scripts-plugins/` に計 48 テストを新設 (各 script 行カバレッジ 95% 以上・CL-8 自己適用)。

### Changed (2026-07-06 elegant-review 整合改善)

- **Cxx 識別子の namespace 凡例を新設**: `references/pipeline-boundary-contract.md` に PB-Cxx (契約系) / TG-Cxx (task-graph 実行系) / ENG-Cxx (生成 harness 同梱 engine 系) / route・component Cxx (plan-local・文脈語必須) の凡例表と「裸 Cxx 禁止」規約を追加し、plugin 内全 doc・script docstring・テスト docstring の裸 Cxx を修飾 (同一 token 異義の解消)。
- **task-graph route モード既定の doc 統一**: README 標準フロー Step2 / `pipeline-command-reference.md` / `pipeline-boundary-contract.md` E2 記述に残っていた旧既定「route 1 件ずつ `--route-id` 反復」を「`--handoff` 1 回でグラフ全体 (既定) / `--route-id` は段階 build 用 escape hatch」へ統一。2 ループ機構の narrative 重複は制御フロー正本 (`commands/capability-build.md`) への参照+契約不変条件のみへ縮約。
- **lint-matrix.json 拡充**: CI 実行中だが未登録だった `lint-agent-prompt-content.py` / `lint-prompt-placement.py` を ci context で登録し、hook 配線 lint (`lint-capability-manifest.py`) のスコープ外理由を $comment に明記。

### Fixed (2026-07-06 elegant-review 整合改善)

- **doc↔実装の記載不一致**: TG-C01 (`dispatch-ready-set.py`) の受理引数記載を argparse 実装 (`--task-graph`/`--task-state`/`--planner-root` のみ) に一致させ、`file_ownership` の機械導出規則 (= node の `write_scope` + route 消費 node は `build_target`) を明文化。
- **dangling lint 起動指示の除去**: 実体のない `lint-command-md.py` / `lint-prompt-md.py` / `lint-workflow-md.py` を「未実装のため起動しない」へ (SKILL.md / build-steps.md 両面)。
- **plugin.json**: description の欠字 (「単一truち」) と version drift (1.1.0 → 1.2.0 追随) を修正。
- **frontmatter argument-hint**: `/capability-build` の `--route-id` が optional (escape hatch) であることを明示。
- **CHANGELOG 順序回復**: 本 [Unreleased] 節を Keep a Changelog 準拠の最上部へ移動し、旧パス表記 (`plugins/skill-creator/knowledge/`) を現名へ修正。
- **render-hook-skeleton.py**: 生成 skeleton の TODO(human) 文言を `# IMPLEMENT:` へ変更 (repo 方針準拠)。

### Removed (2026-07-06 elegant-review 整合改善)

- **superseded テスト残骸**: `tests/scripts-plugins/test_harness_creator__render_combinators_r1_superseded.py.bak` (被参照ゼロを grep 実証のうえ削除)。

### Fixed

- **`with-run.patch` の世代ずれ解消 (`run` kind 描画失敗)**: semantic handler が旧世代の固定手順(`### Step 1/2/3` を `## 手順` アンカーへ)を注入しようとし、goal-seek 化済みの現 `_base.md`(`## ゴールシーク実行` を全 kind が継承)とアンカー不整合で `run` kind が必ず `ComposeError` で落ちていた。固定手順注入は goal-seek 原則「固定手順は書かない」と矛盾するため廃止し、run handler は run 固有 frontmatter(`effect`/`role_suffix`)付与のみに責務を限定。手順は `_base.md` から継承するため情報欠落なし。レビュー用 `with-run.patch` diff も実 semantic 挙動へ一致(diff↔handler SSOT)。これにより全 18 kind×フラグ組合せ(run/ref/wrap/delegate/assign-gen/assign-eval × none/knowledge/all)が決定論合成 PASS。

### Changed

- **post-build 検証を profile 制御へ変更**: `/capability-build` と `run-build-skill` の既定を `incremental` にし、変更時の内容評価を独立 evaluator 1 context (4条件+rubric、既存2 verdictへ分離) に集約。思考リセット+30思考法3並列+rubric evaluator+最大3周は `exhaustive` 明示時だけにした。
- **live-trial 依存を Skill 単位へ縮小**: package sidecar の任意 `skill_dependencies` で `depends_on` を対象 Skill ごとの部分集合へ射影し、boot と behavior closure が同じ依存だけを load/hash する。無指定 package は従来どおり全 direct dependency を使う。
- **harness-creator native manifest 正規化**: `distributable` / `entry_points` / `requirements` を `references/package-contract.json` へ分離し、Claude plugin validator が受理する native manifest にした。
- **rubric 構造再編**: 単一 rubric から「共通核 + kind 固有 addendum」構造へ再編し、target_type ごとに必要項目を最小化。
- **validate-build-trace.py 汎化**: skill 専用検証から kind 対応の汎用検証へリファクタし、7 種すべての build trace を検証可能にした。

### Status

実装済み・版確定待ち。次回リリース時に版番号を確定して本セクションを正式リリースへ昇格する。

## [1.4.53] - 2026-10-31

- プラグイン全体の契約テストで件数の固定値をやめ、Claude/Codex の定義ファイル・監査結果・配布登録の集合を照合する。flyer-studio の追加後も全プラグインを検査し、契約や登録の欠落を検出する。

## [1.4.52] - 2026-10-30

HarnessHub の作業ツリーにだけあった 2 つの作業 (rubric 改正の自動ドラフトの改良と、agent の `tools-inherit`) を、正本の規約に合わせて取り込んだ版。

- `run-skill-rubric-governance`: SessionEnd hook の `aggregate-evals.py` を 0.3.0 にした。4 つの入力源 (`EVALS.json` の旧 `evaluations`・score ログ・content-review の verdict・live-trial の verdict) から出した異常を、前の日までの最新の自動ドラフトに埋めた観測と比べ、new・changed・retired があるときだけ `<date>-rubric-update.md` (`kind: rubric-anomaly-delta`) を書く。変化が無ければ書かない。同じ日の 2 回目以降は、観測が変わったときだけ今日のドラフトを上書きする (今日のドラフトを前回の観測にすると、上書きで 1 回目の New の根拠が消える)。前回の観測は書込先とそれより優先する置き場からだけ読み、全 project が共有する退避先の履歴は読まない。
  - 入力源のどれかが読めない・壊れているときは、前回の観測を変えずに exit 0 で終え、理由を stderr に出す。欠けた入力で「異常が消えた」と誤って記録しないため。
  - 書込先ごとに待たない lock を取り、使用中なら書かずに終える。書き込みは一時ファイルからの置き換えにした。marker 行の無い同名のファイル (手書き) は上書きしない。
  - score は percent と ratio の宣言に従って 0..1 にそろえる。content-review の 2 ファイルは `skill_md_sha256` で 1 回のレビューとして数え、digest の無い記録は捨てずに件数をドラフトに出す。live-trial の run_id は先頭 8 桁の日付だけを必須にした。
  - 書込先 (plugin の外の `$CLAUDE_PROJECT_DIR/.claude/state/harness-creator/proposals/`)、`--list-proposals`、未知の引数での exit 2 は変えていない。SKILL.md・`R1-govern.md`・`version-rules.md`・`EVALS.json` の説明を新しい挙動に合わせた。
- `run-build-skill`: agent の tools の宣言を「`tools` か `tools-inherit: true` のどちらか一方」にした。`tools-inherit` は明示したときだけ使う。既定は従来どおり `tools: Read` である。
  - `capability-manifest.schema.json` の kindAgent を、`tools` (文字列か配列) と `tools-inherit: true` の oneOf にし、`isolation` を必須にした。
  - `build-subagent.py` に `--isolation` (assign-* は既定 fork、ほかは inherit) と `--tools-inherit` を足し、`kind: agent` を出す。`version` と `owner` は SKILL.md から同じ規則で引き継ぎ、無ければ書かない (推測で補わない)。advisor と `--tools-inherit` の組み合わせは exit 2 で止める。引用符の無い値に付いた行内コメントが frontmatter の値に混ざる誤りを直した。
  - `lint-agent-prompt-content.py` (`AGENT-FRONTMATTER-TOOLS`) と `validate-build-trace.py` を同じ規則に揃えた。両方の併記・`true` 以外の値・空・`tools: inherit` を拒否する。
  - `agent-template.md` に tools の宣言の判定表を、`build-steps.md` に新しい引数と生成される frontmatter の例を足した。

## [1.4.51] - 2026-10-30

HarnessHub にだけ残っていた plugin の写しの変更を、正本 (harness-dev) へ移した版。

- `run-elegant-review`: verdict を作る `build-verdict.py`、人が読むレポートを作る `build-review-report.py`、Phase 1→2→3 の順序を検査する `validate_phase_order.py` を足した。`validate-paradigm-coverage.py` は、finding の `condition` (4 条件) と `condition_signal` (機械観測 signal) の対応を、1 つの対応表 (`SIGNAL_TO_CONDITION`) で検査する。古い run への免除には期限を設け、`--strict-signal` で免除なしの検査もできる。findings・verdict の schema と template、5 つの分析 agent の記述をこれに合わせた。
- `run-skill-live-trial`: verdict を作る経路を `build-live-trial-verdict.py` の 1 本にまとめた。scenario の契約 (`validate-live-trial-scenario-contract.py`)、時間とトークンの予算 (`validate-live-trial-resource-budget.py`)、goal_seek の履行の証跡 (`validate-goal-seek-evidence.py`) を検査する script を足した。verdict の schema に、独立した評価者 (`fresh-independent-context`) による goal の評価と、scenario が求める観測と実際の観測の突合を記録する欄を足した。`plan-live-trials.py` は、scenario の正本にある現行の `scenario_id` と照合し、消えた scenario や変わった scenario の PASS を再利用しない。
- `emit-improvement-handoff.py`: schema 1.1.0 にした。各 finding に処置 (`applied`・`deferred`・`rejected`) と、その根拠の参照を必須にした。旧形式での新規の出力は拒否する。
- `validate-plugin-package.py`: 500 行の分割規約で生まれる import 専用の補助モジュールを、PKG-006/007 が実行の入口と誤認しないようにした。
- `validate-route-build-reports.py`: route の ID の重複を拒否する。
- `delegate-codex-skill-review`: 外部 CLI agent の使い分けガイド (`external-cli-agents-guide.md`) を足した。
- `run-skill-feedback` と使い方の例 (`command-usage-prompts`): 要望の必須項目を「要望タイトル・要望種別・やってほしいこと」の 3 つに絞った。使い方の例は、対話と同定の手順を正本 (`doc/notion-schema/skill-list.schema.json` の `feedback_protocol`) への参照に置き換え、重複を減らした。

## [1.4.50] - 2026-10-26

- リリース生成器による配布版の採番を記録した。

## [1.4.49] - 2026-10-19

- リリース生成器による配布版の採番を記録した。

## [1.4.48] - 2026-10-12

- 版番号だけを上げた。中身は 1.4.47 と同じ。利用者の手元の local marketplace には、1.4.47 の版番号のまま中身の違うもの（PR #85 の途中の作業ツリー）が入っていた。同じ版番号で中身が2通りあると、どちらが入っているかを版で見分けられないので、区別のために上げた。

## [1.4.47] - 2026-10-11

1.4.46 の後の変更をまとめる。git に版上げの記録が無いので、1.4.46 との境界は commit の日付で近似した（2026-10-11 の commit と、その後のまだ commit していない変更を本版に入れる）。下の 2026-10-12 の3節は `[Unreleased]` から移した（文面は変えていない）。

### Changed (2026-10-11 package 検査・検証の義務・生成器の入力検査, 独立レビュー i・j 回目の指摘)

- **digest から生成物を外す**: `scripts/feedback_contract_ssot.py` と PKG-003 は、`__pycache__`・`*.pyc`・`*.pyo`・`.DS_Store` を digest に含めない。正本と写しで別々に生成されると、中身が同じでも fingerprint がずれ、PKG-003 の偽陽性になっていた。
- **`validate-plugin-package.py`**: PKG-005 は、agent の frontmatter の name がファイル名と一致すること、SKILL.md の `subagent_refs` が指す agent が実在することを検査する。PKG-006 は `hooks/hooks.json` を読み、hook の実体と照合する。`package_mode` が範囲外なら bundle として全 check を流し、PKG-002 で fail にする。
- **package 検査の集約と表示**: `aggregate-pkg-findings.py` は `--run` と `--phase` を必須にし、ログの無い必須 ID を fail にする。`lint-pkg-009.py` は常に result JSON を出す。`sandbox-plugin-lifecycle.py` は名前空間のディレクトリも消し、終了コードを 0 / 1 / 2 にした。`render-pkg-findings.py`（0.2.0）に終了コード 2 を足した。
- **package 検査の SKILL.md・R1・評価者の契約**: 条件の表を、script が判定するものと評価者が判定するものに分けた。`fail_fast` をやめ、location を絶対パスにした。`pkg-batch/` を足し、`rubric_refs` を `reference_refs` に移した。
- **`audit-capability-parity.py`**: 型の崩れた manifest を ERROR にする。終了コードは 0 / 1 / 2。
- **`sync-plugin-platforms.py`**: write-scope を宣言し、lock を取る。不正な repo-root は終了コード 3。
- **検証の義務と証跡**: `derive-verification-contract.py` は checker のパスを実物から解決する。`plan-verification-obligations.py` に終了コード 2 を足した。`derive-route-build-obligations.py` は repo の外のパスを拒み、id の衝突を終了コード 2 にする。`record-verification-evidence.py` は fingerprint の形を確かめ、evidence-dir の外へ書かず、NaN と inf を拒む。
- **生成器**: `build-subagent.py` は `--skill-name` を検証し、frontmatter の値の引用符を `_unquote_scalar` で外す。助言役（advisor）が書き込みの tool を持つと終了コード 2 で止める。`render-combinators.py` は `--language auto` に `--target-skill` を求め、日本語の Key Rules の anchor を `## 守ること` にした。節の置き換え（`_replace_section`）はコードフェンスの中を見出しとみなさない。`templates/` の見出し `## 注意点` を `## つまずきやすい点`（BD-002 の日本語の正規形）にし、`ja-contract-policy.md` に gotchas の行を足した。
- **`render-findings-score.py`**: header と終了コードを足した。日本語の Key Rules の見出し（`KEY_RULES_HEADING_JA`）を照合し、コードフェンスの中の見出しは数えない。
- **lint**: `lint-goal-seek.py` は終了コード 2 を足し、AST で検査し、root の外を指す symlink を拒む。`lint-knowledge-loop.py` と `sync-task-state.py` に終了コード 2 を足した。`sync-task-state.py` は `plugin_resources.py` が無い配置でも import で落ちない。`lint-capability-manifest.py` に header を足した。`lint-skill-runtime-profiles.py` は終了コード 2 を足し、写しの陳腐化を検査する。
- **`run-build-skill/scripts` の8本**: PEP 723 の header を足した。
- **`plugin_resources.py`**: resolver を、読み込んだ file の path ごとに持つ。共有の名前で `sys.modules` に登録すると、別の plugin root から読んだ resolver どうしが上書きし合い、呼び手の root を取り違えていた。
- **`scripts/extract-plugin-root.py`（0.2.0）**: 他プロジェクト専用の登録しか無い `<plugin>@<marketplace>` は、cache の `<marketplace>/<plugin>/` の下を version を問わず除く。同じ marketplace に有効な登録があれば、除くのはその installPath だけにする。同じ X.Y.Z なら正式版を prerelease より先に選ぶ。
- **写しの追従**: `validate-inline-goal-seek-anchor.py`（`run-skill-feedback` の正本と `templates/goal-seek-runtime/` の写し）と `vendor/prompt-creator/verify-completeness.py` を更新した。
- **rubric の文書**: `ref-skill-design-rubric` の SKILL.md（0.2.0）・R1・`rubric-rationale.md` を直し、`references/CHANGELOG.md` に 1.2.0〜1.5.0 の節を足した。`run-skill-rubric-governance` の SKILL.md と `governance-board.md` に、発効の順序と巻き戻しの節を足した。`lint-matrix.json` の文言を直した。
- **外部変更ガード**: repo 側の guard runtime が、正規のコマンドかどうかを語の形と実パスで判定するように作り直されたので、`artifact-delivery.json` の guard runtime 固定値（`runner_sha256`）を合わせた。

### Changed (2026-10-11〜12 rubric 1.6.0 と、rubric の再評価・lint の ratchet)

- **rubric 1.6.0（PROP-2026-10-11-HK001-POSTTOOLUSEFAILURE、minor、`sunset_days` 0）**: HK-001 が認める hook の event に `PostToolUseFailure` を足した（10値）。hooks.json が配線しているのに high で落ちる誤検出を直した。check だけが書き換わって `RUBRIC_DRIFT` になっていた状態を、rubric の変更の手順に乗せ直した。L2 の pin を 1.6.0 にし、hash を合わせた。提案は `status: pending`（承認待ち）。`capability-manifest.schema.json` の `kindHook` の enum に `SessionStart` を足し、`tests/test_hook_event_vocabulary_parity.py` で hook の event の語彙の一致を固定した。
- **`diff-rubric-impact.py` の読み方と向き**: score ログ（`*-score.jsonl`）だけを再帰で読み、score の無いレコードは数えない（`skipped_no_score`・`skipped_invalid`・`unreadable_logs` で報告する）。数えられるレコードが0件なら終了コード 2。変更の向きは、add を厳格化、remove を緩和とし、modify は `change.direction` で決める（無ければ厳格化とみなし、`direction_source: assumed` を付ける）。`impact_model` は厳格化で `worst_case_tightening`、緩和で `relaxation_no_new_failures`。flip_rate が 0.30 を超えると `exceeds_flip_rate_limit` を立てる（猶予と board の招集の根拠で、bump は決めない）。緩和の bump の下限は下の 2026-10-12 の節、severity が不明なときの重みと、bump を2か所に書いたときの扱いは下の第三者レビューの節（0.5.1）。
- **`lint-rubric-violation.py`（0.2.0）**: score ログだけを読み、rule ごとに数える。終了コードは 0 / 2。
- **`lint-goal-seek.py`**: 配線の warning を ratchet にした（2026-10-10 の実測の37件で固定）。`--baseline` は (path, 規則) の組で、載せられる規則は6種だけ。`fixtures/` は走査しない。`--no-goal-seek` が外すのは render 時の配線だけで、lint の合否は変えない。repo 外の生成物では warning のままだが、repo 内に入った配線の無い loop 系スキルは、plugin を問わずこの ratchet が exit 1 で落とす。harness-creator のスキルは `GRANDFATHERED_WARNINGS` に根拠付きで登録するか配線を戻し、ほかの plugin のスキルは baseline に追記できないので配線を戻す。このことを、SKILL.md・`goal-seek-paradigm.md`・`build-flags.schema.json`・`doc/harness-creator-完全解剖.md` にそろえて書いた。
- **`render-findings-score.py`**: 壊れた rubric の扱いは下の第三者レビューの節。検索の段の script を、名前に search を含むものに加えて、frontmatter の `script_refs` で宣言し重みの表（`*WEIGHTS = {...}`）を持つものも認める。動詞の命名規約に合わせて改名した script が、中身を変えずに FAIL に落ちていた。
- **`lint-matrix.json`**: 各 lint に `owner_plugin` と `script_path` を足した。`tests/test_lint_matrix_script_locations.py` が、`script_path` の実在、basename と `script` の一致、`owner_plugin` と配置の整合を照合する。
- **`lint-skill-runtime-profiles.py`**: `FORK_TOOLS_BASELINE` を両方向の ratchet にした（テストを足した）。
- **`plugin_resources.py`**: `forward_external_intelligence(namespace, *, provider=...)` の provider を呼ぶ側が渡す。`build-external-intelligence*.py` の2本は `provider="skill-governance-adapters"` を渡す。
- **文書**: `pipeline-boundary-contract.md` の PB-C を、実在の10件（01・02・04〜11）の列挙にした。03 は欠番で、採番し直さない。`build-steps.md` の script の type に、状態を書き換える動詞の sync・install・record・manage・migrate を足した（28章 §4.1 の13の動詞に追従）。grace_period は major は14日以上、minor は7日以上、patch は0日にした（would_flip が0の緩和の minor は、理由を記録すれば0日でよい）。`wrap-git-commit-safe` の `resource-map.yaml` を第13条の形にした。
- **script の header**: 設計書28章の実行コンテキスト（§2・§3）に合わせて、`# contexts:` を直した。`install-local-plugins.py`・`manage-build-lease.py` は hook から呼ばれないので、`[C, E]` から `[A, E]` にした。`sync-native-surfaces.py` は SessionStart の hook から1セッションに1回だけ回るので C を残し、`[A, C, E]` にした。
- **自動ドラフトの追跡**: plugin のツリーに commit されていた rubric 提案の自動ドラフト24件（2026-07-11〜2026-10-10）を追跡から外した（書き先は下の 2026-10-12 の節）。
- **外部変更ガード**: `artifact-delivery.json` の `runner_sha256` を、いまの guard runtime に合わせた。

### Fixed (2026-10-12 緩和の required_bump を最低 minor にする, run-skill-rubric-governance のレビュー指摘)

`diff-rubric-impact.py` は、緩和の提案に提案の bump をそのまま `required_bump` として返していた。閾値や severity を下げる緩和を patch で出すと `required_bump` も patch になり、semver 規約の「内容を変えるなら最低 minor」と食い違っていた。bump の値も確かめていなかった。

- **緩和の下限**: `required_bump` は、厳格化なら major、緩和なら提案の bump と minor の大きい方にした（`diff-rubric-impact.py` 0.5.0）。提案の bump が届かないときは stderr に警告を出す。下回ってよいのは文言だけの patch と緊急パッチ（`emergency: true`）だけで、承認者が rubric.json の差分で確かめる。
- **bump の検証**: bump が無いときや major・minor・patch 以外のときは、`required_bump` と比べられないので exit 2 で止める。
- SKILL.md、`references/version-rules.md`・`governance-board.md`、`prompts/R1-govern.md`、`templates/proposal.json` の notes、27章 §6 を同じ規則にそろえた。

### Fixed (2026-10-12 rubric 提案の自動ドラフトを plugin の外へ書く, SessionEnd hook の書き先の根本策)

SessionEnd hook（`aggregate-evals.py`）は、セッションを終えるたびに `skills/run-skill-rubric-governance/proposals/<date>-rubric-update.md` を plugin の tracked ツリーへ書いていた。そのため、作業ツリーが常に dirty になり、install copy にも混ざっていた。

- **書き先**: `HARNESS_CREATOR_PROPOSALS_DIR` があればそこだけに書く。無ければ `$CLAUDE_PROJECT_DIR/.claude/state/harness-creator/proposals/` に書き、書けなければ `$XDG_STATE_HOME` か `~/.claude/state` の `harness-creator/proposals/` へ退避する。`$CLAUDE_PROJECT_DIR` が plugin 自身を指すとき（plugin を cwd にしたセッション）も、plugin の中の候補は外すので、plugin のツリーには書かない。
- **読む側**: `aggregate-evals.py --list-proposals` が、新しい置き場と従来の `$SKILL_DIR/proposals/` の両方を JSON で一覧し、`generated` で自動ドラフトかどうかを示す。SKILL.md の局面カタログ、`prompts/R1-govern.md`、`references/version-rules.md` に置き場を書いた。手書きの提案は従来どおり `$SKILL_DIR/proposals/` に置く。Bash から手で流すと `CLAUDE_PROJECT_DIR` が無く、hook が project の state に書いた自動ドラフトを見落としていた。そこで `CLAUDE_PROJECT_DIR` が無いときは、cwd と git の作業ツリーの root（`.git` のあるディレクトリ）を project とみなし、その state も読む（`aggregate-evals.py` 0.2.0）。推し量った置き場は読む側だけで使い、書き先には足さない。
- **追跡しないもの**: repo の `.gitignore` に `.claude/state/` と `plugins/harness-creator/skills/run-skill-rubric-governance/proposals/*-rubric-update.md` を足した。手書きの提案はこのパターンに一致しない。`build-plugin-release.py` の marker による除外は、手元に残った旧生成物への防御として残し、marker が生成器の文言と一致することをテストで照合する。
- `plugin-composition.yaml` の outputs の `proposals/*.md` を概念名 `rubric-update-proposals` にした（plugin の中のパスではないため）。

### Fixed (2026-10-12 run-skill-update-notifier の通知の表示経路と作者向けの文言, content-review iteration 2)

content-review の iteration 2 で出た3件（medium 2件・low 1件）を直した。指摘の全文は `eval-log/harness-creator/run-skill-update-notifier/content-review/rubric-verdict.json` の `feedback_loop.negative_feedback`。

- **通知が利用者に届くようにした**: PostToolUse の hook の素の stdout は debug log に行くだけで、利用者にも Claude にも見えていなかった。`hook-notify-skill-end.py` は通知を `{"systemMessage": "<plugin>: <1行>"}` の JSON 1個として stdout に出す。Claude への文脈（`additionalContext`）は付けない。通知が無いときは何も出さない。文書の「表示先は hook の扱いに従う」は、実際の表示経路（`references/output-format.md`「表示経路」が正本）に書き換えた。hook のテストは stdout を JSON として読み、`systemMessage` を照合する。
- **文言を作者向けにした**: 比べているのは同じツリーの plugin.json の version と CHANGELOG 先頭の版なので、食い違いは作者の書き忘れになる。通知は向きごとに「plugin.json の version が CHANGELOG より古い。version の上げ忘れの可能性」「CHANGELOG が plugin.json の version より古い。CHANGELOG の節の足し忘れの可能性」と出し、ラベルも `plugin.json:` / `CHANGELOG:` にした。semver として読めない値は「版を比べられない」とだけ出し、値は書かれたまま表示する。利用者に更新を促す `/skill-update` の案内は消した。status は `update-available` を `manifest-behind`、`up-to-date` を `in-sync` に改め、`changelog-behind`・`not-comparable` を足した。ネットワークに出ないので到達しない `offline` は外した。Stage 2 の記載は SKILL.md の範囲の1か所だけにし、Purpose に通知の相手（作者）を1文足した。`output-format.md` の例の表は、テストが読んで実装の出力と照合する。
- **書き込み検査の抜け道を塞いだ（IN3）**: AST 検査が、書き込みの flag を付けた `os.open`、`os`・`shutil` からの from-import と別名 import、keyword で渡した書き込み先、`subprocess`・`os.system`・`os.exec*` などの別プロセスの起動、`from os import *`・`getattr(os, ...)`・`__import__`・importlib を拾う。hook の2本は、`subprocess.run` の argv が `python3` と `str(NOTIFIER)` で始まり、NOTIFIER が同じディレクトリの `notifier-check.py` を指すことを確かめる。書き込みと起動の呼び出しの件数は、scripts の3本すべてで固定した。

### Fixed (2026-10-11〜12 run-skill-update-notifier の snapshot の key と、session ごとの重複抑止)

`notifier-check.py` の refresh と notify を直した。この PR の前の回で直したが、CHANGELOG に書き漏れていた。

- **snapshot の key**: snapshot の key を、ディレクトリ名から plugin.json の `name` にした（読めなければディレクトリ名）。hook は skill 名の `<name>:` から plugin を引く。key がディレクトリ名だと、install 先（`~/.claude/plugins/cache/<marketplace>/<name>/<version>/`）の親を走査したときに key が版名になり、notify が常に何も出していなかった。
- **同じ name が複数あるとき**: install 先には版ディレクトリが並ぶので、同じ name のディレクトリが複数出る。`_candidate_rank` が次の順で比べて1つに決める。
  1. `--plugin-root` で直接渡したもの（hook が渡す、いま動いている plugin）
  2. plugin.json の version が semver として読めるもの
  3. その version が semver で大きいもの（文字列の順だと 1.4.9 が 1.4.43 より後になる）
  4. パスが辞書順で後ろのもの
- **session ごとの重複抑止**: 以前の文書は1セッション内で通知が重複しないと書いていたが、script には重複抑止が無かった。hook が payload の `session_id` を `--session-id=<id>` で渡し、notify は同じ session で同じ plugin を2度通知しない。記録は cache の `notified.<plugin>` に `session_id` と `last_notified_at` を残す。記録するのは表示の後である。`session_id` の無い payload では抑止しない。
- **refresh で記録を消さない**: refresh は cache を書き直すときに `notified` を引き継ぐ。消すと、session の途中で 24h の TTL を跨いだときに同じ通知がもう一度出る。

### Fixed (2026-10-12 run-skill-update-notifier の SKILL.md を、実際の分岐と配線に合わせる)

SKILL.md の記述のうち、`notifier-check.py` の実際の分岐や hook の配線と食い違っていたところを直した。

- **Runtime root contract**: frontmatter に `runtime_root_policy: host-skill-path` を足し、本文に `## Runtime root contract` 節（`<!-- runtime-root-contract:v1 -->`）を足した。Claude Code では `CLAUDE_PLUGIN_ROOT` を plugin root として使う。Codex では、SKILL.md の absolute path から plugin manifest を持つ祖先を探して `PLUGIN_ROOT` を決める。cwd からは推測しない。`prompts/` もこの契約を継承する。局面カタログのコマンドは `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` から始まる絶対パスで書いた。Checklist の refresh には、cwd 基準の `plugins/` ではなく、plugins/ と自 plugin の root を絶対パスで渡すと書いた。
- **cache を読めないときと、読めるが書けないときを分けた**: 以前の Key Rules 2 と criteria の IN1 は、オフラインや権限不足を含むどの分岐でも no-op になると書いていた。実際の `notifier-check.py notify` の動きは次のとおり。
  - cache を読めなければ何もしない。
  - 読めるが書けなければ、通知を表示し、通知済みの記録だけを飛ばす。記録するのは表示の後なので、書けなくても通知は失わない。

  Key Rules 2・IN1・Checklist の最終項をこの分岐に合わせた。ネットワークに出ないので起きない「オフライン」は、Key Rules 2 と IN1 から外した。Key Rules 3 の stdlib の一覧は、scripts が実際に import するもの（argparse・datetime・json・os・pathlib・re・subprocess・sys）に合わせ、使っていない `urllib.request` を外した。
- **Gotchas**: 実際の動きから出る制限を足した。
  - cache に書けないと、通知済みの記録（`notified.<plugin>`）が残らない。そのため重複抑止が働かず、同じ session でも Skill を使うたびに同じ通知がもう一度出る。
  - 重複抑止の記録は、plugin ごとに最新の session の1件だけである。2つの session が同じ plugin を交互に使うと、通知がもう一度出る。
  - install 先では、snapshot に入るのは自 plugin（harness-creator）だけで、他の plugin の Skill には通知が出ない。
  - **Codex では通知が自動で出ない**。Codex に配線されるのは UserPromptSubmit の cache-refresh だけで、PostToolUse（matcher=`Skill`）の notify-skill-end は Claude Code 専用である（`.codex/hooks/registry.json` の products が `claude` だけ）。Codex で通知を見るには、`notifier-check.py notify` を明示して起動する。

### Fixed (2026-10-12 第三者レビューの指摘を直す)

- **`aggregate-evals.py`（0.2.1）**: 引数があるときは `--list-proposals` だけを受ける。`--help` は usage を出して exit 0、知らない引数や綴りの誤りは exit 2 で、何も書かない。以前は知らない引数でも hook の経路に進み、提案を書いていた。hook は引数を渡さないので、hook の挙動は変わらない。
- **`diff-rubric-impact.py`（0.5.1）**:
  - 最上位と `change.bump` の両方に bump があり、どちらかが不正か値が違うときは exit 2 で止める。以前は `change.bump` だけを使っていた。
  - 厳格化で `change.severity` が無いか、high・medium・low 以外のときは、一番重い重み（high の -20）で見積もり、stderr に warning を出す。以前は黙って medium で見積もっていた。
  - 厳格化の見積もりに使った severity の重みを、出力の `severity_weight` に出す。その出どころを `severity_source` に出す。`severity_source` は、`change.severity` どおりなら `declared`、分からず一番重い重みにしたなら `assumed` で、`direction_source` と同じ流儀にした。緩和は重みを使わないので、どちらも null。以前は、推し量った重みが stderr にしか残らなかった。`prompts/R1-govern.md` は、`severity_source: assumed` のときも `uncertain` を付け、`change.severity` を書いて流し直す。
- **`lint-skill-runtime-profiles.py`**: workflow manifest の top-level が object でないとき（配列など）も、traceback で落ちない。`manifest の top-level が object でない (<型>)` という finding を出して、exit 1 で止める。
- **`build-subagent.py`**: allowed-tools の項目に付いた引用符（`- "Write"`・`["Write"]`・`Read "Write"`）を外してから、書き込みの道具かどうかを判定する。以前は引用符が付いたままの名前で比べていたので、advisor に書き込みの道具が付いていても検出をすり抜けていた。
- **`notifier-check.py` の cache の保存**:
  - 固定名の `version-snapshot.tmp` をやめ、呼び出しごとの名前で排他的に作った一時ファイルを、replace で置き換える。固定名だと、同時に動いた2つが同じ一時ファイルを書き合い、片方の replace が一時ファイルを持ち去ったあとで、もう片方の replace が失敗して保存が飛んでいた。失敗したら自分の一時ファイルだけを消し、通知は出したまま exit 0 で終わる。
  - 防ぐのは、この保存の失敗だけである。cache を読んでから保存するまでに lock が無いので、並行に呼んだときの lost update は残る。後から保存したプロセスが先の記録を上書きするので、重複抑止の記録が消え、同じ通知がもう一度出る。lock は入れていない。
  - docstring にこの限界を書いた。引数の誤り（mode が無い・知らない mode・notify の `--plugin` が無い）は argparse が usage を出して exit 2 にする（`--help` は exit 0）ことも書いた。
- **`render-findings-score.py`**: 壊れた rubric（JSON でない、必須キーが無い、型が違う）を、合成の前の各ファイルと合成の後の rubric の両方で検証する。理由を stderr に出して exit 2 で止まる。以前は、合成の途中で Traceback を出して落ちることがあった。
- **`manage-build-lease.py`**:
  - owner-token 形式の lock は、pid の生死を見ず、TTL を過ぎたときだけ回収する。lock の pid は、呼ぶたびにすぐ終わる CLI のものなので、生きた build でも死んでいる。以前は、同じ host の2回目の acquire が、生きた build の lock を奪っていた。legacy lock（owner_token の無い形式）は今までどおり、TTL を過ぎたときか、同じ host で pid が死んでいるときに回収し、owner-token 形式へ移す。owner-token 形式の lock に止められたときの remediation（release か TTL の失効を待つ）を足した。
  - `--lease-seconds`・`--lock-ttl-seconds` が 0 以下のときは exit 2 で止める。0 以下だと、経過0秒の生きた lock まで孤児とみなして奪えてしまう。
  - 配列や非 UTF-8 の discovered-task form は、traceback で落ちずに、認可に数えない。stderr に warning を出し、graph_hash の mismatch の出力では `invalid_forms` に名前を出す。
  - renew の docstring を、owner_token の一致だけで判定する実装に合わせた。
  - `references/pipeline-boundary-contract.md` の表の2か所（`.build.lock` の行と、build 開始ゲートの行）を、「pid 生存判定は legacy lock だけ」に直した。
- **`sync-native-surfaces.py`**:
  - codex_project_settings の child の `--json` report が object でない（stdout が空・JSON でない・配列など）ときは、理由付きの invalid（exit 3）を返す。以前は AttributeError の traceback で exit 1 になり、drift（exit 1）と区別できなかった。
  - 読めない check のあとに apply へ進まない。以前は、check の child が exit 1 で終わると、report が読めなくても drift とみなして apply に進み、synced を返していた。apply の child の report が object でないときも invalid にする。
  - `--lock-ttl` が正の有限値でないときは exit 2 にする。
- **`ref-cross-platform-runtime`**:
  - Runtime 判定の雛形を、`python_cmd` に名前（`python3` | `python` | `unknown`。path ではない）を返す形にした。探す順は、Windows が python → python3、ほかが python3 → python で、`references/os-matrix.md` と設計書22章に合わせた。雛形の見出しを「script に貼る雛形」にした。
  - `.sh` を配布しない範囲を、生成・検証・adapter・hook の処理（設計書28章 §3.2 の L2）に限った。install などの lifecycle の `.sh`（L1）は対象の外と、Key Rules・Gotchas・`os-matrix.md`・`forbidden-clis.md` に書いた。
  - OS の判定は、Skill 本文では `uname -s` の注入（設計書22章）、script の中では `platform` と `shutil.which` で行う、と Key Rules に書いた。
  - `forbidden-clis.md` が正本としていた、存在しない `plugin.json` の `requirements.external_clis` を、設計書22章の「許可 CLI ホワイトリスト」に直した。`lint-forbidden-deps.py` は、いまは読む先の `plugins/skill-governance-lint/manifest.json` が無いので、検査せずに SKIP で exit 0 を返すと書いた。
- **run-build-skill の Step 12 の番号と合流先**:
  - SKILL.md の本文に「### Step 12.7: ユーザー選択範囲だけの有界改善」を足し、`workflow-manifest.json` の `bounded-improvement` と対応させた。Step 12.6 の見出しから改善を外し、「選択時のsemantic診断」にした。
  - Step 12.45 の段を差し込んだときに残った、Step 番号のずれを直した。共通の合流先を「`usable-draft-proof` (Step 12.4) → `artifact-present-handoff` (Step 12.45) → `diagnostic-choice` (Step 12.5)」とし、`workflow-manifest.json` の Step 0 の note も同じ合流先にした。usable-draft proof を再検証する主体は、実装どおり `build-improvement-gate.py` とした。毎回の判定で、提示の receipt と診断の選択を検査するより前に、artifact の sha、validator の sha、validator の再実行を確かめる。proof を作れない kind は Step 12.45 へ進まない。
  - plugin の `references/capability-build-runtime-contract.md` で、承認 receipt の正本を Step 12.6 にし、usable-draft handoff の再検証の主体を `build-improvement-gate.py` にした。`doc/harness-creator-完全解剖.md` の Step の表は、12.6 を semantic 診断（`build-improvement-gate.py` → `build-review-launch.py` → `elegant-initial-draft-evaluator`）、12.7 を有界改善（phase は `bounded-improvement`）と書き分けた。
  - `lint-goal-seek.py` が `### ゴールシーク配線` の不在を warning で検査する、という記述に「repo 内では、未登録のものを ratchet が exit 1 にする」を補った。
- `--no-goal-seek` の文書と、`# contexts:` の直しは、上の 2026-10-11〜12 の節に書いた。

## [1.4.46] - 2026-10-10

1.4.44 からの変更をまとめる（1.4.45 は節を持たない）。git に版上げの記録が無いので、1.4.47 との境界は commit の日付で近似した（2026-10-10 の commit の分を本版に入れる）。

### Changed

- **`scripts/extract-plugin-root.py`**: 他プロジェクト専用（`scope` が `project` / `local`）の install 先を、sibling と cache fallback の候補からも除く。同じ path に有効な登録があれば、共有 install として許可する。
- **`scripts/plugin_resources.py` を新設**: 兄弟 plugin の root を `resolve_root` で解決し、同梱の resolver が無いときは `ResolverUnavailable` を投げる。`sync-task-state.py`・`build-external-intelligence*.py`・`lint-knowledge-loop.py`・`lint-pkg-009.py`・`run-pkg-015.py`・`sandbox-plugin-lifecycle.py` が個別に持っていた importlib の読み込みを、これに置き換えた。shebang と実行ビットを付けた（PKG-007）。
- **`run-skill-create` の workflow-manifest**: 兄弟の root を `SIBLING_PLUGIN_ROOT=… && python3 …` の形で渡し、lint の段の `fatal_exit_codes` を `[1, 2]` にした。
- **`run-plugin-package-check` の SKILL.md**: `script_refs` を足した。
- **`run-build-skill` の SKILL.md**: frontmatter から `../../scripts/plugin_resources.py` を外した。
- **`wrap-git-commit-safe`**: `references/resource-map.yaml` を新設した。
- **`lint-skill-runtime-profiles.py`**: anchor の写しとして skill に同梱した写しも認め、正本との byte 一致を求める。テストを足した。
- **rubric 提案の自動ドラフト**: SessionEnd hook が plugin のツリーに書いた 2026-10-06〜2026-10-10 の自動ドラフトが commit に入った（1.4.47 で追跡から外した）。

## [1.2.0] - 2026-07-02

### Changed

- **plugin 改名: `skill-creator` → `harness-creator`** (機械可読対応: `{"old": "skill-creator", "new": "harness-creator", "old_underscore": "skill_creator", "new_underscore": "harness_creator", "old_ja": "スキルクリエイター", "new_ja": "ハーネスクリエイター", "kit_old": "skill-creator-kit", "kit_new": "harness-creator-kit", "enabled_plugins_key_old": "skill-creator@harness", "enabled_plugins_key_new": "harness-creator@harness"}`)。
  理由: 本 plugin が構築するのは単体スキルではなく、skill/agent/hook/command/評価/統治を束ねたハーネス全体であるため。
  意味論境界 (単体スキル生成=skill 表現維持 / 総体構築=harness 表現) は CONVENTIONS.md「用語規約」と `ref-skill-glossary` の「ハーネス」エントリが正本。内部 skill 名 `run-skill-*` は単体スキル概念のため意図的に維持。
- 機械層追従: `NEVER_DISTRIBUTE` / `SELF_DOGFOODING_PLUGIN` (正本+vendored byte 一致) / `VENDORED_PAIRS` / CI 固定パス (4 workflow) / Makefile / `.claude/settings.json` enabledPlugins キー / upstream-pins (path+sha256) / criteria_roster / テストファイル名 `test_skill_creator__*` → `test_harness_creator__*`。
- 移行手順: 既存ローカル環境は enabledPlugins の旧キー削除+新キー追加が必要 (README「改名の移行手順」参照)。旧キーのままでは plugin が未ロードになり hooks が発火しない。

### Added

- `scripts/lint-legacy-plugin-name.py` (repo root): 旧固有名 3 変形の能動層再流入を fail-closed 遮断 (governance-check.yml / make lint / run-ci-checks.sh に配線)。
- dir↔SSOT 定数 parity test / NEVER_DISTRIBUTE 実在 test / `_JUDGMENT_LITERAL_RES` の SSOT 導出化 (`tests/test_dogfooding_boundary.py`) — 将来の plugin 改名でも fail-closed。
- 過去の評価履歴は `eval-log/skill-creator/` に凍結 (tombstone README で双方向参照)。新規 run は `eval-log/harness-creator/` に記録。
