# x-longpost-creator

キャッチコピーとメモ（または音声の文字起こし）から、X の長文投稿・短文投稿を作る plugin。

元は個人 vault 内の `x-longpost-creator` skill（v3.31.0）。plugin 化にあたり、重複していた規定を「正本1箇所＋参照」へ整理し、環境固有の絶対パスを env 解決へ寄せた。最初に移したのは v3.14.0 で、その後 v3.31.0 までに入った中身（書く前に直近の書き方を読む手順、短文の語り口、届け方の学び、手直しの台帳、仕上げの一括検査、fast-path の組み立てスクリプト）を同じ形で当て直してある。

---

## 何をするか

| やりたいこと | 使う skill |
|-------------|-----------|
| キャッチコピー + 文字起こし → 長文投稿（A/B 2パターン・1800〜2500文字） | `run-x-longpost-create` |
| 文字起こし → 各200文字・別テーマの短文投稿を8本 | `run-x-multipost-create` |
| 任意の文章1本 → 短文投稿1本へ最適化 | `run-x-shortpost-optimize` |
| 確定した長文投稿 → 図解 16:9・X 5:2・note 1280x670・X投稿に貼る図解サムネイル 16:9 の標準4枚 | `run-x-visual-generate` |

長文投稿と8投稿を同時に作る場合は、`run-x-longpost-create` に「8投稿も作成して」と指示する。このとき **投稿9｜要約型（400〜499文字）が必ず付く**（長文パターンAの要約。8投稿だけで完了扱いにしない）。

長文投稿を作る回は（長文だけの回も）、賛否・問いかけ短文（問い1〜5）を5本いつも付ける。読んだ人の意見が分かれて返信が付くことをねらう短文で、型・形・賛否の確かめの正本は `references/debate-post-formats.md`。

`ref-x-longpost-canon` は `user-invocable: false` の参照 skill で、**ユーザーが直接起動するものではない**。どの規定がどのファイルにあるかをモデルが正本として照会するために置いてある。

---

## 使い方

### Claude Code

skill 名をスラッシュコマンドとして呼ぶ。

```
/run-x-longpost-create      # 長文投稿 A/B（1800〜2500文字）
/run-x-multipost-create     # 文字起こしから短文投稿 8 本
/run-x-shortpost-optimize   # 任意の文章 1 本を短文投稿へ最適化
/run-x-visual-generate      # 標準4枚: 図解 16:9 + X サムネ 5:2 + note サムネ実 PNG 1280x670 + X投稿に貼る図解サムネイル 16:9
```

同名の skill が他 plugin にある場合は `/x-longpost-creator:run-x-longpost-create` のように plugin 名で修飾する。

続けてキャッチコピーとメモ（または文字起こし）を渡す。

### Codex

同じ skill を `$` プレフィックスで呼ぶ。

```
$run-x-longpost-create
$run-x-multipost-create
$run-x-shortpost-optimize
$run-x-visual-generate
```

本 plugin は `.claude-plugin/plugin.json` と `.codex-plugin/plugin.json` の**両方を同梱**しており、Claude Code と Codex の双方で動く。Codex 側の manifest は `"skills": "./skills/"` で skill ディレクトリ全体（`run-x-visual-generate` を含む）を公開する。install はリポジトリルートの `.agents/plugins/marketplace.json`（marketplace 名 `harness-dev`）経由で、`x-longpost-creator@harness-dev` として行う。

```bash
HARNESS_REPO_ROOT="/absolute/path/to/harness"
python3 "$HARNESS_REPO_ROOT/plugins/harness-creator/scripts/install-codex-plugin.py" \
  --source "$HARNESS_REPO_ROOT" \
  --plugin x-longpost-creator
```

公開 marketplace には載らない（[配布方針](#配布方針)）。Claude Code・Antigravity・Grok への clone からの入れ方は [harness-dev の README「Part 1: 導入」](https://github.com/daishiman/harness-dev/blob/main/README.md#part-1-導入) にある。

なお `.codex-plugin/plugin.json` は生成済みだが Codex 上での実行は未検証（`ROADMAP.md` 参照）。

### 実行前に必要な設定

Node.js v18 以上と、出力先を示す環境変数が要る。

```bash
export XLP_VAULT_ROOT="/path/to/your/vault"
export XLP_NETA_FILE="${XLP_VAULT_ROOT}/05_Project/X/<00ネタファイル名>.md"
```

出力ディレクトリだけを直接指定する場合は `XLP_OUTPUT_DIR` を使う（`XLP_VAULT_ROOT` より先に見る）。どちらも未設定だと `generate-filename.js` が終了コード 1 で停止する（出力先を使うほかのスクリプトは、引数でも出力先を渡していなければ終了コード 2 で止まり、何も書かない。この 2 は判定の不合格ではなく、回せなかった印（扱いは各 SKILL.md の Gotchas の1項目め）。詳細は「実行環境」）。

出力先に過去の投稿が無いと `check-recent-style.js` は終了コード 2（比べる相手がいない）で止まり、`xl-check.js` も 2 になる。1本目は語尾と言い回しを人が確かめる。

使用記録（`log_usage.js`）の書き先は `XLP_LOG_FILE` で決める。未設定なら `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md` に書く。`XLP_VAULT_ROOT` だけでは記録先にならず、`XLP_LOG_FILE` も `XLP_OUTPUT_DIR` も無ければ記録をスキップして終了コード 0 を返す。

```bash
export XLP_OUTPUT_DIR="/path/to/output"        # 任意。出力先を直接決める
export XLP_LOG_FILE="/path/to/usage-log.md"    # 任意。使用記録の書き先
```

設定が効いているかは、書き始める前に次で確かめる。解いた出力先・00ネタ・本人の指示（`style-rules-confirmed.json`）の置き場を JSON で出す。終了コードは 0 = 出力先が決まった / 1 = 決まらない / 2 = 引数の誤り。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/lib/xlp-paths.js" --print
```

---

## 設計

| 原則 | 内容 |
|------|------|
| Script First | 文字数・タイトル長・見出し構造・絵文字ゼロは Node.js スクリプトで機械検証する。LLM の自己申告で PASS にしない |
| Progressive Disclosure | references は必要なフェーズでのみ読み込む。SKILL.md には索引だけを置く |
| LLM for Creativity | テーマ抽出・フォーマット選定・言語化は LLM に委ねる |
| 正本1箇所 | 同じ規定を複数ファイルに実体で書かない。参照側はリンクのみを持つ（`ref-x-longpost-canon` が所在一覧） |

### 検証は fail-closed

以下はすべて「PASS するまで出力を確定しない」。

| 検証 | スクリプト | 条件 |
|------|-----------|------|
| 絵文字ゼロ | `check-no-emoji.js` | 1個でもあれば終了コード 1 |
| タイトル 50 文字以内 | `validate-title.js` | 超過時は切り詰めずリライトへ戻す |
| 見出し・A/B表現 | `validate-headings.js --file ... --strict-h2-count` | 見出し2が3〜8個、タイトル4箇所一致、A/B本文同値 F4、Bの1行2文禁止 F5、Bの見出し `【】` 表記 F6 |
| 文字数 | `count-chars.js` | 長文 1800〜2500 / 短文 180〜220 / 投稿9 400〜499。`--min` と `--max` は必ず渡す（既定値は持たず、未指定は終了コード 2） |
| 語尾・言い回し | `check-recent-style.js --file ...`（書きかけの文は `--text`） | 本人の指示・本人の声・本人の手直しに照らす。FAIL が1件でもあれば終了コード 1。短文の投稿1〜8 は `--file` のとき出る V3 の WARN も 0 にする |
| ファイル1本の仕上げ | `verify-longpost.js --file ...` | タイトルとファイル名の一致・長文A/B（1800〜2500）・短文の本数と字数・ハッシュタグ・Idea Compass・改行と塊・禁止語・問い1〜5（Q0〜Q11。Q10・Q11 は WARN）をまとめて判定。0 = 全項目 PASS / 1 = FAIL あり / 2 = 回せなかった |
| 仕上げの一括 | `xl-check.js --file ...` | verify-longpost・check-recent-style・`validate-headings.js --strict-h2-count`・check-no-emoji・reach-learnings variety・`format-blocks.js --check` を同時に回し、1つの JSON にまとめる。0 = 全部合格 / 1 = どれか不合格 / 2 = 回せなかった検査がある |
| 賛否・問いかけ短文 | `check-debate.js --why ... --debate ... --body` | 問い1〜5 の5本・型の順・2〜3行・20〜90字・終わり方と、賛否の確かめ（想定される返信2つ）の形。FAIL が1件でもあれば終了コード 1。組み立てた後は verify-longpost の Q0〜Q11 が同じ判定で見る |
| 動画とホームページへの案内 | `check-crosslinks.js --file ... --transcript ...` | 長文A/B の冒頭と一番最後・投稿9の最後に、決めた URL と案内文があるか。`_style/crosslinks.json` を置いた出力先でだけ働き、URL が無い回は「省いた」とする。0 = 合格・省いた / 1 = FAIL あり / 2 = 回せなかった。`xl-check.js` へ `--crosslinks` を渡すと一緒に回る |
| ファイル名 | `generate-filename.js` | タイトル 50 文字超は終了コード 1（切り詰め禁止） |
| 出力先 | `generate-filename.js` | `XLP_OUTPUT_DIR` も `XLP_VAULT_ROOT` も未設定なら終了コード 1（既定値へフォールバックしない） |

### 書く前・組み立て・置くためのスクリプト

判定は上の検査が持つ。下のスクリプトは材料を集める・決まった順に呼ぶ・置くだけで、合否を自分では決めない。どの段で呼ぶかは各 skill の `SKILL.md` と `skills/run-x-longpost-create/references/fast-path.md` が正本。

| 段 | スクリプト | すること |
|----|-----------|---------|
| 書く前 | `extract-recent-style.js --report ...` | 本人の指示・本人の手直し・本人の声（直近3日分）から、書き手へ渡す材料を作る |
| 書く前 | `reach-learnings.js brief` | 届け方の学び（書き出し・段の並び・終わり方）から、次に変える所を渡す。長文と 8 投稿の回だけで使い、短文1本の最適化には当てない |
| 書く前 | `read-post-material.js --file ... --date ...` | 本人が毎朝の分析の `post-material.json` を渡した回だけ、読む側の決まり（版・自動投稿の印・日付の古さ・X の欄の状態）で確かめ、次に書く1本の材料を返す。材料は示すだけで、題名・本文・語尾・字数は既存の手順と検査が決める（手順は `skills/run-x-longpost-create/references/post-material-entry.md`） |
| 書いた後 | `reach-learnings.js variety --file ...` | 書いた下書きで直前の投稿と重なる所を WARN で返す（合否には使わない） |
| 組み立て | `prep.js` | fast-path の段1・段2のつなぎ（日付・作業フォルダ・書く前の材料）を1コマンドで回し、`prep.json` にまとめる |
| 組み立て | `role-pack.js` | 役ごとに読む節を正本から逐語で切り出し、依頼文を1本にまとめる（どの節を読むかは `assets/role-reading.json`） |
| 組み立て | `assemble.js` | ファイルの組み立てから `xl-check.js` までを決まった順に呼ぶ |
| 組み立て | `format-blocks.js` | 長文Bを長文Aから作り、短文の詰まった行を割る（`--check` を付けると書き換えずに測るだけ） |
| 見直し | `apply-review.js` | 見直しの指摘を作業ファイルへ当て、長文Bの作り直しと `xl-check.js` までを回す（どの指摘を採るかは主が `--take` で選ぶ） |
| 置く | `place.js` | 仕上がった作業ファイルを出力先へ置き、届け方の記録（`reach-learnings.js record`）・初校の控え（`style-ledger.js snapshot`）・回ごとの時間を残す。`--log-usage` で使用記録も1回書く |
| 置いた後 | `style-ledger.js collect` / `candidates` | AI の初校と本人の手直しの対を台帳に貯め、2日以上同じ向きに直した言い方を本人に見せる |

`style-profile-lib.js` は文の切り方・語尾の分類・見出しの判定を1か所に持つ共通部品で、作る側（format-blocks・extract-recent-style）と確かめる側（verify-longpost・check-recent-style・validate-headings）が同じ数え方を使う。

---

## 構成

```
x-longpost-creator/
├── .claude-plugin/plugin.json
├── .codex-plugin/plugin.json
├── prompts/                       # x-longpost- prefix。sub-agent ではなく Read 用のプロンプト文書
├── scripts/                       # 決定論的処理と共有 rule component（lib/ に置き場の解決と絵文字の判定）
├── assets/                        # output-template.md・role-reading.json・style-rules-confirmed.json・reference-images/（アイコンリストと見本）
├── skills/
│   ├── run-x-longpost-create/    # このスキルだけが読む references はここ
│   │   └── references/           # 手順（steps / fast-path / fast-path-roles）・カノン・設定・resource map
│   ├── run-x-multipost-create/
│   ├── run-x-shortpost-optimize/
│   ├── run-x-visual-generate/    # 図解・サムネイルの画風と版面の正本はここ
│   │   └── references/           # visual-spec + diagram-style-canon / thumbnail-style-canon / icon-vocabulary / thumbnail-specs
│   ├── ref-x-longpost-canon/
│   └── run-skill-feedback/       # 全 plugin 共通。本 plugin が所有する entry point ではない
├── references/                   # skill 横断で共有する references + package-contract.json + vault-history/
├── plugin-composition.yaml
├── artifact-delivery.json
├── EVALS.json
├── CHANGELOG.md
└── ROADMAP.md
```

複数の skill が読む共有 references（`style-genome.md` / `short-post-formats.md` / `short-post-voice.md` / `natural-voice-principles.md` / `expression-variations.md` / `anti-ai-writing-guide.md` / `horizontal-vertical-guide.md` / `title-guidelines.md` / `reach-learnings-guide.md` / `reach-variety-guide.md` / `debate-post-formats.md`）は plugin ルートの `references/` に 1 組だけ置く。`references/vault-history/` は移植元スキルの版の記録を読むだけの控えとして置いてあり、手順からは参照しない（plugin の版の記録は `CHANGELOG.md`）。`scripts/` と `assets/` は plugin ルート直下に 1 組だけ置く（`lint-skill-tree` 第 10 条により `skills/*/scripts/` には `.py` / `.sh` しか置けないため、Node スクリプトは skill 配下に置かない）。`run-x-longpost-create` だけが読む references は `skills/run-x-longpost-create/references/` に 1 組だけ置く。いずれも同一 plugin 内の相対パスで参照する（層A→層A の同一 plugin 内参照のみ）。

`prompts/` は Task で起動される sub-agent ではない。frontmatter を持たず、各 skill が Read で読み込む phase 別のプロンプト文書である（ディレクトリ名は互換のため `prompts/` のまま）。

---

## 改善要望を出す

使っていて「ここが違う」と思ったら `run-skill-feedback` で本 plugin の skill への改善要望を起票できる。全 plugin へ同一内容で配備される共通 skill で、正本は harness-creator が所有する。

本 plugin が所有していないが、install 先で実際に到達できる surface なので `entry_points.skills` と `plugin-composition.yaml` の capabilities には載せ、所有者は `runtime_dependencies` に `owned-vendored` として明記する。持ち方は実体コピーである。plugin は marketplace 経由で 1 つずつ install され、install 先には自分の plugin ディレクトリしか展開されないため、正本へ向けた symlink は install 先で切れる。

---

## 実行環境

### 必須ランタイム

**Node.js v18 以上**。`scripts/` の全スクリプトが node で動く。`node` が PATH に無い場合は実行を中止する。

画像生成 (`run-x-visual-generate`) だけは外部コマンド **`codex`** を追加で必要とする。`scripts/generate-images-codex.js` は `XLP_CODEX_BIN`（既定 `codex`）を実行ファイルとして preflight し、shell を介さず `exec` と指示文を argv で渡す。実行不能なら課金 retry へ入らず終了コード2で停止する。長文投稿の生成 (Phase 0〜3.5) は `codex` 無しで完結する。**画像生成は課金される**（標準は図解1枚・サムネイル2枚・X投稿に貼る図解サムネイル1枚の計4枚。`--only` で一部だけ作り直せる）。

画像は `codex exec` の imagegen を呼び出し、session の生成物を投稿固有の `XLP_IMAGE_DIR` へ回収する。戻り値の同じ絶対パスを、使っている製品の画像を開く道具で開く（製品と道具の対応は `scripts/lib/presentation-tools.js`）。kind ごとの目視項目（図解6・サムネイル5・X投稿に貼る図解サムネイル6）の PASS と画像 SHA256 を review receipt へ記録し、その hash が現物と一致するときだけ投稿に差し込む。

### パス解決

plugin 本体に実パスを固定しない。出力先は以下の順で解決する。

| 順 | 変数 | 用途 |
|----|------|------|
| 1 | `XLP_OUTPUT_DIR` | 出力ディレクトリを直接指定（最優先） |
| 2 | `XLP_VAULT_ROOT` | vault ルート。出力先は `${XLP_VAULT_ROOT}/05_Project/X` |
| — | `XLP_NETA_FILE` | 00ネタファイル（次の投稿日の算出元）。出力先の解決順とは独立。未設定なら `XLP_VAULT_ROOT` がある場合だけ `output-config.json` の path template を解き、それも無ければ止める |
| — | `XLP_LOG_FILE` | 使用記録の書き先。未設定なら `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md`。どちらも無ければ記録をスキップして終了コード 0 |
| — | `XLP_REFERENCE_IMAGE_DIR` | 画風の見本画像の置き場を差し替える。未設定なら同梱の `assets/reference-images/` |
| — | `XLP_IMAGE_DIR` | 投稿ごとの画像と中間生成物の作業先。固定名の衝突を避けるため明示指定 |
| — | `XLP_ATTACHMENT_DIR` | 検証済み画像の Obsidian 添付先。未設定なら `${XLP_VAULT_ROOT}/02_Configs/Extra`（vault root も未解決なら停止） |
| — | `XLP_CODEX_BIN` | 画像生成に使う実行ファイル。未設定なら PATH 上の `codex` |

**既定値へのフォールバックは持たない**。`XLP_OUTPUT_DIR` も `XLP_VAULT_ROOT` も未設定なら、そこで停止する（`generate-filename.js` が終了コード 1。`prep.js`・`place.js`・`extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js`・`reach-learnings.js` は、引数でも出力先を渡していなければ終了コード 2 で何も書かない。この 2 は判定の不合格ではなく、回せなかった印で、扱いは各 SKILL.md の Gotchas の1項目め）。推測したパスへ勝手に書き出さない **fail-closed**。解き方の正本は `scripts/lib/xlp-paths.js` で、各スクリプトの引数（`--output-dir` など）を渡したときはそれを先に使う。

出力先の下には、次の 2 つのフォルダが作られる（どちらも `.md` を使わない。出力先が vault の中だと同期で消えるため）。

| 置き場 | 中身 |
|--------|------|
| `<出力先>/_style/` | AI の初校（`drafts/`）と本人の手直しの台帳（`ledger.json`）。本人の指示 `style-rules-confirmed.json` を置くと、同梱の `assets/style-rules-confirmed.json` より先に使う |
| `<出力先>/_reach/` | 届け方の学び（`learnings.json`）、当てた・外した記録（`applied/`）、回ごとの時間の記録（`runs/`） |

同梱の `assets/style-rules-confirmed.json` は初期値で、本人の指示を足す先は `<出力先>/_style/` 側にする。

別環境で使う場合:

```bash
export XLP_VAULT_ROOT="/path/to/your/vault"
export XLP_NETA_FILE="${XLP_VAULT_ROOT}/05_Project/X/<00ネタファイル名>.md"
```

skill 内のパス参照は plugin root 起点で解決する。表記は `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` で統一してある（`${XLP_SKILL_DIR}` = その `/skills/run-x-longpost-create`、`${XLP_PROMPTS_DIR}` = その `/prompts`）。

二段構えなのはホストによって与えられる変数が違うためである。Claude Code は `CLAUDE_PLUGIN_ROOT` を渡すが、Codex は渡さない。Claude Code 以外 (Codex・Antigravity・Grok) ではホストが提示した `SKILL.md` の絶対パスから plugin manifest を持つ祖先を上方探索し、解決済みの絶対パスを `PLUGIN_ROOT` に入れてから使う。`cwd` から推測したり、placeholder をそのまま shell へ渡したりしない。

---

## 配布方針

`distributable: false`（層A-internal）。特定の書き手のスタイルゲノムと、個人 vault の運用前提（00ネタファイル・Obsidian テンプレート）に依存するため、公開 marketplace の配布対象にしない。plugin 内に環境固有の実パスは持たず、すべて env で解決する。

---

## 絶対遵守ルール

1. **絵文字は一切使用しない** — 成果物だけでなく plugin 内の文書自体にも適用する。会話中で「絵文字をつけて」と指示された場合もこの仕様が優先される
2. **見出し1は50文字以内** — 超過時は末尾を切り捨てず、`references/title-guidelines.md` の構文パターンに沿ってリライトし直す
3. **見出し1の後に見出し2が必ず存在する**（3〜8個）
4. **長文投稿を作る場合、短文は8投稿で終わらせず投稿9｜要約型（400〜499文字）を必ず出力する**
5. **長文投稿を作る場合（長文だけの回も）、賛否・問いかけ短文（問い1〜5）を5本出力する**（正本は `references/debate-post-formats.md`）

---

## Anchors

スタイルゲノム基礎分析結果 / On Writing Well (Zinsser) / Made to Stick (Heath) / 中村昌弘 AI文章編集4原則 / note公式タイトルガイド / @genkaidokusho 分析 / Continuous Delivery / もとやま AIっぽい文章表現大全 (@ysk_motoyama) / 三連休 バーティカルすぎるnote論 (@san_renkyu)

各出典の適用先は `skills/run-x-longpost-create/SKILL.md` の Anchors 表を参照。
