# Changelog — x-longpost-creator

本 plugin の変更履歴。plugin 化を機に v1.0.0 から新規開始する。
移植元スキル（vault 内 `x-longpost-creator`）の履歴はこのファイルへ混ぜない。1.3.x までは移植元 3.14.0 から作った版である。1.4.0 で取り込んだ 3.31.0 までの変更履歴と使用記録は `references/vault-history/`（`changelog.md`・`LOGS.md`）に元の中身のまま写してある（読むだけ）。

## 1.10.0 — 2027-01-02

長文投稿を作る回に、賛否・問いかけ短文（問い1〜5）を5本いつも添える版である。本人の依頼（2026-12-20）は「通常の今までの通りのXの投稿文の作成と合わせて、これを追加で5つほどの短文の文章を作成する」「賛否が起きるような投稿文を作成するというところが大事です。これをできるような仕組みの方にも反映させてください」「仕組みを改善して再現性高くできるような仕組みを作っておいてください」。長文だけの回も作る。長文A/B・投稿1〜9 の決まりと検査の判定は変えていない。

### 変更

- `references/debate-post-formats.md` を足した。問い1〜5 の型（言い切り型・二択型・経験を聞く型・突っ込み待ち型・一言募集型。順は固定）・賛否の確かめ（§3）・形の決まり（§4）・出力の形（§5）・検査との対応（§6）の正本で、ほかの文書は決まりを書き写さずこのファイルの節を指す。兄弟の `short-post-voice.md`・`style-genome.md` と同じ plugin ルートの `references/` に置いた（共有 references の置き場の決まりに合わせた）
- `scripts/lib/debate-rules.js` を足した。debate.txt と出力ファイルの節の読み方（parseDebate）・形の誤り（shapeErrors）・Q1〜Q11（bodyChecks）・賛否の確かめ（whyChecks）を1か所に置き、`assemble.js`・`check-debate.js`・`verify-longpost.js`・`style-profile-lib.js`・`apply-review.js` がここから読む。字数と行の値は `RANGE`（1本20〜90字・1行30字以下・2〜3行）
- `scripts/check-debate.js` を足した。`--why <debate-why.txt> [--debate <debate.txt> [--body]] [--out]`。W1〜W5（5行で問い1〜5 の順・「賛成/反対」か「答えA/答えB」の形・空でない・2つが同じでない・「特にない」「人による」だけでない）を FAIL、W6（8字未満の返信）を WARN にする。`--debate` で W0（debate.txt の形）、`--body` で Q1〜Q10 も見る（書き手が組み立ての前に回す。Q11 は比べる本文がまだ無いので見ない）。終了コードは 0・1・2
- `assets/output-template.md` に `# 投稿文（賛否・問いかけ）` の節（変数 `{{投稿文_賛否}}`）を足した。位置は `# 投稿文（長文）` の後、`# タイトル` の前
- `assets/role-reading.json` に役 debate（段3・雛形 5.11）を足した。読むのは `debate-post-formats.md` の全文と `short-post-voice.md` の「2. 語尾の使い分け」「5. 言葉づかい」「6. 真似しないもの」で、長文A・投稿1〜9 は渡さない。1.7.0 の動画とホームページへの案内（crosslinks-guide.md「5.」）と合わさって字数が変わった見直しの3役（rv-match・rv2・rv3）と、SKILL.md の検証の群の一覧に Q を足した分だけ変わった long-a・posts は、measured と limit を2027-01-02 に測り直した（全12役で pack の字数と measured が同じ）
- `scripts/prep.js` が段3 の `brief-debate.txt` も作る。長文だけの回（`--long-only`）も作る
- `scripts/assemble.js` の最初の段に check-debate を足し、投稿9・アイデアコンパスと一緒に問い1〜5 を出力ファイルへ入れる。debate.txt・debate-why.txt が無い・形が違う・check-debate が rc 0 でないときは終了コード2で止め、組み立てない。終了コード1 は今までどおり「xl-check が不合格」だけに使う
- `scripts/verify-longpost.js` に Q0〜Q11 を足した。Q0（節の形）〜Q9 は FAIL、Q10（5本で書き出し・締めが重なる）と Q11（長文A・投稿1〜9 と同じ文）は WARN。`--long-only` でも見る。節の無いファイルは「INFO Q0-賛否の節:」の1行だけを出し、Q1〜Q11 は見ない
- `scripts/xl-check.js` の values_line の投稿1〜8 の後（`--crosslinks` の回は check-crosslinks の前）に「、賛否短文 1=N字・…・5=N字」（節の無いファイルは「、賛否短文 節なし」）を、出力の highlights に `debate_chars` を足した
- `scripts/style-profile-lib.js` の extractParts が問い1〜5 の本文（debate）も取り出し、`scripts/check-recent-style.js` が投稿1〜9 と同じ規則・同じ経路で照らす（V1〜V3 は投稿1〜8 だけのまま）
- `scripts/apply-review.js` の target が問い1〜5 も切り出し、指摘の節に「問いN」を書ける。節の無いファイルでは前と同じものを書く
- `skills/run-x-longpost-create/SKILL.md` に「## 賛否・問いかけ短文（問い1〜5）」の節を足した。置き場は「絶対遵守ルール（最優先）」の後で、その中ではない。絶対遵守ルールの節は役 long-a と posts の pack に丸ごと入るので、中に置くと両方の pack が576字ずつ増える（この2役は問い1〜5 を書かない）
- `README.md` の絶対遵守ルールに5番「長文投稿を作る場合（長文だけの回も）、賛否・問いかけ短文（問い1〜5）を5本出力する」を足し、検証の表に check-debate.js の行を、共有 references の一覧に `debate-post-formats.md` を足した
- `skills/ref-x-longpost-canon/SKILL.md` の索引の表と数値の表に1行ずつ足した
- `run-x-longpost-create` の references（`fast-path.md` の段2・段3・段5+6・段7・長文だけの回、`fast-path-roles.md` の §2 の (a)(d)・§5.3〜5.5・§5.7・§5.11、`step-gates.md`、`steps.md`、`resource-map.md`、`script-llm-patterns.md`、`workflow-diagrams.md`）と `prompts/x-longpost-output-file.md` を合わせた。段は段3 で、長文A・テーマ割りと同時に立てる。`fast-path-roles.md` の雛形の番号 5.11 は、3.31.0 でハッシュタグへまとめた もとの 5.11 と同じ番号なので、その所に断りを書いた
- `fast-path-roles.md` の §3 と §6 は変えていない。§3 は役 long-a と posts の pack に入るので、直すと両方の measured が変わる。§6 は role-reading.json を指すだけである。`resource-map.yaml` も変えていない（skill 直下の references だけの索引で、一覧を再掲しないと書いてあるため）
- `plugin-composition.yaml` の capabilities に `scripts/check-debate.js`（core）を、dependencies に run-x-longpost-create → check-debate.js の calls の辺を足した。`scripts/lib/` は今までどおり列挙しない
- `EVALS.json` に 2026-12-20 の entry を足した
- テスト: `tests/scripts-plugins/test_x_longpost_creator__selftest.py` に check-debate の selftest の読み方を足した（selftest は、1.7.0 の check-crosslinks と合わせて8本）。`test_x_longpost_creator__text_pipeline.py` の `_vars()` に `投稿文_賛否` を空で足した（雛形に変数が増え、未解決の変数で止まっていたため）

### 締めた判定

- 節のあるファイルでは、問い1〜5 の形（Q0〜Q9）を FAIL で止める。今までは問い1〜5 が無かったので、前のファイルには当たらない
- assemble.js は賛否の確かめ（debate-why.txt）が無い・FAIL のとき組み立てない

### 緩めた判定

- 機械の判定で緩めたものは無い。長文A/B・投稿1〜9 の判定は変えていない。2026-12-20 の投稿ファイル（節なし）で足す前と後を比べ、xl-check（中の verify・check-recent-style・validate-headings・check-no-emoji・variety・format-blocks）と apply-review の target の値と合否は、増えた3つ（values_line 末尾の「、賛否短文 節なし」・highlights の `debate_chars`・INFO Q0 の1行）のほかは同じだった

### まだ回していないこと

- 実際の回で問い1〜5 を作ったことはまだない。5本の型と1行30字・全体20〜90字の値が本人の言い回しに合うかは、最初の回で確かめる

## 1.9.1 — 2026-12-27

文字起こしの冒頭に youtu.be の URL だけの行が無い回でも、動画への案内を付けられるようにする版である。冒頭に無いときは文字起こし全体の文の中から `https://youtu.be/` の URL を探し、違う URL が1種類だけならそれを使い、どの行から拾ったかを残す。本人の決定「28日と29日の分、両方作成してください。おすすめのA案でお願いします。」による（A案は、直前の提案の「文字起こし全体で動画のURLが1本だけなら、それを使い、どこから拾ったかを報告に書きます。」）。発端は 2026-12-25 の本人の指摘「YouTubeのリンクが、各含めてほしいところに反映されていないですよ。」で、URL が「X告知」の文の中にだけある回は、1.9.0 までの取り方では動画の URL が見つからず、長文の冒頭と投稿9の動画の案内が抜けていた。冒頭に URL だけの行がある回は、1.9.0 と同じ URL を使う。

### 変更

- `scripts/check-crosslinks.js` の動画の URL の取り方（`videoUrlOf`）を2段にした。どちらも URL は1字も変えない（`?` から後ろも残す）
  1. 文字起こしの最初の `## ` より前（`## ` が無いファイルは先頭20行）にある、youtu.be の URL だけの行（1.9.0 と同じ）。冒頭にあれば本文の URL は見ない。冒頭に違う URL が2種類以上あれば省く
  2. 冒頭に無いときは、ファイル全体の文の中から `https://youtu.be/` の URL を探す。違う URL が1種類だけならそれを使う（同じ URL が何度出てもよい）。2種類以上あるとき（`?` から後ろだけ違うものも別に数える）と、URL の後ろに `/` や「. と英字」が続いてどこで終わるかを決められないときは省く。youtube.com と http:// の URL は数えない
- links の `video` に `from`（`head` か `body`）・`line`（1から数えた行番号。同じ URL が何度もあれば最初の行）・`line_text`（その行。200字を超える行は URL の前後を残して縮め、切った側に … を付ける）を足した。取れない回は3つとも null。`from` などの欄が無い前の形の links も `--links` で読め、同じ判定になる
- 書き手に渡す材料（`materialsText`）: 本文から拾った回は、URL の行に「文字起こしの冒頭に URL だけの行が無いので、N行目の文の中から拾った」を添える。冒頭から取った回は今までの文のまま
- 動画の URL を省く回に、C1・C2・C5 の場所に youtu.be の URL があるときの FAIL の文を「文字起こしに無い動画の URL がある」から「動画の URL を省く回（〔省いた理由〕）なのに、動画の URL がある」に変えた（文の中に URL があっても決められずに省く回があるため）。FAIL になる条件は変えていない
- `scripts/prep.js`: 本文から拾った回は、prep.json の `warn` に「動画の URL は文字起こしの冒頭に無く、N行目の文の中から拾った（最後の報告にこの行を書く）: 〔その行〕」を1行残す。rc は変えない
- crosslinks-guide.md §6 に取る順と、本文から拾った回・決められない回の扱いを書いた。主は、拾った行番号と行の中身を最後の報告に書く（本人がその回の動画の URL かを確かめられるようにする）。§7 の手で進める回（`check-crosslinks.js links` を直接回す回）にも同じことを書いた。fast-path.md の案内の行と、`assets/crosslinks.json` の `note` も合わせた
- selftest: check-crosslinks.js は 43件から 60件に、prep.js は 95件から 97件にした
- `scripts/generate-images-codex.js` の図解の起動指示文（VS-06 の1文）に、半角の「AI」の例外を足した（本人の承認、2026-12-27）。1.9.0 までは「never render Latin letters or romaji」とだけ書き、プロンプト本文（build-visual-prompts の「except the two letters AI」）と食い違っていた。2026-12-28 の図解で「AI」が4か所とも「エーアイ」と描かれ、原因はこの食い違いだった。許す英字は `diagram.text.latinAllowlist` と同じ「AI」だけで、ほかの英字・ローマ字は今までどおり描かせない。試験は `--dry-run` の起動指示文を見る1件を足した。2026-12-27 に、この1行だけを差し替えた写しで図解を1回作り直し（codex exec 1回）、4か所とも英字の「AI」で描かれたことを画像で確かめた。1回だけの確認で、毎回そう描かれる保証ではない。同じ回で、題の二重かぎ括弧『』が一重「」で描かれた
- 内容レビュー（2026-12-27）の low 6件を直した。文の中の URL の直後の `?` だけは URL に含めない（`check-crosslinks.js`）、prep.json の warn の行を切り直さず links の `video.line_text` と同じにする（`prep.js`）、札が「AI」だけでも HL-09 を通す（`lint-thumbnail-prompt.js`。試験は2件足した）。続く内容レビュー（2026-12-27）の low 1件で、数字と記号だけの札（"100%" など）も HL-09 を通すようにした。日本語を含まない引用は、build の HB-08 と同じ判定（許す英字「AI」を除くと英字が残らない）を通り、かつ「AI」を含むか見出し・札の文字そのものなら照らす側に入れる。日本語を含まず AI 以外の英字を含む引用（"OK"）と、見出し・札に無い数字・記号だけの引用は今までどおり入れない。試験は5件足した（数字と記号だけの札2件・札でない引用2件・AI 以外の英字を含む札（"OK"）1件）。3回目の内容レビュー（2026-12-27）の low 2件で、HL-09 が止める引用と止めない引用を `lint-thumbnail-prompt.js` の説明とコメントに書き直した。prompts の §11 は引用を見出しと札だけに決めているが、HL-09 が数えるのは画像に描ける文字の引用（日本語を含むもの・AI のほかに英字を含まず「AI」を含むもの・見出しや札と同じ文字列）だけで、札でない引用でも、日本語を含む引用と、AI のほかに英字を含まず AI を含む引用（"AI"・"AI2026"）は止める。札でない引用のうち、日本語を含まず AI 以外の英字を含むもの（"OK"・"OpenAI"）と、見出し・札に無い数字と記号だけのもの（"16:9"）は HL-09 では止めず、生成後の目視（HK-11）で見る。判定は変えていない。札でない "AI"・"AI2026" の引用で HL-09 が止まることを見る試験を2件足した。続く差分の確認（2026-12-27）の low 2件と観察2件で、同じ説明を直した。数字と記号だけの引用を止めない理由は「§11 には反するが、1.9.0 から通してきた指示文を lint で新たに落とさないため。描かれたら HK-11 の目視で落とす」とし、英字を描かせない根拠は x-hook の NEGATIVE の1文（`hook.prompt.negative.latin`）と HB-08 に、HB-08 が文字の種類で止めるのは AI 以外の英字だけ（数字と記号は通す）と書き直した。止めない側の試験に "OpenAI" を1件足した。1.9.1 の内容レビュー（2026-12-27）の low 1件と観察1件で、止めない側の言い方を「日本語を含まず AI 以外の英字を含む引用」と「見出し・札に無い数字と記号だけの引用」にそろえた（"AI" も英字だけの引用だが止まる側にあり、"OKです" は日本語を含むので止まる）。lint の説明とコメント、試験の docstring を直し、`build-visual-prompts.js` の冒頭の HB-08 の説明も、「日本語だけ」から、許す英字 AI 以外の英字を含めない（数字と記号は通す。二重引用符は別に止める）という書き方に直した。どれもコメントと説明だけで、判定は変えていない。続く差分の確認（2026-12-27）で残すとした2件と観察1件で、さらに説明をそろえた。止めない側の文を札でない引用に限る書き方（「札でない引用のうち、日本語を含まず AI 以外の英字を含むもの（"OK"・"OpenAI"）と、見出し・札に無い数字と記号だけのもの（"16:9"）は止めない」）に直し、日本語を含まず AI 以外の英字を含む札（"OK"）は数えないので「札が1枚足りない」で止まる（build も HB-08 で止める）ことを、lint の説明とコメントに書き足した。`x-hook-style-canon.md` §5 の build の行にあった「描く文字が日本語だけか」を「描く文字に許す英字（半角の「AI」）以外の英字と二重引用符が無いか（数字と記号は通す）」に直し、HB-08 の説明を build・lint と同じ言い方にそろえた。prompts の `x-longpost-analyze-visual-structure.md` の描く文字の決まり（日本語だけで書く。例外は AI）には、数字は HK-C6 のとおり書いてよいことを1句添え、「例外は」を「英字の例外は」にした。どれも説明と文書だけで、判定は変えていない。1.9.1 の全体の再レビュー（2026-12-27）の low 3件で、run-x-visual-generate の SKILL.md の2か所と試験を直した。Anchors の図解の文字の項目に、英字の例外を半角の「AI」だけにしたことと、その理由（本人の図解が使っている。VS-06 の理由の欄から写した）、1.9.1 で起動指示文にも同じ例外を書いたこと（上の `generate-images-codex.js` の項目）を足した。Step 4 の「1枚だけ作り直したとき」の文は、build / generate / validate / record だけを挙げ、lint と絵文字の検査が抜けていたので、その kind を `--only` で `run-visual-set.js` に回し直す（build・絵文字・lint・generate・validate を同じ順に回す。lint はサムネイルの3種の回だけで、diagram だけの回は飛ばす）書き方に直した。`--only x-hook --dry-run` を fixture で回し、summary の stages に lint が skipped でなく rc=0 で入ること、`--only diagram --dry-run` では lint が `no-thumbnail-kind` で飛ばされることを確かめた（dry-run で codex は `--version` だけが呼ばれ、生成は走らない）。札でない、日本語を含む引用（"OKです"）が HL-09 だけで止まることを見る試験を1件足した。lint の「日本語を含む引用を数える」枝を消した写しでは、この試験だけが落ちる。どれも文書と試験だけで、判定は変えていない。同じ再レビューの2回目（2026-12-27）の観察1件で、Step 4 の同じ文の括弧に、x-thumb か note-thumb の1本だけの回は TL-12 を `run-visual-set.js` を回す前に確かめると書いた（1本だけの回は2本の NEGATIVE が食い違っていても generate まで進み、サムネイル2種（x-thumb・note-thumb）の指示文は `--dry-run` の build でも書かれないことを fixture で確かめた。文書だけで、判定は変えていない）
- x-hook の見本で写さないもの（構図・文言・象徴物・質感・比率。配色は指示文の `thumbnails.palette` から取る）を `x-hook-style-canon.md` §3・`manifest.json`・見本の README・x-hook の起動指示文でそろえ、根拠を HK-12 から `x-hook-style-canon.md` §3 に替えた。run-x-visual-generate の SKILL.md に x-hook の見本の1文を、見本の README の正本の一覧に `x-hook-style-canon.md` を足した
- SKILL.md の description を2つ書き直した（意味は変えていない）。内容レビュー（2026-12-27）の FM-003（medium）・FM-005（low）に当たっていたため。FM-003 は、「とき」の数と、最初の「とき」より前を「・」「、」などで区切った数の大きいほうをきっかけの数とし、2〜3 を求める。4枚の名前を「・」で並べた run-x-visual-generate は 4 と数えられていた。FM-005 は、最初の文に動詞の印（「する」「生成」など）が要る。run-x-visual-generate は「確定した長文投稿パターンAから標準4枚の画像を生成したいとき、図解16:9・X 5:2・note 1280x670・X投稿に貼る図解サムネイル16:9 のうち1枚だけ作り直したいときに使う。」に、run-x-longpost-create は「X 長文投稿を作りたいとき」を「X 長文投稿を生成したいとき」にした。1.8.1 の「直さなかったもの」で変えないとした FM-005 を、この版では2本だけ直した。run-x-visual-generate は FM-003 のために書き直すのに合わせ、run-x-longpost-create は本文（contract.intent と Purpose）がすでに使っている「生成」に1語そろえた。1.8.1 が挙げた理由のうち bundles の写しは、`pnpm bundles` が plugins/ から作り直す生成物で、git では管理していない（`services/plugin-mcp/.gitignore:5-6`）ので、直す妨げにならない。run-x-multipost-create・run-x-shortpost-optimize の description は変えておらず、FM-005 の low が残る

### 使う側で変わること

- 冒頭に URL だけの行が無く、文の中に youtu.be の URL が1種類だけある回は、1.9.0 では動画の案内を省いていたが、1.9.1 では案内が入る。文の中の URL がその回の動画でない（ほかの動画の話をした）回でも使われるので、主が報告に書いた行で本人が確かめる
- X投稿に貼る図解サムネイル（x-hook）で、札が「AI」だけの回（"AI"・"AI？"）と、数字と記号だけの札の回（"100%" など）は、1.9.0 では build が通るのに `lint-thumbnail-prompt.js` の HL-09 が「札が1枚足りない」で止めていたが、1.9.1 では通る。また、指示文の CONTENT に、札でない引用のうち AI のほかに英字を含まず「AI」を含む引用（"AI"・"AI2026"。日本語は含まない）を書いた回は、1.9.0 では通っていたが、1.9.1 では HL-09 で止まる。札でない引用のうち、日本語を含まず AI 以外の英字を含むもの（"OK"・"OpenAI"）は、1.9.0 と同じく HL-09 では止まらない
- run-x-visual-generate・run-x-longpost-create の description の言い回しが変わった。スキルの名前・引数・呼び出し方は変わらない

### 直さなかったもの

- 主が拾った行を最後の報告に書いたかは、機械では確かめていない（報告は投稿ファイルの外にあるため）。prep.json の `warn` と links の `video.line`・`video.line_text` に残すところまでにした

### 変えていないもの

- 冒頭に URL だけの行がある回の URL の取り方と結果
- 案内の検査 C1〜C8 の判定と終了コード（C1・C2・C5 の FAIL の文だけ変えた）、問い合わせ先の URL の扱い
- run-x-longpost-create の SKILL.md の本文（変えたのは description の「作りたいとき」を「生成したいとき」にしたところだけ。run-x-visual-generate の SKILL.md は、内容レビューで x-hook の見本の1文を足し、description を書き直し、全体の再レビューで Step 4 の1文と Anchors の1項目を直した）
- run-x-multipost-create・run-x-shortpost-optimize の SKILL.md（description も変えていない。FM-005 の low が残る）

## 1.9.0 — 2026-12-27

長文投稿1本ごとの標準の画像に、4枚目として X投稿に貼る図解サムネイル（kind `x-hook`、16:9）を足す版である。本人の依頼「この投稿の中に図解やサムネイルなどとは別に、もう一つシンプルな図解で、この投稿を見たいなと思わせるような、そういうようなサムネイルというところを作成してほしいです。」を受けた。図解のように本文の構造を全部見せる絵ではなく、読む人の今の状況から入り、変化を見せ、やり方を「？」の札で伏せて、投稿を開く理由を作る入口の絵である。図解・Xサムネイル・noteサムネイルの作り方と、投稿ファイルの検査は変えていない。

### 変更

- 内容の決まりの正本 `skills/run-x-visual-generate/references/x-hook-style-canon.md` を新設した（内容の決まり HK-C1〜HK-C8、版面 HK-01〜HK-12、退化パターン）
- `visual-spec.json`: `standardKinds` に `x-hook` を足し、`kinds.x-hook`（生成 2560x1440・納品 1600x900・palette `thumbnail`・family `hook`）、`hookText`（字数と枚数）、`hook.layouts`（layout ごとの札の並びと問いの札の位置）、`reviewChecks.hook`（目視6項目）を足した。目視の項目は kind の `family` で引く。スキーマの `version` は 2 のまま
- 構造データに `hook` の欄を足した（`layout`・`headline`・`emphasis`・`cards[]`・任意の `blankObjects`。札は `label`・`icon`・`iconPrompt`、問いの札は `label`・`question`）。`iconPrompt` は日本語の `icon` を英語の描画指示に言い換えた欄で、build が指示文を組み立てるときに使う。書き方は `x-longpost-analyze-visual-structure.md` の §6 Step 7
- `build-visual-prompts.js`: x-hook を含む回は `x-hook.prompt.txt` を既定で `hook` から組み立て、HB-01〜HB-11 で照らす。手で書いた本文を残す回は `--keep-hook-prompt`（x-hook を含まない回に付けると止める）
- `lint-thumbnail-prompt.js`: `x-hook.prompt.txt` を HL-01〜HL-13 で照らす。x-hook だけの回は TL-14 を回さない
- x-hook の余白の指示文は、合格線（HK-08 の 5%）より広く「四辺 6% 以上・左右を上下と同じ幅に」と書く。5% と書いた 2026-12-29 分は左右が 3.44%・2.93% で割り、6% と左右の一文を書いた 2026-12-28 分は左右 8.36%・8.32% だった（各1枚の実測）。HL-07 は「N% margin」の N を読み、5 以上で通す（5% で生成済みの回の本文も通る）
- `generate-images-codex.js`・`validate-visual-assets.js`・`record-thumbnail-review.js`・`run-visual-set.js`・`deliver-visual-assets.js`・`embed-visual-paths.js` を4枚に合わせた。手で作った PNG を `--from-png` で取り込む道も x-hook に通した。x-hook 専用の見本画像は置かず、`thumbnail-sample-x.png` を流用する
- 成果物テンプレート `assets/output-template.md` に4つ目の欄「X投稿に貼る図解サムネイル（16:9）」を足した。欄が無い 1.9.0 より前の投稿には、embed（`slot-added`）と deliver（`add-slot`）が noteサムネイルの欄の後ろへ欄ごと足す。deliver の `--replace` は欄が無い投稿では止める
- `x-longpost-design-thumbnail-prompt.md` に §11（x-hook の指示文を手で書く回の決まり）を足した。Xサムネイルと noteサムネイルに求める「同じコピー」（TS-12）は x-hook に当てない（HK-12）
- run-x-visual-generate の SKILL.md（skill の版を 1.2.0 に）、run-x-longpost-create の SKILL.md の Phase 4、ref-x-longpost-canon の正本索引、README、resource-map（md と yaml）、plugin-composition（outputs に `x-hook.png`）、package-contract、reference-images の README と manifest、両 plugin.json と marketplace の説明文を標準4枚に直した
- 試験 `tests/scripts-plugins/test_x_longpost_creator__visual_hook.py`（58件）を足し、既存の試験（text_pipeline・visual_deliver・visual_pipeline・contract_parity）に差し引き11件を足した。text_pipeline には、4つ目の欄が空の投稿と、欄が無い 1.9.0 より前の投稿が、投稿ファイルの検査を今まで通り通ることを確かめる試験を足した

### 使う側で変わること

- `hook` の無い 1.9.0 より前の構造データで標準4枚を build すると HB-10 で止まる。x-hook を作らない回は `--only diagram,x-thumb,note-thumb` で外す。lint も `--only` を付けない回は x-hook を含めて照らす

### 変えていないもの

- 図解・Xサムネイル・noteサムネイルの寸法・検査・目視の項目
- 投稿ファイルの検査（`verify-longpost.js`・`assemble.js`・`expand-template.js`・`xl-check.js`）。画像の欄を見ていないので、4つ目の欄が空の投稿も、欄が無い投稿も今まで通り通る

## 1.8.1 — 2026-12-25

1.8.0 の独立評価が残した軽い指摘3件と、その直しを独立評価にかけて出た軽い指摘（1回目5件・2回目2件）を、手順書の文言とスクリプトの冒頭のコメントで直す版である。スクリプトの判定と動きは変えていない。

### 変更

- fast-path.md の冒頭の「この1枚から呼んでよいスクリプト」に、例外を2本足した。`scripts/read-post-material.js` は読む側の決まり（schema の違い・auto_post など）に当たると止めるので、判断を持たずに束ねる型ではないが、材料の良し悪しは決めない（回し方の正本は post-material-entry.md のまま）。`scripts/log_usage.js` は段8 まで進まずに止めた回だけ §4 のとおり回すもので、記録を書くだけで判定を持たない。この一覧は長文を作る回のもので、8投稿だけの回が回す extract と brief は一覧の外（正本は run-x-multipost-create の SKILL.md）であることも書いた
- fast-path.md 段3 の `catchcopy` の値が role-pack で rc 2 になったときの直し方を書いた。主が直すのは字の形だけ（改行は外して1行につなぎ、半角の `<` `>` は `〈` `〉` にする。xl-check.js の oneLine と同じ置き換え）で、直した1行を本人に示して回し直す（返事は待たず、本人が別の1行を返したらその1行で回し直す）。長文Aの書き手を立てた後に別の1行が届いたら、先の書き手を止めて書いたものを消してから立て直し、投稿9とアイデアコンパスの担当も立てていれば新しい長文Aが届いてから立て直す。段7 に入った後に届いたら回し直さずに本人に聞く。空のときと、言葉を変える直しが要るときは本人に聞く。role-pack の穴の形は半角の山括弧だけを見るので、`〈` `〉` に替えれば止まらない。全角の `＜` `＞` も穴には当たらないが、記号として数えられ、タイトルへ入ると run-x-visual-generate の図解の文字の検査 VA-C08 で止まるので使わない（`〈` `〉` は VA-C08・validate-title の T6・絵文字の検査のどれにも当たらないことを測った）
- post-material-entry.md: `bad-args` と rc 3（`unexpected`）は stderr にだけ出て `--out` が書かれないことを §1 と §2 に書き、§1 のコマンドに stderr を `post-material-read.err.txt` へ落とす形と、その前の `mkdir -p 〔作業フォルダ〕` を足した（`2>` の向け先のフォルダが無いとシェルが rc 1 で止まり、スクリプトの rc 1「材料なし」と見分けられない。steps.md の流れでは作業フォルダを Step 7 で取るので、Step 1 の時点では無いことがある）。§3 の頭に、rc 2 と rc 3 のときは先に stderr の控えを読み、`bad-args` か `unexpected` があればそちらの項目、無ければ `--out` を読む順番を書いた（`--out` には前の回の結果が残っていることがあるため）。`bad-args` と `unexpected` のときは `--out` を読まずに控えの `reason` と `detail` を本人に示して材料を使わずに進める項目を足した（`unexpected` の `detail` はスタックトレースなので先頭の1行だけ）
- steps.md のスクリプト一覧の `read-post-material.js` の行と、`read-post-material.js` の冒頭のコメントに、`bad-args` と rc 3 は stderr にだけ出て `--out` は書かれないことを足した（コメントだけで、コードは変えていない）

### 直さなかったもの

- rubric の軽い指摘（SKILL.md の description の書き出しに動詞が無い）。「〜したいときに使う」は4本のスキルに共通の決まった形で、4本とも同じ指摘が出ている。機械の語の検査を通すためだけの書き換えになり、`services/plugin-mcp` の bundles にも同じ文が写っているので、この版では変えない

### 変えていないもの

- すべてのスクリプトの判定・終了コード・出力（`read-post-material.js`・`role-pack.js` を含む。`read-post-material.js` は冒頭のコメントだけ直した）
- SKILL.md

## 1.8.0 — 2026-12-25

毎朝の SNS 分析が置く材料（post-material.json）を、長文1本を書く前に読む入口を足す版である。あわせて、1.7.0 の動画とホームページへの案内に残っていた軽い指摘5件を直し、長文を note・Facebook へ写すときの案内の決まりを書いた。`--post-material` を渡さない回と、案内の設定を置いていない出力先の動きは変わらない。

### 変更

- 分析の材料を読む入口（別の作業ブランチ `feat/xlp-post-material-entry-20261225` で作った9ファイルを、文字を変えずに取り込んだ）
  - `scripts/read-post-material.js` を新設した。本人が `--post-material <path>` を渡した回だけ回し、schema `post-material/1` と `auto_post: false` を確かめてから、x の欄の材料だけを返す（youtube の欄は読まない）。0=材料あり / 1=使う材料が無い / 2=読まずに止めた / 3=想定外
  - 手順の正本 `skills/run-x-longpost-create/references/post-material-entry.md` を新設した。材料は示すだけで、本文の根拠はこれまでどおり文字起こしとメモだけ
  - SKILL.md の argument-hint・arguments・入力と script_refs、README・fast-path・resource-map（md と yaml）、plugin-composition（inputs・capabilities・calls の辺）に足した
  - 試験 `tests/scripts-plugins/test_x_longpost_creator__read_post_material.py` を足した
- 案内の検査 `scripts/check-crosslinks.js` に C8（WARN）を足した。長文A の冒頭と投稿9 の案内文が2行以上、一番最後の案内文が3行以上のときに知らせる（決まりは crosslinks-guide.md §2・§3）。長文B は format-blocks が読点で行を割るので見ない。rc は変えない。selftest に5件足した
- `check-crosslinks.js` の USAGE に、冒頭の説明と parse がすでに受け付けていた `--output-dir <dir>` を足した
- steps.md の「assets/（テンプレート）」の表に `crosslinks.json` の行を足した
- step-gates.md と steps.md の Step 8 の完了の条件、resource-map の xl-check の行に、「`--crosslinks` を渡した回は check-crosslinks の FAIL 0」を足した（xl-check はすでにそう判定している。書いていなかっただけ）
- SKILL.md の Phase 4 にあった図解・サムネイルの寸法の書き写しを外し、正本（`skills/run-x-visual-generate/references/visual-spec.json`）を指す形にした。書き写していた値は正本と一致していた。プラグインの根からの path で書くのは、skill からの相対（`references/…`）だと MCP の束を作る段（`services/plugin-mcp` の bundles）が解けない参照に数えるため
- crosslinks-guide.md に §8 を足した。長文を note・Facebook へ写すときも本文は同じにし、ほかの SNS へのリンクの一覧は足さない。案内はその回の動画とホームページの問い合わせだけにする。本人の判断（2026-12-25・「一旦」の扱い）「YouTubeの発信をしているっていうのと、全ての情報はこのホームページの方に反映させるというところにしているので、一旦は他のSNSのリンクとかは不要かなと思っています。」による。YouTube の概要欄のリンクはこのプラグインの範囲の外と書いた
- 検査の項目の数え（C1〜C7）を書いていた crosslinks-guide.md・resource-map.md と、xl-check.js の説明を C8 まで直した
- 評価と差分レビューの指摘を直した
  - fast-path の回でも、本人が選んだキャッチコピーを長文A の書き手へ渡せるようにした。`assets/role-reading.json` の vars に `catchcopy`（既定は「なし」）を、`templates.5.1` の holes に穴を足し、fast-path-roles.md §5.1 と fast-path.md 段3 に、brief-vars-cc.json で long-a の brief を回し直す手順を書いた。`prep.js` は変えていない。long-a の pack の字数（78156 / 85972）は変わらない
  - `read-post-material.js`: X が完了でない日は idea の中の形を確かめずに rc 1 で返す（前は idea の形が崩れていると rc 2 で止まっていた）。`--file` がファイルでなければ `not-a-file`（rc 2）。先頭の BOM を外して読む。分析日が作る回の日付より後なら `future: true` と notice を付ける（止めない）。`--out` は `.json` に限り（ほかは bad-args）、置き先のフォルダが無ければ作る
  - `check-crosslinks.js` の C8: 同じ場所の検査（冒頭は C1・C2、一番最後は C3・C4、投稿9 は C5）が FAIL のときは出さない。detail に、本文との間に空行が無いと本文の行も案内文に数えることを添えた。selftest に5件足した（CRLF・空行なし・投稿9 で URL が2行）
  - 試験 `test_x_longpost_creator__read_post_material.py` に7件足した
  - 文書を実態に合わせた: post-material-entry.md（title と aim のどちらを使うかは本人が指す・決まり4で返すもの・future）、SKILL.md の入力要件、steps.md の Step 1 と scripts の表、resource-map.md の木と read-post-material.js の行、crosslinks-guide.md の C8 の説明
  - `read-post-material.js`: `--out` が `--file` と同じパスなら bad-args（rc 2）で止める（前は入力の post-material.json を結果で上書きしていた）。相対パスでも、フォルダへのリンクを挟んだ書き方（macOS の /tmp と /private/tmp など）でも、同じファイルを指すなら止める。冒頭の説明、post-material-entry.md、resource-map.md の rc の欄にも足した
  - 試験 `test_x_longpost_creator__read_post_material.py` に、上の止め方を確かめる1件を足した（同じパス・相対パス・リンクを挟んだパスの3通りで、rc 2・stderr の reason が bad-args・入力のバイト列が変わらない）
  - resource-map.md の read-post-material.js の行の出力の欄を、スクリプトが返すキーに合わせた。書いていなかった `file`・`schema`・`date`・`max_age_days`・`detail` を足し、rc 0・1 と止めた回とで分けた（`detail` はどの reason のとき、stdout と stderr のどちらに出るかも）
  - steps.md の scripts の表の read-post-material.js の行を「材料の良し悪しは決めない」に言い換えた（resource-map.md の同じ行と同じ言い方）
  - fast-path.md 段3 に、`catchcopy` の値の決まり（1行の文字列。空・改行・`<…>` の形は role-pack が rc 2 で止める）を足した

### 変えていないもの

- `verify-longpost.js`・`check-recent-style.js`・`validate-headings.js`・`count-chars.js`・`xl-check.js` の判定と上限
- check-crosslinks.js の C1〜C7 の判定

## 1.7.0 — 2026-12-25

長文投稿と投稿9に、その回の YouTube 動画への案内と、自社ホームページの問い合わせページへの案内を入れる版である。本人の言葉「せっかくYouTubeの文字起こしからXの投稿文、長文投稿を書いているにも関わらず、このYouTubeの方への流入だったり誘導がなかったりしているので、それをもったいないなというふうに思う」を受けた。設定を置いていない出力先では、これまでと同じ動きのまま変わらない。1.6.0 は別の作業ブランチが使っている番号なので飛ばした。

### 変更

- 案内の決まりの正本 `skills/run-x-longpost-create/references/crosslinks-guide.md` を新設した。置き場所は3か所である
  - 長文A/B のリード文の最後: 案内文1行と、その回の動画の URL だけの1行。1行目の書き出しは案内に使わない（タイムラインで最初に読まれる行であり、`reach-learnings.js variety` が前の投稿と比べる行でもあるため）
  - 長文A/B の一番最後（お礼の後ろ）: 案内文1〜2行と、問い合わせページの URL だけの1行
  - 投稿9の最後: 短い案内1行と、動画の URL だけの1行。400〜499字は URL を含めて数える
- 動画の URL は文字起こしファイルの冒頭から文字を変えずに取る。無い回は案内を省き、理由を残す。推測も検索もしない
- `scripts/check-crosslinks.js` を新設した（C1〜C5 は FAIL、C6・C7 は WARN）。URL が無い回は「省いた」とし、不合格にしない
- `xl-check.js` に `--crosslinks <crosslinks.json か文字起こし>` を足した。渡さない回は起動する検査も出力も変わらない
- `prep.js` は、設定が有効な回だけ作業フォルダへ `crosslinks.json` を書き、materials.txt の末尾に【動画とホームページへの案内】を付ける。その節には、同じ文を続けて使わないように、直前の投稿（3本まで）の案内文も並べる。`assemble.js` と `apply-review.js` は、そのファイルがある回だけ xl-check へ `--crosslinks` を渡す
- 本人に固有の値（問い合わせの URL など）は `<出力先>/_style/crosslinks.json` に置く。同梱の `assets/crosslinks.json` は使わない設定の初期値で、出力先の側にあればそれだけを読む
- `reach-learnings.js` は、締めの形と締めの言い方を測るとき、長文の末尾の問い合わせ案内と、投稿9の末尾の動画案内を締めとして数えない。案内を締めと読むと、次の回の投稿1が「前の投稿と同じ締め」と判定されたため。短文の段の数（S-F-01・S-F-02）と最後の段の行数（S-E-04）も、投稿9の動画案内を外して数える
- `assets/role-reading.json` の長文A・投稿9・見直しの役に、上の正本の節を足し、字数と上限を測り直した

### 変えていないもの

- `verify-longpost.js`・`check-recent-style.js`・`validate-headings.js`・`count-chars.js` の判定と上限

## 1.5.0 — 2026-12-16（配る前の追補）

図解の指示文を、構造データから決まった形で組み立てる版である。本人が「シンプルすぎる」と差し戻した 12-17・12-18 の図解を作り直し、「この粒度で毎回」と認めた回は、ゾーンごとの並べ方・番号・吹き出し・補足の囲み・小さな絵記号の列で量を出していた。これらを構造データの欄にして機械で照らせる形にした。1.5.0 はまだどこにも配っていなかったので、版番号は上げずに 1.5.0 へ含めた（下の「1.5.0 — 2026-12-16」の節が 1.5.0 の最初の段である）。

### 変更

- 構造データ（`visual-structure.json`）に欄を足した。列挙と上限の正本は `visual-spec.json` の `diagram.arrangements`・`diagram.text`・`diagram.instruction`・`diagram.numbers`・`diagram.bubbleShapes` で、設計書の数字はその写しである
  - `zones[].arrangement`: ゾーンの内側の並べ方。`row`（3・4・5組）・`cycle`（3・4組）・`grid-2x2-z`（4組）・`before-after`（3・4・5組）・`hero-plus-grid`（3・4・5組）のどれか。省くと `row`（`diagram.defaultArrangement`）。各値の組の位置の英語の句（`positions`）と組数ごとの版面の文（`layout`）は spec が持つ
  - `zones[].arrow`: `before-after` のゾーンだけ。`plain` / `crossed`（既定 `plain`。`crossed` は矢印の中央に黒の ✕）
  - `zones[].cycleCenter`: `cycle` のゾーンだけ。円環の中央の一言で2〜12字
  - `zones[].iconRow[]`: ゾーンの下に並べる小さな絵記号の列。各要素は `icon`・`label`、2〜4個、`label` は2〜12字。組の数（VA-C12 の 3〜5・10〜16）には数えない
  - `chain[].number`: ①〜⑤。ゾーンの全部の組に先頭から順に付けるか、1つも付けない
  - `chain[].bubble`（2〜14字）・`chain[].bubbleShape`（`speech` / `thought`。既定 `speech`。`bubble` のある組だけ）・`chain[].callout`（2〜16字）
  - `doNotDraw[]`: その回だけ描かない物。英語の描画の指示で0〜6要素・各200字以内。NEGATIVE の末尾に `Do NOT draw {item}.` で1行ずつ付く
- VA-C14 を新設した。arrangement が列挙の外、組の数がその arrangement の置ける数の外、`cycleCenter` / `arrow` を許さない arrangement のゾーンに置いた、`arrow` が列挙の外、`number` が一部の組だけ・順が違う・`number` を付けた組の `label` に丸数字がある、`iconRow` が2〜4個の外、`bubbleShape` が列挙の外か `bubble` の無い組にある、で止まる
- VA-C15 を新設した。プロンプトへ引用符の外の英語の指示として入る欄（`chain[].icon`・`iconRow[].icon`・`doNotDraw[]`）は ASCII と `→` `✕` だけ（`diagram.instruction.asciiOnly`・`allowedNonAscii`）、二重引用符なし、`icon` は320字以内。`doNotDraw` は毎回照らす。`icon` と、図に描く文字の二重引用符は、組み立てる回だけ照らす
- DP-C12 を新設した。図に描く文字（`diagram.drawnFields` で `check` が `DP-C12` の欄: headline・zones[].heading・chain の組・chain[].bubble・chain[].callout・zones[].cycleCenter・iconRow の label・zones[].conclusion）は、どれも `"…"` の引用で1回以上プロンプトにあること。chain の組は `number` と `label` を空白なしでつないだ文字列で照らす。summary は従来どおり DP-C09 が照らす
- `build-visual-prompts.js --write-diagram-prompt` で、`visual-spec.json` の `diagram.prompt`（STYLE・LAYOUT・CONTENT・TYPOGRAPHY・NEGATIVE の定型文）と `diagram.arrangements` に構造データの値を差し込んで `diagram.prompt.txt` を書く（compose）。書く前に DP-C09・DP-C10・DP-C12 で照らし、欠けたら書かずに止まる。出力の `promptChecks.diagram` は `composed`、構造データが違反していれば組み立てず `skipped-structure-invalid`
- `run-visual-set.js` は、`--only` に diagram を含み `--keep-diagram-prompt` が無い回に build へ `--write-diagram-prompt` を渡す（compose が既定）。設計役が手で書いた `diagram.prompt.txt` を使う回だけ `--keep-diagram-prompt` を付ける。その回も build が既存の指示文を DP-C09・DP-C10・DP-C12 で照らす（`promptChecks.diagram` は `checked`）。summary.json に `keepDiagramPrompt` を書く
- 組み立てる指示文では、`nestedType`（ゾーンの内部に内包する従型）の追記をやめた。図解プロンプト設計書はこれまで LAYOUT に内包の1文を足すよう書いていたが、組み立てる指示文は `nestedType` を読まず、ゾーンの形は `arrangement` で表す。`nestedType` は構造型の記録として残る
- VA-C14 は、組の数が VA-C12 の幅（各ゾーン3〜5）の外のゾーンでは組の数を報告しない。同じ1点を2つの規則で数えないためで、VA-C12 を直した後に VA-C14 が出ることがある
- 図解プロンプト設計書（`prompts/x-longpost-design-diagram-prompt.md`）を compose に合わせて書き直した。``` で囲んだブロックは STYLE の1つだけで、中身は `visual-spec.json` の `diagram.prompt.style` を改行でつないだものと同じ（`{pairs}` `{textBlocks}` `{zoneCount}` `{zoneNounPlural}` の差し込み口もそのまま）。`lint-thumbnail-prompt.js` の TL-03 が検出語を取る4語（`pure white background`・`strictly black and white`・`solid black filled silhouettes`・`attached icon list`）はこのブロックに残っている。LAYOUT〜NEGATIVE の定型文は設計書へ写さず、spec の鍵を指す形にした。DP-C12 と「手で書く回も DP-C01〜DP-C12 を守る」を足した
- 構造解析の設計書（`prompts/x-longpost-analyze-visual-structure.md`）に、上の欄・VA-C14・VA-C15 と、arrangement ごとの置ける組の数と組の位置の表を足した。字数・件数の上限には spec の鍵名を添えた。`icon` と `doNotDraw` は英語の描画の指示（ASCII と `→` `✕` だけ。`"` と `+` `<` `>` `=` `|` `~` `^` `$` `` ` `` は使わない。`"` は VA-C15、記号は従来の VA-C08 が構造データの全部の文字列で止める）と書いた。手順に「その回だけ描かない物」を Step 5 として足し、サムネイルを Step 6 へ繰り下げた
- 構造データの見本を `skills/run-x-visual-generate/examples/visual-structure-2026-12-17.json`・`visual-structure-2026-12-18.json` に置いた。`references/examples/` でなく skill 直下にしたのは、`lint-skill-tree` の第13条（フラットツリー）が skill の中の2段目のディレクトリを許さず、skill 直下の `examples/` は許可された置き場だから。構造解析の設計書は「粒度・枠の数・組の数・吹き出しの使い方を写す。中身（文言・題材）は写さない。文言はすべてその回の投稿の本文から取る」と指す
- 作り直した 12-17・12-18 の図解を量の見本 `assets/reference-images/diagram-density-sample-1217.png`・`diagram-density-sample-1218.png`（どちらも 2560x1440 の PNG）として置いた。`manifest.json` では `kinds` を `[]` にしたので、どの kind にも添付されず、図解の添付の組み合わせ（`icon-list.png`・`diagram-sample-cycle.png`・`diagram-sample-contrast.png`）は変わらない。目視（`--information-density`）で生成物と並べて比べる側にだけ使う。`assets/reference-images/README.md` の §2・§3・§6 と `diagram-style-canon.md` §2・§6 に書いた
- `diagram-style-canon.md` の §2 に arrangement と付属の欄の表を足し、§5 の「情報量の不足」の対処を compose と DP-C12 に合わせた。`run-x-visual-generate` の SKILL.md の Step 1・Step 2・1段ずつ回すコマンド（build に `--write-diagram-prompt`）・リソース一覧・Gotchas 11〜14・Anchors を同じ内容に合わせた。frontmatter は変えていない
- `run-x-longpost-create` の `references/resource-map.md` の scripts の表で、build-visual-prompts.js の行に `--write-diagram-prompt` と出力の `diagram.prompt.txt` を、run-visual-set.js の行に `--keep-diagram-prompt` を、assets/reference-images の行に「`kinds` が空の量の見本は添付しない」を足した。build-visual-prompts.js の行は、検査の ID の正本を2つの設計書（構造解析と図解プロンプト）の §4、値の正本を visual-spec.json と書いた。冒頭のツリーの run-x-visual-generate の下に `examples/` を足した。assets/reference-images の行と SKILL.md の Phase 4 には、main の時点から受け手の振る舞いと寸法の書き写しが残っている（今の値は受け手と一致する。今回は消していない）
- `assets/reference-images/README.md` の §3 の「運用が固まったらこのフラグを常用する」を「標準経路の `run-visual-set.js` はこのフラグを常に付ける」に、§5 に「WARN で進むのは `generate-images-codex.js` を単独で回したときだけで、標準経路は FAIL で止まる」を足した。`run-visual-set.js` 冒頭のコメントの「手で書く回も build が DP-C01〜DP-C12 で照らす」を、実際に機械が照らす DP-C09・DP-C10・DP-C12 に直した。`build-visual-prompts.js` 冒頭のコメントの「DP-C09〜C12」（DP-C11 を含むように読める）も同じ3つに直した。どれもコメントと文書だけで、判定は変えていない
- 量の見本を置いたので、`assets/reference-images/README.md` §4 の「他者の著作物」の理由を「`kinds` に kind を書いた画像は生成系へ送信される」に直した
- vault 側のスキルの `scripts/visual-set.js` が持っていた納品（deliver）を `scripts/deliver-visual-assets.js` として移した。本人は 11-29 と 12-16 に「スキルでなくプラグインの方を使う」と決めている。既存の `embed-visual-paths.js` は「冪等・固定名・上書きする」約束で試験もそれを固定しているので広げず、新しい script にした。前検査（slot・strict 検証・PASS receipt・SHA256）は `embed-visual-paths.js` を投稿の写しに回して借り、置き方だけを持つ
  - 画像は `<出力先>/_visual/[投稿basename]-<13桁>.webp` に毎回新しい名前で置く（`COPYFILE_EXCL`）。置く先・添付先に同じ名前があれば終了コード1で止まる
  - 埋め込み済みの欄は上書きしない。替えるのは `--replace` の回だけで、前の画像は `_visual/旧/` へ移す（link→unlink で上書きしない。旧/ に同じ名前があれば止める）。添付先にある前の画像は動かさない
  - `--dry-run` は置く名前と前の画像の扱いを `--out` に書くだけで、画像も投稿も変えない
  - 投稿は書く直前に SHA256 を読み直し、変わっていれば置いた画像を消して止まる。同じフォルダの一時ファイルに書いて rename する。旧/ へ移せなかったときは、移した分・投稿・置いた画像を戻す。最後に読み直して確かめる
  - 日本語の投稿名・画像名は NFC と NFD のどちらで保存されていても見つけ、保存されている形の名前のまま書き戻す。cwebp は英字の一時パスで回し、`--cwebp` → PATH の順に探して無ければ png のまま置く
  - 置き場は引数か環境変数で渡す。`scripts/lib/xlp-paths.js` に `visualDir`（`<出力先>/_visual`）と `tryAttachmentDir`（`--extra-dir` → `XLP_ATTACHMENT_DIR` → `XLP_VAULT_ROOT/02_Configs/Extra`、決まらなければ null）を足した
  - `run-x-visual-generate` の SKILL.md の script_refs・出力設定の表・Step 4 の後ろ（納品と差し替えのコマンド）・Gotcha 15、`plugin-composition.yaml` の script と calls の辺、`references/package-contract.json` の notes に書いた。`run-x-longpost-create` の `references/fast-path.md` と `references/resource-map.md` は変えていない（references/ は skill の digest に入り、3/3 で通ったばかりの content-review の verdict が stale-dir-digest になって結び直せないため）
  - 試験は `tests/scripts-plugins/test_x_longpost_creator__visual_deliver.py`（一時フォルダに日本語名の投稿と偽の cwebp を作る。cwebp があれば実物でも1本回す）
- VA-C16 を新設した。図に描く文字の塊（`diagram.drawnFields` の欄のうち空でないもの。出力の `density.textBlocks` と同じ数え方）が `diagram.text.textBlocksMin`（15）を下回ると止まる。25 は目安の上限（`diagram.text.textBlocksGuideMax`）で、合否には使わない（量の多い図を止めないため）。spec の `textBlocksGuide`（`{min, max}`）をこの2つの鍵に分け、出力の `density` も同じ鍵名にした
  - 機械で決められるのは、図に描く文字の欄がすべて構造データにあり、DP-C12・DP-C09 がそれを全部引用させ、TYPOGRAPHY の最後の文（引用した文字列以外を描かない）が引用の外の字を描かせないためである。構造データの数が、そのまま図の文字の塊の数になる
  - VA-C04・VA-C12・VA-C13 を全部通る構造は15以上になる。VA-C16 だけが止めるのは、contrast の2ゾーンで補足が無く summary が1行の14の場合である。ほかの下限を緩めたときの守りも兼ねる
  - 構造解析の設計書（VA-C16 と Step 3・density の説明・§8）、図解プロンプト設計書（`{textBlocks}` の行）、`diagram-style-canon.md`（VS-09・§2・§5）に書いた
- 構造解析の設計書に VA-C17（本文の節の主張を落とさない）を足した。長文の各 `##` 節の主張を、少なくとも1つ、chain・bubble・callout・iconRow・conclusion・summary のどれかで表す。一文に並ぶ複数の対象や「いろんな〜」「複数の〜」は、iconRow か組を分けて残す。Step 3 に節を上から確かめる手順と、12-15 の作り直しで「いろんなSNS」が落ちた例を、§8 に VA-C16・VA-C17・ロゴの点検行を足した
  - 機械では照らさない。構造データは元の節を持たず、build は本文を受け取らないので、節と図を突き合わせる材料が機械の側に無い。媒体名は VA-C11 でカタカナや言い換えになるため、本文の語と図の語の文字列の一致では「いろんなSNS」のような落ちを見つけられない。ゾーンは節の数に合わせず束ね直すので、節とゾーンも1対1にならない。文書の規則・手順・例・チェックリストにして、最後は目視の「本文の論理構造を表している」で確かめる
- 図解のロゴの扱いをそろえた。`visual-spec.json` の NEGATIVE の「No logos, no brand marks.」を、上の icon の指示が名指ししたサービスのロゴだけを黒一色の印で描いてよい（横にサービス名の字を書かない。ほかのロゴは描かない）という文に替えた。`icon-vocabulary.md` §7 の「主題にしている場合のみ」は「本文がそのサービスの名前を挙げて扱っている場合」に直し（本人の 12-15 の図解は、スマートフォンの絵に3つの媒体のロゴを添えて「複数の媒体へ展開」を表している）、正本を `diagram-style-canon.md` §4 に置いた。英字は AI だけのまま（DP-C11・VA-C11）で、ロゴの字形は文字の欄に入れない。サムネイルの TS-11（生成系に見出しやロゴを発明させない）は変えていない
- `run-x-visual-generate` の SKILL.md のリソース一覧で、構造データの見本を skill 直下に置く理由の文から、無い置き場の path をインラインコードで書くのをやめた。MCP の catalog（`services/plugin-mcp` の bundles）は、入口の本文のインラインコードの path を参照として数えるので、置かない理由として挙げた path が「プラグインに無い参照」になり、x-longpost-creator の件数が基準（1件）を超えて mcp-route-catalog が落ちていた。文の意味は変えていない
- 独立レビュー（2026-12-19）の指摘で、図解の情報量の古い基準が残っていた箇所を VS-09 にそろえた。SKILL.md の契約（invariant）の「文字はタイトルと短いキーワードに絞る」を「アイコンとラベルは1つずつ簡潔にしたうえで、図全体の情報量は見本にそろえる」に、`thumbnail-specs.md` §2 の図解の欄（「アイコン10個前後」「タイトル + 小見出し + 短いキーワード」）を組の数と結論の文の数字に直した。この読み違いが 12-16 の「シンプルすぎる」の差し戻しの原因だった（VS-09 の根拠の欄）
- `x-longpost-design-thumbnail-prompt.md` §9 を今の段の並びに合わせた。図解の指示文は既定で build が組み立て、手で書くのは `--keep-diagram-prompt` の回だけである。束ね役の段は build → 絵文字 → lint → generate → validate と書いた（絵文字の段が抜けていた）
- `embed-visual-paths.js` の `--attachment-dir` の値が空のとき、固定名の `![[diagram.png]]` を差し込んで rc=0 で終えていたのを直した。Step 4 は `--attachment-dir "${XLP_ATTACHMENT_DIR}"` を渡すので、未設定なら値が空になり、添付先に画像を置かないまま納品が済んだように見えていた。空の値は `deliver-visual-assets.js` と同じ `lib/xlp-paths.js` の順（`XLP_ATTACHMENT_DIR` → `${XLP_VAULT_ROOT}/02_Configs/Extra`）で解き、決まらなければ終了コード2で止めて投稿を変えない。`--attachment-dir` を付けない呼び方（`deliver-visual-assets.js` の前検査）は変えていない。テストを2本足した（決まらず止まる回・XLP_VAULT_ROOT から解く回）
- 2026-12-19 の独立レビューの low 2 件を直した: Gotchas の15で「固定名」が指す物を `[投稿basename]-{kind}.png` と書き分け、Step 4 の最初のコマンドの前に embed と deliver の使い分けを置いた。

### 締めた判定

- 組み立てる回は、日本語の `chain[].icon`・`iconRow[].icon` を VA-C15 で止める。これまでの構造データは icon を日本語の概念記述で書いてよく、引用符の外に入った日本語が字として描かれる入口になっていた。手で書く回（`--keep-diagram-prompt`）は icon を照らさない
- 組み立てる回は、図に描く文字に二重引用符があると VA-C15 で止める（引用の区切りが崩れるため）
- 図に描く文字の引用漏れを DP-C12 で止める。これまで機械が見ていたのは summary（DP-C09）と丸数字の位置（DP-C10）だけで、見出しや組のラベルを引用し忘れた指示文は通っていた
- arrangement と組の数の不一致（例: `grid-2x2-z` に3組、`cycle` に5組）を VA-C14 で止める
- 図に描く文字の塊が15未満の構造データを VA-C16 で止める。これまで15〜25の目安（`textBlocksGuide`）は density に出るだけで、合否に使っていなかった

### 緩めた判定

- 機械の判定で緩めたものは無い。図解の NEGATIVE の定型文は、icon の指示が名指ししたサービスのロゴを黒一色で描くことを許す文になった（描画の指示の変更で、build・lint の判定は変わらない）

## 1.5.0 — 2026-12-16

`run-x-visual-generate` を 2026-12-16 の本人の指示に合わせた版である。1投稿につき、図解 16:9 1枚とサムネイル2枚（X 5:2・note 1280x670）の3枚を標準で作る。これまで図解は明示したときだけ作る optional だった。

### 変更

- 標準3枚にした。`visual-spec.json` を version 2 にし、`standardKinds`（`diagram`・`x-thumb`・`note-thumb`）を置いた。作り直しで一部だけ作るときは `--only <kind>` で絞る（`--only diagram`・`--only x-thumb,note-thumb` など）
- `scripts/run-visual-set.js` を足した。build → no-emoji → lint → generate → validate を1回で回し、0 以外が出た段で止まる。結果は `--out` の summary.json に段ごとの argv・終了コード・出力の末尾、画像ごとの絶対パス・sha256・寸法・署名を書く。終了コードは 0（全段0）・1（途中で止まった）・2（引数か入力の誤り。summary は書かない）。generate には常に `--require-reference-images` を付ける。`--dry-run` では codex を呼ばず validate を飛ばす。`--parallel` で kind ごとに並べて回す
- 図解の版面を三分割の固定から、本文の論理構造で選ぶ形にした。`diagram.layouts` は `three-panel`・`steps`・`cycle`・`contrast` の4つで、三分割は選択肢の1つになった。構造データの `diagram.layout` を省いたときは `three-panel` として扱い、meta に `layoutDefaulted` を残す
- 図解の画風を白黒だけにした。純白の背景、人物は黒塗りのシルエット、「僕」「私」「コメント」「キャッチコピー」の文字は入れない、キャッチコピーの要素は必ず入れる。これまでの赤の ✕ の例外はやめた（理由は `diagram-style-canon.md` の Anchors）
- 本人が渡したアイコンリストを `assets/reference-images/icon-list.png` に置き、図解を作るたびに `codex exec -i` の先頭で添付する。絵は差し替えずに残し、そろえるのは線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数の4点に限った。一覧には色つきの記号・グラデーション・写実のカラー人物が含まれるが、それは写さず、出力は白黒だけにする（`diagram-style-canon.md` VS-03・VS-11、図解プロンプト設計書の STYLE・NEGATIVE、`generate-images-codex.js` の添付の指示文の3か所に書いた）。図解の見本を `diagram-sample-cycle.png`・`diagram-sample-contrast.png` に、サムネイルの見本を `thumbnail-sample-x.png`・`thumbnail-sample-note.png`・`thumbnail-sample-dark.png` にした。`thumbnail-sample-dark.png`（1280x670）は note 版だけの見本で、x 版の見本には宣言しない。対比の見本 `diagram-sample-contrast.png` の人物には顔が描かれているが、図解の人物は黒く塗ったシルエットで顔は描かず、見本の顔は写さない。`diagram-sample-01.png`・`diagram-sample-02.png` は外した
- サムネイルの文法を、2行の極太コピー（核の語だけアクセント色）・主役の象徴物1つ（添える小物は2つまで、合わせて3つまで）・人物なし・高コントラストにした。2サイズは同じコピー・同じ物体・同じ配色で、配置だけを変える。構造データの `icons` は1つ目が主役の象徴物、残りが添える小物である
- `lint-thumbnail-prompt.js` に TL-14 を足した。`visual-structure.json` の `thumbnails.x` と `thumbnails.note` で `main`・`sub`・`emphasis`・`icons` の4つが同じ値でなければ止まる。構造データだけを見るので、`--only x-thumb` などの1本だけの実行でも回る。これまでの設計書にあった「主文を変える場合も」の行は消し、構造データの雛形の note 版を「x と同じ」にした
- 図解の NEGATIVE から一人称の語を書く行を外した。語を書くとその字を描く手がかりになるため、サムネイルと同じく禁止語は TYPOGRAPHY と VA-C05 で担保する
- サムネイルの配色を投稿ごとに選べるようにした。構造データの `thumbnails.palette` に background・text・accent（任意で support）を書き、`scripts/lib/visual-palette.js` が text 4.5・accent 3 のコントラストを測る。この部品を使うのは `build-visual-prompts.js`（TP-C08・TP-C09）と `lint-thumbnail-prompt.js`（TL-02）の2か所で、`generate-images-codex.js` は build が meta.json に書いた配色を写すだけである。情報商材的な意匠の禁止はそのまま
- 図解にも review の receipt を作る。`embed-visual-paths.js` は3つの kind とも receipt を求める
- プロンプト3本（`x-longpost-analyze-visual-structure.md`・`x-longpost-design-diagram-prompt.md`・`x-longpost-design-thumbnail-prompt.md`）を本人の図解・サムネイルの指示文に合わせた。図解は「論理構造を先に整理してからプロンプトを作る」を手順に入れた
- `build-visual-prompts.js` に TP-C08〜10 を足した（サムネイルのプロンプトと構造データの配色・コピー・核の語の一致）。`run-x-longpost-create` から visual の段へ渡すときも標準3枚にした
- サムネイルプロンプト設計書の「核の語を引用符で囲まない」を TP-C11 にした。TP-C08 を構造データ側の配色の検査と取り合っていたため
- `lint-thumbnail-prompt.js` の TL-03（図解の STYLE の混入）の検出語を、図解プロンプト設計書の現行の STYLE の定型文に合わせた。`strictly black and white`・`black (#000000) on white only`・`solid black filled silhouettes`・`attached icon list` を足し、改行をまたいだ語も当たるよう空白を畳んで照らす。テストは設計書の STYLE ブロックの実物の文を混ぜて確かめる
- `run-x-visual-generate` の SKILL.md の Gotchas に、束ね役の終了コード2と summary の `images[]` の読み違い・サムネイル1本だけの実行では TL-12 が回らない点・Bash の標準出力で合否を読まない点を足した。図解の目視項目に「私」を足し、`diagram-style-canon.md` §5 の配色逸脱に灰色の塗り面を含めた（VS-03 の白黒のみと揃えた）
- codex への渡し方を、2026-12-17 の実運転（codex-cli 0.177.4）で generate の段が全滅したのに合わせて直した。argv は `exec <指示文> -i <見本>…` の順にした（これまでは `-i` が指示文より前にあった）。codex は作業フォルダの中の空の git フォルダ（英字の一時パスの `codex-workspace`）を cwd にして起動する。用意できなければ `CODEX_WORKSPACE_UNAVAILABLE` で終了コード2になる。codex に渡すフラグは足していない
- codex が返した画像は `{kind}.raw.png` として残し、規定の寸法に直したものを `{kind}.png` にする。縦横比のずれが `visual-spec.json` の `ratioTolerance`（0.01）を超えたら `ratio-out-of-tolerance` で FAIL にし、`{kind}.png` は書かない（前回の `{kind}.png` があればそのまま残る）。寸法が同じなら写すだけ、違えば `sips -z` で直す。sips は日本語のパスで失敗することがあるため、英字の一時パスへ写してから回す。どう直したかは meta.json の `provenance.normalize`（method・raw の寸法と sha256・ratioDrift・ratioTolerance）に書く。meta.json の `source` は null のままにせず、codex で作ったときに埋める
- `run-visual-set.js` の summary.json の `images[]` に `raw`（`{kind}.raw.png` の絶対パス・有無・sha256・寸法・署名）を足した。validate・review・`embed-visual-paths.js` は `{kind}.png` だけを名指しで読むので、raw.png を二重に拾わない
- `generate-images-codex.js` に `--from-png <path>` を足した。codex を呼ばずに、外で作った PNG を同じ寸法直しと meta の記録にかける。`--only` で1種に絞らないと終了コード2、PNG の署名が無いと終了コード2。meta の `provenance.origin` は `from-png`、`referenceImages.attached` は null になる
- 図解の文字を日本語だけにした。`diagram-style-canon.md` の VS-06 を直し、構造データの検査 VA-C11 を足した。見るのは図に描く文字（headline・zones[].heading・chain[].label・conclusion・summary）だけで、描かない識別子（zones[].id・chain[].icon）は見ない。例外は半角の「AI」の2文字だけで、`visual-spec.json` の `diagram.text.latinAllowlist`（`["AI"]`）に置いた。本人の図解が「AI」を使っているため。全角の「ＡＩ」と、「AI」を含む別の英単語（OpenAI・AIR 等）は止まる
- 図解に情報量の基準を入れた（2026-12-16 に本人から「図解がシンプルすぎます」と差し戻し）。「超シンプル」はアイコン1つ1つとラベルが簡潔という意味で、図全体の量を減らす意味ではない、と `diagram-style-canon.md`（VS-09・§2・§5・§6）・図解プロンプト設計書・構造解析の設計書に書いた。数の正本は `visual-spec.json` の `diagram.text` で、`build-visual-prompts.js` が構造データの段で決定論的に検査する: headline 20〜32字、heading 5〜18字で「ラベル：中身」の形（VA-C13）、各ゾーンのアイコンとラベルの組 3〜5（VA-C12）、図全体の組 10〜16（VA-C12）、label 2〜12字、ゾーンの conclusion 0〜2行・各24字以内、summary（図の下の結論の文）は必須で1〜2行・各40字以内・合計40〜70字（無ければ VA-C12）。文字の塊の数（目安15〜25）は合否に使わず、出力の `density.textBlocks` に写すだけにした（吹き出しなどプロンプトが足す字は構造データに無く、数え切れないため）。build の出力に `density`（headline の字数・ゾーンごとの組の数・組の合計・summary の行数と字数・文字の塊の数）と `diagramChecks` を足した
- `assets/reference-images/manifest.json` の `diagram-sample-cycle.png` の role を「情報量と画風の正本」にした。`generate-images-codex.js` の図解の起動指示文に、添付した見本と情報量をそろえ、引用した文字と並べたアイコンを省かないことを足した
- 図解の目視項目に6つ目の「情報量が見本 diagram-sample-cycle.png と同程度か」（`--information-density`）を足した。`visual-spec.json` の `reviewChecks.diagram` に1行足したので、`record-thumbnail-review.js` と `embed-visual-paths.js` は同じ値を読んで6項目を求める。サムネイルは5項目のまま
- 図解プロンプト設計書の定型文を2か所直した。summary は必須なので、LAYOUT の Bottom band・CONTENT の Summary 行・TYPOGRAPHY の summary の1文を常に書く。steps の丸数字（①②…）は引用符の外に置かず、「番号は丸で囲んだ数字を描く」と言葉で指示する。`build-visual-prompts.js` は `diagram.prompt.txt` があれば DP-C09・DP-C10 で照らし、出力の `promptChecks.diagram` に `checked` か `skipped-no-prompt` を書く。DP-C09 は、summary の各行が引用符つきでプロンプトにあり、bottom band の語があることを見る（作っていた途中では「summary が無いのに bottom band に触れたら止める」だったが、summary を必須にしたので向きを逆にした）
- 定型文の「a short chain of pictograms」を「three to five pictograms, each with its short Japanese label」にし、各ゾーンを見本と同じ密度で埋める1文と、NEGATIVE に「情報を省いて簡略化しない」の1文を足した。STYLE ブロックの文言は変えていない（`lint-thumbnail-prompt.js` の TL-03 がこの文から検出語を取るため）
- サムネイルプロンプト設計書の NEGATIVE の "no drop shadow" を "no text shadow" にした。影を禁じるのは文字だけで（TS-04）、象徴物には柔らかい影を許すため、起動指示文と食い違っていた。`lint-thumbnail-prompt.js` の分類の語と `generate-images-codex.js` のコメントも同じ考え方に直した
- `scripts/lib/visual-palette.js` の冒頭のコメントを、使う2か所が別の関数を使い、コントラストを判定するのは build だけであることが分かる書き方にした。`run-x-longpost-create` の `references/resource-map.md` の見本の扱いの行を、標準経路では `--require-reference-images` で止まり、WARN で進むのは単独で回したときだけ、と直した

### 1.4.1〜1.4.9 との合わせ方

- この版は 1.4.0 から作り始め、1.4.9 の上に載せ直した。1.4.x の4製品対応（`scripts/lib/presentation-tools.js` の `--host` の表、`generate-images-codex.js --check-codex`、SKILL.md の Runtime root contract）はそのまま残し、3枚標準をその上に当てた。`--host` の4製品の表は図解の receipt にも使う
- 同じコピーの検査は、作っていた時点では TL-13 と呼んでいた。1.4.x で日本語の地の文を見る TL-13 が先に入っていたため、TL-14 にした。TL-13 はそのまま残る

### 締めた判定

- TL-14 を足した（上の「変更」）。2サイズのコピー・象徴物がずれた構造データは、これまで通っていたが止まるようになった。テストの構造データの note 版を x 版と同じ値に直し、4つの欄のどれか1つをずらすと TL-14 だけで止まる対照テストを置いた
- VA-C11 を足した。図に描く欄に英字（全角を含む）がある構造データは止まる。zones[].id と chain[].icon の英字は止まらない対照テストを置いた
- DP-C09・DP-C10 を足した。図解のプロンプトに summary の各行の引用か bottom band の1文が無い、または引用符の外に丸数字がある、と止まる。両方がそろったプロンプトが通る対照テストと、引用が無い・bottom band が無い・言い換えた、の3つの落ちる側のテストを置いた
- 図解の情報量の基準（VA-C12・VA-C13 と VA-C04 の新しい範囲）を足した。各ゾーンの組が2つ以下・6つ以上、組の合計が9以下・17以上、summary が無い・1行が40字を超える・合計が40字未満か70字超、headline が19字以下か33字以上、heading に「：」が無い・2つある・前後が空、label が空か13字以上、の構造データは止まる。境界の値（headline 20・32字、summary 40・70字、組の合計10・16、label 2・12字）が通る対照テストを置いた
- summary を必須にした。これまでは省いてよかった。テストの構造データには summary を2行足した
- label の下限を2字にした。これまでは空文字（アイコンだけ）を許していた
- 画像の縦横比のずれが 0.01 を超えると FAIL にした。これまでは寸法を見ずに codex の画像をそのまま `{kind}.png` にしていた。2026-12-17 の生の寸法（1671x941・1983x793・1733x908）は通り、1024x1024 は止まる対照テストを置いた

### 緩めた判定

- 図解の headline を 20〜30 字から 20〜32 字にした。chain（各ゾーンのアイコンとラベルの組の数）を 2〜5 から 3〜5 にした（下限は締め、図全体の 10〜16 を足した）。作っていた途中では「タイトルは極めてシンプルに」に合わせて 6〜24 字・1〜5 にしていたが、2026-12-16 の差し戻し「図解がシンプルすぎます」を受けて、本人の見本 `diagram-sample-cycle.png` の量に合わせ直した
- label の上限を6字から12字にした。heading の範囲を 2〜12 字から 5〜18 字にした（「ラベル：中身」の形が入る長さ）
- ゾーンの conclusion（補足の一文）の1行の上限を 20 字から 24 字にした。基準の「20字前後」を上限にすると、前後の幅が無くなるため
- `build-visual-prompts.js --only` に diagram を含まないときは、図解の欄（headline・layout・zones・summary）の検査を外し、出力の `diagramChecks` に `skipped-not-in-only` と書く。サムネイルだけを作り直す回で、描かない図解の欄の古さに止められないようにするため。title・サムネイルの欄と、全欄にかける VA-C05・C06・C08 は `--only` によらず回る
- サムネイルの主文を「24 字以内」から 6〜16 字にした。副文 14 字以内・合計 24 字以内を新しく置いた
- サムネイルの背景を off-white の固定から、純白寄り（全チャンネルが 250 を超える）だけを不可にする形にした。暗い背景も通る（これまでは background-too-dark で FAIL）
- サムネイルの配色を固定4色から、構造データの palette（役割とコントラストを検査）にした
- `lint-thumbnail-prompt.js` の TL-05（NEGATIVE が禁じているべき語の分類）を3か所で緩めた。配色は saturated・high saturation・vivid primary を外し、neon・glowing・fluorescent・rainbow のどれかでよいことにした（彩度の高さそのものは禁じない）。版面は diagonal band・diagonal stripe を外し、cluttered・decorative rule・collage のどれかにした（象徴物の背後の斜めの面1枚は support 色として許す）。写実（photographic・photorealistic）の分類は写真素材（stock photo・photograph）に替え、主役の象徴物と添える小物の質感・奥行きを許した
- 1.4.x の TL-13（引用符の外の日本語）に例外を1つ置いた。核の語は TP-C11 で引用符の外の「」に置くため、核の語が日本語だと、設計書どおりのプロンプトでも TL-13 で止まっていた。「」の中身が同じプロンプトの引用符の中の文字列に含まれるときだけ、地の文から外す。引用に無い日本語を「」で囲んだ指示は、これまでどおり TL-13 で止まる。対照テストを2本置いた（核の語の「」は止まらない／引用に無い「人物を描かない」は止まる）
- TL-03 の検出語から `red ✕`・`single red` を外した。1.4.0 までの図解の赤の例外の文で、1.5.0 の図解の定型文には無い。サムネイルのプロンプトにこの2語があっても TL-03 では止まらない（赤のアクセント色そのものは palette で選べる）
- TL-05 の文字の装飾の分類の語 "drop shadow" を "text shadow" に替えた。NEGATIVE が文字の影だけを禁じていれば通り、限定なしの "drop shadow" を書いていなくても止まらない

## 1.4.9 — 2026-12-13

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。
- フィードバックのゴールシークで固定目標の hash を算出し、診断へ進む前に古い preview を閉じる手順と schema の参照先を揃えた。

## 1.4.8 — 2026-12-13

- 同梱のフィードバック受付で relation を確認し、ゴールシークの記録先と schema 参照を整えた。

## 1.4.7 — 2026-12-13

- 同梱のゴールシーク文書から周回状態 schema の正本を引けるようにした。

## 1.4.6 — 2026-12-13

- 同梱の改善手順に、ハンドオフ生成器はローカルの findings だけを受け取る境界を反映した。

## 1.4.5 — 2026-12-12

### Changed

- harness-creator と共通のフィードバックスキルと、単独導入向けの同梱資産を同期した。

## 1.4.4 — 2026-12-12

- harness-creator の入口統合に伴い、同梱のフィードバックと較正資料の参照を更新した。

## 1.4.3 — 2026-12-12

### Changed (2026-12-12 重複と過剰な仕組みの見直し・4 製品の読み替え)

- **plugin root の探し方**: `scripts/extract-plugin-root.py` と run-skill-feedback の写しを harness-creator の正本 0.3.0 に合わせた。`.antigravity-plugin/plugin.json` だけを持つ Antigravity の配布物も plugin root と認める。 run-skill-feedback の `notion_config.py` も 3 製品の `plugin.json` から plugin の名前を読み、Claude Code 以外だけを入れた環境でも設定の置き場を plugin root に決める。
- **4 製品の読み替え**: SKILL.md の plugin root の行を、Claude Code 以外 (Codex・Antigravity・Grok) では 3 製品の manifest のどれかを持つ祖先を探す形にした。読み替えの中身は harness-creator の `skills/ref-cross-platform-runtime/references/runtime-portability.md` に置き、ここでは 1 行で指す。
- **README**: Claude Code・Antigravity・Grok への clone からの入れ方は repo の README「Part 1: 導入」を指すようにし、plugin root の説明を 4 製品に広げた。

## 1.4.2 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 1.4.3 までの変更は 1.4.3 の節にまとめて書いた。

## 1.4.1 — 2026-12-11

- build-plugin-release.py の途中の自動採番で作られた版。この版から 1.4.3 までの変更は 1.4.3 の節にまとめて書いた。

## 1.4.0 — 2026-11-29

移植元（ボルト版）`x-longpost-creator` 3.31.0 の中身を取り込み、こちらを正本にした版である。ボルト版は本番で1回通るまで残し、その後は本 plugin だけを直す。1.3.x までの本 plugin は移植元 3.14.0 から作ったもので、その後に移植元で増えた「書く前に読むもの」（本人の指示・手直しの台帳・直近の書き方・届け方の学び）と、段を束ねるスクリプトが入っていなかった。二つを並べて使うと同じ規則が二か所で別々に変わるので、こちらへ寄せた。

### 変更（移植元 3.31.0 の取り込み）

- 長文A/Bの字数を 1800〜2200 から 1800〜2500 にした（2026-11-28 の本人の決定。根拠の実測は `ref-x-longpost-canon` の食い違い表の 1）。count-chars の呼び出し・SKILL・prompts・references・`plugin-composition.yaml`・`EVALS.json`・README・両方の `plugin.json` の説明の記載を揃えた
- scripts を 14 本足した。`verify-longpost.js`（完成ファイル1本の最終検証）、`xl-check.js`（Step 8 の検査をまとめて回す）、`format-blocks.js`（長文Bを長文Aから作る・塊の測定）、`extract-recent-style.js` / `check-recent-style.js` / `style-profile-lib.js`（直近3日分の書き方を読む・照らす）、`style-ledger.js`（AIの初校と本人の手直しの台帳）、`reach-learnings.js`（届け方の学び）、`prep.js` / `role-pack.js` / `assemble.js` / `apply-review.js` / `place.js`（段を束ねる）、`lib/xlp-paths.js`（置き場の決め方）
- 置き場は `lib/xlp-paths.js` の1か所で決める。引数 → `XLP_OUTPUT_DIR` → `${XLP_VAULT_ROOT}/05_Project/X` の順で、どれも無ければ何も書かずに止まる。00ネタの一覧は 引数 → `XLP_NETA_FILE` → `output-config.json` の `paths.netaFile` の順で決める。決まったかどうかは `node scripts/lib/xlp-paths.js --print` で見られる。`generate-filename.js` だけは xlp-paths を使わず env から決める。個人の絶対パスは持たない
- 出力先の下に `_style/`（本人の手直しの台帳 `ledger.json`・AIの初校 `drafts/<投稿日>.json`・本人の指示 `style-rules-confirmed.json`）と `_reach/`（届け方の学びと、回ごとの時間 `runs/<投稿日>.json`）を置く。どちらも .md にしない
- references を足した。`natural-voice-principles.md`・`short-post-voice.md`（短文の語り口）、`reach-learnings-guide.md`・`reach-variety-guide.md`（届け方の学び）、`skills/run-x-longpost-create/references/` の `fast-path.md`・`fast-path-roles.md`・`steps.md`・`step-gates.md`（長文と8投稿の回の進め方）。共有 references は 6 本から 10 本になった
- assets に `style-rules-confirmed.json`（本人が認めた語尾・言い回しの指示。`check-recent-style.js` の C の判定元）と `role-reading.json`（役ごとに読む節と量の記録。`role-pack.js` が読む）を足した。本人の指示は `--rules` → `<出力先>/_style/style-rules-confirmed.json` → 同梱の写し の順で読む。足すときは `_style/` の側へ入れ、同梱の写しは書き換えない
- `validate-headings.js` の F4 を直した。長文Bの `【…】` 行のうち、見出しとして数えた行（F6 と同じ数え方）だけを比較から外す。長文Aの本文にもある `【…】` 行（告知の題名など）は B に残して比べる。これまでは B の `【…】` 行を全部外していたので、A の本文にある `【…】` 行が B だけで抜けても通っていた
- F5 の文の切れ目を `format-blocks.js` が長文Bを割る点と同じにした。判定は `scripts/lib/text-rules.js` の共有関数（`scanSentenceBreaks`・`splitSentences`・`stepSentenceLine`・`findLinesWithSentenceBreak`）1か所に置き、`validate-headings.js` と `format-blocks.js` の両方がそれを使う。括弧の中の「？」「！」は文の切れ目に数えない（「。」は括弧の中でも数える）
- `format-blocks.js` は文末の「？」「！」の後でも長文Bを割る（括弧の中では割らない）。括弧の深さは長文Aの行をまたいで持ち越し、空行と `【…】` の行で 0 に戻す（F5 も同じ関数で同じ所で戻す）。F5 を緩めずに、作る側を検査に合わせた
- 見出しの H11 を移植元から取り込んだ。警告だけで、終了コードは変えない。H10 の見出し語の一覧は `style-profile-lib.js` の `NG_ROLE_HEADINGS` 1か所に置き、`validate-headings.js` はそこから読む
- `calculate-next-date.js` を移植元に合わせた。00ネタの一覧は `--neta-file` → `XLP_NETA_FILE` → `output-config.json` の `paths.netaFile` の順で探し、決まらなければ終了コード 1。`--neta-file` を値なしで渡すと終了コード 2（これまでは黙って無視していた）。暦に無い予約の日付（`2026-99-99` など）は候補から外して `reservedExcluded` に出し、`0000-00-00` は候補にも予約にも数えない。日付の足し算は UTC で行う
- `assets/output-template.md` を移植元に合わせた。frontmatter に `excalidraw-open-md: true`、末尾に `# Excalidraw Data`（空の図）を置く。長文Bの欄（`{{投稿文_長文B}}`）は空で展開し、`format-blocks.js` が長文Aから作る。ハッシュタグは 10 個。`expand-template.js` の Usage に、アイデアコンパスは展開のときは空で Step 7.5 で埋めること、ハッシュタグを空で渡すと H1・H3 で落ちることを書いた
- `ref-x-longpost-canon` の索引を 3.31.0 に合わせた。出典を v3.31.0 とし「今後の正本はこのプラグイン」と書いた。H1〜H11、短文の語り口・語尾と言い回し・本人の指示・`writing-guidelines.md` §7・届け方の学び・`verify-longpost.js` の行を足し、字数の行を 1800〜2500 にした。食い違い表の 1 に字数を変えた根拠（本人の決定と 15 本の実測）を、8 に `references/vault-history/` を置いた
- README・`references/package-contract.json`・`skills/run-x-longpost-create/references/output-config.json` に、置き場の決め方と決まらないときの終了コード、`XLP_NETA_FILE`・`XLP_LOG_FILE`・`XLP_REFERENCE_IMAGE_DIR`、`xlp-paths.js --print`、`_style/`・`_reach/` を書いた。README には足したスクリプトの表（「書く前・組み立て・置くためのスクリプト」）と、`check-recent-style.js`・`verify-longpost.js`・`xl-check.js` の終了コードの行を足した
- 両方の `plugin.json` の説明（codex の `shortDescription`・`longDescription` も）に、書く前に読むもの（本人の指示・手直しの台帳・直近の書き方）、機械検査の語尾と言い回し、長文と 8 投稿の回の届け方の学びを足した
- ROADMAP で、移植元 3.31.0 の取り込みを「実装済み」に、検証フラグの既定化を「一部実装」（`xl-check.js`・`assemble.js` は `--file --strict-h2-count` を常に付ける）にした。CHANGELOG の行に、移植元 3.31.0 までの履歴は `references/vault-history/` に写して残すことを書いた
- skill の本文・prompts・共有 references を移植元 3.31.0 に揃えた。plugin の決まり（`${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` の書き方、制約 ID の接頭辞 MP- / IC- / SP- / TR-、`heading-title-guide.md` の名前、F4〜F6・`--strict-h2-count`）はこちらのまま残した。もとからある scripts の Usage の書き方も `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` に揃え、`check-no-emoji.js`・`validate-title.js` の注記に、絵文字の判定は `lib/text-rules.js` の同じ式（H6・NG2 と共通）であることを書いた
- `plugin-composition.yaml` の capabilities に新しい CLI を、dependencies に3つの skill から呼ぶスクリプトを足した。部品の `lib/xlp-paths.js` と `style-profile-lib.js` はどちらにも入れない

### 変更（plugin の検査に合わせた所）

- 3つの run skill（`run-x-longpost-create`・`run-x-multipost-create`・`run-x-shortpost-optimize`）の本文に `## Purpose & Output Contract` と `## Gotchas` の節を置いた。出力物と出し方の約束は Purpose & Output Contract の1か所に書き、ほかの節はそこを指す
- 出力先を使うスクリプトの終了コード 2 を「不合格ではなく、回せなかった印」と書き揃え、各 skill の Gotchas の1項目めに置いた。ほかの節の 2 の扱いはそこを指す。2 のときは推測した場所へ進まず、出力先か引数・入力を直して回し直す。過去の投稿が1本も無い初回だけは、2 だったことを提示に書き添え、語尾と言い回しを人が確かめる
  - `run-x-longpost-create` と `run-x-multipost-create` は、理由を「引数の誤り・入力のファイルが無い・読めない・出力先が決まらない、など」と開いた形で書き、スクリプトごとの理由は各コマンドの注記に置いた。「出力先に読める過去の投稿が無い」は `check-recent-style.js` だけの理由として別の文に分けた
  - `run-x-multipost-create` の Gotchas 1 の主語を、Step 1.5・1.6・2・2.6 で回す4本（`extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js`・`reach-learnings.js`）にした
  - `run-x-shortpost-optimize` は回すスクリプトが少ないので、理由を閉じた形のまま置いた
- `run-x-multipost-create` の Pre-choice と Script First に、verify-longpost の BR6・BR7（1行の字数）は終了コードでなく verify の出力の行で決めることを書いた（8投稿だけのファイルでは verify の終了コードは必ず 1 になる）。Pre-choice の check-recent-style の項から、初回の扱い（Gotchas の1項目め）を指した。frontmatter の `script_refs` を本文で回すスクリプトに揃えた
- `run-x-shortpost-optimize` の確定の条件に、字数の上限（`count-chars.js` の `--max`）を入れた
- 会話で返すだけの回（`run-x-multipost-create` の会話で返す回・`run-x-shortpost-optimize`）は、Step 1.5 の `extract-recent-style.js` に `--no-collect` を付けた。出力先の台帳（`_style/ledger.json`）を書かないためである。ファイルに書く回は外して、本人の手直しを台帳に集める
- `run-x-shortpost-optimize` の `count-chars.js` の呼び出しを `--file "[作業フォルダ]/post.txt" --min 180 --max 220 --check-lines --line-min 0 --line-max 30` にした。`--min`・`--max` が無いと終了コード 2 で止まり、`--line-min` が無いと全行が too_short になるためである
- `run-x-longpost-create` の SKILL.md 本文が 300 行を超えていたので、「実行手順」の Step 0〜8（Step 7 の最初の段落は SKILL.md に残した）と「ベストプラクティス」（表・禁止表現リスト・見出し作成のガイドライン）を外へ出した。詳しい手順とベストプラクティスは `references/steps.md`（移植元 3.31.0 の steps.md を元にした）に、各 Step の要点と合否を決めるコマンドは新しい `references/step-gates.md` に置いた。手順の正本は `steps.md` で、`step-gates.md` と食い違ったら `steps.md` を正とする
- `run-x-longpost-create` の書き分け
  - 終了コード 2 に触れる SKILL.md の各所（frontmatter の成功の条件・Pre-choice・「パス変数」・「絶対遵守ルール」の Step 8 の行）を、Gotchas の1項目めへつないだ。`steps.md`・`step-gates.md` のコマンドの注記は、2 の理由をその場に書いている
  - スレッド分割の手順の正本を `references/steps.md` の Step 7 に置き、SKILL.md・`step-gates.md`・`resource-map.md`・`workflow-diagrams.md`・`assets/output-template.md` はそこを指す形にした
  - `log_usage.js` の成功の記録の `--phase` を Step の名前（`"Step 8 place"`）にした。`place.js --log-usage` も同じ名前で呼ぶ
  - `steps.md`・`step-gates.md` の `generate-filename.js` の注記で、終了コードを書き分けた。1 は三つの意味（題名が50文字を超える・出力先が決まらない・`--title` が空白だけ）、2 は `--date`・`--title` が無いか `--date` が YYYY-MM-DD でないとき。`generate-filename.js` 本体は変えていない
  - 「設定の誤り」と書いていた所（steps.md 4・step-gates.md 3・README.md 2 の 9 か所）を、「回せなかった（…）」の括弧の中に何が誤っていたかを書く形に直した
  - `check-recent-style.js` の終了コード 2 の分け方の正本を `references/steps.md` Step 8 のコマンドの注記とし、`resource-map.md` と `steps.md` のリソース一覧の文をそれに合わせた
  - `check-recent-style.js` の usage の終了コードの説明に、2 になる理由のうち「出力先が決まらない」「比べる過去の投稿が無い」を足した（文書の側には書いてあった）
- SKILL.md の `<x-dir>/../..` という相対パスの書き方を、「`--x-dir` を渡した回は `--x-dir` の2つ上のフォルダ、渡さない回は `${XLP_VAULT_ROOT}` が既定」の文に直した（plugin の外を指す相対パスを置かない）
- 足した scripts のうち、実行する 12 本を実行権限（755）で置いた（PKG-007）。部品の `style-profile-lib.js` と `lib/xlp-paths.js` は 644。もとからあるファイルの mode は変えていない
- `assets/role-reading.json` の measured を今の本文で測り直し、11 の役とも limit を measured の1.1倍（切り上げ）にした
- repo の `scripts/goal-seek-lint-baseline.json` から、`run-x-longpost-create` の `step-outside-catalog` を外した（今は当たらない）
- content-review の評価記録（`eval-log/x-longpost-creator/<skill>/content-review/`）を3つの skill とも今の SKILL.md で作り直した（rubric と elegance の 6 件とも PASS）。人が読む評価と本番の試運転は未実施として記録してあり、本番の1回の後に作り直す

### テスト

- `tests/scripts-plugins/test_x_longpost_creator__text_pipeline.py` に、F4（長文Aの本文にもある `【…】` 行を B だけから消すと落ちる。見出しの `【…】` 行は比べない）、F5 と `format-blocks.js` の文の切れ目（括弧の外の「？」「！」の後で割り、括弧の中では割らない。「。」は括弧の中でも割る）、括弧の深さの持ち越しと、空行・`【…】` の行での戻りを足した
- `tests/scripts-plugins/test_x_longpost_creator__selftest.py` を足した。`prep.js`・`place.js`・`assemble.js`・`apply-review.js`・`role-pack.js`・`reach-learnings.js` の自己検査を、`XLP_` で始まる env を外して回し、全部通ることを見る

### 既知の差・例外

- 出力先に読める過去の投稿が1本も無いとき、`check-recent-style.js` と `xl-check.js` は終了コード 2 で止まる（比べる相手がいない）。「検査して0件」と「比べる相手がいない」を終了コードで分けるためで、移植元と同じ動きである。このため最初の1本目は `xl-check.js` が必ず 2 になる
- 出力先（置き場）が決まらないときの終了コードは、スクリプトで違う。`lib/xlp-paths.js` で出力先を読む入口（SKILL.md「パス変数」に並べた `prep.js`・`place.js`・`extract-recent-style.js`・`check-recent-style.js`・`style-ledger.js`・`reach-learnings.js`）は 2。env だけで決める `generate-filename.js` は 1、00ネタの一覧が決まらない `calculate-next-date.js` は 1、`log_usage.js` は記録を飛ばして 0。`lib/xlp-paths.js --print` は決まらないことを 1 で返し、これは契約として変えていない
- 終了コード 1 には、判定の不合格のほかに「対象が無い」もある。`extract-recent-style.js` の初回（読む過去の投稿が無い）、`reach-learnings.js` の学びが無い・投稿が見つからないとき、`style-ledger.js` の対象が無いときは 1 を返す。同じ初回でも `check-recent-style.js` は 2 になる（上の1項目め）
- `verify-longpost.js` の BR2（長文Bの1行2文以上）は `style-profile-lib.js` の `blockMetrics` で数え、「。」が2つ以上ある行だけを数える。F5・`format-blocks.js` の切れ目（「？」「！」も含む）とは揃えていない。移植元と判定を同じに保つためで、揃えるかは別に決める
- `verify-longpost.js` はスレッド分割の節を禁止語（NG1）と絵文字（NG2）でだけ見て、1ツイート140文字以内と【n/N】の連番は見ない。この2つは人が確かめる
- `count-chars.js` は字数が範囲の外だと、上限を超えたときも下限に届かないときも終了コード 1 を返す。どちらかは出力の JSON で見る。`run-x-shortpost-optimize` の呼び出し（`--min 180 --max 220`）も同じで、終了コードだけでは上限を超えたのか下限に届かないのか分からない

### 個人のデータ

- 本 plugin は特定の書き手の文体で書く前提のままで、`distributable`（`references/package-contract.json`）は false のまま。今回、本人の指示（`assets/style-rules-confirmed.json`）と、移植元の変更履歴・使用記録（`references/vault-history/changelog.md`・`LOGS.md`）を含めた。本人の了承を得て入れている

## 1.3.13 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.3.12 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.3.11 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.3.10 — 2026-11-16

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.3.9 — 2026-11-02

- build-plugin-release.py の自動採番で作られた版。変更内容の記述は未記入。

## 1.3.8 — 2026-10-30

- `run-skill-feedback`: 必須項目を「要望タイトル・要望種別・やってほしいこと」の 3 つに絞った。背景・優先度・重要度・関連 URL は任意で、利用者が示した値だけを保持する (優先度と重要度は未指定なら中)。対象スキル名は同定の確定値から自動で設定し、対象プラグインを確定できないときは「不明」で投入せず、ヒアリングへ戻る。

## 1.3.7 — 2026-10-12

- 版番号だけを上げた。中身は 1.3.6 と同じ。利用者の手元の local marketplace には、1.3.6 の版番号のまま中身の違うもの（PR #85 の途中の作業ツリー）が入っていた。同じ版番号で中身が2通りあると、どちらが入っているかを版で見分けられないので、区別のために上げた。

## 1.3.6 — 2026-10-10

1.3.5 に続く投影の追従版である。他 plugin が所有する正本（`scripts/extract-plugin-root.py` と、`run-skill-feedback` に同梱する validator）と guard runtime の更新を写した。本 plugin 固有の機能変更はない。

### 変更

- `scripts/extract-plugin-root.py` を正本の 0.2.0 へ追随させた。他プロジェクト専用（`scope` が `project` / `local`）の登録しか無い `<plugin>@<marketplace>` は、cache の `<marketplace>/<plugin>/` の下を version を問わず候補から除く（upgrade 後に残った古い version のディレクトリも含む）。同じ marketplace に有効な登録があれば、除くのはその installPath だけにする
- 同 script が semver の prerelease と build metadata を読むようになった。同じ X.Y.Z なら正式版を先に選ぶ。docstring に、正本を既定の `--from` で起動すると結果が install の状況に左右されるという注意を足した
- `skills/run-skill-feedback/scripts/validate-inline-goal-seek-anchor.py` を正本へ追随させた。中間成果物の iteration が0以上の整数の連番であること、progress の iteration が最後の iteration と一致することを検査する。非 UTF-8・深すぎる入れ子・OSError は終了コード 2、`original_goal` が文字列でないときと対になっていない surrogate を含むときは 1 で止まる
- `artifact-delivery.json` の guard runtime 固定値（`runner_sha256`）を、いまの guard runtime に合わせた

## 1.3.5 — 2026-10-10

他 plugin が所有する正本（共通 skill `run-skill-feedback` と `scripts/extract-plugin-root.py`）と external-mutation guard の runtime が更新されたことに伴う投影の追従版である。本 plugin 固有の機能変更はない。

### 変更

- `skills/run-skill-feedback/SKILL.md` のゴールシーク配線を正本へ追随させた。progress・中間成果物・goal-spec の置き場を host の作業ディレクトリ起点の絶対パスで解決し、環境変数が空なら連結しない。初回の依頼文 `original_goal` とその SHA-256 を固定して周回間の書き換えを許さず、`max_loops: 5` で必ず停止して未達は `open_issues` へ残す
- 同 SKILL.md にゴールシーク検証の節が入った。毎周回末と完了報告前に同梱 validator を通し、終了コード 0 だけをアンカー合格とする。検査を実行せずに合格を宣言しない
- `skills/run-skill-feedback/scripts/validate-inline-goal-seek-anchor.py` を同梱した (正本は `plugins/harness-creator/skills/run-build-skill/templates/goal-seek-runtime/scripts/validate-inline-goal-seek-anchor.py`。`lint-vendored-ssot.py` が byte 一致を検査する)。証跡の実在・非空 JSONL・全行の必須キー・`original_goal` の不変性・SHA-256 一致を見て、契約違反は 1、IO/JSON/引数の誤りは 2 で止まる
- 同 skill の frontmatter で `description` を短い宣言形へ改め、`combinators: [with-feedback-contract]` と `script_refs` の validator を追加した。あわせてタイトルと Purpose & Output Contract 節を guard CLI ブロックの後ろから frontmatter 直後へ移し、禁則（利用者の承認なしの Notion 登録・未登録プラグインへの投入・実行していない検証の成功報告）を明記した
- `scripts/extract-plugin-root.py` を正本へ追随させた。他プロジェクト専用 (`scope` が `project` / `local`) の install 先を、sibling 探索と cache fallback の候補からも除くようになった。従来これを候補から外していたのは `installed_plugins.json` 由来の行だけで、同じ場所がディレクトリ探索経由で候補に戻っていた。同じ path に有効な登録もある場合は共有 install として許可する
- `artifact-delivery.json` の guard runtime 固定値 (`runner_sha256`) を更新した

## 1.3.4 — 2026-10-10

`run-skill-feedback` のゴールシーク配線を、同梱の検査で確かめられる形にした。x-longpost の生成機能そのものは変わらない。

### 変更

- `skills/run-skill-feedback/SKILL.md` のゴールシーク配線を書き直した。`original_goal` と、その SHA-256 を progress に固定する。各周回の中間成果物には validator の `REQUIRED_KEYS`（6キー）を必ず入れる。`max_loops: 5` で止まり、達成できなかった条件を完了として扱わない
- `skills/run-skill-feedback/scripts/validate-inline-goal-seek-anchor.py` を同梱した。生成元は harness-creator の `run-build-skill/templates/goal-seek-runtime/` で、`lint-vendored-ssot.py` が byte 一致を検査する。検査が終了コード0で終わったときだけアンカーの合格とする
- 本文の見出しと `## Purpose & Output Contract` を frontmatter の直後へ移した。あわせて禁則（利用者の承認なしの Notion 登録、未登録プラグインへの投入、実行していない検証の成功報告）を明記した。description は「いつ呼ぶか」の2条件に絞った
- `combinators: [with-feedback-contract]` を frontmatter に足した
- `artifact-delivery.json` の外部変更ガードの runtime 固定値（`runner_sha256`）を、guard runtime の更新に合わせて変えた

## 1.3.3 — 2026-10-05

install した環境でも、外部への変更 (Notion への改善要望の起票など) の前に通す確認手順が動くようにした。本 plugin の機能変更はない。

### 変更

- `skills/run-skill-feedback/SKILL.md` の確認手順で、guard を持つ `skill-governance-adapters` plugin の場所を `<plugin root>/..` から推測せず、同梱の `scripts/extract-plugin-root.py` で解決するようにした。install 先は `<cache>/<marketplace>/<plugin>/<version>/` なので、`..` では隣の plugin に届かない。見つからないときは外部への変更をせずに止まる
- `scripts/extract-plugin-root.py` を同梱した (正本は repo の `scripts/extract-plugin-root.py`。`lint-vendored-ssot.py` が byte 一致を検査する)
- goal-seek の正本への参照を、harness-creator plugin のパスを示す出典表記にした

## 1.3.2 — 2026-10-05

external-mutation guard の runtime が更新されたことに伴う投影の追従版である。本 plugin 固有の機能変更はない。

guard runtime は全 plugin の `artifact-delivery.json` に `runner_sha256` として固定されている。runtime の遮断対象から `gh pr` が外れたため、その固定値を更新した 21 plugin のひとつとして版が上がった。

### 変更

- `artifact-delivery.json` の guard runtime 固定値 (`runner_sha256`) を更新した

## 1.3.1 — 2026-10-04

1.3.0 の内容を、インストール済みの Claude Code へ確実に届けるための再リリースである。本 plugin の機能変更はない。

1.3.0 は開発途中の状態（F5 を緩和する前の「1行につきちょうど1文」の判定）のまま、一度ローカルの Claude Code へ入っていた。Claude CLI は同じ版番号のキャッシュを取り直さないため、確定版の 1.3.0 を install しても旧い中身が使われ続けていた。版を上げることで、確定版の中身が入り直す。

### 変更

- 版番号だけを 1.3.1 へ上げた。1.3.0 で確定した F5 の緩和・F6 の追加・見出し `【】` 規則はそのまま届く

## 1.3.0 — 2026-09-07

長文Bパターンの見出しを `【】` で囲む規則を追加し、Bの改行判定を実運用に合わせて直した版である。

Bパターンはコードブロック内のプレーンテキストなので `##` が使えず、見出しと本文の区別が読み手にも検証器にも付かなかった。見出しを `【見出し文言】` の単独1行にすることで、Aの見出し2との対応を機械的に照合できるようにした。

### 変更

- 見出し構造の絶対ルールへ R3 を追加した。長文Bでは、Aの見出し2に対応する行を `【見出し文言】` の単独1行にする。文言と順序はAの見出し2と完全一致させ、先頭のタイトル行（F1の対象）と本文行は囲まない
- `scripts/validate-headings.js` へ F6 を追加した。Bの見出しが `【】` で囲まれ、Aの見出し2と順序込みで一致するかを検証する
- F4 のA/B同値比較で、Bの `【…】` 見出し行を比較対象から除くようにした。Aが `##` 行を除くのと対称の扱いである
- F5 の判定を「Bの非空本文行が1行につきちょうど1文」から「1行に2文以上を詰めない（終端記号が0個または1個で、あるなら行末）」へ緩和した。このスキルのB改行は文字数ではなく文脈（文節・句読点の切れ目）で切るため1文が複数行にまたがるのが正しく、旧F5は実運用の正しい出力をすべてFAILにしていた。`【…】` 見出し行はF5の対象外とする

## 1.2.6 — 2026-09-04

external-mutation guard の runtime が更新されたことに伴う投影の追従版である。本 plugin 固有の機能変更はない。

guard runtime は全 plugin の `artifact-delivery.json` に `runner_sha256` / `schema_sha256` として固定されている。runtime 本体に intent grant 経路が入ったため、その固定値を更新した 21 plugin のひとつとして版が上がった。

### 変更

- `references/artifact-delivery.json` の guard runtime 固定値 (`runner_sha256` / `schema_sha256`) を更新した

## 1.2.3 — 2026-09-02

1.2.2 で 4 skill の実行手順だけに入れた plugin root の二段構え表記を、plugin 内のすべての面へ広げた版である。機能の変更はない。

1.2.2 の時点では skill の実行手順だけを直したが、そこから読まれる prompts・references と、利用者へパスを提示する scripts のエラーメッセージが Claude Code 専用の変数のまま残っていた。skill が二段構えで解決しても、その先で読むファイルが `${CLAUDE_PLUGIN_ROOT}` を裸で書いていれば Codex では空文字へ展開され、`/prompts/...` という絶対パスを読みに行って静かに失敗する。表記が面ごとにばらついている状態そのものが欠陥だった。

### 変更

- plugin 内で `${CLAUDE_PLUGIN_ROOT}` を裸で書いていた箇所を prompts・references・scripts まで残らず `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` へ統一した。`scripts/expand-template.js` はテンプレートリテラル内にあるため内側の `$` もエスケープしてある
- `skills/ref-x-longpost-canon/` へ `runtime_root_policy: host-skill-path` と Runtime root contract 節を追加した。本 skill は `Read` のみを持ち自らは shell を起動しないが、正本一覧の全パスが plugin root 起点で書かれているため、開く側がどう解決すべきかを skill 単体から判断できる必要がある
- `.claude-plugin/plugin.json` の `dependencies` から `harness-creator` を外した。`references/package-contract.json` の `depends_on` (設計上どの plugin に依っているか) と `plugin.json` の `dependencies` (install 時に何を一緒に解決するか) は別のものを指す。run-skill-feedback は実体コピーで自己完結するため install に所有者を引き連れる必要がなく、他 20 plugin もそう宣言している

### テスト

- `test_plugin_root_is_always_written_in_the_host_neutral_form` を追加した。裸で書かれた箇所を件数ではなく存在で検出する。規約を説明する散文が変数名を地の文で名指すのは違反にしない
- `test_runtime_root_contract_is_declared_where_skills_are_read` を追加した。root を参照する skill が解決規約を自分の中で宣言していることを見る。skill は 1 本ずつ独立に読まれるため、README の記載はその skill だけを渡されたホストには届かない
- `test_governance_dependency_follows_repository_convention` を書き直した。2 層の依存宣言を一致するものとして検査していたのを、期待値を直書きせず他 plugin の慣行から導出する形へ改めた

## 1.2.2 — 2026-09-02

他の 20 plugin が満たしていた plugin 横断の規約を、本 plugin だけが満たしていなかったのを揃えた版である。機能の変更はない。

これらは plugin 総数を直書きしたテスト (`assert plugin_count == 20`) が件数の段階で先に落ちていたため、その先の中身の検査に一度も到達しておらず、追加当初から検出されていなかった。総数を 21 に直して初めて全項目が走った。

### 変更

- `skills/run-skill-feedback/` を配備した。全 plugin へ同一内容で配備される共通 skill で、正本は harness-creator が所有する。install 先には自分の plugin ディレクトリしか展開されず symlink は切れるため、実体コピーで持ち `runtime_dependencies` へ `owned-vendored` として所有者を明記する。あわせて `entry_points` / `plugin-composition.yaml` / `artifact-delivery.json` / README へ反映した
- `references/package-contract.json` を schema 準拠に直した。`package_mode` に schema の列挙に無い `standalone` を書いていたのを `bundle` にし、`runtime_dependencies` へ node / codex を `external-runtime` として書いていたのを取り下げた。この枠は「他 plugin が所有する capability」の申告先であり (schema の `owner` は plugin 名、`local_path` / `owner_route` は `skills/` パスに固定されている)、PATH 上の外部バイナリを書く場所ではない。node / codex の要件は `notes` へ移した
- 4 skill の実行手順にある Claude Code 専用の plugin root 変数を `${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}` へ揃え、frontmatter へ `runtime_root_policy: host-skill-path` と本文の Runtime root contract 節を追加した。Claude Code は `CLAUDE_PLUGIN_ROOT` を与えるが Codex は与えないため、二段構えにしないと Codex 側で解決できない

## 1.2.1 — 2026-09-01

「改善ループは利用者の選択より後にしか動かない」ことを、散文だけでなく frontmatter からも機械的に読み取れるようにした版である。

### 変更

- 4 skill の `feedback_contract` へ `activation_state: semantic_evaluator_started` を追加した。本文の「Post-choice selected improvement execution」節には元からそう書いてあったが、`lint-entrypoint-artifact-first.py` は frontmatter 側の宣言を見るため、宣言の無い `max_iterations > 0` は「選択前に回りうる改善ループ」として fail-closed で止まっていた。散文と機械宣言が食い違ったのであり、規定そのものは変えていない

## 1.2.0 — 2026-09-01

パターンAから X 5:2 と note 実 PNG 1280x670 のサムネイル2枚を必ず作る導線へ統一した。図解は明示指定時のみ optional である。

### 変更

- `build-visual-prompts.js` / `generate-images-codex.js` / `validate-visual-assets.js` の既定対象を2サムネイルに揃え、note の作業 PNG 自体を 1280x670 で生成・strict 検証するようにした
- サムネイル主文の下限を6文字にし、利用者が良いと判断した過去投稿の見本に合わせ、図形のみ控えめな紙工作風の質感と浅い影を許可した。人物、情報商材的意匠、文字の影、写真的な3Dは引き続き禁止する
- `lint-thumbnail-prompt.js --structure` に TL-11（構造データと画像内文言の一致）と TL-12（2サムネイル間の STYLE / TYPOGRAPHY / NEGATIVE 一致）を追加した
- `generate-images-codex.js` の meta にプロンプト・構造・参照画像・生成 PNG の SHA256、Codex セッション、executor/version、seed 非対応を記録するようにした
- `record-thumbnail-review.js` を追加した。指定作業フォルダの同じ絶対パスを Claude Code は `Read`、Codex は `view_image` で開き、5項目の PASS と画像 SHA256 を review receipt に結び付ける。`embed-visual-paths.js` は receipt と現物 hash が一致しなければ fail-closed で停止する

## 1.1.2 — 2026-09-01

機能の変更はない。1.1.0 の内容をリリース記録（`marketplaces/local/plugin-fingerprints.json`）へ初めて登録した版である。

`build-plugin-release.py` は「記録に無い」ことを「内容が変わった」とみなして patch を進めるため、初登録では必ず番号が1つ動く。さらに fingerprint は本 CHANGELOG も対象に含むので、登録後に履歴を書き足すとまた差分になる。そのため版番号は**先に**この見出しへ書き、その状態で登録を1回だけ走らせて収束させている。1.1.0 と 1.1.1 は記録に載る前の番号であり、配布されていない。

## 1.1.0 — 2026-08-31

長文投稿の冒頭に置く図解と、X・note のサムネイルを Codex Image2 で生成する経路を追加した。既存の長文投稿・短文投稿の挙動は変えていない。

### 追加

- skill `run-x-visual-generate`。確定した長文投稿パターンAの論理構造を三分割へ再編し、図解（16:9）・X サムネイル（5:2）・note サムネイル（1280x670）の3枚を生成して投稿ファイルの該当欄へ差し込む
- 画風と版面の references 4 本。機械可読正本 `references/visual-spec.json`（kind・生成/納品寸法・比率・横断 text rule）と、意味説明の `references/diagram-style-canon.md` / `references/icon-vocabulary.md` / `references/thumbnail-specs.md`
- prompts 3 本。`x-longpost-analyze-visual-structure.md`（本文 → `visual-structure.json`）、`x-longpost-design-diagram-prompt.md` / `x-longpost-design-thumbnail-prompt.md`（構造データ → 5 ブロック構成の生成プロンプト）
- scripts 4 本。`build-visual-prompts.js`（構造データの制約検証と meta 生成）、`generate-images-codex.js`（codex 経由の生成と PNG 署名による回収）、`validate-visual-assets.js`（PNG の IHDR から寸法と color type を直読し比率と背景の不透明性を検証）、`embed-visual-paths.js`（投稿ファイルへの冪等な差し込み）
- `tests/scripts-plugins/test_x_longpost_creator__visual_pipeline.py`（64 ケース）。制約違反を1点ずつ注入するケースと無課金の偽 Codex 統合ケースで、検証器が実際に止め、session 画像を指定先へ回収できることを確かめる。生成 meta・画像検証・説明表が `visual-spec.json` と一致することも直接検査する
- env `XLP_IMAGE_DIR`（投稿固有の作業先として明示）と `XLP_ATTACHMENT_DIR`（最終添付先。未設定時は `${XLP_VAULT_ROOT}/02_Configs/Extra`）
- `references/thumbnail-style-canon.md`。サムネイル2種（5:2 と 1280x670）の画風・配色・禁止事項の正本。絶対ルール TS-01〜TS-12、インパクトを装飾ではなく余白と要素削減で作る4手段、情報商材的意匠の名指し禁止リスト6分類、サムネイル固有の退化7種を持つ
- `scripts/lint-thumbnail-prompt.js`。サムネイル2種の `.prompt.txt` を**画像生成の前**に検証する（TL-01〜TL-10）。5ブロックの充足、palette の hex 指定、図解 STYLE の混入、人物禁止、情報商材的意匠6分類、透過禁止、余白と枠線、canvas 比率、引用日本語の本数と字数、絵文字と禁止語を見る
- `scripts/lib/png-background.js`。PNG の IDAT を zlib で展開して四隅（各辺から 2% 内側）の画素を採り、背景色を機械判定する。フィルタ解除は 5 種すべてを実装。対応範囲外（bit depth 8 以外・インタレース・パレット）は判定せず WARN に留める
- `visual-spec.json` に `palettes`（`diagram` / `thumbnail`）と、kind ごとの `palette` / `styleCanon` / `background` を追加した。配色の差し替えはこの1ファイルで完結する
- `assets/reference-images/`（`manifest.json` + `README.md`）と `scripts/lib/reference-images.js`。画風の見本画像を kind ごとに `codex exec -i` で添付する。線の太さ・塗りの密度・簡略度は数値へ落とすと窮屈になるため、文章の canon ではなく絵で渡す。宣言だけあって実体が無い見本は毎回 WARN として出力と `meta.json` の `referenceImages` に記録し、`--require-reference-images` で FAIL へ昇格できる。置き場は `XLP_REFERENCE_IMAGE_DIR` で差し替えられる
- 図解の見本 `diagram-sample-01.png`（対比2列＋具体例3列）と `diagram-sample-02.png`（BEFORE / HOW / AFTER の縦3列）を実体として同梱。利用者自身の過去の生成物のうち canon に合致するものを構造型が重ならないように2枚選び、出典を `manifest.json` の `source` に記録した。サムネイルの見本 `thumbnail-sample-x.png` / `thumbnail-sample-note.png` も同じ投稿から採り、X と note で同じ配色・同じ図形語彙のまま版面だけが変わる例（TS-12）として対にした。`diagram-icon-sheet.png` のみ未配置で、既定では WARN として毎回報告される

### 変更

- `run-x-longpost-create` に Step 8（Phase 4 への引き継ぎ）を追加した。画像生成を明示した別セッションでは pre-choice に図解1枚だけを生成・提示し、light / standard / detailed 選択後だけサムネイル2枚と最終 embed へ進む
- 同 SKILL.md の絵文字の判定境界の表を `ref-x-longpost-canon` への参照へ置き換えた（同じ表が 2 箇所にあったため。Step 8 の追記余地はこの重複削除から作った）
- 同 SKILL.md のリソース一覧にあった本数（agents 11 本 / scripts 10 本 / references 14 本）を実態へ修正した

### 修正

- **指定フォルダに回収した画像を現物表示するホスト境界と、実投稿の添付規則が未定義だった**。`generate-images-codex.js` と `validate-visual-assets.js` が回収済み PNG の絶対パスを返し、Claude Code は `Read`、Codex は `view_image` で同じ実体を開いた後にだけ `artifact_presented` とする契約を追加した。また、実運用のX投稿405画像参照と直近投稿を確認し、3つの固定欄、一意 basename の `![[...]]`、`02_Configs/Extra` の添付実体という構造に合わせた。`embed-visual-paths.js --attachment-dir` は投稿 basename + kind の一意名で配置するため、投稿間で `diagram.png` が上書きされない。
- **透過背景を機械検査していなかった**（live-trial で実際に発生）。`validate-visual-assets.js` は PNG 署名・寸法・比率しか見ておらず、生成系が「純白背景」を「背景を描かない」と解釈してアルファ付きで返した note サムネイルが緑で通っていた。この画像は白いビューアでは正常に見えるので目視もすり抜け、貼り先がダークテーマになって初めて黒地に黒文字で全文が消える。IHDR の color type（4 / 6）を読んで `has-alpha` で FAIL にし、`diagram-style-canon.md` の VS-02 に不透明の要件を、§5 に退化パターンとして追加し、図解プロンプトの NEGATIVE に不透明の明示を入れた。失敗理由は `reasons` 配列で複数返すようにした（透過と比率が同時に立つとき、片方だけ直して再生成しても緑にならないため）
- **`nestedType` が `T1` `T4` `null` のときの LAYOUT 追記規則が欠けていた**（live-trial で発覚）。`T2` `T3` の規則しか書かれておらず、残りの型では追記内容が実行者の判断に委ねられ、同じ構造データから毎回違う版面が出る状態だった。`x-longpost-design-diagram-prompt.md` に「何も追記しない」と理由つきで明示した
- `x-longpost-design-thumbnail-prompt.md` の note サムネイルの LAYOUT が生成寸法ではなく納品寸法を canvas に指定していたため、比率指定へ揃えた。kind・生成/納品寸法・比率の実体は `visual-spec.json` に閉じ、prompt と script は参照する
- `validate-headings.js --file` に F4（Aの Markdown 見出しとBの先頭タイトルを除き、空白・改行正規化後の本文が同値）と F5（Bの非空本文行が1文1行）を追加した。既存テンプレートを scratch の正規 basename へ展開し、違反候補を正規配置へ昇格させない統合テストを追加した
- `generate-images-codex.js` は `XLP_CODEX_BIN`（既定 `codex`）を課金ループ前に preflight し、shell 文字列ではなく executable + argv で起動する。stdin は ignore、stdout/stderr はログ fd へ接続し、実行不能時は dry-run を含め retry なし exit 2 とした
- 図解 prompt は pre-choice diagram-only、サムネイル prompt は post-choice thumbnails-only に統一し、旧3件一括処理の記述を除去した
- **サムネイルが図解の画風規範を継承していたため、利用者のサムネイル要件を表現できなかった**。旧 TP-C02 は「STYLE ブロックは図解と完全に同一の文字列を使う」と定め、`thumbnail-specs.md` は「VS-02 から VS-10 をそのまま適用する」としていたが、これは利用者の指定（人物を使わない・背景は優しい白っぽい色・情報商材的でないインパクト）と、VS-02（純白背景）・VS-03（人物は黒塗りシルエット）で正面から矛盾する。どちらかを曲げるのではなく、目的の違う2つの正本へ分けた。図解は「理解させる絵」、サムネイルは「足を止める絵」であり、目的が違えば最適な画風も違う。配色はいったんオフホワイト #F7F5F1 / 墨黒 #1A1A1A / 深い藍 #2F4858 に確定したが、後述のとおり実測値へ寄せ直した（いずれも 2026-08-31）。旧 TH-04「図解と同じアイコン絵柄を使う」は人物禁止と両立しないため廃止し、3枚の統一感は線の太さ・簡略度の粒度で作る方針へ変えた
- **「情報商材屋っぽくない」「インパクトがある」が規範に表現されていなかった**。否定形と抽象語のままでは拡散モデルに伝わらないため、前者は禁止する具体物6分類（文字の装飾・配色・記号・数字の煽り・版面・語り口）へ、後者は「装飾を足す」ではなく「余白・要素削減・主文の極大化・色を1箇所」の4手段へ翻訳した。両者は `lint-thumbnail-prompt.js` の TL-05 が NEGATIVE ブロックの充足として機械検証する
- **背景色を機械検査していなかった**。規範に純白（図解）とオフホワイト（サムネイル）の2つの指定が並存する以上、生成系はどちらへも転ぶ。サムネイルが純白で返っても単体では正常に見えるので目視では捕まらないが、貼り先の白い UI と地続きになって画像の輪郭が消える。`validate-visual-assets.js` が `background-too-white` / `background-not-white` / `background-too-dark` で FAIL にする
- 課金前のゲートを2層にした。従来は構造データ（`build-visual-prompts.js`）だけが生成前の関門で、プロンプト文が規範を満たしているかは生成後の目視に委ねられていた。画像を見てから直すループは1周ごとに課金と十数分がかかるが、プロンプト文の検査は0秒0円で同じ制約を止められる
- **`generate-images-codex.js` の起動指示文が kind によらず「純白背景・白黒」を強制しており、サムネイルの規範を上書きしていた**。`x-longpost-design-thumbnail-prompt.md` と `lint-thumbnail-prompt.js` の TL-03 が図解 palette の混入をプロンプト文から排除しても、その後段の起動指示文が同じ指定を書き戻していたため、オフホワイト背景と藍アクセントは一度も生成へ届いていなかった。指示文を `visual-spec.json` の palette から kind ごとに組み立てる形へ直し、サムネイル側には人物禁止も載せた。回帰テストは指示文の分岐を潰す変異注入で検出力を実測している
- 画風の見本画像が正本として保存されておらず、線の太さや簡略度が canon の文章からしか伝わらなかった。この2つは数値へ落とすと窮屈になり、絵で渡すほうが正確である。`codex exec -i` で見本を添付する経路を作り、見本は複製の対象ではないこと（構図・文言・個々のアイコンを写さない）を指示文で明示した
- **サムネイルの配色を、規範の机上値から利用者が実際に良いと判断した生成物の実測値へ寄せ直した**。旧規範はオフホワイト #F7F5F1 / 深い藍 #2F4858 の1アクセントだったが、実物を測ると背景 #F8F3E6、アクセントは**役割の違う2色**（セージ #C1C2A0 が構造の線・台・輪、テラコッタ #D87C45 が補助句の帯1枚で文字は白）だった。規範を実物へ合わせないと、見本画像と canon が食い違ったまま両方が生成へ渡り、生成が割れる。TS-05 を「1色だけ」から「色数ではなく役割を固定する」へ書き換えた。彩度の低い色が構造を担い、高彩度を1枚に閉じ込めるので、2色でも視線の着地点は1つに保たれる
- 生成の起動指示文で「アクセントは1色だけ」と言うと、どちらの色を捨てるかを生成系が勝手に決めてしまう。`describeAppearance` はセージとテラコッタを**用途つきで**別々に指示するようにした
- `lint-thumbnail-prompt.js` の TL-02 が検査するロールを `palette` から導くようにした（`paletteRoles`）。旧実装は背景・文字・アクセントをコード側に並べていたため、規範に色が増えても検査だけが取り残され、「規範にはあるがプロンプトには書かれていない色」が課金前の関門を素通りしていた。palette の全 hex について、その1色だけを STYLE から落とすと必ず TL-02 が挙がることをテストで固定した

## 1.0.1 — 2026-08-31

elegant-review による構造是正。機能挙動は変えていない。

### 変更

- `agents/` を `prompts/` へリネームした。11 本は frontmatter を持たず Task で起動される sub-agent ではなく、各 skill が Read で読み込む phase 別のプロンプト文書である。`lint-plugin-composition.py` が `agents/*.md` を無条件に agent public surface とみなすため、`kind: prompt` の宣言と両立させるにはディレクトリ名も実態に合わせる必要があった（`ubm-goal-setting` の `prompts/*.md` と同じ形）
- `scripts/` 10 本と `assets/` 1 本を skill 配下から plugin ルート直下へ移した。`lint-skill-tree` 第 10 条が `skills/*/scripts/` を `.py` / `.sh` に限るため（先行例: `slide-report-generator`）。副産物として、他 skill が `run-x-longpost-create` の内部を直接参照するクロススキル参照が解消された
- 共有 references 6 本を plugin ルート `references/` へ移した
- `plugin-composition.yaml` の `dependencies` を正本スキーマ（Capability 間 DAG）へ書き直し、32 本のエッジと `kind: script` 10 本を宣言した
- `SKILL.md`（run-x-longpost-create）本文を 446 行から 298 行へ縮めた。削ったのは正本と重複していた 3 セクションのみで、ワークフロー図 2 本は `references/workflow-diagrams.md` へ移設した（削除ではない）

### 追加

- `skills/run-x-longpost-create/references/resource-map.yaml`（Progressive Disclosure の機械可読索引）
- `tests/scripts-plugins/test_x_longpost_creator__log_usage_parity.py`（CJS/ESM 二重実装の等価性を 6 CLI ケースで機械保証）
- `ref-x-longpost-canon` へ絵文字の判定器に関する注記。`\p{Extended_Pictographic}` は処理系で範囲が異なり、星印のように実行時定義が分かれる文字がある。検査は必ず `check-no-emoji.js` を通す

## 1.0.0 — 2026-08-31

移植元スキル v3.14.0 の全内容を harness plugin へ移植した初版。

### 追加

- skill 4 本
  - `run-x-longpost-create` — 長文投稿の生成統括（Phase 0〜3.5）
  - `run-x-multipost-create` — 文字起こしから短文投稿 8 本
  - `run-x-shortpost-optimize` — 任意の文章 1 本を短文投稿へ最適化（4 フェーズ）
  - `ref-x-longpost-canon` — 正本の所在一覧と、移植時に解消した重複・矛盾の記録
- `prompts/` 11 本（`x-longpost-` prefix）。Task で起動する sub-agent ではなく、各 skill が Read で読み込む phase 別のプロンプト文書
- references 13 本 + `output-config.json`（skill 横断で共有する 6 本は plugin ルートの `references/`、`run-x-longpost-create` 固有の 7 本と `output-config.json` は `skills/run-x-longpost-create/references/`）
- scripts 10 本（`.js` 9 本 + `log_usage.mjs` 1 本）/ assets 1 本（実体は `skills/run-x-longpost-create/` 配下に一元化）

### 変更（移植時の決着）

移植元では同じ規定が複数箇所に実体で重複し、値が食い違っていた。以下 8 件を確定させた。詳細と根拠は `ref-x-longpost-canon` の「移植時に解消した重複・矛盾」を参照。

1. **長文の文字数レンジを 1800〜2200 に統一** — 移植元は「2000文字以上」「1800〜2500」「1800〜2200」の 3 通りが併存していた
2. **禁止表現リストの正本を `references/title-guidelines.md` §3.3 に一本化** — タイトル用（§3.3.1）と本文用（§3.3.2）へ分割し、4 箇所にあった実体を参照へ置換
3. **制約 ID を agent 別プレフィックスで一意化** — `CONST_007` が 4 つの agent で別の意味に使われていたため `TR-` / `MP-` / `SP-` / `IC-` を付与
4. **短文投稿エージェントを 1 本へ統合** — `create-short-post` と `short-post-optimizer` が同一責務で並存していたため後者へ吸収し、2 つの呼び出しモード（独立実行 / 長文フロー内）を §4.5 に規定
5. **見出し2の個数を 3〜8 個に確定** — `validate-headings.js` の check ID H5 の実装値を正本とし、常に `--strict-h2-count` を付けて FAIL 扱いにする
6. **`emoji-selection-guide.md` を `heading-title-guide.md` へ改名** — v3.3.0 の絵文字全面禁止で中身は見出しタイトル作成ガイドへ改訂済みだったが、ファイル名だけ旧名で残っていた
7. **出力先の実パスを plugin から全廃し env のみで解決** — 解決順は `XLP_OUTPUT_DIR` → `XLP_VAULT_ROOT` の 2 段のみで、既定値へのフォールバックは持たない。どちらも未設定なら `generate-filename.js` が終了コード 1 で停止する（fail-closed）。00ネタファイルは `XLP_NETA_FILE` で指定する
8. **重複・冗長ファイルを整理** — `output-template-legacy.md` / `references/changelog.md` / `LOGS.md` は移植せず、`log_usage.mjs` のみ ESM 環境向けとして同梱

### 既知の制約

- `distributable: false`。特定の書き手のスタイルゲノムと個人 vault の運用前提（00ネタファイル・Obsidian テンプレート）に依存するため、公開 marketplace の配布対象にしない
- 実行前に `XLP_OUTPUT_DIR` または `XLP_VAULT_ROOT` の設定が要る。未設定では出力に到達できない（fail-closed。既定値へのフォールバックは意図的に持たない）
- scripts は Node.js v18 以上に依存する（移植時に Python 化せず、そのまま移植する判断）
