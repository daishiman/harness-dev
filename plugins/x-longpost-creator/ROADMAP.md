# Roadmap — x-longpost-creator

## 次にやる候補

| 項目 | 目的 | 状態 |
|------|------|------|
| scripts のテスト維持 | x-longpost 固有の text / visual / contract / log parity テスト一式で回帰検証。`validate-headings.js` の F4/F5/F6 と失敗原子性に加え、2サムネイルの既定生成・strict寸法・構造一致・review receipt/hash ゲートを検証済み | 実装済み |
| 移植元（ボルト版）3.31.0 の取り込み | 書く前に読むもの（本人の指示・手直しの台帳・直近の書き方・届け方の学び）、置き場の決まり、段を束ねるスクリプト（`prep.js`・`assemble.js`・`xl-check.js`・`place.js`）を skill と scripts へ移した。移植元の変更履歴と使用記録は `references/vault-history/` に写した | 実装済み |
| 検証フラグの既定化 | `xl-check.js` と `assemble.js` は `validate-headings.js` を常に `--file <f> --strict-h2-count` で回すので、この2本を通る回は H5 と F1〜F6 が FAIL 判定になる（呼び出しの機械強制は済み）。残りは `validate-headings.js` を単独で呼ぶ回で、`--strict-h2-count` を付けないと H5 は警告に落ち、`--file` を渡さないと F1〜F6 は回らない。単独で呼んだときの既定を strict 側へ倒すかを決める（`EVALS.json` の known_limitations 参照） | 一部実装 |
| `distributable: true` 化 | 個人パスの除去は完了済み（出力先は 引数 → `XLP_OUTPUT_DIR` → `${XLP_VAULT_ROOT}/05_Project/X` の順で決め、決まらなければ rc=2 で何も書かない fail-closed）。残る非配布理由は特定の書き手のスタイルゲノム依存と個人 vault の運用前提。この 2 点を切り出せるか検討する | 検討中 |
| スタイルゲノムの外部化 | 現在 plugin ルートの `references/style-genome.md` に L1〜L8 の値を焼き込んでいる。書き手ごとに差し替え可能な入力として切り出せば、plugin を書き手非依存にできる | 検討中 |
| 短文投稿フォーマットの追加 | 移植元は 8 パターン。実測 Views の再集計で有効パターンを見直す | 検討中 |
| Codex 経路の実画像検証 | 実行ファイル preflight・argv 構築・dry-run・欠落時の retry ゼロは自動検証済み。課金を伴う実画像生成と session image 回収は Codex 上で未検証 | 一部実装 |

## やらないこと

- scripts の Python 移植 — Node.js のまま維持する（移植時に確定済み）
- 移植元スキルの履歴を CHANGELOG へ混ぜること — CHANGELOG は plugin の版（v1.0.0 から）だけを書く。移植元（ボルト版）3.31.0 までの変更履歴と使用記録は `references/vault-history/` に元の中身のまま写して残す（読むだけ）
- 絵文字の条件付き許可 — 絶対遵守ルールとして例外を設けない
