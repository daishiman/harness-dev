# system-spec-harness

システム構築 (Web/モバイル/タブレット/デスクトップ横断) に必要な仕様情報を、ユーザーとの往復ヒアリングで漏れなく収集し、章立て仕様書ドキュメントセットへまとめるハーネス plugin。

---

## Part 1 — これは何をするもの? (前提知識なしで読める説明)

最初に決めるのは技術ではなく、**何のために作るか**です。このpluginは、本質的目的・背景・ゴール・測定可能な目標・成功基準・関係者・範囲・制約・具体的に実現したいことをAIとの対話で確定し、すべての技術要件をそのゴールへ結びます。

背景には、システム構築の論点が広く、一度に全部を思い出そうとすると**抜け漏れ**や「手段の目的化」が起きる問題があります。そこでAIが質問をくり返し、目的から具体要件までを段階的に埋めます。

迷って決められない事項は、AIが最新の公式情報から2〜3案を比較し、無料または低コスト案を必ず含めて、目的適合・総費用・安全性・運用負荷・ロックインを説明します。AIは推奨理由・注意点・確信度を示しますが、ユーザー確認前に勝手に確定しません。

やり方はこうです:
1. AIが目的・背景・ゴール・成功基準などの**上位概念**を確認します。
2. 次にデータベース、認証、画面、安全対策、運用などの**具体要件**を質問します。
3. 迷った事項は比較案とAI推奨を示し、ユーザー確認後だけ確定します。
4. 回答をカテゴリ×プラットフォームの**表 (マトリクス)**へ反映し、未決定を再質問します。
5. 全マスが確定または理由付き対象外になると、目的へのつながりを保った仕様書へまとめます。

表の縦は「カテゴリ (データベース・認証・UI/UX・セキュリティ・インフラ・バックエンド・フロントエンド・保守運用)」、横は「プラットフォーム (Web・モバイル・タブレット・Windows・Linux・macOS)」。全部のマスが埋まっているかを、コンピュータが自動でチェックするので「聞き忘れ」が起きません。

一度「決まった」と確定した内容は、うっかり上書きされないように**ロック**されます。変えたいときは「もう一度考え直す」と宣言してからにします。

---

## Part 2 — 運用者向け技術詳細

### アーキテクチャ (14 component)
- **skill×5**: `run-system-spec-elicit` (C01・foundation/decision/matrix writer) / `run-system-spec-doc-fetch` (C02・最新公式情報/knowledge qualification) / `run-system-spec-compile` (C03・深い知識を含む仕様書生成) / `ref-system-design-knowledge` (C04・open-world deep knowledge seed) / `assign-system-spec-completeness-evaluator` (C05・全観点独立評価)。
- **sub-agent×3**: `system-spec-hearing-auditor` (C06) / `system-spec-matrix-auditor` (C07) / `system-spec-doc-freshness-auditor` (C08) — C05 が独立 context で fork する監査。
- **slash-command×2**: `/spec-hearing-start` (C09) / `/spec-compile` (C10)。
- **hook×2**: `guard-confirmed-chapter-overwrite.py` (C11・確定章の誤上書きを PreToolUse で fail-closed 遮断) / `record-audit-fork.py` (PostToolUse `Task|Agent` と SubagentStop で監査 fork の実行と verdict を台帳へ追記・観測専用で常に exit 0)。
- **script×3** (plugin-root 共有決定論ゲート): `validate-coverage-matrix.py` (C12・マトリクス網羅性) / `validate-source-citation.py` (C13・出典記録、future時刻・一括固定時刻・取得証跡digestも検証) / `validate-knowledge-graph.py` (C14・知識依存グラフ、doctrine、必須情報の整合)。
- **C05 内部責務分割**: 公開入口 `aggregate-completeness.py` はレポート集約と CLI を保持し、fork 台帳の読取り・receipt 照合・run/session 束縛は import 専用 `audit_fork_attribution.py` が担う。入力、出力、exit code は変えない。

### データフロー
`spec-state.json` (C01 出力・単一 writer=`apply-spec-transition.py`) → C02/C03/C05/C07 が消費。`fetched-references.json` (C02 出力) → C03/C08 が消費。compile の出力先 (既定は `system-spec/`。`/spec-compile --out-dir` で変えられる) の章 `*.md`+`index.md`+`compile-provenance.json` (C03 出力・章 frontmatter が C11 判定ソース) → C05/C11 が参照。

### 動線
1. `/spec-hearing-start` で往復ヒアリング開始。`--resume` で中断再開、`--status` で充足状況のみ表示。
2. 5周ごとに状態保存+resume で継続 (未収集セルを完了扱いしない)。
3. `/spec-compile` は未取得・古い出典があればC02を自動連鎖し、公式情報を準備してから章立て仕様書を生成する。
4. コンパイル完了後にC05完成度評価が自動連鎖する。

### 導入手順
公開目録 `skills` に載っている (配布可能はユーザー承認で確定済み。commit `00cf8f7`)。bundle `skills-full` にも含まれる。Claude Code では次の 2 行で入る。

```
/plugin marketplace add daishiman/harness-dev
/plugin install system-spec-harness@skills
```

clone の中で使うなら、repo root で `make native-surfaces` を実行すると skill/command が `.claude/` へ symlink される。hook は `hooks/hooks.json` にあり、plugin として入れたときに読み込まれる。Codex・Antigravity・Grok への入れ方と、更新・削除は [harness-dev の README「Part 1: 導入」](https://github.com/daishiman/harness-dev/blob/main/README.md#part-1-導入) にある。

### 検証
`python3 -m pytest -q plugins/system-spec-harness` (1114 passed)。決定論ゲートは `plugins/system-spec-harness/scripts/validate-coverage-matrix.py` / `plugins/system-spec-harness/scripts/validate-source-citation.py` / `plugins/system-spec-harness/scripts/validate-knowledge-graph.py` / deep knowledge validator / prompt-creator validators。詳細は `RUNBOOK.md` / `docs/evidence.md`。

### 改善要望の受け皿
`/run-skill-feedback system-spec-harness` で改善要望を投入できる (`plugin_meta.feedback_deploy` に配線・初回は Notion sink 設定が必要)。

> 設計判断の正本は `plugin-plans/system-spec-harness/phase-02-design.md`。本 README は導入と概観のみで、設計判断を複製しない (ドリフト防止)。
