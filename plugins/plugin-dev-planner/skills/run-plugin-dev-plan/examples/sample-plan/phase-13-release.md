---
id: P13
phase_number: 13
phase_name: release
category: 完了
prev_phase: 12
next_phase: 14
status: 未実施
gate_type: none
entities_covered: []
applicability:
  applicable: true
  reason: ""
---

# P13 — release (完了/PR・リリース)

## 目的
プラグイン開発ドメインへの写像として、UBM 固有の IPC/Cloudflare 等は全 DROP し、PR は本 planner の責務外として soft note に留める (評価ゲート化しない) 一方、`plugin_meta.install` が宣言した Claude Code・Codex・Antigravity・Grok への install 検証を build 側の完了条件として確かめる完了フェーズ。

## 背景
PR は本 planner の責務外 (責務は計画の生成のみ)。UBM 固有の IPC/Cloudflare/D1/Workers 等ドメイン外項目は DROP し、PR は soft note に留めてゲート化しない。ただし「作ったが install されない」状態を完了扱いにしないため、4 製品への install は `plugin_meta.install` の契約として build 側が満たす。利用者によって入れている製品は違うので、CLI の無い製品は未実施と理由を残し、ある製品の分だけで終えられる。Claude の marketplace autoUpdate は導入済み plugin の版しか上げず新規 plugin を入れないので、実環境への導入は明示の install で行う。

## 前提条件
- P01-P12 が完了している。
- ドメイン外項目 (IPC/Cloudflare/D1/Workers) の DROP 判断が済んでいる。
- PR/配布はユーザー承認後に別途実行する前提を共有している。

## ドメイン知識
- 本フェーズ固有の追加ドメイン知識は無い (plan 全体の用語集=index `## ドメイン知識` で足りる)。境界語彙のみ: soft note = 評価ゲート化しない参考注記 (満たさなくても plan は完了扱い)。

## 成果物
- リリース準備完了の記録 (PR は soft note・評価ゲート化しない)。
- install receipt (`install-local-plugins.py` の stdout JSON。隔離 install と実環境 install の両方)。
- Antigravity 版の配布物 (`sync-plugin-platforms.py --antigravity` の stdout JSON と `antigravity.path`)。本 plugin は command 2・sub-agent 3・hook 1 を持つので、それぞれの Antigravity 版を `.antigravity-plugin/` に置く (無いと `--antigravity` の同期が exit 3 で止まり、Antigravity は blocked になる)。

## スコープ外
- PR 作成 (ユーザー承認後の別作業・planner の責務外)。
- build 済み実体の修正 (不備は該当 phase へ差し戻し)。

## 完了チェックリスト
- [ ] P01-P12 の完了チェックリストが全て満たされている。
- [ ] リリースに向けた残タスクが soft note として整理されている (PR 自体はゲート化しない)。
- [ ] ドメイン外項目 (IPC/Cloudflare 等) が写像対象外として DROP 記録されている。

- [ ] CHANGELOG を先に書き、`python3 scripts/build-plugin-release.py --only notion-task-sync` で版を上げ、`python3 scripts/build-plugin-release.py --check` が drift 0 で通っている。
- [ ] Claude Code・Codex の manifest と catalog を維持し、`python3 scripts/build-local-marketplace.py --check` と `python3 plugins/harness-creator/scripts/sync-plugin-platforms.py --repo-root . --all --check` が drift 0 で通っている。
- [ ] `claude plugin validate --strict plugins/notion-task-sync` が通っている。claude CLI が無い環境では `grok plugin validate "$PWD/plugins/notion-task-sync"` の結果を代わりの証跡にし、どちらの CLI も無ければ未実施と理由を open_issues に残す。
- [ ] `python3 plugins/harness-creator/scripts/sync-plugin-platforms.py --repo-root . --plugin plugins/notion-task-sync --antigravity --apply` の後、同じ引数の `--check` が exit 0。`--apply` が exit 3 なら何も書かれていないので、不足を Antigravity の blocked として open_issues に残す。`native_validation.status` が pass でなければ厳格検証済みとして報告しない。
- [ ] `python3 plugins/harness-creator/scripts/install-local-plugins.py --plugin notion-task-sync --platform claude,codex,grok,antigravity --claude-config-dir <tmp-claude> --codex-home <tmp-codex> --grok-home <tmp-grok> --antigravity-home <tmp-agy-home>` の receipt が verified=true。CLI の無い製品は並びから外して実行し、未実施と理由を open_issues に残す (並びが空になれば実行せず、並べた製品をすべて未実施として残す)。Grok は利用者が信頼すると答えたときだけ隔離・実環境とも `--trust-grok` を付ける。付けなければ Grok の分が pending_user_gate で receipt は verified=false になるので、receipt の `plugins` で他の製品が verified=true であることを確かめ、Grok を未実施と理由として open_issues に残す。
- [ ] `python3 plugins/harness-creator/scripts/install-local-plugins.py --plugin notion-task-sync --platform installed` の実環境 install receipt が verified=true。receipt の `skipped_platforms` に並んだ製品は未実施と理由を open_issues に残す (4 製品の CLI がどれも無ければ exit 3 で止まるので、4 製品とも未実施として残す)。Grok は利用者が信頼すると答えたときだけ隔離・実環境とも `--trust-grok` を付ける。付けなければ Grok の分が pending_user_gate で receipt は verified=false になるので、receipt の `plugins` で他の製品が verified=true であることを確かめ、Grok を未実施と理由として open_issues に残す。

## 参照情報
- `references/phase-lifecycle.md` §7 (DROP 読替表)。
- P01-P12 の完了。
- PR は soft note (本 planner の責務外)。
- `references/plugin-creator-contract.md` の install 契約 (Claude Code・Codex・Antigravity・Grok)。
