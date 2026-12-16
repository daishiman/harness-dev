# 32. Creator Kit Implementation Ledger

最終更新: 2026-12-11（installer の削除に合わせて、配布の正本を plugin package に書き換え）

> **置き場所の注記**: 本章は 2026-07-12 のコミット `4cd8faf8`（件名「skills/ 単一構成から plugins/ マルチプラグイン構成へ全面再編」）で repo に入り、その時点の本文（最終更新 2026-05-18）は kit の置き場所を `creator-kit/` と書いていた。しかし `creator-kit/` はこの repo の git 履歴に一度も現れない（`git log --all -- creator-kit` は 0 件）。kit が `creator-kit/` から移されたかどうかは git では確かめられない（[34章](./34-plugin-governance-roadmap.md) 冒頭も同じ扱い）。kit の今の置き場所は次のとおり: 配布の入口は各 plugin の `.claude-plugin/plugin.json` と `/plugin install`（[36章](./36-plugin-package-harness-contract.md)。`installers/` にあった manifest・install/uninstall/migrate は 2026-12-11 に削除した）、kit 同梱の規約は `installers/harness-creator-kit/CONVENTIONS.md`、Skill 本体は `plugins/<plugin>/skills/`、lint は `plugins/skill-governance-lint/scripts/`、機械処理設定は `plugins/skill-governance-config/config/`。repo 直下の `scripts/`・`.claude/skills/`・`.claude/config/` には plugins への symlink と通常ファイルが混ざっている（2026-10-10 時点。`scripts/` 直下は symlink 13・通常ファイル 71、`.claude/skills/` は symlink 94・aidd-agent-kit 由来の通常ディレクトリ 21、`.claude/config/` は symlink 2・通常ファイル 1）。以下の表とマップはこの置き場所で書く。

## 目的

本章は、harness-creator-kit（旧 `creator-kit/`。現在は `plugins/` の plugin package）と関連メタSkill基盤の実装状態を、設計書側から追跡するための台帳である。

23〜31章は「どう設計するか」を定義する。本章は「その設計が現在どこまで実装・評価・運用化されたか」を記録する。重複した仕様を増やさないため、詳細仕様は各章と実ファイルを正本とし、本章は時系列、判断、検証結果、残課題だけを扱う。

## 正本の分担

| 領域 | 正本 | 本章で扱うこと |
|---|---|---|
| メタSkill構造 | `23-meta-skill-architecture.md` | 実装済みSkill群とkit境界の状態 |
| 運用Runbook | `25-meta-skill-runbook.md` | E2E入口と移行状態 |
| script規約 | `28-script-execution-model.md` / `installers/harness-creator-kit/CONVENTIONS.md` | Bash/Python 2層規約の採用状態 |
| 出力routing / secret | `31-output-routing-adapter-architecture.md` | adapter / Keychain / audit の実装状態 |
| kit構成 | 各 plugin の `.claude-plugin/plugin.json` と `plugins/<plugin>/` の配置（36章） | 配布対象、version |
| 実装現物 | `plugins/<plugin>/`（skills・scripts・config の実体）、`scripts/`・`.claude/skills/`・`.claude/config/`（plugins への symlink と通常ファイルの混在。内訳は冒頭の注記） | ファイル実在と未移行項目 |

## 全体テーマ

「Claude Code Skill を量産・評価・運用するためのメタスキル基盤」を、設計書31章ぶんの知見を反映しつつ、安全、可搬、規律的に整える。

| 軸 | 意味 | 機械強制 |
|---|---|---|
| 安全 | APIキーを LLM context に渡さない | Keychain + `scripts/secrets/audit_secret_leak.py` |
| 可搬 | 別repoでメタSkill群を再利用できる | `plugins/<plugin>/.claude-plugin/plugin.json` + `/plugin install` + `scripts/validate-plugin-completeness.py` |
| 規律 | Bash/Pythonと依存関係を統一ルールで管理する | `installers/harness-creator-kit/CONVENTIONS.md` + `plugins/skill-governance-lint/scripts/lint-forbidden-deps.py`（休止中。残課題を参照） |
| 横展開 | 新しい共通Skill/script/configを配布目録に反映する | `scripts/validate-plugin-completeness.py --fix` + `lint-manifest-contents.py`（legacy `manifest.json` は `build-manifest-registration-plan.py`） |

通底する設計原則は「文書から仕組みへ」である。ルールをMarkdownだけに閉じず、可能な限り script、manifest、gate、lint、audit に落とす。

## 実装履歴

| Phase | 内容 | 主な成果物 | 設計書への対応 |
|---|---|---|---|
| A | 31章全体を 旧評価経路で再検証 | 責務分離、Subagent自動構築、hook統合、model選択、YAML configurable、create/update両対応の採用判断 | `23` / `24` / `25` / `30` |
| B | E2Eオーケストレーターを構築 | 当時の作成スキルと承認・引継ぎの資料 | `23` / `25` |
| C | 出力先routing基盤を Port/Adapter で設計 | `ref-output-routing`, `scripts/adapters/sink_*.py`, `resolve_route.py`, `dispatch.py` | `31` |
| D | APIキー保護機構を実装 | `keychain_helper.py`, `audit_secret_leak.py`, `scripts/secrets/README.md`, `sanitize_error()` 方針 | `31` / `28` |
| E | 出力routing/adapter章を追加 | `31-output-routing-adapter-architecture.md` | `README` / `31` |
| F | 別repo再利用用 kit を新設・本移行 | manifest・install/uninstall/migrate・README・kit実体 + symlink（本章の当初の記述では `creator-kit/` に新設。今は `installers/` と `plugins/` にあり、この構成は 2026-07-12 の `4cd8faf8` から。`creator-kit/` からの移行かは git で確かめられない） | `23` / `25` |
| G | Bash/Python統一ルールを正典化 | 当時の kit 内 `CONVENTIONS.md`（現在は `installers/harness-creator-kit/CONVENTIONS.md`。repo 直下の `CONVENTIONS.md` は別文書の用語規約） | `28` |
| H | 機械処理設定を JSON に統一し YAML依存を除去 | `manifest.json`, `adapter-registry.json`, `output-routing.json.example`, stdlib `json` 実装 | `28` / `31` |
| I | creator-kit と規約を再度 elegant-review | YAML残骸、現状違反リスト、`sys.exit(main())` 欠落を是正。`lint-forbidden-deps.py` 追加 | `28` / `25` / 本章 |
| J | 旧YAML実ファイルを削除 | 旧 `manifest.yaml`、governance params、rubric/proposal/4条件の内部YAMLをJSON化。GitHub Actions `.yml` と Claude frontmatter YAML は仕様例外 | `28` / `31` |

## 現在の成果物マップ

```text
<repo root>/
├── installers/
│   ├── doc/ClaudeCodeスキルの設計書/       ← 31章・本章を含む設計書
│   └── harness-creator-kit/
│       └── CONVENTIONS.md
├── plugins/
│   ├── <plugin>/.claude-plugin/plugin.json  ← 配布構成の正本（/plugin install で入る単位）
│   ├── harness-creator/skills/           ← run-build-skill・ref-output-routing ほかメタSkill実体
│   ├── skill-governance-lint/scripts/    ← lint-forbidden-deps.py・lint-manifest-contents.py
│   ├── skill-governance-config/config/   ← adapter-registry.json・output-routing.json.example・governance-policy.json
│   ├── skill-governance-adapters/scripts/adapters/  ← resolve_route.py・dispatch.py・sink_{local,http,notion,sheets,slack}.py
│   └── skill-governance-secrets/scripts/secrets/    ← keychain_helper.py・audit_secret_leak.py・README.md
├── .claude/skills/                       ← 94件は plugins/*/skills/* への symlink、21件は aidd-agent-kit 由来の通常ディレクトリ
├── .claude/config/                       ← adapter-registry.json・output-routing.json.example・meta-harness-observables.json は
│                                           plugins/skill-governance-config/config/ への symlink
└── scripts/                              ← adapters/・secrets/ の中身と、直下の13本（lint・hook 等）は plugins への symlink。直下の残り71本は通常ファイル
```

配布構成の正本は各 plugin の `.claude-plugin/plugin.json` と `plugins/<plugin>/` の配置である。上記マップは人間向けの俯瞰であり、`/plugin install` で実際に入る中身は plugin package の側を優先する。

## 重要な設計判断

| 場面 | 採用 | 理由 | 正本 |
|---|---|---|---|
| Governance | 厳格運用ではなく solo_operator を含むハイブリッド | 1人運用でも止まらず、承認ログは残すため | `27` / `25` |
| E2E入口 | 旧作成オーケストレーターを追加（現行は run-build-skill の作成） | 要望から完成までのゲート付き自動連鎖が不足していたため | `25` |
| 出力先拡張 | Port/Adapter | Skill数の M x N 爆発を避けるため | `31` |
| APIキー保護 | macOS Keychain | LLM context、repo、履歴に平文secretを載せないため | `31` |
| 別repo再利用 | plugin package 化（旧 `creator-kit/`、現 `plugins/<plugin>/` + `/plugin install`） | 文書ではなく仕組みとして配布するため | `23` / `25` / `36` |
| 言語規約 | Bash lifecycle + Python stdlib logic の2層 | 既存scriptを全面再実装せず、責務で混在を制御するため | `28` |
| 機械処理設定 | JSON正本 | PyYAML / yq 依存を避け、stdlib only を守るため | `28` / `31` |
| 禁止依存 | 禁止 CLI の一覧を reference に置き lint で検査する | 禁止リストを文書だけでなくデータにするため（manifest に宣言していた一覧は manifest ごと削除し、lint は休止中。残課題を参照） | `plugins/harness-creator/skills/ref-cross-platform-runtime/references/forbidden-clis.md` |
| manifest登録 | `validate-plugin-completeness.py --fix` の append-only 登録 + PR diff 承認（legacy `manifest.json` だけ登録案 + ユーザー承認 + apply） | 自然言語依頼でも横展開対象を漏らさず、勝手な広域反映を防ぐため | `23` / `25` |

## レビュー履歴

| 周回 | 対象 | 初回判定 | 改善後 | 主な修正 |
|---|---|---|---|---|
| 1 | harness-creator 31章反映設計 | C1〜C4 一部FAIL | PASS | E2E、routing、Keychain、creator-kit を追加 |
| 2 | creator-kit + CONVENTIONS | C1〜C4 FAIL | PASS | YAML残骸除去、現状違反記述更新、`sys.exit(main())` 統一、forbidden-deps lint 追加 |

4条件の定義:

| 条件 | 本章での判定基準 |
|---|---|
| C1 矛盾なし | README、23、25、28、31、manifest の記述が相反しない |
| C2 漏れなし | Phase A-J の実施内容、成果物、残課題が追跡できる |
| C3 整合性あり | JSON正本、Keychain参照、Bash/Python 2層規約の用語が揃っている |
| C4 依存関係整合 | run/assign/ref/scripts/config の依存方向と kit 境界が崩れていない |

## 現在の判定

| 条件 | 判定 | 根拠 |
|---|---|---|
| C1 矛盾なし | PASS | YAML機械処理設定は JSON に統一。APIキー保護は Keychain 参照に統一 |
| C2 漏れなし | PASS | Phase A-J、3軸、レビュー2周、残課題を本章に集約 |
| C3 整合性あり | PASS | Bash/Python 2層、Sink Contract、manifest正本の用語を README と接続 |
| C4 依存関係整合 | 暫定PASS | manifest一致lint、禁止依存lint、secret audit は `.github/workflows/harness-creator-kit-ci.yml` でCI接続済み。ただし `audit_secret_leak.py` docstring 未更新のため 25章の「暫定PASS」制度（L22・L189）を継承する |

GitHub Actions の workflow ファイル (`.yml`) と Claude Code の `SKILL.md` frontmatter YAML は外部仕様に従う例外である。kit内部の機械処理設定、rubric、proposal、4条件定義は JSON を正本とする。

## 残課題

| 優先 | 課題 | 完了条件 | 関連 | 検証方法 |
|---|---|---|---|---|
| P1 | 禁止依存 lint の復活 | `lint-forbidden-deps.py` は読みに行く `plugins/skill-governance-lint/manifest.json` が無く、常に SKIP して exit 0 を返す。禁止一覧の置き場（`forbidden-clis.md` をデータにするか）、try/except で守った `import yaml` を許すか、検査範囲（`plugins/` だけか、`scripts/`・`.claude/skills/` も含めるか）を決めてから直す | `plugins/skill-governance-lint/scripts/lint-forbidden-deps.py` / `forbidden-clis.md` | lint が SKIP せず findings を返し、CI で green |
| P0 | `lint-forbidden-deps.py` / `audit_secret_leak.py` の CI接続確認と正式実行 | `harness-creator-kit-ci.yml` で exit 0 を確認し、CIグリーンのActionsログURLを記録（CI 接続は済み: 同 workflow が `plugins/skill-governance-lint/scripts/lint-forbidden-deps.py` と `plugins/skill-governance-secrets/scripts/secrets/audit_secret_leak.py` を実行する。グリーンのログ URL は未記録） | `.github/workflows/harness-creator-kit-ci.yml` | `gh run list` で直近CI成功を確認 |
| P1 | `audit_secret_leak.py` docstring 微更新 | docstring の purpose・inputs・outputs を最新挙動に合わせて更新する | `plugins/skill-governance-secrets/scripts/secrets/audit_secret_leak.py` | `python3 -m py_compile` 後 docstring の内容目視確認 |
| P2 | `output-routing.json` のプロジェクト固有実設定作成 | `.claude/config/output-routing.json.example` を元に、secret本体を含まない実設定を作る | `31` | ファイル存在 + JSON parse 確認 |
| 完了 | `update-yaml-spec.yml` の取得実装 | 公式frontmatter仕様の取得スクリプトを実装し、cacheを自動更新する（`.github/workflows/update-yaml-spec.yml` が取得 script を実行済み） | `ref-yaml-spec-fetcher` | スクリプト実行 + cache ファイル更新確認 |
| P2 | manifest登録案のrole自動補完改善 | `build-manifest-registration-plan.py` が新規Skillの role を TODO ではなく要約できる | `plugins/skill-governance-automation/scripts/build-manifest-registration-plan.py` | `build-manifest-registration-plan.py` 出力の role フィールド確認 |
| P1 | script命名規約違反の段階リネーム | VIOLATION 全件の解消は達成済み（2026-10-10 の `python3 scripts/lint-script-naming.py` は VIOLATION 0・exit 0）。残りは PENDING_RENAME（例外登録済みの旧名）を 28章 §4.1 動詞へ段階リネームすること。33章 P1 ワークフローに従う。件数は lint の出力を正とする | `28` / `33` / `scripts/lint-script-naming.py` | lint exit 0 かつ PENDING の減少 |
| 完了 | governance-policy.json の pre-commit / CI接続 | `guard-change-category.py` 実装、`.github/workflows/governance-check.yml` 新設、blast radius lint 自動実行（同 workflow が `guard-change-category.py --base origin/main` と `lint-script-naming.py` を実行する） | `33` / `plugins/skill-governance-config/config/governance-policy.json` | CIで lint-script-naming + lint-forbidden-deps が green |

## 更新ルール

1. plugin の `.claude-plugin/plugin.json` や `plugins/<plugin>/` の skill/script/config の構成が変わったら、本章の成果物マップと設計判断を確認する。
2. `31` の Sink Contract、Keychain方式、adapter registry が変わったら、本章の3軸と残課題を確認する。
3. `28` または `installers/harness-creator-kit/CONVENTIONS.md` の禁止依存が変わったら、`forbidden-clis.md` と `lint-forbidden-deps.py` を同時に更新する。
4. 新しい Skill / hook / lint / adapter / config を `plugins/` 配下の plugin に追加したら、`validate-plugin-completeness.py --fix` で配布目録に登録する（legacy `manifest.json` の plugin だけは `build-manifest-registration-plan.py` で登録案を出し、ユーザー承認後に `--apply` する）。
5. elegant-review を再実行したら、レビュー履歴と現在の判定を更新する。
6. 本章に詳細仕様を重複記述しない。詳細が必要なら該当章または実ファイルへ委譲する。
7. 本章の C1-C4 判定は CI接続未完の項目があれば自動的に「暫定PASS」に降格する。実装者が単独で「PASS」を書き換えてはならない (自己採点回避)。
