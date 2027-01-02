# system-briefing-book

業務システムの打ち合わせで使う資料一式を、毎回同じ工程・同じ型・同じ品質で作るプラグインです。「同じに作れたか」の測り方は [references/workflow.md](references/workflow.md) の「再現の測り方」にあります。

| できあがるもの | 中身 |
| --- | --- |
| ヒアリング.md | 目的と範囲、画面の共通ルール、しくみと基盤、運用について聞いたことと、既定案で進めたこと |
| 要件定義.md | 何をするか。目的、困りごと、最初の版でやること、決めること |
| 仕様書.md | どう動くか。画面ごとの項目と動き、データの形、処理のルール、しくみと基盤、権限と運用 |
| 画面ボード (PNG) | 全体図、画面の一覧と流れ、画面ごとに 1 枚。必要なときだけ、データの対応、しくみ、将来の広げ方。決めることは、話の出てくるボードの右に置く |
| `<タイトル>_打ち合わせ資料.html` | 上の全部を目次つきで 1 ファイルにしたもの。先方に渡すのはこれ 1 つです ([skills/run-briefing-book/SKILL.md](skills/run-briefing-book/SKILL.md) の「Purpose & Output Contract」) |

最初の版は「こういうことがやれます」が伝わる最小限に絞ります。広げたい案は仕様書の「次に広げる候補」に回し、打ち合わせで深掘りします。

見た目は、AI開発エージェントキットの jp-web-design (標準カラーとその規範) を既定にしています。色の正本はキットから写した 1 ファイルなので、どの案件でも同じ見た目になります。案件の色に合わせるときは、基本色だけを上書きします ([assets/css/standard-attribution.md](assets/css/standard-attribution.md))。色・共通部品・ボード・まとめHTMLの正本と再生成の約束は [design-contract.md](references/design-contract.md) にあります。

聞くのは、使う人、仕事の流れ、見られると困る情報、止まったときの困りごとなど、経験から答えられることです。AIが回答を画面・データ・権限・運用の案へ変換します。技術製品や細かな設計値を回答者に選んでもらう必要はありません。未確認は元の回答と「誰に何を確認するか」につないで残し、「全部おすすめ」でも設計確定とは扱いません。

質問の正本は [hearing-catalog.json](assets/data/hearing-catalog.json)、回答から仕様への変換と網羅領域は [document-structure.md](references/document-structure.md) にまとめています。検査に通ることと、必要な内容が揃ったことは分けて確認します。

このプラグインは打ち合わせ資料と実装への入力を整えます。system-spec-harness は技術要件の詳細な収集・選定・確定、app-excellence や /build-app は実装とアプリの品質確認を担います。それらの手順や技術定義をここへ複製せず、必要なら元H・未決Q・仕様書を引き渡します。利用にそれらの導入は必須ではありません。

## やらないこと

- アプリの実装はしません。できた 要件定義.md と 仕様書.md を、/build-app などの実装のスキルに渡します。
- スライドの形の資料は作りません。ボードの PNG と、まとめ HTML で見せます。
- 見積もりと工数は出しません。
- Web への公開はしません。まとめ HTML を先方に渡すのはよいですが、公開リンクを作るサービスや、関係のない外部のサービスへは上げません。

## 使い方

Claude Code:

```
/briefing-build <素材フォルダ> [要望をひとこと]
/briefing-revise <素材フォルダ>/打ち合わせ資料 <打ち合わせメモ>
```

Codex: `$run-briefing` に「new <素材フォルダ>」か「revise <資料フォルダ> <メモ>」を添えて呼びます。

工程はおおまかに次のとおりです。順番と止まる所は [skills/run-briefing/SKILL.md](skills/run-briefing/SKILL.md) の「工程 (new)」を読んでください。確認点 (★) では、検査を通った現物を見せて止まります。その工程で「決めること」が増えたら、今答えられるものだけを聞いて文書に反映します。

- データの方針 (素材のまま / 伏せる) を 1 回だけ聞き、素材の一覧と雛形を用意
- ヒアリング (既定案つき。使う人や困りごとの答えがあいまいなら、例を出して聞き足す)
- 要件定義書 ★
- 仕様書 ★
- ページ構成 ★
- ボード作成と PNG 化とはみ出し検査 (検査が通れば自動で次へ)
- まとめ HTML (自動)

確認点では「診断する (おすすめ)」か「このまま進める」かを選べます。診断する場合は、資料を作った AI とは別の AI が確かめ、直す点を返します。ふだんは標準の深さで 4 観点 (正確さ・言葉・見た目・シンプルさ) を見ます。「軽く」「詳しく」と書き添えると深さを変えられます。

## 導入

Claude Code では次の 2 行で入ります。Codex・Antigravity・Grok への入れ方は [harness-dev の README「Part 1: 導入」](https://github.com/daishiman/harness-dev/blob/main/README.md#part-1-導入) にあります。

```
/plugin marketplace add daishiman/harness-dev
/plugin install system-briefing-book@skills
```

Mac と Windows の手順は [setup.md](setup.md) にあります。必要なのは Node 22 以上と、Google Chrome か Microsoft Edge だけです。追加の部品 (npm や pip) は入れません。

## お手本

[examples/sample-haisha/](examples/sample-haisha/) に、手書きの配車表をスマホで読み取る架空の案件のお手本があります。データの方針は「伏せる」で、名前と数字はすべて架空です。読み方は [references/case-haisha.md](references/case-haisha.md) を見てください。

お手本は v0.2・4画面の型の例です。参考の v0.4・6画面を再現したものではありません。構造比較の `same` と、意味・参考版・範囲・見た目を保つ高再現の受入は分けて報告します。
