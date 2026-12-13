# Antigravity での実行

利用者が入口を呼び出したときは、ホストが示したインストール先の SKILL.md を起点にする。SKILL.md の絶対パスからプラグインルートを特定し、付属スクリプトの絶対パスを使う。成果物や評価ログは利用者のワークスペースに置く。共有契約の相対リンクは、配布物の同じスキルディレクトリを基準に解決する。

| 共有契約の操作 | Antigravity の実行 |
| --- | --- |
| Read、Write、Edit | `read_file`、`write_file`、`edit_file`。ホストで読み書きできる範囲を使う。 |
| Bash | `run_command`。指定された検証だけを親セッションの許可とサンドボックスの範囲で実行する。 |
| Skill | 呼び出すスキルの絶対パスを確認して読み、引数と成果物を渡す。 |
| Agent / Task | [正本の製品別対応表](harness-calibration-canon.md#製品別の設定と配置) の Antigravity の列を参照する。 |
| AskUserQuestion | 承認が必要な操作は会話の許可を使う。無人実行で得られない承認は実行の問題として記録する。 |

監査、改善、作成は [run-build-skill](../skills/run-build-skill/SKILL.md) を使う。実走記録は使用した製品・モデルのもので検証する。別製品に固有の証跡を依頼された場合はその製品を使った確認の有無を記録する。

Git の事前検査は既存の共通スクリプトを呼び、拒否を Antigravity の `decision: deny` に変換する。警告の場合は確認を要求する。編集後のマニフェストとルーブリックの通知は次のモデル呼び出しの前に渡す。失敗の観測記録と集計用のドラフトはワークスペースの `eval-log/harness-creator/antigravity/` に置く。Stop で集計するのはバックグラウンド作業を含めて終了した時点で、集計の成否に関わらず `decision: stop` を返し、停止は妨げない。外部知能のローカルエンジンは配布物に同梱される。

[Antigravity のカスタムエージェント](https://antigravity.google/docs/subagents/) · [ライフサイクルフック](https://antigravity.google/docs/hooks/)
