# 25. メタSkill Runbook

メタスキルを作業で使う場合の配布と承認の条件を記す。作成の手順と出力は [作成・改善・監査の入口](../../../plugins/harness-creator/skills/run-build-skill/SKILL.md) が持つ。

## creator-kit を使うE2E運用

別プロジェクトでメタSkill基盤を使う場合は、個別Skillを手でコピーせず `plugins/<plugin>/` の plugin package を配布単位にし、`/plugin install <plugin>` で入れる（[36章](./36-plugin-package-harness-contract.md)）。以前の `installers/install.sh` による git submodule・単純コピー・symlink の配り方は、2026-12-11 に installer ごと削除した。

### 配布単位と manifest

配布単位は `plugins/<plugin-name>/` の plugin package で、本 runbook で `manifest` と書くときは Claude Code 公式 plugin manifest `plugins/<plugin-name>/.claude-plugin/plugin.json` を指す。`name:` は kebab-case の Skill 名のみで、plugin 名は配置パスで表す（06章第17条）。詳細は [36-plugin-package-harness-contract.md](./36-plugin-package-harness-contract.md) §`package_mode` を正本とする。kit 内の Skill 収録目録だった `installers/manifest.json` は、2026-12-11 に installer とともに削除した。

ユーザーは `/plugin install <plugin>` だけで必要な Skill / Agent / Hook / script / settings を利用できる状態を完了条件とする。どの component を同梱するか、どの検査を package completeness check とするかは [36-plugin-package-harness-contract.md](./36-plugin-package-harness-contract.md) を正本とする。`skill-only` は legacy / dev-only / migration exception 扱いであり（36章 §`skill-only`）、新規量産では選択しない。

標準の入口は [作成・改善・監査の入口](../../../plugins/harness-creator/skills/run-build-skill/SKILL.md)。製品ごとのパッケージの配置と検査は [配布手順](../../../plugins/harness-creator/references/antigravity-packaging.md) を参照する。

既存プロジェクトを kit 化する移行 script (旧 `installers/migrate-from-project.sh`) は、旧 `creator-kit/` の配置（kit 直下の `skills/`・`scripts/`・`config/`）へ移す作りのまま今の `plugins/` の配置に合わなかったため削除した。今は `plugins/<plugin>/` を正本とし、`.claude/` などへの投影は `make native-surfaces` で作る。kit 由来 symlink だけを uninstall 対象とし、プロジェクト固有 Skill や業務設計書は移動しない。`xl-skills` 本体の symlink 配置は完了しており、`.claude/skills/` の大半は `plugins/*/skills/*` への symlink である（32章冒頭の注記）。C4 は 32 章の残課題が閉じるまで暫定PASSとして扱う。

## 起動と完了条件

[作成・改善・監査の入口](../../../plugins/harness-creator/skills/run-build-skill/SKILL.md) の製品別の例を使う。作成は [作成仕様](../../../plugins/harness-creator/skills/run-build-skill/schemas/capability-spec.schema.json) を入力にして、現物と完了条件を照合する。既存の登録や公開先の変更は承認を得てから行う。

## creator-kit登録ゲート

`run-build-skill の作成` は自然言語の依頼から、追加物が横展開対象かを判定する。判定基準:

| 追加物 | creator-kit登録 |
|---|---|
| Harness Creator の生成・更新・評価・governance に関係する Skill | 登録する |
| 複数プロジェクトで使う `ref-*` / rubric / reference | 登録する |
| hook / lint / adapter / secret helper / config雛形 | 登録する |
| 特定プロジェクトだけの業務Skill | 登録しない |
| 業務Skillから抽出した共通ルール | `ref-*` / `assign-*` / `scripts/lint-*` として登録候補 |

登録候補がある場合、`.claude-plugin/plugin.json` の plugin はルートの `marketplace.json` / `bundles.json` へ次で登録する（append-only・冪等で、人間は PR diff で承認する）。

```bash
python3 scripts/validate-plugin-completeness.py --fix
python3 scripts/lint-manifest-contents.py
```

legacy `manifest.json` を持つ plugin だけは、登録案をユーザーに提示し、承認後のみ `--apply` する。

```bash
python3 scripts/build-manifest-registration-plan.py --plugin plugins/<plugin>
python3 scripts/build-manifest-registration-plan.py --plugin plugins/<plugin> --apply
```

承認なしに legacy `manifest.json` を更新しない。登録しない場合も、完了レポートに `creator_kit_registration: skipped` と理由を残す。登録のあとの package 検査は PKG completeness check（36章フロー[5]、PKG-001〜010）が受け持つ。

## 失敗時の扱い

自動の作り直し (retry) はしない。止まったときは原因を見せ、続け方は利用者が選ぶ。

| 条件 | 動作 |
|---|---|
| lint・Gate が fail | build へ自動で戻さない。失敗した lint と根本原因を見せて止まり、利用者が修正と再実行を選んだときだけ build から 1 回やり直す |
| 初稿診断で finding が出た | 利用者が選んだ finding だけを、指定した round 数の中で改善する（同じ入口の `improve`） |
| evaluator 自体が落ちた | 中断し、stderr を `eval-log/` に残す |

`references/rubric.json` の `threshold: 80` は、`build_stage=release` の出荷評価 (score>=80 かつ high=0) で使う。draft の build では出荷評価を走らせず、`deferred_to_release` に記録する。

## 改善時の注意

- generator は会話履歴を保持しているため self-correction で sycophancy が出やすい (09)。診断は fresh context の evaluator 1 回に限る
- 同じ finding が 2 回続けて出たら rubric 側のバグを疑い、改善を止めて報告する

## Mac / Windows 別実行手順

### 共通: OS 確認プロンプト

`run-build-skill` の Step 1 で次を実行:

```text
これから Skill を作ります。実行 OS を選択してください:
  1) macOS / Linux  (python3 を使用)
  2) Windows        (python を使用。無ければ起動コマンドを尋ねる)
```

選択結果を `$SKILL_BUILD_OS` に保持して以後の Bash 呼び出しで分岐。

### macOS / Linux

```bash
python3 .claude/skills/run-build-skill/scripts/render-frontmatter.py \
  --name run-foo --kind run --template .claude/skills/run-build-skill/templates/run.md \
  --out .claude/skills/run-foo/SKILL.md
```

前提:

- Python 3.9+ が PATH にある (macOS 標準 / Homebrew どちらでも可)
- 標準ライブラリのみ使用 (依存インストール不要)

### Windows

```powershell
python .claude\skills\run-build-skill\scripts\render-frontmatter.py `
  --name run-foo --kind run --template .claude\skills\run-build-skill\templates\run.md `
  --out .claude\skills\run-foo\SKILL.md
```

前提:

- Python 3.9+ が `python` で起動できる (Windows では別途 install が要る。22章「許可 CLI ホワイトリスト」)。
- `python` が無ければ、Python の起動コマンド (python3 / python / 未インストール) をユーザーに尋ね、答えのコマンドで上を実行する。未インストールなら止まる (22章「フォールバック動線」)。
- `render-frontmatter.ps1` で代わりに動かすのは計画（今の lint は `.ps1` を Skill 配下の scripts/ に置けない。06章 第10条、28章 §4.1）。

### 共通の後処理

evaluator は既定の流れでは起動しない。`build_stage=release` の出荷評価か、利用者が明示したときだけ次を呼ぶ。

```bash
/harness-creator:capability-build audit .claude/skills/run-foo
```

evaluator 出力 JSON は `eval-log/` に保存する。

evaluator 出力には `rubric_hash` を含める。rubric を変更する場合は生成物修正とは別 PR / 別承認者で扱い、評価基準を緩めて合格させる Goodhart（評価基準を都合よく歪める罠）を防ぐ。

## 案件・プロジェクト追加時の運用

新しい会社プロジェクト、案件、タスク種別が増えた場合、最初に増やすのは Skill ではなく rubric / reference である。

1. 共通 evaluator は変更しない。
2. `references/<project>-rubric.json` または `ref-<domain>-rules` を追加する。
3. `reference_refs` に API 契約、用語集、acceptance criteria を追加する。
4. `rubric_refs` に L0 共通、L1 domain、L2 project/task の順で列挙する。
5. `script_refs` に P0 script を追加し、存在、循環、schema、hash、依存方向を検証する。
6. evaluator は合成済み rubric、reference、script 結果、artifact だけを評価する。

Skill を増やす条件は、artifact 種別、実行副作用、または作業手順が根本的に違う場合に限定する。評価基準が違うだけなら rubric を増やす。

## 完了判定

- `gate_order` の全 Gate (Gate 1 / Gate 2.5 / Gate 2) に利用者の明示承認がある
- build の lint receipt が PASS で、create 固有の P0 lint (`lint-dependency-direction` / `lint-skill-dep-step7` / `lint-forbidden-deps` / `lint-manifest-contents` / `audit-capability-parity`) が通過する
- `.claude/skills/<name>/SKILL.md` (plugin なら `plugins/<plugin>/skills/<name>/SKILL.md`) が存在し YAML がパース可能
- `name` ディレクトリ名と frontmatter `name` が一致 (rubric NM-001)
- 完了レポートに C1-C4 の診断 receipt (未診断ならその旨)、`build_stage`、`deferred_to_release` がある
- README 等の設計書側変更は不要 (`run-build-skill` は設計書を読むのみで編集しない)

---

## context予算制約（CD-005 パッチ）

### 全章一括ロード禁止

Opus モデル + 全30章 + SubAgent 生成を同一コンテキストで実行するとトークン超過が発生する。以下のルールを設計書の運用制約とする。

| 制約 | 内容 |
|---|---|
| 章ロード上限 | 同一 Step で参照する設計書章は最大3章まで |
| 全章一括禁止 | `references/design-docs-index.md` から必要章のみ選択して Read する |
| SubAgent 生成 | 親 context が重い場合は Step7 の SubAgent 生成を別セッションに分離する |

### frontmatter による context 予算宣言

各 SKILL.md の frontmatter に context-budget を宣言できる:

```yaml
# context-budget: 各Stepで読む設計書章の上限
# max-reference-chapters: 3
```

この値は run-build-skill が各 Step で参照章数を制御する際の上限として使う。`build-subagent.py` のデフォルトモデルは opus（PF-F3-001）。

### 資料の読み方

| 作業 | 最初に読む資料 |
|---|---|
| 監査 | [部位とシグナル](../../../plugins/harness-creator/references/harness-calibration-canon.md#x1-監査で見る部位) |
| 改善 | [前後の測定条件](../../../plugins/harness-creator/references/harness-calibration-canon.md#測定) |
| 作成 | [共通仕様](../../../plugins/harness-creator/skills/run-build-skill/schemas/capability-spec.schema.json) |
