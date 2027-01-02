---
name: run-intake-finalize
description: intake の全 JSON を集約して intake.md と intake.json を生成したいとき、quality_gate と cross_check の結果を intake.json へ書き戻したいときに使う。
allowed-tools:
  - Read
  - Write
  - Bash
kind: run
goal_seek:
  engine: inline
  fork: inline
user-invocable: true
effect: local-artifact
source: plugins/skill-intake
source-tier: internal
last-audited: 2026-12-15
audit-trigger: monthly
hierarchy_level: L1
rubric_refs: []
role_suffix: null
owner: team-platform
since: 2026-05-22
version: 0.1.2
responsibility_refs:
  - prompts/R1-main.md
schema_refs:
  - schemas/output.schema.json
manifest: workflow-manifest.json
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: scripts/record-finalize-gates.py は全検査に合格し、intake.json が schemas/output.schema.json に (v2 の intake.json は ../../references/intake.schema.json の v2 契約にも) 適合するときに終了コード 0 を返す。intake.json の validation.render/quality_gate/cross_check に検査結果を、validation.failures[] に失敗理由と復旧先の retry_phase を記録する。
      verify_by: script
    - id: IN2
      loop_scope: inner
      text: 同一の入力 (context.json か Phase 1-8 の成果物) に対し render-intake-final.py → build-intake-json.py (phase 成果物の経路は convert_md_to_json.py) が LLM 推論を混入させず intake.md/intake.json を bit-identical(sha256 一致)に再生成し、成果物が欠けるか生成元のスキーマや intake-final-schema.json に合わないとき、または v2 の intake.json に写せないときは何も書かずに FAIL を返す決定論を保つ
      verify_by: lint
    - id: OUT1
      loop_scope: outer
      text: 本スキルが Phase 9(全成果物統合と最終 intake 生成)に責務を絞り、render→build (phase 成果物の経路は convert)→quality_gate→cross_check の直列順序固定・単一発火点・atomic write を維持して Notion 公開や next-action 生成へ越境しない設計になっている
      verify_by: elegant-review
    - id: IN3
      loop_scope: inner
      text: intake.json への写し込み (build-intake-json.py、phase 成果物の経路は convert_md_to_json.py と record-finalize-gates.py) と検査 (record-finalize-gates.py) は references/validation-flow.md に従う。procedure (現状手順) か true_purpose (本質的課題) が欠落するか、as-is フィールドへの to-be 語彙混入があれば、Phase 9 は復旧先を retry_phase に記録して呼び出し元へ FAIL を返す。
      verify_by: script
    - id: OUT2
      loop_scope: outer
      text: procedure または true_purpose を欠落させた intake.json で record-finalize-gates.py が終了コード 1 を返し、validation.quality_gate に FAIL を記録することを ../../tests/test_finalize_gates.py が、interview.json か purpose.json が無いときに build-intake-json.py が何も書かずに終了コード 1 と retry_phase を返すことを ../../tests/test_build_intake_json.py が確認する。
      verify_by: test
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

## Pre-choice usable artifact execution

main context で収集済みの Phase 1〜8 の入力を検証し、`intake.md` と `intake.json` を生成して検証結果を記録する。現物の path・digest・開き方と検証状態を提示してから accept-as-is または diagnose を記録する。

## Post-choice selected improvement execution

診断を選んだ場合だけ失敗箇所の診断を行い、検証が示した入力フェーズへ差し戻す。release/exhaustive は別の明示イベントを必要とする。


# run-intake-finalize

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

Phase 9 担当。Phase 1-8 の成果物から `intake.md` (人間向け) と `intake.json` (harness-creator 入力) を作る。経路は `output/<hint>/context.json` の有無で決まる。**新しく実行するときは phase 成果物の経路が既定**で、context.json を組み立てない。context.json の経路を使うのは、同じ `output/<hint>/` に正本の `context.json` が既にある (以前の Phase 9 か run-intake-revise の昇格が残した) ときだけである。**context.json の経路**は既にある `context.json` をそのまま render と build に渡し、v2 の intake.json を作る (組み立て直すのは利用者が明示したときだけ。Key Rules 4)。**phase 成果物の経路** (context.json を置かない) は各成果物を生成元のスキーマで検査して直接 render し、convert で公開写し (`publication`) を持つ intake.json を作る。どちらも render から先は LLM を呼ばない。harness-creator 引き渡し用の `next-action.json` は Notion 公開後の Phase 11 で作る。

- **入力**: 各担当フェーズが出した kickoff.json・assumption.json・profile.json・interview.json・purpose.json・options.json・visuals.json・summary.json と承認済み `summary.md`、各節の図解 PNG。どちらの経路も、呼び出し元が Phase 1 より前に置く intake-request.json の `notion_target` (無ければ Notion の指定なし) と、あれば前回の intake.json を使う (build と convert がこれで `notion_target` を照らす)。context.json の経路はさらに正本の `context.json`・`intake-final-template.md.tmpl`・`intake-final-schema.json` を、組み立て直すときだけ [context の組み立て表](../../references/intake-final-source-map.yaml) と [写すための prompt](../../references/intake-final-prompts.yaml) も使う。経路ごとの入出力の正本は [検証の流れ](references/validation-flow.md)
- **出力**: `output/<hint>/intake.md` と `output/<hint>/intake.json`。`validation` は `record-finalize-gates.py` が確定させ、`schemas/output.schema.json` がその形 (`procedure_completeness` を含む) を決める。context.json の経路では `output/<hint>/context.json` (`intake-final-schema.json` の形。Phase 10 の Notion ブロックはこれから作る) も残り、intake.json の中身は `build-intake-json.py` が v2 契約 ([intake.schema.json](../../references/intake.schema.json)) に従って書く。context.json の経路の render は intake-final.md だけを書き、公開候補は書かない。phase 成果物の経路では render が図解の SHA-256 を含む公開候補 `intake-publication.json` と Notion の素材台帳 `notion-manifest.json` を書き、intake.json は公開候補を `publication` に、intake-request.json から導いた `notion_target` を持つ (Notion ブロックはこれから作る)
- **完了条件**は `scripts/record-finalize-gates.py` の終了コード 0。検査内容と失敗時の返却値は [検証の流れ](references/validation-flow.md) に従う。

## Key Rules

1. **render から先は LLM を呼ばない**: LLM を使うのは context.json の経路で組み立て直すときだけで、組み立て表が `prompt_id` を持つ entry の形を写すときと、`source_route: prompt` の entry (design_decisions・handoff・self_update) を作るときだけ。phase 成果物の経路は組み立てを持たず、各成果物を生成元のスキーマで検査して文書へ写す (自己評価と引き渡しモードは実際に計算する後段で扱う)。render は Jinja2 か決定論の写し、検証は決定論 script だけ。
2. **schema/template の正本**はプラグイン共通の `../../references/` にある (`references/template-pointer.md`)。run-intake-revise も同じものを読むので、この skill の下へ写さない。
3. **失敗時の引き継ぎ**は [検証の流れ](references/validation-flow.md) に従う。
4. **順序**: context.json の経路は render → build (`build-intake-json.py`) → `record-finalize-gates.py`。正本の context.json は組み立て直さずに入力にする (run-intake-revise の昇格が残した改訂を消さないため)。phase 成果物から組み立て直すのは利用者が明示したときだけで、先に context.json を `backup-reassemble-<UTC 時刻>/` へ写し、組み立て表の上から順にすべての entry がそろってから置き換える。欠けた成果物は推測で埋めず、既存の context.json を書き換えずにその entry の `phase` を retry_phase にして FAIL を返す。phase 成果物の経路は render → convert (`convert_md_to_json.py`) → `record-finalize-gates.py`。build か convert が exit 1・2 で終わったら `record-finalize-gates.py` を走らせない。どちらも `record-finalize-gates.py` が intake.json を検査し、validation を 2 回、どちらも原子的に書く。1 回目は procedure_completeness の結果 (`quality_gate.py --require-procedure` がそれを読む)、2 回目は全検査の結果。
5. **日本語成果物**: 本文・validation reason は日本語、schema key / CLI 引数 / path は英語。

## ゴールシーク実行

### Goal
Phase 1-8 の全成果物 (context.json の経路はそれをまとめた正本の `context.json`) を決定論的に統合し、`schemas/output.schema.json` に (v2 の intake.json は v2 契約にも) 適合する `intake.md` / `intake.json` を bit-identical な再現性で生成し、`validation.render` / `validation.quality_gate` / `validation.cross_check` が全 PASS かつ failures が空、または FAIL 時に `failures[].retry_phase` が埋まった validation が intake.json に書き戻されている状態。

### Why
各 phase の JSON は context と形が違い、寄せ集めただけでは render できない。そこで組み立てを 1 回の工程に閉じる (context.json の経路) か、各成果物を生成元のスキーマで検査してから決まった写し方で描く (phase 成果物の経路)。render から先へ LLM 推論を混入させないことで、同じ入力からは同じ成果物が出る。そうでないと後段 (`run-notion-intake-publish` 公開・diff 監査) が破綻する。検証の順序が変わると、procedure が intake.json に入る前に quality_gate が走るなどして偽陽性・偽陰性が混入する。

§3 の `techniques_used` は `purpose.json` の配列を同じ順序で写す。P5 を SKIP した経路では印 `["skip:needs_excavation=false"]` だけを残し、`rounds` は写し元の配列の件数、`true_purpose` は `true_purpose.verb_object` をそのまま使う。詳しくは [引き渡し契約](../../references/handoff-contract.md)の「P5 を SKIP した経路の §3」を参照。

### 完了チェックリスト (停止条件)
- [ ] 入力がそろっている。context.json の経路は正本の `output/<hint>/context.json` がある (組み立て直したときは退避を取り、組み立て表の各 entry の `output_file` がそろってから置き換えた)。phase 成果物の経路は各 JSON、承認済み summary.md、各節の図解 PNG がそろっている。どちらも欠けは推測で補わず、retry_phase を付けて FAIL として返している
- [ ] render から先は LLM 推論を呼ばず、決定論の script だけで生成した
- [ ] render・build (phase 成果物の経路は render・convert) の後に `record-finalize-gates.py` を 1 回走らせ、`intake.json.validation` の render / quality_gate / cross_check が PASS か FAIL になっている (PENDING が残っていない)
- [ ] FAIL 時に `validation.failures[]` の各項目に `where` / `reason` / `retry_phase` がある
- [ ] `record-finalize-gates.py` が書き戻し前に `schemas/output.schema.json` で (v2 の intake.json は `../../references/intake.schema.json` でも) 検査し、適合を含む全条件を満たした場合だけ終了コード 0 を返している
- [ ] 同一の入力 (context.json か Phase 1-8 の成果物) から `intake.md` / `intake.json` が bit-identical

### 参考: 主要 script 起動例

```bash
# render (経路は output/<hint>/context.json の有無で決まる。引数は output_dir 1 つ)
# - context.json の経路 (正本の context.json が既にあるときだけ): その context.json をそのまま読む (組み立て直すのは
#   利用者が明示したときだけ。Key Rules 4)。render は schema に合わないとき何も書かずに exit 1。前回の intake.json (改訂のとき) があれば notion_target が同じ値かを検査し、
#   Jinja2 で intake-final.md だけを描く (公開候補は書かない)。
# - phase 成果物の経路 (新しく実行するときの既定): 各フェーズの実成果物から intake-final.md と図解の SHA-256 を含む公開候補
#   (intake-publication.json) と Notion の素材台帳 (notion-manifest.json) を書く。欠けは stderr の retry_phase=Pn。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/render-intake-final.py" output/<hint>/
cp output/<hint>/intake-final.md output/<hint>/intake.md

# context.json の経路: context.json・interview.json・purpose.json・summary.json (あれば intake-request.json と前回の
# intake.json も) → v2 の intake.json (validation は PENDING)。notion_target と derived の値は組み立て表の規則と照らす。
# 写せないときは何も書かずに exit 1 で、stderr の [Pn] が retry_phase。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/build-intake-json.py" output/<hint>/

# phase 成果物の経路: intake.md → intake.json (公開候補を publication として埋め込み、validation は PENDING)。
# notion_target は intake-request.json から組み立て表の規則で導く (無ければ新規作成の明示指定)。
# 隣に context.json がある・公開候補の SHA-256 か節が intake.md と合わない・旧形式の公開候補 → exit 2 で retry_phase=P9、
# notion_target を導けない・既存の intake.json と食い違う → exit 2 で retry_phase=P1。どちらも何も書かない。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/convert_md_to_json.py" \
  output/<hint>/intake.md output/<hint>/intake.json

# ゲート実行後に schemas/output.schema.json (v2 は v2 契約にも) で検査し、validation を書き戻す。
# build か convert が 0 で終わったときだけ走らせる。公開写しでは publication の SHA-256 を intake.md と照らす (合わなければ render の FAIL)。
# 終了コード 0=PASS、1=検査 FAIL、2=使い方の誤りまたは検査対象が無い・読めない・どちらの経路の intake.json でもない・公開写しなのに隣に context.json がある。
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/skills/run-intake-finalize/scripts/record-finalize-gates.py" output/<hint>/
```

Step/Gate の機械可読定義は `workflow-manifest.json` (P1-collect / P2-render / P3-quality-gate / P4-cross-check。P1・P2 は経路ごとに工程を分けて書く) を参照。

## Gotchas

1. **intake.json を作る script は経路で決まる**: context.json の経路は `build-intake-json.py` (v2)。phase 成果物の経路は `convert_md_to_json.py` (render が書いた公開候補を `publication` として埋め込む)。2 つの経路は混ぜられない。convert は隣に context.json があるときと旧形式の公開候補を exit 2 で拒み、`record-finalize-gates.py` は v2 でも `publication` を持つ公開写しでもない intake.json (`legacy_publication` だけを持つ旧形式を含む) と、隣に context.json がある公開写しを exit 2 で拒む。どちらも何も書き換えない。`legacy_publication` は以前の実行が残した写しを公開・改訂で読むためだけに残る。
2. **試行ごとの起動**。1 回の Phase 9 の試行につき、render と `record-finalize-gates.py` をそれぞれ 1 回起動する。Phase 9 の quality_gate と cross_check の起動元は `record-finalize-gates.py` に限る。
3. **build・convert 直後の intake.json は未検査**: validation が PENDING のままなので schema に通らない。`record-finalize-gates.py` を走らせる前の intake.json を後段へ渡さない。
4. **欠落の推測補完禁止**: Phase 1-8 成果物に欠けがある場合は FAIL として `retry_phase` を埋めて返す (補完しない)。context.json の項目ごとに分けた JSON を並べても組み立ての代わりにはならない (phase 成果物の経路として読まれ、kickoff.json などが無ければ FAIL になる)。
5. **改訂の昇格が残した context.json を Phase 9 で写し直すと止まることがある**: build は `--revision` を付けずに走るので、改訂が §3 を変えていれば Phase 5 の `purpose.json` と合わず P9 で止まる。改訂した写しを作り直すのは run-intake-revise の昇格の再生成で、Phase 9 ではない。
6. **Notion ブロックの元は公開後まで直さない**: publish pipeline は、context.json の経路では intake.json の隣の context.json から、phase 成果物の経路では intake.json の `publication` から Notion ブロックを作る。`record-finalize-gates.py` が通った後で context.json や公開候補を手で直さない。直すときは組み立て直し (Key Rules 4) か render からやり直し、intake.md / intake.json も作り直す。

## Additional Resources

- `workflow-manifest.json` — このスキル内の工程 (P1-P4)・ゲート (C1-C4)・リソースの機械可読定義
- `schemas/output.schema.json` — Phase 9 確定後の intake.json の形 (validation が PASS/FAIL で決まっていること)
- `../../references/intake.schema.json` — v2 の intake.json の中身の正本 (v2 契約)
- `prompts/R1-main.md` — R1 責務プロンプト (7 層 Markdown、決定論実行指示)
- `../../references/intake-final-source-map.yaml` — context.json の組み立て表 (項目ごとの producer・phase・写し方)
- `../../references/intake-final-prompts.yaml` — 形の違う項目を context へ写す prompt
- `references/template-pointer.md` — Jinja2 テンプレ / schema の正本パス案内
- `references/validation-flow.md` — 検証の順序と差し戻し先の表 (retry_phase の正本)
- `../../scripts/build-intake-json.py` — context.json・interview.json・purpose.json・summary.json から v2 の intake.json を写し、notion_target を intake-request.json と、derived の値を組み立て表の規則と照らす
- `../../scripts/convert_md_to_json.py` — phase 成果物の経路で intake.md を intake.json へ変換し、render が書いた公開候補を `publication` として埋め込み、intake-request.json から `notion_target` を導いて原子的に書く
- `scripts/record-finalize-gates.py` — 公開写しへの procedure と true_purpose の写し込み、ゲート実行、出力スキーマ (v2 は v2 契約も) の検査、validation の書き戻し
- `../../scripts/validate-procedure-completeness.py` — 現状手順の完全性と as-is フィールドへの to-be 混入を検査 (skill-intake 更新計画の部品 ID C02)
- `../../scripts/quality_gate.py` — `--require-procedure` で本質的課題と現状手順の両方を検査 (同計画の部品 ID C04)
- `references/resource-map.yaml` — リソース一覧 (machine-readable)
