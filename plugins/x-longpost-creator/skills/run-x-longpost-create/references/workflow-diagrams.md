# ワークフロー図詳細

> 読み込み条件: ワークフローの全体像・フロー差分を確認する時
> 責務: 各フローを1枚で見渡すための図。並びの正本は [steps.md](steps.md)「ワークフロー」と「実行手順」（Step 0〜8）、fast-path の段の並びは [fast-path.md](fast-path.md) §1。図とこの2本が食い違ったら、2本に合わせてこの図を直す。SKILL.md 側は図を持たない

---

## 文字起こしがある場合（メモ自動生成 → 長文投稿・フル図）

```
[入力] キャッチコピー（任意）+ 文字起こしテキスト
         │
         ▼
Phase 0: 文字起こし構造化（自動・Step 0）
└─ LLM: x-longpost-structure-transcript   フィラー除去 + 書き言葉変換 + 構造化メモ生成
         │
         ▼
[自動生成] 構造化メモ（= 従来「# メモ」に手動で貼り付けていた内容）
         │
         ▼  ← ここから parse-input へ渡す（キャッチコピー + 構造化メモ）
┌──────────────────────────────────┐
│ Script: calculate-next-date       │ ← Step 1 日付計算（決定論的）
│ Script: extract-recent-style      │ ← Step 1.5 直近3日分の書き方（毎回必須）
│ Script: reach-learnings brief     │ ← Step 1.6 届け方の学び（毎回必須）
└──────────────────────────────────┘
         │  【書き手へ渡す材料】と brief の3節（自分の表現・当てる・前回までと変える所）を書き手へ渡す
         ▼
Phase 1: 入力解析（Step 2-3）
├─ LLM: x-longpost-parse-input            構成要素抽出 + 軸決定 + 読者の普遍的欲求
│       ※軸が2つ以上→ユーザーに確認
└─ LLM: x-longpost-resolve-contradictions 矛盾解決（軸を最優先基準）
         │
         ▼
Phase 1.5: タイトル作成（Step 4。以後この文字列が唯一のタイトル）
└─ LLM: x-longpost-create-title   ネタ性質判定→欲求翻訳→3案生成→validate-title.js（3案すべて）→推奨1案を確定
         │
         ▼
Phase 2: 文章生成（Step 5。長文Aだけ。問い1〜5 は同じ時に別の担当が作る。Phase 3.6）
├─ LLM: x-longpost-apply-style-genome  スタイルゲノム8レベル適用 + 4原則①②主担当 + AI臭①②③主担当
│                                      ※見出しは出力しない
└─ LLM: x-longpost-optimize-length     長文A + 見出し2作成 + 4原則③④主担当 + AI臭④⑤⑥主担当
                                       ※タイトルは作らない。Phase 1.5 の確定タイトルを一字一句そのまま見出し1に置く
                                       ※長文Bは Phase 3 で format-blocks が長文Aから作る
         │
         ▼
┌──────────────────────────────────┐
│ Script: count-chars               │ ← Step 6 文字数検証（--min 1800 --max 2500・空白除く。範囲外は終了コード1）
│ Script: validate-headings         │ ← Step 6 見出し1の50文字・見出し2の存在
└──────────────────────────────────┘
         │
         ▼
Phase 3: 出力整形（Step 7。os.tmpdir() の下の作業フォルダで行い、出力先には写さない）
├─ LLM: x-longpost-output-file      ハッシュタグ10個・手順の正本（§4.5.1 手順1〜4）
├─ Script: generate-filename        ファイル名生成（50文字超は終了コード1。切り詰めずリライトへ戻す）
├─ Script: expand-template          テンプレート展開
├─ Script: format-blocks            長文Bを長文Aから作る
├─ Script: validate-headings --file --strict-h2-count
└─ LLM: x-longpost-split-thread     スレッド分割（任意。作ったときだけ `# 投稿文（分割）` を足す）
         │
         ▼
Phase 3.5: アイデアコンパス（Step 7.5）
└─ LLM: x-longpost-generate-idea-compass  00ネタから N/S/W/E×3ノート（計12）選定
         │
         ▼
Phase 3.6: 賛否・問いかけ短文（Step 7.6。長文Aと同じ時に別の担当が書く。長文だけの回も作る）
└─ LLM: 問い1〜5（型・形・賛否の確かめの正本は references/debate-post-formats.md）
   └─ Script: check-debate --body（0 になるまで直す。1=不合格 / 2=回せなかった）
         │
         ▼
┌──────────────────────────────────┐
│ Script: format-blocks             │ ← Step 7.8 改行と塊の整え直し（--check で測ってから）
└──────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────┐
│ Script: xl-check                  │ ← Step 8 最終検証（verify-longpost・check-recent-style ほかを同時に。0 になるまで直す）
│ Script: reach-learnings variety   │ ← 前回までと重なる所（WARN を読み、直したら xl-check を回し直す）
└──────────────────────────────────┘
         │
         ▼
置く（Script: place.js。正本は prompts/x-longpost-output-file.md §4.5.1 手順5）
└─ 同じ日付の版が無いか → 学びの記録の点検 → 出力先へ写す → md5 → 写した先で verify
   → style-ledger snapshot → reach-learnings record → update-neta-file（00ネタ更新）
   → 14日より古い投稿を 旧/ へ → 時間の記録 → 使った記録
         │
         ▼
[出力] 投稿ファイル（<出力先>）+ Idea Compass + 問い1〜5（賛否・問いかけ）+ 00ネタ更新
```

- 問い1〜5（Phase 3.6・Step 7.6）は長文だけの回も作る。出力ファイルでは `# 投稿文（長文）` の後の `# 投稿文（賛否・問いかけ）` の節に入る
- 投稿9（Phase 3.4・Step 7.4）は長文 + 8投稿の回だけ（次節）。短文を作らない回は xl-check・place に `--long-only` を付ける
- Step 8 を通したら `style-ledger.js candidates` を回し、本人が認めた向きだけを `<出力先>/_style/style-rules-confirmed.json` に足す（steps.md Step 8）
- `x-longpost-short-post-optimizer` の長文フロー内モード（オプション）は、steps.md と fast-path の並びには入っていない。扱いは [resource-map.md](resource-map.md)「短文投稿生成（長文フロー内・オプション）」
- `x-longpost-split-thread`（スレッド分割）は任意で、本人が求めた回だけ Step 7 で、出力ファイルの `# 投稿文（長文）` の後に `# 投稿文（分割）` を足す（手順は [steps.md](steps.md) Step 7。置き場は [prompts/x-longpost-output-file.md](../../../prompts/x-longpost-output-file.md) の出力セクションの表）。prompts の表の扱いは [resource-map.md](resource-map.md)

**メモが既にある場合（従来通り）**: 上記フローの Phase 0 をスキップし、手動メモを parse-input へ渡す。以降は完全に同一（後の節にフル図がある）。

---

## 文字起こし → 長文投稿 + 8投稿（同時・分岐図）

```
[入力] 文字起こしテキスト + 「8投稿も作成して」指示（キャッチコピーは任意）
         │
         ▼
Phase 0: 文字起こし構造化（自動）
└─ LLM: x-longpost-structure-transcript → Step 1.5・Step 1.6（両フロー共通）
         │
         ├──────────────────────────────────────────────────┐
         ▼                                                    ▼
長文投稿フロー（上記フローへ）                        8投稿フロー
Phase 1〜3: parse-input → create-title          Phase 1: create-multi-posts
→ apply-style-genome → optimize-length          → 投稿1〜8出力（各200文字・空白除く）
→ output-file                                   ※長文投稿と同じ構造化メモ＋文字起こし原文を使用
         │                                                    │
         └──────────────────────┬───────────────────────────┘
                                  ▼
Phase 3.4: 投稿9｜要約型（必須・MP-C07・Step 7.4）
└─ LLM: x-longpost-create-multi-posts §5.3.5  長文パターンAを400〜499文字（空白除く）で要約
   └─ Script: count-chars --min 400 --max 499（範囲外は終了コード1）
                                  ▼
Phase 3.5: アイデアコンパス（Step 7.5）
└─ LLM: x-longpost-generate-idea-compass  00ネタから N/S/W/E×3ノート（計12）選定
                                  ▼
Phase 3.6: 賛否・問いかけ短文（Step 7.6。長文Aと同じ時に別の担当が書く。長文だけの回も作る）
└─ LLM: 問い1〜5（型・形・賛否の確かめの正本は references/debate-post-formats.md）
   └─ Script: check-debate --body（0 になるまで直す。1=不合格 / 2=回せなかった）
                                  ▼
Step 7.8 format-blocks → Step 8 xl-check・reach-learnings variety → 置く（place.js）
                                  ▼
          [出力] 長文投稿ファイル + Idea Compass + 投稿1〜8 + 投稿9（要約型）+ 問い1〜5（賛否・問いかけ）
```

8投稿フロー単独の仕様は `run-x-multipost-create`、短文1投稿の最適化は `run-x-shortpost-optimize` を参照する。図は steps.md「【NEW】文字起こし → 8投稿ワークフロー」と「短文投稿最適化ワークフロー」にある。

---

## fast-path の回（長文投稿 + 8投稿・長文だけ・段の図）

上の2つの図と判定は同じで、決まった手順を束ねるスクリプトで回す。段の中身・同時に回す所・止まったときの読み方は [fast-path.md](fast-path.md) §1 が正本で、ここは見渡すための図。

```
段1   Script: prep.js
      作成日 → transcript.txt・times.txt → extract-recent-style と reach-learnings brief を同時に
      → materials.txt・brief-vars.json → role-pack brief（memo・style・long-a・themes・debate）
         ▼
段2   構造化メモの担当（§5.6）・書き方の担当（§5.7）を同時に
      → Script: apply-review.js quotes（控えが文字起こしの原文どおりか）
         ▼
段3   長文Aの書き手（§5.1）・テーマ割りの担当（§5.8）・賛否・問いかけ短文の担当（§5.11。問い1〜5）を同時に
      → 投稿1〜4・投稿5〜8の書き手（§5.2）を同時に
         ▼
段4   投稿9（§5.9）・アイデアコンパスとハッシュタグ（§5.10）
         ▼
段5+6 Script: assemble.js
      check-debate → ファイル名 → テンプレート展開 → 投稿9とアイデアコンパスと問い1〜5を入れる → format-blocks
      → validate-headings → xl-check
         ▼
段7   見直し（§2）: apply-review.js target → 2役を同時に → merge → list
      → 主が採る番号を選ぶ → apply（2回目・新しい目も同じ形。タイトルは最後に主が手で直す）
         ▼
段8   Script: place.js（置く。上の図の「置く」と同じ順）
```

- §2・§3・§5・§6 は [fast-path-roles.md](fast-path-roles.md) にある
- 長文だけの回は、段3のテーマ割りと投稿1〜8・段4の投稿9を省き、prep・assemble・apply-review の apply と target・place に `--long-only` を付ける（段2の短文用の書き方と段3の問い1〜5 は省かない。fast-path.md §1）
- 8投稿だけの回は fast-path を使わない（steps.md Step 0 の「8投稿のみ」）

---

## メモが既にある場合（従来フロー・フル図）

「文字起こしがある場合」との違いは Phase 0（文字起こし構造化）がない点のみ。
Script: calculate-next-date 以降は完全に同一。

```
[入力] キャッチコピー + メモ（手動で用意した構造化済みのもの）
         │
         ▼
┌──────────────────────────────────┐
│ Script: calculate-next-date       │ ← Step 1 日付計算（決定論的）
│ Script: extract-recent-style      │ ← Step 1.5 直近3日分の書き方（毎回必須）
│ Script: reach-learnings brief     │ ← Step 1.6 届け方の学び（毎回必須）
└──────────────────────────────────┘
         │
         ▼
Phase 1: 入力解析（Step 2-3）
├─ LLM: x-longpost-parse-input            構成要素抽出 + 軸決定 + 読者の普遍的欲求
│       ※軸が2つ以上→ユーザーに確認
└─ LLM: x-longpost-resolve-contradictions 矛盾解決（軸を最優先基準）
         │
         ▼
Phase 1.5: タイトル作成（Step 4）
└─ LLM: x-longpost-create-title           ネタ性質判定→欲求翻訳→3パターン生成→validate-title.js→最適選定
                                          ※以後この文字列が唯一のタイトル（4箇所に同一文字列）
         │
         ▼
Phase 2: 文章生成（Step 5。長文Aだけ。問い1〜5 は同じ時に別の担当が作る。Phase 3.6）
├─ LLM: x-longpost-apply-style-genome     スタイルゲノム8レベル適用 + 4原則①②主担当 + AI臭①②③主担当
│                                         ※見出しは出力しない
└─ LLM: x-longpost-optimize-length        長文A + 見出し2作成 + 4原則③④主担当 + AI臭④⑤⑥主担当
                                          ※タイトルは作らない。確定タイトルをそのまま見出し1に置く
         │
         ▼
┌──────────────────────────────────┐
│ Script: count-chars               │ ← Step 6 文字数検証（--min 1800 --max 2500）
│ Script: validate-headings         │ ← Step 6 見出し構造
└──────────────────────────────────┘
         │
         ▼
Phase 3: 出力整形（Step 7。作業フォルダで）
├─ LLM: x-longpost-output-file      ハッシュタグ10個・手順の正本（§4.5.1）
├─ Script: generate-filename        ファイル名生成
├─ Script: expand-template          テンプレート展開
├─ Script: format-blocks            長文Bを長文Aから作る
├─ Script: validate-headings --file --strict-h2-count
└─ LLM: x-longpost-split-thread     スレッド分割（任意）
         │
         ▼
Phase 3.5: アイデアコンパス（Step 7.5）
└─ LLM: x-longpost-generate-idea-compass  00ネタから N/S/W/E×3ノート（計12）選定
         │
         ▼
Phase 3.6: 賛否・問いかけ短文（Step 7.6。長文Aと同じ時に別の担当が書く。長文だけの回も作る）
└─ LLM: 問い1〜5（型・形・賛否の確かめの正本は references/debate-post-formats.md）
   └─ Script: check-debate --body（0 になるまで直す。1=不合格 / 2=回せなかった）
         │
         ▼
┌──────────────────────────────────┐
│ Script: format-blocks             │ ← Step 7.8 整え直し
│ Script: xl-check                  │ ← Step 8 最終検証
│ Script: reach-learnings variety   │ ← Step 8 前回までと重なる所
└──────────────────────────────────┘
         │
         ▼
置く（Script: place.js）
└─ 出力先へ写す → verify → style-ledger snapshot → reach-learnings record → update-neta-file → 旧/ へ
         │
         ▼
[出力] 投稿ファイル + Idea Compass + 問い1〜5（賛否・問いかけ）+ 00ネタ更新
```

---

## フロー間の対応表

| フロー | Phase 0 | Step 1.5・1.6 | Phase 1 | Phase 1.5 | Phase 2 | Phase 3 | 3.4 投稿9 | 3.5 IC | 7.8・8・置く | 掲載場所 |
|--------|---------|---------------|---------|-----------|---------|---------|-----------|--------|--------------|----------|
| 文字起こし → 長文投稿 | structure-transcript | あり | あり | あり | あり | あり | なし | あり | あり | 本ファイル（フル図）・steps.md「長文投稿ワークフロー」 |
| メモ既存 → 長文投稿 | なし（スキップ） | あり | あり | あり | あり | あり | なし | あり | あり | 本ファイル（フル図） |
| 文字起こし → 8投稿のみ | structure-transcript | あり | create-multi-posts のみ | なし | なし | なし | なし | なし | check-recent-style → variety → snapshot → record（xl-check と place は使わない） | steps.md「【NEW】文字起こし → 8投稿ワークフロー」・Step 0 |
| 文字起こし → 長文 + 8投稿 | structure-transcript（共有） | あり（両フロー共通） | 両フロー並行 | 長文のみ | 長文のみ | 長文のみ | あり（必須・MP-C07） | あり | あり | 本ファイル（分岐図）・steps.md |
| fast-path の回 | 段2 | 段1 | 段3 | 段3 | 段3 | 段4（ハッシュタグ）・段5+6 | 段4（書く）・段5+6（入れる） | 段4（書く）・段5+6（入れる） | 段5+6・段8 | 本ファイル（段の図）・fast-path.md §1 の右の列 |
| 短文投稿最適化（1投稿） | なし | - | short-post-optimizer 4フェーズ | - | - | - | - | - | check-recent-style --text | steps.md「短文投稿最適化ワークフロー」 |

- 問い1〜5（Step 7.6）は、長文投稿を作る行（上の表の1・2・4行目と fast-path の回。長文だけの回も）で作る。fast-path の回は段3で書き、段5+6で check-debate を通して入れる。8投稿のみと短文投稿最適化の回では作らない
