---
name: extract-blueprint
description: 対象 URL から C01 のローカル draft 生成を起動する。diagnose 選択後は C02 の独立 verdict を同じ draft_hash で取得し、FAIL 時は runtime request budget をリセットせず有界に停止する。
kind: command
version: 0.1.0
owner: harness maintainers
since: 2026-07-11
argument-hint: "<url> [--crawl-mode single|full_site] [--resume]"
allowed-tools: Read, Bash, Skill
disable-model-invocation: false
entrypoint: run-extract-blueprint
---

# /extract-blueprint

`$ARGUMENTS` で指定された URL のブループリントを C01 で生成する。利用者が `diagnose` を選んだ場合は、C01 の完了後に C02 を独立 context で起動し、verdict receipt を照合する。パス解決はプラグインルートの `skills/run-extract-blueprint/SKILL.md` の Runtime root contract に従う。
Marketplace から install した場合の呼び出し名は通常 `/extract-system-blueprint:extract-blueprint`。

## 振る舞い

1. **入力パース**: `$ARGUMENTS` の先頭を対象 URL 1 件として取り出す。URL が無ければ argument-hint を表示して停止する。`--crawl-mode single|full_site` (既定 single) と `--resume` は C01 への passthrough として保持する。

2. **Step1 — ローカル draft 生成 (C01)**。Claude Code では `Skill(run-extract-blueprint, args="<url> [--crawl-mode ...] [--resume]")` を起動する。ほかの製品では同じ引数で上記の C01 を実行する。C08 hook の bootstrap は C01 の R1 冒頭の単一 Python 呼び (`python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/authz-classify.py" --url <url> ...` が親dirごと原子的に用意する) が正本 — command 層で単独 `mkdir` を先行させることは**禁止** (dir 発見で hook が即アクティブ化し、evidence の唯一の producer である C12 呼び自身が evidence 不在=fail-closed deny で遮断される bootstrap deadlock)。提示した draft を利用者が `accept-as-is` で受け取った時点で完了する。`diagnose` 選択後は C01 の決定論チェックが通り、draft ディレクトリと固定済み `draft_hash` が返った場合だけ Step2 へ進む。C01 が失敗した場合は理由を提示して停止する。

3. **Step2 — 独立 verdict (C02)**。プラグインルートの `skills/assign-blueprint-fidelity-evaluator/SKILL.md` の Runtime root contract に従い、`--draft-dir` に Step1 の draft ディレクトリの絶対 path を渡して独立 context で起動する。C02 の完了後、C02 と同じ receipt ディレクトリから `${ESB_VERDICT_DIR:-.esb-verdict}/<draft_hash>.verdict.json` を読む。

4. **Step3 — 独立品質判定 (完結)**: `doc-emit.py --verify-draft <draft-dir>` の標準出力を Step1 の `draft_hash` と C02 receipt の `draft_hash` の両方に照合する。終了コードが非0、または3値の不一致は再評価に戻す。
   - **verdict=PASS かつ draft_hash 一致**のとき、ローカル draft を独立品質評価 PASS として確定する (パイプライン完結)。
   - **verdict=FAIL / verdict receipt 不在 / draft_hash 不一致**なら **PASS としない**。runtime request budget を **リセットせず** (既消費分を引き継ぐ)、C02 の `findings[]` を差し戻し理由として提示して**有界に停止**する (bounded handback)。budget 非リセットの保証 scope は**同一 out-dir (同一 run-dir) 内**: 同一 run-dir で再抽出する限り既消費分を引き継ぎ初期化されない (別 out-dir は per-run 予算が新規に始まる)。瞬間負荷レバー (並列 1・最小間隔・Retry-After・停止条件) は out-dir 非依存で常に不変。

## 順序保証

```
[Step1] C01 → ローカル draft 提示 → accept-as-is で完了 / diagnose で改善・自己検証・draft_hash 固定
[Step2] diagnose 選択後の draft → C02 (独立 context) → draft_hash に束縛した verdict を発行
[Step3] verdict=PASS かつ draft_hash 一致 か? ── NO → budget 非リセットで有界差し戻し
                                              └ YES → ローカル draft を独立品質評価 PASS として確定 (完結)
```

- 本 command は起動順序の責任だけを持ち、抽出・評価の実装は C01/C02 が担う (薄いラッパ)。

## 引数

| 引数 | 説明 |
|---|---|
| `<url>` | 対象システムの公開 URL 1 件 (必須) |
| `--crawl-mode single\|full_site` | C01 への passthrough (既定 single)。full_site は per-run 有界 + multi-run resume で全 in-scope URL へ到達 |
| `--resume` | C01 への passthrough。前 run の site coverage manifest から継続する |

## 失敗時

- URL 未指定: argument-hint を表示して停止。
- C01 が失敗した場合は、決定論チェックの失敗などの理由を提示して停止する。
- C02 verdict=FAIL / receipt 不在 / draft_hash 不一致: PASS とせず、budget 非リセットで C02 findings を差し戻し理由として提示 (bounded handback)。

## 注意

- 本 command は薄いラッパ。忠実性の設計品質は C02 (独立評価器) が担う。command 単体では品質可否を判定しない。
- 認証必須領域への無断到達・実侵入・認可外スクレイピングをしない (C12 が allow した AuthzEvidence 範囲外は C08 が fail-closed 遮断)。参考/学習目的限定。
