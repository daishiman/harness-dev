# CHANGELOG

## [Unreleased]

- 聞き取り済みの状態を明示せず初期化コマンドが上書きするのを防ぎ、既存の bootstrap からマトリクスへ引き継ぐ。

## 0.1.45 — 2026-12-15

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.44 — 2026-12-14

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.43 — 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 0.1.42 — 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 0.1.41 — 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 0.1.40 — 2026-12-13

- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 0.1.39 — 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## 0.1.38 — 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 0.1.37 — 2026-12-12

### Fixed (2026-12-12 単独インストール時の参照を修正)

- **run-system-spec-doc-fetch** のワーカー起動手順では、単独インストールで隣のプラグインへの相対リンクが解決できないため、`runtime-portability.md` の所在をプラグイン名 `harness-creator` とスキル名 `ref-cross-platform-runtime` で示すようにした。

## 0.1.36 — 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- **run-system-spec-doc-fetch**:
  - `build-fetched-references.py` が出力に `version_derived_from` を残すようにした。本文に版の番号が出ないページも、派生元の版で記録できる。
  - 版の表記のずれを調べる検査が、空白の無い表記 (「現行安定版は11.16.0」) と「最新安定版」も拾うようにした。
  - 負例の fixture を、落ちる理由が 1 つだけになるように直し、その理由を test で確かめるようにした。
  - 版の接地、孤児の禁止、履歴マーカーを R2 と R3 に書き、規則の正本を R3 Layer 2 にまとめた。project root は `${CLAUDE_PROJECT_DIR:-$PWD}` で書く。
  - `plugin-plans/system-spec-harness/component-inventory.json` の C02 も同じにした。IN1 の文を今の SKILL.md に合わせ、responsibilities に R4-audit-doc-freshness を足した。
  - 公式資料の記録と検証を `system-spec/` の共有パスに統一し、仕様書のコンパイルへそのまま引き渡せるようにした。知識候補の出典は C01 に渡す。
  - 公式資料の取得と鮮度監査で、実行ホストが提供する Web 検索・URL 取得を使うよう本文を統一し、取得できない対象は理由を記録するようにした。
  - ルート契約にプラグインの互換性検査が求める文言を復元した。
- **assign-system-spec-completeness-evaluator**:
  - Antigravity と Grok では、監査の帰属が台帳で閉じない。その場合は総合 PASS を作らず、「未完了」として返すと書いた。
  - worker の起動の行を足した。
  - 仕様書の完成度評価を、章と索引を生成する `run-system-spec-compile` に紐付けた。
- **run-system-spec-elicit**: この skill は名前のある worker を起こさないので、worker の起動の行を置き換えた。新しい行には次の 2 つを書いた。
  - 監査役は assign-system-spec-completeness-evaluator が起動すること
  - R0 と R2 が起こす汎用の子の、各製品での起動口

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。project root は `${CLAUDE_PROJECT_DIR:-$PWD}` で書き、Claude Code の外でも止まらないようにした。agent を起動する skill には、起動口の読み替え (Claude Code は `Agent` に name、Codex は `.codex/agents/<name>.toml` が無ければ `spawn_agent` へ `agents/<name>.md` の本文、Antigravity は同名 subagent を `invoke_subagent`、Grok は `spawn_subagent` に `<plugin名>:<name>`) と、子の完了を待ってから結果を受け取ることを 1 行で書いた。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。
- **`scripts/validate-spec-doc-sync.py` を消した**: 起動する経路が無く、test は tmp_path の上でだけ動く試作だった。test も消した。
- **README**: 4 製品への入れ方と製品の違いの表を写さず、repo の README「Part 1: 導入」と harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` を指す形にした。

### Added (2026-12-11 Antigravity から hook を呼ぶ)

- **Antigravity の hook**: `.antigravity-plugin/hooks.json` を足し、Claude Code 用の hook を harness-creator の `antigravity-hook-bridge.py` 経由で Antigravity からも呼ぶようにした。確定した章の上書きを止める guard を run_command・write_file・edit_file に、監査の fork の記録を invoke_subagent の後に当てる。`SubagentStop` は Antigravity に無く、PostToolUse は子の出力を渡せないので、fork は記録するが verdict の印は付かない。

### Fixed (2026-12-11 並べ替えの記録を schema が拒んでいた)

- `sort-qa-design-applications` が qa entry に書く `design_application_reorders[]` を、`spec-state.schema.json` の `qaEntry` が知らなかった。`qaEntry` は `additionalProperties: false` なので、並べ替えた途端に state 全体が schema 違反になっていた。記録の形 (`sorted_at`・`before`・`after`・`writer`・`reason`、`writer` は op 名の const) を schema と contract の表へ足し、writer の実出力を schema で検査する test を `tests/test_spec_state_schema_contract.py` に置いた。
- `validate-design-knowledge-refs.py` は `decisions[].knowledge_refs` を schema の版を問わず検査するのに、SKILL.md の IN1 は「schema 1.1 の state」だけを条件にしていた。IN1 と追加リソースの説明を実際の検査範囲に揃え、R5 の行と R5 prompt に、判断に使った設計知識を `knowledge_refs` に残すことと `set-decision --repo-root` を書いた。

### Changed (2026-12-11 agents の文脈の分け方のキー名)

- agents 3 本の frontmatter で文脈の分け方を書くキーを `isolation: fork|inherit` から `context_isolation: fork|inherit` へ移した。Claude Code の公式の `isolation` は `worktree` だけを取るので、旧キーのままだと公式の意味とぶつかる。skill-governance-lint の validate-frontmatter は旧キーを warn、両方あると error にする。 agent を呼ぶ側の prompt (run-system-spec-elicit の R7-audit-matrix と assign-system-spec-completeness-evaluator の R2-delegate) も同じキー名で指すようにした。

## 0.1.35 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.36 までの変更は 0.1.36 の節にまとめて書いた。

## 0.1.34 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.36 までの変更は 0.1.36 の節にまとめて書いた。

## 0.1.33 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.36 までの変更は 0.1.36 の節にまとめて書いた。

## 0.1.32 — 2026-11-25

- writer (`apply-spec-transition.py` 0.2.5) に `migrate-schema` を追加した。確定セルを持つ schema 1.0 の state を、問答・承認・matrix を書き換えずに 1.1 へ移す。根拠束縛は set-foundation と同じ検証で確かめ、設計解釈の無い主根拠 qa にだけ `legacy_exempt` を付ける。
- writer に `sort-qa-design-applications` を追加した。qa の `design_applications` を、各要素を変えずに C14 位相順へ並べ替える。
- `set-decision` が任意 field の `knowledge_refs` を受け付けるようにした。gate と同じ判定で、実在・重複なし・C14 位相順を確かめる。`validate-design-knowledge-refs.py` も `decisions[].knowledge_refs` と、qa 単位の並びの位相順を検査する。
- compile の要件定義書を改めた。
  - 「確定の接地根拠 (承認)」に、現行の承認に加えて、U1〜U9 を接地する前の承認も描く。
  - 各承認の下には、その承認で確定した U の根拠質疑 (`effective_source_refs`) を、名指しの照合より先に並べる。
  - 決定一覧表は、cost_model と箇条の値を読める 1 行にし、「判断に使った設計知識」の列を `knowledge_refs` から描く。

## 0.1.31 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.30 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.29 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.28 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.27 — 2026-11-14

- ref-system-design-knowledge の Gotchas から、harness-creator で削除された stop hook (`check-review-trigger.py`) への言及を外した。content-review の強制は CI / pre-push の `lint-content-review.py` だけになった。

## 0.1.26 — 2026-11-02

- Codexの実spawn・親子関係・fresh子context・監査定義の全文Read・終了応答を、保護された原ログから再検証する監査帰属を追加。
- runtime選択を評価・集約・resumeへ伝播し、Codexでの旧形式・混在台帳・memory上の偽indexを拒否。
- Claude既定の監査台帳1.xとの互換性を維持。host側の記録を必要とし、未観測の監査や自己申告を合格根拠にしない。
