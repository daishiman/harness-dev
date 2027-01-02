---
status: confirmed
category: database
aggregate: 確定
spec_cells: [database.web, database.mobile, database.tablet, database.desktop-windows, database.desktop-linux, database.desktop-macos]
serves_goals: [G2, G3, G1]
---

# データベース (database)

- カテゴリ集約状態: **確定**
- 章確定マーカー: `status: confirmed`

## カテゴリ別収集状態

| プラットフォーム | 状態 | 根拠 |
|---|---|---|
| Web (web) | 確定 | 確定質疑: qa-rm-r5-permission-store。裏付け質疑 (`qa_refs`): `qa-rg2-domain-model`, `qa-rg-audit-store`, `qa-rg-audit-db`, `qa-rf-bulk-failure`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rb-user-count`, `qa-premise-free-tier`, `qa-rh-platform-mapping`, `qa-rb-admin-ui-devices`, `qa-r5-permission-store`, `qa-ro-domain-model`, `qa-ro-heavy-script`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G2, G3 |
| モバイル (mobile) | 確定 | 確定質疑: qa-rm-r5-permission-store。裏付け質疑 (`qa_refs`): `qa-rg2-domain-model`, `qa-rg-audit-store`, `qa-rg-audit-db`, `qa-rf-bulk-failure`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rb-user-count`, `qa-premise-free-tier`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ri-mobile-claude`, `qa-premise-paid-clients`, `qa-r5-permission-store`, `qa-ro-domain-model`, `qa-ro-heavy-script`, `qa-ro-mobile-tools`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| タブレット (tablet) | 確定 | 確定質疑: qa-rm-r5-permission-store。裏付け質疑 (`qa_refs`): `qa-rg2-domain-model`, `qa-rg-audit-store`, `qa-rg-audit-db`, `qa-rf-bulk-failure`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rb-user-count`, `qa-premise-free-tier`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ri-mobile-claude`, `qa-premise-paid-clients`, `qa-r5-permission-store`, `qa-ro-domain-model`, `qa-ro-heavy-script`, `qa-ro-mobile-tools`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| デスクトップ (Windows) (desktop-windows) | 確定 | 確定質疑: qa-rm-r5-permission-store。裏付け質疑 (`qa_refs`): `qa-ro-domain-model`, `qa-rg-audit-store`, `qa-rg-audit-db`, `qa-rf-bulk-failure`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rb-user-count`, `qa-premise-free-tier`, `qa-rn-script-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-permission-store`, `qa-ro-heavy-script`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |
| デスクトップ (Linux) (desktop-linux) | 確定 | 確定質疑: qa-rm-r5-permission-store。裏付け質疑 (`qa_refs`): `qa-ro-domain-model`, `qa-rg-audit-store`, `qa-rg-audit-db`, `qa-rf-bulk-failure`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rb-user-count`, `qa-premise-free-tier`, `qa-rn-script-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-permission-store`, `qa-ro-heavy-script`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |
| デスクトップ (macOS) (desktop-macos) | 確定 | 確定質疑: qa-rm-r5-permission-store。裏付け質疑 (`qa_refs`): `qa-ro-domain-model`, `qa-rg-audit-store`, `qa-rg-audit-db`, `qa-rf-bulk-failure`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rb-user-count`, `qa-premise-free-tier`, `qa-rn-script-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-permission-store`, `qa-ro-heavy-script`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |

## 上流指針 (doctrine anchors)

> 本章の設計判断が従う上流の正本 (1 concern 1 authority)。具体技術ではなく上流工程を導く規範であり、下位の技術選定は本節と矛盾してはならない。正本: `ref-system-design-knowledge/references/doctrine-anchor-registry.json`

| 設計 concern | 上流の正本 (authority) | 導く範囲 | 出典 | 最終確認 | 本章の確定セルへの反映 |
|---|---|---|---|---|---|
| data-access | Robert C. Martin — Clean Architecture | 永続化を境界の外側へ追い出し interface adapter で隔離する | Clean Architecture — gateways/repositories boundary | 2026-07-12 | Clean Architecture の data-access 指針 (永続化を境界の外へ出し、adapter で隔離する) を、この章では保存先を責務で2つに分けることで適用した。D1 は、利用者・権限・プラグイン・監査ログ・使用量の集計 (usage_daily) の正本。KV は、OAuth の client・grant・token (workers-oauth-provider が管理する)。プラグインの本文は Worker に build のときに同梱し、実行時にどちらの保存先からも読まない。プラグインの経路の配布は GitHub の public repository に任せ、保存先を持たない。Better Auth の表 (E1〜E5) は library が持つ境界とみなし、列を手で足さない。業務の判定がこれらの保存先の形を知らずに済むよう、読み書きを adapter にまとめる。3点確認と監査を、不変条件4つを守る往復1回 (1文か、同じ batch の中の INSERT と SELECT)で行う処理も、この adapter の中に閉じる。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |
| reliability | Google SRE | SLO/エラーバジェット・冗長性・スケーリング・監視の上流指針 | https://sre.google/books/ | 2026-07-12 | Google SRE の reliability 指針のうち、冗長性はマネージドの D1 に任せ、二重化しない。復旧には Time Travel (Free で7日) を使う。監査ログも同じ database にあるので、復元すると一緒に巻き戻る (qa-rj-backup a)。database ごと失ったときに戻せるかは未確認。D1 の日次上限に達した日は、Worker は MCP の呼び出しを拒否に倒す (fail-closed)。前もって気付けるのは保存量だけで、usage_daily の7割の警告で知る。書込み・読み取りの日次上限には翌日の usage_daily で気付き、その日の拒否は T8 の受け入れた残る危険とする。データベースの数値の目標 (SLO) は、実測が無い段階なので置かない。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |

## 確定内容 (質疑録)

> 本章の各確定セルが何を根拠に確定したかの実体。`qa_ref` が主たる接地根拠、`qa_refs` がそれを支える裏付け質疑であり、いずれも qa_log (spec-state.json) の逐語である。ここに現れない主張は本章の確定内容ではない。

### Web (web)

- 資するゴール: G2, G3

#### 主たる接地根拠: `qa-rm-r5-permission-store`

**問**

（Round M R5 権限データ）ドメインモデル（E10 権限が中心、呼出しごとの3点の確認）を起点にしたとき、利用者・権限・プラグインの公開状態の保存先はどれにしますか？
選択肢 (提示順): a. D1 — SQL で一覧・検索し、付与・取消をトランザクションで守れる。そのかわり3点の確認が日次の読取り上限に数えられ、migration の管理が要る / b. KV — 読取りが速く migration が要らない。そのかわり取消の反映が遅れうる。一覧・検索に向かず、Better Auth と DB が2つになる / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

a. D1

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。保存先の比較では、a (D1) の不利な点に、3点の確認が呼出しごとに D1 の読み取りになり日次の上限 (500万行/日) に数えられることを書いた。利用者は a (D1) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-permission-store (無料枠の日次上限を確かめることを条件にした a) と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

#### 裏付け質疑: `qa-rg2-domain-model` — 旧版（置き換え先: `qa-ro-domain-model`）

> **旧版** — この問答は `qa-ro-domain-model` で置き換えられた (`2026-11-25T13:08:31Z`)。
> 下の問・答は凍結された記録の逐語で、現行の接地根拠ではない。現行の問答は置き換え先を参照すること。
> - 置き換えの理由: 旧 entry は、Worker が token 付きでプラグインを配る前提 (E11 配布 token・E8 の archive の sha256) と、監査ログは追記だけという前提で E1〜E14 を確定していた。Round N〜N4 の決定 (Worker から配らない) と Round L の回答 (管理者が消せる) に合わせ、同じ domain-model の論点を Round O の O1 で改訂案として問い直し、利用者は a (この案で確定する) を選んだ。

**問**

```text
（Round G2 データの構成）（Round G2 データの構成）本文の案1（E1〜E14 のエンティティと関係、MCP 呼出し時の3点の確認）を、domain-model として確定しますか？
選択肢 (提示順): a) この案で確定する — 次の設計（表の定義）へ進める。そのかわり、後で変えるときは reopen して問い直す手順が要る / b) 一部を直してから確定 — 直す点を反映した案を、もう一度示してから確定する。そのかわり、確定は次の回になる。直す点は「Other」に書く / 保留 — いまは決めず、あとで決める / 自由記述 (Other)
```

**答**

```text
a) この案で確定する
```

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で案の全文 (表) を示し、選択肢は『a) この案で確定する / b) 一部を直してから確定 / 保留』の順に並べた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。domain-model の論点 (主要エンティティと関係の列挙) を確定する問。これまでの決定 (dec-mcp-auth=opt-b workers-oauth-provider と KV の OAUTH_KV / dec-plugin-distribution=opt-b Worker が token 付きで配布 / dec-worker-topology=opt-b Worker 1 つで /<plugin>/mcp の path で分ける / dec-permission-store=opt-a D1 / dec-mcp-capabilities=opt-b tools・prompts・resources / dec-script-runtime=opt-b TypeScript、Round A〜G) とキット (aidd-agent-kit 1.11.0 better-auth-google-gate) の表構成に合わせた案を本文で示した。案の全文: 【D1・Better Auth が生成する表 (キットの規則で手で簡略化しない)】E1 user (Google の識別子とメールアドレス) / E2 account (Google との連携) / E3 session (既定 7 日で期限切れ、cookieCache を使わず取消がすぐ効く) / E4 verification (確認用の一時データ) / E5 twoFactor (全員の TOTP、Round F)。【D1・アプリの表 (監査ログも同じ database、Round G)】E6 利用者プロフィール (role=admin/member で admin は依頼者 1 人、status=active/suspended、deleted_at=ゴミ箱、last_login_at はログイン時だけ更新) / E7 許可リスト (招待するメールアドレス、初回ログインで E1 と照合、hd は使わない、Round A) / E8 プラグイン (名前・版・公開の状態・archive の sha256・deleted_at、『公開』の意味は Round H で決める) / E9 capability (tool/prompt/resource の別) / E10 権限 (利用者×プラグイン、付与した admin と時刻、deleted_at、一括の変更は全部戻す) / E11 配布 token (hash だけを保存、失効の時刻) / E12 監査ログ (追記だけで 90 日で消す、actor はメールアドレスではなく内部の利用者 ID、action・対象・結果・時刻、MCP の全呼出しを 1 行ずつ)。【KV・workers-oauth-provider が持つ】E13 OAuth client (Claude Code や Codex などの MCP client) / E14 OAuth grant と token (利用者×client、props に利用者 ID を入れ暗号化、token と code は hash だけ、grant は既定 30 日)。【関係】E1 に対して E6・E5 は 1 対 1、E3・E2 は 1 対多 / E7 と E1 は 1 対 0 か 1 (初回ログインで結び付く) / E1 と E8 は E10 を介して多対多 / E8 に対して E9 は 1 対多 / E1 に対して E11 は 1 対多 / E1 に対して E14 は 1 対多、E13 に対して E14 も 1 対多 / E12 は E1 (actor) に多対 1、E8 (対象、無い行もある) に多対 0 か 1。【MCP 呼出し時の確認 (Round F の a)】token の props から利用者 ID を取り出し、D1 で E6 の status=active・E10 の有効な権限・E8 が公開されていることの 3 点を確かめる。利用者は a (この案で確定する) を選んだ。 / 回答時刻: 2026-11-24T23:05:49Z)

#### 裏付け質疑: `qa-rg-audit-store`

**問**

（Round G 記録の置き場）（Round G 記録の置き場）Round A で決めた「MCP の全呼出しを記録する」の記録を、どこに置きますか？（D1 Free の書込みは10万行/日で、超えるとその日は D1 の全クエリと権限の確認が止まります）
選択肢 (提示順): a) D1 に1行ずつ — Round A の決定のまま D1 に全件を残し、管理 UI で SQL で集計できる。そのかわり、推定1万回/日で書込み枠の約3割を使い、利用が増えると権限の確認ごと止まりうる。キットの「監査ログは重要操作のみ」から外れる / b) 重要操作はD1、呼出しはAE — D1 の書込み枠を権限の確認のために空けておけ、呼出しの記録は Analytics Engine に3か月残る。そのかわり、書込みのときに標本化されることがあり、1件ずつ必ず取り出せる保証は無い。管理 UI から読み取る方法は未確認 / c) 呼出しは Workers Logs — 記録を書き込む実装を足さずに済み、D1 も Analytics Engine も使わない。そのかわり、保持は3日だけで、管理 UI で集計する方法は未確認 / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) D1 に1行ずつ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。security-posture / data-persistence の論点のうち、Round A (qa-ra-audit-scope) で決めた『MCP の全呼出しの記録』の置き場所を決める問。問の前に、3 案の利点・不利な点を対称に書いた比較表を示した。表には、キット (aidd-agent-kit 1.11.0 better-auth-google-gate free-tier-guardrails.md) の『推奨：監査ログは重要操作のみ』から Round A の c が外れること、D1 Free の書込み 10 万行/日を超えると 00:00 UTC まで全クエリが止まり Round F で決めた呼出しごとの許可確認も止まること (出典: cloudflare-d1 pricing)、見積りの仮定 (50 人 × 200 回/日 = 1 万回/日・index 2 本で rows written 約 3 倍、推定と明記)、Analytics Engine は保存 3 か月・Free 書込み 10 万件/日・現在は課金されない・書込み時に標本化され個々の記録を取り出せる保証が無いこと (出典: cloudflare-analytics-engine pricing / limits / sampling)、Workers Logs は Free 20 万件/日・保持 3 日 (出典: cloudflare-workers-observability) を書いた。AI の推奨 (参考: b) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (D1 に 1 行ずつ、Round A の決定のまま) を選んだ (AI の推奨とは異なる選択)。a の不利な点として示した『推定 1 万回/日で書込み枠の約 3 割を使い、利用が増えると権限の確認ごと止まりうる』は、後続の設計で D1 の書込み量の上限管理として扱う。 / 回答時刻: 2026-11-24T22:55:03Z)

#### 裏付け質疑: `qa-rg-audit-db`

**問**

（Round G 監査のDB）（Round G 監査のDB）監査ログを、権限と同じ D1 database に置きますか、それとも別の database に分けますか？（Round F で決めた Time Travel の復元は、database 全体を上書きします）
選択肢 (提示順): a) 同じ database — 構成が単純で、権限の変更と監査の記録を1つの batch（トランザクション）で一緒に書ける。そのかわり、Time Travel で戻すと、戻した時点より後の監査の記録も消える / b) 別の database — 権限を戻しても、監査の記録は残る。そのかわり、database をまたぐトランザクションは出典に記載が無く、片方だけ書けたときの扱いを決める必要がある。Free の10 DB のうち1つを使う / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) 同じ database

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。data-persistence / security-posture の論点のうち、監査ログを権限と同じ D1 database に置くかを決める問。問の前に、2 案の利点・不利な点を対称に書いた比較表を示し、Round F で決めた Time Travel の復元は database 全体を上書きすること (出典: cloudflare-d1 time-travel)、同じ database なら権限の変更と監査の記録を 1 つの batch (トランザクション) で書けること (出典: cloudflare-d1 worker-api/d1-database)、database をまたぐトランザクションは出典に記載が無いこと、Free は 10 DB まで (出典: cloudflare-d1 limits) を書いた。AI の推奨 (参考: b) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (同じ database) を選んだ (AI の推奨とは異なる選択)。a の不利な点として示した『Time Travel で戻すと、戻した時点より後の監査の記録も消える』は、後続の設計で復元の手順 (ops-runbook) の中で扱う。 / 回答時刻: 2026-11-24T22:55:03Z)

#### 裏付け質疑: `qa-rf-bulk-failure`

**問**

（Round F 一括の失敗）管理 UI で権限を一括で付与・取消している途中に一部が失敗したとき、どう扱いますか？
選択肢 (提示順): a) 全部戻す — すべて成功したときだけ反映する。権限が中途半端な状態にならない。そのかわり、件数が多いときの送り方（1回50クエリまで）を設計で確かめる必要がある / b) 成功分を残す — 失敗した分を一覧で示し、再実行できるようにする。大量の件数でも少しずつ進められる。そのかわり、再実行するまで権限が一部だけ反映された状態が続く / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) 全部戻す

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。data-persistence の論点のうち、一括の付与・取消が途中で失敗したときの整合性 (トランザクション境界) を決める問。問の前に、2 案の利点・不利な点を対称に書いた表を示し、D1 の batch は SQL トランザクションで 1 文の失敗で全体が取り消されること (出典: cloudflare-d1 worker-api/d1-database)、Free は 1 呼び出し 50 クエリまでで最大約 1,150 件の送り方は設計で確かめることを書いた。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T22:21:34Z)

#### 裏付け質疑: `qa-rf-restore-window`

**問**

（Round F 戻せる期間）権限や利用者のデータを、最大で何日前の状態まで戻せるようにしますか？
選択肢 (提示順): a) 7日 — D1 の Time Travel だけで足り、追加の費用も仕組みも要らない。そのかわり、8日以上前には戻せず、戻すときは database 全体を上書きする / b) 30日 — 長くさかのぼれる。そのかわり、日次の export を R2 に保存する仕組みが要り、export の実行中は D1 が止まる。R2 は無料枠を超えると課金される / c) 90日 — さらに長くさかのぼれる。そのかわり、b の不利な点に加えて保存の量が約3倍になり、無料枠を超えやすい / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) 7日

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。ops-runbook / data-persistence の論点のうち、キット (aidd-agent-kit 1.11.0 app-excellence 01-requirements §4) の既定『日次バックアップ/削除はゴミ箱方式/保持期間は依頼者確認』の保持期間を決める問。問の前に、3 案の利点・不利な点を対称に書いた表を示し、D1 Time Travel は Free 7 日で database 全体を上書きして戻すこと・追加費用が無いこと (出典: cloudflare-d1 time-travel)、30/90 日には日次 export を R2 に置く仕組みが要り export 中は他のリクエストが止まること (出典: cloudflare-d1 import-export-data)、R2 の無料枠は 10 GB-month で超過分は課金され支払い方法の登録の要否は記載が無いこと (出典: cloudflare-r2 pricing) を書いた。AI の推奨 (参考: a、無料枠の前提に追加の仕組みなしで収まる) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T22:21:34Z)

#### 裏付け質疑: `qa-rj-backup`

**問**

（Round J バックアップ）J3: 権限と監査ログを入れた D1 のバックアップをどうしますか？（Time Travel で戻すと database 全体が上書きされ、監査ログも一緒に巻き戻ります）
選択肢 (提示順): a) Time Travel だけ — 利点: 追加の仕組みも費用も要らず「7日まで戻せる」と合う / 不利: 7日より前には戻せず、database ごと消えたときに戻せるかは未確認 / b) R2 にも export — 利点: 別の場所に残り 7日より前にも戻せる / 不利: export 中は他のリクエストが止まる、R2 の Free 枠の管理、API token を GitHub の secret に置く、.sql のメールアドレスの保管の管理が要る / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

a) Time Travel だけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で J1〜J4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (J2: Codex の MCP の文書に記載されている機能は tools だけで prompts・resources の記載は無い: codex-mcp / J3: Time Travel の復元は database をその場で上書きし、監査ログも同じ database にあるので一緒に巻き戻る: cloudflare-d1 / J4: D1 は日次上限に達するとその日はクエリできない: cloudflare-d1) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。data-persistence / ops-runbook の論点のうち、権限と監査ログを入れた D1 (dec-permission-store・qa-rg-audit-db) のバックアップを決める問。前提として、Time Travel の復元は database をその場で上書きし (逐語 "overwrites the database in place"、出典: cloudflare-d1)、監査ログも同じ database にあるので一緒に巻き戻ることを示した。2 案の比較表を示した: a) D1 の Time Travel (Free は 7 日) だけに頼る (利点: 追加の仕組みも費用も要らず、Round F の『7 日まで戻せる』(qa-rf-restore-window) とも合う / 不利: 7 日より前には戻せず、database ごと消えたときに戻せるかは出典で未確認)、b) a に加えて GitHub Actions で定期的に `wrangler d1 export --remote` を実行し .sql を R2 に保存する (利点: Time Travel とは別の場所に残るので 7 日より前にも戻せる / 不利: export の実行中は他のリクエストが止まり (逐語 "A running export will block other database requests."、出典: cloudflare-d1)、R2 の Free 枠 (10 GB-month) を管理する必要があり Free で支払い方法の登録が要るかは記載が無い、Cloudflare の API token を GitHub の secret に置く、.sql にはメールアドレスが入るので保存先の権限の管理が要る)。AI の推奨 (参考: b) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (Time Travel だけ) を選んだ (AI の推奨とは異なる選択)。バックアップは D1 の Time Travel (7 日) だけとし、R2 への export は行わない。a の不利な点 (7 日より前に戻せない・database ごと失ったときの復旧は未確認・復元で監査ログも巻き戻る) は、ops-runbook の注意点として残す。 / 回答時刻: 2026-11-24T23:59:57Z)

#### 裏付け質疑: `qa-rb-user-count`

**問**

（Round B 人数）プラグインと MCP を使う指定利用者は、何人くらいを見込みますか？
選択肢 (提示順): a) 10人以下 — 1人あたり1日約10,000回まで呼べる / b) 11〜50人 — 1人あたり1日約2,000〜9,000回まで呼べる / c) 51人以上 — 1人あたり1日約2,000回未満。人数次第で無料枠の上限に近づく / 保留 — 今は決めない / 自由記述 (Other)

**答**

b) 11〜50人

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。選択肢の説明には Workers Free の 100,000 リクエスト/日を人数で割った 1 人あたりの呼び出し上限を示した。 / 回答時刻: 2026-11-24T14:14:30Z)

#### 裏付け質疑: `qa-premise-free-tier`

**問**

（問なし・利用者の自発的な補足）R5 の4問への回答の直後に、利用者が自分から送った前提条件

**答**

原則無料枠で使えるっていうところが大前提です。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問いに対する回答ではなく、利用者が作業中に自発的に送ったメッセージを逐語で記録した。 / 回答時刻: 2026-11-24T13:33:11Z)

#### 裏付け質疑: `qa-rh-platform-mapping`

**問**

（Round H 列の対応）（Round H 列の対応）本文の H1 の案（web＝PC のブラウザの管理 UI、desktop-macos／windows／linux＝各 OS の Claude Code と Codex、サーバー側の決定は6列に共通）を、列の対応として確定しますか？
選択肢 (提示順): a) この案で確定する — 48セルの決着へ進める。そのかわり、後で変えるときは reopen して問い直す手順が要る / b) 一部を直してから確定 — 直す点を反映した案を、もう一度示してから確定する。そのかわり、確定は次の回になる。直す点は「Other」に書く / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) この案で確定する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で H1 の案 (表) と H2〜H4 の比較表 (各案の利点と不利な点を対称に記載) を示した。H1 の選択肢は『a) この案で確定する / b) 一部を直してから確定 / 保留』の順、H2〜H4 は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。回答には自由記述 (Other) を含む (H2・H3)。target-platforms の論点 (収集マトリクスの 6 platform 列がこの対象で何を指すか) を確定する問。本文で示した案の全文: web = PC のブラウザで開く管理 UI (権限の付与と取消・公開・監査ログの閲覧、Round B・Round E) / desktop-macos・desktop-windows・desktop-linux = その OS で動く Claude Code と Codex (Worker から token 付きでプラグインを取得して導入し、MCP に接続して呼び出す) / mobile・tablet は H2 で決める。サーバー側 (Worker・D1・KV・認可) は 1 つだけなので 6 列すべてに同じ決定を当て、列によって違うのはクライアント側の導入手順・設定ファイル・callback の受け方だけ。出典: claude-code-setup (macOS 13 以上・Windows 10 1809 以上・Ubuntu 20.04 以上など)、codex-cli-install (Mac/Linux 向けの script と Windows 向けの PowerShell、OS ごとの実行ファイルが release に並ぶ)。案の承認なので AI の推奨は示していない。利用者は a (この案で確定する) を選んだ。 / 回答時刻: 2026-11-24T23:37:06Z)

#### 裏付け質疑: `qa-rb-admin-ui-devices`

**問**

（Round B 管理UI端末）管理 UI（権限と公開の運用）は、どの端末のブラウザから使いますか？
選択肢 (提示順): a) PC だけ — 画面設計が1種類で済む。外出先から権限を取り消せない / b) PC とスマホ — 外出先から取消ができる。狭い画面の設計が要る / c) PC・スマホ・タブレット — どの端末でも使える。3種類の画面幅で確認が要る / 保留 — 今は決めない / 自由記述 (Other)

**答**

c) PC・スマホ・タブレット

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。 / 回答時刻: 2026-11-24T14:14:30Z)

#### 裏付け質疑: `qa-r5-permission-store`

**問**

（R5 権限データ）利用者・権限・プラグインの公開状態を保存するデータストアは、どれにしますか?
選択肢 (提示順): a. Cloudflare D1 — SQLite 系の DB。利点: SQL で一覧・検索でき、Time Travel 7日、Better Auth の保存先に使える。不利: 日次上限で当日は停止、migration の管理が要る / b. Workers KV — key-value ストア。利点: 読み取りが速く migration 不要。不利: 書き込み 1,000回/日、結果整合で取消の反映が遅れうる、Better Auth に使えない / 保留・追加で比較したい — 今は決めず、追加の比較材料や別の案を検討する / 自由記述 (Other)

**答**

一番の内容で行きたいなと思ってますが、無料で使えるようにしておきたいなと思ってます。これってプラグインを実行するときにデータベースでデータストアを使うとか、そういうような形で使えば使うほど、この辺使えなくなる、上限に達する、日次上限に達するとかっていうわけではないですよね。利用者とか権限とかプラグイン、これを使う場合に利用者の数が増えたりとか、プラグインの数が増えたりとかする場合に上限に達するかもってところですよね。通常に使う場合は問題なく使えますよね。この辺ちょっと確認した上で問題なければ、AのCloudflare D1でいきたいと思ってます。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に比較表を示し、比較の後の別の段で AI 推奨を「参考」として示した。推奨の印・既定選択なし。利用者は自由記述 (Other) で、無料枠の日次上限に達しないことを条件に a を選んだ。条件は 2026-11-24T13:36:18Z に D1 の公式 pricing で確認し (rows read はクエリが走査した行数で数え、index で減る)、結果を利用者へ報告した。 / 回答時刻: 2026-11-24T13:33:05Z)

#### 裏付け質疑: `qa-ro-domain-model`

**問**

（Round O データの構成）O1: データの構成を、本文の改訂案（E11 配布 token を削除、E8 から archive の sha256 を外し MCP の経路を作ったプラグインだけを載せる、E12 は管理者が消せる）で確定しますか？
選択肢 (提示順): a) この案で確定する — 次の設計へ進める。そのかわり、後で変えるときは reopen して問い直す手順が要る / b) 一部を直してから確定 — 直す点を反映した案を、もう一度示してから確定する。そのかわり、確定は次の回になる。直す点は Other に書く / 保留 — いまは決めず、あとで決める。backend 章などは古い構成（E11 あり）のまま未確定として残る / 自由記述 (Other)

**答**

a) この案で確定する

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。domain-model の論点で、qa-rg2-domain-model (Round G2) の E1〜E14 を、Round N〜N4 の決定 (プラグインの経路は GitHub の public な marketplace で配り Worker から配らない、MCP の経路は Worker の中で完結する機能に限る、appr-004/appr-005) に合わせて改訂する案を確定する問。本文に、対象ごとにいまの確定内容と改訂案を並べた表を示した。改訂案の全文: 【D1・Better Auth が生成する表 (変えない)】E1 user / E2 account / E3 session (既定 7 日、cookieCache を使わない) / E4 verification / E5 twoFactor (全員の TOTP)。【D1・アプリの表】E6 利用者プロフィール (変えない) / E7 許可リスト (変えない) / E8 プラグイン (名前・版・公開の状態・deleted_at。archive の sha256 を外し、MCP の経路を作ったプラグインだけを載せる) / E9 capability (tool/prompt/resource の別。MCP の経路から外したもの (hook・手元のファイルを扱う script) は載せず、外したものの一覧は Harness Creator が出す) / E10 権限 (変えない) / E11 配布 token (削除。Worker から配らないため) / E12 監査ログ (90 日で消す・管理者が消せる。Round L の回答に合わせる)。【KV・workers-oauth-provider】E13 OAuth client / E14 OAuth grant と token (変えない)。【関係】E1 と E11 の 1 対多を外す。ほかは変えない。【呼び出しのたびの 3 点の確認】E6 が有効・E10 に権限がある・E8 が公開中 (変えない)。 AI の推奨 (参考: a、信頼度 高。変更は廃止に伴う削除と決定済みの内容に合わせる修正だけ) を示した。利用者は a (この案で確定する) を選んだ (AI の推奨と同じ選択)。qa-rg2-domain-model を置き換える。 / 回答時刻: 2026-11-25T13:00:50Z)

#### 裏付け質疑: `qa-ro-heavy-script`

**問**

（Round O 重い処理）O3: MCP の経路で、CPU 10 ms を超える script をどう扱いますか？
選択肢 (提示順): a) MCP では提供しない — G4 の自動で外す一覧に加える。利点: 無料枠のまま Worker の中で完結し、N2 と同じ仕組み。不利: 外部の利用者が使えない機能が増え、どれが外れるかは測るまで分からない / b) 分割して何回かの呼び出し — 利点: 外部の利用者が使える機能を多く残せる。不利: 途中の状態を D1 か呼び出し側に持たせる仕組みと試験が要り、D1 の書き込みが増える。分割できない処理には効かない / 保留 — パリティ試験で CPU 時間を測ってから決める。それまでは扱いが未定のまま残る / 自由記述 (Other)

**答**

b) 分割して何回かの呼び出し

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。infra-topology / api-contract の論点のうち、MCP の経路で Workers Free の CPU 10 ms を超える script の扱いを決める問。本文で、前の回答 (qa-rh-heavy-script、Round H『原則、手元の PC で実行』) は Round N2 で『MCP の経路は手元で何も実行しない』(qa-rn2-local-file-script) と決めたことで前提が無くなったこと、Workers Paid (最大 5 分) は制約 C2 (無料プランの範囲) に反するので案から外したこと、どの script が 10 ms を超えるかはまだ測っていないこと、を示した。2 案の比較: a) MCP では提供しない (G4 の自動で外す一覧に加える) (利点: 無料枠のまま Worker の中だけで完結し、N2 の扱いと同じ仕組みで済む / 不利: 外部の利用者が使えない機能が増え、どれが外れるかは測るまで分からない)、b) 分割して何回かの呼び出しにする (利点: 外部の利用者が使える機能を多く残せる / 不利: Worker は状態を持たないため途中の状態を D1 か呼び出し側に持たせる仕組みが要り、D1 への書き込みと試験が増える。分割できない処理には効かない)。AI の推奨 (参考: a、信頼度 中。G4 の自動で外す仕組みに乗せられ、パリティ試験で測ったあと分割できるものだけ個別に戻せる) を示した。利用者は b (分割して何回かの呼び出し) を選んだ (AI の推奨とは異なる選択)。解釈: MCP の経路で 10 ms を超える script は、1 回の呼び出しが 10 ms に収まる単位へ分け、途中の状態は D1 か呼び出し側 (継続用の token) に持たせる。分割しても収まらない処理は、N2 と同じく MCP の経路から外し、G4 の一覧に載せる。どの script が該当するかは、パリティ試験で CPU 時間を測って振り分ける。qa-rh-heavy-script を置き換える。 / 回答時刻: 2026-11-25T13:00:50Z)

#### 裏付け質疑: `qa-rp-performance`

**問**

（Round P 速度）Round O の回答の記録を終えた後に、利用者が自発的に送った依頼。論点: タスクの実行 (MCP の呼び出し)・バックエンド (Worker)・データベース (D1) の速度を上げる方法が仕様に入っているか、無ければ整え直すこと
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

これ、タスクの実行とかその辺のバックエンド、データベースとか、この速度を速くする方法を反映させておいてほしいです。今のままだと速度、結構時間かかりそうな印象ですが、速度を最適化するための方法を整え直しているかってところを確認してください。それ以外の内容で問題がなければ、issueに上げずに全ての内容を実行していきたいなというふうに思っています。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。Round O の4問の記録の後に、利用者が自発的に送った依頼である。AI は選択肢も推奨も示していない。利用者は、速度を上げる方法を仕様に反映すること、いまの仕様では時間がかかりそうという印象を確かめること、それ以外に問題が無ければ issue に上げずに全てを実行することを述べた。AI はこれを、速度の設計の中身を AI に任せる指示と解釈した。AI が調べたところ、いまの仕様には速度の目標・計測・配置・索引・往復の回数の設計が無かった。そこで公式の資料 (cloudflare-d1・cloudflare-workers-limits・cloudflare-workers-placement・workers-oauth-provider。2026-11-25 取得) を根拠に、上限 (守る制約)・構造の予算 (試験の合否条件)・観測する指標 (規範ではない) の3層で設計し、関係する7章の適用記述を書き直した。設計の中身は agent-inference で、章の適用記述の basis に agent-inference と記す。利用者の決定は「速度の設計を仕様に入れること」と「問題が無ければ問わずに進めること」までで、個々の数値 (access token 12時間など) を利用者が選んだわけではない。 / 回答時刻: 2026-11-25T13:18:46Z)

### モバイル (mobile)

- 資するゴール: G1, G2, G3

#### 主たる接地根拠: `qa-rm-r5-permission-store`

**問**

（Round M R5 権限データ）ドメインモデル（E10 権限が中心、呼出しごとの3点の確認）を起点にしたとき、利用者・権限・プラグインの公開状態の保存先はどれにしますか？
選択肢 (提示順): a. D1 — SQL で一覧・検索し、付与・取消をトランザクションで守れる。そのかわり3点の確認が日次の読取り上限に数えられ、migration の管理が要る / b. KV — 読取りが速く migration が要らない。そのかわり取消の反映が遅れうる。一覧・検索に向かず、Better Auth と DB が2つになる / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

a. D1

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。保存先の比較では、a (D1) の不利な点に、3点の確認が呼出しごとに D1 の読み取りになり日次の上限 (500万行/日) に数えられることを書いた。利用者は a (D1) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-permission-store (無料枠の日次上限を確かめることを条件にした a) と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-rg2-domain-model` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-store` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-db` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-bulk-failure` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

#### 裏付け質疑: `qa-scope-platforms-001`

**問**

（対象プラットフォーム）MCP を使う環境として対象にするものをすべて選んでください。
選択肢 (提示順): 1) macOS — Mac 上の Claude Code / Codex から使う / 2) Windows — Windows 上の Claude Code / Codex から使う / 3) Linux — Linux 上（サーバーや CI を含む）の Claude Code / Codex から使う / 4) スマホ・タブレット — claude.ai などのモバイルアプリ経由で使う（Claude Code・Codex 自体は端末上で動かない） / 自由記述 (Other)

**答**

macOS, Windows, Linux, スマホ・タブレット

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示し利用者が選択。推奨の印・既定選択なし。複数選択。 / 回答時刻: 2026-11-24T12:44:59Z)

- 裏付け質疑 `qa-rb-admin-ui-devices` — 本章の上掲に既出

#### 裏付け質疑: `qa-rh-mobile-scope`

**問**

（Round H スマホの範囲）（Round H スマホ・タブレット）スマホ・タブレットでは何を使えるようにしますか？
選択肢 (提示順): a) 管理 UI だけ — 認可の戻り先と試験の範囲が狭い。そのかわり、外出先のスマホからはプラグインの機能を使えない / b) MCP も使えるようにする — Claude アプリと claude.ai のカスタムコネクタから使える。そのかわり、戻り先の許可と試験が増える。Free プランの人はカスタムコネクタが1つまで。Codex は未確認 / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

2の内容で、codexにも対応して欲しい

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で H1 の案 (表) と H2〜H4 の比較表 (各案の利点と不利な点を対称に記載) を示した。H1 の選択肢は『a) この案で確定する / b) 一部を直してから確定 / 保留』の順、H2〜H4 は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。回答には自由記述 (Other) を含む (H2・H3)。target-platforms / context-of-use の論点のうち、mobile・tablet 列で何を使えるようにするかを決める問。問の前に 2 案の比較表を示した: a) 管理 UI だけで MCP は PC の Claude Code と Codex だけ (利点: 認可の戻り先は Claude Code の loopback と Codex の callback だけで済み試験の範囲が狭い / 不利: 外出先のスマホからプラグインの機能を使えない)、b) Claude アプリと claude.ai のカスタムコネクタからも MCP を使う (利点: スマホ・タブレットでも機能を使え、認証の仕組みは claude.ai・Desktop・mobile・Claude Code で共通 (出典: claude-custom-connectors) / 不利: 戻り先 https://claude.ai/api/mcp/auth_callback の許可と試験が要る、Free プランのカスタムコネクタは 1 つまでで dec-worker-topology の path 分けだと Free の人は 1 プラグインしか使えない、Codex をスマホから使えるかは取得済みの出典に記載が無い (未確認))。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は自由記述 (Other) で『2の内容で、codexにも対応して欲しい』と答えた。提示順 2 番目の b (MCP も使えるようにする) に Codex への対応を加えたものと解釈する (AI の推奨とは異なる選択)。Codex をモバイル・タブレットから使えるかは出典で未確認のため、後続で公式文書を取得して確かめ、使えないと分かった場合は利用者に確認し直す。 / 回答時刻: 2026-11-24T23:37:06Z)

#### 裏付け質疑: `qa-ri-mobile-claude` — 旧版（置き換え先: `qa-ro-mobile-tools`）

> **旧版** — この問答は `qa-ro-mobile-tools` で置き換えられた (`2026-11-25T13:08:31Z`)。
> 下の問・答は凍結された記録の逐語で、現行の接地根拠ではない。現行の問答は置き換え先を参照すること。
> - 置き換えの理由: 旧 entry は、手元で動く処理を Claude のモバイルアプリと claude.ai から呼べないことを前提に、読む内容と管理 UI に絞っていた。MCP の tool がすべて Worker で動く構成になって前提が無くなったため、同じモバイルで使える範囲の論点を Round O の O4 で問い直し、利用者は a (tool も使えるようにする) を選んだ。

**問**

```text
（Round I スマホの機能）I2: 手元で動く処理は Claude のモバイルアプリと claude.ai から呼べません。この 2 つで何を使えるようにしますか？
選択肢 (提示順): a) 読む内容と管理UI — Worker は認可・配布・管理 UI・prompts/resources だけ。利点: 手元実行の原則を崩さず Worker の CPU を使わない / 不利: Claude のスマホで tool は使えず、prompts/resources が使えるかも未確認 / b) 軽い処理は Worker — ファイル・git を使わず 10 ms に収まる処理は Worker でも動かす。利点: Claude のスマホからも一部の機能を使える / 不利: Worker 用と手元用の 2 系統を作って試験し、振り分けが要る / c) Claude スマホは対象外 — スマホは Codex (host の遠隔操作) と管理 UI だけ。利点: Worker が小さく、claude.ai の callback 試験と Free の 1 コネクタ制約が不要 / 不利: H2 の『Claude アプリから使う』を取り下げる / 保留 — 今は決めず、後の Round で扱う / 自由記述 (Other)
```

**答**

```text
a) 読む内容と管理UI
```

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で I1〜I4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (claude.ai とモバイルアプリの custom connector は Anthropic のクラウドから接続し server は公開インターネットから届く必要がある: claude-custom-connectors / Codex のスマホは macOS か Windows の host を遠隔操作し MCP と shell は host の設定と環境を使う: codex-mcp の remote-connections) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。target-platforms / context-of-use / infra-topology の論点のうち、手元で動く処理を Claude のモバイルアプリと claude.ai から呼べないこと (custom connector は Anthropic のクラウドから公開インターネット上の server へ接続する。出典: claude-custom-connectors) を前提に、その 2 つで何を使えるようにするかを決める問。Codex のスマホは macOS か Windows の host の手元で実行できる (出典: codex-mcp の remote-connections) と併記した。3 案の比較表を示した: a) Worker には認可・権限の確認・監査・配布・管理 UI と読むだけの内容 (prompts・resources) だけを置き、script を動かす tool は手元だけで使う (利点: 手元で実行する原則を崩さず Worker の CPU 10 ms を script に使わない / 不利: Claude のスマホでは tool を使えず、claude.ai とモバイルアプリで MCP の prompts・resources を使えるかは出典に記載が無い (未確認))、b) 手元のファイル・git・subprocess を使わず CPU 10 ms に収まる処理は Worker でも動かし Claude のスマホからも呼べるようにする (利点: Claude のスマホからも機能の一部を使える / 不利: 同じ機能を Worker 用と手元用の 2 系統で用意し両方を試験する、どれを Worker で動かすかを Round C3 のパリティ試験の CPU 時間で振り分ける必要がある)、c) Claude のモバイルアプリと claude.ai は対象から外し、スマホからは Codex (host の遠隔操作) と管理 UI だけを使う (利点: Worker は認可・配布・管理 UI だけで済み claude.ai の callback の許可と試験が要らず Free の custom connector 1 つまでの制約にも関わらない / 不利: H2 の『2 の内容』を取り下げ、Claude しか使わない人はスマホから機能を使えない)。AI の推奨 (参考: b) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (読む内容と管理 UI) を選んだ (AI の推奨とは異なる選択)。qa-rh-mobile-scope (b に Codex 対応を加える) のうち、Claude のモバイルアプリと claude.ai では script を動かす tool を出さず、prompts・resources と管理 UI に絞ることになる。a の不利な点として示した『claude.ai とモバイルアプリで prompts・resources を使えるかは未確認』は、後続で公式文書を取得して確かめ、使えないと分かった場合は利用者に確認し直す。 / 回答時刻: 2026-11-24T23:49:17Z)

#### 裏付け質疑: `qa-premise-paid-clients`

**問**

（問なし・利用者の自発的な補足）無料枠の前提 (qa-premise-free-tier) を当てはめる範囲について、利用者が自分から送った補足

**答**

CodexとかClaude Codeに関しては、有料プランに含まれているので、無料枠で進めるようにってところから除外してもらったらOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問いに対する回答ではなく、利用者が作業中に自発的に送ったメッセージを逐語で記録した。これにより無料枠の前提は Cloudflare 側にだけ当てはめ、Codex と Claude Code (claude.ai を含む) は有料プランの範囲として扱う。 / 回答時刻: 2026-11-24T13:40:22Z)

- 裏付け質疑 `qa-r5-permission-store` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-domain-model` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

#### 裏付け質疑: `qa-ro-mobile-tools`

**問**

（Round O スマホ）O4: Claude のモバイルアプリと claude.ai で、MCP の tool も使えるようにしますか？
選択肢 (提示順): a) tool も使えるようにする — 利点: スマホでも同じ機能を使え、接続元ごとに tool を分けずに済む。不利: claude.ai 経由の接続試験が要り、Free プランは custom connector が 1 つまで / b) 今のまま — 読む内容と管理 UI だけ。利点: 試験の範囲が今のまま。不利: claude.ai から接続すると tool も見えるため、OAuth client を見分けて隠す仕組みが要る / 保留 — いまは決めず、あとで決める。モバイルで使える範囲は Round I の回答のまま、前提が崩れた状態で残る / 自由記述 (Other)

**答**

a) tool も使えるようにする

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。target-platforms / context-of-use / infra-topology の論点のうち、Claude のモバイルアプリと claude.ai で何を使えるようにするかを決め直す問。本文で、前の回答 (qa-ri-mobile-claude、Round I『読む内容と管理 UI』) は『手元の処理はスマホから呼べない』ことを前提にしており、いまの構成では MCP の tool がすべて Worker で動くので、その前提が無くなったことを示した。2 案の比較: a) tool も使えるようにする (利点: 外部の利用者がスマホでも同じ機能を使え、Worker は接続元ごとに tool を分けずに済む / 不利: claude.ai の custom connector 経由の接続試験 (Anthropic のクラウドからの到達、callback) が要る。claude.ai の Free プランでは custom connector が 1 つまでなので、複数のプラグインを使うには有料プランか 1 つにまとめる構成が要る)、b) 今のまま (読む内容と管理 UI だけ) (利点: 試験の範囲が今のまま / 不利: 同じ MCP に claude.ai から接続すると tool も見えるため、OAuth client を見分けて tool を隠す仕組みが要る)。AI の推奨 (参考: a、信頼度 中。前提が無くなったので、接続元ごとに隠す仕組みを作るより単純) を示した。利用者は a (tool も使えるようにする) を選んだ (AI の推奨と同じ選択)。qa-ri-mobile-claude を置き換える。 / 回答時刻: 2026-11-25T13:00:50Z)

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### タブレット (tablet)

- 資するゴール: G1, G2, G3

#### 主たる接地根拠: `qa-rm-r5-permission-store`

**問**

（Round M R5 権限データ）ドメインモデル（E10 権限が中心、呼出しごとの3点の確認）を起点にしたとき、利用者・権限・プラグインの公開状態の保存先はどれにしますか？
選択肢 (提示順): a. D1 — SQL で一覧・検索し、付与・取消をトランザクションで守れる。そのかわり3点の確認が日次の読取り上限に数えられ、migration の管理が要る / b. KV — 読取りが速く migration が要らない。そのかわり取消の反映が遅れうる。一覧・検索に向かず、Better Auth と DB が2つになる / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

a. D1

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。保存先の比較では、a (D1) の不利な点に、3点の確認が呼出しごとに D1 の読み取りになり日次の上限 (500万行/日) に数えられることを書いた。利用者は a (D1) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-permission-store (無料枠の日次上限を確かめることを条件にした a) と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-rg2-domain-model` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-store` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-db` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-bulk-failure` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-admin-ui-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-mobile-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ri-mobile-claude` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-permission-store` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-domain-model` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-mobile-tools` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Windows) (desktop-windows)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-rm-r5-permission-store`

**問**

（Round M R5 権限データ）ドメインモデル（E10 権限が中心、呼出しごとの3点の確認）を起点にしたとき、利用者・権限・プラグインの公開状態の保存先はどれにしますか？
選択肢 (提示順): a. D1 — SQL で一覧・検索し、付与・取消をトランザクションで守れる。そのかわり3点の確認が日次の読取り上限に数えられ、migration の管理が要る / b. KV — 読取りが速く migration が要らない。そのかわり取消の反映が遅れうる。一覧・検索に向かず、Better Auth と DB が2つになる / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

a. D1

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。保存先の比較では、a (D1) の不利な点に、3点の確認が呼出しごとに D1 の読み取りになり日次の上限 (500万行/日) に数えられることを書いた。利用者は a (D1) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-permission-store (無料枠の日次上限を確かめることを条件にした a) と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-ro-domain-model` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-store` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-db` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-bulk-failure` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

#### 裏付け質疑: `qa-rn-script-runtime`

**問**

（Round N script の実行場所）プラグインの script をどこで動かすかの決定記録（dec-script-runtime）を、どれにそろえますか？
選択肢 (提示順): a) 手元の同梱 server — 手元の同梱 server が実行し、Worker は権限の確認と監査だけを行う（Round H・I の回答と一致）。利点: CPU 10ms・subprocess・ファイル書込みの制約を受けない / 不利: 利用者の PC に Node・Python と server が要り、オフラインでは動かない。手元のファイルを直接実行する使い方は止められない / b) Worker で実行 — 今の決定記録（opt-b: TS にそろえ Worker 1 つで動かす）のまま。利点: 手元に実行環境が要らず、全実行が Worker の確認の内側 / 不利: CPU 10ms・subprocess 不可・ファイル書込み不可で、手元のファイルを扱う script（subprocess 93・書込 168・git 17 本）が動かず、Round H・I の回答と食い違う / 保留 — いまは決めず、CPU 時間の実測や別の案を検討してから決める。記録の食い違いは残る / 自由記述 (Other)

**答**

b) Worker で実行

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N。4問を1回で提示、2026-11-25T12:12:06Z)。利用者の依頼「MCPとして使えるっていうところを大前提で、仕様の見直しを行ってほしい」を受け、問の前の本文で、MCP を大前提に読み直した4つの問題点 (1. 権限を取り消しても、手元に入れたプラグインでは機能が止まらない / 2. dec-script-runtime の記録 (opt-b: Worker で実行) が qa-rh-heavy-script・qa-ri-local-exec (手元の同梱 server で実行) と食い違う / 3. Worker は推論しないという課金の原則が仕様に無い / 4. 無料枠の設計条件 (OAuth token の TTL・stateless な createMcpHandler・run_worker_first) が抜けている。4 は問にせず根拠付きで足すと示した) を示した。手元の範囲と本文の置き場所は、各案の利点と不利な点を対称に書いた比較表を示し、script の実行場所と推論の扱いは、選択肢の説明に利点と不利な点を対称に書いた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: 手元の範囲 b、本文の置き場所 a、script の実行場所 a、推論の扱い a) は、比較の後の別の段で示した。利用者は b (Worker で実行) を選んだ (AI の推奨 a とは異なる)。qa-rn-channel-separation と合わせ、MCP の経路の script は Worker で実行し、プラグインの経路の script は今どおり手元で実行すると解釈した。選択肢の説明で示した不利な点 (CPU 10ms・subprocess 不可・ファイル書込み不可のため、手元のファイルを扱う script は Worker では動かない) は残るので、MCP の経路でのその扱いを続く問で確かめる。qa-rh-heavy-script・qa-ri-local-exec は経路が1つの前提での回答で、経路を切り離した後の扱いも続く問で確かめる。 / 回答時刻: 2026-11-25T12:16:04Z)

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-permission-store` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Linux) (desktop-linux)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-rm-r5-permission-store`

**問**

（Round M R5 権限データ）ドメインモデル（E10 権限が中心、呼出しごとの3点の確認）を起点にしたとき、利用者・権限・プラグインの公開状態の保存先はどれにしますか？
選択肢 (提示順): a. D1 — SQL で一覧・検索し、付与・取消をトランザクションで守れる。そのかわり3点の確認が日次の読取り上限に数えられ、migration の管理が要る / b. KV — 読取りが速く migration が要らない。そのかわり取消の反映が遅れうる。一覧・検索に向かず、Better Auth と DB が2つになる / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

a. D1

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。保存先の比較では、a (D1) の不利な点に、3点の確認が呼出しごとに D1 の読み取りになり日次の上限 (500万行/日) に数えられることを書いた。利用者は a (D1) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-permission-store (無料枠の日次上限を確かめることを条件にした a) と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-ro-domain-model` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-store` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-db` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-bulk-failure` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-permission-store` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (macOS) (desktop-macos)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-rm-r5-permission-store`

**問**

（Round M R5 権限データ）ドメインモデル（E10 権限が中心、呼出しごとの3点の確認）を起点にしたとき、利用者・権限・プラグインの公開状態の保存先はどれにしますか？
選択肢 (提示順): a. D1 — SQL で一覧・検索し、付与・取消をトランザクションで守れる。そのかわり3点の確認が日次の読取り上限に数えられ、migration の管理が要る / b. KV — 読取りが速く migration が要らない。そのかわり取消の反映が遅れうる。一覧・検索に向かず、Better Auth と DB が2つになる / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

a. D1

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。保存先の比較では、a (D1) の不利な点に、3点の確認が呼出しごとに D1 の読み取りになり日次の上限 (500万行/日) に数えられることを書いた。利用者は a (D1) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-permission-store (無料枠の日次上限を確かめることを条件にした a) と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-ro-domain-model` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-store` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-db` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-bulk-failure` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-permission-store` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

## To-Be / Delta

> 本章の**規範**。上位概念 (要件定義書 U3 ゴール / U4 目標 / U9 具体的やりたいこと) を本章の serves_goals で絞り込んだ射影であり、設計知識 card (非規範の参考資料) とは役割が異なる。As-Is (現行実装の姿) は spec-state.json の管轄外のため本節では断定せず、到達点と、その到達を判定する観測点だけを規範として置く。

### 到達すべき状態 (To-Be)

- **G2**: MCP の経路は、権限を与えた人だけがログインして使え、権限を取り消すと次の呼び出しから使えない
- **G3**: プラグインと MCP を管理する UI/UX をデプロイし、そこで権限の付与と公開を運用できる
- **G1**: 同じ repo の各プラグインを、プラグインの経路（GitHub の marketplace から導入）と MCP の経路（Cloudflare にデプロイ）の 2 つで、Claude Code と Codex の両方から使える

### 受入条件 (Delta の判定点)

| 目標 | 到達点 | 達成の観測点 (measure) |
|---|---|---|
| O1 | MCP をデプロイ済みで導入できるプラグインを増やす (harness-creator から始める) | MCP をデプロイ済みで導入できるプラグイン数 / plugins/ 直下のプラグイン数 (観測時点 23) |
| O2 | 権限の無い人と、権限を取り消した人による MCP の利用を成功させない | 拒否テストで、権限の無い人と取り消した人の MCP の接続・呼び出しが成功した件数 (0 件であること) |
| O3 | 新しいプラグインを作ってから MCP が使えるまでの手作業を減らす | プラグイン作成から MCP 利用開始までの手作業の手順数 |
| O4 | 利用者の追加・削除、権限の付与・取消、プラグインの公開・非公開の6操作を、管理 UI だけで終えられるようにする | 管理 UI だけで終えられる操作の数 ÷ 6 |

### 本章がかなえる具体的やりたいこと (U9)

- **I1**: プラグイン単位で MCP を構築し、デプロイする (§1)
- **I2**: Cloudflare に接続してデプロイする (§2)
- **I3**: Codex と Claude Code の両方に対応させる (§3)
- **I5**: ディレクトリごとに MCP としてインストールできる形にする (§5)
- **I6**: 指定ユーザーだけがプラグインと MCP を使える・インストールできる仕組みにする (§5・§8)
- **I7**: MCP とプラグインを管理する UI/UX を構築してデプロイする (§7・§9)

### 本章に効く確定意思決定

- **dec-mcp-auth**: Cloudflare 上の MCP server へ、指定した利用者だけが接続できるようにする認証・認可の方式をどれにするか
  - 採択: workers-oauth-provider で Workers 上に OAuth 2.1 の認可サーバーを置き、許可リストを管理 UI と共有する (`opt-b`)
  - 目的適合: G2: 許可リストを自分のデータとして持つので、個人単位で許可と取消ができる。G3: 管理 UI と同じデータを見るので、UI の変更がそのまま反映される。G1: MCP 仕様の PRM・CIMD・audience 検証に沿って作れ、Claude Code と Codex の OAuth (CIMD / DCR) と合う。G4: Harness Creator の雛形に組み込みやすい
- **dec-plugin-distribution**: 権限を与えた人だけがプラグインをインストールできるようにする配布方式をどれにするか
  - 採択: GitHub の public repository (harness-dev) を marketplace にし、当面は誰でも取得・閲覧できる。利用は MCP の認可 (E6・E10・E8 の3点の確認) で止める (一時的な段階) (`opt-c`)
  - 目的適合: G2: 権限の無い人はプラグインを入れても、MCP の3点の確認で利用を拒否される。ただし「権限の与えられた人物だけインストールできる」(§8・O2) は当面満たさない。G3: 誰が使えるかの正本は E7・E10 の1か所だけで、GitHub 側に権限を持たない。Claude Code と Codex で同じ public repository を add できる
- **dec-worker-topology**: プラグインごとの MCP を Cloudflare Workers にどう配置するか
  - 採択: 1 つの Worker に全プラグインの MCP を載せ、path (/<plugin>/mcp) でプラグインごとに分ける (`opt-b`)
  - 目的適合: G1: プラグインごとに MCP の URL ができる。G4: Harness Creator はプラグインの登録を 1 つの Worker へ追加すればよい
- **dec-permission-store**: 利用者・権限・プラグインの公開状態を保存するデータストアをどれにするか
  - 採択: Cloudflare D1 (SQLite 系の DB) に保存する (`opt-a`)
  - 目的適合: G2: 利用者と権限を表で持ち、条件で絞り込める。G3: 管理 UI の一覧・検索・変更にそのまま使える。キットの better-auth-google-gate も D1 を前提にしている
- **dec-mcp-capabilities**: プラグインごとの remote MCP server が、Claude Code と Codex へどの MCP 機能 (tools / prompts / resources) の形で skill の内容を提供するか
  - 採択: opt-a の tools に加えて、MCP の prompts と resources も出す (`opt-b`)
  - 目的適合: G1: Claude Code では skill を `/servername:promptname (MCP)` や @ mention で直接呼べる。Codex の文書には prompts と resources の記載が無く、Codex では tools だけが使える前提になる。G4: prompts と resources の定義も skill ごとに生成する必要がある
- **dec-script-runtime**: プラグインの script (Python と JavaScript) を Cloudflare の Worker でどう動かすか
  - 採択: すべて TypeScript にそろえる: Python の script を書き換え、MCP 本体の Worker 1 つで JavaScript とともに動かす (`opt-b`)
  - 目的適合: G1: Worker 1 つで全 script を動かせる。G4: Harness Creator が Python の script から TypeScript 版も生成する仕組みが要り、量産の対象が増える

## 適用された設計知識

> 以下の deep knowledge card は設計判断を支援する**非規範の参考資料**であり、実装済み・検証済みの証拠ではない。カード内の `採否: applied` は設計採用を意味し、実装状態は意味しない。規範となる差分は本章の To-Be / Delta 節と参照先仕様で管理する。

### 本章での適用

主たる qa_ref は全6セルとも qa-rm-r5-permission-store (D1 を正本にする。Round M でドメインモデルを起点に問い直した回答。前の回答 qa-r5-permission-store は補足の根拠に残す)。DDD と Cloud Architecture Patterns の原則を、この章では次のとおり採否した。
- Aggregate を採る: 権限 (E10、利用者×プラグイン) を整合性の単位にする。一括操作は qa-rf-bulk-failure の「全部戻す」により、1つの単位として成否をそろえる。D1 の batch() は1つの transaction として実行され、どれかの文が失敗すると全体が戻る (出典: cloudflare-d1)。一括操作はこれで実現する。
- Domain Event を採る: 監査ログ (E12) は、過去の事実の記録として残す。管理者は管理 UI から行を消せる (qa-rl-threat-audit-log-delete)。行の内容を書き換える操作は設けない。event 駆動の連携は採らない。単一 Worker・単一 D1 の構成で、event を購読する側が無いため。
- Bounded Context の分割は採らない: 管理者1人・利用者11〜50人 (qa-rb-user-count) の規模では、文脈を分ける利益より境界を保つ費用のほうが大きい。Better Auth の表 (E1〜E5) は generic subdomain として library に任せ、列を手で変えない。
- 原子性の境界を宣言する: 利用できるかどうかの判定の正本は D1 の3点 (E6 の status、E10 の有効な権限、E8 の公開) とする。KV の OAuth grant (E14) は、接続できることだけを表す。MCP の呼び出しごとに、3点の確認と監査を D1 への往復1回で行う (qa-rp-performance)。守る不変条件は4つ。往復は1回、判定と監査が別々に失われない、文が失敗したら拒否に倒す (fail closed)、呼び出しの中で書く行は2行以下。実装の例は1つの SQL 文で、INSERT INTO audit_log … SELECT … の中で、3点を JOIN した EXISTS を CASE で許可か拒否に変えて書き、RETURNING で結果を受け取る。D1 で RETURNING を使えるかは実装の試験で確かめ、使えなければ同じ batch の中で INSERT の後に SELECT で結果を読む (どちらも往復は1回)。
- 索引: grants は (user_id, plugin_id) を主キー、users.email と plugins.slug を UNIQUE にする。audit_log は id を INTEGER PRIMARY KEY にし、索引は (user_id, id) の1つだけにする。D1 は索引のある列を書くと書込みの行数が1行増えるため (出典: cloudflare-d1)、日時の索引は作らない。日付と id の対応は、Cron が1日1行の目印の表に書く。
- 読み取りは primary だけ: 3点確認は primary を読み、結果をキャッシュしない。read replication (Sessions API) は使わない。取消を次の呼び出しから効かせる (qa-rf-revoke-timing a) ことを、速さより優先した。D1 は作るときに --location=apac を付けて、利用者に近い場所を希望する (希望であって保証ではない。出典: cloudflare-d1)。
- 速さの下限: 強い整合の store (D1 の primary) への往復1回は、この設計では消せない。cache・KV に置く取消の世代・read replica・Durable Object・応答の後に監査を書く方式 (waitUntil) は、どれもこの往復を消せないか、取消を次の呼び出しから効かせること (qa-rf-revoke-timing a) か全呼び出しの監査 (qa-ra-audit-scope c) を崩すので採らない。qa-ra-audit-scope c か qa-rf-revoke-timing a を変えるときだけ見直す。D1 は作った直後、データを入れる前に、日本から呼んだ Worker で往復の時間を測る (目安は30ms 程度。agent-inference)。
- 一括操作: 対象の id の配列を JSON にして1つの bound parameter で渡し、json_each で行に展開する (出典: cloudflare-d1)。件数が増えても文の数は変わらず、1回の batch に収まる (bound parameters 100 の上限に件数が左右されない)。ON CONFLICT で重複を吸収し、同じ一括操作を再送しても結果が変わらないようにする (冪等)。
- 制約を非機能要件として先に書く: MCP の全呼び出しを1行ずつ監査する (qa-ra-audit-scope c) ので、D1 への書込み量は呼び出し回数に比例する。監査の1行は、表の1行と索引の1行で書込み2行になる。90日を過ぎた行を消すときも、DELETE は書込みの行数に数える (出典: cloudflare-d1)。1呼び出しあたりの書込みは、監査の2行と、90日後にその行を消す2行で、定常では約4行になる。1日1万回の呼び出しで、書込みは無料枠 (10万行/日) の約4割、90日分の保存量は約225MB (Free の database あたりの上限 500MB の4割台) になる。呼び出しが1日約2万2千回を超えると保存量が、約2万5千回を超えると書込みが、無料枠に届く (見積りは agent-inference で、1行の大きさは実装で測る)。読み取りは1呼び出しあたり3〜5行ほどで、無料枠 (500万行/日) より十分小さい。索引の無い監査ログの走査や COUNT(*) は読み取りの枠を一度に使うので、管理 UI では行わない。日次上限に達した日は拒否される (qa-rj-offline-policy a)。
- 使用量の集計 (usage_daily を唯一の集計表にする): Cron が1日1回、前日の分を1行書く。呼び出し数と拒否の数は、目印の表 (day_marks) で前日の id の範囲を求めて監査ログから数える。D1 の読み取りの行数は、呼び出し数 × 5 (1呼び出しあたり3〜5行の上限側) で見積もる。KV の書込みは、token の交換と client の登録 (/register) の回数 (どちらも監査の行に、event の種別で区別して残す) から見積もる (更新1回で2回、新しい認可1回で3回、client の登録1回で1回。npm の package の実装で確かめた)。D1 の書込みの行数は、監査の行数 × 2 と、消した行数から見積もる。D1 の大きさは、クエリの結果の meta (size_after) から取る (実装で確かめる)。どれかが無料枠の7割を超えたら、管理 UI に警告を出す。前もって気付けるのは、日ごとに積み上がる保存量だけである。書込み・読み取り・KV の書込みの日次上限は、その日のうちに届くと翌日の usage_daily で初めて分かる。その日の拒否は、T8 の受け入れた残る危険とする。管理 UI はこの表だけを読み、監査ログ全体を数えない。正確な値が要るときは、Cloudflare の GraphQL Analytics を使う形に見直す。
- 監査の保持 90 日: D1 の日次の上限が戻る 00:00 UTC (09:00 JST) の直後に、1日1回の Cron が最初に動く。目印を書き、境目の id を求め、id の小さい順に1,000行ずつ消す文をくり返す。1回で消しきれなかった残りの件数は usage_daily に書く。
- KV に取消の印や失効の世代を持たせる案は採らない: 監査の INSERT のために D1 への往復は残るので、速くならない (上の速さの下限の項)。補足として、KV は書いた内容が他の場所に届くまで遅れうるので、取消を次の呼び出しから効かせること (G2) も危うくなる (遅れの長さ、例えば60秒ほどという値は agent-inference で、出典は未確認)。
- 質疑ごとの原則採否のうち、qa-rm-r5-permission-store と qa-r5-permission-store に残る「batch と transaction のどちらで実現するかは未確認」「index の設計を後続で決める」は、回答した時点の記録である。この章の上の項目 (batch() は1つの transaction・索引の確定・不変条件4つを守る往復1回 (1文か、同じ batch の中の INSERT と SELECT)) で決着した。
- trade-off: Time Travel (7日) で戻すと、監査ログも同じ database にあるため一緒に巻き戻る (qa-rj-backup a、qa-rg-audit-db a)。監査ログを別の database に分ける案は採らなかった。監査の1行に残るのは認可の結果 (許可か拒否か) で、tool の実行が途中で失敗したことは Workers Logs で追う。
- desktop-* の3セル: MCP の経路の権限と監査ログは D1 だけに置き、手元には持たない。プラグインの経路は D1 を使わない。
- 再評価の条件: usage_daily で書込み量が無料枠の7割を超えたとき (T8)、利用者が50人を超えたとき、primary の場所が利用者から遠いと実測で分かったとき、または qa-ra-audit-scope c か qa-rf-revoke-timing a を変えるとき (速さの下限の項を見直す)。

- (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない) / 記録時刻: 2026-11-25T14:52:24Z)

### Domain-Driven Design — deep knowledge card

- 出典カード: `ref-system-design-knowledge/references/ddd.md`

#### 目的

businessの重要なruleと用語をmodel/code/会話で一致させ、複雑性を適切な境界へ閉じ込め、継続的な学習をsoftwareへ反映する。

#### 解決する問題

- 仕様語、画面語、DB列、code名がずれ、変更時に意味を再解釈する。
- 異なる業務文脈の同名概念を一modelへ押し込み、巨大で矛盾したmodelになる。
- invariantとtransaction ownerが不明で、どこからでもdataを変更できる。
- legacy codeのtechnical構造がbusiness capabilityを隠し、改善順を決められない。

#### 適用条件

- rule、例外、用語、状態遷移が多く、domain expertとの継続的なmodel学習が価値を持つ。
- team/部門ごとに言葉やownershipが異なり、integrationで翻訳が必要。
- core domainの差別化がsystemの本質的目的に直結する。

#### 非適用条件

- 単純CRUD、汎用supporting機能、既製serviceで十分なgeneric subdomain。
- domain expertへアクセスできず、用語とruleを検証するfeedback loopを作れない段階。
- bounded contextをservice数へ機械変換する目的。monolith内moduleでも境界は成立する。

#### トレードオフ・失敗モード

- workshop、model、mapping、専門語彙の維持に継続的な時間が必要。
- aggregateを大きくしすぎてlock/latencyを増やす、細かくしすぎてinvariantをeventual consistencyへ漏らす。
- 「Repository/Entity」等のpattern名だけ採用したanemic modelになり、business ruleがserviceへ散る。
- bounded contextを組織図やDB tableから決め、実際の言語・capability境界を検証しない。
- eventを事実でなくcommandとして命名し、ordering/idempotency/failure recoveryを設計しない。

#### goalへの寄与

- U1-U9の語彙をmodelへ接続し、goalがどのcontext/capability/invariantで実現されるかを示す。
- core domainへ設計投資を集中し、generic領域は無料/低コストserviceや標準実装も比較対象にできる。
- refactoringは一括rewriteでなく、重要なbusiness rule周辺からstrangler/bubble context等で境界を育てる。

---

### Cloud Architecture Patterns — deep knowledge card

- 出典カード: `ref-system-design-knowledge/references/cloud-architecture-patterns.md`

#### 目的

マネージドなクラウド基盤 (オブジェクトストレージ・リレーショナル/KV ストア・エッジ実行環境・キュー) を組み合わせるとき、データの配置・整合性の境界・劣化の順序を、後から検証できる根拠とともに決める。

#### 解決する問題

- 大容量バイナリを DB 行へ格納し、本文を必要としない一覧クエリまで巨大な行の読み出しに巻き込む。
- 複数のマネージドサービスに跨る書込みを、暗黙に原子的だと仮定して整合性の破れを設計外に置く。
- 障害時に何を先に諦めるかが未定義で、劣化の仕方が実行環境や実装者ごとにばらつく。
- 署名や認可を通さない公開 URL でバイナリを配信し、識別子の漏洩がそのまま内容の漏洩になる。
- サービス固有の制約 (実行時間・ペイロード上限・同時実行) を非機能要件として書き出さず、規模が伸びた時点で設計をやり直す。

#### 適用条件

- マネージドな複数サービス (ストレージ・DB・実行環境) を組み合わせ、単一トランザクションで閉じない書込みがある。
- 利用者が生成するバイナリ (画像・添付) を保存し、その一覧や検索を別途提供する。
- 実行環境に明示的な資源上限があり、超過が機能の失敗として現れる。

#### 非適用条件

- 単一ノード・単一 DB で完結し、外部ストレージを持たない構成に、跨る書込みの補償設計を先行導入しない。
- バイナリが小さく件数も限られる場合 (例: 数 KB のアイコン数十件) に、参照の間接化による往復増を払わない。
- 基盤が既に保証している性質 (オブジェクトストレージ側の耐久性・多重化) を、自前の複製で二重化しない。

#### トレードオフ・失敗モード

- バイナリを外へ出すと、DB とストレージが別系になり原子性が失われる。書込み順序の固定と孤児回収を設計に含めないと、参照切れが蓄積する。
- 冪等キーを導入すると、鍵の生存期間と保管場所という新しい状態が増える。期限設計を怠ると、正当な再投稿まで重複として捨てる。
- 認可を通す配信は CDN キャッシュを効きにくくする。閲覧者数が大きい経路にそのまま適用すると費用と遅延が悪化する。
- 制約を非機能要件に書いても、実測せずに数値を置くと「守っているつもり」の仕様になる。上限付近の実測を伴わない宣言は根拠にならない。
- 劣化順序を決めても、超過時の記録を残さないと、仕様どおり劣化したのか単に壊れたのかを事後に区別できない。

#### goalへの寄与

- データ配置の判断を、製品名ではなく「何が原子的か・何が検索対象か」という検証可能な性質へ還元でき、後から根拠を追える。
- 一覧の読み出し費用を保存量から独立させ、利用が伸びても管理画面の応答が劣化しない構造を先に確保する。
- 壊れる向きを事前に選ぶことで、障害時の復旧手順が「どちらが正か」を都度判断しない決定的な手順になる。

---

### 確定判断ごとの原則採否

- 確定内容 `qa-rm-r5-permission-store` (対応セル: web, mobile, tablet, desktop-windows, desktop-linux, desktop-macos)
  - 確定要件: 「a. D1」 (正本: 本章「確定内容 (質疑録)」の `qa-rm-r5-permission-store`)
  - 設計解釈の記録経路: `dialogue`
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md#中核概念`): Aggregate: 権限 (E10、利用者×プラグイン) を整合性の単位にし、付与と取消を1つの単位で成否をそろえる
    - 採否: `applied`
    - 章固有の根拠: ドメインモデル (qa-rg2-domain-model) で集約の中心を E10 に置いた。付与・取消と、失敗したら全部戻す一括操作 (qa-rf-bulk-failure a) を1つの単位で成否をそろえるには、表と制約で関係を表せる保存先が要る。D1 なら E7・E10 の一覧と検索、E12 の90日での削除を SQL で書け、Better Auth の E1〜E5 と同じ DB で E6 と結べる。b (KV) は key-value なので、この単位の一覧・検索・期間での削除を自前で組むことになり、Better Auth を置けないため DB が2つになる。
    - トレードオフ:
      - D1 で一括操作の原子性を batch と transaction のどちらで実現するかは、取得した出典では未確認
      - D1 の migration を管理する手間が要る
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`): Least privilege / deny by default: 呼出しごとの3点の確認の正本を、強い整合の D1 に置く
    - 採否: `applied`
    - 章固有の根拠: MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かを D1 で確かめ、どれかが欠ければ拒否する。取消を次の呼出しから反映する (qa-rf-revoke-timing a) には、取消がすぐに読める正本が要る。b (KV) は結果整合なので、取消が反映されるまでの間に許可が残りうる。
    - トレードオフ:
      - 呼出しのたびに D1 を読むので、読み取りの回数も呼出しの回数に比例する
      - OAuth grant は KV (E14) に別に残る。2か所が食い違ったときは拒否に倒す
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念`): 制約を非機能要件として先に書く: 日次上限に効くのは、3点の確認の読み取りと監査ログの書込みだと明記する
    - 採否: `applied`
    - 章固有の根拠: 3点の確認は、呼出しごとの D1 の読み取りとして日次の上限 (500万行/日) に数えられる。MCP の全呼出しを1行ずつ監査する (qa-ra-audit-scope c) ので、書込みも呼出しの回数に比例する。前の回答 qa-r5-permission-store で利用者が確かめた「使うほど上限に近づくのか」への答えは、「3点の確認の読み取りと監査ログの書込みの分だけ近づく」になる。日次上限に達した日は拒否する (qa-rj-offline-policy a)。
    - トレードオフ:
      - 呼出しが増えると、D1 の日次上限に近づく。達した日は、その日のうちは使えない
      - 読み取りの行数はクエリが走査した行数で数えるので、index の設計を後続で決める必要がある
- 資するゴール: G2, G3, G1

## 最新ドキュメント出典

| 対象 | バージョン | 公式発行元 | 出典URL | 取得 | 最新確認 |
|---|---|---|---|---|---|
| cloudflare-d1 | 2026-11-20 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/d1/platform/limits/ | 2026-11-24T13:07:17Z | 2026-11-25T13:42:12Z |
| cloudflare-kv | 2026-10-30 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/kv/platform/limits/ | 2026-11-24T13:07:41Z | 2026-11-24T13:07:41Z |
| cloudflare-r2 | 2026-10-30 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/r2/pricing/ | 2026-11-24T22:08:08Z | 2026-11-24T22:08:08Z |
