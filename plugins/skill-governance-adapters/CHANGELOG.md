# 変更履歴

0.1.17 までの版には、この履歴の記録が無い。

## [Unreleased]

- Windows でも旧パスの外部変更ガードが移動先の終了を待ち、標準入出力と拒否の終了コードを引き継ぎます。

- 起動済みの Claude Code セッションが外部変更ガードを旧パスで呼んだ場合も、移動先のガードが確認と制御を行います。

## 0.1.31 — 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 0.1.30 — 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 0.1.29 — 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 0.1.28 — 2026-12-13

- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 0.1.27 — 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## 0.1.26 — 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 0.1.25 — 2026-12-12

### Fixed (2026-12-12 content-review の指摘を直した)

- 外部変更ガードで Notion 公開スクリプト名の下線・ハイフン両表記を検出し、所定の承認手順を経ない直接呼び出しを拒否するよう修正した。

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。

### Added (2026-12-11 Antigravity から hook を呼ぶ)

- **Antigravity の hook**: `.antigravity-plugin/hooks.json` を足し、Claude Code 用の hook を harness-creator の `antigravity-hook-bridge.py` 経由で Antigravity からも呼ぶようにした。外部知能の文脈を利用者の発話ごとの最初の呼び出し (PreInvocation) で渡し、外部への変更の guard を run_command に当てる。外部への変更は、利用者に確認する経路 (hook-confirm) を Antigravity に配線していないので、確認が要る操作は止まったままになる (fail-closed)。配線するかは利用者が決める。

### 変わったこと

- 外部変更の guard の hook を `scripts/build-external-mutation-guard.py` から直接呼ぶようにし、`hooks/` に置いていた同じ script への symlink を消した。Grok の install は plugin を copy して symlink を落とし、Antigravity の変換は symlink を拒むため、symlink を経由すると hook が動かない製品があった。guard が信頼する置き場所も `scripts/` だけにした。

## 0.1.24 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.25 までの変更は 0.1.25 の節にまとめて書いた。

## 0.1.23 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.25 までの変更は 0.1.25 の節にまとめて書いた。

## 0.1.22 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 0.1.25 までの変更は 0.1.25 の節にまとめて書いた。

## 0.1.21 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 0.1.18 — 2026-11-16

### 変わったこと

- 外部変更の guard の署名の鍵を、`.artifact-delivery/external-mutation/.guard-key` から `.guard-key-local` へ移した。旧名の鍵は commit `cf93ab33` で公開 repo に載ったので、guard は旧名を一切読まない。新しい鍵は `.gitignore` により repo にも配布物にも載らない。
- 鍵を初めて作る直前に、その時点の未完了の preview を key-rotation の記録で退役させる。schema の `kind` に `key-rotation` を足した。
- run-governance-adapters と run-skill-feedback の `artifact_delivery` を、`artifact-delivery-v1` を指す 1 行に替えた。利用者が選ぶのは accept-as-is と diagnose の 2 つになった。

詳しい決まりは `references/external-mutation-guard-contract.md` の「署名の鍵」と「移行」にある。

### インストール済みの写しを 0.1.18 へ更新する手順

前提: この版が main に入り、marketplace `harness-local` が指す checkout を `git pull` で最新にしてあること。

1. 開いている Claude Code と Codex のセッションを、すべて閉じる。新しいセッションの起動時に plugin が更新される。自動更新を切っている場合や確実にしたい場合は、利用者の端末で次を実行する。

   ```sh
   claude plugin marketplace update harness-local
   claude plugin update skill-governance-adapters@harness-local
   ```

2. 版と installPath を確かめる。

   ```sh
   claude plugin list | grep skill-governance-adapters
   python3 -c 'import json,os; d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json"))); print([(e["version"], e["installPath"]) for e in d["plugins"]["skill-governance-adapters@harness-local"]])'
   ```

   期待: version が `0.1.18`、installPath が `~/.claude/plugins/cache/harness-local/skill-governance-adapters/0.1.18`。`0.1.17` のままなら cache が更新されていないので、1 のコマンドを実行し直す。

3. 新しいセッションで、新しい guard が動くことを確かめる。
   - bd の書き込みを 1 件だけ、公式の流れ (preview → `CONFIRM EXTERNAL MUTATION <challenge>` → authorize → execute) で通す。
   - `.artifact-delivery/external-mutation/.guard-key-local` ができていて、権限が 0600 であること。

4. 3 が通った後で、利用者の端末から旧名の `.guard-key` の実ファイルを消す。消した後も Bash が止まらないことを確かめる。2 で 0.1.18 を確かめる前には消さない (0.1.17 はこのファイルを読んで動いている)。

### うまくいかなかったときの戻し方

- **古いセッションで Bash がすべて止まった場合。** 0.1.17 は、状態 directory があるのに `.guard-key` を読めないと、すべての Bash を止める。main を pull すると、git が他の checkout の `.guard-key` を作業ツリーから消すので、この状態になる。利用者の端末で次を実行して旧鍵を一時的に戻し、1 からやり直す。新しい guard は旧鍵を読まないので、戻しても信用は広がらない。

  ```sh
  git show <pull 前の commit>:.artifact-delivery/external-mutation/.guard-key > .artifact-delivery/external-mutation/.guard-key
  ```

- **更新前に作った preview が確認できない場合。** 更新前の未完了の preview は、新しい鍵では確かめられない。最初の preview で退役し、Bash を止めなくなる。必要な操作は preview から作り直す。
- **0.1.18 で preview の公式の呼び出しが止められた場合。** hook の stderr の全文と、呼び出しに使った path (`extract-plugin-root.py skill-governance-adapters` が出す絶対 path) を記録して、bd に起票する。0.1.17 へは戻さない。0.1.17 は公開済みの旧鍵で封を確かめるので、戻すと誰でも作れる封を信用する状態に戻る。
