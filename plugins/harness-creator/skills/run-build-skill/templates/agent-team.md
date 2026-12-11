---
name: {{name}}
description: {{trigger1}}とき、{{trigger2}}ときに使う。
disable-model-invocation: false
user-invocable: true
allowed-tools: [Read, Write, Edit, Bash(python3 *), Task]
kind: run
owner: {{owner}}
since: {{date}}
# doc/21 source-traceability
source: {{source_url_or_path}}
source-tier: {{source_tier | default("internal") }}
last-audited: {{last_audited_date}}
audit-trigger: {{audit_trigger | default("quarterly") }}
role_suffix: orchestrator
# === Agent Team 統合スキル ===
# 設計書10章§6: Agent Team は same-file edits に弱い。
# 各 teammate task に file_ownership を frontmatter で宣言し、
# TaskCreated hook (scripts/hook-check-file-ownership.py) で衝突を block する。
#
# 必須 hook (settings.json):
#   TaskCreated:   scripts/hook-check-file-ownership.py  (ownership 衝突 block)
#   TaskCompleted: scripts/hook-verify-task-artifact.py  (teammate artifact 欠落 block)
#   SubagentStop:  scripts/hook-verify-evaluator-json.py (evaluator JSON 契約 block)
runtime_root_policy: host-skill-path
---

# {{name}}

<!-- runtime-root-contract:v1 -->
## 実行時のルートの決め方

- `runtime_root_policy: host-skill-path` を適用する。
- Claude Code では、プラグインのルートとして `CLAUDE_PLUGIN_ROOT` を使う。
- Codex では、ホストが示したこの `SKILL.md` の絶対パスから上の階層へたどり、プラグインの定義ファイル（`.codex-plugin/plugin.json` か `.claude-plugin/plugin.json`）を持つ最も近い祖先を、論理上の `PLUGIN_ROOT` とする。
- 作業ディレクトリ（`cwd`）からプラグインのルートを推測しない。置き換える前のプレースホルダをそのままシェルへ渡さない。シェルを呼ぶたびに、その中で解決済みの絶対パスを `PLUGIN_ROOT` に入れる。
<!-- /runtime-root-contract:v1 -->

## 目的と出力契約
{{output_contract}}

## チームを使う条件
チームを組むのは、互いに独立に進められる作業が複数あり、しかも全部を一つの context に載せると重すぎるときだけにする。どちらかが欠けるなら、1 つのエージェントに必要な skill を持たせて進めるほうが速く、引き継ぎで情報も落ちない。委譲するたびに、任せる側が文脈を書き直す費用と、戻ってきた要約で細部が落ちる損失がかかる。

## チームの組み方
teammate の役割は名前で固定せず、この実行の作業から決める。触るファイル・必要な知識・独立に確かめられる成果物が一人の中で閉じるように切る。決めた分け方は、起動の前に次の表へ書く。

| teammate | 任せる作業 | file_ownership | 完了の判定 |
|---|---|---|---|
| (この実行で決める) | | | |

- 各 teammate は自分の file_ownership の中だけを編集する。同じファイルを二人が書くと、後から書いた側が先の変更を黙って消すため。
- 共有ファイルへの書き込みは、全員の成果物が揃ってから統合の段で行う。
- 互いに独立な teammate は同じメッセージで並べて起動する。順に起動すると、待つ時間と親の context が増えるだけで得るものがない。

## 守ること
- task の frontmatter に `file_ownership: [path1, path2]` を宣言し、`Task` の呼び出しでも同じ値を渡す。TaskCreated hook がこの値で衝突を検査し、宣言が無い task は検査できないため。
- 別の teammate の領域に及ぶ変更が見えたら、起動する前に task を分ける。起動後に分けると、両者が途中まで書いたファイルを整理し直すことになる。

## ゴールシーク実行
> 固定手順は書かない。Gate を完了チェックリストとし、局面の選択と手順は AI が都度判断する。詳細は run-build-skill `references/goal-seek-paradigm.md`。

### ゴール
全 teammate の artifact が揃い、evaluator の score >= threshold を満たした状態。

### 完了チェックリスト
- [ ] TaskCreated hook が exit 0（file ownership 衝突なし）
- [ ] 各 teammate の output_file が生成され、TaskCompleted hook の artifact 契約を通過
- [ ] evaluator JSON が SubagentStop hook の JSON 契約を通過
- [ ] evaluator (`context: fork`) の score >= threshold

### ゴールシークループ
1. 未達 `[ ]` を特定 → 2. 局面（下カタログ）を選び手順を都度生成 → 3. 実行 → 4. チェックリスト再評価 → 全 `[x]` まで反復。未達は teammate 単位で、満たせなかった項目と外れ方を具体的に伝えて直させる。

### 局面カタログ（順序は都度判断）
- 並列起動: 上の表で決めた独立な teammate を、同じメッセージで起動する。
- artifact 検証: 各 teammate の output_file を読み、TaskCompleted hook で成果物の存在を確かめる。
- 統合と評価: 全員の成果物が揃ってから、evaluator を `context: fork` で 1 回起動して全体を採点する。評価を作り手と別の context に置くのは、作った本人の文脈に引きずられずに判定するため。途中の成果物ごとに評価やレビューを挟まない（同じ確認を重ねても質は上がらず、費用だけが増える）。

## 資源と停止
{{resource_policy}}

## Gotchas
- same-file edit の衝突: Agent Team で最も起きやすい失敗。file_ownership の宣言と TaskCreated hook の両方を置く。宣言だけでは破っても止まらず、hook だけでは検査する値が無い。
- teammate を増やしすぎる: 独立でない作業を分けると、teammate 同士の受け渡しが増えて一人でやるより遅くなる。
- evaluator を途中に混ぜる: 成果物が揃う前に採点すると、未完成の部分を欠陥として数えてしまう。

## Additional Resources
- 設計書 10章 §6 — Agent Team で同一 file 編集を避ける
- 設計書 09章 — Sycophancy対策（fork評価）
- `references/harness-calibration-canon.md` (plugin root) — 委譲が割に合う条件と、避けたい書き方
- `.claude/logs/task-ownership.json` — hook の state
