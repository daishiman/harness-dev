---
name: harness-creator-spec-reflection
description: harness-creator 仕様の反映トレーサビリティ・マトリクス全46行(ID/仕様/絶対パス/何を強制/焼き先)を読む。R3 携帯基準と R4 検証(完全性証明)の正本。
kind: reference
owner: team-platform
since: 2026-06-29
source-tier: internal
---

# harness-creator 仕様 反映トレーサビリティ・マトリクス (§14 / 完全性の証明)

> 下記インベントリの**全 46 行** (指示インベントリ 43 行 + F8 install-portability + B4/B5 feedback-Notion 連携の追加 3 行) を収録 (漏れ 0)。`焼き先` = どのフェーズ / **inventory component エントリ** (旧 component frontmatter) / **index plugin_meta** (plugin 階層) に焼くか。パスは harness repo root 相対 (= 絶対)。位置/閾値を確認できない箇所は `未確認` を明示 (省略しない)。焼き先の P4/P6/P8 等は開発ライフサイクルの粗い段階名で、phase-lifecycle.md §8 の 13 フェーズ (P01-P13) へ写像される。

## カテゴリ1: 評価基準

| ID | harness-creator 仕様 | 絶対パス | 何を強制 | 焼き先 |
|---|---|---|---|---|
| A1 | 4 条件正本 | `plugins/harness-creator/skills/run-build-skill/references/4-conditions.json` | C1 矛盾(contradiction_edges==0,critical) C2 漏れ(missing==0,high) C3 整合(diff==0,critical) C4 依存(cycles==0 AND dangling_refs==0,high)・ALL PASS・loop_limit=3・未達 escalate | P8 完了条件 + inventory component エントリ |
| A2 | 独立した完了検査 | `plugins/harness-creator/skills/run-build-skill/SKILL.md` | 現物と利用者の完了条件を読み取り専用の独立した文脈で照合し、未達と証拠を返す | P8 |
| A3 | 完了検査の判定形式 | `plugins/harness-creator/skills/run-build-skill/schemas/initial-draft-review.schema.json` | 完成物の判定を条件・所見と結びつける | P8 出力形式 |
| A4 | 実走と起動の上限 | `plugins/harness-creator/skills/run-build-skill/references/convergence-policy.json` | loop_bounds の周回上限と run_model_action_budget の実行ID単位の起動上限を使用。上限到達時は残件を記録して human_review へ渡す | P8 + §13-4 |
| A5 | 機械採点の構成 | `plugins/harness-creator/skills/run-build-skill/references/rubric.json` | L2 は L0 にない PG-001・PG-002・BND-001・REG-001 を定義。実物の機械採点は render-findings-score.py を使う | P6 評価基準 |
| A6 | L0 rubric (正本) | `plugins/harness-creator/skills/ref-skill-design-rubric/references/rubric.json` | (layer:L0 v1.3.0) FM-001..005(frontmatter) BD-001..004(body: Purpose&Output Contract/Gotchas/行数≤300/BD-004=description発動条件↔body手順の1:1整合 LLM judge) NM-001..003(naming dir==name) PD-001..002(本文≤100行→references) RG-001(rubric_hash 埋込) + 横断 AG/HK/CM/PC/PR/WF/KL 系・per-rule severity 閾値=未確認。**旧記載の PG/BND/REG 系 rule は L0 でなく L2 評価器固有 delta (→A5)** | P6/P7 |
| A7 | assign-plugin-package-evaluator | `plugins/harness-creator/skills/assign-plugin-package-evaluator/` | PKG-002..008(plugin.json/namespace/skill frontmatter/agent↔subagent_refs/hook↔実体/script 実在+shebang+x/settings INV-1..12)・skill-only は 003/005/006/007/008 N/A | P7 |
| A8 | lint-content-review.py | `scripts/lint-content-review.py` | SKILL.md 変更 skill に elegance-verdict.json+rubric-verdict.json が PASS・skill_md_sha256 一致(stale 検出)・feedback_loop 構造・criteria_evaluated が frontmatter criteria 全件突合・dogfooding 除外なし・exit1 ブロック | P6/P8 |
| A9 | content-review-protocol | `plugins/harness-creator/skills/run-build-skill/references/content-review-protocol.md` | 機械層(CI/lint)と LLM 層分離・Inner/Outer・Stop hook block 差し戻し・max_iter=3 超過 INCOMPLETE | P6/P8 |
| A10 | run-skill-rubric-governance | `plugins/harness-creator/skills/run-skill-rubric-governance/` | rubric 変更は Runbook 経由のみ・semver(minor 緩和/major 厳格)・猶予 major≥14d/minor≥7d・違反率 0.20×3release・承認ボード 4 ロール・bootstrap 最小 20 件 | P7 |
| A11 | assign-prompt-design-evaluator | `plugins/prompt-creator/skills/assign-prompt-design-evaluator/` | C1 Layer 整合 C2 依存方向 L7→L1 単方向 C3 再現性 C4 Self-Eval・4 パス Pass0-4・high1 件で全体 FAIL・fork 必須・空 findings 禁止 | P3/P4(prompt 層保有時) |

## カテゴリ2: 評価基準の量産先伝播

| ID | 仕様 | 絶対パス | 何を強制 | 焼き先 |
|---|---|---|---|---|
| B1 | feedback_contract_ssot.py(+vendoring) | `plugins/harness-creator/scripts/feedback_contract_ssot.py` | CRITERIA_ID_RE=`^(IN\|OUT\|C)[0-9]+$`・verify_by∈{lint,test,script,evaluator,elegant-review,live-trial,human,verification-obligation}・loop_scope∈{inner,outer}各≥1・必須キー(id,loop_scope,text,verify_by)・FEEDBACK_LOOP_KINDS={run,wrap,delegate}・FEEDBACK_SKIP_KINDS={ref,assign}・frontmatter スカラは行末インラインコメントを除去して解釈 (PyYAML 有無で値が食い違わないこと)・Codex 単体 cache 配布向け `run-skill-feedback` は symlink ではなく byte-identical 物理コピーとし、repo-wide lint/eval の重複除外は「同名の非正本ツリーが相対パス・エントリ種類・バイト列・symlink 先を含む content SHA-256 で正本と完全一致」する場合のみ (正本自身・改変コピー・別名 skill は評価対象。手元で生成される `__pycache__`・`*.pyc`・`*.pyo`・`.DS_Store` は digest から除外し、除外後に中身が残らないディレクトリは hash に含めない。読めない entry があれば digest は None)・3 者ミラー解消 | P6 + inventory component エントリ |
| B2 | lint-feedback-contract.py | `scripts/lint-feedback-contract.py` | kind∈{run,wrap,delegate} の frontmatter に criteria 必須・SSOT 制約満たす・CI/pre-push fail-closed・skip_reason で N/A・フォールバック既定残存 WARN | P6 完了条件(verify) |
| B3 | 生成物の評価条件 | `plugins/harness-creator/skills/run-build-skill/schemas/capability-spec.schema.json` | 完了条件を spec に持たせ、作成物の feedback_contract に渡す。公開時は所有する検査を適用する | P4/P6 |
| B4 | notion_config.py (per-project Notion DB 解決 SSOT) | `plugins/harness-creator/scripts/notion_config.py` | DB キー (論理名)=plan 宣言 / DB ID (具体値)=config 供給の二層分離・config は多段フォールバック解決 (env `NOTION_CONFIG_PATH` → repo-root `.notion-config.json` (gitignore) → plugin-root → 焼き込み `notion-config.fixed.json`。単独 install でも repo-root 非依存)・plugin-root アンカー自体も多段解決 (`plugin_root()`: env `HC_ROOT` → env `CLAUDE_PLUGIN_ROOT` → `__file__` の manifest 祖先（manifest 不在の旧配置だけ親の親へ戻る）。env 値が指すディレクトリと `__file__` の各祖先は、同じ `_manifest_name()` で `.claude-plugin/plugin.json` → `.codex-plugin/plugin.json` → `.antigravity-plugin/plugin.json` の順に調べ、最初に取得できた空でない `name` を使う。自 plugin 名を祖先探索で同定できた場合は env 側の名前と照合し、**別 plugin を指すと確認できた env 候補だけ拒否**して次段へ落とす。自 plugin 名を同定できなければ env 候補を使わず祖先探索へ進む。`.claude` 平置き projection の借用先で env が他 plugin を指す環境でも誤読しない)・require_or_skip fail-closed・import 時の bytecode 書込抑制を追加（設定/DB解決の契約は不変更）・解決ロジックは名前参照のみ (planner 側で再実装/複製禁止) | inventory `plugin_level_surfaces.notion_config` + index `plugin_meta.feedback_deploy.notion_sink.resolution` |
| B5 | improvement-request.schema.json (改善要望 受け皿DB) | `installers/doc/notion-schema/improvement-request.schema.json` | 量産先 feedback (run-skill-feedback→`notion-submit-improvement.py`) の Notion 受け皿 DB スキーマ・schema はパス参照で複製しない・feedback_deploy enabled 時に schema_ref 必須 | index `plugin_meta.feedback_deploy.notion_sink.schema_ref` |

## カテゴリ3: テスト / TDD / カバレッジ

| ID | 仕様 | 絶対パス | 何を強制 | 焼き先 |
|---|---|---|---|---|
| C1 | harness-coverage-spec | `installers/doc/harness-coverage-spec.md` | 6 種別(scripts/skills/agents/commands/hooks/docs)×二軸(mechanical/llm_eval)=12 軸各≥80%・kind 別パス(ref→source-traceability+ref-review / assign→evaluator verdict / loop→criteria 検証 test+content-review verdict)・水増し厳禁 | P6 |
| C2 | validate-harness-coverage.py | `scripts/validate-harness-coverage.py` | 12 セル全 met 時のみ spec_met=true・`--gate` exit1・新規 loop-kind は `make coverage-gate` で <80% exit1(ratchet) | P6 完了条件 |
| C3 | pytest 計測規約 | `sitecustomize.py` / `tests/test_scripts_smoke.py`(`.coveragerc`=**未確認**: harness-spec 記載だが repo root に未配置) | subprocess 行カバレッジ=pytest-cov+(parallel coverage 設定)+sitecustomize+COVERAGE_PROCESS_START・smoke import・非コード artifact は `eval-log/coverage/<type>/<key>.json`(実産物のみ)・network/secret は monkeypatch | P6 |
| C4 | run-build-skill 完了チェックリスト | `plugins/harness-creator/skills/run-build-skill/SKILL.md` | 同梱 scripts は tests/ に機能テスト+行カバレッジ≥80%・R1 に coverage 携帯必須・TDD(Red→Green)=未達チェックリスト項目→goal-seek で埋める→lint/test/verdict exit0/PASS | P4/P6 |

## カテゴリ4: ゴールシーク / 目的ドリブン

| ID | 仕様 | 絶対パス | 何を強制 | 焼き先 |
|---|---|---|---|---|
| D1 | goal-seek-paradigm | `plugins/harness-creator/skills/run-skill-feedback/references/goal-seek-paradigm.md` | 周回を宣言した run/wrap/delegate は固定手順を持たない。assign は採点一回で終え、runtime loop を配線しない・「## ゴールシーク実行」4 ブロック(ゴール 1 文+目的背景+二値チェックリスト+ループ)・AI 最尤ゴール推定・6 ステップ既定 5 周・engine/fork 既定 inline (必要性明示時だけ task-graph/SubAgent/Agent Team)・達成判定=fresh agent PASS/FAIL(score 禁止・original_goal 正本)・内外ループ分類は harness-creator 正本への owner-qualified URL を参照（配布先の同名ローカル資料へ解決しない） | P1 + 横断 |
| D2 | 中間成果物アンカー schema | `plugins/harness-creator/skills/run-build-skill/schemas/goal-seek-loop.schema.json` | 各周回末に `eval-log/<skill>-intermediate.jsonl` へ 5 要素(original_goal 不変 SHA256/current_goal_snapshot/delta/merged_directive/drift_signal 6 値)・次周回 Step2 必須入力・改竄検知停止 | 横断(§13-3) |
| D3 | 既存の goal-spec | `plugins/harness-creator/skills/run-build-skill/schemas/goal-spec.schema.json` | 目的・背景・ゴール・観測可能な完了条件を保持する | P1(§13-1) |
| D4 | 反復実行の条件 | `plugins/harness-creator/skills/run-skill-feedback/references/goal-seek-paradigm.md` | 作業条件と上限から必要な周回だけを選び、開始時点と中間成果物を保持する | 横断 |
| D5 | ゴールシーク配線の検査 | `plugins/harness-creator/skills/run-build-skill/scripts/lint-goal-seek.py` | 配線を持つ既存スキルの実行条件と記録を照合する。CI で既存の ratchet を使う | P4/P5 |
| D6 | feedback-loop-deployment | `plugins/harness-creator/skills/run-build-skill/references/feedback-loop-deployment.md` | Stop hook decision:block で評価差し戻し・proposer≠approver・量産先に run-skill-feedback 実体配備(symlink 禁止)・lint-feedback-protocol.py --strict R1-R7・harness-creator 除外 | P8(§13-5) |

## カテゴリ5: 構造仕様 / 入力契約

| ID | 仕様 | 絶対パス | 何を強制 | 焼き先 |
|---|---|---|---|---|
| E1 | skill-brief.schema | `plugins/harness-creator/skills/run-build-skill/schemas/skill-brief.schema.json` | 共通必須 4 項目。通常の計画では `origin_heading` が無い場合の 10 項目も必須。移行では `origin_heading` を持ち、節の出典・責任者・判断理由と利用者の完了条件を要求する・optional `goal_seek` (engine/fork 省略時は inline、task-graph/SubAgent/Agent Team は必要性明示時のみ)・optional `user_request_verbatim` (利用者の初回依頼原文。初稿診断が当初目的の正本として evaluator へ渡す)・skill_name pattern `^(ref\|run\|wrap\|assign\|delegate)-…$` max60・trigger_conditions 2-3 各≤80・boundary≤200・allOf(wrap→base_skill / delegate→delegate_agent / L2→rubric_refs≥1 / run・wrap・assign・delegate→goal+purpose_background+checklist / prefix 指定時→kind=prefix (const 一致) / 通常の run・assign→responsibilities≥1 かつ prompt_required:true / skill_name が `assign-` で始まらない brief→`pair` を持たない (`$defs.pair_for_assign`)。移行 (`origin_heading` あり) だけの条件は schema の allOf が正本) | P4 inventory component エントリ (§3 は planner 内に節を持たない外部=`source` 設計書 `installers/doc/ClaudeCodeスキルの設計書/` の章番号) |
| E2 | SKILL.md 構造仕様 | `plugins/harness-creator/skills/run-build-skill/SKILL.md`(+ governance-lint) | 本文≤300 行(P0-2)目安 170・description 発動条件のみ trigger2-3・dir 名==frontmatter.name・commonCore(name/description/kind/version/owner)・Python 標準ライブラリ正本(.sh/.js 新規禁止)・update 差分のみ・具体値直書き禁止({{PROJECT_ROOT}})・配置非依存($CLAUDE_PLUGIN_ROOT) | P4/P5 |
| E3 | 作成の入口 | `plugins/harness-creator/skills/run-build-skill/SKILL.md` | 仕様が確定してから生成し、実体と完了条件を照合する | P4 |
| E4 | 公開と書込の境界 | `plugins/harness-creator/skills/run-build-skill/workflow-manifest.json` | 入力・承認を確認してから生成または公開する。完成物の独立検査と聞き取りを記録する | P4/P8 |
| E5 | prompt-placement-convention + lint | `plugins/harness-creator/skills/run-build-skill/references/prompt-placement-convention.md` / `plugins/harness-creator/skills/run-build-skill/scripts/lint-prompt-placement.py` | prompts/<R-id>.md 正本・agents/<role>.md 薄いアダプタ+responsibility anchor・逆転禁止 exit1・ファイル名 regex・run/assign は prompts 必須・no-split threshold(第二消費者/機械検証/280 行超) | P3/P4 |
| E6 | prompt-creator 7 層 | `plugins/prompt-creator/skills/run-prompt-creator-7layer/references/seven-layer-markdown-template.md` | L1 基本定義→L2 ドメイン→L3 インフラ→L4 共通ポリシー→L5 エージェント(ゴール+完了チェックリスト 5-8+固定手順なし)→L6 オーケスト→L7 UI・依存方向 L7→L1 単方向・1 ファイル 1 責務 1agent・.md 既定 | P3/P4 prompt 設計。run-build-skill の生成でプロンプトを作るときに利用 |

## カテゴリ6: ガバナンス / 配布 / 完全性

| ID | 仕様 | 絶対パス | 何を強制 | 焼き先 |
|---|---|---|---|---|
| F1 | P0 lint 8 本 | `plugins/skill-governance-lint/scripts/{lint-skill-name,lint-skill-description,lint-skill-tree,validate-frontmatter,lint-dependency-direction,lint-skill-dep-step7,lint-forbidden-deps,lint-manifest-contents}.py` | 全 exit0・TODO/未展開{{}}/英語仮文なし | P5 |
| F2 | validate-build-trace.py | `plugins/harness-creator/skills/run-build-skill/scripts/validate-build-trace.py` | source_docs/build_flow_coverage/doc_coverage/layer_decisions/reproducibility_gates の空欄拒否・prompt 配置 regex 照合・responsibility.id 集合==prompts ファイル名集合・--self-test | P5/P6 |
| F3 | validate-plugin-completeness.py | `scripts/validate-plugin-completeness.py` | MK-001..004(marketplace 登録/source 実在/basename 一致/distributable:false 登録残存) BD-001/002(bundle 登録)・distributable:false=実体保持非登録(未宣言 True)・NEVER_DISTRIBUTE=frozenset({harness-creator,prompt-creator,plugin-dev-planner}) denylist fail-closed・--fix append-only | P7 |
| F4 | bundles.json + marketplace.json | `.claude-plugin/bundles.json` / `.claude-plugin/marketplace.json` | bundles=harness-full(12 plugin)/harness-intake・marketplace plugins[]・harness-creator/prompt-creator 両方未掲載・install-bundle が cross-plugin 一括 install | P7 |
| F5 | PKG 契約(ref-pkg-contract) | `plugins/harness-creator/skills/ref-pkg-contract/` / `plugins/harness-creator/skills/run-plugin-package-check/scripts/validate-plugin-permissions.py` | PKG-001(公式 CLI ラッパー) 002-008(静的検査 7) 009(外部参照) 010-015(smoke/permission/runtime)・run-plugin-package-check に smoke-install/uninstall/upgrade+permissions | P7 |
| F6 | governance-check.yml(CI strict) | `.github/workflows/governance-check.yml` / `scripts/run-ci-checks.sh` | lint-script-naming/skill-description/dependency-direction/feedback-protocol --strict/content-review --all/feedback-contract --all/notion-relations/external-refs/plugin-completeness/ssot-duplication --strict/goal-seek --self-test/skill-completeness/frontmatter/plugin-lint-coverage/knowledge-loop・ローカル run-ci-checks.sh は **pytest 非包含**(push 前 pytest 直接実行要) | P5/P7 |
| F7 | lint-ssot-duplication.py | `plugins/harness-creator/skills/run-build-skill/scripts/lint-ssot-duplication.py` | DUP-SCHEMA-ID(exit1)/REDIRECT-FAT-BODY/DUP-REQUIRED-SET/DUP-PASSAGE(smell=warn,--strict fail)・両方残し禁止=上書き一本化 | P5/全体(SSOT) |
| F8 | install-portability | (焼き先=inventory component.placement_scope + plugin_meta) | plugin-root 共有 script は placement_scope=plugin-root で plugins/<slug>/scripts/ へ hoist・≥2 skill consumer の script は plugin-root 強制(check-runtime-portability)・cross-plugin SSOT は vendoring byte一致 or self-derive fail-soft(先行 project_skill_intake_standalone / project_harness_creator_install_portability の lint-runtime-portability)・build_target は plugin 内自己完結($CLAUDE_PLUGIN_ROOT)・4 製品配布 (正本 `plugins/harness-creator/references/antigravity-packaging.md`): Claude Code・Codex・Grok は `sync-plugin-platforms.py` の 1 段目 (Grok は `.claude-plugin/` をそのまま読む)、Antigravity は 2 段目 `--antigravity` で `.build/` へ生成し、command・hook・sub-agent・MCP の Antigravity 版が `.antigravity-plugin/` に無ければ exit 3 で Antigravity だけ blocked (1 段目は取り消さない)。plan は `plugin_meta.install.platforms` と P13 条項 (`specfm.install_release_obligations`) に焼き、CLI の無い製品は未実施と理由を残す | P5/P7/P13 |

## 補章: 漏れ検査 6 項目

| ID | 仕様 | 絶対パス | 何を強制 | 焼き先 |
|---|---|---|---|---|
| G1 | knowledge-loop の検査 | `plugins/harness-creator/skills/run-build-skill/scripts/lint-knowledge-loop.py` | 知識資産を宣言した対象で参照元と検索先を照合する | P6(任意・brief.knowledge_loop) |
| G2 | 仕様から生成と検査 | `plugins/harness-creator/skills/run-build-skill/scripts/render-frontmatter.py` | 作成仕様を検査してから指定種別の構造を出力する。作成後は check-generated が適用条件に合う検査を選ぶ | P4 build 構成 |
| G3 | lint-skill-completeness.py | `plugins/skill-governance-lint/scripts/lint-skill-completeness.py` | kind 別必須資産(run→prompts+manifest / ref→references+prompts / wrap→scripts+schemas / assign→rubric+schemas+prompts / delegate→prompts+schemas)・**判定詳細=一部未確認** | P5 |
| G4 | compose-rubrics.py + check-rubric-sync.py | `plugins/skill-governance-automation/scripts/compose-rubrics.py` / `plugins/skill-governance-lint/scripts/check-rubric-sync.py` | deep-merge/strict/override/layered+循環検出+composition hash・L0 正本=`ref-skill-design-rubric/references/rubric.json`・**rule 閾値=未確認** | P6/P7 |
| G5 | 完成物の検査 | `plugins/harness-creator/references/harness-calibration-canon.md` | 途中の同じ品質検査を繰り返さず、完成時に完了条件を照合する。生成検査では較正 lint を適用する | P4/P8(各 SubAgent の完了条件) |
| G6 | harness 現状値 | `installers/doc/harness-coverage-spec.md`(§6 ダッシュボード) | 仕様書には「≥80% を満たす設計」を要件化・**現状未達数値(scripts mechanical 等)は焼かない**(Goodhart 回避) | 制約 (§11 は planner 内に節を持たない外部=`source` 設計書の章番号。planner では SKILL.md 主要ルール6「現状数値非焼込」が相当) |

## 完全性自己点検

A1-A11(11) + B1-B5(5) + C1-C4(4) + D1-D6(6) + E1-E6(6) + F1-F8(8) + G1-G6(6) = **46 行**。指示インベントリ全項目と 1 対 1 (F8 install-portability は per-phase 転換で配布携帯性軸を、B4/B5 は feedback-Notion 連携の宣言スロットを追加)。**未確認** (= ファイルは実在するが内容深掘り未了) = `.coveragerc` 正確位置 / lint-skill-completeness 判定詳細 / compose-rubrics rule 閾値 / L0 rubric per-rule severity 重み (行内に明示・省略なし)。**L0 rubric の rule ID/family は 2026-06-30 elegant-review で実体照合済 (FM/BD/NM/PD/RG + 横断 AG/HK/CM/PC/PR/WF/KL)・旧 A6 の PG/BND/REG 記載は L2 評価器 delta の誤帰属だったため是正済 (tests/test_matrix_doc_integrity.py が再発を機械検出)**。

## 完全性の証明 (§14.1 / 全サーフェス列挙 → ラベル付け)

> 上記 46 行のうち 43 行は「指示インベントリ」と 1 対 1 (F8 install-portability は per-phase 転換で追加した配布携帯性規律、B4/B5 は feedback-Notion 連携で追加した宣言スロット規律) だが、それだけでは *分母が自己定義* で完全性を証明しない。
> ここでは **harness-creator の全サーフェス (skills 23 本 + 設計書の関連章) を独立列挙**し、各々を
> `反映済(行ID)` / `含意済(行IDに包含)` / `意図的除外(理由)` でラベル付けする。これにより「漏れていない」が
> 監査可能になる (循環論法の解消)。新規 skill/章が harness-creator に増えたら本表へ追記する運用とする。

### skills/ 全 23 本

> 注: `plugins/harness-creator/skills/` の skill directory と、その直下に実在する `SKILL.md` はともに **23 本**。旧 contract-generator 参照 (`run-contract-finalize`/`run-contract-generate`/`run-template-sync`) は harness-creator から削除済みで、現在の分母には含めない。

| skill | ラベル | 根拠 |
|---|---|---|
| assign-plugin-package-evaluator | 反映済 A7 | PKG 評価 |
| ref-claude-code-skill-spec | 含意済 E1/E2 | skill spec/frontmatter は skill-brief schema(E1)+SKILL.md 構造(E2)。全 frontmatter フィールド確定は下流 run-build-skill |
| ref-cross-platform-runtime (22章) | 意図的除外 (部分含意 E2) | E2「Python 標準ライブラリ正本(.sh/.js 新規禁止)」+ script kind `stdlib_only` でクロスOS リスクを実用上カバー。生成物が Python stdlib 主体ゆえ .ps1/path 固有規律は焼かない。OS 依存が出る構想時は script spec の `purpose`/`inputs` に明記 |
| ref-domain-rubric-template | 含意済 A6/G4 | ドメイン rubric テンプレ/compose-rubrics |
| ref-domain-task-spec-rubric | 含意済 A5/A6 | 仕様に含まれる rubric_refs |
| ref-knowledge-loop | 反映済 G1 | knowledge loop (opt-in) |
| ref-output-routing (31章) | 意図的除外 (部分含意 E1) | 出力契約は skill-brief 14 の `output_contract` で携帯。31章 routing adapter は build 段階の実装詳細で計画タスク仕様書には焼かない。出力先が論点になる構想は spec の `output_contract` に明記 |
| ref-pkg-contract | 反映済 F5 | PKG 契約 |
| ref-skill-design-rubric | 反映済 A6 | L0 rubric 正本 (唯一の upstream) |
| ref-skill-glossary | 意図的除外 | 人間可読の用語集。生成タスク仕様書へ焼く"規律"でない (参照資料) |
| ref-skill-naming-convention (06章) | 含意済 E1/E2 | skill_name pattern regex は E1 allOf、prefix/kebab は E2 に包含 |
| ref-task-context-map | 意図的除外 | context budget 索引。実 build 時の参照資料で計画規律でない |
| ref-yaml-spec-fetcher | 意図的除外 | 外部 YAML spec 取得ユーティリティ。本計画ドメインに無関係 |
| run-build-skill | 反映済 C4/E3/F2/B3/D1/D5 | 監査・改善・作成。承認と完了条件を扱う |
| run-codex-plugin-install | 含意済 F5/F8 | local/Git source の Codex install と receipt 検証は、PKG runtime 検証 (F5) と cwd 非依存の install-portability (F8) を実行する |
| run-codex-plugin-package | 含意済 F3/F5/F8 | 既存 plugin の 4 製品への配り直し (Codex manifest/marketplace 同期と Antigravity 版の生成) は、plugin 完全性 (F3)・PKG 契約 (F5)・単独配布携帯性 (F8) の配布面を実行する |
| run-meeting-notes-summarize | 意図的除外 | 会議メモの決定事項と宿題を表にまとめる単独の業務 skill (元のメモは変更しない)。プラグインの計画や生成の規律ではない |
| run-migrate-audit | 意図的除外 | 移行監査の運用 skill。生成規律でない |
| run-plugin-package-check | 反映済 F5/A7 | PKG smoke/permission |
| run-skill-feedback | 反映済 D6 | feedback 配備 |
| run-skill-rename | 意図的除外 (update で別扱い) | 改名は `--mode update` の運用で、計画生成段階の規律でない |
| run-skill-rubric-governance | 反映済 A10 | rubric governance runbook |
| wrap-git-commit-safe | 意図的除外 | git commit ラッパー。生成規律でない (PR/commit は最終仕様書が言及・本スキル責務外) |

### 設計書 関連章 (46 行が直接引用しないが関連)

| 章 | ラベル | 根拠 |
|---|---|---|
| 04-invocation-permissions-settings (最小権限/allowed-tools) | **意図的除外=下流委譲** | `allowed-tools`/最小権限/`model`/`disable-model-invocation` は skill-brief.schema にも無く、**下流 `run-build-skill` が確定する責務**。slash-command/sub-agent kind は構造契約に `allowed-tools`/`tools` を持つため計画段階でも宣言する。skill kind は brief 段階で持たない (生成 SKILL.md で下流付与) |
| 10-subagents-hooks-integration | 含意済 (component-domain) | sub-agent/hook component_kind 契約 + `--with-subagent`/`--with-hooks` |
| 17-agent-teams-reference | 含意済 (component-domain) | 本スキルの fork 設計が利用。生成 plugin の team 化は sub-agent component に包含 |
| 34a-settings-merge-spec | 意図的除外 (部分含意) | hook の `settings_wiring` で部分カバー。plugin settings merge は plugin_meta 外。設定 merge が論点の構想時は `plugin_meta` 拡張 |
| 22-cross-platform-runtime / 31-output-routing | 上表 ref-* と同根拠 | (再掲なし) |

**結論**: harness-creator の全 skill/関連章は {反映済 / 含意済 / 意図的除外+理由} のいずれかに分類済み = **未分類の漏れ 0 を列挙で証明**。意図的除外は理由付きで監査可能。

**機械保証の射程 (粒度の正直開示・over-claim 回避)**: 「完全性の証明」の担保は、マトリクスが上流を参照する **3 つの様式 (引用 / 数値 / 意味 gloss)** ごとに機構を分ける三層方式 + 分母ゲートから成る:

| 粒度 | 何を保証 | 機械ゲート |
|---|---|---|
| **skill 列挙 (= 分母)** | harness-creator の skill 増減で本表の追記/削除漏れを検出 | `tests/test_matrix_doc_integrity.py::test_completeness_proof_enumerates_all_harness_creator_skills` |
| **46 行 ID 集合** | 46 行 table と本文行 ID の drift・OP/conditional/N-A 入替 | `check-spec-matrix-coverage.py --self-test` |
| **層1: 引用 (path / rule-ID)** | 引用先の実在 (上流改名/移動/削除の無音 stale 化)。原則はこの引用形=コピー焼込禁止 | `test_matrix_rows_cite_real_rubric_rule_ids` / `test_matrix_rows_cite_existing_plugin_paths` |
| **層2: 数値 (表示用複製)** | 可読性のため複製した閾値・lint 集合が上流実体と値一致 (SKILL_P0_LINTS↔`plugins/skill-governance-lint/scripts/` 実体 glob、A1/A4 行数値↔引用先 JSON 値)。複製は specfm 冒頭の二重保持台帳 + parity test 同時追加が条件 | `tests/test_schema_parity.py` / `tests/test_matrix_doc_integrity.py` |
| **層3: 意味 gloss (ラベル faithfulness)** | 意味の正否そのものは機械化しない (Goodhart 回避)。代わりに上流契約ファイルを hash pin し、**不一致時に event-driven 再監査を発火** (カレンダー time-bomb でなく実変更駆動) | `references/upstream-pins.json` + `scripts/check-upstream-pins.py` (in-repo=hash 再計算 fail-closed) + 不一致時の人手再監査・独立 SubAgent 二段確認 (`audit-trigger: quarterly` は補助) |

つまり「列挙・ID・参照先存在・複製数値の値 parity」までは機械保証し、「意味ラベルの faithfulness」は upstream-pins の hash 不一致を発火点とする event-driven 再監査 + 四半期監査と二段確認で担保する (claim はこの射程を超えて言い切らない)。新規 skill/章が harness-creator に増えたら本表へ追記する運用は、上記 skill 列挙ゲートが追記漏れを機械検出して補強する。
