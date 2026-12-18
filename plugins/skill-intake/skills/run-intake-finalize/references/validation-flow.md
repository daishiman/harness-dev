# Validation Flow (Phase 9)

Phase 9 の経路は `output/<hint>/context.json` の有無で決まる。新しく実行するときは phase 成果物の経路が既定で、context.json を組み立てない。context.json の経路を使うのは、同じ `output/<hint>/` に正本の context.json が既にある (以前の Phase 9 か run-intake-revise の昇格が残した) ときだけである。2 つの経路は混ぜられない。

- **context.json の経路** (正本の context.json が既にあるとき): 既にある context.json を組み立て直さずにそのまま使う (run-intake-revise の昇格が残した改訂を消さないため)。組み立て直すのは利用者が明示したときだけで、先に context.json を `backup-reassemble-<UTC 時刻>/` へ写し、[組み立て表](../../../references/intake-final-source-map.yaml) の上から順にすべての entry がそろってから置き換える。entry の `output_file` が無いときは推測で埋めず、既存の context.json を書き換えずに where=collect・retry_phase=その entry の `phase` で返す。context.json から intake-final.md だけを render した後 (公開候補は書かない)、[`build-intake-json.py`](../../../scripts/build-intake-json.py) が context.json と `interview.json`・`purpose.json`・`summary.json` (あれば `intake-request.json` と前回の `intake.json` も) から v2 の `intake.json` を写す。写せないときは intake.json を書かず、stderr の `[Pn]` を retry_phase にして where=build で返す。
- **phase 成果物の経路** (既定。context.json を置かない): render が各成果物を生成元のスキーマで検査して `intake-final.md` と公開候補 `intake-publication.json` を書く。欠けや不適合は何も書かずに stderr の `retry_phase=Pn` で返す (where=render)。intake-final.md を intake.md へ写し、[`convert_md_to_json.py`](../../../scripts/convert_md_to_json.py) が公開候補を `publication` として埋め込み、`intake-request.json` から組み立て表の規則で導いた `notion_target` を持つ intake.json (公開写し) を原子的に書く。convert が exit 2 で終わったときは intake.json を書き換えず、record-finalize-gates.py を走らせずに where=convert で返す。

build か convert が 0 で終わったときだけ、続けて `../scripts/record-finalize-gates.py` が次を処理する。intake.json が v2 (`schema_version` 2.0.0) でも `publication` を持つ公開写しでもないとき (`legacy_publication` だけを持つ旧形式を含む)、または公開写しなのに隣に context.json があるときは何も検査せず、intake.json を書き換えずに終了コード 2 を返す。`legacy_publication` は以前の実行が残した写しを公開・改訂で読むためだけに残る形で、Phase 9 は作らない。

描画または公開候補の再組み立てが「同梱スキーマの不備」で exit 2 になった場合は、成果物を書き換える前に停止し、その診断を呼び出し元に返す。この場合の `retry_phase` は空欄とし、同梱スキーマを含む配布物の確認を案内する。

0. 公開写しのときだけ、`publication.markdown_sha256` を intake.md の SHA-256 と照らす。convert の後で intake.md が変わっていれば where=render で記録する。
1. 公開写しのときだけ、`interview.json` (P4) の `procedure` と `purpose.json` (P5) の `true_purpose` を intake.json の `sections` へ写す。無い・読めないときは where=input で記録する。
2. `validate-procedure-completeness.py --interview <file>` (v2 は intake.json、公開写しは interview.json) の結果を `validation.procedure_completeness` に記録し、いったん intake.json を原子的に書く (次の `quality_gate.py` はこの intake.json を読む)。現状手順の補完は行わず、`quality_gate.py --require-procedure` が現状手順と本質的課題の欠落や to-be 混入を判定する。1・2 で失敗を記録したとき (この検査自体が走らなかったときを含む) は、`quality_gate.py` の結果によらず `validation.quality_gate` を FAIL にする。
3. `cross_check.py` で `intake.md` と `intake.json` の 5 軸を照合する。
4. 確定した結果を含む JSON を検査する。v2 はプラグインの [v2 契約](../../../references/intake.schema.json) (cross-field rule を含む) と [出力スキーマ](../schemas/output.schema.json)、公開写しは出力スキーマで検査する。不適合は `validation.render` を FAIL にし、`validation.failures[]` に理由を記録して終了コード 1 を返す。

record-finalize-gates.py が書き換えるのは、v2 では `validation` だけ、公開写しでは 1 の写しと `validation` だけで、ほかの値は補わない。

終了コード 0・`validation.failures` が空・`render`/`quality_gate`/`cross_check` がすべて PASS の 3 つは必ず同時に成り立つ。どれか 1 つでも崩れたら終了コードは 1 になる。

## 差し戻し先 (retry_phase の正本)

`retry_phase` の `P1`-`P9` は intake 全体のフェーズ番号。対応する [呼び出し元のマニフェスト](../../run-skill-intake/workflow-manifest.json) の ID は `P1-kickoff`・`P2-assumption`・`P3-profile`・`P4-interview`・`P5-excavation`・`P6-options`・`P7-visualize`・`P8-summary`・`P9-finalize`。

例外として、`intake-request.json` の誤り (JSON として読めない、notion_target が object でも null でもない、page_id / page_url から page を取り出せない、二つが別のページを指す) も `P1` で返す。build と convert の両方がこれを検査する。intake-request.json は P1-kickoff ではなく、呼び出し元が Phase 1 より前 (pre-choice) に利用者の依頼文と Notion の指定を逐語で控えたもの。なのでこの `P1` は P1-kickoff を走らせ直す意味ではない。呼び出し元が利用者に Notion の指定 (`--page-url` / `--page-id` / `--database-id`) を確かめ直して intake-request.json を作り直し、Phase 9 から進め直す。intake-request.json が無いときは Notion の指定なし (notion_target が null) として扱い、FAIL にしない。

Phase 9 は当該試行を停止し、`validation.failures[].retry_phase` に復旧先を記録して FAIL を返す。collect・render・build・convert の失敗で intake.json を作れなかった場合は、失敗情報を呼び出し元へ直接返す。ヒアリング全体の進め方は呼び出し元が [失敗からの再開](../../run-skill-intake/SKILL.md#ゴールシークループ) に従って決める。

| where | 失敗の中身 | retry_phase |
|--|--|--|
| collect | context.json の経路で組み立て直すとき、組み立て表の entry の `output_file` が無い・読めない (既存の context.json は書き換えず、intake.json も作らない) | その entry の `phase` |
| render | phase 成果物の経路で render-intake-final.py が非 0 (成果物の欠け・生成元のスキーマとの不適合。intake.md も intake.json も作らない) | 描画時に返された retry_phase (P1〜P8)。描画処理自体の不調は P9 |
| render | context.json の経路で render-intake-final.py が非 0 (context.json が schema に合わない・notion_target が前回の intake.json と食い違う (改訂のとき)・template が context に無い項目を読んだ。intake.md も intake.json も作らない) | P9 (組み立てのやり直し) |
| convert | convert_md_to_json.py が exit 2 で、隣に context.json がある (経路の取り違え。intake.json は書き換えない) | P9 (context.json の経路の build からやり直す) |
| convert | convert_md_to_json.py が exit 2 で、公開候補の `markdown_sha256` か節が intake.md と合わない・公開候補が旧形式 (`legacy_context`)。intake.json は書き換えない | P9 (render からやり直す) |
| convert | convert_md_to_json.py が exit 2 で、intake-request.json を開けない・JSON として読めない、そこから notion_target を導けない、または既存の intake.json の notion_target と食い違う。intake.json は書き換えない | P1 (上の例外と同じ扱い) |
| convert | convert_md_to_json.py が exit 2 で、既存の intake.json かその notion_target が object でない、または既存の intake.json・公開候補を開けない・JSON として読めない。intake.json は書き換えない | P9 (公開候補のときは render から、既存の intake.json のときはその中身を確かめてから convert をやり直す) |
| build | build-intake-json.py が exit 1 (interview.json・purpose.json・summary.json が無い・読めない、notion_target が intake-request.json の要求と違う、derived の値が組み立て表の規則と違う、または v2 に写せない値がある。intake.json は作らない) | stderr の `[Pn]` (その値の作り手の phase。組み立ての誤りは P9) |
| render | 公開写しの `publication.markdown_sha256` が intake.md と合わない (convert の後で intake.md が変わった) | P9 (render からやり直す) |
| render | 公開写しの `publication` が、今の phase 成果物から組み直した公開候補と違う (render の後に `purpose.json`・`interview.json` などが変わった。そのまま写すと、Notion の本文は古い目的のまま引き渡しの §3 だけが新しくなる。本文に載らない `procedure` だけの変更は数えない)。組み直しが成果物の欠けや不適合で落ちたときも数える | P9 (render からやり直す)。成果物の欠けや不適合のときは、render と同じくその作り手の phase |
| input | 公開写しで interview.json が無い・読めない | P4 |
| input | 公開写しで purpose.json が無い・読めない | P5 |
| validate-procedure-completeness | 手順検査の script が走らない (exit 0/1 以外・出力なし) | P4 |
| quality_gate.procedure_gate | missing_procedure / missing_procedure_validation / to_be_contamination_detected | P4 |
| quality_gate.procedure_gate | missing_purpose | P5 |
| quality_gate (5 軸) | 出力先・情報源・共有相手・ナレッジ資産が欠落か未記入 | P4 |
| quality_gate (5 軸) | 真の課題が欠落か未記入 | P5 |
| quality_gate | user_profile の欠落 | P3 |
| quality_gate | intent_contract・detect_contradictions | P4 |
| quality_gate | そのほか | P9 |
| cross_check | md と json の 5 軸が合わない | P9 |
| intake_schema | v2 契約 (cross-field rule を含む) への不適合または検査不能 | P9 |
| output_schema | 出力スキーマへの不適合または検査不能 | P9 |
