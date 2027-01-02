# 手順の詳細

SKILL.md から移した節（ワークフロー・リソース一覧・スタイルゲノム 8レベル・出力形式・実行手順 Step 0〜8・ベストプラクティス）。見出しは移す前と同じ。リンクの行き先はこのファイルの置き場所から解ける形に直してある。リンクの表示名と、リンクにしていない文中のパス（`references/…`・`prompts/…`・`assets/…`）は書き方を変えていない。plugin ルートとスキルのフォルダのどちらにあるかは [resource-map.md](resource-map.md) の表で引く。
ほかのファイルが「SKILL.md の Step N」「SKILL.md「ベストプラクティス」」などと書いている所は、このファイルの同じ見出しを指す。

## ワークフロー

### 【NEW】文字起こし → 8投稿ワークフロー

```
[入力] 文字起こしテキスト（話し言葉・フィラー含む）
         │
         ▼
Phase 0: 文字起こし構造化
└─ LLM: structure-transcript   フィラー除去 + 書き言葉変換 + 論理的に整理
         │
         ▼
[中間出力] 構造化メモ（見出し付き、整理された日本語文章）
         │
         ▼
Phase 1: 8投稿作成
└─ LLM: create-multi-posts（入力は構造化メモと文字起こし原文の両方。Step 1.5 の材料と Step 1.6 の brief も渡す）
   ├─ コンテンツ分析: 構造化メモで8つの独立テーマを特定
   ├─ 段ごとに、文字起こし原文のどこで話したかを控える（話していない段は置かない）
   ├─ 各テーマに合う短文投稿フォーマット選定（8パターンから。型は何を言うかの手がかり）
   ├─ 投稿1〜8は short-post-voice.md（§0 が最優先・段の並びは §4）で、控えた言葉を使って書く
   ├─ AI臭チェック（6パターン）
   ├─ 各約200文字、合計8投稿を出力
   └─ Script: check-recent-style（ファイルは --file、会話で返すだけなら .txt に写して --text）→ rc=0 でファイルがあれば reach-learnings variety（重なりを直したら check を回し直す）→ 置いて style-ledger snapshot → reach-learnings record（--file なら V3 の WARN は0にする。V1・V2 は表示だけ）
         │
         ▼
[出力] 8つの短文投稿（各200文字・異なるテーマ）
```

**制約事項（8投稿ワークフロー）**:
- 推論・補足・創作は行わない（文字起こしに存在する内容のみ）
- 8投稿はそれぞれ異なる内容・テーマ
- 各投稿は約200文字（180〜220文字）

---

### 長文投稿ワークフロー

**文字起こしがある場合（メモ自動生成 → 長文投稿）**: Phase 0（文字起こし構造化）→ Script: calculate-next-date → Step 1.5 直近3日分の書き方を読む（extract-recent-style）→ Step 1.6 届け方の学びを読む（reach-learnings brief）→ Phase 1 入力解析 → Phase 1.5 タイトル作成 → Phase 2 文章生成（長文Aだけ。賛否・問いかけ短文の問い1〜5 は同じ時に別の担当が作る。Step 7.6）→ Phase 3 出力整形（ハッシュタグ10個を作る → expand-template → format-blocks で長文Bを作る → validate-headings。ここから Step 8 までは作業フォルダのファイルで行い、出力先には写さない。fast-path の回は Step 7〜7.8 の組み立てと xl-check を assemble.js 1本で回す）→ Phase 3.5 アイデアコンパス → Step 7.8 改行と塊の整え直し → Step 8 最終検証（verify-longpost・check-recent-style。どちらも rc=0（xl-check 1本で回してよい）→ reach-learnings variety で重なりを確かめ、直したら回し直す → place.js で出力先へ置く: 写した先で verify → style-ledger snapshot → reach-learnings record → 00ネタ更新 → 14日より古い投稿を 旧/ へ）。

**メモが既にある場合（従来通り）**: 上記フローの Phase 0（文字起こし構造化）をスキップする。手動で用意した構造化済みメモを「メモ」として parse-input へ渡し、Script: calculate-next-date 以降は上記と完全に同一のフローを実行する。

**文字起こし → 長文投稿 + 8投稿（同時）**:
```
[入力] 文字起こしテキスト + 「8投稿も作成して」指示（キャッチコピーは任意）
         │
         ▼
Phase 0: 文字起こし構造化（自動）
└─ LLM: structure-transcript   フィラー除去 + 書き言葉変換 + 構造化メモ生成 → Step 1.5・Step 1.6（両フロー共通）
         │
         ├──────────────────────────────────────────────────┐
         ▼                                                    ▼
長文投稿フロー（上記フローへ）                        8投稿フロー
Phase 1〜3: parse-input → create-title          Phase 1: create-multi-posts
→ apply-style-genome → optimize-length          → 投稿1〜8出力（各200文字）
→ output-file                                   ※長文投稿と同じ構造化メモ＋文字起こし原文を使用
         │                                                    │
         └──────────────────────┬───────────────────────────┘
                                  ▼
Phase 3.4: 投稿9｜要約型（必須・MP-C07）
└─ LLM: create-multi-posts §5.3.5  長文パターンAを400〜499文字で要約
                                  ▼
Phase 3.5: アイデアコンパス
└─ LLM: generate-idea-compass  00ネタからN/S/W/E×3ノート（計12）選定
                                  ▼
          [出力] 長文投稿ファイル + Idea Compass + 投稿1〜8 + 投稿9（要約型）+ 問い1〜5（賛否・問いかけ。Step 7.6）
```

---

### 短文投稿最適化ワークフロー（short-post-optimizer / 4フェーズ）

```
[入力] 投稿化したい文章（冗長・未整理でも可）
         │
         ▼
Phase 1: 入力文章分析
└─ LLM: short-post-optimizer / 入力文章アナリスト   主題・意図・構造要素特定
              ↓
Phase 2: フォーマット選定
└─ LLM: short-post-optimizer / フォーマットセレクター  8パターンから最適選定
   └─ 参照: references/short-post-formats.md（型の選び方。冒頭フック・締めの候補は投稿1〜8では使わない）
              ↓
Phase 3: 候補生成
└─ LLM: short-post-optimizer / 投稿文ジェネレーター    §4 の段の並びで、入力の言葉を使う
   └─ 参照: short-post-voice.md（語り口の正本・§0 が最優先）・natural-voice-principles.md
              ↓
Phase 4: 最適化・出力
└─ LLM: short-post-optimizer / スタイルオプティマイザー  スタイルゲノム適用・AI臭除去
   ├─ 参照: references/style-genome.md（L1-L8）
   ├─ 参照: references/anti-ai-writing-guide.md（6パターンチェック）
   └─ Script: check-recent-style --text（rc=0 まで直す。ファイルに書いたときは --file → rc=0 で style-ledger snapshot。--file なら V3 の WARN は0、--text では V1・V2・V3 のどれも走らないので人が確かめる）
         │
         ▼
[出力] 最適化された投稿文（コードブロック、文脈＝文節・句読点で改行）
```

---

## リソース一覧

[references/resource-map.md](resource-map.md) — 全リソースの詳細マップ

### scripts/（決定論的処理）

| スクリプト | 用途 | 実行例 |
|-----------|------|--------|
| `calculate-next-date.js` | 次の投稿日計算 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js --neta-file <path>` |
| `generate-filename.js` | ファイル名生成（50文字超はfail-closed） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-filename.js --date 2026-02-05 --title "タイトル"` |
| `validate-title.js` | タイトル50文字ルール検証 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-title.js --title "タイトル"` |
| `validate-headings.js` | 見出し構造の絶対ルール検証 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --file <path>` |
| `count-chars.js` | 文字数検証（長文A/Bは1800〜2500 / 投稿9｜要約型は400〜499） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js --text "..." --min 1800 --max 2500` / `--min 400 --max 499` |
| `update-neta-file.js` | 00ネタ更新 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/update-neta-file.js --neta-file <path> --filename <name>` |
| `expand-template.js` | テンプレート展開（1回目 `--json` で missingVars が空か確かめ、2回目 `--output` で書く） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/expand-template.js --template <path> --vars-file <変数.json> --json` / `--output <path>` |
| `check-no-emoji.js` | 絵文字ゼロ検証 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js --file <path>` |
| `format-blocks.js` | 改行と塊の整形（短文の1行2文を分割 / 長文BをAから生成） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file <path>` / 測定のみは `--check` |
| `verify-longpost.js` | 完成ファイル1本の最終検証（終了コードの読み方は Step 8 のコマンドの注記） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js --file <path> --out <レポート>` |
| `check-debate.js` | 賛否・問いかけ短文（問い1〜5）の賛否の確かめ（debate-why.txt）を見る。`--body` を付けると、組み立ての前の debate.txt の形も verify-longpost.js の Q1〜Q10 と同じ判定で見る（Step 7.6）。0=合格 / 1=不合格 / 2=回せなかった | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js --why <debate-why.txt> --debate <debate.txt> [--body] --out <結果.txt>` |
| `xl-check.js` | Step 8 の verify・check と、見出し・絵文字・variety・塊の測定・投稿9の字数を同時に回してまとめる（中では各スクリプトを呼ぶだけで判定は変えない。終了コードは Step 8 の注記。見直し役の依頼文に貼る1行の値はまとめの `values_line`、書式は xl-check.js の冒頭） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/xl-check.js --file <path> --out <まとめ.json> [--long-only] [--crosslinks <文字起こし か crosslinks.json>]` |
| `check-crosslinks.js` | 動画と問い合わせ先への案内の URL を決める（links）・決めた場所にあるかを見る（xl-check の `--crosslinks` から呼ばれる）。決まりは [crosslinks-guide.md](crosslinks-guide.md) | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-crosslinks.js links --transcript <文字起こし> --date <作成日>` |
| `prep.js` | fast-path の回の段1・段2（作成日 → transcript.txt・times.txt → extract-recent-style と reach-learnings brief を同時に → materials.txt・brief-vars.json → role-pack brief の memo・style・long-a・themes・debate を同時に）。既存のスクリプトを呼ぶか出力を見出しで逐語に切り出すだけで、判定は持たない。値は prep.json で読む（段8に付けるものは `learnings.place_flag`）。0=できた（brief の rc 1 も 0）/ 2=止めた（`stopped_at` と `reason`）。引数は prep.js の冒頭と resource-map.md | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/prep.js --transcript <文字起こし> --work <作業フォルダ> [--long-only]`（文字起こしが無い回は `--no-transcript`。回し直しは `--overwrite`） |
| `read-post-material.js` | 本人が渡した post-material.json（毎朝の分析の材料）を読む側の決まりで確かめ、X の材料を返す（Step 1 の後・書き手を立てる前に1回。渡されない回は回さない）。材料は本人に示すだけで、材料の良し悪しは決めない。値は `--out` の .json で読む（`bad-args` と rc 3 は stderr にだけ出て `--out` は書かれないので、`2>` で控えに落とす。控えの置き先のフォルダは先に作る）。回し方・終了コード・結果の使い方は [post-material-entry.md](post-material-entry.md) | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/read-post-material.js --file <post-material.json> --date <作成日> --out <結果.json> 2> <控え.txt>` |
| `assemble.js`・`apply-review.js`・`place.js`・`role-pack.js` | fast-path の回の段2（構造化メモの控えを文字起こしに照らす）・段5+6（組み立て → xl-check）・段7（見直す本文の切り出し → 指摘の一覧 → 指摘を当てる → xl-check）・段8（置く → 旧/ へ移す → 時間の記録）・依頼文と読む節の切り出し。既存のスクリプトを呼ぶか正本を逐語で写すだけで、判定は持たない。引数と終了コードは各スクリプトの冒頭と resource-map.md | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js --work <作業フォルダ> --date <作成日>` / `apply-review.js quotes --work <作業フォルダ> --out <quotes.json>` / `apply-review.js target --file <path> --out <rv-target.txt>` / `apply-review.js list --fixes <merged.txt> --file <path> --transcript <transcript.txt> --out <list.json>` / `place.js --work-file <path> --learn-dir <作業フォルダ>`（fast-path 以外の回は `--applied <ID,…> --skipped "<ID>:<理由>"`） |
| `extract-recent-style.js` | 直近3日分の文字起こし・投稿と手直しの台帳から【書き手へ渡す材料】を作る（先に台帳の collect が自動で走る。プロファイルは os.tmpdir() 側に書き、assets には書かない） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js --exclude-date <作成日> --report <レポート.txt>` |
| `check-recent-style.js` | 下書きの語尾と言い回しを本人の指示・声・台帳に照らす | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js --file <path> --out <レポート>` / `--text <txt>` / `--before <写し.md>` |
| `style-ledger.js` | AIの初校の保存と本人の手直しの台帳（snapshot / collect / import / candidates） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js snapshot --file <path>` / `collect --file <path>` / `candidates --out <txt>` |
| `reach-learnings.js` | 届け方の学び（書き出し・段の並び・終わり方）の測定・正本の更新・書き手への brief・下書きが前回までと重なる所の点検・当てた記録（measure / promote / brief / variety / record / selftest） | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js brief --out <txt>` / `variety --file <path> --out <txt>` / `record --file <path> --applied <ID,…> --skipped "<ID>:<理由>"` |
| `log_usage.js` | 使用記録 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/log_usage.js --result success --phase "Step 8 place"` |

手直しの台帳の置き場は `<出力先>/_style/`（`drafts/<投稿日>.json` = AIの初校、`ledger.json` = 本人の手直しの対）。どちらも .md にしない。extract・check・style-ledger の引数・check の記号・終了コードと、台帳の流れ（ignore・candidates・L に使わない向き）は [references/resource-map.md](resource-map.md)「語尾と言い回しのスクリプト」「手直しの台帳の流れ」に書く（check-recent-style.js の終了コード 2 の分け方だけは、下の Step 8 のコマンドの注記が正本）。届け方の学びの置き場は `<出力先>/_reach/`（`learnings.json` = 学びの正本、`applied/<投稿日>.json` = 当てた記録、`runs/<投稿日>.json` = place.js `--run-log` が残す段ごとの時間と見直し役ごとの採った指摘の数、途中の段で止まった回は `runs/<投稿日>.stopped.json`。runs/ はほかのスクリプトが読まない）。これも .md にしない。

### prompts/（LLM処理）

| エージェント | 責務 | Phase | ワークフロー |
|-------------|------|-------|-------------|
| [structure-transcript.md](../../../prompts/x-longpost-structure-transcript.md) | 文字起こし → 構造化メモ | 0 | **文字起こし→8投稿 / 文字起こし→長文投稿**（共通前処理） |
| [create-multi-posts.md](../../../prompts/x-longpost-create-multi-posts.md) | 短文投稿作成（投稿1〜8は各200文字 / §5.3.5 の投稿9｜要約型は400〜499文字・長文同時作成時のみ） | 1 / 3.4 | **文字起こし→8投稿 / 文字起こし→長文投稿+8投稿** |
| [parse-input.md](../../../prompts/x-longpost-parse-input.md) | 構成要素抽出・キャッチコピー3案 | 1 | 長文投稿 |
| [resolve-contradictions.md](../../../prompts/x-longpost-resolve-contradictions.md) | 矛盾解決 | 1 | 長文投稿 |
| [create-title.md](../../../prompts/x-longpost-create-title.md) | タイトル作成（唯一のタイトルを確定） | 1.5 | 長文投稿 |
| [apply-style-genome.md](../../../prompts/x-longpost-apply-style-genome.md) | スタイル適用（見出しは出力しない） | 2 | 長文投稿 |
| [optimize-length.md](../../../prompts/x-longpost-optimize-length.md) | 文章最適化・2パターン・見出し2作成（タイトルは作らない） | 2 | 長文投稿 |
| [output-file.md](../../../prompts/x-longpost-output-file.md) | ファイル出力・ハッシュタグ10個 | 3 | 長文投稿 |
| [generate-idea-compass.md](../../../prompts/x-longpost-generate-idea-compass.md) | アイデアコンパス生成 | 3.5 | 長文投稿（出力後処理） |
| [short-post-optimizer.md](../../../prompts/x-longpost-short-post-optimizer.md) | 短文投稿最適化（入力文章→1投稿、4フェーズ構成） | 1-4 | **短文投稿最適化** |

### references/（知識ベース）

| リソース | 読込条件 |
|----------|----------|
| [fast-path.md](fast-path.md) | 長文投稿 + 8投稿の回・長文だけの回を始めるとき（この回の唯一の手順書。段ごとのコマンド・同時に回す所・見直しの観点 (a)〜(h) と終わる条件・時間の記録。規則は書かない） |
| [style-genome.md](../../../references/style-genome.md) | 文章生成時（必須） |
| [writing-guidelines.md](writing-guidelines.md) | 文章整形時（必須） |
| [horizontal-vertical-guide.md](../../../references/horizontal-vertical-guide.md) | タイトル・冒頭・フック・本文構成の作成時（必須。欲求翻訳・TAMチェック・ネタ性質判定・2層設計の正本） |
| [title-guidelines.md](../../../references/title-guidelines.md) | タイトル生成時（文言設計の正本。構文パターンA〜H・共感/結末ワード・心理トリガー・禁止表現・字数配分） |
| [heading-structure-rules.md](heading-structure-rules.md) | 見出し構造の絶対ルールの正本（R1/R2・4箇所一致・check ID・終了コード・リライト6手順）。必須。長文A生成時・ファイル出力時 |
| [short-post-formats.md](../../../references/short-post-formats.md) | 短文投稿生成時（型の選び方。冒頭フックと締めの候補は投稿1〜8では使わない） |
| [debate-post-formats.md](../../../references/debate-post-formats.md) | 賛否・問いかけ短文（問い1〜5）を作るとき・必須（型・形・賛否の確かめ・出力の形の正本。問い1〜5 だけはこのファイルが先。長文A/B・投稿1〜9 は対象外） |
| [short-post-voice.md](../../../references/short-post-voice.md) | 短文投稿（投稿1〜8）生成時・必須（語尾・改行・組み立て・言葉づかいの正本で、§0 が最優先。長文A/Bと投稿9は対象外） |
| [natural-voice-principles.md](../../../references/natural-voice-principles.md) | 短文投稿（投稿1〜8）生成時・必須（自然な文体の共通の原則。言葉はその回の文字起こしから取る） |
| [expression-variations.md](../../../references/expression-variations.md) | 短文投稿生成時（候補を当てるのは長文A/Bと投稿9。投稿1〜8では言葉を足さない） |
| [heading-title-guide.md](heading-title-guide.md) | セクション見出し作成時 |
| [crosslinks-guide.md](crosslinks-guide.md) | 動画と問い合わせ先への案内の設定（`<出力先>/_style/crosslinks.json`）がある回の、長文A・投稿9の生成時と検査のとき |
| [anti-ai-writing-guide.md](../../../references/anti-ai-writing-guide.md) | AI臭チェック時（もとやま6分類+崩し3技法） |
| [reach-learnings-guide.md](../../../references/reach-learnings-guide.md) | Step 1.6 と Step 8 の record のとき（仕組みの全体・brief の読み方・3か所への当て方・当てない場合・状態の移り方・限界）。Step 8 の variety の WARN の読み方と直し方は [reach-variety-guide.md](../../../references/reach-variety-guide.md) |

### assets/（テンプレート）

| リソース | 読込条件 |
|----------|----------|
| [output-template.md](../../../assets/output-template.md) | ファイル出力時（実運用標準形の雛形） |
| `style-rules-confirmed.json` | 本人の指示（語尾・言い回し）。check の C（FAIL）の判定元。`<出力先>/_style/style-rules-confirmed.json` があればそれを使い、無ければ同梱の `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/assets/style-rules-confirmed.json` を使う。本人が認めた指示は `<出力先>/_style/` 側に足す（同梱品は初期値で、ここには足さない） |
| `role-reading.json` | 役ごとに読むファイルと節の正本（fast-path §6 はここを指すだけ。一覧は `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js list`）。role-pack.js が読む。ここに挙がった見出しを変えるときは一緒に直す（見出しが無いと role-pack が rc=2） |
| `crosslinks.json` | 動画と問い合わせ先への案内の設定。`<出力先>/_style/crosslinks.json` があればそれだけを使い、無ければ同梱の `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/assets/crosslinks.json`（「使わない」の初期値）を使う。prep.js と check-crosslinks.js が読む。本人の値は `<出力先>/_style/` 側に書き、同梱品には書かない（[crosslinks-guide.md](crosslinks-guide.md) §6） |

---

## スタイルゲノム 8レベル

| Level | 要素 | 適用内容 |
|-------|------|----------|
| L1 表層 | 字種・文長 | ひらがな58%、頻繁な改行。改行は文脈（文節・句読点）で行い、1行の字数は [references/writing-guidelines.md](writing-guidelines.md) §7「1行の文字数」の目安に近い自然な区切りで切る（文字数ぴったりで切らない・文節の途中では改行しない）。短文（投稿1〜8）は1行15〜17字前後で、句読点が無くても文節の切れ目で切る（short-post-voice.md §3） |
| L2 語彙 | 頻出語・副詞・語尾 | 一人称「僕」、カジュアル副詞（めっちゃ等）。語尾は直近の本人の書き方（〜ないです・〜かなと思っています。正本は style-genome.md 冒頭）。短文（投稿1〜8）は独り言を常体・読む人への言葉を丁寧体にし、混ざってよい。言葉はその回に話したものだけ（short-post-voice.md §0・§2） |
| L3 統語 | 文型 | 単文60%、能動態95%、短文基調 |
| L4 談話 | 展開 | 問題提起→共感→分析→解決策の4段階（長文向け。投稿1〜8の段の並びは short-post-voice.md §4） |
| L5 修辞 | リズム | 短文→中文→長文→短文の反復 |
| L6 認知 | 思考 | 具体→抽象→具体のボトムアップ |
| L7 価値観 | 信念 | 実用主義、透明性、継続改善 |
| L8 対人 | 関係 | 共感表現、自己開示、対話的 |

---

## 出力形式

### 投稿文（長文）- 2パターン出力

**【重要】同一ファイルに2パターンを出力。文章内容は完全に同一、改行位置のみ異なる。**

| パターン | 特徴 | 用途 |
|----------|------|------|
| A: 文脈改行型 | 段落・意味の区切りで改行、見出し付き | PC閲覧向け（優先使用） |
| B: 短文改行型 | 文脈（文節・句読点）で改行（文字数で機械的に切らない・文節の途中では改行しない）。1行の字数は format-blocks が長文Aから作るときに詰める（[references/writing-guidelines.md](writing-guidelines.md) §7「1行の文字数」）。見出しは `【】` で囲む（R3。正本は [references/heading-structure-rules.md](heading-structure-rules.md) §1） | スマホ閲覧向け |

### 共通仕様（長文投稿A/Bの規定。投稿9｜要約型は400〜499文字で別枠）
- 1800〜2500文字（合否は Step 8 の `verify-longpost.js` の L7・L8）・タイトル付き
---

## 実行手順

### 【文字起こし入力時のみ】Step 0: 文字起こし構造化（LLM）
- prompts/x-longpost-structure-transcript.md → 文字起こしをフィラー除去・書き言葉変換・構造化メモへ変換
- 出力した構造化メモを、以降の Step 2 で「メモ」として使用する
- 8投稿のみ作成する場合は本スキルではなく `run-x-multipost-create` を使う（手順と検査・置く前の variety・snapshot・record は skills/run-x-multipost-create/SKILL.md にある）

### Step 1: 日付計算（スクリプト）
```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js \
  --neta-file "${XLP_NETA_FILE}"
```
- 本人が毎朝の分析の post-material.json のパスを渡した回だけ、日付を決めたここで `read-post-material.js` を1回回す（手順と rc の読み方は [post-material-entry.md](post-material-entry.md)。渡されない回は飛ばす）

### Step 1.5: 直近3日分の書き方を読む（スクリプト・毎回必須）
```bash
# 直近3日分（1日1本なので3本。声は投稿日が先の回の文字起こしも読む）の声・投稿と手直しの台帳を読む。台帳の collect が先に自動で走る。--exclude-date には今回作る投稿の日付を渡す（下書き自身を学ばないため）
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js --exclude-date "[Step 1 の作成日]" --report "[一時レポート.txt]"   # 終了コードの読み方は references/resource-map.md「語尾と言い回しのスクリプト」（台帳の collect が失敗しても extract は止まらない）
```

- レポート冒頭の【書き手へ渡す材料】を、文章を書くエージェント（apply-style-genome / optimize-length / create-multi-posts / short-post-optimizer 等）に渡す
- 各エージェントは書く前に「今回守る本人の書き方」を5〜8行書き出してから書く（手順の正本は [prompts/x-longpost-apply-style-genome.md](../../../prompts/x-longpost-apply-style-genome.md) §5.1。fast-path の回は [references/fast-path.md](fast-path.md) 段2で1回だけ作り、書き手全員に渡す）

### Step 1.6: 届け方の学びを読む（スクリプト・毎回必須）
```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js brief --out "[一時の brief.txt]"   # 0=学びあり / 1=学びが無い（学び無しで作り、そう報告する）/ 2=回せなかった（引数の誤り・入力が壊れている・出力先が決まらない。学びの有無ではない）/ 3=想定外の失敗
```

- 当てるのは3か所だけ: 書き出し（短文は1〜2行目、長文は題名と本文の最初の1〜2行）・段の並び・終わり方。言葉は文字起こしと本人の声から取り、学びのために言葉を足さない・替えない。brief の「自分の表現」（毎回当てる）・「当てる」・「前回までと変える所」（隣り合う投稿で書き出しの形と締めの言い方を同じにしない。1行目の最初の言葉は直前3本と変える。投稿1は前のファイルの最後の投稿と比べる。書いた後に Step 8 の variety で確かめる）の3つの節は【書き手へ渡す材料】と一緒に書き手へ渡す
- 優先は「文字起こしの中身 > 本人の声 > 学び」。ぶつかったら学びを外し、理由を Step 8 の record の `--skipped` に残す。正本は [references/reach-learnings-guide.md](../../../references/reach-learnings-guide.md)

### Step 2-3: 入力解析（Phase 1・LLM）
- prompts/x-longpost-parse-input.md → 構成要素抽出とキャッチコピー3案（メモ = 手動メモ or structure-transcriptの出力。キャッチコピーを渡されたときはそれを核にする）
- prompts/x-longpost-resolve-contradictions.md → 矛盾解決

### Step 4: タイトル作成（Phase 1.5・LLM + スクリプト）
- prompts/x-longpost-create-title.md → 3案生成・最適選定
- `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-title.js --title "[タイトル案]"` を3案すべてに実行。PASSしない案は次へ渡さない
- ここで確定した文字列が唯一のタイトル。以降の見出し1・長文Bの先頭行・`# タイトル` セクション・ファイル名で一字一句そのまま使う

### Step 5: 文章生成（Phase 2・LLM）
- prompts/x-longpost-apply-style-genome.md → スタイル適用（見出しは出力しない）
- prompts/x-longpost-optimize-length.md → 2パターン生成・見出し2作成（タイトルは作らない。Step 4 の確定タイトルをそのまま見出し1に置く）
- 長文Aの冒頭と一番最後に置く、動画とホームページへの案内 → [crosslinks-guide.md](crosslinks-guide.md)（入れる回かどうか・手で進める回の URL の決め方は §7）

### Step 6: 文字数・見出し構造検証（スクリプト）
```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js --text "[生成された投稿文]" --min 1800 --max 2500
# 見出し1の50文字・見出し2の存在（3〜8個）を検証（PASSするまで出力へ進まない）
# --text には「# タイトル」行を含むパターンA全文を渡す（--title は必須）
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --text "[# タイトル 行を含むパターンA全文]" --title "[Step 4 の確定タイトル]" --strict-h2-count
```

- count-chars.js は範囲外で終了コード1（`validation.isValid` も false）。validate-headings.js は違反で終了コード1。`--strict-h2-count` を付けないと見出し2の個数（H5）が警告だけになり終了コード0のまま通るので、必ず付ける（Step 8 の xl-check の中でも付けて回る）

- 見出し（タイトル・キャッチコピー・見出し2）には語尾の規則を当てない。目的（認知を広げる）と点検の4項目は [references/heading-structure-rules.md](heading-structure-rules.md) §6 で見る。結果は出力サマリー（[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §5）に書き添え、投稿ファイルには書かない。H11 は警告で、終了コードを変えない

### Step 7: 出力（スクリプト + LLM）
テンプレート展開 → format-blocks（長文Aから長文Bを作る）→ validate-headings --file は、`os.tmpdir()` の下の作業フォルダで出力先と同じファイル名のまま回す。ここでは出力先に写さない。Step 7.4〜8 もこの作業ファイルの上で行い、出力先へ置くのは Step 8 を通った後だけ（Step 8 の前の版を毎時のコミットに乗せない）。手順・コマンド・合格条件と「置く」の中身の正本は [prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1。vars.json の `{{ハッシュタグ}}` には、ここで10個を作って渡す（空文字は Step 8 の H1・H3 で FAIL。作り方の正本は output-file.md §4.4 の表の下）。

```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-filename.js --date "[作成日]" --title "[タイトル]"   # ファイル名生成。1=50文字超（stderr の JSON の error に字数。切り詰めずリライトへ戻す）か、出力先が決まらない（stderr「出力先ディレクトリを解決できません」。先に XLP_OUTPUT_DIR・XLP_VAULT_ROOT か --output-dir を確かめる）か、--title が空白だけ / 2=--date・--title が無い、--date が YYYY-MM-DD でない
# ここで prompts/x-longpost-output-file.md §4.5.1 の手順1〜4（作業フォルダで展開 → 長文Bを作る → 検証）。出力先へ写すのと 00ネタの更新は、Step 8 の後の手順5「置く」で行う。fast-path の回は、ファイル名から Step 7.4・7.5 の差し込み・Step 7.8 の format-blocks・Step 8 の xl-check までを次の1本で回す（入力は作業フォルダの long-a.txt などの .txt。作業フォルダはボルトの外。出力先には写さない）
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js --work "[作業フォルダ]" --date "[作成日]" [--long-only]   # 0=組み立てて xl-check が0 / 1=xl-check が1（作業ファイルは残す）/ 2=入力の欠け・missingVars・回せなかった。手で直した作業ファイルは上書きせず2。詳細は resource-map.md
```

- スレッド分割は、本人が分割を求めた回だけ [x-longpost-split-thread.md](../../../prompts/x-longpost-split-thread.md) で長文Aから作り、作業ファイルの `# 投稿文（長文）` の後に `# 投稿文（分割）` として足す（雛形には無い節。置き場は [x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.4）。分割しない回は足さない。verify は分割の節を禁止語（NG1）と絵文字（NG2）でだけ見て、1ツイート140文字以内と【n/N】の連番は見ない。format-blocks は分割の節を書き換えないので、字数と番号は人が確かめる

### Step 7.4: 投稿9｜要約型（Phase 3.4・LLM + スクリプト）
- 投稿9の最後に置く動画への案内は [crosslinks-guide.md](crosslinks-guide.md) §3・§4（入れる回かどうかも同じファイル）
- 長文パターンA確定後に prompts/x-longpost-create-multi-posts.md §5.3.5 → 長文Aの要点を400〜499文字（空白・改行を除く）で要約（新規主張なし）。作業フォルダの `post9.txt`（`## 投稿9｜要約型` → `**テーマ**: …` → コードブロック）に書き、assemble.js が作業ファイルの `# 投稿文（短文）` の投稿8の後へ `---` で区切って差し込む（長文だけの回は投稿9を作らず、`--long-only` の assemble.js も post9.txt を読まない）
- `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js --text "[投稿9本文]" --min 400 --max 499` が終了コード0になるまで出力を確定しない（範囲外は終了コード1で、出力JSONの `validation.isValid` も false）。長文投稿を作らない8投稿単独ワークフローでは実行しない

### Step 7.5: アイデアコンパス生成（LLM）
- prompts/x-longpost-generate-idea-compass.md → 投稿テーマと00ネタファイルから4方角×3ノート（計12）を選定
- 作業フォルダの `ic.txt`（`key:: [[…]]` の行。方角の間は空行）に書き、assemble.js が作業ファイルの `# Idea Compass` セクションへ差し込む（長文 + 8投稿の回・長文だけの回とも。手順の正本は [prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1）

### Step 7.6: 賛否・問いかけ短文（LLM + スクリプト）
- 長文Aと同じ時に、文字起こし・構造化メモ・控え4本・今回守る本人の書き方（短文用）から問い1〜5 を5本作る（長文だけの回も作る）。型・形・賛否の確かめ・出力の形の正本は [debate-post-formats.md](../../../references/debate-post-formats.md)（ここへ書き写さない）。fast-path の回の担当と依頼文は [fast-path.md](fast-path.md) §1 の段3 と [fast-path-roles.md](fast-path-roles.md) §5.11
- 作業フォルダの `debate.txt`（`## 問いN｜型` → コードブロック）と `debate-why.txt`（賛否の確かめ。ファイルには入れない）に書き、組み立ての前に `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js --why "[debate-why.txt]" --debate "[debate.txt]" --body --out "[結果.txt]"` が終了コード0になるまで直す
- assemble.js が作業ファイルの `# 投稿文（長文）` の後へ `# 投稿文（賛否・問いかけ）` の節として差し込む（format-blocks はこの節を書き換えない）。debate.txt・debate-why.txt が無い・形が違う・check-debate.js が0でないときは、assemble.js が終了コード2で止まる。ファイルとしての合否は Step 8 の verify-longpost.js の Q0〜Q11（Q10・Q11 は WARN）

### Step 7.8: 改行と塊の整え直し（スクリプト・必須）
長文Bは Step 7 で format-blocks が作っている。ここは投稿9とアイデアコンパスを入れた後、セクションが全部揃ってからの整え直し。長文Aは触らず、短文の詰まった行と長文Bだけが書き換わる。

```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file "[作業ファイル]" --check   # まず測る（書き換えなし）
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file "[作業ファイル]"           # 目安を外れていたら整形（長文BはAから作り直す）
```

- **本人が手で直しているのは出力先に置いた版で、その長文Aが正本になる。** 作り直すときは出力先の版を作業フォルダへ写して起点にし、置く前に md5 で出力先が変わっていないか確かめる（控えた md5 を place.js の `--overwrite-md5` に渡すと、出力先の版がその md5 のときだけ上書きする。[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1「既存の投稿を作り直すとき」。古い下書きで上書きすると手直しが消える）
- 長文Bは整形のたびに長文Aから作り直すので、Bは手で直さずAを直す（Bへの手直しは整形で黙って消える）
- `--check` の終了コード0は測れたという意味で、目安に収まったという意味ではない。収まったかは出た数値を [references/writing-guidelines.md](writing-guidelines.md) §7「塊・改行の数値基準」（目安の正本）と見比べて決める

### Step 8: 最終検証（スクリプト・ここを通るまで完了と呼ばない）
```bash
# --long-only は短文を作らない回に付ける。短文を見る項目（S1・S2・S3-1〜S3-9・S4・S5・BR1・BR3・BR6=投稿1〜8の1行平均13〜20字・BR7=1行30字以下でURLだけの行を除く）を対象外にし、そのときの 0 は対象外を除いた項目がすべて PASS の意味
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/xl-check.js --file "[作業ファイル]" --out "[まとめ.json]" [--long-only] [--crosslinks "[文字起こしファイル]"]   # --crosslinks は動画とホームページへの案内を見る（crosslinks-guide.md §7）。 下の verify・check と validate-headings・check-no-emoji・variety・format-blocks --check・投稿9の字数を同時に回す（直すたびの回し直しもこれ1回でよい。assemble.js・apply-review.js の中でも回る）。0=全部合格（verify と check が 0・投稿1〜8 の V3 の WARN 0・見出し・絵文字・投稿9 400〜499字・`--crosslinks` を渡した回は check-crosslinks の FAIL 0）/ 1=不合格あり / 2=回せなかった（回せなかった検査が1つでもあれば、不合格の検査があっても2。測っている間にファイルが変わったときも2）。check のほかの WARN・variety の WARN・塊の目安外れは合否に入れないので、まとめの highlights を読んで決める
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --file "[作業ファイル]" --title "[Step 4 の確定タイトル]" --strict-h2-count   # xl-check の中の validate-headings は --title を付けない（--strict-h2-count は付く）ので、H8 のタイトル一致はこの1回で見る。xl-check が 0 でも、これが 0 になるまで完了と呼ばない。0=PASS / 1=違反あり / 2=引数の誤り / 3=ファイルが読めない・パターンA直後のコードブロックが無い
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js --file "[作業ファイル]" --out "[レポート]" [--long-only]   # 単独で回すとき（ここから3本は xl-check の中でも同じ判定で走る）。0=全項目PASS / 1=FAILあり / 2=回せなかった（引数の誤り・ファイルが無い・読めない・想定外のエラー）。`# 投稿文（賛否・問いかけ）` の節は Q0〜Q11 で見る（--long-only でも見る。節が無い前のファイルは INFO の1行だけで合否は変わらない。debate-post-formats.md §6）
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js --file "[作業ファイル]" --out "[レポート]"   # 語尾と言い回し。0=FAIL なし / 1=FAIL あり / 2=回せなかった（引数の誤り・出力先が決まらない・ファイルが無い・読めない・比べる過去の投稿が無い・想定外のエラー。判定していないので、--out のファイルは「回せなかった（終了コード2）: <理由>」で始まる内容で上書きされる）。0 になるまで直す。投稿1〜8の V3 の WARN も0にする（その回の言葉に戻すか、その文を削る。言葉を足して消さない）。V1・V2 は表示だけ
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js variety --file "[作業ファイル]" --out "[結果.txt]"   # verify と check がどちらも 0 になったら前回までと重なる所を見る。0=重なりがあっても止めない（WARN を読む）/ 1=投稿が見つからない / 2=回せなかった（--file・下書きが無い、投稿日が分からない、出力先が決まらない）/ 3=想定外の失敗。WARN があれば入り方・1行目の最初の言葉・締めの言い方だけ直し、xl-check（単独なら verify と check）を回し直してから置く。材料が無くて直さない WARN は理由を残す（読み方は references/reach-variety-guide.md）
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js --work-file "[作業ファイル]" --applied <ID,…> --skipped "<ID>:<理由>;…" --archive --run-log "[times.txt]" --out "[置く.json]" [--long-only] [--log-usage]   # fast-path の回は --applied・--skipped の代わりに --learn-dir "[作業フォルダ]"（書き手の learn-*.txt を読む。references/fast-path-roles.md §3）。「置く」を1本で、この順に回す（正本は prompts/x-longpost-output-file.md §4.5.1 手順5）: 同じ日付の版が無いか → 学びの記録の点検（出力先に何か書く前に ID の漏れ・二重を見る）→ 出力先へ写す → md5 → 写した先で verify → style-ledger snapshot --file → reach-learnings record → 00ネタ更新 → 旧/ へ移す → 時間の記録 → 使った記録（`--log-usage` のとき）。0=全段0 / 1=verify が1 / 2=回せなかった（引数の誤り・出力先が決まらないときは何も書かず、まとめ JSON だけ。同じ日付の別の版・段が回せないときも 2 で、md5 か verify で止まったら写した分を戻す）。引数の詳細は resource-map.md
# record（place.js の中で回る。単独なら reach-learnings.js record --file "[出力先のファイル]" --applied … --skipped …）: Step 1.6 の「自分の表現」と「当てる」の ID は全部 applied か skipped のどちらかへ。漏れ・二重・知らない ID は 2。brief が 1 の回は回さない（どちらも無しの回は回さなくてよい。place.js では --no-record）。--archive: 基準日（作業ファイル名の日付。回した日でない）の14日前より前の投稿を <出力先>/旧/ 直下へ移す（予約分・暦に無い日付・0000-00-00 のネタ一覧・日付の無いファイルは残す）。まとめに出たパスつきリンク（[[<ボルトから見た出力先>/<名前>]]）は 旧/ 付きに直す
```

- 出力先に過去の投稿が無いと check-recent-style は終了コード 2（比べる相手がいない）で止まり、xl-check も 2（`回せなかった: crs`）になる。ほかの検査は回るので、まとめの不合格の欄を読んで直す。1本目は語尾と言い回しを人が確かめる
- 既存の投稿をAIが作り直すときは、[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1「既存の投稿を作り直すとき」の順で行う（出力先の版を作業フォルダへ写す → `style-ledger.js collect --file` → 直す → check に `--before` を足して比べる。本人の言い方が避ける側へ戻ると FAIL）。collect の終了コード1は、初校が無い回という意味（比べる元が無いので台帳には入らない）。失敗ではないので、そのまま作り直しへ進む。初校の穴埋めは [references/resource-map.md](resource-map.md)「手直しの台帳の流れ」
- Step 8 を通したら `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js candidates --out "[一覧.txt]"` を回し（終了コードの読み方は [references/resource-map.md](resource-map.md)「語尾と言い回しのスクリプト」）、新しく2日以上出た向きを本人に見せる。本人が認めた向きだけを `<出力先>/_style/style-rules-confirmed.json` に足す（まだ無いときは同梱の `assets/style-rules-confirmed.json` を写してから足す。同梱品には足さない。流れは resource-map.md「手直しの台帳の流れ」）
- Bash の stdout はフックで書き換えられる環境がある（移植元のボルトで実際に起きた）ため、`--out` でファイルへ落として Read で読むか、終了コードの値で判定する（`cmd > out.txt 2>&1; rc=$?`。パイプを挟むと `tail` の終了コードを読むことになる）
- FAILが出たら該当セクションを直して Step 7.8 からやり直す。件数を報告するときは分母（検査項目数）も添える
- BR5（長文Bの塊あたりの行数）で落ちたら、長文Bは手で直さない。長文Aの1行だけの塊を前後の塊とつなぎ、format-blocks をかけ直す（BはAの塊の分け方のまま行を詰め直すだけなので、Aに1行の塊が多いと届かない）。Aを直したので、見出しの4か所一致と長文Aの塊あたりの行数の目安（[references/writing-guidelines.md](writing-guidelines.md) §7「塊・改行の数値基準」）も一緒に確かめる

---

## ベストプラクティス

この表は長文A/Bと投稿9向け。投稿1〜8は [references/short-post-voice.md](../../../references/short-post-voice.md) §0・§4 に従い、「冒頭のフック」と「締めのフレーズ」の行は当てない（冒頭は今の事実から、締めはその回に話したこと）。Step 1.6 の学びが出ている回は、書き出し・段の並び・終わり方にその学びを並びと置く位置だけで当てる（言葉は文字起こしから。表示の多い投稿の言い回しは借りない。投稿1〜8で §4 の5段・冒頭・締めとぶつかる学びは外す。[references/reach-learnings-guide.md](../../../references/reach-learnings-guide.md)）。

| すべきこと | 避けるべきこと |
|-----------|---------------|
| メモの内容を忠実に反映 | 固定フォーマットの使用 |
| スタイルゲノム8レベルを適用 | AIっぽい堅い表現 |
| スクリプトで決定論的処理 | 同じ表現の繰り返し |
| 1800〜2500文字（空白・改行を除く）に収める | 情報が行ったり来たりする構成 |
| 内容に即した具体的な見出し | 毎回同じパターンの見出し |
| 自然な流れの文章 | わざとらしい導入表現 |
| **主張の「軸」を1つに絞る** | **言いたいことが2つ以上ある曖昧な構成** |
| **冒頭に意外性のあるフックを作る** | **ありきたりな冒頭（「〜は大切です」等）** |
| **入口（タイトル・冒頭・フック・見出し2のすべて）はホリゾンタル、中身（本文）はバーティカル** | **専門語・属性の重ね掛けで入口を狭める（TAMを潰す）** |
| **専門語は普遍的欲求（時間・お金・楽・不安解消・評価・変化）へ欲求翻訳して入口に置く** | **書き手の専門性起点でタイトル・冒頭を作る** |
| **ネタ性質判定の結果と根拠を出力に明示する** | **全ネタを一律の入口設計で処理する** |
| **具体的に書く（行動レベルまで）** | **抽象的なAI表現（「良い影響がある」等）** |
| **締めに印象的なフレーズを残す** | **当たり前すぎる締め（「成長につながります」等）** |
| **AI臭の記号を排除する** | **emダッシュ(—)、／並列、（）逃げ、「」多用** |
| **語尾・リズムに変化をつける** | **同じ締め方の連続、接続詞過多、温度一定** |
| **スタンスを取って言い切る** | **保険・中立装い・弱い否定で逃げる** |
| **動詞中心の具体表現にする** | **万能語(重要/効果的/最適)で押し切る** |
| **使い古された比喩を避ける** | **地図/羅針盤/土台/柱/DNA/車の両輪等** |
| **主観・感情・一次情報を入れる** | **客観的整理だけで終わる** |

### 禁止表現リスト（見出し・本文）

以下の表現は使用禁止。直接的すぎて飽きる、わざとらしさがある：

| 禁止表現 | 理由 | 代替案の方向性 |
|----------|------|---------------|
| 「理想はこんな状態です」 | わざとらしい | 理想の状態を直接描写する |
| 「現実は〜」「でも現実は」 | 直接的すぎる | 具体的な課題を見出しにする |
| 「このまま放置するとどうなるか」 | 直接的すぎる | 結果を具体的に表現する |
| 「最悪のパターンは」「さらに最悪な未来は」 | 直接的すぎる | 具体的な悪い状態を見出しにする |
| 「こんな人が増えると世界はどうなる」 | 直接的すぎる | 具体的な変化を描写する |
| 「〜と感じたことはありませんか？」 | 毎回同じ | 具体的な状況や引用を使う |
| 「理想的な状態って、どんな感じでしょうか」 | 冗長 | 省略して本題へ |

### 見出し作成のガイドライン

- 構成の役割（問いかけ・理想・現実・原因・解決策など）を直接見出しにせず、内容の核心を具体的に表現した見出しにする。H10 が使う役割名の一覧の正本は `scripts/style-profile-lib.js` の `NG_ROLE_HEADINGS`。見出しの目的と点検の正本は [references/heading-structure-rules.md](heading-structure-rules.md) §6
- 毎回同じパターン（疑問形→理想→現実→...）を避け、内容に応じて変化をつける（絵文字は使わない）

---

