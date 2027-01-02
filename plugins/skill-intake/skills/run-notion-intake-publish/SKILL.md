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
last-audited: 2026-12-15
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
version: 0.1.1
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

`run-skill-intake` が作った `output/<hint>/` 一式を、ヒアリングをやり直さず Notion へ公開・再公開する wrapper。初回の公開も workflow-manifest P10 から本 skill へ委譲される。公開は `scripts/intake_publish_pipeline.py` (単一発火点) を 1 回起動して行う。

- 起動: `/intake-publish` コマンドまたは上位 skill から引数を付けて呼ぶ。外部変更は下記の receipt flow で確認を得てから実行し、判断は script の exit code に従う。
- 入力: `<skill-name-hint> [--page-url <url>|--page-id <id>] [--database-id <db_id>]`。`output/<hint>/intake.json`・`output/<hint>/notion-manifest.json` が既にあること。intake.json が公開写し (Phase 9 の phase 成果物の経路が書く `publication` か、旧形式の `legacy_publication` を持つ) でなければ `output/<hint>/context.json` (Phase 9 が組み立てた render の入力) も要る。pipeline は Notion ブロックの render と fidelity 検査を、公開写しなら intake.json 自体から、そうでなければ intake.json の隣の context.json から行い、quality_gate と publish には intake.json を使う。
- 出力: pipeline が `output/<hint>/` に次を書く。
  - `notion-blocks.json`: render の結果
  - `fidelity-report.json`・`fidelity-report.md`: fidelity_guard の判定 (`verdict`) と理由
  - `notion-publish-result.json`: page_id・url・database_id・mode・published_at と、送った intake の SHA-256 (`published_input_sha256`)。初回の create では POST の直後に書く
  - `notion-url.txt`: 公開が成功したときだけ書く
  - `notion-log.json`: 成功でも失敗でも書く。失敗した段は `stage` に入る。公開できたときは、送った intake の SHA-256 (`published_input_sha256`) と、この公開が表す `intake.json` の SHA-256 (`intake_sha256`) も入る。公開に至らなかった記録では両方とも空
  - `notion-rollback.json`: 再公開のときだけ書く、更新を戻すための復元記録 (「復元記録の扱い」節)
  - project root の `eval-log/` の記録: 接続検査 (`verify_notion_schema.py`) が書く `eval-log/notion-conflicts.json` (DB スキーマの差分) と、接続検査と publish が書く `eval-log/db-id-resolution.json` (DB の解決)
- 完了: pipeline が exit 0 で、`notion-url.txt` に有効な URL がある。exit 0・1・2・3・44・51・52 の意味と呼び出し元の扱いは `references/republish-contract.md`。

## Key Rules

1. 単一発火点: 公開は `intake_publish_pipeline.py` からだけ起動する。`render_notion_page.py`・`validate-notion-fidelity.py`・`publish_notion_page.py` を本 skill から直接呼ばず、render・fidelity・quality_gate・publish を実装し直さない。単一発火点の定義は `../run-skill-intake/SKILL.md` の「単一発火点」項。
2. 公開だけを行う: ヒアリング・図解生成・JSON 整形は `run-skill-intake` の責務。初回か再公開かは、pipeline を起動する前に成果物の有無で分ける (「1. 引数正規化とローカル検査」節)。
3. All-or-Nothing: pipeline の最初の段 verify_assets (`verify_notion_assets.py`) が、PNG の欠落・ハッシュ不一致を exit 1 で止める。1 枚でも欠ければ公開しない。本 skill からは別に呼ばない。
4. Secret-Out-of-Repo: トークンは Keychain からだけ取る。環境変数・CLI 引数・`.env` に載せない。公開の前に secret-scrub で `output/` を走査し、検知したら止める。
5. 入力は読み取り専用: `intake.json`・`context.json` (あれば)・`notion-manifest.json` を書き換えない。

## Pre-choice usable artifact execution

Purpose & Output Contractの最小の実成果物またはremote mutation previewをmain contextで作成する。effect別のparse/open・secret・irreversible・corrupt guardだけを実行し、現物path・digest・開き方またはpreview receiptを提示してからaccept-as-is/diagnoseを記録する。accept-as-isはmutationを実行せずhandoff完了とし、後続sectionを実行しない。

本 skill のこの段階の preview はローカルだけで済む下見で、Notion にも Keychain にも触れない。「1. 引数正規化とローカル検査」節の Bash を 1 回走らせ (precondition・secret-scrub・初回か再公開かの判定)、その出力と、pipeline へ渡す argv・対象 page (`--page-id`・`--page-url`・`notion-url.txt`・`notion-publish-result.json` のどれか。どれも無ければ intake.json の `notion_target` が `mode=update` のときその `page_id`、それも無ければ初回 create) を示す。Notion への接続検査 (「2. 接続検査」節) と中央 guard の `preview` は、diagnose が記録された後に Post-choice でだけ走らせる。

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
| `run-skill-intake` | ヒアリング・5 軸抽出・図解・`output/<hint>/` 一式の組み立て | 本 skill は作られた成果物を読むだけで、作り直さない |
| `assign-notion-fidelity-evaluator` | 公開直前の構造粒度検証 | pipeline が render の後に内部で走らせ、pass 以外 (warn も) は exit 2 で止める。本 skill から別に呼ばない |
| `intake_publish_pipeline.py` | verify_assets → render → fidelity_guard → quality_gate → publish の単一発火点 | 本 skill は引数を整えて 1 回起動するだけ |

## Responsibilities (1 layer / wrapper)

| ID | 名前 | スコープ | LLM responsibility |
|---|---|---|---|
| R1 | republish-dispatch | ローカル検査 → 接続検査 → `intake_publish_pipeline.py` 起動 → exit code を呼び出し元へ伝搬 | なし (pure script orchestration) |

## 実行局面（依存のある部分は直列）

シェル変数は Bash の呼び出しをまたいで残らない。1 の最後に出す値を控え、2 と 3 ではその値で置き換えてから走らせる。

### 1. 引数正規化とローカル検査

`<ARGS>` は `/intake-publish` に渡された引数 (1 つずつ single quote で囲む。URL の `?` や `&` を shell に解釈させない)、`<PLUGIN_ROOT>` は Runtime root contract で解決した absolute path に置き換え、次の block を 1 回の Bash で続けて走らせる。

```bash
set -- <ARGS>
PLUGIN_ROOT="<PLUGIN_ROOT>"
PROJECT_ROOT="$PWD"
HINT=""; PAGE_ID=""; PAGE_URL=""; DATABASE_ID=""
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
test -n "$HINT" || { echo "skill-name-hint is required" >&2; exit 2; }
OUT="output/$HINT"
for f in intake.json notion-manifest.json; do
  test -f "$OUT/$f" || { echo "$OUT/$f not found" >&2; exit 2; }
done
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); sys.exit(0 if isinstance(d,dict) and ("publication" in d or "legacy_publication" in d) else 1)' "$OUT/intake.json" \
  || test -f "$OUT/context.json" \
  || { echo "$OUT/context.json not found (公開写しでない intake.json は Phase 9 が組み立てた context.json が要る)" >&2; exit 2; }
bash "$PLUGIN_ROOT/hooks/pre-publish-secret-scrub.sh" </dev/null || exit 2
python3 -c 'import glob,json,os,sys
held = []
for path in sorted(glob.glob(os.path.join(sys.argv[1], "notion-rollback*.json"))):
    if path.endswith((".resolved.json", ".superseded.json")):
        continue
    try:
        status = json.load(open(path, encoding="utf-8")).get("status")
    except (OSError, ValueError, AttributeError):
        status = "unreadable"
    if status in ("in_progress", "needs_recovery", "unreadable"):
        held.append(f"{path}: {status}")
for line in held:
    print(f"未解決の復元記録: {line}", file=sys.stderr)
sys.exit(1 if held else 0)' "$OUT" || exit 1
if [ -z "$PAGE_ID" ] && [ -z "$PAGE_URL" ]; then
  PAGE_URL="$(cat "$OUT/notion-url.txt" 2>/dev/null || true)"
fi
HAS_RESULT="$(python3 -c 'import json,os,sys
path = sys.argv[1]
if os.path.exists(path):
    try:
        d = json.load(open(path, encoding="utf-8"))
        print("yes" if isinstance(d, dict) and (d.get("page_id") or d.get("id")) else "")
    except (OSError, ValueError):
        print("unreadable")' "$OUT/notion-publish-result.json")" || exit 2
if [ -z "$PAGE_ID" ] && [ -z "$PAGE_URL" ] && [ -z "$HAS_RESULT" ]; then
  PAGE_ID="$(python3 -c 'import json,sys; t=json.load(open(sys.argv[1],encoding="utf-8")).get("notion_target"); print(t.get("page_id") or "" if isinstance(t,dict) and t.get("mode")=="update" else "")' "$OUT/intake.json")" || exit 2
fi
MODE=create
if [ -n "$PAGE_ID" ] || [ -n "$PAGE_URL" ] || [ -n "$HAS_RESULT" ]; then
  MODE=revise
fi
printf 'PROJECT_ROOT=%s\nPLUGIN_ROOT=%s\nHINT=%s\nMODE=%s\nPAGE_ID=%s\nPAGE_URL=%s\nDATABASE_ID=%s\n' \
  "$PROJECT_ROOT" "$PLUGIN_ROOT" "$HINT" "$MODE" "$PAGE_ID" "$PAGE_URL" "$DATABASE_ID"
```

0 以外で終わったら、そこで止める。

- secret-scrub は project root の `output/` 配下の `.json`・`.md`・`.txt` からトークンに見える文字列を探し、見つけたら一致した場所 (file:line) だけを stderr に出して exit 2 を返す。一致した値は出さない (会話と transcript に秘密を写さないため)。Claude Code では同じ script が PreToolUse hook として guard の `preview`・`execute` にも走る。hook の無い製品ではこの行だけが走査になる。
- 復元記録の検査は `output/<hint>/notion-rollback*.json` を全部読む。本 skill の `notion-rollback.json` も `/intake-revise` の `notion-rollback-<rev>.json` も同じページの更新の記録で、publish が自分で確かめるのは渡された 1 つだけだから。名前が `.resolved.json`・`.superseded.json` で終わる記録は片付け済みとして飛ばし、`in_progress`・`needs_recovery`・読めない記録が 1 つでもあれば、ファイル名を出して exit 1 で止める (「復元記録の扱い」節)。
- `MODE=revise` は公開の痕跡 (`--page-id`・`--page-url`・中身のある `notion-url.txt`・`page_id` か `id` を持つ `notion-publish-result.json`) があるときと、痕跡が無く intake.json の `notion_target` が `mode=update` のとき (その `page_id` を `PAGE_ID` にする。Phase 9 が利用者の指定した page を update 専用で書いたもので、create へ倒さない)。`MODE=create` はどれも無いとき。痕跡は pipeline の初回の判定 (`_has_publish_artifact`) と同じく中身で見る。page_id の無い result は前回の失敗の残りとして痕跡にせず (再実行で初回の create に戻れる)、読めない result は痕跡として扱う (create へ倒さない)。

### 2. 接続検査 (Post-choice、guard の preview の前)

`<PLUGIN_ROOT>` と `<DATABASE_ID>` を 1 の出力の値に置き換えて走らせる (`DATABASE_ID` が空なら空のまま)。

```bash
PLUGIN_ROOT="<PLUGIN_ROOT>"
DATABASE_ID="<DATABASE_ID>"
python3 "$PLUGIN_ROOT/scripts/validate-notion-ready.py" --check-api || exit $?
set --
if [ -n "$DATABASE_ID" ]; then set -- --database-id "$DATABASE_ID"; fi
python3 "$PLUGIN_ROOT/scripts/verify_notion_schema.py" --on-conflict skip-warn "$@"
```

0 以外で終わったら、そこで止める。exit の一覧は `references/republish-contract.md`。

- `validate-notion-ready.py --check-api` が通ったら、トークンは確認済みとして扱い、利用者に再入力を求めない。exit 44 のときだけ Keychain の登録を案内する (`../../references/keychain-setup.md`)。exit 3 は `mmdc` (Mermaid CLI) が無いとき。
- exit 2 では停止し、stderr が示す Notion の設定ファイル・DB ID・利用テナントの資格情報参照設定を確認する。
- `verify_notion_schema.py --on-conflict skip-warn` は DB の property の差分があっても exit 0 で、差分は `eval-log/notion-conflicts.json` に残る。差分で止めたいときは `--on-conflict fail-stop` にする (blocking な差分で exit 1)。

### 3. pipeline 起動 (唯一の publish 発火点)

1 の出力の値で次の argv を組み、上の receipt flow の `preview` と `execute` の `--command-json '<MUTATION_ARGV_JSON>'` にだけ渡す。argv を自分で直接実行しない。

初回 (`MODE=create`):

```text
MUTATION_ARGV_JSON='["python3", "<PLUGIN_ROOT>/scripts/intake_publish_pipeline.py", "--intake", "<PROJECT_ROOT>/output/<HINT>/intake.json", "--manifest", "<PROJECT_ROOT>/output/<HINT>/notion-manifest.json"]'
```

再公開 (`MODE=revise`): 初回の argv の末尾に `"--revise"` を足し、値があるものだけ `"--page-id", "<PAGE_ID>"` と `"--page-url", "<PAGE_URL>"` を足す。

```text
MUTATION_ARGV_JSON='["python3", "<PLUGIN_ROOT>/scripts/intake_publish_pipeline.py", "--intake", "<PROJECT_ROOT>/output/<HINT>/intake.json", "--manifest", "<PROJECT_ROOT>/output/<HINT>/notion-manifest.json", "--revise", "--page-url", "<PAGE_URL>"]'
```

- どちらも `DATABASE_ID` が空でなければ `"--database-id", "<DATABASE_ID>"` を足す。
- 角括弧の値はすべて 1 の出力の absolute path と値に置き換える。argv は shell を通らないので、`$PWD` や `$HINT` のような変数を残さない。
- 要素は `", "` で区切った JSON の配列にし、全体を single quote で囲んで `--command-json` に渡す。
- Claude Code では、guard の `preview` と `execute` のコマンド文字列にも PreToolUse hook (secret-scrub と schema-validate) が発火する。intake.json が合わなければ `preview` の時点で block される。v2 の intake.json は `intake.schema.json` に、公開写しは `../run-intake-finalize/schemas/output.schema.json` の写しの形と `notion_target` の契約に照らす。block されたら intake.json を作った工程 (`run-skill-intake` の Phase 9) へ戻る。

pipeline は verify_assets → render → fidelity_guard → quality_gate → publish の順に走り、どこかが 0 以外なら止まって `notion-log.json` の `stage` に失敗した段を書く。fidelity_guard は `assign-notion-fidelity-evaluator` の `validate-notion-fidelity.py` で、render の後に pipeline の中で走り、verdict が pass 以外 (warn も) なら exit 2 で Notion API へ進まない。トークンは `notion_http.py` が Keychain から都度取る。

公開先の page が既存の `notion-publish-result.json` と食い違うときと、page を解決できないときは、pipeline が verify_assets の前に exit 51 で止まり、新規ページは作らない。段 (`target_mismatch`・`target_resolution`) と初回の create の条件は `references/republish-contract.md` の exit 51 の補足。

別 sink へ流用するときの差し替え点 (`sink_pipeline_script`・`secret_keychain_label`・`manifest_filename`・`on_schema_conflict` など) は `references/abstraction-contract.md`。

### 復元記録の扱い

`output/<hint>/notion-rollback.json` は、再公開の publish が既存ページの更新を試みたときに書く。`/intake-revise` は同じページの更新を `notion-rollback-<rev>.json` に書く。1 の Bash が両方を見る理由は 1 の補足。

publish は始めに前回の記録を消さない。今回の実行が update の前に止まったとき (page の GET の失敗・exit 52・画像の添付の失敗など) は、前回の記録がそのまま残る。記録の更新時刻が今回の起動より古ければ前回のものとして読み、`notion-log.json` の `stage` と合わせて判断する。`status` ごとに次のように扱う。

| status | 意味 | 次の行動 |
|---|---|---|
| 記録なし | publish が Notion を更新する前に止まった | Notion は変わっていない |
| `unchanged` | 更新前の読み取りで止まり、ページは変わっていない | 原因を直して同じ手順で再実行してよい |
| `restored` | 途中で失敗したが、旧ブロックと旧プロパティへ戻したことを照合済み | 原因を直して再実行してよい |
| `committed` | 新しいブロックへの入れ替えと照合が済んだ | pipeline が 0 なら完了。0 以外なら Notion は新しい内容なので、`notion-log.json` の `stage` を確かめてから再実行する |
| `in_progress` / `needs_recovery` | 更新が中断した、または戻し切れなかった | 自動で再実行しない (1 の Bash か publish が「未解決の復元記録」で exit 1 にする)。`original_block_ids`・`original_properties`・`added_block_ids`・`attempted_archives`・`remaining_block_ids`・`errors` を示し、利用者が Notion 上で (ページの履歴か記録の ID を使って) 戻す。戻したと答えたら、記録を名前が `.resolved.json` で終わるファイル (例 `notion-rollback-<日時>.resolved.json`) へ移してから再実行する。1 の Bash はそれ以外の名前の記録を未解決のまま数える |

## ゴールシーク実行

呼び出し元 (人間 or 上位 skill) が「公開 (初回か再公開) を完遂できたか」を自己判定するための
3 層プロトコル。本 skill は wrapper のため LLM の自由裁量は持たず、各層は
script exit code と成果物ファイル存在で機械判定する。

### Goal (達成すべきゴール)

`output/<hint>/notion-url.txt` に有効な Notion URL が書かれ、`notion-log.json` の
`status` が `published` であること。初回は intake.json の `notion_target` に従い、`mode=create-explicit` かつ
`allow_create=true` なら 1 ページだけ create し、`mode=update` なら指定の `page_id` を
`--revise` で update する。再公開は `--revise` で同じ `page_id` のページを update して
最新の intake/manifest を反映する。
再公開は冪等で、同じ intake/manifest で何度起動しても新規ページを増やさない。

### Why (なぜそのゴールか)

intake 成果物は canonical source として `output/<hint>/` 配下で管理され、Notion は
読み手向けの派生 view。view を作り直すたびに `page_id` を変えると外部参照
リンクが破壊されるため、再公開は常に「同一 page を update する」契約を採る。
これにより canonical 修正 → 再公開のループが安全に回り、ヒアリング工程を再消費
しない (ヒアリングと成果物の組み立ては `run-skill-intake` の責務で、本 skill は繰り返さない)。

### Checklist (機械判定可能な完了条件)

| # | 検査 | 合格基準 |
|---|---|---|
| 1 | pipeline exit code | `intake_publish_pipeline.py` が exit 0 |
| 2 | URL ファイル | `output/<hint>/notion-url.txt` が非空かつ `https://www.notion.so/` で始まる |
| 3 | ログ status | `output/<hint>/notion-log.json` の `status == "published"` |
| 4 | page_id 不変 | 再公開では `notion-publish-result.json.page_id` が起動前の値と一致 (初回は除く) |
| 5 | 公開前検査 | secret-scrub・`validate-notion-ready.py --check-api`・`verify_notion_schema.py` の 3 検査がすべて exit 0 |
| 6 | fidelity | `output/<hint>/fidelity-report.json` の `verdict == "pass"` |
| 7 | 公開した intake | `notion-log.json` の `intake_sha256` が今の `intake.json` の SHA-256 と一致し、`published_input_sha256` が `notion-publish-result.json` と同じ値 (`run-intake-revise` からの改訂の公開では、昇格が済んだ後) |

いずれか不合格なら停止し、pipeline の exit code をそのまま呼び出し元へ返す (1 は検査 FAIL で停止、2 は入力・設定の不備か公開前ガードの停止。一覧は `references/republish-contract.md`)。

## Gotchas

1. fidelity を公開の前に別に回さない: pipeline が render の後に走らせ、warn でも exit 2 で止まる。
   止まったら `output/<hint>/fidelity-report.md` を読む。初回 (`notion-url.txt` が無い) は Phase 9 の context.json の組み立て (phase 成果物の経路は render) から
   やり直し、intake.md / intake.json も作り直してから同じコマンドを再実行する。公開済みのページなら `/intake-revise` で直す
   (revise は改訂候補 (`context-revision-<rev>.json`、公開写しなら `intake-revision-<rev>.json`) から自分で公開まで進めるので、このコマンドを続けて打たない)。
2. トークンは Keychain のみ: `.env` / CLI 引数 / shell history へ載せない。
   うっかり `NOTION_TOKEN=xxx python3 ...` と打つと監査で落ちる。
3. silent-fail 禁止: pipeline は失敗時も `notion-log.json` を書く。`stage` を読まずに再実行しない。
4. 初回 publish 失敗時の回復: 失敗時は `notion-url.txt` を書かない (成功 URL 確定時のみ) ため、
   `notion-log.json` で原因を解消したのち同じコマンドを再実行すれば初回翻訳経路が自動回復する。
   ただし create の POST が通った後 (ブロックの追加など) で失敗したときは `notion-publish-result.json` に page_id が残り、
   次の実行は `MODE=revise` の update になって新しいページは作らない (中身が欠けたページを同じ page のまま埋め直す)。
5. guard の pending を閉じる: guard の `preview` の後で公開をやめたときや、pipeline が 0 以外で終わったときは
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

- `run-skill-intake` — 上流工程。`output/<hint>/` 一式を作る
- `assign-notion-fidelity-evaluator` — 公開直前の構造粒度ガード。pipeline が render の後に走らせ、pass 以外で止める (本 skill から別に呼ばない)
- `run-intake-revise` (`/intake-revise`) — 公開済みのページが fidelity で止まったときに section を埋めて公開し直す
- `run-intake-finalize` — Phase 9。intake.md / intake.json を作る (phase 成果物の経路では `publication` を持つ公開写しと notion-manifest.json、context.json の経路では render の入力 context.json も)。初回が fidelity で止まったときの戻り先
