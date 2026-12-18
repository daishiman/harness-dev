# 公開写しの正本の改訂

run-intake-revise の SKILL.md から読む。正本に `context.json` が無く、`intake.json` が公開写しのときは、context の代わりに公開写しを改訂する。公開写しとは `publication` か `legacy_publication` を持つ `intake.json` で、run-intake-finalize の phase 成果物の経路が出力する。聞き取り・Gate R・receipt flow・復元記録・revision-log・終了コードは context の経路と同じで、次だけを読み替える。この経路の読み替えはこの文書が正本で、SKILL.md と R1 はここを指す。

## 候補 (P4)

候補 JSON `intake-revision-<rev>.json` は手で書かず、どちらの形でも `build-publication-revision.py` で作る。候補 Markdown の作り方だけが形で違う。

`publication` があるとき:

1. 正本の `intake.md` を `intake-revision-<rev>.md` に写し、合意した変更をその本文に入れる。
2. 次のコマンドで候補 JSON を作る。

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-intake-revise/scripts/build-publication-revision.py" output/<hint> --markdown output/<hint>/intake-revision-<rev>.md --out output/<hint>/intake-revision-<rev>.json
```

`legacy_publication` があるとき (旧形式):

1. 正本の写しの `legacy_publication.legacy_context` に、合意した変更と、それに合わせて作り直した派生項目 (Key Rule 9。context の経路と同じ規則) を入れる。
2. 直した `legacy_context` を一時ファイルに書く。
3. `render-intake-final.py output/<hint> --context <一時ファイル> --out output/<hint>/intake-revision-<rev>.md` で、旧形式の Markdown を描き直す。0 以外なら Notion を更新せず exit 62 で終える (SKILL.md「下流の終了コードの扱い」。context の経路と同じ)。
4. 上のコマンドの末尾に `--legacy-context <一時ファイル>` を足して候補 JSON を作る。

この script は次のことを行う。

- 上位の項目 (`5_axes`・`sections` など) を候補 Markdown から作り直す。公開処理は、どちらの形でも上位の `5_axes` から本文の先頭の「メタ情報」ブロックを作るため。
- `publication` のとき: `publication.sections` と `publication.markdown_sha256` を候補 Markdown から作る。派生する `publication.notion_db_properties` の「真の課題」は §6 の 5 軸表から作る。規則は run-intake-finalize の render と同じ。
- 旧形式のとき: 候補 Markdown が `--legacy-context` の描画 (`render_legacy_context`) と同じ bytes であることを確かめる。次に、`build-intake-json.py` と同じ派生の規則 (source-map。`_check_derived` が照らす項目で、書き方が自由な `executive_summary.design_choices` は照らさない) を正本と候補の `legacy_context` に当てる。正本では合っていた規則を候補が破っていれば exit 1 で落とす (元の項目だけを直し、派生項目を作り直していない)。正本の時点で合っていない規則は改訂の前からのずれなので止めない。そのうえで `legacy_publication` を、その `legacy_context` と候補 Markdown の SHA-256 にする。派生項目の値の変化は `derived:` 行に `legacy_context.<項目>` として出す。
- `validation`・`notion_target`・図解・`meta` は正本のまま残す。Phase 4・5 の記録から写した `sections.3_purpose_excavator` (true_purpose など) と `sections.6_five_axes_summary` (Notion の §6 の mermaid の元の procedure を含む全体) も正本のまま残す。候補 Markdown からは作れないため。`publication` で §3 か §6 の本文が変わったときは、標準出力の `kept:` 行がそのことを示す。旧形式の本文は `legacy_context` から描くので、残した値は Notion に出ず、`kept:` 行も出ない。
- 予行を 2 つ通す。1 つは公開前 hook と同じ契約の検査、もう 1 つは公開処理の fidelity guard と同じ照合である。後者は、`publication` では `verify_phase9_projection`、旧形式では描画の照合と、既定の snapshot に対する粒度の採点 (`validate-notion-fidelity.py` の既定の閾値) である。両方に通ったときだけ候補 JSON を書く。

終了コードの扱いは次のとおり。

| exit | 意味 | 対処 |
|---|---|---|
| 0 | 候補 JSON を書いた | 次へ進む |
| 1 | 候補が契約か予行に落ちた。候補 JSON は書かない | stderr の理由を利用者に示し、Notion を更新せず exit 62 で終える (SKILL.md「下流の終了コードの扱い」。context の経路と同じ) |
| 2 | 入力の誤り | 正本がこの経路のものか確かめ、Notion を更新せず exit 62 で終える (SKILL.md「下流の終了コードの扱い」。context の経路と同じ) |

- 標準出力の `derived:` 行は、派生して変わった項目を示す。Gate R の差分では、合意した変更と分けて示す (Key Rule 9)。
- `skill_name_hint` と `pattern` は変えられない。変えるときは新しい `/intake` で作る。
- `kept:` 行が出たら、Gate R で「§3 の構造化した目的と §6 の図は旧版のまま」と示す。真の目的や現状の手順 (§6 の図) そのものを変えたいときは、この経路の範囲外として新しい `/intake` を案内する。

§0 の読み替え (`publication` のとき。Key Rule 9):

- 公開写しの §0 は、Phase 8 で承認した要約の本文である。規則からは作り直せない。
- 合意した変更が要約の内容に及ぶときは、§0 の書き直しも合意した変更として候補 Markdown に入れ、Gate R で示す。
- 旧形式の §0 は `legacy_context.executive_summary` から描く派生項目なので、Key Rule 9 のとおり source-map の規則で作り直す。候補 Markdown を直接直すと、描画との照合で落ちる。

旧形式の粒度 (章ごとの記述の細かさ) は、改訂の前から閾値に届かないことがある。そのときは改訂前の正本でも、公開処理は fidelity guard で止まる。予行は exit 1 で止まるので、stderr の `overall` の値を利用者に示し、上の表のとおり exit 62 で終える。粒度を補いたいときは、補う内容を改訂要望として `/intake-revise` をやり直す。fidelity guard を既定と違う `--snapshot` や閾値で動かす運用では、予行と公開の判定がずれることがある。

## 予行と Gate R

- `validate-promotion.py` は使わない。context を前提にしているためで、この経路の昇格は再生成しない。予行は、どちらの形でも上の script が担う。
- `verify_notion_assets.py` は context の経路と同じく通す。
- Gate R で示すもの:
  - 差分: 正本の `intake.md` と候補 Markdown の差分。
  - 正本のまま残る値: `publication` があるときの script の `kept:` 行。
  - SHA-256: 候補 JSON と候補 Markdown の値。script の `candidate_json_sha256` と `candidate_markdown_sha256` の行の値を示す。

## argv (P6)

1. SKILL.md「正規の外部変更 argv」の `context-revision-<rev>.json` を `intake-revision-<rev>.json` に読み替える。
2. `"--intake-sha256","<sha256>"` の後に `"--intake-markdown","output/<hint>/intake-revision-<rev>.md"` を足す。

候補 JSON の `markdown_sha256` と Markdown が合わなければ、公開処理は exit 2 で止まり、Notion を更新しない。

## 昇格

SKILL.md「公開成功後の昇格」の `promote-revision.py` は、正本に `context.json` が無く `intake.json` が公開写しなら、この経路として次のように行う。コマンドと終了コードは context の経路と同じ。

- 1: そのまま行う。
- 2・3: 再生成しない。候補 Markdown (`intake-revision-<rev>.md`) の SHA-256 が `approved_markdown_sha256` と同じことを確かめ、`intake.json` を公開した写しに、`intake-final.md` と `intake.md` を候補 Markdown にする。
- `record-finalize-gates.py` は通さない。通すと、公開写しの §3 と §6 の手順が Phase 4・5 の成果物で上書きされ、公開した内容とずれる。
- 4: そのまま行う (`context.json` が無いので退避は 3 ファイル)。
- 5: そのまま行う。`intake.json` は公開した写しと同じ bytes なので、`notion-log.json` の `intake_sha256` は公開のときの値のままになる。
- この経路で 1 か 3 が合わないのは、公開の後に `intake-published-<approved_sha256>.json` か候補 Markdown が変わったときか、環境の失敗のときだけである。再生成しないので、候補の内容が原因で止まることはない。
- SKILL.md「前回の中断からの再開」も、同じコマンドをやり直すだけでよい。1 の公開の証跡の照合で止まったときは、context の経路と同じく同じ候補を公開し直す (SKILL.md「公開成功後の昇格」)。

`intake-publication.json` と `notion-manifest.json` は、Phase 9 の render が残した途中の成果物で、昇格では書き換えない。

- 昇格後の正本は `intake.json` である。
- Phase 9 をやり直すときは render から始める。`convert_md_to_json.py` は、SHA-256 が `intake.md` と合わない `intake-publication.json` を拒む (retry_phase=P9)。
