# CHANGELOG

本ファイルは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に準拠し、`skill-intake` plugin の変更履歴を記録する。skill-creator 設計書 33 章 `change-governance` に紐付き、SemVer に従う。

## [Unreleased]

- 同梱スキーマの `anyOf` や `oneOf` に違反する入力を拒むようになった。どの分岐にも当てはまらない場合は、分岐ごとに最初に見つかった誤りを表示する。
- 同梱スキーマを読み込めない場合や参照が壊れている場合は、Notion 用の描画・品質検査、選択肢と引き渡しの検査、取り込みデータの組み立てで、配布物の不備を終了コード 2 で知らせる。Notion の DB 作成・同期では、設定ファイルの不備を終了コード 2、UTF-8 で読めない応答を終了コード 1 で知らせる。
- 途中から再開するときも、公開前に目的ファイルと検査時の写しを照合する。旧形式の進行記録に証跡がない場合は、記録を退避して最初から始める手順を表示する。
- 目的ファイルの検査や資料の描画で同梱スキーマに不備が見つかった場合は、配布物の問題として知らせる。Notion の DB 照合では、設定ファイルと接続のエラーを終了コード 2 と 1 で区別する。
- 目的の記録は、深掘りした場合も省いた場合も、その場で検査する。検査したファイルの証跡が欠けていると先へ進めない。
- 深掘りに使った技法の識別子が無効なら、その工程で止まり、目的の記録を直せるようにした。
- Notion の資格情報を参照するテナント設定に不備があるときは、終了コード 2 と確認する項目を表示する。Keychain からトークンを取得できない場合と HTTP 401 は終了コード 44 で案内する。
- ヒアリングで、暗黙の判断基準、失敗の兆候、成功の条件、緩められる制約を聞くための問いかけ例を追加した。
- Notion の DB 作成・同期では、Keychain からトークンを取得できないときも HTTP 401 と同じ終了コード 44 を返す。
- 改訂の公開後に昇格が失敗したとき、正本の状態と再開する手順を `/intake-revise` の案内で確認できる。
- 公開前に、§3 に記録した技法と実際の深掘りの記録を照合する。検査で見つかった形式の誤りと項目間の不一致は、同時に報告する。
- 進行記録の成功・失敗と終了コードが食い違う場合は、完了として扱わない。
- 成果物の検証に失敗した場合も、原因を解消した後に同じ工程から再開できるようにした。終了コードは進行記録への追記前に確認する。
- 公開前の検査では、標準入力に複数のパス候補があっても、空欄を飛ばして検査先を決める。スキーマを読み込めない場合は環境のエラーとして報告する。
- スキル取り込みの依存グラフでは、退役日と処理が退役規約に合うフックだけを現役一覧から外します。
- 旧フックを参照している起動済みの Claude Code セッションでも、ツールの実行とターンの終了を続けられます。

- run-intake-finalize: 公開候補や `intake-request.json` を開けないとき (権限・同じ名前のディレクトリ) や JSON として読めないとき、`convert_md_to_json.py` は戻る phase (`retry_phase`) を添えて exit 2 で止まる。開けない `intake-request.json` を公開先の指定なしと見なして、新しいページを作る公開先にすることはない。`render-intake-final.py` が `context.json` を読めないときのメッセージも、どの経路の入力かが分かる文に直した。
- run-intake-finalize: phase 成果物の経路で `record-finalize-gates.py` は、今の phase 成果物から公開候補を組み直して intake.json の `publication` と照らし、違えば render を FAIL にして render からやり直させる。render の後に `purpose.json` などを直すと、Notion の本文は古い目的のまま引き渡しの §3 だけが新しくなっていた。
- run-notion-intake-publish: Keychain から Notion のトークンを取り出せないとき、公開処理と接続検査も exit 44 で止まる。これまでは traceback の exit 1 になり、エラー表の 44 と食い違っていた。
- run-notion-intake-publish: `publication` を持たない候補に `--intake-markdown` を付けると、どの段も動かさずに exit 2 で止まる。照らしていない Markdown を fidelity の比較に使わないためである。段階 1 の判定は `notion-publish-result.json` に page_id があるかで見るので、失敗の残りのファイルがあっても初回の作成へ戻れる。
- run-notion-intake-publish: 公開処理は送った `intake.json` の SHA-256 を `notion-publish-result.json` と `notion-log.json` の `published_input_sha256` に書く。run-intake-next-action の公開済みの判定は、この値と `intake_sha256` を今の `intake.json` と照らし、欠けているか食い違っていれば公開済みと見なさない。
- run-intake-revise: 公開後の昇格を `promote-revision.py` の 1 回の起動にした。作り直しと照合がすべて通ったときだけ正本と `notion-log.json` をまとめて置き換え、途中で失敗すれば正本は昇格前のまま残るので、同じコマンドでやり直せる。
- run-intake-revise: `promote-revision.py` が公開の証跡の照合で止まったときは、理由 (`published_input_sha256` を記録する前の版の証跡か、別の公開で上書きされたか) を示し、同じ候補を公開し直してから昇格するよう案内する。正本がリンクでも予行と昇格の作り直しはリンク先を書き換えず、一時ファイルを消せなくても置き換えた正本の復元へ進む。
- run-intake-revise: §3 の技法 (`techniques_used`) を書き換える改訂は、`build-intake-json.py` が戻り先 P5 で止める。技法は P5 で使った履歴なので、変えたいときは P5 をやり直す。目的文だけの改訂はこれまでどおり通る。
- assign-notion-fidelity-evaluator: `section_canonical_map.json` の技法の説明を、技法名の正本である `intake.schema.json` の enum への参照に替え、`canonical-page-snapshot.json` を作り直した。snapshot が正本から作り直した結果と同じかを test で確かめる。

## [0.1.43] - 2026-12-16

- run-intake-revise: 旧形式 (`legacy_publication`) の正本の改訂でも `build-publication-revision.py` を使い、直した `legacy_context` を `--legacy-context` で渡す。公開処理はどちらの形でも上位の `5_axes` から本文の先頭の「メタ情報」ブロックを作る。ところが旧形式の手順は `legacy_context` と `markdown_sha256` だけを直していたので、共有相手などを変えてもメタ情報が古い値のまま載っていた。script は、候補 Markdown が `legacy_context` の描画と同じ bytes であることを確かめてから上位の項目を作り直す。旧形式では派生項目を手で作り直すので、`build-intake-json.py` と同じ派生の規則を正本と候補の `legacy_context` に当て、正本では合っていた規則を候補が破っていれば落とす (`purpose.true_purpose` だけを直して §0 の `executive_summary.true_purpose` を直し忘れた候補が、§0 と §3 の食い違ったまま載るのを防ぐ)。正本の時点で合っていない規則は止めない。派生項目の変化は `derived:` 行に出る。`build-intake-json.py` の派生の規則は `_check_derived` 1 か所に集めた (`executive_summary.handoff_mode` と `value_realized_score` の照合も移した)。これで旧形式の経路も context の経路と同じ規則で照らされる。書き方が自由な `executive_summary.design_choices` は照らさず、採用した選択肢を変えたら作り直して P4 の差分で前後を示すと SKILL.md に書いた。予行では、公開前の契約・描画・既定の snapshot に対する粒度の採点を、公開処理の fidelity guard と同じ閾値で通す。
- run-intake-revise の verdict は、この変更の後の全体を独立 reviewer がもう一度レビューした結果 (elegance・rubric とも PASS、指摘は low のみ) で作り直した。

## [0.1.42] - 2026-12-16

- run-intake-revise: 昇格の予行をする script を `scripts/rehearse-promotion.py` から `scripts/validate-promotion.py` へ改名した。script 名は `<動詞>-<対象>.py` で書き、動詞は許可された一覧から選ぶという命名規約があり、`rehearse` はその一覧に無い。SKILL.md、R1-main.md、resource-map.yaml、workflow-manifest.json、test の名前もあわせて直した。予行の中身は変えていない。
- run-intake-revise の verdict は、改名した後の全体を独立 reviewer にもう一度レビューさせて出し直した (4 回目。elegance・rubric とも PASS、指摘は low のみ)。
- run-intake-finalize: Phase 9 は `context.json` があれば上の 0.1.41 の経路 (context.json → render → `build-intake-json.py` → `record-finalize-gates.py`) で、無ければ Phase の成果物から `intake-final.md` と公開用の写し `intake-publication.json` を直接作る。成果物が足りないときは `retry_phase=Pn` で戻る段を示して止める。`context.json` も Phase の成果物も無い従来の分割コンテキストは、寄せ集めて描かずに `retry_phase=P1` で止める。`render-intake-final.py` に `--context` か `--out` を渡したときは候補の Markdown だけを書き、写しと manifest は書かない。
- run-intake-finalize: `record-finalize-gates.py` は v2 の intake.json と公開写しの intake.json を受け付ける。公開写しでは Phase 4・5 の成果物を写してから検査し、どちらでもない入力は exit 2 で拒む。`schemas/output.schema.json` は先頭の if/then で 2 つの形を分け、公開写しには `publication` と `notion_target` を求める。
- run-intake-finalize: 新しく実行するときは phase 成果物の経路を既定にし、context.json の経路は同じ出力先に正本の context.json が既にあるときだけ使うと SKILL.md・R1-main.md・validation-flow.md・workflow-manifest.json・resource-map.yaml に書いた。2 つの経路は混ぜられない。context.json の経路の render は intake-final.md だけを書き、公開候補を書かない。`convert_md_to_json.py` は隣に context.json があるときと旧形式 (`legacy_context`) の公開候補を exit 2 で拒み、`record-finalize-gates.py` は `legacy_publication` だけを持つ旧形式と、隣に context.json がある公開写しを exit 2 で拒む。`legacy_publication` は以前の実行が残した写しを公開・改訂で読むためだけに残る。
- run-intake-finalize: `convert_md_to_json.py` は `intake-request.json` から組み立て表の規則で `notion_target` を導いて公開写しに入れ、一時ファイルからの置き換えで原子的に書く。page を取り出せない・二つの指定が別のページを指す・既存の intake.json と食い違うときは何も書かずに `retry_phase=P1` で止める。`record-finalize-gates.py` は公開写しの `publication.markdown_sha256` を intake.md と照らし、convert の後で intake.md が変わっていれば render を FAIL (P9) にする。差し戻し表に convert の行と、この照合の行を足した。
- pre-publish-schema-validate フックと `validate_intake_schema.py`: 公開写しの intake.json を中身で見分けて `schemas/output.schema.json` と notion_target の契約で検査し、v2 契約に合わないことだけでは止めない。承認済みの `--intake-sha256` を伴う公開写しの改訂候補 (`intake-revision-<n>.json`) も同じ検査に通す。
- 公開処理: `convert_md_to_json.py` は `intake-publication.json` の `markdown_sha256` とセクションが intake.md と一致するときだけ取り込む。Notion ページには Phase 7 の PNG を添付する。添付の前に、写しに記録した sha256 と、成果物の `visuals/` の中にある 20 MB 以下の PNG であることを確かめ、Notion の受領を確かめられなければ止める (`--artifact-dir`)。改訂の公開では `--intake-markdown` で承認済みの Markdown を照合する。
- run-intake-visualize: Mermaid の図も PNG にして添付用のファイルを作る。`verify-visuals.py` はすべての図の `png_path` を、図解ディレクトリの中にある PNG かどうかで検査し、引数が足りなければ exit 2 で止める。
- run-intake-revise: 公開写しが正本のときの改訂手順を `references/publication-copy-revision.md` に置いた。この場合の昇格は sha の照合だけで行い、gate は通し直さない (gate は Phase 4・5 の成果物を写し直すので、Gate R で合意した §3・§6 を上書きするため)。
- run-intake-revise: 公開写しの経路の P4 に `scripts/build-publication-revision.py` を足した。候補 Markdown から候補 JSON の `publication.sections`・`markdown_sha256`・派生する「真の課題」を作り直し、公開前の契約と公開処理の fidelity guard と同じ照合を予行して、通ったときだけ候補 JSON を書く (落ちたら exit 62)。Markdown だけを直して digest を書き換えた候補が、Gate R と外部変更の承認の後に fidelity guard で止まるのを防ぐ。SKILL.md・R1-main.md のチェックリストと昇格の検査は経路ごとに書き分け、公開写しの §0 の扱い・Gate R の差分と SHA-256・昇格で `intake-publication.json` を書き換えないことを reference に書いた。fidelity guard で止まったかは、今回の execute が書き直した `notion-log.json` だけで判断する。
- run-notion-intake-publish: intake.json が公開写しのときは `context.json` を求めない。
- run-notion-intake-publish: 「1. 引数正規化とローカル検査」で `output/<hint>/notion-rollback*.json` を全部読み、`in_progress`・`needs_recovery`・読めない記録が 1 つでもあれば exit 1 で止める。公開処理が確かめるのは `--rollback-out` に渡した記録 1 つだけなので、`/intake-revise` が `notion-rollback-<rev>.json` に残した未解決の記録を見ずに同じページを上書きしていた。名前が `.resolved.json`・`.superseded.json` で終わる記録は片付け済みとして飛ばす。`/intake-revise` の P1 も `/intake-publish` の `notion-rollback.json` と他の rev の記録を見る。公開前の検査の説明を、v2 は `intake.schema.json`、公開写しは `output.schema.json` に照らすと直し、再公開の契約と抽象化の契約でも公開写しなら `context.json` が要らないことに揃えた。exit の表には render の検証エラーが exit 1 になることと、前回の復元記録が残りうることを書いた。手順のコードブロックが pipeline の段の script を直接起動しないことを test で検査する。
- `_jsonschema_compat.py` は `patternProperties`・`minProperties`・`maxProperties` を扱う。`quality_gate.py` は公開用の写しを意味の検査から外し、正本の側で判定する。
- run-intake-finalize: `intake-request.json` の `notion_target` と前回の intake.json を、両方の経路に共通する入力として書いた (phase 成果物の経路でも convert がこれで `notion_target` を導いて照らすため)。context.json の経路は、正本の context.json を組み立て直さずに render と build の入力にする。run-intake-revise の昇格が残した改訂を上書きしないためで、組み立て直すのは利用者が明示したときだけ。そのときは `backup-reassemble-<UTC 時刻>/` へ退避し、すべての entry がそろってから置き換え、collect で止まったときは既存の context.json を残す。
- run-intake-revise: `build-publication-revision.py` は、§3 か §6 の本文が変わっても正本のまま残す構造化した値 (`sections.3_purpose_excavator`、§6 の mermaid の元の `procedure`) を `kept:` 行で示す。Gate R ではそれを合意した変更と分けて示し、真の目的や現状の手順そのものを変えるときは新しい `/intake` を案内する。
- run-notion-intake-publish: 公開の痕跡が無く intake.json の `notion_target` が `mode=update` のときは、その `page_id` で `MODE=revise` にする。以前は初回 create と判定して exit 51 で止まり、案内も create へ書き換える方向だった。`pre-publish-secret-scrub.sh` は一致した場所 (file:line) だけを stderr に出し、一致した値は出さない。
- run-intake-finalize・run-intake-revise・run-notion-intake-publish の verdict は、2 つの改訂を統合した後の全体を独立 reviewer にレビューさせて出し直した。

## [0.1.41] - 2026-12-16

- run-intake-finalize: Phase 9 の intake.json を新しい `scripts/build-intake-json.py` で context.json から v2 契約 (`intake.schema.json`) の形に組む。順序は context.json の組み立て → render → build → `record-finalize-gates.py` とした。`record-finalize-gates.py` は v2 でない intake.json を exit 2 で拒み、検査の結果は validation だけに書き戻す。`convert_md_to_json.py` は v1 の旧経路で、Phase 9 では使わない。
- run-intake-revise: 正本の写しに合意した変更を入れた改訂候補 (`context-revision-<rev>.json` と `intake-revision-<rev>.md`) を作り、Gate R でその SHA-256 を示す。同じページの更新に成功したら正本 4 ファイルを候補の内容へ昇格する。昇格に失敗したら `backup-<rev>/` から戻して exit 63 で止め、やり直しでは公開しない。新しい `scripts/rehearse-promotion.py` は Gate R の前に同じ再生成を一時ディレクトリで通し、公開した後に昇格が落ちる候補を先に止める。
- run-intake-revise: 外部変更の argv をテンプレート 1 つにまとめ、`--intake-sha256` と bytes が合わない改訂候補では公開処理を exit 2 で止める。revision_no は revision-log.jsonl に追記された行だけを数え、失敗した試行や昇格のやり直しは同じ番号を使う。
- 公開処理: 同じページの更新では、新しいブロックをすべて追加してからプロパティを更新し、旧ブロックを退避する。途中で失敗したら追加したブロックを取り消し、旧ブロックと旧プロパティの復元を照合して `notion-rollback-<rev>.json` に記録する (`restored`・`in_progress`・`needs_recovery`)。
- run-notion-intake-publish: 再公開の契約と抽象化の契約を、改訂候補と承認した SHA-256 の照合に合わせて書き直した。
- pre-publish-schema-validate フック: JSON argv の中の対象 script と flag を読んで検査の対象を決める。intake.schema.json の検査を外すのは、Gate R で承認した改訂候補 (`context-revision-<n>.json`) を `--intake` に渡すときだけにした。
- `validate_intake.py` は v1 (`5_axes`・`five_axes.rows[]`) と v2 (`sections.6_five_axes_summary.axes[]`) の両方から 5 軸と user_profile を読み、正規化は `check_completeness` を正本にする。
- `references/` の組み立て表・prompt・template・schema・rubric と elicitation-techniques の識別子を v2 契約に揃えた。`techniques_used` には表示名ではなく識別子を書く。
- run-intake-finalize・run-intake-revise・run-notion-intake-publish の content-review の verdict を独立レビューで出し直した。

## [0.1.40] - 2026-12-15

- run-intake-interview: 回答を記録する前に、会話で把握した社名と個人名を `{{var_*}}` に置き換える。`validate-interview-json.py --known-names-stdin` が標準入力の名前一覧と法人格のパターンで、置き換え漏れを検査する。照合に使う名前は成果物にも引数にもログにも書き出さない。
- run-intake-interview: procedure 軸の overview_fallback を、前回と今回の回答がどちらも抽象と判定されたときに `validate-answer-abstraction.py` が `procedure_mode` で返す決定論の切替にした (`--previous-procedure-answer`)。
- run-intake-next-action: `decide-mode.py` は Notion の page id の正規化を共通の `notion_config` に揃え、公開結果の page_id が不正なら拒む。mode=D で分割案を挙げられないときの E への格下げは、追認の前に行う。
- `convert_md_to_json.py` は既存の intake.json の `notion_target` を引き継ぐ。`render-intake-final.py` は context.json があればそれだけを読み、Phase 1 の intake.json の `notion_target` と違えば止まる。

## [0.1.39] - 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## [0.1.38] - 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## [0.1.37] - 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## [0.1.36] - 2026-12-13

- 下流への引き渡しの説明を現行の生成・監査・改善モードと公開証跡の実行契約に合わせた。
- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## [0.1.35] - 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## [0.1.34] - 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## [0.1.33] - 2026-12-12

### Fixed (2026-12-12 MCP の配布物で解けない参照を直した)

- **run-skill-intake**: P6 の検証スクリプトを、委譲先の skill ディレクトリを含む `$PLUGIN_ROOT` からのパスで示した。

## [0.1.32] - 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- **`lint_subagent_seven_layer.py`**: エージェントの 7 層 lint が、必須キーを維持したまま追加の frontmatter キーとキー順の変更を受け入れるようにした。
- **run-intake-visualize**: 図解の起動例をプラグインルート契約に合わせ、出力先を実装に合わせた。
- **run-intake-revise**: 改訂の起動例と共通参照のスクリプト起動をプラグインルート基準にそろえた。`/intake-revise` から起動できるようにした。
- **run-intake-option-catalog**: 連携候補の検査を実装に合わせた。
- **run-skill-intake**:
  - `/intake` から起動できるようにした。共有参照の旧担当名を現行の責務に合わせ、旧依存図を実行順の正本への参照に置き換えた。
  - Notion トークンを Keychain に登録する案内を 1 つにそろえ、単独配布用の写しと正本のずれを CI で検出できるようにした。端末で確かめるコマンドはインストール先の絶対パスで実行できるようにした。
  - スキル生成を止めるロック式の hook を削除した。`/intake` では本文の読み込み後にロックが外れ、`/run-skill-intake` の直接起動ではロックが作られないため、Phase 11 の推奨で終了する決まりは Key Rule 9 などに記載した。
  - phase の二重管理を検査するという lint の誤記と不要な強調語を削り、実行順と依存関係の正本を明記した。
  - Keychain の設定案内に、実行時に解決したプラグインルートの絶対パスを添えるようにした。
- **run-notion-intake-publish**: `/intake-publish` から起動できるようにした。Notion への変更は利用者の確認を伴う既存の receipt フローを通る。
- **run-intake-interview**: 4 製品で質問を 1 問ずつ提示できるようにし、無人実行で回答や追認が得られない場合の扱いを明記した。5 軸の抽象回答と現状手順の判定を分け、現状手順の収集と完全性検査を完了条件に組み込んだ。ヒアリングに測れる KPI を入れる理由も記載した。
- **run-intake-next-action**: 修正可能な検査違反は、初回を含めて最大 3 周まで検査できるようにした。
- **`record-finalize-gates.py`**: Phase 9 で検証結果を記録するスクリプトを命名規約に沿って改名し、文書・マニフェスト・テストの参照を更新した。
- **run-intake-finalize**: Phase 9 の書き戻し前に `intake.json` を出力スキーマで検査し、合わないときは理由と復旧先を記録するようにした。失敗後の再開を呼び出し元の契約にそろえ、完了のチェックでは Phase 9 の検査結果をそのまま使う。

### Fixed (2026-12-12 worker の起動の行と本文の食い違い)

- run-intake-visualize: worker を起こさない skill なので、worker の起動の行を消した。
- run-skill-intake: worker の起動の行に、本文と allowed-tools の `Task` は `Agent` の旧名だと書いた。

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。agent を起動する skill には、起動口の読み替え (Claude Code は `Agent` に name、Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` へ `agents/<name>.md` の本文、Antigravity は同名 subagent を `invoke_subagent`、Grok は `spawn_subagent` に `<plugin名>:<name>`) と、子の完了を待ってから結果を受け取ることを 1 行で書いた。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。
- **`hooks/post-publish-notify.sh` を消した**: 誰も呼んでいなかった。composition と package-contract の宣言も外した。
- **`references/quality-rubric.md` を消した**: harness-creator の自己採点の rubric の写しで、summarizer の参照からも外した。
- **agents 4 本**: `context_isolation: fork` を書いた (無いと validate-frontmatter が通らない)。
- **README**: 4 製品への入れ方と製品の違いの表を写さず、repo の README「Part 1: 導入」と harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` を指す形にした。

### Added (2026-12-11 Antigravity から hook を呼ぶ)

- **Antigravity の hook**: `.antigravity-plugin/hooks.json` を足し、公開前の秘密情報とスキーマの検査を `antigravity-hook-bridge.py` 経由で `run_command` に配線した。

## [0.1.31] - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.32 までの変更は 0.1.32 の節にまとめて書いた。

## [0.1.30] - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.32 までの変更は 0.1.32 の節にまとめて書いた。

## [0.1.29] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.1.28] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.1.27] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.1.26] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.1.25] - 2026-11-02

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.1.24] - 2026-10-30

- `post-keychain-add.sh` を `hooks/` から `scripts/` へ移した。これは自動では動かない手動の確認用 script で、hook ではないため。README・hooks/README・keychain-setup (2 か所)・package-contract の参照先と hook の本数 (5 本 → 4 本) を合わせた。
- `run-skill-feedback`: 必須項目を「要望タイトル・要望種別・やってほしいこと」の 3 つに絞った。背景・優先度・重要度・関連 URL は任意で、利用者が示した値だけを保持する (優先度と重要度は未指定なら中)。対象スキル名は同定の確定値から自動で設定し、対象プラグインを確定できないときは「不明」で投入せず、ヒアリングへ戻る。

## [0.1.23] - 2026-10-12

- 版番号だけを上げた。中身は 0.1.22 と同じ。利用者の手元の local marketplace には、0.1.22 の版番号のまま中身の違うもの（PR #85 の途中の作業ツリー）が入っていた。同じ版番号で中身が2通りあると、どちらが入っているかを版で見分けられないので、区別のために上げた。

## [0.1.22] - 2026-10-10

0.1.20（節なし）からの変更をまとめる（0.1.21 も節を持たない）。P5（真の目的の深掘り）を SKIP した経路でも後段が止まらないようにし、phase の失敗から再開する手順を契約にした。script は `python3` で明示して起動する形にそろえた。

### Added

- **`run-skill-intake/scripts/build-skipped-purpose.py`**: P5 を SKIP するとき、interview.json の回答を写した最小の purpose.json を作る（深掘りはせず、`techniques_used` に `skip:needs_excavation=false` の印を置く）。P6・P7・P11 が purpose.json を読み、無いと P11 の `decide-mode.py` が exit 3 で止まるため、SKIP しても作る。終了コードは 0 / 1 / 2 で、「真の課題」が空のときや abstract_answers が残るときは 1 を返し、そのときは `skill-intake-purpose-excavator` を起動する。workflow-manifest の resource `script-build-skipped-purpose`、agent の起動条件、`workflow-sequence.md` の表（P11 の入力を summary・purpose・options・kickoff と Notion 公開の記録にした）も追従した。
- **SKIP した経路の検査**: `intake.schema.json` の enum に SKIP の印を足し、allOf で印と技法が混ざった記録を拒む。cross-field の検査 `excavation_skip_matches_interview`（`sibling_equals`）を足し、`validate_intake_schema.py` に `sibling_equals` を fail-closed で実装した。`handoff-contract.md` §3 に SKIP した経路の写し方の表を足し、`section_canonical_map.json` と `intake-final-source-map.yaml` も追従した。
- **失敗からの再開**: phase が失敗したら、その attempt を FAIL 行（`status=FAIL`・`error`・`exit_code`、handoff なし）として trace に追記し、`workflow_status=failed` で止める。再開できるのは同じ phase の attempt+1 だけで、SKIP への切り替えはできない。`output.schema.json` は failed のとき minItems と artifacts を求めない。`validate-task-graph-progress.py` は FAIL の直後の SKIP を拒み、型の違いと UnicodeDecodeError を exit 1 にする。
- **tests**: `test_runtime_scripts.py`・`test_skip_path_intake_schema.py`・`test_skipped_purpose.py` を足した。

### Changed

- **`run-skill-intake` の SKILL.md**: description を「manifest 駆動で要件書（intake）と Notion ページを生成したいとき」に改めた。Key Rule 3 を、違反時は停止し、自動で戻すのは retryOn / retryTo の P8→P4 だけ、と明確にした。intent 完了ゲートを P4 の完了条件にした。reference_refs（`ref-workflow-sequence` と `ref-handoff-contract`）を、実在するパス `references/workflow-sequence.md` と `references/handoff-contract.md` にした。
- **script の起動の形**: 5つの SKILL.md（`run-skill-intake`・`run-intake-kickoff`・`run-intake-revise`・`run-intake-visualize`・`assign-notion-fidelity-evaluator`）の allowed-tools を `Bash` から `Bash(python3 *)` にし、script を `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/…"` で呼ぶ形にした。`run-skill-intake` の R1 は、trace・progress・intermediate の退避を mv ではなく `python3 -c 'import os,sys; os.replace(...)'` で行う。
- **`run-intake-revise` の R1**: Notion PATCH は外部変更なので直接は実行せず、argv を SKILL.md の receipt flow（`preview` → 利用者の確認 → `authorize` → `execute`）に渡す。
- **`run-intake-visualize` の R1**: `render_to_image.py` の位置引数（入力の `.mmd` か `.svg` と、出力の `.png`）と終了コード（0 / 2 / 3）を書き、SVG と Mermaid の呼び出し例を足した。`--allow-placeholder` は CI とテスト専用で、通常の運用では付けない。
- **`assign-notion-fidelity-evaluator`**: `rubric_refs: [ref-output-routing]` を外し、completeness_exempt を足した（採点は `granularity-rubric.md`・`fidelity-check-rules.md`・`validate-notion-fidelity.py` で行う）。
- **他 plugin の正本の追従**: `scripts/extract-plugin-root.py`（0.2.0。他プロジェクト専用の install を sibling と cache の候補からも除く）と `skills/run-skill-feedback/scripts/validate-inline-goal-seek-anchor.py` を正本に合わせた。`artifact-delivery.json` の guard runtime 固定値（`runner_sha256`）を、いまの guard runtime に合わせた。

## [0.1.2] - 2026-07-02

統治レイヤ (composition/ROADMAP/EVALS) の追加と、elegant-review (30 思考法 × 4 条件) の指摘一括反映を含む品質リリース。

### Added

- **plugin-composition.yaml**: skill-creator の CapabilityManifest 仕様 (kindPluginComposition) に準拠した composition manifest を新設。公開 capabilities(10 skills + 4 agents + 4 commands + 8 hook 配線)・11 phase の依存 DAG・contract invariant・governance を宣言し、`.claude-plugin/plugin.json` の entry_points / hooks と1対1対応させた。
- **ROADMAP.md**: 短期 / 中期 / 長期のロードマップを新設し、governance.roadmap の参照先を確立した。
- **EVALS.json**: 公開 capability の evaluation baseline を記録する eval_sink を新設した。
- **mode P (plugin-dev-planner 連携)**: `run-intake-next-action` の引き渡しモードに P (plugin 規模構想 → `run-plugin-dev-plan` R1 へ intake.json を構想材料として引き渡し) を新設。`next-action.json` に `handoff_target` を追加し、intake → タスク仕様書 → skill-creator の三段パイプラインを契約化した。
- **mmdc preflight**: `validate-notion-ready.py` に mermaid-cli (mmdc) 存在検査を追加。README §1 前提条件表に Node.js + mmdc を必須行として明記した。
- **初回 publish 翻訳経路**: `intake_publish_pipeline.py` が初回実行時に intake.json の `notion_target.mode=='create-explicit'` かつ `allow_create==true` を `--allow-create` へ翻訳し、初回公開の実行主体不在を解消した。

### Changed

- **render 系 fail-fast 統一**: `render_to_image.py` / `render_to_svg.py` の mmdc 不在時 placeholder fail-open を廃止し、execution-contract 準拠の exit 3 (DEPENDENCY_ERROR) に統一。placeholder は `--allow-placeholder` (CI/テスト専用) へ隔離した。
- **All-or-Nothing 検査の常時実行化**: `intake_publish_pipeline.py` の verify_notion_assets を `--manifest` 任意指定から既定パス自動解決の常時実行へ変更 (skip は `--skip-assets` 明示のみ)。
- **fixed config の安全化**: `notion-config.fixed.json` の `parent_page` を空文字化 (従来は DB ID と同一値で DB 新規作成が必ず失敗)。`create_notion_database.py` に親ページ空/DB ID 同一値の fail-closed ガードを追加。死にキー `schema_dir` と空 `db_id` エントリを除去した。
- **handoff 契約の v2 一本化**: `handoff-contract.md` のインライン v1 schema (schema_version 1.0.0) を削除し `intake.schema.json` (2.0.0, sections 12 章) を唯一の正本に。skill-creator 向け対応表を v2 パスへ更新、mode-catalog の渡し先語彙を run-skill-create の実在語彙へ是正した。
- **secret-scrub hook の対象限定**: `pre-publish-secret-scrub.sh` に publish コマンド検出 gate を追加し、無関係な Bash 呼び出しの誤遮断を解消 (fail-closed 性質は不変)。
- **README 導線是正**: 出力先 DB 設定を必須ステップ 7-1 へ昇格 (既定固定 DB は保守者専用で外部 Integration からは 403)、存在しないスクリプト参照 (`smoke_plugin_vendor.py`) と `.claude/settings.json.example` 参照を修正、config 解決順の記述をファイル単位先勝ちの実装実態へ正確化した。

### Removed

- **移行残置物の配布除外**: `migration-plan-v2.md` / `RENAME_PLAN.md` / `m3_deprecation_reverse_index.py` / `convert_v1_to_v2_context.py` を `package.exclude` へ追加 (repo には残置、配布パッケージからのみ除外)。

### Fixed

- SKILL.md 散文の phase 番号 drift 3 件 (visualize P7 / next-action P11 / publish P10) を workflow-manifest 正へ統一。
- `handoff.schema.json` の PostCompact hook 復元宣言を実態 (append-only 記録) へ修正。
- `EVALS.json` の assign-notion-fidelity-evaluator kind (run → assign) を frontmatter 正本と一致させた。
- intake-final schema の二重定義 (enum 競合) を正本一本化で解消。

### Notes

- 統治レイヤ (composition manifest + changelog/roadmap/evals) の追加により skill-creator 仕様へのフル準拠を達成する (命名規約・CapabilityManifest frontmatter・PKG-002〜008 パッケージ検査は既存で PASS 済み)。

## [0.1.1] - 2026-06-07

### Changed

- `.claude-plugin/plugin.json` の skills / agents / commands / hooks 独自宣言を予約フィールドから `entry_points` へ退避し、`package_mode: bundle` と `version: 0.1.1` を明示した。
- marketplace install のポータビリティ不変条件 (cwd 非依存 import + 純ソース配布) を `validate-plugin-vendor.py` で検証する CI step を追加した。

## [0.1.0] - 2026-05-22

### Added

- 初期リリース。非技術者向けヒアリング orchestration と Markdown 正本 + JSON 副本 + Notion ページの3成果物生成、macOS Keychain 経由の Notion publish を提供。
