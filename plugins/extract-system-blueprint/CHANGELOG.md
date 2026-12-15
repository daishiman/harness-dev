# CHANGELOG

本ファイルは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に準拠し、`extract-system-blueprint` plugin の変更履歴を記録する。harness-creator 設計書 33 章 `change-governance` に紐付き、SemVer に従う。

## [Unreleased]

## [0.2.35] - 2026-12-15

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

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
