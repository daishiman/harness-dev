---
name: capability-build
description: 利用者がスキル、コマンド、エージェント、フック、ハーネスの作成や改訂を明示したときに、構築・検証・配布を進める。
---

# /capability-build

`<kind> <name>` または `--handoff <path>` と、`--stage draft|release`、`--antigravity` 等を利用者の入力から読む。既定は初稿。対象・書き込み先・処理段階を確定してから作業する。

- 新しい単体スキルや複数部品のハーネスの初稿は、配布パッケージの [初稿作成手順](../../assets/antigravity/capability-build/SKILL.md) と [ハーネス構築手順](../../assets/antigravity/capability-build/resources/build-harness.md) を使う。手順内のテンプレートと検証スクリプトはプラグインの `skills/run-build-skill/` にある。
- 改訂・引き継ぎ・release は [run-build-skill](../run-build-skill/SKILL.md) と [Antigravity での実行](../../references/antigravity-runtime.md) を読む。共通の構築契約の承認、検証、成果物を維持する。ホスト固有の証跡が欠けたときは、未通過のゲートを明示する。
- `--antigravity` 指定時は、通常の品質ゲートを通した後で [4 製品向けの配布](../../references/antigravity-packaging.md) を実行する。利用者の自然文をシェル引数に埋め込まない。

生成した実ファイルと検証結果を示す。初稿の後の診断や release は利用者が選んだ場合に進める。
