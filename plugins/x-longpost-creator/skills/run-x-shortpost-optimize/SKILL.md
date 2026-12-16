---
name: run-x-shortpost-optimize
description: 冗長で未整理の文章を X の短文投稿へ整えたいとき、8 パターンから型を選び、入力の言葉のまま語り口・改行・AI 臭除去まで通したいときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "[--text <text>] [--file <path>]"
arguments: [text, file]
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
  intent: 任意のテキスト 1 本を、入力の言葉のまま short-post-voice.md の段の並びと改行へ再構成し、スタイルゲノム適用と AI 臭除去を経た投稿文としてコードブロックで出力する。
  interface:
    inputs: [text, file]
    outputs: ["最適化された短文投稿（コードブロック）"]
  invariant:
    - 元の文章の意図を改変しないこと
    - short-post-voice.md §0 を最優先とし、言葉は入力の文章から取ること（見本の言い回しを足さない。当たる文が無い段は置かない）
    - 投稿の本文はコードブロック1つに入れ、ブロックの外には型の名前と選んだ理由の1行と accept-as-is / diagnose の提示だけを置くこと（説明文・解説・前置きを付けない）
    - 改行は文字数ではなく文脈（文節の切れ目）で行い、1行15〜17字前後を目安にして、文節の切れ目で切ること（文節の途中で切らない）
    - 絵文字を一切出力しないこと
    - 最初の文はホリゾンタル入口とし、専門語・限定属性の重ね掛けで始めず、入力に無い欲求語は足さないこと
    - check-recent-style.js --text が終了コード 0 を返すまで出力を確定しないこと（2 は回せなかった印で不合格ではない。扱いは本文の Gotchas の1項目め）
since: 2026-08-31
source: ObsidianMemo/.claude/skills/x-longpost-creator (v3.31.0)
source-tier: internal
last-audited: 2026-11-28
audit-trigger: quarterly
combinators:
  - with-feedback-contract
responsibility_refs:
  - ../../prompts/x-longpost-short-post-optimizer.md
schema_refs:
  - ../../references/short-post-voice.md
  - ../../references/natural-voice-principles.md
  - ../../references/short-post-formats.md
completeness_exempt:
  - "manifest: 固定4 Phase の正本は本 SKILL.md と x-longpost-short-post-optimizer.md。別 manifest は同じ順序の二重管理になるため持たない。"
script_refs:
  - ../../scripts/check-no-emoji.js
  - ../../scripts/check-recent-style.js
  - ../../scripts/extract-recent-style.js
  - ../../scripts/count-chars.js
  - ../../scripts/style-ledger.js
  - ../../scripts/log_usage.js
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: "出力した短文投稿に対して check-no-emoji.js が exit 0 を返し、投稿文を写した .txt への check-recent-style.js --text が exit 0 を返すこと（exit 2 は回せなかった印で合格に数えない。過去の投稿が1本も無い初回だけは exit 2 だったことを提示に書き添え、語尾と言い回しを人が確かめる）"
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: "選定したフォーマットが short-post-formats.md の 8 パターンのいずれかであり、フォーマット名と選定理由が出力に併記されること"
      verify_by: human
    - id: OUT1
      loop_scope: outer
      text: "冗長で未整理の文章 1 本だけを与えた実起動で、短文投稿 1 本と選定フォーマット名が提示された時点で停止し、利用者の選択なしにリライトが繰り返されないこと"
      verify_by: live-trial
    - id: OUT2
      loop_scope: outer
      text: "元文の主張が欠落しておらず、削られたのはフィラーと重複だけであると書き手が判断できること"
      verify_by: human
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# X短文投稿の最適化

## Purpose & Output Contract

冗長・未整理の文章1本を、読みやすい短文投稿1本へ変換する。言葉は入力の文章から取り、語り口・段の並び・改行は短文の正本（[short-post-voice.md](../../references/short-post-voice.md)）に合わせる。8投稿をまとめて作る場合は `run-x-multipost-create` を使う。

**入力**: 文章1本（`--text` か `--file`）。冗長・未整理でもよい。前提の設定は「入力要件」にある。

**出力物と出し方**: 投稿の本文はコードブロック1つに入れ、ブロックの外に1行だけ、選んだ型の名前（[short-post-formats.md](../../references/short-post-formats.md) の8パターンのどれか）と選んだ理由を書く。コピーする対象はブロックの中だけ。ブロックの外に置くのはこの1行と accept-as-is / diagnose の提示（検査の申し送りを含む）だけで、説明文・解説・前置きは付けない（SP-C06）。

**確定の条件**: `check-no-emoji.js` と `check-recent-style.js --text` が終了コード 0 を返し、`count-chars.js` の字数が上限 220字以下になるまで確定しない（下限 180字に届かないときは確定を止めず、Step 5 のとおり届かなかった字数を提示に書き添える）。`check-recent-style.js` の 2 の扱いは「Gotchas」の1項目め。

**禁則**: 意図の改変、入力に無い言い回しの追加、絵文字、ヒアリング、reach-learnings の適用は禁止する（詳しくは「絶対遵守ルール」「スコープ外」）。

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Pre-choice usable artifact execution

最小の実成果物 (短文投稿 1 本) を main context で作成する。作成の段取りは後述の「実行手順」節にあり、これは pre-choice の作業として選択を待たずに進める。この段階で通すのは絵文字ゼロと語尾・言い回し（check-recent-style）と字数の上限（count-chars）という数えられる機械検証だけとし、`check-no-emoji.js` と `check-recent-style.js`（投稿文を写した .txt に `--text`）が終了コード 0 を返し、`count-chars.js` の字数が上限 220字以下になった時点で、現物の本文と選んだフォーマット名を提示して accept-as-is / diagnose を記録する。`check-recent-style.js` が 2 を返したときは「Gotchas」の1項目めのとおりに扱う。accept-as-is の場合はその場で handoff 完了とし、後続 section へ進まない。

## Post-choice selected improvement execution

このゲートの対象は**意味評価・リライト・追加パターン生成**の3種だけである。diagnose が記録されて `semantic_evaluator_started` へ遷移した場合にだけ、この3種を行う。release と exhaustive は別の明示 event を必要とする。

下の「実行手順」節はゲートの対象外である。この節は pre-choice の実成果物（短文投稿 1 本）を作る手順そのものなので、利用者の選択を待たずに main context で実行する。

## 設計原則

| 原則 | 説明 |
|------|------|
| **入力の言葉のまま** | 言葉は入力の文章から取る（[natural-voice-principles.md](../../references/natural-voice-principles.md)）。8つの型・冒頭フック・締めの候補・数の目安・検査の WARN より先 |
| **Script First** | 絵文字・語尾と言い回しの検証はスクリプトで行い、終了コードで決める |
| **Progressive Disclosure** | 必要な時に必要なリソースのみ読み込み |
| LLM for Creativity | 型の選定・段への振り分けはLLMに委ねる（言葉は入力の文章から） |

---

## 実行環境

依存ランタイム（Node.js v18 以上）とパス変数の定義は `run-x-longpost-create` SKILL.md「実行環境」と共通。スクリプトは `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/`、参照リソースは plugin ルートの `references/` と `prompts/` にある。

出力先（引数 `--dir` → `${XLP_OUTPUT_DIR}` → `${XLP_VAULT_ROOT}/05_Project/X`）は、Step 1.5 と Step 5 のスクリプトが前回までの投稿と `<出力先>/_style/`（本人の指示 `style-rules-confirmed.json` と手直しの台帳）を読むために使う。本人の指示は出力先の側を先に見て、無ければ同梱の `assets/style-rules-confirmed.json` を使う。

作業フォルダは node で `os.tmpdir()` の下に作り（`mkdtempSync`）、投稿文は `writeFileSync` で `[作業フォルダ]/post.txt` に書く。投稿文は引用符や改行を含むので引数に埋め込まず、引用符で囲んだ区切り（`<<'XLP_POST'`）の標準入力で渡す（`$` や `` ` `` も展開されない）。

```bash
node -e 'const fs=require("fs"),os=require("os"),p=require("path");console.log(fs.mkdtempSync(p.join(os.tmpdir(),"xlp-short-")))'
node -e 'const fs=require("fs");fs.writeFileSync(process.argv[1],fs.readFileSync(0,"utf8"))' "[作業フォルダ]/post.txt" <<'XLP_POST'
[最適化された投稿文]
XLP_POST
```

---

## 絶対遵守ルール（最優先）

**絵文字は一切使用しない**。投稿本文において絵文字は禁止。ユーザーが会話中で「絵文字をつけて」と指示した場合でもこの仕様が優先される。検証は `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --file "[作業フォルダ]/post.txt"`（絵文字あり=終了コード1）。

「絵文字」の定義境界の正本は `ref-x-longpost-canon`「絵文字の定義（判定境界）」にある。判定は、共有の実装 `scripts/lib/text-rules.js` を呼ぶ `check-no-emoji.js` の実行結果で見る。処理系とバージョンで判定範囲が変わるため、散文の例示だけで使用可否を推測しない。

**投稿の本文はコードブロック1つで出す**。ブロックの外に置くものは「Purpose & Output Contract」の「出力物と出し方」のとおりで、説明文・解説・前置きは付けない（SP-C06）。

**意図の改変は絶対に行わない**（SP-C01）。元の文章が伝えたいことを維持する。

**語り口・段の並び・改行は [short-post-voice.md](../../references/short-post-voice.md) に従い、§0 を最優先にする**（SP-C09）。言葉は入力の文章から取り、見本・過去の投稿・口癖の一覧にある言い回しを、入力に無ければ足さない。段の並びは §4（当たる文が無い段は置かない）、改行は §3。ぶつかったら §0 が8つの型・冒頭フック・締めの候補・数の目安・検査の WARN より先で、§1 の本人の決定はさらに先。禁止の語尾（「〜ません。」「〜ですよね」）は [style-genome.md](../../references/style-genome.md) 冒頭の「語尾と言い回しの正本」のまま当てる。

**語尾と言い回しは `check-recent-style.js --text` が終了コード 0 を返すまで確定しない**（2 の扱いは「Gotchas」の1項目め）。FAIL は、入力の言葉に戻すか、その文を削って直す（言葉を足して消さない）。

---

## 入力要件

| 項目 | 必須 | 説明 |
|------|------|------|
| 投稿化したい文章（`--text <text>`） | ○（`--file` とどちらか一方） | 任意のテキスト（冗長・未整理でも可）。投稿文の言葉はここから取る |
| `--file <path>` | ○（`--text` とどちらか一方） | 文章をファイルで渡す場合 |
| 出力先 | 前提 | `XLP_OUTPUT_DIR` か `XLP_VAULT_ROOT`、または Step 1.5・Step 5 の `--dir`。決まらないと終了コード 2。過去の投稿が1本も無い初回は「Gotchas」の1・2項目め |

---

## ワークフロー（4フェーズ）

```
[入力] 投稿化したい文章（冗長・未整理でも可）
         │
         ▼
Step 1.5: Script: extract-recent-style --no-collect   直近3日分の書き方 →【書き手へ渡す材料】
         │
         ▼
Phase 1: 入力文章分析
└─ LLM: x-longpost-short-post-optimizer / 入力文章アナリスト   主題・意図・構造要素特定
              ↓
Phase 2: フォーマット選定
└─ LLM: x-longpost-short-post-optimizer / フォーマットセレクター  8パターンから選定
   └─ 参照: short-post-formats.md（型の選び方。冒頭フック・締めの候補は使わない）
              ↓
Phase 3: 候補生成
└─ LLM: x-longpost-short-post-optimizer / 投稿文ジェネレーター    §4 の段の並びで、入力の言葉を使う
   └─ 参照: short-post-voice.md（語り口の正本・§0 が最優先）・natural-voice-principles.md
              ↓
Phase 4: 最適化・出力
└─ LLM: x-longpost-short-post-optimizer / スタイルオプティマイザー  スタイルゲノム適用・AI臭除去
   ├─ 参照: style-genome.md（L1-L8）
   ├─ 参照: anti-ai-writing-guide.md（6パターンチェック）
   ├─ Script: check-no-emoji --file post.txt（rc=0）
   ├─ Script: check-recent-style --text post.txt（rc=0 まで直す。2 は Gotchas の1項目め）
   └─ Script: count-chars（180〜220字。範囲外は rc=1）
         │
         ▼
[出力] 投稿文のコードブロック（文節の切れ目で改行）＋ブロックの外に型の名前と選んだ理由の1行
         │
         ▼
Step 6: Script: log_usage（記録先がある場合のみ）
```

届け方の学び（`reach-learnings.js` の brief・variety・record）は、短文投稿最適化には当てない（[reach-learnings-guide.md](../../references/reach-learnings-guide.md)・[reach-variety-guide.md](../../references/reach-variety-guide.md) の対象外）。

---

## 実行手順

### Step 1.5: 直近3日分の書き方を読む（スクリプト・毎回必須。Step 1-4 の前に回す）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js" --no-collect --out "[作業フォルダ]/profile.json" --report "[作業フォルダ]/recent-style.txt"   # 0=作成できた / 1=対象ファイルが見つからない・想定外のエラー / 2=引数の誤り、または出力先が決まらない
```

- `--no-collect` で台帳（`<出力先>/_style/ledger.json`）を更新せず、`--out` でプロファイルを作業フォルダに書く（`--out` が無いと `os.tmpdir()/xlp-style/` に書く）
- 投稿ファイルに置く回は、置くファイルの日付を `--exclude-date` に渡す（下書き自身を学ばないため）
- 出力先は 引数 `--dir` → `XLP_OUTPUT_DIR` → `${XLP_VAULT_ROOT}/05_Project/X` の順に決まる（`extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js` で同じ）。1 と 2 の扱いは「Gotchas」の1・2項目め
- レポート冒頭の【書き手へ渡す材料】を Step 1-4 の書き手へ渡す。書き手は書く前に「今回守る本人の書き方」を5〜8行、根拠の番号つきで書き出し、short-post-voice.md §7 の3行を必ず入れる（手順の正本は [x-longpost-apply-style-genome.md](../../prompts/x-longpost-apply-style-genome.md) §5.1）

### Step 1-4: 4フェーズ実行（LLM）
- `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/prompts/x-longpost-short-post-optimizer.md` を**独立実行モード**（§4.5）で適用する
- 制約 SP-C01〜SP-C09、成功基準（§4.5.1）、スコープ外（§4.5.2）はすべて同エージェントが正本
- 入力の文を short-post-voice.md §4 の段（今・以前・したこと・実感・次の一歩）に振り分け、当たる文が無い段は置かない。型の冒頭フック・締めの候補と、`expression-variations.md` の締めと問いかけは使わない（同エージェント §5 Phase 2・Phase 3）

### Step 5: 検証（スクリプト）
```bash
# 投稿文は先に [作業フォルダ]/post.txt へ書く（書き方は「実行環境」）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --file "[作業フォルダ]/post.txt"   # 0=絵文字なし / 1=あり / 2=引数・入出力の誤り
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js" --text "[作業フォルダ]/post.txt" --out "[作業フォルダ]/crs.txt"   # 0=FAILなし / 1=FAILあり / 2=回せなかった
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js" --file "[作業フォルダ]/post.txt" --min 180 --max 220 --check-lines --line-min 0 --line-max 30   # 0=範囲内 / 1=範囲外 / 2=引数の誤り / 3=ファイルが読めない
```

- check-recent-style は終了コードと `--out` のファイルで読む。FAIL は、入力の言葉に戻すか、その文を削って直し、回し直す。2 の扱いは「Gotchas」の1項目め
- 字数は空白を除いて180〜220字（short-post-voice.md §1）。超えたら入力の言葉のまま削って回し直す。届かないときは言葉を足さず（§0・§1「足さない」）、届かなかった字数を提示に書き添える
- 1行30字を超える行は `lineCheck` に too_long で出る。警告だけで終了コードには入らず、URLだけの行が出ても違反に数えない。1行平均13〜20字（short-post-voice.md §3）はこのスクリプトでは測らない
- 本人が投稿ファイルに書くよう求めた回だけ、書いた後に `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js" snapshot --file "[書いたファイル]"` を回し、AI の初校を `<出力先>/_style/drafts/` に残す（台帳に本人の手直しを貯めるため。2 は引数の誤り・ファイルが無い、または出力先が決まらない）。そのファイルへの `check-recent-style.js --file` の扱いは「Gotchas」の4項目め

### Step 6: フィードバック（記録先が設定されている場合のみ）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/log_usage.js" --result success --phase "shortpost-optimize"
```

本スキルの `effect` は `conversation-output` であり、既定では投稿本文をファイルへ書き出さない。使用記録だけは `XLP_LOG_FILE` → `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md` の順で解決した先へ追記する。どちらの env も未設定なら記録をスキップして終了コード 0 を返す。

---

## Gotchas

1. **終了コード 2 は不合格ではなく、回せなかった印**: `check-recent-style.js --text` が終了コード 0 を返すまで確定しない。2 は回せなかった印（引数の誤り・.txt が無い・読めない・出力先が決まらない・出力先に読める過去の投稿が無い）で判定の不合格ではないので、推測した場所へ進まず、出力先（`XLP_OUTPUT_DIR`・`XLP_VAULT_ROOT`・`--dir`）か引数を直して回し直す。過去の投稿が1本も無い初回（「プロファイルを作れない: no post files matched」）だけは、accept-as-is / diagnose の提示に 2 だったことを書き添え、語尾と言い回しを人が確かめる。
2. **初回は Step 1.5 が 1 を返す**: `extract-recent-style.js` は、出力先が決まらないと 2（1項目めと同じく出力先を直す）、過去の投稿が1本も無いと 1（no post files matched）を返し、【書き手へ渡す材料】は作られない。初回の扱いは1項目めと同じで、1 だったことも提示に書き添える。
3. **`--text` では V1・V2・V3 が走らない**: 見本の言い回し（`check-recent-style.js` の `SAMPLE_PHRASES`、short-post-voice.md §1・§6）が入力の文章にあるかは人が確かめる。
4. **`--file` の合否は使わない**: 投稿ファイルへの `check-recent-style.js --file` は V3 の WARN も読める（0 にする）が、長文A の無いファイルは G4 で必ず FAIL になる。合否は `--text` の終了コードで決める（`run-x-multipost-create` Step 2 と同じ）。
5. **Bash の stdout は改変されることがある**: フックで書き換わることがあるので、終了コードと `--out`・`--report` のファイルで読む。
6. **中間ファイルに `.md` を使わない**: 作業用の `.txt` は `os.tmpdir()` の下の作業フォルダに置く。
7. **count-chars は引数が欠けると測らない**: `--min`・`--max` が無いと終了コード 2 で何も測らない。`--line-min` の既定は 30 なので、`--line-min 0` を付けないと全行が too_short になる。nextAction の「加筆」には従わない（言葉を足さない）。

---

## 出力形式

```
[最適化された投稿文]
```

ブロックの外に置くものは「Purpose & Output Contract」の「出力物と出し方」のとおり（型の名前と選んだ理由の1行と、accept-as-is / diagnose の提示だけ）。

**【重要】コードブロック内でも必ず改行を入れる。改行は文字数ではなく文脈で決める。1行15〜17字前後を目安に文節の切れ目で改行し（句読点が無くてもよい）、単語・数字と単位・「」の中では改行しない。べた書き（改行なし長文）は禁止。**

改行の正本は [short-post-voice.md](../../references/short-post-voice.md) §3（1行15〜17字前後・文節の切れ目・1塊1〜3行）。手順は [x-longpost-short-post-optimizer.md](../../prompts/x-longpost-short-post-optimizer.md) §6.2「改行ルール（両モード共通）」で、[short-post-formats.md「改行ルール詳細」](../../references/short-post-formats.md) も同じ §3 に従う。型ごとの元の投稿の改行（番号・「→」）は書き写さない。

---

## 参照リソース

| リソース | 読込条件 |
|----------|----------|
| [short-post-voice.md](../../references/short-post-voice.md) | Phase 3・4（必須。語り口の正本。§0 が最優先・§3 改行・§4 段の並び・§7 書く前と書いた後） |
| [natural-voice-principles.md](../../references/natural-voice-principles.md) | Phase 3（必須。言葉は入力から取る原則） |
| [short-post-formats.md](../../references/short-post-formats.md) | Phase 2（必須。8パターン。型は何を言うかの手がかりで、冒頭フック・締めの候補は使わない） |
| [style-genome.md](../../references/style-genome.md) | Phase 4（必須。L1〜L8 と、冒頭の「語尾と言い回しの正本」） |
| [expression-variations.md](../../references/expression-variations.md) | Phase 3（使わない締めと問いかけを見分けるために読む。言葉を足すためには読まない） |
| [anti-ai-writing-guide.md](../../references/anti-ai-writing-guide.md) | Phase 4（必須。AI臭6分類+崩し3技法の正本） |
| [horizontal-vertical-guide.md](../../references/horizontal-vertical-guide.md) | Phase 2（必須。ホリゾンタル入口・ネタ性質判定の正本。入力に無い欲求語は足さない） |
| [title-guidelines.md](../../references/title-guidelines.md) §3.3.2 | 本文の禁止表現の正本 |

正本の所在一覧は `ref-x-longpost-canon` を参照する。

---

## スコープ外

- ユーザーへのヒアリング
- 意図の改変・追加
- 説明文・解説・前置きの出力（ブロックの外の1行と提示は「Purpose & Output Contract」のとおり）
- 届け方の学び（reach-learnings）の適用
- 8投稿の同時作成（→ `run-x-multipost-create`）
- 長文投稿の作成（→ `run-x-longpost-create`）
