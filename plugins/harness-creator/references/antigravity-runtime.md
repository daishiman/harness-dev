# Antigravity での実行

利用者が入口を呼び出したときは、ホストが示したインストール先の SKILL.md を起点にする。SKILL.md の絶対パスからプラグインルートを特定し、付属スクリプトの絶対パスを使う。成果物や評価ログは利用者のワークスペースに置く。共有契約の相対リンクは、配布物の同じスキルディレクトリを基準に解決する。

| 共有契約の操作 | Antigravity の実行 |
| --- | --- |
| Read、Write、Edit | `read_file`、`write_file`、`edit_file`。ホストで読み書きできる範囲を使う。 |
| Bash | `run_command`。指定された検証だけを親セッションの許可とサンドボックスの範囲で実行する。 |
| Skill | 呼び出すスキルの絶対パスを確認して読み、引数と成果物を渡す。 |
| Agent / Task | 親が `invoke_subagent` の `TypeName` に同梱のエージェント名を指定し、対象と共有資料の絶対パスを渡して結果を回収する。俯瞰・分析の担当は読み取り専用。編集担当は親のフックを引き継ぎ、改善担当への依頼には適用を許可された所見 ID と対象ファイルを含める。 |
| AskUserQuestion | 確認が必要な事項を `ask_question` または会話で利用者に返す。無人実行で明示の承認がない場合は、未完了のゲートを報告する。 |

共有契約が Claude Code・Codex 固有の実走や検証証跡を求める場合は、その製品の CLI が入っていれば使う。入っていなければその検査を通ったことにせず、未実施と理由 (CLI が無い) を `open_issues` に残して、ほかの手順を続ける。利用者が Antigravity だけを使っていても、構築・評価・配布は最後まで進められる。出力の JSON Schema、検査の終了値、レビューや外部変更の承認はホストが変わっても維持する。Notion 投稿は [提出用下書き](../skills/run-skill-feedback/SKILL.md) まで対応する。

Git の事前検査は既存の共通スクリプトを呼び、拒否を Antigravity の `decision: deny` に変換する。警告の場合は確認を要求する。編集後のマニフェストとルーブリックの通知は次のモデル呼び出しの前に渡す。失敗の観測記録と集計用のドラフトはワークスペースの `eval-log/harness-creator/antigravity/` に置く。Stop で集計するのはバックグラウンド作業を含めて終了した時点で、集計の成否に関わらず `decision: stop` を返し、停止は妨げない。外部知能のローカルエンジンは配布物に同梱される。

[Antigravity のカスタムエージェント](https://antigravity.google/docs/subagents/) · [ライフサイクルフック](https://antigravity.google/docs/hooks/)
