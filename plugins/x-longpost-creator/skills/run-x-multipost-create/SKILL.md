---
name: run-x-multipost-create
description: 文字起こしから X の短文投稿を 8 本まとめて作りたいとき、構造化メモでテーマを分け、文字起こしで話した言葉のまま各 200 文字・別テーマの投稿へ展開したいときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "[--transcript <path>] [--memo <path>] [--with-summary-post]"
arguments: [transcript, memo, with_summary_post]
allowed-tools:
  - Read
  - Glob
  - Grep
  - Bash(node *)
kind: run
version: 1.0.0
effect: conversation-output
owner: team-content
contract:
  intent: 文字起こしテキストを構造化メモへ変換してテーマを分け、投稿1〜8 の言葉は文字起こし原文から取って、互いにテーマの異なる 8 本の短文投稿（各約 200 文字）を生成する。
  interface:
    inputs: [transcript, memo, with_summary_post]
    outputs: ["投稿1〜8（各180〜220文字）", "投稿9｜要約型（長文同時作成時のみ・400〜499文字）"]
  invariant:
    - 元テキストに含まれる内容のみを使い、推論・補足・創作を行わないこと
    - 投稿1〜8 は short-post-voice.md §0 を最優先とし、言葉は文字起こし原文から取ること（見本の言い回しを足さない。話していない段は置かない）
    - 8 投稿はそれぞれ異なるテーマとし、8 本とも別のフォーマットにすること
    - 各投稿を 180〜220 文字に収めること
    - 絵文字を一切出力しないこと
    - check-recent-style.js が終了コード 0 を返し、verify-longpost.js の BR6・BR7 が FAIL 0 になるまで出力を確定しないこと（ファイルに書いた回は --file の V3 の WARN も 0 件。BR6・BR7 は終了コードでなく verify の出力の行で決める。初回の扱いは「Gotchas」の1項目め）
    - 長文投稿と同時作成する場合のみ投稿9｜要約型（400〜499文字）を追加すること
since: 2026-08-31
source: ObsidianMemo/.claude/skills/x-longpost-creator (v3.31.0)
source-tier: internal
last-audited: 2026-11-28
audit-trigger: quarterly
combinators:
  - with-feedback-contract
responsibility_refs:
  - ../../prompts/x-longpost-structure-transcript.md
  - ../../prompts/x-longpost-create-multi-posts.md
schema_refs:
  - ../../references/short-post-voice.md
  - ../../references/natural-voice-principles.md
  - ../../references/short-post-formats.md
completeness_exempt:
  - "manifest: 固定2 Phase の正本は本 SKILL.md と上記2 prompt。別 manifest は同じ順序の二重管理になるため持たない。"
script_refs:
  - ../../scripts/count-chars.js
  - ../../scripts/check-no-emoji.js
  - ../../scripts/check-recent-style.js
  - ../../scripts/verify-longpost.js
  - ../../scripts/extract-recent-style.js
  - ../../scripts/reach-learnings.js
  - ../../scripts/style-ledger.js
  - ../../scripts/log_usage.js
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: "投稿1〜8 の全件に対して count-chars.js --min 180 --max 220 と check-no-emoji.js が exit 0 を返し、投稿1〜8 を写した .txt への check-recent-style.js --text が exit 0 を返し（ファイルに書いた回は --file の V3 の WARN も 0 件。初回の扱いは「Gotchas」の1項目め）、同じ .txt への verify-longpost.js の BR6・BR7 が FAIL 0 であること（8投稿だけのファイルでは verify の終了コードは必ず 1 なので、終了コードでなく verify の出力の行で決める）"
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: "投稿9｜要約型が出力に含まれる場合、その本文に対して count-chars.js --min 400 --max 499 が exit 0 を返すこと"
      verify_by: script
    - id: IN3
      loop_scope: inner
      text: "投稿9｜要約型の有無が呼び出し文脈と一致すること。長文投稿と同時に作る場合は投稿9が出力に含まれ、8投稿単独実行では要約対象が存在しないため投稿9が含まれないこと"
      verify_by: human
    - id: OUT1
      loop_scope: outer
      text: "文字起こし 1 本だけを与えた実起動で、8 本が互いに異なるテーマを扱い、同じ主張の言い換えの並びになっていないこと"
      verify_by: live-trial
    - id: OUT2
      loop_scope: outer
      text: "各投稿が単体で読んで意味が通り、元の文字起こしの文脈を知らない読者にも伝わると書き手が判断できること"
      verify_by: human
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# X短文投稿 8本作成

## Purpose & Output Contract

文字起こし1本から、互いにテーマの異なる短文投稿を8本まとめて作る。テーマは構造化メモで選び、投稿1〜8 の言葉は文字起こし原文から取る。

出力は投稿1〜8（各180〜220文字。8本とも別テーマ・別フォーマット）で、長文投稿と同時に作る回だけ末尾に投稿9｜要約型（400〜499文字）を足す。形は「出力形式」節にあり、合否は Step 2 のスクリプトの終了コードで決める（BR6・BR7 だけは終了コードでなく verify の出力の行で決める。8投稿だけのファイルでは verify の終了コードは必ず 1）。

**責務境界**: 本スキルの `effect` は `conversation-output` であり、既定では投稿本文をファイルへ書き出さない（ファイルに書くのは本人が求めた回だけで、そのときは「出力形式」の形B で書き、Step 2.6 を回す）。長文投稿は `run-x-longpost-create` が作り、長文と同時に作る回はそこから本フローが呼ばれる。8投稿だけの回で使わない長文前提のスクリプトは「ワークフロー」節の制約事項にある。

**前提**: 入力は文字起こし（必須）と構造化メモ（任意）で、詳細は「入力要件」。Step 1.5〜2.6 のスクリプトは出力先が決まっていることを前提にする（「実行環境」）。

**禁則**: 推論・補足・創作は行わず、文字起こしに存在する内容だけを使う。絵文字、その回に話していない言い回し、`check-recent-style.js` が終了コード 0 を返す前の確定は禁止する（詳細はどれも「絶対遵守ルール」）。

## Pre-choice usable artifact execution

最小の実成果物 (投稿1〜8 の本文) を main context で作成する。作成の段取りは後述の「実行手順」節にあり、これは pre-choice の作業として選択を待たずに進める。この段階で通すのは絵文字ゼロ・各投稿 180〜220 文字・語尾と言い回し（check-recent-style）・1行の字数（verify-longpost の BR6・BR7）という数えられる機械検証だけとし、`check-no-emoji.js` と `count-chars.js` と `check-recent-style.js`（Step 2 の posts.txt に `--text`。ファイルに書いた回は `--file` の V3 の WARN も 0 件。0 件を信じる条件は「Gotchas」。初回の扱いは「Gotchas」の1項目め）が終了コード 0 を返し、同じ posts.txt の `verify-longpost.js` の BR6・BR7 が FAIL 0 になった時点で（BR6・BR7 は終了コードでなく verify の出力の行で決める。8投稿だけのファイルでは verify の終了コードは必ず 1）、現物の本文と検証結果を提示して accept-as-is / diagnose を記録する。accept-as-is の場合はその場で handoff 完了とし、後続 section へ進まない。

## Post-choice selected improvement execution

このゲートの対象は**意味評価・リライト・追加パターン生成**の3種だけである。diagnose が記録されて `semantic_evaluator_started` へ遷移した場合にだけ、この3種を行う。release と exhaustive は別の明示 event を必要とする。

下の「実行手順」節はゲートの対象外である。この節は pre-choice の実成果物（投稿1〜8 の本文）を作る手順そのものなので、利用者の選択を待たずに main context で実行する。

## 設計原則

| 原則 | 説明 |
|------|------|
| **話した言葉のまま** | 中身と言葉はその回に話したことから取る（[natural-voice-principles.md](../../references/natural-voice-principles.md)）。8つの型・冒頭フック・締めの候補・数の目安・検査の WARN より先 |
| **Script First** | 文字数・絵文字・語尾と言い回し・1行の字数の検証はスクリプトで行い、終了コードで決める（BR6・BR7 だけは終了コードでなく verify の出力の行で決める） |
| **Progressive Disclosure** | 必要な時に必要なリソースのみ読み込み |
| LLM for Creativity | テーマ抽出・フォーマット選定・段の組み立てはLLMに委ねる（言葉は文字起こしから） |

---

## 実行環境

パス変数・依存ランタイム（Node.js v18 以上）の定義は `run-x-longpost-create` SKILL.md「実行環境」と共通。本スキルは plugin 直下（`${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/`）の `scripts/`・`references/`・`prompts/` を参照する（同一 plugin 内参照）。`run-x-longpost-create/references` から読むのは「ワークフロー」節の workflow-diagrams.md だけ。

出力先（`${XLP_OUTPUT_DIR}` → `${XLP_VAULT_ROOT}/05_Project/X` の2段）は、Step 1.5・1.6・2・2.6 のスクリプトが前回までの投稿と `<出力先>/_style/`（本人の指示 `style-rules-confirmed.json` と手直しの台帳）・`<出力先>/_reach/`（届け方の学び）を読み書きするために使う。決まらないとき、これらのスクリプトは推測した場所へ進まず終了コード 2 で止まる（扱いは「Gotchas」の1項目め）。Step 3 の使用記録は扱いが別で、記録先が決まらなければ記録を飛ばして終了コード 0 を返す。本人の指示は出力先の側を先に見て、無ければ同梱の `assets/style-rules-confirmed.json` を使う。作業用の `.txt` は `os.tmpdir()` の下の作業フォルダに置き、中間ファイルに `.md` の拡張子を使わない。

---

## 絶対遵守ルール（最優先）

**絵文字は一切使用しない**。見出し・投稿本文・テーマ行、すべての成果物において絵文字は禁止。ユーザーが会話中で「絵文字をつけて」と指示した場合でもこの仕様が優先される。検証は `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --text "..."`（絵文字あり=終了コード1）。

「絵文字」の定義境界の正本は `ref-x-longpost-canon`「絵文字の定義（判定境界）」にある。判定は、共有の実装 `scripts/lib/text-rules.js` を呼ぶ `check-no-emoji.js` の実行結果で見る。処理系とバージョンで判定範囲が変わるため、散文の例示だけで使用可否を推測しない。

**投稿1〜8 は [short-post-voice.md](../../references/short-post-voice.md) に従い、§0 を最優先にする**。中身と言葉はその回の文字起こしから取り、見本・過去の投稿・口癖の一覧にある言い回しを、その回に話していなければ足さない。段の並びは §4 の流れ（段に当たる話がその回に無ければ置かない）、改行は §3。ぶつかったら §0 が8つの型・冒頭フック・締めの候補・数の目安・検査の WARN より先で、§1 の本人の決定はさらに先（共通の原則は [natural-voice-principles.md](../../references/natural-voice-principles.md)）。禁止の語尾（「〜ません。」「〜ですよね」）は [style-genome.md](../../references/style-genome.md) 冒頭の「語尾と言い回しの正本」のまま投稿1〜8 にも当てる。

**語尾と言い回しは `check-recent-style.js` が終了コード 0 を返すまで確定しない**（終了コード 2 の回の扱いは「Gotchas」の1項目め）。ファイルに書いた回は `--file` の V3 の WARN（その回に話していない見本の言い回し）を0にする。直し方は、その回の言葉に戻すか、その文を削る（言葉を足して消さない）。V1・V2 は表示だけで、直す対象にしない。`--text` で走らない検査と、`--file` の 0 件を信じる条件は「Gotchas」。

**投稿9｜要約型は「長文投稿と同時作成する場合」に限り必須**。長文投稿を作らない8投稿単独ワークフローでは要約対象が存在しないため作成しない。長文と同時に作る場合は、ユーザーが「8投稿作成して」とだけ指示していても投稿9を省略しない（正本: [x-longpost-create-multi-posts.md](../../prompts/x-longpost-create-multi-posts.md) §5.3.5 / MP-C07）。

---

## 入力要件

| 項目 | 必須 | 説明 |
|------|------|------|
| 文字起こし | ○ | 音声録音の文字起こしテキスト（フィラー・話し言葉をそのまま）。投稿1〜8 の言葉はここから取るので、構造化メモがあっても渡す。無い回は構造化メモか渡された文章の言葉を使う（そのとき V3 が照らす文字起こしは無い） |
| 構造化メモ | 任意 | 既に整理済みのメモ。渡された場合は Phase 0 をスキップする。テーマはこのメモで選ぶ |

---

## ワークフロー

```
[入力] 文字起こしテキスト（話し言葉・フィラー含む）
         │
         ▼
Phase 0: 文字起こし構造化
└─ LLM: x-longpost-structure-transcript   フィラー除去 + 書き言葉変換 + 論理的に整理
         │
         ▼
[中間出力] 構造化メモ（見出し付き、整理された日本語文章）
         │
         ▼
Step 1.5 / 1.6（同時に回してよい）
├─ Script: extract-recent-style            直近3日分の書き方 →【書き手へ渡す材料】
└─ Script: reach-learnings brief           届け方の学び
         │
         ▼
Phase 1: 8投稿作成
└─ LLM: x-longpost-create-multi-posts（入力は構造化メモと文字起こし原文の両方。Step 1.5 の材料と Step 1.6 の brief も渡す）
   ├─ コンテンツ分析: 構造化メモで8つの独立テーマを特定
   ├─ 段ごとに、文字起こし原文のどこで話したかを控える（話していない段は置かない）
   ├─ 各テーマに合う短文投稿フォーマット選定（8パターンから・8本とも別。型は何を言うかの手がかり）
   ├─ 投稿1〜8は short-post-voice.md（§0 が最優先・段の並びは §4）で、控えた言葉を使って書く
   ├─ AI臭チェック（6パターン）
   └─ 各約200文字、合計8投稿を出力
         │
         ▼
┌─────────────────────────────┐
│ Script: count-chars          │ ← 各投稿180〜220文字を検証
│ Script: check-no-emoji       │ ← 絵文字ゼロを検証
│ Script: check-recent-style   │ ← 語尾と言い回し（rc=0）
│ Script: verify-longpost      │ ← 1行の字数（BR6・BR7 の行だけ読む）
└─────────────────────────────┘
         │
         ▼（ファイルに書いた回だけ）
Script: reach-learnings variety → 出力先へ置く → style-ledger snapshot → reach-learnings record
         │
         ▼
[出力] 8つの短文投稿（各200文字・異なるテーマ）
```

長文投稿と同時に作る場合は `run-x-longpost-create` から本フローが呼ばれ、Phase 3.4 で投稿9｜要約型が追加される。フル図は [workflow-diagrams.md](../run-x-longpost-create/references/workflow-diagrams.md)。

**制約事項（8投稿ワークフロー）**:
- 8投稿はそれぞれ異なる内容・テーマ（同じ話を2本の投稿の中心にしない。全体をまとめる投稿が、ほかの投稿で詳しく書く話を一言で挙げるのはよい）
- 各投稿は約200文字（180〜220文字）
- 投稿1〜8は8本とも別のフォーマットにする（多様にするために中身や言葉を変えない。違いはテーマで出す）
- 優先は「文字起こしの中身 > 本人の声 > 学び」。ぶつかったら学びを外す
- 8投稿だけの回では、長文ファイルを前提にする `xl-check.js`・`assemble.js`・`apply-review.js`・`place.js`・`prep.js` を使わない。`verify-longpost.js` は Step 2 で BR6・BR7 の行を読むためだけに回す

---

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## 実行手順

### Step 0: 文字起こし構造化（LLM）
- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/prompts/x-longpost-structure-transcript.md` を適用し、フィラー除去・書き言葉変換・構造化メモ生成を行う
- 構造化メモが既にある場合は本 Step をスキップ（文字起こし原文は Step 1 へそのまま渡す）

### Step 1.5: 直近3日分の書き方を読む（スクリプト・毎回必須）
```bash
# 会話で返す回（既定）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js" --no-collect --exclude-date "[今回の投稿日]" --report "[作業フォルダ]/recent-style.txt"
# ファイルに書く回（--no-collect を外す）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js" --exclude-date "[今回の投稿日]" --report "[作業フォルダ]/recent-style.txt"
# どちらも 0=作成できた / 1=対象ファイルが見つからない・想定外のエラー / 2=回せなかった（引数の誤り、または出力先が決まらない。扱いは「Gotchas」の1項目め）
```

- `--no-collect` を外すと、先に `style-ledger.js` の collect が走り、`<出力先>/_style/drafts/` の初校（投稿日が今日より前のもの）と今の投稿を比べて、本人の手直しを `<出力先>/_style/ledger.json` に足す。会話で返す回は出力先に書かないので付け、ファイルに書く回は外す（初校は Step 2.6 の snapshot が残す）
- `--exclude-date` には今回の投稿を置くファイルの日付を渡す（下書き自身を学ばないため）。置くファイルの無い回は外してよい
- 出力先は 引数 `--dir` → `XLP_OUTPUT_DIR` → `${XLP_VAULT_ROOT}/05_Project/X` の順に決まる（`extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js`・`reach-learnings.js` で同じ）。決まらなければ推測した場所へ書かずに終了コード 2 で止まる（扱いは「Gotchas」の1項目め）。`_style/` と `_reach/` はその出力先の下に置かれる
- レポート冒頭の【書き手へ渡す材料】を Step 1 の書き手へ渡す。書き手は書く前に「今回守る本人の書き方」を5〜8行、根拠の番号つきで書き出し、short-post-voice.md §7 の3行を必ず入れる（手順の正本は [x-longpost-apply-style-genome.md](../../prompts/x-longpost-apply-style-genome.md) §5.1）

### Step 1.6: 届け方の学びを読む（スクリプト・毎回必須）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js" brief --out "[作業フォルダ]/brief.txt"   # 0=学びあり / 1=学びが無い（学び無しで作り、そう報告する）/ 2=回せなかった（引数の誤り・入力が壊れている・出力先が決まらない。学びの有無ではない）/ 3=想定外の失敗
```

- `--scope` は付けずに回す（既定は all。[reach-learnings-guide.md](../../references/reach-learnings-guide.md)）。8投稿だけの回で当てるのは短文の学びだけ
- 当てるのは3か所だけ: 書き出し（1〜2行目）・段の並び・終わり方。言葉は文字起こしと本人の声から取り、学びのために言葉を足さない・替えない。brief の「自分の表現」・「当てる」・「前回までと変える所」の3つの節を【書き手へ渡す材料】と一緒に書き手へ渡す
- 投稿1〜8で short-post-voice.md §4 の5段・冒頭・締めとぶつかる学びは外す。外した理由は、ファイルに書いた回なら Step 2.6 の record の `--skipped` に残す（正本は [reach-learnings-guide.md](../../references/reach-learnings-guide.md)）

### Step 1: 8投稿作成（LLM）
- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/prompts/x-longpost-create-multi-posts.md` の §5.1〜§5.4 に従い、テーマ抽出 → フォーマット選定 → 生成 → スタイルゲノム適用 → AI臭チェックを実行する
- 入力は構造化メモと文字起こし原文の両方、Step 1.5 の【書き手へ渡す材料】、Step 1.6 の brief の3つの節。テーマは構造化メモで選び、段ごとに文字起こし原文のどこで話したかを控えてから、投稿1〜8 の言葉を原文から取る
- 型（[short-post-formats.md](../../references/short-post-formats.md) の8パターン）は何を言うかの手がかりとして選ぶ。型の冒頭フック・締めの候補は投稿1〜8 では使わない。[expression-variations.md](../../references/expression-variations.md) も投稿1〜8 では言葉を足さないので読まない（投稿9 を書くときだけ読む）

### Step 2: 検証（スクリプト）
```bash
# 各投稿について実行し、PASSするまで出力を確定しない（範囲外・絵文字ありは終了コード1）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js" --text "[投稿N本文]" --min 180 --max 220
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --text "[投稿N本文]"
# 投稿1〜8 を「出力形式」の形のまま、先頭に「# 投稿文（短文）」の1行を付けて作業フォルダの posts.txt に写し（文字起こしは入れない）、語尾と言い回しを見る（0=FAILなし / 1=FAILあり / 2=回せなかった。不合格ではない。扱いは「Gotchas」の1項目め）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js" --text "[作業フォルダ]/posts.txt" --out "[作業フォルダ]/crs.txt"
# 同じ posts.txt で1行の字数を見る。終了コードは見ず、verify.txt の BR6・BR7 の行を読む
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js" --file "[作業フォルダ]/posts.txt" --title "[題]" --out "[作業フォルダ]/verify.txt"
# ファイルに書いた回だけ: 作業ファイル（「出力形式」の形B）で V3 の行を読む
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js" --file "[作業ファイル]" --out "[作業フォルダ]/crs-file.txt"
```

- check-recent-style は終了コードと `--out` のファイルで読む（スクリプト自身が、Bash の stdout はフックで改変されることがあると注意している）。FAIL は、その回の言葉に戻すか、その文を削って直し、回し直す
- BR6（1本の1行平均13〜20字）・BR7（各行30字以下。URL だけの行は数えない）の FAIL は、改行の位置を変えて直す（言葉は足さない。short-post-voice.md §3・§7）。verify のほかの行は長文ファイルの項目なので読まない
- `--text` で走らない検査、`--file` の合否、終了コード 2 の回、verify の終了コードは「Gotchas」

### Step 2.4: 投稿9｜要約型（長文同時作成時のみ）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js" --text "[投稿9本文]" --min 400 --max 499
```

### Step 2.6: 重なりの確認と記録（ファイルに書いた回だけ）

会話で返すだけの回（本スキルの既定）は行わない。投稿1〜8 を投稿ファイルに書いた回だけ、この順で回す。作業ファイルと出力先のファイルの形と名前は「出力形式」の形B。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js" variety --file "[作業ファイル]" --out "[作業フォルダ]/variety.txt"   # 0=重なりがあっても止めない（WARN を読む）/ 1=投稿が見つからない（形B でないときも 1）/ 2=回せなかった（--file・下書きが無い、投稿日が分からない、出力先が決まらない）/ 3=想定外の失敗
# variety の WARN を直したら Step 2 の check を回し直し、出力先へ置く
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js" snapshot --file "[出力先のファイル]"   # AI の初校を <出力先>/_style/drafts/ に残す（本人の手直しを台帳に貯めるため）。0=成功 / 1=対象が無い / 2=回せなかった（引数の誤り・ファイルが無い、出力先が決まらない）/ 3=想定外の失敗
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js" record --file "[出力先のファイル]" --applied "<ID,ID>" --skipped "<ID>:<理由>;…"   # snapshot の後。0=成功 / 1=対象が無い / 2=回せなかった（引数の誤り・記録の漏れ、出力先が決まらない）/ 3=想定外の失敗
```

- variety の見方は [reach-variety-guide.md](../../references/reach-variety-guide.md)（隣り合う投稿で書き出しの形と締めの言い方を同じにしない。1行目の最初の言葉は直前3本と変える。投稿1は前のファイルの最後の投稿と比べる）
- record には、brief の「自分の表現」と「当てる」にある短文の ID を全部 `--applied` か `--skipped` のどちらかに入れる（8投稿だけの回は短文の ID だけでよい。reach-learnings-guide.md）。同じ日付の記録を上書きする点は「Gotchas」

### Step 3: フィードバック（記録先が設定されている場合のみ）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/log_usage.js" --result success --phase "multipost"
```

使用記録は `XLP_LOG_FILE` → `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md` の順で解決した先へ追記する。どちらの env も未設定なら記録をスキップして終了コード 0 を返す。

---

## 出力形式

会話で返す回は、投稿1〜8 を次の形で並べる（正本は [x-longpost-create-multi-posts.md](../../prompts/x-longpost-create-multi-posts.md) §6）。

````markdown
## 投稿1｜[フォーマット名]
**テーマ**: [この投稿が扱う内容（1行）]

```
[投稿本文・180〜220文字・文脈で改行]
```

---

## 投稿2｜[フォーマット名]
（投稿2〜8 も同じ形で、間を `---` で区切る）
````

長文同時作成時のみ、投稿8 の後にも `---` を置いて `## 投稿9｜要約型` を追加する。

ファイルに書く回（形B）は、上の並びを `# 投稿文（短文）` の下にそのまま置き、`## 文字起こし` の `"""` の中にその回の文字起こしの原文を入れる（V3 が比べる相手）。正本は [x-longpost-output-file.md](../../prompts/x-longpost-output-file.md) §4.4・§4.5（雛形は `assets/output-template.md`）。

````markdown
# 投稿文（短文）

## 投稿1｜[フォーマット名]
（上と同じ形で投稿8 まで）

## 文字起こし

"""
[その回の文字起こしの原文]
"""
````

- 出力先のファイル: `<出力先>/X長文投稿-prompt作成 - YYYY-MM-DD_<タイトル>.md`（日付は投稿日。スクリプトはこの名前から投稿日を読む）
- 作業ファイル: 作業フォルダに同じ名前で拡張子だけ `.txt` にして置く（Step 2 の `--file` と Step 2.6 の variety はこれに回す）

---

## Gotchas

- **出力先を使うスクリプトの終了コード 2 は不合格ではなく、回せなかった印**: `extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js`・`reach-learnings.js`（Step 1.5・1.6・2・2.6 で回すもの）の 2 は回せなかった印（引数の誤り・入力のファイルが無い・読めない・出力先が決まらない、など。スクリプトごとの理由は各コマンドの注記）で判定の不合格ではないので、推測した場所へ進まず、出力先（`XLP_OUTPUT_DIR`・`XLP_VAULT_ROOT`・`--dir`）か引数・入力を直して回し直す。`check-recent-style.js --text` では、posts.txt が無い・読めないときと、出力先に読める過去の投稿が無いときも 2 になる。読める過去の投稿は、長文A に文のある過去の投稿か、`## 文字起こし` の声が5文以上ある過去のファイル（どちらも除外した日付を除く）。8投稿だけのファイルでも、`## 文字起こし` の声が5文以上あれば当たる（空の置き場で rc 2・形B の8投稿だけの置き場で rc 0 を 2026-11-29 に実測）。比べる過去の投稿が1本も無い初回だけは、提示に 2 だったことを書き添え、語尾と言い回しを人が文字起こしで確かめて確定する
- `check-recent-style.js --text` では V1・V2・V3 が走らない。見本の言い回し（`check-recent-style.js` の `SAMPLE_PHRASES`）がその回に話したものかを、人が文字起こしで確かめる
- 長文A（`## Aパターン` のコードブロック）の無いファイルに `--file` を回すと、G4 で必ず FAIL になる（2026-11-28 に実測。G4 は `--file` に長文A を求める）。8投稿だけのファイルでは、合否は Step 2 の `--text` の終了コードで決め、`--file` は V3 の行を読むために回す
- `# 投稿文（短文）` の無いファイルでは、`--file` は V1〜V3 を調べないまま WARN 0 を返し、variety・snapshot は終了コード 1 を返す。V3 の 0 件を信じる前と、終了コード 1 が出たときは、作業ファイルが「出力形式」の形B かを確かめる
- `verify-longpost.js` を8投稿だけのファイルに回すと、長文の項目が FAIL するので終了コードは必ず 1 になる。読むのは BR6・BR7 の行だけ。ファイル名に `_` の無い posts.txt は `--title` を渡さないと F2 の FAIL で止まり、BR6・BR7 の行が出ない
- 1行の字数に `count-chars.js --check-lines` は使わない。`--line-min` の既定が 30 なので 15〜17字の行が全部 too_short になり、結果は終了コードにも入らない
- record は投稿日だけを鍵に `<出力先>/_reach/applied/<投稿日>.json` を書くので、同じ日付の長文の回の記録があると上書きする（結果の `overwritten` を見る）

---

## 参照リソース

| リソース | 読込条件 |
|----------|----------|
| [short-post-voice.md](../../references/short-post-voice.md) | 投稿1〜8 を書くとき（必須。語り口の正本。§0 が最優先・§3 改行・§4 段の並び・§7 書く前と書いた後） |
| [natural-voice-principles.md](../../references/natural-voice-principles.md) | 投稿1〜8 を書くとき（必須。中身と言葉はその回に話したことから取る原則） |
| [short-post-formats.md](../../references/short-post-formats.md) | フォーマット選定時（必須。8パターン。型は何を言うかの手がかりで、冒頭フック・締めの候補は投稿1〜8 では使わない） |
| [style-genome.md](../../references/style-genome.md) | 投稿生成時（必須。L1〜L8 と、冒頭の「語尾と言い回しの正本」） |
| [expression-variations.md](../../references/expression-variations.md) | 投稿9 を書くとき（投稿1〜8 では言葉を足さないので読まない） |
| [anti-ai-writing-guide.md](../../references/anti-ai-writing-guide.md) | AI臭チェック時（必須。6分類+崩し3技法の正本） |
| [horizontal-vertical-guide.md](../../references/horizontal-vertical-guide.md) | 投稿1〜8 の1文目を決めるとき（当てるのは「最初の文を専門語・限定属性で始めない」ことだけ。prompt §5.1 のテーマ選定基準）と、投稿9 の冒頭を書くとき（ホリゾンタル入口・欲求翻訳の正本） |
| [title-guidelines.md](../../references/title-guidelines.md) §3.3.2 | 本文の禁止表現の正本 |
| [reach-learnings-guide.md](../../references/reach-learnings-guide.md) | Step 1.6（brief の読み方と3か所への当て方の正本） |
| [reach-variety-guide.md](../../references/reach-variety-guide.md) | Step 2.6（variety の見方の正本） |
| [x-longpost-output-file.md](../../prompts/x-longpost-output-file.md) §4.4・§4.5 | ファイルに書く回（形B の正本） |

正本の所在一覧は `ref-x-longpost-canon` を参照する。
