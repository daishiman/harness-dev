# CONVENTIONS

このファイルは、リポジトリ直下で共有する運用規約を記録する。

## 用語規約: ハーネス / スキル (2026-07-02 意味論境界)

plugin `harness-creator` (旧名 `skill-creator`、2026-07-02 改名) に関わる語彙は次の境界に従う。定義の正本は `plugins/harness-creator/skills/ref-skill-glossary/references/terms.md` の「ハーネス」エントリ。

1. **単体スキルを作る概念** (部品単位の生成・改善・改名) → 「スキル / skill」表現を維持する。例: `run-skill-create`, `run-build-skill`。`SKILL.md` / `skills/` / Skill tool はプラットフォーム予約語彙でもある。
2. **ハーネス全体を構築する概念** (skill/agent/hook/command/評価/統治の総体を作るメタ能力) → 「ハーネス / harness」表現を使う。例: plugin 名 `harness-creator`, `harness-creator-kit`。
3. 適用レベルはファイル名・ディレクトリ名・本文・項目内容のすべて。機械的一括置換ではなく出現箇所の概念で判定する。迷ったら**操作/生成の対象の単位**で判定 — 単一 skill なら skill、plugin 総体・Capability 横断なら harness。部品の集合名は harness 側。
4. 既存の harness 語 (`installers/doc/harness-coverage-spec.md` = 構築物総体の品質装具、meta-harness 系) は同系譜の概念であり、衝突ではなく統合先。修飾なしの harness 単独語の新規使用は避け、plugin を指すときは `harness-creator` と書く。
5. 旧固有名 (`skill-creator` / `skill_creator` / `スキルクリエイター`) の能動層への再流入は `scripts/lint-legacy-plugin-name.py` が fail-closed で遮断する (凍結層 = eval-log 履歴・`installers/doc/参考Skill/`・changelog 系は対象外)。
6. **よくある誤解の反例 — 判定は「生成物の単位」で行う**: `run-skill-create` の産物は `skills/<name>/` 一式 = **単体スキル 1 個**であり、ハーネス (総体) ではない。内部で elicit/build/評価/governance をオーケストレーションしても、判定軸は「内部で動かす機構の広さ」ではなく**生成物の単位** (第3条) ゆえ skill 語が正。harness 語へ改名すると「総体を作る」という虚偽命名になり glossary の「ハーネス ⊃ skill」包含に反する。ハーネス (複数 Capability の総体) を組む入口は clone した本プロジェクト内では `/plugin-compose <plugin-name>` および `/capability-build plugin-composition <name>`。なお `run-build-skill` は skill/agent/hook/command/plugin-composition/prompt/workflow の全 kind を生成しうるが、命名は「1 呼出 = 単一 Capability 部品」を表す後方互換固有名として skill 語を保持する (kind 横断の中立入口はコマンド層の `capability-build` が担う。中間層語 capability は skill ⊂ capability ⊂ harness の三層のうち中間層)。`run-build-skill` の対応 kind スコープが変わる場合は命名を再点検する。

## 二層モデル

この harness では、ファイル責務を層 A / 層 B に分ける。変更の前に、まず対象がどちらの層に属するかを判定する。移行期の暫定領域だった `creator-kit/` (旧 層 C) は物理削除済みで、層 C はもう無い。

### テナント軸

- 層 A の plugin 本体は企業非依存とし、企業名、実 DB ID、実ドメイン、固定の資格情報ストア名を置かない。
- 企業固有の公開契約と overlay は `tenants/<company>/` にだけ置く。`tenants/` は層 B の下位に属し、plugin 配布物には含めない。
- 実値の overlay (`notion-config.json`、`party_a.json`、`google-config.json`) と秘密情報は Git 管理しない。秘密値は承認済みの OS 資格情報ストアまたは明示的に許可した tenant-scoped env からだけ解決する。
- 未設定時に特定企業の値へ戻る fallback を禁止し、テナント不明・競合・必須値欠落は fail-closed とする。
- 企業差は overlay、`ref-company-rules`、必要なら opt-in feature flag で吸収し、plugin fork を作らない。

### 層定義

| 層 | 役割 | 主なパス | 判定基準 |
|---|---|---|---|
| 層 A: 配布対象 plugin 本体 | marketplace で配布する plugin の正本。配布先でも単独で動作する必要がある | `plugins/<name>/` (`.claude-plugin/plugin.json`, `skills/`, `agents/`, `commands/`, `hooks/`, `scripts/`, `references/`) | 他プロジェクトへ持って行きたい再利用単位か |
| 層 B: プロジェクト固有運用 | このリポジトリの設計、評価、派生生成、ログ、CI、導入、運用補助 | `.claude/`, `.github/`, `installers/` (設計書は `installers/doc/`), `eval-log/`, `scripts/`, `references/`, `tenants/`, `CONVENTIONS.md`, `README.md`, `Makefile` | このリポジトリでだけ成立する運用物か |

#### 層 A-internal: リポジトリ実体だが marketplace 非配布

層 A のうち `distributable: false` を宣言した plugin を **層 A-internal** と呼ぶ。リポジトリには実体として存在し、lint / CI / 内部利用の対象になるが、**marketplace 一覧・配布 bundle には現れず `/plugin install <name>@skills` の対象外**である。現時点では `plugins/harness-creator/`、`plugins/prompt-creator/`、`plugins/plugin-dev-planner/` が該当し、利用は repo を clone した環境に限る (`.claude/` symlink 経由)。

この区別が示すのは **「配布 ≠ リポジトリ存在」** という原則である。ここでいう「配布」とは `.claude-plugin/marketplace.json` / `.claude-plugin/bundles.json` への登録のみを指す。Git repo 上にソースが物理存在することは配布とは独立であり、`distributable: false` の plugin もソースは repo に残り clone 開発に用いる。層 A-internal は「リポジトリには在るが (両 JSON へ登録しないため) 配布しない」状態を指す。固有名は `scripts/validate-plugin-completeness.py` の `NEVER_DISTRIBUTE` でロックし、フラグが漂流しても fail-closed で再配布を阻止する。

### 参照規則

| 参照元 \ 参照先 | 層 A | 層 B |
|---|---|---|
| 層 A | 同一 plugin 内のみ許容 | 禁止 |
| 層 B | 許容。派生 symlink や生成処理から参照してよい | 許容 |

- A -> A: 同一 `plugins/<name>/` 内の参照のみ許容する。別 plugin への直接参照は plugin 間依存 governance が整うまで禁止する。
- A -> B: 禁止する。plugin 配布物は `.claude/`, `installers/`, `eval-log/`, ルート `scripts/`, ルート `references/` に依存してはならない。見つけた場合は配布前 gate で失敗扱いにする。例外が必要な場合は、設計書 33 章の change governance に従い P1_structural proposal として扱う。
- B -> A: 許容する。`.claude/` 派生生成、CI、検証、設計書は `plugins/<name>/` を参照してよい。

### 配布判定フローチャート

```text
変更対象ファイル X
   |
   +-- 他プロジェクトに持って行きたい? -- Yes --> 層 A (plugins/<name>/。plugin 名が未定なら P1_structural proposal で先に決める)
   |
   +-- No
       |
       +-- このリポジトリの運用・設計・検証・ログ? -- Yes --> 層 B
       |
       +-- どれにも該当しない --> P1_structural proposal で分類を先に決める
```
