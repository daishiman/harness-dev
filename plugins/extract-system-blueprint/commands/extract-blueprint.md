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

2. **Step1 — ローカル draft 生成 (C01)**。Claude Code では `Skill(run-extract-blueprint, args="<url> [--crawl-mode ...] [--resume]")` を起動する。ほかの製品では同じ引数で上記の C01 を実行する。C08 hook の bootstrap は、C01 の R1-fetch 局面で前 run の `.esb-authz` を退避したあとの単一 Python 呼び (`python3 -I "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/authz-classify.py" --url <url> ...` が親dirごと原子的に用意する) が正本 — command 層で単独 `mkdir` を先行させることは**禁止** (dir 発見で hook が即アクティブ化し、evidence の唯一の producer である C12 呼び自身が evidence 不在=fail-closed deny で遮断される bootstrap deadlock)。提示した draft を利用者が `accept-as-is` で受け取った時点で完了する。`diagnose` 選択後は C01 の決定論チェックが通り、draft ディレクトリと固定済み `draft_hash` が返った場合だけ Step2 へ進む。C01 が失敗した場合は理由を提示して停止する。

3. **Step2 — 独立 verdict (C02)**。プラグインルートの `skills/assign-blueprint-fidelity-evaluator/SKILL.md` の Runtime root contract に従い、`--draft-dir` に Step1 の draft ディレクトリの絶対 path、`--verdict-dir` に receipt ディレクトリの絶対 path (`ESB_VERDICT_DIR`。未設定なら作業ディレクトリの `.esb-verdict` を絶対 path にしたもの) を渡して独立 context で起動する。C02 の完了後、同じディレクトリから `<verdict-dir>/<draft_hash>.verdict.json` を読む。

4. **Step3 — 独立品質判定 (完結)**: `doc-emit.py --verify-draft <draft-dir>` の標準出力を Step1 の `draft_hash` と C02 receipt の `draft_hash` の両方に照合し、次の 1 つの規則で扱う。C02 が receipt を書かずに 1 行の停止理由 (exit code と stderr、または食い違った 2 つの hash) を返したときは、それを利用者へ提示する。
   - **verdict=PASS かつ 3 つの draft_hash が一致**: ローカル draft を独立品質評価 PASS として確定する (パイプライン完結)。
   - **receipt 不在・draft_hash 不一致** (`--verify-draft` が exit 0 以外のときを含む): PASS とせず、Step2 の再評価を **1 回まで** 行う。再評価でも PASS が確定しなければ、停止理由を提示して停止する。
   - **verdict=FAIL**: PASS とせず再評価もしない。receipt の `fail_reasons[]` と `findings[]` を差し戻し理由として提示して停止する。旧 receipt に `fail_reasons[]` が無ければ、取得台帳・ゲート・再計数・再構築の各結果から該当する理由を添える (bounded handback)。
   - どの停止でも runtime request budget を **リセットせず** (既消費分を引き継ぐ)、**有界に停止**する。既消費分を引き継ぐのは、C09 が書いた `<run-dir>/crawl-resume-state.json` を同じ run の後続 C09 (`--continue-run`) へ渡したとき、および再抽出で `--resume` がこの file を前 run から引き継ぎ C12 の `--start-run` と C09 の `--coverage-manifest-in` へ渡したときである。渡さずに C12 を呼ぶと budget は新規に始まり、out-dir を同じにしても引き継がれない。手順は C01 の `skills/run-extract-blueprint/prompts/R1-fetch.md` の 2.5。瞬間負荷レバー (並列 1・最小間隔・Retry-After・停止条件) は常に不変。

## 順序保証

```
[Step1] C01 → ローカル draft 提示 → accept-as-is で完了 / diagnose で改善・自己検証・draft_hash 固定
[Step2] diagnose 選択後の draft → C02 (独立 context) → draft_hash に束縛した verdict を発行
[Step3] verdict=PASS かつ draft_hash 一致 ── YES → ローカル draft を独立品質評価 PASS として確定 (完結)
          ├ receipt 不在・hash 不一致 → 停止理由を提示し Step2 を 1 回まで再評価 → なお未確定なら有界停止
          └ verdict=FAIL → findings を提示して有界停止 (再評価しない・budget 非リセット)
```

- 本 command は起動順序の責任だけを持ち、抽出・評価の実装は C01/C02 が担う (薄いラッパ)。

## 引数

| 引数 | 説明 |
|---|---|
| `<url>` | 対象システムの公開 URL 1 件 (必須) |
| `--crawl-mode single\|full_site` | C01 への passthrough (既定 single)。full_site は per-run 有界 + multi-run resume で全 in-scope URL へ到達 |
| `--resume` | C01 への passthrough。前 run の C09 が書いた `crawl-resume-state.json` から継続する (C11 の `site-coverage-manifest.json` ではない) |

## 失敗時

- URL 未指定: argument-hint を表示して停止。
- C01 が失敗した場合は、決定論チェックの失敗などの理由を提示して停止する。
- C02 receipt 不在 / draft_hash 不一致: PASS とせず、C02 が返した 1 行の停止理由を提示し、再評価を 1 回まで行う。なお PASS が確定しなければ budget 非リセットで停止する。
- C02 verdict=FAIL: PASS とせず再評価もしない。budget 非リセットで C02 findings を差し戻し理由として提示して停止する (bounded handback)。

## 注意

- 本 command は薄いラッパ。忠実性の設計品質は C02 (独立評価器) が担う。command 単体では品質可否を判定しない。
- 認証必須領域への無断到達・実侵入・認可外スクレイピングをしない (C12 が allow した AuthzEvidence 範囲外は C08 が fail-closed 遮断)。参考/学習目的限定。
