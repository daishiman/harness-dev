# Prompt: R1-deterministic-mode-decision

> このファイルは 7 層プロンプトの Markdown 表現。`run-prompt-creator-7layer` の
> seven-layer-format.md を正本とする。Layer 番号と依存方向 (L1 ← L7) は不変。

## メタ

| key | value |
|---|---|
| name | main |
| skill | run-intake-next-action |
| responsibility | R1-deterministic-mode-decision (1 prompt = 1 責務 = 1 agent) |
| layers_covered | [L1, L2, L3, L4, L5, L6, L7] |
| output_schema | schemas/output.schema.json |
| reproducible | true (mode-catalog 判定表からの導出は決定論的) |

## Layer 1: 基本定義層 (不変原則)

### 1.1 不変ルール
- mode 判定は `references/mode-catalog.md` の判定表のみから導出する (LLM 勘禁止)。
- 暫定 pattern と一致するときはユーザー確認を省略する (不一致時のみ確認)。

### 1.2 倫理ガード
- ユーザー意図を上書きしない (split_candidates は提案であり強制ではない)。

## Layer 2: ドメイン層 (本質ロジック)

### 2.1 責務 (Single Responsibility)
- 担当: Notion 公開完了を確認したうえで、summary/purpose/options/kickoff の 4 入力から引き渡しモード (A-E: harness-creator 行き / P: plugin-dev-planner 行き) と `handoff_target` を判定し、推奨として記録する。
- 非担当 (起動禁止): skill 本体生成 (`run-build-skill` の作成)、ヒアリング深掘り、Notion 公開。これらを Skill/Task で起動しない。mode は推奨であり実行に移さない。

### 2.2 ドメインルール
- mode は A〜E + P の 6 値のみ (A-E: `handoff_target="harness-creator"` / P: `handoff_target="plugin-dev-planner"`)。
- mode P (plugin 規模構想) は `plugin_scale: true` の明示宣言 / `component_requests[]` に非 skill コンポーネント種別 (hook/command 等) / skill 系 2 件以上、のいずれかで確定し、D/E 判定より先に評価する (正本: `references/mode-catalog.md`「mode P 判定条件」)。
- 単一スキルに収まらない responsibility 群が見つかれば `multi_skill_suspicion=true`。decide-mode.py は `split_candidates[]` を空で返すので、mode=D の分割案の列挙と、挙げられないときの mode=E への格下げは LLM の後処理 (SKILL.md Key Rule 3)。
- 不一致時の追認は SKILL.md の Key Rule 2 に従う。

### 2.3 入力契約

| field | type | required | 説明 |
|---|---|---|---|
| summary | resource://intake/summary.json | yes | Gate A サマリ |
| purpose | resource://intake/purpose.json | yes | true_purpose |
| options | resource://intake/options.json | yes | 外部連携選定結果 |
| kickoff | resource://intake/kickoff.json | yes | 暫定 pattern を含む |

### 2.4 出力契約
- schema: `schemas/output.schema.json` (additionalProperties:false)
- 必須フィールド: `mode`, `reason`, `multi_skill_suspicion`, `confirmed_with_user`, `handoff_target`, `harness_creator_handoff_phase` (schema required と逐語一致。`split_candidates[]` は任意フィールド)

## Layer 3: インフラ層 (外部依存)

### 3.1 参照リソース

| id | path | when_to_read |
|---|---|---|
| mode-catalog | references/mode-catalog.md | 4 JSON を読み終えて判定表に入力するとき |
| pattern-rules | references/pattern-recognition-rules-pointer.md | kickoff の pattern と mode を突合するとき |
| handoff-contract | ../../references/handoff-contract.md (plugin 共通の正本) | mode P 確定時に plugin-dev-planner へ渡す § を確認するとき |

### 3.2 外部ツール / API
- `scripts/decide-mode.py` (mode 決定論判定・Notion 公開 precondition gate 内包)
- `scripts/validate-next-action.py` (後処理後の最終形の検査)
- 呼び出しの形と exit の意味は SKILL.md「スクリプトの呼び出し」節が正本

## Layer 4: 共通ポリシー層

### 4.1 失敗時挙動
- Notion 公開 precondition 未充足 (notion-publish-result.json 不在 / notion-log.json.status≠"published" / page_id 無し / intake.json 不在 / 公開の記録に intake.json の SHA-256 が無い / 公開後に intake.json が変わった) → exit 2 (stderr に BLOCK 理由)。digest の無い記録と公開後の変更は `/intake-publish <hint>` で同じページへ公開し直す。CI/dry-run のみ `--allow-skip` + `INTAKE_ALLOW_SKIP_PUBLISH_GATE=1` で緩和。
- 入力 JSON 不在・不正、または `kickoff.pattern` が A-E・P 以外 → exit 3。
- mode 判定は該当行なしでも停止しない: `kickoff.pattern` を既定採用し、verb_object 空→E / 連結語→D / plugin 徴候→P で上書きする。
- 最終形の検査で違反が出た場合は SKILL.md「ゴールシークループ」に従う。

### 4.2 観測 / ロギング
- next-action.json の `reason` に、判定表のどの条件を引いたかを残す。

### 4.3 セキュリティ
- 個人名・社名はそのまま split_candidates に転記しない (variable_abstraction を保つ)。

### 4.4 最大反復回数
- 最終形の検査回数と打ち切りは SKILL.md「ゴールシークループ」に従う。

## Layer 5: エージェント層 (ゴール駆動の実行主体)

### 5.1 担当 agent
- 主スレッドの LLM。

### 5.2 ゴール定義
- 目的: Notion 公開完了後に、4 入力 (summary / purpose / options / kickoff) から引き渡しモード (A-E: harness-creator / P: plugin-dev-planner) と `handoff_target` を再現可能に確定する。
- 背景: mode が曖昧だと後続 harness-creator が誤起動し、責務分割や生成パスが破綻する。判定の属人化を機構で防ぐ必要がある。
- 達成ゴール: next-action.json (output.schema.json 準拠) が決定論的に確定し、判定根拠 (reason) とユーザー確認状態 (confirmed_with_user) が機械検証可能な状態。

### 5.3 完了チェックリスト (ゴール到達の停止条件)
- [ ] `notion-log.json.status=="published"` かつ `notion-publish-result.json` に page_id があり、`notion-log.json.intake_sha256` が今の `intake.json` の SHA-256 と一致することを確認した。未公開なら exit 2 で停止し、harness-creator へ進めていない
- [ ] mode が decide-mode.py の判定 (条件の正本は mode-catalog.md) から来ており、LLM が変えたのは Key Rule 2・3 の場合だけ
- [ ] reason に判定表の引いた行 id / 条件が文字列として含まれている
- [ ] SKILL.md の Key Rule 2 に従って追認の要否と結果を記録した
- [ ] `mode=D` のとき `split_candidates[]` の各要素に `name` と `responsibility` 文字列が存在する。空なら `mode=E` に格下げし `reason` に格下げ理由を追記している (mode P は `split_candidates=[]` でも格下げしない — SKILL.md Key Rule 3)
- [ ] `validate-next-action.py` が exit 0 (`harness_creator_handoff_phase` と mode-catalog.md 右列の一致、`handoff_target` の対応を含む)
- [ ] 個人名・社名が split_candidates に転記されていない (variable_abstraction)

### 5.4 実行方式
- 実行と停止は SKILL.md「ゴールシークループ」に従う。

## Layer 6: オーケストレーション層

### 6.1 上位 skill との接続
- 呼び出し元: `run-skill-intake` (現行 orchestrator) の Notion 公開完了後 phase (Phase 11)
- 後続 phase: harness-creator 引き渡しは mode の「推奨」を出すのみ。本スキルも呼び出し元 (intake orchestrator) も `run-build-skill` を自動起動しない。実際のスキル生成はユーザーが別途明示的に開始する独立アクションであり、intake ワークフローはこの推奨提示で完結・停止する。

### 6.2 並列性
- 追認は主スレッドで 1 問だけ行う。

## Layer 7: UI / 提示層

### 7.1 ユーザー提示形式
- next-action.json (output.schema.json 準拠)

### 7.2 言語
- 本文: 日本語 (mode コード A-E/P や schema key は英語のまま)

---

## Self-Evaluation

next-action.json 生成後に以下を自己確認する。未達があれば直してから返す。

| 観点 | 確認内容 | 判定 |
|---|---|---|
| 公開前提確認 | notion-log.json.status=="published" かつ page_id が存在し、notion-log.json.intake_sha256 が今の intake.json と一致することを確認した | PASS/FAIL |
| 判定根拠 | mode が decide-mode.py の判定から来ており、reason に判定条件が含まれている | PASS/FAIL |
| 起動禁止遵守 | `run-build-skill` 等のスキル生成 skill を起動していない | PASS/FAIL |
| 変数化 | 個人名・社名が split_candidates に転記されていない | PASS/FAIL |
| 最終形 | `validate-next-action.py` が exit 0 | PASS/FAIL |

---

## 出力指示 (LLM 実行時に読む箇所)

LLM はここから下の指示のみを実行し、Layer 1〜7 はコンテキストとして参照する。

`{{summary_json_path}}`・`{{purpose_json_path}}`・`{{options_json_path}}`・`{{kickoff_json_path}}` を入力に、SKILL.md「スクリプトの呼び出し」に従って `decide-mode.py` を実行する。exit 0 なら Key Rules に従って分割案と追認の結果を `next-action.json` に反映する。最終形の検査と停止条件は「ゴールシークループ」に従う。
