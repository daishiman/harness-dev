---
name: run-migrate-audit
description: 既存 CLAUDE.md/prompt 集を Skill 群へ移行するとき、棚卸し分類を機械化したいときに使う。
effect: local-artifact
disable-model-invocation: false
user-invocable: true
allowed-tools: [Read, Write, Edit, Bash(python3 *), Grep, Glob]
kind: run
combinators: [with-goal-seek, with-feedback-contract]
prefix: run
goal_seek:
  activation_state: semantic_evaluator_started
  max_loops: 5
  engine: inline
  fork: inline
owner: team-platform
since: 2026-05-19
version: 0.1.0
# doc/21 source-traceability
source: installers/doc/ClaudeCodeスキルの設計書/20-migration-path.md
source-tier: internal
last-audited: 2026-05-19
audit-trigger: source-update
role_suffix: orchestrator
hierarchy_level: L1
rubric_refs:
  - ref-skill-design-rubric
reference_refs:
  - ref-claude-code-skill-spec
  - ref-skill-naming-convention
  - ref-cross-platform-runtime
responsibility_refs:
  - prompts/R1-audit.md
schema_refs:
  - schemas/output.schema.json
manifest: workflow-manifest.json
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: 分類JSONの全sectionがdoc/20の8区分(always-on/ref/run/wrap/assign/delegate/hook/docs)のいずれかに収まり、移行先skills dirの*/SKILL.mdが1件以上あるときはlint-skill-dep-step7の5条件を全PASSする(dirが無いか0件なら基準線なしと記録してN/A)
      verify_by: lint
    - id: IN2
      loop_scope: inner
      text: audit.py が同一入力を拒み、to-brief.py が重複した確定名を拒み、--convert-brief が仮名を拒む。成功時は入力ファイルが残り kept_in_claude_md が0でないことも完了チェックリストで確かめる
      verify_by: lint
    - id: OUT1
      loop_scope: outer
      text: 区分と抽象度が下流 run-build-skill での生成と完了検査に使え、未達の条件を該当 section に結びつけて再分類できる。
      verify_by: evaluator
    - id: OUT2
      loop_scope: outer
      text: 各分類の1行根拠が後段evaluatorのjudgeを成立させ移行先Skill候補が横展開可能な抽象度に最適化されている
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
---

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物をmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方を提示してからaccept-as-is/diagnoseを記録する。accept-as-isはその場でhandoff完了とし、後続sectionを実行しない。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。release/exhaustiveは別の明示eventを必要とする。


# run-migrate-audit

## Purpose & Output Contract
肥大化した prompt / CLAUDE.md / docs を installers/doc/ClaudeCodeスキルの設計書/20-migration-path.md の 8 区分に
自動分類し、移行先 Skill 候補（ref-* / run-* / wrap-* / assign-* / delegate-*）と
Hook/CI/CLI 化候補を JSON で出力する。

8 区分は doc/20 Step 1 の表 9 行のうち、移行先が CLAUDE.md・Skill・Hook/CI/CLI・docs になる 8 行に当たる
(always-on/ref/run/wrap/assign/delegate/hook/docs)。9 行目の「外部プロトコル/接続面 → MCP / plugin / app connector」は
Skill へ分解せず接続の設定として移すものなので、区分を立てない。該当 section も 8 区分のうち最も近いもの
(多くは ref) に分類し、`rationale` の先頭に `connector-candidate:` と書いて、接続面への移行を上位 orchestrator の判断に回す。

## Key Rules
1. 入力を物理削除しない。既存資料を後で比較するため。
2. doc/20 Step 1 の 8 区分以外を勝手に作らない (接続面の section は上の `connector-candidate:` の扱いにする)
3. **抽象化**。候補名は具体的なプロジェクト名やドメイン語を除いた一般的な kebab-case にする。変数の提案は名前から外し、本文側の [抽象化チェックリスト](references/abstraction-checklist.md) に従って記す。
4. 分類根拠を 1 行以内で明示する（後段 evaluator が judge できるよう）

## Boundary
- **入口**: 既存 CLAUDE.md / prompt のパスを、1 回の移行 session にまとめて `--input <path>` で繰り返し渡す。複数入力では 1 組の session の分類 JSON と brief 一覧にまとめ、節番号と候補名の一意性は全入力で通す。
- **出口**。分類 JSON、brief 一覧、[引き渡し brief](#引き渡し-brief) で定める 1 件ずつの確定 brief と生成仕様。
- **非責務**: 実際の SKILL.md 生成とその設計評価（下の「下流ゲートとの境界」）。接続面 (MCP / plugin / app connector) への移行。入力の CLAUDE.md の文面の書き直しと削除（always-on の書き直しと `obsolete-candidate:` の削除は `rationale` で提案するだけで、入力は書き換えない。`references/classification-rules.md` の always-on 行）
- **下流ゲートとの境界**: 下流の `run-build-skill` が SKILL.md の生成と、目的・完了条件に照らした独立の完了検査を担う。本スキルは brief と分類の確定で完了する。ゲート未達のときの再分類は、上位 orchestrator が該当 section で本 skill を再起動して行う

## 出力 contract
`.claude/handoff/migrate-audit-<session>.json` (`schemas/output.schema.json` 準拠。`additionalProperties: false`):
```json
{
  "input_file": "{{path}}",
  "origin": "article|internal-doc|external-spec|unknown",
  "sections": [
    {
      "heading": "...",
      "classification": "always-on|ref|run|wrap|assign|delegate|hook|docs",
      "rationale": "...",
      "suggested_skill_name": "ref-..."
    }
  ],
  "summary": {
    "ref_candidates": 0,
    "run_candidates": 0,
    "hook_candidates": 0,
    "kept_in_claude_md": 0,
    "total_sections": 0
  }
}
```

複数入力ではトップレベルに `input_files` を置き、各 section に `input_file` と `origin` を入れる。`--origin` を指定すると全入力に適用する。由来が異なる入力をまとめるときは、レビューで各 section の `origin` を確かめる。

`suggested_skill_name` は always-on・docs・hook で `null`。hook は brief に入れず、`rationale` に昇格先の段を書く。Hook の段なら `settings.json` の `hooks` を提案する。`origin` は brief の `source_tier` の元になる。外部公式仕様の写しは出典を照合してから `audit.py --origin external-spec` を指定する。パス名からの推定だけでは外部公式仕様に分類されない。

## 引き渡し brief
`.claude/handoff/migrate-brief-<session>.json` (`to-brief.py --audit-json <分類 JSON> --output <この path> --owner <owner>` の出力):
```json
{
  "briefs": [
    {
      "skill_name": "ref-...",
      "kind": "ref",
      "disable_model_invocation": false,
      "origin_heading": "...",
      "purpose_background": "TODO_SET_PURPOSE_BACKGROUND",
      "output_contract": "必要な参照情報と該当箇所を返す。",
      "trigger_conditions": [],
      "source_url_or_path": "{{path}}",
      "source_tier": "internal",
      "origin": "internal-doc",
      "rationale": "...",
      "owner": "{{owner}}"
    }
  ],
  "count": 1,
  "skipped": []
}
```

スキル区分で `suggested_skill_name` が `null` の section は `skipped[]` に `heading`、`classification`、`reason` を記録する。下流への引き渡しは次の形にする。

1. 一覧の `briefs[]` から要素を 1 件ずつ取り出し、各要素をトップレベルの JSON オブジェクトとして `.claude/handoff/migrate-brief-<session>/<skill_name>.json` に保存する。下流にはこのファイルを渡す。
2. 元の節の本文と監査結果から `goal`（到達状態）、`checklist`（完了条件）、`output_contract`（成果物の契約）を具体化し、`TODO_SET_PURPOSE_BACKGROUND` を目的・背景に置き換える。`trigger_conditions` は 2 件、各 80 字以内とし、「とき」「場合」「際」「時に」の出現を合計で 1 件につき 1 回にする。wrap に `base_skill`、delegate に `delegate_agent`、`assign-*-evaluator` に `pair` を書く。`pair` は評価する相手のスキル名で、移行先の `plugins/*/skills/` または `.claude/skills/` に実在するか、同じ移行で先に作るものを指定する。run の `disable_model_invocation` は元の節を見て true または false を選ぶ。外部へ変更を送る操作や取り消せない操作を含む run は true にする（doc/20 Step 4）。
3. 1 件ずつ `python3 -I plugins/harness-creator/skills/run-build-skill/scripts/render-frontmatter.py --convert-brief <1件のbrief.json>` に渡す。`origin_heading` を持つ brief には `run-build-skill/schemas/skill-brief.schema.json` の移行用の条件が適用される。exit 2 のときは標準エラーの JSON パスと条件を読み、その欄を直してから再実行する。標準出力の仕様は同じディレクトリの `<skill_name>.spec.json` に保存する。下流が生成するときは `render-frontmatter.py --spec <仕様.json> --target-dir <出力先> --owner <owner>` に brief の owner を渡す。生成先では `validate-frontmatter.py --skills-dir <生成した skills dir>` を exit 0 まで確かめる。

名前が重なると `to-brief.py` は exit 2 で停止する。分類 JSON で名前を確定し直してから、個別のファイルを保存する。移行先の同名スキルと衝突したら、生成器は内容の異なる既存ファイルの上書きを exit 2 で拒む。同一内容の再実行は可能。生成前に移行先の既存名を確認する。

`to-brief.py` の `--owner` を省くと `TODO_SET_OWNER` が入る。本スキルの完了チェックリストで実在する owner を指定したことを確かめる。

## ゴールシーク実行

### ゴール (Goal)

入力 CLAUDE.md/prompt 群が doc/20 の 8 区分へ分類され、各候補の移行先 Skill 名・根拠を含む分類 JSON と引き渡し brief が出力され、移行先 skills dir の基準線が確かめられたうえで brief が `run-build-skill` へ引き渡せる形で確定した状態。基準線は、移行先の `*/SKILL.md` が 1 件以上あれば既存 skill 群が依存関係 lint（5 条件含む）を通過していること、dir が無いか 0 件なら「基準線なし」と記録してあることである。下流ゲートとの関係は `## Boundary` の「下流ゲートとの境界」のとおり。

### 目的・背景 (Why)

肥大化した prompt/docs の棚卸し分類を機械化し、横展開可能な抽象化された Skill 候補へ落とすため。入力構造（章立て・ドメイン語密度）に依存し固定手順では誤分類耐性が低いので、到達状態（分類 JSON + brief と、移行先の既存 skill 群に当てた基準線 lint の結果。lint の対象は brief ではない）をゴールに据える。

### 完了チェックリスト (Checklist)

- [ ] 入力棚卸し (`migrate/audit.py --input <path> --output .claude/handoff/migrate-audit-<session>.json`) を実施し、各 section が 8 区分（always-on/ref/run/wrap/assign/delegate/hook/docs）のいずれかに分類済み
- [ ] 各分類に 1 行以内の根拠（後段 evaluator が judge 可能）が付与されている
- [ ] 各スキル区分の `suggested_skill_name` と各 brief の `skill_name` が一致し、名前は互いに重ならず移行先の既存スキルとも衝突しない。Key Rule 3 と `skill-brief.schema.json` の名前の規則を満たし、`<区分>-migration-draft-<節番号>` や旧形式の `<区分>-from-migration` を節の意味が分かる名前に置き換えた。
- [ ] 分類結果がユーザーへ提示され、誤分類は手動修正済み
- [ ] `migrate/to-brief.py --audit-json ... --output .claude/handoff/migrate-brief-<session>.json --owner <owner>` で引き渡す brief を生成した。owner を確定し、ref の `disable_model_invocation` は false、run は true または false を確認した。外部へ変更を送る操作や取り消せない操作を含む run は true（doc/20 Step 4）。
- [ ] brief の件数がスキル区分の section 数と合う。差がある場合は差の全件について `skipped[]` に理由がある
- [ ] 接続面 (MCP / plugin / app connector) に当たる section の `rationale` が `connector-candidate:` で始まっている
- [ ] 決定論で守れる禁則として `hook` に分類した section の `rationale` に、`frontmatter lint -> Hook -> CI -> CLI` のどの段へ昇格させるかを書いた
- [ ] 移行先 skills dir (既定は `.claude/skills/`) の `*/SKILL.md` の件数を数え、引き渡しの提示に書いた。dir が無いか 0 件なら「基準線なし」と書き、次の 2 つの lint 項目は N/A とする
- [ ] 基準線あり (1 件以上) のとき: `lint-dependency-direction.py --skills-dir <移行先 skills dir>` が exit 0
- [ ] 基準線あり (1 件以上) のとき: `lint-skill-dep-step7.py --skills-dir <移行先 skills dir>` の 5 条件（wrap に base / evaluator に pair / pair 相手の存在 / dangerous run に DMI=true / ref が到達不能でない）が全 PASS (exit 0)
- [ ] [引き渡し brief](#引き渡し-brief) の置き場に、各候補の必要項目を埋めた個別 brief と `--convert-brief` が exit 0 で返した生成仕様を保存した。変換した `description` の起動条件が 2 件で、指定の出現回数を満たすことを確かめた。
- [ ] 今のモデルに要らない always-on の `rationale` が `obsolete-candidate:` で始まっている
- [ ] 強調語で縛っている always-on の `rationale` に、いつ当てはまるかとなぜかの文への書き直しの提案がある
- [ ] 入力ファイルを物理削除していない。
- [ ] `summary.kept_in_claude_md` が 0 でない（repo identity 等は CLAUDE.md に最低限残る。数え方は Gotchas の「分類の変更と件数」の項）

### ゴールシークループ

呼出元の時間・トークンの上限までを使って根拠と移行案を揃える。先に開始時刻を取り、長い照合では経過を見る。上限に達したら未照合の指示を引渡しに残し、完了と判断しない。[実行時の資源](../../references/harness-calibration-canon.md#実行時の資源) に沿って実行する。

正本 `../run-skill-feedback/references/goal-seek-paradigm.md` の 6 ステップに従う。本スキル固有差分:

- 対象ファイル: 入力 CLAUDE.md/prompt（複数可・read-only / 物理削除禁止）、出力 `.claude/handoff/migrate-audit-<session>.json`（分類 JSON）と run-build-skill 引き渡し用 brief
- 引き渡し先: `run-build-skill`（brief handoff。下流ゲートとの境界は `## Boundary`）
- 固定パス/閾値: doc/20 の 8 区分以外を作らない。基準線あり (移行先の `*/SKILL.md` が 1 件以上) のとき、依存方向 lint と step7 の 5 条件は全 PASS 必須 (dir が無いか 0 件なら基準線なしとして N/A。lint の exit を見て N/A にはしない)
- 中間状態（部分完了）では、step7 lint にだけ `--allow-partial` を付けてよい（`lint-skill-dep-step7.py --skills-dir <移行先 skills dir> --allow-partial`。wrap の `base:` と evaluator の `pair:` の未確定を一時的に許す）。`lint-dependency-direction.py` にはこのオプションが無いので付けない。完了判定（基準線ありのときの全 PASS）では、どちらにも付けない。決定論的検査は局面カタログの 2 つの lint（`lint-dependency-direction.py` / `lint-skill-dep-step7.py`）の exit で `[x]` 判定する
- 規定周回を超えても未達なら、残項目を引き渡しの提示に `open_issues` として書き、上位 orchestrator へ差し戻す（分類 JSON の schema には未完を表す欄が無い）

### 局面カタログ (順序は都度判断)

- 入力棚卸し: `python3 plugins/skill-governance-migration/scripts/migrate/audit.py --input <CLAUDE.md path> --output .claude/handoff/migrate-audit-$(date +%s).json`
- レビュー: 分類 JSON をユーザーに提示し、誤分類を手で直す。すべてのスキル区分の候補について Key Rule 3 に従い、区分の接頭辞と節の意味が分かる一意な名前を決める。always-on・docs・hook の候補名は `null` にする。接続面の section には、区分によらず (多くは ref) `connector-candidate:` の印を `rationale` に書く。続けて always-on を 1 件ずつ見て、今のモデルに要らない規則には `obsolete-candidate:` の印を、強調語で縛っている規則には書き直しの提案を `rationale` に書く (書き方は Gotchas の `rationale` の項)。最後に summary の各件数をレビュー後の sections から数え直す (Gotchas の「分類の変更と件数」の項)
- 昇格候補抽出: 決定論で守れる禁則（`references/classification-rules.md` の hook 区分。「決定論で守れるものから昇格させる原則」）を `hook` に分類し、`rationale` に `frontmatter lint -> Hook -> CI -> CLI` のどの段へ昇格させるかを 1 行で書く。件数の閾値は持たない。出力 schema（`additionalProperties: false`）に昇格専用の欄は無いので、`rationale` 以外に書かない
- brief 生成: `python3 plugins/skill-governance-migration/scripts/migrate/to-brief.py --audit-json .claude/handoff/migrate-audit-<session>.json --output .claude/handoff/migrate-brief-<session>.json --owner <owner>`
- 移行先 lint: `python3 plugins/skill-governance-lint/scripts/lint-dependency-direction.py --skills-dir <移行先 skills dir>`。本 skill では候補を足す前の基準線を確かめる。下流の生成が全件終わったら、上位 orchestrator は移行先全体に依存方向 lint と step7 を再実行し、両方の exit 0 を確かめる。生成した ref は `disable-model-invocation: false` によりモデルから読み込める
  - 基準線の有無は、lint を回す前に移行先の `*/SKILL.md` の件数で決める。dir が無いか 0 件 (初回の移行で多い) なら「基準線なし」と引き渡しの提示に書き、2 つの lint は回さず N/A にする。この場合、step7 lint は exit 2 (空なら usage、無ければ not a directory)、依存方向 lint は dir が無ければ exit 2・空なら 0 件のまま exit 0 になる。どちらの結果も基準線を表さないので、lint の結果では判定しない
  - 依存 lint（5 条件）は `python3 plugins/skill-governance-lint/scripts/lint-skill-dep-step7.py --skills-dir <移行先 skills dir>` で実行する
  - 1 件以上なら 2 つの lint を両方回し、どちらも exit 0 を求める。このときの exit 2 は、依存方向 lint では循環の検出、step7 lint では Step 7-4 を確かめられないことを表すので、N/A にせず未達とする
- 引き渡し・再起動受け: 候補を分けて補った brief を 1 件ずつ `--convert-brief` に渡す。上位 orchestrator に該当 section で再起動されたら、その section の brief を再分類する（境界は `## Boundary`）

## Gotchas
- `--allow-partial` は step7 lint にしか無い。`lint-dependency-direction.py` に付けると未知の引数で落ちる。中間状態での付け方は「ゴールシークループ」の決まりに従う
- レビューや昇格候補抽出で `rationale` に書き足すときは、`audit.py` が書いた `matched: ...` か `default fallback` を残す（後段 evaluator が分類の手がかりを辿れるように）。印（`obsolete-candidate:`・`connector-candidate:`）は先頭に置いて理由と元の手がかりを後ろに続け、書き直しの提案と昇格先の段は元の手がかりの後ろに足す。どちらも 1 行に収める。誤分類を直した section だけは、元の手がかりが誤った分類の根拠なので、直した理由で置き換える
- **分類の変更と件数**。summary の各件数は直した sections から数え直す。`kept_in_claude_md` は always-on のうち `rationale` が `obsolete-candidate:` で始まらないものだけを数える。数え直さないと、残す指示が無くても古い件数で完了チェックが通る。

## Additional Resources
- `installers/doc/ClaudeCodeスキルの設計書/20-migration-path.md` — 設計書 20 章 全 7 ステップ
- `references/classification-rules.md` — 8 区分判定ルール
- `references/abstraction-checklist.md` — 具体名 → 変数化の判定基準
