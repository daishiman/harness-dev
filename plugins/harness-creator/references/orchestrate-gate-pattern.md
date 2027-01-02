# 設計と実行の証拠

パッケージの構文、参照、schema は決定論の検査に委ねる。完成物の意味と利用者の条件への適合は [完成物の検査](../skills/run-build-skill/SKILL.md#完了検査) で一度扱う。実走が条件のときは該当する製品とモデルで観測した実行記録を保存する。

既存 CI が要求する設計とルーブリックの verdict は同じ完了検査の証拠から出す。機械で点が決まる項目は採点スクリプトへ渡し、変更を作成した文脈が判定や承認を兼ねないようにする。 [verdict の書式](../skills/run-build-skill/references/content-review-protocol.md)
