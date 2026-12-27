# 分析の材料を読む入口（post-material.json）

毎朝の SNS 分析（post-material.json を書く側）は、X と YouTube の分析の結果から「次に書く1本の材料」を `post-material.json` にまとめる。このファイルは、その材料を本スキルが読むときの手順の正本。

- 読むのは、本人が post-material.json のパスを渡した回だけ（引数 `--post-material <path>`）。本スキルからファイルを探しに行かない。渡されなければ、この手順は丸ごと飛ばす
- 読んでも投稿はしない。書く・置く・投稿するの流れは、渡されなかった回と同じ
- 形（schema `post-material/1`）と「読む側の決まり」の正本は書く側の取り決めで、この plugin には写さない。取り決めが変わったら、`scripts/read-post-material.js`・このファイル・read-post-material.js の試験を一緒に直す

## 1. 回す段

日付を決めた後（steps.md Step 1。fast-path では段1の prep が rc 0 になり、`prep.json` に作成日が入った後）、書き手を立てる前（fast-path では段2で構造化メモと書き方の担当を立てる前）に1回だけ回す。

```bash
mkdir -p 〔作業フォルダ〕
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/read-post-material.js" \
  --file 〔本人が渡した post-material.json〕 --date 〔作る回の日付 YYYY-MM-DD〕 \
  --out 〔作業フォルダ〕/post-material-read.json \
  2> 〔作業フォルダ〕/post-material-read.err.txt
```

- `--date` は Step 1 で決めた作成日（ファイル名に入る日付）を渡す
- 値は `--out` のファイルで読む（stdout と同じ JSON）。`--out` は .json にする（ほかの拡張子は `bad-args`。`--file` と同じパスのときも、入力を上書きしないよう `bad-args`。フォルダへのリンクを挟んで同じファイルを指す書き方も同じ）。置き先のフォルダが無ければ作る。`--out` に書かれるのは rc 0・1 と、rc 2 のうち `bad-args` 以外のとき。`bad-args` と rc 3 の `unexpected` は stderr にだけ出て `--out` は書かれないので、stderr を `post-material-read.err.txt` に落として読む
- 1行目の `mkdir -p` は `2>` のため。`--out` の置き先はスクリプトが作るが、`2>` の向け先はシェルが開くので、フォルダが無いとシェルが rc 1 で止まり、node は起動しない（スクリプトの rc 1「材料なし」と見分けられない）。fast-path では段1 の prep が作業フォルダを作っている
- 古いとみなす幅は `--max-age-days`（既定 3）。本人が幅を言った回だけ変える

## 2. 読む側の決まりと、スクリプトの返し方

| 決まり | read-post-material.js がすること | rc |
|---|---|---|
| 1. `schema` が `post-material/1` でなければ読まずに止める（知らない版を推測で読まない） | `reason: "schema-mismatch"` を返し、中身を返さない | 2 |
| 2. `auto_post` が false でなければ読まずに止める | `reason: "auto-post-not-false"` を返し、中身を返さない | 2 |
| 3. `day` が作る回の日付より 3 日を超えて前なら、古いことを本人に示してから使う | `stale: true` と `age_days` を立て、`notice` に一文を入れる。止めない | 0 のまま |
| 3 に足して（取り決めの外で、本スキルの側の確かめ）: `day` が作る回の日付より後なら、日付の取り違えでないかを本人に示してから使う | `future: true` を立て（`age_days` は負）、`notice` に「分析日 〔day〕 は作る回の日付 〔date〕 より 〔N〕 日後です」の一文を入れる。止めない。後でなければ `future: false` | 0 のまま |
| 4. `x.state` が「完了」でない日は、x の中身を使わない | `idea` を null、`learning_ids` の known・unknown を空にして、`reason: "x-not-complete"`・`unavailable`・`notice` と、読んだ日の欄（`day`・`age_days`・`stale`・`future`・`x_state` など）を返す。`idea` の中の形は確かめない（使わない欄の崩れで止めないため） | 1 |
| 5. 中身は材料として示すだけにする | `idea` の欄を写して返すだけで、題名・本文・語尾・字数・禁止事項は決めない | — |
| 6. `youtube` の欄（`thumbnail_evidence` の決まりを含む）は YouTube 側のもの | 読まない。結果にも入れない。`thumbnail_evidence` の `rules` などの形も確かめない（YouTube 側の欄の崩れで X の材料を止めないため） | — |

`youtube` の欄は、在るかどうかも確かめない（理由: X の材料を YouTube 側の崩れで止めないため）。

ほかの rc:

- 1（`reason: "no-idea"`）: `x.state` は完了だが `idea` が null。次に書く1本の材料が無い日
- 2（`reason` が `file-not-found`・`not-a-file`・`invalid-json`・`bad-shape`・`bad-args`）: ファイルが無い・渡したパスがファイルでない（フォルダなど）・JSON として読めない（先頭の BOM は外してから読む）・欄の形が取り決めと違う・引数の誤り（`--out` が .json でないとき・`--file` と同じパスのときも）。rc 2 のうち `bad-args` だけは stdout と `--out` でなく stderr に出る
- 3（`reason: "unexpected"`）: 想定外のエラー。`bad-args` と同じく stderr にだけ出る

`learning_ids` は学びの ID だけを `reach-learnings.js` のカタログと照らし、`known`（カタログにある）と `unknown`（無い・形が違う）に分けて返す。学びの中身は post-material.json にも結果にも入れない。

## 3. 結果の使い方

rc 2 と rc 3 のときは、先に `post-material-read.err.txt` を読む（`2>` は回すたびに書き直すので、必ず今回の結果）。`bad-args` か `unexpected` の JSON があれば2つ目の項目、無ければ `--out` を読んで1つ目の項目のとおりにする。

- **rc 2（`bad-args` 以外）**: 材料を使わずに、渡されなかった回と同じ流れで進める。`reason` と `detail` を本人に1行で示す（例: 「post-material.json の schema が違うので読みませんでした」）。直すのは書く側で、本スキルの側では推測で読み替えない
- **rc 2 の `bad-args` と rc 3（`unexpected`）**: `--out` を読まない（書かれていない。`--file` と同じパスを渡したときは `--out` が入力そのもので、別のパスでも前の回の結果が残っていることがある）。stderr の控え `post-material-read.err.txt` の `reason` と `detail` を本人に1行で示し（`unexpected` の `detail` はスタックトレースなので、先頭の1行だけ）、材料を使わずに進める。`bad-args` は引数を直せば回し直してよい
- **rc 1**: 材料を使わずに進める。`unavailable` の文をそのまま本人に示す
- **rc 0**: `idea` を本人に示す。示すのは `day`（`stale` なら古いことを、`future` なら作る回の日付より後であることを先に）・`title`・`first_line`・`aim`・`source`・`learning_ids` の known と unknown で、`notice` の文も添える。`unavailable` が null でなければ（完了の日でも、分析側がレポートの場所などを null にした理由が入る）、その文も添える

rc 0 のときの材料の扱い:

- 本文の根拠は、これまでどおり文字起こし（とメモ）だけ。`draft`・`first_line` を本文や書き手の依頼文へ写さない（文字起こしの外の言葉が入るため）
- 本人が「この案で」と言った回は、`title` か `aim` をキャッチコピーとして渡された扱いにする（[SKILL.md](../SKILL.md)「入力要件」のキャッチコピーと同じ扱い）。`title` と `aim` のどちらにするかは、本人が指した方を使う。指していなければ本人に聞く。本人がキャッチコピーを別に渡していれば、そちらを使う。どれを使うかを本スキルが決めない。fast-path の回は、決まった1行を [fast-path.md](fast-path.md) §1 段3 のとおり `catchcopy` で長文Aの書き手へ渡す（brief-vars-cc.json で long-a の brief を回し直す）
- 題名・見出し・語尾・字数・禁止事項は、本スキルの手順と検査（Step 1.5 の書き方・xl-check.js ほか）が決める。材料の言い回しに合わせて規則を緩めない
- `idea.id`（`X-03` など）は、分析側がその日のレポートの案に振る番号で、日をまたぐと同じ案を指すとは限らない。前の回の材料と照らす鍵にしない。記録するときは `day` と組で書く
- 当てる学びは、これまでどおり Step 1.6 の `reach-learnings.js brief` の active で決める。`learning_ids` の known が brief の active と重なっていれば、そのことを本人に示すだけにする。unknown の ID は推測で読み替えない
- 最後の報告に、材料を読んだかどうか（rc と reason）と、使ったかどうかを1行で書く
