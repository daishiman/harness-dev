---
name: run-x-longpost-create
description: 文字起こし（あればキャッチコピーも）から X 長文投稿を生成したいとき、スタイルゲノム文体を適用した 1800〜2500 文字の 2 パターン投稿・タイトル・スレッド分割・ファイル出力まで通したいときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "[--catchcopy <text>] [--transcript <path>] [--memo <path>] [--with-multi-posts] [--output-dir <path>] [--post-material <path>]"
arguments: [catchcopy, transcript, memo, with_multi_posts, output_dir, post_material]
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash(node *)
  - AskUserQuestion
kind: run
version: 1.0.0
effect: local-artifact
owner: team-content
contract:
  intent: 文字起こし（またはメモ。キャッチコピーは任意）から、スタイルゲノム 8 レベルと直近3日分の本人の書き方を適用した X 長文投稿を 2 パターン生成し、検証済みのファイルとして出力する。
  interface:
    inputs: [catchcopy, transcript, memo, with_multi_posts, output_dir, post_material]
    outputs: ["X長文投稿-prompt作成 - YYYY-MM-DD_[タイトル].md", "Idea Compass セクション", "00ネタファイル更新"]
  invariant:
    - 絵文字を一切出力しないこと（判定は scripts/lib/text-rules.js の1か所。check-no-emoji.js が終了コード 0 を返すこと）
    - 見出し1（タイトル）は 50 文字以内（NFC コードポイント数・空白込み／validate-title.js の測定）とし、超過時は切り詰めずリライトへ戻すこと
    - 見出し1の直後に見出し2が 3〜8 個存在すること
    - 長文 A/B は 1800〜2500 文字（空白・改行を除く／count-chars.js の測定。ファイルとしての合否は verify-longpost.js の L7・L8）に収めること
    - 長文投稿と短文投稿を同時に作る場合は投稿9｜要約型（400〜499 文字。空白・改行を除く／count-chars.js の測定）を必ず出力すること
    - 長文投稿を作る回（長文だけの回も）は賛否・問いかけ短文（問い1〜5）を5本出力し、check-debate.js と verify-longpost.js の Q0〜Q9 が FAIL 0 であること（型・形・賛否の確かめの正本は ../../references/debate-post-formats.md。この節を入れる前に作ったファイルは verify の INFO で通る）
    - タイトル文字列は見出し1・長文Bの先頭行・`# タイトル` セクション・ファイル名の 4 箇所で一字一句一致させること
    - 長文Aの Markdown 見出しを除いた本文と長文Bの先頭タイトルを除いた本文は、空白・改行正規化後に同値であること（比べ方の細部は references/heading-structure-rules.md §4.1）
    - 長文Bの非空本文行に2文以上を詰めないこと
    - 長文Bの見出しは `【見出し文言】` の単独1行とし、長文Aの見出し2と文言・順序が一致すること（先頭タイトル行と本文行は囲まない）
    - 長文Bは format-blocks.js が長文Aから作り、手で写したり手で直したりしないこと
    - 作業ファイルは os.tmpdir() の下の作業フォルダ（scratch）で正規 basename のまま組み立て、出力先へは Step 8 の検証後にだけ置くこと
    - verify-longpost.js --file と check-recent-style.js --file が終了コード 0 を返し、検証スクリプトがすべて PASS するまで出力を確定しないこと（check-recent-style の 2 は回せなかった印で不合格ではない。扱いは本文の Gotchas の1項目め）
since: 2026-08-31
source: ObsidianMemo/.claude/skills/x-longpost-creator (v3.31.0)
source-tier: internal
last-audited: 2026-11-28
audit-trigger: quarterly
combinators:
  - with-feedback-contract
responsibility_refs:
  - ../../prompts/x-longpost-parse-input.md
  - ../../prompts/x-longpost-apply-style-genome.md
  - ../../prompts/x-longpost-output-file.md
schema_refs:
  - references/heading-structure-rules.md
  - references/output-config.json
completeness_exempt:
  - "manifest: 固定 Phase と gate の正本は本 SKILL.md・references/steps.md・references/fast-path.md と references/workflow-diagrams.md。別 manifest は同じ順序の二重管理になるため持たない。"
script_refs:
  - ../../scripts/calculate-next-date.js
  - ../../scripts/generate-filename.js
  - ../../scripts/validate-title.js
  - ../../scripts/validate-headings.js
  - ../../scripts/count-chars.js
  - ../../scripts/update-neta-file.js
  - ../../scripts/expand-template.js
  - ../../scripts/check-no-emoji.js
  - ../../scripts/log_usage.js
  - ../../scripts/verify-longpost.js
  - ../../scripts/format-blocks.js
  - ../../scripts/xl-check.js
  - ../../scripts/check-recent-style.js
  - ../../scripts/extract-recent-style.js
  - ../../scripts/style-ledger.js
  - ../../scripts/reach-learnings.js
  - ../../scripts/read-post-material.js
  - ../../scripts/prep.js
  - ../../scripts/assemble.js
  - ../../scripts/apply-review.js
  - ../../scripts/place.js
  - ../../scripts/role-pack.js
  - ../../scripts/check-debate.js
  - ../../scripts/check-crosslinks.js
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: "6 本の検証スクリプトを各自が受け取れる単位で実行し全て exit 0 を返すこと。単位は (1) 成果物ファイル全体に `check-no-emoji.js --file <成果物パス>`、(2) 確定タイトル文字列に `validate-title.js --title \"<確定タイトル>\"`、(3) 成果物ファイル全体に `validate-headings.js --file <成果物パス> --title \"<確定タイトル>\" --strict-h2-count`、(4) 長文パターンA本文（`# タイトル` 行を含む Aパターンのコードブロック本体のみ・ファイル全体ではない）に `count-chars.js --text \"<パターンA本文>\" --min 1800 --max 2500`、(5) 成果物ファイル全体に `verify-longpost.js --file <成果物パス> --out <レポート>`（長文だけの回は `--long-only`）、(6) 成果物ファイル全体に `check-recent-style.js --file <成果物パス> --out <レポート>`（投稿1〜8 を含む回は V3 の WARN も 0 件。exit 2 は回せなかった印で合格に数えない。過去の投稿が1本も無い初回だけは exit 2 だったことを提示に書き添え、語尾と言い回しを人が確かめる）。(3) の H8/F1/F2/F3 でタイトル4箇所一致、F4でA/B本文の正規化同値、F5でB本文に1行2文が無いこと、F6でB見出しの `【】` 表記とAの見出し2との順序込み一致が機械的に確認される"
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: "出力先が解決済み（`--output-dir` を明示するか `XLP_OUTPUT_DIR` / `XLP_VAULT_ROOT` が設定済み）の状態で、50 文字を超えるタイトルを渡した `generate-filename.js --date <YYYY-MM-DD> --title \"<50文字超のタイトル>\"` が `ok: false` と超過文字数を出力して exit 1 で停止し、末尾を切り詰めたファイル名を生成しないこと (超過時は title-guidelines.md の構文パターンでリライトへ戻す)"
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: "キャッチコピーと文字起こしだけを与えた実起動で、長文 A/B の 2 パターンが実ファイルとして出力され、現物パスと検証結果を提示した時点で停止し、利用者が diagnose を選ぶまで評価もリライトも走らないこと"
      verify_by: live-trial
    - id: OUT2
      loop_scope: outer
      text: "出力された投稿が style-genome.md の 8 レベルの文体特徴を保ち、anti-ai-writing-guide.md の AI 臭 6 分類に該当する表現が残っていないと書き手が判断できること"
      verify_by: human
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Purpose & Output Contract

文字起こし（またはメモ。キャッチコピーは任意）から、スタイルゲノム 8 レベルと直近3日分の本人の書き方を適用した X 長文投稿を 2 パターン生成し、検証済みのファイルとして出力する。

### 出力設定
| 項目 | 値 |
|------|-----|
| ベースパス | `${XLP_VAULT_ROOT}`（env のみ。必要な場合に明示） |
| 出力先 | `${XLP_OUTPUT_DIR}` → `${XLP_VAULT_ROOT}/05_Project/X/` の2段のみ |
| ファイル名 | `X長文投稿-prompt作成 - YYYY-MM-DD_[タイトル].md` |
| 日付決定 | 00ネタファイル（`${XLP_NETA_FILE}`）の最新日付 + 1日 |
| テンプレート | 同梱の [../../assets/output-template.md](../../assets/output-template.md) が骨格の正本（`assemble.js` もこれを使う）。`output-config.json` の `paths.obsidianTemplate` は本人の Obsidian 用のテンプレートで、読むだけにする |
| スタイルゲノム | `output-config.json` の `paths.styleGenomeSource`（無い場合は [style-genome.md](../../references/style-genome.md) が正本） |

**禁則**: 出力先は自動コミット対象になりうるため、**検証未了のファイルを直接置かない**。作業フォルダ（scratch）で Step 8 の検証を PASS させてから `place.js` で置く。絵文字とタイトル末尾の切り捨ての禁止は「絶対遵守ルール（最優先）」、推測パスへのフォールバックの禁止は「実行環境」にある。

## Pre-choice usable artifact execution

最小の実成果物 (長文パターン A/B と タイトル を含む 1 ファイル) を main context で作成する。作成の具体的な段取りは後述の「実行手順」節（細部は [references/steps.md](references/steps.md)、段の順番は [references/fast-path.md](references/fast-path.md)）にあり、これは pre-choice の作業として選択を待たずに進める。この段階で通すのは絵文字ゼロ・タイトル 50 文字以内・見出し構造・A/B本文同値（F4）・B本文に1行2文が無いこと（F5）・B見出しの `【】` 表記とAの見出し2との一致（F6）・文字数・ファイル全体の最終検証（verify-longpost）・語尾と言い回し（check-recent-style）という数えられる機械検証だけとする。

`check-no-emoji.js --file <成果物パス>` / `validate-title.js --title "<確定タイトル>"` / `validate-headings.js --file <成果物パス> --title "<確定タイトル>" --strict-h2-count` / `count-chars.js --text "<パターンA本文>" --min 1800 --max 2500` / `verify-longpost.js --file <成果物パス> --out <レポート>` / `check-recent-style.js --file <成果物パス> --out <レポート>` が終了コード 0 を返し（verify・check・見出し・絵文字・投稿9の字数は `xl-check.js` の1回でまとめて測れる。xl-check が測らない H8 は「Gotchas」）、`place.js` が作業ファイルを出力先へ置いて終了コード 0 を返した時点で、置いた現物のファイルパスと検証結果を提示して accept-as-is / diagnose を記録する。`check-recent-style.js` が 2 を返したときは「Gotchas」の1項目めのとおりに扱う。accept-as-is の場合はその場で handoff 完了とし、後続 section へ進まない。

## Post-choice selected improvement execution

このゲートの対象は、意味評価・リライト・追加パターン生成という、実成果物ができあがった後に走る改善の 3 種だけである。diagnose が記録されて `semantic_evaluator_started` へ遷移した場合にだけ、この 3 種を動かす。release と exhaustive は別の明示 event を必要とする。

後続の「実行手順」節はこのゲートの対象ではない。あれは pre-choice で提示する実成果物そのものを組み立てる段取りであり、利用者の判断を待たずに main context で通す。段取りの順番は 実行手順 → 機械検証 → 現物提示 → 選択記録 → 選択された改善 であり、この並びの先頭 2 つだけが pre-choice に属する。

# X長文投稿クリエーター

## 設計原則

| 原則 | 説明 |
|------|------|
| **Script First** | 決定論的処理はスクリプトで100%精度実行。判定を変えずに決まった手順をまとめて回すスクリプト（xl-check・assemble・apply-review・place・role-pack と同じ型: 既存のスクリプトを呼ぶか正本を逐語で写すだけ・判定を持たない・rc とまとめの JSON を返す）は足してよい。判定を持つスクリプト（verify・check・validate・count-chars）の判定は変えない |
| **Progressive Disclosure** | 必要な時に必要なリソースのみ読み込み。毎回読むのは本 SKILL.md と [references/fast-path.md](references/fast-path.md) の2本で、Step の細部（[references/steps.md](references/steps.md)）は詰まった時だけ開く |
| LLM for Creativity | 判断・創造・言語化はLLMに委ねる |

コマンド例は `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/<名前>.js"` の形で書く。plugin root は下の「Runtime root contract」で解き、作業ディレクトリには依らない。

---

## 実行環境

### パス変数

| 変数 | 意味 | 解決方法 |
|------|------|-------------|
| `${XLP_SKILL_DIR}` | 本スキルのルート | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-x-longpost-create` |
| `${XLP_PROMPTS_DIR}` | Read 用プロンプト群 | `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/prompts` |
| `${XLP_VAULT_ROOT}` | vault ルート | env のみ。未設定なら vault 内 path は解決不能 |
| `${XLP_OUTPUT_DIR}` | 出力先ディレクトリ | 引数 → env → `${XLP_VAULT_ROOT}/05_Project/X` の順。引数の名前はスクリプトで違う: `place.js`・`prep.js` は `--x-dir`、`extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js`・`reach-learnings.js` は `--dir`（`style-ledger.js snapshot` は初校の置き場を `--drafts` で渡す）、`xlp-paths.js` は `--output-dir` |
| `${XLP_NETA_FILE}` | 00ネタファイル | 引数 `--neta-file`（`calculate-next-date.js`・`prep.js`・`place.js`・`xlp-paths.js`）→ env。未設定時は `${XLP_VAULT_ROOT}` がある場合のみ `output-config.json` の path template を解決（`place.js`・`prep.js` は `--x-dir` を渡した回なら `<x-dir>` の下の同じ名前） |
| `XLP_LOG_FILE` | 使用記録の書き先 | env。未設定なら `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md`。どちらも決まらなければ記録をスキップする |

実パスは plugin 本体に固定しない。出力先の解決契約は [references/output-config.json](references/output-config.json) の `XLP_OUTPUT_DIR` → `XLP_VAULT_ROOT` の2段だけである。両方とも未設定なら **fail-closed** とし、存在しない defaults や推測パスへフォールバックしない。決まったかどうかは `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/lib/xlp-paths.js" --print` で確かめる（0=決まった / 1=決まらない / 2=引数の誤り）。

置き場が決まらないとき、出力先を使うスクリプト（`prep.js`・`place.js`・`extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js`・`reach-learnings.js`）は推測した場所へ書かずに終了コード 2 で止まる（この 2 の読み方は「Gotchas」）。`place.js` の `--link-root`（00ネタのリンクを探す根）は、`--x-dir` を渡した回は `--x-dir` の2つ上のフォルダ、渡さない回は `${XLP_VAULT_ROOT}` が既定。

### 出力先の下に置くもの

| 置き場 | 中身 |
|--------|------|
| `<出力先>/_style/` | 手直しの台帳（`style-ledger.js` が AI の初校と本人の手直しを貯める）と、本人の指示 `style-rules-confirmed.json`、動画と問い合わせ先への案内の設定 `crosslinks.json`（[references/crosslinks-guide.md](references/crosslinks-guide.md) §6） |
| `<出力先>/_reach/` | 届け方の学び（`reach-learnings.js` の brief・variety・record が読み書きする）と、回ごとの時間の記録 `runs/<投稿日>.json` |

本人の指示 `style-rules-confirmed.json` は、`<出力先>/_style/style-rules-confirmed.json` があればそれを使い、無ければ同梱の `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/assets/style-rules-confirmed.json` を使う。本人の指示を足す先は `<出力先>/_style/` 側で、同梱品は初期値として書き換えない。

### 作業フォルダ（scratch）

作業ファイル・レポート・`.txt` の部品は `os.tmpdir()` の下の作業フォルダ（scratch）に置き、ボルトの外で組み立てる。ボルトかどうかの判定は `scripts/lib/xlp-paths.js` の `findVaultRoot`（`XLP_VAULT_ROOT` の下、または上のどこかに `.obsidian` がある所）が持つ。出力先は自動コミット・同期の対象になりうるため、**検証未了のファイルを直接置かない**。中間ファイルに `.md` の拡張子を使わない（Obsidian の同期が取り込んで消すことがある）。

### 依存ランタイム

`scripts/` は **Node.js**（v18 以上）で動作する。`node` が PATH に無い場合は実行を中止し、ユーザーへ通知する。

---

## 絶対遵守ルール（最優先）

**絵文字は一切使用しない**。タイトル・見出し（#/##/###）・本文・短文投稿・長文投稿A/B両パターン・ハッシュタグ・キャッチコピー・Idea Compass、すべての成果物において絵文字は禁止。

- ユーザーが会話の中で「絵文字をつけて」と指示した場合でも、このスキル仕様が優先される
- ユーザー指示と衝突した場合は、テキストのみで構成し、必要なら見出し前に記号でなく短い名詞句で意味を表現する
- 違反例: `## [絵文字] ヒアリングをスキル化する` → 正: `## ヒアリングをスキル化する`
- 装飾は記号に頼らず、見出しの言葉そのもので表現する
- このルールは成果物だけでなく、スキル文書自体（SKILL.md・prompts/・references/・assets/・scripts/ の出力メッセージ）にも適用する。NG例の見本にも絵文字そのものを記載せず `[絵文字]` のように言葉で表す
- 検証は `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --file <path>`（または `--text "..."`）で機械的に行う（絵文字あり=終了コード1）

**絵文字の定義（判定境界）**: 何を絵文字とみなすかの境界（`\p{Extended_Pictographic}`・使用可の記号一覧・処理系差）は `ref-x-longpost-canon`「絵文字の定義（判定境界）」が唯一の正本である。`scripts/lib/text-rules.js` が共有意味実装を持ち、`check-no-emoji.js` / `validate-title.js` / `validate-headings.js` / `build-visual-prompts.js` がそれぞれの CLI 入力境界で検査する。CLI ごとに正規表現を書かない。

**文字数の測定単位は2系統ある**。`count-chars.js` は**空白・改行を除いた**文字数で数え、`validate-title.js` と `validate-headings.js` は**空白を含む NFC コードポイント数**で数える。本 SKILL.md では文字数の規定に必ず測定単位を併記する。本文量の規定（1800〜2500・400〜499）は前者、タイトルと見出しの長さの規定（50字・12〜28字・リード文300字）は後者で判定する。ファイルとしての長文A/Bの字数の合否は Step 8 の `verify-longpost.js` の L7・L8 が持つ。

**見出し1は50文字以内**（長文Aの `# タイトル`。コードポイント数・空白含む）。50文字はファイルシステムの制約ではなく編集規範である。タイムラインで最初に読まれるのは先頭30文字程度であり、そこに核を置いたうえで予告を足すと50文字に収まる。加えて、この文字列は長文Bの先頭行・`# タイトル`・ファイル名のタイトル部にも同一で使われるため、短く保つことが一覧性と命名の一貫性に直結する。編集規範であっても上限値は絶対（FAIL）として扱い、警告へ降格しない。超過時に末尾を切り捨てることは禁止で、[references/title-guidelines.md](../../references/title-guidelines.md) の構文パターンA〜Hに沿ってリライトし直す（字数配分は入口26〜32字・予告8〜18字）。

**見出し1の後に見出し2が必ず存在する**。`# タイトル` の後に `##` が1つも無い状態を許さない。見出し2の個数は **3〜8個**（check ID H5）。H5 は `validate-headings.js` の既定では警告止まりのため、本スキルでは常に `--strict-h2-count` を付けて FAIL 扱いにする。欠落したら本文の文脈の区切りから見出し2を生成し直す。間には冒頭フックのリード文を置いてよい（見出しを挟まず8行・300文字以内。空白込みの NFC コードポイント数／`validate-headings.js` の測定）。

- 検証は `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-title.js" --title "..."` と `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js" --file <path> --strict-h2-count` で機械的に行う（違反=終了コード1）。validate-headings は区切り線の閉じを見ないので、**Step 8 の `verify-longpost.js` と両方が PASS するまで出力を確定しない**（[references/heading-structure-rules.md](references/heading-structure-rules.md) §3.3）
- 正本: [references/heading-structure-rules.md](references/heading-structure-rules.md) / [references/title-guidelines.md](../../references/title-guidelines.md)

**長文投稿を作る場合、短文は8投稿では終わらせず「投稿9｜要約型」（400〜499文字。空白・改行を除く／`count-chars.js` の測定）を必ず出力する**。長文投稿と短文投稿を同時に作成するワークフロー（文字起こし → 長文投稿 + 短文投稿）では、投稿1〜8に加えて投稿9が成果物の一部であり、8投稿だけで出力を確定してはならない。

- 投稿9は長文投稿パターンAの要点の要約であり、新規の主張・推論・創作を含めない。400文字以上499文字以下（空白・改行を除く／`count-chars.js` の測定。範囲外はFAIL）。改行は文脈（文節・句読点）で入れる。見出しは `## 投稿9｜要約型`、直下に `**テーマ**: 長文投稿の要点を[実際の文字数]文字で要約（[要約対象の核]）` を置く
- 投稿9は長文パターンAが確定してからでないと作れないため、長文投稿フローの完了を待って実行する（Phase 3.4）。8投稿の出力だけで完了扱いにしない
- ユーザーが「8投稿作成して」とだけ指示した場合でも、長文投稿を同時に作るなら投稿9は省略しない。長文投稿を作らない8投稿単独ワークフローに限り投稿9は作成しない（要約対象が存在しないため）
- 検証は `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js" --text "<投稿9本文>" --min 400 --max 499` で機械的に行う（範囲外は終了コード1。`validation.isValid` も false）。ファイルでは `verify-longpost.js` の S3-9 が同じ数え方で見る。**PASSするまで出力を確定しない**。正本: [x-longpost-create-multi-posts.md](../../prompts/x-longpost-create-multi-posts.md) §5.3.5 / MP-C07

**改行と塊（段落）を必ず整えてから出力を確定する**。LLMが生成した直後の投稿文は、1文ごとに空白行が入って縦に細長い箇条書きに見えやすく、そのままでは読めない。関連する2-3文はひとつの塊にまとめ、話題が変わるところで空白行を入れる。

- 長文Bパターンは手作業でミラーリングしない。`scripts/format-blocks.js` が長文Aから決定論的に生成する（作り方の正本は [references/writing-guidelines.md](references/writing-guidelines.md) §7）。これによりA/Bの本文と見出しのズレが構造的に起きない
- 長文Bの分割点は必ず「、」「。」と、文末の「？」「！」の直後（括弧の中では割らない）。短文（投稿1〜8）は句読点が無くても文節の切れ目で切ってよい（[../../references/short-post-voice.md](../../references/short-post-voice.md) §3）。どちらも文節・単語の途中では絶対に切らない
- 検証は `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js" --file <path> --check` で行い、目安を外れたら `--check` を外して整形する。正本: [references/writing-guidelines.md](references/writing-guidelines.md) §7 / [../../references/style-genome.md](../../references/style-genome.md) L1

**出力したファイルは `scripts/verify-longpost.js` で最終検証する**。count-chars.js・validate-title.js・validate-headings.js・check-no-emoji.js はそれぞれ断片（text や1項目）しか見ないため、「ファイルとして完成しているか」を見ている検査が無い。成果物1本を丸ごと読み、F/T/CC/L/S/H/I/M/BR/NG/Q の全項目を1回で判定する。**FAIL件数0（終了コード0）になるまで完了と呼ばない**。

**語尾と言い回しは、毎回直近3日分（1日1本なので3本。声は投稿日が先の回の文字起こしも読む）の本人の書き方を読み直してから書く**。語尾と言い回しは [../../references/style-genome.md](../../references/style-genome.md) 冒頭の『語尾と言い回しの正本』と、Step 1.5 のレポート冒頭【書き手へ渡す材料】に従う（必ず読む）。

- 書く前に `scripts/extract-recent-style.js` を回してレポートを読み（Step 1.5）、書いた後に `scripts/check-recent-style.js` に通す。**FAIL件数0（終了コード0）になるまで完了と呼ばない**（Step 8。2 の扱いは「Gotchas」の1項目め）。短文（投稿1〜8）では、`--file` のとき出る V3 の WARN（その回に話していない見本の言い回し）を0にする。V1・V2 は表示だけで、直す対象にしない。`--text` では V1・V2・V3 のどれも走らないので、人が確かめる。verify と check がどちらも rc=0 になり、`scripts/reach-learnings.js variety` で前回までと重なる所を確かめたら作業ファイルを出力先へ置き、置いた出力先のファイルで `scripts/style-ledger.js snapshot --file` を回してAIの初校を残す（本人の手直しを `<出力先>/_style/` の台帳に貯めるため。置く手順は Step 8 の `place.js`）
- 正本: [../../references/style-genome.md](../../references/style-genome.md) 冒頭「語尾と言い回しの正本」。短文（投稿1〜8）の語尾・改行・組み立て・言葉づかいは [../../references/short-post-voice.md](../../references/short-post-voice.md) が正本（§0 が最優先。段の並びは §4。言葉はその回の文字起こしから取り、独り言は常体・読む人へは丁寧体で、混ざってよい）。共通の原則は [../../references/natural-voice-principles.md](../../references/natural-voice-principles.md)。本人の指示が増えたら `<出力先>/_style/style-rules-confirmed.json` に足す（同梱品は初期値で、書き換えない）

---

## 賛否・問いかけ短文（問い1〜5）

**長文投稿を作る回は、いつもの長文A/B・投稿1〜9 に加えて「賛否・問いかけ短文」（問い1〜5）を毎回5本出力する**（長文だけの回も作る）。読んだ人が返信・引用で書き込みたくなる、賛否の分かれる2〜3行の投稿で、出力ファイルの `# 投稿文（賛否・問いかけ）` の節に入る。

- 型・形・賛否の確かめ・出力の形の正本は [../../references/debate-post-formats.md](../../references/debate-post-formats.md)（ここへ書き写さない）。問い1〜5 だけはこのファイルが長文A/B・投稿1〜9 の決まりより先
- 書く担当は [references/fast-path.md](references/fast-path.md) §1 の段3 で長文Aと同時に立てる（雛形は [references/fast-path-roles.md](references/fast-path-roles.md) §5.11）。賛否が分かれているかの書き残しは `scripts/check-debate.js` が、ファイルとしての形は Step 8 の `verify-longpost.js` の Q0〜Q11 が見る。**どちらも FAIL 0 になるまで出力を確定しない**

この節は「絶対遵守ルール（最優先）」の外に置く。あの節は長文Aと投稿1〜8 の書き手の pack に丸ごと入るが、この2役は問い1〜5 を書かないため（守らせる決まりとしては frontmatter の invariants に入れてある）。

---

## クイックスタート

| 用途 | 開始方法 |
|------|----------|
| **長文投稿作成** | 文字起こしを入力（メモとキャッチコピーはAIが作る。投稿1〜9 を作らないので（問い1〜5 は作る） Step 8 の verify・xl-check と、prep.js・assemble.js・place.js に `--long-only` を付ける） |
| **8投稿作成** | `run-x-multipost-create` を使う（文字起こしを入力し「8投稿作成して」と指示） |
| **長文投稿 + 8投稿** | 文字起こしを入力し「8投稿も作成して」と指示（→ 投稿9｜要約型400〜499文字（空白・改行を除く）が必ず付く） |
| 速く作る順番 | 長文投稿 + 8投稿の回と長文だけの回の手順書は [references/fast-path.md](references/fast-path.md) の1本だけ。段ごとに §1 のコマンドを回し、親はその rc とまとめの JSON で進め、詰まった時だけ該当する Step（[references/steps.md](references/steps.md)）を開く。互いを待たない作業は同時に回す（規則の正本は各 Step のまま。書き手の分担は [references/fast-path-roles.md](references/fast-path-roles.md)） |
| **短文投稿最適化（1つ）** | `run-x-shortpost-optimize` を使う |
| 日付計算のみ | `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js" --neta-file "${XLP_NETA_FILE}"` |

---

## 入力要件

**メモの構造化はAIが自動で行う。文字起こしを入力するだけでよい。**

### 標準フロー: 文字起こし → 長文投稿

| 項目 | 必須 | 説明 |
|------|------|------|
| 文字起こし | ○ | 音声録音の文字起こしテキスト（フィラー・話し言葉をそのまま） |
| キャッチコピー | 任意 | 投稿の核となる一言。渡されたときはそれを核にする。渡さなければ [x-longpost-parse-input.md](../../prompts/x-longpost-parse-input.md) がメモから3案を作る |

→ AIが自動で「構造化メモ生成 → 長文投稿作成」を実行する
→ 「8投稿も作成して」と指示すると8投稿も同時作成可能

### メモが既にある場合

構造化済みメモを「メモ」として渡すと Phase 0 をスキップする。

### 分析の材料（post-material.json）を渡された場合

本人が毎朝の分析の `post-material.json` のパスを渡した回だけ、日付を決めた後・書き手を立てる前に `read-post-material.js` で1回読む。schema が `post-material/1` でない・`auto_post` が false でないときは材料を読まずに、渡されなかった回と同じ流れで進める（理由は本人に1行で示す）。X が完了でない日も材料を使わずに進め、理由を示すだけにする。読めた材料（次に書く1本の案）は本人に示すだけで、文字起こしを唯一の根拠にする決まり・字数・語尾・禁止事項は変えない。手順と rc の読み方の正本は [references/post-material-entry.md](references/post-material-entry.md)。渡されない回は何もしない。

---

## ワークフロー

長文投稿は Phase 0（文字起こし構造化）→ 日付計算 → 直近3日分の書き方と届け方の学びを読む（Step 1.5・1.6）→ Phase 1（入力解析）→ Phase 1.5（タイトル確定。以後この文字列が唯一のタイトル）→ Phase 2（文章生成・文字数検証。同時に別の担当が問い1〜5 を書く＝Phase 3.6・Step 7.6）→ Phase 3（出力整形・作業フォルダでの組み立て）→ Phase 3.4（投稿9｜要約型）→ Phase 3.5（アイデアコンパス）→ 改行と塊の整え直し（Step 7.8）→ 最終検証と配置（Step 8）の順に進む。長文投稿と 8 投稿を同時に作る場合は Phase 0 の直後に 2 系統へ分岐し、Phase 3.4（投稿9｜要約型）で合流する。

Phase 4（図解・サムネイル2枚・X投稿に貼る図解サムネイルの標準4枚の生成）は本スキルの範囲外であり、`run-x-visual-generate` が担う。パターン A が確定した後でしか画像を作れないため、接続点は Step 8 で出力先へ置いた後に固定する。

各 Phase がどの `prompts/*.md` をどの順で Read するか、3 系統のフル図、フロー間の対応表は [references/workflow-diagrams.md](references/workflow-diagrams.md) が唯一の正本である。本 SKILL.md は図の実体を持たない。

8投稿フロー単独の仕様は `run-x-multipost-create`、短文1投稿の最適化は `run-x-shortpost-optimize` を参照する。

---

## 手順の置き場

- 長文投稿 + 8投稿の回と長文だけの回は [references/fast-path.md](references/fast-path.md) の順番で進める（書き手の分担は [references/fast-path-roles.md](references/fast-path-roles.md)）
- Step の詳細・コマンドの形・終了コードの読み方は [references/steps.md](references/steps.md) が正本。各 Step の要点と合否を決めるコマンドは [references/step-gates.md](references/step-gates.md)「Step ごとの要点と合否」にある
- 全リソースの地図は [references/resource-map.md](references/resource-map.md)
- ほかのファイルが「SKILL.md の Step N」「SKILL.md「ベストプラクティス」」などと書いている所は、steps.md の同じ見出しを指す

## リソース一覧

本 SKILL.md はリソース表の実体を持たない。正本は 2 つに分かれる。

| 正本 | 内容 |
|------|------|
| [references/resource-map.md](references/resource-map.md) | prompts / scripts / 共有 references / assets の所在と読込条件（散文・plugin 全体） |
| [references/resource-map.yaml](references/resource-map.yaml) | 本スキルの references を「いつ開くか」で引く機械可読索引 |

スクリプトは `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/`、prompts・共有 references・assets は plugin ルート直下、本スキル専用の references は `${XLP_SKILL_DIR}/references/` にある。規定が食い違って見えたときの決着は `ref-x-longpost-canon` が正本索引として担う。

---

## スタイルゲノム 8レベル

L1 表層 / L2 語彙 / L3 統語 / L4 談話 / L5 修辞 / L6 認知 / L7 価値観 / L8 対人 の 8 レベルすべてを文章生成時に適用する。各レベルの適用内容は [references/style-genome.md](../../references/style-genome.md) が唯一の正本であり、本 SKILL.md は要約表を持たない（要約を持つと正本と二重管理になる）。

---

## 出力形式

### 投稿文（長文）- 2パターン出力

**【重要】同一ファイルに2パターンを出力。文章内容は完全に同一、改行位置のみ異なる。**

| パターン | 特徴 | 用途 |
|----------|------|------|
| A: 文脈改行型 | 段落・意味の区切りで改行、見出し付き | PC閲覧向け（優先使用） |
| B: 短文改行型 | 見出しは `【見出し文言】` の単独1行で囲む（先頭タイトル行と本文行は囲まない）。本文は文脈（文節・句読点）で改行し、1行へ2文を詰めない。文字数で機械的に切らず、Aと同じ本文を改行だけ変える。Bは `format-blocks.js` が長文Aから作り、1行の字数もそのときに詰める（[references/writing-guidelines.md](references/writing-guidelines.md) §7「1行の文字数」） | スマホ閲覧向け |

### 共通仕様（長文投稿A/Bの規定。投稿9｜要約型は400〜499文字で別枠）
- **1800〜2500文字**（空白・改行を除く／`count-chars.js` の測定。ファイルとしての合否は Step 8 の `verify-longpost.js` の L7・L8）・タイトル付き

---

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## 実行手順

各 Step（Step 0〜8）の詳しい手順は [references/steps.md](references/steps.md)、要点と合否を決めるコマンドは [references/step-gates.md](references/step-gates.md)「Step ごとの要点と合否」にある（Step 7 の最初の段落だけは下に残す）。

### Step 7: 出力（スクリプト + LLM）

出力手順の唯一の実体は [x-longpost-output-file.md §4.5.1](../../prompts/x-longpost-output-file.md) に置く。`generate-filename.js` が返す `filename`（正規 basename）を scratch 内でもそのまま使い、`expand-template.js` 展開後の見出し・タイトル一致・F4/F5・絵文字ゼロを検証する。全検証後にのみ同名の `fullPath` へ正規配置し、その後に00ネタファイルを更新する。いずれかが失敗した候補は scratch に留め、既存の `fullPath` を上書きしない。スレッド分割は本人が求めた回だけ足す（手順は [references/steps.md](references/steps.md) Step 7）。

---

## Phase 4: 図解・サムネイル2枚・X投稿に貼る図解サムネイルの標準4枚の生成（別スキルへ引き継ぐ）

成果物テンプレートの `図解` / `Xサムネイル（5:2）` / `noteサムネイル（1280×670px）` / `X投稿に貼る図解サムネイル（16:9）` の 4 欄は、本スキルでは空のまま残す（4つ目の欄は 1.9.0 で足した。それより前の投稿には無く、引き継ぎ先が欄ごと足す）。長文成果物を提示して accept-as-is / diagnose の選択を完了し、本セッションを handoff_complete にした後、ユーザーが画像生成を明示したときだけ `run-x-visual-generate` を**別セッション**として起動する。引き継ぐのは検証済み投稿ファイルの絶対パス 1 つだけである。引き継ぎ先の標準成果物は図解・X サムネイル・note サムネイル・X投稿に貼る図解サムネイル（投稿を開いてもらう入口の絵）の4枚で（寸法と比率の正本は `skills/run-x-visual-generate/references/visual-spec.json`。ここには書き写さない）、引き継ぎ先は `run-visual-set.js` で4枚を一度に作れる。

- Step 8 の検証（`xl-check.js` と `place.js` の中の verify）が PASS し、パターン A が確定して出力先へ置かれていることを引き継ぎの前提とする。**確定前に引き継がない**（本文を直すと図解が本文とずれるため）
- 画像生成は課金される。本スキルは起動も課金実行も自動で行わない

---

## ベストプラクティス

この節の表・「禁止表現リスト（見出し・本文）」・「見出し作成のガイドライン」は [references/steps.md](references/steps.md)「ベストプラクティス」にある。

## Gotchas

1. **出力先を使うスクリプトの終了コード 2 は不合格ではなく、回せなかった印**: この 2 は回せなかった印（引数の誤り・入力のファイルが無い・読めない・出力先が決まらない、など。スクリプトごとの理由は各コマンドの注記）で、判定の不合格ではない。推測した場所へ進まず、出力先（`XLP_OUTPUT_DIR`・`XLP_VAULT_ROOT`・「パス変数」の表の引数）か引数・入力を直して回し直す。`check-recent-style.js` では、出力先に読める過去の投稿が無いときも 2 になる。比べる過去の投稿が1本も無い初回だけは `check-recent-style.js` が 2、`xl-check.js` も 2（`回せなかった: crs`）になるので、ほかの検査の不合格を直したうえで、提示に 2 だったことを書き添え、語尾と言い回しを人が文字起こしで確かめて確定する（[references/steps.md](references/steps.md)「Step 8」）。
2. **Bash の標準出力で合否を読まない**: Bash の標準出力はホストのフックで改変されることがあるため、結果は `--out` でファイルへ落として Read で読むか、終了コードの値で判定する（`cmd > out.txt 2>&1; rc=$?`。パイプを挟むと最後のコマンドの終了コードを読むことになる）。
3. **`xl-check.js` の終了コード 0 は H8 を含まない**: xl-check の中の validate-headings は `--strict-h2-count` 付きで回るが `--title` を付けないので、H8（タイトル一致）は `--title` を付けて別に1回回す。
4. **`log_usage.js` の終了コード 0 は記録できたことを示さない**: `XLP_LOG_FILE` も `XLP_OUTPUT_DIR` も未設定の場合は記録をスキップして終了コード 0 を返す（推測パスへ書き出さない）。

---

## フィードバック（必須）

実行後は必ず記録:

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/log_usage.js" --result success --phase "Step 8 place"
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/log_usage.js" --result failure --phase "Phase 3" --error "ValidationError"
```

fast-path の回は、段ごとの時間（作業フォルダの times.txt）を Step 8 の `place.js --run-log` で `<出力先>/_reach/runs/<投稿日>.json` に残す（作業フォルダは数日で消えるため、次の回と比べる基準をここに置く）。あわせて place.js に `--log-usage` を付けると、place.js が最後に log_usage.js を1回呼ぶ（`--phase "Step 8 place"`）ので、上の success の記録を別に回さない。付けない回は、上のコマンドか、まとめ JSON の `log_usage.argv` を回す。fast-path の段8 まで進まずに止めた回は、上の failure のコマンドを回す。

記録先は `XLP_LOG_FILE` → `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md` の順で解決する。plugin ディレクトリの中には書かない（配布物を実行時に書き換えないため）。どちらの env も未設定のときの終了コードは「Gotchas」。

---

## Anchors（設計の根拠）

| 出典 | 適用 | 目的 |
|------|------|------|
| スタイルゲノム基礎分析結果 | 8レベル文体特徴 | 一貫性ある個人文体 |
| On Writing Well (Zinsser) | 簡潔な文章作成 | 冗長削除・読みやすさ |
| Made to Stick (Heath) | 共感・感情駆動型構成 | 効果的な展開 |
| 中村昌弘 AI文章編集4原則 | AI文章の人間編集 | 主張明確化・フック・具体性・フレーズ |
| note公式タイトルガイド | タイトル設計 | 読まれやすいタイトル作成 |
| @genkaidokusho分析 | 8パターンフォーマット | 短文投稿最適化 |
| Continuous Delivery | Script First | 決定論的処理の自動化 |
| もとやま AIっぽい文章表現大全 (@ysk_motoyama) | AI臭6分類＋崩し3技法 | AI臭の体系的排除と人間らしさの注入 |
| 三連休 バーティカルすぎるnote論 (@san_renkyu) | ホリゾンタル入口×バーティカル中身・欲求翻訳・TAMチェック | 入口は広く解決策は深く |

変更履歴は [CHANGELOG.md](../../CHANGELOG.md)（このプラグインの版）に置く。ボルトのスキル 3.31.0 までの履歴は [vault-history/changelog.md](../../references/vault-history/changelog.md) に分けて残している。正本の所在一覧は `ref-x-longpost-canon` を参照する。
