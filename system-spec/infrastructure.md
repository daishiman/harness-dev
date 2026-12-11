---
status: confirmed
category: infrastructure
aggregate: 確定
spec_cells: [infrastructure.web, infrastructure.mobile, infrastructure.tablet, infrastructure.desktop-windows, infrastructure.desktop-linux, infrastructure.desktop-macos]
serves_goals: [G2, G3, G4, G1]
---

# インフラ (infrastructure)

- カテゴリ集約状態: **確定**
- 章確定マーカー: `status: confirmed`

## カテゴリ別収集状態

| プラットフォーム | 状態 | 根拠 |
|---|---|---|
| Web (web) | 確定 | 確定質疑: qa-rm-r5-worker-topology。裏付け質疑 (`qa_refs`): `qa-premise-free-tier`, `qa-rc2-deploy-pipeline`, `qa-rb-user-count`, `qa-rc2-script-language`, `qa-rd-ts-scope`, `qa-ro-heavy-script`, `qa-rh-platform-mapping`, `qa-rb-admin-ui-devices`, `qa-r5-worker-topology`, `qa-rm-r5-plugin-distribution`, `qa-rn-script-runtime`, `qa-rn2-local-file-script`, `qa-rn-inference`, `qa-rn-channel-separation`, `qa-rn-body-location`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G2, G3, G4 |
| モバイル (mobile) | 確定 | 確定質疑: qa-rm-r5-worker-topology。裏付け質疑 (`qa_refs`): `qa-premise-free-tier`, `qa-rc2-deploy-pipeline`, `qa-rb-user-count`, `qa-rc2-script-language`, `qa-rd-ts-scope`, `qa-ro-heavy-script`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-r5-worker-topology`, `qa-rm-r5-plugin-distribution`, `qa-rn-script-runtime`, `qa-rn2-local-file-script`, `qa-rn-inference`, `qa-rn-channel-separation`, `qa-rn-body-location`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3, G4 |
| タブレット (tablet) | 確定 | 確定質疑: qa-rm-r5-worker-topology。裏付け質疑 (`qa_refs`): `qa-premise-free-tier`, `qa-rc2-deploy-pipeline`, `qa-rb-user-count`, `qa-rc2-script-language`, `qa-rd-ts-scope`, `qa-ro-heavy-script`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-rb-admin-ui-devices`, `qa-rh-mobile-scope`, `qa-ro-mobile-tools`, `qa-premise-paid-clients`, `qa-r5-worker-topology`, `qa-rm-r5-plugin-distribution`, `qa-rn-script-runtime`, `qa-rn2-local-file-script`, `qa-rn-inference`, `qa-rn-channel-separation`, `qa-rn-body-location`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G3, G4 |
| デスクトップ (Windows) (desktop-windows) | 確定 | 確定質疑: qa-rm-r5-worker-topology。裏付け質疑 (`qa_refs`): `qa-premise-free-tier`, `qa-rc2-deploy-pipeline`, `qa-rb-user-count`, `qa-rc2-script-language`, `qa-rd-ts-scope`, `qa-ro-heavy-script`, `qa-rn-script-runtime`, `qa-rc3-local-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-worker-topology`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-inference`, `qa-rn-channel-separation`, `qa-rn-body-location`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G4 |
| デスクトップ (Linux) (desktop-linux) | 確定 | 確定質疑: qa-rm-r5-worker-topology。裏付け質疑 (`qa_refs`): `qa-premise-free-tier`, `qa-rc2-deploy-pipeline`, `qa-rb-user-count`, `qa-rc2-script-language`, `qa-rd-ts-scope`, `qa-ro-heavy-script`, `qa-rn-script-runtime`, `qa-rc3-local-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-worker-topology`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-inference`, `qa-rn-channel-separation`, `qa-rn-body-location`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G4 |
| デスクトップ (macOS) (desktop-macos) | 確定 | 確定質疑: qa-rm-r5-worker-topology。裏付け質疑 (`qa_refs`): `qa-premise-free-tier`, `qa-rc2-deploy-pipeline`, `qa-rb-user-count`, `qa-rc2-script-language`, `qa-rd-ts-scope`, `qa-ro-heavy-script`, `qa-rn-script-runtime`, `qa-rc3-local-runtime`, `qa-rh-platform-mapping`, `qa-scope-platforms-001`, `qa-premise-paid-clients`, `qa-r5-worker-topology`, `qa-rm-r5-plugin-distribution`, `qa-rn2-local-file-script`, `qa-rn-inference`, `qa-rn-channel-separation`, `qa-rn-body-location`, `qa-rn3-build-target-choice`, `qa-rp-performance` — 本章の「確定内容 (質疑録)」へ接地根拠として併記。資するゴール: G1, G2, G4 |

## 上流指針 (doctrine anchors)

> 本章の設計判断が従う上流の正本 (1 concern 1 authority)。具体技術ではなく上流工程を導く規範であり、下位の技術選定は本節と矛盾してはならない。正本: `ref-system-design-knowledge/references/doctrine-anchor-registry.json`

| 設計 concern | 上流の正本 (authority) | 導く範囲 | 出典 | 最終確認 | 本章の確定セルへの反映 |
|---|---|---|---|---|---|
| reliability | Google SRE | SLO/エラーバジェット・冗長性・スケーリング・監視の上流指針 | https://sre.google/books/ | 2026-07-12 | 1 Worker を path で分けたため、障害の範囲は全プラグインに及ぶ。これを受け入れたうえで、速さは3層で扱う。Workers Free の上限は守る制約、1呼び出しあたりの KV・D1 の往復と直列の待ちは内部の試験基準で守る予算、p95 と LCP は測ってから見直す目安で、実測がまだ無いので SLO にはしない。監視は Workers Logs で行い、ratelimits binding で無料枠の消尽 (T8) を先に止める。1呼び出し全体の CPU 時間 (固定費を含み、workerd で測る) を 8ms (上限 10ms から 2ms の余裕を引いた値) 以下とし、script に使える分を超える処理は、何回かの呼び出しに分けて Worker の中で実行する (qa-ro-heavy-script b)。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |
| operations | Google SRE | 運用手順・障害対応・トイル削減・ポストモーテムの上流指針 | https://sre.google/workbook/ | 2026-07-12 | Google SRE の operations 指針 (手順の自動化・トイル削減) を、deploy の自動化として適用した。main への push で GitHub Actions が Worker を deploy する。build の段階で、プラグインの本文を Worker へ同梱し、解析も済ませる。プラグインの経路は、main に push した時点で GitHub の public repository から取得できる。戻すときは revert と push で行う。手作業の deploy 手順は持たない。Worker に GitHub の token を置かないので、運用の操作から GitHub 側を動かす経路は無い。 (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない)) |

## 確定内容 (質疑録)

> 本章の各確定セルが何を根拠に確定したかの実体。`qa_ref` が主たる接地根拠、`qa_refs` がそれを支える裏付け質疑であり、いずれも qa_log (spec-state.json) の逐語である。ここに現れない主張は本章の確定内容ではない。

### Web (web)

- 資するゴール: G2, G3, G4

#### 主たる接地根拠: `qa-rm-r5-worker-topology`

**問**

（Round M R5 Worker構成）ドメインモデルを起点にしたとき、プラグインごとの MCP を Cloudflare Workers にどう配置しますか？
選択肢 (提示順): a. プラグインごとに Worker — tool の実装がプラグインごとに独立する。そのかわり3点の確認を全 Worker でそろえる必要があり、Free は Worker 100個まで / b. 1 Worker を path で分ける — 3点の確認を1か所に置ける。そのかわり不具合やデプロイの影響が全体に及び、CPU とメモリを共有する / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. 1 Worker を path で分ける

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。Worker の構成について、AI は前回 (qa-r5-worker-topology の時点) a を推していたが、ドメインモデルから見ると3点の確認という1つの規則を1か所で守れる b のほうが合うと考え直したことを、推奨の段で示した。利用者は b (1 Worker を path で分ける) を選んだ (今回の AI の推奨と同じ選択)。前の回答 qa-r5-worker-topology と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

#### 裏付け質疑: `qa-premise-free-tier`

**問**

（問なし・利用者の自発的な補足）R5 の4問への回答の直後に、利用者が自分から送った前提条件

**答**

原則無料枠で使えるっていうところが大前提です。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問いに対する回答ではなく、利用者が作業中に自発的に送ったメッセージを逐語で記録した。 / 回答時刻: 2026-11-24T13:33:11Z)

#### 裏付け質疑: `qa-rc2-deploy-pipeline`

**問**

（Round C2 デプロイ方式）Cloudflare へのデプロイを何で実行しますか？
選択肢 (提示順): a) GitHub Actions — push を契機に Actions から wrangler でデプロイ。public なら標準 runner は無料。Cloudflare の API token を GitHub の Secret に置く必要がある / b) Workers Builds — Cloudflare が repo を取り込んでビルド・デプロイする。Free で月3,000分。Cloudflare に GitHub への接続を許可する必要がある / c) 手元から wrangler — 手元の PC から wrangler deploy を実行する。費用なし・設定が少ない。自動化されず、手元の環境に依存する / d) 保留 — 今は決めず、後で決める / 自由記述 (Other)

**答**

a) GitHub Actions

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順 (a/b/c) に並べ、最後に保留 (d) を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。この問には AI の推奨を示していない。Round C の問 デプロイ で利用者から確認の質問 (逐語は qa-rc2-repo-visibility の注記と同じ) があり、public の標準 runner は無料・larger runner は public でも課金・private は月 $12 相当の枠・Workers Builds は Free で月 3,000 分であることを出典に基づいて示した上で聞き直した。 / 回答時刻: 2026-11-24T14:40:39Z)

#### 裏付け質疑: `qa-rb-user-count`

**問**

（Round B 人数）プラグインと MCP を使う指定利用者は、何人くらいを見込みますか？
選択肢 (提示順): a) 10人以下 — 1人あたり1日約10,000回まで呼べる / b) 11〜50人 — 1人あたり1日約2,000〜9,000回まで呼べる / c) 51人以上 — 1人あたり1日約2,000回未満。人数次第で無料枠の上限に近づく / 保留 — 今は決めない / 自由記述 (Other)

**答**

b) 11〜50人

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に各案の利点と不利な点を対称に書いた比較表を示した。推奨の印・既定選択なし。この問には AI 推奨を示していない。選択肢の説明には Workers Free の 100,000 リクエスト/日を人数で割った 1 人あたりの呼び出し上限を示した。 / 回答時刻: 2026-11-24T14:14:30Z)

#### 裏付け質疑: `qa-rc2-script-language`

**問**

（Round C2 script言語）プラグインの script（Python 555本・自作 JavaScript 58本）を Cloudflare の Worker でどう動かしますか？
選択肢 (提示順): a) 言語ごとに Worker — JS は MCP 本体（TypeScript）の Worker、Python は公開しない Python Worker で動かし service binding で結ぶ。0 USD・書き換え不要。内部 Worker が1つ増え、Free での可否は明記されていない / b) TypeScript に統一 — Python 555本を TypeScript に書き換え、Worker 1つで動かす。0 USD・実行環境は1つ。書き換えと Python 版・TS 版の二重保守が続く / c) Containers — 通常の Python／Node.js をそのまま動かす。subprocess やファイル書込も動く。月5 USD〜の Workers Paid が前提で、C2（無料プランの範囲）に反する / d) 保留 — 今は決めず、後で決める / 自由記述 (Other)

**答**

Bで進めてもらいたいなと思ってます。もうTypeScriptに統一するっていう形で。今後新しくプラグインを作成する場合も、TypeScriptで実行するようにという形で進めていきたいなと思ってます。今回JavaScriptでなくてTypeScriptを使っている理由ってあるんですかね。デフォルトでTypeScriptを使おうと思ったら、Nodeをインストールしないといけないから、これってみんなできるんですかね。この辺、問題なければTypeScriptでOKです。デプロイしているっていう形であればいいと思うんですが、プラグインを実行するっていう形であれば、それって使えるんですかね。この辺、整えてほしいです。で、プラグインでこの555本を全部PythonからTypeScriptに変換する場合、結構抜け漏れがないかっていうところだけ確認が必要になります。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順 (a/b/c) に並べ、最後に保留 (d) を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。Round C の問 script方式 で利用者から確認の質問 (逐語:「Pythonも使っているところもあったり、JavaScriptを使っているものもあったりするのですが、両方対応できるように整える必要ってないですかね。」) があったため、言語の扱いを含めて聞き直した問。問の前に、言語別の実測 (Python 555 本・自作 JavaScript 58 本) と、案 a/b/c の費用・利点・不利な点を対称に書いた比較表を示した。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は推奨の a ではなく b を選び、今後作るプラグインも TypeScript にする方針を示した。回答には『問題がなければ』という条件と、TypeScript を選ぶ理由・Node の導入・手元での実行・変換の抜け漏れ確認への質問が含まれる。これらへの回答と、それを受けた確認は後続の問で扱う。 / 回答時刻: 2026-11-24T14:40:39Z)

#### 裏付け質疑: `qa-rd-ts-scope`

**問**

（Round D TS書き換え）プラグインの script を TypeScript に書き換えること（機能は変えず、パリティ試験で確かめる）を、今回の要件（scope.in と制約 C4）に入れますか？
選択肢 (提示順): a) 要件に入れる — 書き換えとパリティ試験が plan と task に載り、抜け漏れの確認を追える。その代わり範囲が広がり、MCP 化の前に工数がかかる / b) 別の取り組みにする — 今回の範囲を MCP 化と権限に絞れる。その代わり TS への統一とパリティ試験は、この仕様では追えない / 保留 — 今は決めない。scope は今のままで、書き換えの扱いは未確定のまま残る / 自由記述 (Other)

**答**

a) 要件に入れる

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。qa-rc2-script-language (TypeScript に統一) と qa-rc3-conversion-verification (抜け漏れの確認) を受け、書き換えを今回の要件に入れるかの問。問の前に、a は scope.in に「プラグインの script を TypeScript へ書き換える (機能は変えない。パリティ試験で確かめる)」と制約 C4「プラグインの script は TypeScript で書く (手元は Node 22.18 以上で .ts を直接実行する)」を加える案、b は foundation を変えず別の取り組みにする案として、逐語と利点・不利な点を対称に書いた表を示した。AI の推奨 (参考: a) は比較の後の別の段で示し、問には推奨の印を付けていない。利用者は a を選んだ。U7・U8 の根拠は分離索引 qa-rd-foundation-u7/u8 に記録する。 / 回答時刻: 2026-11-24T15:00:32Z)

#### 裏付け質疑: `qa-ro-heavy-script`

**問**

（Round O 重い処理）O3: MCP の経路で、CPU 10 ms を超える script をどう扱いますか？
選択肢 (提示順): a) MCP では提供しない — G4 の自動で外す一覧に加える。利点: 無料枠のまま Worker の中で完結し、N2 と同じ仕組み。不利: 外部の利用者が使えない機能が増え、どれが外れるかは測るまで分からない / b) 分割して何回かの呼び出し — 利点: 外部の利用者が使える機能を多く残せる。不利: 途中の状態を D1 か呼び出し側に持たせる仕組みと試験が要り、D1 の書き込みが増える。分割できない処理には効かない / 保留 — パリティ試験で CPU 時間を測ってから決める。それまでは扱いが未定のまま残る / 自由記述 (Other)

**答**

b) 分割して何回かの呼び出し

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round O の4問、本文は 2026-11-25T12:45:17Z)。問の前の本文で、見直しの範囲 (54 セルのうち 52 セルが廃止される根拠を参照しており reopen して結び直すこと)、dec-plugin-distribution は opt-c のままで注意点の追跡事項だけを書き換えること、dec-script-runtime は MCP の経路に限る注記を足すこと、qa-rb-hooks-checks は MCP の経路では hook を外し確認を tool の中で行う形に解釈して引き継ぐこと、を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。各選択肢の説明に利点と不利な点を併記した。AI の推奨 (参考) は比較の後の別の段で、判断の材料であって選択を代わりに決めるものではないと断ったうえで信頼度とともに示した。infra-topology / api-contract の論点のうち、MCP の経路で Workers Free の CPU 10 ms を超える script の扱いを決める問。本文で、前の回答 (qa-rh-heavy-script、Round H『原則、手元の PC で実行』) は Round N2 で『MCP の経路は手元で何も実行しない』(qa-rn2-local-file-script) と決めたことで前提が無くなったこと、Workers Paid (最大 5 分) は制約 C2 (無料プランの範囲) に反するので案から外したこと、どの script が 10 ms を超えるかはまだ測っていないこと、を示した。2 案の比較: a) MCP では提供しない (G4 の自動で外す一覧に加える) (利点: 無料枠のまま Worker の中だけで完結し、N2 の扱いと同じ仕組みで済む / 不利: 外部の利用者が使えない機能が増え、どれが外れるかは測るまで分からない)、b) 分割して何回かの呼び出しにする (利点: 外部の利用者が使える機能を多く残せる / 不利: Worker は状態を持たないため途中の状態を D1 か呼び出し側に持たせる仕組みが要り、D1 への書き込みと試験が増える。分割できない処理には効かない)。AI の推奨 (参考: a、信頼度 中。G4 の自動で外す仕組みに乗せられ、パリティ試験で測ったあと分割できるものだけ個別に戻せる) を示した。利用者は b (分割して何回かの呼び出し) を選んだ (AI の推奨とは異なる選択)。解釈: MCP の経路で 10 ms を超える script は、1 回の呼び出しが 10 ms に収まる単位へ分け、途中の状態は D1 か呼び出し側 (継続用の token) に持たせる。分割しても収まらない処理は、N2 と同じく MCP の経路から外し、G4 の一覧に載せる。どの script が該当するかは、パリティ試験で CPU 時間を測って振り分ける。qa-rh-heavy-script を置き換える。 / 回答時刻: 2026-11-25T13:00:50Z)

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

#### 裏付け質疑: `qa-r5-worker-topology`

**問**

（R5 Worker構成）プラグインごとの MCP を Cloudflare Workers にどう配置しますか?
選択肢 (提示順): a. プラグインごとに Worker — 1プラグイン=1 Worker。利点: デプロイと障害がプラグインごとに独立し §5 の単位と一致。不利: 認可設定が Worker 数だけ重複、Free は Worker 100 個まで / b. 1 Worker を path で分ける — 全プラグインを1 Worker に載せ /<plugin>/mcp で分ける。利点: 認可の実装が1か所。不利: 1つの不具合が全体に及ぶ、CPU とメモリを共有 / 保留・追加で比較したい — 今は決めず、追加の比較材料や別の案を検討する / 自由記述 (Other)

**答**

b. 1 Worker を path で分ける

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示。選択肢は案の id 昇順に並べ、保留も選べるようにした。問の前に比較表を示し、比較の後の別の段で AI 推奨を「参考」として示した。推奨の印・既定選択なし。利用者は b を選んだ。AI 推奨 (a) とは異なる選択。 / 回答時刻: 2026-11-24T13:33:05Z)

#### 裏付け質疑: `qa-rm-r5-plugin-distribution`

**問**

（Round M2 R5 配布方式）ドメインモデル（E7 許可リスト・E10 権限が「誰が使えるか」の正本、MCP 呼出しごとに E6・E10・E8 の3点を確認）を起点にしたとき、権限を与えた人だけがプラグインをインストールできるようにする配布方式はどれにしますか？
選択肢 (提示順): a. GitHub private repo — Claude Code と Codex が正式に扱い、E11 が要らない。そのかわり権限の正本が GitHub と E10 の2つになり、Codex は workspace admin の取り込みが前提 / b. Worker から token 付き配布 — E10 を唯一の正本にでき、取得時も3点の確認を使え 0 USD。そのかわり token の失効運用が要り、Codex は archive を展開して add する手順になる / c. 配布は制限しない — 最も単純で両方とも同じ手順、E11 が要らない。そのかわり §8 の「権限者だけインストール」を満たさず、中身は誰でも読める / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

Aの内容でパブリックで対応したいなと思ってます。で、一時的にこのパブリックで対応するので、誰でも見れるって状態になってますが、一旦それはスルーしてOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M2)。evaluator の4周目の指摘 (dec-plugin-distribution の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、Round M の問い直しの対象から漏れていた) を受け、問の前の本文で、なぜ問い直すのかと、前回の回答の「Codex と Claude Code の両方で使える設定」はどの案を選んでも引き継ぐことを示した。起点として、ドメインモデルの E6・E7・E8・E10 と、MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かを確かめる3点の確認を示し、E11 (配布 token) は b を前提にした要素で、a か c なら要らないことを示した。3案を、ドメインモデルから見た比較表で、利点と不利な点を対称に書いて比べた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: b。前回と同じ選択だが変えてもかまわない) は、比較の後の別の段で示した。1回目の提示 (2026-11-25T09:43:14Z) はセッションが終わって結果が記録されなかったため、要点を再掲して同じ問を出し直した (2026-11-25T09:54:02Z)。利用者は自由記述で、a の内容を public で対応すると答え、一時的に誰でも見られる状態になることを容認した (AI の推奨とは異なる選択)。この回答を、a の仕組み (GitHub の repository を marketplace にする) を c の公開範囲 (取得と閲覧は制限せず、利用だけを MCP の認可で止める) で使う、一時的な段階と解釈し、その扱いを回答の直後に利用者へ伝えた。G2 は将来の到達点として変えず、制限付きの配布へ移る時期と方式は未決の追跡事項にする。前の回答 qa-r5-plugin-distribution (b) は補足の根拠として残す。 / 回答時刻: 2026-11-25T09:54:06Z)

#### 裏付け質疑: `qa-rn-script-runtime`

**問**

（Round N script の実行場所）プラグインの script をどこで動かすかの決定記録（dec-script-runtime）を、どれにそろえますか？
選択肢 (提示順): a) 手元の同梱 server — 手元の同梱 server が実行し、Worker は権限の確認と監査だけを行う（Round H・I の回答と一致）。利点: CPU 10ms・subprocess・ファイル書込みの制約を受けない / 不利: 利用者の PC に Node・Python と server が要り、オフラインでは動かない。手元のファイルを直接実行する使い方は止められない / b) Worker で実行 — 今の決定記録（opt-b: TS にそろえ Worker 1 つで動かす）のまま。利点: 手元に実行環境が要らず、全実行が Worker の確認の内側 / 不利: CPU 10ms・subprocess 不可・ファイル書込み不可で、手元のファイルを扱う script（subprocess 93・書込 168・git 17 本）が動かず、Round H・I の回答と食い違う / 保留 — いまは決めず、CPU 時間の実測や別の案を検討してから決める。記録の食い違いは残る / 自由記述 (Other)

**答**

b) Worker で実行

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N。4問を1回で提示、2026-11-25T12:12:06Z)。利用者の依頼「MCPとして使えるっていうところを大前提で、仕様の見直しを行ってほしい」を受け、問の前の本文で、MCP を大前提に読み直した4つの問題点 (1. 権限を取り消しても、手元に入れたプラグインでは機能が止まらない / 2. dec-script-runtime の記録 (opt-b: Worker で実行) が qa-rh-heavy-script・qa-ri-local-exec (手元の同梱 server で実行) と食い違う / 3. Worker は推論しないという課金の原則が仕様に無い / 4. 無料枠の設計条件 (OAuth token の TTL・stateless な createMcpHandler・run_worker_first) が抜けている。4 は問にせず根拠付きで足すと示した) を示した。手元の範囲と本文の置き場所は、各案の利点と不利な点を対称に書いた比較表を示し、script の実行場所と推論の扱いは、選択肢の説明に利点と不利な点を対称に書いた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: 手元の範囲 b、本文の置き場所 a、script の実行場所 a、推論の扱い a) は、比較の後の別の段で示した。利用者は b (Worker で実行) を選んだ (AI の推奨 a とは異なる)。qa-rn-channel-separation と合わせ、MCP の経路の script は Worker で実行し、プラグインの経路の script は今どおり手元で実行すると解釈した。選択肢の説明で示した不利な点 (CPU 10ms・subprocess 不可・ファイル書込み不可のため、手元のファイルを扱う script は Worker では動かない) は残るので、MCP の経路でのその扱いを続く問で確かめる。qa-rh-heavy-script・qa-ri-local-exec は経路が1つの前提での回答で、経路を切り離した後の扱いも続く問で確かめる。 / 回答時刻: 2026-11-25T12:16:04Z)

#### 裏付け質疑: `qa-rn2-local-file-script`

**問**

（Round N2 手元のファイルを扱う script）MCP の経路で、手元のファイル・git を扱う script（Worker では動かないもの）をどう扱いますか？
選択肢 (提示順): a) MCP では提供しない — 利点: 契約が切れると全部止まり、外部の利用者の手元に何も残らない。作るものが少ない / 不利: 外部の利用者は手元のファイル・git を扱う機能を使えず、チーム（プラグインの経路）と機能に差が出る / b) 中身を渡し手元のAIが実行 — Worker が script の中身と手順を返し、利用者の Claude Code／Codex が手元で動かす。利点: 手元に何も入れずに、ほぼ同じ機能を使える / 不利: 受け取った script は手元に残り契約後も動かせる。PC に Python・Node が要る。出力上限 25,000 token に収まるよう分けて返す必要がある / c) 手元用 server を配る — Round I の『同梱の手元 server』を MCP の経路にも使う。利点: 手元のファイル・git を直接扱え、呼出しごとに Worker で確認できる / 不利: 外部の利用者の PC に Python・Node と server を入れる手順が要り、server の中身は手元に残る / 保留 — いまは決めず、当てはまる script の一覧を作ってから決める。MCP の経路でのこれらの script の扱いは未定のまま残る / 自由記述 (Other)

**答**

a) MCP では提供しない

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N2、2026-11-25T12:23:24Z)。qa-rn-script-runtime (b: Worker で実行) を、qa-rn-channel-separation と合わせて MCP の経路の話と解釈したことを、問の前の本文で利用者へ示した。あわせて、MCP の経路に載せたときの部品ごとの扱い (skill 133・command 31 は同じ機能にできる、agent 70 は近い形にできる、hook は MCP では届けられずどの案でも MCP の経路には無い、入力を受けて計算するだけの script は Worker で動かせるが CPU 10ms は実測が要る、手元のファイル・git を扱う script は Worker で動かない (subprocess 93・書込み 168・git 17 本)) を示した。3案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: b。repo が public なので中身を渡しても新たに漏れるものが増えないことを理由に挙げ、信頼度は中とした) は、比較の後の別の段で示した。利用者は a (MCP では提供しない) を選んだ (AI の推奨 b とは異なる)。MCP の経路は Worker の中で完結する機能に限り、手元のファイル・git を扱う機能はプラグインの経路だけが持つ、という機能の差を受け入れたと解釈した。qa-rh-heavy-script と qa-ri-local-exec (手元で実行・同梱の手元 server) は、経路が1つの前提での回答で、MCP の経路には当てはまらなくなる。 / 回答時刻: 2026-11-25T12:26:13Z)

#### 裏付け質疑: `qa-rn-inference`

**問**

（Round N 推論の扱い）「Worker は推論（LLM の呼出し）をせず、推論は利用者の Claude Code／Codex の契約で行う」を、制約に加えますか？
選択肢 (提示順): a) 制約に加える — 利点: 運用者の LLM 費用が 0 で、無料枠の制約 C2 と矛盾しない。Worker に API key を置かずに済む / 不利: 将来 Worker 側で要約・分類などの AI 処理を足したくなったら、制約を見直す必要がある / b) 加えない — 利点: 将来 Worker 側で AI 処理を足す余地を仕様上残せる / 不利: 運用者に費用が発生しうる経路が開いたままで、API key の管理が後から必要になりうる / 保留 — いまは決めず、後で決める。課金の原則は仕様に書かれないまま残る / 自由記述 (Other)

**答**

a) 制約に加える

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N。4問を1回で提示、2026-11-25T12:12:06Z)。利用者の依頼「MCPとして使えるっていうところを大前提で、仕様の見直しを行ってほしい」を受け、問の前の本文で、MCP を大前提に読み直した4つの問題点 (1. 権限を取り消しても、手元に入れたプラグインでは機能が止まらない / 2. dec-script-runtime の記録 (opt-b: Worker で実行) が qa-rh-heavy-script・qa-ri-local-exec (手元の同梱 server で実行) と食い違う / 3. Worker は推論しないという課金の原則が仕様に無い / 4. 無料枠の設計条件 (OAuth token の TTL・stateless な createMcpHandler・run_worker_first) が抜けている。4 は問にせず根拠付きで足すと示した) を示した。手元の範囲と本文の置き場所は、各案の利点と不利な点を対称に書いた比較表を示し、script の実行場所と推論の扱いは、選択肢の説明に利点と不利な点を対称に書いた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: 手元の範囲 b、本文の置き場所 a、script の実行場所 a、推論の扱い a) は、比較の後の別の段で示した。利用者は a (制約に加える) を選んだ (AI の推奨と同じ選択)。制約 C5 として foundation の改訂案に含める。 / 回答時刻: 2026-11-25T12:16:04Z)

#### 裏付け質疑: `qa-rn-channel-separation`

**問**

（Round N 経路の切り離し）Round N の問「手元の範囲」(qa-rn-local-scope) の回答で利用者が問い返した「認識の齟齬ってないですか？」について、AI が解釈を返す前に利用者が送った補足。論点: プラグインの経路と MCP の経路の関係 (それぞれ誰が使えるか・仕組みを切り離すか・repo を分けるか)
選択肢 (提示順): なし (AI が選択肢を示した問への回答ではなく、利用者の自発的な発話)

**答**

MCPは、このMCPにログインしている方だけが使えるという認識でOKです。同じような仕組みをプラグインの方で、プラグインをインストールしている方が使えるという形で、もうシステム自体は別に切り離すという認識でOKです。

ただし、リポジトリの方には、同じリポジトリでして、同じプラグインを使いたいからですという認識でOKです。

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AI の問への回答ではない。AI が qa-rn-local-scope の回答への解釈を返す前 (同じ turn で記録の形を確かめている間) に、利用者が自発的に送った補足である。AI は選択肢も推奨も示していない。利用者は、MCP はログインした人だけが使う、プラグインはインストールした人が使う、2つの仕組みは切り離す、ただし同じプラグインを使いたいので repo は同じにする、と確かめた。AI はこれを qa-rn-local-scope の問い返しへの利用者自身の答えと解釈し、認識の齟齬は無いと利用者へ返した。 / 回答時刻: 2026-11-25T12:18:50Z)

#### 裏付け質疑: `qa-rn-body-location`

**問**

（Round N 本文の置き場所）skill・agent・command の本文（中身）を、どこに置きますか？（いまの repo harness-dev は public で、誰でも読めます）
選択肢 (提示順): a) private へ移す — 本文を private な repo へ移し、public には入口だけを置く。利点: 取り消した人は正規の経路でも GitHub でも本文を得られない（コピー済みの分は除く） / 不利: repo を 2 つに分け、private 側から Worker へ本文を届ける仕組みが要る / b) public のまま — 今の決定（Round M2）どおり、一時的な段階として public に置く。利点: repo の構成は今のまま / 不利: 本文を誰でも GitHub で読めるので、取消が効くのは正規の経路で使う人だけ / 保留 — いまは決めず、追加の比較や別の案を検討する。置き場所は今の public のまま未確定として残る / 自由記述 (Other)

**答**

b) public のまま

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round N。4問を1回で提示、2026-11-25T12:12:06Z)。利用者の依頼「MCPとして使えるっていうところを大前提で、仕様の見直しを行ってほしい」を受け、問の前の本文で、MCP を大前提に読み直した4つの問題点 (1. 権限を取り消しても、手元に入れたプラグインでは機能が止まらない / 2. dec-script-runtime の記録 (opt-b: Worker で実行) が qa-rh-heavy-script・qa-ri-local-exec (手元の同梱 server で実行) と食い違う / 3. Worker は推論しないという課金の原則が仕様に無い / 4. 無料枠の設計条件 (OAuth token の TTL・stateless な createMcpHandler・run_worker_first) が抜けている。4 は問にせず根拠付きで足すと示した) を示した。手元の範囲と本文の置き場所は、各案の利点と不利な点を対称に書いた比較表を示し、script の実行場所と推論の扱いは、選択肢の説明に利点と不利な点を対称に書いた。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: 手元の範囲 b、本文の置き場所 a、script の実行場所 a、推論の扱い a) は、比較の後の別の段で示した。利用者は b (public のまま) を選んだ (AI の推奨 a とは異なる)。qa-rn-channel-separation (プラグインの経路はインストールした人が使う・同じ repo から両方を作る) と合わせ、本文を誰でも GitHub で読める状態を受け入れ、取り消しが効くのは MCP の経路の利用だけと解釈した。 / 回答時刻: 2026-11-25T12:16:04Z)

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

#### 主たる接地根拠: `qa-rm-r5-worker-topology`

**問**

（Round M R5 Worker構成）ドメインモデルを起点にしたとき、プラグインごとの MCP を Cloudflare Workers にどう配置しますか？
選択肢 (提示順): a. プラグインごとに Worker — tool の実装がプラグインごとに独立する。そのかわり3点の確認を全 Worker でそろえる必要があり、Free は Worker 100個まで / b. 1 Worker を path で分ける — 3点の確認を1か所に置ける。そのかわり不具合やデプロイの影響が全体に及び、CPU とメモリを共有する / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. 1 Worker を path で分ける

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。Worker の構成について、AI は前回 (qa-r5-worker-topology の時点) a を推していたが、ドメインモデルから見ると3点の確認という1つの規則を1か所で守れる b のほうが合うと考え直したことを、推奨の段で示した。利用者は b (1 Worker を path で分ける) を選んだ (今回の AI の推奨と同じ選択)。前の回答 qa-r5-worker-topology と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-script-language` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ts-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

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

- 裏付け質疑 `qa-r5-worker-topology` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-inference` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### タブレット (tablet)

- 資するゴール: G1, G2, G3, G4

#### 主たる接地根拠: `qa-rm-r5-worker-topology`

**問**

（Round M R5 Worker構成）ドメインモデルを起点にしたとき、プラグインごとの MCP を Cloudflare Workers にどう配置しますか？
選択肢 (提示順): a. プラグインごとに Worker — tool の実装がプラグインごとに独立する。そのかわり3点の確認を全 Worker でそろえる必要があり、Free は Worker 100個まで / b. 1 Worker を path で分ける — 3点の確認を1か所に置ける。そのかわり不具合やデプロイの影響が全体に及び、CPU とメモリを共有する / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. 1 Worker を path で分ける

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。Worker の構成について、AI は前回 (qa-r5-worker-topology の時点) a を推していたが、ドメインモデルから見ると3点の確認という1つの規則を1か所で守れる b のほうが合うと考え直したことを、推奨の段で示した。利用者は b (1 Worker を path で分ける) を選んだ (今回の AI の推奨と同じ選択)。前の回答 qa-r5-worker-topology と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-script-language` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ts-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-admin-ui-devices` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-mobile-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-mobile-tools` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-worker-topology` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-inference` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Windows) (desktop-windows)

- 資するゴール: G1, G2, G4

#### 主たる接地根拠: `qa-rm-r5-worker-topology`

**問**

（Round M R5 Worker構成）ドメインモデルを起点にしたとき、プラグインごとの MCP を Cloudflare Workers にどう配置しますか？
選択肢 (提示順): a. プラグインごとに Worker — tool の実装がプラグインごとに独立する。そのかわり3点の確認を全 Worker でそろえる必要があり、Free は Worker 100個まで / b. 1 Worker を path で分ける — 3点の確認を1か所に置ける。そのかわり不具合やデプロイの影響が全体に及び、CPU とメモリを共有する / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. 1 Worker を path で分ける

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。Worker の構成について、AI は前回 (qa-r5-worker-topology の時点) a を推していたが、ドメインモデルから見ると3点の確認という1つの規則を1か所で守れる b のほうが合うと考え直したことを、推奨の段で示した。利用者は b (1 Worker を path で分ける) を選んだ (今回の AI の推奨と同じ選択)。前の回答 qa-r5-worker-topology と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-script-language` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ts-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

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

- 裏付け質疑 `qa-r5-worker-topology` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-inference` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (Linux) (desktop-linux)

- 資するゴール: G1, G2, G4

#### 主たる接地根拠: `qa-rm-r5-worker-topology`

**問**

（Round M R5 Worker構成）ドメインモデルを起点にしたとき、プラグインごとの MCP を Cloudflare Workers にどう配置しますか？
選択肢 (提示順): a. プラグインごとに Worker — tool の実装がプラグインごとに独立する。そのかわり3点の確認を全 Worker でそろえる必要があり、Free は Worker 100個まで / b. 1 Worker を path で分ける — 3点の確認を1か所に置ける。そのかわり不具合やデプロイの影響が全体に及び、CPU とメモリを共有する / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. 1 Worker を path で分ける

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。Worker の構成について、AI は前回 (qa-r5-worker-topology の時点) a を推していたが、ドメインモデルから見ると3点の確認という1つの規則を1か所で守れる b のほうが合うと考え直したことを、推奨の段で示した。利用者は b (1 Worker を path で分ける) を選んだ (今回の AI の推奨と同じ選択)。前の回答 qa-r5-worker-topology と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-script-language` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ts-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-local-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-worker-topology` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-inference` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

- 裏付け質疑 `qa-rn3-build-target-choice` — 本章の上掲に既出

- 裏付け質疑 `qa-rp-performance` — 本章の上掲に既出

### デスクトップ (macOS) (desktop-macos)

- 資するゴール: G1, G2, G4

#### 主たる接地根拠: `qa-rm-r5-worker-topology`

**問**

（Round M R5 Worker構成）ドメインモデルを起点にしたとき、プラグインごとの MCP を Cloudflare Workers にどう配置しますか？
選択肢 (提示順): a. プラグインごとに Worker — tool の実装がプラグインごとに独立する。そのかわり3点の確認を全 Worker でそろえる必要があり、Free は Worker 100個まで / b. 1 Worker を path で分ける — 3点の確認を1か所に置ける。そのかわり不具合やデプロイの影響が全体に及び、CPU とメモリを共有する / 保留 — いまは決めず、追加の比較や別の案を検討する / 自由記述 (Other)

**答**

b. 1 Worker を path で分ける

- (根拠の性質: 利用者が代替案を見たうえで明示選択した決定 / 出所: AskUserQuestion で提示 (Round M の2回目/全3回)。evaluator の指摘 (R5 の3件の技術の決定 2026-11-24T13:33:05Z が、ドメインモデルの確定 qa-rg2-domain-model 2026-11-24T23:05:49Z より約9.5時間先に行われ、設計知識の順序 (DDD を上位、クラウドの構成パターンを下位) が逆になっている) を受け、問の前の本文で、ドメインモデルを起点に問い直すことと、前の回答は残したまま新しい回答を主な根拠にすることを示した。起点として、qa-rg2-domain-model で確定したドメインモデルのうち技術に依存しない核 (E6〜E12。集約の中心は E10 権限で、付与と取消をここで一貫させる。MCP を呼ぶたびに E6 が有効か・E10 に権限があるか・E8 が公開中かの3点を確認する) を示した。3つの論点 (保存先・Worker の構成・MCP の認可方式) ごとに、各案の利点と不利な点を対称に書いた比較表を示した。選択肢は案の記号順に並べ、最後に保留を置いた。推奨の印・既定選択なし。AI の推奨 (参考: ① a、② b、③ b) は比較の後の別の段で示し、どれも前回の回答と同じ選択になるが変えてもかまわないと添えた。Worker の構成について、AI は前回 (qa-r5-worker-topology の時点) a を推していたが、ドメインモデルから見ると3点の確認という1つの規則を1か所で守れる b のほうが合うと考え直したことを、推奨の段で示した。利用者は b (1 Worker を path で分ける) を選んだ (今回の AI の推奨と同じ選択)。前の回答 qa-r5-worker-topology と同じ選択で、前の回答は補足の根拠として残す。 / 回答時刻: 2026-11-25T08:32:26Z)

- 裏付け質疑 `qa-premise-free-tier` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-deploy-pipeline` — 本章の上掲に既出

- 裏付け質疑 `qa-rb-user-count` — 本章の上掲に既出

- 裏付け質疑 `qa-rc2-script-language` — 本章の上掲に既出

- 裏付け質疑 `qa-rd-ts-scope` — 本章の上掲に既出

- 裏付け質疑 `qa-ro-heavy-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-script-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rc3-local-runtime` — 本章の上掲に既出

- 裏付け質疑 `qa-rh-platform-mapping` — 本章の上掲に既出

- 裏付け質疑 `qa-scope-platforms-001` — 本章の上掲に既出

- 裏付け質疑 `qa-premise-paid-clients` — 本章の上掲に既出

- 裏付け質疑 `qa-r5-worker-topology` — 本章の上掲に既出

- 裏付け質疑 `qa-rm-r5-plugin-distribution` — 本章の上掲に既出

- 裏付け質疑 `qa-rn2-local-file-script` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-inference` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-channel-separation` — 本章の上掲に既出

- 裏付け質疑 `qa-rn-body-location` — 本章の上掲に既出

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

主たる qa_ref は全6セルとも qa-rm-r5-worker-topology (1 Worker を path で分ける。Round M でドメインモデルを起点に問い直した回答。前の回答 qa-r5-worker-topology は補足の根拠に残す)。SRE と Cloud Architecture Patterns の原則を、この章では次のとおり採否した。
- 1 Worker に、/<plugin>/mcp・管理 UI・API を path で分けて同居させる。呼び出しごとの3点の確認 (E6 が有効・E10 に権限がある・E8 が公開中) という1つの規則を、1か所で守ることを優先した (プラグインごとの Worker (a) では、同じ確認と権限 DB への接続設定が Worker の数だけ重複する)。入口の /<plugin>/mcp は薄い adapter にし、規則は内側に1つだけ置く。trade-off は、1つの不具合や deploy の失敗が全プラグインに及ぶこと、CPU とメモリを共有すること。
- 制約を非機能要件として先に書く (qa-rp-performance の第1層。目標値ではなく守る上限): Workers Free の CPU 時間 10ms とメモリ 128MB を全プラグインで分け合う。Worker の大きさは非圧縮 64MiB まで、global scope は1秒以内 (出典: cloudflare-workers-limits)。全プラグインが分け合う上限は、CPU 時間・メモリ・Worker の大きさの3つで、static assets の上限は管理 UI にだけ効く。build で同梱した後の大きさを測り、64MiB を超えたら build を失敗にする。CPU の予算は、1呼び出し全体 (JSON-RPC の解析・McpServer の生成・token の検証・HMAC・応答の整形・dynamic import と、冷えた isolate での初回を含む) で 8ms (10ms から 2ms の余裕を引いた値) 以下とする。固定費は workerd で測り、目安は2ms 以下とする。script に使えるのは「8ms − 測った固定費」で、これを超える script は、何回かの呼び出しに分ける (qa-ro-heavy-script b)。D1 は1回の呼び出しで50クエリまでで、batch は1クエリと数える。KV の書込みは1日1,000回、D1 の書込みは1日10万行まで。日次上限に達した日は、クエリできない。プラグインの配布は GitHub の public repository に任せ、Worker からは配らない (qa-rm-r5-plugin-distribution)。
- 構造の予算 (qa-rp-performance の第2層。内部の試験基準で、受入条件ではない): MCP の1呼び出し (定義は backend 章) あたり、KV の読み取り1回以下・D1 への往復1回 (3点確認と監査を、database 章の不変条件4つを守る往復1回 (1文か、同じ batch の中の INSERT と SELECT)で行う)・直列の待ち2段以下 (KV → D1)・書込み2行以下 (呼び出しの中で書く行。90日後に Cron が消す分は含めず、それを含めた定常の書込みは約4行で database 章)。token の更新1回あたり KV の書込み2回、新しい認可1回あたり3回。skill を1つ読み始めるまでの往復は1回以下 (get_skill か prompts/get の1回) で、get_reference は同梱しきれないときだけ呼ぶ。ratelimits binding は KV の検証の後、D1 の前に置き、直列の段には数えない (待ちが無視できるかは実装で測る)。
- 観測する指標 (qa-rp-performance の第3層。規範ではない): Worker の中の処理時間の p95、管理 UI の最初の表示 (LCP)、代表的なタスクで tool を呼ぶ往復の回数 (trace で数える) は、測ってから見直す目安に留める。SRE カードの非適用条件「実測が無い段階で SLO を数値確定しない」に当たるので、SLO にはしない。マネージド基盤の冗長性も二重化しない。
- 配置: D1 を --location=apac で作り、Worker と D1 を利用者 (日本) の近くに寄せることを主な手段にする。Smart Placement は最初は有効にしない。効くのは fetch handler だけで、呼び出しが少ないうちは INSUFFICIENT_INVOCATIONS のまま既定の場所に留まる (出典: cloudflare-workers-placement)。D1 は作った直後、データを入れる前に、日本から呼んだ Worker で往復の時間を測る (目安は30ms 程度。agent-inference)。p95 が悪いときは、まず primary の場所を確かめる。Smart Placement は、D1 への往復が1呼び出しで2回以上になる設計に変えるときに見直す。
- 静的アセット優先: 管理 UI の静的ファイルは assets-first で利用者の近くから返し、run_worker_first は /api/*・/<plugin>/mcp・OAuth の path だけに絞る。
- token の期限: access token の期限を7日 (accessTokenTTL 604,800秒) にし、refreshTokenIdleTTL を30日にする。resource はプラグインごとなので、更新はプラグインごとに起きる。更新1回で KV へ2回書くため (出典: workers-oauth-provider)、KV の書込みは1日あたりおおよそ U×C×P×2÷7 + 新しい認可×3 + client の登録になり、利用者50人・3つのクライアント・5つのプラグインで約214回と、予算 (無料枠の7割、700回) に収まる。初めての接続では認可が U×C×P 件 (同じ条件で750件、KV の書込み2,250回) になるので、新しい認可は1日あたり約160件 (約10人分) までとし、導入を数日に分ける。上限に達した日の拒否は T8 の受け入れた残る危険とする (式は auth 章)。12時間では約3,000回、既定の1時間では1つのプラグインでも約2,700回になる (式と内訳は auth 章。agent-inference)。7日の token なら、KV の書込みが日次上限に達した日でも、すでに出ている token での呼び出しは続けられる。token の更新では、tokenExchangeCallback が、props に入れたプラグインについて E6 (利用者が active)・E10 (その利用者×プラグインの有効な権限)・E8 (公開中) を D1 の1クエリで確かめ、どれかが偽なら更新を拒否して grant ごと消す。利用者を止めた人も、1つのプラグインの権限だけを取り消した人も、更新で KV への書込みは続かない。
- IaC と段階適用: main への push で、GitHub Actions が deploy する (qa-rc2-deploy-pipeline a)。戻すときは、repo を revert して push し直す。canary や割合を段階的に変える切替は採らない (1 Worker・単独運用のため)。
- キャパシティ: ratelimits binding で利用者の内部 ID ごとに呼び出しを絞り、無料枠の消尽 (T8) を防ぐ (qa-rl-threat-rate-limit)。Free plan で使えるかは公式文書に記載が無く未確認で、デプロイ前に確かめる。制限を超えた呼び出しは D1 に触れずに拒否し、監査ログには書かず Workers Logs にだけ残す (全呼び出しを監査する qa-ra-audit-scope c の例外)。Free で使えないと分かったら、usage_daily の7割の警告に頼る。ただし前もって気付けるのは保存量だけで、書込み・読み取り・KV の日次上限には翌日の usage_daily で気付く。その日の拒否は、T8 の受け入れた残る危険とする。
- 質疑ごとの原則採否のうち、qa-rm-r5-worker-topology と qa-r5-worker-topology に残る「static assets の上限を全プラグインが分け合う」「10ms に収まらない重い script は手元の PC で実行する (qa-rh-heavy-script)」は、回答した時点の記録である。前者はこの章の制約の項目 (分け合うのは CPU・メモリ・Worker の大きさ) で、後者は qa-ro-heavy-script b (Worker の中で何回かの呼び出しに分ける) で改めた。
- desktop-* の3セル: MCP の経路では手元で何も実行しない (qa-rn2-local-file-script a)。プラグインの経路では Node 22.18 以上で .ts を手元で直接実行する (qa-rc3-local-runtime a)。Node は利用者が自分で入れ、確認なしの自動導入はしない。
- 再評価の条件: Workers Logs で CPU の超過やエラーの実測が出たとき、無料枠の7割を超えたとき、または p95 の実測が利用者の待ち時間の妨げになったとき (そのとき、まず D1 の primary の場所を確かめ、SLO を見直す。Smart Placement は、D1 への往復が2回以上になる設計に変えるときに見直す)。

- (根拠の性質: アシスタントの推定 (利用者確認も検証可能な出典も経ていない) / 記録時刻: 2026-11-25T14:52:24Z)

### Site Reliability Engineering — deep knowledge card

- 出典カード: `ref-system-design-knowledge/references/site-reliability-engineering.md`

#### 目的

実行基盤・環境・リソースの構成を、目標信頼性 (SLO) と運用負荷の観点から選び、稼働中の状態を観測して是正できる形にする。

#### 解決する問題

- 目標信頼性が未定義のまま冗長化・監視を積み、費用と運用負荷だけが増える。
- 環境 (本番/検証/ローカル) の差分が人の記憶に残り、本番でのみ再現する障害が生まれる。
- 稼働中の構成 (環境変数・binding・シークレット) を外から確認できず、障害時に仮説を検証できない。
- 復旧手順が実行されたことのない文書として存在し、実際の障害時に機能しない。
- 手作業の運用 (トイル) が担当者に固定化され、人の交代で運用品質が落ちる。

#### 適用条件

- 利用者に対する可用性・遅延の期待があり、逸脱を検知して是正する責任を負う。
- 環境が複数あり (本番・検証・ローカル)、差分が事故要因になり得る。
- 観測・デプロイ・復旧を自動化する余地があり、運用担当が継続的に関与する。

#### 非適用条件

- 利用者も稼働期間も限定された使い捨て環境に、SLO 運用とエラーバジェット会計を先行適用しない。
- 実測データが無い段階で SLO を数値確定しない (暫定値であることを明示して観測から始める)。
- マネージド基盤が既に保証している性質を、自前の冗長化で二重化しない (責任分界点を先に確認する)。

#### トレードオフ・失敗モード

- SLO を高く置きすぎ、変更速度と費用を不必要に犠牲にする。
- 監視項目を増やすこと自体を目的化し、誰も見ないダッシュボードとアラート疲れを生む。
- Infrastructure as Code を導入しても本番へ手作業変更を許し、宣言と実体が乖離する (drift)。
- 復旧手順を一度も実行せず、実際の障害時に前提条件の欠落が判明する。
- 稼働中ビルドの素性を確認する手段を用意せず、「コードは直っている」と「本番が直っている」を区別できなくなる。

#### goalへの寄与

- 基盤選定の判断を、製品名の比較ではなく目標指標への寄与として記述でき、後から根拠を検証できる。
- エラーバジェットにより、機能追加と安定化の優先順位を都度の力関係でなく事前合意で決められる。
- 稼働実体の観測手段を要件に含めることで、障害の切り分け時間を短縮し、原因究明のラウンド数を減らす。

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

- 確定内容 `qa-rm-r5-worker-topology` (対応セル: web, mobile, tablet, desktop-windows, desktop-linux, desktop-macos)
  - 確定要件: 「b. 1 Worker を path で分ける」 (正本: 本章「確定内容 (質疑録)」の `qa-rm-r5-worker-topology`)
  - 設計解釈の記録経路: `dialogue`
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/ddd.md#中核概念`): Aggregate の不変条件: 呼出しごとの3点の確認という1つの規則を、1か所で守る
    - 採否: `applied`
    - 章固有の根拠: 3点の確認 (E6 が有効・E10 に権限がある・E8 が公開中) は、すべてのプラグインの MCP 呼出しに共通する1つの不変条件である。1 Worker を path で分ければ、この規則を守る場所が1つで済む。a (プラグインごとに Worker) では、同じ確認と権限 DB への接続設定をすべての Worker で同じに保つ必要があり、1つでも古い実装が残るとそこが許可の抜け道になる。
    - トレードオフ:
      - プラグインの tool の不具合やデプロイの影響が、全プラグインに及ぶ
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/clean-architecture.md#中核概念`): Ports and Adapters: 入口の /<plugin>/mcp は薄い adapter にし、3点の確認の規則は内側に1つだけ置く
    - 採否: `applied`
    - 章固有の根拠: path ごとの入口は、要求を受けて内側の確認へ渡すだけにする。プラグインが増えて入口が増えても、規則は複製しない。規則を入口ごとに書くと、1 Worker にまとめても a と同じ重複が Worker の中に生まれる。
    - トレードオフ:
      - 入口と内側の境界を保つための型と試験が要る
      - 1つの Worker の build に、全プラグインの tool のコードが入る
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/site-reliability-engineering.md#中核概念`): 段階適用と復旧: canary や割合での切替
    - 採否: `not_applicable`
    - 章固有の根拠: 1 Worker で単独運用なので、新しい版を一部にだけ流す相手が無い。戻すときは repo を revert して push し直し、GitHub Actions が deploy し直す (qa-rc2-deploy-pipeline a)。
    - トレードオフ:
      - 新しい版の不具合は、全利用者に一度に届く
      - 戻るまでの時間は、revert と deploy にかかる時間に左右される
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念`): 配信経路と認可の一致: 全プラグインの MCP・管理 UI・API を1つの Worker に載せ、認可を1か所で行う
    - 採否: `applied`
    - 章固有の根拠: /<plugin>/mcp と管理 UI と API を path で分けて1つの Worker に同居させ、認可の実装を1か所にまとめる。a (プラグインごとに Worker) では認可の設定がプラグインの数だけ重複する。1つでも古い設定が残ると、そこが許可の抜け道になる。
    - トレードオフ:
      - 1つの不具合や deploy の失敗が、全プラグインに及ぶ
      - CPU とメモリを、全プラグインで共有する
  - 原則 (`plugins/system-spec-harness/skills/ref-system-design-knowledge/references/cloud-architecture-patterns.md#中核概念`): 制約を非機能要件として先に書く: 1つの Worker に全部を載せたときの上限を前提に置く
    - 採否: `applied`
    - 章固有の根拠: Workers Free の CPU 時間 10ms とメモリ 128MB、static assets の上限 (20,000 ファイル・1ファイル 25 MiB) を、全プラグインが分け合う前提として書く。10ms に収まらない重い script は、手元の PC で実行する (qa-rh-heavy-script)。
    - トレードオフ:
      - 全プラグインが、1つの Worker の CPU とメモリと assets の上限を分け合う
      - 重い処理を Worker に置けず、手元の実行環境に依存する
- 資するゴール: G2, G3, G4, G1

## 最新ドキュメント出典

| 対象 | バージョン | 公式発行元 | 出典URL | 取得 | 最新確認 |
|---|---|---|---|---|---|
| cloudflare-agents-mcp | 2026-10-27 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/agents/model-context-protocol/guides/remote-mcp-server/ | 2026-11-25T07:42:59Z | 2026-11-25T07:42:59Z |
| cloudflare-workers-limits | 2026-11-19 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/platform/limits/ | 2026-11-24T13:06:33Z | 2026-11-25T13:32:57Z |
| cloudflare-python-workers | 2026-09-17 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/languages/python/ | 2026-11-24T14:16:53Z | 2026-11-24T14:28:28Z |
| cloudflare-service-bindings | 2026-11-12 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/runtime-apis/bindings/service-bindings/ | 2026-11-24T14:28:28Z | 2026-11-24T14:30:26Z |
| github-actions-billing | 2026-10-28 | GitHub (docs.github.com) | https://docs.github.com/en/billing/concepts/product-billing/github-actions | 2026-11-25T07:43:15Z | 2026-11-25T07:43:17Z |
| cloudflare-containers | 2026-11-13 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/containers/platform/pricing/ | 2026-11-25T07:42:42Z | 2026-11-25T07:42:42Z |
| cloudflare-workers-builds | 2026-10-28 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/ci-cd/builds/ | 2026-11-24T14:19:36Z | 2026-11-24T14:19:36Z |
| cloudflare-workers-observability | 2026-11-18 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/observability/logs/workers-logs/ | 2026-11-24T14:19:28Z | 2026-11-24T14:19:50Z |
| cloudflare-workers-static-assets | 2026-11-12 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/static-assets/ | 2026-11-24T13:06:48Z | 2026-11-24T13:07:02Z |
| wrangler | 4.168.0 | Cloudflare (github.com) | https://github.com/cloudflare/workers-sdk/releases/tag/wrangler%404.168.0 | 2026-11-25T03:31:59Z | 2026-11-25T03:31:59Z |
| nodejs-typescript | 26.13.1 | OpenJS Foundation (Node.js) (nodejs.org) | https://nodejs.org/api/typescript.html | 2026-11-24T14:43:27Z | 2026-11-24T23:51:22Z |
| claude-code-setup | 2.1.332 | Anthropic (code.claude.com) | https://code.claude.com/docs/en/setup | 2026-11-25T07:41:02Z | 2026-11-25T07:41:02Z |
| cloudflare-workers-typescript | 2026-11-18 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/languages/typescript/ | 2026-11-24T14:43:27Z | 2026-11-24T14:43:41Z |
| codex-cli-install | 0.172.0 | OpenAI (github.com) | https://github.com/openai/codex | 2026-11-24T14:43:44Z | 2026-11-24T14:46:08Z |
| cloudflare-workers-placement | 2026-10-12 | Cloudflare (developers.cloudflare.com) | https://developers.cloudflare.com/workers/configuration/placement/ | 2026-11-25T13:31:41Z | 2026-11-25T13:31:41Z |
