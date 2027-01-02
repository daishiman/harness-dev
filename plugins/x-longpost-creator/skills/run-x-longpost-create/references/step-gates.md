# 各 Step の要点と合否を決めるコマンド

SKILL.md から移した、各 Step の要点と合否を決めるコマンドの一覧。Step の詳しい手順・規則・終了コードの読み方の正本は [steps.md](steps.md) で、食い違ったら steps.md を正としてこちらを直す。
ほかのファイルが「SKILL.md の Step N」「SKILL.md「ベストプラクティス」」と書いている所は、このファイルではなく [steps.md](steps.md) の同じ見出しを指す。

## Step ごとの要点と合否

作業ファイルと部品の `.txt` は、すべて作業フォルダ（scratch）に置く。

### 【文字起こし入力時のみ】Step 0 の要点: 文字起こし構造化（LLM）
- `${XLP_PROMPTS_DIR}/x-longpost-structure-transcript.md` → 文字起こしをフィラー除去・書き言葉変換・構造化メモへ変換
- 出力した構造化メモを、以降の Step 2 で「メモ」として使用する
- 8投稿のみ作成する場合は本スキルではなく `run-x-multipost-create` を使う

### Step 1 の要点: 日付計算（スクリプト）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/calculate-next-date.js" --neta-file "${XLP_NETA_FILE}"
```

### Step 1.5 の要点: 直近3日分の書き方を読む（スクリプト・毎回必須）
```bash
# --exclude-date には今回作る投稿の日付を渡す（下書き自身を学ばないため）。台帳の collect が先に自動で走る
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-recent-style.js" --exclude-date "[Step 1 の作成日]" --report "[作業フォルダ]/recent-style.txt"
```

- レポート冒頭の【書き手へ渡す材料】を、文章を書く書き手（x-longpost-apply-style-genome / x-longpost-optimize-length / x-longpost-create-multi-posts / x-longpost-short-post-optimizer 等を読んで書く担当）に渡す
- 書き手は書く前に「今回守る本人の書き方」を5〜8行書き出してから書く（手順の正本は [x-longpost-apply-style-genome.md](../../../prompts/x-longpost-apply-style-genome.md) §5.1。fast-path の回は段2で1回だけ作り、書き手全員に渡す）
- 終了コードの読み方は [references/resource-map.md](resource-map.md)「語尾と言い回しのスクリプト」（台帳の collect が失敗しても extract は止まらない）

### Step 1.6 の要点: 届け方の学びを読む（スクリプト・毎回必須）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js" brief --out "[作業フォルダ]/brief.txt"   # 0=学びあり / 1=学びが無い（学び無しで作り、そう報告する）/ 2=回せなかった（引数の誤り・入力が壊れている・出力先が決まらない。学びの有無ではない）/ 3=想定外の失敗
```

- 当てるのは3か所だけ: 書き出し（短文は1〜2行目、長文は題名と本文の最初の1〜2行）・段の並び・終わり方。言葉は文字起こしと本人の声から取り、学びのために言葉を足さない・替えない。brief の「自分の表現」（毎回当てる）・「当てる」・「前回までと変える所」（隣り合う投稿で書き出しの形と締めの言い方を同じにしない。1行目の最初の言葉は直前3本と変える。投稿1は前のファイルの最後の投稿と比べる。書いた後に Step 8 の variety で確かめる）の3つの節は【書き手へ渡す材料】と一緒に書き手へ渡す
- 優先は「文字起こしの中身 > 本人の声 > 学び」。ぶつかったら学びを外し、理由を Step 8 の record の `--skipped` に残す。正本は [../../references/reach-learnings-guide.md](../../../references/reach-learnings-guide.md)

### Step 2-3 の要点: 入力解析（Phase 1・LLM）
- `x-longpost-parse-input.md` → 構成要素抽出とキャッチコピー3案（メモ = 手動メモ or x-longpost-structure-transcript の出力。キャッチコピーを渡されたときはそれを核にする）
- `x-longpost-resolve-contradictions.md` → 矛盾解決

### Step 4 の要点: タイトル作成（Phase 1.5・LLM + スクリプト）
- `x-longpost-create-title.md` → 3案生成・最適選定
- `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-title.js" --title "[タイトル案]"` を3案すべてに実行。PASSしない案は次へ渡さない
- ここで確定した文字列が唯一のタイトル。以降の見出し1・長文Bの先頭行・`# タイトル` セクション・ファイル名で一字一句そのまま使う

### Step 5 の要点: 文章生成（Phase 2・LLM）
- `x-longpost-apply-style-genome.md` → スタイル適用（見出しは出力しない）
- `x-longpost-optimize-length.md` → 2パターン生成・見出し2作成（タイトルは作らない。Step 4 の確定タイトルをそのまま見出し1に置く）
- 書き手には Step 1.5 の【書き手へ渡す材料】と、Step 1.6 の brief の3つの節を渡す
- 動画と問い合わせ先への案内（長文A・投稿9）は [crosslinks-guide.md](crosslinks-guide.md) §7 の手順で入れる

### Step 6 の要点: 文字数・見出し構造検証（スクリプト）
```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js" --text "[生成された投稿文]" --min 1800 --max 2500
# 見出し1の50文字・見出し2の存在（3〜8個）を検証（PASSするまで出力へ進まない）
# --text には「# タイトル」行を含むパターンA全文を渡す（--title は必須）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js" --text "[# タイトル 行を含むパターンA全文]" --title "[Step 4 の確定タイトル]" --strict-h2-count
```

- count-chars.js は範囲外で終了コード1（`validation.isValid` も false）。validate-headings.js は違反で終了コード1。`--strict-h2-count` を外すと見出し2の個数が警告だけになり 0 のまま通る
- 見出し（タイトル・キャッチコピー・見出し2）には語尾の規則を当てない。目的（認知を広げる）と点検の4項目は [references/heading-structure-rules.md](heading-structure-rules.md) §6 で見る。結果は出力サマリー（[x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §5）に書き添え、投稿ファイルには書かない。H11 は警告で、終了コードを変えない

### Step 7 の要点: 出力（スクリプト + LLM）

出力手順の唯一の実体の置き場と正規配置の条件は、[SKILL.md](../SKILL.md) 本体の「実行手順」に残した段落にある（steps.md の同じ見出しではない）。

テンプレート展開 → format-blocks（長文Aから長文Bを作る）→ validate-headings --file は、`os.tmpdir()` の下の作業フォルダで出力先と同じファイル名のまま回す。ここでは出力先に写さない。Step 7.4〜8 もこの作業ファイルの上で行い、出力先へ置くのは Step 8 を通った後だけ（検証前の版を自動コミットに乗せない）。vars.json の `{{ハッシュタグ}}` には、ここで10個を作って渡す（空文字は Step 8 の H1・H3 で FAIL。作り方の正本は output-file の §4.4 の表の下）。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-filename.js" --date "[作成日]" --title "[タイトル]"   # 1=50文字超（stderr の JSON の error に字数。切り詰めずリライトへ戻す）か、出力先が決まらない（stderr「出力先ディレクトリを解決できません」。先に XLP_OUTPUT_DIR・XLP_VAULT_ROOT か --output-dir を確かめる）か、--title が空白だけ / 2=--date・--title が無い、--date が YYYY-MM-DD でない
# fast-path の回は、ファイル名から Step 7.4・7.5・7.6 の差し込み・Step 7.8 の format-blocks・Step 8 の xl-check までを次の1本で回す（入力は作業フォルダの long-a.txt などの .txt）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js" --work "[作業フォルダ]" --date "[作成日]" [--long-only]   # 0=組み立てて xl-check が0 / 1=xl-check が1（作業ファイルは残す）/ 2=入力の欠け・missingVars・回せなかった（debate.txt・debate-why.txt の欠け・形の誤り・check-debate が0でないときも2。assemble-logs/check-debate.txt を見る）。手で直した作業ファイルは上書きせず2
```

- スレッド分割は本人が求めた回だけ足す。手順の正本は [steps.md](steps.md) Step 7

### Step 7.4 の要点: 投稿9｜要約型（Phase 3.4・LLM + スクリプト）
- 長文パターンA確定後に `x-longpost-create-multi-posts.md` §5.3.5 → 長文Aの要点を400〜499文字（空白・改行を除く）で要約（新規主張なし）。作業フォルダの `post9.txt`（`## 投稿9｜要約型` → `**テーマ**: …` → コードブロック）に書き、assemble.js が作業ファイルの `# 投稿文（短文）` の投稿8の後へ `---` で区切って差し込む（長文だけの回は投稿9を作らず、`--long-only` の assemble.js も post9.txt を読まない）
- `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/count-chars.js" --text "[投稿9本文]" --min 400 --max 499` がPASSするまで出力を確定しない（範囲外は終了コード1）。長文投稿を作らない8投稿単独ワークフローでは実行しない

### Step 7.5 の要点: アイデアコンパス生成（LLM）
- `x-longpost-generate-idea-compass.md` → 投稿テーマと00ネタファイルから4方角×3ノート（計12）を選定
- 作業フォルダの `ic.txt`（`key:: [[…]]` の行。方角の間は空行）に書き、assemble.js が作業ファイルの `# Idea Compass` セクションへ差し込む（手順の正本は [x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1）

### Step 7.6 の要点: 賛否・問いかけ短文（LLM + スクリプト）
- 長文Aと同じ時に問い1〜5 を5本作る（長文だけの回も作る）。型・形・賛否の確かめ・出力の形の正本は [debate-post-formats.md](../../../references/debate-post-formats.md)。作業フォルダの `debate.txt` と `debate-why.txt` に書き、assemble.js が `# 投稿文（長文）` の後へ `# 投稿文（賛否・問いかけ）` の節として差し込む（手順の正本は [steps.md](steps.md) Step 7.6）
- `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-debate.js" --why "[debate-why.txt]" --debate "[debate.txt]" --body --out "[作業フォルダ]/check-debate.txt"` が0になるまで直す（1=不合格 / 2=回せなかった）。assemble.js は debate.txt・debate-why.txt の欠け・形の誤り・check-debate が0でないときに2で止まる

### Step 7.8 の要点: 改行と塊の整え直し（スクリプト・必須）
長文Bは Step 7 で format-blocks が作っている。ここは投稿9とアイデアコンパスと問い1〜5を入れた後、セクションが全部揃ってからの整え直し。長文Aは触らず、短文の詰まった行と長文Bだけが書き換わる。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js" --file "[作業ファイル]" --check   # まず測る（書き換えなし）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/format-blocks.js" --file "[作業ファイル]"           # 目安を外れていたら整形（長文BはAから作り直す）
```

- **本人が手で直しているのは出力先に置いた版で、その長文Aが正本になる。** 作り直すときは出力先の版を作業フォルダへ写して起点にし、置く前に md5 で出力先の版が変わっていないか確かめる（控えた md5 を place.js の `--overwrite-md5` に渡すと、出力先の版がその md5 のときだけ上書きする。[x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1「既存の投稿を作り直すとき」。古い下書きで上書きすると手直しが消える）
- 長文Bは整形のたびに長文Aから作り直すので、Bは手で直さずAを直す（Bへの手直しは整形で黙って消える）
- `--check` の終了コード0は測れたという意味で、目安に収まったという意味ではない。収まったかは出た数値を [references/writing-guidelines.md](writing-guidelines.md) §7「塊・改行の数値基準」（目安の正本）と見比べて決める

### Step 8 の要点: 最終検証と配置（スクリプト・ここを通るまで完了と呼ばない）
```bash
# --long-only は短文を作らない回に付ける。短文を見る項目（S1・S2・S3-1〜S3-9・S4・S5・BR1・BR3・BR6・BR7）を対象外にし、そのときの 0 は対象外を除いた項目がすべて PASS の意味
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/xl-check.js" --file "[作業ファイル]" --out "[作業フォルダ]/xl-check.json" [--long-only] [--crosslinks "[文字起こしファイル]"]   # --crosslinks は動画とホームページへの案内を見る（crosslinks-guide.md §7）。 verify・check・投稿9の字数・validate-headings・check-no-emoji・variety・format-blocks --check を同時に回す。0=全部合格 / 1=不合格あり / 2=回せなかった（回せなかった検査が1つでもあれば、不合格の検査があっても2。測っている間にファイルが変わったときも2）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-headings.js" --file "[作業ファイル]" --title "[Step 4 の確定タイトル]" --strict-h2-count   # xl-check の中の validate-headings は --title を付けない（--strict-h2-count は付く）ので、H8 のタイトル一致はこの1回で見る。0=PASS / 1=違反あり / 2=引数の誤り / 3=ファイルが読めない・パターンA直後のコードブロックが無い
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/verify-longpost.js" --file "[作業ファイル]" --out "[作業フォルダ]/verify.txt" [--long-only]   # 単独で回すとき（xl-check の中でも同じ判定で走る）。0=全項目PASS / 1=FAILあり / 2=回せなかった。問い1〜5 は Q0〜Q11 で見る（--long-only でも見る。Q10・Q11 は WARN）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-recent-style.js" --file "[作業ファイル]" --out "[作業フォルダ]/crs.txt"   # 語尾と言い回し。0=FAIL なし / 1=FAIL あり / 2=回せなかった（分け方は [steps.md](steps.md) Step 8 の同じコマンドの注記）。投稿1〜8の V3 の WARN も0にする（その回の言葉に戻すか、その文を削る。言葉を足して消さない）。V1・V2 は表示だけ
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/reach-learnings.js" variety --file "[作業ファイル]" --out "[作業フォルダ]/variety.txt"   # 0=重なりがあっても止めない（WARN を読む）/ 1=投稿が見つからない / 2=回せなかった（--file・下書きが無い、投稿日が分からない、出力先が決まらない）/ 3=想定外の失敗
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js" --work-file "[作業ファイル]" --applied <ID,…> --skipped "<ID>:<理由>;…" --archive --run-log "[作業フォルダ]/times.txt" --out "[作業フォルダ]/place.json" [--long-only] [--log-usage]   # 0=全段0 / 1=verify が1 / 2=回せなかった（引数の誤り・出力先が決まらないときは何も書かず、まとめ JSON だけ。同じ日付の別の版・段が回せないときも 2 で、md5 か verify で止まったら写した分を戻す）
```

- **完了の条件**: xl-check が 0（verify-longpost の FAIL 0件（問い1〜5 の Q0〜Q9 も入る）・check-recent-style の FAIL 0件・投稿1〜8 の V3 の WARN 0件・見出し・絵文字・投稿9 400〜499字・`--crosslinks` を渡した回は check-crosslinks の FAIL 0件）、上の validate-headings（`--title`・`--strict-h2-count`）が 0、variety の WARN を読んで直したか直さない理由を残した、place.js が 0。check のほかの WARN・variety の WARN・塊の目安外れは合否に入れないので、まとめの highlights を読んで決める
- 出力先に過去の投稿が無いと check-recent-style は終了コード 2（比べる相手がいない）で止まり、xl-check も 2（`回せなかった: crs`）になる。ほかの検査は回るので、まとめの不合格の欄を読んで直す。1本目は語尾と言い回しを人が確かめる
- variety の WARN があれば入り方・1行目の最初の言葉・締めの言い方だけ直し、xl-check（単独なら verify と check）を回し直してから置く。材料が無くて直さない WARN は理由を残す（読み方は [../../references/reach-variety-guide.md](../../../references/reach-variety-guide.md)）
- place.js は「置く」を1本で、この順に回す（正本は [x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5）: 同じ日付の版が無いか → 学びの記録の点検（出力先に何か書く前に ID の漏れ・二重を見る）→ 出力先へ写す → md5 → 写した先で verify → style-ledger snapshot --file → reach-learnings record → 00ネタ更新 → 旧/ へ移す → 時間の記録 → 使った記録（`--log-usage` のとき）。fast-path の回は `--applied`・`--skipped` の代わりに `--learn-dir "[作業フォルダ]"`（書き手の learn-*.txt を読む。[references/fast-path-roles.md](fast-path-roles.md) §3）
- record: Step 1.6 の「自分の表現」と「当てる」の ID は全部 applied か skipped のどちらかへ。漏れ・二重・知らない ID は 2。brief が 1 の回は回さない（place.js では `--no-record`）。`--archive` は基準日（作業ファイル名の日付。回した日でない）の14日前より前の投稿を `<出力先>/旧/` 直下へ移す（予約分・暦に無い日付・0000-00-00 のネタ一覧・日付の無いファイルは残す）。まとめに出たパスつきリンクは 旧/ 付きに直す
- 既存の投稿をAIが作り直すときは、[x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1「既存の投稿を作り直すとき」の順で行う（出力先の版を作業フォルダへ写す → `style-ledger.js collect --file` → 直す → check に `--before` を足して比べる。本人の言い方が避ける側へ戻ると FAIL）。collect の終了コード1は初校が無い回という意味で、失敗ではないのでそのまま作り直しへ進む
- Step 8 を通したら `node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/style-ledger.js" candidates --out "[作業フォルダ]/candidates.txt"` を回し（終了コードの読み方は [references/resource-map.md](resource-map.md)「語尾と言い回しのスクリプト」）、新しく2日以上出た向きを本人に見せる。本人が認めた向きだけを `<出力先>/_style/style-rules-confirmed.json` に足す（流れは [references/resource-map.md](resource-map.md)「手直しの台帳の流れ」）
- FAILが出たら該当セクションを直して Step 7.8 からやり直す。件数を報告するときは分母（検査項目数）も添える
- BR5（長文Bの塊あたりの行数）で落ちたら、長文Bは手で直さない。長文Aの1行だけの塊を前後の塊とつなぎ、format-blocks をかけ直す。Aを直したので、見出しの4か所一致と長文Aの塊あたりの行数の目安（[references/writing-guidelines.md](writing-guidelines.md) §7「塊・改行の数値基準」）も一緒に確かめる

## 書き方の決まりの置き場

- 「すべきこと｜避けるべきこと」の表・「禁止表現リスト（見出し・本文）」・「見出し作成のガイドライン」は [steps.md](steps.md)「ベストプラクティス」にある（長文Aの書き手と照らし合わせ役の role-pack もそこから切り出す）
- 禁止表現の正本は [references/title-guidelines.md §3.3](../../../references/title-guidelines.md)（タイトル用は §3.3.1、本文用は §3.3.2）。タイトル案の禁止表現は Step 4 の `validate-title.js`（T5）が検出する
- 見出しの作成手順とセクション別の例は [references/heading-title-guide.md](heading-title-guide.md)。H10 が使う役割名の一覧の正本は `scripts/style-profile-lib.js` の `NG_ROLE_HEADINGS`
