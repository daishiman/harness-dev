# build-steps（詳細手順）

SKILL.md 本文 300行制約により分離した詳細。

## Phase 0: 正本フロー確認

01章と01a章を最小ロードし、生成対象が「プロンプト保存」ではなく再利用可能な業務部品になっているか確認する。続けて02/03/04章の必要節だけを読み、Skill構造、frontmatter、発動/権限の判断を trace に残す。

1. 01章の5要素を埋める: Intent / Contract / Boundary / Execution / Feedback。
2. 01aの全体フローを今回の対象に対応付ける。
3. 02章で配置スコープ、Reference/Task 境界、Additional Resources の索引方針を決める。
4. 03章で trigger 2〜3個、frontmatter、独自メタデータ、依存注入フィールドを決める。
5. 04章で allowed-tools と permissions.deny / hook の責務分離を決める。
6. 05章のレイヤー判断で、Skill / Subagent / Hook / MCP / CLI / script の配置理由を決める。
7. 決定論で落とせる検査を LLM 手順に残していないか確認する。

## Phase A: 要求整形

1. ユーザー要求を1文に圧縮（"<verb> <object>"）。
2. kind を5択から確定。
3. trigger 2〜3個を動詞ベースで起草。
4. description ドラフトを生成し、動作詳細が混入していないかセルフチェック。
5. Boundary を明記し、「この Skill がやらないこと」を1〜3個書く。
6. Feedback を明記し、evaluator / lint / hook / usage log のどれで改善ループを閉じるか決める。

## Phase B: 雛形選定

- run → `templates/run.md`
- ref → `templates/ref.md`
- assign (gen) → `templates/assign-generator.md`
- assign (eval) → `templates/assign-evaluator.md`
- wrap → `templates/wrap.md`
- delegate → `templates/delegate.md`

## Phase C: scaffold

### 配置非依存の前提

- plugin 資産の場所と生成物の出力先を分離する。`$SKILL_DIR` は marketplace で任意位置に install された harness-creator plugin 内の `skills/run-build-skill`、`$OUT_BASE` は利用者プロジェクト側の生成先である。
- owner Skillはfrontmatter `runtime_root_policy: host-skill-path` と本文 `Runtime root contract` を持つ。Claude Codeでは `CLAUDE_PLUGIN_ROOT`、Codexではホスト提示のabsolute `SKILL.md` pathからmanifestを持つ祖先を解決し、各shell invocation内の論理 `PLUGIN_ROOT` に設定する。plugin rootをcwdから推測しない。
- 位置解決は、上記で解決済みの `PLUGIN_ROOT` を入力した `resolve-skill-dirs.py` の JSON を正とする。`CLAUDE_PROJECT_DIR` / cwd / `CLAUDE_SKILL_OUT_BASE` は生成先だけを決め、plugin資産の探索には使わない。
- 手順や trace に固定絶対パスを保存しない。必要な場合は `{{PROJECT_ROOT}}` / `{{PLUGIN_ROOT}}` / `{{SKILL_DIR}}` / `{{OUT_BASE}}` の変数で表す。

```bash
SKILL_NAME=run-my-thing
KIND=run
PLUGIN_ROOT="${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT:-}}"
: "${PLUGIN_ROOT:?owner SkillのRuntime root contractでabsolute plugin rootを解決する}"
DIRS_JSON="$(python3 "$PLUGIN_ROOT/skills/run-build-skill/scripts/resolve-skill-dirs.py" --skill-name "$SKILL_NAME")"
SKILL_DIR="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["skill_dir"])' <<< "$DIRS_JSON")"
PLUGIN_ROOT="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["plugin_root"])' <<< "$DIRS_JSON")"
OUT_BASE="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["out_base"])' <<< "$DIRS_JSON")"
python3 "$SKILL_DIR/scripts/render-frontmatter.py" \
  --name $SKILL_NAME --kind $KIND \
  --brief eval-log/skill-brief.json \
  --template "$SKILL_DIR/templates/$KIND.md" \
  --out "$OUT_BASE/$SKILL_NAME/SKILL.md"
```

## Phase D: 本文執筆

- 「Purpose & Output Contract」: 入力/出力/完了条件
- 「Key Rules」: 守らせる規則だけを、いつ当てはまるかとなぜかを添えて書く。数の目安は置かない（[較正の正本](../../../references/harness-calibration-canon.md) の HC-04・HC-09）
- 「ゴールシーク実行」: ゴール+完了チェックリスト+ゴールシークループ。固定 Step 連番は lint-goal-seek が violation 化するため禁止
- 「Gotchas」: 反パターン3〜5個
- 「Additional Resources」: references/ への索引

## Phase E: lint

実行する lint の一覧は SKILL.md の Step 4 の bash ブロックだけを正本にする (`$PLUGIN_ROOT/references/lint-matrix.json` の build-preflight 射影で、`lint-matrix-sync.py` が集合の乖離を CI で検出する)。ここには写さない。

Step 4 の lint が全て exit 0 なら trace の `reproducibility_gates.lint` を PASS にし、検査した skill ディレクトリ全体の digest を `lint_target_sha256` に、`validate-build-plan --check` が読んだ brief ファイルの sha256 を `lint_brief_sha256` に書く。lint-skill-tree や `validate-build-plan --check` は SKILL.md 以外のファイルも見るので、digest も SKILL.md だけでなくディレクトリ全体を覆う (`__pycache__` と `.DS_Store` は除く)。brief 無しのフラグ明示 build では `validate-build-plan --check` を呼ばないので、`lint_brief_sha256` も書かない。

```bash
python3 -c 'import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); from feedback_contract_ssot import directory_content_sha256; print(directory_content_sha256(Path(sys.argv[2])))' "$PLUGIN_ROOT/scripts" "$OUT_BASE/$SKILL_NAME"  # lint_target_sha256
python3 -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' eval-log/skill-brief.json  # lint_brief_sha256
```

create の p0-lint は、同じコマンドで出した今の digest がこの値と一致するときだけ lint 結果を使い回す。Step 4 の後に prompts や assets を足すなど、SKILL.md 以外だけを変えた場合も一致しなくなり、create 側で lint をやり直す。Step 12 の derive は、2 つの値と build_mode がすべて今と一致する unit だけ `validate-build-plan` をその場で 1 回走らせ、exit 0 なら build-conformance の receipt にする (どちらかが無いか違えば、Step 12 で validate-build-plan がいつもどおり走る)。

## Phase F: 評価

`assign-skill-design-evaluator` を fork で呼出。
score >= 80 かつ high=0 で完了。

## Phase G: 登録

- alias 不要なら commit
- 改名/移動なら `aliases:` を追加
- **新規 plugin の場合**（plugins/<name>/ を新設したとき）はルート2 SSOTへの登録が必須。
  これを怠ると `/plugin marketplace add` の一覧に出ず install もできない（表示漏れの直接原因）。
  手順:
  1. `python3 ${HARNESS_ROOT:-.}/scripts/validate-plugin-completeness.py --fix` を実行。実体ディレクトリ起点で
     未登録 plugin を `.claude-plugin/marketplace.json` plugins[] と
     `.claude-plugin/bundles.json`（plugin.json の `bundle_targets`）へ **append-only** で自動登録し、
     書込後に自己再検証して exit 0 を保証する（既登録なら no-op・冪等）。
  2. 自動生成エントリの `category` / `tags` / `description` は plugin.json 由来またはデフォルト。
     `[category/tags はデフォルト値。PR で要確認]` の警告が出たら plugin.json に
     `category` / `tags` を追記するか marketplace エントリを PR diff で磨き込む。
  3. `python3 ${HARNESS_ROOT:-.}/scripts/build-local-marketplace.py` を実行し、ローカル clone 用
     marketplace（`marketplaces/local/.claude-plugin/marketplace.json`）を再生成する。
     公開 marketplace は `distributable: false` の plugin を載せられない（MK-004 が拒否する）ため、
     **非配布 plugin を手元の Claude Code へ install する経路はこちらだけ**。再生成を忘れると
     Add Marketplace 済みの環境で新 plugin が無音で欠落する。`source` は marketplace ルートからの
     相対パスなので生成物は machine 非依存で、そのまま commit する。
  4. `.claude-plugin/plugin.json` を持つpluginはすべて、同梱
     `scripts/sync-plugin-platforms.py` の同一upsertを新規/既存の両方で実行する。
     `.claude-plugin/plugin.json` を正本に `.codex-plugin/plugin.json` と
     `.agents/plugins/marketplace.json` を同期し、直後の `--check` が exit 0 になること。
     ```bash
     plugin_root="${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT:-}}"
     : "${plugin_root:?owner SkillのRuntime root contractでabsolute plugin rootを解決する}"
     python3 "$plugin_root/scripts/sync-plugin-platforms.py" \
       --repo-root . --plugin "plugins/<name>" --apply
     python3 "$plugin_root/scripts/sync-plugin-platforms.py" \
       --repo-root . --plugin "plugins/<name>" --check
     ```
  5. 人間が PR diff で最終承認する（機械は登録漏れを必ず塞ぎ、表示文言の磨き込みは人間が担う二層分離）。
  - 検出層: CI/pre-push の `validate-plugin-completeness.py`（MK-001/002/003・BD-001）が公開側の、
    `build-local-marketplace.py --check` が Claude ローカル側、
    `sync-plugin-platforms.py --all --check` が Codex 側の全plugin登録漏れと
    削除済みentryを fail-closed で止める最後の砦。
    `--fix` / 再生成を忘れても CI で必ず検出される。
- **plugin 全体 plan / 複数 surface を扱う場合**は、`plugin-dev-planner` の現物 surface 監査を
  Python gate として実行する。これは `skills/` だけでなく `agents/` / `commands/` /
  `hooks/` / `scripts/` / `tests/` / `references/` / `config/` / `assets/` /
  `schemas/` / `vendor/` / MCP/app connector / `EVALS.json` /
  `plugin-composition.yaml` / `.claude-plugin/plugin.json` を横断棚卸しし、harness-creator が
  surface を取りこぼしていないかを機械的に確認する。report には `ownership`
  (owned/symlink) も出るため、共有 surface と実所有 surface を分けて判断できる。
  ```bash
  python3 plugins/plugin-dev-planner/skills/run-plugin-dev-plan/scripts/check-plugin-surface-audit.py \
    --plugins-dir plugins \
    --strict-manifest \
    --expect-plan-ready <plugin-name>
  ```
  `--expect-plan-ready` は plugin-dev-planner のように全 surface を dogfood すべき plugin に使う。
  一般 plugin ではまず JSON/summary を確認し、不要 surface は plan の
  `plugin_level_surfaces.<surface>.omitted_reason` または handoff の `envelope` に理由を残す。
- **新規 skill / agent / command を追加・改名したとき**は `.claude/` への symlink 展開が必須
  （`.claude/{skills,agents,commands}/<name>` は symlink 派生。SKILL.md「build 完了契約」§ と対）。
  これを怠ると Claude Code が新規 surface を認識せず `/<command>` や SubAgent 起動が unresolved になる
  （手動 `ln -s` 1 本のみで `make sync` を飛ばすと残り surface が欠落する drift が実際に発生）。
  手順:
  1. `bash ${HARNESS_ROOT:-.}/scripts/sync-skills-to-claude.sh --apply`（`make sync` 可。唯一の生成器
     `scripts/build-claude-symlinks.py` を冪等呼出）を実行し、新規 skill/agent/command を
     `.claude/{skills,agents,commands}/` へ symlink 展開する。**手動 `ln -s` 禁止**（SSOT 生成器のみが正本経路）。
  2. `.claude/{skills,agents,commands}` は tracked のため生成 symlink を `git add` する（未追跡だと CI が赤のまま）。
  3. build 工程内に別途 symlink 生成を再実装しない（生成器が SSOT・34章 §symlink 戦略）。
  - 検出層: CI/pre-push の `build-claude-symlinks.py --check`（orphan/broken/欠落 を fail-closed 検出）。
    `--apply` を忘れても CI で必ず検出される。

## Goodhart 罠回避

- 自Skillを自分で採点しない（必ず別Skill）
- score 80 を取るためにrubric改変する場合は `run-skill-rubric-governance` 経由

---

## Reproducibility Trace

`run-build-skill` は生成・更新ごとに `eval-log/skill-build-trace.json` を残す。目的は、task→refs map で選ばれた設計書を読んだ人が同じ入力から同じ判断順序を再現できる状態にすること。

最小 schema:

```json
{
  "skill_name": "<name>",
  "mode": "create|update",
  "source_docs": [
    "doc/ClaudeCodeスキルの設計書/<actually-read>.md"
  ],
  "context_map_decision": {
    "map": "plugins/harness-creator/skills/run-build-skill/references/resource-map.yaml",
    "task_category": "<selected category>",
    "selected_docs": ["doc/ClaudeCodeスキルの設計書/<selected>.md"],
    "reason": "<why these docs were sufficient>"
  },
  "design_model": {
    "intent": "<why>",
    "contract": "<input/output/done>",
    "boundary": ["<non-goal>"],
    "execution": ["skill|subagent|hook|mcp|cli|script"],
    "feedback": ["lint|evaluator|elegant-review|governance|usage-log"]
  },
  "build_flow_coverage": [
    {"step": "problem-definition", "status": "PASS", "evidence": "SKILL.md#Purpose & Output Contract"},
    {"step": "execution-layer", "status": "PASS", "evidence": "skill-build-trace.json#layer_decisions"},
    {"step": "classification", "status": "PASS", "evidence": "frontmatter.kind"},
    {"step": "naming", "status": "PASS", "evidence": "frontmatter.name"},
    {"step": "frontmatter", "status": "PASS", "evidence": "SKILL.md frontmatter"},
    {"step": "body", "status": "PASS", "evidence": "SKILL.md body"},
    {"step": "support-files", "status": "PASS|N/A", "evidence": "references/|scripts/|templates/"},
    {"step": "permissions-hooks", "status": "PASS|N/A", "evidence": "allowed-tools|settings hook"},
    {"step": "validation", "status": "PASS", "evidence": "eval-log or command output"},
    {"step": "operation-improvement", "status": "PASS", "evidence": "Gotchas|feedback log"}
  ],
  "doc_coverage": [
    {"doc": "02-skill-structure", "status": "PASS", "evidence": "placement|Additional Resources|Reference/Task boundary"},
    {"doc": "03-frontmatter", "status": "PASS", "evidence": "frontmatter|description|rubric_refs/reference_refs/script_refs"},
    {"doc": "04-invocation-permissions", "status": "PASS|N/A", "evidence": "allowed-tools|permissions|hooks", "reason": "<required when N/A>"},
    {"doc": "05-layering", "status": "PASS", "evidence": "layer_decisions + deterministic checks moved to script/hook"},
    {"doc": "06-classification-naming", "status": "PASS", "evidence": "variant_support + validated name/prefix/role_suffix"},
    {"doc": "07-progressive-disclosure", "status": "PASS", "evidence": "SKILL.md line budget + Additional Resources + resource-map when needed"},
    {"doc": "08-skill-writing-guidelines", "status": "PASS", "evidence": "description 2..3 triggers + body <=300 + Gotchas escalation path"},
    {"doc": "09-evaluation-orchestration", "status": "PASS", "evidence": "rubric_refs + fork evaluator + evaluator:N/A reason when skipped"},
    {"doc": "10-subagents-hooks-integration", "status": "PASS|N/A", "evidence": "Subagent/Hook layer_decisions + permissions.deny/PostToolUse proposal", "reason": "<required when N/A>"},
    {"doc": "11-templates", "status": "PASS", "evidence": "selected template path + rendered frontmatter/body"},
    {"doc": "13-checklists", "status": "PASS", "evidence": "P0/P1/P2 checklist items mapped to lint/evaluator/governance gates"},
    {"doc": "14-dynamic-context-injection", "status": "PASS|N/A", "evidence": "cross_platform/os_preamble_required + OS preamble or N/A reason", "reason": "<required when N/A>"},
    {"doc": "15-official-source-notes", "status": "PASS", "evidence": "ref-yaml-spec-fetcher/yaml-spec-cache.md checked + source date"},
    {"doc": "16-official-skills-reference", "status": "PASS", "evidence": "frontmatter fields checked against official 15 fields + local metadata separation"},
    {"doc": "26-meta-skill-dogfooding", "status": "PASS|N/A", "evidence": "dogfooding_model + forked evaluator + eval-log path", "reason": "<required when N/A>"},
    {"doc": "27-rubric-governance-runbook", "status": "PASS|N/A", "evidence": "governance_model + rubric hash/version + impact/grace policy", "reason": "<required when N/A>"},
    {"doc": "28-script-execution-model", "status": "PASS|N/A", "evidence": "script_execution_model + contexts A-E + permission boundary", "reason": "<required when N/A>"},
    {"doc": "29-multi-project-rubric-composition", "status": "PASS|N/A", "evidence": "rubric_composition_model + ordered_refs + merge policy", "reason": "<required when N/A>"},
    {"doc": "30-paradigm-analogy-map", "status": "PASS|N/A", "evidence": "paradigm_analogy_model + placement_decision", "reason": "<required when N/A>"},
    {"doc": "31-output-routing-adapter-architecture", "status": "PASS|N/A", "evidence": "output_routing_model + route/registry/fallback/secret boundary", "reason": "<required when N/A>"}
  ],
  "layer_decisions": [
    {
      "layer": "Skill",
      "decision": "use",
      "deterministic": false,
      "reason": "<operational knowledge/workflow>",
      "placement_evidence": "<brief field or SKILL.md section>",
      "fallback": "<fallback or N/A reason>",
      "dependency_direction_ok": true,
      "macos_stdlib_ok": true
    },
    {"layer": "Subagent", "decision": "use|skip", "deterministic": false, "reason": "<parallel/expert context or not>", "placement_evidence": "<evidence>", "fallback": "<fallback or N/A reason>", "dependency_direction_ok": true, "macos_stdlib_ok": true},
    {"layer": "Hook", "decision": "use|skip", "deterministic": true, "reason": "<lifecycle guard or not>", "placement_evidence": "<evidence>", "fallback": "<fallback or N/A reason>", "dependency_direction_ok": true, "macos_stdlib_ok": true},
    {"layer": "MCP", "decision": "use|skip", "deterministic": true, "reason": "<external integration or not>", "placement_evidence": "<evidence>", "fallback": "<CLI/API/manual fallback>", "dependency_direction_ok": true, "macos_stdlib_ok": true},
    {"layer": "CLI", "decision": "use|skip", "deterministic": true, "reason": "<external executable or not>", "placement_evidence": "<evidence>", "fallback": "<script/manual fallback>", "dependency_direction_ok": true, "macos_stdlib_ok": true},
    {"layer": "script", "decision": "use|skip", "deterministic": true, "reason": "<deterministic check or not>", "placement_evidence": "<evidence>", "fallback": "<manual fallback or N/A reason>", "dependency_direction_ok": true, "macos_stdlib_ok": true}
  ],
  "variant_support": {
    "prefix": "run|ref|assign|wrap|delegate",
    "role_suffix": "generator|evaluator|contributor|delegate|none",
    "subagent": "required|optional|none",
    "hook": "required|optional|none"
  },
  "pattern_decisions": [
    {
      "pattern_ref": "orchestrator|hook-integrated|agent-team|evaluator-pair|delegate-external|wrap-safe",
      "decision": "use|skip",
      "reason": "<why this pattern applies or not>",
      "source_docs": ["doc/ClaudeCodeスキルの設計書/08-skill-writing-guidelines.md"],
      "reuse_target": "template|rubric|lint|hook|none",
      "negative_cases": ["<when not to use>"]
    }
  ],
  "script_execution_model": {
    "contexts": ["A", "B", "C", "D", "E"],
    "responsibility_matrix": "doc/ClaudeCodeスキルの設計書/28-script-execution-model.md#3-実行責務マトリクス",
    "priority_order": "E > C > D > B > A",
    "permission_boundary": "Hook/CI はフルパス、Stop/SubagentStop は read-only、adapter 以外は network 禁止",
    "scripts": [
      {
        "path": "scripts/<script-name>.py",
        "type": "lint|validate|format|render|extract|diff|guard|build|sync|install|record|manage|migrate|adapter",
        "allowed_contexts": ["C", "E"],
        "frontmatter_status": "PASS|PENDING_RENAME|EXCEPTION|N/A"
      }
    ]
  },
  "governance_model": {
    "rubric_version": "<version or N/A>",
    "rubric_hash": "sha256:<hash or N/A>",
    "proposal_required": "yes|no|N/A",
    "impact_assessment": "impact-report.json|N/A reason",
    "newly_failing_count": 0,
    "grace_period": "major>=14d / minor>=7d / patch 0d (run-skill-rubric-governance Key Rule 3; a relaxing minor with would_flip 0 may be 0d with the reason logged)",
    "roles": {
      "proposer": "<owner or N/A>",
      "reviewer": "<different owner or N/A>",
      "approver": "<different owner or N/A>",
      "tooling": "<owner or N/A>"
    }
  },
  "dogfooding_model": {
    "artifact_type": "skill|design-doc|script|config|agent",
    "adapter": "doc-to-skill-adapter.py|N/A",
    "forked_evaluator": "assign-skill-design-evaluator",
    "eval_log_path": "eval-log/<plugin>/<date>-score.jsonl",
    "recursive_checks": ["DRY", "Less is More", "Why-driven", "4conditions", "Gotchas", "Progressive Disclosure"]
  },
  "source_traceability": {
    "image_map_checked": "N/A|PASS",
    "evidence": "12-image-extraction-map.md only when source article/image extraction is part of the task",
    "reason": "<required when N/A>"
  },
  "reproducibility_gates": {
    "lint": "PASS|FAIL|N/A",
    "evaluator": "PASS|FAIL|N/A",
    "elegant_review": "PASS|FAIL|N/A",
    "governance": "PASS|FAIL|N/A"
  },
  "rubric_composition_model": {
    "status": "PASS|N/A",
    "ordered_refs": ["ref-skill-design-rubric", "{{DOMAIN_RUBRIC_REFS}}", "references/rubric.json"],
    "merge_strategy": "deep-merge",
    "conflict_policy": "most-specific-wins",
    "composition_hash_evidence": "eval-log/...json",
    "reason": "<required when N/A>"
  },
  "paradigm_analogy_model": {
    "status": "PASS|N/A",
    "primary_analogy": "ESLint plugin|pytest plugin|LSP|Terraform module|Unix command|Hexagonal Architecture",
    "matched_skill_concept": "skill|evaluator|hook|subagent|adapter|rubric",
    "limits": ["<where analogy breaks>"],
    "placement_decision": "<final placement based on canonical docs>",
    "reason": "<required when N/A>"
  },
  "output_routing_model": {
    "status": "PASS|N/A",
    "task_kind": "{{TASK_KIND}}",
    "payload_schema_version": "1.0",
    "route_ref": "plugins/skill-governance-config/config/output-routing.json.example",
    "adapter_registry_ref": "plugins/skill-governance-config/config/adapter-registry.json",
    "fallback": "local",
    "secret_boundary": "keychain-ref-only",
    "reason": "<required when N/A>"
  },
  "variable_contract": [
    {
      "name": "{{PROJECT_ROOT}}",
      "meaning": "対象プロジェクトのルート",
      "default": "実行時 cwd",
      "required": true,
      "not_applicable_when": "対象がプロジェクト外の単一ファイル",
      "source_trace": "user request or cwd"
    }
  ]
}
```

判定ルール:

- `build_flow_coverage` / `doc_coverage` / 完了必須 gate に FAIL が1つでもあれば未完成。
- evidence は実ファイル、frontmatter field、または eval-log のいずれかを指す。
- Hook / MCP / CLI / dynamic injection / pattern_refs を使わない場合も `N/A` または `skip` と理由を残す。空欄にしない。
- update モードでは変更した Step だけでなく、既存 Step が壊れていないことも再判定する。

---

## Phase H: 実装層詳細（B3/C4 パッチ）

### H.1 run-build-skill 引数詳細

| 引数 | 型 | デフォルト | 説明 |
|---|---|---|---|
| `skill_name` | string (required) | — | kebab-case スキル名 |
| `kind` | enum | — | run\|ref\|assign\|wrap\|delegate |
| `mode` | enum | create | create=新規作成 / update=増分改修 |
| `with_subagent` | flag | false | 指定時のみ Step7 の SubAgent 生成を実行 |
| `model` | enum | opus | build-subagent.py に渡すモデル名 |

引数の受け渡し例:
```
Skill(run-build-skill) skill_name=run-my-skill kind=run mode=create with_subagent model=opus
```

### H.2 SubAgent 生成の詳細実装

Step7 (`--with-subagent` 指定時のみ実行):

```bash
# $TARGET_PLUGIN_DIR は対象 plugin の root (例: plugins/<plugin>)。script の既定値 .claude/agents/ は使わない
python3 "$SKILL_DIR/scripts/build-subagent.py" \
  --skill-name "$SKILL_NAME" \
  --skill-md "$OUT_BASE/$SKILL_NAME/SKILL.md" \
  --output-dir "$TARGET_PLUGIN_DIR/agents/" \
  --model "${MODEL:-opus}"
  # 任意: --context-isolation fork|inherit (省略時 assign-* は fork / 他は inherit)
  # 任意: --worktree (Claude Code 公式の isolation: worktree を足す。一時的な git worktree で動かす)
  # 任意: --tools-inherit (tools を省いて全ツール継承。advisor とは組み合わせられず exit 2)
```

`.claude/agents/` への反映は SKILL.md「配置先」の C01 (`sync-native-surfaces.py` の `--apply` → `--check`) だけが行う。

生成される `<対象 plugin>/agents/<skill-name>-subagent.md` の frontmatter (CapabilityManifest `kindAgent` 準拠。tools 宣言の規則は `agent-template.md`「tools 宣言」):
```yaml
---
name: <skill-name>-subagent
description: <SKILL.md の description から自動生成>
kind: agent
version: <SKILL.md の version。無ければ省略し lint が欠落を報告>
owner: <SKILL.md の owner。無ければ省略し lint が欠落を報告>
tools: <allowed-tools からカンマ区切りで自動抽出。無ければ Read>  # --tools-inherit 指定時だけ tools を省き tools-inherit: true
model: opus  # PF-F3-001: デフォルト opus
context_isolation: <--context-isolation。省略時 assign-* は fork / 他は inherit>
isolation: worktree  # --worktree 指定時だけ
---
```

### H.2.5 prompt-creator ループ詳細

起動条件・kind別の resolved policy・provenance は SKILL.md Step 0 / Step 7.5 を正本とする。agent/prompt の本文を生成・更新する場合は prompt-creator を経由する。新規 prompt は Markdown、YAML は既存資産の読み取り互換だけに使う。

`brief.responsibilities[]` の対象 R-id ごとに、Skill ツールで `run-prompt-creator-7layer` を呼ぶ。`--responsibility-id <R-id>`、`--skill-brief <解決済brief>`、`--output <OUT_BASE/skill/prompts/R-id.md>`、`--format md` を渡す。owner_agent があれば manifest の実在する agent パスを `--target-agent` で渡し、発話・自己採点の2節を注入する。Skill 呼出しを Bash の実行コマンドとして扱わない。

1. SubAgent 骨格は `agent-template.md` の7層+2節を満たす。
2. responsibility.id と生成ファイルstemを完全一致させ、7層の責務本文を `.md` に保存する。
3. `lint-agent-prompt-content.py` の agent / prompt 各モードで Layer 5 契約を含む本文を検査する。
4. `lint-agent-prompt-section.py --strict-coverage --brief <brief>` で必要な responsibility anchor と発話・自己採点の充足を検査する。
5. `validate-build-trace.py` で per_responsibility のID・path・SHAと prompt_provenance を検証する。`layer_yaml_path` は既存JSONキー名を維持し、値は新規 `.md` とする。
6. 検査FAILなら原因だけを直し、現契約の反復上限まで再検証する。上限で未達なら停止し、placeholderを成功扱いにしない。

prompt を生成しないことが現契約で許される build は理由と空の per_responsibility を記録する。生成物があるのに optional/skip へ降格することは禁止する。

### H.3 Hook 設定の実装詳細

`.claude/settings.json` に定義された hook の役割と実装:

| Hook | タイミング | スクリプト | 目的 |
|---|---|---|---|
| `PreToolUse` | Write/Edit 前 | `hook-guard-rubric.py` | rubric.json への不正書き込みを deny |
| `PostToolUse` | Write/Edit 後 | `hook-validate-skill-md.py` | SKILL.md の frontmatter を検証 |
| `SubagentStop` | assign-* 終了時 | `hook-verify-evaluator-json.py` | JSON contract 違反を exit 2 でブロック (PF-E2-001) |
| `PreCompact` | context compaction 前 | `hook-handoff.py` | handoff スナップショットを生成 |
| `PostCompact` | context compaction 後 | `hook-post-compact.py` | handoff から状態を復元 (PF-G3-001) |

### H.4 YAML 仕様自動取得の実装詳細

`ref-yaml-spec-fetcher` と GitHub Actions の役割分担:

```text
[GitHub Actions: update-yaml-spec.yml (週次)]
  scripts/build-yaml-spec-cache.py
    ↓
  plugins/harness-creator/skills/ref-yaml-spec-fetcher/references/yaml-spec-cache.md を更新
    ↓
  本文に変化があったときだけ 1 commit & push

[run-build-skill Step 1]
  cache の全文ではなく、生成する kind に要る Source 節だけを読む
    ↓
  03-yaml-frontmatter-reference.md との差分を確認
```

### H.5 evaluator ペア生成

generator として作った Skill に対し、`--with-evaluator` 指定時または
`brief.generate_pair_evaluator=true` の場合だけ対称 evaluator を生成する。
`jq` は使わず Python 標準ライブラリで brief を読む。

```bash
GEN_PAIR=$(python3 -c "import json; b=json.load(open('$BRIEF_PATH')); print('true' if b.get('generate_pair_evaluator') else 'false')")
if [[ "$WITH_EVALUATOR" == "true" ]] || [[ "$GEN_PAIR" == "true" ]]; then
  PAIR_NAME="assign-${SKILL_NAME#run-}-evaluator"
  RUBRIC_CSV=$(python3 -c "import json; print(','.join(json.load(open('$BRIEF_PATH')).get('rubric_refs',[])))")
  python3 "$SKILL_DIR/scripts/render-frontmatter.py" \
    --name "$PAIR_NAME" --kind assign \
    --template "$SKILL_DIR/templates/assign-evaluator.md" \
    --brief "$BRIEF_PATH" \
    --pair "$SKILL_NAME" \
    --rubric-refs "$RUBRIC_CSV" \
    --out "$OUT_BASE/$PAIR_NAME/SKILL.md"
  python3 "$SKILL_DIR/scripts/set-frontmatter-field.py" \
    --file "$OUT_BASE/$SKILL_NAME/SKILL.md" --key pair --value "$PAIR_NAME"
fi
```

### H.6 Hook 配線生成

Hook 統合スキルでは `brief.hook_events` から skeleton と settings proposal を生成する。
settings.json は権限設定を含むため自動 merge しない。

```bash
HOOK_EVENTS=$(python3 -c "import json; print(' '.join(json.load(open('$BRIEF_PATH')).get('hook_events',[])))")
if [[ "$WITH_HOOKS" == "true" ]] || [[ -n "$HOOK_EVENTS" ]]; then
  for event in $HOOK_EVENTS; do
    python3 "$SKILL_DIR/scripts/render-hook-skeleton.py" \
      --skill-name "$SKILL_NAME" --event "$event" \
      --out "scripts/hook-${SKILL_NAME}-$(echo "$event" | tr 'A-Z' 'a-z').py"
  done
  python3 "$SKILL_DIR/scripts/render-settings-proposal.py" \
    --skill-name "$SKILL_NAME" --brief "$BRIEF_PATH" \
    --out ".claude/settings.proposal.json"
fi
```

### H.7 ナレッジループ注入の詳細手順

SKILL.md Step 10 (`--with-knowledge` or `brief.knowledge_loop`) の実行手順。正本仕様は `Skill(ref-knowledge-loop)` (構築編+運用編)。

1. `ref-knowledge-loop` を Read し、`brief.knowledge_loop.pattern`(`index-search` | `router-registry`)を確定(未指定なら §パターン選択フローで決定)。
2. `templates/knowledge-skeleton/<pattern>/` を `$OUT_BASE/$SKILL_NAME/knowledge/` へ curated seed として展開し、`scripts/{search_knowledge,build_index,record_usage,add_entry}.py` と正本 `scripts/build-external-intelligence.py` を生成先 `scripts/` へコピーする。前4本は seed の検索・整合性・検索品質、後者だけが runtime 観測の正本である。
3. `render-combinators.py --with-knowledge` で SKILL.md に `## ナレッジループ` 節と frontmatter `knowledge_loop` ブロックを決定論注入する。`contract_version: 1` / `runtime_store: external-intelligence-v1` / `runtime_scope: project` を固定し、installed plugin/skill package 内へ runtime データを書かない。
4. frontmatter `knowledge_loop` 記述子に `consult_at: ["runtime"]` が入る。project scope は Git worktree 間で共有する Git common dir、非 Git は `<project>/.harness/`、user scope は plugin data / XDG state に解決する。Codex/Claude は同じ event log/index を読む。
5. Step 4 の `lint-knowledge-loop.py` で KL-001..008 を検査する。KL-008 は新世代 contract の必須キーと、生成先 `build-external-intelligence.py` が正本 engine と byte/SHA-256 同一であることを fail-closed で照合する。

> **Loop B (harness-creator 自己適用)**: `plugins/harness-creator/knowledge/` と `lessons-learned/` はレビュー済み seed/昇格先であり runtime sink ではない。未検証の観測は external-intelligence state だけに置き、同一/高類似は統合、曖昧類似は明示解決、2つの独立 evidence source+別文脈での helpful reuse+承認者/承認証跡を満たしたものだけを curated seed/rule へ昇格する。

---

## Phase I: Capability 7 kind 分岐手順

`run-build-skill` は Capability 統一抽象により skill 以外の 6 種 (agent / hook / command / plugin-composition / prompt / workflow) も同一エントリで構築する。既存「skill のみ」手順 (Phase 0〜H) は **kind=skill** 配下のサブフローとして保持し、本節はそれ以外を扱う。

### I.0 共通事前条件 (全 kind)

1. `brief.kind` (または引数 `kind`) を確定。7 kind 以外なら exit 1。
2. `references/capability-manifest.schema.json#/definitions/commonCore.required` を唯一の必須項目集合として frontmatter を生成する。任意項目を必須化する別の表を置かない。
3. kind 別 skeleton を選択 (下表)。
4. `validate-build-trace.py` に `capability_kind` フィールドを記録する。

### I.1 kind 別 skeleton と検証コマンド

| kind | skeleton | 出力先パターン | 主検証コマンド |
|---|---|---|---|
| skill | `templates/{run,ref,assign-generator,assign-evaluator,wrap,delegate}.md` | `plugins/<plugin>/skills/<name>/SKILL.md` | `lint-skill-name.py` / `lint-skill-description.py` / `lint-skill-tree.py` / `validate-frontmatter.py` |
| agent | `templates/agent-skeleton.md` | `plugins/<plugin>/agents/<name>.md` | `lint-agent-prompt-section.py` / `validate-frontmatter.py` |
| hook | `templates/hook-skeleton.md` | `plugins/<plugin>/hooks/<name>.{py,md}` | `lint-script-frontmatter.py` / `validate-frontmatter.py` |
| hook (skill-local) | 同上 | `plugins/<plugin>/skills/<skill>/hooks/<name>.{py,md}` も正式許容。ただし plugin.json からの配線パスと一致させること | 同上 |
| command | `templates/command-skeleton.md` | `plugins/<plugin>/commands/<name>.md` | `lint-command-md.py` (未実装・実体なしのため起動しない) / `validate-frontmatter.py` |
| plugin-composition | `templates/plugin-composition-skeleton.yaml` | `plugins/<plugin>/plugin-composition.yaml` | `lint-plugin-composition.py` + `validate-build-trace.py --bundle <plugin-composition.yaml>` (SemVer / 実在ref / endpoint / exact重複 / DAGをfail-closed) |
| prompt | `templates/prompt-skeleton.md` のmanifest殻 + prompt-creatorの7層本文 | `plugins/<plugin>/prompts/<name>.md` | 下記のkind=prompt合成検証（本文とmanifestの検査を分離） |
| workflow | `templates/workflow-skeleton.md` | `plugins/<plugin>/workflows/<name>.md` | `lint-workflow-md.py` (未実装・実体なしのため起動しない) / `validate-frontmatter.py` |

### I.2 共通検証ステップ

全 kind 共通で以下を実行する。

```bash
GOV_LINT_DIR="$(python3 "$PLUGIN_ROOT/scripts/extract-plugin-root.py" skill-governance-lint)" || exit $?
python3 "$GOV_LINT_DIR/scripts/validate-frontmatter.py" "$OUT_BASE/<kind-relative-path>"
python3 "$SKILL_DIR/scripts/validate-build-trace.py" eval-log/skill-build-trace.json

# kind=plugin-composition では上記に加え、公開bundle validatorを必須実行
python3 "$SKILL_DIR/scripts/validate-build-trace.py" --bundle "$OUT_BASE/plugin-composition.yaml"
```

`plugin-composition` は当該kind lintと `--bundle` の両方がexit 0になるまで次phaseへ進まない。実在しないCLI引数へのフォールバックは行わない。

### kind=prompt の合成検証

`templates/prompt-skeleton.md` はmanifestの殻であり、殻だけでは完成したpromptにならない。

- prompt-creatorが生成した純粋な7層Markdown本文を、生成先のskill-local `skills/<skill>/prompts/<R-id>.md` で `lint-agent-prompt-content.py --mode prompt --plugins-dir <生成先plugin>` に通す。このmodeはfrontmatterを拒否するため、manifest付き完成ファイルを直接渡さない。
- 本文をmanifest殻へ合成する際はLayerの参照先anchorを実在する見出しに対応付ける。authoring本文と合成後本文（manifest除去）のSHAを一致させ、異なれば停止する。
- 合成後の `plugins/<plugin>/prompts/<name>.md` について、frontmatterを `validate-frontmatter.py <完成ファイル>`（kind=promptを自動判定）、本文をprompt-creatorの `verify-completeness.py --input <完成ファイル>` / `validate-prompt.py --phase prompt --input <完成ファイル>` で検証する。実在するpublic CLIの引数を使い、いずれも非0なら停止する。
- authoring本文・合成先path・両本文SHA・各検査結果をtraceへ記録する。合成によって本文検査やprompt_provenanceを迂回しない。

### I.3 既存 skill 手順との関係

- 引数 `kind` を省略、または `kind ∈ {run, ref, assign, wrap, delegate}` の場合は **kind=skill** として Phase 0〜H をそのまま実行する。
- skill 以外も Phase I.0 → I.1 → I.2 を実行する。agent/prompt の本文生成・更新では SKILL.md Step 0 と Step 7.5 の prompt-creator 経由と provenance 検証を省略しない。その他の skill 専用手順の適用範囲は現在の kind 契約に従う。
- 全 kind で `eval-log/skill-build-trace.json` の `capability_kind` フィールドに kind 名を必ず記録する。
