# Evaluator Contract: assign-plugin-package-evaluator

## 責務境界

| 検査 | 担当 | 補足 |
|---|---|---|
| PKG-001 公式 CLI strict validate | **B (run-plugin-package-check)** | `claude plugin validate --strict` ラッパー |
| PKG-002〜008 静的検査 | **B の manifest のコマンド** | findings JSON で返す |
| PKG-003・006・008 意味判定 | **本評価者** | 機械検査後に一度、各 ID の判定と証拠を B へ返す |
| PKG-009 外部参照ゼロ | **B** | `run-plugin-package-check/scripts/lint-pkg-009.py` が skill-governance-lint の `lint-external-refs.py` を呼ぶ |
| PKG-010 install smoke | **B** | `scripts/smoke-plugin-install.sh` |
| PKG-011〜013 / PKG-015 出荷前 gate | **B** | uninstall/upgrade/permission/rubric |
| PKG-014 runtime contract | **B の manifest のコマンド** | kind/combinator 宣言と実配線の静的整合を findings JSON で返す |

package 検査は開発・配布時に実行し、通常の skill 起動では実行しない。repo 固有の参照 lint は `run-skill-feedback/workflow-manifest.json` の `build_validation` で開発時に実行し、通常 runtime へは持ち込まない。

## 完了検査の文脈

対象、適用する検査 ID、機械検査の記録を、書き手から独立した読み取り専用の文脈へ渡す。製品別の起動は [正本の「完了検査」行](../../../references/harness-calibration-canon.md#製品別の設定と配置) に従う。

## findings 出力規約

- 1 件の finding に該当する PKG ID を `pkg_id` として記す。
- `severity` は PKG ID 別の既定値（`pkg-id-catalog.yaml` の `severity`）を尊重しつつ、特定 finding の重要度で上書き可能
- `auto_fixable=true` の finding は B 側で自動 commit 候補（`chmod +x` 等）
- `location` は検査したファイルの path + 任意 `:line_number`。script は plugin ディレクトリを resolve してから検査するので、`--plugin` でも `--plugin-dir` でも絶対 path になる（repo root からの相対 path ではない）。PKG-003 の名前衝突だけは衝突した plugin を並べた `plugins/<a>,<b>/skills/<name>` の形

## eval-log 保存

`scripts/validate-plugin-package.py` の単独実行は findings を stdout に返す。終了コードは合格 0、不合格 1、入力エラー 2。機械検査の保存先は B の manifest で指定する。評価者は判定を返し、B が同じ run の各 ID のログへ記録する（27章 §3.1 規約）。

## 公式制約整合

- 34章公式制約 a/b/e（plugin スコープ・permissions・外部参照）は **B が PKG-009/013 で検査**。本 skill は内部構造の整合性のみ
- PKG-007 の対象範囲は catalog、実行規則は `validate-plugin-package.py` の `check_pkg_007` を正本とする。本文や他の `*_refs` の参照は PKG-007 では扱わず、PKG-009 等の別責務で扱う
- 34a 章 INV-1〜12 は PKG-008 の script では見ない。script が見るのは `settings/*.json` の JSON 構文・最上位が object・`$schema` の有無だけで、INV-1〜12 と Layer3 衝突は評価者が読んで判定する（SKILL.md「評価者が読んで判定する条件」）。設定マージ時の動的検証は別 skill

## 改廃

PKG-002〜008 / PKG-014 の **意味変更** は 27章 §4.1 governance 経由。本 skill 内のスクリプト実装変更は P1（governance 不要）。検査関数追加（例: PKG-004 に新規必須キー追加）は schema 変更を伴うため P0_breaking。
