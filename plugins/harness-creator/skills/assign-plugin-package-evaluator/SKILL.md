---
name: assign-plugin-package-evaluator
description: プラグインの出荷に必要な意味検査を行うとき、または PKG-003・006・008 の機械検査後に契約への適合を独立に照合するときに使う。
user-invocable: false
context: fork
agent: general-purpose
allowed-tools: [Read, Glob, Grep, Bash(python3 *)]
pair: run-plugin-package-check
kind: assign
prefix: assign
effect: conversation-output
role_suffix: evaluator
owner: team-platform
since: 2026-05-23
version: 0.1.0
source: installers/doc/ClaudeCodeスキルの設計書/36-plugin-package-harness-contract.md
source-tier: internal
last-audited: 2026-05-23
audit-trigger: quarterly
responsibility_refs:
  - prompts/R1-run-pkg-check.md
schema_refs:
  - schemas/findings.schema.json
  - ../ref-pkg-contract/schemas/package-contract.schema.json
script_refs:
  - scripts/validate-plugin-package.py
  - scripts/render-pkg-findings.py
reference_refs:
  - references/evaluator-contract.md
  - ref-pkg-contract
completeness_exempt:
  - "manifest: 評価手順と受入条件は担当プロンプトにまとまっており、独立したフェーズへの委譲がない。"
  - "rubric: 判定は ref-pkg-contract の pkg-id-catalog.yaml (reference_refs) にある PKG ID ごとの pass/fail で、点数を合成する rubric.json を持たない。rubric_refs は compose-rubrics と lint-rubric-refs-exist が rubric.json として読むため、catalog を指さない (harness-aor)。"
---

# assign-plugin-package-evaluator

## Purpose & Output Contract

run-plugin-package-check は manifest のコマンドで PKG-002〜008 と PKG-014 の機械検査を行う。機械検査が揃ったら、本評価者を独立した読み取り専用の文脈で最後に 1 回起動し、対象となる PKG-003・006・008 の意味判定と証拠を受け取る。

**入力**:
```yaml
target_plugin: "harness-creator"             # 必須。plugins/<name>/ の name
pkg_ids: ["PKG-003", "PKG-006", "PKG-008"]  # 適用する意味判定
mechanical_findings: "<同じ run の pkg-batch の検査結果>"
```

**出力**。 `schemas/findings.schema.json` の形で、判定した ID ごとの status・findings・確認位置と集計を返す。確認できない条件は `skip` とし、`skip_reason` に理由を書く。集約用ログへの記録は呼出元が行う。

## Key Rules

1. **PKG ID 定義は ref-pkg-contract 経由**: 本 skill 内で PKG ID 表を再定義しない（DRY、33章準拠）
2. **package_mode による適用判定**: `skill-only` plugin に対しては PKG-003/005/006/007/008/014 を `not_applicable` として返す（PKG-002/004 のみ実行）
3. fail が出たときも、入力で指定された意味判定の対象すべてに合否または未検査を記録する。
4. **eval-log パスは 27章 §3.1**: 本 skill で再定義しない
5. 対象や入力が不足する条件は未検査として理由を返す。機械検査コマンドの終了コードは [評価者の契約](references/evaluator-contract.md) を参照する。
6. 意味判定は、書き手と独立した読み取り専用の文脈で実行する。frontmatter の `context: fork` は Claude Code の設定。製品ごとの起動は [正本の「完了検査」行](../../references/harness-calibration-canon.md#製品別の設定と配置) に従う。

## ゴールシーク実行

評価者は読み取り専用の一度の判定で終える。正本: `../run-skill-feedback/references/goal-seek-paradigm.md`（§評価系の扱い）。

### ゴール (Goal)

適用する意味判定をすべて確認し、各 ID の合否、未検査ならその理由、指摘の根拠と位置を呼出元へ返す。

### 目的・背景 (Why)

機械検査で分かる範囲と、契約を読んで確認する範囲は下の各表に示す。両方の結果を集約して公開可否を判断できるようにする。

### 完了チェックリスト (Checklist)

- [ ] 入力 `pkg_ids` の全項目に合否または未検査がある
- [ ] `package_mode=skill-only` の場合 PKG-003/005/006/007/008/014 を `not_applicable` 判定にした
- [ ] 各 finding に `location` と `evidence`（観測根拠）と `severity` が付与されている
- [ ] 全 PKG ID で `status` が確定し、verdict カウント（total/pass/fail/skip/not_applicable）が算出済み
- [ ] 出力が `schemas/findings.schema.json` に準拠する（schema は出力の契約で、script は schema 検証をしない）
- [ ] 判定の証拠を得られない ID は `skip_reason` に理由を記した

### 意味判定

渡された機械検査の結果と対象を読み、下の「評価者が読んで判定する条件」を各 ID で照合する。違反を `findings` に記し、結果と根拠を呼出元へ返す。

## PKG-002〜008 / PKG-014 sub-check 詳細

catalog（`ref-pkg-contract` の `pkg-id-catalog.yaml`）が各 PKG ID の対象範囲を定める。script が機械判定する条件は下表のとおり。「評価者が読んで判定する条件」の表に載る PKG ID は、評価者の追加判定も必要であり、script の pass だけで pass にしない。

### script が機械判定する条件

| PKG ID | 検査関数（`validate-plugin-package.py`） | fail 条件 |
|---|---|---|
| PKG-002 | `check_pkg_002` | 公式 `plugin.json` の `name`/`version`/`description`、または `references/package-contract.json` の `package_mode`/`entry_points` のいずれか欠落。`package_mode` が `bundle`/`skill-only` 以外（このときは check を飛ばさず `bundle` として全 check を流す）。`skill_dependencies` のキーが `entry_points.skills` に無い・値が plugin slug の配列でない・重複がある・`depends_on` に無い plugin を指す |
| PKG-003 | `check_pkg_003` | 同じ plugins root の別 plugin と skill 名・agent 名が重なる。symlink で配った skill・agent は数えない。`run-skill-feedback` の配布コピーは中身が一致すれば衝突にしない（一致の判定では `__pycache__`・`.pyc`/`.pyo`・`.pytest_cache`・`.DS_Store` を除く） |
| PKG-004 | `check_pkg_004` | 自前 skill（symlink でない）の frontmatter が読めない、または `name`/`description`/`kind` が欠落か空値。`responsibility_refs`/`schema_refs`/`manifest` の欠落か空値は P1。該当する資産を持たない場合は `completeness_exempt` に `prompts`/`schemas`/`manifest` の理由をそれぞれ宣言する |
| PKG-005 | `check_pkg_005` | `agents/*.md` の frontmatter `name` が無いか、ファイル名（拡張子を除く）と違う。自前 skill の `subagent_refs`（block 形式でも flow 形式 `[a, b]` でもよい。`x` はファイル名から拡張子を除いた参照名。パスで指定する場合も同じ定義を指す）が指す `agents/<name>.md` が無い |
| PKG-006 | `check_pkg_006` | `hooks/` 直下の `*.py`/`*.sh` がどこにも登録されていない（名前は拡張子まで含めて完全一致で比べる。`guard` の登録は `guard.py` を満たさない。helper とみなした `.py` は数えない。helper 判定の正本は `validate-plugin-package.py` の `is_import_only_support_module`）。逆に、`hooks/hooks.json`（`plugin.json` に `hooks` キーが無くても Claude Code が読む既定の場所）、`plugin.json` の `hooks`（object ならその中身、文字列か文字列の配列なら指す hooks file の中身）、package contract と `plugin.json` の `entry_points.hooks`、`settings/*.json` の hook command のうち `${CLAUDE_PLUGIN_ROOT}/hooks/…` か `./hooks/…` を指すものに実体が無い、または plugin の外を指す。`plugin.json` の `hooks` が指す file が plugin の中に無い。hooks file が JSON の object として読めない |
| PKG-007 | `check_pkg_007` | catalog が定める対象の実在・配布内への解決・実行属性を検査する。`script_refs` は通常の YAML の文字列 path リスト。実行規則の正本はこの関数 |
| PKG-008 | `check_pkg_008` | `settings/*.json` が JSON として読めない、最上位が object でない、`$schema` が無い（P1） |
| PKG-014 | `check_pkg_014` | `kind` / combinator 宣言と goal-seek / feedback runtime 設定・本文配線が不一致 |

各検査は `scripts/validate-plugin-package.py --check pkg-<id> --plugin <name>` 単独実行可能。B からは sub-process でまとめて呼ばれる。

### 評価者が読んで判定する条件

| PKG ID | 判定すること | script で判定しない理由 |
|---|---|---|
| PKG-003 | hook 名・permission 名が同じ marketplace の別 plugin と衝突しない | 何を同じ名前とみなすか（event と matcher の組・permission の pattern の包含）を機械的に決められない |
| PKG-006 | `hooks/` 直下で helper とみなして数えなかった `.py` が、本当に import されるだけである。機械判定が許容する代入・関数/class 定義に含まれる処理も読み、entry point なら登録の要る hook として扱う | `is_import_only_support_module` は AST の文の種類を判定し、代入右辺・decorator・関数/class 内部の実行意図までは判定しない |
| PKG-008 | 34a 章 INV-1〜12 を満たし、Layer3（user・project 設定）とのマージで衝突しない | 不変条件の多くは他の設定層との組み合わせで決まり、settings 断片だけでは判定できない |

この表の条件で違反を見つけたら、その PKG ID の `findings` に `location`・`evidence`・`severity` を付けて足し、`status` を `fail` にする。

## findings 出力フォーマット

```json
{
  "run_id": "pkg-validate-harness-creator-20260523-001",
  "target_plugin": "harness-creator",
  "package_mode": "bundle",
  "pkg_checks": {
    "PKG-002": {
      "status": "pass",
      "findings": [],
      "last_run_at": "2026-05-23T12:00:00Z"
    },
    "PKG-006": {
      "status": "fail",
      "findings": [
        {
          "id": "F-PKG006-001",
          "pkg_id": "PKG-006",
          "severity": "P0",
          "location": "/abs/path/to/repo/plugins/harness-creator/hooks/pre-commit.sh",
          "evidence": "hook ファイル実体は存在するが plugin hook 契約に未登録",
          "suggested_fix": "plugins/harness-creator/hooks/hooks.json の該当イベントに登録する"
        }
      ],
      "last_run_at": "2026-05-23T12:00:01Z"
    }
  },
  "verdict": {
    "total": 8,
    "pass": 7,
    "fail": 1,
    "skip": 0,
    "not_applicable": 0
  }
}
```

## Gotchas

1. **リポジトリ開発用の `validate-plugin-completeness.py` との関係**: 既存スクリプトは plugin 完全性の総合検査。本 skill の `validate-plugin-package.py` は **PKG ID 別 sub-command** で findings 形式を返す点が異なる。既存をラップせず別実装にする（責務分離）
2. **PKG-001/009 は本 skill 対象外**: B 側で直接実装。本 skill に投げられたら stderr に `unsupported --check value` を出して exit 2 で止まる（`prompts/R1-run-pkg-check.md` の `unsupported_pkg_id` エラー。findings JSON は出さない）
3. **PKG-010〜013 / PKG-015 は対象外**: smoke/permission/rubric 検査は別 skill（B が直接 or 専用 assign）
4. **`skill-only` plugin への PKG-003 適用は禁止**: 名前空間検査は bundle のみ。skill-only に投げられたら `not_applicable` を返す
5. **fail（exit 1）でも findings はJSON 出力**: findings JSON は stdout（`--output` を渡したときはそのファイル）に出す。stderr に出るのは exit 2 の理由だけで、進捗ログは出さない。入力エラー（exit 2）だけは findings を出さず、stderr の理由で止まる

## Additional Resources

- `scripts/validate-plugin-package.py` — PKG-002〜008 / PKG-014 sub-command 実装
- `scripts/render-pkg-findings.py` — findings JSON → 人間可読 markdown レポート
- `schemas/findings.schema.json` — findings JSON 出力 schema
- `prompts/R1-run-pkg-check.md` — R1 単発検査時の応答テンプレ
- `ref-pkg-contract` — PKG ID 表・package-contract schema の正本参照
- 設計書: 36章（正本）、34a §4（PKG-003 共有名前空間）、03章（PKG-004 frontmatter 必須キー）
