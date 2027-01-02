# リソースマップ

> **読み込み条件**: スキル実行時に参照するリソースを確認する時
> **責務**: 全リソースのインデックスを提供

---

## ディレクトリ構造

```
x-longpost-creator/                        # plugin ルート
├── prompts/                                # Read 用タスク仕様書
├── references/                            # 共有知識ベース
│   └── vault-history/                     # 移植元（ボルト版）の変更履歴と使用記録の写し（読むだけ）
├── scripts/                               # 決定論的処理と共有 rule component
│   └── lib/                               # 置き場の決め方（xlp-paths.js）・絵文字の判定（text-rules.js）・賛否・問いかけ短文の読み方と判定（debate-rules.js）など
├── assets/                                # テンプレート・本人の指示の初期値・役ごとに読むもの
├── skills/run-x-visual-generate/          # 図解・サムネイル（Phase 4）
│   ├── references/                        # visual-spec + 図解とサムネイルの画風・アイコン語彙・サムネ説明・X投稿に貼る図解サムネイルの決まり（6本）
│   └── examples/                          # 構造データの見本2本（写すのは粒度・枠の数・組の数・吹き出しの使い方だけ）
└── skills/run-x-longpost-create/
    ├── SKILL.md                           # スキル定義（入口。手順の詳細は references/steps.md）
    └── references/                        # 本スキル専用の知識ベース（steps.md・step-gates.md・fast-path.md・fast-path-roles.md・crosslinks-guide.md・post-material-entry.md を含む）
```

出力先は `lib/xlp-paths.js` の outputDir で決める（引数 → `XLP_OUTPUT_DIR` → `${XLP_VAULT_ROOT}/05_Project/X`。どれも決まらなければ推測した場所へ書かずに止める）。手直しの台帳は `<出力先>/_style/`、届け方の学びは `<出力先>/_reach/` に置く。00ネタは引数 → `XLP_NETA_FILE` → [output-config.json](output-config.json) の `paths.netaFile` の順。このファイルで「出力先」と書いた所は、すべてこの outputDir を指す。

使用記録の出力先は `XLP_LOG_FILE` → `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md` の順で解決する。plugin ディレクトリの中には書かない。

visual references は6本で、kind・生成/納品寸法・比率・版面 layout・配色の規則・横断 text rule の機械可読正本は [visual-spec.json](../../run-x-visual-generate/references/visual-spec.json) である。残る5本は図解とサムネイルの画風・アイコン粒度・サムネイル版面の意味と、X投稿に貼る図解サムネイル（x-hook。投稿を開いてもらう入口の絵）の版面と問いの札の決まり（[x-hook-style-canon.md](../../run-x-visual-generate/references/x-hook-style-canon.md)。1.9.0 で足した）を説明する。アイコンの粒度の正本は [assets/reference-images/icon-list.png](../../../assets/reference-images/icon-list.png) の画像である。

---

## prompts/（タスク仕様書・plugin ルート直下）

| ファイル | 責務 | Phase | ワークフロー |
|----------|------|-------|-------------|
| [structure-transcript.md](../../../prompts/x-longpost-structure-transcript.md) | 文字起こし → 構造化メモ | 0 | 文字起こし系（共通前処理） |
| [create-multi-posts.md](../../../prompts/x-longpost-create-multi-posts.md) | 8投稿作成（投稿1〜8は各200文字）・§5.3.5 の投稿9｜要約型（400〜499文字。長文と同時に作るときだけ）。いずれも空白・改行を除いて数える | 1 / 3.4 | 文字起こし→8投稿 / 長文投稿+8投稿 |
| [parse-input.md](../../../prompts/x-longpost-parse-input.md) | 構成要素抽出・キャッチコピー3案 | 1 | 長文投稿 |
| [resolve-contradictions.md](../../../prompts/x-longpost-resolve-contradictions.md) | 矛盾解決 | 1 | 長文投稿 |
| [create-title.md](../../../prompts/x-longpost-create-title.md) | タイトル3案生成・推奨1案を確定（以後この文字列が唯一のタイトル） | **1.5** | 長文投稿 |
| [apply-style-genome.md](../../../prompts/x-longpost-apply-style-genome.md) | スタイル適用（本文生成） | 2 | 長文投稿 |
| [optimize-length.md](../../../prompts/x-longpost-optimize-length.md) | 文章最適化・長文A生成・見出し2作成（タイトルは作らない。長文Bは format-blocks が作る） | 2 | 長文投稿 |
| [split-thread.md](../../../prompts/x-longpost-split-thread.md) | スレッド分割（任意。このプラグインにだけ残している仕様書で、本人が求めた回だけ Step 7 で `# 投稿文（分割）` を `# 投稿文（長文）` の後に足す。手順は [steps.md](steps.md) Step 7、置き場は [output-template.md](../../../assets/output-template.md)） | 3（任意） | 長文投稿 |
| [output-file.md](../../../prompts/x-longpost-output-file.md) | ファイル出力・ハッシュタグ10個 | 3 | 長文投稿 |
| [generate-idea-compass.md](../../../prompts/x-longpost-generate-idea-compass.md) | アイデアコンパス生成 | 3.5 | 長文投稿（出力後処理） |
| [short-post-optimizer.md](../../../prompts/x-longpost-short-post-optimizer.md) | 短文投稿最適化（入力文章→1投稿。独立実行／長文フロー内の2モード） | 1-4 / 3 | 短文投稿最適化 / 長文投稿（オプション） |
| [analyze-visual-structure.md](../../../prompts/x-longpost-analyze-visual-structure.md) | パターンA本文 → `visual-structure.json`（版面 layout・構造型 T1〜T4・サムネ文言・サムネ配色） | **4.1** | 図解・サムネイル |
| [design-diagram-prompt.md](../../../prompts/x-longpost-design-diagram-prompt.md) | 構造データ → 図解の生成プロンプト（STYLE/LAYOUT/CONTENT/TYPOGRAPHY/NEGATIVE の5ブロック） | **4.2** | 図解・サムネイル |
| [design-thumbnail-prompt.md](../../../prompts/x-longpost-design-thumbnail-prompt.md) | 構造データ → 標準4枚のうち X 5:2・note 1280x670 のプロンプト（両サムネイルで STYLE/TYPOGRAPHY/NEGATIVE を共有）。X投稿に貼る図解サムネイルの指示文は build が組み立て、手で書く回だけ §11 を読む | **4.2** | サムネイル |

---

## references/（知識ベース）

| ファイル | 責務 | 読込条件 |
|----------|------|----------|
| [resource-map.yaml](resource-map.yaml) | このフォルダの資料を「いつ開くか」だけにした機械可読の索引。資料を足したら、この表と両方に足す | 資料を足す・名前を変えるとき |
| [fast-path.md](fast-path.md) | 長文投稿 + 8投稿の回と長文だけの回の**主の手順書**（主が決めること・段ごとに回すコマンド・同時に回す所・時間の記録・主が本文を読まない決まり）。役に渡す決まり（§2・§3・§5・§6）は 3.31.0 で [fast-path-roles.md](fast-path-roles.md) へ分けた（番号はそのまま）。規則・終了コードは書かず、[steps.md](steps.md) の各 Step と各正本を指す | 長文投稿 + 8投稿の回・長文だけの回を始めるとき |
| [fast-path-roles.md](fast-path-roles.md) | fast-path の回で役に渡す決まり（速くなる所・§2 見直しの観点 (a)〜(h)・直し方・終わる条件・§3 書き手に渡す資料・§5 依頼文の雛形・§6 役ごとに読むもの）。fast-path.md から逐語で移した節。役ごとに読む節のデータは [role-reading.json](../../../assets/role-reading.json)、雛形と節の切り出しは role-pack.js | 主は段7（§2 の「直し方」「終わる条件」）のとき。役へは role-pack.js の pack と brief で渡す |
| [steps.md](steps.md) | 手順の詳細（ワークフロー・リソース一覧・スタイルゲノム 8レベル・出力形式・実行手順 Step 0〜8・ベストプラクティス）。3.31.0 で SKILL.md から逐語で移した節で、見出しは移す前と同じ。ほかのファイルが「SKILL.md の Step N」「SKILL.md「ベストプラクティス」」と書いている所は、ここの同じ見出しを指す | 長文だけ・8投稿だけ・短文投稿最適化の回を始めるとき・Step の詳細とコマンドの形が要るとき |
| [step-gates.md](step-gates.md) | 各 Step（Step 0〜8）の要点と合否を決めるコマンドの一覧。SKILL.md の本文を行数の上限に収めるため、SKILL.md の「実行手順」から移した（Step 7 の最初の段落だけは SKILL.md に残した）。Step の詳しい手順・終了コードの読み方の正本は steps.md で、食い違ったら steps.md を正とする。見出しは「Step N の要点: …」で steps.md と重ねない。ベストプラクティス（表・禁止表現リスト・見出し作成のガイドライン）は持たず、steps.md「ベストプラクティス」を指す | Step ごとの合否を決めるコマンドを確かめるとき |
| [post-material-entry.md](post-material-entry.md) | 毎朝の分析が書いた post-material.json を、次に書く1本の材料として読む入口（回す段・読む側の決まり6つと rc の表・材料の示し方）。材料は示すだけで、文字起こし・字数・語尾・禁止事項の決まりは上書きしない。学びは ID だけで、当てる学びは steps.md Step 1.6 の brief が決める | 本人が post-material.json のパスを渡した回の、日付を決めた後・書き手を立てる前 |
| [style-genome.md](../../../references/style-genome.md) | 8レベル文体特徴 | 文章生成時（必須） |
| [writing-guidelines.md](writing-guidelines.md) | 文章整形ガイド | 文章整形時（必須） |
| [horizontal-vertical-guide.md](../../../references/horizontal-vertical-guide.md) | ホリゾンタル入口×バーティカル中身の設計原則（正本: 欲求翻訳・TAMチェック・ネタ性質判定・2層設計。投稿1〜8では最初の文を専門語・限定属性で始めないことだけを当て、話していない欲求語は足さない） | タイトル・冒頭・フック・本文構成の作成時（必須） |
| [title-guidelines.md](../../../references/title-guidelines.md) | **タイトルの文言設計の正本**（構文パターンA〜H・共感/結末ワード・心理トリガー・禁止表現・字数配分） | タイトル生成時（Phase 1.5・必須） |
| [heading-structure-rules.md](heading-structure-rules.md) | **見出し構造とA/B表現契約の正本**（R1/R2/R3・4箇所一致・F4本文同値・F5の1行2文禁止・F6のB見出し `【】` 表記・check ID・終了コード・50字ルールの根拠・リライト6手順）。見出しの目的（認知を広げる）と点検の4項目の正本（heading-structure-rules.md §6） | タイトル生成時・長文A/B生成時・ファイル出力時（必須） |
| [short-post-formats.md](../../../references/short-post-formats.md) | 短文投稿8パターン（型の選び方で、表面の書き方は short-post-voice.md。各パターンの冒頭フックと締めの候補は元の投稿の分析として残し、投稿1〜8では使わない。冒頭のフックを当てるのは長文A/Bと投稿9で、steps.md「ベストプラクティス」の表に従う） | 短文投稿生成時（必須） |
| [short-post-voice.md](../../../references/short-post-voice.md) | **短文（投稿1〜8）の語り口の正本**（型にはめない原則と組み立ては short-post-voice.md §0・§4 を読む。ここには写さない。改行は verify の BR6・BR7、語尾と見本の言い回しは check の V1・V2・V3 に対応。長文A/Bと投稿9は対象外） | 短文投稿（投稿1〜8）生成時（必須） |
| [debate-post-formats.md](../../../references/debate-post-formats.md) | **賛否・問いかけ短文（問い1〜5）の正本**（§1 目的といつ作るか・§2 5本の型・§3 賛否の確かめ・§4 形の決まり（字数・行・終わり方）・§5 出力の形（debate.txt・debate-why.txt と出力ファイルの `# 投稿文（賛否・問いかけ）` の節）・§6 検査との対応。ここには写さない。機械で見る部分の判定は scripts/lib/debate-rules.js の1か所） | 長文投稿を作る回（長文だけの回も）に問い1〜5 を書くとき（必須）。fast-path の回は段3で、role-pack.js の debate の pack で渡す |
| [expression-variations.md](../../../references/expression-variations.md) | 表現バリエーション（接続詞・締め・問いかけ。文末は style-genome.md 冒頭の正本。投稿1〜8ではここから言葉を足さず、候補を当てるのは長文A/Bと投稿9） | 短文投稿生成時（必須） |
| [natural-voice-principles.md](../../../references/natural-voice-principles.md) | 自然な語り口の原則（X の投稿1〜8・YouTube 3欄共通。言葉はその回の文字起こしから） | 短文投稿（投稿1〜8）生成時（必須） |
| [anti-ai-writing-guide.md](../../../references/anti-ai-writing-guide.md) | AI臭除去ガイド（6分類+崩し3技法） | 短文投稿生成時・AI臭チェック時（必須） |
| [heading-title-guide.md](heading-title-guide.md) | **見出し2の書き方の実質正本**（絵文字全面禁止・具体化原則・役割名の代表例。H10 が使う一覧の正本は style-profile-lib.js の `NG_ROLE_HEADINGS`） | セクション見出し作成時（必須） |
| [optimize-length-details.md](optimize-length-details.md) | AI編集4原則・AI臭6分類・改行詳細ルール（prompts/x-longpost-optimize-length.md から分離保管） | 文章最適化時（必須） |
| [crosslinks-guide.md](crosslinks-guide.md) | **動画とホームページへの案内の正本**（なぜ入れるか・長文の冒頭と一番最後・投稿9の置き場所と形・案内文の書き方・見直しで見ること・URL の取り方と設定・どの段で何をするか） | 長文A・投稿9を書くとき（役には role-reading.json の節が渡る）・案内の設定を変えるとき |
| [reach-learnings-guide.md](../../../references/reach-learnings-guide.md) | **届け方の学びの使い方の正本**（仕組みの全体・brief の読み方・書き出し・段の並び・終わり方の3か所への当て方・当てない場合・record の書き方・状態の移り方・限界。学びは言葉を替えず、優先は「文字起こしの中身 > 本人の声 > 学び」） | steps.md Step 1.6 と Step 8 の record のとき（必須） |
| [reach-variety-guide.md](../../../references/reach-variety-guide.md) | **毎回同じと思わせない点検の使い方の正本**（`reach-learnings.js variety` の WARN の読み方・直してよい所は入り方・1行目の最初の言葉・締めの言い方だけ・直さないときの書き残し方・判定の粗さ） | steps.md Step 8 で verify と check が0になった後、置く前（必須） |
| [workflow-diagrams.md](workflow-diagrams.md) | ワークフロー図のフル版・フロー間対応表 | フロー全体像の確認時 |
| [script-llm-patterns.md](script-llm-patterns.md) | スクリプト/LLM分担 | 処理設計時 |
| [output-config.json](output-config.json) | 入出力パスの正本（`paths.outputDir`・`paths.netaFile`・`paths.obsidianTemplate` などを `${XLP_VAULT_ROOT}` 付きで持つ。解くのは lib/xlp-paths.js） | パス解決時（必須） |
| [changelog.md](../../../references/vault-history/changelog.md) | 移植元（ボルト版）の変更履歴の写し（このプラグインの変更履歴は CHANGELOG.md） | 変更経緯の確認時 |
| [LOGS.md](../../../references/vault-history/LOGS.md) | 移植元（ボルト版）の使用記録の写し（新しい使用記録は `XLP_LOG_FILE` に書く） | 過去の実行の確認時 |
| [resource-map.md](resource-map.md) | リソース一覧 | 参照確認時 |

---

## assets/（テンプレート・plugin ルート直下）

| ファイル | 責務 | 読込条件 |
|----------|------|----------|
| [output-template.md](../../../assets/output-template.md) | 出力ファイルテンプレート（実運用標準形・TEMPLATE-START/ENDマーカー間を展開） | ファイル出力時 |
| [style-rules-confirmed.json](../../../assets/style-rules-confirmed.json) | 本人が言葉で指示した語尾と言い回しの決まり（規則の3層の一番上）の**同梱の初期値**。読むのは `<出力先>/_style/style-rules-confirmed.json` があればそれ、無ければこの同梱品（lib/xlp-paths.js の styleRulesPath）。本人が認めた指示は `<出力先>/_style/` 側に足し、同梱品には足さない。測った数より優先する | 文章を書く前（必須）・check-recent-style.js の C（FAIL）の判定元 |
| [crosslinks.json](../../../assets/crosslinks.json) | 動画と問い合わせ先への案内の設定の**同梱の初期値**（使わない）。本人の値は `<出力先>/_style/crosslinks.json` に置き、あればそれだけを読む（lib/xlp-paths.js の crosslinksPath。[crosslinks-guide.md](crosslinks-guide.md) §6） | prep.js・check-crosslinks.js が読む |
| [role-reading.json](../../../assets/role-reading.json) | 役ごとに読むものの正本（fast-path-roles.md §6 はここを指すだけ。役ごとに読むファイルと見出し・字数の上限・§5 の雛形の穴）。中身は正本から逐語で切り出すので、ここには規則を書かない。ここに挙がった見出しを正本の側で変えるときは一緒に直す（見出しが無い・2回以上あると role-pack.js が rc=2） | role-pack.js を回すとき・SKILL.md・steps.md・fast-path-roles.md などの見出しを変えるとき |

### 生成物と手直しの台帳（assets の外）

| 置き場 | 中身 | 作る・読む |
|--------|------|-----------|
| `os.tmpdir()/xlp-style/profile-<日付>.json` | extract のプロファイル（writer_brief と、検査用の数）。assets には書かない | extract-recent-style.js が毎回作る。書き手はレポート冒頭【書き手へ渡す材料】を読む |
| `<出力先>/_style/style-rules-confirmed.json` | 本人の指示（あればこちらを読む。本人が認めた向きを足す先） | 下の「手直しの台帳の流れ」の5で足す。このファイルが無いあいだは同梱の assets/style-rules-confirmed.json を読む（まだ無いときは同梱の初期値を写してから足す） |
| `<出力先>/_style/crosslinks.json` | 動画と問い合わせ先への案内の設定と、本人の指示の言葉（`source`） | 人が書く。prep.js と check-crosslinks.js が読む。このファイルが無いあいだは案内を入れない（[crosslinks-guide.md](crosslinks-guide.md) §6） |
| `<出力先>/_style/drafts/<投稿日>.json` | AIの初校 | style-ledger.js snapshot が、Step 8 の後に出力先へ置いたファイルで作る（上書き。[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5「置く」） |
| `<出力先>/_style/ledger.json` | 本人の手直しの対（台帳） | style-ledger.js collect が足す（extract が先に呼ぶ）。extract・check が読む。2日以上出た向きは check の L（WARN）。流れは下の「手直しの台帳の流れ」 |
| `<出力先>/_reach/learnings.json` | 届け方の学びの正本（x-reach-learnings/1。学びごとの強さ・状態） | reach-learnings.js promote が分析の写しから更新する。brief と record が読む（[reach-learnings-guide.md](../../../references/reach-learnings-guide.md) §1） |
| `<出力先>/_reach/applied/<投稿日>.json` | 当てた記録（x-reach-applied/1。applied・skipped と理由・投稿ごとの検出・置いた時点の重なり `variety`。`variety` は次の measure が読まず、人が後で見返すため） | reach-learnings.js record が、Step 8 の後に出力先へ置いたファイルで作る（同じ投稿日は上書き。[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5「置く」の4） |
| `<出力先>/_reach/runs/<投稿日>.json` | fast-path の回の段ごとの時間（作業フォルダの times.txt の中身と、place.js の段ごとの ms）と、見直し役ごとの採った指摘の数 `review`（times.txt と同じフォルダの assemble.json と apply-*.json から数える。数え方は place.js の冒頭）。作業フォルダは数日で消えるので、次の回と比べる基準をここに残す | place.js `--run-log` が、それまでの段がすべて rc 0 のときに書く（.md にしない。同じ名前で place.js の形でない先客がいれば `<投稿日>.place.json`）。途中の段で止まった回（`--dry-run` を除く）は `<投稿日>.stopped.json`（times.txt の中身・止めた段・理由・そこまでの段ごとの ms）。ほかのスクリプトは読まない |
| `<分析フォルダ>/data/reach-learnings.json` | 分析ごとの学びの写し（measure の結果。分析フォルダは measure の `--data`・`--out` で渡す） | reach-learnings.js measure が作り、promote が正本へ移す |

---

## scripts/（決定論的処理）

コマンドは `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/<名前>.js` の形で回す。

| ファイル | 責務 | 入力 | 出力形式 |
|----------|------|------|----------|
| [calculate-next-date.js](../../../scripts/calculate-next-date.js) | 次の投稿日計算 | 00ネタファイルパス | JSON |
| [generate-filename.js](../../../scripts/generate-filename.js) | ファイル名生成（タイトル50文字超はfail-closed） | 日付、タイトル | JSON |
| [validate-title.js](../../../scripts/validate-title.js) | タイトル絶対ルール検証（50文字・非空・単一行・絵文字・禁止表現・ファイル名安全） | タイトル | JSON |
| [validate-headings.js](../../../scripts/validate-headings.js) | 見出し構造の絶対ルール検証（H1〜H11。見出し1の50文字 H3・見出し2の存在 H4・個数3〜8個 H5（既定は警告。このスキルでは `--strict-h2-count` を必ず付けて FAIL にする）・タイトル一致 H8・見出し2の長さ12〜28字 H9・役割名NG H10・予備知識が要る語 H11（警告。終了コードを変えない））と、タイトル4箇所一致 F1〜F3・A/B本文同値 F4・B本文の1行2文禁止 F5・B見出しの `【】` 表記 F6。区切り線の閉じは見ない: [heading-structure-rules.md](heading-structure-rules.md) §3.3 | 本文（`--text` は `# タイトル` 行を含むパターンA全文＋`--title` 必須）またはファイルパス | JSON |
| [count-chars.js](../../../scripts/count-chars.js) | 文字数カウント・検証（空白・改行を除いた文字数で判定。長文A/Bは `--min 1800 --max 2500`、投稿9は `--min 400 --max 499`） | `--text` または `--file`。`--min` `--max` は必須で既定値なし（未指定は終了コード2）。範囲外は終了コード1で、`validation.isValid` も false | JSON |
| [update-neta-file.js](../../../scripts/update-neta-file.js) | 00ネタファイル更新 | ファイルパス | JSON |
| [expand-template.js](../../../scripts/expand-template.js) | テンプレート展開 | テンプレート、変数 | テキスト |
| [check-no-emoji.js](../../../scripts/check-no-emoji.js) | 絵文字ゼロ検証（判定は scripts/lib/text-rules.js の1か所） | ファイルパスまたはテキスト | JSON |
| [format-blocks.js](../../../scripts/format-blocks.js) | 改行と塊の整形（短文の1行2文を分割 / 長文BをAから生成） | ファイルパス（`--check` で測定のみ） | ファイル更新・JSON |
| [verify-longpost.js](../../../scripts/verify-longpost.js) | 完成ファイル1本の最終検証（終了コードの読み方と `--long-only` で外す項目は [steps.md](steps.md) Step 8 のコマンドの注記。短文の改行は BR6 = 投稿1〜8の1行平均13〜20字・BR7 = 1行30字以下でURLだけの行を除く。正本は [short-post-voice.md](../../../references/short-post-voice.md) §3。問い1〜5 の節は Q0〜Q11（Q10・Q11 は WARN。`--long-only` でも見る。節が無い前のファイルは「INFO Q0-賛否の節」の1行だけで合否は変わらない。判定は lib/debate-rules.js、対応の正本は [debate-post-formats.md](../../../references/debate-post-formats.md) §6）） | ファイルパス | レポート |
| [xl-check.js](../../../scripts/xl-check.js) | Step 8 のまとめ検査。verify-longpost・check-recent-style・validate-headings・check-no-emoji・reach-learnings variety・format-blocks --check を同時に回し、投稿9の字数は verify の S3-9 の行から読む。中では各スクリプトを呼ぶだけで判定は変えない。合否は verify FAIL 0（問い1〜5 の Q0〜Q9 も入る）・check FAIL 0 と投稿1〜8 の V3 の WARN 0・見出し・絵文字・投稿9 400〜499字（`--long-only` では対象外）・`--crosslinks` を渡した回は check-crosslinks の FAIL 0。check のほかの WARN（P・R・L・E・K・Y・X）・variety の WARN・塊の目安外れは notes と highlights に載せるだけ。0=全部合格 / 1=不合格あり / 2=回せなかった（2 が優先。回している間にファイルの sha256 が変わったとき・`--out` が .md のときも 2）。各レポートは os.tmpdir() の下に書き、`_style`・`_reach` には書かない | ファイルパス（日付入りのファイル名）・`[--crosslinks <作業フォルダの crosslinks.json か文字起こし>]`（渡した回だけ check-crosslinks も回す） | まとめ JSON（`highlights`・`values_line`（見直し役の依頼文に貼る1行。判定には使わない。投稿1〜8 の後に問い1〜5 の字数「賛否短文 1=N字・…」か「賛否短文 節なし」、`--crosslinks` の回はその後に check-crosslinks の件数。書式は xl-check.js の冒頭）と各検査の `status`・`counts`・`items`・`notes`） |
| [check-debate.js](../../../scripts/check-debate.js) | 賛否・問いかけ短文（問い1〜5）の賛否の確かめ（作業フォルダの debate-why.txt）を見る: W1 5行で問い1〜5 の順・W2 「問いN 賛成: … / 反対: …」か「答えA / 答えB」の形・W3 返信が空でない・W4 2つが同じでない・W5 「特にない」などだけの返信が無い（ここまで FAIL）・W6 返信が8字未満（WARN）。`--debate` で debate.txt の形（W0）、`--body` でさらに verify-longpost の Q1〜Q10 と同じ判定（書き手が組み立ての前に回す。Q11 は比べる本文が無いので見ない）。賛否が本当に分かれているかの中身は見ない（段7 の見直し役が見る）。判定は lib/debate-rules.js。assemble.js は `--body` を付けずに回し、0 以外なら2で止める。0=FAIL なし / 1=FAIL あり / 2=回せなかった | `--why <debate-why.txt> [--debate <debate.txt> [--body]] [--out <レポート>]` / `selftest` | レポート（1項目1行の PASS・FAIL・WARN と末尾の「FAIL件数: N / WARN件数: M」。2 のときは「回せなかった（終了コード2）: …」） |
| [check-crosslinks.js](../../../scripts/check-crosslinks.js) | 動画と問い合わせ先への案内が、長文A/B の冒頭と一番最後・投稿9の最後にあるかを見る（C1〜C8）。URL が無い回は「省いた」とし、不合格にしない。xl-check の `--crosslinks <作業フォルダの crosslinks.json か文字起こし>` から呼ばれ、渡さない回は動かない。0=合格・省いた / 1=FAIL / 2=引数の誤り・読めない | `links --transcript [--date]` / `--file` と `--links` か `--transcript` / `selftest` |
| [assemble.js](../../../scripts/assemble.js) | fast-path の段5+6。作業フォルダの .txt からファイルを組み立て、この順に回す: check-debate（debate-why.txt と debate.txt。rc 0 以外は1も含めて2で止め、組み立てない）→ generate-filename（rc 0 以外とタイトル50字超は止める）→ expand-template `--json`（missingVars が空でなければ止める。問い1〜5 は `{{投稿文_賛否}}` で `# 投稿文（長文）` の後の `# 投稿文（賛否・問いかけ）` の節に入る。Step 7.6）→ `--output` → 投稿9を投稿8の後へ・アイデアコンパスを `# Idea Compass` の下へ（Step 7.4・7.5）→ format-blocks（Step 7.8。長文Bを長文Aから作る）→ validate-headings（rc 0・1 は先へ。合否は xl-check が持つ）→ xl-check。既存のスクリプトを呼ぶだけで、判定も字数も持たない。出力先には書かない。0=xl-check rc 0 / 1=xl-check rc 1（作業ファイルは残す）/ 2=入力が無い・区切りが欠けた・debate.txt の形の誤り（lib/debate-rules.js の shapeErrors）・check-debate が rc 0 でない・missingVars が空でない・回せなかった・xl-check rc 2。作業ファイルが前回の assemble.json の sha256 と違う（手で直した）ときは上書きせず 2（`--overwrite` で上書き）。作業フォルダがボルトの中なら 2 | `--work <作業フォルダ> --date <YYYY-MM-DD> [--long-only] [--out <まとめ.json>] [--overwrite]` / `selftest [--keep]`。入力は作業フォルダ直下の long-a.txt（区切り行 `=== タイトル ===`・`=== キャッチコピー ===`・`=== 長文A ===`・`=== 見出しの点検 ===`）・posts-<N>-<M>.txt（投稿1〜8を欠けも重なりもなく覆う）・post9.txt・ic.txt・tags.txt・memo.txt・transcript.txt（文字起こしが無い回は空のファイル）・debate.txt・debate-why.txt（形は [debate-post-formats.md](../../../references/debate-post-formats.md) §5。debate-why.txt はファイルに入れない）。`--long-only` は posts と post9 を読まない（debate.txt と debate-why.txt は読む）。crosslinks.json（prep.js が書いた回だけある）があれば xl-check に渡す | 作業ファイル（出力先に置くのと同じ名前）・vars.json・expand-meta.json・xl-check.json・assemble.json（各段の rc・字数）・assemble-logs/（check-debate.txt を含む）・brief-vars-rv.json（xl-check が rc 0 か 1 のとき、brief-vars.json に xl-check の値を足して書く。brief-vars.json が無い回は書かず、理由を assemble.json に残す。書式は assemble.js の冒頭） |
| [apply-review.js](../../../scripts/apply-review.js) | fast-path の段2（quotes: 構造化メモの控えの phrases・scenes・steps が文字起こしの原文どおりかを照らす。notspoken は照らさない）と段7（target: 見直す本文を作業ファイルから切り出す。`# 投稿文（賛否・問いかけ）` の節があれば問い1〜5 も切り出す。list・apply: 指摘の一覧と当てる。問い1〜5 は節名「問いN」で当てる）。見直しの指摘（fast-path-roles.md §2「指摘の書き方」の1件1行・5列）を作業ファイルへ当て、長文Bの作り直しと xl-check まで回す（作業フォルダに crosslinks.json があれば xl-check に渡す）。どれを採るかは決めない（`--take` で主が選ぶ）。直す前がその節の中にちょうど1回あるときだけ置き換え、0回・2回以上・根拠が空などは当てずに理由を付けて返す（近い所を探して当てない）。長文B とタイトルの節には当てない。長文Aを1件でも直したら format-blocks で長文Bを作り直し `post9_recheck_b` を付ける。1件でも当てたら最後に xl-check。`--transcript` があれば根拠の引用が文字起こしに一字一句あるかを確かめる（当てる・当てないは変えない）。判定は持たない。apply: 0=採った指摘を全部当て xl-check も rc 0 / 1=当てられなかった指摘がある・xl-check rc 1 / 2=引数の誤り・読めない・format-blocks か xl-check が回せなかった・前の回の rv2 の写し（rv2-target.txt・rv2-transcript.txt）を消せなかった（1 より優先。区別は結果 JSON の `rc_reasons`。写しを消せなかった回は `rv2_remove_failed:<名前>:<code>`）。list・merge: 0=できた / 2=引数の誤り・読めない。target: 0=書いた / 2=引数の誤り・読めない・切り出せない節がある（何も書かない）。quotes: 0=全部当たった・`--drop` で外し終えた・文字起こしが空で照らさなかった / 1=当たらない行がある / 2=引数の誤り・読めない。selftest: 0=全部通った / 1=落ちたものがある | `list --fixes <a.txt>[,…] [--file <作業ファイル>] [--transcript <transcript.txt>] [--out <list.json>]`（`--transcript` は `--file` と一緒に。番号ごとの `unverified_quotes` と `unverified_count` が付く）/ `target --file <作業ファイル> --out <rv-target.txt か rv3-target.txt> [--long-only]` / `target --file <作業ファイル> --out <rv2-target.txt> --zero-round --transcript <transcript.txt> --transcript-out <rv2-transcript.txt> [--long-only]`（1回目が0件の回の2回目）/ `quotes --work <作業フォルダ> --out <quotes.json> [--drop]` / `merge --fixes <a.txt>,<b.txt>[,…] --out <merged.txt>` / `apply --file <作業ファイル> --fixes <…> --take <番号,…> [--transcript <transcript.txt>] [--out <結果.json>] [--outdir <dir>] [--long-only] [--dry-run]` / `selftest [--out <selftest.json>]`。list と apply には同じ `--fixes` を同じ順で渡す（番号は通し）。引数と形の詳細は apply-review.js の冒頭 | 結果 JSON（`outputs.rv2_removed` は消した前の回の写し、`outputs.rv2_transcript_whole` は当たる行が無い回に rv2-transcript.txt へ文字起こしの全文を書いた印）・adopted.txt・rv2-target.txt・rv2-transcript.txt・apply-review.xl-check.json・brief-vars-rv.json の `xl_values`（apply が直した後の値に書き換える）・target の rv-target.txt・rv3-target.txt・quotes の quotes.json（.md は書かない） |
| [place.js](../../../scripts/place.js) | fast-path の段8。Step 8 の後の「置く」（[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5）をこの順に回し、最初に rc が0でなかった段で止める: same_date（出力先の直下と 旧/ 直下に同じ日付の版が無いか。同じ名前で md5 が違えば `--overwrite-md5` がその md5 のときだけ上書き）→ record_check（ID の漏れ・二重を出力先に書く前に一時フォルダで）→ copy → md5 → verify（写した先で）→ style-ledger snapshot → reach-learnings record → update-neta-file → archive（`--archive`）→ run_log（`--run-log`）。md5 か verify で止まったら、この回に写した分を戻す。archive は基準日（作業ファイル名の日付。回した日でない）の14日前より前の投稿を `<出力先>/旧/` 直下へ renameSync で移す（14日前ちょうど・基準日より後の予約・暦に無い日付・0000-00-00 のネタ一覧・日付の無いファイル・フォルダは残す。旧/ に同じ名前があれば移さず報告。パスつきリンクは報告だけで書き換えない）。判定は持たない（log_usage.js は `--log-usage` のときだけ呼ぶ）。0=全段 rc 0 / 1=verify が rc 1 / 2=引数の誤り・同じ日付の別の版がある・段が回せなかった（record の ID の漏れ・二重も 2。作業ファイルが出力先の中でも 2） | `--work-file <作業ファイル> --applied <ID,…> --skipped "<ID>:<理由>;…" [--long-only] [--archive] [--run-log <times.txt>] [--out <まとめ.json>] [--dry-run] [--no-record] [--overwrite-md5 <md5>] [--x-dir <出力先>] [--neta-file <00ネタ>] [--link-root <リンクを探す根>] [--log-usage]` / `selftest`。`--x-dir` を省くと出力先（lib/xlp-paths.js の outputDir）。`--log-usage` は最後に log_usage.js を1回呼び、`--notes` に回の要約1行（投稿日・終了コード・止めた段・見直しの数）を残す（止まった回は failure と止めた段。`--dry-run` では呼ばない。付けないときも、まとめ JSON の `log_usage.argv` にそのまま回せるコマンドが入る）。`--no-record`（brief が rc 1 の回・「自分の表現」と「当てる」がどちらも無しの回）は `--applied`・`--skipped` と一緒に使えない。fast-path の回は `--applied`・`--skipped` の代わりに `--learn-dir <作業フォルダ>`（learn-long-a.txt・learn-posts-N-M.txt・learn-post9.txt を読む。`--applied`・`--skipped`・`--no-record` とは一緒に使えない。形の崩れた行・書き手の間で当てたと外したが分かれた ID・learn ファイルが無いときは何も書かずに 2。読み方は place.js の冒頭）。`--dry-run` は出力先・旧/・_style・_reach・00ネタに何も書かない | まとめ JSON（`--out` と一時フォルダの summary.json。止まったときも書く。`--learn-dir` の回は `learn` も入る）・`<出力先>/_reach/runs/<投稿日>.json`（`review` 入り）・止まった回の `<出力先>/_reach/runs/<投稿日>.stopped.json` |
| [role-pack.js](../../../scripts/role-pack.js) | 役ごとに読む節を、正本から逐語で切り出して1本の .txt にする（pack）。§5 の依頼文の雛形を見出しで切り出し、穴を埋める（brief）。どの節を読むかの正本は [role-reading.json](../../../assets/role-reading.json)、雛形の正本は fast-path-roles.md §5。中身の良し悪しは判定しない。役は style memo long-a themes debate posts post9 compass rv-match rv-reader rv2 rv3（12役とも fast-path-roles.md §5 に雛形があり、どの役でも brief が回る。3.31.0 でハッシュタグの役を compass にまとめた。1.10.0 で賛否・問いかけ短文の役 debate（§5.11）を足した）。0=できた（上限超えなどの WARN も 0。見直し役が読む切り出しに target の控えが無く、新しさを確かめていない WARN も 0。どちらも結果 JSON に書く）/ 2=見出しが無い・2回以上ある・穴が埋まらない・引数の誤り・読めない・書けない・selftest の検査が1つでも通らない・brief で見直し役が読む切り出しが無い（rv-target.txt・rv3-target.txt は、target の控え（〔切り出し〕.src.json）の後に作業ファイルが変わったときも。rv2-target.txt は無いときだけ） | `pack --role <役> --out <pack-役.txt> [--formats 1,3,5,7] [--json <結果.json>]` / `brief --role <役> --vars <vars.json> --out <brief-役.txt> [--formats 1,3,5,7] [--pack <pack-役.txt>] [--json <結果.json>]` / `list [--json <結果.json>]` / `selftest [--json <結果.json>]`。共通 `--skill-dir <スキルのフォルダ>`・`--config <role-reading.json>` | pack・brief の .txt・結果 JSON（.md は書かない。置き先のフォルダが無ければ 2） |
| [prep.js](../../../scripts/prep.js) | fast-path の段1・段2 の決まった手順を1本で回す: calculate-next-date（`--date` のときは回さない）→ 作業フォルダを用意 → transcript.txt（文字起こしを1バイトも変えずに写す。`--no-transcript` は空のファイル）→ times.txt に「段1」「段2」の行 → extract-recent-style と reach-learnings brief を同時に → materials.txt（style-report.txt の【書き手へ渡す材料】・空行・reach-brief.txt の前置き（先頭の行から「前回の測定（」の直前まで）・「自分の表現」「当てる」「前回までと変える所」の3節。どれも逐語で切り出し、書いた後に読み直して1字も違わないことを確かめる。brief が rc 1 の回は前置きと3節の代わりに「【届け方の学び】この回は無し…」の1行）→ brief-vars.json → role-pack brief の memo・style・long-a・themes・debate を同時に（`--long-only` は themes を作らない。debate は作る）。判定は持たない。段8の place に付けるもの（`--learn-dir` か `--no-record`）は fast-path §1 段8 の文をそのまま当てて prep.json の `learnings.place_flag` に書く（決まらないときは null と WARN）。0=できた（brief の rc 1 も 0）/ 2=引数の誤り・子が 0 以外（brief の 1 を除く）・見出しが無い・2回ある・前の回の出力がある（`--overwrite` で上書き）・読めない・書けない・出力先か00ネタが決まらない（1 は使わない）。作業フォルダがボルトの中・スキルのフォルダの中なら 2 | `(--transcript <文字起こし> \| --no-transcript) [--work <作業フォルダ>] [--date <YYYY-MM-DD>] [--long-only] [--out <prep.json>] [--overwrite] [--neta-file <00ネタ>] [--x-dir <出力先>] [--no-collect] [--skill-dir <スキルのフォルダ>]` / `selftest [--keep]`。`--work` を省くと os.tmpdir() の下に新しく作る。引数の詳細は prep.js の冒頭 | 作業フォルダに transcript.txt・times.txt・materials.txt・brief-vars.json・prep.json（`stopped_at`・`reason`・子ごとの rc と時間・`learnings`・`materials.parts`・`briefs`・`warn`）・crosslinks.json（案内の設定がある回だけ。その回は materials.txt の最後に【動画とホームページへの案内】も付く。正本は [crosslinks-guide.md](crosslinks-guide.md)）・logs/（子の標準出力と標準エラー）。子が style-report.txt・reach-brief.txt・brief-〔役〕.txt と .result.json・pack-〔役〕.txt を書く（.md は書かない） |
| [extract-recent-style.js](../../../scripts/extract-recent-style.js) | 直近3日分（1日1本なので3本。声は投稿日が先の回の文字起こしも読む）の声・投稿と手直しの台帳から【書き手へ渡す材料】を作る（Step 1.5・毎回。先に台帳の collect が走る。`--no-collect` で止める） | 対象日（`--exclude-date`）・`--report` | レポート（冒頭が【書き手へ渡す材料】）＋プロファイル JSON（os.tmpdir() 側） |
| [check-recent-style.js](../../../scripts/check-recent-style.js) | 投稿の語尾と言い回しを本人の指示・本人の声・台帳に照らす | `--file` / `--text <txt>` / `--before <再編集前の写し>` と `--out` | レポート |
| [style-profile-lib.js](../../../scripts/style-profile-lib.js) | extract と check が共有する語尾の数え方・プロファイル作成・投稿の本文の取り出し（`extractParts`。閉じていない塊は本文にしない: `firstFenceBody`）。区切り線の取り出し（`fenceBlocks`。後ろの区切り線まで飲み込んだ塊と、次の節の見出しを飲み込んだ塊に `unclosed`）は format-blocks・verify-longpost・check-recent-style（G4）が使う。ほかに節の切り出し（`sections`）・見出しの判定（`aHeadingOf` / `toBHeading` / `isBHeadingLine` / `aH2Texts` / `bHeadingTexts`）・塊の数え方（`blockMetrics`。format-blocks の報告の数と verify-longpost の BR が使う）・引数の取り出し（`opt`）。validate-headings が lib から使うのは見出しの4関数（`aHeadingOf` / `isBHeadingLine` / `aH2Texts` / `bHeadingTexts`）と、役割名の一覧（`NG_ROLE_HEADINGS`。H10 が完全一致で使う）・予備知識が要る語を拾う `findJargon`（一覧と言い換えの例は `JARGON_TERMS`。H11 が使う）・投稿の本文の取り出し（`extractParts`。`--file` のときタイトルの節とキャッチコピーの節を H11 に渡す）だけで、区切り線は自前の `extractCodeBlockAfter` で取り出し、引数も自前で読む（閉じを見ないことは [heading-structure-rules.md](heading-structure-rules.md) §3.3）。各関数の挙動はスクリプト内のコメントが正本（直接は実行しない） | - | - |
| [style-ledger.js](../../../scripts/style-ledger.js) | 本人の手直しの台帳（`snapshot --file` / `collect [--file]` / `import --in` / `candidates --out`） | サブコマンドと引数 | 台帳 JSON・初校 JSON・向きの一覧 |
| [reach-learnings.js](../../../scripts/reach-learnings.js) | 届け方の学び（書き出し・段の並び・終わり方）の測定・正本の更新・書き手への brief・下書きが前回までと重なる所の点検・当てた記録（`measure` / `promote` / `brief --out` / `variety --file [--out] [--date] [--dir]` / `record --file --applied --skipped` / `selftest`）。終了コードは 0=成功 / 1=対象が無い / 2=引数の誤り・出力先が決まらない・入力が壊れている・記録の漏れ / 3=想定外の失敗。`variety` は WARN があっても0（止めない。1=投稿が見つからない / 2=`--file`・下書きが無い、投稿日が分からない） | サブコマンドと引数 | 学びの正本 JSON・当てた記録 JSON・brief のテキスト |
| [read-post-material.js](../../../scripts/read-post-material.js) | 本人が渡した post-material.json（schema `post-material/1`）を読む側の決まりで確かめ、X の欄の材料を返す（手順の正本は [post-material-entry.md](post-material-entry.md)）。schema 違い・auto_post が false でない・形の崩れ・ファイルでない（フォルダなど）は読まずに止める（先頭の BOM は外して読む）。作る回の日付より3日を超えて古ければ stale と notice を、作る回の日付より後なら future と notice を付ける（どちらも止めない）。X の state が完了でない日は idea を null にし、unavailable・notice と読んだ日の欄を返す（idea の中の形は確かめない）。learning_ids は reach-learnings.js のカタログに在るかを照らすだけで、学びの中身は返さない。YouTube の欄は読まない。材料の良し悪しは決めない。0=材料がある / 1=この日の X の材料は無い（state が完了でない・idea が null）/ 2=読まずに止めた・引数の誤り（`--out` が .json でないとき・`--file` と同じパスのときも）/ 3=想定外 | `--file <post-material.json> --date <作る回の日付 YYYY-MM-DD> [--max-age-days 3] [--out <結果.json>]` | 結果 JSON（stdout と `--out`。`--out` の置き先のフォルダが無ければ作る。rc 0・1 は `ok`・`reason`・`file`・`schema`・`day`・`date`・`age_days`・`max_age_days`・`stale`・`future`・`x_state`・`idea`・`learning_ids`（known・unknown）・`unavailable`・`notice`。止めた回は `ok`・`reason`・`detail` と、そこまでに読めた `file`・`schema`・`day`。rc 2 の `file-not-found`・`not-a-file`・`invalid-json`・`schema-mismatch`・`auto-post-not-false`・`bad-shape` は stdout と `--out` の JSON に出る。`bad-args` と rc 3 の `unexpected` は stderr の JSON（`ok`・`reason`・`detail`）だけに出て、`--out` には書かない） |
| [lib/xlp-paths.js](../../../scripts/lib/xlp-paths.js) | 置き場の決め方の1か所（出力先・`_style/`・`_reach/`・00ネタ・本人の指示の読み先・ボルトの中かどうか）。決まらないときは推測せず XlpPathError で止める。値の正本は [output-config.json](output-config.json) | 引数と env（`XLP_OUTPUT_DIR`・`XLP_VAULT_ROOT`・`XLP_NETA_FILE`） | パス（`--print` で JSON。0=出力先が決まった / 1=決まらない / 2=引数の誤り） |
| [lib/debate-rules.js](../../../scripts/lib/debate-rules.js) | 賛否・問いかけ短文（問い1〜5）の読み方（`parseDebate`）と、機械で見る決まりの判定の1か所（形 `shapeErrors` = verify の Q0 と assemble の止め・本文 `bodyChecks` = verify の Q1〜Q11・賛否の確かめ `whyChecks` = check-debate の W1〜W6）。使うのは assemble・check-debate・verify-longpost・style-profile-lib・apply-review。決まりの正本は [debate-post-formats.md](../../../references/debate-post-formats.md)（ここは §6 で「スクリプトが見る」とした部分だけ。直接は実行しない） | - | - |
| [log_usage.js](../../../scripts/log_usage.js) | 使用記録（`XLP_LOG_FILE` → `${XLP_OUTPUT_DIR}/x-longpost-usage-log.md` に追記。どちらも無ければ書かずに SKIP。fast-path の回は place.js の `--log-usage` が最後に1回呼ぶ。付けない回は別に回す。まとめ JSON の `log_usage.argv` をそのまま回してよい。段ごとの時間は place.js `--run-log` の `<出力先>/_reach/runs/`） | 結果、Phase | ログ追記 |
| [log_usage.mjs](../../../scripts/log_usage.mjs) | 使用記録（ESM 版・`log_usage.js` と等価） | 結果、Phase | ログ追記 |
| [build-visual-prompts.js](../../../scripts/build-visual-prompts.js) | 構造データの制約検証と meta 生成。`--write-diagram-prompt` のときは図解の `diagram.prompt.txt` も構造データから組み立てて照らす。X投稿に貼る図解サムネイルの `x-hook.prompt.txt` は既定で構造データの `hook` から組み立てて照らす（HB-01〜HB-11。手で書いた本文を残す回は `--keep-hook-prompt`。検査の ID の正本は [x-longpost-analyze-visual-structure.md](../../../prompts/x-longpost-analyze-visual-structure.md) と [x-longpost-design-diagram-prompt.md](../../../prompts/x-longpost-design-diagram-prompt.md) の §4、値の正本は visual-spec.json） | `visual-structure.json` | JSON + `{kind}.meta.json`（`--write-diagram-prompt` のときは `diagram.prompt.txt` も。x-hook を含む回は `x-hook.prompt.txt` も） |
| [generate-images-codex.js](../../../scripts/generate-images-codex.js) | `XLP_CODEX_BIN` の実行可能性を事前検査し、executable + argv で行う画像生成と PNG 回収（**課金あり**。`--dry-run` は課金せず同じ preflight） | プロンプトと meta | JSON + PNG |
| [lint-thumbnail-prompt.js](../../../scripts/lint-thumbnail-prompt.js) | サムネイル2種の `.prompt.txt` を**課金前**に検証（TL-01〜TL-14。引用符の外の地の文が英語だけかの検査、`--structure` による本文由来文言と配色 hex の一致、2種間の STYLE/TYPOGRAPHY/NEGATIVE 完全一致、構造データの x 版と note 版のコピー・象徴物の一致を含む）。X投稿に貼る図解サムネイルの `x-hook.prompt.txt` は HL-01〜HL-13 で照らす（引用文と `hook` の一致・矢印の本数・人物の禁止など。x-hook だけの回は TL-14 を回さない） | 画像ディレクトリ + `visual-structure.json` | JSON |
| [run-visual-set.js](../../../scripts/run-visual-set.js) | 標準4枚の束ね役。build（既定で図解と X投稿に貼る図解サムネイルの指示文の組み立てを含む）→ no-emoji → lint → generate → validate を順に呼び、0 以外が出た段で止めて summary.json に段ごとの rc と画像の事実を書く。判定は持たない（引数と段の正本は run-x-visual-generate SKILL.md） | 画像ディレクトリ（`--only`・`--dry-run`・`--parallel`・`--keep-diagram-prompt`・`--keep-hook-prompt`） | summary.json + PNG |
| [assets/reference-images/](../../../assets/reference-images/README.md) | 画風の見本画像と manifest。`generate-images-codex.js` が kind ごとに `codex exec -i` で添付する（`kinds` が空の量の見本は添付しない）。標準経路（run-visual-set.js）は `--require-reference-images` を常に付けるので、宣言した見本の実体が無いと FAIL で止まる。WARN の記録だけで進むのは generate-images-codex.js をこのフラグなしで単独で回したときだけ（振る舞いの正本は run-x-visual-generate SKILL.md） | 見本 PNG と manifest.json | codex への添付 |
| [validate-visual-assets.js](../../../scripts/validate-visual-assets.js) | 生成 PNG の署名・比率・寸法・背景の不透明性・種別ごとの背景色を検証。既定は標準4枚を strict 検証し、note は実 PNG 1280x670 以外を FAIL にする。図解は純白、サムネイルと X投稿に貼る図解サムネイルは純白でない不透明な背景を求める | 画像ディレクトリ | JSON |
| [record-thumbnail-review.js](../../../scripts/record-thumbnail-review.js) | Claude Code `Read` / Codex `view_image` で開いた同じ絶対パスに対する kind ごとの目視項目（図解6・サムネイル5・X投稿に貼る図解サムネイル6）の PASS、ホスト、表示ツール、画像 SHA256 を review receipt へ記録 | 標準4枚の PNG、`--host` | `{kind}.review.json` |
| [embed-visual-paths.js](../../../scripts/embed-visual-paths.js) | 検証済み画像を投稿固有名で Obsidian 添付先へ配置し、対応欄へ冪等に差し込む。4枚とも目視項目 PASS の receipt と現在の画像 SHA256 の一致を必須にする（X投稿に貼る図解サムネイルの欄が無い 1.9.0 より前の投稿には、noteサムネイルの欄の後ろへ欄ごと足す） | 投稿ファイル、作業画像、review receipt、添付先 | JSON + PNG + md 更新 |

### 語尾と言い回しのスクリプト

extract-recent-style.js・check-recent-style.js・style-ledger.js の引数、check の記号、3本の終了コードはここに書く（SKILL.md・steps.md・style-genome.md・prompts はここを指す）。元は各スクリプト冒頭のコメント。ただし check-recent-style.js の終了コード 2 の分け方だけは [steps.md](steps.md) Step 8 のコマンドの注記を正本とし、下の「終了コード」の表と step-gates.md はそこを指す。
3本とも投稿は `--dir`（既定は出力先）の直下と `旧/`（1段だけ。2026-10-23 より前の投稿の置き場）の両方から読む。同じ名前が両方にあれば直下を使う（`style-profile-lib.js` の `postDirEntries`。collect が初校の回を探す `findPost` も同じ）。

**extract-recent-style.js**（Step 1.5・毎回）

| 引数 | 中身 | 既定 |
|------|------|------|
| `--exclude-date <YYYY-MM-DD>` | いま作る回の日付（カンマ区切りで複数）。その日の声と投稿は材料に入れない | なし |
| `--report <txt>` | 冒頭が【書き手へ渡す材料】。区切り行 `---- ここから下は書き手に渡さない（確かめ用） ----` から下は確かめ用（台帳を集めた結果と理由・台帳の状態・「書き手への材料:」の行 = 渡した直し方と候補の組数・声の見本の文数（直近の声から取った数）・縮め方・差の項目の数（省いた数）・型1 の有無・行数と字数。上限に収まらなかったときだけ「上限超え」と超えた字数・行数。その次の行に、渡さなかった組の数と内訳（中身だけの足し引き・時制だけ・文ごと消した）） | なし |
| `--out <json>` | プロファイル。`writer_brief` = 書き手へ渡す材料、`ledger.brief` = 実際に渡した直し方の対（縮める前の全文）、`ledger.brief_used` = 「書き手への材料:」の行の元 | `os.tmpdir()/xlp-style/profile-<日付>.json` |
| `--days N` / `--voice-days N` | 投稿と声を読む日数 / 声の例が足りないときに広げる日数 | 3 / 30 |
| `--from` / `--until <YYYY-MM-DD>` | 読む範囲 | until は今日（JST） |
| `--dir` / `--rules` | 投稿の置き場 / 本人の指示 | 出力先（lib/xlp-paths.js の outputDir。決まらなければ 2） / `<出力先>/_style/style-rules-confirmed.json` があればそれ、無ければ同梱の `assets/style-rules-confirmed.json`（lib/xlp-paths.js の styleRulesPath） |
| `--ledger` / `--drafts` | 台帳 / 初校の置き場 | `<dir>/_style/ledger.json` / `<dir>/_style/drafts` |
| `--no-collect` | 台帳を集めない | 集める |

試すときは `--out`・`--ledger`・`--drafts` を作業用の場所にする（本物の台帳と assets に書かない）。

**check-recent-style.js**（Step 8・作り直しの後・8投稿と短文最適化の最後）

| 引数 | 中身 |
|------|------|
| `--file <投稿.md>` か `--text <段落だけの下書き.txt>` | 調べる下書き（どちらか1つ） |
| `--out <txt>` | レポート |
| `--before <再編集前の写し.md>` | 作り直す前と比べる（K。V3 は、ここにある同じ文を WARN にせず INFO にする） |
| `--rules` / `--dir` / `--ledger` / `--until` / `--exclude-date` | extract と同じ |
| `--profile <json>` | テスト用。無ければその場で buildProfile（除外日 = 下書きの日付）で作る |

調べない所: かぎかっこ「」『』の中、style-genome.md 冒頭の正本で「直さないもの」とした言い方（決まり文句の判定の一覧は style-profile-lib.js の `EXEMPT_RE`。正本の一覧を変えたらここも合わせる）、長文Aと同じ長文Bの文、見出し（長文Aの `#`・`##`、長文Bの `【…】` だけの行と題名の行、タイトルの節、キャッチコピーの節）。見出しには K 以外の規則を当てない（本人の回答 2026-10-19。正本は [heading-structure-rules.md](heading-structure-rules.md) §6.4）。長文Bの題名の行は、長文Bの塊の先頭の段落（先頭の空行を飛ばし、次の空行まで。【…】だけの行は【】の行として数える）。長文Aの見出し1と同じ文字列かは問わない。長文Bが題名なしで本文から始まると、本文の1段落目を調べなくなる（2026-09-19〜10-25 の37本では0本、2026-10-19T12:53Z 測定）。C（本人の指示）は、本文の文に加えて「・」・①〜⑩・「→」で始まる本文の行も調べる。ほかの規則は本文の文だけ。免除は本文と同じ。

| 記号 | 見るもの | 重さ |
|------|----------|------|
| C0 | 本人の指示が0件・pattern が正規表現として読めない（指示ファイルが無い・読めないときは終了コード2） | FAIL |
| C | 本人の指示に反する言い方 | FAIL |
| P | 言い方の組で、使わないと決まった側 | 本人の声が根拠なら FAIL・投稿本文だけが根拠なら WARN |
| R | 同じ締め方が同じ段落で4文以上続く | WARN |
| L | 台帳の推定の向き（「手直しの台帳の流れ」の L に使わない向きを除く）。代わりの言い方を添える | WARN |
| E | 文頭の接続語が声の2倍を超え、かつ3件以上。接続語は「、」の有無を問わず文の先頭で数える（また・それに・そこでは「、」が続くときだけ。語の一覧は style-profile-lib.js の `CONNECTIVES`、数え方の正本はそのすぐ下で `CONNECTIVE_RE` の上のコメント） | WARN |
| K | `--before` と比べて ！・⋯・常体の言い切り・い抜きが減った（見出しも比べる。見出しで出すのはこの WARN だけ） / 本人の言い方だった文が避ける側に変わった | WARN / FAIL |
| Y | 「ですよね」以外の「よね」 | WARN |
| X | 見本と15字以上同じ並び（締め・告知の定型は除く） | WARN |
| V1 | 短文の投稿1〜8のうち、丁寧体の文が1つも無い投稿（`--file` のときだけ。表示だけで、独り言だけの回はそのままでよい。正本は [short-post-voice.md](../../../references/short-post-voice.md) §1・§7） | INFO（判定に入らない） |
| V2 | 短文の投稿1〜8のうち、常体・体言止めの文を含む投稿の数（`--file` のときだけ。表示だけで、混ざっても混ざらなくてもよい。正本は同じ §1・§7） | INFO（判定に入らない） |
| V3 | 短文の投稿1〜8に見本の言い回しがあり、文字起こしの声（`"""` の内側）に同じ語幹が1回も無い（`--file` のときだけ。一覧の正本は check-recent-style.js の `SAMPLE_PHRASES`。表記の揺れは、どれかがあれば話したと数える。`--before` の投稿1〜8に同じ文があれば INFO。台帳（`--ledger`）にある本人の手直し（kind style・ignore なし・短文・after あり。日付は問わない）の after と同じ文も、台帳の id を添えて INFO にし、台帳が無い・読めないときは照らさず WARN のまま「台帳が読めない」と INFO で出す。文字起こしが無い・空のときと `--text` のときは INFO で「調べていない」と出す。正本は [short-post-voice.md](../../../references/short-post-voice.md) §1・§7） | WARN |
| G4 | 長文Aが無い（--file のとき）・閉じていない区切り線がある・調べる文が0件 | FAIL |
| INFO | プロファイルの出どころ・調べなかった所の数・「見出し（# ・## ・【】の行・タイトルの節・キャッチコピーの節）は語尾の規則で調べない: N行」・C だけ調べた行（「・」・①〜⑩・「→」で始まる本文の行）の種類と文の数（本文や先の行と同じ文は二重に数えない）・台帳の向きのうち L に使った数と使わない理由ごとの数（文言は style-ledger.js の `skipSummary`） | 判定に入らない |

**style-ledger.js**

| サブコマンド | 使う時 | ほかの引数 |
|--------------|--------|------------|
| `snapshot --file <投稿.md>` | Step 8 の後に出力先へ置いた直後、出力先のファイルで（[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5「置く」の3） | `--drafts` |
| `collect [--file <投稿.md>]` | Step 1.5（extract が呼ぶ）・作り直しの前 | `--dir` `--drafts` `--ledger` `--today` |
| `import --in <pairs.json>` | 過去分の取り込み（1回だけ） | `--ledger` |
| `candidates --out <txt>` | Step 8 を通した後 | `--ledger` `--rules` `--dir` |

collect と candidates は、`--dir` を渡すと台帳の既定がその `_style/ledger.json` になる（collect は初校の既定も同じ `_style/` になる）。candidates は本人の声もその `--dir` から読み、本人の指示もその `_style/style-rules-confirmed.json` があればそれを読む。`--file` だけでは変わらない。candidates に `--dir` が無いときは、声を台帳の2つ上のフォルダから読む。作業用の台帳で candidates を試すときは、`--ledger` に作業用、`--dir` に本物の出力先を渡す（無いと作業用の台帳の2つ上から声を読むことになり、一覧の「本人の声:」の行が「渡されていない」になる）。知らない引数は 2 で止まる。

**終了コード**

| スクリプト | 0 | 1 | 2 | 3 |
|------------|---|---|---|---|
| extract | 作成できた | 対象ファイルが見つからない・想定外のエラー | 引数の誤り・出力先が決まらない | なし |
| check | FAIL なし | FAIL あり（直して回し直す） | 回せなかった（分け方は steps.md Step 8 のコマンドの注記）。判定していないので、`--out` のファイルは「回せなかった（終了コード2）: <理由>」で始まる内容で上書きされる | なし |
| style-ledger | 成功 | 対象が無い（snapshot は長文Aも短文も無い・collect は初校と投稿がそろった回が0・import は読めた対が0・candidates は向きが0） | 引数の誤り・出力先が決まらない・ファイルが無い・台帳や初校が壊れている・import の対がすべて不正 | 想定外の失敗（stderr にスタック） |

- extract の中の collect がどの終了コードで終わっても、extract は 0 のまま前回までの台帳で続け、理由を確かめ用に書く。理由は3つ: 初校と投稿がそろった回が無い（style-ledger の 1 に当たる。初校を残し始めた最初の回は必ずこれで、失敗ではない。投稿日が今日より前になるまで続き、投稿日はおよそ1週間先なので、最初の回から約1週間続く）・台帳か初校の形が違う（2）・想定外のエラー（3）
- candidates の 1 は向きが0件というだけで失敗ではない

### 手直しの台帳の流れ

1. Step 8 の後に出力先へ置いたら、置いた出力先のファイルで `snapshot --file` を回し、AIの初校を `<出力先>/_style/drafts/<投稿日>.json` に残す（上書き。[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5「置く」）
   - Step 8 を通さずに作った投稿には初校が無い。穴埋めは1回だけで、作成セッションで AI が最後に投稿へ書いた後の、最初の毎時コミットの版を、git から同じファイル名で写して snapshot する。git に最初に入った版は AI が作っている途中のことがあるので使わない。snapshot は同じ日付を上書きするので、`--drafts` に作業場所を渡して作り、本物の `<出力先>/_style/drafts/` に同じ日付が無いものだけ写す
2. 本人が Obsidian で直す
3. 次の Step 1.5 で extract が `collect` を呼び、初校と今の版を文ごとに比べて、変わった文の対を台帳に足す。既存の投稿を作り直すときは、直す前に `collect --file` を回す（手順は [prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md)「既存の投稿を作り直すとき」）
4. 違う対は消さずに `"ignore": true` を付ける（消すと次の collect で戻る）。ignore の対は、書き手へ渡す対（【本人の直し方】）にも向きの推定にも入らない
5. Step 8 を通したら `candidates --out <txt>` で2日以上出た向きの一覧を作り、新しい向きを本人に見せる。本人が認めた向きだけを `<出力先>/_style/style-rules-confirmed.json` に足す（以後は C で FAIL。このファイルがまだ無いときは、同梱の assets/style-rules-confirmed.json を写してから足す。同梱品は初期値で、ここには足さない）。認めない向きは L の WARN のまま

**L に使わない向き**（ここにだけ書く）。一覧には「L に使わない: 理由」の行を付けて残す。1つの向きが2つ以上に当たることがある。

| 印 | 名前 | 条件 |
|----|------|------|
| a | 指示で済み | その向きの対の AI の文が、すべて本人の指示に当たる（C が先に報告する） |
| b | 直し先が分かれている | 同じ形を、本人が2種類以上の言い方へ直している（1日だけの向きも数える） |
| c | 本人も使う形 | 当てる形が、台帳の本人側の文か本人の声で、一定の割合以上かつ一定の件数以上に当たる（基準は style-ledger.js の `SHARED_RATE`・`SHARED_MIN`。声は extract・check の L・candidates とも buildProfile が読む同じ声を使う。candidates でプロファイルを作れないときは本人側の文だけで測り、一覧の「本人の声:」の行にそう出る） |

本人の指示に当たる文へ直す向きと、逆の向きが同じ日か後の日に出ている向きは、そもそも向きとして数えない（一覧にも出ない）。当てる形が無いか読めない向きも L に使わない（内訳では「当てる形なし」）。L に使うかどうかは style-ledger.js の `lPattern` の1か所で決め、内訳の文言は `skipSummary` が check の INFO と candidates の一覧の両方に出す。

**書き手へ渡す材料との関係**

- 【本人の直し方】には、ignore・事実の訂正・本人の指示に当たる文へ直した対・逆の向きに上書きされた対を入れない。書き方が変わっていない対も入れない。文ごと消した対、語尾・言い方の組・接続語などの数が前後で全部同じ対（中身だけの足し引き）、違いが語尾の分類だけで過去の形が入る対（その回の出来事を過去に直しただけ）の3つで、決め方は style-ledger.js の `styleShift`。台帳からは消さない。AI の文が本人の指示に当たる対は後ろに回す
- 【本人の直し方】の対の行は、直していない頭と尻を省いて縮める。切るのは句読点か助詞の直後だけで、語の途中では切らない。切れ目が見つからない側は縮めない（頭と尻を別々に決める）。省いた所の印は「（略）」で、投稿には書き写さない。縮め方は style-ledger.js の `formatPair` の1か所（lib もこれを呼ぶ）。縮める前の全文はプロファイルの `ledger.brief` で見る
- 【声と直近の投稿の差】には、向きが「そのまま」でない項目だけを差の大きい順に出す（そういう項目が無ければ「（向きを変えるほどの差は無い）」の1行）。「増やす」は、台帳で本人の文（after）のその特徴が AI の文（before）より多いときだけ出す。声と投稿の数の差だけでは「増やす」にしない
- 文頭の接続語は1行にまとめ、語の見出しは「ただ」のように「、」の無い形で書く。「、」が続くときだけ数える語は「また、」の形になる（style-profile-lib.js の `connectiveLabel`）
- い抜き（〜してます・〜ってる）は【声と直近の投稿の差】に出さない。【書き言葉の型】（style-genome.md 冒頭の正本）で扱う
- 材料の1行目（【書き手へ渡す材料】）に、材料にした直近の回の日付（投稿と声）が出る。2行目には、語尾と言い回しの正本（style-genome.md 冒頭の正本の書き言葉の型）を指す固定の1行が入る。この行は削る順の対象にならず、上限はこの行を含めて数える（style-profile-lib.js の `GENOME_LINE`）
- 声の見本は、直近3日（`--days`）の声を新しい日付から1日1文ずつ回して取る。2巡目は、その日にまだ使っていない締め方で1文ずつ取る。どちらの巡も、全体でまだ少ない締め方を先に選ぶ。足りない分は `--voice-days` の窓（回した日を除く）から、締め方ごとに2文までになるよう新しい日付の順に足す。並びは回して取った文が先
- 材料が字数か行数の上限（style-profile-lib.js の `BRIEF_MAX_CHARS`・`BRIEF_MAX_LINES`。字数は各行の字数の和で、改行は数えない）を超えたら、守る順の後ろから削り、最初に収まった形を渡す。守る順は、差の項目（全件）→ 声の見本（下限の文数まで）→ 直し方の組数 → 声の見本の下限より上の文 → 直した所の前後に残す字数（縮めない形から）→ 型1。下限と試す形の並びは `BRIEF_SIZES`・`BRIEF_KEEPS`・`BRIEF_KEEPS_LAST` にある。差の項目は、どの形でも収まらなかったときだけ、差の小さいものから外す。声で決まった言い方の行は、見本の文数とは別に残す
- どの形でも収まらなければ、いちばん小さい形を上限を超えたまま渡す（行を途中で切らない）。そのときは確かめ用の「書き手への材料:」の行に「上限超え」が出る

---

## ワークフロー別リソース

木の中の `prompts/`・`references/`・`assets/` は plugin ルートからの相対（`heading-structure-rules.md`・`heading-title-guide.md`・`writing-guidelines.md`・`optimize-length-details.md`・`steps.md`・`fast-path.md` は skills/run-x-longpost-create/references/ にある）。

### 長文投稿ワークフロー

```
Phase 1: 入力解析
├── prompts/x-longpost-parse-input.md
├── prompts/x-longpost-resolve-contradictions.md
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js（Step 1.5・毎回。レポート冒頭【書き手へ渡す材料】を Phase 2 以降の書き手へ渡す）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js（Step 1.6・毎回。brief の「自分の表現」「当てる」「前回までと変える所」を書き手へ渡す。当てるのは書き出し・段の並び・終わり方だけ: references/reach-learnings-guide.md。書いた後・置く前に variety: references/reach-variety-guide.md）
└── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/prep.js（fast-path の回。上の calculate-next-date・extract-recent-style・reach-learnings brief と、段2・段3の最初に立てる役の role-pack brief を1本で回し、値を prep.json にまとめる）

Phase 1.5: タイトル確定（以後この文字列が唯一のタイトル）
├── prompts/x-longpost-create-title.md
├── references/title-guidelines.md（構文パターンA〜H・推奨はE）
├── heading-structure-rules.md（50字ルールの根拠・リライト6手順）
├── references/horizontal-vertical-guide.md（ネタ性質判定・欲求翻訳・TAMチェック・2層設計）
└── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-title.js（3案すべてに実行）

Phase 2: 文章生成（タイトルは作らない。Phase 1.5 の確定タイトルをそのまま見出し1に置く）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js（fast-path の回。書き手と見直し役に渡す節を assets/role-reading.json のとおり逐語で切り出し、依頼文の雛形の穴を埋める）
├── references/debate-post-formats.md（賛否・問いかけ短文の問い1〜5。長文Aと同じ時に別の担当が書く。長文だけの回も作る。steps.md Step 7.6）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js（問い1〜5 の賛否の確かめ。--body で debate.txt の形と Q1〜Q10 も。0 になるまで直す）
├── prompts/x-longpost-apply-style-genome.md
├── prompts/x-longpost-optimize-length.md
├── 本人の指示（<出力先>/_style/style-rules-confirmed.json、無ければ assets/style-rules-confirmed.json。語尾はこれを最優先）
├── Step 1.5 のレポート冒頭【書き手へ渡す材料】（書く前に「今回守る本人の書き方」を書き出す。apply-style-genome.md §5.1）
├── references/style-genome.md（冒頭「語尾と言い回しの正本」が他の記述より優先）
├── writing-guidelines.md
├── references/horizontal-vertical-guide.md（冒頭フック・見出し・本文構成の入口設計）
├── heading-structure-rules.md（見出し1の50文字・見出し2必須の絶対ルール。見出しの目的と点検の4項目は §6）
├── heading-title-guide.md（見出し2の書き方・役割名の代表例。一覧の正本は lib の `NG_ROLE_HEADINGS`）
├── optimize-length-details.md（AI編集4原則・AI臭6分類・改行詳細ルール）
└── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js（--text は `# タイトル` 行を含むパターンA全文＋--title 必須。--strict-h2-count を付ける。PASSするまでパターンAを確定しない）

Phase 3: 出力整形
├── prompts/x-longpost-output-file.md
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js（fast-path の回。check-debate と、下の generate-filename から Step 7.4・7.5・7.6 の差し込み・Step 7.8 の format-blocks・Step 8 の xl-check までを1本で回す。作業フォルダはボルトの外）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-filename.js
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/expand-template.js（Writeで直接組み立てず必ず展開経由。missingVars が空であること。長文Bは空で渡す）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js（展開の直後。長文Aから長文Bを作る）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js（--file --strict-h2-count で、os.tmpdir() の下の作業フォルダに出力先と同じ名前で置いたファイルを事前検証する（H1〜H11 / F1〜F6）。ここでは出力先へ写さず、Step 7.4〜8 も作業フォルダのファイルで行う。出力先へ置くのは Step 8 の後。手順は prompts/x-longpost-output-file.md §4.5.1。完成の判定ではない: heading-structure-rules.md §3.3）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js（長文A/Bは --min 1800 --max 2500）
├── prompts/x-longpost-split-thread.md（任意。本人が求めた回だけ Step 7 で `# 投稿文（分割）` を `# 投稿文（長文）` の後に足す。手順は steps.md Step 7、置き場は prompts/x-longpost-output-file.md）
└── assets/output-template.md

Step 7.8 / Step 8: 整え直しと最終検証（作業ファイルで。verify と check が終了コード0になるまで完了と呼ばない）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js（投稿9・アイデアコンパス・問い1〜5を入れた後の整え直し。問い1〜5 の節は書き換えない）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js（語尾を本人の指示・直近3日分・台帳に照らす）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/xl-check.js（上の2つと見出し・絵文字・variety・塊の測定・投稿9の字数を同時に回すまとめ。判定は各スクリプトのまま）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js（fast-path の段7。見直しの指摘を当て、長文Aを直したら format-blocks で長文Bを作り直し、xl-check を回し直す）
└── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js（2つが0の後・置く前に variety --file で前回までと重なる所を見る。WARN は入り方・1行目の最初の言葉・締めの言い方だけ直し、直したら verify と check を回し直す: references/reach-variety-guide.md）

置く（Step 8 の verify と check がどちらも終了コード0になり、variety で重なりを確かめた後。手順は prompts/x-longpost-output-file.md §4.5.1 手順5）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js（下の4本と 旧/ へ移す・時間の記録を、この順に1本で回す。`--log-usage` のとき最後に log_usage.js を呼ぶ）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js（出力先へ写した先で）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js（出力先のファイルで snapshot --file）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js（出力先のファイルで record。brief の「自分の表現」と「当てる」の ID は全部 applied か skipped へ。置いた時点の重なりも `variety` に残る）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/update-neta-file.js
└── 14日より古い投稿を <出力先>/旧/ へ（place.js --archive。基準日は作業ファイル名の日付。まとめに出たパスつきリンクは 旧/ 付きに直す）と段ごとの時間（--run-log → <出力先>/_reach/runs/）
```

### 文字起こし → 8投稿ワークフロー

```
Phase 0: 文字起こし構造化
└── prompts/x-longpost-structure-transcript.md（フィラー除去・書き言葉変換・構造化メモ生成）

Step 1.5: 直近3日分の書き方を読む（毎回）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js（レポート冒頭【書き手へ渡す材料】）
└── 本人の指示（<出力先>/_style/style-rules-confirmed.json、無ければ assets/style-rules-confirmed.json）

Step 1.6: 届け方の学びを読む（毎回）
└── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js（brief。投稿1〜8では short-post-voice.md §4 の5段・冒頭・締めとぶつかる学びは外す: references/reach-learnings-guide.md。書いた後・置く前に variety）

Phase 1: 8投稿作成
├── prompts/x-longpost-create-multi-posts.md（8つの独立テーマ→各200文字）
├── references/short-post-voice.md（投稿1〜8の語り口の正本）
├── references/natural-voice-principles.md（自然な語り口の原則。言葉はその回の文字起こしから）
├── references/short-post-formats.md（8パターン）
├── references/horizontal-vertical-guide.md（投稿1〜8では最初の文を専門語・限定属性で始めないことだけを当て、話していない欲求語は足さない。フック行の欲求翻訳は長文A/Bと投稿9向け）
├── references/style-genome.md（8レベル文体特徴）
├── references/expression-variations.md（候補を当てるのは長文A/Bと投稿9。投稿1〜8では言葉を足さず、締めと問いかけは使わない。接続詞と強調副詞は話したものだけ残す。文末は正本）
└── references/anti-ai-writing-guide.md（AI臭チェック）

最後: 語尾の検査（steps.md Step 0）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js（ファイルに書いたら --file、会話で返すだけなら --text）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js（ファイルに書いて check が rc=0 になったら、置く前に variety --file。直したら check を回し直す: references/reach-variety-guide.md）
├── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js（ファイルに書いて check が rc=0 のときだけ snapshot --file）
└── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js（出力先のファイルに書いたときは snapshot の後に record）
```

### 短文投稿最適化ワークフロー（1投稿）

```
Phase 1: 入力文章分析
└── prompts/x-longpost-short-post-optimizer.md#入力文章アナリスト

Phase 2: フォーマット選定
├── prompts/x-longpost-short-post-optimizer.md#フォーマットセレクター
├── references/short-post-formats.md（8パターン。型の選び方。冒頭フックと締めの候補は投稿1〜8では使わず、冒頭のフックは長文A/Bと投稿9向け）
└── references/horizontal-vertical-guide.md（投稿1〜8では最初の文を専門語・限定属性で始めないことだけを当て、話していない欲求語は足さない。フック行の欲求翻訳は長文A/Bと投稿9向け）

Phase 3: 投稿文生成
├── prompts/x-longpost-short-post-optimizer.md#投稿文ジェネレーター
├── references/short-post-voice.md（語尾・改行・組み立ての正本）
├── references/natural-voice-principles.md（自然な語り口の原則。言葉はその回の文字起こしから）
└── references/expression-variations.md（候補を当てるのは長文A/Bと投稿9。投稿1〜8では言葉を足さず、締めと問いかけは使わない。接続詞と強調副詞は話したものだけ残す。文末は正本）

Phase 4: 最適化・出力
├── prompts/x-longpost-short-post-optimizer.md#スタイルオプティマイザー
├── references/style-genome.md（8レベル文体特徴）
├── references/anti-ai-writing-guide.md（AI臭6パターン確認）
└── ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js（--text で語尾を検査。会話で返すだけなので snapshot は取らない）
```

### 短文投稿生成（長文フロー内・オプション）

このプラグインにだけある呼び方で、[steps.md](steps.md) の Step 0〜8 と [fast-path.md](fast-path.md) の順番には入っていない。

```
Phase 3: 短文投稿生成
├── prompts/x-longpost-short-post-optimizer.md（長文フロー内で並行生成）
├── references/short-post-formats.md
├── references/horizontal-vertical-guide.md（フック行の欲求翻訳・ホリゾンタル入口）
└── references/expression-variations.md
```

---

## Progressive Disclosure

リソースは必要な時に必要なものだけを読み込む:

1. **常に読み込み**: SKILL.md（入口。fast-path の回は references/fast-path.md、ほかの回と Step の詳細は references/steps.md）
2. **Phase実行時**: 該当Phaseのprompts/
3. **必要時**: references/（prompts 内で参照指示）
4. **決定論的処理時**: scripts/を実行

---

## 関連リソース

| 目的 | 参照先 |
|------|--------|
| スキル概要 | [SKILL.md](../SKILL.md) |
| 手順の詳細 | [steps.md](steps.md) |
| スクリプト/LLM分担 | [script-llm-patterns.md](script-llm-patterns.md) |
| 変更履歴 | [CHANGELOG.md](../../../CHANGELOG.md) |
| 移植元（ボルト版）の変更履歴と使用記録の写し | [changelog.md](../../../references/vault-history/changelog.md)・[LOGS.md](../../../references/vault-history/LOGS.md) |
