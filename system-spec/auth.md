---
status: confirmed
category: auth
aggregate: 確定
spec_cells: [auth.web, auth.mobile, auth.tablet, auth.desktop-windows, auth.desktop-linux, auth.desktop-macos]
serves_goals: [G2, G3, G1]
---

# 認証(ログイン) (auth)

- カテゴリ集約状態: **確定**
- 章確定マーカー: `status: confirmed`

## カテゴリ別収集状態

| プラットフォーム | 状態 | 根拠 |
|---|---|---|
| Web (web) | 確定 | 確定質疑: qa-ra-login-account。裏付け質疑 (`qa_refs`): `qa-rk-hd-removal`, `qa-rf-admin-mfa`, `qa-rf-revoke-timing`, `qa-r5-mcp-auth`, `qa-rg-admin`, `qa-rk-admin-recovery`, `qa-rh-platform-mapping`, `qa-rb-admin-ui-devices`, `qa-rm-r5-mcp-auth`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G2, G3 |
| モバイル (mobile) | 確定 | 確定質疑: qa-rm-r5-mcp-auth。裏付け質疑 (`qa_refs`): `qa-rk-hd-removal`, `qa-rf-admin-mfa`, `qa-rf-revoke-timing`, `qa-ra-login-account`, `qa-rk-authorize-totp`, `qa-rg-admin`, `qa-rk-admin-recovery`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-r5-mcp-auth`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| タブレット (tablet) | 確定 | 確定質疑: qa-rm-r5-mcp-auth。裏付け質疑 (`qa_refs`): `qa-rk-hd-removal`, `qa-rf-admin-mfa`, `qa-rf-revoke-timing`, `qa-ra-login-account`, `qa-rk-authorize-totp`, `qa-rg-admin`, `qa-rk-admin-recovery`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-r5-mcp-auth`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| デスクトップ (Windows) (desktop-windows) | 確定 | 確定質疑: qa-rm-r5-mcp-auth。裏付け質疑 (`qa_refs`): `qa-rk-hd-removal`, `qa-rf-admin-mfa`, `qa-rf-revoke-timing`, `qa-ra-login-account`, `qa-rk-authorize-totp`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-mcp-auth`, `qa-rm-r5-plugin-distribution`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |
| デスクトップ (Linux) (desktop-linux) | 確定 | 確定質疑: qa-rm-r5-mcp-auth。裏付け質疑 (`qa_refs`): `qa-rk-hd-removal`, `qa-rf-admin-mfa`, `qa-rf-revoke-timing`, `qa-ra-login-account`, `qa-rk-authorize-totp`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-mcp-auth`, `qa-rm-r5-plugin-distribution`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |
| デスクトップ (macOS) (desktop-macos) | 確定 | 確定質疑: qa-rm-r5-mcp-auth。裏付け質疑 (`qa_refs`): `qa-rk-hd-removal`, `qa-rf-admin-mfa`, `qa-rf-revoke-timing`, `qa-ra-login-account`, `qa-rk-authorize-totp`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-mcp-auth`, `qa-rm-r5-plugin-distribution`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2 |

## 上流指針 (doctrine anchors)

> 本章の設計判断が従う上流の正本 (1 concern 1 authority)。具体技術ではなく上流工程を導く規範であり、下位の技術選定は本節と矛盾してはならない。正本: `ref-system-design-knowledge/references/doctrine-anchor-registry.json`

| 設計 concern | 上流の正本 (authority) | 導く範囲 | 出典 | 最終確認 | 本章の確定セルへの反映 |
|---|---|---|---|---|---|
| authentication | OWASP ASVS + Secrets Management Cheat Sheet | 認証方式・セッション・資格情報/シークレット/API キーの取扱いの上流指針 | https://owasp.org/www-project-application-security-verification-standard/ | 2026-07-12 | OWASP ASVS の認証の指針を、Google ログインと TOTP の2要素として適用した。session は Better Auth の既定どおり7日で、cookieCache は使わない。MCP の接続は OAuth 2.1 (workers-oauth-provider) で、access token は7日 (設計値で、実測で見直す)、refresh token と grant は更新のたびに延びる30日 (refreshTokenIdleTTL)。resource はプラグインごとの URL にする。token を更新するたびに tokenExchangeCallback で、props に入れたプラグインについて E6・E10・E8 を D1 の1クエリで確かめ、どれかが偽なら invalid_grant で grant ごと取り消す。Secret (Google の Client Secret と BETTER_AUTH_SECRET) は wrangler secret に置き、repo とログには出さない (Secrets Management Cheat Sheet)。認可の画面で session があれば TOTP を省く点は、再認証で本人を確かめ直すことより、手間の少なさを優先した。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |
| security | OWASP ASVS + Secrets Management Cheat Sheet | 脅威モデル・入力検証・暗号化・監査ログの上流指針 | https://owasp.org/www-project-application-security-verification-standard/ | 2026-07-12 | この章の security は、認証まわりの脅威に絞って適用した。T2 は、OAuth の resource と audience を検証する。T3 (アカウントの乗っ取り) は、TOTP と session の即時取消で抑え、管理者を1人に限る。T11 (session の窃取) は、認可の画面で TOTP を省ける期間を Better Auth の session の有効期間に限る。access token を7日にしたことで盗まれた token を使える時間は最大7日に延びるが、取消は呼び出しごとの D1 の確認で次の呼び出しから効く。T5 は、配布 token を持たない構成になったため欠番にした。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |

## 確定内容 (質疑録)

> 本章の各確定セルが何を根拠に確定したかの実体。`qa_ref` が主たる接地根拠、`qa_refs` がそれを支える裏付け質疑であり、いずれも qa_log (spec-state.json) の逐語である。ここに現れない主張は本章の確定内容ではない。

### Web (web)

- 資するゴール: G2, G3

#### 主たる接地根拠: `qa-ra-login-account`

**問**

（Round A ログイン）指定利用者がログインに使うアカウントはどれですか？
選択肢 (提示順): a) 個人の Google — 誰でも持っている。組織の制限を掛けられず、許可リストだけで絞る / b) Workspace 組織 — 同じ Google Workspace 組織の内側だけに絞れる。組織外の人を招けない / c) 混在 — 両方の人に対応できる。両方の設定と確認が要る / 保留 — 今は決めない（Google 以外を使う場合は自由記述へ） / 自由記述 (Other)

**答**

c) 混在

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。 / 回答時刻: 2026-11-24T14:05:19Z)

#### 裏付け質疑: `qa-rk-hd-removal`

**問**

（Round K hdの扱い）K1: Round A で「混在」（個人の Google と Workspace の両方）を選んでいます。キットの規則で確認が要る点として、Google の hd（組織）の制限を外しますか？
選択肢 (提示順): a) hd を外す — D1 に登録したメールアドレスの人だけを通す。利点: 個人の Google も Workspace も同じ仕組みで扱える / 不利: Google 側の組織による制限が効かず、許可リストの登録の誤りがそのまま入口になる / b) Workspace に絞る — hd を残す。利点: Google 側と D1 の両方で絞れる / 不利: 個人の Google の人を招けず、Round A の決定を reopen で変える / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

a) hd を外す

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で K1〜K4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (K1: キット better-auth-google-gate は Workspace 限定でない要件では『許可主体とリスクを具体化してから`hd`を外す一点だけを確認する』と定める / K3: Better Auth の 2FA は social ログインに既定で効かず hook の実装が要る: better-auth、grant は既定で code の交換から 30 日で切れる: workers-oauth-provider / K4: Free の static assets は 20,000 ファイル・1 ファイル 25 MiB: cloudflare-workers-limits) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。auth-model / security-posture の論点のうち、Round A の qa-ra-login-account (c: 個人の Google と Workspace の混在) を満たすために、キットが確認を求める『`hd` を外す一点』を決める問。2 案の比較表を示した: a) `hd` を外し、D1 に登録したメールアドレス (`email_verified` が真のもの) の人だけを通す (利点: Round A の混在のとおり個人の Google も Workspace も同じ仕組みで扱える / 不利: Google 側の組織による制限が効かず、許可リストの登録の誤りがそのまま入口になる)、b) Workspace の組織だけに絞る (`hd` を残す) (利点: Google 側と D1 の両方で絞れる / 不利: 個人の Google の人を招けず、Round A の決定を R4-reopen で変えることになる)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (hd を外す) を選んだ (AI の推奨と同じ選択)。Google provider に `hd` を設定せず、ログインの可否は `email_verified` と D1 の許可リスト (利用者×プラグイン、qa-ra-permission-unit) で判断する。a の不利な点 (許可リストの登録の誤りが入口になる) は、管理 UI の付与操作の確認と監査ログ (qa-ra-audit-scope) で扱う。 / 回答時刻: 2026-11-25T00:09:30Z)

#### 裏付け質疑: `qa-rf-admin-mfa`

**問**

（Round F 管理者確認）管理者が管理 UI にログインするとき、Google ログインに加えて認証アプリ（TOTP）での確認を入れますか？
選択肢 (提示順): a) 追加しない — Google ログインだけ。実装も運用も増えない。そのかわり、管理者の Google アカウントが乗っ取られると全権限を操作される / b) 管理者だけ TOTP — 影響の大きい操作を守れ、利用者側の負担は増えない。そのかわり、social ログインに 2FA を効かせる hook の実装が要り、表が1つ増える / c) 全員に TOTP — 全アカウントを同じ強さで守れる。そのかわり、全員に認証アプリが要り、MCP の接続の途中にも確認画面が要る / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

c) 全員に TOTP

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。auth-model / security-posture の論点のうち、ログイン時に Google ログインへ TOTP を加えるかを決める問。問の前に、3 案の利点・不利な点を対称に書いた表を示し、Better Auth の 2FA plugin は OAuth/social のログインに既定で効かず hook の実装が要ること、twoFactor 表が増えること、役割ごとに必須にする方法が文書に記載が無いこと (出典: better-auth plugins/2fa)、キットに MFA の記載が無いことを書いた。AI の推奨 (参考: b、推定に基づくと明記) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は c (全員に TOTP) を選んだ (AI の推奨とは異なる選択)。c の不利な点として示した『全員に認証アプリが要る』『MCP の接続 (OAuth 認可) の途中にも確認画面が要る』は、後続の設計で認可フローへの組込み方を決める。 / 回答時刻: 2026-11-24T22:21:34Z)

#### 裏付け質疑: `qa-rf-revoke-timing`

**問**

（Round F 取消の反映）管理 UI で利用者のプラグイン権限を取り消したとき、その取消をいつ MCP の利用に反映しますか？
選択肢 (提示順): a) 次の呼出しから — MCP の各呼出しで D1 の許可を確かめる。取消はすぐに効き、プラグイン単位でも止められる。そのかわり、呼出しごとに D1 の読取りが増える（無料枠に収まる見込み） / b) token の期限切れで — 許可は token の発行時と更新時だけ確かめる。呼出しごとの読取りは無い。そのかわり、期限が切れるまでは使える。期限は設定で短くする必要があり、プラグイン単位では止められない / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) 次の呼出しから

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。auth-model / security-posture の論点のうち、管理 UI で権限を取り消したときに MCP の利用へいつ反映するかを決める問。問の前に、2 案の利点・不利な点を対称に書いた表を示した。表には、Workers Free 10 万リクエスト/日 × index 付きで数行の読取りなら D1 読取り枠 500 万行/日に収まる見込み (推定と明記)、workers-oauth-provider の文書に access token の既定の有効期間と取消後の失効時期の記載が無いこと、grant の取消が利用者×client 単位であることを書いた (出典: workers-oauth-provider README と docs/authorization-server.md、cloudflare-d1 pricing)。AI の推奨 (参考: a、キット better-auth-google-gate の『データアクセス直前で確かめる』に沿う) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T22:21:34Z)

#### 裏付け質疑: `qa-r5-mcp-auth`

**問**

（R5 MCP認可）Cloudflare 上の MCP へ指定した利用者だけが接続できるようにする認証・認可方式は、どれにしますか?
選択肢 (提示順): a. Access managed OAuth — Cloudflare Access の MCP portal に認可を任せる。利点: 認可サーバーを自作しない。不利: 51人目から月7USD/人、権限の正本が Zero Trust 側になる / b. workers-oauth-provider — Workers 上に OAuth 2.1 の認可サーバーを置き、許可リストを管理 UI と共有する。利点: 権限の正本が1つ、0USD。不利: 設定と更新を自分で追う、IdP 登録が要る / c. 利用者ごとの固定 token — 管理 UI が Bearer token を発行し header で送る。利点: 最も単純。不利: 漏えい時の被害が大きい、モバイルは beta 機能頼み / 保留・追加で比較したい — 今は決めず、追加の比較材料や別の案を検討する / 自由記述 (Other)

**答**

b. workers-oauth-provider

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に比較表を示し、比較の後の別の段で AI 推奨を「参考」として示した。推奨の印・既定選択なし。利用者は b を選んだ。AI 推奨 (b) と同じ。 / 回答時刻: 2026-11-24T13:33:05Z)

#### 裏付け質疑: `qa-rg-admin`

**問**

（Round G 管理者）（Round G 管理者）管理 UI で、権限の付与・取消と公開を操作できる管理者を誰にしますか？
選択肢 (提示順): a) 依頼者1人だけ — 全権限を操作できる入口が1つで済む。そのかわり、依頼者が Google アカウントか認証アプリを失うと管理 UI から誰も操作できなくなり、別に復旧の手順が要る / b) 依頼者と指名した数人 — 依頼者が操作できないときにも、ほかの管理者が取消などを代わりにできる。そのかわり、全権限を操作できる入口が増え、管理者の一覧を見張る運用が要る / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) 依頼者1人だけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。auth-model の論点のうち、管理 UI で権限の付与・取消と公開を操作できる管理者 (role) を誰にするかを決める問。問の前に、2 案の利点・不利な点を対称に書いた比較表を示し、キット (better-auth-google-gate acceptance-and-operations.md) の規則『初回ログインユーザーを自動adminにしない』『重要APIはD1でrole・statusを毎回確認』と管理者一覧の監視、Round F で決めた全員の TOTP を前提として書いた。AI の推奨 (参考: a、要件の SH1 で運用者は依頼者本人) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (依頼者 1 人だけ) を選んだ。a の不利な点として示した『依頼者が Google アカウントか認証アプリを失うと管理 UI から誰も操作できなくなる』は、後続の設計で復旧の手順 (ops-runbook) として扱う。 / 回答時刻: 2026-11-24T22:55:03Z)

#### 裏付け質疑: `qa-rk-admin-recovery`

**問**

（Round K 管理者の復旧）K2: 管理者（依頼者1人）が認証アプリか Google アカウントを失い、管理 UI に入れなくなったときの復旧をどうしますか？
選択肢 (提示順): a) 2つの手段 — 認証アプリを失ったら TOTP の backup code、Google アカウントを失ったら Cloudflare 側から D1 を直す。利点: どちらの失い方からも戻れる / 不利: backup code の保管が要り、D1 を直す具体的なコマンドは未確認 / b) D1 を直すだけ — backup code は発行しない。利点: backup code の保管と漏えいを心配しなくて済む / 不利: 認証アプリを失うたびに D1 を直接操作する / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

b) D1 を直すだけ

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で K1〜K4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (K1: キット better-auth-google-gate は Workspace 限定でない要件では『許可主体とリスクを具体化してから`hd`を外す一点だけを確認する』と定める / K3: Better Auth の 2FA は social ログインに既定で効かず hook の実装が要る: better-auth、grant は既定で code の交換から 30 日で切れる: workers-oauth-provider / K4: Free の static assets は 20,000 ファイル・1 ファイル 25 MiB: cloudflare-workers-limits) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。ops-runbook / auth-model の論点のうち、Round G の qa-rg-admin (a: 管理者は依頼者 1 人だけ) の不利な点として残した『依頼者が認証アプリか Google アカウントを失うと管理 UI から誰も操作できなくなる』の復旧を決める問。2 案の比較表を示した: a) 認証アプリを失ったときは TOTP の backup code (Better Auth の 2FA の回復用の機能、出典: better-auth) を使い、Google アカウントを失ったときは Cloudflare のアカウント側から D1 の管理者の行を直す (利点: 2 つの失い方のどちらからも戻れる / 不利: backup code を安全に保管する必要があり、D1 を直接直す具体的なコマンドは取得した出典に無く未確認)、b) Cloudflare のアカウント側から D1 を直す手順だけにし backup code は発行しない (利点: backup code の保管と漏えいを心配しなくて済む / 不利: 認証アプリを失うたびに D1 を直接操作する必要がある)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は b (D1 を直すだけ) を選んだ (AI の推奨とは異なる選択)。backup code は発行しない。管理者が入れなくなったときは、Cloudflare のアカウント側から D1 の管理者の行 (TOTP の登録を含む) を直す手順を ops-runbook に置く。その具体的なコマンドは後続で公式文書を取得して確かめる (現時点は未確認)。 / 回答時刻: 2026-11-25T00:09:30Z)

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

#### 裏付け質疑: `qa-rm-r5-mcp-auth`

**問**

（Round M R5 MCP認可）ドメインモデル（E7 許可リスト・E10 権限の正本）を起点にしたとき、MCP に指定した利用者だけが接続できるようにする認可方式はどれにしますか？
選択肢 (提示順): a. Access managed OAuth — 認可サーバーを自作しない。そのかわり権限の正本が2つになり、51人目から月 7 USD/人 / b. workers-oauth-provider — E7・E10 を唯一の正本にでき 0 USD。そのかわり設定と更新を自分で追い、IdP の登録が要る / c. 利用者ごとの固定 token — 最も単純。そのかわり漏えいしたときの被害が大きく、期限も自動更新も無い / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. workers-oauth-provider

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。利用者は b (workers-oauth-provider) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-mcp-auth と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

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

#### 主たる接地根拠: `qa-rm-r5-mcp-auth`

**問**

（Round M R5 MCP認可）ドメインモデル（E7 許可リスト・E10 権限の正本）を起点にしたとき、MCP に指定した利用者だけが接続できるようにする認可方式はどれにしますか？
選択肢 (提示順): a. Access managed OAuth — 認可サーバーを自作しない。そのかわり権限の正本が2つになり、51人目から月 7 USD/人 / b. workers-oauth-provider — E7・E10 を唯一の正本にでき 0 USD。そのかわり設定と更新を自分で追い、IdP の登録が要る / c. 利用者ごとの固定 token — 最も単純。そのかわり漏えいしたときの被害が大きく、期限も自動更新も無い / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. workers-oauth-provider

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。利用者は b (workers-oauth-provider) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-mcp-auth と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-ra-login-account` — 本章の上掲に既出

#### 裏付け質疑: `qa-rk-authorize-totp`

**問**

（Round K 認可でのTOTP）K3: Claude Code・Codex が MCP に接続するとき（OAuth の認可の画面）、TOTP をどう求めますか？
選択肢 (提示順): a) 認可のたびに — 認可の画面を通るたびに TOTP を求める。利点: 接続のたびに本人を確かめられる / 不利: 初回の接続や再認可のたびに認証アプリの操作が要る / b) session で省く — TOTP を通った Better Auth の session（既定7日）があれば省く。利点: 手間が減る / 不利: session が盗まれると TOTP なしで接続できる / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

b) session で省く

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で K1〜K4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (K1: キット better-auth-google-gate は Workspace 限定でない要件では『許可主体とリスクを具体化してから`hd`を外す一点だけを確認する』と定める / K3: Better Auth の 2FA は social ログインに既定で効かず hook の実装が要る: better-auth、grant は既定で code の交換から 30 日で切れる: workers-oauth-provider / K4: Free の static assets は 20,000 ファイル・1 ファイル 25 MiB: cloudflare-workers-limits) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。auth-model / security-posture の論点のうち、Round F の qa-rf-admin-mfa (c: 全員に TOTP) の不利な点として残した『MCP の接続 (OAuth 認可) の途中にも確認画面が要る』の組込み方を決める問。前提として、Better Auth の 2FA は social ログインに既定で効かず hook の実装が要ること (出典: better-auth)、grant は既定で code の交換から 30 日で切れること (出典: workers-oauth-provider) を示した。2 案の比較表を示した: a) 認可の画面を通るたびに TOTP を求める (利点: 接続のたびに本人を確かめられる / 不利: 初回の接続や再認可のたびに認証アプリの操作が要る)、b) Better Auth の session (既定 7 日、出典: better-auth) が TOTP を通っていれば認可では TOTP を省く (利点: 管理 UI にログイン済みなら手間が減る / 不利: session が盗まれると TOTP なしで接続できてしまう)。AI の推奨 (参考: a、grant が 30 日続くので認可の画面を通る回数はもともと少ないという推定に基づく) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は b (session で省く) を選んだ (AI の推奨とは異なる選択)。認可の画面では、TOTP を通った Better Auth の session が有効な間は TOTP を求めない。session が無いか切れているときは、Google ログインと TOTP を通してから認可する。b の不利な点 (session が盗まれると TOTP なしで接続できる) は、脅威モデル (qa-rg2-threat-model) の session 窃取の項目として扱う。 / 回答時刻: 2026-11-25T00:09:30Z)

- 裏付け質疑 `qa-rg-admin` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-admin-recovery` — 本章の上掲に既出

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

- 裏付け質疑 `qa-r5-mcp-auth` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### タブレット (tablet)

- 資するゴール: G1, G2, G3

#### 主たる接地根拠: `qa-rm-r5-mcp-auth`

**問**

（Round M R5 MCP認可）ドメインモデル（E7 許可リスト・E10 権限の正本）を起点にしたとき、MCP に指定した利用者だけが接続できるようにする認可方式はどれにしますか？
選択肢 (提示順): a. Access managed OAuth — 認可サーバーを自作しない。そのかわり権限の正本が2つになり、51人目から月 7 USD/人 / b. workers-oauth-provider — E7・E10 を唯一の正本にでき 0 USD。そのかわり設定と更新を自分で追い、IdP の登録が要る / c. 利用者ごとの固定 token — 最も単純。そのかわり漏えいしたときの被害が大きく、期限も自動更新も無い / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. workers-oauth-provider

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。利用者は b (workers-oauth-provider) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-mcp-auth と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-ra-login-account` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rg-admin` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-admin-recovery` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-admin-ui-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-mobile-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-mobile-tools` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-mcp-auth` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Windows) (desktop-windows)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-rm-r5-mcp-auth`

**問**

（Round M R5 MCP認可）ドメインモデル（E7 許可リスト・E10 権限の正本）を起点にしたとき、MCP に指定した利用者だけが接続できるようにする認可方式はどれにしますか？
選択肢 (提示順): a. Access managed OAuth — 認可サーバーを自作しない。そのかわり権限の正本が2つになり、51人目から月 7 USD/人 / b. workers-oauth-provider — E7・E10 を唯一の正本にでき 0 USD。そのかわり設定と更新を自分で追い、IdP の登録が要る / c. 利用者ごとの固定 token — 最も単純。そのかわり漏えいしたときの被害が大きく、期限も自動更新も無い / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. workers-oauth-provider

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。利用者は b (workers-oauth-provider) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-mcp-auth と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-ra-login-account` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-mcp-auth` — 本章の上掲に既出

#### 裏付け質疑: `qa-rm-r5-plugin-distribution`

**問**

（Round M2 R5 配布方式）ドメインモデル（E7 許可リスト・E10 権限が「誰が使えるか」の正本、MCP 呼出しごとに E6・E10・E8 の3点を確認）を起点にしたとき、権限を与えた人だけがプラグインをインストールできるようにする配布方式はどれにしますか？
選択肢 (提示順): a. GitHub private repo — Claude Code と Codex が正式に扱い、E11 が要らない。そのかわり権限の正本が GitHub と E10 の2つになり、Codex は workspace admin の取り込みが前提 / b. Worker から token 付き配布 — E10 を唯一の正本にでき、取得時も3点の確認を使え 0 USD。そのかわり token の失効運用が要り、Codex は archive を展開して add する手順になる / c. 配布は制限しない — 最も単純で両方とも同じ手順、E11 が要らない。そのかわり §8 の「権限者だけインストール」を満たさず、中身は誰でも読める / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

Aの内容でパブリックで対応したいなと思ってます。で、一時的にこのパブリックで対応するので、誰でも見れるって状態になってますが、一旦それはスルーしてOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M2)。evaluator の4周目の指摘 (dec-plugin-distribution の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、Round M の問い直しの対象から漏れていた) を受け、問の前の本文で、なぜ問い直すのかと、前回の回答の「Codex と Claude Code の両方で使える設定」はどの案を選んでも引き継ぐことを示した。起点として、ドメインモデルの E6・E7・E8・E10 と、MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かを確かめる3点の確認を示し、E11 (配布 token) は b を前提にした要素で、a か c なら要らないことを示した。3案を、ドメインモデルから見た比較表で、利点と不利な点を対称に書いて比べた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: b。前回と同じ選択だが変えてもかまわない) は、比較の後の別の段で示した。1回目の提示 (2026-11-25T09:43:14Z) はセッションが終わって結果が記録されなかったため、要点を再掲して同じ問を出し直した (2026-11-25T09:54:02Z)。利用者は自由記述で、a の内容を public で対応すると答え、一時的に誰でも見られる状態になることを容認した (AI の推奨とは異なる選択)。この回答を、a の仕組み (GitHub の repository を marketplace にする) を c の公開範囲 (取得と閲覧は制限せず、利用だけを MCP の認可で止める) で使う、一時的な段階と解釈し、その扱いを回答の直後に利用者へ伝えた。G2 は将来の到達点として変えず、制限付きの配布へ移る時期と方式は未決の追跡事項にする。前の回答 qa-r5-plugin-distribution (b) は補足の根拠として残す。 / 回答時刻: 2026-11-25T09:54:06Z)

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Linux) (desktop-linux)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-rm-r5-mcp-auth`

**問**

（Round M R5 MCP認可）ドメインモデル（E7 許可リスト・E10 権限の正本）を起点にしたとき、MCP に指定した利用者だけが接続できるようにする認可方式はどれにしますか？
選択肢 (提示順): a. Access managed OAuth — 認可サーバーを自作しない。そのかわり権限の正本が2つになり、51人目から月 7 USD/人 / b. workers-oauth-provider — E7・E10 を唯一の正本にでき 0 USD。そのかわり設定と更新を自分で追い、IdP の登録が要る / c. 利用者ごとの固定 token — 最も単純。そのかわり漏えいしたときの被害が大きく、期限も自動更新も無い / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. workers-oauth-provider

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。利用者は b (workers-oauth-provider) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-mcp-auth と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-ra-login-account` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-mcp-auth` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (macOS) (desktop-macos)

- 資するゴール: G1, G2

#### 主たる接地根拠: `qa-rm-r5-mcp-auth`

**問**

（Round M R5 MCP認可）ドメインモデル（E7 許可リスト・E10 権限の正本）を起点にしたとき、MCP に指定した利用者だけが接続できるようにする認可方式はどれにしますか？
選択肢 (提示順): a. Access managed OAuth — 認可サーバーを自作しない。そのかわり権限の正本が2つになり、51人目から月 7 USD/人 / b. workers-oauth-provider — E7・E10 を唯一の正本にでき 0 USD。そのかわり設定と更新を自分で追い、IdP の登録が要る / c. 利用者ごとの固定 token — 最も単純。そのかわり漏えいしたときの被害が大きく、期限も自動更新も無い / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. workers-oauth-provider

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。利用者は b (workers-oauth-provider) を選んだ (AI の推奨と同じ選択)。前の回答 qa-r5-mcp-auth と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-rk-hd-removal` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-admin-mfa` — 本章の上掲に既出

- 裏付け質疑 `qa-rf-revoke-timing` — 本章の上掲に既出

- 裏付け質疑 `qa-ra-login-account` — 本章の上掲に既出

- 裏付け質疑 `qa-rk-authorize-totp` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-mcp-auth` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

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

主たる qa_ref は、web が qa-ra-login-account (個人の Google と Workspace の混在)、mobile・tablet・desktop-* の5セルが qa-rm-r5-mcp-auth (workers-oauth-provider。Round M でドメインモデルを起点に問い直した回答。前の回答 qa-r5-mcp-auth は補足の根拠に残す)。Secure by Design の原則を、この章では次のとおり採否した。
- deny by default を採る: Google provider に hd を設定しない (qa-rk-hd-removal)。email_verified が真で、かつ D1 の許可リスト (E7) に載っている人だけを通す。trade-off は、許可リストへの登録の誤りがそのまま入口になること。これは管理 UI の付与操作の確認と、監査ログ (qa-ra-audit-scope) で補う。
- 認証の方式: MCP の接続は、workers-oauth-provider の OAuth 2.1 で受ける。ドメインモデルの E7 (許可リスト) と E10 (権限) を唯一の正本にでき、token を出すときも呼ぶときも同じ表を見る。費用は0USD。Access managed OAuth (51人目から月7USD/人で、権限の正本が Zero Trust 側に移る) と、利用者ごとの固定 token (漏えい時の被害が大きい) は採らなかった。
- token の期限 (qa-rp-performance): access token は7日 (accessTokenTTL 604,800秒。設計値で、KV の書込みの実測で見直す) にする。refresh token は refreshTokenIdleTTL を30日にし、更新が成功するたびに grant の期限がその時刻から30日に延びる (使わないまま30日たつと切れる)。更新1回で KV へ2回、新しい認可1回で3回書く (出典: workers-oauth-provider。npm の package 1.2.4 の実装で確かめた)。resource はプラグインごとの URL (https://<host>/<plugin>/mcp) なので、grant と token はプラグインごとにでき、更新もプラグインごとに起きる。KV の書込みは1日あたりおおよそ「利用者 U × クライアント C × 接続するプラグイン P × 2 ÷ access token の日数 + 新しい認可 × 3 + client の登録」になる。予算は無料枠の7割 (700回/日) 以下とする。U=50・C=3 (Claude Code・Codex・Claude アプリ) なら、7日で P=5 は約214回、P=10 は約429回に収まる。12時間で1日2回ずつ更新すると P=5 で約3,000回、既定の1時間で1日9時間使うと P=1 でも約2,700回になり、無料枠 (1,000回/日) を超える (agent-inference)。P が10を超える見込みになったら、複数のプラグインを束ねた入口を利用者に問い直す (dec-worker-topology)。resource がプラグインごとなので、初めて接続するときの認可は U×C×P 件になる。全員が同じ日に接続すると、U=50・C=3・P=5 で750件・KV の書込み2,250回になり、無料枠 (1,000回/日) を超える。新しい認可は1日あたり (700 − 更新の分) ÷ 3 ≈ 160件 (更新の分は U=50・C=3・P=5 の約214回。1人あたり C×P=15件なので約10人分) までとし、利用者の導入を数日に分ける。client の登録は1つのクライアントで1回とみなす (agent-inference。実装の試験で確かめる)。分けきれずに上限に達した日の拒否は、T8 の受け入れた残る危険とする。access token の検証は KV の読み取り1回で、呼び出しの直列の待ちの1段目になる。
- 多要素: 全員に TOTP を課す (qa-rf-admin-mfa c)。ただし認可の画面では、TOTP を通った Better Auth の session (7日、cookieCache なし) が有効な間は TOTP を省く (qa-rk-authorize-totp b)。usable security の側へ寄せた判断で、AI の推奨 (認可のたびに求める) とは異なる。session を盗まれる危険は、security 章の T3 と T11 で扱う。
- 取消の反映: 取消は次の呼び出しから反映する (qa-rf-revoke-timing a)。access token (7日) や grant (更新のたびに延びる30日) の期限を待たずに済むのは、呼び出しのたびに D1 を確かめるから。token を更新するときも、workers-oauth-provider の tokenExchangeCallback で、認可のときに props へ入れたプラグインについて、E6 (利用者が active)・E10 (その利用者×プラグインの有効な権限)・E8 (公開中) を D1 の1クエリで確かめ、どれかが偽なら invalid_grant で拒否する。このとき grant と token が消えるので、利用者を止めた人も、1つのプラグインの権限だけを取り消した人も、更新で KV への書込みが続くことは止まる。公開を止めたプラグインを再び公開したときは、利用者が認可し直す (npm の package に同梱の文書で確認。実装の試験で確かめる)。
- プラグインごとの resource: PRM は path ごとに /.well-known/oauth-protected-resource/<plugin>/mcp で返す。workers-oauth-provider の revokeExistingGrants が消すのは resource が完全に一致する grant だけなので、同じクライアントで別のプラグインを認可しても、前のプラグインの grant は消えない (npm の package 1.2.4 の実装で確かめた)。これを試験でも確かめる。
- break-glass: 管理者は依頼者1人だけ (qa-rg-admin a) で、backup code は発行しない (qa-rk-admin-recovery b)。入れなくなったときは、Cloudflare のアカウント側から D1 の管理者の行を直す。具体的なコマンドと、その操作が監査ログに残るかどうかは未確認。
- platform ごとの違い: web は、PC ブラウザで管理 UI にログインする。mobile・tablet は、ブラウザの管理 UI と、Claude アプリの custom connector の OAuth を使い、tool も使える (qa-ro-mobile-tools a)。desktop-* は、Claude Code と Codex の OAuth を使う。プラグインの経路は、GitHub の public repository (harness-dev) を marketplace にして導入し、ログインを求めない (qa-rm-r5-plugin-distribution。取消は効かない、T13)。
- 質疑ごとの原則採否のうち、qa-ra-login-account に残る「指定した利用者だけが使え導入もできる」は、回答した時点の G2 の書き方である。appr-004 で G2 の権限の確認は MCP の経路だけに掛け、プラグインの経路の導入は制限しないことにした (qa-rn-channel-separation)。
- 再評価の条件: session の窃取の兆候が監査ログに出たとき、管理者を増やすとき、KV の書込みが無料枠の7割を超えたとき、または接続の単位 (プラグインごとの resource) を変えるとき。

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

- 確定内容 `qa-ra-login-account` (対応セル: web)
  - 確定要件: 「c) 混在」 (正本: 本章「確定内容 (質疑録)」の `qa-ra-login-account`)
  - 設計解釈の記録経路: `legacy_backfill` (`set-qa-design-applications`)
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`): Least privilege / deny by default: 組織の境界ではなく、1人ずつの明示的な許可で絞る
    - 採否: `applied`
    - 章固有の根拠: 混在を選んだので、Google の hd (Workspace の組織) では入口を絞れない。代わりに、email_verified が真で、かつ D1 の許可リスト (E7) に載った人だけを通す。組織の内か外かではなく、許可リストに無い人は既定で拒否する。
    - トレードオフ:
      - 許可リストへの登録の誤りが、そのまま入口になる (管理 UI の付与操作と監査ログで補う)
      - 個人の Google と Workspace の両方で、ログインと email_verified の扱いを試験する
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`): Secure defaults and usable security: 利用者が既に持っているアカウントで入れるようにする
    - 採否: `applied`
    - 章固有の根拠: 指定したい利用者には、個人の Google の人と Workspace の人の両方がいる。b (Workspace 組織だけ) では組織外の人を招けず、指定した利用者だけが使え導入もできる、というやりたいことを満たせない。混在にして、ログインのために新しいアカウントを作らせない。
    - トレードオフ:
      - 2種類のアカウントの設定と確認が要る
- 確定内容 `qa-rm-r5-mcp-auth` (対応セル: mobile, tablet, desktop-windows, desktop-linux, desktop-macos)
  - 確定要件: 「b. workers-oauth-provider」 (正本: 本章「確定内容 (質疑録)」の `qa-rm-r5-mcp-auth`)
  - 設計解釈の記録経路: `dialogue`
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md#中核概念`): Bounded Context: 誰が使えるかの規則 (E7 許可リスト・E10 権限) を、この system の1つの文脈の唯一の正本にする
    - 採否: `applied`
    - 章固有の根拠: ドメインモデルでは、E7 と E10 が「誰が使えるか」の正本である。b なら、token を出すとき (認可) も MCP を呼ぶとき (3点の確認) も、同じ表を見られる。a (Access managed OAuth) では、同じ規則が Access の policy にも置かれ、2つの文脈が同じ概念を別々に持つ。管理 UI から変えるには API 連携が要り、片方だけ変わる食い違いが起きうる。
    - トレードオフ:
      - OAuth の client と grant (E13・E14) を、E7・E10 とは別に保存する
      - 上流 IdP の登録が要り、その設定を保守する
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`): Least privilege / deny by default: MCP の接続可否と管理 UI の付与・取消を、1つの許可リストから導く
    - 採否: `applied`
    - 章固有の根拠: b を選んだので、MCP の接続も管理 UI の付与と取消も、D1 の同じ許可リストを正本にできる。a (Access managed OAuth) では権限の正本が Zero Trust 側に移り、管理 UI の許可リストと二重になる。正本が2つあると、片方だけ取り消して他方が残る食い違いが起きる。b では許可リストに無い利用者に grant を出さない形を既定にできる。
    - トレードオフ:
      - OAuth 2.1 の認可サーバーの設定と library の更新を、自分で追い続ける
      - Google を IdP として登録し、その設定を保守する
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/secure-by-design.md#中核概念`): Secure defaults and usable security: 漏えいしたときの被害が小さい方式を、費用0で選ぶ
    - 採否: `applied`
    - 章固有の根拠: c (利用者ごとの固定 token) は最も単純だが、token が漏れると取り消すまで誰でも使え、被害が大きい。b は grant を取り消せて、KV には token を hash で持つ。費用は0USD で、無料枠の前提 (qa-premise-free-tier) を崩さない。a は 51人目から月7USD/人かかる。
    - トレードオフ:
      - Claude アプリ・Claude Code・Codex の custom connector が OAuth の流れで接続できるかを、端末ごとに試験する
      - 固定 token に比べ、初回の接続で OAuth の画面を通る手間が増える
- 資するゴール: G2, G3, G1

## 最新ドキュメント出典

| 対象 | バージョン | 公式発行元 | 出典URL | 取得 | 最新確認 |
|---|---|---|---|---|---|
| workers-oauth-provider | 1.3.0 | Cloudflare (github.com) | https://github.com/cloudflare/workers-oauth-provider/releases | 2026-11-24T13:03:05Z | 2026-11-25T13:36:21Z |
| cloudflare-access | 2026-11-05 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/cloudflare-one/access-controls/ai-controls/mcp-portals/ | 2026-11-24T13:03:32Z | 2026-11-24T13:04:29Z |
| mcp-authorization | 2026-07-28 | Model Context Protocol (modelcontextprotocol.io) | https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization | 2026-11-25T07:46:33Z | 2026-11-25T07:46:33Z |
| claude-code-plugin-marketplaces | 2.1.332 | Anthropic (code.claude.com) | https://code.claude.com/docs/en/plugin-marketplaces | 2026-11-25T07:40:37Z | 2026-11-25T07:40:51Z |
| claude-custom-connectors | 2026-11-12 | Anthropic (claude.com) | https://claude.com/docs/connectors/building/authentication | 2026-11-25T07:45:47Z | 2026-11-25T07:45:47Z |
| codex-plugins | 0.172.0 | OpenAI (learn.chatgpt.com) | https://learn.chatgpt.com/docs/enterprise/plugin-management | 2026-11-24T13:14:07Z | 2026-11-24T13:36:18Z |
| better-auth | 1.7.28 | Better Auth (better-auth.com) | https://www.better-auth.com/docs/guides/cloudflare | 2026-11-24T13:15:33Z | 2026-11-25T03:31:59Z |
