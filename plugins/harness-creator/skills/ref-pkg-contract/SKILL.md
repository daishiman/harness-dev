---
name: ref-pkg-contract
description: 36章 PKG-001〜017 と package-contract.json schema を参照するとき、PKG ID の意味・適用 package_mode・eval-log 保存先を判断するときに読む。
disable-model-invocation: false
user-invocable: false
allowed-tools: [Read]
kind: ref
prefix: ref
effect: none
owner: team-platform
since: 2026-05-23
version: 0.2.0
source: installers/doc/ClaudeCodeスキルの設計書/36-plugin-package-harness-contract.md
source-tier: internal
last-audited: 2026-05-23
audit-trigger: quarterly
responsibility_refs:
  - prompts/R1-lookup-pkg.md
schema_refs:
  - schemas/package-contract.schema.json
completeness_exempt:
  - "manifest: 参照結果を本文と参照資料から返す単一の処理で、ワークフローのフェーズを持たない。"
---

# ref-pkg-contract

## Purpose & Output Contract

36章 Plugin Package Harness Contract の **PKG-001〜017 ID 表** と **`package-contract.json` JSON Schema** を機械可読化した参照専用 skill。`run-plugin-package-check`（B）と `assign-plugin-package-evaluator`（C）が同一定義を共有するためのシングルソース。

**入力**: PKG ID（PKG-001〜015、PKG-013a〜d、PKG-016/017 予約）または `package_mode` 値（`bundle` / `skill-only`）
**出力**: ID 意味・実装スクリプトパス・適用 package_mode・eval-log 保存先パス・ governance 制約

## Key Rules

1. **正本は 36章本体**: 本 skill は参照便宜のための圧縮表現。意味の正本は `installers/doc/ClaudeCodeスキルの設計書/36-plugin-package-harness-contract.md` §PKG-001〜017 一覧。ただし**機械処理上**は二層正本で、36章本文と `references/pkg-id-catalog.yaml` に齟齬が出た場合は R1-lookup-pkg (CONST_002) が catalog 値を機械可読正本として採用し `warn: catalog_doc_drift` を併記する（doc-only 更新で CI を止めないため）
2. **改廃は 27章 §4.1 governance 経由**: 本 skill 単独で PKG ID 表を増減しない（自己制約）
3. **eval-log パスは 27章 §3.1 規約**: `eval-log/<plugin>/pkg-<id>/<YYYY-MM-DD>-<run>.{json,log}`。本 skill で再定義しない
4. **schema は外部ファイル**: `schemas/package-contract.schema.json` を一次。本 skill 本文には例示のみ
5. **`package_mode: skill-only` は 3 例外限定**: legacy / dev-only / migration。それ以外で参照されたら governance escalation
6. **予約 ID（PKG-016/017）は未確定として扱う**: 意味確定前の参照は warn を返す

## PKG ID 早見表

script の path は `plugins/harness-creator/skills/` からの相対。`<plugin>` は検査する plugin の名前で、`--plugin <plugin>` は省けない（省くと exit 2）。install 先で plugin の dir を直に渡すときは、validate-plugin-package.py と validate-plugin-permissions.py に `--plugin-dir <dir>` を使う。

| ID | 名称 | 適用 package_mode | 実装スクリプト | Phase |
|---|---|---|---|---|
| PKG-001 | `claude plugin validate --strict` 通過 | bundle | `run-plugin-package-check/scripts/run-plugin-validate-strict.sh --plugin <plugin>` | 0 |
| PKG-002 | `plugin.json` frontmatter 完備 | bundle, skill-only | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-002` | 0 |
| PKG-003 | package 単位の名前空間衝突検査 | bundle | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-003` | 0 |
| PKG-004 | SKILL.md frontmatter 完備 | bundle, skill-only | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-004`（repo の clone では `scripts/validate-frontmatter.py --skills-dir plugins/<plugin>/skills` も使える） | 0 |
| PKG-005 | Agent definition 整合 | bundle | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-005` | 0 |
| PKG-006 | Hook registration 整合 | bundle | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-006` | 0 |
| PKG-007 | script 存在 + 実行可能 | bundle | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-007` | 0 |
| PKG-008 | settings 断片 lint | bundle | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-008` | 0 |
| PKG-009 | 外部参照ゼロ | bundle | `run-plugin-package-check/scripts/lint-pkg-009.py --skills-dir plugins/<plugin>/skills --fail-on-external` | 0 |
| PKG-010 | install smoke | bundle | `run-plugin-package-check/scripts/smoke-plugin-install.sh --plugin <plugin>` | 1 |
| PKG-011 | uninstall 完全性 | bundle | `run-plugin-package-check/scripts/smoke-plugin-uninstall.sh --plugin <plugin>` | 2 |
| PKG-012 | upgrade 冪等性 | bundle | `run-plugin-package-check/scripts/smoke-plugin-upgrade.sh --plugin <plugin>` | 2 |
| PKG-013a | tool permissions scope | bundle | `run-plugin-package-check/scripts/validate-plugin-permissions.py --plugin <plugin> --check 013a` | 2 |
| PKG-013b | filesystem permissions scope | bundle | `run-plugin-package-check/scripts/validate-plugin-permissions.py --plugin <plugin> --check 013b` | 2 |
| PKG-013c | network permissions scope | bundle | `run-plugin-package-check/scripts/validate-plugin-permissions.py --plugin <plugin> --check 013c` | 2 |
| PKG-013d | MCP/external permissions scope | bundle | `run-plugin-package-check/scripts/validate-plugin-permissions.py --plugin <plugin> --check 013d` | 2 |
| PKG-014 | runtime contract 検証 | bundle | `assign-plugin-package-evaluator/scripts/validate-plugin-package.py --plugin <plugin> --check pkg-014` | 2 |
| PKG-015 | rubric 違反率しきい値 | bundle | `run-plugin-package-check/scripts/run-pkg-015.py --plugin <plugin> --log-dir <log-dir> --out <pkg-log>` | 2 |
| PKG-016 | 予約（未確定） | - | - | - |
| PKG-017 | 予約（未確定） | - | - | - |

## eval-log 保存規約（27章 §3.1 引用）

```
eval-log/<plugin>/pkg-<id>/<YYYY-MM-DD>-<run>.{json,log}
```

例: `eval-log/harness-creator/pkg-010/2026-05-23-001.json`

PKG fail は 35章 `pkg_check_failed` failure_mode として observable 集約される。

## package_mode

| `package_mode` | 適用 PKG ID | 用途 |
|---|---|---|
| `bundle` | PKG-001〜015 全て必須 | 新規量産の既定値 |
| `skill-only` | PKG-002/004 のみ任意適用 | legacy / dev-only / migration の 3 例外限定 |

`package_mode` と `package_mode_exception` は `references/package-contract.json` に書く。`skill-only` 選択時は `package_mode_exception` に `legacy` / `dev-only` / `migration` のいずれかを記録すること（schema enforced）。公式 CLI が読む `.claude-plugin/plugin.json` には harness 専用キーを混在させない（PKG-002 は plugin.json に `name`/`version`/`description`、package-contract.json に `package_mode`/`entry_points` を求める）。

`distribution.distributable` は Claude marketplace の従来契約。Codex 配布は独立の
`codex_distribution` で宣言し、`marketplace=.agents/plugins/marketplace.json`、
`source=./plugins/<plugin-name>` を使う。製品間で公開可否が異なる場合に、
Claude 側を true へ強制的に引き上げない。Codex projection は
`run-codex-plugin-package` / `sync-plugin-platforms.py` が生成・検査する。
根拠は `schemas/package-contract.schema.json` の `codex_distribution`（36 章の埋め込み schema は骨格だけで、この key を載せていない）。

## MCP の経路（`mcp_distribution`）

認証付き MCP（repo の `services/plugin-mcp`。ログインした人だけが skill 本文を読める配り方）は
`mcp_distribution` で宣言する。この節は、MCP の経路について文書が書く事実の正本で、ほかの文書は事実を写さずにここを指す。
規則と文の正本は次のように分ける。package-contract の形は schema
（`schemas/package-contract.schema.json` の `mcp_distribution`）、判定の規則は `services/plugin-mcp/scripts/mcp-route.ts` の実装
（歩き方と振り分けは `build-bundles.ts`、pack に入れるファイルは `runtime-tar.ts` の `packIncludes`）、`services/plugin-mcp/scripts/mcp-route-cases.json` は
TS と Python が共有する例の表、`scripts/validate-mcp-route.py` は同じ表に従う写し。利用者に見せる手元の準備と取消の文は
`services/plugin-mcp/src/mcp/prep-text.ts` の `PREP_TEXT`、pack の説明の文は `src/catalog.ts` の `RUNTIME_PACK_TEXT` が正本。
Worker の起動・設定・deploy・接続のしかたは `services/plugin-mcp/README.md` に書く。

書かなければ `{"route": "included"}` と読み、MCP の目録に載る。
外すときは `{"route": "excluded", "reason": "<1 行の理由>"}` と書き、理由は `g4-excluded.md` にそのまま載る。
`reason` は 1〜200 字（code point で数える）で、空白だけの文と制御文字・U+2028・U+2029・U+FEFF を入れない。
included の plugin は、MCP の利用者の画面に出す使い方を `guide` に、手元で動かす部品の配り方を `local_runtime` に書く（どちらも excluded には書けない）。

```json
"mcp_distribution": {
  "route": "included",
  "guide": {
    "summary": "<何ができるかの 1 文>",
    "examples": [
      { "prompt": "<利用者が Claude Code にそのまま打てる頼み方>", "skill": "<skills/ のフォルダ名>" },
      { "prompt": "<plugin> でできることを一覧にして、いまの作業に合うものを教えて。" }
    ]
  }
}
```

`guide` に書ける key は `summary` と `examples` だけで、`examples` は必須。`summary` は省略でき、省くと plugin.json の
`description` の最初の文（「。」まで）が出る。`summary` は 1〜200 字、`examples` は 1〜6 件（作るときは 3〜5 件）、
各例に書ける key は `prompt`（必須、1〜300 字）と `skill`（任意、`^[a-z0-9][a-z0-9-]*$`）だけ。字数と 1 行の決まりは `reason` と同じ。
skill を指す例は、`skills/<skill>/SKILL.md` があり頭書きの `user-invocable` が false でない skill だけを指す
（`scripts/validate-mcp-route.py` の MR-007。目録を作る `services/plugin-mcp` も同じ理由で止まる）。最後の例は skill を指さず、
何ができるかを聞く頼み方にする。`guide` を書かなければ、目録は skill の説明から例を作る（目録の `guide.source` が `derived`）。
目録の作り直しと照合は [配布手順](../../references/antigravity-packaging.md) に従う。

included の plugin の、手元で動かす部品（`hooks/hooks.json` の hook・subagent・手元で動かす script）は
`local_runtime` で配るかどうかを決める。書かなければ `{"mode": "pack"}` と同じ。runtime pack は、plugin の木全体
（tests と dot file を除く）を 1 つの tar.gz にまとめたもの。除く名前と残す雛形の細かい規則は `packIncludes` が決める。
MCP の `prepare_runtime` は、権限のある利用者にだけ、pack の URL と 10 分だけ使える token を渡す
（期限は `services/plugin-mcp/src/runtime/token.ts` の `RUNTIME_TOKEN_TTL_MS`）。pack は
`${XDG_CACHE_HOME:-~/.cache}/plugin-mcp/<slug>/<version>-<sha12>/` に展開される。script は `CLAUDE_PLUGIN_ROOT`・`PLUGIN_ROOT` を
その dir にして動き、skill の本文から呼ぶときは `CLAUDE_SKILL_DIR` もその skill の dir にする（`src/mcp/local.ts` の `envExport`）。
hook と subagent は、利用者が同意したあとに `_plugin-mcp/runtime.py` の `hooks install`・`agents install` が project の中へ書く
（書き先は下の表）。hook は Codex へ `plugins/harness-creator/references/codex-hook-map.json` の表で写し、
Codex に無い event・tool・field の hook は黙って落とさず目録の `codexUnreachable` に出す（MR-008 は warnings に書く）。
配らないときは `{"mode": "off", "reason": "<1 行の理由>"}` と書く。`reason` は off のときだけ書け（off なら必須、pack には書けない）、
規則は `mcp_distribution.reason` と同じ。`local_runtime` に書ける key は `mode` と `reason` だけで、`mode` は `pack` か `off` だけ。
excluded の plugin には書けない（MCP に載らないので、pack を渡す入口が無い）。

```json
"mcp_distribution": { "route": "included", "local_runtime": { "mode": "off", "reason": "<配らない理由の 1 文>" } }
```

`commands/<name>.md` は MCP の prompt `<name>` と `get_command` に、`agents/<name>.md` と `skills/<id>/agents/<name>.md` は
`get_agent(name)` が返す頭書きと本文になる（`local_runtime` に関係なく出る）。どの command も任意の引数を 1 つ受ける。
本文に `$ARGUMENTS` があれば置き換え、無ければ Claude Code と同じく本文の末尾に `ARGUMENTS: <引数>` を足す。
`get_agent` の定義を汎用の subagent の頭に付けて使うときと Codex では、頭書きの tools・model の制限は効かない。

部品ごとの MCP の入口と、手元での呼び方・書き先は次のとおり。tool は plugin が持つ部品の分だけ出る（`src/mcp/server.ts` の
`toolNamesFor`）。

| 部品 | MCP の入口 | Claude Code | Codex |
| --- | --- | --- | --- |
| skill | `get_skill`・`get_reference`。`user-invocable` が false でない skill は prompt `<id>` にもなる | `/mcp__<slug>__<id>` か、ふだんの言葉で頼む | ふだんの言葉で頼む（MCP の prompt を Codex が出すかは未確認） |
| command | prompt `<name>` と `get_command` | `/mcp__<slug>__<name>` | `get_command` で本文を読む（prompt は skill と同じく未確認） |
| agent | `get_agent`。pack なら `agents install` で subagent にもする | `<project>/.claude/agents/<name>.md` | `<project>/.codex/agents/<name>.toml`（name の `-` は `_`。project を trusted にしておく） |
| hook | pack の `hooks install` | `<project>/.claude/settings.local.json` | `<project>/.codex/hooks.json`。`/hooks` で中身を確かめて信頼（trust）するまで動かない |
| script | TS に移したものは `run_script`。ほかは pack の dir で動かす | 同じ | 同じ |

`<project>` は `--project` で渡せる。渡さなければ、Claude Code は `CLAUDE_PROJECT_DIR` か今の dir、Codex は今の dir から上の
git の根（無ければ今の dir）。project の外と `~/.claude`・`~/.codex` の中には書かない（`runtime.py` の頭書きの「書き先の守り」）。

手元で動かす部品の形は、`scripts/validate-mcp-route.py` の MR-008 が build と同じ規則で確かめる（build が止まる形は MR-008 も止める）。

- `agents/`・`skills/<id>/agents/`・`commands/` には `.md` だけを置く。名前（= ファイル名の stem）は `^[a-z0-9][a-z0-9-]*$` で
  64 字まで。頭書きに `name` を書くならファイル名の stem と同じにし、`description` も書く（無ければ warnings）。
- agent の名前は plugin の中で 1 か所だけ（`agents/` と `skills/*/agents/` を合わせて数える）。
- command の名前は、どの skill の id（`skills/<id>/`）とも重ねない。`user-invocable` が false の skill も比べる
  （MCP の prompt の名前がぶつかり、目録の build が止まる）。skill の id は `_plugin`・`_agents`・`_commands`（束の名前）にしない。
- command の本文は、引数の分を残して MCP の prompt の応答の予算に収める。
- `hooks/hooks.json` は `local_runtime` が off でも build が読むので、off でも形（event の名前・handler の key・正の秒数の
  `timeout`）が崩れていれば止まる。off なら hook を配らないことを warnings に書く。
- pack なら、`dependencies` を持つ `package.json` の隣に lockfile を置く。

目録の `localRuntime`・`agents`・`commands`・`hooks` との照合は MR-006（`--check-catalog`）が受け持つ。

取り消した後の効き方（`src/runtime/route.ts` の判定の順と、`src/domain/check-and-audit.ts` の 3 点確認）:

- 接続の取消で MCP の呼び出しは止まるが、出した runtime token は期限（10 分）まで pack を download できる。
- 権限の取消は download も止める（token の期限内でも 403）。利用者の停止と、plugin の公開の取りやめも、同じく両方を止める。
- どちらでも、手元に置いた pack と入れた hook・agent は残る。片付けるには、hook・agent を入れた project ごとに、
  Claude Code の分も Codex の分も `runtime.py hooks uninstall`・`agents uninstall` で外す（Codex の分は `--client codex` を付ける）。
  その後で、pack の置き場を `<slug>` の dir ごと消す（前の版の分も消える）。利用者に出す文の正本は `src/mcp/prep-text.ts` の `PREP_TEXT.cleanup`。
- 手元に残って困る部品を持つ plugin は、`local_runtime` を off にするか、excluded にする。

## plugin root の外への参照（PKG-009）

SKILL.md が plugin root の外を名指ししてよいのは、`package-contract.json` で宣言したものと、lint の既定の許可 prefix だけ。

既定の許可 prefix（`.claude/`・`eval-log/`・`references/`・`scripts/`。lint-external-refs.py の `DEFAULT_ALLOWED_PREFIXES`）で始まる参照は、宣言なしで通り、実在も確かめない。plugin の中の `scripts/` と repo root の `scripts/` を見分けないので、実在しない path もこの経路で通る。PKG-009 の pass は「宣言の無い外部参照が無い」ことだけを示し、名指しした path が解決できることは示さない。

| 宣言 | 使う場面 | lint の確かめ方 |
|---|---|---|
| `depends_on` | install 先でも要る plugin | `plugins/<名前>/` の参照を依存として通す |
| `runtime_dependencies`（owned-vendored） | 他 plugin が正本の skill を写して持つ | 写しが正本と byte で同じときだけ、参照の扱いを正本に任せる |
| `repo_refs` | repo の clone の中にだけある設計書や、循環になるので `depends_on` に入れられない兄弟 plugin | 参照ごとに repo の中で実在を確かめる。`prefix` か `exact` で書き、`exact` には実在を確かめる先の `target` を書ける |

`repo_refs` は install した plugin の中には無い資産なので、install 先では実在を確かめられず fail になる。使われていない宣言も fail にする（許可の範囲が黙って広がらないため）。

## Gotchas

1. **PKG ID 新設禁止**: 表に存在しない ID を本 skill で受理しない。governance を通すこと
2. **PKG-013 は単独存在しない**: 013a/b/c/d の 4 sub-check に展開
3. **`skill-only` での PKG-001/003/005-015 適用は no-op**: skip 扱いではなく適用対象外として `status: not_applicable` を返す
4. **schema 直接編集禁止**: `schemas/package-contract.schema.json` の破壊的変更（required の追加・enum の削除・`pkg_checks` の pattern の変更）は P0_breaking で、33章 proposal 必須（36章 §更新ルール 3）。それ以外の変更も 27章 §4.1 を通し、governance-log に記録する
5. **PKG-016/017 を実装着手するときは本 skill 表を先に governance 経由で更新**

## Additional Resources

- `schemas/package-contract.schema.json` — `package-contract.json` の正本 JSON Schema
- `references/pkg-id-catalog.yaml` — PKG ID メタデータ（severity、適用 phase、依存スクリプト）の機械可読版
- `prompts/R1-lookup-pkg.md` — PKG ID 単発参照時の応答テンプレ（R1）
- 設計書: 36章（正本）、27章 §3.1/§4.1、34章 Phase 0/1/2、35章 observables
