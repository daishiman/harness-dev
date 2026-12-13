---
name: run-notion-intake-publish
description: 公開 pipeline を実行して intake 成果物を Notion へ初回公開したいとき、ヒアリングをやり直さず Notion 側だけを更新して再公開したいときに使う。
allowed-tools:
  - Read
  - Write
  - Bash
kind: run
goal_seek:
  engine: inline
  fork: inline
disable-model-invocation: false
user-invocable: true
effect: external-mutation
external_mutation_guard: {runtime_ref: "plugin:skill-governance-adapters/scripts/build-external-mutation-guard.py", flow: "preview-confirm-authorize-execute-v1"}
source: plugins/skill-intake
source-tier: internal
last-audited: 2026-05-22
audit-trigger: monthly
hierarchy_level: L1
rubric_refs:
  - references/republish-contract.md
responsibility_refs:
  - references/republish-contract.md
  - references/abstraction-contract.md
schema_refs: []
manifest: references/resource-map.yaml
role_suffix: null
owner: team-platform
since: 2026-05-20
version: 0.1.0
feedback_contract: # per-skill 評価基準(SSOT=scripts/feedback_contract_ssot.py)
  activation_state: semantic_evaluator_started
  max_iterations: 3
  criteria:
    - id: IN1
      loop_scope: inner
      text: 単一発火点が機構として守られ、本 skill の Steps が publish パイプとして intake_publish_pipeline.py のみを起動し render_notion_page.py / publish_notion_page.py を直接呼ばないこと(render/quality_gate/publish の重複実装も無いこと)を lint で機械検証できる。
      verify_by: lint
    - id: IN2
      loop_scope: inner
      text: 再公開が update 専用の冪等動作になり、--revise + page_id_consistency(notion-url.txt 期待値との一致検査)+ page_id 解決不能時の exit 51 により、同一 intake/manifest を複数回起動しても新規ページを量産せず既存 page_id を保ったまま更新されることを pipeline の exit code/quality_gate で機械検証できる。
      verify_by: script
    - id: OUT1
      loop_scope: outer
      text: スキル全体がユーザ目的(ヒアリングをやり直さず Notion 側だけを安全に再公開し、canonical=output/<hint> 修正→派生 view 更新のループを page_id 破壊なく回す)を最適に反映し、wrapper としての責務(副作用前検査→単一発火点起動→exit code 伝搬、aggregator/fidelity-guard との境界、All-or-Nothing/Keychain/読み取り専用の各契約)が目的に対し過不足ないこと。
      verify_by: elegant-review
artifact_delivery: artifact-delivery-v1
runtime_root_policy: host-skill-path
---

# run-notion-intake-publish

## Runtime root contract

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Codeでは `CLAUDE_PLUGIN_ROOT` をplugin rootとして使用する。
- Claude Code以外 (Codex・Antigravity・Grok) ではホストが提示したこの `SKILL.md` のabsolute pathから、plugin manifest (`.claude-plugin/`・`.codex-plugin/`・`.antigravity-plugin/` のいずれかの `plugin.json`) を持つ祖先を上方探索して論理 `PLUGIN_ROOT` を解決する。
- `cwd` からplugin rootを推測せず、literal placeholderをshellへ渡さない。各shell invocation内で解決済みabsolute pathを `PLUGIN_ROOT` に設定する。
- `prompts/` 配下はこのowner Skill契約を継承する。

## Purpose & Output Contract

`run-skill-intake` が作った `output/<hint>/` 一式を、ヒアリングをやり直さず Notion 側だけ公開・再公開する wrapper。初回の公開も workflow-manifest P10 から本 skill へ委譲される。公開は `scripts/intake_publish_pipeline.py` (単一発火点) を 1 回起動して行う。

- 起動: `/intake-publish` コマンドまたは上位 skill から引数を付けて呼び、外部変更は下記の receipt フローで確認を得てから実行する。判断は script の exit code に従い、`prompts/` と `schemas/` は持たない。
- 入力: `<skill-name-hint> [--page-url <url>|--page-id <id>] [--database-id <db_id>]`。`output/<hint>/intake.json` と `output/<hint>/notion-manifest.json` が既にあること。
- 出力: pipeline が `output/<hint>/` に `notion-blocks.json`・`notion-publish-result.json`・`notion-url.txt`・`notion-log.json` を書く。
- 完了: pipeline が exit 0 で、`notion-url.txt` に有効な URL がある。exit 1・2・44・51 の意味と呼び出し元の扱いは `references/republish-contract.md`。

## Key Rules

1. 単一発火点: 公開は `intake_publish_pipeline.py` からだけ起動する。`render_notion_page.py`・`validate-notion-fidelity.py`・`publish_notion_page.py` を本 skill から直接呼ばず、render・fidelity・quality_gate・publish を実装し直さない。単一発火点の定義は `../run-skill-intake/SKILL.md` の「単一発火点」項。
2. 公開だけを行う: ヒアリング・図解生成・JSON 整形は `run-skill-intake` の責務。初回か再公開かは、pipeline を起動する前に成果物の有無で分ける (「pipeline 起動」節)。
3. All-or-Nothing: `verify_notion_assets.py` を通らなければ止める。PNG が 1 枚でも欠ければ公開しない。
4. Secret-Out-of-Repo: トークンは Keychain からだけ取る。環境変数・CLI 引数・`.env` に載せない。公開の前に secret-scrub で `output/` を走査し、検知したら止める。
5. 入力は読み取り専用: `intake.json`・`notion-manifest.json` を書き換えない。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物またはremote mutation previewをmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方またはpreview receiptを提示してからaccept-as-is/diagnoseを記録する。accept-as-isはmutationを実行せずhandoff完了とし、後続sectionを実行しない。

本 skill のこの段階の preview は読み取り専用の下見で、「副作用前検査」節の結果と、pipeline へ渡す argv・対象 page (`--page-id`・`--page-url`・`notion-url.txt` のどれか。無ければ初回 create) を示す。中央 guard の `preview` はここでは呼ばず、diagnose が記録された後に Post-choice の receipt flow でだけ呼ぶ。

## Post-choice selected improvement execution

以下の既存workflow・goal-seek・評価・修正sectionおよびexternal mutation safety wrapperはdiagnoseが記録されて`semantic_evaluator_started`へ遷移した場合だけ実行する。actual mutationはcanonical preview→hook-confirm→authorize→execute wrapperだけを通し、release/exhaustiveは別の明示eventを必要とする。

<!-- external-mutation-guard-cli:v1 -->
### Canonical external mutation receipt flow (mandatory)

Never execute the external mutation argv directly. Replace every angle-bracket placeholder
with the reviewed value from this run; the central CLI fails closed on missing/invalid values.

Resolve the guard plugin root once, before `preview`. An installed plugin cannot reach a sibling
plugin as `<plugin root>/..`, so never guess that path:

```bash
python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/scripts/extract-plugin-root.py" skill-governance-adapters
```

Use the printed absolute path as `<GUARD_PLUGIN_ROOT>` in `preview`, `authorize` and `execute`
(other Bash is blocked while the confirmation is pending, so do not resolve it again).
If the resolver exits non-zero, stop without any external mutation and tell the user to install
the `skill-governance-adapters` plugin.

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" preview --project-root "$PWD" --entrypoint-ref "plugin:<PLUGIN_NAME>/skills/<SKILL_NAME>/SKILL.md" --target-scope "<TARGET_SCOPE>" --diff-summary "<DIFF_SUMMARY>" --side-effect-summary "<SIDE_EFFECT_SUMMARY>" --command-json '<MUTATION_ARGV_JSON>'
```

Present that official preview output to the user. Only the exact user reply printed by `preview`
may trigger the registered `hook-confirm` producer. Then use the two returned receipt paths:

```bash
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" authorize --project-root "$PWD" --preview-receipt "<PREVIEW_RECEIPT_PATH>" --confirmation-receipt "<CONFIRMATION_RECEIPT_PATH>"
python3 "<GUARD_PLUGIN_ROOT>/scripts/build-external-mutation-guard.py" execute --project-root "$PWD" --authorization-receipt "<AUTHORIZATION_RECEIPT_PATH>" --command-json '<MUTATION_ARGV_JSON>'
```

Do not use an auto-approval flag or invoke the mutation command outside this receipt flow.
<!-- /external-mutation-guard-cli:v1 -->

## 既存スキルとの責務境界

| Skill / Script | 責務 | 本スキルとの境界 |
|---|---|---|
| `run-skill-intake` | ヒアリング・5 軸抽出・図解 | publish は初回含め workflow-manifest P10 が本 skill へ委譲。初回=intake.json `notion_target` 翻訳 / 再公開=`--revise` (pipeline 起動局面の分岐) |
| `assign-notion-fidelity-evaluator` | 公開直前の構造粒度検証 | pipeline が render の後に内部で走らせ、pass 以外 (warn も) は exit 2 で止める。本 skill から別に呼ばない |
| `intake_publish_pipeline.py` | verify_assets → render → fidelity_guard → quality_gate → publish の単一発火点 | 本 skill は引数を整えて 1 回起動するだけ |

## Responsibilities (1 layer / wrapper)

| ID | 名前 | スコープ | LLM responsibility |
|---|---|---|---|
| R1 | republish-dispatch | 副作用前検査 → `intake_publish_pipeline.py` 起動 → exit code を呼び出し元へ伝搬 | なし (pure script orchestration) |

## 実行局面（依存のある部分は直列）

### 引数正規化

```bash
HINT=""
PAGE_ID=""
PAGE_URL=""
DATABASE_ID=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --page-id) shift; PAGE_ID="${1:-}" ;;
    --page-url) shift; PAGE_URL="${1:-}" ;;
    --database-id) shift; DATABASE_ID="${1:-}" ;;
    --*) echo "unknown option: $1" >&2; exit 2 ;;
    *) if [ -z "$HINT" ]; then HINT="$1"; else echo "unexpected arg: $1" >&2; exit 2; fi ;;
  esac
  shift
done
test -n "$HINT" || { echo "skill-name-hint is required"; exit 2; }
```

### precondition 検査

```bash
test -f "output/$HINT/intake.json"          || { echo "intake.json not found";          exit 2; }
test -f "output/$HINT/notion-manifest.json" || { echo "notion-manifest.json not found"; exit 2; }
```

### 副作用前検査 (secret-scrub / Keychain / Schema / Assets)

```bash
PLUGIN_ROOT="${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}"
bash "$PLUGIN_ROOT/hooks/pre-publish-secret-scrub.sh" </dev/null
python3 "$PLUGIN_ROOT/scripts/validate-notion-ready.py" --check-api
python3 "$PLUGIN_ROOT/scripts/verify_notion_schema.py" --on-conflict skip-warn ${DATABASE_ID:+--database-id "$DATABASE_ID"}
python3 "$PLUGIN_ROOT/scripts/verify_notion_assets.py" "output/$HINT/notion-manifest.json"
```

どれかが 0 以外で終わったら、そこで止める。exit の一覧は `references/republish-contract.md`。

- secret-scrub は project root の `output/` 配下の `.json`・`.md`・`.txt` からトークンに見える文字列を探し、見つけたら exit 2 を返す。Claude Code では同じ script が PreToolUse hook として pipeline の起動時にも走る。hook の無い製品ではこの行だけが走査になる。
- `validate-notion-ready.py --check-api` が通ったら、トークンは確認済みとして扱い、利用者に再入力を求めない。exit 44 のときだけ Keychain の登録を案内する (`../../references/keychain-setup.md`)。

### pipeline 起動 (唯一の publish 発火点)

```bash
# 再公開 (notion-url.txt / notion-publish-result.json 等が実在) は update 専用 --revise で
# create を禁止する (page_id 解決不能なら pipeline が exit 51。新規ページ量産を構造的に封鎖)。
# 初回 (上記いずれも不在) は --revise を付けず、pipeline が intake.json の notion_target
# (mode=create-explicit かつ allow_create=true) を読み --allow-create 相当へ翻訳する (P10 委譲)。
if [ -z "$PAGE_URL" ]; then
  PAGE_URL="$(cat "output/$HINT/notion-url.txt" 2>/dev/null || true)"
fi
MODE_ARGS=()
if [ -n "$PAGE_ID" ] || [ -n "$PAGE_URL" ] || [ -f "output/$HINT/notion-publish-result.json" ]; then
  MODE_ARGS+=(--revise)
fi
EXTRA_ARGS=()
[ -n "$DATABASE_ID" ] && EXTRA_ARGS+=(--database-id "$DATABASE_ID")
[ -n "$PAGE_ID" ] && EXTRA_ARGS+=(--page-id "$PAGE_ID")
[ -n "$PAGE_URL" ] && EXTRA_ARGS+=(--page-url "$PAGE_URL")
# Construct <MUTATION_ARGV_JSON> from the resolved intake_publish_pipeline.py, --intake, --manifest, MODE_ARGS and EXTRA_ARGS; pass it only to the canonical receipt flow above.
```

pipeline は verify_assets → render → fidelity_guard → quality_gate → publish の順に走り、どこかが 0 以外なら止まって `notion-log.json` に失敗した段を書く。fidelity_guard は `assign-notion-fidelity-evaluator` の `validate-notion-fidelity.py` で、render の後に pipeline の中で走り、verdict が pass 以外 (warn も) なら exit 2 で Notion API へ進まない。トークンは `notion_http.py` が Keychain から都度取る。

再公開では `--revise` により、既存 `notion-publish-result.json` の page_id が期待値 (notion-url.txt) と一致するかを quality_gate が検査し (page_id_consistency)、別ページへの化け (orphan) を publish の前に FAIL させる。初回は pipeline が intake.json の `notion_target` を読み、`mode=create-explicit` かつ `allow_create=true` のときだけ create を許す (それ以外は exit 51 で止まる)。

別 sink へ流用するときの差し替え点 (`sink_pipeline_script`・`secret_keychain_label`・`manifest_filename`・`on_schema_conflict` など) は `references/abstraction-contract.md`。

## ゴールシーク実行

呼び出し元 (人間 or 上位 skill) が「再公開を完遂できたか」を自己判定するための
3 層プロトコル。本 skill は wrapper のため LLM の自由裁量は持たず、各層は
script exit code と成果物ファイル存在で機械判定する。

### Goal (達成すべきゴール)

`output/<hint>/notion-url.txt` に有効な Notion URL が書かれ、`notion-log.json` の
`status` が `published` で、対応する Notion ページが update mode で同一 `page_id`
を保ったまま最新 intake/manifest を反映していること。再公開は冪等であり、
同一 intake/manifest で複数回起動しても新規ページを増やさず既存ページを更新する。

### Why (なぜそのゴールか)

intake 成果物は canonical source として `output/<hint>/` 配下で管理され、Notion は
読み手向けの派生 view。view を作り直すたびに `page_id` を変えると外部参照
リンクが破壊されるため、再公開は常に「同一 page を update する」契約を採る。
これにより canonical 修正 → 再公開のループが安全に回り、ヒアリング工程を再消費
しない (aggregator 責務との重複排除)。

### Checklist (機械判定可能な完了条件)

| # | 検査 | 合格基準 |
|---|---|---|
| 1 | pipeline exit code | `intake_publish_pipeline.py` が exit 0 |
| 2 | URL ファイル | `output/<hint>/notion-url.txt` が非空かつ `https://www.notion.so/` で始まる |
| 3 | ログ status | `output/<hint>/notion-log.json` の `status == "published"` |
| 4 | page_id 不変 | `notion-publish-result.json.page_id` が前回値と一致 (初回除く) |
| 5 | 副作用前検査 | secret-scrub / Keychain / schema / assets の 4 検査がすべて exit 0 |
| 6 | 再公開拒否ルール非該当 | `references/republish-contract.md` の拒否条件全て非該当 |

いずれか不合格なら exit code (1=skip / 2=hard-fail) を呼び出し元へ伝搬し停止。

## Gotchas

1. 初回 publish も成果物確定後に: 図解生成・JSON 整形は run-skill-intake (P1-P9) の
   責務で、publish は初回含め workflow-manifest P10 が本 skill へ委譲する。初回
   (notion-url.txt 等不在) は pipeline が intake.json の `notion_target` 翻訳で create を許可する。
2. fidelity を公開の前に別に回さない: pipeline が render の後に走らせ、warn でも exit 2 で止まる。
   止まったら `output/<hint>/fidelity-report.md` を読み、`/intake-revise` で section を埋めてから同じコマンドをやり直す。
3. トークンは Keychain のみ: `.env` / CLI 引数 / shell history へ載せない。
   うっかり `NOTION_TOKEN=xxx python3 ...` と打つと監査で落ちる。
4. silent-fail 禁止: pipeline は失敗時も `notion-log.json` を書く。読まずに retry しない。
5. 初回 publish 失敗時の回復: 失敗時は `notion-url.txt` を書かない (成功 URL 確定時のみ) ため、
   `notion-log.json` で原因を解消したのち同じコマンドを再実行すれば初回翻訳経路が自動回復する。
6. guard の pending を閉じる: guard の `preview` の後で公開をやめたときや、pipeline が 0 以外で終わったときは
   pending が残り、preview から 900 秒間は receipt flow 以外の Bash が止まる。guard の `cancel`
   (`--project-root "$PWD" --preview-receipt "<PREVIEW_RECEIPT_PATH>"`) で閉じる。止められたときの deny 文に、そのまま使えるコマンドが出る。

## Additional Resources (Progressive Disclosure)

| 用途 | パス | when_to_read |
|---|---|---|
| 入力前提と exit 規約 | `references/republish-contract.md` | 起動前の前提条件 / exit code を確認するとき |
| 量産差し替え点 | `references/abstraction-contract.md` | 別 sink (Confluence 等) に流用するとき |
| Notion API 正本 | `../../references/notion-integration.md` | Notion property 名 / 認可フローを確認するとき |
| Keychain セットアップ | `../../references/keychain-setup.md` | トークン登録手順を確認するとき |
| 秘密情報の走査 | `../../hooks/pre-publish-secret-scrub.sh` | secret-scrub の検知パターンを確かめるとき |
| 読み順マップ | `references/resource-map.yaml` | references 全体の Progressive Disclosure 地図 |

## 関連スキル

- `run-skill-intake` — 上流工程 (workflow-manifest P10 で初回含む publish を本 skill へ委譲)
- `assign-notion-fidelity-evaluator` — 公開直前の構造粒度ガード。pipeline が render の後に走らせ、pass 以外で止める (本 skill から別に呼ばない)
- `run-intake-revise` (`/intake-revise`) — fidelity で止まったときに section を埋める
