# 速く作る順番（fast-path）

長文投稿 + 8投稿の回を、判定を変えずに短い時間で終えるための**順番と、同時に回せる所と、それを回すスクリプト（判定を持たない。次の段落）の呼び方**だけを書く。各手順の中身・規則・終了コードの読み方は [steps.md](steps.md) の各 Step と、そこから指す正本のまま（ここへ書き写さない。同じ規則を何か所にも書くと食い違うため）。

この1枚から呼んでよいスクリプトは、判断を持たずに既存のスクリプトを束ねるものだけ（`scripts/prep.js`（段1・段2 の決まった手順）・`scripts/xl-check.js`・`scripts/assemble.js`・`scripts/apply-review.js`（merge・list・apply と、見直す節を作業ファイルから切り出す target・構造化メモの控えを文字起こしと照らす quotes）・`scripts/place.js`・`scripts/role-pack.js`）。例外は次の2本。本人が post-material.json を渡した回だけ回す `scripts/read-post-material.js` は、読む側の決まり（schema の違い・auto_post など）に当たると止めるので判断を持たない型ではないが、材料の良し悪しは決めない（回し方の正本は [post-material-entry.md](post-material-entry.md)）。段8 まで進まずに止めた回だけ回す `scripts/log_usage.js` は、使った記録を書くだけで判定を持たない（§4。段8 まで進んだ回は place が呼ぶ）。合否は既存の検査が決め、どの指摘を採るか・どこを直すかは主（サブエージェントを立てるセッション）が決める。判定を変えずに決まった手順をまとめて回すスクリプトは足してよい（xl-check と同じ型: 既存のスクリプトを呼ぶか正本を逐語で写すだけで、判定を持たず、rc と JSON を返す）。足しても、下の表の判断は主に残す。

主が決めること（スクリプトはどれも決めない）:

| 決めること | 段 | 読むもの |
|---|---|---|
| list の番号のどれを採るか（unverified_quotes が付いた番号も含む） | 7 | list.json（§2「直し方」） |
| 当てられなかった行（rejected）を抜き直して出し直すか、外すか | 7 | apply の結果 JSON の rejected |
| タイトルへの指摘を手で直す（apply は当てない） | 7 | heading-structure-rules.md「2. タイトルの4箇所一致」とファイル名 |
| 書き手の間で当てたと外したが分かれた学びをどちらにするか（place が rc 2 で止まる。主が learn-*.txt を直す） | 8 | place のまとめ JSON |
| 控えに文字起こしと当たらない行があるとき（quotes が rc 1）、抜き直させるか `--drop` で外すか | 2 | quotes.json |
| variety の WARN を直すか（直す材料が文字起こしに無ければ直さず書き残す） | 5+6・7 | xl-check.json の highlights と [prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5「置く」の前置き |

§2・§3・§5・§6 は [fast-path-roles.md](fast-path-roles.md) にある（番号はそのまま）。§1 の右の列の Step は [steps.md](steps.md) にある（SKILL.md から移した節で、見出しは同じ）。

段7に入ったら fast-path-roles.md §2 の「直し方」「終わる条件」を読む（variety の WARN を直すときは [reach-variety-guide.md](../../../references/reach-variety-guide.md) も）。段8の place が learn-*.txt で rc 2 を返したら、1行の形は fast-path-roles.md §3「届け方の学び」にある。

主（サブエージェントを立てるセッション）は、長文A・投稿1〜9の本文を Read しない。扱うのはパス・rc・まとめの JSON（assemble.json・xl-check.json・quotes.json・list.json・apply の結果 JSON・place のまとめ）と指摘の件数だけで、本文を読むのは書き手と見直し役。タイトルを手で直すときは、タイトルの出る行だけを開く。

暦に無い日付（例 `2026-99-99`）の予約分のファイルは、スクリプトが自動で外す。`--exclude-date 2026-99-99` を足す回避は要らない。

## 1. 順番

| 段 | すること（同じ段の中は同時に回す。「終わったら」「届いたら」と書いた所だけは順に回す） | steps.md |
|---|---|---|
| 1 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/prep.js --transcript 〔文字起こし〕 --work 〔作業フォルダ〕`（文字起こしが無い回は `--no-transcript`。作業フォルダはボルトの外に取り、無ければ prep が作る）で、段1 と段2 の決まった手順を1本で回す（数秒で終わる）: 作成日の決定 → transcript.txt と times.txt → ここから段2: extract-recent-style と reach-learnings brief を同時に → materials.txt（【書き手へ渡す材料】と、brief の前置きと3節。案内の設定がある回は最後に【動画とホームページへの案内】）と brief-vars.json → role-pack brief の memo・style・long-a・themes を同時に。値は `〔作業フォルダ〕/prep.json` で読み、style-report.txt と reach-brief.txt は Read しない。rc 2 なら prep.json の stopped_at と reason を見て（子の出力は `〔作業フォルダ〕/logs/`）、直してから `--overwrite` を付けて同じ作業フォルダで回し直す | Step 1・1.5・1.6 |
| 2 | prep が rc 0 なら、brief-memo.txt と brief-style.txt で構造化メモの担当（§5.6）と書き方の担当（§5.7）を同時に立てる（段3 の brief-long-a.txt・brief-themes.txt も prep が作ってある）。段8 に付けるのは prep.json の learnings.place_flag（`--learn-dir` か `--no-record`。null なら learnings.other_lines を見て主が決める）。構造化メモが届いたら `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js quotes --work 〔作業フォルダ〕 --out 〔作業フォルダ〕/quotes.json` で、控えの phrases・scenes・steps が文字起こしの原文どおりかを照らす（notspoken は照らさない）。rc=1 なら、構造化メモの担当に抜き直させるか、`--drop` を付けて回し直して外すかを主が決める | Step 0 |
| 3 | 長文Aの書き手（§5.1）とテーマ割りの担当（§5.8）を同時に立てる。本人がキャッチコピーを渡した回（post-material の案を本人が選んだ回も）は、brief-vars.json に `"catchcopy": "〔キャッチコピー1行〕"` を足した `brief-vars-cc.json` で `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js brief --role long-a --vars 〔作業フォルダ〕/brief-vars-cc.json --out 〔作業フォルダ〕/brief-long-a.txt` を回し直してから長文Aの書き手を立てる（渡されない回は prep が作った brief-long-a.txt のままで、キャッチコピーの穴は既定の「なし」）。`catchcopy` の値は1行の文字列にし、空（空白だけも）・改行・`<` と `>` で字を挟んだ形（`<…>`。穴の残りとみなされる。`<` だけ・`>` だけは通る）を入れない（どれかがあると role-pack が rc 2 で止まる。主が直すのは字の形だけで、改行は外して1行につなぎ、半角の `<` `>` は `〈` `〉` に置き換える（xl-check.js の oneLine と同じ置き換え。全角の `＜` `＞` はタイトルへ入ると図解の文字の検査 VA-C08 で止まる）。直した1行を本人に示して回し直す（返事は待たない。本人が別の1行を返したら、その1行で回し直す）。空のときと、字の形を変えるだけでは済まず言葉を変える直しが要るときは、主が書き換えずに本人に聞く）。テーマ割りが届いたら、brief-vars.json に `"N": "1", "M": "4"` を足した `brief-vars-1-4.json` と、`"N": "5", "M": "8"` を足した `brief-vars-5-8.json` で `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js brief --role posts --vars 〔作業フォルダ〕/brief-vars-1-4.json --formats 〔担当の型〕 --pack 〔作業フォルダ〕/pack-posts-1-4.txt --out 〔作業フォルダ〕/brief-posts-1-4.txt`（5〜8も同じ形）を回し、投稿1〜4と投稿5〜8の書き手を同時に立てる（各4本、§5.2）。型はテーマ割りの控えから取る | 長文A: Step 2〜6 ／ テーマ割りと投稿1〜8: [prompts/x-longpost-create-multi-posts.md](../../../prompts/x-longpost-create-multi-posts.md) §5.1〜5.2 |
| 4 | 長文Aが届いたら、投稿9（§5.9）を立てる。長文Aと投稿1〜8がそろったら、アイデアコンパスとハッシュタグの担当（§5.10）を立てる（投稿9は待たない。長文だけの回は長文Aが届いたら立てる）。brief は `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/role-pack.js brief --role post9 --vars 〔作業フォルダ〕/brief-vars.json --out 〔作業フォルダ〕/brief-post9.txt`（`--role compass` も同じ形）を回す。どれも作業フォルダの .txt に書くだけで、ファイルには段5+6で入る | Step 7.4・7.5・7 |
| 5+6 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/assemble.js --work 〔作業フォルダ〕 --date 〔作成日〕`。ファイル名 → テンプレート展開 → 投稿9とアイデアコンパスを入れる → format-blocks（長文BをAから作る）→ validate-headings → xl-check を、この順に1本で回す。値は `〔作業フォルダ〕/assemble.json` と `xl-check.json` で読む。rc=1 なら、当たる .txt（long-a.txt・posts-N-M.txt・post9.txt など）を直して回し直す。作業ファイルを手で直していなければ `--overwrite` は要らない | Step 7・7.4・7.5・7.8・8 |
| 7 | 見直し（§2）。`node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js target --file 〔作業ファイル〕 --out 〔作業フォルダ〕/rv-target.txt` で長文A・投稿1〜9を切り出し、assemble が書いた `brief-vars-rv.json`（brief-vars.json に段5+6の xl-check の値を足したもの）で `brief --role rv-match` と `--role rv-reader` を回して、2役を同時に立てる（§5.3）。届いたら `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js merge --fixes 〔作業フォルダ〕/rv1-照らし合わせ役.txt,〔作業フォルダ〕/rv1-読み手役.txt --out 〔作業フォルダ〕/merged.txt` → `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js list --fixes 〔作業フォルダ〕/merged.txt --file 〔作業ファイル〕 --transcript 〔作業フォルダ〕/transcript.txt --out 〔作業フォルダ〕/list.json`。主が採る番号を選び（§2「直し方」）、`node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js apply --file 〔作業ファイル〕 --fixes 〔作業フォルダ〕/merged.txt --take 〔番号,…〕 --transcript 〔作業フォルダ〕/transcript.txt --out 〔作業フォルダ〕/apply-1.json`。2回目（§5.4）は `brief --role rv2` を回す（apply が rv2-target.txt と rv2-transcript.txt を書き、brief-vars-rv.json の `xl_values` を直した後の xl-check の値にしている）。本人が回数を指定した回で1回目が0件だった（apply を回していない、または apply で当てた指摘が0件だった）ときは、先に `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js target --file 〔作業ファイル〕 --out 〔作業フォルダ〕/rv2-target.txt --zero-round --transcript 〔作業フォルダ〕/transcript.txt --transcript-out 〔作業フォルダ〕/rv2-transcript.txt` を回す。届いたら同じ形で list → apply（`--fixes` は rv2.txt、`--out` は apply-2.json）。新しい目（§5.5）は、最後の apply の後に `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/apply-review.js target --file 〔作業ファイル〕 --out 〔作業フォルダ〕/rv3-target.txt` を回してから `brief --role rv3` を回す（apply が書いた adopted.txt が brief に入る）。届いたら list → apply（`--fixes` は rv3.txt、`--out` は次の番号の apply-N.json）。タイトルへの指摘は、最後の apply の後に主が手で直し（ファイル名も変わるため最後に。[heading-structure-rules.md](heading-structure-rules.md)「2. タイトルの4箇所一致」とファイル名）、`node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/xl-check.js --file 〔作業ファイル〕 --out 〔作業フォルダ〕/xl-check.json` を回し直す（作業フォルダに crosslinks.json がある回は `--crosslinks 〔作業フォルダ〕/crosslinks.json` も付ける）。この段に入った後は assemble を回し直さない（直しは作業ファイルに当てているので、.txt から組み立て直すと消える）。brief は、見直し役が読む切り出し（rv-target.txt・rv3-target.txt・rv2-target.txt）が無いと止まり、rv-target.txt と rv3-target.txt は target の後に作業ファイルが変わっていても止まる（どちらも vars の誤りと同じ rc 2）ので、切り出しを書いたコマンド（target か apply）を回し直す。控えが無いときは止めずに WARN（控えが無いので新しさを確かめていない）を出すので、そのときは target で切り出し直す | — |
| 8 | `node ${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/place.js --work-file 〔作業ファイル〕 --learn-dir 〔作業フォルダ〕 --archive --run-log 〔作業フォルダ〕/times.txt --log-usage`。同じ日付の版が無いか → 学びの記録の点検 → 出力先へ写す → md5 → 写した先で verify → style-ledger snapshot → reach-learnings record → 00ネタ更新 → 基準日の14日前より前の投稿を <出力先>/旧/ へ → 時間の記録（§4）→ 使った記録（log_usage）を、この順に1本で回す（書き込みが続くので同時に回さない）。`--learn-dir` は書き手の学びのファイル（§3 の learn-*.txt）を読んで、当てた ID と外した ID に分けて record に渡す。書き手の間で当てたと外したが分かれた ID があると、何も書かずに rc 2 で止まる（分かれた ID とファイル名・行番号が返る）ので、主がどちらにするかを決めて learn-*.txt を直し、回し直す。形に合わない行も rc 2 で止まり、ファイル名と行番号が返る。段2の reach-learnings brief が rc=1 の回（学びが無い回）と、brief の「自分の表現」と「当てる」がどちらも無しの回は、`--learn-dir` の代わりに `--no-record` を付ける | Step 8・[prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) §4.5.1 手順5 |

- 動画とホームページへの案内: 段1で prep が URL を拾い、段3・段4の書き手が案内文を書き、段5+6・段7の xl-check が見る。正本は [crosslinks-guide.md](crosslinks-guide.md)（段の表は §7）。設定が無い出力先では何も起きない。prep.json の `warn` に「動画の案内は省く」がある回は、その理由を最後の報告に書く
- 主がサブエージェントに渡すのは「〔brief のパス〕を読んで、その通りに進める」の1行だけ。brief は §5 の雛形の穴を、brief-vars-*.json の値と role-reading.json の既定値で埋めたもの。書き手の役（§5.1・5.2・5.7〜5.10）は、読む節を正本から1字も変えずに切り出した pack のパスも入る
- brief-vars-*.json のキーは role-reading.json の vars。既定値のあるキー（transcript・memo・hikae4・voice_long・voice_short・themes・rv1・long_a・short_posts・catchcopy）は書かなくてよい。assemble が書く vars.json とは別のファイルにする。brief-vars-rv.json だけは、assemble が brief-vars.json に xl-check の値を足して書き、apply が `xl_values` を書き換える（主は書かない。§1 段7）
- 投稿を2人で書くので、投稿4と投稿5は互いを見ずに書かれる。この2本の重なりは段5+6の xl-check の variety で見て、WARN があれば段7でまとめて直す
- 長文だけの回: 段2の短文用の書き方・段3のテーマ割りと投稿1〜8・段4の投稿9を省き、prep・assemble・apply-review の apply と target・place に `--long-only` を付ける（prep は themes の brief を作らない）
- 8投稿だけの回: xl-check は使わない（verify-longpost は長文のファイルを前提にしているため）。xl-check と verify を中で回す assemble・apply-review・place も、prep（作る brief の組が違う）も使わない。extract と brief を同時に回し、書いた後は steps.md Step 0 の「8投稿のみ」のとおり
- 本人が post-material.json（毎朝の分析の材料）のパスを渡した回: 段1の prep が rc 0 になった後、段2で担当を立てる前に、[post-material-entry.md](post-material-entry.md) のとおりに1回読む。コマンド・決まり・rc の読み方はそちらが正本で、この1枚には写さない。材料は本人に示すだけで、materials.txt・各段の手順は変えない。本人が案を選んだ回だけ、選んだ文を段3の `catchcopy` で長文Aの書き手へ渡す（ほかの brief には入れない）

## 4. 時間の記録

段ごとの始めの時刻を作業フォルダの `times.txt` に1行ずつ書く（`段3 HH:MM` の形。秒まで書くなら HH:MM:SS。段1・段2 の行は prep が書く）。段8の place を回す直前に `終わり HH:MM` の1行を書く。段8で `place.js --run-log 〔作業フォルダ〕/times.txt` に渡すと、times.txt の各行と、時刻のある行から次の時刻のある行までの分・合計の分（total_minutes）・place の段ごとの ms が `<出力先>/_reach/runs/〔投稿日〕.json` に残る（place のそれまでの段が全部 rc 0 のときだけ。同じ名前で place.js の形でないファイルが先にあれば `〔投稿日〕.place.json` に書く）。place が途中の段で止まった回（`--dry-run` を除く）は、times.txt の中身・止めた段・理由・そこまでの段ごとの ms が `〔投稿日〕.stopped.json` に残る。place の後に足した行は残らない。段8 まで進まずに止めた回は place が回らないので、[SKILL.md](../SKILL.md)「フィードバック（必須）」の failure のコマンドを回す。出力サマリーには段ごとの分数を添える。比べる基準の数と、これまでの版の効果の記録は [changelog.md](../../../references/vault-history/changelog.md) にある。

時刻のある行の後ろに、次を1行ずつ書く。この行には時刻を書かない（`数:数` の形があると時刻として読まれ、分の計算に入る）。

- 自動要約の回数を役ごとに。数は各役の返答の「要約N回」から取る（起きていなければ0回）。返答に無い・数えられなかった役は「未計測」と書き、0回と書かない
- 立てたサブエージェントの数（役ごとと合計）

見直し役ごとの採った指摘の数は times.txt に書かない。place が times.txt と同じフォルダの assemble.json と apply-*.json から数えて、runs/〔投稿日〕.json の review に入れる（数え方は place.js の冒頭）。
