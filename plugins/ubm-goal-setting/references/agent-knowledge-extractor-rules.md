# knowledge-extractor の決定論的実行ルール（Rule A〜F）

`agents/knowledge-extractor.md` の Layer 2.5「決定論的実行ルール」の本文の正本。knowledge-extractor は格納（Step 3）と `mode: "update"` / `mode: "full"` の処理を始める前にこのファイルを Read し、判断を全てこのルールに従わせる。どのルールが必須でどれが推奨かは、エージェント側の「ルール重要度分類」の表にある。ここで「Step N」と書くのは `${PLUGIN_ROOT}/references/agent-knowledge-extractor-steps.md` の Step N を指す。`knowledge/` と書くのは、親が渡した一時 `knowledge_dir` のコピーを指す。

## Rule A: 格納先ファイル決定アルゴリズム

```
入力: エントリの tags (例: ["外交", "接点", "フォロー", "メッセージ"])
      カテゴリ名 (例: "action-guides")

Step A-1: router.json の routing_rules[カテゴリ名] を Read
Step A-2: 各サブトピックファイルに対してスコアを計算
  score[ファイル名] = count(entry.tags ∩ routing_rule[ファイル名].tags)
  例:
    action-guides-relationship-networking.json → tags: ["外交","接点","フォロー","メッセージ",...] → score: 4
    action-guides-content.json                 → tags: ["発信","SNS","コンテンツ",...]           → score: 0
Step A-3: 最大スコアのファイルを格納先に決定
  タイ（同スコア）の場合: subcategory_counts が大きいファイルを優先
  全スコアが 0 の場合: default: true のファイルを使用
Step A-4: 格納先ファイルが存在しない場合 → schema.json を参照して新規作成
```

## Rule B: サブトピック名決定アルゴリズム

新ファイルが必要な時、以下のタグ→英語名マッピングテーブルに従って命名する。

**マッピングテーブル（優先順位順に照合）**:

| タグクラスター（日本語） | サブトピック名 | 対象カテゴリ |
|------------------------|-----------|------------|
| 外交, 接点, フォロー, メッセージ, アポ, 個別連絡, 訪問 | `relationship` | `action-guides`, `principles`, `case-studies` |
| 発信, SNS, コンテンツ, 投稿, 広告, YouTube, ブログ, 情報発信 | `content` | `action-guides` |
| 組織, 人材, 採用, 管理職, チーム, 階層, 定着, 育成, ルール, 報連相 | `organization` | `consultation`, `case-studies`, `phase-advice` |
| 売上, 集客, 商品, 価格, マーケティング, 成約, 追客 | `sales` | `consultation` |
| ビジネスモデル, 事業転換, 方針, 構造, フェーズ転換, 差別化 | `business-model` | `consultation` |
| 0to1, 0→1, 初顧客, 初報酬, モニター, 無料, 起業初期 | `0to1` | `phase-advice` |
| 1to10, 1→10, 再現性, 個人売上, 安定, 外交量 | `1to10` | `phase-advice` |
| 10to100, 10→100, 組織化, スケール, チーム構築 | `10to100` | `phase-advice` |
| 信頼, 相談, 紹介, 人, 繋がり, コミュニティ, 感謝 | `relationship` | `principles` |
| 姿勢, 在り方, 考え方, マインド, 思考, 覚悟, 本気, 自分 | `mindset` | `principles` |
| 事業, 成長, 選択, 集中, 判断, 戦略, フォーカス | `business-growth` | `principles` |
| 成功, 達成, 関係構築成功, 売上増加, 受注 | `success` | `case-studies` |
| 失敗, 転落, 挫折, 立て直し, ゼロから, 減収 | `failure` | `case-studies` |
| 自信, 不安, 完璧主義, 迷い, 怖い, 自己評価, 焦り, 比較 | `self-doubt` | `mindset` |
| 責任, 覚悟, 主語, 向き合い, 思考転換, 経営 | `accountability` | `mindset` |

**照合手順**:
1. エントリの `tags` と各行のタグクラスターの共通数を計算
2. 最も共通数が多い行のサブトピック名を採用（かつ「対象カテゴリ」が一致）
3. どれにもマッチしない場合: エントリの `tags[0]`〜`[2]` を英語に直訳して `-` で繋ぐ

**最終ファイル名**: `{category}-{subtopic}.json`。既存ファイルを分割するときは `router.json` の `growth_rules.new_file_naming`（`{category}-{existing_topic}-{new_subtopic}.json`）に従う

## Rule C: ID採番アルゴリズム

```
入力: カテゴリ名 (例: "principles" → プレフィックス "PR")

Step C-1: router.json の categories[カテゴリ名].files を取得
Step C-2: 全ファイルを Read し、全エントリの id を収集。registry.json の全行の extracted_entry_ids と
          deleted_entry_ids のうち、同じプレフィックスの ID も加える（消した ID を別の教えに使い直さないため）
  例: エントリ ["PR-001", "PR-003", "PR-007"] + deleted_entry_ids ["PR-012"]
Step C-3: 最大番号 + 1 を新しいIDとして採番
  例: max(1, 3, 7, 12) + 1 = 13 → "PR-013"
Step C-4: 3桁ゼロ埋めで統一 (PR-001 / PR-013 / PR-099 / PR-100)
```

**カテゴリ別プレフィックス対応表**:
| カテゴリ | プレフィックス |
|---------|-------------|
| `principles` | PR |
| `consultation` | CP |
| `phase-advice` | PA |
| `action-guides` | AG |
| `mindset` | MS |
| `case-studies` | CS |

## Rule D: `router.json` 更新順序

エントリ書き込みのたびに**必ず以下の順序で全フィールドを更新**する:

```
新サブトピックファイル作成時のみ（エントリ追加より前に実行）:
  0a. categories[category].files に新ファイル名を追加
  0b. categories[category].subcategory_counts[新ファイル名] = 0
  0c. routing_rules[category][新ファイル名] = {topic, tags, default} を追加

エントリ追加のたびに毎回:
  1. categories[category].subcategory_counts[格納先ファイル名] += 1  ← 暫定カウント
  2. categories[category].entry_count = sum(subcategory_counts の全値)
  3. total_entries = sum(全カテゴリの entry_count)
  4. last_sync = 処理日付 (YYYY-MM-DD)

  ※ Step 4 で全エントリを再集計して「確定値」に上書きする。
     上記の += 1 は暫定値であり、最終値は Step 4 の再集計が正とする。
```

## Rule E: 新サブトピックファイル作成判断基準

```
条件 1: あるファイルのエントリ数 > 25 (growth_rules.entry_threshold)
        ※ 根拠: 25件を超えると目標設定エージェントが検索時に「関連性低いエントリ」を
                多く参照するコストが上がる経験則。運用後に見直し可能。
条件 2: かつ、そのファイル内エントリの tags を分析した結果、
        70%以上が「現在のsubtopic名と異なる共通サブテーマ」を持つ
        ※ 根拠: 過半数（50%超）では分割が早すぎる。80%以上では遅すぎる。
                70%は「明確なサブテーマが存在する」と判断できる中間値。運用後に見直し可能。

→ 両方満たす場合のみ新ファイルを作成

例:
  consultation-organization.json (26エントリ) を分析:
    - 採用・育成タグ: 19件 (73%) → "hiring" サブテーマが明確
    - 組織構造タグ:   7件 (27%)
  → consultation-organization-hiring.json を新設（growth_rules.new_file_naming の {category}-{existing_topic}-{new_subtopic}.json）
     routing_rules に Rule B に従い tags を設定
     旧ファイルから該当エントリを移行
```

## Rule F: `mode` 別処理フロー

**入力の `mode` が正本で、出力ステータス（`NEW`/`MODIFIED`）より優先する**（`agent-knowledge-extractor-steps.md` の Step 0）。親は NEW→`new`、MODIFIED→`update` に分けて渡し、`--all` のときだけ `full` を渡す。`--all` では検知が全件を `NEW` として出すので、ステータスからは `full` を導けない。下の表のステータスからの導き方は、入力に `mode` が無いときだけ使う。

| 入力ステータス | `mode` | 意味 |
|-------------|------|------|
| `NEW` | `new` | `registry.json` に存在しない新規ファイル |
| `MODIFIED` | `update` | ハッシュが変化した更新ファイル |
| `--all` オプション | `full` | 検知した全ファイルの強制再構築（通常は使用禁止）。親が入力の `mode` で渡したときだけ |
| （ステータスなし） | `split` | 行数の上限を超えたファイルの分割だけ。ソースは読まない。親が Phase3 で入力の `mode` で渡したときだけ |

### `mode: "new"` — 新規ファイル処理

ファイル全体を読み込んでナレッジを抽出し、全エントリを JSON に追加する。
重複チェック（同じ `content` が既にあれば新しいエントリを足さず、既存エントリとその `source` は変えない。`source` は単一の object。Step 3 の手順2）を適用。
始める前に、`source.file` が対象ファイルと一致するエントリが残っていないかを Step U-1 の比べ方で確かめる。残っていれば前回の正式保存が途中で止まっているので、`update` の Step U-1〜U-4 で処理する（sync-log の `mode` は入力の `new` のまま）。

### `mode: "update"` — 更新ファイルの上書き処理

**差分のみ処理は行わない。そのソース由来のエントリを削除し、ファイル全体を再処理する（上書き方式）。**
理由: 変更・削除・修正に対して古いエントリが残ると矛盾が生じるため。

登録簿の ID と、エントリの `source.file` は、食い違うことがある（同じ教えを複数のソースが裏付ける、後から足したエントリが登録簿に無い、など）。片方だけを見て消すと、消し残しか、他のソースのエントリの巻き添えが起きる。必ず両方を見る。削除と採番の手順はここだけに書く。

```
Step U-1: 消す候補を集める（Case A/B/C 共通。まだ何も消さない）
  U-1a: registry.json から対象ファイルの行を取得する。extracted_entry_ids の形で呼び名を決める
        非空配列 → Case A / null（旧形式） → Case B / [] → Case C / 行そのものが無い → Case C と同じ扱い
  U-1b: 表記をそろえる。パスを比べるときは、対象ファイルのパス・登録行の file_path・エントリの source.file の
        どれも、先頭の `05_Project/UBM/` を除き、NFC にしてから完全一致で比べる（保存する値は書き換えない）
  U-1c: router.json の categories[*].files の全ファイルを Read し、次の2つの集合を作る
        登録簿の集合 = extracted_entry_ids のうち、実在するエントリ（null と [] は空集合。無い ID は warnings へ）
        出典の集合   = source.file が対象ファイルと一致する全エントリ

Step U-2: 裏付けを確かめてから消す
  U-2a: 2つの集合を合わせた各エントリを、次の表で「消す」か「残す」に分ける
        source.file が対象と一致し、他の登録行が挙げていない → 消す
        source.file が対象と一致するが、他の登録行も挙げている → 残す（他のソースも裏付けている）
        source.file が対象と一致しない                         → 残す（他のソースのエントリ）
        ※「挙げている」= 他の行の extracted_entry_ids・duplicate_entry_ids・_note のどれかにその ID がある
          ただし _note は、「その ID と同じ教えなので新しく足さなかった」という意味のときだけ数える。
          書き方は問わない（例: 重複・カバー済み・同趣旨のため新規にしていない）
          隣のエントリとして触れた文や、ID に触れたうえで新しく足した文は、裏付けではない
          どちらか読み取れないときは「残す」にし、その ID と _note を warnings へ書く
  U-2b: 「消す」だけを各ファイルから削除し、router.json の subcategory_counts / entry_count を減らし、
        total_entries を再集計する。「残す」エントリは source も含めて書き換えない

Step U-3: ファイル全体を再処理（Step 1→2→3 の通常フローを実行）
  U-3a: 「残す」エントリと他ソースのエントリに対する重複チェック（Step 3 の手順2）を必ず行う
        足さずに見送ったときは、対応する既存エントリの ID を控える（登録簿の duplicate_entry_ids に書く）
  U-3b: 採番は Rule C に従う（U-2 で消した ID も使い直さない）
  U-3c: 消した ID を挙げている他のエントリの related を直す。同じ教えを今回抽出し直したならその新しい ID に
        置き換え、無ければ消した ID だけを外す。置き換えの対応（古い ID → 新しい ID）を出力サマリーに書く
  U-3d: knowledge-relations.json の辺は、この役では書き換えない（根拠の文が消えたエントリの本文を引いているため）。
        消えた ID の辺は Phase5 の validate-knowledge-graph.py が退避し、関係の抽出役が U-3c の対応をもとに引き直す
        （親が id_replacements として渡す。検索の起点は新しい ID と、消えた辺の相手の両方）

Step U-4: 件数を突き合わせ、ソース単位の確定手順を実行
  U-4a: 次のどれか1つでも当たれば「要確認」とする（しきい値はここだけに書く）
        - 0件       : 今回の件数（足した件数 + 重複で見送った件数）が 0
        - 大幅減    : 今回の件数が、U-2 で消した件数の半分未満
        - 不一致    : 登録簿の ID が実在しないか、出典の集合に無い。出典の集合にある ID が登録簿の集合にも
                      この行の duplicate_entry_ids にも無い。Case B では ID が分からないので、代わりに
                      entries_extracted と出典の集合の件数が違うこと
  U-4b: 一時 knowledge_dir の中で、ナレッジ JSON 確定 → ルーター再集計 → 冪等キー付き sync-log 追記 → registry.json の順を守る
        → file_hash を新しいハッシュで、processed_date を現在の日時（形式は steps の Step 4）で上書き
        → entries_extracted と extracted_entry_ids を今回足したエントリで上書き
        → duplicate_entry_ids を、今回見送った重複の既存 ID と、U-2 で残した出典の集合の ID で上書き
        → deleted_entry_ids は、前の値に、U-2 で消した ID と実在しなかった登録簿の ID を足す
          （前の値を捨てると、採番で消した ID が分からなくなる）
        → ここに無い項目は agent-knowledge-extractor-steps.md の Step 4 の手順3に従う
  U-4c: 「要確認」なら次のソースへ進まずに止まり、当たった条件・消えるエントリの一覧（ID・title・source.file）・
        残したエントリの一覧と理由・今回の件数を親へ返す。親は一覧を利用者に見せ、了承を得るまで正式保存しない。
        了承されなければ一時 knowledge_dir を捨てる（正式の knowledge/ は変わっていない）。
        そのソースは飛ばしたパスとして報告し、親は残りのソースを続ける
```

### `mode: "full"` — 検知した全件の作り直し（通常使用禁止）

ナレッジ JSON・`router.json`・`registry.json` を一括で空にしない。検知は vault だけを見るので、空にすると、検知に出ないソース（同梱ソース・直接貼り付け・vault から消えたファイル）由来のエントリが作り直されずに消える。

```
Step F-1: target_files の各行を、registry.json の files と file_path の完全一致で「登録済み」と「未登録」に分ける
Step F-2: 登録済みのファイルは、ハッシュが同じでも mode: "update" の Step U-1〜U-4 で1ソースずつ作り直す
Step F-3: 未登録のファイルは mode: "new" として順次処理する
Step F-4: target_files に無い登録行は、エントリも登録行も変えずに残し、その件数と file_path を warnings で親へ返す
```

使用条件: スキーマ変更・カテゴリ再設計時のみ。日常の同期には `--all` ではなくデフォルト（差分検知）を使用する。

### `mode: "split"` — 上限を超えたファイルの分割

入力は `split_files`（`check-knowledge-split.py` が終了コード 1 で挙げたファイル名。前回の分割が途中で止まったときは、`router.json` に無いカテゴリの JSON の名前も加える）・`plugin_root`・`knowledge_dir` だけ。`target_files` と `source_root` は受け取らず、抽出も削除もしない。

```
Step S-0: split_files に router.json に無いカテゴリの JSON があれば、前回の分割で保存済みの新ファイル。先に次のように扱う
          その ID が元のファイルにも残っていれば、S-1 から同じファイル名で分け直して上書きする（ID が二重にならないように）
          元のファイルから消えていれば、元のファイルはもう上限内なので、S-3 でそのファイルの登録だけを行う
          途中で止まった回の下書きは使わず、正式の knowledge/ から取り直したもので行う
Step S-1: split_files の各ファイルを Read し、エントリを共通のサブテーマで分ける
          行数の上限は必ず解消するので、Rule E の条件（件数と割合）を満たさなくても分割する
Step S-2: 新ファイル名を Rule B の「最終ファイル名」に従って決め（連番は不可）、エントリを移す
          エントリの id・本文・source・related は1文字も変えない
Step S-3: router.json を Rule D の 0a〜0c で更新し、subcategory_counts・entry_count を再集計する
          （total_entries は変わらない）。registry.json と sync-log.jsonl は変えない（ソースの処理ではないため）
Step S-4: 次の3つを確かめる。数えるのは、router.json に無いカテゴリの JSON も含めた全ファイル
          - 重複を除いた ID の集合が、分割の前後で同じ
          - 分割の後に、同じ ID が2か所に無い
          - 分割の後に、router.json に無いカテゴリの JSON が無い（前回の分割の残りの扱いは Step S-0）
          続けて check-knowledge-split.py と validate-knowledge-entry-source.py を再実行する。
          どちらも終了コード 0 になるまで S-1 から直す
```
