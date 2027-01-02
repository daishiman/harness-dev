---
name: ref-x-longpost-canon
description: X 長文投稿のルールがどのファイルにあるか迷ったとき、同じ規定が複数箇所に見えてどれが正か判断する必要があるときに読む。
disable-model-invocation: false
user-invocable: false
allowed-tools: [Read]
kind: ref
prefix: ref
effect: none
owner: team-content
since: 2026-08-31
version: 1.0.0
source: "ObsidianMemo/.claude/skills/x-longpost-creator (v3.31.0)。ボルトのスキル 3.31.0 から移した。今後の正本はこのプラグイン"
source-tier: internal
last-audited: 2026-11-28
audit-trigger: quarterly
responsibility_refs:
  - ../../plugin-composition.yaml
  - ../run-x-longpost-create/references/resource-map.md
schema_refs:
  - ../../references/package-contract.json
  - ../run-x-visual-generate/references/visual-spec.json
completeness_exempt:
  - "manifest: ref/effect:none の読み取り専用正本索引であり、実行 Phase や gate を持たない。"
runtime_root_policy: host-skill-path
---

# ref-x-longpost-canon

## Purpose & Output Contract

本ファイルは、規定の所在と意味を説明する読み取り専用の索引である。値の合否をここの散文で決めない。**機械可読 spec/script が判定**し、本ファイルはその判定先と人間向けの意味を一方向に案内する。visual の kind・寸法・比率・横断 text rule は `skills/run-x-visual-generate/references/visual-spec.json`、その他の数値判定は表に記載した検証 script が authority である。

元スキル（v3.14.0）では同じ規定が複数ファイルに実体で重複していた。plugin 化にあたり「正本1箇所＋他は参照のみ」へ整理した結果を記録する。

2026-11-28 に、ボルトのスキルで育った 3.31.0 の中身（短文の語り口・自然な語り口・直近3日分の書き方・届け方の学び・長文Bの整形・`verify-longpost.js` など）をこのプラグインへ移し直した。今後の正本はこのプラグインである。

規定の値が食い違って見えたときは、本索引が指す machine-readable authority を実行する。散文は意味説明であり、機械判定を上書きしない。

---

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。本skillは `Read` のみを持ち自らshellを起動しないため、下表のパスを開く側が解決済みabsolute pathへ展開してから読む。

---

## 正本一覧

本表のパスはすべて plugin ルート `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` からの相対である（読み手のファイル位置に依存しない）。

| 規定 | 正本 | 参照のみ（実体を持たない） |
|------|------|---------------------------|
| **禁止表現リスト（タイトル）** | `references/title-guidelines.md` §3.3.1 | `prompts/x-longpost-create-title.md` §9 |
| **禁止表現リスト（本文）** | `references/title-guidelines.md` §3.3.2 | `prompts/x-longpost-apply-style-genome.md` §4.5、`prompts/x-longpost-optimize-length.md` §4.3.1、各 SKILL.md |
| **タイトル構文パターンA〜H・字数配分・心理トリガー** | `references/title-guidelines.md` | `prompts/x-longpost-create-title.md` |
| **見出し構造の絶対ルール R1/R2/R3・4箇所一致・A/B本文同値・Bの改行と `【】` 見出し・check ID H1〜H11（H11 は警告のみ） / F1〜F6** | `skills/run-x-longpost-create/references/heading-structure-rules.md` | `prompts/x-longpost-optimize-length.md`、`prompts/x-longpost-output-file.md`、`skills/run-x-longpost-create/SKILL.md` |
| **スタイルゲノム 8レベル（L1〜L8）の詳細** | `references/style-genome.md` | `skills/run-x-longpost-create/SKILL.md`（索引表のみ）、`prompts/x-longpost-apply-style-genome.md`、`prompts/x-longpost-short-post-optimizer.md` §5 Phase 4、`prompts/x-longpost-create-multi-posts.md` §5.3 |
| **AI臭6分類 + 崩し3技法** | `references/anti-ai-writing-guide.md` | `prompts/x-longpost-apply-style-genome.md`、`prompts/x-longpost-optimize-length.md`、`prompts/x-longpost-short-post-optimizer.md`、`prompts/x-longpost-create-multi-posts.md` §5.4、`skills/run-x-longpost-create/references/optimize-length-details.md` §2 |
| **AI文章編集4原則（中村昌弘）** | `skills/run-x-longpost-create/references/optimize-length-details.md` §1 | `prompts/x-longpost-apply-style-genome.md`（①②主担当）、`prompts/x-longpost-optimize-length.md`（③④主担当） |
| **文脈改行のルール・かぎ括弧複数の改行ルール** | `skills/run-x-longpost-create/references/optimize-length-details.md` §3・§4 | `prompts/x-longpost-optimize-length.md` |
| **短文投稿8フォーマット・冒頭フックバリエーション**（型の候補。短文の語り口の §0 より後に使う） | `references/short-post-formats.md` | `prompts/x-longpost-short-post-optimizer.md`、`prompts/x-longpost-create-multi-posts.md` §5.2 |
| **短文（投稿1〜8）の語り口：型にはめない・本人の決定・語尾・改行・5段の流れ・見本の使い方** | `references/short-post-voice.md`（§0 が最優先、§3 改行、§4 段の並び） | `prompts/x-longpost-short-post-optimizer.md` §6.2「改行ルール（両モード共通）」、`prompts/x-longpost-create-multi-posts.md`、`skills/run-x-multipost-create/SKILL.md`、`skills/run-x-shortpost-optimize/SKILL.md`、`skills/run-x-longpost-create/references/writing-guidelines.md` §7 |
| **自然な語り口の原則（言葉はその回に話したことから取る・話していない言葉を足さない）** | `references/natural-voice-principles.md` | `references/short-post-voice.md`、`skills/run-x-multipost-create/SKILL.md`、`skills/run-x-shortpost-optimize/SKILL.md` |
| **語尾と言い回し（長文A/B・投稿9は丁寧体が背骨）** | `references/style-genome.md` 冒頭「語尾と言い回しの正本」 | `prompts/x-longpost-apply-style-genome.md`、`prompts/x-longpost-optimize-length.md`、`prompts/x-longpost-create-multi-posts.md`。判定は `check-recent-style.js` |
| **本人の指示（確定した文体の規則）** | `<出力先>/_style/style-rules-confirmed.json`（無ければ同梱の `assets/style-rules-confirmed.json`） | `check-recent-style.js`、`extract-recent-style.js`、`skills/run-x-longpost-create/SKILL.md` Step 1.5 |
| **1行の字数・塊の作り方・塊と改行の数値の目安（長文Bは `format-blocks.js` が作る）** | `skills/run-x-longpost-create/references/writing-guidelines.md` §7 | `format-blocks.js --check` の表示、`verify-longpost.js` の BR1〜BR7 |
| **届け方の学び・同じ形を続けない（brief・variety・record・snapshot）** | `references/reach-learnings-guide.md`・`references/reach-variety-guide.md` | `reach-learnings.js`、`style-ledger.js`、`skills/run-x-longpost-create/SKILL.md` Step 1.6 |
| **投稿ファイルとしての合否（L・S・BR ほか）** | `scripts/verify-longpost.js` | `skills/run-x-longpost-create/SKILL.md` Step 8、`xl-check.js` |
| **表現バリエーション（接続詞・文末・締め・問いかけ・強調副詞）** | `references/expression-variations.md` | 各 agent の生成フェーズ |
| **ホリゾンタル入口×バーティカル中身・欲求翻訳6カテゴリ・TAMチェック・ネタ性質判定** | `references/horizontal-vertical-guide.md` | `prompts/x-longpost-create-title.md`、`prompts/x-longpost-short-post-optimizer.md` SP-C08 |
| **見出しタイトルの作り方（避けるべき汎用タイトル・目指すべき具体タイトル）** | `skills/run-x-longpost-create/references/heading-title-guide.md` | `skills/run-x-longpost-create/SKILL.md`「見出し作成のガイドライン」 |
| **ワークフロー図のフル版・フロー間対応表** | `skills/run-x-longpost-create/references/workflow-diagrams.md` | `skills/run-x-longpost-create/SKILL.md`（要約図） |
| **リソース一覧（prompts / references / assets / scripts）** | `skills/run-x-longpost-create/references/resource-map.md` | `skills/run-x-longpost-create/SKILL.md`（要約表） |
| **Script と LLM の処理分担マトリクス** | `skills/run-x-longpost-create/references/script-llm-patterns.md` | 各 SKILL.md |
| **入出力パスの env-only 解決順** | `skills/run-x-longpost-create/references/output-config.json`（解く処理は `scripts/lib/xlp-paths.js`） | `scripts/generate-filename.js`、各 SKILL.md「出力設定」 |
| **visual kind・生成/納品寸法・比率・palette・背景規則・横断 text rule** | `skills/run-x-visual-generate/references/visual-spec.json` | `build-visual-prompts.js`、`validate-visual-assets.js`、`lint-thumbnail-prompt.js`、`thumbnail-specs.md` |
| **サムネイルの画風・配色・情報商材的意匠の禁止** | `skills/run-x-visual-generate/references/thumbnail-style-canon.md` | `x-longpost-design-thumbnail-prompt.md`、`thumbnail-specs.md`、`lint-thumbnail-prompt.js` |
| **X投稿に貼る図解サムネイル（x-hook）の版面・問いの札・人物と情報商材的意匠の禁止（HK-C1〜C8・HK-01〜12）** | `skills/run-x-visual-generate/references/x-hook-style-canon.md` | `x-longpost-analyze-visual-structure.md` の hook の節、`x-longpost-design-thumbnail-prompt.md` §11、`build-visual-prompts.js`（HB）、`lint-thumbnail-prompt.js`（HL） |
| **画風の見本画像（線の太さ・塗りの密度・簡略度）** | `assets/reference-images/manifest.json` | 文章の canon が決めるのは色・個数・余白まで。絵でしか渡せない量はここが正本で、`codex exec -i` として生成へ渡る |
| **投稿9｜要約型（400〜499文字）の必須条件** | `prompts/x-longpost-create-multi-posts.md` §5.3.5 / MP-C07 | `skills/run-x-longpost-create/SKILL.md`「絶対遵守ルール」、`skills/run-x-multipost-create/SKILL.md` |
| **賛否・問いかけ短文（問い1〜5）の型・形・賛否の確かめ** | `references/debate-post-formats.md` | `skills/run-x-longpost-create/SKILL.md`、`skills/run-x-longpost-create/references/fast-path.md` §1 段3、`skills/run-x-longpost-create/references/fast-path-roles.md` §5.11。判定は `check-debate.js` と `verify-longpost.js` の Q0〜Q11 |
| **短文投稿最適化の4フェーズ・2つの呼び出しモード** | `prompts/x-longpost-short-post-optimizer.md` | `skills/run-x-shortpost-optimize/SKILL.md`、`skills/run-x-longpost-create/SKILL.md` Phase 3 |
| **絵文字全面禁止** | `scripts/lib/text-rules.js`（共有意味実装） | `check-no-emoji.js` / `validate-title.js` / `validate-headings.js` / `build-visual-prompts.js` が各 CLI 入力境界で検査 |

references の実体は2箇所に分かれる。複数の skill が読む**共有 references**（`style-genome.md` / `short-post-formats.md` / `expression-variations.md` / `anti-ai-writing-guide.md` / `horizontal-vertical-guide.md` / `title-guidelines.md`）は plugin ルートの `references/` にあり、`run-x-longpost-create` だけが読む固有 references は `skills/run-x-longpost-create/references/` にある。scripts / assets の実体は plugin ルート直下の `scripts/` と `assets/` にある（`lint-skill-tree` 第 10 条が `skills/*/scripts/` を `.py` / `.sh` に限るため、Node スクリプトは skill 配下に置けない）。他スキルは同一 plugin 内の相対参照で読む。

---

## 絵文字の定義（判定境界）

「絵文字」とは Unicode プロパティ `\p{Extended_Pictographic}` に該当する文字を指す。この意味実装の正本は `../../scripts/lib/text-rules.js` である。`check-no-emoji.js` はファイル/テキスト全体の検査 CLI、`validate-title.js` と `validate-headings.js` は各タイトル・見出し境界、`build-visual-prompts.js` は構造データの全 string leaf 境界で、同じ共有実装を呼ぶ。

| 判定 | 例 |
|------|-----|
| 絵文字（禁止） | 顔文字類、および U+2705 / U+274C / U+26A0 などの記号系絵文字 |
| 絵文字ではない（使用可） | `✓` `✗` `☆` `→` `▼` `①` `※` |

U+2705 と `✓`（U+2713）は見た目が近いが、Extended_Pictographic に該当するのは前者だけである。成果物全体で迷ったら `check-no-emoji.js` に通す。

**共有意味実装を替えてはならない。** `\p{Extended_Pictographic}` の範囲は処理系とバージョンで変わる。そのため散文の例示から安全性を推測せず、現在の `text-rules.js` を呼ぶ `check-no-emoji.js` の実行結果を正本とする。CLI ごとに別の正規表現を再実装せず、全体走査は `check-no-emoji.js`、個別値はそれぞれの検証 CLI を使う。

---

## 数値契約の機械判定先

下表は人間が要件の意味を素早く読むための索引である。合否は「検証コマンド」列の script と visual-spec.json が判定する。

| 対象 | 正本の値 | 検証コマンド |
|------|----------|-------------|
| 長文投稿 A/B の文字数 | **1800〜2500文字**（空白・改行を除いて数える） | 下書きは `count-chars.js --min 1800 --max 2500`（範囲外で終了コード 1）。投稿ファイルとしての合否は `verify-longpost.js` の L7・L8 |
| 投稿9｜要約型の文字数 | **400〜499文字** | `count-chars.js --min 400 --max 499`。ファイルでは `verify-longpost.js` の S3-9 |
| 賛否・問いかけ短文（問い1〜5）の字数と行 | 1本 **20〜90字**・2〜3行・各行30字以下（`scripts/lib/debate-rules.js` の RANGE） | `check-debate.js --why ... --debate ... --body`。ファイルでは `verify-longpost.js` の Q0〜Q11 |
| 短文投稿（8投稿）の文字数 | **180〜220文字**（約200文字） | `count-chars.js --min 180 --max 220`。ファイルでは `verify-longpost.js` の S3-1〜S3-8 |
| 見出し1（タイトル）の長さ | **50文字以内**（コードポイント数・空白含む） | `validate-title.js --title "..."` |
| タイトルの字数配分 | 入口26〜32字 + 予告8〜18字 | — |
| 見出し2の個数 | **3〜8個**（check ID H5） | `validate-headings.js --file <path> --strict-h2-count`（既定では H5 は警告止まりのため、本 plugin は常に `--strict-h2-count` を付ける） |
| 見出し1と見出し2の間のリード文 | 8行・300文字以内 | `validate-headings.js` |
| 短文（投稿1〜8）の1行 | 1本ずつ1行平均13〜20字（目安15〜17字）、各行30字以下（URL だけの行は除く）。文脈で切り、単語・文節の途中では切らない | `verify-longpost.js` の BR6・BR7 |
| 長文 B の1行の最大幅 | `--max-width` 既定28字（長文Aから `format-blocks.js` が作るときに詰める。書き手は字数を決めない） | 幅は作る処理が守る（`format-blocks.js --check` は塊と1行平均を表示するだけ）。長文Bの1行2文以上と塊は `verify-longpost.js` の BR2・BR5 |
| 長文 A の1行 | 別の字数の目安は置かない（`writing-guidelines.md` §7） | — |
| 絵文字 | **0個**（例外なし） | `check-no-emoji.js --file <path>` |
| 長文 A/B の本文同値 | 長文Aと長文Bの本文が同じ（比べ方の細部は `skills/run-x-longpost-create/references/heading-structure-rules.md` §4.1） | `validate-headings.js --file <path>`（F4） |
| 長文 B の改行 | 非空本文行に2文以上を詰めない（`【…】` 見出し行は対象外） | `validate-headings.js --file <path>`（F5） |
| 長文 B の見出し | `【見出し文言】` の単独1行で、Aの見出し2と文言・順序が一致（先頭タイトル行と本文行は囲まない） | `validate-headings.js --file <path>`（F6） |

---

## 移植時に解消した重複・矛盾

元スキル v3.14.0 からの移植（2026-08-31）と、3.31.0 からの移し直し（2026-11-28）で、値が食い違っていた箇所とその決着。

| # | 矛盾していた箇所 | 元の状態 | 決着 |
|---|-----------------|----------|------|
| 1 | 長文の文字数レンジ | SKILL.md「2000文字以上」/ 実行手順「1800〜2500」/ `optimize-length.md` §4.7 はそれより狭い上限 | 2026-08-31 には `optimize-length.md` の狭い上限を採った。2026-11-28 に本人の決定で **1800〜2500** に統一した。根拠の実測（2026-11-28 23:15:42 JST 測定）: 出力先の 2026-11-19〜2026-12-03 の15本を、空白・改行を除いた字数（`verify-longpost.js` の L7・L8 と同じ数え方）で数えると、長文A/B の最小 2026字・最大 2497字。旧上限を超えたのは15本中11本、2500字超と1800字未満は0本 |
| 2 | 禁止表現リスト | SKILL.md・`create-title.md`・`apply-style-genome.md`・`optimize-length.md` の4箇所に実体が重複 | `references/title-guidelines.md` §3.3 を唯一の正本とし、他は参照のみ |
| 3 | 制約 ID `CONST_007` | 4つの agent が同じ ID を別の意味で使用 | agent 別プレフィックス（`TR-` / `MP-` / `SP-` / `IC-`）で一意化 |
| 4 | 短文投稿エージェント | `create-short-post.md` と `short-post-optimizer.md` が同一責務で並存 | `x-longpost-short-post-optimizer.md` 1本へ統合（§4.5 で2つの呼び出しモードを規定） |
| 5 | 見出し2の個数 | 記述箇所により揺れ | **3〜8個**（判定は `validate-headings.js --strict-h2-count` の check ID H5） |
| 6 | `emoji-selection-guide.md` | v3.3.0 の絵文字全面禁止後も旧名のまま、中身は見出しタイトル作成ガイド | `heading-title-guide.md` へ改名（名実一致） |
| 7 | 出力先の絶対パス | SKILL.md・scripts・旧 prompt 群に vault の実パスが直書き | `skills/run-x-longpost-create/references/output-config.json` へ env-only 解決契約を集約。未解決時は fail-closed |
| 8 | 重複・冗長ファイル | `output-template-legacy.md` / `references/changelog.md` / 作業ログ / `log_usage.js` と `log_usage.mjs` の2重実装 | 2026-08-31 には legacy / changelog / 作業ログを移植しなかった（CHANGELOG.md を v1.0.0 から新規開始）。2026-11-28 の移し直しで、3.31.0 までの変更履歴と作業ログを `references/vault-history/` に分けて残した（読むだけ。新しい変更は CHANGELOG.md に書き、使用記録は `XLP_LOG_FILE` へ書く）。`log_usage.mjs` は ESM 環境向けとして同梱 |

---

## Key Rules

- 規定を追記するときは machine-readable authority にだけ判定値を置き、本ファイルには所在と意味だけを追記する。
- 参照側から正本を指すときは相対リンクを張り、値そのものを再掲しない（再掲すると drift の起点になる）。
- 数値を変更するときは対応する spec/script を先に更新し、その後で本索引の意味説明と parity test を追従させる。
- 散文と判定が食い違った場合は spec/script の判定を実行結果とし、散文側を drift として修正する。
