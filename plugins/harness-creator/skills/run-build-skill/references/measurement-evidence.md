# 実走の証拠を採取する

改善の前後、または監査で未計測だった挙動を実際に確かめるときに使う。対象製品、モデルと effort、作業条件、判定基準、時間、入出力トークン、完了当たり費用、上限到達の有無を揃える。範囲と報告先は [較正の正本](../../../references/harness-calibration-canon.md) に従う。

| 場面 | 使う資産 |
|---|---|
| Claude Code または Codex の実走計画 | `plan-live-trials.py --plugin-dir <対象> --runtime claude\|codex --out <出力先の計画.json>` は試験対象、既存証拠の採否、未実行の理由を返す。 |
| Claude Code で対話や再開を含む試験を制御する | 対象製品と tmux がある場合、`live-trial-boot.py`・`live-trial-send.py`・`live-trial-poll.py`・`build-live-trial-verdict.py` を使う。状態判定の出典は [Claude Code の実行記録](transcript-jsonl.md)。 |
| Codex で起動から証拠回収までを制御する | [Codex の実走契約](codex-live-trial.md) に従う。Codex の試験に Claude Code や tmux は要らない。 |
| 完了条件を実際に検査した記録を保存する | `live-trial-verdict.py` と [実走結果のスキーマ](../schemas/live-trial-verdict.schema.json) を使う。計画の観測項目と資源の照合は `validate-live-trial-scenario-contract.py`、周回の記録は `validate-goal-seek-evidence.py` が受け持つ。 |
| Antigravity・Grok で測定する | 対象製品の通常の起動方法で同じ入力を渡し、原ログと終了状態から観測値を採る。採取できなかった指標は未計測とする。 |

試験の書込先と実運用のデータを分ける。利用者への確認や外部操作が一部でも必要な試験では、許可された試験先を明示し、対象製品の承認境界を使う。実走を管理する機構自身を調べる場合は、検査対象と評価役を分離して対象経路の再帰起動を防ぐ。
