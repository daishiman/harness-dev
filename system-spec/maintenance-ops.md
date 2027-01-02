---
status: confirmed
category: maintenance-ops
aggregate: 確定
spec_cells: [maintenance-ops.web, maintenance-ops.mobile, maintenance-ops.tablet, maintenance-ops.desktop-windows, maintenance-ops.desktop-linux, maintenance-ops.desktop-macos]
serves_goals: [G2, G3, G4, G1]
---

# 保守運用管理 (maintenance-ops)

- カテゴリ集約状態: **確定**
- 章確定マーカー: `status: confirmed`

## カテゴリ別収集状態

| プラットフォーム | 状態 | 根拠 |
|---|---|---|
| Web (web) | 確定 | 確定質疑: qa-rc-ops-detection。裏付け質疑 (`qa_refs`): `qa-rg-audit-retention`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rk-admin-recovery`, `qa-rj-publish-action`, `qa-rc2-deploy-pipeline`, `qa-rc3-python-retirement`, `qa-rc3-conversion-verification`, `qa-ri-python-ts`, `qa-premise-free-tier`, `qa-rh-platform-mapping`, `qa-rb-admin-ui-devices`, `qa-rn-channel-separation`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G2, G3, G4 |
| モバイル (mobile) | 確定 | 確定質疑: qa-rc-ops-detection。裏付け質疑 (`qa_refs`): `qa-rg-audit-retention`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rk-admin-recovery`, `qa-rj-publish-action`, `qa-rc2-deploy-pipeline`, `qa-rc3-python-retirement`, `qa-rc3-conversion-verification`, `qa-ri-python-ts`, `qa-premise-free-tier`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-rn-channel-separation`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3, G4 |
| タブレット (tablet) | 確定 | 確定質疑: qa-rc-ops-detection。裏付け質疑 (`qa_refs`): `qa-rg-audit-retention`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rk-admin-recovery`, `qa-rj-publish-action`, `qa-rc2-deploy-pipeline`, `qa-rc3-python-retirement`, `qa-rc3-conversion-verification`, `qa-ri-python-ts`, `qa-premise-free-tier`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-rn-channel-separation`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3, G4 |
| デスクトップ (Windows) (desktop-windows) | 確定 | 確定質疑: qa-rc-ops-detection。裏付け質疑 (`qa_refs`): `qa-rg-audit-retention`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rk-admin-recovery`, `qa-rj-publish-action`, `qa-rc2-deploy-pipeline`, `qa-rc3-python-retirement`, `qa-rc3-conversion-verification`, `qa-ri-python-ts`, `qa-premise-free-tier`, `qa-rc3-local-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rn-channel-separation`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G4 |
| デスクトップ (Linux) (desktop-linux) | 確定 | 確定質疑: qa-rc-ops-detection。裏付け質疑 (`qa_refs`): `qa-rg-audit-retention`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rk-admin-recovery`, `qa-rj-publish-action`, `qa-rc2-deploy-pipeline`, `qa-rc3-python-retirement`, `qa-rc3-conversion-verification`, `qa-ri-python-ts`, `qa-premise-free-tier`, `qa-rc3-local-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rn-channel-separation`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G4 |
| デスクトップ (macOS) (desktop-macos) | 確定 | 確定質疑: qa-rc-ops-detection。裏付け質疑 (`qa_refs`): `qa-rg-audit-retention`, `qa-rf-restore-window`, `qa-rj-backup`, `qa-rk-admin-recovery`, `qa-rj-publish-action`, `qa-rc2-deploy-pipeline`, `qa-rc3-python-retirement`, `qa-rc3-conversion-verification`, `qa-ri-python-ts`, `qa-premise-free-tier`, `qa-rc3-local-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rn-channel-separation`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G4 |

## 上流指針 (doctrine anchors)

> 本章の設計判断が従う上流の正本 (1 concern 1 authority)。具体技術ではなく上流工程を導く規範であり、下位の技術選定は本節と矛盾してはならない。正本: `ref-system-design-knowledge/references/doctrine-anchor-registry.json`

| 設計 concern | 上流の正本 (authority) | 導く範囲 | 出典 | 最終確認 | 本章の確定セルへの反映 |
|---|---|---|---|---|---|
| operations | Google SRE | 運用手順・障害対応・トイル削減・ポストモーテムの上流指針 | https://sre.google/workbook/ | 2026-07-12 | 障害対応の入口として、気付く手段を3つ (Workers Logs のダッシュボード・自動通知・管理 UI の usage_daily) 置いた。usage_daily は前日の呼び出し数・D1 の書込み・KV の書込みの見積りを1行にまとめ、無料枠の7割で警告する。tool の実行の失敗と、回数の制限で止めた呼び出しは Workers Logs で見る。復旧の手順は2つ。Time Travel による D1 の復元と、管理者が入れなくなったときの D1 の直接修正 (コマンドは未確認)。ポストモーテムの様式は、単独運用のため定めていない (SRE の指針に従っていない点として残す)。監査ログの90日での削除は 00:00 UTC の直後の Cron に任せ、手作業のトイルにしない。1呼び出しあたりの往復の予算は試験で数え、超えたら失敗にする。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |

## 確定内容 (質疑録)

> 本章の各確定セルが何を根拠に確定したかの実体。`qa_ref` が主たる接地根拠、`qa_refs` がそれを支える裏付け質疑であり、いずれも qa_log (spec-state.json) の逐語である。ここに現れない主張は本章の確定内容ではない。

### Web (web)

- 資するゴール: G2, G3, G4

#### 主たる接地根拠: `qa-rc-ops-detection`

**問**

（Round C 気付く手段）上限到達や障害に気付く手段として、どれを用意しますか？（複数選択できます）
選択肢 (提示順): a) ダッシュボードを見る — 必要なときに Workers Logs を見る。Free は保持 3 日・200,000 件/日。見に行かないと気付けない / b) 失敗を自動で通知 — Workers Issues の automation で webhook や chat へ送る。open beta で beta 中は無料、beta 後の料金は記載なし / c) 管理 UI に表示 — D1 の監査ログから呼び出し数と失敗を集計して見せる。集計の実装が要り D1 の書込枠を使う / d) 保留 — 今は決めない / 自由記述 (Other)

**答**

a) ダッシュボードを見る, b) 失敗を自動で通知, c) 管理 UI に表示

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。複数選択の問。各手段の Free の上限 (Workers Logs 200,000 件/日・保持 3 日、Workers Issues は open beta で beta 中は無料) を出典に基づいて示した。 / 回答時刻: 2026-11-24T14:26:00Z)

#### 裏付け質疑: `qa-rg-audit-retention`

**問**

（Round G 監査の保持）（Round G 監査の保持）D1 に残す監査ログを、何日残しますか？（古い行は Cron Trigger で毎日消します。全呼出しを D1 に置く場合と重要操作だけの場合とで、容量が変わります）
選択肢 (提示順): a) 30日 — 容量が最も小さくて済む。そのかわり、1か月より前の操作はさかのぼれない / b) 90日 — 3か月ほど前までさかのぼれる。そのかわり、全呼出しを D1 に置く案では約270MBになる（推定） / c) 1年 — 1年前までさかのぼれる。そのかわり、全呼出しを D1 に置く案では約1.1GBになり、1 DB あたり500MBの上限を超える（推定） / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

b) 90日

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。security-posture / ops-runbook の論点のうち、D1 に残す監査ログの保持期間を決める問。問の前に、G1 の答えごとの容量の見積り (G1=a で 30 日 約 90MB・90 日 約 270MB・1 年 約 1.1GB、重要操作だけなら 約 2MB・5MB・22MB、1 行 約 300 バイトの仮定で推定と明記) と、D1 Free は 1 DB あたり 500MB (出典: cloudflare-d1 limits)、古い行は Cron Trigger で毎日消し Free の Cron Trigger は 5 個まで (出典: cloudflare-workers-limits)、キットの『期限切れデータの削除方針を持つ』を書いた。AI の推奨 (参考: b、推定に基づくと明記) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は b (90 日) を選んだ。G1=a と合わせると推定 約 270MB で、1 DB 500MB の範囲に収まる見込み (推定)。 / 回答時刻: 2026-11-24T22:55:03Z)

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

#### 裏付け質疑: `qa-rk-admin-recovery`

**問**

（Round K 管理者の復旧）K2: 管理者（依頼者1人）が認証アプリか Google アカウントを失い、管理 UI に入れなくなったときの復旧をどうしますか？
選択肢 (提示順): a) 2つの手段 — 認証アプリを失ったら TOTP の backup code、Google アカウントを失ったら Cloudflare 側から D1 を直す。利点: どちらの失い方からも戻れる / 不利: backup code の保管が要り、D1 を直す具体的なコマンドは未確認 / b) D1 を直すだけ — backup code は発行しない。利点: backup code の保管と漏えいを心配しなくて済む / 不利: 認証アプリを失うたびに D1 を直接操作する / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

b) D1 を直すだけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で K1〜K4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (K1: キット better-auth-google-gate は Workspace 限定でない要件では『許可主体とリスクを具体化してから`hd`を外す一点だけを確認する』と定める / K3: Better Auth の 2FA は social ログインに既定で効かず hook の実装が要る: better-auth、grant は既定で code の交換から 30 日で切れる: workers-oauth-provider / K4: Free の static assets は 20,000 ファイル・1 ファイル 25 MiB: cloudflare-workers-limits) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。ops-runbook / auth-model の論点のうち、Round G の qa-rg-admin (a: 管理者は依頼者 1 人だけ) の不利な点として残した『依頼者が認証アプリか Google アカウントを失うと管理 UI から誰も操作できなくなる』の復旧を決める問。2 案の比較表を示した: a) 認証アプリを失ったときは TOTP の backup code (Better Auth の 2FA の回復用の機能、出典: better-auth) を使い、Google アカウントを失ったときは Cloudflare のアカウント側から D1 の管理者の行を直す (利点: 2 つの失い方のどちらからも戻れる / 不利: backup code を安全に保管する必要があり、D1 を直接直す具体的なコマンドは取得した出典に無く未確認)、b) Cloudflare のアカウント側から D1 を直す手順だけにし backup code は発行しない (利点: backup code の保管と漏えいを心配しなくて済む / 不利: 認証アプリを失うたびに D1 を直接操作する必要がある)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は b (D1 を直すだけ) を選んだ (AI の推奨とは異なる選択)。backup code は発行しない。管理者が入れなくなったときは、Cloudflare のアカウント側から D1 の管理者の行 (TOTP の登録を含む) を直す手順を ops-runbook に置く。その具体的なコマンドは後続で公式文書を取得して確かめる (現時点は未確認)。 / 回答時刻: 2026-11-25T00:09:30Z)

#### 裏付け質疑: `qa-rj-publish-action`

**問**

（Round J 公開の操作）J1: 管理 UI の「公開」の操作は、何をするものにしますか？（archive の作成は、main への push で動く GitHub Actions が行うことに決まっています）
選択肢 (提示順): a) 状態の切替だけ — 利点: Worker に GitHub の token を持たせず、操作はすぐ反映される / 不利: 新しい版を出すには repo への push が要る / b) Actions を起動 — 利点: 管理 UI だけで版の作成から公開まで済む / 不利: Worker に GitHub の token を置き脅威 T4 の対象が増える、起動の API と権限の範囲は未確認、完了待ちの表示が要る / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

a) 状態の切替だけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で J1〜J4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (J2: Codex の MCP の文書に記載されている機能は tools だけで prompts・resources の記載は無い: codex-mcp / J3: Time Travel の復元は database をその場で上書きし、監査ログも同じ database にあるので一緒に巻き戻る: cloudflare-d1 / J4: D1 は日次上限に達するとその日はクエリできない: cloudflare-d1) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。ops-runbook / security-posture の論点のうち、管理 UI の『公開』(E8 の公開状態) の操作が何をするかを決める問。archive の作成は main への push で動く GitHub Actions が行うこと (qa-rc2-deploy-pipeline) を前提にした。2 案の比較表を示した: a) 管理 UI では公開状態を切り替えるだけにし、archive の build と upload は push を契機に GitHub Actions が行う (利点: Worker に GitHub の token を持たせずに済み、管理 UI の操作は D1 の 1 行を変えるだけですぐ反映される / 不利: 新しい版を出すには repo への push が要り、管理 UI だけでは版を作れない)、b) 管理 UI の『公開』ボタンで GitHub Actions の workflow を起動し、build と upload が終わってから公開状態を切り替える (利点: 管理 UI だけで版の作成から公開までを済ませられ、U1 の『作成と公開を一続きに』に近い / 不利: workflow を起動する GitHub の token を Worker の secret に置き脅威 T4 の対象が増える、起動の API と token の権限の範囲は取得済みの出典で未確認、完了を待つ間の状態を管理 UI に出す処理が要る)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (状態の切替だけ) を選んだ (AI の推奨と同じ選択)。管理 UI の公開操作は D1 上の公開状態の切替に限り、Worker は GitHub の token を持たない。版の作成は qa-rc2-deploy-pipeline の GitHub Actions のまま変えない。 / 回答時刻: 2026-11-24T23:59:57Z)

#### 裏付け質疑: `qa-rc2-deploy-pipeline`

**問**

（Round C2 デプロイ方式）Cloudflare へのデプロイを何で実行しますか？
選択肢 (提示順): a) GitHub Actions — push を契機に Actions から wrangler でデプロイ。public なら標準 runner は無料。Cloudflare の API token を GitHub の Secret に置く必要がある / b) Workers Builds — Cloudflare が repo を取り込んでビルド・デプロイする。Free で月3,000分。Cloudflare に GitHub への接続を許可する必要がある / c) 手元から wrangler — 手元の PC から wrangler deploy を実行する。費用なし・設定が少ない。自動化されず、手元の環境に依存する / d) 保留 — 今は決めず、後で決める / 自由記述 (Other)

**答**

a) GitHub Actions

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順 (a/b/c) に並べ、最後に保留 (d) を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。この問には AI の推奨を示していない。Round C の問 デプロイ で利用者から確認の質問 (逐語は qa-rc2-repo-visibility の注記と同じ) があり、public の標準 runner は無料・larger runner は public でも課金・private は月 $12 相当の枠・Workers Builds は Free で月 3,000 分であることを出典に基づいて示した上で聞き直した。 / 回答時刻: 2026-11-24T14:40:39Z)

#### 裏付け質疑: `qa-rc3-python-retirement`

**問**

（Round C3 Python版）Python の script 555本を TypeScript へ変換した後、元の Python 版をどう扱いますか？
選択肢 (提示順): a) 移行中だけ残す — パリティ試験の基準として残し、全件の一致を確かめたら削除する。利点：振る舞いを比べる基準がある。二重保守は期間限定。不利な点：移行が終わるまでは2つを保つ / b) 変換と同時に削除 — TS 版ができたら、その場で Python 版を消す。利点：二重保守がまったく無い。不利な点：パリティ試験の基準が無くなり、振る舞いの違いを比べにくい / c) 残し続ける — Python 版も TS 版も保ち続ける。利点：python3 の環境でも動く。不利な点：2言語の二重保守が続き、内容がずれうる / d) 保留 — 今は決めず、後で改めて決める / 自由記述 (Other)

**答**

a) 移行中だけ残す

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順 (複数選択の問は層の順) に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。qa-rc2-script-language で TypeScript にそろえると決まったことを受け、dec-script-runtime の opt-b の不利な点 (Python 版と TypeScript 版の二重保守) の扱いを決める問。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T14:52:21Z)

#### 裏付け質疑: `qa-rc3-conversion-verification`

**問**

（Round C3 抜け漏れ確認）Python 555本と自作 JS 58本を TypeScript へ変換するとき、抜け漏れの確認にどの層を使いますか？（複数選べます）
選択肢 (提示順): 全数の機械照合 — ①対応表：全 script の一覧（path・sha256）と TS 版を1対1で照合し、対応の無い script が残れば CI を失敗させる。②CLI 照合：argparse の引数と TS の CLI 定義を突き合わせる。利点：安く全数を確かめられる。不利な点：振る舞いの違いは拾えない / パリティ試験 — 同じ入力で Python 版と TS 版を動かし、出力・書いたファイル・exit code を比べる。利点：振る舞いの違いを拾える。不利な点：代表的な入力しか試せず、入力を用意する手間がかかる / 既存テストの移植 — tests/ の試験を TS 側へ移す。利点：今ある保証を引き継げる。不利な点：既存テストが無い script は守られない / 保留 — 今は決めず、後で改めて決める / 自由記述 (Other)

**答**

全数の機械照合, パリティ試験, 既存テストの移植

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順 (複数選択の問は層の順) に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。qa-rc2-script-language の回答にあった確認の要望 (逐語:「プラグインでこの555本を全部PythonからTypeScriptに変換する場合、結構抜け漏れがないかっていうところだけ確認が必要になります。」) を受けた複数選択の問。問の前に 4 層 (①対応表・②CLI の照合・③パリティ試験・④既存テストの移植) の確かめる内容・拾える漏れ・確かめる範囲を表で示した。選択肢では ①と② を『全数の機械照合』として 1 つにまとめた。AI の推奨 (参考: 全層) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は保留以外の 3 つをすべて選んだ。 / 回答時刻: 2026-11-24T14:52:21Z)

#### 裏付け質疑: `qa-ri-python-ts`

**問**

（Round I Pythonの扱い）I3: 手元で Python も使う場合、これまで決めた『script を TypeScript に統一する』との関係をどうしますか？
選択肢 (提示順): a) TS統一を維持 — Python は TS への移行が終わるまでだけ導入し、移行済みの script から外す。利点: 既存の決定のままで最後は Node だけ / 不利: 移行中は Node と Python の両方を導入・試験し、パリティ試験を続ける / b) Python も正式に残す — TS へ書き換えるのは Worker で動かす分だけ。利点: 手元の script を書き換えずに済む / 不利: TS 統一の決定と C4 を問い直し、2 言語をずっと保守し、新規プラグインの言語規則が要る / 保留 — 今は決めず、後の Round で扱う / 自由記述 (Other)

**答**

a) TS統一を維持

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で I1〜I4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (claude.ai とモバイルアプリの custom connector は Anthropic のクラウドから接続し server は公開インターネットから届く必要がある: claude-custom-connectors / Codex のスマホは macOS か Windows の host を遠隔操作し MCP と shell は host の設定と環境を使う: codex-mcp の remote-connections) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。api-contract / ops-runbook の論点のうち、Round H の H3 で利用者が求めた『Node と Python の導入』と、既存の dec-script-runtime (opt-b: TypeScript に統一)・qa-rc3-python-retirement (a: Python 版は移行中だけ残す)・制約 C4 の関係を決める問。2 案の比較表を示した: a) TS への統一を維持し、Python は移行が終わるまでの間だけ導入の対象にして移行済みの script から外していく (利点: これまでの決定をそのまま使え、最後は導入と試験を Node だけで済ませられる / 不利: 移行が終わるまでは Node と Python の両方を導入して試験し、両方の版の結果が一致するかをパリティ試験で確かめ続ける)、b) Python も正式な実行環境として残し、TS へ書き換えるのは Worker で動かす分だけにする (利点: 手元で動く script を書き換えずに済み書換えの量が減る / 不利: dec-script-runtime・scope の『TS へ書き換える』・C4 を R4-reopen で問い直す必要があり、Node と Python の両方をずっと保守し、新しいプラグインの言語の規則がまた要る)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (TS 統一を維持) を選んだ (AI の推奨と同じ選択)。dec-script-runtime・qa-rc3-python-retirement・C4 は変更しない。Python の導入は移行期間に限る。 / 回答時刻: 2026-11-24T23:49:17Z)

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

#### 裏付け質疑: `qa-rn-channel-separation`

**問**

（Round N 経路の切り離し）Round N の問「手元の範囲」(qa-rn-local-scope) の回答で利用者が問い返した「認識の齟齬ってないですか？」について、AI が解釈を返す前に利用者が送った補足。論点: プラグインの経路と MCP の経路の関係 (それぞれ誰が使えるか・仕組みを切り離すか・repo を分けるか)
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

MCPは、このMCPにログインしている方だけが使えるという認識でOKです。同じような仕組みをプラグインの方で、プラグインをインストールしている方が使えるという形で、もうシステム自体は別に切り離すという認識でOKです。

ただし、リポジトリの方には、同じリポジトリでして、同じプラグインを使いたいからですという認識でOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。AI が qa-rn-local-scope の回答への解釈を返す前 (同じ turn で記録の形を確かめている間) に、利用者が自発的に送った補足である。AI は選択肢も推奨も示していない。利用者は、MCP はログインした人だけが使う、プラグインはインストールした人が使う、2つの仕組みは切り離す、ただし同じプラグインを使いたいので repo は同じにする、と確かめた。AI はこれを qa-rn-local-scope の問い返しへの利用者自身の答えと解釈し、認識の齟齬は無いと利用者へ返した。 / 回答時刻: 2026-11-25T12:18:50Z)

#### 裏付け質疑: `qa-rn3-build-target-choice`

**問**

（Round N3 作る経路の選択）Round N3 の承認 (qa-rn3-foundation-revision) を AI が記録している間に、利用者が自発的に送った補足。論点: Harness Creator でプラグインを作るときに、プラグインの経路と MCP の経路のどちらを構築するか (既定と、作る人への確認)
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

あとはこれを毎回プラグインを構築した時に自動でMCPも構築できるような、そういう仕組みにしておきたいので、ハーネスクリエイターをそのように改善改良する必要があります。自動でプラグインとこのMCPを自動で生成するというところが重要になります。ただし、ユーザーによってはMCPを構築しないとか、プラグインを構築しないとかっていう形で想定されるかもしれないです。この辺はユーザーにヒアリングするようにしてください。

ただし、デフォルトではMCPとプラグイン両方をデフォルトで構築するという形でOKです。ヒアリングでこの辺、ユーザーには確認するようにしておいてください。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。Round N3 で G4 「プラグインを作ると、同じ中身から MCP の経路も自動で構築される」を含む改訂が承認された直後、AI がその記録を進めている間に、利用者が自発的に送った補足である。AI は選択肢も推奨も示していない。利用者は、プラグインを作るたびにプラグインと MCP を自動で生成する仕組みにすること、作る人によっては MCP かプラグインの片方を作らない場合があるので Harness Creator がヒアリングで確かめること、既定は両方を作ることを述べた。AI はこれを G4 の補足と解釈し、承認済みの G4 の文面には含まれていないため、改訂案として利用者へ示して承認を得る。 / 回答時刻: 2026-11-25T12:29:45Z)

#### 裏付け質疑: `qa-rp-performance`

**問**

（Round P 速度）Round O の回答の記録を終えた後に、利用者が自発的に送った依頼。論点: タスクの実行 (MCP の呼び出し)・バックエンド (Worker)・データベース (D1) の速度を上げる方法が仕様に入っているか、無ければ整え直すこと
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

これ、タスクの実行とかその辺のバックエンド、データベースとか、この速度を速くする方法を反映させておいてほしいです。今のままだと速度、結構時間かかりそうな印象ですが、速度を最適化するための方法を整え直しているかってところを確認してください。それ以外の内容で問題がなければ、issueに上げずに全ての内容を実行していきたいなというふうに思っています。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。Round O の4問の記録の後に、利用者が自発的に送った依頼である。AI は選択肢も推奨も示していない。利用者は、速度を上げる方法を仕様に反映すること、いまの仕様では時間がかかりそうという印象を確かめること、それ以外に問題が無ければ issue に上げずに全てを実行することを述べた。AI はこれを、速度の設計の中身を AI に任せる指示と解釈した。AI が調べたところ、いまの仕様には速度の目標・計測・配置・索引・往復の回数の設計が無かった。そこで公式の資料 (cloudflare-d1・cloudflare-workers-limits・cloudflare-workers-placement・workers-oauth-provider。2026-11-25 取得) を根拠に、上限 (守る制約)・構造の予算 (試験の合否条件)・観測する指標 (規範ではない) の3層で設計し、関係する7章の適用記述を書き直した。設計の中身は agent-inference で、章の適用記述の basis に agent-inference と記す。利用者の決定は「速度の設計を仕様に入れること」と「問題が無ければ問わずに進めること」までで、個々の数値 (access token 12時間など) を利用者が選んだわけではない。 / 回答時刻: 2026-11-25T13:18:46Z)

### モバイル (mobile)

- 資するゴール: G1, G2, G3, G4

#### 主たる接地根拠: `qa-rc-ops-detection`

**問**

（Round C 気付く手段）上限到達や障害に気付く手段として、どれを用意しますか？（複数選択できます）
選択肢 (提示順): a) ダッシュボードを見る — 必要なときに Workers Logs を見る。Free は保持 3 日・200,000 件/日。見に行かないと気付けない / b) 失敗を自動で通知 — Workers Issues の automation で webhook や chat へ送る。open beta で beta 中は無料、beta 後の料金は記載なし / c) 管理 UI に表示 — D1 の監査ログから呼び出し数と失敗を集計して見せる。集計の実装が要り D1 の書込枠を使う / d) 保留 — 今は決めない / 自由記述 (Other)

**答**

a) ダッシュボードを見る, b) 失敗を自動で通知, c) 管理 UI に表示

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。複数選択の問。各手段の Free の上限 (Workers Logs 200,000 件/日・保持 3 日、Workers Issues は open beta で beta 中は無料) を出典に基づいて示した。 / 回答時刻: 2026-11-24T14:26:00Z)

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-admin-recovery` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-publish-action` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-python-retirement` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-conversion-verification` — 本章の上掲に既出

- 裏付け質疑 `qa-ri-python-ts` — 本章の上掲に既出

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

#### 裏付け質疑: `qa-ro-mobile-tools`

**問**

（Round O スマホ）O4: Claude のモバイルアプリと claude.ai で、MCP の tool も使えるようにしますか？
選択肢 (提示順): a) tool も使えるようにする — 利点: スマホでも同じ機能を使え、接続元ごとに tool を分けずに済む。不利: claude.ai 経由の接続試験が要り、Free プランは custom connector が 1 つまで / b) 今のまま — 読む内容と管理 UI だけ。利点: 試験の範囲が今のまま。不利: claude.ai から接続すると tool も見えるため、OAuth client を見分けて隠す仕組みが要る / 保留 — いまは決めず、あとで決める。モバイルで使える範囲は Round I の回答のまま、前提が崩れた状態で残る / 自由記述 (Other)

**答**

a) tool も使えるようにする

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。target-platforms / context-of-use / infra-topology の論点のうち、Claude のモバイルアプリと claude.ai で何を使えるようにするかを決め直す問。本文で、前の回答 (qa-ri-mobile-claude、Round I『読む内容と管理 UI』) は『手元の処理はスマホから呼べない』ことを前提にしており、いまの構成では MCP の tool がすべて Worker で動くので、その前提が無くなったことを示した。2 案の比較: a) tool も使えるようにする (利点: 外部の利用者がスマホでも同じ機能を使え、Worker は接続元ごとに tool を分けずに済む / 不利: claude.ai の custom connector 経由の接続試験 (Anthropic のクラウドからの到達、callback) が要る。claude.ai の Free プランでは custom connector が 1 つまでなので、複数のプラグインを使うには有料プランか 1 つにまとめる構成が要る)、b) 今のまま (読む内容と管理 UI だけ) (利点: 試験の範囲が今のまま / 不利: 同じ MCP に claude.ai から接続すると tool も見えるため、OAuth client を見分けて tool を隠す仕組みが要る)。AI の推奨 (参考: a、信頼度 中。前提が無くなったので、接続元ごとに隠す仕組みを作るより単純) を示した。利用者は a (tool も使えるようにする) を選んだ (AI の推奨と同じ選択)。qa-ri-mobile-claude を置き換える。 / 回答時刻: 2026-11-25T13:00:50Z)

#### 裏付け質疑: `qa-premise-paid-clients`

**問**

（問なし・利用者の自発的な補足）無料枠の前提 (qa-premise-free-tier) を当てはめる範囲について、利用者が自分から送った補足

**答**

CodexとかClaude Codeに関しては、有料プランに含まれているので、無料枠で進めるようにってところから除外してもらったらOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問いに対する回答ではなく、利用者が作業中に自発的に送ったメッセージを逐語で記録した。これにより無料枠の前提は Cloudflare 側にだけ当てはめ、Codex と Claude Code (claude.ai を含む) は有料プランの範囲として扱う。 / 回答時刻: 2026-11-24T13:40:22Z)

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### タブレット (tablet)

- 資するゴール: G1, G2, G3, G4

#### 主たる接地根拠: `qa-rc-ops-detection`

**問**

（Round C 気付く手段）上限到達や障害に気付く手段として、どれを用意しますか？（複数選択できます）
選択肢 (提示順): a) ダッシュボードを見る — 必要なときに Workers Logs を見る。Free は保持 3 日・200,000 件/日。見に行かないと気付けない / b) 失敗を自動で通知 — Workers Issues の automation で webhook や chat へ送る。open beta で beta 中は無料、beta 後の料金は記載なし / c) 管理 UI に表示 — D1 の監査ログから呼び出し数と失敗を集計して見せる。集計の実装が要り D1 の書込枠を使う / d) 保留 — 今は決めない / 自由記述 (Other)

**答**

a) ダッシュボードを見る, b) 失敗を自動で通知, c) 管理 UI に表示

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。複数選択の問。各手段の Free の上限 (Workers Logs 200,000 件/日・保持 3 日、Workers Issues は open beta で beta 中は無料) を出典に基づいて示した。 / 回答時刻: 2026-11-24T14:26:00Z)

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-admin-recovery` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-publish-action` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-python-retirement` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-conversion-verification` — 本章の上掲に既出

- 裏付け質疑 `qa-ri-python-ts` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-admin-ui-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-mobile-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-mobile-tools` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Windows) (desktop-windows)

- 資するゴール: G1, G2, G4

#### 主たる接地根拠: `qa-rc-ops-detection`

**問**

（Round C 気付く手段）上限到達や障害に気付く手段として、どれを用意しますか？（複数選択できます）
選択肢 (提示順): a) ダッシュボードを見る — 必要なときに Workers Logs を見る。Free は保持 3 日・200,000 件/日。見に行かないと気付けない / b) 失敗を自動で通知 — Workers Issues の automation で webhook や chat へ送る。open beta で beta 中は無料、beta 後の料金は記載なし / c) 管理 UI に表示 — D1 の監査ログから呼び出し数と失敗を集計して見せる。集計の実装が要り D1 の書込枠を使う / d) 保留 — 今は決めない / 自由記述 (Other)

**答**

a) ダッシュボードを見る, b) 失敗を自動で通知, c) 管理 UI に表示

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。複数選択の問。各手段の Free の上限 (Workers Logs 200,000 件/日・保持 3 日、Workers Issues は open beta で beta 中は無料) を出典に基づいて示した。 / 回答時刻: 2026-11-24T14:26:00Z)

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-admin-recovery` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-publish-action` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-python-retirement` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-conversion-verification` — 本章の上掲に既出

- 裏付け質疑 `qa-ri-python-ts` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

#### 裏付け質疑: `qa-rc3-local-runtime`

**問**

（Round C3 手元の実行）script を TypeScript にそろえた後、利用者が手元でプラグインの script を動かす方法をどれにしますか？（Worker 側は wrangler がまとめてデプロイするので、どれでも同じ .ts を使えます）
選択肢 (提示順): a) .ts を直接実行 — Node 22.18 以上で .ts をそのまま実行する（type stripping）。利点：ビルドが要らず、正本は .ts 1つ。不利な点：Node 22.18 以上が必須。enum や decorators などは使えない。型検査は CI で別に回す / b) ビルドした JS を同梱 — CI で .ts を JS にまとめ、プラグインに入れる。利点：構文の制限が無く、手元の Node の版を問いにくい。不利な点：元の .ts と生成した JS の2つを持つことになり、ずれていないかを CI で確かめる必要がある / c) tsx などのツールで実行 — Node の公式文書が全構文向けに案内する第三者製ツールで実行する。利点：全構文と tsconfig を使える。不利な点：依存が1つ増え、そのツールの更新にも追従する必要がある / d) 保留 — 今は決めず、後で改めて決める / 自由記述 (Other)

**答**

a) .ts を直接実行

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順 (複数選択の問は層の順) に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。qa-rc2-script-language の回答にあった確認の質問 (逐語:「プラグインを実行するっていう形であれば、それって使えるんですかね。この辺、整えてほしいです。」) を受けた問。問の前に、Node.js の type stripping (v22.18.0 / v23.6.0 から既定で有効、Stable、消去できない構文は使えず型検査もしない)・Claude Code 本体は Node を要しないこと・3 案の利点と不利な点を対称に書いた比較表を示した。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T14:52:21Z)

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Linux) (desktop-linux)

- 資するゴール: G1, G2, G4

#### 主たる接地根拠: `qa-rc-ops-detection`

**問**

（Round C 気付く手段）上限到達や障害に気付く手段として、どれを用意しますか？（複数選択できます）
選択肢 (提示順): a) ダッシュボードを見る — 必要なときに Workers Logs を見る。Free は保持 3 日・200,000 件/日。見に行かないと気付けない / b) 失敗を自動で通知 — Workers Issues の automation で webhook や chat へ送る。open beta で beta 中は無料、beta 後の料金は記載なし / c) 管理 UI に表示 — D1 の監査ログから呼び出し数と失敗を集計して見せる。集計の実装が要り D1 の書込枠を使う / d) 保留 — 今は決めない / 自由記述 (Other)

**答**

a) ダッシュボードを見る, b) 失敗を自動で通知, c) 管理 UI に表示

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。複数選択の問。各手段の Free の上限 (Workers Logs 200,000 件/日・保持 3 日、Workers Issues は open beta で beta 中は無料) を出典に基づいて示した。 / 回答時刻: 2026-11-24T14:26:00Z)

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-admin-recovery` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-publish-action` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-python-retirement` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-conversion-verification` — 本章の上掲に既出

- 裏付け質疑 `qa-ri-python-ts` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-local-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (macOS) (desktop-macos)

- 資するゴール: G1, G2, G4

#### 主たる接地根拠: `qa-rc-ops-detection`

**問**

（Round C 気付く手段）上限到達や障害に気付く手段として、どれを用意しますか？（複数選択できます）
選択肢 (提示順): a) ダッシュボードを見る — 必要なときに Workers Logs を見る。Free は保持 3 日・200,000 件/日。見に行かないと気付けない / b) 失敗を自動で通知 — Workers Issues の automation で webhook や chat へ送る。open beta で beta 中は無料、beta 後の料金は記載なし / c) 管理 UI に表示 — D1 の監査ログから呼び出し数と失敗を集計して見せる。集計の実装が要り D1 の書込枠を使う / d) 保留 — 今は決めない / 自由記述 (Other)

**答**

a) ダッシュボードを見る, b) 失敗を自動で通知, c) 管理 UI に表示

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。複数選択の問。各手段の Free の上限 (Workers Logs 200,000 件/日・保持 3 日、Workers Issues は open beta で beta 中は無料) を出典に基づいて示した。 / 回答時刻: 2026-11-24T14:26:00Z)

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-restore-window` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-backup` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-admin-recovery` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-publish-action` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-python-retirement` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-conversion-verification` — 本章の上掲に既出

- 裏付け質疑 `qa-ri-python-ts` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-local-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

## To-Be / Delta

> 本章の**規範**。上位概念 (要件定義書 U3 ゴール / U4 目標 / U9 具体的やりたいこと) を本章の serves_goals で絞り込んだ射影であり、設計知識 card (非規範の参考資料) とは役割が異なる。As-Is (現行実装の姿) は spec-state.json の管轄外のため本節では断定せず、到達点と、その到達を判定する観測点だけを規範として置く。

### 到達すべき状態 (To-Be)

- **G2**: MCP の経路は、権限を与えた人だけがログインして使え、権限を取り消すと次の呼び出しから使えない
- **G3**: プラグインと MCP を管理する UI/UX をデプロイし、そこで権限の付与と公開を運用できる
- **G4**: Harness Creator を改善し、プラグインを作ると、同じ中身からプラグインの経路と MCP の経路を自動で構築する (量産できる)。既定は両方で、片方だけにするかは作る人にヒアリングで確かめる。MCP の経路で動かないもの（hook・手元のファイルや git を扱う script）は自動で外し、一覧にする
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
- **I4**: まず Harness Creator を改善し、それを元に他のプラグインへ展開する (§4)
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

主たる qa_ref は全6セルとも qa-rc-ops-detection (上限到達や障害に気付く手段は a・b・c の3つ)。Clean Code と運用の原則を、この章では次のとおり採否した。
- Explicit effects and errors を運用に写す: 上限到達や障害に気付く手段を3つ持つ。a は Workers Logs のダッシュボード (Free は保持3日・1日200,000件)。b は Workers Issues の automation による自動通知で、open beta の間は無料だが、beta 後の料金は記載が無い。そのため無料枠の前提 (qa-premise-free-tier) と衝突しうる。c は、Cron が1日1回まとめる usage_daily の表 (前日の呼び出し数と拒否の数・D1 の書込みの行数と大きさ・KV の書込みの見積り。数え方は database 章) を管理 UI に出すもので、無料枠の7割を超えたら警告する (qa-rp-performance)。管理 UI は監査ログ全体を数えないので、表示のたびに D1 の読み取りが増えない。tool の実行の失敗と、回数の制限で止めた呼び出しは監査ログに無いので、a の Workers Logs で見る。
- Executable examples を採る: TypeScript への変換の抜け漏れは、全数の機械照合・パリティ試験・既存テストの移植の3層で確かめる (qa-rc3-conversion-verification)。パリティ試験では、1呼び出しの固定費と script ごとの CPU 時間も workerd で測り、1呼び出し全体で 8ms を超えるものを分ける対象の一覧に載せる (3回以下に分けても予算に収まらないもの、副作用があって予算を超えるもの、continuation token が512文字に収まらないものは G4 の一覧へ。条件は backend 章の3つ)。超えるものが無ければ、分ける仕組みは作らない。
- 速度の試験 (qa-rp-performance): 1呼び出しあたりの KV の読み取り・D1 への往復・直列の待ち・書込みの行数を試験で数え、予算を超えたら失敗にする。代表的なタスクで tool を呼ぶ往復の回数と、1タスクあたりの入力 tokens も trace で数える。分けた処理では、1ステップあたりの出力 tokens と、署名の検証に失敗した率も数える。取消の直後の呼び出しが拒否されることを、速度の工夫を全部入れた状態で確かめる。1つのプラグインの権限だけを取り消した人の token の更新が拒否されることと、同じクライアントで2つのプラグインを認可しても、両方の grant が残ることも確かめる。
- Continuous refactoring: Python の script は移行中だけ残す (qa-rc3-python-retirement a)。
- 復旧の手順: バックアップは D1 の Time Travel (7日) だけ (qa-rj-backup a)。復元すると監査ログも巻き戻ることを、手順書の注意点に置く。管理者が入れなくなったときは、Cloudflare のアカウント側から D1 を直す (具体的なコマンドは未確認)。
- 監査ログは90日で、00:00 UTC の直後に動く Cron が消す。消しきれなかった残りは usage_daily に出す。消す処理も D1 の書込みに数えるので、usage_daily の書込み量に含めて見る。版の戻しは、repo の revert と push で行う。
- ポストモーテムの様式は決めていない (単独運用のため)。
- desktop-* の3セル: プラグインの経路では、利用者が自分で入れた Node 22.18 以上で .ts を直接実行する (qa-rc3-local-runtime a)。その PC 上の障害は運用の監視の外にある。MCP の経路は手元で何も実行しない。
- 再評価の条件: b の beta が終わって料金が示されたとき、または usage_daily で無料枠の7割を超えたとき。

- (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない) / 記録時刻: 2026-11-25T14:52:24Z)

### Clean Code — deep knowledge card

- 出典カード: `ref-system-design-knowledge/references/clean-code.md`

#### 目的

codeを、次の変更者が意図・制約・failureを短時間で理解し、安全に変更・検証できる作業媒体にする。

#### 解決する問題

- 名前と抽象度が意図を表さず、readerが実装詳細からbusiness ruleを逆算する。
- 一つの変更理由が複数moduleへ散り、副作用とerror pathを予測できない。
- 重複したruleが別々に更新され、仕様のSSOTが崩れる。
- testがimplementation detailへ結合し、refactoringを妨げる。

#### 適用条件

- 複数人・長期保守・高変更頻度・重要ruleがあり、理解と変更の費用が支配的。
- test/lint/review/observabilityで改善効果をfeedbackできる。
- domain languageとcoding conventionをteamで合意・更新できる。

#### 非適用条件

- throwaway explorationでは全規則を先行適用せず、学習後に残すcodeだけを整理する。
- generated/vendor codeへ手動styleを強制しない。generation inputとboundaryを管理する。
- 短い関数、class化、DRY等を絶対値として扱い、局所的な明瞭さを悪化させる場合は適用しない。

#### トレードオフ・失敗モード

- naming/refactoring/testへ時間を使うため、寿命とriskが低いcodeでは投資超過になり得る。
- micro-function化でcontrol flowが多数fileへ散り、かえって読みにくくなる。
- DRYを急ぎ、異なるdomain conceptを一つの抽象へ結合して変更を難しくする。
- commentを全否定して、理由、trade-off、外部制約、security decisionまで消す。
- coverageやlint scoreを目的化し、重要behaviorの未検証を隠す。

#### goalへの寄与

- goalに関わるbusiness ruleを名前とtestで明示し、仕様→code→evidenceのtraceを短くする。
- maintenance objectiveには変更lead time、review指摘、escaped defect、rollback率などのoutcomeを使う。
- 無料toolの導入自体を成功とせず、teamが継続運用でき、重要riskを減らすかで判断する。

---

### 確定判断ごとの原則採否

- 確定内容 `qa-rc-ops-detection` (対応セル: web, mobile, tablet, desktop-windows, desktop-linux, desktop-macos)
  - 確定要件: 「a) ダッシュボードを見る, b) 失敗を自動で通知, c) 管理 UI に表示」 (正本: 本章「確定内容 (質疑録)」の `qa-rc-ops-detection`)
  - 設計解釈の記録経路: `legacy_backfill` (`set-qa-design-applications`)
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/clean-code.md#中核概念`): Explicit effects and errors: 上限到達や障害を、運用の3つの経路で表に出す
    - 採否: `applied`
    - 章固有の根拠: 見に行く (a: Workers Logs のダッシュボード)、届く (b: Workers Issues の自動通知)、管理 UI で毎回目に入る (c: 監査ログの集計) の3経路を持つ。見に行かないと気付けない a だけでは、単独で運用する管理者が見落とす。
    - トレードオフ:
      - b の Workers Issues は open beta の間は無料だが、beta 後の料金は記載が無く、無料枠の前提と衝突しうる
      - a の Workers Logs は、Free では保持3日・1日200,000件まで。それを過ぎた記録は見られない
      - c の集計は実装が要り、D1 の書込枠を使う
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/site-reliability-engineering.md#中核概念`): 観測可能性: 既にある監査ログから稼働状況を導く
    - 採否: `applied`
    - 章固有の根拠: c は、D1 の監査ログから呼出し数と失敗を集計する。監査ログは全呼出しを記録している (qa-ra-audit-scope c) ので、収集の仕組みを新しく足さずに稼働状況を出せる。
    - トレードオフ:
      - 監査ログは90日で消す (qa-rg-audit-retention b) ので、それより前の傾向は見られない
      - Time Travel で戻すと、集計の元になる監査ログも巻き戻る
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/site-reliability-engineering.md#非適用条件`): SLI / SLO / エラーバジェット: 通知の閾値を SLO として数値で確定すること
    - 採否: `not_applicable`
    - 章固有の根拠: 気付く手段は3つ決めたが、何件の失敗で通知するかを SLO として数値で確定しない。カードの非適用条件「実測データが無い段階で SLO を数値確定しない」に当たる。
    - トレードオフ:
      - 閾値は運用しながら決めるので、初めのうちは通知が多すぎるか少なすぎるおそれがある
- 資するゴール: G2, G3, G4, G1

## 最新ドキュメント出典

| 対象 | バージョン | 公式発行元 | 出典URL | 取得 | 最新確認 |
|---|---|---|---|---|---|
| github-actions-billing | 2026-10-28 | GitHub (docs.github.com) | https://docs.github.com/en/billing/concepts/product-billing/github-actions | 2026-11-25T07:43:15Z | 2026-11-25T07:43:17Z |
| cloudflare-workers-builds | 2026-10-28 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/ci-cd/builds/ | 2026-11-24T14:19:36Z | 2026-11-24T14:19:36Z |
| cloudflare-workers-observability | 2026-11-18 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/observability/logs/workers-logs/ | 2026-11-24T14:19:28Z | 2026-11-24T14:19:50Z |
| wrangler | 4.168.0 | Cloudflare (github.com) | https://github.com/cloudflare/workers-sdk/releases/tag/wrangler%404.168.0 | 2026-11-25T03:31:59Z | 2026-11-25T03:31:59Z |
| claude-code-plugin-marketplaces | 2.1.332 | Anthropic (code.claude.com) | https://code.claude.com/docs/en/plugin-marketplaces | 2026-11-25T07:40:37Z | 2026-11-25T07:40:51Z |
| codex-plugins | 0.172.0 | OpenAI (learn.chatgpt.com) | https://learn.chatgpt.com/docs/enterprise/plugin-management | 2026-11-24T13:14:07Z | 2026-11-24T13:36:18Z |
| cloudflare-r2 | 2026-10-30 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/r2/pricing/ | 2026-11-24T22:08:08Z | 2026-11-24T22:08:08Z |
| cloudflare-analytics-engine | 2026-04-23 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/analytics/analytics-engine/pricing/ | 2026-11-24T22:24:05Z | 2026-11-24T22:24:19Z |
| python-release-verify | 3.15.2 | Python Software Foundation (python.org) | https://www.python.org/downloads/ | 2026-11-24T23:51:45Z | 2026-11-24T23:51:46Z |
