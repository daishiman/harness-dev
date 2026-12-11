---
name: capability-build
description: 利用者が /capability-build を明示して、単体スキルや複数部品を持つハーネスの初稿と導入用プラグインを作るときに使う。
---

# /capability-build

新しいスキルやハーネスを作り、導入用プラグインとして出力する。

## 入力

- `/capability-build skill <名前> [--stage draft] [--antigravity]` に続く自然文を要求として読む。利用者が明示した依頼であることを確認してから作業する。`--antigravity` も指定されたときは、同名のプラグインにそのスキル 1 件を入れ、[ハーネス構築手順](resources/build-harness.md) で 3 製品向けに出力する。
- `/capability-build plugin-composition <名前> [--stage draft] [--antigravity]` は [ハーネス構築手順](resources/build-harness.md) を使い、3 製品向けに出力する。
- `run-...` は実行スキル、`ref-...` は参照スキル。64 文字以内の kebab-case を使う。成果物の用途や出力条件が足りない場合は、作成前に確認する。
- 初稿の新規作成に対応する。`--handoff`、`--update`、`--stage release`、上記以外の単独 Capability、評価・改善の委譲は、対応範囲を伝えて終了する。

## 初稿を作って検証する

1. ホストが表示したこの `SKILL.md` の絶対パス `<ルート>/skills/capability-build/SKILL.md` から `<ルート>` を特定する。利用者のワークスペースにある同名プラグインから探さない。
2. このファイルと同じディレクトリの `resources/templates/run.md` または `resources/templates/ref.md` を読み、目的、境界、実行や参照に必要な指示を要求に合わせて書く。テンプレートは著述の雛形として扱い、Claude Code に固有のツール、フック、外部参照は Antigravity で実際に使うものだけを記述する。
3. `<ワークスペース>` は対象プロジェクトの絶対パスとする。`<ワークスペース>/.build/antigravity-drafts/<名前>/SKILL.md` を新規作成する。同名ディレクトリがあれば上書きせず、利用者にその場所を知らせる。YAML frontmatter には少なくとも `name`、`description`、`kind`（`run` または `ref`）、`owner`、`version` を入れる。版の指定がなければ `0.1.0`。発動条件を `description` に具体的に記述し、必要なら YAML の単一行に引用符を付ける。作成者の指定がなければ `owner: workspace` とする。
4. プラグインルートから以下のスクリプトを呼ぶ。各プレースホルダを実際の絶対パスと名前で置き換え、引数としてそれぞれ引用する。利用者の自然文をシェル文字列に埋め込まない。

   ```sh
   python3 "<ルート>/scripts/build-antigravity-plugin.py" \
     --skill "<ワークスペース>/.build/antigravity-drafts/<名前>" \
     --out "<ワークスペース>/.build/antigravity/<名前>"
   ```

5. 終了コード 0 と JSON の `capability_validation.valid` を確認し、配布内の `skills/<名前>/SKILL.md` の場所を提示する。`agy` が利用できる場合は、配布ディレクトリを `agy plugin validate --strict --json <パッケージのパス>` で検証する。終了コードが 0 以外のときや、`findings` に `error` か `warning` があるときは内容を伝え、検証済みと扱わない。
6. 試し方として `agy plugin install <パッケージのパス>` と、その後の新規セッションでの `/<名前>` を提示する。別の承認なしに利用者環境へインストール、公開、初回診断、release への昇格を行わない。
