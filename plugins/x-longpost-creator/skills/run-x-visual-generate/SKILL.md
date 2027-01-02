---
name: run-x-visual-generate
description: 確定した長文投稿パターンAから標準4枚の画像を生成したいとき、図解16:9・X 5:2・note 1280x670・X投稿に貼る図解サムネイル16:9 のうち1枚だけ作り直したいときに使う。
disable-model-invocation: false
user-invocable: true
argument-hint: "[--file <投稿ファイル>] [--only diagram|x-thumb|note-thumb|x-hook をカンマ区切りで1つ以上]"
arguments: [file, only]
allowed-tools:
  - Read
  - Write
  - Glob
  - Grep
  - Bash(node *)
kind: run
version: 1.2.0
effect: local-artifact
owner: team-content
contract:
  intent: 確定した長文投稿パターンAを読み、図解・Xサムネイル・noteサムネイル・X投稿に貼る図解サムネイルの4枚を標準成果物として生成・検証・目視・差し込みする。--only は1枚だけ作り直すときに使う。寸法と比率の正本は references/visual-spec.json。
  interface:
    inputs: [file, only]
    outputs: ["diagram.png", "x-thumb.png", "note-thumb.png", "x-hook.png", "Obsidian添付先の投稿固有名画像", "投稿ファイルの図解・サムネイル欄への差し込み"]
  invariant:
    - 本文に無い主張・数値・固有名詞を図解に足さないこと
    - 図解は純白背景・白黒のみ（赤も使わない）を保ち、人物は顔を描かない黒塗りシルエットで描き、アイコンは同梱のアイコンリストに線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数をそろえ、一覧の色・グラデーション・写実の人物は写さないこと
    - 図解の版面は本文の論理構造（ステップ・循環・対比・三分割）から選び、アイコンとラベルは1つずつ簡潔にしたうえで、図全体の情報量は見本にそろえること（VS-09。組や文字を間引いて疎い図にしない）
    - サムネイル2種は投稿ごとに選ぶ純白でない単色背景・文字色・アクセント1色（任意で補助面1色）を高コントラストで使い、人物を描かず情報商材的意匠を使わないこと
    - X投稿に貼る図解サムネイルは、読む人の今の状況から入る見出し1本と2〜3枚の札で変化を見せ、やり方は「？」の札で伏せて答えを画像に書かず、人物を描かず、配色はサムネイル2種と同じにすること
    - 標準成功で diagram.png・x-thumb.png・note-thumb.png・x-hook.png の4枚が揃うこと
    - 絵文字を画像内・プロンプト内・ファイル名のいずれにも入れないこと
    - 「僕」「私」「コメント」「キャッチコピー」という文字を画像に入れないこと
    - 長文投稿パターンAが確定する前に実行しないこと
since: 2026-08-31
source: 利用者提供の図解プロンプトとサンプル図解4枚 (2026-08-31)、図解・サムネイルの新しい指示とアイコンリスト画像 (2026-12-16)、X投稿に貼る図解サムネイルの依頼 (2026-12-27)
source-tier: internal
last-audited: 2026-12-27
audit-trigger: quarterly
combinators:
  - with-feedback-contract
responsibility_refs:
  - ../../prompts/x-longpost-analyze-visual-structure.md
  - ../../prompts/x-longpost-design-thumbnail-prompt.md
  - ../../prompts/x-longpost-design-diagram-prompt.md
schema_refs:
  - references/visual-spec.json
  - references/thumbnail-specs.md
completeness_exempt:
  - "manifest: 固定手順の正本は本 SKILL.md と plugin-composition.yaml の依存 DAG。workflow-manifest を別に持つと生成順序と --only の条件が二重管理になるため持たない。"
script_refs:
  - ../../scripts/run-visual-set.js
  - ../../scripts/build-visual-prompts.js
  - ../../scripts/generate-images-codex.js
  - ../../scripts/lint-thumbnail-prompt.js
  - ../../scripts/validate-visual-assets.js
  - ../../scripts/record-thumbnail-review.js
  - ../../scripts/embed-visual-paths.js
  - ../../scripts/deliver-visual-assets.js
  - ../../scripts/check-no-emoji.js
  - ../../scripts/log_usage.js
feedback_contract:
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: "visual-structure.json に対して build-visual-prompts.js が exit 0 を返すこと（layout とゾーン数・字数・サムネイルの配色とコントラスト・X投稿に貼る図解サムネイルの札の数と問いの札・禁止語・絵文字の全制約を満たすこと）"
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: "標準生成した4枚に対して validate-visual-assets.js の既定 strict 検証が exit 0 を返すこと（PNG署名・寸法・比率・不透明背景・図解は白背景・サムネイル2種とX投稿に貼る図解サムネイルは純白でない背景）"
      verify_by: script
    - id: IN3
      loop_scope: inner
      text: "サムネイル2種と X投稿に貼る図解サムネイルの .prompt.txt に対し、visual-structure.json を --structure で渡した lint-thumbnail-prompt.js が exit 0 を返すこと（TL-* と HL-* の全規則）"
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: "確定した長文投稿1本を与えた実起動で、pre-choice に diagram・x-thumb・note-thumb・x-hook の4枚を生成・検証・現物表示し、4枚とも review receipt を記録すること。accept-as-is はその4枚を採用すること"
      verify_by: live-trial
    - id: OUT2
      loop_scope: outer
      text: "生成された図解が本文の論理構造を表しており diagram-style-canon.md §5 の退化が無いこと、サムネイル2種に thumbnail-style-canon.md §5 の退化（人物の混入・情報商材化・図解化・配色の破綻）が無いこと、および X投稿に貼る図解サムネイルに x-hook-style-canon.md §4 の退化（人物の混入・答えの露出・文字の湧き・縮めると読めない・図解化など）が無いと書き手が判断できること"
      verify_by: human
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# X長文投稿の図解・サムネイル生成

確定した長文投稿パターンAから、冒頭の図解1枚と X・note のサムネイル2枚と、X の投稿文に貼る図解サムネイル1枚の**標準4枚**を作り、検証・目視・差し込みまで終える。長文投稿そのものを作るのは `run-x-longpost-create` で、本スキルはその成果物を入力に取る。

## Purpose & Output Contract

| 入力 | 必須 | 内容 |
|------|------|------|
| 投稿ファイル | 必須 | `run-x-longpost-create` が出力した `.md`。パターンAの本文・確定タイトル・キャッチコピーを含むもの |
| `--only` | 任意 | `diagram` / `x-thumb` / `note-thumb` / `x-hook` をカンマ区切りで限定。1枚だけ作り直すときに使う。省略時は4枚 |

標準の出力は `diagram.png`・`x-thumb.png`・`note-thumb.png`・`x-hook.png` の4枚と、kind ごとの review receipt と、その4枚を投稿ファイルの欄へ差し込んだ参照である。完成の条件は、`run-visual-set.js` が終了コード0で strict 検証まで通り、4枚とも kind ごとの目視項目（図解6・サムネイル5・X投稿に貼る図解サムネイル6）が PASS の receipt を持ち、その SHA256 が現在の PNG と一致すること。寸法と比率の正本は [references/visual-spec.json](references/visual-spec.json)、各ファイルの置き場は「出力設定」にある。

## 守ること

- **画像生成は課金される。** 1枚あたり概ね 1〜2 分かかり、標準の4枚で4回の課金になる。生成の前に `--dry-run` で組み立てたコマンドを目視する。
- **絵文字を使わない。** 画像内・プロンプト内・ファイル名のどれにも入れない。検証は `check-no-emoji.js`、判定境界の正本は `ref-x-longpost-canon`「絵文字の定義（判定境界）」にある。
- **「僕」「私」「コメント」「キャッチコピー」を画像に入れない。** 図解では一人称の主体を黒塗りシルエットの位置だけで表す（VS-07）。サムネイルと X投稿に貼る図解サムネイルには人物そのものを描かない（TS-03・HK-03）。
- **X投稿に貼る図解サムネイルに答えを描かない。** 図は読む人の今の状況から変化の後までを見せ、やり方は「？」の札で伏せる（HK-C2）。答えまで画像に描くと投稿を開く理由が消える。画像は投稿に1枚だけで貼る（HK-C8。複数枚を貼ると X が格子に切る）。内容の決まりの正本は [references/x-hook-style-canon.md](references/x-hook-style-canon.md) §1。
- **サムネイルは図解の STYLE を複写しない。** 純白背景と白黒の図解画風を持ち込むと、貼り先の白い UI に溶けて足が止まらない。配色は構造データの `thumbnails.palette` で投稿ごとに選び、役割とコントラストの下限は `visual-spec.json` の `palettes.thumbnail` が持つ。`lint-thumbnail-prompt.js` が混入を検出する。
- **パターンAが確定する前に実行しない。** 確定前の本文で作ると、本文の修正が画像に反映されないまま残る。

## Pre-choice usable artifact execution

最小の実成果物は **diagram・x-thumb・note-thumb・x-hook の4枚**。main context で4枚を作成し、strict 機械検証の後、各 `presentation.absolutePath` と同じ絶対パスを製品の画像を開く道具（Step 2 の一覧）で開く。kind ごとの目視項目（図解6・サムネイル5・X投稿に貼る図解サムネイル6）を全て PASS として review receipt に画像 SHA256 とともに記録し、その4枚を実物提示する。**accept-as-is は4枚をそのまま採用して embed する。**

## Post-choice selected improvement execution

このゲートの対象は**図解・サムネイルの画風の作り直し・構造の組み替え・追加案の生成**の3種である。diagnose では選択範囲だけ改善し、再検証・再表示・review receipt の再記録後に4枚を embed する。1枚だけ作り直すときは `--only <kind>` で build / generate / validate / record をその kind に絞る。

## 設計原則

| 原則 | 説明 |
|------|------|
| **構造解釈は1箇所** | 4枚は1つの `visual-structure.json` から派生させる。構造解析は1回だけ行い、解釈のずれをこの1箇所で防ぐ |
| **Script First** | 文字ルール・PNG署名・寸法・比率・透過の有無・背景色は機械で止める。絵として何が描かれたかの判断だけを人間の目に残す |
| **課金前に止める** | 画像生成は課金される。構造データ（`build-visual-prompts.js`）とプロンプト文（`lint-thumbnail-prompt.js`）の2層を生成**前**に置き、出力を見て直すループの回数そのものを減らす |
| **目的が違えば画風も違う** | 図解は「理解させる絵」、サムネイルは「足を止める絵」、X投稿に貼る図解サムネイルは「投稿を開かせる入口の絵」である。サムネイルは図解の画風規範を継承せず `thumbnail-style-canon.md` を、X投稿に貼る図解サムネイルはサムネイルの配色と人物禁止だけを受け継いで `x-hook-style-canon.md` を、それぞれ独立した正本として持つ |
| **構図は本文から、画風は固定** | 図解の版面は本文の論理構造で変えてよい。線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数はアイコンリストの見本で毎回そろえる。見本の色・グラデーション・写実の人物・顔は写さず、出力は白黒だけにする |
| **退化を名指しで禁じる** | 拡散モデルは放置するとコード描画や平坦ボックスへ退化する。禁止対象を列挙して初めて防げる |

---

## 実行環境

画像生成には、ログイン済みの codex CLI が要る。Claude Code・Codex・Antigravity・Grok のどれから呼んでも、生成は `codex exec` を通る。Step 1 の前に次を走らせ、exit 2 なら止めて、codex CLI の導入と `codex login`、または `XLP_CODEX_BIN` の指定を利用者へ案内する。構造解析と prompt の検査を済ませた後で止まらないようにするためである。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-images-codex.js" --check-codex
```

パス変数・依存ランタイム（Node.js v18 以上）の定義は `run-x-longpost-create` SKILL.md「実行環境」と共通。加えて本スキルは次を使う。

| 変数 | 意味 | 未設定時 |
|------|------|----------|
| `XLP_IMAGE_DIR` | その投稿専用の画像・中間生成物の作業先 | 明示指定する。投稿ごとに分け、固定名 `diagram.png` を他投稿と共有しない |
| `XLP_ATTACHMENT_DIR` | 検証済み画像の Obsidian 添付先 | env → `${XLP_VAULT_ROOT}/02_Configs/Extra` の2段。どちらも未解決なら最終差し込み前に停止する |
| `CODEX_HOME` | codex の状態ディレクトリ。生成画像の回収基点 | `~/.codex` |
| `XLP_CODEX_BIN` | 画像生成に使う codex 実行ファイル。パスまたは PATH 上のコマンド名 | `codex` |
| `XLP_REFERENCE_IMAGE_DIR` | 画風の見本画像の置き場 | plugin 同梱の `assets/reference-images/`。利用者固有の見本へ差し替えるときだけ指定する |

`generate-images-codex.js` は `XLP_CODEX_BIN` を PATH または明示パスから解決し、実在・実行権限を課金ループ前に検査する。実行不能なら retry せず終了コード2で停止する。起動は executable + argv で行い、stdin は ignore、stdout/stderr は回収用ログ fd へ接続する。

画風は**文章と絵の2経路**で渡す。文章は `{kind}.prompt.txt` と、`generate-images-codex.js` が kind ごとに組む起動指示文である（図解は `visual-spec.json` の `palettes.diagram`、サムネイルは `{kind}.meta.json` に写した投稿ごとの palette から組む）。絵は `assets/reference-images/` の見本を `codex exec -i` で添付する。**図解には利用者提供のアイコンリスト `icon-list.png` を毎回先頭で添付する。** 線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数は数値へ落とすと窮屈になるため、絵で渡すほうが正確に伝わる。一覧には色つきの記号・グラデーション・写実のカラー人物が含まれるため、規範（diagram-style-canon.md VS-03・VS-11）と起動指示文の両方で、写すのはこの4点だけで色・グラデーション・写実の人物は写さない、出力は白黒だけ、と書いている。対比の見本 `diagram-sample-contrast.png` の人物の顔も同じく写さない。

見本は**複製の対象ではない**。構図・文言・個々のアイコンを写されると、どの投稿でも同じ絵になり本文の構造を表す図解にならないため、指示文で複製を名指しで禁じている。X投稿に貼る図解サムネイル（x-hook）は専用の見本を置かず、`thumbnail-sample-x.png` を文字の太さとコントラストだけの参照として添付する（構図・文言・象徴物・質感・比率は写さず、配色は指示文の `thumbnails.palette` から取る。[x-hook-style-canon.md](references/x-hook-style-canon.md) §3）。宣言だけあって実体が無い見本は毎回 WARN として出力と `meta.json` の `referenceImages` に記録され、`--require-reference-images` を付けると FAIL になる（`run-visual-set.js` は常に付ける）。

`codex exec` が内蔵 imagegen で作った画像は、まず `${CODEX_HOME}/generated_images/<session-id>/` に現れる。`generate-images-codex.js` が PNG 署名を確かめて、生成されたままの画像を `${XLP_IMAGE_DIR}/{kind}.raw.png` へ回収する。そのうえで縦横比のずれが `visual-spec.json` の `ratioTolerance` に収まっているかを確かめ、収まっていれば `meta.json` の生成寸法へ直した `${XLP_IMAGE_DIR}/{kind}.png` を書き、絶対パスを JSON の `results[].presentation` で返す。寸法は codex に直させない（codex の sandbox では保存先が読み取り専用で、生成されたままの寸法が残るため）。呼び出し経路は **Claude Code / Codex / Antigravity / Grok → `codex exec` → Codex imagegen → session 画像回収 → `{kind}.raw.png` → 寸法を直した `{kind}.png` → 現物表示** である。

codex は `codex exec <指示文> -i <見本>...` の順で呼ぶ（`-i` は値を複数取るので、指示文を後ろに置くと画像パスとして取り込まれる）。cwd は一時フォルダの中に作った空の git フォルダで、ボルトや harness を cwd にしない。codex にフラグは足さない。寸法を直す `sips` は日本語のパスで失敗するので、英字の一時パスへ写してから回す。どの手順を踏んだかは `{kind}.meta.json` の `provenance`（`origin` と `normalize` の方法・raw の寸法と sha256・比率のずれ）に残る。

手で `codex exec` を回して作った PNG は、`--only <kind> --from-png <PNG の絶対パス>` で取り込む。codex は呼ばず、raw を残す → 比率の検査 → 寸法を直す → `meta.json` の記録、の同じ手順だけを通す。

---

## 出力設定

| 成果物 | パス | 用途 |
|--------|------|------|
| 構造データ | `${XLP_IMAGE_DIR}/visual-structure.json` | 4枚に共通する解釈の正本。図解の `layout`、サムネイルの `palette`、X投稿に貼る図解サムネイルの `hook` もここに書く |
| プロンプト | `${XLP_IMAGE_DIR}/{kind}.prompt.txt` | 画像内テキストの単一正本。`.md` にしない（Obsidian が vault 内の `.md` を同期取り込みして消すため） |
| メタ | `${XLP_IMAGE_DIR}/{kind}.meta.json` | 生成寸法・layout / palette の写しと出自（`source` は生成後に `codex-image2` へ更新される） |
| 画像 | `${XLP_IMAGE_DIR}/{kind}.png` | 検証・目視用の作業成果物（規定の寸法に直したもの） |
| 生成されたままの画像 | `${XLP_IMAGE_DIR}/{kind}.raw.png` | 寸法を直す前の控え。検証・目視・差し込みは読まない |
| 束ね役の記録 | `--out` に渡した summary.json | 各段の終了コードと、画像ごとの絶対パス・sha256・寸法・署名（`images[].raw` に raw の同じ項目） |
| 確認 receipt | `${XLP_IMAGE_DIR}/{kind}.review.json` | 開いたホスト・ツール、kind ごとの目視項目の PASS、確認時点の画像 SHA256 |
| 投稿添付画像 | `${XLP_ATTACHMENT_DIR}/[投稿basename]-{kind}.png` | 投稿ごとに一意な納品物。本文は実運用投稿と同じ `![[basename]]` で参照 |
| 納品した画像 | `${XLP_OUTPUT_DIR}/_visual/[投稿basename]-<13桁>.webp`（cwebp が無ければ `.png`） | `deliver-visual-assets.js` が上書きせずに置く。差し替えた前の画像は `_visual/旧/` へ移る（消さない）。記録は `--out` の JSON |

`{kind}` は `diagram` / `x-thumb` / `note-thumb` / `x-hook` の4種である。

---

## リソース一覧

| 正本 | 内容 |
|------|------|
| [references/diagram-style-canon.md](references/diagram-style-canon.md) | 図解の絶対ルール VS-01〜VS-12・版面 layout 4種・ゾーンの並べ方 arrangement 5種と付属の欄・構造型 T1〜T4・退化パターン |
| [references/icon-vocabulary.md](references/icon-vocabulary.md) | アイコンの粒度の見本（実物はアイコンリスト画像） |
| [references/thumbnail-style-canon.md](references/thumbnail-style-canon.md) | サムネイルの絶対ルール TS-01〜TS-12・インパクトの作り方・情報商材的意匠の禁止リスト・退化パターン |
| [references/thumbnail-specs.md](references/thumbnail-specs.md) | サムネイル2種の版面と図解との違い（寸法の表は visual-spec.json の写し） |
| [references/x-hook-style-canon.md](references/x-hook-style-canon.md) | X投稿に貼る図解サムネイルの内容の決まり HK-C1〜HK-C8・絶対ルール HK-01〜HK-12・版面 layout 2種（gap / question）・退化パターン・検証の分界 |
| [references/visual-spec.json](references/visual-spec.json) | kind・生成/納品寸法・比率・palette・layout・字数・背景規則・目視項目・横断 text rule の機械可読正本 |
| [references/resource-map.yaml](references/resource-map.yaml) | 「いつ何を開くか」の機械可読索引 |
| [examples/visual-structure-2026-12-17.json](examples/visual-structure-2026-12-17.json)・[examples/visual-structure-2026-12-18.json](examples/visual-structure-2026-12-18.json) | 構造データの見本（本人が「この粒度で毎回」と認めた回）。粒度・枠の数・組の数・吹き出しの使い方を写し、文言と題材は写さない。references の下に examples の段を作らず skill 直下に置くのは、`lint-skill-tree` の第13条（フラットツリー）が references の中に2段目のディレクトリを許さず、skill 直下の `examples/` は許可された置き場だから |
| [diagram-density-sample-1217.png](../../assets/reference-images/diagram-density-sample-1217.png)・[diagram-density-sample-1218.png](../../assets/reference-images/diagram-density-sample-1218.png) | 図解の量の見本（上の2本から作った図解）。目視で生成物と並べて比べる側に使い、codex へは添付しない（`manifest.json` の `kinds` が空） |

規定が食い違って見えたときの決着は `ref-x-longpost-canon` が正本索引として担う。

---

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## 実行手順

Phase 4.1（構造解析）→ Phase 4.2〜4.4（プロンプト設計・生成・検証・目視）→ 選択ゲート → 差し込みの順に進む。

### Step 1: 構造解析（Phase 4.1・LLM）

`${XLP_PROMPTS_DIR}/x-longpost-analyze-visual-structure.md` を Read し、投稿のパターンAから `${XLP_IMAGE_DIR}/visual-structure.json` を作る。図解の `layout`（`three-panel` / `steps` / `cycle` / `contrast`）は本文の論理構造で選び、サムネイルの `palette` は投稿ごとに選ぶ。

図解の指示文は既定でこの構造データから組み立てるので、図に何をどう並べるかはこの段で書き切る。ゾーンの内側の並べ方 `zones[].arrangement`（`row` / `cycle` / `grid-2x2-z` / `before-after` / `hero-plus-grid`。既定 `row`）と付属の欄（`arrow`・`cycleCenter`・`iconRow[]`・`chain[].number`・`chain[].bubble`・`chain[].bubbleShape`・`chain[].callout`）、その回だけ描かない物 `doNotDraw[]` もここで書く。列挙と上限の正本は `visual-spec.json` の `diagram.arrangements`・`diagram.text`・`diagram.instruction` で、置き場所と組の数は VA-C14、`chain[].icon`・`iconRow[].icon`・`doNotDraw` が ASCII と `→` `✕` だけの英語の描画の指示であることは VA-C15 が止める。粒度の見本は [examples/visual-structure-2026-12-17.json](examples/visual-structure-2026-12-17.json) と [examples/visual-structure-2026-12-18.json](examples/visual-structure-2026-12-18.json) で、粒度・枠の数・組の数・吹き出しの使い方を写し、文言と題材は写さない。

X投稿に貼る図解サムネイルの `hook` もこの段で書く。`layout`（`gap` = 前 → ？ → 後 の3枚、`question` = 状況 → ？ の2枚。省略時は `gap`）・`headline`（読む人の今の状況）・任意の `emphasis`・`cards[]` を置き、問いの札は `question: true` の1枚だけで、`label` を全角の「？」で終える。問いでない札は `icon`（日本語の絵の説明）と `iconPrompt`（同じ絵の英語の描画の指示。プロンプトに入るのはこちら）の両方を書く。内容の決まりは [references/x-hook-style-canon.md](references/x-hook-style-canon.md) §1 の HK-C1〜HK-C8、書き方と自己点検は `x-longpost-analyze-visual-structure.md` の hook の節、字数と枚数の実値は `visual-spec.json` の `hookText` にある。`hook` の無い構造データで標準4枚を作ろうとすると build が HB-10 で止まる（`--only` で x-hook を外した回は通る）。

### Step 2: pre-choice の標準4枚（Phase 4.2〜4.4）

`x-longpost-design-thumbnail-prompt.md` を Read して `x-thumb.prompt.txt` と `note-thumb.prompt.txt` を作る。サムネイル2本の STYLE / TYPOGRAPHY / NEGATIVE は完全一致させる。

`x-hook.prompt.txt` は書かない。build が構造データの `hook` と `visual-spec.json` の `hook.prompt` の定型文から毎回組み立てる（図解の `--write-diagram-prompt` に当たるフラグは要らない）。組み立てた本文は、見出しと札の文字がすべて引用されているか（HB-11）で照らされる。その回だけ手で書くときに限り、`x-longpost-design-thumbnail-prompt.md` の x-hook の節を Read して `x-hook.prompt.txt` を書き、`run-visual-set.js`（1段ずつ回すときは build）に `--keep-hook-prompt` を付ける。この回も build は既存の `x-hook.prompt.txt` を書き直さず HB-11 で照らし、build 出力の `promptChecks["x-hook"]` が `kept` になる（組み立てた回は `composed`）。

`diagram.prompt.txt` は既定で書かない。`run-visual-set.js` が build に `--write-diagram-prompt` を渡し、build が構造データと `visual-spec.json` の `diagram.prompt` の定型文から組み立てる（compose）。組み立てた本文は DP-C09・DP-C10・DP-C12 で照らされ、1つでも欠けたら書かずに止まる。図を直したいときは指示文でなく構造データを直す。構造データの欄で表せない指示をその回だけ足すときに限り、`x-longpost-design-diagram-prompt.md` を Read して `diagram.prompt.txt` を手で書き、`run-visual-set.js` に `--keep-diagram-prompt` を付ける。この回も build が既存の `diagram.prompt.txt` を DP-C09・DP-C10・DP-C12 で照らし、設計役は DP-C01〜DP-C12 をすべて守る。

束ね役 `run-visual-set.js` は判定を持たず、build → 絵文字 → lint → generate → validate の各段を順に呼んで、終了コードと画像の事実を summary.json に書く。summary.json の `keepDiagramPrompt`・`keepHookPrompt` に、その回が手で書いた指示文を使ったかが残る。どこかの段が 0 以外なら、その先は走らせずに終了コード1で止まる。先に `--dry-run` で組み立てを目視し、本番は `--parallel` で kind ごとに同時に生成する。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/run-visual-set.js" --image-dir "${XLP_IMAGE_DIR}" --dry-run --out "${XLP_IMAGE_DIR}/run-visual-set.dry.json"
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/run-visual-set.js" --image-dir "${XLP_IMAGE_DIR}" --parallel --out "${XLP_IMAGE_DIR}/run-visual-set.json"
```

同じ手順を1段ずつ回すときは次のとおり（束ね役の中身と同じ）。手で書いた `diagram.prompt.txt` を使う回は、build の `--write-diagram-prompt` を外す（束ね役の `--keep-diagram-prompt` に当たる）。`--write-diagram-prompt` は `--only` に diagram を含む回にだけ付けられる。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/build-visual-prompts.js" \
  --structure "${XLP_IMAGE_DIR}/visual-structure.json" --out-dir "${XLP_IMAGE_DIR}" --only diagram,x-thumb,note-thumb,x-hook \
  --write-diagram-prompt
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --file "${XLP_IMAGE_DIR}/diagram.prompt.txt"
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --file "${XLP_IMAGE_DIR}/x-thumb.prompt.txt"
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --file "${XLP_IMAGE_DIR}/note-thumb.prompt.txt"
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/check-no-emoji.js" --file "${XLP_IMAGE_DIR}/x-hook.prompt.txt"
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/lint-thumbnail-prompt.js" --image-dir "${XLP_IMAGE_DIR}" \
  --structure "${XLP_IMAGE_DIR}/visual-structure.json" --only x-thumb,note-thumb,x-hook
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-images-codex.js" --image-dir "${XLP_IMAGE_DIR}" --require-reference-images --dry-run
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/generate-images-codex.js" --image-dir "${XLP_IMAGE_DIR}" --require-reference-images
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/validate-visual-assets.js" --image-dir "${XLP_IMAGE_DIR}" --strict
```

summary.json の `images[].absolutePath`（`generate-images-codex.js` を直接回したときは `results[].presentation` の `absolutePath`）は、指定した `${XLP_IMAGE_DIR}` に回収された同じ PNG の絶対パスである。4枚のどれも、実行している製品の道具で開く。

| 製品 | `--host` の値 | 画像を開く道具 |
|------|---------------|----------------|
| Claude Code | `claude-code` | `Read` ツールで4つの絶対パスをそれぞれ開く |
| Codex | `codex` | `view_image` に同じ4つの絶対パスをそれぞれ渡す |
| Antigravity | `antigravity` | `read_file` で同じ4つの絶対パスをそれぞれ開く |
| Grok | `grok` | `read_file` で同じ4つの絶対パスをそれぞれ開く |

この対応の正本は `scripts/lib/presentation-tools.js` で、receipt を書く側と embed で受け入れる側が同じ表を見る。表には、その製品の文書で画像を開けると確かめた道具だけを根拠つきで載せる。表に無い製品では `record-thumbnail-review.js` が終了コード 2 で止まり receipt を作れないので、課金の前（Step 1 の前）に止め、使える製品と理由を利用者へ伝える。

ファイル名、パス、サイズ、検証の PASS 表示だけでは `present_actual_artifact` とみなさない。kind ごとに次の項目（図解6・サムネイル5・X投稿に貼る図解サムネイル6）を目視し、`record-thumbnail-review.js` で全項目 PASS と画像 SHA256 を receipt へ記録した後にだけ `artifact_presented` へ進む。項目の正本は `visual-spec.json` の `reviewChecks` である。`--host` には実際に開いた製品の値を渡す。

| kind | 目視する項目 |
|------|---------------|
| diagram | 白背景 / 白黒のみ / 人物は黒塗りシルエット / 「僕」「私」「コメント」「キャッチコピー」の文字が無い / 本文の論理構造を表している / 情報量が見本 `diagram-sample-cycle.png` と同程度 |
| x-thumb・note-thumb | 人物が無い / 情報商材的でない / 文字が読めて正しい / 背景と文字が高コントラスト / 足を止めるインパクトがある |
| x-hook | 人物が無い / 情報商材的でない / 文字が読めて正しい / 背景と文字が高コントラスト / 答えを画像に書かず「？」の札がある / 400px 前後の幅に縮めても見出しと札が読める |

X投稿に貼る図解サムネイルの「縮めても読める」は、同じ画像を幅 400px 前後に縮めて見たときに見出しと札の文字が潰れないかで判断する。

図解の情報量は、`diagram-sample-cycle.png` に加えて量の見本 `assets/reference-images/diagram-density-sample-1217.png` / `diagram-density-sample-1218.png` を同じ道具で開いて並べ、組の数・文字の塊の数・吹き出しや絵記号の列の厚みが見劣りしないかで判断する。量の見本は比べる側にだけ使い、codex へは添付しない（`manifest.json` で `kinds` を空にしてある）。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/record-thumbnail-review.js" --image-dir "${XLP_IMAGE_DIR}" --kind diagram --host "[claude-code|codex|antigravity|grok]" --white-background PASS --monochrome PASS --silhouette-people PASS --no-forbidden-text PASS --logical-structure PASS --information-density PASS
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/record-thumbnail-review.js" --image-dir "${XLP_IMAGE_DIR}" --kind x-thumb --host "[claude-code|codex|antigravity|grok]" --no-people PASS --no-info-product PASS --text-readable-correct PASS --high-contrast PASS --impact PASS
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/record-thumbnail-review.js" --image-dir "${XLP_IMAGE_DIR}" --kind note-thumb --host "[claude-code|codex|antigravity|grok]" --no-people PASS --no-info-product PASS --text-readable-correct PASS --high-contrast PASS --impact PASS
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/record-thumbnail-review.js" --image-dir "${XLP_IMAGE_DIR}" --kind x-hook --host "[claude-code|codex|antigravity|grok]" --no-people PASS --no-info-product PASS --text-readable-correct PASS --high-contrast PASS --question-gap PASS --phone-readable PASS
```

X投稿に貼る図解サムネイルの receipt は `--impact` を受けない（足を止める強さでなく、問いの札と縮めた読みやすさで見るため）。サムネイルの項目のまま渡すと、足りない項目（`missing`）と余計な項目（`unexpected`）を挙げて終了コード1で止まり、receipt を書かない。

### Step 3: 選択ゲート

- `accept-as-is`: 提示した4枚を採用し、Step 4 へ進む
- `diagnose`: 選ばれた範囲で改善し、Step 2 のコマンドで再検証・再表示・receipt の再記録を済ませて Step 4 へ進む

### Step 4: 最終 embed

ボルトの投稿（`${XLP_VAULT_ROOT}/05_Project/X/` の下。投稿の既定の出力先）へ納品するときは、このコマンドでなく下の「上書きせずに納品する・作り直した画像に差し替える」の `deliver-visual-assets.js` を使う。下の `embed-visual-paths.js` は、ボルトの外の投稿か、添付先へ同じ名前で置き直してよいときに使う。同じ投稿に2つを混ぜない（Gotchas の15）。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/embed-visual-paths.js" \
  --file "[投稿ファイルの絶対パス]" --image-dir "${XLP_IMAGE_DIR}" \
  --attachment-dir "${XLP_ATTACHMENT_DIR}"
```

`embed-visual-paths.js` は既定で4つの slot / image / strict 検証 / PASS receipt を事前検証し、receipt の SHA256 が現在の PNG と一致するときだけ差し込む。添付先は「実行環境」の表と同じ順（`--attachment-dir` の値 → `XLP_ATTACHMENT_DIR` → `${XLP_VAULT_ROOT}/02_Configs/Extra`）で決まり、`--attachment-dir` の値が空ならこの順で解き直す。どれでも決まらなければ終了コード2で止まり、投稿を変えない（固定名の埋め込みへ黙って落とさない）。1枚だけ作り直したときは、その kind を `--only` で `run-visual-set.js` に回し直し（build・絵文字・lint・generate・validate を同じ順に回す。lint はサムネイルの3種（x-thumb・note-thumb・x-hook）の回だけで、diagram だけの回は飛ばす。x-thumb か note-thumb の1本だけの回は lint が TL-12 を照らさず、2本が食い違っていても generate まで進むので、`run-visual-set.js` を回す前に Gotcha 5 のとおり `lint-thumbnail-prompt.js` を `--only x-thumb,note-thumb` で回して TL-12 を確かめる）、その kind の receipt を record し直し、最後の embed は4枚まとめて回す（既に差し込んだ欄は置き換わる）。

1.9.0 より前に作った投稿には「X投稿に貼る図解サムネイル（16:9）」の欄が無い。`embed-visual-paths.js` と `deliver-visual-assets.js` は、その投稿では noteサムネイルの埋め込み行の後ろへ空行＋欄名＋埋め込みを足す（記録の `action` は embed が `slot-added`、deliver が `add-slot`）。欄名の文字は `visual-spec.json` の比率・寸法から組んだもので、`assets/output-template.md` の欄と一字一句同じになる。

#### 上書きせずに納品する・作り直した画像に差し替える

ボルトの投稿（`${XLP_VAULT_ROOT}/05_Project/X/` の下）へ納品するときは `deliver-visual-assets.js` を使う。前検査は `embed-visual-paths.js` を投稿の写しに回して借りるので、slot・strict 検証・PASS receipt・SHA256 の条件は同じである。違うのは置き方で、画像は毎回新しい名前 `[投稿basename]-<13桁>.webp` で `_visual/` に置き、同じ名前があれば上書きせずに終了コード1で止まる。埋め込み済みの欄を替えるのは `--replace` を付けた回だけである。欄の無い投稿に `--replace` を付けると、差し替える物が無いので終了コード1で止まる（欄を足して置くときは `--replace` を外す）。

```bash
# 先に --dry-run で、置く名前と前の画像の扱いを確かめる（画像も投稿も変えない）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/deliver-visual-assets.js" \
  --image-dir "${XLP_IMAGE_DIR}" --post "[投稿ファイルの絶対パス]" \
  --out "${XLP_IMAGE_DIR}/deliver.json" --dry-run
# 4枚を納品する
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/deliver-visual-assets.js" \
  --image-dir "${XLP_IMAGE_DIR}" --post "[投稿ファイルの絶対パス]" \
  --out "${XLP_IMAGE_DIR}/deliver.json"
# 図解・サムネイルを納品済みの投稿（1.9.0 より前の投稿を含む）へ、X投稿に貼る図解サムネイルだけを足す
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/deliver-visual-assets.js" \
  --image-dir "${XLP_IMAGE_DIR}" --post "[投稿ファイルの絶対パス]" \
  --only x-hook --out "${XLP_IMAGE_DIR}/deliver-hook.json"
# 作り直した図解だけを差し替える（前の画像は _visual/旧/ へ移る）
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/deliver-visual-assets.js" \
  --image-dir "${XLP_IMAGE_DIR}" --post "[投稿ファイルの絶対パス]" \
  --only diagram --replace --out "${XLP_IMAGE_DIR}/deliver-replace.json"
```

置き場は引数か環境変数で渡す。置く先は `--visual-dir` → `${XLP_OUTPUT_DIR}/_visual` → `${XLP_VAULT_ROOT}/05_Project/X/_visual` の順に決まる。添付先は `--extra-dir` → `XLP_ATTACHMENT_DIR` → `${XLP_VAULT_ROOT}/02_Configs/Extra` の順で、読むだけである（名前の重なりと前の画像の在りかを見る。前の画像が添付先にあれば動かさない）。どちらかが決まらなければ終了コード2で止まる。終了コードは 0 = 置いて読み直しも一致、1 = 検査で止めた（何も変えていない）、2 = 引数・置き場の誤りか書き込みの失敗である。標準出力は `{"ok","rc","out"}` の1行だけなので、中身は `--out` の JSON（`.md` は不可）を Read で読む。日本語の投稿名は NFC と NFD のどちらで保存されていても見つけ、保存されている形の名前のまま書き戻す。cwebp は英字の一時パスで回し、PATH に無ければ png のまま置く（`--cwebp` で実体を渡せる）。

---

## Gotchas

1. **`codex` を shell alias で通していても、`generate-images-codex.js` は alias を解決しない**: `codex-not-found` になる。`XLP_CODEX_BIN` に実体の絶対パスを渡す。
2. **`run-visual-set.js` の終了コード2は不合格ではなく、回せなかった印**: 引数・入力の誤りか内部例外で、このとき summary.json は書かれない。前回の summary が同じパスに残っていると、それを今回の結果と読み違える。終了コードを先に見る。
3. **summary の `images[]` は、その時点のフォルダにある PNG を写すだけ**: `--dry-run` では validate が skipped になるが、前回の PNG が残っていれば `exists: true` になる。途中の段で止まったときも同じで、`images[]` を新しい画像の証拠に使わない。新しい画像かどうかは `stages[]` の rc と `stoppedAt` で判断する。
4. **1枚だけ作り直したら、その kind の receipt も記録し直す**: receipt は確認した時点の PNG の SHA256 に結びつく。`embed-visual-paths.js` は SHA256 が現在の PNG と違うと `review-image-hash-mismatch` で差し込まない。作り直した PNG を開いてその kind の目視項目を見直し、`record-thumbnail-review.js` を回し直す。
5. **`--only x-thumb` などサムネイル1本だけの実行では TL-12 が回らない**: `lint-thumbnail-prompt.js` は2本を同じ回で lint したときだけ STYLE / TYPOGRAPHY / NEGATIVE の一致（TL-12）を照らす。1本だけ直した後は、`lint-thumbnail-prompt.js` を `--only x-thumb,note-thumb` で回して2本の一致を確かめてから、作り直す1本だけを生成する。構造データの x 版と note 版の主文・副文・強調語・象徴物の一致（TL-14）は `--structure` だけを読むので、1本だけの実行でも毎回回る。ただし `--only x-hook` だけの回は TL-14 を回さない（x-hook はサムネイル2種と文言をそろえないため。HK-12）。
6. **プロンプトの地の文は英語で書く**: 日本語で書いた否定は語句表で照合できないので TL-13 で止まる。画像に描く日本語は引用符の中だけに置く。
7. **`XLP_REFERENCE_IMAGE_DIR` の `manifest.json` が宣言した見本の実体が無いと、毎回 missing の WARN が出る**: 出力と `meta.json` の `referenceImages` に載り、`--require-reference-images` を付けるとそこで FAIL になる。`run-visual-set.js` は常に付けるので、見本を差し替えたときは宣言と実体をそろえる。
8. **Bash の標準出力で合否を読まない**: ホストのフックで改変されることがあるため、`--out` の summary.json を Read で読むか、終了コードの値で判定する（`cmd > out.txt 2>&1; rc=$?`。パイプを挟むと最後のコマンドの終了コードを読むことになる）。
9. **縦横比のずれで FAIL したとき、前回の `{kind}.png` は消えずに残る**: `results[]` の `reason` が `ratio-out-of-tolerance` なら、新しい画像は `{kind}.raw.png` にだけある。`images[]` の `exists: true` を新しい画像の証拠にせず（Gotcha 3）、作り直す。`{kind}.raw.png` を手で切り抜いて使わない（構図が崩れる）。
10. **`--from-png` は `--only` で1種に絞らないと終了コード2**: 1枚の PNG をどの kind として取り込むかが決まらないためである。PNG 署名の無いファイルも終了コード2で止まる。
11. **日本語の `icon` は組み立てる回に VA-C15 で止まる**: 以前の書き方の構造データ（12-17・12-18 の最初の版など）は `chain[].icon` を日本語の概念記述で書いていた。組み立てる回は icon が引用符の外の英語の指示としてプロンプトに入り、日本語は字として描かれるので、build が VA-C15 で終了コード1を返す。icon を英語の描画の指示に直す。`--keep-diagram-prompt` の回は icon を照らさないが、`doNotDraw` は毎回照らす。サムネイルの `thumbnails.*.icons` は VA-C15 の外で、日本語のままでよい。
12. **DP-C12 は `number` と `label` を空白なしでつないだ文字列で照らす**: 手で書く回に `"① まず…"` と空白を入れたり、`label` だけを引用したりすると、その組は引用漏れとして止まる。丸数字は `chain[].number` に置き、`label` の側に書かない（`number` を付けた組の `label` に丸数字があると VA-C14）。
13. **組の数が VA-C12 の幅の外なら、VA-C14 はその組の数を報告しない**: 同じ1点を2つの規則で数えないためである。VA-C12 を直すと、今度はその arrangement に置けない組の数として VA-C14 が出ることがある。直したら build を回し直し、出なくなるまで繰り返す。
14. **`--keep-diagram-prompt` を付けたまま構造データを直しても、図解の指示文は変わらない**: build は既存の `diagram.prompt.txt` を照らすだけで書き直さない。直した構造データを図に反映させたいときは `--keep-diagram-prompt` を外す。その回がどちらだったかは summary.json の `keepDiagramPrompt` と build 出力の `promptChecks.diagram`（`composed` / `checked`）で確かめる。
15. **`deliver-visual-assets.js` を同じ投稿に2回目に回すと終了コード1で止まる**: 埋め込み済みの欄は上書きしないためである（`stoppedAt` が `slot`）。作り直した画像に替えるなら `--replace` を付け、`--only` で替える kind だけに絞る。同じ投稿に後から `embed-visual-paths.js` を回すと、欄が `[投稿basename]-{kind}.png`（毎回同じ名前で上書きされる png）への参照に置き換わるので、2つを混ぜない。
16. **`hook` の無い構造データ（1.9.0 より前に作ったもの）で標準4枚を回すと build が HB-10 で止まる**: hint に足す欄が書いてある。今までの3枚だけを作り直すなら `--only diagram,x-thumb,note-thumb` で x-hook を外す（このとき出力の `hookChecks` は `skipped-not-in-only`）。
17. **`--keep-hook-prompt` は x-hook を含む回にだけ付けられる**: x-hook を含まない `--only` に付けると、build も `run-visual-set.js` も終了コード2で止まる。付けたまま `hook` を直しても `x-hook.prompt.txt` は変わらないので、直した構造データを反映させたいときは外す（Gotcha 14 と同じ）。
18. **問いでない札の `iconPrompt` が無いと、組み立てる回は HB-05 で止まる**: `icon` は日本語の絵の説明として残し、プロンプトには `iconPrompt`（ASCII だけの英語の描画の指示）が入る。日本語の `icon` をそのままプロンプトへ入れると字として描かれるためである。`--keep-hook-prompt` の回は `iconPrompt` を求めない（書いてあれば照らす）。問いの札には `icon` も `iconPrompt` も書かない（絵は大きな「？」1つに決まっていて、書くと HB-04）。

## ベストプラクティス

| すべきこと | 避けるべきこと |
|-----------|---------------|
| 本文の主張をそのまま図に写す | 図解で新しい主張を足す |
| 図解の版面を本文の論理構造で選ぶ（循環なら cycle、対比なら contrast） | どの投稿も三分割に押し込む |
| サムネイル2種は同じコピー・同じ象徴物で、配置だけを比率に合わせて変える（主文・副文・強調語・象徴物が違うと TL-14 で止まる） | サムネイルに図解を縮小して流用する / 図解の人物シルエットをサムネイルへ持ち込む |
| インパクトは極太の2行コピーと象徴物で作る。主役の象徴物は1つ。添える小物は2つまで（合わせて3つまで）（TS 規範 §2） | 縁取り文字・爆発マーク・ネオン色で目立たせる |
| X投稿に貼る図解サムネイルの見出しは読む人の今の状況から入り、やり方は「？」の札で伏せる（HK-C1・HK-C2） | 書き手の実績や結論を見出しにする / 答えを画像に描く / 投稿のタイトルを見出しへ丸ごと写す |
| 退化したら作り直す | 崩れた日本語を残したまま差し込む |
| `--dry-run` で先に目視する | 制約違反のまま生成して課金を重ねる |

---

## フィードバック

実行の記録は `log_usage.js` に残す。

```bash
node "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/log_usage.js" --result success --phase "Phase 4" --agent x-longpost-analyze-visual-structure
```

## Anchors（設計の根拠）

- 版面と構造型は利用者提供のサンプル図解4枚から抽出した（2026-08-31）。当時は4枚すべてが三分割の骨格を共有していたため規範として固定したが、2026-12-16 の指示（論理構造をステップ・循環・対比などで繋ぐ）を受けて layout 4種の選択肢に緩め、三分割は既定の1つにした
- 図解の赤（失敗の ✕ 印にのみ許していた）は 2026-12-16 にやめた。新しい指示が「白黒」と明記しており、赤の例外は他の色の混入を許す入口にもなっていたため、否定は黒の ✕ 印か取り消し線で表す
- 図解のアイコンの粒度は文章で説明せず、利用者提供のアイコンリスト画像を `codex exec -i` で毎回添付して渡す（2026-12-16）。文章の説明だけでは線の太さと簡略度が投稿ごとにぶれていた。一覧は色つきの記号やカラーの人物を含むが、利用者が渡したものをそのまま正本にするため差し替えず、写す範囲を4点（線の太さ・塗りの密度・簡略度・1つのアイコンに込める要素の数）に限った
- 画像生成の事故対策（PNG署名検証・session dir からの回収・imagegen の明示強制・stdin クローズ）は `slide-report-generator` の同名スクリプトで実証済みのものを移植した
- `codex exec` の引数の順（指示文を `-i` より前）・cwd を空の git フォルダにすること・寸法をスクリプトで直すことは、codex-cli 0.177.4 での実運転が generate の段で全滅したのを受けて足した。`-i` が指示文まで画像パスとして取り込み、sandbox の中では寸法を直した画像を保存できなかった
- 図解の文字を日本語だけにし、英字の例外を半角の「AI」だけにした（ほかの固有名詞の英字の例外はやめた）のは、2026-12-16 の指示が「文章は日本語」と明記しているためで、構造データの段で VA-C11 が止める。「AI」だけは本人の図解が使っているので、許可リスト（`visual-spec.json` の `diagram.text.latinAllowlist`）に置いた。1.9.1 で `generate-images-codex.js` の図解の起動指示文（VS-06 の1文）にも同じ例外を書いた。1.9.0 までは英字を一切描かせない1文だけで、プロンプト本文と食い違っており、2026-12-28 の図解で「AI」が4か所とも「エーアイ」と描かれていた
- 「僕」を画像に入れない規定は、サンプル画像の実態ではなく利用者提供プロンプトの原文を正とする判断による（2026-08-31 に利用者が確定）。旧プロンプトの「僕のアイコン画像を使う」は黒塗りシルエットの規定と矛盾するため、シルエットを正とした（2026-12-16）
- サムネイルの画風を図解から分離したのは、利用者提供のサムネイル用プロンプト（人物禁止・情報商材的でないインパクト）が図解規範の VS-02 / VS-03 と正面から矛盾したためである。どちらかを曲げるのではなく、目的の違う2つの正本に分けた（2026-08-31）
- サムネイルの配色は当初オフホワイト #F8F3E6 / 墨黒 #1A1A1A / セージ #C1C2A0 / テラコッタ #D87C45 に固定していた（2026-08-31）。利用者が良いと判断した実物（オフホワイト地にコバルトブルーの強調、濃紺地にクリームと黄の強調）が固定色の外にあったため、2026-12-16 に投稿ごとに選ぶ形へ緩めた。縛るのは色そのものではなく**役割**（背景・文字・アクセント・補助面）とコントラストの下限（文字 4.5、アクセント 3.0）で、正本は `visual-spec.json` の `palettes.thumbnail`、検査は `build-visual-prompts.js` の TP-C08 / TP-C09 と `lint-thumbnail-prompt.js` の TL-02 が担う
- 図解の指示文を構造データから組み立てる形（compose）を既定にし、手で書くのを `--keep-diagram-prompt` の回だけにした（2026-12-16）。本人が「シンプルすぎる」と差し戻した 12-17・12-18 を作り直し、「この粒度で毎回」と認めた図解は、ゾーンごとの並べ方・番号・吹き出し・補足の囲み・小さな絵記号の列で量を出していた。これらを構造データの欄（`arrangement` ほか）にして機械で照らせる形にし、定型文は `visual-spec.json` の `diagram.prompt` だけに置いた。作り直した回の構造データは `examples/` に、図解は量の見本 `diagram-density-sample-1217.png` / `-1218.png` として残した。量の見本は codex へ添付すると題材を写させるので、`kinds` を空にして目視の比較だけに使う
- サムネイル2種の同じコピーの検査は TL-14 にした。rebase で取り込んだ main 側（1.4.x）に日本語の地の文を見る TL-13 が先にあったため、番号を譲った（2026-12-16）
- X投稿に貼る図解サムネイル（x-hook）を標準の4枚目に足した（2026-12-27）。本人が「図解やサムネイルなどとは別に、もう一つシンプルな図解で、この投稿を見たいなと思わせるようなサムネイル」を X の投稿文に貼るものとして求め、どういう内容なら見てもらえるかを反映させるよう頼んだためである。内容の決まり（HK-C1〜HK-C8）は、本人がサムネイルとタイトルについて 2026-10-12 に述べた「あ、私のこと？」・予備知識なしで読める言葉・文字を少なく、から取った。比率は X の単独画像が最も切られにくい 16:9 にした（第三者のガイドで一致。公式資料ではない）。配色はサムネイル2種の `thumbnails.palette` を共有し、同じ投稿の一式だと分かるようにした
- x-hook の指示文は図解と同じく構造データから組み立てる形を既定にし、手で書くのを `--keep-hook-prompt` の回だけにした（2026-12-27）。12-29 の投稿で親セッションが手で書いて生成した `x-hook.prompt.txt` を見本に定型文を `visual-spec.json` の `hook.prompt` へ置き、build が同じ文を組み立てることを試験で確かめている。札の絵は英語の描画の指示 `iconPrompt` で渡す（日本語の `icon` を引用符の外に置くと字として描かれるため）
