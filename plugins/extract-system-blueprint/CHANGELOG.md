# CHANGELOG

本ファイルは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に準拠し、`extract-system-blueprint` plugin の変更履歴を記録する。harness-creator 設計書 33 章 `change-governance` に紐付き、SemVer に従う。

## [Unreleased]

- 依存グラフでは、退役日と処理が退役規約に合うフックだけを現役一覧から外します。
- ブループリントのスキーマを検査できる環境で生成を完了します。`jsonschema` が読み込めないときは、必要な環境を案内します。
- 独立評価の結果に、取得間隔の不足、再試行時の予算リセット、403・429 後の停止記録の欠落など、不合格になった取得条件を表示します。

- プラグインの依存グラフを抽出するときは退役フックを一覧から外します。

- 独立評価で不合格になったときは、画面の取得記録の照合や再構築の判定で止まった理由も結果ファイルと差し戻しに表示します。

## [0.2.38] - 2026-12-16

- run-extract-blueprint (C01): 鍵画面は C15 が描ける画面からだけ選ぶ。C15 が描ける画面とは、その URL の行が C09 の `snapshot-index.json` にちょうど 1 つあり、`http_status` が 200 で truncated でない画面である。鍵画面の C15 が snapshot-unavailable を返して `--check-screens` が落ちたときは C1 へ差し戻す。C1 は正しい index で描き直すか鍵画面を選び直し、どちらもできなければ `open_issues` に残して止まる。これまでは、戻る局面と止め方が書かれていなかった。あわせて `<run-dir>` を `eval-log/run-extract-blueprint-runs/<origin>/<UTC の時刻>` と決め、`--resume` が読む前の run の dir も同じ規則で選ぶ。
- run-extract-blueprint の verdict は、この変更の後の全体を独立 reviewer がもう一度レビューした結果 (elegance・rubric とも PASS) で作り直した。

## [0.2.37] - 2026-12-16

- assign-blueprint-fidelity-evaluator (C02) の製品別の起動経路: harness-creator の較正正本を、この plugin の中の path として解ける書き方で指さないようにした (MCP 配布の build が、解けない参照の増加として止まっていた)。あわせて、要約元に挙げる正本の行を実物に合わせ、`--mode accept-edits` と 2026-12-13 の実走が書かれている「無人でのスクリプト実行」の行を名前で挙げるようにした。
- C02 の verdict は、この節だけを独立 reviewer が範囲つきで再レビューし (elegance・rubric とも PASS)、その写しを付けて結び直した。
- browser-render (C15): 対象 origin へ取りに行かず、C09 の snapshot を一時ディレクトリから `file://` で再描画する。名前解決は `--host-resolver-rules` で塞ぎ、proxy は 0.2.36 の `--no-proxy-server` をやめて loopback (`--proxy-server=http://127.0.0.1:9`) へ向ける。exit 1 は認可外だけを表す。描画に使える snapshot が一件に確定しないときは exit 3 で reason=`snapshot-unavailable` (cause は null) を返し、ブラウザ側の欠けではないので `render_gaps` には載せず、C02 は観測されていない鍵画面として数える。
- 対象 origin への通信は C12 の robots の事前確認と C09 だけにし、pre-fetch-authz-guard が WebFetch を止めるときの文をそれに合わせた。
- run-extract-blueprint (C01): 0.2.36 の `site-coverage.json` の受け渡しと C15 ごとの C12 の出し直しをやめた。同じ run の request budget は C09 が書く `<run-dir>/crawl-resume-state.json` と `--continue-run` で引き継ぎ、`--resume` はそれを C12 の `--start-run` と C09 の `--coverage-manifest-in` へ渡す。最後の C09 の ledger を `request-ledger.json` に写す。
- assign-blueprint-fidelity-evaluator (C02): `emit-verdict.py --draft-dir` が検証済みの `request_ledger` から負荷を数え直し、`--assessment -` で assessment を標準入力から読む (一時ファイルを作らない)。評価 rubric の負荷の節を ledger の言葉で書き直した。
- authz-classify (C12): full_site の scope manifest は、今 run に既に取った page (入口) を `pages_per_run` から引いた数だけを `resume.this_run` に割り当て、その数を `crawl_profile.pages_left_this_run` に書く。入口を引かずに満額を割り当てていたので、in_scope が `pages_per_run` 以上のサイトでは初回 run の C09 が最後の 1 件で `budget-exhausted` になり、run が止まっていた。
- assign-blueprint-fidelity-evaluator (C02): `within_budget` は request/byte/pages の消費と試行記録の一致と budget、`concurrency_ok` は並列 1・最小間隔・Retry-After・403/429 後の停止と、実装どおりの意味に schema・rubric・発行器の説明と FAIL 理由をそろえた。`screenshot_budget_ok` の説明は、C15 が budget に計上しないことに合わせた。
- assign-blueprint-fidelity-evaluator (C02): `source_url` を持たない screen (C03 の契約では任意) は、PNG の SHA-256 だけで `browser_render[]` に照合する。これまでは、そうした screen が 1 つでもあると、正しく取った draft でも負荷の記録違反で FAIL になっていた。台帳や screens の型が壊れているときも例外で落ちず、FAIL receipt を書く。

## [0.2.36] - 2026-12-16

- browser-render (C15): `--browser-bin` か `ESB_BROWSER_BIN` で指定した実行ファイルが使えないときは、既定の候補を探さず exit 3 で止める。
- browser-render (C15): 対象 host 以外の名前解決を `--host-resolver-rules` で止め、`--no-proxy-server` で proxy も使わせない。exit 3 に原因 (cause) を付け、失敗も含めて起動ごとに `request_ledger.browser_render[]` へ 1 件を追記し、`--result-out` で結果 JSON を書く。
- WebFetch: run-extract-blueprint の allowed-tools と frontend-surface-analyzer の tools から外した。WebFetch は request_ledger に計上されず最小間隔も掛からないので、pre-fetch-authz-guard は ESB の run 中の WebFetch を origin を問わず遮断する。対象 origin は C09 と C15 で取得する。frontend-surface-analyzer の tools は Read・Grep・Write になり、architecture-essence-synthesizer は出力を Write で書く (Bash は検証と集約だけに使う)。
- authz-classify (C12): robots の preflight を request budget の 1 request として request_ledger に計上し、1 run の上限を 2 にした。`--start-run` で run 冒頭の累計を固定し、残予算を今 run の消費で数える。coverage manifest に残る robots の証跡は network なしで再利用する。
- fetch-snapshot (C09): プロセスの最初のリクエストの前にも最小間隔を満額待つ (C15 の navigation ごとの待ちと同じ規則)。
- doc-emit (C11): C15 が run-dir に書いた screenshot を PNG 署名を確かめてから draft 内 `screens/` へ写し、それを下敷きにした番号付き annotated SVG を書く。draft 内を既に指す参照は写さず、draft からの相対参照に直すので、href が cwd に依らず draft 内で閉じる。
- schema と C03: `site_inventory.render_gaps` (`screen_id`・`url`・`reason`・`cause`) を足した。C15 で取れなかった画面は screens[] に入れず render_gaps に載せ、`--check-screens` が同じ url の最後の `browser_render[]` 記録と照合する。
- run-extract-blueprint (C01): C15 の exit 1 (認可外か残量不足) では `.esb-authz` を退避して報告で run を終え、次は `--resume` で再開する。C09 が書く `site-coverage.json` の累計を C12 へ渡し、2 回目以降の C09 と各 C15 の前に C12 で予算を出し直す。
- assign-blueprint-fidelity-evaluator (C02): 鍵画面の出所を `site_inventory.key_screens` だけにし、出所があれば鍵画面ごとに (a) screens に observed で現れる、(b) render_gaps に載り ledger が裏付ける、(c) それ以外、の順で数える。出所が無いときは 0 とせず null と medium finding にする。
- C01 と C02 の content-review の verdict を独立レビューで出し直した。

## [0.2.35] - 2026-12-15

- doc-emit (C11): draft_hash に観測画面の layout・overlay・screenshot の実体を含め、`--verify-draft` が現行の Markdown・blueprint・design tokens・被覆台帳と一緒に `sink-status.json` の hash と照合する。`--check-apply` を run-blueprint-apply の共有の決定論検査として足した。
- assign-blueprint-fidelity-evaluator (C02): 評価の開始時と verdict 発行の直前に `--verify-draft` を走らせ、終了コードと標準出力の hash が一致するときだけ続ける。`emit-verdict.py` は assessment の必須項目を検査し、palette の再計数は C11 を import せず描画属性の色値だけを独立に集める。
- run-blueprint-apply: `--verify-draft --with-blueprint` の出力を固定して同じ版の blueprint から anchor と draft_hash を得て、推奨を `--check-apply` で検査する。exit 1 は R2 へ、exit 2 は R1 へ戻す (最大 3 回)。
- run-extract-blueprint: R3-document の生成と `--check-screens` の検査を別のコマンドに分けた。

## [0.2.34] - 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## [0.2.33] - 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## [0.2.32] - 2026-12-13

- 同梱の周回状態 schema を正本と同期した。
- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## [0.2.31] - 2026-12-13

- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## [0.2.30] - 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## [0.2.29] - 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## [0.2.28] - 2026-12-12

### Fixed (2026-12-12 MCP の配布物で解けない参照を直した)

- **run-extract-blueprint**: Antigravity の配布物でコマンドの定義を移す先を、ディレクトリ名と移動の説明で示した。

## [0.2.27] - 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- **run-extract-blueprint**:
  - 抽出 skill と独立評価 skill を `/extract-blueprint` から起動できるようにし、Claude Code で抽出から品質判定へ進めるようにした。
  - `diagnose` 後の独立評価と verdict 判定を `/extract-blueprint` に集約した。`accept-as-is` では提示した draft の引き渡しで完了するようにし、運用手順もこの分岐に合わせた。
  - R2 の worker 起動を製品共通の契約にそろえ、Claude Code の許可ツール名を `Agent` に更新した。
  - 許可ツール名を `Task` から `Agent` に修正したことで受入の段が `live` と判定されるようになったため、実際のセッションで確かめる受入基準 `OUT2` を追加した。
- **assign-blueprint-fidelity-evaluator**: 忠実性評価のハンドオフ、失敗時の挙動、ゴール定義を `/extract-blueprint` の Step3 にそろえ、同じ draft の PASS が確定した場合の C14 への引き渡しを明記した。
- **`emit-verdict.py`**: verdict schema の受け入れ条件と verdict を発行するスクリプトの説明を実行手順にそろえた。`/extract-blueprint` の Step3 が PASS と `draft_hash` の一致を確かめ、受け入れの判定と失敗時の扱いを担う。

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。project root は `${CLAUDE_PROJECT_DIR:-$PWD}` で書き、Claude Code の外でも止まらないようにした。agent を起動する skill には、起動口の読み替え (Claude Code は `Agent` に name、Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` へ `agents/<name>.md` の本文、Antigravity は同名 subagent を `invoke_subagent`、Grok は `spawn_subagent` に `<plugin名>:<name>`) と、子の完了を待ってから結果を受け取ることを 1 行で書いた。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。
- **goal anchor の検査器を正本の写しに替えた**: 別に実装していた `scripts/validate-goal-seek-anchor.py` を消し、harness-creator の正本と byte 一致の `scripts/validate-inline-goal-seek-anchor.py` を置いた。一致は repo の `lint-vendored-ssot` の `VENDORED_PAIRS` で見る。`schemas/goal-seek-loop.schema.json` も正本に合わせた (すでにずれていた)。
- **README**: 4 製品への入れ方と製品の違いの表を写さず、repo の README「Part 1: 導入」と harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` を指す形にした。

### Added (2026-12-11 Antigravity から hook を呼ぶ)

- **Antigravity の hook**: `.antigravity-plugin/hooks.json` を足し、Claude Code 用の hook を harness-creator の `antigravity-hook-bridge.py` 経由で Antigravity からも呼ぶようにした。取得前の認可 guard を run_command に当てる。Antigravity には WebFetch に当たる道具が無いので、WebFetch の matcher は写せない。

- agents 5 本の「7.3 レンズ分析構造」の導入文から「推論を深めるため」などの理由づけを外し、「出力には次の節をこの順で置く」にした。節の並びは下流が読む成果物の形なので残す。harness-creator の較正の正本 (`references/harness-calibration-canon.md`) の HC-03 (推論の足場) に当たる部分だけを消した。
- run-extract-blueprint の goal anchor 検査が、中間成果物を相対 path で validator に渡していた。validator は相対 path を cwd 側の git toplevel から解決する一方、追記先は plugin 側の `ESB_RUNTIME_ROOT` なので、install した環境では diagnose の後の周回がこの検査で毎回 exit 1 になっていた。依存順消費の検査と同じ絶対 path (`$ESB_RUNTIME_ROOT/eval-log/...`) を渡す形にした。あわせて、goal-spec の制約が緩める根拠にならない対象を、禁則と Key Rules 3 だけでなく Key Rules と完了チェックリスト全体に広げた。
- agents 5 本の frontmatter で文脈の分け方を書くキーを `isolation: fork|inherit` から `context_isolation: fork|inherit` へ移した。Claude Code の公式の `isolation` は `worktree` だけを取るので、旧キーのままだと公式の意味とぶつかる。skill-governance-lint の validate-frontmatter は旧キーを warn、両方あると error にする。

## [0.2.26] - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.2.27 までの変更は 0.2.27 の節にまとめて書いた。

## [0.2.25] - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.2.27 までの変更は 0.2.27 の節にまとめて書いた。

## [0.2.24] - 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.2.27 までの変更は 0.2.27 の節にまとめて書いた。

## [0.2.23] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.2.22] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.2.21] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.2.20] - 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.2.19] - 2026-11-02

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## [0.2.18] - 2026-10-30

- `run-skill-feedback`: 必須項目を「要望タイトル・要望種別・やってほしいこと」の 3 つに絞った。背景・優先度・重要度・関連 URL は任意で、利用者が示した値だけを保持する (優先度と重要度は未指定なら中)。対象スキル名は同定の確定値から自動で設定し、対象プラグインを確定できないときは「不明」で投入せず、ヒアリングへ戻る。

## [0.2.17] - 2026-10-12

- 版番号だけを上げた。中身は 0.2.16 と同じ。利用者の手元の local marketplace には、0.2.16 の版番号のまま中身の違うもの（PR #85 の途中の作業ツリー）が入っていた。同じ版番号で中身が2通りあると、どちらが入っているかを版で見分けられないので、区別のために上げた。

## [0.2.16] - 2026-10-10

投影の追従版である。他 plugin が所有する正本（`scripts/extract-plugin-root.py` と、`run-skill-feedback` に同梱する validator）と guard runtime の更新を写した。本 plugin 固有の機能変更はない。0.2.15（節なし）からの変更をまとめる。

### Changed

- **`scripts/extract-plugin-root.py` を正本の 0.2.0 へ追随**: 他プロジェクト専用（`scope` が `project` / `local`）の install 先を、`installed_plugins.json` 由来の行だけでなく sibling と cache fallback の候補からも除く。そうした登録しか無い `<plugin>@<marketplace>` は、cache の `<marketplace>/<plugin>/` の下を version を問わず除く（upgrade 後に残った古い version のディレクトリも含む）。同じ marketplace に有効な登録があれば、除くのは他プロジェクト専用の installPath だけにする。同じ path に有効な登録もあれば共有 install として許可する。semver の prerelease と build metadata を読み、同じ X.Y.Z なら正式版を先に選ぶ。
- **`skills/run-skill-feedback/scripts/validate-inline-goal-seek-anchor.py` を正本へ追随**: 中間成果物の iteration が0以上の整数の連番であること、progress の iteration が最後の iteration と一致することを検査する。非 UTF-8・深すぎる入れ子・OSError は終了コード 2、`original_goal` が文字列でないときと対になっていない surrogate を含むときは 1 で止まる。
- **guard runtime 固定値**: `artifact-delivery.json` の `runner_sha256` を、いまの guard runtime に合わせた。

## [0.2.0] - 2026-07-11

**破壊的変更 (配布前): MCP 接続と Notion 公開を全廃し、ローカル完結ハーネスへ縮約。** 初回 build (0.1.0・未公開) は browser-runtime MCP による実行時観測 (screenshot/JS 後 DOM/computed style) と、C02 PASS 後の Notion (`system-blueprint-catalog`) 公開を持っていたが、本バージョンで両者を撤去した。ブラウザがレンダリングした情報 (JS 実行後 DOM・viewport screenshot) は **MCP を使わずローカル headless Chrome/Chromium を Bash 経由 subprocess 起動する `scripts/browser-render.py` (C15)** で取得する (= MCP サーバー接続ではない・任意依存)。ブラウザバイナリが無い環境では browser-render が exit 3 (browser-unavailable) を返し、該当観測を `observation_gap` として記録して **WebFetch + 静的 HTTP snapshot (stdlib: html.parser + urllib)** のみで続行する (progressive enhancement)。成果物は**ローカル完結** (md + json + 5 種 Mermaid + rendered DOM/screenshot + (取得時) layout/overlay + 合成 design-tokens + サイト被覆 manifest + request ledger)。C02 の独立 verdict は Notion 公開ゲートではなくローカル draft の品質ゲート (proposer≠approver) となった。

### Added (0.2.0)

- **MCP 非依存の browser 取得 (C15 `scripts/browser-render.py`)**: browser-runtime MCP の代替。ローカル headless Chrome/Chromium を Bash 経由で起動し JS 実行後 DOM + viewport screenshot を取得する。C12 の `decide()` を import 共有して二重 fail-closed し、C08 fetch-authz hook の認可境界内で走る。バイナリ不在は exit 3 で graceful 縮退。remote font 由来の headless ハングは `--disable-remote-fonts --virtual-time-budget` で回避。self-test + pytest (test_browser_render.py) で認可 fail-closed・graceful 縮退・偽バイナリ経路を固定。

### Removed (0.2.0)

- **Notion 公開一式**: R4-publish 段階・`prompts/R4-publish.md`・`scripts/notion-upload-lifecycle.py`・`references/notion-config.md`・`references/notion-file-upload.md`・doc-emit の `--notion-payload-out`/`--notion-file-upload-manifest-out` 出力と `sink_receipts` (schema/検査)・plugin.json の Notion `permissions.network`/`secrets`(Keychain)/`notion` tag。
- **MCP 接続**: browser-runtime / notion の mcp_tools 宣言、C08 hook matcher の `mcp__browser-runtime.*`/`mcp__notion.*` 分岐と publish-gate 述語、`scripts/shrink-screenshot.py` (screenshot 縮小)。C08 は fetch-authz 単一述語 (matcher=`Bash`|`WebFetch`) へ。

## [0.1.0] - 2026-07-11

初回 build (未公開)。plugin-plans/extract-system-blueprint (14 component) の全 build 完了と、30 思考法 elegant-review / content-review の指摘反映を含む。この時点では browser-runtime MCP 観測と C02 PASS 後の Notion 公開を備えていた (0.2.0 で撤去)。

### Added

- **抽出パイプライン (C01 run-extract-blueprint)**: 参考システムの公開 URL 1 件から、認可 preflight (C12 authz-classify.py)→低負荷取得 (C09 fetch-snapshot.py)→5 方向分析 (C03-C06/C13 analyzer fan-out)→章別文書化 (C11 doc-emit.py + C10 mermaid-validate.py)→独立品質 verdict、を接続する orchestrator skill。C09 は保存済み HTML と linked CSS から `static-observation.json` を emit し、C03 がそれを provenance 付き fact 化する。fact/inference/observation_gap の相互排他分離 (`schemas/fact-inference-confidence.schema.json`) で C2 を構造担保する。
- **静的観測と欠測の正直化**: 実ピクセル描画・CWV (LCP/CLS/INP/TTFB)・JS 実行後 DOM・computed 幾何 (`bounding_box_px`)・hover/focus state は stdlib で取得不能なため、捏造せず `observation_gap` (`observation_status: blocked`, reason=`static-analysis-only`) として記録する。
- **独立品質評価 (C02 assign-blueprint-fidelity-evaluator)**: proposer≠approver の独立 context 評価。共有決定論ゲート再実行+非共有 `recount-palette-orphans.py` (common-mode 破り) で draft_hash 束縛の品質 verdict を発行し、下流 C14 の apply 入力ゲートとする (外部公開ゲートではない)。
- **自社適用 (C14 run-blueprint-apply)**: PASS 済 blueprint と自社コンテキストから採用/回避/差別化の 3 分類 apply-recommendations をローカル導出する下流 skill (network 0)。
- **fail-closed 機械層 (C08 pre-fetch-authz-guard)**: 単一 PreToolUse hook の fetch-authz 単一述語 (matcher=`Bash`|`WebFetch`) で、認可外/予算外 fetch を exit2 遮断する。
- **サイト全域被覆**: crawl_mode=single/full_site の二態。瞬間負荷レバー (origin 並列 1・最小間隔 2000ms・Retry-After 尊重) は両モード不変で、full_site は per-run 有界予算 + multi-run resume で全 URL へ到達する。budget は request/byte/page で計上する。

### Changed (elegant-review / content-review 反映)

- **C14 workflow-manifest.json 新設**: R1-ground→R2-recommend→R3-emit の実 phase 構成と実在 resources を C01/C02 と同 schema で射影し、SKILL.md frontmatter へ `manifest:` を追加 (3 skill の manifest 被覆を完全化)。
- **validate-goal-seek-anchor.py を plugin-root scripts/ へ hoist**: `skills/` 直下は skill ディレクトリのみとする配置規約へ整合し、C01/C14 の参照を更新。対象 JSONL 不在時の「OK: 0 rows」fail-open を exit 1 の fail-closed へ変更 (呼び出し配線上、不在=配線バグ)。
- **plugin-composition.yaml の実態同期**: scripts capability を実体と集合一致へ、C02→recount-palette-orphans.py (非共有)・C01/C14→validate-goal-seek-anchor.py の実消費 edge を dependencies へ追加。
- **agents 5 体の prose dangling 解消**: 実在しない `prompts/R-*.md` への authoring source 言及を「共有 anchor は frontmatter source: の R2-analyze.md・本ファイル自身が実効 7 層 SSOT」の事実へ修正。
- **ESB_RUN 配線の実効化 (C08 run-scoping)**: PreToolUse hook は別プロセスで spawn され Bash セッション内 `export ESB_RUN=1` を継承しないため、run-scoping のアクティブ化正本を「R1 冒頭の combined call = `mkdir -p .esb-authz && authz-classify` の単一 Bash 呼び (呼び時点は dir 不在=非アクティブで素通り、完了時に dir+evidence が揃い以後の全 tool call を enforce)」へ差し替え。`mkdir` 単独先行は分割禁止 (dir 発見で hook が即アクティブ化し、evidence の唯一の producer である C12 呼び自身が evidence 不在 deny で遮断される bootstrap deadlock)。bootstrap liveness は test_guard.py で回帰固定。
- **bundle_targets の正直化**: `.claude-plugin/bundles.json` への登録が manual-user-gated で保留中のため、plugin.json / envelope-draft の `bundle_targets` を `[]` へ変更 (distributable:true は維持)。登録時に `["harness-full"]` へ復元する手順は ROADMAP 短期に明記。
- **文書契約の明確化**: runbook へ network 統制の実効層 (C08 hook exit2) と宣言層 (plugin.json permissions.network) の区別を明記。command の budget 非リセット保証を「同一 out-dir 内」へ scope 限定。C09 の canonical_url 正規化規則と observation_snapshot_id の run 間安定性スコープを契約化。

## [Unreleased]

- marketplace/bundles 登録 (manual-user-gated。ROADMAP.md 短期を参照)。
