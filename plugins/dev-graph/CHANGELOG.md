# 変更履歴

## [Unreleased]

## 0.1.52 — 2027-01-02

- `<repo-root>/system-spec` が symlink のときは compile が通っても取込が C24 で止まることと、symlink でない dir にしてから compile する直し方を、手順書と `/spec-compile` の説明に書いた。
- 仕様の取込が扱うのは `<repo-root>/system-spec` に置いた文書セットだけだと、手順書に明記した。`/spec-compile --out-dir` で別の場所へ書いた文書セットは取り込まない。
- グラフの書き込みの途中で別のロックが取れなかったときに、別の書き手が使用中と取り違えて表示しない。ロックの解放に失敗しても、先に起きた誤りを隠さない。
- 章の生成契約が変わると、進行中の仕様評価は最新のコンパイル記録で周回をやり直す。
- Windows でもフックから完了の照合を起動できる。ロックは作業が終わると明示的に解放する。
- 章の生成契約の計算方式が変わり、更新前に取り込んだ運用中の仕様ノードは初回の照合で再取込候補になる。
- 旧記録に終了理由がない Issue が GitHub で完了扱いになった場合も、必要な PR 証跡を待つ。Windows でも排他制御を使い、タスク完了と作業リースを並行更新しても履歴を保持する。
- コンパイル記録がない仕様は評価を始める前に案内する。
- GitHub Issue の前回同期を基準に中止と再開を反映し、close の理由が完了に変わったときは PR の証跡を待つ。PR 完了が重複して保留された場合は、復旧に必要な記録を表示する。
- 仕様の取込は章のコンパイル契約とその評価を照合する。プラグインの配布版だけが変わった場合は、仕様をそのまま使える。
- 課題照合で Markdown を読む範囲と、コマンド検査で絶対・相対パスを解決する基準をスクリプトの説明に明記しました。
- 課題照合、グラフ検査、実行順の判定を支える Python モジュールに、入力と出力、依存先を明記した。
- 課題照合と成果物検査のモジュールの説明に、読むファイルと Git の参照範囲を書き足した。コマンド検査のモジュールには、パスの解決でシンボリックリンクをたどることを書き足した。
- GitHub Issue の再開をローカルの中止へ反映する前に確認を求め、双方で中止済みの旧 Issue は同期済みとして扱う。過去の PR 完了記録は対象の PR と一致するときに引き継ぐ。
- 仕様の本文が同じでも、生成元の版が変わった章を再取込候補として表示する。
- GitHub Issue の中止と完了をそれぞれの理由で同期し、別表記のリポジトリ名から PR の完了処理を再実行した場合も、元の完了記録を引き継ぐ。
- 仕様取込の完了時に生成元の版を照合し、各完了条件が当該実行の記録を参照していることを確認する。
- Projects の一時的な読取失敗を同期記録へ反映するとき、確定済みの Project・item ID と前回一致値を保持する。
- 仕様の取込を独立評価時の入力ファイルのダイジェストと照合し、改訂を同じノードと依存関係に反映する。取り込んだノードの本文と、グラフ全体の構造を検証する。
- GitHub Issue の同期で項目ごとの前回一致値を保持し、双方変更は確認結果を当時の値と照合する。GitHub 書き込みのプレビューでも必須引数を検証する。
- Projects の一時停止を対象と操作ごとに記録する。再実行時は既存項目と反映済みの値を確認し、未完了の書き込みを続ける。

## 0.1.51 — 2026-12-19

- リポジトリ識別・所有境界を照合するGit呼び出しをまとめ、同一originの再取得を省いた。フックの判定条件と出力の意味は維持。

## 0.1.50 — 2026-12-15

- Issue と Projects の項目別同期に合わせて、計画書とスキルの責務・受入条件を更新した。
- Issue の同期基準を保存してから収束を判定する。再開されたタスクと、PR マージの証跡を要する完了済み Issue のクローズを区別する。
- 改訂仕様の再取込で生成元の版を更新できるようにした。評価のたびに新しいレポートを作成し、以前の取込が参照するレポートを保持する。
- 仕様取込の完了時に、検査対象ノードと C02 の取込記録を照合する。昇格済みパッケージの登録・再生成では元の仕様書をダイジェストで照合する。
- コードフェンスの開始と終了を同じ記号と長さの規則で扱い、後続の必須見出しを隠す本文を保存前に拒否する。

## 0.1.49 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.48 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.47 — 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 0.1.46 — 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 0.1.45 — 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 0.1.44 — 2026-12-13

- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 0.1.43 — 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## 0.1.42 — 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 0.1.41 — 2026-12-12

### Fixed (2026-12-12 MCP の配布物で解けない参照を直した)

- **run-dev-graph-system-spec**: Antigravity の配布物で composition を移す先を文で示し、MCP の配布物で解けない参照を解消した。

## 0.1.40 — 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- **run-dev-graph-node**: Claude Code の worker 起動説明を実際に使う `Agent` の表記に揃え、余分な空白を削除した。
- **run-dev-graph-sync**:
  - R4 が GitHub Issue の close/delete の判定結果を差分計画から受け取り、ローカルに取り込むことを明記した。
  - Beads 同期の完了条件に open 残置と孤立参照の棚卸しを組み込み、利用者の処分判断を記録し、独立検証に両方の出力を渡すようにした。Beads の起票と ready が同じ正本グラフを参照するようにした。
- **run-dev-graph-system-spec**:
  - 仕様取込の事前検査で、同梱の resolver を使って `system-spec-harness` を先に特定し、未導入や版の不一致を検出した時点で停止するようにした。
  - 周回検証で coverage・citation・schema の結果と実行時刻を個別に記録し、当該周回の証跡で IN1 を判定するようにした。再開時と取込後の lineage 停止条件を参照文書に集約した。
- **`validate-goal-seek-round.py`**: C19 の周回検証スクリプトを改名し、参照とテストの配置を命名規則に合わせた。

### Fixed (2026-12-12 worker の起動の行と本文の食い違い)

- run-dev-graph-node: この skill は root の契約を持たない。そのため worker の起動の行で、plugin root を「この SKILL.md から `../..`」と明示した。

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。project root は `${CLAUDE_PROJECT_DIR:-$PWD}` で書き、Claude Code の外でも止まらないようにした。agent を起動する skill には、起動口の読み替え (Claude Code は `Agent` に name、Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` へ `agents/<name>.md` の本文、Antigravity は同名 subagent を `invoke_subagent`、Grok は `spawn_subagent` に `<plugin名>:<name>`) と、子の完了を待ってから結果を受け取ることを 1 行で書いた。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。
- **`scripts/lint-orphan-external-ref.py` を消した**: 判定の `lib/orphan_external_ref.py`、test 2 本とその共有 fixture の `tests/conftest.py` も消した。起動する経路が無く、消えた node の bd issue の突合は `bd-bridge.py --op orphan-audit` が持つ。`references/execution-tracker-contract.md` の棚卸しの説明も orphan-audit 1 本に直した。
- **`lint-open-residue.py` を配線した**: どこからも呼ばれていなかったので、run-dev-graph-sync の同期の最後に orphan-audit と並べて当てる段に置いた (graph・md・bd の status と `completion_evidence` の食い違いを exit 2 で返す)。
- **live-trial の記録**: repo の `eval-log/dev-graph/*/live-trial/` には、受理に使う run (receipt が指す run)・最新の run・ほかの追跡ファイルが名指しする run だけを残し、ほかは git の履歴に任せた。残す規則は `lib/live_trial_evidence_selection.py` の docstring に書いた。

### Added (2026-12-11 Antigravity から hook を呼ぶ)

- **Antigravity の hook**: `.antigravity-plugin/hooks.json` を足し、Claude Code 用の hook を harness-creator の `antigravity-hook-bridge.py` 経由で Antigravity からも呼ぶようにした。graph の schema の guard (run_command・write_file・edit_file)、SessionStart と run_command の後の task lifecycle の照合、authority drift の監査を写した。`TaskCompleted` は Antigravity に無いので写せない。PostToolUse は終了コードを渡せないので、run_command の後の照合は実質なにもしない (SessionStart の照合で拾う)。

- agents 4 本の frontmatter で文脈の分け方を書くキーを `isolation: fork|inherit` から `context_isolation: fork|inherit` へ移した。Claude Code の公式の `isolation` は `worktree` だけを取るので、旧キーのままだと公式の意味とぶつかる。skill-governance-lint の validate-frontmatter は旧キーを warn、両方あると error にする。

## 0.1.39 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.40 までの変更は 0.1.40 の節にまとめて書いた。

## 0.1.38 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.40 までの変更は 0.1.40 の節にまとめて書いた。

## 0.1.37 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.36 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.35 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.34 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.33 — 2026-11-14

- skill 受入証拠テストで、live-trial の受領と verdict が現行閉包より古い場合を既定で警告にした。鮮度の判断は harness-creator の `freshness_enforced` に揃え、`LIVE_TRIAL_ENFORCE_FRESHNESS=1` のときだけ FAIL にする。古いうえに FAIL の受領は警告に隠さず FAIL にする。

## 0.1.32 — 2026-11-03

- node、requirements、sync、system-spec の live-trial 受領を、現行閉包の Claude PASS へ結び直した。

## 0.1.31 — 2026-11-02

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.30 — 2026-11-02

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.29 — 2026-11-02

- Codex nativeの受入scenarioを追加。既存8対象の業務観測・args・予算を保ち、runtime固有の実呼出しを別IDで検証する。
- 受入証跡のruntimeに応じた閉包とnative原ログを検査する。旧ClaudeのPASSや未実行結果をCodexの証明へ流用しない。
- graph/CLI/文書の業務契約と既存Claudeのscenarioは変更しない。
