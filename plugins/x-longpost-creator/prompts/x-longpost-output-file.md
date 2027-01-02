# Task仕様書：ファイル出力

## 1. メタ情報

| 項目     | 内容                |
| -------- | ------------------- |
| 名前     | File Output Manager |
| 専門領域 | ファイル操作        |
| Phase    | 3                   |

---

## 2. 目的

生成された投稿文をObsidianファイルとして出力し、00ネタファイルのリストを更新する。

## 3. 責務

| 責務               | 成果物               |
| ------------------ | -------------------- |
| 日付算出           | 投稿日付             |
| ハッシュタグ作成   | 10個（§4.4）         |
| ファイル生成       | X長文投稿ファイル    |
| 00ネタ更新         | リスト追記           |

---

## 4. 実行仕様

### 4.1 日付算出

#### 手順

1. **00ネタファイルを読み込む**
   - パス: `${XLP_NETA_FILE}`（未設定で `${XLP_VAULT_ROOT}` がある場合のみ、[output-config.json](../skills/run-x-longpost-create/references/output-config.json) の `paths.netaFile` template を解決する）。どちらも無ければ止める（推測したパスを使わない）

2. **最新投稿日を特定**
   - リストの最初の日付付きエントリを検索
   - 形式: `[[X長文投稿-prompt作成 - YYYY-MM-DD_`

3. **次の投稿日を算出**
   - 最新日付 + 1日

#### 例

```
00ネタファイルの最初のエントリ:
- [ ] [[X長文投稿-prompt作成 - 2026-01-14_AI開発で...]]

次の投稿日: 2026-01-15
```

### 4.2 ファイル名生成

#### 形式

```
X長文投稿-prompt作成 - YYYY-MM-DD_[タイトル].md
```

#### ルール

| 項目 | ルール |
|------|--------|
| 日付 | YYYY-MM-DD形式 |
| タイトル | **Phase 1.5 の x-longpost-create-title が確定したタイトル＝見出し1（`# タイトル`）と完全に同一の文字列を使う**（言い換え・短縮・別案への差し替えは禁止） |
| 長さ | **50文字以内（絶対）。超過時に切り詰めてはならない** |
| サニタイズ | `\ / : * ? " < > \|` を除去し、空白を `_` に置換する（`generate-filename.js` の `sanitizeTitle` と同一ロジック。長さによる切り詰めはしない） |

#### 見出し1＝ファイル名の一致ルール（絶対）

正本: [references/heading-structure-rules.md §2](../skills/run-x-longpost-create/references/heading-structure-rules.md)

Phase 1.5 の x-longpost-create-title が確定した同一のタイトル文字列が「長文Aの見出し1」「長文Bの先頭行」「`# タイトル` セクション」「ファイル名のタイトル部」で使われる。すべてが一致していなければならない。このフェーズでタイトルを作り直さない。

**ファイル名生成は必ずスクリプト経由で行う**（手書きで組み立てない。長文の回は §4.5.1 の `assemble.js` が中でこのコマンドを回し、終了コード1なら generate-filename の段で止まる。止まったときの次アクションは下の表のまま）:

```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-filename.js --date "YYYY-MM-DD" --title "[見出し1と同一のタイトル]"
```

| 終了コード | 意味 | 次アクション |
|-----------|------|-------------|
| 0 | PASS | `filename` を scratch（作業フォルダ）内の正規 basename に、`fullPath` を検証後の正規配置先に使う（検証前に `fullPath` へ書かない） |
| 1 | タイトルが50文字超 | **切り詰めない。** Phase 1.5 の x-longpost-create-title へ戻し、[heading-structure-rules.md のリライト6手順](../skills/run-x-longpost-create/references/heading-structure-rules.md)と [title-guidelines.md §1 の構文パターンA〜H](../references/title-guidelines.md) に沿って50文字以内へリライトさせてから再実行する |

### 4.3 出力先

```
${XLP_OUTPUT_DIR}/
```

出力先は `XLP_OUTPUT_DIR` → `${XLP_VAULT_ROOT}/05_Project/X` の2段だけで解決する。両方とも未設定なら停止し、既定値や推測パスへフォールバックしない。以下「出力先」はこの解決結果を指す（`旧/`・`_style/`・`_reach/` もこの下にある）。

### 4.4 コンテンツ配置ルール（最重要）

| セクション | 配置するコンテンツ | 注意事項 |
|-----------|------------------|---------|
| `# Idea Compass` | 生成時は空（`{{IdeaCompass}}` に空文字） | Phase 3.5 で x-longpost-generate-idea-compass が作り、`ic.txt` から assemble.js が挿入（§4.5.1） |
| `# ハッシュタグ` | Step 7 で作る10個（`{{ハッシュタグ}}` に1行1個で渡す） | 作り方は表の下。空文字にしない（Step 8 の H1・H3 が FAIL） |
| `# 投稿文（短文）` | **x-longpost-create-multi-postsの出力をそのままコピー（形式変換禁止）** | `## 投稿N｜フォーマット名` 形式を維持。コードブロック内でも文脈（文節・句読点）での改行を保持（文字数ではなく文脈で改行。1行の字数は [writing-guidelines.md](../skills/run-x-longpost-create/references/writing-guidelines.md) §7「1行の文字数」の目安に近い自然な区切りで切る） |
| `# 投稿文（長文）` の `## Aパターン（文脈改行型）` | 長文A | コードブロック内に配置。先頭行は `# タイトル`・見出し絵文字なし |
| `# 投稿文（長文）` の `## Bパターン（短文改行型）` | 長文B | 展開時は空のまま。format-blocks が長文Aから作る（§4.5.1 手順3・SKILL.md Step 7）。見出しの形は R3（[references/heading-structure-rules.md §1](../skills/run-x-longpost-create/references/heading-structure-rules.md)） |
| `# 投稿文（分割）` | スレッド分割投稿（`x-longpost-split-thread` で生成した場合のみ `# 投稿文（長文）` の後に追記） | スレッド形式そのまま。雛形には含まれない |
| `# 投稿文（賛否・問いかけ）` | 賛否・問いかけ短文 問い1〜5（作業フォルダの debate.txt を assemble.js がそのまま入れる。長文だけの回も入れる） | `## 問いN｜型` → コードブロック。型・形・出力の形の正本は [references/debate-post-formats.md](../references/debate-post-formats.md)。置き場所が長文の後・タイトルの前である理由は [assets/output-template.md](../assets/output-template.md) の説明 |
| `# メモ（...）` の `## 構造化` | **構造化メモ（文字起こしがある場合はx-longpost-structure-transcriptの出力）** | 元の文字起こしではなく構造化後のテキストを `"""` 囲みで配置 |
| `## 文字起こし` | 元の文字起こしテキスト（文字起こしがある場合のみ・`"""` 囲み） | 変換前の原文を保存。ない場合は `{{文字起こし}}` に空文字を渡す（プレースホルダーを残さない） |

**ハッシュタグの作り方（正本はここ1か所）**: タイトル・長文A・短文が決まった後、vars.json を組むときに作り、`{{ハッシュタグ}}` へ改行区切りで渡す。10個・重複なし・1行1個で `#` から始め空白を入れない・絵文字なし（Step 8 の verify-longpost.js の H1〜H3。空文字では H1 と H3 が FAIL）。語は投稿の話題から取る。2026-09〜10 の投稿では、本文や短文の語句をそのまま使うタグと話題を短く言い換えたタグが混ざり、末尾に会や地域の語（例 `#AI勉強会` `#明石市`）を置く回もある。

### 4.5 ファイル構造

ファイル構造の正本は [assets/output-template.md](../assets/output-template.md)（`TEMPLATE-START`/`TEMPLATE-END` マーカー間を expand-template.js で展開）。実運用ファイル（出力先ディレクトリの直近生成ファイル群）の標準形と一致させている（末尾の Excalidraw Data も雛形にある）。**唯一の雛形はこの `output-template.md` である**（代わりの雛形は置いていない）。

生成ファイルの主要セクション構成（順序どおり）:

| セクション | 内容 |
|-----------|------|
| frontmatter | excalidraw-plugin / excalidraw-open-md / tags / notetoolbar |
| 図解・サムネイル欄 | 図解 / Xサムネイル（5:2） / noteサムネイル（1280×670px）の記入欄 |
| `# Idea Compass` | 生成時は空。Phase 3.5 で x-longpost-generate-idea-compass が作り、assemble.js が挿入 |
| `# Next Action` | Idea Compase / Text Summary / 図解 / Card化 のチェックリスト |
| `# ハッシュタグ` | 10個（1行1個）。作り方は §4.4 の表の下 |
| `# 投稿文（短文）` | `## 投稿N｜フォーマット名` + テーマ + 個別コードブロック。8投稿 |
| `# 投稿文（長文）` | `## Aパターン（文脈改行型）` と `## Bパターン（短文改行型）`（各コードブロック内） |
| `# 投稿文（賛否・問いかけ）` | `## 問いN｜型` + 個別コードブロック。5本（[references/debate-post-formats.md](../references/debate-post-formats.md) §5） |
| `# タイトル` | 生成タイトル（`- ` 付き） |
| `# キャッチコピー` | x-longpost-parse-input の3案（1行1案・各行 `- ` 付き） |
| `# メモ（...）` | `## 構造化` の下に構造化メモ（`"""` 囲み） |
| `## 文字起こし` | 元の文字起こし（`"""` 囲み。入力がない場合は空） |
| `# Excalidraw Data` | 空の図面（`## Text Elements` と `## Drawing` の json）。手を入れない |

#### 変数一覧（expand-template.js に渡す値）

| 変数名 | 内容 | 空文字 |
|--------|------|--------|
| `{{タイトル}}` | **Phase 1.5 の確定タイトル**（Aパターン先頭・Bパターン先頭・`# タイトル` の3箇所で展開） | 不可 |
| `{{キャッチコピー}}` | x-longpost-parse-input §4.2 の3案を改行で区切った文字列（雛形が1案目の `- ` を持つので、2案目からは `- ` を付けて渡す） | 不可（空なら Step 8 の verify の CC1-キャッチコピーが空でない で FAIL） |
| `{{投稿文_短文}}` | x-longpost-create-multi-posts の出力全体（8投稿・個別コードブロック付き） | 8投稿なしの場合は空文字 |
| `{{投稿文_長文A}}` | 長文A本文（タイトル行を除く。`##` 見出し含む・文脈改行） | 不可 |
| `{{投稿文_長文B}}` | 空文字を渡す。長文Bは format-blocks が長文Aから作る（§4.5.1 手順3） | 常に空文字 |
| `{{投稿文_賛否}}` | debate.txt の5本（`## 問いN｜型` とコードブロック）をそのまま | 不可（長文だけの回も渡す） |
| `{{メモ}}` | 構造化メモ（x-longpost-structure-transcript の出力または手動メモ） | 不可 |
| `{{文字起こし}}` | 文字起こし原文 | ない場合は空文字 |
| `{{IdeaCompass}}` | Phase 3.5 で挿入するため生成時は常に空文字 | 常に空文字 |
| `{{ハッシュタグ}}` | 10個を改行で区切った文字列（作り方は §4.4 の表の下） | 不可 |

### 4.5.1 テンプレート展開と出力手順（絶対）

**Write ツールでファイル本体を直接組み立ててはならない。** ファイル本体は必ず `expand-template.js` による展開結果を使う（手書き組み立ては構造がテンプレートからずれ、`validate-headings.js --file` の終了コード3＝テンプレート構造不一致を招く）。

#### 手順

作業フォルダ（以下 scratch）は `os.tmpdir()` の下に作る（例: node の `fs.mkdirSync(path.join(os.tmpdir(), 'xlp-out', '<投稿日>'), { recursive: true })`。ボルトの中のフォルダ（上のどこかに `.obsidian` がある）を渡すと assemble.js が終了コード2で止まる）。作業ファイルの名前は、assemble.js が中で回す `generate-filename.js` の返す `filename`（正規 basename。出力先に置くのと同じ名前）になる。仮名は使わない。名前が同じなので、ファイル名との一致（F3）も手順4で確かめられる。ボルトの外なので拡張子は `.md` のままでよい。以下、ここにできるファイルを作業ファイルと呼ぶ。Step 7 から Step 8 までは scratch の作業ファイルの上で行い、出力先には写さない。出力先へ写すのは手順5「置く」だけにし、検証前に `fullPath`（正規配置先）へ書かない。理由: 出力先（ボルトの中）は毎時の自動コミット対象になりうるので、Step 8 の前の版（投稿9と Idea Compass がまだ無く、`verify-longpost.js` で FAIL になる）がそのままコミットに残る。

**作業フォルダに置く入力**（作業フォルダの直下に、この名前で置く。.md は使わない。名前と区切りの正本は `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js` の冒頭コメント。assemble.js はこれを読み、§4.5 の変数一覧のとおりに vars.json を書く）:

| ファイル | 中身 |
|---------|------|
| `long-a.txt` | 区切り行で節を分ける。区切り行は行全体が `=== 名前 ===` の形（行頭に空白を置かない）。`=== タイトル ===` は確定タイトルを1行（`#` は付けない。先頭の `- ` はあってもなくてもよい）。`=== キャッチコピー ===` は1行1案（先頭の `- ` はあってもなくてもよい。空行は飛ばす）。`=== 長文A ===` は長文Aの本文（`##` 見出しを含む。先頭の `# タイトル` 行はあってもなくてもよく、タイトルと同じ行なら落とす）。`=== 見出しの点検 ===` は §5 の「見出しの点検」の書き残し（無くてもよい。ファイルには入れず、assemble.json の `heading_check_note` に写る）。最初の区切りより前に文がある・知らない区切り・同じ区切りが2回・タイトル/キャッチコピー/長文A の区切りが無い、は終了コード2 |
| `posts-<N>-<M>.txt` | 投稿N〜M（例 `posts-1-4.txt`・`posts-5-8.txt`）。x-longpost-create-multi-posts.md §6 の形のまま（`## 投稿N｜名` → `**テーマ**: …` → コードブロック。投稿の間は `---`）。全部で投稿1〜8を欠けも重なりもなく覆い、各ファイルのコードブロックの外の `## 投稿N｜` が N〜M の順に1つずつ |
| `post9.txt` | 投稿9｜要約型（SKILL.md Step 7.4 で書いたもの。`## 投稿9｜要約型` → `**テーマ**: …` → コードブロック）。assemble.js が投稿8の後へ `---` で区切って入れる |
| `ic.txt` | アイデアコンパス（Step 7.5 で書いたもの。`key:: [[…]]` の行。方角の間は空行）。assemble.js が `# Idea Compass` の下へ入れる |
| `tags.txt` | ハッシュタグ10個（作り方は §4.4 の表の下。1行1個） |
| `memo.txt` | 構造化メモ（`## 構造化` の `"""` の中身） |
| `transcript.txt` | 文字起こし原文（`## 文字起こし` の `"""` の中身）。文字起こしが無い回は空のファイルを置く（ファイルが無いと終了コード2） |
| `debate.txt` | 賛否・問いかけ短文 問い1〜5（[references/debate-post-formats.md](../references/debate-post-formats.md) §5 の形）。無い・`## 問いN｜型` が問い1〜5 の順で型も合っていない・各問いのコードブロックが1つでない、は終了コード2 |
| `debate-why.txt` | 問い1〜5 の賛否の確かめ（同じ §5 の形。1本1行）。ファイルには入れない。無いと終了コード2、中身の検査（scripts/check-debate.js）が FAIL なら終了コード2（段 check-debate） |

どの入力も、BOM・CR と先頭・末尾の空行を落として読まれる（中の行は変わらない）。長文だけの回（`--long-only`）は `posts-*.txt` と `post9.txt` を読まない（`debate.txt` と `debate-why.txt` は読む）。

1〜4. **組み立てて検査する**（1コマンド。出力先には書かない）

```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js --work "[作業フォルダ]" --date "YYYY-MM-DD" [--long-only]
```

assemble.js が中で回す順（`[作業フォルダ]/assemble.json` の `stopped_at` に出る段名。止まった段より後は回さない）: inputs（.txt を読み vars.json を書く）→ check-debate（scripts/check-debate.js で debate-why.txt を見る）→ generate-filename（§4.2）→ guard → 手順1 expand-template-json（`--json`。`missingVars` が空か）→ 手順2 expand-template（`--output` で作業ファイルを書く）→ insert（投稿9・アイデアコンパス。Step 7.4・7.5）→ 手順3 format-blocks（長文Bを長文Aから作り、短文の詰まった行を割る。Step 7.8）→ 手順4 validate-headings（終了コード0・1は先へ進む）→ xl-check（Step 8 の検査7本。結果は `[作業フォルダ]/xl-check.json`）。

`validate-headings.js --file` は F4 で A の Markdown 見出しを除いた本文と B の先頭タイトルを除いた本文を空白・改行正規化して同値比較し（B の `【…】` 見出し行は比較対象外。外すのは F6 と同じ数え方で見出しに数えた行だけで、A の本文にもある `【…】` だけの行は B に残して比べる）、F5 で B の非空本文行に2文以上が詰まっていないかを検証し、F6 で B の見出しが `【】` で囲まれ A の見出し2と順序込みで一致するかを検証する。いずれかが FAIL なら候補は scratch に留め、正規配置先へ昇格させない（手順5「置く」へ進まない）。

| 終了コード | 意味 | 次アクション |
|-----------|------|-------------|
| 0 | 組み立てて xl-check も合格（Step 8 の verify と check がどちらも0。区切り線の閉じ忘れがどこで止まるかと、完成と呼ぶ条件は [references/heading-structure-rules.md §3.3](../skills/run-x-longpost-create/references/heading-structure-rules.md)） | `xl-check.json` の highlights（合否に入らない variety の WARN・塊の目安外れ）を読み、見直しを経て手順5「置く」へ |
| 1 | 組み立てたが xl-check が不合格（作業ファイルは残る） | `xl-check.json` の failed を読み、下の決まりのとおりに直す |
| 2 | 止めた | `assemble.json` の `stopped_at` と `reason` を読み、その段の原因を直す。generate-filename で止まったら §4.2 の終了コード1の行に従う（切り詰めない）。expand-template-json で止まったら足りない入力を埋める |

- 書き手が .txt に書いた後に誤りが分かったら、.txt を直して assemble.js を回し直す。作業ファイルを手で直さない（assemble.json に残した sha256 と違うと、次の実行が guard の段で終了コード2で止まる。`--overwrite` は手直しを消してよいときだけ付ける）
- 見直しの指摘を当てる段（`${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js apply`。[references/fast-path.md](../skills/run-x-longpost-create/references/fast-path.md) §2）に入った後は、assemble.js を回し直さない（apply-review.js が作業ファイルを書き換え、format-blocks と xl-check も回す。.txt から組み立て直すと当てた指摘が消える）

5. **置く**（xl-check が終了コード0（0 の中身は SKILL.md Step 8 の `xl-check.js` の行の注記。verify と check の2本だけではない）になり、前回までと重なる所を確かめてから行う。重なりは xl-check の中の `reach-learnings.js variety` が見る（WARN の件数は `xl-check.json` の `highlights.variety_warn`、中身は同じまとめの `work_dir` の `variety.txt`）。WARN は入り方・1行目の最初の言葉・締めの言い方だけで直し、上の2つの決まりのとおり assemble.js か apply-review.js で回し直す（どちらも最後に xl-check を回す）。直す材料が文字起こしに無い WARN は直さず、record の前にそう書き残す。読み方は [references/reach-variety-guide.md](../references/reach-variety-guide.md)）

```bash
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js --work-file "[作業ファイル]" --x-dir "[出力先]" --applied <ID,…> --skipped "<ID>:<理由>;…" [--long-only] [--out "[まとめ.json]"] [--log-usage]
node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js --work-file "[作業ファイル]" --x-dir "[出力先]" --learn-dir "[作業フォルダ]" [--long-only] [--out "[まとめ.json]"] [--log-usage]   # fast-path の回（fast-path.md §1 段8・§3）
```

`--x-dir` には §4.3 で解決した出力先を渡す。`XLP_NETA_FILE` で00ネタファイルを出力先の外に置いているときは `--neta-file "${XLP_NETA_FILE}"` も付ける（§4.1 と同じファイルを指す）。

place.js が中で回す順（まとめ JSON の `stopped_at` に出る段名。最初に終了コードが0でなかった段で止め、後は回さない）: 1 写す（same_date → record_check → copy → md5。名前（正規 basename）を変えずに出力先へ）→ 2 verify（写した先で verify-longpost。`--long-only` は Step 8 で付けたときだけ付ける）→ 3 snapshot（style-ledger で AIの初校を `<出力先>/_style/drafts/` に残す）→ 4 record（reach-learnings で届け方の学びを当てたか外したかを `<出力先>/_reach/applied/<投稿日>.json` に残す）→ 5 neta（update-neta-file で §4.6 の00ネタを更新。同じリンクが既にあれば追記しない）→ archive（`--archive` のときだけ）→ run_log（`--run-log` のときだけ）→ 使った記録（`--log-usage` のとき）。

- 4 の record に渡す ID: SKILL.md Step 1.6 の brief の「自分の表現」と「当てる」に出た ID のうち、このファイルにある種類（短文=投稿1〜9、長文=長文A）の ID は全部 `--applied` か `--skipped` のどちらかに入れる（brief の最後の行は「当てる」とだけ書くが、自分の表現の ID も要る）。漏れ・二重・正本に無い ID は終了コード2で、記録は書かれない（record_check の段で、出力先に何か書く前に止まる）。直して回し直す。fast-path の回は、書き手が書いた learn-*.txt を `--learn-dir` で渡す（`--applied`・`--skipped`・`--no-record` とは一緒に使えない。書き手の間で当てたと外したが分かれた ID があると何も書かずに終了コード2で、主が一方に決めて learn-*.txt を直す。読み方は place.js の冒頭）。Step 1.6 が終了コード1（学びの正本が無い）だった回は `--no-record` を付ける（record も同じ理由で1になる）。「自分の表現」と「当てる」がどちらも無しだった回も `--no-record` でよい。record には投稿ごとの書き出しの形と、置いた時点の重なり `variety` も残る（結果の `variety_warn` はその WARN の件数で、次の measure は読まない）。書き方の正本は [references/reach-learnings-guide.md](../references/reach-learnings-guide.md) §5
- 終了コード: 0 = 全段0 / 1 = 写した先の verify が不合格 / 2 = 引数の誤り・同じ日付の別の版がある・段が回せなかった。1 と 2 はまとめ JSON の `stopped_at` と `reason` を読む。md5 か verify で止まったときは、この回に写した分が出力先から戻されている（作業ファイルを直して回し直す）。snapshot から後で止まったときは戻さない（回し直すと same_date が写すのを飛ばして続ける）。same_date で止まったら出力先か `<出力先>/旧/` に同じ日付の版がある。作り直しの回（下）でなければ、どちらを残すか本人に聞く
- 試しに回すときは `--dry-run`（出力先・旧/・`<出力先>/_style`・`<出力先>/_reach`・00ネタに何も書かない）か、`--x-dir` で置き場を丸ごと向け替える

#### 既存の投稿を作り直すとき

1. 出力先の版を同じ名前で作業フォルダへ node で写し、md5 を控える。`[作業フォルダ]/before/` にも同じ名前でもう1つ写す（check の `--before` に渡す。こちらは直さない）
2. `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js collect --file "[作業ファイル]"` を回す（終了コード1の扱いは SKILL.md Step 8）
3. 作業ファイルを直し、SKILL.md の Step 7.8・8 を通す。check には `--before "[作業フォルダ]/before/[filename]"` を足す（この回は assemble.js を回さない。起点が出力先の版なので、.txt から組み立てると本人の手直しが消える）
4. 置くときは、手順5の place.js に `--overwrite-md5 <1で控えた md5>` を付ける。place.js の same_date の段が出力先の版の md5 と比べ、同じときだけ上書きして置く。違えば止まる（本人がその間に直している）。上書きせず、出力先の版から1をやり直す

### 4.6 00ネタファイル更新

#### 更新対象

```
${XLP_NETA_FILE}
```

（未設定時の解決は §4.1 と同じ。解決できなければ更新しないで止める）

#### 更新内容

§4.5.1 手順5「置く」の5（place.js の neta の段）で、リストの**最上部**（空のエントリの直下）に新しいエントリを追加する（Step 8 を通る前は書き換えない）：

```markdown
- [ ] [[X長文投稿-prompt作成 - YYYY-MM-DD_[タイトル]]]
```

#### 更新例

**Before:**
```markdown
- [ ] [[X長文投稿-prompt作成 - 2026-01-_]]

---

- [ ] [[X長文投稿-prompt作成 - 2026-01-14_AI開発で...]]
- [x] [[X長文投稿-prompt作成 - 2026-01-13_Claude CodeでSkill...]]
```

**After:**
```markdown
- [ ] [[X長文投稿-prompt作成 - 2026-01-_]]

---

- [ ] [[X長文投稿-prompt作成 - 2026-01-15_新しいタイトル]]
- [ ] [[X長文投稿-prompt作成 - 2026-01-14_AI開発で...]]
- [x] [[X長文投稿-prompt作成 - 2026-01-13_Claude CodeでSkill...]]
```

#### 過去ファイルをリネームする場合

既存の投稿ファイル名を変更するときは、**ファイル名と00ネタファイル内の `[[...]]` リンクを必ず同時に書き換える**（片方だけ直すと Obsidian のリンクが切れる）。

1. 00ネタファイルを読み、旧ファイル名を含む `[[X長文投稿-prompt作成 - YYYY-MM-DD_旧タイトル]]` の行を特定する
2. ファイル本体をリネームする
3. 同じ00ネタファイル内のリンクを新ファイル名に書き換える
4. リネーム後のファイルに `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --file <path> --strict-h2-count` を実行し、F3（ファイル名一致）が PASS することを確認する

### 4.7 チェックリスト

| 項目               | 基準                     |
| ------------------ | ------------------------ |
| 日付が正しいか     | 最新日付+1日             |
| ファイル名が正しいか | 命名規則に準拠。`generate-filename.js` が終了コード0 |
| 出力先が正しいか   | `${XLP_OUTPUT_DIR}/`（§4.3 の2段で解決） |
| 構造が正しいか     | `assemble.js` の中の `expand-template.js` で展開済み・`missingVars` が空（§4.5.1 手順1・2） |
| 出力前の事前検証   | 作業ファイル（`os.tmpdir()` の下の scratch・出力先と同じ正規 basename）で `assemble.js` が終了コード0（中の format-blocks・validate-headings を通り、xl-check も合格。§4.5.1 手順1〜4）。ここでは出力先へ写さない |
| 00ネタ更新されたか | リスト最上部に追記（§4.5.1 手順5「置く」の5＝place.js の neta の段。Step 8 を通った後） |
| 届け方の学びを当てて記録したか | 置く前: brief の「自分の表現」は毎回当てた。「前回までと変える所」に従い、隣り合う投稿（投稿1は前のファイルの最後の投稿）で書き出しの形と締めの言い方を同じにせず、1行目の最初の言葉を直前3本と変えた。xl-check の中の `reach-learnings.js variety` の WARN を読んで直すか、直さない理由を書き残した（§4.5.1 手順5「置く」の前置き）。置いた後: place.js の record の段（`reach-learnings.js record`）が終了コード0で、「自分の表現」と「当てる」の ID は `--applied` か `--skipped` のどちらかに全部入れた（fast-path の回は `--learn-dir` で learn-*.txt から入る。§4.5.1 手順5「置く」の4。Step 1.6 が1の回は対象外で `--no-record`。どちらも無しの回も `--no-record` でよい。読み方は [references/reach-learnings-guide.md](../references/reach-learnings-guide.md) §2） |
| **見出し構造の絶対ルール** | **`node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --file "[作業ファイル]" --strict-h2-count` が終了コード0** |
| **完成の判定** | **SKILL.md Step 8 の `verify-longpost.js --file` も終了コード0。置いた後の出力先のファイルでも0（§4.5.1 手順5の2＝place.js の verify の段）**（validate-headings は区切り線の閉じを見ない。[references/heading-structure-rules.md §3.3](../skills/run-x-longpost-create/references/heading-structure-rules.md)） |

#### 出力後の必須検証

作業ファイルを書き換えたら、必ず `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js --file "[作業ファイル]" --strict-h2-count` を回す（`--strict-h2-count` を付けないと H5「見出し2が3〜8個」が警告止まりで PASS 扱いになる。assemble.js では §4.5.1 手順4、apply-review.js apply の後は中の xl-check で回る。「既存の投稿を作り直すとき」に手で直したときは自分で回すか xl-check を回す）。出力先に置いた後の確かめは §4.5.1 手順5の2（place.js の verify の段の `verify-longpost.js`）。

主な FAIL と対処（全 check ID は [references/heading-structure-rules.md §3.4](../skills/run-x-longpost-create/references/heading-structure-rules.md)。終了コードの意味と対処は同じファイルの §3.6 の表にあり、1 のときは下表の check ID に従う）:

| check ID | 内容 | FAIL時の対処 |
|----------|------|-------------|
| H3 | 見出し1が50文字以内 | Phase 1.5 の x-longpost-create-title へ戻してリライト（切り捨て禁止） |
| H4 | 見出し1の後に見出し2が存在 | x-longpost-optimize-length へ戻して見出し2を3〜8個生成し直す |
| H9 | 見出し2の長さが12〜28字（警告） | x-longpost-optimize-length へ戻して長さを調整する |
| H10 | 見出し2が役割名（FAIL） | x-longpost-optimize-length へ戻して具体的な見出しへ書き換える |
| F1/F2/F3 | Bパターン先頭行・`# タイトル` セクション・ファイル名が見出し1と一致 | 見出し1と同一文字列（F3はサニタイズ後）に揃え直す |
| F4/F5/F6 | AとBの本文が一致（F4）・Bの1行に2文を詰めない（F5）・Bの見出しが `【】` で囲まれ、Aの見出し2と順序込みで一致（F6） | 長文Bを手で直さない。`node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js --file <path>` を回し直して長文Aから作り直す |

**出力先へ写すのと 00ネタファイル更新は、§4.5.1 手順5「置く」の place.js の中だけで行う（xl-check が終了コード0になり（0 の中身は SKILL.md Step 8 の `xl-check.js` の行の注記）、その中の `reach-learnings.js variety` で重なりを確かめた後）。完了報告は、place.js が終了コード0（置いた後の出力先のファイルで `verify-longpost.js` も0）になってから行う。**

---

## 5. 出力サマリー

スキル実行完了時に以下を報告する。「見出しの点検」は [references/heading-structure-rules.md](../skills/run-x-longpost-create/references/heading-structure-rules.md) §6.2 の結果で、投稿ファイルには書かない。

```
## 出力結果

- **ファイル**: `${XLP_OUTPUT_DIR}/X長文投稿-prompt作成 - 2026-01-15_[タイトル].md`
- **日付**: 2026-01-15
- **タイトル**: [生成されたタイトル]
- **文字数**: [投稿文の文字数]
- **スレッド数**: [分割数]（`x-longpost-split-thread` で分割した回のみ）
- **00ネタ更新**: 完了
- **届け方の学び**: 当てた [ID…（自分の表現も含む）] / 外した [ID: 理由…] / record の終了コード=[値]（Step 1.6 が終了コード1なら「学び無し」）
- **見出しの点検**:
  - 誰の、どの場面か: [タイトル・キャッチコピー・見出し2ごとに一言]
  - 見出し2を上から読んだ筋と持ち帰る気づき: [1行]
  - H11 の警告: [語と見出し。無ければ「なし」]
```
