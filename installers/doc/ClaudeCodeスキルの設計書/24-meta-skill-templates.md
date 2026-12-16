# 24. メタSkillの作成仕様と評価基準

## 作成の入力と成果物

[作成・改善・監査の入口](../../../plugins/harness-creator/skills/run-build-skill/SKILL.md) が、[作成仕様](../../../plugins/harness-creator/skills/run-build-skill/schemas/capability-spec.schema.json) を読み、同じ生成器から各種別の成果物を出す。既存計画の brief は作成仕様へ変換する。完成物の品質と権限の境界は [ハーネス較正の正本](../../../plugins/harness-creator/references/harness-calibration-canon.md) に従う。

[共通テンプレート](../../../plugins/harness-creator/skills/run-build-skill/templates/capability.md) は作成仕様の値を本文へ反映する。パッケージに含まれる資産は対象プラグインの定義と実体を参照する。

## 評価の正本

[設計 rubric](../../../plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json) が L0。[機械採点の上書き](../../../plugins/harness-creator/skills/run-build-skill/references/rubric.json) が L2。既存の大きさの制約を改めるときは [27章の改正手順](27-rubric-governance-runbook.md) を使う。

### rubric の hard limits（本章が由来）

rule の本数・check 式・severity の正本は `ref-skill-design-rubric/references/rubric.json` である（rubric 1.6.0 時点で 41 rule、threshold 80、severity_weights は high -20 / medium -10 / low -3）。本章が由来になっている上限値は次のとおりで、値は rubric.json の最上位キーに置かれている。

| キー | 値 | 対応する rule |
|---|---|---|
| `max_skill_md_lines` | 300 | BD-003（high）: 本文 300 行以下 |
| `trigger_count_min` / `trigger_count_max` | 2 / 3 | FM-003（medium）。ただし `validate-frontmatter.py` と `lint-skill-description.py` は 2 個ちょうどを強制する |
| `description_no_action_detail` | true | FM-004（medium）: description に動作の詳細を書かない |

rubric の例を本章に別形式（YAML など）で写すと、実物とずれたまま誤誘導になる。値や rule を変えるときは本章ではなく rubric.json を `run-skill-rubric-governance` の手順（27章）で改正し、本章の表はその結果に合わせる。

## scripts/ クロスプラットフォーム制約

`run-build-skill` の `scripts/` は次に従う:

- **Python 3 標準ライブラリのみ**（pip install 禁止）
- Windows でも Python 実装に閉じ、PowerShell 固有の構文を本文に直書きしない（`ref-cross-platform-runtime`）。現状 harness-creator は `.ps1` ラッパーを同梱していない。
- Python が無い Windows でのフォールバック（PowerShell 経路、または利用者への確認）と OS 判定は [22-cross-platform-runtime.md](./22-cross-platform-runtime.md) を参照

これにより Mac/Windows 両環境でメタSkillが動作する。
