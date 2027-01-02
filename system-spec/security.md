---
status: confirmed
category: security
aggregate: 確定
spec_cells: [security.web, security.mobile, security.tablet, security.desktop-windows, security.desktop-linux, security.desktop-macos]
serves_goals: [G2, G3, G1]
---

# セキュリティ (security)

- カテゴリ集約状態: **確定**
- 章確定マーカー: `status: confirmed`

## カテゴリ別収集状態

| プラットフォーム | 状態 | 根拠 |
|---|---|---|
| Web (web) | 確定 | 確定質疑: qa-ro-threat-list。裏付け質疑 (`qa_refs`): `qa-ra-audit-scope`, `qa-rg-audit-retention`, `qa-rf-revoke-timing`, `qa-rf-admin-mfa`, `qa-rk-hd-removal`, `qa-rk-authorize-totp`, `qa-rc2-repo-visibility`, `qa-rj-publish-action`, `qa-rh-platform-mapping`, `qa-rb-admin-ui-devices`, `qa-rl-threat-log-identifier`, `qa-rl-threat-rate-limit`, `qa-rl-threat-audit-log-delete`, `qa-rl-threat-app-encryption`, `qa-rl-threat-initial-admin`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-body-location`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G2, G3 |
| モバイル (mobile) | 確定 | 確定質疑: qa-ro-threat-list。裏付け質疑 (`qa_refs`): `qa-ra-audit-scope`, `qa-rg-audit-retention`, `qa-rf-revoke-timing`, `qa-rf-admin-mfa`, `qa-rk-hd-removal`, `qa-rk-authorize-totp`, `qa-rc2-repo-visibility`, `qa-rj-publish-action`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-rl-threat-log-identifier`, `qa-rl-threat-rate-limit`, `qa-rl-threat-audit-log-delete`, `qa-rl-threat-app-encryption`, `qa-rl-threat-initial-admin`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-body-location`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| タブレット (tablet) | 確定 | 確定質疑: qa-ro-threat-list。裏付け質疑 (`qa_refs`): `qa-ra-audit-scope`, `qa-rg-audit-retention`, `qa-rf-revoke-timing`, `qa-rf-admin-mfa`, `qa-rk-hd-removal`, `qa-rk-authorize-totp`, `qa-rc2-repo-visibility`, `qa-rj-publish-action`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-rl-threat-log-identifier`, `qa-rl-threat-rate-limit`, `qa-rl-threat-audit-log-delete`, `qa-rl-threat-app-encryption`, `qa-rl-threat-initial-admin`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-body-location`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| デスクトップ (Windows) (desktop-windows) | 確定 | 確定質疑: qa-ro-threat-list。裏付け質疑 (`qa_refs`): `qa-ra-audit-scope`, `qa-rg-audit-retention`, `qa-rf-revoke-timing`, `qa-rf-admin-mfa`, `qa-rk-hd-removal`, `qa-rk-authorize-totp`, `qa-rc2-repo-visibility`, `qa-rb-hooks-checks`, `qa-rn-script-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rl-threat-log-identifier`, `qa-rl-threat-rate-limit`, `qa-rl-threat-audit-log-delete`, `qa-rl-threat-app-encryption`, `qa-rl-threat-initial-admin`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-body-location`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |
| デスクトップ (Linux) (desktop-linux) | 確定 | 確定質疑: qa-ro-threat-list。裏付け質疑 (`qa_refs`): `qa-ra-audit-scope`, `qa-rg-audit-retention`, `qa-rf-revoke-timing`, `qa-rf-admin-mfa`, `qa-rk-hd-removal`, `qa-rk-authorize-totp`, `qa-rc2-repo-visibility`, `qa-rb-hooks-checks`, `qa-rn-script-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rl-threat-log-identifier`, `qa-rl-threat-rate-limit`, `qa-rl-threat-audit-log-delete`, `qa-rl-threat-app-encryption`, `qa-rl-threat-initial-admin`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-body-location`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |
| デスクトップ (macOS) (desktop-macos) | 確定 | 確定質疑: qa-ro-threat-list。裏付け質疑 (`qa_refs`): `qa-ra-audit-scope`, `qa-rg-audit-retention`, `qa-rf-revoke-timing`, `qa-rf-admin-mfa`, `qa-rk-hd-removal`, `qa-rk-authorize-totp`, `qa-rc2-repo-visibility`, `qa-rb-hooks-checks`, `qa-rn-script-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rl-threat-log-identifier`, `qa-rl-threat-rate-limit`, `qa-rl-threat-audit-log-delete`, `qa-rl-threat-app-encryption`, `qa-rl-threat-initial-admin`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-body-location`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |

## 上流指針 (doctrine anchors)

> 本章の設計判断が従う上流の正本 (1 concern 1 authority)。具体技術ではなく上流工程を導く規範であり、下位の技術選定は本節と矛盾してはならない。正本: `ref-system-design-knowledge/references/doctrine-anchor-registry.json`

| 設計 concern | 上流の正本 (authority) | 導く範囲 | 出典 | 最終確認 | 本章の確定セルへの反映 |
|---|---|---|---|---|---|
| security | OWASP ASVS + Secrets Management Cheat Sheet | 脅威モデル・入力検証・暗号化・監査ログの上流指針 | https://owasp.org/www-project-application-security-verification-standard/ | 2026-07-12 | OWASP ASVS の security 指針を、11件の脅威モデル (qa-ro-threat-list。T1〜T4・T6〜T11・T13) として security 章の6セルに適用した。入力の検証は、型の検証と SQL の bind (T6)。CSRF と CORS は trustedOrigins (T7)。ログと通知には内部 ID だけを書く (T4)。呼び出しの回数は利用者 ID ごとに制限する (T8。Free で使えるかは未確認)。監査ログは90日の Cron で消し、管理者も管理 UI から消せる (T9)。記録の改ざんを防ぐ観点では弱い選択なので、消す権限を持つ入口を管理者1人と全員の TOTP で絞る。認可は OAuth と D1 の3点確認の2層で、tool の中の hooks 由来の確認は入力の検査として別に数える。分けた処理の continuation token は HMAC で署名し、毎回3点確認をやり直すので、token だけでは何も許可しない。暗号化は、D1 の既定 (AES-256 GCM、鍵は Cloudflare が管理) と、KV の token の hash と props の暗号化 (workers-oauth-provider) を使い、アプリ側では足さない。Time Travel で戻すと監査ログも戻るので、T9 に残る危険として扱う。プラグインの経路は public なので、契約が切れた人の利用を止められない (T13、受け入れたリスク)。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |

## 確定内容 (質疑録)

> 本章の各確定セルが何を根拠に確定したかの実体。`qa_ref` が主たる接地根拠、`qa_refs` がそれを支える裏付け質疑であり、いずれも qa_log (spec-state.json) の逐語である。ここに現れない主張は本章の確定内容ではない。

### Web (web)

- 資するゴール: G2, G3

#### 主たる接地根拠: `qa-ro-threat-list`

**問**

（Round O 脅威の一覧）O2: 脅威の一覧を、どちらにしますか？（T5 配布 token と T12 自動導入のすり替えは、どちらの案でも外します）
選択肢 (提示順): a) 10 件 — T5・T12 を外すだけ。利点: 対策のある脅威だけで、試験と 1 対 1。不利: 取消の限界が脅威の一覧に出ず、気付きにくい / b) T13 を足して 11 件 — T13「契約が切れた人が public な repo から入れて使い続ける」を受け入れたリスクとして足す。利点: 取消の限界を名指しできる。不利: 対策も試験も無い項目が混ざる / 保留 — いまは決めず、あとで決める。security 章は古い一覧（T1〜T12）のまま未確定として残る / 自由記述 (Other)

**答**

b) T13 を足して 11 件

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture の論点のうち、脅威モデルに載せる脅威の一覧を決める問。qa-rl-threat-list (Round L、T1〜T12) から、Round N〜N4 の決定で前提が無くなった T5 (配布 token の漏えい) と T12 (手元で自動で入れる Node・Python のすり替え) を外すことは両案に共通とし、ID は付け直さず欠番にする (過去の記録との対応を保つため) と本文で示した。2 案の比較: a) T5・T12 を外して 10 件 (利点: 対策のある脅威だけが並び試験の対象と 1 対 1 / 不利: 取消の限界が脅威の一覧に出ず、security 章を読む人が気付きにくい)、b) 外したうえで T13「契約が切れた人が、public な repo からプラグインを入れて使い続ける」を受け入れたリスクとして足して 11 件 (利点: 取消が効かない経路を脅威モデルの中で名指しでき、後で private へ移すかを決める材料になる / 不利: 対策を持たず試験もできない項目が混ざる)。AI の推奨 (参考: b、信頼度 中。最初に挙がった論点『取消の限界』を仕様の中で見える場所に置ける) を示した。利用者は b (T13 を足して 11 件) を選んだ (AI の推奨と同じ選択)。確定した一覧: T1 権限の無い MCP の利用 (OAuth 2.1 と呼び出しごとの D1 の確認) / T2 token の流用・audience の取り違え (audience の検証) / T3 アカウントの乗っ取り (Google と TOTP、session の取消、最初の管理者は wrangler で付ける、管理者は 1 人) / T4 secret の漏えい (wrangler secret、ログは内部 ID) / T5 欠番 (配布 token の漏えい。E11 が無くなるため廃止) / T6 入力の悪用 (型の検証、tool の中の権限確認、SQL の bind) / T7 CSRF・CORS (trustedOrigins) / T8 大量の呼び出しによる無料枠の枯渇 (利用者 ID ごとの ratelimits) / T9 監査ログの改ざん (Round L: 管理者が消せる、90 日の Cron、Time Travel) / T10 運用者の誤操作 (ゴミ箱、一括の変更は全部戻す、Time Travel 7 日) / T11 session の窃取 (Round K qa-rk-authorize-totp) / T12 欠番 (手元で自動で入れる Node・Python のすり替え。MCP の経路は手元で何も実行せず、プラグインの経路では Node を各自が入れるため廃止) / T13 契約が切れた人が、public な repo からプラグインを入れて使い続ける (対策を持たない受け入れたリスク。scope.out の『プラグインの経路の利用を止めること』に対応)。qa-rl-threat-list を置き換え、security 章の 6 セルの主たる根拠をこの qa にする。 / 回答時刻: 2026-11-25T13:00:50Z)

#### 裏付け質疑: `qa-ra-audit-scope`

**問**

（Round A 監査ログ）監査ログには、どこまでの操作を記録しますか？
選択肢 (提示順): a) 管理操作だけ — 権限の付与・取消や公開の変更。書込は最少だが、拒否された接続は追えない / b) a＋認可の成否 — ログインと認可の成功・失敗も記録。拒否を追えるが、ログイン回数だけ書込が増える / c) b＋MCP全呼び出し — 利用状況まで追える。呼び出しごとに1行書き、D1 Free の書込上限に近づきうる / 保留 — 今は決めず、後で決める / 自由記述 (Other)

**答**

c) b＋MCP全呼び出し

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。比較表には c の不利な点として D1 Free の書込上限 (10 万行/日) に近づきうることを示した。 / 回答時刻: 2026-11-24T14:05:19Z)

#### 裏付け質疑: `qa-rg-audit-retention`

**問**

（Round G 監査の保持）（Round G 監査の保持）D1 に残す監査ログを、何日残しますか？（古い行は Cron Trigger で毎日消します。全呼出しを D1 に置く場合と重要操作だけの場合とで、容量が変わります）
選択肢 (提示順): a) 30日 — 容量が最も小さくて済む。そのかわり、1か月より前の操作はさかのぼれない / b) 90日 — 3か月ほど前までさかのぼれる。そのかわり、全呼出しを D1 に置く案では約270MBになる（推定） / c) 1年 — 1年前までさかのぼれる。そのかわり、全呼出しを D1 に置く案では約1.1GBになり、1 DB あたり500MBの上限を超える（推定） / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

b) 90日

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。security-posture / ops-runbook の論点のうち、D1 に残す監査ログの保持期間を決める問。問の前に、G1 の答えごとの容量の見積り (G1=a で 30 日 約 90MB・90 日 約 270MB・1 年 約 1.1GB、重要操作だけなら 約 2MB・5MB・22MB、1 行 約 300 バイトの仮定で推定と明記) と、D1 Free は 1 DB あたり 500MB (出典: cloudflare-d1 limits)、古い行は Cron Trigger で毎日消し Free の Cron Trigger は 5 個まで (出典: cloudflare-workers-limits)、キットの『期限切れデータの削除方針を持つ』を書いた。AI の推奨 (参考: b、推定に基づくと明記) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は b (90 日) を選んだ。G1=a と合わせると推定 約 270MB で、1 DB 500MB の範囲に収まる見込み (推定)。 / 回答時刻: 2026-11-24T22:55:03Z)

#### 裏付け質疑: `qa-rf-revoke-timing`

**問**

（Round F 取消の反映）管理 UI で利用者のプラグイン権限を取り消したとき、その取消をいつ MCP の利用に反映しますか？
選択肢 (提示順): a) 次の呼出しから — MCP の各呼出しで D1 の許可を確かめる。取消はすぐに効き、プラグイン単位でも止められる。そのかわり、呼出しごとに D1 の読取りが増える（無料枠に収まる見込み） / b) token の期限切れで — 許可は token の発行時と更新時だけ確かめる。呼出しごとの読取りは無い。そのかわり、期限が切れるまでは使える。期限は設定で短くする必要があり、プラグイン単位では止められない / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) 次の呼出しから

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。auth-model / security-posture の論点のうち、管理 UI で権限を取り消したときに MCP の利用へいつ反映するかを決める問。問の前に、2 案の利点・不利な点を対称に書いた表を示した。表には、Workers Free 10 万リクエスト/日 × index 付きで数行の読取りなら D1 読取り枠 500 万行/日に収まる見込み (推定と明記)、workers-oauth-provider の文書に access token の既定の有効期間と取消後の失効時期の記載が無いこと、grant の取消が利用者×client 単位であることを書いた (出典: workers-oauth-provider README と docs/authorization-server.md、cloudflare-d1 pricing)。AI の推奨 (参考: a、キット better-auth-google-gate の『データアクセス直前で確かめる』に沿う) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T22:21:34Z)

#### 裏付け質疑: `qa-rf-admin-mfa`

**問**

（Round F 管理者確認）管理者が管理 UI にログインするとき、Google ログインに加えて認証アプリ（TOTP）での確認を入れますか？
選択肢 (提示順): a) 追加しない — Google ログインだけ。実装も運用も増えない。そのかわり、管理者の Google アカウントが乗っ取られると全権限を操作される / b) 管理者だけ TOTP — 影響の大きい操作を守れ、利用者側の負担は増えない。そのかわり、social ログインに 2FA を効かせる hook の実装が要り、表が1つ増える / c) 全員に TOTP — 全アカウントを同じ強さで守れる。そのかわり、全員に認証アプリが要り、MCP の接続の途中にも確認画面が要る / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

c) 全員に TOTP

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。auth-model / security-posture の論点のうち、ログイン時に Google ログインへ TOTP を加えるかを決める問。問の前に、3 案の利点・不利な点を対称に書いた表を示し、Better Auth の 2FA plugin は OAuth/social のログインに既定で効かず hook の実装が要ること、twoFactor 表が増えること、役割ごとに必須にする方法が文書に記載が無いこと (出典: better-auth plugins/2fa)、キットに MFA の記載が無いことを書いた。AI の推奨 (参考: b、推定に基づくと明記) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は c (全員に TOTP) を選んだ (AI の推奨とは異なる選択)。c の不利な点として示した『全員に認証アプリが要る』『MCP の接続 (OAuth 認可) の途中にも確認画面が要る』は、後続の設計で認可フローへの組込み方を決める。 / 回答時刻: 2026-11-24T22:21:34Z)

#### 裏付け質疑: `qa-rk-hd-removal`

**問**

（Round K hdの扱い）K1: Round A で「混在」（個人の Google と Workspace の両方）を選んでいます。キットの規則で確認が要る点として、Google の hd（組織）の制限を外しますか？
選択肢 (提示順): a) hd を外す — D1 に登録したメールアドレスの人だけを通す。利点: 個人の Google も Workspace も同じ仕組みで扱える / 不利: Google 側の組織による制限が効かず、許可リストの登録の誤りがそのまま入口になる / b) Workspace に絞る — hd を残す。利点: Google 側と D1 の両方で絞れる / 不利: 個人の Google の人を招けず、Round A の決定を reopen で変える / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

a) hd を外す

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で K1〜K4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (K1: キット better-auth-google-gate は Workspace 限定でない要件では『許可主体とリスクを具体化してから`hd`を外す一点だけを確認する』と定める / K3: Better Auth の 2FA は social ログインに既定で効かず hook の実装が要る: better-auth、grant は既定で code の交換から 30 日で切れる: workers-oauth-provider / K4: Free の static assets は 20,000 ファイル・1 ファイル 25 MiB: cloudflare-workers-limits) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。auth-model / security-posture の論点のうち、Round A の qa-ra-login-account (c: 個人の Google と Workspace の混在) を満たすために、キットが確認を求める『`hd` を外す一点』を決める問。2 案の比較表を示した: a) `hd` を外し、D1 に登録したメールアドレス (`email_verified` が真のもの) の人だけを通す (利点: Round A の混在のとおり個人の Google も Workspace も同じ仕組みで扱える / 不利: Google 側の組織による制限が効かず、許可リストの登録の誤りがそのまま入口になる)、b) Workspace の組織だけに絞る (`hd` を残す) (利点: Google 側と D1 の両方で絞れる / 不利: 個人の Google の人を招けず、Round A の決定を R4-reopen で変えることになる)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (hd を外す) を選んだ (AI の推奨と同じ選択)。Google provider に `hd` を設定せず、ログインの可否は `email_verified` と D1 の許可リスト (利用者×プラグイン、qa-ra-permission-unit) で判断する。a の不利な点 (許可リストの登録の誤りが入口になる) は、管理 UI の付与操作の確認と監査ログ (qa-ra-audit-scope) で扱う。 / 回答時刻: 2026-11-25T00:09:30Z)

#### 裏付け質疑: `qa-rk-authorize-totp`

**問**

（Round K 認可でのTOTP）K3: Claude Code・Codex が MCP に接続するとき（OAuth の認可の画面）、TOTP をどう求めますか？
選択肢 (提示順): a) 認可のたびに — 認可の画面を通るたびに TOTP を求める。利点: 接続のたびに本人を確かめられる / 不利: 初回の接続や再認可のたびに認証アプリの操作が要る / b) session で省く — TOTP を通った Better Auth の session（既定7日）があれば省く。利点: 手間が減る / 不利: session が盗まれると TOTP なしで接続できる / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

b) session で省く

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で K1〜K4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (K1: キット better-auth-google-gate は Workspace 限定でない要件では『許可主体とリスクを具体化してから`hd`を外す一点だけを確認する』と定める / K3: Better Auth の 2FA は social ログインに既定で効かず hook の実装が要る: better-auth、grant は既定で code の交換から 30 日で切れる: workers-oauth-provider / K4: Free の static assets は 20,000 ファイル・1 ファイル 25 MiB: cloudflare-workers-limits) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。auth-model / security-posture の論点のうち、Round F の qa-rf-admin-mfa (c: 全員に TOTP) の不利な点として残した『MCP の接続 (OAuth 認可) の途中にも確認画面が要る』の組込み方を決める問。前提として、Better Auth の 2FA は social ログインに既定で効かず hook の実装が要ること (出典: better-auth)、grant は既定で code の交換から 30 日で切れること (出典: workers-oauth-provider) を示した。2 案の比較表を示した: a) 認可の画面を通るたびに TOTP を求める (利点: 接続のたびに本人を確かめられる / 不利: 初回の接続や再認可のたびに認証アプリの操作が要る)、b) Better Auth の session (既定 7 日、出典: better-auth) が TOTP を通っていれば認可では TOTP を省く (利点: 管理 UI にログイン済みなら手間が減る / 不利: session が盗まれると TOTP なしで接続できてしまう)。AI の推奨 (参考: a、grant が 30 日続くので認可の画面を通る回数はもともと少ないという推定に基づく) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は b (session で省く) を選んだ (AI の推奨とは異なる選択)。認可の画面では、TOTP を通った Better Auth の session が有効な間は TOTP を求めない。session が無いか切れているときは、Google ログインと TOTP を通してから認可する。b の不利な点 (session が盗まれると TOTP なしで接続できる) は、脅威モデル (qa-rg2-threat-model) の session 窃取の項目として扱う。 / 回答時刻: 2026-11-25T00:09:30Z)

#### 裏付け質疑: `qa-rc2-repo-visibility`

**問**

（Round C2 repo公開）このリポジトリ（harness-dev）は public で、全プラグインを誰でも読めて導入できます。権限を与えた人だけが使える仕組み（G2）との関係をどうしますか？
選択肢 (提示順): a) public のまま — 制限は MCP の利用と Worker からの配布だけにかける。Actions の標準 runner は無料。リポジトリの中身は誰でも読め、直接導入もできる / b) repo を private に — 中身を非公開にする。Actions は月 $12 相当の枠の範囲か、Workers Builds で動かす。枠を超えると課金される / c) 配布分を別 private repo — このリポジトリは public のまま、配るプラグインの中身だけを別の private repo に分ける。repo が2つになり、同期の手間が増える / d) 保留 — 今は決めず、後で決める / 自由記述 (Other)

**答**

a) public のまま

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順 (a/b/c) に並べ、最後に保留 (d) を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。この問には AI の推奨を示していない。Round C の問 デプロイ への利用者の確認の質問 (逐語:「GitHub Actionsでfreeでいけば、プライベートではなくてパブリックであればお金がかからずにいけるのかなと思っているのですが、この認識合ってますか？」) から派生した論点。問の前に、harness-dev が public であること (gh api で確認) と、public のままでは全プラグインを誰でも読めて直接導入でき、確定済みの dec-plugin-distribution (Worker から token で配る) と G2 を迂回できることを示した。選んだ a の説明にも『リポジトリの中身は誰でも読め、直接導入もできる』と書いた。 / 回答時刻: 2026-11-24T14:40:39Z)

#### 裏付け質疑: `qa-rj-publish-action`

**問**

（Round J 公開の操作）J1: 管理 UI の「公開」の操作は、何をするものにしますか？（archive の作成は、main への push で動く GitHub Actions が行うことに決まっています）
選択肢 (提示順): a) 状態の切替だけ — 利点: Worker に GitHub の token を持たせず、操作はすぐ反映される / 不利: 新しい版を出すには repo への push が要る / b) Actions を起動 — 利点: 管理 UI だけで版の作成から公開まで済む / 不利: Worker に GitHub の token を置き脅威 T4 の対象が増える、起動の API と権限の範囲は未確認、完了待ちの表示が要る / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

a) 状態の切替だけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で J1〜J4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (J2: Codex の MCP の文書に記載されている機能は tools だけで prompts・resources の記載は無い: codex-mcp / J3: Time Travel の復元は database をその場で上書きし、監査ログも同じ database にあるので一緒に巻き戻る: cloudflare-d1 / J4: D1 は日次上限に達するとその日はクエリできない: cloudflare-d1) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。ops-runbook / security-posture の論点のうち、管理 UI の『公開』(E8 の公開状態) の操作が何をするかを決める問。archive の作成は main への push で動く GitHub Actions が行うこと (qa-rc2-deploy-pipeline) を前提にした。2 案の比較表を示した: a) 管理 UI では公開状態を切り替えるだけにし、archive の build と upload は push を契機に GitHub Actions が行う (利点: Worker に GitHub の token を持たせずに済み、管理 UI の操作は D1 の 1 行を変えるだけですぐ反映される / 不利: 新しい版を出すには repo への push が要り、管理 UI だけでは版を作れない)、b) 管理 UI の『公開』ボタンで GitHub Actions の workflow を起動し、build と upload が終わってから公開状態を切り替える (利点: 管理 UI だけで版の作成から公開までを済ませられ、U1 の『作成と公開を一続きに』に近い / 不利: workflow を起動する GitHub の token を Worker の secret に置き脅威 T4 の対象が増える、起動の API と token の権限の範囲は取得済みの出典で未確認、完了を待つ間の状態を管理 UI に出す処理が要る)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (状態の切替だけ) を選んだ (AI の推奨と同じ選択)。管理 UI の公開操作は D1 上の公開状態の切替に限り、Worker は GitHub の token を持たない。版の作成は qa-rc2-deploy-pipeline の GitHub Actions のまま変えない。 / 回答時刻: 2026-11-24T23:59:57Z)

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

#### 裏付け質疑: `qa-rl-threat-log-identifier`

**問**

（Round L ログの識別子）（Round L ログの識別子）Workers Logs と失敗の通知に、利用者をどの形で書きますか？
選択肢 (提示順): 内部 ID だけ — 利点：ログや通知が漏れても、その行だけでは誰か分からない。不利：誰の呼出しかを調べるとき、管理 UI で内部 ID からメールアドレスを引く手間がある / メールアドレスも書く — 利点：見ればすぐ誰か分かる。不利：個人情報が Workers Logs（Free では3日保持）と通知に残り、漏れたときの影響が大きい / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

内部 ID だけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round L の1回目/全2回)。旧い問 qa-rg2-threat-model が脅威 T1〜T10・各対策・暗号化を1問で確定させていた N4 (1問1論点) の違反を直すため、問の前に本文で、独立に決められる論点へ分けて聞き直すことを示した。本文には脅威 T1〜T11 と対策・根拠の表を示し、別の qa で決定済みの論点 (例: T1 の認可は R5、T3 は Round F・G・K) と仕様の MUST (T2 の audience の検証) は聞き直さず根拠として結ぶこと、2回目で聞く論点 (管理者の付け方・配布 token の保存形式・archive の照合・アプリ側の暗号化) を明示した。D1 の保存データの暗号化を新しく確かめた結果 (AES-256 GCM、鍵は Cloudflare が管理: cloudflare-d1 の data-security、取得 2026-11-25T03:38:33Z) も本文で示した。Q1〜Q4 の比較では各案の利点と不利な点を対称に書いた。出典の無い前提 (ratelimits binding を Free で使えるか) は本文と選択肢の説明の両方で未確認と書いた (cloudflare-workers-limits の rate-limit、取得 2026-11-25T03:40:19Z)。選択肢は案の順に並べ最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture / ops-runbook の論点のうち、T4 (Secret・個人情報の漏えい) に関わる、Workers Logs と失敗の通知に書く利用者の識別子を決める問。2 案の比較を示した: 内部 ID だけ (利点: ログや通知が漏れてもその行だけでは誰か分からない / 不利: 誰の呼出しかを調べるとき管理 UI で内部 ID からメールアドレスを引く手間がある)、メールアドレスも書く (利点: 見ればすぐ誰か分かる / 不利: 個人情報が Workers Logs と通知に残り、漏れたときの影響が大きい)。AI の推奨 (参考: 内部 ID だけ、信頼度 高) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は「内部 ID だけ」を選んだ (AI の推奨と同じ選択)。ログと通知には利用者の内部 ID だけを書き、メールアドレスは書かない。調査は管理 UI で内部 ID から引く。 / 回答時刻: 2026-11-25T04:31:30Z)

#### 裏付け質疑: `qa-rl-threat-rate-limit`

**問**

（Round L 呼出しの制限）（Round L 呼出しの制限）1人の利用者が MCP を大量に呼び出して無料枠を使い切る脅威（T8）に対して、呼出しの回数を制限しますか？
選択肢 (提示順): 利用者 ID ごとに制限 — ratelimits binding で、10秒か60秒あたりの回数を制限する。利点：設定だけで入れられ、キーに利用者 ID を使うことは公式文書が勧めている。不利：Free で使えるかは公式文書に記載が無く未確認。回数は地域ごとの近似値 / 制限しない — 利点：実装も確認も要らない。不利：1人が使い切ると、その日は全員が使えない。気付けるのは、上限に達したという通知が届いてから / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

利用者 ID ごとに制限

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round L の1回目/全2回)。旧い問 qa-rg2-threat-model が脅威 T1〜T10・各対策・暗号化を1問で確定させていた N4 (1問1論点) の違反を直すため、問の前に本文で、独立に決められる論点へ分けて聞き直すことを示した。本文には脅威 T1〜T11 と対策・根拠の表を示し、別の qa で決定済みの論点 (例: T1 の認可は R5、T3 は Round F・G・K) と仕様の MUST (T2 の audience の検証) は聞き直さず根拠として結ぶこと、2回目で聞く論点 (管理者の付け方・配布 token の保存形式・archive の照合・アプリ側の暗号化) を明示した。D1 の保存データの暗号化を新しく確かめた結果 (AES-256 GCM、鍵は Cloudflare が管理: cloudflare-d1 の data-security、取得 2026-11-25T03:38:33Z) も本文で示した。Q1〜Q4 の比較では各案の利点と不利な点を対称に書いた。出典の無い前提 (ratelimits binding を Free で使えるか) は本文と選択肢の説明の両方で未確認と書いた (cloudflare-workers-limits の rate-limit、取得 2026-11-25T03:40:19Z)。選択肢は案の順に並べ最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture / infra-topology の論点のうち、T8 (1人の大量の呼出しで無料枠を使い切られる) への対策として、呼出しの回数を制限するかを決める問。2 案の比較を示した: 利用者 ID ごとに制限する (ratelimits binding で10秒か60秒あたりの回数を制限。利点: 設定だけで入れられ、キーに利用者 ID を使うことは公式文書が勧めている / 不利: Free で使えるかは公式文書に記載が無く未確認。回数は地域ごとに数える近似値)、制限しない (利点: 実装も確認も要らない / 不利: 1人が使い切るとその日は全員が使えず、気付けるのは上限到達の通知が届いてから)。AI の推奨 (参考: 利用者 ID ごとに制限、ただしデプロイ前に Free で使えるかを確かめる、信頼度 中) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は「利用者 ID ごとに制限」を選んだ (AI の推奨と同じ選択)。ratelimits binding のキーを利用者の内部 ID にする。Free plan で使えるかは未確認のままで、デプロイ前に確かめる項目として残す。使えない場合は、無料枠が前提 (U 系の大前提) なので別の制限方法を問い直す。 / 回答時刻: 2026-11-25T04:31:30Z)

#### 裏付け質疑: `qa-rl-threat-audit-log-delete`

**問**

（Round L 監査ログ）（Round L 監査ログの書換え）D1 の監査ログを、管理 UI から書き換えたり消したりできるようにしますか？（90日より古い行を Cron Trigger で毎日消すことは、Round G で決定済みです）
選択肢 (提示順): 追記だけ — 更新・削除の API を作らない。利点：管理者のアカウントが乗っ取られても、記録を消されない。不利：誤って記録した行を管理 UI からは消せず、D1 を直接操作する / 管理者が消せる — 利点：誤った記録を、その場で直せる。不利：管理者のアカウントが乗っ取られると、操作の跡も消される / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

管理者が消せる

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round L の1回目/全2回)。旧い問 qa-rg2-threat-model が脅威 T1〜T10・各対策・暗号化を1問で確定させていた N4 (1問1論点) の違反を直すため、問の前に本文で、独立に決められる論点へ分けて聞き直すことを示した。本文には脅威 T1〜T11 と対策・根拠の表を示し、別の qa で決定済みの論点 (例: T1 の認可は R5、T3 は Round F・G・K) と仕様の MUST (T2 の audience の検証) は聞き直さず根拠として結ぶこと、2回目で聞く論点 (管理者の付け方・配布 token の保存形式・archive の照合・アプリ側の暗号化) を明示した。D1 の保存データの暗号化を新しく確かめた結果 (AES-256 GCM、鍵は Cloudflare が管理: cloudflare-d1 の data-security、取得 2026-11-25T03:38:33Z) も本文で示した。Q1〜Q4 の比較では各案の利点と不利な点を対称に書いた。出典の無い前提 (ratelimits binding を Free で使えるか) は本文と選択肢の説明の両方で未確認と書いた (cloudflare-workers-limits の rate-limit、取得 2026-11-25T03:40:19Z)。選択肢は案の順に並べ最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture / ops-runbook の論点のうち、T9 (監査ログの改ざん・消失) に関わる、D1 の監査ログを管理 UI から書き換えたり消したりできるかを決める問 (90日より古い行を Cron で消すことは Round G の qa-rg-audit-retention で決定済み)。2 案の比較を示した: 追記だけ (更新・削除の API を作らない。利点: 管理者のアカウントが乗っ取られても記録を消されない / 不利: 誤って記録した行を管理 UI からは消せず D1 を直接操作する)、管理者が消せる (利点: 誤った記録をその場で直せる / 不利: 管理者のアカウントが乗っ取られると操作の跡も消される)。AI の推奨 (参考: 追記だけ、信頼度 高) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は「管理者が消せる」を選んだ (AI の推奨と異なる選択)。管理 UI に監査ログの行を消す操作を設け、管理者だけが使える。T9 の守りは、消す権限を持つ入口の強さ (管理者は1人: qa-rg-admin、全員の TOTP: qa-rf-admin-mfa・qa-rk-authorize-totp)、90日の保持 (qa-rg-audit-retention)、Time Travel による復元に頼る。管理者のアカウントが乗っ取られると操作の跡も消されうることを、T9 に残る危険として脅威モデルに書く。 / 回答時刻: 2026-11-25T04:31:30Z)

#### 裏付け質疑: `qa-rl-threat-app-encryption`

**問**

（Round L 暗号化）（Round L アプリ側の暗号化）D1 の既定の暗号化（AES-256、鍵は Cloudflare が管理）に加えて、アプリ側でも項目を暗号化しますか？
選択肢 (提示順): D1 の既定だけ — 利点：設定も鍵の管理も要らない。不利：Cloudflare アカウントで D1 を export できる人には、中身が平文で見える / 一部をアプリで暗号化 — TOTP の secret などを暗号化する。利点：D1 を export されても、その項目は読まれない。不利：鍵の管理と鍵の入れ替えの手順が要る。Better Auth が TOTP の secret をどう保存するかは未確認 / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

D1 の既定だけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round L の2回目/全2回)。問の前に本文で、1回目の回答 (Q1 は12件、Q2 は内部 ID だけ、Q3 は利用者 ID ごとに制限、Q4 は管理者が消せる) を受け取ったことと、Q3 の Free で使えるかは未確認のまま記録しデプロイ前に確かめる項目として残すことを示した。Q5〜Q8 の比較では、各案の利点と不利な点を対称に書いた。取得した文書に無いこと (Better Auth の 2FA が TOTP の secret をどう保存するか) は未確認と書いた。出典は cloudflare-d1 の data-security (取得 2026-11-25T03:38:33Z) と、workers-oauth-provider が token を hash で保存すること (取得済みの出典記録) を示した。選択肢は案の順に並べ最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture / data-persistence の論点のうち、D1 の既定の暗号化 (AES-256 GCM、鍵は Cloudflare が管理: cloudflare-d1 の data-security) に加えて、アプリ側でも項目を暗号化するかを決める問。2 案の比較を示した: D1 の既定だけ (利点: 設定も鍵の管理も要らない / 不利: Cloudflare アカウントで D1 を export できる人には中身が平文で見える)、一部をアプリで暗号化 (TOTP の secret など。利点: D1 を export されてもその項目は読まれない / 不利: 鍵の管理と鍵の入れ替えの手順が要る。Better Auth が TOTP の secret をどう保存するかは未確認)。AI の推奨 (参考: D1 の既定だけ、アカウントを乗っ取られた人は鍵を使う Worker もデプロイできるのでアプリ側の暗号化が守れる範囲は狭いため、信頼度 中から低) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は「D1 の既定だけ」を選んだ (AI の推奨と同じ選択)。アプリ側の追加の暗号化はしない。KV の token の hash と props の暗号化は workers-oauth-provider の既定のまま使う。Cloudflare アカウントで D1 を export できる人には中身が見えることを、T3 (アカウントの乗っ取り) に残る危険として脅威モデルに書く。Time Travel とバックアップの暗号化は公式文書に記載が無く未確認のまま残す。 / 回答時刻: 2026-11-25T04:36:40Z)

#### 裏付け質疑: `qa-rl-threat-initial-admin`

**問**

（Round L 最初の管理者）（Round L 最初の管理者）デプロイしたあと、最初の管理者（依頼者）の権限をどう付けますか？
選択肢 (提示順): wrangler で D1 に書く — 初めてのログインでは管理者にしない。利点：依頼者がログインするまでの間に、他人が管理者になれない。不利：最初に1回、D1 を直接操作する手順が要る / 最初のログインで付与 — 利点：依頼者がログインするだけで済む。不利：hd を外したので、許可リストが空のうちは誰でもログインを試せる。依頼者より先に他人がログインすると、その人が管理者になる / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

wrangler で D1 に書く

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round L の2回目/全2回)。問の前に本文で、1回目の回答 (Q1 は12件、Q2 は内部 ID だけ、Q3 は利用者 ID ごとに制限、Q4 は管理者が消せる) を受け取ったことと、Q3 の Free で使えるかは未確認のまま記録しデプロイ前に確かめる項目として残すことを示した。Q5〜Q8 の比較では、各案の利点と不利な点を対称に書いた。取得した文書に無いこと (Better Auth の 2FA が TOTP の secret をどう保存するか) は未確認と書いた。出典は cloudflare-d1 の data-security (取得 2026-11-25T03:38:33Z) と、workers-oauth-provider が token を hash で保存すること (取得済みの出典記録) を示した。選択肢は案の順に並べ最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。auth-model / security-posture / ops-runbook の論点のうち、T3 (アカウントの乗っ取り) に関わる、デプロイ後に最初の管理者 (依頼者: qa-rg-admin) の権限をどう付けるかを決める問。2 案の比較を示した: wrangler で D1 に書く (初めてのログインでは管理者にしない。利点: 依頼者がログインするまでの間に他人が管理者になれない / 不利: 最初に1回 D1 を直接操作する手順が要る。Round K の復旧手順 (qa-rk-admin-recovery b: D1 を直すだけ) と同じ種類の操作)、最初のログインで付与 (利点: 依頼者がログインするだけで済む / 不利: hd を外した (qa-rk-hd-removal a) ので許可リストが空のうちは誰でもログインを試せ、依頼者より先に他人がログインするとその人が管理者になる)。AI の推奨 (参考: wrangler で D1 に書く、信頼度 高) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は「wrangler で D1 に書く」を選んだ (AI の推奨と同じ選択)。デプロイ手順に、wrangler で D1 へ依頼者の管理者の行を書く一手を加える。アプリは初めてのログインで管理者を付与しない。 / 回答時刻: 2026-11-25T04:36:40Z)

#### 裏付け質疑: `qa-rm-r5-plugin-distribution`

**問**

（Round M2 R5 配布方式）ドメインモデル（E7 許可リスト・E10 権限が「誰が使えるか」の正本、MCP 呼出しごとに E6・E10・E8 の3点を確認）を起点にしたとき、権限を与えた人だけがプラグインをインストールできるようにする配布方式はどれにしますか？
選択肢 (提示順): a. GitHub private repo — Claude Code と Codex が正式に扱い、E11 が要らない。そのかわり権限の正本が GitHub と E10 の2つになり、Codex は workspace admin の取り込みが前提 / b. Worker から token 付き配布 — E10 を唯一の正本にでき、取得時も3点の確認を使え 0 USD。そのかわり token の失効運用が要り、Codex は archive を展開して add する手順になる / c. 配布は制限しない — 最も単純で両方とも同じ手順、E11 が要らない。そのかわり §8 の「権限者だけインストール」を満たさず、中身は誰でも読める / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

Aの内容でパブリックで対応したいなと思ってます。で、一時的にこのパブリックで対応するので、誰でも見れるって状態になってますが、一旦それはスルーしてOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M2)。evaluator の4周目の指摘 (dec-plugin-distribution の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、Round M の問い直しの対象から漏れていた) を受け、問の前の本文で、なぜ問い直すのかと、前回の回答の「Codex と Claude Code の両方で使える設定」はどの案を選んでも引き継ぐことを示した。起点として、ドメインモデルの E6・E7・E8・E10 と、MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かを確かめる3点の確認を示し、E11 (配布 token) は b を前提にした要素で、a か c なら要らないことを示した。3案を、ドメインモデルから見た比較表で、利点と不利な点を対称に書いて比べた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: b。前回と同じ選択だが変えてもかまわない) は、比較の後の別の段で示した。1回目の提示 (2026-11-25T09:43:14Z) はセッションが終わって結果が記録されなかったため、要点を再掲して同じ問を出し直した (2026-11-25T09:54:02Z)。利用者は自由記述で、a の内容を public で対応すると答え、一時的に誰でも見られる状態になることを容認した (AI の推奨とは異なる選択)。この回答を、a の仕組み (GitHub の repository を marketplace にする) を c の公開範囲 (取得と閲覧は制限せず、利用だけを MCP の認可で止める) で使う、一時的な段階と解釈し、その扱いを回答の直後に利用者へ伝えた。G2 は将来の到達点として変えず、制限付きの配布へ移る時期と方式は未決の追跡事項にする。前の回答 qa-r5-plugin-distribution (b) は補足の根拠として残す。 / 回答時刻: 2026-11-25T09:54:06Z)

#### 裏付け質疑: `qa-rn2-local-file-script`

**問**

（Round N2 手元のファイルを扱う script）MCP の経路で、手元のファイル・git を扱う script（Worker では動かないもの）をどう扱いますか？
選択肢 (提示順): a) MCP では提供しない — 利点: 契約が切れると全部止まり、外部の利用者の手元に何も残らない。作るものが少ない / 不利: 外部の利用者は手元のファイル・git を扱う機能を使えず、チーム（プラグインの経路）と機能に差が出る / b) 中身を渡し手元のAIが実行 — Worker が script の中身と手順を返し、利用者の Claude Code／Codex が手元で動かす。利点: 手元に何も入れずに、ほぼ同じ機能を使える / 不利: 受け取った script は手元に残り契約後も動かせる。PC に Python・Node が要る。出力上限 25,000 token に収まるよう分けて返す必要がある / c) 手元用 server を配る — Round I の『同梱の手元 server』を MCP の経路にも使う。利点: 手元のファイル・git を直接扱え、呼出しごとに Worker で確認できる / 不利: 外部の利用者の PC に Python・Node と server を入れる手順が要り、server の中身は手元に残る / 保留 — いまは決めず、当てはまる script の一覧を作ってから決める。MCP の経路でのこれらの script の扱いは未定のまま残る / 自由記述 (Other)

**答**

a) MCP では提供しない

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N2、2026-11-25T12:23:24Z)。qa-rn-script-runtime (b: Worker で実行) を、qa-rn-channel-separation と合わせて MCP の経路の話と解釈したことを、問の前の本文で利用者へ示した。あわせて、MCP の経路に載せたときの部品ごとの扱い (skill 133・command 31 は同じ機能にできる、agent 70 は近い形にできる、hook は MCP では届けられずどの案でも MCP の経路には無い、入力を受けて計算するだけの script は Worker で動かせるが CPU 10ms は実測が要る、手元のファイル・git を扱う script は Worker で動かない (subprocess 93・書込み 168・git 17 本)) を示した。3案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: b。repo が public なので中身を渡しても新たに漏れるものが増えないことを理由に挙げ、信頼度は中とした) は、比較の後の別の段で示した。利用者は a (MCP では提供しない) を選んだ (AI の推奨 b とは異なる)。MCP の経路は Worker の中で完結する機能に限り、手元のファイル・git を扱う機能はプラグインの経路だけが持つ、という機能の差を受け入れたと解釈した。qa-rh-heavy-script と qa-ri-local-exec (手元で実行・同梱の手元 server) は、経路が1つの前提での回答で、MCP の経路には当てはまらなくなる。 / 回答時刻: 2026-11-25T12:26:13Z)

#### 裏付け質疑: `qa-rn-body-location`

**問**

（Round N 本文の置き場所）skill・agent・command の本文（中身）を、どこに置きますか？（いまの repo harness-dev は public で、誰でも読めます）
選択肢 (提示順): a) private へ移す — 本文を private な repo へ移し、public には入口だけを置く。利点: 取り消した人は正規の経路でも GitHub でも本文を得られない（コピー済みの分は除く） / 不利: repo を 2 つに分け、private 側から Worker へ本文を届ける仕組みが要る / b) public のまま — 今の決定（Round M2）どおり、一時的な段階として public に置く。利点: repo の構成は今のまま / 不利: 本文を誰でも GitHub で読めるので、取消が効くのは正規の経路で使う人だけ / 保留 — いまは決めず、追加の比較や別の案を検討する。置き場所は今の public のまま未確定として残る / 自由記述 (Other)

**答**

b) public のまま

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N。4問を1回で提示、2026-11-25T12:12:06Z)。利用者の依頼「MCPとして使えるっていうところを大前提で、仕様の見直しを行ってほしい」を受け、問の前の本文で、MCP を大前提に読み直した4つの問題点 (1. 権限を取り消しても、手元に入れたプラグインでは機能が止まらない / 2. dec-script-runtime の記録 (opt-b: Worker で実行) が qa-rh-heavy-script・qa-ri-local-exec (手元の同梱 server で実行) と食い違う / 3. Worker は推論しないという課金の原則が仕様に無い / 4. 無料枠の設計条件 (OAuth token の TTL・stateless な createMcpHandler・run_worker_first) が抜けている。4 は問にせず根拠付きで足すと示した) を示した。手元の範囲と本文の置き場所は、各案の利点と不利な点を対称に書いた比較表を示し、script の実行場所と推論の扱いは、選択肢の説明に利点と不利な点を対称に書いた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: 手元の範囲 b、本文の置き場所 a、script の実行場所 a、推論の扱い a) は、比較の後の別の段で示した。利用者は b (public のまま) を選んだ (AI の推奨 a とは異なる)。qa-rn-channel-separation (プラグインの経路はインストールした人が使う・同じ repo から両方を作る) と合わせ、本文を誰でも GitHub で読める状態を受け入れ、取り消しが効くのは MCP の経路の利用だけと解釈した。 / 回答時刻: 2026-11-25T12:16:04Z)

#### 裏付け質疑: `qa-rn-channel-separation`

**問**

（Round N 経路の切り離し）Round N の問「手元の範囲」(qa-rn-local-scope) の回答で利用者が問い返した「認識の齟齬ってないですか？」について、AI が解釈を返す前に利用者が送った補足。論点: プラグインの経路と MCP の経路の関係 (それぞれ誰が使えるか・仕組みを切り離すか・repo を分けるか)
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

MCPは、このMCPにログインしている方だけが使えるという認識でOKです。同じような仕組みをプラグインの方で、プラグインをインストールしている方が使えるという形で、もうシステム自体は別に切り離すという認識でOKです。

ただし、リポジトリの方には、同じリポジトリでして、同じプラグインを使いたいからですという認識でOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。AI が qa-rn-local-scope の回答への解釈を返す前 (同じ turn で記録の形を確かめている間) に、利用者が自発的に送った補足である。AI は選択肢も推奨も示していない。利用者は、MCP はログインした人だけが使う、プラグインはインストールした人が使う、2つの仕組みは切り離す、ただし同じプラグインを使いたいので repo は同じにする、と確かめた。AI はこれを qa-rn-local-scope の問い返しへの利用者自身の答えと解釈し、認識の齟齬は無いと利用者へ返した。 / 回答時刻: 2026-11-25T12:18:50Z)

#### 裏付け質疑: `qa-rp-performance`

**問**

（Round P 速度）Round O の回答の記録を終えた後に、利用者が自発的に送った依頼。論点: タスクの実行 (MCP の呼び出し)・バックエンド (Worker)・データベース (D1) の速度を上げる方法が仕様に入っているか、無ければ整え直すこと
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

これ、タスクの実行とかその辺のバックエンド、データベースとか、この速度を速くする方法を反映させておいてほしいです。今のままだと速度、結構時間かかりそうな印象ですが、速度を最適化するための方法を整え直しているかってところを確認してください。それ以外の内容で問題がなければ、issueに上げずに全ての内容を実行していきたいなというふうに思っています。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。Round O の4問の記録の後に、利用者が自発的に送った依頼である。AI は選択肢も推奨も示していない。利用者は、速度を上げる方法を仕様に反映すること、いまの仕様では時間がかかりそうという印象を確かめること、それ以外に問題が無ければ issue に上げずに全てを実行することを述べた。AI はこれを、速度の設計の中身を AI に任せる指示と解釈した。AI が調べたところ、いまの仕様には速度の目標・計測・配置・索引・往復の回数の設計が無かった。そこで公式の資料 (cloudflare-d1・cloudflare-workers-limits・cloudflare-workers-placement・workers-oauth-provider。2026-11-25 取得) を根拠に、上限 (守る制約)・構造の予算 (試験の合否条件)・観測する指標 (規範ではない) の3層で設計し、関係する7章の適用記述を書き直した。設計の中身は agent-inference で、章の適用記述の basis に agent-inference と記す。利用者の決定は「速度の設計を仕様に入れること」と「問題が無ければ問わずに進めること」までで、個々の数値 (access token 12時間など) を利用者が選んだわけではない。 / 回答時刻: 2026-11-25T13:18:46Z)

### モバイル (mobile)

- 資するゴール: G1, G2, G3

#### 主たる接地根拠: `qa-ro-threat-list`

**問**

（Round O 脅威の一覧）O2: 脅威の一覧を、どちらにしますか？（T5 配布 token と T12 自動導入のすり替えは、どちらの案でも外します）
選択肢 (提示順): a) 10 件 — T5・T12 を外すだけ。利点: 対策のある脅威だけで、試験と 1 対 1。不利: 取消の限界が脅威の一覧に出ず、気付きにくい / b) T13 を足して 11 件 — T13「契約が切れた人が public な repo から入れて使い続ける」を受け入れたリスクとして足す。利点: 取消の限界を名指しできる。不利: 対策も試験も無い項目が混ざる / 保留 — いまは決めず、あとで決める。security 章は古い一覧（T1〜T12）のまま未確定として残る / 自由記述 (Other)

**答**

b) T13 を足して 11 件

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture の論点のうち、脅威モデルに載せる脅威の一覧を決める問。qa-rl-threat-list (Round L、T1〜T12) から、Round N〜N4 の決定で前提が無くなった T5 (配布 token の漏えい) と T12 (手元で自動で入れる Node・Python のすり替え) を外すことは両案に共通とし、ID は付け直さず欠番にする (過去の記録との対応を保つため) と本文で示した。2 案の比較: a) T5・T12 を外して 10 件 (利点: 対策のある脅威だけが並び試験の対象と 1 対 1 / 不利: 取消の限界が脅威の一覧に出ず、security 章を読む人が気付きにくい)、b) 外したうえで T13「契約が切れた人が、public な repo からプラグインを入れて使い続ける」を受け入れたリスクとして足して 11 件 (利点: 取消が効かない経路を脅威モデルの中で名指しでき、後で private へ移すかを決める材料になる / 不利: 対策を持たず試験もできない項目が混ざる)。AI の推奨 (参考: b、信頼度 中。最初に挙がった論点『取消の限界』を仕様の中で見える場所に置ける) を示した。利用者は b (T13 を足して 11 件) を選んだ (AI の推奨と同じ選択)。確定した一覧: T1 権限の無い MCP の利用 (OAuth 2.1 と呼び出しごとの D1 の確認) / T2 token の流用・audience の取り違え (audience の検証) / T3 アカウントの乗っ取り (Google と TOTP、session の取消、最初の管理者は wrangler で付ける、管理者は 1 人) / T4 secret の漏えい (wrangler secret、ログは内部 ID) / T5 欠番 (配布 token の漏えい。E11 が無くなるため廃止) / T6 入力の悪用 (型の検証、tool の中の権限確認、SQL の bind) / T7 CSRF・CORS (trustedOrigins) / T8 大量の呼び出しによる無料枠の枯渇 (利用者 ID ごとの ratelimits) / T9 監査ログの改ざん (Round L: 管理者が消せる、90 日の Cron、Time Travel) / T10 運用者の誤操作 (ゴミ箱、一括の変更は全部戻す、Time Travel 7 日) / T11 session の窃取 (Round K qa-rk-authorize-totp) / T12 欠番 (手元で自動で入れる Node・Python のすり替え。MCP の経路は手元で何も実行せず、プラグインの経路では Node を各自が入れるため廃止) / T13 契約が切れた人が、public な repo からプラグインを入れて使い続ける (対策を持たない受け入れたリスク。scope.out の『プラグインの経路の利用を止めること』に対応)。qa-rl-threat-list を置き換え、security 章の 6 セルの主たる根拠をこの qa にする。 / 回答時刻: 2026-11-25T13:00:50Z)

- 裏付け質疑 `qa-ra-audit-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-repo-visibility` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-publish-action` — 本章の上掲に既出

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

- 裏付け質疑 `qa-rl-threat-log-identifier` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-rate-limit` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-audit-log-delete` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-app-encryption` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-initial-admin` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### タブレット (tablet)

- 資するゴール: G1, G2, G3

#### 主たる接地根拠: `qa-ro-threat-list`

**問**

（Round O 脅威の一覧）O2: 脅威の一覧を、どちらにしますか？（T5 配布 token と T12 自動導入のすり替えは、どちらの案でも外します）
選択肢 (提示順): a) 10 件 — T5・T12 を外すだけ。利点: 対策のある脅威だけで、試験と 1 対 1。不利: 取消の限界が脅威の一覧に出ず、気付きにくい / b) T13 を足して 11 件 — T13「契約が切れた人が public な repo から入れて使い続ける」を受け入れたリスクとして足す。利点: 取消の限界を名指しできる。不利: 対策も試験も無い項目が混ざる / 保留 — いまは決めず、あとで決める。security 章は古い一覧（T1〜T12）のまま未確定として残る / 自由記述 (Other)

**答**

b) T13 を足して 11 件

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture の論点のうち、脅威モデルに載せる脅威の一覧を決める問。qa-rl-threat-list (Round L、T1〜T12) から、Round N〜N4 の決定で前提が無くなった T5 (配布 token の漏えい) と T12 (手元で自動で入れる Node・Python のすり替え) を外すことは両案に共通とし、ID は付け直さず欠番にする (過去の記録との対応を保つため) と本文で示した。2 案の比較: a) T5・T12 を外して 10 件 (利点: 対策のある脅威だけが並び試験の対象と 1 対 1 / 不利: 取消の限界が脅威の一覧に出ず、security 章を読む人が気付きにくい)、b) 外したうえで T13「契約が切れた人が、public な repo からプラグインを入れて使い続ける」を受け入れたリスクとして足して 11 件 (利点: 取消が効かない経路を脅威モデルの中で名指しでき、後で private へ移すかを決める材料になる / 不利: 対策を持たず試験もできない項目が混ざる)。AI の推奨 (参考: b、信頼度 中。最初に挙がった論点『取消の限界』を仕様の中で見える場所に置ける) を示した。利用者は b (T13 を足して 11 件) を選んだ (AI の推奨と同じ選択)。確定した一覧: T1 権限の無い MCP の利用 (OAuth 2.1 と呼び出しごとの D1 の確認) / T2 token の流用・audience の取り違え (audience の検証) / T3 アカウントの乗っ取り (Google と TOTP、session の取消、最初の管理者は wrangler で付ける、管理者は 1 人) / T4 secret の漏えい (wrangler secret、ログは内部 ID) / T5 欠番 (配布 token の漏えい。E11 が無くなるため廃止) / T6 入力の悪用 (型の検証、tool の中の権限確認、SQL の bind) / T7 CSRF・CORS (trustedOrigins) / T8 大量の呼び出しによる無料枠の枯渇 (利用者 ID ごとの ratelimits) / T9 監査ログの改ざん (Round L: 管理者が消せる、90 日の Cron、Time Travel) / T10 運用者の誤操作 (ゴミ箱、一括の変更は全部戻す、Time Travel 7 日) / T11 session の窃取 (Round K qa-rk-authorize-totp) / T12 欠番 (手元で自動で入れる Node・Python のすり替え。MCP の経路は手元で何も実行せず、プラグインの経路では Node を各自が入れるため廃止) / T13 契約が切れた人が、public な repo からプラグインを入れて使い続ける (対策を持たない受け入れたリスク。scope.out の『プラグインの経路の利用を止めること』に対応)。qa-rl-threat-list を置き換え、security 章の 6 セルの主たる根拠をこの qa にする。 / 回答時刻: 2026-11-25T13:00:50Z)

- 裏付け質疑 `qa-ra-audit-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-repo-visibility` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-publish-action` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-admin-ui-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-mobile-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-mobile-tools` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-log-identifier` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-rate-limit` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-audit-log-delete` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-app-encryption` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-initial-admin` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Windows) (desktop-windows)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-ro-threat-list`

**問**

（Round O 脅威の一覧）O2: 脅威の一覧を、どちらにしますか？（T5 配布 token と T12 自動導入のすり替えは、どちらの案でも外します）
選択肢 (提示順): a) 10 件 — T5・T12 を外すだけ。利点: 対策のある脅威だけで、試験と 1 対 1。不利: 取消の限界が脅威の一覧に出ず、気付きにくい / b) T13 を足して 11 件 — T13「契約が切れた人が public な repo から入れて使い続ける」を受け入れたリスクとして足す。利点: 取消の限界を名指しできる。不利: 対策も試験も無い項目が混ざる / 保留 — いまは決めず、あとで決める。security 章は古い一覧（T1〜T12）のまま未確定として残る / 自由記述 (Other)

**答**

b) T13 を足して 11 件

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture の論点のうち、脅威モデルに載せる脅威の一覧を決める問。qa-rl-threat-list (Round L、T1〜T12) から、Round N〜N4 の決定で前提が無くなった T5 (配布 token の漏えい) と T12 (手元で自動で入れる Node・Python のすり替え) を外すことは両案に共通とし、ID は付け直さず欠番にする (過去の記録との対応を保つため) と本文で示した。2 案の比較: a) T5・T12 を外して 10 件 (利点: 対策のある脅威だけが並び試験の対象と 1 対 1 / 不利: 取消の限界が脅威の一覧に出ず、security 章を読む人が気付きにくい)、b) 外したうえで T13「契約が切れた人が、public な repo からプラグインを入れて使い続ける」を受け入れたリスクとして足して 11 件 (利点: 取消が効かない経路を脅威モデルの中で名指しでき、後で private へ移すかを決める材料になる / 不利: 対策を持たず試験もできない項目が混ざる)。AI の推奨 (参考: b、信頼度 中。最初に挙がった論点『取消の限界』を仕様の中で見える場所に置ける) を示した。利用者は b (T13 を足して 11 件) を選んだ (AI の推奨と同じ選択)。確定した一覧: T1 権限の無い MCP の利用 (OAuth 2.1 と呼び出しごとの D1 の確認) / T2 token の流用・audience の取り違え (audience の検証) / T3 アカウントの乗っ取り (Google と TOTP、session の取消、最初の管理者は wrangler で付ける、管理者は 1 人) / T4 secret の漏えい (wrangler secret、ログは内部 ID) / T5 欠番 (配布 token の漏えい。E11 が無くなるため廃止) / T6 入力の悪用 (型の検証、tool の中の権限確認、SQL の bind) / T7 CSRF・CORS (trustedOrigins) / T8 大量の呼び出しによる無料枠の枯渇 (利用者 ID ごとの ratelimits) / T9 監査ログの改ざん (Round L: 管理者が消せる、90 日の Cron、Time Travel) / T10 運用者の誤操作 (ゴミ箱、一括の変更は全部戻す、Time Travel 7 日) / T11 session の窃取 (Round K qa-rk-authorize-totp) / T12 欠番 (手元で自動で入れる Node・Python のすり替え。MCP の経路は手元で何も実行せず、プラグインの経路では Node を各自が入れるため廃止) / T13 契約が切れた人が、public な repo からプラグインを入れて使い続ける (対策を持たない受け入れたリスク。scope.out の『プラグインの経路の利用を止めること』に対応)。qa-rl-threat-list を置き換え、security 章の 6 セルの主たる根拠をこの qa にする。 / 回答時刻: 2026-11-25T13:00:50Z)

- 裏付け質疑 `qa-ra-audit-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-repo-visibility` — 本章の上掲に既出

#### 裏付け質疑: `qa-rb-hooks-checks`

**問**

（Round B hooks）プラグインの hooks が行っている検査は、MCP から使うときにどう扱いますか？
選択肢 (提示順): a) プラグイン側だけ — 追加実装なし。MCP だけで使うと hooks の検査が効かない / b) tool の中でも検査 — MCP だけでも検査が効く。同じ検査を2か所で保つ / c) MCP では出さない — 検査の抜けが起きない。MCP だけで使える機能が減る / 保留 — 今は決めない（出典付きの推奨を用意する） / 自由記述 (Other)

**答**

b) tool の中でも検査

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。問の前に、確かめた両クライアントの MCP の文書には hooks に相当する機能の記載が無いことを示した。 / 回答時刻: 2026-11-24T14:14:30Z)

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

- 裏付け質疑 `qa-rl-threat-log-identifier` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-rate-limit` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-audit-log-delete` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-app-encryption` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-initial-admin` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Linux) (desktop-linux)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-ro-threat-list`

**問**

（Round O 脅威の一覧）O2: 脅威の一覧を、どちらにしますか？（T5 配布 token と T12 自動導入のすり替えは、どちらの案でも外します）
選択肢 (提示順): a) 10 件 — T5・T12 を外すだけ。利点: 対策のある脅威だけで、試験と 1 対 1。不利: 取消の限界が脅威の一覧に出ず、気付きにくい / b) T13 を足して 11 件 — T13「契約が切れた人が public な repo から入れて使い続ける」を受け入れたリスクとして足す。利点: 取消の限界を名指しできる。不利: 対策も試験も無い項目が混ざる / 保留 — いまは決めず、あとで決める。security 章は古い一覧（T1〜T12）のまま未確定として残る / 自由記述 (Other)

**答**

b) T13 を足して 11 件

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture の論点のうち、脅威モデルに載せる脅威の一覧を決める問。qa-rl-threat-list (Round L、T1〜T12) から、Round N〜N4 の決定で前提が無くなった T5 (配布 token の漏えい) と T12 (手元で自動で入れる Node・Python のすり替え) を外すことは両案に共通とし、ID は付け直さず欠番にする (過去の記録との対応を保つため) と本文で示した。2 案の比較: a) T5・T12 を外して 10 件 (利点: 対策のある脅威だけが並び試験の対象と 1 対 1 / 不利: 取消の限界が脅威の一覧に出ず、security 章を読む人が気付きにくい)、b) 外したうえで T13「契約が切れた人が、public な repo からプラグインを入れて使い続ける」を受け入れたリスクとして足して 11 件 (利点: 取消が効かない経路を脅威モデルの中で名指しでき、後で private へ移すかを決める材料になる / 不利: 対策を持たず試験もできない項目が混ざる)。AI の推奨 (参考: b、信頼度 中。最初に挙がった論点『取消の限界』を仕様の中で見える場所に置ける) を示した。利用者は b (T13 を足して 11 件) を選んだ (AI の推奨と同じ選択)。確定した一覧: T1 権限の無い MCP の利用 (OAuth 2.1 と呼び出しごとの D1 の確認) / T2 token の流用・audience の取り違え (audience の検証) / T3 アカウントの乗っ取り (Google と TOTP、session の取消、最初の管理者は wrangler で付ける、管理者は 1 人) / T4 secret の漏えい (wrangler secret、ログは内部 ID) / T5 欠番 (配布 token の漏えい。E11 が無くなるため廃止) / T6 入力の悪用 (型の検証、tool の中の権限確認、SQL の bind) / T7 CSRF・CORS (trustedOrigins) / T8 大量の呼び出しによる無料枠の枯渇 (利用者 ID ごとの ratelimits) / T9 監査ログの改ざん (Round L: 管理者が消せる、90 日の Cron、Time Travel) / T10 運用者の誤操作 (ゴミ箱、一括の変更は全部戻す、Time Travel 7 日) / T11 session の窃取 (Round K qa-rk-authorize-totp) / T12 欠番 (手元で自動で入れる Node・Python のすり替え。MCP の経路は手元で何も実行せず、プラグインの経路では Node を各自が入れるため廃止) / T13 契約が切れた人が、public な repo からプラグインを入れて使い続ける (対策を持たない受け入れたリスク。scope.out の『プラグインの経路の利用を止めること』に対応)。qa-rl-threat-list を置き換え、security 章の 6 セルの主たる根拠をこの qa にする。 / 回答時刻: 2026-11-25T13:00:50Z)

- 裏付け質疑 `qa-ra-audit-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-repo-visibility` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-hooks-checks` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-log-identifier` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-rate-limit` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-audit-log-delete` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-app-encryption` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-initial-admin` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (macOS) (desktop-macos)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-ro-threat-list`

**問**

（Round O 脅威の一覧）O2: 脅威の一覧を、どちらにしますか？（T5 配布 token と T12 自動導入のすり替えは、どちらの案でも外します）
選択肢 (提示順): a) 10 件 — T5・T12 を外すだけ。利点: 対策のある脅威だけで、試験と 1 対 1。不利: 取消の限界が脅威の一覧に出ず、気付きにくい / b) T13 を足して 11 件 — T13「契約が切れた人が public な repo から入れて使い続ける」を受け入れたリスクとして足す。利点: 取消の限界を名指しできる。不利: 対策も試験も無い項目が混ざる / 保留 — いまは決めず、あとで決める。security 章は古い一覧（T1〜T12）のまま未確定として残る / 自由記述 (Other)

**答**

b) T13 を足して 11 件

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。security-posture の論点のうち、脅威モデルに載せる脅威の一覧を決める問。qa-rl-threat-list (Round L、T1〜T12) から、Round N〜N4 の決定で前提が無くなった T5 (配布 token の漏えい) と T12 (手元で自動で入れる Node・Python のすり替え) を外すことは両案に共通とし、ID は付け直さず欠番にする (過去の記録との対応を保つため) と本文で示した。2 案の比較: a) T5・T12 を外して 10 件 (利点: 対策のある脅威だけが並び試験の対象と 1 対 1 / 不利: 取消の限界が脅威の一覧に出ず、security 章を読む人が気付きにくい)、b) 外したうえで T13「契約が切れた人が、public な repo からプラグインを入れて使い続ける」を受け入れたリスクとして足して 11 件 (利点: 取消が効かない経路を脅威モデルの中で名指しでき、後で private へ移すかを決める材料になる / 不利: 対策を持たず試験もできない項目が混ざる)。AI の推奨 (参考: b、信頼度 中。最初に挙がった論点『取消の限界』を仕様の中で見える場所に置ける) を示した。利用者は b (T13 を足して 11 件) を選んだ (AI の推奨と同じ選択)。確定した一覧: T1 権限の無い MCP の利用 (OAuth 2.1 と呼び出しごとの D1 の確認) / T2 token の流用・audience の取り違え (audience の検証) / T3 アカウントの乗っ取り (Google と TOTP、session の取消、最初の管理者は wrangler で付ける、管理者は 1 人) / T4 secret の漏えい (wrangler secret、ログは内部 ID) / T5 欠番 (配布 token の漏えい。E11 が無くなるため廃止) / T6 入力の悪用 (型の検証、tool の中の権限確認、SQL の bind) / T7 CSRF・CORS (trustedOrigins) / T8 大量の呼び出しによる無料枠の枯渇 (利用者 ID ごとの ratelimits) / T9 監査ログの改ざん (Round L: 管理者が消せる、90 日の Cron、Time Travel) / T10 運用者の誤操作 (ゴミ箱、一括の変更は全部戻す、Time Travel 7 日) / T11 session の窃取 (Round K qa-rk-authorize-totp) / T12 欠番 (手元で自動で入れる Node・Python のすり替え。MCP の経路は手元で何も実行せず、プラグインの経路では Node を各自が入れるため廃止) / T13 契約が切れた人が、public な repo からプラグインを入れて使い続ける (対策を持たない受け入れたリスク。scope.out の『プラグインの経路の利用を止めること』に対応)。qa-rl-threat-list を置き換え、security 章の 6 セルの主たる根拠をこの qa にする。 / 回答時刻: 2026-11-25T13:00:50Z)

- 裏付け質疑 `qa-ra-audit-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-audit-retention` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-repo-visibility` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-hooks-checks` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-log-identifier` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-rate-limit` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-audit-log-delete` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-app-encryption` — 本章の上掲に既出

- 裏付け質疑 `qa-rl-threat-initial-admin` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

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

主たる qa_ref は全6セルとも qa-ro-threat-list (脅威 11 件。T1〜T4・T6〜T11・T13。T5 と T12 は欠番)。Round O で、qa-rl-threat-list (Round L、T1〜T12) を、MCP の経路を前提にした構成に合わせて置き換えた。Secure by Design の原則を、この章では次のとおり採否した。
- Threat modeling を採る: trust boundary は3つ。利用者の端末と Worker の間、Worker と D1・KV の間、GitHub Actions と Cloudflare の間。MCP の経路は手元で何も実行せず、Worker はプラグインを配らないので、配布 token の漏えい (T5) と手元で自動で入れる Node・Python のすり替え (T12) は対応する境界が無くなり、欠番にした。T13 (契約が切れた人が public な repo からプラグインを入れて使い続ける) は、対策を持たない受け入れたリスクとして一覧に置く。
- Defense in depth を採る: T1 (権限の無い人の利用) を認可の2層で止める。OAuth 2.1 の access token の検証と、呼び出しごとに D1 への往復1回で行う3点確認と監査。tool の中で hooks 由来の確認を行うこと (qa-rb-hooks-checks b) は入力の検査で、D1 を読まず、認可の層には数えない。拒否されることを確かめる試験 (O2・S2) を、受入条件に置く。速度の工夫 (qa-rp-performance) を全部入れた状態で、取消の直後の呼び出しが拒否されることも試験する。
- 分けた処理の continuation token: HMAC で署名し、期限 (15分) を持たせる。受け取るたびに OAuth の props の利用者と照らし、3点確認をやり直す。token だけでは何も許可しない。
- Least privilege を採る: 管理 UI の公開操作は、D1 の公開状態の切替だけにする。Worker には GitHub の token を持たせない (qa-rj-publish-action a)。Secret は wrangler secret に置く。ログと通知には利用者の内部 ID だけを書き、メールアドレスは書かない (qa-rl-threat-log-identifier、T4)。最初の管理者は wrangler で D1 に書き、初めてのログインでは管理者にしない (qa-rl-threat-initial-admin、T3)。
- fail closed を採る: Worker は、D1 に届かないときや、3点確認と監査を行う1回の往復 (1文か、同じ batch の中の INSERT と SELECT) が失敗したときは拒否する (qa-rj-offline-policy a)。degraded mode は設けず、D1 の日次上限に達した日は使えない。Secure by Design が注意する「無差別な fail closed は availability の事故になる」の危険を受け入れた選択である。取消を次の呼び出しから反映すること (qa-rf-revoke-timing a) と、全呼び出しを監査すること (qa-ra-audit-scope c) を守るために選んだ。
- token の期限の trade-off: access token を7日にした (qa-rp-performance。KV の書込みの無料枠を守るため)。盗まれた access token を使える時間は、最大7日に延びる (T2・T3)。ただし refresh token は更新のたびに延びる30日なので、盗まれたときの危険の上限は、1時間や12時間の場合とあまり変わらない見込み (agent-inference)。7日の token なら、KV の書込みが日次上限に達した日でも、すでに出ている token での呼び出しは続けられる。取消そのものは、呼び出しごとの D1 の3点確認で次の呼び出しから効くので、遅れない。token の更新のときは tokenExchangeCallback で、props に入れたプラグインについて E6・E10・E8 を D1 の1クエリで確かめ、どれかが偽なら invalid_grant で grant ごと消す。
- T3 (アカウントの乗っ取り): 全員に TOTP を課し (qa-rf-admin-mfa c)、Better Auth の session は7日で cookieCache を使わない。最初の管理者は wrangler で D1 に書く (qa-rl-threat-initial-admin)。残る危険は、認可の画面で TOTP を省く間 (qa-rk-authorize-totp b) に session を盗まれることと、Cloudflare アカウントで D1 を export できる人に中身が平文で見えること。
- 無料枠の消尽 (T8): ratelimits binding で、利用者の内部 ID ごとに呼び出しの回数を制限する (qa-rl-threat-rate-limit)。Free plan で使えるかは公式文書に記載が無く未確認で、デプロイ前に確かめる。回数は地域ごとに数える近似値である (出典: cloudflare-workers-limits)。制限を超えた呼び出しは D1 に触れずに拒否し、監査ログではなく Workers Logs にだけ残す (全呼び出しの監査の例外)。Free で使えないと分かったら、usage_daily の7割の警告に頼る。ただし前もって気付けるのは保存量だけで、書込み・読み取り・KV の日次上限には翌日の usage_daily で気付く。その日の拒否は、T8 の受け入れた残る危険とする。
- Data lifecycle: 監査ログは90日保持して Cron で消す (qa-rg-audit-retention b)。管理者は管理 UI から行を消せる (qa-rl-threat-audit-log-delete。AI の推奨「追記だけ」とは異なる、利用者の選択)。actor は内部 ID で残す。KV は、token を hash で、props を暗号化して持つ (出典: workers-oauth-provider)。D1 の保存データは AES-256 (GCM) で自動的に暗号化され、鍵は Cloudflare が管理する (出典: cloudflare-d1)。アプリ側の追加の暗号化はしない (qa-rl-threat-app-encryption)。
- 受け入れた残る危険: T9 は、管理者のアカウントが乗っ取られると操作の跡も消されうる。守りは、管理者1人 (qa-rg-admin)・全員の TOTP (qa-rf-admin-mfa)・90日の保持・Time Travel に頼る。Time Travel で戻すと監査ログも戻る。T13 は、プラグインの経路が public なので、契約が切れた人も使い続けられる (利用者が Round M2 で容認し、appr-004 以後はプラグインの経路の配布方式として続く。dec-plugin-distribution)。T3 の残る危険は上の項目に書いた。Time Travel とバックアップの暗号化は記載が無く未確認。
- 入力の悪用 (T6): 型を検証し、SQL は bind で組む。一括操作の id の配列も、json_each に渡す1つの bound parameter にする。
- repo は public のまま (qa-rc2-repo-visibility a)。その public repository (harness-dev) を marketplace にして、プラグインの経路として誰でも取得・閲覧できる状態で配る (qa-rm-r5-plugin-distribution)。MCP の経路は、ログインして権限を持つ人だけが使える (qa-rn-channel-separation)。中身が公開されるので、プラグインには secret・token・利用者の情報を含めない。
- desktop-* の3セル: MCP の経路は手元で何も実行しないので、手元の実行は trust boundary に加わらない。プラグインの経路で手元で .ts を実行するのは利用者が自分で入れた Node で、その経路の利用は T13 として扱う。
- 再評価の条件: 監査ログで拒否の急増が見えたとき、T8 (無料枠の消尽) が起きたとき、ratelimits binding が Free で使えないと分かったとき、または U7 の scope.out を改めてプラグインの経路を制限するとき (T13 を見直す)。
- 質疑ごとの原則採否のうち、qa-ro-threat-list に残る「T1〜T13」は脅威の番号の範囲を指す。実際の一覧は、T5 と T12 を欠番にした11件 (T1〜T4・T6〜T11・T13) である。

- (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない) / 記録時刻: 2026-11-25T14:52:24Z)

### Secure by Design — deep knowledge card

- 出典カード: `ref-system-design-knowledge/references/secure-by-design.md`

#### 目的

利用者の注意や運用後のpatchへ安全性を押し付けず、systemのdefault、architecture、development lifecycleに安全な結果を組み込み、被害可能性と復旧費を下げる。

#### 解決する問題

- 認証・認可・data protectionが後付けで、business flowと矛盾する。
- defaultが過大権限/公開状態で、利用者の完全な設定に安全性が依存する。
- 単一防御の突破で全面侵害になり、検知・封じ込め・復旧の証拠が無い。
- dependency、secret、build、releaseの供給chain riskが製品境界外として放置される。

#### 適用条件

- identity、個人/機密data、金銭、外部入力、admin操作、multi-tenant boundaryを扱う全system。
- compromise時の影響がgoal、法規、信頼、運用継続を損なう。
- vendor/serviceを使う場合も、共有責任とfailure/exit planを明示できる。

#### 非適用条件

- security自体が不要なsystemは原則ない。asset/threatが極小ならcontrolを軽量化できるが、根拠付きrisk acceptanceが必要。
- controlがthreatを減らさず、accessibility/availability/safetyを重大に損なう場合はそのcontrolを採用しない。代替・補償統制を設計する。
- checklist準拠だけでproject固有のtrust boundaryとabuse caseを置き換えない。

#### トレードオフ・失敗モード

- friction、latency、delivery費、運用負荷が増えるため、risk reductionと明示的に釣り合わせる。
- security theaterとしてcontrol数だけ増やし、owner、evidence、responseを持たない。
- fail closedを無差別適用してavailability/safety incidentを起こす。degraded modeとbreak-glass監査が必要。
- secretを隠しても過大権限や長期credentialを残す、暗号化してもkey lifecycleを設計しない等の局所最適。
- free tier製品を価格だけで選び、audit、export、retention、MFA、incident support不足を見落とす。

#### goalへの寄与

- stakeholderの安全・信頼・継続性をsuccess criteriaへ変換し、threat/control/evidenceをgoalへトレースする。
- security controlは「導入済み」ではなく、阻止/検知/復旧時間、権限範囲、data exposureで効果を測る。
- 予算0制約でも、secure default、最小data、短命credential、標準機能、open-source検査を優先し、残余riskを隠さない。

---

### 確定判断ごとの原則採否

- 確定内容 `qa-ro-threat-list` (対応セル: web, mobile, tablet, desktop-windows, desktop-linux, desktop-macos)
  - 確定要件: 「b) T13 を足して 11 件」 (正本: 本章「確定内容 (質疑録)」の `qa-ro-threat-list`)
  - 設計解釈の記録経路: `dialogue`
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`): Threat modeling: trust boundary の変化 (手元の実行と Worker からの配布が無くなった) に合わせて脅威を外し、取消が効かない経路 (T13) を受け入れたリスクとして名指しする
    - 採否: `applied`
    - 章固有の根拠: MCP の経路は手元で何も実行せず、Worker はプラグインを配らない。T5 と T12 が対応していた trust boundary が無くなった。一方、プラグインの経路は public な repo なので、契約が切れた人も使い続けられる。この取消の限界を対象外の欄だけでなく脅威の一覧に置くと、security 章を読む人が見落とさない。
    - トレードオフ:
      - T13 は対策も試験も持たないため、脅威と試験の 1 対 1 の対応が崩れる
      - T5・T12 を欠番にするので、ID が連続しない
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#非適用条件`): checklist への準拠だけで、project 固有の trust boundary と abuse case を置き換えない
    - 採否: `applied`
    - 章固有の根拠: T1〜T13 は、この構成の trust boundary (利用者の端末と Worker の間、Worker と D1・KV の間、GitHub Actions と Cloudflare の間) と、2 つの経路の分け方から導いた。一般的な脅威の一覧をそのまま写していない。
    - トレードオフ:
      - 一般の一覧にあって、この一覧に無い脅威は、再評価の条件が来るまで拾えない
- 資するゴール: G2, G3, G1

## 最新ドキュメント出典

| 対象 | バージョン | 公式発行元 | 出典URL | 取得 | 最新確認 |
|---|---|---|---|---|---|
| workers-oauth-provider | 1.3.0 | Cloudflare (github.com) | https://github.com/cloudflare/workers-oauth-provider/releases | 2026-11-24T13:03:05Z | 2026-11-25T13:36:21Z |
| cloudflare-access | 2026-11-05 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/cloudflare-one/access-controls/ai-controls/mcp-portals/ | 2026-11-24T13:03:32Z | 2026-11-24T13:04:29Z |
| mcp-authorization | 2026-07-28 | Model Context Protocol (modelcontextprotocol.io) | https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization | 2026-11-25T07:46:33Z | 2026-11-25T07:46:33Z |
| cloudflare-analytics-engine | 2026-04-23 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/analytics/analytics-engine/pricing/ | 2026-11-24T22:24:05Z | 2026-11-24T22:24:19Z |
| python-release-verify | 3.15.2 | Python Software Foundation (python.org) | https://www.python.org/downloads/ | 2026-11-24T23:51:45Z | 2026-11-24T23:51:46Z |
