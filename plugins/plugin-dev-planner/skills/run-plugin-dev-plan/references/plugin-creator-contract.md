---
name: plugin-creator-contract
description: Claude Code・Codex・Antigravity・Grok 向けプラグインの scaffold / manifest / marketplace / install / update validation 物理契約を確認したいとき、plugin_meta や plugin 階層の受け入れ条件を生成する際に読む。
kind: reference
owner: team-platform
since: 2026-06-30
source-tier: internal
source: plugins/harness-creator/skills/run-build-skill/SKILL.md
---

# plugin-creator 物理契約 (Claude Code・Codex・Antigravity・Grok)

`run-plugin-dev-plan` は計画成果物のみを作るが、各計画は最終 build と `run-build-skill` /
`validate-plugin-completeness.py` が満たすべき **プラグインの物理契約** を携帯する必要がある。

> 注: manifest の正本は **Claude Code** 規約 (`.claude-plugin/plugin.json`)。Codex 側の
> `.codex-plugin/plugin.json` と `.agents/plugins/marketplace.json` は手書きせず、
> `plugins/harness-creator/scripts/sync-plugin-platforms.py` が正本から投影する。Grok は `.claude-plugin/` を
> そのまま読み、Antigravity 向けは同じ script の `--antigravity` が生成する。計画は 4 製品への
> install を既定とし、install できるかを「作った後で誰かが気付く」問題にしない (下記 install 契約)。

## 必須プラグインアーティファクト

| 契約 | 要件 |
|---|---|
| plugin root | フォルダ名は正規化した小文字ハイフン区切りの plugin 名 |
| manifest | `.claude-plugin/plugin.json` が必須 |
| manifest name | `plugin.json.name` が外側フォルダ名と完全一致 |
| placeholder 禁止 | manifest 値に `[TODO: ...]` 等の未展開プレースホルダを含めない |
| 任意の同梱物 | `skills/` `agents/` `commands/` `hooks/` `scripts/` `assets/` は実際に作る場合のみ出現 |
| 予約フィールド | `plugin.json` の予約フィールド(skills/agents/commands 等)に独自オブジェクトを格納しない(型不一致で install 拒否)。独自データは `entry_points` 等へ退避 |
| 検証 | 最終 build は `python3 scripts/validate-plugin-completeness.py` (検出モードで exit0) と `validate-plugin-packages.py` を通す |

## marketplace / 配布契約

| 契約 | 要件 |
|---|---|
| 公開 marketplace 正本 | repo ルートの `.claude-plugin/marketplace.json` (`plugins[]`)。公開配布の判定を保持する。非配布を含む local install は下記の登録先 (Claude Code・Codex の catalog) が担う |
| bundles | `.claude-plugin/bundles.json` (`harness-full` 等)。cross-plugin 一括 install は `install-bundle` が担う |
| source path | marketplace エントリは `./plugins/<plugin-name>` を指す |
| 必須 policy | 各エントリは `policy.installation` / `policy.authentication` / `category` を持つ |
| 既定 policy | `installation: AVAILABLE`、`authentication: ON_INSTALL` |
| 並び順 | 明示要求が無ければ追記(append-only)。並べ替えない |
| update flow | 既存 plugin の更新は cachebuster flow を使い、marketplace 手編集をしない |
| 非配布 | `distributable:false` は公開 marketplace/bundles 非登録で実体保持。`validate-plugin-completeness.py` の `NEVER_DISTRIBUTE` denylist が二重ロックする。local catalog への登録・install は継続する |

## install 契約 (Claude Code・Codex・Antigravity・Grok)

plugin を作っても install されなければ使えない。Claude の marketplace `autoUpdate` は
導入済み plugin の版を更新する機能で、新規 plugin の導入を保証しない。よって計画は
install を build 側の完了条件として携帯する。実装は既存スクリプトの名前参照のみで、
planner で再実装しない。配布手順の正本は `plugins/harness-creator/references/antigravity-packaging.md` で、
下表は計画が宣言する範囲を写す。

利用者によって入れている製品は違う。どれか 1 製品だけの環境でも、その製品の分だけで P13 を終えられるように、
CLI の無い製品の検証と導入は通ったことにせず、未実施と理由 (CLI が無い) を `open_issues` に残して
ほかの手順を続ける。

| 契約 | 要件 | 実体 |
|---|---|---|
| platforms | 実導入対象の既定は `[claude, codex, antigravity, grok]`。外す製品は `excluded_platforms.<製品>` に理由を書く。最低 1 製品を残す。外しても Claude Code・Codex の manifest/catalog は維持する | `specfm.default_install_contract()` |
| Codex manifest | 実導入対象にかかわらず `.codex-plugin/plugin.json` を正本から投影する (手書きしない・Codex 固有値は `.codex-plugin-overrides.json`) | `sync-plugin-platforms.py --repo-root <repo> --plugin <repo>/plugins/<slug> --apply` / `--repo-root <repo> --all --check` |
| 登録先 | 両登録先を常時維持する。claude → `harness-local` (`marketplaces/local/.claude-plugin/marketplace.json`。非配布 plugin を含む全 plugin の install 経路)、codex → `codex-repo` (`.agents/plugins/marketplace.json`)。Grok は plugin の path を直接指定し、Antigravity は生成物の path を指定するので登録先を持たない。公開 marketplace は `distribution.marketplace` が担う | `build-local-marketplace.py --check` / `sync-plugin-platforms.py --repo-root <repo> --all --check` |
| strict 検証 | `claude plugin validate --strict` を通す。claude CLI の無い環境では `grok plugin validate <plugin の絶対パス>` の結果を代わりの証跡にする (どちらも `.claude-plugin/` を読む)。hook command の plugin root は `python3 "${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT}}/hooks/x.py"` とクォートする (未クォートの `${CLAUDE_PLUGIN_ROOT}` は strict で落ち、installer は最初の失敗で全件を止める) | `run-plugin-validate-strict.sh` (PKG-001) |
| Antigravity 版 | antigravity が対象なら `sync-plugin-platforms.py --plugin plugins/<slug> --antigravity --apply` の後に同じ引数の `--check` が exit 0。command・hook・sub-agent・MCP を持つ plugin は `.antigravity-plugin/` に Antigravity 版を置く (無いと exit 3 で止まり何も書かない。不足は Antigravity の `blocked` として残し、1 段目は取り消さない)。`native_validation.status` が `pass` でなければ厳格検証済みとして報告しない | `sync-plugin-platforms.py --antigravity` |
| release 順序 | CHANGELOG を先に書き、`build-plugin-release.py --only <slug>` で bump、`--check` が drift 0 (CHANGELOG は fingerprint に入るので後から書くと二重 bump になる) | `scripts/build-plugin-release.py` |
| 隔離 install | `install-local-plugins.py --plugin <slug> --platform <対象の並び>` に `--claude-config-dir <tmp>` / `--codex-home <tmp>` / `--grok-home <tmp>` / `--antigravity-home <tmp-agy-home>` のうち対象製品の引数を付け、receipt が `verified=true` | `plugins/harness-creator/scripts/install-local-plugins.py` |
| 実環境 install | `install-local-plugins.py --plugin <slug> --platform <installed\|対象の並び>` で利用者の設定へ入れ、Antigravity を含む対象製品を receipt の `verified=true` で確かめる。省くときだけ `verify.live:false` + `live_skip_reason` | 同上 |

実環境では、4 製品 (claude・codex・grok・antigravity) がすべて対象のときだけ `--platform installed` を使う。
`installed` は PATH に CLI がある製品だけへ入れ、無い製品を receipt の `skipped_platforms` に残す。4 製品の CLI がどれも無いと exit 3 で止まる。
一部の製品だけが対象の実環境では `claude,codex` のように並べる。隔離では常に、4 製品のうち対象の製品をカンマ区切りで明示する。Antigravity は専用の環境変数がないため、観測した挙動に基づき agy を呼ぶときだけ `HOME` を変更する。
並べた製品はすべて必須になり、CLI が無いと exit 3 で止まるので、CLI の無い製品は並びから外して実行する。
外した結果並びが空になれば installer を実行せず、並べた製品をすべて未実施と理由 (CLI が無い) として `open_issues` に残す。
Grok は隔離 install・実環境 install のどちらでも、利用者がプラグインを信頼すると答えたときだけ `--trust-grok` を付ける。付けなければ
Grok の分が `pending_user_gate` で receipt は `verified=false` (exit 1) になるので、receipt の `plugins` で
他の製品が `verified=true` であることを確かめ、Grok を未実施と理由として `open_issues` に残す。

新規・改善とも同じ既定契約を使う。
P13 の義務は `specfm.install_release_obligations(install, plugin_slug)` を正本として生成し、
返る各条項を、index の `shape_marker` が `fixed-13-phase` なら P13 の完了チェックリスト、
`task-graph-derived` なら P13 direct-task の `acceptance_criterion` へ原文のまま挿入する (固有項目の追加は可)。
条項のコマンドは repo-root 相対パス (`scripts/` と `plugins/harness-creator/scripts/`) で書かれる。
`render-spec-skeleton.py --phase 13 --plugin-slug <slug>` で生成でき、opt-out 時は
index と同じ install オブジェクトの JSON を `--install-contract <path>` へ渡す。
`check-spec-gates.py` は既存 producer の `derive()` から得た P13 実行 leaf と保存済み graph
の両方を index 宣言と突合する。P13 policy 本文への記載だけでは合格しない。
計画の宣言と実行は別責務であり、
local user install は既存の依頼・承認範囲で共通 helper
`install-local-plugins.py` が実行する。`run-codex-plugin-install` はその案内・実行入口で、
Codex 単独の local/Git 導入は `install-codex-plugin.py` に委譲する。

## 計画への含意 (index.plugin_meta)

- `index.md` は `plugin_meta.manifest` と `plugin_meta.marketplace` を持つ。
- `plugin_meta.manifest.path` は常に `.claude-plugin/plugin.json`。
- `plugin_meta.manifest.validate_plugin` は `true` (= `validate-plugin-completeness.py` を通す意図)。
- `plugin_meta.marketplace.policy.installation` は `NOT_AVAILABLE` / `AVAILABLE` / `INSTALLED_BY_DEFAULT` のいずれか。
- `plugin_meta.marketplace.policy.authentication` は `ON_INSTALL` / `ON_USE` のいずれか。
- `plugin_meta.marketplace.cachebuster_for_update` は update-mode 計画で `true`。
- `distribution.distributable:false` は bundles 空かつ marketplace false/不在 (非配布整合)。
- `distribution.distributable:true` は bundle 最低 1 件または明示的な marketplace 登録判断を要する。
- `plugin_meta.install` は core。`platforms` (+ 外した製品の `excluded_platforms`) / `codex_manifest` / `registries` / `strict_validate:true` /
  `release: changelog-then-bump` / `verify.{isolated,live}` を持ち、`check-spec-gates.py` が値域検証する
  (値域の正本は `specfm.INSTALL_*`)。

## 停止条件 (inventory component へ展開しない)

- 単一 skill 要求で plugin packaging / marketplace 境界が無い。
- 既存 plugin の更新で足り、新規 inventory component が不要。
- plugin 名 / 配置先 / 配布意図が矛盾している。
- 必須 manifest / marketplace policy がユーザー承認なしに一意決定できない。
- 製品を外す理由も実環境 install を省く理由も示せないのに、一部の製品だけへの install を前提にしている。
