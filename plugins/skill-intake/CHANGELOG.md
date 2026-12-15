# CHANGELOG

本ファイルは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に準拠し、`skill-intake` plugin の変更履歴を記録する。skill-creator 設計書 33 章 `change-governance` に紐付き、SemVer に従う。

## [Unreleased]

## [0.1.40] - 2026-12-15

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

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
