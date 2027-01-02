---
status: confirmed
category: frontend
aggregate: 確定
spec_cells: [frontend.web, frontend.mobile, frontend.tablet, frontend.desktop-windows, frontend.desktop-linux, frontend.desktop-macos]
serves_goals: [G2, G3, G1]
---

# フロントエンド (frontend)

- カテゴリ集約状態: **確定**
- 章確定マーカー: `status: confirmed`

## カテゴリ別収集状態

| プラットフォーム | 状態 | 根拠 |
|---|---|---|
| Web (web) | 確定 | 確定質疑: qa-rh-frontend-arch。裏付け質疑 (`qa_refs`): `qa-src-ui-kit-s10`, `qa-src-ui-kit-s11`, `qa-src-ui-kit-s12`, `qa-re-permission-form`, `qa-re-bulk-ops`, `qa-re-visual-devices`, `qa-rd-ip-top-bundle`, `qa-rh-platform-mapping`, `qa-rb-admin-ui-devices`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G2, G3 |
| モバイル (mobile) | 確定 | 確定質疑: qa-rh-frontend-arch。裏付け質疑 (`qa_refs`): `qa-src-ui-kit-s10`, `qa-src-ui-kit-s11`, `qa-src-ui-kit-s12`, `qa-re-permission-form`, `qa-re-bulk-ops`, `qa-re-visual-devices`, `qa-rd-ip-top-bundle`, `qa-rd-ip-small-screen`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ri-mobile-claude`, `qa-premise-paid-clients`, `qa-ro-mobile-tools`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| タブレット (tablet) | 確定 | 確定質疑: qa-rh-frontend-arch。裏付け質疑 (`qa_refs`): `qa-src-ui-kit-s10`, `qa-src-ui-kit-s11`, `qa-src-ui-kit-s12`, `qa-re-permission-form`, `qa-re-bulk-ops`, `qa-re-visual-devices`, `qa-rd-ip-top-bundle`, `qa-rd-ip-small-screen`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ri-mobile-claude`, `qa-premise-paid-clients`, `qa-ro-mobile-tools`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3 |
| デスクトップ (Windows) (desktop-windows) | 確定 | 確定質疑: qa-re-mcp-output。裏付け質疑 (`qa_refs`): `qa-rn-script-runtime`, `qa-ra-mcp-capabilities`, `qa-rj-codex-content`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1 |
| デスクトップ (Linux) (desktop-linux) | 確定 | 確定質疑: qa-re-mcp-output。裏付け質疑 (`qa_refs`): `qa-rn-script-runtime`, `qa-ra-mcp-capabilities`, `qa-rj-codex-content`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1 |
| デスクトップ (macOS) (desktop-macos) | 確定 | 確定質疑: qa-re-mcp-output。裏付け質疑 (`qa_refs`): `qa-rn-script-runtime`, `qa-ra-mcp-capabilities`, `qa-rj-codex-content`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-channel-separation`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1 |

## 上流指針 (doctrine anchors)

> 本章の設計判断が従う上流の正本 (1 concern 1 authority)。具体技術ではなく上流工程を導く規範であり、下位の技術選定は本節と矛盾してはならない。正本: `ref-system-design-knowledge/references/doctrine-anchor-registry.json`

| 設計 concern | 上流の正本 (authority) | 導く範囲 | 出典 | 最終確認 | 本章の確定セルへの反映 |
|---|---|---|---|---|---|
| presentation | Apple Human Interface Guidelines | 画面設計・操作フロー・情報階層・アクセシビリティの上流原則 | https://developer.apple.com/design/human-interface-guidelines | 2026-07-12 | presentation の指針を、画面の幅で形式を切り替える実装として適用した。PC の幅では格子の表、狭い幅では一覧から詳細へ進む形で、同じ権限の編集を出す (qa-re-permission-form c)。mobile と tablet はブラウザから管理 UI を使い、Claude のモバイルアプリからは custom connector で tool も含めて使う (qa-ro-mobile-tools a)。MCP の応答は要約を先に置き、次に呼ぶ tool を示す形に整える。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |
| application-architecture | Robert C. Martin — Clean Architecture | レイヤ境界・依存方向 (内向き)・ユースケース中心設計 | Clean Architecture (2017), the Dependency Rule | 2026-07-12 | SPA と API の境界で application-architecture を適用した。画面は static assets から assets-first で配り、run_worker_first は /api/*・/<plugin>/mcp・OAuth の path だけに絞る。画面は use case を持たず、API の結果を表示する外側の層にとどめる。稼働状況は usage_daily の1つの表だけを API から読み、監査ログを数える処理を画面側に持たない。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |

## 確定内容 (質疑録)

> 本章の各確定セルが何を根拠に確定したかの実体。`qa_ref` が主たる接地根拠、`qa_refs` がそれを支える裏付け質疑であり、いずれも qa_log (spec-state.json) の逐語である。ここに現れない主張は本章の確定内容ではない。

### Web (web)

- 資するゴール: G2, G3

#### 主たる接地根拠: `qa-rh-frontend-arch`

**問**

（Round H 画面の作り方）（Round H 画面の作り方）管理 UI のレンダリング方式と状態管理を、どの構成にしますか？
選択肢 (提示順): a) Vite+React の SPA — キットのレシピ B。Hono の API と同じ Worker に置き、React の state とキットの hooks を使う。static assets は無料で無制限。そのかわり、最初の表示は JS を待つ。run_worker_first の設定を誤ると OAuth の戻りが横取りされる / b) Next.js+OpenNext — サーバー描画で最初の表示が速い。そのかわり、画面ごとに Worker が動いて無料枠を MCP と分け合う。認可との同居の方法は未確認 / c) Hono で HTML を返す — build が1つで JS が少ない。そのかわり、画面ごとに無料枠を使う。キットの React hooks を使えず、一括操作などを自前で書く / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) Vite+React の SPA

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で H1 の案 (表) と H2〜H4 の比較表 (各案の利点と不利な点を対称に記載) を示した。H1 の選択肢は『a) この案で確定する / b) 一部を直してから確定 / 保留』の順、H2〜H4 は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。回答には自由記述 (Other) を含む (H2・H3)。frontend-arch の論点 (管理 UI のレンダリング方式と状態管理) を決める問。問の前に 3 案の比較表を示した: a) キット (aidd-agent-kit 1.11.0 cloudflare-secure-deploy) のレシピ B。Vite と React の SPA を Worker の static assets で配り、API は同じ Worker の Hono が受け、状態は React の state とキットの hooks (useDraft・useBulkSelection) で持ち、サーバーのデータは画面ごとに取り直す (利点: キットに『迷ったらレシピB』、1 Worker に収まる、static assets へのリクエストは無料で無制限 (出典: cloudflare-workers-static-assets) / 不利: 最初の表示は JS の読込みを待つ、SPA の fallback が OAuth の戻りを横取りしないよう run_worker_first に /api/*・MCP・認可の path を入れる必要がある (キットの既知の落とし穴))、b) レシピ A。Next.js と OpenNext でサーバー描画 (利点: 最初の表示が速い / 不利: 画面を開くたびに Worker が動き 10 万リクエスト/日と CPU 10 ms を MCP と分け合う、描画が 10 ms に収まるかと workers-oauth-provider と同じ入口に同居させる方法は出典に記載が無い (未確認))、c) Hono がサーバーで HTML を組み立てる (利点: build が 1 つで JS が少ない / 不利: b と同じく枠を使う、キットの React hooks を使えず一括操作などを自前で書く、キットのレシピ C は API のみ・軽量向け)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (Vite+React の SPA) を選んだ (AI の推奨と同じ選択)。 / 回答時刻: 2026-11-24T23:37:06Z)

#### 裏付け質疑: `qa-src-ui-kit-s10`

**問**

書面入力 system-spec/sources/feature-request.md §10 の UI の構築に使うキットの指定 は何か

**答**

UIは次のキットを使って構築するようにしておいてくださいね。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 利用者の書面入力 system-spec/sources/feature-request.md §10 を逐語で索引化 (AI 生成文を含まない)。 「次のキット」は利用者が本文の直後に所在を示した aidd-agent-kit 1.11.0 を指す (所在と同一性の観測は同ファイル header の §10〜§12 の項)。 / 回答時刻: 2026-11-24T12:56:15Z)

#### 裏付け質疑: `qa-src-ui-kit-s11`

**問**

書面入力 system-spec/sources/feature-request.md §11 の UI の構築に使うスキルの指定 は何か

**答**

キットの中にあるスキル、これらを使って構築するようにしておいてください。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 利用者の書面入力 system-spec/sources/feature-request.md §11 を逐語で索引化 (AI 生成文を含まない)。 「次のキット」は利用者が本文の直後に所在を示した aidd-agent-kit 1.11.0 を指す (所在と同一性の観測は同ファイル header の §10〜§12 の項)。 / 回答時刻: 2026-11-24T12:56:15Z)

#### 裏付け質疑: `qa-src-ui-kit-s12`

**問**

書面入力 system-spec/sources/feature-request.md §12 の UI の見た目を整える手段の指定 は何か

**答**

見た目はこれで整えてください。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: 利用者の書面入力 system-spec/sources/feature-request.md §12 を逐語で索引化 (AI 生成文を含まない)。 「次のキット」は利用者が本文の直後に所在を示した aidd-agent-kit 1.11.0 を指す (所在と同一性の観測は同ファイル header の §10〜§12 の項)。 / 回答時刻: 2026-11-24T12:56:15Z)

#### 裏付け質疑: `qa-re-permission-form`

**問**

（Round E 表示形式）権限画面は、どの表示形式で見せますか？（スマホとタブレットでも全機能を残すことは決定済み）
選択肢 (提示順): a) 格子の表で一望 — 行が利用者、列がプラグイン。一目で比べられ、その場で切り替えられる。その代わり、スマホでは縦横のスクロールが要り見づらい / b) 一覧から詳細へ — 利用者の一覧から1人ずつの詳細へ進む。狭い画面でも読みやすい。その代わり、全体を一望して比べられない / c) 画面の幅で切替 — PC は格子の表、狭い画面は一覧から詳細へ。幅ごとに両方の利点を取れる。その代わり、2つの表示を作り両方を確かめる必要がある / 保留 — 今は決めない。表示形式は未確定のまま残る / 自由記述 (Other)

**答**

c) 画面の幅で切替

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。information-priority の論点のうち、権限画面の情報密度と表現形式を決める問。原理カードの『形式の比較選定』に従い、格子の表・一覧から詳細・画面の幅で切替の 3 案を利点・不利な点を対称に書いた表で比べた。qa-rd-ip-small-screen (スマホ・タブレットでも全機能を残す) が決定済みであることを問に添えた。AI の推奨 (参考: c) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は c を選んだ。 / 回答時刻: 2026-11-24T22:01:38Z)

#### 裏付け質疑: `qa-re-bulk-ops`

**問**

（Round E 一括操作）管理 UI の権限画面（利用者11〜50人 × プラグイン23個、今後増える）では、複数件をまとめて操作できるようにしますか？
選択肢 (提示順): a) 付与も取消も一括 — 人の入れ替わりやプラグインの公開時に速い。その代わり誤操作の範囲が広く、確認と元に戻す手段が要る / b) 1件ずつだけ — 誤操作の範囲が小さく、作りが単純。その代わり、新しい利用者1人につき最大23回の操作が要る / c) 全取消だけ一括 — 退職など急ぎの全取消が1回で済み、付与の誤操作は小さいまま。その代わり、付与のときは1件ずつの操作が残る / 保留 — 今は決めない。一括操作の要否は未確定のまま残る / 自由記述 (Other)

**答**

a) 付与も取消も一括

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。context-of-use の完了条件のうち、複数件を扱う表現物 (管理 UI の権限画面) の比較・一括操作の要否を決める問。問の前に、data_volume として利用者 11〜50 人 (qa-rb-user-count) × プラグイン 23 個 (問の提示の直前に repo の plugins/ 配下を数えた実数) で最大約 1,150 件になり、量産で増えることを示し、3 案の利点・不利な点を対称に書いた表を示した。AI の推奨 (参考: a、推定に基づくと明記、確認画面と監査ログ qa-ra-audit-scope を前提とする) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T22:01:38Z)

#### 裏付け質疑: `qa-re-visual-devices`

**問**

（Round E 視覚装置）管理 UI では、色・アイコン・強調を何に使いますか？
選択肢 (提示順): a) 状態と重要度だけ — 付与済み・拒否・失敗などの状態と重要度だけに使い、必ず文字のラベルを添える。色だけに頼らない。その代わり、見た目は控えめになる / b) プラグインの見分けにも — a に加えて、プラグインごとの色やアイコンも使う。数が多くても見分けやすい。その代わり色が増え、状態を表す色と混同しやすい / c) キットの既定に従う — aidd-agent-kit 1.11.0 の既定のまま使い、作り込みが減る。その代わり、既定が今回の意味づけに合うかは未確認 / 保留 — 今は決めない。視覚装置の使い分けは未確定のまま残る / 自由記述 (Other)

**答**

c) キットの既定に従う

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。information-priority の論点のうち、視覚装置 (色・アイコン・強調) の使い分けを決める問。問の前に 3 案の利点・不利な点を対称に書いた表を示し、c はキット (aidd-agent-kit 1.11.0) の既定が今回の意味づけに合うかが未確認であることを書いた。AI の推奨 (参考: a、原理カードと WCAG 1.4.1 に沿う) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は c を選んだ (AI の推奨とは異なる選択)。キットの既定が色だけに意味を担わせていないか (WCAG 1.4.1) は、後続の設計で確かめる。 / 回答時刻: 2026-11-24T22:01:38Z)

#### 裏付け質疑: `qa-rd-ip-top-bundle`

**問**

（Round D 最上位の束）管理 UI の最初の画面で、最上位に置く情報の束はどれですか？
選択肢 (提示順): a) 権限 — 利用者×プラグインの付与と取消。取消の遅れという大きな損失を防げる。その代わり、日々見る稼働状況は下にくる / b) 稼働状況 — 呼び出し数・失敗・無料枠の残り。日々の確認が早い。その代わり、取消の操作まで1段深くなる / c) 公開状態 — プラグインごとのデプロイ状況と版。追加の作業がしやすい。その代わり、頻度の高い確認と急ぎの取消が下にくる / 保留 — 今は決めない。束の順位は未確定のまま残る / 自由記述 (Other)

**答**

a) 権限

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。information-priority の論点のうち、管理 UI の最初の画面での束の順位を決める問。問の前に、既存回答 (qa-ra-permission-unit・qa-rb-user-count・qa-rb-admin-ui-devices・qa-rc-ops-detection) から導いた 3 つの束 (権限・稼働状況・公開状態) を、使う頻度 (推定と明記) と失敗したときの損失で並べた表を示した。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。 / 回答時刻: 2026-11-24T15:00:32Z)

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

#### 裏付け質疑: `qa-rp-performance`

**問**

（Round P 速度）Round O の回答の記録を終えた後に、利用者が自発的に送った依頼。論点: タスクの実行 (MCP の呼び出し)・バックエンド (Worker)・データベース (D1) の速度を上げる方法が仕様に入っているか、無ければ整え直すこと
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

これ、タスクの実行とかその辺のバックエンド、データベースとか、この速度を速くする方法を反映させておいてほしいです。今のままだと速度、結構時間かかりそうな印象ですが、速度を最適化するための方法を整え直しているかってところを確認してください。それ以外の内容で問題がなければ、issueに上げずに全ての内容を実行していきたいなというふうに思っています。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。Round O の4問の記録の後に、利用者が自発的に送った依頼である。AI は選択肢も推奨も示していない。利用者は、速度を上げる方法を仕様に反映すること、いまの仕様では時間がかかりそうという印象を確かめること、それ以外に問題が無ければ issue に上げずに全てを実行することを述べた。AI はこれを、速度の設計の中身を AI に任せる指示と解釈した。AI が調べたところ、いまの仕様には速度の目標・計測・配置・索引・往復の回数の設計が無かった。そこで公式の資料 (cloudflare-d1・cloudflare-workers-limits・cloudflare-workers-placement・workers-oauth-provider。2026-11-25 取得) を根拠に、上限 (守る制約)・構造の予算 (試験の合否条件)・観測する指標 (規範ではない) の3層で設計し、関係する7章の適用記述を書き直した。設計の中身は agent-inference で、章の適用記述の basis に agent-inference と記す。利用者の決定は「速度の設計を仕様に入れること」と「問題が無ければ問わずに進めること」までで、個々の数値 (access token 12時間など) を利用者が選んだわけではない。 / 回答時刻: 2026-11-25T13:18:46Z)

### モバイル (mobile)

- 資するゴール: G1, G2, G3

#### 主たる接地根拠: `qa-rh-frontend-arch`

**問**

（Round H 画面の作り方）（Round H 画面の作り方）管理 UI のレンダリング方式と状態管理を、どの構成にしますか？
選択肢 (提示順): a) Vite+React の SPA — キットのレシピ B。Hono の API と同じ Worker に置き、React の state とキットの hooks を使う。static assets は無料で無制限。そのかわり、最初の表示は JS を待つ。run_worker_first の設定を誤ると OAuth の戻りが横取りされる / b) Next.js+OpenNext — サーバー描画で最初の表示が速い。そのかわり、画面ごとに Worker が動いて無料枠を MCP と分け合う。認可との同居の方法は未確認 / c) Hono で HTML を返す — build が1つで JS が少ない。そのかわり、画面ごとに無料枠を使う。キットの React hooks を使えず、一括操作などを自前で書く / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) Vite+React の SPA

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で H1 の案 (表) と H2〜H4 の比較表 (各案の利点と不利な点を対称に記載) を示した。H1 の選択肢は『a) この案で確定する / b) 一部を直してから確定 / 保留』の順、H2〜H4 は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。回答には自由記述 (Other) を含む (H2・H3)。frontend-arch の論点 (管理 UI のレンダリング方式と状態管理) を決める問。問の前に 3 案の比較表を示した: a) キット (aidd-agent-kit 1.11.0 cloudflare-secure-deploy) のレシピ B。Vite と React の SPA を Worker の static assets で配り、API は同じ Worker の Hono が受け、状態は React の state とキットの hooks (useDraft・useBulkSelection) で持ち、サーバーのデータは画面ごとに取り直す (利点: キットに『迷ったらレシピB』、1 Worker に収まる、static assets へのリクエストは無料で無制限 (出典: cloudflare-workers-static-assets) / 不利: 最初の表示は JS の読込みを待つ、SPA の fallback が OAuth の戻りを横取りしないよう run_worker_first に /api/*・MCP・認可の path を入れる必要がある (キットの既知の落とし穴))、b) レシピ A。Next.js と OpenNext でサーバー描画 (利点: 最初の表示が速い / 不利: 画面を開くたびに Worker が動き 10 万リクエスト/日と CPU 10 ms を MCP と分け合う、描画が 10 ms に収まるかと workers-oauth-provider と同じ入口に同居させる方法は出典に記載が無い (未確認))、c) Hono がサーバーで HTML を組み立てる (利点: build が 1 つで JS が少ない / 不利: b と同じく枠を使う、キットの React hooks を使えず一括操作などを自前で書く、キットのレシピ C は API のみ・軽量向け)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (Vite+React の SPA) を選んだ (AI の推奨と同じ選択)。 / 回答時刻: 2026-11-24T23:37:06Z)

- 裏付け質疑 `qa-src-ui-kit-s10` — 本章の上掲に既出

- 裏付け質疑 `qa-src-ui-kit-s11` — 本章の上掲に既出

- 裏付け質疑 `qa-src-ui-kit-s12` — 本章の上掲に既出

- 裏付け質疑 `qa-re-permission-form` — 本章の上掲に既出

- 裏付け質疑 `qa-re-bulk-ops` — 本章の上掲に既出

- 裏付け質疑 `qa-re-visual-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ip-top-bundle` — 本章の上掲に既出

#### 裏付け質疑: `qa-rd-ip-small-screen`

**問**

（Round D 小さい画面）スマホとタブレットの管理 UI では、どの機能を残しますか？
選択肢 (提示順): a) 全機能を残す — どの端末でも同じ操作ができる。その代わり、大きな表が読みにくく、作り込みが増える / b) 取消と状況確認 — 狭い画面向けの設計と誤操作が減る。その代わり、外出先では権限を付けられない / c) 端末で分ける — スマホは取消と状況確認、タブレットは PC と同じ。タブレットの広さを生かせる。その代わり、3種類の構成の保守と確認が要る / 保留 — 今は決めない。小さい画面で残すものは未確定のまま残る / 自由記述 (Other)

**答**

a) 全機能を残す

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。information-priority の論点のうち、スマホ・タブレットの管理 UI で何を残し何を落とすかを決める問 (qa-rb-admin-ui-devices で PC・スマホ・タブレットのすべてを対象にした回答を受けたもの)。問の前に、3 案の内容と利点・不利な点を対称に書いた表を示した。AI の推奨 (参考: b、推定に基づくと明記) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。MCP の tool の出力の扱い・情報の密度・視覚装置の使い分けは次の回で聞くと示した。 / 回答時刻: 2026-11-24T15:00:32Z)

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

#### 主たる接地根拠: `qa-rh-frontend-arch`

**問**

（Round H 画面の作り方）（Round H 画面の作り方）管理 UI のレンダリング方式と状態管理を、どの構成にしますか？
選択肢 (提示順): a) Vite+React の SPA — キットのレシピ B。Hono の API と同じ Worker に置き、React の state とキットの hooks を使う。static assets は無料で無制限。そのかわり、最初の表示は JS を待つ。run_worker_first の設定を誤ると OAuth の戻りが横取りされる / b) Next.js+OpenNext — サーバー描画で最初の表示が速い。そのかわり、画面ごとに Worker が動いて無料枠を MCP と分け合う。認可との同居の方法は未確認 / c) Hono で HTML を返す — build が1つで JS が少ない。そのかわり、画面ごとに無料枠を使う。キットの React hooks を使えず、一括操作などを自前で書く / 保留 — いまは決めず、あとで決める / 自由記述 (Other)

**答**

a) Vite+React の SPA

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で H1 の案 (表) と H2〜H4 の比較表 (各案の利点と不利な点を対称に記載) を示した。H1 の選択肢は『a) この案で確定する / b) 一部を直してから確定 / 保留』の順、H2〜H4 は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。回答には自由記述 (Other) を含む (H2・H3)。frontend-arch の論点 (管理 UI のレンダリング方式と状態管理) を決める問。問の前に 3 案の比較表を示した: a) キット (aidd-agent-kit 1.11.0 cloudflare-secure-deploy) のレシピ B。Vite と React の SPA を Worker の static assets で配り、API は同じ Worker の Hono が受け、状態は React の state とキットの hooks (useDraft・useBulkSelection) で持ち、サーバーのデータは画面ごとに取り直す (利点: キットに『迷ったらレシピB』、1 Worker に収まる、static assets へのリクエストは無料で無制限 (出典: cloudflare-workers-static-assets) / 不利: 最初の表示は JS の読込みを待つ、SPA の fallback が OAuth の戻りを横取りしないよう run_worker_first に /api/*・MCP・認可の path を入れる必要がある (キットの既知の落とし穴))、b) レシピ A。Next.js と OpenNext でサーバー描画 (利点: 最初の表示が速い / 不利: 画面を開くたびに Worker が動き 10 万リクエスト/日と CPU 10 ms を MCP と分け合う、描画が 10 ms に収まるかと workers-oauth-provider と同じ入口に同居させる方法は出典に記載が無い (未確認))、c) Hono がサーバーで HTML を組み立てる (利点: build が 1 つで JS が少ない / 不利: b と同じく枠を使う、キットの React hooks を使えず一括操作などを自前で書く、キットのレシピ C は API のみ・軽量向け)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a (Vite+React の SPA) を選んだ (AI の推奨と同じ選択)。 / 回答時刻: 2026-11-24T23:37:06Z)

- 裏付け質疑 `qa-src-ui-kit-s10` — 本章の上掲に既出

- 裏付け質疑 `qa-src-ui-kit-s11` — 本章の上掲に既出

- 裏付け質疑 `qa-src-ui-kit-s12` — 本章の上掲に既出

- 裏付け質疑 `qa-re-permission-form` — 本章の上掲に既出

- 裏付け質疑 `qa-re-bulk-ops` — 本章の上掲に既出

- 裏付け質疑 `qa-re-visual-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ip-top-bundle` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ip-small-screen` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-admin-ui-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-mobile-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ri-mobile-claude` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-mobile-tools` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Windows) (desktop-windows)

- 資するゴール: G1

#### 主たる接地根拠: `qa-re-mcp-output`

**問**

（Round E MCPの出力）MCP tool が返す出力は、どこまで人が読む前提で整えますか？（MCP の出力はまず Claude Code／Codex が読み、そのあと人に伝わります）
選択肢 (提示順): a) 全出力を機械消費扱い — 網羅性と安定性を保ち、本文を原文のまま返す。その代わり、拒否やエラーの理由と次の手順を利用者が自分で調べることになる / b) 拒否とエラーだけ整える — 正常系は原文のまま返し、拒否とエラーには理由と次の手順を文で添える。その代わり、その文面を設計し試験する必要がある / c) 全出力を整える — どの出力も読みやすくそろう。その代わり、本文を加工するため原文との突合試験が増え、プラグインの内容とずれるおそれがある / 保留 — 今は決めない。MCP の出力の方針は未確定のまま残る / 自由記述 (Other)

**答**

c) 全出力を整える

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。information-priority の論点のうち、MCP tool の出力という表現物を情報設計の対象にするか (原理カード information-design.md の非適用条件「機械が消費する成果物」に当たるか) を決める問。問の前に、MCP の出力はまず Claude Code／Codex が読み、そのあと人に伝わることを示し、3 案の内容と利点・不利な点を対称に書いた表を示した。AI の推奨 (参考: b) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は c を選んだ (AI の推奨とは異なる選択)。c の不利な点として示した『本文を加工するため原文との突合試験が増え、プラグインの内容とずれるおそれ』は、後続の設計で突合の方法を決める。 / 回答時刻: 2026-11-24T22:01:38Z)

#### 裏付け質疑: `qa-rn-script-runtime`

**問**

（Round N script の実行場所）プラグインの script をどこで動かすかの決定記録（dec-script-runtime）を、どれにそろえますか？
選択肢 (提示順): a) 手元の同梱 server — 手元の同梱 server が実行し、Worker は権限の確認と監査だけを行う（Round H・I の回答と一致）。利点: CPU 10ms・subprocess・ファイル書込みの制約を受けない / 不利: 利用者の PC に Node・Python と server が要り、オフラインでは動かない。手元のファイルを直接実行する使い方は止められない / b) Worker で実行 — 今の決定記録（opt-b: TS にそろえ Worker 1 つで動かす）のまま。利点: 手元に実行環境が要らず、全実行が Worker の確認の内側 / 不利: CPU 10ms・subprocess 不可・ファイル書込み不可で、手元のファイルを扱う script（subprocess 93・書込 168・git 17 本）が動かず、Round H・I の回答と食い違う / 保留 — いまは決めず、CPU 時間の実測や別の案を検討してから決める。記録の食い違いは残る / 自由記述 (Other)

**答**

b) Worker で実行

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N。4問を1回で提示、2026-11-25T12:12:06Z)。利用者の依頼「MCPとして使えるっていうところを大前提で、仕様の見直しを行ってほしい」を受け、問の前の本文で、MCP を大前提に読み直した4つの問題点 (1. 権限を取り消しても、手元に入れたプラグインでは機能が止まらない / 2. dec-script-runtime の記録 (opt-b: Worker で実行) が qa-rh-heavy-script・qa-ri-local-exec (手元の同梱 server で実行) と食い違う / 3. Worker は推論しないという課金の原則が仕様に無い / 4. 無料枠の設計条件 (OAuth token の TTL・stateless な createMcpHandler・run_worker_first) が抜けている。4 は問にせず根拠付きで足すと示した) を示した。手元の範囲と本文の置き場所は、各案の利点と不利な点を対称に書いた比較表を示し、script の実行場所と推論の扱いは、選択肢の説明に利点と不利な点を対称に書いた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: 手元の範囲 b、本文の置き場所 a、script の実行場所 a、推論の扱い a) は、比較の後の別の段で示した。利用者は b (Worker で実行) を選んだ (AI の推奨 a とは異なる)。qa-rn-channel-separation と合わせ、MCP の経路の script は Worker で実行し、プラグインの経路の script は今どおり手元で実行すると解釈した。選択肢の説明で示した不利な点 (CPU 10ms・subprocess 不可・ファイル書込み不可のため、手元のファイルを扱う script は Worker では動かない) は残るので、MCP の経路でのその扱いを続く問で確かめる。qa-rh-heavy-script・qa-ri-local-exec は経路が1つの前提での回答で、経路を切り離した後の扱いも続く問で確かめる。 / 回答時刻: 2026-11-25T12:16:04Z)

#### 裏付け質疑: `qa-ra-mcp-capabilities`

**問**

（Round A MCP機能）プラグインごとの MCP server は、skill の内容をどの MCP 機能の形で提供しますか？
選択肢 (提示順): a) 汎用 tools だけ — list_skills / get_skill / get_reference。両クライアントで同じ。呼び出し回数は増える / b) a＋prompts/resources — Claude Code では slash command や @ で直接呼べる。Codex の文書には記載が無い / c) skill ごとの tool — 選びやすく1回で届きやすい。skill を足すたびに tool と認可の箇所が増える / 保留 — 今は決めず、後で決める / 自由記述 (Other)

**答**

b) a＋prompts/resources

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。R5 の decision (dec-mcp-capabilities) として、比較の後の別の段で AI 推奨 (a) を「参考」として示した。利用者は b を選んだ。AI 推奨とは異なる選択。 / 回答時刻: 2026-11-24T14:05:19Z)

#### 裏付け質疑: `qa-rj-codex-content`

**問**

（Round J Codexの内容）J2: Codex の MCP の文書には tools の記載しかありません（prompts・resources の記載は無い）。Codex で「読む内容」をどう出しますか？
選択肢 (提示順): a) tool でも出す — 利点: 文書に記載のある tools の形で Codex でも使える見込み / 不利: 同じ内容を 2 つの形で出し試験も 2 通り、tool の数が増える / b) 試験で確かめる — 利点: 出し方が 1 つで済む / 不利: Codex で使えないと分かった時点で設計を戻す / c) skill で配る — 利点: Codex の plugin は Skills を束ねられ配布の仕組みを流用できる / 不利: Codex では MCP でなく skill で要件を満たすことになり、Claude 側と形が分かれる / 保留 — いまは決めず、後で決める / 自由記述 (Other)

**答**

b) 試験で確かめる

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。問の前に本文で J1〜J4 の比較表 (各案の利点と不利な点を対称に記載) と、取得済みの出典から分かる前提 (J2: Codex の MCP の文書に記載されている機能は tools だけで prompts・resources の記載は無い: codex-mcp / J3: Time Travel の復元は database をその場で上書きし、監査ログも同じ database にあるので一緒に巻き戻る: cloudflare-d1 / J4: D1 は日次上限に達するとその日はクエリできない: cloudflare-d1) を示した。選択肢は案の記号順に並べ最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で示した。target-platforms / api-contract の論点のうち、Round I の I2 (qa-ri-mobile-claude: Worker には読む内容 (prompts・resources) と管理 UI を置く) を Codex でどう満たすかを決める問。前提として、Codex の MCP の文書に記載されている機能は tools だけで prompts・resources の記載は無いこと (出典: codex-mcp) を示した。3 案の比較表を示した: a) prompts・resources と同じ内容を読むだけの tool としても出す (利点: 文書に記載のある tools の形なので Codex でも使えると見込める / 不利: 同じ内容を 2 つの形で出すので試験も 2 通り要り、tool の数も増える)、b) prompts・resources だけで出し、Codex で使えるかは試験で確かめ、使えなければその時に決め直す (利点: 出し方が 1 つで済む / 不利: 使えないと分かった時点で設計を戻すことになる)、c) Codex には plugin の skill として同じ内容を配り、MCP では prompts・resources だけを出す (利点: Codex の plugin は Skills を束ねられ (出典: codex-plugins)、配布の仕組み (dec-plugin-distribution) もそのまま使える / 不利: qa-premise-all-features-mcp を Codex では skill で満たすことになり Claude 側と形が分かれる)。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は b (試験で確かめる) を選んだ (AI の推奨とは異なる選択)。読む内容は Codex でも MCP の prompts・resources だけで出す。Codex で prompts・resources を使えるかを試験の項目として残し、使えないと分かった場合は R4-reopen でこの問を利用者に確認し直す。 / 回答時刻: 2026-11-24T23:59:57Z)

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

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

#### 裏付け質疑: `qa-rn-channel-separation`

**問**

（Round N 経路の切り離し）Round N の問「手元の範囲」(qa-rn-local-scope) の回答で利用者が問い返した「認識の齟齬ってないですか？」について、AI が解釈を返す前に利用者が送った補足。論点: プラグインの経路と MCP の経路の関係 (それぞれ誰が使えるか・仕組みを切り離すか・repo を分けるか)
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

MCPは、このMCPにログインしている方だけが使えるという認識でOKです。同じような仕組みをプラグインの方で、プラグインをインストールしている方が使えるという形で、もうシステム自体は別に切り離すという認識でOKです。

ただし、リポジトリの方には、同じリポジトリでして、同じプラグインを使いたいからですという認識でOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。AI が qa-rn-local-scope の回答への解釈を返す前 (同じ turn で記録の形を確かめている間) に、利用者が自発的に送った補足である。AI は選択肢も推奨も示していない。利用者は、MCP はログインした人だけが使う、プラグインはインストールした人が使う、2つの仕組みは切り離す、ただし同じプラグインを使いたいので repo は同じにする、と確かめた。AI はこれを qa-rn-local-scope の問い返しへの利用者自身の答えと解釈し、認識の齟齬は無いと利用者へ返した。 / 回答時刻: 2026-11-25T12:18:50Z)

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Linux) (desktop-linux)

- 資するゴール: G1

#### 主たる接地根拠: `qa-re-mcp-output`

**問**

（Round E MCPの出力）MCP tool が返す出力は、どこまで人が読む前提で整えますか？（MCP の出力はまず Claude Code／Codex が読み、そのあと人に伝わります）
選択肢 (提示順): a) 全出力を機械消費扱い — 網羅性と安定性を保ち、本文を原文のまま返す。その代わり、拒否やエラーの理由と次の手順を利用者が自分で調べることになる / b) 拒否とエラーだけ整える — 正常系は原文のまま返し、拒否とエラーには理由と次の手順を文で添える。その代わり、その文面を設計し試験する必要がある / c) 全出力を整える — どの出力も読みやすくそろう。その代わり、本文を加工するため原文との突合試験が増え、プラグインの内容とずれるおそれがある / 保留 — 今は決めない。MCP の出力の方針は未確定のまま残る / 自由記述 (Other)

**答**

c) 全出力を整える

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。information-priority の論点のうち、MCP tool の出力という表現物を情報設計の対象にするか (原理カード information-design.md の非適用条件「機械が消費する成果物」に当たるか) を決める問。問の前に、MCP の出力はまず Claude Code／Codex が読み、そのあと人に伝わることを示し、3 案の内容と利点・不利な点を対称に書いた表を示した。AI の推奨 (参考: b) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は c を選んだ (AI の推奨とは異なる選択)。c の不利な点として示した『本文を加工するため原文との突合試験が増え、プラグインの内容とずれるおそれ』は、後続の設計で突合の方法を決める。 / 回答時刻: 2026-11-24T22:01:38Z)

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-ra-mcp-capabilities` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-codex-content` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (macOS) (desktop-macos)

- 資するゴール: G1

#### 主たる接地根拠: `qa-re-mcp-output`

**問**

（Round E MCPの出力）MCP tool が返す出力は、どこまで人が読む前提で整えますか？（MCP の出力はまず Claude Code／Codex が読み、そのあと人に伝わります）
選択肢 (提示順): a) 全出力を機械消費扱い — 網羅性と安定性を保ち、本文を原文のまま返す。その代わり、拒否やエラーの理由と次の手順を利用者が自分で調べることになる / b) 拒否とエラーだけ整える — 正常系は原文のまま返し、拒否とエラーには理由と次の手順を文で添える。その代わり、その文面を設計し試験する必要がある / c) 全出力を整える — どの出力も読みやすくそろう。その代わり、本文を加工するため原文との突合試験が増え、プラグインの内容とずれるおそれがある / 保留 — 今は決めない。MCP の出力の方針は未確定のまま残る / 自由記述 (Other)

**答**

c) 全出力を整える

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。information-priority の論点のうち、MCP tool の出力という表現物を情報設計の対象にするか (原理カード information-design.md の非適用条件「機械が消費する成果物」に当たるか) を決める問。問の前に、MCP の出力はまず Claude Code／Codex が読み、そのあと人に伝わることを示し、3 案の内容と利点・不利な点を対称に書いた表を示した。AI の推奨 (参考: b) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は c を選んだ (AI の推奨とは異なる選択)。c の不利な点として示した『本文を加工するため原文との突合試験が増え、プラグインの内容とずれるおそれ』は、後続の設計で突合の方法を決める。 / 回答時刻: 2026-11-24T22:01:38Z)

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-ra-mcp-capabilities` — 本章の上掲に既出

- 裏付け質疑 `qa-rj-codex-content` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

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

主たる qa_ref は、web・mobile・tablet が qa-rh-frontend-arch (Vite+React の SPA)、desktop-* の3セルが qa-re-mcp-output。Clean Architecture と Information Design の原則を、この章では次のとおり採否した。
- SPA と API の境界を採る: 管理 UI は、Vite+React の SPA を Worker の static assets から配る。データは同じ Worker の Hono API から取る。trade-off は2つ。JS を読み込むまで最初の表示を待つこと。run_worker_first の設定を誤ると、OAuth の戻りが横取りされること。Next.js+OpenNext は、画面ごとに Worker が動いて無料枠を MCP と分け合うため採らなかった。
- 表示の速さ (qa-rp-performance): 静的ファイルは assets-first で利用者の近くから返し、Worker を通さない。run_worker_first は /api/*・/<plugin>/mcp・OAuth の path だけにする。稼働状況の画面は usage_daily の表だけを読み、監査ログ全体を数えない。一覧は件数を絞って返す。最初の表示の時間 (LCP) は測ってから見直す目安で、目標値にはしない。
- 画面は判定を持たない: 権限の可否や公開状態などの業務の値は API 側で導き、画面は表示と入力だけを担う (agent-inference)。Dependency Rule を画面にも当てはめた形。
- 幅による形式の切替 (qa-re-permission-form c) は、component の側で行う。PC・スマホ・タブレットのブラウザで、同じ機能を出す (qa-rb-admin-ui-devices c)。
- 情報の順位: 最上位に権限を置く順位 (qa-rd-ip-top-bundle a) を、画面の構成にそのまま写す。
- 視覚体系は、キットの既定 (qa-re-visual-devices c) とキットの React hooks を使い、独自には作らない。
- desktop-* の3セル: 管理 UI は出さない。MCP の出力を整える処理 (qa-re-mcp-output c) は、use case の外側の adapter に置く。応答は要約を先に置き、次に呼ぶ tool を示して、往復の回数を減らす。
- 再評価の条件: 最初の表示の遅さが運用の妨げになったとき。

- (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない) / 記録時刻: 2026-11-25T13:51:34Z)

### Clean Architecture — deep knowledge card

- 出典カード: `ref-system-design-knowledge/references/clean-architecture.md`

#### 目的

変化しやすいUI、DB、framework、外部サービスから、長く保持したい業務ルールとuse caseを隔離し、技術交換やテストを目的達成の阻害要因にしない。

#### 解決する問題

- 業務ルールがcontroller/ORM/UI lifecycleへ埋まり、単体で検証できない。
- 外部技術変更が内側のuse caseまで波及し、置換費用を予測できない。
- 入出力形式やvendor型が境界を越え、責務と所有者が曖昧になる。

#### 適用条件

- business ruleが外部I/Oより長寿命で、UI/DB/providerの変更可能性がある。
- 複数delivery channelや外部integrationから同じuse caseを再利用する。
- 重要なpolicyを高速・決定論的にテストする価値が、境界導入費を上回る。

#### 非適用条件

- 寿命の短い検証用prototypeで、交換可能性より学習速度が明確に優先される。
- domain ruleがほぼ無い単純変換scriptで、port/adapterが実質的な抽象を生まない。
- 外部製品そのものがsystemの目的で、抽象化すると必要機能が失われる。ただしsecurity/audit boundaryは別途必要。

#### トレードオフ・失敗モード

- 境界、DTO、mapping、dependency injectionの量が増え、小規模systemでは認知負荷が先行する。
- 「4層を作ること」が目的化すると、変化軸のないinterfaceやpass-through use caseが増える。
- domain modelを万能化してdelivery固有の制約を隠すと、現実のlatency/transaction/error semanticsを見失う。
- portを外側が定義したりinner layerがORM型を返したりすると、名前だけcleanな依存逆転になる。

#### goalへの寄与

- `essential_purpose`に直結するpolicyを外部詳細から守り、goal達成ロジックの検証を速くする。
- 制約に「vendor lock-in低減」「複数platform」「高い変更頻度」がある場合、変更範囲と移行riskを局所化する。
- 適用判断は「何層あるか」でなく、守るgoal、予想される変更、boundary testで観測する。

---

### Information Design (表現物の情報設計) — deep knowledge card

- 出典カード: `ref-system-design-knowledge/references/information-design.md`

#### 目的

保持しているデータを、受け手が**その利用文脈で最短の認知コストで目的を達成できる形**へ翻訳する。「見た目を良くする」ことではなく、情報の意味的な順序付け・取捨選択・加工を設計判断として明示し、視覚表現をその写像として導出できる状態にする。

#### 解決する問題

- 保存形式 (DB の値・API のフィールド) をそのまま表示形式として採用し、受け手が頭の中で変換させられる (生年月日を見せて年齢を計算させる、絶対日時を見せて「何日前か」を計算させる)。
- 全要素が同じ大きさ・同じ濃度で並び、どこから見ればよいか分からない (強弱の欠如)。
- ラベル・罫線・説明文など「無くても伝わる要素」が削られず、本体の情報を圧迫する。
- 最初に一つの形式 (表・リスト・箇条書き・JSON ダンプ) を作ってしまい、他の形式との比較機会が失われる (早期形式固定)。
- 装飾が「今風に見せる」ために使われ、操作可能性・状態・重要度といった意味を運んでいない。
- 情報の物理的な近さがグループの意味と一致せず、無関係な要素が隣接して誤読を生む。
- 「設計」と「デザイン」を別工程・別担当に分割し、前工程の出力が後工程の到達可能な品質の上限を決めてしまう。

#### 適用条件

- 人間が読む表現物を生成・レビューするとき (UI 画面、report、slide、ダッシュボード、CLI 出力、通知、エラーメッセージ、仕様書)。
- 出せる情報量が受け手の一度に処理できる量を上回り、取捨選択が避けられないとき。
- 受け手と利用文脈が一つに定まる、または文脈ごとに別表現を作る余地があるとき。
- 新規作成だけでなく、情報は揃っているのに発見・理解・操作へ時間がかかる既存の表現物を改善するとき。
- design token や既存 component がある場合も、component を当てはめる前に情報構造と意味関係を確定するとき。

#### 非適用条件

- 機械が消費する成果物 (JSON/DB スキーマ/ログの構造化フィールド) — ここでは網羅性・安定性・後方互換が優先し、削減や加工はむしろ有害。
- 監査・法定表示・原本性が要件で、**元の値をそのまま**提示する義務があるとき (加工は併記に留める)。その情報は削除仮説に含めず、可読性は順序・グループ・段階開示・代替表現で改善する。
- 習熟した専任者が長時間・大量に操作する高密度業務画面。一覧性と一括操作の効率が学習容易性より重い場合、表形式・高密度・等価表示が正解になりうる (Nielsen のユーザビリティ 5 指標のうち efficiency を優先する状況)。
- 探索的な使い捨て成果物で、寿命が短く投資が回収できないとき。
- 表現パターンの候補に一次資料・適用条件・検証可能性がまだ無い段階 — 推奨 pattern へ昇格させず探索候補に留める。

#### トレードオフ・失敗モード

- **学習容易性 ⇄ 効率性**: 情報を削って強弱を付けるほど初見は分かりやすくなるが、熟練者の一覧性・一括操作は落ちる。どちらを取るかは context of use が決めるのであって、原則が決めるのではない。
- **加工 ⇄ 検証コスト**: 表示値を加工するほど元データとの突合テストが増える。加工の各件に「どの task を助けるか」を書けないなら加工しない。
- 優先順位付けを飛ばしたまま視覚変数だけ調整し、「なんとなく今風」だが読み順が崩れた表現物を作る (最頻の失敗)。
- 削減を進めすぎて、文脈を持たない受け手が識別できなくなる (会員 No. のラベルまで落とす等)。削減の停止条件は「ラベルなしで受け手が識別できるか」。
- 「シンプルにする」を目的化し、必要な状態表示・エラー理由・可逆性の手がかりまで削る。
- 原則を checklist 化して機械適用し、非適用条件 (高密度業務画面・監査表示) に当てはめて品質を落とす。
- 強弱を色だけで表現し、色覚特性・モノクロ印刷・低コントラスト環境で情報が消える。
- ラベル削除を美観ルールとして適用し、フォームの見えるラベル・accessible name・項目間の意味関係・翻訳時の明確さを失う。
- 余白を増やせば読みやすいと決めつけ、大量反復操作のスクロール量と視線移動を増やす。逆に区切り線を増やし、すべての境界を同じ強さにする。
- アイコンだけで操作を表し、文化差・学習差・拡大表示・支援技術で意味が伝わらない。画像の強調が主情報を押し下げ、代替テキストや読込失敗時の情報を欠く。
- 相対時刻や短縮識別子を便利な表示として固定し、監査・同名識別・タイムゾーン境界・期限直前で正確値へ到達できなくする。
- 表示加工を業務値の導出まで広げ、複数 client で結果がずれる。
- 固定上限を「ベストプラクティス」として全表現物へ転用し、実データの長文・多言語・拡大表示・将来の pattern を排除する。
- 情報設計の結論を完成画像か実装コードだけに残し、pattern 選定・削除仮説・正確値への導線・検証結果を次の変更で再利用できない。

#### goalへの寄与

- 要件定義段階で「この表現物の受け手・task・優先順位」を宣言させることで、実装後の主観的な「なんかダサい」を**設計判断への差し戻し**に変換できる (レビューが好みの表明でなくなる)。
- 順位・グループ・削除理由・加工理由が構造化データとして残るため、生成 AI・人間のどちらが作っても同じ根拠で検証できる。決定論ゲート (`../../../scripts/validate-information-priority.py`) が手順の順序制約 (装飾より前に順位が確定していること) を機械検査する。
- 成果は「見た目の評価」ではなく outcome で測る: 目的達成までの操作数・初見での到達率・誤操作率・問い合わせ件数。装飾の量では測らない。task completion・time-to-find/first-action・取消/回復・検索/絞込/展開の利用も観測し、単一の平均値で確定せず文脈プロファイル別の差・観察/インタビュー・アクセシビリティ確認を併用して pattern と削除仮説を更新する。クリック数だけを価値と読み替えず、計測のために個人情報を過剰収集しない。

---

### 確定判断ごとの原則採否

- 確定内容 `qa-rh-frontend-arch` (対応セル: web, mobile, tablet)
  - 確定要件: 「a) Vite+React の SPA」 (正本: 本章「確定内容 (質疑録)」の `qa-rh-frontend-arch`)
  - 設計解釈の記録経路: `legacy_backfill` (`set-qa-design-applications`)
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/clean-architecture.md#中核概念`): Dependency Rule: 画面は表示と入力だけを担い、業務の値は API 側で導く
    - 採否: `applied`
    - 章固有の根拠: Vite+React の SPA は、権限の可否や公開状態を自分で判定せず、同じ Worker の Hono API から受け取って表示する。SPA と API の境界が、この依存の向きを分ける。
    - トレードオフ:
      - 画面に要る値ごとに、API を用意する手間が増える
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念`): 制約を非機能要件として先に書く: 画面の配信で Worker の無料枠を使わない構成を選ぶ
    - 採否: `applied`
    - 章固有の根拠: SPA は Worker の static assets から配る。static assets は無料で、画面の配信で Worker の実行枠を使わない。b (Next.js+OpenNext) は画面ごとに Worker が動き、無料枠を MCP と分け合う。c (Hono で HTML を返す) も画面ごとに無料枠を使う。
    - トレードオフ:
      - 最初の表示は、JS を読み込むまで待つ
      - run_worker_first の設定を誤ると、OAuth の戻りが横取りされる
- 確定内容 `qa-re-mcp-output` (対応セル: desktop-windows, desktop-linux, desktop-macos)
  - 確定要件: 「c) 全出力を整える」 (正本: 本章「確定内容 (質疑録)」の `qa-re-mcp-output`)
  - 設計解釈の記録経路: `legacy_backfill` (`set-qa-design-applications`)
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/clean-architecture.md#中核概念`): Ports and Adapters / DIP: 出力を整える処理を、use case の外側の adapter に置く
    - 採否: `applied`
    - 章固有の根拠: 3点確認などの判定は use case が担い、人に向けて整える処理は外側の adapter に置く。文面を変えても判定の処理に手を入れずに済む。
    - トレードオフ:
      - use case の出力と、adapter を通った後の出力の両方を試験する
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/api-design-patterns.md#中核概念`): Error model: 拒否とエラーにも理由と次の手順を添え、全 tool で同じ形にそろえる
    - 採否: `applied`
    - 章固有の根拠: 正常系だけでなく、権限が無いときの拒否と、処理の失敗にも、理由と次の手順を文で返す。どのプラグインの tool でも同じ形にする。
    - トレードオフ:
      - 拒否とエラーの文面を設計し、試験する必要がある
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/information-design.md#非適用条件`): 加工 (人が読む形に整える) を、非適用条件の側にある MCP の出力へあえて適用する
    - 採否: `applied`
    - 章固有の根拠: MCP の出力はまず Claude Code と Codex が読むので、カードの非適用条件「機械が消費する成果物では、削減や加工はむしろ有害」に当たりうる。それでも利用者は、正常系も拒否もエラーも整える c を選んだ。a では、拒否やエラーの理由と次の手順を、利用者が自分で調べることになる。
    - トレードオフ:
      - 本文を加工するので、原文との突合試験が増える
      - 整えた文面が、プラグインの内容とずれるおそれがある
- 資するゴール: G2, G3, G1

## 最新ドキュメント出典

| 対象 | バージョン | 公式発行元 | 出典URL | 取得 | 最新確認 |
|---|---|---|---|---|---|
| cloudflare-workers-static-assets | 2026-11-12 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/static-assets/ | 2026-11-24T13:06:48Z | 2026-11-24T13:07:02Z |
| vite | 8.3.8 | Vite (vite.dev) | https://vite.dev/guide/ | 2026-11-24T13:15:13Z | 2026-11-24T13:15:13Z |
| claude-code-setup | 2.1.332 | Anthropic (code.claude.com) | https://code.claude.com/docs/en/setup | 2026-11-25T07:41:02Z | 2026-11-25T07:41:02Z |
| codex-cli-install | 0.172.0 | OpenAI (github.com) | https://github.com/openai/codex | 2026-11-24T14:43:44Z | 2026-11-24T14:46:08Z |
